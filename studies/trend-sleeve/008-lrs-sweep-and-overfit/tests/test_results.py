"""Study trend-sleeve/008: the key numbers of results/summary.json are pinned (the run itself is `src/run.py`; this reads what it wrote)."""

import json
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
S = json.loads((STUDY / "results" / "summary.json").read_text())


def test_the_registered_counts_and_the_ledger_snapshot():
    assert S["grid"]["n_cells"] == 5280 and S["trials"]["n_trials"] == 5289
    assert S["trials"]["ledger_rows"] == 49 and S["trials"]["n_family"] == 1_608_152
    assert S["gates_eq5"]["gates"]["dsr"]["n_trials_family"] == S["trials"]["n_family"] == S["hypotheses"]["H7"]["n_trials_family"]
    assert S["trials"]["power"]["p_pass"] == 0.0


def test_the_verdicts_are_the_ones_read_from_this_run():
    assert S["verdicts"] == {"H1": False, "H2": True, "H3": False, "H4": True, "H5": True, "H6": False, "H7": False, "H8": True}


def test_parity_with_the_posts():
    p = S["parity"]
    assert p["post_92"]["bh_spy"]["cagr"]["got"] == pytest.approx(0.1118, abs=2e-4) and p["post_92"]["bh_spy"]["mdd"]["pass"]
    assert p["post_92"]["spy"]["A"]["cagr"]["got"] == pytest.approx(0.1850, abs=2e-3)
    assert p["post_92"]["spy"]["A"]["mdd"]["got"] == pytest.approx(-0.3822, abs=5e-3)
    assert p["post_92"]["qqq"]["A"]["cagr"]["got"] == pytest.approx(0.2299, abs=2e-3)
    assert S["hypotheses"]["H1"]["pass"] is False
    assert p["post_84"]["spy_qqq_3x"]["A"]["cagr"]["got"] == pytest.approx(0.3620, abs=2e-3)
    assert p["post_83"]["sma200_0_3x_gold0"]["A"]["trades"]["got"] == pytest.approx(321, abs=1)       # the post counts 322
    assert p["post_83"]["ema125_5_3x_gold0"]["A"]["trades"]["got"] == pytest.approx(39, abs=1)
    assert p["post_92"]["spy"]["D"]["cagr"]["got"] > 0.21 and p["post_92"]["qqq"]["D"]["cagr"]["got"] > 0.6   # the lookahead reading overshoots


def test_the_signal_and_the_score():
    sg = S["signal_vs_asset"]
    assert sg["QQQ"]["spy_signal_sharpe_wins"] == pytest.approx(0.687, abs=5e-3) and sg["QQQ"]["pairs"] == 1320
    assert sg["post_point"]["SPY->QQQ"]["S"] > sg["post_point"]["SPY->SPY"]["S"] > sg["post_point"]["QQQ->QQQ"]["S"]
    sc = S["post_score"]
    assert sc["n_windows"] == 237 and sc["winner_rank"] == 38 and sc["of"] == 1320
    assert sc["spearman_until2010_vs_all"] == pytest.approx(0.941, abs=0.01) and sc["spearman_until2010_vs_after2010"] == pytest.approx(0.148, abs=0.02)


def test_the_overfit_battery():
    ov = S["overfit"]
    assert ov["pbo"]["pbo"] == pytest.approx(0.595, abs=0.02) and ov["pbo"]["n_blocks"] == 16 and ov["pbo"]["n_configs"] == 5280
    assert ov["eras"]["spearman_S"] == pytest.approx(-0.062, abs=0.03)
    assert all(v["rc_p"] > 0.05 and v["spa_p"] > 0.05 for v in ov["reality_check"].values())


def test_switches_and_costs():
    lg = S["long"]
    assert lg["switches"]["gayed"]["per_year"] == pytest.approx(5.69, abs=0.05) and lg["switches"]["post83_pick"]["per_year"] == pytest.approx(0.74, abs=0.02)
    assert lg["costs"]["post83_winner"]["drop_3x"] == pytest.approx(0.0015, abs=5e-4) and lg["costs"]["gayed"]["drop_3x"] == pytest.approx(0.0064, abs=1e-3)


def test_eq5_and_the_gates():
    e = S["eq5"]["variants"]["EQ5_3x"]
    assert e["cagr_net"] == pytest.approx(0.1976, abs=3e-3) and e["cagr_gross"] > e["cagr_net"]
    d = S["gates_eq5"]["gates"]["dsr"]
    assert d["p_value_family"] == pytest.approx(0.677, abs=0.02) and d["p_value_family"] > 0.05
    assert S["hypotheses"]["H8"]["n_passing"] == 0
    assert all(not v["overall_pass"] for v in S["gates_anchors"].values()) and not S["gates_eq5"]["overall_pass"]
    assert all(not v["passes"]["dsr"] for v in S["gates_anchors"].values())


def test_the_relation_to_study_000_is_read_from_its_summary():
    r = S["related"]["trend_sleeve_000"]
    assert r["pbo_blocks"] == 10 and 0.5 < r["pbo_S_u1"] < 0.7 and r["pbo_S_u3"] > 0.7


def test_the_signal_edge_by_era_and_the_window_from_1988():
    sg = S["signal_vs_asset"]
    assert sg["QQQ"]["era_e1"]["spy_signal_sharpe_wins"] == pytest.approx(0.785, abs=1e-3)
    assert sg["QQQ"]["era_e2"]["spy_signal_sharpe_wins"] == pytest.approx(0.451, abs=1e-3)
    assert sg["QQQ"]["era_e2"]["median_sharpe_gap"] < 0 < sg["SPY"]["era_e2"]["median_sharpe_gap"]
    f = S["from_1988"]
    assert f["window"][0] == "1988-01-04" and f["crash_share_cells_below_minus_20pct"] == pytest.approx(0.712, abs=1e-3)
    assert f["era_spearman_S"] == pytest.approx(0.157, abs=2e-3) and f["era_spearman_S"] < 0.5
    worse = [k for k, v in f["anchors"].items() if v["D+0"]["CAGR"] > v["D+1"]["CAGR"]]
    assert worse == ["post92_qqq"]
    assert f["anchors"]["post92_spy"]["D+1"]["MDD"] == pytest.approx(-0.385, abs=2e-3)
