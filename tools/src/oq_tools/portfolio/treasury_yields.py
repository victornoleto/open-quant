"""Treasury Yield Explorer: US Treasury yields in % a year, by source.

Response: `{"dates": [YYYY-MM-DD...], "series": [{"code", "maturity_months", "values": [float|None...]}]}`. There is
no date filter: the whole available series is returned. Rules:


- `original`: the 11 FRED DGS* series (kind `rate`) on the union calendar of the dates where any has a value. Four
  gap rules fill missing stretches (below); a 1-day hole stays `None`.
- `historical`: T3M (3m), T10Y (10y), LTGOVTBD (20y). Calendar = CASHX sessions ∪ LTGOVTBD dates (1st of
  each month). T3M and T10Y stay `None` on the LTGOVTBD-only dates.
- `extended`: DGS*EXT from 1 to 30 years. From 1962-01-02 on it is the `original` of the same maturity; before that
  it is a reconstruction read from the market database (kind `yield`).
- `curve(day)`: the day's curve (original when it exists, otherwise extended; a weekend/holiday shows
  the previous available date).
"""

from __future__ import annotations

import bisect
from functools import cache

import numpy as np
import pandas as pd

from oq_data import store
from oq_tools.core.market import load_fred, load_indicator
from oq_tools.core import tickers
from oq_tools.core.validate import checked

SOURCES = ("original", "extended", "historical")

ORIGINAL = [("DGS1MO", 1), ("DGS3MO", 3), ("DGS6MO", 6), ("DGS1", 12), ("DGS2", 24), ("DGS3", 36), ("DGS5", 60),
            ("DGS7", 84), ("DGS10", 120), ("DGS20", 240), ("DGS30", 360)]
EXTENDED = [(f"{c}EXT", m) for c, m in ORIGINAL if m >= 12]
HISTORICAL = [("T3M", 3), ("T10Y", 120), ("LTGOVTBD", 240)]
LAYOUT = {"original": ORIGINAL, "extended": EXTENDED, "historical": HISTORICAL}

# Start of the "real" FRED series (DGS*): before it, extended comes from the market database.
FRED_START = pd.Timestamp("1962-01-02")
DTB3_START = pd.Timestamp("1954-01-04")


@cache
def original() -> pd.DataFrame:
    fred = pd.DataFrame({c: load_fred(c) for c, _ in ORIGINAL})
    df = fred.copy()
    # DGS2 before 1976-06-01 = (DGS1 + DGS3)/2.
    m = df.index < "1976-06-01"
    df.loc[m, "DGS2"] = (df.loc[m, "DGS1"] + df.loc[m, "DGS3"]) / 2
    # DGS7 before 1969-07-01 = (DGS5 + DGS10)/2.
    m = df.index < "1969-07-01"
    df.loc[m, "DGS7"] = (df.loc[m, "DGS5"] + df.loc[m, "DGS10"]) / 2
    # DGS30 before 1977-02-15 = DGS20 + 0.08.
    m = df.index < "1977-02-15"
    df.loc[m, "DGS30"] = df.loc[m, "DGS20"] + 0.08
    # DGS20 in the FRED gap (1987-01-02 to 1993-09-30) = DGS30 + spread (DGS20 − DGS30) linearly interpolated
    # between the edges of the gap.
    spread = (fred["DGS20"] - fred["DGS30"]).interpolate(method="index", limit_area="inside")
    m = (df.index >= "1987-01-02") & (df.index <= "1993-09-30") & df["DGS20"].isna()
    df.loc[m, "DGS20"] = fred.loc[m, "DGS30"] + spread[m]
    # Before the start of each series (DGS1MO < 2001-07-31; 3MO and 6MO < 1981-09-01) it stays None: no rule.
    return df


@cache
def historical() -> pd.DataFrame:
    cash = tickers.series("CASHX")
    ltg = load_fred("LTGOVTBD")
    idx = cash.index.union(ltg.index)
    # T3M: DTB3 from 1954-01-04 (ffill if CASHX has a session without DTB3). Before that there is no public source:
    # daily CASHX return × 252 × 100 (residue ≤ 2.3e-3: 3-decimal data × 25200). The 1st day has no return and
    # repeats the next day's (bfill).
    dtb3 = load_fred("DTB3").reindex(cash.index).ffill()
    proxy = (cash.pct_change() * 252 * 100).bfill()
    t3m = pd.Series(np.where(cash.index >= DTB3_START, dtb3, proxy), index=cash.index)
    # T10Y: DGS10 since 1962-01-02; before that, interpolated monthly Shiller yields (indicator `T10Y` of the
    # market database).
    t10 = load_indicator("T10Y")
    dgs10 = load_fred("DGS10").reindex(cash.index).ffill()
    t10y = pd.Series(np.where(cash.index >= FRED_START, dgs10, t10.reindex(cash.index)), index=cash.index)
    return pd.DataFrame({"T3M": t3m.reindex(idx), "T10Y": t10y.reindex(idx), "LTGOVTBD": ltg.reindex(idx)})


@cache
def extended() -> pd.DataFrame:
    orig = original()
    ren = {c: f"{c}EXT" for c, m in ORIGINAL if m >= 12}
    post = orig[list(ren)].rename(columns=ren)
    # Before 1962-01-02: a reconstruction (month-end curves, Treasury Bulletin, Fed baskets; interpolation)
    # without a reproducible public source: read from the market database.
    gold = pd.DataFrame({code: store.read("yield", code) for code, _ in EXTENDED})
    pre = gold[gold.index < FRED_START]
    return pd.concat([pre, post]).sort_index()


@checked
def run(body: dict) -> dict:
    source = body.get("source")
    if source not in SOURCES:
        raise ValueError(f"invalid source: {source!r} (use {', '.join(SOURCES)})")
    df = {"original": original, "extended": extended, "historical": historical}[source]()
    series = [{"code": c, "maturity_months": m, "values": [None if pd.isna(v) else float(v) for v in df[c]]}
              for c, m in LAYOUT[source]]
    return {"dates": [d.strftime("%Y-%m-%d") for d in df.index], "series": series}


def label(months: int) -> str:
    """Maturity label."""
    return f"{months}M" if months < 12 or months % 12 else f"{months // 12}Y"


def curve(day: str) -> list[dict]:
    """The day's curve: per maturity, the original value when it exists, otherwise the extended one;
    a `day` without a session uses the previous available date. With no source, `value` and `code` are None."""
    orig, ext = original(), extended()
    dates = orig.index.union(ext.index)
    i = bisect.bisect_right(list(dates), pd.Timestamp(day)) - 1
    if i < 0:
        raise ValueError(f"no date up to {day}")
    d = dates[i]
    out = []
    for m in sorted({m for _, m in ORIGINAL} | {m for _, m in EXTENDED}):
        value = code = None
        for frame, layout in ((orig, ORIGINAL), (ext, EXTENDED)):
            c = next((c for c, mm in layout if mm == m), None)
            if c and d in frame.index and not pd.isna(frame.at[d, c]):
                value, code = float(frame.at[d, c]), c
                break
        out.append({"months": m, "label": label(m), "value": value, "code": code})
    return out
