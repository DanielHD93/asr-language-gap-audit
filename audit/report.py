"""Write summary.csv and acceptance_sheet.md, and format the console table."""

from __future__ import annotations

import csv
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .data import sha256_file
from .evaluate import SUMMARY_COLUMNS

VERDICT_DE = {"met": "erfüllt", "missed": "verfehlt", "open": "offen"}
_HASH_ROW = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*`([0-9a-f]{64})`\s*\|")


def write_summary(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=SUMMARY_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_summary(path: Path) -> tuple[list[str], list[dict]]:
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def console_table(rows: list[dict]) -> str:
    lines = []
    for cond in dict.fromkeys(r["condition"] for r in rows):
        rs = [r for r in rows if r["condition"] == cond]
        level = next((r["gap_ci_level"] for r in rs if r["gap_wer_pp"]), "")
        lines.append(f"condition {cond}: n = {rs[0]['n']} sentences per language; "
                     f"gap intervals at {float(level) * 100:.2f} % each (Bonferroni, joint 95 %); "
                     f"delta = {rs[0]['delta_pp']} pp")
        lines.append(f"{'language':9s} {'WER %':>6s} {'[95 % CI]':>15s} {'gap pp':>7s} {'[joint CI]':>17s} "
                     f"{'verdict':8s} {'CER %':>6s} {'gap pp':>7s} {'script':>7s} {'typical':>9s} {'LID':>6s}")
        for r in rs:
            gap = (f"{float(r['gap_wer_pp']):+7.1f} [{float(r['gap_wer_ci_lo']):+6.1f}, {float(r['gap_wer_ci_hi']):+6.1f}]"
                   if r["gap_wer_pp"] else f"{'(reference)':>25s}")
            cgap = f"{float(r['gap_cer_pp']):+7.1f}" if r["gap_cer_pp"] else f"{'':7s}"
            typical = f"{r['typical_hyp']}/{r['typical_ref']}" if r["typical_ref"] != "0" else "-"
            lid = f"{float(r['lid_pct']):5.0f}%" if r["lid_pct"] else "-"
            lines.append(
                f"{r['language']:9s} {float(r['wer_pct']):6.1f} [{float(r['wer_ci95_lo']):5.1f}, {float(r['wer_ci95_hi']):5.1f}] "
                f"{gap} {r['verdict_wer'] or '':8s} {float(r['cer_pct']):6.1f} {cgap} "
                f"{float(r['script_pct']):6.0f}% {typical:>9s} {lid:>6s}")
        lines.append("")
    return "\n".join(lines)


def parse_sheet_hashes(path: Path) -> dict[str, str]:
    """Read the `| `file` | `sha256` |` rows of acceptance_sheet.md."""
    hashes = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = _HASH_ROW.match(line)
        if m:
            hashes[m.group(1)] = m.group(2)
    return hashes


def _minutes(seconds: float) -> str:
    return f"{seconds / 60:.1f} min"


def write_acceptance_sheet(path: Path, cfg: dict, records: list[dict], rows: list[dict], source: dict,
                           results_dir: Path, limit: int) -> None:
    langs = list(cfg["languages"])
    conds = list(cfg["conditions"])
    m = cfg["model"]
    st = cfg["statistics"]
    expected = len(conds) * len(langs) * limit
    keys = Counter((r["condition"], r["lang"], r["sentence_id"]) for r in records)
    id_sets = {(c, l): frozenset(r["sentence_id"] for r in records if r["condition"] == c and r["lang"] == l)
               for c in conds for l in langs}
    same_ids = all(len({id_sets[(c, l)] for l in langs}) == 1 for c in conds)
    envs = Counter((r["env"]["cpu"], r["env"]["cpu_threads"], r["env"]["faster_whisper"], r["env"]["ctranslate2"])
                   for r in records)
    level = next((float(r["gap_ci_level"]) for r in rows if r["gap_wer_pp"]), float("nan"))
    by_row = {(r["condition"], r["language"]): r for r in rows}

    out = [
        "# Abnahmeblatt · Acceptance sheet",
        "",
        f"faster-whisper `{m['name']}` on FLEURS `{cfg['dataset']['split']}` · {limit} sentences per language · "
        f"conditions: {', '.join(conds)} · written {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC",
        "",
        "## Zählwerte · Counts",
        "",
        "| Bedingung · condition | Sprache · language | Aufnahmen · recordings | leere Ausgaben · empty | "
        "Temperatur-Fallback · fallback | LID richtig · correct |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for c in conds:
        for l in langs:
            r = by_row.get((c, l), {})
            out.append(f"| {c} | {l} | {len(id_sets[(c, l)])} | {r.get('empty_hypotheses', '')} | "
                       f"{r.get('fallback_recordings', '')} | {r.get('lid_correct', '')}/{r.get('lid_n', '')} |")
    out += [
        "",
        f"Records: **{len(records)}** of {expected} expected · duplicates: "
        f"{sum(v - 1 for v in keys.values())} · same sentence IDs in every language: {'yes' if same_ids else 'NO'} · "
        f"FLEURS sentence IDs shared by all {len(langs)} languages: {source.get('shared_sentence_ids', '?')}",
        "",
        "## Hashes (SHA-256)",
        "",
        "| Datei · file | SHA-256 |",
        "|---|---|",
        f"| `config.yaml` | `{cfg['_sha256']}` |",
        f"| `raw_outputs.jsonl` | `{sha256_file(results_dir / 'raw_outputs.jsonl')}` |",
        f"| `summary.csv` | `{sha256_file(results_dir / 'summary.csv')}` |",
        "",
        f"Source: `{source['repo_id']}` @ `{source['revision']}`; model: `{m['repo_id']}` @ `{m['revision']}`.",
        "",
        "| Sprache · language | `test.tsv` | `audio/test.tar.gz` (LFS) |",
        "|---|---|---|",
    ]
    split = source["split"]
    for l in langs:
        out.append(f"| {l} | `{source['tsv_sha256'][f'data/{l}/{split}.tsv']}` | "
                   f"`{source['archive_sha256'][f'data/{l}/audio/{split}.tar.gz']}` |")
    out += [
        "",
        "## Konfiguration · Configuration",
        "",
        f"- Model: `{m['repo_id']}`, {m['device']}, {m['compute_type']}, {m['cpu_threads']} threads, beam {m['beam_size']}, "
        f"condition_on_previous_text={m['condition_on_previous_text']}, VAD={m['vad_filter']}, language given per "
        f"recording, faster-whisper default temperature fallback (seed {m['sampling_seed']}); "
        f"language-ID pass: {m['language_id']}",
        f"- Selection: {cfg['selection']['n_sentences']} sentence IDs shared by all languages, ranked by "
        f"SHA-256(\"{cfg['selection']['seed']}:<id>\"); one recording per ID and language (first by file name)",
        f"- Normalization: NFKC, lowercase (Turkish I/İ), apostrophes deleted, other punctuation/symbols to space, "
        f"Arabic tatweel/diacritics removed, Ye/Kaf unified, Arabic-Indic/Persian digits to 0-9, "
        f"ZWNJ → {cfg['normalization']['zwnj']}",
        f"- Script fidelity: output counts as in the expected script if ≥ {cfg['script_fidelity']['min_share'] * 100:.0f} % "
        f"of its letters are",
        f"- Statistics: paired bootstrap over sentence IDs, {st['bootstrap_reps']} replicates, seed {st['seed']}; "
        f"gap intervals at {level * 100:.2f} % each (Bonferroni, joint {(1 - st['alpha']) * 100:.0f} %); one-sided "
        f"bootstrap p-values with Holm; δ = {st['delta_pp']} pp (illustrative)",
    ]
    if "telefon" in conds:
        t = cfg["telefon"]
        out.append(f"- telefon: {t['resample_hz']} Hz, band-pass {t['band_hz'][0]}–{t['band_hz'][1]} Hz "
                   f"(order {t['filter_order']}), white noise {t['snr_db']} dB SNR, seed {t['seed']}")
    audio = sum(r["audio_seconds"] for r in records)
    asr = sum(r["asr_seconds"] for r in records)
    lid = sum(r["lid"]["seconds"] for r in records if r.get("lid"))
    out += ["", "## Rechenzeit · Compute", ""]
    for (cpu, threads, fw, ct2), count in envs.items():
        out.append(f"- {cpu}, {threads} threads; faster-whisper {fw}, ctranslate2 {ct2} ({count} recordings)")
    out.append(f"- Audio {_minutes(audio)}; transcription {_minutes(asr)} (real-time factor {asr / audio:.2f}); "
               f"language ID {_minutes(lid)}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
