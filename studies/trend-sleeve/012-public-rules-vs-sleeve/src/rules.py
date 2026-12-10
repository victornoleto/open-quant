"""Study trend-sleeve/012: the public rules as daily target weights, decided at the close of t (the ruler trades them at t + 1).

Six families, 65 configurations (`cells()`): Carlson (3), four-signal (13), chimeric asset allocation (9), GitHub TQQQ repositories (11),
TradingView scripts (24, in `scripts.py`) and tactical asset allocation (5). Every builder takes plain series or frames and returns a
frame of target weights on the sessions of `index` whose rows sum to 1, so the tests run on synthetic data; the market inputs are
assembled by `run.py`. Each rule is a port of the legacy implementation named in its docstring, with the parameters of the rule's
author; nothing here is tuned. The legs are named by what they hold (`UPRO`, `TQQQ`, `QLD`, `BTAL`, `TLT`, `IEF`, `SPY`, ..., `CASH`).

Indicators with a name in the literature (ALMA, Wilder's ATR, 13612, the efficiency ratio, the Williams VIX Fix, SMA bands) come from
`oq_tools.signals.trend`; what lives here is what belongs to one rule: the state machines and the compounds of a single script.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.signals.trend import efficiency_ratio, ma_signal, momentum_13612

STUDY = Path(__file__).resolve().parents[1]
META_PATH = STUDY / "meta.yaml"

FAMILY_COUNTS = {"carlson": 3, "four_signal": 13, "caa": 9, "github": 11, "tradingview": 24, "taa": 5}


def meta() -> dict:
    return yaml.safe_load(META_PATH.read_text())


# ---------- helpers ----------

def on_calendar(x: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """A series on its own calendar, read on `index`: the value of the last observation dated on or before each session."""
    x = x.dropna().astype(float)
    return x.reindex(x.index.union(index)).ffill().reindex(index)


def month_ends(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The last session of each calendar month in `index`."""
    s = pd.Series(index, index=index)
    return pd.DatetimeIndex(s.groupby([index.year, index.month]).max().values)


def hold_monthly(decided: pd.DataFrame, index: pd.DatetimeIndex, *, fill: dict) -> pd.DataFrame:
    """Targets decided at the month ends held until the next one; before the first decision the `fill` row (e.g. all cash)."""
    out = decided.reindex(index).ffill()
    missing = out.isna().any(axis=1)
    for col, v in fill.items():
        out.loc[missing, col] = v
    return out.fillna(0.0)


def two(state: pd.Series, on: str, off: str) -> pd.DataFrame:
    """Weights of a 0/1 state: `on` while 1, `off` otherwise."""
    s = state.astype(float)
    return pd.DataFrame({on: s, off: 1.0 - s}) if on != off else pd.DataFrame({on: pd.Series(1.0, s.index)})


def check_sums(w: pd.DataFrame, tol: float = 1e-12) -> None:
    """Every target row must sum to 1: a rule that leaves part of the book unassigned is a bug, not a cash position."""
    bad = (w.sum(axis=1) - 1.0).abs() > tol
    if bad.any():
        raise ValueError(f"target weights do not sum to 1 on {int(bad.sum())} sessions (first: {w.index[bad][0].date()}, sum {w.sum(axis=1)[bad].iloc[0]:.6f})")


# ---------- Carlson: BTAL / QLD with a momentum switch (legacy carlson-as-sleeve, SPEC section 1) ----------

def carlson(btal: pd.Series, hurdle: pd.Series | None, index: pd.DatetimeIndex) -> pd.DataFrame:
    """At the last session of each month the blended momentum (mean of the 1, 3, 6 and 12 month returns on month-end closes) of BTAL is compared with the
    hurdle's (a cash level; `None` is a hurdle of zero). BTAL strictly above: 75% BTAL / 25% QLD; otherwise 25% / 75%. All cash until both momenta exist.
    The target is the one of the last month end, rebalanced monthly (the ruler's schedule). Columns BTAL, QLD, CASH."""
    b = btal.dropna()
    mb = momentum_13612(b, weighted=False)
    if hurdle is None:
        mh = pd.Series(0.0, mb.index)
    else:
        mh = momentum_13612(hurdle.dropna().loc[b.index[0]:], weighted=False).reindex(mb.index)
    valid = mb.notna() & mh.notna()
    wb = pd.Series(np.where(mb > mh, 0.75, 0.25), mb.index).where(valid, 0.0)
    decided = pd.DataFrame({"BTAL": wb, "QLD": (1.0 - wb).where(valid, 0.0), "CASH": (~valid).astype(float)})
    return hold_monthly(decided.loc[decided.index.intersection(index)], index, fill={"BTAL": 0.0, "QLD": 0.0, "CASH": 1.0})


# ---------- four-signal: four votes, a 5-session review calendar and a conditional defence (legacy four-signal-letf, SPEC sections 3 and 4) ----------

FS4_ANCHOR = pd.Timestamp("2010-02-11")                       # the first day of the author's backtest: phase 0 reviews here
FS4_GAP30 = (pd.Timestamp("2002-02-19"), pd.Timestamp("2006-02-08"))   # no 30-year Treasury was issued: the defence reads the 20-year there
FS4_PHASES = range(5)
FS4_VOTES = {"FS4": ("TSVC", 4, 3), "S12": ("TS", 2, 1), "NOVIX": ("TSC", 3, 2), "NOCREDIT": ("TSV", 3, 2), "TREND": ("T", 1, 2)}   # voters, votes for 100% levered, for 50/50
FS4_COLS = ["LEV", "UNL", "TLT", "IEF", "CASH"]
FS4_NAMES = {"LEV": "UPRO", "UNL": "SPY", "TLT": "TLT", "IEF": "IEF", "CASH": "CASH"}
FS4_VARIANTS = [f"FS4_P{k}" for k in FS4_PHASES] + ["FS4_STAG", "FS4_DAILY", "TREND_W", "S12", "NOVIX", "NOCREDIT", "DEF_CASH", "DEF_IEF"]


def credit_bull(spread: pd.Series) -> pd.Series:
    """Bullish when the credit spread is below its own rolling 90th percentile of the last 252 observations (the current one included)."""
    s = spread.dropna()
    q = s.rolling(252).quantile(0.9)
    return (s < q).astype(float).where(q.notna())


def duration_ok(dgs30: pd.Series, dgs20: pd.Series) -> pd.Series:
    """1 where the 30-year yield is below its own 200-observation average (the defence goes to TLT). Through the 2002-2006 hole the 20-year yield is read against its own average."""
    def below(y):
        y = y.dropna()
        m = y.rolling(200).mean()
        return (y < m).astype(float).where(m.notna())
    y30 = dgs30.dropna()
    after = y30.index[y30.index > FS4_GAP30[1]]
    valid_from = after[199] if len(after) >= 200 else None
    d30, d20 = below(y30), below(dgs20)
    if valid_from is not None:
        d30 = d30[(d30.index < FS4_GAP30[0]) | (d30.index >= valid_from)]
        gap = d20[(d20.index >= FS4_GAP30[0]) & (d20.index < valid_from)]
        return pd.concat([d30, gap]).sort_index()
    return d30[d30.index < FS4_GAP30[0]]


def fs4_signals(spy: pd.Series, vix: pd.Series, vix3m: pd.Series, spread: pd.Series, dgs30: pd.Series, dgs20: pd.Series) -> pd.DataFrame:
    """The four votes T (trend), S (slope), V (volatility term structure), C (credit) and the defence D, on the sessions of `spy`; True = bullish / TLT.
    T: SPY enters above 102% and leaves below 98% of its SMA200. S: SMA200(t) / SMA200(t - 63) - 1 above -2%. V: VIX / VIX3M at most 1.10, counted
    bullish before the VIX3M exists. C: `credit_bull` of the spread. Macro series are read on their own calendars and repeated to the next observation."""
    idx = spy.index
    sma = spy.rolling(200).mean()
    t = ma_signal(spy, 200, enter=0.02, exit=0.02).astype(bool)
    s = (sma / sma.shift(63) - 1 > -0.02) & sma.shift(63).notna()
    ratio = (vix / vix3m).dropna()
    v = on_calendar(ratio <= 1.10, idx)
    v = v.where(idx >= ratio.index[0], 1.0) if len(ratio) else pd.Series(1.0, idx)
    c = on_calendar(credit_bull(spread), idx)
    d = on_calendar(duration_ok(dgs30, dgs20), idx)
    return pd.DataFrame({"T": t, "S": s, "V": v, "C": c, "D": d}, index=idx).astype(float).fillna(0.0).astype(bool)


def fs4_daily(sig: pd.DataFrame, vote: str = "FS4", defence: str = "COND") -> pd.DataFrame:
    """The target of each day as if it were reviewed every day: LEV (UPRO), UNL (the unlevered half of a 50/50), TLT, IEF and CASH, summing to 1."""
    names, full_k, half_k = FS4_VOTES[vote]
    n = sig[list(names)].sum(axis=1)
    full = (n >= full_k).astype(float)
    half = ((n >= half_k) & (n < full_k)).astype(float)
    off = 1.0 - full - half
    tlt = sig.D.astype(float) if defence == "COND" else pd.Series(0.0, index=sig.index)
    return pd.DataFrame({"LEV": full + 0.5 * half, "UNL": 0.5 * half, "TLT": off * tlt if defence == "COND" else 0.0 * off,
                         "IEF": off if defence == "IEF" else 0.0 * off, "CASH": off * (1 - tlt) if defence in ("COND", "CASH") else 0.0 * off}, index=sig.index)


def review_days(index: pd.DatetimeIndex, k: int) -> np.ndarray:
    """True on the sessions whose number counted from `FS4_ANCHOR` is congruent to k mod 5, forwards and backwards."""
    pos = np.arange(len(index)) - index.searchsorted(FS4_ANCHOR)
    return pos % 5 == k


def at_reviews(tg: pd.DataFrame, k: int) -> pd.DataFrame:
    """The targets of phase k held between reviews; cash before the first one."""
    held = tg[review_days(tg.index, k)].reindex(tg.index).ffill()
    held.loc[held.isna().any(axis=1)] = [0.0, 0.0, 0.0, 0.0, 1.0]
    return held


def staggered(tg: pd.DataFrame) -> pd.DataFrame:
    """The five phases in tranches of 20%."""
    return sum(at_reviews(tg, k) for k in FS4_PHASES) / 5


def four_signal(sig: pd.DataFrame, name: str) -> pd.DataFrame:
    """One of the 13 variants of the legacy SPEC section 4, as weights on UPRO, SPY, TLT, IEF and CASH (zero columns dropped)."""
    if name.startswith("FS4_P"):
        tg = at_reviews(fs4_daily(sig), int(name[-1]))
    elif name == "FS4_DAILY":
        tg = fs4_daily(sig)
    else:
        vote, defence = {"FS4_STAG": ("FS4", "COND"), "TREND_W": ("TREND", "COND"), "S12": ("S12", "COND"), "NOVIX": ("NOVIX", "COND"),
                         "NOCREDIT": ("NOCREDIT", "COND"), "DEF_CASH": ("FS4", "CASH"), "DEF_IEF": ("FS4", "IEF")}[name]
        tg = staggered(fs4_daily(sig, vote, defence))
    out = tg.rename(columns=FS4_NAMES)
    return out.loc[:, (out.abs() > 0).any()]


# ---------- chimeric asset allocation (legacy chimeric-asset-allocation, SPEC sections 3 and 4) ----------

CAA_UNIVERSES = {
    "LISTED": {"off": ["UPRO", "TQQQ", "EURL", "EDC", "TNA", "PDBC", "ERX", "UGL", "EDV", "TMF"], "def": ["IEF", "SGOV"]},
    "AUTHOR": {"off": ["UPRO", "TQQQ", "EURL", "EDC", "TNA", "DBC", "DIG", "UGL", "EDV", "TMF"], "def": ["IEF", "BIL"]},
    "UNLEV": {"off": ["SPY", "QQQ", "VGK", "EEM", "IWM", "PDBC", "XLE", "GLD", "EDV", "TLT"], "def": ["IEF", "SGOV"]},
}
CAA_EQUITY = {"LISTED": ["UPRO", "TQQQ", "EURL", "EDC", "TNA"], "AUTHOR": ["UPRO", "TQQQ", "EURL", "EDC", "TNA"], "UNLEV": ["SPY", "QQQ", "VGK", "EEM", "IWM"]}
CAA_VARIANTS = ["STD", "FULL", "NOCANARY", "NOCORR", "TOP3", "TOP5", "TR_ONLY", "UNLEV"]
CAA_NS = (63, 126, 252)


def caa_signals(h: pd.DataFrame, *, returns_only: bool = False) -> dict[str, pd.Series]:
    """The nine signals of the multi-signal ranking on the last 253 sessions `h`, for n = 63, 126 and 252: total return, path efficiency (`efficiency_ratio`) and
    the price over its n-session average; `returns_only` keeps the three returns (the HAA-like ranking)."""
    out = {}
    for n in CAA_NS:
        out[f"TR{n}"] = h.iloc[-1] / h.iloc[-1 - n] - 1
        if returns_only:
            continue
        out[f"PE{n}"] = pd.Series({c: efficiency_ratio(h[c], n).iloc[-1] for c in h.columns})
        out[f"PMA{n}"] = h.iloc[-1] / h.iloc[-n:].mean() - 1
    return out


def caa_score(h: pd.DataFrame, *, correlation: bool = True, returns_only: bool = False) -> pd.Series:
    """Each signal divided by (1 + rho), rho the 252-day Pearson correlation of the asset with the equal-weight average of the universe, ranked
    1..N (ties by the mean) over N, and averaged over the signals."""
    if correlation:
        r = h.pct_change(fill_method=None).iloc[-252:]
        ew = r.mean(axis=1)
        rho = r.apply(lambda c: c.corr(ew))
    else:
        rho = 0.0
    ranks = [(s / (1 + rho)).rank(method="average") / len(h.columns) for s in caa_signals(h, returns_only=returns_only).values()]
    return sum(ranks) / len(ranks)


def caa_decide(h: pd.DataFrame, mom: pd.Series, *, universe: str, variant: str) -> dict[str, float]:
    """The target decided at the close of the last row of `h` (253 sessions of the universe and the defensive assets), `mom` the 13612U of every asset and of TIP at that
    month end. Top k (4; 3 for TOP3, 5 for TOP5) at 1/k each, a slot kept only when the asset's 13612U is positive; the canary (TIP 13612U negative) leaves the best
    equity plus the diversifiers inside the top 3 (everything to the defence for FULL, never for NOCANARY); every empty slot goes to the defensive asset with the higher 13612U."""
    u = CAA_UNIVERSES[universe]
    off, dfn, equity = u["off"], u["def"], CAA_EQUITY[universe]
    k = {"TOP3": 3, "TOP5": 5}.get(variant, 4)
    sc = caa_score(h[off], correlation=variant != "NOCORR", returns_only=variant == "TR_ONLY")
    order = sc.sort_values(ascending=False, kind="mergesort")
    picks = [a for a in order.index[:k] if mom[a] > 0]
    if mom["TIP"] < 0 and variant != "NOCANARY":
        if variant == "FULL":
            picks = []
        else:
            top3 = set(order.index[:3])
            eq = [a for a in picks if a in equity][:1]
            picks = [a for a in picks if a in eq or (a not in equity and a in top3)]
    safe = max(dfn, key=lambda a: mom[a])
    w = {a: 1 / k for a in picks}
    if len(picks) < k:
        w[safe] = w.get(safe, 0.0) + (k - len(picks)) / k
    return w


def caa(px: pd.DataFrame, index: pd.DatetimeIndex, *, universe: str = "LISTED", variant: str = "STD") -> pd.DataFrame:
    """The monthly targets of one CAA configuration on the sessions of `index`; cash before the first decision. `px` holds the universe, the defensive
    assets and TIP (the canary), total-return levels. A decision needs 253 sessions of every asset and its 13612U (12 earlier month ends)."""
    u = CAA_UNIVERSES[universe]
    sub = px.loc[px.index.intersection(index), u["off"] + u["def"] + ["TIP"]]
    mom = pd.DataFrame({c: momentum_13612(sub[c].dropna(), weighted=False) for c in sub.columns})
    rows = {}
    for d in month_ends(sub.index):
        i = sub.index.get_loc(d)
        if i < 252 or sub.iloc[i - 252: i + 1].isna().any().any() or mom.loc[d].isna().any():
            continue
        rows[d] = caa_decide(sub.iloc[i - 252: i + 1], mom.loc[d], universe=universe, variant=variant)
    decided = pd.DataFrame(rows).T.fillna(0.0).sort_index() if rows else pd.DataFrame(index=pd.DatetimeIndex([]))
    decided["CASH"] = 0.0
    return hold_monthly(decided, index, fill={"CASH": 1.0})


# ---------- GitHub TQQQ repositories (legacy github-tqqq-repos, SPEC section 2) ----------

NFCI_THRESHOLD = 0.4


def persist(comb: pd.Series, n: int = 2) -> pd.Series:
    """The signal takes the value of `comb` once it has been the same for at least `n` sessions in a row; it starts at 0."""
    c = comb.to_numpy()
    out, sig, run = np.zeros(len(c)), 0.0, 1
    for i in range(len(c)):
        if i > 0:
            run = run + 1 if c[i] == c[i - 1] else 1
            if run >= n and not np.isnan(c[i]):
                sig = c[i]
        out[i] = sig
    return pd.Series(out, index=comb.index)


def hysteresis(dd: pd.Series, close_below: float = -0.20, open_above: float = -0.10, init: float = 1.0) -> pd.Series:
    """1 until the drawdown falls below -20%, 0 until it recovers above -10%, held in between."""
    d = dd.to_numpy()
    out, g = np.full(len(d), np.nan), init
    for i, x in enumerate(d):
        if np.isnan(x):
            continue
        g = 0.0 if x < close_below else 1.0 if x > open_above else g
        out[i] = g
    return pd.Series(out, index=dd.index)


def gate_signal(px: pd.Series) -> pd.Series:
    """tqqq-gate: g1 20-day volatility under 35%, g2 the 20-day over the 250-day volatility under 1.10, g3 the drawdown from the 250-day high with the -20% / -10%
    hysteresis; the combination counts once it holds for two sessions. 0 until 250 returns exist."""
    r = px.pct_change(fill_method=None)
    v20, v250 = r.rolling(20).std() * np.sqrt(252), r.rolling(250).std() * np.sqrt(252)
    dd = px / px.rolling(250).max() - 1
    g3 = hysteresis(dd.where(v250.notna()))
    comb = (((v20 < 0.35) & (v20 / v250 < 1.10)).astype(float) * g3).where(v250.notna())
    first = comb.first_valid_index()
    out = pd.Series(0.0, index=px.index)
    if first is not None:
        out.loc[first:] = persist(comb.loc[first:]).to_numpy()
    return out


def bot_machine(above, strong, atr_pct, vix, mom_ok) -> np.ndarray:
    """TQQQ-Bot steps 1-4, 6 and 7 (no breadth, multiplier 1): below the SMA200 flat; base 1 with the SMA50 over the SMA200 else 0.5; an ATR above 3.5% goes flat
    and sets the extreme mode, which clears only at 3.0% or below; the multiplier 1 / 0.75 / 0.5 by ATR under 1.5% / 2.5%; VIX above 35 caps at 0.5; coming
    back from flat needs the 20-day momentum. NaN features mean no data: flat."""
    out, extreme, last = np.zeros(len(above)), False, None
    for t in range(len(above)):
        if np.isnan(atr_pct[t]):
            tgt, regime = 0.0, None
        elif not above[t]:
            tgt, regime, extreme = 0.0, "BEAR", False
        else:
            base = 1.0 if strong[t] else 0.5
            if atr_pct[t] > 0.035:
                tgt, regime, extreme = 0.0, "ATR_EXTREME", True
            elif extreme and atr_pct[t] > 0.030:
                tgt, regime = 0.0, "ATR_REENTRY_WAIT"
            else:
                extreme = False
                mult = 1.0 if atr_pct[t] < 0.015 else 0.75 if atr_pct[t] < 0.025 else 0.5
                tgt, regime = base * mult, "BULL"
                if vix[t] > 35:
                    tgt = min(tgt, 0.5)
        if last in (None, "BEAR", "ATR_EXTREME", "MOMENTUM_WAIT") and tgt > 0 and not mom_ok[t]:
            tgt, regime = 0.0, "MOMENTUM_WAIT"
        out[t], last = tgt, regime
    return out


def bot_target(qqq: pd.Series, vix: pd.Series) -> pd.Series:
    """The bot's `ATR` is the 14-day mean of |daily return| (a fraction), as in the repository's code."""
    sma200, sma50 = qqq.rolling(200).mean(), qqq.rolling(50).mean()
    atr_pct = qqq.pct_change(fill_method=None).abs().rolling(14).mean().where(sma200.notna())
    mom = (qqq > qqq.shift(20)) | qqq.shift(20).isna()
    v = vix.reindex(qqq.index.union(vix.index)).ffill().reindex(qqq.index).fillna(0.0)
    return pd.Series(bot_machine((qqq > sma200).to_numpy(), (sma50 > sma200).to_numpy(), atr_pct.to_numpy(), v.to_numpy(), mom.to_numpy()), qqq.index)


def circuit_breaker_state(state: str, nav: float, peak: float) -> str:
    if state == "STOP":
        return "OK" if nav >= peak * 0.60 * 1.10 else "STOP"
    dd = nav / peak - 1
    return "STOP" if dd <= -0.40 else "HALT" if dd <= -0.30 else "WARNING" if dd <= -0.20 else "OK"


def circuit_breaker(target: pd.Series, r_on: pd.Series, r_off: pd.Series, delay: int = 1) -> pd.Series:
    """risk.py of the bot on the slice's own NAV before tax: STOP (drawdown of 40% from the peak) freezes the weight until the NAV is back to 66% of the peak, HALT
    (30%) only lets it fall. A decision of t pays from the return of t + delay + 1, as the ruler does. An approximation of the repository's absorbing state."""
    tg, ro, rf = target.to_numpy(), r_on.fillna(0).to_numpy(), r_off.fillna(0).to_numpy()
    out = np.zeros(len(tg))
    nav = peak = 1.0
    state = "OK"
    for t in range(len(tg)):
        k = t - delay - 1
        h = out[k] if k >= 0 else 0.0
        nav *= 1 + h * ro[t] + (1 - h) * rf[t]
        peak = max(peak, nav)
        state = circuit_breaker_state(state, nav, peak)
        prev = out[t - 1] if t > 0 else 0.0
        out[t] = prev if state == "STOP" else min(tg[t], prev) if state == "HALT" else tg[t]
    return pd.Series(out, index=target.index)


def med41_machine(p, med, slope, below, over: float = 1.55, exit_: float = 0.72, slope_max: float = 0.20, below_min: int = 10) -> np.ndarray:
    """networthcast #41: normal; over (price above 1.55 times the 250-day median); crash (price under 0.72 times it with a falling slope, ten closes in a row under it);
    from a crash back to normal above 0.72 times the median. normal holds TQQQ; over and crash hold cash (the original goes short in over)."""
    out, state = np.empty(len(p), dtype=object), "normal"
    for t in range(len(p)):
        if not (med[t] > 0 and p[t] > 0 and not np.isnan(slope[t])):
            out[t] = None
            continue
        if state in ("normal", "over"):
            if p[t] > med[t] * over:
                state = "over"
            elif p[t] < med[t] * exit_ and slope[t] < slope_max and below[t] >= below_min:
                state = "crash"
            else:
                state = "normal"
        elif p[t] > med[t] * exit_:
            state = "normal"
        out[t] = state
    return out


def consecutive_below(px: pd.Series, center: pd.Series) -> pd.Series:
    b = (px < center).to_numpy()
    out, run = np.zeros(len(b), int), 0
    for t, x in enumerate(b):
        run = run + 1 if x else 0
        out[t] = run
    return pd.Series(out, index=px.index)


def med41_state(px: pd.Series, window: int = 250) -> pd.Series:
    med = px.rolling(window).median()
    slope = (med / med.shift(63)) ** 4 - 1
    return pd.Series(med41_machine(px.to_numpy(), med.fillna(0).to_numpy(), slope.to_numpy(), consecutive_below(px, med).to_numpy()), index=px.index)


def nfci_daily(nfci: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """Each weekly reading is usable from 7 calendar days after its observation date."""
    avail = pd.Series(nfci.to_numpy(), index=nfci.index + pd.Timedelta(days=7))
    return avail[~avail.index.duplicated(keep="last")].reindex(index.union(avail.index)).ffill().reindex(index)


def nfci_veto(nf: pd.Series, crash: pd.Series) -> pd.Series:
    """The "cycle" veto of #44: armed when the NFCI crosses above 0.4, dropped when it is back at 0.4 or below or after a cycle (the price engine going through a
    crash and coming out of it while vetoed)."""
    x, c = nf.to_numpy(), crash.to_numpy()
    out = np.zeros(len(x), bool)
    active = cycle = prev = False
    for t in range(len(x)):
        above = bool(np.isfinite(x[t]) and x[t] > NFCI_THRESHOLD)
        if above and not prev:
            active, cycle = True, False
        if not above:
            active = False
        if active:
            if c[t]:
                cycle = True
            elif cycle:
                active = False
        out[t], prev = active, above
    return pd.Series(out, index=nf.index)


def dip_machine(ratio, r) -> np.ndarray:
    """bull_sniper: with a position and the price under 0.97 times the SMA200 sell everything; otherwise, above 1.04 times it and a fall of more than 1%, buy one lot of 20%, up to five."""
    out, lots = np.zeros(len(ratio), int), 0
    for t in range(len(ratio)):
        if lots > 0 and ratio[t] < 0.97:
            lots = 0
        elif ratio[t] > 1.04 and r[t] < -0.01 and lots < 5:
            lots += 1
        out[t] = lots
    return out


def boll_machine(below, spy2) -> np.ndarray:
    """VOO-TQQQ switch: in the S&P until the Nasdaq closes under its 100-day lower Bollinger band, then in TQQQ until the S&P falls 3% in two days."""
    out, inside = np.zeros(len(below), bool), False
    for t in range(len(below)):
        if not inside and below[t]:
            inside = True
        if inside and spy2[t] < -0.03:
            inside = False
        out[t] = inside
    return out


def github(rule: str, *, qqq: pd.Series, tqqq: pd.Series, spy: pd.Series, tlt: pd.Series | None = None, nfci: pd.Series | None = None, vix: pd.Series | None = None) -> pd.DataFrame:
    """One of the 11 candidates as weights on TQQQ / CASH (TLT, SPY or UPRO / IEF where the rule says) on the sessions of `qqq`. `qqq`, `tqqq`, `spy` are total-return
    levels (the signals read QQQ, the rule's own TQQQ, SPY); `tlt` is read only for GATE_TLT and `nfci`, `vix` for the rules that use them."""
    idx = qqq.index
    if rule in ("GATE", "GATE_TLT"):
        return two(gate_signal(qqq), "TQQQ", "CASH" if rule == "GATE" else "TLT")
    if rule == "GATE_VT":
        s60 = qqq.pct_change(fill_method=None).rolling(60).std() * np.sqrt(252)
        w = (0.25 / (3 * s60)).clip(upper=1.0).fillna(0.0) * gate_signal(qqq)
        return pd.DataFrame({"TQQQ": w, "CASH": 1.0 - w})
    if rule in ("BOT", "BOT_CB"):
        w = bot_target(qqq, vix)
        if rule == "BOT_CB":
            w = circuit_breaker(w, tqqq.pct_change(fill_method=None), pd.Series(0.0, idx))
        return pd.DataFrame({"TQQQ": w, "CASH": 1.0 - w})
    if rule in ("MED41", "MED44"):
        st = med41_state(tqqq)
        on = st.eq("normal")
        if rule == "MED44":
            on = on & ~nfci_veto(nfci_daily(nfci, idx), st.eq("crash"))
        return two(on, "TQQQ", "CASH")
    if rule == "LRS_NFCI":
        on = ma_signal(qqq, 200).astype(bool)
        veto = nfci_veto(nfci_daily(nfci, idx), ~on)
        w = two(on, "TQQQ", "CASH")
        return w.mul(~veto, axis=0).assign(CASH=lambda d: d["CASH"] + veto.astype(float))
    if rule == "OURS_NFCI":
        on = ma_signal(spy, 200, enter=0.02, exit=0.02).astype(bool)
        veto = nfci_veto(nfci_daily(nfci, idx), ~on)
        w = two(on, "UPRO", "IEF")
        return w.mul(~veto, axis=0).assign(CASH=veto.astype(float))
    if rule == "DIP":
        sma = qqq.rolling(200).mean()
        lots = dip_machine((qqq / sma).fillna(1.0).to_numpy(), qqq.pct_change(fill_method=None).fillna(0).to_numpy())
        w = pd.Series(lots * 0.2, idx)
        return pd.DataFrame({"TQQQ": w, "CASH": 1.0 - w})
    if rule == "BOLL":
        m, sd = qqq.rolling(100).mean(), qqq.rolling(100).std()
        rs = spy.pct_change(fill_method=None)
        inside = boll_machine((qqq <= m - 2 * sd).to_numpy(), (rs + rs.shift(1)).fillna(0).to_numpy())
        return two(pd.Series(inside, idx), "TQQQ", "SPY")
    raise KeyError(f"unknown GitHub rule {rule!r}: one of {GITHUB_RULES}")


GITHUB_RULES = ["GATE", "GATE_TLT", "GATE_VT", "BOT", "BOT_CB", "MED41", "MED44", "LRS_NFCI", "OURS_NFCI", "DIP", "BOLL"]


# ---------- tactical asset allocation: GEM, DAA canary, Carver (legacy taa-vs-sleeve, SPEC section 3) ----------

CARVER_SCALARS = {(16, 64): 4.10, (32, 128): 2.79, (64, 256): 1.91}
CARVER_FDM, CARVER_CAP, CARVER_BUFFER, CARVER_LONG, CARVER_MIN_Q, CARVER_TAU = 1.08, 20.0, 0.10, 2560, 256, 0.48
TAA_RULES = ["GEM_LETF", "DAA_CANARY", "EWMAC3", "CARVER_VT", "CARVER_VA"]


def monthly_return(level: pd.Series, k: int, me: pd.DatetimeIndex) -> pd.Series:
    m = level.reindex(me)
    return m / m.shift(k) - 1


def gem(spy: pd.Series, exus: pd.Series, cash: pd.Series, exus_leg: pd.Series, index: pd.DatetimeIndex) -> pd.DataFrame:
    """Antonacci's GEM on the sleeve, monthly: with the S&P's 12-month return above the T-bill's, hold UPRO if it is at least the ex-US index's, otherwise the 2x ex-US
    fund (`exus_leg` names the column: EFOX); with it below, IEF. Cash-free: IEF before the first signal. Columns UPRO, EFOX, IEF."""
    me = month_ends(index)
    g = pd.DataFrame({"spy": monthly_return(spy, 12, me), "exus": monthly_return(exus, 12, me), "cash": monthly_return(cash, 12, me)})
    ok = g.notna().all(axis=1)
    on = ok & (g.spy > g.cash)
    us = on & (g.spy >= g.exus)
    x = pd.DataFrame({"UPRO": us.astype(float), "EFOX": (on & ~us).astype(float), "IEF": (~on).astype(float)}).where(ok)
    return hold_monthly(x, index, fill={"UPRO": 0.0, "EFOX": 0.0, "IEF": 1.0})


def daa(vwo: pd.Series, bnd: pd.Series, index: pd.DatetimeIndex) -> pd.DataFrame:
    """Keller and Keuning's canaries VWO and the aggregate bond (VBMFX): the number b of them with 13612W at or below 0 moves b / 2 of the slice from UPRO to IEF (B = 2)."""
    m = pd.DataFrame({"vwo": momentum_13612(vwo.dropna(), weighted=True), "bnd": momentum_13612(bnd.dropna(), weighted=True)}).dropna()
    frac = 1 - (m <= 0).sum(axis=1) / 2
    x = pd.DataFrame({"UPRO": frac, "IEF": 1 - frac})
    return hold_monthly(x.loc[x.index.intersection(index)], index, fill={"UPRO": 0.0, "IEF": 1.0})


def vol_blend(px: pd.Series) -> pd.Series:
    """Carver's daily volatility: 0.7 x the exponential deviation of the returns (span 32) + 0.3 x its 10-year (2,560 sessions) mean."""
    s = px.pct_change(fill_method=None).ewm(span=32, adjust=True, min_periods=32).std()
    return 0.7 * s + 0.3 * s.rolling(CARVER_LONG, min_periods=CARVER_LONG).mean()


def vol_multiplier(sd: pd.Series) -> pd.Series:
    """Strategy 13: V = annualised vol over its 10-year mean, Q its quantile in its own history up to t, M = EWMA (span 10) of 2 - 1.5 Q; 1 while V has under 256 observations."""
    sa = 16 * sd
    v = (sa / sa.rolling(CARVER_LONG, min_periods=CARVER_LONG).mean()).dropna()
    n = np.arange(1, len(v) + 1)
    q = (v.expanding().rank(method="max") - 1) / np.maximum(n - 1, 1)
    m_raw = (2 - 1.5 * q).where(n >= CARVER_MIN_Q, 1.0).reindex(sd.index).fillna(1.0)
    return m_raw.ewm(span=10, adjust=False).mean()


def carver_forecast(px: pd.Series, sd: pd.Series, mult: pd.Series | None = None) -> pd.Series:
    """The three EWMAC (16/64, 32/128, 64/256) on the price over its blended volatility, each with its scalar and a cap of 20, averaged with the diversification multiplier 1.08 and capped again.
    (`oq_tools.signals.trend.ewmac` normalises by the deviation of price changes over the slow window, the legacy variant; Carver's own volatility is the blend above, so the rule has its own.)"""
    fs = []
    for (f, s), c in CARVER_SCALARS.items():
        raw = (px.ewm(span=f, adjust=False).mean() - px.ewm(span=s, adjust=False).mean()) / (px * sd)
        if mult is not None:
            raw = raw * mult
        fs.append((c * raw).clip(-CARVER_CAP, CARVER_CAP))
    return (CARVER_FDM * (fs[0] + fs[1] + fs[2]) / 3).clip(-CARVER_CAP, CARVER_CAP)


def buffered(opt: pd.Series, navg: pd.Series) -> pd.Series:
    """Carver's buffer: no trade while the position is within B = 0.10 x N_avg of the optimum, otherwise to the nearest edge; in [0, 1]. NaN before the first valid optimum."""
    o, a = opt.to_numpy(float), navg.to_numpy(float)
    out, pos = np.full(len(o), np.nan), np.nan
    for t in range(len(o)):
        if not (np.isnan(o[t]) or np.isnan(a[t])):
            b = CARVER_BUFFER * a[t]
            if np.isnan(pos):
                pos = o[t]
            elif pos < o[t] - b:
                pos = o[t] - b
            elif pos > o[t] + b:
                pos = o[t] + b
            pos = min(max(pos, 0.0), 1.0)
        out[t] = pos
    return pd.Series(out, index=opt.index)


def carver(spy: pd.Series, rule: str) -> pd.DataFrame:
    """EWMAC3 (long-only forecast, N_avg 1), CARVER_VT (N_avg = tau / (3 x annualised vol), tau 0.48) and CARVER_VA (the same with the volatility regime attenuation).
    The fraction of the slice in UPRO is the buffered position; the rest is IEF."""
    sd = vol_blend(spy)
    f = carver_forecast(spy, sd, vol_multiplier(sd) if rule == "CARVER_VA" else None).clip(lower=0)
    navg = pd.Series(1.0, spy.index) if rule == "EWMAC3" else CARVER_TAU / (3 * 16 * sd)
    frac = buffered((f / 10 * navg).clip(upper=1.0), navg).fillna(0.0)
    return pd.DataFrame({"UPRO": frac, "IEF": 1.0 - frac})


def taa(rule: str, *, spy: pd.Series, index: pd.DatetimeIndex, vxus: pd.Series | None = None, cash: pd.Series | None = None, efox: pd.Series | None = None,
        vwo: pd.Series | None = None, bnd: pd.Series | None = None) -> pd.DataFrame:
    if rule == "GEM_LETF":
        return gem(spy, vxus, cash, efox, index)
    if rule == "DAA_CANARY":
        return daa(vwo, bnd, index)
    if rule in ("EWMAC3", "CARVER_VT", "CARVER_VA"):
        return carver(spy, rule).reindex(index)
    raise KeyError(f"unknown TAA rule {rule!r}: one of {TAA_RULES}")


# ---------- the base (the published slice) ----------

def base_weights(spy: pd.Series) -> pd.DataFrame:
    """The published slice: SPY against its SMA200 with a +-2% band, UPRO while on, IEF while off."""
    return two(ma_signal(spy, 200, enter=0.02, exit=0.02), "UPRO", "IEF")


# ---------- the 65 configurations ----------

def cells() -> dict[str, str]:
    """rule id -> family, in the order of the pre-registration. One assert per family: a count that drifts from the registered one stops the run."""
    from scripts import TV_RULES, TV_UNIVERSES   # noqa: PLC0415  (scripts.py needs pandas only; kept out of the module's import time)

    out: dict[str, str] = {}
    out |= {r: "carlson" for r in ("CARLSON", "CARLSON_EFFRX", "CARLSON_ZERO")}
    out |= {r: "four_signal" for r in FS4_VARIANTS}
    out |= {f"CAA_{v}" if v != "STD" else "CAA_STD": "caa" for v in CAA_VARIANTS}
    out["CAA_AUTHOR_STD"] = "caa"
    out |= {r: "github" for r in GITHUB_RULES}
    out |= {f"{u}_{r}": "tradingview" for u in TV_UNIVERSES for r in TV_RULES}
    out |= {r: "taa" for r in TAA_RULES}
    for fam, n in FAMILY_COUNTS.items():
        got = sum(1 for v in out.values() if v == fam)
        assert got == n, f"family {fam}: {got} configurations, registered {n}"
    assert len(out) == sum(FAMILY_COUNTS.values()) == 65
    return out
