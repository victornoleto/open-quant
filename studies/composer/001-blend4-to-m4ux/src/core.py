"""Rules of study composer/001, pure and offline: every function takes DataFrames and trees, none reads the market store. The
interpreter (`Symphony`), the simulator, the Sharpe, the bootstrap and the robustness tests are `oq_tools`'; this file holds what
the study decides: the assembly of the M4, M4X, M4U and M4UX from the four trees' weights, the 242 configurations, the metrics
of a window, the acceptance protocol and the hypotheses' verdicts.

A panel (`Panel`) is one set of prices (closes and opens, one column per ticker, each with its whole history), the T-bill
return and the weights of each tree (original tickers: QQQ, QLD, SPY, PSQ, SHY, BIL). A configuration builds target weights from a
panel; a window is its own simulation (the tax restarts in it).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.core.sim import simulate
from oq_tools.tactical.symphony import Symphony
from oq_tools.validation.bootstrap import stationary_indices
from oq_tools.validation.sharpe import sharpe

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
WIN = META["windows"]
START, END = pd.Timestamp(WIN["start"]), pd.Timestamp(WIN["end"])
IS_END, OOS_START = pd.Timestamp(WIN["is_end"]), pd.Timestamp(WIN["oos_start"])
LONG_START = pd.Timestamp(WIN["long_start"])
PRE_END = pd.Timestamp(WIN["pre_2011"][1])
ERAS = {k: (pd.Timestamp(v[0]), pd.Timestamp(v[1])) for k, v in WIN["eras"].items()}
CRASHES = {k: (pd.Timestamp(v[0]), pd.Timestamp(v[1])) for k, v in WIN["crashes"].items()}
COST = META["costs"]["base_bps"] / 1e4
TAX = META["tax"]["rate"]
SEED = META["seed"]
PROTOCOL = META["protocol"]
BOOT = PROTOCOL["bootstrap"]
INITIAL = 10_000.0
TD = 252
M4 = ("R1", "R2", "R3", "R4")
RULE_IDS = META["rules"]
LEV = {"QQQ": "QLD", "QLD": "TQQQ", "SPY": "SSO"}
RISK = ("QQQ", "QLD", "TQQQ", "SPY", "SSO", "PSQ")
EXPO = {"QQQ": 1, "SPY": 1, "QLD": 2, "SSO": 2, "ROM": 2, "USD": 2, "TQQQ": 3, "TECL": 3, "SOXL": 3, "PSQ": -1, "QID": -2,
        "SQQQ": -3}
INV = {"PSQ": 1, "QID": 2, "SQQQ": 3}
GRID = 1.2                      # parameter grids step by 20%
REF = {"u": "F2|remap|0.0|l", "l": "F2|remap|1.0|l"}     # the M4 and the M4X are lambda 0 and 1 of F2
M4UX_KEY = "F8|m4ux_sma|200|l"
NAMED = {"M4": REF["u"], "M4X": REF["l"], "CONST": "F8|bases|constant|l", "M4U": "F7|consolidated|0|l",
         "M4U_ZROZ": "F8|m4u_zroz|200|l", "M4UX": M4UX_KEY, "NOHEDGE": "F8|m4ux_variants|no hedge|l"}


# ---------------------------------------------------------------- panel
@dataclass
class Panel:
    """Closes `C`, opens `O`, the T-bill daily return `rf`, the trees' weights `RW` ({R1..R4, AC}), the window `lo`..`hi` the
    mean exposure and the constant-exposure base are read over, and a cache for what is shared by many configurations."""
    C: pd.DataFrame
    O: pd.DataFrame
    rf: pd.Series
    RW: dict[str, pd.DataFrame]
    lo: pd.Timestamp
    hi: pd.Timestamp
    cache: dict = field(default_factory=dict)
    ready: dict = field(default_factory=dict)        # each tree's first ready session

    def __post_init__(self):
        self.ret = self.C.pct_change().fillna(0.0)
        cols = set(LEV.values()) | {"QQQ", "SPY", "BIL", "SHY", "IEF"}
        cols |= set().union(*(set(w.columns) for w in self.RW.values()))
        cols = [c for c in cols if c in self.C]
        self.first = self.C[sorted(cols)].dropna().index[0]


def rule_weights(trees: dict[str, dict], C: pd.DataFrame) -> tuple[dict[str, pd.DataFrame], dict[str, pd.Timestamp]]:
    """Each tree's target weights over the panel's sessions, on its tickers' whole history, and its first ready session (the
    first where every condition and score is defined). Before it the weights are zero: a tree whose indicators are not yet
    defined would otherwise fall through to its else branches."""
    out, ready = {}, {}
    for k, tree in trees.items():
        sym = Symphony(tree)
        w = sym.weights(C[sorted(sym.tickers())])
        ok = pd.Series(sym.ready.to_numpy(), index=w.index)
        ready[k] = ok.index[ok.to_numpy()][0]
        out[k] = w.where(ok, 0.0).reindex(C.index).fillna(0.0)
    return out, ready


def make_panel(C: pd.DataFrame, O: pd.DataFrame, rf: pd.Series, trees: dict[str, dict], lo, hi) -> Panel:
    rw, ready = rule_weights(trees, C)
    return Panel(C, O, rf.reindex(C.index).fillna(0.0), rw, pd.Timestamp(lo), pd.Timestamp(hi), ready=ready)


# ---------------------------------------------------------------- assembly
def _g(W: pd.DataFrame, c: str) -> pd.Series:
    return W[c] if c in W else pd.Series(0.0, index=W.index)


def mix(RW: dict[str, pd.DataFrame], weights: dict | None = None) -> pd.DataFrame:
    """Sum of the trees' weights with `weights` ({tree: scalar or daily series}); default: the four at 25%."""
    weights = weights or {k: 0.25 for k in M4}
    out = None
    for k, w in weights.items():
        x = RW[k].mul(w, axis=0) if isinstance(w, pd.Series) else RW[k] * w
        out = x if out is None else out.add(x, fill_value=0.0)
    return out.fillna(0.0)


def lever(W: pd.DataFrame, lam: float = 1.0, tickers=("QQQ", "QLD", "SPY")) -> pd.DataFrame:
    """One leverage step up (QQQ->QLD, QLD->TQQQ, SPY->SSO) on the fraction `lam` of the weight of `tickers`."""
    out: dict = {}
    for c in W.columns:
        for t, f in ((LEV[c], lam), (c, 1 - lam)) if c in tickers else ((c, 1.0),):
            if f:
                out[t] = out[t] + W[c] * f if t in out else W[c] * f
    return pd.DataFrame(out, index=W.index)


def version(W: pd.DataFrame, v: str) -> pd.DataFrame:
    """The unleveraged weights (version u) or their leveraged form (version l)."""
    return lever(W) if v == "l" else W


def exposure(W: pd.DataFrame) -> pd.Series:
    """Net Nasdaq exposure B = sum of weight x leverage."""
    return sum((W[c] * x for c, x in EXPO.items() if c in W), pd.Series(0.0, index=W.index))


def consolidate(W: pd.DataFrame, v: str = "l") -> pd.DataFrame:
    """The trees' net exposure built with the fewest ETFs (columns hi, lo, PSQ, BIL; the rest in BIL). Version l: B > 2 ->
    TQQQ = B - 2 and QLD = 3 - B; 0 <= B <= 2 -> QLD = B / 2; B < 0 -> PSQ = -B. Version u: the same one step down."""
    if v == "l":
        B, hi, lo, k = 2 * _g(W, "QQQ") + 2 * _g(W, "SPY") + 3 * _g(W, "QLD") - _g(W, "PSQ"), "TQQQ", "QLD", 2.0
    else:
        B, hi, lo, k = _g(W, "QQQ") + _g(W, "SPY") + 2 * _g(W, "QLD") - _g(W, "PSQ"), "QLD", "QQQ", 1.0
    out = pd.DataFrame(0.0, index=W.index, columns=[hi, lo, "PSQ", "BIL"])
    up = B > k
    out[hi] = np.where(up, B - k, 0.0)
    out[lo] = np.where(up, k + 1 - B, np.clip(B, 0, None) / k)
    out["PSQ"] = np.clip(-B, 0, None)
    out["BIL"] = 1 - out[[hi, lo, "PSQ"]].sum(axis=1)
    return out


def tqqq_only(W: pd.DataFrame) -> pd.DataFrame:
    """The same exposure with no QLD: QLD w becomes TQQQ 2w/3 and w/3 goes to BIL (the defense)."""
    return W.assign(TQQQ=W["TQQQ"] + W["QLD"] * 2 / 3, BIL=W["BIL"] + W["QLD"] / 3).drop(columns="QLD")


def variant(W: pd.DataFrame, *, up: str = "tqqq", inv: str = "PSQ", k: float = 1.0, no_inv: bool = False) -> pd.DataFrame:
    """The M4UX family from the trees' weights: `up` = "tqqq" (B / 3), "qld" (a 2x cap) or "both"; the negative exposure in
    `inv` (PSQ -1x, QID -2x, SQQQ -3x) at the same exposure; `k` the strength of the hedge (the weight of PSQ counted k
    times in B); `no_inv`: net-short days hold nothing inverse. The rest in BIL."""
    B = 2 * _g(W, "QQQ") + 2 * _g(W, "SPY") + 3 * _g(W, "QLD") - k * _g(W, "PSQ")
    pos = np.clip(B, 0, None)
    out = pd.DataFrame(0.0, index=W.index, columns=["TQQQ", "QLD", inv, "BIL"])
    if up == "both":
        out["TQQQ"], out["QLD"] = np.clip(pos - 2, 0, None), np.where(pos > 2, 3 - pos, pos / 2)
    elif up == "qld":
        out["QLD"] = np.clip(pos, 0, 2) / 2
    else:
        out["TQQQ"] = pos / 3
    out[inv] = 0.0 if no_inv else np.clip(-B, 0, None) / INV[inv]
    out["BIL"] = 1 - out[["TQQQ", "QLD", inv]].sum(axis=1)
    return out.loc[:, (out != 0).any()]


# ---------------------------------------------------------------- defense selectors (rows sum to 1)
def _onehot(pick: pd.Series, cols) -> pd.DataFrame:
    return pd.DataFrame({c: (pick == c).astype(float) for c in cols}, index=pick.index)


def static(index: pd.Index, mixw: dict) -> pd.DataFrame:
    return pd.DataFrame({k: pd.Series(x, index=index) for k, x in mixw.items()})


def trend(C: pd.DataFrame, a: str, L: int) -> pd.DataFrame:
    """`a` while its close is above its own L-session average, else BIL."""
    up = C[a] > C[a].rolling(L).mean()
    return _onehot(pd.Series(np.where(up, a, "BIL"), index=C.index), [a, "BIL"])


def corr(C: pd.DataFrame, a: str, L: int) -> pd.DataFrame:
    """`a` while the L-session correlation of SPY and TLT is negative (bonds protect equities), else BIL."""
    r = C[["SPY", "TLT"]].pct_change()
    neg = r["SPY"].rolling(L).corr(r["TLT"]) < 0
    return _onehot(pd.Series(np.where(neg, a, "BIL"), index=C.index), [a, "BIL"])


def mom(C: pd.DataFrame, cands: list[str], L: int) -> pd.DataFrame:
    """The candidate with the highest L-session return (BIL in the list is the absolute filter)."""
    m = C[cands].pct_change(L)
    ok = m.notna().all(axis=1)
    return _onehot(m.fillna(-9.0).idxmax(axis=1).where(ok, "BIL"), cands)


def with_defense(W: pd.DataFrame, S: pd.DataFrame | None) -> pd.DataFrame:
    """Replaces all the defense weight (SHY + BIL) with the selector `S` (None: idle cash)."""
    de = [c for c in ("SHY", "BIL") if c in W]
    d = W[de].sum(axis=1)
    out = W.drop(columns=de)
    for c in () if S is None else S:
        add = S[c].reindex(W.index).fillna(0.0) * d
        out[c] = out[c] + add if c in out else add
    return out.fillna(0.0)


def defense_to(W: pd.DataFrame, to: str) -> pd.DataFrame:
    return with_defense(W, static(W.index, {to: 1.0}))


# ---------------------------------------------------------------- risk layer, confirmation, PSQ
def scale_risk(W: pd.DataFrame, s: pd.Series) -> pd.DataFrame:
    """The risk assets times `s`; what is cut goes to BIL."""
    W = W.copy()
    rk = [c for c in W.columns if c in RISK]
    cut = W[rk].sum(axis=1) * (1 - s)
    W[rk] = W[rk].mul(s, axis=0)
    W["BIL"] = W["BIL"] + cut if "BIL" in W else cut
    return W


def c2c(P: Panel, W: pd.DataFrame) -> pd.Series:
    """Close-to-close return of yesterday's target (to estimate risk only: no cost, no tax)."""
    return (W.shift(1) * P.ret[W.columns]).sum(axis=1)


def vol_target(P: Panel, W: pd.DataFrame, tau: float, L: int = 20) -> pd.DataFrame:
    vol = c2c(P, W).rolling(L).std() * np.sqrt(TD)
    return scale_risk(W, (tau / vol).clip(upper=1.0).fillna(1.0))


def dd_cut(P: Panel, W: pd.DataFrame, X: float) -> pd.DataFrame:
    """Half the risk assets while the theoretical curve's drawdown is below -X; back when it is above -X/2."""
    eq = (1 + c2c(P, W)).cumprod()
    dd = (eq / eq.cummax() - 1).to_numpy()
    s, on = np.ones(len(dd)), False
    for i, x in enumerate(dd):
        on = (x < -X) if not on else (x < -X / 2)
        s[i] = 0.5 if on else 1.0
    return scale_risk(W, pd.Series(s, index=W.index))


def confirm(W: pd.DataFrame, k: int) -> pd.DataFrame:
    """A new target is adopted only after it repeats for `k` consecutive closes."""
    same = pd.Series(True, index=W.index)
    for i in range(1, k):
        same &= (W - W.shift(i)).abs().sum(axis=1) < 1e-9
    return W.where(same).ffill().fillna(W)


def psq_variant(P: Panel, how: str) -> pd.DataFrame:
    """PSQ only comes from R4. `cash`: it becomes BIL. `remove`: with SPY above its SMA200 it becomes QQQ, else SHY."""
    r4 = P.RW["R4"].copy()
    p = r4["PSQ"].copy()
    r4["PSQ"] = 0.0
    if how == "cash":
        r4["BIL"] = r4.get("BIL", 0.0) + p
    else:
        bull = P.C["SPY"] > P.C["SPY"].rolling(200).mean()
        r4["QQQ"] = r4.get("QQQ", 0.0) + p.where(bull, 0.0)
        r4["SHY"] = r4.get("SHY", 0.0) + p.where(~bull, 0.0)
    return mix({**P.RW, "R4": r4})


# ---------------------------------------------------------------- weights between the trees (F1)
def _month_hold(w: pd.DataFrame) -> pd.DataFrame:
    """Computed every day, updated on the last session of each month."""
    last = w.groupby([w.index.year, w.index.month]).tail(1).index
    return w[w.index.isin(last)].reindex(w.index).ffill()


def _erc(S: np.ndarray, iters: int = 300) -> np.ndarray:
    n = len(S)
    S = S.copy()
    S[np.diag_indices(n)] = np.maximum(np.diag(S), 0.05**2)
    x = np.full(n, 1 / n)
    for _ in range(iters):
        rc = x * (S @ x)
        x = x * np.sqrt(rc.mean() / np.maximum(rc, 1e-12))
        x /= x.sum()
    return x


def rule_scheme(P: Panel, scheme: str, L: int | None = None) -> dict[str, pd.Series]:
    """Weights of the four trees by their own past risk, recomputed on the last session of the month (past data only)."""
    key = ("scheme", scheme, L)
    if key in P.cache:
        return P.cache[key]
    R = pd.DataFrame({k: c2c(P, P.RW[k]) for k in M4}).loc[P.first:]
    if scheme == "invvol":
        w = 1 / (R.rolling(L).std() * np.sqrt(TD)).clip(lower=0.05)
    elif scheme == "invdd":
        eq = (1 + R).cumprod()
        if L:
            ddw = (eq / eq.rolling(L, min_periods=L // 2).max() - 1).rolling(L, min_periods=L // 2).min()
        else:
            ddw = (eq / eq.cummax() - 1).cummin()
        ddw.iloc[:TD] = np.nan
        w = 1 / ddw.abs().clip(lower=0.02)
    else:
        w = pd.DataFrame(np.nan, index=R.index, columns=R.columns)
        X = R.to_numpy()
        for d in R.groupby([R.index.year, R.index.month]).tail(1).index:
            i = R.index.get_loc(d)
            if i + 1 >= L:
                w.loc[d] = _erc(np.cov(X[i + 1 - L:i + 1].T) * TD)
    w = w.div(w.sum(axis=1), axis=0)
    w = _month_hold(w).reindex(P.C.index).fillna(0.25)
    P.cache[key] = {k: w[k] for k in M4}
    return P.cache[key]


# ---------------------------------------------------------------- simulation and metrics
def sim_args(spec: dict, index: pd.DatetimeIndex) -> dict:
    """Keyword arguments of `simulate` from a configuration's `sim` entry; `schedule: monthly` is the first session of each
    month (a constant target is then traded on those days only)."""
    kw = dict(spec)
    if kw.get("schedule") == "monthly":
        kw["schedule"] = index[~index.to_period("M").duplicated()]
        kw.setdefault("min_change", 1e-9)
    return kw


def run(W: pd.DataFrame, P: Panel, start, end=None, *, cost: float = COST, tax: float = TAX, exec: str = "next_open",
        spec: dict | None = None):
    kw = sim_args(spec or {}, P.C.loc[start:end].index)
    return simulate(W, P.O, P.C, start=start, end=end, exec=exec, cost=cost, tax_rate=tax, initial=INITIAL, **kw)


def net_returns(res) -> pd.Series:
    return res.net.equity.pct_change().iloc[1:]


def stats(res, rf: pd.Series) -> dict:
    """CAGR gross and after tax (the liquidated capital), Sharpe gross and after tax (excess of the T-bill), maximum drawdown
    of the net curve, turnover and trades a year; years = sessions / 252."""
    g, n = res.gross, res.net
    years = (len(n.equity) - 1) / TD
    r = net_returns(res)
    rg = g.equity.pct_change().iloc[1:]
    eq = n.equity
    liq = n.liquidation_after_tax
    return {"cagr": float((g.equity.iloc[-1] / g.equity.iloc[0]) ** (1 / years) - 1),
            "cagr_ir": float((liq / INITIAL) ** (1 / years) - 1) if liq > 0 else float("nan"),
            "sh": sharpe(rg - rf.reindex(rg.index).fillna(0.0)), "sh_ir": sharpe(r - rf.reindex(r.index).fillna(0.0)),
            "dd_ir": float((eq / eq.cummax() - 1).min()),
            "turnover": float(g.ledger["value"].sum() / g.equity.mean() / years), "turns": float(g.trade_days / years)}


def crash_returns(eq: pd.Series) -> dict:
    out = {}
    for k, (a, b) in CRASHES.items():
        s = eq.loc[a:b]
        out[f"q_{k}"] = float(s.iloc[-1] / s.iloc[0] - 1) if len(s) > 1 else float("nan")
    return out


def _prefixed(prefix: str, d: dict, keys=("cagr_ir", "sh_ir", "dd_ir")) -> dict:
    return {f"{prefix}_{k}": d[k] for k in keys}


# ---------------------------------------------------------------- configurations
@dataclass(frozen=True)
class Config:
    family: str                 # F1 .. F8
    group: str                  # the sub-family (a parametric family's grid)
    param: object               # the grid value or the label
    version: str                # u, l
    build: Callable             # panel -> target weights
    sim: dict = field(default_factory=dict)
    parametric: bool = False
    long: bool = True           # a long-panel series exists for every ticker it holds

    @property
    def key(self) -> str:
        return f"{self.family}|{self.group}|{self.param}|{self.version}"


def _ref_w(P: Panel, v: str) -> pd.DataFrame:
    return version(mix(P.RW), v)


def _constant(P: Panel) -> pd.DataFrame:
    """The M4X's mean weights over the panel's window, held constant (rebalanced monthly by the simulation)."""
    m = version(mix(P.RW), "l").loc[P.lo:P.hi].mean()
    return pd.DataFrame({c: m[c] for c in m.index[m != 0]}, index=P.C.index)


def m4ux_weights(W: pd.DataFrame, C: pd.DataFrame, sma: int = 200) -> pd.DataFrame:
    """The M4UX from the trees' summed weights `W`: net exposure in TQQQ only, PSQ when it is negative, the defense in ZROZ while it
    is above its SMA, else BIL."""
    return with_defense(tqqq_only(consolidate(W, "l")), trend(C, "ZROZ", sma))


def _m4ux(P: Panel, sma: int = 200) -> pd.DataFrame:
    return m4ux_weights(mix(P.RW), P.C, sma)


def _qld_trend(P: Panel) -> pd.DataFrame:
    up = (P.C["SPY"] > P.C["SPY"].rolling(200).mean()).astype(float)
    return pd.DataFrame({"QLD": up, "BIL": 1 - up})


def configs() -> list[Config]:
    """The 242 configurations of meta.yaml (families F1 to F8); the references are F2's lambda 0 and 1."""
    c: list[Config] = []
    add = c.append
    both = ("u", "l")
    ladder = [int(round(63 * GRID**i)) for i in range(9)]
    for v in both:                                                                      # F1
        for L in ladder:
            add(Config("F1", "inv_vol", L, v, lambda P, v=v, L=L: version(mix(P.RW, rule_scheme(P, "invvol", L)), v),
                       parametric=True))
        for L in ladder:
            add(Config("F1", "erc", L, v, lambda P, v=v, L=L: version(mix(P.RW, rule_scheme(P, "erc", L)), v),
                       parametric=True))
        add(Config("F1", "inv_maxdd_expanding", 0, v, lambda P, v=v: version(mix(P.RW, rule_scheme(P, "invdd")), v)))
        for L in [int(round(504 * GRID**i)) for i in range(5)]:
            add(Config("F1", "inv_maxdd_window", L, v, lambda P, v=v, L=L: version(mix(P.RW, rule_scheme(P, "invdd", L)), v),
                       parametric=True))
    for lam in (0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0):                                     # F2, version independent
        add(Config("F2", "remap", lam, "l", lambda P, lam=lam: lever(mix(P.RW), lam)))
    for name, tk in (("QQQ->QLD and SPY->SSO only", ("QQQ", "SPY")), ("QQQ->QLD only", ("QQQ",)),
                     ("QLD->TQQQ only", ("QLD",))):
        add(Config("F2", "partial", name, "l", lambda P, tk=tk: lever(mix(P.RW), 1.0, tk)))
    for v in both:
        for s in (0.5, 0.6, 0.7, 0.8, 0.9):
            add(Config("F2", "cash", s, v,
                       lambda P, v=v, s=s: scale_risk(_ref_w(P, v), pd.Series(s, index=P.C.index))))
    for v in both:                                                                      # F3
        for mc in (0.01, 0.05, 0.10, 0.20, 0.30, 0.55):
            add(Config("F3", "min_change", mc, v, lambda P, v=v: _ref_w(P, v), sim={"min_change": mc}))
        for k in (2, 3, 5):
            add(Config("F3", "confirm", k, v, lambda P, v=v, k=k: confirm(_ref_w(P, v), k)))
        for th in (0.05, 0.10, 0.15):
            add(Config("F3", "drift_band", th, v, lambda P, v=v: _ref_w(P, v), sim={"rebalance": "threshold", "threshold": th}))
        add(Config("F3", "carry_loss", 1, v, lambda P, v=v: _ref_w(P, v), sim={"carry_loss": True}))
    for v in both:                                                                      # F4
        for to in ("SHY", "BIL", "SGOV", "IEF"):
            add(Config("F4", "defense", to, v, lambda P, v=v, to=to: version(defense_to(mix(P.RW), to), v)))
        for how, name in (("cash", "PSQ->BIL"), ("remove", "PSQ removed")):
            add(Config("F4", "psq", name, v, lambda P, v=v, how=how: version(psq_variant(P, how), v)))
    for v in both:                                                                      # F5
        for k in M4:
            rw = {x: 1 / 3 for x in M4 if x != k}
            add(Config("F5", "without", k, v, lambda P, v=v, rw=rw: version(mix(P.RW, rw), v)))
        for k in M4:
            rw = {("AC" if x == k else x): 0.25 for x in M4}
            add(Config("F5", "ac_in_place_of", k, v, lambda P, v=v, rw=rw: version(mix(P.RW, rw), v)))
        add(Config("F5", "ac_as_fifth", 0, v, lambda P, v=v: version(mix(P.RW, {x: 0.2 for x in (*M4, "AC")}), v)))
        for k in (*M4, "AC"):
            add(Config("F5", "alone", k, v, lambda P, v=v, k=k: version(mix(P.RW, {k: 1.0}), v)))
    for v in both:                                                                      # F6
        m = 2.0 if v == "l" else 1.0
        for tau in (round(0.10 * m * GRID**i, 4) for i in range(7)):
            add(Config("F6", "vol_target", tau, v, lambda P, v=v, tau=tau: vol_target(P, _ref_w(P, v), tau),
                       parametric=True))
        for X in (round(0.07 * m * GRID**i, 4) for i in range(6)):
            add(Config("F6", "dd_cut", X, v, lambda P, v=v, X=X: dd_cut(P, _ref_w(P, v), X), parametric=True))
    def bd(sel):                                                                        # F7: the defense of the version
        return lambda P, v: version(with_defense(mix(P.RW), sel(P)), v)
    for v in both:
        for a in ("BIL", "SHY", "IEF", "TLT", "GLD"):
            add(Config("F7", "fixed", a, v, lambda P, v=v, a=a: bd(lambda P: static(P.C.index, {a: 1.0}))(P, v)))
        add(Config("F7", "mix", "50 BIL 25 IEF 25 GLD", v,
                   lambda P, v=v: bd(lambda P: static(P.C.index, {"BIL": .5, "IEF": .25, "GLD": .25}))(P, v)))
        for a in ("IEF", "TLT"):
            for L in (167, 200, 240):
                add(Config("F7", f"trend_{a}", L, v, lambda P, v=v, a=a, L=L: bd(lambda P: trend(P.C, a, L))(P, v),
                           parametric=True))
        for L in (50, 60, 72):
            add(Config("F7", "corr_IEF", L, v, lambda P, v=v, L=L: bd(lambda P: corr(P.C, "IEF", L))(P, v), parametric=True))
        for name, cands, has_long in (("mom3", ["BIL", "IEF", "GLD"], True), ("mom5", ["BIL", "IEF", "TLT", "GLD", "UUP"], False)):
            for L in (50, 60, 72, 105, 126, 151):
                add(Config("F7", f"{name}_{'short' if L < 100 else 'long'}", L, v,
                           lambda P, v=v, cands=cands, L=L: bd(lambda P: mom(P.C, cands, L))(P, v), parametric=True,
                           long=has_long))
        add(Config("F7", "consolidated", 0, v, lambda P, v=v: consolidate(mix(P.RW), v)))
    l = "l"                                                                             # F8, version l
    for name, sel, has_long in (("idle cash", None, True), ("ZROZ", {"ZROZ": 1.0}, True), ("TMF", {"TMF": 1.0}, True),
                                ("KMLM", {"KMLM": 1.0}, True), ("50 GLD 50 KMLM", {"GLD": .5, "KMLM": .5}, True),
                                ("50 BIL 50 KMLM", {"BIL": .5, "KMLM": .5}, True)):
        add(Config("F8", "m4x_with_defense", name, l,
                   lambda P, sel=sel: lever(with_defense(mix(P.RW), None if sel is None else static(P.C.index, sel))),
                   long=has_long))
    for name, mp in (("TQQQ->TECL", {"TQQQ": "TECL"}), ("TQQQ->SOXL", {"TQQQ": "SOXL"}), ("QLD->ROM", {"QLD": "ROM"}),
                     ("QLD->ROM and TQQQ->TECL", {"QLD": "ROM", "TQQQ": "TECL"}), ("QLD->USD", {"QLD": "USD"})):
        add(Config("F8", "sector", name, l, lambda P, mp=mp: _swap(lever(mix(P.RW)), mp), long=False))
    add(Config("F8", "bases", "constant", l, _constant, sim={"schedule": "monthly"}))
    add(Config("F8", "bases", "QLD held", l, lambda P: pd.DataFrame({"QLD": 1.0}, index=P.C.index)))
    add(Config("F8", "bases", "QLD above SMA200 else BIL", l, _qld_trend))
    add(Config("F8", "m4u_zroz", 200, l, lambda P: with_defense(consolidate(mix(P.RW), "l"), trend(P.C, "ZROZ", 200))))
    for sma in (167, 200, 240):
        add(Config("F8", "m4ux_sma", sma, l, lambda P, sma=sma: _m4ux(P, sma), parametric=True))
    for name, kw, always in (("QLD only", {"up": "qld"}, None), ("inverse in QID", {"inv": "QID"}, None),
                             ("inverse in SQQQ", {"inv": "SQQQ"}, None), ("2x hedge", {"inv": "QID", "k": 2.0}, None),
                             ("3x hedge", {"inv": "SQQQ", "k": 3.0}, None), ("no hedge", {"no_inv": True}, None),
                             ("TQQQ + ZROZ always", {}, "ZROZ"), ("TQQQ + BIL always", {}, "BIL")):
        add(Config("F8", "m4ux_variants", name, l, lambda P, kw=kw, always=always: with_defense(
            variant(mix(P.RW), **kw), static(P.C.index, {always: 1.0}) if always else trend(P.C, "ZROZ", 200))))
    return c


def _swap(W: pd.DataFrame, mp: dict[str, str]) -> pd.DataFrame:
    out = W.copy()
    for a, b in mp.items():
        out[b] = out.get(b, 0.0) + out[a]
        out[a] = 0.0
    return out.loc[:, (out != 0).any()]


def family_counts(cfgs: list[Config]) -> dict[str, int]:
    out: dict[str, int] = {}
    for c in cfgs:
        out[c.family] = out.get(c.family, 0) + 1
    return out


# ---------------------------------------------------------------- evaluation of one configuration
def evaluate(cfg: Config, real: Panel, long: Panel | None) -> tuple[dict, pd.Series]:
    """The row of one configuration (full, in-sample, out-of-sample, crashes, and on the long panel the long window, the
    period before 2011 and the four eras) and its daily net returns over the full window."""
    W = cfg.build(real)
    full = run(W, real, START, END, spec=cfg.sim)
    row = {"key": cfg.key, "family": cfg.family, "group": cfg.group, "param": str(cfg.param), "version": cfg.version,
           "parametric": cfg.parametric, **stats(full, real.rf), **crash_returns(full.net.equity),
           "exposure": float(exposure(W).loc[START:END].mean())}
    for tag, (a, b) in {"is": (START, IS_END), "oos": (OOS_START, END)}.items():
        row |= _prefixed(tag, stats(run(W, real, a, b, spec=cfg.sim), real.rf))
    if cfg.long and long is not None:
        Wl = cfg.build(long)
        row |= _prefixed("long", stats(run(Wl, long, LONG_START, END, spec=cfg.sim), long.rf), ("cagr", "cagr_ir", "sh_ir", "dd_ir"))
        row |= _prefixed("pre", stats(run(Wl, long, LONG_START, PRE_END, spec=cfg.sim), long.rf))
        for tag, (a, b) in ERAS.items():
            row |= _prefixed(f"era_{tag}", stats(run(Wl, long, a, b, spec=cfg.sim), long.rf), ("sh_ir",))
    return row, net_returns(full)


# ---------------------------------------------------------------- acceptance protocol
def improves(dsh, ddd):
    """delta Sharpe above the 0.02 floor without a drawdown 1 point worse, or delta drawdown above 1 point without a Sharpe 0.05
    worse (the materiality floor is registered, not a deviation after a result)."""
    return ((dsh > 0.02) & (ddd >= -0.01)) | ((ddd > 0.01) & (dsh >= -0.05))


def boot_indices(n: int, paths: int = BOOT["resamples"], block: float = BOOT["block_mean"], seed: int = BOOT["seed"]) -> np.ndarray:
    """Stationary-bootstrap indices (paths x n), the same for a configuration and its reference."""
    rng = np.random.default_rng(seed)
    return np.stack([stationary_indices(n, n, block, rng) for _ in range(paths)]).astype(np.int32)


def path_stats(r: np.ndarray, rf: np.ndarray, ix: np.ndarray, chunk: int = 250) -> tuple[np.ndarray, np.ndarray]:
    """Sharpe in excess of the T-bill and maximum drawdown of each resampled path."""
    sh, dd = [], []
    for i in range(0, len(ix), chunk):
        R = r[ix[i:i + chunk]]
        X = R - rf[ix[i:i + chunk]]
        sh.append(X.mean(1) / X.std(1, ddof=1) * np.sqrt(TD))
        eq = np.cumprod(1 + R, axis=1)
        dd.append((eq / np.maximum.accumulate(eq, axis=1) - 1).min(1))
    return np.concatenate(sh), np.concatenate(dd)


def paired(rc: pd.Series, rr: pd.Series, rf: pd.Series, ix: np.ndarray) -> dict:
    j = pd.concat([rc, rr, rf], axis=1, keys=["c", "r", "f"]).dropna()
    if len(j) != ix.shape[1]:
        raise ValueError(f"the paired bootstrap needs {ix.shape[1]} sessions in common, got {len(j)}: use boot_indices({len(j)})")
    f = j["f"].to_numpy()
    sc, dc = path_stats(j["c"].to_numpy(), f, ix)
    sr, dr = path_stats(j["r"].to_numpy(), f, ix)
    return {"bs_p_accept": float(improves(sc - sr, dc - dr).mean()), "bs_p_sh": float((sc - sr > 0).mean()),
            "bs_p_dd": float((dc - dr > 0).mean()), "bs_dsh_med": float(np.median(sc - sr)),
            "bs_ddd_med": float(np.median(dc - dr))}


def judge(row: dict, ref: dict) -> dict:
    """The deltas against the reference and `improves` on each window (`pre_ok` is True without a long series)."""
    out = {}
    for w, p in (("full", ""), ("is", "is_"), ("oos", "oos_"), ("pre", "pre_")):
        if f"{p}sh_ir" not in row or f"{p}sh_ir" not in ref:
            continue
        dsh, ddd = row[f"{p}sh_ir"] - ref[f"{p}sh_ir"], row[f"{p}dd_ir"] - ref[f"{p}dd_ir"]
        out |= {f"{p}dsh": dsh, f"{p}ddd": ddd, f"{p}ok": bool(improves(dsh, ddd))}
    out.setdefault("pre_ok", True)
    return out


def frontier_dd(points: list[tuple[float, float]], cagr: float) -> float:
    """The drawdown of the risk-dial frontier at `cagr` (linear in the CAGR, clamped at the ends)."""
    pts = sorted(set(points))
    return float(np.interp(cagr, [p[0] for p in pts], [p[1] for p in pts]))


def verdict(row: dict, neighbors: list[dict] | None = None) -> str:
    if not row["ok"] or not row["oos_ok"]:
        return "rejected"
    plateau = all(n["ok"] for n in neighbors) if neighbors else True
    if row["bs_p_accept"] >= 0.70 and plateau and row["pre_ok"]:
        return "accepted"
    return "inconclusive"


def pick(rows: list[dict]) -> tuple[dict, list[dict]]:
    """The parameter with the highest in-sample Sharpe after tax of a parametric group (rows in grid order) and its neighbours."""
    i = int(np.argmax([r["is_sh_ir"] for r in rows]))
    return rows[i], [rows[j] for j in (i - 1, i + 1) if 0 <= j < len(rows)]


def walk_forward(rets: dict[str, pd.Series], ref: pd.Series, rf: pd.Series, first_test: int = 2015, step: int = 2) -> dict:
    """Every `step` years from `first_test`, the configuration with the highest Sharpe after tax in the past (since the start) is
    held for the next `step` years; delta Sharpe and delta drawdown of the stitched curve against the reference's."""
    R = pd.DataFrame(rets)
    X = R.sub(rf.reindex(R.index).fillna(0.0), axis=0)
    parts, picks, y = [], [], first_test
    while y <= R.index[-1].year:
        past = X.loc[:f"{y - 1}-12-31"]
        best = (past.mean() / past.std()).idxmax()
        picks.append(f"{y}:{best}")
        parts.append(R[best].loc[f"{y}-01-01":f"{y + step - 1}-12-31"])
        y += step
    w = pd.concat(parts)
    b = ref.reindex(w.index)

    def sh(x):
        e = x - rf.reindex(x.index).fillna(0.0)
        return sharpe(e)

    def dd(x):
        q = (1 + x).cumprod()
        return float((q / q.cummax() - 1).min())

    return {"wf_dsh": sh(w) - sh(b), "wf_ddd": dd(w) - dd(b), "wf_picks": " ".join(picks)}


def classify(rows: list[dict], rets: dict[str, pd.Series], rf: pd.Series, ix: np.ndarray) -> tuple[list[dict], list[dict]]:
    """Judges every row against its reference, runs the paired bootstrap, and returns (rows with the deltas, candidates).
    A candidate is the in-sample choice of a parametric group, or any other row; `risk choice` is applied last."""
    by = {r["key"]: r for r in rows}
    ref_of = {"u": by[REF["u"]], "l": by[REF["l"]]}
    out = []
    for r in rows:
        ref = by[REF["u"]] if (r["version"] == "u") else by[REF["l"]]
        row = {**r, **judge(r, ref), **paired(rets[r["key"]], rets[ref["key"]], rf, ix)}
        out.append(row)
    idx = {r["key"]: r for r in out}
    groups: dict[tuple, list[dict]] = {}
    for r in out:
        groups.setdefault((r["family"], r["group"], r["version"]), []).append(r)
    cands = []
    for (fam, grp, v), rs in groups.items():
        if rs[0]["parametric"]:
            c, ng = pick(rs)
            wf = walk_forward({x["key"]: rets[x["key"]] for x in rs}, rets[ref_of[v]["key"]], rf)
            cands.append({**c, **wf, "neighbors_ok": f"{sum(n['ok'] for n in ng)}/{len(ng)}", "verdict": verdict(c, ng)})
        else:
            cands += [{**x, "neighbors_ok": "n/a", "verdict": verdict(x)} for x in rs]
    for c in cands:
        if c["verdict"] in ("accepted", "inconclusive"):
            v = c["version"]
            ref = ref_of[v]
            pts = [(x["cagr_ir"], x["dd_ir"]) for x in out
                   if x["family"] == "F2" and (x["group"] == "remap" or (x["group"] == "cash" and x["version"] == v))]
            pts.append((ref["cagr_ir"], ref["dd_ir"]))
            less = c["exposure"] < 0.95 * ref["exposure"]
            shallower = c["dd_ir"] - frontier_dd(pts, c["cagr_ir"]) >= 0.01
            if less and not shallower:
                c["verdict"] = "risk choice"
    return out, cands


# ---------------------------------------------------------------- hypotheses
def _row(rows: list[dict], name: str) -> dict:
    return next(r for r in rows if r["key"] == NAMED[name])


def verdicts(rows: list[dict], cands: list[dict], gates_passed: int, perturb: dict, synth: dict, bars: dict = META["bars"]) -> dict:
    """{H: {pass, measured}} from the judged rows and the robustness results; the registered bars are `meta.yaml`'s."""
    n = lambda name, k: _row(rows, name)[k]  # noqa: E731
    out = {}
    b = bars["h1"]
    m = {p: {"sh": n("M4X", f"{pre}sh_ir") - n("CONST", f"{pre}sh_ir"), "dd": n("M4X", f"{pre}dd_ir") - n("CONST", f"{pre}dd_ir")}
         for p, pre in (("real", ""), ("long", "long_"))}
    out["H1"] = {"pass": all(m[p]["sh"] >= b["sharpe_min"] and m[p]["dd"] >= b["dd_points_min"] / 100 for p in m), "measured": m}
    b = bars["h2"]
    acc = [c["key"] for c in cands if c["verdict"] == "accepted" and c["version"] == b["version"] and c["family"] in b["families"]]
    out["H2"] = {"pass": len(acc) <= b["accepted_max"], "measured": {"accepted": acc}}
    b = bars["h3"]
    lam = sorted((r for r in rows if r["group"] == "remap"), key=lambda r: float(r["param"]))
    rng = max(r["sh_ir"] for r in lam) - min(r["sh_ir"] for r in lam)
    deeper = all(a["dd_ir"] - c["dd_ir"] >= -b["dd_deeper_tolerance"] for a, c in zip(lam, lam[1:]))   # higher lambda: deeper
    out["H3"] = {"pass": rng <= b["sharpe_range_max"] and deeper, "measured": {"sharpe_range": rng, "deeper_each_step": deeper}}
    b = bars["h4"]
    wo = {r["param"]: r["sh_ir"] - n("M4X", "sh_ir") for r in rows if r["group"] == "without" and r["version"] == "l"}
    out["H4"] = {"pass": wo["R2"] <= -b["sharpe_fall_min"] and wo["R2"] == min(wo.values()), "measured": wo}
    b = bars["h5"]
    d = {"dsh": n("M4U", "sh_ir") - n("M4X", "sh_ir"), "ddd": n("M4U", "dd_ir") - n("M4X", "dd_ir")}
    out["H5"] = {"pass": abs(d["dsh"]) <= b["sharpe_abs_max"] and abs(d["ddd"]) <= b["dd_abs_max"], "measured": d}
    b = bars["h6"]
    eras = {t: n("M4U_ZROZ", f"era_{t}_sh_ir") - n("M4U", f"era_{t}_sh_ir") for t in ERAS}
    d = {"real": n("M4U_ZROZ", "sh_ir") - n("M4U", "sh_ir"), "long": n("M4U_ZROZ", "long_sh_ir") - n("M4U", "long_sh_ir"), "eras": eras}
    out["H6"] = {"pass": d["real"] >= b["sharpe_min"] and d["long"] >= b["sharpe_min"] and min(eras.values()) >= b["era_sharpe_min"],
                 "measured": d}
    b = bars["h7"]
    d = {p: {"dsh": n("M4UX", f"{pre}sh_ir") - n("M4U_ZROZ", f"{pre}sh_ir"), "ddd": n("M4UX", f"{pre}dd_ir") - n("M4U_ZROZ", f"{pre}dd_ir")}
         for p, pre in (("real", ""), ("long", "long_"))}
    out["H7"] = {"pass": all(abs(x["dsh"]) <= b["sharpe_abs_max"] and abs(x["ddd"]) <= b["dd_abs_max"] for x in d.values()), "measured": d}
    b = bars["h8"]
    d = {"real_cagr": n("NOHEDGE", "cagr_ir") - n("M4UX", "cagr_ir"), "long_cagr": n("NOHEDGE", "long_cagr_ir") - n("M4UX", "long_cagr_ir"),
         "bear22_worse": n("M4UX", "q_bear22") - n("NOHEDGE", "q_bear22")}
    out["H8"] = {"pass": abs(d["real_cagr"]) <= b["cagr_abs_max"] and abs(d["long_cagr"]) <= b["cagr_abs_max"]
                 and d["bear22_worse"] >= b["bear22_worse_min"], "measured": d}
    out["H9"] = {"pass": gates_passed <= bars["h9"]["max_passed_required"], "measured": {"passed_required": gates_passed}}
    b = bars["h10"]
    out["H10"] = {"pass": perturb["share_ge"] <= b["share_ge_max"] and perturb["median_delta"] < b["median_delta_max"], "measured": perturb}
    out["H11"] = {"pass": synth["p_m4ux_gt_m4x"] >= bars["h11"]["p_min"], "measured": synth}
    return out
