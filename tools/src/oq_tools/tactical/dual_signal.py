"""Dual Signal Analyzer: 2D grid of two signals (X, Y) with future metrics per cell.

Rules:
- signals, future metrics, sampling and bins as in the Signal Analyzer (`signal.py`); a cell is closed on the right
  only in the last band; CUSTOM = inner edges (min and max are added);
- statistic: GEOM = geometric mean of the cell's returns; ARITH = mean; MEDIAN = median; only RETURN has
  `forward_annualized`, always (1+value)^(252/h) − 1 over the statistic's value; cell volatility = standard deviation
  (ddof 0) of all daily returns of the future windows × √252 (MEDIAN: median of the per-row values);
- `splits` > 1: same slices as Signal; each segment's edges are the overall inner ones + the segment's min and max.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from oq_tools.core.backtest import _ts
from oq_tools.tactical.signal import (_slices, bin_index, bin_statistic, clip_edges, edges, expression, forward, forward_moments,
                     forward_name, sample_dates, signal_format, window_dates)
from oq_tools.core.validate import checked

_bin = bin_index  # name used by Research Charts


def _grid(x, y, fvals, mom, fwds, stat, ex, ey) -> list[dict]:
    bx, by = bin_index(x, ex), bin_index(y, ey)
    cells = []
    for i in range(len(ex) - 1):
        for j in range(len(ey) - 1):
            m = (bx == i) & (by == j)
            vals = [bin_statistic(fvals[k][m], tuple(a[m] for a in mom[k]) if mom[k] else None, f["metric"], stat,
                                  int(f["horizon_days"])) if m.any() else (None, None) for k, f in enumerate(fwds)]
            cells.append({"x_left": float(ex[i]), "x_right": float(ex[i + 1]),
                          "x_min_observed": float(x[m].min()) if m.any() else None,
                          "x_max_observed": float(x[m].max()) if m.any() else None,
                          "y_left": float(ey[j]), "y_right": float(ey[j + 1]),
                          "y_min_observed": float(y[m].min()) if m.any() else None,
                          "y_max_observed": float(y[m].max()) if m.any() else None,
                          "count": int(m.sum()), "forward_values": [v for v, _ in vals],
                          "forward_counts": [int(m.sum())] * len(fwds), "forward_annualized": [a for _, a in vals]})
    return cells


@checked
def run(body: dict) -> dict:
    sx, sy, fwds = body["signal_x"], body["signal_y"], body["forwards"]
    cols = {"x": expression(sx), "y": expression(sy)} | {f"f{i}": forward(f) for i, f in enumerate(fwds)}
    for i, f in enumerate(fwds):
        if f["metric"] == "VOLATILITY":
            cols[f"m1_{i}"], cols[f"m2_{i}"] = forward_moments(f)
    df = pd.concat(cols, axis=1)
    data = df.loc[sample_dates(df.index, body)].dropna()
    if len(data) < 2:
        raise ValueError(f"no data in the window: {len(data)} observation(s) with the signal and the forward metric")
    stat = body.get("reg_statistic", "GEOM")
    names = {"signal_x_name": sx["name"], "signal_y_name": sy["name"], "forward_names": [forward_name(f) for f in fwds],
             "forward_formats": ["percent"] * len(fwds), "x_formats": [signal_format(sx)],
             "y_formats": [signal_format(sy)]}

    def part(d, ex=None, ey=None):
        x, y = d.x.to_numpy(), d.y.to_numpy()
        ex = edges(x, body.get("x_binning", "QUINTILE"), body.get("x_bins", 2), body.get("x_custom_edges"), True) \
            if ex is None else clip_edges(ex, x)
        ey = edges(y, body.get("y_binning", "QUINTILE"), body.get("y_bins", 3), body.get("y_custom_edges"), True) \
            if ey is None else clip_edges(ey, y)
        fvals = [d[f"f{k}"].to_numpy() for k in range(len(fwds))]
        mom = [(d[f"m1_{k}"].to_numpy(), d[f"m2_{k}"].to_numpy()) if f["metric"] == "VOLATILITY" else None
               for k, f in enumerate(fwds)]
        return {"x_bins": ex.tolist(), "y_bins": ey.tolist(), "statistic": stat,
                "cells": _grid(x, y, fvals, mom, fwds, stat, ex, ey),
                "chart_data": {"Value": [_ts(d.index)] + [d[c].tolist() for c in d.columns if not c.startswith("m")]},
                "start_date": d.index[0].strftime("%Y-%m-%d"), "end_date": d.index[-1].strftime("%Y-%m-%d")}, ex, ey

    out, ex, ey = part(data)
    out |= names | window_dates(df.index, body) | {"errors": [], "segments": [],
                                                   "strategy_start_date": data.index[0].strftime("%Y-%m-%d")}
    splits = int(body.get("splits", 1))
    if splits > 1:
        out["segments"] = [names | part(data.iloc[sl], ex, ey)[0] for sl in _slices(len(data), splits)]
    return out
