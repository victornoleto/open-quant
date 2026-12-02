"""Lump Sum vs DCA: investing everything at once against splitting the contribution, over every
historical window of a horizon.

Rules:
- Daily cadence: N = 21 × months equal contributions of start_val/N, from the first day to the last inclusive; what
  has not been contributed yet sits idle (UNINVESTED);
- Contribution Count (K = dca_num_contributions): K equal contributions of start_val/K on the sessions
  floor(k·(N−1)/(K−1)), k = 0..K−1 (the first on the first day, the last at the window's end, which earns nothing);
  N is the same as Daily's; K only applies to the main row: `horizon_sensitivity` is always Daily
  (K = N at each horizon). K=1 is the lump sum;
- only the Daily and Contribution Count cadences are supported (Every Week, Every 2 Weeks and Monthly are
  refused);
- cash (money_on_side): UNINVESTED sits idle; TBILLS earns CASHX (daily T-bill return) and
  OTHER_ASSET the total return of `money_on_side_ticker`. Each instalment earns c[contribution day]/c[first day]
  until it enters the portfolio (same as investing balance ÷ instalments left). The window is the intersection of
  the assets' dates with the cash series (it limits effective_start_date);
- the portfolio follows the backtest's TWR index over the whole window (rebalancing on the global calendar), so
  each instalment earns twr[end]/twr[contribution day];
- windows start on every session with N sessions ahead;
- drawdown split: the portfolio's drawdown on the first day, measured from start_date; > −threshold is "within",
  ≤ −threshold is "deeper". The base day before start_date has no drawdown and is outside both groups.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core.validate import checked

DAYS_PER_MONTH = 21
HORIZONS = range(1, 61)
STAT_KEYS = ("lumpsum_end_value", "dca_end_value", "ls_minus_dca_end_value", "ls_to_dca_ratio", "dca_to_ls_ratio")


def _summary(x: np.ndarray, pivot: float) -> dict:
    """Distribution of a metric; `pivot` separates gain from loss (initial value, 0 or 1)."""
    if not len(x):
        return {}
    q = np.percentile(x, [1, 5, 25, 50, 75, 95, 99])
    win, loss = x[x > pivot], x[x <= pivot]
    return {"minimum": float(x.min()), **{f"p{p}": float(v) for p, v in zip((1, 5, 25, 50, 75, 95, 99), q)},
            "maximum": float(x.max()), "mean": float(x.mean()), "std": float(x.std()),
            "win_pct": len(win) / len(x) * 100, "mean_win": float(win.mean()) if len(win) else None,
            "mean_loss": float(loss.mean()) if len(loss) else None, "period_count": len(x)}


def contribution_offsets(n: int, k: int) -> np.ndarray:
    """Sessions (inside the window of n) of the k contributions: floor(k·(n−1)/(K−1)); K=1 contributes on day one only."""
    if k < 1:
        raise ValueError("dca_num_contributions must be >= 1")
    return np.floor(np.arange(k) * (n - 1) / max(k - 1, 1)).astype(int)


def scenarios(twr: np.ndarray, n: int, start_val: float, cash: np.ndarray | None = None,
              contributions: int | None = None) -> dict[str, np.ndarray]:
    """`cash`: return index of cash (None = idle). `contributions`: K of the Contribution Count cadence
    (None = Daily, one contribution per session of the window)."""
    m = len(twr) - n + 1
    if m <= 0:
        return {k: np.array([]) for k in STAT_KEYS}
    g = np.ones_like(twr) if cash is None else cash
    end = twr[n - 1:]
    ls = start_val * end / twr[:m]
    f = g / twr  # the instalment of day d is worth g[d]/g[start] × end/twr[d]
    if contributions is None:  # vectorized: sum of f over blocks of n days
        acc = np.cumsum(np.r_[0, f])
        dca = start_val / n * end * (acc[n:] - acc[:m]) / g[:m]
    else:
        offs = contribution_offsets(n, contributions)
        dca = start_val / contributions * end * sum(f[o:o + m] for o in offs) / g[:m]
    return {"lumpsum_end_value": ls, "dca_end_value": dca, "ls_minus_dca_end_value": ls - dca,
            "ls_to_dca_ratio": ls / dca, "dca_to_ls_ratio": dca / ls}


def _block(sc: dict, sel: np.ndarray, start_val: float) -> dict:
    pivots = dict(zip(STAT_KEYS, (start_val, start_val, 0, 1, 1)))
    return {k: _summary(sc[k][sel], pivots[k]) for k in STAT_KEYS}


def _headline(sc: dict, sel: np.ndarray) -> dict:
    adv = (sc["ls_to_dca_ratio"][sel] - 1) * 100
    return {"scenario_count": int(sel.sum()), "ls_win_rate": float((adv > 0).mean() * 100) if len(adv) else None,
            "mean_ls_advantage": float(adv[adv > 0].mean()) if (adv > 0).any() else None,
            "mean_ls_disadvantage": float(adv[adv <= 0].mean()) if (adv <= 0).any() else None}


@checked
def run(body: dict) -> dict:
    cadence = body.get("dca_cadence", "Daily")
    side = body.get("money_on_side", "UNINVESTED")
    if cadence not in ("Daily", "Contribution Count") or side not in ("UNINVESTED", "TBILLS", "OTHER_ASSET") \
            or body.get("drawdown_filter_source", "PORTFOLIO") != "PORTFOLIO" or body.get("adj_inflation"):
        raise NotImplementedError("lumpsum-dca: only Daily and Contribution Count, portfolio filter and no "
                                  "adj_inflation (Every Week/Every 2 Weeks/Monthly are not supported)")
    if body.get("target_currency", "USD") != "USD":
        raise NotImplementedError("lumpsum-dca: USD only")
    count = body.get("dca_num_contributions") if cadence == "Contribution Count" else None
    if cadence == "Contribution Count" and not count:
        raise ValueError("Contribution Count needs dca_num_contributions")
    ticker = body.get("money_on_side_ticker") or ""
    if side == "OTHER_ASSET" and not ticker:
        raise ValueError("OTHER_ASSET needs money_on_side_ticker")
    cash_col = {"UNINVESTED": None, "TBILLS": bt.RISK_FREE, "OTHER_ASSET": ticker}[side]
    alloc = body["allocation"]
    window = (body.get("start_date") or "1800-01-01", body.get("end_date") or "2100-01-01")
    px = bt.align({"start_date": window[0], "end_date": window[1]},
                  bt.load_prices(list(alloc) + ([cash_col] if cash_col else []), window))
    cash = px[cash_col].to_numpy() if cash_col else None
    px = px[list(alloc)]
    port = {k: body.get(k) for k in ("rebalance_freq", "rebalance_offset", "absolute_dev", "relative_dev",
                                     "absolute_dev_below", "absolute_dev_above", "relative_dev_below",
                                     "relative_dev_above")}
    sim = bt.simulate(px, {"allocation": alloc, "invest_dividends": body.get("invest_dividends", True),
                           "drag": body.get("drag", 0), **port}, {"start_val": body["start_val"]}, None)
    twr = sim["twr"].to_numpy()
    sv = body["start_val"]
    # The base day before start_date is not in the drawdown series (NaN: outside both groups).
    pre = bool(body.get("start_date")) and px.index[0] < pd.Timestamp(body["start_date"])
    dd = np.r_[[np.nan] * pre, bt.drawdown(twr[int(pre):]) * 100]
    thr = body.get("drawdown_threshold_pct", 5.0)

    def evaluate(months: int, k: int | None = None):
        n = months * DAYS_PER_MONTH
        sc = scenarios(twr, n, sv, cash, k)
        m = len(sc["lumpsum_end_value"])
        d = dd[:m]
        within, deeper = d > -thr, d <= -thr  # NaN falls outside both
        return n, sc, np.ones(m, bool), within, deeper

    months = body["dca_horizon_months"]
    n, sc, all_, within, deeper = evaluate(months, count)
    m = len(sc["lumpsum_end_value"])
    idx = px.index
    paths = [{"start_date": idx[i].strftime("%Y-%m-%d"), "end_date": idx[i + n - 1].strftime("%Y-%m-%d"),
              **{k: float(sc[k][i]) for k in STAT_KEYS}} for i in range(m)]
    horizons = []
    for h in HORIZONS:
        _, s2, a2, w2, d2 = evaluate(h)  # the sensitivity is always Daily, even with Contribution Count
        horizons.append({"dca_horizon_months": h,
                         **{name: {**_headline(s2, sel), "summary_stats": _block(s2, sel, sv)}
                            for name, sel in (("all", a2), ("within", w2), ("deeper", d2))}})
    return {"effective_start_date": idx[0].strftime("%Y-%m-%d"), "effective_end_date": idx[-1].strftime("%Y-%m-%d"),
            "rows": [{"dca_cadence": cadence, "dca_horizon_months": months, "dca_num_contributions": count,
                      "money_on_side": side, "money_on_side_ticker": ticker, **_headline(sc, all_)}],
            "path_rows": paths, "summary_stats": _block(sc, all_, sv),
            "drawdown_split": {"source": "PORTFOLIO", "threshold_pct": thr,
                               "within_indices": np.nonzero(within)[0].tolist(),
                               "deeper_indices": np.nonzero(deeper)[0].tolist(),
                               "within_summary_stats": _block(sc, within, sv),
                               "deeper_summary_stats": _block(sc, deeper, sv),
                               "total_scenario_count": m, "within_scenario_count": int(within.sum()),
                               "deeper_scenario_count": int(deeper.sum())},
            "horizon_sensitivity": horizons, "errors": []}
