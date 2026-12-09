"""The committed results back the report: bars recomputed from meta.yaml, the ledger, the data checks, the headline numbers, the break-even premium, the rule, the proxy, the parity, the figures."""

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
FIGURES = ("fig01-growth-live", "fig02-legs", "fig03-rolling-corr", "fig04-episodes", "fig05-drawdowns", "fig06-break-even", "fig07-proxy")
VERDICTS = {f"H{i}": True for i in range(1, 10)}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"window": "live", "point": [-0.30, 0.30], "ci_upper_max": 0.50, "frequency": "weekly"}
    assert b["h2"] == {"window": "live", "portfolio": "MIX50_50", "against": "RSST100", "cagr_below": True, "sharpe_diff_ci_contains_zero": True}
    assert b["h3"] == {"window": "live", "leg": "carry", "mean_times_252_below": 0.0}
    assert b["h4"] == {"window": "live", "leg": "trend", "drawdown_min": 0.08, "every_episode_negative": True}
    assert b["h5"] == {"haircut": 0.02, "where": "isolated", "median_rule": True, "lower": "aqr_2016", "upper": "aqr_2000"}
    assert b["h6"] == {"haircut": 0.02, "where": "isolated", "median_rule": True, "gap_min": 0.010}
    assert b["h7"] == {"where": "isolated", "haircuts": [0.0, 0.02], "gap_max": 0.005}
    assert b["h8"]["expected_verdict"] == "keep_rsst" and b["h8"]["c1_p_min"] == 0.95 and b["h8"]["c3_upper_max"] == 0.50
    assert b["h9"] == {"candidates": ["C0", "C1"], "corr_min": 0.70, "frequency": "monthly", "months": "proxy_months"}
    assert b["bootstrap"] == {"block_mean": 21, "block_mean_weekly": 4, "draws": 5000, "ci": 0.90, "kind": "stationary", "seed": 7}
    assert META["synthetic_carry"]["seeds"] == 1000 and META["synthetic_carry"]["main_haircut"] == 0.02 and META["decision_rule"]["tax_rate"] == 0.15


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in rows if r["study"] == META["slug"]) == META["n_trials"] == 35
    assert SUMMARY["n_trials"]["total"] == META["n_trials"] and SUMMARY["n_trials_family"] == META["n_trials_family"] == 46 and len(rows) == 6
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"]
    assert SUMMARY["n_trials"]["configurations"] == list(run.C.CONFIGURATIONS)
    for w, names in (("live", run.GATE_LIVE), ("long", ("RSST100", "F5"))):
        for n in names:
            assert SUMMARY["gates"][w][n]["detail"]["dsr"]["n_trials_family"] == META["n_trials_family"], (w, n)
    assert SUMMARY["gates"]["live"]["pbo_configurations"] == list(run.LIVE_NAMES)


def test_the_data_checks_match_the_registered_first_dates():
    d = SUMMARY["data"]
    assert {k: v for k, v in d["first_date"].items() if k in META["datasets"]["first_dates"]} == {k: str(v) for k, v in META["datasets"]["first_dates"].items()}
    assert d["last_session"] == str(META["datasets"]["last_session"]) == "2026-11-27" and d["filled_sessions"] == {}
    assert d["n_sessions"] == {"live": 628, "long": 6767}
    assert {k: v for k, v in d["aqr"].items()} == {k: {"first": str(v["first"]), "last": str(v["last"])} for k, v in META["datasets"]["factors"].items()}


def test_the_windows_are_the_registered_ones():
    assert SUMMARY["live"]["portfolios"]["window"] == ["2024-05-29", "2026-11-27"] and SUMMARY["long"]["window"] == ["2000-01-03", "2026-11-27"]
    assert SUMMARY["parity"]["post_live_window"] == ["2024-05-29", "2026-11-17"] and SUMMARY["parity"]["post_long_window"] == ["2000-01-03", "2026-10-26"]


def test_live_headline_numbers():
    h = SUMMARY["live"]["portfolios"]["headline"]
    assert {k: (round(v["cagr"], 4), round(v["max_drawdown"], 3), round(v["sharpe"], 2)) for k, v in h.items()} == {
        "RSST100": (0.1270, -0.308, 0.44), "MIX70_30": (0.1197, -0.302, 0.44), "MIX50_50": (0.1139, -0.298, 0.44), "MIX30_70": (0.1074, -0.294, 0.43), "RSSY100": (0.0963, -0.296, 0.38),
        "F5": (0.1927, -0.225, 0.72), "F5_RSSY10": (0.1901, -0.219, 0.74), "F5_RSSY17": (0.1881, -0.215, 0.75), "F5_RSSY25": (0.1859, -0.211, 0.76), "F5_RSSY35": (0.1828, -0.205, 0.77), "SPY": (0.1535, -0.187, 0.69)}
    assert round(h["RSST100"]["end_value"]) == 13472 and round(h["SPY"]["end_value"]) == 14285


def test_the_legs_and_the_claims():
    L = SUMMARY["live"]["legs"]
    assert round(L["corr_weekly"]["corr"], 2) == -0.08 and round(L["corr_weekly"]["ci_high"], 2) == 0.07 and L["n_weeks"] == 130
    assert round(L["carry"]["mean_x252"], 3) == -0.050 and round(L["trend"]["mean_x252"], 3) == -0.006
    assert round(L["beta_ols"]["RSST"], 2) == 1.33 and round(L["beta_ols"]["RSSY"], 2) == 0.81
    assert {k: v["verdict"] for k, v in SUMMARY["live"]["claims"].items()} == {"A1": True, "A2": True, "A3": False, "A4": True, "A5": True, "A6": True, "A7": True, "A8": False}
    eps = SUMMARY["live"]["episodes"]
    assert [k for k, v in eps.items() if v["by_rule"]] == ["E7", "E8", "E9", "E10"] and all(eps[k]["trend_leg"] < 0 for k in ("E7", "E8", "E9", "E10"))
    assert SUMMARY["live"]["claims"]["A3"]["positive"] == 3 and SUMMARY["live"]["claims"]["A3"]["of"] == 6


def test_the_break_even_premium():
    L = SUMMARY["long"]
    h2, h0 = L["by_haircut"]["0.02"], L["by_haircut"]["0.0"]
    assert round(h2["iso"]["median_rule"]["value"], 4) == 0.0143 and round(h0["iso"]["median_rule"]["value"], 4) == 0.0343
    assert round(h2["slice"]["median_rule"]["value"], 4) == 0.0171 and round(h0["slice"]["median_rule"]["value"], 4) == 0.0373
    assert round(h2["closed_form_mu"], 4) == 0.0139 and abs(h2["closed_form_mu"] - h2["iso"]["median_rule"]["value"]) <= 0.005
    assert round(h2["trend_premium"], 4) == 0.0301 and round(L["premia"]["aqr_2000"], 4) == 0.0322 and round(L["premia"]["aqr_2016"], 4) == -0.0068 and round(L["premia"]["aqr_1926"], 4) == 0.0532
    assert L["by_haircut"]["0.02"]["curve_iso"]["mu"] == [round(m, 6) for m in run.C.MU_GRID.tolist()]
    assert round(L["spy"]["cagr"], 4) == 0.0815 and L["synthetic"]["seeds"] == 1000 and round(L["synthetic"]["vol_annual"], 3) == 0.120


def test_the_decision_rule():
    d = SUMMARY["long"]["decision"]
    assert (d["c1"], d["c2"], d["c3"], d["verdict"]) == (True, False, True, "keep_rsst")
    assert d["c1_p"] == 1.0 and round(d["c2_gain"], 4) == -0.0032 and round(d["c3_upper"], 2) == 0.07
    assert d["haircut"] == 0.02 and d["tax_rate"] == 0.15


def test_the_proxy():
    P = SUMMARY["proxy"]
    assert round(P["C0"]["corr"], 2) == 0.14 and round(P["C1"]["corr"], 2) == 0.11 and P["C0"]["n_months"] == 21 == P["C1"]["n_months"]
    assert not P["C0"]["passes_corr_bar"] and not P["C1"]["passes_corr_bar"]


def test_the_gates_cannot_be_passed_on_the_live_window():
    for n in run.GATE_LIVE:
        assert SUMMARY["gates"]["live"][n]["overall_pass"] is False, n
    for n in ("RSST100", "F5"):
        assert SUMMARY["gates"]["long"][n]["overall_pass"] is False, n


def test_the_parity_counts():
    p = SUMMARY["parity"]
    assert (p["n_cells"], p["n_within"]) == (90, 83) and len(p["cells"]) == 90
    assert sorted(c["cell"] for c in p["cells"] if c["label"] == "outside") == sorted(
        ["live growth of $10k SPY (thousands)", "live growth of $10k RSST100 (thousands)", "live growth of $10k MIX50_50 (thousands)", "live growth of $10k RSSY100 (thousands)", "A6 beta carry", "A6 beta trend", "mu* 2010+ h2"])


def test_the_figures_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000, f
