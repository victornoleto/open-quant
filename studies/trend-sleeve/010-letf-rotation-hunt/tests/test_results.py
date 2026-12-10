"""Study trend-sleeve/010: the key numbers of results/summary.json are pinned (the run itself is `src/run.py`; this reads what it wrote)."""

import json
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
S = json.loads((STUDY / "results" / "summary.json").read_text())


def test_the_registered_counts_and_the_ledger_snapshot():
    t = S["trials"]
    assert t["n_rebuilt"] == 366 and t["n_trials"] == 732 and t["n_hunt"] == 503 and t["ledger_rows"] == 52 and t["n_family"] == 1_609_155
    assert t["power"]["p_pass"] == 0.0
    assert len(S["cells"]) == 366
    assert S["hypotheses"]["H9"]["n_trials_family"] == t["n_family"]
    assert S["window"]["main"][2] == 10006 and S["window"]["legacy"][2] == 10160


def test_the_verdicts_are_the_ones_read_from_this_run():
    assert S["verdicts"] == {"H1": True, "H2": True, "H3": True, "H4": True, "H5": False, "H6": False, "H7": True, "H8": True, "H9": False, "H10": False}


def test_parity_with_the_legacy_numbers():
    a = S["parity"]["anchors"]
    assert a["winner"]["SORTINO"] == pytest.approx(1.309, abs=2e-3) and a["winner"]["S_RAW"] == pytest.approx(0.909, abs=2e-3)
    assert a["winner"]["CAGR"] == pytest.approx(0.3033, abs=5e-4)
    assert a["t1c"]["SORTINO"] == pytest.approx(1.070, abs=2e-3) and a["t1c"]["S_RAW"] == pytest.approx(0.754, abs=2e-3)
    assert a["canonical"]["SORTINO"] == pytest.approx(1.195, abs=2e-3)
    assert S["parity"]["spy"]["S_RAW"] == pytest.approx(0.683, abs=2e-3)
    assert S["parity"]["pbo_iter022"]["pbo"] == pytest.approx(0.464, abs=0.01) and S["parity"]["pbo_iter022"]["n_configs"] == 12


def test_the_search_and_the_order_of_the_families():
    a = S["search"]["anchors"]
    assert a["winner"]["SORTINO"] == pytest.approx(1.035, abs=2e-3) and a["winner"]["rank_sortino"] == 6
    assert a["canonical"]["rank_sortino"] == 11 and a["t1c"]["rank_sortino"] == 90 and a["post_stated"]["rank_sortino"] == 8
    best = S["search"]["best_by_family"]
    assert {f: v["id"] for f, v in best.items()} == {"t1": "t1_QLD_ZROZ_ema100", "t2": "t2c_tqqq55_tmf45_full_off", "t3": "t3d_ext_d_k2", "t4": "t4b_clenow_top3", "t5": "t5c_multi4_idm25"}
    assert best["t3"]["SORTINO_main"] == pytest.approx(1.121, abs=2e-3)
    assert min(S["search"]["family_margin"].values()) == pytest.approx(0.131, abs=3e-3)
    assert S["search"]["spy"]["SORTINO"] == pytest.approx(0.902, abs=2e-3) and S["search"]["qqq"]["SORTINO"] == pytest.approx(0.901, abs=2e-3)


def test_the_signal_source():
    assert S["signal_source"]["spearman_sortino"] == pytest.approx(0.841, abs=0.01)
    assert S["signal_source"]["by_family"]["t3"]["mean_gap"] < 0 < S["signal_source"]["by_family"]["t5"]["mean_gap"]


def test_the_overfit_battery_and_the_deflated_sharpe():
    assert S["overfit"]["pbo"]["pbo"] == pytest.approx(0.271, abs=0.01) and S["overfit"]["pbo"]["n_configs"] == 366 and S["overfit"]["pbo"]["n_blocks"] == 16
    assert S["overfit"]["eras"]["spearman_S"] == pytest.approx(0.330, abs=0.02)
    p = S["dsr"]["p_by_n"]
    assert p["n_hunt"] == pytest.approx(0.0603, abs=2e-3) and p["post_426"] == pytest.approx(0.0546, abs=2e-3) and p["n_family"] == pytest.approx(0.632, abs=0.01)
    assert p["n_rebuilt"] < 0.05 < p["n_hunt"] < p["n_trials"] < p["n_family"]
    e = S["dsr"]["p_by_n_excess"]  # the registered metric (Sharpe in excess of CASHX): fails at every n
    assert e["n_rebuilt"] == pytest.approx(0.117, abs=0.005) and e["n_family"] == pytest.approx(0.787, abs=0.01) and min(e.values()) > 0.05
    t3b = S["search"]["t3b"]
    assert t3b["rank"] == [33] and t3b["share_days_before_2010"] == pytest.approx(0.577, abs=0.005)
    path = S["robustness"]["rows"]["t3d_ext_b_k2"]["path"]
    assert path["d0_no_cost"] == pytest.approx(1.023, abs=2e-3) and path["d1_no_cost"] == pytest.approx(1.059, abs=2e-3) and path["d1_cost"] == pytest.approx(1.035, abs=2e-3)


def test_the_relative_equity_and_the_qqq_benchmark():
    r = S["relative"]["winner"]
    assert r["vs_spy"]["summary"]["pct_above"] == pytest.approx(0.94997, abs=2e-4) and r["vs_spy"]["summary"]["pct_above"] < 0.95
    assert [r["vs_spy"]["rolling"][y]["share_gt1"] for y in ("10", "15", "20")] == [1.0, 1.0, 1.0]
    assert r["vs_spy"]["rolling"]["3"]["share_gt1"] == pytest.approx(0.839, abs=5e-3) and r["vs_spy"]["rolling"]["5"]["share_gt1"] == pytest.approx(0.959, abs=5e-3)
    assert r["sortino_edge_qqq"] == pytest.approx(0.134, abs=2e-3) and r["vs_qqq"]["summary"]["pct_above"] == pytest.approx(0.9775, abs=1e-3)


def test_tax():
    tx = S["tax"]
    assert tx["engine_vs_sim_max_rel_gap"] < 1e-6
    assert tx["m2"]["sortino_edge_spy"] == pytest.approx(0.151, abs=3e-3)
    assert tx["m2"]["winner"]["cagr_net"] == pytest.approx(0.211, abs=2e-3) and tx["m2"]["SPY"]["cagr_net"] == pytest.approx(0.092, abs=2e-3)
    assert tx["br"]["winner"]["cagr_liquidated"] == pytest.approx(0.2157, abs=2e-3)
    assert tx["br"]["SPY"]["cagr_liquidated"] == pytest.approx(0.1027, abs=2e-3) and tx["br"]["QQQ"]["cagr_liquidated"] == pytest.approx(0.1336, abs=2e-3)


def test_cohorts_and_gates():
    assert S["cohorts"]["beats_main"] == 5 and S["cohorts"]["beats_legacy"] == 7
    g = S["gates"]["winner"]
    assert g["passes"]["dsr"] is False and g["passes"]["pbo"] and g["passes"]["walk_forward"] and g["passes"]["bootstrap"] and g["passes"]["cost_stress"]
    assert g["gates"]["dsr"]["p_value_family"] == pytest.approx(0.632, abs=0.01) and g["overall_pass"] is False
    assert all(not v["overall_pass"] for v in S["gates"].values())
