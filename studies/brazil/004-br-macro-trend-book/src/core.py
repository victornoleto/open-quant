"""Rules of study brazil/004: five Brazilian futures proxies, a Carver trend book with CDI as the floor, and the carry, COPOM and skew layers.

Nothing here reads the market database: `run.py` loads the series and hands them over. Every parameter comes from meta.yaml.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.signals import carver

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text(encoding="utf-8"))

PPY = 252
SPEEDS = {"fast": carver.EWMAC_PAIRS[:1], "medium": carver.EWMAC_PAIRS[1:2], "slow": carver.EWMAC_PAIRS[2:], "all": carver.EWMAC_PAIRS}
SKEW_WINDOWS = {"60": (60,), "120": (120,), "240": (240,), "multi": (60, 120, 240)}
CARRY_LEGS = {"rates": ("rates",), "fx": ("fx",), "both": ("rates", "fx")}
TEXT_LEGS = ("rates", "fx")


# ---------- legs ----------

def splice(old: pd.Series, new: pd.Series, on: str | pd.Timestamp) -> pd.Series:
    """`old` up to `on`, then `new` rescaled to match it on that day."""
    on = pd.Timestamp(on)
    if on not in old.index or on not in new.index:
        raise ValueError(f"both series need the splice day {on:%Y-%m-%d}")
    tail = new[new.index > on] * (old[on] / new[on])
    return pd.concat([old[old.index <= on], tail])


def compound(returns: pd.Series) -> pd.Series:
    return (1.0 + returns.fillna(0.0)).cumprod()


def leg_rates_di1(yields: pd.Series, duration: float = 2.0) -> pd.Series:
    """Constant-maturity zero-coupon total return from its yield (fraction a year): accrual minus duration times the change."""
    y = yields.dropna()
    return compound(y.shift(1) / PPY - duration * y.diff())


def leg_fx(ptax: pd.Series, irx: pd.Series) -> pd.Series:
    """Long-dollar total return: the BRL price of the dollar compounded with the US 3-month bill (percent a year, 0 where missing)."""
    cash = irx.reindex(ptax.index).ffill().fillna(0.0) / 100.0 / PPY
    return compound((1.0 + ptax.pct_change().fillna(0.0)) * (1.0 + cash) - 1.0)


def leg_in_brl(usd: pd.Series, ptax: pd.Series) -> pd.Series:
    """A USD price series times the exchange rate, on the dates both have."""
    return (usd * ptax).dropna()


def leg_gold(spot: pd.Series, fund: pd.Series, ptax: pd.Series, switch: str | pd.Timestamp) -> pd.Series:
    """Gold in reais: the spot price up to `switch`, then the fund's daily returns chained on it."""
    return leg_in_brl(splice(spot, fund, switch), ptax)


def align(series: dict[str, pd.Series], calendar: pd.DatetimeIndex, limit: int = 5) -> pd.DataFrame:
    """Every series on the calendar, forward-filled at most `limit` sessions; NaN before a series starts."""
    out = {name: s.dropna().reindex(s.dropna().index.union(calendar)).ffill(limit=limit).reindex(calendar) for name, s in series.items()}
    return pd.DataFrame(out, index=calendar)


# ---------- forecasts ----------

def _on(calendar: pd.DatetimeIndex, forecast: pd.Series) -> pd.Series:
    return forecast.reindex(calendar).fillna(0.0)


def trend_forecasts(legs: pd.DataFrame, speed: str) -> pd.DataFrame:
    return pd.DataFrame({n: _on(legs.index, carver.ewmac_forecast(legs[n].dropna(), SPEEDS[speed])) for n in legs})


def skew_overlay(legs: pd.DataFrame, variant: str) -> dict[str, pd.Series]:
    return {n: _on(legs.index, carver.skew_forecast(legs[n].dropna(), SKEW_WINDOWS[variant])) for n in legs}


def carry_overlay(legs: pd.DataFrame, raw: dict[str, pd.Series], variant: str) -> dict[str, pd.Series]:
    """The carry of a leg (fraction a year) over its volatility, scaled like a forecast and smoothed."""
    out = {}
    for name in CARRY_LEGS[variant]:
        vol = carver.blended_vol(legs[name].dropna()).replace(0.0, np.nan)
        ratio = raw[name].reindex(vol.index) / vol
        out[name] = _on(legs.index, carver.scale_forecast(ratio, smooth_span=20))
    return out


def copom_stance(target: pd.Series, window: int) -> pd.Series:
    """Change of the Selic target over `window` sessions of its own index."""
    return target - target.shift(window)


def copom_overlay(legs: pd.DataFrame, target: pd.Series, variant: int) -> dict[str, pd.Series]:
    """A tightening cycle shortens duration and sells the dollar: minus the scaled change of the target."""
    stance = copom_stance(target.reindex(legs.index).ffill(), variant)
    forecast = -carver.scale_forecast(stance)
    return {name: forecast for name in TEXT_LEGS}


def stack_forecasts(trend: pd.DataFrame, layers: list[tuple[dict[str, pd.Series], float]]) -> pd.DataFrame:
    """Blends each (overlay, weight) in order onto the legs it covers."""
    out = trend.copy()
    for overlay, w in layers:
        for name, forecast in overlay.items():
            out[name] = carver.blend(out[name], forecast, w)
    return out


# ---------- book ----------

def positions(forecasts: pd.DataFrame, legs: pd.DataFrame, tau: float, *, idm: float = 1.5, buffer: float = 0.10,
              gross_cap: float = 3.0) -> pd.DataFrame:
    """Position of each leg as a fraction of capital, decided on each close (not lagged)."""
    weight = 1.0 / legs.shape[1]
    vol = pd.DataFrame({n: carver.blended_vol(legs[n].dropna()).reindex(legs.index) for n in legs})
    unit = (idm * weight * tau / vol.replace(0.0, np.nan)).fillna(0.0)
    targets = (forecasts[legs.columns] / 10.0 * unit).fillna(0.0)
    held = carver.buffer_positions(targets, buffer * unit)
    gross = held.abs().sum(axis=1)
    return held.mul((gross_cap / gross.replace(0.0, np.nan)).clip(upper=1.0).fillna(1.0), axis=0)


def excess_returns(legs: pd.DataFrame, cdi: pd.Series) -> pd.DataFrame:
    """Leg return minus CDI, 0 before the leg starts."""
    returns = legs.pct_change(fill_method=None)
    return returns.sub(cdi.reindex(legs.index), axis=0).fillna(0.0)


def book(pos: pd.DataFrame, legs: pd.DataFrame, cdi: pd.Series, costs: dict[str, float], *, lag: int = 1,
         cost_mult: float = 1.0) -> tuple[pd.Series, pd.DataFrame, pd.DataFrame]:
    """The futures identity: CDI on the capital plus position x (leg - CDI) minus the cost of turnover. A position decided at
    the close of t earns from t + `lag`; the cost is charged on the day of the trade. Returns (daily returns, P&L by leg,
    cost by leg)."""
    held = pos.shift(lag).fillna(0.0)
    trade = pos.diff()
    trade.iloc[0] = pos.iloc[0]
    cost = trade.abs().shift(lag - 1).fillna(0.0) * pd.Series({c: costs[c] for c in pos.columns}) * cost_mult
    pnl = held * excess_returns(legs, cdi)[pos.columns]
    returns = cdi.reindex(pos.index) + pnl.sum(axis=1) - cost.sum(axis=1)
    return returns, pnl, cost


# ---------- metrics ----------

def curve(returns: pd.Series) -> pd.Series:
    """Equity starting at 1 on the business day before the first return."""
    start = pd.Series([1.0], index=[returns.index[0] - pd.offsets.BDay(1)])
    return pd.concat([start, (1.0 + returns).cumprod()])


def cagr(returns: pd.Series) -> float:
    eq = curve(returns)
    return float(eq.iloc[-1] ** (365.25 / (eq.index[-1] - eq.index[0]).days) - 1.0)


def max_drawdown(returns: pd.Series) -> float:
    eq = curve(returns)
    return float((eq / eq.cummax() - 1.0).min())


def annual_tax(returns: pd.Series, rate: float) -> pd.Series:
    """Daily returns after `rate` on each positive calendar-year result of the account, losses carried forward; the tax is
    taken on the last day of the year (the last day of the data for the running year)."""
    out = returns.copy()
    equity, loss = 1.0, 0.0
    for _, year in returns.groupby(returns.index.year):
        start = equity
        equity *= float((1.0 + year).prod())
        gain = equity - start - loss
        loss = max(-gain, 0.0)
        tax = rate * max(gain, 0.0)
        out.loc[year.index[-1]] = (1.0 + year.iloc[-1]) * (1.0 - tax / equity) - 1.0
        equity -= tax
    return out


def stats(returns: pd.Series, cdi: pd.Series, tax_rate: float = 0.15) -> dict[str, float]:
    cdi = cdi.reindex(returns.index)
    excess = returns - cdi
    std = float(excess.std())
    return {"cagr": cagr(returns), "cdi_cagr": cagr(cdi), "gap": cagr(returns) - cagr(cdi),
            "vol": float(returns.std() * np.sqrt(PPY)), "sharpe": float(excess.mean() / std * np.sqrt(PPY)) if std > 0 else 0.0,
            "max_drawdown": max_drawdown(returns), "cagr_post_tax": cagr(annual_tax(returns, tax_rate))}
