"""The committed results back the report: bars recomputed from meta.yaml, the verdicts, the ledger, the identities with studies portfolio/000 and trend-sleeve/001, the frozen swap rule, the rulers, the parity and the
figures. Offline: it reads results/summary.json and meta.yaml, never the market database."""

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
FIGURES = ("fig01-growth", "fig02-dynamic-gap", "fig03-vix-base", "fig04-macro", "fig05-octa-sharpe", "fig06-gates", "fig07-relative")
VERDICTS = {f"H{i}": i != 7 for i in range(1, 13)}


def test_verdicts_match_summary_and_meta():
    assert SUMMARY["verdicts"] == VERDICTS
    assert run.hypotheses(SUMMARY) == SUMMARY["hypotheses"]


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"direction": "A", "variants": 25, "ruler": "P", "window": "MAIN", "median_d_sharpe_max": 0.0, "spa_p_min": 0.05}
    assert b["h2"]["variants"] == 20 and b["h3"]["variants"] == 45 and b["h4"]["share_min"] == 0.70 and b["h5"]["cells"] == 49
    assert b["h6"]["p_min"] == 0.95 and b["h7"]["p_max"] == 0.95 and b["h9"]["sortino_p_max"] == 0.95 and b["h10"]["p_min"] == 0.95 and b["h11"]["p_max"] == 0.95
    assert META["n_trials"] == 223 and META["n_trials_family"] == 1068682 and META["family"] == "leveraged-sleeve-signal"
    assert META["decision_rule"]["thresholds"] == {"p_cagr_min": 0.95, "mdd_worse_max": 0.02, "gates": ["pbo", "walk_forward", "bootstrap", "cost_stress"]}


def test_each_verdict_is_the_bar_applied_to_its_own_numbers():
    h, b = SUMMARY["hypotheses"], META["bars"]
    for k in ("H1", "H2"):
        assert h[k]["median_d_sharpe"] <= 0 and h[k]["spa_p"] >= 0.05
    assert (h["H1"]["variants"], h["H2"]["variants"]) == (25, 20)
    assert h["H3"]["swaps"] == [] and h["H3"]["spa_p"] >= 0.05 and h["H4"]["share"] >= b["h4"]["share_min"] and h["H5"]["spa_p"] >= 0.05
    assert h["H6"]["delta_main"] > 0 and h["H6"]["p_main"] >= b["h6"]["p_min"] and h["H6"]["delta_long"] > 0 and h["H6"]["delta_oos"] > 0
    assert h["H7"]["p"] >= b["h7"]["p_max"]                                        # the gain does NOT dilute below the bar: the hypothesis fails
    assert h["H8"]["failed"] == ["gates"] and h["H9"]["p_sortino"] < b["h9"]["sortino_p_max"] and h["H9"]["failed_gates"]
    assert all(p >= b["h10"]["p_min"] for p in h["H10"]["p"].values()) and all(p < b["h11"]["p_max"] for p in h["H11"]["p"].values())
    assert h["H12"]["octa_qld_sharpe"] < h["H12"]["base_sharpe"] and not any(x for d in h["H12"]["swaps"].values() for x in d.values())


def test_the_decisions_are_the_frozen_rule_on_the_measured_numbers():
    rule = META["decision_rule"]["thresholds"]
    assert SUMMARY["a"]["swap"] == [] and SUMMARY["a"]["gates_max"] <= 4
    for r in SUMMARY["primaries"]:
        d = run.decision_of(SUMMARY, r)
        if d is None:
            continue
        assert d["swap"] is False, r
        assert d["failed"] == [k for k, v in d["clauses"].items() if not v]
        assert run.C.decide({"p_cagr": d["p_cagr"], "gates": d["gates"], "mdd_gap": d["mdd_gap"]}, rule)["swap"] == d["swap"]
    m = run.decision_of(SUMMARY, "B|MACRO")
    assert m["clauses"]["p_cagr"] is True and m["clauses"]["drawdown"] is True and m["failed"] == ["gates"]
    assert m["gates"]["pbo"] is False and m["gates"]["bootstrap"] is False
    for d in SUMMARY["a"]["decision"].values():
        assert d["swap"] is False


def test_the_rulers_hold_the_registered_windows_and_rules():
    w = SUMMARY["window"]
    assert w == {"S|MAIN": ["1999-12-31", "2026-11-27"], "P|MAIN": ["1999-12-31", "2026-11-27"], "S|LONG": ["1987-12-31", "2026-11-27"], "P|LONG": ["1987-12-31", "2026-11-27"], "S|OOS": ["1968-01-02", "1999-12-31"]}
    for tag in ("S|MAIN", "P|MAIN"):
        rows = SUMMARY["a"]["blocks"][tag]["rows"]
        assert len(rows) == 95 and sum(r.startswith("D|") for r in rows) == 45 and sum(r.startswith("M|") for r in rows) == 50
        assert "delta" not in rows[run.BASE_RULE] and all("delta" in v for r, v in rows.items() if r != run.BASE_RULE)
    assert set(SUMMARY["a"]["gates"]) == {r for r in SUMMARY["a"]["blocks"]["P|MAIN"]["rows"] if r.startswith("D|")}
    assert [r for r in SUMMARY["b"]["core"]["P|MAIN"]["rows"]] == ["B|TAT", *[f"B|{c}" for c in run.C.MACRO_CONFIGS]]
    for case, v in SUMMARY["c"]["cases"].items():
        assert len(v["main"]) == 35 == len(v["long"]) and {"OCTA", "D4_IV36", "D0_IV36_D4"} <= set(v["main"]), case
    assert set(SUMMARY["c"]["cases"]) == {"QLD|same_close", "QLD|base", "TQQQ|same_close", "TQQQ|base"}
    for r in SUMMARY["b"]["core"]["S|OOS"]["rows"]:
        assert not any(x in r for x in ("TQQQ", "MFGLD")), r                    # the OOS ruler holds only the rules with no QQQ and no managed futures
    for tag, b in SUMMARY["b"]["core"].items():
        for row in b["rows"].values():
            assert row["max_drawdown"] <= 0


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    mine = [r for r in rows if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in mine if r["study"] == META["slug"]) == META["n_trials"] == 223
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"]
    t = SUMMARY["trials"]
    assert t["registered"] == t["counted"] == 223 and t["family"] == t["ledger_family"] == META["n_trials_family"]


def test_the_identities_with_the_earlier_studies_and_inside_this_one():
    ig, tol = SUMMARY["identities"], META["integrity"]
    for name in ("S_base_is_017", "FINAL_base_is_015"):
        for m in ("cagr", "mdd"):
            if m in ig[name]:
                assert ig[name][m]["abs_diff"] <= tol[name]["tolerance"], (name, m)
                study, key = ig[name][m]["source"].split("/results/summary.json#")
                assert ig[name][m]["cited"] == run.C15.cited(study.split("studies/")[1], key)["value"]
    for k in ("map_base_cell", "macro_alarm_on", "macro_alarm_off", "weights_sum"):
        assert ig[k]["max_abs_diff"] <= ig[k]["tolerance"] == 1e-12, k
    assert ig["variable_sma_constant"]["max_rel_diff"] <= 1e-9
    assert ig["octa_d0_is_tbill"]["columns"] == ["TBILL"]
    for k, v in ig["lookahead"].items():
        assert v["passed"] == v["n"] == 20 and v["failed_dates"] == [], k
    for k, v in ig["window_range"].items():
        assert 50 <= v["min"] <= v["max"] <= 300 and v["integer"] and v["warmup_200"], k


def test_the_parity_cells_are_the_legacys_and_within_is_the_registered_tolerance():
    par, tol = SUMMARY["parity"], META["legacy_parity"]["tolerance"]
    cells = par["cells"]
    assert par["n"] == len(cells) and par["within"] + par["outside"] + par["not_comparable"] == par["n"] and par["not_comparable"] == 0
    assert (par["within"], par["outside"]) == (sum(c["within"] is True for c in cells), sum(c["within"] is False for c in cells))
    for c in cells:
        assert c["tolerance"] in tol.values(), c
        assert c["within"] == (abs(c["rebuilt"] - c["post"]) <= c["tolerance"] + 1e-9), c
    assert par["window_end"] == "2026-11-20"
    with open(STUDY / "results/parity.csv", newline="") as fh:
        assert len(list(csv.DictReader(fh))) == len(cells)


def test_the_cited_numbers_are_read_from_the_other_studies():
    for k, d in SUMMARY["cited"].items():
        for kk, v in d.items():
            study, key = v["source"].split("/results/summary.json#")
            assert v["value"] == run.C15.cited(study.split("studies/")[1], key)["value"], (k, kk)


def test_the_macro_alarm_is_read_from_the_database_series_up_to_the_last_session():
    a = SUMMARY["b"]["alarm"]
    assert a["last_session"] == "2026-11-27" and a["unrate_last"] == "2026-11-01" and 0 < a["share_on"] < 1
    assert a["episodes_gained"] <= a["episodes"] and a["off_days_alarm_off"] <= a["off_days"]


@pytest.mark.parametrize("name", ["dynamic", "map", "macro", "octa", "parity"])
def test_the_csvs_are_written(name):
    with open(STUDY / f"results/{name}.csv", newline="") as fh:
        assert len(list(csv.DictReader(fh))) > 0


def test_the_tables_and_figures_are_written():
    text = (STUDY / "results/tables.md").read_text()
    for t in run.TABLES:
        assert f"<!-- {t.__name__} -->" in text
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000, f
    assert "NaN" not in (STUDY / "results/summary.json").read_text()
