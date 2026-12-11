"""Study trend-sleeve/013: the market inputs (`World`): the legs of the books by the name their weights use, the QQQ, the overnight gap and the opens of the RSI/volatility rule.

Everything is read through `oq_data.store` and `oq_tools.core.backtest.load_prices`; the earlier studies' code (the ruler, the fund frame of portfolio/000) is loaded from its files by `earlier()`,
never copied and never edited. Nothing here writes to the database.
"""

from __future__ import annotations

import importlib.util
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules as R  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402

STUDY = R.STUDY
STUDIES = STUDY.parents[1]
META = R.meta() if R.META_PATH.exists() else {}

CHAINS = {
    "GOLD": "GLD?FROM=2004-11-18&PRIOR=(GLDSIM?E=0.4)",
    "UGL": "UGL?FROM=2008-12-03&PRIOR=(GLDSIM?L=2&E=0.95)",
    "KMLM": "KMLM?FROM=2020-12-02&PRIOR=(KMLMSIM?E=0.9)",
    "SQQQ": "SQQQ?FROM=2010-02-11&PRIOR=(QQQSIM?L=-3&E=0.95)",
    "AVUV": "AVUV?FROM=2019-09-26&PRIOR=(DFSVX?FROM=1993-03-01&PRIOR=(VBRSIM?E=0.25))",
    "AVDV": "AVDV?FROM=2019-09-26&PRIOR=(DISVX?FROM=1995-01-03&PRIOR=(VXUSSIM?E=0.36))",
}
SIM = ["SPYSIM", "QQQSIM", "TQQQSIM", "UPROSIM", "CASHX", "IEFSIM", "KMLMSIM", "DBMFSIM", "GLDSIM", "VBRSIM", "VXUSSIM", "GDE", "GDESIM", "DFSVX", "DISVX"]
LETF = {"TQQQ": 3.0, "SQQQ": -3.0}
BOOKS = ("GPA", "GPU", "R4", "RSI")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def earlier():
    """Study trend-sleeve/007's core (it loads trend-sleeve/006, /005, /004, /003, /001 and portfolio/000's code): the chain the swap rule's ruler is built from."""
    return _load("core_007", STUDIES / "trend-sleeve/007-tqqq-dipbuy-shield" / "src" / "core.py")


def extra_tickers() -> list[str]:
    out: list[str] = []
    for m in ("trend-sleeve/004-sleeve-signal-upgrades", "trend-sleeve/005-aroon-vs-sma200", "trend-sleeve/007-tqqq-dipbuy-shield"):
        out += yaml.safe_load((STUDIES / m / "meta.yaml").read_text())["datasets"]["tickers"]
    return out


def chain(px: pd.DataFrame, ticker: str) -> pd.Series:
    """A spliced ticker (`FUND?FROM=launch&PRIOR=(proxy)`): the store leaves the launch day itself empty (the fund has no return on its first session and the proxy stops the day before), so
    that single gap is carried forward, a zero return on the launch day."""
    s = px[ticker].dropna()
    return px[ticker].loc[s.index[0]:].ffill(limit=1).dropna()


def book_columns() -> dict[str, str]:
    """Every book column of every rule -> the leg whose price it carries."""
    out: dict[str, str] = {}
    for label, cols in (("GPA", R.GPA_COLS), ("GPU", R.GPA_COLS), ("R4", R.TAC), ("RSI", R.TAC)):
        for c in cols:
            out[f"{label}:{c}"] = R.leg_of(f"{label}:{c}")
    return out


class World:
    """The legs (total-return levels, by name), the QQQ and its overnight gap, on the sessions of SPYSIM up to the study's end."""

    def __init__(self):
        self.C22 = earlier().load_022()
        tickers = list(dict.fromkeys([*SIM, *CHAINS.values(), *extra_tickers()]))
        px = load_prices(tickers)
        self.px = px
        lv = self.C22.leg_levels(px)
        legs: dict[str, pd.Series] = {k: lv[k].dropna() for k in ("SPY", "QQQ", "UPRO", "TQQQ", "IEF")}
        for k, t in CHAINS.items():
            legs[k] = chain(px, t)
        self.chains = {k: legs[k] for k in CHAINS}
        self.cash = px["CASHX"].dropna()
        self.legs = legs
        self.qqq = px["QQQSIM"].dropna()                       # the signals read the whole history (the warm-up before any window)
        self.spy = px["SPYSIM"].dropna()
        self.end = str(min(s.index[-1] for k, s in legs.items() if k in ("TQQQ", "UPRO", "IEF", *CHAINS)).date())
        self.cal = self.spy.index[self.spy.index <= pd.Timestamp(self.end)]
        bars = store.bars("QQQ", provider="yfinance")
        self.gap = (bars["o"] / bars["c"].shift() - 1).dropna()  # raw open over the previous raw close, from 1999-03-11
        self.open_from = str(bars.index[0].date())

    def legs_frame(self) -> dict[str, pd.Series]:
        """The legs plus every book column (a book column carries its leg's price, so a book keeps its own average cost in the simulator)."""
        out = dict(self.legs)
        for col, leg in book_columns().items():
            out[col] = self.legs[leg]
        return out

    def opens(self, closes: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
        """The opens of the sessions of `closes`: the previous close x (1 + L x the QQQ's overnight gap) for the 3x and -3x funds, the previous close for the rest (the legacy's `bars`).
        The first session opens at its own close. Real opens of the QQQ exist from `open_from` only."""
        prev = closes.shift().fillna(closes.iloc[:1].reindex(closes.index).ffill())
        prev.iloc[0] = closes.iloc[0]
        g = self.gap.reindex(closes.index).fillna(0.0)
        out = prev.copy()
        for c in columns:
            L = LETF.get(c, 0.0)
            if L:
                out[c] = prev[c] * (1.0 + L * g)
        return out

    def cut(self, t) -> "World":
        """The same world with every input cut at `t` (the look-ahead check rebuilds the books on it)."""
        import copy
        t = pd.Timestamp(t)
        c = copy.copy(self)
        c.legs = {k: v.loc[:t] for k, v in self.legs.items()}
        c.qqq, c.spy, c.cal = self.qqq.loc[:t], self.spy.loc[:t], self.cal[self.cal <= t]
        return c

