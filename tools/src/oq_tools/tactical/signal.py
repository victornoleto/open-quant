"""Signal Analyzer: relation between a signal (X axis) and a future metric (Y axis).

Rules:
- the signal is an expression `left [op right]` of daily components (Price, SMA, RSI, Volatility) over the total
  return;
- sampled dates: period end of the frequency (`signal_freq`, offset `signal_offset`) inside
  [base day, end_date]; the last session of the cut never closes a period, except in Daily; Daily samples every session;
- the future metric uses the whole series (may go past end_date): RETURN = v[t+h]/v[t] − 1, CAGR = (1+R)^(252/h) − 1,
  MEAN_ABS_RETURN = mean of |r| over the next h, VOLATILITY = standard deviation (ddof 0) of the h returns × √252
  (h=1: |r|·√252), all in %;
- rows with valid X and Y stay; POLY is least squares and `fit` has 100 points between the lowest and highest X;
  REGRESSOGRAM is a mean per bin (UNIFORM, QUINTILE or CUSTOM) and `fit` is the steps;
- `splits` > 1: contiguous slices of equal size (the first ones take the remainder), each with its own fit; in the
  regressogram the edges are the inner ones of the overall analysis, with the segment's own min and max at the ends.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core.validate import reject_unsupported
from oq_tools.core.backtest import PERIOD_KEYS, _ts
from oq_tools.core.tickers import series as ticker_series
from oq_tools.core.validate import checked


def component(c: dict) -> pd.Series:
    """Daily series of one signal component."""
    kind = c["type"]
    if kind == "Value":
        return None  # constant: handled in expression()
    v = ticker_series(c["ticker"])
    if kind == "Price":
        out = v
    elif kind == "SMA":
        out = v.rolling(int(c["lookback"])).mean()
    elif kind == "RSI":
        out = rsi(v, int(c["lookback"]))
    elif kind == "Volatility":  # population standard deviation of daily returns over the lookback × √252, in %
        out = v.pct_change().rolling(int(c["lookback"])).std(ddof=0) * np.sqrt(252) * 100
    else:
        raise NotImplementedError(f"signal component not supported yet: {kind}")
    if c.get("delay"):
        out = out.shift(int(c["delay"]))
    return out


def rsi(v: pd.Series, n: int) -> pd.Series:
    """Wilder's RSI (exponential moving average with alpha 1/n)."""
    d = v.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    down = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / down)


OPS = {"DIV": lambda a, b: a / b, "SUB": lambda a, b: a - b, "ADD": lambda a, b: a + b, "MUL": lambda a, b: a * b}


def expression(e: dict) -> pd.Series:
    reject_unsupported(f"signal {e.get('name', '')!r}", e, {"use_total_return": True})
    left = component(e["left"])
    if not e.get("op"):
        return left
    right = component(e["right"]) if e["right"]["type"] != "Value" else float(e["right"]["value"])
    return OPS[e["op"]](left, right)


def forward(f: dict) -> pd.Series:
    v = ticker_series(f["ticker"])
    h = int(f["horizon_days"])
    if f["metric"] == "RETURN":
        return (v.shift(-h) / v - 1) * 100
    if f["metric"] == "CAGR":  # return of the h sessions annualized by 252/h
        return ((v.shift(-h) / v) ** (252 / h) - 1) * 100
    r = v.pct_change()
    fwd = lambda s_: s_.rolling(h).mean().shift(-h)  # mean of the next h returns (t+1..t+h)
    if f["metric"] == "VOLATILITY":  # h=1: |r|·√252; h>1: standard deviation (ddof 0) of the next h returns × √252
        if h == 1:
            return r.abs().shift(-1) * np.sqrt(252) * 100
        return r.rolling(h).std(ddof=0).shift(-h) * np.sqrt(252) * 100
    if f["metric"] == "WIN_RATE":
        return fwd((r > 0).astype(float).where(r.notna())) * 100
    if f["metric"] == "MEAN_ABS_RETURN":
        return fwd(r.abs()) * 100
    raise NotImplementedError(f"future metric not supported yet: {f['metric']}")


FORWARD_LABELS = {"RETURN": "return", "CAGR": "CAGR", "VOLATILITY": "volatility", "WIN_RATE": "win rate",
                  "MEAN_ABS_RETURN": "mean abs return"}


def forward_name(f: dict) -> str:
    """The given name, or a generated one: `SPYSIM next 21-days return` (singular with 1 day)."""
    if f.get("name"):
        return f["name"]
    h = int(f["horizon_days"])
    return f"{f['ticker']} next {h}-day{'' if h == 1 else 's'} {FORWARD_LABELS[f['metric']]}"


def signal_format(e: dict) -> str:
    """Axis format: only plain volatility is a percentage."""
    return "percent" if e["left"]["type"] == "Volatility" and not e.get("op") else "number"


def forward_moments(f: dict) -> tuple[pd.Series, pd.Series]:
    """Mean of r and of r² over the next h returns: basis to aggregate the volatility of several rows."""
    r = ticker_series(f["ticker"]).pct_change()
    h = int(f["horizon_days"])
    return r.rolling(h).mean().shift(-h), (r ** 2).rolling(h).mean().shift(-h)


def edges(values: np.ndarray, mode: str, k: int, custom=None, interior: bool = False) -> np.ndarray:
    """Bin edges. `interior=True` (Signal/Dual): CUSTOM are only the inner edges (min and max are added)
    and QUINTILE has repeated edges removed."""
    if mode == "QUINTILE":
        q = np.quantile(values, np.linspace(0, 1, k + 1))
        return np.unique(q) if interior else q
    if mode == "UNIFORM":
        return np.linspace(values.min(), values.max(), k + 1)
    if mode == "CUSTOM":
        c = np.asarray(custom, dtype=float)
        return np.r_[values.min(), np.sort(c), values.max()] if interior else c
    raise NotImplementedError(mode)


def clip_edges(e: np.ndarray, values: np.ndarray) -> np.ndarray:
    """Edges of a segment: the inner ones of the overall analysis that fall inside the observed range, with the
    segment's own min and max at the ends."""
    lo, hi = values.min(), values.max()
    return np.r_[lo, e[(e > lo) & (e < hi)], hi]


def bin_index(values: np.ndarray, e: np.ndarray) -> np.ndarray:
    idx = np.searchsorted(e, values, side="right") - 1
    return np.clip(idx, 0, len(e) - 2)


def bin_statistic(vals: np.ndarray, mom: tuple | None, metric: str, stat: str, h: int) -> tuple[float, float | None]:
    """(value, annualized) of the future metric over a set of rows. `mom` = (mean of r, mean of r²) per row
    (VOLATILITY only). Only RETURN is annualized, from the mean of the chosen statistic."""
    if metric == "VOLATILITY" and stat != "MEDIAN":  # standard deviation (ddof 0) of all pooled daily returns
        m1, m2 = mom[0].mean(), mom[1].mean()
        return float(np.sqrt(m2 - m1 ** 2) * np.sqrt(252) * 100), None
    if stat == "MEDIAN":
        value = float(np.median(vals))
    elif stat == "GEOM" and metric == "RETURN":
        value = float((np.prod(1 + vals / 100) ** (1 / len(vals)) - 1) * 100)
    else:
        value = float(vals.mean())
    return value, (((1 + value / 100) ** (252 / h) - 1) * 100 if metric == "RETURN" else None)


def window(index: pd.DatetimeIndex, body: dict) -> pd.DatetimeIndex:
    """Sessions of the window: from the base day (last session up to start_date, inclusive) to end_date."""
    start, end = body.get("start_date"), body.get("end_date")
    if start:
        before = index[index <= pd.Timestamp(start)]
        index = index[index >= (before[-1] if len(before) else index[0])]
    if end:
        index = index[index <= pd.Timestamp(end)]
    return index


def window_dates(index: pd.DatetimeIndex, body: dict) -> dict:
    w = window(index, body)
    return {"start_date": w[0].strftime("%Y-%m-%d"), "end_date": w[-1].strftime("%Y-%m-%d")}


def sample_dates(index: pd.DatetimeIndex, body: dict) -> pd.DatetimeIndex:
    reject_unsupported("signal analysis", body, {"target_currency": "USD"})
    index = window(index, body)
    freq = body.get("signal_freq", "Daily")
    if freq == "Daily":
        return index
    key = pd.Index(PERIOD_KEYS[freq](index))
    ends = np.r_[key[1:] != key[:-1], False]  # the last session of the cut does not close a period
    pos = np.nonzero(ends)[0] - int(body.get("signal_offset", 0))
    return index[pos[pos >= 0]]


def _slices(n: int, splits: int) -> list[slice]:
    """Contiguous slices of equal size (the first ones take the remainder), in chronological order."""
    cuts = np.cumsum([n // splits + (i < n % splits) for i in range(splits)])
    return [slice(a, b) for a, b in zip(np.r_[0, cuts[:-1]], cuts)]


def _fit(xs, ys, mom, sig_name: str, fwd_def: dict, body: dict, e: np.ndarray | None = None):
    """Fit of a set of rows: (fit, fit_poly, fit_regressogram, edges used)."""
    if body.get("fit_method", "POLY") == "POLY":
        deg = int(body.get("poly_degree", 1))
        coeffs = np.polyfit(xs, ys, deg)[::-1]  # intercept first
        pred = np.polyval(coeffs[::-1], xs)
        r2 = 1 - ((ys - pred) ** 2).sum() / ((ys - ys.mean()) ** 2).sum()
        grid = np.linspace(xs.min(), xs.max(), 100)
        fit = [grid.tolist(), np.polyval(coeffs[::-1], grid).tolist()]
        poly = {"degree": deg, "coeffs": coeffs.tolist(),
                "terms": ["Intercept", sig_name] + [f"[{sig_name}]^{k}" for k in range(2, deg + 1)],
                "var_name": sig_name, "r2": float(r2)}
        return fit, poly, None, None
    binning, stat = body.get("reg_binning", "UNIFORM"), body.get("reg_statistic", "ARITH")
    e = edges(xs, binning, int(body.get("reg_bins", 2)), body.get("reg_custom_edges"), interior=True) \
        if e is None else clip_edges(e, xs)
    idx, h = bin_index(xs, e), int(fwd_def["horizon_days"])
    bins, fx, fy = [], [], []
    for b in range(len(e) - 1):
        m = idx == b
        value, ann = bin_statistic(ys[m], tuple(a[m] for a in mom) if mom else None, fwd_def["metric"], stat,
                                   h) if m.any() else (float("nan"), None)
        bins.append({"left": float(e[b]), "right": float(e[b + 1]), "count": int(m.sum()), "value": value,
                     "annualized": ann})
        fx += [float(e[b]), float(e[b + 1])]
        fy += [value, value]
    return [fx, fy], None, {"binning": binning, "statistic": stat, "bins": bins}, e


@checked(required=("signals", "forwards"))
def run(body: dict) -> dict:
    sig_def, fwd_def = body["signals"][0], body["forwards"][0]
    x, y = expression(sig_def), forward(fwd_def)
    cols = {"x": x, "y": y}
    vol = fwd_def["metric"] == "VOLATILITY"
    if vol:
        cols["m1"], cols["m2"] = forward_moments(fwd_def)
    df = pd.concat(cols, axis=1)
    dates = sample_dates(df.index, body)
    data = df.loc[dates].dropna()
    if len(data) < 2:
        raise ValueError(f"no data in the window: {len(data)} observation(s) with the signal and the forward metric")
    name, fmt = sig_def["name"], [signal_format(sig_def), "percent"]
    names = [name, forward_name(fwd_def)]

    def part(d, e=None):
        xs, ys = d.x.to_numpy(), d.y.to_numpy()
        mom = (d.m1.to_numpy(), d.m2.to_numpy()) if vol else None
        fit, poly, reg, used = _fit(xs, ys, mom, name, fwd_def, body, e)
        return {"names": names, "formats": fmt,
                "chart_data": {"Value": [_ts(d.index), xs.tolist(), ys.tolist()]},
                "start_date": d.index[0].strftime("%Y-%m-%d"), "end_date": d.index[-1].strftime("%Y-%m-%d"),
                "fit": fit, "fit_poly": poly, "fit_regressogram": reg}, used

    out, used = part(data)
    out |= window_dates(df.index, body) | {"errors": [], "strategy_start_date": data.index[0].strftime("%Y-%m-%d"), "segments": []}
    splits = int(body.get("splits", 1))
    if splits > 1:
        out["segments"] = [part(data.iloc[sl], used)[0] for sl in _slices(len(data), splits)]
    return out
