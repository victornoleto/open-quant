"""The committed results back the report: the registered bars, the verdicts recomputed from the written results, the n of the trial family, the key numbers, the
parity count and the figures. Offline: it reads results/ and meta.yaml, never the market database."""

import csv
import json
import sys
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

from oq_tools.validation import trials  # noqa: E402

META = C.META
S = json.loads((STUDY / "results/summary.json").read_text())
VERDICTS = {f"H{i}": True for i in range(1, 11)}
FIGURES = ("fig01-terminal-multiples", "fig02-gap-by-start", "fig03-stack-weight", "fig04-lens-30y", "fig05-stock-bond-correlation", "fig06-episodes")
ABS = 0.002


def test_verdicts_are_recomputed_from_the_written_results_and_match_the_summary():
    got = C.verdicts(S, META["bars"])
    assert {h: v["pass"] for h, v in got.items()} == {h: v["pass"] for h, v in S["hypotheses"].items()} == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"p_early_wins_min": 0.75, "median_gap_min": 0.10, "windows": "base"} and b["h2"]["p_early_wins_min"] == 0.75
    assert b["h3"] == {"p_early_wins_decay_min": 0.60, "p_early_wins_decay_1988_gt": 0.50}
    assert b["h4"]["p5_gap_max"] == 0.05 and b["h4"]["median_mdd10_gap_abs_max_pp"] == 1.0
    assert b["h5"]["p_partial_wins_min"] == 0.75 and b["h5"]["p_partial_wins_decay_min"] == 0.60 and b["h6"]["median_gap_ratio_min"] == 0.3333
    assert b["h7"]["p_beats_never_stack_max"] == 0.50 and b["h8"]["p_above_spy_min"] == 0.95 and b["h8"]["longest_under_months_less_than"] == "accum_rsbt15"
    assert b["h9"] == {"gold_excess_1975_range_pct": [0.0, 3.0], "corr36_since_2022_mean_min": 0.0, "corr36_positive_share_min": 0.75}
    assert b["h10"] == {"required_gates_max_passed": 4, "series": ["flat_terminal", "partial_mix"]}


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 21 and META["family"] == "stack-entry-timing" and META["seed"] == 17 == S["params"]["seed"]
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert rows == 86 and trials.family_n(META["family"], rows=rows) == 21
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["family"] == META["family"] and r["study"] == META["slug"]]
    assert len(mine) == 1 and int(mine[0]["n_configs"]) == 21
    assert S["power"]["p_pass"] == META["power"]["p_pass_required_gates"] == 0.0
    assert len(C.SPECS) == 20 and S["gates"]["flat_terminal"]["detail"]["dsr"]["n_trials_family"] == 21


def test_the_window_and_the_effective_end():
    p, w = S["params"], S["windows"]
    assert (p["matrix_first_month"], p["matrix_last_month"], p["matrix_months"]) == ("1970-01-31", "2026-10-31", 682)
    assert (w["n"], w["first_start"], w["last_start"], w["last_end"]) == (323, "1970-01-31", "1996-11-30", "2026-10-31")
    assert w["n_low_fidelity"] == 216 and w["n_from_1988"] == 107 and w["by_cut"] == {"base": 323, "from_1988": 107, "1970s": 120, "1980_87": 96, "1988_96": 107}
    assert p["spread_a_year"] == pytest.approx(0.02) and p["turnover_cost_per_side"] == pytest.approx(0.0005) and p["cpi_interpolated_months"] == ["2025-10-31"]


@pytest.mark.parametrize("group, cut, metric, value", [
    ("early_late", "base", "p_a_wins", 0.954), ("early_late", "base", "median_gap", 0.457), ("early_late", "from_1988", "p_a_wins", 0.860),
    ("early_late", "from_1988", "p5_gap", -0.072), ("early_late_decay", "base", "p_a_wins", 0.700), ("early_late_decay", "from_1988", "p_a_wins", 0.664),
    ("early_late_decay", "1970s", "p_a_wins", 0.492), ("partial_late", "base", "p_a_wins", 1.0), ("partial_late", "base", "median_gap", 0.365),
    ("early_partial", "from_1988", "p_a_wins", 0.729), ("flat_never", "base", "p_a_wins", 0.703), ("flat_never", "from_1988", "p_a_wins", 0.103)])
def test_key_head_to_heads(group, cut, metric, value):
    assert S["h2h"][group][cut][metric] == pytest.approx(value, abs=ABS)


def test_key_variant_rows_and_the_stack_against_spy():
    v, v88 = S["variants"], S["variants_from_1988"]
    assert v["never_stack"]["median"] == pytest.approx(3.429, abs=0.005) and v["early_yr1"]["median"] == pytest.approx(4.022, abs=0.005)
    assert v["rssb_flat"]["median"] < v["never_stack"]["median"] and v["rssb_flat"]["p_beats_never_stack"] == pytest.approx(0.464, abs=ABS)
    assert v88["never_stack"]["median"] > v88["early_yr1"]["median"] > v88["late_yr13"]["median"]            # from 1988 the stack never caught plain equity
    assert v["flat_terminal"]["median_mdd"] > v["never_stack"]["median_mdd"] + 0.2
    assert S["h2h"]["early_late_global"]["base"]["p_a_wins"] == 1.0 and S["h2h"]["early_late_mfblend"]["from_1988"]["p_a_wins"] == 1.0


def test_stress_and_d1_blocks():
    st = S["stress"]
    assert set(st) == {"x2", "x3", "d1"} and all(set(b) == {"early_late", "partial_late", "flat_never"} for b in st.values())
    assert st["x3"]["early_late"]["base"]["p_a_wins"] < 0.5 < st["x2"]["early_late"]["base"]["p_a_wins"]      # at triple the costs the early entry stops winning
    assert st["x3"]["partial_late"]["base"]["p_a_wins"] > 0.5 and st["d1"]["early_late"]["base"]["p_a_wins"] == pytest.approx(0.969, abs=ABS)


def test_lens_part_a_and_relative():
    lens = S["lens"]["1970+"]["30"]
    assert lens["accum_rsst15"]["hit_rate"] == 1.0 and lens["accum_rsst15"]["worst_under_months"] == 60 and lens["accum_rsbt15"]["worst_under_months"] == 191
    assert S["lens"]["2000+"]["20"]["accum_rsbt15"]["hit_rate"] == pytest.approx(0.169, abs=ABS)
    a = S["part_a"]
    assert a["gold_excess_pct_a_year"]["1975+"] == pytest.approx(1.546, abs=0.01) and a["corr36"]["mean_2022_now"] == pytest.approx(0.425, abs=0.005)
    assert a["carry"]["ann_return"] == pytest.approx(0.0296, abs=0.001) and a["carry"]["last"] == "2026-02-28"
    assert S["relative"]["flat_terminal"]["excess_cagr"] == pytest.approx(-0.0009, abs=0.0005) and S["relative"]["accum_rsst15"]["excess_cagr"] > 0.004


def test_gates_of_the_two_excess_curves():
    g = S["gates"]
    assert g["pbo_columns"][0] == "flat_terminal" and len(g["pbo_columns"]) == 9
    assert (g["flat_terminal"]["required_passed"], g["partial_mix"]["required_passed"]) == (1, 2)
    assert not g["flat_terminal"]["overall_pass"] and not g["partial_mix"]["overall_pass"] and not g["partial_mix"]["passes"]["dsr"]


def test_the_parity_with_the_legacy_is_counted_cell_by_cell():
    p = S["parity"]
    assert p["windows"] == 318 and p["total"] == len(p["cells"]) == 170 and p["within"] == sum(c["within"] for c in p["cells"]) == 162
    assert {(c["table"], c["row"], c["metric"]) for c in p["outside"]} >= {("h2h_early_late_decay", "base", "p_a_wins"), ("part_a_crisis", "gfc_2007-10_2009-03", "mf")}
    assert p["tolerance"] == META["parity"]["tolerance"]


def test_the_figures_are_written_png_files():
    for name in FIGURES:
        data = (STUDY / "assets" / f"{name}.png").read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 20_000, name


def test_the_bridge_from_the_legacy_arithmetic_and_where_early_stops_winning():
    br = S["bridge"]
    assert list(br) == ["legacy arithmetic to 2026-05", "real contribution", "turnover cost 5 bps", "windows to 2026-10"]
    assert br["legacy arithmetic to 2026-05"]["base"]["windows"] == 318 and br["legacy arithmetic to 2026-05"]["base"]["p_a_wins"] == pytest.approx(0.981, abs=ABS)
    assert br["windows to 2026-10"]["base"] == S["h2h"]["early_late"]["base"]
    sg = S["early_late_sign"]
    assert (sg["n_early_loses"], sg["first_start_early_loses"], sg["last_start_early_wins"]) == (15, "1995-09-30", "1995-08-31")
