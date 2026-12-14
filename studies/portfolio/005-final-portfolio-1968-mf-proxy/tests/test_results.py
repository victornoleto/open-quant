"""The committed results back the report: the registered bars, the verdicts recomputed from the written results, the n of the trial family, the key numbers, the parity
count and the figures. Offline: it reads results/ and meta.yaml, never the market database."""

import csv
import json
import sys
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

from oq_tools.validation import trials  # noqa: E402

META = C.META
S = json.loads((STUDY / "results/summary.json").read_text())
R = S["rebuilt"]
STATUS = {"H0": "pass", "H1": "pass", "H2": "pass", "H3": "pass", "H4": "pass", "H5": "pass", "H6": "pass", "H7": "pass", "H8": "pass", "H9": "fail"}
FIGURES = ("fig01-growth-1968", "fig02-drawdowns", "fig03-crisis-falls", "fig04-rolling-10y", "fig05-calendar-1968-87", "fig06-proxy-validation")
ABS = 0.002


def test_verdicts_are_recomputed_from_the_written_results_and_match_the_summary():
    got = C.verdicts(S, META["bars"])
    assert {h: v["status"] for h, v in got.items()} == {h: v["status"] for h, v in S["hypotheses"].items()} == STATUS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h0"] == {"selected": "GFP_XEQ", "corr_min": 0.50}
    assert b["h1"] == {"calibration": "C3", "period": "A", "sharpe_above_spy": True, "mdd_shallower_than_spy": True}
    assert b["h2"] == {"calibration": "C2", "period": "A", "reference": "SPY", "p_better_min": 0.80}
    assert b["h3"] == {"crisis": "1973-74", "calibrations": ["C1", "C2", "C3"], "fall_smaller_than_spy": True}
    assert b["h4"] == {"calibration": "C2", "period": "A", "cagr_above": "NO_MF"}
    assert b["h5"] == {"calibration": "C2", "crisis": "1980-82", "fall_deeper_than_spy_pp_min": 10.0, "window_return_below_spy": True}
    assert b["h6"] == {"calibration": "C2", "crisis": "1987", "fall_deeper_than_spy": True, "slice_on_share_min": 0.40}
    assert b["h7"] == {"calibration": "C3", "period": "A", "cagr_not_above": "NO_MF"}
    assert b["h8"] == {"calibration": "C2", "period": "T", "cagr_above_spy": True, "mdd_shallower_than_spy": True}
    assert b["h9"] == {"series": "PORT_C2", "required_gates_max_passed": 4}
    assert C.WEAK == 0.50 and META["bootstrap"] == {"block_mean": 12, "resamples": 5000, "seed": 0, "series": META["bootstrap"]["series"], "references": ["SPY", "6040", "NO_MF"]}


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 10 and META["family"] == "stack-final-portfolio-1968" and META["seed"] == 0
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert rows == 87 and trials.family_n(META["family"], rows=rows) == 10
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["family"] == META["family"] and r["study"] == META["slug"]]
    assert len(mine) == 1 and int(mine[0]["n_configs"]) == 10
    assert S["power"]["p_pass"] == META["power"]["p_pass_required_gates"] == 0.0
    assert S["gates"]["PORT_C2"]["detail"]["dsr"]["n_trials_family"] == 10 and len(S["gates"]["PORT_C2"]["pbo_columns"]) == 10


def test_the_window_the_effective_end_and_the_series_dates():
    p = S["params"]
    assert (p["first_session"], p["effective_end"], p["parity_end"], p["sessions"]) == ("1968-04-02", "2026-11-27", "2026-09-30", 14763)
    assert p["years"] == pytest.approx(58.65, abs=0.01) and p["cost_per_side"] == pytest.approx(0.0005) and p["tax"] == 0.15 and p["selected_proxy"] == "GFP_XEQ"
    assert p["series_dates"]["KMLMSIM"][:2] == ["1987-12-31", "2026-11-30"] and p["series_dates"]["WB_GOLD"][2] == 803 and p["series_dates"]["GFP_TREND_MA"][1] == "2016-12-31"
    assert p["wb_series"] == 14 and S["proxy"]["mlm_markets"] == 23


def test_the_proxy_validation_and_the_choice():
    px = S["proxy"]
    v = px["validation"]
    assert px["selected"] == "GFP_XEQ" and px["weak"] is False
    assert v["GFP_XEQ"]["corr_O"] == pytest.approx(0.557, abs=0.001) and v["GFP_MA"]["corr_O"] == pytest.approx(0.528, abs=0.001) and v["MLM_REP"]["corr_O"] == pytest.approx(0.431, abs=0.001)
    assert max(v, key=lambda k: v[k]["corr_O"]) == "GFP_XEQ" and all(x["months_O"] == 348 for x in v.values())
    c = px["calibrated"]["GFP_XEQ"]
    assert c["C1"]["P"]["mean_yr"] == pytest.approx(0.2354, abs=0.001) and c["C2"]["P"]["mean_yr"] == pytest.approx(px["kmlm_O"]["mean_yr"]) and c["C3"]["P"]["mean_yr"] == pytest.approx(0.0, abs=1e-9)
    assert c["C1"]["O"]["vol_yr"] == pytest.approx(px["kmlm_O"]["vol_yr"]) and c["C1"]["P"]["vol_yr"] == c["C2"]["P"]["vol_yr"] == c["C3"]["P"]["vol_yr"]


@pytest.mark.parametrize("period, case, metric, value", [
    ("A", "PORT_C2", "cagr", 0.1514), ("A", "PORT_C2", "mdd", -0.4035), ("A", "PORT_C2", "sharpe", 0.392), ("A", "PORT_C3", "cagr", 0.1152), ("A", "PORT_C1", "cagr", 0.2337),
    ("A", "NO_MF", "cagr", 0.1232), ("A", "SPY", "cagr", 0.0950), ("A", "SPY", "mdd", -0.4486), ("A", "6040", "mdd", -0.2933),
    ("T", "PORT_C2", "cagr", 0.1582), ("T", "PORT_C2", "mdd", -0.4035), ("T", "SPY", "cagr", 0.1072), ("T", "SPY", "mdd", -0.5514), ("T", "NO_MF", "cagr", 0.1272),
    ("B", "PORT_C2", "cagr", 0.1625), ("B", "PORT_C2", "mdd", -0.3984), ("B", "SPY", "cagr", 0.1125)])
def test_key_numbers_of_the_three_periods(period, case, metric, value):
    assert R["stats"][period][case][metric] == pytest.approx(value, abs=ABS)


def test_in_the_period_after_the_proxy_the_three_calibrations_are_the_same_portfolio_and_the_check_holds():
    b = R["stats"]["B"]
    assert b["PORT_C1"] == b["PORT_C2"] == b["PORT_C3"] or all(abs(b["PORT_C1"][k] - b["PORT_C2"][k]) < 1e-9 for k in ("cagr", "mdd", "sharpe"))
    assert max(S["b_check"].values()) < 1e-10


def test_the_four_crises_and_the_two_weaknesses():
    c = R["crises"]
    assert c["PORT_C2"]["1973-74"]["fall"] == pytest.approx(-0.315, abs=ABS) and c["SPY"]["1973-74"]["fall"] == pytest.approx(-0.449, abs=ABS)
    assert c["PORT_C2"]["1980-82"]["fall"] == pytest.approx(-0.385, abs=ABS) and c["SPY"]["1980-82"]["fall"] == pytest.approx(-0.197, abs=ABS)
    assert c["PORT_C2"]["1980-82"]["window"] == pytest.approx(-0.088, abs=ABS) and c["SPY"]["1980-82"]["window"] == pytest.approx(0.037, abs=ABS)
    assert c["PORT_C2"]["1987"]["fall"] == pytest.approx(-0.404, abs=ABS) and c["SPY"]["1987"]["fall"] == pytest.approx(-0.329, abs=ABS)
    assert c["GDESIM"]["1980-82"]["window"] == pytest.approx(-0.435, abs=ABS) and c["GLDSIM"]["1973-74"]["window"] == pytest.approx(1.874, abs=0.005)
    assert R["slice_on_share"]["1980-82"] == pytest.approx(0.482, abs=0.003) and R["slice_on_share"]["1987"] == pytest.approx(0.509, abs=0.003)


def test_the_attribution_names_gold_and_the_slice_in_1980_82_and_1987():
    a = R["attribution"]["1980-82"]
    assert a["GDESIM"]["contribution"] == pytest.approx(-0.152, abs=0.003) and a["STACK"]["contribution"] > 0.15 and a["slice"]["contribution"] < 0
    assert a["sum"] > a["portfolio_window"]                                                 # the legs held at their weights lose less than the rebalanced and switched portfolio
    b = R["attribution"]["1987"]
    assert min(v["contribution"] for k, v in b.items() if k in ("STACK", "GDESIM", "slice")) == pytest.approx(b["STACK"]["contribution"], abs=1e-12)
    assert S["crash_day_1987_10_19"]["stack_C2"] == pytest.approx(S["crash_day_1987_10_19"]["SPYSIM"], abs=0.002) and abs(S["crash_day_1987_10_19"]["proxy_part_of_stack"]) < 0.001


def test_the_bootstrap_and_the_value_of_managed_futures():
    b = R["bootstrap_A"]
    assert b["months"] == 237 and b["C2"]["SPY"]["p_better"] == pytest.approx(0.894, abs=0.01) and b["C2"]["SPY"]["diff_pp_yr"] == pytest.approx(5.15, abs=0.1)
    assert b["C3"]["NO_MF"]["diff_pp_yr"] < 0 < b["C2"]["NO_MF"]["diff_pp_yr"] and b["C1"]["SPY"]["p_better"] > 0.99


def test_robustness_blocks():
    st = S["stress"]
    assert set(st) == {"cost_x2", "cost_x3", "d1", "base"} and st["cost_x3"]["T"]["cagr"] < st["cost_x2"]["T"]["cagr"] < st["base"]["T"]["cagr"]
    assert st["d1"]["A"]["cagr"] == pytest.approx(0.1506, abs=ABS)
    pre = S["pretax"]
    assert pre["PORT_C2"]["A"]["cagr"] > R["stats"]["A"]["PORT_C2"]["cagr"] and pre["SPY"]["T"]["cagr"] == pytest.approx(R["stats"]["T"]["SPY"]["cagr"])
    sub = S["subperiods"]
    assert sub["1968_77"]["PORT_C2"]["cagr"] > sub["1968_77"]["SPY"]["cagr"] and sub["1978_87"]["PORT_C2"]["mdd"] < sub["1978_87"]["SPY"]["mdd"]
    rb = R["robustness_A"]
    assert set(rb) == {f"{n}_{m}" for n in ("GFP_MA", "GFP_XEQ", "MLM_REP") for m in C.MODES}
    assert all(rb[f"{n}_C3"]["cagr"] < rb[f"{n}_C2"]["cagr"] < rb[f"{n}_C1"]["cagr"] for n in ("GFP_MA", "GFP_XEQ", "MLM_REP"))


def test_years_above_spy_and_rolling_windows():
    y = R["years_above_spy"]
    assert (y["C2_1968_1987"], y["C2_all"], y["years"]) == (13, 37, 59)
    r = R["rolling10"]
    assert r["PORT_C2"]["worst_end"] == "2009-02-27" and r["PORT_C2"]["worst"] > 0 > r["SPY"]["worst"] and r["PORT_C2"]["median"] > r["SPY"]["median"]


def test_gates_and_relative_equity():
    g = S["gates"]["PORT_C2"]
    assert g["required_passed"] == 5 and g["overall_pass"] is True and g["passes"]["oos_block"] is False and g["passes"]["forward_stress"] is False
    assert g["detail"]["dsr"]["p_value_family"] < 0.05 < g["detail"]["dsr"]["p_value_program"]
    rel = S["relative"]
    assert rel["PORT_C2_vs_SPY"]["end"] > 10 and rel["windows_10y"]["p_gt1"] == pytest.approx(0.84, abs=0.01)


def test_the_parity_with_the_legacy_is_counted_cell_by_cell():
    p = S["parity"]
    assert p["window_end"] == "2026-09-30" and p["total"] == len(p["cells"]) == 301 and p["within"] == sum(c["within"] for c in p["cells"]) == 290
    out = {(c["table"], c["row"], c["metric"]) for c in p["outside"]}
    assert ("stats_T", "PORT_C2", "mdd") in out and ("stats_A", "PORT_C2", "mdd") not in out and ("proxy", "GFP_XEQ", "corr_O") not in out
    assert p["tolerance"] == META["parity"]["tolerance"]
    d = S["parity_diagnosis"]
    assert d["rebuilt_C2"]["mdd"] == pytest.approx(d["legacy_code_rerun_on_its_cache"]["mdd"], abs=0.001) and d["rebuilt_C2"]["crash_2008"] == pytest.approx(d["legacy_code_rerun_on_its_cache"]["crash_2008"], abs=0.001)


def test_the_figures_are_written_png_files():
    for name in FIGURES:
        data = (STUDY / "assets" / f"{name}.png").read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 20_000, name
