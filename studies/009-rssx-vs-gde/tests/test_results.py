"""The committed results back the report: bars recomputed from meta.yaml, the ledger, the spread, the proxy test, the registered rules met, the figures."""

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
FIGURES = ("fig01-growth", "fig02-real-period", "fig03-btc-weight", "fig04-vol-ratio", "fig05-drawdowns", "fig06-calendar", "fig07-btc-neutral", "fig08-lookback",
           "fig09-portfolio", "fig10-bootstrap", "fig11-relative")
VERDICTS = {f"H{i}": True for i in range(1, 9)}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"window": "real", "corr_weekly_min": 0.98, "gap_abs_max": 0.03, "beats": "RSSX80_COST"}
    assert b["h2"] == {"spread_range": [0.005, 0.015], "corr_weekly_min": 0.97}
    assert b["h3"] == {"portfolio": "RSSX", "against": "GDE", "p_min": 0.90, "deeper_drawdown": True}
    assert b["h4"] == {"portfolio": "RSSX_BTCN", "against": "GDE100", "p_range": [0.25, 0.75]}
    assert b["h5"] == {"portfolio": "GDE100", "against": "GDE", "gap_range": [0.0, 0.03], "p_min": 0.90}
    assert b["h6"]["range_max"] == 0.05 and b["h6"]["all_above"] == "GDE" and len(b["h6"]["variants"]) == 9
    assert b["h7"] == {"slow": 504, "fast": 60, "slow_error_lower": True}
    assert b["h8"] == {"tax_rate": 0.15, "p_min": 0.90, "stress_p_below": 0.90}
    assert b["bootstrap"] == {"block_mean": 63, "draws": 5000, "ci": 0.90, "kind": "stationary", "seed": 0}


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in rows if r["study"] == META["slug"]) == META["n_trials"] == 21
    assert SUMMARY["n_trials"]["total"] == META["n_trials"] and SUMMARY["n_trials_family"] == META["n_trials_family"] == 21
    assert trials.family_n(META["family"]) == META["n_trials_family"] and len(rows) == 1
    assert SUMMARY["n_trials"]["configurations"] == list(run.C.CONFIGURATIONS)
    for n, item in SUMMARY["gates"].items():
        assert item["detail"]["dsr"]["n_trials_family"] == META["n_trials_family"], n
        assert item["detail"]["pbo"]["n_configs"] == 21, n
    assert sorted(SUMMARY["gates"]) == sorted(run.GATED)


def test_the_windows_are_the_registered_ones():
    w = META["windows"]
    assert [str(d) for d in w["main"]] == SUMMARY["funds"]["main"]["window"] == ["2016-11-04", "2026-11-27"]
    assert SUMMARY["funds"]["post"]["window"] == ["2016-11-04", "2026-10-26"]
    assert SUMMARY["funds"]["long"]["window"] == ["2015-09-17", "2026-11-27"] and str(META["datasets"]["first_252_btc_returns"]) == "2015-09-17"
    assert SUMMARY["real_period"]["window"] == ["2025-05-30", "2026-11-27"] and SUMMARY["real_period"]["n_sessions"] == META["proxy_test"]["real_period"]["n_sessions"] == 377
    assert SUMMARY["data"]["btc_first_price"] == "2014-09-17"


def test_the_calibrated_spread_is_on_the_grid_and_zeroes_the_gap():
    s = SUMMARY["spread"]
    assert s["spread"] == pytest.approx(0.0070) and abs(s["gap"]) < 5e-4 and s["gap_at_zero"] > 0.005
    gaps = [g["gap"] for g in s["grid"]]
    assert len(gaps) == 41 and all(a > b for a, b in zip(gaps, gaps[1:]))          # a higher spread lowers the CAGR at every step


def test_headline_of_the_funds_and_the_bootstrap():
    h = SUMMARY["funds"]["main"]["headline"]
    assert {n: (round(h[n]["cagr"], 4), round(h[n]["max_drawdown"], 3)) for n in ("RSSX", "GDE", "GDE100", "RSSX_BTCN", "SPY")} == {
        "RSSX": (0.3196, -0.444), "GDE": (0.2108, -0.344), "GDE100": (0.2285, -0.379), "RSSX_BTCN": (0.2291, -0.473), "SPY": (0.1514, -0.337)}
    b = SUMMARY["funds"]["main"]["bootstrap"]
    assert {k: round(v["p_better"], 3) for k, v in b.items()} == {"RSSX>GDE": 0.957, "GDE100>GDE": 0.975, "RSSX>GDE100": 0.919, "RSSX>RSSX80_COST": 0.152, "RSSX>SPY": 0.98, "RSSX_BTCN>GDE100": 0.495}
    assert all(v["draws"] == 5000 for v in b.values()) and b["RSSX>GDE"]["ci_low"] < 0.01


def test_the_proxy_against_the_real_fund_is_recorded():
    p = SUMMARY["proxy_check"]
    assert {k: (round(v["corr"], 3), round(v["gap"], 4)) for k, v in p.items()} == {"RSSX_60W": (0.994, -0.011), "RSSX_504W": (0.997, 0.0194), "RSSX80_COST": (0.987, 0.0395),
                                                                                     "RSSX80": (0.987, 0.0545), "GDE": (0.983, -0.0001), "GDE100": (0.983, 0.0139)}
    assert p["RSSX_60W"]["start"] == "2025-05-30" and p["GDE"]["start"] == "2022-03-17" and p["RSSX_60W"]["n_weeks"] == 78


def test_the_holdings_and_the_regression_are_recorded():
    h = SUMMARY["holdings"]
    assert [r["date"] for r in h["rows"]] == [str(d) for d in META["holdings"]["dates"]] and [round(r["real"], 3) for r in h["rows"]] == META["holdings"]["real_btc_share_of_leg"]
    assert {k: round(v, 4) for k, v in h["mean_abs_error"].items()} == {"20": 0.1002, "60": 0.0675, "120": 0.0674, "252": 0.0404, "504": 0.0157}
    assert round(h["implied"]["btc_share"], 3) == 0.306 and h["implied"]["r2"] > 0.99 and h["implied"]["n_weeks"] == 78


def test_headline_of_the_portfolios_after_tax():
    st = SUMMARY["portfolio"]["main"]["strategies"]
    assert {n: (round(v["cagr_liquidation"], 3), round(v["net_curve"]["max_drawdown"], 3)) for n, v in st.items() if n != "SPY"} == {
        "CUR_GDE": (0.172, -0.390), "CUR_GDE100": (0.177, -0.400), "CUR_RSSX": (0.206, -0.419), "CUR_BTCN": (0.178, -0.420), "SPLIT_25_10": (0.182, -0.398), "SPLIT_20_15": (0.187, -0.402)}
    b = SUMMARY["portfolio"]["main"]["bootstrap"]
    assert round(b["CUR_RSSX>CUR_GDE"]["p_better"], 3) == 0.949 and round(b["CUR_BTCN>CUR_GDE"]["p_better"], 3) == 0.588
    for n, v in st.items():
        if n != "SPY":
            assert v["cagr_liquidation"] < v["net_curve"]["cagr"] < v["cagr_before_tax"], n          # the liquidation value pays the tax still owed


def test_the_gates_are_the_five_required_ones_and_the_overall_is_recomputed():
    for n, item in SUMMARY["gates"].items():
        assert item["overall_pass"] == all(item["passes"][g] for g in run.REQUIRED), n
    assert [n for n, v in SUMMARY["gates"].items() if v["overall_pass"]] == []


def test_the_parity_with_the_post_is_recorded():
    p = SUMMARY["parity"]
    assert p["window"] == ["2016-11-04", "2026-10-26"] and (p["n_within"], p["n"]) == (47, 65)
    assert {c["cell"] for c in p["cells"] if not c["within"]} >= {"RSSX gap to the real fund (a year)", "CUR_GDE max drawdown"}


def test_the_robustness_blocks_exist_and_the_long_window_has_no_504_variant():
    r = SUMMARY["robustness"]
    assert set(r["funds"]) == {"spread_minus_0.5", "spread_plus_0.5", "rssx_fee_2x", "gde_of_study_007"} and set(r["portfolio"]) >= {"base", "no_cost", "cost_2x", "cost_3x", "d_plus_0", "spread_minus_0.5"}
    assert set(SUMMARY["funds"]["long"]["headline"]) == set(run.LONG_COLUMNS) | {"SPY", "GOLD", "BTC"}
    assert r["amended"]["window"] == ["2016-11-04", "2026-11-27"]


def test_the_figures_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000, f
    assert sorted(p.stem for p in (STUDY / "assets").glob("*.png")) == sorted(FIGURES)
