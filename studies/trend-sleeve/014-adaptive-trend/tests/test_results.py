"""Study trend-sleeve/014: the key numbers of results/summary.json are pinned (the run itself is `src/run.py`; this reads what it wrote)."""

import json
import subprocess
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
S = json.loads((STUDY / "results" / "summary.json").read_text())
PREREG = "ecdcf08"


def test_the_verdicts_are_the_ones_read_from_this_run():
    assert S["verdicts"] == {"H1": True, "H2": True, "H3": True, "H4": False, "H5": True, "H6": False, "H7": False, "H8": True, "H9": True, "H10": True}


def test_integrity():
    i = S["identities"]
    assert i["FINAL_base_is_015"]["cagr"]["abs_diff"] <= 1e-6 and i["FINAL_base_is_015"]["mdd"]["abs_diff"] <= 1e-6
    assert i["bh_is_post"]["ok"]
    assert i["weights_sum"]["max_abs_diff"] <= 1e-12
    assert i["no_look_ahead"] == {"cuts": 12, "changed": 0}


def test_replication():
    r = S["replication"]
    assert r["n_ok"] == 7 and r["n"] == 7
    assert r["post"]["full_open"]["cagr"]["rebuilt"] == pytest.approx(0.53721, abs=5e-5)
    assert r["post"]["full_open"]["mdd"]["rebuilt"] == pytest.approx(-0.45561, abs=5e-5)
    assert r["post"]["bh_tqqq"]["cagr"]["rebuilt"] == pytest.approx(0.3792, abs=5e-5)


def test_the_swap_rule_passes():
    p = S["rulers"]["P"]["MAIN"]
    a = p["rows"]["ADAPTIVE"]
    assert p["decision"]["swap"] is True and p["decision"]["failed"] == []
    assert a["cagr"] == pytest.approx(0.171296, abs=5e-5)
    assert a["vs_base"]["gap"] == pytest.approx(0.034764, abs=5e-5) and a["vs_base"]["p"] == pytest.approx(0.9998, abs=1e-4)
    assert a["delta_mdd"] == pytest.approx(0.018854, abs=5e-5)
    assert a["vs_tat"]["p"] == pytest.approx(0.8212, abs=1e-4)
    assert p["gates"]["detail"]["pbo"] == pytest.approx(0.36884, abs=1e-4)
    assert p["rows"]["NO_TMF"]["delta_mdd"] < -0.02                 # without TMF the drawdown clause fails


def test_overfit_and_monte_carlo():
    assert S["configs"]["pbo"]["SYN_NDX"]["pbo"] == pytest.approx(0.14538, abs=1e-4)
    assert S["configs"]["grid"]["REAL"]["rank"] == 15 and S["configs"]["grid"]["SYN_NDX_PRE2010"]["rank"] == 17
    assert S["mc"]["NDX"]["p_mdd_shallower"] == pytest.approx(0.9826) and S["mc"]["NDX"]["p_cagr_higher"] == pytest.approx(0.7498)


def test_addendum_logvol():
    a = S["addendum"]
    assert a["cells"]["full_open"]["cagr"]["rebuilt"] == pytest.approx(0.55580, abs=5e-5)
    assert all(c["ok"] for c in a["cells"].values())
    assert S["hypotheses"]["H10"]["mean_abs_gap_logvol"] < S["hypotheses"]["H10"]["mean_abs_gap_registered"]
    assert a["p_main"]["rows"]["LOGVOL"]["vs_base"]["gap"] == pytest.approx(0.0344, abs=5e-4)
    assert S["trials"]["counted"] == 752


def test_addendum_registered_before_its_run():
    out = subprocess.run(["git", "log", "--format=%h", "--", str(STUDY / "addendum.yaml")], capture_output=True, text=True, cwd=STUDY).stdout.split()
    assert out == ["ab864a0"]


def test_meta_is_untouched_since_the_pre_registration():
    out = subprocess.run(["git", "log", "--format=%h", "--", str(STUDY / "meta.yaml")], capture_output=True, text=True, cwd=STUDY).stdout.split()
    assert out == [PREREG]
