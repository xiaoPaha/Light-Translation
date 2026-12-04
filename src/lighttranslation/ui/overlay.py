"""Click-through overlay that paints translations on top of the captured area."""

from __future__ import annotations

import ctypes
import logging

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QGuiApplication, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from ..core.types import PipelineResult
from ..languages import get_language
from . import theme

log = logging.getLogger(__name__)

WDA_EXCLUDEFROMCAPTURE = 0x00000011


class TranslationOverlay(QWidget):
    overlay_closed = Signal()

    def __init__(self, config) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.config = config
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._result: PipelineResult | None = None
        self._region = QRect()
        self._dpr = 1.0
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    # ------------------------------------------------------------------ public
    def present(
        self,
        result: PipelineResult,
        region_phys: QRect,
        screen_phys_origin: QPoint,
        screen,
    ) -> None:
        """Show ``result`` over ``region_phys`` (absolute physical pixels)."""
        self._result = result
        self._dpr = float(screen.devicePixelRatio() or 1.0)
        logical_x = screen.geometry().x() + int(round((region_phys.x() - screen_phys_origin.x()) / self._dpr))
        logical_y = screen.geometry().y() + int(round((region_phys.y() - screen_phys_origin.y()) / self._dpr))
        width = max(1, int(round(region_phys.width() / self._dpr)))
        height = max(1, int(round(region_phys.height() / self._dpr)))
        self._region = QRect(logical_x, logical_y, width, height)
        self.setGeometry(self._region)
        self.update()
        self.show()
        self.raise_()
        self._apply_capture_exclusion()
        if self.config.auto_hide_seconds > 0:
            self._hide_timer.start(int(self.config.auto_hide_seconds * 1000))
        else:
            self._hide_timer.stop()

    def clear(self) -> None:
        self._hide_timer.stop()
        self._result = None
        self.hide()

    def keep_visible(self) -> None:
        if self.config.auto_hide_seconds > 0:
            self._hide_timer.start(int(self.config.auto_hide_seconds * 1000))

    def hideEvent(self, event) -> None:  # noqa: N802
        self._hide_timer.stop()
        self.overlay_closed.emit()
        super().hideEvent(event)

    # ------------------------------------------------------------------ painting
    def paintEvent(self, event) -> None:  # noqa: N802
        if self._result is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        painter.scale(1.0 / self._dpr, 1.0 / self._dpr)
        alpha = int(255 * max(0, min(100, self.config.background_opacity)) / 100)
        for line in self._result.lines:
            rect = QRectF(line.box.x, line.box.y, line.box.w, line.box.h)
            self._paint_line(painter, rect, line.translation, line.source, alpha)
        painter.end()

    def _paint_line(self, painter: QPainter, rect: QRectF, translation: str, source: str, alpha: int) -> None:
        if not translation:
            return
        background = QColor(8, 11, 16, alpha)
        path = QPainterPath()
        path.addRoundedRect(rect.adjusted(1, 1, -1, -1), 6, 6)
        painter.fillPath(path, background)
        painter.setPen(QPen(QColor(108, 140, 255, 70), 1.2))
        painter.drawPath(path)

        padding = max(4.0, rect.height() * 0.10)
        inner = rect.adjusted(padding, padding * 0.5, -padding, -padding * 0.5)
        show_source = self.config.show_original and rect.height() >= 26
        if show_source:
            source_rect = QRectF(inner.x(), inner.y(), inner.width(), inner.height() * 0.38)
            translation_rect = QRectF(inner.x(), inner.y() + inner.height() * 0.38, inner.width(), inner.height() * 0.62)
        else:
            source_rect = QRectF()
            translation_rect = inner

        if show_source and source:
            source_size = max(7, int(rect.height() * 0.26 * self.config.font_scale))
            source_font = QFont(theme.FONT_UI)
            source_font.setPixelSize(source_size)
            painter.setFont(source_font)
            painter.setPen(QColor(154, 164, 181, 220))
            painter.drawText(
                source_rect,
                int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine),
                self._elide(source, source_font, source_rect.width()),
            )

        size = max(8, int(rect.height() * (0.40 if show_source else 0.55) * self.config.font_scale))
        text = translation
        while size > 8:
            font = QFont(theme.FONT_UI)
            font.setPixelSize(size)
            font.setWeight(QFont.Weight.DemiBold)
            metrics = QFontMetrics(font)
            bound = metrics.boundingRect(
                translation_rect.toRect(),
                int(Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignCenter),
                text,
            )
            if bound.height() <= translation_rect.height() and bound.width() <= translation_rect.width():
                break
            size -= 1
        font = QFont(theme.FONT_UI)
        font.setPixelSize(max(8, size))
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.setPen(QColor(238, 243, 255, 245))
        painter.drawText(
            translation_rect,
            int(Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignCenter),
            text,
        )

    @staticmethod
    def _elide(text: str, font: QFont, width: float) -> str:
        metrics = QFontMetrics(font)
        return metrics.elidedText(text, Qt.TextElideMode.ElideRight, int(max(10, width)))

    # ------------------------------------------------------------------ windows
    def _apply_capture_exclusion(self) -> None:
        try:
            hwnd = int(self.winId())
            ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
        except Exception:  # pragma: no cover - older Windows builds
            log.debug("SetWindowDisplayAffinity unsupported")



