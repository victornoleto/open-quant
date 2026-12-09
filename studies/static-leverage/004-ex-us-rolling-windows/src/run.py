"""Study static-leverage/004: US against ex-US stocks in rolling windows, 1970-2026, and the global 60/30/10 as an applied test.

`uv run python studies/static-leverage/004-ex-us-rolling-windows/src/run.py` writes results/ and assets/ and prints the verdicts.
Bars, gates, dates and the family come from meta.yaml, written before the first run. The rolling section (VTI, VXUS, VT, SPY and
four VTI/VXUS mixes, month-end entries, no cost) comes in two versions: *parity* (the draft's own simulated series, no splice, to
2026-09-30) and *rebuilt* (real funds spliced onto the simulated ones, to the last complete month), the base. The applied section
(the six 2000-2026 portfolios of the 60/30/10 test) goes through the simulator, monthly, 5 bps a side.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_data import store
from oq_tools.core import sim
from oq_tools.core.backtest import load_prices
from oq_tools.core.relative import relative_equity, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.bootstrap import sharpe_diff
from oq_tools.validation.gates import REQUIRED, run_gates

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
C7 = C.load_007()
C5 = C7.load_005()
P3 = C5.load_003()
L4 = C.load_004()


def _load_run_005():
    """The headline helper of study static-leverage/002's run, loaded from its file (not copied)."""
    spec = importlib.util.spec_from_file_location("run_005", STUDY.parents[1] / "static-leverage/002-beat-spy-static-stacks" / "src" / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


R5 = _load_run_005()
BARS = META["bars"]
HORIZONS = tuple(BARS["horizons"])
SEED = META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TICKERS = sorted(set(META["datasets"]["tickers"]) | set(C7.META["datasets"]["tickers"]))
PANEL_START, PANEL_END = "1969-12-31", str(META["rolling"]["panel"]["end"])
PARITY_END = str(META["parity"]["draft"]["window"][1])
LEGACY_END = "2026-09-30"
US_WEIGHTS = META["datasets"]["vt_proxy"]["us_weight"], *META["datasets"]["vt_proxy"]["robustness"]
ROLL = ("VTI", "VXUS", "VT", "M80_20", "M60_40", "M40_60", "M20_80", "SPY")
APPLIED = tuple(C.APPLIED) + ("SPY", "VT")
GATED = ("G60", "G60_GDE30", "US_MIRROR", "MIRROR_GDE30", "CURRENT", "SPY")
STACKED = META["stacked_section"]["funds"]
BENCH = "SPY"
INITIAL = 10_000.0

# What the unpublished draft printed. Window 1969-12-31 to 2026-09-30, the reference site's simulated series with no expense ratio,
# yearly rebalanced VTI/VXUS mixes, monthly entries; Sharpe over T-bills with monthly returns; maximum drawdown from daily closes.
DRAFT = {
    "scoreboard": {  # share of windows (1, 10, 20, 30 years): VXUS and VT CAGR above SPY, VXUS Sharpe above SPY, VXUS drawdown smaller than SPY's
        "VXUS_cagr": {1: 0.42, 10: 0.40, 20: 0.11, 30: 0.0}, "VT_cagr": {1: 0.42, 10: 0.43, 20: 0.16, 30: 0.01},
        "VXUS_sharpe": {1: 0.42, 10: 0.34, 20: 0.08, 30: 0.0}, "VXUS_dd": {1: 0.28, 10: 0.16, 20: 0.11, 30: 0.10},
        "VTI_10": (0.53, 0.43, 0.01), "M80_20_10": (0.46, 0.50, 0.24), "M60_40_10": (0.46, 0.48, 0.31)},
    "independent": {1: 56.7, 10: 5.7, 20: 2.8, 30: 1.9},
    "ratio_vxus": {1: (0.96, 0.83, 1.18), 10: (0.83, 0.44, 1.46), 20: (0.59, 0.42, 1.03), 30: (0.55, 0.24, 0.73)},   # median, P10, P90 of the wealth ratio against SPY
    "ratio_vt_median": {10: 0.95, 20: 0.78, 30: 0.75},
    "final_10k": {"SPY": 3.93e6, "VTI": 3.85e6, "VT": 2.26e6, "VXUS": 1.21e6},
    "vxus_over_vti": {"peak": 2.30, "peak_month": "1988-11", "now": 0.32},
    "premium": {"VTI-VXUS 1970-2026": (0.020, -0.017, 0.057, 0.28, 153), "VTI-VXUS 1970-1997": (0.011, -0.057, 0.075, 0.74, None),
                "VTI-VXUS 1998-2026": (0.029, -0.006, 0.061, 0.09, 33), "VTI-VT 1970-2026": (0.009, -0.011, 0.029, 0.35, 207),
                "VTI-VXUS 1994-2026": (0.046, 0.009, 0.081, 0.01, 15)},
    "mixes": {  # change against 100% VTI in points a year: median 10y, P10 10y, P10 30y, median 30y
        "M80_20": (-0.4, 0.3, -0.8, -0.3), "M60_40": (-0.9, -0.2, -1.7, -0.7), "M40_60": (-1.4, -0.6, -2.7, -1.1), "M20_80": (-2.0, -1.6, -3.7, -1.7),
        "VXUS": (-2.7, -2.7, -4.8, -2.4)},
    "drawdown": {"VTI": -0.55, "SPY": -0.55, "VT": -0.58, "VXUS": -0.61},
    "correlation": {"1970": 0.52, "1980": 0.50, "1990": 0.51, "2000": 0.85, "2010": 0.85, "2020": 0.86, "last": 0.72},
    "cape": {"terciles_n": (187, 187, 188), "terciles_median": (-0.015, 0.074, 0.026), "terciles_us_wins": (0.38, 0.83, 0.63), "spearman": 0.17, "ge35_n": 34, "ge35_median": -0.027},
}
# The legacy study of the applied test (global-60-30-10, status dead-end), 1999-12-31 to 2026-09-30, monthly, 5 bps, before the Brazilian
# tax: CAGR, Sharpe, maximum drawdown (the legacy study's "current" portfolio is CURRENT here and its "beta only" one is G60_BETA).
LEGACY_GLOBAL = {"SPY": (0.0834, 0.48, -0.551), "VT": (0.0708, 0.39, -0.584), "CURRENT": (0.1492, 0.68, -0.413), "G60_BETA": (0.0922, 0.48, -0.537),
                 "G60": (0.1010, 0.52, -0.529), "G60_GDE30": (0.1193, 0.61, -0.505), "MIRROR_GDE30": (0.1288, 0.67, -0.473)}
LEGACY_DECISIONS = {"CURRENT_to_G60_after_tax": -0.043, "CURRENT_to_G60_before_tax": -0.0482, "MIRROR_GDE30_to_G60_GDE30_after_tax": -0.010}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def prices() -> pd.DataFrame:
    return load_prices(TICKERS)


# ---- the long panel ---------------------------------------------------------------------------------

def panel(px: pd.DataFrame, kind: str, end: str, us_weight: float | None = None) -> pd.DataFrame:
    """Daily levels (1 on 1969-12-31) of VTI, VXUS, VT, SPY, CASH (CASHX) and INFL on their common sessions up to `end`. `kind`
    "spliced": the real funds on their simulated series; "sim": the simulated series alone (VT is always the proxy before 2008)."""
    w = us_weight if us_weight is not None else US_WEIGHTS[0]
    vti, vxus = px["VTISIM"].dropna(), px["VXUSSIM"].dropna()
    if kind == "spliced":
        vti = P3.splice(px["VTI"].dropna(), vti.pct_change())
        vxus = P3.splice(px["VXUS"].dropna(), vxus.pct_change())
        vt = L4.build_vt(px, w)
    else:
        us, ex = px["VTISIM"].dropna().pct_change(), px["VXUSSIM"].dropna().pct_change()
        start = max(us.index[0], ex.index[0])
        vt = (1 + L4.vt_proxy(us, ex, w).loc[start:].fillna(0.0)).cumprod()
    df = pd.concat({"VTI": vti, "VXUS": vxus, "VT": vt, "SPY": px["SPYSIM"].dropna(), "CASH": px["CASHX"].dropna(), "INFL": px["INFLATION"].dropna()},
                   axis=1, sort=True).dropna().loc[PANEL_START:end]
    return df / df.iloc[0]


def curves(df: pd.DataFrame) -> dict:
    """The eight rolling levels: the funds, VT, SPY and the yearly rebalanced mixes (no cost)."""
    r = df[["VTI", "VXUS"]].pct_change()
    out = {n: df[n] for n in ("VTI", "VXUS", "VT", "SPY")}
    for name, w in C.MIXES.items():
        if name not in out:
            out[name] = C.mix_levels(r["VTI"], r["VXUS"], w, "Y")
    return {n: out[n] for n in ROLL}


def headline(level: pd.Series, cash: pd.Series, pos: np.ndarray) -> dict:
    """CAGR, volatility, maximum drawdown (daily) and Sharpe (daily, in excess of CASHX), plus the Sharpe of the monthly excess returns
    (the draft's convention) and the final value of 10,000."""
    h = R5.headline(INITIAL * level, cash)
    lm, cm = level.to_numpy()[pos], cash.to_numpy()[pos]
    ex = lm[1:] / lm[:-1] - cm[1:] / cm[:-1]
    h["sharpe_monthly"] = float(ex.mean() / ex.std(ddof=1) * np.sqrt(12))
    h["final_10k"] = float(INITIAL * level.iloc[-1])
    return h


def scoreboard(wins: dict, bench: str, years: float) -> dict:
    """Against `bench`, per fund and horizon: windows, independent windows, share with the CAGR above, the Sharpe above and the drawdown
    shallower, and the distribution of the wealth ratio."""
    out = {}
    for name, per in wins.items():
        if name == bench:
            continue
        out[name] = {}
        for h, w in per.items():
            b = wins[bench][h]
            ratio = pd.Series(((1 + w["cagr"]) / (1 + b["cagr"])) ** h)
            out[name][str(h)] = {"n_windows": int(len(w)), "independent": round(years / h, 1), "share_cagr": C.share_above(w["cagr"], b["cagr"]),
                                 "share_sharpe": C.share_above(w["sharpe"], b["sharpe"]), "share_dd_smaller": C.share_above(w["max_drawdown"], b["max_drawdown"]),
                                 "cagr_gap": C.distribution(w["cagr"] - b["cagr"]), "ratio": C.distribution(ratio)}
    return out


def mix_deltas(wins: dict) -> dict:
    """Each mix against 100% VTI, per horizon. `cagr_median` is the median of the paired differences (the draft's median); `*_level` compare a percentile of the mix's own distribution with the same percentile of
    VTI's (the floor the registered H4 and the draft read: "the 10th percentile is above it"); the others are percentiles of the paired
    differences, window by window."""
    out = {}
    for name in ("M80_20", "M60_40", "M40_60", "M20_80", "VXUS"):
        out[name] = {}
        for h in HORIZONS:
            w, v = wins[name][h], wins["VTI"][h]
            dc, ds = w["cagr"] - v["cagr"], w["sharpe"] - v["sharpe"]
            out[name][str(h)] = {"cagr_median": float(dc.median()), "cagr_p10": float(dc.quantile(0.10)), "sharpe_p10": float(ds.quantile(0.10)),
                                 "cagr_median_level": float(w["cagr"].median() - v["cagr"].median()), "cagr_p10_level": float(w["cagr"].quantile(0.10) - v["cagr"].quantile(0.10)),
                                 "sharpe_p10_level": float(w["sharpe"].quantile(0.10) - v["sharpe"].quantile(0.10)), "share_ahead": float((dc > 0).mean())}
    return out


def episode(level: pd.Series, months: bool = False) -> dict:
    """The worst drawdown of a level series: depth, peak, trough and recovery dates (None if not recovered), and the months from the
    peak to the recovery (to the end when it has not recovered). `months` says the series is already at month ends."""
    dd = level / level.cummax() - 1
    trough = dd.idxmin()
    peak = level.loc[:trough].idxmax()
    after = level.loc[trough:]
    rec = after[after >= level.loc[peak]]
    recovery = rec.index[0] if len(rec) else None
    end = recovery if recovery is not None else level.index[-1]
    return {"depth": float(dd.min()), "peak": str(peak.date()), "trough": str(trough.date()), "recovery": None if recovery is None else str(recovery.date()),
            "months_peak_to_recovery": round((end - peak).days / 30.4375), "recovered": recovery is not None}


def gap_series(lm: pd.DataFrame, a: str, b: str) -> pd.Series:
    """Monthly gap of log returns, log(1 + r_a) - log(1 + r_b), indexed by the month end."""
    return (lm[a] - lm[b]).dropna()


def premium(lm: pd.DataFrame) -> dict:
    out = {}
    for us, ex, a, b, tag in (("VTI", "VXUS", "1970-01", "2026-10", "VTI-VXUS 1970-2026"), ("VTI", "VXUS", "1970-01", "1997-12", "VTI-VXUS 1970-1997"),
                              ("VTI", "VXUS", "1998-01", "2026-10", "VTI-VXUS 1998-2026"), ("VTI", "VXUS", "1994-01", "2026-10", "VTI-VXUS 1994-2026"),
                              ("VTI", "VT", "1970-01", "2026-10", "VTI-VT 1970-2026")):
        g = gap_series(lm, us, ex)
        g = g[(g.index.to_period("M") >= a) & (g.index.to_period("M") <= b)]
        out[tag] = {**C.premium_bootstrap(g, META["bars"]["h2"]["block_mean_months"], META["bars"]["h2"]["draws"], SEED), "post_hoc": tag.endswith("1994-2026")}
    return out


def rolling_block(df: pd.DataFrame, cape: pd.Series | None, full: bool = True) -> tuple[dict, dict]:
    """Everything of the rolling section for one panel."""
    pos = C.month_ends(df.index)
    cash = df["CASH"]
    lv = curves(df)
    years = (df.index[-1] - df.index[0]).days / 365.25
    wins = {n: {h: C.window_stats(lv[n], cash, pos, h) for h in HORIZONS} for n in lv}
    out = {"window": [str(df.index[0].date()), str(df.index[-1].date())], "years": round(years, 2), "n_months": int(len(pos) - 1),
           "headline": {n: headline(lv[n], cash, pos) for n in lv},
           "scoreboard": {b: scoreboard(wins, b, years) for b in ("SPY", "VT")}}
    out["mix_deltas"] = mix_deltas(wins)
    lm = pd.DataFrame({n: np.log(lv[n].iloc[pos]).diff().to_numpy() for n in lv}, index=df.index[pos]).iloc[1:]
    extra = {"df": df, "pos": pos, "lv": lv, "wins": wins, "lm": lm}
    if not full:
        return out, extra
    out["premium"] = premium(lm)
    gap10 = (wins["VTI"][10]["cagr"] - wins["VXUS"][10]["cagr"])
    reg = C.regimes(gap10, BARS["regime_min_starts"])
    out["leadership"] = {"regimes": [{**r, "start": str(r["start"].date()), "end": str(r["end"].date()), "leader": "US" if r["sign"] > 0 else "ex-US"} for r in reg],
                         "last_start": str(gap10.index[-1].date()), "last_gap": float(gap10.iloc[-1]), "us_ahead_share": float((gap10 > 0).mean()), "n": int(len(gap10))}
    ye = pd.Series(np.arange(len(df)), df.index).groupby(df.index.year).max()
    yl = {n: lv[n].iloc[ye.to_numpy()] for n in ("VTI", "VXUS")}
    yr = {n: yl[n].pct_change() for n in yl}
    yr = pd.DataFrame(yr).iloc[1:]
    yr.index = yr.index.year
    full_years = yr.loc[:df.index[-1].year - 1] if df.index[-1].month < 12 else yr
    out["calendar"] = {"n_years": int(len(full_years)), "vxus_ahead": int((full_years["VXUS"] > full_years["VTI"]).sum()), "first": int(full_years.index[0]), "last": int(full_years.index[-1])}
    last12 = {n: float(lv[n].iloc[-1] / lv[n].iloc[pos[-13]] - 1) for n in ("VTI", "VXUS")}
    out["last_12_months"] = {**last12, "end": str(df.index[-1].date())}
    ratio = lv["VXUS"] / lv["VTI"]
    out["vxus_over_vti"] = {"peak": float(ratio.max()), "peak_date": str(ratio.idxmax().date()), "now": float(ratio.iloc[-1]), "now_date": str(df.index[-1].date())}
    out["wealth_10k"] = {n: float(INITIAL * lv[n].iloc[-1]) for n in ("SPY", "VTI", "VT", "VXUS")}
    # drawdowns, nominal (daily) and real (month-end, deflated by INFLATION)
    real = {n: (lv[n] / df["INFL"]).iloc[pos] for n in ("VTI", "SPY", "VT", "VXUS")}
    out["drawdowns"] = {n: {"nominal": episode(lv[n]), "real": episode(real[n])} for n in ("VTI", "SPY", "VT", "VXUS")}
    # correlation of the monthly returns
    r = pd.DataFrame({n: lv[n].iloc[pos].pct_change() for n in ("VTI", "VXUS")}).dropna()
    roll = r["VTI"].rolling(36).corr(r["VXUS"]).dropna()
    out["correlation"] = {"by_decade": {str(d): float(v) for d, v in roll.groupby(roll.index.year // 10 * 10).mean().items()}, "last": float(roll.iloc[-1]),
                          "last_date": str(roll.index[-1].date()), "full_sample": float(r["VTI"].corr(r["VXUS"])), "window_months": 36}
    extra["corr36"] = roll
    extra["gap10"] = gap10
    if cape is not None:
        out["cape"], extra["cape_pts"] = cape_block(gap10, cape)
    return out, extra


def cape_block(gap10: pd.Series, cape: pd.Series) -> tuple[dict, pd.DataFrame]:
    c = pd.Series(C.cape_at(cape, gap10.index), gap10.index)
    d = pd.DataFrame({"cape": c, "gap": gap10}).dropna()
    d["tercile"] = pd.qcut(d["cape"], 3, labels=False)
    terc = []
    for k in range(3):
        g = d[d["tercile"] == k]
        terc.append({"n": int(len(g)), "cape_min": float(g["cape"].min()), "cape_max": float(g["cape"].max()), "median_gap": float(g["gap"].median()), "us_wins": float((g["gap"] > 0).mean())})
    hi = d[d["cape"] >= 35]
    return ({"n": int(len(d)), "terciles": terc, "spearman": float(d["cape"].corr(d["gap"], method="spearman")),
             "ge35": {"n": int(len(hi)), "first": str(hi.index[0].date()) if len(hi) else None, "last": str(hi.index[-1].date()) if len(hi) else None,
                      "ex_us_wins": float((hi["gap"] < 0).mean()) if len(hi) else None, "median_gap": float(hi["gap"].median()) if len(hi) else None, "post_hoc": True},
             "latest": {"date": str(cape.index[-1].date()), "cape": float(cape.iloc[-1])}}, d)


def vxussim_lag(px: pd.DataFrame) -> dict:
    """Correlation of the daily returns of VTISIM with VXUSSIM lagged by -1, 0 and +1 day, in three periods."""
    r = pd.concat([px["VTISIM"].dropna().pct_change(), px["VXUSSIM"].dropna().pct_change()], axis=1, keys=["us", "ex"], sort=True).dropna()
    out = {}
    for a, b in (("1970", "1989"), ("1990", "2007"), ("2008", "2026")):
        s = r.loc[a:b]
        out[f"{a}-{b}"] = [float(s["us"].corr(s["ex"].shift(k))) for k in (-1, 0, 1)]
    return out


# ---- the applied portfolios -------------------------------------------------------------------------

def applied_funds(px: pd.DataFrame, mom: pd.Series, spmo_alpha: bool = True) -> tuple[pd.DataFrame, dict]:
    """The fund frame of the applied test on its common sessions: study static-leverage/003's funds plus VXUS, VT, IEF, RSIT, IDMO, AVDV, AVEM and the SMA sleeve.
    `spmo_alpha` False drops the intercept of the SPMO proxy (study static-leverage/003's sensitivity)."""
    rules = C7.er_rules(px)
    er_pre = {f: r["deducted"] for f, r in rules.items()}
    spmo_fit = C7.fit_spmo(px["SPYSIM"].dropna(), px["SPMO"].dropna(), mom, "2015-10-13", "2026-09-30")
    base = C7.build_funds(px, mom, er_pre, spmo_fit, spmo_alpha)
    idx = base.index
    if idx[0] != pd.Timestamp(str(META["datasets"]["start"]["applied"])):
        raise ValueError(f"the funds start on {idx[0].date()}, not on the registered base day {META['datasets']['start']['applied']}")
    vxus = P3.splice(px["VXUS"].dropna(), px["VXUSSIM"].dropna().pct_change())
    vt = L4.build_vt(px, US_WEIGHTS[0])
    ief = P3.splice(px["IEF"].dropna(), px["IEFSIM"].dropna().pct_change())
    er = META["costs"]["er"]
    r_vx = vxus.pct_change()
    fund = {n: base[n] for n in ("SPY", "RSST", "GDE", "AVUV", "SPMO", "UPRO", "TBILL")}
    on = lambda s: (s.reindex(idx).ffill() / s.reindex(idx).ffill().iloc[0])  # noqa: E731
    fund["VXUS"], fund["VT"], fund["IEF"] = on(vxus), on(vt), on(ief)
    rsit = C.rsit_proxy(fund["VXUS"].pct_change(), fund["RSST"].pct_change(), fund["SPY"].pct_change())
    fund["RSIT"] = (1 + rsit.fillna(0.0)).cumprod()
    fund["IDMO"] = on(C.beta_fund(px["IDMO"].dropna(), r_vx, er["IDMO"], start="2016-03-21"))
    fund["AVDV"] = on(C.beta_fund(px["AVDV"].dropna(), r_vx, er["AVDV"]))
    fund["AVEM"] = on(C.beta_fund(px["AVEM"].dropna(), r_vx, er["AVEM"]))
    spy_long = px["SPYSIM"].dropna().loc["1997-01-01":]
    upro_r = fund["UPRO"].pct_change().reindex(spy_long.index).fillna(0.0)
    ief_r = fund["IEF"].pct_change().reindex(spy_long.index).fillna(0.0)
    sl = META["funds"]["SLEEVE"]
    sr = C.sleeve_returns(spy_long, upro_r, ief_r, SMA_N, SMA_BAND, COST).reindex(idx)
    fund["SLEEVE"] = (1 + sr.fillna(0.0)).cumprod()
    on_state = C.sleeve_state(spy_long, SMA_N, SMA_BAND).shift(1, fill_value=False).reindex(idx)
    out = pd.DataFrame(fund)
    if out.isna().any().any():
        raise ValueError(f"the applied funds have gaps: {out.isna().sum()[out.isna().sum() > 0].to_dict()}")
    return out / out.iloc[0], {"er_pre": er_pre, "spmo_fit": spmo_fit, "sleeve_rule": sl, "avem_first": str(px["AVEM"].dropna().index[0].date()),
                     "sleeve_on_share": float(on_state.mean()), "sleeve_switches": int((on_state != on_state.shift(1)).iloc[1:].sum())}


SMA_N, SMA_BAND = 200, 0.02


def simulate_weights(weights: dict, funds: pd.DataFrame, cost: float, *, freq: str = "M", d1: bool = False) -> pd.Series:
    px = funds[list(weights)]
    w = pd.DataFrame(weights, px.index)
    schedule = P3.period_ends(px.index, freq)
    if d1:
        schedule = P3.next_session(px.index, schedule)
    return sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, initial=INITIAL).gross.equity


def curve(name: str, funds: pd.DataFrame, cost: float, **kw) -> pd.Series:
    if name in ("SPY", "VT"):
        return R5.equity(funds[name].pct_change())
    return simulate_weights(C.APPLIED[name], funds, cost, **kw)


def variants(name: str, funds: pd.DataFrame) -> dict:
    out = {"base": curve(name, funds, COST)}
    if name in ("SPY", "VT"):
        return out
    out.update({"no_cost": curve(name, funds, 0.0)})
    out.update({f"cost_{m}x": curve(name, funds, COST * m) for m in META["costs"]["stress"]})
    out.update({"d_plus_1": curve(name, funds, COST, d1=True), "yearly_rebalance": curve(name, funds, COST, freq="Y"), "daily_rebalance": curve(name, funds, COST, freq="D")})
    return out


def stress_returns(eq: pd.Series) -> dict:
    out = {}
    for name, (a, b) in BARS["stress"].items():
        a, b = pd.Timestamp(str(a)), pd.Timestamp(str(b))
        before = eq.loc[:a - pd.Timedelta(days=1) if (a.month, a.day) == (1, 1) else a]
        out[name] = None if before.empty or eq.index[0] > a else float(eq.loc[:b].iloc[-1] / before.iloc[-1] - 1)
    return out


def sub_periods(eq: pd.Series, bench: pd.Series, cash: pd.Series) -> dict:
    out = {}
    for name, (a, b) in BARS["sub_periods"].items():
        cut = slice(str(a), None if b is None else str(b))
        e, bm = eq.loc[cut], bench.loc[cut]
        h, hb = R5.headline(e, cash), R5.headline(bm, cash)
        out[name] = {**h, "cagr_gap": h["cagr"] - hb["cagr"], "drawdown_gap": h["max_drawdown"] - hb["max_drawdown"]}
    return out


def applied_head(eq: pd.Series, bench: pd.Series, cash: pd.Series) -> dict:
    h = R5.headline(eq, cash)
    h["calmar"] = h["cagr"] / abs(h["max_drawdown"]) if h["max_drawdown"] else None
    h["worst_vs_spy"] = float(relative_equity(eq, bench).min() - 1)
    return h


def applied_block(funds: pd.DataFrame, info: dict) -> tuple[dict, dict]:
    cash = funds["TBILL"]
    allc = {n: variants(n, funds) for n in APPLIED}
    bench = allc[BENCH]["base"]
    bh = R5.headline(bench, cash)
    cfg = {k: v for k, v in META["validation"].items() if k != "pbo"}
    pbo_mat = np.column_stack([allc[n]["base"].pct_change().fillna(0.0).to_numpy() for n in APPLIED])
    out = {"window": [str(funds.index[0].date()), str(funds.index[-1].date())], "strategies": {}}
    for n in APPLIED:
        eq = allc[n]["base"]
        item = {"headline": applied_head(eq, bench, cash), "stress": stress_returns(eq), "sub_periods": sub_periods(eq, bench, cash),
                "robustness": {v: {**R5.headline(cv, cash), "end_multiple": float(cv.iloc[-1] / cv.iloc[0])} for v, cv in allc[n].items()}}
        if n in C.APPLIED:
            item["weights"] = C.APPLIED[n]
        if n != BENCH:
            item["dual_vs_spy"] = R5.dual(item["headline"], bh)
            item["telltale"] = {str(h): telltale(windows(eq, bench, h, warmup=BARS["warmup"]), h) for h in BARS["rolling_windows_years"]}
        if n in GATED:
            g = run_gates(eq, config=META["validation"], seed=SEED, rerun=lambda m, n=n: curve(n, funds, COST * m), pbo_returns=pbo_mat)
            item["gates"] = {"passes": g["passes"], "overall_pass": all(g["passes"].get(x, False) for x in REQUIRED), "detail": g["gates"]}
        out["strategies"][n] = item
    ex = lambda n: P3.excess_returns(allc[n]["base"], cash)  # noqa: E731
    out["h7_sharpe_diff"] = {f"{a} vs {b}": sharpe_diff(ex(a), ex(b), seed=SEED) for a, b in BARS["h7"]["pairs"]}
    out["relative_10y"] = {f"{a} vs {b}": telltale(windows(allc[a]["base"], allc[b]["base"], 10, warmup=BARS["warmup"]), 10) for a, b in (("G60", "US_MIRROR"), ("G60", "CURRENT"), ("G60", "SPY"), ("G60", "VT"))}
    out["info"] = {"er_pre": info["er_pre"], "avem_first": info["avem_first"], "spmo_alpha_per_year": info["spmo_fit"]["alpha_per_year"], "spmo_beta": info["spmo_fit"]["beta"],
                   "sleeve_rule": info["sleeve_rule"]}
    out["sleeve"] = {**sleeve_summary(funds), "share_days_on_upro": info["sleeve_on_share"], "switches": info["sleeve_switches"]}
    out["legacy_parity"] = legacy_parity(funds, allc)
    return out, {"allc": allc, "funds": funds}


def applied_variants(px: pd.DataFrame, mom: pd.Series, funds: pd.DataFrame) -> dict:
    """CAGR of the six portfolios and the three gaps that carry H6 and H7 in the base, with the SPMO proxy's intercept at zero, and over the
    window since 2019-09-26 when every factor fund (SPMO, AVUV, AVDV, AVEM, IDMO) is a real fund."""
    f0, _ = applied_funds(px, mom, spmo_alpha=False)
    out = {}
    for tag, f in (("base", funds), ("SPMO intercept zero", f0), ("since 2019-09-26", funds.loc["2019-09-26":])):
        cagr = {n: R5.headline(curve(n, f, COST), f["TBILL"])["cagr"] for n in C.APPLIED}
        out[tag] = {"window": [str(f.index[0].date()), str(f.index[-1].date())], "cagr": cagr, "mirror_minus_g60": cagr["US_MIRROR"] - cagr["G60"],
                    "mirror_gde30_minus_g60_gde30": cagr["MIRROR_GDE30"] - cagr["G60_GDE30"], "current_minus_g60": cagr["CURRENT"] - cagr["G60"],
                    "g60_beta_minus_g60": cagr["G60_BETA"] - cagr["G60"]}
    return out


def sleeve_summary(funds: pd.DataFrame) -> dict:
    return {"cagr": float(funds["SLEEVE"].iloc[-1] ** (365.25 / (funds.index[-1] - funds.index[0]).days) - 1)}


def legacy_parity(funds: pd.DataFrame, allc: dict) -> dict:
    """The portfolios cut at the legacy study's end against its pre-tax table: CAGR, Sharpe, maximum drawdown."""
    cut = funds.loc[:LEGACY_END]
    cash = cut["TBILL"]
    tol = BARS["parity_tolerance"]
    rows = {}
    for n, (c, s, d) in LEGACY_GLOBAL.items():
        eq = curve(n, cut, COST)
        h = R5.headline(eq, cash)
        rows[n] = {"legacy": {"cagr": c, "sharpe": s, "max_drawdown": d}, "rebuilt": {"cagr": h["cagr"], "sharpe": h["sharpe"], "max_drawdown": h["max_drawdown"]},
                   "within": {"cagr": abs(h["cagr"] - c) <= tol["cagr"], "sharpe": abs(h["sharpe"] - s) <= tol["sharpe"], "max_drawdown": abs(h["max_drawdown"] - d) <= tol["max_drawdown"]}}
    cagr = {n: rows[n]["rebuilt"]["cagr"] for n in rows}
    return {"window": [str(cut.index[0].date()), str(cut.index[-1].date())], "rows": rows,
            "decisions": {"CURRENT_to_G60": cagr["G60"] - cagr["CURRENT"], "G60_BETA_to_G60": cagr["G60"] - cagr["G60_BETA"],
                          "MIRROR_GDE30_to_G60_GDE30": cagr["G60_GDE30"] - cagr["MIRROR_GDE30"], "legacy": LEGACY_DECISIONS}}


def stacked_block(funds: pd.DataFrame) -> dict:
    """SPY, RSST, VT, VXUS and RSIT over 2000-2026, no cost: headline, gaps, the trend legs and the windows of RSIT against RSST."""
    pos = C.month_ends(funds.index)
    cash = funds["TBILL"]
    head = {n: headline(funds[n] / funds[n].iloc[0], cash / cash.iloc[0], pos) for n in STACKED}
    r = funds[["SPY", "RSST", "VXUS", "RSIT"]].pct_change().dropna()
    legs = {"RSST": r["RSST"] - r["SPY"], "RSIT": r["RSIT"] - r["VXUS"]}
    out = {"window": [str(funds.index[0].date()), str(funds.index[-1].date())], "headline": head,
           "gap_us_ex_us": head["SPY"]["cagr"] - head["VXUS"]["cagr"], "gap_rsst_rsit": head["RSST"]["cagr"] - head["RSIT"]["cagr"],
           "rsit_minus_vxus": head["RSIT"]["cagr"] - head["VXUS"]["cagr"], "rsst_minus_spy": head["RSST"]["cagr"] - head["SPY"]["cagr"],
           "trend_leg_correlation": float(legs["RSST"].corr(legs["RSIT"])), "by_construction": True}
    for h in (10, 20):
        w, b = C.window_stats(funds["RSIT"], cash, pos, h), C.window_stats(funds["RSST"], cash, pos, h)
        out[f"rsit_beats_rsst_{h}y"] = {"n": int(len(w)), "share": C.share_above(w["cagr"], b["cagr"]) if len(w) else None}
    out["corr_vea_like"] = {"vxus_spy": float(r["VXUS"].corr(r["SPY"])), "rsit_rsst": float(r["RSIT"].corr(r["RSST"]))}
    return out


# ---- parity with the draft --------------------------------------------------------------------------

def within(got: float, want: float, tol: float) -> bool:
    return abs(got - want) <= tol + 1e-12


def draft_parity(blk: dict) -> dict:
    """The rolling section on the draft's own series (no splice, to 2026-09-30) against its printed numbers, cell by cell."""
    d, t = DRAFT, BARS["parity_tolerance"]
    sb = blk["scoreboard"]["SPY"]
    cells = []

    def cell(name, want, got, tol):
        cells.append({"cell": name, "draft": want, "rebuilt": None if got is None else float(got), "within": None if got is None else within(got, want, tol)})

    for h in (1, 10, 20, 30):
        cell(f"VXUS CAGR above SPY, {h}y", d["scoreboard"]["VXUS_cagr"][h], sb["VXUS"][str(h)]["share_cagr"], t["share"])
        cell(f"VT CAGR above SPY, {h}y", d["scoreboard"]["VT_cagr"][h], sb["VT"][str(h)]["share_cagr"], t["share"])
        cell(f"VXUS Sharpe above SPY, {h}y", d["scoreboard"]["VXUS_sharpe"][h], sb["VXUS"][str(h)]["share_sharpe"], t["share"])
        cell(f"VXUS drawdown smaller, {h}y", d["scoreboard"]["VXUS_dd"][h], sb["VXUS"][str(h)]["share_dd_smaller"], t["share"])
        cell(f"independent windows, {h}y", d["independent"][h], sb["VXUS"][str(h)]["independent"], 0.15)
    for name, key in (("VTI", "VTI_10"), ("M80_20", "M80_20_10"), ("M60_40", "M60_40_10")):
        for j, lab in enumerate(("CAGR above SPY", "Sharpe above SPY", "drawdown shallower than SPY")):
            got = (sb[name]["10"]["share_cagr"], sb[name]["10"]["share_sharpe"], sb[name]["10"]["share_dd_smaller"])[j]
            cell(f"{name} {lab}, 10y", d["scoreboard"][key][j], got, t["share"])
    for h, (m, lo, hi) in d["ratio_vxus"].items():
        r = sb["VXUS"][str(h)]["ratio"]
        cell(f"VXUS wealth ratio median, {h}y", m, r["median"], t["ratio"])
        cell(f"VXUS wealth ratio P10, {h}y", lo, r["p10"], t["ratio"])
        cell(f"VXUS wealth ratio P90, {h}y", hi, r["p90"], t["ratio"])
    for h, m in d["ratio_vt_median"].items():
        cell(f"VT wealth ratio median, {h}y", m, sb["VT"][str(h)]["ratio"]["median"], t["ratio"])
    for n, v in d["final_10k"].items():
        cell(f"$10k final, {n} ($ million)", v / 1e6, blk["wealth_10k"][n] / 1e6, 0.10 * v / 1e6)
    cell("VXUS over VTI, peak", d["vxus_over_vti"]["peak"], blk["vxus_over_vti"]["peak"], 0.05)
    cell("VXUS over VTI, now", d["vxus_over_vti"]["now"], blk["vxus_over_vti"]["now"], 0.02)
    for tag, (p, lo, hi, pv, yrs) in d["premium"].items():
        b = blk["premium"][tag]
        cell(f"premium {tag}", p, b["premium"], 0.005)
        cell(f"interval low {tag}", lo, b["ci_low"], 0.01)
        cell(f"interval high {tag}", hi, b["ci_high"], 0.01)
        cell(f"p {tag}", pv, b["p"], 0.05)
    for name, (m10, p10, p30, m30) in d["mixes"].items():
        md = blk["mix_deltas"][name]
        cell(f"{name} median 10y change (points a year)", m10, 100 * md["10"]["cagr_median"], 0.3)
        cell(f"{name} P10 10y change (points a year)", p10, 100 * md["10"]["cagr_p10_level"], 0.3)
        cell(f"{name} median 30y change (points a year)", m30, 100 * md["30"]["cagr_median"], 0.3)
        cell(f"{name} P10 30y change (points a year)", p30, 100 * md["30"]["cagr_p10_level"], 0.3)
    for n, v in d["drawdown"].items():
        cell(f"max drawdown {n}", v, blk["drawdowns"][n]["nominal"]["depth"], t["max_drawdown"])
    for dec, v in d["correlation"].items():
        if dec != "last":
            cell(f"36-month correlation, {dec}s", v, blk["correlation"]["by_decade"][dec], 0.03)
    cell("36-month correlation, latest", d["correlation"]["last"], blk["correlation"]["last"], 0.03)
    cp = d["cape"]
    cell("Spearman CAPE vs 10y gap", cp["spearman"], blk["cape"]["spearman"], 0.05)
    for k in range(3):
        cell(f"CAPE tercile {k + 1} median gap", cp["terciles_median"][k], blk["cape"]["terciles"][k]["median_gap"], 0.01)
        cell(f"CAPE tercile {k + 1} US wins", cp["terciles_us_wins"][k], blk["cape"]["terciles"][k]["us_wins"], t["share"])
    cell("CAPE >= 35 starts", cp["ge35_n"], blk["cape"]["ge35"]["n"], 2)
    cell("CAPE >= 35 median gap", cp["ge35_median"], blk["cape"]["ge35"]["median_gap"], 0.01)
    return {"window": blk["window"], "cells": cells, "n_within": int(sum(bool(c["within"]) for c in cells)), "n": len(cells)}


# ---- trials and verdicts ----------------------------------------------------------------------------

def n_trials() -> dict:
    n = len(C.CONFIGURATIONS)
    return {"total": n, "legacy": int(sum(META["legacy_trials"].values())), "family": int(n + sum(META["legacy_trials"].values())), "configurations": list(C.CONFIGURATIONS)}


def verdicts(s: dict) -> dict:
    """H1 to H7 recomputed from the summary and the bars of meta.yaml."""
    b = BARS
    sb = s["rolling"]["scoreboard"]["SPY"]["VXUS"]
    lo, hi = b["h1"]["h10_share"]
    h1 = lo <= sb["10"]["share_cagr"] <= hi and sb["30"]["share_cagr"] <= b["h1"]["h30_share_max"]
    p = s["rolling"]["premium"]["VTI-VXUS 1970-2026"]
    h2 = p["premium"] > b["h2"]["premium_min"] and p["p"] >= b["h2"]["p_min"]
    mdd = [s["rolling"]["headline"][n]["max_drawdown"] for n in ("VTI", "M80_20", "M60_40", "M40_60", "M20_80", "VXUS")]
    h3 = all(mdd[i + 1] < mdd[i] for i in range(5)) and sb["10"]["share_dd_smaller"] <= b["h3"]["vxus_h10_smaller_dd_share_max"]
    m = s["rolling"]["mix_deltas"]["M80_20"]["10"]
    h4 = m["cagr_median"] < 0 and m["cagr_p10_level"] > 0
    h5 = b["h5"]["spearman_range"][0] <= s["rolling"]["cape"]["spearman"] <= b["h5"]["spearman_range"][1]
    st = s["applied"]["strategies"]
    h6 = (st["CURRENT"]["headline"]["cagr"] - st["G60"]["headline"]["cagr"] >= b["h6"]["min_cagr_gap"]
          and st["CURRENT"]["headline"]["max_drawdown"] - st["G60"]["headline"]["max_drawdown"] > b["h6"]["min_drawdown_gap"])
    h7 = all(st[a]["headline"]["cagr"] > st[c]["headline"]["cagr"] for a, c in b["h7"]["pairs"])
    return {"H1": bool(h1), "H2": bool(h2), "H3": bool(h3), "H4": bool(h4), "H5": bool(h5), "H6": bool(h6), "H7": bool(h7)}


# ---- the run ----------------------------------------------------------------------------------------

def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, pd.Timestamp):
        return str(o.date())
    return o


def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = prices()
    mom = store.read("factor", "MOM") / 100
    cape = store.read("indicator", "SHILLER_CAPE")
    t = tick("prices", t0)

    base, ex_base = rolling_block(panel(px, "spliced", PANEL_END), cape)
    t = tick("rolling, rebuilt", t0)
    par_blk, _ = rolling_block(panel(px, "sim", PARITY_END), cape)
    par = draft_parity(par_blk)
    t = tick("rolling, draft parity", t0)

    robust = {"sim_series_to_2026-10-30": rolling_block(panel(px, "sim", PANEL_END), None, full=False)[0],
              "to_2026-09-30": rolling_block(panel(px, "spliced", PARITY_END), cape)[0]["scoreboard"]["SPY"]["VXUS"],
              "to_2026-11-27": {"headline": rolling_block(panel(px, "spliced", "2026-11-27"), None, full=False)[0]["headline"]}}
    robust["sim_series_to_2026-10-30"] = {"scoreboard": robust["sim_series_to_2026-10-30"]["scoreboard"]["SPY"], "headline": robust["sim_series_to_2026-10-30"]["headline"]}
    robust["vt_us_weight"] = {}
    for w in US_WEIGHTS:
        o, _ = rolling_block(panel(px, "spliced", PANEL_END, w), None, full=False)
        robust["vt_us_weight"][str(w)] = {"headline": o["headline"]["VT"], "scoreboard": o["scoreboard"]["SPY"]["VT"]}
    t = tick("rolling robustness", t0)

    funds, info = applied_funds(px, mom)
    t = tick("applied funds", t0)
    app, extra_app = applied_block(funds, info)
    stk = stacked_block(funds)
    robust["applied_variants"] = applied_variants(px, mom, funds)
    t = tick("applied portfolios", t0)

    out = {"rolling": base, "applied": app, "stacked": stk, "parity": {"draft": par, "legacy_global": app.pop("legacy_parity")}, "robustness": robust,
           "vxussim_lag": vxussim_lag(px), "n_trials": n_trials(), "n_trials_family": trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]), "seed": SEED,
           "draft": {"window": par_blk["window"]}}
    out["verdicts"] = verdicts(out)
    out["window"] = {"rolling": base["window"], "applied": app["window"]}
    return _plain(out), {"base": ex_base, "app": extra_app, "px": px}


# ---- figures ----------------------------------------------------------------------------------------

SUB = "Rebuilt series: real funds spliced onto the simulated ones, month-end entries, no cost"


def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts
    b, a = extra["base"], extra["app"]
    lv = pd.DataFrame({n: b["lv"][n] for n in ("VTI", "VXUS", "VT", "SPY")})
    _save(charts.line(lv, title="Growth of 1, 1970-2026: US, ex-US and world", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date", subtitle=SUB), "fig01-growth-and-ratio.png")

    sc = s["rolling"]["scoreboard"]["SPY"]
    df = pd.DataFrame({lab: [sc[n][str(h)]["share_cagr"] for h in HORIZONS] for n, lab in (("VXUS", "VXUS"), ("VT", "VT"))}, index=[f"{h}y" for h in HORIZONS])
    _save(charts.bar(df, title="Share of rolling windows in which the fund beat SPY on CAGR", value_format="{:.0%}", y_title="share of windows",
                     subtitle="Month-end entries; windows overlap, so the 30-year column is about two independent observations"), "fig02-scoreboard.png")

    r = sc["VXUS"]
    ratio = pd.DataFrame({"P10": [r[str(h)]["ratio"]["p10"] for h in HORIZONS], "median": [r[str(h)]["ratio"]["median"] for h in HORIZONS],
                          "P90": [r[str(h)]["ratio"]["p90"] for h in HORIZONS]}, index=[f"{h}y" for h in HORIZONS])
    _save(charts.dot(ratio, title="VXUS wealth over SPY's by horizon (1 = level)", x_title="final wealth of VXUS over SPY's",
                     subtitle="Each dot is a percentile of the final-wealth ratio across month-end entries; the median and P90 stay below 1 from 10 years"), "fig03-wealth-ratio.png")

    g = b["gap10"] * 100
    gl = pd.DataFrame({"VTI minus VXUS, 10-year CAGR (points)": g, "zero": 0.0}, index=g.index)
    _save(charts.line(gl, title="Who led, by the start of the 10-year window", benchmark="zero", y_title="points a year (above zero: the US led)", x_title="start of the window",
                      subtitle="Regimes of 12 or more starts with the same sign are listed in the report"), "fig04-leadership.png")

    md = s["rolling"]["mix_deltas"]
    names = {"VTI": "0%", "M80_20": "20%", "M60_40": "40%", "M40_60": "60%", "M20_80": "80%", "VXUS": "100%"}
    hm = pd.DataFrame({f"{h}y": [0.0 if n == "VTI" else md[n][str(h)]["cagr_median"] * 100 for n in names] for h in (3, 5, 10, 20, 30)}, index=[f"VXUS {v}" for v in names.values()])
    _save(charts.heatmap(hm, diverging=True, text=hm.map(lambda v: f"{v:+.1f}"), title="Median change in CAGR against 100% VTI, by VXUS weight and horizon (points a year)",
                         subtitle="Negative cells are a cost of holding ex-US; the 0% row is the reference"), "fig05-mix-heatmap.png")

    dd = pd.DataFrame({n: b["lv"][n] / b["lv"][n].cummax() - 1 for n in ("VTI", "VXUS", "VT", "SPY")})
    _save(charts.line(dd, title="Drawdown from the previous peak, daily", percent=True, benchmark="SPY", dashes=True, y_title="drawdown", x_title="date", subtitle=SUB), "fig06-underwater.png")

    c36 = pd.DataFrame({"36-month correlation of VTI and VXUS": b["corr36"]})
    _save(charts.line(c36, title="How closely US and ex-US stocks move together", y_title="correlation of monthly returns", x_title="date", subtitle="36-month window; the simulated ex-US series closes before New York"),
          "fig07-correlation.png")

    pts = b["cape_pts"].copy()
    pts["group"] = pts["tercile"].map({0: "lowest third of CAPE", 1: "middle third", 2: "highest third"})
    pts["name"] = ""
    pts["gap"] = pts["gap"] * 100
    fig = charts.scatter(pts.reset_index(drop=True), x="cape", y="gap", label="name", color="group", title="CAPE at the start against the next 10 years, VTI minus VXUS",
                         subtitle="Each point is a month-end entry; above zero the US won the decade", x_title="Shiller CAPE at the start", y_title="CAGR gap, points a year")
    fig.update_traces(marker_opacity=0.5, marker_size=6)
    fig.add_hline(y=0, line_dash="dash", line_color="#444444")
    _save(fig, "fig08-cape.png")

    fs = a["funds"]
    st = pd.DataFrame({n: fs[n] / fs[n].iloc[0] for n in STACKED})
    _save(charts.line(st, title="Stocks and their trend overlays, 2000-2026", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date",
                      subtitle="RSIT is built as ex-US stocks plus the trend leg of RSST, so it differs from RSST by the geography alone"), "fig09-stacked.png")

    ap = ["G60", "US_MIRROR", "CURRENT", "G60_GDE30", "MIRROR_GDE30", "SPY"]
    ac = pd.DataFrame({n: a["allc"][n]["base"] / a["allc"][n]["base"].iloc[0] for n in ap})
    _save(charts.line(ac, title="The global 60/30/10 against its mirror and the portfolio it would replace", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date",
                      subtitle="Monthly rebalancing, 5 bps a side, before tax, 2000-2026"), "fig10-global-60-30-10.png")

    rel = pd.DataFrame({f"G60 over {n}": relative_equity(a["allc"]["G60"]["base"], a["allc"][n]["base"]) for n in ("US_MIRROR", "CURRENT", "SPY")})
    rel["level"] = 1.0
    _save(charts.line(rel, title="G60 relative to its mirror, to CURRENT and to SPY", benchmark="level", dashes=True, y_title="ratio of the curves (1 = level)", x_title="date",
                      subtitle="Below 1, the 60/30/10 is behind"), "fig11-applied-relative.png")

    uw = pd.DataFrame({n: a["allc"][n]["base"] / a["allc"][n]["base"].cummax() - 1 for n in ap})
    _save(charts.line(uw, title="Drawdown of the applied portfolios", percent=True, benchmark="SPY", dashes=True, y_title="drawdown", x_title="date", subtitle="Daily closes"), "fig12-applied-underwater.png")


# ---- tables -----------------------------------------------------------------------------------------

def _p(x, d=1):
    return "n/a" if x is None else f"{100 * x:.{d}f}%"


def scoreboard_table(s: dict) -> str:
    rows = []
    for fund in ("VXUS", "VT", "VTI", "M80_20", "M60_40"):
        for h in HORIZONS:
            c = s["rolling"]["scoreboard"]["SPY"][fund][str(h)]
            rows.append({"fund": fund, "horizon": f"{h}y", "windows": c["n_windows"], "independent": c["independent"], "CAGR above SPY": _p(c["share_cagr"], 0),
                         "Sharpe above SPY": _p(c["share_sharpe"], 0), "shallower drawdown": _p(c["share_dd_smaller"], 0), "median ratio": f"{c['ratio']['median']:.2f}",
                         "P10": f"{c['ratio']['p10']:.2f}", "P90": f"{c['ratio']['p90']:.2f}", "worst": f"{c['ratio']['worst']:.2f}", "best": f"{c['ratio']['best']:.2f}"})
    return markdown_table(rows, list(rows[0]))


def headline_table(s: dict) -> str:
    rows = []
    for n, h in s["rolling"]["headline"].items():
        rows.append({"fund": n, "CAGR": _p(h["cagr"], 2), "volatility": _p(h["vol"]), "max drawdown": _p(h["max_drawdown"]), "Sharpe (daily, excess of CASHX)": f"{h['sharpe']:.3f}",
                     "Sharpe (monthly)": f"{h['sharpe_monthly']:.3f}", "$10k ends at": f"{h['final_10k']:,.0f}"})
    return markdown_table(rows, list(rows[0]))


def premium_table(s: dict) -> str:
    rows = []
    for tag, p in s["rolling"]["premium"].items():
        rows.append({"pair and period": tag + (" (post hoc)" if p["post_hoc"] else ""), "months": p["n_months"], "premium (points a year)": f"{100 * p['premium']:+.2f}",
                     "95% interval": f"{100 * p['ci_low']:+.1f} to {100 * p['ci_high']:+.1f}", "p (two-sided)": f"{p['p']:.3f}",
                     "years to see it": "n/a" if p["years_needed"] is None else f"{p['years_needed']:.0f}"})
    return markdown_table(rows, list(rows[0]))


def regimes_table(s: dict) -> str:
    rows = [{"from": r["start"][:7], "to": r["end"][:7], "starts": r["n"], "leader": r["leader"], "mean gap (points a year)": f"{100 * abs(r['mean']):.1f}"} for r in s["rolling"]["leadership"]["regimes"]]
    return markdown_table(rows, list(rows[0]))


def mixes_table(s: dict) -> str:
    rows = []
    for n in ("M80_20", "M60_40", "M40_60", "M20_80", "VXUS"):
        d = s["rolling"]["mix_deltas"][n]
        rows.append({"mix": n, "median 10y": f"{100 * d['10']['cagr_median']:+.2f}", "P10 10y": f"{100 * d['10']['cagr_p10_level']:+.2f}", "P10 Sharpe 10y": f"{d['10']['sharpe_p10_level']:+.3f}",
                     "median 30y": f"{100 * d['30']['cagr_median']:+.2f}", "P10 30y": f"{100 * d['30']['cagr_p10_level']:+.2f}", "P10 3y": f"{100 * d['3']['cagr_p10_level']:+.2f}",
                     "paired P10 10y": f"{100 * d['10']['cagr_p10']:+.2f}", "median of levels 10y": f"{100 * d['10']['cagr_median_level']:+.2f}", "share ahead 10y": _p(d["10"]["share_ahead"], 0)})
    return markdown_table(rows, list(rows[0]))


def drawdowns_table(s: dict) -> str:
    rows = []
    for n, d in s["rolling"]["drawdowns"].items():
        for kind in ("nominal", "real"):
            e = d[kind]
            rows.append({"fund": n, "kind": kind, "depth": _p(e["depth"]), "peak": e["peak"][:7], "trough": e["trough"][:7], "recovered": (e["recovery"] or "not yet")[:7],
                         "months, peak to recovery": e["months_peak_to_recovery"]})
    return markdown_table(rows, list(rows[0]))


def cape_table(s: dict) -> str:
    rows = [{"tercile of CAPE": f"{c['cape_min']:.1f} to {c['cape_max']:.1f}", "starts": c["n"], "median gap (points a year)": f"{100 * c['median_gap']:+.1f}", "US won": _p(c["us_wins"], 0)}
            for c in s["rolling"]["cape"]["terciles"]]
    return markdown_table(rows, list(rows[0]))


def stacked_table(s: dict) -> str:
    rows = [{"fund": n, "CAGR": _p(h["cagr"], 2), "volatility": _p(h["vol"]), "max drawdown": _p(h["max_drawdown"]), "Sharpe (monthly)": f"{h['sharpe_monthly']:.3f}",
             "$10k ends at": f"{h['final_10k']:,.0f}"} for n, h in s["stacked"]["headline"].items()]
    return markdown_table(rows, list(rows[0]))


def applied_table(s: dict) -> str:
    rows = []
    for n, v in s["applied"]["strategies"].items():
        h = v["headline"]
        rows.append({"portfolio": n, "CAGR": _p(h["cagr"], 2), "volatility": _p(h["vol"]), "max drawdown": _p(h["max_drawdown"]), "Sharpe (daily, excess of CASHX)": f"{h['sharpe']:.3f}", "Calmar": f"{h['calmar']:.2f}",
                     "$10k ends at": f"{h['end_multiple'] * INITIAL:,.0f}", "worst point vs SPY": _p(h["worst_vs_spy"])})
    return markdown_table(rows, list(rows[0]))


def gates_table(s: dict) -> str:
    rows = []
    for n, v in s["applied"]["strategies"].items():
        if "gates" in v:
            d = v["gates"]
            rows.append({"portfolio": n, "PBO": f"{d['detail']['pbo']['pbo']:.3f}", "DSR p (family n)": f"{d['detail']['dsr']['p_value_family']:.3f}", "walk-forward": f"{d['detail']['walk_forward']['positive_windows']}/{d['detail']['walk_forward']['n_windows']}",
                         "bootstrap low": f"{d['detail']['bootstrap']['ci_low']:.2f}", "cost stress": "pass" if d["passes"]["cost_stress"] else "fail", "all five": "pass" if d["overall_pass"] else "fail"})
    return markdown_table(rows, list(rows[0]))


def robustness_table(s: dict) -> str:
    rows = []
    for n, v in s["applied"]["strategies"].items():
        if n in ("SPY", "VT"):
            continue
        r = v["robustness"]
        rows.append({"portfolio": n, **{k: _p(r[k]["cagr"], 2) for k in ("base", "no_cost", "cost_2x", "cost_3x", "d_plus_1", "yearly_rebalance", "daily_rebalance")}})
    return markdown_table(rows, list(rows[0]))


def periods_table(s: dict) -> str:
    rows = []
    for n, v in s["applied"]["strategies"].items():
        rows.append({"portfolio": n, **{f"{k} CAGR": _p(p["cagr"], 2) for k, p in v["sub_periods"].items()}, **{k: _p(x) for k, x in v["stress"].items()}})
    return markdown_table(rows, list(rows[0]))


def legacy_table(s: dict) -> str:
    rows = []
    for n, r in s["parity"]["legacy_global"]["rows"].items():
        rows.append({"portfolio": n, "legacy CAGR": _p(r["legacy"]["cagr"], 2), "rebuilt CAGR": _p(r["rebuilt"]["cagr"], 2), "legacy Sharpe": f"{r['legacy']['sharpe']:.2f}", "rebuilt Sharpe": f"{r['rebuilt']['sharpe']:.2f}",
                     "legacy max DD": _p(r["legacy"]["max_drawdown"]), "rebuilt max DD": _p(r["rebuilt"]["max_drawdown"]), "within": "yes" if all(r["within"].values()) else "no"})
    return markdown_table(rows, list(rows[0]))


def parity_table(s: dict) -> str:
    rows = [{"cell": c["cell"], "draft": f"{c['draft']:.3g}", "rebuilt": "n/a" if c["rebuilt"] is None else f"{c['rebuilt']:.3g}", "within tolerance": "yes" if c["within"] else "no"} for c in s["parity"]["draft"]["cells"]]
    return markdown_table(rows, list(rows[0]))


def variants_table(s: dict) -> str:
    rows = [{"variant": k, "window": f"{v['window'][0]} to {v['window'][1]}", "mirror - G60": f"{100 * v['mirror_minus_g60']:+.2f}", "mirror - G60 (30% GDE)": f"{100 * v['mirror_gde30_minus_g60_gde30']:+.2f}",
             "CURRENT - G60": f"{100 * v['current_minus_g60']:+.2f}", "G60_BETA - G60": f"{100 * v['g60_beta_minus_g60']:+.2f}"} for k, v in s["robustness"]["applied_variants"].items()]
    return markdown_table(rows, list(rows[0]))


def vt_weight_table(s: dict) -> str:
    rows = []
    for w, v in s["robustness"]["vt_us_weight"].items():
        c = v["scoreboard"]
        rows.append({"US weight of the VT proxy": w, "CAGR": _p(v["headline"]["cagr"], 2), "max drawdown": _p(v["headline"]["max_drawdown"]), "CAGR above SPY, 10y": _p(c["10"]["share_cagr"], 0),
                     "CAGR above SPY, 20y": _p(c["20"]["share_cagr"], 0), "median ratio, 20y": f"{c['20']['ratio']['median']:.2f}"})
    return markdown_table(rows, list(rows[0]))


TABLES = (scoreboard_table, headline_table, premium_table, regimes_table, mixes_table, drawdowns_table, cape_table, stacked_table, applied_table, gates_table, robustness_table, periods_table,
          legacy_table, parity_table, vt_weight_table, variants_table)


def main() -> None:
    summary, extra = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    figures(summary, extra)
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
