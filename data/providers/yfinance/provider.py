"""Yahoo Finance through the `yfinance` package (install with `uv sync --extra sync`). Keyless.

Daily bars, `bar_1d`. When the raw download exists (`auto_adjust=False`), o/h/l/c are as traded and `adj_c`,
`div`, `split` come with them. Copies saved already adjusted (`auto_adjust=True`) or close-only carry adjusted
prices in o/h/l/c and the same close in `adj_c`. Readers wanting total return read `adj_c`.

Yield indexes `^IRX`, `^TNX`, `^TYX` (13-week, 10- and 30-year Treasury) are in % a year, as Yahoo quotes them.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import agreement

name = "yfinance"
CMT = {"cmt_3m": "^IRX", "cmt_10y": "^TNX", "cmt_30y": "^TYX"}
COLUMNS = ["o", "h", "l", "c", "v", "adj_c", "div", "split"]


def datasets() -> list[str]:
    return ["bar_1d"]


def asset_class(symbol: str) -> str:
    if symbol.startswith("^") or symbol in ("DX-Y.NYB",):
        return "index"
    if symbol.endswith(".SA"):
        return "br-equity"
    if symbol.endswith(".L"):
        return "uk-etf"
    if symbol.endswith("-USD"):
        return "crypto"
    return "us-equity"


def _frame(df: pd.DataFrame, adjusted: bool) -> pd.DataFrame:
    """Normalizes column names to the bar_1d schema; an adjusted copy gets `adj_c = c`."""
    if df.shape[1] == 1:                                    # close-only copies name the column after the ticker
        df = df.set_axis(["close"], axis=1)
    df = df.rename(columns=lambda c: str(c).strip().lower().replace(" ", "_"))
    df = df.rename(columns={"open": "o", "high": "h", "low": "l", "close": "c", "volume": "v", "adj_close": "adj_c",
                            "dividends": "div", "stock_splits": "split"})
    if adjusted:
        df["adj_c"] = df["c"]
    df.index = pd.DatetimeIndex(pd.to_datetime(df.index, utc=True).tz_localize(None).normalize(), name="d")
    return df[[c for c in COLUMNS if c in df.columns]].astype(float).dropna(subset=["c"]).sort_index()


def _csv(path: Path, adjusted: bool) -> pd.DataFrame:
    return _frame(pd.read_csv(path, index_col=0), adjusted)


def candidates(root: Path) -> dict[str, list[tuple[str, pd.DataFrame]]]:
    """Every on-disk copy per ticker: (label, frame). Raw copies are labelled `raw`."""
    out: dict[str, list] = {}
    tbt = root / "tactical-backtester/data"
    for p in sorted((tbt / "raw").glob("*.csv")):
        out.setdefault(p.stem, []).append(("raw", _csv(p, adjusted=False)))
    for p in sorted((tbt / "proxy").glob("*.csv")):
        if not p.stem.startswith("FRED_"):
            out.setdefault(p.stem, []).append((f"tbt/proxy/{p.name}", _csv(p, adjusted=True)))
    for p in sorted((tbt / "bcb").glob("yf_*.csv")):
        sym = p.stem.removeprefix("yf_") + ".SA"
        out.setdefault(sym, []).append((f"tbt/bcb/{p.name}", _csv(p, adjusted=True)))
    cache = root / "quantlab/data/cache"
    for p in sorted(cache.glob("*__1d__*.parquet")):
        sym = p.name.split("__")[0]
        sym = "^" + sym[1:] if sym.startswith("_") else sym
        out.setdefault(sym, []).append((f"cache/{p.name}", _frame(pd.read_parquet(p), adjusted=True)))
    for p in sorted((cache / "yfinance").glob("*.csv")):
        out.setdefault(p.stem, []).append((f"cache/yfinance/{p.name}", _csv(p, adjusted=True)))
    for p in sorted((cache / "yfinance").glob("*/1d.parquet")):
        out.setdefault(p.parent.name, []).append((f"cache/yfinance/{p.parent.name}", _frame(pd.read_parquet(p), True)))
    for p in sorted((cache / "live").glob("*.parquet")):
        out.setdefault(p.stem, []).append((f"cache/live/{p.name}", _frame(pd.read_parquet(p), adjusted=True)))
    for p in sorted((root / "quantlab/data/factors/external/yields").glob("cmt_*.parquet")):
        sym = CMT[p.stem]
        out.setdefault(sym, []).append((f"yields/{p.name}", _frame(pd.read_parquet(p) * 100, adjusted=True)))
    return out


def merge(copies: list[tuple[str, pd.DataFrame]], log: list[str], sym: str) -> pd.DataFrame:
    """The raw copy when there is one; else the newest, longest adjusted copy, extended back by copies that agree
    on ≥ 99% of shared closes (within 1e-6). Adjusted copies of a raw download are dropped: same data."""
    raw = [f for label, f in copies if label == "raw"]
    if raw:
        dropped = [label for label, _ in copies if label != "raw"]
        if dropped:
            log.append(f"yfinance:{sym}: raw download kept; adjusted copies not imported: {', '.join(dropped)}")
        return raw[0]
    copies = sorted(copies, key=lambda x: (x[1].index[-1], len(x[1])), reverse=True)
    base = copies[0][1]
    for label, other in copies[1:]:
        shared, equal = agreement(base["c"], other["c"], tol=1e-6)
        earlier = other[other.index < base.index[0]]
        if shared and equal >= 0.99:
            if len(earlier):
                base = pd.concat([earlier, base])
                log.append(f"yfinance:{sym}: {label} extends back {len(earlier)} rows")
        else:
            log.append(f"yfinance:{sym}: {label} dropped (agrees on {equal:.1%} of {shared} shared closes)")
    return base


def import_local(root: Path, con) -> dict[str, int]:
    log: list[str] = []
    n = 0
    for sym, copies in sorted(candidates(root).items()):
        copies = [(label, f) for label, f in copies if len(f)]
        if copies:
            n += store.put_bars(con, name, sym, asset_class(sym), "1d", merge(copies, log, sym).reset_index())
    print("\n".join(log))
    return {"bar_1d": n}


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Full raw history (`auto_adjust=False`, with dividends and splits) of `symbols` (default: every stored one)."""
    import yfinance as yf
    symbols = symbols or [r[0] for r in con.execute("select symbol from instrument where provider = ?", [name]).fetchall()]
    n = 0
    for sym in symbols:
        hist = yf.Ticker(sym).history(period="max", auto_adjust=False, actions=True)
        if hist.empty:
            print(f"yfinance {sym}: no data")
            continue
        frame = _frame(hist, adjusted=False)
        if since:
            frame = frame[frame.index >= pd.Timestamp(since)]
        n += store.put_bars(con, name, sym, asset_class(sym), "1d", frame.reset_index())
    return {"bar_1d": n}
