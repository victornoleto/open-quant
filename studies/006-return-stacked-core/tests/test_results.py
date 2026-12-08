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
    assert trials.family_n(META["family"]) == META["n_trials_family"] == META["n_trials"] + sum(META["legacy_trials"].values())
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
