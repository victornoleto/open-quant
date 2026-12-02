"""Point-in-time S&P 500 constituents from the public GitHub repository fja05680/sp500 (`membership`, index
`SPX`). Each row is one stint of a ticker in the index; `end_d` is empty while it is still a member. Built from
the repository's dated snapshots ("Historical Components & Changes"), so a ticker that left and came back has two
stints. Keyless. `store.members("SPX", date)` lists the index on a date.
"""

from __future__ import annotations

import io
import json
import re
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import http_get

name = "sp500_membership"
API_URL = "https://api.github.com/repos/fja05680/sp500/contents"


def datasets() -> list[str]:
    return ["membership/SPX"]


def stints(snapshots: pd.DataFrame) -> pd.DataFrame:
    """(`date`, `tickers` comma-joined) snapshots, each valid until the next one → (symbol, start_d, end_d)."""
    snaps = snapshots.assign(date=pd.to_datetime(snapshots["date"])).sort_values("date").reset_index(drop=True)
    dates = list(snaps["date"])
    present: dict[str, list[int]] = {}
    for i, tickers in enumerate(snaps["tickers"].fillna("")):
        for t in {t.strip() for t in tickers.split(",") if t.strip()}:
            present.setdefault(t, []).append(i)
    rows = []
    for t, idx in present.items():
        idx.sort()
        start = prev = idx[0]
        for i in idx[1:] + [None]:
            if i is not None and i == prev + 1:
                prev = i
                continue
            end = None if prev == len(dates) - 1 else dates[prev + 1] - pd.Timedelta(days=1)
            rows.append((t, dates[start].date(), None if end is None else end.date()))
            if i is not None:
                start = prev = i
    return pd.DataFrame(rows, columns=["symbol", "start_d", "end_d"]).sort_values(["symbol", "start_d"])


def import_local(root: Path, con) -> dict[str, int]:
    snaps = pd.read_csv(root / "quantlab/data/us/sp500/sp500_historical_members.csv")
    return {"membership/SPX": store.put_membership(con, name, "SPX", stints(snaps))}


def _key(entry: dict) -> tuple:
    """A dated file ("...Changes(MM-DD-YYYY).csv") wins by date; among undated ones, "(Updated)" wins."""
    m = re.search(r"\((\d{2})-(\d{2})-(\d{4})\)", entry["name"])
    if m:
        return int(m[3]), int(m[1]), int(m[2]), 1, entry["name"]
    return 0, 0, 0, int("Updated" in entry["name"]), entry["name"]


def sync(con, since=None, symbols=None) -> dict[str, int]:
    entries = json.loads(http_get(API_URL, headers={"Accept": "application/vnd.github+json"}))
    files = [e for e in entries if e["name"].startswith("S&P 500 Historical Components & Changes")
             and e["name"].endswith(".csv") and e.get("download_url")]
    snaps = pd.read_csv(io.BytesIO(http_get(max(files, key=_key)["download_url"])))
    return {"membership/SPX": store.put_membership(con, name, "SPX", stints(snaps))}
