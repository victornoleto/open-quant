"""The committed results back the report: the registered bars, the verdicts recomputed from the summary, the funnel, the
key numbers, the ledger, the figures and the content policy (only our own statistics and store ids). Offline: it reads
results/ and meta.yaml, never the market database."""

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

from oq_tools.validation import trials  # noqa: E402

META = run.META
SUMMARY = json.loads((STUDY / "results/summary.json").read_text())
UNIVERSE = pd.read_csv(STUDY / "results/universe.csv")
FIGURES = ("fig01-decay-scatter", "fig02-deciles", "fig03-beats-qqq-before-after", "fig04-complexity", "fig05-execution", "fig06-reproduction",
           "fig07-perturbation-fragility", "fig08-reality-check")
VERDICTS = {"H1": False, "H2": True, "H3": True, "H4": True, "H5": True, "H6": False, "H7": True, "H8": False, "H9": True, "H10": False}
ABS = 0.005


def test_verdicts_match_summary_and_the_registered_bars():
    assert SUMMARY["verdicts"] == VERDICTS == run.verdicts(SUMMARY, META["bars"])


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"share_min": 0.80, "equal_min": 0.96, "l1": 0.05, "cagr_gap_median_max": 0.015, "official": 68}
    assert b["h2"] == {"rho_max": 0.0, "ci_upper_max": 0.0, "resamples": 2000, "seed": 0} and b["h3"] == {"after_max": 0.40, "gap_min": 0.30}
    assert b["h6"] == {"in_sample_spa_max": 0.05, "oos_spa_min": 0.10, "resamples": 2000, "block_mean": 20, "seed": 0}
    assert b["h7"]["share_min"] == 0.75 and b["h8"] == {"max_passed_required": 4}
    assert b["h9"] == {"share_ge_median_max": 0.20, "spearman_min": 0.0, "sample": 50, "variants": 50} and b["h10"]["p_median_max"] == 0.50
    assert SUMMARY["bars"] == json.loads(json.dumps(b))


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 2699 == SUMMARY["n_trials"] and META["family"] == SUMMARY["family"] == "composer-catalog-decay"
    assert META["seed"] == SUMMARY["seed"] == 0 and META["costs"] == {"base_bps": 5, "stress": [2, 3]}
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert trials.family_n("composer-catalog-decay", rows=rows) == 2699
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["family"] == "composer-catalog-decay" and r["study"] == META["slug"]]  # later studies of the family add their own rows
    assert len(mine) == 1 and mine[0]["study"] == "composer/000-composer-2000-symphonies" and mine[0]["n_configs"] == "2699"
    g = SUMMARY["h8"]["best_before"]["gates"]["dsr"]
    assert g["n_trials_family"] == 2699 and g["family"] == "composer-catalog-decay"


def test_meta_has_a_single_commit_the_pre_registration():
    try:
        out = subprocess.run(["git", "log", "--format=%s", "--", "meta.yaml"], cwd=STUDY, capture_output=True, text=True, check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    assert [x for x in out if x] == ["docs(studies): composer/000 pre-registration (hypotheses, bars, trial family, power) before the first run"]


def test_the_funnel_adds_up():
    f = SUMMARY["funnel"]
    assert f["listed"] == 2702 and f["with_tree"] == 2699 == sum(f["by_status"].values()) == len(UNIVERSE) == UNIVERSE["symphony_id"].nunique()
    assert f["ran"] == f["by_status"]["ok"] == 2607 and f["years_ge_5"] >= f["with_if"] >= f["decay_sample"] >= f["paired"] > 0
    assert f["decay_sample"] == int(UNIVERSE["in_decay_sample"].sum()) == 1608 == f["paired"]
    assert UNIVERSE["status"].value_counts().to_dict() == f["by_status"] and f["official"] == 68
    assert f["floor_2016"] == int(UNIVERSE["floor"].fillna(False).sum()) and f["floor_2016_in_sample"] <= f["floor_2016"]
    assert sum(r["n"] for r in SUMMARY["h4"]["deciles"]) == f["paired"] and sum(r["n"] for r in SUMMARY["h5"]["buckets"]) <= f["decay_sample"]


def test_the_sample_filters_hold_in_the_universe_file():
    s = UNIVERSE[UNIVERSE["in_decay_sample"]]
    assert (s["status"] == "ok").all() and (s["years"] >= 5).all() and (s["n_if"] >= 1).all() and (s["open_vol"] >= 0.08).all()
    assert (s["suspect"] == 0).all() and (s["n_after"] >= 252).all()
    assert not s.duplicated(["open_cagr", "open_sharpe", "open_tpy"]).any()


def test_the_decay_numbers_are_locked():
    h2, h3 = SUMMARY["h2"], SUMMARY["h3"]
    assert h2["n"] == 1608 and h2["rho"] == pytest.approx(-0.188, abs=ABS) and h2["ci_hi"] == pytest.approx(-0.139, abs=ABS) and h2["ci_lo"] < h2["rho"] < h2["ci_hi"]
    assert h2["rho_net"] == pytest.approx(-0.228, abs=ABS) and h2["within"]["share_negative"] == pytest.approx(10 / 13)
    assert h3["before"] == pytest.approx(0.849, abs=ABS) and h3["after"] == pytest.approx(0.270, abs=ABS) and h3["liq_after"] == pytest.approx(0.379, abs=ABS)
    d = {r["decile"]: r for r in SUMMARY["h4"]["deciles"]}
    assert d["D1"]["sh_after"] == pytest.approx(0.79, abs=0.01) and d["D10"]["sh_after"] == pytest.approx(0.55, abs=0.01)
    assert d["D1"]["beats_after"] == pytest.approx(0.37, abs=0.01) and d["D10"]["beats_after"] == pytest.approx(0.19, abs=0.01)
    assert SUMMARY["h5"]["low_beats"] == pytest.approx(0.317, abs=ABS) and SUMMARY["h5"]["high_beats"] == pytest.approx(0.195, abs=ABS)


def test_the_reproduction_numbers_are_locked_and_only_aggregate():
    h = SUMMARY["h1"]
    assert h["official"] == h["reproduced"] == 68 and h["share_equal"] == pytest.approx(62 / 68) and h["equal_median"] > 0.999
    assert h["gap_median_abs"] == pytest.approx(0.0245, abs=0.001) and h["gap_median_signed"] > 0
    repro = pd.read_csv(STUDY / "results/reproduction.csv")
    assert list(repro.columns) == ["symphony_id", "equal", "cagr"] and len(repro) == 68


def test_reality_check_and_execution_numbers_are_locked():
    h6 = SUMMARY["h6"]
    assert h6["in_sample"]["spa_p"] == pytest.approx(0.164, abs=0.02) and h6["in_sample"]["N"] == 220
    assert all(h6[k]["spa_p"] > 0.5 for k in ("oos_2023", "oos_2024", "oos_2025"))
    h7 = SUMMARY["h7"]
    assert h7["open_below_close"] == pytest.approx(0.951, abs=ABS) and h7["median_cagr"]["open"] < h7["median_cagr"]["close"]
    assert h7["median_cagr"]["late"] < h7["median_cagr"]["open"] and len(h7["quintiles"]) == 5
    assert SUMMARY["costs"]["5bps"]["rho"] == pytest.approx(h2_rho(), abs=1e-9) and SUMMARY["costs"]["15bps"]["after_beats_qqq"] < SUMMARY["costs"]["5bps"]["after_beats_qqq"]


def h2_rho():
    return SUMMARY["h2"]["rho"]


def test_the_gates_and_the_robustness_numbers_are_locked():
    best = SUMMARY["h8"]["best_before"]
    assert best["passed_required"] == 5 and best["gates"]["pbo"]["n_combinations"] == 12870 and SUMMARY["h8"]["best_after"]["passed_required"] == 3
    assert set(best["passes"]) == {"pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress"}
    h9, h10 = SUMMARY["h9"], SUMMARY["h10"]
    assert h9["sample"] == h10["sample"] == 50 and h9["perturbed"] == h9["ablated"] == h10["with_paths"] == 50
    assert h9["share_ge_median"] == pytest.approx(0.07, abs=0.02) and h9["spearman_fragility_decay"] == pytest.approx(0.736, abs=0.02)
    assert h10["p_median"] == pytest.approx(0.62, abs=0.02) and SUMMARY["errors"]["robustness_timeouts"] == 0
    rob = pd.read_csv(STUDY / "results/robustness.csv")
    assert len(rob) == 51 and run.FIRST_CASE in set(rob["symphony_id"]) and not rob.filter(regex="error|timeout").notna().any().any()


def test_the_sensitivity_to_the_post_node_cap_and_the_fragility_decomposition_are_locked():
    c, f, h9 = SUMMARY["cap2500"], SUMMARY["funnel"], SUMMARY["h9"]
    assert f["nodes_over_cap"] == 287 and f["nodes_over_cap_in_sample"] == 98 == c["excluded"] and c["n"] == 1510
    assert c["rho"] == pytest.approx(-0.171, abs=ABS) and c["ci_hi"] < 0 and c["passed_required"] == 5 and c["dsr_p"] == pytest.approx(0.010, abs=0.005)
    assert h9["spearman_fragility_before"] == pytest.approx(0.837, abs=0.01) and h9["spearman_fragility_after"] == pytest.approx(-0.122, abs=0.01)
    assert h9["partial_fragility_decay"] == pytest.approx(0.235, abs=0.01)


def test_the_reality_check_to_the_common_end_date_is_locked_and_leaves_the_registered_verdict():
    t = SUMMARY["h6_trim"]
    assert t["end"] == "2026-11-06" and t["share_ending_there"] == pytest.approx(0.756, abs=ABS)
    assert t["in_sample"]["N"] == 757 and t["in_sample"]["spa_p"] == pytest.approx(0.002, abs=0.005)
    assert all(t[k]["spa_p"] > 0.5 for k in ("oos_2023", "oos_2024", "oos_2025")) and SUMMARY["verdicts"]["H6"] is False
    assert SUMMARY["h7"]["median_trades_year"]["open"] == pytest.approx(52.2, abs=0.1) and SUMMARY["funnel"]["floor_tickers"] == 426


def test_the_figures_the_tables_and_the_parity_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000
    for f in ("universe.csv", "reproduction.csv", "deciles.csv", "complexity.csv", "reality_check.csv", "robustness.csv", "parity.csv", "tables.md", "summary.json"):
        assert (STUDY / "results" / f).exists()
    assert (STUDY / "results/tables.md").read_text() == run.tables(SUMMARY)
    assert len(pd.read_csv(STUDY / "results/parity.csv")) == len(run.parity_rows(SUMMARY)) == 18


def test_no_name_rule_or_official_figure_per_symphony_is_written():
    """The content policy of the meta: ids and our own statistics only."""
    forbidden = re.compile(r"^(name|tree|description|author|title|official_.*|gap)$", re.I)
    for path in (STUDY / "results").glob("*.csv"):
        cols = pd.read_csv(path, nrows=0).columns
        assert not [c for c in cols if forbidden.match(c)], path.name
    ids = pd.concat([UNIVERSE["symphony_id"], pd.read_csv(STUDY / "results/reproduction.csv")["symphony_id"]])
    assert ids.str.fullmatch(r"[A-Za-z0-9]{20}").all()

    def keys(x):
        if isinstance(x, dict):
            for k, v in x.items():
                yield k
                yield from keys(v)
        elif isinstance(x, list):
            for v in x:
                yield from keys(v)

    assert not [k for k in keys(SUMMARY) if forbidden.match(k)]
    assert "official_cagr" not in (STUDY / "results/tables.md").read_text() and "gap" not in pd.read_csv(STUDY / "results/parity.csv").columns
