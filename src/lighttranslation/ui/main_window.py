"""Main window with sidebar navigation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QCloseEvent, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..languages import name_of
from . import theme
from .about_page import AboutPage
from .history_page import HistoryPage
from .models_page import ModelsPage
from .settings_page import SettingsPage
from .translate_page import TranslatePage
from .widgets import NavButton

if TYPE_CHECKING:  # pragma: no cover
    from ..app import AppController


class MainWindow(QMainWindow):
    closed_to_tray = Signal()

    def __init__(self, controller: "AppController") -> None:
        super().__init__()
        self.controller = controller
        self._force_close = False
        self._tray_hint_shown = False
        self.setWindowTitle("Light Translation · 轻译")
        self.setMinimumSize(1040, 700)
        self.resize(1240, 800)
        self.setWindowIcon(theme.app_icon())
        self._build()

    def _build(self) -> None:
        central = QWidget()
        central.setObjectName("Root")
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(214)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 22, 14, 10)
        side_layout.setSpacing(6)

        logo_row = QHBoxLayout()
        logo_row.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(theme.app_icon().pixmap(38, 38))
        logo.setFixedSize(38, 38)
        logo_row.addWidget(logo)
        text_layout = QVBoxLayout()
        text_layout.setSpacing(0)
        title = QLabel("Light Translation")
        title.setStyleSheet("font-size: 15px; font-weight: 700; letter-spacing: 0.4px;")
        subtitle = QLabel("轻译")
        subtitle.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 10px; letter-spacing: 2px;")
        text_layout.addWidget(title)
        text_layout.addWidget(subtitle)
        logo_row.addLayout(text_layout)
        logo_row.addStretch(1)
        side_layout.addLayout(logo_row)
        side_layout.addSpacing(18)

        self.nav_buttons: list[NavButton] = []
        self.stack = QStackedWidget()
        self.stack.setObjectName("Content")

        self.translate_page = TranslatePage(self.controller)
        self.models_page = ModelsPage(self.controller)
        self.history_page = HistoryPage(self.controller)
        self.settings_page = SettingsPage(self.controller)
        self.about_page = AboutPage(self.controller)
        for index, (label, icon, page) in enumerate(
            (
                ("翻译", "译", self.translate_page),
                ("模型", "模", self.models_page),
                ("历史", "史", self.history_page),
                ("设置", "设", self.settings_page),
                ("关于", "信", self.about_page),
            )
        ):
            button = NavButton(icon, label)
            button.clicked.connect(lambda _checked=False, i=index: self.show_page(i))
            side_layout.addWidget(button)
            self.nav_buttons.append(button)
            self.stack.addWidget(page)

        side_layout.addStretch(1)
        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet(f"background: {theme.BORDER};")
        side_layout.addWidget(divider)
        self.status_line = QLabel("就绪")
        self.status_line.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 10px; padding: 6px 4px;")
        self.status_line.setWordWrap(True)
        side_layout.addWidget(self.status_line)
        version = QLabel(f"v{__version__} · 本地离线")
        version.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 10px; padding: 0 4px 4px 4px;")
        side_layout.addWidget(version)

        layout.addWidget(sidebar)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.show_page(0)

    # ------------------------------------------------------------------ nav
    def show_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
        if index == 0:
            self.translate_page.refresh_model_state()
        elif index == 1:
            self.models_page.refresh()
        elif index == 2:
            self.history_page.reload()
        elif index == 3:
            self.settings_page.load_from_config()

    # ------------------------------------------------------------------ state
    def set_result(self, result, frame) -> None:
        self.translate_page.show_result(result, frame)
        self.status_line.setText(
            f"{name_of(result.source_lang)} → {name_of(result.target_lang)} · "
            f"{len(result.lines)} 行 · {result.total_ms:.0f} ms"
        )

    def set_busy(self, busy: bool, text: str = "") -> None:
        self.translate_page.set_busy(busy, text)
        if busy:
            self.status_line.setText(text or "处理中…")

    def set_live(self, active: bool) -> None:
        self.translate_page.set_live(active)
        self.status_line.setText("实时翻译中" if active else "就绪")

    def refresh_models(self) -> None:
        self.models_page.refresh()

    def refresh_hotkeys(self) -> None:
        self.translate_page.refresh_hotkeys()

    def refresh_model_state(self) -> None:
        self.translate_page.refresh_model_state()

    def show_models_page(self) -> None:
        self.show_page(1)

    def notify_error(self, message: str) -> None:
        self.translate_page.set_status(f"出错：{message[:160]}")

    # ------------------------------------------------------------------ window
    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        tray_available = QSystemTrayIcon.isSystemTrayAvailable()
        if self._force_close or not self.controller.config.ui.close_to_tray or not tray_available:
            event.accept()
            return
        event.ignore()
        self.hide()
        self.closed_to_tray.emit()

    def force_close(self) -> None:
        self._force_close = True
        self.close()
