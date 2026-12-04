"""Resolve which local translator to use and keep models warm."""

from __future__ import annotations

import logging
import threading
from collections import OrderedDict

from ..config import TranslateConfig
from ..core.catalog import TRANSLATION_PACK_BY_ID, is_pack_installed, pack_install_dir
from ..languages import get_language
from .base import MissingTranslationModel, Translator
from .nllb import NllbTranslator
from .opus import OpusTranslator

log = logging.getLogger(__name__)

NLLB_PACK = "nllb-600m-int8"
OPUS_EN_ZH = "opus-en-zh"
OPUS_ZH_EN = "opus-zh-en"


class TranslationService:
    def __init__(self, config: TranslateConfig | None = None) -> None:
        self.config = config or TranslateConfig()
        self._lock = threading.RLock()
        self._nllb: NllbTranslator | None = None
        self._nllb_failed = False
        self._opus: dict[tuple[str, str], OpusTranslator] = {}
        self._cache: OrderedDict[tuple[str, str, str], str] = OrderedDict()
        self._cache_limit = 4096
        self.last_backend = ""

    # ------------------------------------------------------------------ routing
    def _opus_pack_for(self, source: str, target: str) -> str | None:
        if self.config.engine not in ("auto", "opus"):
            return None
        # "auto" prefers the full NLLB model when it is installed: it handles
        # every language pair and is the better tested path.
        if self.config.engine == "auto" and self._nllb_available():
            return None
        if source == "en" and target == "zh" and is_pack_installed(TRANSLATION_PACK_BY_ID[OPUS_EN_ZH]):
            return OPUS_EN_ZH
        if source == "zh" and target == "en" and is_pack_installed(TRANSLATION_PACK_BY_ID[OPUS_ZH_EN]):
            return OPUS_ZH_EN
        return None

    def _nllb_available(self) -> bool:
        return not self._nllb_failed and is_pack_installed(TRANSLATION_PACK_BY_ID[NLLB_PACK])

    def has_any_model(self) -> bool:
        return bool([p for p in (NLLB_PACK, OPUS_EN_ZH, OPUS_ZH_EN) if is_pack_installed(TRANSLATION_PACK_BY_ID[p])])

    def describe(self, source: str = "auto", target: str = "zh") -> str:
        if source != "auto" and source == target:
            return "无需翻译"
        if self._opus_pack_for(source, target):
            return "OPUS-MT · 本地"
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

    def _load_opus(self, pack_id: str) -> OpusTranslator:
        with self._lock:
            pack = TRANSLATION_PACK_BY_ID[pack_id]
            source, target = pack.languages[0], pack.languages[1]
            key = (source, target)
            if key not in self._opus:
                translator = OpusTranslator(
                    pack_install_dir(pack),
                    source=source,
                    target=target,
                    label=f"{get_language(source).name_zh}→{get_language(target).name_zh} · OPUS-MT",
                    beam_size=self.config.beam_size,
                    threads=self.config.threads,
                    max_input_chars=self.config.max_input_chars,
                )
                self._opus[key] = translator
            return self._opus[key]

    # ------------------------------------------------------------------ translate
    def translate(self, texts: list[str], source: str, target: str) -> list[str]:
        if not texts:
            return []
        if source == target:
            return list(texts)
        engine: Translator | None = None
        pack_id = self._opus_pack_for(source, target)
        if pack_id:
            engine = self._load_opus(pack_id)
        else:
            if self._nllb_available():
                engine = self._load_nllb()
            elif self._opus_pack_for(source, target) is None:
                # Fall back to a suitable OPUS direction even if engine=auto chose
                # NLLB: OPUS only covers en<->zh.
                raise MissingTranslationModel()
        self.last_backend = engine.label
        translated = engine.translate(texts, source, target)
        from .glossary import apply_post_edits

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
            self._opus.clear()
            self._cache.clear()
            self.last_backend = ""

    def prewarm(self, source: str = "en", target: str = "zh") -> None:
        try:
            self.translate_cached(["ready"], source, target)
        except Exception as exc:  # pragma: no cover - best effort
            log.warning("Translation prewarm failed: %s", exc)
