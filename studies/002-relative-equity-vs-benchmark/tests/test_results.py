"""The committed results back the report: bars recomputed from meta.yaml, REPORT tables equal to the JSON."""

import json
import sys
from pathlib import Path

import pytest
import yaml

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import run  # noqa: E402

META = yaml.safe_load((STUDY / "meta.yaml").read_text())
SUMMARY = json.loads((STUDY / "results/summary.json").read_text())
REPORT = (STUDY / "REPORT.md").read_text()


@pytest.mark.parametrize("name", run.NAMES)
def test_bars_match_summary(name):
    item = SUMMARY["strategies"][name]
    assert run.verdicts(item) == item["verdicts"]
    tel = META["bars"]["telltale"]
    assert item["verdicts"]["post_bar"] == (item["relative"]["pct_above"] >= META["bars"]["post_pct_above"])
    assert item["verdicts"]["telltale_bar"] == all(
        item[f"telltale_{h}y"]["p_gt1"] >= tel["min_p"] and item[f"telltale_{h}y"]["excess_ann_p50"] >= tel["min_excess"]
        for h in tel["horizons"])


@pytest.mark.parametrize("table", run.TABLES, ids=lambda t: t.__name__)
def test_report_tables_match_results(table):
    assert table(SUMMARY) in REPORT


def test_what_changed_lists_the_post_numbers():
    section = REPORT.split("## What changed vs the original post", 1)[1].split("\n## ", 1)[0]
    for number in ("99.83%", "256.0", "1.44", "0.38", "60.5", "0.752", "0.853", "0.653"):
        assert number in section


def test_trial_family_is_registered_with_the_meta_count():
    from oq_tools.validation import trials
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials"]


def test_figures_exist():
    for name in ("fig01-equity", "fig02-relative-1986", "fig03-relative-2000", "fig04-telltale", "fig05-drawdowns"):
        assert (STUDY / "assets" / f"{name}.png").stat().st_size > 10_000
