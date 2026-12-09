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
FIGURES = ("fig01-relative-qqq", "fig02-grid-cells", "fig03-mc-cagr", "fig04-p-above-macro", "fig05-history-windows", "fig06-rules-by-era", "fig07-decision", "fig08-page-ablation")
VERDICTS = {f"H{i}": i != 9 for i in range(1, 14)}
SEL = SUMMARY["selection"]


def mc(u, scn, name, years="20"):
    return SEL["stage2"][u]["mc"][scn][years][name]


def test_verdicts_match_summary_and_meta():
    assert SUMMARY["verdicts"] == VERDICTS
    assert run.R13._plain(run.hypotheses(SUMMARY)) == SUMMARY["hypotheses"]


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"syn_cagr": 0.370, "syn_mdd": -0.839, "real_cagr": 0.449, "real_mdd": -0.576, "cagr_tol": 0.005, "mdd_tol": 0.02}
    assert b["h3"] == {"ruler": "S", "window": "NA", "gap_min": 0.05, "p_min": 0.95, "against": "TAT-NDX200"} and b["h4"]["share_min"] == 0.90 and b["h4"]["default_rank_max"] == 25
    assert b["h6"] == {"filter_p_min": 0.90, "scenario": "b63", "years": 20, "criteria_on_band_4_min": 2}
    assert b["h7"]["nasdaq_b63_min"] == 0.70 and b["h7"]["nasdaq_cut_max"] == 0.40 and b["h8"]["sp_b63_max"] == 0.50 and b["h8"]["sp_windows_max"] == 0.50
    assert b["h10"]["p_b63_min"] == 0.60 and b["h10"]["p_b63_max"] == 0.90 and b["h10"]["windows_min"] == 0.95
    assert b["h12"]["p_b63_min"] == 0.90 and b["h12"]["p_cut_min"] == 0.75 and b["h12"]["p_below_max"] == 0.05
    assert META["n_trials"] == 544 and META["family"] == "leveraged-sleeve-signal" and META["seed"] == 0 and META["monte_carlo"]["seed"] == 20261121 and META["monte_carlo"]["paths"] == 10000
    assert META["decision_rule"]["thresholds"] == {"p_cagr_min": 0.95, "mdd_worse_max": 0.02, "gates": ["pbo", "walk_forward", "bootstrap", "cost_stress"]}
    assert META["decision_rule"]["candidates"] == ["TAT-NDXDIP-MACRO", "DIP-ADOPTED_CASH", "D_FULL"]


def test_each_verdict_is_the_bar_applied_to_its_own_numbers():
    h = SUMMARY["hypotheses"]
    assert abs(h["H1"]["synthetic"][0] - 0.370) <= 0.005 and abs(h["H1"]["real"][0] - 0.449) <= 0.005 and abs(h["H1"]["synthetic"][1] + 0.839) <= 0.02 and abs(h["H1"]["real"][1] + 0.576) <= 0.02
    assert h["H2"]["mdd"]["DIP"] < h["H2"]["mdd"]["SMA"] and h["H2"]["cagr"]["FULL"] > max(h["H2"]["cagr"][k] for k in ("SMA", "SHIELD", "DIP"))
    assert h["H3"]["gap"] >= 0.05 and h["H3"]["p"] >= 0.95 and h["H4"]["share"] >= 0.90 and h["H4"]["default_rank"] <= 25 and h["H5"]["s_full"] < h["H5"]["tat_sma200"]
    assert h["H6"]["filter_max"] < 0.90 and h["H6"]["band4_picks"] >= 2 and h["H7"]["b63"] >= 0.70 and h["H7"]["cut"] <= 0.40 and h["H8"]["b63"] < 0.50 and h["H8"]["windows"] < 0.50
    assert not all(v >= 0 for v in h["H9"]["gap"].values()) and h["H9"]["gap"]["b756"] < 0          # the QQQ exit loses 0.09 points in the 756-session blocks: the one scenario that fails the bar
    assert 0.60 <= h["H10"]["p_b63"] < 0.90 and h["H10"]["windows"] >= 0.95 and all(v >= 0 for v in h["H11"]["gap"].values()) and h["H12"]["winners"] == [] and not any(h["H13"]["swap"].values())


def test_the_numbers_the_report_quotes():
    r = SUMMARY["replication"]["PAGE_END"]
    assert r["synthetic"]["FULL_NEXT"]["cagr"] == pytest.approx(0.3701, abs=5e-4) and r["real"]["FULL_OPEN"]["max_drawdown"] == pytest.approx(-0.5758, abs=5e-4)
    na = SUMMARY["rules"]["NA"]["rows"]
    assert na["D_FULL"]["after_tax"]["cagr"] == pytest.approx(0.3293, abs=5e-4) and na["TAT-NDX200"]["after_tax"]["cagr"] == pytest.approx(0.1896, abs=5e-4)
    assert na["TAT-NDXDIP-MACRO"]["after_tax"]["cagr"] == pytest.approx(0.3387, abs=5e-4) and na["D_FULL"]["switches"] == pytest.approx(4.59, abs=0.02)
    g = SUMMARY["grid"]["NDX"]
    assert (g["n_beat_ref"], g["default_rank"], g["adopted_rank"], g["best"], g["top7_band_4"]) == (243, 9, 18, "4|30|50|1|50", 7) and g["median"] == pytest.approx(0.3040, abs=5e-4)
    cr = SEL["criteria"]
    assert cr["picks"] == {"holdout": "4|30|40|2|50", "robust": "4|30|40|2|50", "centre": "4|30|50|1|50"} and cr["filter_max"] == pytest.approx(0.7639, abs=2e-3) and cr["n_passed_filter"] == 0 and cr["holdout_fallback"]
    assert mc("NDX", "b63", "DIP-MACRO-ADOPTED")["p_beat_macro"] == pytest.approx(0.7803, abs=2e-3) and mc("NDX", "cut", "DIP-MACRO-ADOPTED")["p_beat_macro"] == pytest.approx(0.3131, abs=2e-3)
    assert mc("NDX", "b63", "TAT-NDXDIP-MACRO")["p_beat_x1"] == pytest.approx(0.797, abs=2e-3) and mc("SPX", "b63", "DIP-MACRO-ADOPTED")["p_beat_macro"] == pytest.approx(0.3825, abs=2e-3)
    assert SUMMARY["telltale"]["NDX"]["strategies"]["TAT-NDXDIP-MACRO"]["telltale"]["20"]["p_gt1"] == 1.0
    main = SUMMARY["portfolio"]["MAIN"]
    assert main["rows"]["BASE"]["cagr"] == pytest.approx(0.1319, abs=5e-4) and main["rows"]["TAT-NDXDIP-MACRO"]["vs_base"]["p"] == pytest.approx(0.9998, abs=2e-4)
    assert main["against_macro"]["p"] == pytest.approx(0.999, abs=2e-3) and main["against_macro"]["gates"]["all_passed"] == 5


def test_no_version_passes_the_persistence_criterion():
    h = SUMMARY["hypotheses"]["H12"]
    assert h["winners"] == [] and max(h["checks_passed"].values()) == 2 and h["checks_passed"]["TAT-NDXDIP-MACRO"] == 2
    assert all(not run.persistence(SUMMARY, n)["winner"] for n in h["checks_passed"])


def test_the_swap_rule_is_the_frozen_one_and_nothing_swaps():
    rule = META["decision_rule"]["thresholds"]
    for tag in ("MAIN", "CUT", "D1", "E1"):
        for name, v in SUMMARY["portfolio"][tag]["candidates"].items():
            d = run.C21.decide({"p_cagr": v["p_cagr"], "gates": {k: v["gates"]["passes"][k] for k in rule["gates"]}, "mdd_gap": v["mdd_gap"]}, rule)
            assert d["swap"] == v["decision"]["swap"] is False, (tag, name)
    cands = SUMMARY["portfolio"]["MAIN"]["candidates"]
    assert set(META["decision_rule"]["candidates"]) <= set(cands) and SUMMARY["candidates"] == list(cands)
    assert all(v["mdd_gap"] < -0.02 for v in cands.values()) and not any(v["gates"]["passes"]["bootstrap"] for v in cands.values())


def test_the_ledger_and_the_family():
    t = SUMMARY["trials"]
    assert t["registered"] == META["n_trials"] and t["counted"] <= t["registered"] and t["counted"] == 540
    assert SUMMARY["family"]["n"] == run.FAMILY_N == META["n_trials_family"] and SUMMARY["family"]["also_at"] == [544, 88]
    rows = list(csv.DictReader((STUDY.parents[1] / "TRIALS.csv").open()))
    mine = [r for r in rows if r["study"] == "trend-sleeve/007-tqqq-dipbuy-shield"]
    assert len(mine) == 1 and int(mine[0]["n_configs"]) == META["n_trials"] and mine[0]["family"] == META["family"]
    assert len(rows) >= META["validation"]["dsr"]["ledger_rows"]          # the ledger grows with later studies; the DSR reads the registered snapshot (run.FAMILY_N above)


def test_the_identities_hold():
    ids, tol = SUMMARY["identities"], META["bars"]["tolerance_identity"]
    for name in ("S_base_is_017", "FINAL_base_is_015"):
        for m in ("cagr", "mdd"):
            if m in ids[name]:
                assert ids[name][m]["abs_diff"] <= tol, (name, m)
    assert ids["engine_is_simulator"]["abs_diff"] <= ids["engine_is_simulator"]["tolerance"] and ids["panel_is_dip_shield"]["max_abs_diff"] == 0.0
    assert ids["weights_sum"]["max_abs_diff"] <= 1e-12 and ids["no_look_ahead"]["changed"] == 0 and ids["mc_reproducible"]["max_abs_diff"] == 0.0


def test_the_cited_numbers_carry_their_source():
    for study, keys in SUMMARY["cited"].items():
        for key, v in keys.items():
            assert v["source"].startswith("studies/") and isinstance(v["value"], float), (study, key)


def test_parity_cells_are_all_accounted_for():
    p = SUMMARY["parity"]
    assert p["n"] == len(p["cells"]) and p["within"] + len(p["outside"]) == sum(c["within"] is not None for c in p["cells"])
    assert p["within"] / (p["within"] + len(p["outside"])) > 0.80          # most of the post's cells are reproduced; the rest are listed in the report's What changed
    assert all(c["within"] is False for c in p["outside"])


def test_the_tables_and_figures_exist():
    assert (STUDY / "results/tables.md").read_text().count("<!-- t_") == len(run.TABLES)
    for f in FIGURES:
        assert (STUDY / f"assets/{f}.png").stat().st_size > 10_000, f
    for f in ("mc.csv", "windows.csv", "telltale.csv", "rules.csv", "grid.csv", "portfolio.csv", "parity.csv"):
        assert (STUDY / "results" / f).stat().st_size > 100, f
