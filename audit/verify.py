"""Recompute the summary from the stored raw outputs and check counts and hashes."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Callable

from . import asr, data, evaluate, readme, report

README = Path("README.md")


def is_main_results(results_dir: Path) -> bool:
    """Only the published results/ directory feeds README.md (probe runs never do)."""
    return results_dir.resolve() == Path("results").resolve()


class Checker:
    def __init__(self, log: Callable[[str], None]):
        self.log = log
        self.failures = 0

    def check(self, ok: bool, what: str, detail: str = "") -> bool:
        self.log(f"[{'ok' if ok else 'FAIL'}] {what}" + (f" — {detail}" if detail else ""))
        self.failures += not ok
        return ok


def _load_records(path: Path) -> list[dict]:
    records = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path}: line {n} is not valid JSON ({exc})") from exc
    return records


def _check_selection(cfg: dict, records: list[dict], limit: int, c: Checker) -> None:
    """Re-derive the sentence selection from the FLEURS transcripts, if they are in the local cache."""
    from huggingface_hub import hf_hub_download

    ds = cfg["dataset"]
    recordings = {}
    try:
        for lang in cfg["languages"]:
            path = hf_hub_download(ds["repo_id"], data.tsv_repo_path(lang, ds["split"]), repo_type="dataset",
                                   revision=ds["revision"], local_files_only=True)
            recordings[lang] = data.read_tsv(path, lang)
    except Exception:  # noqa: BLE001 - any cache miss means: skip this optional check
        c.log("[skip] selection check — FLEURS transcripts are not in the local Hugging Face cache")
        return
    ids = data.select_sentence_ids({l: {r.sentence_id for r in recs} for l, recs in recordings.items()},
                                   int(cfg["selection"]["n_sentences"]), int(cfg["selection"]["seed"]))[:limit]
    expected = {}
    for lang, recs in recordings.items():
        for sid in ids:
            r = data.first_recording(recs, sid)
            expected[(lang, sid)] = (r.file_name, r.raw_transcription)
    mismatches = [r for r in records if (r["lang"], r["sentence_id"]) in expected
                  and (r["file_name"], r["reference"]) != expected[(r["lang"], r["sentence_id"])]]
    got = {(r["lang"], r["sentence_id"]) for r in records}
    c.check(got == set(expected) and not mismatches,
            "selection matches seed, transcripts and file-name rule",
            f"{len(set(expected) ^ got)} ID differences, {len(mismatches)} file/reference differences")


def verify(cfg: dict, results_dir: Path, limit: int | None = None, log: Callable[[str], None] = print) -> bool:
    c = Checker(log)
    raw_path, summary_path = results_dir / "raw_outputs.jsonl", results_dir / "summary.csv"
    sheet_path = results_dir / "acceptance_sheet.md"
    for p in (raw_path, summary_path, sheet_path):
        if not p.exists():
            c.check(False, f"{p} exists")
            return False

    recorded = report.parse_sheet_hashes(sheet_path)
    for name, path in (("raw_outputs.jsonl", raw_path), ("summary.csv", summary_path)):
        actual = data.sha256_file(path)
        c.check(actual == recorded.get(name), f"SHA-256 of {name}", actual)
    c.check(cfg["_sha256"] == recorded.get("config.yaml"), "config.yaml unchanged since the run", cfg["_sha256"])

    records = _load_records(raw_path)
    langs, conds = list(cfg["languages"]), list(cfg["conditions"])
    n = limit or int(cfg["selection"]["n_sentences"])
    keys = Counter((r["condition"], r["lang"], r["sentence_id"]) for r in records)
    c.check(all(v == 1 for v in keys.values()), "no duplicate recordings")
    c.check(len(records) == len(conds) * len(langs) * n, "number of recordings",
            f"{len(records)} found, {len(conds)} conditions × {len(langs)} languages × {n} sentences expected")
    for cond in conds:
        cid = asr.condition_id(cfg, cond)
        per_lang = {l: sorted(r["sentence_id"] for r in records if r["condition"] == cond and r["lang"] == l)
                    for l in langs}
        counts = {l: len(v) for l, v in per_lang.items()}
        c.check(all(v == n for v in counts.values()), f"{cond}: {n} recordings per language", str(counts))
        c.check(len({tuple(v) for v in per_lang.values()}) == 1, f"{cond}: same sentence IDs in every language")
        ids_used = {r["config_id"] for r in records if r["condition"] == cond}
        c.check(ids_used == {cid}, f"{cond}: model/condition fingerprint matches config.yaml", ", ".join(sorted(ids_used)))
    _check_selection(cfg, records, n, c)

    rows, _ = evaluate.evaluate(cfg, records)
    header, stored = report.read_summary(summary_path)
    c.check(header == list(evaluate.SUMMARY_COLUMNS), "summary.csv columns")
    diffs = []
    if len(rows) != len(stored):
        diffs.append(f"{len(rows)} recomputed rows vs {len(stored)} stored")
    for new, old in zip(rows, stored):
        for col in evaluate.SUMMARY_COLUMNS:
            if new[col] != old.get(col):
                diffs.append(f"{new['condition']}/{new['language']}/{col}: {old.get(col)!r} -> {new[col]!r}")
    c.check(not diffs, "summary.csv recomputed from raw outputs", "; ".join(diffs[:5]))
    if is_main_results(results_dir) and README.exists():
        bad = readme.check(README, readme.blocks(rows, records, cfg))
        c.check(not bad, "README.md tables and run time match the raw outputs", ", ".join(bad))
    log(f"verify: {'all checks passed' if c.failures == 0 else f'{c.failures} check(s) failed'}")
    return c.failures == 0
