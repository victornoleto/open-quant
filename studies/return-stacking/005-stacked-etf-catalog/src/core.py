"""Study return-stacking/005 (stacked ETF catalog): pure rules, no database.

`load_catalog` validates the issuer facts in catalog.yaml; `since_launch_stats` and `parity_check` are the statistics of the
run; `regression_body` builds the request for `oq_tools.factors.factor_regression.run`. Everything that reads the store is in run.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
CATALOG = STUDY / "catalog.yaml"
OVERRIDES = {k: str(v) for k, v in META["stats"]["start_overrides"].items()}
CUTOFF = str(META["last_session"])
STATUSES = ("listed", "watchlist", "ucits", "closed", "filed", "excluded", "new")
NO_FACTS = ("closed",)  # a closed fund leaves the list with no due diligence: it needs no issuer or stack
REQUIRED = ("ticker", "section", "status", "read_on")
FACT_FIELDS = ("issuer", "stack")
MAX_AGE_DAYS = 30  # Rule 6: due diligence read less than a month before the as-of date
TRADING_DAYS = 252


def load_catalog(path: Path = CATALOG, as_of: str | None = None) -> list[dict]:
    """The rows of catalog.yaml, validated. Raises `ValueError` naming the ticker and the field."""
    as_of = pd.Timestamp(as_of or META["as_of"])
    rows = yaml.safe_load(Path(path).read_text())
    seen: set[str] = set()
    for row in rows:
        t = row.get("ticker") or "?"
        for field in REQUIRED + (() if row.get("status") in NO_FACTS else FACT_FIELDS):
            if not row.get(field):
                raise ValueError(f"{path}: {t}: field '{field}' is missing")
        if row["status"] not in STATUSES:
            raise ValueError(f"{path}: {t}: status '{row['status']}' is not one of {', '.join(STATUSES)}")
        if not row.get("source"):
            raise ValueError(f"{path}: {t}: source is empty (name the page that was read)")
        if (as_of - pd.Timestamp(row["read_on"])).days > MAX_AGE_DAYS:
            raise ValueError(f"{path}: {t}: read_on {row['read_on']} is more than {MAX_AGE_DAYS} days before as_of {as_of.date()}")
        if t in seen:
            raise ValueError(f"{path}: duplicate ticker {t}")
        seen.add(t)
    return rows


def launch_start(ticker: str, inception: str, first_bar: pd.Timestamp, overrides: dict[str, str]) -> str:
    """First day of a fund's statistics: the issuer's launch date, the first store bar or the override, whichever is latest."""
    return str(max(pd.Timestamp(inception), pd.Timestamp(first_bar), pd.Timestamp(overrides.get(ticker, "1900-01-01"))).date())


def eligible(first_bar: str | pd.Timestamp, cutoff: str) -> bool:
    """More than two years of history up to the cut-off: the leg regression needs them."""
    return pd.Timestamp(first_bar) <= pd.Timestamp(cutoff) - pd.DateOffset(years=2)


def _drawdown(px: pd.Series) -> float:
    return float((px / px.cummax() - 1).min() * 100)


def since_launch_stats(px_fund: pd.Series, px_spy: pd.Series, start: str) -> dict:
    """Return, volatility, drawdown and correlation with SPY on the common bars from `start`.

    The CAGR is null below 252 sessions (it would annualise a few weeks); a fund with under 60 sessions is `short`.
    """
    both = pd.concat({"fund": px_fund, "spy": px_spy}, axis=1).dropna().loc[start:]
    if len(both) < 2:
        raise ValueError(f"fewer than 2 common bars with SPY from {start}: the fund has no history to measure")
    r = both.pct_change().dropna()
    sessions = len(r)
    years = (both.index[-1] - both.index[0]).days / 365.25
    total = both.iloc[-1] / both.iloc[0] - 1
    weekly = both.resample("W-FRI").last().pct_change().dropna()
    return {
        "start": str(both.index[0].date()), "end": str(both.index[-1].date()), "sessions": sessions, "short": sessions < 60,
        "total_return": float(total["fund"] * 100),
        "cagr": float(((1 + total["fund"]) ** (1 / years) - 1) * 100) if sessions >= TRADING_DAYS else None,
        "volatility": float(r["fund"].std() * np.sqrt(TRADING_DAYS) * 100),
        "max_drawdown": _drawdown(both["fund"]),
        "corr_spy_daily": float(r["fund"].corr(r["spy"])),
        "corr_spy_weekly": float(weekly["fund"].corr(weekly["spy"])) if len(weekly) > 2 else None,
    }


def regression_body(fund: str, legs: list[str], freq: str, start: str | None, end: str) -> dict:
    """Request for `factor_regression.run`: the fund's excess return on its legs' excess returns, T-bills (CASHX) as the risk-free rate."""
    body = {"frequency": freq, "rf_source": "TBILL", "end_date": end, "portfolio": {"allocation": {fund: 100}},
            "custom_factors": [{"name": leg, "base_ticker": leg, "mode": "MINUS_RF"} for leg in legs]}
    if start:
        body["start_date"] = start
    return body


def parity_check(store_value: float, post_value: float, tol: float) -> dict:
    """One parity cell: this study's number against the one the comment gave, within `tol` percentage points."""
    diff = store_value - post_value
    return {"store": store_value, "post": post_value, "diff": diff, "within": abs(diff) <= tol}
