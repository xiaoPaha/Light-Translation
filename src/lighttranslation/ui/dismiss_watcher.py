"""Dismiss the translation overlay with Esc or a mouse click.

The hooks are *pass-through*: they observe the key/click but never consume it, so
the game still receives Esc or the click. Hooks are installed only while the
overlay is visible, which keeps the input latency overhead negligible.
"""

from __future__ import annotations

import ctypes
import logging
import threading
from ctypes import wintypes

from PySide6.QtCore import QObject, Signal

log = logging.getLogger(__name__)

WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
WM_LBUTTONDOWN = 0x0201
WM_RBUTTONDOWN = 0x0204
WM_MBUTTONDOWN = 0x0207
WM_XBUTTONDOWN = 0x020B
WM_QUIT = 0x0012
VK_ESCAPE = 0x1B

HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class DismissWatcher(QObject):
    dismissed = Signal(str)  # "esc" | "click"

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._thread: threading.Thread | None = None
        self._thread_id: int | None = None
        self._ready = threading.Event()
        self._lock = threading.Lock()
        self._fired = False
        self._want_esc = True
        self._want_click = True

    # ------------------------------------------------------------------ public
    def start(self, *, esc: bool = True, click: bool = True) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._want_esc = bool(esc)
        self._want_click = bool(click)
        if not esc and not click:
            return
        self._fired = False
        self._ready.clear()
        self._thread = threading.Thread(target=self._run, name="LightTranslationDismiss", daemon=True)
        self._thread.start()
        self._ready.wait(0.8)

    def stop(self) -> None:
        thread = self._thread
        if thread is None:
            return
        with self._lock:
            thread_id = self._thread_id
        if thread_id:
            ctypes.windll.user32.PostThreadMessageW(thread_id, WM_QUIT, 0, 0)
        thread.join(1.0)
        self._thread = None
        self._thread_id = None

    # ------------------------------------------------------------------ thread
    def _run(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        user32.SetWindowsHookExW.restype = ctypes.c_void_p
        user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, ctypes.c_void_p, wintypes.DWORD]
        user32.CallNextHookEx.restype = ctypes.c_ssize_t
        user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
        user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

        with self._lock:
            self._thread_id = int(kernel32.GetCurrentThreadId())

        keyboard_hook: int | None = None
        mouse_hook: int | None = None
        self._keyboard_proc_ref = None
        self._mouse_proc_ref = None

        if self._want_esc:
            def keyboard_proc(n_code: int, w_param: int, l_param: int) -> int:
                try:
                    if n_code == 0 and int(w_param) in (WM_KEYDOWN, WM_SYSKEYDOWN) and not self._fired:
                        data = ctypes.cast(l_param, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                        if int(data.vkCode) == VK_ESCAPE:
                            self._fired = True
                            self.dismissed.emit("esc")
                except Exception:  # pragma: no cover - never break the input chain
                    log.debug("Keyboard hook error", exc_info=True)
                return user32.CallNextHookEx(keyboard_hook, n_code, w_param, l_param)

            self._keyboard_proc_ref = HOOKPROC(keyboard_proc)
            keyboard_hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._keyboard_proc_ref, None, 0)
            if not keyboard_hook:
                log.warning("Could not install keyboard hook for overlay dismissal")

        if self._want_click:
            def mouse_proc(n_code: int, w_param: int, l_param: int) -> int:
                try:
                    if (
                        n_code == 0
                        and int(w_param) in (WM_LBUTTONDOWN, WM_RBUTTONDOWN, WM_MBUTTONDOWN, WM_XBUTTONDOWN)
                        and not self._fired
                    ):
                        self._fired = True
                        self.dismissed.emit("click")
                except Exception:  # pragma: no cover
                    log.debug("Mouse hook error", exc_info=True)
                return user32.CallNextHookEx(mouse_hook, n_code, w_param, l_param)

            self._mouse_proc_ref = HOOKPROC(mouse_proc)
            mouse_hook = user32.SetWindowsHookExW(WH_MOUSE_LL, self._mouse_proc_ref, None, 0)
            if not mouse_hook:
                log.warning("Could not install mouse hook for overlay dismissal")

        # Force creation of this thread's message queue before callers may stop us.
        msg = wintypes.MSG()
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        self._ready.set()
        if not keyboard_hook and not mouse_hook:
            return
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            if keyboard_hook:
                user32.UnhookWindowsHookEx(keyboard_hook)
            if mouse_hook:
                user32.UnhookWindowsHookEx(mouse_hook)
            with self._lock:
                self._thread_id = None
