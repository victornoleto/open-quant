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
FIGURES = ("fig01-sleeve-brl-usd", "fig02-bucket-c", "fig03-fixed-income-choice", "fig04-curves", "fig05-telltale")
VERDICTS = {"H1": True, "H2": True, "H3": True, "H4": True, "H5": True, "H6": True}
ABS = 0.005


def cfg(key, lens="brl"):
    return CONFIGS[(CONFIGS["key"] == key) & (CONFIGS["lens"] == lens)].iloc[0]


def test_verdicts_are_recomputed_from_the_written_results_and_match_the_summary():
    got = C.verdicts(CONFIGS.to_dict("records"), SUMMARY["gates"]["passed_required"], META["bars"])
    assert {h: v["pass"] for h, v in got.items()} == SUMMARY["verdicts"] == VERDICTS
    assert {h: v["pass"] for h, v in SUMMARY["hypotheses"].items()} == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert SUMMARY["bars"] == json.loads(json.dumps(b))
    assert b["h1"] == {"core_dd_gap_min": 0.10, "base_dd_gap_min": 0.0, "lens": "reais against dollars, S|0.0 and S|0.3, main window"}
    assert b["h2"] == {"delta_irr_min": 0.03, "abs_delta_dd_max": 0.03} and b["h3"] == {"c": [0.2, 0.4], "irr_tol": 0.003, "dd_tol": 0.01}
    assert b["h4"] == {"c": 0.4, "dd_deeper_min": 0.05, "irr_lower_min": 0.005, "dd_deeper_than_c02": True, "bonds": ["IEF", "ZROZ"]}
    assert b["h5"] == {"c_max": 0.5, "strictly_irr_down": True, "strictly_dd_shallower": True, "cost_per_10pp_range": [0.010, 0.025], "dd_removed_per_10pp_min": 0.02}
    assert b["h6"] == {"max_passed_required": 4}


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 62 == SUMMARY["n_trials"] and META["family"] == SUMMARY["family"] == "composer-catalog-decay"
    assert META["seed"] == SUMMARY["seed"] == 0 and META["costs"]["base_bps"] == 5 and META["costs"]["stress"] == [2, 3]
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert rows == 64 and trials.family_n("composer-catalog-decay", rows=rows) == 3021 == SUMMARY["dsr"]["n_family"]
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["family"] == "composer-catalog-decay" and r["study"] == META["slug"]]
    assert len(mine) == 1 and mine[0]["n_configs"] == "62"
    assert SUMMARY["family_n"] == {"family_snapshot": 3021, "program_snapshot": SUMMARY["dsr"]["n_program"], "this_study": 62}
    assert SUMMARY["gates"]["gates"]["dsr"]["n_trials_family"] == 3021 and SUMMARY["gates"]["gates"]["pbo"]["n_configs"] == 62


def test_meta_has_a_single_commit_the_pre_registration():
    try:
        out = subprocess.run(["git", "log", "--format=%s", "--", "meta.yaml"], cwd=STUDY, capture_output=True, text=True, check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    assert [x for x in out if x] == ["docs(studies): brazil/000 pre-registration (hypotheses, bars, 62 configurations, trial family) before the first run"]


def test_the_configurations_are_the_62_registered_ones_once_each_and_the_sweep_also_in_dollars():
    assert len(CONFIGS) == 73 and CONFIGS["lens"].value_counts().to_dict() == {"brl": 62, "usd": 11}
    brl = CONFIGS[CONFIGS["lens"] == "brl"]
    assert sorted(brl["key"]) == sorted(c.key for c in C.configs()) and brl["family"].value_counts().to_dict() == {"C": 30, "F": 20, "S": 11, "P002": 1}
    assert sorted(CONFIGS[CONFIGS["lens"] == "usd"]["key"]) == sorted(c.key for c in C.configs() if c.family == "S")


def test_the_three_identities_hold_inside_the_registered_tolerances():
    i, tol = SUMMARY["identities"], SUMMARY["identities"]["tolerance"]
    assert tol == {"i": 1e-6, "ii": 1e-9, "iii": 1e-9}
    assert i["i_tax_in_reais_vs_fx"]["tax_realized"] < tol["i"] and i["i_tax_in_reais_vs_fx"]["equity_final"] < tol["i"]
    assert i["ii_portfolio_002_irr"]["gap"] < tol["ii"] and i["iii_all_in_ima_b_5"]["gap"] < tol["iii"]


def test_the_headline_numbers_are_locked():
    a, b, c = cfg("S|0.0"), cfg("S|0.3"), cfg("S|1.0")
    assert (a["irr"], b["irr"], c["irr"]) == pytest.approx((0.217, 0.296, 0.470), abs=ABS)
    assert (a["sharpe"], b["sharpe"], c["sharpe"]) == pytest.approx((0.498, 0.738, 0.948), abs=ABS)
    assert (a["max_dd"], b["max_dd"], c["max_dd"]) == pytest.approx((-0.280, -0.257, -0.442), abs=ABS)
    assert (cfg("S|0.0", "usd")["max_dd"], cfg("S|0.3", "usd")["max_dd"]) == pytest.approx((-0.470, -0.319), abs=ABS)
    f = cfg("F|IMA-B 5|0.2")
    assert (f["irr"], f["max_dd"]) == pytest.approx((0.274, -0.220), abs=ABS) and (cfg("F|IEF|0.4")["max_dd"], cfg("F|ZROZ|0.4")["max_dd"]) == pytest.approx((-0.280, -0.320), abs=ABS)
    assert cfg("C|IMA-B 5|1.0")["irr"] == pytest.approx(0.107, abs=ABS)
    h = SUMMARY["hypotheses"]
    assert h["H5"]["measured"]["cost_per_10pp"] == pytest.approx(0.018, abs=0.002) and h["H5"]["measured"]["dd_removed_per_10pp"] == pytest.approx(0.025, abs=0.002)


def test_the_gates_are_locked():
    g = SUMMARY["gates"]
    assert g["key"] == "F|IMA-B 5|0.2" and g["passed_required"] == 4
    assert g["passes"] == {"pbo": True, "dsr": False, "walk_forward": True, "bootstrap": True, "cost_stress": True, "oos_block": False, "forward_stress": False}
    assert SUMMARY["dsr"]["p_family"] == pytest.approx(0.461, abs=0.01) and SUMMARY["dsr"]["p_study_only_n62"] == pytest.approx(0.096, abs=0.01)
    assert SUMMARY["power"]["p_pass"] == 0.0


def test_the_robustness_and_the_windows_have_the_registered_shape():
    rob = pd.read_csv(STUDY / "results/robustness.csv")
    assert len(rob) == 3 * 5 + 4 and set(rob["case"]) == {"base", "cost x2", "cost x3", "one session late (D+1)", "same close", "ETF fee off the index"}
    b = rob[rob["key"] == "S|0.3"].set_index("case")["irr"]
    assert b["cost x3"] < b["cost x2"] < b["base"] and b["one session late (D+1)"] < b["base"]
    assert len(pd.read_csv(STUDY / "results/starts.csv")) == 12 and len(pd.read_csv(STUDY / "results/windows.csv")) == 22 + 3 and len(pd.read_csv(STUDY / "results/references.csv")) == 5


def test_the_figures_the_tables_and_the_parity_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000
    for f in ("configs.csv", "sleeve_sweep.csv", "fixed_income.csv", "bucket_c.csv", "references.csv", "starts.csv", "windows.csv", "robustness.csv", "parity.csv", "tables.md", "summary.json"):
        assert (STUDY / "results" / f).exists()
    assert (STUDY / "results/tables.md").read_text() == run.tables(SUMMARY)
    assert len(pd.read_csv(STUDY / "results/parity.csv")) == len(SUMMARY["parity"]) > 100


def test_no_rule_name_or_text_is_written_anywhere():
    """The content policy of the meta: the sleeve is only the M4UX of composer/001; no tree, rule name, author or parameter."""
    banned = [base64.b64decode(x).decode().lower() for x in ("UG9wIEJvdA==", "QmVhdCBUaGUgTWFya2V0", "U2ltcGxlIFMmUA==", "RlRMVA==", "QW50aS1jaG9w",
                                                             "UUxEIEZvciBUaGUgTG9uZyBUZXJt")]
    files = [p for d in ("results", "src", "tests") for p in (STUDY / d).glob("*") if p.suffix in (".csv", ".md", ".json", ".py")]
    files += [STUDY / "meta.yaml"] + ([STUDY / "REPORT.md"] if (STUDY / "REPORT.md").exists() else [])
    for path in files:
        text = path.read_text().lower()
        assert not [b for b in banned if b in text], path.name
