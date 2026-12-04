"""Main translation page."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..languages import label_of, source_languages, target_languages
from . import theme
from .widgets import Badge, Card, EmptyState, Heading, LineCard, PreviewWidget, role

if TYPE_CHECKING:  # pragma: no cover
    from ..app import AppController


class TranslatePage(QWidget):
    def __init__(self, controller: "AppController", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._cards: list[LineCard] = []
        self._last_frame = None
        self._build()

    # ------------------------------------------------------------------ build
    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 18)
        root.setSpacing(16)

        self.heading = Heading("截图翻译", "框选游戏画面，本地识别、本地翻译，全程离线。")
        self.hotkey_badge = Badge("Ctrl+Alt+A", "badge")
        self.heading.add_action(self.hotkey_badge)
        root.addWidget(self.heading)

        toolbar = Card(padding=12, spacing=8)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(_label("源语言"))
        self.source_combo = QComboBox()
        self.source_combo.setMinimumWidth(170)
        self.source_combo.currentIndexChanged.connect(self._languages_changed)
        row.addWidget(self.source_combo)
        arrow = QLabel("→")
        arrow.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 15px;")
        row.addWidget(arrow)
        row.addWidget(_label("译为"))
        self.target_combo = QComboBox()
        self.target_combo.setMinimumWidth(145)
        self.target_combo.currentIndexChanged.connect(self._languages_changed)
        row.addWidget(self.target_combo)
        row.addWidget(_label("模式"))
        self.profile_combo = QComboBox()
        self.profile_combo.addItem("通用翻译", "general")
        self.profile_combo.addItem("DOTA2 对局", "dota2")
        self.profile_combo.setMinimumWidth(132)
        self.profile_combo.currentIndexChanged.connect(self._profile_changed)
        row.addWidget(self.profile_combo)
        row.addStretch(1)

        self.btn_region = QPushButton("框选翻译")
        role(self.btn_region, "primary")
        self.btn_region.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_region.clicked.connect(self.controller.start_region_capture)
        row.addWidget(self.btn_region)

        self.btn_screen = QPushButton("全屏翻译")
        self.btn_screen.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_screen.clicked.connect(self.controller.start_screen_capture)
        row.addWidget(self.btn_screen)

        self.btn_live = QPushButton("实时翻译")
        self.btn_live.setCheckable(True)
        self.btn_live.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_live.clicked.connect(self.controller.toggle_live)
        row.addWidget(self.btn_live)
        toolbar.add_layout(row)
        self.profile_hint = QLabel(
            "DOTA2 模式：保留昵称与频道前缀；按 DOTA2 语境翻译缩写、英雄、物品、击杀播报，"
            "并保留脏话语气。"
        )
        self.profile_hint.setWordWrap(True)
        self.profile_hint.setStyleSheet(f"color: {theme.AMBER}; font-size: 11px;")
        self.profile_hint.hide()
        toolbar.add(self.profile_hint)
        root.addWidget(toolbar)

        self.banner = QFrameBanner()
        self.banner.action.clicked.connect(lambda: self.controller.show_models_page())
        root.addWidget(self.banner)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(10)

        preview_card = Card(padding=12, spacing=8)
        preview_header = QHBoxLayout()
        preview_title = QLabel("画面预览")
        preview_title.setStyleSheet("font-size: 12px; font-weight: 600;")
        preview_header.addWidget(preview_title)
        preview_header.addStretch(1)
        self.preview_hint = QLabel("识别到的文字将以高亮框标出")
        self.preview_hint.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
        preview_header.addWidget(self.preview_hint)
        preview_card.add_layout(preview_header)
        self.preview = PreviewWidget()
        preview_card.add(self.preview)
        splitter.addWidget(preview_card)

        result_card = Card(padding=12, spacing=8)
        result_header = QHBoxLayout()
        result_title = QLabel("译文")
        result_title.setStyleSheet("font-size: 12px; font-weight: 600;")
        result_header.addWidget(result_title)
        self.count_badge = Badge("0 行", "badge")
        result_header.addWidget(self.count_badge)
        result_header.addStretch(1)
        self.btn_copy_all = QPushButton("复制全文")
        role(self.btn_copy_all, "ghost")
        self.btn_copy_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_copy_all.clicked.connect(self._copy_all)
        self.btn_copy_all.setEnabled(False)
        result_header.addWidget(self.btn_copy_all)
        result_card.add_layout(result_header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setContentsMargins(0, 0, 4, 0)
        self.results_layout.setSpacing(8)
        self.results_layout.addStretch(1)
        self.scroll.setWidget(self.results_container)
        result_card.add(self.scroll)
        splitter.addWidget(result_card)
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 4)
        splitter.setSizes([640, 420])
        root.addWidget(splitter, 1)

        footer = QHBoxLayout()
        footer.setSpacing(10)
        self.status = QLabel("就绪 · 等待截图")
        self.status.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 11px;")
        footer.addWidget(self.status)
        self.spinner = QProgressBar()
        self.spinner.setRange(0, 0)
        self.spinner.setFixedSize(80, 4)
        self.spinner.hide()
        footer.addWidget(self.spinner)
        footer.addStretch(1)
        self.engine_badge = Badge("未加载翻译模型", "badge")
        footer.addWidget(self.engine_badge)
        root.addLayout(footer)

        self._empty = EmptyState("译", "还没有截图", "按全局快捷键框选区域，或点击上方按钮。")
        self.results_layout.insertWidget(0, self._empty, 1)
        self._refresh_language_combos()
        self.refresh_hotkeys()
        self.refresh_model_state()

    # ------------------------------------------------------------------ state
    def _refresh_language_combos(self) -> None:
        config = self.controller.config
        self.source_combo.blockSignals(True)
        self.target_combo.blockSignals(True)
        self.source_combo.clear()
        self.source_combo.addItem("自动检测", "auto")
        for lang in source_languages():
            self.source_combo.addItem(label_of(lang.code), lang.code)
        for lang in target_languages():
            self.target_combo.addItem(label_of(lang.code), lang.code)
        index = self.source_combo.findData(config.ui.source_lang)
        self.source_combo.setCurrentIndex(max(0, index))
        index = self.target_combo.findData(config.ui.target_lang)
        self.target_combo.setCurrentIndex(max(0, index))
        self.profile_combo.blockSignals(True)
        index = self.profile_combo.findData(config.translate.profile)
        self.profile_combo.setCurrentIndex(max(0, index))
        self.profile_combo.blockSignals(False)
        self.source_combo.blockSignals(False)
        self.target_combo.blockSignals(False)
        self.source_combo.setToolTip("自动检测目前支持英语、俄语、泰语等；缅甸语请手动选择。")
        self._apply_profile_state(config.translate.profile)

    def refresh_hotkeys(self) -> None:
        hotkeys = self.controller.config.hotkeys
        self.hotkey_badge.setText(f"{hotkeys.capture_region} 框选")
        self.btn_region.setToolTip(f"框选屏幕区域并翻译（{hotkeys.capture_region}）")
        self.btn_screen.setToolTip(f"翻译鼠标所在屏幕（{hotkeys.capture_screen}）")
        self.btn_live.setToolTip(f"持续监听同一区域并翻译（{hotkeys.toggle_live}）")

    def refresh_model_state(self) -> None:
        service = self.controller.pipeline.translator
        has_model = service.has_any_model()
        self.banner.setVisible(not has_model)
        self.engine_badge.setText(
            service.describe(self.controller.config.ui.source_lang, self.controller.config.ui.target_lang)
            if has_model
            else "未安装翻译模型"
        )
        if has_model:
            self.engine_badge.setProperty("role", "success")
            self.engine_badge.style().unpolish(self.engine_badge)
            self.engine_badge.style().polish(self.engine_badge)

    def set_live(self, active: bool) -> None:
        self.btn_live.blockSignals(True)
        self.btn_live.setChecked(active)
        self.btn_live.setText("停止实时" if active else "实时翻译")
        self.btn_live.blockSignals(False)
        self.btn_region.setEnabled(not active)
        self.btn_screen.setEnabled(not active)
        if active:
            self.status.setText("实时翻译中 · 移动到游戏窗口即可")
        else:
            self.status.setText("实时翻译已停止")

    def set_busy(self, busy: bool, text: str = "") -> None:
        self.spinner.setVisible(busy)
        self.btn_region.setEnabled(not busy and not self.btn_live.isChecked())
        self.btn_screen.setEnabled(not busy and not self.btn_live.isChecked())
        if text:
            self.status.setText(text)

    def set_status(self, text: str) -> None:
        self.status.setText(text)

    def show_result(self, result, frame) -> None:
        self._last_frame = frame
        self._clear_cards()
        boxes = [QRect(line.box.x, line.box.y, line.box.w, line.box.h) for line in result.lines]
        self.preview.set_frame(frame, boxes)
        if not result.lines:
            placeholder = EmptyState("空", "没有识别到文字", "试试放大游戏 UI，或换一个源语言。")
            self.results_layout.insertWidget(0, placeholder, 1)
            self._empty = placeholder
            self.count_badge.setText("0 行")
            self.btn_copy_all.setEnabled(False)
            self.status.setText(f"未识别到文字 · {result.total_ms:.0f} ms")
            return
        for index, line in enumerate(result.lines, start=1):
            card = LineCard(index)
            card.set_line(
                index,
                line.source,
                line.translation,
                line.confidence,
                result.source_lang,
                getattr(line, "note", ""),
            )
            card.copy_requested.connect(self.controller.copy_text)
            self.results_layout.insertWidget(self.results_layout.count() - 1, card)
            self._cards.append(card)
        self.count_badge.setText(f"{len(result.lines)} 行")
        self.btn_copy_all.setEnabled(True)
        self.status.setText(
            f"OCR {result.ocr_ms:.0f} ms · 翻译 {result.translate_ms:.0f} ms · 共 {result.total_ms:.0f} ms"
        )
        engine = result.engine_label or "本地模型"
        self.engine_badge.setText(engine)
        self.engine_badge.setProperty("role", "success")
        self.engine_badge.style().unpolish(self.engine_badge)
        self.engine_badge.style().polish(self.engine_badge)

    def _clear_cards(self) -> None:
        for card in self._cards:
            card.deleteLater()
        self._cards.clear()
        while self.results_layout.count() > 1:
            item = self.results_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    # ------------------------------------------------------------------ events
    def _languages_changed(self) -> None:
        source = self.source_combo.currentData()
        target = self.target_combo.currentData()
        if source and target:
            self.controller.set_languages(source, target)

    def _profile_changed(self) -> None:
        profile = str(self.profile_combo.currentData() or "general")
        self.controller.set_profile(profile)
        self._apply_profile_state(profile)
        self.refresh_model_state()

    def _apply_profile_state(self, profile: str) -> None:
        dota = profile == "dota2"
        self.profile_hint.setVisible(dota)
        self.target_combo.setEnabled(not dota)
        if dota:
            self.target_combo.blockSignals(True)
            index = self.target_combo.findData("zh")
            self.target_combo.setCurrentIndex(max(0, index))
            self.target_combo.blockSignals(False)
            self.status.setText("DOTA2 模式已启用 · 建议源语言选“自动检测”")
        else:
            self.status.setText("就绪 · 等待截图")
        self.refresh_model_state()

    def refresh_profile(self) -> None:
        profile = self.controller.config.translate.profile
        self.profile_combo.blockSignals(True)
        index = self.profile_combo.findData(profile)
        self.profile_combo.setCurrentIndex(max(0, index))
        self.profile_combo.blockSignals(False)
        self._apply_profile_state(profile)

    def _copy_all(self) -> None:
        texts = "\n".join(card.copy_source_text() for card in self._cards)
        if texts:
            self.controller.copy_text(texts)
            self.status.setText("已复制全部译文")

    def show_banner(self, visible: bool) -> None:
        self.banner.setVisible(visible)


def _label(text: str) -> QLabel:
    label = QLabel(text)
    label.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 12px;")
    return label


class QFrameBanner(QWidget):
    """Inline notice with an action button."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        from PySide6.QtWidgets import QFrame, QLabel

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        frame = QFrame()
        frame.setStyleSheet(
            f"QFrame {{ background: rgba(245, 184, 77, 0.08); border: 1px solid rgba(245, 184, 77, 0.25); border-radius: 10px; }}"
        )
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(14, 9, 10, 9)
        layout.setSpacing(10)
        icon = QLabel("!")
        icon.setFixedSize(20, 20)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(
            f"background: {theme.AMBER}; color: #1A1206; border-radius: 10px; font-weight: 700;"
        )
        layout.addWidget(icon)
        text = QLabel("还没有本地翻译模型。下载 NLLB 多语包（含泰语 / 俄语 / 缅甸语）后即可离线翻译。")
        text.setWordWrap(True)
        text.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px;")
        layout.addWidget(text, 1)
        self.action = QPushButton("去下载")
        role(self.action, "primary")
        self.action.setCursor(Qt.CursorShape.PointingHandCursor)
        self.action.setFixedWidth(82)
        layout.addWidget(self.action)
        outer.addWidget(frame)
