"""The committed results back the report: bars recomputed from meta.yaml, the ledger, the data checks, the proxy fits, the parity, the gates, the figures."""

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
FIGURES = ("fig01-growth-long", "fig02-rolling5y-diff", "fig03-calendar-diff", "fig04-drawdowns", "fig05-crash-2026", "fig06-active-correlation", "fig07-factor-premia",
           "fig08-quality-growth", "fig09-proxy-fit", "fig10-blends", "fig11-relative")
VERDICTS = {"H1": True, "H2": True, "H3": True, "H4": True, "H5": False, "H6": False, "H7": True, "H8": True, "H9": False}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"window": "long", "funds": ["SPMO", "MTUM"], "excess_cagr_min": 0.010, "pair_gap_abs_max": 0.010, "proxy_alpha": False}
    assert b["h2"]["gap_min"] == 0.020 and b["h2"]["years_all_spmo"] == [2021, 2022, 2023, 2024, 2025, 2026]
    assert b["h3"]["gap_min"] == 0.030 and len(b["h3"]["periods"]) == 2
    assert b["h4"]["spmo_mtum_top"] and b["h4"]["within_gt_cross"] and b["h4"]["large"] == ["SPMO", "MTUM", "FDMO", "JMOM"] and b["h4"]["small"] == ["VFMO", "PDP", "QMOM"]
    assert b["h5"]["fall_min"] == 0.10 and b["h5"]["spy_fall_max"] == 0.05 and len(b["h5"]["funds"]) == 8
    assert b["h6"] == {"window": "long", "blend": "BLEND_SM", "maxdd_no_deeper_than_best": True, "cagr_tolerance_vs_mean": 0.005}
    assert b["h7"] == {"factors": ["MOM", "RMW"], "t_min": 2.0}
    assert b["h8"]["crash_point"] == "early_nov" and b["h8"]["quality"] == ["QUAL", "SPHQ", "JQUA", "QGRO"]
    assert b["h9"]["quality_winner"] == "SPHQ" and b["h9"]["momentum_winner"] == "SPMO"
    assert b["bootstrap"] == {"block_mean": 63, "draws": 5000, "ci": 0.90, "kind": "stationary", "seed": 0}


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in rows if r["study"] == META["slug"]) == META["n_trials"] == 18
    assert SUMMARY["n_trials"]["total"] == META["n_trials"] and SUMMARY["n_trials_family"] == META["n_trials_family"] == 20 and len(rows) == 2
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"]
    assert SUMMARY["n_trials"]["configurations"] == list(run.C.CONFIGURATIONS)
    for n in run.GATE_NAMES:
        assert SUMMARY["gates"][n]["detail"]["dsr"]["n_trials_family"] == META["n_trials_family"], n
        assert SUMMARY["gates"][n]["detail"]["pbo"]["n_configs"] == 16, n
    assert SUMMARY["gates"]["pbo_configurations"] == [*run.PBO_FUNDS, *run.C.BLENDS] and len(SUMMARY["gates"]["pbo_configurations"]) == 16


def test_the_data_checks_match_the_registered_first_dates():
    d = SUMMARY["data"]
    assert {k: v for k, v in d["first_date"].items() if k in META["datasets"]["first_dates"]} == {k: str(v) for k, v in META["datasets"]["first_dates"].items()}
    assert d["last_session"] == str(META["datasets"]["last_session"]) == "2026-11-27"
    assert d["factors"]["MOM"][:2] == ["1926-11-03", "2026-09-30"] and d["factors"]["RMW"][:2] == ["1963-07-01", "2026-09-30"]
    assert d["filled_sessions"] == {"JMOM": ["2018-05-24"], "QMOM": ["2016-03-18", "2016-11-25"], "JQUA": ["2018-05-24"]}


def test_the_windows_are_the_registered_ones():
    assert SUMMARY["long"]["long"]["window"] == ["1994-06-01", "2026-11-27"] and SUMMARY["long"]["long_post"]["window"] == ["1994-06-01", "2026-11-12"]
    assert SUMMARY["long"]["live"]["window"] == ["2015-10-12", "2026-11-27"] and SUMMARY["etf8"]["window"] == ["2018-02-15", "2026-11-27"]
    assert SUMMARY["etf8"]["fmtm"]["window"] == ["2025-03-20", "2026-11-27"] and SUMMARY["quality"]["window"] == ["2018-09-12", "2026-11-27"]
    assert SUMMARY["oos141"]["window"] == ["2024-05-31", "2026-11-27"] and SUMMARY["parity"]["window_post_end"] == ["2015-10-12", "2026-11-12"]


def test_headline_of_the_long_window_and_of_the_live_one():
    h = SUMMARY["long"]["long"]["headline"]
    assert {n: (round(h[n]["cagr"], 4), round(h[n]["max_drawdown"], 3)) for n in ("SPMO", "MTUM", "SPY", "QUAL", "SPHQ")} == {
        "SPMO": (0.1320, -0.482), "MTUM": (0.1237, -0.466), "SPY": (0.1081, -0.552), "QUAL": (0.1091, -0.543), "SPHQ": (0.1042, -0.578)}
    live = SUMMARY["long"]["live"]["headline"]
    assert {n: round(live[n]["cagr"], 4) for n in ("SPMO", "MTUM", "SPY", "QUAL", "SPHQ")} == {"SPMO": 0.1679, "MTUM": 0.1341, "SPY": 0.1407, "QUAL": 0.1349, "SPHQ": 0.1387}
    b = SUMMARY["long"]["long"]["bootstrap"]
    assert all(v["draws"] == 5000 for v in b.values()) and {k: round(v["p_better"], 3) for k, v in b.items() if k in ("SPMO>SPY", "MTUM>SPY", "SPMO>MTUM")} == {
        "SPMO>SPY": 0.952, "MTUM>SPY": 0.835, "SPMO>MTUM": 0.879}


def test_the_proxy_fits_are_recorded_and_the_base_proxy_has_no_alpha():
    p = SUMMARY["proxy_check"]
    assert {k: (v["factor"], round(v["beta"], 3)) for k, v in p.items()} == {"SPMO": ("MOM", 0.313), "MTUM": ("MOM", 0.386), "QUAL": ("RMW", 0.075), "SPHQ": ("RMW", 0.142)}
    assert {k: v["er"] for k, v in p.items()} == run.C.ER
    assert p["SPMO"]["cagr_proxy_alpha"] > p["SPMO"]["cagr_proxy_base"] + 0.03           # the fitted alpha is the regime the base proxy leaves out


def test_the_crash_falls_are_recorded():
    f = SUMMARY["crash"]["falls"]
    assert {n: round(f[n]["early_nov"], 3) for n in ("SPMO", "MTUM", "SPY", "QUAL", "JQUA")} == {"SPMO": 0.241, "MTUM": 0.273, "SPY": 0.030, "QUAL": -0.001, "JQUA": -0.017}
    assert f["FDMO"]["late_jul"] < 0.10 and f["JMOM"]["late_jul"] < 0.10                   # why H5 fails


def test_the_gates_are_the_five_required_ones_and_the_overall_is_recomputed():
    for n in run.GATE_NAMES:
        item = SUMMARY["gates"][n]
        assert item["overall_pass"] == all(item["passes"][g] for g in run.REQUIRED), n
    assert [n for n in run.GATE_NAMES if SUMMARY["gates"][n]["overall_pass"]] == []


def test_the_parity_with_the_post_is_recorded():
    p = SUMMARY["parity"]
    assert (p["n_real"], p["n_real_within"], p["n_proxy"], p["n_proxy_within"]) == (103, 91, 26, 11)
    assert all(c["kind"] in ("real", "proxy") for c in p["cells"]) and all("rebuilt" in c for c in p["cells"])
    out = {c["cell"] for c in p["cells"] if c["within"] is False and c["kind"] == "proxy"}
    assert {"SPMO max drawdown, long", "prior record of the 5-year gap before 2021 (points)"} <= out
    names = [c["cell"] for c in p["cells"]]
    assert len(names) == len(set(names)), "each comparison is counted once"
    assert {c["kind"] for c in p["cells"] if c["cell"].startswith("SPY CAGR, 19")} == {"real"}
    r5 = SUMMARY["rotation"]["long"]["gap_5y_max_before_2021"]
    assert r5["date"] < "2021-01-01" and 0.015 < r5["gap"] < 0.025  # the post's +5.7 (a 5-year gap, 2000) is not in the proxy


def test_the_robustness_blocks_exist():
    r = SUMMARY["robustness"]
    assert set(r) == {"alpha_long", "alpha_blends", "alpha_sub_periods", "alpha_rotation"}
    assert set(SUMMARY["blends"]) == {"long", "live", "value"} and set(SUMMARY["blends"]["long"]["costs"]) == {"base", "no_cost", "cost_2x", "cost_3x", "d_plus_1"}
    assert set(SUMMARY["relative"]) == {"SPMO vs SPY", "MTUM vs SPY", "QUAL vs SPY", "SPHQ vs SPY", "SPMO vs RSP"}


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
    h, lv, bs = SUMMARY["long"]["long"]["headline"], SUMMARY["long"]["live"]["headline"], SUMMARY["blends"]["long"]["series"]
    lb, vb = SUMMARY["long"]["long"]["bootstrap"], SUMMARY["long"]["live"]["bootstrap"]
    fx, falls, par = SUMMARY["factors"], SUMMARY["crash"]["falls"], SUMMARY["parity"]
    g = SUMMARY["gates"]["SPMO"]["detail"]
    quoted = [f"{h['SPMO']['cagr']:.2%}", f"{h['MTUM']['cagr']:.2%}", f"{h['SPY']['cagr']:.2%}", f"{lb['SPMO>SPY']['p_better']:.3f}", f"{lb['MTUM>SPY']['p_better']:.3f}",
              f"{vb['SPMO>MTUM']['p_better']:.3f}", f"{lv['SPMO']['cagr'] - lv['MTUM']['cagr']:+.2%}".replace("%", ""), f"{bs['BLEND_SM']['cagr']:.2%}", f"{bs['BLEND_SM']['max_drawdown']:.1%}",
              f"{bs['MTUM']['max_drawdown']:.1%}", f"{fx['MOM']['t']:.2f}", f"{fx['RMW']['t']:.2f}", f"{fx['AQR_momentum']['corr_with_kf_mom']:.2f}",
              f"{falls['FDMO']['late_jul']:.1%}", f"{falls['JMOM']['late_jul']:.1%}", f"{falls['SPY']['early_nov']:.1%}",
              f"{g['pbo']['pbo']:.3f}", f"{par['n_real_within']} are within tolerance", f"{par['n_proxy_within']} are"]
    assert [q for q in quoted if q not in report] == []
    assert "id: 1xvjacz" in report and "id: 1d6db80" in report and "second_post" in report
    assert "status: draft" in report or "status: published" in report
    assert "no post" in report.split("## Why")[0] and "Quality: the same recipe (new, no post to compare)" in report
