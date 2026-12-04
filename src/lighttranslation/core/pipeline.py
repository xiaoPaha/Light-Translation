"""Capture -> OCR -> translate pipeline (no Qt dependencies)."""

from __future__ import annotations

import logging
import time

import numpy as np

from ..config import Config
from ..languages import get_language
from ..ocr.engine import OcrEngine
from ..translate.service import TranslationService
from .types import OcrResult, PipelineResult, TranslatedLine

log = logging.getLogger(__name__)


class TranslationPipeline:
    def __init__(
        self,
        ocr: OcrEngine | None = None,
        translator: TranslationService | None = None,
    ) -> None:
        self.ocr = ocr or OcrEngine()
        self.translator = translator or TranslationService()

    @classmethod
    def from_config(cls, config: Config) -> "TranslationPipeline":
        return cls(
            ocr=OcrEngine(config.ocr),
            translator=TranslationService(config.translate),
        )

    def reconfigure(self, config: Config) -> None:
        self.ocr = OcrEngine(config.ocr)
        self.translator.config = config.translate
        self.translator.reset()

    def run(
        self,
        image_bgr: np.ndarray,
        source: str = "auto",
        target: str = "zh",
        *,
        use_cache: bool = False,
    ) -> PipelineResult:
        started = time.perf_counter()
        ocr_result: OcrResult = self.ocr.recognize(image_bgr, source)
        source_lang = ocr_result.lang or ("en" if source == "auto" else source)
        lines = [line for line in ocr_result.lines if line.text.strip()]
        translate_ms = 0.0
        translated: list[str] = []
        notes: list[str] = []
        if lines and source_lang != target:
            texts = [line.text for line in lines]
            t0 = time.perf_counter()
            if use_cache:
                translated = self.translator.translate_cached(texts, source_lang, target)
            else:
                translated = self.translator.translate(texts, source_lang, target)
            notes = list(getattr(self.translator, "last_notes", []) or [])
            translate_ms = (time.perf_counter() - t0) * 1000.0
        elif lines:
            translated = [line.text for line in lines]
        result = PipelineResult(
            source_lang=source_lang,
            target_lang=target,
            image_width=int(image_bgr.shape[1]),
            image_height=int(image_bgr.shape[0]),
            ocr_ms=ocr_result.elapsed_ms,
            translate_ms=translate_ms,
            engine_label=self.translator.last_backend,
        )
        for index, (line, translation) in enumerate(zip(lines, translated)):
            result.lines.append(
                TranslatedLine(
                    source=line.text,
                    translation=translation or line.text,
                    confidence=line.confidence,
                    box=line.box,
                    note=notes[index] if index < len(notes) else "",
                )
            )
        result.total_ms = (time.perf_counter() - started) * 1000.0
        return result

    def source_name(self, code: str) -> str:
        return get_language(code).name_zh
