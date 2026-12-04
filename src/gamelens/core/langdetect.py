"""Tiny, dependency-free language plausibility heuristic.

Used only for the experimental "auto" OCR mode: it ranks the outputs of the
installed recognisers. It is not a real language detector.
"""

from __future__ import annotations

import re
import unicodedata

from ..languages import SCRIPT_CYRILLIC, SCRIPT_LATIN, Language, get_language, script_ratio

_VOWELS = {
    SCRIPT_LATIN: set("aeiouyàâäéèêëîïôöùûüáíóúñãõåæøœ"),
    SCRIPT_CYRILLIC: set("аеёиоуыэюяіїє"),
}
_CONSECUTIVE_CONSONANTS = re.compile(r"[bcdfghjklmnpqrstvwxzбвгджзйклмнпрстфхцчшщBCDFGHJKLMNPQRSTVWXZБВГДЖЗЙКЛМНПРСТФХЦЧШЩ]{4,}")

_TOKEN_RE = re.compile(r"[^\W\d_]+", re.UNICODE)


def _vowel_ratio(token: str, vowels: set[str]) -> float:
    if not token:
        return 0.0
    return sum(1 for ch in token.lower() if ch in vowels) / len(token)


def word_plausibility(text: str) -> float:
    tokens = _TOKEN_RE.findall(text)
    if not tokens:
        return 0.0
    scores = []
    for token in tokens:
        norm = unicodedata.normalize("NFKC", token)
        if len(norm) <= 2:
            scores.append(0.7)
            continue
        vowels = _VOWELS[SCRIPT_LATIN] | _VOWELS[SCRIPT_CYRILLIC]
        ratio = _vowel_ratio(norm, vowels)
        penalty = 1.0 if not _CONSECUTIVE_CONSONANTS.search(norm) else 0.35
        if ratio >= 0.25:
            scores.append(penalty)
        else:
            scores.append(0.15)
    return sum(scores) / len(scores)


def language_score(texts: list[str], lang: Language | str) -> float:
    if isinstance(lang, str):
        lang = get_language(lang)
    combined = " ".join(texts).strip()
    if not combined:
        return -1.0
    letters = sum(1 for ch in combined if ch.isalpha())
    if letters < 2:
        return -1.0
    ratio = script_ratio(combined, lang.script)
    if lang.script in (SCRIPT_LATIN, SCRIPT_CYRILLIC):
        return 0.6 * ratio + 0.4 * word_plausibility(combined)
    length_bonus = min(1.0, letters / 12.0)
    return 0.9 * ratio + 0.1 * length_bonus


def rank_candidates(texts_by_lang: dict[str, list[str]]) -> tuple[str, float]:
    scored = [
        (language_score(texts, code), code)
        for code, texts in texts_by_lang.items()
        if texts
    ]
    if not scored:
        return "en", 0.0
    scored.sort(reverse=True)
    score, code = scored[0]
    return code, score
