"""9Sig Backtester: target-growth policy with two sleeves (risk and reserve).

Rules:
- two sleeves, each earning its own asset's return, with no trading cost; the base day is the last session up to
  `start_date` and the base-day contribution is already included;
- review on the last session of each period (and on the last day of the backtest if it closes the period); ordinary
  target = base × (1+g) + `contribution_target_pct` % of the period's contributions, base = risk after the last review;
- a purchase is capped at `reserve_purchase_cap_pct` % of the reserve; a sale goes to the reserve;
- recovery (drop ≥ X % from the maximum of the last N reviews): skips the next `skip_sells` sales, leaves on the
  following review with a reset; spike (gain ≥ X % in the period, risk weight ≥ reset after the trade): resets it;
- `comparison_analytics` = backtester over the TWR series without cashflow (`bt.run(..., synthetic=)`).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core.tickers import series as ticker_series
from oq_tools.core.validate import checked

# The price of the reference asset is shown on its own scale: our series ÷ this constant (TQQQSIM only; other
# tickers keep the base 10000 of the local series).

REFERENCE_SCALE = {"TQQQSIM": 10007.92268}
DEFAULT_SCALE = 10000.0

# Response keys that belong to the account/identity, not to the calculation.
OPAQUE = ("run_fingerprint", "link_id", "data_capabilities", "unavailable_reasons", "locked_tabs")

LIMIT_REASONS = {"INSUFFICIENT_RESERVE", "PURCHASE_BUDGET", "RESERVE_FLOOR", "RISKY_MAX"}
NORMAL_ARMED, RECOVERY, EXIT_PENDING, NORMAL_DISARMED = "NORMAL_ARMED", "RECOVERY", "EXIT_PENDING", "NORMAL_DISARMED"


def align(prices: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    """Common dates; the base day is the last session up to `start_date` (inclusive, as in the backtester)."""
    px = prices.dropna()
    upto = px.index[px.index <= pd.Timestamp(start)]
    return bt.sessions(px.loc[upto[-1] if len(upto) else pd.Timestamp(start):pd.Timestamp(end)],
                       {"start_date": start, "end_date": end})


def reviews_mask(index: pd.DatetimeIndex, full_index: pd.DatetimeIndex, freq: str, offset: int) -> np.ndarray:
    """Review days: last session of each period (`bt.period_ends`); the last day counts if it closes the period
    on the full calendar (it is not cut by the backtest window)."""
    mask = bt.period_ends(index, freq, offset)
    mask[0] = False
    if freq == "Daily":
        mask[1:] = True
    elif not offset:
        nxt = full_index.searchsorted(index[-1], side="right")
        key = bt.PERIOD_KEYS[freq]
        mask[-1] = nxt < len(full_index) and key(full_index[nxt:nxt + 1])[0] != key(index[-1:])[0]
    return mask


def _months(a: pd.Timestamp, b: pd.Timestamp) -> int:
    return (b.year - a.year) * 12 + b.month - a.month


def _buy_limits(p: dict, requested: float, risky: float, reserve: float, total: float) -> tuple[float, list[str]]:
    """How much of the requested purchase fits, and the reason of each limit it exceeds (in order)."""
    limits = {"INSUFFICIENT_RESERVE": reserve, "PURCHASE_BUDGET": p["reserve_purchase_cap_pct"] / 100 * reserve}
    if p["reserve_floor_pct"]:
        limits["RESERVE_FLOOR"] = reserve - p["reserve_floor_pct"] / 100 * total
    if p["risky_max_pct"] < 100:
        limits["RISKY_MAX"] = p["risky_max_pct"] / 100 * total - risky
    room = max(min(limits.values()), 0.0)
    return min(requested, room), [k for k, v in limits.items() if v < requested]


def _review(st: dict, p: dict, rec: dict, spk: dict, d: dict) -> dict:
    """One review: returns the ledger row and updates `st` (risk, reserve, base, recovery state)."""
    risky, reserve = st["risky"], st["reserve"]
    total = risky + reserve
    base = st["base"] * st["scale"]
    growth = (1 + p["target_growth_pct"] / 100) ** d["frac"] - 1  # partial 1st period: g compounded by the fraction
    target = base * (1 + growth) + p["contribution_target_pct"] / 100 * d["effective"]
    requested = target - risky
    state_before = st["state"]
    reasons, trades = [], []
    budget = p["reserve_purchase_cap_pct"] / 100 * reserve
    ref, reset_to = d["reference"], None

    if rec["enabled"]:
        if st["state"] == NORMAL_DISARMED and ref["drawdown"] < rec["drawdown_pct"]:
            st["state"] = NORMAL_ARMED
            reasons.append("RECOVERY_REARMED")
        elif st["state"] == NORMAL_ARMED and ref["drawdown"] >= rec["drawdown_pct"]:
            st["state"], st["entry"], st["skipped"] = RECOVERY, d["date"], 0
            st["entries"] += 1
            reasons.append("RECOVERY_ENTER")
    leaving = None  # leaving recovery on this review: by the skips or by the deadline
    if st["state"] == EXIT_PENDING:
        leaving = "RECOVERY_EXIT"
    elif st["state"] == RECOVERY and rec["max_months"] is not None and _months(st["entry"], d["date"]) >= rec["max_months"]:
        leaving = "RECOVERY_TIMEOUT"
    if leaving:
        st["state"] = NORMAL_DISARMED
        if rec["exit_mode"] == "RESET_ALLOCATION":
            reset_to = rec["reset_risky_weight_pct"] / 100
            reasons.append(f"{leaving}_RESET")
            st["recovery_resets"] += 1
        else:
            reasons.append(f"{leaving}_RESUME")

    executed, sell_skipped = 0.0, False
    if reset_to is None:
        if requested < 0 and st["state"] == RECOVERY:
            sell_skipped = True
            st["skipped"] += 1
            reasons += ["RECOVERY_SELL_SKIPPED", "NO_TRADE"]
            if st["skipped"] >= rec["skip_sells"]:
                st["state"] = EXIT_PENDING
            trades.append({"reason": "NO_TRADE", "requested": 0.0, "executed": 0.0})
        elif requested < 0:
            room = max(risky - p["risky_min_pct"] / 100 * total, 0.0)
            executed = max(requested, -room)  # the risk floor caps the sale without adding a reason
            reasons.append("TARGET_SELL")
        elif requested > 0:
            executed, why = _buy_limits(p, requested, risky, reserve, total)
            reasons += ["TARGET_BUY", *why]
        else:
            reasons.append("NO_TRADE")
        if executed:
            trades.append({"reason": "TARGET_BUY" if requested > 0 else "TARGET_SELL", "requested": requested,
                           "executed": executed})
    else:
        executed = reset_to * total - risky
        trades.append({"reason": reasons[-1], "requested": executed, "executed": executed})
    risky_after = risky + executed

    if (reset_to is None and spk["enabled"] and st["state"] in (NORMAL_ARMED, NORMAL_DISARMED) and not leaving
            and d["frac"] == 1.0 and risky_after / total >= spk["reset_risky_weight_pct"] / 100
            and d["risky_gain"] * 100 >= spk["gain_pct"]):
        tgt = spk["reset_risky_weight_pct"] / 100 * total
        if tgt < risky_after:
            trades.append({"reason": "SPIKE_RESET", "requested": tgt - risky_after, "executed": tgt - risky_after})
            executed += tgt - risky_after
            risky_after = tgt
            reasons.append("SPIKE_RESET")
            st["spike_resets"] += 1
    reserve_after = total - risky_after
    row = {"date": d["date"], "period_start": d["period_start"], "period_end": d["date"], "risky_before": risky,
           "reserve_before": reserve, "ordinary_target": target, "requested_trade": requested,
           "executed_trade": executed, "risky_after": risky_after, "reserve_after": reserve_after,
           "baseline_before": base, "baseline_after": risky_after if p["target_baseline"] == "ACTUAL" else target,
           "raw_contributions": d["contributions"], "effective_contributions": d["effective"],
           "raw_distributions": None, "effective_distributions": 0.0,
           "contribution_target_pct": p["contribution_target_pct"], "dividend_target_pct": p["dividend_target_pct"],
           "growth_pct": growth * 100 if d["frac"] != 1.0 else p["target_growth_pct"], "withdrawal_scale": st["scale"], "purchase_budget": budget,
           "purchase_budget_used": max(executed, 0.0) if requested > 0 else 0.0, "target_gap": target - risky_after,
           "reference_price": ref["price"], "reference_high": ref["high"], "reference_observations": ref["observations"],
           "reference_gain_pct": d["ref_gain_pct"], "drawdown_pct": ref["drawdown"] if rec["enabled"] else None,
           "recovery_state_before": state_before, "recovery_state_after": st["state"], "skipped_sells": st["skipped"],
           "reasons": reasons, "trades": trades}
    st["risky"], st["reserve"] = risky_after, reserve_after
    st["base"], st["scale"] = row["baseline_after"], 1.0
    return row


def reference_closes(ticker: str, full: pd.Series, freq: str, offset: int, upto: pd.Timestamp) -> pd.Series:
    """Close of the reference asset on each review date of the full calendar, up to `upto`."""
    f = full.loc[:upto]
    ends = bt.period_ends(f.index, freq, offset)
    return f[ends] / REFERENCE_SCALE.get(ticker, DEFAULT_SCALE)


def simulate_strategy(px: pd.DataFrame, full_index: pd.DatetimeIndex, ref_full: pd.Series | None, p: dict, body: dict,
                      cashflows: bool) -> dict:
    """Daily loop of the two sleeves. `px` has the columns of the risk and reserve assets (backtest window)."""
    risky_t, reserve_t = p["risky_asset"], p["reserve_asset"]
    rec, spk = p["recovery"], p["spike"]
    n, idx = len(px), px.index
    rets = px[[risky_t, reserve_t]].pct_change().fillna(0).to_numpy()
    drag = p.get("drag_pct", 0) / 100 / bt.TRADING_DAYS
    freq, offset = p["review_frequency"], p.get("review_offset", 0)
    review = reviews_mask(idx, full_index, freq, offset)
    if cashflows:
        dollars, pct = bt.cashflow_schedule(idx, body, None, base_day=True)
    else:
        dollars, pct = np.zeros(n), np.zeros(n)
    w0 = np.array([p["initial_risky_weight_pct"], p["initial_reserve_weight_pct"]]) / 100
    start = body["start_val"]
    st = {"risky": start * w0[0], "reserve": start * w0[1], "base": start * w0[0], "scale": 1.0, "state": NORMAL_ARMED,
          "skipped": 0, "entry": None, "entries": 0, "recovery_resets": 0, "spike_resets": 0}
    ref_obs = []
    if ref_full is not None and rec["enabled"]:
        rc = reference_closes(rec.get("reference_ticker") or risky_t, ref_full, freq, offset, idx[0])
        ref_obs = list(rc.to_numpy())
    scale = REFERENCE_SCALE.get(rec.get("reference_ticker") or risky_t, DEFAULT_SCALE)
    out = {k: np.zeros(n) for k in ("total", "risky", "reserve", "target", "dep", "wd", "unf", "int_risky", "twr",
                                   "r_twr", "s_twr", "ext_risky", "ext_reserve")}
    out["twr"][0] = out["r_twr"][0] = out["s_twr"][0] = 1.0
    events, ledger = [], []
    events.append({"date": idx[0], "kind": "INITIAL_FUNDING", "amount": start, "risky_flow": st["risky"],
                   "reserve_flow": st["reserve"], "requested": None, "paid": None, "unfunded": None, "reason": None})
    next_review = _next_reviews(idx, review, full_index, freq, offset)
    period_start, contrib, contrib_eff, last_close, first = idx[0], 0.0, 0.0, px[risky_t].iloc[0], True
    # Start off a period end: the g of the 1st period is compounded by (calendar days to the review ÷ days of the
    # whole period, counted from the previous review of the full calendar); FULL_PERIOD uses the whole g.
    reviews_full = full_index[bt.period_ends(full_index, freq, offset)]
    prev_review = reviews_full[reviews_full <= idx[0]][-1]

    def first_frac(date: pd.Timestamp) -> float:
        if p["first_partial_period"] == "FULL_PERIOD" or prev_review == idx[0]:
            return 1.0
        return (date - idx[0]).days / (date - prev_review).days
    prev_total = start
    for i in range(n):
        if i:
            st["risky"] *= 1 + rets[i, 0] - drag
            st["reserve"] *= 1 + rets[i, 1] - drag
            out["r_twr"][i] = out["r_twr"][i - 1] * (1 + rets[i, 0] - drag)
            out["s_twr"][i] = out["s_twr"][i - 1] * (1 + rets[i, 1] - drag)
        total_pre = st["risky"] + st["reserve"]
        if i:
            out["twr"][i] = out["twr"][i - 1] * total_pre / prev_total
        amount = dollars[i] + pct[i] / 100 * total_pre
        if amount > 0:
            mode = p["deposit_allocation"]
            if mode == "RESERVE":
                fr = 0.0
            elif mode == "INITIAL_ALLOCATION":
                fr = w0[0]
            else:
                fr = st["risky"] / total_pre
            events.append({"date": idx[i], "kind": "DEPOSIT", "amount": amount, "risky_flow": amount * fr,
                           "reserve_flow": amount * (1 - fr), "requested": None, "paid": None, "unfunded": None,
                           "reason": None})
            st["risky"] += amount * fr
            st["reserve"] += amount * (1 - fr)
            contrib += amount
            contrib_eff += amount
            out["dep"][i] = amount
            out["ext_risky"][i], out["ext_reserve"][i] = amount * fr, amount * (1 - fr)
        elif amount < 0:
            want = -amount
            paid = min(want, total_pre)
            how = p["withdrawal_funding"]
            if how == "RESERVE_FIRST":
                from_res = min(paid, st["reserve"])
            elif how == "RISKY_FIRST":
                from_res = paid - min(paid, st["risky"])
            else:
                from_res = paid * st["reserve"] / total_pre
            from_risky = paid - from_res
            events.append({"date": idx[i], "kind": "WITHDRAWAL", "amount": -paid, "risky_flow": -from_risky,
                           "reserve_flow": -from_res, "requested": want, "paid": paid, "unfunded": want - paid,
                           "reason": None})
            st["risky"] -= from_risky
            st["reserve"] -= from_res
            out["wd"][i], out["unf"][i] = paid, want - paid
            out["ext_risky"][i], out["ext_reserve"][i] = -from_risky, -from_res
            if p["withdrawal_target"] == "PROPORTIONAL" and total_pre:
                st["scale"] *= (total_pre - paid) / total_pre
                contrib_eff *= (total_pre - paid) / total_pre  # the withdrawal also scales the period's contributions
        # daily target (chart line): compounds by calendar days inside the period
        out["target"][i] = _target_line(st, p, idx, i, period_start, next_review[i], contrib_eff,
                                        first_frac(next_review[i]) if first and next_review[i] is not None else 1.0,
                                        prev_review if first and p["first_partial_period"] == "PRORATE" else period_start)
        if review[i]:
            d = {"date": idx[i], "period_start": period_start, "contributions": contrib, "effective": contrib_eff,
                 "frac": first_frac(idx[i]) if first else 1.0}
            price = px[risky_t].iloc[i]
            d["risky_gain"] = price / last_close - 1
            ref = {"price": None, "high": None, "observations": 0, "drawdown": None}
            d["ref_gain_pct"] = None
            if rec["enabled"]:
                rp = ref_full.loc[idx[i]] / scale
                look = ref_obs[-(rec["high_lookback_reviews"] - 1):] if rec["high_lookback_reviews"] > 1 else []
                window = look + [rp]
                high = max(window)
                ref = {"price": rp, "high": high, "observations": len(window), "drawdown": (1 - rp / high) * 100}
                ref_obs.append(rp)
            if spk["enabled"]:
                d["ref_gain_pct"] = d["risky_gain"] * 100
            d["reference"] = ref
            row = _review(st, p, rec, spk, d)
            ledger.append(row)
            last_close, period_start, contrib, contrib_eff, first = price, idx[i], 0.0, 0.0, False
            out["int_risky"][i] = row["executed_trade"]
            out["target"][i] = st["base"]
        out["risky"][i], out["reserve"][i] = st["risky"], st["reserve"]
        out["total"][i] = st["risky"] + st["reserve"]
        prev_total = out["total"][i]
    return {**out, "ledger": ledger, "events": events, "state": st, "start_val": start + out["dep"][0],
            "start_risky": float(w0[0] * start + out["ext_risky"][0]),
            "start_reserve": float(w0[1] * start + out["ext_reserve"][0])}


def _next_reviews(idx: pd.DatetimeIndex, review: np.ndarray, full_index: pd.DatetimeIndex, freq: str,
                  offset: int) -> list[pd.Timestamp]:
    """Date of the review that closes each session's period (past the window's end, the full calendar's)."""
    out, nxt = [None] * len(idx), None
    tail = bt.period_ends(full_index, freq, offset)
    later = full_index[tail & (full_index > idx[-1])]
    nxt = later[0] if len(later) else None
    for i in range(len(idx) - 1, -1, -1):
        if review[i]:
            nxt = idx[i]
        out[i] = nxt
    return out


def _target_line(st: dict, p: dict, idx, i: int, start, end, contrib: float, frac: float, den_start) -> float:
    """Partial ordinary target of the day: base × (1+g)^(days elapsed ÷ days of the period) + part of contributions."""
    base = st["base"] * st["scale"]
    if end is None or end <= den_start:
        return base
    growth = (1 + p["target_growth_pct"] / 100) ** frac
    elapsed = (idx[i] - start).days / (end - den_start).days
    return base * growth ** (elapsed / frac) + p["contribution_target_pct"] / 100 * contrib


# --- response ---------------------------------------------------------------------------------------------------

STRATEGY_DEFAULTS = {
    "kind": "GROWTH_TARGET", "preset_id": "9sig_sim_v1", "preset_version": 1, "policy_version": 1,
    "risky_asset": "TQQQSIM", "reserve_asset": "BNDSIM", "initial_risky_weight_pct": 60,
    "initial_reserve_weight_pct": 40, "target_growth_pct": 9, "review_frequency": "Quarterly", "review_offset": 0,
    "first_partial_period": "PRORATE", "target_baseline": "ACTUAL", "total_return": True, "reinvest_dividends": True,
    "deposit_allocation": "RESERVE", "contribution_target_pct": 50, "dividend_target_mode": "NONE",
    "dividend_target_pct": 50, "reserve_purchase_cap_pct": 90, "reserve_floor_pct": 0, "risky_min_pct": 0,
    "risky_max_pct": 100, "withdrawal_funding": "RESERVE_FIRST", "withdrawal_target": "PROPORTIONAL", "drag_pct": 0,
    "recovery": {"enabled": True, "drawdown_pct": 30, "reference_ticker": None, "reference_basis": "TOTAL_RETURN",
                 "high_lookback_reviews": 8, "skip_sells": 2, "max_months": 24, "exit_mode": "RESET_ALLOCATION",
                 "reset_risky_weight_pct": 60},
    "spike": {"enabled": True, "gain_pct": 100, "reference_basis": "TOTAL_RETURN", "reset_risky_weight_pct": 60},
}
REGULAR_DEFAULTS = {"allocation": {}, "invest_dividends": True, "rebalance_freq": "None", "rebalance_offset": 0,
                    "drag": 0.0, "absolute_dev": 0.0, "relative_dev": 0.0, "absolute_dev_below": None,
                    "absolute_dev_above": None, "relative_dev_below": None, "relative_dev_above": None, "glide": None,
                    "cashflow_allocation": None}
PARAM_DEFAULTS = {"start_date": "", "end_date": "", "start_val": 10000, "target_currency": "USD", "adj_inflation": False,
                  "benchmark_ticker": None, "cashflow_legs": [], "one_time_cashflows": [],
                  "adjust_cashflows_for_inflation": False, "annual_cashflow_growth_rate": 0, "rolling_window": 60,
                  "withdrawal_surface_include": False, "withdrawal_stats_use_projection": False,
                  "withdrawal_surface_projection": "NONE", "withdrawal_surface_projection_min_years": 10,
                  "withdrawal_surface_start_years": 5, "withdrawal_surface_end_years": 50,
                  "withdrawal_surface_step_years": 1}
NUMBERS = {"start_val", "annual_cashflow_growth_rate", "withdrawal_surface_projection_min_years",
           "withdrawal_surface_start_years", "withdrawal_surface_end_years", "withdrawal_surface_step_years"}
PCT_KEYS = ("initial_risky_weight_pct", "initial_reserve_weight_pct", "target_growth_pct", "contribution_target_pct",
            "dividend_target_pct", "reserve_purchase_cap_pct", "reserve_floor_pct", "risky_min_pct", "risky_max_pct",
            "drag_pct")


def resolve_portfolio(port: dict) -> dict:
    if port.get("kind", "GROWTH_TARGET") == "REGULAR":
        params = {**REGULAR_DEFAULTS, **port["parameters"]}
        params["allocation"] = {t: float(v) for t, v in params["allocation"].items()}
        params["drag"], params["absolute_dev"], params["relative_dev"] = (
            float(params["drag"]), float(params["absolute_dev"]), float(params["relative_dev"]))
        return {"id": port["id"], "name": port["name"], "kind": "REGULAR", "parameters": params}
    out = {**STRATEGY_DEFAULTS, **port}
    for k in ("recovery", "spike"):
        out[k] = {**STRATEGY_DEFAULTS[k], **port.get(k, {})}
    for k in PCT_KEYS:
        out[k] = float(out[k])
    out["recovery"]["drawdown_pct"] = float(out["recovery"]["drawdown_pct"])
    out["recovery"]["reset_risky_weight_pct"] = float(out["recovery"]["reset_risky_weight_pct"])
    out["spike"]["gain_pct"] = float(out["spike"]["gain_pct"])
    out["spike"]["reset_risky_weight_pct"] = float(out["spike"]["reset_risky_weight_pct"])
    return {"id": port["id"], "name": port["name"], **{k: out[k] for k in STRATEGY_DEFAULTS}}


def resolve_parameters(params: dict, start: pd.Timestamp, end: pd.Timestamp) -> dict:
    out = {**PARAM_DEFAULTS, **params}
    out["start_date"], out["end_date"] = start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
    for k in NUMBERS:
        out[k] = float(out[k])
    return out


def _r6(a) -> list:
    return [None if np.isnan(x) else x for x in np.round(np.asarray(a, dtype=float), 6).tolist()]


def _sleeve_index(twr: np.ndarray, value: np.ndarray) -> np.ndarray:
    """Index 100 of the sleeve: with no value at the end of the day it is undefined, and restarts at 100 with a balance."""
    out = np.full(len(value), np.nan)
    for i, v in enumerate(value):
        if v > 0:
            out[i] = 100.0 if i == 0 or value[i - 1] <= 0 else out[i - 1] * twr[i] / twr[i - 1]
    return out


def _twr_stats(twr: np.ndarray, index: pd.DatetimeIndex, value: np.ndarray | None = None) -> dict:
    """CAGR, volatility and max drawdown of the TWR index. A sleeve that ran out of balance (`value` ≤ 0 some day):
    CAGR is undefined, volatility uses only the days that started with a balance, drawdown the continuous index."""
    ret = twr[1:] / twr[:-1] - 1
    held = np.ones(len(ret), bool) if value is None else value[:-1] > 0
    years = (index[-1] - index[0]).days / bt.DAYS_PER_YEAR
    full = value is None or bool((value > 0).all())
    return {"cagr": ((twr[-1] / twr[0]) ** (1 / years) - 1) * 100 if full else None,
            "vol": ret[held].std() * np.sqrt(bt.TRADING_DAYS) * 100, "mdd": bt.drawdown(twr).min() * 100}


def _sleeve(index, start_val, end_val, twr, value, flows: dict, dated: list[tuple]) -> dict:
    """Row of `sleeve_stats`: CAGR/vol/drawdown of the TWR index and MWRR (IRR) of the sleeve's dated flows."""
    st = _twr_stats(twr, index, value)
    dates = [index[0]] + [d for d, _ in dated] + [index[-1]]
    cf = [-start_val] + [-f for _, f in dated] + [end_val]
    return {"start_val": start_val, "end_val": end_val, "investment_cagr": st["cagr"], "volatility": st["vol"],
            "max_drawdown": st["mdd"], "mwrr": bt.xirr(dates, cf), **flows}


def _strategy_stats(sim: dict, ledger: list[dict]) -> dict:
    risky_w = sim["risky"] / sim["total"] * 100
    sell_reasons = {"TARGET_SELL", "RECOVERY_EXIT_RESET", "SPIKE_RESET"}
    trades = [t for r in ledger for t in r["trades"]]
    gross_buy = sum(t["executed"] for t in trades if t["executed"] > 0)
    gross_sell = -sum(t["executed"] for t in trades if t["executed"] < 0)
    last = sim["state"]
    return {
        "reviews": float(len(ledger)),
        "buy_reviews": float(sum(r["executed_trade"] > 0 for r in ledger)),
        "sell_reviews": float(sum(r["executed_trade"] < 0 for r in ledger)),
        "skipped_sell_reviews": float(sum("RECOVERY_SELL_SKIPPED" in r["reasons"] for r in ledger)),
        "constrained_reviews": float(sum(bool(LIMIT_REASONS & set(r["reasons"])) for r in ledger)),
        "recovery_entries": float(last["entries"]), "spike_resets": float(last["spike_resets"]),
        "mean_risky_weight_pct": float(risky_w.mean()), "min_risky_weight_pct": float(risky_w.min()),
        "max_risky_weight_pct": float(risky_w.max()), "ending_risky_weight_pct": float(risky_w[-1]),
        "ending_reserve_weight_pct": float(100 - risky_w[-1]), "gross_purchases": gross_buy, "gross_sales": gross_sell,
        "total_internal_transfers": gross_buy + gross_sell, "recovery_resets": float(last["recovery_resets"]),
        "unfunded_withdrawals": float(sim["unf"].sum()),
    }


def _events(sim: dict, idx: pd.DatetimeIndex) -> list[dict]:
    by_day = {}
    for e in sim["events"][1:]:
        by_day.setdefault(e["date"], []).append(e)
    for r in sim["ledger"]:
        for t in r["trades"]:
            if t["executed"]:
                by_day.setdefault(r["date"], []).append({
                    "date": r["date"], "kind": "TRADE", "amount": t["executed"], "risky_flow": t["executed"],
                    "reserve_flow": -t["executed"], "requested": t["requested"], "paid": None, "unfunded": None,
                    "reason": t["reason"]})
    out = [sim["events"][0], *[e for d in sorted(by_day) for e in by_day[d]]]
    return [{**e, "date": e["date"].strftime("%Y-%m-%d")} for e in out]


def strategy_run(sim: dict, idx: pd.DatetimeIndex) -> dict:
    t = bt._ts(idx)
    ledger = [{**r, "date": r["date"].strftime("%Y-%m-%d"), "period_start": r["period_start"].strftime("%Y-%m-%d"),
               "period_end": r["period_end"].strftime("%Y-%m-%d")} for r in sim["ledger"]]
    dated = lambda a: [(idx[i], a[i]) for i in range(1, len(idx)) if a[i]]
    ext_r, ext_s = sim["ext_risky"], sim["ext_reserve"]
    dep, wd = sim["dep"], sim["wd"]
    sleeves = {}
    for name, ext, own, twr in (("total", dep - wd, None, sim["twr"]), ("risky", ext_r, sim["int_risky"], sim["r_twr"]),
                                ("reserve", ext_s, -sim["int_risky"], sim["s_twr"])):
        flow = ext if own is None else ext + own
        series = {"total": sim["total"], "risky": sim["risky"], "reserve": sim["reserve"]}[name]
        start = {"total": sim["start_val"], "risky": sim["start_risky"], "reserve": sim["start_reserve"]}[name]
        flows = {"external_deposits": float(dep.sum()) if name == "total" else float(
            sum(e["risky_flow" if name == "risky" else "reserve_flow"] for e in sim["events"] if e["kind"] == "DEPOSIT")),
                 "funded_withdrawals": float(wd.sum()) if name == "total" else float(
            -sum(e["risky_flow" if name == "risky" else "reserve_flow"] for e in sim["events"]
                 if e["kind"] == "WITHDRAWAL")),
                 "distributions": None,
                 "internal_net_flow": 0.0 if name == "total" else float(
                     (sim["int_risky"] if name == "risky" else -sim["int_risky"]).sum())}
        sleeves[name] = _sleeve(idx, start, float(series[-1]), twr, series, flows, dated(flow))
    return {"balances": [t, _r6(sim["total"]), _r6(sim["risky"]), _r6(sim["reserve"])],
            "investment_performance": [t, _r6(sim["twr"] * 100), _r6(_sleeve_index(sim["r_twr"], sim["risky"])),
                                       _r6(_sleeve_index(sim["s_twr"], sim["reserve"]))],
            "allocations": [t, _r6(sim["risky"] / sim["total"] * 100), _r6(sim["reserve"] / sim["total"] * 100)],
            "targets": [t, _r6(sim["risky"]), _r6(sim["target"])], "income": [],
            "external_flows": [t, _r6(sim["dep"]), _r6(sim["wd"]), _r6(sim["unf"])],
            "internal_flows": [t, _r6(sim["int_risky"]), _r6(-sim["int_risky"])],
            "review_ledger": ledger, "events": _events(sim, idx), "sleeve_stats": sleeves,
            "strategy_stats": _strategy_stats(sim, sim["ledger"]),
            "unavailable_reasons": {"income": "Separate price/distribution history is unavailable."}}


def _regular(port: dict, px: pd.DataFrame, bt_body: dict, with_flows: bool) -> dict:
    """Plain portfolio: `bt.simulate` (with the base-day contribution) becomes a run in the 9Sig shape."""
    body = bt_body if with_flows else {**bt_body, "cashflow_legs": [], "one_time_cashflows": []}
    sim = bt.simulate(px, port["parameters"], body, None)
    idx, t = px.index, bt._ts(px.index)
    n = len(idx)
    dep, wd = np.zeros(n), np.zeros(n)
    events = [{"date": idx[0].strftime("%Y-%m-%d"), "kind": "INITIAL_FUNDING", "amount": body["start_val"],
               "risky_flow": 0.0, "reserve_flow": 0.0, "requested": None, "paid": None, "unfunded": None,
               "reason": None}]
    for c in sim["cashflows"]:
        i = idx.get_loc(pd.Timestamp(c["date"]))
        a = c["amount"]
        dep[i], wd[i] = max(a, 0), max(-a, 0)
        events.append({"date": c["date"], "kind": "DEPOSIT" if a > 0 else "WITHDRAWAL", "amount": a,
                       "risky_flow": 0.0, "reserve_flow": 0.0, "requested": None if a > 0 else -a,
                       "paid": None if a > 0 else -a, "unfunded": None if a > 0 else 0.0, "reason": None})
    values, twr = sim["values"].to_numpy(), sim["twr"].to_numpy()
    start = float(values[0])
    dated = [(pd.Timestamp(c["date"]), c["amount"]) for c in sim["cashflows"] if pd.Timestamp(c["date"]) != idx[0]]
    st = _twr_stats(twr, idx)
    total = {"start_val": start, "end_val": float(values[-1]), "investment_cagr": st["cagr"], "volatility": st["vol"],
             "max_drawdown": st["mdd"],
             "mwrr": bt.xirr([idx[0]] + [d for d, _ in dated] + [idx[-1]],
                             [-start] + [-a for _, a in dated] + [float(values[-1])]),
             "external_deposits": float(dep.sum()), "funded_withdrawals": float(wd.sum()), "distributions": 0.0,
             "internal_net_flow": 0.0}
    run = {"balances": [t, _r6(values)], "investment_performance": [t, _r6(twr * 100)],
           "allocations": [t, *[_r6(sim["weights"][:, j] * 100) for j in range(sim["weights"].shape[1])]],
           "targets": [], "income": [], "external_flows": [t, _r6(dep), _r6(wd), _r6(np.zeros(n))],
           "internal_flows": [], "review_ledger": [], "events": events, "sleeve_stats": {"total": total},
           "strategy_stats": {},
           "unavailable_reasons": {"income": "Distribution attribution is not reported for ordinary comparisons."}}
    return run


def _tickers(ports: list[dict]) -> list[str]:
    out = []
    for p in ports:
        out += [p["risky_asset"], p["reserve_asset"]] if p["kind"] == "GROWTH_TARGET" else list(
            p["parameters"]["allocation"])
        if p["kind"] == "GROWTH_TARGET" and p["recovery"].get("reference_ticker"):
            out.append(p["recovery"]["reference_ticker"])
    return list(dict.fromkeys(out))


@checked
def run(body: dict) -> dict:
    params_in, ports_in = body["parameters"], body["portfolios"]
    ports = [resolve_portfolio(p) for p in ports_in]
    for p in ports:
        if p["kind"] != "GROWTH_TARGET":
            continue
        if p["dividend_target_mode"] != "NONE":
            raise NotImplementedError("dividend_target_mode ≠ NONE is not supported")
    if params_in.get("target_currency", "USD") != "USD":
        raise NotImplementedError("target_currency ≠ USD is not supported by 9Sig")
    if params_in.get("adj_inflation") or params_in.get("adjust_cashflows_for_inflation"):
        raise NotImplementedError("inflation adjustment is not supported by 9Sig")
    bench = params_in.get("benchmark_ticker") or "SPYSIM"
    tickers = list(dict.fromkeys(_tickers(ports) + [bench]))
    prices = bt.load_prices(tickers)
    start, end = params_in.get("start_date") or "1900-01-01", params_in.get("end_date") or "2999-12-31"
    px_all = prices.dropna()
    px = align(prices, start, end)
    idx = px.index
    params = resolve_parameters(params_in, idx[0], idx[-1])
    has_flows = bool(params["cashflow_legs"] or params["one_time_cashflows"])
    bt_flow = {"start_val": params["start_val"], "cashflow_legs": params["cashflow_legs"],
               "one_time_cashflows": params["one_time_cashflows"],
               "annual_cashflow_growth_rate": params["annual_cashflow_growth_rate"],
               "adjust_cashflows_for_inflation": params["adjust_cashflows_for_inflation"], "base_day_cashflow": True}
    runs_by_port, bt_ports, synthetic, override = [], [], {}, {}
    for k, port in enumerate(ports):
        if port["kind"] == "REGULAR":
            bt_ports.append(port["parameters"])
            runs_by_port.append((_regular(port, px, bt_flow, False), _regular(port, px, bt_flow, True) if has_flows
                                 else None))
            continue
        ref_t = port["recovery"].get("reference_ticker") or port["risky_asset"]
        ref_full = ticker_series(ref_t)
        full_index = px_all.index
        sims = [simulate_strategy(px, full_index, ref_full, port, params, flows) for flows in ((False, True) if has_flows
                                                                                          else (False,))]
        r0 = strategy_run(sims[0], idx)
        r1 = strategy_run(sims[1], idx) if has_flows else None
        name = f"__9sig{k}__"
        synthetic[name] = pd.Series(sims[0]["total"], index=idx)
        bt_ports.append({"allocation": {name: 100}, "rebalance_freq": "None"})
        best = sims[-1]  # the path with cashflow, if there is one
        w = np.c_[best["risky"], best["reserve"]] / best["total"][:, None]
        cash = [{"date": e["date"].strftime("%Y-%m-%d"), "amount": e["amount"] if e["kind"] == "DEPOSIT" else -e["paid"],
                 "total": float(best["total"][idx.get_loc(e["date"])]), "cum_cashflow": 0.0}
                for e in best["events"][1:] if e["kind"] in ("DEPOSIT", "WITHDRAWAL")]
        cum = 0.0
        for c in cash:
            cum += c["amount"]
            c["cum_cashflow"] = cum
        override[k] = {"values": pd.Series(best["total"], index=idx), "twr": pd.Series(sims[0]["twr"], index=idx),
                       "events": [], "tickers": ["Risky", "Reserve"],
                       "target": np.array([port["initial_risky_weight_pct"], port["initial_reserve_weight_pct"]]) / 100,
                       "cashflows": cash, "contributions": params["start_val"] + cum,
                       "weights": w, "weights_pre": w, "income": None,
                       "asset_rets": np.c_[px[port["risky_asset"]].pct_change().fillna(0).to_numpy(),
                                           px[port["reserve_asset"]].pct_change().fillna(0).to_numpy()]}
        runs_by_port.append((r0, r1))

    bt_body = {"start_date": idx[0].strftime("%Y-%m-%d"), "end_date": params["end_date"],
               "start_val": params["start_val"], "adj_inflation": params["adj_inflation"],
               "rolling_window": int(params["rolling_window"]), "target_currency": params["target_currency"],
               "cashflow": 0, "benchmark_ticker": bench, "backtests": bt_ports, **{
                   k: bt_flow[k] for k in ("cashflow_legs", "one_time_cashflows", "annual_cashflow_growth_rate",
                                           "adjust_cashflows_for_inflation", "base_day_cashflow")},
               "withdrawal_surface_include": params["withdrawal_surface_include"]}
    res = bt.run(bt_body, synthetic=synthetic, sims_override=override)
    comparison = _comparison(res, ports, runs_by_port, idx, bench, params)

    results_out = []
    for k, (port, (r0, r1)) in enumerate(zip(ports, runs_by_port)):
        strategy = port["kind"] == "GROWTH_TARGET"
        results_out.append({
            "parent_id": port["id"], "name": port["name"], "kind": port["kind"],
            "preset_identity": f"{port['preset_id']}@{port['preset_version']}" if strategy else None,
            "modified": port != resolve_portfolio({**STRATEGY_DEFAULTS, "id": port["id"], "name": port["name"]})
            if strategy else False,
            "distribution_method": "UNAVAILABLE",
            "data_capabilities": {"paired_distributions": False, "risky_price": False, "reserve_price": False}
            if strategy else {},
            "reference_basis": {"recovery": port["recovery"]["reference_basis"], "spike": port["spike"]["reference_basis"]}
            if strategy else {},
            "runs": {"no_cashflow": r0, "with_cashflows": r1}, "identical_runs": not has_flows,
            "summary_stats": comparison["stats"][k], "unavailable_reasons": {}})
    return {"status": "success", "errors": [], "warnings": [], "schema_version": body.get("schema_version", 1),
            "calculation_version": "growth-target-v1", "run_fingerprint": "", "effective_start_date": params["start_date"],
            "effective_end_date": params["end_date"], "limiting_series": [], "target_currency": params["target_currency"],
            "currency_usage": comparison["currency_usage"], "inflation_basis": "REAL" if params["adj_inflation"] else "NOMINAL",
            "resolved_parameters": params, "resolved_portfolios": ports, "portfolio_order": [p["id"] for p in ports],
            "metrics_basis": "NO_CASHFLOW", "portfolio_results": results_out, "comparison_analytics": comparison}


def _comparison(res: dict, ports: list[dict], runs: list, idx: pd.DatetimeIndex, bench: str, params: dict) -> dict:
    """`bt.run` without the benchmark in the lists and with what changes for the sleeves."""
    n = len(ports)
    out = bt.drop_benchmark(res, n)
    for k in ("interest_rate_series", "treasury_yield_start", "treasury_yield_end", "treasury_yield_avg", "tbill_start",
              "tbill_end", "tbill_avg"):
        out[k] = None
    out["benchmark_explicit"] = False
    out["attribution"] = {"portfolios": [], "dollar_basis": "CASHFLOW_INCLUSIVE", "return_basis": "CASHFLOW_FREE",
                          "risk_frequency": "DAILY"}
    out["asset_statistics"] = {"assets": [], "portfolio_assets": []}
    out["income"] = {"summaries": [], "daily_income": [], "cumulative_income": []}
    seen = list(dict.fromkeys(_tickers(ports) + [bench]))
    out["currency_usage"] = [{"ticker": t, "native_currency": "USD", "target_currency": params["target_currency"],
                              "converted": params["target_currency"] != "USD"} for t in seen]
    labels, allocs = [], []
    for k, p in enumerate(ports):
        out["stats"][k]["diversification_ratio"] = None
        if p["kind"] == "GROWTH_TARGET":
            a = runs[k][1] or runs[k][0]
            labels.append([p["risky_asset"], p["reserve_asset"]])
            allocs.append([a["allocations"][0]] + [np.round(r, 4).tolist() for r in a["allocations"][1:]])  # 4 decimals
            out["rebalancing_stats"][k] = {"rebalancings": 0, "rebalancings_per_year": 0.0,
                                           "turnover_per_rebalancing": float("nan"), "turnover_per_year": 0.0}
            out["rebalancing_events"][k] = {"tickers": ["Risky", "Reserve"], "events": []}
        else:
            labels.append(list(p["parameters"]["allocation"]))
            allocs.append(out["allocations"][k])
            if len(p["parameters"]["allocation"]) == 1:  # a single asset: no rebalancing is counted
                out["rebalancing_stats"][k] = {"rebalancings": 0, "rebalancings_per_year": 0.0,
                                               "turnover_per_rebalancing": float("nan"), "turnover_per_year": 0.0}
                out["rebalancing_events"][k] = {"tickers": labels[-1], "events": []}
    out["allocation_labels"], out["allocations"] = labels, allocs
    out["ticker_allocations"] = [[] for _ in ports]
    for c in ("seasonality", "seasonality_years"):
        out["charts"][c] = out["charts"][c][:n]
    return out
