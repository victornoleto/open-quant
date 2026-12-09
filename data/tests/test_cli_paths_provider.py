"""The CLI commands, `paths.load_env` and the provider helpers, offline."""

import gzip
import types

import duckdb
import pandas as pd
import pytest

from oq_data import cli, paths, provider, store


def fake_provider(calls):
    def import_local(root, con):
        calls.append(("import", root))
        return {"demo": 3, "demo/extra": 2}

    def sync(con, since=None, symbols=None):
        calls.append(("sync", since, symbols))
        return {"demo": 1}

    return types.SimpleNamespace(name="demo", datasets=lambda: ["demo", "demo/extra"], import_local=import_local,
                                 sync=sync)


def test_import_and_sync_run_the_provider_and_log_it(db, tmp_path, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli, "get", lambda name: fake_provider(calls))
    assert cli.main(["import", "demo", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "import demo: 5 rows" in out and "demo/extra" in out
    assert cli.main(["sync", "demo", "--symbols", "A,B", "--since", "2020-01-01"]) == 0
    assert calls == [("import", tmp_path), ("sync", "2020-01-01", ["A", "B"])]
    log = store.sql("select dataset, rows, status from sync_log order by status, dataset")
    assert log.values.tolist() == [["demo", 3, "import"], ["demo/extra", 2, "import"], ["demo", 1, "sync"]]


def test_init_and_providers_commands(db, capsys):
    assert cli.main(["init"]) == 0
    assert "schema ready" in capsys.readouterr().out
    assert cli.main(["providers"]) == 0
    assert "fred" in capsys.readouterr().out


def test_status_lists_symbols_held_by_more_than_one_provider(db, capsys):
    bars = pd.DataFrame({"d": pd.to_datetime(["2020-01-02"]), "c": [1.0]})
    with store.writer() as con:
        store.put_bars(con, "alpha", "SPY", "us-etf", "1d", bars)
        store.put_bars(con, "zeta", "SPY", "us-etf", "1d", bars)
    cli.status()
    out = capsys.readouterr().out
    assert "1 symbols in more than one provider" in out and "alpha" in out


def test_check_prints_the_items_with_gaps(db, capsys):
    days = pd.date_range("2020-01-01", periods=5).append(pd.date_range("2020-02-01", periods=5))
    store.write("total", "SPY", pd.Series(1.0, index=days), provider="alpha")
    assert cli.main(["check"]) == 0
    out = capsys.readouterr().out
    assert "1 with gaps" in out and "alpha:total:SPY" in out


def test_compact_aborts_when_the_copy_loses_rows(db, monkeypatch):
    store.write("total", "SPY", pd.Series([1.0, 2.0], index=pd.date_range("2020-01-01", periods=2)), provider="alpha")
    real = duckdb.connect

    class Lossy:
        def __init__(self, con):
            self.con = con

        def execute(self, sql, *args):
            if sql.startswith("select count(*) from ") and "old." not in sql:
                return self.con.execute("select 0")
            return self.con.execute(sql, *args)

        def close(self):
            self.con.close()

    monkeypatch.setattr(duckdb, "connect", lambda *a, **k: Lossy(real(*a, **k)))
    with pytest.raises(SystemExit, match="compact aborted"):
        cli.compact()
    assert store.read("total", "SPY").tolist() == [1.0, 2.0]


def test_load_env_reads_pairs_without_overriding(tmp_path, monkeypatch):
    monkeypatch.delenv("OQ_TEST_A", raising=False)
    monkeypatch.delenv("OQ_TEST_B", raising=False)
    monkeypatch.setenv("OQ_TEST_KEEP", "shell")
    env = tmp_path / ".env"
    env.write_text("# comment\n\nnot a pair\nexport OQ_TEST_A='one'\nOQ_TEST_B = \"two\"\nOQ_TEST_KEEP=file\n")
    paths.load_env(env)
    assert (paths.os.environ["OQ_TEST_A"], paths.os.environ["OQ_TEST_B"]) == ("one", "two")
    assert paths.os.environ["OQ_TEST_KEEP"] == "shell"
    monkeypatch.delenv("OQ_TEST_A")
    monkeypatch.delenv("OQ_TEST_B")


def test_load_env_ignores_a_missing_file(tmp_path):
    paths.load_env(tmp_path / "absent.env")


def test_get_unknown_provider_lists_the_known_ones():
    with pytest.raises(SystemExit, match="unknown provider 'nope': one of .*fred"):
        provider.get("nope")
    assert provider.get("fred").name == "fred"


def test_http_get_sends_a_generic_client_name(monkeypatch):
    seen = {}

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return b"body"

    def urlopen(req, timeout):
        seen.update(url=req.full_url, data=req.data, agent=req.get_header("User-agent"),
                    extra=req.get_header("X-key"), timeout=timeout)
        return Resp()

    monkeypatch.setattr(provider.urllib.request, "urlopen", urlopen)
    assert provider.http_get("https://example.test/x", b"q", {"X-key": "k"}, timeout=5) == b"body"
    assert seen == {"url": "https://example.test/x", "data": b"q", "agent": "Mozilla/5.0 (open-quant data sync)",
                    "extra": "k", "timeout": 5}


def test_raw_versions_newest_first_and_gunzip(tmp_path):
    for v in ("v1", "v10", "v2", "vx"):
        (tmp_path / v).mkdir()
        (tmp_path / v / "a.csv").write_text(v)
    assert [p.parent.name for p in provider.raw_versions(tmp_path, "a.csv")] == ["v10", "v2", "v1"]
    plain, packed = tmp_path / "v1" / "a.csv", tmp_path / "b.csv.gz"
    packed.write_bytes(gzip.compress(b"zipped"))
    assert provider.gunzip(plain) == b"v1"
    assert provider.gunzip(packed) == b"zipped"


def test_merge_keeps_an_agreeing_copy_that_adds_nothing_older():
    base = pd.Series([1.0, 2.0, 3.0], index=pd.date_range("2020-01-01", periods=3))
    out, notes = provider.merge_same_vendor([base, base.iloc[1:]])
    assert out.tolist() == [1.0, 2.0, 3.0] and notes == []
