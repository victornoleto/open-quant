"""Study static-leverage/001: leveraged VT (1.5x, 2x, 3x) against VT, SPY and the NTSX+GDE stack of study static-leverage/000.

`uv run python studies/static-leverage/001-leveraged-vt/src/run.py` writes results/ and assets/ and prints the REPORT tables.
Bars, gates, dates and the family come from meta.yaml, written before the first run. Two versions of the VT funds:
*parity* (the reference site's own `?L=` formula on the same VT series, no cost: the post's numbers) and *rebuilt*
(the borrowed part pays CASHX plus a spread, the fund its expense ratio), which is the base of the study.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leverage as L  # noqa: E402

from oq_tools.core import backtest, sim
from oq_tools.core.backtest import load_prices, stats
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation.bootstrap import sharpe_diff
from oq_tools.validation.gates import run_gates

P3 = L.load_003()
STUDY = Path(__file__).resolve().parents[1]
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
SUMMARY_003 = STUDY.parents[1] / "static-leverage/000-ntsx-gde-shootout" / "results" / "summary.json"
NAMES = L.NAMES
BENCH_NAME, VT1, STACK = NAMES[0], NAMES[1], NAMES[5]
LEVERED = L.LEVERED
VT15 = "VT 1.5x"
START = str(META["datasets"]["start"])                 # 1969-12-31, the first day of VXUSSIM and of the post's window
POST_END = "2026-04-24"                                # the last session before the post
STACK_003_START = "1986-01-02"                         # where study static-leverage/000's window starts (the cross-check)
PEAKS = [str(d) for d in META["bars"]["peak_entry"]]
HORIZONS = (1, 3, 5, 10, 15, 20, 30)
INITIAL = 10_000.0
TICKERS = ["SPYSIM", "VTISIM", "VXUSSIM", "VT", "CASHX", "EFFRX", "IEFSIM", "GLDSIM", "GDESIM", "ZROZSIM", "SSOSIM",
           "KMLMSIM", "NTSX", "GDE", "KMLM", "SSO", "ZROZ", "GLD"]
# Diagnostic after the first validation: the same rebuilt financing under three rules for the fund's cost, a year, in %.
FUND_COST_RULES = {"flat 0.95% (registered)": lambda lev: L.ER, "0.5 x (L - 1)% (the site's)": lambda lev: 0.5 * (lev - 1),
                   "0.95 x (L - 1)%": lambda lev: L.ER * (lev - 1)}
GROSS_STACK = 0.66 * 1.5 + 0.34 * 1.8                  # NTSX is 90/60 (1.5x), GDE 90/90 (1.8x)

# What the post printed (its two images): CAGR, volatility, max drawdown, Sharpe in excess of T-bills.
POST = {"full": {"SPY": (0.1105, 0.1726, -0.5514, 0.44), "VT 1x": (0.1000, 0.1642, -0.5835, 0.39),
                 "VT 1.5x": (0.1064, 0.2462, -0.7586, 0.35), "VT 2x": (0.1052, 0.3283, -0.8681, 0.33),
                 "VT 3x": (0.0801, 0.4925, -0.9673, 0.32)},
        "post_2010": {"SPY": (0.1418, 0.1716, -0.3369, 0.78), "VT 1x": (0.1043, 0.1743, -0.3422, 0.58),
                      "VT 1.5x": (0.1327, 0.2615, -0.4795, 0.55), "VT 2x": (0.1528, 0.3487, -0.5955, 0.54),
                      "VT 3x": (0.1660, 0.5230, -0.7698, 0.53)}}
WINDOW_LABEL = {"full": "1969-12-31 to 2026-04-24", "post_2010": "2009-12-31 to 2026-04-24"}


def prices() -> pd.DataFrame:
    return load_prices(TICKERS)


# ---- curves ----------------------------------------------------------------------------------------

def equity(r: pd.Series) -> pd.Series:
    """Equity of a daily return series (its first value, a missing return, is the base day)."""
    return INITIAL * (1 + r.fillna(0)).cumprod()


def vt_curves(vt: pd.Series, fr: pd.Series, effr: pd.Series, *, full: bool = True) -> dict:
    """Equity of VT 1x and of each leveraged fund, rebuilt and, with `full`, every robustness variant."""
    r = vt.pct_change()
    out = {VT1: {"base": equity(r)}}
    for name, lev in LEVERED.items():
        v = {"base": equity(L.letf(r, lev, fr))}
        if full:
            v["zero_cost"] = equity(L.letf(r, lev, fr, spread=0.0, er=0.0, sw=0.0))
            v.update({f"cost_{m}x": equity(L.letf(r, lev, fr, L.SPREAD * m, L.ER * m)) for m in META["costs"]["stress"]})
            v["reference_formula"] = equity(L.reference_letf(r, lev, effr))
        out[name] = v
    return out


def simulate_stack(name: str, funds: pd.DataFrame, cost: float, *, freq: str | None = None, d1: bool = False,
                   start: str = START) -> pd.Series:
    """Equity of the 003 stack: orders fill at the close of the rebalance day; `freq` "D" rebalances every session,
    `d1` moves each rebalance one session later."""
    w = P3.target_weights(name, funds.index)
    px = funds[list(w.columns)].dropna().loc[start:]
    schedule = P3.period_ends(px.index, freq or P3.SCHEDULE_FREQ[name])
    if d1:
        schedule = P3.next_session(px.index, schedule)
    return sim.simulate(w.loc[px.index], px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule,
                        initial=INITIAL).gross.equity


def stack_variants(funds: pd.DataFrame, base_cost: float) -> dict:
    return {"base": simulate_stack(STACK, funds, base_cost), "no_cost": simulate_stack(STACK, funds, 0.0),
            **{f"cost_{m}x": simulate_stack(STACK, funds, base_cost * m) for m in META["costs"]["stress"]},
            "d_plus_1": simulate_stack(STACK, funds, base_cost, d1=True),
            "daily_rebalance": simulate_stack(STACK, funds, base_cost, freq="D")}


# ---- statistics ------------------------------------------------------------------------------------

def headline(eq: pd.Series, cash: pd.Series) -> dict:
    """CAGR, volatility, max drawdown and the Sharpe in excess of CASHX (the program's convention, the post's too)."""
    rf = cash.reindex(eq.index).ffill().pct_change().to_numpy()[1:]
    st = stats(eq, float(eq.iloc[-1]), rf, float(eq.iloc[0]))
    return {"cagr": st["cagr"] / 100, "vol": st["std"] / 100, "max_drawdown": st["max_drawdown"] / 100,
            "sharpe": float(st["sharpe"]), "end_multiple": float(eq.iloc[-1] / eq.iloc[0])}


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
    """The relative view against `bench`: share of days above it from the start, and the telltale by horizon."""
    warm = META["bars"]["warmup"]
    return {"relative": relative_summary(relative_equity(eq, bench), warmup=warm),
            "telltale": {h: telltale(windows(eq, bench, h, warmup=warm), h) for h in horizons}}


def lite(eq: pd.Series, bench: pd.Series, cash: pd.Series, name: str) -> dict:
    """A robustness variant: the headline, the 10-year floor and, but for SPY itself, the telltale at 10 and 20 years."""
    out = {**headline(eq, cash), "rolling_10y_p5": P3.rolling_summary(P3.rolling_cagr(eq, 10))["p5"]}
    if name != BENCH_NAME:
        t = lens(eq, bench, META["bars"]["h4"]["horizons"])
        out["pct_above"] = t["relative"]["pct_above"]
        out.update({f"p_gt1_{h}y": t["telltale"][h]["p_gt1"] for h in t["telltale"]})
        out.update({f"excess_{h}y": t["telltale"][h]["excess_ann_p50"] for h in t["telltale"]})
    return out


def periods(eq: pd.Series, bench: pd.Series, cash: pd.Series, name: str) -> dict:
    out = {}
    for key, (a, b) in META["bars"]["sub_periods"].items():
        a = pd.Timestamp(str(a))
        first = eq.loc[:a].index[-1] if eq.index[0] < a else eq.index[0]                 # base: the close before
        out[key] = headline(eq.loc[first:None if b is None else str(b)], cash)
    first = eq.loc[:pd.Timestamp(str(META["bars"]["sub_periods"]["post_2010"][0]))].index[-1]
    out["post_2010_to_post"] = headline(eq.loc[first:POST_END], cash)                    # the post's second window
    for peak in PEAKS:
        out[f"from_peak_{peak[:4]}"] = headline(eq.loc[peak:], cash)
        if name != BENCH_NAME:
            out[f"from_peak_{peak[:4]}"]["relative"] = relative_summary(relative_equity(eq.loc[peak:], bench.loc[peak:]),
                                                                       warmup=0)
    return out


def overlap(real: pd.Series, simulated: pd.Series) -> dict:
    """Daily returns of VT and of the series that stands for it, on the days both exist."""
    a = pd.concat([real.pct_change(), simulated.pct_change()], axis=1, keys=["real", "sim"], sort=False).dropna()
    days = (a.index[-1] - a.index[0]).days
    cagr = lambda x: float((1 + x).prod() ** (365.25 / days) - 1)  # noqa: E731
    m = pd.concat([L.monthly(a["real"]), L.monthly(a["sim"])], axis=1, keys=["real", "sim"])
    return {"from": a.index[0].strftime("%Y-%m-%d"), "n": int(len(a)), "corr": float(a["real"].corr(a["sim"])),
            "cagr_real": cagr(a["real"]), "cagr_sim": cagr(a["sim"]),
            "tracking_error": float((a["real"] - a["sim"]).std() * np.sqrt(L.TRADING_DAYS)),
            "tracking_error_monthly": float((m["real"] - m["sim"]).std() * np.sqrt(12))}


def proxy_check(px: pd.DataFrame, weights: tuple) -> dict:
    us, ex = px["VTISIM"].dropna().pct_change(), px["VXUSSIM"].dropna().pct_change()
    real = px["VT"].dropna()
    out = {}
    for w in weights:
        proxy = (1 + L.vt_proxy(us, ex, w).dropna()).cumprod()
        out[f"{w:.2f}"] = overlap(real, proxy)
    return out


# ---- parity ----------------------------------------------------------------------------------------

TOL_KEY = {"sharpe": "sharpe", "cagr": "cagr", "vol": "vol", "max_drawdown": "max_drawdown"}


def within(got: dict, post: dict) -> dict:
    """Cell by cell: is the parity number within the registered tolerance of the post's? `post` maps metric → value."""
    tol = META["bars"]["parity_tolerance"]
    return {k: bool(abs(got[k] - v) <= tol[TOL_KEY[k]] + 1e-9) for k, v in post.items()}


def parity_spy(start: str, end: str) -> dict:
    """SPYSIM through the parity engine (`oq_tools.core.backtest.run`), as the reference site computes it."""
    res = backtest.run(P3.parity_request(BENCH_NAME, start, end))
    st = res["stats"][0]
    h = res["charts"]["history"]
    eq = pd.Series(h[1], pd.to_datetime(h[0], unit="s"))
    return {"cagr": st["cagr"] / 100, "vol": st["std"] / 100, "max_drawdown": st["max_drawdown"] / 100,
            "sharpe": float(st["sharpe"]), "end_multiple": float(eq.iloc[-1] / eq.iloc[0]),
            "window": [res["start_date"], res["end_date"]]}


def parity(vt: pd.Series, effr: pd.Series, cash: pd.Series) -> dict:
    """The post's rows through the reference site's formula on the spliced VT series, and SPYSIM through the engine."""
    r = vt.pct_change()
    curves = {VT1: equity(L.reference_letf(r, 1.0, effr)),
              **{n: equity(L.reference_letf(r, lev, effr)) for n, lev in LEVERED.items()}}
    out = {}
    for key, (a, b) in {"full": (START, POST_END), "post_2010": (str(META["bars"]["sub_periods"]["post_2010"][0]), POST_END)}.items():
        rows = {BENCH_NAME: parity_spy(a, b)}
        for name, eq in curves.items():
            first = eq.loc[:pd.Timestamp(a)].index[-1] if eq.index[0] < pd.Timestamp(a) else eq.index[0]
            rows[name] = headline(eq.loc[first:b], cash)
        out[key] = {n: {"headline": h, "within_tolerance": within(h, dict(zip(("cagr", "vol", "max_drawdown", "sharpe"),
                                                                              POST[key][n])))}
                    for n, h in rows.items()}
    return out


# ---- the study -------------------------------------------------------------------------------------

def verdicts(s: dict) -> dict:
    """The four registered bars, read from a summary (so the tests can recompute them from the committed JSON).
    A paired Sharpe test counts as passed when both the Jobson-Korkie-Memmel p and the bootstrap p (one minus the share
    of resamples with a positive difference) are below the bar: the stricter of the two readings of "p < 0.05"."""
    b = META["bars"]
    st = s["strategies"]
    sharpe = {n: st[n]["headline"]["sharpe"] for n in NAMES}
    paired = lambda t, p_max: bool(t["diff"] > 0 and t["p_jkm"] < p_max and 1 - t["p_diff_pos"] < p_max)  # noqa: E731
    ladder = [sharpe[n] for n in (VT1, "VT 1.5x", "VT 2x", "VT 3x")]
    spy_dd = st[BENCH_NAME]["headline"]["max_drawdown"]
    h2 = all(sharpe[n] < sharpe[BENCH_NAME]
             and st[n]["periods"]["post_2010"]["sharpe"] < st[BENCH_NAME]["periods"]["post_2010"]["sharpe"]
             and spy_dd - st[n]["headline"]["max_drawdown"] >= b["h2"]["max_drawdown_gap_min"] - 1e-12
             for n in LEVERED)
    h3 = b["h3"]
    t = s["stack_vs_vt15"]["telltale"]
    return {"H1": bool(all(x > y for x, y in zip(ladder, ladder[1:])) and paired(s["h1_test"], b["h1"]["bootstrap_p_max"])),
            "H2": bool(h2),
            "H3": bool(sharpe[STACK] - sharpe[VT15] >= h3["min_sharpe_gain"] - 1e-12 and paired(s["h3_test"], h3["bootstrap_p_max"])
                       and st[STACK]["headline"]["max_drawdown"] - st[VT15]["headline"]["max_drawdown"]
                       >= h3["min_drawdown_gain"] - 1e-12),
            "H4": bool(all(t[str(h)]["p_gt1"] >= b["h4"]["min_p"] and t[str(h)]["excess_ann_p50"] >= b["h4"]["min_excess"]
                           for h in b["h4"]["horizons"]))}


def drag(st: dict, vt1: dict) -> dict:
    """Per leverage: the CAGR of 1x times L, what the reset alone leaves (zero cost), and what the financing and the
    expense ratio then take. `decay` = L x CAGR(1x) - zero_cost (volatility drag and the arithmetic of compounding)."""
    out = {}
    for n, lev in LEVERED.items():
        base, zero = st[n]["robustness"]["base"]["cagr"], st[n]["robustness"]["zero_cost"]["cagr"]
        out[n] = {"leverage": lev, "cagr_1x": vt1["cagr"], "naive": lev * vt1["cagr"], "zero_cost": zero, "base": base,
                  "decay": lev * vt1["cagr"] - zero, "cost": zero - base}
    return out


def run() -> tuple[dict, dict]:
    px = prices()
    w = META["vt_series"]["us_weight"]
    base_cost = META["costs"]["base_bps"] / 10_000
    cash = px["CASHX"].dropna()
    vt = L.build_vt(px, w)
    fr = cash.pct_change().reindex(vt.index).fillna(0)
    effr = px["EFFRX"].dropna().pct_change().reindex(vt.index).fillna(0)
    funds = P3.build_funds(px)
    curves = vt_curves(vt, fr, effr)
    curves[BENCH_NAME] = {"base": equity(px["SPYSIM"].dropna().loc[START:].pct_change())}
    for alt in META["vt_series"]["us_weight_robustness"]:
        key = f"w{int(round(alt * 100)):03d}"
        for name, v in vt_curves(L.build_vt(px, alt), fr, effr, full=False).items():
            curves[name][key] = v["base"]
    curves[STACK] = stack_variants(funds, base_cost)
    bench = curves[BENCH_NAME]["base"]
    idx = {n: curves[n]["base"].index for n in NAMES}
    if any(not idx[n].equals(bench.index) for n in NAMES):
        raise ValueError("the six curves do not share their sessions: align the series before comparing them")
    matrix = np.column_stack([curves[n]["base"].pct_change().dropna().to_numpy() for n in NAMES])

    def rerun(name):
        if name in LEVERED:
            r = vt.pct_change()
            return lambda m: equity(L.letf(r, LEVERED[name], fr, L.SPREAD * m, L.ER * m))
        if name == STACK:
            return lambda m: simulate_stack(STACK, funds, base_cost * m)
        return lambda m: curves[name]["base"]            # buy-and-hold: nothing to stress

    out = {"window": [START, bench.index[-1].strftime("%Y-%m-%d")], "strategies": {}}
    for name in NAMES:
        eq = curves[name]["base"]
        item = {"headline": headline(eq, cash), "rolling_10y": P3.rolling_summary(P3.rolling_cagr(eq, 10)),
                "rolling_20y": P3.rolling_summary(P3.rolling_cagr(eq, 20)), "stress": stress_returns(eq),
                "periods": periods(eq, bench, cash, name),
                "robustness": {v: lite(c, bench, cash, name) for v, c in curves[name].items()}}
        if name != BENCH_NAME:
            item.update(lens(eq, bench))
        g = run_gates(eq, config=META["validation"], pbo_returns=matrix, seed=META["seed"], rerun=rerun(name))
        item["gates"] = {"passes": g["passes"], "overall_pass": g["overall_pass"], "detail": g["gates"]}
        out["strategies"][name] = item
    out["drag"] = drag(out["strategies"], out["strategies"][VT1]["headline"])
    out["fund_cost_rules"] = {rule: {n: headline(equity(L.letf(vt.pct_change(), lev, fr, L.SPREAD, er(lev))), cash)["sharpe"]
                                     for n, lev in LEVERED.items()} for rule, er in FUND_COST_RULES.items()}
    ex = lambda n: P3.excess_returns(curves[n]["base"], cash)  # noqa: E731
    out["h1_test"] = sharpe_diff(ex(VT1), ex("VT 2x"), seed=META["seed"])
    out["h3_test"] = sharpe_diff(ex(STACK), ex(VT15), seed=META["seed"])
    out["stack_vs_vt15"] = lens(curves[STACK]["base"], curves[VT15]["base"])
    out["stack_gross_exposure"] = GROSS_STACK
    # The same stack from study static-leverage/000's start must give study static-leverage/000's Sharpe: the imported rules are the ones it published.
    s003 = json.loads(SUMMARY_003.read_text())["strategies"][STACK]["headline"]
    mine = headline(simulate_stack(STACK, funds, base_cost, start=STACK_003_START), cash)
    out["stack_check"] = {"from": STACK_003_START, "sharpe": mine["sharpe"], "sharpe_003": s003["sharpe"],
                          "diff": abs(mine["sharpe"] - s003["sharpe"]), "cagr": mine["cagr"], "cagr_003": s003["cagr"]}
    us_ret, ex_ret, vt_real = px["VTISIM"].dropna().pct_change(), px["VXUSSIM"].dropna().pct_change(), px["VT"].dropna().pct_change()
    fit_w, fit_te = L.fit_us_weight(us_ret, ex_ret, vt_real)
    out["vt_weight"] = {"fitted": fit_w, "tracking_error_monthly": fit_te, "registered": w}
    out["proxy_check"] = proxy_check(px, (w, *META["vt_series"]["us_weight_robustness"]))
    out["parity"] = parity(vt, effr, cash)
    out = _plain(out)
    out["verdicts"] = verdicts(out)
    return out, {"curves": curves, "bench": bench}


# ---- REPORT tables ---------------------------------------------------------------------------------

PCT, PCT2, SH = "{:.1%}", "{:.2%}", "{:.2f}"
LABEL = {"sharpe": "Sharpe (excess)", "cagr": "CAGR", "vol": "Vol", "max_drawdown": "Max DD"}


def _pct(v, fmt=PCT):
    return "—" if v is None else fmt.format(v)


def headline_table(s: dict) -> str:
    rows = [{"Portfolio": n, "CAGR": v["headline"]["cagr"], "Vol": v["headline"]["vol"],
             "Sharpe (excess of CASHX)": v["headline"]["sharpe"], "Max DD": v["headline"]["max_drawdown"],
             "End × start": v["headline"]["end_multiple"]} for n, v in s["strategies"].items()]
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Vol": PCT, "Sharpe (excess of CASHX)": SH, "Max DD": PCT,
                                                "End × start": "{:.0f}"})


def drag_table(s: dict) -> str:
    rows = [{"Fund": n, "CAGR 1x": d["cagr_1x"], "L × CAGR 1x": d["naive"], "Reset only": d["zero_cost"],
             "Decay": d["decay"], "Financing + ER": d["cost"], "Rebuilt": d["base"]} for n, d in s["drag"].items()]
    return markdown_table(rows, list(rows[0]), {c: PCT2 for c in list(rows[0])[1:]})


def fund_cost_table(s: dict) -> str:
    rows = [{"Fund cost rule": rule, "VT 1x": s["strategies"][VT1]["headline"]["sharpe"], **sharpes}
            for rule, sharpes in s["fund_cost_rules"].items()]
    return markdown_table(rows, list(rows[0]), {c: "{:.3f}" for c in list(rows[0])[1:]})


def rolling_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Window (y)": y, "Mean": v[f"rolling_{y}y"]["mean"], "Min": v[f"rolling_{y}y"]["min"],
             "5th pct": v[f"rolling_{y}y"]["p5"], "P(< 5%)": v[f"rolling_{y}y"]["p_below_5"],
             "Windows": v[f"rolling_{y}y"]["n"]} for n, v in s["strategies"].items() for y in (10, 20)]
    return markdown_table(rows, list(rows[0]), {c: PCT for c in ("Mean", "Min", "5th pct", "P(< 5%)")})


def stress_table(s: dict) -> str:
    rows = [{"Period": p, **{n: s["strategies"][n]["stress"][p] for n in NAMES}} for p in META["bars"]["stress"]]
    return markdown_table(rows, list(rows[0]), {n: "{:.0%}" for n in NAMES})


def periods_table(s: dict) -> str:
    labels = {"full": "Full window", "post_2010": "Since 2009-12-31", "from_peak_2000": "From the 2000-03-24 peak",
              "from_peak_2007": "From the 2007-10-09 peak"}
    rows = []
    for n, v in s["strategies"].items():
        for key, label in labels.items():
            h = v["headline"] if key == "full" else v["periods"][key]
            rows.append({"Portfolio": n, "Window": label, "CAGR": h["cagr"], "Sharpe (excess)": h["sharpe"],
                         "Max DD": h["max_drawdown"]})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe (excess)": SH, "Max DD": PCT})


def telltale_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Horizon (y)": int(h), "Windows": t["n_windows"], "Independent": t["independent"],
             "P(ratio > 1)": t["p_gt1"], "Median ratio": t["median"], "p10 ratio": t["p10"],
             "Excess / yr (median)": t["excess_ann_p50"]}
            for n, v in s["strategies"].items() if n != BENCH_NAME for h, t in v["telltale"].items()]
    return markdown_table(rows, list(rows[0]), {"P(ratio > 1)": PCT, "Median ratio": SH, "p10 ratio": SH,
                                                "Excess / yr (median)": PCT})


def relative_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Days above SPY": v["relative"]["pct_above"], "Min ratio": v["relative"]["min"],
             "Min on": v["relative"]["min_date"], "End ratio": v["relative"]["end"], "Excess / yr": v["relative"]["excess_cagr"],
             "2000-peak entry, end ratio": v["periods"]["from_peak_2000"]["relative"]["end"],
             "2007-peak entry, end ratio": v["periods"]["from_peak_2007"]["relative"]["end"]}
            for n, v in s["strategies"].items() if n != BENCH_NAME]
    return markdown_table(rows, list(rows[0]), {"Days above SPY": PCT, "Min ratio": SH, "End ratio": SH, "Excess / yr": PCT,
                                                "2000-peak entry, end ratio": SH, "2007-peak entry, end ratio": SH})


def stack_table(s: dict) -> str:
    rows = [{"Horizon (y)": int(h), "Windows": t["n_windows"], "Independent": t["independent"], "P(ratio > 1)": t["p_gt1"],
             "Median ratio": t["median"], "p10 ratio": t["p10"], "Excess / yr (median)": t["excess_ann_p50"]}
            for h, t in s["stack_vs_vt15"]["telltale"].items()]
    return markdown_table(rows, list(rows[0]), {"P(ratio > 1)": PCT, "Median ratio": SH, "p10 ratio": SH,
                                                "Excess / yr (median)": PCT})


def robustness_table(s: dict) -> str:
    rows = []
    for n, v in s["strategies"].items():
        for k, r in v["robustness"].items():
            rows.append({"Portfolio": n, "Variant": k, "CAGR": r["cagr"], "Sharpe (excess)": r["sharpe"],
                         "Max DD": r["max_drawdown"], "10y 5th pct": r["rolling_10y_p5"],
                         "P(>1) 10y vs SPY": r.get("p_gt1_10y"), "P(>1) 20y vs SPY": r.get("p_gt1_20y")})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe (excess)": SH, "Max DD": PCT, "10y 5th pct": PCT,
                                                "P(>1) 10y vs SPY": PCT, "P(>1) 20y vs SPY": PCT})


def gates_table(s: dict) -> str:
    names = list(next(iter(s["strategies"].values()))["gates"]["passes"])
    rows = [{"Portfolio": n, **{g: "pass" if v["gates"]["passes"][g] else "fail" for g in names},
             "Required 5": "pass" if v["gates"]["overall_pass"] else "fail"} for n, v in s["strategies"].items()]
    return markdown_table(rows, list(rows[0]))


def verdict_table(s: dict) -> str:
    st, v, h1, h3 = s["strategies"], s["verdicts"], s["h1_test"], s["h3_test"]
    sh = {n: st[n]["headline"]["sharpe"] for n in NAMES}
    t = s["stack_vs_vt15"]["telltale"]
    rows = [{"Hypothesis": "H1 Sharpe falls with every step of leverage; VT 1x over VT 2x, p < 0.05", "Measured":
             f"{sh[VT1]:.2f}, {sh[VT15]:.2f}, {sh['VT 2x']:.2f}, {sh['VT 3x']:.2f}; diff {h1['diff']:+.2f}, "
             f"p = {h1['p_jkm']:.3f} (Jobson-Korkie-Memmel), {1 - h1['p_diff_pos']:.4f} (bootstrap)",
             "Result": "pass" if v["H1"] else "fail"},
            {"Hypothesis": "H2 no leveraged VT beats SPY on Sharpe (both windows) and a drawdown 15 points deeper", "Measured":
             "; ".join(f"{n}: Sharpe {sh[n]:.2f} (since 2009 {st[n]['periods']['post_2010']['sharpe']:.2f}), drawdown "
                       f"{st[n]['headline']['max_drawdown'] - st[BENCH_NAME]['headline']['max_drawdown']:+.1%}" for n in LEVERED)
             + f"; SPY {sh[BENCH_NAME]:.2f} (since 2009 {st[BENCH_NAME]['periods']['post_2010']['sharpe']:.2f})",
             "Result": "pass" if v["H2"] else "fail"},
            {"Hypothesis": "H3 stack over VT 1.5x: Sharpe +0.10, p < 0.05, drawdown 10 points shallower", "Measured":
             f"Sharpe {sh[STACK] - sh[VT15]:+.2f}, p = {h3['p_jkm']:.4f} (Jobson-Korkie-Memmel), {1 - h3['p_diff_pos']:.4f} (bootstrap), "
             f"drawdown {st[STACK]['headline']['max_drawdown'] - st[VT15]['headline']['max_drawdown']:+.1%}",
             "Result": "pass" if v["H3"] else "fail"},
            {"Hypothesis": "H4 telltale stack vs VT 1.5x at 10 and 20 years: P >= 0.75, excess >= 1.0%", "Measured":
             "; ".join(f"{h}y P {t[h]['p_gt1']:.0%}, excess {t[h]['excess_ann_p50']:.1%}" for h in ("10", "20")),
             "Result": "pass" if v["H4"] else "fail"}]
    return markdown_table(rows, list(rows[0]))


def parity_table(s: dict) -> str:
    rows = []
    for key, label in WINDOW_LABEL.items():
        for n, v in s["parity"][key].items():
            post = dict(zip(("cagr", "vol", "max_drawdown", "sharpe"), POST[key][n]))
            rebuilt = s["strategies"][n]["periods"]["to_post"] if key == "full" else s["strategies"][n]["periods"]["post_2010_to_post"]
            for k, p in post.items():
                cell = (lambda x: f"{x:.2f}" if k == "sharpe" else f"{x:.1%}")  # noqa: E731
                rows.append({"Window": label, "Portfolio": n, "Metric": LABEL[k], "Post": cell(p),
                             "Parity": cell(v["headline"][k]), "Within": "yes" if v["within_tolerance"][k] else "no",
                             "Rebuilt (same window)": cell(rebuilt[k]),
                             "Rebuilt to 2026-11-27": cell(s["strategies"][n]["headline"][k] if key == "full"
                                                           else s["strategies"][n]["periods"]["post_2010"][k])})
    return markdown_table(rows, list(rows[0]))


def proxy_table(s: dict) -> str:
    rows = [{"US weight": k, "From": v["from"], "Sessions": v["n"], "Correlation": v["corr"], "CAGR VT": v["cagr_real"],
             "CAGR proxy": v["cagr_sim"], "Tracking error (daily)": v["tracking_error"],
             "Tracking error (monthly)": v["tracking_error_monthly"]} for k, v in s["proxy_check"].items()]
    return markdown_table(rows, list(rows[0]), {"Correlation": "{:.4f}", "CAGR VT": PCT2, "CAGR proxy": PCT2,
                                                "Tracking error (daily)": PCT2, "Tracking error (monthly)": PCT2})


def stack_check_table(s: dict) -> str:
    c = s["stack_check"]
    rows = [{"Stack from": c["from"], "Sharpe here": c["sharpe"], "Sharpe in study static-leverage/000": c["sharpe_003"], "Difference": c["diff"],
             "CAGR here": c["cagr"], "CAGR in study static-leverage/000": c["cagr_003"]}]
    return markdown_table(rows, list(rows[0]), {"Sharpe here": "{:.6f}", "Sharpe in study static-leverage/000": "{:.6f}", "Difference": "{:.2e}",
                                                "CAGR here": PCT2, "CAGR in study static-leverage/000": PCT2})


TABLES = (headline_table, drag_table, fund_cost_table, rolling_table, stress_table, periods_table, telltale_table, relative_table,
          stack_table, robustness_table, gates_table, verdict_table, parity_table, proxy_table, stack_check_table)


# ---- figures ---------------------------------------------------------------------------------------

def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    curves, bench = extra["curves"], extra["bench"]
    sub = "Rebuilt: VT proxy before 2008, financing at CASHX + 0.50% + 0.95% fund cost; stack at 5 bps a side"
    eq = pd.DataFrame({n: curves[n]["base"] for n in NAMES})
    charts.save(charts.line(eq / eq.iloc[0], title="Growth of 1, 1969-2026", log=True, benchmark=BENCH_NAME,
                            y_title="growth of 1 (log)", x_title="date", subtitle=sub), ASSETS / "fig01-equity.png")
    charts.save(charts.line(eq / eq.cummax() - 1, title="Drawdown from the previous peak", percent=True, benchmark=BENCH_NAME,
                            y_title="drawdown", x_title="date", subtitle=sub), ASSETS / "fig02-drawdowns.png")
    rob = {n: s["strategies"][n]["robustness"] for n in LEVERED}
    one = s["strategies"][VT1]["headline"]["sharpe"]
    ladder = pd.DataFrame({"rebuilt (CASHX + spread + fund cost)": [one] + [rob[n]["base"]["sharpe"] for n in LEVERED],
                           "reference formula (the post)": [one] + [rob[n]["reference_formula"]["sharpe"] for n in LEVERED],
                           "reset only, no financing or fund cost": [one] + [rob[n]["zero_cost"]["sharpe"] for n in LEVERED],
                           BENCH_NAME: s["strategies"][BENCH_NAME]["headline"]["sharpe"]}, index=[1.0, 1.5, 2.0, 3.0])
    ladder.index.name = "leverage"
    charts.save(charts.line(ladder, title="Sharpe by leverage, VT 1969-2026", benchmark=BENCH_NAME,
                            y_title="Sharpe in excess of CASHX", x_title="leverage (x)",
                            subtitle="Same VT series; the lines differ in the cost of borrowing and the cost of the fund"),
                ASSETS / "fig03-sharpe-by-leverage.png")
    roll = pd.DataFrame({n: P3.rolling_cagr(curves[n]["base"], 10) for n in NAMES})
    charts.save(charts.line(roll, title="Rolling 10-year CAGR by entry date", percent=True, benchmark=BENCH_NAME,
                            y_title="annualised return of the next 10 years", x_title="entry date", subtitle=sub),
                ASSETS / "fig04-rolling-10y-cagr.png")
    p = pd.DataFrame({n: {int(h): t["p_gt1"] for h, t in s["strategies"][n]["telltale"].items()}
                      for n in NAMES if n != BENCH_NAME})
    p.index.name = "horizon (years)"
    charts.save(charts.line(p, title="P(portfolio ends ahead of SPY) by holding period", percent=True,
                            y_title="share of entry dates with ratio > 1", x_title="holding period (years)",
                            subtitle="Entering on every session after a one-year warmup"), ASSETS / "fig05-telltale-vs-spy.png")
    ratio = pd.DataFrame({f"{STACK} ÷ {VT15}": relative_equity(curves[STACK]["base"], curves[VT15]["base"])})
    ratio[VT15] = 1.0
    charts.save(charts.line(ratio, title="The stack relative to VT 1.5x, from 1969", log=True, benchmark=VT15,
                            y_title="stack ÷ VT 1.5x (log)", x_title="date",
                            subtitle="Above 1 the stack is ahead of the leveraged VT of similar exposure"),
                ASSETS / "fig06-stack-vs-vt15.png")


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
