"""Study portfolio/006: the key numbers of results/summary.json are pinned (the run itself is `src/run.py`; this reads what it wrote)."""

import json
import sys
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import shootout as SH  # noqa: E402

S = json.loads((STUDY / "results" / "summary.json").read_text())


def test_the_verdicts_are_recomputed_from_the_numbers():
    assert SH.verdicts(S) == S["hypotheses"]
    assert S["hypotheses"] == {"H1": True, "H2": True, "H3": True, "H4": False, "H5": True, "H6": True, "H7": False, "H8": True}


def test_the_decision_follows_the_frozen_objective():
    d = S["objective"]["decision"]
    assert SH.decide(S["objective"]["rows"]) == d
    assert (d["winner"], d["weight"], d["kept_reference"]) == ("AROON", 0.3, False)
    assert len(d["admissible"]) == 10


def test_integrity():
    i = S["identities"]
    assert all(v["ok"] for v in i.values())
    assert i["FINAL_base_is_000"]["abs_diff"] <= 1e-6
    assert i["no_look_ahead"]["changed"] == 0


def test_key_numbers():
    r = S["objective"]["rows"]
    assert r["AROON|0.3"]["cagr_long"] == pytest.approx(0.2339, abs=5e-4)
    assert r["AROON|0.3"]["mdd_long"] == pytest.approx(-0.4449, abs=5e-4)
    assert r["LOGVOL|0.3"]["cagr_long"] == pytest.approx(0.2325, abs=5e-4)
    assert r["LOGVOL|0.3"]["mdd_long"] == pytest.approx(-0.3742, abs=5e-4)
    assert r["M4UX|0.3"]["cagr_long"] == pytest.approx(0.1853, abs=5e-4)
    assert S["pbo"]["pbo"] == pytest.approx(0.166, abs=1e-3)
    assert S["gates"]["n_family"] == 138396128
    assert S["mc"]["AROON|0.3"]["p_mdd_ok"] == pytest.approx(0.884, abs=1e-3)


def test_addendum_2_execution():
    e = json.loads((STUDY / "results" / "execution.json").read_text())
    assert e["hypotheses"] == {"H9": True, "H10": False, "H11": False}
    assert e["decision"]["fill"] == "D1_OPEN"
    assert e["identity"]["abs_diff"] <= 1e-12
