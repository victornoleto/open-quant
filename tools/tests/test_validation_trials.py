"""Trial ledger and its registry of pre-registered families."""

import pytest
import yaml

from oq_tools.validation import trials

FAMILY = {"opened": "2026-12-07", "hypothesis": "h", "differs_from": "none", "power": 0.5}


@pytest.fixture
def files(tmp_path):
    reg, led = tmp_path / "families.yaml", tmp_path / "TRIALS.csv"
    reg.write_text(yaml.safe_dump({"lens": FAMILY, "old": {"opened": "2025-01-01", "legacy": True}}))
    led.write_text("date,family,study,n_configs,source\n")
    return reg, led


def row(family="lens", n=3):
    return {"date": "2026-12-07", "family": family, "study": "008-x", "n_configs": n, "source": "meta.yaml"}


def test_family_needs_its_pre_registration(tmp_path):
    reg = tmp_path / "f.yaml"
    reg.write_text(yaml.safe_dump({"bad": {"opened": "2026-12-07", "hypothesis": "h"}}))
    with pytest.raises(ValueError, match="differs_from, power"):
        trials.families(reg)
    reg.write_text(yaml.safe_dump({"bad": {"hypothesis": "h"}}))
    with pytest.raises(ValueError, match="opened"):
        trials.families(reg)


def test_legacy_family_skips_the_check(files):
    assert set(trials.families(files[0])) == {"lens", "old"}


def test_record_and_count(files):
    reg, led = files
    trials.record(row(), ledger=led, registry=reg)
    trials.record(row(n=5), ledger=led, registry=reg)
    trials.record(row("old", 2), ledger=led, registry=reg)
    assert trials.family_n("lens", led, registry=reg) == 8
    assert trials.totals(led) == {"lens": 8, "old": 2, "program": 10}


def test_counts_stop_at_a_ledger_snapshot(files):
    reg, led = files
    for r in (row(), row("old", 2), row(n=5)):
        trials.record(r, ledger=led, registry=reg)
    assert trials.totals(led, rows=2) == {"lens": 3, "old": 2, "program": 5}
    assert trials.family_n("lens", led, registry=reg, rows=1) == 3
    with pytest.raises(ValueError, match="4 rows.*holds 3"):
        trials.totals(led, rows=4)


def test_record_rejects_unknown_family_and_empty_runs(files):
    reg, led = files
    with pytest.raises(ValueError, match="lens, old"):
        trials.record(row("nope"), ledger=led, registry=reg)
    with pytest.raises(ValueError, match="n_configs"):
        trials.record(row(n=0), ledger=led, registry=reg)


def test_unknown_family_count(files):
    with pytest.raises(ValueError, match="lens, old"):
        trials.family_n("nope", files[1], registry=files[0])


def test_repository_ledger_parses():
    assert isinstance(trials.families(), dict)
    assert trials.totals()["program"] >= 0
