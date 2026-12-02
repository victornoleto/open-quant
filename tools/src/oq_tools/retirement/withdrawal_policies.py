"""Adaptive withdrawal policies of Monte Carlo (and SWR/Life Cycle): by time, by wealth, guardrails
(Guyton-Klinger) and a Level3-style reserve.

Rules:

- daily withdrawals = real yearly spending ÷ 252, adjusted by the scenario's inflation, after the day's return;
- rates in % of the initial real wealth; reviews after complete periods of 1/21/63/252 sessions;
- time: phases [end_year, annual_rate_pct], boundaries at 252 sessions a year;
- wealth: at the review, the band with the highest min_real_wealth_multiple ≤ real wealth ÷ initial (before the 1st
  review the 1x band holds); real spending stays fixed between reviews;
- guardrails: current rate = real yearly spending ÷ real wealth; above r(1+upper) it cuts spending_reduction_pct
  of the previous spending (except in the final disable_cuts_final_years), below r(1−lower) it raises by
  spending_increase_pct; a tie keeps it; at most one change per review;
- Level3: reserve = the portfolio's `reserve_tickers`; the rest is growth. Reviews measure the nominal return of
  growth (without withdrawals) against its daily maximum: a drop strictly beyond the threshold spends the
  reserve first, otherwise growth; no refill on the 1st review; then a window of refill_years of reviews
  moves from growth the reserve shortfall (inflation-adjusted) ÷ reviews left in the window; a drop cancels it. Rebalancing within each group;
  a depleted reserve is not a failure.
"""

from __future__ import annotations

import numpy as np

TRADING_DAYS = 252
REVIEW_DAYS = {"DAILY": 1, "MONTHLY": 21, "QUARTERLY": 63, "ANNUAL": 252}
POLICY_MODES = ("WITHDRAW_TIME_BASED", "WITHDRAW_WEALTH_BASED", "WITHDRAW_GUARDRAILS", "WITHDRAW_LEVEL3")


def _reviews(n: int, freq: str) -> np.ndarray:
    """Review days (1..n): after each complete period; daily starts on day 1."""
    k = REVIEW_DAYS[freq]
    days = np.arange(1, n + 1)
    return np.ones(n, bool) if k == 1 else ((days - 1) % k == 0) & (days > k)


def simulate(body: dict, port: dict, R: np.ndarray, w: np.ndarray, reb: int | None, infl_idx: np.ndarray,
             tickers: list[str]) -> dict:
    """A Monte Carlo policy = a Life Cycle plan with a single phase, from day 0 to the end (same engine)."""
    from oq_tools.retirement import lifecycle  # late import: lifecycle uses this module's rules

    n = R.shape[1]
    phase = {**{k: body.get(k) for k in ("cashflow_mode", "time_policy", "wealth_policy", "guardrail_policy",
                                         "level3_policy", "cashflow_freq", "adjust_cashflows_for_inflation")},
             "portfolio": port, "years": n / TRADING_DAYS}
    f = lifecycle.prepare(phase, tickers, last=True, advanced=False)
    f["reb"] = reb
    sim = lifecycle.simulate([f], R, infl_idx, body["start_val"], n)
    return {"values": sim["values"], "paid": -sim["flows"], "scheduled": sim["scheduled"], "cuts": sim["cuts"][:, 0],
            "increases": sim["increases"][:, 0], "first_cut_limit_day": np.where(sim["breach_day"] <= n, sim["breach_day"], -1),  # day of the cut limit
            "level3": phase["cashflow_mode"] == "WITHDRAW_LEVEL3", "reserve_paid": sim["reserve_paid"],
            "forced_growth_sales": sim["forced_growth_sales"], "reserve_exhausted": sim["reserve_exhausted"]}


def _take(h: np.ndarray, first: np.ndarray, amount: np.ndarray) -> np.ndarray:
    """Withdraws `amount` from the preferred group (mask per scenario) and the rest from the other, pro rata within it."""
    h = h.copy()
    for mask in (first, ~first):
        part = np.where(mask, h, 0)
        avail = part.sum(axis=1)
        use = np.minimum(amount, avail)
        h -= part * np.divide(use, avail, out=np.zeros_like(use), where=avail > 0)[:, None]
        amount = amount - use
    return h


def _shift(h, src, dst, move, target) -> np.ndarray:
    """Moves value from group src to dst (pro rata at the source, the group's target weights at the destination)."""
    h = h.copy()
    s = h[:, src].sum(axis=1)
    h[:, src] *= np.divide(s - move, s, out=np.zeros_like(s), where=s > 0)[:, None]
    tg = target[-1] if dst.any() else target[0]
    h += move[:, None] * np.where(dst, tg, 0)
    return h
