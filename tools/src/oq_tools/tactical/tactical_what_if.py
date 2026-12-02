"""Tactical What-If: extends the tactical strategy's data with hypothetical future sessions (ETF return % and macro
levels) and tells which allocation the signals would pick.

Rules:
- request `{base_params: <tactical request>, future_points: [{date, ticker_returns: {real ETF: %}, macro_levels:
  {macro: level}}], include_model_snapshots}`; the indicator series are cut at the base day (last session of the
  strategy) and continue through the future points: price = last × (1 + ret/100) compounded, macros = given level.
  SMA, RSI, delay and hysteresis run over the extended series;
- `rows`, one per future date: `selected_allocation_*` = allocation chosen at the previous close (the one earning on
  the day) with the previous day's signals in `signals_for_allocation`; `allocation_for_next_day_*` = the one chosen
  at the day's close, with `signals_asof_close`. `selection_reason` is null and `rebalance_eligible`/`trade_at_close`
  true (trading_freq Daily);
- `signal_charts` = the tactical charts extended to the future sessions, only sessions dated ≥ (last future date −
  1 year); price stays on the base day's scale. `switches` = [dates, index of the allocation earning on the day] in
  that same window;
- `required_inputs` = `what_if_seed` of the base request; with 1 point (`include_model_snapshots`) the allocations'
  assets are included too. FIXED allocations: `ranked_*` and `model_snapshots` empty and
  `model_transition` constant.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.tactical import tactical
from oq_tools.core.validate import checked

MODEL_TRANSITION = {"actionable_change": False, "primary_reason": "no_actionable_model_change",
                    "reasons": ["no_actionable_model_change"], "weight_tolerance_pct": 0.01}


def _ext(points: list[dict], base: pd.Timestamp) -> dict:
    dates = pd.DatetimeIndex([p["date"] for p in points])
    if len(dates) and (dates[0] <= base or not dates.is_monotonic_increasing or dates.has_duplicates):
        raise ValueError("what-if: dates strictly increasing and after the base day")
    keys = lambda f: sorted({k for p in points for k in p[f]})
    series = lambda f, k: pd.Series([p[f][k] for p in points], index=dates, dtype=float)
    return {"base": base, "dates": dates, "returns": {k: series("ticker_returns", k) for k in keys("ticker_returns")},
            "levels": {k: series("macro_levels", k) for k in keys("macro_levels")}}


@checked
def run(body: dict) -> dict:
    base_params, points = body["base_params"], body["future_points"]
    p = tactical.path(base_params)
    idx = p["px"].index
    ext = _ext(points, idx[-1])
    need = tactical.what_if_seed(base_params, idx)  # without the allocation-only assets (optional)
    for pt in points:
        for f, key in (("ticker_returns", "tickers"), ("macro_levels", "macros")):
            if missing := [k for k in need[key] if k not in pt[f]]:
                raise ValueError(f"what-if: {f} of {missing} is missing on {pt['date']}")
    full = p["full_index"].append(ext["dates"])
    sig = tactical.signals(base_params, full, ext)
    pick = tactical.choose(base_params, sig, len(full))
    allocs, n0 = base_params["allocations"], len(p["full_index"])
    state = lambda j: {k: None if np.isnan(v[j]) else bool(v[j]) for k, v in sig.items()}
    rows = []
    for i, d in enumerate(ext["dates"]):
        j = n0 + i
        rows.append({"date": d.strftime("%Y-%m-%d"), "selection_reason": None, "rebalance_eligible": True,
                     "selected_allocation_idx": int(pick[j - 1]), "selected_allocation_name": allocs[pick[j - 1]]["name"],
                     "trade_at_close": True, "allocation_for_next_day_idx": int(pick[j]),
                     "allocation_for_next_day_name": allocs[pick[j]]["name"], "signals_asof_close": state(j),
                     "signals_for_allocation": state(j - 1)})
    keep = np.nonzero(full >= ext["dates"][-1] - pd.DateOffset(years=1))[0]
    charts = tactical.signal_charts(base_params, full[keep], ext)
    held = np.r_[pick[0], pick[:-1]][keep]
    return {"required_inputs": tactical.what_if_seed(base_params, idx, len(points) == 1),
            "signal_charts": charts, "switches": [bt._ts(full[keep]), held.tolist()], "rows": rows,
            "ranked_holdings": [], "ranked_score_charts": [], "model_snapshots": [],
            "model_transition": MODEL_TRANSITION, "errors": []}
