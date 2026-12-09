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


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"]
    bars = META["bars"]
    blend = SUMMARY["strategies"][run.BLEND]
    assert SUMMARY["verdicts"]["H4"] == all(
        blend["telltale"][str(h)]["p_gt1"] >= bars["h4"]["min_p"]
        and blend["telltale"][str(h)]["excess_ann_p50"] >= bars["h4"]["min_excess"] for h in bars["h4"]["horizons"])
    assert SUMMARY["verdicts"]["H3"] == (SUMMARY["edit"]["sharpe_gain"] >= bars["h3"]["min_sharpe_gain"]
                                         and SUMMARY["edit"]["drawdown_gain"] >= bars["h3"]["min_drawdown_gain"])


def test_registered_trials_match_the_family():
    from oq_tools.validation import trials
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials"] == len(run.NAMES)
    for item in SUMMARY["strategies"].values():
        assert item["gates"]["detail"]["dsr"]["n_trials_family"] == META["n_trials"]


@pytest.mark.parametrize("table", run.TABLES, ids=lambda t: t.__name__)
def test_report_tables_match_results(table):
    assert table(SUMMARY) in REPORT


def test_what_changed_lists_the_post_numbers():
    section = REPORT.split("## What changed vs the original post", 1)[1].split("\n## ", 1)[0]
    for number in ("0.68", "0.82", "13.4%", "14.2%", "-55.0%", "5.7%", "-0.9%", "-47%", "-30%", "0.96", "-32.0%",
                   "0.47", "-67.9%"):
        assert number in section


def test_prose_quotes_the_verdicts():
    tldr = REPORT.split("**TL;DR**", 1)[1].split("\n## ", 1)[0]
    s = SUMMARY
    assert f"{s['h1_test']['p_jkm']:.3f}" in tldr
    assert f"{s['strategies'][run.BLEND]['rolling_10y']['p5']:.1%}" in tldr
    assert f"{s['edit']['portfolios'][run.EDIT]['max_drawdown']:.1%}" in tldr
    assert f"{s['strategies'][run.BLEND]['telltale']['10']['p_gt1']:.0%}" in tldr


def test_prose_quotes_the_parity_counts():
    def count(block, key):
        cells = [v for n in SUMMARY[block][key].values() for v in n["within_tolerance"].values()]
        return f"{sum(cells)} of {len(cells)}"
    assert count("parity_daily", "main") == "19 of 20" and count("parity_daily", "edit_window") == "17 of 18"
    assert count("parity", "main") == "17 of 20" and count("parity", "edit_window") == "14 of 18"
    assert count("parity", "comment_window") == "20 of 20"
    assert "19 of 20" in REPORT and "17 of 18" in REPORT and "17 of 20" in REPORT


def test_figures_exist_and_are_linked():
    names = ("fig01-equity", "fig02-drawdowns", "fig03-rolling-10y-cagr", "fig04-relative-to-spy", "fig05-telltale",
             "fig06-kmlm-edit", "fig07-kmlm-edit-drawdown")
    for name in names:
        assert (STUDY / "assets" / f"{name}.png").stat().st_size > 10_000
        assert f"assets/{name}.png" in REPORT

