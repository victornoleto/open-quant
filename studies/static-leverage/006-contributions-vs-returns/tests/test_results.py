"""The committed results back the report: bars recomputed from meta.yaml, the ledger, the integrity and parity counts, the headline numbers, the gates, the figures."""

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
FIGURES = ("fig01-calculator", "fig02-breakeven", "fig03-ratio-20y", "fig04-share-ahead", "fig05-multiplier", "fig06-head-start", "fig07-relative", "fig08-legacy")
VERDICTS = {"H1": True, "H2": True, "H3": False, "H4": False, "H5": True}


def test_verdicts_match_summary_and_meta():
    h = SUMMARY["hypotheses"]
    assert run.hypotheses(SUMMARY) == h
    assert {k: v["pass"] for k, v in h.items()} == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"]["cells"] == 120 and b["h1"]["tolerance_usd"] == 0.01 and b["h1"]["closed_form_tolerance_usd"] == 0.10
    assert b["h1"]["claims"] == {"at_8_45_a_never_ahead_years": [1, 20], "at_12_a_first_ahead_year": 19, "zero_plus_1000_first_ahead_year": 12}
    assert b["h2"] == {"years": 20, "base_rate": 0.0645, "ratio_min": 1.75, "report_years": [10, 20, 30, 40]}
    assert b["h3"]["share_b_ahead_min"] == 0.75 and b["h3"]["horizon_years"] == 20 and b["h3"]["vehicles"] == ["SPY2X", "SPY3X", "SCV", "QQQ", "NTSX_GDE"]
    assert b["h4"]["horizons"] == [10, 20, 30, 40] and b["h4"]["strictly_increasing"] is True
    assert b["h5"] == {"window": "LONG", "vehicle": "SPY", "horizon_years": 20, "share_c_ahead_min": 0.75}


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    mine = [r for r in rows if r["family"] == META["family"]]
    assert [int(r["n_configs"]) for r in mine] == [6, 4]
    assert sum(int(r["n_configs"]) for r in mine) == META["n_trials_family"] == SUMMARY["n_trials_family"] == 10
    assert SUMMARY["n_trials"] == META["n_trials"] == 6 and META["validation"]["dsr"]["ledger_rows"] == len(rows[: META["validation"]["dsr"]["ledger_rows"]]) == 61


def test_the_data_check_and_the_windows():
    assert SUMMARY["windows"] == {"LONG": ["1928-01-03", "2026-11-27"], "MODERN": ["1986-01-02", "2026-11-27"]}
    assert SUMMARY["carried_sessions"] == {"SPY": 0, "SPY2X": 1, "SPY3X": 1, "SCV": 1, "QQQ": 1, "NTSX_GDE": 0}      # the splice sessions carried forward
    for name, first in SUMMARY["first_dates"].items():
        assert first == str(META["datasets"]["first_dates"].get({"SPY": "SPYSIM", "SPY2X": "SSOSIM", "SPY3X": "UPROSIM", "SCV": "VBRSIM", "QQQ": "QQQSIM", "NTSX_GDE": "GDESIM"}[name]))


def test_linearity_holds_on_real_data():
    assert SUMMARY["integrity"]["max_relative_error"] <= META["bars"]["integrity"]["linearity_rel_error_max"]
    assert SUMMARY["integrity"]["windows"] == 947


def test_calculator_reproduces_the_post():
    c = SUMMARY["post_parity"]["calculator"]
    assert (c["cells"], c["sheet_pass"], c["closed_pass"]) == (120, 120, 120)
    assert c["max_abs_diff_sheet"] == 0 and c["max_abs_diff_closed_form"] == pytest.approx(0.08, abs=0.005)
    assert c["claims"] == {"at_8_45_a_first_ahead_year": None, "at_8_45_a_never_ahead": True, "at_12_a_first_ahead_year": 19, "zero_plus_1000_first_ahead_year": 12}


def test_breakeven_rates():
    b = SUMMARY["breakeven"]
    assert b["20"]["r_star"] == pytest.approx(0.116788, abs=1e-5) and b["20"]["ratio"] == pytest.approx(1.8107, abs=1e-4)
    assert [round(b[y]["r_star"], 4) for y in ("10", "20", "30", "40")] == [0.1701, 0.1168, 0.0980, 0.0886]


def test_market_parity_counts():
    m = SUMMARY["post_parity"]["market"]
    assert (m["pass"], m["n"]) == (12, 13)
    fail = [c for c in m["cells"] if not c["pass"]]
    assert [(c["post"], c["series"], c["metric"]) for c in fail] == [("post_05", "QQQ", "cagr")] and fail[0]["diff"] == pytest.approx(-0.0032, abs=1e-4)


def test_h3_share_of_20_year_windows_in_which_b_leads():
    s = SUMMARY["savings"]
    got = {x: s["LONG" if x in ("SPY2X", "SPY3X", "SCV") else "MODERN"]["20"][x]["base"]["share_b_ahead"] for x in ("SPY2X", "SPY3X", "SCV", "QQQ", "NTSX_GDE")}
    assert got == pytest.approx({"SPY2X": 0.6748, "SPY3X": 0.5607, "SCV": 0.8131, "QQQ": 1.0, "NTSX_GDE": 1.0}, abs=1e-4)
    assert [round(s["MODERN"]["20"][x]["base"]["share_b_ahead"], 4) for x in ("SPY2X", "SPY3X", "SCV")] == [0.8367, 0.6574, 0.9283]


def test_h4_median_multipliers_by_horizon():
    s = SUMMARY["savings"]["LONG"]
    assert [round(s[h]["SPY2X"]["base"]["m_median"], 3) for h in ("10", "20", "30", "40")] == [1.183, 1.348, 1.415, 1.607]
    assert [round(s[h]["SPY3X"]["base"]["m_median"], 3) for h in ("10", "20", "30", "40")] == [1.293, 1.465, 1.354, 1.322]


def test_h5_head_start():
    h = SUMMARY["head_start"]["LONG"]
    assert [round(h[y]["share_c_ahead"], 4) for y in ("10", "20", "30", "40")] == [0.3543, 0.8131, 0.9274, 0.9675]


def test_costs_and_d_plus_1_leave_the_h3_reading():
    for x in ("SPY2X", "SPY3X"):
        v = SUMMARY["savings"]["LONG"]["20"][x]
        assert v["cost_3x"]["share_b_ahead"] >= v["cost_2x"]["share_b_ahead"] >= v["base"]["share_b_ahead"]
        assert abs(v["d_plus_1"]["share_b_ahead"] - v["base"]["share_b_ahead"]) < 0.02
    assert SUMMARY["savings"]["MODERN"]["20"]["SPY2X"]["cost_3x"]["share_b_ahead"] == pytest.approx(0.996, abs=1e-3)


def test_the_gates_and_the_family_n():
    g = SUMMARY["gates"]
    for n in META["vehicles"]:
        assert g[n]["overall_pass"] is True
        assert g[n]["detail"]["dsr"]["n_trials_family"] == 10
        assert g[n]["detail"]["pbo"]["n_configs"] == 6 and g[n]["detail"]["pbo"]["pbo"] == pytest.approx(0.2222, abs=1e-4)


def test_legacy_rebuild_against_the_json():
    spy, v1 = SUMMARY["legacy"]["BENCH_SPYSIM_buyhold"], SUMMARY["legacy"]["V1_NTSX_GDE_67_33"]
    assert spy["fixed_fx"]["deposits"] == 484 and spy["fixed_fx"]["total_invested_brl"] == 3_672_500
    assert spy["final_rel_diff"] == pytest.approx(0.0029, abs=1e-4) and v1["final_rel_diff"] == pytest.approx(-0.4251, abs=1e-4)
    assert spy["pass"] is False and v1["pass"] is False          # SPY's final matches, the IRR of the JSON does not; V1's final is 43% lower


def test_figures_exist():
    for name in FIGURES:
        assert (STUDY / "assets" / f"{name}.png").stat().st_size > 10_000


# ---- added at the third reading (2026-12-14), no bars ----------------------------------------------------

IRR_LINES = ("BENCH_SPYSIM_buyhold", "V1_NTSX_GDE_67_33", "V0_PURE_no_margin_cost", "V0_PURE_with_4pct_margin_drag", "V2_LETF_2x_SSO_UBT_UGL_BIL", "V3_LETF_3x_UPRO_TMF_GLD_BIL")


def test_legacy_irr_approx_is_not_the_exact_irr_of_the_json():
    chk = SUMMARY["legacy"]["irr_check"]
    assert set(chk) == set(IRR_LINES)
    for n, v in chk.items():
        assert 0.80 <= v["ratio"] <= 0.84, n
        assert v["ratio"] == pytest.approx(v["irr_approx"] / v["implied_irr"], rel=1e-9)
    assert abs(chk["BENCH_SPYSIM_buyhold"]["implied_irr"] - SUMMARY["legacy"]["BENCH_SPYSIM_buyhold"]["fixed_fx"]["irr"]) < 0.003


def test_legacy_twr_cagr_locates_the_v1_gap():
    for n in ("BENCH_SPYSIM_buyhold", "V1_NTSX_GDE_67_33"):
        assert SUMMARY["legacy"][n]["twr_cagr"] > 0 and SUMMARY["legacy"][n]["legacy_twr_cagr"] > 0
    assert META["legacy"]["json"]["BENCH_SPYSIM_buyhold"]["final_usd"] > 0
    spy, v1 = SUMMARY["legacy"]["BENCH_SPYSIM_buyhold"], SUMMARY["legacy"]["V1_NTSX_GDE_67_33"]
    assert abs(spy["twr_cagr"] - spy["legacy_twr_cagr"]) < 0.003                      # SPY's curve is the legacy's
    assert v1["legacy_twr_cagr"] - v1["twr_cagr"] > 0.01                               # V1's curve is not


def test_v1_gap_closes_with_the_legacys_synthetic_construction():
    """ITER035 `synth_construction`: NTSX = 0.9 SPYSIM + 0.6 IEFSIM - 0.20%/yr, GDE = 0.9 SPYSIM + 0.9 GLDSIM - 0.20%/yr, no financing cost on the borrowed leg."""
    p = SUMMARY["legacy"]["V1_free_financing_probe"]
    assert abs(p["final_rel_diff"]) < 0.01 < META["legacy"]["tolerance"]["final_usd_rel"]
    assert abs(p["twr_cagr"] - SUMMARY["legacy"]["V1_NTSX_GDE_67_33"]["legacy_twr_cagr"]) < 0.001


def test_h4_under_the_formula_written_in_meta():
    h4, s = SUMMARY["hypotheses"]["H4"], SUMMARY["savings"]["LONG"]
    assert h4["pass_formula_reading"] is False and h4["pass"] is False
    for x in ("SPY2X", "SPY3X"):
        got = h4["median_m_formula_reading"][x]
        assert len(got) == 4
        for g, h in zip(got, ("10", "20", "30", "40")):
            assert g == pytest.approx(1 / s[h][x]["base"]["m_median"], rel=1e-6)
