"""Study trend-sleeve/013: the rules of u/hillionman (GPA, RSI/vol, Olympus) and the V2 hybrids, as daily target weights.

The rules of the GPA and of the tactical book depend on the path: the weight that drifted decides the trim (TQQQ at 40% of the book), the band (+-20 points on the diversifiers),
the 24-month calendar and the 10-point band of the tactical book. `oq_tools.core.sim` takes a target per day, so each of these rules runs first as a **price-only pre-pass** (`run_account`,
no cost, no tax) that holds the book's shares and returns, per session, the weight every column holds after the rule and the sessions on which the rule traded. `sampled` keeps those weights
on the trade sessions and on the last session of each month and carries them forward in between: handed to `core.sim` (no minimum change, a monthly schedule, the close), the simulator
trades exactly where the rule trades (the trade sessions go to the simulator as its `schedule`, so that a rule that trades back to the very same target, after a drift, still trades),
and with no cost and no tax it reproduces the pre-pass NAV (`tests/test_rules.py`). The rules with no path (the SMA200 base, the hybrids H3 and H4)
are plain decided weights.

The books run on a leading batch axis (`n` paths at once) so that the placebo of the V2 filter (1,000 random paths) is the same code as one real run.
Indicators with a name in the literature (Wilder's RSI, realized volatility, the SMA band) come from `oq_tools.signals.trend`; the hysteresis and the states of the rules are this study's.
Each state machine is a port of the legacy `hillionman-gpa-olympus/src/rules.py`; nothing here is tuned.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.signals.trend import ma_signal, realized_vol, rsi

STUDY = Path(__file__).resolve().parents[1]
META_PATH = STUDY / "meta.yaml"

PHASES = tuple(range(2, 24, 3))                      # the eight calendar phases of the 24-month cycle; 11 (a December of an even year) is the author's
RSI_N, RSI_LO, RSI_HI = (10, 12, 14, 16, 18), (25.0, 27.5, 30.0, 32.5, 35.0), (75.0, 77.5, 80.0, 82.5, 85.0)
V2_EXIT, V2_ENTER = (0.30, 0.35, 0.40), (0.20, 0.25, 0.30)
COUNTS = {"family": 14, "rsi_grid": 125, "v2_grid": 9, "post2_variants": 2, "hybrids": 4}
N_NEW = 14 + 124 + 8 + 2 + 4                         # the grid cells that are the family's own RSI5 (14/30/80) and GPA_OG (35/25) count once


def meta() -> dict:
    return yaml.safe_load(META_PATH.read_text())


# ---------- signals: the close of t, on the price of the QQQ ----------

def vol20(qqq: pd.Series) -> pd.Series:
    return realized_vol(qqq, 20)


def hysteresis(x: pd.Series, exit_: float, enter: float) -> pd.Series:
    """1 (out of the market) when `x` rises above `exit_`, back to 0 when it falls below `enter`; a NaN counts as in (0)."""
    if not enter <= exit_:
        raise ValueError(f"the hysteresis needs enter <= exit, got enter={enter} and exit={exit_}")
    v, out, s = x.to_numpy(float), np.zeros(len(x), np.int8), 0
    for t in range(len(v)):
        if s == 0 and v[t] > exit_:
            s = 1
        elif s == 1 and v[t] < enter:
            s = 0
        out[t] = s
    return pd.Series(out, index=x.index)


def v2_state(qqq: pd.Series, exit_: float = 0.35, enter: float = 0.25) -> pd.Series:
    """The V2 filter: 1 while the 20-day volatility of the QQQ (annualised on 252) has risen above `exit_` and not yet fallen back under `enter`."""
    return hysteresis(vol20(qqq), exit_, enter)


# the tactical book holds [TQQQ, SQQQ, KMLM, GOLD, IEF]; its five states and their targets
TAC = ["TQQQ", "SQQQ", "KMLM", "GOLD", "IEF"]
S_BASE, S_DIP, S_DIPHALF, S_SHORT, S_DEF = range(5)
TARGET = np.array([[1 / 3, 0, 1 / 3, 1 / 3, 0], [1, 0, 0, 0, 0], [0.5, 0, 0.25, 0.25, 0], [0, 1, 0, 0, 0], [0, 0, 1 / 3, 1 / 3, 1 / 3]])


def rsi5_state(qqq: pd.Series, n: int = 14, lo: float = 30.0, hi: float = 80.0, vexit: float = 0.35, venter: float = 0.25, short: bool = True, half: bool = True) -> pd.Series:
    """Post 2: SQQQ while the RSI is above `hi`, then the dip buy while it is below `lo` (half size when the volatility is above `vexit`), then the V2 refuge, else the base thirds."""
    r, v = rsi(qqq, n).to_numpy(), vol20(qqq).to_numpy()
    v2 = v2_state(qqq, vexit, venter).to_numpy()
    out = np.full(len(r), S_BASE, np.int8)
    for t in range(len(r)):
        if np.isnan(r[t]):
            continue
        if short and r[t] > hi:
            out[t] = S_SHORT
        elif r[t] < lo:
            out[t] = S_DIPHALF if (half and v[t] >= vexit) else S_DIP
        elif v2[t]:
            out[t] = S_DEF
    return pd.Series(out, index=qqq.index)


def r4_state(qqq: pd.Series, n: int = 14, lo: float = 30.0, vexit: float = 0.35, venter: float = 0.25) -> pd.Series:
    """Post 3's R4: the dip is bought only above the SMA200 and always at half size; no SQQQ; the V2 refuge below it in priority."""
    r = rsi(qqq, n)
    up = ma_signal(qqq, 200).astype(bool)
    out = pd.Series(S_BASE, index=qqq.index, dtype=np.int8)
    out[v2_state(qqq, vexit, venter) == 1] = S_DEF
    out[(r < lo) & up] = S_DIPHALF
    return out


def sma_state(spy: pd.Series) -> pd.Series:
    """The published slice's signal: SPY against its SMA200 with a +-2% band (1 = on)."""
    return ma_signal(spy, 200, enter=0.02, exit=0.02)


# ---------- the books ----------

GPA_COLS = ["TQQQ", "GOLD", "AVUV", "AVDV", "KMLM", "KMLM_R", "GOLD_R"]     # the five holdings and the two refuge columns of the TQQQ slice (they price like KMLM and the gold)
LEGS_OF = {"GPA": GPA_COLS, "R4": TAC, "RSI": TAC}


def calendar(index: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    """The absolute month of each session and whether it is the last session of its month (the last session of the data counts)."""
    m = np.asarray(index.year * 12 + index.month - 1)
    return m, np.r_[m[1:] != m[:-1], True]


@dataclass
class GPABook:
    """The GPA's book. `w`: the target of [TQQQ, gold, AVUV, AVDV, KMLM]. `out`: the V2 state per session already delayed to the session it is acted on, shape (n, T) or None (no filter).
    While out, the TQQQ slice sits half in the KMLM refuge and half in the gold refuge. Full rebalance when TQQQ (with its refuge) reaches `cap` of the book, when a diversifier leaves
    its target by `dev`, or on the last session of a month in the `phase` of the `every`-month calendar; the V2 switch moves only the TQQQ slice."""
    w: np.ndarray
    month: np.ndarray
    month_end: np.ndarray
    out: np.ndarray | None = None
    cap: float = 0.40
    dev: float = 0.20
    every: int = 24
    phase: int = 11
    mode: np.ndarray | None = None
    stats: dict = field(default_factory=lambda: {"switches": 0, "cap": 0, "band": 0, "calendar": 0})

    def full(self, v: np.ndarray, mode: np.ndarray) -> np.ndarray:
        x = np.zeros((len(v), 7))
        x[:, :5] = self.w[None, :] * v[:, None]
        tq = x[:, 0] * (mode == 1)
        x[:, 0] -= tq
        x[:, 5], x[:, 6] = tq / 2, tq / 2
        return x

    def step(self, t: int, hb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        n, v = len(hb), hb.sum(axis=1)
        s = np.zeros(n, np.int8) if self.out is None else self.out[:, t].astype(np.int8)
        if self.mode is None:
            self.mode = s.copy()
            return self.full(v, self.mode), np.ones(n, bool)
        new = hb.copy()
        sw = s != self.mode
        out_, in_ = sw & (s == 1), sw & (s == 0)
        tq = new[:, 0].copy()
        new[out_, 5] += tq[out_] / 2
        new[out_, 6] += tq[out_] / 2
        new[out_, 0] = 0.0
        back = new[:, 0] + new[:, 5] + new[:, 6]
        new[in_, 0], new[in_, 5], new[in_, 6] = back[in_], 0.0, 0.0
        self.mode = s.copy()
        lev = (new[:, 0] + new[:, 5] + new[:, 6]) / v
        nw = new[:, 1:5] / v[:, None]
        cap = lev >= self.cap
        band = (nw >= self.w[1:] + self.dev).any(axis=1) | (nw <= self.w[1:] - self.dev).any(axis=1)
        cal = bool(self.every and self.month_end[t] and (self.month[t] - self.phase) % self.every == 0)
        why = cap | band | cal
        self.stats["switches"] += int(sw.sum())
        self.stats["cap"] += int(cap.sum())
        self.stats["band"] += int((band & ~cap).sum())
        self.stats["calendar"] += int((cal and (~cap & ~band)).sum()) if cal else 0
        return np.where(why[:, None], self.full(v, self.mode), new), sw | why


@dataclass
class TacBook:
    """The tactical book: the target of the state, traded when the state changes or when a weight is more than `band` away from it. `state`: the state acted on, shape (n, T)."""
    state: np.ndarray
    band: float = 0.10
    cur: np.ndarray | None = None
    stats: dict = field(default_factory=lambda: {"switches": 0, "band": 0})

    def step(self, t: int, hb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        s = self.state[:, t].astype(int)
        tgt, v = TARGET[s], hb.sum(axis=1)
        if self.cur is None:
            self.cur = s.copy()
            return tgt * v[:, None], np.ones(len(s), bool)
        chg = s != self.cur
        hit = np.abs(hb / v[:, None] - tgt).max(axis=1) > self.band
        self.cur = s.copy()
        self.stats["switches"] += int(chg.sum())
        self.stats["band"] += int((hit & ~chg).sum())
        return np.where((chg | hit)[:, None], tgt * v[:, None], hb), chg | hit


def run_account(px: np.ndarray, books: list[tuple[object, np.ndarray, float]], month: np.ndarray, month_end: np.ndarray, *, n: int = 1, mix_every: int = 0, mix_phase: int = 11):
    """The price-only pre-pass: `px` (T x K, price levels), `books` = (book, the columns it holds, its weight in the account). Day 0 allocates; later days apply the day's returns, then each
    book's rule. With several books the account goes back to the books' weights on the last session of a month in the `mix_phase` of the `mix_every`-month cycle. Returns the NAV (T x n,
    starting at 1), the weights held after the rules (T x K, `n` = 1 only) and the sessions on which any rule traded (T x n)."""
    T, K = px.shape
    if not np.isfinite(px).all():
        raise ValueError("the pre-pass needs a price on every session of every column: cut the window where all the legs exist")
    H = np.zeros((n, K))
    nav, ev = np.empty((T, n)), np.zeros((T, n), bool)
    W = np.empty((T, K)) if n == 1 else None
    for t in range(T):
        if t > 0:
            H = H * (px[t] / px[t - 1])
        v = H.sum(axis=1) if t else np.ones(n)
        new, changed = H.copy(), np.zeros(n, bool)
        if t == 0:
            new[:] = 0.0
        for book, idx, w in books:
            hb = H[:, idx] if t else np.full((n, len(idx)), w / len(idx))
            out, ch = book.step(t, hb)
            tot = out.sum(axis=1)
            nb = out * (hb.sum(axis=1) / np.where(tot > 0, tot, 1.0))[:, None]
            new[:, idx] = np.where(ch[:, None], nb, hb)
            changed |= ch
        if len(books) > 1 and t > 0 and mix_every and month_end[t] and (month[t] - mix_phase) % mix_every == 0:
            for _, idx, w in books:
                s = new[:, idx].sum(axis=1)
                new[:, idx] = new[:, idx] * (w * v / np.where(s > 0, s, 1.0))[:, None]
            changed[:] = True
        H = new
        nav[t] = H.sum(axis=1)
        ev[t] = changed
        if W is not None:
            W[t] = H[0] / H[0].sum()
    return nav, W, ev


def sampled(W: np.ndarray, events: np.ndarray, month_end: np.ndarray, index: pd.DatetimeIndex, columns: list[str]) -> pd.DataFrame:
    """The weights the rule holds, kept on the sessions on which it traded and on the last session of each month, carried forward in between (see the module docstring)."""
    keep = events.copy()
    keep |= month_end
    keep[0] = True
    return pd.DataFrame(W, index, columns).where(pd.Series(keep, index), np.nan).ffill()


# ---------- the rules ----------

@dataclass(frozen=True)
class Rule:
    """One configuration. kind: 'gpa' (the GPA book alone), 'tac' (the tactical book alone) or 'olympus' (70% GPA OG + 30% R4). `v2`: the volatility filter on the GPA book."""
    name: str
    kind: str
    gold: str = "GOLD"
    w: tuple = (0.2, 0.2, 0.2, 0.2, 0.2)
    cap: float = 0.40
    v2: bool = False
    phase: int = 11
    vexit: float = 0.35
    venter: float = 0.25
    tac: str = "RSI5"                      # RSI5 or R4
    rsi_n: int = 14
    lo: float = 30.0
    hi: float = 80.0
    short: bool = True
    half: bool = True
    group: str = "family"

    @property
    def gpa_label(self) -> str:
        return "GPU" if self.gold == "UGL" else "GPA"

    @property
    def tac_label(self) -> str:
        return "R4" if (self.tac == "R4" or self.kind == "olympus") else "RSI"


GPA_OG = dict(kind="gpa", v2=True)
REPO_W = (0.25, 0.1875, 0.1875, 0.1875, 0.1875)


def family() -> list[Rule]:
    out = [Rule("GPA", "gpa", gold="UGL"), Rule("HMEA", "gpa"), Rule("GPA_REPO", **GPA_OG, w=REPO_W, cap=0.50), Rule("R4", "tac", tac="R4"), Rule("OLYMPUS", "olympus", v2=True), Rule("RSI5", "tac")]
    out += [Rule("GPA_OG" if p == 11 else f"GPA_OG@{p}", **GPA_OG, phase=p) for p in PHASES]
    return out


def rsi_grid() -> list[Rule]:
    return [Rule(f"RSI5@{n}/{lo}/{hi}", "tac", rsi_n=n, lo=lo, hi=hi, group="rsi_grid") for n in RSI_N for lo in RSI_LO for hi in RSI_HI]


def v2_grid() -> list[Rule]:
    return [Rule(f"GPA_OG@V2:{ex}/{en}", **GPA_OG, vexit=ex, venter=en, group="v2_grid") for ex in V2_EXIT for en in V2_ENTER]


def variants() -> list[Rule]:
    return [Rule("RSI5_NOSQQQ", "tac", short=False, group="post2_variants"), Rule("RSI5_FULLDIP", "tac", half=False, group="post2_variants")]


HYBRIDS = ("H1_MIX", "H2_P45V", "H3_ROTV", "H4_ROTVR")


def cells() -> dict[str, str]:
    """Rule name -> group, in the order of the pre-registration; the cells the grids share with the family (RSI5 at 14/30/80, GPA_OG at 35/25) are counted once, and the counts are asserted."""
    got: dict[str, str] = {r.name: "family" for r in family()}
    assert len(got) == COUNTS["family"], f"the family has {len(got)} rules, not {COUNTS['family']}"
    grid = rsi_grid()
    assert len(grid) == COUNTS["rsi_grid"], f"the RSI grid has {len(grid)} cells"
    own = [r for r in grid if (r.rsi_n, r.lo, r.hi) != (14, 30.0, 80.0)]
    assert len(own) == COUNTS["rsi_grid"] - 1
    v2 = v2_grid()
    assert len(v2) == COUNTS["v2_grid"]
    v2_own = [r for r in v2 if (r.vexit, r.venter) != (0.35, 0.25)]
    assert len(v2_own) == COUNTS["v2_grid"] - 1
    for r in [*own, *v2_own, *variants()]:
        got[r.name] = r.group
    for h in HYBRIDS:
        got[h] = "hybrids"
    assert len(got) == N_NEW, f"{len(got)} configurations, not {N_NEW}"
    return got


def by_name(name: str) -> Rule:
    for r in [*family(), *rsi_grid(), *v2_grid(), *variants()]:
        if r.name == name:
            return r
    raise KeyError(f"no rule named {name!r}: see rules.cells()")


# ---------- running a rule ----------

def delayed(state: pd.Series, delay: int, index: pd.DatetimeIndex) -> np.ndarray:
    """The state decided `delay` sessions earlier, read on the sessions of `index` (the state of the whole history is shifted first, so the first session of a window already knows)."""
    return state.shift(delay).fillna(0).reindex(index).fillna(0).to_numpy()


def column_names(rule: Rule) -> list[str]:
    cols: list[str] = []
    if rule.kind in ("gpa", "olympus"):
        cols += [f"{rule.gpa_label}:{c}" for c in GPA_COLS]
    if rule.kind in ("tac", "olympus"):
        cols += [f"{rule.tac_label}:{c}" for c in TAC]
    return cols


def leg_of(column: str, gold: str = "GOLD") -> str:
    """The leg whose price a book column carries: `GPA:KMLM_R` prices as KMLM, `GPU:GOLD` as UGL, `R4:GOLD` as the gold."""
    book, name = column.split(":")
    leg = name.removesuffix("_R")
    return "UGL" if (book == "GPU" and leg == "GOLD") else leg


def tac_state(rule: Rule, qqq: pd.Series) -> pd.Series:
    if rule.tac == "R4" or rule.kind == "olympus":
        return r4_state(qqq, rule.rsi_n, rule.lo, rule.vexit, rule.venter)
    return rsi5_state(qqq, rule.rsi_n, rule.lo, rule.hi, rule.vexit, rule.venter, rule.short, rule.half)


def books_of(rule: Rule, qqq: pd.Series, index: pd.DatetimeIndex, month: np.ndarray, month_end: np.ndarray, *, delay: int = 1, v2_paths: np.ndarray | None = None, n: int = 1):
    """The books of `rule` on the sessions of `index` and their columns. `v2_paths` (n x T, already delayed) replaces the real V2 state (the placebo)."""
    books, k = [], 0
    if rule.kind in ("gpa", "olympus"):
        out = None
        if rule.v2:
            out = v2_paths if v2_paths is not None else np.tile(delayed(v2_state(qqq, rule.vexit, rule.venter), delay, index), (n, 1))
        w = 0.70 if rule.kind == "olympus" else 1.0
        books.append((GPABook(np.asarray(rule.w, float), month, month_end, out, cap=rule.cap, phase=rule.phase), np.arange(k, k + 7), w))
        k += 7
    if rule.kind in ("tac", "olympus"):
        st = np.tile(delayed(tac_state(rule, qqq), delay, index), (n, 1))
        w = 0.30 if rule.kind == "olympus" else 1.0
        books.append((TacBook(st), np.arange(k, k + 5), w))
        k += 5
    return books, k


def path_target(rule: Rule, legs: pd.DataFrame, qqq: pd.Series, *, delay: int = 1) -> dict:
    """Run the pre-pass of `rule` on the sessions of `legs` (levels by leg name: TQQQ, GOLD, UGL, KMLM, SQQQ, AVUV, AVDV, IEF, all present on every session). Returns the sampled target weights
    (by book column), the raw weights, the NAV of the pre-pass and the stats of each book."""
    cols = column_names(rule)
    px = np.column_stack([legs[leg_of(c)].to_numpy(float) for c in cols])
    month, me = calendar(legs.index)
    books, k = books_of(rule, qqq, legs.index, month, me, delay=delay)
    assert k == len(cols)
    mix = 24 if rule.kind == "olympus" else 0
    nav, W, ev = run_account(px, books, month, me, mix_every=mix, mix_phase=rule.phase)
    keep = ev[:, 0] | me
    keep[0] = True
    return {"columns": cols, "schedule": legs.index[keep], "target": sampled(W, ev[:, 0], me, legs.index, cols), "weights": pd.DataFrame(W, legs.index, cols), "nav": pd.Series(nav[:, 0], legs.index), "events": pd.Series(ev[:, 0], legs.index),
            "stats": {type(b).__name__: dict(b.stats) for b, _, _ in books}}


# ---------- the rules with no path ----------

def decided_hybrid(name: str, sma: pd.Series, qqq: pd.Series, index: pd.DatetimeIndex) -> pd.DataFrame:
    """H3_ROTV: UPRO while the SMA state is on and the V2 filter is in, else IEF; H4_ROTVR: the same with the gold and the KMLM (half each) in place of IEF while out."""
    on = (sma.reindex(index).fillna(0).astype(bool) & ~v2_state(qqq).reindex(index).fillna(0).astype(bool)).astype(float)
    if name == "H3_ROTV":
        return pd.DataFrame({"UPRO": on, "IEF": 1.0 - on})
    if name == "H4_ROTVR":
        return pd.DataFrame({"UPRO": on, "KMLM": 0.5 * (1.0 - on), "GOLD": 0.5 * (1.0 - on)})
    raise KeyError(f"{name!r} is not a decided hybrid (H3_ROTV, H4_ROTVR)")


def base_weights(sma: pd.Series, index: pd.DatetimeIndex) -> pd.DataFrame:
    on = sma.reindex(index).fillna(0).astype(float)
    return pd.DataFrame({"UPRO": on, "IEF": 1.0 - on})


# ---------- the placebo of the V2 filter ----------

def placebo_paths(state: np.ndarray, n: int, seed: int) -> np.ndarray:
    """`n` random 0/1 paths with the same durations out of the market as `state` (the real V2 over the window), in random order on random dates (the author's placebo, vectorised over the
    draws that need none of the path-dependent rule)."""
    s = np.asarray(state).astype(int)
    ch = np.flatnonzero(np.diff(np.r_[0, s, 0]))
    ons = ch[1::2] - ch[0::2]
    T, rng = len(s), np.random.default_rng(seed)
    free = T - int(ons.sum())
    out = np.zeros((n, T), np.int8)
    for i in range(n):
        gaps = np.diff(np.r_[0, np.sort(rng.integers(0, free + 1, len(ons)))])
        p = 0
        for g, length in zip(gaps, rng.permutation(ons)):
            p += g
            out[i, p:p + length] = 1
            p += length
    return out
