"""The committed results back the report: bars recomputed from meta.yaml, the registered rules met, the ledger, the parity, the figures."""

import csv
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
FIGURES = ("fig01-growth-after-tax", "fig02-drawdowns", "fig03-slice-timeline", "fig04-exposure", "fig05-decisions", "fig06-ten-year", "fig07-calendar-years", "fig08-long-simulation")
VERDICTS = {"H1": True, "H2": True, "H3": False, "H4": True, "H5a": True, "H5b": False, "H6": False, "H7": True, "H8": False, "H9": True, "H10": True, "H11": True, "H12": False,
            "H13": True, "H14": True}
DECISIONS = {"1": "holds", "2": "holds", "3": "tie", "5a": "holds", "5b": "holds", "6": "holds", "9": "holds", "11a": "tie", "11b": "tie", "12": "holds"}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS


def test_the_bars_are_the_registered_ones():
    b, bar = META["bars"], META["one_bar"]
    assert bar["holds"] == {"p_min": 0.8, "drawdown_deeper_max": 0.02} and bar["undoes"] == {"p_max": 0.2, "drawdown_not_shallower_by": 0.02}
    assert bar["brake"] == {"drawdown_shallower_min": 0.02, "switches_ratio_max": 0.5, "p_min": 0.2}
    assert b["h7"] == {"cagr_gain_min": 0.001, "cagr_gain_max": 0.006} and b["h8"] == {"cells": 13, "undoes_max": 0} and b["h13"]["wealth_min"] == 1.5
    assert b["h14"]["post_n"] == 59 and b["h10"]["rc_p_min"] == 0.05 and b["h4"]["pbo_min"] == 0.5
    assert META["n_trials"] == 25 and META["n_trials_family"] == 116 and META["sleeve_rule"]["name"] == "SMA200 +-2% -> UPRO / IEF"


def test_the_registered_verdicts_that_failed_are_reported_as_failed():
    h = SUMMARY["hypotheses"]
    for k in ("H3", "H5b", "H6", "H12"):
        assert h[k]["pass"] is False and h[k]["verdict"] != h[k]["registered"], k
    assert h["H8"]["pass"] is False and h["H8"]["counts"]["undoes"] == 2                   # the registered bar wants no cell that undoes FINAL; yearly rebalancing and the vol filter do
    assert {k: v["verdict"] for k, v in SUMMARY["decisions"].items() if isinstance(v, dict)} == DECISIONS


def test_every_decision_is_the_one_bar_applied_to_its_own_numbers():
    for k, d in SUMMARY["decisions"].items():
        if not isinstance(d, dict):
            continue
        assert d["verdict"] == run.C.verdict(d["p"], d["mdd_c"], d["mdd_a"], d["kind"], d["switch_ratio"]), k
        assert d["cagr_gap"] == pytest.approx(d["cagr_c"] - d["cagr_a"]) and d["mdd_gap"] == pytest.approx(d["mdd_c"] - d["mdd_a"])
    for n, c in SUMMARY["hunt"].items():
        if n != "_counts":
            assert c["verdict"] == run.C.verdict(c["p"], c["mdd_c"], c["mdd_a"], "growth"), n
    assert SUMMARY["decisions"]["identity_rsst45_final"] < 1e-9                                # JPFP = RSST: FINAL is the 45 RSST portfolio


def test_headline_of_the_final_portfolio_after_tax():
    f = SUMMARY["portfolio"]["FINAL"]
    assert (round(f["headline_net"]["cagr"], 3), round(f["headline_net"]["max_drawdown"], 3)) == (0.136, -0.405)
    assert f["headline_net"]["cagr"] < f["cagr_pre"] and SUMMARY["window"] == ["1999-12-31", "2026-11-27"]
    assert SUMMARY["hypotheses"]["H13"]["wealth"] == pytest.approx(f["lens"]["wealth"], abs=1e-12)


def test_the_parity_window_reproduces_the_posts_table():
    t = SUMMARY["parity_table"]["FINAL"]
    assert (round(t["cagr_pre"], 3), round(t["headline_net"]["cagr"], 3), round(t["headline_net"]["max_drawdown"], 3)) == (0.154, 0.142, -0.405)
    assert SUMMARY["parity"]["window"] == ["1999-12-31", "2026-09-30"] and SUMMARY["slice"]["switches"] == 40 and SUMMARY["slice"]["off_periods"] == 20


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in rows if r["study"] == META["slug"]) == META["n_trials"] == 25
    assert sum(int(r["n_configs"]) for r in rows) == META["n_trials_family"] == 116
    t = SUMMARY["trials"]
    assert t["counted"] == t["registered"] == META["n_trials"] and t["ledger_family"] == t["family"] == 116
    assert SUMMARY["gates"]["detail"]["dsr"]["n_trials_family"] == trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"])


def test_the_parity_with_the_post_is_recorded_and_the_misses_are_listed():
    p = SUMMARY["parity"]
    assert (p["n"], p["within"], p["outside"]) == (103, 96, 7) and len(p["cells"]) == 103
    for c in p["cells"]:
        assert c["within"] == (abs(c["rebuilt"] - c["post"]) <= c["tolerance"] + 1e-9), c


def test_the_cited_numbers_come_from_the_summaries_of_the_cited_studies():
    for d, spec in META["cited"].items():
        for name, key in spec["keys"].items():
            got = SUMMARY["cited"][d][name]
            assert got["source"] == f"studies/{spec['study']}/results/summary.json#{key}" and got["value"] == run.C.cited(spec["study"], key)["value"]


def test_the_edge_over_spy_is_not_established_with_the_series_counted():
    s = SUMMARY["series"]
    assert s["n_series"] == sum(s["families"].values()) and SUMMARY["hypotheses"]["H14"]["pass"] and s["dsr_p_series"] > 0.05
    assert s["parity_window"]["ir_monthly"] == pytest.approx(0.62, abs=0.01)                    # the post's 0.63 reproduces as the monthly information ratio


def test_the_files_of_the_run_exist():
    for name in ("summary.json", "tables.md", "parity.csv", "decisions.csv"):
        assert (STUDY / "results" / name).stat().st_size > 0, name
    assert len(list(csv.DictReader((STUDY / "results/decisions.csv").open(encoding="utf-8")))) == 10


def test_the_figures_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000, f
    assert sorted(p.stem for p in (STUDY / "assets").glob("*.png")) == sorted(FIGURES)


def _blocks():
    text, out, name = (STUDY / "results/tables.md").read_text(), {}, None
    for line in text.split("\n"):
        if line.startswith("<!-- "):
            name = line[5:-4]
            out[name] = []
        elif name:
            out[name].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def test_every_table_of_the_report_is_the_one_of_the_run():
    report = (STUDY / "REPORT.md").read_text()
    blocks = _blocks()
    assert len(blocks) == len(run.TABLES) and all(t.__name__ in blocks for t in run.TABLES)
    assert [k for k, v in blocks.items() if v not in report] == []


def test_the_numbers_quoted_in_the_report_are_the_summary_ones():
    report = (STUDY / "REPORT.md").read_text()
    f, d, s, g = SUMMARY["portfolio"], SUMMARY["decisions"], SUMMARY["series"], SUMMARY["gates"]["detail"]
    fin = f["FINAL"]
    quoted = [f"{fin['headline_net']['cagr']:.2%}", f"{fin['cagr_pre']:.2%}", f"{fin['headline_net']['max_drawdown']:.1%}", f"{f['SPY']['headline_net']['cagr']:.2%}",
              f"{f['SPY']['headline_net']['max_drawdown']:.1%}", f"{fin['lens']['wealth']:.2f}", f"{fin['growth_10k']:,.0f}", f"{SUMMARY['parity_table']['FINAL']['headline_net']['cagr']:.2%}",
              f"{SUMMARY['parity']['within']} of the {SUMMARY['parity']['n']}", f"{d['3']['cagr_gap'] * 100:.2f} points", f"{d['3']['p']:.3f}", f"{d['3']['mdd_c']:.1%}", f"{d['3']['mdd_a']:.1%}",
              f"{d['5a']['cagr_a']:.2%}", f"{d['5a']['mdd_a']:.1%}", f"{d['12']['cagr_c']:.2%}", f"{s['ir']:.2f}", f"{s['ir_monthly']:.2f}", f"{s['parity_window']['ir_monthly']:.2f}",
              f"{s['t']:.1f}", f"{s['n_series']:,}", f"{s['dsr_p_series']:.2f}", f"{s['dsr_p_post_n']:.2f}", f"{g['dsr']['p_value_family']:.3f}", f"{g['pbo']['pbo']:.3f}",
              f"{g['forward_stress']['return']:.1%}", f"{g['bootstrap']['ci_low']:.2f}", f"{SUMMARY['hypotheses']['H10']['spa_p_min']:.3f}", f"{g['dsr']['p_value_program']:.3f}",
              f"{g['dsr']['n_trials_program']:,}",
              f"{SUMMARY['recheck']['vt']['edge_vs_vt_parity']:.1%}", f"{SUMMARY['recheck']['scenarios_parity']['gold_real']['cagr']:.2%}", f"{SUMMARY['recheck']['levered_spy']['levered_parity']['cagr']:.2%}",
              f"{SUMMARY['robustness_parity']['cost_3x']['net']['cagr']:.2%}", f"{SUMMARY['recheck']['windows_parity']['without_2008']['edge'] * 100:.1f}"]
    assert [q for q in quoted if q not in report] == []


def test_the_report_counts_the_failed_bars_as_failed():
    report = (STUDY / "REPORT.md").read_text()
    failed = sorted(k for k, v in SUMMARY["verdicts"].items() if not v)
    assert failed == ["H12", "H3", "H5b", "H6", "H8"]
    assert f"Five of the fifteen registered bars fail" in report and f"Ten of the fifteen pass" in report
    assert "The author's later portfolios (the F5 of 2026-11-06 among them)" in report and "status: published" in report
