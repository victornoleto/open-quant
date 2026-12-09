"""Study return-stacking/001: RSSX rebuilt the way its prospectus describes it, against GDE and a hypothetical 100/100 GDE.

`uv run python studies/return-stacking/001-rssx-vs-gde/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows, fees and the
family come from meta.yaml, written before the first run. The funds (GDE, GDE100, RSSX and its variants, the BTC-neutral stress) are
built on the S&P 500, gold and bitcoin daily returns with the financing spread calibrated on the real GDE; the long proxy is tested
against the real RSSX over its 18 months of history (weekly fit, published holdings, a regression on SPY, GLD and IBIT); the
portfolios swap the 35% slot of the current portfolio through the simulator (monthly, 5 bps a side, one session of delay, 15% tax).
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
from oq_tools.validation.gates import REQUIRED, run_gates

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
E8 = C.load_008()
C7 = E8.load_007()
P3 = C7.load_003()


def _load_run_005():
    """The headline helper of study static-leverage/002's run, loaded from its file (not copied)."""
    spec = importlib.util.spec_from_file_location("run_005", STUDY.parents[1] / "static-leverage/002-beat-spy-static-stacks" / "src" / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


R5 = _load_run_005()
BARS = META["bars"]
SEED = META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["costs"]["tax_rate"]
INITIAL = 10_000.0
WIN = {k: [str(d) for d in v] for k, v in META["windows"].items() if isinstance(v, list)}
TICKERS = sorted(set(META["datasets"]["tickers"]) | set(E8.META["datasets"]["tickers"]) | set(C7.META["datasets"]["tickers"]))
GRID = np.round(np.arange(0.0, 0.0201, 0.0005), 4)
LONG_COLUMNS = ("GDE", "GDE100", "RSSX", "RSSX_BTCN", "RSSX80_COST", "RSSX80")
LOOKBACKS = (20, 60, 120, 252, 504)
BOOT = BARS["bootstrap"]
FUND_PAIRS = (("RSSX", "GDE"), ("GDE100", "GDE"), ("RSSX", "GDE100"), ("RSSX", "RSSX80_COST"), ("RSSX", "SPY"), ("RSSX_BTCN", "GDE100"))
PORT_PAIRS = (("CUR_GDE100", "CUR_GDE"), ("CUR_RSSX", "CUR_GDE"), ("CUR_BTCN", "CUR_GDE"), ("CUR_BTCN", "CUR_GDE100"), ("SPLIT_25_10", "CUR_GDE"),
              ("SPLIT_20_15", "CUR_GDE"), ("CUR_RSSX", "CUR_GDE100"))
GATED = ("RSSX", "GDE", "GDE100", "CUR_RSSX", "CUR_GDE", "SPLIT_20_15", "SPY")

# Published holdings of the real RSSX (SEC filings and the fund's own page): date, source, net assets, BTC futures notional, IBIT, micro gold
# futures notional, S&P 500 ETF, micro E-mini notional, all in US dollars. BTC share of the leg = (BTC futures + IBIT) / (that + gold futures).
EDGAR = "https://www.sec.gov/Archives/edgar/data/1924868/"
HOLDINGS = [
    ("2025-07-31", EDGAR + "000199937125014847/returnstacked-ncsrs_073125.htm", 11_349_991, 1_432_707, 1_425_150, 8_538_930, 7_954_027, 3_410_224),
    ("2025-10-31", EDGAR + "000089418925020422/rssx.htm", 37_323_967, 5_824_896, 4_773_799, 26_616_690, 25_994_200, 11_135_880),
    ("2026-01-31", EDGAR + "000199937126008023/returnstacker-ncsr_013126.htm", 61_644_816, 10_866_366, 8_413_376, 42_658_449, 47_084_807, 20_165_846),
    ("2026-04-30", EDGAR + "000200032426002694/rssx-soi_043026.htm", 68_003_881, 16_499_100, 4_817_140, 43_796_016, 46_910_252, 20_101_406),
    ("2026-07-31", EDGAR + "000199937126022362/return-ncsrs_073126.htm", 60_635_677, 15_782_500, 4_676_894, 39_468_270, 43_879_768, 18_722_933),
    ("2026-11-03", "https://www.returnstackedetfs.com/rssx-return-stacked-us-stocks-gold-bitcoin/ (holdings of 2026-11-04, positions at the close of 2026-11-03)",
     101_251_117, 27_718_400, 7_407_051, 66_119_912, 70_042_892, 31_336_594),
]
LEGACY_SPLIT = {"SPLIT_25_10": (0.217, 0.93, -0.347), "SPLIT_20_15": (0.223, 0.94, -0.352)}      # the legacy study, not in the post (CAGR, Sharpe, max drawdown)


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def prices() -> pd.DataFrame:
    return load_prices(TICKERS)


def share_of_leg(row: tuple) -> dict:
    _, _, nav, btc_f, ibit, gold, spy_etf, emini = row
    btc = btc_f + ibit
    return {"btc_share": btc / (btc + gold), "leg_pct_nav": (btc + gold) / nav, "equity_pct_nav": (spy_etf + emini) / nav, "net_assets": nav}


# ---- the series ------------------------------------------------------------------------------------

def levels(px: pd.DataFrame) -> pd.DataFrame:
    """SPY, GOLD, BTC and CASH levels on the SPYSIM sessions (bitcoin carried from its seven-day price), from bitcoin's first price."""
    spy = px["SPYSIM"].dropna()
    btc = px["BTC-USD"].dropna()
    lv = pd.DataFrame({"SPY": spy, "GOLD": px["GLDSIM"].dropna().reindex(spy.index), "BTC": C.align_btc(btc, spy.index), "CASH": px["CASHX"].dropna().reindex(spy.index)})
    return lv.loc[btc.index[0]:]


def btcn_hold(r: pd.DataFrame, a: str, b: str) -> pd.Series:
    """Bitcoin's returns with its drift cut to gold's over the window (a, b]; the returns before it stay as they were (they only feed the weights)."""
    seg = r.loc[a:b].iloc[1:]
    hold = r["BTC"].copy()
    hold.loc[seg.index] = C.btc_neutral(seg["BTC"], seg["GOLD"])
    return hold


def fund_frame(r: pd.DataFrame, spread: float, window: tuple[str, str] | None = None, rssx_fee: float | None = None) -> pd.DataFrame:
    """The rebuilt funds on the sessions of `r`, each from its first valid day (levels, 1 on that day): GDE, GDE100, the RSSX in its ten
    window and frequency variants (RSSX = 60W), the fixed 80/20 versions and, when a window is given, the BTC-neutral RSSX of that window."""
    f = {"GDE": C.gde(r, spread), "GDE100": C.gde(r, spread, 1.0)}
    for v in ("60W", *C.VARIANTS):
        f[f"RSSX_{v}"] = C.rssx(r, spread, int(v[:-1]), v[-1], rssx_fee)[0]
    f["RSSX"] = f["RSSX_60W"]
    f["RSSX80_COST"] = C.rssx_fixed(r, spread, C.FEES["RSSX"] if rssx_fee is None else rssx_fee)
    f["RSSX80"] = C.rssx_fixed(r, 0.0, 0.0)
    if window:
        f["RSSX_BTCN"] = C.rssx(r, spread, 60, "W", rssx_fee, btc_hold=btcn_hold(r, *window))[0]
    return pd.DataFrame(f)


def cut(df: pd.DataFrame, a: str, b: str, cols=None) -> pd.DataFrame:
    q = df.loc[a:b] if cols is None else df.loc[a:b, list(cols)]
    if q.index[0] != pd.Timestamp(a) or q.iloc[0].isna().any():
        raise ValueError(f"the series do not all start on the window's first session {a}: {q.iloc[0][q.iloc[0].isna()].index.tolist()} {q.index[0].date()}")
    return q / q.iloc[0]


def window_frame(lv: pd.DataFrame, funds: pd.DataFrame, a: str, b: str, cols=None) -> pd.DataFrame:
    """The funds and the raw SPY, GOLD and BTC on one window, rebased to 1 on its first session."""
    raw = lv[["SPY", "GOLD", "BTC"]]
    both = pd.concat([funds, raw.add_prefix("_")], axis=1)
    keep = list(funds.columns if cols is None else cols) + ["_SPY", "_GOLD", "_BTC"]
    return cut(both, a, b, keep).rename(columns={"_SPY": "SPY", "_GOLD": "GOLD", "_BTC": "BTC"})


# ---- statistics ------------------------------------------------------------------------------------

def headline(level: pd.Series, cash: pd.Series) -> dict:
    """CAGR, volatility, maximum drawdown (daily), the Sharpe in excess of CASHX from daily returns and from monthly returns, the Calmar and the
    final value of 10,000."""
    cash = cash.reindex(level.index).ffill()
    h = R5.headline(INITIAL * level, cash)
    pos = E8.month_ends(level.index)
    lm, cm = level.to_numpy()[pos], cash.to_numpy()[pos]
    ex = lm[1:] / lm[:-1] - cm[1:] / cm[:-1]
    h["sharpe_monthly"] = float(ex.mean() / ex.std(ddof=1) * np.sqrt(12))
    h["calmar"] = h["cagr"] / abs(h["max_drawdown"]) if h["max_drawdown"] else None
    h["final_10k"] = float(INITIAL * level.iloc[-1])
    return h


def calendar(level: pd.Series) -> dict:
    """Return of each calendar year of the window (the first and last may be partial)."""
    ye = level.groupby(level.index.year).last()
    prev = pd.Series([level.iloc[0], *ye.iloc[:-1]], ye.index)
    return {str(y): float(ye[y] / prev[y] - 1) for y in ye.index}


def boot(a: pd.Series, b: pd.Series) -> dict:
    return C.cagr_diff_bootstrap(a.pct_change().dropna(), b.pct_change().dropna(), BOOT["block_mean"], BOOT["draws"], SEED)


def stress_returns(eq: pd.Series) -> dict:
    out = {}
    for name, (a, b) in BARS["stress"].items():
        a, b = pd.Timestamp(str(a)), pd.Timestamp(str(b))
        before = eq.loc[:a - pd.Timedelta(days=1) if (a.month, a.day) == (1, 1) else a]
        out[name] = None if before.empty or eq.index[0] > a else float(eq.loc[:b].iloc[-1] / before.iloc[-1] - 1)
    return out


def sub_periods(eq: pd.Series, cash: pd.Series, end: str | None = None) -> dict:
    """CAGR and drawdown of the registered halves; `end` (not registered: a sensitivity) cuts the curve at that date first, the last half then ending there."""
    out = {}
    eq = eq if end is None else eq.loc[:end]
    for name, (a, b) in BARS["sub_periods"].items():
        e = eq.loc[str(a):None if b is None else str(b)]
        h = R5.headline(e, cash.reindex(e.index).ffill())
        out[name] = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"]}
    return out


def funds_block(df: pd.DataFrame, cash: pd.Series, pairs=FUND_PAIRS, full: bool = True) -> dict:
    """Headline of every column of `df`, the bootstrap of the pairs that exist in it and, when `full`, the calendar years and the monthly correlations."""
    out = {"window": [str(df.index[0].date()), str(df.index[-1].date())], "years": round((df.index[-1] - df.index[0]).days / 365.25, 2),
           "headline": {n: headline(df[n], cash) for n in df}}
    out["bootstrap"] = {f"{a}>{b}": boot(df[a], df[b]) for a, b in pairs if a in df and b in df}
    if full:
        out["calendar"] = {n: calendar(df[n]) for n in df}
        out["corr_monthly"] = df.resample("ME").last().pct_change().dropna().corr().round(3).to_dict()
    return out


# ---- the proxy against the real funds --------------------------------------------------------------

def weights_block(r: pd.DataFrame, main_start: str) -> tuple[dict, pd.DataFrame]:
    """The model's bitcoin weight for each volatility window: statistics over the window main, and the volatility ratio of bitcoin over gold."""
    w = pd.DataFrame({n: C.invvol_weight(r["GOLD"], r["BTC"], n) for n in LOOKBACKS})
    s = w[60].loc[main_start:]
    ratio = (r["BTC"].rolling(60).std() / r["GOLD"].rolling(60).std()).dropna()
    out = {"w60_main": {"mean": float(s.mean()), "min": float(s.min()), "max": float(s.max()), "below_5": float((s < 0.05).mean()), "above_25": float((s > 0.25).mean()),
                        "outside_5_25": float(((s < 0.05) | (s > 0.25)).mean()), "latest": float(s.iloc[-1]), "latest_date": str(s.index[-1].date())},
           "vol_ratio": {"median": float(ratio.loc[main_start:].median()), "latest": float(ratio.iloc[-1]), "at_2018": float(ratio.loc["2018-01-01":"2018-12-31"].median()),
                         "peak": float(ratio.loc[main_start:].max()), "peak_date": str(ratio.loc[main_start:].idxmax().date())}}
    return out, w


def holdings_block(w: pd.DataFrame, px: pd.DataFrame, real_a: str) -> dict:
    dates = [h[0] for h in HOLDINGS]
    real = [share_of_leg(h)["btc_share"] for h in HOLDINGS]
    rows = [{"date": d, "real": x, **share_of_leg(h), "source": h[1], **{f"model_{n}": float(w[n].asof(pd.Timestamp(d))) for n in LOOKBACKS}} for d, x, h in zip(dates, real, HOLDINGS)]
    err = {str(n): C.share_error(w[n], dates, real) for n in LOOKBACKS}
    wk = pd.DataFrame({"RSSX": px["RSSX"].dropna(), "SPY": px["SPY"].dropna(), "GLD": px["GLD"].dropna(), "IBIT": px["IBIT"].dropna()}).dropna().loc[real_a:]
    wk = wk.resample("W-FRI").last().pct_change().dropna()
    imp = C.implied_btc_share(wk)
    same = w.loc[wk.index[0] - pd.Timedelta(days=7):wk.index[-1]]
    return {"rows": rows, "mean_abs_error": err, "implied": {**imp, "start": str(wk.index[0].date()), "end": str(wk.index[-1].date())},
            "model_mean_same_period": {str(n): float(same[n].mean()) for n in (60, 504)}}


def real_block(px: pd.DataFrame, a: str, b: str) -> dict:
    """The real common period, described and nothing more: RSSX, GDE, SPY, GLD and IBIT, all real."""
    real = pd.DataFrame({n: px[t].dropna() for n, t in (("RSSX", "RSSX"), ("GDE", "GDE"), ("SPY", "SPY"), ("GLD", "GLD"), ("IBIT", "IBIT"))}).dropna().loc[a:b]
    real = real / real.iloc[0]
    yrs = (real.index[-1] - real.index[0]).days / 365.25
    desc = {n: {"total_return": float(real[n].iloc[-1] - 1), "cagr": float(real[n].iloc[-1] ** (1 / yrs) - 1), "vol": float(real[n].pct_change().std() * np.sqrt(252)),
                "max_drawdown": float((real[n] / real[n].cummax() - 1).min())} for n in real}
    wk = real.resample("W-FRI").last().pct_change().dropna()
    return {"window": [str(real.index[0].date()), str(real.index[-1].date())], "n_sessions": int(len(real)), "years": round(yrs, 2), "describe": desc, "weekly_corr": wk.corr().round(3).to_dict()}


def proxy_block(px: pd.DataFrame, full: pd.DataFrame, a: str, gde_a: str, end: str | None = None) -> dict:
    """The weekly fit of the rebuilt funds against the real ones, to the last common session or, when `end` is given, to that date."""
    out = {}
    for name, col in (("RSSX_60W", "RSSX"), ("RSSX_504W", "RSSX_504W"), ("RSSX80_COST", "RSSX80_COST"), ("RSSX80", "RSSX80")):
        out[name] = C.weekly_fit(full[col].loc[:end], px["RSSX"].dropna().loc[:end], start=a)
    for name in ("GDE", "GDE100"):
        out[name] = C.weekly_fit(full[name].loc[:end], px["GDE"].dropna().loc[:end], start=gde_a)
    return out


def amended(px: pd.DataFrame, full: pd.DataFrame, cash: pd.Series, a: str, b: str) -> dict:
    """The real RSSX (from its launch) and the real GDE (from theirs) spliced on the rebuilt series, over the window main."""
    rs = P3.splice(px["RSSX"].dropna(), full["RSSX"].pct_change())
    gd = P3.splice(px["GDE"].dropna(), full["GDE"].pct_change())
    df = cut(pd.concat({"RSSX": rs, "GDE": gd}, axis=1), a, b)
    return funds_block(df, cash, (("RSSX", "GDE"),), full=False)


# ---- the portfolios --------------------------------------------------------------------------------

def sleeve_funds(px: pd.DataFrame, mom: pd.Series) -> pd.DataFrame:
    """The portfolio's sleeves on the common sessions of study static-leverage/003's funds (from 1999-12-31): SPY, RSST, UPRO, IEF, RSIT (study static-leverage/004's stand-in:
    r(VXUS) + r(RSST) - r(SPY)), the SMA sleeve and TBILL (CASHX). JPFP is modelled as RSST, as in the post."""
    rules = C7.er_rules(px)
    er_pre = {f: x["deducted"] for f, x in rules.items()}
    fit = C7.fit_spmo(px["SPYSIM"].dropna(), px["SPMO"].dropna(), mom, "2015-10-13", "2026-09-30")
    base = C7.build_funds(px, mom, er_pre, fit)
    idx = base.index
    on = lambda s: s.reindex(idx).ffill() / s.reindex(idx).ffill().iloc[0]  # noqa: E731
    f = {n: base[n] for n in ("SPY", "RSST", "GDE", "UPRO", "TBILL")}
    f["VXUS"] = on(P3.splice(px["VXUS"].dropna(), px["VXUSSIM"].dropna().pct_change()))
    f["IEF"] = on(P3.splice(px["IEF"].dropna(), px["IEFSIM"].dropna().pct_change()))
    rsit = E8.rsit_proxy(f["VXUS"].pct_change(), f["RSST"].pct_change(), f["SPY"].pct_change())
    f["RSIT"] = (1 + rsit.fillna(0.0)).cumprod()
    spy_long = px["SPYSIM"].dropna().loc["1997-01-01":]
    upro_r = f["UPRO"].pct_change().reindex(spy_long.index).fillna(0.0)
    ief_r = f["IEF"].pct_change().reindex(spy_long.index).fillna(0.0)
    sr = E8.sleeve_returns(spy_long, upro_r, ief_r, 200, 0.02, COST).reindex(idx)
    f["SLEEVE"] = (1 + sr.fillna(0.0)).cumprod()
    out = pd.DataFrame(f)
    if out.isna().any().any():
        raise ValueError("the portfolio sleeves have gaps")
    return out


def portfolio_frame(sleeves: pd.DataFrame, funds: pd.DataFrame, a: str, b: str) -> pd.DataFrame:
    """The sleeves and the rebuilt funds (GDE, GDE100, RSSX, RSSX_BTCN) on one window, rebased to 1 on its first session."""
    both = pd.concat([sleeves[["SPY", "RSST", "RSIT", "SLEEVE", "TBILL"]], funds[["GDE", "GDE100", "RSSX", "RSSX_BTCN"]]], axis=1)
    return cut(both, a, b)


def port_run(name: str, pf: pd.DataFrame, cost: float, *, d1: bool = True, tax: float = TAX):
    px = pf[list(C.PORTFOLIOS[name])]
    w = pd.DataFrame(C.PORTFOLIOS[name], px.index)
    schedule = P3.period_ends(px.index, "M")
    if d1:
        schedule = P3.next_session(px.index, schedule)
    return sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, tax_rate=tax, initial=INITIAL)


def liq_cagr(res, eq: pd.Series) -> float:
    return float((res.net.liquidation_after_tax / INITIAL) ** (365.25 / (eq.index[-1] - eq.index[0]).days) - 1)


def port_summary(name: str, res, pf: pd.DataFrame) -> dict:
    cash = pf["TBILL"]
    g, n = res.gross.equity, res.net.equity
    return {"weights": C.PORTFOLIOS[name], "before_tax": headline(g / INITIAL, cash), "net_curve": headline(n / INITIAL, cash),
            "cagr_liquidation": liq_cagr(res, n), "cagr_before_tax": R5.headline(g, cash.reindex(g.index).ffill())["cagr"],
            "tax_paid": float(res.net.taxes["tax"][~res.net.taxes["pending"]].sum()), "trade_days": int(res.net.trade_days)}


def portfolio_block(pf: pd.DataFrame, full: bool = True) -> tuple[dict, dict]:
    runs = {n: port_run(n, pf, COST) for n in C.PORTFOLIOS}
    cash = pf["TBILL"]
    out = {"window": [str(pf.index[0].date()), str(pf.index[-1].date())], "strategies": {n: port_summary(n, r, pf) for n, r in runs.items()}}
    spy = pf["SPY"]
    out["strategies"]["SPY"] = {"before_tax": headline(spy / spy.iloc[0], cash), "cagr_before_tax": R5.headline(INITIAL * spy, cash)["cagr"]}
    net = {n: r.net.equity for n, r in runs.items()}
    out["bootstrap"] = {f"{a}>{b}": C.cagr_diff_bootstrap(net[a].pct_change().dropna(), net[b].pct_change().dropna(), BOOT["block_mean"], BOOT["draws"], SEED) for a, b in PORT_PAIRS}
    if full:
        for n, r in runs.items():
            out["strategies"][n]["stress"] = stress_returns(r.net.equity)
            out["strategies"][n]["sub_periods"] = sub_periods(r.net.equity, cash)
            out["strategies"][n]["sub_periods_post_end"] = sub_periods(r.net.equity, cash, WIN["post"][1])
            out["strategies"][n]["calendar"] = calendar(r.net.equity)
        out["telltale"] = {f"{a} vs {b}": {str(h): telltale(windows(net[a], net[b], h, warmup=BARS["warmup"]), h) for h in BARS["rolling_windows_years"]}
                           for a, b in (("CUR_RSSX", "CUR_GDE"), ("CUR_BTCN", "CUR_GDE"), ("CUR_GDE100", "CUR_GDE"))}
    return out, {"runs": runs, "net": net}


def portfolio_robustness(pf: pd.DataFrame, sleeves: pd.DataFrame, r: pd.DataFrame, spread: float, a: str, b: str) -> dict:
    out = {}
    names = tuple(C.PORTFOLIOS)

    def cagrs(frame, **kw):
        cost = kw.pop("cost", COST)
        res = {n: port_run(n, frame, cost, **kw) for n in names}
        return {n: liq_cagr(x, x.net.equity) for n, x in res.items()}, {n: x.gross.equity.pipe(lambda e: float((e.iloc[-1] / e.iloc[0]) ** (365.25 / (e.index[-1] - e.index[0]).days) - 1)) for n, x in res.items()}

    for tag, kw in (("base", {}), ("no_cost", {"cost": 0.0}), ("cost_2x", {"cost": COST * 2}), ("cost_3x", {"cost": COST * 3}), ("d_plus_0", {"d1": False})):
        out[tag] = cagrs(pf, **kw)[0]
    for tag, s in (("spread_minus_0.5", spread - 0.005), ("spread_plus_0.5", spread + 0.005)):
        out[tag] = cagrs(portfolio_frame(sleeves, fund_frame(r, s, (a, b)), a, b))[0]
    out["rssx_fee_2x"] = cagrs(portfolio_frame(sleeves, fund_frame(r, spread, (a, b), 2 * C.FEES["RSSX"]), a, b))[0]
    return out


# ---- gates -----------------------------------------------------------------------------------------

def gates_block(win: pd.DataFrame, portfolio_extra: dict, pf: pd.DataFrame) -> dict:
    """The seven gates on RSSX, GDE, GDE100, three portfolios and SPY (window main). The PBO matrix holds the daily returns of the 21 configurations."""
    runs = portfolio_extra["runs"]
    curves = {n: INITIAL * win[n if n in win else f"RSSX_{n}"] for n in ("GDE", "GDE100", "RSSX", "RSSX80_COST", "RSSX80", "RSSX_BTCN")}
    curves.update({f"{v}": INITIAL * win[f"RSSX_{v}"] for v in C.VARIANTS})
    curves.update({n: runs[n].gross.equity for n in C.PORTFOLIOS})
    curves["SPY"] = INITIAL * win["SPY"]
    mat = np.column_stack([curves[n].pct_change().fillna(0.0).to_numpy() for n in C.CONFIGURATIONS])
    out = {}
    for n in GATED:
        rerun = (lambda m, n=n: port_run(n, pf, COST * m).gross.equity) if n in C.PORTFOLIOS else (lambda m: None)
        g = run_gates(curves[n], config=META["validation"], seed=SEED, rerun=rerun, pbo_returns=mat)
        out[n] = {"passes": g["passes"], "overall_pass": all(g["passes"].get(x, False) for x in REQUIRED), "detail": g["gates"]}
    return out


# ---- parity with the post --------------------------------------------------------------------------

def within(got: float, want: float, tol: float) -> bool:
    return abs(got - want) <= tol + 1e-12


def parity_block(post_blk: dict, port_post: dict, proxy: dict, hold: dict, split: dict) -> dict:
    """The rebuild on the post's window against the numbers the post printed, cell by cell."""
    p, t = META["parity"]["post"], BARS["parity_tolerance"]
    cells = []

    def cell(name, want, got, tol):
        """`tol` None: the cell is shown with no verdict (the study registered no tolerance for it)."""
        cells.append({"cell": name, "post": want, "rebuilt": None if got is None else float(got),
                      "within": None if got is None or tol is None else within(got, want, tol)})

    h = post_blk["headline"]
    for n, (c, v, s, d) in p["funds_alone"].items():
        cell(f"{n} CAGR", c, h[n]["cagr"], t["cagr"])
        cell(f"{n} volatility", v, h[n]["vol"], t["vol"])
        cell(f"{n} Sharpe (monthly)", s, h[n]["sharpe_monthly"], t["sharpe"])
        cell(f"{n} max drawdown", d, h[n]["max_drawdown"], t["max_drawdown"])
    rc = p["real_check"]
    cell("RSSX weekly correlation with the real fund", rc["RSSX_corr"], proxy["RSSX_60W"]["corr"], t["corr"])
    cell("RSSX gap to the real fund (a year)", rc["RSSX_gap"], proxy["RSSX_60W"]["gap"], t["cagr"])
    cell("RSSX80_COST weekly correlation with the real fund", rc["RSSX80_COST_corr"], proxy["RSSX80_COST"]["corr"], t["corr"])
    cell("RSSX80_COST gap to the real fund (a year)", rc["RSSX80_COST_gap"], proxy["RSSX80_COST"]["gap"], t["cagr"])
    cell("GDE rebuilt weekly correlation with the real GDE", rc["GDE_corr"], proxy["GDE"]["corr"], t["corr"])
    cell("GDE rebuilt gap to the real GDE (a year)", rc["GDE_gap"], proxy["GDE"]["gap"], t["cagr"])
    for k, v in p["holdings_mean_error_pp"].items():
        cell(f"holdings mean error, {k}-session window (points)", v, 100 * hold["mean_abs_error"][str(k)], None)
    bs = post_blk["bootstrap"]
    for pair, want in (("RSSX>GDE", 0.95), ("GDE100>GDE", 0.96), ("RSSX_BTCN>GDE100", 0.49)):
        cell(f"P({pair})", want, bs[pair]["p_better"], t["p"])
    st = port_post["strategies"]
    for n, (c, v, s, d) in p["portfolio_after_tax"].items():
        cell(f"{n} CAGR after tax", c, st[n]["net_curve"]["cagr"], t["cagr"])
        cell(f"{n} volatility", v, st[n]["net_curve"]["vol"], t["vol"])
        cell(f"{n} Sharpe (monthly)", s, st[n]["net_curve"]["sharpe_monthly"], t["sharpe"])
        cell(f"{n} max drawdown", d, st[n]["net_curve"]["max_drawdown"], t["max_drawdown"])
    for n, (c, s, d) in LEGACY_SPLIT.items():
        cell(f"{n} CAGR after tax (legacy split)", c, split[n]["net_curve"]["cagr"], t["cagr"])
        cell(f"{n} Sharpe (legacy split, monthly)", s, split[n]["net_curve"]["sharpe_monthly"], t["sharpe"])
        cell(f"{n} max drawdown (legacy split)", d, split[n]["net_curve"]["max_drawdown"], t["max_drawdown"])
    return {"window": post_blk["window"], "cells": cells, "n_within": int(sum(bool(c["within"]) for c in cells)), "n": sum(c["within"] is not None for c in cells), "n_shown": len(cells)}


# ---- trials and verdicts ---------------------------------------------------------------------------

def n_trials() -> dict:
    n = len(C.CONFIGURATIONS)
    return {"total": n, "legacy": 0, "family": n, "configurations": list(C.CONFIGURATIONS)}


def verdicts(s: dict) -> dict:
    """H1 to H8 recomputed from the summary and the bars of meta.yaml."""
    b = BARS
    px, main = s["proxy_check"], s["funds"]["main"]
    h1 = (px["RSSX_60W"]["corr"] >= b["h1"]["corr_weekly_min"] and abs(px["RSSX_60W"]["gap"]) <= b["h1"]["gap_abs_max"] and px["RSSX_60W"]["corr"] > px[b["h1"]["beats"]]["corr"])
    lo, hi = b["h2"]["spread_range"]
    h2 = lo <= s["spread"]["spread"] <= hi and px["GDE"]["corr"] >= b["h2"]["corr_weekly_min"]
    hd = main["headline"]
    h3 = (hd["RSSX"]["cagr"] > hd["GDE"]["cagr"] and hd["RSSX"]["max_drawdown"] < hd["GDE"]["max_drawdown"] and main["bootstrap"]["RSSX>GDE"]["p_better"] >= b["h3"]["p_min"])
    p4 = main["bootstrap"]["RSSX_BTCN>GDE100"]["p_better"]
    h4 = b["h4"]["p_range"][0] <= p4 <= b["h4"]["p_range"][1]
    gap = hd["GDE100"]["cagr"] - hd["GDE"]["cagr"]
    h5 = b["h5"]["gap_range"][0] <= gap <= b["h5"]["gap_range"][1] and main["bootstrap"]["GDE100>GDE"]["p_better"] >= b["h5"]["p_min"]
    cg = [hd["RSSX" if v == "60W" else f"RSSX_{v}"]["cagr"] for v in b["h6"]["variants"]]
    h6 = max(cg) - min(cg) <= b["h6"]["range_max"] and min(cg) > hd[b["h6"]["all_above"]]["cagr"]
    e = s["holdings"]["mean_abs_error"]
    h7 = e[str(b["h7"]["slow"])] < e[str(b["h7"]["fast"])]
    pb = s["portfolio"]["main"]["bootstrap"]
    h8 = pb["CUR_RSSX>CUR_GDE"]["p_better"] >= b["h8"]["p_min"] and pb["CUR_BTCN>CUR_GDE"]["p_better"] < b["h8"]["stress_p_below"]
    return {"H1": bool(h1), "H2": bool(h2), "H3": bool(h3), "H4": bool(h4), "H5": bool(h5), "H6": bool(h6), "H7": bool(h7), "H8": bool(h8)}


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
    if isinstance(o, pd.Timestamp):
        return str(o.date())
    return o


def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = prices()
    mom = store.read("factor", "MOM") / 100
    lv = levels(px)
    r = lv.pct_change(fill_method=None)
    cash_lv = px["CASHX"].dropna()
    post, main, long_, real = WIN["post"], WIN["main"], WIN["long"], WIN["real"]
    gde_real = WIN["gde_real"]
    t = tick("prices", t0)

    # the financing spread, calibrated on the real GDE over the window main
    real_gde = px["GDE"].dropna().loc[gde_real[0]:main[1]]
    cal = C.calibrate_spread(lambda s: C.gde(r, s), real_gde, GRID)
    spread = cal["spread"]
    t = tick(f"spread calibrated: {spread:.4f}", t0)

    full = fund_frame(r, spread, tuple(main))
    wins = {"post": (post, fund_frame(r, spread, tuple(post)), None), "main": (main, full, None), "long": (long_, fund_frame(r, spread, tuple(long_)), LONG_COLUMNS)}
    fw = {k: window_frame(lv, f, a, b, cols) for k, ((a, b), f, cols) in wins.items()}
    funds = {k: funds_block(df, cash_lv, full=True) for k, df in fw.items()}
    t = tick("funds", t0)

    wblock, w = weights_block(r, main[0])
    hold = holdings_block(w, px, real[0])
    prox = proxy_block(px, full, real[0], gde_real[0])
    prox_post = proxy_block(px, full, real[0], gde_real[0], end=post[1])      # not registered: the same fit cut at the end of the post's window
    t = tick("proxy", t0)

    sleeves = sleeve_funds(px, mom)
    pfs = {k: portfolio_frame(sleeves, wins[k][1], *wins[k][0]) for k in ("post", "main")}
    port_post, _ = portfolio_block(pfs["post"], full=False)
    port_main, extra = portfolio_block(pfs["main"])
    split_post = {n: port_post["strategies"][n] for n in LEGACY_SPLIT}
    t = tick("portfolios", t0)

    robust = {"portfolio": portfolio_robustness(pfs["main"], sleeves, r, spread, *main)}
    fr = {}
    for tag, s, fee in (("spread_minus_0.5", spread - 0.005, None), ("spread_plus_0.5", spread + 0.005, None), ("rssx_fee_2x", spread, 2 * C.FEES["RSSX"])):
        d = cut(fund_frame(r, s, rssx_fee=fee), *main, ["GDE", "GDE100", "RSSX"])
        fr[tag] = {"cagr": {n: headline(d[n], cash_lv)["cagr"] for n in d}, "p_rssx_beats_gde": boot(d["RSSX"], d["GDE"])["p_better"]}
    g007 = gde_of_007(px, mom, main)
    d007 = pd.concat([fw["main"][["RSSX", "GDE100"]], g007.rename("GDE_007")], axis=1)
    fr["gde_of_study_007"] = {"cagr": {n: headline(d007[n], cash_lv)["cagr"] for n in d007}, "p_rssx_beats_gde": boot(d007["RSSX"], d007["GDE_007"])["p_better"],
                              "corr_with_rebuilt_gde": float(d007["GDE_007"].pct_change().corr(fw["main"]["GDE"].pct_change()))}
    robust["funds"] = fr
    robust["amended"] = amended(px, full, cash_lv, *main)
    robust["sub_periods"] = {n: sub_periods(INITIAL * fw["main"][n], cash_lv) for n in ("RSSX", "GDE", "GDE100", "SPY")}
    robust["sub_periods_post_end"] = {n: sub_periods(INITIAL * fw["main"][n], cash_lv, post[1]) for n in ("RSSX", "GDE", "GDE100", "SPY")}
    robust["stress"] = {n: stress_returns(INITIAL * fw["main"][n]) for n in ("RSSX", "GDE", "GDE100", "RSSX_BTCN", "SPY")}
    robust["telltale"] = {f"{a} vs {b}": {str(h): telltale(windows(INITIAL * fw["main"][a], INITIAL * fw["main"][b], h, warmup=BARS["warmup"]), h) for h in BARS["rolling_windows_years"]}
                          for a, b in (("RSSX", "GDE"), ("RSSX", "GDE100"), ("RSSX_BTCN", "GDE100"))}
    t = tick("robustness", t0)

    gates = gates_block(fw["main"], extra, pfs["main"])
    t = tick("gates", t0)

    out = {"data": {"first_252_btc_returns": str(META["datasets"]["first_252_btc_returns"]), "btc_first_price": str(lv.index[0].date()), "last_session": str(lv.index[-1].date()),
                    "n_sessions_main": int(len(fw["main"]))},
           "spread": {"spread": spread, "gap": cal["gap"], "grid": cal["grid"], "gap_at_zero": cal["grid"][0]["gap"]},
           "funds": funds, "weights": wblock, "real_period": real_block(px, *real), "proxy_check": prox, "proxy_check_post_end": prox_post, "holdings": hold,
           "lookback": {v: {"main": funds["main"]["headline"]["RSSX" if v == "60W" else f"RSSX_{v}"]["cagr"]} for v in ("60W", *C.VARIANTS)},
           "portfolio": {"post": port_post, "main": port_main}, "robustness": robust, "gates": gates,
           "parity": parity_block(funds["post"], port_post, prox_post, hold, split_post), "n_trials": n_trials(), "n_trials_family": trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]), "seed": SEED}
    out["verdicts"] = verdicts(out)
    return _plain(out), {"fw": fw, "full": full, "w": w, "pf": pfs["main"], "extra": extra, "px": px, "lv": lv, "r": r, "ratio": (r["BTC"].rolling(60).std() / r["GOLD"].rolling(60).std()).dropna()}


def gde_of_007(px: pd.DataFrame, mom: pd.Series, main: list[str]) -> pd.Series:
    """The GDE of study static-leverage/003 (GDESIM spliced on the real GDE with its expense-ratio rule), on the window main, rebased."""
    rules = C7.er_rules(px)
    er_pre = {f: x["deducted"] for f, x in rules.items()}
    fit = C7.fit_spmo(px["SPYSIM"].dropna(), px["SPMO"].dropna(), mom, "2015-10-13", "2026-09-30")
    g = C7.build_funds(px, mom, er_pre, fit)["GDE"].loc[main[0]:main[1]]
    return g / g.iloc[0]


# ---- figures ---------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, x: dict) -> None:
    import plotly.graph_objects as go
    from oq_tools.report import charts
    fw, full, w, pf, extra = x["fw"], x["full"], x["w"], x["pf"], x["extra"]
    main = fw["main"]
    sub = "November 2016 to November 2026, fees and borrowing included, no tax"

    g = main[["RSSX", "GDE100", "GDE", "GOLD", "SPY"]]
    _save(charts.line(g, title="Growth of 1: RSSX, GDE 100/100, GDE, gold and the S&P 500", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date", subtitle=sub), "fig01-growth.png")

    a = s["real_period"]["window"][0]
    px = x["px"]
    real = pd.DataFrame({"RSSX real": px["RSSX"].dropna(), "GDE real": px["GDE"].dropna()}).loc[a:]
    rb = pd.DataFrame({"RSSX 60-day (rebuilt)": full["RSSX"], "RSSX 504-day (rebuilt)": full["RSSX_504W"], "RSSX 80/20 with fees": full["RSSX80_COST"], "GDE (rebuilt)": full["GDE"]}).loc[a:]
    q = pd.concat([real, rb], axis=1).dropna()
    q = q / q.iloc[0]
    _save(charts.line(q, title="The real RSSX and GDE against the rebuilt ones, since the real RSSX launched", dashes=True, y_title="growth of 1", x_title="date",
                      subtitle="About 18 months: the same path with two lines each, the real one and the rebuilt ones"), "fig02-real-period.png")

    m = w.loc[a:, [20, 60, 504]].rename(columns=lambda n: f"model, {n}-session volatility")
    fig = charts.line(m, title="Bitcoin's share of the gold and bitcoin leg: the model against the published holdings", dashes=True, percent=True, y_title="bitcoin share of the leg", x_title="date",
                      subtitle="Diamonds are the six published holdings dates; the prospectus's expected range tops out at 25%")
    rows = s["holdings"]["rows"]
    fig.add_trace(go.Scatter(x=[pd.Timestamp(r_["date"]) for r_ in rows], y=[r_["real"] for r_ in rows], mode="markers+text", name="published holdings",
                             text=[f"{r_['real']:.0%}" for r_ in rows], textposition="top center", marker=dict(symbol="diamond", size=13, color="#191919")))
    fig.add_hline(y=0.25, line_dash="dot", line_color="#666666")
    _save(fig, "fig03-btc-weight.png")

    ratio = x["ratio"].loc["2016-11-04":]
    _save(charts.line(pd.DataFrame({"bitcoin volatility over gold's (60 sessions)": ratio}), title="How much more volatile bitcoin is than gold", y_title="ratio of 60-session volatilities", x_title="date",
                      subtitle="The risk-parity weight of bitcoin is 1 / (1 + ratio): a ratio of 4 is 20%, 1.6 is 38%"), "fig04-vol-ratio.png")

    dd = pd.DataFrame({n: main[n] / main[n].cummax() - 1 for n in ("RSSX", "GDE100", "GDE", "SPY")})
    _save(charts.line(dd, title="Drawdown from the previous peak, daily", percent=True, benchmark="SPY", dashes=True, y_title="drawdown", x_title="date", subtitle=sub), "fig05-drawdowns.png")

    cal = {n: s["funds"]["main"]["calendar"][n] for n in ("RSSX", "GDE", "SPY")}
    years = [y for y in cal["RSSX"] if y not in ("2016",)]
    df = pd.DataFrame({n: [cal[n][y] for y in years] for n in cal}, index=years)
    _save(charts.bar(df, title="Calendar-year returns", value_format="{:+.0%}", y_title="return in the year", subtitle="2026 runs to 2026-11-27; 2016 (two months) is left out"), "fig06-calendar.png")

    bn = main[["RSSX", "RSSX_BTCN", "GDE100", "GDE"]]
    _save(charts.line(bn, title="RSSX with bitcoin's drift cut to gold's", log=True, dashes=True, y_title="growth of 1 (log)", x_title="date",
                      subtitle="Same path and volatility of bitcoin, so the same weights; only the average return changes"), "fig07-btc-neutral.png")

    lb = s["lookback"]
    cols = ["60W", *C.VARIANTS]
    d = pd.DataFrame({"RSSX CAGR": [lb[v]["main"] for v in cols], "GDE CAGR": s["funds"]["main"]["headline"]["GDE"]["cagr"]}, index=[f"{v[:-1]} sessions, {'weekly' if v[-1] == 'W' else 'monthly'}" for v in cols])
    _save(charts.dot(d, title="RSSX CAGR by volatility window and target frequency", x_title="CAGR", subtitle="The circles are the ten RSSX variants; the squares repeat GDE's CAGR on each row"), "fig08-lookback.png")

    net = extra["net"]
    ap = pd.DataFrame({n: net[n] / net[n].iloc[0] for n in ("CUR_GDE", "CUR_GDE100", "CUR_RSSX", "CUR_BTCN", "SPLIT_20_15")})
    ap["SPY"] = pf["SPY"]
    _save(charts.line(ap, title="The 35% slot of the current portfolio, after tax", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date",
                      subtitle="Monthly rebalancing, one session of delay, 5 bps a side, 15% tax; the curve nets the tax already paid"), "fig09-portfolio.png")

    rows = {}
    for tag, blk in (("fund", s["funds"]["main"]["bootstrap"]), ("portfolio", s["portfolio"]["main"]["bootstrap"])):
        for k, v in blk.items():
            if k in ("RSSX>GDE", "GDE100>GDE", "RSSX_BTCN>GDE100") or tag == "portfolio" and k in ("CUR_RSSX>CUR_GDE", "CUR_GDE100>CUR_GDE", "CUR_BTCN>CUR_GDE", "SPLIT_20_15>CUR_GDE"):
                rows[f"{k} ({tag})"] = [100 * v["ci_low"], 100 * v["diff"], 100 * v["ci_high"]]
    bd = pd.DataFrame(rows, index=["5th percentile", "observed", "95th percentile"]).T
    _save(charts.dot(bd, title="Bootstrap of the CAGR difference, points a year", x_title="CAGR of the first minus the second, points a year", subtitle="Stationary bootstrap, mean block 63 sessions, 5,000 draws, 90% interval"), "fig10-bootstrap.png")

    rel = pd.DataFrame({"RSSX over GDE (funds)": relative_equity(main["RSSX"], main["GDE"]),
                        "CUR_RSSX over CUR_GDE (after tax)": relative_equity(net["CUR_RSSX"], net["CUR_GDE"]),
                        "CUR_BTCN over CUR_GDE (after tax)": relative_equity(net["CUR_BTCN"], net["CUR_GDE"])})
    rel["level"] = 1.0
    _save(charts.line(rel, title="RSSX relative to GDE", benchmark="level", dashes=True, y_title="ratio of the curves (1 = level)", x_title="date", subtitle="Above 1, the RSSX version is ahead"), "fig11-relative.png")


# ---- tables ----------------------------------------------------------------------------------------

def _p(x, d=1):
    return "n/a" if x is None else f"{100 * x:.{d}f}%"


def _hrow(n: str, h: dict) -> dict:
    return {"series": n, "CAGR": _p(h["cagr"]), "volatility": _p(h["vol"]), "Sharpe (monthly)": f"{h['sharpe_monthly']:.2f}", "max drawdown": _p(h["max_drawdown"]),
            "Calmar": f"{h['calmar']:.2f}", "$10k ends at": f"{h['final_10k']:,.0f}"}


def funds_table(s: dict, window: str = "main") -> str:
    rows = [_hrow(n, h) for n, h in s["funds"][window]["headline"].items() if not n.startswith("RSSX_") or n == "RSSX_BTCN"]
    return markdown_table(rows, list(rows[0]))


def funds_long_table(s: dict) -> str:
    return funds_table(s, "long")


def funds_post_table(s: dict) -> str:
    return funds_table(s, "post")


def bootstrap_table(s: dict) -> str:
    rows = []
    for w in ("main", "long"):
        for k, v in s["funds"][w]["bootstrap"].items():
            rows.append({"window": w, "pair": k, "P(first above second)": f"{v['p_better']:.2f}", "difference (points a year)": f"{100 * v['diff']:+.1f}",
                         "90% interval": f"{100 * v['ci_low']:+.1f} to {100 * v['ci_high']:+.1f}"})
    return markdown_table(rows, list(rows[0]))


def lookback_table(s: dict) -> str:
    rows = [{"variant": v, "CAGR": _p(x["main"]), "above GDE": "yes" if x["main"] > s["funds"]["main"]["headline"]["GDE"]["cagr"] else "no"} for v, x in s["lookback"].items()]
    return markdown_table(rows, list(rows[0]))


def calendar_table(s: dict) -> str:
    c = s["funds"]["main"]["calendar"]
    names = ("RSSX", "RSSX_BTCN", "GDE100", "GDE", "SPY")
    rows = [{"year": y, **{n: _p(c[n][y], 0) for n in names}} for y in c["RSSX"]]
    return markdown_table(rows, list(rows[0]))


def real_period_table(s: dict) -> str:
    rows = [{"series": n, "total return": _p(d["total_return"]), "CAGR": _p(d["cagr"]), "volatility": _p(d["vol"]), "max drawdown": _p(d["max_drawdown"])} for n, d in s["real_period"]["describe"].items()]
    return markdown_table(rows, list(rows[0]))


def proxy_table(s: dict, key: str = "proxy_check") -> str:
    rows = [{"rebuilt": n, "against": "real GDE" if n.startswith("GDE") else "real RSSX", "from": f["start"], "to": f["end"], "weeks": f["n_weeks"], "weekly correlation": f"{f['corr']:.3f}",
             "tracking error": _p(f["te"]), "CAGR gap (points a year)": f"{100 * f['gap']:+.1f}", "return, rebuilt": _p(f["ret_sim"]), "return, real": _p(f["ret_real"])} for n, f in s[key].items()]
    return markdown_table(rows, list(rows[0]))


def proxy_post_end_table(s: dict) -> str:
    return proxy_table(s, "proxy_check_post_end")


def holdings_table(s: dict) -> str:
    rows = [{"date": r["date"], "real bitcoin share": _p(r["real"]), **{f"{n} sessions": _p(r[f"model_{n}"]) for n in LOOKBACKS}, "leg, % of NAV": _p(r["leg_pct_nav"], 0), "net assets": f"${r['net_assets'] / 1e6:,.0f}M"} for r in s["holdings"]["rows"]]
    rows.append({"date": "mean absolute error", "real bitcoin share": "", **{f"{n} sessions": f"{100 * s['holdings']['mean_abs_error'][str(n)]:.1f} points" for n in LOOKBACKS}, "leg, % of NAV": "", "net assets": ""})
    return markdown_table(rows, list(rows[0]))


def implied_table(s: dict) -> str:
    i, m = s["holdings"]["implied"], s["holdings"]["model_mean_same_period"]
    rows = [{"weeks": i["n_weeks"], "from": i["start"], "to": i["end"], "beta SPY": f"{i['b_spy']:.2f}", "beta GLD": f"{i['b_gold']:.2f}", "beta IBIT": f"{i['b_btc']:.2f}", "R2": f"{i['r2']:.3f}",
             "implied bitcoin share": _p(i["btc_share"]), "model, 60 sessions (mean)": _p(m["60"]), "model, 504 sessions (mean)": _p(m["504"])}]
    return markdown_table(rows, list(rows[0]))


def weights_table(s: dict) -> str:
    w, v = s["weights"]["w60_main"], s["weights"]["vol_ratio"]
    rows = [{"mean": _p(w["mean"]), "lowest": _p(w["min"]), "highest": _p(w["max"]), "below 5%": _p(w["below_5"], 0), "above 25%": _p(w["above_25"], 0), f"latest ({w['latest_date']})": _p(w["latest"]),
             "volatility ratio, median": f"{v['median']:.1f}", "volatility ratio, 2018": f"{v['at_2018']:.1f}", "volatility ratio, latest": f"{v['latest']:.1f}"}]
    return markdown_table(rows, list(rows[0]))


def portfolio_table(s: dict) -> str:
    st = s["portfolio"]["main"]["strategies"]
    bs = s["portfolio"]["main"]["bootstrap"]
    rows = []
    for n in ("CUR_GDE", "CUR_GDE100", "CUR_RSSX", "CUR_BTCN", "SPLIT_25_10", "SPLIT_20_15"):
        h = st[n]
        b = bs.get(f"{n}>CUR_GDE")
        rows.append({"portfolio": n, "CAGR before tax": _p(h["cagr_before_tax"]), "CAGR after tax (liquidation)": _p(h["cagr_liquidation"]), "CAGR of the net curve": _p(h["net_curve"]["cagr"]),
                     "volatility": _p(h["net_curve"]["vol"]), "Sharpe (monthly)": f"{h['net_curve']['sharpe_monthly']:.2f}", "max drawdown": _p(h["net_curve"]["max_drawdown"]),
                     "P(beats CUR_GDE)": "n/a" if b is None else f"{b['p_better']:.2f}", "interval (points a year)": "n/a" if b is None else f"{100 * b['ci_low']:+.1f} to {100 * b['ci_high']:+.1f}"})
    spy = st["SPY"]["before_tax"]
    rows.append({"portfolio": "SPY", "CAGR before tax": _p(spy["cagr"]), "CAGR after tax (liquidation)": "n/a", "CAGR of the net curve": "n/a", "volatility": _p(spy["vol"]), "Sharpe (monthly)": f"{spy['sharpe_monthly']:.2f}",
                 "max drawdown": _p(spy["max_drawdown"]), "P(beats CUR_GDE)": "n/a", "interval (points a year)": "n/a"})
    return markdown_table(rows, list(rows[0]))


def robustness_table(s: dict) -> str:
    pr = s["robustness"]["portfolio"]
    rows = [{"variant": k, **{n: _p(v[n]) for n in ("CUR_GDE", "CUR_GDE100", "CUR_RSSX", "CUR_BTCN", "SPLIT_20_15")}, "CUR_RSSX minus CUR_GDE (points)": f"{100 * (v['CUR_RSSX'] - v['CUR_GDE']):+.1f}"} for k, v in pr.items()]
    return markdown_table(rows, list(rows[0]))


def funds_robustness_table(s: dict) -> str:
    rows = []
    for k, v in s["robustness"]["funds"].items():
        rows.append({"variant": k, **{n: _p(c) for n, c in v["cagr"].items()}, "P(RSSX beats GDE)": f"{v['p_rssx_beats_gde']:.2f}"})
    a = s["robustness"]["amended"]
    rows.append({"variant": "real funds spliced onto the rebuilt ones", "RSSX": _p(a["headline"]["RSSX"]["cagr"]), "GDE": _p(a["headline"]["GDE"]["cagr"]), "P(RSSX beats GDE)": f"{a['bootstrap']['RSSX>GDE']['p_better']:.2f}"})
    cols = list(dict.fromkeys(k for r in rows for k in r))
    return markdown_table([{c: r.get(c, "") for c in cols} for r in rows], cols)


def periods_table(s: dict) -> str:
    rows = []
    for n, p in s["robustness"]["sub_periods"].items():
        rows.append({"series": n, **{f"{k} CAGR": _p(v["cagr"]) for k, v in p.items()}, **{f"{k} max drawdown": _p(v["max_drawdown"]) for k, v in p.items()}, **{k: _p(x) for k, x in s["robustness"]["stress"][n].items()}})
    return markdown_table(rows, list(rows[0]))


def portfolio_periods_table(s: dict) -> str:
    """The two halves of the window main for the portfolios, on the net curve (the tax already paid, no liquidation)."""
    rows = []
    for n, h in s["portfolio"]["main"]["strategies"].items():
        if "sub_periods" in h:
            p = h["sub_periods"]
            rows.append({"portfolio": n, **{f"{k} CAGR": _p(v["cagr"]) for k, v in p.items()}, **{f"{k} max drawdown": _p(v["max_drawdown"]) for k, v in p.items()}})
    return markdown_table(rows, list(rows[0]))


def periods_post_end_table(s: dict) -> str:
    """The same halves with the last one cut at the end of the post's window: funds on the daily curve, portfolios on the net curve."""
    rows = []
    items = list(s["robustness"]["sub_periods_post_end"].items()) + [(n, h["sub_periods_post_end"]) for n, h in s["portfolio"]["main"]["strategies"].items() if "sub_periods_post_end" in h]
    for n, p in items:
        rows.append({"series": n, **{f"{k} CAGR": _p(v["cagr"]) for k, v in p.items()}})
    return markdown_table(rows, list(rows[0]))


def gates_table(s: dict) -> str:
    rows = []
    for n, d in s["gates"].items():
        g = d["detail"]
        rows.append({"series": n, "PBO": f"{g['pbo']['pbo']:.3f}", "DSR p (family n)": f"{g['dsr']['p_value_family']:.3f}", "walk-forward": f"{g['walk_forward']['positive_windows']}/{g['walk_forward']['n_windows']}",
                     "bootstrap low": f"{g['bootstrap']['ci_low']:.2f}", "cost stress": "pass" if d["passes"]["cost_stress"] else "fail", "all five": "pass" if d["overall_pass"] else "fail"})
    return markdown_table(rows, list(rows[0]))


def parity_table(s: dict) -> str:
    rows = [{"cell": c["cell"], "post": f"{c['post']:.3g}", "rebuilt": "n/a" if c["rebuilt"] is None else f"{c['rebuilt']:.3g}", "within tolerance": "no tolerance registered" if c["within"] is None else "yes" if c["within"] else "no"} for c in s["parity"]["cells"]]
    return markdown_table(rows, list(rows[0]))


def telltale_table(s: dict) -> str:
    rows = []
    for k, v in {**s["robustness"]["telltale"], **s["portfolio"]["main"]["telltale"]}.items():
        t3 = v["3"]
        rows.append({"pair (3-year windows)": k, **{c: (f"{x:.2f}" if isinstance(x, float) else x) for c, x in t3.items() if not isinstance(x, (dict, list))}})
    return markdown_table(rows, list(rows[0]))


TABLES = (funds_table, funds_post_table, funds_long_table, bootstrap_table, lookback_table, calendar_table, real_period_table, proxy_table, proxy_post_end_table, holdings_table, implied_table, weights_table,
          portfolio_table, robustness_table, funds_robustness_table, periods_table, portfolio_periods_table, periods_post_end_table, gates_table, parity_table, telltale_table)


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
