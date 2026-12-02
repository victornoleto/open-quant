"""Tickers with modifiers (syntax `BASE?K=V&K=V`), built from the market database.

Rules:
- `L` leverage with daily reset; yearly cost `SW·(L−1)·(FR+SP)`. Defaults: SW=1.1, SP=sgn(L)·0.4%, FR=EFFRX.
- `E` yearly fee subtracted from the final series. Default: 0.5% per point of L above 1; 0.333% per negative point.
- `UE` adds UE% a year to the underlying series. Daily loss capped at −100%.
- `FROM`/`PRIOR`: up to FROM, PRIOR holds, then the ticker. `FB`: before the ticker's start, FB holds.
- `UR`/`UV` (target yearly CAGR and volatility, in %): AFFINE rescale of the simple returns of the backtest window,
  `r' = b·r + a`, before UE and L. The window is (base day, end] and the sample gets a 0 return on the base day
  (N+1 values). `b = UV/(σ·√252)` with σ = ddof-0 deviation of the sample with the 0 (without UV, b = 1).
  `a` brings the mean log return of the sample to the target `ln(1+UR)/252` (without UR, to the series' own).

- `UC` (target correlation with the original series), `BL`/`BH` (shuffled return blocks) and `BK`, all with `SD`
  (seed): random, not implemented (they raise NotImplementedError).
`FR` takes a cash ticker (uses its daily return) or a Treasury yield series (`DGS*`, `T3M`...).
"""

from __future__ import annotations

from functools import cache

import numpy as np
import pandas as pd

from oq_data import store
from oq_tools.core.market import load

TRADING_DAYS = 252
START = 10_000.0


def parse(ticker: str) -> tuple[str, dict[str, str]]:
    """'QQQ?FROM=2015-01-01&PRIOR=(SPY?L=2)' -> ('QQQ', {'FROM': '2015-01-01', 'PRIOR': 'SPY?L=2'})."""
    base, _, rest = ticker.partition("?")
    params, depth, key, buf = {}, 0, None, ""
    for ch in rest + "&":
        if ch == "(":
            depth += 1
            if depth == 1:
                continue
        elif ch == ")":
            depth -= 1
            if depth == 0:
                continue
        if depth == 0 and ch == "=" and key is None:
            key, buf = buf, ""
        elif depth == 0 and ch == "&":
            if key is not None:
                params[key.upper()] = buf
            key, buf = None, ""
        else:
            buf += ch
    return base.upper(), params


@cache
def treasury_yields() -> dict[str, pd.Series]:
    """Daily Treasury yields (% a year) by curve point, from the market database (kind `yield`)."""
    return {name: store.read("yield", name) for name in store.names("yield")}


def _returns(ticker: str) -> pd.Series:
    return series(ticker).pct_change().dropna()


def _financing(code: str, index: pd.DatetimeIndex) -> pd.Series:
    """Daily financing cost (fraction) on each session."""
    ylds = treasury_yields()
    if code in ylds:
        return (ylds[code].reindex(index.union(ylds[code].index)).ffill().reindex(index) / 100 / TRADING_DAYS)
    return series(code).pct_change().reindex(index).fillna(0)


def _yield_series(code: str) -> pd.Series:
    """Daily yield (fraction) on the session calendar (CASHX's); a day without a published yield repeats the
    previous one. DGS30 is spliced with DGS20 before 1977."""
    code = code.upper()
    raw = treasury_yields()[code].dropna() / 100
    if code == "DGS30":
        older = treasury_yields()["DGS20"].dropna() / 100
        raw = pd.concat([older[older.index < raw.index[0]], raw])
    cal = series("CASHX").index
    return raw.reindex(cal[(cal >= raw.index[0]) & (cal <= raw.index[-1])]).ffill()


def bond(ticker: str, window: tuple[str, str] | None = None) -> pd.Series:
    """Constant-maturity bond fund from daily yields (`B!Y=DGS30&M=28&E=0.15&C=Z`).
    Yearly compounding:
    - zero coupon: ((1+y₋₁)/(1+y))^M − 1 + y/252;
    - with coupon: coupon c = mean of the yields of the last W·252 sessions up to the previous day (default W = 1 day,
      c = y₋₁); return = P(c, y, M)/P(c, y₋₁, M) − 1 + y/252, with P the price per unit of face value;
    - SY/EY: adds to the yield a line (per session, from the base day to the end of the backtest) that takes the start to SY% and the
      end to EY%;
    - DGS30 is spliced with DGS20 before 1977. E (% a year) is charged daily (/252).
    Curve (`YL/YH/ML/MH`, no `Y`): y(M) is the linear interpolation (extrapolated along the same line) between
    (ML, YL) and (MH, YH) on the day, and the roll-down M·s/252 is added to the return above, with
    s = (YH−YL)/(MH−ML) of the day."""
    _, p = parse(ticker.replace("B!", "B?", 1))
    unknown = set(p) - {"Y", "M", "C", "E", "W", "SY", "EY", "YL", "YH", "ML", "MH"}
    if unknown:
        raise NotImplementedError(f"bond parameters not supported yet: {sorted(unknown)} in {ticker}")
    curve = "YL" in p or "YH" in p or "ML" in p or "MH" in p
    if curve and (("Y" in p) or not {"YL", "YH", "ML", "MH"} <= set(p)):
        raise ValueError(f"a bond curve needs YL, YH, ML and MH, without Y: {ticker}")
    if curve:
        yl, yh = _yield_series(p["YL"]), _yield_series(p["YH"])
        yl, yh = yl.align(yh, join="inner")
        ml, mh = float(p["ML"]), float(p["MH"])
        slope = (yh - yl) / (mh - ml)  # yield per year of maturity, on the day
        y = yl + slope * (float(p["M"]) - ml)
    else:
        y = _yield_series(p["Y"])
    if "SY" in p or "EY" in p:
        if window is None:
            raise ValueError("SY/EY depend on the backtest window")
        before = y.index[y.index < pd.Timestamp(window[0])]
        y = y.loc[before[-1] if len(before) else y.index[0]:pd.Timestamp(window[1])]
        sy = float(p["SY"]) / 100 if "SY" in p else y.iloc[0]
        ey = float(p["EY"]) / 100 if "EY" in p else y.iloc[-1]
        a, b = sy - y.iloc[0], ey - y.iloc[-1]
        y = y + a + (b - a) * np.arange(len(y)) / max(len(y) - 1, 1)
    m, e = float(p["M"]), float(p.get("E", 0)) / 100
    yp, yc = y.shift(1).iloc[1:], y.iloc[1:]
    if p.get("C", "C").upper() == "Z":
        r = ((1 + yp) / (1 + yc)) ** m - 1
    else:
        price = lambda c, yy: c / yy * (1 - (1 + yy) ** -m) + (1 + yy) ** -m
        k = max(int(round(float(p.get("W", 0)) * TRADING_DAYS)), 1)
        c = y.rolling(k, min_periods=1).mean().shift(1).iloc[1:]
        r = price(c, yc) / price(c, yp) - 1
    r = r + yc / TRADING_DAYS - e / TRADING_DAYS
    if curve:  # roll-down: the bond ages 1/252 year on the day's curve, earning M·slope/252
        r = r + float(p["M"]) * slope.reindex(yc.index) / TRADING_DAYS
    return pd.concat([pd.Series([START], index=y.index[:1]), START * (1 + r).cumprod()])


def _rescale(r: pd.Series, p: dict[str, str], window: tuple[str, str]) -> pd.Series:
    """UR/UV: affine rescale of the simple returns over the backtest window (rule in the module docstring)."""
    before = r.index[r.index < pd.Timestamp(window[0])]
    inside = (r.index > before[-1] if len(before) else r.index >= r.index[0]) & (r.index <= pd.Timestamp(window[1]))
    x = np.r_[0.0, r[inside].to_numpy()]
    b = float(p["UV"]) / 100 / (x.std() * np.sqrt(TRADING_DAYS)) if "UV" in p else 1.0
    target = np.log1p(float(p["UR"]) / 100) / TRADING_DAYS if "UR" in p else np.log1p(x).mean()
    lo, hi = -0.05, 0.05  # a: the mean log return is increasing in a
    for _ in range(80):
        a = (lo + hi) / 2
        lo, hi = (lo, a) if np.log1p(b * x + a).mean() > target else (a, hi)
    out = r.copy()
    out[inside] = b * r[inside] + a
    return out


def levered(r, lev: float, sw: float, sp: float, fr):
    """Daily return with leverage `lev` and daily reset: `lev·r − sw·(lev−1)·(fr + sp/252)`; `fr` is the daily cost
    of cash (fraction) and `sp` the yearly spread in %. The expense (`E`) is subtracted afterwards by the caller."""
    return lev * r - sw * (lev - 1) * (fr + sp / 100 / TRADING_DAYS)


@cache
def series(ticker: str, window: tuple[str, str] | None = None) -> pd.Series:
    """Value series (base 10,000) of the ticker, with modifiers applied. `window` (backtest start, end)
    only matters for what depends on the window (SY/EY of bonds, UR/UV)."""
    if ticker.upper().startswith("B!"):
        return bond(ticker, window)
    if "?" not in ticker:
        return load(ticker).set_index("date").value
    base, p = parse(ticker)
    unknown = set(p) - {"L", "SW", "SP", "FR", "E", "UE", "FROM", "PRIOR", "FB", "UR", "UV"}
    if unknown & {"UC", "BK", "BL", "BH", "SD"}:
        raise NotImplementedError(f"random modifier is not implemented: {ticker}")
    if unknown:
        raise NotImplementedError(f"modifiers not supported yet: {sorted(unknown)} in {ticker}")
    r = _returns(base)
    if "FB" in p:  # before the ticker's start, the fallback's returns
        fb = _returns(p["FB"])
        r = pd.concat([fb[fb.index < r.index[0]], r])
    if "UR" in p or "UV" in p:
        if window is None:
            raise ValueError("UR/UV depend on the backtest window")
        r = _rescale(r, p, window)
    if "UE" in p:
        r = r + float(p["UE"]) / 100 / TRADING_DAYS
    lev = float(p.get("L", 1))
    if lev != 1 or any(k in p for k in ("SW", "SP", "FR")):
        sw = float(p.get("SW", 1.1))
        sp = float(p.get("SP", np.sign(lev) * 0.4))
        r = levered(r, lev, sw, sp, _financing(p.get("FR", "EFFRX").upper(), r.index))
    default_e = 0.5 * (lev - 1) if lev > 1 else (0.333 * -lev if lev < 0 else 0)
    r = (r - float(p.get("E", default_e)) / 100 / TRADING_DAYS).clip(lower=-1)
    if "FROM" in p:  # up to FROM, the previous ticker
        cut = pd.Timestamp(p["FROM"])
        prior = _returns(p["PRIOR"]) if "PRIOR" in p else pd.Series(dtype=float)
        r = pd.concat([prior[prior.index < cut], r[r.index >= cut]])
    # The base day is the first day of the oldest series in the composition.
    sources = [base] + [p[k] for k in ("FB", "PRIOR") if k in p]
    start = min(series(t).index[0] for t in sources)
    r = r[r.index > start]
    values = START * (1 + r).cumprod()
    return pd.concat([pd.Series([START], index=[start]), values]).sort_index()


def native_start(ticker: str) -> pd.Timestamp:
    """The ticker's "own" start for `limiting_ticker`: ignores the fallback (FB) and, with FROM, is the date of the
    switch, even when PRIOR covers the period."""
    if "?" not in ticker:
        return series(ticker).index[0]
    base, p = parse(ticker)
    if "FROM" in p:
        return max(pd.Timestamp(p["FROM"]), series(base).index[0])
    return series(base).index[0]
