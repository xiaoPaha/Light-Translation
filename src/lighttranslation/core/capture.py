"""Screen capture (mss) and Windows monitor helpers."""

from __future__ import annotations

import ctypes
import logging
import threading
from ctypes import wintypes
from dataclasses import dataclass

import mss
import numpy as np

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Monitor:
    index: int  # 1-based, matches mss
    left: int
    top: int
    width: int
    height: int

    @property
    def right(self) -> int:
        return self.left + self.width

    @property
    def bottom(self) -> int:
        return self.top + self.height

    def contains(self, x: int, y: int) -> bool:
        return self.left <= x < self.right and self.top <= y < self.bottom


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def set_dpi_awareness() -> bool:
    """Enable per-monitor DPI awareness before Qt is initialised."""
    try:
        # PER_MONITOR_AWARE_V2 = -4
        if ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return True
    except Exception:  # pragma: no cover - older Windows
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return True
    except Exception:  # pragma: no cover
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
        return True
    except Exception:  # pragma: no cover
        return False


def cursor_position() -> tuple[int, int]:
    point = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
    return int(point.x), int(point.y)


def monitor_under_cursor() -> Monitor:
    """Physical rectangle of the monitor containing the mouse cursor."""
    x, y = cursor_position()
    monitor = ctypes.windll.user32.MonitorFromPoint(
        POINT(x, y), 2  # MONITOR_DEFAULTTONEAREST
    )
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    if not ctypes.windll.user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        raise OSError("GetMonitorInfoW failed")
    rect = info.rcMonitor
    return Monitor(1, rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)


def list_monitors() -> list[Monitor]:
    monitors: list[Monitor] = []
    with mss.mss() as sct:
        for index, monitor in enumerate(sct.monitors[1:], start=1):
            monitors.append(
                Monitor(index, int(monitor["left"]), int(monitor["top"]), int(monitor["width"]), int(monitor["height"]))
            )
    return monitors


def monitor_at(x: int, y: int, monitors: list[Monitor] | None = None) -> Monitor:
    for monitor in monitors or list_monitors():
        if monitor.contains(x, y):
            return monitor
    return monitor_under_cursor()


class ScreenCapture:
    """Thread-safe wrapper around mss.

    ``mss`` instances are not thread safe, so a lock guards every grab. Each
    capture creates a fresh instance if needed (cheap), and live mode reuses one.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._sct: mss.mss | None = None

    def _ensure(self) -> mss.mss:
        if self._sct is None:
            self._sct = mss.mss()
        return self._sct

    def close(self) -> None:
        with self._lock:
            if self._sct is not None:
                try:
                    self._sct.close()
                finally:
                    self._sct = None

    def grab(self, x: int, y: int, width: int, height: int) -> np.ndarray:
        left = max(-32000, int(x))
        top = max(-32000, int(y))
        width = max(1, int(width))
        height = max(1, int(height))
        with self._lock:
            shot = self._ensure().grab({"left": left, "top": top, "width": width, "height": height})
            frame = np.asarray(shot, dtype=np.uint8)
        # mss returns BGRA; drop alpha.
        return np.ascontiguousarray(frame[:, :, :3])

    def grab_monitor(self, monitor: Monitor) -> np.ndarray:
        return self.grab(monitor.left, monitor.top, monitor.width, monitor.height)

    def grab_cursor_screen(self) -> tuple[np.ndarray, Monitor]:
        monitor = monitor_under_cursor()
        return self.grab_monitor(monitor), monitor

    def grab_region(self, rect) -> np.ndarray:
        return self.grab(rect[0], rect[1], rect[2], rect[3])

    def __enter__(self) -> "ScreenCapture":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
