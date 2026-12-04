"""Application bootstrap and the controller that ties UI, OCR, NMT and tray together."""

from __future__ import annotations

import argparse
import ctypes
import logging
import os
import sys
import webbrowser
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, QTimer
from PySide6.QtGui import QAction, QCursor, QGuiApplication
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import __app_name__, __app_name_zh__, __repo_url__, __version__, paths
from .config import Config, get_config, set_config
from .core import autostart, capture
from .core.capture import ScreenCapture, monitor_under_cursor
from .core.catalog import PACK_BY_ID, TRANSLATION_PACK_BY_ID, is_pack_installed, ModelPack
from .core.history import HistoryStore
from .core.models import remove_pack as remove_model_pack
from .core.pipeline import TranslationPipeline
from .languages import name_of
from .logging_setup import setup_logging
from .ocr.engine import OcrEngine
from .ocr.registry import MissingOcrModel
from .translate.base import MissingTranslationModel
from .translate.service import TranslationService
from .ui import theme
from .ui.dismiss_watcher import DismissWatcher
from .ui.hotkeys import HotkeyManager
from .ui.main_window import MainWindow
from .ui.overlay import TranslationOverlay
from .ui.region_selector import open_region_selector
from .ui.workers import DownloadWorker, LiveWorker, TranslateWorker

log = logging.getLogger(__name__)

SINGLE_INSTANCE_NAME = "LightTranslation-single-instance"


class AppController:
    def __init__(self, app: QApplication, config: Config) -> None:
        self.app = app
        self.config = config
        self.pipeline = TranslationPipeline(
            OcrEngine(config.ocr), TranslationService(config.translate)
        )
        self.capture = ScreenCapture()
        self.history = HistoryStore()
        self.overlay = TranslationOverlay(config.overlay)
        self.window = MainWindow(self)
        self.hotkeys = HotkeyManager()
        self.hotkeys.triggered.connect(self._on_hotkey)
        self.hotkeys.failed.connect(self._on_hotkey_failed)
        self.dismiss_watcher = DismissWatcher()
        self.dismiss_watcher.dismissed.connect(self._on_overlay_dismissed)
        self.overlay.overlay_closed.connect(self.dismiss_watcher.stop)

        self._worker: TranslateWorker | None = None
        self._live: LiveWorker | None = None
        self._download: DownloadWorker | None = None
        self._selector = None
        self._busy = False
        self._last_result = None
        self._last_frame = None
        self._region: QRect | None = None
        self._region_origin = QPoint(0, 0)
        self._region_screen = None
        self._pending_live = False
        self._tray_hint_shown = False
        self._restore_window_after_capture = False
        self._hotkey_failures = 0

        self.window.closed_to_tray.connect(self._on_closed_to_tray)
        self._build_tray()

    # ------------------------------------------------------------------ startup
    def start(self) -> None:
        self._apply_hotkeys()
        self.tray.show()
        if self.config.ui.start_minimized:
            self.window.hide()
        else:
            self.window.show()
        if not self.pipeline.translator.has_any_model():
            QTimer.singleShot(600, self._first_run_hint)
        log.info("Light Translation %s started (data=%s)", __version__, paths.app_data_dir())

    def _first_run_hint(self) -> None:
        self.tray.showMessage(
            __app_name__,
            "还没有本地翻译模型。打开「模型」页面下载 NLLB 多语包即可离线翻译。",
            QSystemTrayIcon.MessageIcon.Information,
            5000,
        )

    def _on_closed_to_tray(self) -> None:
        if not self._tray_hint_shown:
            self._tray_hint_shown = True
            self.tray.showMessage(
                __app_name__,
                "Light Translation 仍在后台运行。使用全局快捷键即可截图翻译。",
                QSystemTrayIcon.MessageIcon.Information,
                3500,
            )

    # ------------------------------------------------------------------ tray
    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(theme.tray_icon(), self.app)
        self.tray.setToolTip(f"{__app_name__} · {__app_name_zh__}")
        menu = QMenu()
        self._act_show = QAction("显示主界面", menu)
        self._act_show.triggered.connect(self.show_window)
        menu.addAction(self._act_show)
        menu.addSeparator()
        self._act_region = QAction("框选翻译", menu)
        self._act_region.triggered.connect(self.start_region_capture)
        menu.addAction(self._act_region)
        self._act_screen = QAction("全屏翻译", menu)
        self._act_screen.triggered.connect(self.start_screen_capture)
        menu.addAction(self._act_screen)
        self._act_live = QAction("实时翻译", menu)
        self._act_live.setCheckable(True)
        self._act_live.triggered.connect(lambda checked: self.toggle_live())
        menu.addAction(self._act_live)
        self._act_overlay = QAction("重新显示译文", menu)
        self._act_overlay.triggered.connect(self.show_last_overlay)
        menu.addAction(self._act_overlay)
        self._act_hide_overlay = QAction("隐藏译文浮层", menu)
        self._act_hide_overlay.triggered.connect(self.overlay.clear)
        menu.addAction(self._act_hide_overlay)
        menu.addSeparator()
        self._act_models = QAction("模型管理", menu)
        self._act_models.triggered.connect(self.show_models_page)
        menu.addAction(self._act_models)
        self._act_settings = QAction("设置", menu)
        self._act_settings.triggered.connect(lambda: self.show_page(3))
        menu.addAction(self._act_settings)
        menu.addSeparator()
        self._act_quit = QAction("退出", menu)
        self._act_quit.triggered.connect(self.quit)
        menu.addAction(self._act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        self._refresh_tray_shortcuts()

    def _tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show_window()

    def _refresh_tray_shortcuts(self) -> None:
        hotkeys = self.config.hotkeys
        self._act_region.setText(f"框选翻译（{hotkeys.capture_region}）")
        self._act_screen.setText(f"全屏翻译（{hotkeys.capture_screen}）")
        self._act_live.setText(f"实时翻译（{hotkeys.toggle_live}）")

    # ------------------------------------------------------------------ hotkeys
    def _bindings(self) -> dict[str, str]:
        hotkeys = self.config.hotkeys
        return {
            "capture_region": hotkeys.capture_region,
            "capture_screen": hotkeys.capture_screen,
            "toggle_live": hotkeys.toggle_live,
            "show_window": hotkeys.show_window,
        }

    def _apply_hotkeys(self) -> None:
        self.hotkeys.apply(self._bindings())

    def _on_hotkey(self, action: str) -> None:
        if action == "capture_region":
            self.start_region_capture()
        elif action == "capture_screen":
            self.start_screen_capture()
        elif action == "toggle_live":
            self.toggle_live()
        elif action == "show_window":
            self.show_window()

    def _on_hotkey_failed(self, action: str, sequence: str) -> None:
        log.warning("Hotkey failed: %s (%s)", action, sequence)
        self._hotkey_failures += 1
        self.window.translate_page.set_status(
            f"快捷键注册失败：{sequence or action}（可能被其他程序占用）"
        )
        if self._hotkey_failures == 1:
            QTimer.singleShot(
                900,
                lambda: self.notify(
                    "快捷键被占用",
                    "有全局快捷键注册失败，请到「设置 → 快捷键」中换一个组合。",
                ),
            )

    def _hide_window_for_capture(self) -> None:
        self._restore_window_after_capture = self.window.isVisible()
        if self._restore_window_after_capture:
            self.window.hide()

    def _restore_window(self, *, force: bool = False) -> None:
        if not self._restore_window_after_capture:
            return
        self._restore_window_after_capture = False
        if force or not self.config.ui.hide_window_after_capture:
            self.window.show()

    # ------------------------------------------------------------------ capture
    def start_region_capture(self) -> None:
        if self._live is not None:
            self.notify("实时翻译进行中", "请先停止实时翻译。")
            return
        if self._busy:
            return
        self.overlay.clear()
        self._hide_window_for_capture()
        self._selector = open_region_selector()
        self._selector.region_selected.connect(self._on_region_selected)
        self._selector.cancelled.connect(self._on_region_cancelled)

    def _on_region_selected(self, rect: QRect, origin: QPoint, screen) -> None:
        self._selector = None
        self._region = QRect(rect)
        self._region_origin = QPoint(origin)
        self._region_screen = screen or QGuiApplication.primaryScreen()
        self._refresh_tray_shortcuts()
        if self._pending_live:
            self._pending_live = False
            self._start_live()
            return
        delay = max(30, self.config.capture.hide_delay_ms)
        QTimer.singleShot(delay, self._capture_region_now)

    def _on_region_cancelled(self) -> None:
        self._selector = None
        self._pending_live = False
        self._restore_window(force=True)

    def _capture_region_now(self) -> None:
        if self._region is None:
            return
        try:
            frame = self.capture.grab(
                self._region.x(), self._region.y(), self._region.width(), self._region.height()
            )
        except Exception as exc:  # noqa: BLE001
            self._restore_window(force=True)
            self.notify("截图失败", str(exc))
            return
        self._restore_window()
        self._translate_frame(frame, self._region, self._region_origin, self._region_screen)

    def start_screen_capture(self) -> None:
        if self._live is not None:
            self.notify("实时翻译进行中", "请先停止实时翻译。")
            return
        if self._busy:
            return
        self.overlay.clear()
        self._hide_window_for_capture()
        try:
            monitor = monitor_under_cursor()
        except Exception as exc:  # noqa: BLE001
            self._restore_window(force=True)
            self.notify("无法获取屏幕信息", str(exc))
            return
        cursor = QCursor.pos()
        screen = QGuiApplication.screenAt(cursor) or QGuiApplication.primaryScreen()
        self._region = QRect(monitor.left, monitor.top, monitor.width, monitor.height)
        self._region_origin = QPoint(monitor.left, monitor.top)
        self._region_screen = screen
        delay = max(30, self.config.capture.hide_delay_ms)
        QTimer.singleShot(delay, self._capture_region_now)

    # ------------------------------------------------------------------ translate
    def _check_ready(self) -> bool:
        if not self.pipeline.translator.has_any_model():
            self.show_window()
            self.show_models_page()
            self.notify("缺少翻译模型", "请先下载 NLLB-200 多语包后再翻译。")
            return False
        return True

    def _translate_frame(self, frame, region: QRect, origin: QPoint, screen, *, use_cache: bool = False) -> None:
        if self._busy:
            return
        if not self._check_ready():
            return
        self._busy = True
        self.window.set_busy(True, "正在识别并翻译…")
        worker = TranslateWorker(
            self.pipeline,
            frame,
            self.config.ui.source_lang,
            self.config.ui.target_lang,
            use_cache=use_cache,
        )
        self._worker = worker
        worker.result_ready.connect(
            lambda result, image: self._on_result(result, image, region, origin, screen)
        )
        worker.failed.connect(self._on_translate_failed)
        worker.finished.connect(self._on_worker_finished)
        worker.start()

    def _on_result(self, result, frame, region: QRect, origin: QPoint, screen) -> None:
        self._busy = False
        self.window.set_busy(False)
        self._last_result = result
        self._last_frame = frame
        self._region = QRect(region)
        self._region_origin = QPoint(origin)
        self._region_screen = screen
        self.overlay.present(result, region, origin, screen or QGuiApplication.primaryScreen())
        self._start_overlay_watcher()
        self.window.set_result(result, frame)
        if self.config.ui.history_enabled:
            self.history.append_result(result)
        log.info(
            "Translated %d lines %s->%s in %.0f ms (%s)",
            len(result.lines),
            result.source_lang,
            result.target_lang,
            result.total_ms,
            result.engine_label,
        )

    def _on_translate_failed(self, message: str) -> None:
        self._busy = False
        self.window.set_busy(False, "翻译失败")
        self.window.notify_error(message)
        if "缺少" in message or "模型" in message:
            self.show_window()
            self.show_models_page()
        self.notify("翻译失败", message[:220])

    def _on_worker_finished(self) -> None:
        worker = self._worker
        self._worker = None
        self._busy = False
        if worker is not None:
            worker.deleteLater()

    def show_last_overlay(self) -> None:
        if self._last_result is None or self._region is None:
            self.notify("暂无译文", "先完成一次截图翻译。")
            return
        screen = self._region_screen or QGuiApplication.primaryScreen()
        self.overlay.present(self._last_result, self._region, self._region_origin, screen)
        self._start_overlay_watcher()

    # ------------------------------------------------------------------ live
    def toggle_live(self) -> None:
        if self._live is not None:
            self.stop_live()
            return
        if not self._check_ready():
            return
        if self._region is None:
            self._pending_live = True
            self.notify("实时翻译", "先框选一块要持续翻译的区域。")
            self.start_region_capture()
            return
        self._start_live()

    def _start_live(self) -> None:
        if self._live is not None or self._region is None:
            return
        self.window.set_busy(False)
        worker = LiveWorker(
            self.pipeline,
            self._region,
            self.config.ui.source_lang,
            self.config.ui.target_lang,
            interval_ms=self.config.capture.live_interval_ms,
            diff_threshold=self.config.capture.live_diff_threshold,
        )
        self._live = worker
        worker.result_ready.connect(self._on_live_result)
        worker.failed.connect(self._on_live_failed)
        worker.tick.connect(lambda text: self.window.status_line.setText(f"实时 · {text}"))
        worker.start()
        self.window.set_live(True)
        self._act_live.setChecked(True)
        self.tray.showMessage(
            __app_name__, "实时翻译已开启，浮层会自动跟随文字变化。", QSystemTrayIcon.MessageIcon.Information, 2500
        )

    def stop_live(self) -> None:
        worker = self._live
        self._live = None
        if worker is not None:
            worker.stop()
            worker.wait(15000)
            worker.deleteLater()
        self.window.set_live(False)
        self._act_live.setChecked(False)
        self.overlay.clear()

    def _on_live_result(self, result, frame) -> None:
        screen = self._region_screen or QGuiApplication.primaryScreen()
        if self._region is not None:
            self.overlay.present(result, self._region, self._region_origin, screen)
            self._start_overlay_watcher()
        self.window.set_result(result, frame)

    # ------------------------------------------------------------------ overlay dismissal
    def _start_overlay_watcher(self) -> None:
        config = self.config.overlay
        self.dismiss_watcher.start(esc=config.dismiss_on_esc, click=config.dismiss_on_click)

    def _on_overlay_dismissed(self, reason: str) -> None:
        if not self.overlay.isVisible():
            return
        self.overlay.clear()
        self.window.translate_page.set_status(
            "译文浮层已关闭（Esc）" if reason == "esc" else "译文浮层已关闭（点击）"
        )

    def _on_live_failed(self, message: str) -> None:
        self.stop_live()
        self.window.notify_error(message)
        self.notify("实时翻译已停止", message[:220])

    # ------------------------------------------------------------------ window/pages
    def show_window(self) -> None:
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()

    def show_page(self, index: int) -> None:
        self.show_window()
        self.window.show_page(index)

    def show_models_page(self) -> None:
        self.show_page(1)

    def set_languages(self, source: str, target: str) -> None:
        self.config.ui.source_lang = source
        self.config.ui.target_lang = target
        self.config.translate.target_lang = target
        self.config.save()
        if self._live is not None:
            self.stop_live()

    def set_profile(self, profile: str) -> None:
        profile = profile if profile in ("general", "dota2") else "general"
        self.config.translate.profile = profile
        if profile == "dota2":
            self.config.ui.target_lang = "zh"
            self.config.translate.target_lang = "zh"
        self.config.save()
        if self._live is not None:
            self.stop_live()
        self.window.translate_page.refresh_profile()
        self.window.refresh_model_state()

    def show_dota_profile(self) -> None:
        self.set_profile("dota2")
        self.show_page(0)

    # ------------------------------------------------------------------ models
    def download_pack(self, pack_id: str) -> None:
        if self._download is not None:
            self.notify("正在下载", "请等待当前任务完成或取消。")
            return
        pack = PACK_BY_ID.get(pack_id)
        if pack is None:
            return
        worker = DownloadWorker(pack)
        self._download = worker
        worker.progress.connect(self.window.models_page.update_progress)
        worker.completed.connect(self._on_download_completed)
        worker.failed.connect(self._on_download_failed)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def cancel_download(self) -> None:
        if self._download is not None:
            self._download.cancel()

    def _on_download_completed(self, pack_id: str) -> None:
        self._download = None
        self.window.models_page.finish_download(pack_id)
        self.config.mark_model_installed(pack_id, True)
        self.config.save()
        self.pipeline.translator.reset()
        self.window.refresh_model_state()
        self.notify("模型已安装", f"「{PACK_BY_ID[pack_id].name_zh}」下载完成，现在可以离线翻译了。")

    def _on_download_failed(self, message: str) -> None:
        pack_id = self._download.pack.id if self._download else ""
        self._download = None
        if "取消" in message:
            self.window.models_page.finish_download(pack_id)
            return
        self.window.models_page.fail_download(pack_id, message)

    def remove_pack(self, pack_id: str) -> None:
        pack = PACK_BY_ID.get(pack_id)
        if pack is None or pack.bundled:
            return
        remove_model_pack(pack)
        self.config.mark_model_installed(pack_id, False)
        self.config.save()
        self.pipeline.translator.reset()
        self.window.refresh_model_state()
        self.notify("模型已删除", pack.name_zh)

    # ------------------------------------------------------------------ settings
    def apply_settings(self) -> None:
        config = self.config
        config.save()
        self.pipeline.ocr = OcrEngine(config.ocr)
        self.pipeline.translator.config = config.translate
        self.pipeline.translator.reset()
        self.overlay.config = config.overlay
        self._apply_hotkeys()
        self._refresh_tray_shortcuts()
        self.window.refresh_hotkeys()
        self.window.refresh_model_state()
        autostart.set_enabled(config.ui.autostart)
        if self._live is not None:
            self.stop_live()
        if not config.ui.autostart and autostart.is_enabled():
            autostart.set_enabled(False)

    # ------------------------------------------------------------------ utility
    def copy_text(self, text: str) -> None:
        QGuiApplication.clipboard().setText(text)
        self.window.translate_page.set_status("已复制到剪贴板")
        self.notify("已复制", text[:80])

    def open_models_dir(self) -> None:
        self._open_path(paths.models_dir())

    def open_data_dir(self) -> None:
        self._open_path(paths.app_data_dir())

    def _open_path(self, path: Path) -> None:
        try:
            path.mkdir(parents=True, exist_ok=True)
            os.startfile(str(path))  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001
            self.notify("无法打开目录", str(exc))

    def open_url(self, url: str) -> None:
        webbrowser.open(url)

    def notify(self, title: str, message: str) -> None:
        try:
            self.tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 3000)
        except Exception:  # pragma: no cover
            log.debug("Tray notification failed")

    def quit(self) -> None:
        if self._live is not None:
            self.stop_live()
        if self._download is not None:
            self._download.cancel()
            self._download.wait(3000)
        worker = self._worker
        if worker is not None:
            worker.wait(8000)
            self._worker = None
            self._busy = False
        self.dismiss_watcher.stop()
        self.hotkeys.stop()
        self.capture.close()
        self.overlay.clear()
        self.tray.hide()
        self.window.force_close()
        self.app.quit()


# --------------------------------------------------------------------------- CLI
def run_self_test() -> int:
    """Headless smoke test used by CI / packaging checks.

    Results are printed and also written to ``<data>/self-test.log`` so the
    windowed .exe can be verified from a terminal (it has no console attached).
    """
    setup_logging()
    import cv2
    import numpy as np

    from .ocr.engine import OcrEngine
    from .translate.base import MissingTranslationModel
    from .translate.service import TranslationService

    output: list[str] = []

    def log_line(message: str) -> None:
        # A windowed PyInstaller build has no stdout; never crash on print().
        if sys.stdout is not None:
            print(message)
        output.append(message)

    def finish(code: int) -> int:
        try:
            target = paths.app_data_dir() / "self-test.log"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("\n".join(output) + "\n", encoding="utf-8")
        except OSError:
            pass
        return code

    sample = paths.resource_dir() / "assets" / "selftest_en.png"
    frame = cv2.imread(str(sample), cv2.IMREAD_COLOR)
    if frame is None:
        frame = np.full((200, 900, 3), 24, dtype=np.uint8)
        cv2.putText(frame, "Inventory Gold 1245", (30, 90), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (240, 240, 240), 3)

    log_line(f"Light Translation {__version__} self-test")
    log_line(f"data dir: {paths.app_data_dir()}")
    try:
        ocr = OcrEngine().recognize(frame, "en")
    except Exception as exc:  # noqa: BLE001
        log_line(f"OCR FAILED: {exc}")
        return finish(2)
    log_line(f"OCR: {len(ocr.lines)} lines in {ocr.elapsed_ms:.0f} ms")
    for line in ocr.lines:
        log_line(f"  {line.text}  ({line.confidence:.2f})")
    if not ocr.lines:
        log_line("OCR produced no text")
        return finish(3)

    try:
        from .translate.dota import prepare as prepare_dota

        for source_text, expected in (
            ("gg", "打得不错"),
            ("[All] Player: b", "[All] Player: 撤"),
            ("Player: cm missing", "Player: 水晶室女 敌人不见了"),
        ):
            actual = prepare_dota(source_text).direct
            if actual != expected:
                log_line(f"DOTA2 profile FAILED: {source_text!r} -> {actual!r}")
                return finish(5)
        log_line("DOTA2 profile: ok")
    except Exception as exc:  # noqa: BLE001
        log_line(f"DOTA2 profile FAILED: {exc}")
        return finish(5)

    try:
        service = TranslationService()
        if not service.has_any_model():
            log_line("translation model not installed (skipped)")
            return finish(0)
        log_line(f"translation backend: {service.describe('en', 'zh')}")
        result = service.translate([ocr.lines[0].text], "en", "zh")
        log_line(f"translation: {result[0]}")
    except MissingTranslationModel:
        log_line("translation model not installed (skipped)")
    except Exception as exc:  # noqa: BLE001
        log_line(f"TRANSLATION FAILED: {exc}")
        return finish(4)
    return finish(0)


def _enable_windows_taskbar_icon() -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LightTranslation.ScreenshotTranslator")
    except Exception:  # pragma: no cover
        pass


def _acquire_single_instance(app: QApplication, on_show) -> QLocalServer | bool | None:
    """Return the server, ``False`` to continue without single-instance, or ``None`` if another instance handled it."""
    server = QLocalServer(app)
    QLocalServer.removeServer(SINGLE_INSTANCE_NAME)
    if not server.listen(SINGLE_INSTANCE_NAME):
        error = server.errorString()
        socket = QLocalSocket()
        socket.connectToServer(SINGLE_INSTANCE_NAME)
        if socket.waitForConnected(800):
            socket.write(b"show")
            socket.waitForBytesWritten(800)
            socket.disconnectFromServer()
            return None
        # Sandboxes and locked-down systems can forbid local sockets; keep running.
        log.warning("Single-instance server unavailable (%s); continuing without it.", error)
        return False

    def handle_connection() -> None:
        connection = server.nextPendingConnection()
        if connection is None:
            return
        connection.readyRead.connect(lambda: _on_show_message(connection, on_show))
        if connection.bytesAvailable():
            _on_show_message(connection, on_show)

    server.newConnection.connect(handle_connection)
    return server


def _on_show_message(connection, on_show) -> None:
    try:
        connection.readAll()
    finally:
        connection.disconnectFromServer()
    on_show()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lighttranslation", description="Light Translation screenshot translator")
    parser.add_argument("--version", action="store_true", help="print version and exit")
    parser.add_argument("--self-test", action="store_true", help="run a headless OCR/NMT smoke test")
    parser.add_argument("--smoke-test", action="store_true", help="start the GUI and exit after two seconds")
    parser.add_argument("--debug", action="store_true", help="verbose logging")
    parser.add_argument("--data-dir", type=str, default="", help="override the data directory")
    args, _unknown = parser.parse_known_args(argv)

    if args.data_dir:
        os.environ[paths.DATA_ENV] = args.data_dir

    if args.version:
        print(__version__)
        return 0
    if args.self_test:
        return run_self_test()

    setup_logging(args.debug)
    capture.set_dpi_awareness()
    _enable_windows_taskbar_icon()
    paths.ensure_dirs()

    set_config(Config.load())
    config = get_config()

    app = QApplication(sys.argv[:1])
    app.setApplicationName(__app_name__)
    app.setApplicationDisplayName(f"{__app_name__} · {__app_name_zh__}")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("LightTranslation")
    app.setQuitOnLastWindowClosed(False)
    theme.apply_theme(app)

    controller = AppController(app, config)
    instance = _acquire_single_instance(app, controller.show_window)
    if instance is None:
        log.info("Another instance is already running; asked it to show.")
        return 0

    controller.start()
    if args.smoke_test:
        QTimer.singleShot(2500, controller.quit)
    return app.exec()
