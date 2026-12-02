"""Leveraged ETF Analysis: a leveraged fund (LETF) over an underlying, compared with the underlying at 1x and with
the leverage that maximizes CAGR, plus the breakdown of volatility drag and fees, the curves of the 10 metrics by
leverage and a DCA over shuffled windows.


- Leverage `d > 1`: daily return `d·r − 1.1·(d−1)·(FFR + spread/252) − E/252`, the rule of `tickers.series`, with
  the expense scaled by `E(d) = ER·(d−1)/(L−1)` (L = chosen leverage). `d ≤ 1`: daily blend
  `d·r + (1−d)·r_cash` (CASHX), with no spread or expense.
- `backtest`: [underlying, chosen, optimal]. `fees_backtest`: [underlying, chosen, no ER, no ER and no financing
  cost]. `volatility_decay_backtest`: the underlying and the LETF, each with the original path, the "low vol" one
  (constant return per block of 63 sessions = geometric mean of the block) and the "zero vol" one (constant return).
  The LETFs of those paths apply the same leverage to the smoothed return.
- Curves: 0.1x grid (0 to 5x; stops when CAGR < −90%) plus a 0.01x refinement within ±0.09x of the best coarse point.
  `optimal_leverage` = argmax of CAGR on the full grid.
- DCA: one contribution per date (base day included), `v₀ = c₀`, `v_k = v_{k−1}(1+r_k) + c_k`, with `c_k` growing
  continuously. Each shuffle reorders contiguous blocks of the whole window, the same for underlying, LETF,
  benchmark (SPYSIM) and cash. `run()` draws the shuffles with its own generator, per seed; everything after the
  draw is deterministic.
"""

from __future__ import annotations

import math
import warnings

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.retirement import sequence_risk as sq
from oq_tools.core import tickers
from oq_tools.core.validate import checked

TD = bt.TRADING_DAYS
MAX_LEVERAGE = 5.0
COARSE, FINE = 0.1, 0.01
REFINE = 9  # ±0.09x in steps of 0.01x
STOP_CAGR = -90.0
MIN_TRACKING_ERROR = 1e-4  # annualized tracking error (%) below which it is treated as zero (IR NaN)
MIN_EXCESS_STD = 0.01  # annualized deviation (%) of the excess return below which the Sharpe ratio is NaN
SW = 1.1  # same financing factor as `tickers.series`
LOW_VOL_BLOCK = 63  # sessions per block of the "low vol" path
BLOCKS = (4, 13)  # number of blocks per shuffle
MIN_BLOCK_FRAC = 0.04  # smallest block, as a fraction of the window (limit ceil(n/25))
SCENARIO_PCTS = (("best", "Best", 100), ("p75", "75th Percentile", 75), ("median", "Median", 50),
                 ("p25", "25th Percentile", 25), ("worst", "Worst", 0))  # output order
SUMMARY_PCTS = (("p1", 1), ("p5", 5), ("p25", 25), ("p50", 50), ("p75", 75), ("p95", 95), ("p99", 99))
NAN = float("nan")

# Keys of the backtest block that this tool returns empty.
_EMPTY_LISTS = ["currency_usage", "locked_tabs", "holding_period_statistics", "drawdowns", "allocations",
                "ticker_allocations", "allocation_labels", "ls_stats", "withdrawal_surface", "withdrawal_start_rates",
                "errors", "annual_returns", "quarterly_returns", "monthly_returns", "weekly_returns", "daily_returns",
                "annual_return_statistics", "quarterly_return_statistics", "monthly_return_statistics",
                "weekly_return_statistics", "daily_return_statistics", "corrs", "betas", "weekly_corrs", "weekly_betas",
                "monthly_corrs", "monthly_betas", "quarterly_corrs", "quarterly_betas", "annual_corrs", "annual_betas",
                "rebalancing_stats", "rebalancing_events", "cashflow_events",
                *[f"{k}_stats_{h}" for k in ("sw", "pw", "swr", "pwr") for h in (10, 15, 20, 25, 30, 35, 40, "rw")]]
_STAT_NAN = ["mwrr", "nom_end_val", "total_contributions", "beta", "benchmark_corr", "benchmark_corr_monthly",
             "beta_monthly", "benchmark_corr_annual", "beta_annual", "upside_correlation", "downside_correlation",
             "upside_beta", "downside_beta", "alpha_daily", "alpha_annualized", "upside_capture", "downside_capture",
             "upside_capture_monthly", "downside_capture_monthly", "upside_capture_annual", "downside_capture_annual",
             "active_return", "tracking_error", "information_ratio", "m2"]
_DATE_KEYS = ["max_drawdown_peak_date", "max_drawdown_bottom_date", "max_drawdown_recovery_date",
              "longest_drawdown_peak_date", "longest_drawdown_bottom_date", "longest_drawdown_recovery_date"]
METRIC_CHARTS = (("cagr", "cagr"), ("vol", "std"), ("max_drawdown", "max_drawdown"), ("avg_drawdown", "avg_drawdown"),
                 ("longest_drawdown", "max_drawdown_years"), ("sharpe", "sharpe"), ("sortino", "sortino"),
                 ("calmar", "calmar"), ("ulcer_index", "ulcer_index"), ("upi", "upi"))
NOTES = [
    "LETF Analysis compares the underlying at 1x, the selected leverage, and the fixed leverage that maximizes CAGR "
    "over the backtest window.",
    "For 0x to 1x, the path is modeled as a daily rebalanced mix of TBILL and the underlying: r(x) = (1 - x) * r_f + "
    "x * r_u. No spread or expense ratio is applied below 1x.",
    "For leverage above 1x, expense ratio is scaled linearly by extra leverage: E(x) = selected_expense_ratio * (x - 1) "
    "/ (selected_leverage - 1). Borrowing spread is kept constant across tested leverages.",
    "Optimal leverage is found with a two-stage search: a coarse scan at 0.10x increments that stops once CAGR falls "
    "below -90%, then a 0.01x refinement within +/-0.09x of the best coarse region.",
    "A separate breakeven leverage search looks for the highest leverage with 0% CAGR by bracketing a sign change on "
    "the coarse grid and refining it with bisection.",
    "Pro+ and Max are positioned for richer LETF diagnostics as more tabs and outputs are added.",
]


class Market:
    """Backtest window: returns of the underlying, of cash and of the benchmark, and the financing cost."""

    def __init__(self, body: dict):
        if body.get("target_currency", "USD") != "USD":
            raise NotImplementedError("LETF Analysis is only supported in USD")
        if float(body["leverage"]) <= 1:
            raise ValueError("the chosen leverage must be above 1x")
        self.body = body
        self.ticker = body["underlying_ticker"].upper()
        self.leverage = float(body["leverage"])
        self.er = float(body["expense_ratio"])
        self.spread = float(body["borrowing_spread"])
        self.start_value = float(body["start_value"])
        prices = bt.load_prices([self.ticker, "SPYSIM", bt.RISK_FREE], (body["start_date"], body["end_date"]))
        # Base day: the last session UP TO start_date.
        under = prices[[self.ticker]].dropna()
        first = under.index[under.index <= pd.Timestamp(body["start_date"])]
        under = bt.sessions(under.loc[(first[-1] if len(first) else pd.Timestamp(body["start_date"])):
                                      pd.Timestamp(body["end_date"])], body)
        self.px = under.join(prices[["SPYSIM", bt.RISK_FREE]], how="left").ffill()
        self.index = self.px.index
        full = prices[self.ticker].dropna()
        before = full.loc[:self.index[0]]
        # The underlying's DCA path starts on the session BEFORE the base day (value 10,000 there): on the base day it
        # is already worth 10,000·(1 + base-day return). Without a previous session the factor is 1.
        self.pre_factor = float(before.iloc[-1] / before.iloc[-2]) if len(before) > 1 else 1.0
        rets = self.px.pct_change().iloc[1:]
        self.r_u, self.r_bench, self.r_cash = (rets[c] for c in (self.ticker, "SPYSIM", bt.RISK_FREE))
        self.financing = tickers._financing("EFFRX", self.index)  # daily cost of cash on each session
        self.fr = self.financing.iloc[1:]

    def expense(self, d: float) -> float:
        """Yearly expense (%) at leverage `d`; zero up to 1x."""
        return max(self.er * (d - 1) / (self.leverage - 1), 0.0)

    def returns(self, d: float, r_u: pd.Series | np.ndarray | None = None, expense: bool = True,
                financing: bool = True) -> np.ndarray:
        """Daily returns at leverage `d` over the returns `r_u` (default: the underlying's)."""
        r_u = self.r_u.to_numpy() if r_u is None else r_u
        if d <= 1:
            return d * r_u + (1 - d) * self.r_cash.to_numpy()
        r = tickers.levered(r_u, d, SW, self.spread, self.fr.to_numpy()) if financing else d * r_u
        return np.clip(r - (self.expense(d) if expense else 0) / 100 / TD, -1, None)

    def value(self, r: np.ndarray) -> pd.Series:
        return pd.Series(self.start_value * np.r_[1.0, np.cumprod(1 + r)], index=self.index)


def metrics(mk: Market, v: pd.Series) -> dict:
    """Statistics of path `v` (no cashflow): `backtest.stats` + the longest drawdown in years."""
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")  # paths without drawdown: empty means and divisions by zero become NaN
        s = bt.stats(v, v.iloc[-1], mk.r_cash.to_numpy(), NAN)
    s["max_drawdown_years"] = bt.drawdown_dates(v)["max_drawdown_years"]
    ex = v.to_numpy()[1:] / v.to_numpy()[:-1] - 1 - mk.r_cash.to_numpy()
    if ex.std() * math.sqrt(TD) * 100 < MIN_EXCESS_STD:  # path with (almost) no volatility: 0/0
        s["sharpe"] = NAN
    if s["max_drawdown"] == 0:  # path without drawdown (constant return): the mean is zero and the ratios NaN
        s["avg_drawdown"] = 0.0
    return {k: (NAN if isinstance(x, float) and math.isinf(x) else x) for k, x in s.items()}


def stat_row(s: dict) -> dict:
    """Row of `stats` as this tool returns it: only the path's own metrics; the rest is NaN/None."""
    out = {k: NAN for k in _STAT_NAN} | {k: None for k in _DATE_KEYS} | {"diversification_ratio": None}
    return out | {k: float(v) for k, v in s.items() if k != "total_contributions"}


def backtest_block(mk: Market, paths: list[pd.Series]) -> dict:
    """Backtest block with the given paths: history, drawdown and `stats` (one row per path)."""
    ts = bt._ts(mk.index)
    block = {k: [] for k in _EMPTY_LISTS}
    block.update({
        "target_currency": "USD", "detail_level": "full", "rolling_distribution_statistics": {},
        "income": {"summaries": [], "daily_income": [], "cumulative_income": []},
        "attribution": {"portfolios": [], "dollar_basis": "CASHFLOW_INCLUSIVE", "return_basis": "CASHFLOW_FREE",
                        "risk_frequency": "DAILY"},
        "asset_statistics": {"assets": [], "portfolio_assets": []}, "limiting_ticker": "",
        "benchmark_ticker_used": "SPYSIM", "benchmark_explicit": False,
        "start_date": mk.index[0].strftime("%Y-%m-%d"), "end_date": mk.index[-1].strftime("%Y-%m-%d"),
        **{k: None for k in ("treasury_yield_start", "treasury_yield_end", "treasury_yield_avg", "tbill_start",
                             "tbill_end", "tbill_avg", "interest_rate_series", "interest_rate_labels")},
        "charts": {
            "history": [ts] + [v.round(2).tolist() for v in paths],
            "drawdown": [ts] + [np.round(bt.drawdown(v.to_numpy()) * 100, 2).tolist() for v in paths],
            "seasonality": [], "seasonality_years": [],
            "rolling": {k: [] for k in ("cagr", "std", "cum_return", "sharpe", "sortino", "excess_cagr", "skewness",
                                        "kurtosis", "full_kelly", "benchmark_corr", "beta", "swr", "pwr")},
        },
        "stats": [stat_row(metrics(mk, v)) for v in paths],
    })
    return block


def low_vol(r: np.ndarray) -> np.ndarray:
    """Constant return within each block of 63 sessions (the last may be shorter) = geometric mean of the block."""
    out = np.empty_like(r)
    for a in range(0, len(r), LOW_VOL_BLOCK):
        out[a:a + LOW_VOL_BLOCK] = np.expm1(np.log1p(r[a:a + LOW_VOL_BLOCK]).mean())
    return out


def zero_vol(r: np.ndarray) -> np.ndarray:
    return np.full_like(r, np.expm1(np.log1p(r).mean()))


def main_blocks(mk: Market, optimal: float) -> dict:
    """`backtest`, `fees_backtest` e `volatility_decay_backtest`."""
    L = mk.leverage
    und, sel = mk.value(mk.r_u.to_numpy()), mk.value(mk.returns(L))
    ru = mk.r_u.to_numpy()
    low, zero = low_vol(ru), zero_vol(ru)
    return {
        "backtest": backtest_block(mk, [und, sel, mk.value(mk.returns(optimal))]),
        "fees_backtest": backtest_block(mk, [und, sel, mk.value(mk.returns(L, expense=False)),
                                             mk.value(mk.returns(L, expense=False, financing=False))]),
        "volatility_decay_backtest": backtest_block(mk, [und, mk.value(low), mk.value(zero), sel,
                                                         mk.value(mk.returns(L, low)), mk.value(mk.returns(L, zero))]),
    }


def curves(mk: Market) -> dict:
    """Leverage grid, the 10 metrics per point, the optimum and the zero-CAGR leverage."""
    grid: dict[float, dict] = {}

    def at(x: float) -> dict:
        if x not in grid:
            grid[x] = metrics(mk, mk.value(mk.returns(x)))
        return grid[x]

    coarse = [round(i * COARSE, 2) for i in range(int(round(MAX_LEVERAGE / COARSE)) + 1)]
    scanned = []
    for x in coarse:
        scanned.append(x)
        if at(x)["cagr"] < STOP_CAGR:
            break
    best = max(scanned, key=lambda x: grid[x]["cagr"])
    for j in range(-REFINE, REFINE + 1):
        x = round(best + j * FINE, 2)
        if 0 <= x <= MAX_LEVERAGE and x <= scanned[-1]:
            at(x)
    zero = breakeven(mk, scanned, at)
    if zero is not None:
        at(zero)  # the zero-CAGR point joins the grid
    xs = sorted(grid)
    opt = max(xs, key=lambda x: grid[x]["cagr"])
    out = {"optimal_leverage": opt, "zero_cagr_leverage": zero}
    for name, key in METRIC_CHARTS:
        ys = [None if math.isnan(grid[x][key]) else float(grid[x][key]) for x in xs]
        if name == "cagr" and zero is not None:
            ys[xs.index(zero)] = 0.0  # the crossing point is reported with CAGR exactly 0 (x is rounded)
        out[f"leverage_{name}_chart"] = [xs, ys]
    return out


def breakeven(mk: Market, scanned: list[float], at) -> float | None:
    """Largest leverage with CAGR 0: the last sign change on the coarse grid, refined by bisection and rounded to
    4 decimals."""
    cagr = [at(x)["cagr"] for x in scanned]
    for i in range(len(scanned) - 2, -1, -1):
        if cagr[i] > 0 >= cagr[i + 1]:
            lo, hi = scanned[i], scanned[i + 1]
            for _ in range(40):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if metrics(mk, mk.value(mk.returns(mid)))["cagr"] > 0 else (lo, mid)
            return round((lo + hi) / 2, 4)
    return None


def setup(mk: Market, d: float) -> str:
    """Equivalent ticker: `T?L=…&E=…&SP=…` above 1x; below it, the blend of T-bill and underlying."""
    if d <= 1:
        return f"TBILL {(1 - d) * 100:.2f}% + {mk.ticker} {d * 100:.2f}%"
    return f"{mk.ticker}?L={d:g}&E={round(mk.expense(d), 6):g}&SP={mk.spread:g}"


# --- DCA -----------------------------------------------------------------------------------------------------------

def contributions(n: int, body: dict) -> np.ndarray:
    """Contributions on the n+1 dates (base day included): continuous growth, `yearly/252 · (1+g)^(k/252)`."""
    growth = 1 + body["annual_contribution_growth_rate"] / 100
    return body["starting_annual_contribution"] / TD * growth ** (np.arange(n + 1) / TD)


def dca_values(rets: np.ndarray, c: np.ndarray, path: bool = False) -> np.ndarray:
    """`v₀ = c₀`, `v_k = v_{k−1}(1+r_k) + c_k` for each row of `rets` (scenarios × n)."""
    return sq.values(np.pad(rets, ((0, 0), (1, 0))), c, path=path)


def draw(rng: np.random.Generator, count: int, n: int) -> list[list[tuple[int, int]]]:
    """Blocks (start, end) of each shuffle, in shuffled order."""
    return [sq.draw_blocks(rng, n, BLOCKS, MIN_BLOCK_FRAC)[0] for _ in range(count)]


def _summary(x: np.ndarray, win: np.ndarray) -> dict:
    """minimum..maximum, mean, deviation (ddof 0), % of wins and mean of wins/losses."""
    p = np.percentile(x, [q for _, q in SUMMARY_PCTS])
    wins, loss = x[win], x[~win]
    return {"minimum": float(x.min()), **{k: float(v) for (k, _), v in zip(SUMMARY_PCTS, p)},
            "maximum": float(x.max()), "mean": float(x.mean()), "std": float(x.std()),
            "win_pct": float(win.mean() * 100), "mean_win": float(wins.mean()) if len(wins) else None,
            "mean_loss": float(loss.mean()) if len(loss) else None, "scenario_count": int(len(x))}


def summaries(und_end: np.ndarray, letf_end: np.ndarray, ratio: np.ndarray, contributed: float) -> dict:
    """`summary_stats`. A win = final value above the total contributed (and ratio above 1)."""

    return {"underlying_end_value": _summary(und_end, und_end > contributed),
            "letf_end_value": _summary(letf_end, letf_end > contributed),
            "letf_to_underlying_ratio": _summary(ratio, ratio > 1)}


def representatives(ratio: np.ndarray) -> list[tuple[str, str, int]]:
    """(key, label, shuffle index) in the ranking by ratio: position `⌊q·(N−1)⌋`."""
    order = np.argsort(ratio, kind="stable")
    return [(key, label, int(order[int(q / 100 * (len(ratio) - 1))])) for key, label, q in SCENARIO_PCTS]


def annual_corr_beta(twr: pd.Series, bench: pd.Series) -> dict:
    """Yearly correlation and beta, which here (unlike the backtester) drop the first year when it is partial; an
    incomplete last year is dropped too, as in `backtest.relative_stats`."""
    pv, qv = bt.period_values(twr, "Yearly"), bt.period_values(bench, "Yearly")
    a, b = pv[1:] / pv[:-1] - 1, qv[1:] / qv[:-1] - 1
    first = bt.PERIOD_KEYS["Yearly"](twr.index[:1])[0] == bt.PERIOD_KEYS["Yearly"](twr.index[1:2])[0]
    last = len(a) - (0 if pd.offsets.BYearEnd().is_on_offset(twr.index[-1]) else 1)
    a, b = a[int(first):last], b[int(first):last]
    return {"benchmark_corr_annual": np.corrcoef(a, b)[0, 1], "beta_annual": bt._beta(a, b)}


def scenario_stats(mk: Market, r_asset: np.ndarray, r_bench: np.ndarray, r_cash: np.ndarray, c: np.ndarray) -> dict:
    """Full statistics of a DCA path: path metrics (no cashflow), relative to the benchmark, and MWRR."""
    twr = mk.value(r_asset)
    final = float(dca_values(r_asset[None], c)[0])
    s = bt.stats(twr, final, r_cash, float(c.sum()))
    s["nom_end_val"] = final
    dates = list(mk.index) + [mk.index[-1]]
    s["mwrr"] = bt.xirr(dates, [-x for x in c] + [final])
    s.update(bt.drawdown_dates(twr))
    bench = mk.value(r_bench)
    s.update(bt.relative_stats(twr, bench, r_cash, mk.px[bt.RISK_FREE]))
    s.update(annual_corr_beta(twr, bench))
    if s["tracking_error"] < MIN_TRACKING_ERROR:  # portfolio = benchmark: IR is 0/0
        s["information_ratio"] = NAN
    s["diversification_ratio"] = None
    return {k: (None if v is None else (float(v) if not isinstance(v, str) else v)) for k, v in s.items()}


def scenario(mk: Market, key: str, label: str, order: np.ndarray, c: np.ndarray) -> dict:
    """Scenario with the returns in the order `order` (a permutation of the n sessions)."""
    r_u, r_l = mk.r_u.to_numpy()[order], mk.returns(mk.leverage)[order]
    r_b, r_c = mk.r_bench.to_numpy(), mk.r_cash.to_numpy()  # benchmark and cash stay in the original order
    ts = bt._ts(mk.index)
    pre = mk.start_value * mk.pre_factor
    und_dca, letf_dca = dca_values(r_u[None], c, path=True)[0], dca_values(r_l[None], c, path=True)[0]
    rd = lambda x: [round(float(v), 2) for v in x]
    return {
        "key": key, "label": label, "underlying_final_value": float(und_dca[-1]), "letf_final_value": float(letf_dca[-1]),
        "letf_to_underlying_ratio": float(letf_dca[-1] / und_dca[-1]),
        "stats": [scenario_stats(mk, r_u, r_b, r_c, c), scenario_stats(mk, r_l, r_b, r_c, c)],
        "asset_paths": [ts, rd(pre * np.r_[1.0, np.cumprod(1 + r_u)]), rd(mk.start_value * np.r_[1.0, np.cumprod(1 + r_l)])],
        "dca_paths": [ts, rd(und_dca), rd(letf_dca), rd(np.cumsum(c))],
    }


def dca(mk: Market, shuffles: int, rng: np.random.Generator) -> dict:
    n = len(mk.r_u)
    c = contributions(n, mk.body)
    r_u, r_l = mk.r_u.to_numpy(), mk.returns(mk.leverage)
    orders = [sq.block_index(b) for b in draw(rng, shuffles, n)]
    idx = np.stack(orders)
    und_end = dca_values(r_u[idx], c)
    letf_end = dca_values(r_l[idx], c)
    ratio = letf_end / und_end
    scen = [scenario(mk, "real", "Real", np.arange(n), c)]
    scen += [scenario(mk, key, label, orders[i], c) for key, label, i in representatives(ratio)]
    return {"ratio_distribution": [float(x) for x in ratio],
            "summary_stats": summaries(und_end, letf_end, ratio, float(c.sum())), "scenarios": scen}


# --- response ------------------------------------------------------------------------------------------------------

def _pct(x: float) -> str:
    return f"{x:g}%"


def summary_rows(mk: Market, out: dict, body: dict) -> list[dict]:
    zero = out["zero_cagr_leverage"]
    zero_txt = "Not found in 0x to 5x" if zero is None else f"{zero:g}x"
    zero_setup = zero_txt if zero is None else out["zero_cagr_ticker"]
    rows = [("Underlying ticker", mk.ticker), ("Selected setup", out["synthetic_ticker"]),
            ("Selected leverage", f"{mk.leverage:g}x"), ("Selected expense ratio", _pct(mk.er)),
            ("Borrowing spread", _pct(mk.spread)), ("Optimal leverage", f"{out['optimal_leverage']:g}x"),
            ("Optimal expense ratio", _pct(out["optimal_expense_ratio"])), ("Optimal setup", out["optimal_ticker"]),
            ("Zero CAGR leverage", zero_txt), ("Zero CAGR setup", zero_setup),
            ("Starting value", f"${mk.start_value:,.2f}"), ("DCA shuffles", str(body["num_shuffles"])),
            ("Starting annual contributions", f"${body['starting_annual_contribution']:,.2f}"),
            ("Annual contribution growth rate", _pct(body["annual_contribution_growth_rate"])),
            ("Result mode", "FULL")]
    return [{"label": a, "value": b} for a, b in rows]


@checked
def run(body: dict, seed: int = 0) -> dict:
    """Full response (the request has no seed; the DCA draw comes from `seed`)."""
    mk = Market(body)
    cv = curves(mk)
    opt, zero = cv["optimal_leverage"], cv["zero_cagr_leverage"]
    out = {
        "target_currency": "USD",
        "currency_usage": [{"ticker": mk.ticker, "native_currency": "USD", "target_currency": "USD", "converted": False}],
        "effective_start_date": mk.index[0].strftime("%Y-%m-%d"), "effective_end_date": mk.index[-1].strftime("%Y-%m-%d"),
        "limiting_ticker": "", "underlying_ticker": mk.ticker, "leverage": mk.leverage, "expense_ratio": mk.er,
        "borrowing_spread": mk.spread, "start_value": mk.start_value,
        "avg_ffr_rate": float(mk.financing.mean() * TD * 100), "synthetic_ticker": setup(mk, mk.leverage),
        "optimal_leverage": opt, "optimal_expense_ratio": mk.expense(opt), "optimal_ticker": setup(mk, opt),
        "zero_cagr_leverage": zero, "zero_cagr_ticker": "" if zero is None else setup(mk, zero),
        **{k: v for k, v in cv.items() if k.endswith("_chart")},
        "detail_level": "PRO_PLUS", **main_blocks(mk, opt),
        "dca": dca(mk, int(body["num_shuffles"]), np.random.default_rng(seed)),
        "notes": NOTES, "errors": [],
    }
    out["summary_rows"] = summary_rows(mk, out, body)
    return out
