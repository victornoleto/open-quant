"""The committed results back the report: bars recomputed from meta.yaml, the verdicts (three of them failures, kept as run), the ledger, the identities with studies return-stacking/004 and portfolio/000, the
parity, the cited numbers and the figures."""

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
FIGURES = ("fig01-growth-slice", "fig02-attribution", "fig03-drawdowns", "fig04-crises", "fig05-gates", "fig06-diversifier", "fig07-relative")
VERDICTS = {"H1": True, "H2": False, "H3": False, "H4": True, "H5": True, "H6": True, "H7": False, "H8": True, "H9": True, "H10": True, "H11": True, "H12": True}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS
    assert run.hypotheses(SUMMARY) == SUMMARY["hypotheses"]


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"mismatch_days_max": 0, "cuts_pass_min": 20} and b["h2"]["cost_identity_tol"] == 1e-9 and b["h2"]["first_new_asset_day"] == {0: 1, 1: 2, 2: 3}
    assert b["h3"]["ief_full_fails"] is True and b["h4"]["cagr_cost_min"] == 0.003 and b["h5"]["time_on_range"] == [0.7, 0.8]
    assert b["h6"]["share_no_exit_min"] == 0.5 and b["h7"]["diff_min_slow"] == 0.3 and b["h8"] == {"required_passed": 4, "failing": "dsr"}
    assert b["h9"]["required_passed_max"] == 3 and b["h10"] == {"required_passed_max": 3, "p_max": 0.95} and b["h11"]["p_min"] == 0.95 and b["h12"]["spa_p_min"] == 0.05
    assert META["n_trials"] == 30 and META["n_trials_family"] == 1068415 and META["family"] == "leveraged-sleeve-signal"


def test_each_verdict_is_the_bar_applied_to_its_own_numbers():
    h, b = SUMMARY["hypotheses"], META["bars"]
    assert h["H1"]["mismatch_days"] <= b["h1"]["mismatch_days_max"] and h["H1"]["cuts_passed"] == 20
    assert h["H2"]["lags_ok"] and h["H2"]["cost_max_abs_dev"] > b["h2"]["cost_identity_tol"] and h["H2"]["tax_abs_diff"] <= b["h2"]["tax_identity_tol"]
    assert h["H3"]["spy"] and h["H3"]["upro"] and h["H3"]["ief_full_passes"] and h["H3"]["ief_2004_passes"]
    assert h["H4"]["switches_price"] > h["H4"]["switches_tr"] and h["H4"]["cagr_delta"] <= -b["h4"]["cagr_cost_min"]
    assert b["h5"]["time_on_range"][0] <= h["H5"]["time_on"] <= b["h5"]["time_on_range"][1] and h["H5"]["on_trend"] >= b["h5"]["on_trend_min"] and h["H5"]["on_whipsaw"] <= b["h5"]["whipsaw_max"]
    assert h["H6"]["share_no_exit"] == pytest.approx(h["H6"]["n_no_exit"] / h["H6"]["n"]) and h["H6"]["share_no_exit"] >= b["h6"]["share_no_exit_min"]
    assert h["H7"]["slow"]["2008"] >= b["h7"]["diff_min_slow"] and h["H7"]["fast"]["Covid"] >= b["h7"]["diff_max_fast"]        # the fast crisis that breaks the bar
    assert h["H8"]["required_passed"] == 4 and h["H8"]["required"]["dsr"] is False and all(v for k, v in h["H8"]["required"].items() if k != "dsr")
    assert all(v <= b["h9"]["required_passed_max"] for v in h["H9"]["required_passed"].values()) and h["H10"]["required_passed"] <= 3 and h["H10"]["p_cagr"] < 0.95
    assert max(h["H11"]["d4_fixed_p"].values()) >= b["h11"]["p_min"] and h["H12"]["spa_p"] >= b["h12"]["spa_p_min"]


def test_the_diversifier_compares_with_the_tat_and_with_the_sub_slice():
    for tag in ("main", "long"):
        cfg = SUMMARY["diversifier"][tag]["configs"]
        combos = {k: v for k, v in cfg.items() if "slice" in v}
        assert len(combos) == 20 and all({"p_vs_cash", "p_vs_slice_alone", "p_vs_tat"} <= set(v) for v in combos.values())
        assert all(cfg[f"D4_{w}"]["p_vs_tat"] >= 0.95 for w in (80, 70, 60, 50)) and all(cfg[f"D4_{w}"]["p_vs_tat"] != cfg[f"D4_{w}"]["p_vs_slice_alone"] for w in (80, 70, 60, 50))
    text = (STUDY / "results/tables.md").read_text()
    assert "P over the TAT alone" in text and "P over the sub-slice alone" in text


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    mine = [r for r in rows if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in mine if r["study"] == META["slug"]) == META["n_trials"] == 30
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"]
    t = SUMMARY["trials"]
    assert t["registered"] == t["counted"] == 30 and t["family"] == t["ledger_family"] == META["n_trials_family"]


def test_the_identities_with_studies_013_and_015():
    ig = SUMMARY["integrity"]["identities"]
    v = ig["vs_cited"]
    for k in ("FINAL_cagr", "FINAL_mdd", "SPY_cagr"):
        assert v[k]["abs_diff"] <= ig["tolerance"], k
    for k, d in v.items():
        study, key = d["source"].split("/results/summary.json#")
        assert d["cited"] == run.C15.cited(study.split("studies/")[1], key)["value"], k
    assert v["SLICE_IEF_cagr_1962"]["abs_diff"] > ig["tolerance"] and v["SLICE_IEF_cagr_1962"]["abs_diff"] < 2e-4        # a registered identity that fails: kept as the run found it


def test_the_parity_cells_are_the_legacys_and_within_is_the_registered_tolerance():
    par, tol = SUMMARY["parity"], META["legacy_parity"]["tolerance"]
    cells = par["cells"]
    assert par["n"] == len(cells) == 74 and par["within"] + par["outside"] == par["n"] and par["outside"] == sum(c["within"] is False for c in cells) == 3
    for c in cells:
        assert c["tolerance"] in tol.values(), c
        if c["rebuilt"] is not None:
            assert c["within"] == (abs(c["rebuilt"] - c["post"]) <= c["tolerance"] + 1e-9), c
    with open(STUDY / "results/parity.csv", newline="") as fh:
        assert len(list(csv.DictReader(fh))) == len(cells)


def test_the_cited_numbers_are_read_from_the_other_studies():
    for k, d in SUMMARY["cited"].items():
        for kk, v in d.items():
            study, key = v["source"].split("/results/summary.json#")
            assert v["value"] == run.C15.cited(study.split("studies/")[1], key)["value"], (k, kk)


def test_the_tables_and_figures_are_written():
    text = (STUDY / "results/tables.md").read_text()
    for t in run.TABLES:
        assert f"<!-- {t.__name__} -->" in text
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000, f
    assert "NaN" not in (STUDY / "results/summary.json").read_text()
