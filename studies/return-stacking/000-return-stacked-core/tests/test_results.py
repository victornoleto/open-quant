"""The committed results back the report: bars recomputed from meta.yaml, the registered rules met, the ledger, the parity."""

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
FIGURES = ("fig01-dial-equity", "fig02-cagr-vs-drawdown", "fig03-simplex-sharpe", "fig04-plateau-by-start", "fig05-margin-sharpe-drawdown",
           "fig06-margin-calls", "fig07-underwater")
VERDICTS = {"H1": True, "H2": False, "H3": True, "H4": False, "H5": True, "H6": False}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"path": ["GH", "BAL", "MF"], "cagr": "decreasing", "max_drawdown": "shallower", "calmar_range_max": 0.05}
    assert b["h2"]["start_dates_min"] == 6 and b["h2"]["max_drawdown_tolerance"] == 0.01
    assert b["h4"]["plateau_frac"] == 0.95 and b["h4"]["min_count"] == 8 and len(b["h4"]["start_dates"]) == 8
    assert b["h6"]["called"] == [[1.5, 0.5], [1.75, 0.25]] and b["h6"]["not_called"] == [[1.25, 0.25], [1.25, 0.3], [1.25, 0.5]]


def test_headline_of_the_nine():
    got = {n: (round(v["headline"]["cagr"], 3), round(v["headline"]["sharpe"], 3), round(v["headline"]["max_drawdown"], 3))
           for n, v in SUMMARY["strategies"].items()}
    assert got == {"GH": (0.126, 0.682, -0.337), "BAL": (0.123, 0.675, -0.319), "MF": (0.119, 0.653, -0.302), "CORE": (0.122, 0.672, -0.315),
                   "ARGMAX": (0.122, 0.686, -0.302), "NTSX4": (0.111, 0.659, -0.302), "NO_ZROZ": (0.135, 0.606, -0.46),
                   "EW": (0.117, 0.678, -0.267), "SPY": (0.081, 0.402, -0.551)}
    assert SUMMARY["window"] == ["2000-01-03", "2026-11-27"]


def test_registered_trials_match_the_ledger():
    import csv

    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in rows if r["study"] == META["slug"]) == META["n_trials"] == 248
    assert SUMMARY["n_trials"] == META["n_trials"] and SUMMARY["n_trials_family"] == META["n_trials_family"] == 254
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"] == META["n_trials"] + sum(META["legacy_trials"].values())
    legacy = {r["study"].removeprefix("legacy "): int(r["n_configs"]) for r in rows if r["study"].startswith("legacy ")}
    assert legacy == META["legacy_trials"]
    for item in SUMMARY["strategies"].values():
        if "gates" in item:
            assert item["gates"]["detail"]["dsr"]["n_trials_family"] == META["n_trials_family"]


def test_the_simplex_has_231_nodes_and_the_core_is_one_of_them():
    nodes = SUMMARY["simplex"]["nodes"]
    assert len(nodes) == 231
    core = [n for n in nodes if (n["GDE"], n["RSST"], n["ZROZ"]) == (0.35, 0.4, 0.25)]
    assert len(core) == 1
    assert core[0]["sharpe"] == pytest.approx(SUMMARY["strategies"]["CORE"]["headline"]["sharpe"], abs=1e-9)   # same curve, same Sharpe
    assert core[0]["cagr"] == pytest.approx(SUMMARY["strategies"]["CORE"]["headline"]["cagr"], abs=1e-9)
    assert list(SUMMARY["simplex"]["by_start"]) == [str(d) for d in META["bars"]["h4"]["start_dates"]]
    assert [d for d, v in SUMMARY["simplex"]["by_start"].items() if not v["core_in"]] == ["2012-01-03", "2014-01-02"]


def test_the_dial_is_monotone_with_a_flat_calmar_and_ntsx_does_not_go_out():
    h = {n: SUMMARY["strategies"][n]["headline"] for n in ("GH", "BAL", "MF", "NTSX4")}
    assert h["GH"]["cagr"] > h["BAL"]["cagr"] > h["MF"]["cagr"] and h["GH"]["max_drawdown"] < h["BAL"]["max_drawdown"] < h["MF"]["max_drawdown"]
    assert SUMMARY["dial"]["calmar_range"] == pytest.approx(0.017, abs=5e-4)
    assert h["NTSX4"]["sharpe"] > h["MF"]["sharpe"] and h["NTSX4"]["cagr"] < h["MF"]["cagr"]
    assert sum(d["against_sharpe"] > d["portfolio_sharpe"] for d in SUMMARY["ntsx"]["by_start"].values()) == 2


def test_the_margin_is_never_called_on_the_monthly_reset_path_at_the_registered_points():
    calls = SUMMARY["margin"]["base"]["calls"]
    for mix in ("GH", "BAL", "MF"):
        for L, m in ((1.5, 0.5), (1.75, 0.25), (1.25, 0.25), (1.25, 0.3), (1.25, 0.5)):
            assert calls[mix][str(L)][str(m)]["path"]["call_date"] is None
        assert calls[mix]["1.75"]["0.5"]["path"]["call_date"] is not None             # the post's 1.75x / 50% rule does call
        assert calls[mix]["1.5"]["0.5"]["heuristic_called"] and not calls[mix]["1.25"]["0.5"]["heuristic_called"]
    assert SUMMARY["margin"]["base"]["worst_month_drop"]["GH"] == pytest.approx(-0.216, abs=5e-4)


def test_er_rule_measured_matches_the_registration():
    reg = META["costs"]["er_result"]
    for fund, r in SUMMARY["er_rule"]["rules"].items():
        assert r["deducted"] == reg[fund]["deducted"], fund
        assert r["corr"] == pytest.approx(reg[fund]["corr"], abs=6e-5), fund
        assert r["cagr_gap"] == pytest.approx(reg[fund]["cagr_gap"], abs=6e-5), fund
        assert r["er"] == META["costs"]["er"][fund]


def test_rsst_construction_measured_matches_the_registration():
    reg, got = META["datasets"]["rsst_construction"], SUMMARY["rsst_proxy"]["construction"]
    for leg, beta in reg["betas"].items():
        assert got["betas"][leg] == pytest.approx(beta, abs=6e-4), leg
    assert got["r2"] == pytest.approx(reg["r2"], abs=6e-4) and got["r2_mf_part_only"] == pytest.approx(reg["r2_mf_part_only"], abs=6e-3)
    assert got["residual_vs_raw_formula"]["mean_per_year"] == pytest.approx(reg["residual_vs_raw_formula"]["mean_per_year"], abs=1e-4)
    assert got["corr_with_raw_formula"] == pytest.approx(reg["corr_with_raw_formula"], abs=6e-5)
    assert got["cagr"]["RSSTSIM"] == pytest.approx(reg["cagr"]["RSSTSIM"], abs=6e-5)


def test_parity_cells_within_tolerance():
    def count(cells):
        flat = [v for c in cells for v in c.values()]
        return sum(flat), len(flat)
    p43 = SUMMARY["parity"]["post_43"]["portfolios"]
    assert count([n[k] for n in p43.values() for k in ("within_tolerance", "within_tolerance_44") if k in n]) == (22, 24)
    assert count([n["within_tolerance"] for n in SUMMARY["parity"]["post_44"].values()]) == (14, 15)
    assert [n for n, v in SUMMARY["parity"]["post_44"].items() if not v["within_tolerance"]["cagr"]] == ["50/25/25"]
    simplex = SUMMARY["parity"]["post_43"]["simplex"]
    assert simplex["argmax"] == run.POST44_SIMPLEX["argmax"] and simplex["plateau_n"] == 62


def test_gates_ran_all_seven_for_the_gated_portfolios_only():
    for n, item in SUMMARY["strategies"].items():
        if n in run.GATED:
            assert set(item["gates"]["passes"]) == set(META["validation"]), n
            assert item["gates"]["detail"]["pbo"]["n_configs"] == 231
        else:
            assert "gates" not in item


def test_figures_exist():
    for name in FIGURES:
        assert (STUDY / "assets" / f"{name}.png").stat().st_size > 10_000


REPORT = (STUDY / "REPORT.md").read_text()


@pytest.mark.parametrize("table", run.TABLES, ids=lambda t: t.__name__)
def test_report_tables_match_results(table):
    assert table(SUMMARY) in REPORT


def test_report_frame_and_figures():
    for heading in ("## Why", "## Data & method", "## Robustness", "## What changed vs the original post", "## Conclusion / what I'd run",
                    "## Caveats", "## Reproduce", "## References"):
        assert heading in REPORT
    for name in FIGURES:
        assert f"assets/{name}.png" in REPORT
    for fund in ("GDE", "RSST", "ZROZ"):
        assert f"**{fund}**" in REPORT


def test_prose_quotes_the_verdicts():
    tldr = REPORT.split("**TL;DR**", 1)[1].split("\n## ", 1)[0]
    s = SUMMARY["strategies"]
    h = {n: s[n]["headline"] for n in s}
    for n in ("CORE", "SPY"):
        assert f"{h[n]['cagr']:.2%}" in tldr
    assert f"{s['CORE']['dual_vs_spy']['cagr_gap'] * 100:.2f}" in tldr and f"{s['CORE']['dual_vs_spy']['drawdown_gap'] * 100:.1f}" in tldr
    t = SUMMARY["h3_test"]
    assert f"{t['p_jkm']:.4f}" in tldr and f"{1 - t['p_diff_pos']:.4f}" in tldr and f"{t['diff']:.3f}" in tldr
    assert f"{t['ci95'][0]:.3f}" in tldr and f"{t['ci95'][1]:.3f}" in tldr
    for n in ("GH", "BAL", "MF"):
        assert f"{h[n]['cagr']:.2%}" in tldr and f"{h[n]['calmar']:.3f}" in tldr
    assert f"{SUMMARY['dial']['calmar_range']:.3f}" in tldr
    for n in ("NTSX4", "MF"):
        assert f"{h[n]['sharpe']:.3f}" in tldr
    assert f"{(h['MF']['cagr'] - h['NTSX4']['cagr']) * 100:.2f}" in tldr
    by = SUMMARY["simplex"]["by_start"]
    assert f"{by['2012-01-03']['core_ratio']:.3f}" in tldr and f"{by['2014-01-02']['core_ratio']:.3f}" in tldr
    best = SUMMARY["simplex"]["base"]["argmax"]
    assert f"GDE {best['GDE'] * 100:.0f} / RSST {best['RSST'] * 100:.0f} / ZROZ {best['ZROZ'] * 100:.0f}" in tldr
    acc = SUMMARY["margin"]["base"]["accounts"]["GH"]
    assert f"{acc['1.0']['sharpe']:.3f} to {acc['2.0']['sharpe']:.3f}" in tldr and f"{acc['2.0']['cagr']:.1%}" in tldr
    assert f"{-SUMMARY['margin']['base']['worst_month_drop']['GH'] * 100:.1f}%" in tldr
    g = [s[n]["gates"]["detail"]["dsr"]["p_value_family"] for n in ("GH", "BAL", "MF", "CORE", "ARGMAX", "NTSX4")]
    assert f"{min(g):.3f} to {max(g):.3f}" in tldr and f"{s['SPY']['gates']['detail']['dsr']['p_value_family']:.3f}" in tldr
    assert f"{s['CORE']['gates']['detail']['pbo']['pbo']:.3f}" in tldr
    assert not any(v["gates"]["overall_pass"] for v in s.values() if "gates" in v)


def test_prose_quotes_the_parity_counts():
    assert "13 of the 15" in REPORT and "22 of 24" in REPORT and "14 of 15" in REPORT
    assert f"{SUMMARY['parity']['post_44']['50/25/25']['headline']['cagr']:.2%}" in REPORT


def test_prose_quotes_the_rsst_construction_and_the_long_window():
    c = SUMMARY["rsst_proxy"]["construction"]
    assert f"{c['r2']:.3f}" in REPORT and f"{c['corr_with_raw_formula']:.3f}" in REPORT
    assert f"{SUMMARY['rsst_proxy']['tracking']['rsstsim']['tracking_error_monthly']:.2%}" in REPORT
    lw = SUMMARY["long_window"]["portfolios"]
    assert f"{lw['CORE']['headline']['cagr']:.2%}" in REPORT and f"{lw['CORE']['rolling_dual']['10']['share']:.1%}" in REPORT


def test_the_legacy_rejections_are_named_as_trials():
    for name in META["legacy_trials"]:
        assert name in REPORT


def test_the_plateau_failure_depends_on_the_sharpe_convention_and_the_report_says_so():
    by = SUMMARY["simplex"]["by_start"]
    assert all(v["rf0"]["core_in"] for v in by.values())                                         # the post's convention: 8 of 8
    assert all(v["rf0"]["core_in"] for v in SUMMARY["parity"]["post_43"]["simplex"]["by_start"].values())
    assert [d for d, v in SUMMARY["parity"]["post_43"]["simplex"]["by_start"].items() if not v["excess"]["core_in"]] == ["2012-01-03", "2014-01-02"]
    tldr = REPORT.split("**TL;DR**", 1)[1].split("\n## ", 1)[0]
    assert f"{by['2012-01-03']['rf0']['core_ratio']:.3f}" in tldr and f"{by['2014-01-02']['rf0']['core_ratio']:.3f}" in tldr
    assert f"{2 * SUMMARY['h3_test']['p_jkm']:.3f}" in tldr                                      # the two-sided p, which would not reject


def test_the_long_window_inverts_the_dial_and_the_report_says_so():
    lw = SUMMARY["long_window"]["portfolios"]
    assert lw["GH"]["headline"]["cagr"] < lw["BAL"]["headline"]["cagr"] < lw["MF"]["headline"]["cagr"]
    assert f"{lw['MF']['headline']['cagr']:.2%}" in REPORT and f"{lw['GH']['headline']['cagr']:.2%}" in REPORT
    assert f"{lw['CORE']['to_post_44']['cagr']:.2%}" in REPORT


def test_the_parity_ranking_of_ntsx_against_mf_is_reported():
    p = SUMMARY["parity"]["post_43"]["portfolios"]
    assert p["NTSX4"]["headline"]["sharpe"] > p["MF"]["headline"]["sharpe"]
    assert f"{p['NTSX4']['headline']['sharpe']:.3f} against {p['MF']['headline']['sharpe']:.3f}" in REPORT


def test_the_held_loan_table_lists_every_maintenance_requirement_that_calls():
    gh = SUMMARY["margin"]["base"]["calls"]["GH"]["2.0"]["0.3"]["held"]
    assert gh["call_date"] == "2002-07-23" and "| GH | 2.00x | 30% | 2002-07-23 |" in REPORT
