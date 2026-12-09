"""The committed results back the report: bars recomputed from meta.yaml, the ledger, the parity, the figures."""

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
FIGURES = ("fig01-growth-u1", "fig02-growth-u9", "fig03-heatmap-u1", "fig04-argmax-cloud", "fig05-pbo-logits", "fig06-eras-percentiles", "fig07-sector-pairs", "fig08-heatmap-semis")
VERDICTS = {"H1": True, "H2": True, "H3": True, "H4": False, "H5": True, "H6": True, "H7": True, "H8": True}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert (b["h1"]["cagr_min"], b["h1"]["cagr_max"], b["h1"]["anchors_gap_max"]) == (0.14, 0.20, 0.01)
    assert (b["h2"]["rank_main"], b["h2"]["rank_before_min"], b["h2"]["rank_since_min"]) == (1, 3, 10)
    assert (b["h3"]["search_beats_edge_min"], b["h3"]["argmax_share_max"], b["h3"]["histories"]) == (0.50, 0.05, 1000)
    assert b["h4"]["p_min"] == 0.05 and b["h6"]["pbo_min"] == 0.5 and b["h6"]["blocks"] == 10
    assert b["h7"]["universes"] == {"U1": {"spearman_below": 0.5}, "U9": {"spearman_below": 0.0}}
    assert (b["h8"]["band_switches_max"], b["h8"]["sma200_switches_min"]) == (1.5, 4.0)


def test_the_failed_bar_is_reported_as_failed():
    h = SUMMARY["hypotheses"]["H4"]
    assert h["pass"] is False and h["p_min"] < META["bars"]["h4"]["p_min"]
    below = sorted(f"{u} {k}" for u, d in h["p"].items() for k, v in d.items() if v < META["bars"]["h4"]["p_min"])
    assert below == ["U2 spa_S", "U6 spa_S", "U8 spa_G"]     # three of 40 tests, all SPA; no Reality Check p is below 0.05


def test_the_grid_is_the_registered_one():
    assert SUMMARY["trials"]["grid"] == 762_960 == META["grid"]["cells_total"] and len(SUMMARY["universes"]) == 10
    assert SUMMARY["window"]["end"] == str(META["universes"]["end"]) and SUMMARY["plateau"]["plane_cells"] == 289
    assert SUMMARY["plateau"]["cells"] == 99     # 11 entries x 9 exits: 0-5% x 0-4%


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["family"] == META["family"]]
    mine = sum(int(r["n_configs"]) for r in rows if r["study"] == META["slug"])
    assert mine == META["n_trials"] == SUMMARY["trials"]["registered"] == 762_970
    t = SUMMARY["trials"]
    assert t["family_total"] == META["n_trials_family"] == trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"])
    assert t["grid"] + t["others"] == t["registered"] and SUMMARY["power"]["p_pass"] == META["power"]["p_pass_required_gates"] == 0.0


def test_the_parity_with_the_post_is_recorded_and_the_misses_are_listed():
    p = SUMMARY["parity"]
    assert (p["n"], p["within"], p["outside"], p["unmeasured"]) == (149, 125, 23, 1) and len(p["cells"]) == 149
    for c in p["cells"]:
        if c["within"] is None:
            assert c["rebuilt"] is None or c["post"] is None
        else:
            assert c["within"] == (abs(c["rebuilt"] - c["post"]) <= c["tolerance"] + 1e-9), c


def test_the_anchors_reproduce_the_post_at_its_own_end_date():
    a = SUMMARY["parity_runs"]["u1_anchors"]
    assert SUMMARY["parity_runs"]["end"] == str(META["parity"]["window_end"])
    assert [round(a[k]["cagr"], 3) for k in ("SMA200 0/0", "SMA200 +-2%", "+4/-3")] == [0.175, 0.181, 0.180]
    assert round(SUMMARY["parity_runs"]["u1_block"]["min"], 3) == 0.149 and round(SUMMARY["parity_runs"]["u1_block"]["max"], 3) == 0.189


def test_the_authors_search_matches_the_posts_ranks():
    g = SUMMARY["reddit"]["author_grid"]
    assert [g[k]["rank_4_3"] for k in ("author_tradingview_delay1", "author_tradingview_delay0", "before_2010_delay1", "since_the_post_delay1")] == [1, 3, 6, 23]


def test_headline_numbers_of_the_plateau_and_the_overfitting_battery():
    pl = SUMMARY["plateau"]
    assert (round(pl["min"], 3), round(pl["max"], 3)) == (0.147, 0.186) and pl["best_cell"]["label"] == "SMA200 +4/-2 k1 Daily"
    assert SUMMARY["region"]["size"] == 356 and SUMMARY["region"]["in_R"] == {"SMA200 0/0": False, "SMA200 +-2%": False, "+4/-3": False}
    pbo = SUMMARY["universes"]["U1"]["pbo10"]
    assert (round(pbo["G"]["pbo"], 2), round(pbo["S"]["pbo"], 2)) == (0.65, 0.59)
    assert all(not v["passes"]["pbo"] for v in SUMMARY["gates"].values()) and all(not v["overall_pass"] for v in SUMMARY["gates"].values())


def test_the_files_of_the_run_exist():
    for name in ("summary.json", "tables.md", "parity.csv"):
        assert (STUDY / "results" / name).stat().st_size > 0, name


def test_the_figures_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000, f
    assert sorted(p.stem for p in (STUDY / "assets").glob("*.png")) == sorted(FIGURES)


def test_the_tables_file_has_every_table_of_the_run():
    text = (STUDY / "results/tables.md").read_text()
    assert [t.__name__ for t in run.TABLES if f"<!-- {t.__name__} -->" not in text] == []


def test_the_gates_use_the_whole_matrix_pbo():
    assert SUMMARY["gates"]["+4/-3"]["detail"]["pbo"]["pbo"] == pytest.approx(SUMMARY["universes"]["U1"]["pbo10"]["S"]["pbo"], abs=1e-12)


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


def test_every_figure_is_in_the_report():
    report = (STUDY / "REPORT.md").read_text()
    assert [f for f in FIGURES if f"assets/{f}.png" not in report] == []


def test_the_numbers_quoted_in_the_report_are_the_summary_ones():
    report = (STUDY / "REPORT.md").read_text()
    h, a, u = SUMMARY["hypotheses"], SUMMARY["universes"]["U1"]["anchors"], SUMMARY["universes"]
    quoted = [f"{SUMMARY['plateau']['min'] * 100:.1f}–{SUMMARY['plateau']['max']:.1%}", f"{a['SMA200 0/0']['CAGR_full']:.1%}", f"{a['SMA200 +-2%']['CAGR_full']:.1%}",
              f"{a['+4/-3']['CAGR_full']:.1%}", f"{h['H1']['anchor_gaps']['SMA200 +-2%'] * 100:.2f}", f"{h['H1']['anchor_gaps']['+4/-3'] * 100:.2f}",
              f"{h['H4']['p_min']:.3f}", f"{h['H3']['by_rule']['+4/-3']['p_search_beats_edge']:.0%}", f"{h['H3']['by_rule']['+-2%']['p_search_beats_edge']:.0%}",
              f"{h['H6']['pbo10']['U1']['G']:.2f}", f"{h['H6']['pbo10']['U1']['S']:.2f}", f"{h['H6']['pbo10']['U3']['G']:.2f}", f"{h['H6']['pbo10']['U3']['S']:.2f}",
              f"{h['H7']['spearman']['U1']:.2f}", f"{h['H7']['spearman']['U9']:.2f}".replace("-", "−"), f"{SUMMARY['region']['size']} cells",
              f"{SUMMARY['parity']['within']} of the {SUMMARY['parity']['n']}", f"{SUMMARY['trials']['registered']:,}", f"{SUMMARY['trials']['family_total']:,}",
              f"{u['U1']['pbo10']['G']['kept']:.0%}", f"{u['U3']['pbo10']['S']['kept']:.0%}"]
    assert [q for q in quoted if q not in report] == [], [q for q in quoted if q not in report]
