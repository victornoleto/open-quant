"""Study 010: momentum and quality ETFs, rebuilt over 32 years with Ken French factors before each fund's launch.

`uv run python studies/010-factor-etfs-momentum-and-quality/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows,
expense ratios and the family come from meta.yaml, written before the first run. The long history of SPMO, MTUM, QUAL and SPHQ is a proxy
(SPY plus a beta on MOM or RMW, less the expense ratio) spliced under the real fund; the other funds are real only. The momentum part replicates
post #6 (parity table); the quality part has no post to compare.
"""

from __future__ import annotations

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
from oq_tools.core.backtest import load_prices, stats
from oq_tools.core.relative import relative_equity, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.gates import REQUIRED, run_gates

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
P3 = C.load_003()
BARS, SEED = META["bars"], META["seed"]
COST = META["costs"]["base_bps"] / 10_000
INITIAL = 10_000.0
BOOT = BARS["bootstrap"]
TICKERS = list(META["datasets"]["tickers"])
LAST = "2026-11-27"
FACTOR_END = "2026-09-30"
WIN = {k: [str(d) for d in v] for k, v in META["windows"].items() if k in ("long", "long_post", "live", "etf8", "fmtm", "quality", "oos141", "pbo", "active", "value")}
RULES = [[str(d) for d in p] for p in META["windows"]["rules"]]
SUBS = {k: [str(d) for d in v] for k, v in BARS["sub_periods"].items()}
CRASH = {k: [str(d) for d in v] for k, v in META["windows"]["crash"].items()}
LARGE, SMALL = BARS["h4"]["large"], BARS["h4"]["small"]
EIGHT = list(C.MOMENTUM)
SEVEN = [f for f in EIGHT if f != "FMTM"]
PBO_FUNDS = [*SEVEN, *C.QUALITY, "SPY"]                   # with the four blends: the 16 configurations with the whole history in window pbo
FACTORS = ("SMB", "HML", "RMW", "CMA", "MOM")
GATE_NAMES = ("SPMO", "MTUM", "QUAL", "SPHQ", "BLEND_SM", "BLEND_MQ", "SPY")


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


# ---- the series ------------------------------------------------------------------------------------

def prices() -> pd.DataFrame:
    return load_prices(TICKERS).loc[:LAST]


def factors() -> dict:
    """The Ken French daily factors as fractions, plus the monthly AQR momentum in % a month."""
    f = {k: store.read("factor", k) / 100 for k in FACTORS}
    f["AQR"] = store.read("factor", "AQR_US_Stock_Selection_Momentum")
    return f


def build(px: pd.DataFrame, fac: dict) -> dict:
    """The real series, the fits and the two proxies of the four proxied funds (base: alpha 0 and the expense ratio; alpha: the fitted intercept)."""
    spy = px["SPY"].dropna()
    real = {t: px[t].dropna() for t in TICKERS if t != "CASHX"}
    fits, base, alpha = {}, {}, {}
    for f, name in C.FACTOR_OF.items():
        r = real[f]
        fits[f] = C.fit(spy, r, fac[name], str((r.index[0] + pd.Timedelta(days=1)).date()), FACTOR_END)
        base[f] = C.proxy_fund(spy, r, fac[name], fits[f]["beta"], C.ER[f])
        alpha[f] = C.proxy_fund(spy, r, fac[name], fits[f]["beta"], 0.0, fits[f]["alpha_day"])
    raw = pd.DataFrame(real).reindex(spy.index)
    # A fund missing a session in the middle of its history (Tiingo lacks 2018-05-24 for JMOM and JQUA) carries the last close for that one day; the gap
    # is recorded in the summary. Upgrade: a second vendor (yfinance) for those two funds.
    realdf = raw.ffill(limit=1, limit_area="inside")
    filled = {t: [str(d.date()) for d in raw.index[raw[t].isna() & realdf[t].notna()]] for t in raw if (raw[t].isna() & realdf[t].notna()).any()}
    longdf = realdf.copy()
    longdf[list(base)] = pd.DataFrame(base).reindex(spy.index)
    alphadf = realdf.copy()
    alphadf[list(alpha)] = pd.DataFrame(alpha).reindex(spy.index)
    return {"spy": spy, "cash": px["CASHX"].dropna(), "real": realdf, "long": longdf, "alpha": alphadf, "fits": fits, "factors": fac, "filled": filled}


def cut(df: pd.DataFrame, a: str, b: str, cols=None) -> pd.DataFrame:
    """The columns on [a, b] rebased to 1 on the window's first session, which every column must have."""
    q = df.loc[a:b] if cols is None else df.loc[a:b, list(cols)]
    if q.iloc[0].isna().any():
        raise ValueError(f"no price on the first session {q.index[0].date()} of {a}..{b} for {q.iloc[0][q.iloc[0].isna()].index.tolist()}")
    return q / q.iloc[0]


def cagr(level: pd.Series) -> float:
    return float((level.iloc[-1] / level.iloc[0]) ** (365.25 / (level.index[-1] - level.index[0]).days) - 1)


def headline(level: pd.Series, cash: pd.Series) -> dict:
    """CAGR, volatility, maximum drawdown (daily), the Sharpe in excess of CASHX and the post's (no risk-free rate, daily), the end multiple."""
    eq = INITIAL * level
    rf = cash.reindex(eq.index).ffill().pct_change().to_numpy()[1:]
    st = stats(eq, float(eq.iloc[-1]), rf, float(eq.iloc[0]))
    return {"cagr": st["cagr"] / 100, "vol": st["std"] / 100, "max_drawdown": st["max_drawdown"] / 100, "sharpe": float(st["sharpe"]),
            "sharpe_rf0": P3.sharpe_rf0(eq), "end_multiple": float(eq.iloc[-1] / eq.iloc[0])}


def heads(df: pd.DataFrame, cash: pd.Series) -> dict:
    return {"window": [str(df.index[0].date()), str(df.index[-1].date())], "years": round((df.index[-1] - df.index[0]).days / 365.25, 2),
            "headline": {n: headline(df[n], cash) for n in df}}


def boot(a: pd.Series, b: pd.Series) -> dict:
    return C.cagr_diff_bootstrap(a.pct_change().dropna(), b.pct_change().dropna(), BOOT["block_mean"], BOOT["draws"], SEED)


def boots(df: pd.DataFrame, pairs) -> dict:
    return {f"{a}>{b}": boot(df[a], df[b]) for a, b in pairs if a in df and b in df}


def weekly(df: pd.DataFrame, names, bench: str = "SPY") -> pd.DataFrame:
    """The weekly active return against `bench` of each fund of `names` (columns of `df`)."""
    return pd.DataFrame({n: C.active_weekly(df[n], df[bench]) for n in names}).dropna()


def te(a: pd.Series) -> float:
    return float(a.std() * np.sqrt(52))


# ---- blocks ----------------------------------------------------------------------------------------

def data_block(px: pd.DataFrame, b: dict) -> dict:
    first = {t: str(b["real"][t].dropna().index[0].date()) for t in b["real"]}
    fac = {k: [str(v.index[0].date()), str(v.index[-1].date()), int(len(v))] for k, v in b["factors"].items()}
    return {"first_date": first, "last_date": {t: str(b["real"][t].dropna().index[-1].date()) for t in b["real"]}, "last_session": str(b["spy"].index[-1].date()),
            "factors": fac, "filled_sessions": b["filled"], "n_sessions": {k: int(len(cut(b["long"], *WIN[k], ["SPY"]))) for k in ("long", "live", "etf8", "quality")}}


def proxy_block(b: dict) -> dict:
    """The fit of each proxied fund on its factor over the real fund's life, and the CAGR of the real fund against the two proxies over the same days."""
    out = {}
    for f, name in C.FACTOR_OF.items():
        fit, real, fac = b["fits"][f], b["real"][f].dropna(), b["factors"][name]
        d = pd.concat([real.pct_change(), b["spy"].pct_change(), fac], axis=1, keys=["f", "s", "x"], sort=True).dropna().loc[str((real.index[0] + pd.Timedelta(days=1)).date()):FACTOR_END]
        base = (1 + d["s"] + fit["beta"] * d["x"] - C.ER[f] / C.TRADING_DAYS).cumprod()
        yrs = (d.index[-1] - d.index[0]).days / 365.25
        cg = lambda r: float((1 + r).prod() ** (1 / yrs) - 1)  # noqa: E731
        out[f] = {"factor": name, "start": str(d.index[0].date()), "end": str(d.index[-1].date()), "n": fit["n"], "beta": fit["beta"], "alpha_per_year": fit["alpha_per_year"], "r2": fit["r2"],
                  "corr_monthly": fit["corr_monthly"], "tracking_error_monthly": fit["tracking_error_monthly"], "er": C.ER[f],
                  "cagr_real": cg(d["f"]), "cagr_proxy_base": float(base.iloc[-1] ** (1 / yrs) - 1), "cagr_proxy_alpha": fit["cagr_proxy"], "cagr_spy": cg(d["s"])}
    return out


def factors_block(fac: dict) -> tuple[dict, dict]:
    out = {}
    mon = {}
    for name in ("MOM", "RMW"):
        a, b = META["windows"]["factors"][name]
        m = C.monthly_pct(store.read("factor", name).loc[str(a):str(b)])
        mon[name] = m
        out[name] = {"window": [str(a), str(b)], **C.factor_t(m), "droughts_10y": C.factor_droughts(m, 10), "droughts_20y": C.factor_droughts(m, 20)}
    aqr = fac["AQR"].copy()
    aqr.index = aqr.index.to_period("M")
    j = pd.concat([mon["MOM"], aqr], axis=1, keys=["kf", "aqr"]).dropna()
    out["AQR_momentum"] = {"window": [str(aqr.index[0]), str(aqr.index[-1])], **C.factor_t(aqr), "droughts_10y": C.factor_droughts(aqr, 10),
                           "corr_with_kf_mom": float(j["kf"].corr(j["aqr"])), "n_overlap": int(len(j))}
    return out, mon


def long_block(b: dict) -> dict:
    cash, df = b["cash"], b["long"]
    cols = ["SPMO", "MTUM", "SPY", "QUAL", "SPHQ"]
    out = {}
    for tag, key in (("long", "long"), ("long_post", "long_post")):
        d = cut(df, *WIN[key], cols)
        out[tag] = {**heads(d, cash), "bootstrap": boots(d, (("SPMO", "SPY"), ("MTUM", "SPY"), ("SPMO", "MTUM"), ("QUAL", "SPY"), ("SPHQ", "SPY"), ("QUAL", "SPHQ"))),
                    "calendar": {n: {str(y): float(v) for y, v in C.calendar_returns(d[n]).items()} for n in ("SPMO", "MTUM", "SPY")}}
    out["live"] = {**heads(cut(b["real"], *WIN["live"], ["SPMO", "MTUM", "SPY", "QUAL", "SPHQ", "RSP"]), cash)}
    d = cut(b["real"], *WIN["live"], ["SPMO", "MTUM", "SPY", "QUAL", "SPHQ", "RSP"])
    out["live"]["bootstrap"] = boots(d, (("SPMO", "MTUM"), ("SPMO", "SPY"), ("MTUM", "SPY"), ("QUAL", "SPY"), ("SPHQ", "SPY"), ("SPMO", "RSP"), ("MTUM", "RSP")))
    out["live"]["calendar"] = {n: {str(y): float(v) for y, v in C.calendar_returns(d[n]).items()} for n in d}
    sub = {}
    for name, (a, z) in SUBS.items():
        src = b["real"] if name == "last 12 months" else df
        e = cut(src, a, z, ["SPMO", "MTUM", "SPY"])
        sub[name] = {n: {"cagr": cagr(e[n]), "max_drawdown": headline(e[n], cash)["max_drawdown"]} for n in e}
    d = cut(b["real"], *WIN["live"], ["SPMO", "MTUM", "SPY"])
    sub["2015-10 to now (both real)"] = {n: {"cagr": cagr(d[n]), "max_drawdown": headline(d[n], cash)["max_drawdown"]} for n in d}
    out["sub_periods"] = sub
    rules = {}
    for a, z in RULES:
        e = cut(b["real"], a, z, ["SPMO", "MTUM", "SPY"])
        rules[f"{a} to {z}"] = {n: cagr(e[n]) for n in e}
    out["rules"] = rules
    return out


def rotation_block(b: dict) -> dict:
    """Who leads: shares of 5-year windows, calendar years and the size of the gaps, on the long window (proxy before the launch) and on the live one (real)."""
    out = {}
    for tag, src, key in (("long", b["long"], "long"), ("live", b["real"], "live")):
        d = cut(src, *WIN[key], ["SPMO", "MTUM", "SPY", "RSP"] if tag == "live" else ["SPMO", "MTUM", "SPY"])
        gap = C.rolling_cagr_diff(d["SPMO"], d["MTUM"], 5)
        cal = C.calendar_diff(d["SPMO"], d["MTUM"])
        full = cal[(cal.index >= int(d.index[0].year) + 1) & (cal.index <= 2026)] if tag == "long" else cal
        blk = {"share_5y_mtum_ahead": float((gap < 0).mean()), "n_5y_windows": int(len(gap)), "gap_5y_latest": float(gap.iloc[-1]), "gap_5y_max": float(gap.max()), "gap_5y_min": float(gap.min()),
               "years_spmo_ahead": int((full > 0).sum()), "years_mtum_ahead": int((full < 0).sum()), "n_years": int(len(full)),
               "calendar_gap": {str(y): float(v) for y, v in cal.items()}, "year_record": {"year": int(full.idxmax()), "gap": float(full.max())},
               "record_before_2021": {"year": int(full[full.index < 2021].idxmax()), "gap": float(full[full.index < 2021].max())}}
        if tag == "long":  # the post's "previous record" is a peak of this rolling 5-year gap, not of the calendar-year one
            early = gap[gap.index < "2021-01-01"]
            blk["gap_5y_max_before_2021"] = {"date": str(early.idxmax().date()), "gap": float(early.max())}
        if tag == "live":
            blk["spmo_beats_rsp_5y"] = float((C.rolling_cagr_diff(d["SPMO"], d["RSP"], 5) > 0).mean())
            blk["mtum_beats_rsp_5y"] = float((C.rolling_cagr_diff(d["MTUM"], d["RSP"], 5) > 0).mean())
            blk["spmo_behind_spy_5y"] = C.share_behind(d["SPMO"], d["SPY"], 5)
            blk["mtum_behind_spy_5y"] = C.share_behind(d["MTUM"], d["SPY"], 5)
        else:
            blk["spmo_behind_spy_5y"] = C.share_behind(d["SPMO"], d["SPY"], 5)
            blk["mtum_behind_spy_5y"] = C.share_behind(d["MTUM"], d["SPY"], 5)
        out[tag] = blk
    return out


def etf8_block(b: dict) -> dict:
    cash = b["cash"]
    d = cut(b["real"], *WIN["etf8"], [*SEVEN, "SPY", "RSP"])
    r = d.pct_change().dropna()
    w = weekly(d, SEVEN)
    rows = {}
    for n in d:
        h = headline(d[n], cash)
        rows[n] = {**h, "beta": float(r[n].cov(r["SPY"]) / r["SPY"].var()), "corr_spy": float(r[n].corr(r["SPY"])),
                   "tracking_error": te(weekly(d, [n])[n]) if n != "SPY" else None, "cagr_minus_spy": h["cagr"] - headline(d["SPY"], cash)["cagr"]}
    f = cut(b["real"], *WIN["fmtm"], [*EIGHT, "SPY"])
    fm = {n: {**headline(f[n], cash), "tracking_error": te(weekly(f, [n])[n]) if n != "SPY" else None} for n in f}
    return {"window": [str(d.index[0].date()), str(d.index[-1].date())], "funds": rows, "bootstrap": boots(d, (("SPMO", "SPY"), ("MTUM", "SPY"), ("JMOM", "SPY"), ("FDMO", "SPY"), ("VFMO", "SPY"), ("PDP", "SPY"), ("QMOM", "SPY"))),
            "fmtm": {"window": [str(f.index[0].date()), str(f.index[-1].date())], "funds": fm}, "n_weeks": int(len(w))}


def active_block(b: dict) -> dict:
    """The correlations of the weekly active returns: the seven funds (H4), the eight in FMTM's life, the quality window (H8) and the active return against
    IWM, RSP, AVUV and AVLV less SPY."""
    r = b["real"]
    d = cut(r, *WIN["etf8"], [*SEVEN, "SPY", "RSP", "IWM"])
    w = weekly(d, SEVEN)
    corr = w.corr()
    fam = C.family_corr(corr, [LARGE, SMALL])
    top = C.top_partner(corr, "SPMO")
    out = {"etf8": {"corr": corr.round(6).to_dict(), "family": fam, "spmo_top_partner": top, "spmo_pairs": {n: float(corr.loc["SPMO", n]) for n in SEVEN if n != "SPMO"},
                    "large": LARGE, "small": SMALL, "n_weeks": int(len(w))}}
    for name in ("IWM", "RSP"):
        a = C.active_weekly(d[name], d["SPY"])
        out["etf8"][f"corr_with_{name}_less_spy"] = {n: float(w[n].corr(a.reindex(w.index))) for n in SEVEN}
    f = cut(r, *WIN["fmtm"], [*EIGHT, "SPY", "IWM", "RSP", "QUAL"])
    wf = weekly(f, EIGHT)
    cf = wf.corr()
    out["fmtm"] = {"corr": cf.round(6).to_dict(), "n_weeks": int(len(wf)),
                   "corr_with_IWM_less_spy": {n: float(wf[n].corr(C.active_weekly(f["IWM"], f["SPY"]).reindex(wf.index))) for n in EIGHT}}
    x = pd.concat([C.active_weekly(f[n], f["SPY"]).rename(n) for n in ("MTUM", "RSP", "QUAL")], axis=1).dropna()
    out["fmtm"]["explained_by_mtum_rsp_qual"] = C.exposures(wf["FMTM"], x)
    q = cut(r, *WIN["quality"], [*C.QUALITY, *SEVEN, "SPY"])
    wq = weekly(q, [*C.QUALITY, *SEVEN])
    cq = wq.corr()
    qm = [float(cq.loc[a, m]) for a in C.QUALITY for m in BARS["h8"]["momentum"]]
    out["quality"] = {"corr": cq.round(6).to_dict(), "n_weeks": int(len(wq)), "quality_x_momentum_mean": float(np.mean(qm)), "n_cross": len(qm),
                      "within_large_momentum": C.family_corr(cq, [BARS["h8"]["momentum"]])["within"], "within_quality": C.family_corr(cq, [C.QUALITY])["within"],
                      "quality_pairs": {f"{a}-{c}": float(cq.loc[a, c]) for i, a in enumerate(C.QUALITY) for c in C.QUALITY[i + 1:]}}
    v = cut(r, *WIN["active"], ["SPMO", "MTUM", "SPY", "AVUV", "AVLV"])
    wv = weekly(v, ["SPMO", "MTUM", "AVUV", "AVLV"])
    out["value"] = {"window": [str(v.index[0].date()), str(v.index[-1].date())], "n_weeks": int(len(wv)),
                    "corr": {a: {c: float(wv.loc[:, a].corr(wv[c])) for c in ("AVUV", "AVLV")} for a in ("SPMO", "MTUM")}}
    vt = cut(r, "2021-01-04", LAST, ["VFMO", "VTI", "SPY"])
    rw = vt.resample("W-FRI").last().pct_change().dropna()
    out["vfmo_vs_vti"] = {"start": str(vt.index[0].date()), "corr_weekly": float(rw["VFMO"].corr(rw["VTI"])), "te_weekly": te(rw["VFMO"] - rw["VTI"])}
    return out


def crash_block(b: dict) -> dict:
    r = b["real"]
    names = [*EIGHT, "GARP", *C.QUALITY, "SPY", "RSP"]
    out = {"peak_month": CRASH["peak_month"], "late_jul": CRASH["late_jul"], "early_nov": CRASH["early_nov"], "falls": {}}
    for n in names:
        s = r[n].dropna()
        peak = s.loc[CRASH["peak_month"][0]:CRASH["peak_month"][1]]
        out["falls"][n] = {"late_jul": C.crash_fall(s, CRASH["peak_month"], CRASH["late_jul"]), "early_nov": C.crash_fall(s, CRASH["peak_month"], CRASH["early_nov"]),
                           "peak_date": str(peak.idxmax().date())}
    return out


def drawdown_block(b: dict) -> dict:
    out = {}
    for tag, src, key in (("long", b["long"], "long"), ("live", b["real"], "live")):
        d = cut(src, *WIN[key], ["SPMO", "MTUM", "SPY"])
        out[tag] = {n: {**C.recovery_years(d[n]), "longest": C.longest_underwater(d[n])} for n in d}
    d = cut(b["real"], *WIN["live"], ["SPMO", "MTUM", "SPY"])
    out["calendar"] = {str(y): {n: float(C.calendar_returns(d[n]).loc[y]) for n in d} for y in (2022, 2023)}
    return out


def blend_run(name: str, df: pd.DataFrame, cost: float, d1: bool = False):
    cols = list(C.BLENDS[name])
    px = df[cols]
    w = pd.DataFrame(C.BLENDS[name], px.index)
    schedule = P3.period_ends(px.index, "Y")
    if d1:
        schedule = P3.next_session(px.index, schedule)
    return sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, initial=INITIAL)


def blend_levels(names, df: pd.DataFrame, cost: float = COST, d1: bool = False) -> pd.DataFrame:
    out = {}
    for n in names:
        eq = blend_run(n, df, cost, d1).gross.equity
        out[n] = eq / eq.iloc[0]
    return pd.DataFrame(out)


def span_stats(level: pd.Series, spy: pd.Series, cash: pd.Series) -> dict:
    h = headline(level, cash)
    return {"cagr": h["cagr"], "vol": h["vol"], "max_drawdown": h["max_drawdown"], "sharpe_rf0": h["sharpe_rf0"], "worst_5y": C.worst_window(level, 5),
            "share_behind_spy_5y": C.share_behind(level, spy, 5), "end_multiple": h["end_multiple"]}


def blends_block(b: dict) -> tuple[dict, dict]:
    cash = b["cash"]
    out, curves = {}, {}
    long = cut(b["long"], *WIN["long"], ["SPMO", "MTUM", "QUAL", "SPHQ", "SPY"])
    live = cut(b["real"], *WIN["live"], ["SPMO", "MTUM", "QUAL", "SPHQ", "SPY"])
    value = cut(b["real"], *WIN["value"], ["SPMO", "AVUV", "SPY"])
    for tag, df, names in (("long", long, ("BLEND_SM", "BLEND_QQ", "BLEND_MQ")), ("live", live, ("BLEND_SM", "BLEND_QQ", "BLEND_MQ")), ("value", value, ("BLEND_MV",))):
        lv = blend_levels(names, df)
        full = pd.concat([df, lv], axis=1)
        curves[tag] = full
        out[tag] = {"window": [str(df.index[0].date()), str(df.index[-1].date())], "series": {n: span_stats(full[n], full["SPY"], cash) for n in full}}
        out[tag]["costs"] = {}
        for label, kw in (("base", {}), ("no_cost", {"cost": 0.0}), ("cost_2x", {"cost": 2 * COST}), ("cost_3x", {"cost": 3 * COST}), ("d_plus_1", {"d1": True})):
            x = blend_levels(names, df, **kw)
            out[tag]["costs"][label] = {n: cagr(x[n]) for n in x}
        out[tag]["bootstrap"] = boots(full, (("BLEND_SM", "SPMO"), ("BLEND_SM", "MTUM"), ("BLEND_SM", "SPY"), ("BLEND_MQ", "SPMO"), ("BLEND_QQ", "SPY"), ("BLEND_MV", "SPMO"), ("BLEND_MV", "SPY")))
    return out, curves


def quality_block(b: dict) -> dict:
    cash = b["cash"]
    qual = [*C.QUALITY]
    d = cut(b["real"], *WIN["quality"], [*qual, "SPY", "RSP", "SPMO", "MTUM"])
    out = {**heads(d, cash), "bootstrap": boots(d, (("QUAL", "SPY"), ("SPHQ", "SPY"), ("JQUA", "SPY"), ("QGRO", "SPY"), ("SPHQ", "QUAL"), ("SPMO", "QUAL"), ("QGRO", "SPY")))}
    out["tracking_error"] = {n: te(weekly(d, [n])[n]) for n in qual}
    p = cut(b["real"], "2013-07-18", LAST, ["QUAL", "SPHQ", "SPY"])
    gap = C.rolling_cagr_diff(p["SPHQ"], p["QUAL"], 5)
    cal = C.calendar_diff(p["SPHQ"], p["QUAL"])
    out["rotation_qual_sphq"] = {"window": [str(p.index[0].date()), str(p.index[-1].date())], "cagr": {n: cagr(p[n]) for n in p}, "share_5y_sphq_ahead": float((gap > 0).mean()), "n_5y_windows": int(len(gap)),
                                 "years_sphq_ahead": int((cal > 0).sum()), "years_qual_ahead": int((cal < 0).sum()), "calendar_gap": {str(y): float(v) for y, v in cal.items()}, "gap_5y_latest": float(gap.iloc[-1])}
    fac = b["factors"]
    X = pd.DataFrame({k: fac[k] for k in FACTORS})
    ex = {}
    for n in (*EIGHT, *qual):
        s = b["real"][n].dropna()
        y = (s.pct_change() - b["spy"].pct_change()).loc[str((s.index[0] + pd.Timedelta(days=1)).date()):FACTOR_END]
        ex[n] = {**C.exposures(y, X), "window": [str(y.index[0].date()), str(y.index[-1].date())]}
    out["exposures"] = ex
    return out


def oos_block(b: dict) -> dict:
    names = ["SPHQ", "QUAL", "JQUA", "QGRO", "SPMO", "MTUM", "JMOM", "VFMO", "QMOM", "FDMO", "PDP", "SPY"]
    d = cut(b["real"], *WIN["oos141"], names)
    return {**heads(d, b["cash"]), "bootstrap": boots(d, (("SPHQ", "QUAL"), ("SPHQ", "JQUA"), ("SPHQ", "QGRO"), ("SPMO", "MTUM"), ("SPMO", "JMOM"), ("SPMO", "VFMO"), ("SPMO", "QMOM"), ("SPMO", "SPY")))}


def robustness_block(b: dict, blends: dict) -> dict:
    """The proxy with the fitted alpha on the long window, and the sub-periods and rules under it."""
    cash = b["cash"]
    out = {}
    d = cut(b["alpha"], *WIN["long"], ["SPMO", "MTUM", "QUAL", "SPHQ", "SPY"])
    out["alpha_long"] = {**heads(d, cash), "bootstrap": boots(d, (("SPMO", "SPY"), ("MTUM", "SPY"), ("SPMO", "MTUM")))}
    bl = blend_levels(("BLEND_SM", "BLEND_QQ", "BLEND_MQ"), d)
    out["alpha_blends"] = {n: span_stats(bl[n], d["SPY"], cash) for n in bl}
    sub = {}
    for name, (a, z) in SUBS.items():
        if name == "last 12 months":
            continue
        e = cut(b["alpha"], a, z, ["SPMO", "MTUM", "SPY"])
        sub[name] = {n: cagr(e[n]) for n in e}
    out["alpha_sub_periods"] = sub
    out["alpha_rotation"] = {"share_5y_mtum_ahead": float((C.rolling_cagr_diff(d["SPMO"], d["MTUM"], 5) < 0).mean()), "gap_cagr": cagr(d["SPMO"]) - cagr(d["MTUM"])}
    return out


def relative_block(b: dict) -> dict:
    d = cut(b["real"], *WIN["live"], ["SPMO", "MTUM", "QUAL", "SPHQ", "SPY", "RSP"])
    eq = INITIAL * d
    out = {}
    for a, c in (("SPMO", "SPY"), ("MTUM", "SPY"), ("QUAL", "SPY"), ("SPHQ", "SPY"), ("SPMO", "RSP")):
        out[f"{a} vs {c}"] = {str(h): telltale(windows(eq[a], eq[c], h, warmup=BARS["warmup"]), h) for h in BARS["rolling_windows_years"]}
    return out


def gates_block(b: dict) -> dict:
    pbo_df = cut(b["real"], *WIN["pbo"], [*PBO_FUNDS])
    bl = blend_levels(list(C.BLENDS), cut(b["real"], *WIN["pbo"], ["SPMO", "MTUM", "QUAL", "SPHQ", "AVUV"]))
    allc = pd.concat([pbo_df, bl], axis=1)
    cols = [*PBO_FUNDS, *C.BLENDS]
    mat = np.column_stack([allc[n].pct_change().fillna(0.0).to_numpy() for n in cols])
    live_real = cut(b["real"], *WIN["live"], ["SPMO", "MTUM", "QUAL", "SPHQ", "SPY"])
    base = {n: INITIAL * live_real[n] for n in live_real}
    base["BLEND_SM"], base["BLEND_MQ"] = (blend_run(n, live_real, COST).gross.equity for n in ("BLEND_SM", "BLEND_MQ"))
    out = {"pbo_configurations": cols, "pbo_window": [str(allc.index[0].date()), str(allc.index[-1].date())]}
    for n in GATE_NAMES:
        rerun = (lambda m, n=n: blend_run(n, live_real, COST * m).gross.equity) if n in C.BLENDS else (lambda m: None)
        g = run_gates(base[n], config=META["validation"], seed=SEED, rerun=rerun, pbo_returns=mat)
        out[n] = {"passes": g["passes"], "overall_pass": all(g["passes"].get(x, False) for x in REQUIRED), "detail": g["gates"]}
    return out


# ---- parity with post #6 -----------------------------------------------------------------------------

def parity_block(s: dict, long_key: str) -> dict:
    """The rebuild against the numbers of post #6, cell by cell. `kind` is `real` (real funds over the post's own window) or `proxy` (a long cell of SPMO or MTUM:
    outside the tolerance by construction); `within` is computed for both and counted apart."""
    p, t = META["parity"]["post"], BARS["parity_tolerance"]
    cells = []

    def cell(name, want, got, tol, kind="real"):
        if any(c["cell"] == name.removesuffix(" (OP comment)") and abs(c["post"] - want) < 0.0011 for c in cells):
            return  # the post quotes some numbers twice (drawdown, blend table, OP comments); count each comparison once
        cells.append({"cell": name, "post": want, "got": None if got is None else float(got), "kind": kind,
                      "within": None if got is None else bool(abs(got - want) <= tol + 1e-12)})

    lp = s["long"][long_key]["headline"]
    for n, (c, v, sh, dd) in p["long"].items():
        k = "real" if n == "SPY" else "proxy"
        cell(f"{n} CAGR, long", c, lp[n]["cagr"], t["cagr"], k)
        cell(f"{n} volatility, long", v, lp[n]["vol"], t["vol"], k)
        cell(f"{n} Sharpe (no risk-free), long", sh, lp[n]["sharpe_rf0"], t["sharpe"], k)
        cell(f"{n} max drawdown, long", dd, lp[n]["max_drawdown"], t["max_drawdown"], k)
    sub = s["long"]["sub_periods"]
    for name, want in p["sub_periods_cagr"].items():
        k = "real" if name in ("2015-10 to now (both real)", "last 12 months") else "proxy"
        for n, v in want.items():
            cell(f"{n} CAGR, {name}", v, sub[name][n]["cagr"], t["cagr"], "real" if n == "SPY" else k)
    ro, rl = p["rotation"], s["rotation"]
    cell("share of 5-year windows with MTUM ahead", ro["mtum_ahead_5y_share"], rl["long"]["share_5y_mtum_ahead"], 0.05, "proxy")
    cell("calendar years SPMO ahead", ro["calendar_years_spmo_ahead"], rl["long"]["years_spmo_ahead"], 1, "proxy")
    cell("calendar years MTUM ahead", ro["calendar_years_mtum_ahead"], rl["long"]["years_mtum_ahead"], 1, "proxy")
    for y, v in zip(range(2021, 2027), ro["spmo_gap_pp_2021_to_2026"]):
        cell(f"SPMO minus MTUM in {y} (points)", v, 100 * rl["live"]["calendar_gap"][str(y)], 1.0)
    cell("prior record of the 5-year gap before 2021 (points)", ro["prior_record_gap_pp_2000"], 100 * rl["long"]["gap_5y_max_before_2021"]["gap"], 1.0, "proxy")
    for k, v in p["rules"].items():
        key = {"2020-12 to 2024-02": "2020-12-01 to 2024-02-29", "2024-03 to 2026-11": "2024-03-01 to 2026-11-27"}[k]
        for n, x in v.items():
            cell(f"{n} CAGR, {k}", x, s["long"]["rules"][key][n], t["cagr"])
    e8 = s["etf8"]["funds"]
    for n, (c, tev) in p["etf8_cagr_te"].items():
        cell(f"{n} CAGR, etf8", c, e8[n]["cagr"], t["cagr"])
        if tev is not None:
            cell(f"{n} tracking error, etf8", tev, e8[n]["tracking_error"], t["te"])
    for n, (v, bt, co, dd) in p["etf8_risk"].items():
        cell(f"{n} volatility, etf8", v, e8[n]["vol"], t["vol"])
        cell(f"{n} beta, etf8", bt, e8[n]["beta"], 0.05)
        cell(f"{n} correlation with SPY, etf8", co, e8[n]["corr_spy"], t["corr"])
        cell(f"{n} max drawdown, etf8", dd, e8[n]["max_drawdown"], t["max_drawdown"])
    ac, a8, af = p["active_corr_weekly"], s["active"]["etf8"]["corr"], s["active"]["fmtm"]["corr"]
    cell("active corr SPMO-MTUM, etf8", ac["SPMO_MTUM_etf8"], a8["SPMO"]["MTUM"], t["corr"])
    cell("active corr VFMO-QMOM, etf8", ac["VFMO_QMOM_etf8"], a8["VFMO"]["QMOM"], t["corr"])
    cell("active corr SPMO-QMOM, etf8", ac["SPMO_QMOM_etf8"], a8["SPMO"]["QMOM"], t["corr"])
    cell("active corr SPMO-MTUM, FMTM's life", ac["SPMO_MTUM_fmtm_life"], af["SPMO"]["MTUM"], t["corr"])
    cell("active corr FMTM-SPMO, FMTM's life", ac["FMTM_SPMO_fmtm_life"], af["FMTM"]["SPMO"], t["corr"])
    cell("active corr FMTM-PDP, FMTM's life", ac["FMTM_PDP_fmtm_life"], af["FMTM"]["PDP"], t["corr"])
    dd = p["drawdown"]
    dl, dv = s["drawdown"]["long"], s["drawdown"]
    cell("SPMO max drawdown, long", dd["SPMO_max"], dl["SPMO"]["max_drawdown"], t["max_drawdown"], "proxy")
    cell("SPMO longest time below a peak, long (years)", dd["SPMO_recovery_years"], dl["SPMO"]["longest"]["years"], 0.5, "proxy")
    cell("MTUM longest time below a peak, long (years)", dd["MTUM_recovery_years"], dl["MTUM"]["longest"]["years"], 0.5, "proxy")
    cell("SPY longest time below a peak, long (years)", dd["SPY_recovery_years"], dl["SPY"]["longest"]["years"], 0.5)
    for y in ("2022", "2023"):
        for n, v in dd[f"calendar_{y}"].items():
            cell(f"{n} return in {y}", v, dv["calendar"][y][n], t["cagr"])
    for pt, d in p["crash_fall"].items():
        for n, v in d.items():
            cell(f"{n} fall at {pt}", v, s["crash"]["falls"][n][pt], t["max_drawdown"] / 2)
    bl = s["blends"]["long"]["series"]
    for n, (c, md, w5, sh) in p["blend"].items():
        cell(f"{n} CAGR, long", c, bl[n]["cagr"], t["cagr"], "proxy")
        cell(f"{n} max drawdown, long", md, bl[n]["max_drawdown"], t["max_drawdown"], "proxy")
        cell(f"{n} worst 5 years a year, long", w5, bl[n]["worst_5y"], t["cagr"], "proxy")
        cell(f"{n} share of 5-year windows behind SPY, long", sh, bl[n]["share_behind_spy_5y"], 0.05, "proxy")
    cell("BLEND_SM CAGR since 2015", p["blend_since_2015"]["BLEND_SM"], s["blends"]["live"]["series"]["BLEND_SM"]["cagr"], t["cagr"])
    cell("SPMO CAGR since 2015", p["blend_since_2015"]["SPMO"], s["blends"]["live"]["series"]["SPMO"]["cagr"], t["cagr"])
    oc = p["op_comments"]
    for n, v in oc["etf8_cagr"].items():
        cell(f"{n} CAGR, etf8 (OP comment)", v, e8[n]["cagr"], t["cagr"])
    cell("SPMO beats RSP in 5-year windows (share)", oc["spmo_beats_rsp_5y_share"], s["rotation"]["live"]["spmo_beats_rsp_5y"], 0.05)
    cell("MTUM beats RSP in 5-year windows (share)", oc["mtum_beats_rsp_5y_share"], s["rotation"]["live"]["mtum_beats_rsp_5y"], 0.05)
    for n, v in oc["corr_active_rsp_less_spy"].items():
        cell(f"active corr {n} with RSP less SPY", v, s["active"]["etf8"]["corr_with_RSP_less_spy"][n], t["corr"])
    for n, v in oc["vs_spy_pp"].items():
        cell(f"{n} CAGR minus SPY, etf8 (points)", v, 100 * e8[n]["cagr_minus_spy"], 0.5)
    real = [c for c in cells if c["kind"] == "real"]
    prox = [c for c in cells if c["kind"] == "proxy"]
    return {"window": WIN["long_post"], "cells": cells, "n_real": len(real), "n_real_within": sum(bool(c["within"]) for c in real), "n_proxy": len(prox), "n_proxy_within": sum(bool(c["within"]) for c in prox),
            "not_reproducible": list(p["not_reproducible"]) if isinstance(p["not_reproducible"], list) else [p["not_reproducible"]]}


def truncate(b: dict, end: str) -> dict:
    return {**b, **{k: b[k].loc[:end] for k in ("spy", "real", "long", "alpha")}}


def parity_with_post(b: dict, out: dict) -> dict:
    """The parity cells on the post's own window (data to 2026-11-12, the session before it was published; not registered as a window, the cells are) and
    the same cells on the base window (to 2026-11-27). The crash falls are the same on both: their windows end on 2026-11-13."""
    bp = truncate(b, WIN["long_post"][1])
    sp = _plain({"long": long_block(bp), "rotation": rotation_block(bp), "etf8": etf8_block(bp), "active": active_block(bp), "drawdown": drawdown_block(bp),
                 "blends": blends_block(bp)[0], "crash": out["crash"]})
    par, reb = parity_block(sp, "long_post"), parity_block(out, "long")
    assert [c["cell"] for c in par["cells"]] == [c["cell"] for c in reb["cells"]], "the two windows must list the same parity cells"
    for c, r in zip(par["cells"], reb["cells"]):
        c["rebuilt"], c["rebuilt_within"] = r["got"], r["within"]
    par["window_post_end"] = [sp["long"]["live"]["window"][0], sp["long"]["live"]["window"][1]]
    return par


# ---- trials and verdicts ---------------------------------------------------------------------------

def n_trials() -> dict:
    n = len(C.CONFIGURATIONS)
    return {"total": n, "legacy": 2, "family": n + 2, "configurations": list(C.CONFIGURATIONS)}


def verdicts(s: dict) -> dict:
    """H1 to H9 recomputed from the summary and the bars of meta.yaml."""
    bar = BARS
    hl = s["long"]["long"]["headline"]
    h1 = (hl["SPMO"]["cagr"] - hl["SPY"]["cagr"] >= bar["h1"]["excess_cagr_min"] and hl["MTUM"]["cagr"] - hl["SPY"]["cagr"] >= bar["h1"]["excess_cagr_min"]
          and abs(hl["SPMO"]["cagr"] - hl["MTUM"]["cagr"]) <= bar["h1"]["pair_gap_abs_max"])
    live = s["long"]["live"]["headline"]
    cal = s["rotation"]["live"]["calendar_gap"]
    h2 = (live["SPMO"]["cagr"] - live["MTUM"]["cagr"] >= bar["h2"]["gap_min"] and all(cal[str(y)] > 0 for y in bar["h2"]["years_all_spmo"]))
    rl = s["long"]["rules"]
    h3 = all(v["SPMO"] - v["MTUM"] >= bar["h3"]["gap_min"] for v in rl.values())
    a = s["active"]["etf8"]
    h4 = (a["spmo_top_partner"] == "MTUM") == bar["h4"]["spmo_mtum_top"] and (a["family"]["within"] > a["family"]["between"]) == bar["h4"]["within_gt_cross"]
    falls = s["crash"]["falls"]
    h5 = all(falls[n][p] >= bar["h5"]["fall_min"] for n in bar["h5"]["funds"] for p in ("late_jul", "early_nov")) and all(falls["SPY"][p] <= bar["h5"]["spy_fall_max"] for p in ("late_jul", "early_nov"))
    bl = s["blends"]["long"]["series"]
    dd_best = max(bl["SPMO"]["max_drawdown"], bl["MTUM"]["max_drawdown"])
    h6 = (bl["BLEND_SM"]["max_drawdown"] >= dd_best) == bar["h6"]["maxdd_no_deeper_than_best"] and bl["BLEND_SM"]["cagr"] >= (bl["SPMO"]["cagr"] + bl["MTUM"]["cagr"]) / 2 - bar["h6"]["cagr_tolerance_vs_mean"]
    h7 = all(s["factors"][n]["mean"] > 0 and s["factors"][n]["t"] >= bar["h7"]["t_min"] for n in bar["h7"]["factors"])
    q = s["active"]["quality"]
    qf = [falls[n]["early_nov"] for n in bar["h8"]["quality"]]
    mf = [falls[n]["early_nov"] for n in EIGHT]
    h8 = q["quality_x_momentum_mean"] < q["within_large_momentum"] and max(qf) < min(mf)
    o = s["oos141"]["headline"]
    h9 = all(o[bar["h9"]["quality_winner"]]["cagr"] > o[n]["cagr"] for n in bar["h9"]["quality_rest"]) and all(o[bar["h9"]["momentum_winner"]]["cagr"] > o[n]["cagr"] for n in bar["h9"]["momentum_rest"])
    return {f"H{i}": bool(v) for i, v in enumerate((h1, h2, h3, h4, h5, h6, h7, h8, h9), 1)}


# ---- the run ---------------------------------------------------------------------------------------

def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, (pd.Timestamp, pd.Period)):
        return str(o.date()) if isinstance(o, pd.Timestamp) else str(o)
    return o


def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = prices()
    fac = factors()
    b = build(px, fac)
    t = tick("series and proxies", t0)
    fblock, mon = factors_block(fac)
    blends, curves = blends_block(b)
    t = tick("factors and blends", t0)
    out = {"data": data_block(px, b), "proxy_check": proxy_block(b), "factors": fblock, "long": long_block(b), "rotation": rotation_block(b), "etf8": etf8_block(b),
           "active": active_block(b), "crash": crash_block(b), "drawdown": drawdown_block(b), "blends": blends, "quality": quality_block(b), "oos141": oos_block(b)}
    t = tick("blocks", t0)
    out["robustness"] = robustness_block(b, blends)
    out["relative"] = relative_block(b)
    t = tick("robustness", t0)
    out["gates"] = gates_block(b)
    t = tick("gates", t0)
    out = _plain(out)
    out["parity"] = parity_with_post(b, out)
    out["n_trials"], out["n_trials_family"], out["seed"] = n_trials(), trials.family_n(META["family"]), SEED
    out["verdicts"] = verdicts(out)
    return out, {"b": b, "mon": mon, "curves": curves}


# ---- figures ---------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def _shade(fig, x0: str, x1: str, label: str):
    fig.add_vrect(x0=x0, x1=x1, fillcolor="#999999", opacity=0.14, line_width=0, annotation_text=label, annotation_position="top left", annotation_font_size=12)
    return fig


def figures(s: dict, x: dict) -> None:
    from oq_tools.report import charts
    b, curves = x["b"], x["curves"]
    spmo_launch = str(b["real"]["SPMO"].dropna().index[0].date())

    d = cut(b["long"], *WIN["long"], ["SPMO", "MTUM", "SPY"])
    g = pd.concat([d, curves["long"][["BLEND_SM"]]], axis=1)
    f = charts.line(g, title="Growth of 1: SPMO, MTUM, their 50/50 blend and the S&P 500", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date",
                    subtitle="June 1994 to November 2026; before each launch SPMO and MTUM are the proxy (SPY + beta x MOM - fee), shaded")
    _save(_shade(f, str(g.index[0].date()), spmo_launch, "proxy: SPMO to 2015-10, MTUM to 2013-04"), "fig01-growth-long.png")

    roll = pd.DataFrame({"SPMO - MTUM": C.rolling_cagr_diff(d["SPMO"], d["MTUM"], 5), "SPMO - SPY": C.rolling_cagr_diff(d["SPMO"], d["SPY"], 5), "MTUM - SPY": C.rolling_cagr_diff(d["MTUM"], d["SPY"], 5)})
    f = charts.line(roll, title="Return gap over every 5-year window, a year", percent=True, dashes=True, y_title="annualised return gap", x_title="end of the window",
                    subtitle="Before the SPMO launch the gaps are the factor slopes, not the recipes (proxy shaded)")
    _save(_shade(f, str(roll.index[0].date()), spmo_launch, "proxy: SPMO to 2015-10, MTUM to 2013-04"), "fig02-rolling5y-diff.png")

    cal = C.calendar_diff(d["SPMO"], d["MTUM"])
    cal = cal[cal.index >= d.index[0].year + 1]
    _save(charts.bar(pd.DataFrame({"SPMO minus MTUM": cal}), title="SPMO minus MTUM, calendar year", value_format="{:+.0%}", y_title="return gap in the year",
                     subtitle="1995 to 2026 (2026 to 2026-11-27); the years before 2016 are the proxy"), "fig03-calendar-diff.png")

    dd = d / d.cummax() - 1
    _save(_shade(charts.line(dd, title="Drawdown from the previous peak, daily", percent=True, benchmark="SPY", dashes=True, y_title="drawdown", x_title="date",
                             subtitle="SPMO and MTUM before their launches are the proxy (shaded)"), str(dd.index[0].date()), spmo_launch, "proxy: SPMO to 2015-10, MTUM to 2013-04"), "fig04-drawdowns.png")

    fl = pd.DataFrame(s["crash"]["falls"]).T[["late_jul", "early_nov"]]
    fl.columns = ["end of July", "early November"]
    _save(charts.bar(fl.sort_values("early November"), title="Fall from the June 2026 peak", orientation="h", value_format="{:.0%}", y_title=None,
                     subtitle="Lowest close in each window over the highest close of June 2026, per fund"), "fig05-crash-2026.png")

    q = pd.DataFrame(s["active"]["quality"]["corr"]).loc[[*C.QUALITY, *SEVEN], [*C.QUALITY, *SEVEN]]
    _save(charts.heatmap(q, title="Correlation of the weekly active return against SPY", subtitle="Quality funds first, then the seven momentum funds; 2018-09 to 2026-11, values written in the cells",
                         text=q.map(lambda v: f"{v:.2f}")), "fig06-active-correlation.png")

    r = x["mon"]
    fp = pd.DataFrame({"MOM": r["MOM"].rolling(120).mean() * 12, "RMW": r["RMW"].rolling(120).mean() * 12}).dropna()
    fp.index = fp.index.to_timestamp()
    _save(charts.line(fp / 100, title="Ken French factors: mean of the last 10 years, a year", percent=True, dashes=True, y_title="annualised mean of the monthly factor", x_title="end of the window",
                      subtitle="MOM from 1926, RMW from 1963; a ten-year drought is a stretch below zero"), "fig07-factor-premia.png")

    qd = cut(b["real"], *WIN["quality"], [*C.QUALITY, "SPY"])
    _save(charts.line(qd, title="Growth of 1: the four quality ETFs and the S&P 500", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date",
                      subtitle="September 2018 to November 2026, all real funds"), "fig08-quality-growth.png")

    ratios = {}
    for fnd in C.FACTOR_OF:
        real = b["real"][fnd].dropna()
        d2 = pd.concat([real.pct_change(), b["spy"].pct_change(), b["factors"][C.FACTOR_OF[fnd]]], axis=1, keys=["f", "s", "x"], sort=True).dropna().loc[str((real.index[0] + pd.Timedelta(days=1)).date()):FACTOR_END]
        proxy = (1 + d2["s"] + s["proxy_check"][fnd]["beta"] * d2["x"] - C.ER[fnd] / C.TRADING_DAYS).cumprod()
        ratios[f"{fnd} real"] = (1 + d2["f"]).cumprod() / (1 + d2["s"]).cumprod()
        ratios[f"{fnd} proxy"] = proxy / (1 + d2["s"]).cumprod()
    _save(charts.line(pd.DataFrame(ratios), title="The real funds against their proxies, relative to SPY", log=True, dashes=True, y_title="fund over SPY, 1 at launch (log)", x_title="date",
                      subtitle="The proxy has no alpha and pays the fee; the gap is the factor's recent regime (shown in the real window only)"), "fig09-proxy-fit.png")

    bl = pd.concat([cut(b["long"], *WIN["long"], ["SPMO", "MTUM", "SPY"]), curves["long"][["BLEND_SM", "BLEND_QQ", "BLEND_MQ"]]], axis=1)
    _save(_shade(charts.line(bl, title="The blends: 50/50 SPMO/MTUM, SPHQ/QUAL and SPMO/QUAL, rebalanced yearly", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date",
                             subtitle="5 bps a side, no tax; before the launches the funds are proxies (shaded)"), str(bl.index[0].date()), spmo_launch, "proxy: SPMO to 2015-10, MTUM to 2013-04"), "fig10-blends.png")

    live = cut(b["real"], *WIN["live"], ["SPMO", "MTUM", "QUAL", "SPHQ", "SPY"])
    rel = pd.DataFrame({n: relative_equity(live[n], live["SPY"]) for n in ("SPMO", "MTUM", "QUAL", "SPHQ")})
    _save(charts.line(rel, title="Each fund relative to SPY", benchmark=None, dashes=True, y_title="ratio of the curves (1 = level)", x_title="date",
                      subtitle="October 2015 to November 2026, real funds; above 1 the fund is ahead of SPY"), "fig11-relative.png")


# ---- tables ----------------------------------------------------------------------------------------

def _p(x, d=1):
    return None if x is None else f"{100 * x:.{d}f}%"


def proxy_table(s: dict) -> str:
    rows = [{"Fund": f, "Factor": v["factor"], "Fit from": v["start"], "Beta": f"{v['beta']:.3f}", "Alpha a year": _p(v["alpha_per_year"]), "R²": f"{v['r2']:.3f}",
             "Monthly corr.": f"{v['corr_monthly']:.3f}", "Monthly TE": _p(v["tracking_error_monthly"]), "Real CAGR": _p(v["cagr_real"], 2), "Proxy, no alpha": _p(v["cagr_proxy_base"], 2),
             "Proxy, fitted alpha": _p(v["cagr_proxy_alpha"], 2), "SPY CAGR": _p(v["cagr_spy"], 2)} for f, v in s["proxy_check"].items()]
    return markdown_table(rows, list(rows[0]))


def factors_table(s: dict) -> str:
    rows = [{"Factor": n, "Window": f"{v['window'][0]} to {v['window'][1]}", "Months": v["n"], "Mean a year": f"{v['annual_mean']:.2f}%", "t": f"{v['t']:.2f}",
             "10-year windows below zero": _p(v["droughts_10y"]["share_negative"], 1)} for n, v in s["factors"].items()]
    rows[-1]["Window"] += f" (corr. with MOM {s['factors']['AQR_momentum']['corr_with_kf_mom']:.2f})"
    return markdown_table(rows, list(rows[0]))


def long_table(s: dict) -> str:
    h = s["long"]["long"]["headline"]
    rows = [{"Series": n, "CAGR": _p(v["cagr"], 2), "Vol": _p(v["vol"]), "Sharpe (no rf)": f"{v['sharpe_rf0']:.2f}", "Sharpe (excess of CASHX)": f"{v['sharpe']:.2f}",
             "Max DD": _p(v["max_drawdown"]), "Growth of 1": f"{v['end_multiple']:.0f}"} for n, v in h.items()]
    return markdown_table(rows, list(rows[0]))


def sub_table(s: dict) -> str:
    rows = [{"Period": k, "SPMO": _p(v["SPMO"]["cagr"]), "MTUM": _p(v["MTUM"]["cagr"]), "SPY": _p(v["SPY"]["cagr"]), "SPMO − MTUM (pp)": f"{100 * (v['SPMO']['cagr'] - v['MTUM']['cagr']):+.1f}"}
            for k, v in s["long"]["sub_periods"].items()]
    rows += [{"Period": k, "SPMO": _p(v["SPMO"]), "MTUM": _p(v["MTUM"]), "SPY": _p(v["SPY"]), "SPMO − MTUM (pp)": f"{100 * (v['SPMO'] - v['MTUM']):+.1f}"} for k, v in s["long"]["rules"].items()]
    return markdown_table(rows, list(rows[0]))


def rotation_table(s: dict) -> str:
    L, V = s["rotation"]["long"], s["rotation"]["live"]
    rows = [{"Measure": "5-year windows with MTUM ahead of SPMO", "Long (proxy before launch)": _p(L["share_5y_mtum_ahead"], 0), "Live (both real)": _p(V["share_5y_mtum_ahead"], 0)},
            {"Measure": "Calendar years SPMO ahead / MTUM ahead", "Long (proxy before launch)": f"{L['years_spmo_ahead']} / {L['years_mtum_ahead']}", "Live (both real)": f"{V['years_spmo_ahead']} / {V['years_mtum_ahead']}"},
            {"Measure": "5-year gap SPMO − MTUM today (pp a year)", "Long (proxy before launch)": f"{100 * L['gap_5y_latest']:+.1f}", "Live (both real)": f"{100 * V['gap_5y_latest']:+.1f}"},
            {"Measure": "Largest calendar-year gap SPMO − MTUM (pp)", "Long (proxy before launch)": f"{100 * L['year_record']['gap']:+.1f} in {L['year_record']['year']}", "Live (both real)": f"{100 * V['year_record']['gap']:+.1f} in {V['year_record']['year']}"},
            {"Measure": "Largest gap before 2021 (pp)", "Long (proxy before launch)": f"{100 * L['record_before_2021']['gap']:+.1f} in {L['record_before_2021']['year']}", "Live (both real)": f"{100 * V['record_before_2021']['gap']:+.1f} in {V['record_before_2021']['year']}"},
            {"Measure": "Largest 5-year gap before 2021 (pp a year, window end)", "Long (proxy before launch)": f"{100 * L['gap_5y_max_before_2021']['gap']:+.1f} ({L['gap_5y_max_before_2021']['date']})", "Live (both real)": None},
            {"Measure": "SPMO behind SPY in 5-year windows", "Long (proxy before launch)": _p(L["spmo_behind_spy_5y"], 0), "Live (both real)": _p(V["spmo_behind_spy_5y"], 0)},
            {"Measure": "MTUM behind SPY in 5-year windows", "Long (proxy before launch)": _p(L["mtum_behind_spy_5y"], 0), "Live (both real)": _p(V["mtum_behind_spy_5y"], 0)},
            {"Measure": "SPMO / MTUM ahead of RSP in 5-year windows", "Long (proxy before launch)": None, "Live (both real)": f"{_p(V['spmo_beats_rsp_5y'], 0)} / {_p(V['mtum_beats_rsp_5y'], 0)}"}]
    return markdown_table(rows, list(rows[0]))


def calendar_table(s: dict) -> str:
    cal = s["long"]["live"]["calendar"]
    years = sorted(cal["SPMO"], key=int)
    rows = [{"Year": y, "SPMO": _p(cal["SPMO"][y]), "MTUM": _p(cal["MTUM"][y]), "SPY": _p(cal["SPY"][y]), "SPMO − MTUM (pp)": f"{100 * (cal['SPMO'][y] - cal['MTUM'][y]):+.1f}"} for y in years]
    return markdown_table(rows, list(rows[0]))


def etf8_table(s: dict) -> str:
    rows = [{"Fund": n, "CAGR": _p(v["cagr"]), "Vol": _p(v["vol"]), "Beta": f"{v['beta']:.2f}", "Corr. SPY": f"{v['corr_spy']:.2f}", "Tracking error": _p(v["tracking_error"]), "Max DD": _p(v["max_drawdown"]),
             "CAGR − SPY (pp)": f"{100 * v['cagr_minus_spy']:+.1f}"} for n, v in s["etf8"]["funds"].items()]
    return markdown_table(rows, list(rows[0]))


def fmtm_table(s: dict) -> str:
    rows = [{"Fund": n, "CAGR": _p(v["cagr"]), "Vol": _p(v["vol"]), "Tracking error": _p(v["tracking_error"]), "Max DD": _p(v["max_drawdown"])} for n, v in s["etf8"]["fmtm"]["funds"].items()]
    return markdown_table(rows, list(rows[0]))


def active_table(s: dict) -> str:
    a, f = s["active"]["etf8"], s["active"]["fmtm"]
    rows = [{"Measure": "SPMO's most correlated fund (2018-02 to 2026-11)", "Value": a["spmo_top_partner"]}]
    rows += [{"Measure": f"Active-return correlation SPMO–{n}", "Value": f"{v:.2f}"} for n, v in a["spmo_pairs"].items()]
    rows += [{"Measure": "Mean correlation within a family (large 4, small 3)", "Value": f"{a['family']['within']:.2f} ({a['family']['n_within']} pairs)"},
             {"Measure": "Mean correlation between the families", "Value": f"{a['family']['between']:.2f} ({a['family']['n_between']} pairs)"},
             {"Measure": "FMTM's life: SPMO–MTUM / FMTM–SPMO / FMTM–PDP", "Value": f"{f['corr']['SPMO']['MTUM']:.2f} / {f['corr']['FMTM']['SPMO']:.2f} / {f['corr']['FMTM']['PDP']:.2f}"},
             {"Measure": "FMTM's active return explained by MTUM, RSP and QUAL (R²)", "Value": f"{f['explained_by_mtum_rsp_qual']['r2']:.2f}"},
             {"Measure": "Active vs IWM−SPY (7 funds, range)", "Value": f"{min(a['corr_with_IWM_less_spy'].values()):.2f} to {max(a['corr_with_IWM_less_spy'].values()):.2f}"},
             {"Measure": "Active vs RSP−SPY: SPMO / MTUM", "Value": f"{a['corr_with_RSP_less_spy']['SPMO']:.2f} / {a['corr_with_RSP_less_spy']['MTUM']:.2f}"},
             {"Measure": "Active vs AVUV−SPY: SPMO / MTUM (2021-10 on)", "Value": f"{s['active']['value']['corr']['SPMO']['AVUV']:.2f} / {s['active']['value']['corr']['MTUM']['AVUV']:.2f}"},
             {"Measure": "Active vs AVLV−SPY: SPMO / MTUM (2021-10 on)", "Value": f"{s['active']['value']['corr']['SPMO']['AVLV']:.2f} / {s['active']['value']['corr']['MTUM']['AVLV']:.2f}"},
             {"Measure": "VFMO against VTI since 2021: weekly correlation / deviation a year", "Value": f"{s['active']['vfmo_vs_vti']['corr_weekly']:.2f} / {_p(s['active']['vfmo_vs_vti']['te_weekly'])}"}]
    return markdown_table(rows, ["Measure", "Value"])


def crash_table(s: dict) -> str:
    rows = [{"Fund": n, "Peak (June 2026)": v["peak_date"], "Fall, end of July": _p(v["late_jul"], 1), "Fall, early November": _p(v["early_nov"], 1)} for n, v in s["crash"]["falls"].items()]
    return markdown_table(rows, list(rows[0]))


def drawdown_table(s: dict) -> str:
    d = s["drawdown"]
    rows = [{"Fund": n, "Max DD, long (proxy)": _p(d["long"][n]["max_drawdown"], 1), "Years to recover the max DD (long)": f"{d['long'][n]['years']:.1f}" + ("" if d["long"][n]["recovered"] else "+"),
             "Longest time below a peak (long, years)": f"{d['long'][n]['longest']['years']:.1f}" + ("" if d["long"][n]["longest"]["recovered"] else "+"), "Longest from": d["long"][n]["longest"]["peak"][:7],
             "Max DD, live": _p(d["live"][n]["max_drawdown"], 1), "2022": _p(d["calendar"]["2022"][n], 1), "2023": _p(d["calendar"]["2023"][n], 1)} for n in ("SPMO", "MTUM", "SPY")]
    return markdown_table(rows, list(rows[0]))


def blends_long_table(s: dict) -> str:
    rows = [{"Series": n, "CAGR": _p(v["cagr"], 2), "Max DD": _p(v["max_drawdown"], 1), "Worst 5 years a year": _p(v["worst_5y"], 1), "5-year windows behind SPY": _p(v["share_behind_spy_5y"], 0),
             "Sharpe (no rf)": f"{v['sharpe_rf0']:.2f}"} for n, v in s["blends"]["long"]["series"].items() if n in ("SPMO", "MTUM", "SPY", "BLEND_SM", "BLEND_QQ", "BLEND_MQ", "QUAL", "SPHQ")]
    return markdown_table(rows, list(rows[0]))


def blends_live_table(s: dict) -> str:
    rows = [{"Series": n, "CAGR": _p(v["cagr"], 2), "Max DD": _p(v["max_drawdown"], 1), "Worst 5 years a year": _p(v["worst_5y"], 1), "5-year windows behind SPY": _p(v["share_behind_spy_5y"], 0)}
            for n, v in s["blends"]["live"]["series"].items()]
    v = s["blends"]["value"]
    rows += [{"Series": f"{n} (from {v['window'][0]})", "CAGR": _p(x["cagr"], 2), "Max DD": _p(x["max_drawdown"], 1), "Worst 5 years a year": _p(x["worst_5y"], 1),
              "5-year windows behind SPY": _p(x["share_behind_spy_5y"], 0)} for n, x in v["series"].items()]
    return markdown_table(rows, list(rows[0]))


def quality_table(s: dict) -> str:
    q = s["quality"]
    rows = [{"Fund": n, "CAGR": _p(v["cagr"], 1), "Vol": _p(v["vol"]), "Sharpe (no rf)": f"{v['sharpe_rf0']:.2f}", "Max DD": _p(v["max_drawdown"]), "Tracking error": _p(q["tracking_error"].get(n)),
             "Fall, early Nov": _p(s["crash"]["falls"][n]["early_nov"], 1) if n in s["crash"]["falls"] else None} for n, v in q["headline"].items() if n not in ("SPMO", "MTUM")]
    return markdown_table(rows, list(rows[0]))


def exposure_table(s: dict) -> str:
    rows = []
    for n, v in s["quality"]["exposures"].items():
        rows.append({"Fund": n, "Window": f"{v['window'][0][:7]} to {v['window'][1][:7]}", "MOM": f"{v['beta']['MOM']:+.2f} ({v['t']['MOM']:+.0f})", "RMW": f"{v['beta']['RMW']:+.2f} ({v['t']['RMW']:+.0f})",
                     "SMB": f"{v['beta']['SMB']:+.2f}", "HML": f"{v['beta']['HML']:+.2f}", "CMA": f"{v['beta']['CMA']:+.2f}", "R²": f"{v['r2']:.2f}"})
    return markdown_table(rows, list(rows[0]))


def quality_pair_table(s: dict) -> str:
    q, a, r = s["quality"], s["active"]["quality"], s["quality"]["rotation_qual_sphq"]
    rows = [{"Measure": "Mean active correlation, quality × large momentum (16 pairs)", "Value": f"{a['quality_x_momentum_mean']:.2f}"},
            {"Measure": "Mean active correlation within the large momentum family (6 pairs)", "Value": f"{a['within_large_momentum']:.2f}"},
            {"Measure": "Mean active correlation within the four quality funds (6 pairs)", "Value": f"{a['within_quality']:.2f}"},
            {"Measure": f"SPHQ − QUAL CAGR ({r['window'][0]} to {r['window'][1]})", "Value": f"{100 * (r['cagr']['SPHQ'] - r['cagr']['QUAL']):+.2f} pp a year"},
            {"Measure": "5-year windows with SPHQ ahead of QUAL", "Value": _p(r["share_5y_sphq_ahead"], 0)},
            {"Measure": "Calendar years SPHQ ahead / QUAL ahead", "Value": f"{r['years_sphq_ahead']} / {r['years_qual_ahead']}"},
            {"Measure": "Largest early-November fall among the four quality funds", "Value": _p(max(s["crash"]["falls"][n]["early_nov"] for n in C.QUALITY), 1)},
            {"Measure": "Smallest early-November fall among the eight momentum funds", "Value": _p(min(s["crash"]["falls"][n]["early_nov"] for n in EIGHT), 1)}]
    return markdown_table(rows, ["Measure", "Value"])


def oos_table(s: dict) -> str:
    o = s["oos141"]
    rows = [{"Fund": n, "Kind": "quality" if n in C.QUALITY else ("benchmark" if n == "SPY" else "momentum"), "CAGR": _p(v["cagr"], 1), "Max DD": _p(v["max_drawdown"])} for n, v in
            sorted(o["headline"].items(), key=lambda kv: -kv[1]["cagr"])]
    return markdown_table(rows, list(rows[0]))


def bootstrap_table(s: dict) -> str:
    rows = []
    for tag, blk in (("long", s["long"]["long"]), ("live", s["long"]["live"]), ("etf8", s["etf8"]), ("quality", s["quality"]), ("oos141", s["oos141"]), ("long, fitted alpha", s["robustness"]["alpha_long"])):
        for k, v in blk["bootstrap"].items():
            rows.append({"Window": tag, "Pair": k, "CAGR gap (pp)": f"{100 * v['diff']:+.2f}", "P(gap > 0)": f"{v['p_better']:.3f}", "90% interval (pp)": f"{100 * v['ci_low']:+.1f} to {100 * v['ci_high']:+.1f}"})
    return markdown_table(rows, list(rows[0]))


def robustness_table(s: dict) -> str:
    r = s["robustness"]
    rows = [{"Series": n, "Base proxy": _p(s["long"]["long"]["headline"][n]["cagr"], 2), "Fitted alpha": _p(r["alpha_long"]["headline"][n]["cagr"], 2)} for n in ("SPMO", "MTUM", "QUAL", "SPHQ", "SPY")]
    rows += [{"Series": n, "Base proxy": _p(s["blends"]["long"]["series"][n]["cagr"], 2), "Fitted alpha": _p(v["cagr"], 2)} for n, v in r["alpha_blends"].items()]
    return markdown_table(rows, list(rows[0]))


def blend_costs_table(s: dict) -> str:
    rows = []
    for tag in ("long", "live", "value"):
        c = s["blends"][tag]["costs"]
        for n in c["base"]:
            rows.append({"Blend": n, "Window": tag, "Base (5 bps)": _p(c["base"][n], 2), "No cost": _p(c["no_cost"][n], 2), "2×": _p(c["cost_2x"][n], 2), "3×": _p(c["cost_3x"][n], 2), "D+1": _p(c["d_plus_1"][n], 2)})
    return markdown_table(rows, list(rows[0]))


def periods_table(s: dict) -> str:
    r = s["robustness"]["alpha_sub_periods"]
    rows = [{"Period": k, "SPMO": _p(v["SPMO"]), "MTUM": _p(v["MTUM"]), "SPY": _p(v["SPY"])} for k, v in r.items()]
    rows.append({"Period": "5-year windows with MTUM ahead (fitted alpha)", "SPMO": _p(s["robustness"]["alpha_rotation"]["share_5y_mtum_ahead"], 0), "MTUM": None, "SPY": None})
    return markdown_table(rows, list(rows[0]))


def gates_table(s: dict) -> str:
    rows = []
    for n, g in s["gates"].items():
        if not isinstance(g, dict) or "detail" not in g:
            continue
        d = g["detail"]
        rows.append({"Series": n, "PBO": f"{d['pbo']['pbo']:.3f}", "DSR p (family n)": f"{d['dsr']['p_value_family']:.3f}", "Walk-forward": f"{d['walk_forward']['positive_windows']}/{d['walk_forward']['n_windows']}",
                     "Passes": ", ".join(k for k, v in g["passes"].items() if v) or "none", "Required five pass": "yes" if g["overall_pass"] else "no"})
    return markdown_table(rows, list(rows[0]))


def parity_table(s: dict) -> str:
    rows = [{"Cell": c["cell"], "Post": f"{c['post']:.3f}", "Parity (to 2026-11-12)": None if c["got"] is None else f"{c['got']:.3f}", "Rebuilt (to 2026-11-27)": None if c["rebuilt"] is None else f"{c['rebuilt']:.3f}",
             "Kind": c["kind"], "Within tolerance": {True: "yes", False: "no", None: "—"}[c["within"]]} for c in s["parity"]["cells"]]
    return markdown_table(rows, list(rows[0]))


def telltale_table(s: dict) -> str:
    rows = []
    for k, v in s["relative"].items():
        for h, t in v.items():
            rows.append({"Pair": k, "Window (years)": h, "Windows": t["n_windows"], "Share > 1": f"{t['p_gt1']:.2f}", "P10 ratio": f"{t['p10']:.2f}", "Median ratio": f"{t['median']:.2f}", "Worst": f"{t['worst']:.2f}"})
    return markdown_table(rows, list(rows[0]))


TABLES = (proxy_table, factors_table, long_table, sub_table, rotation_table, calendar_table, etf8_table, fmtm_table, active_table, crash_table, drawdown_table, blends_long_table, blends_live_table, quality_table,
          exposure_table, quality_pair_table, oos_table, bootstrap_table, robustness_table, blend_costs_table, periods_table, gates_table, parity_table, telltale_table)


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
