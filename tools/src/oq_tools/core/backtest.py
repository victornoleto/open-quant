"""Portfolio backtester.

`run(body)` takes a request and returns a dict in the shape documented in docs/. Every formula is pinned by the
snapshots in tests/snapshots/backtest/.
"""

from __future__ import annotations

import re
import warnings

import numpy as np
import pandas as pd

from oq_data.store import has
from oq_tools.core.market import load
from oq_tools.core.tickers import native_start, series as ticker_series, treasury_yields
from oq_tools.core.validate import checked

TRADING_DAYS = 252
DAYS_PER_YEAR = 365.25
MAX_EVENTS = 4000  # only the 4000 most recent rebalancing events are returned
DEFAULT_BENCHMARK = "SPYSIM"  # `benchmark_ticker_used` when the request names no benchmark
RISK_FREE = "CASHX"  # daily 3-month T-bill return (= 3M rate / 252), the risk-free of the Sharpe ratio

# Period end of each frequency: True on the last session of the period.
PERIOD_KEYS = {
    "Daily": lambda d: d,
    "Weekly": lambda d: d.to_period("W"),
    "Monthly": lambda d: d.to_period("M"),
    "Bi-monthly": lambda d: d.year * 6 + (d.month - 1) // 2,
    "Every 4 Months": lambda d: d.year * 3 + (d.month - 1) // 4,
    "Quarterly": lambda d: d.to_period("Q"),
    "Semiannually": lambda d: d.year * 2 + (d.month - 1) // 6,
    "Yearly": lambda d: d.year,
    "Every 2 Years": lambda d: d.year // 2,
    "Every 5 Years": lambda d: d.year // 5,
}


def period_ends(index: pd.DatetimeIndex, freq: str, offset: int = 0, last: int = 1) -> np.ndarray:
    """Last session of each period, moved back `offset` sessions. With no offset the last day of the backtest never
    counts. With an offset the last period also yields an event, counted `last` sessions before the end
    (cashflow: the last day, last=1; rebalance: the one before, last=2)."""
    if freq in (None, "None"):
        return np.zeros(len(index), dtype=bool)
    key = pd.Index(PERIOD_KEYS[freq](index))
    ends = np.zeros(len(index), dtype=bool)
    ends[:-1] = key[1:] != key[:-1]
    if offset:  # with an offset, the end of the last period (the last day) also yields an event
        pos = np.r_[np.nonzero(ends)[0], len(index) - last] - int(offset)
        ends = np.zeros(len(index), dtype=bool)
        ends[pos[pos > 0]] = True
    return ends


def cashflow_schedule(index: pd.DatetimeIndex, body: dict, inflation: pd.Series | None,
                      base_day: bool | None = False) -> tuple[np.ndarray, np.ndarray]:
    """Cashflow of each session: (dollar amount, % of the portfolio value). Joins the main cashflow, the legs
    (`cashflow_legs`) and the one-off ones. Yearly growth compounds by calendar days since the base day (365.25),
    one-off cashflows included; optional inflation adjustment."""
    n = len(index)
    dollars, pct = np.zeros(n), np.zeros(n)
    years = (index - index[0]).days.to_numpy() / DAYS_PER_YEAR
    growth = (1 + body.get("annual_cashflow_growth_rate", 0) / 100) ** years
    if body.get("adjust_cashflows_for_inflation") and inflation is not None:
        growth = growth * (inflation / inflation.iloc[0]).to_numpy()
    legs = list(body.get("cashflow_legs") or [])
    if body.get("cashflow"):
        legs.insert(0, {"amount": body["cashflow"], "freq": body.get("cashflow_freq"),
                        "offset": body.get("cashflow_offset", 0), "cashflow_type": body.get("cashflow_type")})
    start = None  # legs are phases: each one starts after the last `until` given by the previous ones
    for leg in legs:
        days = period_ends(index, leg["freq"], leg.get("offset", 0))
        # Base day: the backtester never contributes on it (False), 9Sig always does (True) and Tactical DCA only when
        # it closes a period (None).
        if base_day is not None:
            days[0] = base_day
        if start is not None:
            days &= index > start
        if leg.get("until"):
            days &= index <= pd.Timestamp(leg["until"])
            start = pd.Timestamp(leg["until"])
        if leg.get("cashflow_type") == "PERCENT":
            pct[days] += leg["amount"]
        else:
            dollars[days] += leg["amount"] * growth[days]
    for one in body.get("one_time_cashflows") or []:
        i = index.searchsorted(pd.Timestamp(one["date"]))  # first session on or after the date
        if 0 < i < n:
            if one.get("cashflow_type") == "PERCENT":
                pct[i] += one["amount"]
            else:
                dollars[i] += one["amount"] * growth[i]
    return dollars, pct


PRICE_SUFFIX = ".price"


def load_prices(tickers: list[str], window: tuple[str, str] | None = None) -> pd.DataFrame:
    """Column <T> = total return; <T>.price = price only (exists for real tickers that have that series)."""
    def one(t):
        if t.endswith(PRICE_SUFFIX):
            return load(t.removesuffix(PRICE_SUFFIX), price_only=True).set_index("date").value
        return ticker_series(t, window)  # accepts modifiers (?L=, FROM=...) and B! bonds
    return pd.concat({t: one(t) for t in tickers}, axis=1, sort=True)


def align(body: dict, prices: pd.DataFrame, minimum: int = 2) -> pd.DataFrame:
    """Dates common to all tickers; the base day is the last session up to start_date, inclusive (or the first common
    one). The same rule holds in backtest, tactical, signal, tactical DCA, 9Sig and PCA."""
    px = prices.dropna()
    start, end = pd.Timestamp(body["start_date"]), pd.Timestamp(body["end_date"])
    before = px.index[px.index <= start]
    return sessions(px.loc[before[-1] if len(before) else start:end], body, minimum)


def sessions(px, window: dict, minimum: int = 2):
    """`px` itself, or a clear error when the window holds fewer than `minimum` sessions common to every asset
    (a return needs two)."""
    if len(px) < minimum:
        raise ValueError(f"no data in the window {window.get('start_date') or 'start'} to {window.get('end_date') or 'end'}: "
                         f"{len(px)} session(s) common to all assets, at least {minimum} needed")
    return px


def apply_cashflow(hold: np.ndarray, amount: float, w: np.ndarray, tickers: list[str], alloc: dict) -> np.ndarray:
    """Splits the cashflow among the assets as `cashflow_allocation` says (default: current weights)."""
    v = hold.sum()
    mode = alloc.get("contributions" if amount > 0 else "withdrawals", "CURRENT_WEIGHTS")
    if mode == "TARGET_WEIGHTS":
        # Pull towards the target: the flow goes to whoever is below it (contribution) or leaves whoever is above
        # (withdrawal), in proportion to the deviation; what is left once deviations are zero follows the targets.
        gap = w * (v + amount) - hold
        side = np.clip(gap, 0, None) if amount > 0 else np.clip(gap, None, 0)
        total = side.sum()
        if total and abs(total) >= abs(amount):
            return hold + side * (amount / total)
        return hold + side + (amount - total) * w
    if mode == "SELECTED_ASSET":
        out = hold.copy()
        out[tickers.index(alloc["contribution_asset"].upper())] += amount
        return out
    if mode in ("TICKER_ORDER", "REVERSE_ORDER"):
        order = [t.upper() for t in alloc.get("ticker_order") or tickers]
        order = order[::-1] if mode == "REVERSE_ORDER" else order
        out, need = hold.copy(), -amount
        for t in order:  # sell in order until the withdrawal is covered
            k = tickers.index(t)
            take = min(need, max(out[k], 0))
            out[k] -= take
            need -= take
        # not enough: the rest leaves at the current weights. A full withdrawal can leave a rounding residue in
        # `need` after every holding is sold; with nothing left there is nothing to spread it over.
        if need > 0 and out.sum() > 0:
            out = out - need * out / out.sum()
        return out
    return hold + amount * (hold / v)


def simulate(px: pd.DataFrame, port: dict, body: dict, inflation: pd.Series | None) -> dict:
    alloc = port.get("cashflow_allocation") or {}
    if any(alloc.get(k, "CURRENT_WEIGHTS") != "CURRENT_WEIGHTS" for k in ("contributions", "withdrawals")):
        # The TWR index and what derives from it come from the path without cashflow; dollar values and weights
        # (allocation chart) come from the real path.
        free = simulate(px, {**port, "cashflow_allocation": None}, body, inflation)
        real = _simulate(px, port, body, inflation, alloc)
        return {**free, **{k: real[k] for k in ("values", "cashflows", "contributions", "income", "asset_rets",
                                                "weights", "weights_pre")},
                "twr_weights": free["weights"], "dollar_weights": real["weights"]}
    return _simulate(px, port, body, inflation, alloc)


def _simulate(px: pd.DataFrame, port: dict, body: dict, inflation: pd.Series | None, alloc: dict) -> dict:
    tickers = list(port["allocation"])
    w = np.array([port["allocation"][t] for t in tickers], dtype=float) / 100
    # Without dividend reinvestment the portfolio follows the price-only series (the dividend leaves as income).
    cols = tickers if port.get("invest_dividends", True) else [f"{t}{PRICE_SUFFIX}" for t in tickers]
    if missing := [c.removesuffix(PRICE_SUFFIX) for c in cols if c not in px]:
        raise ValueError(f"invest_dividends=false needs a price-only series, which {missing} do not have")
    rets = px[cols].pct_change().fillna(0).to_numpy()
    price_cols = [f"{t}{PRICE_SUFFIX}" for t in tickers]
    div = None
    if port.get("invest_dividends", True) and all(c in px for c in price_cols):
        div = rets - px[price_cols].pct_change().fillna(0).to_numpy()  # previous day's D/P = total ret − price ret
        div[np.abs(div) < 1e-5] = 0  # rounding residue of the series (3 decimals), not a distribution
    income = np.zeros(len(px))
    n = len(px)
    drag = port.get("drag", 0) / 100 / TRADING_DAYS  # % a year subtracted from each asset's daily return
    rebal = period_ends(px.index, port.get("rebalance_freq"), port.get("rebalance_offset", 0), last=2)
    if port.get("rebalance_freq") == "Daily":
        rebal[-1] = True  # Daily rebalances every session, the last one included
    rebal[0] = False  # on the base day the portfolio is born at the target weights
    cf_dollars, cf_pct = cashflow_schedule(px.index, body, inflation, base_day=body.get("base_day_cashflow", False))
    # Bands: lower/upper limit per asset. Symmetric by default; *_below/*_above make them asymmetric.
    def _band(kind):
        sym = port.get(f"{kind}_dev", 0) or 0
        lo, hi = port.get(f"{kind}_dev_below"), port.get(f"{kind}_dev_above")
        return (sym if lo is None else lo) / 100, (sym if hi is None else hi) / 100
    (abs_lo, abs_hi), (rel_lo, rel_hi) = _band("absolute"), _band("relative")

    hold = body["start_val"] * w
    values, twr = np.empty(n), np.ones(n)  # twr: index without the effect of cashflows, base of the statistics
    events, cashflows, contributions = [], [], body["start_val"]
    weights, weights_pre = np.empty((n, len(w))), np.empty((n, len(w)))  # end-of-day weights (after/before rebalance)
    # Depletion: a withdrawal larger than the balance empties the portfolio, which stays at 0 until the end (value,
    # income, MWRR −100%); events go on with the scheduled amount and total 0.
    # The TWR index goes on as the portfolio without that withdrawal (`hold` is a shadow; `prev` = its previous value).
    depleted, prev, depleted_at = False, 0.0, None
    for i in range(n):
        if i:
            hold = hold * (1 + rets[i] - drag)
        v = hold.sum()
        v_market = 0.0 if depleted else v  # value before the day's cashflow
        if i:
            twr[i] = twr[i - 1] * v / prev
        if cf_dollars[i] or cf_pct[i]:
            amount = cf_dollars[i] + cf_pct[i] / 100 * v
            if not depleted and v + amount <= 0:
                depleted, depleted_at = True, i
            if not depleted:
                hold = apply_cashflow(hold, amount, w, tickers, alloc)
                v = hold.sum()
            contributions += amount
            cashflows.append({"date": px.index[i].strftime("%Y-%m-%d"), "amount": amount, "total": 0.0 if depleted else v,
                              "cum_cashflow": contributions - body["start_val"]})
        cur = hold / v
        d = cur - w
        band = ((abs_lo and np.any(d < -abs_lo)) or (abs_hi and np.any(d > abs_hi))
                or (rel_lo and np.any(d < -rel_lo * w)) or (rel_hi and np.any(d > rel_hi * w)))
        weights_pre[i] = cur
        if rebal[i] or band:
            if not depleted:  # once depleted, the portfolio leaves the rebalancing events and the allocation chart
                events.append((px.index[i], cur.copy()))
            hold = v * w
        weights[i] = hold / v
        if i and div is not None:
            # End-of-day shares (after the rebalance), but without the day's cashflow.
            income[i] = (weights[i] * v_market * div[i] / (1 + rets[i] - drag)).sum()
        values[i], prev = 0.0 if depleted else v, v
    return {"values": pd.Series(values, index=px.index), "twr": pd.Series(twr, index=px.index), "events": events, "tickers": tickers, "target": w,
            "cashflows": cashflows, "contributions": contributions, "depleted_at": depleted_at,
            "weights": weights, "weights_pre": weights_pre, "income": income if div is not None else None,
            "asset_rets": rets - drag}


# ───────────────────────────── glidepath ─────────────────────────────
# Item of `backtests` with `{"glide": {"columns": [i, j, …], "anchors": [{"date", "weights"}, …]}}`: a portfolio whose
# allocation glides between other portfolios of the same request.

def holding_label(t: str) -> str:
    """Cash (CASHX, TBILL, CASH<currency>) shows up as `CASH` among the assets of a glidepath."""
    return "CASH" if t == "TBILL" or re.fullmatch(r"CASH[A-Z]+", t) else t


def glide_port(ports: list[dict], p: dict) -> dict:
    """Equivalent portfolio for the functions that read `allocation`: the union (in column order) of the tickers of
    the source portfolios with weight ≠ 0."""
    union = {}
    for c in p["glide"]["columns"]:
        for t, w in ports[c]["allocation"].items():
            if w:
                union.setdefault(t, 100.0)
    return {"allocation": union, "glide": p["glide"], "name": p.get("name"), "invest_dividends": True}


def glide_weights(index: pd.DatetimeIndex, glide: dict) -> np.ndarray:
    """Target weight of each source portfolio per session `[n, columns]`: linear in sessions between the anchors. The
    1st (empty `date`) is the base day, the last the end of the window, inner ones fall on the 1st session ≥ the date."""
    anchors, n = glide["anchors"], len(index)
    if len(anchors) < 2:
        raise ValueError("glidepath: at least 2 anchors")
    pos = [0] + [int(index.searchsorted(pd.Timestamp(a["date"]))) for a in anchors[1:-1]] + [n - 1]
    if any(b < a for a, b in zip(pos, pos[1:])):
        raise ValueError("glidepath: anchors out of order")
    W = np.array([a["weights"] for a in anchors], dtype=float) / 100
    return np.column_stack([np.interp(np.arange(n), pos, W[:, j]) for j in range(W.shape[1])])


def simulate_glide(px: pd.DataFrame, p: dict, ports: list[dict], sims: list[dict], body: dict,
                   inflation: pd.Series | None) -> dict:
    """Same dict as `simulate`, for a glidepath. The day's return is `Σ w_p(t−1)·r_p(t)` (previous day's target weight
    × TWR return of the source portfolio, which follows its own rebalancing rule); the glide rebalances every session.
    The cashflow enters at the glide layer. `ticker_weights`: weight per ticker (`Σ_p w_p·a_p,k`, a_p = the source's
    end-of-day weights), in the ticker order of `glide_port`."""
    cols = p["glide"]["columns"]
    n = len(px)
    w = glide_weights(px.index, p["glide"])
    R = np.column_stack([sims[c]["twr"].pct_change().fillna(0).to_numpy() for c in cols])
    ret = np.r_[0.0, (w[:-1] * R[1:]).sum(axis=1)]
    union = list(glide_port(ports, p)["allocation"])
    labels = list(dict.fromkeys(holding_label(t) for t in union))
    tw, rets = np.zeros((n, len(labels))), np.zeros((n, len(labels)))
    seen = {}
    for j, c in enumerate(cols):
        src = sims[c]
        a = np.asarray(src.get("twr_weights", src["weights"]))
        for k, t in enumerate(src["tickers"]):
            if not ports[c]["allocation"][t]:
                continue
            m = labels.index(holding_label(t))
            tw[:, m] += w[:, j] * a[:, k]
            if m in seen and not np.allclose(seen[m], src["asset_rets"][:, k]):
                raise NotImplementedError("glidepath: the same ticker with different returns in the source portfolios "
                                          "(different drag or invest_dividends)")
            seen[m] = rets[:, m] = src["asset_rets"][:, k]
    cf_dollars, cf_pct = cashflow_schedule(px.index, body, inflation, base_day=body.get("base_day_cashflow", False))
    values, twr = np.empty(n), np.ones(n)
    contributions, cashflows = body["start_val"], []
    v = body["start_val"]
    for i in range(n):
        if i:
            twr[i] = twr[i - 1] * (1 + ret[i])
            v *= 1 + ret[i]
        if cf_dollars[i] or cf_pct[i]:
            amount = cf_dollars[i] + cf_pct[i] / 100 * v
            v += amount
            contributions += amount
            cashflows.append({"date": px.index[i].strftime("%Y-%m-%d"), "amount": amount, "total": v,
                              "cum_cashflow": contributions - body["start_val"]})
        values[i] = v
    return {"values": pd.Series(values, index=px.index), "twr": pd.Series(twr, index=px.index), "events": [],
            "tickers": [ports[c].get("name") or f"Portfolio {c + 1}" for c in cols], "target": None,
            "cashflows": cashflows, "contributions": contributions, "weights": w, "weights_pre": w, "income": None,
            "asset_rets": rets, "glide": True, "holdings": labels, "ticker_weights": tw}


GLIDE_REBALANCING = {"rebalancings": 0, "rebalancings_per_year": np.nan, "turnover_per_rebalancing": np.nan,
                     "turnover_per_year": np.nan}  # the glide's own rebalancing is not reported (NaN)


def glide_attribution_sim(sim: dict) -> dict:
    """The glide's attribution goes through the sources down to the assets: weights per ticker (`CASH` merged), rows
    in alphabetical order."""
    order = np.argsort(sim["holdings"], kind="stable")
    tw, ar = sim["ticker_weights"][:, order], sim["asset_rets"][:, order]
    return {**sim, "tickers": [sim["holdings"][i] for i in order], "twr_weights": tw, "dollar_weights": tw,
            "asset_rets": ar}


def drawdown(v: np.ndarray) -> np.ndarray:
    return v / np.maximum.accumulate(v) - 1


def stats(twr: pd.Series, end_val: float, rf: np.ndarray, contributions: float) -> dict:
    """Returns over the index without cashflow (return basis: cashflow-free)."""
    values = twr
    v = twr.to_numpy()
    ret = v[1:] / v[:-1] - 1
    years = (values.index[-1] - values.index[0]).days / DAYS_PER_YEAR
    cagr = ((v[-1] / v[0]) ** (1 / years) - 1) * 100
    std = ret.std() * np.sqrt(TRADING_DAYS) * 100
    ex = ret - rf
    ex[np.abs(ex) < 1e-12] = 0  # portfolio = the risk-free asset itself: zero excess, ratios become NaN
    downside = np.sqrt((np.minimum(ex, 0) ** 2).mean()) * np.sqrt(TRADING_DAYS) * 100
    dd = drawdown(v) * 100
    ulcer = np.sqrt((dd ** 2).mean())
    mean_ex = ex.mean() * TRADING_DAYS * 100
    cum = (v[-1] / v[0] - 1) * 100
    return {
        "cum_return": cum,
        "cagr": cagr,
        "max_drawdown": dd.min(),
        "avg_drawdown": dd[dd < 0].mean() if (dd < 0).any() else 0.0,  # no drawdown: 0 (e.g. cash)
        "std": std,
        "sharpe": mean_ex / (ex.std() * np.sqrt(TRADING_DAYS) * 100),
        "sortino": mean_ex / downside,
        "calmar": cagr / abs(dd.min()) if dd.min() else np.nan,  # no drawdown: NaN, not inf
        "drawdown_recovery_factor": cum / abs(dd.min()),
        "end_val": end_val,
        "total_contributions": contributions,
        "ulcer_index": ulcer,
        "upi": mean_ex / ulcer if ex.any() else np.nan,
    }


def annualize_252(v: np.ndarray) -> float:
    """CAGR annualized by sessions (252), used in active_return and M2."""
    return ((v[-1] / v[0]) ** (TRADING_DAYS / (len(v) - 1)) - 1) * 100


def _geo(x: np.ndarray, periods: int) -> float:
    if not len(x):  # no up (or down) periods of the benchmark: the capture is NaN
        return np.nan
    return np.prod(1 + x) ** (periods / len(x)) - 1


def _beta(a: np.ndarray, b: np.ndarray) -> float:
    return np.cov(a, b, ddof=0)[0, 1] / b.var()


def period_values(twr: pd.Series, freq: str) -> np.ndarray:
    """Value on the base day and on the last session of each period (the last session closes the final period)."""
    ends = period_ends(twr.index, freq)
    ends[0] = ends[-1] = True
    return twr.to_numpy()[ends]


NOISE = 1e-12  # a benchmark return below this is a flat day (floating-point noise, ±2e-16)


def relative_stats(twr: pd.Series, bench: pd.Series, rf: np.ndarray, rf_index: pd.Series) -> dict:
    p, q = twr.to_numpy(), bench.to_numpy()
    rp, rb = p[1:] / p[:-1] - 1, q[1:] / q[:-1] - 1
    out = {}
    for suffix, freq, periods in (("", "Daily", TRADING_DAYS), ("_monthly", "Monthly", 12), ("_annual", "Yearly", 1)):
        if freq == "Daily":
            a, b = rp, rb
        else:
            pv, qv = period_values(twr, freq), period_values(bench, freq)
            a, b = pv[1:] / pv[:-1] - 1, qv[1:] / qv[:-1] - 1
        up, dn = b > NOISE, b < -NOISE
        # Yearly correlation/beta drop the last year when it is incomplete (the capture ratios use all of them).
        k = len(a) - 1 if freq == "Yearly" and not pd.offsets.BYearEnd().is_on_offset(twr.index[-1]) else len(a)
        j = 1 if freq != "Daily" and drops_first_period(twr.index, freq) else 0
        out["benchmark_corr" + suffix] = np.corrcoef(a[j:k], b[j:k])[0, 1]
        out["beta" + suffix] = _beta(a[j:k], b[j:k])
        out["upside_capture" + suffix] = _geo(a[up], periods) / _geo(b[up], periods) * 100
        out["downside_capture" + suffix] = _geo(a[dn], periods) / _geo(b[dn], periods) * 100
    up, dn = rb > NOISE, rb < -NOISE
    out["upside_correlation"] = np.corrcoef(rp[up], rb[up])[0, 1]
    out["downside_correlation"] = np.corrcoef(rp[dn], rb[dn])[0, 1]
    out["upside_beta"] = _beta(rp[up], rb[up])
    out["downside_beta"] = _beta(rp[dn], rb[dn])
    alpha = (rp - rf) - out["beta"] * (rb - rf)
    out["alpha_daily"] = alpha.mean() * 100
    out["alpha_annualized"] = alpha.mean() * TRADING_DAYS * 100
    te = (rp - rb).std() * np.sqrt(TRADING_DAYS) * 100
    out["active_return"] = annualize_252(p) - annualize_252(q)
    out["tracking_error"] = te
    out["information_ratio"] = out["active_return"] / te if te else np.nan
    ex = rp - rf
    ex[np.abs(ex) < 1e-12] = 0  # portfolio = risk-free: Sharpe 0/0 (NaN)
    sharpe = ex.mean() / ex.std() * np.sqrt(TRADING_DAYS) if ex.any() else np.nan
    out["m2"] = sharpe * rb.std() * np.sqrt(TRADING_DAYS) * 100 + annualize_252(rf_index.to_numpy())
    return out


def drawdown_dates(twr: pd.Series) -> dict:
    v, idx = twr.to_numpy(), twr.index
    dd = drawdown(v)
    fmt = lambda i: idx[i].strftime("%Y-%m-%d") if i is not None else None
    bottom = int(dd.argmin())
    peak = int(np.argmax(v[: bottom + 1]))
    after = np.nonzero(v[bottom:] >= v[peak])[0]
    recovery = bottom + int(after[0]) if len(after) else None
    # Longest episode: from the peak to the recovery (or to the end, if it never recovered).
    longest, start = (0, 0, None), None
    for i in range(len(v)):
        if dd[i] < 0 and start is None:
            start = i - 1
        if start is not None and (dd[i] == 0 or i == len(v) - 1):
            end = i if dd[i] == 0 else None
            length = (idx[i] - idx[start]).days
            if length > longest[0]:
                longest = (length, start, end)
            start = None
    _, lp, lr = longest
    lb = lp + int(dd[lp: (lr if lr is not None else len(v) - 1) + 1].argmin())
    return {
        "max_drawdown_peak_date": fmt(peak), "max_drawdown_bottom_date": fmt(bottom),
        "max_drawdown_recovery_date": fmt(recovery),
        "max_drawdown_years": longest[0] / DAYS_PER_YEAR,
        "longest_drawdown_peak_date": fmt(lp), "longest_drawdown_bottom_date": fmt(lb),
        "longest_drawdown_recovery_date": fmt(lr),
    }


def xirr(dates: list[pd.Timestamp], flows: list[float]) -> float:
    """Yearly internal rate of return (% a year) by bisection; flows from the investor's point of view."""
    t = np.array([(d - dates[0]).days / DAYS_PER_YEAR for d in dates])
    f = np.array(flows)
    npv = lambda r: (f / (1 + r) ** t).sum()
    lo, hi = -0.99, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(lo) * npv(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return mid * 100


def mwrr(sim: dict, body: dict, deflator, index: pd.DatetimeIndex) -> float:
    """With adj_inflation, flows and final value enter deflated (real IRR)."""
    defl = deflator if isinstance(deflator, pd.Series) else pd.Series(1.0, index=index)
    dates = [index[0]] + [pd.Timestamp(c["date"]) for c in sim["cashflows"]] + [index[-1]]
    flows = ([-body["start_val"]] + [-c["amount"] / defl[pd.Timestamp(c["date"])] for c in sim["cashflows"]]
             + [sim["values"].iloc[-1] / defl.iloc[-1]])
    if sim["values"].iloc[-1] == 0:
        return -100.0  # depleted portfolio: −100%
    return xirr(dates, flows)


def rebalancing(sim: dict, n_obs: int) -> tuple[dict, dict]:
    target = sim["target"]
    rows = []
    for date, cur in sim["events"]:
        row = [date.strftime("%Y-%m-%d")]
        for c, t in zip(cur, target):
            row += [round((c - t) * 100, 2), round((c - t) / t * 100, 2), round(c * 100, 2)]
        rows.append(row)
    turn = [np.abs(cur - target).sum() / 2 * 100 for _, cur in sim["events"]]
    per_year = len(sim["events"]) / (n_obs / TRADING_DAYS)
    per_reb = float(np.mean(turn)) if turn else np.nan
    stats_ = {"rebalancings": len(sim["events"]), "rebalancings_per_year": per_year,
              "turnover_per_rebalancing": per_reb, "turnover_per_year": per_reb * per_year if turn else 0.0}
    return stats_, {"tickers": sim["tickers"], "events": rows[-MAX_EVENTS:]}


RETURN_TABLES = {
    "annual_returns": ("Yearly", lambda d: d.year, 2),
    "quarterly_returns": ("Quarterly", lambda d: f"{d.year}-Q{d.quarter}", 2),
    "monthly_returns": ("Monthly", lambda d: d.strftime("%Y-%m"), 2),
    "daily_returns": ("Daily", lambda d: d.strftime("%Y-%m-%d"), 3),
}


def return_tables(twrs: list[pd.Series], values: list[pd.Series]) -> dict:
    """Rows [period, ret% port1, value port1, ..., ret% bench, value bench]; return over the TWR, nominal value."""
    out = {}
    for key, (freq, label, nd) in RETURN_TABLES.items():
        ends = period_ends(twrs[0].index, freq)
        ends[0] = ends[-1] = True
        idx = twrs[0].index[ends]
        cols = []
        for twr, val in zip(twrs, values):
            tv = twr.to_numpy()[ends]
            cols.append((np.round((tv[1:] / tv[:-1] - 1) * 100, nd), np.round(val.to_numpy()[ends][1:], nd)))
        out[key] = [[label(d)] + [float(x) for c in cols for x in (c[0][i], c[1][i])] for i, d in enumerate(idx[1:])]
    return out


def _ts(index: pd.DatetimeIndex) -> list[int]:
    return [int(d.timestamp()) for d in index]


def _rets(twr: pd.Series) -> np.ndarray:
    v = twr.to_numpy()
    return v[1:] / v[:-1] - 1


def drops_last_period(freq: str, last: pd.Timestamp) -> bool:
    """Quarterly/yearly matrices and distributions ignore the last period when it is incomplete (monthly ones do not)."""
    offset = {"Quarterly": pd.offsets.BQuarterEnd(), "Yearly": pd.offsets.BYearEnd()}.get(freq)
    return offset is not None and not offset.is_on_offset(last)


# Session calendar loaded by `run` (union of the series; CASHX gives the whole market calendar): the 1st period is
# only dropped when the window starts in the middle of it (a real ticker whose history begins mid-year, a signal
# born mid-year); starting on the 1st session of the period does not count. The same holds for the tactical tool
# and 9Sig.
_CALENDAR: pd.DatetimeIndex | None = None


def drops_first_period(index: pd.DatetimeIndex, freq: str) -> bool:
    """The 1st period is partial: the window starts in the middle of it, with market sessions before the base day in
    the same period (affects correlation, beta, returns and captures per period)."""
    key = PERIOD_KEYS[freq]
    if len(index) < 2 or key(index[:1])[0] != key(index[1:2])[0]:
        return False
    return _CALENDAR is not None and bool((key(_CALENDAR[_CALENDAR < index[0]]) == key(index[:1])[0]).any())


def matrices(twrs: list[pd.Series]) -> dict:
    """Correlation and beta between all portfolios (benchmark included): betas[i][j] = beta of i against j."""
    out = {"weekly_corrs": [], "weekly_betas": []}  # weekly ones are not computed
    last = twrs[0].index[-1]
    for prefix, freq in (("", "Daily"), ("monthly_", "Monthly"), ("quarterly_", "Quarterly"), ("annual_", "Yearly")):
        if freq == "Daily":
            r = np.array([_rets(t) for t in twrs])
        else:
            vals = [period_values(t, freq) for t in twrs]
            r = np.array([v[1:] / v[:-1] - 1 for v in vals])
            if drops_last_period(freq, last):
                r = r[:, :-1]
            if drops_first_period(twrs[0].index, freq):
                r = r[:, 1:]
        out[prefix + "corrs"] = np.corrcoef(r).tolist()
        out[prefix + "betas"] = [[_beta(a, b) for b in r] for a in r]
    return out


def asset_statistics(px: pd.DataFrame, ports: list[dict], bench_twr: pd.Series, deflator, rf, rf_index) -> dict:
    assets, keys, mapping = [], {}, []
    for p in ports:
        idx = []
        for t in p["allocation"]:
            inv = p.get("invest_dividends", True)
            if (t, inv) not in keys:
                keys[(t, inv)] = len(assets)
                col = t if inv else f"{t}{PRICE_SUFFIX}"
                twr = px[col] / px[col].iloc[0] / deflator
                st = stats(twr, np.nan, rf, np.nan)
                st.update({k: v for k, v in drawdown_dates(twr).items() if k == "max_drawdown_years"})
                st["beta"] = _beta(_rets(twr), _rets(bench_twr))
                keep = ("cum_return", "cagr", "max_drawdown", "avg_drawdown", "max_drawdown_years", "std", "sharpe",
                        "sortino", "calmar", "ulcer_index", "upi", "beta")
                assets.append({"ticker": t, "invest_dividends": inv, **{k: st[k] for k in keep}})
            idx.append(keys[(t, inv)])
        mapping.append(idx)
    return {"assets": assets, "portfolio_assets": mapping}


DISTRIBUTION_KEYS = ("min", "p1", "p5", "p10", "p25", "median", "p75", "p90", "p95", "p99", "max", "mean", "positive_pct",
                     "avg_gain", "avg_loss", "gain_loss_ratio", "cvar_1", "cvar_5", "cvar_10", "downside_dev", "std",
                     "skewness", "kurtosis")


ROLLING_KEYS = ("cagr", "std", "cum_return", "sharpe", "sortino", "excess_cagr", "skewness", "kurtosis", "full_kelly",
                "benchmark_corr", "beta", "swr", "pwr")


def distribution(x: np.ndarray) -> dict:
    """Summary of a sample of returns (%): linear percentiles, biased moments (ddof=0) and CVaR."""
    if not len(x):  # window without a complete period (e.g. 7 months, yearly statistic): all NaN and count 0
        return {**dict.fromkeys(DISTRIBUTION_KEYS, np.nan), "period_count": 0}
    m, sd = x.mean(), x.std()
    with np.errstate(invalid="ignore", divide="ignore"):  # constant series: skew/kurt NaN
        skew, kurt = ((x - m) ** 3).mean() / sd ** 3, ((x - m) ** 4).mean() / sd ** 4 - 3
    if len(x) < 4:  # kurtosis with fewer than 4 observations: NaN
        kurt = np.nan
    if len(x) < 3:  # skewness with fewer than 3: NaN
        skew = np.nan
    gains, losses = x[x > 0], x[x < 0]
    pct = lambda q: float(np.percentile(x, q))
    avg_gain = gains.mean() if len(gains) else np.nan
    avg_loss = losses.mean() if len(losses) else np.nan
    return {
        "min": x.min(), **{f"p{q}": pct(q) for q in (1, 5, 10, 25)}, "median": pct(50),
        **{f"p{q}": pct(q) for q in (75, 90, 95, 99)}, "max": x.max(), "mean": m,
        "positive_pct": (x > 0).mean() * 100, "avg_gain": avg_gain, "avg_loss": avg_loss,
        "gain_loss_ratio": avg_gain / abs(avg_loss),
        **{f"cvar_{q}": x[x <= pct(q)].mean() for q in (1, 5, 10)},
        "downside_dev": np.sqrt((np.minimum(x, 0) ** 2).mean()), "std": sd,
        "skewness": skew, "kurtosis": kurt,
        "period_count": len(x),
    }


def return_statistics(twrs: list[pd.Series]) -> dict:
    out = {"weekly_return_statistics": []}  # empty, like the other weekly fields
    for key, freq in (("daily", "Daily"), ("monthly", "Monthly"), ("quarterly", "Quarterly"), ("annual", "Yearly")):
        rows = []
        for t in twrs:
            v = period_values(t, freq) if freq != "Daily" else t.to_numpy()
            x = (v[1:] / v[:-1] - 1) * 100
            x[np.abs(x) < 1e-6] = 0  # flat day: the rounding of the data (3 decimals) leaves ±1e-5%
            if freq != "Daily" and drops_first_period(t.index, freq):
                x = x[1:]
            rows.append(distribution(x[:-1] if drops_last_period(freq, t.index[-1]) else x))
        out[f"{key}_return_statistics"] = rows
    return out


def diversification_ratio(px: pd.DataFrame, port: dict, twr: pd.Series) -> float:
    """Σ target weight × asset volatility ÷ portfolio volatility (daily volatility, ddof=0)."""
    cols = list(port["allocation"]) if port.get("invest_dividends", True) else [f"{t}{PRICE_SUFFIX}" for t in port["allocation"]]
    w = np.array(list(port["allocation"].values()), dtype=float) / 100
    sd = np.array([_rets(px[c]).std() for c in cols])
    return float((w * sd).sum() / _rets(twr).std())


# Listed episodes: depth ≥ 3% and (≥ 30 calendar days from the peak to the recovery/end, or depth ≥ 6%).
# Rule fitted on 9,500 drawdown episodes (1,076 listed) with no miss.
EPISODE_MIN_DEPTH = 3.0
EPISODE_MIN_DAYS = 30
EPISODE_DEEP = 6.0


def _post_cagr(twr: pd.Series, start: int, years: int) -> float | None:
    """CAGR of the `years`×252 sessions after the recovery; None if the backtest ends before that."""
    end = start + years * TRADING_DAYS
    if end >= len(twr):
        return None
    return float((twr.iloc[end] / twr.iloc[start]) ** (1 / years) - 1)


def drawdown_episodes(twr: pd.Series) -> dict:
    v, idx = twr.to_numpy(), twr.index
    dd = drawdown(v)
    # A tie with the peak (3-decimal data: identical values) comes out of v/max − 1 as −9e-16 in the chained series;
    # the tie counts as a recovery.
    dd[dd > -1e-12] = 0
    fmt = lambda i: idx[i].strftime("%Y-%m-%d") if i is not None else None
    episodes, paths, k, start = [], [], -1, None
    for i in range(1, len(v)):
        if dd[i] < 0 and start is None:
            start, k = i - 1, k + 1
        if start is None or not (dd[i] == 0 or i == len(v) - 1):
            continue
        end = i if dd[i] == 0 else None
        last = end if end is not None else i
        seg = dd[start: last + 1]
        bottom = start + int(seg.argmin())
        depth = -seg.min() * 100
        span = (idx[last] - idx[start]).days
        cur_start, start = start, None
        if depth < EPISODE_MIN_DEPTH or (span < EPISODE_MIN_DAYS and depth < EPISODE_DEEP):
            continue
        to_bottom = (idx[bottom] - idx[cur_start]).days
        to_recover = (idx[end] - idx[bottom]).days if end is not None else None
        underwater = (idx[last] - idx[cur_start]).days  # without a recovery, count up to the end of the backtest
        yrs = lambda d: d / DAYS_PER_YEAR if d is not None else None
        episodes.append({
            "episode_index": k, "peak_date": fmt(cur_start), "bottom_date": fmt(bottom), "recovery_date": fmt(end),
            "recovered": end is not None, "depth_pct": depth, "bottom_drawdown_pct": -depth,
            "avg_drawdown_pct": seg[seg < 0].mean() * 100,
            "time_to_bottom_days": to_bottom, "time_to_recover_days": to_recover, "total_underwater_days": underwater,
            "time_to_bottom_years": yrs(to_bottom), "time_to_recover_years": yrs(to_recover),
            "total_underwater_years": yrs(underwater),
            "recovery_to_bottom_ratio": to_recover / to_bottom if to_recover is not None and to_bottom else None,
            "post_recovery_cagr": {f"{y}Y": _post_cagr(twr, end, y) if end is not None else None for y in (1, 3)},
        })
        paths.append({
            "episode_index": k, "label": f"{fmt(cur_start)} to {fmt(end) if end is not None else 'unrecovered'}",
            "peak_date": fmt(cur_start), "bottom_date": fmt(bottom), "recovery_date": fmt(end), "recovered": end is not None,
            "days": [(d - idx[cur_start]).days for d in idx[cur_start: last + 1]],
            "drawdowns": np.round(seg * 100, 4).tolist(),
        })
    return {"episodes": episodes, "episode_paths": paths}


HOLDING_YEARS = (1, 2, 3, 5, 7, 10, 15, 20, 25, 30)
DIST_KEYS = ("count", "min", "p1", "p5", "p10", "p25", "median", "p75", "p90", "p95", "p99", "max", "mean", "std",
             "skewness", "kurtosis", "positive_pct")


def short_distribution(x: np.ndarray) -> dict:
    """Summary used in rolling and holding periods."""
    x = x[~np.isnan(x)]
    if not len(x):
        return {k: (0 if k == "count" else None) for k in DIST_KEYS}
    full = distribution(x)
    return {"count": len(x), **{k: full[k] for k in DIST_KEYS[1:]}}


def rolling(twr: pd.Series, bench: pd.Series, rf_index: pd.Series, window: int) -> dict:
    """Metrics over a moving window of `window` sessions (rolling_window months × 21)."""
    v, c = twr.to_numpy(), rf_index.to_numpy()
    r = pd.Series(v[1:] / v[:-1] - 1)
    rb = pd.Series(_rets(bench))
    ex = r - (c[1:] / c[:-1] - 1)
    roll = lambda x: x.rolling(window)
    growth = v[window:] / v[:-window]
    cagr = growth ** (TRADING_DAYS / window) - 1
    rf_cagr = (c[window:] / c[:-window]) ** (TRADING_DAYS / window) - 1
    var = roll(r).var(ddof=0).to_numpy()[window - 1:] * TRADING_DAYS
    std = np.sqrt(var)
    mean_ex = roll(ex).mean().to_numpy()[window - 1:]
    down = np.sqrt(roll(np.minimum(ex, 0) ** 2).mean().to_numpy()[window - 1:])
    cov = roll(r).cov(rb, ddof=0).to_numpy()[window - 1:]
    return {
        "cagr": cagr * 100, "std": std * 100, "cum_return": (growth - 1) * 100,
        "sharpe": mean_ex / roll(ex).std(ddof=0).to_numpy()[window - 1:] * np.sqrt(TRADING_DAYS),
        "sortino": mean_ex / down * np.sqrt(TRADING_DAYS),
        "excess_cagr": (cagr - rf_cagr) * 100,
        "skewness": roll(r).skew().to_numpy()[window - 1:], "kurtosis": roll(r).kurt().to_numpy()[window - 1:],
        "full_kelly": (cagr - rf_cagr) / var + 0.5,
        "benchmark_corr": roll(r).corr(rb).to_numpy()[window - 1:],
        "beta": cov / (roll(rb).var(ddof=0).to_numpy()[window - 1:]),
    }


ROLLING_UNROUNDED = {"benchmark_corr", "beta"}


def rolling_block(twrs: list[pd.Series], rf_index: pd.Series, window: int) -> tuple[dict, dict]:
    idx = twrs[0].index
    if len(idx) <= window:
        return {}, {}
    per = [rolling(t, twrs[-1], rf_index, window) for t in twrs]
    chart, dist = {}, {}
    for key in per[0]:
        series = [p[key] if key in ROLLING_UNROUNDED else np.round(p[key], 2) for p in per]
        chart[key] = [_ts(idx[window:])] + [x.tolist() for x in series]
        dist[key] = [short_distribution(x) for x in series]  # the summary is taken over the rounded series
    return chart, dist


def ls_stats(twr: pd.Series) -> dict:
    """Lump sum × DCA over 3, 12 and 36 months (21 sessions a month), one window per starting session (T − 21·m
    scenarios). DCA contributes every session of the window and its average cost is the **geometric** mean of the
    prices (not the harmonic one of real DCA): edge = exp(mean of ln P[i..i+L−1] − ln P[i]) − 1. `lswr` = % of windows
    with edge > 0, `mlsa`/`mlsd` = average edge of the windows won/lost (in %, 'NaN' without windows)."""
    lg, out = np.log(twr.to_numpy(dtype=float)), {}
    adv = {}
    for m in (3, 12, 36):
        L = TRADING_DAYS // 12 * m
        n = len(lg) - L
        if n <= 0:
            adv[m] = np.array([])
            continue
        c = np.concatenate([[0.0], np.cumsum(lg)])
        adv[m] = np.expm1((c[L:L + n] - c[:n]) / L - lg[:n]) * 100
    mean = lambda x: float(x.mean()) if len(x) else "NaN"
    for key, f in (("lswr", lambda x: float((x > 0).mean() * 100) if len(x) else "NaN"),
                   ("mlsa", lambda x: mean(x[x > 0])), ("mlsd", lambda x: mean(x[x < 0]))):
        for m in (3, 12, 36):
            out[f"{key}_{m}"] = f(adv[m])
    return out


def holding_periods(twr: pd.Series) -> list[dict]:
    v = twr.to_numpy()
    out = []
    for y in HOLDING_YEARS:
        n = y * TRADING_DAYS
        x = ((v[n:] / v[:-n]) ** (1 / y) - 1) * 100 if len(v) > n else np.array([])
        out.append({**short_distribution(x), "years": y})
    return out


SEASON_TEMPLATE = pd.date_range("2000-12-31", "2001-12-31")  # non-leap year; Feb 29 is dropped


def _nanmean(rows: list[np.ndarray]) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # an all-NaN column becomes NaN, without a warning
        return np.nanmean(rows, axis=0)


def _year_path(cur: pd.Series, base: float, last_day: pd.Timestamp | None, fill_start: bool) -> np.ndarray:
    cum = (cur / base - 1) * 100
    cum = cum[~((cum.index.month == 2) & (cum.index.day == 29))]
    cum.index = [d.replace(year=2001) for d in cum.index]
    ser = pd.Series(np.nan, index=SEASON_TEMPLATE[1:])
    ser.loc[cum.index] = cum.values
    ser = ser.ffill()
    if fill_start:
        ser = ser.fillna(0.0)
    if last_day is not None:
        ser[ser.index > last_day] = np.nan
    return np.r_[0.0 if fill_start else np.nan, ser.to_numpy()]


def seasonality(twr: pd.Series) -> tuple[list, list[int]]:
    """Year-to-date return, day by day of the calendar (ffill between sessions, None after the last one).
    Series 1 = mean, per day, of the years with data on that day; then one year per series.
    The first year, with no previous close, starts from the mean of the other years on its first session."""
    years = sorted(set(twr.index.year))
    end = twr.index[-1]
    last_day = end.replace(year=2001) if not (end.month == 2 and end.day == 29) else None
    paths = {}
    for y in years[1:] if years[0] == twr.index[0].year else years:
        prev, cur = twr[twr.index.year < y], twr[twr.index.year == y]
        paths[y] = _year_path(cur, prev.iloc[-1], last_day if y == years[-1] else None, True)
    first = twr[twr.index.year == years[0]]
    others = _nanmean(list(paths.values())) if paths else np.full(len(SEASON_TEMPLATE), np.nan)
    d0 = SEASON_TEMPLATE.get_loc(first.index[0].replace(year=2001))
    start = others[d0] if not np.isnan(others[d0]) else 0.0
    first_path = _year_path(first, first.iloc[0], last_day if len(years) == 1 else None, False)
    paths[years[0]] = start + first_path  # a sum (not compounding), by definition of the chart
    ordered = [paths[y] for y in years]
    mean = _nanmean(ordered)
    # Single-year window: the mean starts from 0 on Dec 31 even without a previous year, and the final days without
    # data in any series leave the axis (366 → 364 with the end on Dec 29).
    mean[0] = 0.0 if np.isnan(mean[0]) else mean[0]
    n = len(mean) - int(np.argmax(~np.isnan(mean[::-1])))
    to_list = lambda a: [None if np.isnan(x) else float(x) for x in np.round(a[:n], 2)]
    return [_ts(SEASON_TEMPLATE[:n]), to_list(mean)] + [to_list(p) for p in ordered], years


WITHDRAWAL_YEARS = (10, 15, 20, 25, 30, 35, 40)
SW_RATES = (5, 4, 3, 2)
SWR_LEVELS = ((100, 0), (99, 1), (95, 5), (90, 10))  # (success %, 'lower' percentile of the rate)


def loop_extend(a: np.ndarray, extra: int) -> np.ndarray:
    """Extends index `a` by `extra` sessions repeating its returns in circular order (1st return after the last):
    LOOP projection of the withdrawal surface."""
    if extra <= 0:
        return a
    r = a[1:] / a[:-1]
    return np.r_[a, a[-1] * np.cumprod(np.resize(r, extra))]


def cagr_extend(v: np.ndarray, infl: np.ndarray, extra: int) -> tuple[np.ndarray, np.ndarray]:
    """CAGR projection: extends `v` by `extra` sessions with the constant daily real growth of the whole series
    (`(R[-1]/R[0])^(1/(n-1))`, R = v/infl) and inflation frozen at its last value (the real factor stays constant)."""
    if extra <= 0:
        return v, infl
    r = v / infl
    g = (r[-1] / r[0]) ** (1 / (len(r) - 1))
    tail = np.arange(1, extra + 1)
    return np.r_[v, v[-1] * g ** tail], np.r_[infl, np.full(extra, infl[-1])]


class Windows:
    """Every window of N sessions (start s, end s+N) with real daily withdrawals at the end of the day.

    For the yearly rate `rate` (%), the final real value per initial unit is `growth - rate/100/252 × S`:
    growth = real growth of the window; S = Σ_k (I_k/I_s) × (v_e/v_k) / (I_e/I_s), k = s+1..e.
    SWR brings the final value to zero; PWR preserves the initial real value."""

    def __init__(self, v: np.ndarray, infl: np.ndarray, n: int, projection: tuple[str, float] | None = None):
        if projection is None:
            starts = np.arange(0, max(len(v) - n, 0))
        else:  # LOOP/CAGR: starts with at least `min_years` of history; what goes past the end is projected
            kind, min_years = projection
            starts = np.arange(0, max(len(v) - min(n, int(round(min_years * TRADING_DAYS))), 0))
            extra = int(starts[-1]) + n - (len(v) - 1) if len(starts) else 0
            if kind == "CAGR":
                v, infl = cagr_extend(v, infl, extra)
            else:
                v, infl = loop_extend(v, extra), loop_extend(infl, extra)
        ends = starts + n
        cs = np.r_[0.0, np.cumsum(infl / v)]
        real = (infl[ends] / infl[starts]) if len(starts) else np.array([])
        self.starts = starts
        self.growth = (v[ends] / v[starts]) / real
        self.S = (cs[ends + 1] - cs[starts + 1]) / infl[starts] * v[ends] / real
        # The yearly rate is capped at 100% (e.g. a 2009 window of a 3x Nasdaq fund).
        self.swr = np.minimum(self.growth / self.S * 100 * TRADING_DAYS, 100)
        self.pwr = np.minimum((self.growth - 1) / self.S * 100 * TRADING_DAYS, 100)

    def final(self, rate: float) -> np.ndarray:
        return self.growth - rate / 100 / TRADING_DAYS * self.S


def withdrawal_stats(w: Windows) -> dict:
    if not len(w.starts):
        nan = float("nan")
        sw = {**{f"wr_{x}": nan for x in SW_RATES}, **{f"af_{x}": nan for x in SW_RATES}}
        swr = {**{f"wr_{x}": nan for x, _ in SWR_LEVELS}, **{f"af_{x}": nan for x, _ in SWR_LEVELS}}
        return {"sw": sw, "pw": dict(sw), "swr": swr, "pwr": dict(swr)}
    out = {"sw": {}, "pw": {}, "swr": {}, "pwr": {}}
    for x in SW_RATES:
        f = w.final(x)
        out["sw"][f"wr_{x}"] = (f > 0).mean() * 100
        out["pw"][f"wr_{x}"] = (f >= 1).mean() * 100
    for x in SW_RATES:
        f = w.final(x)
        out["sw"][f"af_{x}"] = f[f > 0].mean() if (f > 0).any() else np.nan
        out["pw"][f"af_{x}"] = f[f >= 1].mean() if (f >= 1).any() else np.nan
    for key, series in (("swr", w.swr), ("pwr", w.pwr)):
        for x, q in SWR_LEVELS:
            rate = float(np.sort(series)[int(len(series) * q // 100)])  # index floor(q·N)
            ok = rate >= 0
            f = w.final(rate)
            out[key][f"wr_{x}"] = rate if ok else np.nan
            # Mean final real value over the windows that sustain the rate. The window at the limit (final value ~0)
            # is included here; floating-point noise could put it on either side (a difference of ~1/n windows).
            out[key][f"af_{x}"] = f[series >= rate].mean() if ok else np.nan
    return out


def projection(body: dict, include: bool | None = None) -> tuple[str, float] | None:
    """(`"LOOP"` | `"CAGR"`, minimum years of history) of the surface projection; `None` without one. It only applies
    with the surface on (withdrawal_surface_include false with a projection in the request yields no projection);
    the SWR Calculator has no such field and passes `include=True`."""
    kind = body.get("withdrawal_surface_projection", "NONE")
    if kind in ("LOOP", "CAGR") and (include or body.get("withdrawal_surface_include")):
        return kind, float(body.get("withdrawal_surface_projection_min_years", 10))
    return None


REPRESENTATIVE_PERCENTILES = [0, 1, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]


def _rates(w: Windows, key: str) -> np.ndarray:
    """Rate of each window; for PWR, clipped at 0 (a negative PWR is shown as 0)."""
    return np.maximum(w.pwr, 0) if key == "pwr" else w.swr


def representative_picks(ws: list[Windows], key: str) -> list[tuple[int, int, int]]:
    """(start, horizon j, percentile p) of each pick, in order: for each horizon, the worst start (p0) and the one at
    the rotating percentile `P[1 + j % 12]`, 'lower' percentile of `(N-1)·p//100`, ties going to the oldest start."""
    picks = []
    for j, w in enumerate(ws):
        if not len(w.starts):
            continue
        order = w.starts[np.argsort(_rates(w, key), kind="stable")]
        picks += [(int(order[(len(order) - 1) * p // 100]), j, p) for p in (0, REPRESENTATIVE_PERCENTILES[1 + j % 12])]
    return picks


def _representatives(ws: list[Windows], key: str, dates: pd.DatetimeIndex) -> list[dict]:
    """Starts that represent the surface: the picks of `representative_picks` without repeating a date. Each one
    carries the rate of the window that starts on it at every horizon (NaN when the window does not fit)."""
    chosen = list(dict.fromkeys(s for s, _, _ in representative_picks(ws, key)))
    by_start = [dict(zip(w.starts.tolist(), _rates(w, key).tolist())) for w in ws]
    return [{"start_date": dates[s].strftime("%Y-%m-%d"), "values": [m.get(s, float("nan")) for m in by_start]}
            for s in chosen]


def surface_windows(twr: pd.Series, infl: pd.Series, body: dict, include: bool | None = None) -> tuple[list, list]:
    """(horizons in years, `Windows` of each) of the surface, with the request's projection."""
    start, end = body.get("withdrawal_surface_start_years", 5), body.get("withdrawal_surface_end_years", 50)
    step = body.get("withdrawal_surface_step_years", 1)
    horizons = [float(h) for h in np.arange(start, end + step / 2, step)]
    v, i, proj = twr.to_numpy(), infl.to_numpy(), projection(body, include)
    return horizons, [Windows(v, i, int(round(h * TRADING_DAYS)), proj) for h in horizons]


def withdrawal_surface(twr: pd.Series, infl: pd.Series, body: dict, include: bool | None = None) -> dict:
    """SWR/PWR per horizon (start..end, step in years) at the 100/99/95/90 levels, with the same percentile rule as
    the withdrawal statistics, LOOP/CAGR projection and the representatives (`representatives_*`)."""
    horizons, ws = surface_windows(twr, infl, body, include)
    curves = {"swr": {str(float(x)): [] for x, _ in SWR_LEVELS}, "pwr": {str(float(x)): [] for x, _ in SWR_LEVELS}}
    for w in ws:
        for key in ("swr", "pwr"):
            series = getattr(w, key)
            for x, q in SWR_LEVELS:
                rate = float(np.sort(series)[int(len(series) * q // 100)]) if len(series) else np.nan
                curves[key][str(float(x))].append(rate if rate >= 0 else np.nan)
    return {"horizons_years": horizons, "targets": [float(x) for x, _ in SWR_LEVELS],
            "swr_curves": {k.removesuffix(".0"): c for k, c in curves["swr"].items()},
            "pwr_curves": {k.removesuffix(".0"): c for k, c in curves["pwr"].items()},
            "representative_percentiles": REPRESENTATIVE_PERCENTILES,
            "representatives_swr": _representatives(ws, "swr", twr.index),
            "representatives_pwr": _representatives(ws, "pwr", twr.index)}


def withdrawals(twr: pd.Series, infl: pd.Series, rolling_months: int,
                proj: tuple[str, float] | None = None) -> dict:
    v, i = twr.to_numpy(), infl.to_numpy()
    horizons = [(str(y), y, y * TRADING_DAYS) for y in WITHDRAWAL_YEARS] + [("rw", rolling_months / 12, rolling_months * 21)]
    stats_, starts = {}, {}
    for key, years, n in horizons:
        w = Windows(v, i, n, proj)
        stats_[key] = withdrawal_stats(w)
        past = np.nonzero(w.starts + n > len(v) - 1)[0]  # 1st start whose window goes past the end of the history
        pwr = [float(x) if x >= 0 else None for x in w.pwr]
        starts[key] = {
            "years": float(years), "historical_days": len(v) - 1,
            "projected_from": _ts(twr.index[w.starts[past[:1]]])[0] if len(past) else None,
            "rates": [_ts(twr.index[w.starts]), w.swr.tolist(), pwr] if len(w.starts) else [[], [], []],
            "swr_statistics": short_distribution(w.swr),
            "pwr_statistics": short_distribution(w.pwr[w.pwr >= 0]),
        }
    return {"stats": stats_, "start_rates": starts}


def tbill_yields(index: pd.DatetimeIndex) -> np.ndarray:
    """3M rate (% a year, 2 decimals) on each date = CASHX return of that session × 252."""
    c = load(RISK_FREE).set_index("date").value
    return np.round((c / c.shift(1) - 1).reindex(index).to_numpy() * TRADING_DAYS * 100, 2)


def interest_rates(index: pd.DatetimeIndex) -> dict:
    """[dates, 10-year (DGS10), 2-year (DGS2), 3M T-bill] in % a year, 2 decimals. Starts when DGS10 and DGS2 exist;
    a day without a published yield repeats the previous one."""
    ylds = treasury_yields()
    cols = [ylds[c].dropna().reindex(index.union(ylds[c].dropna().index)).ffill().reindex(index) for c in ("DGS10", "DGS2")]
    tb = tbill_yields(index)
    ok = cols[0].notna().to_numpy() & cols[1].notna().to_numpy()
    if not ok.any():
        return {"interest_rate_series": [], "treasury_yield_start": None, "treasury_yield_end": None,
                "treasury_yield_avg": None}
    ten = np.round(cols[0].to_numpy()[ok], 2)
    rows = [_ts(index[ok]), ten.tolist(), np.round(cols[1].to_numpy()[ok], 2).tolist(), tb[ok].tolist()]
    return {"interest_rate_series": rows, "treasury_yield_start": float(ten[0]), "treasury_yield_end": float(ten[-1]),
            "treasury_yield_avg": float(ten.mean())}


def metadata(body: dict, prices: pd.DataFrame, px: pd.DataFrame, tickers: list[str]) -> dict:
    firsts = {t: prices[t].first_valid_index() if t.upper().startswith("B!") else native_start(t) for t in tickers}
    limiting = ""
    if pd.Timestamp(body["start_date"]) < max(firsts.values()):
        limiting = max(firsts, key=lambda t: firsts[t])
    seen = list(dict.fromkeys([t for p in body["backtests"] for t in p["allocation"]] + [body["benchmark_ticker"]]))
    cur = body.get("target_currency", "USD")
    return {
        "target_currency": cur,
        "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": cur, "converted": cur != "USD"}
                           for t in seen],
        "detail_level": "full", "locked_tabs": [], "errors": [], "limiting_ticker": limiting,
        "benchmark_ticker_used": body["benchmark_ticker"], "benchmark_explicit": True,
    }


def income_block(sims: list[dict], ports: list[dict], index: pd.DatetimeIndex, start_val: float, deflator=1) -> dict:
    summaries, daily, cumulative = [], [], []
    for sim, port in zip(sims, ports):
        if sim["income"] is None:
            kind = ("custom bond" if any(t.upper().startswith("B!") for t in port["allocation"])
                    else "custom" if any("?" in t for t in port["allocation"]) else "preset/sim")
            reason = ("Income is not available for glidepath portfolios." if sim.get("glide") else
                      "Income is only available when Total Return is checked for the portfolio."
                      if not port.get("invest_dividends", True)
                      else f"Income is not available because this portfolio contains {kind} tickers.")
            summaries.append({"income_available": False, "unavailable_reason": reason,
                              **{k: None for k in ("total_income", "avg_annual_income", "income_yield_on_start_value",
                                                   "best_year_income", "worst_year_income")}})
            continue
        inc = pd.Series(sim["income"], index=index) / deflator  # with adj_inflation, income in real value
        yearly = inc.groupby(index.year).sum()
        total = float(inc.sum())
        summaries.append({"income_available": True, "unavailable_reason": "", "total_income": total,
                          "avg_annual_income": total / len(yearly), "income_yield_on_start_value": total / start_val * 100,
                          "best_year_income": float(yearly.max()), "worst_year_income": float(yearly.min())})
        daily.append(np.round(inc.to_numpy(), 2).tolist())
        cumulative.append(np.round(inc.cumsum().to_numpy(), 2).tolist())
    if daily:  # there is a row of dates only if some portfolio has income
        daily, cumulative = [_ts(index)] + daily, [_ts(index)] + cumulative
    return {"summaries": summaries, "daily_income": daily, "cumulative_income": cumulative}


def contributions(c: np.ndarray, rp: np.ndarray, twr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Attribution sums, per column of `c` (daily contribution = weight × return): cumulative return (%) over the
    previous day's TWR index, Carino sum (to split the CAGR) and annualized risk (%) by covariance with `rp`."""
    k = np.log1p(rp) / np.where(rp == 0, 1, rp)
    k[rp == 0] = 1
    carino = (c * k[:, None]).sum(0)
    cum = (twr[:, None] * c).sum(0) * 100
    vol = np.array([np.cov(c[:, i], rp, ddof=0)[0, 1] for i in range(c.shape[1])]) / rp.std() * np.sqrt(TRADING_DAYS) * 100
    return cum, carino, vol


def attribution(sim: dict, start_val: float, cagr: float, deflator) -> dict:
    """Attribution per asset. Previous day's weights × the day's return; CAGR split by Carino (log), risk by covariance.
    Cumulative return without cashflow (TWR index); dollar gain with cashflow. With adj_inflation, all in real terms."""
    w = np.asarray(sim.get("twr_weights", sim["weights"]))[:-1]  # base without cashflow
    infl = np.asarray(deflator, dtype=float) if not np.isscalar(deflator) else np.ones(len(w) + 1)
    pi = infl[1:] / infl[:-1]
    r = (1 + sim["asset_rets"][1:]) / pi[:, None] - 1
    c = w * r
    rp = c.sum(1)
    twr = (sim["twr"].to_numpy() / infl)[:-1] / sim["twr"].iloc[0]
    cum, carino, vol = contributions(c, rp, twr)
    wd = np.asarray(sim.get("dollar_weights", sim["weights"]))[:-1]  # real dollar position (with cashflows)
    gain = ((sim["values"].to_numpy() / infl)[:-1, None] * wd * r).sum(0)
    sd = rp.std()
    rows = [{"holding": t, "average_allocation_pct": w[:, i].mean() * 100, "investment_gain_loss": gain[i],
             "cumulative_return_contribution_pct": cum[i],
             "cagr_contribution_pct": carino[i] / carino.sum() * cagr,
             "annualized_volatility_contribution_pct": vol[i],
             "relative_risk_contribution_pct": vol[i] / vol.sum() * 100} for i, t in enumerate(sim["tickers"])]
    return {"available": True, "unavailable_reason": "", "cagr_available": True, "cagr_unavailable_reason": "",
            "risk_available": True, "risk_unavailable_reason": "", "rows": rows,
            "total_investment_gain_loss": gain.sum(), "total_cumulative_return_pct": cum.sum(),
            "total_cagr_pct": cagr, "total_annualized_volatility_pct": sd * np.sqrt(TRADING_DAYS) * 100,
            "total_relative_risk_contribution_pct": vol.sum() / vol.sum() * 100}


def add_curves(prices: pd.DataFrame, curves: dict[str, pd.Series], strict: bool = True) -> pd.DataFrame:
    """Strategy curves (daily values, e.g. a tactical or symphony equity) entered as tickers. With `strict`, each
    curve is checked against the market calendar (the sessions of CASHX) over the span both cover: a session the
    curve lacks or holds as NaN (a gap), a date that is not a session, a non-positive or infinite value, a
    non-date/unsorted/repeated index, or a name already loaded, raise ValueError naming the curve and the date.
    Outside that span the curve is trimmed by the common-dates rule like any ticker (NaN before its first or after
    its last valid date is allowed)."""
    for name, values in curves.items():
        if strict:
            _check_curve(name, values, prices)
        prices[name] = values
    return prices


def _check_curve(name: str, values: pd.Series, prices: pd.DataFrame) -> None:
    if name in prices.columns:
        raise ValueError(f"strategy curve {name!r} has the name of a series already loaded: rename it")
    idx = values.index
    if not isinstance(idx, pd.DatetimeIndex):
        raise ValueError(f"strategy curve {name!r}: the index must be a DatetimeIndex of dates (got {type(idx).__name__})")
    if idx.has_duplicates:
        raise ValueError(f"strategy curve {name!r}: repeated date {idx[idx.duplicated()][0]:%Y-%m-%d}; one value per date")
    if not idx.is_monotonic_increasing:
        raise ValueError(f"strategy curve {name!r}: dates must be in ascending order")
    valid = values.dropna()
    cal = prices[RISK_FREE].dropna().index
    if valid.empty:
        raise ValueError(f"strategy curve {name!r} has no values (empty or all NaN)")
    first, last = max(valid.index[0], cal[0]), min(valid.index[-1], cal[-1])
    off = idx[(idx >= first) & (idx <= last)].difference(cal)
    if len(off):
        raise ValueError(f"strategy curve {name!r}: {off[0]:%Y-%m-%d} is not a market session (CASHX calendar): "
                         "reindex the curve on the assets' sessions")
    span = cal[(cal >= first) & (cal <= last)]
    missing = span.difference(valid.index)
    if len(missing):
        raise ValueError(f"strategy curve {name!r} has no value on {missing[0]:%Y-%m-%d} (a gap between "
                         f"{first:%Y-%m-%d} and {last:%Y-%m-%d}): give it a value on every session, e.g. carry the "
                         "last value over a day without trading")
    inside = valid.loc[first:last]
    bad = inside[~np.isfinite(inside) | (inside <= 0)]
    if len(bad):
        raise ValueError(f"strategy curve {name!r}: {bad.index[0]:%Y-%m-%d} holds {bad.iloc[0]!r}; values must be "
                         "positive and finite")


def market(body: dict, synthetic: dict[str, pd.Series] | None = None,
           strict: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(raw prices, prices aligned on the window): tickers, benchmark, CASHX, INFLATION and price-only series,
    in the requested currency. `strict` checks the `synthetic` curves against the market calendar (`add_curves`);
    the callers that build their own curve on the assets' common dates leave it off."""
    synthetic = synthetic or {}
    ports = body["backtests"]
    tickers = sorted({t for p in ports for t in p["allocation"]} | {body["benchmark_ticker"]})
    # Price-only series: for invest_dividends=false and to compute income (exists for real tickers).
    price_only = sorted({f"{t}{PRICE_SUFFIX}" for t in {t for p in ports for t in p["allocation"]} | {body["benchmark_ticker"]}
                         if has("price", t)})
    extra = [RISK_FREE, "INFLATION"] + price_only
    prices = load_prices([t for t in tickers if t not in synthetic] + extra, (body["start_date"], body["end_date"]))
    prices = add_curves(prices, synthetic, strict)
    cur = body.get("target_currency", "USD")
    if cur != "USD":  # conversion (unhedged): USD value × exchange rate; rate = converted CASHX ÷ CASHX
        fx = (load(f"{RISK_FREE}.{cur}").set_index("date").value / load(RISK_FREE).set_index("date").value).dropna()
        fx = fx.reindex(prices.index).ffill()
        conv = tickers + price_only
        prices[conv] = prices[conv].mul(fx, axis=0)
        # Risk-free and inflation become those of the currency (CASH<currency>, INFL<currency>, native).
        prices[RISK_FREE] = load(f"CASH{cur}").set_index("date").value.reindex(prices.index)
        prices["INFLATION"] = load(f"INFL{cur}").set_index("date").value.reindex(prices.index)
    return prices, align(body, prices[tickers]).join(prices[[c for c in extra if c not in tickers]], how="left").ffill()


@checked
def run(body: dict, synthetic: dict[str, pd.Series] | None = None, sims_override: dict[int, dict] | None = None) -> dict:
    """`synthetic`: precomputed series that enter as tickers (e.g. the Tactical strategy).
    `sims_override`: a ready simulation (same shape as `simulate`) for the portfolio of index i (9Sig)."""
    synthetic = synthetic or {}
    implicit = not body.get("benchmark_ticker")  # "" or absent: SPYSIM is the reference, hidden from the lists
    if implicit:
        body = {**body, "benchmark_ticker": DEFAULT_BENCHMARK}
    raw = body["backtests"]
    ports = [glide_port(raw, p) if p.get("glide") else p for p in raw]  # glidepath: union of the sources' tickers
    body = {**body, "backtests": ports}
    tickers = sorted({t for p in ports for t in p["allocation"]} | {body["benchmark_ticker"]})
    prices, px = market(body, synthetic)
    global _CALENDAR
    _CALENDAR = prices.index
    inflation = px["INFLATION"]

    sims = [(sims_override or {}).get(i) or (None if p.get("glide") else simulate(px, p, body, inflation))
            for i, p in enumerate(ports)]
    for i, p in enumerate(raw):  # glides read the sources already simulated
        if p.get("glide"):
            sims[i] = simulate_glide(px, p, ports, sims, body, inflation)
    bench = simulate(px, {"allocation": {body["benchmark_ticker"]: 100}}, body, inflation)  # gets the same cashflows
    deflator = inflation / inflation.iloc[0] if body.get("adj_inflation") else 1
    rf = (px[RISK_FREE] / deflator).pct_change().to_numpy()[1:]  # with adj_inflation, the risk-free is real too
    series = [s["values"] / deflator for s in sims + [bench]]

    out_stats = []
    for s, sim in zip(series, sims + [bench]):
        st = stats(sim["twr"] / deflator, s.iloc[-1], rf, sim["contributions"])
        st["nom_end_val"] = sim["values"].iloc[-1]
        st["mwrr"] = mwrr(sim, body, deflator, px.index)
        st.update(drawdown_dates(sim["twr"] / deflator))
        st.update(relative_stats(sim["twr"] / deflator, bench["twr"] / deflator, rf, px[RISK_FREE] / deflator))
        port = ports[len(out_stats)] if sim is not bench else {"allocation": {body["benchmark_ticker"]: 100}}
        st["diversification_ratio"] = None if sim.get("glide") else diversification_ratio(px, port, sim["twr"])
        if sim is bench:  # against itself, tracking error ~0 and IR are numerical noise
            del st["tracking_error"], st["information_ratio"]
        out_stats.append(st)

    rebal = [(GLIDE_REBALANCING, {"tickers": [], "events": []}) if s.get("glide") else rebalancing(s, len(px))
             for s in sims + [bench]]
    tbill = tbill_yields(px.index)
    twrs = [s["twr"] / deflator for s in sims + [bench]]
    roll_chart, roll_dist = rolling_block(twrs, px[RISK_FREE] / deflator, body.get("rolling_window", 60) * 21)
    wd = [withdrawals(s["twr"], inflation, body.get("rolling_window", 60), projection(body)) for s in sims + [bench]]
    wd_out = {f"{kind}_stats_{h}": [x["stats"][h][kind] for x in wd]
              for kind in ("sw", "pw", "swr", "pwr") for h in [str(y) for y in WITHDRAWAL_YEARS] + ["rw"]}
    if not roll_chart:  # window shorter than the rolling_window: each metric is returned as [[]]
        roll_chart = {m: [[]] for m in ROLLING_KEYS}
    else:  # rolling swr/pwr = rw windows indexed by their end date
        n = body.get("rolling_window", 60) * 21
        for kind in ("swr", "pwr"):
            rates = [x["start_rates"]["rw"]["rates"][1 if kind == "swr" else 2] for x in wd]
            dates = _ts(px.index[n:])
            roll_dist[kind] = [short_distribution(np.array([y for y in x if y is not None], dtype=float)) for x in rates]
            if kind == "pwr":  # a negative PWR becomes None; an all-None leading stretch leaves the chart
                first = next((j for j in range(len(dates)) if any(r[j] is not None for r in rates)), len(dates))
                dates, rates = dates[first:], [r[first:] for r in rates]
            roll_chart[kind] = [dates] + rates
    res = {
        **metadata(body, prices, px, [t for t in tickers if t not in synthetic]),
        **interest_rates(px.index),
        "tbill_start": float(tbill[0]), "tbill_end": float(tbill[-1]), "tbill_avg": float(np.nanmean(tbill)),
        "start_date": px.index[0].strftime("%Y-%m-%d"),
        "end_date": px.index[-1].strftime("%Y-%m-%d"),
        "charts": {
            "history": [_ts(px.index)] + [s.round(2).tolist() for s in series],
            "drawdown": [_ts(px.index)] + [np.round(drawdown((s["twr"] / deflator).to_numpy()) * 100, 2).tolist()
                                           for s in sims + [bench]],
            "rolling": roll_chart,
            "seasonality": [seasonality(t)[0] for t in twrs],
            "seasonality_years": [seasonality(t)[1] for t in twrs],
        },
        "allocations": [[_ts(px.index)[:s.get("depleted_at")]] + np.round(s["weights"][:s.get("depleted_at")] * 100, 4).T.tolist()
                        for s in sims + [bench]],
        "allocation_labels": [s["tickers"] for s in sims + [bench]],
        "drawdowns": [drawdown_episodes(t) for t in twrs],
        "attribution": {"portfolios": [attribution(glide_attribution_sim(sm) if sm.get("glide") else sm,
                                                   body["start_val"], st["cagr"], deflator)
                                       for sm, st in zip(sims + [bench], out_stats)],
                        "dollar_basis": "CASHFLOW_INCLUSIVE", "return_basis": "CASHFLOW_FREE", "risk_frequency": "DAILY"},
        "income": income_block(sims + [bench], ports + [{"allocation": {body["benchmark_ticker"]: 100}}], px.index,
                               body["start_val"], deflator),
        "rolling_distribution_statistics": roll_dist,
        "holding_period_statistics": [holding_periods(t) for t in twrs],
        "ls_stats": [ls_stats(t) for t in twrs],
        **wd_out,
        "withdrawal_start_rates": [x["start_rates"] for x in wd],
        **({"withdrawal_surface": [withdrawal_surface(sm["twr"], inflation, body) for sm in sims + [bench]]}
           if body.get("withdrawal_surface_include") else {}),
        **matrices(twrs),
        **return_statistics(twrs),
        "weekly_returns": [],  # not computed
        "asset_statistics": asset_statistics(px, ports, bench["twr"] / deflator, deflator, rf, px[RISK_FREE] / deflator),
        # In the per-portfolio lists the benchmark is appended as the last item.
        "stats": out_stats,
        "rebalancing_stats": [r[0] for r in rebal],
        "rebalancing_events": [r[1] for r in rebal],
        **return_tables([s["twr"] / deflator for s in sims + [bench]], series),
        "cashflow_events": [s["cashflows"] for s in sims + [bench]],
        # only glidepaths fill it (Σ_p w_p·a_p,k per ticker, % with 4 decimals, tickers in column order)
        "ticker_allocations": [[_ts(px.index)] + np.round(s["ticker_weights"] * 100, 4).T.tolist() if s.get("glide")
                               else [] for s in sims + [bench]],
    }
    return hide_benchmark(res, ports) if implicit else res


def hide_benchmark(res: dict, ports: list[dict]) -> dict:
    """Implicit benchmark: SPYSIM is computed but not shown. Removes the benchmark from the per-portfolio lists
    (`drop_benchmark`), from `attribution`, `income`, `ticker_allocations` and seasonality, and from `currency_usage`
    if no portfolio uses it. Shared with Portfolio Comparison."""
    n = len(ports)
    res = drop_benchmark(res, n)
    res["benchmark_explicit"] = False
    res["attribution"] = {**res["attribution"], "portfolios": res["attribution"]["portfolios"][:n]}
    inc = res["income"]
    res["income"] = {"summaries": inc["summaries"][:n], "daily_income": inc["daily_income"][:n + 1],
                     "cumulative_income": inc["cumulative_income"][:n + 1]}
    res["ticker_allocations"] = res["ticker_allocations"][:n]
    res["interest_rate_labels"] = ["10Y", "2Y", "3M"]
    for c in ("seasonality", "seasonality_years"):
        res["charts"][c] = res["charts"][c][:n]
    used = {t for p in ports for t in p["allocation"]}
    res["currency_usage"] = [u for u in res["currency_usage"] if u["ticker"] in used]
    return res


def drop_benchmark(res: dict, n: int) -> dict:
    """`run` of `n` portfolios (+ benchmark) without the benchmark in the per-portfolio lists, like the tools that
    compare portfolios (9Sig, Portfolio Comparison). Keeps `charts.history`/`drawdown` with n+1 series (axis + n)."""
    out = {}
    for k, v in res.items():
        if k.endswith(("corrs", "betas")):
            out[k] = [row[:n] for row in v[:n]]
        elif k.endswith("_returns"):
            out[k] = [row[:1 + 2 * n] for row in v]
        elif k == "charts":
            out[k] = {c: ({q: y[:n + 1] for q, y in x.items()} if c == "rolling" and x else
                          (x[:n + 1] if c in ("history", "drawdown") else x)) for c, x in v.items()}
        elif k == "rolling_distribution_statistics":
            out[k] = {c: x[:n] for c, x in v.items()}
        elif isinstance(v, list) and len(v) == n + 1 and k != "currency_usage":
            out[k] = v[:n]
        else:
            out[k] = v
    return out
