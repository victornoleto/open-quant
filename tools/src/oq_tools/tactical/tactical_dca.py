"""Tactical DCA: contributions that land in a reserve (CASHX) and only enter the portfolio when the strategy's
rules say so.

Rules:
- the backtester's window (base day = last session up to start_date, inclusive); the contributions of the base day
  and of the last session count. Each session: the invested portfolio earns the assets' return and the reserve
  CASHX's; the day's contribution goes to the reserve; only then the rules are evaluated, with the signals of the
  day's close, and buy at the close;
- the first eligible rule decides: signals (with NOT and AND/OR left to right; a rule without signals always holds),
  and `ON_ENTRY` only holds on the day the rule's condition goes from false to true; the 1st evaluation, which is
  that of the 1st day with a reserve (the base day only when it has a contribution), counts as an entry. The rule with `amount` 0 ("Hold reserve") keeps the money and buys nothing;
- `RESERVE_PERCENT`: amount% of the reserve before the purchase; `CONTRIBUTION_PERCENT`: amount% of the day's contribution;
- the "Regular DCA" row (base of `difference`) invests each contribution on its day;
- `Drawdown` indicator: % drop from the peak of the ticker's whole history (`tactical.indicator`).
Not implemented: trading cost, several assets and rebalancing, `max_wait_days`, evaluation frequency
other than Daily, `allocation_mode` beyond FIXED_WEIGHTS, currency ≠ USD and inflation.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.tactical import tactical
from oq_tools.core.validate import checked

BASELINE = "Regular DCA"


def _rule_matches(rule: dict, sig: dict[str, np.ndarray], n: int) -> np.ndarray:
    cond = np.ones(n, bool)
    for j, name in enumerate(rule["signals"]):
        v = np.nan_to_num(sig[name]).astype(bool) ^ bool(rule["nots"][j])
        cond = v if j == 0 else (cond & v if rule["ops"][j - 1] == "AND" else cond | v)
    return cond


def _simulate(strategy: dict | None, name: str, px: pd.DataFrame, rets: np.ndarray, cash: np.ndarray, w: np.ndarray,
              tickers: list[str], dollars: np.ndarray, rebal: np.ndarray, sig: dict, tcost: float) -> dict:
    """`strategy` None = Regular DCA (invests each contribution on its day)."""
    n = len(px)
    rules = strategy["rules"] if strategy else [{"name": BASELINE, "signals": [], "ops": [], "nots": [],
                                                 "amount_type": "RESERVE_PERCENT", "amount": 100,
                                                 "repeat": "EVERY_MATCH", "allocation_mode": "FIXED_WEIGHTS"}]
    for r in rules:
        if r.get("allocation_mode", "FIXED_WEIGHTS") != "FIXED_WEIGHTS":
            raise NotImplementedError("tactical-dca: allocation_mode other than FIXED_WEIGHTS")
    if strategy and (strategy.get("max_wait_days") or strategy.get("evaluation_freq", "Daily") != "Daily"):
        raise NotImplementedError("tactical-dca: max_wait_days and evaluation frequency other than Daily")
    cond = [_rule_matches(r, sig, n) for r in rules]
    hold, reserve = np.zeros(len(w)), 0.0
    inv, res, purchases, flows = np.empty(n), np.empty(n), [], []
    first = True  # no evaluation yet: the 1st (on the 1st day with a reserve) counts as an entry for ON_ENTRY rules
    for i in range(n):
        if i:
            hold = hold * (1 + rets[i])
            reserve *= 1 + cash[i]
            if rebal[i]:
                hold = hold.sum() * w
        c = dollars[i]
        if c:
            reserve += c
            flows.append({"date": px.index[i].strftime("%Y-%m-%d"), "amount": c})
        if reserve <= 0 and first:  # without a reserve there has been no evaluation yet
            inv[i], res[i] = hold.sum(), reserve
            continue
        entry, first = first, False
        for k, r in enumerate(rules):
            if r["repeat"] == "ON_ENTRY" and not (cond[k][i] and (entry or not cond[k][i - 1])):
                continue
            if not cond[k][i]:
                continue
            req = r["amount"] / 100 * (reserve if r["amount_type"] == "RESERVE_PERCENT" else c)
            if req > 0:
                spent = min(req, reserve)
                fee = spent * tcost
                purchases.append({"strategy": name, "date": px.index[i].strftime("%Y-%m-%d"), "rule": r["name"],
                                  "amount_requested": req, "amount_invested": spent, "cost": fee,
                                  "reserve_before": reserve, "reserve_after": reserve - spent,
                                  "trades": {t: float(spent * x) for t, x in zip(tickers, w)}})
                hold = hold + (spent - fee) * w
                reserve -= spent
            break
        inv[i], res[i] = hold.sum(), reserve
    return {"name": name, "invested": inv, "reserve": res, "purchases": purchases, "cashflows": flows}


@checked(zero_start=True)
def run(body: dict) -> dict:
    port = body["portfolio"]
    tickers = list(port["allocation"])
    w = np.array([port["allocation"][t] for t in tickers], float) / 100
    reserve = body.get("reserve_ticker", "CASHX")
    window = (body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01")
    px = bt.align({"start_date": window[0], "end_date": window[1]}, bt.load_prices(tickers + [reserve], window))
    n = len(px)
    rets = px[tickers].pct_change().fillna(0).to_numpy()
    cash = px[reserve].pct_change().fillna(0).to_numpy()
    # The last session's contribution counts: an index with one more day, only for the calendar.
    ext = px.index.append(px.index[-1:] + pd.Timedelta(days=1))
    dollars = bt.cashflow_schedule(ext, body, None, base_day=None)[0][:n]
    rebal = bt.period_ends(px.index, port.get("rebalance_freq"), port.get("rebalance_offset", 0), last=2)
    rebal[0] = False
    sig = tactical.signals(body, px.index)
    tcost = body.get("trading_cost", 0) / 100
    args = (px, rets, cash, w, tickers, dollars, rebal, sig, tcost)
    sims = [_simulate(None, BASELINE, *args)]
    sims += [_simulate(s, s["name"], *args) for s in body["strategies"]]
    base_end = sims[0]["invested"][-1] + sims[0]["reserve"][-1]
    rows = []
    for s in sims:
        end = s["invested"][-1] + s["reserve"][-1]
        mw = bt.mwrr({"cashflows": s["cashflows"], "values": pd.Series([end], index=px.index[-1:])},
                     {"start_val": body.get("start_val", 0)}, 1, px.index)
        rows.append({"name": s["name"], "end_val": end, "invested_value": s["invested"][-1],
                     "reserve_value": s["reserve"][-1], "total_contributions": float(dollars.sum()), "mwrr": mw,
                     "difference": end - base_end, "difference_pct": (end / base_end - 1) * 100,
                     "purchase_count": len(s["purchases"])})
    ts = bt._ts(px.index)
    return {"effective_start_date": px.index[0].strftime("%Y-%m-%d"), "effective_end_date": px.index[-1].strftime("%Y-%m-%d"),
            "limiting_ticker": "", "limiting_signal": "", "target_currency": body.get("target_currency", "USD"),
            "adj_inflation": body.get("adj_inflation", False),
            "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": "USD", "converted": False}
                               for t in sorted({reserve, *tickers})],
            "rows": rows, "history": [ts] + [(s["invested"] + s["reserve"]).tolist() for s in sims],
            "reserve_history": [ts] + [s["reserve"].tolist() for s in sims],
            "purchases": [p for s in sims for p in s["purchases"]], "errors": []}
