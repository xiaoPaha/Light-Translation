"""Global hotkeys via Win32 RegisterHotKey on a dedicated message thread.

Using a dedicated thread avoids depending on Qt's native event filter API, and
keeps working while the main window is hidden in the tray.
"""

from __future__ import annotations

import ctypes
import logging
import threading
from ctypes import wintypes

from PySide6.QtCore import QObject, Signal

log = logging.getLogger(__name__)

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

_MODIFIERS = {
    "CTRL": MOD_CONTROL,
    "CONTROL": MOD_CONTROL,
    "ALT": MOD_ALT,
    "SHIFT": MOD_SHIFT,
    "WIN": MOD_WIN,
    "SUPER": MOD_WIN,
    "META": MOD_WIN,
}

_KEYS = {
    "SPACE": 0x20,
    "TAB": 0x09,
    "ENTER": 0x0D,
    "RETURN": 0x0D,
    "ESC": 0x1B,
    "ESCAPE": 0x1B,
    "BACKSPACE": 0x08,
    "INSERT": 0x2D,
    "DELETE": 0x2E,
    "HOME": 0x24,
    "END": 0x23,
    "PAGEUP": 0x21,
    "PAGEDOWN": 0x22,
    "UP": 0x26,
    "DOWN": 0x28,
    "LEFT": 0x25,
    "RIGHT": 0x27,
    "PRINTSCREEN": 0x2C,
    "PAUSE": 0x13,
    "CAPSLOCK": 0x14,
    "NUMLOCK": 0x90,
    "SCROLLLOCK": 0x91,
}
for _i in range(1, 25):
    _KEYS[f"F{_i}"] = 0x6F + _i


def parse_hotkey(sequence: str) -> tuple[int, int] | None:
    """Parse ``"Ctrl+Alt+Z"`` into (modifiers, virtual-key). Returns None if invalid."""
    if not sequence or not sequence.strip():
        return None
    tokens = [token.strip().upper() for token in sequence.split("+") if token.strip()]
    if not tokens:
        return None
    key_token = tokens[-1]
    modifiers = 0
    for token in tokens[:-1]:
        modifiers |= _MODIFIERS.get(token, 0)
    if key_token in _KEYS:
        vk = _KEYS[key_token]
    elif len(key_token) == 1 and key_token.isalnum():
        vk = ord(key_token)
    elif key_token.startswith("F") and key_token[1:].isdigit() and 1 <= int(key_token[1:]) <= 24:
        vk = 0x6F + int(key_token[1:])
    else:
        return None
    return modifiers, vk


def normalize_hotkey(sequence: str) -> str:
    parsed = parse_hotkey(sequence)
    if not parsed:
        return sequence
    modifiers, vk = parsed
    parts = []
    if modifiers & MOD_CONTROL:
        parts.append("Ctrl")
    if modifiers & MOD_ALT:
        parts.append("Alt")
    if modifiers & MOD_SHIFT:
        parts.append("Shift")
    if modifiers & MOD_WIN:
        parts.append("Win")
    for name, code in _KEYS.items():
        if code == vk and len(name) > 1:
            parts.append(name if not name.startswith("F") else name)
            break
    else:
        parts.append(chr(vk).upper())
    return "+".join(parts)


class HotkeyManager(QObject):
    triggered = Signal(str)
    failed = Signal(str, str)
    registered = Signal(list)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._thread: threading.Thread | None = None
        self._thread_id: int | None = None
        self._ready = threading.Event()
        self._lock = threading.Lock()

    def apply(self, bindings: dict[str, str]) -> None:
        """(Re)register all hotkeys. ``bindings`` maps action name to sequence."""
        self.stop()
        parsed: dict[str, tuple[int, int]] = {}
        for action, sequence in bindings.items():
            item = parse_hotkey(sequence)
            if item is None:
                self.failed.emit(action, sequence)
            else:
                parsed[action] = item
        self._ready.clear()
        self._thread = threading.Thread(
            target=self._run, args=(parsed,), name="LightTranslationHotkeys", daemon=True
        )
        self._thread.start()
        self._ready.wait(timeout=2.0)

    def stop(self) -> None:
        thread = self._thread
        if thread is None:
            return
        with self._lock:
            thread_id = self._thread_id
        if thread_id:
            ctypes.windll.user32.PostThreadMessageW(thread_id, WM_QUIT, 0, 0)
        thread.join(timeout=2.0)
        self._thread = None
        self._thread_id = None

    # ------------------------------------------------------------------ thread
    def _run(self, bindings: dict[str, tuple[int, int]]) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        with self._lock:
            self._thread_id = int(kernel32.GetCurrentThreadId())
        id_to_action: dict[int, str] = {}
        registered: list[str] = []
        for index, (action, (modifiers, vk)) in enumerate(bindings.items(), start=1):
            hotkey_id = 1000 + index
            if user32.RegisterHotKey(None, hotkey_id, modifiers | MOD_NOREPEAT, vk):
                id_to_action[hotkey_id] = action
                registered.append(action)
            else:
                log.warning("Hotkey registration failed: %s", action)
                self.failed.emit(action, "")
        self.registered.emit(registered)
        self._ready.set()

        msg = wintypes.MSG()
        try:
            while True:
                result = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if result <= 0:
                    break
                if msg.message == WM_HOTKEY:
                    action = id_to_action.get(int(msg.wParam), "")
                    if action:
                        self.triggered.emit(action)
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            for hotkey_id in id_to_action:
                user32.UnregisterHotKey(None, hotkey_id)
            with self._lock:
                self._thread_id = None
