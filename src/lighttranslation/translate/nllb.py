"""NLLB-200 (CTranslate2 INT8) translator: 200 languages, direct to Chinese."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import ctranslate2
from tokenizers import Tokenizer

from ..languages import get_language
from .base import Translator

log = logging.getLogger(__name__)

_WHITESPACE = re.compile(r"\s+")


class NllbTranslator(Translator):
    label = "NLLB-200 600M · INT8"

    def __init__(
        self,
        model_dir: Path,
        *,
        beam_size: int = 2,
        threads: int = 0,
        max_batch: int = 16,
        max_input_chars: int = 400,
    ) -> None:
        self.model_dir = Path(model_dir)
        tokenizer_path = self.model_dir / "tokenizer.json"
        if not tokenizer_path.exists():
            raise FileNotFoundError(f"tokenizer.json missing in {self.model_dir}")
        self.tokenizer = Tokenizer.from_file(str(tokenizer_path))
        kwargs: dict = {
            "device": "cpu",
            "compute_type": "int8",
            "inter_threads": 1,
        }
        if threads > 0:
            kwargs["intra_threads"] = int(threads)
        self.translator = ctranslate2.Translator(str(self.model_dir), **kwargs)
        self.beam_size = max(1, int(beam_size))
        self.max_batch = max(1, int(max_batch))
        self.max_input_chars = max(40, int(max_input_chars))
        self._token_to_id = self.tokenizer.token_to_id

    def supports(self, source: str, target: str) -> bool:
        return True

    def _encode(self, text: str, source: str) -> list[str]:
        lang = get_language(source)
        clean = _WHITESPACE.sub(" ", text).strip()[: self.max_input_chars]
        pieces = self.tokenizer.encode(clean, add_special_tokens=False).tokens
        return [lang.nllb] + pieces + ["</s>"]

    def translate(self, texts: list[str], source: str, target: str) -> list[str]:
        return self.translate_mixed(texts, [source] * len(texts), target)

    def translate_mixed(self, texts: list[str], sources: list[str], target: str) -> list[str]:
        """Translate each line with its own source language (mixed chat)."""
        if not texts:
            return []
        if len(sources) != len(texts):
            raise ValueError("sources must have the same length as texts")
        target_lang = get_language(target)
        results: list[str | None] = [None] * len(texts)
        indexed = [
            (i, _WHITESPACE.sub(" ", t).strip(), sources[i])
            for i, t in enumerate(texts)
        ]
        indexed = [(i, t, s) for i, t, s in indexed if t]
        for start in range(0, len(indexed), self.max_batch):
            chunk = indexed[start : start + self.max_batch]
            batch = [self._encode(text, source) for _i, text, source in chunk]
            prefixes = [[target_lang.nllb] for _ in chunk]
            outputs = self.translator.translate_batch(
                batch,
                target_prefix=prefixes,
                beam_size=self.beam_size,
                max_decoding_length=256,
                max_input_length=512,
            )
            for (index, _text, _source), result in zip(chunk, outputs):
                results[index] = self._decode(result.hypotheses[0], target_lang.nllb)
        return [r if r is not None else "" for r in results]

    def _decode(self, tokens: list[str], target_code: str) -> str:
        filtered = [
            token
            for token in tokens
            if token not in (target_code, "<s>", "</s>", "<pad>", "<unk>")
        ]
        ids = [self._token_to_id(token) for token in filtered]
        ids = [i for i in ids if i is not None]
        try:
            text = self.tokenizer.decode(ids, skip_special_tokens=True)
        except Exception:  # pragma: no cover - decoder fallback
            text = "".join(filtered).replace("▁", " ")
        return text.strip()
