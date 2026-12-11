"""The committed results back the report: the registered bars, the verdicts recomputed from the written results, the n of the trial family, the identities,
the key numbers, the figures and the tables. Offline: it reads results/ and meta.yaml, never the market database."""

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
FIGURES = ("fig01-post-parity", "fig02-annual-returns", "fig03-relative-equity", "fig04-loss-share-by-weight", "fig05-ten-year-ratio", "fig06-rolling-correlation")
VERDICTS = {"H1": True, "H2": False, "H3": False, "H4": True, "H5": False, "H6": True, "H7": True}
ABS = 0.0005


def test_verdicts_are_recomputed_from_the_written_results_and_match_the_summary():
    got = C.verdicts(SUMMARY["parts"])
    assert {h: v["pass"] for h, v in got.items()} == SUMMARY["verdicts"] == VERDICTS
    assert {h: v["pass"] for h, v in SUMMARY["hypotheses"].items()} == VERDICTS


def test_the_parts_are_the_numbers_of_the_blocks():
    p = SUMMARY["parts"]
    for k, v in SUMMARY["post"]["portfolios"].items():
        assert p["parity"][k] == {"cagr": v["rebuilt"]["cagr"], "max_dd": v["rebuilt"]["max_dd"]}
    g = SUMMARY["grid"]
    assert p["neg5_mix"] == g["VTISIM_20"]["usd"]["neg"]["5"] and p["neg5_us"] == g["VTISIM_0"]["usd"]["neg"]["5"]
    assert p["p_gt1"] == SUMMARY["relative"]["VTISIM_20"]["telltale"]["10"]["p_gt1"]
    assert p["corr_usd"] == SUMMARY["correlation"]["usd"] and p["corr_brl"] == SUMMARY["correlation"]["brl"]
    assert p["cagr_gap_2015"] == SUMMARY["since_2015"]["VTISIM"]["gap_80_20"] and p["passed_required"] == SUMMARY["gates"]["VTISIM"]["passed_required"]
    assert p["video"]["neg5_mix"] == SUMMARY["video"]["neg5"]["0.2"] and p["video"]["min_weight"] == SUMMARY["video"]["min_weight"]


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert SUMMARY["bars"] == json.loads(json.dumps(b))
    assert b["h1"] == {"cagr_abs_max": 0.0030, "max_dd_abs_max": 0.030} and b["h2"] == {"neg5_share_low": 0.0266, "neg5_share_high": 0.0866, "min_weight_low": 0.10, "min_weight_high": 0.30}
    assert b["h3"] == {"p_gt1_min": 0.50, "horizon_years": 10} and b["h4"] == {"neg5_share_gap_max": 0.0} and b["h5"] == {"corr_gap_max": -0.20, "min_weight_reais_at_most_dollars": True}
    assert b["h6"] == {"cagr_gap_max": 0.0} and b["h7"] == {"max_passed_required": 4}


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 21 == SUMMARY["n_trials"] and META["family"] == SUMMARY["family"] == "us-vs-ex-us-equity"
    assert META["seed"] == SUMMARY["seed"] == 0 and META["costs"]["stress"] == [2, 3]
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert rows == 66 and trials.family_n("us-vs-ex-us-equity", rows=rows) == 43 == SUMMARY["family_n"]["family_snapshot"]
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["family"] == "us-vs-ex-us-equity" and r["study"] == META["slug"]]
    assert len(mine) == 1 and mine[0]["n_configs"] == "21"
    assert SUMMARY["gates"]["VTISIM"]["detail"]["dsr"]["n_trials_family"] == 43 and SUMMARY["gates"]["VTISIM"]["detail"]["pbo"]["n_configs"] == 21
    assert SUMMARY["power"]["p_pass"] == META["power"]["p_pass_required_gates"] == 0.0


def test_meta_has_a_single_commit_the_pre_registration():
    try:
        out = subprocess.run(["git", "log", "--format=%s", "--", "meta.yaml"], cwd=STUDY, capture_output=True, text=True, check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    assert [x for x in out if x] == ["docs(studies): brazil/002 pre-registration (hypotheses, bars, 21 US/EWZ mixes, us-vs-ex-us-equity family) before the first run"]


def test_the_21_configurations_are_the_registered_grid():
    grid = SUMMARY["grid"]
    assert len(grid) == 21 and "EWZ_100" in grid and "SPYSIM_100" not in grid
    assert sorted(n for n in grid if n.startswith("VTISIM")) == sorted([f"VTISIM_{w}" for w in range(0, 100, 10)])
    assert sorted(n for n in grid if n.startswith("SPYSIM")) == sorted([f"SPYSIM_{w}" for w in range(0, 100, 10)])
    assert SUMMARY["data"]["full_rows"] == 6633 and SUMMARY["data"]["gaps_over_5_days"] == {"2001-09-17": 7}


def test_the_identities_hold_inside_the_registered_tolerances():
    i, tol = SUMMARY["identities"], SUMMARY["identities"]["tolerance"]
    assert tol == {"i": 1e-12, "ii": 1e-12, "iii": 0.0005} == META["identities"]["tolerance"]
    assert i["i_brl_ratio_equals_usd_ratio"]["gap"] <= tol["i"]
    assert i["ii_extremes"]["gap_us"] <= tol["ii"] and i["ii_extremes"]["gap_ewz"] <= tol["ii"]
    assert i["iii_ewz_vendors"]["cagr_gap"] <= tol["iii"] and i["iii_ewz_vendors"]["max_daily_gap_date"] == "2020-03-17"


def test_the_headline_numbers_are_locked():
    p = SUMMARY["post"]["portfolios"]
    assert [p[k]["rebuilt"]["cagr"] for k in ("EWZ", "US", "MIX_80_20")] == pytest.approx([0.0795, 0.0944, 0.1014], abs=ABS)
    assert [p[k]["rebuilt"]["max_dd"] for k in ("EWZ", "US", "MIX_80_20")] == pytest.approx([-0.7366, -0.5082, -0.5165], abs=ABS)
    v = SUMMARY["video"]
    assert (v["windows_5y"], v["negative_5y_mix"], v["min_weight"]) == (4076, 15, 0.3) and v["neg5"]["0.2"] == pytest.approx(0.0037, abs=ABS)
    assert v["acc"]["0.2"] == pytest.approx(9.81, abs=0.01) and v["price_only"]["neg5"]["0.2"] == pytest.approx(0.0537, abs=ABS) and v["price_only"]["min_weight"] == 0.2
    g = SUMMARY["grid"]
    assert [g[n]["usd"]["cagr"] for n in ("VTISIM_0", "VTISIM_20", "EWZ_100")] == pytest.approx([0.0828, 0.0876, 0.0601], abs=ABS)
    assert [g[n]["usd"]["neg"]["5"] for n in ("VTISIM_0", "VTISIM_20", "EWZ_100")] == pytest.approx([0.0586, 0.0020, 0.3609], abs=ABS)
    assert [g[n]["brl"]["neg"]["5"] for n in ("VTISIM_0", "VTISIM_20", "EWZ_100")] == pytest.approx([0.2107, 0.0793, 0.1070], abs=ABS)
    t = SUMMARY["relative"]["VTISIM_20"]["telltale"]
    assert (t["10"]["p_gt1"], t["10"]["n_windows"], t["10"]["independent"]) == (pytest.approx(0.3474, abs=ABS), 4113, 2.6)
    assert SUMMARY["correlation"]["usd"] == pytest.approx(0.579, abs=0.001) and SUMMARY["correlation"]["brl"] == pytest.approx(-0.022, abs=0.001)
    assert SUMMARY["since_2015"]["VTISIM"]["gap_80_20"] == pytest.approx(-0.0087, abs=ABS)


def test_the_gates_are_locked():
    g = SUMMARY["gates"]["VTISIM"]
    assert g["passed_required"] == 2 and g["passes"] == {"pbo": True, "dsr": False, "walk_forward": False, "bootstrap": False, "cost_stress": True, "oos_block": False, "forward_stress": False}
    assert g["detail"]["walk_forward"]["positive_windows"] == 4 and g["detail"]["pbo"]["pbo"] == pytest.approx(0.473, abs=0.001)
    assert SUMMARY["gates"]["SPYSIM"]["passed_required"] == 2


def test_the_robustness_has_the_registered_variants_and_the_bars_hold_across_them():
    rob = pd.read_csv(STUDY / "results/robustness.csv")
    assert len(rob) == len(SUMMARY["robustness"]) == 12 and set(rob["variant"]) == {"base", "cost_2x", "cost_3x", "d_plus_1", "monthly_rebalance", "no_rebalance"}
    assert set(rob["leg"]) == {"VTISIM", "SPYSIM"} and not rob["H3"].any() and rob["H4"].all() and rob["H6"].all()


def test_the_extension_and_the_last_days_are_recorded():
    e, d = SUMMARY["extended"], SUMMARY["last_days"]
    assert e["old_has_the_splice_date"] and e["start"] == "1994-07-05" and e["end"] == "2026-11-27"
    assert (d["from"], d["to"]) == ("2026-11-25", "2026-11-27") and d["ewz"] == pytest.approx(0.098, abs=0.001) and d["bvsp_usd"] > 0.10


def test_the_figures_the_tables_and_the_csvs_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000
    for f in ("parity.csv", "grid.csv", "windows.csv", "robustness.csv", "tables.md", "summary.json"):
        assert (STUDY / "results" / f).exists()
    assert (STUDY / "results/tables.md").read_text() == run.tables(SUMMARY)
    assert len(pd.read_csv(STUDY / "results/grid.csv")) == 42 and len(pd.read_csv(STUDY / "results/windows.csv")) == 8


def test_the_checks_added_after_the_validation_round_are_recorded():
    rb = SUMMARY["post"]["rebalance_variants"]
    assert sorted(rb) == ["Monthly", "None", "Quarterly", "Yearly"]
    assert [rb[f]["cagr"] for f in ("Yearly", "Quarterly", "Monthly", "None")] == pytest.approx([0.1014, 0.0999, 0.0987, 0.0917], abs=ABS)
    assert min(rb, key=lambda f: abs(rb[f]["cagr"] - 0.1010)) == "Yearly" and rb["None"]["best_year"] == pytest.approx(0.714, abs=0.001)
    v = SUMMARY["video"]["rebalance_variants"]
    assert (v["Monthly"]["min_weight"], v["None"]["min_weight"]) == (0.2, 0.1) and (v["Monthly"]["neg5_mix"], v["None"]["neg5_mix"]) == pytest.approx((0.0103, 0.1072), abs=ABS)
    j, g = SUMMARY["jump_effect"], SUMMARY["grid"]
    assert j["end"] == "2026-11-25" and j["gap_usd"] == pytest.approx(0.0042, abs=ABS) and j["gap_brl"] == pytest.approx(0.0044, abs=ABS)
    full_gap = g["VTISIM_20"]["usd"]["cagr"] - g["VTISIM_0"]["usd"]["cagr"]
    assert full_gap == pytest.approx(0.0048, abs=ABS) and full_gap > j["gap_usd"]
