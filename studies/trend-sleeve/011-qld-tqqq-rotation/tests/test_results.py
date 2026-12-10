"""Study trend-sleeve/011: the key numbers of results/summary.json are pinned (the run itself is `src/run.py`; this reads what it wrote)."""

import json
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
S = json.loads((STUDY / "results" / "summary.json").read_text())
RULES = ["quad_k2", "octa_k6_qld", "octa_k6_tqqq", "rearm_t35d60", "rearm_t20d90", "rearm_t20d120", "quint_overlay", "quint_k3_qld", "quint_k3_tqqq",
         "lrs_sso", "lrs_upro", "lrs_qld", "lrs_tqqq"]


def test_the_registered_counts_and_the_ledger_snapshot():
    t = S["trials"]
    assert t["n_trials"] == 78 and t["ledger_rows"] == 55 and t["n_family"] == 138_394_334
    assert t["legacy"] == {"vote_hunt": 136_784_569, "rest": 532}
    assert t["power"]["p_pass"] == 0.0
    assert len(S["matrix"]["ids"]) == 78 and S["matrix"]["shape"][1] == 78
    assert len(S["cells"]) == 78 + 2                      # the 78 configurations and the two benchmarks
    assert S["data"]["sessions"] == {"main": 9800, "real": 4225, "parity": 10150}


def test_the_verdicts_are_the_ones_read_from_this_run():
    assert S["verdicts"] == {"H1": True, "H2": False, "H3": False, "H4": False, "H5": False, "H6": False, "H7": True, "H8": True, "H9": False}


def test_parity_with_the_post_table():
    p = S["parity"]
    assert p["n_within"] == 14 and p["n_rows"] == 15 and S["hypotheses"]["H1"]["outside"] == ["rearm_t35d60"]
    r = p["rows"]
    assert r["octa_k6_qld"]["sortino"] == pytest.approx(1.375, abs=2e-3) and r["octa_k6_qld"]["cagr_n252"] == pytest.approx(0.3177, abs=5e-4)
    assert r["quad_k2"]["cagr_n252"] == pytest.approx(0.3025, abs=5e-4) and r["quad_k2"]["sharpe_raw"] == pytest.approx(0.907, abs=2e-3)
    assert r["rearm_t35d60"]["gap_cagr_pp"] == pytest.approx(-1.55, abs=0.02)
    assert r["spy_bh"]["cagr_n252"] == pytest.approx(0.1149, abs=5e-4) and r["qqq_bh"]["sortino"] == pytest.approx(0.868, abs=2e-3)


def test_the_execution_modes_on_the_main_pass():
    e = S["execution"]
    assert e["quad_k2"]["E0"]["cagr"] == pytest.approx(0.2531, abs=5e-4) and e["quad_k2"]["E2"]["cagr"] == pytest.approx(0.2330, abs=5e-4)
    assert S["hypotheses"]["H2"]["median_loss_pp"] == pytest.approx(2.014, abs=0.01) and S["hypotheses"]["H2"]["quad_loss_pp"] == pytest.approx(2.014, abs=0.01)
    assert S["hypotheses"]["H2"]["loss_pp"]["octa_k6_tqqq"] == pytest.approx(14.1, abs=0.1)
    assert all(e[r]["E2"]["trades_per_year"] > 0 for r in RULES)
    assert e["quad_k2"]["E2"]["trades_per_year"] == pytest.approx(9.6, abs=0.1) and e["octa_k6_qld"]["E2"]["trades_per_year"] == pytest.approx(21.6, abs=0.1)
    assert e["quad_k2"]["E2_cost_x3"]["cagr"] < e["quad_k2"]["E2_cost_x2"]["cagr"] < e["quad_k2"]["E2"]["cagr"] < e["quad_k2"]["E2_free"]["cagr"]


def test_open_against_close_on_the_real_window():
    r = S["real"]["rows"]
    assert S["real"]["sessions"] == 4225
    assert r["quad_k2"]["E0"]["cagr"] == pytest.approx(0.2434, abs=5e-4) and r["quad_k2"]["E1"]["cagr"] == pytest.approx(0.1921, abs=5e-4)
    assert S["hypotheses"]["H3"]["quad_gap_pp"] == pytest.approx(-5.12, abs=0.02) and S["hypotheses"]["H3"]["open_ge_close_d1"] == 2
    assert r["quint_k3_tqqq"]["E2"]["cagr"] == pytest.approx(0.4643, abs=5e-4)


def test_the_exit_asset():
    x = S["exit"]
    assert x["counts"] == {"zroz_first": 2, "ief_ge_cash": 7, "kmlm_not_above_ief": 2}
    assert x["rank"]["quad_k2"]["order"][0] == "ZROZ" and x["rank"]["quad_k2"]["worst"] == "CASHX"
    assert all(v["worst"] == "CASHX" for v in x["rank"].values())          # T-bills are the worst exit for every rule, as in study 002
    assert x["quad_spearman_eras"] == pytest.approx(-0.25, abs=0.01)
    assert len(x["rows"]) == 7 and all(len(v) == 7 for v in x["rows"].values())


def test_order_regime_and_weekly():
    assert S["ranking"]["spearman"] == pytest.approx(0.751, abs=0.01) and S["ranking"]["rank_rebuilt"]["octa_k6_qld"] == 6
    assert S["ranking"]["spearman_parity"] > 0.99
    assert S["regime"]["quint_k3_tqqq"]["diff"] == pytest.approx(1.008, abs=0.01)
    assert S["weekly"]["quad_k2"]["loss_cagr_pp"] == pytest.approx(3.75, abs=0.05) and S["weekly"]["quad_k2"]["trades_share"] == pytest.approx(0.419, abs=0.01)
    assert S["ath_gate"]["cagr"] == pytest.approx(0.2383, abs=1e-3)


def test_relative_equity_and_tax():
    r = S["relative"]
    assert r["quad_k2"]["qqq"]["pct_above"] == pytest.approx(0.9916, abs=1e-3) and r["quad_k2"]["spy"]["share_10y_gt1"] == 1.0
    t = S["tax"]
    assert t["quad_k2"]["cagr_liquidated"] == pytest.approx(0.2032, abs=1e-3) and t["spy_bh"]["cagr_liquidated"] == pytest.approx(0.1079, abs=1e-3)
    assert all(t[k]["cagr_liquidated"] <= t[k]["cagr_gross"] for k in t)


def test_gates_and_the_deflated_sharpe():
    g = S["gates"]
    assert list(g) == ["quad_k2", "rearm_t35d60", "rearm_t20d120", "octa_k6_tqqq"]
    for v in g.values():
        assert v["overall_pass"] is False and v["passes"]["dsr"] is False
        assert v["passes"]["pbo"] and v["passes"]["walk_forward"] and v["passes"]["bootstrap"] and v["passes"]["cost_stress"]
        assert v["gates"]["pbo"]["pbo"] == pytest.approx(0.298, abs=0.01) and v["gates"]["pbo"]["n_configs"] == 78
    p = S["dsr"]["series"]["quad_k2"]
    assert p["p_raw"]["n_78"] == pytest.approx(0.0124, abs=1e-3) and p["p_excess"]["n_78"] == pytest.approx(0.0405, abs=2e-3)
    assert p["p_raw"]["n_family"] == pytest.approx(0.855, abs=0.01) and p["p_raw"]["n_vote_hunt"] == pytest.approx(0.855, abs=0.01)


def test_the_overnight_split_added_after_the_run():
    o = S["overnight"]
    assert set(o) == {"QLD", "TQQQ", "ZROZ", "SSO", "UPRO"} and o["QLD"]["sessions"] == 4224
    assert o["QLD"]["night_cagr"] == pytest.approx(0.215, abs=2e-3) and o["QLD"]["session_cagr"] == pytest.approx(0.0746, abs=2e-3)
    assert o["TQQQ"]["night_cagr"] > 4 * o["TQQQ"]["session_cagr"] and o["ZROZ"]["night_cagr"] < o["ZROZ"]["session_cagr"]
