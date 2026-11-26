"""Edit counts, corpus-level error rates and script fidelity."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Iterable

import jiwer

# Unicode blocks per script. Only letters (categories L*) are counted.
SCRIPT_RANGES = {
    "latin": ((0x0041, 0x005A), (0x0061, 0x007A), (0x00C0, 0x024F), (0x0250, 0x02AF),
              (0x1E00, 0x1EFF), (0x2C60, 0x2C7F), (0xA720, 0xA7FF)),
    "cyrillic": ((0x0400, 0x052F), (0x1C80, 0x1C8F), (0x2DE0, 0x2DFF), (0xA640, 0xA69F)),
    "arabic": ((0x0600, 0x06FF), (0x0750, 0x077F), (0x0870, 0x089F), (0x08A0, 0x08FF),
               (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)),
}


@dataclass(frozen=True)
class Counts:
    errors: int   # substitutions + deletions + insertions
    ref_len: int  # substitutions + deletions + hits = length of the reference


def word_counts(ref: str, hyp: str) -> Counts:
    if not ref.strip():
        raise ValueError("empty reference after normalization")
    o = jiwer.process_words(ref, hyp)
    return Counts(o.substitutions + o.deletions + o.insertions, o.substitutions + o.deletions + o.hits)


def char_counts(ref: str, hyp: str) -> Counts:
    """Character edit counts; spaces count as characters (jiwer default)."""
    if not ref.strip():
        raise ValueError("empty reference after normalization")
    o = jiwer.process_characters(ref, hyp)
    return Counts(o.substitutions + o.deletions + o.insertions, o.substitutions + o.deletions + o.hits)


def corpus_rate(counts: Iterable[Counts]) -> float:
    """Corpus-level rate: sum of errors divided by sum of reference lengths."""
    counts = list(counts)
    total = sum(c.ref_len for c in counts)
    if total == 0:
        raise ValueError("no reference tokens")
    return sum(c.errors for c in counts) / total


def letters(text: str) -> list[str]:
    return [ch for ch in text if unicodedata.category(ch).startswith("L")]


def in_script(ch: str, script: str) -> bool:
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in SCRIPT_RANGES[script])


def script_share(text: str, script: str) -> float | None:
    """Share of letters that belong to ``script``; None if the text has no letters."""
    ls = letters(text)
    if not ls:
        return None
    return sum(in_script(ch, script) for ch in ls) / len(ls)


def in_expected_script(text: str, script: str, min_share: float) -> bool:
    share = script_share(text, script)
    return share is not None and share >= min_share


def has_typical_letter(text: str, typical: Iterable[str]) -> bool:
    return any(ch in text for ch in typical)
