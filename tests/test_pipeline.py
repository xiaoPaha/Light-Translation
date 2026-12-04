from __future__ import annotations

import numpy as np

from lighttranslation.core.pipeline import TranslationPipeline
from lighttranslation.core.types import OcrLine, OcrResult, Rect


class FakeOcr:
    def __init__(self, lang: str = "en") -> None:
        self.lang = lang
        self.calls = 0

    def recognize(self, image, source: str = "auto") -> OcrResult:
        self.calls += 1
        lines = [
            OcrLine("Inventory Gold", 0.95, Rect(10, 10, 120, 24)),
            OcrLine("Health 100", 0.9, Rect(10, 50, 90, 24)),
        ]
        return OcrResult(lines=lines, width=image.shape[1], height=image.shape[0], elapsed_ms=5.0, lang=self.lang)


class FakeTranslator:
    def __init__(self) -> None:
        self.last_backend = "fake-nmt"
        self.calls: list[tuple[list[str], str, str]] = []

    def translate(self, texts, source, target):
        self.calls.append((list(texts), source, target))
        return [f"译:{text}" for text in texts]

    def translate_cached(self, texts, source, target):
        return self.translate(texts, source, target)

    def has_any_model(self) -> bool:
        return True


def test_pipeline_translates_detected_language():
    translator = FakeTranslator()
    pipeline = TranslationPipeline(ocr=FakeOcr("th"), translator=translator)
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    result = pipeline.run(image, "auto", "zh")
    assert result.source_lang == "th"
    assert [line.translation for line in result.lines] == ["译:Inventory Gold", "译:Health 100"]
    assert translator.calls[0][1:] == ("th", "zh")
    assert result.ocr_ms == 5.0
    assert result.total_ms >= 0


def test_pipeline_skips_translation_for_same_language():
    translator = FakeTranslator()
    pipeline = TranslationPipeline(ocr=FakeOcr("zh"), translator=translator)
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    result = pipeline.run(image, "zh", "zh")
    assert translator.calls == []
    assert result.lines[0].translation == "Inventory Gold"


def test_pipeline_returns_empty_for_blank_image():
    class EmptyOcr:
        def recognize(self, image, source="auto"):
            return OcrResult(lines=[], width=1, height=1, elapsed_ms=1.0, lang="en")

    pipeline = TranslationPipeline(ocr=EmptyOcr(), translator=FakeTranslator())
    result = pipeline.run(np.zeros((10, 10, 3), dtype=np.uint8), "en", "zh")
    assert result.lines == []
