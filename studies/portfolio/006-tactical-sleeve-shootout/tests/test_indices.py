"""Tests of addendum 3's own code (src/indices.py): offline, synthetic data and the written results."""

import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
spec = importlib.util.spec_from_file_location("indices_006", STUDY / "src" / "indices.py")
I = importlib.util.module_from_spec(spec)  # noqa: E741
spec.loader.exec_module(I)


def test_rolling_share_counts_the_windows_above_the_index():
    days = pd.bdate_range("2000-01-03", "2012-12-31")
    flat = pd.Series(1.0, days)
    up = pd.Series([1.0001 ** i for i in range(len(days))], days)
    assert I.rolling_share(up, flat) == {"share": 1.0, "n": 35 + 1}
    assert I.rolling_share(flat, up)["share"] == 0.0


def test_rolling_share_without_a_full_window():
    days = pd.bdate_range("2000-01-03", "2005-01-03")
    assert I.rolling_share(pd.Series(1.0, days), pd.Series(1.0, days)) == {"share": None, "n": 0}


def test_every_registered_rule_and_hold_is_run():
    for b in ("NDX", "SPX"):
        ran = {k for k, v in I.ADD["rules"][b].items() if not v.startswith("not run")}
        assert set(I.RULES[b]) == ran | set(I.ADD["holds"][b])


def test_written_results_cover_the_registered_windows():
    path = STUDY / "results" / "indices.json"
    if not path.exists():
        pytest.skip("run src/indices.py first")
    s = json.loads(path.read_text())
    assert set(s["blocks"]) == set(I.BLOCKS)
    for b, (index, _, _) in I.BLOCKS.items():
        assert set(s["blocks"][b]["rows"]) == set(I.RULES[index])
    assert (STUDY / "results" / "indices.md").read_text() == I.tables(s)
