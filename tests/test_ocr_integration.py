from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[1]


def _synthetic_frame() -> np.ndarray:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (900, 180), (20, 24, 30))
    draw = ImageDraw.Draw(image)
    font_path = Path(r"C:\Windows\Fonts\arial.ttf")
    if not font_path.exists():
        pytest.skip("Arial font not available")
    font = ImageFont.truetype(str(font_path), 34)
    draw.text((28, 30), "Inventory  Gold: 1,245  Press F9", font=font, fill=(238, 242, 248))
    draw.text((28, 100), "Health 100 / Mana 50  Attack +25", font=font, fill=(238, 242, 248))
    return np.array(image)[:, :, ::-1]


def test_english_ocr_end_to_end():
    from lighttranslation.config import OcrConfig
    from lighttranslation.ocr.engine import OcrEngine

    engine = OcrEngine(OcrConfig(max_side=960))
    result = engine.recognize(_synthetic_frame(), "en")
    assert len(result.lines) == 2
    text = " ".join(line.text for line in result.lines)
    assert "Inventory" in text
    assert "Gold" in text
    assert all(line.confidence > 0.5 for line in result.lines)


def test_missing_model_raises_for_uninstalled_language():
    from lighttranslation.ocr.engine import OcrEngine
    from lighttranslation.ocr.registry import MissingOcrModel

    engine = OcrEngine()
    with pytest.raises(MissingOcrModel):
        engine.recognize(_synthetic_frame(), "ko")
