"""Command line: python -m audit {run,verify,inspect}."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import asr, chart, data, evaluate, readme, report
from .config import load_config
from .verify import README, is_main_results, verify


def log(msg: str) -> None:
    print(msg, flush=True)


def cmd_run(cfg: dict, args: argparse.Namespace) -> int:
    n = int(cfg["selection"]["n_sentences"])
    limit = args.limit or n
    if not 2 <= limit <= n:
        raise SystemExit(f"--limit must be between 2 and {n}")
    results = Path(args.results_dir or ("results" if args.limit is None else f"runs/probe-{limit}"))
    selection, source = data.prepare(cfg, Path(args.data_dir), log)
    store = asr.ResultStore(results / "raw_outputs.jsonl", log)
    asr.run(cfg, selection, store, limit, log)
    records = [r for r in store.finalize(cfg) if r["sentence_index"] < limit and r["condition"] in cfg["conditions"]]
    rows, _ = evaluate.evaluate(cfg, records)
    report.write_summary(rows, results / "summary.csv")
    report.write_acceptance_sheet(results / "acceptance_sheet.md", cfg, records, rows, source, results, limit)
    chart.write_chart(rows, cfg, results)
    if is_main_results(results) and README.exists():
        missing = readme.update(README, readme.blocks(rows, records, cfg))
        log("README.md: generated tables updated" + (f"; markers not found: {', '.join(missing)}" if missing else ""))
    log("")
    log(report.console_table(rows))
    log(f"results written to {results}/")
    return 0


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="python -m audit",
                                     description="ASR language-gap audit (faster-whisper on FLEURS).")
    parser.add_argument("--config", default="config.yaml", help="configuration file (default: config.yaml)")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="download data, transcribe (resumable), evaluate, write results/")
    run.add_argument("--limit", type=int, help="only the first N selected sentences per language (probe run); "
                                               "writes to runs/probe-N unless --results-dir is given")
    run.add_argument("--results-dir", help="output directory (default: results)")
    run.add_argument("--data-dir", default="data", help="where the selected WAV files go (default: data)")
    ver = sub.add_parser("verify", help="recompute the summary from raw outputs; check counts and hashes")
    ver.add_argument("--results-dir", default="results")
    ver.add_argument("--limit", type=int, help="expected sentences per language for a probe directory")
    sub.add_parser("inspect", help="show the FLEURS repository layout, download sizes and transcript columns")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    if args.command == "run":
        return cmd_run(cfg, args)
    if args.command == "verify":
        return 0 if verify(cfg, Path(args.results_dir), args.limit, log) else 1
    data.inspect(cfg, log)
    return 0


if __name__ == "__main__":
    sys.exit(main())
