"""Request validation shared by every tool: a malformed request raises `ValueError` with the offending field before
any number is computed. The rules are the ones that hold for every captured request (208 bodies) and that the reference
service also rejects (HTTP 400/422): dates, portfolio weights, positive sizes and non-empty ticker lists."""

from __future__ import annotations

import functools
import math
from datetime import date

POSITIVE = ("years", "horizon_years", "simulations", "scenarios", "scenario_count", "rolling_window", "start_val")
NON_EMPTY = ("tickers", "portfolios", "backtests", "forwards")


def _date(value, path: str) -> date | None:
    if value in (None, ""):
        return None  # open-ended window
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{path}: {value!r} is not a date in YYYY-MM-DD format") from None


def _walk(node, path: str, zero_start: bool) -> None:
    if isinstance(node, list):
        for i, item in enumerate(node):
            _walk(item, f"{path}[{i}]", zero_start)
        return
    if not isinstance(node, dict):
        return
    start, end = _date(node.get("start_date"), f"{path}.start_date"), _date(node.get("end_date"), f"{path}.end_date")
    if start and end and start > end:
        raise ValueError(f"{path}.start_date {start} is after {path}.end_date {end}")
    for key, value in node.items():
        here = f"{path}.{key}"
        if key == "allocation" and isinstance(value, dict):
            weights = list(value.values())
            if not weights:
                raise ValueError(f"{here}: the portfolio has no assets")
            if not all(isinstance(w, (int, float)) and math.isfinite(w) for w in weights):
                raise ValueError(f"{here}: weights must be finite numbers")
            if abs(sum(weights) - 100) > 1e-6:
                raise ValueError(f"{here}: weights add up to {sum(weights):g}%, not 100%")
        elif key in ("backtests", "phases") and value == []:
            raise ValueError(f"{here}: at least one is required")
        elif key == "rolling_window" and not isinstance(value, int):
            raise ValueError(f"{here}: {value!r} must be a whole number of months")
        elif key in POSITIVE and isinstance(value, (int, float)) and not isinstance(value, bool):
            if not math.isfinite(value) or value < 0 or (value == 0 and not (zero_start and key == "start_val")):
                raise ValueError(f"{here}: {value!r} must be greater than zero")
        _walk(value, here, zero_start)


def check(body: dict, zero_start: bool = False, required: tuple[str, ...] = ()) -> None:
    """`zero_start`: tools that build the balance from contributions alone accept `start_val` 0.
    `required`: lists this tool cannot run without."""
    for key in NON_EMPTY + required:
        if (key in body or key in required) and not body.get(key):
            raise ValueError(f"$.{key}: at least one is required")
    _walk(body, "$", zero_start)


def checked(run=None, *, zero_start: bool = False, required: tuple[str, ...] = ()):
    """Decorator for a tool's `run(body)`: validates the request first."""
    if run is None:
        return functools.partial(checked, zero_start=zero_start, required=required)

    @functools.wraps(run)
    def wrapper(body: dict, *args, **kwargs):
        check(body, zero_start, required)
        return run(body, *args, **kwargs)
    return wrapper


def reject_unsupported(tool: str, source: dict, defaults: dict) -> None:
    """Options the engine does not implement: any value other than the default raises, so an ignored option never
    turns into a silent number. `None` and empty containers count as "not set"."""
    for key, default in defaults.items():
        value = source.get(key, default)
        if value != default and value not in (None, "", [], {}):
            raise NotImplementedError(f"{tool}: option {key}={value!r} is not supported (only {default!r})")
