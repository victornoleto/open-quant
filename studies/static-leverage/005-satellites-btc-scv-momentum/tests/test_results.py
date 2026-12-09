"""The committed results back the report: bars recomputed from meta.yaml, the ledger, the data checks, the headline numbers, the Monte Carlo cap, the gates, the parity, the figures."""

import csv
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
FIGURES = ("fig01-growth-btc", "fig02-drawdowns", "fig03-btc-grid", "fig04-cagr-vs-mdd", "fig05-rolling5y-vs-b4", "fig06-mc-tail-rule", "fig07-mc-gain", "fig08-btc-role", "fig09-no-btc-2000")
VERDICTS = {"H1": False, "H2": True, "H3": False, "H4": False, "H5": False, "H6": False, "H7": True, "H8": True}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"window": "btc", "portfolio": "B4_BTC5", "against": "B4", "cagr_gain_min": 0.010, "sharpe_higher": True, "mdd_worse_max": 0.02}
    assert b["h2"] == {"window": "btc", "neutral": "B4_BTC5N", "share_max": 0.5}
    assert b["h3"] == {"base": "B4", "horizon_years": 10, "scenarios": ["S2", "S3", "S4", "S5"], "p5_cagr_worse_max": 0.005, "p_mdd40_up_max": 0.05, "expected_cap": 0.0}
    assert b["h4"] == {"window": "btc", "portfolio": "SAT", "against": "B4_BTC5"} and b["h5"] == {"window": "no_btc", "portfolio": "FAC", "against": "B4"}
    assert b["h6"] == {"window": "no_btc", "portfolios": ["B4_SCV10", "B4_MOM10"], "against": "B4", "p_min": 0.80}
    assert b["h7"] == {"window": "btc", "portfolio": "SAT_ZROZ", "against": "SAT", "mdd_deeper_min": 0.02}
    assert b["h8"]["quantile"] == 0.01 and b["h8"]["corr_min"] == 0.20 and str(b["h8"]["corr_from"]) == "2020-01-02"
    assert b["bootstrap"] == {"block_mean": 63, "draws": 5000, "ci": 0.90, "kind": "stationary", "seed": 0}
    assert META["montecarlo"]["paths"] == 5000 and META["montecarlo"]["horizon_years"] == 10 and META["montecarlo"]["block_mean"] == 21


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in rows if r["study"] == META["slug"]) == META["n_trials"] == 22
    assert SUMMARY["n_trials"]["total"] == META["n_trials"] and SUMMARY["n_trials_family"] == META["n_trials_family"] == 57 and len(rows) == 3
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"]
    assert SUMMARY["n_trials"]["configurations"] == list(run.C.CONFIGURATIONS)
    for n in run.GATE_NAMES:
        assert SUMMARY["gates"][n]["detail"]["dsr"]["n_trials_family"] == META["n_trials_family"], n
        assert SUMMARY["gates"][n]["detail"]["pbo"]["n_configs"] == 16, n
    assert SUMMARY["gates"]["pbo_configurations"] == list(run.C.WEIGHTS) and len(SUMMARY["gates"]["pbo_configurations"]) == 16


def test_the_data_checks_match_the_registered_first_dates():
    d = SUMMARY["data"]
    assert {k: v for k, v in d["first_date"].items() if k in META["datasets"]["first_dates"]} == {k: str(v) for k, v in META["datasets"]["first_dates"].items()}
    assert d["last_session"] == str(META["datasets"]["last_session"]) == "2026-11-27"
    assert d["filled_sessions"] == {} and d["bitcoin_first_return"] == "2014-09-18"
    assert {f: x["deducted"] for f, x in d["er_rule"].items()} == {"GDE": 0.0, "ZROZ": 0.0, "AVUV": 0.0}      # the simulated series already carry their cost


def test_the_windows_are_the_registered_ones():
    assert SUMMARY["btc"]["window"] == ["2014-09-17", "2026-11-27"] and SUMMARY["no_btc"]["window"] == ["2000-01-03", "2026-11-27"]
    assert SUMMARY["data"]["n_sessions"] == {"btc": 3068, "no_btc": 6767, "post_2010": 3971, "post_btc": 2923, "post_2000": 6622}
    assert [r["engine"]["window"] for r in SUMMARY["parity"]["runs"] if r["window_key"] == "post_btc"][0] == ["2014-09-17", "2026-05-01"]


def test_headline_of_both_windows():
    b, n = SUMMARY["btc"]["headline"], SUMMARY["no_btc"]["headline"]
    assert {k: (round(b[k]["cagr"], 4), round(b[k]["max_drawdown"], 3), round(b[k]["sharpe"], 3)) for k in ("B4", "B4_BTC5", "SAT", "SAT_ZROZ", "FAC", "SPY")} == {
        "B4": (0.1166, -0.264, 0.710), "B4_BTC5": (0.1447, -0.290, 0.843), "SAT": (0.1695, -0.301, 0.947), "SAT_ZROZ": (0.1813, -0.337, 0.973), "FAC": (0.1350, -0.281, 0.811), "SPY": (0.1313, -0.337, 0.773)}
    assert {k: (round(n[k]["cagr"], 4), round(n[k]["max_drawdown"], 3), round(n[k]["sharpe"], 3)) for k in ("B4", "FAC", "B4_SCV10", "B4_MOM10", "SPY")} == {
        "B4": (0.1114, -0.302, 0.718), "FAC": (0.1178, -0.378, 0.739), "B4_SCV10": (0.1129, -0.331, 0.732), "B4_MOM10": (0.1109, -0.318, 0.726), "SPY": (0.0815, -0.551, 0.466)}
    assert set(b) == set(run.HIST) and set(n) == set(run.NO_BTC)
    g = SUMMARY["grid"]
    assert [round(v["cagr_gain"], 4) for v in g.values()][:3] == [0.0, 0.0142, 0.0281]                  # more bitcoin, more return
    assert all(g[k]["btc_risk_share"] > 0 for k in g if k != "0")


def test_the_drift_block_and_the_bitcoin_role():
    d = SUMMARY["drift"]
    assert d["gain_b4_btc5n"] < 0.5 * d["gain_b4_btc5"] and round(d["share"], 2) == 0.36 and abs(d["btc_neutral_cagr"] - d["gold_cagr"]) < 1e-9
    r = SUMMARY["role"]
    assert r["whole"]["tail_beta"]["1%"]["beta"] > 0 and r["corr_from"]["corr"] >= META["bars"]["h8"]["corr_min"] and r["corr_from"]["from"] == "2020-01-02"
    assert set(r["by_sub_period"]) == set(META["windows"]["sub_periods"])


def test_the_zroz_stress_replaces_the_leg_by_cash():
    z = SUMMARY["zroz_stress"]
    assert set(z) == {"B4", "B4_BTC5", "SAT", "FAC"} and all(set(v) == {"base", "zroz_as_cash"} for v in z.values())
    assert {n: round(v["base"]["cagr"], 4) for n, v in z.items()} == {n: round(SUMMARY["btc"]["headline"][n]["cagr"], 4) for n in z}      # the base is the window's own number
    assert z["B4"]["zroz_as_cash"]["cagr"] > z["B4"]["base"]["cagr"]                                  # in this window long zero-coupon bonds cost return


def test_the_monte_carlo_cap_is_the_rule_applied_to_the_deltas():
    cfg = META["bars"]["h3"]
    for base in ("B4", "F5"):
        for y in ("10y", "16y"):
            blk = SUMMARY["montecarlo"][base][y]
            assert blk["n_paths"] == 5000 and blk["horizon_years"] == int(y[:-1])
            ok = {b: all(blk["deltas"][s][b]["p5_cagr"] >= -cfg["p5_cagr_worse_max"] - 1e-12 and blk["deltas"][s][b]["p_mdd40"] <= cfg["p_mdd40_up_max"] + 1e-12 for s in cfg["scenarios"]) for b in blk["deltas"]["S2"]}
            assert ok == blk["passes"] and blk["cap"] == max((float(b) for b, v in ok.items() if v), default=0.0)
    assert {b: SUMMARY["montecarlo"][b]["10y"]["cap"] for b in ("B4", "F5")} == {"B4": 0.025, "F5": 0.025} and SUMMARY["montecarlo"]["F5"]["16y"]["cap"] == 0.05
    assert SUMMARY["montecarlo"]["B4"]["10y"]["worth_it"] is True


def test_the_gates_are_the_five_required_ones_and_the_overall_is_recomputed():
    for n in run.GATE_NAMES:
        item = SUMMARY["gates"][n]
        assert item["overall_pass"] == all(item["passes"][g] for g in run.REQUIRED), n
    assert [n for n in run.GATE_NAMES if SUMMARY["gates"][n]["overall_pass"]] == []


def test_the_parity_with_the_post_is_recorded():
    p = SUMMARY["parity"]
    assert (p["n_comparable"], p["n_comparable_within"], p["n_window_differs"], p["n_window_differs_within"]) == (21, 6, 9, 1)
    assert {c["kind"] for c in p["cells"] if c["cell"].startswith(("B4_BTC5", "SAT"))} == {"window_differs"}
    spy = {c["cell"]: c["within"] for c in p["cells"] if c["cell"].startswith("SPY") and c["kind"] == "comparable"}
    assert spy["SPY cagr, post_2010"] and spy["SPY max_drawdown, post_2010"] and not spy["SPY sharpe, post_2010"]
    names = [c["cell"] for c in p["cells"]]
    assert len(names) == len(set(names)) and all("rebuilt" in c for c in p["cells"])


def test_the_robustness_variants_exist_and_leave_the_bars_where_they_are():
    r = SUMMARY["robustness"]
    assert set(r) == {"base", "no_cost", "cost_2x", "cost_3x", "d_plus_1", "yearly", "mom_alpha", "rsst_kmlm", "btc_no_fee"}
    assert r["base"]["flags"] == {"H1": False, "H4": False, "H5": False, "H6": False, "H7": True}
    assert all(v["flags"]["H7"] and not v["flags"]["H1"] and not v["flags"]["H5"] for v in r.values())
    assert r["mom_alpha"]["p_better_vs_b4"]["B4_MOM10"] < 0.80 and set(SUMMARY["relative"]) == {"btc", "no_btc"}


def test_the_figures_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000, f
    assert sorted(p.stem for p in (STUDY / "assets").glob("*.png")) == sorted(FIGURES)


def _blocks():
    text, out, name = (STUDY / "results/tables.md").read_text(), {}, None
    for line in text.split("\n"):
        if line.startswith("<!-- "):
            name = line[5:-4]
            out[name] = []
        elif name:
            out[name].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def test_every_table_of_the_report_is_the_one_of_the_run():
    report = (STUDY / "REPORT.md").read_text()
    blocks = _blocks()
    assert len(blocks) == len(run.TABLES) and all(t.__name__ in blocks for t in run.TABLES)
    assert [k for k, v in blocks.items() if v not in report] == []


def test_the_numbers_quoted_in_the_report_are_the_summary_ones():
    report = (STUDY / "REPORT.md").read_text()
    b, n, d, g = SUMMARY["btc"]["headline"], SUMMARY["no_btc"]["headline"], SUMMARY["drift"], SUMMARY["role"]
    mc, par, bs = SUMMARY["montecarlo"]["B4"]["10y"], SUMMARY["parity"], SUMMARY["bootstrap"]
    s4 = mc["deltas"]["S4"]["0.05"]["p_mdd40"]
    quoted = [f"{b['B4']['cagr']:.2%}", f"{b['B4_BTC5']['cagr']:.2%}", f"{b['SAT']['cagr']:.2%}", f"{b['SAT_ZROZ']['cagr']:.2%}", f"{n['FAC']['cagr']:.2%}", f"{n['B4']['cagr']:.2%}",
              f"{b['B4_BTC5']['max_drawdown']:.1%}", f"{n['FAC']['max_drawdown']:.1%}", f"{n['B4']['max_drawdown']:.1%}", f"{b['B4_BTC5']['sharpe']:.2f}", f"{b['SAT']['sharpe']:.2f}",
              f"{d['gain_b4_btc5'] * 100:+.2f}", f"{d['gain_b4_btc5n'] * 100:+.2f}", f"{d['share']:.0%}", f"{bs['btc']['B4_BTC5>B4']['p_better']:.3f}", f"{s4 * 100:+.2f}",
              f"{g['whole']['tail_beta']['1%']['beta']:+.2f}", f"{g['corr_from']['corr']:.2f}", f"{par['n_comparable_within']} are within tolerance", f"{mc['cap'] * 100:.1f}%"]
    assert [q for q in quoted if q not in report] == []
    assert round(b["B4"]["max_drawdown"] - b["B4_BTC5"]["max_drawdown"], 4) == 0.0254 and n["FAC"]["max_drawdown"] - n["B4"]["max_drawdown"] < -0.07
    assert "id: 1t343kn" in report and "second_post" in report and ("status: draft" in report or "status: published" in report)
    assert "**The earlier answer, \"bitcoin 0%" in report and "## What changed vs the original post" in report and "## Due diligence of the funds of the satellites" in report


def test_the_cap_without_the_joint_crash_and_the_daily_sharpe_quoted_in_the_report():
    report, cfg = (STUDY / "REPORT.md").read_text(), META["bars"]["h3"]
    for y, expected in (("10y", 0.075), ("16y", 0.05)):
        blk = SUMMARY["montecarlo"]["B4"][y]
        ok = [float(b) for b in blk["deltas"]["S2"] if all(blk["deltas"][s][b]["p5_cagr"] >= -cfg["p5_cagr_worse_max"] - 1e-12 and blk["deltas"][s][b]["p_mdd40"] <= cfg["p_mdd40_up_max"] + 1e-12 for s in ("S2", "S3", "S5"))]
        assert max(ok) == expected
    assert "the cap on B4 is 7.5% at 10 years and 5% at 16" in report
    s4_b4, s4_f5 = (SUMMARY["montecarlo"][b]["10y"]["deltas"]["S4"]["0.025"]["p_mdd40"] for b in ("B4", "F5"))
    assert (round(s4_b4 * 100, 1), round(s4_f5 * 100)) == (2.0, 2) and "+2.0 on B4 and +2 on F5" in report
    n = SUMMARY["no_btc"]["headline"]
    assert (f"{n['FAC']['sharpe_daily']:.3f}", f"{n['B4']['sharpe_daily']:.3f}") == ("0.650", "0.659") and "0.650 against 0.659" in report
    assert round((SUMMARY["montecarlo"]["B4"]["10y"]["deltas"]["S4"]["0.05"]["p_mdd40"] - 0.05) * 5000) == 13 and "13 paths of 5,000" in report
    z = SUMMARY["zroz_stress"]
    assert (round(z["SAT"]["zroz_as_cash"]["max_drawdown"], 3), round(z["FAC"]["zroz_as_cash"]["max_drawdown"], 3)) == (-0.312, -0.297) and "-31.2% against -30.1% and -29.7% against -28.1%" in report


def test_the_cap_does_not_depend_on_s2_and_the_f5_cap_without_the_joint_crash():
    cfg = META["bars"]["h3"]

    def cap(base, y, scenarios):
        d = SUMMARY["montecarlo"][base][y]["deltas"]
        return max((float(b) for b in d["S2"] if all(d[s][b]["p5_cagr"] >= -cfg["p5_cagr_worse_max"] - 1e-12 and d[s][b]["p_mdd40"] <= cfg["p_mdd40_up_max"] + 1e-12 for s in scenarios)), default=0.0)

    for base in ("B4", "F5"):
        for y in ("10y", "16y"):
            assert cap(base, y, ("S3", "S4", "S5")) == cap(base, y, ("S2", "S3", "S4", "S5")) and cap(base, y, ("S3", "S5")) == cap(base, y, ("S2", "S3", "S5"))
    assert (cap("F5", "10y", ("S2", "S3", "S5")), cap("F5", "16y", ("S2", "S3", "S5"))) == (0.05, 0.05)
    assert SUMMARY["btc"]["recovery"]["SAT"]["trough"] == "2020-03-20" and SUMMARY["btc"]["recovery"]["SAT_ZROZ"]["trough"] == "2020-03-23"
    assert {v["trough"] for v in SUMMARY["no_btc"]["recovery"].values()} == {"2009-03-09"}
    assert SUMMARY["gates"]["SPY"]["passes"]["cost_stress"] is False
