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
FIGURES = ("fig01-growth", "fig02-underwater", "fig03-10626-cagr-vs-drawdown", "fig04-premium-cagr", "fig05-bond-sleeves", "fig06-bootstrap-drawdown", "fig07-pbo",
           "fig08-dynamic-oos", "fig09-families", "fig10-relative-to-spy", "fig11-search-53130")
VERDICTS = {f"H{i}": True for i in range(1, 9)}


def test_verdicts_match_summary_and_meta():
    assert run.verdicts(SUMMARY) == SUMMARY["verdicts"] == VERDICTS


def test_the_bars_are_the_registered_ones():
    b = META["bars"]
    assert b["h1"] == {"portfolio": "ZMIX", "against": "SPY", "bootstrap_p_max": 0.05, "sharpe_above": "NOB"}
    assert b["h2"]["step"] == 0.05 and b["h2"]["min_share_dual"] == 0.9 and b["h2"]["grid"] == ["RSST", "GDE", "ZROZ", "AVUV", "SPMO"]
    assert b["h3"]["mixes"] == ["ZMIX", "ZAV", "NOB", "EVEN", "HALF"]
    assert b["h4"]["against"] == ["ZMIX_2XZROZ", "ZMIX_TMF"] and b["h4"]["stress"] == "calendar 2022"
    assert (b["h5"]["paths"], b["h5"]["mean_block"], b["h5"]["premium"], b["h5"]["low_max"], b["h5"]["high_min"]) == (2000, 252, 0.5, 0.05, 0.4)
    assert b["h5"]["low"] == ["ZMIX", "ZAV"] and b["h5"]["high"] == ["NOB_SSO", "R30G60S10", "R10G90"]
    assert (b["h6"]["space"], b["h6"]["n_blocks"], b["h6"]["pbo_min"]) == (10626, 10, 0.5)
    assert (str(b["h7"]["oos_start"]), b["h7"]["tax_rate"], b["h7"]["pbo_min"]) == ("2006-01-01", 0.15, 0.5)
    assert b["h8"]["stretch"] == {"mix": "ZUPRO", "against": "ZAV", "max_ratio": 0.5} and b["h8"]["search"]["worst_min"] == -0.15
    assert b["relative_horizons"] == b["relative_weights"] == [3, 5, 10, 15, 20] and b["relative_caps"] == [-0.18, -0.15]


def test_headline_of_the_named_mixes():
    got = {n: (round(v["headline"]["cagr"], 3), round(v["headline"]["sharpe"], 3), round(v["headline"]["max_drawdown"], 3))
           for n, v in SUMMARY["strategies"].items() if n in ("ZMIX", "ZAV", "NOB", "EVEN", "HALF", "REL", "SPY")}
    assert got == {"ZMIX": (0.121, 0.668, -0.315), "ZAV": (0.122, 0.664, -0.349), "NOB": (0.13, 0.596, -0.471), "EVEN": (0.134, 0.616, -0.463),
                   "HALF": (0.136, 0.607, -0.464), "REL": (0.132, 0.558, -0.559), "SPY": (0.081, 0.4, -0.551)}
    assert SUMMARY["window"] == ["1999-12-31", "2026-11-27"]


def test_registered_trials_match_the_ledger():
    from oq_tools.validation import trials
    with open(trials.LEDGER, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["family"] == META["family"]]
    assert sum(int(r["n_configs"]) for r in rows if r["study"] == META["slug"]) == META["n_trials"] == 70246
    assert SUMMARY["n_trials"]["total"] == META["n_trials"] and SUMMARY["n_trials_family"] == META["n_trials_family"] == 70252
    assert trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]) == META["n_trials_family"] == META["n_trials"] + sum(META["legacy_trials"].values())
    n = SUMMARY["n_trials"]
    assert n["union"] + n["off_grid"] + n["rules"] + n["processes"] == n["total"] and n["legacy"] == 6 and n["family"] == 70252
    legacy = {r["study"].removeprefix("legacy ").split()[-1]: int(r["n_configs"]) for r in rows if r["study"].startswith("legacy ")}
    assert sorted(legacy.values()) == sorted(META["legacy_trials"].values())
    for item in SUMMARY["strategies"].values():
        if "gates" in item:
            assert item["gates"]["detail"]["dsr"]["n_trials_family"] == META["n_trials_family"]
    for item in SUMMARY["dynamic"]["gates"].values():
        assert item["detail"]["dsr"]["n_trials_family"] == META["n_trials_family"]
    assert SUMMARY["dynamic"]["legacy_best"]["dsr"]["n_trials_family"] == META["n_trials_family"]


def test_the_sweep_covers_every_mix_and_the_named_mixes_sit_on_the_grid():
    sw = SUMMARY["sweep"]
    assert sw["n"] == 10626 and sw["premium"]["0.5"]["n"] == sw["premium"]["0.0"]["n"] == sw["spmo_alpha_zero"]["n"] == 10626
    assert sum(b["n"] for b in sw["by_zroz"].values()) == 10626
    for n in ("ZMIX", "ZAV", "NOB", "EVEN", "HALF"):                  # the same curve through the vectorised grid and through the simulator
        assert sw["named_in_grid"][n]["cagr"] == pytest.approx(SUMMARY["strategies"][n]["headline"]["cagr"], abs=1e-9)
        assert sw["named_in_grid"][n]["max_drawdown"] == pytest.approx(SUMMARY["strategies"][n]["headline"]["max_drawdown"], abs=1e-9)
    assert SUMMARY["relative"]["searches"]["search_53130"]["n"] == 53130 and SUMMARY["relative"]["searches"]["search_10626_zroz"]["n"] == 10626
    assert SUMMARY["dynamic"]["rules"]["n"] == 938 and len(SUMMARY["dynamic"]["rules"]["ids"]) == 938


def test_pbo_uses_the_large_n_and_the_16_block_run_is_recorded_as_impossible_for_10626():
    p = SUMMARY["pbo"]
    assert (p["mixes_10626"]["n_configs"], p["mixes_10626"]["n_blocks"], p["mixes_10626"]["n_combinations"]) == (10626, 10, 252)
    assert isinstance(p["robustness_16_blocks"]["mixes_10626"], str) and "not run" in p["robustness_16_blocks"]["mixes_10626"]
    assert p["robustness_16_blocks"]["mixes_1771_no_zroz"]["n_combinations"] == 12870
    assert SUMMARY["dynamic"]["pbo"]["n_blocks_10"]["n_configs"] == 938


def test_the_five_required_gates_are_recomputed_without_the_pbo_gate_and_the_pbo_is_the_one_of_the_search():
    for item in [v["gates"] for v in SUMMARY["strategies"].values() if "gates" in v] + list(SUMMARY["dynamic"]["gates"].values()):
        assert item["overall_pass"] == all(item["passes"][g] for g in run.REQUIRED)
        assert item["passes"]["pbo"] is False                      # the gate fails at PBO >= 0.5 in every search space of the study
    assert not any(v["overall_pass"] for v in SUMMARY["dynamic"]["gates"].values())


def test_the_parity_with_the_post_is_recorded_and_the_known_misses_are_named():
    p = SUMMARY["parity"]
    assert p["window"] == ["1999-12-31", "2026-09-30"]
    for n in ("SPY", "ZMIX", "ZAV", "NOB", "HALF", "RSST100", "GDE100", "AVUV100", "ZROZ100"):
        assert all(p["steps12"][n]["within"].values()) and p["steps12"][n]["worst_10y_within"], n
    assert not any(p["steps12"]["SPMO100"]["within"].values())      # the post's SPMOSIM is not in the store: the proxy is the documented difference
    assert p["steps12"]["EVEN"]["within"]["cagr"] is False
    assert abs(p["sweep"]["share_dual"] - run.POST19["share_dual"]) < 0.02


def test_the_premium_haircut_orders_cagr_and_leaves_spy_alone():
    for n in ("ZMIX", "ZAV", "NOB", "EVEN", "HALF"):
        assert SUMMARY["premium"]["1.0"][n]["cagr"] > SUMMARY["premium"]["0.5"][n]["cagr"] > SUMMARY["premium"]["0.0"][n]["cagr"]
    assert SUMMARY["premium"]["0.5"]["SPY"]["cagr"] == pytest.approx(SUMMARY["premium"]["1.0"]["SPY"]["cagr"], abs=1e-12)


def test_the_walk_forward_tracks_are_after_tax_and_cover_the_registered_window():
    d = SUMMARY["dynamic"]
    assert d["oos_start"] == "2006-01-03" and d["oos_end"] == "2026-11-27" and d["decision_years"] == list(range(2005, 2026))
    for n, t in d["tracks"].items():
        assert t["net"]["cagr"] <= t["gross"]["cagr"] + 1e-12, n
        assert t["cagr_after_tax"] == t["net"]["cagr"] and t["sharpe_after_tax"] == t["net"]["sharpe"]
    assert d["tracks"]["SPY"]["net"] == d["tracks"]["SPY"]["gross"]
    assert set(d["tracks"]["C1"]["chosen"]) == {str(y) for y in range(2005, 2026)}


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
    st, h1 = SUMMARY["strategies"], SUMMARY["h1_test"]
    quoted = [f"{st['ZMIX']['headline']['cagr']:.2%}", f"{st[run.BENCH]['headline']['cagr']:.2%}", f"{st['ZMIX']['headline']['max_drawdown']:.1%}",
              f"{h1['diff']:+.3f}", f"{h1['p_jkm']:.3f}", f"{1 - h1['p_diff_pos']:.3f}", f"{SUMMARY['sweep']['share_dual']:.1%}",
              f"{SUMMARY['pbo']['mixes_10626']['pbo']:.3f}", f"{SUMMARY['dynamic']['pbo']['n_blocks_10']['pbo']:.3f}", f"{SUMMARY['n_trials_family']:,}",
              f"{SUMMARY['dynamic']['tracks']['C1']['cagr_after_tax']:.2%}", f"{SUMMARY['dynamic']['tracks']['NOB']['cagr_after_tax']:.2%}",
              f"{SUMMARY['dynamic']['tracks']['C2']['sharpe_after_tax']:.3f}", f"{SUMMARY['dynamic']['tracks']['ZMIX']['sharpe_after_tax']:.3f}",
              f"{st['ZMIX']['gates']['detail']['dsr']['p_value_family']:.3f}", f"{SUMMARY['bootstrap']['half']['ZMIX']['p_worse']:.1%}",
              f"{SUMMARY['bootstrap']['half']['R10G90']['p_worse']:.1%}"]
    assert [q for q in quoted if q not in report] == []
