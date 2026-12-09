"""The committed results back the report: bars recomputed from meta.yaml, the verdicts, the ledger, the identities with studies portfolio/000 and trend-sleeve/001, the frozen swap rule, the parity cells and the figures. Offline: it
reads results/summary.json and meta.yaml, never the market database."""

import csv
import json
import sys
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import run  # noqa: E402

META = run.META
SUMMARY = json.loads((STUDY / "results/summary.json").read_text())
FIGURES = ("fig01-p-above-qqq", "fig02-ratio-quantiles", "fig03-drawdown-vs-ratio", "fig04-history-windows", "fig05-relative-qqq", "fig06-rules-by-era", "fig07-decision")
VERDICTS = {f"H{i}": True for i in range(1, 13)}
MC = SUMMARY["mc"]["scenarios"]


def test_verdicts_match_summary_and_meta():
    assert SUMMARY["verdicts"] == VERDICTS
    assert run.R13._plain(run.hypotheses(SUMMARY)) == SUMMARY["hypotheses"]


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"scenario": "C1", "years": 20, "strategy": "X3_BH", "p_min": 0.40, "p_max": 0.60, "p_below_min": 0.15, "p_mdd80_min": 0.90}
    assert b["h2"]["gap_max"] == 0.05 and b["h4"]["p_max"] == 0.90 and b["h5"]["k_star_min"] == 1.5 and b["h5"]["k_star_max"] == 3.0 and b["h7"]["p_max"] == 0.35
    assert b["h8"]["x3_max"] == 0.40 and b["h8"]["tat_min"] == 0.90 and b["h9"]["era_90s_min"] == 0.10 and b["h9"]["era_00_max"] == 0.025 and b["h10"]["gap_min"] == 0.05 and b["h12"]["p_max"] == 0.90
    assert META["n_trials"] == 22 and META["family"] == "leveraged-sleeve-signal" and META["seed"] == 0 and META["monte_carlo"]["seed"] == 20261121 and META["monte_carlo"]["paths"] == 10000
    assert META["decision_rule"]["thresholds"] == {"p_cagr_min": 0.95, "mdd_worse_max": 0.02, "gates": ["pbo", "walk_forward", "bootstrap", "cost_stress"]}
    assert META["decision_rule"]["candidates"] == ["QUAD_K2", "REARM_T35D60", "REARM_T20D120", "OCTA_K6_QLD", "OCTA_K6_TQQQ", "TAT-NDX200", "R08", "AROON_X3"]


def test_each_verdict_is_the_bar_applied_to_its_own_numbers():
    h = SUMMARY["hypotheses"]
    assert 0.40 <= h["H1"]["p"] <= 0.60 and h["H1"]["p_below"] >= 0.15 and h["H1"]["p_mdd_80"] >= 0.90
    assert h["H2"]["gap"] <= 0.05 and h["H3"]["winners"] == [] and h["H4"]["p"] < 0.90
    assert 1.5 <= h["H5"]["k_star"] <= 3.0 and h["H5"]["g_realized"]["3"] < h["H5"]["g_realized"]["1"]
    assert h["H6"]["p"]["C2a"] < h["H6"]["p"]["C1"] < h["H6"]["p"]["C2b"] and h["H7"]["p"] <= 0.35
    assert h["H8"]["x3_p_gt1"] <= 0.40 and h["H8"]["tat_p_gt1"] >= 0.90
    assert all(v >= 0.10 for v in h["H9"]["gap_1986_1999"].values()) and all(v <= 0.025 for v in h["H9"]["gap_2000_end"].values())
    assert h["H10"]["gap"] >= 0.05 and not any(h["H11"]["swap"].values()) and h["H12"]["p"] < 0.90


def test_the_numbers_the_report_quotes():
    x3 = MC["C1"]["lump"]["20"]["X3_BH"]
    assert x3["p_beat_x1"] == pytest.approx(0.4732, abs=2e-3) and x3["p_below_invested"] == pytest.approx(0.2459, abs=2e-3) and x3["p_mdd_80"] == pytest.approx(0.9692, abs=2e-3)
    c1 = MC["C1"]["lump"]["20"]
    assert c1["TAT-NDX200"]["p_beat_x1"] == pytest.approx(0.4967, abs=2e-3) and c1["R08"]["p_beat_x1"] == pytest.approx(0.4523, abs=2e-3) and c1["AROON_X3"]["p_beat_x1"] == pytest.approx(0.4333, abs=2e-3)
    assert c1["MIX-50"]["p_beat_x1"] == pytest.approx(0.7485, abs=2e-3)
    k = SUMMARY["kelly"]["NDX"]
    assert k["k_star"] == pytest.approx(2.1236, abs=1e-3) and k["mu_excess"] == pytest.approx(0.1396, abs=1e-3) and k["sigma"] == pytest.approx(0.2564, abs=1e-3)
    w = SUMMARY["windows"]["NDX"]["lump"]
    assert [w[h]["windows"] for h in ("3", "5", "10", "15", "20", "30")] == [441, 417, 357, 297, 237, 117]
    assert w["20"]["TAT-NDX200"]["p_beat_x1"] == 1.0 and w["30"]["X3_BH"]["p_beat_x1"] == 0.0
    tt = SUMMARY["telltale"]["NDX"]["strategies"]
    assert tt["X3_BH"]["telltale"]["20"]["p_gt1"] == pytest.approx(0.275, abs=2e-3) and tt["AROON_X3"]["end_since_warmup"] > tt["R08"]["end_since_warmup"] > tt["TAT-NDX200"]["end_since_warmup"] > 1 > tt["X3_BH"]["end_since_warmup"]
    r = SUMMARY["rules"]["STAND"]["rows"]
    assert r["BASE"]["after_tax"]["cagr"] == pytest.approx(0.1492, abs=5e-4) and r["REARM_T20D120"]["after_tax"]["cagr"] == pytest.approx(0.2405, abs=5e-4) and r["QUAD_K2"]["after_tax"]["max_drawdown"] == pytest.approx(-0.592, abs=2e-3)
    o = SUMMARY["octa_lags"]["OCTA_K6_TQQQ"]
    assert o["0"]["pre_tax"] == pytest.approx(0.3379, abs=5e-4) and o["1"]["pre_tax"] == pytest.approx(0.1991, abs=5e-4)
    assert SUMMARY["calibration"]["rules"]["OCTA_K6_TQQQ"]["cagr"] == pytest.approx(0.3774, abs=5e-4)
    main = SUMMARY["portfolio"]["MAIN"]
    assert main["rows"]["BASE"]["cagr"] == pytest.approx(0.1319, abs=5e-4) and main["rows"]["BASE"]["max_drawdown"] == pytest.approx(-0.4047, abs=5e-4)


def test_no_persistent_winner_and_mix_fails_the_stress_scenarios():
    crit = SUMMARY["mc"]["criterion"]
    assert not any(v["winner"] for v in crit.values()) and set(crit) == set(run.C.COUNTED)
    mix = crit["MIX-50"]
    assert mix["checks"]["p_below_c1"] and not mix["checks"]["p_c1"] and not mix["checks"]["p_c3"] and not mix["checks"]["p_c4a"] and not mix["checks"]["median_all"]


def test_the_swap_rule_is_the_frozen_one_and_nothing_swaps():
    rule = META["decision_rule"]["thresholds"]
    for tag in ("MAIN", "CUT", "D1", "E1"):
        for name, v in SUMMARY["portfolio"][tag]["candidates"].items():
            d = run.C21.decide({"p_cagr": v["p_cagr"], "gates": {k: v["gates"]["passes"][k] for k in rule["gates"]}, "mdd_gap": v["mdd_gap"]}, rule)
            assert d["swap"] == v["decision"]["swap"] is False, (tag, name)
    cands = SUMMARY["portfolio"]["MAIN"]["candidates"]
    assert set(cands) == set(META["decision_rule"]["candidates"]) and max(v["p_cagr"] for v in cands.values()) < 0.95
    assert cands["R08"]["p_cagr"] == pytest.approx(0.791, abs=2e-3) and cands["AROON_X3"]["mdd_gap"] == pytest.approx(-0.0679, abs=5e-4)


def test_the_ledger_and_the_family():
    t = SUMMARY["trials"]
    assert t == {"horizon": 16, "rotation": 6, "registered": 22, "counted": 22} and t["counted"] == META["n_trials"]
    assert SUMMARY["family"]["n"] == run.FAMILY_N == META["n_trials_family"] and SUMMARY["family"]["also_at"] == [22, 16]
    rows = list(csv.DictReader((STUDY.parents[1] / "TRIALS.csv").open()))
    mine = [r for r in rows if r["study"] == "trend-sleeve/006-nasdaq-sleeve-horizon"]
    assert len(mine) == 1 and int(mine[0]["n_configs"]) == META["n_trials"] and mine[0]["family"] == META["family"]
    assert len(rows) >= META["validation"]["dsr"]["ledger_rows"]          # the ledger grows with later studies; the DSR reads the registered snapshot (run.FAMILY_N above)


def test_the_identities_hold():
    ids, tol = SUMMARY["identities"], META["bars"]["tolerance_identity"]
    for name in ("S_base_is_017", "FINAL_base_is_015"):
        for m in ("cagr", "mdd"):
            if m in ids[name]:
                assert ids[name][m]["abs_diff"] <= tol, (name, m)
    assert ids["engine_is_simulator"]["abs_diff"] <= ids["engine_is_simulator"]["tolerance"]
    assert ids["weights_sum"]["max_abs_diff"] <= 1e-12 and ids["no_look_ahead"]["changed"] == 0 and ids["mc_reproducible"]["max_abs_diff"] == 0.0


def test_the_cited_numbers_carry_their_source():
    for study, keys in SUMMARY["cited"].items():
        for key, v in keys.items():
            assert v["source"].startswith("studies/") and isinstance(v["value"], float), (study, key)


def test_parity_cells_are_all_accounted_for():
    p = SUMMARY["parity"]
    assert p["n"] == len(p["cells"]) and p["within"] + len(p["outside"]) == sum(c["within"] is not None for c in p["cells"])
    assert p["within"] / (p["within"] + len(p["outside"])) > 0.85          # most legacy cells are reproduced; the rest are listed in the report's What changed
    assert all(c["within"] is False for c in p["outside"])


def test_the_tables_and_figures_exist():
    assert (STUDY / "results/tables.md").read_text().count("<!-- t_") == len(run.TABLES)
    for f in FIGURES:
        assert (STUDY / f"assets/{f}.png").stat().st_size > 10_000, f
    for f in ("mc.csv", "windows.csv", "telltale.csv", "rules.csv", "portfolio.csv", "parity.csv"):
        assert (STUDY / "results" / f).stat().st_size > 100, f
