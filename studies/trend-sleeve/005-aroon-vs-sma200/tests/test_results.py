"""The committed results back the report: bars recomputed from meta.yaml, the verdicts, the ledger, the identities with studies portfolio/000 and trend-sleeve/001, the frozen swap rule, the parity cells and the figures. Offline: it
reads results/summary.json and meta.yaml, never the market database."""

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
FIGURES = ("fig01-cagr", "fig02-era-gap", "fig03-out-of-market", "fig04-drawdown", "fig05-vs-held", "fig06-sp-before-1987", "fig07-grid-tqqq", "fig08-grid-upro", "fig09-relative-qqq", "fig10-telltale", "fig11-gates")
VERDICTS = {f"H{i}": True for i in range(1, 13)}


def test_verdicts_match_summary_and_meta():
    assert SUMMARY["verdicts"] == VERDICTS
    assert run.hypotheses(SUMMARY) == SUMMARY["hypotheses"]


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"]["cagr"] == 0.405 and b["h1"]["cagr_tol"] == 0.01 and b["h1"]["max_drawdown"] == -0.855 and b["h1"]["mdd_tol"] == 0.03 and b["h2"]["drop_min"] == 0.05
    assert b["h4"]["p_min"] == 0.95 and b["h5"]["p_max"] == 0.05 and b["h8"] == {"tqqq_share_max": 0.5, "upro_share_max": 0.25, "tqqq_rank": 1} and b["h9"]["gap_min"] == 0.05
    assert b["h12"]["bh_beats_aroon"] == 6 and b["h12"]["bh_beats_sma"] == 5 and b["h12"]["exception"] == "UPRO"
    assert META["n_trials"] == 79 and META["n_trials_family"] == 1068761 and META["family"] == "leveraged-sleeve-signal"
    assert META["decision_rule"]["thresholds"] == {"p_cagr_min": 0.95, "mdd_worse_max": 0.02, "gates": ["pbo", "walk_forward", "bootstrap", "cost_stress"]}
    assert META["decision_rule"]["candidates"] == ["A_FULL_SITE", "S_IEF_UPRO", "A_IEF"]


def test_each_verdict_is_the_bar_applied_to_its_own_numbers():
    h, b = SUMMARY["hypotheses"], META["bars"]
    assert abs(h["H1"]["cagr"] - 0.405) <= 0.01 and abs(h["H1"]["max_drawdown"] + 0.855) <= 0.03 and h["H2"]["drop"] >= 0.05
    assert h["H3"]["funds_above"] == 6 and all(v > 0 for v in h["H3"]["gaps"].values())
    assert all(p >= 0.95 for p in h["H4"]["p"].values()) and set(h["H4"]["p"]) == {"QQQ", "QLD", "TQQQ"}
    assert all(g < 0 and h["H5"]["p"][f] <= 0.05 for f, g in h["H5"]["gaps"].items()) and h["H6"]["gap"] < 0 and all(g < 0 for g in h["H7"]["gaps"].values())
    assert h["H8"]["tqqq_share"] <= 0.5 and h["H8"]["upro_share"] <= 0.25 and h["H8"]["tqqq_rank"] == 1 and h["H8"]["tqqq_best"] == "180_60"
    assert h["H9"]["gap"] >= 0.05 and h["H9"]["a_cash"] > h["H9"]["a_sqqq"]
    assert all(h["H10"]["p_gt1"][hz]["Aroon"] >= h["H10"]["p_gt1"][hz]["SMA200"] for hz in ("10", "20"))
    assert not any(h["H11"]["swap"].values()) and h["H12"]["bh_beats_aroon"] == b["h12"]["bh_beats_aroon"] and h["H12"]["sma_bh"]["UPRO"] > 0


def test_the_numbers_the_report_quotes():
    nc = SUMMARY["head_to_head"]["NC"]["funds"]
    assert nc["TQQQ"]["Aroon"]["cagr"] == pytest.approx(0.2912, abs=5e-4) and nc["TQQQ"]["SMA200"]["cagr"] == pytest.approx(0.1999, abs=5e-4)
    assert nc["QQQ"]["aroon_sma"]["p"] == pytest.approx(0.994, abs=2e-3) and nc["UPRO"]["aroon_sma"]["p"] == pytest.approx(0.735, abs=2e-3)
    assert SUMMARY["replication"]["cut"]["R_POST"]["cagr"] == pytest.approx(0.4052, abs=5e-4) and SUMMARY["replication"]["cut"]["R_POST_fin"]["cagr"] == pytest.approx(0.3197, abs=5e-4)
    assert SUMMARY["grid"]["TQQQ"]["share_beat"] == pytest.approx(13 / 30) and SUMMARY["grid"]["UPRO"]["share_beat"] == pytest.approx(5 / 30) and SUMMARY["grid"]["UPRO"]["rank_180_60"] == 10
    assert SUMMARY["head_to_head"]["P1"]["funds"]["UPRO"]["aroon_sma"]["p"] <= 0.05
    assert SUMMARY["relative"]["TQQQ|Aroon"]["telltale"]["20"]["p_gt1"] == pytest.approx(1.0)
    e = SUMMARY["head_to_head"]["NC"]["eras"]
    assert e["TQQQ"]["2003-09"]["aroon_sma_log"] == pytest.approx(-0.104, abs=1e-3) and e["TQQQ"]["2020-26"]["aroon_sma_log"] == pytest.approx(-0.046, abs=1e-3)
    assert e["TQQQ"]["2000-02"]["aroon_bh"] == pytest.approx(0.577, abs=1e-3) and e["UPRO"]["2003-26"]["sma_bh"] == pytest.approx(0.0326, abs=2e-4)
    rb = SUMMARY["robustness"]
    assert rb["raw_simulation"]["funds"]["TQQQ"]["aroon_sma"]["gap"] > 0 and rb["window_2000-2009"]["funds"]["TQQQ"]["aroon_sma"]["gap"] < 0 and rb["entry_2003-01-02"]["funds"]["UPRO"]["aroon_sma"]["gap"] < 0


def test_the_decisions_are_the_frozen_rule_on_the_measured_numbers():
    rule = META["decision_rule"]["thresholds"]
    for tag, block in SUMMARY["portfolio"].items():
        for c, v in block["candidates"].items():
            d = v["decision"]
            assert d["swap"] is False, (tag, c)
            assert d["failed"] == [k for k, ok in d["clauses"].items() if not ok]
            gates = {k: v["gates"]["passes"][k] for k in rule["gates"]}
            assert run.C.decide({"p_cagr": v["p_cagr"], "gates": gates, "mdd_gap": v["mdd_gap"]}, rule)["swap"] == d["swap"]
    main = SUMMARY["portfolio"]["MAIN"]["candidates"]
    assert main["A_FULL_SITE"]["decision"]["failed"] == ["gates", "drawdown"] and main["A_FULL_SITE"]["p_cagr"] >= 0.95
    assert main["S_IEF_UPRO"]["gates"]["required_passed"] == 1 and main["A_IEF"]["gates"]["required_passed"] == 2
    assert SUMMARY["hypotheses"]["H11"]["rule_gates_passed"] == {"A_FULL_SITE": 3, "S_IEF_UPRO": 1, "A_IEF": 2}      # of the rule's four gates; A_FULL_SITE fails only the bootstrap
    assert main["A_FULL_SITE"]["decision"]["gates_detail"] == {"pbo": True, "walk_forward": True, "bootstrap": False, "cost_stress": True}


def test_the_identities_with_the_earlier_studies_and_inside_the_study():
    i, tol = SUMMARY["identities"], META["bars"]["tolerance_identity"]
    assert i["S_base_is_017"]["cagr"]["abs_diff"] <= tol and i["FINAL_base_is_015"]["cagr"]["abs_diff"] <= tol and i["FINAL_base_is_015"]["mdd"]["abs_diff"] <= tol
    for k in ("rules_identities", "weights_sum"):
        assert i[k]["max_abs_diff"] <= 1e-12
    assert i["aroon_state"]["mismatch_sessions"] == 0 and i["lookahead_state"]["changed"] == 0 and i["lookahead_page"]["max_abs_diff"] <= 1e-12
    for k, v in SUMMARY["cited"]["d015"].items():
        assert v["source"].startswith("studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#"), k


def test_the_ledger_counts_the_registered_family():
    t = SUMMARY["trials"]
    assert t["counted"] == t["registered"] == META["n_trials"] == 79 and (t["rules"], t["sma_to_cash"], t["grid_cells"]) == (15, 6, 58)
    assert SUMMARY["family"]["n"] == META["n_trials_family"]
    rows = list(csv.DictReader((STUDY.parents[1] / "TRIALS.csv").open()))
    mine = [r for r in rows if r["study"] == "trend-sleeve/005-aroon-vs-sma200"]
    assert len(mine) == 1 and int(mine[0]["n_configs"]) == 79


def test_the_parity_cells_are_recomputed_from_their_own_tolerance():
    p = SUMMARY["parity"]
    assert p["n"] == len(p["cells"]) == 607
    for c in p["cells"]:
        if c["rebuilt"] is None:
            assert c["within"] is None
        else:
            assert c["within"] == (abs(c["rebuilt"] - c["post"]) <= c["tolerance"] + 1e-9), c
    assert p["within"] == sum(bool(c["within"]) for c in p["cells"]) and len(p["outside"]) == sum(c["within"] is False for c in p["cells"])
    # every replication cell of the page's own numbers is inside: the page is reproduced from its rules
    assert all(c["within"] for c in p["cells"] if c["step"] == "replication")
    # the eras are read with the post's statistic and the first session of each era counted: none is outside; the raw simulation puts the head to head inside (53 of 54), the expense ratio being the difference
    by = {}
    for c in p["cells"]:
        by.setdefault(c["step"], []).append(c["within"])
    assert not any(v is False for k in ("eras_gap", "eras_vs_bh") for v in by[k])
    assert sum(bool(v) for k in by if k.startswith("raw head_to_head") for v in by[k]) == 53 and sum(v is False for k in by if k.startswith("raw head_to_head") for v in by[k]) == 1
    assert sum(v is False for k in ("head_to_head NC", "head_to_head E1", "head_to_head M3", "head_to_head P1") for v in by[k]) == 21
    assert sum(v is False for k in by if not k.startswith("raw") and "deferred" not in k for v in by[k]) == 61 and sum(v is False for k in by if k.startswith("raw") for v in by[k]) == 20
    # the final liquidation, not the ratio, is what separates E1's after-tax cells from the legacy's: with the sale deferred none is outside; NA keeps 4 and S1 6
    assert not any(v is False for v in by["rules E1 deferred sale"]) and sum(v is False for v in by["rules NA deferred sale"]) == 4 and sum(v is False for v in by["rules S1 deferred sale"]) == 6


def test_the_tables_are_rebuilt_from_the_summary():
    text = (STUDY / "results/tables.md").read_text()
    assert text == "\n\n".join(f"<!-- {t.__name__} -->\n{t(SUMMARY)}" for t in run.TABLES) + "\n"


@pytest.mark.parametrize("name", FIGURES)
def test_every_figure_was_written(name):
    assert (STUDY / "assets" / f"{name}.png").stat().st_size > 5_000


@pytest.mark.parametrize("name", ("headtohead", "replication", "eras", "grid", "rules", "parity"))
def test_every_csv_has_rows(name):
    assert len(list(csv.DictReader((STUDY / "results" / f"{name}.csv").open()))) > 5
