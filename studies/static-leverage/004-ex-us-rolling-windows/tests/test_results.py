"""The committed results back the report: bars recomputed from meta.yaml, the ledger, the parity, the registered rules met, the figures."""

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
FIGURES = ("fig01-growth-and-ratio", "fig02-scoreboard", "fig03-wealth-ratio", "fig04-leadership", "fig05-mix-heatmap", "fig06-underwater", "fig07-correlation", "fig08-cape",
           "fig09-stacked", "fig10-global-60-30-10", "fig11-applied-relative", "fig12-applied-underwater")
VERDICTS = {f"H{i}": True for i in range(1, 8)}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"portfolio": "VXUS", "against": "SPY", "metric": "cagr", "h10_share": [0.30, 0.50], "h30_share_max": 0.10}
    assert b["h2"]["pair"] == ["VTI", "VXUS"] and b["h2"]["p_min"] == 0.05 and (b["h2"]["block_mean_months"], b["h2"]["draws"]) == (12, 10000)
    assert b["h3"]["mixes"] == [0, 20, 40, 60, 80, 100] and b["h3"]["vxus_h10_smaller_dd_share_max"] == 0.25
    assert b["h4"] == {"mix": 20, "horizon": 10, "median_gap": "negative", "p10_gap": "positive"}
    assert b["h5"] == {"horizon": 10, "spearman_range": [-0.3, 0.3]}
    assert b["h6"] == {"portfolio": "CURRENT", "against": "G60", "min_cagr_gap": 0.02, "min_drawdown_gap": 0.0}
    assert b["h7"]["pairs"] == [["US_MIRROR", "G60"], ["MIRROR_GDE30", "G60_GDE30"]]
    assert b["horizons"] == [1, 3, 5, 10, 15, 20, 30] and b["regime_min_starts"] == 12


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in rows if r["study"] == META["slug"]) == META["n_trials"] == 14
    assert SUMMARY["n_trials"]["total"] == META["n_trials"] and SUMMARY["n_trials_family"] == META["n_trials_family"] == 22
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"] == META["n_trials"] + sum(META["legacy_trials"].values())
    assert SUMMARY["n_trials"]["configurations"] == list(run.C.CONFIGURATIONS) and SUMMARY["n_trials"]["legacy"] == 8
    for n, item in SUMMARY["applied"]["strategies"].items():
        if "gates" in item:
            assert item["gates"]["detail"]["dsr"]["n_trials_family"] == META["n_trials_family"], n
            assert item["gates"]["detail"]["pbo"]["n_configs"] == 8, n


def test_the_panel_and_the_applied_window_are_the_registered_ones():
    assert SUMMARY["window"] == {"rolling": ["1969-12-31", "2026-10-30"], "applied": ["1999-12-31", "2026-11-27"]}
    assert SUMMARY["rolling"]["n_months"] == 682 and SUMMARY["rolling"]["years"] == pytest.approx(56.83, abs=0.01)


def test_headline_of_the_rolling_funds_and_the_scoreboard():
    h = SUMMARY["rolling"]["headline"]
    assert {n: (round(v["cagr"], 4), round(v["max_drawdown"], 3)) for n, v in h.items() if n in ("VTI", "VXUS", "VT", "SPY")} == {
        "VTI": (0.1101, -0.554), "VXUS": (0.0874, -0.614), "VT": (0.1015, -0.583), "SPY": (0.1107, -0.551)}
    sb = SUMMARY["rolling"]["scoreboard"]["SPY"]["VXUS"]
    assert [round(sb[str(k)]["share_cagr"], 2) for k in (1, 10, 20, 30)] == [0.42, 0.40, 0.11, 0.0]
    assert sb["10"]["n_windows"] == 563 and sb["30"]["independent"] == 1.9
    p = SUMMARY["rolling"]["premium"]["VTI-VXUS 1970-2026"]
    assert (round(p["premium"], 4), round(p["p"], 3), p["n_months"]) == (0.0207, 0.259, 682) and p["ci_low"] < 0 < p["ci_high"]
    assert SUMMARY["rolling"]["premium"]["VTI-VXUS 1994-2026"]["post_hoc"] is True


def test_h4_reads_the_floor_of_the_mix_and_the_paired_median():
    m = SUMMARY["rolling"]["mix_deltas"]["M80_20"]["10"]
    assert m["cagr_median"] < 0 < m["cagr_p10_level"] and m["cagr_p10"] < 0          # the paired percentile is negative; the registered wording is the floor
    assert round(100 * m["cagr_p10_level"], 2) == 0.26


def test_headline_of_the_applied_portfolios():
    st = SUMMARY["applied"]["strategies"]
    got = {n: (round(v["headline"]["cagr"], 4), round(v["headline"]["sharpe"], 3), round(v["headline"]["max_drawdown"], 3)) for n, v in st.items()}
    assert got == {"G60": (0.0997, 0.489, -0.517), "G60_BETA": (0.0867, 0.426, -0.53), "US_MIRROR": (0.1206, 0.568, -0.482), "G60_GDE30": (0.116, 0.561, -0.492),
                   "MIRROR_GDE30": (0.1312, 0.618, -0.463), "CURRENT": (0.1364, 0.603, -0.422), "SPY": (0.0811, 0.4, -0.551), "VT": (0.067, 0.334, -0.583)}


def test_the_gates_are_the_five_required_ones_and_the_overall_is_recomputed():
    for n, item in SUMMARY["applied"]["strategies"].items():
        if "gates" in item:
            assert item["gates"]["overall_pass"] == all(item["gates"]["passes"][g] for g in run.REQUIRED), n
    assert [n for n, v in SUMMARY["applied"]["strategies"].items() if v.get("gates", {}).get("overall_pass")] == ["MIRROR_GDE30"]


def test_the_parity_with_the_draft_and_the_legacy_study_is_recorded():
    d = SUMMARY["parity"]["draft"]
    assert d["window"] == ["1969-12-31", "2026-09-30"] and (d["n_within"], d["n"]) == (104, 110)
    assert {c["cell"] for c in d["cells"] if not c["within"]} == {"VT CAGR above SPY, 20y", "VT CAGR above SPY, 30y", "VT wealth ratio median, 20y", "VT wealth ratio median, 30y",
                                                                  "$10k final, VT ($ million)", "p VTI-VT 1970-2026"}        # the draft's VT is the site's own series, not in the store
    g = SUMMARY["parity"]["legacy_global"]
    assert g["window"] == ["1999-12-31", "2026-09-30"] and g["rows"]["G60_GDE30"]["within"]["cagr"] is True
    assert g["decisions"]["CURRENT_to_G60"] == pytest.approx(-0.0393, abs=1e-4)


def test_the_sleeve_and_the_stand_in_funds_are_recorded():
    a = SUMMARY["applied"]
    assert a["info"]["avem_first"] == "2019-09-19" and a["info"]["er_pre"]["UPRO"] == 0.91
    assert 0.5 < a["sleeve"]["share_days_on_upro"] < 0.9 and a["sleeve"]["switches"] > 10
    assert SUMMARY["stacked"]["by_construction"] is True and SUMMARY["stacked"]["trend_leg_correlation"] == pytest.approx(1.0, abs=1e-9)


def test_the_stand_in_variants_keep_the_signs_of_h6_and_h7():
    v = SUMMARY["robustness"]["applied_variants"]
    assert set(v) == {"base", "SPMO intercept zero", "since 2019-09-26"}
    for k, x in v.items():
        assert x["mirror_minus_g60"] > 0 and x["mirror_gde30_minus_g60_gde30"] > 0 and x["current_minus_g60"] > 0.02, k
    assert round(100 * v["SPMO intercept zero"]["mirror_minus_g60"], 2) == 1.81 and round(100 * v["since 2019-09-26"]["mirror_minus_g60"], 2) == 2.23


def test_the_vxussim_lag_is_the_registered_one():
    for period, want in META["datasets"]["vxussim_lag"].items():
        assert SUMMARY["vxussim_lag"][period] == pytest.approx(want, abs=1e-3), period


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
    r, a = SUMMARY["rolling"], SUMMARY["applied"]
    st, p = a["strategies"], r["premium"]["VTI-VXUS 1970-2026"]
    quoted = [f"{r['headline']['VTI']['cagr']:.2%}", f"{r['headline']['VXUS']['cagr']:.2%}", f"{r['headline']['SPY']['cagr']:.2%}", f"{p['premium'] * 100:+.2f}",
              f"{p['p']:.3f}", f"{p['years_needed']:.0f}", f"{r['correlation']['last']:.2f}", f"{r['cape']['spearman']:+.2f}", f"{r['vxus_over_vti']['peak']:.2f}",
              f"{r['mix_deltas']['M80_20']['10']['cagr_p10_level'] * 100:+.2f}", f"{r['mix_deltas']['M80_20']['10']['cagr_p10'] * 100:+.2f}",
              f"{st['G60']['headline']['cagr']:.2%}", f"{st['CURRENT']['headline']['cagr']:.2%}", f"{st['US_MIRROR']['headline']['cagr']:.2%}",
              f"{st['MIRROR_GDE30']['headline']['cagr']:.2%}", f"{st['G60_GDE30']['headline']['cagr']:.2%}", f"{st['CURRENT']['headline']['max_drawdown']:.1%}",
              f"{st['G60']['headline']['max_drawdown']:.1%}", f"{st['MIRROR_GDE30']['gates']['detail']['dsr']['p_value_family']:.3f}",
              f"{st['G60']['gates']['detail']['dsr']['p_value_family']:.3f}", f"{st['CURRENT']['gates']['detail']['dsr']['p_value_family']:.3f}",
              *(f"{v['diff']:+.3f}" for v in a["h7_sharpe_diff"].values()), *(f"{v['p_jkm']:.3f}" for v in a["h7_sharpe_diff"].values()),
              f"{SUMMARY['parity']['draft']['n_within']} of {SUMMARY['parity']['draft']['n']}", f"{SUMMARY['parity']['legacy_global']['decisions']['CURRENT_to_G60'] * 100:.2f}"]
    assert [q for q in quoted if q not in report] == []
    assert "status: published" in report and "origin_post" not in report
