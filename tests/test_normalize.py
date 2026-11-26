import pytest

from audit.normalize import normalize

SAMPLES = [
    "  Hallo,\tWELT!  ﬁx ",
    "STRAẞE",
    "IŞIK İstanbul'da",
    "м’ясо, п'ять",
    "كَـتَبَ علي ٣٤",
    "می‌روم به خانۀ ما ۱۲",
    "ټ ډ ړ ږ ښ ګ ڼ ۍ ې",
]


def test_nfkc_lowercase_punctuation_whitespace():
    assert normalize("  Hallo,\tWELT!  ﬁx ") == "hallo welt fix"
    assert normalize("Ｆｕｌｌｗｉｄｔｈ １２") == "fullwidth 12"


def test_german_sharp_s_is_kept():
    assert normalize("STRAẞE Straße", "de") == "straße straße"


def test_turkish_dotted_and_dotless_i():
    assert normalize("IŞIK İstanbul", "tr") == "ışık istanbul"
    assert normalize("IŞIK", "tr_tr") == "ışık"
    assert normalize("Ich", "de") == "ich"


def test_apostrophes_keep_words_joined():
    assert normalize("Don't", "en") == "dont"
    assert normalize("м'ясо м’ясо мʼясо", "uk") == "мясо мясо мясо"
    assert normalize("İstanbul'da", "tr") == "istanbulda"
    assert normalize("don´t", "en") == "dont"


def test_other_punctuation_and_symbols_become_spaces():
    assert normalize("Nord-Süd «Text» (x) 50% $5", "de") == "nord süd text x 50 5"


def test_arabic_punctuation():
    assert normalize("سلام، دنیا؟ بله؛", "fa") == "سلام دنیا بله"


def test_tatweel_and_diacritics_removed():
    assert normalize("كَـتَبَ", "ar") == normalize("كتب", "ar")
    assert normalize("مُحَمَّدٌ", "ar") == normalize("محمد", "ar")


def test_arabic_and_persian_ye_and_kaf_unified():
    assert normalize("علي كتاب", "ar") == normalize("علی کتاب", "fa") == "علی کتاب"


def test_alef_variants_and_alef_maksura_are_not_merged():
    assert normalize("على", "ar") != normalize("علي", "ar")
    assert normalize("أحمد", "ar") != normalize("احمد", "ar")


def test_eastern_arabic_and_persian_digits():
    assert normalize("٣٤ ۵۶ 78") == "34 56 78"


def test_zwnj_becomes_space_by_default():
    assert normalize("می‌روم", "fa") == "می روم"
    assert normalize("می‌روم", "fa") == normalize("می روم", "fa")


def test_zwnj_remove_mode():
    assert normalize("می‌روم", "fa", zwnj="remove") == "میروم"


def test_invalid_zwnj_mode():
    with pytest.raises(ValueError):
        normalize("x", zwnj="keep")


def test_other_format_characters_removed():
    assert normalize("a‎b‏c﻿d­e‍f") == "abcdef"


def test_arabic_presentation_forms():
    assert normalize("ﻻ") == "لا"


def test_heh_with_hamza_spellings_agree():
    assert normalize("خانۀ") == normalize("خانهٔ") == "خانه"


def test_pashto_letters_untouched():
    s = "ټ ډ ړ ږ ښ ګ ڼ ۍ ې"
    assert normalize(s, "ps") == s


def test_empty_and_punctuation_only():
    assert normalize("") == ""
    assert normalize(" ... !? ") == ""


@pytest.mark.parametrize("text", SAMPLES)
def test_idempotent(text):
    once = normalize(text, "tr" if "IŞIK" in text else "")
    assert normalize(once, "tr" if "IŞIK" in text else "") == once
