"""The committed results back the report: bars recomputed from meta.yaml, the verdicts, the ledger, the identities with studies portfolio/000 and trend-sleeve/001 (one of them fails and is kept as run), the decision
rule, the real-fund window, the parity and the figures."""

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
FIGURES = ("fig01-growth-s2", "fig02-gain", "fig03-p", "fig04-off-sessions", "fig05-years", "fig06-gates", "fig07-relative")
VERDICTS = {f"H{i}": True for i in range(1, 10)}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS
    assert run.hypotheses(SUMMARY) == SUMMARY["hypotheses"]


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"spa_p_below": 0.05, "p_primary_min": 0.95, "p_long_min": 0.8, "mdd_worse_max": 0.03, "switches_max": 3, "required_gates": 5}
    assert b["h2"]["p_max"] == 0.95 and b["h2"]["among"] == ["KMLM", "DBMF", "RSBT"] and b["h3"] == {"s2_delta_max": 0.0, "p1_mdd_gain_min": 0.02}
    assert b["h4"]["ief_over"] == ["KMLM", "CASH"] and b["h5"]["mix_s2_delta_max"] == 0.0 and b["h6"]["delta_max"] == 0.0 and b["h7"]["top_k"] == 3
    assert b["h8"]["required_passed_max"] == 3 and b["h8"]["spa_p_min"] == 0.05 and b["h9"]["corr_max"] == 0.95
    assert META["n_trials"] == 14 and META["n_trials_family"] == 1068429 and META["family"] == "leveraged-sleeve-signal" and META["bars"]["tolerance_identity"] == 1e-6


def test_each_verdict_is_the_bar_applied_to_its_own_numbers():
    h, b = SUMMARY["hypotheses"], META["bars"]
    assert h["H1"]["swap_portfolio"] == [] and h["H1"]["swap_slice"] == []
    assert all(h["H2"]["best"][t] == "RSBT" and h["H2"]["rsbt"][t]["delta"] > 0 and h["H2"]["rsbt"][t]["p"] < b["h2"]["p_max"] for t in ("P1", "S2"))
    assert h["H3"]["s2_delta"] < 0 and h["H3"]["p1_mdd_gain"] >= b["h3"]["p1_mdd_gain_min"]
    assert h["H4"]["ann"]["IEF"] > h["H4"]["ann"]["KMLM"] and h["H4"]["ann"]["IEF"] > h["H4"]["ann"]["CASH"]
    assert h["H5"]["mix_delta"] <= 0 < h["H5"]["rsbt_delta"] and all(v < 0 for v in h["H6"]["delta"].values()) and h["H7"]["top"] > h["H7"]["total"]
    assert all(g["required_passed"] <= b["h8"]["required_passed_max"] for g in h["H8"]["gates"].values()) and all(p >= 0.05 for p in h["H8"]["spa_p"].values())
    assert h["H9"]["corr"] < b["h9"]["corr_max"] and h["H9"]["months"] > 40


def test_the_decision_keeps_ief_and_every_candidate_fails_at_least_the_spa_clause():
    d = SUMMARY["decision"]
    assert d["recommended"] == "IEF" and d["portfolio"]["swap"] == [] and d["slice_alone"]["swap"] == []
    for ctx in ("portfolio", "slice_alone"):
        assert set(d[ctx]["rows"]) == {"KMLM", "DBMF", "RSBT", "RSBT_DECAY", "IEF_KMLM"} and all("spa" in v["failed"] for v in d[ctx]["rows"].values())
        for v in d[ctx]["rows"].values():
            assert v["swap"] == (not v["failed"])


def test_the_rulers_hold_the_registered_exits_and_dbmf_is_out_of_the_long_ones():
    r = SUMMARY["rulers"]
    assert r["P1"]["window"][0] == r["S2"]["window"][0] == "1999-12-31" and r["P2"]["window"][0] == r["S1"]["window"][0] == "1987-12-31"
    assert r["P1"]["window"][1] == r["S2"]["window"][1] == r["P2"]["window"][1] == "2026-11-27"
    assert r["P1"]["exits"] == r["S2"]["exits"] == list(run.EXITS) and "DBMF" not in r["P2"]["exits"] and "DBMF" not in r["S1"]["exits"] and len(r["S1"]["exits"]) == 6
    assert SUMMARY["data"]["rsbt_first"] == "2023-02-08" and SUMMARY["data"]["calibration_from"] == "2023-02-09"


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    mine = [r for r in rows if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in mine if r["study"] == META["slug"]) == META["n_trials"] == 14
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"]
    t = SUMMARY["trials"]
    assert t["registered"] == t["counted"] == 14 and t["family"] == t["ledger_family"] == META["n_trials_family"]


def test_the_identities_with_studies_015_and_017():
    ig, tol = SUMMARY["identities"], META["integrity"]
    for name in ("FINAL_IEF_is_015", "FINAL_CASH_is_015", "FINAL_KMLM_is_015", "S2_IEF_is_017"):
        for m in ("cagr", "mdd"):
            if m in ig[name]:
                assert ig[name][m]["abs_diff"] <= tol[name]["tolerance"], (name, m)
    for v in ig.values():
        for m in ("cagr", "mdd"):
            if m in v:
                study, key = v[m]["source"].split("/results/summary.json#")
                assert v[m]["cited"] == run.C15.cited(study.split("studies/")[1], key)["value"]
    # a registered identity that fails, kept as the run found it: study trend-sleeve/001's cash exit is the simulator's uninvested CASH column (no interest); this study holds T-bills
    assert tol["S2_CASH_is_017"]["tolerance"] == 1e-6 and 1e-6 < ig["S2_CASH_is_017"]["cagr"]["abs_diff"] < 1e-2


def test_the_parity_cells_are_the_legacys_and_within_is_the_registered_tolerance():
    par, tol = SUMMARY["parity"], META["legacy_parity"]["tolerance"]
    cells = par["cells"]
    assert par["n"] == len(cells) == 108 and par["within"] + par["outside"] + par["not_comparable"] == par["n"]
    assert (par["within"], par["outside"], par["not_comparable"]) == (sum(c["within"] is True for c in cells), sum(c["within"] is False for c in cells), sum(c["within"] is None for c in cells))
    for c in cells:
        assert c["tolerance"] in tol.values(), c
        if c["rebuilt"] is not None:
            assert c["within"] == (abs(c["rebuilt"] - c["post"]) <= c["tolerance"] + 1e-9), c
        else:
            assert c["within"] is None and "RSBT" in c["note"]
    assert par["window_end"] == "2026-09-30"
    with open(STUDY / "results/parity.csv", newline="") as fh:
        assert len(list(csv.DictReader(fh))) == len(cells)


def test_the_real_fund_window_uses_the_four_real_funds_from_the_common_first_session():
    rw = SUMMARY["real_window"]
    for t in ("P1", "S2"):
        assert rw[t]["window"] == ["2023-02-08", "2026-11-27"] and {"IEF", "KMLM", "DBMF", "RSBT", "CASH", "IEF_KMLM"} == set(rw[t]["rows"]) and rw[t]["off_sessions"] > 0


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
