"""Full-screen region selector with a dimmed backdrop."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..core.capture import cursor_position, monitor_under_cursor
from . import theme


class RegionSelector(QWidget):
    region_selected = Signal(QRect, QPoint, object)  # physical rect, screen origin, QScreen
    cancelled = Signal()

    def __init__(self, screen) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self._screen = screen
        self._dpr = float(screen.devicePixelRatio() or 1.0)
        self._monitor = monitor_under_cursor()
        self._origin = QPoint(self._monitor.left, self._monitor.top)
        self._start: QPoint | None = None
        self._current: QPoint | None = None
        self._dragging = False
        self._finished = False
        self.setGeometry(screen.geometry())
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    # ------------------------------------------------------------------ events
    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self.activateWindow()
        self.raise_()
        self.setFocus(Qt.FocusReason.ActiveWindowFocusReason)
        self.grabKeyboard()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self._cancel()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._start = event.position().toPoint()
            self._current = self._start
            self._dragging = True
            self.update()
        elif event.button() == Qt.MouseButton.RightButton:
            self._cancel()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._dragging:
            self._current = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton or not self._dragging:
            return
        self._dragging = False
        self._current = event.position().toPoint()
        rect = self._selection()
        if rect.width() < 8 or rect.height() < 8:
            self._cancel()
            return
        self._finished = True
        physical = QRect(
            self._origin.x() + int(round(rect.x() * self._dpr)),
            self._origin.y() + int(round(rect.y() * self._dpr)),
            int(round(rect.width() * self._dpr)),
            int(round(rect.height() * self._dpr)),
        )
        self.releaseKeyboard()
        self.close()
        self.region_selected.emit(physical, self._origin, self._screen)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        full = self.rect()
        dim = QColor(4, 6, 10, 150)
        selection = self._selection()
        if selection.isEmpty():
            painter.fillRect(full, dim)
        else:
            painter.fillRect(QRect(full.x(), full.y(), full.width(), selection.y()), dim)
            painter.fillRect(
                QRect(full.x(), selection.y() + selection.height(), full.width(), full.height() - selection.bottom())
                ,
                dim,
            )
            painter.fillRect(QRect(full.x(), selection.y(), selection.x(), selection.height()), dim)
            painter.fillRect(
                QRect(selection.x() + selection.width(), selection.y(), full.width() - selection.right(), selection.height()),
                dim,
            )
            painter.setPen(QPen(QColor(theme.ACCENT), 2))
            painter.drawRoundedRect(selection.adjusted(0, 0, -1, -1), 4, 4)
            label = f"{int(selection.width() * self._dpr)} × {int(selection.height() * self._dpr)}"
            font = QFont(theme.FONT_UI)
            font.setPixelSize(13)
            painter.setFont(font)
            metrics = painter.fontMetrics()
            text_width = metrics.horizontalAdvance(label) + 18
            label_rect = QRectF(selection.x(), max(8, selection.y() - 30), text_width, 24)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(20, 26, 36, 230))
            painter.drawRoundedRect(label_rect, 6, 6)
            painter.setPen(QColor(theme.TEXT))
            painter.drawText(label_rect, int(Qt.AlignmentFlag.AlignCenter), label)

        # Instruction pill.
        hint = "拖动选择要翻译的区域　·　Esc 取消"
        font = QFont(theme.FONT_UI)
        font.setPixelSize(14)
        painter.setFont(font)
        metrics = painter.fontMetrics()
        pill_width = metrics.horizontalAdvance(hint) + 36
        pill = QRectF((full.width() - pill_width) / 2, 28, pill_width, 38)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(14, 18, 25, 220))
        painter.drawRoundedRect(pill, 19, 19)
        painter.setPen(QColor(theme.TEXT))
        painter.drawText(pill, int(Qt.AlignmentFlag.AlignCenter), hint)
        painter.end()

    # ------------------------------------------------------------------ helpers
    def _selection(self) -> QRect:
        if self._start is None or self._current is None:
            return QRect()
        return QRect(self._start, self._current).normalized()

    def _cancel(self) -> None:
        if self._finished:
            return
        self._finished = True
        self.releaseKeyboard()
        self.close()
        self.cancelled.emit()

    def closeEvent(self, event) -> None:  # noqa: N802
        if not self._finished:
            self._finished = True
            self.cancelled.emit()
        super().closeEvent(event)


def open_region_selector(screen=None) -> RegionSelector:
    if screen is None:
        x, y = cursor_position()
        screen = QGuiApplication.screenAt(QPoint(x, y)) or QGuiApplication.primaryScreen()
    selector = RegionSelector(screen)
    selector.show()
    return selector
