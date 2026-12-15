"""Study portfolio/007: the key numbers of results/summary.json are pinned (the run itself is `src/run.py`; this reads what it wrote).
Importing `run` loads the source studies' modules but reads no data."""

import json
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
S = json.loads((STUDY / "results" / "summary.json").read_text())


def _verdicts():
    import sys
    sys.path.insert(0, str(STUDY / "src"))
    import account as A  # noqa: F401
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_007", STUDY / "src" / "run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_identities_hold():
    assert all(v["ok"] for v in S["identities"].values())


def test_the_verdicts_are_recomputed_from_the_numbers():
    m = _verdicts()
    assert m.verdicts(S) == S["hypotheses"]
    assert S["hypotheses"] == {f"H{i}": True for i in range(1, 9)}


def test_the_choice_rule_keeps_the_current_rule():
    m = _verdicts()
    rows = S["rebalancing"]["rows"]
    got, want = m.A.choose(rows, "d5_BAND5", m.TH), S["rebalancing"]["choice"]     # summary.json is written with sorted keys
    assert sorted(got.pop("admissible")) == sorted(want["admissible"]) == ["b_ANNUAL", "c_MONTHLY", "d10_BAND10", "d5_BAND5", "g_SIDE"]
    assert got == {k: v for k, v in want.items() if k != "admissible"} == {"best": "b_ANNUAL", "winner": "d5_BAND5", "kept_current": True}


def test_the_headline_numbers():
    p = S["performance"]
    assert p["ACCOUNT|long"]["cagr"] == pytest.approx(0.23249, abs=5e-5)
    assert p["ACCOUNT|long"]["max_dd"] == pytest.approx(-0.37425, abs=5e-5)
    assert p["ACCOUNT|real"]["cagr"] == pytest.approx(0.26777, abs=5e-4)
    assert p["CORE|long"]["cagr"] == pytest.approx(0.1499, abs=5e-4)
    assert S["proxy"]["passes"] is False and S["proxy"]["corr"] == pytest.approx(0.7474, abs=1e-4)
    assert S["rolling"]["10"]["windows"] == 347 and S["rolling"]["10"]["skipped"] == 0
    assert S["monte_carlo"]["horizons"]["20"]["ACCOUNT@1"]["p_dd_below_floor"] == pytest.approx(0.019, abs=0.002)
    assert S["overfit"]["required_passed"] == 4 and S["overfit"]["n_family"] == 138396128
