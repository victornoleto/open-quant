"""Turnover and taxes: turnover, cost and taxes per lot of a
backtested portfolio.

Rules:
- the backtest itself does not deduct `trading_cost`; the report redoes the calculation over the rebalances;
- turnover of an event = Σ|Δweight|/2 (%), cost = turnover × trading_cost; years = sessions (with base day) ÷ 252;
- lots: the base day buys one lot per asset; each rebalance sells (FIFO: oldest first; HIFO: highest
  cost per share first) and buys a new lot with what comes in. Share = the ticker's total return series;
- long term: held for more than 365 days;
- yearly tax on the net short- and long-term gain, with cross offsetting and loss carried forward;
- `liquidate_at_end` (bool, default False; an open-quant extension): after the last session every lot still open is
  sold at the last close (`event_type` "liquidation", no trading cost: at 5 bps it is under 0.01 p.p. of CAGR), so the
  last year's offsetting and `after_tax_overlay` already carry the tax on the unrealized gain. Without it a position
  that is never sold pays no tax, which flatters buy and hold; off, the output is identical;
- relative differences of ~1e-4 in tiny trades come from price series rounded to 3 decimals.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core.validate import checked

LONG_TERM_DAYS = 365
MAX_EVENT_ROWS = 2000  # only the last 2000 event rows are returned (event_rows_limited)


def _limit(rows: list[dict]) -> dict:
    return {"events": rows[-MAX_EVENT_ROWS:], "event_rows_limited": len(rows) > MAX_EVENT_ROWS,
            "max_event_rows": MAX_EVENT_ROWS}


def _turnover_summary(events: list[dict], years: float, cost: float) -> dict:
    total = sum(e["one_way_turnover"] for e in events)
    part = lambda kind: sum(e["one_way_turnover"] for e in events if e["event_type"] == kind)
    reb, sw, cfl = part("allocation_rebalance"), part("allocation_switch"), part("cashflow")
    drag = (1 - np.prod([1 - cost * e["one_way_turnover"] / 100 for e in events])) * 100 if events else 0.0
    return {"event_count": len(events), "total_turnover": total, "turnover_per_year": total / years,
            "avg_turnover_per_event": total / len(events) if events else 0.0, "switch_turnover": sw,
            "rebalance_turnover": reb, "ranked_turnover": 0.0, "cashflow_turnover": cfl,
            "total_cost": total * cost, "cost_per_year": total * cost / years, "switch_cost": sw * cost,
            "rebalance_cost": reb * cost, "ranked_cost": 0.0, "cumulative_cost_drag": float(drag)}


def _by_ticker_turnover(events: list[dict], tickers: list[str]) -> list[dict]:
    out = []
    for t in tickers:
        tr = [x for e in events for x in e["trades"] if x["ticker"] == t]
        buy, sell = sum(x["buy_weight"] for x in tr), sum(x["sell_weight"] for x in tr)
        flow = sum(x["buy_weight"] + x["sell_weight"] for e in events if e["event_type"] == "cashflow"
                   for x in e["trades"] if x["ticker"] == t)
        out.append({"ticker": t, "buy_weight": buy, "sell_weight": sell, "net_weight": buy - sell,
                    "turnover": (buy + sell - flow) / 2 + flow,  # a flow counts in full, a rebalance by half
                    "event_count": sum(1 for x in tr if x["delta_weight"]),
                    "cash_like": t == bt.RISK_FREE})
    return sorted(out, key=lambda r: (-round(r["turnover"], 9), r["ticker"]))  # largest turnover first


class Lots:
    def __init__(self, method: str):
        self.method, self.lots = method, []  # [ticker, purchase date, shares, cost]

    def buy(self, ticker: str, date: pd.Timestamp, dollars: float, price: float, cost: float | None = None) -> None:
        if dollars > 0:
            self.lots.append([ticker, date, dollars / price, dollars if cost is None else cost])

    def sell(self, ticker: str, date: pd.Timestamp, dollars: float, price: float) -> list[dict]:
        mine = [l for l in self.lots if l[0] == ticker]
        if self.method == "HIFO":
            mine.sort(key=lambda l: -l[3] / l[2])
        shares, out = dollars / price, []
        for lot in mine:
            if shares <= 1e-12:
                break
            q = min(shares, lot[2])
            basis = lot[3] * q / lot[2]
            days = (date - lot[1]).days
            out.append({"date": date.strftime("%Y-%m-%d"), "ticker": ticker,
                        "term": "long_term" if days > LONG_TERM_DAYS else "short_term",
                        "acquisition_date": lot[1].strftime("%Y-%m-%d"), "holding_period_days": days,
                        "proceeds": q * price, "cost_basis": basis, "realized_gain": q * price - basis})
            lot[2] -= q
            lot[3] -= basis
            shares -= q
        self.lots = [l for l in self.lots if l[2] > 1e-12]
        return out


def _taxes(sales: list[dict], lots: Lots, px: pd.DataFrame, values: pd.Series, body: dict, tickers: list[str]) -> dict:
    st_rate, lt_rate = body["short_term_tax_rate"] / 100, body["long_term_tax_rate"] / 100

    def split(rows):
        g = {k: sum(max(r["realized_gain"], 0) if (k.endswith("gain")) else min(r["realized_gain"], 0)
                    for r in rows if r["term"].startswith(k.split("_term")[0] + "_"))
             for k in ("short_term_gain", "short_term_loss", "long_term_gain", "long_term_loss")}
        g["short_term_net"] = g["short_term_gain"] + g["short_term_loss"]
        g["long_term_net"] = g["long_term_gain"] + g["long_term_loss"]
        return g

    year_end = values.groupby(values.index.year).last()
    annual, cf_st, cf_lt = [], 0.0, 0.0
    prev = values.iloc[0]
    for y in year_end.index:
        rows = [r for r in sales if int(r["date"][:4]) == y]
        g = split(rows)
        st, lt = g["short_term_net"] - cf_st, g["long_term_net"] - cf_lt
        beg_st, beg_lt = cf_st, cf_lt
        if st < 0 < lt:
            m = min(-st, lt); st += m; lt -= m
        elif lt < 0 < st:
            m = min(-lt, st); lt += m; st -= m
        tst, tlt = max(st, 0.0), max(lt, 0.0)
        cf_st, cf_lt = -min(st, 0.0), -min(lt, 0.0)  # loss to offset, in absolute value
        tax_st, tax_lt = tst * st_rate, tlt * lt_rate
        net = g["short_term_net"] + g["long_term_net"]
        end = year_end[y]
        if rows:
            annual.append({"year": int(y), "proceeds": sum(r["proceeds"] for r in rows),
                           "cost_basis": sum(r["cost_basis"] for r in rows), **g, "net_realized_gain": net,
                           "year_end_value": end, "strategy_return": (end / prev - 1) * 100,
                           "net_realized_gain_pct_of_end_value": net / end * 100,
                           "beginning_short_term_loss_carryforward": beg_st,
                           "beginning_long_term_loss_carryforward": beg_lt,
                           "taxable_short_term_gain": tst, "taxable_long_term_gain": tlt,
                           "ending_short_term_loss_carryforward": cf_st, "ending_long_term_loss_carryforward": cf_lt,
                           "short_term_estimated_tax": tax_st, "long_term_estimated_tax": tax_lt,
                           "estimated_tax": tax_st + tax_lt, "estimated_tax_pct_of_end_value": (tax_st + tax_lt) / end * 100,
                           "tax_drag": (tax_st + tax_lt) / prev * 100, "after_tax_net_realized_gain": net - tax_st - tax_lt,
                           "realized_sale_count": len(rows)})
        prev = end
    annual.reverse()

    g = split(sales)
    # Total = sum of the yearly taxes (with offsetting and loss carried forward), not the period's net × rate.
    tax_st, tax_lt = sum(r["short_term_estimated_tax"] for r in annual), sum(r["long_term_estimated_tax"] for r in annual)
    net = g["short_term_net"] + g["long_term_net"]
    gains = [r["realized_gain"] for r in sales]
    summary = {"tax_lot_method": lots.method, "realized_sale_count": len(sales),
               "proceeds": sum(r["proceeds"] for r in sales), "cost_basis": sum(r["cost_basis"] for r in sales),
               "realized_gain": sum(x for x in gains if x > 0), "realized_loss": sum(x for x in gains if x < 0),
               "net_realized_gain": net, **g, "ending_short_term_loss_carryforward": cf_st,
               "ending_long_term_loss_carryforward": cf_lt, "short_term_tax_rate": body["short_term_tax_rate"],
               "long_term_tax_rate": body["long_term_tax_rate"], "short_term_estimated_tax": tax_st,
               "long_term_estimated_tax": tax_lt, "estimated_tax": tax_st + tax_lt,
               "after_tax_net_realized_gain": net - tax_st - tax_lt, "skipped_short_sale_count": 0,
               "skipped_tax_lot_excluded_trade_count": 0}
    by_ticker = []
    for t in tickers:
        rows = [r for r in sales if r["ticker"] == t]
        if not rows:
            continue
        tg = split(rows)
        a, b = max(tg["short_term_net"], 0) * st_rate, max(tg["long_term_net"], 0) * lt_rate
        n = tg["short_term_net"] + tg["long_term_net"]
        by_ticker.append({"ticker": t, "proceeds": sum(r["proceeds"] for r in rows),
                          "cost_basis": sum(r["cost_basis"] for r in rows),
                          "realized_gain": sum(max(r["realized_gain"], 0) for r in rows),
                          "realized_loss": sum(min(r["realized_gain"], 0) for r in rows), "net_realized_gain": n,
                          "short_term_net": tg["short_term_net"], "long_term_net": tg["long_term_net"],
                          "short_term_estimated_tax": a, "long_term_estimated_tax": b, "estimated_tax": a + b,
                          "after_tax_net_realized_gain": n - a - b, "realized_sale_count": len(rows)})
    by_ticker.sort(key=lambda r: -r["net_realized_gain"])  # largest net gain first
    last = px.iloc[-1]
    unreal = []
    for t in tickers:
        mine = [l for l in lots.lots if l[0] == t]
        if not mine:
            continue
        vals = [(l[2] * last[t], l[3]) for l in mine]
        gain = [v - c for v, c in vals]
        unreal.append({"ticker": t, "current_value": sum(v for v, _ in vals), "cost_basis": sum(c for _, c in vals),
                       "unrealized_gain": sum(x for x in gain if x > 0),
                       "unrealized_loss": sum(x for x in gain if x < 0),
                       "net_unrealized_gain": sum(gain), "lot_count": len(mine)})
    unreal.sort(key=lambda r: -r["current_value"])
    keys = ("current_value", "cost_basis", "unrealized_gain", "unrealized_loss", "net_unrealized_gain", "lot_count")
    overlay = _after_tax(values, {r["year"]: r["estimated_tax"] for r in annual})
    return {"summary": summary, "annual": annual, "by_ticker": by_ticker,
            "unrealized_summary": {k: sum(u[k] for u in unreal) for k in keys}, "unrealized_by_ticker": unreal,
            "after_tax_overlay": overlay, **_limit(sales)}


def _after_tax(values: pd.Series, tax_by_year: dict) -> dict:
    """Tax paid out of the portfolio itself on the last session of the year. The after-tax portfolio is the pre-tax
    one shrunk by the fraction paid (the sale that pays it realizes no new lots), and each year's tax shrinks in
    the same proportion."""
    v = values.to_numpy()
    last = ~values.index.year.duplicated(keep="last")
    ratio, paid, scale = np.ones(len(v)), 0.0, 1.0
    for i in range(len(v)):
        tax = tax_by_year.get(values.index[i].year, 0.0) if last[i] else 0.0
        if tax:
            paid += tax * scale
            scale *= 1 - tax / v[i]
        ratio[i] = scale
    after = v * ratio
    years = (values.index[-1] - values.index[0]).days / bt.DAYS_PER_YEAR
    cagr = lambda x: ((x[-1] / x[0]) ** (1 / years) - 1) * 100
    stamps = [int(d.timestamp()) for d in values.index]
    return {"pre_tax_ending_value": v[-1], "after_tax_ending_value": after[-1], "total_estimated_tax_paid": paid,
            "unpaid_estimated_tax": 0.0, "after_tax_cagr": cagr(after), "ending_value_drag": v[-1] - after[-1],
            "ending_value_drag_pct": (v[-1] - after[-1]) / v[-1] * 100, "annualized_tax_drag": cagr(v) - cagr(after),
            "tax_payment_years": sum(1 for t in tax_by_year.values() if t > 0),
            "chart": [stamps, np.round(v, 2).tolist(), np.round(after, 2).tolist()]}


def _empty(body: dict, rates: bool = True) -> tuple[dict, dict]:
    """Zeroed blocks when the variant does not apply (e.g. with cashflows, when no cashflow was requested)."""
    turnover = {"summary": _turnover_summary([], 1.0, 0.0), "events": [], "by_ticker": [],
                "event_rows_limited": False, "max_event_rows": 0}
    zero = dict.fromkeys(("realized_sale_count", "proceeds", "cost_basis", "realized_gain", "realized_loss",
                          "net_realized_gain", "short_term_gain", "short_term_loss", "short_term_net", "long_term_gain",
                          "long_term_loss", "long_term_net", "ending_short_term_loss_carryforward",
                          "ending_long_term_loss_carryforward", "short_term_tax_rate", "long_term_tax_rate",
                          "short_term_estimated_tax", "long_term_estimated_tax", "estimated_tax",
                          "after_tax_net_realized_gain"), 0.0)
    zero.update(realized_sale_count=0, skipped_short_sale_count=0, skipped_tax_lot_excluded_trade_count=0)
    overlay = dict.fromkeys(("pre_tax_ending_value", "after_tax_ending_value", "total_estimated_tax_paid",
                             "unpaid_estimated_tax", "after_tax_cagr", "ending_value_drag", "ending_value_drag_pct",
                             "annualized_tax_drag"), 0.0)
    if rates:  # the backtester repeats the rates in the empty block; the tactical tool leaves 0
        zero.update(short_term_tax_rate=body["short_term_tax_rate"], long_term_tax_rate=body["long_term_tax_rate"])
    taxes = {"summary": {"tax_lot_method": body.get("tax_lot_method", "FIFO"), **zero}, "annual": [], "by_ticker": [],
             "unrealized_summary": {**dict.fromkeys(("current_value", "cost_basis", "unrealized_gain",
                                                     "unrealized_loss", "net_unrealized_gain"), 0.0), "lot_count": 0},
             "unrealized_by_ticker": [], "after_tax_overlay": {**overlay, "tax_payment_years": 0, "chart": []},
             "events": [], "event_rows_limited": False, "max_event_rows": 0}
    return turnover, taxes


def _trade(t, before, after, delta):
    return {"ticker": t, "before_weight": before * 100, "after_weight": after * 100, "delta_weight": delta * 100,
            "buy_weight": max(delta, 0) * 100, "sell_weight": max(-delta, 0) * 100, "cash_like": t == bt.RISK_FREE}


def _report(px: pd.DataFrame, port: dict, base: dict, body: dict, name: str) -> tuple[dict, dict]:
    """Turnover and taxes of a backtested portfolio."""
    sim = bt.simulate(px, port, base, px["INFLATION"])
    n = len(px)
    return engine(px, sim["tickers"], sim["values"], sim["weights_pre"], sim["weights"], sim["target"],
                  [("allocation_rebalance", name, name)] * n, sim["cashflows"], body)


def engine(px: pd.DataFrame, port_tickers: list[str], value_series: pd.Series, pre: np.ndarray, post: np.ndarray,
           w: np.ndarray, kinds: list[tuple], cashflows: list[dict], body: dict,
           cost_shrink: np.ndarray | None = None, cashflow_name: str | None = None) -> tuple[dict, dict]:
    """Turnover and taxes of a path: weights before/after the trade at each day's close, event type (rebalance or
    allocation switch, with from/to names) and flows. Contributions/redemptions buy/sell at the current weights,
    with turnover = flow amount ÷ wealth before it, not doubled in the gross figure."""
    order = sorted(range(len(port_tickers)), key=lambda j: port_tickers[j])  # trades are listed alphabetically
    tickers = [port_tickers[j] for j in order]
    w, pre, post = w[order], pre[:, order], post[:, order]
    values = value_series.to_numpy()
    flows = {pd.Timestamp(c["date"]): c for c in cashflows}
    lots = Lots(body.get("tax_lot_method", "FIFO"))
    idx = px.index
    for j, t in enumerate(tickers):
        lots.buy(t, idx[0], values[0] * w[j], px[t].iloc[0])
    events, sales = [], []

    def trade(d, kind, delta_dollars, scale=1.0):
        """Sells −Δ (shares at the given value) and buys +Δ × scale; the sale's proceeds also go × scale."""
        for j, t in enumerate(tickers):
            if delta_dollars[j] < 0:
                # Closing the position sells every lot (no leftover shares from rounding).
                amount = np.inf if post[d, j] == 0 and kind != "cashflow" else -delta_dollars[j]
                for s in lots.sell(t, idx[d], amount, px[t].iloc[d]):
                    s["proceeds"] *= scale
                    s["realized_gain"] = s["proceeds"] - s["cost_basis"]
                    sales.append({**s, "event_type": kind})
        for j, t in enumerate(tickers):
            if delta_dollars[j] > 0:
                lots.buy(t, idx[d], delta_dollars[j], px[t].iloc[d], delta_dollars[j] * scale)

    for d in range(1, len(idx)):
        if cost_shrink is not None and cost_shrink[d] != 1:  # the trading cost comes out of the shares of every lot
            for lot in lots.lots:
                lot[2] *= cost_shrink[d]
        cf = flows.get(idx[d])
        # Same day with a flow and a rebalance: the rebalance comes first and the flow enters at the rebalanced
        # weights. With the flow at current weights the weights do not change, so Δ is that of the path without
        # the flow.
        before = cf["total"] - cf["amount"] if cf else values[d]
        delta = post[d] - pre[d]
        if np.any(np.abs(delta) > 1e-15):
            one_way = np.abs(delta).sum() / 2 * 100
            kind, src, dst = kinds[d]
            events.append({"date": idx[d].strftime("%Y-%m-%d"), "event_type": kind,
                           "allocation_from": src, "allocation_to": dst, "cashflow_amount": None,
                           "portfolio_value_before_cashflow": None, "portfolio_value_after_cashflow": None,
                           "one_way_turnover": one_way, "gross_turnover": one_way * 2,
                           "trades": [_trade(t, pre[d, j], post[d, j], delta[j]) for j, t in enumerate(tickers)
                                      if pre[d, j] or post[d, j]]})  # an asset outside both allocations is not listed
            # Shares bought and sold at the wealth before the flow; proceeds and cost of purchases at the one after
            # (the shares then match the actual position).
            trade(d, kind, delta * before, values[d] / before)
        if cf:
            amount, cw, name = cf["amount"], post[d], cashflow_name or kinds[d][2]
            one_way = abs(amount) / before * 100
            events.append({"date": idx[d].strftime("%Y-%m-%d"), "event_type": "cashflow", "allocation_from": name,
                           "allocation_to": name, "cashflow_amount": amount, "portfolio_value_before_cashflow": before,
                           "portfolio_value_after_cashflow": cf["total"], "one_way_turnover": one_way,
                           "gross_turnover": one_way,
                           "trades": [_trade(t, cw[j], cw[j], cw[j] * amount / before) for j, t in enumerate(tickers)
                                      if cw[j]]})  # only what the allocation in force holds
            trade(d, "cashflow", cw * amount)
    if body.get("liquidate_at_end"):  # the open lots are sold on the last session, so their tax enters the last year
        for j, t in enumerate(tickers):
            for s in lots.sell(t, idx[-1], np.inf, px[t].iloc[-1]):
                sales.append({**s, "event_type": "liquidation"})
    years = len(idx) / bt.TRADING_DAYS
    cost = body.get("trading_cost", 0) / 100
    sales = [{k: s[k] for k in ("date", "ticker", "event_type", "term", "acquisition_date", "holding_period_days",
                                "proceeds", "cost_basis", "realized_gain")} for s in sales]
    turnover = {"summary": _turnover_summary(events, years, cost), **_limit(events),
                "by_ticker": _by_ticker_turnover(events, port_tickers)}
    return turnover, _taxes(sales, lots, px, value_series, body, port_tickers)  # per ticker: portfolio order


@checked
def run(body: dict) -> dict:
    base = body["base_params"]
    i = body.get("portfolio_index", 0)
    port = base["backtests"][i]
    if any(v != "CURRENT_WEIGHTS" for v in (port.get("cashflow_allocation") or {}).values()):
        raise NotImplementedError("turnover-tax: cashflow outside the current weights")
    _, px = bt.market(base)
    name = (body.get("names") or [""])[i] or port.get("name") or f"Portfolio {i + 1}"
    # Rebalance only: the path without contributions/redemptions.
    turnover, taxes = _report(px, port, {**base, "cashflow": 0}, body, name)
    has_cf = bool(base.get("cashflow")) or bool(base.get("cashflows")) or bool(base.get("cashflow_pct"))
    if body.get("include_cashflow_trades") and has_cf:
        turnover_cf, taxes_cf = _report(px, port, base, body, name)
    else:
        turnover_cf, taxes_cf = _empty(body)
    return {"portfolio_index": i, "portfolio_name": name, "taxes_available": True, "warnings": [],
            "turnover": turnover, "turnover_with_cashflows": turnover_cf, "turnover_taxes": taxes,
            "turnover_taxes_with_cashflows": taxes_cf, "errors": []}


def tactical_report(body: dict) -> dict:
    """Tactical turnover report: the same engine over the tactical path (switches and daily rebalance
    of each allocation), without flows."""
    from oq_tools.tactical import tactical

    p = tactical.path(body)
    Wd, held, pick, rets = p["Wd"], p["held"], p["pick"], np.nan_to_num(p["rets"])
    day = np.arange(len(pick))
    names = [a["name"] for a in p["allocs"]]
    # drifted weights at the close, before the trade: those of the portfolio that earned today, fixed yesterday
    pre = np.r_[Wd[:1], Wd[:-1]][day, held] * (1 + rets) / (1 + p["gross"])[:, None]
    pre[0] = Wd[0, pick[0]]
    post = Wd[day, pick]
    kinds = [("allocation_switch" if a != b else "allocation_rebalance", names[a], names[b])
             for a, b in zip(held, pick)]
    one_way = np.abs(post - pre).sum(axis=1) / 2
    one_way[0] = 0
    shrink = 1 - body.get("trading_cost", 0) / 100 * one_way
    turnover, taxes = engine(p["px"], p["tickers"], p["value"], pre, post, Wd[0, pick[0]], kinds, [], body, shrink)
    t_cf, x_cf = _empty(body, rates=False)
    if tactical.has_cashflows(body):  # strategy with flows = shares of the tactical value; flow enters at allocation weights
        bb = {**tactical.backtest_body(body, p), **{k: body[k] for k in tactical.CASHFLOW_KEYS if k in body}}
        _, px = bt.market(bb, p["synthetic"])
        sim = bt.simulate(px, {"allocation": {tactical.STRATEGY: 100}, "rebalance_freq": "None"}, bb, px["INFLATION"])
        t_cf, x_cf = engine(p["px"], p["tickers"], sim["values"], pre, post, Wd[0, pick[0]], kinds, sim["cashflows"], body,
                            shrink, cashflow_name="Strategy")
    return {"turnover": turnover, "turnover_with_cashflows": t_cf, "turnover_taxes": taxes,
            "turnover_taxes_with_cashflows": x_cf, "errors": []}
