"""Study trend-sleeve/013: the key numbers of results/summary.json are pinned (the run itself is `src/run.py`; this reads what it wrote)."""

import json
import subprocess
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
S = json.loads((STUDY / "results" / "summary.json").read_text())
PREREG = "48ddb24"


def test_the_registered_counts():
    assert S["family"] == {"n": 138_395_362, "also_at": [152, 149, 153, 300], "registered": 152, "counted": 152}
    assert len(S["decision_a"]["rows"]) == 16


def test_the_base_matches_the_earlier_studies():
    i = S["identities"]
    assert i["S_base_is_017"]["cagr"]["abs_diff"] <= 1e-6 and i["FINAL_base_is_015"]["mdd"]["abs_diff"] <= 1e-6
    assert i["S_base_is_017"]["cagr"]["this"] == pytest.approx(0.14999975, abs=1e-7)
    assert i["FINAL_base_is_015"]["mdd"]["this"] == pytest.approx(-0.40471187, abs=1e-7)
    assert i["weights_sum"]["max_abs_diff"] <= 1e-12
    assert max(i["prepass_is_sim"]["max_rel_error"].values()) <= i["prepass_is_sim"]["tolerance"]


def test_no_look_ahead():
    la = S["no_look_ahead"]
    assert la["total_changed"] == 0 and la["cuts"] == 12 and la["rules"] == ["OLYMPUS", "GPA_OG", "RSI5"]


def test_the_verdicts_are_the_ones_read_from_this_run():
    assert S["verdicts"] == {"H1": True, "H2": True, "H3": True, "H4": True, "H5": True, "H6": True, "H7": False, "H8": False, "H9": True, "H10": True}


def test_replication_and_parity():
    h = S["hypotheses"]
    assert h["H1"]["n_reproduce"] == 8 and h["H1"]["failed"] == ["gpa_og_no_v2"]
    assert h["H2"]["n_ok"] == 319 and h["H2"]["n"] == 348
    assert h["H2"]["gates_exact"] == h["H2"]["gates_draft"] == {"vs_final": 2, "vs_rot100": 1}


def test_decision_a_no_swap():
    d = S["decision_a"]
    assert d["n_swap"] == 0 and d["best_gap"] == "H4_ROTVR" and d["passing_i_and_iii"] == ["H3_ROTV", "H4_ROTVR"]
    assert S["hypotheses"]["H3"]["best_gap_value"] == pytest.approx(0.006449, abs=5e-5)


def test_decision_b_no_swap():
    w = S["whole"]
    assert w["n_swap"] == 0
    o = w["vs_final"]["OLYMPUS"]
    assert o["cagr"] == pytest.approx(0.14713, abs=5e-5) and o["base_cagr"] == pytest.approx(0.13193, abs=5e-5)
    assert o["vs_base"]["gap"] == pytest.approx(0.013425, abs=5e-5) and o["vs_base"]["p"] == pytest.approx(0.7976, abs=1e-4)
    assert o["delta_mdd"] == pytest.approx(0.08958, abs=5e-5)


def test_the_two_failed_hypotheses():
    h = S["hypotheses"]
    assert h["H7"]["p_mdd"] == pytest.approx(0.05) and h["H7"]["p_cagr"] == pytest.approx(0.109, abs=1e-3)
    assert h["H8"]["rank_corr"] == pytest.approx(0.065, abs=1e-3) and h["H8"]["n"] == 125


def test_meta_is_untouched_since_the_pre_registration():
    out = subprocess.run(["git", "log", "--format=%h", "--", str(STUDY / "meta.yaml")], capture_output=True, text=True, cwd=STUDY).stdout.split()
    assert out == [PREREG]
