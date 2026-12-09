"""Study static-leverage/002: do B2, T1, B4 and L1 beat SPY on CAGR and on maximum drawdown at once?

`uv run python studies/static-leverage/002-beat-spy-static-stacks/src/run.py` writes results/ and assets/ and prints the REPORT tables.
Bars, gates, dates and the family come from meta.yaml, written before the first run. Two versions of the portfolios:
*parity* (the posts' own components through the reference engine, no cost: the posts' numbers) and *rebuilt* (fund
series spliced onto simulated ones with explicit expense ratios, rebalanced monthly at 5 bps a side), the base of the study.
"""

from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stacks as S  # noqa: E402

from oq_tools.core import backtest, sim
from oq_tools.core.backtest import load_prices, stats
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation.bootstrap import sharpe_diff
from oq_tools.validation.gates import run_gates
from oq_tools.validation.sharpe import dsr

P3 = S.load_003()
META, STUDY = S.META, S.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
NAMES, FOUR, WITH_RSST = S.NAMES, ("B2", "T1", "B4", "L1"), ("B2", "T1", "B4")
BENCH_NAME, B4, MIX = "SPY", "B4", "50/25/25"
START = str(META["datasets"]["start"])
RSST_START = "2000-01-03"                      # where the shorter RSST proxies begin
POST_END = "2026-04-29"
PEAKS = [str(d) for d in META["bars"]["peak_entry"]]
HORIZONS = tuple(META["bars"]["rolling_windows_years"])
INITIAL = 10_000.0
N_SWEEP = 14 + 5 + 2                           # the author's sweep of 14, 5 international variants, SPY and the mix
TICKERS = META["datasets"]["tickers"]

# What the posts printed. Post 2: CAGR, max drawdown, Sharpe (the reference site's, in excess of T-bills); the mix only
# its drawdown. Post 1: the same three.
POST57 = {"SPY": (0.1137, -0.5520, 0.523), "L1": (0.1106, -0.2543, 0.729), "B4": (0.1331, -0.2894, 0.745),
          "T1": (0.1334, -0.3465, 0.688), "B2": (0.1389, -0.3638, 0.718), MIX: (None, -0.5055, None)}
POST58 = {"B4": (0.1396, -0.2865, 0.798), "L1": (0.1156, -0.2227, 0.782), "B2": (0.1461, -0.3621, 0.772),
          "T1": (0.1419, -0.3066, 0.744), MIX: (0.1347, -0.3984, 0.637), "SPY": (0.1148, -0.5514, 0.528)}
POST_DELTA_MDD = {MIX: -0.1071, "T1": -0.0399, "L1": -0.0316, "B4": -0.0029, "B2": -0.0017}      # yearly -> monthly
PARITY_VERSIONS = {"post_57": POST57, "post_58": POST58}
WINDOW_LABEL = {"post_57": "Post 2: monthly, 1987-12-30 to 2026-04-29", "post_58": "Post 1: yearly, 1987-12-31 to 2026-04-30"}
KEYS = ("cagr", "max_drawdown", "sharpe")


def prices() -> pd.DataFrame:
    return load_prices(TICKERS)


# ---- curves ----------------------------------------------------------------------------------------

def equity(r: pd.Series) -> pd.Series:
    """Equity of a daily return series (its first value, a missing return, is the base day)."""
    return INITIAL * (1 + r.fillna(0)).cumprod()


def simulate_portfolio(name: str, funds: pd.DataFrame, cost: float, *, freq: str = "M", d1: bool = False) -> pd.Series:
    """Equity of one portfolio: target weights restored at the close of the last session of each `freq` period ("Y", "M",
    "D"), `d1` one session later, `cost` per side on the traded value. `funds` is already on its common sessions."""
    px = funds[list(S.WEIGHTS[name])]
    w = pd.DataFrame(S.WEIGHTS[name], px.index)
    schedule = P3.period_ends(px.index, freq)
    if d1:
        schedule = P3.next_session(px.index, schedule)
    return sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, initial=INITIAL).gross.equity


def variants(name: str, funds: pd.DataFrame, base_cost: float) -> dict:
    """The base curve and the robustness variants of one portfolio (the benchmark is buy-and-hold: only its base)."""
    if name == BENCH_NAME:
        return {"base": equity(funds["SPY"].pct_change())}
    out = {"base": simulate_portfolio(name, funds, base_cost), "no_cost": simulate_portfolio(name, funds, 0.0)}
    out.update({f"cost_{m}x": simulate_portfolio(name, funds, base_cost * m) for m in META["costs"]["stress"]})
    out.update({"d_plus_1": simulate_portfolio(name, funds, base_cost, d1=True),
                "yearly_rebalance": simulate_portfolio(name, funds, base_cost, freq="Y"),
                "daily_rebalance": simulate_portfolio(name, funds, base_cost, freq="D")})
    return out


# ---- statistics ------------------------------------------------------------------------------------

def headline(eq: pd.Series, cash: pd.Series) -> dict:
    """CAGR, volatility, max drawdown and the Sharpe in excess of CASHX (the program's convention), and without a
    risk-free rate (the convention of the posts' own walk-forward table)."""
    rf = cash.reindex(eq.index).ffill().pct_change().to_numpy()[1:]
    st = stats(eq, float(eq.iloc[-1]), rf, float(eq.iloc[0]))
    return {"cagr": st["cagr"] / 100, "vol": st["std"] / 100, "max_drawdown": st["max_drawdown"] / 100,
            "sharpe": float(st["sharpe"]), "sharpe_rf0": P3.sharpe_rf0(eq), "end_multiple": float(eq.iloc[-1] / eq.iloc[0])}


def dual(h: dict, b: dict) -> dict:
    """The dual criterion of one window: the gaps of a headline `h` over the benchmark's `b`, and whether both are > 0."""
    cagr, dd = h["cagr"] - b["cagr"], h["max_drawdown"] - b["max_drawdown"]
    return {"cagr_gap": cagr, "drawdown_gap": dd, "beats_cagr": bool(cagr > 0), "beats_drawdown": bool(dd > 0),
            "dual": bool(cagr > 0 and dd > 0)}


def stress_returns(eq: pd.Series) -> dict:
    """Total return of each registered stress period; one that starts on January 1 is measured from the previous
    close, the others from the close of their first day. None when the curve starts later."""
    out = {}
    for name, (a, b) in META["bars"]["stress"].items():
        a, b = pd.Timestamp(str(a)), pd.Timestamp(str(b))
        before = eq.loc[:a - pd.Timedelta(days=1) if (a.month, a.day) == (1, 1) else a]
        out[name] = None if before.empty or eq.index[0] > a else float(eq.loc[:b].iloc[-1] / before.iloc[-1] - 1)
    return out


def lens(eq: pd.Series, bench: pd.Series) -> dict:
    """The relative view against `bench`: share of days above it from the start, and the telltale at each horizon."""
    warm = META["bars"]["warmup"]
    return {"relative": relative_summary(relative_equity(eq, bench), warmup=warm),
            "telltale": {h: telltale(windows(eq, bench, h, warmup=warm), h) for h in HORIZONS}}


def lite(eq: pd.Series, bench: pd.Series, cash: pd.Series, name: str) -> dict:
    """A robustness variant: the headline, the 10-year floor and, but for SPY itself, the dual criterion against it."""
    out = {**headline(eq, cash), "rolling_10y_p5": P3.rolling_summary(P3.rolling_cagr(eq, 10))["p5"]}
    if name != BENCH_NAME:
        out["dual_vs_spy"] = dual(out, headline(bench.loc[eq.index], cash))
    return out


def periods(eq: pd.Series, bench: pd.Series, cash: pd.Series, name: str) -> dict:
    """Sub-periods and entries at the peaks; against SPY on the same sessions the dual criterion of each."""
    out = {}

    def cut(first, last=None):
        e, b = eq.loc[first:last], bench.loc[first:last]
        out_ = headline(e, cash)
        if name != BENCH_NAME:
            out_["dual_vs_spy"] = dual(out_, headline(b, cash))
            out_["relative"] = relative_summary(relative_equity(e, b), warmup=0)
        return out_

    for key, (a, b) in META["bars"]["sub_periods"].items():
        a = pd.Timestamp(str(a))
        first = eq.loc[:a].index[-1] if eq.index[0] < a else eq.index[0]                 # base: that day if it is a session, else the close before
        out[key] = cut(first, None if b is None else str(b))
    for peak in PEAKS:
        out[f"from_peak_{peak[:4]}"] = cut(peak)
    return out


def overlap(real: pd.Series, simulated: pd.Series) -> dict:
    """Daily returns of the real RSST and of a series that stands for it, on the days both exist."""
    a = pd.concat([real.pct_change(), simulated.pct_change()], axis=1, keys=["real", "sim"], sort=False).dropna()
    days = (a.index[-1] - a.index[0]).days
    cagr = lambda x: float((1 + x).prod() ** (365.25 / days) - 1)  # noqa: E731
    month = lambda x: (1 + x).groupby(x.index.to_period("M")).prod() - 1  # noqa: E731
    m = pd.concat([month(a["real"]), month(a["sim"])], axis=1, keys=["real", "sim"])
    return {"from": a.index[0].strftime("%Y-%m-%d"), "n": int(len(a)), "corr": float(a["real"].corr(a["sim"])),
            "cagr_real": cagr(a["real"]), "cagr_sim": cagr(a["sim"]),
            "tracking_error": float((a["real"] - a["sim"]).std() * np.sqrt(S.TRADING_DAYS)),
            "tracking_error_monthly": float((m["real"] - m["sim"]).std() * np.sqrt(12))}


def proxy_check(px: pd.DataFrame) -> dict:
    """Each stand-in for RSST (before its launch) against the real fund on its own history, from 2023-09-07."""
    real = px["RSST"].dropna()
    return {kind: overlap(real, (1 + S.rsst_before(px, kind).dropna()).cumprod()) for kind in S.RSST_VERSIONS}


def rsst_er_sensitivity(px: pd.DataFrame, er_pre: dict, cash: pd.Series, base_cost: float, bench: pd.Series) -> dict:
    """Diagnostic added after the first validation round: the KMLM series already carries KMLM's cost, so the RSST stand-in
    (KMLMSIM less its own 0.99%) pays about 1.9% a year before 2023. The same portfolios with the stand-in charged only
    what KMLMSIM does not already carry (the RSST ratio less KMLM's): Sharpe of the four, the rank among them and B4's
    share of entry dates won on both criteria. Not a trial: the same six configurations, another cost."""
    er = S.ER["RSST"] - S.ER["KMLM"]
    funds = S.build_funds(px, er_pre, rsst_er=er).dropna().loc[START:]
    eq = {n: simulate_portfolio(n, funds, base_cost) for n in FOUR}
    return {"rsst_er": er, "sharpe": {n: headline(e, cash)["sharpe"] for n, e in eq.items()},
            "b4_shares": {str(y): S.rolling_dual(eq[B4], bench, y)["share"] for y in HORIZONS}}


def post_formula_diagnostic(px: pd.DataFrame, er_pre: dict, cash: pd.Series, base_cost: float, bench: pd.Series) -> dict:
    """Diagnostic added after the second validation round: the post's own 70/30 formula is `100 SPYSIM + 70 DBMFSIM + 30
    KMLMSIM - 100 CASHX?E=-2`, a cash leg that costs 2% a year more than the cash rate, which the registered version
    (`dbmf70_kmlm30`, without that spread) leaves out. The stand-in with it (the RSST cost 0.99% plus 2.00%), its tracking
    against the real fund and B2, T1 and B4 from 2000 on. Not a trial."""
    er = S.ER["RSST"] + 2.0
    real = px["RSST"].dropna()
    funds = S.build_funds(px, er_pre, rsst="dbmf70_kmlm30", rsst_er=er).dropna().loc[RSST_START:]
    return {"rsst_er": er, "tracking": overlap(real, (1 + S.rsst_before(px, "dbmf70_kmlm30", er).dropna()).cumprod()),
            "portfolios": {n: lite(simulate_portfolio(n, funds, base_cost), bench, cash, n) for n in WITH_RSST}}


# ---- parity ----------------------------------------------------------------------------------------

def parity_run(name: str, version: str, freq: str | None = None) -> dict:
    """One portfolio of a post through the parity engine (`oq_tools.core.backtest.run`)."""
    res = backtest.run(S.parity_request(name, version, freq))
    st = res["stats"][0]
    h = res["charts"]["history"]
    eq = pd.Series(h[1], pd.to_datetime(h[0], unit="s"))
    return {"cagr": st["cagr"] / 100, "vol": st["std"] / 100, "max_drawdown": st["max_drawdown"] / 100,
            "sharpe": float(st["sharpe"]), "end_multiple": float(eq.iloc[-1] / eq.iloc[0]),
            "window": [res["start_date"], res["end_date"]]}


def within(got: dict, post: tuple) -> dict:
    """Cell by cell: is the parity number within the registered tolerance of the post's? Cells the post did not print
    are left out."""
    tol = META["bars"]["parity_tolerance"]
    return {k: bool(abs(got[k] - v) <= tol[k] + 1e-9) for k, v in zip(KEYS, post) if v is not None}


def parity() -> dict:
    """Both posts' portfolios through the engine, and the change in the maximum drawdown from yearly to monthly
    rebalancing of the second post's components (the cadence alone)."""
    out = {}
    for version, post in PARITY_VERSIONS.items():
        out[version] = {n: {"headline": (h := parity_run(n, version)), "within_tolerance": within(h, post[n])} for n in NAMES}
    yearly = {n: parity_run(n, "post_57", "Yearly") for n in NAMES}
    out["rebalance_delta"] = {n: {"yearly": yearly[n]["max_drawdown"], "monthly": out["post_57"][n]["headline"]["max_drawdown"],
                                  "delta": out["post_57"][n]["headline"]["max_drawdown"] - yearly[n]["max_drawdown"],
                                  "post": POST_DELTA_MDD.get(n)} for n in NAMES if n != BENCH_NAME}
    return out


# ---- walk-forward weights --------------------------------------------------------------------------

def walk_forward(funds: pd.DataFrame, cash: pd.Series) -> tuple[dict, dict]:
    """G8 in each universe: the static weights against the Sharpe-maximising walk-forward ones over the same dates.
    B2 and T1 share one universe, so its weights are decided once."""
    cfg = META["walk_forward"]
    out, weights, decided = {}, {}, {}
    for name, universe in S.UNIVERSES.items():
        px = funds[list(universe)].join(cash.rename("CASHX"), how="left").ffill()
        r = S.walk_forward_g8(px, universe, S.WEIGHTS[name], cfg, seed=META["seed"], decided=decided.get(universe))
        decided[universe] = r["decided"]
        st, wf = headline(r["static"], cash), headline(r["strategy"], cash)
        w = r["weights"]
        out[name] = {"universe": list(universe), "static": st, "walk_forward": wf,
                     "sharpe_gap": st["sharpe"] - wf["sharpe"], "sharpe_rf0_gap": st["sharpe_rf0"] - wf["sharpe_rf0"],
                     "from": r["static"].index[0].strftime("%Y-%m-%d"), "to": r["static"].index[-1].strftime("%Y-%m-%d"),
                     "n_reoptimizations": r["n_reoptimizations"], "n_previous": r["n_previous"], "max_drift": r["max_drift"],
                     "weight_range": {f: [float(w[f].min()), float(w[f].max())] for f in universe},
                     "reoptimization_frequency": cfg["reopt_frequency"]}
        weights[name] = w
    return out, weights


# ---- the study -------------------------------------------------------------------------------------

def verdicts(s: dict) -> dict:
    """The five registered bars, read from a summary (so the tests can recompute them from the committed JSON). A paired
    Sharpe test counts as passed when both the Jobson-Korkie-Memmel p and the bootstrap p (one minus the share of
    resamples with a positive difference) are below the bar: the stricter of the two readings of "p < 0.05"."""
    b = META["bars"]
    st = s["strategies"]
    sharpe = {n: st[n]["headline"]["sharpe"] for n in NAMES}
    h1, h2, h3, h4, h5 = (b[k] for k in ("h1", "h2", "h3", "h4", "h5"))
    d1 = st[h1["portfolio"]]["dual_vs_spy"]
    t = s["h3_test"]
    pair = bool(t["diff"] > 0 and t["p_jkm"] < h3["bootstrap_p_max"] and 1 - t["p_diff_pos"] < h3["bootstrap_p_max"])
    roll = st[h4["portfolio"]]["rolling_dual"]
    return {"H1": bool(d1["cagr_gap"] > h1["min_cagr_gap"] and d1["drawdown_gap"] > h1["min_drawdown_gap"]),
            "H2": bool(sum(st[n]["dual_vs_spy"]["dual"] for n in h2["portfolios"]) >= h2["min_count"]),
            "H3": bool(max(h3["rank_among"], key=sharpe.get) == B4 and pair),
            "H4": bool(all(roll[str(y)]["share"] >= h4["min_share"] for y in h4["horizons"])),
            "H5": bool(all(s["walk_forward"][u]["static"]["sharpe"] >= s["walk_forward"][u]["walk_forward"]["sharpe"]
                           for u in h5["universes"]))}


def run() -> tuple[dict, dict]:
    px = prices()
    base_cost = META["costs"]["base_bps"] / 10_000
    cash = px["CASHX"].dropna()
    rules = S.er_rules(px)
    er_pre = {f: r["deducted"] for f, r in rules.items()}
    all_funds = S.build_funds(px, er_pre)
    funds = all_funds.dropna().loc[START:]
    curves = {n: variants(n, funds, base_cost) for n in NAMES}
    bench = curves[BENCH_NAME]["base"]
    if any(not curves[n]["base"].index.equals(bench.index) for n in NAMES):
        raise ValueError("the six curves do not share their sessions: align the series before comparing them")
    # RSST alternatives: the three stand-ins, each over the sessions from 2000 that every leg shares
    for kind in S.RSST_VERSIONS:
        alt = S.build_funds(px, er_pre, rsst=kind).dropna().loc[RSST_START:]
        for n in WITH_RSST:
            curves[n][f"rsst_{kind}"] = simulate_portfolio(n, alt, base_cost)
    matrix = np.column_stack([curves[n]["base"].pct_change().dropna().to_numpy() for n in NAMES])

    def rerun(name):
        if name == BENCH_NAME:
            return lambda m: bench
        return lambda m: simulate_portfolio(name, funds, base_cost * m)

    out = {"window": [START, bench.index[-1].strftime("%Y-%m-%d")], "strategies": {}}
    for name in NAMES:
        eq = curves[name]["base"]
        item = {"headline": headline(eq, cash), "rolling_10y": P3.rolling_summary(P3.rolling_cagr(eq, 10)),
                "rolling_20y": P3.rolling_summary(P3.rolling_cagr(eq, 20)), "stress": stress_returns(eq),
                "periods": periods(eq, bench, cash, name)}
        item["robustness"] = {v: lite(c, bench, cash, name) for v, c in curves[name].items()}
        if name != BENCH_NAME:
            item["dual_vs_spy"] = dual(item["headline"], out["strategies"][BENCH_NAME]["headline"])
            item["rolling_dual"] = {str(y): S.rolling_dual(eq, bench, y) for y in HORIZONS}
            item.update(lens(eq, bench))
        g = run_gates(eq, config=META["validation"], pbo_returns=matrix, seed=META["seed"], rerun=rerun(name))
        item["gates"] = {"passes": g["passes"], "overall_pass": g["overall_pass"], "detail": g["gates"]}
        if name in FOUR:
            item["dsr_p_n21"] = dsr(eq.pct_change().dropna(), N_SWEEP)["p_value"]
        out["strategies"][name] = item
    # the benchmark was first: its headline is there for the dual criterion of the others (SPY itself has none)
    excess = lambda n: P3.excess_returns(curves[n]["base"], cash)  # noqa: E731
    out["h3_test"] = sharpe_diff(excess(B4), excess(BENCH_NAME), seed=META["seed"])
    out["h3_rank"] = {n: out["strategies"][n]["headline"]["sharpe"] for n in META["bars"]["h3"]["rank_among"]}
    out["er_rule"] = {"rules": rules, "registered": META["costs"]["er_result"]}
    out["rsst_er_sensitivity"] = rsst_er_sensitivity(px, er_pre, cash, base_cost, bench)
    out["post_formula"] = post_formula_diagnostic(px, er_pre, cash, base_cost, bench)
    out["rsst_proxy"] = proxy_check(px)
    out["parity"] = parity()
    out["walk_forward"], wf_weights = walk_forward(funds, cash)
    out["n_trials_family"] = META["n_trials"]
    out = _plain(out)
    out["verdicts"] = verdicts(out)
    return out, {"curves": curves, "bench": bench, "wf_weights": wf_weights}


# ---- REPORT tables ---------------------------------------------------------------------------------

PCT, PCT2, SH = "{:.1%}", "{:.2%}", "{:.2f}"
LABEL = {"sharpe": "Sharpe (excess)", "cagr": "CAGR", "vol": "Vol", "max_drawdown": "Max DD"}


def _cell(k: str, v) -> str:
    return "—" if v is None else (f"{v:.2f}" if k == "sharpe" else f"{v:.2%}")


def headline_table(s: dict) -> str:
    rows = [{"Portfolio": n, "CAGR": v["headline"]["cagr"], "Vol": v["headline"]["vol"],
             "Sharpe (excess of CASHX)": v["headline"]["sharpe"], "Sharpe (no risk-free)": v["headline"]["sharpe_rf0"],
             "Max DD": v["headline"]["max_drawdown"], "End × start": v["headline"]["end_multiple"]}
            for n, v in s["strategies"].items()]
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT2, "Vol": PCT, "Sharpe (excess of CASHX)": SH, "Sharpe (no risk-free)": SH,
                                                "Max DD": PCT2, "End × start": "{:.0f}"})


def dual_table(s: dict) -> str:
    rows = [{"Portfolio": n, "CAGR gap vs SPY (pp)": v["dual_vs_spy"]["cagr_gap"] * 100,
             "Max DD gap vs SPY (pp)": v["dual_vs_spy"]["drawdown_gap"] * 100,
             "Better CAGR": "yes" if v["dual_vs_spy"]["beats_cagr"] else "no",
             "Shallower DD": "yes" if v["dual_vs_spy"]["beats_drawdown"] else "no",
             "Both": "yes" if v["dual_vs_spy"]["dual"] else "no"} for n, v in s["strategies"].items() if n != BENCH_NAME]
    return markdown_table(rows, list(rows[0]), {"CAGR gap vs SPY (pp)": "{:+.2f}", "Max DD gap vs SPY (pp)": "{:+.2f}"})


def rolling_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Window (y)": y, "Mean": v[f"rolling_{y}y"]["mean"], "Min": v[f"rolling_{y}y"]["min"],
             "5th pct": v[f"rolling_{y}y"]["p5"], "P(< 5%)": v[f"rolling_{y}y"]["p_below_5"],
             "Windows": v[f"rolling_{y}y"]["n"]} for n, v in s["strategies"].items() for y in (10, 20)]
    return markdown_table(rows, list(rows[0]), {c: PCT for c in ("Mean", "Min", "5th pct", "P(< 5%)")})


def by_entry_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Horizon (y)": int(y), "Entry dates": d["n"], "Both criteria": d["share"], "CAGR alone": d["cagr_only"],
             "Drawdown alone": d["drawdown_only"], "Neither": d["neither"], "Better CAGR": d["share_cagr"],
             "Shallower DD": d["share_drawdown"]}
            for n, v in s["strategies"].items() if n != BENCH_NAME for y, d in v["rolling_dual"].items()]
    return markdown_table(rows, list(rows[0]), {c: PCT for c in list(rows[0])[3:]})


def telltale_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Horizon (y)": int(h), "Windows": t["n_windows"], "Independent": t["independent"],
             "P(ratio > 1)": t["p_gt1"], "Median ratio": t["median"], "p10 ratio": t["p10"],
             "Excess / yr (median)": t["excess_ann_p50"]}
            for n, v in s["strategies"].items() if n != BENCH_NAME for h, t in v["telltale"].items()]
    return markdown_table(rows, list(rows[0]), {"P(ratio > 1)": PCT, "Median ratio": SH, "p10 ratio": SH, "Excess / yr (median)": PCT})


def stress_table(s: dict) -> str:
    rows = [{"Period": p, **{n: s["strategies"][n]["stress"][p] for n in NAMES}} for p in META["bars"]["stress"]]
    return markdown_table(rows, list(rows[0]), {n: "{:.0%}" for n in NAMES})


def periods_table(s: dict) -> str:
    labels = {"full": "Full window", "since_2000": "Since 2000-01-03", "since_2010": "Since 2010-01-01",
              "to_post": "To 2026-04-29 (the posts' window)", "from_peak_2000": "From the 2000-03-24 peak",
              "from_peak_2007": "From the 2007-10-09 peak"}
    rows = []
    for n, v in s["strategies"].items():
        for key, label in labels.items():
            h = v["headline"] if key == "full" else v["periods"][key]
            d = (v["dual_vs_spy"] if key == "full" else h.get("dual_vs_spy")) if n != BENCH_NAME else None
            rows.append({"Portfolio": n, "Window": label, "CAGR": h["cagr"], "Sharpe (excess)": h["sharpe"], "Max DD": h["max_drawdown"],
                         "Both vs SPY": "—" if d is None else ("yes" if d["dual"] else "no")})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe (excess)": SH, "Max DD": PCT})


def robustness_table(s: dict) -> str:
    rows = []
    for n, v in s["strategies"].items():
        for k, r in v["robustness"].items():
            d = r.get("dual_vs_spy")
            rows.append({"Portfolio": n, "Variant": k, "CAGR": r["cagr"], "Sharpe (excess)": r["sharpe"], "Max DD": r["max_drawdown"],
                         "10y 5th pct": r["rolling_10y_p5"], "Both vs SPY": "—" if d is None else ("yes" if d["dual"] else "no")})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe (excess)": SH, "Max DD": PCT, "10y 5th pct": PCT})


def gates_table(s: dict) -> str:
    names = list(next(iter(s["strategies"].values()))["gates"]["passes"])
    rows = [{"Portfolio": n, **{g: "pass" if v["gates"]["passes"][g] else "fail" for g in names},
             "Required 5": "pass" if v["gates"]["overall_pass"] else "fail"} for n, v in s["strategies"].items()]
    return markdown_table(rows, list(rows[0]))


def dsr_table(s: dict) -> str:
    rows = [{"Portfolio": n, "DSR p (n = 6, the ledger)": v["gates"]["detail"]["dsr"]["p_value_family"],
             f"DSR p (n = {N_SWEEP}, the author's sweep)": v["dsr_p_n21"]} for n, v in s["strategies"].items() if n in FOUR]
    return markdown_table(rows, list(rows[0]), {c: "{:.3f}" for c in list(rows[0])[1:]})


def verdict_table(s: dict) -> str:
    st, v, t = s["strategies"], s["verdicts"], s["h3_test"]
    sh = s["h3_rank"]
    d = st[B4]["dual_vs_spy"]
    r = st[B4]["rolling_dual"]
    wf = s["walk_forward"]
    rows = [{"Hypothesis": "H1 B4 beats SPY on CAGR and max drawdown, full window", "Measured":
             f"CAGR {d['cagr_gap'] * 100:+.2f} pp, max drawdown {d['drawdown_gap'] * 100:+.2f} pp", "Result": "pass" if v["H1"] else "fail"},
            {"Hypothesis": "H2 all four (B2, T1, B4, L1) beat SPY on both", "Measured":
             "; ".join(f"{n} {st[n]['dual_vs_spy']['cagr_gap'] * 100:+.2f} / {st[n]['dual_vs_spy']['drawdown_gap'] * 100:+.2f} pp"
                       for n in FOUR), "Result": "pass" if v["H2"] else "fail"},
            {"Hypothesis": "H3 B4 has the top Sharpe of the four and beats SPY's with p < 0.05", "Measured":
             "Sharpe " + ", ".join(f"{n} {x:.3f}" for n, x in sh.items()) + f"; B4 over SPY {t['diff']:+.3f}, p = {t['p_jkm']:.4f} "
             f"(Jobson-Korkie-Memmel), {1 - t['p_diff_pos']:.4f} (bootstrap)", "Result": "pass" if v["H3"] else "fail"},
            {"Hypothesis": "H4 B4 beats SPY on both criteria in >= 75% of entry dates at 10 and 20 years", "Measured":
             "; ".join(f"{y}y {r[y]['share']:.1%} of {r[y]['n']}" for y in ("10", "20")), "Result": "pass" if v["H4"] else "fail"},
            {"Hypothesis": "H5 static Sharpe >= walk-forward Sharpe in B4, B2 and T1", "Measured":
             "; ".join(f"{u} {wf[u]['static']['sharpe']:.3f} vs {wf[u]['walk_forward']['sharpe']:.3f}" for u in ("B4", "B2", "T1")),
             "Result": "pass" if v["H5"] else "fail"}]
    return markdown_table(rows, list(rows[0]))


def parity_table(s: dict) -> str:
    rows = []
    for version, post in PARITY_VERSIONS.items():
        for n in NAMES:
            h, within_ = s["parity"][version][n]["headline"], s["parity"][version][n]["within_tolerance"]
            rebuilt = s["strategies"][n]["periods"]["to_post"]
            for k, p in zip(KEYS, post[n]):
                if p is None:
                    continue
                rows.append({"Post": version.replace("post_", "#"), "Portfolio": n, "Metric": LABEL[k], "Post's number": _cell(k, p),
                             "Parity": _cell(k, h[k]), "Within": "yes" if within_[k] else "no", "Rebuilt (same window)": _cell(k, rebuilt[k]),
                             "Rebuilt to 2026-11-27": _cell(k, s["strategies"][n]["headline"][k])})
    return markdown_table(rows, list(rows[0]))


def delta_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Post's change (pp)": None if d["post"] is None else d["post"] * 100, "Parity yearly": d["yearly"],
             "Parity monthly": d["monthly"], "Parity change (pp)": d["delta"] * 100,
             "Rebuilt yearly": s["strategies"][n]["robustness"]["yearly_rebalance"]["max_drawdown"],
             "Rebuilt monthly": s["strategies"][n]["headline"]["max_drawdown"],
             "Rebuilt change (pp)": (s["strategies"][n]["headline"]["max_drawdown"]
                                     - s["strategies"][n]["robustness"]["yearly_rebalance"]["max_drawdown"]) * 100}
            for n, d in s["parity"]["rebalance_delta"].items()]
    return markdown_table(rows, list(rows[0]), {"Post's change (pp)": "{:+.2f}", "Parity yearly": PCT2, "Parity monthly": PCT2,
                                                "Parity change (pp)": "{:+.2f}", "Rebuilt yearly": PCT2, "Rebuilt monthly": PCT2,
                                                "Rebuilt change (pp)": "{:+.2f}"})


def proxy_table(s: dict) -> str:
    rows = [{"RSST stand-in": k, "From": v["from"], "Sessions": v["n"], "Correlation": v["corr"], "CAGR RSST": v["cagr_real"],
             "CAGR stand-in": v["cagr_sim"], "Tracking error (daily)": v["tracking_error"],
             "Tracking error (monthly)": v["tracking_error_monthly"]} for k, v in s["rsst_proxy"].items()]
    return markdown_table(rows, list(rows[0]), {"Correlation": "{:.4f}", "CAGR RSST": PCT2, "CAGR stand-in": PCT2,
                                                "Tracking error (daily)": PCT2, "Tracking error (monthly)": PCT2})


def er_table(s: dict) -> str:
    rows = [{"Fund": f, "ER (% a year)": r["er"], "Overlap from": r["overlap_from"], "Correlation": r["corr"],
             "CAGR gap (sim − fund)": r["cagr_gap"], "Identical": "yes" if r["identical"] else "no",
             "Paid before launch (% a year)": r["deducted"]} for f, r in s["er_rule"]["rules"].items()]
    return markdown_table(rows, list(rows[0]), {"ER (% a year)": "{:.2f}", "Correlation": "{:.4f}", "CAGR gap (sim − fund)": PCT2,
                                                "Paid before launch (% a year)": "{:.2f}"})


def rsst_er_table(s: dict) -> str:
    d = s["rsst_er_sensitivity"]
    rows = [{"Portfolio": n, "Sharpe, stand-in pays 0.99%": s["strategies"][n]["headline"]["sharpe"],
             f"Sharpe, stand-in pays {d['rsst_er']:.2f}%": d["sharpe"][n]} for n in FOUR]
    rows.append({"Portfolio": "B4 beats SPY on both, 10 / 20 years", "Sharpe, stand-in pays 0.99%":
                 " / ".join(f"{s['strategies'][B4]['rolling_dual'][y]['share']:.1%}" for y in ("10", "20")),
                 f"Sharpe, stand-in pays {d['rsst_er']:.2f}%": " / ".join(f"{d['b4_shares'][y]:.1%}" for y in ("10", "20"))})
    return markdown_table(rows, list(rows[0]), {c: "{:.3f}" for c in list(rows[0])[1:]})


def post_formula_table(s: dict) -> str:
    reg, d = s["strategies"], s["post_formula"]
    rows = [{"Portfolio": n, "Variant": v, "CAGR": r["cagr"], "Max DD": r["max_drawdown"], "Sharpe (excess)": r["sharpe"]}
            for n in WITH_RSST for v, r in (("dbmf70_kmlm30, registered (no spread)", reg[n]["robustness"]["rsst_dbmf70_kmlm30"]),
                                           ("with the post's 2% spread", d["portfolios"][n]))]
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT2, "Max DD": PCT2, "Sharpe (excess)": "{:.3f}"})


def walk_forward_table(s: dict) -> str:
    rows = []
    for u, w in s["walk_forward"].items():
        rows.append({"Universe": u, "Out-of-sample": f"{w['from']} to {w['to']}", "Re-optimisations": w["n_reoptimizations"],
                     "CAGR static": w["static"]["cagr"], "CAGR walk-forward": w["walk_forward"]["cagr"],
                     "Max DD static": w["static"]["max_drawdown"], "Max DD walk-forward": w["walk_forward"]["max_drawdown"],
                     "Sharpe static": w["static"]["sharpe"], "Sharpe walk-forward": w["walk_forward"]["sharpe"],
                     "Sharpe no-rf static": w["static"]["sharpe_rf0"], "Sharpe no-rf walk-forward": w["walk_forward"]["sharpe_rf0"]})
    return markdown_table(rows, list(rows[0]), {"CAGR static": PCT2, "CAGR walk-forward": PCT2, "Max DD static": PCT2,
                                                "Max DD walk-forward": PCT2, "Sharpe static": "{:.3f}", "Sharpe walk-forward": "{:.3f}",
                                                "Sharpe no-rf static": "{:.3f}", "Sharpe no-rf walk-forward": "{:.3f}"})


def weights_table(s: dict) -> str:
    rows = []
    for u, w in s["walk_forward"].items():
        for f, (lo, hi) in w["weight_range"].items():
            rows.append({"Universe": u, "Fund": f, "Static weight": S.WEIGHTS[u][f], "Walk-forward min": lo, "Walk-forward max": hi,
                         "Range (pp)": (hi - lo) * 100})
    return markdown_table(rows, list(rows[0]), {"Static weight": PCT, "Walk-forward min": "{:.1%}", "Walk-forward max": "{:.1%}",
                                                "Range (pp)": "{:.0f}"})


TABLES = (headline_table, dual_table, rolling_table, by_entry_table, telltale_table, stress_table, periods_table, robustness_table,
          gates_table, dsr_table, verdict_table, parity_table, delta_table, proxy_table, er_table, rsst_er_table, post_formula_table, walk_forward_table,
          weights_table)


# ---- figures ---------------------------------------------------------------------------------------

def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    curves, bench = extra["curves"], extra["bench"]
    sub = "Rebuilt: fund series spliced onto simulations, explicit expense ratios, monthly rebalancing, 5 bps a side"
    eq = pd.DataFrame({n: curves[n]["base"] for n in NAMES})
    charts.save(charts.line(eq / eq.iloc[0], title="Growth of 1, 1987-2026", log=True, benchmark=BENCH_NAME,
                            y_title="growth of 1 (log)", x_title="date", subtitle=sub), ASSETS / "fig01-equity.png")
    charts.save(charts.line(eq / eq.cummax() - 1, title="Drawdown from the previous peak", percent=True, benchmark=BENCH_NAME,
                            y_title="drawdown", x_title="date", subtitle=sub), ASSETS / "fig02-drawdowns.png")
    pts = pd.DataFrame({"name": list(NAMES), "cagr": [s["strategies"][n]["headline"]["cagr"] * 100 for n in NAMES],
                        "depth": [-s["strategies"][n]["headline"]["max_drawdown"] * 100 for n in NAMES]})
    fig = charts.scatter(pts, x="depth", y="cagr", label="name", title="CAGR against maximum drawdown, full window",
                         subtitle="Up and to the left of SPY's dashed lines beats it on both criteria",
                         x_title="maximum drawdown (%, deeper to the right)", y_title="CAGR (%)")
    spy = pts.iloc[0]
    fig.add_hline(y=spy["cagr"], line_dash="dash", line_color="#444444")
    fig.add_vline(x=spy["depth"], line_dash="dash", line_color="#444444")
    charts.save(fig, ASSETS / "fig03-cagr-vs-drawdown.png")
    roll = pd.DataFrame({n: P3.rolling_cagr(curves[n]["base"], 10) for n in NAMES})
    charts.save(charts.line(roll, title="Rolling 10-year CAGR by entry date", percent=True, benchmark=BENCH_NAME,
                            y_title="annualised return of the next 10 years", x_title="entry date", subtitle=sub),
                ASSETS / "fig04-rolling-10y-cagr.png")
    g = S.dual_gaps(curves[B4]["base"], bench, 10)
    gaps = pd.DataFrame({"CAGR gap (B4 − SPY)": g["cagr_gap"], "Max drawdown gap (B4 − SPY; above 0 is shallower)": g["drawdown_gap"]})
    fig = charts.line(gaps, title="B4 against SPY by entry date, 10-year windows", percent=True, dashes=True,
                      y_title="gap over the next 10 years", x_title="entry date",
                      subtitle="Above zero on both lines at once is a win on both criteria")
    fig.add_hline(y=0, line_color="#444444", line_width=1)
    charts.save(fig, ASSETS / "fig05-dual-by-entry.png")
    w = extra["wf_weights"][B4]
    charts.save(charts.line(w, title="Walk-forward weights in the B4 universe", percent=True, dashes=True,
                            y_title="weight chosen by the 5-year Sharpe maximisation", x_title="re-optimisation date",
                            subtitle="Monthly re-optimisation; the static weights are 25% each"), ASSETS / "fig06-walk-forward-weights.png")


def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer, np.floating)):
        return o.item()
    if isinstance(o, datetime.date):               # dates of meta.yaml
        return o.isoformat()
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
