"""Study static-leverage/003: 10,626 static mixes of RSST, GDE, ZROZ, AVUV and SPMO, premium haircuts, overfitting, 944 dynamic rules, the SPY-relative lens.

`uv run python studies/static-leverage/003-return-stacking-10626-mixes/src/run.py` writes results/ and assets/ and prints the REPORT tables.
Bars, gates, dates and the family come from meta.yaml, written before the first run. Two versions of the portfolios: *parity*
(the post's window to 2026-09-30, no trade cost, the post's conventions) and *rebuilt* (fund series spliced onto simulated ones,
explicit expense ratios, 5 bps a side, to the last common session), the base. The grids are swept by the vectorised engine of
`sweep.py` (proved equal to the simulator in the tests); the named mixes and the dynamic rules go through the simulator.
"""

from __future__ import annotations

import datetime
import importlib.util
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402
import dynamic as DY  # noqa: E402
import relative as REL  # noqa: E402
import sweep as SW  # noqa: E402

from oq_data import store
from oq_tools.core import sim
from oq_tools.core.backtest import load_prices
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.bootstrap import sharpe_diff, stationary_indices
from oq_tools.validation.gates import REQUIRED, run_gates
from oq_tools.validation.pbo import pbo
from oq_tools.validation.permutation import block_permutation

S5 = C.load_005()
P3 = S5.load_003()
META, STUDY = C.META, C.STUDY
RESULTS, ASSETS_DIR = STUDY / "results", STUDY / "assets"


def _load_run_005():
    """The headline, dual criterion and rolling helpers of study static-leverage/002's run, loaded from its file (not copied)."""
    spec = importlib.util.spec_from_file_location("run_005", STUDY.parents[1] / "static-leverage/002-beat-spy-static-stacks" / "src" / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


R5 = _load_run_005()
NAMES, BENCH = C.NAMES, "SPY"
GATED = ("ZMIX", "ZAV", "NOB", "EVEN", "HALF", "REL", "SPY")
TICKERS = META["datasets"]["tickers"]
BARS = META["bars"]
HORIZON = BARS["rolling_windows_years"][0]
HS = tuple(BARS["relative_horizons"])
WS = tuple(BARS["relative_weights"])
CHUNK = BARS["chunk"]
SEED = META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["costs"]["tax_rate"]
LEVELS = (1.0, 0.5, 0.0)
OOS_START = str(BARS["h7"]["oos_start"])
PARITY_END = str(META["parity"]["window"][1])
NAMED_NO_SPY = tuple(n for n in NAMES if n != BENCH)
PBO_MAX = 0.5                                   # the gate's own default (oq_tools.validation.gates.DEFAULTS)
SINGLES = ("RSST100", "GDE100", "AVUV100", "SPMO100", "ZROZ100")

# What the post printed (CAGR, Sharpe over T-bills with monthly returns, max drawdown from daily closes, worst 10-year CAGR, share of
# rolling 10-year windows that beat SPY). Window 1999-12-31 to 2026-09-30, monthly, no cost, no tax. The post's table has its
# columns shifted; this is the reading the post's text confirms.
POST19 = {
    "steps12": {"SPY": (0.083, 0.48, -0.551, -0.018, None), "ZMIX": (0.125, 0.75, -0.315, 0.088, None), "ZAV": (0.126, 0.76, -0.349, 0.086, None),
                "NOB": (0.135, 0.71, -0.471, 0.072, 0.985), "EVEN": (0.136, 0.73, -0.465, 0.066, None), "HALF": (0.142, 0.73, -0.464, 0.073, None),
                "RSST100": (0.121, 0.59, -0.470, 0.041, None), "GDE100": (0.155, 0.71, -0.527, 0.092, None), "AVUV100": (0.113, 0.54, -0.619, 0.051, None),
                "SPMO100": (0.090, 0.48, -0.619, -0.053, None), "ZROZ100": (0.047, 0.23, -0.651, -0.061, None)},
    "share_dual": 0.955, "top_cagr": ("GDE100", 0.155), "gold_cagr": 0.104,
    "step3": {"ZMIX": (0.125, 0.101, -0.323), "ZAV": (0.126, 0.103, -0.359), "NOB": (0.135, 0.112, -0.483), "EVEN": (0.136, 0.113, -0.474),
              "HALF": (0.142, 0.115, -0.471)},
    "step3_zero_range": (0.078, 0.090),
    # step 4: CAGR, CAGR at half premium, Sharpe, max drawdown, calendar 2022, CAGR since 2022
    "step4": {"ZMIX": (0.125, 0.101, 0.75, -0.315, -0.197, 0.107), "ZMIX_2XZROZ": (0.129, 0.101, 0.67, -0.336, -0.294, 0.042),
              "ZMIX_TMF": (0.122, 0.094, 0.66, -0.352, -0.313, 0.041), "TMF13": (0.133, 0.105, 0.73, -0.372, -0.228, 0.120)},
    "alone": {"ZROZ": 0.047, "ZROZ2X": 0.007, "TMF": -0.001},
    # step 5: CAGR, CAGR at half premium, max drawdown, P(drawdown worse than SPY's) at half premium
    "step5": {"ZAV": (0.126, 0.103, -0.349, 0.01), "ZMIX": (0.125, 0.101, -0.315, 0.02), "EVEN": (0.136, 0.113, -0.465, 0.16),
              "HALF": (0.142, 0.115, -0.464, 0.18), "NOB": (0.135, 0.112, -0.471, 0.18), "R40G60": (0.146, 0.116, -0.476, 0.23),
              "NOB_SSO": (0.133, 0.112, -0.527, 0.45), "R30G60S10": (0.144, 0.117, -0.516, 0.50), "R10G90": (0.153, 0.118, -0.513, 0.53)},
    "step6": {"mixes_10626": 0.92, "mixes_1771_no_zroz": 0.80, "mixes_231_bonds": 0.65},
    # step 7: out of sample 2005-12 to 2026-09: CAGR, Sharpe, max drawdown, CAGR after tax
    "step7": {"C1": (0.091, 0.46, -0.39, 0.074), "NOB": (0.152, 0.80, -0.47, 0.144), "C2": (0.100, 0.64, -0.25, 0.085),
              "ZMIX": (0.136, 0.83, -0.32, 0.126), "SPY": (0.112, 0.67, -0.55, 0.112)},
    "step7_pbo": {"C1": 0.58, "C2": 0.83}, "step7_wins": 2,
    # step 8: final wealth over SPY (weighted over 3/5/10/15/20 years), share of windows ahead, worst point below SPY (daily closes),
    # longest stretch behind SPY in 10-year windows (months), final wealth at half premium, worst point at half premium
    "step8": {"ZAV": (1.65, 0.90, -0.25, 120, 1.21, -0.40), "NOB": (1.75, 0.97, -0.17, 115, 1.28, -0.29), "HALF": (2.02, 0.97, -0.23, 116, 1.39, -0.36),
              "ZUPRO": (1.84, 0.98, -0.18, 36, 1.37, -0.23), "REL": (2.01, 0.99, -0.15, 40, 1.46, -0.20), "R40G50U10": (2.16, 0.99, -0.17, 58, 1.52, -0.24)},
    "search_53130": {"uncapped": (2.53, -0.37), "cap_18": "R40G50U10", "cap_15": "REL"},
    "price": {"ZUPRO": (0.128, -0.45, 0.07), "REL": (0.139, -0.56, 0.76)},
    "comments": {"C32": (0.115, -0.58, 0.55), "decades_spy_half_rel_2000_2019": (0.061, 0.111, 0.107), "no_trend_1972_1999": {"SPY": (0.140, -0.43),
                 "40SPY/35GDE/25ZROZ": (0.139, -0.34), "50SPY/50GDE": (0.142, -0.42)}},
}
KEYS = ("cagr", "sharpe_post", "max_drawdown")


def prices() -> pd.DataFrame:
    return load_prices(TICKERS)


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


# ---- curves ----------------------------------------------------------------------------------------

def simulate_weights(weights: dict, funds: pd.DataFrame, cost: float, *, freq: str = "M", d1: bool = False) -> pd.Series:
    """Equity of target weights restored at the close of the last session of each `freq` period ("Y", "M", "D"), `d1` one session
    later, `cost` per side on the traded value. `funds` is already on its common sessions."""
    px = funds[list(weights)]
    w = pd.DataFrame(weights, px.index)
    schedule = P3.period_ends(px.index, freq)
    if d1:
        schedule = P3.next_session(px.index, schedule)
    return sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, initial=R5.INITIAL).gross.equity


def curve(name: str, funds: pd.DataFrame, cost: float, **kw) -> pd.Series:
    if name == BENCH:
        return R5.equity(funds["SPY"].pct_change())
    return simulate_weights(C.WEIGHTS[name], funds, cost, **kw)


def variants(name: str, funds: pd.DataFrame, base_cost: float) -> dict:
    """The base curve and the robustness variants of one portfolio (the benchmark is buy-and-hold: only its base)."""
    if name == BENCH:
        return {"base": curve(name, funds, base_cost)}
    out = {"base": curve(name, funds, base_cost), "no_cost": curve(name, funds, 0.0)}
    out.update({f"cost_{m}x": curve(name, funds, base_cost * m) for m in META["costs"]["stress"]})
    out.update({"d_plus_1": curve(name, funds, base_cost, d1=True), "yearly_rebalance": curve(name, funds, base_cost, freq="Y"),
                "daily_rebalance": curve(name, funds, base_cost, freq="D")})
    return out


def stress_returns(eq: pd.Series) -> dict:
    """Total return of each registered stress period; one that starts on January 1 is measured from the previous close, the
    others from the close of their first day. None when the curve starts later."""
    out = {}
    for name, (a, b) in BARS["stress"].items():
        a, b = pd.Timestamp(str(a)), pd.Timestamp(str(b))
        before = eq.loc[:a - pd.Timedelta(days=1) if (a.month, a.day) == (1, 1) else a]
        out[name] = None if before.empty or eq.index[0] > a else float(eq.loc[:b].iloc[-1] / before.iloc[-1] - 1)
    return out


def monthly_arrays(eqm: np.ndarray, spym: np.ndarray, cashm: np.ndarray, dates: pd.DatetimeIndex) -> dict:
    """The post's statistics from the equity of N mixes (N x (M + 1)) on the base day and at each month end: the Sharpe of the monthly
    returns in excess of T-bills (annualised by the square root of 12), the worst CAGR of 10 years and the share of windows of 10 years
    (every month-end entry) in which the mix beats SPY, and the CAGR since 2022-01-01."""
    ex = eqm[:, 1:] / eqm[:, :-1] - 1 - (cashm[1:] / cashm[:-1] - 1)
    w = 12 * HORIZON
    c10 = (eqm[:, w:] / eqm[:, :-w]) ** (1 / HORIZON) - 1
    s10 = (spym[w:] / spym[:-w]) ** (1 / HORIZON) - 1
    j0 = int(np.flatnonzero(dates <= pd.Timestamp("2021-12-31"))[-1])
    years = (dates[-1] - dates[j0]).days / 365.25
    return {"sharpe_post": ex.mean(1) / ex.std(1, ddof=1) * np.sqrt(12), "worst_10y": c10.min(1), "beat_10y": (c10 > s10).mean(1),
            "cagr_since_2022": (eqm[:, -1] / eqm[:, j0]) ** (1 / years) - 1}


class Frame:
    """A window of fund series with what every curve of it shares: the month-end positions, SPY, T-bills and the benchmark curve."""

    def __init__(self, funds: pd.DataFrame):
        self.funds = funds
        self.pos = np.unique(np.r_[0, SW.month_ends(funds.index)])
        self.dates = funds.index[self.pos]
        self.cash = funds["TBILL"]
        self.spy = curve(BENCH, funds, 0.0)
        self.spym = self.spy.to_numpy()[self.pos]
        self.cashm = self.cash.to_numpy()[self.pos]
        self.bench_head = R5.headline(self.spy, self.cash)

    def monthly(self, eq: pd.Series) -> np.ndarray:
        return eq.to_numpy()[self.pos]

    def post(self, eq: pd.Series) -> dict:
        m = monthly_arrays(self.monthly(eq)[None], self.spym, self.cashm, self.dates)
        return {k: float(v[0]) for k, v in m.items()}

    def head(self, eq: pd.Series, name: str | None = None) -> dict:
        h = R5.headline(eq, self.cash)
        h["calmar"] = h["cagr"] / abs(h["max_drawdown"]) if h["max_drawdown"] else None
        h.update(self.post(eq))
        return h


def lens(eq: pd.Series, bench: pd.Series) -> dict:
    warm = BARS["warmup"]
    return {"relative": relative_summary(relative_equity(eq, bench), warmup=warm), "telltale": telltale(windows(eq, bench, HORIZON, warmup=warm), HORIZON)}


def periods(fr: Frame, eq: pd.Series, name: str) -> dict:
    """The registered sub-periods; against SPY on the same sessions the dual criterion of each."""
    out = {}
    for key, (a, b) in BARS["sub_periods"].items():
        a = pd.Timestamp(str(a))
        first = eq.loc[:a].index[-1] if eq.index[0] < a else eq.index[0]
        sl = slice(first, None if b is None else str(b))
        e, bm = eq.loc[sl], fr.spy.loc[sl]
        out[key] = R5.headline(e, fr.cash)
        if name != BENCH:
            out[key]["dual_vs_spy"] = R5.dual(out[key], R5.headline(bm, fr.cash))
    return out


# ---- the grids -------------------------------------------------------------------------------------

def grid_sweep(fr: Frame, cols: tuple, cost: float) -> tuple[np.ndarray, dict]:
    """The grid over `cols` swept on the frame: the weights (N x k) and the running arrays of `sweep.sweep`."""
    f = fr.funds
    rf = np.r_[0.0, fr.cash.pct_change().to_numpy()[1:]]
    W = SW.grid(len(cols))
    return W, SW.sweep(W, f[list(cols)].to_numpy(), SW.month_ends(f.index), rf, cost, CHUNK)


def grid_stats(fr: Frame, res: dict) -> dict:
    """Per mix: CAGR, maximum drawdown, Sharpe (program and post), worst 10-year CAGR, share of 10-year windows beating SPY, CAGR since 2022."""
    out = SW.stats_at(res, fr.dates)
    out.update(monthly_arrays(res["eq"], fr.spym, fr.cashm, fr.dates))
    return out


def dual_mask(st: dict, bench: dict) -> np.ndarray:
    return (st["cagr"] > bench["cagr"]) & (st["max_drawdown"] > bench["max_drawdown"])


def weights_of(row: np.ndarray, cols: tuple) -> dict:
    return {c: float(w) for c, w in zip(cols, row) if w > 0}


def top(W: np.ndarray, cols: tuple, st: dict, key: str, n: int = 10) -> list:
    order = np.argsort(-np.nan_to_num(st[key], nan=-np.inf), kind="stable")[:n]
    return [{"weights": weights_of(W[i], cols), "cagr": float(st["cagr"][i]), "max_drawdown": float(st["max_drawdown"][i]), "sharpe": float(st["sharpe"][i])}
            for i in order]


def sweep_summary(fr: Frame, cols: tuple, W: np.ndarray, st: dict, bench: dict) -> dict:
    """What the post reports of its 10,626: the share that beats SPY on both criteria, the top mixes, and the shares by ZROZ weight."""
    both = dual_mask(st, bench)
    z = cols.index("ZROZ")
    bands = {"0%": W[:, z] < 1e-9, "5-15%": (W[:, z] > 1e-9) & (W[:, z] <= 0.15 + 1e-9), "20-30%": (W[:, z] > 0.15 + 1e-9) & (W[:, z] <= 0.30 + 1e-9),
             "35-50%": (W[:, z] > 0.30 + 1e-9) & (W[:, z] <= 0.50 + 1e-9), "55-100%": W[:, z] > 0.50 + 1e-9}
    q = lambda x: {str(p): float(np.quantile(x, p)) for p in (0.05, 0.5, 0.95)}  # noqa: E731
    return {"n": int(len(W)), "share_dual": float(both.mean()), "share_cagr": float((st["cagr"] > bench["cagr"]).mean()),
            "share_drawdown": float((st["max_drawdown"] > bench["max_drawdown"]).mean()),
            "cagr": q(st["cagr"]), "max_drawdown": q(st["max_drawdown"]), "sharpe": q(st["sharpe"]),
            "top_cagr": top(W, cols, st, "cagr"), "top_sharpe": top(W, cols, st, "sharpe"), "top_sharpe_post": top(W, cols, st, "sharpe_post"),
            "by_zroz": {b: {"n": int(m.sum()), "share_dual": float(both[m].mean()) if m.any() else None,
                            "cagr_median": float(np.median(st["cagr"][m])) if m.any() else None,
                            "max_drawdown_median": float(np.median(st["max_drawdown"][m])) if m.any() else None} for b, m in bands.items()}}


def excess_matrix(res: dict, fr: Frame) -> np.ndarray:
    """Monthly returns in excess of T-bills of every mix, T x N (the matrix of the PBO)."""
    r = res["eq"][:, 1:] / res["eq"][:, :-1] - 1 - (fr.cashm[1:] / fr.cashm[:-1] - 1)
    return np.ascontiguousarray(r.T)


def pbo_summary(rets: np.ndarray, n_blocks: int) -> dict:
    p = pbo(rets, n_blocks)
    return {"pbo": p["pbo"], "n_blocks": p["n_blocks"], "n_combinations": p["n_combinations"], "n_configs": int(rets.shape[1]), "months": int(rets.shape[0]),
            "median_logit": float(np.median(p["logits"]))}


# ---- bootstrap of the drawdown ---------------------------------------------------------------------

def drawdown_bootstrap(rets: dict, spy: np.ndarray, paths: int, mean_block: int, seed: int, chunk: int = 500) -> dict:
    """Stationary-bootstrap paths of the daily returns (the same indices for every curve and SPY): the chance that a curve's maximum
    drawdown in a path is worse than SPY's in the same path, and the median and the 5th percentile of its maximum drawdown."""
    rng = np.random.default_rng(seed)
    n = len(spy)
    idx = np.stack([stationary_indices(n, n, mean_block, rng) for _ in range(paths)])

    def mdd(r: np.ndarray) -> np.ndarray:
        out = np.empty(paths)
        for a in range(0, paths, chunk):
            eq = np.cumprod(1 + r[idx[a:a + chunk]], axis=1)
            out[a:a + chunk] = (eq / np.maximum(np.maximum.accumulate(eq, axis=1), 1.0) - 1).min(1)
        return out

    base = mdd(spy)
    out = {BENCH: {"p_worse": 0.0, "median_max_drawdown": float(np.median(base)), "p5_max_drawdown": float(np.quantile(base, 0.05))}}
    for name, r in rets.items():
        m = mdd(r)
        out[name] = {"p_worse": float((m < base).mean()), "median_max_drawdown": float(np.median(m)), "p5_max_drawdown": float(np.quantile(m, 0.05))}
    return out


def daily_returns(eq: pd.Series) -> np.ndarray:
    return eq.pct_change().dropna().to_numpy()


# ---- the SPY-relative lens -------------------------------------------------------------------------

def relative_named(fr: Frame, curves: dict) -> dict:
    """The lens for the named mixes: final wealth over SPY, share of windows ahead, the worst point on month ends and on daily closes, and
    the longest stretch behind SPY in windows of 10 years (month ends)."""
    names = [n for n in curves if n != BENCH]
    eqm = np.stack([fr.monthly(curves[n]) for n in names])
    R = REL.relative_levels(eqm, fr.spym)
    ew, wp = REL.ending_wealth(R, HS, WS), REL.worst_point(R, HS)
    spy = fr.spy.to_numpy()
    return {n: {"wealth": float(ew["wealth"][i]), "share_ahead": float(ew["share"][i]), "by_horizon": [float(x) for x in ew["by_horizon"][i]],
                "worst_point_monthly": float(wp[i]), "worst_point_daily": REL.worst_point_daily(curves[n].to_numpy(), spy, fr.pos, HS),
                "longest_stretch_10y": REL.longest_stretch(R[i], HORIZON)} for i, n in enumerate(names)}


def relative_search(fr: Frame, cols: tuple, cost: float, chunk: int = 8000) -> tuple[dict, tuple]:
    """The search over a grid: final wealth over SPY and worst point of every mix (month ends); the argmax without a cap and under the
    caps of the registration, and the top ten. Returns that summary and the arrays (weights, wealth, worst point) of every mix."""
    f = fr.funds[list(cols)].to_numpy()
    ends = SW.month_ends(fr.funds.index)
    rf = np.r_[0.0, fr.cash.pct_change().to_numpy()[1:]]
    W = SW.grid(len(cols))
    wealth, share, worst = np.empty(len(W)), np.empty(len(W)), np.empty(len(W))
    for a in range(0, len(W), chunk):
        res = SW.sweep(W[a:a + chunk], f, ends, rf, cost, CHUNK)
        R = REL.relative_levels(res["eq"], fr.spym)
        ew = REL.ending_wealth(R, HS, WS)
        wealth[a:a + len(R)], share[a:a + len(R)], worst[a:a + len(R)] = ew["wealth"], ew["share"], REL.worst_point(R, HS)
    row = lambda i: {"weights": weights_of(W[i], cols), "wealth": float(wealth[i]), "share_ahead": float(share[i]), "worst_point": float(worst[i])}  # noqa: E731
    out = {"n": int(len(W)), "argmax": {"none": row(REL.argmax_under(wealth, worst, None))}}
    for cap in BARS["relative_caps"]:
        out["argmax"][str(cap)] = row(REL.argmax_under(wealth, worst, cap))
    out["top10"] = [row(i) for i in np.argsort(-wealth, kind="stable")[:10]]
    out["share_worst_above"] = {str(cap): float((worst >= cap).mean()) for cap in BARS["relative_caps"]}
    return out, (W, wealth, worst)


# ---- the dynamic rules -----------------------------------------------------------------------------

def track_head(g: pd.Series, n: pd.Series, cash: pd.Series) -> dict:
    """A walk-forward track: the headline before and after the 15% tax (the curve `net` of the simulator pays it on the first session of the next year)."""
    gh, nh = R5.headline(g, cash), R5.headline(n, cash)
    for h, s in ((gh, g), (nh, n)):                      # the post's Sharpe: monthly returns in excess of T-bills, annualised by the square root of 12
        pos = np.unique(np.r_[0, SW.month_ends(s.index)])
        eq, cm = s.to_numpy()[pos], cash.reindex(s.index).to_numpy()[pos]
        ex = eq[1:] / eq[:-1] - cm[1:] / cm[:-1]
        h["sharpe_post"] = float(ex.mean() / ex.std(ddof=1) * np.sqrt(12))
    return {"gross": gh, "net": nh, "cagr_after_tax": nh["cagr"], "sharpe_after_tax": nh["sharpe"]}


def sub_blocks(track: pd.Series, ref: pd.Series, cash: pd.Series, kind: str, n_blocks: int = 8) -> dict:
    """The out-of-sample months in `n_blocks` equal blocks; a win is a higher CAGR (c1) or Sharpe (c2) than the reference's in the block."""
    pos = np.unique(np.r_[0, SW.month_ends(track.index)])
    m = lambda s: s.to_numpy()[pos]  # noqa: E731
    cm = cash.reindex(track.index).to_numpy()[pos]
    rt, rr = m(track)[1:] / m(track)[:-1] - 1, m(ref)[1:] / m(ref)[:-1] - 1
    rc = cm[1:] / cm[:-1] - 1
    wins, rows = 0, []
    for ix in np.array_split(np.arange(len(rt)), n_blocks):
        def score(r):
            if kind == "c1":
                return float(np.prod(1 + r[ix]) ** (12 / len(ix)) - 1)
            ex = r[ix] - rc[ix]
            return float(ex.mean() / ex.std(ddof=1) * np.sqrt(12))
        a, b = score(rt), score(rr)
        wins += a > b
        rows.append({"track": a, "reference": b, "win": bool(a > b)})
    return {"wins": int(wins), "blocks": rows}


def dynamic_run(fr: Frame, grid_W: np.ndarray, grid_res: dict, t0: float) -> tuple[dict, dict]:
    """Step 7: the rebuilt rules, their in-sample statistics at each December, the walk-forward tracks C1 and C2 (dynamic and over the 10,626
    fixed mixes), the references, the gates, the PBO of the rules, the families and the permutation test of the strongest rule."""
    funds, idx = fr.funds, fr.funds.index
    px6 = funds[list(DY.ASSETS)]
    ctx = DY.Context(funds[[*DY.ASSETS, "SPY"]])
    dec = ctx.month_last
    rules = [c for c in DY.grid() if not c.legacy]
    trade_pos = dec + 1
    keep = trade_pos < len(idx)
    year, is_dec = idx.year[dec], idx.month[dec] == 12
    dd_pos = dec[is_dec & (year >= 2005) & (year <= 2025)]                      # the decisions of every December from 2005 to 2025
    years = idx.year[dd_pos]
    oos_first = idx[dd_pos[0] + 1]
    first_trade = idx[trade_pos[keep][0]]
    cidx = idx[idx.get_loc(first_trade):]
    rf = fr.cash.reindex(cidx).pct_change().to_numpy()
    at = cidx.get_indexer(idx[dd_pos])
    o = cidx.get_loc(oos_first)
    mpos = np.unique(np.r_[0, SW.month_ends(cidx)])
    spy_c = fr.spy.reindex(cidx).to_numpy()
    spy_is = DY.cum_stats(spy_c, rf, cidx, at)
    spy_oos = DY.cum_stats(spy_c[o:], rf[o:], cidx[o:], [len(cidx) - o - 1])[0]
    spy_full = DY.cum_stats(spy_c, rf, cidx, [len(cidx) - 1])[0]
    t = tick("dynamic: context ready", t0)

    def frame_of(Wr: np.ndarray, ok: np.ndarray) -> pd.DataFrame:
        return pd.DataFrame(Wr[ok], idx[trade_pos[ok]], list(DY.ASSETS))

    def simulate(Wr: np.ndarray, ok: np.ndarray, cost: float, tax: float = 0.0):
        f = frame_of(Wr, ok)
        return sim.simulate(f, px6, px6, exec="close", cost=cost, min_change=0.0, tax_rate=tax, schedule=f.index, start=f.index[0], initial=1.0)

    W = np.empty((len(rules), len(dec), len(DY.ASSETS)))
    n_fb = np.empty(len(rules), dtype=int)
    is_stats = np.empty((len(rules), len(dd_pos), 3))
    full = np.empty((len(rules), 3))
    oos = np.empty((len(rules), 3))
    monthly = np.empty((len(rules), len(mpos)))
    for i, c in enumerate(rules):
        raw = DY.target_weights(c, ctx, dec)
        n_fb[i] = int(np.isnan(raw).any(1).sum())
        W[i] = DY.fallback(c, raw)
        eq = simulate(W[i], keep, COST).gross.equity.to_numpy()
        is_stats[i] = DY.cum_stats(eq, rf, cidx, at)
        full[i] = DY.cum_stats(eq, rf, cidx, [len(eq) - 1])[0]
        oos[i] = DY.cum_stats(eq[o:], rf[o:], cidx[o:], [len(eq) - o - 1])[0]
        monthly[i] = eq[mpos]
        if i in (19, 199):
            t = tick(f"dynamic: {i + 1} of {len(rules)} rules simulated", t0)
    t = tick("dynamic: all rules simulated", t0)
    cashm = fr.cash.reindex(cidx).to_numpy()[mpos]
    ex_rules = (monthly[:, 1:] / monthly[:, :-1] - 1 - (cashm[1:] / cashm[:-1] - 1)).T
    pbo10, pbo16 = pbo_summary(np.ascontiguousarray(ex_rules), 10), pbo_summary(np.ascontiguousarray(ex_rules), 16)

    # the walk-forward: dynamic (the 938 rules) and static (the 10,626 fixed mixes, in-sample statistics from the grid sweep)
    nob, zmix = DY.vec("NOB"), DY.vec("ZMIX")
    grid6 = np.c_[grid_W, np.zeros(len(grid_W))]
    st_is = np.empty((len(grid_W), len(dd_pos), 3))
    for k, d in enumerate(dd_pos):
        s = SW.stats_at(grid_res, fr.dates, int(fr.dates.get_loc(idx[d])))
        st_is[:, k] = np.stack([s["cagr"], s["max_drawdown"], s["sharpe"]], axis=1)
    spy_is_base = DY.cum_stats(fr.spy.to_numpy(), fr.cash.pct_change().to_numpy(), idx, dd_pos)
    static_W = np.broadcast_to(grid6[:, None, :], (len(grid_W), len(dec), 6))
    sources = {"dynamic": (is_stats, W, spy_is), "static": (st_is, static_W, spy_is_base)}
    choices, stitched = {}, {}
    for kind in ("c1", "c2"):
        for src, (stats_arr, Wsrc, spy_stat) in sources.items():
            ch = DY.choose(stats_arr, spy_stat[:, 1], kind)
            choices[(src, kind)] = ch
            stitched[(src, kind)] = DY.stitch(ch, years, Wsrc, nob if kind == "c1" else zmix, year, is_dec)
    ok = keep & ~np.isnan(stitched[("dynamic", "c1")]).any(1)                      # decisions from December 2005 with a day after them
    assert idx[trade_pos[ok][0]] == oos_first
    refs = {"NOB": np.tile(nob, (len(dec), 1)), "ZMIX": np.tile(zmix, (len(dec), 1))}
    oos_cash = fr.cash.loc[oos_first:]
    spy_oos_eq = R5.equity(fr.funds["SPY"].loc[oos_first:].pct_change())
    tracks, curves = {}, {}
    entries = {"C1": ("dynamic", "c1"), "C2": ("dynamic", "c2"), "C1_static": ("static", "c1"), "C2_static": ("static", "c2")}
    for name, key in entries.items():
        r = simulate(stitched[key], ok, COST, TAX)
        curves[name] = r
    for name, Wr in refs.items():
        curves[name] = simulate(Wr, ok, COST, TAX)
    curves["SPY"] = NS(gross=NS(equity=spy_oos_eq), net=NS(equity=spy_oos_eq))        # buy and hold: nothing is sold, no tax is paid
    for name, r in curves.items():
        tracks[name] = track_head(r.gross.equity, r.net.equity, oos_cash)
        if name != "SPY":
            tracks[name]["after_cost"] = {}
            for m in META["costs"]["stress"]:
                rm = simulate(stitched[entries[name]] if name in entries else refs[name], ok, COST * m, TAX)
                tracks[name]["after_cost"][f"cost_{m}x"] = track_head(rm.gross.equity, rm.net.equity, oos_cash)
    t = tick("dynamic: tracks simulated", t0)
    ref_of = {"C1": "NOB", "C2": "ZMIX", "C1_static": "NOB", "C2_static": "ZMIX"}
    for name in entries:
        kind = entries[name][1]
        ref = curves[ref_of[name]]
        tracks[name]["sub_blocks"] = {"net": sub_blocks(curves[name].net.equity, ref.net.equity, oos_cash, kind),
                                      "gross": sub_blocks(curves[name].gross.equity, ref.gross.equity, oos_cash, kind)}
        tracks[name]["chosen"] = {int(y): ("reference" if c < 0 else (rules[c].id if entries[name][0] == "dynamic" else weights_of(grid_W[c], C.GRIDS["mixes_10626"])))
                                  for y, c in zip(years, choices[entries[name]])}
    # gates: the five required ones with the n of the family; the PBO outside, from the 938 rules
    cfg = {k: v for k, v in META["validation"].items() if k != "pbo"}
    gates = {}
    for name in ("C1", "C2"):
        g = run_gates(curves[name].gross.equity, config=cfg, seed=SEED,
                      rerun=lambda m, name=name: simulate(stitched[entries[name]], ok, COST * m).gross.equity)
        g["passes"]["pbo"] = bool(pbo10["pbo"] < PBO_MAX)
        g["overall_pass"] = all(g["passes"].get(x, False) for x in REQUIRED)
        gates[name] = {"passes": g["passes"], "overall_pass": g["overall_pass"], "detail": g["gates"]}
    # families: the best rule in hindsight (out of sample window) against the walk-forward over the family's rules
    fam = {}
    for f in [*DY.FAMILIES, "all"]:
        ix = [i for i, c in enumerate(rules) if f == "all" or c.family == f]
        if not ix:
            continue
        row = {"rules": len(ix)}
        for kind in ("c1", "c2"):
            ch = DY.choose(is_stats[ix], spy_is[:, 1], kind)
            Wf = DY.stitch(ch, years, W[ix], nob if kind == "c1" else zmix, year, is_dec)
            h = R5.headline(simulate(Wf, ok, COST).gross.equity, oos_cash)
            s = oos[ix]
            if kind == "c1":
                okr = s[:, 1] >= spy_oos[1] - 1e-12
                best = int(np.argmax(np.where(okr, s[:, 0], -np.inf))) if okr.any() else None
            else:
                best = int(np.argmax(np.nan_to_num(s[:, 2], nan=-np.inf)))
            row[kind] = {"retro_id": None if best is None else rules[ix[best]].id,
                         "retro_cagr": None if best is None else float(s[best, 0]), "retro_sharpe": None if best is None else float(s[best, 2]),
                         "retro_max_drawdown": None if best is None else float(s[best, 1]),
                         "wf_cagr": h["cagr"], "wf_sharpe": h["sharpe"], "wf_max_drawdown": h["max_drawdown"]}
        fam[f] = row
    t = tick("dynamic: families done", t0)
    # the strongest rule of the legacy work: its numbers, its gates and a block permutation of its monthly weights
    legacy_id = META["dynamic"]["mcpt"]["rule"]
    li = next(i for i, c in enumerate(rules) if c.id == legacy_id)
    lg = simulate(W[li], keep, COST).gross.equity
    lcfg = run_gates(lg, config=cfg, seed=SEED, rerun=lambda m: simulate(W[li], keep, COST * m).gross.equity)
    lcfg["passes"]["pbo"] = bool(pbo10["pbo"] < PBO_MAX)
    lcfg["overall_pass"] = all(lcfg["passes"].get(x, False) for x in REQUIRED)
    frm = frame_of(W[li], keep)
    mc = META["dynamic"]["mcpt"]
    perm = block_permutation(frm, lambda w: sim.simulate(w, px6, px6, exec="close", cost=COST, min_change=0.0, schedule=w.index, start=w.index[0],
                                                          initial=1.0).gross.equity, block=mc["block"], n_perm=mc["n_perm"], seed=SEED)
    t = tick("dynamic: permutation done", t0)
    # a bootstrap of the strongest rule's curve against its reference: the Sharpe difference with the paired test
    best_all = int(np.argmax(np.where(full[:, 1] >= spy_full[1] - 1e-12, full[:, 0], -np.inf)))
    out = {"rules": {"n": len(rules), "ids": [c.id for c in rules], "fallback_decisions": n_fb.tolist(), "decisions": int(len(dec))},
           "in_sample": {"cagr": full[:, 0].tolist(), "max_drawdown": full[:, 1].tolist(), "sharpe": full[:, 2].tolist()},
           "oos_window": {"cagr": oos[:, 0].tolist(), "max_drawdown": oos[:, 1].tolist(), "sharpe": oos[:, 2].tolist(), "spy": spy_oos.tolist()},
           "oos_start": str(oos_first.date()), "oos_end": str(idx[-1].date()), "decision_years": [int(y) for y in years],
           "tracks": tracks, "pbo": {"n_blocks_10": pbo10, "n_blocks_16": pbo16}, "gates": gates, "families": fam,
           "best_hindsight": {"id": rules[best_all].id, "cagr": float(full[best_all, 0]), "max_drawdown": float(full[best_all, 1]), "sharpe": float(full[best_all, 2])},
           "legacy_best": {"id": legacy_id, "cagr": float(full[li, 0]), "max_drawdown": float(full[li, 1]), "sharpe": float(full[li, 2]), "dsr": lcfg["gates"]["dsr"],
                           "passes": lcfg["passes"], "overall_pass": lcfg["overall_pass"], "gates": lcfg["gates"], "permutation": perm}}
    return out, {"curves": {n: r.net.equity for n, r in curves.items()}, "gross": {n: r.gross.equity for n, r in curves.items()}, "fam": fam, "rules_full": full}


# ---- parity and comments ---------------------------------------------------------------------------

def within(got: dict, post: tuple, keys: tuple = KEYS) -> dict:
    """Cell by cell: is the number within the registered tolerance of the post's?"""
    tol = {"cagr": BARS["parity_tolerance"]["cagr"], "sharpe_post": BARS["parity_tolerance"]["sharpe"], "max_drawdown": BARS["parity_tolerance"]["max_drawdown"],
           "worst_10y": BARS["parity_tolerance"]["cagr"]}
    return {k: bool(abs(got[k] - v) <= tol[k] + 1e-9) for k, v in zip(keys, post) if v is not None}


def parity_block(funds: pd.DataFrame, aux: pd.DataFrame, cpi_cagr: float) -> dict:
    """The post's own setting: window 1999-12-31 to 2026-09-30, monthly rebalancing, no trade cost, Sharpe on monthly returns."""
    f = funds.loc[:PARITY_END]
    f = f / f.iloc[0]
    a = aux.loc[:PARITY_END]
    a = a / a.iloc[0]
    lv = {1.0: f, **{lvl: C.haircut(f, a, lvl, cpi_cagr)[0] for lvl in (0.5, 0.0)}}
    frs = {lvl: Frame(x) for lvl, x in lv.items()}
    fr = frs[1.0]
    curves = {lvl: {n: curve(n, lv[lvl], 0.0) for n in NAMES} for lvl in LEVELS}
    out = {"window": [str(f.index[0].date()), str(f.index[-1].date())], "steps12": {}, "step3": {}, "step4": {}, "step5": {}, "step8": {}}
    for n in POST19["steps12"]:
        h = fr.head(curves[1.0][n], n)
        out["steps12"][n] = {"headline": h, "within": within(h, POST19["steps12"][n][:3]), "worst_10y_within": abs(h["worst_10y"] - POST19["steps12"][n][3]) <= 0.003 + 1e-9}
    W5, res5 = grid_sweep(fr, C.GRIDS["mixes_10626"], 0.0)
    st5 = grid_stats(fr, res5)
    sm = sweep_summary(fr, C.GRIDS["mixes_10626"], W5, st5, fr.bench_head)
    out["sweep"] = {k: sm[k] for k in ("n", "share_dual", "share_cagr", "share_drawdown", "top_cagr", "by_zroz")}
    out["gold_cagr"] = float((px_gold(a)) ** (365.25 / (a.index[-1] - a.index[0]).days) - 1)
    out["pbo"] = {"mixes_10626": pbo_summary(excess_matrix(res5, fr), 10)}
    z, av, sp = (C.GRIDS["mixes_10626"].index(x) for x in ("ZROZ", "AVUV", "SPMO"))
    ex = excess_matrix(res5, fr)
    out["pbo"]["mixes_1771_no_zroz"] = pbo_summary(np.ascontiguousarray(ex[:, W5[:, z] < 1e-9]), 10)
    out["pbo"]["mixes_231_bonds"] = pbo_summary(np.ascontiguousarray(ex[:, (W5[:, av] < 1e-9) & (W5[:, sp] < 1e-9)]), 10)
    for lvl in LEVELS:
        for n in ("ZMIX", "ZAV", "NOB", "EVEN", "HALF"):
            h = R5.headline(curves[lvl][n], frs[lvl].cash)
            out["step3"].setdefault(n, {})[str(lvl)] = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"]}
    spy_h = fr.bench_head
    out["step3_spy"] = {"cagr": spy_h["cagr"], "max_drawdown": spy_h["max_drawdown"]}
    for n in POST19["step4"]:
        full, half = fr.head(curves[1.0][n], n), R5.headline(curves[0.5][n], frs[0.5].cash)
        out["step4"][n] = {"cagr": full["cagr"], "cagr_half": half["cagr"], "sharpe_post": full["sharpe_post"], "max_drawdown": full["max_drawdown"],
                           "y2022": stress_returns(curves[1.0][n])["calendar 2022"], "cagr_since_2022": full["cagr_since_2022"]}
    out["alone"] = {k: float((f[c].iloc[-1] / f[c].iloc[0]) ** (365.25 / (f.index[-1] - f.index[0]).days) - 1) for k, c in (("ZROZ", "ZROZ"), ("ZROZ2X", "ZROZ2X"), ("TMF", "TMF"))}
    half_ret = {n: daily_returns(curves[0.5][n]) for n in POST19["step5"]}
    boot = drawdown_bootstrap(half_ret, daily_returns(frs[0.5].spy), BARS["h5"]["paths"], BARS["h5"]["mean_block"], SEED)
    for n in POST19["step5"]:
        full, half = R5.headline(curves[1.0][n], fr.cash), R5.headline(curves[0.5][n], frs[0.5].cash)
        out["step5"][n] = {"cagr": full["cagr"], "cagr_half": half["cagr"], "max_drawdown": full["max_drawdown"], **boot[n]}
    for lvl in (1.0, 0.5):
        names = list(POST19["step8"])
        cur = {n: curves[lvl][n] for n in names}
        out["step8"][str(lvl)] = relative_named(frs[lvl], cur)
    return out


def px_gold(a: pd.DataFrame) -> float:
    return float(a["GLDSIM"].iloc[-1] / a["GLDSIM"].iloc[0])


def no_trend_window(px: pd.DataFrame, cost: float) -> dict:
    """Comment 10.1 of the post: 1972 to 1999, before RSST can be simulated, SPY with GDE and ZROZ (GDESIM and ZROZSIM)."""
    f = px[["SPYSIM", "GDESIM", "ZROZSIM"]].loc["1972-01-03":"1999-12-31"].dropna()
    f.columns = ["SPY", "GDE", "ZROZ"]
    f = f / f.iloc[0]
    cash = (px["CASHX"].reindex(f.index) / px["CASHX"].reindex(f.index).iloc[0])
    mixes = {"SPY": None, "40SPY/35GDE/25ZROZ": {"SPY": 0.40, "GDE": 0.35, "ZROZ": 0.25}, "50SPY/50GDE": {"SPY": 0.5, "GDE": 0.5}}
    out = {"window": [str(f.index[0].date()), str(f.index[-1].date())]}
    for n, w in mixes.items():
        eq = R5.equity(f["SPY"].pct_change()) if w is None else simulate_weights(w, f, cost)
        h = R5.headline(eq, cash)
        out[n] = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "sharpe": h["sharpe"]}
    return out


# ---- the study -------------------------------------------------------------------------------------

def verdicts(s: dict) -> dict:
    """The eight registered bars, read from a summary (so the tests can recompute them from the committed JSON). A paired Sharpe test counts as
    passed when both the Jobson-Korkie-Memmel p and the bootstrap p (one minus the share of resamples with a positive difference) are below the bar."""
    b, st = BARS, s["strategies"]
    h1, h2, h3, h4, h5, h6, h7, h8 = (b[k] for k in ("h1", "h2", "h3", "h4", "h5", "h6", "h7", "h8"))
    d1, t = st[h1["portfolio"]]["dual_vs_spy"], s["h1_test"]
    v1 = bool(d1["cagr_gap"] > 0 and d1["drawdown_gap"] > 0 and t["diff"] > 0 and t["p_jkm"] < h1["bootstrap_p_max"] and 1 - t["p_diff_pos"] < h1["bootstrap_p_max"]
              and st[h1["portfolio"]]["headline"]["sharpe"] > st[h1["sharpe_above"]]["headline"]["sharpe"])
    v2 = bool(s["sweep"]["share_dual"] >= h2["min_share_dual"])
    spy = st[BENCH]["headline"]
    half, zero = s["premium"]["0.5"], s["premium"]["0.0"]
    v3 = bool(all(half[n]["cagr"] > spy["cagr"] for n in h3["mixes"]) and all(zero[n]["max_drawdown"] > spy["max_drawdown"] for n in h3["mixes"]))
    base = st[h4["base"]]
    v4 = bool(all(base["headline"]["sharpe"] > st[n]["headline"]["sharpe"] and base["stress"]["calendar 2022"] > st[n]["stress"]["calendar 2022"] for n in h4["against"]))
    bs = s["bootstrap"]["half"]
    v5 = bool(all(bs[n]["p_worse"] <= h5["low_max"] for n in h5["low"]) and all(bs[n]["p_worse"] >= h5["high_min"] for n in h5["high"]))
    v6 = bool(s["pbo"]["mixes_10626"]["pbo"] >= h6["pbo_min"])
    tr = s["dynamic"]["tracks"]
    v7 = bool(tr["C1"]["cagr_after_tax"] < tr[h7["c1"]["against"]]["cagr_after_tax"] and tr["C2"]["sharpe_after_tax"] < tr[h7["c2"]["against"]]["sharpe_after_tax"]
              and s["dynamic"]["pbo"]["n_blocks_10"]["pbo"] >= h7["pbo_min"])
    rel = s["relative"]["named"]
    se = s["relative"]["searches"]["search_53130"]["argmax"][str(h8["search"]["worst_min"])]["weights"].get("UPRO", 0.0)
    v8 = bool(rel[h8["stretch"]["mix"]]["longest_stretch_10y"] <= h8["stretch"]["max_ratio"] * rel[h8["stretch"]["against"]]["longest_stretch_10y"]
              and h8["search"]["upro_range"][0] - 1e-9 <= se <= h8["search"]["upro_range"][1] + 1e-9)
    return {"H1": v1, "H2": v2, "H3": v3, "H4": v4, "H5": v5, "H6": v6, "H7": v7, "H8": v8}


def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = prices()
    mom = store.read("factor", "MOM") / 100
    cpi = store.read("indicator", "CPIAUCSL")
    rules = C.er_rules(px)
    er_pre = {f: r["deducted"] for f, r in rules.items()}
    spmo_fit = C.fit_spmo(px["SPYSIM"].dropna(), px["SPMO"].dropna(), mom, "2015-10-13", "2026-09-30")
    funds = C.build_funds(px, mom, er_pre, spmo_fit)
    if funds.index[0] != pd.Timestamp(str(META["datasets"]["start"])):
        raise ValueError(f"the funds start on {funds.index[0].date()}, not on the registered base day {META['datasets']['start']}")
    c = cpi.loc["1999-12-01":]
    cpi_cagr = float((c.iloc[-1] / c.iloc[0]) ** (365.25 / (c.index[-1] - c.index[0]).days) - 1)
    aux = px[["GLDSIM", "TLTSIM", "CASHX"]].reindex(funds.index)
    aux = aux / aux.iloc[0]
    lv, drags = {1.0: funds}, {}
    for lvl in (0.5, 0.0):
        lv[lvl], drags[lvl] = C.haircut(funds, aux, lvl, cpi_cagr)
    frs = {lvl: Frame(f) for lvl, f in lv.items()}
    fr = frs[1.0]
    bench, cash = fr.spy, fr.cash
    t = tick("funds ready", t0)

    # the named portfolios, base and robustness, and at half and no premium
    curves = {n: variants(n, funds, COST) for n in NAMES}
    prem = {lvl: {n: curve(n, lv[lvl], COST) for n in NAMES} for lvl in (0.5, 0.0)}
    t = tick("named curves", t0)

    # the grids
    cols5 = C.GRIDS["mixes_10626"]
    W5, res5 = grid_sweep(fr, cols5, COST)
    st5 = grid_stats(fr, res5)
    sweep_out = sweep_summary(fr, cols5, W5, st5, fr.bench_head)
    ex5 = excess_matrix(res5, fr)
    z, av, sp = (cols5.index(x) for x in ("ZROZ", "AVUV", "SPMO"))
    m1771, m231 = W5[:, z] < 1e-9, (W5[:, av] < 1e-9) & (W5[:, sp] < 1e-9)
    if (m1771.sum(), m231.sum()) != (1771, 231):
        raise ValueError(f"the sub-grids have {m1771.sum()} and {m231.sum()} mixes, not 1771 and 231")
    pbo_out = {"mixes_10626": pbo_summary(ex5, 10), "mixes_1771_no_zroz": pbo_summary(np.ascontiguousarray(ex5[:, m1771]), 10),
               "mixes_231_bonds": pbo_summary(np.ascontiguousarray(ex5[:, m231]), 10)}
    pbo_out["robustness_16_blocks"] = {"mixes_1771_no_zroz": pbo_summary(np.ascontiguousarray(ex5[:, m1771]), 16),
                                       "mixes_231_bonds": pbo_summary(np.ascontiguousarray(ex5[:, m231]), 16),
                                       "mixes_10626": "not run: 12,870 combinations x 10,626 mixes x 8 bytes is 1.1 GB a matrix, about ten alive at once"}
    t = tick("10,626 grid + PBO", t0)
    premium_sweeps = {}
    for lvl in (0.5, 0.0):
        Wl, rl = grid_sweep(frs[lvl], cols5, COST)
        sl = grid_stats(frs[lvl], rl)
        premium_sweeps[str(lvl)] = {k: v for k, v in sweep_summary(frs[lvl], cols5, Wl, sl, frs[lvl].bench_head).items() if k in ("n", "share_dual", "share_cagr", "share_drawdown", "by_zroz")}
        del rl
    funds_a0 = C.build_funds(px, mom, er_pre, spmo_fit, spmo_alpha=False)
    fr_a0 = Frame(funds_a0)
    Wa, ra = grid_sweep(fr_a0, cols5, COST)
    alpha_zero = {k: v for k, v in sweep_summary(fr_a0, cols5, Wa, grid_stats(fr_a0, ra), fr_a0.bench_head).items() if k in ("n", "share_dual", "share_cagr", "share_drawdown")}
    alpha_zero["EVEN"] = fr_a0.head(curve("EVEN", funds_a0, COST), "EVEN")
    del ra
    t = tick("premium sweeps + SPMO sensitivity", t0)

    # the named portfolios: headlines, windows, gates
    cfg = {k: v for k, v in META["validation"].items() if k != "pbo"}
    bench_head = fr.bench_head
    out = {"window": [str(funds.index[0].date()), str(funds.index[-1].date())], "strategies": {}}
    for n in NAMES:
        eq = curves[n]["base"]
        item = {"headline": fr.head(eq, n), "stress": stress_returns(eq), "periods": periods(fr, eq, n),
                "robustness": {v: R5.lite(cv, bench, cash, n) for v, cv in curves[n].items()}}
        item["weights"] = C.WEIGHTS[n]
        if n != BENCH:
            item["dual_vs_spy"] = R5.dual(item["headline"], bench_head)
            item["rolling_dual"] = {str(HORIZON): S5.rolling_dual(eq, bench, HORIZON)}
            item.update(lens(eq, bench))
        if n in GATED:
            g = run_gates(eq, config=cfg, seed=SEED, rerun=lambda m, n=n: curve(n, funds, COST * m))
            g["passes"]["pbo"] = bool(pbo_out["mixes_10626"]["pbo"] < PBO_MAX)
            item["gates"] = {"passes": g["passes"], "overall_pass": all(g["passes"].get(x, False) for x in REQUIRED), "detail": g["gates"]}
        out["strategies"][n] = item
    out["window_head"] = {k: v for k, v in bench_head.items()}
    out["premium"] = {str(lvl): {n: R5.headline(prem[lvl][n], cash) for n in NAMES} for lvl in (0.5, 0.0)}
    out["premium"]["1.0"] = {n: out["strategies"][n]["headline"] for n in NAMES}
    out["haircut"] = {"cpi_cagr": cpi_cagr, "drags_per_day": {str(k): v for k, v in drags.items()},
                      "drags_per_year": {str(k): {leg: float(x * 252) for leg, x in d.items()} for k, d in drags.items()}}
    excess = lambda eq: P3.excess_returns(eq, cash)  # noqa: E731
    out["h1_test"] = sharpe_diff(excess(curves["ZMIX"]["base"]), excess(bench), seed=SEED)
    out["sweep"] = {k: v for k, v in sweep_out.items()}
    out["sweep"]["premium"] = premium_sweeps
    out["sweep"]["spmo_alpha_zero"] = alpha_zero
    out["sweep"]["gold_cagr"] = float(px_gold(aux) ** (365.25 / (aux.index[-1] - aux.index[0]).days) - 1)
    out["sweep"]["named_in_grid"] = {n: {"cagr": float(st5["cagr"][i]), "max_drawdown": float(st5["max_drawdown"][i]), "sharpe": float(st5["sharpe"][i])}
                                     for n in ("ZMIX", "ZAV", "NOB", "EVEN", "HALF", "R40G60", "R10G90", "RSST100", "GDE100", "AVUV100", "SPMO100", "ZROZ100")
                                     for i in [int(np.flatnonzero((np.abs(W5 - np.array([C.WEIGHTS[n].get(c, 0.0) for c in cols5])).max(1) < 1e-9))[0])]}
    out["pbo"] = pbo_out
    t = tick("named headlines + gates", t0)

    # bootstrap of the drawdown
    names_b = [n for n in NAMES if n not in (BENCH,)]
    spy_ret = daily_returns(bench)
    out["bootstrap"] = {"half": drawdown_bootstrap({n: daily_returns(prem[0.5][n]) for n in names_b}, daily_returns(frs[0.5].spy), BARS["h5"]["paths"], BARS["h5"]["mean_block"], SEED),
                        "full": drawdown_bootstrap({n: daily_returns(curves[n]["base"]) for n in names_b}, spy_ret, BARS["h5"]["paths"], BARS["h5"]["mean_block"], SEED)}
    t = tick("bootstrap", t0)

    # the SPY-relative lens
    cols53, colsz = C.GRIDS["search_53130"], C.GRIDS["search_10626_zroz"]
    searches = {}
    for tag, frm in (("", fr), ("_half", frs[0.5])):
        for k, cols in (("search_53130", cols53), ("search_10626_zroz", colsz)):
            searches[(tag, k)] = relative_search(frm, cols, COST)
    out["relative"] = {"named": relative_named(fr, {n: curves[n]["base"] for n in NAMES}),
                       "named_half": relative_named(frs[0.5], {n: prem[0.5][n] for n in NAMES}),
                       "searches": {k: searches[("", k)][0] for k in ("search_53130", "search_10626_zroz")},
                       "searches_half": {k: searches[("_half", k)][0] for k in ("search_53130", "search_10626_zroz")}}
    t = tick("relative lens", t0)

    # step 7
    out["dynamic"], dyn_extra = dynamic_run(fr, W5, res5, t0)
    t = tick("dynamic block", t0)
    out["parity"] = parity_block(funds, aux, cpi_cagr)
    out["comments"] = {"no_trend_1972_1999": no_trend_window(px, COST)}
    t = tick("parity + comments", t0)
    out["datasets"] = {"spmo_fit": spmo_fit, "er_rule": rules, "er_registered": META["costs"]["er_result"],
                       "first_day": str(funds.index[0].date()), "last_day": str(funds.index[-1].date()), "sessions": int(len(funds))}
    out["n_trials"] = C.n_trials(len(out["dynamic"]["rules"]["ids"]))
    out["n_trials_family"] = out["n_trials"]["family"]
    out = _plain(out)
    out["verdicts"] = verdicts(out)
    return out, {"search_arrays": searches[("", "search_53130")][1], "curves": curves, "prem": prem, "fr": fr, "W5": W5, "st5": st5, "dyn": dyn_extra, "frs": frs, "funds": funds}


# ---- REPORT tables ---------------------------------------------------------------------------------

PCT, PCT2, SH = "{:.1%}", "{:.2%}", "{:.2f}"
MAIN = ("ZMIX", "ZAV", "NOB", "EVEN", "HALF", "REL", "SPY")
LABEL = {"cagr": "CAGR", "sharpe_post": "Sharpe", "max_drawdown": "Max DD", "worst_10y": "Worst 10y CAGR"}


def _cell(k: str, v) -> str:
    if v is None:
        return "—"
    return f"{v:.2f}" if k.startswith("sharpe") else f"{v:.1%}"


SPACES = {"mixes_10626": "10,626 mixes", "mixes_1771_no_zroz": "1,771 mixes without ZROZ", "mixes_231_bonds": "231 mixes of RSST, GDE and ZROZ"}


def _id(rule: str) -> str:
    """A rule id for a markdown table cell: its pipes would end the cell."""
    return rule.replace("|", "\\|")


def _w(w: dict) -> str:
    return " / ".join(f"{k} {w[k] * 100:g}" for k in w)


def _yn(x) -> str:
    return "yes" if x else "no"


def headline_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Weights": _w(v["weights"]), "CAGR": v["headline"]["cagr"], "Vol": v["headline"]["vol"], "Sharpe (excess of CASHX)": v["headline"]["sharpe"],
             "Sharpe (monthly, post's)": v["headline"]["sharpe_post"], "Max DD": v["headline"]["max_drawdown"], "Calmar": v["headline"]["calmar"],
             "Worst 10y CAGR": v["headline"]["worst_10y"], "10y windows ahead of SPY": None if n == BENCH else v["headline"]["beat_10y"], "End × start": v["headline"]["end_multiple"]}
            for n, v in s["strategies"].items() if n in MAIN]
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT2, "Vol": PCT, "Sharpe (excess of CASHX)": SH, "Sharpe (monthly, post's)": SH, "Max DD": PCT2, "Calmar": "{:.3f}",
                                                "Worst 10y CAGR": PCT, "10y windows ahead of SPY": PCT, "End × start": "{:.1f}"})


def variants_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Weights": _w(v["weights"]), "CAGR": v["headline"]["cagr"], "Sharpe (excess of CASHX)": v["headline"]["sharpe"], "Max DD": v["headline"]["max_drawdown"],
             "Worst 10y CAGR": v["headline"]["worst_10y"], "CAGR gap vs SPY (pp)": v["dual_vs_spy"]["cagr_gap"] * 100, "Max DD gap vs SPY (pp)": v["dual_vs_spy"]["drawdown_gap"] * 100}
            for n, v in s["strategies"].items() if n not in MAIN]
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT2, "Sharpe (excess of CASHX)": SH, "Max DD": PCT2, "Worst 10y CAGR": PCT, "CAGR gap vs SPY (pp)": "{:+.2f}",
                                                "Max DD gap vs SPY (pp)": "{:+.2f}"})


def dual_table(s: dict) -> str:
    rows = [{"Portfolio": n, "CAGR gap vs SPY (pp)": v["dual_vs_spy"]["cagr_gap"] * 100, "Max DD gap vs SPY (pp)": v["dual_vs_spy"]["drawdown_gap"] * 100,
             "Better CAGR": _yn(v["dual_vs_spy"]["beats_cagr"]), "Shallower DD": _yn(v["dual_vs_spy"]["beats_drawdown"]), "Both": _yn(v["dual_vs_spy"]["dual"])}
            for n, v in s["strategies"].items() if n != BENCH]
    return markdown_table(rows, list(rows[0]), {"CAGR gap vs SPY (pp)": "{:+.2f}", "Max DD gap vs SPY (pp)": "{:+.2f}"})


def by_entry_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Entry dates": v["rolling_dual"]["10"]["n"], "Both criteria": v["rolling_dual"]["10"]["share"], "CAGR alone": v["rolling_dual"]["10"]["cagr_only"],
             "Drawdown alone": v["rolling_dual"]["10"]["drawdown_only"], "Neither": v["rolling_dual"]["10"]["neither"], "Better CAGR": v["rolling_dual"]["10"]["share_cagr"],
             "Shallower DD": v["rolling_dual"]["10"]["share_drawdown"]} for n, v in s["strategies"].items() if n in MAIN and n != BENCH]
    return markdown_table(rows, list(rows[0]), {c: PCT for c in list(rows[0])[2:]})


def telltale_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Windows": v["telltale"]["n_windows"], "Independent": v["telltale"]["independent"], "P(ratio > 1)": v["telltale"]["p_gt1"], "Median ratio": v["telltale"]["median"],
             "p10 ratio": v["telltale"]["p10"], "Excess / yr (median)": v["telltale"]["excess_ann_p50"]} for n, v in s["strategies"].items() if n in MAIN and n != BENCH]
    return markdown_table(rows, list(rows[0]), {"P(ratio > 1)": PCT, "Median ratio": SH, "p10 ratio": SH, "Excess / yr (median)": PCT})


def stress_table(s: dict) -> str:
    rows = [{"Period": p, **{n: s["strategies"][n]["stress"][p] for n in MAIN}} for p in BARS["stress"]]
    return markdown_table(rows, list(rows[0]), {n: "{:.0%}" for n in MAIN})


def periods_table(s: dict) -> str:
    rows = []
    for n in MAIN:
        v = s["strategies"][n]
        for key, label in (("full", "Full window"), *((k, k.replace("_", " ")) for k in BARS["sub_periods"])):
            h = v["headline"] if key == "full" else v["periods"][key]
            d = (v["dual_vs_spy"] if key == "full" else h.get("dual_vs_spy")) if n != BENCH else None
            rows.append({"Portfolio": n, "Window": label, "CAGR": h["cagr"], "Sharpe (excess)": h["sharpe"], "Max DD": h["max_drawdown"], "Both vs SPY": "—" if d is None else _yn(d["dual"])})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe (excess)": SH, "Max DD": PCT})


def robustness_table(s: dict) -> str:
    rows = []
    for n in ("ZMIX", "ZAV", "NOB", "EVEN", "HALF", "REL"):
        for k, r in s["strategies"][n]["robustness"].items():
            rows.append({"Portfolio": n, "Variant": k, "CAGR": r["cagr"], "Sharpe (excess)": r["sharpe"], "Max DD": r["max_drawdown"], "10y 5th pct": r["rolling_10y_p5"],
                         "Both vs SPY": _yn(r["dual_vs_spy"]["dual"])})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe (excess)": SH, "Max DD": PCT, "10y 5th pct": PCT})


def gates_table(s: dict) -> str:
    names = [g for g in s["strategies"]["ZMIX"]["gates"]["passes"]]
    rows = [{"Portfolio": n, **{g: "pass" if v["gates"]["passes"][g] else "fail" for g in names}, "Required 5": "pass" if v["gates"]["overall_pass"] else "fail"}
            for n, v in s["strategies"].items() if "gates" in v]
    for n, v in s["dynamic"]["gates"].items():
        rows.append({"Portfolio": f"{n} (track)", **{g: "pass" if v["passes"][g] else "fail" for g in names}, "Required 5": "pass" if v["overall_pass"] else "fail"})
    return markdown_table(rows, list(rows[0]))


def dsr_table(s: dict) -> str:
    rows = [{"Portfolio": n, "n (family)": v["gates"]["detail"]["dsr"]["n_trials_family"], "DSR p (family)": v["gates"]["detail"]["dsr"]["p_value_family"],
             "DSR p (program)": v["gates"]["detail"]["dsr"]["p_value_program"], "PBO, 10,626 mixes": s["pbo"]["mixes_10626"]["pbo"], "PBO, 938 rules": None} for n, v in s["strategies"].items() if "gates" in v]
    for n, v in s["dynamic"]["gates"].items():
        d = v["detail"]["dsr"]
        rows.append({"Portfolio": f"{n} (track)", "n (family)": d["n_trials_family"], "DSR p (family)": d["p_value_family"], "DSR p (program)": d["p_value_program"],
                     "PBO, 10,626 mixes": None, "PBO, 938 rules": s["dynamic"]["pbo"]["n_blocks_10"]["pbo"]})
    return markdown_table(rows, list(rows[0]), {"DSR p (family)": "{:.3f}", "DSR p (program)": "{:.3f}", "PBO, 10,626 mixes": "{:.3f}", "PBO, 938 rules": "{:.3f}"})


def verdict_table(s: dict) -> str:
    st, v, t, tr = s["strategies"], s["verdicts"], s["h1_test"], s["dynamic"]["tracks"]
    z, spy = st["ZMIX"], st[BENCH]["headline"]
    half, zero, bs = s["premium"]["0.5"], s["premium"]["0.0"], s["bootstrap"]["half"]
    rel, se = s["relative"]["named"], s["relative"]["searches"]["search_53130"]["argmax"]["-0.15"]
    rows = [{"Hypothesis": "H1 ZMIX beats SPY on CAGR and max drawdown, paired Sharpe test p < 0.05 (both readings), Sharpe above NOB's",
             "Measured": f"CAGR {z['dual_vs_spy']['cagr_gap'] * 100:+.2f} pp, max DD {z['dual_vs_spy']['drawdown_gap'] * 100:+.2f} pp; Sharpe diff {t['diff']:+.3f}, p = {t['p_jkm']:.4f} (JKM), "
                         f"{1 - t['p_diff_pos']:.4f} (bootstrap); Sharpe ZMIX {z['headline']['sharpe']:.3f} vs NOB {st['NOB']['headline']['sharpe']:.3f}", "Result": "pass" if v["H1"] else "fail"},
            {"Hypothesis": "H2 at least 90% of the 10,626 mixes beat SPY on both criteria", "Measured": f"{s['sweep']['share_dual']:.1%} ({int(round(s['sweep']['share_dual'] * s['sweep']['n']))} of {s['sweep']['n']})",
             "Result": "pass" if v["H2"] else "fail"},
            {"Hypothesis": "H3 half premium: CAGR above SPY for the five mixes; no premium: max drawdown shallower than SPY",
             "Measured": "half CAGR " + ", ".join(f"{n} {half[n]['cagr']:.1%}" for n in ("ZMIX", "ZAV", "NOB", "EVEN", "HALF")) + f" (SPY {spy['cagr']:.1%}); no-premium max DD "
             + ", ".join(f"{n} {zero[n]['max_drawdown']:.1%}" for n in ("ZMIX", "ZAV", "NOB", "EVEN", "HALF")) + f" (SPY {spy['max_drawdown']:.1%})", "Result": "pass" if v["H3"] else "fail"},
            {"Hypothesis": "H4 ZMIX beats 2x ZROZ and TMF on Sharpe and on calendar 2022", "Measured": "Sharpe " + ", ".join(f"{n} {st[n]['headline']['sharpe']:.3f}" for n in ("ZMIX", "ZMIX_2XZROZ", "ZMIX_TMF"))
             + "; 2022 " + ", ".join(f"{n} {st[n]['stress']['calendar 2022']:.1%}" for n in ("ZMIX", "ZMIX_2XZROZ", "ZMIX_TMF")), "Result": "pass" if v["H4"] else "fail"},
            {"Hypothesis": "H5 half premium: P(max DD worse than SPY's) at most 5% for ZMIX and ZAV, at least 40% for NOB_SSO, R30G60S10, R10G90",
             "Measured": ", ".join(f"{n} {bs[n]['p_worse']:.1%}" for n in ("ZMIX", "ZAV", "NOB_SSO", "R30G60S10", "R10G90")), "Result": "pass" if v["H5"] else "fail"},
            {"Hypothesis": "H6 PBO of the 10,626 mixes at least 0.5", "Measured": f"{s['pbo']['mixes_10626']['pbo']:.3f} (10 blocks, {s['pbo']['mixes_10626']['n_combinations']} combinations)", "Result": "pass" if v["H6"] else "fail"},
            {"Hypothesis": "H7 out of sample, with 5 bps, D+1 and 15% tax: C1's CAGR below NOB's, C2's Sharpe below ZMIX's, PBO of the 938 rules at least 0.5",
             "Measured": f"CAGR after tax C1 {tr['C1']['cagr_after_tax']:.2%} vs NOB {tr['NOB']['cagr_after_tax']:.2%}; Sharpe after tax C2 {tr['C2']['sharpe_after_tax']:.3f} vs ZMIX {tr['ZMIX']['sharpe_after_tax']:.3f}; "
                         f"PBO {s['dynamic']['pbo']['n_blocks_10']['pbo']:.3f}", "Result": "pass" if v["H7"] else "fail"},
            {"Hypothesis": "H8 ZUPRO's longest stretch behind SPY at most half of ZAV's; the 53,130 search with worst point >= -15% holds 5% to 15% UPRO",
             "Measured": f"stretch {rel['ZUPRO']['longest_stretch_10y']} vs {rel['ZAV']['longest_stretch_10y']} months; argmax {_w(se['weights'])} (worst point {se['worst_point']:.1%})",
             "Result": "pass" if v["H8"] else "fail"}]
    return markdown_table(rows, list(rows[0]))


def sweep_table(s: dict) -> str:
    sw = s["sweep"]
    rows = [{"Premium": "full (base)", "Mixes": sw["n"], "CAGR and drawdown beat SPY": sw["share_dual"], "CAGR beats SPY": sw["share_cagr"], "Drawdown shallower": sw["share_drawdown"]}]
    for k, label in (("0.5", "half"), ("0.0", "none")):
        p = sw["premium"][k]
        rows.append({"Premium": label, "Mixes": p["n"], "CAGR and drawdown beat SPY": p["share_dual"], "CAGR beats SPY": p["share_cagr"], "Drawdown shallower": p["share_drawdown"]})
    a = sw["spmo_alpha_zero"]
    rows.append({"Premium": "full, SPMO proxy with no intercept", "Mixes": a["n"], "CAGR and drawdown beat SPY": a["share_dual"], "CAGR beats SPY": a["share_cagr"], "Drawdown shallower": a["share_drawdown"]})
    return markdown_table(rows, list(rows[0]), {c: PCT for c in list(rows[0])[2:]})


def sweep_dist_table(s: dict) -> str:
    sw = s["sweep"]
    rows = [{"Statistic": k, "5th percentile": sw[key]["0.05"], "Median": sw[key]["0.5"], "95th percentile": sw[key]["0.95"]}
            for k, key in (("CAGR", "cagr"), ("Max DD", "max_drawdown"), ("Sharpe (excess)", "sharpe"))]
    return markdown_table(rows, list(rows[0]), {c: "{:.3f}" for c in list(rows[0])[1:]})


def sweep_top_table(s: dict) -> str:
    rows = []
    for key, label in (("top_cagr", "CAGR"), ("top_sharpe", "Sharpe")):
        for i, r in enumerate(s["sweep"][key][:5], 1):
            rows.append({"Ranked by": label, "Rank": i, "Weights": _w(r["weights"]), "CAGR": r["cagr"], "Max DD": r["max_drawdown"], "Sharpe (excess)": r["sharpe"]})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT2, "Max DD": PCT2, "Sharpe (excess)": "{:.3f}"})


def sweep_zroz_table(s: dict) -> str:
    rows = [{"ZROZ weight": b, "Mixes": v["n"], "Beat SPY on both": v["share_dual"], "Median CAGR": v["cagr_median"], "Median max DD": v["max_drawdown_median"]}
            for b, v in s["sweep"]["by_zroz"].items()]
    return markdown_table(rows, list(rows[0]), {"Beat SPY on both": PCT, "Median CAGR": PCT, "Median max DD": PCT})


def premium_table(s: dict) -> str:
    rows = []
    for n in ("ZMIX", "ZAV", "NOB", "EVEN", "HALF", "SPY"):
        r = {"Portfolio": n}
        for k, label in (("1.0", "full"), ("0.5", "half"), ("0.0", "none")):
            r[f"CAGR {label}"] = s["premium"][k][n]["cagr"]
        for k, label in (("1.0", "full"), ("0.5", "half"), ("0.0", "none")):
            r[f"Max DD {label}"] = s["premium"][k][n]["max_drawdown"]
        rows.append(r)
    return markdown_table(rows, list(rows[0]), {c: PCT for c in list(rows[0])[1:]})


def drag_table(s: dict) -> str:
    h = s["haircut"]
    rows = [{"Premium kept": {"0.5": "half", "0.0": "none"}[k], **{leg: x for leg, x in h["drags_per_year"][k].items()}} for k in ("0.5", "0.0")]
    return markdown_table(rows, list(rows[0]), {c: "{:.2%}" for c in list(rows[0])[1:]})


def bonds_table(s: dict) -> str:
    rows = []
    for n in ("ZMIX", "ZMIX_2XZROZ", "ZMIX_TMF", "TMF13"):
        v = s["strategies"][n]
        rows.append({"Portfolio": n, "Weights": _w(v["weights"]), "CAGR": v["headline"]["cagr"], "CAGR, half premium": s["premium"]["0.5"][n]["cagr"], "Sharpe (excess)": v["headline"]["sharpe"],
                     "Max DD": v["headline"]["max_drawdown"], "Calendar 2022": v["stress"]["calendar 2022"], "CAGR since 2022": v["headline"]["cagr_since_2022"]})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "CAGR, half premium": PCT, "Sharpe (excess)": SH, "Max DD": PCT, "Calendar 2022": PCT, "CAGR since 2022": PCT})


def alone_table(s: dict) -> str:
    st, a = s["strategies"], s["parity"]["alone"]
    rows = [{"Sleeve alone": "ZROZ", "CAGR (post's window)": a["ZROZ"], "CAGR (rebuilt)": st["ZROZ100"]["headline"]["cagr"]},
            {"Sleeve alone": "2x ZROZ", "CAGR (post's window)": a["ZROZ2X"], "CAGR (rebuilt)": None},
            {"Sleeve alone": "TMF", "CAGR (post's window)": a["TMF"], "CAGR (rebuilt)": None}]
    return markdown_table(rows, list(rows[0]), {"CAGR (post's window)": PCT2, "CAGR (rebuilt)": PCT2})


def bootstrap_table(s: dict) -> str:
    rows = [{"Portfolio": n, "P(max DD worse than SPY), half premium": s["bootstrap"]["half"][n]["p_worse"], "Median max DD, half": s["bootstrap"]["half"][n]["median_max_drawdown"],
             "P(worse), full premium": s["bootstrap"]["full"][n]["p_worse"], "Median max DD, full": s["bootstrap"]["full"][n]["median_max_drawdown"]}
            for n in s["bootstrap"]["half"] if n != BENCH]
    return markdown_table(rows, list(rows[0]), {c: PCT for c in list(rows[0])[1:]})


def pbo_table(s: dict) -> str:
    p = s["pbo"]
    r16 = p["robustness_16_blocks"]
    rows = [{"Space": SPACES[k], "Configurations": p[k]["n_configs"], "PBO, 10 blocks": p[k]["pbo"], "Combinations": p[k]["n_combinations"],
             "PBO, 16 blocks": r16[k]["pbo"] if isinstance(r16[k], dict) else None} for k in ("mixes_10626", "mixes_1771_no_zroz", "mixes_231_bonds")]
    d = s["dynamic"]["pbo"]
    rows.append({"Space": "dynamic rules (938)", "Configurations": d["n_blocks_10"]["n_configs"], "PBO, 10 blocks": d["n_blocks_10"]["pbo"], "Combinations": d["n_blocks_10"]["n_combinations"],
                 "PBO, 16 blocks": d["n_blocks_16"]["pbo"]})
    return markdown_table(rows, list(rows[0]), {"PBO, 10 blocks": "{:.3f}", "PBO, 16 blocks": "{:.3f}"})


def tracks_table(s: dict) -> str:
    rows = []
    for n, t in s["dynamic"]["tracks"].items():
        rows.append({"Track": n, "CAGR": t["gross"]["cagr"], "Sharpe (excess)": t["gross"]["sharpe"], "Sharpe (no risk-free)": t["gross"]["sharpe_rf0"], "Max DD": t["gross"]["max_drawdown"],
                     "CAGR after tax": t["cagr_after_tax"], "Sharpe after tax": t["sharpe_after_tax"]})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT2, "Sharpe (excess)": SH, "Sharpe (no risk-free)": SH, "Max DD": PCT2, "CAGR after tax": PCT2, "Sharpe after tax": SH})


def tracks_cost_table(s: dict) -> str:
    rows = []
    for n, t in s["dynamic"]["tracks"].items():
        if n == BENCH:
            continue
        for k, v in t["after_cost"].items():
            rows.append({"Track": n, "Cost": k, "CAGR": v["gross"]["cagr"], "CAGR after tax": v["cagr_after_tax"], "Sharpe after tax": v["sharpe_after_tax"]})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT2, "CAGR after tax": PCT2, "Sharpe after tax": SH})


def blocks_table(s: dict) -> str:
    rows = []
    for n in ("C1", "C2", "C1_static", "C2_static"):
        b = s["dynamic"]["tracks"][n]["sub_blocks"]
        rows.append({"Track": n, "Metric": "CAGR" if n.startswith("C1") else "Sharpe", "Reference": "NOB" if n.startswith("C1") else "ZMIX", "Wins of 8 (after tax)": b["net"]["wins"],
                     "Wins of 8 (before tax)": b["gross"]["wins"]})
    return markdown_table(rows, list(rows[0]))


def choice_table(s: dict) -> str:
    c1, c2 = s["dynamic"]["tracks"]["C1"]["chosen"], s["dynamic"]["tracks"]["C2"]["chosen"]
    rows = [{"December": y, "C1 chooses": _id(c1[y]), "C2 chooses": _id(c2[y])} for y in c1]
    return markdown_table(rows, list(rows[0]))


def families_table(s: dict) -> str:
    rows = []
    for f, r in s["dynamic"]["families"].items():
        rows.append({"Family": f, "Rules": r["rules"], "C1 best in hindsight, CAGR": r["c1"]["retro_cagr"], "C1 walk-forward, CAGR": r["c1"]["wf_cagr"],
                     "C2 best in hindsight, Sharpe": r["c2"]["retro_sharpe"], "C2 walk-forward, Sharpe": r["c2"]["wf_sharpe"]})
    return markdown_table(rows, list(rows[0]), {"C1 best in hindsight, CAGR": PCT, "C1 walk-forward, CAGR": PCT, "C2 best in hindsight, Sharpe": SH, "C2 walk-forward, Sharpe": SH})


def legacy_rule_table(s: dict) -> str:
    d = s["dynamic"]
    lb, bh = d["legacy_best"], d["best_hindsight"]
    rows = [{"Rule": _id(lb["id"]), "CAGR": lb["cagr"], "Sharpe (excess)": lb["sharpe"], "Max DD": lb["max_drawdown"], "DSR p (family)": lb["dsr"]["p_value_family"],
             "Permutation p (Sharpe)": lb["permutation"]["p_value_sharpe"], "Permutation median Sharpe": lb["permutation"]["sharpe_perm_median"], "Gates passed (required)": sum(lb["passes"][x] for x in REQUIRED)},
            {"Rule": _id(bh["id"]) + " (best in hindsight)", "CAGR": bh["cagr"], "Sharpe (excess)": bh["sharpe"], "Max DD": bh["max_drawdown"], "DSR p (family)": None,
             "Permutation p (Sharpe)": None, "Permutation median Sharpe": None, "Gates passed (required)": None}]
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT2, "Sharpe (excess)": SH, "Max DD": PCT2, "DSR p (family)": "{:.3f}", "Permutation p (Sharpe)": "{:.3f}", "Permutation median Sharpe": SH})


def rel_named_table(s: dict) -> str:
    rows = []
    for n in ("ZAV", "NOB", "HALF", "ZUPRO", "REL", "R40G50U10"):
        a, b = s["relative"]["named"][n], s["relative"]["named_half"][n]
        rows.append({"Portfolio": n, "Final wealth × SPY": a["wealth"], "Windows ahead": a["share_ahead"], "Worst point (daily)": a["worst_point_daily"], "Worst point (month ends)": a["worst_point_monthly"],
                     "Longest stretch behind (months)": a["longest_stretch_10y"], "Half premium: final wealth": b["wealth"], "Half premium: worst point": b["worst_point_daily"]})
    return markdown_table(rows, list(rows[0]), {"Final wealth × SPY": "{:.2f}", "Windows ahead": PCT, "Worst point (daily)": PCT, "Worst point (month ends)": PCT, "Half premium: final wealth": "{:.2f}",
                                                "Half premium: worst point": PCT})


def rel_search_table(s: dict) -> str:
    rows = []
    for tag, label in (("searches", "full"), ("searches_half", "half")):
        for k, sr in s["relative"][tag].items():
            for cap, a in sr["argmax"].items():
                rows.append({"Search": k, "Premium": label, "Cap on the worst point": "none" if cap == "none" else f"{float(cap):.0%}", "Best mix": _w(a["weights"]),
                             "Final wealth × SPY": a["wealth"], "Worst point": a["worst_point"], "Windows ahead": a["share_ahead"]})
    return markdown_table(rows, list(rows[0]), {"Final wealth × SPY": "{:.2f}", "Worst point": PCT, "Windows ahead": PCT})


def price_table(s: dict) -> str:
    rows = []
    for n in ("ZUPRO", "REL"):
        st = s["strategies"][n]["headline"]
        rows.append({"Portfolio": n, "CAGR": st["cagr"], "Max DD": st["max_drawdown"], "P(max DD worse than SPY), half premium": s["bootstrap"]["half"][n]["p_worse"]})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Max DD": PCT, "P(max DD worse than SPY), half premium": PCT})


def er_table(s: dict) -> str:
    rows = [{"Fund": f, "ER (% a year)": r["er"], "Overlap from": r["overlap_from"], "Correlation": r["corr"], "CAGR gap (sim − fund)": r["cagr_gap"], "Identical": _yn(r["identical"]),
             "Paid before launch (% a year)": r["deducted"]} for f, r in s["datasets"]["er_rule"].items()]
    return markdown_table(rows, list(rows[0]), {"ER (% a year)": "{:.2f}", "Correlation": "{:.4f}", "CAGR gap (sim − fund)": PCT2, "Paid before launch (% a year)": "{:.2f}"})


def spmo_table(s: dict) -> str:
    f = s["datasets"]["spmo_fit"]
    rows = [{"Measure": "Fit window", "Value": f"2015-10-13 to 2026-09-30 ({f['n']} sessions)"}, {"Measure": "Intercept (% a year) / beta on MOM", "Value": f"{f['alpha_per_year'] * 100:.2f} / {f['beta']:.3f}"},
            {"Measure": "R2 (daily)", "Value": f"{f['r2']:.3f}"}, {"Measure": "Correlation, daily / monthly", "Value": f"{f['corr_daily']:.3f} / {f['corr_monthly']:.3f}"},
            {"Measure": "Monthly tracking error (annualised)", "Value": f"{f['tracking_error_monthly']:.2%}"}, {"Measure": "CAGR of the real fund / of the proxy", "Value": f"{f['cagr_actual']:.2%} / {f['cagr_proxy']:.2%}"}]
    return markdown_table(rows, list(rows[0]))


# ---- parity tables ---------------------------------------------------------------------------------

def parity_steps12_table(s: dict) -> str:
    rows = []
    for n, post in POST19["steps12"].items():
        p, w = s["parity"]["steps12"][n], s["strategies"][n]["headline"]
        for k, v in zip((*KEYS, "worst_10y"), (post[0], post[1], post[2], post[3])):
            rows.append({"Portfolio": n, "Metric": LABEL[k], "Post's number": _cell(k, v), "Parity": _cell(k, p["headline"][k]),
                         "Within": _yn(p["within"][k]) if k in p["within"] else _yn(p["worst_10y_within"]), "Rebuilt": _cell(k, w[k])})
    return markdown_table(rows, list(rows[0]))


def parity_sweep_table(s: dict) -> str:
    p = s["parity"]
    rows = [{"Measure": "Mixes that beat SPY on CAGR and max drawdown", "Post": f"{POST19['share_dual']:.1%}", "Parity": f"{p['sweep']['share_dual']:.1%}", "Rebuilt": f"{s['sweep']['share_dual']:.1%}"},
            {"Measure": "Top mix by CAGR", "Post": "100% GDE, 15.5%", "Parity": _w(p["sweep"]["top_cagr"][0]["weights"]) + f", {p['sweep']['top_cagr'][0]['cagr']:.1%}",
             "Rebuilt": _w(s["sweep"]["top_cagr"][0]["weights"]) + f", {s['sweep']['top_cagr'][0]['cagr']:.1%}"},
            {"Measure": "Gold CAGR over the window", "Post": f"{POST19['gold_cagr']:.1%}", "Parity": f"{p['gold_cagr']:.1%}", "Rebuilt": f"{s['sweep']['gold_cagr']:.1%}"}]
    return markdown_table(rows, list(rows[0]))


def parity_step3_table(s: dict) -> str:
    rows = []
    for n, (full, half, mdd_half) in POST19["step3"].items():
        p = s["parity"]["step3"][n]
        rows.append({"Portfolio": n, "Post CAGR full / half": f"{full:.1%} / {half:.1%}", "Parity CAGR full / half / none": f"{p['1.0']['cagr']:.1%} / {p['0.5']['cagr']:.1%} / {p['0.0']['cagr']:.1%}",
                     "Post max DD half": f"{mdd_half:.1%}", "Parity max DD half": f"{p['0.5']['max_drawdown']:.1%}",
                     "Rebuilt CAGR full / half / none": f"{s['premium']['1.0'][n]['cagr']:.1%} / {s['premium']['0.5'][n]['cagr']:.1%} / {s['premium']['0.0'][n]['cagr']:.1%}"})
    lo, hi = POST19["step3_zero_range"]
    zero = [s["parity"]["step3"][n]["0.0"]["cagr"] for n in POST19["step3"]]
    rows.append({"Portfolio": "range with no premium", "Post CAGR full / half": f"{lo:.1%} to {hi:.1%}", "Parity CAGR full / half / none": f"{min(zero):.1%} to {max(zero):.1%}",
                 "Post max DD half": "—", "Parity max DD half": "—", "Rebuilt CAGR full / half / none": "—"})
    return markdown_table(rows, list(rows[0]))


def parity_step4_table(s: dict) -> str:
    rows = []
    for n, post in POST19["step4"].items():
        p, w = s["parity"]["step4"][n], s["strategies"][n]
        for label, i, key, fmt in (("CAGR", 0, "cagr", PCT), ("CAGR, half premium", 1, "cagr_half", PCT), ("Sharpe", 2, "sharpe_post", SH), ("Max DD", 3, "max_drawdown", PCT),
                                   ("Calendar 2022", 4, "y2022", PCT), ("CAGR since 2022", 5, "cagr_since_2022", PCT)):
            rb = {"cagr": w["headline"]["cagr"], "cagr_half": s["premium"]["0.5"][n]["cagr"], "sharpe_post": w["headline"]["sharpe_post"], "max_drawdown": w["headline"]["max_drawdown"],
                  "y2022": w["stress"]["calendar 2022"], "cagr_since_2022": w["headline"]["cagr_since_2022"]}[key]
            rows.append({"Portfolio": n, "Metric": label, "Post's number": fmt.format(post[i]), "Parity": fmt.format(p[key]), "Rebuilt": fmt.format(rb)})
    return markdown_table(rows, list(rows[0]))


def parity_step5_table(s: dict) -> str:
    rows = []
    for n, (cagr, half, mdd, pw) in POST19["step5"].items():
        p, w = s["parity"]["step5"][n], s["bootstrap"]["half"][n]
        rows.append({"Portfolio": n, "Post CAGR / half / max DD": f"{cagr:.1%} / {half:.1%} / {mdd:.1%}", "Parity CAGR / half / max DD": f"{p['cagr']:.1%} / {p['cagr_half']:.1%} / {p['max_drawdown']:.1%}",
                     "Post P(worse)": f"{pw:.0%}", "Parity P(worse)": f"{p['p_worse']:.1%}", "Rebuilt P(worse)": f"{w['p_worse']:.1%}"})
    return markdown_table(rows, list(rows[0]))


def parity_pbo_table(s: dict) -> str:
    rows = [{"Space": SPACES[k], "Post's PBO": post, "Parity": s["parity"]["pbo"][k]["pbo"], "Rebuilt": s["pbo"][k]["pbo"]} for k, post in POST19["step6"].items()]
    return markdown_table(rows, list(rows[0]), {"Parity": "{:.3f}", "Rebuilt": "{:.3f}"})


def parity_step7_table(s: dict) -> str:
    rows = []
    for n, (cagr, sh, mdd, tax) in POST19["step7"].items():
        t = s["dynamic"]["tracks"][n]
        rows.append({"Track": n, "Post CAGR / Sharpe / max DD / CAGR after tax": f"{cagr:.1%} / {sh:.2f} / {mdd:.0%} / {tax:.1%}",
                     "Rebuilt CAGR / Sharpe (monthly, excess) / max DD / CAGR after tax": f"{t['gross']['cagr']:.1%} / {t['gross']['sharpe_post']:.2f} / {t['gross']['max_drawdown']:.0%} / {t['cagr_after_tax']:.1%}"})
    return markdown_table(rows, list(rows[0]))


def parity_step8_table(s: dict) -> str:
    rows = []
    for n, (wealth, ahead, worst, stretch, wh, worst_h) in POST19["step8"].items():
        p, pf = s["parity"]["step8"]["1.0"][n], s["parity"]["step8"]["0.5"][n]
        r, rh = s["relative"]["named"][n], s["relative"]["named_half"][n]
        rows.append({"Portfolio": n, "Post: wealth / ahead / worst / stretch": f"{wealth:.2f} / {ahead:.0%} / {worst:.0%} / {stretch}",
                     "Parity": f"{p['wealth']:.2f} / {p['share_ahead']:.0%} / {p['worst_point_daily']:.0%} / {p['longest_stretch_10y']}",
                     "Rebuilt": f"{r['wealth']:.2f} / {r['share_ahead']:.0%} / {r['worst_point_daily']:.0%} / {r['longest_stretch_10y']}",
                     "Post half: wealth / worst": f"{wh:.2f} / {worst_h:.0%}", "Parity half": f"{pf['wealth']:.2f} / {pf['worst_point_daily']:.0%}", "Rebuilt half": f"{rh['wealth']:.2f} / {rh['worst_point_daily']:.0%}"})
    return markdown_table(rows, list(rows[0]))


def parity_comments_table(s: dict) -> str:
    st, nt = s["strategies"], s["comments"]["no_trend_1972_1999"]
    c32 = st["C32"]["headline"]
    pc = POST19["comments"]
    dec = lambda n, k: st[n]["periods"][k]["cagr"]  # noqa: E731
    rows = [{"Comment": "3.2: 50 RSST / 25 UPRO / 25 ZROZ (CAGR, max DD, Sharpe)", "Post": f"{pc['C32'][0]:.1%} / {pc['C32'][1]:.0%} / {pc['C32'][2]:.2f}",
             "Rebuilt": f"{c32['cagr']:.1%} / {c32['max_drawdown']:.0%} / {c32['sharpe_post']:.2f}"},
            {"Comment": "4.1: CAGR 2000-2019, SPY / HALF / REL", "Post": " / ".join(f"{x:.1%}" for x in pc["decades_spy_half_rel_2000_2019"]),
             "Rebuilt": " / ".join(f"{dec(n, 'to_2019'):.1%}" for n in ("SPY", "HALF", "REL"))},
            {"Comment": "4.1: HALF minus SPY, CAGR by decade (2000s / 2010s / 2020-26)", "Post": None,
             "Rebuilt": " / ".join(f"{(dec('HALF', k) - dec('SPY', k)) * 100:+.1f} pp" for k in ("2000s", "2010s", "2020s"))},
            {"Comment": "4.1: REL minus SPY, CAGR by decade", "Post": None, "Rebuilt": " / ".join(f"{(dec('REL', k) - dec('SPY', k)) * 100:+.1f} pp" for k in ("2000s", "2010s", "2020s"))}]
    for n, post in pc["no_trend_1972_1999"].items():
        rows.append({"Comment": f"10.1: {n}, 1972-1999 (CAGR, max DD)", "Post": f"{post[0]:.1%} / {post[1]:.0%}", "Rebuilt": f"{nt[n]['cagr']:.1%} / {nt[n]['max_drawdown']:.0%}"})
    return markdown_table(rows, list(rows[0]))


TABLES = (headline_table, variants_table, dual_table, by_entry_table, telltale_table, stress_table, periods_table, robustness_table, gates_table, dsr_table, verdict_table, sweep_table, sweep_dist_table,
          sweep_top_table, sweep_zroz_table, premium_table, drag_table, bonds_table, alone_table, bootstrap_table, pbo_table, tracks_table, tracks_cost_table, blocks_table, choice_table,
          families_table, legacy_rule_table, rel_named_table, rel_search_table, price_table, er_table, spmo_table, parity_steps12_table, parity_sweep_table, parity_step3_table,
          parity_step4_table, parity_step5_table, parity_pbo_table, parity_step7_table, parity_step8_table, parity_comments_table)


# ---- figures ---------------------------------------------------------------------------------------
# Every series carries a second channel besides colour: marker symbols and dashes (charts.py) and value labels on bars.

ASSETS = ASSETS_DIR
SUB = "Rebuilt: fund series spliced onto simulations (SPMO a proxy), monthly rebalancing, 5 bps a side"


def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    import plotly.graph_objects as go
    from oq_tools.report import charts

    curves, prem, fr = extra["curves"], extra["prem"], extra["fr"]
    show = ["ZMIX", "ZAV", "NOB", "REL", BENCH]
    eq = pd.DataFrame({n: curves[n]["base"] for n in show})
    eq = eq / eq.iloc[0]
    _save(charts.line(eq, title="Growth of 1, 2000-2026", log=True, benchmark=BENCH, dashes=True, y_title="growth of 1 (log)", x_title="date", subtitle=SUB), "fig01-growth.png")
    _save(charts.line(eq / eq.cummax() - 1, title="Drawdown from the previous peak", percent=True, benchmark=BENCH, dashes=True, y_title="drawdown", x_title="date", subtitle=SUB),
          "fig02-underwater.png")

    # the 10,626 mixes by ZROZ weight, with the named mixes on top
    W5, st5 = extra["W5"], extra["st5"]
    z = W5[:, C.GRIDS["mixes_10626"].index("ZROZ")]
    band = np.where(z < 1e-9, "no ZROZ", np.where(z <= 0.30 + 1e-9, "ZROZ 5% to 30%", "ZROZ 35% or more"))
    pts = pd.DataFrame({"name": "", "cagr": st5["cagr"] * 100, "depth": -st5["max_drawdown"] * 100, "group": band})
    fig = charts.scatter(pts, x="depth", y="cagr", label="name", color="group", title="The 10,626 mixes: CAGR against maximum drawdown",
                         subtitle="Up and to the left of SPY's dashed lines beats it on both criteria; diamonds are the named mixes",
                         x_title="maximum drawdown (%, deeper to the right)", y_title="CAGR (%)")
    fig.update_traces(marker_opacity=0.35, marker_size=5)
    named = [n for n in ("ZMIX", "ZAV", "NOB", "HALF", "REL", BENCH) if n in s["strategies"]]
    nh = [s["strategies"][n]["headline"] for n in named]
    fig.add_trace(go.Scatter(x=[-h["max_drawdown"] * 100 for h in nh], y=[h["cagr"] * 100 for h in nh], text=named, mode="markers+text", textposition="top center", name="named",
                             marker=dict(symbol="diamond", size=12, color="#000000", line=dict(color="#ffffff", width=1.5))))
    spy = s["strategies"][BENCH]["headline"]
    fig.add_hline(y=spy["cagr"] * 100, line_dash="dash", line_color="#444444")
    fig.add_vline(x=-spy["max_drawdown"] * 100, line_dash="dash", line_color="#444444")
    _save(fig, "fig03-10626-cagr-vs-drawdown.png")

    # premium
    names = ["ZMIX", "ZAV", "NOB", "EVEN", "HALF", BENCH]
    df = pd.DataFrame({lab: [s["premium"][k][n]["cagr"] for n in names] for k, lab in (("1.0", "full premium"), ("0.5", "half premium"), ("0.0", "no premium"))}, index=names)
    _save(charts.bar(df, title="CAGR as the diversifiers' premium shrinks", value_format="{:.1%}", y_title="CAGR",
                     subtitle="Premium haircut as a constant daily drag toward the leg's baseline; SPY is untouched"), "fig04-premium-cagr.png")

    # bonds
    bn = ["ZMIX", "ZMIX_2XZROZ", "ZMIX_TMF", BENCH]
    be = pd.DataFrame({n: curves[n]["base"] for n in bn})
    _save(charts.line(be / be.iloc[0], title="The 25% bond sleeve: ZROZ, 2x ZROZ or TMF", log=True, benchmark=BENCH, dashes=True, y_title="growth of 1 (log)", x_title="date", subtitle=SUB),
          "fig05-bond-sleeves.png")

    # bootstrap
    bs = s["bootstrap"]
    bnames = [n for n in bs["half"] if n != BENCH]
    df = pd.DataFrame({"half premium": [bs["half"][n]["p_worse"] for n in bnames], "full premium": [bs["full"][n]["p_worse"] for n in bnames]}, index=bnames)
    fig = charts.bar(df, title="Chance the maximum drawdown is worse than SPY's", orientation="h", value_format="{:.0%}",
                     subtitle=f"Stationary bootstrap of the daily returns, {BARS['h5']['paths']} paths, mean block {BARS['h5']['mean_block']} days")
    fig.update_xaxes(tickformat=".0%")
    _save(fig, "fig06-bootstrap-drawdown.png")

    # PBO
    p = s["pbo"]
    rows = {"10,626 mixes": p["mixes_10626"]["pbo"], "1,771 mixes, no ZROZ": p["mixes_1771_no_zroz"]["pbo"], "231 mixes, bonds only": p["mixes_231_bonds"]["pbo"],
            "938 dynamic rules": s["dynamic"]["pbo"]["n_blocks_10"]["pbo"]}
    fig = charts.bar(pd.DataFrame({"PBO, 10 blocks": list(rows.values())}, index=list(rows)), title="Probability of backtest overfitting", value_format="{:.2f}", y_title="PBO",
                     subtitle="CSCV on monthly excess returns, ranked by Sharpe; the dashed line is the 0.5 bar")
    fig.add_hline(y=PBO_MAX, line_dash="dash", line_color="#444444")
    fig.update_yaxes(range=[0, 1.05])
    _save(fig, "fig07-pbo.png")

    # dynamic out of sample
    dc = extra["dyn"]["curves"]
    od = pd.DataFrame({n: dc[n] for n in ("C1", "C2", "NOB", "ZMIX", BENCH)})
    _save(charts.line(od / od.iloc[0], title="Out of sample, 2006-2026, after cost and 15% tax", log=True, benchmark=BENCH, dashes=True, y_title="growth of 1 (log)", x_title="date",
                      subtitle="C1 and C2 re-pick a rule every December from the 938; NOB and ZMIX are held; SPY buy and hold"), "fig08-dynamic-oos.png")

    # the families: best in hindsight against walk-forward
    fam = s["dynamic"]["families"]
    fn = [f for f in fam if f != "all"] + ["all"]
    df = pd.DataFrame({"best in hindsight": [fam[f]["c2"]["retro_sharpe"] for f in fn], "walk-forward (C2)": [fam[f]["c2"]["wf_sharpe"] for f in fn]}, index=fn)
    _save(charts.dot(df, title="Dynamic families: Sharpe picked in hindsight against walk-forward", x_title="Sharpe (excess of CASHX)",
                     subtitle="Each row is a family of rules; the gap between the two dots is what choosing the rule in advance costs"), "fig09-families.png")

    # SPY-relative level
    rn = ["ZAV", "NOB", "ZUPRO", "REL"]
    rl = pd.DataFrame({n: curves[n]["base"] / curves[BENCH]["base"] for n in rn})
    rl[BENCH] = 1.0
    _save(charts.line(rl, title="Wealth relative to SPY (1 = level with SPY)", benchmark=BENCH, dashes=True, y_title="mix / SPY", x_title="date", subtitle=SUB), "fig10-relative-to-spy.png")

    # the 53,130 search
    W, wealth, worst = extra["search_arrays"]
    u = W[:, C.GRIDS["search_53130"].index("UPRO")]
    band = np.where(u < 1e-9, "no UPRO", np.where(u <= 0.15 + 1e-9, "UPRO 5% to 15%", "UPRO 20% or more"))
    pts = pd.DataFrame({"name": "", "wealth": wealth, "worst": -worst * 100, "group": band})
    fig = charts.scatter(pts, x="worst", y="wealth", label="name", color="group", title="The 53,130 mixes: final wealth over SPY against the worst point",
                         subtitle="Up and to the left is better; the dashed line is the -15% cap of the registration",
                         x_title="worst point below SPY (%, deeper to the right)", y_title="final wealth over SPY (x)")
    fig.update_traces(marker_opacity=0.25, marker_size=4)
    fig.add_vline(x=15, line_dash="dash", line_color="#444444")
    _save(fig, "fig11-search-53130.png")


def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, np.ndarray):
        return _plain(o.tolist())
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer, np.floating)):
        return o.item()
    if isinstance(o, datetime.date):
        return o.isoformat()
    return o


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
