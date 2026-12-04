from __future__ import annotations

import numpy as np

from lighttranslation.ocr.recognizers import (
    build_myanmar_vocab,
    build_ppocr_charset,
    ctc_direct_decode,
    ctc_greedy_decode,
)


def _one_hot(indices: list[int], classes: int) -> np.ndarray:
    logits = np.full((len(indices), classes), -10.0, dtype=np.float32)
    for t, index in enumerate(indices):
        logits[t, index] = 10.0
    return logits


def test_ctc_collapses_repeats_and_blank():
    # blank=0; index 1 -> 'a', index 2 -> 'b', index 3 -> 'c'
    logits = _one_hot([1, 1, 0, 2, 2, 3], classes=4)
    text, confidence = ctc_greedy_decode(logits, ["a", "b", "c"])
    assert text == "abc"
    assert confidence > 0.9


def test_ctc_accepts_probabilities():
    probs = np.zeros((3, 4), dtype=np.float32)
    probs[0, 1] = 1.0
    probs[1, 1] = 1.0
    probs[2, 2] = 1.0
    text, confidence = ctc_greedy_decode(probs, ["a", "b", "c"])
    assert text == "ab"
    assert confidence == 1.0


def test_charset_sizes():
    assert build_ppocr_charset(["a", "b"], 4) == ["a", "b", " "]
    assert build_ppocr_charset(["a", "b"], 3) == ["a", "b"]


def test_myanmar_vocab_blank_index():
    vocab, blank = build_myanmar_vocab()
    assert len(vocab) == 272
    assert vocab[blank] == "<blank>"
    assert blank == 22


def test_direct_decode_uses_blank_index():
    vocab, blank = build_myanmar_vocab()
    logits = _one_hot([blank, 0, blank, 0, blank], classes=len(vocab))
    text, _ = ctc_direct_decode(logits, vocab, blank)
    assert text == vocab[0] * 2
