"""Tactical Allocation: switches between fixed allocations according to market signals.

Rules:
- each signal compares two daily indicators (`indicator_1 <comparison> indicator_2`); derived signals
  compare an expression (`left op right`) with a threshold;
- on each session the first allocation whose signals (with NOT and AND/OR, left to right) are true
  holds; an allocation without signals is always true (fallback);
- trades at the close: the signal of day t sets the portfolio that earns from t to t+1;
- `trading_cost` (%): without `include_turnover_taxes` it is charged only on a switch (turnover 1); with it, on the
  turnover Σ|Δweight|/2 of every trade (switch and daily rebalance); the last session has no decision;
- each fixed allocation rebalances daily to its weights; ranked ones (`tactical_ranked`) have weights that change
  over time (`Wd`: n × allocations × tickers) and `mode: OPTIMIZE` (`tactical_optimize`) swaps in optimal weights;
- withdrawals (`sw/pw/swr/pwr_stats_*`, `withdrawal_start_rates`, `withdrawal_surface`) are the backtester's, with
  the LOOP projection when `withdrawal_surface_include`;
- indicators: Price, SMA, EMA, RSI, Drawdown, T10Y, VIX, VIX3M, Threshold, Value. EMA (`{"type": "EMA", "ticker",
  "lookback"}`: span n, seeded on the first close, NaN until n closes exist, `oq_tools.signals.trend.ema`) is an
  open-quant extension: the reference site's tactical tool has no EMA;
- the rest of the response (stats, charts, tables) is the backtester over the fixed allocations and the strategy,
  without the benchmark in the lists;
- `signal_charts` and `attribution`: see the functions below.

Realistic execution (opt-in; without it the vectorized path above runs untouched, with parity to the reference site):
- `execution: "next_open"` trades the decision of the close of t at the open of t+1; `min_change` (p.p.) trades only
  when some weight of the decided target moves more than that from the last target traded, so the portfolio drifts in
  between (without it, every session rebalances to the target); `tax_rate` (%) is the annual capital-gains tax on the
  realized result (`tax_carry_loss` carries a loss forward); `trading_cost` (%) is then charged on every order.
  `execution: "close"` is the default and, alone, changes nothing. Any of these (or `min_change`/`tax_rate`) hands the
  daily target to `core.sim` (shares, average cost, tax paid on the first session of the next year) and the strategy
  curve becomes its net equity; the response adds `taxes`, `liquidation_value`, `cagr_liquidated` and
  `trade_days_per_year` (as in `symphony`). `simulate(body)` is the same simulation, always through the simulator;
  `simulate(body, fx=..., commission=..., whole_shares=...)` forwards them to `core.sim.simulate` (`dividends` needs raw
  prices, which the tactical does not use).
- D+1 at the close is not an execution mode: put `delay: 1` on the indicators of the signals.
- Left out: ranked allocations and `mode: OPTIMIZE` in this mode, and the other consumers of `path` (grid search,
  what-if, turnover report), which raise when given these options; `include_turnover_taxes` (the simulator charges every
  order); request keys for the BRL tax, per-order commission and whole shares (only `simulate` takes them). `attribution` puts execution, cost and tax in its
  adjustment row.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core.market import load_indicator
from oq_tools.core import backtest as bt, sim
from oq_tools.signals import trend
from oq_tools.tactical import symphony, tactical_optimize, tactical_ranked as rk, turnover_tax
from oq_tools.core.validate import reject_unsupported
from oq_tools.tactical.signal import OPS, rsi
from oq_tools.core.tickers import series as ticker_series, treasury_yields
from oq_tools.core.validate import checked

STRATEGY = "__tactical__"
# Price scale of the signal charts: Price/SMA of a simulated ticker is shown as the price of the real ETF (the
# total return rescaled to end at the raw close of the anchor day). Anchor = (date, raw close).
# Limit: fixed anchors (an ETF outside the table gets no scale). Upgrade: store the raw close in the market
# database.
PRICE_ANCHORS = {"SPY": ("2026-11-27", 728.32)}
PERCENT_KINDS = ("T10Y", "VIX", "VIX3M")
COMPARE = {">": np.greater, "<": np.less, ">=": np.greater_equal, "<=": np.less_equal}


def _extend(v: pd.Series, ext: dict | None, key: str, macro: bool) -> pd.Series:
    """What-if: cuts the series at the base day and appends the future points (ETF return % → cumulative total
    return; macro → level). `ext = {"base": Timestamp, "returns": {real ETF: Series}, "levels": {macro: Series}}`."""
    if ext is None:
        return v
    v = v.loc[:ext["base"]]
    if macro:
        fut = ext["levels"][key]
    else:
        fut = v.iloc[-1] * (1 + ext["returns"][_real(key)] / 100).cumprod()
    return pd.concat([v, fut.astype(float)])


def indicator(c: dict, ext: dict | None = None) -> pd.Series | float:
    kind = c["type"]
    if kind in ("Threshold", "Value"):
        return float(c["value"])
    if kind in ("VIX", "VIX3M"):
        out = _extend(load_indicator(kind), ext, kind, True)
    elif kind == "T10Y":  # 10-year yield (% a year); the same series the Signal tool returns
        out = _extend(load_indicator("T10Y"), ext, kind, True)
    else:
        v = _extend(ticker_series(c["ticker"]), ext, c["ticker"], False)
        if kind == "Price":
            out = v
        elif kind == "Drawdown":  # % drop (positive) from the peak of the ticker's whole history
            out = (1 - v / v.cummax()) * 100
        elif kind == "SMA":
            out = v.rolling(int(c["lookback"])).mean()
        elif kind == "EMA":  # open-quant extension: the reference site's tactical tool has no EMA
            out = trend.ema(v, int(c["lookback"]))
        elif kind == "RSI":
            out = rsi(v, int(c["lookback"]))
        else:
            raise NotImplementedError(f"tactical indicator not supported yet: {kind}")
    if c.get("delay"):
        out = out.shift(int(c["delay"]))
    return out


def _states(left, right, comparison: str, tol: float | None, index: pd.DatetimeIndex) -> np.ndarray:
    lv = left.reindex(index).to_numpy() if isinstance(left, pd.Series) else np.full(len(index), left)
    rv = right.reindex(index).to_numpy() if isinstance(right, pd.Series) else np.full(len(index), right)
    out = COMPARE[comparison](lv, rv).astype(float)
    out[np.isnan(lv) | np.isnan(rv)] = np.nan
    if not tol:
        return out
    # Hysteresis: turns on only by crossing the ±tol% band around the right side, off only by leaving it the other way.
    hi, lo = rv * (1 + tol / 100), rv * (1 - tol / 100)
    on = COMPARE[comparison](lv, hi if comparison.startswith(">") else lo)
    off = ~COMPARE[comparison](lv, lo if comparison.startswith(">") else hi)
    state = np.nan
    for i in range(len(out)):
        if np.isnan(out[i]):
            continue
        if np.isnan(state):
            state = out[i]  # first day: plain comparison
        elif on[i]:
            state = 1.0
        elif off[i]:
            state = 0.0
        out[i] = state
    return out


SIGNAL_DEFAULTS = {"use_total_return": True, "tolerance_mode": "SYMMETRIC", "tolerance_below": None,
                   "tolerance_above": None, "tolerance_basis": "PERCENT", "confirmation_days_true": 1,
                   "confirmation_days_false": 1}
BODY_DEFAULTS = {"trading_freq": "Daily", "trading_offset": 0, "combined_signals": [], "aggregate_derived_signals": [],
                 "target_currency": "USD"}


def signals(body: dict, index: pd.DatetimeIndex, ext: dict | None = None) -> dict[str, np.ndarray]:
    reject_unsupported("tactical", body, BODY_DEFAULTS)
    for s in body.get("signals", []) + body.get("derived_signals", []):
        reject_unsupported(f"tactical signal {s['name']!r}", s, SIGNAL_DEFAULTS)
    out = {}
    for s in body.get("signals", []):
        out[s["name"]] = _states(indicator(s["indicator_1"], ext=ext), indicator(s["indicator_2"], ext=ext),
                                 s["comparison"], s.get("tolerance"), index)
    for s in body.get("derived_signals", []):
        e = s["expr"]
        left = indicator(e["left"], ext=ext)
        val = OPS[e["op"]](left, indicator(e["right"], ext=ext)) if e.get("op") else left
        out[s["name"]] = _states(val, float(s["threshold"]), s["comparison"], s.get("tolerance"), index)
    return out


def price_scale(ticker: str, end: pd.Timestamp) -> float:
    """K such that shown price = X(d) × K, with K = REAL(end)/X(end) × CLOSE/REAL(anchor); 1.0 without an anchor."""
    real = ticker[:-3] if ticker.endswith("SIM") else ticker
    if "?" in ticker or real not in PRICE_ANCHORS:
        return 1.0
    day, close = PRICE_ANCHORS[real]
    r, x = ticker_series(real), ticker_series(ticker)
    return float(r.asof(end) / x.asof(end) * close / r.asof(pd.Timestamp(day)))


def _label(c: dict) -> str:
    kind, delay = c["type"], c.get("delay")
    base = {"Price": lambda: f"{c['ticker']} Price", "SMA": lambda: f"{c['ticker']} {c['lookback']}D SMA",
            "EMA": lambda: f"{c['ticker']} {c['lookback']}D EMA",
            "RSI": lambda: f"{c['ticker']} RSI({c['lookback']})", "T10Y": lambda: "10Y Treasury Yield",
            "Drawdown": lambda: f"{c['ticker']} Drawdown", "VIX": lambda: "VIX", "VIX3M": lambda: "VIX 3M", "Threshold": lambda: "Threshold",
            "Value": lambda: "Value"}[kind]()
    return f"{base} (lag {delay}D)" if delay else base


def _series(c: dict, index: pd.DatetimeIndex, ext: dict | None = None) -> np.ndarray:
    v = indicator(c, ext=ext)
    if isinstance(v, float):
        return np.full(len(index), v)
    out = v.reindex(index).to_numpy()
    if c["type"] in ("Price", "SMA", "EMA"):  # in a what-if the scale is the base day's (the future series stays on it)
        out = out * price_scale(c["ticker"], ext["base"] if ext else index[-1])
    return out


def _format(*cs: dict) -> str:
    return "percent" if any(c["type"] in PERCENT_KINDS for c in cs) else "number"


def _clean(a: np.ndarray) -> list:
    return [None if v != v else v for v in a.astype(float).tolist()]


def signal_charts(body: dict, index: pd.DatetimeIndex, ext: dict | None = None) -> list[dict]:
    """One chart per signal and then per derived signal: (date, left side, right side) on every session of the
    strategy. A Threshold/Value side inherits the format of the left one."""
    ts, out = bt._ts(index), []
    for s in body.get("signals", []):
        a, b = s["indicator_1"], s["indicator_2"]
        fmt = _format(a)
        out.append({"name": s["name"], "left_label": _label(a), "left_format": fmt, "right_label": _label(b),
                    "right_format": _format(b) if b["type"] not in ("Threshold", "Value") else fmt,
                    "chart": [ts, _clean(_series(a, index, ext)), _clean(_series(b, index, ext))]})
    for s in body.get("derived_signals", []):
        e = s["expr"]
        left = _series(e["left"], index, ext)
        val = OPS[e["op"]](left, _series(e["right"], index, ext)) if e.get("op") else left
        fmt = _format(e["left"], *([e["right"]] if e.get("op") else []))
        out.append({"name": s["name"], "left_label": e["name"], "left_format": fmt, "right_label": "Threshold",
                    "right_format": fmt, "chart": [ts, _clean(val), _clean(np.full(len(index), float(s["threshold"])))]})
    order = body.get("signal_display_order") or []
    if order and all(isinstance(o, str) for o in order):  # assumed form (names)
        out.sort(key=lambda c: order.index(c["name"]) if c["name"] in order else len(order))
    return out


def attribution(p: dict, cagr: float, cost: float, realistic: bool = False) -> dict:
    """Return and risk attribution (days t ≥ 1, weights that earn on the day × return). Columns = (allocation,
    ticker), zero outside the days the allocation earns, plus the trading cost (strat − Σ contributions). Ticker and
    allocation are sums of those columns; Carino and risk use the total of all columns."""
    held, tickers, allocs, strat = p["held"][1:], p["tickers"], p["allocs"], p["strat"]
    r, n = np.nan_to_num(p["rets"][1:]), len(held)
    K, M = len(allocs), len(tickers)
    w = p["w_used"][1:]  # weight of each ticker on the day: fixed at yesterday's close (target, if entered today)
    on = held[:, None] == np.arange(K)[None, :]  # day × allocation
    col = (w * r)[:, None, :] * on[:, :, None]  # day × allocation × ticker
    rp = strat[1:]
    cols = col.reshape(n, K * M)
    if cost:
        cols = np.c_[cols, rp - col.sum((1, 2))]
    twr = np.cumprod(1 + strat)[:-1]
    cum, carino, vol = bt.contributions(cols, rp, twr)
    sd, vsum = rp.std(), vol.sum()

    def contrib(idx) -> dict:
        return {"cumulative_return_contribution_pct": float(cum[idx].sum()),
                "cagr_contribution_pct": float(carino[idx].sum() / carino.sum() * cagr),
                "annualized_volatility_contribution_pct": float(vol[idx].sum()),
                "relative_risk_contribution_pct": float(vol[idx].sum() / vsum * 100)}

    def row(key, label, kind, holding, k, name, **kw) -> dict:
        f = {f: None for f in ("active_days", "active_time_pct", "days_held", "percent_held",
                               "average_strategy_allocation_pct", "average_weight_while_active_pct")}
        return {"key": key, "label": label, "row_type": kind, "holding": holding, "allocation_index": k,
                "allocation_name": name, **{**f, **kw}}

    def pairs(i):
        return [k * M + i for k in range(K)]

    symbol_rows = []
    for i, t in enumerate(tickers):
        d = int((w[:, i] > 0).sum())
        if not d:  # a ticker that never earned is left out
            continue
        symbol_rows.append({**row(f"symbol:{t}", t, "SYMBOL", t, None, "", days_held=d, percent_held=d / n * 100,
                                  average_strategy_allocation_pct=float(w[:, i].mean() * 100)),
                            **contrib(pairs(i))})
    allocation_rows = []
    for k, a in enumerate(allocs):
        days = int(on[:, k].sum())
        if not days:  # an allocation that never earned is left out
            continue
        idx = [k * M + i for i in range(M)]
        syms = []
        for t in (rk.holding_tickers(a) if rk.is_ranked(a) else dict.fromkeys(x["ticker"] for x in a["tickers"])):
            i = tickers.index(t)
            d = int((on[:, k] & (w[:, i] > 0)).sum())
            if not d:  # fallback or ranked asset the allocation never held
                continue
            syms.append({**row(f"allocation:{k}:symbol:{t}", t, "SYMBOL", t, k, a["name"], days_held=d,
                               percent_held=d / days * 100 if days else None,
                               average_strategy_allocation_pct=float(w[on[:, k], i].sum() / n * 100),
                               average_weight_while_active_pct=float(w[on[:, k], i].mean() * 100) if days else None),
                         **contrib([k * M + i])})
        allocation_rows.append({**row(f"allocation:{k}", a["name"], "ALLOCATION", "", k, a["name"], active_days=days,
                                      active_time_pct=days / n * 100), **contrib(idx), "symbols": syms})
    key, label = ("adjustment:execution", "Execution, Costs and Taxes") if realistic else ("adjustment:trading-costs", "Trading Costs")
    adjustment_rows = [{**row(key, label, "ADJUSTMENT", "", None, ""), **contrib([K * M])}] if cost else []
    return {"available": True, "unavailable_reason": "", "cagr_available": True, "cagr_unavailable_reason": "",
            "risk_available": True, "risk_unavailable_reason": "", "symbol_rows": symbol_rows,
            "allocation_rows": allocation_rows, "adjustment_rows": adjustment_rows,
            "total_cumulative_return_pct": float(cum.sum()), "total_cagr_pct": cagr,
            "total_annualized_volatility_pct": float(sd * np.sqrt(bt.TRADING_DAYS) * 100),
            "total_relative_risk_contribution_pct": float(vol.sum() / vsum * 100), "return_basis": "CASHFLOW_FREE",
            "risk_frequency": "DAILY"}


def _nyse_calendar():
    """NYSE holidays (New Year, MLK, Presidents, Good Friday, Memorial, Juneteenth since 2022, July 4th, Labor,
    Thanksgiving, Christmas) as observed by the exchange: Saturday → Friday, Sunday → Monday; New Year on a Saturday
    is not observed on Friday. Limit: extraordinary closures (national mourning, 9/11) are left out; upgrade = the
    exchange calendar."""
    from pandas.tseries.holiday import (AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay, USMartinLutherKingJr,
                                        USMemorialDay, USPresidentsDay, USThanksgivingDay, nearest_workday)

    def new_year(d):  # Saturday is not observed
        return d + pd.Timedelta(days=1) if d.weekday() == 6 else d

    class NYSE(AbstractHolidayCalendar):
        rules = [Holiday("New Year", month=1, day=1, observance=new_year), USMartinLutherKingJr, USPresidentsDay,
                 GoodFriday, USMemorialDay,
                 Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
                 Holiday("July 4", month=7, day=4, observance=nearest_workday), USLaborDay, USThanksgivingDay,
                 Holiday("Christmas", month=12, day=25, observance=nearest_workday)]
    return NYSE()


def nyse_sessions_after(day: pd.Timestamp, n: int) -> list[str]:
    """The n NYSE sessions after `day`."""
    end = day + pd.Timedelta(days=n * 2 + 20)
    off = pd.offsets.CustomBusinessDay(holidays=_nyse_holidays(day, end))
    return [d.strftime("%Y-%m-%d") for d in pd.date_range(day + off, periods=n, freq=off)]


def _nyse_holidays(start: pd.Timestamp, end: pd.Timestamp) -> pd.DatetimeIndex:
    return _nyse_calendar().holidays(start - pd.Timedelta(days=7), end)


def _real(ticker: str) -> str:
    """Name of the real ETF: without the SIM suffix or modifiers (?L=…)."""
    t = ticker.split("?")[0]
    return t[:-3] if t.endswith("SIM") else t


def what_if_seed(body: dict, idx: pd.DatetimeIndex, snapshot_tickers: bool = False) -> dict:
    """What-if inputs: tickers (real ETFs) and macros used in the signals' indicators, base day = last session of the
    strategy, base-day return (of the simulated series, labelled by the real ETF), macro levels and the next 20
    sessions. Tickers that appear only in allocations are left out."""
    inds = [c for s in body.get("signals", []) for c in (s["indicator_1"], s["indicator_2"])]
    inds += [c for s in body.get("derived_signals", []) for c in (s["expr"]["left"], s["expr"].get("right")) if c]
    for a in body["allocations"]:  # ranked allocation: ranking, investment and fallback tickers are included
        if rk.is_ranked(a):
            inds += [{"type": "Price", "ticker": t} for ps in rk.pairs(a) for t in ps]
            inds += [{"type": "Price", "ticker": a["rank_fallback_ticker"]}] if a.get("rank_fallback_ticker") else []
    if snapshot_tickers:  # 1-day what-if with model_snapshots: the allocations' assets are included
        inds += [{"type": "Price", "ticker": t["ticker"]} for a in body["allocations"] for t in a["tickers"]]
    sims = {c["ticker"].split("?")[0]: _real(c["ticker"]) for c in inds if c.get("ticker")}
    reals = sorted(set(sims.values()))
    macros = sorted({c["type"] for c in inds if c["type"] in PERCENT_KINDS})
    base = idx[-1]
    rets = {}
    for r in reals:
        sim = next(k for k, v in sims.items() if v == r)
        v = ticker_series(sim if sim.endswith("SIM") else r)
        rets[r] = float(v.pct_change().asof(base) * 100)
    return {"tickers": reals, "macros": macros, "baseline_date": base.strftime("%Y-%m-%d"),
            "projection_dates": nyse_sessions_after(base, 20), "baseline_ticker_returns": rets,
            "baseline_macro_levels": {m: float(load_indicator(m).asof(base)) for m in macros}}


def choose(body: dict, sig: dict[str, np.ndarray], n: int) -> np.ndarray:
    """Index of the allocation chosen on each session (−1 while some signal does not exist yet)."""
    allocs = body["allocations"]
    ready = np.ones(n, bool)
    for v in sig.values():
        ready &= ~np.isnan(v)
    pick = np.full(n, -1)
    for k in range(len(allocs) - 1, -1, -1):  # backwards: the first true one overwrites
        a = allocs[k]
        cond = np.ones(n, bool)
        for j, name in enumerate(a["signals"]):
            if name not in sig:
                raise ValueError(f"allocation {a.get('name')!r} uses the signal {name!r}, which the request does not define")
            v = np.nan_to_num(sig[name]).astype(bool) ^ bool(a["nots"][j])
            cond = v if j == 0 else (cond & v if a["ops"][j - 1] == "AND" else cond | v)
        pick[cond & ready] = k
    return pick


def ranked_name(k: int) -> str:
    return f"__ranked{k}__"


NO_REALISTIC = {"execution": "close", "min_change": None, "tax_rate": 0, "tax_carry_loss": False}


def path(body: dict, load_extra: tuple[str, ...] = (), realistic: bool = False) -> dict:
    """Path of the strategy: allocation chosen at the close (pick), the one that earns on the day (held), weights of
    each allocation at each day's close (Wd: n × K × M; constant for fixed ones), returns and value (net of cost).
    The realistic execution options only go through `run` and `simulate` (`realistic=True`); everyone else raises."""
    if not realistic:
        reject_unsupported("tactical path (grid search, what-if, turnover, OPTIMIZE)", body, NO_REALISTIC)
    if body.get("mode", "BACKTEST") != "BACKTEST":
        raise NotImplementedError("tactical: OPTIMIZE mode goes through tactical_optimize.resolve")
    allocs = body["allocations"]
    for a in allocs:
        held = [t["percent"] for t in a.get("tickers") or []]
        if held and not rk.is_ranked(a) and a.get("kind", "FIXED") == "FIXED" and (min(held) < 0 or abs(sum(held) - 100) > 1e-6):
            raise ValueError(f"allocation {a.get('name')!r}: weights must be positive and add up to 100% (got {sum(held):g}%)")
    ranked = [k for k, a in enumerate(allocs) if rk.is_ranked(a)]
    held_tickers = [[t["ticker"] for t in a["tickers"]] if not rk.is_ranked(a) else rk.holding_tickers(a) for a in allocs]
    tickers = list(dict.fromkeys(t for ts in held_tickers for t in ts))  # order of appearance
    window = (body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01")
    loaded = list(dict.fromkeys(tickers + list(load_extra)))  # extras only shape calendar and returns (OPTIMIZE)
    px_all = bt.align({"start_date": window[0], "end_date": window[1]}, bt.load_prices(loaded, window), minimum=1)
    px = px_all[tickers]
    full_index = px.index
    sig = signals(body, px.index)
    pick = choose(body, sig, len(px))
    first = int(np.argmax(pick >= 0))  # the strategy starts on the first day with every signal
    if first:  # a signal born inside the window: the strategy starts one session later
        first += 1
    px, px_all, pick = px.iloc[first:], px_all.iloc[first:], pick[first:]
    if len(pick) > 1:  # the last session has no decision: the previous day's allocation is kept
        pick = pick.copy()
        pick[-1] = pick[-2]
    rets = px.pct_change().to_numpy()
    n = len(px)
    W0 = np.array([[sum(t["percent"] for t in a["tickers"] if t["ticker"] == tk) / 100 if not rk.is_ranked(a) else 0.0
                    for tk in tickers] for a in allocs])
    Wd = np.broadcast_to(W0, (n, *W0.shape)).copy()  # actual weights at the close (they drift in ranked ones)
    Wt = Wd.copy()  # target weights at the close
    held = np.r_[pick[0], pick[:-1]]  # portfolio that earns today = the one chosen at yesterday's close
    ranked_out = {}
    if ranked:
        cal = bt.align({"start_date": window[0], "end_date": "2100-01-01"}, bt.load_prices(tickers, ("1800-01-01", "2100-01-01"))).index
        for k in ranked:
            r = rk.run_allocation(allocs[k], px.index, cal, held == k, tickers, rets)
            Wd[:, k, :], Wt[:, k, :] = r["W"], r["T"]
            ranked_out[k] = r
    # daily return of each allocation, rebalanced every day: weights at yesterday's close × today's return
    r0 = np.nan_to_num(rets)
    alloc_rets = np.zeros((n, len(allocs)))
    alloc_rets[1:] = np.einsum("dkm,dm->dk", Wd[:-1], r0[1:])
    day = np.arange(n)
    strat = alloc_rets[day, held]
    entry = np.nonzero(held[1:] != held[:-1])[0] + 1  # on entering an allocation the trade goes to the target
    w_used = np.zeros((n, len(tickers)))  # weights that earned on each day
    w_used[1:] = Wd[:-1][day[:-1], held[1:]]
    w_used[entry] = Wt[entry - 1, held[entry]]
    strat[entry] = (w_used[entry] * r0[entry]).sum(axis=1)
    strat[0] = 0
    gross = strat.copy()
    cost = body.get("trading_cost", 0) / 100
    if cost:  # cost on the turnover of each trade at the close
        if body.get("include_turnover_taxes"):  # switch and daily rebalance: Σ|Δweight|/2 against the drifted weight
            prev = np.r_[Wd[:1, :, :], Wd[:-1]][day, held]  # weights of today's portfolio at yesterday's close
            drift = prev * (1 + r0) / (1 + strat)[:, None]
            turnover = np.abs(Wd[day, pick] - drift).sum(axis=1) / 2
        else:  # only the switch, which sells the whole old one and buys the whole new one (no netting of shared assets)
            turnover = (pick != held).astype(float)
        turnover[0] = 0
        strat = (1 + strat) * (1 - cost * turnover) - 1
    value = pd.Series(10_000 * np.cumprod(1 + strat), index=px.index)
    synthetic = {STRATEGY: value, **{ranked_name(k): pd.Series(10_000 * np.cumprod(1 + alloc_rets[:, k]), index=px.index)
                                     for k in ranked}}  # ranked allocation = its own series (weights change over time)
    return {"px": px, "pick": pick, "held": held, "Wd": Wd, "w_used": w_used, "synthetic": synthetic, "rets": rets, "alloc_rets": alloc_rets, "strat": strat,
            "gross": gross, "value": value, "allocs": allocs, "tickers": tickers, "window": window, "data_start": full_index[0], "sig": sig,
            "full_index": full_index, "ranked": ranked_out, "px_all": px_all}


@checked
def run(body: dict) -> dict:
    optimized = []
    if body.get("mode", "BACKTEST") == "OPTIMIZE":
        body, optimized = tactical_optimize.resolve(body)
    p = path(body, tactical_optimize.candidates(body) if optimized else (), realistic=True)
    opts = _realistic(body)
    if opts:
        _simulated(body, p, opts)
    px, pick, held, Wd, alloc_rets, strat, gross, value, allocs, tickers, window = (
        p[k] for k in ("px", "pick", "held", "Wd", "alloc_rets", "strat", "gross", "value", "allocs", "tickers",
                       "window"))

    bt_body = backtest_body(body, p)
    names = [a["name"] for a in allocs] + [body.get("name", "")]
    n = len(names)
    res = _backtest(bt_body, p["synthetic"])
    cash = _cashflow_blocks(body, bt_body, p["synthetic"], res, names)
    for st in res["stats"]:
        for k in ("total_contributions", "nom_end_val", "mwrr"):
            st.pop(k, None)
    per = periods(px.index, held, alloc_rets, allocs, strat, gross)
    out = _trim(res, n)
    # start_date is the base day of the assets' window, before the signals delay the strategy
    out["start_date"] = p["data_start"].strftime("%Y-%m-%d")
    idx = px.index
    switch_pos = np.nonzero(held[2:] != held[1:-1])[0] + 1  # last day in the previous allocation
    out["charts"]["switches"] = [bt._ts(idx[switch_pos]) + bt._ts(idx[-1:]),
                                 held[switch_pos + 1].tolist()[:0] + [int(held[p]) for p in switch_pos] + [int(held[-1])]]
    # allocation chart: the decision at each day's close (not the portfolio that earned on it)
    shown = held if p["ranked"] else pick  # with a ranked allocation the chart shows the portfolio in force that day
    out["ticker_allocations"] = [bt._ts(idx)] + [(Wd[np.arange(len(pick)), shown, j] * 100).tolist() for j in range(len(tickers))]
    out["ticker_allocation_labels"] = tickers
    stats_ = allocation_stats(per, held, alloc_rets, strat, allocs, idx)
    ranked = {"ranked_holdings": [row for k, r in p["ranked"].items()
                                  for row in rk.holdings_rows(allocs[k], idx, tickers, r, held == k)],
              "ranked_score_charts": [rk.score_chart(allocs[k], idx, r) for k, r in p["ranked"].items()]}
    extra = {}
    if opts:
        liq, years = float(p["sim"].net.liquidation_after_tax), (idx[-1] - idx[0]).days / bt.DAYS_PER_YEAR
        start_val = body.get("start_val", 10_000)
        extra = {"taxes": [{"year": int(r.year), "realized": float(r.realized), "tax": float(r.tax),
                            "pending": bool(r.pending)} for r in p["sim"].net.taxes.itertuples()],
                 "liquidation_value": liq, "cagr_liquidated": ((liq / start_val) ** (1 / years) - 1) * 100,
                 "trade_days_per_year": p["sim"].net.trade_days / years}
    return {**out, **ranked, **extra, "optimized_allocations": optimized, "strategy_start_date": idx[0].strftime("%Y-%m-%d"), **per, "allocation_stats": stats_,
            "signal_charts": signal_charts(body, idx), "what_if_seed": what_if_seed(body, idx), **cash,
            **_turnover_placeholders(body),
            "attribution": attribution(p, out["stats"][-1]["cagr"], bool(opts) or body.get("trading_cost", 0), bool(opts))}


def _realistic(body: dict, always: bool = False) -> dict | None:
    """Options of the simulated execution (`exec`, `min_change`, `cost`, `tax_rate` as fractions, `carry_loss`), or
    None when the request asks for none of them (the vectorized path runs). `always` returns them regardless."""
    execution = body.get("execution", "close")
    if execution not in sim.EXECUTIONS:
        raise ValueError(f"$.execution must be one of {sim.EXECUTIONS}: got {execution!r}")
    min_change, tax = symphony._fraction(body, "min_change"), symphony._fraction(body, "tax_rate", 0)
    if not (always or execution != "close" or min_change is not None or tax):
        return None
    if body.get("include_turnover_taxes"):
        raise ValueError("$.include_turnover_taxes does not combine with the simulated execution, which charges "
                         "trading_cost on every order: remove the key")
    return {"exec": execution, "min_change": min_change, "cost": symphony._fraction(body, "trading_cost", 0),
            "tax_rate": tax, "carry_loss": bool(body.get("tax_carry_loss"))}


def _sim(body: dict, p: dict, opts: dict, **sim_options) -> sim.SimResult:
    """The daily target of `path` (the allocation decided at each close) traded by `core.sim`."""
    if p["ranked"]:
        raise NotImplementedError("tactical: ranked allocations are not supported with the simulated execution "
                                  "(execution, min_change, tax_rate): their weights drift by design")
    idx, closes = p["px"].index, p["px"]
    W = pd.DataFrame(p["Wd"][np.arange(len(idx)), p["pick"]], index=idx, columns=p["tickers"])
    # without `min_change` every session rebalances to the target, as the vectorized path does
    kw = {"min_change": 0.0, "schedule": idx} if opts["min_change"] is None else {"min_change": opts["min_change"]}
    return sim.simulate(W, symphony.opens(closes), closes, exec=opts["exec"], cost=opts["cost"],
                        tax_rate=opts["tax_rate"], carry_loss=opts["carry_loss"], initial=body.get("start_val", 10_000), **kw, **sim_options)


def simulate(body: dict, **sim_options) -> sim.SimResult:
    """The strategy of `body` through `core.sim`, whatever options it carries (`close` with no cost and no tax equals
    the vectorized path). `sim_options` (`fx`, `commission`, `whole_shares`) go to `core.sim.simulate` as they are;
    `dividends` needs raw prices, which the tactical does not use."""
    opts = _realistic(body, always=True)
    return _sim(body, path(body, realistic=True), opts, **sim_options)


def _returns(equity: pd.Series) -> np.ndarray:
    return equity.pct_change().fillna(0).to_numpy()


def _simulated(body: dict, p: dict, opts: dict) -> None:
    """Replaces the strategy curve of `p` by the simulator's net equity (`gross`: the same run without cost or tax)."""
    res = p["sim"] = _sim(body, p, opts)
    eq = res.net.equity
    p["strat"], p["gross"] = _returns(eq), _returns(_sim(body, p, {**opts, "cost": 0.0, "tax_rate": 0.0}).net.equity)
    p["value"] = p["synthetic"][STRATEGY] = 10_000 * eq / eq.iloc[0]


WITHDRAWAL_KEYS = ("withdrawal_surface_include", "withdrawal_surface_projection", "withdrawal_surface_projection_min_years",
                   "withdrawal_surface_start_years", "withdrawal_surface_end_years", "withdrawal_surface_step_years")


def backtest_body(body: dict, p: dict) -> dict:
    """Backtester request over the allocations (Daily) and the synthetic strategy, without cashflows."""
    px, allocs, window = p["px"], p["allocs"], p["window"]
    bt_body = {"start_date": px.index[0].strftime("%Y-%m-%d"), "end_date": window[1],
               "start_val": body.get("start_val", 10_000), "adj_inflation": body.get("adj_inflation", False),
               "rolling_window": body.get("rolling_window", 60), "target_currency": "USD", "cashflow": 0,
               "benchmark_ticker": body.get("benchmark_ticker") or "SPYSIM",
               **{k: body[k] for k in WITHDRAWAL_KEYS if k in body},
               "backtests": [{"allocation": {ranked_name(k): 100} if rk.is_ranked(a) else
                                              {t["ticker"]: t["percent"] for t in a["tickers"]},
                              "rebalance_freq": "None" if rk.is_ranked(a) else "Daily"}
                             for k, a in enumerate(allocs)] + [{"allocation": {STRATEGY: 100}, "rebalance_freq": "None"}]}
    bt_body["start_date"] = px.index[0].strftime("%Y-%m-%d")  # the backtest's base day is the strategy's first day
    return bt_body


CASHFLOW_KEYS = ("cashflow_legs", "one_time_cashflows", "annual_cashflow_growth_rate", "adjust_cashflows_for_inflation")


def has_cashflows(body: dict) -> bool:
    return bool(body.get("cashflow_legs") or body.get("one_time_cashflows") or body.get("cashflow"))


def _turnover_placeholders(body: dict) -> dict:
    """The 4 turnover blocks come zeroed here (the turnover report is a separate tool, `turnover_tax`); the tax rate
    is 0 even with 30/15 in the request."""
    t, x = turnover_tax._empty(body, rates=False)
    return {"turnover": t, "turnover_with_cashflows": t, "turnover_taxes": x, "turnover_taxes_with_cashflows": x}


def _backtest(bt_body: dict, synthetic: dict) -> dict:
    # The partial 1st period leaves the correlations and the per-period distributions by the backtester's rule
    # (`bt.drops_first_period`).
    return bt.run(bt_body, synthetic=synthetic)


def _name_stats(res: dict, names: list[str]) -> None:
    for st, name in zip(res["stats"], names):
        st["name"] = name
        st["diversification_ratio"] = np.nan  # not defined for the tactical strategy


def _cashflow_blocks(body: dict, bt_body: dict, synthetic: dict, res: dict, names: list[str]) -> dict:
    """`cashflow_stats`, `cashflow_chart` and `cashflow_events`: the backtester with the request's cashflows over the
    same portfolios and the strategy (a contribution to the strategy buys shares of its value). Without cashflows the
    statistics are those of `stats` plus `mwrr` and `total_contributions`, the chart is `history`, events are empty."""
    n = len(names)
    _name_stats(res, names)
    if has_cashflows(body):
        res = _backtest({**bt_body, **{k: body[k] for k in CASHFLOW_KEYS if k in body}}, synthetic)
        _name_stats(res, names)
    return {"cashflow_stats": [{k: v for k, v in st.items() if k != "nom_end_val"} for st in res["stats"][:n]],
            "cashflow_chart": res["charts"]["history"][:n + 1], "cashflow_events": res["cashflow_events"][:n]}


def _trim(res: dict, n: int) -> dict:
    out = {}
    for k in ("stats", "drawdowns", "holding_period_statistics"):
        out[k] = res[k][:n]
    for k in ("annual_returns", "quarterly_returns", "monthly_returns", "daily_returns"):
        out[k] = [row[:1 + 2 * n] for row in res[k]]
    for k in [k for k in res if k.endswith(("corrs", "betas"))]:
        out[k] = [row[:n] for row in res[k][:n]]
    out["charts"] = {c: res["charts"][c][:n + 1] for c in ("history", "drawdown")}
    out["charts"]["seasonality_years"] = res["charts"]["seasonality_years"][:n]
    out["charts"]["seasonality"] = res["charts"]["seasonality"][:n]
    out["charts"]["rolling"] = {m: v[:n + 1] for m, v in res["charts"]["rolling"].items()}
    out["rolling_distribution_statistics"] = {m: v[:n] for m, v in res["rolling_distribution_statistics"].items()}
    for k in [k for k in res if k.endswith("_return_statistics")]:
        out[k] = res[k][:n]
    for k in ("weekly_returns", "interest_rate_series", "treasury_yield_start", "treasury_yield_end",
              "treasury_yield_avg", "tbill_start", "tbill_end", "tbill_avg", "start_date", "end_date"):
        out[k] = res[k]
    for k in [k for k in res if k.startswith(("sw_stats_", "pw_stats_", "swr_stats_", "pwr_stats_"))]:
        out[k] = res[k][:n]
    out["withdrawal_start_rates"] = res["withdrawal_start_rates"][:n]
    if "withdrawal_surface" in res:
        out["withdrawal_surface"] = res["withdrawal_surface"][:n]
    return out


def periods(index, held, alloc_rets, allocs, strat, gross) -> dict:
    """Continuous stretches in the same allocation: net and gross (no cost) return of the stretch and of each one."""
    rows, per_alloc, raw = [], [], []
    starts = np.r_[0, np.nonzero(held[1:] != held[:-1])[0] + 1]
    ends = np.r_[starts[1:], len(index)]
    for s, e in zip(starts, ends):
        k = held[s] if s else held[1]
        seg = slice(s + 1 if s == 0 else s, e)
        r = (np.prod(1 + strat[seg]) - 1) * 100
        g = (np.prod(1 + gross[seg]) - 1) * 100
        a, b = index[s - 1 if s else 0], index[e - 1]
        rows.append([a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d"), (b - a).days, allocs[k]["name"],
                     round(r, 2), round(g, 2)])
        raw.append(r)
        per_alloc.append([round((np.prod(1 + alloc_rets[seg, j]) - 1) * 100, 2) for j in range(len(allocs))])
    return {"period_data": rows, "period_allocation_returns": per_alloc, "_raw": raw}


def allocation_stats(per: dict, held, alloc_rets, strat, allocs, index) -> list[dict]:
    """Per allocation: stretches (switches), % of calendar days, CAGR (base 252) and volatility of the days it earned."""
    rows, years = per["period_data"], len(index) / bt.TRADING_DAYS  # years = sessions (with the base day) ÷ 252
    raw = per.pop("_raw")  # unrounded stretch return: decides a win (> 0) in the win rate
    total_days = sum(r[2] for r in rows)
    out = []
    for k, a in enumerate(allocs):
        mine = [r for r in rows if r[3] == a["name"]]
        wins = sum(v > 0 for v, r in zip(raw, rows) if r[3] == a["name"])
        x = strat[1:][held[1:] == k]
        out.append({"name": a["name"], "switches": len(mine), "switches_per_year": len(mine) / years,
                    "win_rate": wins / len(mine) * 100 if mine else 0.0,
                    "percent": sum(r[2] for r in mine) / total_days * 100,
                    "cagr": (np.prod(1 + x) ** (252 / len(x)) - 1) * 100 if len(x) else np.nan,
                    "std": x.std() * np.sqrt(252) * 100 if len(x) else np.nan})  # never earned: NaN
    x = strat[1:]
    cal_years = (index[-1] - index[0]).days / bt.DAYS_PER_YEAR
    out.append({"name": "Total", "switches": len(rows), "switches_per_year": len(rows) / years,
                "win_rate": sum(v > 0 for v in raw) / len(rows) * 100, "percent": 100.0,
                "cagr": (np.prod(1 + x) ** (1 / cal_years) - 1) * 100, "std": x.std() * np.sqrt(252) * 100})
    return out
