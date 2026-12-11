"""Study trend-sleeve/012: the market inputs (`World`) and the target weights of the 65 rules on the sessions of SPYSIM.

Everything is read through `oq_data.store` and `oq_tools.core.backtest.load_prices`; the earlier studies' code (the ruler, the fund frame of portfolio/000) is loaded
from its files by `earlier()`, never copied and never edited. Nothing here writes to the database.
"""

from __future__ import annotations

import copy
import importlib.util
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules as R  # noqa: E402
import scripts as S  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402

STUDY = R.STUDY
STUDIES = STUDY.parents[1]
META = R.meta() if R.META_PATH.exists() else {}
CAA_START = "2005-01-03"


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


# the chimeric asset allocation's legs: the real fund from its launch, the proxy of the legacy before it (ticker syntax of oq_tools.core.tickers)
CAA_CHAINS = {
    "UPRO": "UPRO?FROM=2009-06-25&PRIOR=(SPY?L=3)", "TQQQ": "TQQQ?FROM=2010-02-11&PRIOR=(QQQ?L=3)", "EURL": "EURL?FROM=2014-01-22&PRIOR=(VGK?L=3)",
    "EDC": "EDC?FROM=2008-12-30&PRIOR=(EEM?L=3)", "TNA": "TNA?FROM=2008-11-19&PRIOR=(IWM?L=3)", "ERX": "ERX?FROM=2008-11-19&PRIOR=(XLE?L=3)",
    "DIG": "DIG?FROM=2007-02-01&PRIOR=(XLE?L=2)", "UGL": "UGL?FROM=2008-12-03&PRIOR=(GLD?L=2)", "TMF": "TMF?FROM=2009-04-16&PRIOR=(TLT?L=3)",
    "EDV": "EDV?FROM=2008-01-29&PRIOR=ZROZSIM", "PDBC": "PDBC?FROM=2014-11-07&PRIOR=DBC", "BIL": "BIL?FROM=2007-05-30&PRIOR=CASHX",
    "SGOV": "SGOV?FROM=2020-06-01&PRIOR=(BIL?FROM=2007-05-30&PRIOR=CASHX)",
}
CAA_PLAIN = ["DBC", "IEF", "TIP", "SPY", "QQQ", "VGK", "EEM", "IWM", "XLE", "GLD", "TLT"]
EFOX = "EFO?FROM=2009-06-04&PRIOR=(EFA?L=2&FB=(VXUSSIM?L=2))"
VWO = "VWO?FROM=2005-03-10&PRIOR=EEM"
SIM = ["SPYSIM", "QQQSIM", "TQQQSIM", "UPROSIM", "QLDSIM", "CASHX", "EFFRX", "BTALSIM", "TLTSIM", "VXUSSIM", "IEFSIM", "ZROZSIM", "VBMFX"]
TICKERS = list(dict.fromkeys([*SIM, *CAA_CHAINS.values(), *CAA_PLAIN, EFOX, VWO, *extra_tickers()]))


def pad(w: pd.DataFrame, index: pd.DatetimeIndex, fill: str) -> pd.DataFrame:
    """`w` on `index`: the sessions before it starts hold 100% of `fill`."""
    out = w.reindex(index)
    missing = out.isna().all(axis=1)
    out = out.fillna(0.0)
    if fill not in out:
        out[fill] = 0.0
    out.loc[missing, fill] = 1.0
    return out


def chain(px: pd.DataFrame, ticker: str) -> pd.Series:
    """A spliced ticker (`FUND?FROM=launch&PRIOR=(proxy)`): the store leaves the launch day itself empty (the fund has no return on its first session and the proxy stops the day
    before), so that single gap is carried forward, a zero return on the launch day."""
    s = px[ticker].dropna()
    full = px[ticker].loc[s.index[0]:].ffill(limit=1)
    return full.dropna()


class World:
    """The legs (total-return levels), the index OHLCV, the macro series and the target weights of every rule on the sessions of SPYSIM."""

    def __init__(self):
        e = earlier()
        self.C22 = e.load_022()
        px = load_prices(TICKERS)
        self.px = px
        self.cal = px["SPYSIM"].dropna().index
        self.levels = self.C22.leg_levels(px)
        self.end = str(self.levels[list(self.C22.LEGS)].dropna().index[-1].date())
        spy, qqq = px["SPYSIM"].dropna(), px["QQQSIM"].dropna()
        self.spy, self.qqq, self.tqqq = spy, qqq, px["TQQQSIM"].dropna()
        # the legs the rules hold, by the name their weights use
        lv = self.levels
        self.legs: dict[str, pd.Series] = {"UPRO": lv["UPRO"], "TQQQ": lv["TQQQ"], "QLD": lv["QLD"], "IEF": lv["IEF"], "SPY": lv["SPY"], "QQQ": lv["QQQ"], "ZROZ": lv["ZROZ"],
                                           "BTAL": px["BTALSIM"].dropna(), "TLT": px["TLTSIM"].dropna(), "EFOX": chain(px, EFOX)}
        for k, t in CAA_CHAINS.items():
            self.legs[f"CAA:{k}"] = chain(px, t)
        for k in CAA_PLAIN:
            self.legs[f"CAA:{k}"] = px[k].dropna()
        self.cash = px["CASHX"].dropna()
        # macro and indicator series
        ind = lambda name: store.read("indicator", name).dropna()   # noqa: E731
        self.vix, self.vix3m, self.baa = ind("VIXCLS"), ind("VIX3M"), ind("BAA10Y")
        self.hy_oas, self.nfci = ind("BAMLH0A0HYM2"), ind("NFCI")
        self.dgs30, self.dgs20 = store.read("rate", "DGS30").dropna(), store.read("rate", "DGS20").dropna()
        # OHLCV of the indices (the S&P 500 from 1960, as the legacy; the Nasdaq-100 reads the volume of QQQ)
        self.ohlcv = {}
        for u, sym in (("SPX", "^GSPC"), ("NDX", "^NDX")):
            b = store.bars(sym, provider="yfinance").rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})[["open", "high", "low", "close", "volume"]]
            b = b.dropna(subset=["close"]).loc["1960-01-01":]
            if u == "NDX":
                b["volume"] = store.bars("QQQ", provider="yfinance")["v"].reindex(b.index)
            self.ohlcv[u] = b
        self.weights: dict[str, pd.DataFrame] = {}
        self.off: dict[str, str] = {}

    # ---- the rules ----

    def fs4_signal_frame(self, spread: pd.Series | None = None) -> pd.DataFrame:
        return R.fs4_signals(self.spy, self.vix, self.vix3m, self.baa if spread is None else spread, self.dgs30, self.dgs20)

    def caa_panel(self, universe: str) -> pd.DataFrame:
        u = R.CAA_UNIVERSES[universe]
        cols = list(dict.fromkeys(u["off"] + u["def"] + ["TIP"]))
        return pd.DataFrame({c: self.legs[f"CAA:{c}"] for c in cols}).loc[CAA_START:]

    def cut(self, t) -> "World":
        """The same world with every input cut at `t` (the closes up to and including it): the look-ahead check rebuilds the rules on it."""
        t = pd.Timestamp(t)
        c = copy.copy(self)
        c.cal = self.cal[self.cal <= t]
        for a in ("spy", "qqq", "tqqq", "cash", "vix", "vix3m", "baa", "hy_oas", "nfci", "dgs30", "dgs20"):
            setattr(c, a, getattr(self, a).loc[:t])
        c.px, c.levels = self.px.loc[:t], self.levels.loc[:t]
        c.legs = {k: v.loc[:t] for k, v in self.legs.items()}
        c.ohlcv = {k: v.loc[:t] for k, v in self.ohlcv.items()}
        c.weights, c.off = {}, {}
        return c

    def build(self, only: set[str] | None = None) -> dict[str, pd.DataFrame]:
        """The target weights of the 65 rules (of `only`, when given), decided at the close of each session of SPYSIM."""
        idx, W = self.cal, {}

        def want(*names: str) -> bool:
            return only is None or any(n in only for n in names)

        if want("CARLSON"):
            W["CARLSON"] = R.carlson(self.px["BTALSIM"], self.cash, idx)
        if want("CARLSON_EFFRX"):
            W["CARLSON_EFFRX"] = R.carlson(self.px["BTALSIM"], self.px["EFFRX"].dropna(), idx)
        if want("CARLSON_ZERO"):
            W["CARLSON_ZERO"] = R.carlson(self.px["BTALSIM"], None, idx)
        if want(*R.FS4_VARIANTS):
            sig = self.fs4_signal_frame()
            for v in R.FS4_VARIANTS:
                if want(v):
                    W[v] = R.four_signal(sig, v)
        for var in R.CAA_VARIANTS:
            name = "CAA_STD" if var == "STD" else f"CAA_{var}"
            if want(name):
                uni = "UNLEV" if var == "UNLEV" else "LISTED"
                W[name] = R.caa(self.caa_panel(uni), idx, universe=uni, variant="STD" if var == "UNLEV" else var)
        if want("CAA_AUTHOR_STD"):
            W["CAA_AUTHOR_STD"] = R.caa(self.caa_panel("AUTHOR"), idx, universe="AUTHOR", variant="STD")
        qi = self.qqq.index
        for r in R.GITHUB_RULES:
            if want(r):
                w = R.github(r, qqq=self.qqq, tqqq=self.tqqq.reindex(qi), spy=self.spy.reindex(qi), nfci=self.nfci, vix=self.vix)
                W[r] = pad(w, idx, "SPY" if r == "BOLL" else "CASH")        # before the Nasdaq series starts the rule holds its pre-signal asset
        for u in S.TV_UNIVERSES:
            if want(*[f"{u}_{r}" for r in S.TV_RULES]):
                df = self.ohlcv[u]
                outputs = S.indicator_outputs(df, self.legs["IEF"])
                base = S.tv_base(self.spy if u == "SPX" else self.qqq).reindex(idx).fillna(False)
                for name, st in S.tv_states(u, outputs, base, idx).items():
                    if want(name):
                        W[name] = S.tv_weights(u, st)
        exus = self.px["VXUSSIM"].dropna()
        if want("GEM_LETF"):
            W["GEM_LETF"] = R.taa("GEM_LETF", spy=self.spy, index=idx, vxus=exus, cash=self.cash, efox=self.legs["EFOX"])
        if want("DAA_CANARY"):
            W["DAA_CANARY"] = R.taa("DAA_CANARY", spy=self.spy, index=idx, vwo=chain(self.px, VWO), bnd=self.px["VBMFX"].dropna())
        for r in ("EWMAC3", "CARVER_VT", "CARVER_VA"):
            if want(r):
                W[r] = R.taa(r, spy=self.spy, index=idx)
        # names and tidy-up: CAA legs carry a prefix, every frame lives on the calendar, rows sum to 1
        for k, w in list(W.items()):
            if k.startswith("CAA_"):
                w = w.rename(columns={c: f"CAA:{c}" for c in w.columns if c != "CASH"})
            w = w.reindex(idx).fillna(0.0)
            try:
                R.check_sums(w)
            except ValueError as e:
                raise ValueError(f"{k}: {e}") from e
            W[k] = w.loc[:, (w.abs() > 0).any()]
        self.weights = W
        self.off = {k: ("IEF" if k.startswith(("SPX_", "NDX_")) or k in R.TAA_RULES else "SPY" if k == "BOLL" else "CASH") for k in W}
        return W

    def ready(self, rule: str) -> pd.Timestamp:
        """The first session whose target differs from the first row of the rule's own output (its pre-signal default): where the rule starts to decide."""
        w = self.weights[rule]
        diff = (w - w.iloc[0]).abs().sum(axis=1) > 1e-12
        return w.index[diff.to_numpy().argmax()] if diff.any() else w.index[-1]
