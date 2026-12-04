from __future__ import annotations

import json

from lighttranslation.config import CONFIG_VERSION, Config


def test_overlay_dismiss_defaults():
    config = Config()
    assert config.overlay.dismiss_on_esc is True
    assert config.overlay.dismiss_on_click is True
    assert config.overlay.auto_hide_seconds <= 8
    assert config.ui.hide_window_after_capture is True


def test_v1_config_migrates_hide_timer():
    raw = {
        "version": 1,
        "overlay": {"auto_hide_seconds": 15},
        "ui": {},
    }
    config = Config.from_dict(raw)
    assert config.overlay.auto_hide_seconds == 6
    assert config.version == CONFIG_VERSION


def test_dismiss_settings_roundtrip(tmp_path):
    path = tmp_path / "config.json"
    config = Config()
    config.overlay.dismiss_on_esc = False
    config.overlay.dismiss_on_click = False
    config.overlay.auto_hide_seconds = 0
    config.ui.hide_window_after_capture = False
    config.save(path)

    loaded = Config.load(path)
    assert loaded.overlay.dismiss_on_esc is False
    assert loaded.overlay.dismiss_on_click is False
    assert loaded.overlay.auto_hide_seconds == 0
    assert loaded.ui.hide_window_after_capture is False


def test_version_is_written(tmp_path):
    path = tmp_path / "config.json"
    Config().save(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["version"] == CONFIG_VERSION
