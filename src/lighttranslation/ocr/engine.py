"""High-level OCR engine: detect text boxes, recognise them, merge into lines."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import cv2
import numpy as np

from ..config import OcrConfig
from ..core.catalog import OCR_PACK_BY_ID, installed_ocr_packs
from ..core.langdetect import rank_candidates
from ..core.types import OcrLine, OcrResult, Rect
from ..languages import get_language, uses_spaces
from .detector import DbDetector, DetBox, crop_quad
from .recognizers import _BaseRecognizer, create_recognizer
from .registry import MissingOcrModel, available_languages, detector_path, resolve_ocr_spec, spec_for_language

log = logging.getLogger(__name__)


@dataclass
class _Entry:
    text: str
    confidence: float
    box: Rect
    points: tuple[tuple[float, float], ...]


def build_lines(entries: list[_Entry], lang: str, min_confidence: float = 0.0) -> list[OcrLine]:
    """Group recognised boxes into visual lines and merge their text."""
    filtered = [e for e in entries if e.text.strip() and e.confidence >= min_confidence]
    if not filtered:
        return []
    filtered.sort(key=lambda e: (e.box.cy, e.box.x))
    spaced = uses_spaces(lang)

    groups: list[dict] = []
    for entry in filtered:
        best: dict | None = None
        best_overlap = 0.0
        for group in groups:
            group_box: Rect = group["box"]
            overlap = group_box.vertical_overlap(entry.box)
            if overlap < 0.35:
                continue
            gap = max(entry.box.x - group_box.right, group_box.x - entry.box.right, 0)
            max_gap = 1.4 * max(entry.box.h, group_box.h)
            if gap > max_gap:
                continue
            if overlap > best_overlap:
                best = group
                best_overlap = overlap
        if best is None:
            groups.append({"items": [entry], "box": entry.box})
        else:
            best["items"].append(entry)
            best["box"] = best["box"].union(entry.box)

    lines: list[OcrLine] = []
    for group in groups:
        items: list[_Entry] = sorted(group["items"], key=lambda e: e.box.x)
        # Drop near-duplicate detections of the same text box.
        deduped: list[_Entry] = []
        for item in items:
            duplicate = False
            for existing in deduped:
                if _iou(existing.box, item.box) > 0.65 and existing.text.strip() == item.text.strip():
                    duplicate = True
                    break
            if not duplicate:
                deduped.append(item)
        text_parts: list[str] = []
        prev_item: _Entry | None = None
        for item in deduped:
            if prev_item is not None:
                gap = item.box.x - prev_item.box.right
                avg_h = max(1.0, (prev_item.box.h + item.box.h) / 2)
                if spaced and gap > 0.22 * avg_h:
                    text_parts.append(" ")
            text_parts.append(item.text.strip())
            prev_item = item
        text = "".join(text_parts).strip()
        if not text:
            continue
        total_weight = sum(max(1, len(item.text)) for item in deduped)
        confidence = sum(item.confidence * max(1, len(item.text)) for item in deduped) / max(1, total_weight)
        box: Rect = group["box"]
        points = (
            (float(box.x), float(box.y)),
            (float(box.right), float(box.y)),
            (float(box.right), float(box.bottom)),
            (float(box.x), float(box.bottom)),
        )
        lines.append(OcrLine(text=text, confidence=float(confidence), box=box, points=points))
    lines.sort(key=lambda line: (line.box.y, line.box.x))
    return lines


def _iou(a: Rect, b: Rect) -> float:
    x0 = max(a.x, b.x)
    y0 = max(a.y, b.y)
    x1 = min(a.right, b.right)
    y1 = min(a.bottom, b.bottom)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    inter = (x1 - x0) * (y1 - y0)
    return inter / max(1, a.area + b.area - inter)


class OcrEngine:
    def __init__(self, config: OcrConfig | None = None) -> None:
        self.config = config or OcrConfig()
        self._detector: DbDetector | None = None
        self._recognizers: dict[str, _BaseRecognizer] = {}

    # ------------------------------------------------------------------ models
    def _get_detector(self) -> DbDetector:
        if self._detector is None:
            self._detector = DbDetector(
                str(detector_path()),
                max_side=self.config.max_side,
                det_threshold=self.config.det_threshold,
                box_threshold=self.config.box_threshold,
                threads=self.config.threads,
            )
        return self._detector

    def _get_recognizer(self, pack_id: str) -> _BaseRecognizer:
        if pack_id not in self._recognizers:
            spec = resolve_ocr_spec(pack_id)
            if spec is None:
                raise MissingOcrModel(pack_id)
            self._recognizers[pack_id] = create_recognizer(spec, threads=self.config.threads)
        return self._recognizers[pack_id]

    def available_languages(self) -> list[str]:
        return available_languages()

    def installed_packs(self) -> list[str]:
        return installed_ocr_packs()

    # ---------------------------------------------------------------- inference
    def recognize(self, image_bgr: np.ndarray, lang: str = "auto") -> OcrResult:
        started = time.perf_counter()
        if lang == "auto":
            result = self._recognize_auto(image_bgr)
        else:
            language = get_language(lang)
            pack_id = language.ocr_model
            if not pack_id:
                raise MissingOcrModel(None)
            detector = self._get_detector()
            boxes = detector.detect(image_bgr)
            lines = self._recognize_boxes(image_bgr, boxes, pack_id, language.code)
            result = OcrResult(
                lines=lines,
                width=image_bgr.shape[1],
                height=image_bgr.shape[0],
                lang=language.code,
            )
        result.elapsed_ms = (time.perf_counter() - started) * 1000.0
        return result

    def _recognize_auto(self, image_bgr: np.ndarray) -> OcrResult:
        detector = self._get_detector()
        boxes = detector.detect(image_bgr)
        candidates: dict[str, list[str]] = {}
        best_lines: dict[str, list[OcrLine]] = {}
        for pack_id in installed_ocr_packs():
            pack = OCR_PACK_BY_ID[pack_id]
            if not pack.languages:
                continue
            # The Myanmar CRNN is confident on any dense text, which confuses the
            # heuristic scorer. Burmese users select the language explicitly.
            if pack_id == "myanmar":
                continue
            lang_code = pack.languages[0]
            try:
                lines = self._recognize_boxes(image_bgr, boxes, pack_id, lang_code)
            except Exception as exc:  # pragma: no cover - defensive
                log.warning("Auto OCR failed for pack %s: %s", pack_id, exc)
                continue
            if not lines:
                candidates[lang_code] = []
                continue
            candidates[lang_code] = [line.text for line in lines]
            best_lines[lang_code] = lines
        detected, score = rank_candidates(candidates)
        if score < 0.25 or detected not in best_lines:
            # Fallback: English if available, otherwise the first successful pack.
            for fallback in ("en",):
                if fallback in best_lines:
                    detected = fallback
                    break
            else:
                detected = next(iter(best_lines), "en")
        return OcrResult(
            lines=best_lines.get(detected, []),
            width=image_bgr.shape[1],
            height=image_bgr.shape[0],
            lang=detected,
        )

    def _recognize_boxes(
        self,
        image_bgr: np.ndarray,
        boxes: list[DetBox],
        pack_id: str,
        lang_code: str,
    ) -> list[OcrLine]:
        if not boxes:
            return []
        recognizer = self._get_recognizer(pack_id)
        crops: list[np.ndarray] = []
        kept: list[DetBox] = []
        for box in boxes[:250]:
            crop = crop_quad(image_bgr, box.points)
            if crop.size == 0 or crop.shape[0] < 5 or crop.shape[1] < 5:
                continue
            # Vertical text: rotate into reading orientation before recognition.
            if crop.shape[0] > crop.shape[1] * 1.6:
                crop = cv2.rotate(crop, cv2.ROTATE_90_CLOCKWISE)
            crops.append(crop)
            kept.append(box)
        predictions = recognizer.predict(crops)
        entries: list[_Entry] = []
        for box, (text, confidence) in zip(kept, predictions):
            x, y, w, h = box.rect
            entries.append(
                _Entry(
                    text=text,
                    confidence=float(confidence),
                    box=Rect(max(0, x), max(0, y), max(1, w), max(1, h)),
                    points=tuple((float(px), float(py)) for px, py in box.points),
                )
            )
        return build_lines(entries, lang_code, self.config.min_confidence)
