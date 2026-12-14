"""The committed results back the report: counts, the leg regressions of RSST, NTSX and GDE, the parity cells, the catalog rows, the figures."""

import json
import sys
from pathlib import Path

import pytest
import yaml

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402
import run  # noqa: E402

META = yaml.safe_load((STUDY / "meta.yaml").read_text())
SUMMARY = json.loads((STUDY / "results/summary.json").read_text())
FIGURES = ("fig01-risk-return", "fig02-leg-betas", "fig03-corr-spy")


def test_the_catalog_is_not_a_hypothesis_test():
    assert META["kind"] == "catalog" and META["n_trials"] == 0
    assert "bars" not in META and "hypotheses" not in META


def test_counts():
    assert SUMMARY["counts"] == {"listed": 36, "watchlist": 2, "ucits": 4, "closed": 4, "filed": 1, "excluded": 0, "new_in_rule": 1,
                                 "with_stats": 39, "short": 5, "regression_eligible": 14, "cagr_available": 22}
    assert SUMMARY["as_of"] == "2026-12-14" and SUMMARY["last_session"] == "2026-11-27"


def test_every_catalog_row_in_the_summary_is_the_row_of_catalog_yaml():
    rows = C.load_catalog()
    assert [{k: r[k] for k in rows[i]} for i, r in enumerate(SUMMARY["catalog"])] == run.plain(rows)


def test_launch_starts_and_the_short_marks():
    by = {r["ticker"]: r["stats"] for r in SUMMARY["catalog"] if r["stats"]}
    assert by["SPLS"]["start"] == "2026-01-16" and by["GOLY"]["start"] == "2025-01-06"
    assert {t for t, s in by.items() if s["short"]} == {"SPXP", "DBAR", "SMTJ", "WSLS", "GMIX"}
    assert by["RSST"]["cagr"] == pytest.approx(16.3, abs=0.05) and by["RSST"]["max_drawdown"] == pytest.approx(-30.8, abs=0.05)
    assert all(s["cagr"] is None for s in by.values() if s["sessions"] < 252)


def test_leg_regressions_of_rsst_ntsx_and_gde():
    reg = SUMMARY["regressions"]
    assert set(reg) == set(META["regression"]["legs"]) and "RSBA" not in reg and "GOLY" not in reg
    for fund, (a, b_, leg_a, leg_b), r2 in (("RSST", (1.08, 0.86, "SPY", "DBMF"), 0.89), ("NTSX", (0.91, 0.47, "SPY", "IEF"), 0.99),
                                            ("GDE", (0.88, 0.87, "SPY", "GLD"), 0.98)):
        b = reg[fund]["betas"]
        assert b[leg_a]["beta"] == pytest.approx(a, abs=0.005) and b[leg_b]["beta"] == pytest.approx(b_, abs=0.005)
        assert reg[fund]["r2"] == pytest.approx(r2, abs=0.005)
    assert reg["RSST"]["effective_leverage"] == pytest.approx(1.94, abs=0.005)


def test_robustness_has_every_regression_in_each_variant():
    rob = SUMMARY["robustness"]
    assert set(rob["a_daily"]) == set(rob["c_last24m"]) == set(SUMMARY["regressions"]) and set(rob["b_kmlm"]) == {"RSST", "RSBT", "PRAE"}
    assert rob["a_daily"]["RSST"]["frequency"] == "DAILY" and rob["c_last24m"]["RSST"]["start"] >= "2024-11-27"


def test_parity_with_comment_13():
    p = SUMMARY["parity"]
    assert (p["cells_within"], p["cells_total"]) == (13, 14)
    outside = [t for t, c in p["cells"].items() if not (c["cagr"]["within"] and c["max_drawdown"]["within"])]
    assert outside == ["RSSB"]
    assert p["episode"]["RSST"]["return"] == pytest.approx(-29.0, abs=0.05)


def test_post_aum_parser():
    assert run.post_aum_usd_m("$563M") == 563 and run.post_aum_usd_m("$1.34B") == 1340
    assert run.post_aum_usd_m("$2M-86M*") is None and run.post_aum_usd_m("EUR 91M") is None and run.post_aum_usd_m(None) is None


def test_figures_exist():
    for f in FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000


def test_net_assets_gaps_are_split_into_price_and_flows():
    by = {r["ticker"]: r for r in SUMMARY["catalog"]}
    assert by["BTGD"]["price_move_since_post"]["pct"] < -30 and by["BTGD"]["aum_vs_post_ex_price"] > 0.8  # price explains most of the gap
    assert by["RSSX"]["aum_vs_post_ex_price"] < 0.5  # price does not explain RSSX's $25M against the post's $103M
    assert by["SMTJ"]["aum_vs_post"] is None  # the post gave a range
