"""The committed results back the report: the registered bars, the verdicts recomputed from the written results, the n of the trial family, the identities, the
key numbers, the figures and the tables. Offline: it reads results/ and meta.yaml, never the market database."""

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
FIGURES = ("fig01-post-parity", "fig02-paths-brl", "fig03-cost-decomposition", "fig04-entry-dates", "fig05-dca")
VERDICTS = {"H1": True, "H2": True, "H3": False, "H4": False, "H5": True, "H6": True, "H7": True}
ABS = 0.0005


def test_verdicts_are_recomputed_from_the_written_results_and_match_the_summary():
    got = C.verdicts(SUMMARY)
    assert {h: v["pass"] for h, v in got.items()} == SUMMARY["verdicts"] == VERDICTS
    assert {h: v["pass"] for h, v in SUMMARY["hypotheses"].items()} == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert SUMMARY["bars"] == json.loads(json.dumps(b))
    assert b["h1"] == {"voo_price_below_ivvb11": True, "tr_gap_min_points": 5.0} and b["h2"] == {"gap_min": 0.0015, "share_of_entry_dates_min": 0.70}
    assert b["h3"] == {"abs_gap_max": 0.0025} and b["h4"] == {"gap_max": 0.0, "below": "IBKR_VOO"} and b["h5"] == {"retention_over": "spread_plus_iof"}
    assert b["h6"] == {"cspx_gap_min": 0.0, "voo_paths_lower_than_lump": True} and b["h7"] == {"max_passed_required": 4}


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 8 == SUMMARY["n_trials"] and META["family"] == SUMMARY["family"] == "brazil-access-path"
    assert META["seed"] == SUMMARY["seed"] == 0 and META["costs"]["stress"] == [2, 3]
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert rows == 65 and trials.family_n("brazil-access-path", rows=rows) == 8 == SUMMARY["dsr"]["n_family"]
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["family"] == "brazil-access-path" and r["study"] == META["slug"]]
    assert len(mine) == 1 and mine[0]["n_configs"] == "8"
    assert SUMMARY["family_n"] == {"family_snapshot": 8, "program_snapshot": SUMMARY["dsr"]["n_program"], "this_study": 8}
    assert SUMMARY["gates"]["IBKR_CSPX"]["gates"]["dsr"]["n_trials_family"] == 8 and SUMMARY["gates"]["IBKR_CSPX"]["gates"]["pbo"]["n_configs"] == 8
    assert SUMMARY["power"]["p_pass"] == 0.001


def test_meta_has_a_single_commit_the_pre_registration():
    try:
        out = subprocess.run(["git", "log", "--format=%s", "--", "meta.yaml"], cwd=STUDY, capture_output=True, text=True, check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    assert [x for x in out if x] == ["docs(studies): brazil/001 pre-registration (hypotheses, bars, 8 access-path trials, new family) before the first run"]


def test_the_eight_trials_are_four_paths_in_two_ways_to_enter():
    assert sorted(SUMMARY["main"]) == ["dca", "lump"] and sorted(SUMMARY["main"]["lump"]) == sorted(SUMMARY["main"]["dca"]) == sorted(C.ORDER)
    assert SUMMARY["main"]["lump"]["B3_IVVB11"]["paid_in"] == 10_000 and SUMMARY["main"]["dca"]["B3_IVVB11"]["paid_in"] == 10_000 + 151 * 1_000
    assert SUMMARY["entry_dates"]["count"] == 91 and SUMMARY["data"]["contributions"] == 151


def test_the_identities_hold_inside_the_registered_tolerances():
    i, tol = SUMMARY["identities"], SUMMARY["identities"]["tolerance"]
    assert tol == {"i": 1e-9, "ii": 1e-3, "iii": 1e-12}
    assert i["i_b3_no_cost_no_tax"]["gap"] <= tol["i"] and i["ii_voo_no_cost_no_tax_vs_adjusted_close"]["gap"] <= tol["ii"]
    assert i["iii_one_contribution_on_the_first_session"]["gap"] <= tol["iii"]


def test_the_headline_numbers_are_locked():
    lump, dca = SUMMARY["main"]["lump"], SUMMARY["main"]["dca"]
    assert [lump[p]["irr"] for p in C.ORDER] == pytest.approx([0.1956, 0.1967, 0.1991, 0.2015], abs=ABS)
    assert [dca[p]["irr"] for p in C.ORDER] == pytest.approx([0.1782, 0.1773, 0.1805, 0.1830], abs=ABS)
    assert [round(lump[p]["final"]) for p in C.ORDER] == pytest.approx([93_675, 94_794, 97_146, 99_635], abs=5)
    post = SUMMARY["post"]
    assert (post["price_only"]["VOO"], post["price_only"]["IVVB11"], post["total_return"]["VOO"]) == pytest.approx((28_966, 30_922, 32_869), abs=5)
    assert post["arithmetic"]["voo"]["final"] == pytest.approx(30_250, abs=1) and post["arithmetic"]["ivvb11"]["final"] == pytest.approx(30_809, abs=1)
    assert [SUMMARY["entry_dates"]["share_above"][p] for p in C.FOREIGN] == pytest.approx([0.264, 0.879, 1.0], abs=0.005)
    d = SUMMARY["decomposition"]
    assert (d["IBKR_VOO"]["retention"], d["IBKR_VOO"]["spread"] + d["IBKR_VOO"]["iof"]) == pytest.approx((6_671, 1_427), abs=5)
    assert d["IBKR_CSPX"]["retention"] == 0.0


def test_the_gates_are_locked():
    g = SUMMARY["gates"]
    assert {n: g[n]["passed_required"] for n in C.FOREIGN} == {"INTER_VOO": 1, "IBKR_VOO": 2, "IBKR_CSPX": 2}
    assert g["IBKR_CSPX"]["passes"] == {"pbo": True, "dsr": False, "walk_forward": False, "bootstrap": False, "cost_stress": True, "oos_block": False, "forward_stress": False}


def test_the_registered_excess_curve_drifts_down_with_the_daily_noise_and_the_ratio_curve_does_not():
    g = SUMMARY["gates"]
    assert {n: g[n]["gates"]["walk_forward"]["positive_windows"] for n in C.FOREIGN} == {"INTER_VOO": 1, "IBKR_VOO": 2, "IBKR_CSPX": 0}
    assert {n: g[n]["ratio_walk_forward"]["positive_windows"] for n in C.FOREIGN} == {"INTER_VOO": 6, "IBKR_VOO": 7, "IBKR_CSPX": 6}
    for n in C.FOREIGN:
        d = g[n]["daily_difference"]
        assert d["std"] > 0.009 and d["drift_of_the_cumprod_per_day"] == pytest.approx(-d["std"] ** 2 / 2, rel=0.01) and d["days"] == 3145
        assert d["mean"] + d["drift_of_the_cumprod_per_day"] < 0


def test_the_gaps_move_with_the_end_date_but_keep_their_order():
    e = SUMMARY["end_dates"]
    assert e["n"] == 13 and e["last"] == "2026-11-06"
    lo, hi = e["gap_min"], e["gap_max"]
    assert hi["INTER_VOO"] < lo["IBKR_VOO"] and lo["INTER_VOO"] < lo["IBKR_VOO"] < lo["IBKR_CSPX"] and hi["INTER_VOO"] < hi["IBKR_VOO"] < hi["IBKR_CSPX"] and min(lo.values()) > 0
    assert [lo[p] for p in C.FOREIGN] == pytest.approx([0.0008, 0.0032, 0.0051], abs=0.0005) and [hi[p] for p in C.FOREIGN] == pytest.approx([0.0029, 0.0053, 0.0071], abs=0.0005)


def test_the_robustness_has_the_registered_cases():
    rob = pd.read_csv(STUDY / "results/robustness.csv")
    assert len(rob) == len(SUMMARY["robustness"]) == 25
    cases = set(rob["case"])
    assert {"cost x2", "cost x3", "one more session of delay (t+2)", "whole shares", "dearer cheap channel (spread 0.8%)"} <= cases
    x = rob[rob["path"] == "IBKR_VOO"].set_index("case")["gap"]
    assert x["cost x3"] < x["cost x2"] < 0.0035 and (rob["path"].isin(C.FOREIGN)).all()


def test_the_figures_the_tables_and_the_csvs_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000
    for f in ("paths.csv", "post_parity.csv", "decomposition.csv", "entry_dates.csv", "robustness.csv", "tables.md", "summary.json"):
        assert (STUDY / "results" / f).exists()
    assert (STUDY / "results/tables.md").read_text() == run.tables(SUMMARY)
    assert len(pd.read_csv(STUDY / "results/entry_dates.csv")) == 91 and len(pd.read_csv(STUDY / "results/paths.csv")) == 8 + 4

