"""Reusable widgets for the Light Translation interface."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..languages import get_language
from . import theme


def role(widget: QWidget, name: str) -> QWidget:
    widget.setProperty("role", name)
    return widget


class Card(QFrame):
    def __init__(self, parent: QWidget | None = None, *, padding: int = 16, spacing: int = 10) -> None:
        super().__init__(parent)
        role(self, "card")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(padding, padding, padding, padding)
        self._layout.setSpacing(spacing)

    def layout(self) -> QVBoxLayout:  # type: ignore[override]
        return self._layout

    def add(self, widget: QWidget) -> None:
        self._layout.addWidget(widget)

    def add_layout(self, layout) -> None:
        self._layout.addLayout(layout)


class Heading(QWidget):
    """Page header: title, subtitle and an optional action widget."""

    def __init__(self, title: str, subtitle: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(3)
        self.title = QLabel(title)
        role(self.title, "title")
        self.subtitle = QLabel(subtitle)
        role(self.subtitle, "subtitle")
        self.subtitle.setWordWrap(True)
        text_layout.addWidget(self.title)
        text_layout.addWidget(self.subtitle)
        layout.addLayout(text_layout, 1)
        self.actions = QHBoxLayout()
        self.actions.setSpacing(8)
        layout.addLayout(self.actions)

    def add_action(self, widget: QWidget) -> None:
        self.actions.addWidget(widget)


class Badge(QLabel):
    def __init__(self, text: str = "", kind: str = "badge", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        role(self, kind)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)


class NavButton(QAbstractButton):
    def __init__(self, icon_char: str, text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._icon_char = icon_char
        self._text = text
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(46)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(190, 46)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(10, 3, -10, -3)
        checked = self.isChecked()
        hover = self.underMouse()
        if checked or hover:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.ACCENT_SOFT) if checked else QColor(theme.SURFACE_HOVER))
            painter.drawRoundedRect(rect, 9, 9)
        if checked:
            painter.setBrush(QColor(theme.ACCENT))
            painter.drawRoundedRect(QRectF(rect.x(), rect.y() + 12, 3, rect.height() - 24), 1.5, 1.5)

        icon_rect = QRect(rect.x() + 12, rect.y() + (rect.height() - 26) // 2, 26, 26)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.ACCENT) if checked else QColor(theme.BORDER_LIGHT))
        painter.drawRoundedRect(icon_rect, 7, 7)
        icon_font = QFont(theme.FONT_UI)
        icon_font.setPixelSize(13)
        icon_font.setWeight(QFont.Weight.Bold)
        painter.setFont(icon_font)
        painter.setPen(QColor("#0B1020") if checked else QColor(theme.TEXT_DIM))
        painter.drawText(icon_rect, int(Qt.AlignmentFlag.AlignCenter), self._icon_char)

        label_font = QFont(theme.FONT_UI)
        label_font.setPixelSize(13)
        label_font.setWeight(QFont.Weight.DemiBold if checked else QFont.Weight.Normal)
        painter.setFont(label_font)
        painter.setPen(QColor(theme.TEXT) if checked else QColor(theme.TEXT_DIM))
        painter.drawText(
            QRect(icon_rect.right() + 10, rect.y(), rect.width() - 58, rect.height()),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            self._text,
        )
        painter.end()


class PreviewWidget(QWidget):
    """Shows the last screenshot with translated boxes drawn on top."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap: QPixmap | None = None
        self._boxes: list[QRect] = []
        self._source_size = QSize(0, 0)
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def clear(self) -> None:
        self._pixmap = None
        self._boxes.clear()
        self.update()

    def set_frame(self, frame_bgr: np.ndarray, boxes: list[QRect]) -> None:
        if frame_bgr is None or frame_bgr.size == 0:
            self.clear()
            return
        rgb = np.ascontiguousarray(frame_bgr[:, :, ::-1])
        height, width = rgb.shape[:2]
        image = QImage(rgb.data, width, height, width * 3, QImage.Format.Format_RGB888).copy()
        self._pixmap = QPixmap.fromImage(image)
        self._boxes = boxes
        self._source_size = QSize(width, height)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        path = QPainterPath()
        path.addRoundedRect(QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5), 10, 10)
        painter.setClipPath(path)
        painter.fillPath(path, QColor("#0A0D12"))

        if self._pixmap is None or self._pixmap.isNull():
            painter.setPen(QColor(theme.TEXT_FAINT))
            font = QFont(theme.FONT_UI)
            font.setPixelSize(34)
            painter.setFont(font)
            painter.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), "译")
            font.setPixelSize(12)
            painter.setFont(font)
            painter.setPen(QColor(theme.TEXT_DIM))
            hint = QRect(rect.x(), rect.y() + rect.height() // 2 + 26, rect.width(), 24)
            painter.drawText(
                hint,
                int(Qt.AlignmentFlag.AlignHCenter),
                "按全局快捷键框选游戏画面，或点击「框选翻译」",
            )
            painter.end()
            return

        pixmap_size = self._pixmap.size()
        scaled = pixmap_size.scaled(rect.size(), Qt.AspectRatioMode.KeepAspectRatio)
        offset_x = rect.x() + (rect.width() - scaled.width()) // 2
        offset_y = rect.y() + (rect.height() - scaled.height()) // 2
        target = QRect(offset_x, offset_y, scaled.width(), scaled.height())
        painter.drawPixmap(target, self._pixmap)
        if self._source_size.width() and self._boxes:
            sx = scaled.width() / self._source_size.width()
            sy = scaled.height() / self._source_size.height()
            painter.setPen(QPen(QColor(theme.ACCENT), 1.4))
            painter.setBrush(QColor(108, 140, 255, 34))
            for box in self._boxes:
                mapped = QRect(
                    offset_x + int(box.x() * sx),
                    offset_y + int(box.y() * sy),
                    max(2, int(box.width() * sx)),
                    max(2, int(box.height() * sy)),
                )
                painter.drawRoundedRect(mapped, 3, 3)
        painter.setClipping(False)
        painter.setPen(QColor(theme.TEXT_FAINT))
        font = QFont(theme.FONT_UI)
        font.setPixelSize(10)
        painter.setFont(font)
        painter.drawText(
            rect.adjusted(10, 0, -10, -6),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom),
            f"{self._source_size.width()} × {self._source_size.height()}",
        )
        painter.end()


class LineCard(QFrame):
    copy_requested = Signal(str)

    def __init__(self, index: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        role(self, "card")
        self.setStyleSheet(
            f"QFrame[role='card'] {{ background: {theme.SURFACE}; border: 1px solid {theme.BORDER}; border-radius: 10px; }}"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 10, 10)
        layout.setSpacing(3)

        top = QHBoxLayout()
        top.setSpacing(8)
        self.number = QLabel(f"{index:02d}")
        self.number.setFixedWidth(22)
        self.number.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.number.setStyleSheet(f"color: {theme.ACCENT}; font-weight: 700; font-size: 11px;")
        top.addWidget(self.number)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        self.translation = QLabel("")
        self.translation.setWordWrap(True)
        self.translation.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.translation.setStyleSheet(f"color: {theme.TEXT}; font-size: 15px; font-weight: 600;")
        self.source = QLabel("")
        self.source.setWordWrap(True)
        self.source.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 12px;")
        self.note = QLabel("")
        self.note.setWordWrap(True)
        self.note.setStyleSheet(f"color: {theme.AMBER}; font-size: 11px;")
        self.note.hide()
        text_layout.addWidget(self.translation)
        text_layout.addWidget(self.source)
        text_layout.addWidget(self.note)
        top.addLayout(text_layout, 1)

        self.copy_button = QPushButton("复制")
        role(self.copy_button, "ghost")
        self.copy_button.setFixedWidth(52)
        self.copy_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_button.clicked.connect(lambda: self.copy_requested.emit(self.translation.text()))
        top.addWidget(self.copy_button, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(top)

    def set_line(
        self,
        index: int,
        source: str,
        translation: str,
        confidence: float,
        lang: str,
        note: str = "",
    ) -> None:
        self.number.setText(f"{index:02d}")
        self.translation.setText(translation)
        name = get_language(lang).name_zh if lang else ""
        confidence_text = f" · {confidence * 100:.0f}%" if confidence else ""
        self.source.setText(f"{source}{confidence_text}" if not name else f"{name} · {source}")
        self.note.setText(note)
        self.note.setVisible(bool(note))
        self.copy_button.setToolTip("复制译文")

    def copy_source_text(self) -> str:
        return self.translation.text()


class EmptyState(QWidget):
    def __init__(self, icon: str, title: str, hint: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(6)
        icon_label = QLabel(icon)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet(f"font-size: 30px; color: {theme.BORDER_LIGHT};")
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {theme.TEXT_DIM};")
        hint_label = QLabel(hint)
        hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint_label.setWordWrap(True)
        hint_label.setStyleSheet(f"font-size: 12px; color: {theme.TEXT_FAINT};")
        layout.addWidget(icon_label)
        layout.addWidget(title_label)
        layout.addWidget(hint_label)


class ModelRow(QFrame):
    """One row on the model page."""

    action_clicked = Signal(str, str)  # pack id, action

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        role(self, "card")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)
        text_layout = QVBoxLayout()
        text_layout.setSpacing(3)
        self.title = QLabel("")
        self.title.setStyleSheet("font-size: 13px; font-weight: 600;")
        self.description = QLabel("")
        self.description.setWordWrap(True)
        self.description.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 11px;")
        self.meta = QLabel("")
        self.meta.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
        text_layout.addWidget(self.title)
        text_layout.addWidget(self.description)
        text_layout.addWidget(self.meta)
        layout.addLayout(text_layout, 1)

        self.progress = QProgressBar()
        self.progress.setFixedWidth(150)
        self.progress.setFixedHeight(6)
        self.progress.hide()
        layout.addWidget(self.progress, 0, Qt.AlignmentFlag.AlignVCenter)

        self.action = QPushButton("下载")
        self.action.setFixedWidth(92)
        self.action.setCursor(Qt.CursorShape.PointingHandCursor)
        self.action.clicked.connect(self._on_action)
        layout.addWidget(self.action, 0, Qt.AlignmentFlag.AlignVCenter)
        self._pack_id = ""
        self._action = "install"
        self._state = "available"

    def _on_action(self) -> None:
        self.action_clicked.emit(self._pack_id, self._action)

    def configure(
        self,
        pack_id: str,
        title: str,
        description: str,
        meta: str,
        state: str,
        *,
        action_text: str = "",
        action: str = "install",
        progress: float | None = None,
    ) -> None:
        self._pack_id = pack_id
        self._state = state
        self._action = action
        self.title.setText(title)
        self.description.setText(description)
        self.meta.setText(meta)
        if state == "downloading":
            self._action = "cancel"
            self.action.setText("取消")
            self.action.setProperty("role", "danger")
            self.progress.show()
            self.progress.setValue(int((progress or 0) * 100))
            self.action.setEnabled(True)
        else:
            self.action.setText(action_text)
            self.action.setProperty("role", "primary" if action in ("install", "enable") else "ghost")
            self.progress.hide()
            self.action.setEnabled(action in ("install", "remove", "enable", "cancel"))
        self.action.style().unpolish(self.action)
        self.action.style().polish(self.action)

    def set_progress(self, fraction: float) -> None:
        self.progress.setValue(int(max(0.0, min(1.0, fraction)) * 100))

    @property
    def pack_id(self) -> str:
        return self._pack_id


class SidebarStatus(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 8, 20, 18)
        layout.setSpacing(4)
        self.status = QLabel("就绪")
        self.status.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
        self.version = QLabel("v0.1.0 · MIT")
        self.version.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 10px;")
        layout.addWidget(self.status)
        layout.addWidget(self.version)
