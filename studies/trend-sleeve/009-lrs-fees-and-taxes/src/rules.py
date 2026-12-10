"""Study trend-sleeve/009: what the study decides on top of the tools. It builds tactical requests for the LRS family of rules, hands them
to the tax engines that already exist (`oq_tools.tactical.simulate` for the Brazilian regimes, with the PTAX for Law 14,754;
`oq_tools.tactical.turnover_tax` for the US lots) and measures the result. There is no tax code here: only bodies, windows and metrics.

Everything takes plain arrays, series or the tools' own result objects, so the tests run on synthetic prices.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.core import backtest as bt, sim
from oq_tools.tactical import symphony, tactical, turnover_tax

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
REGIMES = META["tax_regimes"]
BASE_COST = META["costs"]["base_bps"] / 100          # percent, the tactical tool's unit (0.05 = 5 bps)
INITIAL = 10_000.0
# the US lot report charges `trading_cost` on the one-way turnover of a trade, `core.sim` on every order: a full switch is turnover 1
# in the first and two orders in the second, so the US runs take twice the cost to make a full switch cost the same
US_COST_FACTOR = 2.0
YEAR = bt.DAYS_PER_YEAR


# ---- bodies ----------------------------------------------------------------------------------------------------------

def _ind(kind: str, ticker: str, n: int | None, delay: int) -> dict:
    return {"type": kind, "ticker": ticker, "lookback": n, "delay": delay or None, "ticker_2": None, "value": None}


def ma_body(kind: str, n: int, tol: float, on: str, off: str, *, signal: str = "SPYSIM", delay: int = 1, start: str, end: str,
            cost: float = 0.0) -> dict:
    """Tactical request: `on` (100%) while Price(signal) is above its `n`-day average (`kind` "sma" or "ema") by the tolerance band
    (`tol` in percent), `off` (100%) otherwise. `delay` sessions on both indicators; `cost` is the tool's `trading_cost` (percent)."""
    kind = kind.upper()
    if kind not in ("SMA", "EMA"):
        raise ValueError(f"kind must be 'sma' or 'ema': got {kind!r}")
    return {"name": f"{signal} {kind}{n} {tol:g}%", "start_date": start, "end_date": end, "start_val": INITIAL, "trading_cost": cost,
            "signals": [{"name": "s", "comparison": ">", "tolerance": tol or None, "tolerance_mode": "SYMMETRIC",
                         "tolerance_below": None, "tolerance_above": None, "use_total_return": True,
                         "indicator_1": _ind("Price", signal, None, delay), "indicator_2": _ind(kind, signal, n, delay)}],
            "allocations": [{"name": "On", "signals": ["s"], "nots": [False], "ops": [], "tickers": [{"ticker": on, "percent": 100}]},
                            {"name": "Off", "signals": [], "nots": [], "ops": [], "tickers": [{"ticker": off, "percent": 100}]}]}


def with_tax(body: dict, regime: str) -> dict:
    """The request with the tax keys of a registered regime: `tax_rate` and `tax_carry_loss` for a Brazilian one (the tactical tool's
    simulated execution), the short and long term rates, the lot method and the liquidation for a US one (the lot report)."""
    r = REGIMES[regime]
    if regime == "none":
        return dict(body)
    if r["tool"] == "turnover_tax":
        return {**body, "short_term_tax_rate": r["short_term_tax_rate"], "long_term_tax_rate": r["long_term_tax_rate"],
                "tax_lot_method": r["tax_lot_method"], "liquidate_at_end": r["liquidate_at_end"],
                "trading_cost": body.get("trading_cost", 0.0) * US_COST_FACTOR}
    return {**body, "tax_rate": r["tax_rate"], "tax_carry_loss": r["tax_carry_loss"]}


def is_us(regime: str) -> bool:
    return REGIMES[regime].get("tool") == "turnover_tax"      # `none` (gross) names no tool


def uses_fx(regime: str) -> bool:
    return REGIMES[regime].get("fx") not in (None, "none")


def grid_cells() -> list[tuple[str, int, int]]:
    """The 132 settings of the ranking test, (kind, lookback, tolerance in percent)."""
    g = META["grid"]
    cells = [(k, n, t) for k in g["kinds"] for n in g["lookbacks"] for t in g["tolerance_pct"]]
    assert len(cells) == g["cells"] == 132, f"the registered grid has {g['cells']} cells, the code built {len(cells)}"
    return cells


def rolling_windows(dates: pd.DatetimeIndex) -> list[tuple[int, str, str]]:
    """The 26 windows of 31 calendar years: first session of January of Y to the last session of December of Y+30, Y = 1970 to 1995.
    Returns (Y, first session, last session) as dates in text."""
    w = META["windows"]["rolling"]
    out = []
    for y in range(w["first_start_year"], w["last_start_year"] + 1):
        inside = dates[(dates >= f"{y}-01-01") & (dates <= f"{y + w['years'] - 1}-12-31")]
        out.append((y, inside[0].strftime("%Y-%m-%d"), inside[-1].strftime("%Y-%m-%d")))
    assert len(out) == w["windows"], f"the registered rolling set has {w['windows']} windows, the code built {len(out)}"
    return out


# ---- runs ------------------------------------------------------------------------------------------------------------

def run_br(body: dict, regime: str, *, fx: pd.Series | None = None, commission: dict | None = None) -> sim.SimResult:
    """A Brazilian regime (or the gross run with `none`) through the tactical tool's simulator; the PTAX goes in only for the regimes
    that take it (Law 14,754 in reais), whatever `fx` the caller passes."""
    opts = {}
    if uses_fx(regime) and fx is not None:
        opts["fx"] = fx
    if commission:
        opts["commission"] = commission
    return tactical.simulate(with_tax(body, regime), **opts)


def run_us(body: dict, regime: str) -> dict:
    """A US regime through the lot report of the tactical path: `turnover_taxes` (annual, lots, `after_tax_overlay`) and `turnover`."""
    return turnover_tax.tactical_report(with_tax(body, regime))


def _base_params(weights: dict[str, float], rebalance: str, start: str, end: str) -> dict:
    return {"start_date": start, "end_date": end, "start_val": INITIAL, "adj_inflation": False, "benchmark_ticker": "SPYSIM",
            "cashflow": 0, "cashflow_freq": "Yearly", "cashflow_offset": 0, "rolling_window": 60, "target_currency": "USD",
            "one_time_cashflows": [], "cashflow_legs": [],
            "backtests": [{"invest_dividends": True, "rebalance_freq": {"none": "None", "yearly": "Yearly"}[rebalance],
                           "rebalance_offset": 0, "allocation": {t: w * 100 for t, w in weights.items()}, "drag": 0,
                           "absolute_dev": 0, "relative_dev": 0}]}


def run_static_us(weights: dict[str, float], rebalance: str, regime: str, *, start: str, end: str, cost: float = 0.0) -> dict:
    """A constant-weight comparator through the lot report of a plain backtest (the same engine as `run_us`)."""
    r = REGIMES[regime]
    body = {"base_params": _base_params(weights, rebalance, start, end), "portfolio_index": 0,
            "trading_cost": cost * US_COST_FACTOR, "short_term_tax_rate": r["short_term_tax_rate"],
            "long_term_tax_rate": r["long_term_tax_rate"], "tax_lot_method": r["tax_lot_method"],
            "liquidate_at_end": r["liquidate_at_end"]}
    return turnover_tax.run(body)


def run_static_br(weights: dict[str, float], rebalance: str, regime: str, *, closes: pd.DataFrame, opens: pd.DataFrame | None = None,
                  cost: float = 0.0, fx: pd.Series | None = None, commission: dict | None = None) -> sim.SimResult:
    """A constant-weight comparator through `core.sim`: bought on the first session, held (`none`) or rebalanced on the first session of
    each calendar year (`yearly`). `closes` are the prices of the window (columns = the tickers of `weights`); `cost` is in percent."""
    r = REGIMES[regime]
    closes = closes[list(weights)]
    W = pd.DataFrame({t: w for t, w in weights.items()}, index=closes.index)
    schedule = closes.groupby(closes.index.year).head(1).index if rebalance == "yearly" else None
    return sim.simulate(W, opens if opens is not None else symphony.opens(closes), closes, exec="close", cost=cost / 100,
                        tax_rate=(r.get("tax_rate", 0) / 100) if regime != "none" else 0.0, carry_loss=bool(r.get("tax_carry_loss")),
                        min_change=0.1, schedule=schedule, initial=INITIAL,
                        fx=fx if uses_fx(regime) else None, commission=commission)


# ---- metrics ---------------------------------------------------------------------------------------------------------

def years_of(index: pd.DatetimeIndex) -> float:
    return (index[-1] - index[0]).days / YEAR


def cagr(final: float, initial: float, years: float) -> float:
    return float((final / initial) ** (1 / years) - 1)


def mdd(values: np.ndarray | pd.Series) -> float:
    v = np.asarray(values, float)
    return float((v / np.maximum.accumulate(v) - 1).min())


def sharpe_excess(equity: pd.Series, cash: pd.Series) -> float:
    """Sharpe of the daily return in excess of the cash series (CASHX), annualised with sqrt(252)."""
    ex = (equity.pct_change() - cash.reindex(equity.index).pct_change()).dropna()
    return float(ex.mean() / ex.std(ddof=1) * np.sqrt(252)) if ex.std(ddof=1) > 0 else float("nan")


def _row(*, gross_final: float, net_final: float, gross_eq: pd.Series, net_eq: pd.Series, cash: pd.Series | None) -> dict:
    years = years_of(gross_eq.index)
    g, n = cagr(gross_final, INITIAL, years), cagr(net_final, INITIAL, years)
    return {"years": years, "gross_final": float(gross_final), "net_final": float(net_final), "cagr": g, "cagr_tax": n,
            "drag_pp": (g - n) * 100, "total_drag": float(1 - net_final / gross_final), "mdd": mdd(gross_eq), "mdd_tax": mdd(net_eq),
            "sharpe": sharpe_excess(gross_eq, cash) if cash is not None else None,
            "sharpe_tax": sharpe_excess(net_eq, cash) if cash is not None else None}


def br_row(res: sim.SimResult, *, liquidated: bool, cash: pd.Series | None = None) -> dict:
    """Gross and taxed result of a `core.sim` run. `liquidated`: both sides at the value if everything were sold at the last close
    (the taxed one net of the tax still due); otherwise the last value of each equity curve."""
    g, n = res.gross, res.net
    row = _row(gross_final=g.liquidation_after_tax if liquidated else g.equity.iloc[-1],
               net_final=n.liquidation_after_tax if liquidated else n.equity.iloc[-1],
               gross_eq=g.equity, net_eq=n.equity, cash=cash)
    paid = n.taxes["tax"] if "tax" in n.taxes else pd.Series(dtype=float)
    return {**row, "tax_paid": float(paid.sum()), "tax_years": int((paid > 1e-9).sum()), "trade_days_per_year": n.trade_days / row["years"],
            "commissions": float(n.commissions), "liquidated": liquidated, "tax_by_year": {int(y): float(t) for y, t in zip(n.taxes["year"], paid)}}


def us_row(rep: dict, *, cash: pd.Series | None = None) -> dict:
    """Gross and taxed result of a lot report (`tactical_report` or the plain backtest `run`): the overlay's pre-tax and after-tax
    ending values (the after-tax one includes the liquidation when the request asked for it) and the two curves of its chart."""
    tx = rep["turnover_taxes"]
    ov, s = tx["after_tax_overlay"], tx["summary"]
    stamps, pre, post = ov["chart"]
    idx = pd.to_datetime(stamps, unit="s").normalize()
    pre_s, post_s = pd.Series(pre, index=idx), pd.Series(post, index=idx)
    row = _row(gross_final=ov["pre_tax_ending_value"], net_final=ov["after_tax_ending_value"], gross_eq=pre_s, net_eq=post_s, cash=cash)
    gain = s["short_term_gain"] + s["long_term_gain"]
    years = row["years"]
    sales = tx["events"]
    return {**row, "tax_paid": float(ov["total_estimated_tax_paid"]), "tax_years": int(ov["tax_payment_years"]),
            "short_term_gain": float(s["short_term_gain"]), "long_term_gain": float(s["long_term_gain"]),
            "st_share": st_share(s), "realized_gain_gross": float(gain),
            "trade_days_per_year": rep["turnover"]["summary"]["event_count"] / years,
            "sales_listed": len(sales), "sales_truncated": bool(tx["event_rows_limited"]),
            "tax_by_year": {int(a["year"]): float(a["estimated_tax"]) for a in tx["annual"]},
            "tax_by_year_short": {int(a["year"]): float(a["short_term_estimated_tax"]) for a in tx["annual"]},
            "tax_by_year_long": {int(a["year"]): float(a["long_term_estimated_tax"]) for a in tx["annual"]}}


def st_share(summary: dict) -> float | None:
    """Short-term share of the gross realized gain, short / (short + long); None without a gain."""
    g = summary["short_term_gain"] + summary["long_term_gain"]
    return float(summary["short_term_gain"] / g) if g > 0 else None


def wash_sale_candidates(sales: list[dict], buys: list[dict], days: int = 30) -> int:
    """Sales at a loss followed by a purchase of the same ticker within `days` calendar days (the wash-sale rule's after-sale half;
    the 30 days before the sale count too in the law and are left out). `sales`: the report's sale rows (date, ticker, realized_gain);
    `buys`: (date, ticker) of every purchase. Several lots sold at a loss on one day to one repurchase are counted once per sale row."""
    by_ticker: dict[str, list[pd.Timestamp]] = {}
    for b in buys:
        by_ticker.setdefault(b["ticker"], []).append(pd.Timestamp(b["date"]))
    n = 0
    for s in sales:
        if s["realized_gain"] >= 0 or s["event_type"] == "liquidation":
            continue
        d = pd.Timestamp(s["date"])
        if any(d < b <= d + pd.Timedelta(days=days) for b in by_ticker.get(s["ticker"], [])):
            n += 1
    return n


def purchases(rep: dict) -> list[dict]:
    """(date, ticker) of every purchase of a lot report's turnover events."""
    return [{"date": e["date"], "ticker": t["ticker"]} for e in rep["turnover"]["events"] for t in e["trades"] if t["buy_weight"] > 0]


def spearman(a, b) -> float:
    return float(pd.Series(a).rank().corr(pd.Series(b).rank()))
