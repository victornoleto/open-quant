"""The committed results back the report: the registered bars, the verdicts recomputed from the written results, the n of the trial family, the identities,
the key numbers, the figures and the content policy (the sleeve is only "the M4UX of composer/001"; no rule name or text). Offline: it reads results/ and
meta.yaml, never the market database."""

import base64
import csv
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import run  # noqa: E402

C = run.C

from oq_tools.validation import trials  # noqa: E402

META = C.META
SUMMARY = json.loads((STUDY / "results/summary.json").read_text())
CONFIGS = pd.read_csv(STUDY / "results/configs.csv")
FIGURES = ("fig01-sweep", "fig02-equity", "fig03-drawdowns", "fig04-share-drift", "fig05-windows-10y", "fig06-monte-carlo", "fig07-telltale")
VERDICTS = {"H1": True, "H2": True, "H3": True, "H4": False, "H5": False, "H6": True, "H7": True, "H8": True, "H9": True, "H10": True}
ABS = 0.005


def cfg(key, panel):
    return CONFIGS[(CONFIGS["key"] == key) & (CONFIGS["panel"] == panel)].iloc[0]


def test_verdicts_are_recomputed_from_the_written_results_and_match_the_summary():
    s = SUMMARY
    win = pd.read_csv(STUDY / "results/windows_10y.csv").to_dict("records")
    mc = pd.read_csv(STUDY / "results/monte_carlo.csv")
    got = C.verdicts(CONFIGS.to_dict("records"), win, mc[mc["years"] == 10], s["risk_split"], s["bootstrap"], s["gates"]["passed_required"], META["bars"])
    assert {h: v["pass"] for h, v in got.items()} == s["verdicts"] == VERDICTS
    assert {h: v["pass"] for h, v in s["hypotheses"].items()} == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert SUMMARY["bars"] == json.loads(json.dumps(b))
    assert b["h1"] == {"delta_irr_min": 0.03, "delta_sharpe_min": 0.08, "dd_deeper_max": 0.02, "panels": ["long", "real"]}
    assert b["h4"]["p_min"] == 0.70 and b["h6"] == {"p_hist_min": 0.90, "p_no_edge_max": 0.50, "share": 0.30}
    assert b["h5"] == {"share_above": 0.60, "irr_fixed_vs_shortfall_max": 0.005, "irr_band_vs_annual_max": 0.010, "core_band_tax_ratio_min": 1.2, "core_band_irr_gain_max": 0.0}
    assert b["h9"] == {"max_passed_required": 4} and b["h10"] == {"gap_max": 0.03, "larger_than_core": True}
    assert META["bootstrap"]["acceptance"]["resamples"] == 2000 and META["monte_carlo"]["paths"] == 3000


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 18 == SUMMARY["n_trials"] and META["family"] == SUMMARY["family"] == "composer-catalog-decay"
    assert META["seed"] == SUMMARY["seed"] == 0 and META["costs"] == {"base_bps": 5, "stress": [2, 3]}
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert rows == 46 and trials.family_n("composer-catalog-decay", rows=rows) == 2959 == SUMMARY["dsr"]["n_family"]
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["family"] == "composer-catalog-decay" and r["study"] == META["slug"]]
    assert len(mine) == 1 and mine[0]["n_configs"] == "18"
    assert SUMMARY["family_n"] == {"family_snapshot": 2959, "program_snapshot": SUMMARY["dsr"]["n_program"], "this_study": 18}
    assert SUMMARY["gates"]["gates"]["dsr"]["n_trials_family"] == 2959 and SUMMARY["gates"]["gates"]["pbo"]["n_configs"] == 18


def test_meta_has_a_single_commit_the_pre_registration():
    try:
        out = subprocess.run(["git", "log", "--format=%s", "--", "meta.yaml"], cwd=STUDY, capture_output=True, text=True, check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    assert [x for x in out if x] == ["docs(studies): portfolio/002 pre-registration (hypotheses, bars, 18 configurations, trial family) before the first run"]


def test_the_configurations_are_the_18_registered_ones_once_each_on_both_panels():
    assert sorted(CONFIGS["key"].unique()) == sorted(c.key for c in C.configs()) and len(CONFIGS) == 36
    assert CONFIGS.groupby("panel").size().to_dict() == {"long": 18, "real": 18} and CONFIGS["family"].value_counts().to_dict() == {"S": 22, "R": 14}


def test_the_two_identities_hold():
    i = SUMMARY["identities"]
    assert i["i_sleeve_alone_vs_composer_001"] < 1e-9 and i["ii_core_alone_vs_buy_and_hold"] < 1e-12


def test_the_headline_numbers_are_locked():
    a, b, c = cfg("S|0.0", "long"), cfg(C.BASE, "long"), cfg("S|1.0", "long")
    assert (a["irr"], b["irr"], c["irr"]) == pytest.approx((0.147, 0.216, 0.362), abs=ABS)
    assert (a["sharpe"], b["sharpe"], c["sharpe"]) == pytest.approx((0.645, 0.825, 0.872), abs=ABS)
    assert (a["max_dd"], b["max_dd"], c["max_dd"]) == pytest.approx((-0.469, -0.384, -0.628), abs=ABS)
    a, b, c = cfg("S|0.0", "real"), cfg(C.BASE, "real"), cfg("S|1.0", "real")
    assert (a["irr"], b["irr"], c["irr"]) == pytest.approx((0.172, 0.227, 0.348), abs=ABS)
    assert (a["sharpe"], b["sharpe"], c["sharpe"]) == pytest.approx((0.793, 0.985, 1.071), abs=ABS)
    assert (a["max_dd"], b["max_dd"]) == pytest.approx((-0.343, -0.328), abs=ABS)
    assert 0.25 - 0.005 <= cfg(C.BASE, "long")["share_min"] and cfg(C.BASE, "long")["share_max"] <= 0.35 + 0.005
    h = SUMMARY["hypotheses"]
    assert h["H2"]["measured"]["best_share"] == 0.2 and h["H4"]["measured"]["p_improves"] == pytest.approx(0.626, abs=0.02)
    assert h["H5"]["measured"]["core_band_tax_ratio"] == pytest.approx(1.126, abs=0.01) and h["H5"]["measured"]["share_max_no_transfer"] > 0.9
    assert h["H6"]["measured"]["no_edge"] == pytest.approx(0.424, abs=0.03) and h["H6"]["measured"]["historical"] == pytest.approx(0.963, abs=0.02)
    assert h["H7"]["measured"]["risk_share"] == pytest.approx(0.433, abs=0.01) and h["H8"]["measured"] == {"win_share": 1.0, "windows": 29}


def test_the_gates_are_locked():
    g = SUMMARY["gates"]
    assert g["passed_required"] == 4 and g["passes"] == {"pbo": True, "dsr": False, "walk_forward": True, "bootstrap": True, "cost_stress": True, "oos_block": True,
                                                           "forward_stress": False}
    assert SUMMARY["dsr"]["p_family"] == pytest.approx(0.264, abs=0.01) and SUMMARY["dsr"]["p_study_only_n18"] == pytest.approx(0.010, abs=0.01)
    assert SUMMARY["power"]["p_pass"] == 0.001


def test_the_robustness_and_the_rolling_windows_have_the_registered_shape():
    rob = pd.read_csv(STUDY / "results/robustness.csv")
    assert len(rob) == 2 * 3 * 5 + 3 and set(rob["case"]) == {"base", "cost x2", "cost x3", "one session late (D+1)", "same close", "after the last edit"}
    b = rob[(rob["share"] == 0.3) & (rob["panel"] == "long")].set_index("case")["irr"]
    assert b["cost x3"] < b["cost x2"] < b["base"] and b["one session late (D+1)"] < b["base"]
    w = pd.read_csv(STUDY / "results/windows_10y.csv")
    assert len(w) == 29 * 6 and w["start"].nunique() == 29 and len(pd.read_csv(STUDY / "results/starts.csv")) == 16 and len(pd.read_csv(STUDY / "results/crashes.csv")) == 6
    assert len(pd.read_csv(STUDY / "results/sweep_no_tax.csv")) == 11 and len(pd.read_csv(STUDY / "results/monte_carlo.csv")) == 2 * 3 * 6


def test_the_figures_the_tables_and_the_parity_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000
    for f in ("configs.csv", "sweep.csv", "rules.csv", "starts.csv", "windows_10y.csv", "crashes.csv", "monte_carlo.csv", "robustness.csv", "sweep_no_tax.csv", "parity.csv",
              "tables.md", "summary.json"):
        assert (STUDY / "results" / f).exists()
    assert (STUDY / "results/tables.md").read_text() == run.tables(SUMMARY)
    assert len(pd.read_csv(STUDY / "results/parity.csv")) == len(SUMMARY["parity"]) > 30


def test_no_rule_name_or_text_is_written_anywhere():
    """The content policy of the meta: the sleeve is only the M4UX of composer/001; no tree, rule name, author or parameter."""
    banned = [base64.b64decode(x).decode().lower() for x in ("UG9wIEJvdA==", "QmVhdCBUaGUgTWFya2V0", "U2ltcGxlIFMmUA==", "RlRMVA==", "QW50aS1jaG9w",
                                                             "UUxEIEZvciBUaGUgTG9uZyBUZXJt")]
    files = [p for d in ("results", "src", "tests") for p in (STUDY / d).glob("*") if p.suffix in (".csv", ".md", ".json", ".py")]
    files += [STUDY / "meta.yaml"] + ([STUDY / "REPORT.md"] if (STUDY / "REPORT.md").exists() else [])
    for path in files:
        text = path.read_text().lower()
        assert not [b for b in banned if b in text], path.name
