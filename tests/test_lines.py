from __future__ import annotations

from lighttranslation.core.types import Rect
from lighttranslation.ocr.engine import _Entry, build_lines


def entry(text: str, x: int, y: int, w: int = 80, h: int = 24, confidence: float = 0.9) -> _Entry:
    return _Entry(
        text=text,
        confidence=confidence,
        box=Rect(x, y, w, h),
        points=((x, y), (x + w, y), (x + w, y + h), (x, y + h)),
    )


def test_merges_words_on_the_same_line_with_spaces():
    lines = build_lines([entry("Hello", 0, 0, 60), entry("world", 70, 0, 60)], "en")
    assert len(lines) == 1
    assert lines[0].text == "Hello world"


def test_cjk_does_not_insert_spaces():
    lines = build_lines([entry("你好", 0, 0, 50), entry("世界", 52, 0, 50)], "zh")
    assert len(lines) == 1
    assert lines[0].text == "你好世界"


def test_distant_boxes_stay_on_separate_lines():
    lines = build_lines([entry("Top", 0, 0), entry("Bottom", 0, 80)], "en")
    assert len(lines) == 2
    assert [line.text for line in lines] == ["Top", "Bottom"]


def test_large_horizontal_gap_is_not_merged():
    lines = build_lines([entry("Left", 0, 0, 60), entry("Right", 500, 0, 60)], "en")
    assert len(lines) == 2


def test_low_confidence_is_filtered():
    lines = build_lines([entry("weak", 0, 0, confidence=0.1)], "en", min_confidence=0.3)
    assert lines == []


def test_duplicate_detections_are_removed():
    lines = build_lines([entry("Gold", 0, 0), entry("Gold", 2, 1)], "en")
    assert len(lines) == 1
    assert lines[0].text == "Gold"
