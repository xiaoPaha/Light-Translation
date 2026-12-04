"""Settings page."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QKeySequenceEdit,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..config import DEFAULT_HOTKEYS, Config
from ..core.catalog import is_pack_installed, TRANSLATION_PACK_BY_ID
from ..languages import label_of, target_languages
from . import theme
from .hotkeys import normalize_hotkey, parse_hotkey
from .widgets import Card, Heading, role

if TYPE_CHECKING:  # pragma: no cover
    from ..app import AppController


class SettingsPage(QWidget):
    def __init__(self, controller: "AppController", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._build()
        self.load_from_config()

    # ------------------------------------------------------------------ build
    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 16)
        root.setSpacing(14)
        heading = Heading("设置", "快捷键、浮层样式、识别与翻译参数。")
        root.addWidget(heading)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 6, 0)
        layout.setSpacing(12)

        # ---------------------------------------------------------- hotkeys
        hotkey_card = Card()
        hotkey_card.add(_card_title("快捷键", "全局生效，主窗口隐藏时也可以使用。"))
        self.hotkey_edits: dict[str, QKeySequenceEdit] = {}
        for key, label, hint in (
            ("capture_region", "框选翻译", "拖动选择屏幕区域"),
            ("capture_screen", "全屏翻译", "翻译鼠标所在的屏幕"),
            ("toggle_live", "实时翻译开关", "持续监听最近一次框选区域"),
            ("show_window", "显示主界面", "从托盘唤回窗口"),
        ):
            edit = QKeySequenceEdit()
            edit.setMaximumSequenceLength(1)
            edit.setClearButtonEnabled(False)
            self.hotkey_edits[key] = edit
            hotkey_card.add_layout(_setting_row(label, hint, edit))
        layout.addWidget(hotkey_card)

        # ---------------------------------------------------------- overlay
        overlay_card = Card()
        overlay_card.add(_card_title("浮层显示", "译文会以半透明浮层覆盖在原文位置，可穿透点击。"))
        self.show_original = QCheckBox("同时显示原文")
        overlay_card.add_layout(_setting_row("原文对照", "译文上方显示较小的原文", self.show_original))
        self.font_scale, self.font_scale_value = _slider(70, 150, 100, " %")
        overlay_card.add_layout(_setting_row("字号缩放", "根据游戏 UI 大小微调", _with_value(self.font_scale, self.font_scale_value)))
        self.opacity, self.opacity_value = _slider(20, 100, 80, " %")
        overlay_card.add_layout(_setting_row("背景不透明度", "越高越容易看清文字", _with_value(self.opacity, self.opacity_value)))
        self.auto_hide = QSpinBox()
        self.auto_hide.setRange(0, 120)
        self.auto_hide.setSuffix(" 秒")
        self.auto_hide.setSpecialValueText("不自动隐藏")
        overlay_card.add_layout(_setting_row("自动隐藏", "0 表示一直显示", self.auto_hide))
        self.dismiss_esc = QCheckBox("按 Esc 关闭译文浮层")
        overlay_card.add_layout(
            _setting_row("Esc 关闭", "Esc 仍会传递给游戏，不会抢占按键", self.dismiss_esc)
        )
        self.dismiss_click = QCheckBox("点击任意位置关闭译文浮层")
        overlay_card.add_layout(
            _setting_row("点击关闭", "鼠标点击会照常传给游戏，仅关闭浮层", self.dismiss_click)
        )
        self.show_boxes = QCheckBox("在浮层上显示识别框")
        overlay_card.add_layout(_setting_row("识别框", "调试识别效果时可用", self.show_boxes))
        layout.addWidget(overlay_card)

        # ---------------------------------------------------------- OCR
        ocr_card = Card()
        ocr_card.add(_card_title("文字识别", "检测分辨率越高，小字识别越好，但速度更慢。"))
        self.max_side = QComboBox()
        for value in (960, 1280, 1600, 1920):
            self.max_side.addItem(f"{value} px", value)
        ocr_card.add_layout(_setting_row("检测分辨率", "长边缩放上限", self.max_side))
        self.min_confidence, self.min_confidence_value = _slider(0, 90, 30, " %")
        ocr_card.add_layout(
            _setting_row("最低置信度", "过滤低质量的识别结果", _with_value(self.min_confidence, self.min_confidence_value))
        )
        self.ocr_threads = QSpinBox()
        self.ocr_threads.setRange(0, 32)
        self.ocr_threads.setSpecialValueText("自动")
        ocr_card.add_layout(_setting_row("CPU 线程", "0 = 由 ONNX Runtime 决定", self.ocr_threads))
        self.auto_detect = QCheckBox("允许“自动检测”源语言")
        ocr_card.add_layout(_setting_row("自动语言", "支持英/俄/泰；缅甸语请手动选择", self.auto_detect))
        layout.addWidget(ocr_card)

        # ---------------------------------------------------------- translation
        translate_card = Card()
        translate_card.add(_card_title("翻译", "NLLB-200 INT8 本地推理，覆盖 200 种语言。"))
        self.engine = QComboBox()
        self.engine.addItem("NLLB-200（本地）", "auto")
        self.engine.addItem("仅使用本地 NLLB", "nllb")
        translate_card.add_layout(_setting_row("翻译引擎", "NLLB-200 200 种语言，CPU 推理", self.engine))
        self.beam = QSpinBox()
        self.beam.setRange(1, 5)
        translate_card.add_layout(_setting_row("Beam Size", "越高越准确，也越慢", self.beam))
        self.translate_threads = QSpinBox()
        self.translate_threads.setRange(0, 32)
        self.translate_threads.setSpecialValueText("自动")
        translate_card.add_layout(_setting_row("CPU 线程", "CTranslate2 推理线程数", self.translate_threads))
        self.max_batch = QSpinBox()
        self.max_batch.setRange(1, 64)
        translate_card.add_layout(_setting_row("批量大小", "一次最多翻译的行数", self.max_batch))
        layout.addWidget(translate_card)

        # ---------------------------------------------------------- general
        general_card = Card()
        general_card.add(_card_title("通用", ""))
        self.close_to_tray = QCheckBox("关闭窗口时最小化到托盘")
        general_card.add_layout(_setting_row("托盘", "退出请使用托盘菜单", self.close_to_tray))
        self.hide_window_after_capture = QCheckBox("截图翻译后隐藏主界面")
        general_card.add_layout(
            _setting_row(
                "截图后隐藏",
                "避免主界面挡住游戏；按 Ctrl+Alt+S 可重新打开",
                self.hide_window_after_capture,
            )
        )
        self.start_minimized = QCheckBox("启动时隐藏主窗口")
        general_card.add_layout(_setting_row("启动", "只保留托盘图标和快捷键", self.start_minimized))
        self.autostart = QCheckBox("开机自动启动")
        general_card.add_layout(_setting_row("自启动", "写入当前用户的启动项", self.autostart))
        self.history_enabled = QCheckBox("保存翻译历史")
        general_card.add_layout(_setting_row("历史记录", "仅保存在本机，最多 500 条", self.history_enabled))
        layout.addWidget(general_card)

        layout.addStretch(1)
        scroll.setWidget(container)
        root.addWidget(scroll, 1)

        footer = QHBoxLayout()
        self.status = QLabel("")
        self.status.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
        footer.addWidget(self.status)
        footer.addStretch(1)
        reset = QPushButton("恢复默认")
        role(reset, "ghost")
        reset.clicked.connect(self._reset)
        footer.addWidget(reset)
        save = QPushButton("保存设置")
        role(save, "primary")
        save.clicked.connect(self._save)
        footer.addWidget(save)
        root.addLayout(footer)

    # ------------------------------------------------------------------ data
    def load_from_config(self) -> None:
        config = self.controller.config
        for key, edit in self.hotkey_edits.items():
            edit.setKeySequence(QKeySequence(getattr(config.hotkeys, key)))
        self.show_original.setChecked(config.overlay.show_original)
        self.font_scale.setValue(int(config.overlay.font_scale * 100))
        self.opacity.setValue(config.overlay.background_opacity)
        self.auto_hide.setValue(config.overlay.auto_hide_seconds)
        self.dismiss_esc.setChecked(config.overlay.dismiss_on_esc)
        self.dismiss_click.setChecked(config.overlay.dismiss_on_click)
        self.show_boxes.setChecked(config.overlay.show_boxes)
        index = self.max_side.findData(config.ocr.max_side)
        self.max_side.setCurrentIndex(max(0, index))
        self.min_confidence.setValue(int(config.ocr.min_confidence * 100))
        self.ocr_threads.setValue(config.ocr.threads)
        self.auto_detect.setChecked(config.ocr.auto_detect)
        index = self.engine.findData(config.translate.engine)
        self.engine.setCurrentIndex(max(0, index))
        self.beam.setValue(config.translate.beam_size)
        self.translate_threads.setValue(config.translate.threads)
        self.max_batch.setValue(config.translate.max_batch)
        self.close_to_tray.setChecked(config.ui.close_to_tray)
        self.hide_window_after_capture.setChecked(config.ui.hide_window_after_capture)
        self.start_minimized.setChecked(config.ui.start_minimized)
        self.autostart.setChecked(config.ui.autostart)
        self.history_enabled.setChecked(config.ui.history_enabled)
        self._update_value_labels()

    def _update_value_labels(self) -> None:
        self.font_scale_value.setText(f"{self.font_scale.value()} %")
        self.opacity_value.setText(f"{self.opacity.value()} %")
        self.min_confidence_value.setText(f"{self.min_confidence.value()} %")

    def _save(self) -> None:
        config = self.controller.config
        for key, edit in self.hotkey_edits.items():
            text = edit.keySequence().toString(QKeySequence.SequenceFormat.NativeText)
            if not text or not parse_hotkey(text):
                QMessageBox.warning(self, "快捷键无效", f"「{key}」的快捷键无法识别，请重新设置。")
                return
            setattr(config.hotkeys, key, text)
        config.overlay.show_original = self.show_original.isChecked()
        config.overlay.font_scale = self.font_scale.value() / 100.0
        config.overlay.background_opacity = self.opacity.value()
        config.overlay.auto_hide_seconds = self.auto_hide.value()
        config.overlay.dismiss_on_esc = self.dismiss_esc.isChecked()
        config.overlay.dismiss_on_click = self.dismiss_click.isChecked()
        config.overlay.show_boxes = self.show_boxes.isChecked()
        config.ocr.max_side = int(self.max_side.currentData())
        config.ocr.min_confidence = self.min_confidence.value() / 100.0
        config.ocr.threads = self.ocr_threads.value()
        config.ocr.auto_detect = self.auto_detect.isChecked()
        config.translate.engine = str(self.engine.currentData())
        config.translate.beam_size = self.beam.value()
        config.translate.threads = self.translate_threads.value()
        config.translate.max_batch = self.max_batch.value()
        config.ui.close_to_tray = self.close_to_tray.isChecked()
        config.ui.hide_window_after_capture = self.hide_window_after_capture.isChecked()
        config.ui.start_minimized = self.start_minimized.isChecked()
        config.ui.autostart = self.autostart.isChecked()
        config.ui.history_enabled = self.history_enabled.isChecked()
        self.controller.apply_settings()
        self.status.setText("已保存")
        self.controller.notify("Light Translation", "设置已保存")

    def _reset(self) -> None:
        answer = QMessageBox.question(
            self,
            "恢复默认",
            "确定将所有设置恢复为默认值吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        defaults = Config()
        config = self.controller.config
        config.hotkeys = defaults.hotkeys
        config.overlay = defaults.overlay
        config.ocr = defaults.ocr
        config.translate = defaults.translate
        config.capture = defaults.capture
        config.ui = defaults.ui
        self.load_from_config()
        self.controller.apply_settings()
        self.status.setText("已恢复默认设置")

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self.load_from_config()


def _card_title(title: str, subtitle: str) -> QWidget:
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(0, 0, 0, 4)
    layout.setSpacing(2)
    label = QLabel(title)
    label.setStyleSheet("font-size: 13px; font-weight: 600;")
    layout.addWidget(label)
    if subtitle:
        hint = QLabel(subtitle)
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
        layout.addWidget(hint)
    return widget


def _setting_row(label: str, hint: str, control: QWidget) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(12)
    text = QVBoxLayout()
    text.setSpacing(1)
    title = QLabel(label)
    title.setStyleSheet("font-size: 12px;")
    text.addWidget(title)
    if hint:
        hint_label = QLabel(hint)
        hint_label.setWordWrap(True)
        hint_label.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
        text.addWidget(hint_label)
    row.addLayout(text, 1)
    control.setFixedWidth(220)
    row.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
    return row


def _slider(low: int, high: int, value: int, suffix: str):
    slider = QSlider(Qt.Orientation.Horizontal)
    slider.setRange(low, high)
    slider.setValue(value)
    label = QLabel(f"{value}{suffix}")
    label.setFixedWidth(44)
    label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    label.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 11px;")
    slider.valueChanged.connect(lambda v: label.setText(f"{v}{suffix}"))
    return slider, label


def _with_value(slider: QSlider, label: QLabel) -> QWidget:
    wrapper = QWidget()
    layout = QHBoxLayout(wrapper)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(8)
    layout.addWidget(slider, 1)
    layout.addWidget(label)
    return wrapper
