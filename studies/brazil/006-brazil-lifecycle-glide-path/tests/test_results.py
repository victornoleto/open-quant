"""The committed results back the report: the registered bars, the verdicts recomputed from the written results, the n of
the trial family, the key numbers, the figures and the tables. Offline: it reads results/ and meta.yaml, never the market
database."""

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
FIGURES = ("fig01-equity-line", "fig02-grid-c5", "fig03-grid-c35", "fig04-turning-point", "fig05-sensitivity",
           "fig06-windows", "fig07-income", "fig08-wealth", "fig09-out-of-sample")
HYPOTHESES = ("H1", "H2", "H2b", "H3", "H4", "H5", "H6", "H7", "H8", "H9", "H10", "H11", "H12", "H13")
PREREG = ("docs(studies): brazil/006 pre-registration (hypotheses, bars, 89,048 distinct life-cycle plans, two central "
          "real rates, brazil-lifecycle-glide-path family) before the first run")


def m1(role: str, scenario: str = "C5") -> float:
    return SUMMARY["report"][scenario][SUMMARY["roles"][role]]["m1"]


def test_verdicts_are_recomputed_from_the_written_results_and_match_the_summary():
    got = {h: v["pass"] for h, v in C.verdicts(SUMMARY["parts"]).items()}
    assert got == SUMMARY["verdicts"] == {h: True for h in HYPOTHESES}
    assert {h: v["pass"] for h, v in SUMMARY["hypotheses"].items()} == got


def test_the_parts_are_the_numbers_of_the_report_block():
    p = SUMMARY["parts"]
    assert p["h2"]["m1"] == m1("champion C5 30+30") and p["h2"]["rv_m1"] == m1("rv100 C5 30+30")
    assert p["h3"]["m1"] == m1("champion C35 30+30", "C35") and p["h3"]["rv_m1"] == m1("rv100 C35 30+30", "C35")
    for row, v in p["h1"].items():
        assert v["values"] == SUMMARY["parity"][row]["values"] and v["legacy"] == META["bars"]["h1"]["rows"][row]["values"]


def test_the_bars_are_the_registered_ones():
    assert SUMMARY["bars"] == json.loads(json.dumps(META["bars"], default=str))


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 89_068 == SUMMARY["n_trials"]
    # the registration counted 89,048 life-cycle plans; validation found rules that cannot act differently
    assert SUMMARY["grid"]["registered"] == 89_048
    assert SUMMARY["grid"]["distinct"] == SUMMARY["grid"]["simulated"] == 74_550  # nothing left out of the grid
    assert META["family"] == SUMMARY["family"] == "brazil-lifecycle-glide-path"
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert trials.family_n(META["family"], rows=rows) == 89_068 == SUMMARY["family_n"]["family_snapshot"]
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["study"] == META["slug"]]
    assert len(mine) == 1 and mine[0]["n_configs"] == "89068"
    assert SUMMARY["power"]["p_pass"] == META["power"]["p_pass_required_gates"] == 0.0


def test_meta_has_a_single_commit_the_pre_registration():
    try:
        out = subprocess.run(["git", "log", "--format=%s", "--", "meta.yaml"], cwd=STUDY, capture_output=True, text=True,
                             check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    assert [x for x in out if x] == [PREREG]


def test_every_reported_m1_comes_with_its_between_seed_deviation():
    for table in SUMMARY["report"].values():
        for v in table.values():
            assert len(v["m1_seeds"]) == 5 and v["m1_sd"] >= 0


def test_every_heatmap_cell_is_measured_on_the_report_paths():
    for c in ("C5", "C35"):
        cells = SUMMARY["cells"][c]
        assert len(cells) == 6 * 7 == len({(x["equity_acc"], x["equity_ret"]) for x in cells})
        assert all(x["m1"] > 0 and x["m1_sd"] >= 0 for x in cells)


def test_the_figures_the_tables_and_the_csvs_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000
    for f in ("stage2.csv", "stage1_cells.csv", "rolling.csv", "oos.csv", "scenarios.csv", "tables.md", "summary.json"):
        assert (STUDY / "results" / f).exists()
    assert (STUDY / "results/tables.md").read_text() == run.tables(SUMMARY)
    scenarios = pd.read_csv(STUDY / "results/scenarios.csv")
    assert len(scenarios) == len(SUMMARY["report"]) * len(SUMMARY["roles"])


def test_the_headline_numbers_are_locked():
    assert [m1(f"champion {c} 30+30", c) for c in ("C5", "C35")] == pytest.approx([28_989, 21_477], abs=1)
    assert [m1(f"rv100 {c} 30+30", c) for c in ("C5", "C35")] == pytest.approx([16_989, 16_932], abs=1)
    assert SUMMARY["sweep"]["champion_breakeven"]["rate"] == pytest.approx(0.02816, abs=0.00001)
    assert SUMMARY["parts"]["h5"]["ratio"] == pytest.approx(0.9181, abs=0.0001)  # cheap Brazil: fixed income loses
    assert SUMMARY["parts"]["h8"]["overlap"] == 0
