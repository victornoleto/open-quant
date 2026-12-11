"""The committed results back the report: bars recomputed from meta.yaml, the ledger, the data windows, the parity counts, the headline numbers, the gates, the figures."""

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
FIGURES = ("fig01-growth", "fig02-same-risk", "fig03-breakeven", "fig04-decomposition", "fig05-monte-carlo", "fig06-episodes", "fig07-cart-f5")
VERDICTS = {"H1": False, "H2": False, "H3": True, "H4": True, "H5": True, "H6": True, "H7": True, "H8": True, "H9": True, "H10": False, "H11": True}


def test_verdicts_match_summary_and_meta():
    h = SUMMARY["hypotheses"]
    assert run.hypotheses(SUMMARY) == h
    assert {k: v["pass"] for k, v in h.items()} == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"]["pairs"] == {"RSST": "SPLIT-TREND", "GDE": "SPLIT-GOLD"} and b["h1"]["ci_level"] == 0.90
    assert b["h2"]["ci_low_min"] == 0.0 and b["h3"]["upper_not_below"] == 0.0 and b["h4"]["shallower_by_min"] == 0.10
    assert (b["h5"]["trend_max"], b["h5"]["gold_max"], b["h5"]["closed_form_tolerance"]) == (0.020, 0.030, 0.005)
    assert b["h6"]["tolerance_per_year"] == 0.005 and b["h7"]["p_win_min"] == 0.95 and b["h7"]["l1988_median_min"] == 0.0
    assert b["h8"]["variants"] == 10 and b["h9"] == {"variant": "C2_zero", "horizon_years": 20, "p_stack_wins_below": 0.5}
    assert b["h10"]["slow"] == ["dot_com", "gfc_2008", "y2022"] and b["h10"]["fast_advantage_max"] == 0.03
    assert b["h11"]["dsr_must_fail"] is True
    assert b["bootstrap"] == {"block": 21, "resamples": 5000, "seed": 7, "ci_level": 0.90} and b["mc"]["paths"] == 5000


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    mine = [r for r in rows if r["family"] == META["family"]]
    assert [int(r["n_configs"]) for r in mine] == [295, 3]
    assert sum(int(r["n_configs"]) for r in mine) == META["n_trials_family"] == SUMMARY["n_trials_family"] == 298
    assert SUMMARY["n_trials"] == META["n_trials"] == 295 and META["validation"]["dsr"]["ledger_rows"] == 63


def test_the_windows_and_the_data_check():
    w = SUMMARY["windows"]
    assert (w["L2000"]["start"], w["L1988"]["start"], w["long"]["start"], w["L2000"]["end"]) == ("2000-01-03", "1988-01-04", "2015-09-17", "2026-11-27")
    assert (w["L2000"]["n_days"], w["L1988"]["n_days"], w["long"]["n_days"]) == (6767, 9800, 2816)
    for name, first in SUMMARY["first_dates"].items():
        if name in META["datasets"]["first_dates"]:
            assert first == str(META["datasets"]["first_dates"][name])


def test_the_levered_sp500_replicates_the_real_funds():
    for etf, floor in (("SSO", 0.9999), ("UPRO", 0.9999)):
        c = SUMMARY["real"]["sim_check"][etf]
        assert c["corr_weekly"] > floor and abs(c["gap_pp"]) < 0.1


def test_same_risk_headline_numbers():
    v = SUMMARY["windows"]["L2000"]["lev"]["RSST/GDE"]["SPY/SSO"]
    assert v["k"] == pytest.approx(1.1318, abs=1e-3)
    assert v["vs"]["excess_ann"] == pytest.approx(0.0364, abs=5e-4) and v["vs"]["ci_low"] == pytest.approx(-0.0010, abs=3e-4) and v["vs"]["p_win"] == pytest.approx(0.945, abs=0.01)     # H2 fails by 0.10 points
    later = SUMMARY["sensitivity"]["base_day_2000_01_04"]["lev"]["RSST/GDE"]["SPY/SSO"]["vs"]
    assert 0 < later["ci_low"] < 1e-4                                              # one session later it passes by 0.002 points: the window start decides H2
    rsst = SUMMARY["windows"]["L2000"]["lev"]["RSST"]["SPY/SSO"]["vs"]
    assert rsst["ci_low"] < 0 < rsst["ci_high"]                                    # a tie, not a win
    gde = SUMMARY["windows"]["L2000"]["lev"]["GDE"]["SPY/SSO"]["vs"]
    assert gde["ci_low"] > 0
    assert SUMMARY["windows"]["L1988"]["lev"]["GDE"]["SPY/SSO"]["vs"]["excess_ann"] < 0


def test_stack_against_split_h1_split_by_cell():
    c = SUMMARY["hypotheses"]["H1"]["cells"]
    assert c["GDE"]["pass"] and not c["RSST"]["pass"] and c["RSST"]["ci_low_L2000"] < 0 < c["RSST"]["d_cagr_L2000"]


def test_breakeven_premium_matches_the_closed_form():
    legs = SUMMARY["breakeven"]["legs"]
    for tag in ("trend_L2000", "trend_L1988", "gold_L2000", "gold_L1988"):
        assert abs(legs[tag]["lev"]["closed"] - legs[tag]["lev"]["hist"]["value"]) <= META["bars"]["h5"]["closed_form_tolerance"]
    assert legs["trend_L2000"]["lev"]["hist"]["value"] == pytest.approx(0.0122, abs=5e-4)
    assert legs["gold_L1988"]["lev"]["hist"]["value"] == pytest.approx(0.0279, abs=5e-4)


def test_carry_beats_the_levered_sp500_only_with_the_2000_premium():
    sc = SUMMARY["carry"]["scenarios"]
    assert sc["aqr_2000"]["d_vs_lev"]["p_win_seeds"] == 1.0
    assert sc["zero"]["d_vs_lev"]["p_win_seeds"] == 0.0 and sc["aqr_2016_11"]["d_vs_lev"]["p_win_seeds"] == 0.0


def test_monte_carlo_tail_and_the_zero_premium_variant():
    s = SUMMARY["mc_stress"]["summary"]
    assert len({k.split("|")[0] for k in s}) == 10 and all(f"{v}|20y" in s and f"{v}|10y" in s for v in {k.split("|")[0] for k in s})
    z = s["C2_zero|20y"]["pairs"]["RSST/GDE > LEV-RSST/GDE"]
    assert z["p"] == pytest.approx(0.3088, abs=1e-3) and z["d_p50"] < 0
    assert s["C1_L2000_b21|20y"]["pairs"]["RSST/GDE > LEV-RSST/GDE"]["p"] > 0.9


def test_cart_f5_swap_is_not_made():
    f5 = SUMMARY["f5"]
    assert f5["criterion"] == {"c1_p_win_L2000": False, "c2_median_L1988": False, "change": False}
    assert f5["windows"]["L2000"]["vs"]["p_win"] == pytest.approx(0.0518, abs=1e-4)


def test_gates_never_pass_all_required_for_the_50_50():
    g = SUMMARY["gates"]
    assert g["family_n"] == 298 and g["RSST/GDE"]["required_passed"] == 4 and not g["RSST/GDE"]["overall_pass"] and not g["RSST/GDE"]["passes"]["dsr"]
    assert set(g["RSST/GDE"]["required"]) == {"bootstrap", "cost_stress", "dsr", "pbo", "walk_forward"}


def test_parity_with_the_draft_counts():
    p = SUMMARY["parity"]
    assert (p["within"], p["total"]) == (243, 279)
    with open(STUDY / "results/parity_cells.csv", newline="", encoding="utf-8") as fh:
        cells = list(csv.DictReader(fh))
    assert len(cells) == 279 and sum(c["within"] == "True" for c in cells) == 243


@pytest.mark.parametrize("name", FIGURES)
def test_figures_exist(name):
    assert (STUDY / "assets" / f"{name}.png").stat().st_size > 5_000


def test_real_funds_keep_the_mondays():
    """The store's calendar carries the weekend rows of BTC-USD; the real-fund block must still have a return for every session of the S&P."""
    import pandas as pd
    px = pd.DataFrame({"SPYSIM": [1.0, 1.01, None, None, 1.02], "RSST": [1.0, 1.01, None, None, 1.02]}, index=pd.to_datetime(["2026-01-02", "2026-01-05", "2026-01-10", "2026-01-11", "2026-01-12"]))
    px.loc["2026-01-10":"2026-01-11", ["SPYSIM"]] = None
    s = run.on_sessions(px)
    assert list(s.index.strftime("%Y-%m-%d")) == ["2026-01-02", "2026-01-05", "2026-01-12"] and s["RSST"].pct_change().notna().sum() == 2


def test_real_funds_use_every_session_and_the_levered_s_and_p_reads_the_same_funds():
    r = SUMMARY["real"]
    assert r["stacks"]["RSST"]["sessions"] == 809 and r["stacks"]["RSST"]["end"] == "2026-11-27"      # Mondays included: 629 sessions before the fix
    assert r["stacks"]["RSST"]["vs"]["LEV"]["excess_ann"] == pytest.approx(-0.0562, abs=5e-4)
    assert r["stacks"]["RSSY"]["vs"]["LEV"]["excess_ann"] < 0 < r["stacks"]["RSSY"]["vs"]["LEV"]["ci_high"]
    assert SUMMARY["mc_stress"]["summary"]["C3_t|20y"]["ports"]["RSST/GDE"]["p_mdd_40"] == pytest.approx(0.70, abs=0.01)   # the t scaled to the sample covariance


def test_a_window_keeps_its_registered_base_day_when_one_column_starts_a_day_late():
    """DBMFSIM has no return on 2000-01-03: that row is the base day (its return is ignored), and the window must not start a session later."""
    import pandas as pd
    idx = pd.date_range("2000-01-03", periods=4, freq="B")
    df = pd.DataFrame({"A": [0.01, 0.02, 0.03, 0.04], "B": [None, 0.01, 0.02, 0.03]}, index=idx)
    w = run.window(df, "L2000", ["A", "B"])
    assert w.index[0] == idx[0] and w.iloc[0].tolist() == [0.01, 0.0] and len(w) == 4
    df.iloc[2, 1] = None
    with pytest.raises(ValueError, match="after its base day"):
        run.window(df, "L2000", ["A", "B"])
