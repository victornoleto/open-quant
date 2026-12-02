import pytest

from oq_data import store


@pytest.fixture
def db(tmp_path, monkeypatch):
    """An empty market database in a temporary folder; the store reads and writes it."""
    path = tmp_path / "market.duckdb"
    monkeypatch.setattr(store, "DB", path)
    store.reset()
    with store.writer():
        pass
    yield path
    store.reset()
