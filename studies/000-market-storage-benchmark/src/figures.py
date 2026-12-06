"""Figures and summary.json from results/bench.json and results/ingest.json, drawn with oq_tools.report.charts.

Each backend keeps its column (so its color, symbol and dash) in every figure: identity never moves with rank.
"""
import json

import numpy as np
import pandas as pd

from common import RESULTS, STUDY
from oq_tools.report import charts

ASSETS = STUDY / "assets"
BACKENDS = ["duckdb", "parquet+duckdb", "parquet", "timescale", "postgres", "sqlite"]  # fixed order
LABELS = {
    "daily_one": "Daily: one series", "daily_all": "Daily: all 87 series", "bars_full": "1m: 9M bars to pandas",
    "bars_year": "1m: one year", "bars_1h": "1m: 11y resampled to 1h", "bars_daily4": "1m: 4 pairs daily close",
    "panel_wide": "Panel: 751-stock close matrix", "panel_one": "Panel: one stock", "panel_xsec": "Panel: one day cross-section",
    "panel_monthly": "Panel: monthly returns", "opt_chain": "Options: one day chain", "opt_contract": "Options: one contract history",
    "opt_agg": "Options: IV by year × tenor (scan)",
}


def latency(bench):
    tests = [t for t in LABELS if t in bench]
    df = pd.DataFrame({b: [bench[t][b]["ms"] for t in tests] for b in BACKENDS}, index=[LABELS[t] for t in tests])
    fig = charts.dot(df, title="Query latency by storage engine", log=True,
                     subtitle="Median of 5 warm runs; left is faster", x_title="milliseconds (log scale)")
    charts.save(fig, ASSETS / "fig01-query-latency.png")


def slowdown(bench):
    tests = [t for t in LABELS if t in bench]
    m = pd.DataFrame([[bench[t][b]["ms"] / min(bench[t][x]["ms"] for x in BACKENDS) for b in BACKENDS] for t in tests],
                     index=[LABELS[t] for t in tests], columns=BACKENDS)
    text = m.map(lambda v: "best" if v < 1.005 else (f"{v:.1f}×" if v < 10 else f"{v:.0f}×"))
    fig = charts.heatmap(m, title="Times slower than the fastest engine, per query", text=text, z=np.log10(m),
                         subtitle="Color on a log scale: light is fast, dark is slow")
    charts.save(fig, ASSETS / "fig02-slowdown-matrix.png")


def ingest_disk(ing):
    backends = ["duckdb", "parquet", "sqlite", "postgres", "timescale"]
    secs = pd.DataFrame({"seconds": [sum(ing["seconds"][b].values()) for b in backends]}, index=backends)
    gb = pd.DataFrame({"GB": [sum(ing["bytes"][b].values()) / 1e9 for b in backends]}, index=backends)
    charts.save(charts.bar(secs, title="Load time, 57M rows", subtitle="Seconds; shorter is better", orientation="h",
                           value_format="{:.0f} s"), ASSETS / "fig03-load-time.png")
    charts.save(charts.bar(gb, title="Size on disk", subtitle="GB; shorter is better", orientation="h",
                           value_format="{:.2f} GB"), ASSETS / "fig04-disk-size.png")


def summary(bench, ing):
    backends = BACKENDS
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
