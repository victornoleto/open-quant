"""Factor Regression.

OLS regression of the portfolio's excess return, `r_p − RF`, on factor series (Fama-French and fixed-income
presets, plus custom factors over tickers).


Rules:
- the portfolio and the factor tickers are simulated over their **common** history (as in the backtester); the base
  day is the last session up to `start_date`;
- `DAILY`: one return per session after the base day; `MONTHLY`/`ANNUAL`: return between period ends (last session),
  with the **incomplete** 1st and last periods **dropped**;
- `TBILL` = CASHX; FF3 factors come from the market database (kind `factor`), in %, aligned by month;
- everything in %; `alpha` is % per period; classical statistics as in statsmodels (non-robust OLS,
  Breusch-Godfrey with 1 lag, Koenker's Breusch-Pagan).
Ids out of scope (FF5, momentum, reversals, AQR, q-Factors, CREDIT, RF of other regions, currency ≠ USD) raise
`NotImplementedError`.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core import market as data
from oq_tools.core.tickers import native_start
from oq_tools.core.validate import checked

FI_FACTORS = {"TERM_INT": "IEFSIM", "TERM_LONG": "TLTSIM", "TERM_ULTRA_LONG": "ZROZSIM"}
FF3_FACTORS = {"FF3MKT": "MKT-RF", "FF3SMB": "SMB", "FF3HML": "HML"}
PERIODS = {"MONTHLY": "Monthly", "ANNUAL": "Yearly"}
CHART_DECIMALS = 6  # fitted_chart/residual_chart are rounded; the *_returns lists and residuals are not


def _check(body: dict) -> None:
    if body.get("target_currency", "USD") != "USD":
        raise NotImplementedError("currency ≠ USD is not supported")
    freq, rf = body.get("frequency", "MONTHLY"), body.get("rf_source", "FF3RF")
    if freq not in ("DAILY", *PERIODS):
        raise ValueError(f"invalid frequency: {freq}")
    if rf not in ("FF3RF", "TBILL"):
        raise NotImplementedError(f"rf_source {rf}")
    for f in body.get("preset_factors", []):
        if f not in FI_FACTORS and f not in FF3_FACTORS:
            raise NotImplementedError(f"factor {f}")
    for c in body.get("custom_factors", []):
        if c["mode"] not in ("RAW", "MINUS_RF", "MINUS_TICKER"):
            raise ValueError(f"invalid mode: {c['mode']}")


def _factor_tickers(body: dict) -> list[str]:
    out = [FI_FACTORS[f] for f in body.get("preset_factors", []) if f in FI_FACTORS]
    for c in body.get("custom_factors", []):
        out.append(c["base_ticker"])
        if c["mode"] == "MINUS_TICKER":
            out.append(c["other_ticker"])
    return out


def _period_returns(v: pd.Series, freq: str, end_complete: bool, first_complete: bool = False) -> pd.Series:
    """Return (in %) per period. `v` starts on the base day. DAILY: every session; otherwise between period ends,
    without incomplete 1st and last periods. `first_complete`: the base day opens the 1st period, which counts."""
    if freq == "DAILY":
        return v.pct_change().dropna() * 100
    key = pd.Index(bt.PERIOD_KEYS[PERIODS[freq]](v.index))
    last = np.r_[key[1:] != key[:-1], end_complete]  # last session of each period (the final one only if complete)
    first_full = key[0] != key[1] if len(key) > 1 else False  # does the base day close its own period?
    ends = v[last]
    pts = pd.concat([v.iloc[:1], ends[ends.index != v.index[0]]])
    ret = pts.pct_change().dropna() * 100
    if not first_full and not first_complete:
        ret = ret.iloc[1:]  # partial 1st period: the return from the base day to its end is dropped
    return ret


def _end_complete(index: pd.DatetimeIndex, full: pd.DatetimeIndex, freq: str) -> bool:
    """Is the last period of the window complete? A session after the end, in another period (else the calendar)."""
    if freq == "DAILY":
        return True
    keyf = bt.PERIOD_KEYS[PERIODS[freq]]
    nxt = full[full > index[-1]]
    if len(nxt):
        return keyf(nxt[:1])[0] != keyf(index[-1:])[0]
    offset = {"MONTHLY": pd.offsets.BMonthEnd(), "ANNUAL": pd.offsets.BYearEnd()}[freq]
    return bool(offset.is_on_offset(index[-1]))


@checked
def run(body: dict) -> dict:
    _check(body)
    freq, rf_src = body.get("frequency", "MONTHLY"), body.get("rf_source", "FF3RF")
    port = body["portfolio"]
    start, end = body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01"
    extra = list(dict.fromkeys(t for t in _factor_tickers(body) if t not in port["allocation"]))
    mbody = {"start_date": start, "end_date": end, "start_val": 10000, "target_currency": "USD",
             "backtests": [{**port, "invest_dividends": port.get("invest_dividends", True)}] +
                          [{"allocation": {t: 100}} for t in extra],
             "benchmark_ticker": next(iter(port["allocation"]))}
    prices, px = bt.market(mbody)
    idx = px.index[px.index <= pd.Timestamp(start)]
    px = px.loc[idx[-1]:] if len(idx) else px  # base day = last session up to start_date
    ff = data.load_ff3()
    if rf_src == "FF3RF" or any(f in FF3_FACTORS for f in body.get("preset_factors", [])):
        px = px.loc[ff.index[0]:ff.index[-1]]  # history common with the FF series
    if len(px) < 3:
        raise ValueError("no common history in the requested period")
    sim = bt.simulate(px, mbody["backtests"][0], mbody, None)
    complete = _end_complete(px.index, prices.dropna(subset=list(mbody["backtests"][0]["allocation"]) + extra).index,
                             freq)
    ret = lambda s: _period_returns(s, freq, complete)  # noqa: E731
    r_p = ret(sim["values"])
    dates = r_p.index
    per = {"MONTHLY": "M", "ANNUAL": "Y"}.get(freq)

    def ffcol(c: str) -> pd.Series:
        """FF factor over the sample period: DAILY as is; monthly/yearly compound the daily one over the calendar period."""
        if per is None:
            return ff[c].reindex(dates)
        comp = ((1 + ff[c] / 100).groupby(ff.index.to_period(per)).prod() - 1) * 100
        return pd.Series(comp.reindex(dates.to_period(per)).to_numpy(), index=dates)

    rf = ret(px["CASHX"]) if rf_src == "TBILL" else ffcol("RF")
    cols: dict[str, pd.Series] = {}
    for f in body.get("preset_factors", []):
        cols[f] = ret(px[FI_FACTORS[f]]) - rf if f in FI_FACTORS else ffcol(FF3_FACTORS[f])
    for c in body.get("custom_factors", []):
        base = ret(px[c["base_ticker"]])
        cols[c["name"]] = base if c["mode"] == "RAW" else base - rf if c["mode"] == "MINUS_RF" else \
            base - ret(px[c["other_ticker"]])
    names = list(cols)
    y = r_p - rf
    X = pd.DataFrame(cols, index=dates)
    ok = np.isfinite(y) & np.isfinite(X).all(axis=1)  # DAILY with FF: a session without a factor row is left out
    y, X, dates = y[ok], X[ok], dates[ok]
    res = _ols(y.to_numpy(), X.to_numpy())
    chart = lambda a: [round(float(x), CHART_DECIMALS) for x in a]  # noqa: E731
    ts = bt._ts(dates)
    tickers = list(dict.fromkeys([*port["allocation"], *_factor_tickers(body),
                                  *(f for f in body.get("preset_factors", []) if f in FF3_FACTORS),
                                  "TBILL" if rf_src == "TBILL" else rf_src]))
    firsts = {t: native_start(t) for t in tickers if t in prices.columns}
    limiting = ""
    if body.get("start_date") and firsts and pd.Timestamp(body["start_date"]) < max(firsts.values()):
        limiting = max(firsts, key=lambda t: firsts[t])
    k = X.shape[1]
    premium = X.mean().to_numpy()
    return {
        "target_currency": "USD",
        "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": "USD", "converted": False}
                           for t in tickers],
        "portfolio_name": port.get("name", ""),
        "effective_start_date": px.index[0].strftime("%Y-%m-%d"), "effective_end_date": px.index[-1].strftime("%Y-%m-%d"),
        "limiting_ticker": limiting, "frequency": freq, "rf_source": rf_src, "factor_names": names,
        "n_obs": len(y), **{key: res[key] for key in (
            "alpha", "alpha_stderr", "alpha_t_stat", "alpha_p_value", "alpha_ci_lower", "alpha_ci_upper", "r2",
            "adj_r2", "rmse", "mae", "f_stat", "f_p_value", "bg_stat", "bg_p_value", "bp_stat", "bp_p_value")},
        "coefficients": [{"factor": n, "beta": float(res["beta"][i]), "factor_premium": float(premium[i]),
                          "portfolio_factor_return": float(res["beta"][i] * premium[i]),
                          "stderr": float(res["se"][i]), "t_stat": float(res["t"][i]), "p_value": float(res["p"][i]),
                          "ci_lower": float(res["ci"][i][0]), "ci_upper": float(res["ci"][i][1])}
                         for i, n in enumerate(names)],
        "fitted_chart": [ts, chart(y), chart(res["fitted"])],
        "residual_chart": [ts, chart(res["resid"])],
        "sample_dates": [d.strftime("%Y-%m-%d") for d in dates],
        "actual_excess_returns": y.tolist(), "fitted_excess_returns": res["fitted"].tolist(),
        "residuals": res["resid"].tolist(), "errors": [],
    }


def _ols(y: np.ndarray, x: np.ndarray) -> dict:
    n, k = x.shape
    X = np.column_stack([np.ones(n), x])
    df = n - k - 1
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    fitted = X @ b
    e = y - fitted
    ssr = float(e @ e)
    tss = float(((y - y.mean()) ** 2).sum())
    s2 = ssr / df
    se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * s2)
    t = b / se
    p = np.array([2 * t_sf(abs(v), df) for v in t])
    q = t_ppf(0.975, df)
    r2 = 1 - ssr / tss
    f = ((tss - ssr) / k) / s2
    return {
        "beta": b[1:], "se": se[1:], "t": t[1:], "p": p[1:], "ci": [(b[i] - q * se[i], b[i] + q * se[i]) for i in range(1, k + 1)],
        "alpha": float(b[0]), "alpha_stderr": float(se[0]), "alpha_t_stat": float(t[0]), "alpha_p_value": float(p[0]),
        "alpha_ci_lower": float(b[0] - q * se[0]), "alpha_ci_upper": float(b[0] + q * se[0]),
        "r2": float(r2), "adj_r2": float(1 - (1 - r2) * (n - 1) / df), "rmse": math.sqrt(s2),
        "mae": float(np.abs(e).mean()), "f_stat": float(f), "f_p_value": f_sf(f, k, df),
        **_bg(X, e, 1), **_bp(X, e),
        "fitted": fitted, "resid": e,
    }


def _aux_r2(Z: np.ndarray, y: np.ndarray) -> float:
    """Centred R² of the auxiliary regression (Z already carries the constant)."""
    g = np.linalg.lstsq(Z, y, rcond=None)[0]
    r = y - Z @ g
    return 1 - float(r @ r) / float(((y - y.mean()) ** 2).sum())


def _bg(X: np.ndarray, e: np.ndarray, lags: int) -> dict:
    """Breusch-Godfrey (statsmodels): residual on [X, lagged residuals], without the first `lags` observations;
    LM = (n − lags)·centred R², df = lags."""
    n = len(e)
    lag = np.column_stack([e[lags - j: n - j] for j in range(1, lags + 1)])
    lm = (n - lags) * _aux_r2(np.column_stack([X[lags:], lag]), e[lags:])
    return {"bg_stat": lm, "bg_p_value": chi2_sf(lm, lags)}


def _bp(X: np.ndarray, e: np.ndarray) -> dict:
    """Breusch-Pagan, Koenker's version (statsmodels `het_breuschpagan`): e² on X; LM = n·R², df = k."""
    lm = len(e) * _aux_r2(X, e**2)
    return {"bp_stat": lm, "bp_p_value": chi2_sf(lm, X.shape[1] - 1)}


# ---- distributions (stdlib; no scipy in the project) ----------------------------------------------------------------

def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction of the incomplete beta (Lentz; Numerical Recipes `betacf`)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 10_000):  # pragma: no branch  (iteration cap: the series converges long before)
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > tiny else tiny)
        c = 1 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > tiny else tiny)
        c = 1 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-16:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    ln_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(ln_front) * _betacf(a, b, x) / a
    return 1 - math.exp(ln_front) * _betacf(b, a, 1 - x) / b


def _gammaq(a: float, x: float) -> float:
    """Upper regularized incomplete gamma Q(a, x) (series for x < a+1, continued fraction afterwards)."""
    if x <= 0:
        return 1.0
    ln_front = -x + a * math.log(x) - math.lgamma(a)
    if x < a + 1:
        ap, term = a, 1 / a
        total = term
        for _ in range(10_000):  # pragma: no branch  (iteration cap: the series converges long before)
            ap += 1
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-16:
                break
        return 1 - math.exp(ln_front) * total
    tiny = 1e-300
    b = x + 1 - a
    c, d = 1 / tiny, 1 / b
    h = d
    for i in range(1, 10_000):  # pragma: no branch  (iteration cap: the series converges long before)
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1 / (d if abs(d) > tiny else tiny)
        c = b + an / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-16:
            break
    return math.exp(ln_front) * h


def t_sf(t: float, df: float) -> float:
    """P(T > t) of Student's t, t ≥ 0."""
    return 0.5 * betainc(df / 2, 0.5, df / (df + t * t))


def f_sf(f: float, d1: float, d2: float) -> float:
    return betainc(d2 / 2, d1 / 2, d2 / (d2 + d1 * f)) if f > 0 else 1.0


def chi2_sf(x: float, k: float) -> float:
    return _gammaq(k / 2, x / 2)


def t_ppf(p: float, df: float) -> float:
    """Quantile of Student's t for p > 0.5, by bisection on the upper tail (down to 1e-15 relative)."""
    lo, hi = 0.0, 1.0
    while t_sf(hi, df) > 1 - p:
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_sf(mid, df) > 1 - p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2
