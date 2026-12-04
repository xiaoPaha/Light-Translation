from __future__ import annotations

from lighttranslation.languages import (
    SCRIPT_LATIN,
    SCRIPT_MYANMAR,
    get_language,
    label_of,
    normalize_code,
    script_ratio,
    source_languages,
    target_languages,
    uses_spaces,
)


def test_normalize_code():
    assert normalize_code("zh-CN") == "zh"
    assert normalize_code("en_US") == "en"
    assert normalize_code("unknown") == "en"
    assert normalize_code(None) == "en"


def test_label_has_no_duplicate_native_name():
    assert label_of("en") == "英语 (English)"
    assert label_of("zh") == "中文 (Chinese)"
    assert label_of("my").startswith("缅甸语")
    assert "မြန်မာ" in label_of("my")


def test_scripts_and_spacing():
    assert uses_spaces("en")
    assert uses_spaces("ru")
    assert not uses_spaces("th")
    assert not uses_spaces("zh")
    assert not uses_spaces("my")
    assert get_language("my").script == SCRIPT_MYANMAR


def test_script_ratio():
    assert script_ratio("Hello world", SCRIPT_LATIN) == 1.0
    assert script_ratio("Привет", SCRIPT_LATIN) == 0.0
    assert script_ratio("", SCRIPT_LATIN) == 0.0
    mixed = script_ratio("Hello Привет", SCRIPT_LATIN)
    assert 0.4 < mixed < 0.6


def test_language_lists_have_ocr_and_targets():
    sources = {lang.code for lang in source_languages()}
    targets = {lang.code for lang in target_languages()}
    assert {"en", "th", "ru", "my", "zh"} <= sources
    assert {"en", "th", "ru", "my", "zh", "ja"} <= targets
    for lang in source_languages():
        assert lang.ocr_model, f"{lang.code} marked as OCR source without a model"
