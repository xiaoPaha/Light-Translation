from __future__ import annotations

import json

from lighttranslation.config import Config, DEFAULT_HOTKEYS


def test_defaults_are_sane():
    config = Config()
    assert config.ui.source_lang == "en"
    assert config.ui.target_lang == "zh"
    assert config.hotkeys.capture_region == DEFAULT_HOTKEYS["capture_region"]
    assert 0 < config.overlay.background_opacity <= 100
    assert config.ocr.max_side >= 960


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "config.json"
    config = Config()
    config.ocr.max_side = 1600
    config.hotkeys.capture_region = "Ctrl+Alt+T"
    config.ui.close_to_tray = False
    config.save(path)

    loaded = Config.load(path)
    assert loaded.ocr.max_side == 1600
    assert loaded.hotkeys.capture_region == "Ctrl+Alt+T"
    assert loaded.ui.close_to_tray is False


def test_unknown_and_invalid_values_are_ignored(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "ocr": {"max_side": "not-a-number", "det_threshold": 0.42},
                "unknown": {"x": 1},
                "ui": {"source_lang": "th"},
            }
        ),
        encoding="utf-8",
    )
    config = Config.load(path)
    assert config.ocr.det_threshold == 0.42
    assert config.ui.source_lang == "th"
    assert config.ocr.max_side == 1280  # invalid value left at default


def test_corrupt_config_falls_back_to_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{not json", encoding="utf-8")
    config = Config.load(path)
    assert config.ocr.max_side == 1280


def test_mark_model_installed():
    config = Config()
    config.mark_model_installed("nllb-600m-int8")
    assert config.is_model_marked("nllb-600m-int8")
    config.mark_model_installed("nllb-600m-int8", installed=False)
    assert not config.is_model_marked("nllb-600m-int8")
