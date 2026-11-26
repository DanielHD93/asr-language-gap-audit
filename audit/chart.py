"""chart.png / chart.svg: WER and CER per language, the German reference and the threshold delta.

Top row: corpus-level WER and CER per language with 95 % bootstrap intervals; the vertical
line marks German. Bottom row: gap to German with the paired, Bonferroni-adjusted intervals
the verdicts use, the German reference at 0 and the threshold delta. Everything is read from
the summary rows, so the chart always matches summary.csv.
"""

from __future__ import annotations

from pathlib import Path

SURFACE, INK, INK2 = "#ffffff", "#191919", "#666666"
GRID, AXIS = "#e7e7e7", "#c2c2c2"
SERIES = ("#257de0", "#f47230")   # one hue per condition (categorical slots 1-2); German stays neutral
REFERENCE = "#666666"


def _style_axis(ax) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.grid(axis="x", color=GRID, linewidth=0.8, linestyle="-")
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", colors=INK2, labelsize=9.5, length=0)
    ax.tick_params(axis="y", labelcolor=INK, labelsize=10)


def _f(row: dict, key: str) -> float:
    return float(row[key])


def write_chart(rows: list[dict], cfg: dict, out_dir: Path) -> list[Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "svg.hashsalt": "asr-language-gap-audit",
                         "axes.titlelocation": "left"})
    ref = cfg["reference_language"]
    conds = [c for c in cfg["conditions"] if any(r["condition"] == c for r in rows)]
    data = {c: {r["language"]: r for r in rows if r["condition"] == c} for c in conds}
    comps = sorted((l for l in cfg["languages"] if l != ref), key=lambda l: _f(data[conds[0]][l], "wer_pct"))
    rows_top, rows_bottom = [ref] + comps, comps
    delta = float(cfg["statistics"]["delta_pp"])
    offsets = {c: (i - (len(conds) - 1) / 2) * 0.22 for i, c in enumerate(conds)}

    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.4), facecolor=SURFACE, sharey="row",
                             gridspec_kw={"height_ratios": [len(rows_top), len(rows_bottom)],
                                          "hspace": 0.42, "wspace": 0.22})
    for col, metric in enumerate(("wer", "cer")):
        top, bottom = axes[0][col], axes[1][col]
        for ax in (top, bottom):
            _style_axis(ax)

        # Top: rates with 95 % intervals; German in neutral gray with a reference line.
        top.axvline(_f(data[conds[0]][ref], f"{metric}_pct"), color=REFERENCE, linewidth=1.2, zorder=1)
        hi_max = 0.0
        for c in conds:
            for y, lang in enumerate(rows_top):
                r = data[c][lang]
                color = REFERENCE if lang == ref else SERIES[conds.index(c)]
                lo, hi, val = _f(r, f"{metric}_ci95_lo"), _f(r, f"{metric}_ci95_hi"), _f(r, f"{metric}_pct")
                hi_max = max(hi_max, hi)
                top.hlines(y + offsets[c], lo, hi, color=color, linewidth=2, capstyle="round", zorder=2)
                top.plot(val, y + offsets[c], "o", ms=7.5, mfc=color, mec=SURFACE, mew=1.5, zorder=3)
        top.set_xlim(0, hi_max * 1.06)
        top.set_title(f"{metric.upper()} (%) · 95 % interval", fontsize=11, color=INK, fontweight="semibold", pad=22)

        # Bottom: paired gap to German with the Bonferroni intervals behind the verdicts.
        bottom.axvline(0, color=REFERENCE, linewidth=1.2, zorder=1)
        bottom.axvline(delta, color=INK, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
        lo_min, hi_max = 0.0, delta
        for c in conds:
            for y, lang in enumerate(rows_bottom):
                r = data[c][lang]
                lo, hi, val = _f(r, f"gap_{metric}_ci_lo"), _f(r, f"gap_{metric}_ci_hi"), _f(r, f"gap_{metric}_pp")
                lo_min, hi_max = min(lo_min, lo), max(hi_max, hi)
                bottom.hlines(y + offsets[c], lo, hi, color=SERIES[conds.index(c)], linewidth=2, capstyle="round", zorder=2)
                bottom.plot(val, y + offsets[c], "o", ms=7.5, mfc=SERIES[conds.index(c)], mec=SURFACE, mew=1.5, zorder=3)
                if len(conds) == 1:
                    bottom.annotate(r[f"verdict_{metric}"], xy=(1.0, y), xycoords=("axes fraction", "data"),
                                    xytext=(6, 0), textcoords="offset points", va="center", ha="left",
                                    fontsize=9, color=INK2)
        span = hi_max - lo_min
        bottom.set_xlim(lo_min - 0.05 * span, hi_max + 0.05 * span)
        bottom.set_title(f"{metric.upper()} gap to German (pp) · joint 95 % interval", fontsize=11, color=INK,
                         fontweight="semibold", pad=22)
        bottom.annotate("German", xy=(0, 1.0), xycoords=("data", "axes fraction"), xytext=(-4, 4),
                        textcoords="offset points", ha="right", va="bottom", fontsize=9, color=INK2)
        bottom.annotate(f"δ = {delta:g} pp", xy=(delta, 1.0), xycoords=("data", "axes fraction"), xytext=(4, 4),
                        textcoords="offset points", ha="left", va="bottom", fontsize=9, color=INK)
        top.annotate("German", xy=(_f(data[conds[0]][ref], f"{metric}_pct"), 1.0),
                     xycoords=("data", "axes fraction"), xytext=(4, 4), textcoords="offset points",
                     ha="left", va="bottom", fontsize=9, color=INK2)

    for ax, labels in ((axes[0][0], rows_top), (axes[1][0], rows_bottom)):
        ax.set_yticks(range(len(labels)), labels)
        ax.set_ylim(len(labels) - 0.5, -0.5)

    if len(conds) > 1:
        handles = [plt.Line2D([], [], marker="o", color=SERIES[i], linewidth=2, ms=7, mec=SURFACE, label=c)
                   for i, c in enumerate(conds)]
        fig.legend(handles=handles, loc="upper right", frameon=False, fontsize=9.5, labelcolor=INK2)

    first = data[conds[0]][ref]
    st, m = cfg["statistics"], cfg["model"]
    level = float(next(r["gap_ci_level"] for r in data[conds[0]].values() if r["gap_ci_level"])) * 100
    note = (f"FLEURS {cfg['dataset']['split']} split, {first['n']} sentences per language · faster-whisper "
            f"{m['name']} ({m['device'].upper()}, {m['compute_type']}, beam {m['beam_size']}) · paired bootstrap over "
            f"sentences, {int(st['bootstrap_reps']):,} replicates\n"
            f"Gap intervals Bonferroni-adjusted for {len(comps)} comparisons ({level:.2f} % each) · δ is an "
            f"illustrative threshold · met: interval below δ, missed: above δ, open: interval includes δ")
    fig.text(0.015, 0.012, note, fontsize=8.5, color=INK2, ha="left", va="bottom", linespacing=1.5)
    fig.subplots_adjust(left=0.075, right=0.93, top=0.93, bottom=0.11)

    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [out_dir / "chart.png", out_dir / "chart.svg"]
    fig.savefig(paths[0], dpi=200, facecolor=SURFACE, metadata={"Software": None})
    fig.savefig(paths[1], facecolor=SURFACE, metadata={"Date": None, "Creator": None})
    plt.close(fig)
    return paths
