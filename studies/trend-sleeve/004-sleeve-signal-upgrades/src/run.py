"""Study trend-sleeve/004: three upgrades of the 20% slice (SMA200 +-2% on SPY -> UPRO, IEF while off), each against the base slice of study portfolio/000's FINAL portfolio (P) and on the slice alone (S), after the
15% tax with the final liquidation: a window that follows the volatility (the 45 dynamic rules and the 50-cell map of vehicles and windows), TAT-SMA200-MACRO and the legacy's other seven
configurations, and Octa Price K6 beside a parallel slice. The paired difference against the base, the Reality Check and the SPA, the seven gates on the difference, the frozen swap rule,
the relative wealth to SPY, the robustness and the legacy's own numbers.

`uv run python studies/trend-sleeve/004-sleeve-signal-upgrades/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows, costs and the family come from meta.yaml, written before the first
run. Study return-stacking/004's, portfolio/000's, trend-sleeve/001's, trend-sleeve/002's and trend-sleeve/003's code is loaded from their files, not copied. Nothing here writes to the database.
"""

from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_data import store
from oq_tools.core.backtest import load_prices
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.signals.trend import ma_signal
from oq_tools.validation import trials
from oq_tools.validation.gates import REQUIRED, run_gates
from oq_tools.validation.sharpe import dsr
from oq_tools.validation.spa import reality_check

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
C19, C18, C17, C15, C13 = C.load_019(), C.load_018(), C.load_017(), C.load_015(), C.load_013()
R13, R15 = C.load_run_013(), C.load_run_015()
BARS, VALIDATION, SEED = META["bars"], META["validation"], META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["tax"]["rate"]
TEST = META["tests"]
LP = META["legacy_parity"]
TOL = LP["tolerance"]
WIN = META["windows"]
RULE = META["decision_rule"]["thresholds"]
INITIAL = C13.INITIAL
FAMILY_N = trials.family_n(VALIDATION["dsr"]["family"], rows=VALIDATION["dsr"]["ledger_rows"])
SUB = "5 bps a side, after the 15% tax with the final liquidation"
LEGACY_END = str(WIN["parity_legacy"]["to"])
LAGS = {"base": 1, "same_close": 0, "d_plus_1": 2}
GATE_KEYS = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
BASE_RULE = "M|UPRO|200|sma"


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def head(eq: pd.Series, cash: pd.Series) -> dict:
    return R13.head(eq, cash)


def monthly_ret(eq: pd.Series) -> np.ndarray:
    x = eq.to_numpy(float)[C13.month_end_positions(eq.index)]
    return x[1:] / x[:-1] - 1


# ---- the signals ----------------------------------------------------------------------------------------------

class Book:
    """Every state of the study on the full history of its signal series (SPYSIM from 1885, QQQSIM from 1986), computed once, and the macro alarm and the gold state."""

    def __init__(self, px: pd.DataFrame):
        self.spy, self.qqq = px["SPYSIM"].dropna(), px["QQQSIM"].dropna()
        vxo, vix, vxn = (store.read("indicator", k) for k in ("VXOCLS", "VIX", "VXNCLS"))
        sig = {"SPY": self.spy, "QQQ": self.qqq}
        self.sig = sig
        self.metrics = {"SPY": {"VIX": C.lagged_metric(C.vix_chain(vxo, vix), self.spy.index), "RV": C.rv_metric(self.spy)},
                        "QQQ": {"VIX": C.lagged_metric(vxn, self.qqq.index), "RV": C.rv_metric(self.qqq)}}
        self.alarm = C.macro_alarm(store.read("rate", "DGS10"), store.read("rate", "DTB3"), store.read("indicator", "UNRATE"), self.spy.index)
        self.gold = ma_signal(px["GLDSIM"].dropna(), 200, enter=0.02, exit=0.02)
        self.octa = C.octa_state(self.qqq)
        self._s: dict = {}

    def base(self) -> pd.Series:
        return self.map("SPY", 200, "sma")

    def map(self, leg: str, n: int, avg: str) -> pd.Series:
        key = ("map", leg, n, avg)
        if key not in self._s:
            self._s[key] = C.map_state(self.sig[leg], n, avg)
        return self._s[key]

    def dynamic(self, leg: str, rule: str) -> pd.Series:
        key = ("dyn", leg, rule)
        if key not in self._s:
            self._s[key] = C.rule_state(self.sig[leg], rule, self.metrics[leg])
        return self._s[key]


def on(state: pd.Series, idx: pd.DatetimeIndex) -> pd.Series:
    """A state put on the sessions of a ruler (forward-filled, 0 before it starts)."""
    return state.reindex(state.index.union(idx)).ffill().reindex(idx).fillna(0).astype(int)


# ---- the frames and the rulers ----------------------------------------------------------------------------------

def extra_returns(px: pd.DataFrame) -> dict:
    """Daily returns on the full history of the columns the study adds to a frame: SSO, QLD, TQQQ and ZROZ (the real fund from its launch on the simulation less the stated expense ratio before
    it), gold (GLDSIM) and managed futures (KMLMSIM up to 2000-01-03, DBMFSIM after)."""
    p3, er = C13.load_003(), META["costs"]["er"]
    out = {}
    for col in ("SSO", "QLD", "TQQQ", "ZROZ"):
        sim = px[f"{col}SIM"].dropna().pct_change()
        out[col] = p3.splice(px[col].dropna(), p3.less_er(sim, er[col] / 100)).pct_change()
    out["GLD"] = px["GLDSIM"].dropna().pct_change()
    kml, dbm = px["KMLMSIM"].dropna().pct_change(), px["DBMFSIM"].dropna().pct_change()
    both = kml.index.union(dbm.index)
    mf = kml.reindex(both).where(both <= pd.Timestamp("2000-01-03"), dbm.reindex(both))
    out["MF"] = mf.loc[kml.index[0]:]
    return out


def with_extras(f: pd.DataFrame, ex: dict) -> pd.DataFrame:
    """The frame `f` plus the extra columns that have a return on every session after its first (rebased to 1 on the first); a column that starts later is left out of that frame."""
    g = f.copy()
    for col, r in ex.items():
        x = r.reindex(f.index)
        if x.iloc[1:].notna().all() and len(x) > 1:
            x = x.copy()
            x.iloc[0] = 0.0
            g[col] = (1.0 + x).cumprod()
    return g


def alone_frame(px: pd.DataFrame, start: str, end: str | None = None) -> pd.DataFrame:
    """Study return-stacking/004's `long_frame` (SPY, CASH, UPRO, IEF; UPRO and IEF less their ratios before launch) from the first session on or after `start` to `end`, rebased to 1; TBILL is CASH."""
    f = C13.long_frame(px, upro_er=True)[["SPY", "CASH", "UPRO", "IEF"]].loc[pd.Timestamp(start):None if end is None else pd.Timestamp(end)].dropna()
    f = f / f.iloc[0]
    f["TBILL"] = f["CASH"]
    return f


def cut(f: pd.DataFrame, start: str | None, end: str | None) -> pd.DataFrame:
    g = f.loc[None if start is None else pd.Timestamp(str(start)):None if end is None else pd.Timestamp(str(end))]
    return g / g.iloc[0]


class Env:
    """What a rule reads from its ruler: the sessions, the daily returns of the funds, the book's states on those sessions and a cache of the inverse-volatility weights."""

    def __init__(self, f: pd.DataFrame, book: Book):
        self.idx, self.book = f.index, book
        self.ret = f.pct_change().fillna(0.0)
        self._iv: dict = {}

    def st(self, state: pd.Series) -> pd.Series:
        return on(state, self.idx)

    def alarm(self) -> pd.Series:
        return self.book.alarm.reindex(self.idx).ffill().fillna(1).astype(int)

    def iv(self, key, wa: pd.DataFrame, wb: pd.DataFrame) -> pd.Series:
        """The inverse-volatility weight of the leg `wa` against the leg `wb` (study trend-sleeve/001's `iv_weight`, 756 sessions, read at each month end and traded one session later)."""
        if key not in self._iv:
            self._iv[key] = C17.iv_weight(C.leg_returns(wa, self.ret), C.leg_returns(wb, self.ret), 756)
        return self._iv[key]


# ---- the rules: name -> a function (env, lag) -> the target weights of the slice ------------------------------------

def vehicle_weights(env: Env, vehicle: str, state: pd.Series, lag: int) -> pd.DataFrame:
    return C.slice_weights(C.held(env.st(state), lag), C.ON_ASSET[vehicle], "IEF")


def tat_weights(env: Env, lag: int, vehicle: str = "UPRO") -> pd.DataFrame:
    return vehicle_weights(env, vehicle, env.book.base(), lag)


def macro_weights(env: Env, lag: int, on_: str = "UPRO", off_calm: str = "SPY") -> pd.DataFrame:
    h = C.held(env.st(env.book.base()), lag)
    a = env.alarm().shift(lag, fill_value=1).astype(float)
    return C.macro_weights(h, a, on_, off_calm, "IEF")


def with_mfgold(env: Env, lag: int, kind: str, name: str) -> pd.DataFrame:
    """The base slice or MACRO in parallel with managed futures and gold half and half, at the inverse-volatility weight (IV) or half and half."""
    a = tat_weights(env, lag) if kind == "TAT" else macro_weights(env, lag)
    b = C.div_leg("D4", env.idx, pd.Series(0.0, env.idx), pd.Series(0.0, env.idx))
    if name.endswith("IV"):
        return C.parallel(env.iv(("B", kind, lag), a, b), a, b)
    return C.parallel(0.5, a, b)


def macro_config(env: Env, lag: int, name: str) -> pd.DataFrame:
    if name == "TAT":
        return tat_weights(env, lag)
    if name == "SSO":
        return tat_weights(env, lag, "SSO")
    if name == "SPY>TQQQ":
        return tat_weights(env, lag, "SPY>TQQQ")
    if name == "MACRO":
        return macro_weights(env, lag)
    if name == "MACRO-UPRO":
        return macro_weights(env, lag, "UPRO", "UPRO")
    if name == "MACRO-TQQQ":
        return macro_weights(env, lag, "TQQQ", "SPY")
    if name == "TAT+MFGLD-IV":
        return with_mfgold(env, lag, "TAT", name)
    if name == "TAT50+MFGLD50":
        return with_mfgold(env, lag, "TAT", name)
    if name == "MACRO+MFGLD-IV":
        return with_mfgold(env, lag, "MACRO", name)
    raise ValueError(f"unknown configuration {name!r}")


def octa_weights(env: Env, lag: int, leg: str, name: str) -> pd.DataFrame:
    """Octa on `leg` (QLD or TQQQ): alone, beside a parallel slice at a fixed weight or at IV36, the T-bill control at a fixed weight, or the matched control of an IV36 combination
    ('D0_IV36_<slice>': the same variable weight, T-bills)."""
    ho = C.held(env.st(env.book.octa), lag)
    wo = C.octa_leg(ho, leg)
    if name == "OCTA":
        return C.slice_weights(ho, leg, "ZROZ")
    hb, hg = C.held(env.st(env.book.base()), lag), C.held(env.st(env.book.gold), lag)
    if name.startswith("D0_IV36_"):
        d = name.rsplit("_", 1)[1]
        return C.parallel(env.iv(("C", leg, lag, d), wo, C.div_leg(d, env.idx, hb, hg)), wo, C.div_leg("D0", env.idx, hb, hg))
    d, _, w = name.partition("_")
    leg_b = C.div_leg(d, env.idx, hb, hg)
    if w == "IV36":
        return C.parallel(env.iv(("C", leg, lag, d), wo, leg_b), wo, leg_b)
    return C.parallel(int(w) / 100, wo, leg_b)


def rule_weights(env: Env, rule: str, lag: int) -> pd.DataFrame:
    """The target weights of the slice for a named rule: `M|vehicle|window|average` (the map), `D|vehicle|rule` (a dynamic window), `B|config` (the legacy's eight), `O|leg|config` (Octa) and
    `A|D4` (managed futures and gold alone)."""
    kind, *rest = rule.split("|")
    if kind == "M":
        v, n, a = rest
        return vehicle_weights(env, v, env.book.map(C.LEG[v], int(n), a), lag)
    if kind == "D":
        v, r = rest
        return vehicle_weights(env, v, env.book.dynamic(C.LEG[v], r), lag)
    if kind == "B":
        return macro_config(env, lag, rest[0])
    if kind == "O":
        return octa_weights(env, lag, rest[0], rest[1])
    if kind == "A" and rest == ["D4"]:
        return C.div_leg("D4", env.idx, pd.Series(0.0, env.idx), pd.Series(0.0, env.idx))
    raise ValueError(f"unknown rule {rule!r}")


class Ruler:
    """One ruler: a fund frame, the weights of every rule asked for and a cache of curves through study return-stacking/004's simulator (study trend-sleeve/003's `curve`, with the final liquidation). A portfolio holds study
    portfolio/000's FINAL weights and a 20% slice; the slice alone holds 100%."""

    def __init__(self, tag: str, kind: str, f: pd.DataFrame, book: Book):
        self.tag, self.kind, self.f, self.book = tag, kind, f, book
        self.idx, self.cash, self.spy = f.index, f["TBILL"], f["SPY"]
        self.env = Env(f, book)
        self.base = dict(R15.BASE_F) if kind == "portfolio" else {}
        self.weight = 0.20 if kind == "portfolio" else 1.0
        self._c: dict = {}
        self._w: dict = {}

    def sliced(self, start: str) -> "Ruler":
        g = cut(self.f, start, None)
        return Ruler(f"{self.tag}@{start}", self.kind, g, self.book)

    def can(self, rule: str) -> bool:
        try:
            w = self.slice_w(rule, 1)
        except KeyError:
            return False
        return set(w.columns) <= set(self.f.columns)

    def slice_w(self, rule: str, lag: int) -> pd.DataFrame:
        key = (rule, lag)
        if key not in self._w:
            self._w[key] = rule_weights(self.env, rule, lag)
        return self._w[key]

    def curves(self, rule: str, *, lag: int = 1, cost: float = COST) -> C19.Curves:
        key = (rule, lag, cost)
        if key not in self._c:
            w = C.compose(self.slice_w(rule, lag), self.base, self.weight)
            if (w.sum(axis=1) - 1.0).abs().max() > 1e-9:
                raise ValueError(f"the weights of {rule} do not sum to 1 on {self.tag}")
            self._c[key] = C19.curve(w, self.f, cost, tax=TAX)
        return self._c[key]

    def pre(self, rule: str, **kw) -> pd.Series:
        return self.curves(rule, **kw).gross

    def after(self, rule: str, **kw) -> pd.Series:
        return self.curves(rule, **kw).after_tax

    def deferred(self, rule: str, **kw) -> pd.Series:
        return self.curves(rule, **kw).net

    def spy_curve(self) -> pd.Series:
        return INITIAL * self.spy / self.spy.iloc[0]

    def held(self, state: pd.Series) -> pd.Series:
        return C13.position(self.env.st(state), 2)


def build_rulers(px: pd.DataFrame, book: Book, funds: pd.DataFrame, ex: dict, *, end: str | None = None) -> dict[str, Ruler]:
    """The rulers `S|MAIN`, `P|MAIN`, `S|LONG`, `P|LONG` and `S|OOS` (the last only up to 1999-12-31), to the end of the database or to `end`."""
    out = {}
    long_p = R15.long_funds(px, str(WIN["LONG"]["from"]), end, 1.0)
    specs = {"S|MAIN": ("slice_alone", alone_frame(px, str(WIN["MAIN"]["from"]), end)), "P|MAIN": ("portfolio", cut(funds, str(WIN["MAIN"]["from"]), end)),
             "S|LONG": ("slice_alone", alone_frame(px, str(WIN["LONG"]["from"]), end)), "P|LONG": ("portfolio", cut(long_p, str(WIN["LONG"]["from"]), end)),
             "S|OOS": ("slice_alone", alone_frame(px, str(WIN["OOS"]["from"]), str(WIN["OOS"]["to"])))}
    for tag, (kind, f) in specs.items():
        out[tag] = Ruler(tag, kind, with_extras(f, ex), book)
    return out


# ---- the gates ------------------------------------------------------------------------------------------------

def gates_of(eq: pd.Series, rerun, mat: np.ndarray) -> dict:
    """The seven gates on `eq` (DSR with the family's n, and the deflated Sharpe at the other registered n's and at the n of Octa's family of origin, for reference)."""
    cfg = {k: v for k, v in VALIDATION.items() if k in GATE_KEYS}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = run_gates(eq, config=cfg, seed=SEED, rerun=rerun, pbo_returns=mat)
    required = {k: bool(g["passes"].get(k, False)) for k in REQUIRED}
    rets = eq.dropna().pct_change().dropna()
    ns = [*VALIDATION["dsr_also_at_n"], VALIDATION["dsr_origin_family"]["n"]]
    return {"passes": {k: bool(v) for k, v in g["passes"].items()}, "required": required, "required_passed": int(sum(required.values())), "overall_pass": all(required.values()),
            "all_passed": int(sum(bool(v) for v in g["passes"].values())), "dsr_p_at_n": {str(n): float(dsr(rets, n)["p_value"]) for n in ns},
            "detail": {"pbo": float(g["gates"]["pbo"]["pbo"]), "dsr_p_family": float(g["gates"]["dsr"]["p_value_family"]), "bootstrap_sharpe": float(g["gates"]["bootstrap"]["sharpe"]),
                       "bootstrap_ci": [float(g["gates"]["bootstrap"]["ci_low"]), float(g["gates"]["bootstrap"]["ci_high"])], "walk_forward": [int(g["gates"]["walk_forward"]["positive_windows"]), int(g["gates"]["walk_forward"]["n_windows"])],
                       "cost_stress": {k: float(v) for k, v in g["gates"]["cost_stress"]["sharpe_by_multiplier"].items()}}}


def family_gates(R: Ruler, rules: list[str], base: str, *, lag: int = 1, pbo_rules: list[str] | None = None) -> dict:
    """The gates of each rule on the curve of its daily log-return difference over `base` (before tax, 5 bps), the PBO over `pbo_rules` (default: the base and the rules)."""
    cols = pbo_rules or [base, *rules]
    mat = np.column_stack([R.pre(r, lag=lag).pct_change().fillna(0.0).to_numpy() for r in cols])
    return {r: gates_of(C17.diff_equity(R.pre(r, lag=lag), R.pre(base, lag=lag)), lambda m, r=r: C17.diff_equity(R.pre(r, lag=lag, cost=COST * m), R.pre(base, lag=lag, cost=COST * m)), mat)
            for r in rules}


# ---- a ruler's numbers ----------------------------------------------------------------------------------------

def window_crises(eq: pd.Series) -> dict:
    out = {}
    for k, (a, b) in WIN["crises"].items():
        x = eq.loc[str(a):str(b)]
        out[str(k)] = None if len(x) < 5 or x.index[0] > pd.Timestamp(str(a)) + pd.Timedelta(days=10) or x.index[-1] < pd.Timestamp(str(b)) - pd.Timedelta(days=10) else R15.window_mdd(eq, str(a), str(b))
    return out


def moves_per_year(w: pd.DataFrame) -> float:
    """Days a year on which the target weights move (a switch of the state, a monthly change of an inverse-volatility weight)."""
    years = (w.index[-1] - w.index[0]).days / 365.25
    return float(((w.diff().abs().sum(axis=1) > 1e-9).iloc[1:].sum()) / years)


def block(R: Ruler, rules: list[str], base: str, *, lag: int = 1, crises: bool = True) -> dict:
    """Each rule after tax with the final liquidation: the headline, the Sortino, the drawdowns, the worst year, the moves a year; and against `base` the average yearly gain (after tax, before tax
    and with the tax deferred), the drawdown gap, the Sharpe and Sortino gaps and P(ends ahead) (the same resampled months for every rule)."""
    names = [base, *[r for r in rules if r != base]]
    nets, pres = {r: R.after(r, lag=lag) for r in names}, {r: R.pre(r, lag=lag) for r in names}
    ex = {r: C17.monthly_excess(nets[r], R.cash) for r in names}
    others = names[1:]
    D = np.column_stack([C18.log_diff_monthly(nets[r], nets[base]) for r in others]) if others else None
    P = C18.p_beats(D, paths=TEST["bootstrap"]["paths"], block=TEST["bootstrap"]["mean_block_months"], seed=SEED) if others else []
    rows = {}
    for r in names:
        h = head(nets[r], R.cash)
        row = {**h, "sortino": C.sortino_of(ex[r]), "calmar": h["cagr"] / abs(h["max_drawdown"]), "cagr_pre": head(pres[r], R.cash)["cagr"], "cagr_deferred": head(R.deferred(r, lag=lag), R.cash)["cagr"],
               "worst_year": float(R15.calendar_returns(nets[r]).min()), "growth_10k": float(nets[r].iloc[-1]), "moves_per_year": moves_per_year(R.slice_w(r, lag))}
        if crises:
            row["crises"] = window_crises(nets[r])
        if r != base:
            i = others.index(r)
            row["delta"], row["p"] = C18.delta_annual(D[:, i]), float(P[i])
            row["delta_gross"] = C18.delta_annual(C18.log_diff_monthly(pres[r], pres[base]))
            row["delta_mdd"] = h["max_drawdown"] - rows[base]["max_drawdown"]
            row["d_sharpe"] = row["sharpe_post"] - rows[base]["sharpe_post"]
            row["d_sortino"] = row["sortino"] - rows[base]["sortino"]
        rows[r] = row
    return {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "sessions": int(len(R.idx)), "months": int(len(ex[base])), "kind": R.kind, "base": base, "rules": names, "rows": rows}


def spa_of(R: Ruler, rules: list[str], refs, lag: int = 1) -> dict:
    """The Reality Check and the SPA on the monthly return differences of `rules` over `refs` (one rule for all, or a dict rule -> its reference), one column per rule."""
    ref = (lambda r: refs) if isinstance(refs, str) else (lambda r: refs[r])
    Ds = np.column_stack([monthly_ret(R.after(r, lag=lag)) - monthly_ret(R.after(ref(r), lag=lag)) for r in rules])
    sp = reality_check(Ds, resamples=TEST["spa"]["resamples"], block_mean=TEST["spa"]["mean_block_months"], seed=SEED)
    return {"N": sp["N"], "T": sp["T"], "rc_p": sp["rc_p"], "spa_p": sp["spa_p"], "best": rules[sp["k_best"]], "resamples": TEST["spa"]["resamples"]}


def sharpe_of_rule(R: Ruler, rule: str, lag: int = 1) -> float:
    return C17.sharpe_of(C17.monthly_excess(R.after(rule, lag=lag), R.cash))


# ---- A: the window that follows the volatility ---------------------------------------------------------------------

def a_rules() -> tuple[list[str], list[str], dict]:
    maps = [f"M|{v}|{n}|{a}" for v, n, a in C.map_rules()]
    dyn = [f"D|{v}|{r}" for v, r in C.dynamic_rules()]
    fixed = {d: f"M|{d.split('|')[1]}|200|sma" for d in dyn}
    return maps, dyn, fixed


def direction_stats(R: Ruler) -> dict:
    """On a ruler, for each direction, the gap of every dynamic rule (that the ruler can hold, with its fixed SMA200 on the same vehicle) in Sharpe and in CAGR to that fixed one: the median, the
    share above zero and the count."""
    _, dyn, fixed = a_rules()
    out = {}
    for d in C.DIRECTIONS:
        gs, gc = [], []
        for r in dyn:
            if C.direction_of(r.split("|")[2]) != d or not (R.can(r) and R.can(fixed[r])):
                continue
            gs.append(sharpe_of_rule(R, r) - sharpe_of_rule(R, fixed[r]))
            gc.append(C18.delta_annual(C18.log_diff_monthly(R.after(r), R.after(fixed[r]))))
        out[d] = {"n": len(gs), "median_d_sharpe": float(np.median(gs)) if gs else None, "share_positive": float(np.mean(np.array(gs) > 0)) if gs else None,
                  "median_d_cagr": float(np.median(gc)) if gc else None, "share_cagr_positive": float(np.mean(np.array(gc) > 0)) if gc else None}
    return out


def a_core(rulers: dict) -> dict:
    """The blocks of A on S and P (MAIN): the 50 cells of the map and the 45 dynamic rules; the gaps to the fixed SMA200 of the same vehicle; the SPAs; the directions on every window."""
    maps, dyn, fixed = a_rules()
    out = {"blocks": {}, "gap": {}}
    for tag in ("S|MAIN", "P|MAIN"):
        R = rulers[tag]
        b = block(R, [*maps, *dyn], BASE_RULE)
        out["blocks"][tag] = b
        gaps = {}
        for r in dyn:
            f = fixed[r]
            gaps[r] = {"d_sharpe": b["rows"][r]["sharpe_post"] - b["rows"][f]["sharpe_post"], "d_cagr": C18.delta_annual(C18.log_diff_monthly(R.after(r), R.after(f))), "d_cagr_vs_base": b["rows"][r]["delta"]}
        out["gap"][tag] = gaps
        dirs = {d: [r for r in dyn if C.direction_of(r.split("|")[2]) == d] for d in C.DIRECTIONS}
        out.setdefault("spa", {})[tag] = {"A": spa_of(R, dirs["A"], fixed), "B": spa_of(R, dirs["B"], fixed), "dynamic_vs_base": spa_of(R, dyn, BASE_RULE),
                                         "map_vs_base": spa_of(R, [m for m in maps if m != BASE_RULE], BASE_RULE)}
    out["directions"] = {tag: direction_stats(rulers[tag]) for tag in ("S|MAIN", "P|MAIN", "S|LONG", "P|LONG", "S|OOS")}
    return out


def a_gates_and_decision(rulers: dict, core_a: dict) -> dict:
    maps, dyn, fixed = a_rules()
    R = rulers["P|MAIN"]
    g = family_gates(R, dyn, BASE_RULE)
    rows = core_a["blocks"]["P|MAIN"]["rows"]
    dec = {}
    for r in dyn:
        row = {"p_cagr": rows[r]["p"], "gates": g[r]["passes"], "mdd_gap": rows[r]["delta_mdd"]}
        dec[r] = {**row, **C.decide(row, RULE), "required_passed": g[r]["required_passed"], "all_passed": g[r]["all_passed"]}
    best = max(dyn, key=lambda r: rows[r]["p"])
    return {"gates": g, "decision": dec, "swap": [r for r, v in dec.items() if v["swap"]], "best_p": best, "gates_max": max(v["all_passed"] for v in g.values())}


def a_extras(px: pd.DataFrame, book: Book, rulers: dict) -> dict:
    """H4: of the sessions of MAIN with the VIX above its expanding 90th percentile, the share on which the base state is off; and the share of days on which each dynamic state differs from the base's."""
    R = rulers["P|MAIN"]
    b = BARS["h4"]
    st = book.base()
    m = book.metrics["SPY"]["VIX"]
    p = m.expanding(min_periods=b["min_obs"]).quantile(b["percentile"])
    tense = ((m > p) & p.notna()).loc[R.idx[1]:]
    off = (st.loc[R.idx[1]:] == 0)
    out = {"tense_days": int(tense.sum()), "off_days": int((off & tense).sum()), "share": float((off & tense).sum() / tense.sum()), "from": str(R.idx[1].date())}
    _, dyn, _ = a_rules()
    base_st = R.env.st(st).loc[R.idx[1]:]
    out["state_differs"] = {r: float((R.env.st(book.dynamic(C.LEG[r.split("|")[1]], r.split("|")[2])).loc[R.idx[1]:] != R.env.st(book.base()).loc[R.idx[1]:]).mean()) for r in dyn
                            if C.LEG[r.split("|")[1]] == "SPY"}
    out["base_on_share"] = float(base_st.mean())
    return out


# ---- B: the adoption of TAT-SMA200-MACRO ---------------------------------------------------------------------------

def b_core(rulers: dict, tags=("S|MAIN", "P|MAIN", "S|LONG", "S|OOS"), boot_sortino: bool = True) -> dict:
    """The legacy's eight configurations against the base TAT on each ruler that can hold them: the block, and on the slice alone the bootstrap of the Sortino and of the CAGR."""
    out = {}
    for tag in tags:
        R = rulers[tag]
        names = [f"B|{c}" for c in C.MACRO_CONFIGS if R.can(f"B|{c}")]
        b = block(R, names, "B|TAT", crises=tag.endswith("MAIN"))
        if boot_sortino and tag.startswith("S"):
            ex = {r: C17.monthly_excess(R.after(r), R.cash) for r in b["rules"]}
            for r in b["rules"][1:]:
                b["rows"][r]["p_sortino"] = C.sortino_p(ex[r], ex["B|TAT"], paths=TEST["bootstrap"]["paths"], mean_block=TEST["bootstrap"]["mean_block_months"], seed=SEED)
        out[tag] = b
    return out


def alarm_block(rulers: dict, book: Book) -> dict:
    """The macro alarm on MAIN: the share of sessions on, the state on the last session, and the episodes in which MACRO sits in SPY where the base sits in IEF (how many gained)."""
    R = rulers["S|MAIN"]
    al = R.env.alarm()
    held_s = R.held(book.base())
    spy_r, ief_r = R.env.ret["SPY"], R.env.ret["IEF"]
    ep = C.episodes_of_alarm(held_s, al.shift(2, fill_value=1), spy_r, ief_r)
    return {"share_on": float(al.mean()), "last_session": str(al.index[-1].date()), "last_state": int(al.iloc[-1]), "episodes": int(len(ep)), "episodes_gained": int((ep["gain"] > 0).sum()),
            "episode_days_median": float(ep["days"].median()) if len(ep) else None, "gain_sum_log": float(np.log1p(ep["gain"]).sum()) if len(ep) else 0.0,
            "off_days": int((held_s == 0).sum()), "off_days_alarm_off": int(((held_s == 0) & (al.shift(2, fill_value=1) == 0)).sum()), "unrate_last": str(store.read("indicator", "UNRATE").dropna().index[-1].date())}


def b_gates(rulers: dict) -> dict:
    out = {}
    for tag in ("S|MAIN", "P|MAIN"):
        R = rulers[tag]
        names = [f"B|{c}" for c in C.MACRO_CONFIGS if c != "TAT"]
        out[tag] = family_gates(R, names, "B|TAT")
    return out


# ---- C: Octa K6 beside a parallel slice --------------------------------------------------------------------------

def monthly_comp(r: pd.Series) -> pd.Series:
    return (1.0 + r).groupby(r.index.to_period("M")).prod() - 1.0


def window_return(r: pd.Series, a: str, b: str) -> float:
    lv = (1.0 + r).cumprod()
    return float(lv.loc[:str(b)].iloc[-1] / lv.loc[:str(a)].iloc[-1] - 1)


def octa_screen(R: Ruler, book: Book, leg: str, lag: int) -> dict:
    """Octa against each parallel slice, gross of cost and tax, on the ruler's sessions: the monthly correlation, the rolling 36-month one (min, median, max), the correlation and the slice's mean
    return in Octa's worst 10% of months, the slice's annual return on the sessions Octa is on and off, and the four crises."""
    idx = R.idx
    ho, hb, hg = (C.held(R.env.st(s), lag) for s in (book.octa, book.base(), book.gold))
    r_o = C.leg_returns(C.octa_leg(ho, leg), R.env.ret)
    mo = monthly_comp(r_o)
    worst = mo <= mo.quantile(0.10)
    on_days = ho.shift(1, fill_value=0) == 1
    ann = lambda x: float(np.expm1(np.log1p(x).mean() * C.load_013().TRADING_DAYS))  # noqa: E731
    out = {"octa": {"worst10_mean": float(mo[worst].mean()), "crises": {k: window_return(r_o, str(a), str(b)) for k, (a, b) in WIN["crises"].items()}}}
    for d in C.SLICES:
        r_d = C.leg_returns(C.div_leg(d, idx, hb, hg), R.env.ret)
        md = monthly_comp(r_d)
        roll = mo.rolling(36).corr(md).dropna()
        out[d] = {"corr": float(mo.corr(md)), "corr36_min": float(roll.min()), "corr36_median": float(roll.median()), "corr36_max": float(roll.max()), "corr_worst10": float(mo[worst].corr(md[worst])),
                  "mean_in_octa_worst10": float(md[worst].mean()), "ann_when_octa_on": ann(r_d[on_days]), "ann_when_octa_off": ann(r_d[~on_days]),
                  "crises": {k: window_return(r_d, str(a), str(b)) for k, (a, b) in WIN["crises"].items()}}
    return out


def octa_calibration(px: pd.DataFrame, book: Book) -> dict:
    """The legacy's check of Octa alone on the simulated funds, 1986-01-03 to 2026-04-17, no cost or tax, the same close (the state of t earns from t + 1): CAGR, maximum drawdown and the daily Sharpe
    with a zero risk-free rate."""
    h = book.octa.shift(1, fill_value=0)
    out = {}
    for leg in ("QLD", "TQQQ"):
        r = px[f"{leg}SIM"].pct_change().where(h.reindex(px[f"{leg}SIM"].index) == 1, px["ZROZSIM"].pct_change()).loc["1986-01-03":"2026-04-17"].dropna()
        eq = (1.0 + r).cumprod()
        years = (eq.index[-1] - eq.index[0]).days / 365.25
        out[leg] = {"cagr": float(eq.iloc[-1] ** (1 / years) - 1), "max_drawdown": float((eq / eq.cummax()).min() - 1), "daily_sharpe_rf0": float(r.mean() / r.std() * np.sqrt(252)),
                    "from": str(eq.index[0].date()), "to": str(eq.index[-1].date())}
    return out


def c_core(rulers: dict, book: Book, px: pd.DataFrame, *, vs_base: bool = True) -> dict:
    """Octa on QLD and on TQQQ, the same close and one session later: the 30 configurations (and the five matched controls) on the slice alone (MAIN and LONG), the paired Sharpe test of each combination
    against its T-bill control, the legacy's recommendation, the post-hoc tests against the parallel slice alone, the screening and the gates in the legacy's absolute form; and, one session later, the
    30 configurations against the base on the slice alone and in the portfolio."""
    S, SL, P = rulers["S|MAIN"], rulers["S|LONG"], rulers["P|MAIN"]
    names, matched = C.octa_config_names(), [f"D0_IV36_{d}" for d in C.SLICES]
    combos = [n for n in names if n[:2] in C.SLICES and not n.startswith("D0")]
    out = {"cases": {}, "vs_base": {}}
    boot = TEST["bootstrap"]
    for leg in ("QLD", "TQQQ"):
        rulesP = [f"O|{leg}|{n}" for n in names]
        for lname in ("same_close", "base"):
            lag = LAGS[lname]
            rules = [f"O|{leg}|{n}" for n in [*names, *matched]]
            bm, bl = block(S, rules, rules[0], lag=lag), block(SL, rules, rules[0], lag=lag, crises=False)
            ex = {r: C17.monthly_excess(S.after(r, lag=lag), S.cash) for r in [*rules, "A|D4"]}
            exl = {r: C17.monthly_excess(SL.after(r, lag=lag), SL.cash) for r in [*rules, "A|D4"]}
            sh = {n: bm["rows"][f"O|{leg}|{n}"]["sharpe_post"] for n in names}
            shl = {n: bl["rows"][f"O|{leg}|{n}"]["sharpe_post"] for n in names}
            tests = {}
            for n in combos:
                a, c = f"O|{leg}|{n}", f"O|{leg}|{C.control_of(n)}"
                tests[n] = {"p": C17.sharpe_p(ex[a], ex[c], paths=boot["paths"], mean_block=boot["mean_block_months"], seed=SEED), "d_sharpe": C17.sharpe_of(ex[a]) - C17.sharpe_of(ex[c]), "control": C.control_of(n)}
            rec = C.octa_recommendation({n: t["p"] for n, t in tests.items()}, sh, shl)
            tgt = f"O|{leg}|D4_IV36"
            pr = lambda a, b, e: C17.sharpe_p(e[a], e[b], paths=boot["paths"], mean_block=boot["mean_block_months"], seed=SEED)  # noqa: E731
            post = {"vs_div_alone": {"p": pr(tgt, "A|D4", ex), "d_sharpe": C17.sharpe_of(ex[tgt]) - C17.sharpe_of(ex["A|D4"]), "p_long": pr(tgt, "A|D4", exl),
                                     "d_sharpe_long": C17.sharpe_of(exl[tgt]) - C17.sharpe_of(exl["A|D4"])},
                    "vs_octa_alone": {"p": pr(tgt, rules[0], ex), "d_sharpe": C17.sharpe_of(ex[tgt]) - C17.sharpe_of(ex[rules[0]])},
                    "div_alone": head(S.after("A|D4", lag=lag), S.cash) | {"sharpe": C17.sharpe_of(ex["A|D4"])}}
            mat = np.column_stack([S.pre(f"O|{leg}|{n}", lag=lag).pct_change().fillna(0.0).to_numpy() for n in names])
            g_abs = gates_of(S.pre(tgt, lag=lag), lambda m: S.pre(tgt, lag=lag, cost=COST * m), mat)
            iv = S.env._iv[("C", leg, lag, "D4")]
            out["cases"][f"{leg}|{lname}"] = {"lag": lag, "main": {n: {k: v for k, v in bm["rows"][f"O|{leg}|{n}"].items()} for n in [*names, *matched]}, "long": {n: bl["rows"][f"O|{leg}|{n}"] for n in [*names, *matched]},
                                              "window": bm["window"], "long_window": bl["window"], "tests": tests, "recommended": rec, "post_hoc": post, "gates_abs": g_abs,
                                              "octa_weight_mean": float(iv.iloc[1:].mean()), "screen": octa_screen(S, book, leg, lag)}
        if not vs_base:
            continue
        # one session later than the legacy's "delay 0" is the base: the base execution against the base slice, in S and P
        bs, bp = block(S, rulesP, BASE_RULE), block(P, rulesP, BASE_RULE)
        recs = {"rec": out["cases"][f"{leg}|base"]["recommended"], "target": "D4_IV36"}
        picks = list(dict.fromkeys(x for x in recs.values() if x))
        gt = family_gates(P, [f"O|{leg}|{n}" for n in picks], BASE_RULE, pbo_rules=[BASE_RULE, *rulesP]) if picks else {}
        dec = {}
        for n in picks:
            r = f"O|{leg}|{n}"
            row = {"p_cagr": bp["rows"][r]["p"], "gates": gt[r]["passes"], "mdd_gap": bp["rows"][r]["delta_mdd"]}
            dec[n] = {**row, **C.decide(row, RULE), "required_passed": gt[r]["required_passed"]}
        out["vs_base"][leg] = {"S": bs, "P": bp, "gates": gt, "decision": dec, "recommended": recs["rec"]}
    out["margin"] = C.signal_margin(C.octa_votes(book.qqq).loc[str(WIN["MAIN"]["from"]):], C.octa_slacks(book.qqq).loc[str(WIN["MAIN"]["from"]):], book.octa.loc[str(WIN["MAIN"]["from"]):])
    years = (book.octa.loc[str(WIN["MAIN"]["from"]):].index[-1] - book.octa.loc[str(WIN["MAIN"]["from"]):].index[0]).days / 365.25
    out["margin"]["switches_per_year"] = out["margin"]["switches"] / years
    out["calibration"] = octa_calibration(px, book)
    return out


# ---- robustness, relative wealth, identities -----------------------------------------------------------------------

def scenario(nets: dict, cash: pd.Series, base: str) -> dict:
    out = {}
    for r, eq in nets.items():
        h = head(eq, cash.reindex(eq.index))
        out[r] = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "sharpe_post": h["sharpe_post"]}
        if r != base:
            out[r]["delta"] = C18.delta_annual(C18.log_diff_monthly(eq, nets[base]))
    return out


def robustness(rulers: dict, prim: list[str]) -> dict:
    """The base and the primaries (the best dynamic window, MACRO, Octa's recommended combination of each leg) under 2x and 3x cost, one session later, the sub-windows, the entry dates and the tax
    deferred, on S and P."""
    out = {}
    for tag in ("S|MAIN", "P|MAIN"):
        R, o = rulers[tag], {}
        for name, kw in (("base", {}), ("cost_2x", {"cost": COST * 2}), ("cost_3x", {"cost": COST * 3}), ("d_plus_1", {"lag": 2})):
            o[name] = scenario({r: R.after(r, **kw) for r in prim}, R.cash, BASE_RULE)
        o["deferred_tax"] = scenario({r: R.deferred(r) for r in prim}, R.cash, BASE_RULE)
        o["sub_windows"] = {}
        for name, (a, b) in WIN["sub_windows"].items():
            nets = {}
            for r in prim:
                x = R.after(r).loc[str(a):None if b is None else str(b)]
                nets[r] = x / x.iloc[0]
            o["sub_windows"][name] = scenario(nets, R.cash, BASE_RULE)
        o["entries"] = {}
        for start in WIN["entry_dates"]:
            S = R.sliced(str(start))
            o["entries"][str(start)] = scenario({r: S.after(r) for r in prim}, S.cash, BASE_RULE)
        out[tag] = o
    return out


def relative_block(rulers: dict, prim: list[str]) -> dict:
    out = {}
    for tag in ("P|MAIN", "S|MAIN"):
        R = rulers[tag]
        for r in prim:
            eq, spy = R.after(r), R.spy_curve()
            out[f"{tag}:{r}"] = {"relative": relative_summary(relative_equity(eq, spy), warmup=BARS["warmup"]), "telltale": {str(h): telltale(windows(eq, spy, h, warmup=BARS["warmup"]), h) for h in (5, 10)}}
    return out


def cited_block() -> dict:
    return {k: {kk: C15.cited(v["study"], key) for kk, key in v["keys"].items()} for k, v in META["cited"].items()}


def identities(rulers: dict, book: Book, px: pd.DataFrame, a: dict, lookahead: dict) -> dict:
    spec, out = META["integrity"], {}
    for name, ruler in (("S_base_is_017", rulers["S|MAIN"]), ("FINAL_base_is_015", rulers["P|MAIN"])):
        s = spec[name]
        h = head(ruler.deferred(BASE_RULE), ruler.cash)
        row = {"ruler": ruler.tag, "tolerance": s["tolerance"]}
        for key, got in (("cagr_key", h["cagr"]), ("mdd_key", h["max_drawdown"])):
            if key in s:
                want = C15.cited(s["study"], s[key])
                row[key[:-4]] = {"this": got, "cited": want["value"], "source": want["source"], "abs_diff": abs(got - want["value"])}
        out[name] = row
    S = rulers["S|MAIN"]
    out["map_base_cell"] = {"max_abs_diff": float((S.after(BASE_RULE) - S.after("B|TAT")).abs().max()), "tolerance": 1e-12}
    env = S.env
    h = C.held(env.st(book.base()), 1)
    on_ = C.macro_weights(h, pd.Series(1.0, env.idx))
    off = C.macro_weights(h, pd.Series(0.0, env.idx))
    base_w, spy_w = C.slice_weights(h, "UPRO", "IEF"), C.slice_weights(h, "UPRO", "SPY")
    out["macro_alarm_on"] = {"max_abs_diff": float(max((on_[c] - base_w[c]).abs().max() for c in base_w.columns)), "tolerance": 1e-12}
    out["macro_alarm_off"] = {"max_abs_diff": float(max((off[c] - spy_w[c]).abs().max() for c in spy_w.columns)), "tolerance": 1e-12}
    sums = [float((R.slice_w(r, 1).sum(axis=1) - 1).abs().max()) for R in (S, rulers["P|MAIN"]) for r in ("M|UPRO|200|sma", "D|UPRO|D-cont-A-VIX", "B|MACRO", "O|QLD|D4_IV36", "O|TQQQ|D0_50")]
    out["weights_sum"] = {"max_abs_diff": max(sums), "tolerance": 1e-12}
    out["lookahead"] = lookahead
    spx = book.spy.loc["1990":]
    from oq_tools.signals.trend import sma, variable_sma
    out["variable_sma_constant"] = {"max_rel_diff": float(((variable_sma(spx, pd.Series(200.0, spx.index)) - sma(spx, 200)).abs() / sma(spx, 200)).max()), "tolerance": 1e-9}
    ns = {}
    for v in ("UPRO", "TQQQ"):
        leg = C.LEG[v]
        for kind in C.MAPS:
            for d in C.DIRECTIONS:
                m = book.metrics[leg]["VIX"]
                n = C.n_discrete(m, d) if kind == "disc" else C.n_continuous(m, d)
                ns[f"{leg}-{kind}-{d}"] = {"min": float(n.min()), "max": float(n.max()), "integer": bool((n == n.round()).all()), "warmup_200": bool((n.iloc[:C.MIN_OBS - 1] == 200).all())}
    out["window_range"] = ns
    out["octa_d0_is_tbill"] = {"columns": list(C.div_leg("D0", S.idx, pd.Series(0.0, S.idx), pd.Series(0.0, S.idx)).columns)}
    return out


def lookahead_checks(book: Book) -> dict:
    """The dynamic states recomputed on the series cut at 20 random sessions against the full series' state up to there (study trend-sleeve/001's `lookahead_cuts`)."""
    out = {}
    px = book.spy.loc["1990":]
    for rule in ("D-disc-A-VIX", "D-cont-B-VIX", "D-cont-A-RV", "D-disc-B-RV", "VIDYA200"):
        vix = book.metrics["SPY"]["VIX"]

        def fn(s, rule=rule):
            return C.rule_state(s, rule, {"VIX": vix.reindex(s.index), "RV": C.rv_metric(s)})
        out[rule] = C17.lookahead_cuts(px, fn, n=20, seed=SEED, min_len=800)
    out["octa"] = C17.lookahead_cuts(book.qqq.loc["1995":], C.octa_state, n=20, seed=SEED, min_len=400)
    return out


# ---- the legacy's own numbers ---------------------------------------------------------------------------------

def pcell(cells: list, step: str, name: str, post, got, key: str, note: str | None = None) -> None:
    R13.cell(cells, step, name, post, got, TOL[key])
    if note:
        cells[-1]["note"] = note


NOTE_TAX = "the legacy's Octa study taxed with same_year_usd; here the final liquidation"
NOTE_SERIES = "the legacy used series it downloaded; here the store's simulated QQQ, ZROZ and DBMF"
NOTE_GATES = "the gates of the portfolio's difference curve; the legacy's PBO and DSR used its own n"


def parity_block(px, book: Book, funds, ex, main: dict, t0: float) -> dict:
    """The legacy's cells against the rulers cut at its end (2026-11-20)."""
    cells: list = []
    Rp = build_rulers(px, book, funds, ex, end=LEGACY_END)
    maps, dyn, fixed = a_rules()
    dm = LP["dynamic"]
    for v in C.VEHICLES:
        b = {t: block(Rp[f"{t}|MAIN"], [f"M|{v}|200|sma"], BASE_RULE, crises=False)["rows"][f"M|{v}|200|sma"] for t in ("S", "P")}
        for t in ("S", "P"):
            for key, ours in (("cagr", "cagr"), ("max_drawdown", "max_drawdown"), ("sharpe", "sharpe_post")):
                pcell(cells, "tat-dynamic-window map", f"{v} SMA200 in {t}: {key}", dm["map"][v][t][key], b[t][ours], key)
    for n, post in dm["upro_windows_sharpe_S"].items():
        pcell(cells, "tat-dynamic-window map", f"UPRO SMA{n} in S: Sharpe", post, sharpe_of_rule(Rp["S|MAIN"], f"M|UPRO|{n}|sma"), "sharpe")
    P = Rp["P|MAIN"]
    ds = direction_stats(P)
    for d in C.DIRECTIONS:
        post = dm["directions_P_main"][d]
        sp = spa_of(P, [r for r in dyn if C.direction_of(r.split("|")[2]) == d], fixed)
        for key, got, tol in (("median_d_sharpe", ds[d]["median_d_sharpe"], "sharpe"), ("median_d_cagr", ds[d]["median_d_cagr"], "diff"), ("share_positive", ds[d]["share_positive"], "share"), ("spa_p", sp["spa_p"], "p")):
            pcell(cells, "tat-dynamic-window directions", f"direction {d} in P: {key}", post[key], got, tol)
    pcell(cells, "tat-dynamic-window SPA", "the 49 cells against the base: SPA p", dm["spa_map_p"], spa_of(P, [m for m in maps if m != BASE_RULE], BASE_RULE)["spa_p"], "p")
    pcell(cells, "tat-dynamic-window SPA", "the 45 variants against the base: SPA p", dm["spa_dynamic_p"], spa_of(P, dyn, BASE_RULE)["spa_p"], "p")
    pcell(cells, "tat-dynamic-window gates", "the most gates (of 7) any variant passes", dm["gates_max"], main["a"]["gates_max"], "gates_passed", NOTE_GATES)
    pcell(cells, "tat-dynamic-window gates", "PBO over the 45 and the base", dm["pbo"], main["a"]["pbo"], "p", NOTE_GATES)
    pcell(cells, "tat-dynamic-window VIX", "share of sessions with the VIX above its 90th percentile on which the base is off", dm["vix_p90_off_share"], a_extras(px, book, Rp)["share"], "share")
    t0 = tick("parity A", t0)
    bm = b_core(Rp, tags=("S|MAIN", "S|LONG", "S|OOS"))
    for cfg, legs in LP["macro"].items():
        for w in ("MAIN", "LONG", "OOS"):
            if w not in legs:
                continue
            row = bm[f"S|{w}"]["rows"].get(f"B|{cfg}")
            for key, ours, tol in (("cagr", "cagr", "cagr"), ("sortino", "sortino", "sortino"), ("sharpe", "sharpe_post", "sharpe"), ("max_drawdown", "max_drawdown", "max_drawdown")):
                pcell(cells, f"tat-sleeve-upgrade {cfg}", f"{w}: {key}", legs[w][key], None if row is None else row[ours], tol)
            if cfg != "TAT" and "tests" in legs and w in legs["tests"]:
                t = legs["tests"][w]
                for key, ours, tol in (("d_cagr", "delta", "diff"), ("p_cagr", "p", "p"), ("d_sortino", "d_sortino", "sortino"), ("p_sortino", "p_sortino", "p"), ("d_mdd", "delta_mdd", "max_drawdown")):
                    pcell(cells, f"tat-sleeve-upgrade {cfg}", f"{w}: {key}", t[key], None if row is None else row.get(ours), tol)
        if "gates_passed" in legs:
            pcell(cells, f"tat-sleeve-upgrade {cfg}", "gates passed (of 7)", legs["gates_passed"], main["b"]["gates"]["P|MAIN"][f"B|{cfg}"]["all_passed"], "gates_passed", NOTE_GATES)
    t0 = tick("parity B", t0)
    cp = c_core(Rp, book, px, vs_base=False)
    lag_name = {"d0": "same_close", "d1": "base"}
    for case, post in LP["octa"].items():
        leg, d = case.split("_")
        cs = cp["cases"][f"{leg}|{lag_name[d]}"]
        for k, key in (("octa", "OCTA"), ("D4_IV36", "D4_IV36")):
            for m, ours in (("cagr", "cagr"), ("max_drawdown", "max_drawdown"), ("sharpe", "sharpe_post")):
                pcell(cells, f"octa-k6-diversifier {case}", f"{k}: {m}", post[k][m], cs["main"][key][ours], m, NOTE_TAX)
        for name, got in (("D0_50_sharpe", cs["main"]["D0_50"]["sharpe_post"]), ("D4_50_sharpe", cs["main"]["D4_50"]["sharpe_post"]), ("octa_long_sharpe", cs["long"]["OCTA"]["sharpe_post"]),
                          ("D4_IV36_long_sharpe", cs["long"]["D4_IV36"]["sharpe_post"])):
            pcell(cells, f"octa-k6-diversifier {case}", name, post[name], got, "sharpe", NOTE_TAX)
        pcell(cells, f"octa-k6-diversifier {case}", "P(D4_IV36 Sharpe above Octa + T-bills)", post["p_vs_cash"], cs["tests"]["D4_IV36"]["p"], "p", NOTE_TAX)
        pcell(cells, f"octa-k6-diversifier {case}", "gates passed (of 7)", post["gates_passed"], cs["gates_abs"]["all_passed"], "gates_passed", NOTE_GATES)
        pcell(cells, f"octa-k6-diversifier {case}", "P(D4_IV36 Sharpe above the slice alone)", post["p_vs_div_alone"], cs["post_hoc"]["vs_div_alone"]["p"], "p", NOTE_TAX)
        pcell(cells, f"octa-k6-diversifier {case}", "Sharpe gap to the slice alone", post["d_vs_div_alone"], cs["post_hoc"]["vs_div_alone"]["d_sharpe"], "sharpe", NOTE_TAX)
        pcell(cells, f"octa-k6-diversifier {case}", "mean Octa weight of IV36", post["octa_weight_mean"], cs["octa_weight_mean"], "p")
        pcell(cells, f"octa-k6-diversifier {case}", "the recommendation is D4_IV36 (1 = yes)", 1.0, float(cs["recommended"] == post["recommended"]), "p")
    for leg, post in LP["octa_calibration"].items():
        for m, ours in (("cagr", "cagr"), ("max_drawdown", "max_drawdown"), ("daily_sharpe_rf0", "daily_sharpe_rf0")):
            pcell(cells, "octa-k6-diversifier calibration", f"{leg}: {m}", post[m], cp["calibration"][leg][ours], {"cagr": "cagr", "max_drawdown": "max_drawdown", "daily_sharpe_rf0": "sharpe"}[m], NOTE_SERIES)
    mg, lm = cp["margin"], LP["octa_margin"]
    pcell(cells, "octa-k6-diversifier margin", "switches a year", lm["switches_per_year"], mg["switches_per_year"], "count")
    pcell(cells, "octa-k6-diversifier margin", "switches under 0.25% of slack", lm["switch_fragile_025"], mg["under_0.25pct"], "share")
    pcell(cells, "octa-k6-diversifier margin", "switches under 0.50% of slack", lm["switch_fragile_050"], mg["under_0.5pct"], "share")
    sc = cp["cases"]["QLD|base"]["screen"]
    for d, post in LP["octa_corr"]["QLD_d1"].items():
        for key in ("corr", "corr36_min", "corr36_max"):
            pcell(cells, "octa-k6-diversifier correlation", f"QLD one session later, {d}: {key}", post[key], sc[d][key], "p", NOTE_SERIES)
    tick("parity C", t0)
    return {"n": len(cells), "within": sum(c["within"] is True for c in cells), "outside": sum(c["within"] is False for c in cells), "not_comparable": sum(c["within"] is None for c in cells),
            "cells": cells, "window_end": LEGACY_END}


# ---- the hypotheses --------------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    b, a, bb, c, h = BARS, s["a"], s["b"], s["c"], {}
    p = s["a"]["directions"]["P|MAIN"]
    for k, d in (("h1", "A"), ("h2", "B")):
        bar = b[k]
        sp = a["spa"]["P|MAIN"][d]
        h[k.upper()] = {"pass": bool(p[d]["median_d_sharpe"] <= bar["median_d_sharpe_max"] and sp["spa_p"] >= bar["spa_p_min"] and p[d]["n"] == bar["variants"]), "variants": p[d]["n"], "median_d_sharpe": p[d]["median_d_sharpe"],
                        "share_positive": p[d]["share_positive"], "median_d_cagr": p[d]["median_d_cagr"], "spa_p": sp["spa_p"]}
    sp3 = a["spa"]["P|MAIN"]["dynamic_vs_base"]
    h["H3"] = {"pass": bool(not a["swap"] and sp3["spa_p"] >= b["h3"]["spa_p_min"] and sp3["N"] == b["h3"]["variants"]), "swaps": a["swap"], "spa_p": sp3["spa_p"], "best_p": a["best_p"], "best_p_value": a["decision"][a["best_p"]]["p_cagr"],
               "gates_max": a["gates_max"]}
    h["H4"] = {"pass": bool(a["vix"]["share"] >= b["h4"]["share_min"]), "share": a["vix"]["share"], "tense_days": a["vix"]["tense_days"]}
    sp5 = a["spa"]["P|MAIN"]["map_vs_base"]
    h["H5"] = {"pass": bool(sp5["spa_p"] >= b["h5"]["spa_p_min"] and sp5["N"] == b["h5"]["cells"]), "spa_p": sp5["spa_p"], "cells": sp5["N"]}
    m = "B|MACRO"
    rs, rl, ro, rp = (bb["core"][t]["rows"][m] for t in ("S|MAIN", "S|LONG", "S|OOS", "P|MAIN"))
    h["H6"] = {"pass": bool(rs["delta"] > 0 and rs["p"] >= b["h6"]["p_min"] and rl["delta"] > 0 and ro["delta"] > 0), "delta_main": rs["delta"], "p_main": rs["p"], "delta_long": rl["delta"], "p_long": rl["p"], "delta_oos": ro["delta"], "p_oos": ro["p"]}
    h["H7"] = {"pass": bool(rp["p"] < b["h7"]["p_max"]), "delta": rp["delta"], "p": rp["p"], "delta_gross": rp["delta_gross"]}
    d8 = bb["decision"]["P|MAIN"][m]
    h["H8"] = {"pass": bool(not d8["swap"]), "failed": d8["failed"], "all_passed": bb["gates"]["P|MAIN"][m]["all_passed"], "required_passed": bb["gates"]["P|MAIN"][m]["required_passed"], "p_cagr": d8["p_cagr"], "mdd_gap": d8["mdd_gap"]}
    rows = bb["core"]["S|MAIN"]["rows"]
    cfgs = [r for r in rows if r != "B|TAT"]
    best_sortino, best_cagr = max(cfgs, key=lambda r: rows[r]["sortino"]), max(cfgs, key=lambda r: rows[r]["cagr"])
    g9 = bb["gates"]["S|MAIN"][best_cagr]["passes"]
    failed9 = [k for k in b["h9"]["gates_other_than_dsr"] if not g9.get(k, False)]
    h["H9"] = {"pass": bool(rows[best_sortino]["p_sortino"] < b["h9"]["sortino_p_max"] and len(failed9) >= b["h9"]["failed_min"] and len(cfgs) == b["h9"]["configs"]), "configs": len(cfgs),
               "best_sortino": best_sortino, "p_sortino": rows[best_sortino]["p_sortino"], "best_cagr": best_cagr, "failed_gates": failed9}
    cs = c["cases"]
    pc4 = {k: cs[k.replace("_", "|", 1)]["tests"]["D4_IV36"]["p"] for k in b["h10"]["cases"]}
    h["H10"] = {"pass": bool(all(x >= b["h10"]["p_min"] for x in pc4.values())), "p": pc4, "d_sharpe": {k: cs[k.replace("_", "|", 1)]["tests"]["D4_IV36"]["d_sharpe"] for k in b["h10"]["cases"]}}
    p11 = {leg: cs[f"{leg}|base"]["post_hoc"]["vs_div_alone"]["p"] for leg in b["h11"]["legs"]}
    h["H11"] = {"pass": bool(all(x < b["h11"]["p_max"] for x in p11.values())), "p": p11, "d_sharpe": {leg: cs[f"{leg}|base"]["post_hoc"]["vs_div_alone"]["d_sharpe"] for leg in b["h11"]["legs"]}}
    swaps = {leg: {n: v["swap"] for n, v in c["vs_base"][leg]["decision"].items()} for leg in b["h12"]["legs"]}
    octa_sh = cs["QLD|base"]["main"]["OCTA"]["sharpe_post"]
    base_sh = c["vs_base"]["QLD"]["S"]["rows"][BASE_RULE]["sharpe_post"]
    h["H12"] = {"pass": bool(not any(x for d in swaps.values() for x in d.values()) and octa_sh < base_sh), "swaps": swaps, "recommended": {leg: c["vs_base"][leg]["recommended"] for leg in b["h12"]["legs"]},
                "octa_qld_sharpe": octa_sh, "base_sharpe": base_sh}
    return h


# ---- the run ---------------------------------------------------------------------------------------------------

def decision_row(row: dict, gates: dict) -> dict:
    d = {"p_cagr": row["p"], "gates": gates, "mdd_gap": row["delta_mdd"]}
    return {**d, **C.decide(d, RULE)}


def primaries(s_a: dict, s_b: dict, s_c: dict) -> list[str]:
    rows = s_b["core"]["S|MAIN"]["rows"]
    best_cagr = max((r for r in rows if r != "B|TAT"), key=lambda r: rows[r]["cagr"])
    octa = [f"O|{leg}|{s_c['vs_base'][leg]['recommended'] or 'D4_IV36'}" for leg in ("QLD", "TQQQ")]
    return list(dict.fromkeys([BASE_RULE, s_a["best_p"], "B|MACRO", best_cagr, *octa]))


def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = load_prices(META["datasets"]["tickers"])
    mom = store.read("factor", "MOM") / 100
    S13, _, _, info = R13.build(px, mom)
    funds, _ = R15.extended(S13.funds, px, R15.META["costs"]["er"]["JPFP"])
    book, ex = Book(px), extra_returns(px)
    R = build_rulers(px, book, funds, ex)
    t0 = tick("books and rulers ready", t0)
    a = a_core(R)
    t0 = tick("A blocks", t0)
    ag = a_gates_and_decision(R, a)
    a = {**a, **ag, "vix": a_extras(px, book, R), "pbo": next(iter(ag["gates"].values()))["detail"]["pbo"]}  # the same CSCV over the 45 and the base for each rule
    t0 = tick("A gates", t0)
    b = {"core": b_core(R), "alarm": alarm_block(R, book), "gates": b_gates(R)}
    b["decision"] = {tag: {r: decision_row(b["core"][tag]["rows"][r], b["gates"][tag][r]["passes"]) for r in b["core"][tag]["rows"] if r != "B|TAT"} for tag in ("S|MAIN", "P|MAIN")}
    t0 = tick("B", t0)
    c = c_core(R, book, px)
    t0 = tick("C", t0)
    prim = primaries(a, b, c)
    rob = robustness(R, prim)
    t0 = tick("robustness", t0)
    rel = relative_block(R, prim)
    look = lookahead_checks(book)
    ident = identities(R, book, px, a, look)
    main = {"a": a, "b": b}
    par = parity_block(px, book, funds, ex, main, t0)
    t0 = tick("parity", t0)
    ledger = {"registered": META["n_trials"], "counted": len(a_rules()[0]) + len(a_rules()[1]) + len(C.MACRO_CONFIGS) + 4 * len(C.octa_config_names()), "family": META["n_trials_family"], "ledger_family": int(FAMILY_N)}
    summary = {"window": {t: [r.idx[0].strftime("%Y-%m-%d"), r.idx[-1].strftime("%Y-%m-%d")] for t, r in R.items()}, "sessions": {t: int(len(r.idx)) for t, r in R.items()},
               "data": {"er_pre": info["er_pre"], "unrate_last": b["alarm"]["unrate_last"], "vix_first": str(book.metrics["SPY"]["VIX"].first_valid_index().date()),
                        "vxn_first": str(book.metrics["QQQ"]["VIX"].first_valid_index().date())},
               "trials": ledger, "a": a, "b": b, "c": c, "primaries": prim, "robustness": rob, "relative": rel, "identities": ident, "parity": par, "cited": cited_block(),
               "spy": {t: head(R[t].spy_curve(), R[t].cash) for t in ("P|MAIN", "S|MAIN")}}
    summary["hypotheses"] = hypotheses(summary)
    summary["verdicts"] = {k: v["pass"] for k, v in summary["hypotheses"].items()}
    tick("done", t0)
    return summary, {"R": R, "book": book, "prim": prim}


# ---- tables ----------------------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%"


def pp(x, d: int = 2) -> str:
    return "—" if x is None else f"{x * 100:+.{d}f} pp"


def f2(x) -> str:
    return "—" if x is None else f"{x:+.2f}"


def tb(rows: list, cols: list) -> str:
    """The markdown table with no pipe inside a cell (a ruler tag S|MAIN becomes S/MAIN)."""
    return markdown_table([{k: v.replace("|", "/") if isinstance(v, str) else v for k, v in r.items()} for r in rows], cols)


def yn(v) -> str:
    return "pass" if v else "fail"


def name_of(r: str) -> str:
    """A readable name for a rule id."""
    k, *rest = r.split("|")
    if k == "M":
        return f"{rest[0]} {rest[2].upper()}{rest[1]}"
    if k == "D":
        return f"{rest[0]} {rest[1]}"
    if k == "B":
        return rest[0]
    if k == "O":
        return f"Octa {rest[0]} {rest[1]}"
    return "MF + gold"


def line_of(r: str, row: dict) -> dict:
    return {"rule": name_of(r), "CAGR": pc(row["cagr"], 2), "before tax": pc(row["cagr_pre"], 2), "tax deferred": pc(row["cagr_deferred"], 2), "max drawdown": pc(row["max_drawdown"]), "Sharpe": f"{row['sharpe_post']:.2f}",
            "Sortino": f"{row['sortino']:.2f}", "worst year": pc(row["worst_year"]), "moves a year": f"{row['moves_per_year']:.1f}", "gap to base": pp(row.get("delta")), "drawdown gap": pp(row.get("delta_mdd"), 1),
            "P(ends ahead)": "—" if "p" not in row else f"{row['p']:.3f}"}


LINE_COLS = ["rule", "CAGR", "before tax", "tax deferred", "max drawdown", "Sharpe", "Sortino", "worst year", "moves a year", "gap to base", "drawdown gap", "P(ends ahead)"]


def t_data(s: dict) -> str:
    d = s["data"]
    rows = [{"measure": "sessions of each ruler", "value": ", ".join(f"{k} {v:,}" for k, v in s["sessions"].items())},
            {"measure": "windows", "value": ", ".join(f"{k} {w[0]} to {w[1]}" for k, w in s["window"].items())},
            {"measure": "first session with a lagged VIX chain value (SPY leg) / with a VXN value (QQQ leg)", "value": f"{d['vix_first']} / {d['vxn_first']}"},
            {"measure": "UNRATE: last stamp the database holds", "value": d["unrate_last"]},
            {"measure": "macro alarm on, share of the sessions of MAIN; last session and state", "value": f"{pc(s['b']['alarm']['share_on'])}; {s['b']['alarm']['last_session']}, {'on' if s['b']['alarm']['last_state'] else 'off'}"}]
    return tb(rows, ["measure", "value"])


def t_a_map(s: dict) -> str:
    out = ""
    for tag in ("S|MAIN", "P|MAIN"):
        b = s["a"]["blocks"][tag]
        rows = [line_of(r, b["rows"][r]) for r in b["rows"] if r.startswith("M|") and r.split("|")[2] == "200" and r.endswith("sma")]
        rows += [line_of(r, b["rows"][r]) for r in b["rows"] if r.startswith("M|UPRO|") and not r.endswith("|200|sma")]
        out += f"**{tag}**\n\n" + tb(rows, LINE_COLS) + "\n\n"
    return out.rstrip()


def t_a_dynamic(s: dict) -> str:
    out = ""
    for tag in ("P|MAIN", "S|MAIN"):
        g = s["a"]["gap"][tag]
        rules = list(dict.fromkeys(r.split("|")[2] for r in g))
        rows = [{"rule": r, **{v: f2(g[f"D|{v}|{r}"]["d_sharpe"]) for v in C.VEHICLES}} for r in rules]
        out += f"**{tag}: gap of the Sharpe to the fixed SMA200 on the same vehicle**\n\n" + tb(rows, ["rule", *C.VEHICLES]) + "\n\n"
    return out.rstrip()


def t_a_best(s: dict) -> str:
    b = s["a"]["blocks"]["P|MAIN"]
    dyn = [r for r in b["rows"] if r.startswith("D|")]
    top = sorted(dyn, key=lambda r: -b["rows"][r]["p"])[:6]
    rows = [{**line_of(r, b["rows"][r]), "gates of 7": s["a"]["gates"][r]["all_passed"], "required of 5": s["a"]["gates"][r]["required_passed"], "swap": "yes" if s["a"]["decision"][r]["swap"] else "no",
             "fails": ", ".join(s["a"]["decision"][r]["failed"]) or "—"} for r in top]
    return tb(rows, [*LINE_COLS, "gates of 7", "required of 5", "swap", "fails"]) + f"\n\nThe six with the highest P(ends ahead of the base) of the 45, in P on MAIN. Variants that pass the swap rule: {len(s['a']['swap'])} of 45."


def t_a_dir(s: dict) -> str:
    rows = [{"ruler": tag, "direction": d, "variants": v["n"], "median gap of the Sharpe": f2(v["median_d_sharpe"]), "share with a positive gap": pc(v["share_positive"], 0), "median gap of the CAGR": pp(v["median_d_cagr"])}
            for tag, o in s["a"]["directions"].items() for d, v in o.items()]
    sp = [{"ruler": tag, "set": k, "rules": v["N"], "Reality Check p": f"{v['rc_p']:.3f}", "SPA p": f"{v['spa_p']:.3f}", "best": name_of(v["best"]) if v["best"].startswith(("M|", "D|")) else v["best"]}
          for tag, o in s["a"]["spa"].items() for k, v in o.items()]
    return tb(rows, ["ruler", "direction", "variants", "median gap of the Sharpe", "share with a positive gap", "median gap of the CAGR"]) + "\n\n" + tb(sp, ["ruler", "set", "rules", "Reality Check p", "SPA p", "best"])


def t_a_vix(s: dict) -> str:
    v = s["a"]["vix"]
    rows = [{"measure": "sessions of MAIN with the VIX above its expanding 90th percentile", "value": f"{v['tense_days']:,}"}, {"measure": "of those, the base state is off", "value": f"{v['off_days']:,} ({pc(v['share'])})"},
            {"measure": "share of all sessions the base is on", "value": pc(v["base_on_share"])},
            {"measure": "days the dynamic state differs from the base's (SPY-leg rules), range", "value": f"{pc(min(v['state_differs'].values()))} to {pc(max(v['state_differs'].values()))}"}]
    return tb(rows, ["measure", "value"])


def t_b(s: dict) -> str:
    out = ""
    for tag, b in s["b"]["core"].items():
        rows = []
        for r, row in b["rows"].items():
            x = line_of(r, row)
            x["P(Sortino ahead)"] = "—" if "p_sortino" not in row else f"{row['p_sortino']:.3f}"
            rows.append(x)
        out += f"**{tag}** ({b['window'][0]} to {b['window'][1]}, {b['months']} months)\n\n" + tb(rows, [*LINE_COLS, "P(Sortino ahead)"]) + "\n\n"
    return out.rstrip()


def t_b_alarm(s: dict) -> str:
    a = s["b"]["alarm"]
    rows = [{"measure": "sessions of MAIN with the alarm on", "value": pc(a["share_on"])}, {"measure": "sessions the base is off", "value": f"{a['off_days']:,}"},
            {"measure": "of those, the alarm is off (MACRO sits in SPY, the base in IEF)", "value": f"{a['off_days_alarm_off']:,}"},
            {"measure": "episodes of that kind, and how many SPY beat IEF in", "value": f"{a['episodes']}, {a['episodes_gained']}"},
            {"measure": "median length of an episode (sessions)", "value": "—" if a["episode_days_median"] is None else f"{a['episode_days_median']:.0f}"},
            {"measure": "sum of the log gains of the episodes (SPY less IEF)", "value": f"{a['gain_sum_log']:+.3f}"}]
    return tb(rows, ["measure", "value"])


def t_b_gates(s: dict) -> str:
    rows = []
    for tag, g in s["b"]["gates"].items():
        for r, v in g.items():
            d = s["b"]["decision"][tag][r]
            rows.append({"ruler": tag, "configuration": name_of(r), **{k: yn(v["passes"].get(k)) for k in REQUIRED}, "all 7": f"{v['all_passed']} of 7", "swap": "yes" if d["swap"] else "no", "fails": ", ".join(d["failed"]) or "—"})
    return tb(rows, ["ruler", "configuration", *REQUIRED, "all 7", "swap", "fails"])


def t_c(s: dict) -> str:
    out = ""
    for case, v in s["c"]["cases"].items():
        keys = ["OCTA", "D0_50", "D4_50", "D4_80", "D4_IV36", "D0_IV36_D4", "D1_IV36", "D2_IV36", "D3_IV36", "D5_IV36"]
        rows = [{"configuration": k, "CAGR": pc(v["main"][k]["cagr"], 2), "max drawdown": pc(v["main"][k]["max_drawdown"]), "Sharpe": f"{v['main'][k]['sharpe_post']:.2f}", "Sharpe on LONG": "—" if k not in v["long"] else f"{v['long'][k]['sharpe_post']:.2f}",
                 "P(Sharpe above its T-bill control)": f"{v['tests'][k]['p']:.3f}" if k in v["tests"] else "—"} for k in keys]
        out += f"**{case}** (S, MAIN, lag {v['lag']}); recommended by the legacy's criterion: {v['recommended'] or 'none'}; mean Octa weight of IV36 {v['octa_weight_mean']:.2f}\n\n" + tb(rows, ["configuration", "CAGR", "max drawdown", "Sharpe", "Sharpe on LONG", "P(Sharpe above its T-bill control)"]) + "\n\n"
    return out.rstrip()


def t_c_screen(s: dict) -> str:
    rows = []
    for case in ("QLD|base", "TQQQ|base"):
        sc = s["c"]["cases"][case]["screen"]
        for d in C.SLICES:
            x = sc[d]
            rows.append({"case": case, "slice": d, "monthly correlation with Octa": f"{x['corr']:.2f}", "rolling 36m min / median / max": f"{x['corr36_min']:.2f} / {x['corr36_median']:.2f} / {x['corr36_max']:.2f}",
                         "correlation in Octa's worst 10% months": f"{x['corr_worst10']:.2f}", "its mean return then": pc(x["mean_in_octa_worst10"], 2)})
    m = s["c"]["margin"]
    return tb(rows, list(rows[0])) + f"\n\nOcta switches {m['switches_per_year']:.1f} times a year on MAIN; {pc(m['under_0.25pct'], 0)} of the switches are within 0.25% of slack and {pc(m['under_0.5pct'], 0)} within 0.5%; {pc(m['share_5_or_6_votes'], 0)} of the sessions sit at 5 or 6 votes."


def t_c_vs_base(s: dict) -> str:
    rows = []
    for leg, v in s["c"]["vs_base"].items():
        for ruler in ("S", "P"):
            b = v[ruler]
            for r in b["rows"]:
                n = r.split("|")[2]
                if r.startswith("O|") and (n in ("OCTA", "D4_IV36") or n == v["recommended"]):
                    row = b["rows"][r]
                    rows.append({"leg": leg, "ruler": ruler, "configuration": n, "CAGR": pc(row["cagr"], 2), "max drawdown": pc(row["max_drawdown"]), "Sharpe": f"{row['sharpe_post']:.2f}", "gap to base": pp(row.get("delta")),
                                 "P(ends ahead)": "—" if "p" not in row else f"{row['p']:.3f}", "drawdown gap": pp(row.get("delta_mdd"), 1)})
    base = {k: s["c"]["vs_base"]["QLD"][k]["rows"][BASE_RULE] for k in ("S", "P")}
    rows.append({"leg": "base slice", "ruler": "S", "configuration": "UPRO SMA200", "CAGR": pc(base["S"]["cagr"], 2), "max drawdown": pc(base["S"]["max_drawdown"]), "Sharpe": f"{base['S']['sharpe_post']:.2f}", "gap to base": "—", "P(ends ahead)": "—", "drawdown gap": "—"})
    rows.append({"leg": "base slice", "ruler": "P", "configuration": "UPRO SMA200", "CAGR": pc(base["P"]["cagr"], 2), "max drawdown": pc(base["P"]["max_drawdown"]), "Sharpe": f"{base['P']['sharpe_post']:.2f}", "gap to base": "—", "P(ends ahead)": "—", "drawdown gap": "—"})
    return tb(rows, list(rows[0]))


def decision_of(s: dict, r: str) -> dict | None:
    """The swap-rule row of a primary: A in `a`, B in `b` (P on MAIN) and C in `c` (the recommended combination or D4_IV36 of its leg)."""
    if r.startswith("D|"):
        return s["a"]["decision"].get(r)
    if r.startswith("B|"):
        return s["b"]["decision"]["P|MAIN"].get(r)
    if r.startswith("O|"):
        return s["c"]["vs_base"][r.split("|")[1]]["decision"].get(r.split("|")[2])
    return None


def t_decision(s: dict) -> str:
    rows = []
    for r in s["primaries"]:
        d = decision_of(s, r)
        if r == BASE_RULE or d is None:
            continue
        rows.append({"upgrade": name_of(r), "P(CAGR above base)": f"{d['p_cagr']:.3f}", "clause (i) ≥ 0.95": yn(d["clauses"]["p_cagr"]), "gates pbo / walk-forward / bootstrap / cost": " / ".join(yn(d["gates_detail"][k]) for k in RULE["gates"]),
                     "drawdown gap": pp(d["mdd_gap"], 1), "clause (iii)": yn(d["clauses"]["drawdown"]), "swap": "yes" if d["swap"] else "no"})
    return tb(rows, ["upgrade", "P(CAGR above base)", "clause (i) ≥ 0.95", "gates pbo / walk-forward / bootstrap / cost", "drawdown gap", "clause (iii)", "swap"]) + "\n\nIn P on MAIN, after tax with the final liquidation, 5 bps a side. The gates are those of the daily log-return difference against the base slice before tax."


def gates_for(s: dict, r: str) -> dict | None:
    """The gates of a primary on its difference curve against the base (None for the base itself)."""
    if r.startswith("D|"):
        return s["a"]["gates"].get(r)
    if r.startswith("B|"):
        return s["b"]["gates"]["P|MAIN"].get(r)
    if r.startswith("O|"):
        return s["c"]["vs_base"][r.split("|")[1]]["gates"].get(r)
    return None


def t_gates(s: dict) -> str:
    cols = ["rule", *REQUIRED, "required passed", "monitoring 12m / 3m", "all 7", f"DSR p at n = {VALIDATION['dsr_also_at_n'][0]} / Octa's family"]
    rows = []
    for r in s["primaries"]:
        g = gates_for(s, r)
        if not g:
            continue
        rows.append({"rule": name_of(r), **{k: yn(g["passes"][k]) for k in REQUIRED}, "required passed": f"{g['required_passed']} of 5", "monitoring 12m / 3m": f"{yn(g['passes'].get('oos_block'))} / {yn(g['passes'].get('forward_stress'))}",
                     "all 7": f"{g['all_passed']} of 7", cols[-1]: " / ".join(f"{v:.3f}" for v in g["dsr_p_at_n"].values())})
    return tb(rows, cols)


def _scen_row(tag: str, name: str, r: str, v: dict) -> dict:
    return {"ruler": tag, "scenario": name, "rule": name_of(r), "CAGR": pc(v["cagr"], 2), "max drawdown": pc(v["max_drawdown"]), "gap to base": pp(v.get("delta"))}


def t_robust(s: dict) -> str:
    rows = []
    for tag, o in s["robustness"].items():
        for name in ("base", "cost_2x", "cost_3x", "d_plus_1", "deferred_tax"):
            rows += [_scen_row(tag, name, r, v) for r, v in o[name].items()]
        for grp in ("sub_windows", "entries"):
            rows += [_scen_row(tag, k, r, v) for k, sc in o[grp].items() for r, v in sc.items()]
    return tb(rows, ["ruler", "scenario", "rule", "CAGR", "max drawdown", "gap to base"])


def t_relative(s: dict) -> str:
    rows = []
    for k, v in s["relative"].items():
        tag, r = k.split(":")
        rel = v["relative"]
        rows.append({"ruler": tag, "rule": name_of(r), **{kk: (f"{vv:.3f}" if isinstance(vv, float) else str(vv)) for kk, vv in rel.items() if not isinstance(vv, (dict, list))}})
    return tb(rows, list(rows[0])) if rows else ""


def t_trials(s: dict) -> str:
    t = s["trials"]
    rows = [{"measure": "registered / counted configurations", "value": f"{t['registered']} / {t['counted']}"}, {"measure": "family n (ledger) / registered", "value": f"{t['ledger_family']:,} / {t['family']:,}"}]
    return tb(rows, ["measure", "value"])


def t_parity(s: dict) -> str:
    rows = [{"step": c["step"], "cell": c["cell"], "legacy": f"{c['post']:.4f}", "rebuilt": "—" if c["rebuilt"] is None else f"{c['rebuilt']:.4f}", "tolerance": f"{c['tolerance']:.4f}",
             "within": "n/a" if c["within"] is None else "yes" if c["within"] else "no", "note": c.get("note", "")} for c in s["parity"]["cells"]]
    return tb(rows, ["step", "cell", "legacy", "rebuilt", "tolerance", "within", "note"])


def t_cited(s: dict) -> str:
    rows = [{"study": k, "key": kk, "value": f"{v['value']:.4f}" if isinstance(v["value"], (int, float)) else str(v["value"]), "source": v["source"]} for k, d in s["cited"].items() for kk, v in d.items()]
    return tb(rows, ["study", "key", "value", "source"])


def t_identities(s: dict) -> str:
    rows = []
    for k, v in s["identities"].items():
        if "cagr" in v or "mdd" in v:
            for m in ("cagr", "mdd"):
                if m in v:
                    rows.append({"identity": f"{k} ({v['ruler']}): {m}", "this study": f"{v[m]['this']:.6f}", "cited": f"{v[m]['cited']:.6f}", "abs diff": f"{v[m]['abs_diff']:.2e}"})
        elif "max_abs_diff" in v:
            rows.append({"identity": k, "this study": f"max abs diff {v['max_abs_diff']:.2e}", "cited": "0", "abs diff": f"{v['max_abs_diff']:.2e}"})
        elif "max_rel_diff" in v:
            rows.append({"identity": k, "this study": f"max relative diff {v['max_rel_diff']:.2e}", "cited": "0", "abs diff": f"{v['max_rel_diff']:.2e}"})
    return tb(rows, ["identity", "this study", "cited", "abs diff"])


def _m(v) -> str:
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float):
        return f"{v:.3e}" if v != 0 and abs(v) < 1e-3 else f"{v:.3f}"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k} {_m(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_m(x) for x in v) + "]"
    return str(v)


def t_hyp(s: dict) -> str:
    rows = [{"H": k, "passes": "yes" if v["pass"] else "no", "measured": ", ".join(f"{kk} {_m(vv)}" for kk, vv in v.items() if kk != "pass")} for k, v in s["hypotheses"].items()]
    return tb(rows, ["H", "passes", "measured"])


TABLES = (t_data, t_a_map, t_a_dynamic, t_a_best, t_a_dir, t_a_vix, t_b, t_b_alarm, t_b_gates, t_c, t_c_screen, t_c_vs_base, t_decision, t_gates, t_robust, t_relative, t_trials, t_parity, t_cited, t_identities, t_hyp)


# ---- figures ---------------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    R, book, prim = extra["R"], extra["book"], extra["prim"]
    S, P = R["S|MAIN"], R["P|MAIN"]
    a = s["a"]
    # fig01: the slice alone, the base and the three upgrades
    octa = next((r for r in prim if r.startswith("O|QLD")), "O|QLD|D4_IV36")
    names = {BASE_RULE: "base slice (UPRO, SMA200)", "D|UPRO|D-cont-A-VIX": "window by the VIX, A (continuous)", "D|UPRO|D-cont-B-VIX": "window by the VIX, B (continuous)", "D|UPRO|VIDYA200": "VIDYA200",
             "B|MACRO": "TAT-SMA200-MACRO", octa: f"Octa K6 on QLD, {name_of(octa).split()[-1]}"}
    eq = pd.DataFrame({n: S.after(r) for r, n in names.items()})
    eq["SPY"] = S.spy_curve()
    _save(charts.line(eq, title="The slice alone with each upgrade: growth of $10,000, 2000-2026", log=True, benchmark="SPY", dashes=True, y_title="growth (log)", x_title="date", subtitle=SUB), "fig01-growth.png")
    # fig02: the gap of the Sharpe of each dynamic rule to the fixed SMA200 on its vehicle, in P
    g = a["gap"]["P|MAIN"]
    rules = list(dict.fromkeys(r.split("|")[2] for r in g))
    gap = pd.DataFrame({v: {r: g[f"D|{v}|{r}"]["d_sharpe"] for r in rules} for v in C.VEHICLES})
    _save(charts.dot(gap, title="A window that follows the volatility: the gap of the Sharpe to the fixed SMA200, in the portfolio", x_title="gap of the Sharpe (0 = the fixed SMA200 of the same vehicle)",
                     subtitle="One row per rule, one symbol per vehicle; every dot left of zero is a rule that did worse than its own fixed window"), "fig02-dynamic-gap.png")
    # fig03: the SMA200 already sits out of the high-volatility days
    v = a["vix"]
    share = pd.DataFrame({"base state off": {"every session": 1 - v["base_on_share"], "VIX above its 90th percentile": v["share"]}})
    _save(charts.bar(share, title="How often the base slice is already out when the VIX is high", subtitle="Sessions of 2000-2026; the percentile is expanding, from 504 observations", y_title="share of the sessions", value_format="{:.0%}"), "fig03-vix-base.png")
    # fig04: MACRO against the base, after tax
    rel = pd.DataFrame({"slice alone": S.after("B|MACRO") / S.after(BASE_RULE), "portfolio": P.after("B|MACRO") / P.after(BASE_RULE)})
    rel = rel / rel.iloc[0]
    _save(charts.line(rel, title="TAT-SMA200-MACRO against the base slice: relative wealth after tax", dashes=True, y_title="relative wealth (1 = the base)", x_title="date", subtitle=SUB + "; above 1 is MACRO ahead"), "fig04-macro.png")
    # fig05: Octa K6 on QLD, one session later: the Sharpe by parallel slice and weight
    cs = s["c"]["cases"]["QLD|base"]["main"]
    cols = {d: {**{w: cs[f"{d}_{w}"]["sharpe_post"] for w in ("50", "60", "70", "80")}, "IV36": cs[f"{d}_IV36"]["sharpe_post"]} for d in C.SLICES}
    cols["D0"] = {**{w: cs[f"D0_{w}"]["sharpe_post"] for w in ("50", "60", "70", "80")}, "IV36": cs["D0_IV36_D4"]["sharpe_post"]}      # the IV36 control is the one matched to D4
    sharpe = pd.DataFrame(cols).rename(columns={"D0": "T-bills", "D1": "managed futures", "D2": "gold", "D3": "gold with trend", "D4": "MF + gold", "D5": "base slice"})
    sharpe.index = [f"{w}% Octa" if w != "IV36" else "inverse volatility" for w in sharpe.index]
    _save(charts.dot(sharpe, title="Octa K6 on QLD beside a parallel slice: the Sharpe by weight, one session later", x_title="Sharpe after tax (slice alone, 2000-2026)",
                     subtitle=f"Octa alone: {cs['OCTA']['sharpe_post']:.2f}; the base slice: {s['c']['vs_base']['QLD']['S']['rows'][BASE_RULE]['sharpe_post']:.2f}. The T-bill control is the same weight in cash"), "fig05-octa-sharpe.png")
    # fig06: the gates of each primary
    cols, cell, z = [*REQUIRED, "12m", "3m"], {}, {}
    for r in prim:
        gg = gates_for(s, r)
        if not gg:
            continue
        vals = [gg["passes"][k] for k in REQUIRED] + [gg["passes"].get("oos_block", False), gg["passes"].get("forward_stress", False)]
        cell[name_of(r)], z[name_of(r)] = ["✓ pass" if x else "✗ fail" for x in vals], [1.0 if x else 0.0 for x in vals]
    _save(charts.heatmap(pd.DataFrame(z, index=cols).T, title="The seven gates on the difference against the base slice, in the portfolio", subtitle="Dark with ✓: pass; light with ✗: fail. The last two columns are monitoring only",
                         text=pd.DataFrame(cell, index=cols).T), "fig06-gates.png")
    # fig07: wealth relative to SPY, in the portfolio
    spy = P.spy_curve()
    rel = pd.DataFrame({name_of(r) if r != BASE_RULE else "FINAL with the base slice": P.after(r) / spy for r in prim})
    rel = rel / rel.iloc[0]
    _save(charts.line(rel, title="Wealth relative to SPY after tax, in the portfolio, 2000-2026", dashes=True, log=True, y_title="relative wealth (log, 1 = SPY)", x_title="date", subtitle=SUB), "fig07-relative.png")


def _plain(o):
    return R13._plain(o)


def csvs(s: dict) -> None:
    keep = ("cagr", "cagr_pre", "cagr_deferred", "max_drawdown", "sharpe_post", "sortino", "calmar", "worst_year", "moves_per_year", "delta", "p", "delta_gross", "delta_mdd", "d_sharpe", "d_sortino", "p_sortino")
    flat = lambda tag, b: [{"ruler": tag, "rule": r, **{k: row.get(k) for k in keep}} for r, row in b["rows"].items()]  # noqa: E731
    a = [x for tag, b in s["a"]["blocks"].items() for x in flat(tag, b)]
    pd.DataFrame([x for x in a if x["rule"].startswith("D|")]).to_csv(RESULTS / "dynamic.csv", index=False, float_format="%.8g")
    pd.DataFrame([x for x in a if x["rule"].startswith("M|")]).to_csv(RESULTS / "map.csv", index=False, float_format="%.8g")
    pd.DataFrame([x for tag, b in s["b"]["core"].items() for x in flat(tag, b)]).to_csv(RESULTS / "macro.csv", index=False, float_format="%.8g")
    rows = [{"case": case, "window": w, "rule": r, **{k: row.get(k) for k in keep}} for case, v in s["c"]["cases"].items() for w in ("main", "long") for r, row in v[w].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "octa.csv", index=False, float_format="%.8g")
    pd.DataFrame(s["parity"]["cells"]).to_csv(RESULTS / "parity.csv", index=False)


def write_tables(summary: dict) -> None:
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")


def main() -> None:
    if "--tables" in sys.argv:        # the tables again from results/summary.json, with no run
        write_tables(json.loads((RESULTS / "summary.json").read_text()))
        return
    summary, extra = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    summary = _plain(summary)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    figures(summary, extra)
    write_tables(summary)
    csvs(summary)
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
