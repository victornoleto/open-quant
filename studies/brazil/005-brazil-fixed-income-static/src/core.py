"""Rules of study brazil/005: static mixes of Brazilian fixed income and foreign equity, in reais.

Every asset is a monthly level in reais (month-end values) and an account is one `oq_tools.core.sim.simulate` over it:
constant targets, a 5-point band, 15% tax on realization with losses carried forward, deposits that buy what is below
target without selling. What is new here is the splice of the monthly series with its proxy flags, the fees and the
dividend withholding, the locked real exchange rate, the real rate at the start of a window, the one-month lag of the
band trade and the verdicts of H1 to H8 from the measured numbers. `load_raw` is the only function that reads the
store; everything else takes plain series, so the tests run on synthetic data.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

import oq_data.store as store
from oq_tools.core.backtest import xirr
from oq_tools.core.sim import simulate

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS = META["bars"]
EPS = 1e-12

FIXED_INCOME = META["configs"]["fixed_income"]
EQUITY = META["configs"]["equity"]
PCTS = META["configs"]["equity_weights_pct"]
HEADLINE = META["configs"]["headline"]
FEES = META["fees"]["annual"]
WITHHOLDING = 0.30
NDX_DIVIDEND = 0.003           # a year, the proxy's assumed yield on the price index
THRESHOLD = 0.05
TAX = META["tax"]["rate"]
COST = META["costs"]["base_bps"] / 10_000
INITIAL = float(META["contributions"]["lump_sum_brl"])
DEPOSIT = float(META["contributions"]["amount_brl"])
BCB_LAST = "2023-05-18"        # from the next day on the IMA-B family is ANBIMA's again
IMA_B = {"IMA-B 5": "SGS12467", "IMA-B": "SGS12466", "IMA-B 5+": "SGS12468"}
RF_SOURCES = {"SELIC": ("IMA-S", ["selic"]), "IMAB5": ("IMA-B 5", ["IMA-C 5", "cdi"]),
              "IMAB": ("IMA-B", ["IMA-C", "cdi"]), "IMAB5P": ("IMA-B 5+", ["IMA-C 5+", "cdi"])}
TICKERS = ("^GSPC", "^SP500TR", "QQQ", "^NDX", "VT", "VTSMX", "VGTSX")


# ---- reading the store -------------------------------------------------------------------------------------

def concat_ima(anbima: pd.Series, bcb: pd.Series) -> pd.Series:
    """One index level from its two publishers: the central bank's span (up to `BCB_LAST`) where ANBIMA has no point."""
    bcb = bcb.loc[:BCB_LAST]
    return pd.concat([anbima, bcb[~bcb.index.isin(anbima.index)]]).sort_index()


def load_raw() -> dict:
    """The daily series of the study, each from an explicit provider."""
    ima = {n: store.read("total", n, provider="anbima") for n in ("IMA-S", "IMA-C", "IMA-C 5", "IMA-C 5+")}
    for name, code in IMA_B.items():
        ima[name] = concat_ima(store.read("total", name, provider="anbima"), store.read("total", code, provider="bcb"))
    return {"ima": ima,
            "bars": {t: store.bars(t, "1d", provider="yfinance")[["c", "adj_c"]] for t in TICKERS},
            "ptax": store.read("price", "SGS1", provider="bcb"),
            "selic": store.read("rate", "SGS11", provider="bcb"),
            "cdi": store.read("rate", "SGS12", provider="bcb"),
            "ipca": store.read("indicator", "SGS433", provider="bcb"),
            "uscpi": store.read("total", "INFLATION", provider="reference"),
            "brreal10": store.read("yield", "BRREAL10Y", provider="tesouro")}


# ---- monthly series ----------------------------------------------------------------------------------------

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
    return (1.0 + r) * (1.0 - annual) ** (1.0 / 12.0) - 1.0


def us_return(price: pd.Series, total: pd.Series, withholding: float = WITHHOLDING) -> pd.Series:
    """Monthly return of a dollar asset with its dividends (total less price) net of the withholding."""
    p, t = month_returns(price), month_returns(total)
    idx = p.index.intersection(t.index)
    return p[idx] + (1.0 - withholding) * (t[idx] - p[idx])


@dataclass
class Market:
    """Monthly data on a PeriodIndex. `returns`: the fixed income in reais, the equity in dollars (after fee and
    withholding); `gross`: the two series of the reference site's table (no fee, no withholding); `proxy`: True where
    the month of `returns` is not the asset's own series."""

    returns: pd.DataFrame
    proxy: pd.DataFrame
    gross: pd.DataFrame
    ptax: pd.Series            # month-end level
    uscpi: pd.Series           # month-end level
    ipca: pd.Series            # monthly rate
    selic: pd.Series           # monthly rate
    cdi: pd.Series             # monthly rate
    brreal10: pd.Series        # month-end % a year


def build(raw: dict) -> Market:
    ima, bars = raw["ima"], raw["bars"]
    selic, cdi = month_compound(raw["selic"]), month_compound(raw["cdi"])
    rates = {"selic": selic, "cdi": cdi}
    cols, flags = {}, {}
    for name, (own, proxies) in RF_SOURCES.items():
        r, p = splice([month_returns(ima[own])] + [rates[x] if x in rates else month_returns(ima[x]) for x in proxies])
        cols[name], flags[name] = net_of_fee(r, FEES[name]), p

    def pair(t):
        return us_return(bars[t]["c"], bars[t]["adj_c"])

    spx = us_return(bars["^GSPC"]["c"], bars["^SP500TR"]["c"])
    cols["SP500"], flags["SP500"] = net_of_fee(spx, FEES["SP500"]), pd.Series(False, spx.index)
    ndx_px = net_of_fee(month_returns(bars["^NDX"]["c"]) + (1.0 - WITHHOLDING) * NDX_DIVIDEND / 12.0, FEES["NDX_proxy"])
    cols["NDX"], flags["NDX"] = splice([pair("QQQ"), ndx_px])
    legs = pd.concat({t: pair(t) for t in ("VTSMX", "VGTSX")}, axis=1, join="inner")
    cols["VT"], flags["VT"] = splice([pair("VT"), 0.5 * legs["VTSMX"] + 0.5 * legs["VGTSX"]])
    gross = {"IMAB5": month_returns(ima["IMA-B 5"]),
             "SP500": us_return(bars["^GSPC"]["c"], bars["^SP500TR"]["c"], withholding=0.0)}
    returns = pd.DataFrame(cols)
    return Market(returns, pd.DataFrame(flags).reindex(returns.index).fillna(True).astype(bool), pd.DataFrame(gross),
                  month_level(raw["ptax"]), month_level(raw["uscpi"]), month_returns_of_rate(raw["ipca"]), selic, cdi,
                  month_level(raw["brreal10"]))


def month_returns_of_rate(monthly_pct: pd.Series) -> pd.Series:
    """The IPCA as published (% in the month, dated its first day) as a monthly rate on a PeriodIndex."""
    r = monthly_pct.dropna() / 100.0
    r.index = r.index.to_period("M")
    return r


def ipca_index(mkt: Market) -> pd.Series:
    return (1.0 + mkt.ipca).cumprod()


def months_of(start, end) -> pd.PeriodIndex:
    return pd.period_range(pd.Period(start, "M"), pd.Period(end, "M"), freq="M")


def _complete(s: pd.Series | pd.DataFrame, months: pd.PeriodIndex, what: str):
    out = s.reindex(months)
    bad = out.isna().any(axis=1) if out.ndim == 2 else out.isna()
    if bad.any():
        raise ValueError(f"{what}: no value for {bad.idxmax()} (and {int(bad.sum()) - 1} other months of "
                         f"{months[0]}..{months[-1]}); load the series or shorten the window")
    return out


def levels(mkt: Market, names: list[str], start, end, fx: pd.Series | None = None) -> pd.DataFrame:
    """Levels in reais of `names`, 1 at the month end before `start`, on month-end dates up to `end`. A dollar asset is
    converted with `fx` (the actual PTAX by default, or `locked_fx`)."""
    months = months_of(start, end)
    base = months[0] - 1
    full = months.insert(0, base)
    r = _complete(mkt.returns[names], months, "returns")
    rate = _complete(mkt.ptax if fx is None else fx, full, "exchange rate")
    out = {}
    for n in names:
        lv = np.concatenate([[1.0], np.cumprod(1.0 + r[n].to_numpy())])
        out[n] = lv * (rate.to_numpy() / rate.iloc[0]) if n in EQUITY else lv
    return pd.DataFrame(out, index=full.to_timestamp(how="end").normalize())


def locked_fx(mkt: Market, anchor: pd.Period) -> pd.Series:
    """The PTAX that keeps the real exchange rate of `anchor`: it moves only with the IPCA over the US CPI."""
    ipca = ipca_index(mkt)
    idx = mkt.uscpi.index.intersection(ipca.index)
    ratio = (ipca[idx] / ipca[anchor]) / (mkt.uscpi[idx] / mkt.uscpi[anchor])
    return mkt.ptax[anchor] * ratio


def real_selic(mkt: Market, start, *, forward: bool = False) -> float:
    """Ex-post real Selic of the 12 months before `start` (known at the start), or of the 12 from it (`forward`)."""
    first = pd.Period(start, "M") - (0 if forward else 12)
    m = pd.period_range(first, first + 11, freq="M")
    s, i = _complete(mkt.selic, m, "Selic"), _complete(mkt.ipca, m, "IPCA")
    return float((1.0 + s).prod() / (1.0 + i).prod() - 1.0)


# ---- the grid ----------------------------------------------------------------------------------------------

def key_of(rf: str, rv: str, pct: int) -> str:
    return f"{rf if pct < 100 else '-'}|{rv if pct > 0 else '-'}|{pct}"


def grid() -> dict[str, dict[str, float]]:
    """{key: weights} of the registered configurations, the duplicates of 0% and 100% equity counted once."""
    out = {}
    for rf in FIXED_INCOME:
        for rv in EQUITY:
            for pct in PCTS:
                w = {k: v for k, v in ((rf, (100 - pct) / 100), (rv, pct / 100)) if v > 0}
                out.setdefault(key_of(rf, rv, pct), w)
    return out


HEAD = key_of(HEADLINE["fixed_income"], HEADLINE["equity"], HEADLINE["equity_weight_pct"])
SP_ONLY = key_of(HEADLINE["fixed_income"], HEADLINE["equity"], 100)
RF_ONLY = key_of(HEADLINE["fixed_income"], HEADLINE["equity"], 0)


def benchmark_of(key: str) -> str | None:
    """100% of the same equity series (None for a fixed income alone)."""
    rv = key.split("|")[1]
    return None if rv == "-" else f"-|{rv}|100"


def proxy_share(mkt: Market, weights: dict, start, end) -> float:
    """Share of the months of the window in which some held asset is not its own series."""
    held = [n for n, w in weights.items() if w > 0]
    return float(mkt.proxy.reindex(months_of(start, end))[held].any(axis=1).mean())


# ---- accounts ----------------------------------------------------------------------------------------------

def _trade(target: pd.DataFrame, px: pd.DataFrame, lag: int | None, **kw):
    """The net run of the constant targets under the 5-point band. `lag` None: the engine's own band. Otherwise the
    study iterates the engine's schedule: find the first month end with a weight outside the band, trade `lag` months
    later, run again (0 reproduces the engine; 1 is the D+1 of monthly bars)."""
    if lag is None:
        return simulate(target, px, px, rebalance="threshold", threshold=THRESHOLD, **kw).net
    schedule: list = []
    goal = target.iloc[0]
    while True:
        run = simulate(target, px, px, rebalance="on_change", schedule=schedule, **kw).net
        after = schedule[-1] if schedule else px.index[0]
        drift = (run.weights[list(target.columns)] - goal).abs().max(axis=1)
        hit = drift[(drift.index > after) & (drift > THRESHOLD)]
        if hit.empty or px.index.get_loc(hit.index[0]) + lag >= len(px):
            return run
        schedule.append(px.index[px.index.get_loc(hit.index[0]) + lag])


def account(mkt: Market, weights: dict, start, end, *, cost: float = COST, contributions: bool = False, lag: int | None = None,
            fx: pd.Series | None = None, tax: float = TAX) -> dict:
    """One account of constant `weights` from the month end before `start` to `end`: a lump sum, or a deposit at the
    start of each month indexed by the IPCA. Returns the curve and the after-tax numbers, real ones over the IPCA."""
    names = list(weights)
    px = levels(mkt, names, start, end, fx)
    target = pd.DataFrame({n: weights[n] for n in names}, index=px.index)
    months = months_of(start, end)
    ipca = ipca_index(mkt)
    base = months[0] - 1
    defl = (ipca.reindex(months.insert(0, base)) / ipca[base]).to_numpy()
    if np.isnan(defl).any():
        raise ValueError(f"the IPCA does not cover {base}..{months[-1]}")
    kw = dict(exec="close", cost=cost, min_change=0.05, tax_rate=tax, carry_loss=True, initial=INITIAL)
    if contributions:
        deposits = pd.Series(DEPOSIT * defl[:-1], index=px.index[:-1])
        kw.update(initial=0.0, contributions=deposits, contribution_mode="shortfall")
    run = _trade(target, px, lag, **kw)
    eq, liq = run.equity, float(run.liquidation_after_tax)
    out = {"equity": eq, "liq": liq, "trade_days": run.trade_days,
           "tax_paid": float(run.taxes.loc[~run.taxes.pending, "tax"].sum()), "defl": pd.Series(defl, index=px.index)}
    if contributions:
        invested = DEPOSIT * len(months)                       # in reais of the base month: each deposit deflates to R$ 1,000
        dates = list(run.contributions.index[run.contributions > 0]) + [px.index[-1]]
        flows = [-DEPOSIT] * len(months) + [liq / defl[-1]]
        out.update(final_real=liq / defl[-1], invested_real=invested, irr_real=xirr(dates, flows) / 100.0)
        return out
    r = eq.pct_change().dropna()
    real = eq / out["defl"]
    cdi = mkt.cdi.reindex(months).to_numpy()
    ex = r.to_numpy() - cdi
    out.update(returns=r, real_cagr=float((liq / INITIAL / defl[-1]) ** (12 / len(months)) - 1),
               vol=float(r.std(ddof=1) * np.sqrt(12)), max_dd=float((eq / eq.cummax() - 1).min()),
               real_max_dd=float((real / real.cummax() - 1).min()),
               sharpe=float(ex.mean() / ex.std(ddof=1) * np.sqrt(12)))
    return out


def dollar_lens(mkt: Market, acc: dict, start, end) -> dict:
    """The same account seen in dollars of the start, net of the US inflation."""
    full = months_of(start, end).insert(0, pd.Period(start, "M") - 1)
    rate, cpi = mkt.ptax.reindex(full).to_numpy(), mkt.uscpi.reindex(full).to_numpy()
    factor = (rate / rate[0]) * (cpi / cpi[0])
    curve = acc["equity"] / factor
    n = len(full) - 1
    return {"real_cagr": float((acc["liq"] / INITIAL / factor[-1]) ** (12 / n) - 1),
            "vol": float(curve.pct_change().dropna().std(ddof=1) * np.sqrt(12)),
            "max_dd": float((curve / curve.cummax() - 1).min())}


def excess_curve(a: pd.Series, b: pd.Series) -> pd.Series:
    """cumprod(1 + r_a - r_b) of two equity curves."""
    return (1.0 + (a.pct_change() - b.pct_change()).fillna(0.0)).cumprod()


def ols(x: np.ndarray, y: np.ndarray) -> dict:
    slope, intercept = np.polyfit(x, y, 1)
    res = y - (slope * x + intercept)
    return {"slope": float(slope), "intercept": float(intercept),
            "r2": float(1.0 - (res ** 2).sum() / ((y - y.mean()) ** 2).sum()), "n": int(len(x))}


# ---- verdicts ----------------------------------------------------------------------------------------------

def verdicts(parts: dict, bars: dict | None = None) -> dict:
    """H1 to H8 from the measured `parts` against the registered `bars` (meta.yaml).

    parts: legacy {IMAB5|SP500|MIX: {cagr, max_dd}} (no cost), main {mix, sp} (real CAGR), risk {start: {mix_vol,
    sp_vol, mix_dd, sp_dd}}, share10, early_share, late_share, since_gap (S&P less 50/50 since 2010), h6 {slope, r2},
    h7 {sp_actual, sp_locked, mix_locked}, passed_required."""
    b = BARS if bars is None else bars
    h1 = {k: {"d_cagr": parts["legacy"][k]["cagr"] - v["cagr"], "d_max_dd": parts["legacy"][k]["max_dd"] - v["max_dd"]}
          for k, v in b["h1"]["legacy"].items()}
    h1["pass"] = all(abs(v["d_cagr"]) <= b["h1"]["cagr_abs_max"] + EPS and abs(v["d_max_dd"]) <= b["h1"]["max_dd_abs_max"] + EPS
                     for v in h1.values())
    gap = parts["main"]["mix"] - parts["main"]["sp"]
    ratios = {s: {"vol": v["mix_vol"] / v["sp_vol"], "dd": v["mix_dd"] / v["sp_dd"]} for s, v in parts["risk"].items()}
    h3 = all(r["vol"] <= b["h3"]["vol_ratio_max"] + EPS and r["dd"] <= b["h3"]["dd_ratio_max"] + EPS for r in ratios.values())
    h5 = {"a": parts["early_share"] >= b["h5"]["early_share_min"] - EPS, "b": parts["late_share"] <= b["h5"]["late_share_max"] + EPS,
          "c": parts["since_gap"] >= b["h5"]["gap_min"] - EPS}
    h5["pass"] = h5["a"] and h5["b"] and h5["c"]
    h6, h7 = parts["h6"], parts["h7"]
    h7a = h7["sp_actual"] - h7["sp_locked"] >= b["h7"]["equity_drop_min"] - EPS
    h7b = h7["mix_locked"] > h7["sp_locked"]
    return {"H1": h1, "H2": {"gap": gap, "pass": gap >= b["h2"]["cagr_gap_min"] - EPS},
            "H3": {"ratios": ratios, "pass": h3},
            "H4": {"share": parts["share10"], "pass": parts["share10"] >= b["h4"]["share_min"] - EPS},
            "H5": h5,
            "H6": {**h6, "pass": h6["slope"] > b["h6"]["slope_min"] and h6["r2"] >= b["h6"]["r2_min"] - EPS},
            "H7": {"drop": h7["sp_actual"] - h7["sp_locked"], "a": h7a, "b": h7b, "pass": h7a and h7b},
            "H8": {"passed_required": parts["passed_required"], "pass": parts["passed_required"] <= b["h8"]["max_passed_required"]}}


# ---- the reference site's table ----------------------------------------------------------------------------

def site_run(mkt: Market, w_eq: float, mode: str, start, end) -> dict:
    """Gross, no tax and no fee: IMA-B 5 and the S&P 500 with full dividends, in reais. `mode`: never, monthly,
    quarterly, semiannual, anniversary, dec (calendar month `m<1..12>` likewise) or band."""
    months = months_of(start, end)
    r = _complete(mkt.gross, months, "site series")
    rate = _complete(mkt.ptax, months.insert(0, months[0] - 1), "exchange rate").to_numpy()
    idx = months.insert(0, months[0] - 1).to_timestamp(how="end").normalize()
    px = pd.DataFrame({"IMAB5": np.concatenate([[1.0], np.cumprod(1 + r["IMAB5"].to_numpy())]),
                       "SP500": np.concatenate([[1.0], np.cumprod(1 + r["SP500"].to_numpy())]) * rate / rate[0]}, index=idx)
    w = pd.DataFrame({"IMAB5": 1.0 - w_eq, "SP500": w_eq}, index=idx)
    every = {"monthly": 1, "quarterly": 3, "semiannual": 6, "anniversary": 12}
    kw = dict(exec="close", initial=INITIAL, min_change=0.05)
    if mode == "band":
        run = simulate(w, px, px, rebalance="threshold", threshold=THRESHOLD, **kw).gross
    else:
        if mode == "never":
            schedule = []
        elif mode in every:
            schedule = idx[every[mode]::every[mode]]
        else:
            m = 12 if mode == "dec" else int(mode.removeprefix("m"))
            schedule = idx[1:][idx[1:].month == m]
        run = simulate(w, px, px, rebalance="on_change", schedule=schedule, **kw).gross
    eq = run.equity
    ret = eq.pct_change().dropna()
    return {"acc": float(eq.iloc[-1] / INITIAL - 1), "cagr": float((eq.iloc[-1] / INITIAL) ** (12 / len(months)) - 1),
            "vol": float(ret.std(ddof=1) * np.sqrt(12)), "max_dd": float((eq / eq.cummax() - 1).min())}
