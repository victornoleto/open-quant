"""Symphony catalog, tree and official backtest tables, written by a provider and read through `store`."""

import json

import pandas as pd
import pytest

from oq_data import store

TREE = {"id": "a1", "step": "root", "name": "Alpha", "children": [{"step": "asset", "ticker": "SPY"}]}


def catalog(*ids, tree_for=()):
    rows = [{"symphony_id": i, "name": f"Name {i}", "created_at": pd.Timestamp("2020-01-02 03:04:05"),
             "edited_at": pd.Timestamp("2021-02-03"), "node_count": 7, "rebalance": "daily",
             "tickers": ["SPY", "BIL"], "record": json.dumps({"symphony_id": i, "stats": {"size": 1}}),
             "tree": json.dumps(TREE) if i in tree_for else None} for i in ids]
    return pd.DataFrame(rows)


def curves(symphony_id="a1"):
    return pd.DataFrame({"symphony_id": symphony_id, "d": pd.to_datetime(["2020-01-03", "2020-01-02", "2020-01-06"]),
                         "equity": [1.1, 1.0, 1.2]})


def weights(symphony_id="a1"):
    return pd.DataFrame({"symphony_id": symphony_id,
                         "d": pd.to_datetime(["2020-01-02", "2020-01-06", "2020-01-02"]),
                         "symbol": ["SPY", "SPY", "BIL"], "w": [0.6, 1.0, 0.4]})


def fill(con, provider="alpha"):
    assert store.put_symphonies(con, provider, catalog("a1", "b2", tree_for=("a1",))) == 2
    assert store.put_symphony_backtests(con, provider, curves(), weights()) == (3, 3)


def test_catalog_is_typed_and_sorted_by_its_read_key(db):
    with store.writer() as con:
        store.put_symphonies(con, "alpha", catalog("b2", "a1", tree_for=("a1",)))
    out = store.sql("select * from symphony")
    assert out.symphony_id.tolist() == ["a1", "b2"]
    row = out.iloc[0]
    assert row.provider == "alpha" and row["name"] == "Name a1" and row.node_count == 7 and row.rebalance == "daily"
    assert row.created_at == pd.Timestamp("2020-01-02 03:04:05") and row.edited_at == pd.Timestamp("2021-02-03")
    assert list(row.tickers) == ["SPY", "BIL"]
    assert store.sql("select record->>'$.stats.size' size from symphony limit 1").iloc[0, 0] == "1"
    assert store.sql("select count(tree) n from symphony").n[0] == 1


def test_tree_comes_back_as_the_original_dict(db):
    with store.writer() as con:
        fill(con)
    assert store.symphony_tree("a1") == TREE


def test_backtest_curve_and_wide_weights(db):
    with store.writer() as con:
        fill(con)
    equity, w = store.symphony_backtest("a1")
    assert equity.name == "equity" and equity.index.name == "date" and isinstance(equity.index, pd.DatetimeIndex)
    assert equity.index.is_monotonic_increasing and equity.tolist() == [1.0, 1.1, 1.2]
    assert list(w.columns) == ["BIL", "SPY"] and w.index.equals(equity.index)
    assert w.loc["2020-01-03"].tolist() == [0.0, 0.0]
    assert w.loc["2020-01-02"].tolist() == [0.4, 0.6] and w.loc["2020-01-06"].tolist() == [0.0, 1.0]


def test_backtest_without_weights_has_no_columns(db):
    with store.writer() as con:
        store.put_symphonies(con, "alpha", catalog("a1", tree_for=("a1",)))
        store.put_symphony_backtests(con, "alpha", curves(), weights().iloc[:0])
    equity, w = store.symphony_backtest("a1")
    assert len(equity) == 3 and w.shape == (3, 0)


def test_writing_again_replaces_the_providers_rows(db):
    with store.writer() as con:
        fill(con)
    with store.writer() as con:
        store.put_symphonies(con, "alpha", catalog("a1", tree_for=("a1",)))
        store.put_symphony_backtests(con, "alpha", curves().iloc[:2], weights().iloc[:1])
    assert store.sql("select count(*) n from symphony").n[0] == 1
    assert store.sql("select count(*) n from symphony_backtest").n[0] == 2
    assert store.sql("select count(*) n from symphony_weight").n[0] == 1


def test_provider_choice_follows_the_priority(db):
    other = {**TREE, "name": "Other"}
    with store.writer() as con:
        fill(con, "zeta")
        store.put_symphonies(con, "alpha", catalog("a1").assign(tree=json.dumps(other)))
    assert store.symphony_tree("a1")["name"] == "Other"
    assert store.symphony_tree("a1", provider="zeta") == TREE
    assert store.symphony_tree("a1", provider="alpha")["name"] == "Other"


def test_unknown_id_and_missing_pieces_raise_actionable_errors(db):
    with store.writer() as con:
        store.put_symphonies(con, "alpha", catalog("a1", "b2", tree_for=("a1",)))
        store.put_symphony_backtests(con, "alpha", curves(), weights())
    with pytest.raises(ValueError, match="unknown symphony 'zz'"):
        store.symphony_tree("zz")
    with pytest.raises(ValueError, match="symphony 'b2' has no tree"):
        store.symphony_tree("b2")
    with pytest.raises(ValueError, match="symphony 'b2' has no official backtest"):
        store.symphony_backtest("b2")
    with pytest.raises(ValueError, match="unknown symphony 'a1' from provider 'nope'"):
        store.symphony_tree("a1", provider="nope")
