"""Study trend-sleeve/012: the key numbers of results/summary.json are pinned (the run itself is `src/run.py`; this reads what it wrote)."""

import json
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
S = json.loads((STUDY / "results" / "summary.json").read_text())
P = S["portfolio"]


def test_the_registered_counts():
    assert S["data"]["rules"] == 65 and len(S["starts"]) == 65 and len(P["rule"]) == 65 and len(P["common"]) == 65
    assert S["family"] == {"n": 138_395_210, "also_at": [65], "registered": 65, "counted": 65}
    assert len(S["pbo_columns"]) == 66 and S["pbo_columns"][0] == "BASE"
    assert S["replication"]["n"] == 12 and len(S["inventory"]["studies"]) == 6
    assert S["data"]["common_from"] == "2007-02-28"


def test_the_base_matches_the_earlier_studies():
    i = S["identities"]
    assert i["S_base_is_017"]["cagr"]["abs_diff"] <= 1e-6 and i["FINAL_base_is_015"]["cagr"]["abs_diff"] <= 1e-6 and i["FINAL_base_is_015"]["mdd"]["abs_diff"] <= 1e-6
    assert i["S_base_is_017"]["cagr"]["this"] == pytest.approx(0.14999975, abs=1e-7)
    assert i["FINAL_base_is_015"]["mdd"]["this"] == pytest.approx(-0.40471187, abs=1e-7)
    assert i["weights_sum"]["max_abs_diff"] <= 1e-12


def test_no_look_ahead_in_the_representative_rules():
    la = S["no_look_ahead"]
    assert la["total_changed"] == 0 and la["cuts"] == 20 and len(la["rules"]) == 8


def test_when_each_rule_starts_to_decide():
    st = S["starts"]
    assert st["CARLSON"] == "2002-12-31" and st["DAA_CANARY"] == "2004-05-28" and st["CAA_STD"] == "2007-02-28" and st["GATE"] == "1999-12-31"


def test_the_verdicts_are_the_ones_read_from_this_run():
    assert S["verdicts"] == {"H1": True, "H2": True, "H3": False, "H4": False, "H5": True, "H6": True, "H7": True, "H8": True}


def test_replication_cells():
    r = {c["id"]: c for c in S["replication"]["cells"]}
    assert S["replication"]["n_reproduce"] == 9 and S["hypotheses"]["H1"]["failed"] == ["fs4_phase_best", "gate_long", "gate_tlt"]
    assert r["med41_original"]["rebuilt"]["cagr"] == pytest.approx(0.8384, abs=5e-4)
    assert r["upro_buy_hold"]["rebuilt"]["cagr"] == pytest.approx(0.3102, abs=5e-4)
    assert r["lrs_networthcast"]["rebuilt"]["cagr"] == pytest.approx(0.3292, abs=5e-4)
    assert r["gate_tlt"]["cagr_diff"] == pytest.approx(-0.0434, abs=5e-4) and not r["gate_tlt"]["reproduces"]
    assert r["fs4_phase_median"]["rebuilt"]["cagr"] == pytest.approx(0.2866, abs=5e-4)
    assert S["credit_proxy"]["agreement"] == pytest.approx(0.9075, abs=5e-4) and S["credit_proxy"]["sessions"] == 508


def test_the_decision_in_the_final_portfolio():
    d = S["decision"]
    assert d["n_swap"] == 0 and d["passing_i_and_iii"] == [] and d["gates_for"] == ["MED44"]
    m = P["rule"]["MED44"]
    assert m["vs_base"]["gap"] == pytest.approx(0.03233, abs=5e-5) and m["vs_base"]["p"] >= 0.95 and m["delta_mdd"] == pytest.approx(-0.0529, abs=5e-4)
    assert d["rows"]["MED44"]["decision"]["failed"] == ["drawdown"]
    assert all(d["rows"]["MED44"]["decision"]["gates_detail"].values())   # the four frozen gates pass; the DSR (reported, not required) does not
    assert P["rule"]["MED41"]["delta_mdd"] == pytest.approx(-0.1014, abs=5e-4)
    assert sum(1 for n in P["rule"] if P["rule"][n]["vs_base"]["p"] >= 0.95) == 2
    assert P["rule"]["GATE_TLT"]["vs_base"]["p"] == pytest.approx(0.9252, abs=5e-3)


def test_the_family_has_no_edge_hypotheses():
    h = S["hypotheses"]
    assert h["H3"]["median_gap"] == pytest.approx(8.4e-05, abs=2e-5) and h["H3"]["n_positive"] == 34
    assert h["H4"]["spa_p"] == pytest.approx(0.0036, abs=2e-3) and h["H4"]["best"] == "MED44" and h["H4"]["T"] == 4970


def test_the_slice_hypotheses():
    h = S["hypotheses"]
    assert h["H5"]["slice_gap"] == pytest.approx(0.2733, abs=5e-4) and h["H5"]["portfolio_gap_2015"] == pytest.approx(-0.0172, abs=5e-4)
    assert h["H6"]["gain_1968"] == pytest.approx(0.2145, abs=5e-4) and h["H6"]["gain_1988"] == pytest.approx(0.0168, abs=5e-4)
    assert h["H7"]["deeper"] == pytest.approx(0.1711, abs=5e-4) and h["H8"]["gap"] == pytest.approx(0.00706, abs=5e-5)


def test_stale_legs_are_declared():
    assert S["data"]["stale_legs"] == {"CAA:BIL": "2026-11-09", "CAA:DBC": "2026-11-06", "CAA:TIP": "2026-11-06", "CAA:IWM": "2026-11-20"}


def test_the_long_windows_start_where_registered():
    sl = S["slice"]
    assert sl["GEM_LETF"]["LONG"]["window"][0] == "1971-01-29" and sl["SPX_TOPG_EXIT"]["LONG"]["window"][0] == "1968-04-02"
    assert sl["NDX_TTR"]["LONG"]["window"][0] == "1986-01-02" and sl["MED44"]["LONG"]["window"][0] == "1990-01-02"
    assert sl["CARLSON"]["LONG"] is None and sl["CAA_STD"]["LONG"] is None
    assert S["hypotheses"]["H5"]["long_window_gap"] == pytest.approx(0.0710, abs=5e-4)
