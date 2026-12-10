"""Study trend-sleeve/009: the key numbers of results/summary.json are pinned (the run itself is `src/run.py`; this reads what it wrote)."""

import json
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
S = json.loads((STUDY / "results" / "summary.json").read_text())
MAIN = S["regimes"]["main"]


def test_the_registered_counts_and_the_ledger_snapshot():
    assert S["ranking"]["n_cells"] == 132 and S["trials"]["n_trials"] == 133
    assert S["trials"]["ledger_rows"] == 50 and S["trials"]["n_family"] == 1_608_285
    assert S["gates"]["gates"]["dsr"]["n_trials_family"] == S["trials"]["n_family"]
    assert S["trials"]["power"]["p_pass"] == 0.0
    assert len(S["rolling_base"]["windows"]) == 26 and len(S["parity_post"]["rolling"]) == 26
    assert S["data"]["last_session"] == "2026-11-27" and S["data"]["us_cost_factor"] == 2.0


def test_the_verdicts_are_the_ones_read_from_this_run():
    assert S["verdicts"] == {"H1": False, "H2": True, "H3": True, "H4": False, "H5": True, "H6": True, "H6b": True, "H7": True,
                             "H8": False, "H9": True}


def test_parity_with_the_post_is_about_the_drag_not_the_level():
    h = S["hypotheses"]["H1"]
    assert h["post58_drag_pp"] == pytest.approx(1.60, abs=0.01) and h["post30_drag_pp"] == pytest.approx(2.09, abs=0.01)
    assert abs(h["post58_gap_pp"]) > 0.5 and abs(h["post30_gap_pp"]) <= 0.5      # one half of the first bar fails
    assert h["median_total_drag"] == pytest.approx(0.355, abs=0.002) and abs(h["median_gap"]) > 0.05
    assert S["parity_post"]["post58"]["lrs"]["cagr"] == pytest.approx(0.1872, abs=2e-4)
    assert S["parity_post"]["post58"]["spy"]["cagr"] == pytest.approx(0.1075, abs=2e-4)     # the post: 10.73%


def test_the_legacy_tax_engine_reproduces():
    h = S["hypotheses"]["H2"]
    assert h["br_liquidated_drag_pp"] == pytest.approx(2.11, abs=0.01) and h["br_old_drag_pp"] == pytest.approx(2.22, abs=0.01)
    assert abs(h["br_liquidated_gap_pp"]) <= 0.3 and abs(h["br_old_gap_pp"]) <= 0.3
    assert S["parity_legacy"]["gross_cost"]["cagr"] == pytest.approx(0.1693, abs=5e-4)


def test_cagr_after_tax_of_the_anchors_by_regime():
    want = {"lrs": (0.1570, 0.1419, 0.1399, 0.1412, 0.1314, 0.1211), "gayed": (0.1204, 0.1079, 0.1046, 0.1055, 0.0958, 0.0875),
            "spy": (0.1073, 0.1073, 0.1042, 0.1042, 0.1022, 0.1005), "sso_zroz_gld": (0.1213, 0.1134, 0.1109, 0.1120, 0.1059, 0.0989)}
    for name, vals in want.items():
        got = [MAIN[name][r]["cagr_tax"] for r in ("none", "br_usd", "br", "us_base", "us_high", "br30")]
        assert got == pytest.approx(list(vals), abs=2e-4), name
    assert all(MAIN["lrs"]["br"]["cagr_tax"] > MAIN[o]["br"]["cagr_tax"] for o in ("spy", "sso_zroz_gld"))


def test_short_against_long_term():
    h = S["hypotheses"]["H4"]
    assert h["lrs_gap_pp"] == pytest.approx(-0.14, abs=0.01) and h["gayed_gap_pp"] == pytest.approx(-0.09, abs=0.01)   # the US bracket is not worse
    assert h["gayed_st_share"] == pytest.approx(0.273, abs=0.005) and h["lrs_st_share"] == pytest.approx(0.179, abs=0.005)
    assert S["wash_sale"]["gayed"]["candidates"] == 155 and S["wash_sale"]["lrs"]["candidates"] == 1


def test_rolling_windows_ranking_and_costs():
    ro = S["rolling_base"]
    assert (ro["lrs_beats_spy_br"], ro["n"]) == (25, 26)
    assert S["ranking"]["spearman_br"] == pytest.approx(0.9976, abs=5e-4) and S["ranking"]["spearman_us_base"] == pytest.approx(0.9942, abs=5e-4)
    assert S["ranking"]["top10_overlap_br"] == 9
    c = S["costs"]
    assert c["lrs"]["drop_3x_commission_pp"] == pytest.approx(0.168, abs=0.005) and c["gayed"]["drop_3x_commission_pp"] == pytest.approx(1.176, abs=0.01)
    assert c["lrs"]["min_change_alone_pp"] == pytest.approx(0.0, abs=0.005)       # the dust guard does not move the number


def test_execution_on_the_real_fund_and_the_gates():
    e = S["execution"]
    assert e["gap_next_open_pp"] == pytest.approx(1.10, abs=0.01) and S["hypotheses"]["H8"]["pass"] is False
    assert e["D+0 close"]["trade_days_per_year"] < 3      # the dust guard works: no order a day
    g = S["gates"]
    assert g["overall_pass"] is False and g["passes"]["dsr"] is False and g["gates"]["dsr"]["p_value_family"] == pytest.approx(0.76, abs=0.01)
