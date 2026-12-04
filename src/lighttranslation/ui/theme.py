"""Dark theme, typography and reusable icon helpers."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap

from .. import paths

# --------------------------------------------------------------------- palette
BG = "#0D1015"
BG_ALT = "#11151C"
SURFACE = "#161B23"
SURFACE_HOVER = "#1C222C"
SURFACE_ACTIVE = "#202836"
BORDER = "#242C38"
BORDER_LIGHT = "#2E3847"
TEXT = "#E8ECF4"
TEXT_DIM = "#9AA4B5"
TEXT_FAINT = "#6B7586"
ACCENT = "#6C8CFF"
ACCENT_HOVER = "#7F9BFF"
ACCENT_SOFT = "#26314A"
GREEN = "#3DDC97"
AMBER = "#F5B84D"
RED = "#F26D6D"
PURPLE = "#A78BFA"

FONT_UI = "Microsoft YaHei UI"
FONT_MONO = "Cascadia Mono"


def font(size: int, weight: QFont.Weight = QFont.Weight.Normal, family: str | None = None) -> QFont:
    f = QFont(family or FONT_UI, size)
    f.setWeight(weight)
    return f


def icon_path(name: str) -> Path:
    return paths.resource_dir() / "assets" / "icons" / name


_CHECK_ICON = icon_path("check.png").as_posix()


def app_icon() -> QIcon:
    icon = QIcon()
    for file_name in ("app.png", "app.ico"):
        path = icon_path(file_name)
        if path.exists():
            icon.addFile(str(path))
    if icon.isNull():
        icon = _fallback_icon()
    return icon


def tray_icon() -> QIcon:
    path = icon_path("tray.png")
    if path.exists():
        return QIcon(str(path))
    return app_icon()


def _fallback_icon() -> QIcon:
    pixmap = QPixmap(QSize(256, 256))
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(ACCENT))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(8, 8, 240, 240, 56, 56)
    painter.setPen(QColor("white"))
    painter.setFont(font(120, QFont.Weight.Bold))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "译")
    painter.end()
    return QIcon(pixmap)


def pixmap_from_path(name: str, size: QSize | None = None) -> QPixmap:
    pixmap = QPixmap(str(icon_path(name)))
    if size and not pixmap.isNull():
        pixmap = pixmap.scaled(size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    return pixmap


STYLESHEET = f"""
* {{
    outline: none;
}}
QWidget {{
    color: {TEXT};
    font-family: "{FONT_UI}";
    font-size: 13px;
    selection-background-color: {ACCENT_SOFT};
    selection-color: {TEXT};
}}
QMainWindow, #Root {{
    background: {BG};
}}
#Sidebar {{
    background: {BG_ALT};
    border-right: 1px solid {BORDER};
}}
#Content {{
    background: {BG};
}}
QLabel[role="title"] {{
    font-size: 22px;
    font-weight: 700;
    color: {TEXT};
}}
QLabel[role="subtitle"] {{
    color: {TEXT_DIM};
    font-size: 12px;
}}
QLabel[role="section"] {{
    color: {TEXT_DIM};
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 1px;
}}
QLabel[role="dim"] {{
    color: {TEXT_DIM};
}}
QLabel[role="faint"] {{
    color: {TEXT_FAINT};
    font-size: 11px;
}}
QLabel[role="badge"] {{
    color: {ACCENT};
    background: {ACCENT_SOFT};
    border-radius: 9px;
    padding: 2px 8px;
    font-size: 11px;
}}
QLabel[role="success"] {{
    color: {GREEN};
    background: rgba(61, 220, 151, 0.10);
    border-radius: 9px;
    padding: 2px 8px;
    font-size: 11px;
}}
QFrame[role="card"] {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 12px;
}}
QFrame[role="cardHover"] {{
    background: {SURFACE_HOVER};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 12px;
}}
QPushButton {{
    background: {SURFACE_HOVER};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 8px;
    padding: 8px 14px;
    color: {TEXT};
}}
QPushButton:hover {{
    background: {SURFACE_ACTIVE};
    border-color: #3A4658;
}}
QPushButton:pressed {{
    background: #141A24;
}}
QPushButton:disabled {{
    color: {TEXT_FAINT};
    background: {SURFACE};
    border-color: {BORDER};
}}
QPushButton[role="primary"] {{
    background: {ACCENT};
    border: 1px solid {ACCENT};
    color: #0B1020;
    font-weight: 600;
}}
QPushButton[role="primary"]:hover {{
    background: {ACCENT_HOVER};
    border-color: {ACCENT_HOVER};
}}
QPushButton[role="primary"]:disabled {{
    background: #2A3550;
    border-color: #2A3550;
    color: #7C88A6;
}}
QPushButton[role="ghost"] {{
    background: transparent;
    border: 1px solid transparent;
    color: {TEXT_DIM};
    padding: 6px 10px;
}}
QPushButton[role="ghost"]:hover {{
    color: {TEXT};
    background: {SURFACE_HOVER};
}}
QPushButton[role="danger"] {{
    background: transparent;
    border: 1px solid #4A2B2B;
    color: {RED};
}}
QPushButton[role="danger"]:hover {{
    background: rgba(242, 109, 109, 0.10);
}}
QLineEdit, QComboBox, QSpinBox, QKeySequenceEdit {{
    background: {BG_ALT};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 8px;
    padding: 7px 10px;
    color: {TEXT};
    min-height: 18px;
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QKeySequenceEdit:focus {{
    border-color: {ACCENT};
}}
QComboBox::drop-down {{
    border: none;
    width: 22px;
}}
QComboBox QAbstractItemView {{
    background: {SURFACE};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 8px;
    padding: 4px;
    selection-background-color: {ACCENT_SOFT};
    selection-color: {TEXT};
    outline: none;
}}
QComboBox QAbstractItemView::item {{
    padding: 6px 8px;
    border-radius: 5px;
}}
QCheckBox {{
    spacing: 8px;
    color: {TEXT};
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid {BORDER_LIGHT};
    background: {BG_ALT};
}}
QCheckBox::indicator:checked {{
    background: {ACCENT};
    border-color: {ACCENT};
    image: url("{_CHECK_ICON}");
}}
QSlider::groove:horizontal {{
    height: 4px;
    background: {BORDER};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
    background: {ACCENT};
}}
QSlider::sub-page:horizontal {{
    background: {ACCENT};
    border-radius: 2px;
}}
QProgressBar {{
    background: {BG_ALT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    height: 8px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    background: {ACCENT};
    border-radius: 3px;
}}
QScrollArea {{
    background: transparent;
    border: none;
}}
QScrollArea > QWidget > QWidget {{
    background: transparent;
}}
QScrollArea > QWidget > QScrollBar {{
    background: transparent;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #2C3543;
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: #3A4658;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
}}
QToolTip {{
    background: {SURFACE};
    color: {TEXT};
    border: 1px solid {BORDER_LIGHT};
    padding: 6px 8px;
    border-radius: 6px;
}}
QMenu {{
    background: {SURFACE};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 10px;
    padding: 6px;
}}
QMenu::item {{
    padding: 7px 22px 7px 12px;
    border-radius: 6px;
}}
QMenu::item:selected {{
    background: {ACCENT_SOFT};
}}
QMenu::separator {{
    height: 1px;
    background: {BORDER};
    margin: 5px 8px;
}}
QSystemTrayIcon {{
    background: transparent;
}}
"""


def apply_theme(app) -> None:
    app.setStyle("Fusion")
    app.setFont(font(10))
    app.setStyleSheet(STYLESHEET)
    icon = app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)
