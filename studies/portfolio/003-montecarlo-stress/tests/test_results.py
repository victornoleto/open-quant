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
VERDICTS = {"H1": True, "H2": True, "H3": True, "H4": True, "H5": True, "H6": True, "H7": False, "H8": True, "H9": True, "H10": True}
FIGURES = ("fig01-history", "fig02-cagr-main", "fig03-cagr-long", "fig04-drawdown-tail", "fig05-beats-spy", "fig06-risk-return", "fig07-allocators", "fig08-weight-ranges")
ABS = 0.002


def test_verdicts_are_recomputed_from_the_written_results_and_match_the_summary():
    hist = {"p_jkm": {n: v["p_jkm"] for n, v in S["sharpe_diff"].items()}, "required_passed": {n: g["required_passed"] for n, g in S["gates"].items()}}
    got = C.verdicts(S["mc"], S["alloc"], hist, META["bars"])
    assert {h: v["pass"] for h, v in got.items()} == S["verdicts"] == VERDICTS
    assert {h: v["pass"] for h, v in S["hypotheses"].items()} == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert S["bars"] == json.loads(json.dumps(b))
    assert b["h1"]["p_beats_spy_min"] == 0.75 and b["h2"]["sharpe_gap_max"] == 0.05 and b["h3"]["p_mdd_below_40_excess_min"] == 0.05 and b["h4"]["p_beats_spy_min"] == 0.90
    assert b["h5"] == {"cagr_p50_gap_min": 0.02, "p_beats_spy_min": 0.90, "window": "main", "block": 21}
    assert b["h6"]["cagr_p50_gap_max"] == 0.01 and b["h6"]["mdd_p50_gap_max"] == 0.03
    assert b["h7"]["cagr_p50_gap_max"] == 0.005 and b["h7"]["p_beats_ew_range"] == [0.40, 0.60] and b["h7"]["universes"] == ["P1", "CUR"]
    assert b["h8"]["boot_range_ratio_max"] == 0.5 and b["h9"]["p_beats_p2_min"] == 0.80 and b["h10"] == {"p_jkm_min": 0.05, "portfolios": ["P1", "P2"], "required_gates_max_passed": 4}


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 27 == S["n_trials"] == S["counted"] == S["n_trials_family"] and META["family"] == S["family"] == "portfolio-bootstrap-stress"
    assert META["seed"] == S["params"]["seed"] == 17 and S["params"]["paths"] == {"portfolios": 5000, "alloc": 1000, "boot": 200, "robust": 1000}
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert rows == 85 and trials.family_n(META["family"], rows=rows) == 27
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["family"] == META["family"] and r["study"] == META["slug"]]
    assert len(mine) == 1 and int(mine[0]["n_configs"]) == 27
    assert S["power"]["p_pass"] == META["power"]["p_pass_required_gates"] == 0.012


def test_windows_and_the_spread():
    assert S["params"]["main_window"] == ["2010-10-28", "2026-11-06", 4031] and S["params"]["long_window"][:2] == ["2000-01-03", "2026-11-06"]
    assert S["params"]["rssx_spread"] == pytest.approx(0.007) and S["params"]["cost_bps"] == 5


@pytest.mark.parametrize("key, cfg, metric, value", [
    ("main|21", "P1", "cagr_p50", 0.156), ("main|21", "P1", "p_beats_spy", 0.834), ("main|21", "P2", "p_beats_spy", 0.778), ("main|21", "SPY", "cagr_p50", 0.141),
    ("main|21", "P3", "cagr_p50", 0.224), ("main|21", "P3_BTCN", "cagr_p50", 0.188), ("main|21", "CUR", "cagr_p50", 0.258), ("main|21", "CUR", "p_mdd_below_40", 0.0456),
    ("main|21", "CUR", "mdd_p50", -0.282), ("long|21", "P1", "p_beats_spy", 0.994), ("long|21", "CUR", "cagr_p50", 0.213), ("main|63", "P2", "cagr_p50", 0.160)])
def test_key_monte_carlo_numbers(key, cfg, metric, value):
    assert S["mc"][key][cfg][metric] == pytest.approx(value, abs=ABS)
    assert S["mc"][key][cfg]["n_paths"] == 5000


def test_allocators_over_the_two_universes():
    p1, cur = S["alloc"]["P1"], S["alloc"]["CUR"]
    assert set(p1) == {"EW", "EW_200", "inverse_vol", "min_variance", "max_sharpe", "min_cvar", "hrp", "boot_hrp", "boot_max_sharpe"} and set(cur) == {"EW", "inverse_vol", "min_variance", "max_sharpe", "min_cvar", "hrp"}
    assert [p1[c]["n_paths"] for c in ("EW", "hrp", "boot_hrp", "boot_max_sharpe")] == [1000, 1000, 200, 200] and cur["hrp"]["n_paths"] == 1000
    assert all(0.40 <= p1[c]["p_beats_ew"] <= 0.60 for c in p1 if not c.startswith("EW"))             # over P1's assets H7's bar holds ...
    assert cur["max_sharpe"]["p_beats_ew"] == pytest.approx(0.917, abs=0.01) and cur["min_variance"]["p_beats_ew"] < 0.01   # ... over CUR's it does not, and that is the verdict
    assert p1["max_sharpe"]["sharpe_p50"] == min(r["sharpe_p50"] for c, r in p1.items() if c != "EW_200")
    assert S["hypotheses"]["H8"]["measured"]["range_ratio"] <= 0.5


def test_single_history_gates_and_the_paired_sharpe():
    h = S["history"]
    assert h["P1"]["cagr"] == pytest.approx(0.156, abs=ABS) and h["CUR"]["mdd"] == pytest.approx(-0.262, abs=0.005) and h["SPY"]["cagr"] == pytest.approx(0.141, abs=ABS)
    assert {n: g["required_passed"] for n, g in S["gates"].items()} == {"P1": 4, "P2": 4, "P3": 5, "CUR": 5}
    assert all(not S["gates"][n]["passes"]["dsr"] for n in ("P1", "P2")) and S["gates"]["P1"]["pbo_configs"] == 17
    assert S["sharpe_diff"]["P1"]["p_jkm"] == pytest.approx(0.43, abs=0.01) and S["sharpe_diff"]["CUR"]["p_jkm"] < 0.05


def test_the_parity_with_the_legacy_is_counted_cell_by_cell():
    p = S["parity"]
    assert p["total"] == len(p["cells"]) == 85 and p["within"] == sum(c["within"] for c in p["cells"]) == 77
    assert p["tolerance"] == {"cagr_p50": 0.015, "mdd_p50": 0.03, "sharpe_p50": 0.10, "p_mdd_below_30": 0.07, "p_mdd_below_40": 0.07, "p_beats_spy": 0.07, "p_beats_ew": 0.07}


def test_robustness_blocks_exist_for_the_five_names():
    names = {"P1", "P2", "P3", "CUR", "SPY"}
    assert set(S["mc_costs"]) == {"x1", "x2", "x3"} and set(S["mc_d1"]["d1"]) == names and all(set(S["mc_costs"][k]) == names for k in S["mc_costs"])
    assert all(v["n_paths"] == 1000 for v in S["mc_d1"]["d1"].values())
    assert S["mc_costs"]["x3"]["P1"]["cagr_p50"] < S["mc_costs"]["x1"]["P1"]["cagr_p50"]
    assert set(S["history_variants"]["entry"]) == {"2010-10-28", "2013-01-02", "2016-01-04", "2020-01-02"}


def test_the_figures_are_written_png_files():
    for name in FIGURES:
        data = (STUDY / "assets" / f"{name}.png").read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 20_000, name
