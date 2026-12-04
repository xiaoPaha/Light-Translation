"""History page."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..core.history import HistoryEntry, HistoryStore
from ..languages import name_of
from . import theme
from .widgets import EmptyState, Heading, role

if TYPE_CHECKING:  # pragma: no cover
    from ..app import AppController


class HistoryPage(QWidget):
    def __init__(self, controller: "AppController", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.store = HistoryStore()
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 18)
        root.setSpacing(14)
        heading = Heading("历史", "最近的翻译记录，只保存在本机。")
        clear = QPushButton("清空历史")
        role(clear, "ghost")
        clear.clicked.connect(self._clear)
        heading.add_action(clear)
        root.addWidget(heading)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.container = QWidget()
        self.list_layout = QVBoxLayout(self.container)
        self.list_layout.setContentsMargins(0, 0, 6, 0)
        self.list_layout.setSpacing(8)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(self.container)
        root.addWidget(self.scroll, 1)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self.reload()

    def reload(self) -> None:
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        entries = self.store.load(limit=80)
        if not entries:
            self.list_layout.insertWidget(0, EmptyState("史", "还没有记录", "完成一次截图翻译后，记录会出现在这里。"), 1)
            return
        for entry in entries:
            self.list_layout.insertWidget(self.list_layout.count() - 1, _entry_card(entry, self.controller.copy_text))

    def _clear(self) -> None:
        answer = QMessageBox.question(
            self,
            "清空历史",
            "确定清空所有本地翻译记录吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.store.clear()
            self.reload()


def _entry_card(entry: HistoryEntry, copy_callback) -> QFrame:
    card = QFrame()
    card.setProperty("role", "card")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 12, 12, 12)
    layout.setSpacing(6)

    header = QHBoxLayout()
    meta = QLabel(
        time.strftime("%m-%d %H:%M", time.localtime(entry.timestamp))
        + f"  ·  {name_of(entry.source_lang)} → {name_of(entry.target_lang)}"
    )
    meta.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
    header.addWidget(meta)
    header.addStretch(1)
    copy_button = QPushButton("复制译文")
    role(copy_button, "ghost")
    copy_button.clicked.connect(lambda: copy_callback(entry.translated_text))
    header.addWidget(copy_button)
    layout.addLayout(header)

    source = QLabel(entry.source_text.strip().replace("\n", "  /  ")[:400])
    source.setWordWrap(True)
    source.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 11px;")
    layout.addWidget(source)

    translation = QLabel(entry.translated_text.strip().replace("\n", "  /  ")[:400])
    translation.setWordWrap(True)
    translation.setStyleSheet(f"color: {theme.TEXT}; font-size: 13px;")
    layout.addWidget(translation)
    return card
