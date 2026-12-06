"""Checks the committed results back the report: same answers everywhere, and the headline claims still hold."""
import json
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
BENCH = json.loads((STUDY / "results/bench.json").read_text())
SUMMARY = json.loads((STUDY / "results/summary.json").read_text())
BACKENDS = ["parquet", "parquet+duckdb", "duckdb", "postgres", "timescale", "sqlite"]
TESTS = [t for t in BENCH if t != "_connect"]


@pytest.mark.parametrize("test", TESTS)
def test_every_backend_returns_the_same_answer(test):
    rows = {BENCH[test][b]["rows"] for b in BACKENDS}
    sums = [BENCH[test][b]["checksum"] for b in BACKENDS]
    assert len(rows) == 1
    assert max(sums) - min(sums) <= 1e-6 * max(1.0, abs(sums[0]))


def test_duckdb_is_fastest_overall_and_postgres_wins_nothing():
    # geometric mean of the per-query slowdown vs DuckDB: stable across reruns, unlike the win count on ~1 ms queries
    geo = SUMMARY["geomean_vs_duckdb"]
    assert min(geo, key=geo.get) == "duckdb"
    assert geo["postgres"] > 3 and geo["timescale"] > 3
    assert SUMMARY["wins"]["postgres"] == 0 and SUMMARY["wins"]["timescale"] == 0


def test_figures_exist():
    for name in ("fig01-query-latency.png", "fig02-slowdown-matrix.png", "fig03-load-time.png", "fig04-disk-size.png"):
        assert (STUDY / "assets" / name).stat().st_size > 10_000
