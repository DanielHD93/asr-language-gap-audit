import jiwer
import pytest

from audit.metrics import (Counts, char_counts, corpus_rate, has_typical_letter, in_expected_script,
                           script_share, word_counts)


def test_word_counts():
    assert word_counts("a b c", "a x") == Counts(errors=2, ref_len=3)
    assert word_counts("a b", "a b c") == Counts(errors=1, ref_len=2)


def test_corpus_wer_pools_errors_instead_of_averaging():
    refs, hyps = ["a b c d", "e"], ["a b c d", "x"]
    counts = [word_counts(r, h) for r, h in zip(refs, hyps)]
    assert corpus_rate(counts) == pytest.approx(1 / 5)          # not (0 + 1) / 2
    assert corpus_rate(counts) == pytest.approx(jiwer.wer(refs, hyps))


def test_corpus_cer_matches_jiwer_and_counts_spaces():
    refs, hyps = ["ab c", "hallo welt"], ["abc", "hallo velt"]
    counts = [char_counts(r, h) for r, h in zip(refs, hyps)]
    assert counts[0] == Counts(errors=1, ref_len=4)
    assert corpus_rate(counts) == pytest.approx(jiwer.cer(refs, hyps))


def test_empty_hypothesis_is_all_deletions():
    assert word_counts("a b c", "") == Counts(errors=3, ref_len=3)
    assert char_counts("ab", "") == Counts(errors=2, ref_len=2)


def test_empty_reference_is_rejected():
    with pytest.raises(ValueError):
        word_counts(" ", "a")
    with pytest.raises(ValueError):
        corpus_rate([])


def test_script_share():
    assert script_share("привет мир", "cyrillic") == 1.0
    assert script_share("privet", "cyrillic") == 0.0
    assert script_share("سلام abc", "arabic") == pytest.approx(4 / 7)
    assert script_share("123 !", "latin") is None


def test_in_expected_script_threshold():
    text = "это длинное предложение с NASA"          # 4 Latin letters of 26
    assert in_expected_script(text, "cyrillic", 0.8)
    assert not in_expected_script(text, "cyrillic", 0.9)
    assert not in_expected_script("", "cyrillic", 0.9)


def test_typical_letters():
    assert has_typical_letter("ښه ورځ", ["ټ", "ښ"])
    assert not has_typical_letter("خوب", ["ټ", "ښ"])
    assert has_typical_letter("київ", ["і", "ї", "є", "ґ"])
    assert not has_typical_letter("киев", ["і", "ї", "є", "ґ"])
