"""Shared translation interfaces and errors."""

from __future__ import annotations

from abc import ABC, abstractmethod


class TranslationError(RuntimeError):
    pass


class MissingTranslationModel(TranslationError):
    def __init__(self, pack_id: str | None = None) -> None:
        self.pack_id = pack_id
        super().__init__(
            "缺少翻译模型。请打开“模型”页面下载 NLLB 完整多语包或轻量英语包。"
        )


class Translator(ABC):
    label: str = ""

    @abstractmethod
    def supports(self, source: str, target: str) -> bool:
        ...

    @abstractmethod
    def translate(self, texts: list[str], source: str, target: str) -> list[str]:
        ...
