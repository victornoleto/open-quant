"""The committed results back the report: bars recomputed from meta.yaml, the registered rules met, REPORT tables equal to the JSON."""

import json
import sys
from pathlib import Path

import pytest
import yaml

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import run  # noqa: E402

META = yaml.safe_load((STUDY / "meta.yaml").read_text())
SUMMARY = json.loads((STUDY / "results/summary.json").read_text())
FIGURES = ("fig01-equity", "fig02-drawdowns", "fig03-cagr-vs-drawdown", "fig04-rolling-10y-cagr", "fig05-dual-by-entry",
           "fig06-walk-forward-weights")


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"]
    assert SUMMARY["verdicts"] == {"H1": True, "H2": False, "H3": False, "H4": False, "H5": True}
    bars, st = META["bars"], SUMMARY["strategies"]
    assert SUMMARY["verdicts"]["H2"] == (sum(st[n]["dual_vs_spy"]["dual"] for n in bars["h2"]["portfolios"]) >= bars["h2"]["min_count"])
    assert [n for n in bars["h2"]["portfolios"] if not st[n]["dual_vs_spy"]["dual"]] == ["L1"]    # the one that misses, on CAGR
    assert st["L1"]["dual_vs_spy"]["cagr_gap"] < 0 < st["L1"]["dual_vs_spy"]["drawdown_gap"]


def test_the_bars_are_the_registered_ones():
    assert META["bars"]["h1"] == {"portfolio": "B4", "min_cagr_gap": 0.0, "min_drawdown_gap": 0.0}
    assert META["bars"]["h4"]["min_share"] == 0.75 and META["bars"]["h4"]["horizons"] == [10, 20]
    assert META["walk_forward"]["reopt_frequency"] == META["bars"]["h5"]["reopt_frequency"] == "monthly"


def test_headline_of_the_six():
    got = {n: (round(v["headline"]["cagr"], 3), round(v["headline"]["sharpe"], 3), round(v["headline"]["max_drawdown"], 3))
           for n, v in SUMMARY["strategies"].items()}
    assert got == {"SPY": (0.113, 0.522, -0.551), "B2": (0.136, 0.691, -0.368), "T1": (0.130, 0.660, -0.346),
                   "B4": (0.130, 0.718, -0.294), "L1": (0.110, 0.720, -0.254), "50/25/25": (0.121, 0.555, -0.512)}


def test_registered_trials_match_the_ledger():
    import csv

    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["study"] == META["slug"]]
    assert SUMMARY["n_trials_family"] == META["n_trials"] == len(run.NAMES)
    assert trials.family_n(META["family"]) == META["n_trials"]
    for item in SUMMARY["strategies"].values():
        assert item["gates"]["detail"]["dsr"]["n_trials_family"] == META["n_trials"]
    assert sum(int(r["n_configs"]) for r in rows) == META["n_trials"]      # this study's lines, whatever a later study adds


def test_er_rule_measured_matches_the_registration():
    reg = META["costs"]["er_result"]
    for fund, r in SUMMARY["er_rule"]["rules"].items():
        assert r["deducted"] == reg[fund]["deducted"], fund
        assert r["corr"] == pytest.approx(reg[fund]["corr"], abs=6e-5), fund
        assert r["cagr_gap"] == pytest.approx(reg[fund]["cagr_gap"], abs=6e-5), fund
        assert r["er"] == META["costs"]["er"][fund]


def test_parity_cells_within_tolerance():
    def count(version):
        cells = [v for n in SUMMARY["parity"][version].values() for v in n["within_tolerance"].values()]
        return sum(cells), len(cells)
    assert count("post_57") == (16, 16) and count("post_58") == (18, 18)


def test_walk_forward_in_the_three_universes_over_the_same_dates():
    wf = SUMMARY["walk_forward"]
    assert list(wf) == META["bars"]["h5"]["universes"]
    for u, w in wf.items():
        assert w["universe"] == META["universes"][u] and w["reoptimization_frequency"] == "monthly"
        assert w["n_reoptimizations"] > 300 and w["n_previous"] == 0
        assert (w["from"], w["to"]) == ("1993-01-04", SUMMARY["window"][1])
    assert wf["B2"]["walk_forward"] == wf["T1"]["walk_forward"]          # the same universe, the same decisions


def test_gates_ran_all_seven_for_each_portfolio():
    for n, item in SUMMARY["strategies"].items():
        assert set(item["gates"]["passes"]) == set(META["validation"]), n


def test_figures_exist():
    for name in FIGURES:
        assert (STUDY / "assets" / f"{name}.png").stat().st_size > 10_000
