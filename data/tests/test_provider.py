import inspect

import pandas as pd
import pytest

from oq_data import cli, store
from oq_data.provider import REQUIRED, discover, merge_same_vendor

PROVIDERS = discover()


def test_providers_are_discovered():
    assert PROVIDERS, "no provider found under data/providers"


@pytest.mark.parametrize("name", sorted(PROVIDERS))
def test_provider_implements_the_contract(name):
    mod = PROVIDERS[name]
    for attr in REQUIRED:
        assert hasattr(mod, attr), f"{name} lacks {attr}"
    assert mod.name == name
    assert mod.datasets() and all(isinstance(d, str) for d in mod.datasets())
    assert list(inspect.signature(mod.import_local).parameters) == ["root", "con"]
    assert list(inspect.signature(mod.sync).parameters) == ["con", "since", "symbols"]


def s(values, start):
    return pd.Series(values, index=pd.date_range(start, periods=len(values)), dtype=float)


def test_merge_same_vendor_extends_back_only_when_copies_agree():
    new = s([3.0, 4.0, 5.0], "2020-01-03")
    old = s([1.0, 2.0, 3.0, 4.0], "2020-01-01")
    out, notes = merge_same_vendor([old, new])
    assert out.tolist() == [1.0, 2.0, 3.0, 4.0, 5.0] and "extended back 2" in notes[0]
    other = s([10.0, 20.0, 30.0], "2019-12-31")
    out, notes = merge_same_vendor([other, new])
    assert out.tolist() == [3.0, 4.0, 5.0] and "dropped" in notes[0]


def test_cli_init_status_and_check(db, capsys):
    store.write("total", "SPY", s([1.0, 2.0, 3.0], "2020-01-01"), provider="alpha")
    assert cli.main(["status"]) == 0
    assert "series/total" in capsys.readouterr().out
    assert cli.main(["check"]) == 0
    assert "0 with duplicates" in capsys.readouterr().out


def test_cli_compact_keeps_every_row(db, capsys):
    store.write("total", "SPY", s([1.0, 2.0, 3.0], "2020-01-01"), provider="alpha")
    store.write("total", "SPY", s([4.0], "2021-01-01"), provider="alpha")
    assert cli.main(["compact"]) == 0
    assert "GiB" in capsys.readouterr().out
    assert store.read("total", "SPY").tolist() == [4.0]
