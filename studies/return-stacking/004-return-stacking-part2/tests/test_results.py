"""The committed results back the report: bars recomputed from meta.yaml, the registered rules met, the ledger, the parity, the figures."""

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
FIGURES = ("fig01-growth-after-tax", "fig02-step11-drawdown", "fig03-beat-and-fell-less-margin", "fig04-covid", "fig05-risk-off-drawdown",
           "fig06-era-cagr", "fig07-band-gap-by-start", "fig08-grid-sma", "fig09-grid-ema", "fig10-band-curve", "fig11-exit-asset")
VERDICTS = {"H1": False, "H2": False, "H3": True, "H4": True, "H5": True, "H6": True, "H7": True, "H8": True}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"]["mix"] == "UPRO_SMA" and b["h1"]["depth_gain_min"] == 0.1 and b["h1"]["reference_max_deeper"] == 0.03 and b["h1"]["pbo_min"] == 0.5
    assert b["h2"]["margin"] == 0.02 and b["h2"]["share_max"] == 0.1
    assert b["h3"]["cost_min"] == 0.005 and b["h3"]["cost_max"] == 0.015 and b["h3"]["rotation_vs_median_fixed_max"] == 0.005
    assert b["h5"]["deeper_min"] == 0.03 and b["h6"]["settings"] == 128
    assert b["h7"]["portfolio"]["drawdown_worse_max"] == 0.01 and b["h8"]["wealth_min"] == 1.5
    assert b["margins"] == [0.0, 0.005, 0.01, 0.015, 0.02, 0.03, 0.05] and b["relative_horizons"] == [3, 5, 10, 15, 20]
    assert META["n_trials"] == 162 and META["sleeve_rule"]["name"] == "SMA200 +-2% -> UPRO / IEF"


def test_the_two_failed_bars_are_reported_as_failed():
    h = SUMMARY["hypotheses"]
    assert h["H1"]["pbo"] < META["bars"]["h1"]["pbo_min"] and h["H1"]["pass"] is False      # the registered bar wants a PBO of at least 0.5 over the ten portfolios; it is 0.34
    assert h["H2"]["share_by_mix"]["ZMIX"] > META["bars"]["h2"]["share_max"] and h["H2"]["pass"] is False


def test_the_sleeve_rule_of_the_summary_is_the_registered_one():
    assert SUMMARY["sleeve_rule"]["name"] == META["sleeve_rule"]["name"] and SUMMARY["sleeve_rule"]["rebalance"] == META["sleeve_rule"]["rebalance"]
    assert SUMMARY["sleeve_rule"]["band"] == {"enter": 0.02, "exit": 0.02} and SUMMARY["sleeve_rule"]["weight"] == 0.2


def test_headline_of_the_final_rule_after_tax():
    f = SUMMARY["final_rule"]["FINAL"]
    assert (round(f["net"]["cagr"], 3), round(f["net"]["max_drawdown"], 3)) == (0.137, -0.406)
    assert f["net"]["cagr"] < f["pre"]["cagr"] and SUMMARY["window"] == ["1999-12-31", "2026-11-27"]
    assert SUMMARY["hypotheses"]["H8"]["wealth"] == pytest.approx(f["lens_net"]["wealth"], abs=1e-12)


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in rows if r["study"] == META["slug"]) == META["n_trials"] == 162
    t = SUMMARY["trials"]
    assert t["total"] == t["registered"] == META["n_trials"] == sum(t["groups"].values())
    assert SUMMARY["gates"]["portfolio"]["detail"]["dsr"]["n_trials_family"] == trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"])


def test_the_parity_with_the_post_is_recorded_and_the_misses_are_listed():
    p = SUMMARY["parity"]
    assert (p["n"], p["within"], p["outside"]) == (358, 326, 32) and len(p["cells"]) == 358
    assert sum(c["within"] for c in p["cells"]) == 326
    for c in p["cells"]:
        assert c["within"] == (abs(c["rebuilt"] - c["post"]) <= c["tolerance"] + 1e-9), c


def test_the_files_of_the_run_exist():
    for name in ("summary.json", "tables.md", "parity.csv", "grid.csv"):
        assert (STUDY / "results" / name).stat().st_size > 0, name
    grid = list(csv.DictReader((STUDY / "results/grid.csv").open(encoding="utf-8")))
    assert len(grid) == 128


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


def test_the_sleeve_rule_table_of_the_report_is_the_registered_rule():
    report = (STUDY / "REPORT.md").read_text()
    rule = META["sleeve_rule"]
    # YAML 1.1 reads the keys on and off as booleans
    assert "### The sleeve rule" in report and f"| Name | {rule['name'].replace('+-', '±').replace('->', '→')} |" in report
    for row in ("| Asset when on | UPRO |", "| Asset when off | IEF", "| Weight | 20% of the portfolio RSST 40 / GDE 40 / sleeve 20 |"):
        assert row in report
    assert rule[True] == "UPRO" and rule[False] == "IEF" and rule["weight"] == 0.2 and rule["band"] == {"enter": 0.02, "exit": 0.02}


def test_the_numbers_quoted_in_the_report_are_the_summary_ones():
    report = (STUDY / "REPORT.md").read_text()
    f, h, g = SUMMARY["final_rule"], SUMMARY["hypotheses"], SUMMARY["gates"]["portfolio"]["detail"]
    quoted = [f"{f['FINAL']['net']['cagr']:.2%}", f"{f['FINAL']['pre']['cagr']:.2%}", f"{f['FINAL']['net']['max_drawdown']:.1%}", f"{f['SPY']['headline']['cagr']:.2%}",
              f"{f['SPY']['headline']['max_drawdown']:.1%}", f"{h['H8']['wealth']:.2f}", f"{h['H1']['pbo']:.3f}", f"{SUMMARY['step11']['pbo']['spy']['pbo']:.3f}",
              f"{h['H2']['share_by_mix']['ZMIX']:.1%}", f"{g['dsr']['p_value_family']:.3f}", f"{g['pbo']['pbo']:.3f}", f"{SUMMARY['trials']['total']}",
              f"{h['H6']['best']['nb']:.1%}", f"{f['FINAL']['switches']}", f"{f['FINAL']['end_value_10k']:,.0f}", f"{SUMMARY['sleeve']['ief']['cagr']:.1%}"]
    assert [q for q in quoted if q not in report] == []
