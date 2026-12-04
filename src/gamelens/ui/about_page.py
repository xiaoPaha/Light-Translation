"""About page: credits, licences, privacy."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .. import __app_name__, __app_name_zh__, __repo_url__, __version__, paths
from . import theme
from .widgets import Card, Heading, role

if TYPE_CHECKING:  # pragma: no cover
    from ..app import AppController


class AboutPage(QWidget):
    def __init__(self, controller: "AppController", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 18)
        root.setSpacing(14)
        root.addWidget(Heading("关于", f"{__app_name__} · {__app_name_zh__}  v{__version__}"))

        hero = Card(padding=22, spacing=6)
        logo = QLabel("译")
        logo.setFixedSize(64, 64)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet(
            f"background: {theme.ACCENT}; color: #0B1020; border-radius: 18px; font-size: 30px; font-weight: 800;"
        )
        hero.add(logo)
        title = QLabel("游戏内截图翻译器")
        title.setStyleSheet("font-size: 20px; font-weight: 700; margin-top: 6px;")
        hero.add(title)
        subtitle = QLabel(
            "框选游戏画面 → 本地 OCR 识别 → 本地神经网络翻译 → 半透明浮层显示。\n"
            "不依赖任何在线服务，不需要显卡，不需要 PyTorch / PaddlePaddle。"
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 12px;")
        hero.add(subtitle)

        tech = Card()
        tech.add(_section_title("技术栈"))
        for name, detail in (
            ("文字检测 / 识别", "PaddleOCR PP-OCRv5 / PP-OCRv3 + 缅甸语 CRNN（Apache-2.0），ONNX Runtime CPU 推理"),
            ("机器翻译", "NLLB-200 distilled 600M INT8（CC-BY-NC-4.0）与 OPUS-MT（CC-BY-4.0），CTranslate2 推理"),
            ("界面", "PySide6 / Qt 6，单进程，约 120 MB 安装体积"),
            ("截图", "mss，支持多显示器与 HiDPI"),
        ):
            tech.add_layout(_kv(name, detail))
        root.addWidget(tech)

        privacy = Card()
        privacy.add(_section_title("隐私"))
        privacy.add(
            _body(
                "截图、识别和翻译全部在本机完成，程序不会上传任何画面或文本。"
                "只有在你点击“下载模型”时才会访问模型托管站点。"
            )
        )
        root.addWidget(privacy)

        licenses = Card()
        licenses.add(_section_title("模型许可"))
        licenses.add(
            _body(
                "OCR 模型来自 PaddleOCR，Apache-2.0；缅甸语模型来自 ksithu/myanmar-crnn-ocr，Apache-2.0。"
                "NLLB-200 使用 CC-BY-NC-4.0，仅限非商业用途；OPUS-MT 使用 CC-BY-4.0。"
                "商业使用请替换为可商用的翻译模型。"
            )
        )
        root.addWidget(licenses)

        footer = QHBoxLayout()
        data_label = QLabel(f"数据目录：{paths.app_data_dir()}")
        data_label.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
        data_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        footer.addWidget(data_label, 1)
        open_dir = QPushButton("打开数据目录")
        role(open_dir, "ghost")
        open_dir.clicked.connect(self.controller.open_data_dir)
        footer.addWidget(open_dir)
        github = QPushButton("GitHub 项目主页")
        role(github, "ghost")
        github.clicked.connect(lambda: self.controller.open_url(__repo_url__))
        footer.addWidget(github)
        root.addStretch(1)
        root.addLayout(footer)


def _section_title(text: str) -> QLabel:
    label = QLabel(text)
    label.setStyleSheet("font-size: 13px; font-weight: 600;")
    return label


def _body(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 12px; line-height: 1.5;")
    return label


def _kv(key: str, value: str) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(14)
    label = QLabel(key)
    label.setFixedWidth(110)
    label.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
    text = QLabel(value)
    text.setWordWrap(True)
    text.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 11px;")
    row.addWidget(label, 0, Qt.AlignmentFlag.AlignTop)
    row.addWidget(text, 1)
    return row
