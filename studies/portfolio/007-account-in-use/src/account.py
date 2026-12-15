"""Study portfolio/007's own helpers: time underwater, turnover, the proxy check, the rolling-window starts, quantiles and
the rebalancing choice rule (meta.yaml `choice_rule`). Everything else is imported from the source studies."""

from __future__ import annotations

import numpy as np
import pandas as pd

TD = 252


def underwater(unit: pd.Series) -> dict:
    """The longest spell under a previous peak (calendar days from the peak to the session back at it, or to the end) and
    the share of sessions under the peak."""
    peak = unit.cummax()
    under = (unit < peak).to_numpy()
    longest, start = 0, None
    for i, u in enumerate(under):
        if u and start is None:
            start = i - 1                                   # the peak is the session before the first one under it
        if start is not None and (not u or i == len(under) - 1):
            longest = max(longest, (unit.index[i] - unit.index[start]).days)
            start = None
    return {"longest_days": int(longest), "share_of_time": float(under.mean())}


def turnover(run) -> float:
    """Value traded (buys and sells, transfers and the tax's sales included) over the mean equity, per year."""
    years = (len(run.equity) - 1) / TD
    return float(run.ledger["value"].abs().sum() / run.equity.mean() / years)


def _monthly(r: pd.Series) -> pd.Series:
    return (1 + r).groupby(r.index.to_period("M")).prod() - 1


def _cagr_mdd(r: pd.Series) -> tuple[float, float]:
    lvl = (1 + r).cumprod()
    return float(lvl.iloc[-1] ** (TD / len(r)) - 1), float((lvl / lvl.cummax() - 1).min())


def proxy_check(proxy_r: pd.Series, sim_r: pd.Series, bars: dict) -> dict:
    """The proxy against the simulated series on the sessions both have: monthly correlation, annualized monthly tracking
    error, CAGR and max DD differences (proxy - simulated), and whether every bar of `meta.yaml` `proxy_gate.bars` holds."""
    j = pd.concat([proxy_r, sim_r], axis=1, keys=["p", "s"]).dropna()
    m = pd.DataFrame({k: _monthly(j[k]) for k in ("p", "s")})
    (cp, dp), (cs, ds) = _cagr_mdd(j["p"]), _cagr_mdd(j["s"])
    out = {"from": str(j.index[0].date()), "to": str(j.index[-1].date()), "months": len(m),
           "corr": float(m["p"].corr(m["s"])), "te": float((m["p"] - m["s"]).std() * np.sqrt(12)),
           "cagr_proxy": cp, "cagr_sim": cs, "d_cagr": cp - cs, "mdd_proxy": dp, "mdd_sim": ds, "d_mdd": dp - ds}
    out["passes"] = bool(out["corr"] >= bars["monthly_corr_min"] and abs(out["d_cagr"]) <= bars["abs_cagr_diff_max"]
                         and abs(out["d_mdd"]) <= bars["abs_mdd_diff_max"])
    return out


def window_starts(index: pd.DatetimeIndex, years: int, last: pd.Timestamp) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """(start, end) of every window of `years`: the start is the first session of a month, the end the last session before
    the month `years` later begins; a window is kept when that month is no later than `last`'s month."""
    s = pd.Series(index, index)
    firsts = s.groupby(index.to_period("M")).first()
    out = []
    for month, start in firsts.items():
        stop = month + 12 * years
        if stop > pd.Period(last, "M"):
            break
        out.append((start, s[s < stop.start_time].iloc[-1]))
    return out


def quantiles(x) -> dict:
    q = np.quantile(np.asarray(x, float), [0.05, 0.25, 0.5, 0.75, 0.95])
    return {k: float(v) for k, v in zip(("p5", "p25", "p50", "p75", "p95"), q)}


def choose(rows: dict[str, dict], current: str, th: dict) -> dict:
    """The choice rule: admissible = max DD on LONG and REAL no deeper than the current rule's minus `dd_slack`; the best
    admissible by LONG CAGR wins only with P(above the current rule) >= `p_min`, else the current rule stays."""
    cur = rows[current]
    adm = [k for k, r in rows.items() if r["long_dd"] >= cur["long_dd"] - th["dd_slack"] - 1e-12
           and r["real_dd"] >= cur["real_dd"] - th["dd_slack"] - 1e-12]
    best = max(adm, key=lambda k: rows[k]["long_cagr"])
    wins = best != current and rows[best]["p_vs_current"] >= th["p_min"]
    return {"admissible": adm, "best": best, "winner": best if wins else current, "kept_current": not wins}
