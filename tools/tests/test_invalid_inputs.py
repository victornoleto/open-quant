"""Malformed requests: every tool gets the same generic corruptions applied to its smallest stored request, and each
one has to raise a clear `ValueError` (or `NotImplementedError` for an unsupported option), never return a number.
The corruptions that a tool legitimately accepts are listed in `ACCEPTED` with the reason."""

import copy
import importlib

import pytest

import snapshot
from open_quant_tools import store
from open_quant_tools.features import validate

pytestmark = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (docs/data.md)")


def walk(x, f, path=()):
    if isinstance(x, dict):
        for k in list(x):
            f(x, k, path + (k,)); walk(x[k], f, path + (k,))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            walk(v, f, path + (i,))

def mut_dates(body, start, end):
    b = copy.deepcopy(body); hit = [0]
    def f(d, k, p):
        if k == "start_date" and isinstance(d[k], str): d[k] = start; hit[0] += 1
        if k == "end_date" and isinstance(d[k], str): d[k] = end; hit[0] += 1
    walk(b, f); return b if hit[0] else None

def mut_ticker(body):
    b = copy.deepcopy(body); hit = [0]
    def f(d, k, p):
        if hit[0]: return
        v = d[k]
        if k in ("tickers",) and isinstance(v, list) and v and isinstance(v[0], str): v[0] = "ZZZZNOPE"; hit[0] = 1
        elif k == "tickers" and isinstance(v, str): d[k] = "ZZZZNOPE " + v.split(" ", 1)[-1]; hit[0] = 1
        elif k == "allocation" and isinstance(v, dict) and v:
            first = next(iter(v)); d[k] = {("ZZZZNOPE" if t == first else t): w for t, w in v.items()}; hit[0] = 1
        elif k in ("ticker", "underlying_ticker", "base_ticker", "risky_asset", "symbol") and isinstance(v, str) and v: d[k] = "ZZZZNOPE"; hit[0] = 1
    walk(b, f); return b if hit[0] else None

def mut_weights(body, factor):
    b = copy.deepcopy(body); hit = [0]
    def f(d, k, p):
        v = d[k]
        if k == "allocation" and isinstance(v, dict) and v: d[k] = {t: w * factor for t, w in v.items()}; hit[0] += 1
        elif k == "weights" and isinstance(v, list) and v and isinstance(v[0], (int, float)): d[k] = [w * factor for w in v]; hit[0] += 1
        elif k == "percent" and isinstance(v, (int, float)): d[k] = v * factor; hit[0] += 1
    walk(b, f); return b if hit[0] else None

def mut_empty(body):
    b = copy.deepcopy(body); hit = [0]
    def f(d, k, p):
        if hit[0]: return
        v = d[k]
        if k == "tickers" and isinstance(v, (list, str)) and v: d[k] = type(v)(); hit[0] = 1
        elif k == "allocation" and isinstance(v, dict) and v: d[k] = {}; hit[0] = 1
        elif k in ("backtests", "portfolios", "allocations", "signals", "measures", "phases") and isinstance(v, list) and v: d[k] = []; hit[0] = 1
    walk(b, f); return b if hit[0] else None

def mut_number(body, key, value):
    b = copy.deepcopy(body); hit = [0]
    def f(d, k, p):
        if k == key and isinstance(d[k], (int, float)) and not isinstance(d[k], bool): d[k] = value; hit[0] += 1
    walk(b, f); return b if hit[0] else None

MUTS = {
    "no_data_window": lambda b: mut_dates(b, "1800-01-01", "1800-12-31"),
    "reversed_window": lambda b: mut_dates(b, "2015-06-01", "2012-01-01"),
    "one_day_window": lambda b: mut_dates(b, "2015-06-02", "2015-06-02"),
    "bad_date": lambda b: mut_dates(b, "not-a-date", "2015-06-02"),
    "unknown_ticker": mut_ticker,
    "weights_half": lambda b: mut_weights(b, 0.5),
    "weights_negative": lambda b: mut_weights(b, -1),
    "empty_list": mut_empty,
    "start_val_zero": lambda b: mut_number(b, "start_val", 0),
    "start_val_negative": lambda b: mut_number(b, "start_val", -1000),
    "years_zero": lambda b: mut_number(b, "years", 0) or mut_number(b, "horizon_years", 0),
    "simulations_zero": lambda b: mut_number(b, "simulations", 0) or mut_number(b, "scenarios", 0) or mut_number(b, "scenario_count", 0),
    "rolling_window_zero": lambda b: mut_number(b, "rolling_window", 0),
}


# (family, corruption) pairs that are valid requests for that tool.
ACCEPTED: dict[tuple[str, str], str] = {
    ("dynamic_allocation_goal", "unknown_ticker"): "the base ticker is only read in leverage mode; this case chooses tickers",
    ("lifecycle", "start_val_zero"): "the balance may be built from contributions alone",
    ("tactical_dca", "start_val_zero"): "the balance is built from contributions alone",
    ("mc_optimizer", "weights_half"): "candidate weights are exposures: below 100% the rest is cash",
    ("mc_optimizer", "weights_negative"): "candidate weights are exposures: a negative one is a short",
    ("optimizer", "unknown_ticker"): "parametric optimizer: tickers are labels for the assumptions, no price history is read",
    ("research_charts", "empty_list"): "no measures is an empty table of observations",
    ("research_charts", "one_day_window"): "the window only selects observation dates; measures look back from each one",
    ("tactical_what_if", "one_day_window"): "the projection starts from the last session: a single-session base is enough",
}


def _smallest() -> dict[str, str]:
    """Tool -> its case with the smallest result (by snapshot size)."""
    out: dict[str, tuple[int, str]] = {}
    for case in snapshot.cases():
        tool = case.split("/")[0]
        size = (snapshot.SNAPSHOTS / f"{case}.json").stat().st_size
        out[tool] = min(out.get(tool, (1 << 62, "")), (size, case))
    return {tool: case for tool, (_, case) in sorted(out.items())}


def _module(tool: str):
    try:
        return importlib.import_module(f"open_quant_tools.features.{tool}")
    except ModuleNotFoundError:
        return None  # a folder that names a function of another module


def _cases():
    for tool, case in _smallest().items():
        module, body = _module(tool), snapshot.request(case)
        if module is None:
            continue
        for name, mutate in MUTS.items():
            bad = mutate(body)
            if bad is not None:
                yield pytest.param(module, bad, (tool, name), id=f"{tool}-{name}")


@pytest.mark.parametrize("module,body,key", _cases())
def test_malformed_request_raises_a_clear_error(module, body, key):
    if key in ACCEPTED:
        module.run(body)
        return
    with pytest.raises((ValueError, NotImplementedError)) as error:
        module.run(body)
    assert str(error.value).strip()


def test_validation_rules():
    ok = {"start_date": "2010-01-04", "end_date": "", "backtests": [{"allocation": {"A": 60, "B": 40}}], "start_val": 1}
    validate.check(ok)
    for patch, message in [({"start_date": "04/01/2010"}, "YYYY-MM-DD"), ({"start_date": 20100104}, "YYYY-MM-DD"),
                           ({"end_date": "2009-12-31"}, "is after"), ({"backtests": []}, "at least one"),
                           ({"backtests": [{"allocation": {}}]}, "no assets"),
                           ({"backtests": [{"allocation": {"A": "60", "B": 40}}]}, "finite numbers"),
                           ({"backtests": [{"allocation": {"A": float("nan")}}]}, "finite numbers"),
                           ({"backtests": [{"allocation": {"A": 60, "B": 30}}]}, "add up to 90%"),
                           ({"start_val": 0}, "greater than zero"), ({"years": float("inf")}, "greater than zero"),
                           ({"base_params": {"backtests": []}}, "at least one"),
                           ({"time_schedule": {"phases": []}}, "at least one"), ({"rolling_window": 12.5}, "whole number"), ({"tickers": ""}, "at least one")]:
        with pytest.raises(ValueError, match=message):
            validate.check({**ok, **patch})
    validate.check({**ok, "start_val": 0}, zero_start=True)
    validate.check({**ok, "simulations": True})  # a flag that shares a name with a size is not a size
    with pytest.raises(ValueError, match=r"\$\.phases: at least one"):
        validate.check(ok, required=("phases",))


def test_windows_with_too_little_history_raise():
    from open_quant_tools.features import dual_signal, factor_regression, mc_optimizer, pca, tactical, total_real_returns

    two_sessions = {"start_date": "2015-06-02", "end_date": "2015-06-03"}
    for module, name in ((pca, "pca/sims3"), (factor_regression, "factor_regression/spy_ff3")):
        with pytest.raises(ValueError, match="common history"):
            module.run({**_smallest_body(module), **two_sessions})
    with pytest.raises(ValueError, match="common history"):  # Saturday to Monday: one session inside the window
        total_real_returns.run({**_smallest_body(total_real_returns), "start_date": "2015-06-06", "end_date": "2015-06-08"})
    with pytest.raises(ValueError, match="no data in the window"):
        dual_signal.run({**_smallest_body(dual_signal), "start_date": "1800-01-01", "end_date": "1800-12-31"})
    optimizer_body = _smallest_body(mc_optimizer)
    with pytest.raises(ValueError, match="no assumptions"):
        mc_optimizer.run({**optimizer_body, "tickers": optimizer_body["tickers"] + ["ZZZZ"]})
    from open_quant_tools.features import backtest

    simulated = _smallest_body(backtest)
    price_only = {**simulated["backtests"][0], "allocation": {"SPYSIM": 100}, "invest_dividends": False}
    with pytest.raises(ValueError, match="price-only series"):
        backtest.run({**simulated, "backtests": [price_only]})
    strategy = snapshot.request("tactical/sma_no_tolerance")
    renamed = [{**a, "signals": ["missing signal"] * len(a["signals"])} for a in strategy["allocations"]]
    with pytest.raises(ValueError, match="does not define"):
        tactical.run({**strategy, "allocations": renamed})


def _smallest_body(module) -> dict:
    return snapshot.request(_smallest()[module.__name__.rsplit(".", 1)[1]])
