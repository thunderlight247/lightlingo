"""Word and character error rates for ASR evaluation.

Normalisation is deliberately light: Unicode NFC, case-folding, punctuation/symbol removal
(apostrophes kept), whitespace collapse. It does NOT unify spelling variants (e.g. different
vowel letters), because orthographic variation is data we want to see, not hide.
"""
from __future__ import annotations

import unicodedata


def normalize_text(text: str) -> str:
    t = unicodedata.normalize("NFC", text).casefold()
    for ch in ("\u2018", "\u2019", "\u02bc"):
        t = t.replace(ch, "'")
    t = "".join(c for c in t if c == "'" or not unicodedata.category(c).startswith(("P", "S")))
    return " ".join(t.split())


def _edit_distance(a: list[str], b: list[str]) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def wer(reference: str, hypothesis: str) -> float:
    ref = normalize_text(reference).split()
    if not ref:
        raise ValueError("reference is empty after normalisation")
    return _edit_distance(ref, normalize_text(hypothesis).split()) / len(ref)


def cer(reference: str, hypothesis: str) -> float:
    ref = list(normalize_text(reference))
    if not ref:
        raise ValueError("reference is empty after normalisation")
    return _edit_distance(ref, list(normalize_text(hypothesis))) / len(ref)


def wer_counts(reference: str, hypothesis: str) -> tuple[int, int]:
    """Return (word edit errors, reference word count)."""
    ref = normalize_text(reference).split()
    if not ref:
        raise ValueError("reference is empty after normalisation")
    return _edit_distance(ref, normalize_text(hypothesis).split()), len(ref)


def cer_counts(reference: str, hypothesis: str) -> tuple[int, int]:
    """Return (character edit errors, reference character count)."""
    ref = list(normalize_text(reference))
    if not ref:
        raise ValueError("reference is empty after normalisation")
    return _edit_distance(ref, list(normalize_text(hypothesis))), len(ref)
