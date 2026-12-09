"""Symphony: a Composer strategy tree (the JSON of a symphony) evaluated to daily target weights, traded by the
share-based simulator (`core/sim.py`) and reported by the backtester.

Ported from the legacy backtester (tactical-backtester, `tbt/composer.py`).

Tree:
- nodes: `root`, `group`, `wt-cash-equal` (equal weights), `wt-cash-specified` (a `weight` {num, den} on each child),
  `wt-inverse-vol` (weights proportional to 1 / the standard deviation of each child's daily returns over
  `window-days`, 20 by default), `if` / `if-child` (the first true condition wins; `is-else-condition?` takes the
  rest), `filter` (ranks the children by `sort-by-fn` over `sort-by-fn-params.window` or `sort-by-window-days`,
  `select-fn` top or bottom, and keeps `select-n` of them at equal weight) and `asset`. A child of `filter` or
  `wt-inverse-vol` that is not an asset is scored on its synthetic curve: its own weights, held from one session to
  the next;
- a condition is `lhs-fn`(`lhs-val`) `comparator` `rhs-fn`(`rhs-val`), or a fixed number on the right with
  `rhs-fixed-value?`; comparators gt, gte, lt, lte, eq; windows in `<side>-window-days` or `<side>-fn-params.window`.
  An indicator that is not defined yet makes its condition false;
- functions, on the adjusted close: current-price, moving-average-price, exponential-moving-average-price,
  relative-strength-index (Wilder; 100 without a down move), cumulative-return (%), moving-average-return (%),
  standard-deviation-return (%), standard-deviation-price and max-drawdown (%, the deepest drop inside the window);
- `rebalance` of the root: daily; weekly, monthly, quarterly or yearly (the weights are recomputed on the first
  session of each period and held until the next one); none, with `rebalance-corridor-width` as a band
  (`sim_kwargs`);
- `net-exposure`, an open-quant node the catalog does not have: `exposure` {ticker: beta}, `long` and `short`
  {ticker, exposure} and two children, a source and a rest. B = sum of beta x the source's weight; B >= 0 holds
  B / the long exposure of the long ticker, B < 0 holds B / the short exposure of the short ticker, and the rest of
  the portfolio (the source's tickers outside the map included) goes to the second child. A blend of strategies
  thus holds its net exposure with the fewest leveraged ETFs. A position above 100% raises: margin is not modeled;
- the catalog's ticker spellings (`EQUITIES::BIL//USD`, `BRK/B`) are normalized; the caller's tree is not changed.

Sessions are those where every ticker of the tree has a price. Each indicator of a ticker uses that ticker's whole
history, so a ticker that starts earlier is warmed up when the others begin; a synthetic curve starts on the first
common session.

Tool (`run`):
- prices are each ticker's adjusted close at the level of its latest raw close (`prices`);
- the strategy starts on the latest of `start_date` and the first session where every ticker has a price and every
  condition and score is defined;
- `execution`: "close" (the Composer model, the default) trades at the close of the decision day; "next_open" at the
  next session's open, which is the close times the open/close ratio of that day's bar, or the previous close for a
  ticker without bars;
- `min_change` (p.p.): a smaller change of the target does not trade (by default, the symphony's rule: `sim_kwargs`);
  `trading_cost` (%); `tax_rate` (%, the Brazilian yearly tax; 0 = none) and `tax_carry_loss`;
- response: the backtester's report of the strategy (and of the strategy after tax, with a tax rate), plus
  `ticker_allocations` (the target decided at each close), `taxes`, `liquidation_value` and `cagr_liquidated`
  (everything sold at the last close, after the tax), `trade_days_per_year` and `strategy_start_date`.

The perturbation of windows and thresholds, branch ablation and synthetic markets are in
`oq_tools.tactical.symphony_robust`. Left out until a study needs them: the download of symphonies from the catalog and
the text description of a tree.
"""

from __future__ import annotations

import copy

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core import market
from oq_tools.core.sim import EXECUTIONS, simulate
from oq_tools.core.tickers import series as ticker_series
from oq_tools.core.validate import checked, reject_unsupported

COMPARATORS = {"gt": lambda a, b: a > b, "gte": lambda a, b: a >= b, "lt": lambda a, b: a < b,
               "lte": lambda a, b: a <= b, "eq": lambda a, b: a == b}
PERIODS = {"weekly": "W", "monthly": "M", "quarterly": "Q", "yearly": "Y"}
REBALANCES = (None, "daily", "none", *PERIODS)
GROSS, NET = "__symphony__", "__symphony_after_tax__"
UNSUPPORTED = {"cashflow": 0, "cashflow_legs": [], "one_time_cashflows": [], "target_currency": "USD"}


def _rsi(s: pd.Series, n: int) -> pd.Series:
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return (100 - 100 / (1 + up / dn)).where(dn != 0, 100.0).where(up.notna())


def _max_drawdown(s: pd.Series, n: int) -> pd.Series:
    # sliding windows: up to 30x faster than rolling.apply on short windows, same result
    x = s.to_numpy(float)
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        w = np.lib.stride_tricks.sliding_window_view(x, n)
        out[n - 1:] = (1 - w / np.maximum.accumulate(w, axis=1)).max(axis=1)
    return pd.Series(out, s.index) * 100


FUNCTIONS = {
    "moving-average-price": lambda s, n: s.rolling(n, min_periods=n).mean(),
    "exponential-moving-average-price": lambda s, n: s.ewm(span=n, adjust=False, min_periods=n).mean(),
    "relative-strength-index": _rsi,
    "cumulative-return": lambda s, n: (s / s.shift(n) - 1) * 100,
    "moving-average-return": lambda s, n: s.pct_change().rolling(n).mean() * 100,
    "standard-deviation-return": lambda s, n: s.pct_change().rolling(n).std() * 100,
    "standard-deviation-price": lambda s, n: s.rolling(n).std(),
    "max-drawdown": _max_drawdown,
}


def _whole(v) -> int:
    """`v` as a whole number (the catalog writes some as text), or 0 when it is not one."""
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def fn(name: str, s: pd.Series, n) -> pd.Series:
    """Composer function `name` over the series `s`, with a window of `n` sessions."""
    if name == "current-price":
        return s
    if name not in FUNCTIONS:
        raise NotImplementedError(f"Composer function not supported: {name}")
    if _whole(n) < 1:
        raise ValueError(f"{name} needs a window of at least 1 session: got {n!r}")
    return FUNCTIONS[name](s, _whole(n))


def _window(node: dict, prefix: str):
    """Window of a function (the field varies between catalog versions)."""
    for key in (f"{prefix}-window-days", f"{prefix}-fn-params"):
        v = node.get(key)
        if isinstance(v, dict):
            v = v.get("window")
        if v not in (None, ""):
            return v
    return None


def _weight(k: dict) -> float:
    w = k.get("weight")
    try:
        return float(w["num"]) / float(w["den"])
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        raise ValueError(f"wt-cash-specified: each child needs a weight {{num, den}} with den other than 0: "
                         f"got {w!r}") from None


def _period_starts(index: pd.DatetimeIndex, freq: str) -> np.ndarray:
    per = pd.Series(index.to_period(freq), index=index)
    return (per != per.shift()).to_numpy()


def norm_ticker(t: str) -> str:
    """Ticker as the market database names it: 'EQUITIES::BIL//USD' -> 'BIL'; 'BRK/B' -> 'BRK-B'."""
    if "::" in t:
        t = t.split("::", 1)[1]
    return t.removesuffix("//USD").replace("/", "-")


def _ticker(t) -> str:
    if not isinstance(t, str) or not t:
        raise ValueError(f"a ticker must be a non-empty text: got {t!r}")
    return norm_ticker(t)


NET_SHAPE = ("net-exposure needs `exposure` {ticker: beta}, `long` and `short` {ticker, exposure}, the long exposure "
             "above 0 and the short one below 0, and two children: the source and the tree that takes the rest")


def _norm_net(n: dict) -> None:
    kids, exposure, long, short = n.get("children") or [], n.get("exposure"), n.get("long"), n.get("short")
    if len(kids) != 2 or not isinstance(exposure, dict) or not exposure or not isinstance(long, dict) \
            or not isinstance(short, dict):
        raise ValueError(NET_SHAPE)
    try:
        n["exposure"] = {_ticker(t): float(b) for t, b in exposure.items()}
        n["long"] = {"ticker": _ticker(long.get("ticker")), "exposure": float(long.get("exposure"))}
        n["short"] = {"ticker": _ticker(short.get("ticker")), "exposure": float(short.get("exposure"))}
    except (TypeError, ValueError):
        raise ValueError(NET_SHAPE) from None
    if not n["long"]["exposure"] > 0 > n["short"]["exposure"]:
        raise ValueError(NET_SHAPE)


def _norm_tree(n) -> None:
    if not isinstance(n, dict):
        raise ValueError(f"a tree node must be an object with a step: got {n!r}")
    if n.get("step") == "asset":
        n["ticker"] = _ticker(n.get("ticker"))
    if n.get("step") == "if-child" and not n.get("is-else-condition?"):
        n["lhs-val"] = _ticker(n.get("lhs-val"))
        if not n.get("rhs-fixed-value?"):
            n["rhs-val"] = _ticker(n.get("rhs-val"))
    if n.get("step") == "net-exposure":
        _norm_net(n)
    for c in n.get("children") or []:
        _norm_tree(c)


class Symphony:
    def __init__(self, tree: dict):
        self.tree = copy.deepcopy(tree)  # the catalog uses three ticker spellings; the copy is normalized
        _norm_tree(self.tree)
        if self.tree.get("rebalance") not in REBALANCES:
            raise NotImplementedError(f"rebalance not supported: {self.tree.get('rebalance')!r} (daily, weekly, "
                                      f"monthly, quarterly, yearly or none)")
        self.ready: pd.Series | None = None  # after `weights`: sessions where every condition and score is defined

    def tickers(self) -> set[str]:
        out = set()

        def walk(n):
            if n.get("step") == "asset":
                out.add(n["ticker"])
            if n.get("step") == "if-child" and not n.get("is-else-condition?"):
                out.add(n["lhs-val"])
                if not n.get("rhs-fixed-value?"):
                    out.add(n["rhs-val"])
            if n.get("step") == "net-exposure":
                out.update((n["long"]["ticker"], n["short"]["ticker"]))
            for c in n.get("children") or []:
                walk(c)

        walk(self.tree)
        return out

    # ------------------------------------------------------------ evaluation
    def weights(self, prices: pd.DataFrame) -> pd.DataFrame:
        """Target weights (sessions x tickers) decided at each session's close. `prices`: adjusted closes, one
        column per ticker of the tree, each with its whole history."""
        tickers = sorted(self.tickers())
        missing = set(tickers) - set(prices.columns)
        if missing:
            raise KeyError(f"missing prices for {sorted(missing)}")
        self.prices, self.index, self._cache, self._inputs = prices, prices[tickers].dropna().index, {}, {}
        w = self._eval(self.tree).fillna(0.0)
        self.ready = (pd.concat(self._inputs.values(), axis=1).notna().all(axis=1) if self._inputs
                      else pd.Series(True, index=self.index))
        freq = PERIODS.get(self.tree.get("rebalance"))
        if freq:  # periodic symphonies only recompute on the 1st session of each period
            w = w[_period_starts(w.index, freq)].reindex(w.index).ffill().fillna(0.0)
        return w

    def _series(self, name, ticker, window) -> pd.Series:
        key = (name, ticker, window)
        if key not in self._cache:
            self._cache[key] = self._inputs[key] = fn(name, self.prices[ticker].dropna(), window).reindex(self.index)
        return self._cache[key]

    def _cond(self, n) -> pd.Series:
        op = COMPARATORS.get(n.get("comparator"))
        if op is None:
            raise NotImplementedError(f"Composer comparator not supported: {n.get('comparator')!r}")
        lhs = self._series(n.get("lhs-fn"), n["lhs-val"], _window(n, "lhs"))
        if n.get("rhs-fixed-value?"):
            try:
                rhs = float(n.get("rhs-val"))
            except (TypeError, ValueError):
                raise ValueError(f"if-child: rhs-val must be a number with rhs-fixed-value?: "
                                 f"got {n.get('rhs-val')!r}") from None
        else:
            rhs = self._series(n.get("rhs-fn"), n["rhs-val"], _window(n, "rhs"))
        return op(lhs, rhs).fillna(False)

    def _zero(self) -> pd.DataFrame:
        return pd.DataFrame(index=self.index, dtype=float)

    def _equal(self, kids) -> pd.DataFrame:
        out = self._zero()
        for k in kids:
            out = out.add(self._eval(k) / len(kids), fill_value=0.0)
        return out

    def _eval(self, n) -> pd.DataFrame:
        step, kids = n.get("step"), n.get("children") or []
        if step == "asset":
            return pd.DataFrame({n["ticker"]: 1.0}, index=self.index)
        if step in ("root", "group", "wt-cash-equal", "if-child"):
            return self._equal(kids)
        if step == "wt-cash-specified":
            out = self._zero()
            for k in kids:
                out = out.add(self._eval(k) * _weight(k), fill_value=0.0)
            return out
        if step == "if":
            out, remaining = self._zero(), pd.Series(True, index=self.index)
            for ch in kids:
                take = remaining if ch.get("is-else-condition?") else remaining & self._cond(ch)
                out = out.add(self._eval(ch).mul(take.astype(float), axis=0), fill_value=0.0)
                remaining = remaining & ~take
            return out
        if step == "filter":
            select = _whole(n.get("select-n"))
            if select < 1:
                raise ValueError(f"filter: select-n must be a whole number of at least 1: got {n.get('select-n')!r}")
            if n.get("select-fn") not in ("top", "bottom"):
                raise NotImplementedError(f"filter: select-fn not supported: {n.get('select-fn')!r} (top or bottom)")
            win = (n.get("sort-by-fn-params") or {}).get("window") or n.get("sort-by-window-days")
            vals = pd.DataFrame({i: self._kid_series(k, n.get("sort-by-fn"), win) for i, k in enumerate(kids)})
            rank = vals.rank(axis=1, ascending=n.get("select-fn") == "bottom", method="first")
            chosen = ((rank <= select) & vals.notna()).astype(float)
            chosen = chosen.div(chosen.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
            out = self._zero()
            for i, k in enumerate(kids):
                out = out.add(self._kid_weights(k).mul(chosen[i], axis=0), fill_value=0.0)
            return out
        if step == "wt-inverse-vol":
            win = n.get("window-days") or 20
            inv = pd.DataFrame({i: 1 / self._kid_series(k, "standard-deviation-return", win)
                                for i, k in enumerate(kids)}).replace([np.inf, -np.inf], np.nan)
            wk = inv.div(inv.sum(axis=1), axis=0).fillna(0.0)
            out = self._zero()
            for i, k in enumerate(kids):
                out = out.add(self._kid_weights(k).mul(wk[i], axis=0), fill_value=0.0)
            return out
        if step == "net-exposure":
            src = self._eval(kids[0])
            b = sum((src[t] * x for t, x in n["exposure"].items() if t in src), pd.Series(0.0, index=self.index))
            longs = b.clip(lower=0) / n["long"]["exposure"]
            shorts = b.clip(upper=0) / n["short"]["exposure"]
            position = longs + shorts
            over = position[position > 1 + 1e-9]
            if len(over):
                raise ValueError(f"net-exposure: the position would be {over.iloc[0]:.1%} of the portfolio on "
                                 f"{over.index[0]:%Y-%m-%d}, and margin is not modeled")
            out = pd.DataFrame({n["long"]["ticker"]: longs, n["short"]["ticker"]: shorts})
            return out.add(self._eval(kids[1]).mul(1 - position, axis=0), fill_value=0.0)
        raise NotImplementedError(f"Composer node not supported: {step}")

    # ---- children of filter / inverse-vol: an asset, or a group scored on its synthetic curve
    def _kid_weights(self, k) -> pd.DataFrame:
        key = ("w", id(k))
        if key not in self._cache:
            self._cache[key] = self._eval(k)
        return self._cache[key]

    def _kid_series(self, k, name, window) -> pd.Series:
        if k.get("step") == "asset":
            return self._series(name, k["ticker"], window)
        w = self._kid_weights(k)  # a group's synthetic curve: its own weights, held from one session to the next
        r = self.prices[list(w.columns)].reindex(self.index).pct_change().fillna(0.0)
        out = fn(name, (1 + (w.shift(1).fillna(0.0) * r).sum(axis=1)).cumprod(), window)
        self._inputs[("group", id(k), name, window)] = out
        return out

    # ------------------------------------------------------------ rebalancing rule
    def corridor(self) -> float | None:
        """Band of `rebalance: none` (rebalance-corridor-width), or None."""
        c = self.tree.get("rebalance-corridor-width")
        return float(c) if self.tree.get("rebalance") == "none" and c not in (None, "", 0) else None

    def schedule(self, index: pd.DatetimeIndex) -> pd.DatetimeIndex | None:
        """Rebalance days of a periodic symphony (1st session of each period), or None."""
        freq = PERIODS.get(self.tree.get("rebalance"))
        return index[_period_starts(index, freq)] if freq else None

    def sim_kwargs(self, exec: str, index: pd.DatetimeIndex | None = None) -> dict:
        """Arguments of `core.sim.simulate` that reproduce the symphony's rebalancing rule.

        - `none` with a band: trades only when some held weight drifts from the target by more than the band (never
          just because the target moved a little), in both execution modes;
        - periodic: trades on the 1st session of each period, even with an unchanged target;
        - daily: at the close, a 1% band (as good as trading every day); at the next open (manual trading), only
          when the target moves by more than the simulator's `min_change`, so the portfolio does not churn."""
        cor = self.corridor()
        if cor is not None:
            return {"rebalance": "threshold", "threshold": cor, "min_change": 10.0}
        if index is not None and self.schedule(index) is not None:
            return {"rebalance": "on_change", "min_change": 1e-9, "schedule": self.schedule(index)}
        if exec == "close":
            return {"rebalance": "threshold", "threshold": 0.01, "min_change": 1e-9}
        return {"rebalance": "on_change"}


# ---------------------------------------------------------------- tool
def prices(tickers: list[str]) -> pd.DataFrame:
    """Each ticker's whole history at the level of its latest raw close (the catalog's adjusted close), so that a
    condition may compare one ticker's price with another's or with a number. A ticker without daily bars keeps the
    scale of its series."""
    out = {}
    for t in tickers:
        s = ticker_series(t)
        try:
            c = market.daily_bars(t).c.reindex(s.index).dropna()
            factor = c.iloc[-1] / s[c.index[-1]]
        except (ValueError, IndexError):  # no bars, or none on a session of the series
            factor = 1.0
        out[t] = s * factor
    return pd.concat(out, axis=1, sort=True)


def opens(closes: pd.DataFrame) -> pd.DataFrame:
    """Open of each session: the close times the open/close ratio of that day's bar; without a bar, the previous
    close (a close-only series trades as if at the last close)."""
    out = {}
    for t in closes:
        ratio = market.open_ratio(t)
        o = closes[t] * ratio.reindex(closes.index) if ratio is not None else pd.Series(np.nan, closes.index)
        out[t] = o.fillna(closes[t].shift(1))
    return pd.DataFrame(out, index=closes.index)


def _fraction(body: dict, key: str, default: float | None = None) -> float | None:
    """`body[key]`, a percentage from 0 to below 100, as a fraction."""
    v = body.get(key, default)
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v < 100:
        raise ValueError(f"$.{key} must be a percentage from 0 to below 100: got {v!r}")
    return v / 100


@checked(required=("tree",))
def run(body: dict) -> dict:
    reject_unsupported("symphony", body, UNSUPPORTED)
    execution = body.get("execution", "close")
    if execution not in EXECUTIONS:
        raise ValueError(f"$.execution must be one of {EXECUTIONS}: got {execution!r}")
    min_change, cost, tax = (_fraction(body, "min_change"), _fraction(body, "trading_cost", 0),
                             _fraction(body, "tax_rate", 0))
    sym = Symphony(body["tree"])
    tickers = sorted(sym.tickers())
    if not tickers:
        raise ValueError("$.tree holds no asset")
    closes = prices(tickers)
    W = sym.weights(closes)
    ready = W.index[sym.ready.to_numpy()]
    if not len(ready):
        raise ValueError("$.tree: no session where every condition and score is defined")
    px = bt.align({"start_date": body.get("start_date") or "1800-01-01",
                   "end_date": body.get("end_date") or "2100-01-01"}, closes.loc[ready[0]:])
    idx, start_val = px.index, body.get("start_val", 10_000)
    kw = sym.sim_kwargs(execution, idx)
    if min_change is not None:
        kw["min_change"] = min_change
    res = simulate(W.loc[idx], opens(closes.loc[W.index]).loc[idx], px, exec=execution, cost=cost, tax_rate=tax,
                   carry_loss=bool(body.get("tax_carry_loss")), initial=start_val, **kw)

    name = body.get("name") or "Symphony"
    curves = {GROSS: res.gross.equity, **({NET: res.net.equity} if tax else {})}
    names = [name, f"{name} after tax"][:len(curves)]
    out = bt.run({"start_date": f"{idx[0]:%Y-%m-%d}", "end_date": f"{idx[-1]:%Y-%m-%d}", "start_val": start_val,
                  "adj_inflation": body.get("adj_inflation", False), "rolling_window": body.get("rolling_window", 60),
                  "cashflow": 0, "benchmark_ticker": body.get("benchmark_ticker") or "",
                  "backtests": [{"name": n, "allocation": {k: 100}, "rebalance_freq": "None"}
                                for n, k in zip(names, curves)]}, synthetic=curves)
    for st, n in zip(out["stats"], names):
        st["name"] = n
    years = (idx[-1] - idx[0]).days / bt.DAYS_PER_YEAR
    held = [t for t in sorted(W.columns) if W.loc[idx, t].any()]
    liq = float(res.net.liquidation_after_tax)
    return {**out, "strategy_start_date": f"{idx[0]:%Y-%m-%d}",
            "ticker_allocations": [bt._ts(idx)] + [(W.loc[idx, t] * 100).tolist() for t in held],
            "ticker_allocation_labels": held,
            "taxes": [{"year": int(r.year), "realized": float(r.realized), "tax": float(r.tax),
                       "pending": bool(r.pending)} for r in res.net.taxes.itertuples()],
            "liquidation_value": liq,
            "cagr_liquidated": ((liq / start_val) ** (1 / years) - 1) * 100,
            "trade_days_per_year": res.net.trade_days / years}
