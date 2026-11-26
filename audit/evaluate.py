"""From raw outputs to the per-language summary. `run` and `verify` both use this module."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import metrics, stats
from .config import comparison_languages, typical_letters
from .normalize import normalize

SUMMARY_COLUMNS = (
    "condition", "language", "n",
    "wer_pct", "wer_ci95_lo", "wer_ci95_hi",
    "gap_wer_pp", "gap_wer_ci_lo", "gap_wer_ci_hi", "verdict_wer",
    "p_wer_below_delta", "p_wer_below_delta_holm", "p_wer_above_delta", "p_wer_above_delta_holm",
    "cer_pct", "cer_ci95_lo", "cer_ci95_hi",
    "gap_cer_pp", "gap_cer_ci_lo", "gap_cer_ci_hi", "verdict_cer",
    "p_cer_below_delta", "p_cer_below_delta_holm", "p_cer_above_delta", "p_cer_above_delta_holm",
    "gap_ci_level", "delta_pp",
    "ref_words", "word_errors", "ref_chars", "char_errors",
    "script_ok", "script_pct", "typical_ref", "typical_hyp", "typical_pct",
    "lid_n", "lid_correct", "lid_pct",
    "empty_hypotheses", "fallback_recordings",
    "audio_seconds", "asr_seconds", "lid_seconds",
)


@dataclass
class LanguageEval:
    lang: str
    ids: list[int]
    refs: list[str]   # normalized
    hyps: list[str]   # normalized
    word: list[metrics.Counts]
    char: list[metrics.Counts]
    script_ok: int
    typical_ref: int
    typical_hyp: int
    lid_n: int
    lid_correct: int
    empty_hyp: int
    fallback: int
    audio_seconds: float
    asr_seconds: float
    lid_seconds: float


def evaluate_language(cfg: dict, lang: str, recs: list[dict]) -> LanguageEval:
    spec = cfg["languages"][lang]
    zwnj = cfg["normalization"]["zwnj"]
    min_share = float(cfg["script_fidelity"]["min_share"])
    typical = typical_letters(cfg, lang)
    ev = LanguageEval(lang, [], [], [], [], [], 0, 0, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0)
    for r in recs:
        ref = normalize(r["reference"], spec["whisper"], zwnj)
        hyp = normalize(r["hypothesis"], spec["whisper"], zwnj)
        ev.ids.append(int(r["sentence_id"]))
        ev.refs.append(ref)
        ev.hyps.append(hyp)
        ev.word.append(metrics.word_counts(ref, hyp))
        ev.char.append(metrics.char_counts(ref, hyp))
        ev.script_ok += metrics.in_expected_script(hyp, spec["script"], min_share)
        if typical and metrics.has_typical_letter(ref, typical):
            ev.typical_ref += 1
            ev.typical_hyp += metrics.has_typical_letter(hyp, typical)
        if r.get("lid"):
            ev.lid_n += 1
            ev.lid_correct += r["lid"]["language"] == spec["whisper"]
            ev.lid_seconds += float(r["lid"]["seconds"])
        ev.empty_hyp += not hyp
        ev.fallback += any((s.get("temperature") or 0) > 0 for s in r["segments"])
        ev.audio_seconds += float(r["audio_seconds"])
        ev.asr_seconds += float(r["asr_seconds"])
    return ev


def _rates(cfg: dict, evals: dict[str, LanguageEval], unit: str, idx: np.ndarray) -> dict[str, dict]:
    """Point estimates, 95 % intervals, paired gaps with Bonferroni intervals, verdicts and p-values."""
    langs = list(cfg["languages"])
    ref_lang = cfg["reference_language"]
    comps = comparison_languages(cfg)
    st = cfg["statistics"]
    delta = float(st["delta_pp"])
    level = stats.bonferroni_level(float(st["alpha"]), len(comps))
    errors = np.array([[c.errors for c in getattr(evals[l], unit)] for l in langs])
    lengths = np.array([[c.ref_len for c in getattr(evals[l], unit)] for l in langs])
    point = errors.sum(axis=1) / lengths.sum(axis=1) * 100.0
    boot = stats.resampled_rates(errors, lengths, idx) * 100.0
    r = langs.index(ref_lang)
    out: dict[str, dict] = {}
    for i, lang in enumerate(langs):
        lo, hi = stats.percentile_interval(boot[i], 0.95)
        res = {"rate": float(point[i]), "lo": lo, "hi": hi}
        if lang != ref_lang:
            gap = boot[i] - boot[r]
            glo, ghi = stats.percentile_interval(gap, level)
            res.update(gap=float(point[i] - point[r]), glo=glo, ghi=ghi, verdict=stats.verdict(glo, ghi, delta),
                       p_below=stats.p_gap_below(gap, delta), p_above=stats.p_gap_above(gap, delta))
        out[lang] = res
    for key in ("p_below", "p_above"):
        for lang, adj in zip(comps, stats.holm([out[l][key] for l in comps])):
            out[lang][key + "_holm"] = adj
    return out


def _f(x: float, digits: int = 4) -> str:
    return f"{x:.{digits}f}"


def summarize_condition(cfg: dict, condition: str, recs: list[dict]) -> tuple[list[dict], dict[str, LanguageEval]]:
    langs = list(cfg["languages"])
    ref_lang = cfg["reference_language"]
    by_lang = {l: sorted((r for r in recs if r["lang"] == l), key=lambda r: int(r["sentence_id"])) for l in langs}
    ids = [int(r["sentence_id"]) for r in by_lang[ref_lang]]
    for lang in langs:
        if [int(r["sentence_id"]) for r in by_lang[lang]] != ids:
            raise ValueError(f"{condition}: {lang} does not cover the same sentence IDs as {ref_lang}")
    if len(ids) < 2:
        raise ValueError(f"{condition}: need at least two sentences")
    evals = {l: evaluate_language(cfg, l, by_lang[l]) for l in langs}
    st = cfg["statistics"]
    idx = stats.bootstrap_indices(len(ids), int(st["bootstrap_reps"]), int(st["seed"]))
    wer, cer = _rates(cfg, evals, "word", idx), _rates(cfg, evals, "char", idx)
    level = stats.bonferroni_level(float(st["alpha"]), len(comparison_languages(cfg)))

    rows = []
    for lang in langs:
        ev, w, c = evals[lang], wer[lang], cer[lang]
        row = {k: "" for k in [
            "gap_wer_pp", "gap_wer_ci_lo", "gap_wer_ci_hi", "verdict_wer", "p_wer_below_delta",
            "p_wer_below_delta_holm", "p_wer_above_delta", "p_wer_above_delta_holm",
            "gap_cer_pp", "gap_cer_ci_lo", "gap_cer_ci_hi", "verdict_cer", "p_cer_below_delta",
            "p_cer_below_delta_holm", "p_cer_above_delta", "p_cer_above_delta_holm"]}
        row.update({
            "condition": condition, "language": lang, "n": str(len(ev.ids)),
            "wer_pct": _f(w["rate"]), "wer_ci95_lo": _f(w["lo"]), "wer_ci95_hi": _f(w["hi"]),
            "cer_pct": _f(c["rate"]), "cer_ci95_lo": _f(c["lo"]), "cer_ci95_hi": _f(c["hi"]),
            "gap_ci_level": _f(level, 6), "delta_pp": _f(float(st["delta_pp"]), 2),
            "ref_words": str(sum(x.ref_len for x in ev.word)), "word_errors": str(sum(x.errors for x in ev.word)),
            "ref_chars": str(sum(x.ref_len for x in ev.char)), "char_errors": str(sum(x.errors for x in ev.char)),
            "script_ok": str(ev.script_ok), "script_pct": _f(100.0 * ev.script_ok / len(ev.ids), 2),
            "typical_ref": str(ev.typical_ref), "typical_hyp": str(ev.typical_hyp),
            "typical_pct": _f(100.0 * ev.typical_hyp / ev.typical_ref, 2) if ev.typical_ref else "",
            "lid_n": str(ev.lid_n), "lid_correct": str(ev.lid_correct),
            "lid_pct": _f(100.0 * ev.lid_correct / ev.lid_n, 2) if ev.lid_n else "",
            "empty_hypotheses": str(ev.empty_hyp), "fallback_recordings": str(ev.fallback),
            "audio_seconds": _f(ev.audio_seconds, 2), "asr_seconds": _f(ev.asr_seconds, 2),
            "lid_seconds": _f(ev.lid_seconds, 2),
        })
        for tag, res in (("wer", w), ("cer", c)):
            if lang != ref_lang:
                row.update({
                    f"gap_{tag}_pp": _f(res["gap"]), f"gap_{tag}_ci_lo": _f(res["glo"]),
                    f"gap_{tag}_ci_hi": _f(res["ghi"]), f"verdict_{tag}": res["verdict"],
                    f"p_{tag}_below_delta": _f(res["p_below"], 6), f"p_{tag}_below_delta_holm": _f(res["p_below_holm"], 6),
                    f"p_{tag}_above_delta": _f(res["p_above"], 6), f"p_{tag}_above_delta_holm": _f(res["p_above_holm"], 6),
                })
        rows.append({k: row[k] for k in SUMMARY_COLUMNS})
    return rows, evals


def evaluate(cfg: dict, records: list[dict]) -> tuple[list[dict], dict[tuple[str, str], LanguageEval]]:
    rows, details = [], {}
    for cond in cfg["conditions"]:
        recs = [r for r in records if r["condition"] == cond]
        if not recs:
            continue
        cond_rows, evals = summarize_condition(cfg, cond, recs)
        rows += cond_rows
        details.update({(cond, lang): ev for lang, ev in evals.items()})
    return rows, details
