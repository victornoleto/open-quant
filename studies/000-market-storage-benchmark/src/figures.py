"""Figures and summary.json from results/bench.json and results/ingest.json.

Every backend has a fixed color AND a fixed marker shape, so identity never depends on color alone
(palette checked for color-vision deficiency with the dataviz validator: worst adjacent protan ΔE 11.8).
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import RESULTS, STUDY  # noqa: E402

ASSETS = STUDY / "assets"
STYLE = {  # fixed order: color follows the backend, never its rank
    "duckdb": ("#257de0", "o"),
    "parquet+duckdb": ("#f47230", "s"),
    "parquet": ("#00b894", "D"),
    "timescale": ("#f2a600", "^"),
    "postgres": ("#ee7fac", "v"),
    "sqlite": ("#008a17", "X"),
}
LABELS = {
    "daily_one": "Daily: one series", "daily_all": "Daily: all 87 series", "bars_full": "1m: 9M bars to pandas",
    "bars_year": "1m: one year", "bars_1h": "1m: 11y resampled to 1h", "bars_daily4": "1m: 4 pairs daily close",
    "panel_wide": "Panel: 751-stock close matrix", "panel_one": "Panel: one stock", "panel_xsec": "Panel: one day cross-section",
    "panel_monthly": "Panel: monthly returns", "opt_chain": "Options: one day chain", "opt_contract": "Options: one contract history",
    "opt_agg": "Options: IV by year × tenor (scan)",
}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False})


def latency(bench):
    tests = [t for t in LABELS if t in bench]
    fig, ax = plt.subplots(figsize=(10, 7.2))
    y = np.arange(len(tests))[::-1]
    for b, (color, marker) in STYLE.items():
        ms = [bench[t][b]["ms"] for t in tests]
        ax.scatter(ms, y, s=70, color=color, marker=marker, edgecolors="white", linewidths=1.5, zorder=4 if b == "duckdb" else 3, label=b)
    for yi, t in zip(y, tests):
        best = min(STYLE, key=lambda b: bench[t][b]["ms"])
        ax.hlines(yi, min(bench[t][b]["ms"] for b in STYLE), max(bench[t][b]["ms"] for b in STYLE), color=GRID, lw=2, zorder=1)
        ax.annotate(f"fastest: {best}", (bench[t][best]["ms"], yi), xytext=(0, 9), textcoords="offset points", ha="center",
                    fontsize=8, color=INK2)
    ax.set_xscale("log")
    ax.set_yticks(y, [LABELS[t] for t in tests])
    ax.set_xlabel("median of 5 warm runs, milliseconds (log scale; left is faster)")
    ax.grid(axis="x", color=GRID, zorder=0)
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=6, frameon=False, handletextpad=0.3, columnspacing=1.2)
    ax.set_title("Query latency by storage engine", loc="left", color=INK, pad=30, fontsize=13)
    fig.tight_layout()
    fig.savefig(ASSETS / "fig01-query-latency.png", dpi=160)
    plt.close(fig)


def slowdown(bench):
    tests = [t for t in LABELS if t in bench]
    backends = list(STYLE)
    m = np.array([[bench[t][b]["ms"] / min(bench[t][x]["ms"] for x in backends) for b in backends] for t in tests])
    fig, ax = plt.subplots(figsize=(9, 6.4))
    ax.imshow(np.log10(m), cmap="Blues", vmin=0, vmax=3, aspect="auto")  # one hue, light (fast) to dark (slow)
    for i in range(len(tests)):
        for j in range(len(backends)):
            v = m[i, j]
            ax.text(j, i, "best" if v < 1.005 else (f"{v:.1f}×" if v < 10 else f"{v:.0f}×"), ha="center", va="center",
                    fontsize=9, color="white" if np.log10(v) > 1.6 else INK, fontweight="bold" if v < 1.005 else "normal")
    ax.set_xticks(range(len(backends)), backends)
    ax.set_yticks(range(len(tests)), [LABELS[t] for t in tests])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.xaxis.tick_top()
    ax.set_title("Times slower than the fastest engine, per query", loc="left", color=INK, pad=28, fontsize=13)
    fig.tight_layout()
    fig.savefig(ASSETS / "fig02-slowdown-matrix.png", dpi=160)
    plt.close(fig)


def ingest_disk(ing):
    backends = ["duckdb", "parquet", "sqlite", "postgres", "timescale"]
    secs = [sum(ing["seconds"][b].values()) for b in backends]
    gb = [sum(ing["bytes"][b].values()) / 1e9 for b in backends]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    for ax, vals, title, fmt in ((axes[0], secs, "Load time, seconds (57M rows)", "{:.0f} s"),
                                 (axes[1], gb, "Size on disk, GB", "{:.2f} GB")):
        y = np.arange(len(backends))[::-1]
        ax.barh(y, vals, color=[STYLE[b][0] for b in backends], height=0.62, edgecolor="white", linewidth=2)
        for yi, v in zip(y, vals):
            ax.text(v, yi, "  " + fmt.format(v), va="center", fontsize=9, color=INK)
        ax.set_yticks(y, backends)
        ax.set_xlim(0, max(vals) * 1.25)
        ax.set_title(title, loc="left", color=INK, fontsize=11)
        ax.grid(axis="x", color=GRID)
        ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(ASSETS / "fig03-load-and-disk.png", dpi=160)
    plt.close(fig)


def summary(bench, ing):
    backends = list(STYLE)
    wins = {b: sum(1 for t in LABELS if min(backends, key=lambda x: bench[t][x]["ms"]) == b) for b in backends}
    same = {t: len({bench[t][b]["rows"] for b in backends}) == 1 and
            max(bench[t][b]["checksum"] for b in backends) - min(bench[t][b]["checksum"] for b in backends)
            <= 1e-6 * max(1.0, abs(bench[t]["duckdb"]["checksum"])) for t in LABELS}
    geo = {b: float(np.exp(np.mean([np.log(bench[t][b]["ms"] / bench[t]["duckdb"]["ms"]) for t in LABELS]))) for b in backends}
    out = {"wins": wins, "geomean_vs_duckdb": {b: round(v, 2) for b, v in geo.items()}, "results_identical": same,
           "load_seconds": {b: round(sum(v.values()), 1) for b, v in ing["seconds"].items()},
           "disk_gb": {b: round(sum(v.values()) / 1e9, 2) for b, v in ing["bytes"].items()}}
    (RESULTS / "summary.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    bench = json.loads((RESULTS / "bench.json").read_text())
    ing = json.loads((RESULTS / "ingest.json").read_text())
    latency(bench)
    slowdown(bench)
    ingest_disk(ing)
    print(json.dumps(summary(bench, ing), indent=1))
