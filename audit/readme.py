"""Generated parts of README.md (result tables, run time), written between marker comments.

`run` rewrites the blocks from the summary rows; `verify` checks that README.md still matches,
so the published numbers can always be traced back to raw_outputs.jsonl.
"""

from __future__ import annotations

import re
from pathlib import Path

VERDICT = {"de": {"met": "erfüllt", "missed": "verfehlt", "open": "offen"},
           "en": {"met": "met", "missed": "missed", "open": "open"}}


def _num(x: float, digits: int, lang: str, sign: bool = False) -> str:
    s = f"{x:+.{digits}f}" if sign else f"{x:.{digits}f}"
    s = s.replace("-", "−")
    return s.replace(".", ",") if lang == "de" else s


def _pct(x: float, lang: str, digits: int = 1) -> str:
    return _num(x, digits, lang) + (" %" if lang == "de" else "%")


def _interval(lo: float, hi: float, lang: str, sign: bool = False) -> str:
    sep = "; " if lang == "de" else ", "
    return f"[{_num(lo, 1, lang, sign)}{sep}{_num(hi, 1, lang, sign)}]"


def _p(x: float, lang: str) -> str:
    return f"< {_num(0.001, 3, lang)}" if x < 0.001 else _num(x, 3, lang)


def _ordered(rows: list[dict], cfg: dict, condition: str) -> list[dict]:
    """Reference language first, then by WER (the order of the chart)."""
    ref = cfg["reference_language"]
    rs = [r for r in rows if r["condition"] == condition]
    return ([r for r in rs if r["language"] == ref]
            + sorted((r for r in rs if r["language"] != ref), key=lambda r: float(r["wer_pct"])))


def _name(cfg: dict, code: str, lang: str) -> str:
    return f"{cfg['languages'][code]['name_' + lang]} `{code}`"


def _cpu(name: str) -> str:
    return " ".join(re.sub(r"\((R|TM)\)", "", name).split())


def results_table(rows: list[dict], cfg: dict, condition: str, lang: str) -> str:
    de = lang == "de"
    d = _num(float(cfg["statistics"]["delta_pp"]), 0, lang)
    head = (["Sprache", "N", "WER [95 %-KI]", "Abstand zu Deutsch [KI, gemeinsam 95 %]", f"Urteil (δ = {d} pp)",
             "CER (Abstand)", "Schrifttreue"] if de else
            ["Language", "N", "WER [95% CI]", "Gap to German [joint 95% CI]", f"Verdict (δ = {d} pp)",
             "CER (gap)", "Script fidelity"])
    out = ["| " + " | ".join(head) + " |", "|---|---:|---|---|---|---|---|"]
    for r in _ordered(rows, cfg, condition):
        wer = f"{_pct(float(r['wer_pct']), lang)} {_interval(float(r['wer_ci95_lo']), float(r['wer_ci95_hi']), lang)}"
        if r["gap_wer_pp"]:
            gap = (f"{_num(float(r['gap_wer_pp']), 1, lang, True)} pp "
                   f"{_interval(float(r['gap_wer_ci_lo']), float(r['gap_wer_ci_hi']), lang, True)}")
            verdict = f"**{VERDICT[lang][r['verdict_wer']]}**"
            cer = f"{_pct(float(r['cer_pct']), lang)} ({_num(float(r['gap_cer_pp']), 1, lang, True)} pp)"
        else:
            gap, verdict, cer = ("Referenz" if de else "reference"), "–", _pct(float(r["cer_pct"]), lang)
        script = _pct(float(r["script_pct"]), lang, 0)
        if r["typical_ref"] != "0":
            script += f" · {r['typical_hyp']} {'von' if de else 'of'} {r['typical_ref']}"
        out.append(f"| {_name(cfg, r['language'], lang)} | {r['n']} | {wer} | {gap} | {verdict} | {cer} | {script} |")
    return "\n".join(out)


def details_table(rows: list[dict], cfg: dict, condition: str, lang: str) -> str:
    de = lang == "de"
    head = (["Sprache", "p (Abstand < δ), Holm", "p (Abstand > δ), Holm", "CER-Abstand [KI, gemeinsam 95 %]",
             "Urteil CER", "Spracherkennung richtig"] if de else
            ["Language", "p (gap < δ), Holm", "p (gap > δ), Holm", "CER gap [joint 95% CI]", "CER verdict",
             "Language ID correct"])
    out = ["| " + " | ".join(head) + " |", "|---|---:|---:|---|---|---:|"]
    for r in _ordered(rows, cfg, condition):
        lid = f"{r['lid_correct']}/{r['lid_n']}" if r["lid_n"] != "0" else "–"
        if r["gap_wer_pp"]:
            cells = [_p(float(r["p_wer_below_delta_holm"]), lang), _p(float(r["p_wer_above_delta_holm"]), lang),
                     f"{_num(float(r['gap_cer_pp']), 1, lang, True)} pp "
                     f"{_interval(float(r['gap_cer_ci_lo']), float(r['gap_cer_ci_hi']), lang, True)}",
                     VERDICT[lang][r["verdict_cer"]]]
        else:
            cells = ["–", "–", "Referenz" if de else "reference", "–"]
        out.append(f"| {_name(cfg, r['language'], lang)} | " + " | ".join(cells) + f" | {lid} |")
    return "\n".join(out)


def runtime_text(records: list[dict], cfg: dict, lang: str) -> str:
    de = lang == "de"
    audio = sum(r["audio_seconds"] for r in records) / 60
    asr = sum(r["asr_seconds"] for r in records) / 60
    lid = sum(r["lid"]["seconds"] for r in records if r.get("lid")) / 60
    cpus = sorted({f"{_cpu(r['env']['cpu'])}, {r['env']['cpu_threads']} {'Threads' if de else 'threads'}"
                   for r in records})
    m = cfg["model"]
    rtf = _num(asr / audio, 2, lang)
    if de:
        text = (f"Rechenzeit: {len(records)} Aufnahmen mit zusammen {_num(audio, 0, lang)} min Audio auf "
                f"{' / '.join(cpus)}, nur CPU; faster-whisper {m['name']}, {m['compute_type']}. Transkription "
                f"{_num(asr, 0, lang)} min (Echtzeitfaktor {rtf})")
        text += f", Spracherkennung zusätzlich {_num(lid, 0, lang)} min." if lid else "."
    else:
        text = (f"Compute time: {len(records)} recordings totalling {_num(audio, 0, lang)} min of audio on "
                f"{' / '.join(cpus)}, CPU only; faster-whisper {m['name']}, {m['compute_type']}. Transcription "
                f"{_num(asr, 0, lang)} min (real-time factor {rtf})")
        text += f", language identification another {_num(lid, 0, lang)} min." if lid else "."
    return text


def blocks(rows: list[dict], records: list[dict], cfg: dict) -> dict[str, str]:
    conds = [c for c in cfg["conditions"] if any(r["condition"] == c for r in rows)]
    out = {}
    for lang in ("de", "en"):
        for kind, fn in (("results", results_table), ("details", details_table)):
            parts = []
            for c in conds:
                if len(conds) > 1:
                    parts.append(f"**{'Bedingung' if lang == 'de' else 'Condition'} `{c}`**\n")
                parts.append(fn(rows, cfg, c, lang))
            out[f"{kind}-{lang}"] = "\n\n".join(parts)
        out[f"runtime-{lang}"] = runtime_text(records, cfg, lang)
    return out


def _pattern(name: str) -> re.Pattern:
    return re.compile(rf"(<!-- generated:{re.escape(name)} -->)(.*?)(<!-- /generated:{re.escape(name)} -->)", re.S)


def _padded(body: str) -> str:
    """Blank lines around the block keep Markdown tables apart from the marker comments."""
    return f"\n\n{body}\n\n"


def update(path: Path, generated: dict[str, str]) -> list[str]:
    """Replace the content between each pair of markers; returns the names that were not found."""
    text = path.read_text(encoding="utf-8")
    missing = []
    for name, body in generated.items():
        pattern = _pattern(name)
        if not pattern.search(text):
            missing.append(name)
            continue
        text = pattern.sub(lambda m: m.group(1) + _padded(body) + m.group(3), text)
    path.write_text(text, encoding="utf-8", newline="\n")
    return missing


def check(path: Path, generated: dict[str, str]) -> list[str]:
    """Names of blocks whose README content differs from the regenerated text (or are missing)."""
    text = path.read_text(encoding="utf-8")
    bad = []
    for name, body in generated.items():
        m = _pattern(name).search(text)
        if not m or m.group(2) != _padded(body):
            bad.append(name)
    return bad
