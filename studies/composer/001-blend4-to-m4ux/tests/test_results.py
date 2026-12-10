"""The committed results back the report: the registered bars, the verdicts recomputed from the written results, the n of the
trial family, the key numbers, the figures and the content policy (the four trees appear only by store id; no name or rule).
Offline: it reads results/ and meta.yaml, never the market database."""

import base64
import csv
import json
import re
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
TRIALS = pd.read_csv(STUDY / "results/trials.csv")
CANDS = pd.read_csv(STUDY / "results/candidates.csv")
FIGURES = ("fig01-equity", "fig02-drawdown", "fig03-candidates", "fig04-frontier", "fig05-defense-eras", "fig06-m4ux-variants",
           "fig07-perturbation", "fig08-synthetic", "fig09-relative-qqq")
VERDICTS = {"H1": True, "H2": False, "H3": True, "H4": True, "H5": True, "H6": True, "H7": True, "H8": True, "H9": True, "H10": True,
            "H11": False}
ABS = 0.005


def records(df: pd.DataFrame) -> list[dict]:
    out = df.astype(object).where(df.notna(), None).to_dict("records")
    for r in out:
        r["param"] = str(r["param"])
    return out


def test_verdicts_match_summary_and_the_registered_bars():
    s = SUMMARY
    got = C.verdicts(records(TRIALS), records(CANDS), s["gates"]["M4UX"]["passed_required"], s["perturbation"], s["synthetic"], META["bars"])
    assert {h: v["pass"] for h, v in got.items()} == s["verdicts"] == VERDICTS
    assert {h: v["pass"] for h, v in s["hypotheses"].items()} == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert SUMMARY["bars"] == json.loads(json.dumps(b))
    assert b["h2"] == {"accepted_max": 0, "families": ["F1", "F2", "F3", "F4", "F5", "F6", "F7"], "version": "l"}
    assert b["h3"] == {"dd_deeper_tolerance": 0.005, "lambdas": 7, "sharpe_range_max": 0.05}
    assert b["h9"] == {"max_passed_required": 4}
    assert b["h11"] == {"block": 20, "length": 2520, "p_min": 0.5, "paths": 200, "scheme": "moving", "seed": 0}
    assert META["protocol"]["bootstrap"]["resamples"] == 2000


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 242 == SUMMARY["n_trials"] == len(TRIALS) and META["family"] == SUMMARY["family"] == "composer-catalog-decay"
    assert META["seed"] == SUMMARY["seed"] == 0 and META["costs"] == {"base_bps": 5, "stress": [2, 3]}
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert rows == 45 and trials.family_n("composer-catalog-decay", rows=rows) == 2941 == SUMMARY["dsr"]["n_family"]
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["family"] == "composer-catalog-decay" and r["study"] == META["slug"]]
    assert len(mine) == 1 and mine[0]["n_configs"] == "242"
    assert SUMMARY["family_n"] == {"family_snapshot": 2941, "program_snapshot": SUMMARY["dsr"]["n_program"], "this_study": 242}
    assert SUMMARY["gates"]["M4UX"]["gates"]["dsr"]["n_trials_family"] == 2941 and SUMMARY["counts"]["families"] == {
        "F1": 48, "F2": 20, "F3": 26, "F4": 12, "F5": 28, "F6": 26, "F7": 56, "F8": 26}


def test_meta_has_a_single_commit_the_pre_registration():
    try:
        out = subprocess.run(["git", "log", "--format=%s", "--", "meta.yaml"], cwd=STUDY, capture_output=True, text=True, check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    assert [x for x in out if x] == ["docs(studies): composer/001 pre-registration (hypotheses, bars, 242 configurations, trial family) before the first run"]


def test_the_configurations_are_the_242_registered_ones_once_each():
    assert TRIALS["key"].is_unique and sorted(TRIALS["key"]) == sorted(c.key for c in C.configs())
    assert TRIALS["family"].value_counts().to_dict() == SUMMARY["counts"]["families"]
    assert len(CANDS) == SUMMARY["counts"]["candidates"] and sum(SUMMARY["counts"]["verdicts_all"].values()) == len(CANDS)
    assert set(CANDS["verdict"]) <= {"rejected", "accepted", "inconclusive", "risk choice"}
    ref = TRIALS.set_index("key").loc[C.REF["l"]]
    assert ref["dsh"] == 0 and ref["ddd"] == 0 and ref["bs_p_accept"] == 0


def test_the_reference_numbers_are_locked():
    r = SUMMARY["references"]
    assert r["M4"]["cagr_ir"] == pytest.approx(0.189, abs=ABS) and r["M4"]["sh_ir"] == pytest.approx(1.010, abs=ABS) and r["M4"]["dd_ir"] == pytest.approx(-0.193, abs=ABS)
    assert r["M4X"]["cagr_ir"] == pytest.approx(0.330, abs=ABS) and r["M4X"]["sh_ir"] == pytest.approx(1.015, abs=ABS) and r["M4X"]["dd_ir"] == pytest.approx(-0.340, abs=ABS)
    assert r["M4UX"]["cagr_ir"] == pytest.approx(0.348, abs=ABS) and r["M4UX"]["sh_ir"] == pytest.approx(1.065, abs=ABS)
    assert r["M4UX"]["long_sh_ir"] == pytest.approx(0.871, abs=ABS) and r["M4UX"]["q_bear22"] == pytest.approx(-0.038, abs=ABS)
    assert r["CONST"]["sh_ir"] == pytest.approx(0.749, abs=ABS) and r["CONST"]["dd_ir"] == pytest.approx(-0.534, abs=ABS)
    assert r["M4X"]["exposure"] == pytest.approx(1.507, abs=ABS) and SUMMARY["benchmarks"]["QQQ"]["sh_ir"] == pytest.approx(0.82, abs=0.01)


def test_the_optimization_numbers_are_locked():
    c = SUMMARY["counts"]["verdicts_l_F1_F7"]
    assert c == {"accepted": 1, "inconclusive": 3, "rejected": 53, "risk choice": 11}
    assert SUMMARY["hypotheses"]["H2"]["measured"]["accepted"] == ["F2|partial|QLD->TQQQ only|l"]
    assert SUMMARY["hypotheses"]["H3"]["measured"]["sharpe_range"] == pytest.approx(0.006, abs=0.002)
    w = SUMMARY["hypotheses"]["H4"]["measured"]
    assert w["R2"] == pytest.approx(-0.119, abs=ABS) and w["R2"] == min(w.values())
    assert SUMMARY["best_gain"]["l"]["key"] == "F5|without|R1|l" and SUMMARY["best_gain"]["l"]["dsh"] == pytest.approx(0.067, abs=ABS)
    assert SUMMARY["best_gain"]["l"]["dsr_p_at_n_family"] > 0.05


def test_the_gates_and_the_robustness_numbers_are_locked():
    g = SUMMARY["gates"]["M4UX"]
    assert g["passed_required"] == 3 and g["passes"] == {"pbo": False, "dsr": False, "walk_forward": True, "bootstrap": True,
                                                           "cost_stress": True, "oos_block": False, "forward_stress": False}
    assert SUMMARY["dsr"]["p_family"] == pytest.approx(0.195, abs=0.01) and SUMMARY["dsr"]["p_study_only_n242"] == pytest.approx(0.057, abs=0.01)
    p, a, s = SUMMARY["perturbation"], SUMMARY["ablation"], SUMMARY["synthetic"]
    assert p["n"] == 200 and p["share_ge"] == 0.0 and p["median_delta"] == pytest.approx(-0.105, abs=0.01) and p["grid_n"] == 70
    assert p["original_sharpe"] == pytest.approx(p["m4ux_sharpe_from_the_four_trees"], abs=1e-9)
    assert a["branches"] == 19 and a["dead"] == 0 and a["largest_abs_delta"] == pytest.approx(0.070, abs=0.005)
    assert s["paths"] == 200 and s["length"] == 2520 and s["p_m4ux_gt_m4x"] == pytest.approx(0.455, abs=0.03)
    assert s["p_m4x_gt_m4"] > 0.9 and s["p_m4ux_gt_qqq"] < 0.3 and len(s["finalists"]) == 6 and set(SUMMARY["finalists"]) == set(s["finalists"])
    rob = pd.read_csv(STUDY / "results/robustness.csv")
    base = rob[(rob["case"] == "base")].set_index("strategy")
    assert base.loc["M4UX", "sh_ir"] == pytest.approx(SUMMARY["references"]["M4UX"]["sh_ir"], abs=1e-6)
    late = rob[rob["case"] == "one session late (D+1)"].set_index("strategy")["sh_ir"]
    assert (late < base["sh_ir"]).all() and len(rob) == 3 * 17 + 12 and set(rob["strategy"]) == {"M4", "M4X", "M4UX", "QQQ"}


def test_the_figures_the_tables_and_the_parity_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000
    for f in ("trials.csv", "candidates.csv", "frontier.csv", "defense_eras.csv", "m4ux_variants.csv", "robustness.csv", "perturbation.csv",
              "ablation.csv", "synthetic.csv", "parity.csv", "tables.md", "summary.json"):
        assert (STUDY / "results" / f).exists()
    assert (STUDY / "results/tables.md").read_text() == run.tables(SUMMARY)
    assert len(pd.read_csv(STUDY / "results/parity.csv")) == len(run.parity(SUMMARY))


def test_no_rule_name_or_text_is_written_anywhere():
    """The content policy of the meta: store ids, our own assembly and our own statistics only."""
    banned = [base64.b64decode(x).decode().lower() for x in ("UG9wIEJvdA==", "QmVhdCBUaGUgTWFya2V0", "U2ltcGxlIFMmUA==", "RlRMVA==",
                                                             "QW50aS1jaG9w", "UUxEIEZvciBUaGUgTG9uZyBUZXJt")]
    files = [p for d in ("results", "src", "tests") for p in (STUDY / d).glob("*") if p.suffix in (".csv", ".md", ".json", ".py")]
    files += [STUDY / "meta.yaml"] + ([STUDY / "REPORT.md"] if (STUDY / "REPORT.md").exists() else [])
    for path in files:
        text = path.read_text().lower()
        assert not [b for b in banned if b in text], path.name
    forbidden = re.compile(r"^(name|tree|description|author|title)$", re.I)
    for path in (STUDY / "results").glob("*.csv"):
        assert not [c for c in pd.read_csv(path, nrows=0).columns if forbidden.match(c)], path.name
    ablation, grid = pd.read_csv(STUDY / "results/ablation.csv"), pd.read_csv(STUDY / "results/perturbation.csv")
    assert ablation["branch"].str.fullmatch(r"branch \d+").all()                    # a branch is an index, never its path or its parameters
    assert grid["label"].str.fullmatch(r"(sample|grid) \d+").all()
    for path in (STUDY / "results").glob("*"):
        assert not re.search(r"window-days|rhs-val|lhs-val|->\s*(else|\d)", path.read_text()) or path.name in ("tables.md", "trials.csv", "candidates.csv"), path.name
