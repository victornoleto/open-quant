"""Monthly series of a Brazilian investor's life-cycle study: the splice of one index from its sources with a proxy
flag per month, fees, US withholding on dividends, managed futures and the RSST synthetic.

Moved from the rules of study brazil/006 (which, with brazil/005, keeps its own copy) when a third study needed them.
It lives beside `brl_lifecycle` because it prepares that engine's inputs; it takes plain series and reads no store.
"""

from __future__ import annotations

import pandas as pd

BCB_LAST = "2023-05-18"  # from the next day on the IMA-B family is ANBIMA's again


def concat_ima(anbima: pd.Series, bcb: pd.Series, bcb_last: str = BCB_LAST) -> pd.Series:
    """One index level from its two publishers: the central bank's span (up to `bcb_last`) where ANBIMA has no
    point."""
    bcb = bcb.loc[:bcb_last]
    return pd.concat([anbima, bcb[~bcb.index.isin(anbima.index)]]).sort_index()


def month_level(level: pd.Series) -> pd.Series:
    """The last value of each calendar month, on a monthly PeriodIndex with no hole (a month with no value is NaN)."""
    s = level.dropna()
    s = s.groupby(s.index.to_period("M")).last()
    return s.reindex(pd.period_range(s.index[0], s.index[-1], freq="M"))


def month_returns(level: pd.Series) -> pd.Series:
    """Month-end to month-end returns; only months with both month ends."""
    return month_level(level).pct_change(fill_method=None).dropna()


def month_compound(rate: pd.Series) -> pd.Series:
    """A daily rate in % a day compounded inside each month."""
    r = rate.dropna() / 100.0
    return (1.0 + r).groupby(r.index.to_period("M")).prod() - 1.0


def splice(sources: list[pd.Series]) -> tuple[pd.Series, pd.Series]:
    """Monthly returns from the first source that has each month, and a flag set where it was not the first one."""
    out = sources[0]
    proxy = pd.Series(False, out.index)
    for s in sources[1:]:
        older = s[~s.index.isin(out.index)]
        out = pd.concat([out, older]).sort_index()
        proxy = pd.concat([proxy, pd.Series(True, older.index)]).sort_index()
    return out, proxy


def net_of_fee(r: pd.Series, annual: float) -> pd.Series:
    """Monthly returns less a fee of `annual` a year."""
    return (1.0 + r) * (1.0 - annual) ** (1.0 / 12.0) - 1.0


def rv_net(r_usd: pd.Series, fee_extra: float, div_yield: float, withholding: float = 0.30) -> pd.Series:
    """A dollar total return net of the fee the series does not charge yet and of the US withholding on dividends."""
    return net_of_fee(r_usd, max(fee_extra, 0.0)) - div_yield * withholding / 12.0


def daily_returns(level: pd.Series) -> pd.Series:
    return level.dropna().pct_change().dropna()


def compound_months(daily: pd.Series, fee: float = 0.0) -> pd.Series:
    """Daily returns compounded inside each month, less `fee` a year."""
    return net_of_fee((1.0 + daily).groupby(daily.index.to_period("M")).prod() - 1.0, fee)


def mf_daily(dbmf: pd.Series, kmlm: pd.Series) -> pd.Series:
    """Managed futures: DBMF's daily return, KMLM's on the days before DBMF has one."""
    out = daily_returns(kmlm)
    own = daily_returns(dbmf)
    out.loc[own.index.intersection(out.index)] = own
    return out


def rsst_daily(spy: pd.Series, kmlm: pd.Series, dbmf: pd.Series, cash: pd.Series) -> pd.Series:
    """The RSST synthetic, rebalanced daily: SPY + half KMLM + half DBMF (KMLM before DBMF) - cash."""
    legs = pd.concat({"spy": daily_returns(spy), "kmlm": daily_returns(kmlm), "mf": mf_daily(dbmf, kmlm),
                      "cash": daily_returns(cash)}, axis=1, join="inner")
    return legs["spy"] + 0.5 * legs["kmlm"] + 0.5 * legs["mf"] - legs["cash"]
