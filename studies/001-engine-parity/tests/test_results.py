"""The committed results back the report: limits from meta.yaml hold and the REPORT tables match the JSON."""

import json
import sys
from pathlib import Path

import pytest
import yaml

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import run  # noqa: E402

META = yaml.safe_load((STUDY / "meta.yaml").read_text())
CROSSLIB = json.loads((STUDY / "results/crosslib.json").read_text())
PARITY = json.loads((STUDY / "results/parity.json").read_text())
REPORT = (STUDY / "REPORT.md").read_text()


@pytest.mark.parametrize("case", sorted(CROSSLIB))
def test_crosslib_within_limits(case):
    lim = META["limits"]
    for key in ("vs_bt", "vs_vectorbt"):
        assert CROSSLIB[case][key]["max_rel_gap"] <= lim["crosslib_max_rel_gap"]
        assert CROSSLIB[case][key]["ret_corr"] >= lim["crosslib_min_ret_corr"]
    for metric, v in CROSSLIB[case]["stats"].items():
        assert abs(v["oq_tools"] - v["quantstats"]) <= lim["stats_max_abs_diff"][metric]


def test_parity_suite_rejects_nothing_unexplained():
    failed = {tool for tool, s in PARITY["tools"].items() if s["failed_tests"]}
    caveats = REPORT.split("## Caveats", 1)[1].split("\n## ", 1)[0]
    assert all(f"`{tool}`" in caveats for tool in failed)


@pytest.mark.parametrize("table", ["crosslib_table", "stats_table", "parity_table"])
def test_report_tables_match_results(table):
    data = PARITY if table == "parity_table" else CROSSLIB
    assert getattr(run, table)(data) in REPORT


def test_figures_exist():
    for name in ("fig01-crosslib-curves.png", "fig02-crosslib-gap.png"):
        assert (STUDY / "assets" / name).stat().st_size > 10_000
