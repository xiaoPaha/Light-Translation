"""Compact OPUS-MT translators (CTranslate2, SentencePiece)."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import ctranslate2
import sentencepiece

from .base import Translator

log = logging.getLogger(__name__)

_WHITESPACE = re.compile(r"\s+")


class OpusTranslator(Translator):
    """A bilingual OPUS-MT model, e.g. English <-> Chinese."""

    def __init__(
        self,
        model_dir: Path,
        *,
        source: str,
        target: str,
        label: str,
        beam_size: int = 2,
        threads: int = 0,
        max_input_chars: int = 400,
    ) -> None:
        self.model_dir = Path(model_dir)
        self.source = source
        self.target = target
        self.label = label
        self.max_input_chars = max(20, int(max_input_chars))
        self.source_sp = self._load_spm("source.spm")
        self.target_sp = self._load_spm("target.spm")
        kwargs: dict = {"device": "cpu", "compute_type": "int8", "inter_threads": 1}
        if threads > 0:
            kwargs["intra_threads"] = int(threads)
        self.translator = ctranslate2.Translator(str(self.model_dir), **kwargs)
        self.beam_size = max(1, int(beam_size))

    def _load_spm(self, name: str) -> sentencepiece.SentencePieceProcessor:
        path = self.model_dir / name
        if not path.exists():
            raise FileNotFoundError(f"{name} missing in {self.model_dir}")
        return sentencepiece.SentencePieceProcessor(model_file=str(path))

    def supports(self, source: str, target: str) -> bool:
        return source == self.source and target == self.target

    def translate(self, texts: list[str], source: str, target: str) -> list[str]:
        if not self.supports(source, target):
            raise ValueError(f"Unsupported pair {source}->{target}")
        results: list[str | None] = [None] * len(texts)
        indexed = [(i, _WHITESPACE.sub(" ", t).strip()[: self.max_input_chars]) for i, t in enumerate(texts)]
        indexed = [(i, t) for i, t in indexed if t]
        batch_size = 16
        for start in range(0, len(indexed), batch_size):
            chunk = indexed[start : start + batch_size]
            batch = [self.source_sp.encode(text, out_type=str) for _i, text in chunk]
            outputs = self.translator.translate_batch(
                batch,
                beam_size=self.beam_size,
                max_decoding_length=256,
                max_input_length=512,
            )
            for (index, _text), result in zip(chunk, outputs):
                tokens = result.hypotheses[0]
                results[index] = self.target_sp.decode(tokens).strip()
        return [r if r is not None else "" for r in results]
