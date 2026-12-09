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
    assert SUMMARY["verdicts"] == {"H1": False, "H2": True, "H3": True, "H4": False}
    bars = META["bars"]
    t = SUMMARY["stack_vs_vt15"]["telltale"]
    assert SUMMARY["verdicts"]["H4"] == all(t[str(h)]["p_gt1"] >= bars["h4"]["min_p"]
                                            and t[str(h)]["excess_ann_p50"] >= bars["h4"]["min_excess"]
                                            for h in bars["h4"]["horizons"])


def test_the_vt_weight_is_the_registered_fit():
    w = SUMMARY["vt_weight"]
    assert w["fitted"] == w["registered"] == META["vt_series"]["us_weight"] == 0.52
    assert w["tracking_error_monthly"] == pytest.approx(META["vt_series"]["us_weight_fit"]["tracking_error_monthly"], abs=5e-5)


def test_stack_reproduces_study_003():
    assert SUMMARY["stack_check"]["diff"] < 1e-9


def test_registered_trials_match_the_family():
    from oq_tools.validation import trials
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials"] == len(run.NAMES)
    for item in SUMMARY["strategies"].values():
        assert item["gates"]["detail"]["dsr"]["n_trials_family"] == META["n_trials"]


def test_headline_of_the_six():
    got = {n: (round(v["headline"]["cagr"], 3), round(v["headline"]["sharpe"], 3), round(v["headline"]["max_drawdown"], 3))
           for n, v in SUMMARY["strategies"].items()}
    assert got == {"SPY": (0.110, 0.433, -0.551), "VT 1x": (0.101, 0.399, -0.583), "VT 1.5x": (0.105, 0.350, -0.759),
                   "VT 2x": (0.112, 0.354, -0.867), "VT 3x": (0.104, 0.359, -0.966),
                   "NTSX+GDE": (0.129, 0.538, -0.449)}


@pytest.mark.parametrize("table", run.TABLES, ids=lambda t: t.__name__)
def test_report_tables_match_results(table):
    assert table(SUMMARY) in REPORT


def test_prose_quotes_the_verdicts():
    tldr = REPORT.split("**TL;DR**", 1)[1].split("\n## ", 1)[0]
    s = SUMMARY["strategies"]
    for n in ("VT 1x", "VT 1.5x", "VT 2x", "VT 3x"):
        assert f"{s[n]['headline']['sharpe']:.3f}" in REPORT
    assert f"{s['NTSX+GDE']['headline']['sharpe'] - s['VT 1.5x']['headline']['sharpe']:.2f}" in tldr
    assert f"{SUMMARY['h3_test']['p_jkm']:.4f}" in tldr
    t = SUMMARY["stack_vs_vt15"]["telltale"]
    assert f"{t['10']['p_gt1']:.0%}" in tldr and f"{t['20']['p_gt1']:.0%}" in tldr
    gap = [s["SPY"]["headline"]["max_drawdown"] - s[n]["headline"]["max_drawdown"] for n in ("VT 1.5x", "VT 2x", "VT 3x")]
    assert all(f"{g * 100:.1f}" in tldr for g in gap)


def test_prose_quotes_the_parity_counts():
    def count(key):
        cells = [v for n in SUMMARY["parity"][key].values() for v in n["within_tolerance"].values()]
        return sum(cells), len(cells)
    assert count("full") == (17, 20) and count("post_2010") == (20, 20)
    assert "17 of 20" in REPORT and "all 20" in REPORT


def test_what_changed_lists_the_post_numbers():
    section = REPORT.split("## What changed vs the original post", 1)[1].split("\n## ", 1)[0]
    for number in ("0.44", "0.39", "0.35", "0.33", "0.32", "-96.7%", "16.6%", "10.4%", "0.78", "0.58", "0.55", "0.54", "0.53"):
        assert number in section


def test_figures_exist_and_are_linked():
    names = ("fig01-equity", "fig02-drawdowns", "fig03-sharpe-by-leverage", "fig04-rolling-10y-cagr",
             "fig05-telltale-vs-spy", "fig06-stack-vs-vt15")
    for name in names:
        assert (STUDY / "assets" / f"{name}.png").stat().st_size > 10_000
        assert f"assets/{name}.png" in REPORT
