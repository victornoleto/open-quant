"""Regression snapshots of this library's own results.

A snapshot is a compact digest of a result: for every field path (list positions collapsed), the values themselves when
there are at most 5, otherwise how many there are, their sum, sum of absolute values, minimum and maximum; non-numeric
values go into a hash. A change above 1e-9 of a field (relative to its magnitude) changes the digest. `tests/requests/<case>.json` holds the request, `tests/snapshots/<case>.json`
the digest. Requests that carry third-party data live in `cases/` beside the market database instead. Regenerate after an intended change of behaviour: `uv run python tools/tests/test_snapshots.py [case-prefix]`.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import math
import pkgutil
from pathlib import Path

import oq_tools
from oq_tools.core import market

HERE = Path(__file__).parent
REQUESTS = HERE / "requests"
LOCAL = market.LOCAL / "cases"  # requests that carry third-party data (bars, fundamentals): kept beside the database
SNAPSHOTS = HERE / "snapshots"
# Stored cases name a tool by its bare module name (`backtest`); this finds the package of oq_tools that holds it.
MODULES = {info.name.rsplit(".", 1)[1]: info.name
           for info in pkgutil.walk_packages(oq_tools.__path__, "oq_tools.") if not info.ispkg}


def module(name: str):
    """The tool module `name` (`backtest`, `tactical`…), whichever package of oq_tools holds it."""
    return importlib.import_module(MODULES[name])
RTOL, ATOL = 1e-9, 1e-9
SHORT = 5  # fields with up to this many numbers are stored value by value


CALLS = "calls/"  # tests/requests/calls/<module>.json: direct calls to functions, `[{function, args, kwargs}]`


def request(case: str):
    """The stored request of a case (`<tool>/<name>`)."""
    path = REQUESTS / f"{case}.json"
    return json.loads((path if path.exists() else LOCAL / f"{case}.json").read_text())


def cases(prefix: str = "", calls: bool = False) -> list[str]:
    names = sorted(str(p.relative_to(root))[:-5] for root in (REQUESTS, LOCAL) for p in root.rglob("*.json"))
    return [n for n in names if n.startswith(prefix) and n.startswith(CALLS) == calls]


def digest(result) -> dict:
    """Field path -> a list of its values (up to 5 numbers), a `count:hash` string (text only) or the aggregate
    `{n, sum, abs, min, max, ...}`."""
    fields: dict[str, dict] = {}

    def walk(node, path: str) -> None:
        if hasattr(node, "tolist") and not isinstance(node, (list, tuple)):  # numpy scalar or array
            node = node.tolist()
        if isinstance(node, dict):
            for key in node:
                walk(node[key], f"{path}.{key}")
        elif isinstance(node, (list, tuple)):
            entry = fields.setdefault(f"{path}[]", {"lists": 0, "items": 0})
            entry["lists"] += 1
            entry["items"] += len(node)
            for item in node:
                walk(item, f"{path}[]")
        else:
            entry = fields.setdefault(path, {})
            if isinstance(node, (int, float)) and not isinstance(node, bool) and math.isfinite(node):
                entry.setdefault("values", []).append(node)
            elif isinstance(node, (bool, str, int, float)) or node is None:
                entry.setdefault("_text", hashlib.sha1()).update(repr(node).encode() + b"\0")
                entry["other"] = entry.get("other", 0) + 1
            else:
                raise TypeError(f"{path}: {type(node).__name__} is not a JSON value")

    walk(result, "$")
    out = {}
    for path, entry in fields.items():
        values, text = entry.pop("values", []), entry.pop("_text", None)
        if text is not None:
            entry["text"] = text.hexdigest()[:16]
        if values and not entry and len(values) <= SHORT:
            out[path] = values
        elif text is not None and not values and set(entry) == {"other", "text"}:
            out[path] = f"{entry['other']}:{entry['text']}"
        else:
            if values:
                floats = [float(v) for v in values]  # plain sums: a huge value overflows to inf instead of raising
                entry.update(n=len(values), sum=sum(floats), abs=sum(map(abs, floats)), min=min(values),
                             max=max(values))
            out[path] = entry
    return out


def _close(x, y, scale: float) -> bool:
    if x is None or y is None:
        return False
    return x == y or abs(x - y) <= ATOL + RTOL * scale  # `==` first: equal infinities are equal


def differences(got: dict, want: dict) -> list[str]:
    out = [f"{path}: field {'added' if path in got else 'removed'}" for path in sorted(set(got) ^ set(want))]
    for path in sorted(set(got) & set(want)):
        a, b = got[path], want[path]
        if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            out += [f"{path}[{i}]: {x!r} != {y!r}" for i, (x, y) in enumerate(zip(a, b))
                    if not _close(x, y, max(abs(x), abs(y)))]
        elif isinstance(a, dict) and isinstance(b, dict):
            for key in sorted(set(a) | set(b)):
                x, y = a.get(key), b.get(key)
                number = (int, float)
                if isinstance(x, number) and isinstance(y, number) and float in (type(x), type(y)):
                    scales = [v for v in (a.get("abs"), b.get("abs")) if isinstance(v, number)]
                    same = _close(x, y, max([abs(x), abs(y), *scales]))  # a sum, at the scale of its field
                else:
                    same = x == y
                if not same:
                    out.append(f"{path}.{key}: {x!r} != {y!r}")
        elif a != b:
            out.append(f"{path}: {a!r} != {b!r}")
    return out


def _text_infinities(fields: dict) -> dict:
    """Non-finite aggregates as the text the snapshot file stores (JSON has no infinity)."""
    for entry in fields.values():
        if isinstance(entry, dict):
            for key, value in entry.items():
                if isinstance(value, float) and not math.isfinite(value):
                    entry[key] = str(value)
    return fields


def check(case: str, result) -> None:
    """Compares the digest of `result` with the stored one of `case`."""
    path = SNAPSHOTS / f"{case}.json"
    assert path.exists(), f"no snapshot for {case}: run `uv run python tools/tests/test_snapshots.py {case}`"
    diffs = differences(_text_infinities(digest(result)), json.loads(path.read_text()))
    assert not diffs, f"{case}: {len(diffs)} field(s) changed\n" + "\n".join(diffs[:30])


def save(case: str, result) -> None:
    path = SNAPSHOTS / f"{case}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    def compact(x):  # floats to 12 significant digits
        if isinstance(x, float):
            return float(f"{x:.12g}") if math.isfinite(x) else str(x)
        if isinstance(x, list):
            return [compact(v) for v in x]
        return {k: compact(v) for k, v in sorted(x.items())} if isinstance(x, dict) else x

    rows = [f"{json.dumps(field)}: {json.dumps(compact(entry), separators=(',', ':'))}"
            for field, entry in sorted(digest(result).items())]  # one field per line
    path.write_text("{\n" + ",\n".join(rows) + "\n}\n")
