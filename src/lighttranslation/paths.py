"""Filesystem locations used by Light Translation.

Everything the app writes (config, downloaded models, logs, history) lives in a
single data directory so that uninstalling is a single folder delete.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

PORTABLE_FLAG = "portable.flag"
DATA_DIR_NAME = "LightTranslation"
LEGACY_DATA_DIR_NAMES = ("GameLens",)
DATA_ENV = "LIGHTTRANSLATION_DATA_DIR"
LEGACY_DATA_ENV = "GAMELENS_DATA_DIR"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def executable_dir() -> Path:
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def _default_data_dir() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            return Path(base) / DATA_DIR_NAME
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / DATA_DIR_NAME
    return Path.home() / ".local" / "share" / DATA_DIR_NAME.lower()


def app_data_dir() -> Path:
    """Return the writable data directory (overridable for tests/portable mode)."""
    override = os.environ.get(DATA_ENV) or os.environ.get(LEGACY_DATA_ENV)
    if override:
        return Path(override).expanduser().resolve()
    if is_frozen() and (executable_dir() / PORTABLE_FLAG).exists():
        return executable_dir() / "data"
    return _default_data_dir()


def migrate_legacy_data_dir() -> None:
    """Move a pre-rename ``%LOCALAPPDATA%\\GameLens`` directory to the new name.

    The rename is atomic (same volume) so a 650 MB NLLB model does not need to be
    downloaded again after upgrading from the GameLens release.
    """
    if os.environ.get(DATA_ENV) or os.environ.get(LEGACY_DATA_ENV):
        return
    if is_frozen() and (executable_dir() / PORTABLE_FLAG).exists():
        return
    target = _default_data_dir()
    if target.exists():
        return
    for legacy_name in LEGACY_DATA_DIR_NAMES:
        legacy = target.parent / legacy_name
        if legacy.exists():
            try:
                legacy.rename(target)
            except OSError:
                pass
            return


def resource_dir() -> Path:
    """Directory that contains bundled read-only resources."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS")) / "lighttranslation"
    return Path(__file__).resolve().parent


def bundled_models_dir() -> Path:
    return resource_dir() / "assets" / "models"


def models_dir() -> Path:
    return app_data_dir() / "models"


def ocr_models_dir() -> Path:
    return models_dir() / "ocr"


def translation_models_dir() -> Path:
    return models_dir() / "translation"


def config_path() -> Path:
    return app_data_dir() / "config.json"


def history_path() -> Path:
    return app_data_dir() / "history.jsonl"


def logs_dir() -> Path:
    return app_data_dir() / "logs"


def cache_dir() -> Path:
    return app_data_dir() / "cache"


def ensure_dirs() -> None:
    migrate_legacy_data_dir()
    for path in (app_data_dir(), models_dir(), ocr_models_dir(), translation_models_dir(), logs_dir(), cache_dir()):
        path.mkdir(parents=True, exist_ok=True)


def is_first_run() -> bool:
    return not config_path().exists()
