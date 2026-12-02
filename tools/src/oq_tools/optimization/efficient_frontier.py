"""Efficient Frontier: non-dominated portfolios between a return objective
and a risk objective.

Deterministic parts: correlations, per-asset points and the metrics of any given portfolio
(daily rebalancing: the index follows R·w + cash), with cash/leverage, SWR and weight limits.
The frontier itself comes from a simple evolutionary search, deterministic per seed; another search method would
find other points on (about) the same curve.


Out of scope (`NotImplementedError`): rebalancing ≠ Daily, bands, `adj_inflation`, currency ≠ USD, withdrawal
projection ≠ NONE and *maximize* objectives as the risk axis.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core import tickers as tk
from oq_tools.core.validate import checked

RETURN = {"Maximize CAGR": "cagr", "Maximize SWR": "swr", "Maximize PWR": "pwr",
          "Maximize Rolling CAGR Tail": "rolling_cagr", "Maximize Rolling Excess CAGR Tail": "rolling_excess_cagr"}
RISK = {"Minimize Ulcer Index": ("ulcer_index", "Ulcer Index"), "Minimize Volatility": ("volatility", "Volatility (%)"),
        "Minimize Max Drawdown": ("max_drawdown", "Max Drawdown (%)"),
        "Minimize Avg Drawdown": ("mean_abs_drawdown", "Avg Drawdown (%)")}

# Thresholds below which a ratio is null (0/0 or nearly so).
MIN_EXCESS_STD = 0.01  # Sharpe: annualized deviation (%) of the excess over CASHX
MIN_DOWNSIDE = 0.05  # Sortino: annualized downside deviation (%)
MIN_DRAWDOWN = 2e-4  # Calmar: |max drawdown| (%)
# Knee of the frontier: among the base points, the one with the highest risk-adjusted ratio of the axis:
# Volatility → Sharpe, Max Drawdown → Calmar, Avg Drawdown → Sortino, Ulcer → UPI.

KNEE_RATIO = {"volatility": "sharpe", "max_drawdown": "calmar", "mean_abs_drawdown": "sortino", "ulcer_index": "upi"}
OVERLAY_GENS, OVERLAY_KIDS = 80, 400  # the search with exposure converges more slowly (40 generations leave 0.06 pp)
OVERLAY_POINTS = 100  # number of cash/leverage points kept


def metrics(twr: np.ndarray, years: float, rf: np.ndarray, api_nulls: bool = False) -> dict:
    """Same statistics as `backtest.stats` over an index already computed. `api_nulls`: returns None where a ratio
    is undefined (portfolio almost all cash, cash against itself)."""
    ret = twr[1:] / twr[:-1] - 1
    cagr = ((twr[-1] / twr[0]) ** (1 / years) - 1) * 100
    dd = bt.drawdown(twr) * 100
    ex = ret - rf
    mean_ex = ex.mean() * bt.TRADING_DAYS * 100
    ulcer = np.sqrt((dd ** 2).mean())
    sd = ex.std() * np.sqrt(bt.TRADING_DAYS) * 100
    down = np.sqrt((np.minimum(ex, 0) ** 2).mean()) * np.sqrt(bt.TRADING_DAYS) * 100
    with np.errstate(divide="ignore", invalid="ignore"):
        sharpe, sortino, calmar, upi = mean_ex / sd, mean_ex / down, cagr / abs(dd.min()), mean_ex / ulcer
    if api_nulls:
        sharpe = sharpe if sd >= MIN_EXCESS_STD else None
        sortino = sortino if down >= MIN_DOWNSIDE else None
        calmar = calmar if abs(dd.min()) >= MIN_DRAWDOWN else None
        upi = upi if abs(mean_ex) > 1e-9 and ulcer > 0 else None  # zero excess (CASHX × CASHX): 1e-17 noise
    return {"cagr": cagr, "swr": None, "pwr": None, "rolling_cagr": None, "rolling_excess_cagr": None,
            "return_value": cagr, "volatility": ret.std() * np.sqrt(bt.TRADING_DAYS) * 100,
            "max_drawdown": dd.min(), "mean_abs_drawdown": np.abs(dd).mean(), "ulcer_index": ulcer,
            "sharpe": sharpe, "sortino": sortino, "calmar": calmar, "upi": upi}


def withdrawal_rate(V: np.ndarray, infl: np.ndarray, years: float, confidence: float, key: str) -> np.ndarray:
    """SWR/PWR (% a year) per column of the index `V` (T+1, n): percentile `100 − confidence` of the rates of the
    windows of `years` years (252 sessions), capped at 100. `infl`: INFLATION series on the same calendar."""
    n = int(years * bt.TRADING_DAYS)
    starts = np.arange(0, max(len(V) - n, 0))
    ends = starts + n
    infl = infl[:, None]
    cs = np.vstack([np.zeros(V.shape[1]), np.cumsum(infl / V, axis=0)])
    real = infl[ends] / infl[starts]
    growth = (V[ends] / V[starts]) / real
    S = (cs[ends + 1] - cs[starts + 1]) / infl[starts] * V[ends] / real
    top = growth / S if key == "swr" else (growth - 1) / S
    return _pick(np.sort(np.minimum(top * 100 * bt.TRADING_DAYS, 100), axis=0), 100 - confidence)


def _pick(sorted_cols: np.ndarray, pct: float, rolling: bool = False) -> np.ndarray:
    """Percentile rules. SWR/PWR: `sort(x)[int(N·pct//100)]` (rule of `backtest.withdrawal_stats`). Rolling
    CAGR: `np.percentile(..., method="lower")`, that is `sort(x)[int((N−1)·pct//100)]`."""

    n = len(sorted_cols)
    if not n:
        return np.full(sorted_cols.shape[1:], np.nan)
    return sorted_cols[int(((n - 1) if rolling else n) * pct // 100)]


class Evaluator:
    def __init__(self, body: dict):
        if body.get("rebalance_freq", "Daily") != "Daily" or body.get("adj_inflation"):
            raise NotImplementedError("frontier: only daily rebalancing, nominal")
        if any(body.get(k) for k in ("absolute_dev", "relative_dev")):
            raise NotImplementedError("frontier: rebalancing bands")
        if body.get("target_currency", "USD") != "USD":
            raise NotImplementedError("frontier: currency other than USD")
        if body.get("withdrawal_projection", "NONE") != "NONE":
            raise NotImplementedError("frontier: withdrawal projection (CAGR/LOOP)")
        for toggle in ("rebalancing_bands_enabled", "weight_limits_enabled"):
            if body.get(toggle) is False:  # form toggle: whether the gated values should then be dropped is undefined
                raise NotImplementedError(f"frontier: {toggle}=False")
        if body.get("risk_objective", "Minimize Ulcer Index") not in RISK:
            raise NotImplementedError(f"frontier: {body['risk_objective']!r} as the risk axis")
        self.body = body
        self.tickers = body["tickers"]
        window = (body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01")
        self.start = window[0]
        self.risk_key, self.risk_label = RISK[body.get("risk_objective", "Minimize Ulcer Index")]
        self.return_objective = body.get("return_objective", "Maximize CAGR")
        self.ret_key = RETURN[self.return_objective]
        extra = [bt.RISK_FREE] + (["INFLATION"] if self.ret_key in ("swr", "pwr") else [])
        prices = bt.load_prices(self.tickers + extra, window)
        px = bt.align({"start_date": window[0], "end_date": window[1]}, prices[self.tickers]) \
            .join(prices[extra], how="left").ffill()
        self.index = px.index
        self.rets = px[self.tickers].pct_change().to_numpy()[1:]
        self.cash = px[bt.RISK_FREE].pct_change().to_numpy()[1:]
        self.cash_index = np.r_[1.0, np.cumprod(1 + self.cash)]
        self.infl = px["INFLATION"].to_numpy() if "INFLATION" in px else None
        self.years = (px.index[-1] - px.index[0]).days / bt.DAYS_PER_YEAR
        # Borrowing (cash < 0): CASHX + spread/252 per session, arithmetic.
        self.spread = (body.get("borrow_spread_pct") or 0) / 100 / bt.TRADING_DAYS
        self.confidence = body.get("withdrawal_confidence") or 99
        self.wyears = body.get("withdrawal_years") or 20
        self.rwindow = round(body.get("rolling_cagr_window_months") or 120) * 21
        self.rpct = body.get("rolling_cagr_percentile") if body.get("rolling_cagr_percentile") is not None else 5
        if self.ret_key.startswith("rolling") and len(self.rets) < self.rwindow:
            raise ValueError(f"history of {len(self.rets)} sessions is shorter than the rolling window of {self.rwindow}")
        self.count = 0

    def returns(self, W: np.ndarray, e: np.ndarray | None = None) -> np.ndarray:
        """Daily return (T, n) of portfolios with weights W (fractions adding up to 1, rows) and exposure e (sum of
        invested weights): `e·R·w + (1−e)·(CASHX + spread if e > 1)`."""
        R = self.rets @ np.atleast_2d(W).T
        if e is None:
            return R
        return R * e + (1 - e) * (self.cash[:, None] + self.spread * (e > 1))

    def index_of(self, W: np.ndarray, e: np.ndarray | None = None) -> np.ndarray:
        R = self.returns(W, e)
        return np.vstack([np.ones(R.shape[1]), np.cumprod(1 + R, axis=0)])

    def twr(self, r: np.ndarray) -> np.ndarray:
        return np.r_[1.0, np.cumprod(1 + r)]

    def _return_value(self, V: np.ndarray, key: str) -> np.ndarray:
        """Return objective per column of V (indices (T+1, n))."""
        if key == "cagr":
            return ((V[-1] / V[0]) ** (1 / self.years) - 1) * 100
        if key in ("swr", "pwr"):
            return withdrawal_rate(V, self.infl, self.wyears, self.confidence, key)
        w = self.rwindow
        cagr = (V[w:] / V[:-w]) ** (bt.TRADING_DAYS / w) - 1
        if key == "rolling_excess_cagr":
            cagr = cagr - ((self.cash_index[w:] / self.cash_index[:-w]) ** (bt.TRADING_DAYS / w) - 1)[:, None]
        return _pick(np.sort(cagr * 100, axis=0), self.rpct, rolling=True)

    def _risk_value(self, V: np.ndarray) -> np.ndarray:
        if self.risk_key == "volatility":
            return (V[1:] / V[:-1] - 1).std(axis=0) * np.sqrt(bt.TRADING_DAYS) * 100
        dd = (V / np.maximum.accumulate(V, axis=0) - 1) * 100
        if self.risk_key == "ulcer_index":
            return np.sqrt((dd ** 2).mean(axis=0))
        if self.risk_key == "mean_abs_drawdown":
            return np.abs(dd).mean(axis=0)
        return -dd.min(axis=0)

    def objectives(self, W: np.ndarray, e: np.ndarray | None = None) -> np.ndarray:
        """(return, risk) for several portfolios at once (W as fractions, rows adding up to 1; e = exposure)."""
        V = self.index_of(W, e)
        self.count += V.shape[1]
        return np.c_[self._return_value(V, self.ret_key), self._risk_value(V)]

    def point(self, w_pct: np.ndarray, cash_pct: float = 0.0) -> dict:
        """Metrics of a portfolio with weights in % (may add up to 100 − cash) and cash in % (negative = borrowing)."""
        w = np.asarray(w_pct) / 100
        ret = self.rets @ w + cash_pct / 100 * (self.cash + (self.spread if cash_pct < 0 else 0))
        twr = self.twr(ret)
        m = metrics(twr, self.years, self.cash, api_nulls=True)
        if self.ret_key != "cagr":
            m[self.ret_key] = m["return_value"] = float(self._return_value(twr[:, None], self.ret_key)[0])
        return {**m, "risk": self._risk(m)}

    def _risk(self, m: dict) -> float:
        return abs(m[self.risk_key])

def _nondominated(obj: np.ndarray) -> np.ndarray:
    """Mask of non-dominated points for (maximize return, minimize risk)."""
    order = np.lexsort((-obj[:, 0], obj[:, 1]))  # increasing risk, decreasing return on a tie
    keep, best = np.zeros(len(obj), bool), -np.inf
    for i in order:
        if obj[i, 0] > best:
            keep[i], best = True, obj[i, 0]
    return keep


def _thin(obj: np.ndarray, n: int) -> np.ndarray:
    """Indices (of points already sorted by risk) equally spaced along the curve, risk and return
    normalized."""
    if len(obj) <= n:
        return np.arange(len(obj))
    z = (obj - obj.min(axis=0)) / np.where(np.ptp(obj, axis=0) > 0, np.ptp(obj, axis=0), 1)
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(z, axis=0).T))]
    return np.unique(np.abs(arc[None, :] - np.linspace(0, arc[-1], n)[:, None]).argmin(axis=1))


def _space(body: dict, k: int):
    """`Space` (limits, max_holdings, minimum if included) only when there is a constraint; without one, normalizing is enough."""
    from oq_tools.optimization.backtest_optimizer import Space
    sp = Space(body, k)
    free = sp.n == k and not sp.m and not (sp.lo > 0).any() and (sp.hi >= 1).all()
    return None if free else sp


def _fix(space, X: np.ndarray) -> np.ndarray:
    if space is not None:
        return np.array([space.project(x) for x in X])
    X = np.clip(X, 0, None)
    X[X.sum(axis=1) <= 0] = 1.0
    return X / X.sum(axis=1, keepdims=True)


def _evolve(ev: Evaluator, space, rng: np.random.Generator, W: np.ndarray, e: np.ndarray | None,
            erange: tuple[float, float] | None, gens: int = 40, kids_n: int = 300, elite_max: int = 400):
    """Elitism over the non-dominated (at most `elite_max`, spaced along the curve): mutation from 5% to 0.05% of the
    weights (and of the exposure, if `erange`). The final 0.05% is what reaches the minimum-risk end of the curve."""
    k = W.shape[1]
    for gen in range(gens):
        obj = np.nan_to_num(ev.objectives(W, e), nan=-1e9)
        keep = np.flatnonzero(_nondominated(obj))
        keep = keep[np.argsort(obj[keep, 1])]
        keep = keep[_thin(obj[keep], elite_max)]
        W, e = W[keep], None if e is None else e[keep]
        scale = 0.05 * (0.0005 / 0.05) ** (gen / max(gens - 1, 1))
        pick = rng.integers(len(W), size=kids_n)
        kidW = _fix(space, W[pick] + rng.normal(0, scale, (kids_n, k)))
        W = np.vstack([W, kidW])
        if e is not None:
            kide = np.clip(e[pick] + rng.normal(0, 2 * scale, kids_n), *erange)
            e = np.r_[e, kide]
    obj = np.nan_to_num(ev.objectives(W, e), nan=-1e9)
    keep = _nondominated(obj)
    W, obj = W[keep], obj[keep]
    e = None if e is None else e[keep]
    order = np.argsort(obj[:, 1])
    return W[order], (None if e is None else e[order]), obj[order]


def frontier(ev: Evaluator, body: dict, rng: np.random.Generator) -> tuple[np.ndarray, tuple | None]:
    """(weights of the base frontier, (weights, exposure) of the cash/leverage overlay or None).

    Base: Dirichlet samples + vertices projected onto the limits, then mutations around the non-dominated.
    Overlay (only with `include_cash_overlay`): a second search over (weights, exposure e), with e in [0, 1]
    or [0, max_leverage] if `allow_leverage`; without the overlay, leverage alone adds no points."""
    k = len(ev.tickers)
    space = _space(body, k)
    W0 = _fix(space, np.vstack([np.eye(k), rng.dirichlet(np.ones(k) * 0.5, 400)]))
    W, _, obj = _evolve(ev, space, rng, W0, None, None)
    n = body.get("n_points") or 80
    base = W[_thin(obj, n)]
    if not body.get("include_cash_overlay"):
        return base, None
    top = float(body.get("max_leverage") or 1.0) if body.get("allow_leverage") else 1.0
    seeds = np.vstack([W, _fix(space, rng.dirichlet(np.ones(k) * 0.5, 200))])
    e0 = rng.uniform(0, top, len(seeds))
    oW, oe, oobj = _evolve(ev, space, rng, seeds, e0, (0.0, top), gens=OVERLAY_GENS, kids_n=OVERLAY_KIDS)
    far = np.abs(oe - 1) > 1e-6
    oW, oe, oobj = oW[far], oe[far], oobj[far]
    sel = _thin(oobj, OVERLAY_POINTS)
    return base, (oW[sel], oe[sel])


def _asset(ev: Evaluator, i: int) -> dict:
    cash = i == len(ev.tickers)
    r = ev.cash if cash else ev.rets[:, i]
    m = metrics(ev.twr(r), ev.years, ev.cash, api_nulls=True)
    if not cash and ev.ret_key != "cagr":  # cash has no SWR/PWR/rolling: return_value stays at the CAGR
        m[ev.ret_key] = m["return_value"] = float(ev._return_value(ev.twr(r)[:, None], ev.ret_key)[0])
    return {"ticker": bt.RISK_FREE if cash else ev.tickers[i], **m, "risk": ev._risk(m)}


@checked
def run(body: dict) -> dict:
    ev = Evaluator(body)
    rng = np.random.default_rng(body.get("seed") or 0)
    base, over = frontier(ev, body, rng)
    points = [{"weights": (w * 100).tolist(), "cash_weight": 0.0, **ev.point(w * 100)} for w in base]
    if over is not None:
        points += [{"weights": (w * e * 100).tolist(), "cash_weight": (1 - e) * 100,
                    **ev.point(w * e * 100, (1 - e) * 100)} for w, e in zip(*over)]
    points.sort(key=lambda p: p["risk"])
    plain = [i for i, p in enumerate(points) if p["cash_weight"] == 0]  # the ratios only look at the base frontier
    k = len(ev.tickers)
    firsts = {t: tk.native_start(t) for t in ev.tickers}
    limiting = max(firsts, key=lambda t: firsts[t]) if pd.Timestamp(ev.start) < max(firsts.values()) else ""
    cur = body.get("target_currency", "USD")
    return {"target_currency": cur,
            "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": cur, "converted": False}
                               for t in ev.tickers],
            "cash_ticker": bt.RISK_FREE, "tickers": ev.tickers, "corr_names": ev.tickers,
            "corrs": np.corrcoef(ev.rets.T).tolist(),
            "effective_start_date": ev.index[0].strftime("%Y-%m-%d"),
            "effective_end_date": ev.index[-1].strftime("%Y-%m-%d"), "limiting_ticker": limiting,
            "return_objective": ev.return_objective, "risk_objective": body.get("risk_objective", "Minimize Ulcer Index"),
            "solver": body.get("solver", "NSGA2"), "allow_leverage": bool(body.get("allow_leverage")),
            "borrow_spread_pct": body.get("borrow_spread_pct", 0.5), "max_leverage": body.get("max_leverage", 2.0),
            "risk_axis_label": ev.risk_label, "return_axis_label": _return_label(ev),
            "points": points, "asset_points": [_asset(ev, i) for i in range(k + 1)],
            "min_risk_index": min(plain, key=lambda i: points[i]["risk"]),
            "max_return_index": max(plain, key=lambda i: points[i]["return_value"]), "knee_index": _knee(points, plain, ev),
            "evaluations": ev.count, "backtest_evaluations": ev.count, "used_fast_evaluator": ev.ret_key == "cagr",
            "cache_lookups": ev.count, "cache_hits": 0, "cache_misses": ev.count, "cache_hit_rate": 0.0,
            "cache_entries": ev.count, "errors": []}


def _knee(points: list[dict], plain: list[int], ev: Evaluator) -> int | None:
    key = KNEE_RATIO[ev.risk_key]
    ok = [i for i in plain if points[i][key] is not None and np.isfinite(points[i][key])]
    return max(ok, key=lambda i: points[i][key]) if ok else None


def _return_label(ev: Evaluator) -> str:
    if ev.ret_key in ("swr", "pwr"):
        return f"{round(ev.confidence)}% {ev.ret_key.upper()} ({round(ev.wyears)}y)"
    if ev.ret_key == "cagr":
        return "CAGR (%)"
    return rolling_label(ev.body.get("rolling_cagr_window_months"), ev.rpct, ev.ret_key == "rolling_excess_cagr")


def rolling_label(months, pct, excess: bool) -> str:
    """Label of the rolling CAGR axis."""
    r = max(1, round(months or 120)) / 12
    years = f"{round(r)}y" if abs(r - round(r)) < 1e-9 else f"{round(r, 2):g}y"
    name = "Min" if pct <= 0 else "1st" if pct == 1 else f"{pct:g}th" if pct in (5, 10, 25) else "5th"
    return f"{name} Rolling {years}{' Excess CAGR' if excess else '-CAGR'}"
