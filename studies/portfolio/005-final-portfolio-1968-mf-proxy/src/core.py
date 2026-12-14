"""Rules of study portfolio/005: the final portfolio (45 STACK / 35 GDE / 20 SMA200 slice) back to 1968, with the managed-futures leg of 1968-87 filled by a proxy.

The proxy is monthly (the Global Factor Premiums trend columns, a replica of the MLM index rule on commodities, currencies and rates), is chosen by its correlation with
KMLMSIM's excess return in 1988-2016, is calibrated three ways and is spread over the days of the month. The stack (SPY plus managed futures minus cash) is a synthetic
asset from 1968-04-01, and the portfolio runs on `oq_tools.core.sim.simulate`, the engine every study of the series uses.

Everything takes plain series or frames, so the tests run on synthetic data. Reading the store happens in `run.py`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.core import sim
from oq_tools.signals.trend import ma_signal
from oq_tools.validation.bootstrap import stationary_indices

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS = META["bars"]
O = tuple(META["proxy"]["validation_window_O"])             # months where the trend dataset and KMLM coexist
P = tuple(META["calibrations"]["P"])                        # the proxy era
WEAK = META["proxy"]["weak_threshold"]
MODES = ("C1", "C2", "C3")
COST = META["costs"]["base"]["turnover_bps_per_side"] / 1e4
TAX = 0.15                                                  # Law 14,754, the repository's convention (meta `costs.tax`)
W = META["portfolio"]["weights"]
INITIAL = 10_000.0
CRISES = {k: tuple(v) for k, v in META["crises"].items() if k != "measures"}


# ---- the proxy ---------------------------------------------------------------------------------------

def month_end(x: pd.Series | pd.DataFrame):
    """The last value of each calendar month, indexed by the calendar month end."""
    return x.resample("ME").last()


def to_month_end(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Dates of a monthly series stamped on the first of the month, moved to the end of the same month."""
    return index + pd.offsets.MonthEnd(0)


def oriented_signal(px: pd.DataFrame, skip: int = 0) -> pd.DataFrame:
    """+1 where the price of month t-1-skip is at or above the mean of the 12 months up to it, -1 below, NaN without 12 months or without a price; read at month t."""
    ma = px.rolling(12, min_periods=12).mean()
    sig = pd.DataFrame(np.where(px >= ma, 1.0, -1.0), index=px.index, columns=px.columns).where(ma.notna() & px.notna())
    return sig.shift(1 + skip)


def mlm_replica(spot_avg: pd.DataFrame, month_end_px: pd.DataFrame, excess: pd.DataFrame) -> pd.Series:
    """The MLM rule: the simple mean, over the markets with a signal and a return, of sign x return of the month.

    `spot_avg` are the monthly averages of the Pink Sheet (the signal skips one month: an average has artificial autocorrelation at the first lag), `month_end_px` the
    month-end currencies, `excess` the monthly excess returns over cash of the rate funds (traded on their own cumulative index). All indexed by the calendar month end."""
    idx = spot_avg.index.union(month_end_px.index).union(excess.index)
    parts = []
    for px, skip in ((spot_avg, 1), (month_end_px, 0)):
        if px.shape[1]:
            px = px.reindex(idx)
            parts.append(oriented_signal(px, skip) * (px / px.shift(1) - 1))
    if excess.shape[1]:
        ex = excess.reindex(idx)
        parts.append(oriented_signal((1 + ex.fillna(0.0)).cumprod().where(ex.notna()), 0) * ex)
    return pd.concat(parts, axis=1).mean(axis=1).rename("MLM_REP")


def fx_panel(dex: dict[str, pd.Series]) -> pd.DataFrame:
    """Month-end USD value of AUD, GBP, CAD, JPY, CHF and DEM from the daily H.10 series keyed by FRED code (DEXUSAL, DEXUSUK, DEXCAUS, DEXJPUS, DEXSZUS, DEXDNUS, DEXUSEU).

    CAD, JPY, CHF and DKK are quoted per dollar and inverted. DEM is DKK until 1999-01 inclusive (the euro has no December 1998) and EUR afterwards, chained by returns."""
    need = ["DEXUSAL", "DEXUSUK", "DEXCAUS", "DEXJPUS", "DEXSZUS", "DEXDNUS", "DEXUSEU"]
    missing = [c for c in need if c not in dex]
    if missing:
        raise ValueError(f"fx_panel needs the FRED series {missing}: read them with oq_data.store.read('indicator', code, provider='fred')")
    pos = {c: s[s > 0] for c, s in dex.items()}
    me = pd.DataFrame({"AUD": pos["DEXUSAL"], "GBP": pos["DEXUSUK"], "EUR": pos["DEXUSEU"], "CAD": 1 / pos["DEXCAUS"], "JPY": 1 / pos["DEXJPUS"],
                       "CHF": 1 / pos["DEXSZUS"], "DKK": 1 / pos["DEXDNUS"]}).sort_index().resample("ME").last()
    r = me.DKK.pct_change().where(me.index <= pd.Timestamp("1999-01-31"), me.EUR.pct_change())
    dem = me.DKK.iloc[0] * (1 + r.fillna(0.0)).cumprod()
    return me[["AUD", "GBP", "CAD", "JPY", "CHF"]].assign(DEM=dem).loc["1971-01-31":]


def gfp_candidates(gfp: pd.DataFrame, *, percent: bool = True) -> dict[str, pd.Series]:
    """`GFP_MA` (the multi-asset column) and `GFP_XEQ` (the mean of FI, COM and FX, skipping empty cells). The store keeps the dataset in percent: `percent` divides by 100."""
    g = gfp / 100.0 if percent else gfp
    return {"GFP_MA": g["MA"].rename("GFP_MA"), "GFP_XEQ": g[["FI", "COM", "FX"]].mean(axis=1).rename("GFP_XEQ")}


def kmlm_excess(kmlm: pd.Series, cash: pd.Series) -> pd.Series:
    """The monthly excess return of KMLMSIM over CASHX (month-end levels, pct change), from the second month-end of KMLMSIM."""
    m = month_end(pd.concat({"k": kmlm, "c": cash}, axis=1)).pct_change(fill_method=None)
    return (m["k"] - m["c"]).dropna().rename("KMLM")


def validate(cands: dict[str, pd.Series], k: pd.Series, spy_m: pd.Series, window: tuple[str, str] = O) -> dict:
    """Per candidate: months of the window, the correlation with `k` in it and to 2004-12, beta = cov(k, g) / var(g), and the share of the 12 worst months of SPY in
    the window where the sign of the candidate is the sign of `k`."""
    worst = spy_m.loc[slice(*window)].nsmallest(12).index
    out = {}
    for name, g in cands.items():
        j = pd.concat([g, k], axis=1, keys=["g", "k"]).loc[slice(*window)].dropna()
        if len(j) < 24:
            raise ValueError(f"{name} has {len(j)} months in {window[0]} to {window[1]} against KMLM: check the series and the window")
        early = j.loc[:"2004-12-31"]
        w = j.reindex(worst).dropna()
        out[name] = {"months_O": len(j), "corr_O": float(j.g.corr(j.k)), "corr_8804": float(early.g.corr(early.k)), "beta": float(j.k.cov(j.g) / j.g.var()),
                     "crisis_hit": float((np.sign(w.g) == np.sign(w.k)).mean())}
    return out


def select(v: dict, weak: float = WEAK) -> tuple[str, bool]:
    """The candidate with the highest correlation in O, and whether that correlation is below `weak`."""
    name = max(v, key=lambda c: v[c]["corr_O"])
    return name, bool(v[name]["corr_O"] < weak)


def calibrate(g: pd.Series, k: pd.Series, mode: str, o: tuple[str, str] = O, p: tuple[str, str] = P) -> pd.Series:
    """b = sigma_k(O) / sigma_g(O); C1 = mu_k(O) - b mu_g(O) + b g; C2 = b (g - mu_g(P)) + mu_k(O); C3 = b (g - mu_g(P)). Needs both series over O and the proxy over P."""
    both = pd.concat([g, k], axis=1, keys=["g", "k"]).loc[slice(*o)].dropna()
    if len(both) < 24:
        raise ValueError(f"calibration needs the proxy and KMLM over {o[0]} to {o[1]}: found {len(both)} common months")
    b = both.k.std() / both.g.std()
    if mode == "C1":
        return both.k.mean() - b * both.g.mean() + b * g
    gp = g.loc[slice(*p)].dropna()
    if gp.empty:
        raise ValueError(f"calibration {mode} needs the proxy over {p[0]} to {p[1]}: it has no month there")
    if mode == "C2":
        return b * (g - gp.mean()) + both.k.mean()
    if mode == "C3":
        return b * (g - gp.mean())
    raise ValueError(f"mode must be one of {MODES}, got {mode!r}")


def moments(x: pd.Series, window: tuple[str, str]) -> dict:
    """Mean and volatility a year (monthly x 12 and x sqrt 12), Sharpe and months of `x` over `window`."""
    v = x.loc[slice(*window)].dropna()
    return {"mean_yr": float(v.mean() * 12), "vol_yr": float(v.std() * np.sqrt(12)), "sharpe": float(v.mean() / v.std() * np.sqrt(12)), "months": int(len(v))}


def to_daily(x: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """The daily return that, compounded over the sessions of each month of `index`, gives the monthly return of `x` (empty where `x` has no month)."""
    per = index.to_period("M")
    n = pd.Series(1, index=index).groupby(per).transform("size").to_numpy()
    xm = x.copy()
    xm.index = xm.index.to_period("M")
    return pd.Series((1 + xm.reindex(per).to_numpy()) ** (1 / n) - 1, index=index)


# ---- the stack and the portfolio -----------------------------------------------------------------------

def stack68(r: pd.DataFrame, x_daily: pd.Series, *, base: str, split: str, mf_splice: str) -> pd.Series:
    """The level of SPY + managed futures - cash. `r` holds the daily returns SPY, KMLM, DBMF and CASH. From `base` (level 1) to `split` the return is SPY + `x_daily`; after
    `split` it is SPY + MF - CASH with MF = KMLM up to `mf_splice` (inclusive) and DBMF after it. The day `split` is the proxy's, the day `mf_splice` is KMLM's: never twice."""
    r = r.loc[base:]
    mf = r["KMLM"].where(r.index <= pd.Timestamp(mf_splice), r["DBMF"])
    daily = (r["SPY"] + x_daily.reindex(r.index)).where(r.index <= pd.Timestamp(split), r["SPY"] + mf - r["CASH"])
    if daily.iloc[1:].isna().any():
        bad = daily.index[daily.isna()][:3].strftime("%Y-%m-%d").tolist()
        raise ValueError(f"the stack has no return on {bad} and more: the proxy must cover {base} to {split} and KMLM/DBMF the rest")
    level = (1 + daily.fillna(0.0)).cumprod()
    return level / level.iloc[0]


def smfx_from(r: pd.DataFrame, start: str, mf_splice: str) -> pd.Series:
    """The legacy's SMFX: SPY + MF - cash from `start` (level 1), MF = KMLM up to `mf_splice` and DBMF after. The check of study section 5 compares it with `stack68` in period B."""
    r = r.loc[start:]
    mf = r["KMLM"].where(r.index <= pd.Timestamp(mf_splice), r["DBMF"])
    level = (1 + (r["SPY"] + mf - r["CASH"]).fillna(0.0)).cumprod()
    return level / level.iloc[0]


def slice_state(spy: pd.Series, n: int = 200, band: float = 0.02) -> pd.Series:
    """1 while SPY is on the risk-on side of its `n`-day SMA with a `band` tolerance (on above 1+band, off below 1-band, held between, off in the warm-up)."""
    return ma_signal(spy, n, kind="sma", enter=band, exit=band).astype(int)


def slice_weights(state: pd.Series, lag: int = 1, weight: float | None = None) -> pd.DataFrame:
    """Daily target of the slice: `weight` in UPROSIM while the state of `lag` sessions earlier is 1, in IEFSIM while it is 0 (lag 1: signal at the close of t, trade at t+1)."""
    w = W["slice"] if weight is None else weight
    held = state.shift(lag, fill_value=0).astype(float)
    return pd.DataFrame({"UPROSIM": w * held, "IEFSIM": w * (1.0 - held)})


def portfolio_weights(stack_col: str, slice_w: pd.DataFrame) -> pd.DataFrame:
    """45 `stack_col` / 35 GDESIM / the slice."""
    out = slice_w.copy()
    out[stack_col] = W["STACK"]
    out["GDESIM"] = W["GDESIM"]
    return out


def month_schedule(index: pd.DatetimeIndex, delay: int = 0) -> pd.DatetimeIndex:
    """The last session of each calendar month of `index` (the last one of the data is not a month end), `delay` sessions later."""
    key = index.to_period("M")
    last = np.flatnonzero(np.r_[key[1:] != key[:-1], False]) + delay
    return index[last[last < len(index)]]


def curves(weights: pd.DataFrame, px: pd.DataFrame, *, cost: float = COST, tax: float = TAX, schedule: pd.DatetimeIndex | None = None, start=None, end=None
           ) -> tuple[pd.Series, pd.Series]:
    """(net, gross) equity of the daily target `weights` over the price levels `px`: traded at the close of every day the target moves and of every day of `schedule`, `cost` a side,
    `tax` on the realised gain a year (the net curve). The engine of `oq_tools.core.sim`."""
    cols = [c for c in weights.columns if (weights[c] != 0).any()]
    res = sim.simulate(weights[cols], px[cols], px[cols], start=start, end=end, exec="close", cost=cost, min_change=0.0, schedule=schedule, tax_rate=tax, initial=INITIAL)
    return res.net.equity, res.gross.equity


# ---- the numbers ---------------------------------------------------------------------------------------

def last_of_month(nav: pd.Series) -> pd.Series:
    """The last value of each calendar month, stamped on the month's last observed session."""
    return nav.groupby(nav.index.to_period("M")).tail(1)


def calendar_returns(nav: pd.Series) -> dict[str, float]:
    """The return of each calendar year; the first year starts at the first value and the last ends at the last one (both may be partial)."""
    ye = nav.groupby(nav.index.year).last()
    prev = pd.concat([pd.Series([nav.iloc[0]], index=[ye.index[0] - 1]), ye]).shift(1).loc[ye.index]
    return {str(y): float(v) for y, v in (ye / prev - 1).items()}


def metrics(nav: pd.Series, cash: pd.Series) -> dict:
    """CAGR (days / 365.25), CAGR over cash, maximum daily drawdown, Sharpe of the month-end excess over cash x sqrt 12, the worst calendar year and the growth of 10,000."""
    if len(nav) < 30:
        raise ValueError(f"metrics needs a curve of at least 30 sessions, got {len(nav)}")
    years = (nav.index[-1] - nav.index[0]).days / 365.25
    c = cash.reindex(nav.index)
    m = last_of_month(nav)
    ex = m.pct_change().dropna() - c.reindex(m.index).pct_change().dropna()
    cal = calendar_returns(nav)
    worst = min(cal, key=cal.get)
    return {"cagr": float((nav.iloc[-1] / nav.iloc[0]) ** (1 / years) - 1),
            "cagr_x_cash": float(((nav.iloc[-1] / nav.iloc[0]) / (c.iloc[-1] / c.iloc[0])) ** (1 / years) - 1),
            "mdd": float((nav / nav.cummax() - 1).min()), "sharpe": float(ex.mean() / ex.std() * np.sqrt(12)),
            "worst_year": [int(worst), float(cal[worst])], "growth_10k": float(INITIAL * nav.iloc[-1] / nav.iloc[0]), "years": float(years)}


def crash(nav: pd.Series, a: str, b: str) -> float:
    """The worst peak-to-trough fall inside the window [a, b] (a negative fraction)."""
    s = nav.loc[a:b]
    if s.empty:
        raise ValueError(f"no observation between {a} and {b}")
    return float((s / s.cummax() - 1).min())


def window_return(nav: pd.Series, a: str, b: str) -> float:
    """The return from the last close before `a` to the last close on or before `b`."""
    before = nav.loc[nav.index < pd.Timestamp(a)]
    inside = nav.loc[:b]
    if before.empty or inside.index[-1] < pd.Timestamp(a):
        raise ValueError(f"the curve has no close before {a} or none inside the window ending {b}")
    return float(inside.iloc[-1] / before.iloc[-1] - 1)


def rolling_cagr(nav: pd.Series, years: int = 10) -> pd.Series:
    """The CAGR of the month-end values `years` years apart, indexed by the end month."""
    m = last_of_month(nav)
    return ((m / m.shift(12 * years)) ** (1 / years) - 1).dropna()


def leg_attribution(window_returns: dict[str, float], weights: dict[str, float]) -> dict:
    """Weight x window return of each leg, and their sum: an approximate attribution (the legs are not rebalanced inside the window), descriptive."""
    legs = {k: {"weight": weights[k], "window_return": window_returns[k], "contribution": weights[k] * window_returns[k]} for k in weights}
    legs["sum"] = sum(v["contribution"] for v in legs.values())
    return legs


def monthly_log(nav: pd.Series) -> pd.Series:
    """The monthly log return, the first session of the curve as the base (the first month is partial)."""
    m = last_of_month(nav)
    if m.index[0] != nav.index[0]:
        m = pd.concat([nav.iloc[:1], m])
    return np.log(m).diff().dropna()


def resamples(n: int, reps: int, block_mean: float, seed: int) -> np.ndarray:
    """`reps` stationary-bootstrap index vectors of length `n`."""
    rng = np.random.default_rng(seed)
    return np.stack([stationary_indices(n, n, block_mean, rng) for _ in range(reps)])


def p_better(d: np.ndarray, idx: np.ndarray) -> float:
    """The share of resamples whose summed difference is above zero."""
    return float((d[idx].sum(axis=1) > 0).mean())


def bootstrap_diff(d: np.ndarray, idx: np.ndarray) -> dict:
    """The difference in points a year (expm1(mean x 12) x 100) and P(better)."""
    return {"diff_pp_yr": float(np.expm1(d.mean() * 12) * 100), "p_better": p_better(d, idx)}


# ---- the verdicts --------------------------------------------------------------------------------------

def verdicts(s: dict, bars: dict = BARS) -> dict:
    """H0 to H9 from the measured numbers of a summary (`proxy`, `rebuilt`, `gates`) and the registered bars: {H: {"value": ..., "bar": ..., "status": "pass" | "fail" | "descriptive"}}.
    With a weak proxy H1 to H4 are descriptive."""
    px, rb = s["proxy"], s["rebuilt"]
    st, cr, bt = rb["stats"], rb["crises"], rb["bootstrap_A"]
    weak = bool(px["weak"])
    out = {}

    def put(h: str, value: dict, ok: bool, *, descriptive: bool = False) -> None:
        out[h] = {"value": value, "bar": bars[h.lower()], "status": "descriptive" if descriptive else ("pass" if ok else "fail")}

    b = bars["h0"]
    corr = px["validation"][px["selected"]]["corr_O"]
    put("H0", {"selected": px["selected"], "corr_O": corr, "weak": weak}, px["selected"] == b["selected"] and corr >= b["corr_min"])
    b = bars["h1"]
    a, spy = st["A"]["PORT_" + b["calibration"]], st["A"]["SPY"]
    put("H1", {"sharpe": a["sharpe"], "sharpe_spy": spy["sharpe"], "mdd": a["mdd"], "mdd_spy": spy["mdd"]}, a["sharpe"] > spy["sharpe"] and a["mdd"] > spy["mdd"], descriptive=weak)
    b = bars["h2"]
    p = bt[b["calibration"]][b["reference"]]["p_better"]
    put("H2", {"p_better": p}, p >= b["p_better_min"], descriptive=weak)
    b = bars["h3"]
    falls = {m: cr["PORT_" + m][b["crisis"]]["fall"] for m in b["calibrations"]}
    put("H3", {"falls": falls, "spy": cr["SPY"][b["crisis"]]["fall"]}, all(v > cr["SPY"][b["crisis"]]["fall"] for v in falls.values()), descriptive=weak)
    b = bars["h4"]
    put("H4", {"cagr": st["A"]["PORT_" + b["calibration"]]["cagr"], "cagr_no_mf": st["A"][b["cagr_above"]]["cagr"]},
        st["A"]["PORT_" + b["calibration"]]["cagr"] > st["A"][b["cagr_above"]]["cagr"], descriptive=weak)
    b = bars["h5"]
    c, c_spy = cr["PORT_" + b["calibration"]][b["crisis"]], cr["SPY"][b["crisis"]]
    gap_pp = (c_spy["fall"] - c["fall"]) * 100
    put("H5", {"fall": c["fall"], "fall_spy": c_spy["fall"], "gap_pp": gap_pp, "window": c["window"], "window_spy": c_spy["window"]},
        gap_pp >= b["fall_deeper_than_spy_pp_min"] and c["window"] < c_spy["window"])
    b = bars["h6"]
    c, c_spy = cr["PORT_" + b["calibration"]][b["crisis"]], cr["SPY"][b["crisis"]]
    share = rb["slice_on_share"][b["crisis"]]
    put("H6", {"fall": c["fall"], "fall_spy": c_spy["fall"], "slice_on_share": share}, c["fall"] < c_spy["fall"] and share >= b["slice_on_share_min"])
    b = bars["h7"]
    put("H7", {"cagr": st["A"]["PORT_" + b["calibration"]]["cagr"], "cagr_no_mf": st["A"][b["cagr_not_above"]]["cagr"]},
        st["A"]["PORT_" + b["calibration"]]["cagr"] <= st["A"][b["cagr_not_above"]]["cagr"])
    b = bars["h8"]
    t, spy = st["T"]["PORT_" + b["calibration"]], st["T"]["SPY"]
    put("H8", {"cagr": t["cagr"], "cagr_spy": spy["cagr"], "mdd": t["mdd"], "mdd_spy": spy["mdd"]}, t["cagr"] > spy["cagr"] and t["mdd"] > spy["mdd"])
    b = bars["h9"]
    n = s["gates"][b["series"]]["required_passed"]
    put("H9", {"required_passed": n}, n <= b["required_gates_max_passed"])
    return out
