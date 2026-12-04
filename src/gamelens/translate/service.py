"""Resolve the local translator and keep the NLLB model warm."""

from __future__ import annotations

import logging
import threading
from collections import OrderedDict

from ..config import TranslateConfig
from ..core.catalog import TRANSLATION_PACK_BY_ID, is_pack_installed, pack_install_dir
from .base import MissingTranslationModel, Translator
from .glossary import apply_post_edits
from .nllb import NllbTranslator

log = logging.getLogger(__name__)

NLLB_PACK = "nllb-600m-int8"


class TranslationService:
    def __init__(self, config: TranslateConfig | None = None) -> None:
        self.config = config or TranslateConfig()
        self._lock = threading.RLock()
        self._nllb: NllbTranslator | None = None
        self._nllb_failed = False
        self._cache: OrderedDict[tuple[str, str, str], str] = OrderedDict()
        self._cache_limit = 4096
        self.last_backend = ""

    # ------------------------------------------------------------------ state
    def _nllb_available(self) -> bool:
        return not self._nllb_failed and is_pack_installed(TRANSLATION_PACK_BY_ID[NLLB_PACK])

    def has_any_model(self) -> bool:
        return self._nllb_available()

    def describe(self, source: str = "auto", target: str = "zh") -> str:
        if source != "auto" and source == target:
            return "无需翻译"
        if self._nllb_available():
            return "NLLB-200 · 本地"
        return "未安装模型"

    # ------------------------------------------------------------------ loading
    def _load_nllb(self) -> NllbTranslator:
        with self._lock:
            if self._nllb is None:
                if not self._nllb_available():
                    raise MissingTranslationModel(NLLB_PACK)
                folder = pack_install_dir(TRANSLATION_PACK_BY_ID[NLLB_PACK])
                try:
                    self._nllb = NllbTranslator(
                        folder,
                        beam_size=self.config.beam_size,
                        threads=self.config.threads,
                        max_batch=self.config.max_batch,
                        max_input_chars=self.config.max_input_chars,
                    )
                except Exception:
                    self._nllb_failed = True
                    raise
            return self._nllb

    # ------------------------------------------------------------------ translate
    def translate(self, texts: list[str], source: str, target: str) -> list[str]:
        if not texts:
            return []
        if source == target:
            return list(texts)
        if not self._nllb_available():
            raise MissingTranslationModel()
        engine: Translator = self._load_nllb()
        self.last_backend = engine.label
        translated = engine.translate(texts, source, target)
        return [apply_post_edits(text, original, target) for text, original in zip(translated, texts)]

    def translate_cached(self, texts: list[str], source: str, target: str) -> list[str]:
        results: list[str | None] = [None] * len(texts)
        missing: dict[str, int] = {}
        for index, text in enumerate(texts):
            key = (source, target, text)
            if key in self._cache:
                self._cache.move_to_end(key)
                results[index] = self._cache[key]
            else:
                missing.setdefault(text, index)
        if missing:
            translated = self.translate(list(missing.keys()), source, target)
            for text, result in zip(missing.keys(), translated):
                key = (source, target, text)
                self._cache[key] = result
                self._cache.move_to_end(key)
                results[missing[text]] = result
            while len(self._cache) > self._cache_limit:
                self._cache.popitem(last=False)
        return [r if r is not None else "" for r in results]

    # ------------------------------------------------------------------ lifecycle
    def reset(self) -> None:
        with self._lock:
            self._nllb = None
            self._nllb_failed = False
            self._cache.clear()
            self.last_backend = ""

    def prewarm(self, source: str = "en", target: str = "zh") -> None:
        try:
            self.translate_cached(["ready"], source, target)
        except Exception as exc:  # pragma: no cover - best effort
            log.warning("Translation prewarm failed: %s", exc)
