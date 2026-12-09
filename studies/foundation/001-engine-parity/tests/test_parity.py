"""The parity summary carries per-tool aggregates only: nothing from the reference site's responses."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import parity  # noqa: E402

GOOD = {"generated": "2026-12-06", "tolerance": {"rtol": 1e-6, "atol": 1e-9},
        "tools": {"backtest": {"cases": 3, "numeric_fields": 1200, "outside_tolerance": 0, "failed_tests": 0,
                               "max_rel_err": 2e-7, "p99_rel_err": 1e-9}}}


def test_validate_accepts_schema():
    assert parity.validate(GOOD) == GOOD


@pytest.mark.parametrize("bad", [
    {**GOOD, "cases": {"x": [1.0]}},
    {**GOOD, "tools": {"backtest": {**GOOD["tools"]["backtest"], "case_values": [1.0]}}},
    {**GOOD, "tools": {"backtest": {**GOOD["tools"]["backtest"], "cases": "x"}}},
    {**GOOD, "tools": {"backtest": {k: v for k, v in GOOD["tools"]["backtest"].items() if k != "failed_tests"}}},
    {**GOOD, "tolerance": {"rtol": 1e-6}},
])
def test_validate_rejects_anything_beyond_aggregates(bad):
    with pytest.raises(ValueError):
        parity.validate(bad)


def test_main_writes_results(tmp_path):
    import json
    src = tmp_path / "in.json"
    src.write_text(json.dumps(GOOD))
    out = parity.main(src, tmp_path / "parity.json")
    assert json.loads(out.read_text()) == GOOD
