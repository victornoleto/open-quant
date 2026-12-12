"""Locks the numbers of the run of study brazil/003 that the report quotes, and checks that the written verdicts follow from them."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

S = json.loads((STUDY / "results" / "summary.json").read_text())


def test_the_verdicts_follow_from_the_written_parts():
    v = C.verdicts(S["parts"])
    assert {h: x["pass"] for h, x in v.items()} == S["verdicts"]
    assert S["verdicts"] == {"H1": False, "H2": False, "H3": False, "H4": True, "H5": False, "H6": True, "H7": False, "H8": True}


def test_the_parity_with_the_post():
    assert S["parity"]["within"] == 4 and S["parity"]["in_top"] == 0
    assert S["parity"]["tickers"]["CGAS5"]["rebuilt"] == pytest.approx(0.2635, abs=1e-4)


def test_the_headline_against_the_benchmarks():
    assert S["grid"][S["headline"]]["cagr"] == pytest.approx(0.0555, abs=1e-4)
    assert S["benchmarks"]["IBOV"]["cagr"] == pytest.approx(0.0944, abs=1e-4)
    assert S["benchmarks"]["DIVO11"]["cagr"] == pytest.approx(0.1013, abs=1e-4)
    assert len(S["grid"]) == S["n_trials"] == 12


def test_survivorship_and_the_split_residual():
    assert S["parts"]["gap_today"] == pytest.approx(0.0598, abs=1e-4)
    assert S["parts"]["gap_neutral"] == pytest.approx(0.0150, abs=1e-4)
    assert S["jumps"]["eligible"]["residual"] == 84 and S["jumps"]["eligible"]["candidates"] == 296
    assert S["hypotheses"]["H7"]["large"] is True


def test_identities():
    assert S["identities"]["i_one_stock"]["gap"] <= S["identities"]["tolerance"]["i"]
    assert abs(S["identities"]["ii_vendor_petr3"]["cagr_gap"]) > S["identities"]["tolerance"]["ii"]  # the check fails and the report says so


def test_the_gates():
    assert S["gates"]["passed_required"] == 1 and S["gates"]["passes"]["pbo"] is True


def test_the_held_jumps_and_the_suspect_event_of_the_longer_window():
    held = [j for j in S["held_jumps"] if j["kind"] == "residual"]
    assert {j["ticker"] for j in held} == {"MGLU3", "CYRE3"} and {j["date"] for j in held} == {"2026-10-26"}
    assert held[0]["ibov_same_day"] == pytest.approx(-0.1388, abs=1e-4)
    assert S["robustness"]["long_headline_unmatched_large_ignored"]["cagr"] == pytest.approx(0.0876, abs=1e-4)


def test_the_descriptive_checks_of_the_validation_round():
    r = S["robustness"]
    assert r["hand_picked_artifacts_replaced"]["cagr"] == pytest.approx(0.0497, abs=1e-4)
    assert r["universe_ew_with_series"]["cagr"] == pytest.approx(0.0906, abs=1e-4)
    assert [a["ticker"] for a in S["hand_picked_artifacts"]] == ["BBDC4", "VIVT4", "VIVT4"]
    assert S["headline_names_without_a_2026_bar"]["PCAR4"]["last_bar"] == "2020-02-28"
