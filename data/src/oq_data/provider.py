"""The provider contract, discovery, and helpers providers share.

A provider is one vendor, in `data/providers/<name>/provider.py` (public) or
`data/providers/private/<name>/provider.py` (untracked). The module exposes:

    name: str
    datasets() -> list[str]                                   # what it can write
    import_local(root: Path, con) -> dict[str, int]           # files already on disk under `root`; rows per dataset
    sync(con, since=None, symbols=None) -> dict[str, int]     # network, incremental; rows per dataset

`root` is the folder that holds the legacy repositories (`paths.LEGACY_ROOT`). Credentials come only from
environment variables (loaded from `data/.env`).
"""

from __future__ import annotations

import gzip
import importlib.util
import urllib.request
import sys
from pathlib import Path
from types import ModuleType

import pandas as pd

from .paths import PROVIDERS_DIR

REQUIRED = ("name", "datasets", "import_local", "sync")


def discover(root: Path = PROVIDERS_DIR) -> dict[str, ModuleType]:
    """Every provider module under `root` and `root/private`, by name."""
    found = {}
    for path in sorted(root.glob("*/provider.py")) + sorted((root / "private").glob("*/provider.py")):
        key = f"oq_data_providers.{'private.' if path.parent.parent.name == 'private' else ''}{path.parent.name}"
        spec = importlib.util.spec_from_file_location(key, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[key] = module
        spec.loader.exec_module(module)
        found[module.name] = module
    return found


def get(name: str) -> ModuleType:
    providers = discover()
    if name not in providers:
        raise SystemExit(f"unknown provider {name!r}: one of {', '.join(sorted(providers))}")
    return providers[name]


def agreement(a: pd.Series, b: pd.Series, tol: float = 1e-9) -> tuple[int, float]:
    """Shared index labels and the share of them where the two values are equal within `tol` (relative)."""
    common = a.index.intersection(b.index)
    if common.empty:
        return 0, 0.0
    x, y = a.loc[common].to_numpy(float), b.loc[common].to_numpy(float)
    return len(common), float(((abs(x - y)) <= tol * abs(x).clip(min=1.0)).mean())


def merge_same_vendor(candidates: list[pd.Series], tol: float = 1e-9) -> tuple[pd.Series, list[str]]:
    """One series out of several copies of the same vendor's data.

    The newest and longest copy is the base. Another copy only extends it backwards, and only when the two agree
    on at least 99% of their shared dates; disagreeing copies are dropped and reported."""
    candidates = [c.dropna().sort_index() for c in candidates if len(c.dropna())]
    candidates.sort(key=lambda c: (c.index[-1], len(c)), reverse=True)
    base, notes = candidates[0], []
    for other in candidates[1:]:
        shared, equal = agreement(base, other, tol)
        earlier = other[other.index < base.index[0]]
        if shared and equal >= 0.99:
            if len(earlier):
                base = pd.concat([earlier, base])
                notes.append(f"extended back {len(earlier)} points (agree on {equal:.1%} of {shared})")
        elif len(other):
            notes.append(f"dropped a copy of {len(other)} points (agree on {equal:.1%} of {shared} shared)")
    return base, notes


def http_get(url: str, data: bytes | None = None, headers: dict | None = None, timeout: int = 120) -> bytes:
    """GET (or POST when `data` is given) with a generic client name; raises on HTTP errors."""
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "Mozilla/5.0 (open-quant data sync)",
                                                          **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def raw_versions(folder: Path, key: str) -> list[Path]:
    """Every copy of `key` in a write-once raw store laid out as `folder/v<N>/key`, newest first."""
    paths = [p for p in folder.glob(f"v*/{key}") if p.parent.name[1:].isdigit()]
    return sorted(paths, key=lambda p: int(p.parent.name[1:]), reverse=True)


def gunzip(path: Path) -> bytes:
    data = path.read_bytes()
    return gzip.decompress(data) if path.suffix == ".gz" else data


def write_merged(con, provider: str, kind: str, name: str, candidates: list[pd.Series], log: list[str]) -> int:
    """Merges copies of one vendor series (see `merge_same_vendor`), writes it, and records the decisions."""
    from . import store
    candidates = [c for c in candidates if c is not None and len(c.dropna())]
    if not candidates:
        return 0
    series, notes = merge_same_vendor(candidates)
    log.extend(f"{provider}:{kind}:{name}: {n}" for n in notes)
    return store.put_series(con, provider, kind, name, series)
