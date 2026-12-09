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
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials"]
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


REPORT = (STUDY / "REPORT.md").read_text()


@pytest.mark.parametrize("table", run.TABLES, ids=lambda t: t.__name__)
def test_report_tables_match_results(table):
    assert table(SUMMARY) in REPORT


def test_prose_quotes_the_verdicts():
    tldr = REPORT.split("**TL;DR**", 1)[1].split("\n## ", 1)[0]
    s = SUMMARY["strategies"]
    h = {n: s[n]["headline"] for n in s}
    assert f"{h['B4']['cagr']:.2%}" in tldr and f"{h['SPY']['cagr']:.2%}" in tldr and f"{h['L1']['cagr']:.2%}" in tldr
    assert f"{s['B4']['dual_vs_spy']['cagr_gap'] * 100:.2f}" in tldr and f"{s['B4']['dual_vs_spy']['drawdown_gap'] * 100:.1f}" in tldr
    assert f"{s['L1']['dual_vs_spy']['cagr_gap'] * -100:.2f}" in tldr
    assert f"{h['L1']['sharpe']:.3f}" in tldr and f"{h['B4']['sharpe']:.3f}" in tldr
    t = SUMMARY["h3_test"]
    assert f"{t['p_jkm']:.4f}" in tldr and f"{1 - t['p_diff_pos']:.4f}" in tldr and f"{t['diff']:.3f}" in tldr
    d = s["B4"]["rolling_dual"]
    assert f"{d['10']['share']:.1%}" in tldr and f"{d['20']['share']:.1%}" in tldr and f"{d['10']['drawdown_only']:.1%}" in tldr
    assert f"{s['B4']['periods']['since_2010']['dual_vs_spy']['cagr_gap'] * -100:.2f}" in tldr
    for u in ("B4", "B2", "T1"):
        w = SUMMARY["walk_forward"][u]
        assert f"{w['static']['sharpe']:.3f}" in tldr and f"{w['walk_forward']['sharpe']:.3f}" in tldr


def test_prose_quotes_the_parity_counts():
    assert "16 of 16" in REPORT and "18 of 18" in REPORT
    assert f"{SUMMARY['parity']['rebalance_delta']['50/25/25']['delta'] * -100:.1f} points" in REPORT


def test_prose_quotes_the_rsst_stand_in_and_the_gates():
    p = SUMMARY["rsst_proxy"]
    assert f"{p['kmlm']['cagr_sim']:.2%}" in REPORT and f"{p['kmlm']['cagr_real']:.2%}" in REPORT
    assert f"{p['kmlm']['tracking_error_monthly']:.1%}" in REPORT and f"{p['dbmf70_kmlm30']['tracking_error_monthly']:.1%}" in REPORT
    g = {n: v["gates"] for n, v in SUMMARY["strategies"].items()}
    assert all(x["overall_pass"] for x in g.values())
    assert [n for n, x in g.items() if not x["passes"]["oos_block"]] == ["T1", "50/25/25"]
    assert not any(x["passes"]["forward_stress"] for x in g.values())
    assert SUMMARY["strategies"]["B4"]["gates"]["detail"]["oos_block"]["return"] == pytest.approx(0.0052, abs=5e-5)


def test_what_changed_lists_the_posts_numbers():
    section = REPORT.split("## What changed vs the original post", 1)[1].split("\n## ", 1)[0]
    for post in (run.POST57, run.POST58):
        for row in post.values():
            for k, v in zip(run.KEYS, row):
                if v is not None:
                    assert run._cell(k, v) in section, (k, v)
    for number in ("0.940", "0.879", "11.00%", "-29.60%"):
        assert number in section, number


def test_report_frame_and_figures():
    for heading in ("## Why", "## Data & method", "## Robustness", "## What changed vs the original post", "## Conclusion / what I'd run",
                    "## Caveats", "## Reproduce", "## References"):
        assert heading in REPORT
    for name in FIGURES:
        assert f"assets/{name}.png" in REPORT
    for fund in ("NTSX", "GDE", "RSST", "ZROZ"):
        assert f"**{fund}**" in REPORT


def test_the_rsst_cost_diagnostic_flips_the_rank_but_not_the_bars():
    d = SUMMARY["rsst_er_sensitivity"]
    assert d["rsst_er"] == pytest.approx(META["costs"]["er"]["RSST"] - META["costs"]["er"]["KMLM"])
    assert max(d["sharpe"], key=d["sharpe"].get) == "B4" and max(SUMMARY["h3_rank"], key=SUMMARY["h3_rank"].get) == "L1"
    assert d["b4_shares"]["10"] < META["bars"]["h4"]["min_share"] and d["b4_shares"]["20"] == 1.0
    tldr = REPORT.split("**TL;DR**", 1)[1].split("\n## ", 1)[0]
    assert f"{d['sharpe']['B4']:.3f}" in tldr and f"{d['b4_shares']['10']:.1%}" in tldr


def test_h3_is_reported_as_one_sided_with_its_interval():
    lo, hi = SUMMARY["h3_test"]["ci95"]
    assert lo < 0 < hi
    tldr = REPORT.split("**TL;DR**", 1)[1].split("\n## ", 1)[0]
    assert f"{lo:.3f}" in tldr and f"{hi:.3f}" in tldr and "one-sided" in tldr


def test_the_post_formula_diagnostic_is_reported_and_leaves_the_conclusion():
    d = SUMMARY["post_formula"]
    assert d["rsst_er"] == pytest.approx(META["costs"]["er"]["RSST"] + 2.0)
    assert all(p["dual_vs_spy"]["dual"] for p in d["portfolios"].values())
    t = d["tracking"]
    assert f"{t['cagr_sim']:.2%}" in REPORT and f"{t['cagr_real']:.2%}" in REPORT and f"{t['corr']:.4f}" in REPORT
    b4 = d["portfolios"]["B4"]
    assert f"{b4['cagr']:.2%}" in REPORT and f"{b4['max_drawdown']:.1%}" in REPORT and f"{b4['sharpe']:.3f}" in REPORT
    assert SUMMARY["verdicts"] == {"H1": True, "H2": False, "H3": False, "H4": False, "H5": True}      # diagnostics move no bar
