"""Study static-leverage/000: the five portfolios of the original post (SPY, NTSX, NTSX+GDE, GDE, SSO/ZROZ/GLD) and the KMLM edit.

`uv run python studies/static-leverage/000-ntsx-gde-shootout/src/run.py` writes results/ and assets/ and prints the REPORT tables.
Bars, gates, dates and the family come from meta.yaml, written before the first run. Two versions of every portfolio:
*parity* (the post's allocation by component through `oq_tools.core.backtest.run`, no cost) and *rebuilt* (fund series
spliced onto their simulations, `oq_tools.core.sim.simulate`, 5 bps a side), which is the base of the study.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portfolios as P  # noqa: E402

from oq_tools.core import backtest, sim
from oq_tools.core.backtest import load_prices, stats
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation.bootstrap import sharpe_diff
from oq_tools.validation.gates import run_gates
from oq_tools.validation.sharpe import dsr

STUDY = Path(__file__).resolve().parents[1]
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
NAMES = tuple(P.WEIGHTS)
FIVE, EDIT = NAMES[:5], NAMES[5]
BLEND, BENCH_NAME = NAMES[2], NAMES[0]
START = "1986-01-02"                                   # the post's window starts here (meta.yaml datasets.start)
POST_END = "2026-04-24"                                # the last session before the post
EDIT_START = str(META["bars"]["h3"]["from"])           # KMLMSIM starts on this day
PEAK = str(META["bars"]["peak_entry"])
COMMENT_WINDOW = [str(d) for d in META["parity"]["comment_window"]]
HORIZONS = (1, 3, 5, 10, 15, 20, 30)
VARIANTS = ("base", "no_cost", "cost_2x", "cost_3x", "d_plus_1", "daily_rebalance")
INITIAL = 10_000.0
TICKERS = ["SPYSIM", "IEFSIM", "GLDSIM", "GDESIM", "ZROZSIM", "SSOSIM", "KMLMSIM", "CASHX",
           "NTSX", "GDE", "KMLM", "SSO", "ZROZ", "GLD", "SPY"]

# What the post printed (its tables and the image of the edit), the numbers the parity version is read against.
# name -> (Sharpe with a zero risk-free rate, CAGR, volatility, max drawdown)
POST_HEADLINE = {"SPY": (0.68, 0.115, 0.185, -0.55), "NTSX": (0.80, 0.126, 0.166, -0.45),
                 "NTSX+GDE": (0.82, 0.134, 0.173, -0.44), "GDE": (0.71, 0.142, 0.222, -0.53),
                 "SSO/ZROZ/GLD": (0.72, 0.130, 0.195, -0.48)}
POST_ROLL_10 = {"SPY": (0.104, -0.041, -0.005, 0.145), "NTSX": (0.119, -0.009, 0.029, 0.083),
                "NTSX+GDE": (0.122, 0.012, 0.057, 0.029), "GDE": (0.120, 0.032, 0.053, 0.032),
                "SSO/ZROZ/GLD": (0.121, -0.009, 0.037, 0.068)}              # mean, min, 5th pct, P(< 5%)
POST_ROLL_20 = {"SPY": (0.088, 0.044, 0.061), "NTSX": (0.107, 0.073, 0.085), "NTSX+GDE": (0.116, 0.085, 0.095),
                "GDE": (0.124, 0.060, 0.079), "SSO/ZROZ/GLD": (0.112, 0.081, 0.090)}   # mean, min, 5th pct
POST_STRESS = {"dot-com": (-0.47, -0.34, -0.36, -0.41, -0.43), "GFC": (-0.55, -0.45, -0.42, -0.40, -0.46),
               "COVID": (-0.33, -0.28, -0.29, -0.32, -0.30), "calendar 2022": (-0.18, -0.25, -0.23, -0.20, -0.30),
               "calendar 2008": (-0.37, -0.26, -0.27, -0.31, -0.26), "1987 crash": (-0.32, -0.29, -0.28, -0.25, -0.32)}
POST_EDIT = {"SPY": (0.69, 0.115, -0.55), "NTSX": (0.82, 0.126, -0.45), "NTSX+GDE": (0.81, 0.132, -0.44),
             "GDE": (0.69, 0.136, -0.53), "SSO/ZROZ/GLD": (0.73, 0.128, -0.48),
             "NTSX+GDE+KMLM": (0.96, 0.125, -0.32)}                          # image of the edit, 1988-2026
# the OP's reply to "what if you stop at the end of 2024": Sharpe over T-bills, CAGR, volatility, max drawdown
POST_COMMENT = {"SPY": (0.42, 0.1064, 0.1706, -0.5514), "NTSX": (0.47, 0.1127, 0.1562, -0.4559),
                "NTSX+GDE": (0.51, 0.1237, 0.1664, -0.4347), "GDE": (0.45, 0.1303, 0.2319, -0.6789),
                "SSO/ZROZ/GLD": (0.40, 0.1073, 0.1882, -0.5093)}
# the reference site's own output in the OP's reply (1986-01-02 to 2026-04-24, yearly rebalance): CAGR, volatility,
# max drawdown, Sharpe over T-bills
POST_SITE = {"NTSX+GDE": (0.1331, 0.1714, -0.4347, 0.63), "SPY": (0.1149, 0.1846, -0.5514, 0.51)}
POST_P5 = (0.130, -0.48)                               # CAGR and max drawdown of the SSO/ZROZ/GLD row


def prices() -> pd.DataFrame:
    return load_prices(TICKERS)


# ---- simulation ------------------------------------------------------------------------------------

def simulate(name: str, funds: pd.DataFrame, cost: float, *, freq: str | None = None, d1: bool = False,
             start: str | None = None) -> pd.Series:
    """Equity of one portfolio of the rebuilt version: orders fill at the close of the rebalance day (the reference
    site's convention); `freq` "D" rebalances every session, `d1` moves each rebalance one session later."""
    w = P.target_weights(name, funds.index)
    px = funds[list(w.columns)].dropna().loc[start or (EDIT_START if name == EDIT else START):]
    schedule = P.period_ends(px.index, freq or P.SCHEDULE_FREQ[name])
    if d1:
        schedule = P.next_session(px.index, schedule)
    return sim.simulate(w.loc[px.index], px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule,
                        initial=INITIAL).gross.equity


def variants(name: str, funds: pd.DataFrame, base_cost: float, start: str | None = None) -> dict[str, pd.Series]:
    return {"base": simulate(name, funds, base_cost, start=start),
            "no_cost": simulate(name, funds, 0.0, start=start),
            **{f"cost_{m}x": simulate(name, funds, base_cost * m, start=start) for m in META["costs"]["stress"]},
            "d_plus_1": simulate(name, funds, base_cost, d1=True, start=start),
            "daily_rebalance": simulate(name, funds, base_cost, freq="D", start=start)}


# ---- statistics ------------------------------------------------------------------------------------

def headline(eq: pd.Series, cash: pd.Series) -> dict:
    """Both Sharpe ratios: in excess of CASHX (the program's convention) and with a zero risk-free rate (the post's)."""
    rf = cash.reindex(eq.index).ffill().pct_change().to_numpy()[1:]
    st = stats(eq, float(eq.iloc[-1]), rf, float(eq.iloc[0]))
    return {"cagr": st["cagr"] / 100, "vol": st["std"] / 100, "max_drawdown": st["max_drawdown"] / 100,
            "sharpe": float(st["sharpe"]), "sharpe_rf0": P.sharpe_rf0(eq),
            "end_multiple": float(eq.iloc[-1] / eq.iloc[0])}


def stress_returns(eq: pd.Series) -> dict:
    """Total return of each registered stress period; one that starts on January 1 is measured from the previous
    close, the others from the close of their first day. None when the curve starts later."""
    out = {}
    for name, (a, b) in META["bars"]["stress"].items():
        a, b = pd.Timestamp(str(a)), pd.Timestamp(str(b))
        before = eq.loc[:a - pd.Timedelta(days=1) if (a.month, a.day) == (1, 1) else a]
        out[name] = None if before.empty or eq.index[0] > a else float(eq.loc[:b].iloc[-1] / before.iloc[-1] - 1)
    return out


def lens(eq: pd.Series, bench: pd.Series, horizons=HORIZONS) -> dict:
    """The relative view against SPY: share of days above it from the start, and the telltale by horizon."""
    warm = META["bars"]["warmup"]
    return {"relative": relative_summary(relative_equity(eq, bench), warmup=warm),
            "telltale": {h: telltale(windows(eq, bench, h, warmup=warm), h) for h in horizons}}


def lite(eq: pd.Series, bench: pd.Series, cash: pd.Series, name: str) -> dict:
    """A robustness variant: the headline, the 10-year floor and, but for SPY itself, the telltale at 10 and 20 years."""
    out = {**headline(eq, cash), "rolling_10y_p5": P.rolling_summary(P.rolling_cagr(eq, 10))["p5"]}
    if name != BENCH_NAME:
        t = lens(eq, bench, META["bars"]["h4"]["horizons"])
        out["pct_above"] = t["relative"]["pct_above"]
        out.update({f"p_gt1_{h}y": t["telltale"][h]["p_gt1"] for h in t["telltale"]})
        out.update({f"excess_{h}y": t["telltale"][h]["excess_ann_p50"] for h in t["telltale"]})
    return out


def overlap(real: pd.Series, simulated: pd.Series) -> dict:
    """Daily returns of a fund and of the series that stands for it, on the days both exist."""
    a = pd.concat([real.pct_change(), simulated.pct_change()], axis=1, keys=["real", "sim"], sort=False).dropna()
    days = (a.index[-1] - a.index[0]).days
    cagr = lambda x: float((1 + x).prod() ** (365.25 / days) - 1)  # noqa: E731
    return {"from": a.index[0].strftime("%Y-%m-%d"), "n": int(len(a)), "corr": float(a["real"].corr(a["sim"])),
            "cagr_real": cagr(a["real"]), "cagr_sim": cagr(a["sim"]),
            "tracking_error": float((a["real"] - a["sim"]).std() * np.sqrt(P.TRADING_DAYS))}


def proxy_check(px: pd.DataFrame) -> dict:
    r = px[["SPYSIM", "IEFSIM", "CASHX"]].pct_change()
    proxy = (1 + P.ntsx_proxy(r["SPYSIM"], r["IEFSIM"], r["CASHX"]).fillna(0)).cumprod()
    gld = (1 + P.less_er(px["GLDSIM"].pct_change(), P.GLD_ER).fillna(0)).cumprod()
    return {"NTSX vs its proxy": overlap(px["NTSX"].dropna(), proxy), "GDE vs GDESIM": overlap(px["GDE"].dropna(), px["GDESIM"]),
            "KMLM vs KMLMSIM": overlap(px["KMLM"].dropna(), px["KMLMSIM"]),
            "SSO vs SSOSIM": overlap(px["SSO"].dropna(), px["SSOSIM"]),
            "ZROZ vs ZROZSIM": overlap(px["ZROZ"].dropna(), px["ZROZSIM"]),
            "GLD vs GLDSIM": overlap(px["GLD"].dropna(), px["GLDSIM"]),
            "GLD vs GLDSIM less 0.40%": overlap(px["GLD"].dropna(), gld),
            "SPY vs SPYSIM": overlap(px["SPY"].dropna(), px["SPYSIM"])}


# ---- parity ----------------------------------------------------------------------------------------

def parity_run(name: str, start: str, end: str, request: dict | None = None) -> tuple[dict, pd.Series]:
    """The post's allocation through the parity engine: (headline, equity). `request` replaces the default one.
    The engine's own Sharpe is in excess of CASHX; the zero risk-free Sharpe is computed on its curve."""
    res = backtest.run(request or P.parity_request(name, start, end))
    h = res["charts"]["history"]
    eq = pd.Series(h[1], pd.to_datetime(h[0], unit="s"))
    st = res["stats"][0]
    return {"cagr": st["cagr"] / 100, "vol": st["std"] / 100, "max_drawdown": st["max_drawdown"] / 100,
            "sharpe": float(st["sharpe"]), "sharpe_rf0": P.sharpe_rf0(eq),
            "end_multiple": float(eq.iloc[-1] / eq.iloc[0]), "window": [res["start_date"], res["end_date"]]}, eq


def within(got: dict, post: dict) -> dict:
    """Cell by cell: is the parity number within the registered tolerance of the post's? `post` maps metric → value."""
    tol = META["bars"]["parity_tolerance"]
    return {k: bool(abs(got[k] - v) <= tol[TOL_KEY[k]] + 1e-9) for k, v in post.items()}


TOL_KEY = {"sharpe_rf0": "sharpe", "sharpe": "sharpe", "cagr": "cagr", "vol": "vol", "max_drawdown": "max_drawdown"}


def parity_block(name: str, eq: pd.Series, head: dict) -> dict:
    return {"headline": head, "rolling_10y": P.rolling_summary(P.rolling_cagr(eq, 10)),
            "rolling_20y": P.rolling_summary(P.rolling_cagr(eq, 20)), "stress": stress_returns(eq)}


def parity(end: str = POST_END, freq: str | None = None) -> tuple[dict, dict]:
    """The registered parity version (`freq` None: yearly, SSO/ZROZ/GLD monthly) or, with freq "Daily", the post's own
    caveat ("daily reweighting"), which the study added after its first validation."""
    main, edit, comment, curves = {}, {}, {}, {}
    for name in FIVE:
        head, eq = parity_run(name, START, end, P.parity_request(name, START, end, freq))
        post = dict(zip(("sharpe_rf0", "cagr", "vol", "max_drawdown"), POST_HEADLINE[name]))
        main[name] = {**parity_block(name, eq, head), "within_tolerance": within(head, post)}
        curves[name] = eq
    for name in NAMES:
        head, eq = parity_run(name, EDIT_START, end, P.parity_request(name, EDIT_START, end, freq))
        post = dict(zip(("sharpe_rf0", "cagr", "max_drawdown"), POST_EDIT[name]))
        edit[name] = {"headline": head, "within_tolerance": within(head, post)}
    out = {"main": main, "edit_window": edit}
    if freq is None:
        for name in FIVE:
            head, _ = parity_run(name, *COMMENT_WINDOW)
            post = dict(zip(("sharpe", "cagr", "vol", "max_drawdown"), POST_COMMENT[name]))
            comment[name] = {"headline": head, "within_tolerance": within(head, post)}
        site = {}
        for name, post in POST_SITE.items():
            head = main[name]["headline"]
            site[name] = {"headline": head, "within_tolerance": within(head, dict(zip(("cagr", "vol", "max_drawdown", "sharpe"), post)))}
        # Where the SSO/ZROZ/GLD mix leaves the post: its rebalancing frequency and its 0.89% drag.
        diag = {}
        for label, rebal, drag in (("monthly, drag 0.89 (registered)", "Monthly", P.POST_DRAG),
                                   ("monthly, no drag", "Monthly", 0), ("yearly, drag 0.89", "Yearly", P.POST_DRAG),
                                   ("yearly, no drag", "Yearly", 0), ("daily, drag 0.89", "Daily", P.POST_DRAG),
                                   ("daily, no drag", "Daily", 0)):
            body = P.parity_request("SSO/ZROZ/GLD", START, end)
            body["backtests"][0].update(rebalance_freq=rebal, drag=drag)
            head, _ = parity_run("SSO/ZROZ/GLD", START, end, body)
            diag[label] = {k: head[k] for k in ("cagr", "vol", "max_drawdown", "sharpe_rf0")}
        out.update(comment_window=comment, site_reply=site, p5_diagnostic=diag)
    return out, curves


# ---- the study -------------------------------------------------------------------------------------

def periods(eq: pd.Series, bench: pd.Series, cash: pd.Series, name: str) -> dict:
    out = {}
    for key, (a, b) in META["bars"]["sub_periods"].items():
        first = eq.loc[:str(a)].index[-1:] if eq.index[0] < pd.Timestamp(str(a)) else eq.index[:1]   # base: the close before
        out[key] = headline(eq.loc[first[0]:None if b is None else str(b)], cash)
    out["from_2000_peak"] = headline(eq.loc[PEAK:], cash)
    out["to_post_date"] = headline(eq.loc[:POST_END], cash)   # the rebuilt version over the post's own window
    if name != BENCH_NAME:
        out["from_2000_peak"]["relative"] = relative_summary(relative_equity(eq.loc[PEAK:], bench.loc[PEAK:]), warmup=0)
    return out


def verdicts(s: dict) -> dict:
    """The four registered bars, read from a summary (so the tests can recompute them from the committed JSON).
    H1 reads the one-sided Jobson-Korkie-Memmel p of the paired Sharpe difference (`p_jkm`); the bootstrap share is reported beside it."""
    b = META["bars"]
    strat = s["strategies"]
    sharpe = {n: strat[n]["headline"]["sharpe"] for n in FIVE}
    p5 = {n: strat[n]["rolling_10y"]["p5"] for n in FIVE}
    h1, h2 = s["h1_test"], strat[BLEND]
    t = strat[BLEND]["telltale"]
    return {"H1": bool(sharpe[BLEND] == max(sharpe.values()) and h1["diff"] > 0 and h1["p_jkm"] < b["h1"]["bootstrap_p_max"]),
            "H2": bool(p5[BLEND] == max(p5.values()) and h2["rolling_10y"]["p5"] >= b["h2"]["rolling_10y_p5_min"]),
            "H3": bool(s["edit"]["sharpe_gain"] >= b["h3"]["min_sharpe_gain"]
                       and s["edit"]["drawdown_gain"] >= b["h3"]["min_drawdown_gain"]),
            "H4": bool(all(t[str(h)]["p_gt1"] >= b["h4"]["min_p"] and t[str(h)]["excess_ann_p50"] >= b["h4"]["min_excess"]
                           for h in b["h4"]["horizons"]))}


def run() -> tuple[dict, dict]:
    px = prices()
    funds = P.build_funds(px)
    cash = px["CASHX"].dropna()
    bench = funds["SPY"]
    base_cost = META["costs"]["base_bps"] / 10_000
    curves = {n: variants(n, funds, base_cost) for n in NAMES}
    edit_curves = {n: variants(n, funds, base_cost, start=EDIT_START) for n in NAMES}
    last = curves[BENCH_NAME]["base"].index[-1].strftime("%Y-%m-%d")
    out = {"window": [START, last], "edit_window": [EDIT_START, last], "strategies": {}}
    matrix = np.column_stack([edit_curves[n]["base"].pct_change().dropna().to_numpy() for n in NAMES])
    for name in NAMES:
        eq = curves[name]["base"]
        item = {"headline": headline(eq, cash), "rolling_10y": P.rolling_summary(P.rolling_cagr(eq, 10)),
                "rolling_20y": P.rolling_summary(P.rolling_cagr(eq, 20)), "stress": stress_returns(eq),
                "periods": periods(eq, bench, cash, name),
                "robustness": {v: lite(curves[name][v], bench, cash, name) for v in VARIANTS}}
        if name != BENCH_NAME:
            item.update(lens(eq, bench))
        g = run_gates(eq, config=META["validation"], pbo_returns=matrix, seed=META["seed"],
                      rerun=lambda m, name=name: simulate(name, funds, base_cost * m))
        item["gates"] = {"passes": g["passes"], "overall_pass": g["overall_pass"], "detail": g["gates"]}
        out["strategies"][name] = item
    out["edit"] = {"portfolios": {n: headline(edit_curves[n]["base"], cash) for n in NAMES}}
    out["edit"]["to_post_date"] = {n: headline(edit_curves[n]["base"].loc[:POST_END], cash) for n in NAMES}
    out["edit"]["sharpe_gain"] = out["edit"]["portfolios"][EDIT]["sharpe"] - out["edit"]["portfolios"][BLEND]["sharpe"]
    out["edit"]["drawdown_gain"] = out["edit"]["portfolios"][EDIT]["max_drawdown"] - out["edit"]["portfolios"][BLEND]["max_drawdown"]
    out["edit"]["robustness"] = {v: {"blend": headline(edit_curves[BLEND][v], cash), "edit": headline(edit_curves[EDIT][v], cash)}
                                 for v in VARIANTS}
    eq = curves[BLEND]["base"]
    out["h1_test"] = sharpe_diff(P.excess_returns(eq, cash), P.excess_returns(bench.loc[eq.index], cash),
                                 seed=META["seed"])
    out["proxy_check"] = proxy_check(px)
    out["parity"], parity_curves = parity()
    out["parity_daily"], _ = parity(freq="Daily")
    edit_rets = edit_curves[EDIT]["base"].pct_change().dropna()
    out["edit"]["dsr_p_n11"] = dsr(edit_rets, 11)["p_value"]   # the post charts six sleeve candidates beside its five portfolios
    out = _plain(out)
    out["verdicts"] = verdicts(out)
    return out, {"curves": curves, "edit_curves": edit_curves, "bench": bench, "parity_curves": parity_curves}


# ---- REPORT tables ---------------------------------------------------------------------------------

PCT, PCT2, SH = "{:.1%}", "{:.2%}", "{:.2f}"


def _pct(v, fmt=PCT):
    return "—" if v is None else fmt.format(v)


def headline_table(s: dict) -> str:
    rows = [{"Portfolio": n, "CAGR": v["headline"]["cagr"], "Vol": v["headline"]["vol"],
             "Sharpe (excess of CASHX)": v["headline"]["sharpe"], "Sharpe (rf 0)": v["headline"]["sharpe_rf0"],
             "Max DD": v["headline"]["max_drawdown"], "End × start": v["headline"]["end_multiple"]}
            for n, v in s["strategies"].items() if n in FIVE]
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Vol": PCT, "Sharpe (excess of CASHX)": SH,
                                                "Sharpe (rf 0)": SH, "Max DD": PCT, "End × start": "{:.0f}"})


def rolling_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Window (y)": y, "Mean": v[f"rolling_{y}y"]["mean"], "Min": v[f"rolling_{y}y"]["min"],
             "5th pct": v[f"rolling_{y}y"]["p5"], "P(< 5%)": v[f"rolling_{y}y"]["p_below_5"],
             "Windows": v[f"rolling_{y}y"]["n"]}
            for n, v in s["strategies"].items() if n in FIVE for y in (10, 20)]
    return markdown_table(rows, list(rows[0]), {c: PCT for c in ("Mean", "Min", "5th pct", "P(< 5%)")})


def stress_table(s: dict) -> str:
    rows = [{"Period": p, **{n: s["strategies"][n]["stress"][p] for n in NAMES}} for p in META["bars"]["stress"]]
    return markdown_table(rows, list(rows[0]), {n: "{:.0%}" for n in NAMES})


def periods_table(s: dict) -> str:
    labels = {"full": "Full window", "to_2024": "To 2024-12-31", "since_2010": "Since 2010-01-01",
              "from_2000_peak": "From the 2000-03-24 peak"}
    rows = []
    for n, v in s["strategies"].items():
        for key, label in labels.items():
            h = v["headline"] if key == "full" else v["periods"][key]
            rows.append({"Portfolio": n, "Window": label, "CAGR": h["cagr"], "Sharpe (excess)": h["sharpe"],
                         "Max DD": h["max_drawdown"]})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe (excess)": SH, "Max DD": PCT})


def edit_table(s: dict) -> str:
    rows = [{"Portfolio": n, "CAGR": h["cagr"], "Vol": h["vol"], "Sharpe (excess)": h["sharpe"],
             "Sharpe (rf 0)": h["sharpe_rf0"], "Max DD": h["max_drawdown"]} for n, h in s["edit"]["portfolios"].items()]
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Vol": PCT, "Sharpe (excess)": SH, "Sharpe (rf 0)": SH,
                                                "Max DD": PCT})


def edit_robustness_table(s: dict) -> str:
    rows = [{"Variant": v, "Blend Sharpe": r["blend"]["sharpe"], "Edit Sharpe": r["edit"]["sharpe"],
             "Sharpe gain": r["edit"]["sharpe"] - r["blend"]["sharpe"], "Blend Max DD": r["blend"]["max_drawdown"],
             "Edit Max DD": r["edit"]["max_drawdown"],
             "Drawdown gain": r["edit"]["max_drawdown"] - r["blend"]["max_drawdown"]}
            for v, r in s["edit"]["robustness"].items()]
    return markdown_table(rows, list(rows[0]), {"Blend Sharpe": SH, "Edit Sharpe": SH, "Sharpe gain": "{:+.2f}",
                                                "Blend Max DD": PCT, "Edit Max DD": PCT, "Drawdown gain": "{:+.1%}"})


def telltale_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Horizon (y)": int(h), "Windows": t["n_windows"], "Independent": t["independent"],
             "P(ratio > 1)": t["p_gt1"], "Median ratio": t["median"], "p10 ratio": t["p10"],
             "Excess / yr (median)": t["excess_ann_p50"]}
            for n, v in s["strategies"].items() if n != BENCH_NAME for h, t in v["telltale"].items()]
    return markdown_table(rows, list(rows[0]), {"P(ratio > 1)": PCT, "Median ratio": SH, "p10 ratio": SH,
                                                "Excess / yr (median)": PCT})


def relative_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Days above SPY": v["relative"]["pct_above"], "Min ratio": v["relative"]["min"],
             "Min on": v["relative"]["min_date"], "End ratio": v["relative"]["end"],
             "Excess / yr": v["relative"]["excess_cagr"], "Peak-entry days above": v["periods"]["from_2000_peak"]["relative"]["pct_above"],
             "Peak-entry end ratio": v["periods"]["from_2000_peak"]["relative"]["end"]}
            for n, v in s["strategies"].items() if n != BENCH_NAME]
    return markdown_table(rows, list(rows[0]), {"Days above SPY": PCT, "Min ratio": SH, "End ratio": SH,
                                                "Excess / yr": PCT, "Peak-entry days above": PCT, "Peak-entry end ratio": SH})


def robustness_table(s: dict) -> str:
    rows = []
    for n, v in s["strategies"].items():
        for k, r in v["robustness"].items():
            rows.append({"Portfolio": n, "Variant": k, "CAGR": r["cagr"], "Sharpe (excess)": r["sharpe"],
                         "Max DD": r["max_drawdown"], "10y 5th pct": r["rolling_10y_p5"],
                         "P(>1) 10y": r.get("p_gt1_10y"), "P(>1) 20y": r.get("p_gt1_20y"),
                         "Excess 10y": r.get("excess_10y")})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe (excess)": SH, "Max DD": PCT, "10y 5th pct": PCT,
                                                "P(>1) 10y": PCT, "P(>1) 20y": PCT, "Excess 10y": PCT})


def gates_table(s: dict) -> str:
    names = list(next(iter(s["strategies"].values()))["gates"]["passes"])
    rows = [{"Portfolio": n, **{g: "pass" if v["gates"]["passes"][g] else "fail" for g in names},
             "Required 5": "pass" if v["gates"]["overall_pass"] else "fail"} for n, v in s["strategies"].items()]
    return markdown_table(rows, list(rows[0]))


def verdict_table(s: dict) -> str:
    st, v, e, h1 = s["strategies"], s["verdicts"], s["edit"], s["h1_test"]
    sharpe = {n: st[n]["headline"]["sharpe"] for n in FIVE}
    p5 = {n: st[n]["rolling_10y"]["p5"] for n in FIVE}
    t = st[BLEND]["telltale"]
    best = lambda d: max(d, key=d.get)  # noqa: E731
    rows = [{"Hypothesis": "H1 top excess Sharpe and beats SPY", "Measured":
             f"blend {sharpe[BLEND]:.2f}, best: {best(sharpe)} {max(sharpe.values()):.2f}; diff vs SPY {h1['diff']:+.2f}, "
             f"p = {h1['p_jkm']:.3f} (Jobson-Korkie-Memmel), {1 - h1['p_diff_pos']:.4f} (bootstrap)", "Result": "pass" if v["H1"] else "fail"},
            {"Hypothesis": "H2 top 10y 5th percentile, at least 5.0%", "Measured":
             f"blend {p5[BLEND]:.1%}, best: {best(p5)} {max(p5.values()):.1%}", "Result": "pass" if v["H2"] else "fail"},
            {"Hypothesis": "H3 KMLM edit: Sharpe +0.10, drawdown 8 points shallower", "Measured":
             f"Sharpe {e['sharpe_gain']:+.2f}, drawdown {e['drawdown_gain']:+.1%}", "Result": "pass" if v["H3"] else "fail"},
            {"Hypothesis": "H4 telltale vs SPY at 10 and 20 years: P >= 0.75, excess >= 1.0%", "Measured":
             "; ".join(f"{h}y P {t[h]['p_gt1']:.0%}, excess {t[h]['excess_ann_p50']:.1%}" for h in ("10", "20")),
             "Result": "pass" if v["H4"] else "fail"}]
    return markdown_table(rows, list(rows[0]))


TOLERANCE_LABEL = {"sharpe_rf0": "Sharpe (rf 0)", "cagr": "CAGR", "vol": "Vol", "max_drawdown": "Max DD",
                   "sharpe": "Sharpe (excess)"}


def _cell(metric: str, v: float) -> str:
    return f"{v:.2f}" if metric.startswith("sharpe") else f"{v:.1%}"


def parity_headline_table(s: dict) -> str:
    rows = []
    for n, v in s["parity"]["main"].items():
        d = s["parity_daily"]["main"][n]
        post = dict(zip(("sharpe_rf0", "cagr", "vol", "max_drawdown"), POST_HEADLINE[n]))
        for k, p in post.items():
            rows.append({"Portfolio": n, "Metric": TOLERANCE_LABEL[k], "Post": _cell(k, p),
                         "Parity (yearly)": _cell(k, v["headline"][k]), "Within": "yes" if v["within_tolerance"][k] else "no",
                         "Parity (daily)": _cell(k, d["headline"][k]), "Within (daily)": "yes" if d["within_tolerance"][k] else "no",
                         "Rebuilt to 2026-04-24": _cell(k, s["strategies"][n]["periods"]["to_post_date"][k]),
                         "Rebuilt to 2026-11-27": _cell(k, s["strategies"][n]["headline"][k])})
    return markdown_table(rows, list(rows[0]))


def parity_rolling_table(s: dict) -> str:
    rows = []
    for n in FIVE:
        for y, post, keys in ((10, POST_ROLL_10[n], ("mean", "min", "p5", "p_below_5")),
                              (20, POST_ROLL_20[n], ("mean", "min", "p5"))):
            for k, p in zip(keys, post):
                rows.append({"Portfolio": n, "Statistic": f"{y}y {k.replace('p_below_5', 'P(< 5%)').replace('p5', '5th pct')}",
                             "Post": f"{p:.1%}", "Parity (yearly)": f"{s['parity']['main'][n][f'rolling_{y}y'][k]:.1%}",
                             "Parity (daily)": f"{s['parity_daily']['main'][n][f'rolling_{y}y'][k]:.1%}",
                             "Rebuilt": f"{s['strategies'][n][f'rolling_{y}y'][k]:.1%}"})
    return markdown_table(rows, list(rows[0]))


def parity_stress_table(s: dict) -> str:
    rows = []
    for period, post in POST_STRESS.items():
        for n, p in zip(FIVE, post):
            rows.append({"Period": period, "Portfolio": n, "Post": f"{p:.0%}",
                         "Parity (yearly)": _pct(s["parity"]["main"][n]["stress"][period], "{:.0%}"),
                         "Parity (daily)": _pct(s["parity_daily"]["main"][n]["stress"][period], "{:.0%}"),
                         "Rebuilt": _pct(s["strategies"][n]["stress"][period], "{:.0%}")})
    return markdown_table(rows, list(rows[0]))


def parity_edit_table(s: dict) -> str:
    rows = []
    for n, post in POST_EDIT.items():
        v, d = s["parity"]["edit_window"][n], s["parity_daily"]["edit_window"][n]
        for k, p in zip(("sharpe_rf0", "cagr", "max_drawdown"), post):
            rows.append({"Portfolio": n, "Metric": TOLERANCE_LABEL[k], "Post (edit image)": _cell(k, p),
                         "Parity (yearly)": _cell(k, v["headline"][k]), "Within": "yes" if v["within_tolerance"][k] else "no",
                         "Parity (daily)": _cell(k, d["headline"][k]), "Within (daily)": "yes" if d["within_tolerance"][k] else "no",
                         "Rebuilt to 2026-04-24": _cell(k, s["edit"]["to_post_date"][n][k]),
                         "Rebuilt to 2026-11-27": _cell(k, s["edit"]["portfolios"][n][k])})
    return markdown_table(rows, list(rows[0]))


def parity_site_table(s: dict) -> str:
    rows = []
    for n, post in POST_SITE.items():
        v = s["parity"]["site_reply"][n]
        for k, p in zip(("cagr", "vol", "max_drawdown", "sharpe"), post):
            rows.append({"Portfolio": n, "Metric": TOLERANCE_LABEL[k], "Reference site (OP reply)": _cell(k, p),
                         "Parity (yearly)": _cell(k, v["headline"][k]), "Within": "yes" if v["within_tolerance"][k] else "no"})
    return markdown_table(rows, list(rows[0]))


def parity_comment_table(s: dict) -> str:
    rows = []
    for n, post in POST_COMMENT.items():
        v = s["parity"]["comment_window"][n]
        for k, p in zip(("sharpe", "cagr", "vol", "max_drawdown"), post):
            rows.append({"Portfolio": n, "Metric": TOLERANCE_LABEL[k], "Post (OP reply)": _cell(k, p),
                         "Parity": _cell(k, v["headline"][k]), "Within tolerance": "yes" if v["within_tolerance"][k] else "no"})
    return markdown_table(rows, list(rows[0]))


def p5_table(s: dict) -> str:
    rows = [{"SSO/ZROZ/GLD, parity engine": k, "CAGR": v["cagr"], "Vol": v["vol"], "Max DD": v["max_drawdown"],
             "Sharpe (rf 0)": v["sharpe_rf0"]} for k, v in s["parity"]["p5_diagnostic"].items()]
    rows.append({"SSO/ZROZ/GLD, parity engine": "the post's table", "CAGR": POST_P5[0], "Vol": 0.195,
                 "Max DD": POST_P5[1], "Sharpe (rf 0)": 0.72})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Vol": PCT, "Max DD": PCT, "Sharpe (rf 0)": SH})


def proxy_table(s: dict) -> str:
    rows = [{"Pair": k, "From": v["from"], "Sessions": v["n"], "Correlation": v["corr"], "CAGR fund": v["cagr_real"],
             "CAGR stand-in": v["cagr_sim"], "Tracking error": v["tracking_error"]} for k, v in s["proxy_check"].items()]
    return markdown_table(rows, list(rows[0]), {"Correlation": "{:.4f}", "CAGR fund": PCT2, "CAGR stand-in": PCT2,
                                                "Tracking error": PCT2})


TABLES = (headline_table, rolling_table, stress_table, periods_table, edit_table, edit_robustness_table,
          telltale_table, relative_table, robustness_table, gates_table, verdict_table, parity_headline_table,
          parity_rolling_table, parity_stress_table, parity_edit_table, parity_site_table, parity_comment_table, p5_table, proxy_table)


# ---- figures ---------------------------------------------------------------------------------------

def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    curves, edit, bench = extra["curves"], extra["edit_curves"], extra["bench"]
    sub = "Rebuilt fund portfolios, 5 bps a side; NTSX and GDE spliced onto their simulations before launch"
    eq = pd.DataFrame({n: curves[n]["base"] for n in FIVE})
    charts.save(charts.line(eq / eq.iloc[0], title="Growth of 1, 1986-2026", log=True, benchmark=BENCH_NAME,
                            y_title="growth of 1 (log)", x_title="date", subtitle=sub), ASSETS / "fig01-equity.png")
    dd = eq / eq.cummax() - 1
    charts.save(charts.line(dd, title="Drawdown from the previous peak", percent=True, benchmark=BENCH_NAME,
                            y_title="drawdown", x_title="date", subtitle=sub), ASSETS / "fig02-drawdowns.png")
    roll = pd.DataFrame({n: P.rolling_cagr(curves[n]["base"], 10) for n in FIVE})
    charts.save(charts.line(roll, title="Rolling 10-year CAGR by entry date", percent=True, benchmark=BENCH_NAME,
                            y_title="annualised return of the next 10 years", x_title="entry date", subtitle=sub),
                ASSETS / "fig03-rolling-10y-cagr.png")
    ratio = pd.DataFrame({n: relative_equity(curves[n]["base"], bench) for n in FIVE if n != BENCH_NAME})
    ratio[BENCH_NAME] = 1.0
    charts.save(charts.line(ratio, title="Equity relative to SPY, from 1986", log=True, benchmark=BENCH_NAME,
                            y_title="portfolio ÷ SPY (log)", x_title="date",
                            subtitle="Above 1 the portfolio is ahead of buy-and-hold SPY"),
                ASSETS / "fig04-relative-to-spy.png")
    p = pd.DataFrame({n: {int(h): t["p_gt1"] for h, t in s["strategies"][n]["telltale"].items()}
                      for n in FIVE if n != BENCH_NAME})
    p.index.name = "horizon (years)"
    charts.save(charts.line(p, title="P(portfolio ends ahead of SPY) by holding period", percent=True,
                            y_title="share of entry dates with ratio > 1", x_title="holding period (years)",
                            subtitle="Entering on every session after a one-year warmup"), ASSETS / "fig05-telltale.png")
    pair = pd.DataFrame({BLEND: edit[BLEND]["base"], EDIT: edit[EDIT]["base"], BENCH_NAME: edit[BENCH_NAME]["base"]})
    charts.save(charts.line(pair / pair.iloc[0], title="The KMLM edit: growth of 1 from 1987-12-31", log=True,
                            benchmark=BENCH_NAME, y_title="growth of 1 (log)", x_title="date",
                            subtitle="NTSX 66 / GDE 34 against NTSX 40 / GDE 35 / KMLM 25; KMLM simulated before 2020"),
                ASSETS / "fig06-kmlm-edit.png")
    charts.save(charts.line(pair / pair.cummax() - 1, title="The KMLM edit: drawdown from the previous peak", percent=True,
                            benchmark=BENCH_NAME, y_title="drawdown", x_title="date",
                            subtitle="Same curves as the growth chart"), ASSETS / "fig07-kmlm-edit-drawdown.png")


def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer, np.floating)):
        return o.item()
    return o


def main() -> None:
    summary, extra = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    figures(summary, extra)
    print("\n\n".join(t(summary) for t in TABLES))


if __name__ == "__main__":
    main()
