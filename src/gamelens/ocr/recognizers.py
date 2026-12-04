"""ONNX text recognisers (PP-OCR CTC models + the Myanmar CRNN model)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

log = logging.getLogger(__name__)


def _probabilities(logits: np.ndarray) -> np.ndarray:
    """Return per-timestep character probabilities.

    PaddleOCR exports sometimes already contain a softmax layer; applying it a
    second time would flatten the distribution (and make every confidence 0.01).
    """
    logits = logits.astype(np.float32, copy=False)
    row_sums = logits.sum(axis=1)
    if logits.min() >= 0.0 and np.allclose(row_sums, 1.0, atol=0.05):
        return logits
    shifted = logits - logits.max(axis=1, keepdims=True)
    probs = np.exp(shifted)
    probs /= np.maximum(probs.sum(axis=1, keepdims=True), 1e-9)
    return probs


def ctc_greedy_decode(logits: np.ndarray, charset: list[str], blank: int = 0) -> tuple[str, float]:
    """Greedy CTC decode for PP-OCR models.

    ``logits`` has shape (T, C). Index 0 is the blank token and ``charset[i]``
    corresponds to model index ``i + 1``.
    """
    if logits.size == 0:
        return "", 0.0
    probs = _probabilities(logits)
    indices = probs.argmax(axis=1)
    chars: list[str] = []
    confs: list[float] = []
    prev = -1
    for t, idx in enumerate(indices):
        idx = int(idx)
        if idx != blank and idx != prev:
            char_index = idx - 1 if blank == 0 else idx
            if 0 <= char_index < len(charset):
                chars.append(charset[char_index])
                confs.append(float(probs[t, idx]))
        prev = idx
    confidence = float(np.mean(confs)) if confs else 0.0
    return "".join(chars), confidence


def ctc_direct_decode(logits: np.ndarray, vocab: list[str], blank: int) -> tuple[str, float]:
    """Greedy CTC decode where ``vocab`` is indexed directly by model class."""
    if logits.size == 0:
        return "", 0.0
    probs = _probabilities(logits)
    indices = probs.argmax(axis=1)
    chars: list[str] = []
    confs: list[float] = []
    prev = -1
    for t, idx in enumerate(indices):
        idx = int(idx)
        if idx != blank and idx != prev:
            if 0 <= idx < len(vocab):
                chars.append(vocab[idx])
                confs.append(float(probs[t, idx]))
        prev = idx
    confidence = float(np.mean(confs)) if confs else 0.0
    return "".join(chars), confidence


def build_ppocr_charset(dict_lines: list[str], num_classes: int) -> list[str]:
    """Return charset such that model index i > 0 maps to charset[i - 1]."""
    if num_classes == len(dict_lines) + 2:
        return dict_lines + [" "]
    if num_classes == len(dict_lines) + 1:
        return list(dict_lines)
    # Best effort for custom models: keep the dictionary as-is.
    log.warning(
        "Dictionary size %d does not match model classes %d", len(dict_lines), num_classes
    )
    return list(dict_lines) + ([" "] if num_classes > len(dict_lines) else [])


def build_myanmar_vocab() -> tuple[list[str], int]:
    """Rebuild the 272-class Myanmar charset used to train the CRNN model."""
    basic = "".join(chr(c) for c in range(0x1000, 0x109F + 1))
    extended = "".join(chr(c) for c in range(0xAA60, 0xAA7F + 1))
    punctuation_my = "".join(chr(c) for c in range(0x104A, 0x104F + 1))
    english = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    punctuation = ".,!?;:()[]{}\"'/- "
    vocab = sorted(
        set(["<blank>"] + list(english) + list(punctuation) + list(basic) + list(extended) + list(punctuation_my))
    )
    return vocab, vocab.index("<blank>")


@dataclass
class RecModelSpec:
    pack_id: str
    model_path: Path
    dict_path: Path | None
    kind: str  # "ppocr" | "myanmar"
    img_height: int = 48


class _BaseRecognizer:
    spec: RecModelSpec
    charset: list[str]

    def predict(self, crops: list[np.ndarray]) -> list[tuple[str, float]]:
        raise NotImplementedError


class PaddleRecognizer(_BaseRecognizer):
    def __init__(self, spec: RecModelSpec, threads: int = 0) -> None:
        self.spec = spec
        options = ort.SessionOptions()
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        if threads > 0:
            options.intra_op_num_threads = int(threads)
            options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(spec.model_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.input_name = self.session.get_inputs()[0].name
        output_shape = self.session.get_outputs()[0].shape
        num_classes = int(output_shape[-1]) if isinstance(output_shape[-1], int) else 0
        lines = []
        if spec.dict_path and spec.dict_path.exists():
            lines = spec.dict_path.read_text(encoding="utf-8").splitlines()
        if not lines:
            raise ValueError(f"Missing recognition dictionary: {spec.dict_path}")
        self.charset = build_ppocr_charset(lines, num_classes) if num_classes else lines + [" "]
        self.img_height = int(spec.img_height)

    def _prepare(self, crop: np.ndarray) -> np.ndarray:
        h, w = crop.shape[:2]
        target_h = self.img_height
        target_w = max(1, min(2400, int(round(w * target_h / max(1, h)))))
        resized = cv2.resize(crop, (target_w, target_h), interpolation=cv2.INTER_CUBIC)
        x = resized.astype(np.float32) / 255.0
        x = (x - 0.5) / 0.5
        return x.transpose(2, 0, 1)

    def predict(self, crops: list[np.ndarray]) -> list[tuple[str, float]]:
        results: list[tuple[str, float]] = []
        if not crops:
            return results
        prepared = [self._prepare(c) for c in crops]
        # Batch images with a similar width; pad with zeros (mid-grey after norm).
        order = sorted(range(len(prepared)), key=lambda i: prepared[i].shape[2])
        batch_size = 8
        for start in range(0, len(order), batch_size):
            batch_idx = order[start : start + batch_size]
            max_w = max(prepared[i].shape[2] for i in batch_idx)
            batch = np.zeros((len(batch_idx), 3, self.img_height, max_w), dtype=np.float32)
            for row, idx in enumerate(batch_idx):
                img = prepared[idx]
                batch[row, :, :, : img.shape[2]] = img
            outputs = self.session.run(None, {self.input_name: batch})
            logits = np.asarray(outputs[0])
            for row, idx in enumerate(batch_idx):
                text, conf = ctc_greedy_decode(logits[row], self.charset, blank=0)
                results.append((text, conf))
        # Restore original order.
        restored = [("", 0.0)] * len(crops)
        for position, idx in enumerate(order):
            restored[idx] = results[position]
        return restored


class MyanmarRecognizer(_BaseRecognizer):
    """CRNN model trained on Myanmar document scans.

    The model expects a grayscale line crop, dark text on a light background, 32
    pixels tall and stretched to double width. Screenshots are usually the exact
    opposite (light text on dark UI), so the crop is polarity-normalised,
    thresholded and tightly cropped before inference.
    """

    def __init__(self, spec: RecModelSpec, threads: int = 0) -> None:
        self.spec = spec
        options = ort.SessionOptions()
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        if threads > 0:
            options.intra_op_num_threads = int(threads)
            options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(spec.model_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.input_name = self.session.get_inputs()[0].name
        self.vocab, self.blank = build_myanmar_vocab()
        self.img_height = 32

    @staticmethod
    def _normalise_polarity(gray: np.ndarray) -> np.ndarray:
        # Histogram mode approximates the background colour.
        hist = np.bincount(gray.ravel(), minlength=256)
        background = int(hist.argmax())
        if background < 128:
            gray = 255 - gray
        return gray

    def _prepare(self, crop: np.ndarray) -> np.ndarray:
        if crop.ndim == 3:
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        else:
            gray = crop
        gray = self._normalise_polarity(gray)
        # Light denoise + Otsu threshold to mimic scanned documents.
        gray = cv2.GaussianBlur(gray, (3, 3), 0)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        ink = binary < 128
        if not ink.any():
            return np.zeros((1, 1, 32, 32), dtype=np.float32)
        ys, xs = np.where(ink)
        y0, y1 = max(0, ys.min() - 2), min(gray.shape[0], ys.max() + 3)
        x0, x1 = max(0, xs.min() - 2), min(gray.shape[1], xs.max() + 3)
        line = binary[y0:y1, x0:x1]
        h, w = line.shape
        width = max(1, int(round(w * 32 / max(1, h))))
        line = cv2.resize(line, (width, 32), interpolation=cv2.INTER_LANCZOS4)
        line = cv2.resize(line, (max(1, line.shape[1] * 2), 32), interpolation=cv2.INTER_LANCZOS4)
        x = (line.astype(np.float32) / 255.0)[None, None]
        return x

    def predict(self, crops: list[np.ndarray]) -> list[tuple[str, float]]:
        results: list[tuple[str, float]] = []
        if not crops:
            return results
        prepared = [self._prepare(c) for c in crops]
        order = sorted(range(len(prepared)), key=lambda i: prepared[i].shape[3])
        batch_size = 8
        for start in range(0, len(order), batch_size):
            batch_idx = order[start : start + batch_size]
            max_w = max(prepared[i].shape[3] for i in batch_idx)
            batch = np.ones((len(batch_idx), 1, 32, max_w), dtype=np.float32)
            for row, idx in enumerate(batch_idx):
                img = prepared[idx]
                batch[row, :, :, : img.shape[3]] = img
            outputs = self.session.run(None, {self.input_name: batch})
            logits = np.asarray(outputs[0])
            for row, _idx in enumerate(batch_idx):
                text, conf = ctc_direct_decode(logits[row], self.vocab, self.blank)
                results.append((text, conf))
        restored = [("", 0.0)] * len(crops)
        for position, idx in enumerate(order):
            restored[idx] = results[position]
        return restored


def create_recognizer(spec: RecModelSpec, threads: int = 0) -> _BaseRecognizer:
    if spec.kind == "myanmar":
        return MyanmarRecognizer(spec, threads=threads)
    return PaddleRecognizer(spec, threads=threads)
