"""Study trend-sleeve/011: the 13 rules of post #49 as target-weight builders on top of `oq_tools.signals`, the 78 configurations of the
registered grids, the three execution modes through `oq_tools.core.sim` (the close of the same day, the next open, the next close), the
vectorised formula of the post (parity, the LRS1.20 scalar) and the metrics of the post's panel.

A target is a frame of weights by logical leg (QLD, TQQQ, ZROZ, CASHX, SSO, UPRO, ...) decided at the close of each session. The store
series behind each leg are in `LEGS` (the SIM series for the passes `parity` and `main`, the real funds for the pass `real`).
Nothing here imports another study or the legacy; every indicator is `oq_tools.signals`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.core import sim
from oq_tools.signals import composite, trend
from oq_tools.tactical import symphony

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
TRADING_DAYS = 252
GAMMA = 0.25                    # the share of the on leg sent to CASHX when the volatility of ZROZ is hot
SCALAR = 1.20                   # LRS1.20 of the post
MIX_QLD = (0.6, 0.4)            # the investable 1.20: a QLD day is 60% QLD + 40% TQQQ (2.4x)

LEGS = {
    "sim": {"QLD": "QLDSIM", "TQQQ": "TQQQSIM", "ZROZ": "ZROZSIM", "CASHX": "CASHX", "SSO": "SSOSIM", "UPRO": "UPROSIM",
            "TLT": "TLTSIM", "IEF": "IEFSIM", "GLD": "GLDSIM", "QQQ": "QQQSIM", "KMLM": "KMLMSIM"},
    "real": {"QLD": "QLD", "TQQQ": "TQQQ", "ZROZ": "ZROZ", "CASHX": "CASHX", "SSO": "SSO", "UPRO": "UPRO"},
}
EXIT_ASSETS = list(META["exit_grid"]["exits"])      # ZROZ, TLT, IEF, CASHX, GLD, QQQ_1x, KMLM
EXIT_LEG = {"ZROZ": "ZROZ", "TLT": "TLT", "IEF": "IEF", "CASHX": "CASHX", "GLD": "GLD", "QQQ_1x": "QQQ", "KMLM": "KMLM"}
MODES = ("E0", "E1", "E2", "D2")
DELAY = {"E0": 0, "E1": 0, "E2": 1, "D2": 2}


# ---- the rules ------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Rule:
    id: str
    label: str
    kind: str                   # "vote" (on/off by a vote of k), "rearm", "lrs" or "ath"
    on: str                     # the on leg: QLD, TQQQ, SSO or UPRO (for the rearm, the normal on leg)
    off: str = "ZROZ"
    votes: str = ""             # "quad", "octa" or "quint" (the vote of the shell); for "lrs" the series of the average
    k: int = 0
    t: int = 0                  # rearm: sessions off before the turn
    d: int = 0                  # rearm: sessions of the TQQQ window
    overlay: bool = False       # the Quint K3 vote on QQQ also opens the TQQQ window
    signal: str = ""            # the series the votes read


RULES: list[Rule] = [
    Rule("quad_k2", "Quad Risk K2", "vote", "QLD", votes="quad", k=2, signal="QLDSIM"),
    Rule("octa_k6_qld", "Octa Price K6 QLD", "vote", "QLD", votes="octa", k=6, signal="QQQSIM"),
    Rule("octa_k6_tqqq", "Octa Price K6 TQQQ", "vote", "TQQQ", votes="octa", k=6, signal="QQQSIM"),
    Rule("rearm_t35d60", "Rearm T35D60", "rearm", "QLD", votes="quad", k=2, t=35, d=60, signal="QLDSIM"),
    Rule("rearm_t20d90", "Rearm T20D90", "rearm", "QLD", votes="quad", k=2, t=20, d=90, signal="QLDSIM"),
    Rule("rearm_t20d120", "Rearm T20D120", "rearm", "QLD", votes="quad", k=2, t=20, d=120, signal="QLDSIM"),
    Rule("quint_overlay", "Quint Overlay", "rearm", "QLD", votes="quad", k=2, t=35, d=60, overlay=True, signal="QLDSIM"),
    Rule("quint_k3_qld", "Quint TrendMomVol K3 QLD", "vote", "QLD", votes="quint", k=3, signal="QQQSIM"),
    Rule("quint_k3_tqqq", "Quint TrendMomVol K3 TQQQ", "vote", "TQQQ", votes="quint", k=3, signal="QQQSIM"),
    Rule("lrs_sso", "LRS SSO", "lrs", "SSO", off="CASHX", votes="SPYSIM", signal="SPYSIM"),
    Rule("lrs_upro", "LRS UPRO", "lrs", "UPRO", off="CASHX", votes="SPYSIM", signal="SPYSIM"),
    Rule("lrs_qld", "LRS QLD", "lrs", "QLD", off="CASHX", votes="QQQSIM", signal="QQQSIM"),
    Rule("lrs_tqqq", "LRS TQQQ", "lrs", "TQQQ", off="CASHX", votes="QQQSIM", signal="QQQSIM"),
]
BY_ID = {r.id: r for r in RULES}
EXIT_RULES = [BY_ID[i] for i in META["exit_grid"]["rules"]]
REARM_IDS = [r.id for r in RULES if r.kind == "rearm"]
QQQ_SIGNAL_IDS = ["quad_k2", "rearm_t35d60", "rearm_t20d90", "rearm_t20d120", "quint_overlay"]
BENCHMARKS = {"spy_bh": "SPYSIM", "qqq_bh": "QQQSIM"}
POST_KEYS = {r.id: r.id for r in RULES} | {"spy_bh": "spy_bh", "qqq_bh": "qqq_bh"}


# ---- the signals ------------------------------------------------------------------------------------------------

def _gt(a: pd.Series, b) -> pd.Series:
    """1.0 where a > b, 0.0 where not, NaN where either is still warming up."""
    out = (a > b).astype(float)
    out[a.isna() | (b.isna() if isinstance(b, pd.Series) else False)] = np.nan
    return out


class Signals:
    """The indicators of every series, computed once on its whole history (an average needs no warm-up inside a window)."""

    def __init__(self, closes: pd.DataFrame):
        self.closes = closes
        self.idx = closes.index
        self._cache: dict = {}

    def px(self, series: str) -> pd.Series:
        if series not in self.closes:
            raise KeyError(f"{series} is not in the frame: load it with load_prices")
        return self.closes[series].dropna()

    def _memo(self, key, make):
        if key not in self._cache:
            self._cache[key] = make().reindex(self.idx)
        return self._cache[key]

    def sma(self, s: str, n: int) -> pd.Series:
        return self._memo(("sma", s, n), lambda: trend.sma(self.px(s), n))

    def votes(self, kind: str, series: str, *, vol_cap: float = 0.40) -> pd.DataFrame:
        """The votes of one rule as 0/1 columns, NaN while the indicator warms up."""
        key = ("votes", kind, series, vol_cap)
        if key in self._cache:
            return self._cache[key]
        p = self.px(series)
        c: dict[str, pd.Series] = {}
        if kind == "quad":
            c["sma250"] = _gt(p, trend.sma(p, 250))
            c["sma100"] = _gt(p, trend.sma(p, 100))
            vol = trend.realized_vol(p, 21)
            c["vol21"] = (vol < vol_cap).astype(float).where(vol.notna())
            ar = trend.ar1(p, 29)                              # 29 pairs = the 30 returns of the legacy
            c["ar30"] = (ar > 0).astype(float).where(ar.notna())
        elif kind == "octa":
            c["sma10"] = _gt(p, trend.sma(p, 10))
            c["ema200"] = _gt(p, trend.ema(p, 200))
            c["sma250"] = _gt(p, trend.sma(p, 250))
            c["ema250"] = _gt(p, trend.ema(p, 250))
            for n in (20, 60, 120):
                r = trend.roc(p, n)
                c[f"roc{n}"] = (r > 0).astype(float).where(r.notna())
            rs = trend.rsi(p, 14, smoothing="simple")
            c["rsi14"] = (rs > 50).astype(float).where(rs.notna())
        elif kind == "quint":
            s100, s250 = trend.sma(p, 100), trend.sma(p, 250)
            c["sma100_gt_sma250"] = (s100 > s250).astype(float).where(s100.notna() & s250.notna())
            for n in (10, 120):
                r = trend.roc(p, n)
                c[f"roc{n}"] = (r > 0).astype(float).where(r.notna())
            sr = trend.stoch_rsi(p, 14, smoothing="simple")
            c["stochrsi14"] = (sr > 50).astype(float).where(sr.notna())
            rank = trend.percentile_rank(trend.realized_vol(p, 21), 1260, min_periods=252, method="pandas")
            c["vol_pct"] = (rank < 0.70).astype(float).where(rank.notna())
        else:
            raise ValueError(f"votes kind must be 'quad', 'octa' or 'quint', got {kind!r}")
        out = pd.DataFrame(c).reindex(self.idx)
        self._cache[key] = out
        return out

    def vote_state(self, kind: str, series: str, k: int, *, vol_cap: float = 0.40) -> tuple[pd.Series, pd.Series]:
        """(state, ready): `state` is 1 when at least k votes are on, 0 otherwise and while any vote is warming up; `ready` marks the
        days on which every vote exists (the legacy left the whole result undefined before)."""
        v = self.votes(kind, series, vol_cap=vol_cap)
        ready = v.notna().all(axis=1)
        return (composite.vote(v.fillna(0.0).astype(int), k) * ready).astype(int), ready

    def hot(self, series: str = "ZROZSIM") -> pd.Series:
        """1 while the 60-day volatility of ZROZ is above its percentile 0.70 of the last 1260 sessions (the rate/vol override)."""
        return self._memo(("hot", series), lambda: trend.vol_rank_signal(self.px(series), 60, 1260, threshold=0.70)).fillna(0).astype(int)


def rearm_window(state: pd.Series, ready: pd.Series, t: int, d: int) -> pd.Series:
    """The window of d sessions after a turn off to on that followed at least t sessions off. The legacy gate neither counts nor resets
    the off run while the votes warm up, so the state enters `composite.rearm` from the first day every vote exists and is 0 before."""
    if not ready.any():
        return pd.Series(0, state.index)
    first = ready.idxmax()
    return composite.rearm(state.loc[first:], t, d).reindex(state.index, fill_value=0)


# ---- the targets ------------------------------------------------------------------------------------------------

def on_off_weights(state: pd.Series, on: str, off: str) -> pd.DataFrame:
    """100% `on` while the state is 1, 100% `off` otherwise."""
    s = state.astype(float)
    return pd.DataFrame({on: s, off: 1.0 - s}) if on != off else pd.DataFrame({on: 1.0 + 0 * s})


def rearm_weights(state: pd.Series, up: pd.Series, hot: pd.Series, *, mode: str) -> pd.DataFrame:
    """The Rearm target decided at each close. `mode="scalar"` is the post's: the on leg x 1.20 on every on day (QLD, or TQQQ in the
    window), the sum of the weights up to 1.20. `mode="investable"`: a QLD day is 60% QLD + 40% TQQQ, a day of the window 100% TQQQ (the
    cap of 3x). With a hot volatility of ZROZ: off goes to CASHX and with the state on 25% of the on leg goes to CASHX."""
    if mode not in ("scalar", "investable"):
        raise ValueError(f"mode must be 'scalar' or 'investable', got {mode!r}")
    on, upw, hot = state.astype(bool), up.astype(bool), hot.astype(bool)
    share = np.where(hot, 1.0 - GAMMA, 1.0)                    # the part of the on leg that stays in equity
    if mode == "scalar":
        qld, tq = SCALAR * share * (~upw), SCALAR * share * upw
    else:
        qld, tq = MIX_QLD[0] * share * (~upw), np.where(upw, 1.0, MIX_QLD[1]) * share
    out = pd.DataFrame({"QLD": np.where(on, qld, 0.0), "TQQQ": np.where(on, tq, 0.0),
                        "ZROZ": (~on & ~hot).astype(float),
                        "CASHX": np.where(on, GAMMA * hot, hot.astype(float))}, index=state.index)
    return out


def target(sig: Signals, rule: Rule, *, mode: str = "investable", off: str | None = None, qqq_signal: bool = False) -> pd.DataFrame:
    """The target of a rule of the post (decided at each close), the logical legs as columns. `off` replaces the exit leg of the on/off
    rules (the exit grid; a Rearm keeps the post's ZROZ plus override); `qqq_signal` reads the Quad votes on QQQSIM with the volatility
    cap scaled to 20% (the legacy `qld_tqqq_long_horizon` did so)."""
    series = "QQQSIM" if qqq_signal and rule.votes == "quad" else rule.signal
    cap = 0.20 if qqq_signal and rule.votes == "quad" else 0.40
    if rule.kind == "lrs":
        state = (sig.closes[rule.signal] > sig.sma(rule.signal, 200)).astype(int)   # NaN compares False: off while the average warms up
        return on_off_weights(state, rule.on, off or rule.off)
    state, ready = sig.vote_state(rule.votes, series, rule.k, vol_cap=cap)
    if rule.kind == "vote":
        return on_off_weights(state, rule.on, off or rule.off)
    up = rearm_window(state, ready, rule.t, rule.d)
    if rule.overlay:
        turbo, _ = sig.vote_state("quint", "QQQSIM", 3)
        up = ((up == 1) | (turbo == 1)).astype(int)
    return rearm_weights(state, up, sig.hot(), mode=mode)


def ath_target(sig: Signals) -> pd.DataFrame:
    """QLD while QQQSIM closes the week above 85% of the highest weekly close of the last 46 weeks, otherwise CASHX; decided on the last
    session of each week and held through the next (the legacy `qld_nasdaq_ath_gate`; it labelled the week by its Friday, here it is the
    last session, which differs only on a holiday Friday)."""
    q = sig.px("QQQSIM")
    weekly = q.groupby(q.index.to_period("W")).last()
    on = weekly > 0.85 * weekly.rolling(46, min_periods=46).max()
    last = q.groupby(q.index.to_period("W")).tail(1).index
    state = pd.Series(on.to_numpy(float), last).reindex(sig.idx).ffill().fillna(0.0)
    return on_off_weights(state, "QLD", "CASHX")


def weekly(W: pd.DataFrame) -> pd.DataFrame:
    """The target of the last session of each week held through the next week (before the first full week: the first row)."""
    key = W.index.to_period("W")
    last = np.append(key[1:] != key[:-1], True)
    held = W.copy()
    held.loc[~last] = np.nan
    return held.ffill().bfill()


# ---- the grids ------------------------------------------------------------------------------------------------------

@dataclass
class Cell:
    id: str
    grid: str                   # post, ath_gate, exit, weekly, qqq_signal, parity_scalar
    rule: Rule | None
    p: dict = field(default_factory=dict)


def cells() -> list[Cell]:
    """The 78 configurations of the registered grids, in a fixed order; the counts are asserted per grid."""
    out = [Cell(r.id, "post", r) for r in RULES]
    assert len(out) == META["grids"]["post"] == 13
    out.append(Cell("ath_gate", "ath_gate", None))
    post_pairs = {("quad_k2", "ZROZ"), ("octa_k6_qld", "ZROZ"), ("octa_k6_tqqq", "ZROZ"), ("quint_k3_qld", "ZROZ"),
                  ("quint_k3_tqqq", "ZROZ"), ("lrs_qld", "CASHX"), ("lrs_tqqq", "CASHX")}
    n0 = len(out)
    for r in EXIT_RULES:
        for e in EXIT_ASSETS:
            if (r.id, e) not in post_pairs:
                out.append(Cell(f"exit_{r.id}_{e}", "exit", r, {"off": e}))
    assert len(out) - n0 == META["grids"]["exit"]["new"] == 42
    assert len(EXIT_RULES) * len(EXIT_ASSETS) == META["grids"]["exit"]["cells"] == 49
    n0 = len(out)
    out += [Cell(f"weekly_{r.id}", "weekly", r) for r in RULES]
    assert len(out) - n0 == META["grids"]["weekly"] == 13
    n0 = len(out)
    out += [Cell(f"qqq_{i}", "qqq_signal", BY_ID[i]) for i in QQQ_SIGNAL_IDS]
    assert len(out) - n0 == META["grids"]["qqq_signal"] == 5
    n0 = len(out)
    out += [Cell(f"scalar_{i}", "parity_scalar", BY_ID[i]) for i in REARM_IDS]
    assert len(out) - n0 == META["grids"]["parity_scalar"] == 4
    assert len(out) == META["n_trials"] == 78
    return out


def cell_target(sig: Signals, c: Cell) -> pd.DataFrame:
    """The target (logical legs, decided at each close) of one cell of the `main` pass (investable Rearm); the `parity_scalar` cells use the
    scalar and belong to the `parity` pass."""
    if c.grid == "ath_gate":
        return ath_target(sig)
    if c.grid == "post":
        return target(sig, c.rule)
    if c.grid == "exit":
        return target(sig, c.rule, off=EXIT_LEG[c.p["off"]])
    if c.grid == "weekly":
        return weekly(target(sig, c.rule))
    if c.grid == "qqq_signal":
        return target(sig, c.rule, qqq_signal=True)
    return target(sig, c.rule, mode="scalar")


# ---- the engine: three modes through core.sim, and the post's formula for parity ------------------------------------

def run_sim(W: pd.DataFrame, closes: pd.DataFrame, mode: str, cost: float, start, end, *, legs: dict[str, str], opens: pd.DataFrame | None = None,
            **tax) -> sim.SimResult:
    """The target `W` (logical legs, decided at the close of each session) traded through `oq_tools.core.sim` between start and end.
    E0 trades the target at the close it was decided; E1 at the next open (`exec="next_open"`, `opens` required); E2 shifts the target one
    session and trades at the close; D2 two sessions. Trades only when the target moves (`on_change`); `cost` is a fraction per side."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
    cols = [c for c in W.columns if (W[c] != 0).any()]
    Wm = W[cols].rename(columns=legs).reindex(closes.index).shift(DELAY[mode]).bfill().fillna(0.0)
    Wm = Wm.div(np.maximum(Wm.sum(axis=1), 1.0), axis=0)     # float dust above 1 (0.75 x 0.6 + 0.75 x 0.4 + 0.25)
    cl = closes[list(Wm.columns)]
    if opens is None:
        opens = symphony.opens(cl)
    return sim.simulate(Wm, opens[list(Wm.columns)], cl, start=start, end=end, exec="next_open" if mode == "E1" else "close", cost=cost,
                        rebalance="on_change", min_change=1e-9, **tax)


def parity_returns(W: pd.DataFrame, rets: pd.DataFrame, start, end) -> pd.Series:
    """The post's daily return: the weights decided at the close of t-1 earn the return of t, no cost, a sum above 1 allowed (the 1.20
    scalar): `ret_t = sum of w_(t-1) r_t`. `rets` are the simple returns of the legs on the calendar."""
    legs = [c for c in W.columns if c in rets]
    w = W[legs].reindex(rets.index).shift(1)
    r = rets[legs].loc[start:end]
    w = w.loc[r.index].fillna(0.0)
    if (r.isna() & (w != 0)).any().any():
        raise ValueError("a leg with weight has no return inside the window: widen the data or move the window start")
    return (w * r.fillna(0.0)).sum(axis=1)


def trades_per_year(Wm_window: pd.DataFrame) -> float:
    """Sessions on which the target moved, per calendar year of the window."""
    years = (Wm_window.index[-1] - Wm_window.index[0]).days / 365.25
    moved = (Wm_window.diff().abs().iloc[1:] > 1e-9).any(axis=1)
    return float(moved.sum() / years)


# ---- the metrics of the post's panel ---------------------------------------------------------------------------------

def perf(ret: pd.Series, cash_ret: pd.Series | None = None) -> dict:
    """The metrics of a daily return series (the first value is the first return, not a base day): CAGR as the panel computes it
    (years = n/252), CAGR over calendar years, maximum drawdown, Sharpe without a risk-free rate, the panel's Sortino (mean x 252 / (the
    deviation of the negative returns x sqrt(252))), the Sharpe in excess of cash (CASHX) and the longest spell under water."""
    r = ret.dropna()
    eq = (1.0 + r).cumprod()
    n = len(r)
    days = (r.index[-1] - r.index[0]).days
    neg = r[r < 0]
    out = {"n": n, "final": float(eq.iloc[-1]),
           "cagr_n252": float(eq.iloc[-1] ** (TRADING_DAYS / n) - 1.0),
           "cagr": float(eq.iloc[-1] ** (365.25 / days) - 1.0),
           "mdd": float((eq / eq.cummax() - 1.0).min()),
           "sharpe_raw": float(r.mean() / r.std() * np.sqrt(TRADING_DAYS)) if r.std() > 0 else float("nan"),
           "sortino": float(r.mean() * TRADING_DAYS / (neg.std() * np.sqrt(TRADING_DAYS))) if len(neg) >= 2 else float("nan"),
           "longest_underwater_years": longest_underwater(eq) / 365.25}
    if cash_ret is not None:
        ex = (r - cash_ret.reindex(r.index)).dropna()
        out["sharpe"] = float(ex.mean() / ex.std() * np.sqrt(TRADING_DAYS)) if ex.std() > 0 else float("nan")
    return out


def longest_underwater(eq: pd.Series) -> int:
    """Calendar days from the first to the last session of the longest run of sessions under the running high."""
    under = eq < eq.cummax()
    if not under.any():
        return 0
    group = (~under).cumsum()
    spans = eq.index.to_series().groupby(group[under]).agg(lambda d: (d.iloc[-1] - d.iloc[0]).days)
    return int(spans.max())


def sim_returns(res_run: sim.SimRun) -> pd.Series:
    """The daily returns of a simulated equity curve (the base day dropped)."""
    return res_run.equity.pct_change().dropna()


def spearman(a, b) -> float:
    s = pd.DataFrame({"a": np.asarray(a, float), "b": np.asarray(b, float)}).dropna()
    return float(s["a"].rank().corr(s["b"].rank()))
