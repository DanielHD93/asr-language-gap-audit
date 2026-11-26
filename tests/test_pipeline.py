"""Selection, telephone condition, resumable store and the end-to-end summary on synthetic records."""

import json

import numpy as np
import pytest

from audit import asr, evaluate
from audit.data import Recording, first_recording, select_sentence_ids
from audit.degrade import add_white_noise, bandlimit

LANGS = {
    "de_de": {"whisper": "de", "name_de": "Deutsch", "name_en": "German", "script": "latin", "typical_letters": "ä ö ü ß"},
    "tr_tr": {"whisper": "tr", "name_de": "Türkisch", "name_en": "Turkish", "script": "latin", "typical_letters": "ç ğ ı ş"},
    "uk_ua": {"whisper": "uk", "name_de": "Ukrainisch", "name_en": "Ukrainian", "script": "cyrillic",
              "typical_letters": "і ї є ґ"},
}
CFG = {
    "languages": LANGS, "reference_language": "de_de", "conditions": ["sauber"],
    "normalization": {"zwnj": "space"}, "script_fidelity": {"min_share": 0.9},
    "statistics": {"bootstrap_reps": 500, "seed": 3, "alpha": 0.05, "delta_pp": 10},
}


def test_selection_is_deterministic_and_shared():
    ids = {"a": set(range(100)), "b": set(range(50, 200)), "c": set(range(40, 90))}
    first = select_sentence_ids(ids, 20, seed=1)
    assert first == select_sentence_ids(ids, 20, seed=1)
    assert first != select_sentence_ids(ids, 20, seed=2)
    assert len(set(first)) == 20 and set(first) <= set(range(50, 90))
    with pytest.raises(ValueError):
        select_sentence_ids(ids, 41, seed=1)


def test_first_recording_by_file_name():
    recs = [Recording("de_de", 7, "9.wav", "x", 1, "MALE"), Recording("de_de", 7, "10.wav", "x", 1, "FEMALE"),
            Recording("de_de", 8, "1.wav", "y", 1, "MALE")]
    assert first_recording(recs, 7).file_name == "10.wav"   # string order, as the file names sort


def test_bandlimit_passes_speech_band_and_removes_high_frequencies():
    sr = 16000
    t = np.arange(sr) / sr
    keep = bandlimit(np.sin(2 * np.pi * 1000 * t), sr, 8000, (300, 3400), 4)
    drop = bandlimit(np.sin(2 * np.pi * 6000 * t), sr, 8000, (300, 3400), 4)
    assert len(keep) == sr
    assert np.std(keep[2000:-2000]) == pytest.approx(np.sqrt(0.5), rel=0.05)
    assert np.std(drop[2000:-2000]) < 0.01


def test_white_noise_snr_and_seed():
    x = np.sin(np.linspace(0, 400, 64000))
    y = add_white_noise(x, 15.0, seed=5)
    snr = 10 * np.log10(np.mean(x ** 2) / np.mean((y - x) ** 2))
    assert snr == pytest.approx(15.0, abs=0.2)
    assert np.array_equal(y, add_white_noise(x, 15.0, seed=5))
    assert not np.array_equal(y, add_white_noise(x, 15.0, seed=6))


def test_record_seed_is_order_independent():
    assert asr.record_seed(7, "sauber", "de_de", 1) == asr.record_seed(7, "sauber", "de_de", 1)
    assert asr.record_seed(7, "sauber", "de_de", 1) != asr.record_seed(7, "sauber", "de_de", 2)


def test_store_resumes_and_drops_incomplete_line(tmp_path):
    path = tmp_path / "raw.jsonl"
    store = asr.ResultStore(path)
    store.append({"condition": "sauber", "lang": "de_de", "sentence_id": 1, "sentence_index": 0})
    with open(path, "a", encoding="utf-8") as f:
        f.write('{"condition": "sauber", "lang": "de_de", "sente')       # interrupted write
    reopened = asr.ResultStore(path, log=lambda _: None)
    assert list(reopened.records) == [("sauber", "de_de", 1)]
    reopened.append({"condition": "sauber", "lang": "de_de", "sentence_id": 2, "sentence_index": 1})
    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["sentence_id"] for line in lines] == [1, 2]
    with pytest.raises(ValueError):
        reopened.append({"condition": "sauber", "lang": "de_de", "sentence_id": 2, "sentence_index": 1})


def _record(lang, sid, ref, hyp):
    return {"condition": "sauber", "lang": lang, "sentence_id": sid, "reference": ref, "hypothesis": hyp,
            "segments": [{"temperature": 0.0}], "audio_seconds": 5.0, "asr_seconds": 1.0,
            "lid": {"language": LANGS[lang]["whisper"], "seconds": 0.2}}


def _records():
    recs = []
    for sid in range(1, 11):
        recs.append(_record("de_de", sid, "Die Straße ist schön", "die straße ist schön" if sid % 2 else "die strasse ist schön"))
        recs.append(_record("tr_tr", sid, "Işık çok güzel", "ışık çok güzel" if sid % 3 else "isik cok guzel"))
        recs.append(_record("uk_ua", sid, "Київ гарне місто", "киев красивый город"))
    return recs


def test_summary_end_to_end():
    rows, details = evaluate.evaluate(CFG, _records())
    by = {r["language"]: r for r in rows}
    assert by["de_de"]["wer_pct"] == "12.5000"           # 5 of 40 words
    assert by["de_de"]["gap_wer_pp"] == ""
    assert by["uk_ua"]["wer_pct"] == "100.0000"
    assert by["uk_ua"]["verdict_wer"] == "missed"
    assert by["uk_ua"]["typical_ref"] == "10" and by["uk_ua"]["typical_hyp"] == "0"
    assert by["uk_ua"]["script_pct"] == "100.00"         # Cyrillic, but Russian
    assert by["tr_tr"]["typical_hyp"] == "7"             # 3 of 10 outputs lost ç/ğ/ı/ş
    assert by["de_de"]["lid_pct"] == "100.00"
    assert details[("sauber", "tr_tr")].refs[0] == "ışık çok güzel"


def test_summary_is_deterministic():
    assert evaluate.evaluate(CFG, _records())[0] == evaluate.evaluate(CFG, _records())[0]


def test_summary_requires_paired_sentences():
    recs = [r for r in _records() if not (r["lang"] == "tr_tr" and r["sentence_id"] == 3)]
    with pytest.raises(ValueError):
        evaluate.evaluate(CFG, recs)
