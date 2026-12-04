"""Model management page: bundled OCR packs and downloadable NMT models."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..core.catalog import OCR_PACKS, TRANSLATION_PACKS, ModelPack, is_pack_installed
from ..core.models import Progress, disk_usage
from . import theme
from .widgets import Card, Heading, ModelRow, role

if TYPE_CHECKING:  # pragma: no cover
    from ..app import AppController


class ModelsPage(QWidget):
    def __init__(self, controller: "AppController", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._rows: dict[str, ModelRow] = {}
        self._packs: dict[str, ModelPack] = {}
        self._downloading: str | None = None
        self._build()

    # ------------------------------------------------------------------ build
    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 18)
        root.setSpacing(16)

        heading = Heading("模型", "所有模型都运行在本地。下载后可完全断网使用。")
        self.storage_label = QLabel("")
        self.storage_label.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
        heading.add_action(self.storage_label)
        open_dir = QPushButton("打开模型目录")
        role(open_dir, "ghost")
        open_dir.setCursor(Qt.CursorShape.PointingHandCursor)
        open_dir.clicked.connect(self.controller.open_models_dir)
        heading.add_action(open_dir)
        root.addWidget(heading)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 6, 0)
        layout.setSpacing(10)

        layout.addWidget(_section("OCR 文字识别", "内置模型已随程序分发；其他语种按需下载。"))
        for pack in OCR_PACKS:
            row = ModelRow()
            row.action_clicked.connect(self._row_action)
            layout.addWidget(row)
            self._rows[pack.id] = row
            self._packs[pack.id] = pack

        layout.addSpacing(8)
        layout.addWidget(
            _section(
                "翻译模型",
                "NLLB-200 覆盖 200 种语言，包含泰语、俄语、缅甸语、越南语、菲律宾语。",
            )
        )
        self.dota_row = ModelRow()
        self.dota_row.action_clicked.connect(self._dota_action)
        layout.addWidget(self.dota_row)
        for pack in TRANSLATION_PACKS:
            row = ModelRow()
            row.action_clicked.connect(self._row_action)
            layout.addWidget(row)
            self._rows[pack.id] = row
            self._packs[pack.id] = pack

        note = QLabel(
            "NLLB-200 模型使用 CC-BY-NC-4.0 许可，仅限非商业用途；OCR 模型来自 PaddleOCR（Apache-2.0）。"
        )
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px; padding: 6px 2px;")
        layout.addWidget(note)
        layout.addStretch(1)
        scroll.setWidget(container)
        root.addWidget(scroll, 1)
        self.refresh()

    # ------------------------------------------------------------------ state
    def refresh(self) -> None:
        downloaded, total = disk_usage()
        self.storage_label.setText(
            f"已下载 {_fmt(downloaded)} · 数据目录共 {_fmt(total)}"
        )
        active_dota = self.controller.config.translate.profile == "dota2"
        self.dota_row.configure(
            "dota2",
            "DOTA2 对局专用术语",
            "内置 100+ DOTA2 缩写 / 英雄 / 物品术语，处理 [所有人] 频道、昵称前缀、击杀播报与脏话语气。",
            "内置 · 无需下载 · 基于 NLLB 的术语模式",
            "available" if not active_dota else "installed",
            action_text="启用" if not active_dota else "使用中",
            action="enable" if not active_dota else "installed",
        )
        for pack_id, row in self._rows.items():
            pack = self._packs[pack_id]
            installed = is_pack_installed(pack)
            if pack.bundled:
                row.configure(
                    pack.id,
                    f"{pack.name_zh}  ·  内置",
                    pack.description_zh,
                    f"{pack.size_mb:.1f} MB · {pack.license}",
                    "installed",
                    action_text="已内置",
                    action="installed",
                )
            elif installed:
                row.configure(
                    pack.id,
                    pack.name_zh,
                    pack.description_zh,
                    f"已安装 · {pack.size_mb:.1f} MB · {pack.license}",
                    "installed",
                    action_text="删除",
                    action="remove",
                )
            elif self._downloading == pack_id:
                continue
            else:
                prefix = "推荐 · " if pack.recommended else ""
                row.configure(
                    pack.id,
                    prefix + pack.name_zh,
                    pack.description_zh,
                    f"{pack.size_mb:.1f} MB · {pack.license}",
                    "available",
                    action_text="下载",
                    action="install",
                )

    def set_downloading(self, pack_id: str) -> None:
        self._downloading = pack_id
        pack = self._packs[pack_id]
        row = self._rows[pack_id]
        row.configure(
            pack.id,
            pack.name_zh,
            pack.description_zh,
            f"0 / {pack.size_mb:.1f} MB",
            "downloading",
            progress=0.0,
        )

    def update_progress(self, progress: Progress) -> None:
        row = self._rows.get(progress.pack_id)
        if row is None:
            return
        row.set_progress(progress.fraction)
        done_mb = progress.done_bytes / (1024 * 1024)
        total_mb = progress.total_bytes / (1024 * 1024)
        speed = progress.speed_bps / (1024 * 1024) if progress.speed_bps else 0
        row.meta.setText(
            f"{progress.filename} · {done_mb:.1f} / {total_mb:.1f} MB"
            + (f" · {speed:.1f} MB/s" if speed else "")
        )

    def finish_download(self, pack_id: str) -> None:
        self._downloading = None
        self.refresh()

    def fail_download(self, pack_id: str, message: str) -> None:
        self._downloading = None
        self.refresh()
        QMessageBox.warning(self, "下载失败", message)

    # ------------------------------------------------------------------ actions
    def _dota_action(self, _pack_id: str, action: str) -> None:
        if action == "enable":
            self.controller.show_dota_profile()
            self.refresh()

    def _row_action(self, pack_id: str, action: str) -> None:
        pack = self._packs.get(pack_id)
        if pack is None:
            return
        if action == "cancel":
            self.controller.cancel_download()
            self._downloading = None
            self.refresh()
            return
        if action == "remove":
            answer = QMessageBox.question(
                self,
                "删除模型",
                f"确定删除「{pack.name_zh}」吗？删除后需要重新下载。",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer == QMessageBox.StandardButton.Yes:
                self.controller.remove_pack(pack_id)
                self.refresh()
            return
        if action == "install":
            if pack.size_mb >= 100:
                answer = QMessageBox.question(
                    self,
                    "下载模型",
                    f"「{pack.name_zh}」约 {pack.size_mb:.0f} MB，将下载到本机数据目录。\n继续下载吗？",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return
            self.set_downloading(pack_id)
            self.controller.download_pack(pack_id)


def _section(title: str, subtitle: str) -> QWidget:
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(0, 4, 0, 0)
    layout.setSpacing(2)
    label = QLabel(title)
    label.setStyleSheet("font-size: 13px; font-weight: 600;")
    hint = QLabel(subtitle)
    hint.setWordWrap(True)
    hint.setStyleSheet(f"color: {theme.TEXT_FAINT}; font-size: 11px;")
    layout.addWidget(label)
    layout.addWidget(hint)
    return widget


def _fmt(size: int) -> str:
    if size <= 0:
        return "0 MB"
    if size < 1024 * 1024:
        return f"{size / 1024:.0f} KB"
    if size < 1024 * 1024 * 1024:
        return f"{size / (1024 * 1024):.1f} MB"
    return f"{size / (1024 * 1024 * 1024):.2f} GB"
