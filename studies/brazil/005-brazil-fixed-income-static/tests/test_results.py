"""The committed results back the report: the registered bars, the verdicts recomputed from the written results, the n of
the trial family, the identities, the key numbers, the figures and the tables. Offline: it reads results/ and meta.yaml,
never the market database."""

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
FIGURES = ("fig01-real-wealth", "fig02-grid", "fig03-advantage-by-start", "fig04-advantage-vs-real-rate",
           "fig05-share-by-weight", "fig06-currency", "fig07-drawdowns")
VERDICTS = {"H1": True, "H2": True, "H3": False, "H4": True, "H5": True, "H6": True, "H7": True, "H8": True}
ABS = 0.0005
PREREG = ("docs(studies): brazil/005 pre-registration (hypotheses, bars, 115 RF x RV mixes, brazil-fixed-income-mix "
          "family) before the first run")


def test_verdicts_are_recomputed_from_the_written_results_and_match_the_summary():
    got = C.verdicts(SUMMARY["parts"])
    assert {h: v["pass"] for h, v in got.items()} == SUMMARY["verdicts"] == VERDICTS
    assert {h: v["pass"] for h, v in SUMMARY["hypotheses"].items()} == VERDICTS


def test_the_parts_are_the_numbers_of_the_blocks():
    p, g, st = SUMMARY["parts"], SUMMARY["grid"], SUMMARY["starts"]
    assert p["main"] == {"mix": g[C.HEAD]["real_cagr"], "sp": g[C.SP_ONLY]["real_cagr"]}
    assert p["share10"] == SUMMARY["shares"][C.HEAD]["10"]["share_above"]
    assert (p["early_share"], p["late_share"]) == (SUMMARY["split"]["early"]["share"], SUMMARY["split"]["late"]["share"])
    assert p["since_gap"] == st[C.SP_ONLY]["2010-01"]["real_cagr"] - st[C.HEAD]["2010-01"]["real_cagr"]
    assert p["h6"] == SUMMARY["rate"]["fit"]["IMAB5"]["before"]
    main = SUMMARY["currency"]["cells"]["1996-05"]
    assert p["h7"]["sp_locked"] == main[C.SP_ONLY]["locked"]["real_cagr"] and p["h7"]["sp_actual"] == g[C.SP_ONLY]["real_cagr"]
    assert p["passed_required"] == SUMMARY["gates"]["base"]["passed_required"]
    for name, key in (("IMAB5", C.RF_ONLY), ("SP500", C.SP_ONLY), ("MIX", C.HEAD)):
        assert p["legacy"][name]["cagr"] == SUMMARY["legacy"][key]["no_cost"]["real_cagr"]


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert SUMMARY["bars"] == json.loads(json.dumps(b, default=str))
    assert b["h1"]["cagr_abs_max"] == 0.003 and b["h1"]["max_dd_abs_max"] == 0.02 and b["h2"] == {"cagr_gap_min": -0.005}
    assert (b["h3"]["vol_ratio_max"], b["h3"]["dd_ratio_max"]) == (0.6, 0.4) and b["h4"]["share_min"] == 0.5
    assert (b["h5"]["early_share_min"], b["h5"]["late_share_max"], b["h5"]["gap_min"]) == (0.9, 0.3, 0.02)
    assert b["h6"] == {"slope_min": 0.0, "r2_min": 0.3} and b["h7"] == {"equity_drop_min": 0.01} and b["h8"] == {"max_passed_required": 4}


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 115 == SUMMARY["n_trials"] == len(SUMMARY["grid"])
    assert META["family"] == SUMMARY["family"] == "brazil-fixed-income-mix" and SUMMARY["seed"] == 0
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert rows == 82 and trials.family_n(META["family"], rows=rows) == 115 == SUMMARY["family_n"]["family_snapshot"]
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["study"] == META["slug"]]
    assert len(mine) == 1 and mine[0]["n_configs"] == "115"
    gate = SUMMARY["gates"]["base"]["detail"]
    assert gate["dsr"]["n_trials_family"] == 115 and gate["pbo"]["n_configs"] == 115
    assert SUMMARY["power"]["p_pass"] == META["power"]["p_pass_required_gates"] == 0.0


def test_meta_has_a_single_commit_the_pre_registration():
    try:
        out = subprocess.run(["git", "log", "--format=%s", "--", "meta.yaml"], cwd=STUDY, capture_output=True, text=True,
                             check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    assert [x for x in out if x] == [PREREG]


def test_the_identities_hold_inside_the_registered_tolerances():
    i = SUMMARY["identities"]
    assert i["tolerance"] == {"i": 1e-12, "ii": 1e-12, "iii": 1e-12}
    assert i["i_one_asset_equals_index"] <= 1e-12 and i["ii_brl_ratio_equals_usd_ratio"] <= 1e-12 and i["iii_zero_lag_equals_engine"] <= 1e-12


def test_the_figures_the_tables_and_the_csvs_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000
    for f in ("grid.csv", "starts.csv", "rolling.csv", "windows_10y.csv", "currency.csv", "robustness.csv", "tables.md", "summary.json"):
        assert (STUDY / "results" / f).exists()
    assert (STUDY / "results/tables.md").read_text() == run.tables(SUMMARY)
    assert len(pd.read_csv(STUDY / "results/grid.csv")) == 115 and len(pd.read_csv(STUDY / "results/robustness.csv")) == 4


def test_the_headline_numbers_are_locked():
    g = SUMMARY["grid"]
    assert [g[k]["real_cagr"] for k in (C.RF_ONLY, C.HEAD, C.SP_ONLY)] == pytest.approx([0.0801, 0.0864, 0.0882], abs=ABS)
    assert [g[k]["vol"] for k in (C.RF_ONLY, C.HEAD, C.SP_ONLY)] == pytest.approx([0.0357, 0.1070, 0.2106], abs=ABS)
    assert [g[k]["max_dd"] for k in (C.RF_ONLY, C.HEAD, C.SP_ONLY)] == pytest.approx([-0.0185, -0.1333, -0.4739], abs=ABS)
    assert [g[k]["contributions"]["irr_real"] for k in (C.HEAD, C.SP_ONLY)] == pytest.approx([0.0753, 0.0876], abs=ABS)
    p = SUMMARY["parts"]
    assert [p[k] for k in ("share10", "early_share", "late_share", "since_gap")] == pytest.approx([0.5628, 1.0, 0.1756, 0.0461], abs=ABS)
    assert p["h6"]["slope"] == pytest.approx(0.596, abs=0.001) and p["h6"]["r2"] == pytest.approx(0.509, abs=0.001)
    assert [p["h7"][k] for k in ("sp_locked", "mix_locked")] == pytest.approx([0.0642, 0.0734], abs=ABS)
    assert SUMMARY["hypotheses"]["H3"]["ratios"]["2010-01"]["dd"] == pytest.approx(0.461, abs=0.001)
    assert SUMMARY["data"]["imab_proxy"]["cdi_months"] == 68 and SUMMARY["data"]["imab_proxy"]["imac_months"] == 21
    assert [g[k]["real_max_dd"] for k in (C.RF_ONLY, C.HEAD, C.SP_ONLY)] == pytest.approx([-0.0719, -0.2129, -0.6183], abs=ABS)
    real = SUMMARY["split"]["no_proxy"]
    assert (real["n"], real["first"]) == (158, "2003-10") and real["share"] == pytest.approx(0.3165, abs=ABS)


def test_the_gates_and_the_robustness_are_locked():
    g = SUMMARY["gates"]["base"]
    assert g["passed_required"] == 1 and g["passes"] == {"pbo": True, "dsr": False, "walk_forward": False, "bootstrap": False,
                                                         "cost_stress": False, "oos_block": False, "forward_stress": False}
    assert SUMMARY["gates"]["d_plus_1"]["passed_required"] == 1
    rob = {r["variant"]: r for r in SUMMARY["robustness"]}
    assert set(rob) == {"base", "cost_2x", "cost_3x", "d_plus_1"} and all(r["H2"] and r["H4"] for r in rob.values())
    assert [rob[v]["gap"] for v in ("base", "cost_3x", "d_plus_1")] == pytest.approx([-0.0019, -0.0019, -0.0014], abs=ABS)


def test_the_site_table_is_recorded():
    site = SUMMARY["site"]
    assert site["closest"]["rule"] == "window as stated, m8" and site["closest"]["gap"] == pytest.approx(-0.0004, abs=0.0001)
    assert site["mix"]["anniversary"]["acc"] == pytest.approx(15.316, abs=0.001) and site["rules_tried"] == 33
