"""Application configuration: plain dataclasses persisted as JSON.

Kept free of Qt imports so it can be unit tested and reused by CLI utilities.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field, fields, is_dataclass
from pathlib import Path
from typing import Any

from . import paths

log = logging.getLogger(__name__)

CONFIG_VERSION = 3

DEFAULT_HOTKEYS = {
    "capture_region": "Ctrl+Alt+A",
    "capture_screen": "Ctrl+Alt+X",
    "toggle_live": "Ctrl+Alt+C",
    "show_window": "Ctrl+Alt+S",
}


@dataclass
class HotkeyConfig:
    capture_region: str = DEFAULT_HOTKEYS["capture_region"]
    capture_screen: str = DEFAULT_HOTKEYS["capture_screen"]
    toggle_live: str = DEFAULT_HOTKEYS["toggle_live"]
    show_window: str = DEFAULT_HOTKEYS["show_window"]


@dataclass
class OverlayConfig:
    show_original: bool = False
    font_scale: float = 1.0
    background_opacity: int = 80  # 0-100
    auto_hide_seconds: int = 6  # 0 = never hide
    click_through: bool = True
    show_boxes: bool = False
    dismiss_on_esc: bool = True
    dismiss_on_click: bool = True


@dataclass
class OcrConfig:
    model_dir: str = ""  # empty = app data dir
    max_side: int = 1280
    det_threshold: float = 0.3
    box_threshold: float = 0.5
    min_confidence: float = 0.30
    threads: int = 0  # 0 = let onnxruntime decide
    auto_detect: bool = True


@dataclass
class TranslateConfig:
    # Reserved for future engines; NLLB is the only local backend today.
    engine: str = "auto"
    beam_size: int = 2
    max_batch: int = 16
    max_input_chars: int = 400
    threads: int = 0
    target_lang: str = "zh"
    # "general" or "dota2" (DOTA2 chat / hero / item terminology profile)
    profile: str = "general"


@dataclass
class CaptureConfig:
    monitor: int = 0  # 0 = screen under the cursor
    live_interval_ms: int = 900
    live_diff_threshold: float = 2.5
    hide_delay_ms: int = 80


@dataclass
class UiConfig:
    language: str = "zh"
    source_lang: str = "en"
    target_lang: str = "zh"
    close_to_tray: bool = True
    start_minimized: bool = False
    autostart: bool = False
    hide_overlay_on_capture: bool = True
    hide_window_after_capture: bool = True
    history_enabled: bool = True


@dataclass
class Config:
    version: int = CONFIG_VERSION
    hotkeys: HotkeyConfig = field(default_factory=HotkeyConfig)
    overlay: OverlayConfig = field(default_factory=OverlayConfig)
    ocr: OcrConfig = field(default_factory=OcrConfig)
    translate: TranslateConfig = field(default_factory=TranslateConfig)
    capture: CaptureConfig = field(default_factory=CaptureConfig)
    ui: UiConfig = field(default_factory=UiConfig)
    installed_models: list[str] = field(default_factory=list)

    # ------------------------------------------------------------------ load/save
    @classmethod
    def load(cls, path: Path | None = None) -> "Config":
        path = path or paths.config_path()
        if not path.exists():
            return cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            log.warning("Could not read config %s: %s", path, exc)
            return cls()
        return cls.from_dict(raw)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Config":
        config = cls()
        for f in fields(cls):
            name = f.name
            if name not in raw:
                continue
            value = raw[name]
            current = getattr(config, name)
            if is_dataclass(current) and isinstance(value, dict):
                for sub in fields(current):
                    if sub.name in value:
                        try:
                            setattr(current, sub.name, _coerce(getattr(current, sub.name), value[sub.name]))
                        except (TypeError, ValueError):
                            log.debug("Ignoring invalid config value %s.%s", name, sub.name)
            elif name == "installed_models" and isinstance(value, list):
                config.installed_models = [str(v) for v in value]
            else:
                try:
                    setattr(config, name, _coerce(current, value))
                except (TypeError, ValueError):
                    log.debug("Ignoring invalid config value %s", name)
        version = int(raw.get("version", 1))
        # v1 kept the overlay on screen for 15 s; the new default (plus Esc /
        # click dismissal) is much less intrusive during a match.
        if version < 2 and config.overlay.auto_hide_seconds == 15:
            config.overlay.auto_hide_seconds = 6
        # v2 used single-modifier Alt shortcuts that conflict with many games and
        # screenshot tools. Migrate untouched defaults to Ctrl+Alt combos.
        if version < 3:
            legacy_defaults = (
                {
                    "capture_region": "Alt+A",
                    "capture_screen": "Alt+X",
                    "toggle_live": "Alt+C",
                    "show_window": "Alt+Q",
                },
                {
                    "capture_region": "Alt+Z",
                    "capture_screen": "Alt+X",
                    "toggle_live": "Alt+C",
                    "show_window": "Alt+Q",
                },
            )
            for old in legacy_defaults:
                if all(getattr(config.hotkeys, key) == value for key, value in old.items()):
                    for key, value in DEFAULT_HOTKEYS.items():
                        setattr(config.hotkeys, key, value)
                    break
        config.version = CONFIG_VERSION
        return config

    def save(self, path: Path | None = None) -> None:
        path = path or paths.config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        data = asdict(self)
        data["version"] = CONFIG_VERSION
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)

    def mark_model_installed(self, model_id: str, installed: bool = True) -> None:
        models = set(self.installed_models)
        if installed:
            models.add(model_id)
        else:
            models.discard(model_id)
        self.installed_models = sorted(models)

    def is_model_marked(self, model_id: str) -> bool:
        return model_id in self.installed_models


def _coerce(old: Any, value: Any) -> Any:
    """Coerce JSON values to the type of the existing field value."""
    if isinstance(old, bool):
        return bool(value)
    if isinstance(old, int) and not isinstance(old, bool):
        return int(value)
    if isinstance(old, float):
        return float(value)
    if isinstance(old, str):
        return str(value)
    return value


_config: Config | None = None


def get_config() -> Config:
    global _config
    if _config is None:
        _config = Config.load()
    return _config


def set_config(config: Config) -> None:
    global _config
    _config = config


def reset_config_cache() -> None:
    global _config
    _config = None
