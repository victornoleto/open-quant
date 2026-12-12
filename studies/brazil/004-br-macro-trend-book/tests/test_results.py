"""Locks the numbers of the run of study brazil/004 that the report quotes, and checks that the written verdicts follow from them."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

STUDY = Path(__file__).resolve().parents[1]
S = json.loads((STUDY / "results" / "summary.json").read_text())
META = yaml.safe_load((STUDY / "meta.yaml").read_text())


def test_the_verdicts_follow_from_the_values_and_the_registered_bars():
    h, bars = S["hypotheses"], META["bars"]
    assert S["verdicts"] == {k: v["pass"] for k, v in h.items()}
    assert S["verdicts"] == {"H1": True, "H2": True, "H3": False, "H4": False, "H5": False, "H6": False, "H7": True, "H8": True}
    assert h["H2"]["pass"] == (h["H2"]["value"] >= bars["h2"]["cagr_gap_min"])
    assert h["H7"]["pass"] == (h["H7"]["value"] >= bars["h7"]["p_gt1_min"])
    assert abs(S["parity"]["gap_cagr"]) <= bars["h1"]["cagr_tol"] and abs(S["parity"]["gap_max_drawdown"]) <= bars["h1"]["mdd_tol"]


def test_the_trend_book():
    head = S["grid"][S["headline"]]
    assert head["cagr"] == pytest.approx(0.1615, abs=1e-4) and head["cdi_cagr"] == pytest.approx(0.1038, abs=1e-4)
    assert head["max_drawdown"] == pytest.approx(-0.2300, abs=1e-4) and head["sharpe"] == pytest.approx(0.405, abs=1e-3)
    assert S["trend_gates"]["n_passed"] == 2 and S["trend_gates"]["gates"]["pbo"]["pbo"] == pytest.approx(0.870, abs=1e-3)
    assert S["di1_proxy"]["gap"] == pytest.approx(0.0447, abs=1e-4)
    assert len(S["grid"]) == 16 and S["n_trials"] == META["n_trials"] == 148


def test_no_layer_entered():
    assert S["accepted"] == []
    assert S["final"] == S["grid"][S["headline"]]
    assert [S["layers"][n]["gates"]["n_passed"] for n in ("carry", "copom", "skew")] == [1, 1, 1]


def test_the_parity_gap_starts_where_the_rates_source_changes():
    gaps = {int(y): v["rebuilt"] - v["legacy"] for y, v in S["parity"]["yearly"].items()}
    assert max(abs(g) for y, g in gaps.items() if y < 2023) < 0.001
    assert gaps[2025] == pytest.approx(-0.127, abs=1e-3)
