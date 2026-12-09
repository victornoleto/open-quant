"""The committed results back the report: bars recomputed from meta.yaml, the registered rules met, the ledger, the identities with study portfolio/000, the exactness of the vectorised curves, the
parity, the cited numbers and the figures."""

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import run  # noqa: E402

META = yaml.safe_load((STUDY / "meta.yaml").read_text())
SUMMARY = json.loads((STUDY / "results/summary.json").read_text())
FIGURES = ("fig01-growth-after-tax", "fig02-drawdowns", "fig03-simplex-cells", "fig04-cart-grid", "fig05-ten-year", "fig06-walk-forward")
VERDICTS = {"H1": True, "H2": True, "H3": True, "H4": True, "H5": True, "H6": True, "H7": True, "H8": True}
HEADLINE = {"F5": (0.126193, -0.469831), "CART": (0.137144, -0.405929), "CART45": (0.135557, -0.404712), "SPY": (0.081060, -0.551413), "CART_NOSLICE": (0.128142, -0.464251), "F4_PROT": (0.125463, -0.365153)}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS
    assert run.hypotheses(SUMMARY) == SUMMARY["hypotheses"]


def test_the_bars_are_the_registered_ones():
    b, bar = META["bars"], META["one_bar"]
    c15 = run.C15.BAR
    assert bar["holds"] == c15["holds"] == {"p_min": 0.8, "drawdown_deeper_max": 0.02} and bar["undoes"] == c15["undoes"] == {"p_max": 0.2, "drawdown_not_shallower_by": 0.02}
    assert b["h4"] == {"required_gates_passed_max": 4} and b["h6"]["pbo_min"] == 0.5 and b["h6"]["dsr_p_min"] == 0.05 and b["h6"]["n_blocks"] == 10 and b["h6"]["min_history_months"] == 60
    assert b["h7"] == {"p_max": 0.95, "against": ["CART", "CART45"], "metrics": ["sharpe", "cagr"], "spearman_min": 0.9}
    assert b["h8"]["p_cagr_max"] == 0.95 and b["h8"]["p_mdd_cut_max"] == 0.95 and b["h8"]["mdd_cut_points"] == 5
    assert META["secondary"]["bootstrap"] == {"kind": "stationary", "mean_block_sessions": 63, "resamples": 5000, "seed": 7, "interval": 0.9, "passes_when": "percentile 5 above zero"}
    assert META["n_trials"] == 1790 and META["n_trials_family"] == 1814 and META["family"] == "stack-weight-search" and META["sleeve_rule"]["name"] == "SMA200 +-2% -> UPRO / IEF"


def test_every_one_bar_verdict_is_the_bar_applied_to_its_own_numbers():
    for k, d in {**SUMMARY["bars"], "slice": SUMMARY["slice"]["one_bar"]}.items():
        assert d["verdict"] == run.C.verdict(d["p"], d["mdd_c"], d["mdd_a"]), k
        assert d["cagr_gap"] == pytest.approx(d["cagr_c"] - d["cagr_a"]) and d["mdd_gap"] == pytest.approx(d["mdd_c"] - d["mdd_a"])
    for k in ("H1", "H2", "H3"):
        assert SUMMARY["bars"][k]["verdict"] == META["one_bar"]["registered_verdicts"][k]
    for tag, r in SUMMARY["robustness"].items():
        if tag != "sub_windows":
            for k in ("H1", "H2", "H3"):
                assert r[k]["verdict"] == run.C.verdict(r[k]["p"], r[k]["mdd_c"], r[k]["mdd_a"]), (tag, k)


def test_the_headline_numbers_are_locked():
    for n, (cagr, mdd) in HEADLINE.items():
        h = SUMMARY["portfolio"][n]["headline_net"]
        assert h["cagr"] == pytest.approx(cagr, abs=5e-7) and h["max_drawdown"] == pytest.approx(mdd, abs=5e-7), n
    b = SUMMARY["bars"]
    assert b["H1"]["p"] == 0.824 and b["H1"]["verdict"] == "holds" and b["H2"]["p"] == pytest.approx(0.9995) and b["H3"]["p"] == pytest.approx(0.9995)
    assert SUMMARY["window"] == ["1999-12-31", "2026-11-27"] and SUMMARY["long"]["window"] == ["1987-12-31", "1999-12-31"]


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    mine = [r for r in rows if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in mine if r["study"] == META["slug"]) == META["n_trials"] == 1790
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"] == 1814
    assert META["validation"]["dsr"]["ledger_rows"] == 30 and sum(int(r["n_configs"]) for r in mine[:2]) == 1814
    t = SUMMARY["trials"]
    assert t["registered"] == t["counted"] == 1790 == SUMMARY["simplex"]["cells"] + len(run.GRID_NAMES) + 2 and t["family"] == t["ledger_family"] == 1814
    assert SUMMARY["gates"]["F5"]["detail"]["dsr"]["n_trials_family"] == 1814 and SUMMARY["simplex"]["dsr_best"]["n_trials"] == 1814


def test_the_two_portfolios_are_study_015s_columns():
    g = SUMMARY["integrity"]
    for k, v in g["vs_study_015"].items():
        assert v["abs_diff"] <= g["tolerance"], k
        assert v["study_015"] == run.C15.cited("portfolio/000-return-stacking-final-portfolio", v["source"].split("#")[1])["value"], k
    assert g["long_frame_vs_base_max_abs_diff"] < 1e-9 and set(g["long_frame_columns"]) == {"SPY", "TBILL", "RSST", "GDE", "SPMO", "AVUV", "UPRO", "IEF"}


def test_the_vectorised_simplex_is_the_simulator():
    sx = SUMMARY["simplex"]
    assert sx["cells"] == 1771 and set(sx["exact_vs_simulator_max_rel_diff"]) == {"F5", "F1", "F3", "F4"}
    assert max(sx["exact_vs_simulator_max_rel_diff"].values()) < 1e-9
    assert SUMMARY["grid"]["check_cart_over_cart45"]["vectorised"] == SUMMARY["grid"]["check_cart_over_cart45"]["study_013"]


def test_the_simplex_table_is_the_summary():
    import pandas as pd
    t = pd.read_csv(STUDY / "results/simplex.csv")
    assert len(t) == 1771 and np.allclose(t[[f"w_{k}" for k in run.C.LEGS]].sum(axis=1), 1.0)
    ranks = SUMMARY["simplex"]["ranks"]
    for n, w in {"F5": (0.35, 0.30, 0.20, 0.15), "F1": (0.40, 0.40, 0.20, 0.0)}.items():
        row = t[(t[[f"w_{k}" for k in run.C.LEGS]] - np.array(w)).abs().max(axis=1) < 1e-9].iloc[0]
        assert row["cagr"] == pytest.approx(ranks[n]["cagr"], abs=1e-7) and (t["cagr"] > row["cagr"]).sum() + 1 == ranks[n]["cagr_rank"]
        assert (t["sharpe"] > row["sharpe"]).sum() + 1 == ranks[n]["sharpe_rank"]
    best = t.loc[t["sharpe"].idxmax()]
    assert best["sharpe"] == pytest.approx(SUMMARY["simplex"]["best_sharpe"]["sharpe"], abs=1e-7)


def test_h4_h5_h6_are_the_registered_rules_on_the_numbers():
    h, b = SUMMARY["hypotheses"], META["bars"]
    g = SUMMARY["gates"]["F5"]
    assert g["required_passed"] == sum(g["required"].values()) == 4 and not g["overall_pass"] and h["H4"]["pass"] is True
    assert not g["required"]["dsr"] and g["detail"]["dsr"]["p_value_family"] > 0.05
    sec = SUMMARY["secondary"]["main"]
    assert sec["base"]["passes"] is (sec["base"]["low"] > 0) and sec["long"]["passes"] is (sec["long"]["low"] > 0)
    assert SUMMARY["abc"]["verdict"] == run.C.abc_verdict(g["overall_pass"], {w: sec[w]["passes"] for w in ("base", "long")}) == "C"
    assert all(v == "C" for v in SUMMARY["abc"]["by_scenario"].values())
    sx = SUMMARY["simplex"]
    assert sx["pbo"]["pbo"] >= b["h6"]["pbo_min"] and sx["dsr_best"]["p_value"] > b["h6"]["dsr_p_min"] and sx["reopt"]["cagr_net"] < sx["reopt"]["f5_cagr_net"]
    assert sx["reopt"]["first_pick"] == "2004-12-31" and sx["reopt"]["n_picks"] == 22 and h["H6"]["pass"] is True


def test_h7_h8_are_the_registered_rules_on_the_numbers():
    gr = SUMMARY["grid"]
    cells = gr["cells"]
    assert list(cells) == run.GRID_NAMES and len(cells) == 17 and cells["CART"]["rsst"] == 0.4 and cells["CART45"]["rsst"] == 0.45
    assert cells["CART"]["p_cagr_over_CART"] == 0.0 and cells["CART45"]["p_sharpe_over_CART45"] == 0.0
    for ref, other in (("CART", "CART45"), ("CART45", "CART")):
        ps = [c[f"p_{m}_over_{ref}"] for n, c in cells.items() if n != ref for m in ("cagr", "sharpe")]
        assert max(ps) < 0.95 and max(gr["refs"][ref]["max_p_cagr"], gr["refs"][ref]["max_p_sharpe"]) == pytest.approx(max(ps)) and gr["refs"][ref]["cells_at_or_above_0.95"] == []
    gde = np.array([c["gde"] for c in cells.values()])
    assert gr["spearman_gde_cagr"] == pytest.approx(run.C.spearman(gde, np.array([c["cagr"] for c in cells.values()]))) and gr["spearman_gde_cagr"] >= 0.9
    sl = SUMMARY["slice"]
    assert sl["p_cagr"] < 0.95 and sl["p_mdd_cut"] < 0.95 and SUMMARY["hypotheses"]["H7"]["pass"] and SUMMARY["hypotheses"]["H8"]["pass"]
    assert sl["cart"]["cagr"] == pytest.approx(SUMMARY["portfolio"]["CART"]["headline_net"]["cagr"]) and sl["no_slice"]["cagr"] == pytest.approx(SUMMARY["portfolio"]["CART_NOSLICE"]["headline_net"]["cagr"])


def test_the_parity_cells_are_the_legacys_and_within_is_the_registered_tolerance():
    par, tol = SUMMARY["parity"], META["legacy_parity"]["tolerance"]
    cells = par["cells"]
    assert par["n"] == len(cells) == 39 and par["within"] + par["outside"] == par["n"] and par["outside"] == sum(c["within"] is False for c in cells)
    for c in cells:
        assert c["within"] == (abs(c["rebuilt"] - c["post"]) <= c["tolerance"] + 1e-9) and c["tolerance"] in tol.values()
    with open(STUDY / "results/parity.csv", newline="") as fh:
        assert len(list(csv.DictReader(fh))) == len(cells)
    lg = META["legacy_parity"]["f5_gates"]
    by = {(c["step"], c["cell"]): c for c in cells}
    assert by[("f5-gates 2000+", "F5: CAGR")]["post"] == lg["F5_2000"]["cagr"] and by[("f5-gates gates", "PBO")]["post"] == lg["pbo"]
    assert par["window"] == ["1999-12-31", "2026-10-26"] and par["long_window"] == ["1987-12-31", "1999-12-31"]


def test_the_cited_numbers_are_read_from_the_other_studies():
    for k, d in SUMMARY["cited"].items():
        for kk, v in d.items():
            study, key = v["source"].split("/results/summary.json#")
            assert v["value"] == run.C15.cited(study.split("studies/")[1], key)["value"], (k, kk)
    assert SUMMARY["cited"]["d011"]["b4_scv10_p"]["value"] == 0.677 and SUMMARY["cited"]["d011"]["b4_mom10_p"]["value"] == 0.434


def test_the_tables_and_figures_are_written():
    text = (STUDY / "results/tables.md").read_text()
    for t in run.TABLES:
        assert f"<!-- {t.__name__} -->" in text
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000, f
    assert not (STUDY / "results/summary.json").read_text().count("NaN")
