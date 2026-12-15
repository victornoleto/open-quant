"""The committed results back the report: bars recomputed from meta.yaml, the verdicts, the ledger, the identities with studies portfolio/000 and trend-sleeve/001, the two decision rules, the rulers, the parity and the
figures. Offline: it reads results/summary.json and meta.yaml, never the market database."""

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
FIGURES = ("fig01-carry-cost", "fig02-growth-futures", "fig03-tax", "fig04-growth-leaps", "fig05-real-vs-bs", "fig06-gates", "fig07-relative")
VERDICTS = {**{f"H{i}": True for i in range(1, 9)}, "H5": False, "H9": False}  # H5 failed on the store of 2026-12-11 (the MES rounding moves with the index)


def test_verdicts_match_summary_and_meta():
    assert SUMMARY["verdicts"] == VERDICTS
    assert run.hypotheses(SUMMARY) == SUMMARY["hypotheses"]


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"p_max": 0.95, "windows": ["REAL_F", "MAIN"], "vehicle": "FUT3-040-d", "ruler": "P"}
    assert b["h2"] == {"upro_cost_min": 0.02, "mes_cost_max": 0.015, "years": [2010, 2026]} and b["h3"]["tax_drop_min"] == 0.005 and b["h4"]["delta_max"] == 0.0
    assert b["h5"]["min_portfolio_usd"] == 500000 and b["h5"]["band"] == 0.05 and b["h6"]["delta_max"] == -0.003 and b["h7"]["delta_max"] == 0.0
    assert b["h9"]["required_passed_max"] == 3 and b["tolerance_identity"] == 1e-6
    assert META["n_trials"] == 24 and META["n_trials_family"] == 1068455 and META["family"] == "leveraged-sleeve-signal"
    assert META["decision_rule"]["futures_thresholds"] == {"p_min": 0.95, "windows": ["REAL_F", "MAIN"], "stress_delta_min": 0.0}
    assert META["decision_rule"]["leaps_thresholds"] == {"delta_cagr_min": -0.003, "delta_mdd_min": -0.02}


def test_each_verdict_is_the_bar_applied_to_its_own_numbers():
    h, b = SUMMARY["hypotheses"], META["bars"]
    assert all(p < b["h1"]["p_max"] for p in h["H1"]["p"].values())
    assert h["H2"]["upro_median"] >= b["h2"]["upro_cost_min"] and h["H2"]["mes_median"] <= b["h2"]["mes_cost_max"]
    assert h["H3"]["gross"] > 0 and h["H3"]["drop"] >= b["h3"]["tax_drop_min"] and h["H4"]["delta"] < 0
    assert h["H5"]["min_size_within"] == 1000000 and h["H6"]["delta"] < b["h6"]["delta_max"] and h["H7"]["after_tax"] < 0 and h["H7"]["gross"] < 0 and h["H8"]["bs"] > h["H8"]["real"]
    assert h["H9"]["required_passed"]["LEAPS-d70-3x"] <= b["h9"]["required_passed_max"] < h["H9"]["required_passed"]["FUT3-040-d"]


def test_the_two_decisions_are_the_frozen_rules_on_the_measured_numbers():
    d = SUMMARY["decision"]
    assert d["recommended"] == "UPRO" and d["futures"]["recommend"] is False and d["leaps"]["recommend"] is False
    assert d["futures"]["failed"] == [k for k, v in d["futures"]["clauses"].items() if not v] and set(d["futures"]["clauses"]) == {"p_real_f", "p_main", "stress"}
    assert d["leaps"]["failed"] == ["cagr"] and d["leaps"]["clauses"]["drawdown"] is True
    p = SUMMARY["rulers"]
    assert d["futures"]["p_real_f"] == p["P|REAL_F"]["rows"]["FUT3-040-d"]["p"] and d["leaps"]["delta_cagr"] == p["P|REAL_O"]["rows"]["LEAPS-d70-3x@REAL"]["delta"]
    assert run.C.decide_mes(d["futures"], META["decision_rule"]["futures_thresholds"])["recommend"] == d["futures"]["recommend"]
    assert run.C.decide_leaps(d["leaps"], META["decision_rule"]["leaps_thresholds"])["recommend"] == d["leaps"]["recommend"]


def test_the_rulers_hold_the_registered_windows_and_vehicles():
    r = SUMMARY["rulers"]
    assert set(r) == {f"{k}|{w}" for k in "SP" for w in ("REAL_F", "MAIN", "LONG", "REAL_O")}
    assert r["P|REAL_F"]["window"] == r["S|REAL_F"]["window"] == ["2009-06-25", "2026-11-27"] and r["P|MAIN"]["window"] == ["1999-12-31", "2026-11-27"]
    assert r["P|LONG"]["window"] == ["1987-12-31", "2026-11-27"] and r["S|REAL_O"]["window"] == ["2010-01-04", "2023-12-29"]
    assert r["P|REAL_F"]["vehicles"] == ["UPRO", *run.MES] and r["P|LONG"]["vehicles"] == ["UPRO", *run.MES]
    assert r["P|MAIN"]["vehicles"] == ["UPRO", *run.MES, *[f"{c}@BS" for c in run.LEAPS]]
    assert r["P|REAL_O"]["vehicles"] == ["UPRO", *[f"{c}@REAL" for c in run.LEAPS], *[f"{c}@BS" for c in run.LEAPS]]
    for b in r.values():
        for v, row in b["rows"].items():
            assert ("delta" in row) == (v != "UPRO") and row["max_drawdown"] <= 0


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    mine = [r for r in rows if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in mine if r["study"] == META["slug"]) == META["n_trials"] == 24
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"]
    t = SUMMARY["trials"]
    assert t["registered"] == t["counted"] == 24 and t["family"] == t["ledger_family"] == META["n_trials_family"]


def test_the_identities_with_the_earlier_studies_and_inside_this_one():
    ig, tol = SUMMARY["identities"], META["integrity"]
    for name in ("S_UPRO_is_017", "FINAL_UPRO_is_015"):
        for m in ("cagr", "mdd"):
            if m in ig[name]:
                assert ig[name][m]["abs_diff"] <= tol[name]["tolerance"], (name, m)
                study, key = ig[name][m]["source"].split("/results/summary.json#")
                assert ig[name][m]["cited"] == run.C15.cited(study.split("studies/")[1], key)["value"]
    assert ig["fut3_replica"]["max_abs_diff"] <= 1e-12 and ig["mtm_identity"]["max_abs_diff"] <= 1e-12 and ig["mes_weights_equal_upro"]["max_abs_diff"] == 0
    assert all(v["state_mismatch_days"] == 0 and v["positions_when_off"] == 0 for v in ig["leaps_state"].values())
    assert max(ig["cost_shift"].values()) < 1e-9


def test_the_parity_cells_are_the_legacys_and_within_is_the_registered_tolerance():
    par, tol = SUMMARY["parity"], META["legacy_parity"]["tolerance"]
    cells = par["cells"]
    assert par["n"] == len(cells) and par["within"] + par["outside"] + par["not_comparable"] == par["n"] and par["not_comparable"] == 0
    assert (par["within"], par["outside"]) == (sum(c["within"] is True for c in cells), sum(c["within"] is False for c in cells))
    for c in cells:
        assert c["tolerance"] in tol.values(), c
        assert c["within"] == (abs(c["rebuilt"] - c["post"]) <= c["tolerance"] + 1e-9), c
    assert par["window_end"] == "2026-11-20"
    with open(STUDY / "results/parity.csv", newline="") as fh:
        assert len(list(csv.DictReader(fh))) == len(cells)


def test_the_cited_numbers_are_read_from_the_other_studies():
    for k, d in SUMMARY["cited"].items():
        for kk, v in d.items():
            study, key = v["source"].split("/results/summary.json#")
            assert v["value"] == run.C15.cited(study.split("studies/")[1], key)["value"], (k, kk)


def test_the_fidelity_and_the_capital_are_reported_for_every_configuration_and_size():
    assert set(SUMMARY["fidelity"]) == set(run.LEAPS) and all(v["pricing_error"]["n"] > 5 for v in SUMMARY["fidelity"].values())
    sizes = [int(r["size"]) for r in SUMMARY["practical"]["mes"]["rows"]]
    assert sizes == META["bars"]["h5"]["grid"] == [int(r["size"]) for r in SUMMARY["practical"]["leaps"]["rows"]]
    assert SUMMARY["costs"]["years_bar"] == [2010, 2026] and set(SUMMARY["leaps_stats"]["S|REAL_O"]) == {f"{c}@{k}" for c in run.LEAPS for k in ("REAL", "BS")}


def test_the_tables_and_figures_are_written():
    text = (STUDY / "results/tables.md").read_text()
    for t in run.TABLES:
        assert f"<!-- {t.__name__} -->" in text
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000, f
    assert "NaN" not in (STUDY / "results/summary.json").read_text()
