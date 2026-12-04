"""Filesystem locations used by GameLens.

Everything the app writes (config, downloaded models, logs, history) lives in a
single data directory so that uninstalling is a single folder delete.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from . import __app_name__

PORTABLE_FLAG = "portable.flag"
DATA_ENV = "GAMELENS_DATA_DIR"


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
            return Path(base) / __app_name__
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / __app_name__
    return Path.home() / ".local" / "share" / __app_name__.lower()


def app_data_dir() -> Path:
    """Return the writable data directory (overridable for tests/portable mode)."""
    override = os.environ.get(DATA_ENV)
    if override:
        return Path(override).expanduser().resolve()
    if is_frozen() and (executable_dir() / PORTABLE_FLAG).exists():
        return executable_dir() / "data"
    return _default_data_dir()


def resource_dir() -> Path:
    """Directory that contains bundled read-only resources."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS")) / "gamelens"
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
    for path in (app_data_dir(), models_dir(), ocr_models_dir(), translation_models_dir(), logs_dir(), cache_dir()):
        path.mkdir(parents=True, exist_ok=True)


def is_first_run() -> bool:
    return not config_path().exists()
