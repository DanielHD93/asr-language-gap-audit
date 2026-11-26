"""Text normalization, applied identically to references and hypotheses.

Steps, in this order:

1. Apostrophes (' ’ ‘ ʼ ʻ ʹ ` ´ ′ ＇) are deleted, so words stay joined:
   don't -> dont, м'ясо -> мясо, İstanbul'da -> istanbulda. (Done before NFKC
   because NFKC turns ´ into a space plus a combining accent.)
2. Unicode NFKC (compatibility forms, ligatures, Arabic presentation forms).
3. Format characters: ZWNJ (U+200C, the Persian/Pashto half-space) becomes a
   space by default, or is removed (``zwnj="remove"``). All other format
   characters (ZWJ, direction marks, BOM, soft hyphen, ...) are removed.
4. Lowercasing. For Turkish (and Azerbaijani) I -> ı and İ -> i first.
5. Arabic script: tatweel and the nonspacing marks of the Arabic blocks
   (harakat, tanwin, shadda, sukun, superscript alef, hamza above/below,
   Quranic marks) are removed; ۀ (heh with hamza above) becomes ه so that its
   precomposed and combining spellings agree; Arabic Yeh ي and Kaf ك become
   Persian ی and ک; Arabic-Indic and Persian digits become 0-9. Alef variants,
   alef maksura ى, teh marbuta ة and Pashto letters are left unchanged.
6. Every remaining punctuation or symbol character (Unicode categories P* and
   S*) and every control character becomes a space.
7. Runs of whitespace become one space; leading and trailing space is removed.
"""

from __future__ import annotations

import unicodedata

ZWNJ = "‌"
ZWNJ_MODES = ("space", "remove")
APOSTROPHES = frozenset("'‘’ʼʻʹ`´′＇")
TURKIC = frozenset({"tr", "az"})
ARABIC_BLOCKS = ((0x0600, 0x06FF), (0x0750, 0x077F), (0x0870, 0x089F), (0x08A0, 0x08FF))

_ARABIC_MAP = {
    0x0640: "",        # tatweel
    0x06C0: "ه",  # heh with yeh/hamza above -> heh
    0x064A: "ی",  # Arabic yeh -> Persian yeh
    0x0643: "ک",  # Arabic kaf -> Persian kaf (keheh)
}
_ARABIC_MAP.update({0x0660 + i: str(i) for i in range(10)})  # Arabic-Indic digits
_ARABIC_MAP.update({0x06F0 + i: str(i) for i in range(10)})  # Persian (Extended Arabic-Indic) digits


def _in_arabic_block(cp: int) -> bool:
    return any(lo <= cp <= hi for lo, hi in ARABIC_BLOCKS)


def _drop_apostrophes(text: str) -> str:
    return "".join(ch for ch in text if ch not in APOSTROPHES)


def _format_chars(text: str, zwnj: str) -> str:
    out = []
    for ch in text:
        if ch == ZWNJ:
            out.append(" " if zwnj == "space" else "")
        elif unicodedata.category(ch) != "Cf":
            out.append(ch)
    return "".join(out)


def _lower(text: str, lang: str) -> str:
    if lang.split("_")[0].lower() in TURKIC:
        text = text.replace("I", "ı").replace("İ", "i")
    return text.lower()


def _arabic_script(text: str) -> str:
    out = []
    for ch in text:
        cp = ord(ch)
        if cp in _ARABIC_MAP:
            out.append(_ARABIC_MAP[cp])
        elif not (_in_arabic_block(cp) and unicodedata.category(ch) == "Mn"):
            out.append(ch)
    return "".join(out)


def _punctuation(text: str) -> str:
    out = []
    for ch in text:
        cat = unicodedata.category(ch)
        out.append(" " if cat[0] in "PS" or cat == "Cc" else ch)
    return "".join(out)


def normalize(text: str, lang: str = "", zwnj: str = "space") -> str:
    """Normalize one reference or hypothesis. ``lang`` is a Whisper or FLEURS code (only Turkish casing uses it)."""
    if zwnj not in ZWNJ_MODES:
        raise ValueError(f"zwnj must be one of {ZWNJ_MODES}, got {zwnj!r}")
    s = _drop_apostrophes(text)
    s = unicodedata.normalize("NFKC", s)
    s = _format_chars(s, zwnj)
    s = _lower(s, lang)
    s = _arabic_script(s)
    s = _punctuation(s)
    return " ".join(s.split())
