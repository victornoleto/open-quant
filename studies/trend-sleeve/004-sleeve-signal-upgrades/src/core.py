"""Study trend-sleeve/004: the rules of three upgrades of the 20% slice (SMA200 +-2% on SPY -> UPRO, IEF while off): a window whose length follows the volatility (the discrete and the continuous
maps, VIDYA200, and the 50-cell map of vehicles and windows), TAT-SMA200-MACRO (off without a recession alarm sits in SPY, off with the alarm in IEF, and the legacy's other seven configurations),
and Octa Price K6 on QLD or TQQQ beside a parallel slice (managed futures, gold, gold with trend, both, the base slice, T-bills), plus the frozen swap rule and the Sortino and its bootstrap.

Study return-stacking/004's code (the signal, the position, the portfolio curve), portfolio/000's (the portfolio), trend-sleeve/001's (the difference curve, the inverse-volatility weight, the Sharpe bootstrap), trend-sleeve/002's (the paired
difference and `p_beats`) and trend-sleeve/003's (the curve with the final liquidation) are loaded from their files, never copied and never edited; the signals come from `oq_tools.signals`. The ideas are
ported from the legacy `tat-dynamic-window`, `tat-sleeve-upgrade` and `octa-k6-diversifier`, adapted, not imported. Everything takes plain arrays, series or frames, so the tests run on synthetic data.
"""

from __future__ import annotations

import importlib.util
import math
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.signals.composite import recession_alarm, vote
from oq_tools.signals.trend import band, ma_signal, realized_vol, roc, roc_signal, rsi, rsi_signal, variable_sma, vidya
from oq_tools.validation.bootstrap import stationary_indices

STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BAND = 0.02
WARMUP = 300                    # sessions before a dynamic window may switch on (the longest window)
MIN_OBS = 504                   # observations of the metric before its percentiles exist
N_BASE = 200
N_LO, N_HI = 50, 300
DISCRETE = {"A": (225, 200, 100), "B": (150, 200, 300)}     # calm, medium, tense
VEHICLES = ("SSO", "UPRO", "QLD", "TQQQ", "SPY>TQQQ")
LEG = {"SSO": "SPY", "UPRO": "SPY", "SPY>TQQQ": "SPY", "QLD": "QQQ", "TQQQ": "QQQ"}
ON_ASSET = {"SSO": "SSO", "UPRO": "UPRO", "QLD": "QLD", "TQQQ": "TQQQ", "SPY>TQQQ": "TQQQ"}
WINDOWS = (50, 100, 150, 200, 225)
AVERAGES = ("sma", "ema")
MAPS = ("disc", "cont")
DIRECTIONS = ("A", "B")
METRICS = ("VIX", "RV")
SLICES = ("D1", "D2", "D3", "D4", "D5")
FIXED_W = (0.80, 0.70, 0.60, 0.50)
MACRO_CONFIGS = ("TAT+MFGLD-IV", "TAT50+MFGLD50", "SSO", "MACRO", "MACRO+MFGLD-IV", "SPY>TQQQ", "MACRO-TQQQ", "MACRO-UPRO")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_019():
    """Study trend-sleeve/003's core (`curve`, `Curves`), under another module name; it also loads studies return-stacking/004, portfolio/000, trend-sleeve/001 and trend-sleeve/002's code."""
    return _load("core_019", STUDIES / "trend-sleeve/003-sleeve-vehicle" / "src" / "core.py")


def load_018():
    return load_019().load_018()


def load_017():
    return load_019().load_017()


def load_015():
    return load_019().load_015()


def load_013():
    return load_019().load_013()


def load_run_013():
    return load_019().load_run_013()


def load_run_015():
    return load_019().load_run_015()


# ---- the metric of the volatility and its references ---------------------------------------------------------

def vix_chain(vxo: pd.Series, vix: pd.Series, cut="1990-01-02") -> pd.Series:
    """The VIX history of the SPY leg: the old index (VXO) before `cut` and the VIX from `cut` on."""
    cut = pd.Timestamp(cut)
    return pd.concat([vxo.dropna()[vxo.dropna().index < cut], vix.dropna()[vix.dropna().index >= cut]]).sort_index()


def lagged_metric(level: pd.Series, index: pd.DatetimeIndex, lag: int = 1) -> pd.Series:
    """An index level (it closes after the exchange) put on the sessions of `index` (forward-filled) and read `lag` sessions later: the value a rule may use at the close of t is the one of t - `lag`."""
    return level.dropna().reindex(level.dropna().index.union(index)).ffill().reindex(index).shift(lag)


def rv_metric(px: pd.Series, n: int = 21) -> pd.Series:
    """21-session realised volatility of the log returns, times sqrt(252), up to and including t."""
    return realized_vol(px, n, log=True)


def references(m: pd.Series, min_obs: int = MIN_OBS) -> pd.DataFrame:
    """The expanding median and 60th and 90th percentiles of the metric up to and including t, NaN until `min_obs` observations exist."""
    e = m.expanding(min_periods=min_obs)
    return pd.DataFrame({"p60": e.quantile(0.60), "med": e.median(), "p90": e.quantile(0.90)})


def regime(m: pd.Series, refs: pd.DataFrame) -> pd.Series:
    """0 calm (m <= p60), 1 medium (p60 < m <= p90), 2 tense (m > p90); NaN where the metric or its references are missing."""
    out = pd.Series(np.where(m > refs["p90"], 2.0, np.where(m > refs["p60"], 1.0, 0.0)), m.index)
    return out.where(m.notna() & refs["p90"].notna())


def n_discrete(m: pd.Series, direction: str, refs: pd.DataFrame | None = None) -> pd.Series:
    """The window of the discrete map by regime (A: 225 / 200 / 100, B: 150 / 200 / 300), 200 where the regime is unknown."""
    if direction not in DIRECTIONS:
        raise ValueError(f"direction must be 'A' or 'B', got {direction!r}")
    reg = regime(m, references(m) if refs is None else refs)
    return reg.map(dict(enumerate(DISCRETE[direction]))).astype(float).fillna(float(N_BASE))


def n_continuous(m: pd.Series, direction: str, refs: pd.DataFrame | None = None) -> pd.Series:
    """The window of the continuous map, clip(round(200 (median / m)^k), 50, 300) with k = +1 (A) or -1 (B); 200 where the metric or the median is missing."""
    if direction not in DIRECTIONS:
        raise ValueError(f"direction must be 'A' or 'B', got {direction!r}")
    med = (references(m) if refs is None else refs)["med"]
    k = 1.0 if direction == "A" else -1.0
    with np.errstate(divide="ignore", invalid="ignore"):
        n = np.round(N_BASE * (med / m.where(m > 0)) ** k)
    return n.clip(N_LO, N_HI).fillna(float(N_BASE))


def dynamic_label(kind: str, direction: str, metric: str) -> str:
    return f"D-{kind}-{direction}-{metric}"


def dynamic_labels() -> list[str]:
    """The 8 labels of the maps (discrete and continuous, two directions, two metrics); VIDYA200 is the ninth rule of a vehicle."""
    return [dynamic_label(k, d, m) for k in MAPS for d in DIRECTIONS for m in METRICS]


def dynamic_rules() -> list[tuple[str, str]]:
    """The 45 registered (vehicle, rule) pairs: 9 rules (8 maps and VIDYA200) on each of the 5 vehicles."""
    return [(v, r) for v in VEHICLES for r in [*dynamic_labels(), "VIDYA200"]]


def map_rules() -> list[tuple[str, int, str]]:
    """The 50 cells of the map: vehicle x window x average."""
    return [(v, n, a) for v in VEHICLES for n in WINDOWS for a in AVERAGES]


def direction_of(rule: str) -> str:
    """'A' or 'B' for a dynamic rule (VIDYA200 is direction A: a volatile market speeds it up)."""
    return "A" if rule == "VIDYA200" else rule.split("-")[2]


# ---- the states ---------------------------------------------------------------------------------------------------

def _masked(ma: pd.Series, warmup: int = WARMUP) -> pd.Series:
    """The average with its first `warmup - 1` values dropped: a band on it is off until `warmup` closes exist."""
    return ma.where(np.arange(len(ma)) >= warmup - 1)


def dynamic_state(px: pd.Series, n_t: pd.Series) -> pd.Series:
    """The band +-2% on the average whose length is `n_t` on each day (`oq_tools.signals.trend.variable_sma`), off until 300 closes exist."""
    return band(px, _masked(variable_sma(px, n_t)), BAND, BAND)


def vidya_state(px: pd.Series) -> pd.Series:
    """The band +-2% on VIDYA with the 200-day constant, off until 300 closes exist."""
    return band(px, _masked(vidya(px, N_BASE, 9, 30)), BAND, BAND)


def map_state(px: pd.Series, n: int, avg: str) -> pd.Series:
    """The fixed-window cell of the map: `ma_signal(px, n, kind=avg, enter=.02, exit=.02)`."""
    return ma_signal(px, n, kind=avg, enter=BAND, exit=BAND)


def rule_state(px: pd.Series, rule: str, metrics: dict) -> pd.Series:
    """The state of a dynamic rule on the signal series `px`: `metrics` maps 'VIX' and 'RV' to the metric already on the sessions of `px` (the VIX lagged)."""
    if rule == "VIDYA200":
        return vidya_state(px)
    _, kind, direction, metric = rule.split("-")
    m = metrics[metric]
    n = n_discrete(m, direction) if kind == "disc" else n_continuous(m, direction)
    return dynamic_state(px, n)


def held(state: pd.Series, lag: int) -> pd.Series:
    """The state `lag` sessions earlier as the target weight of the day: the signal of the close of t is traded at the close of t + `lag` (`lag` 1 is the base, 0 the same close, 2 one session later)."""
    if lag < 0:
        raise ValueError(f"lag must be at least 0, got {lag}")
    return state.shift(lag, fill_value=0).astype(float)


# ---- the weights of a slice ---------------------------------------------------------------------------------------

def _clean(w: pd.DataFrame) -> pd.DataFrame:
    return w.loc[:, (w != 0).any(axis=0)]


def slice_weights(h: pd.Series, on: str, off: str) -> pd.DataFrame:
    """The slice alone: `on` while the held state is 1, `off` otherwise (one column when they are the same asset)."""
    if on == off:
        return pd.DataFrame({on: pd.Series(1.0, h.index)})
    return _clean(pd.DataFrame({on: h, off: 1.0 - h}))


def macro_weights(h: pd.Series, alarm: pd.Series, on: str = "UPRO", off_calm: str = "SPY", off_alarm: str = "IEF") -> pd.DataFrame:
    """TAT-SMA200-MACRO: `on` while the held state is 1; while it is 0, `off_alarm` when the (equally held) alarm is on and `off_calm` when it is not."""
    parts = [(on, h), (off_alarm, (1.0 - h) * alarm), (off_calm, (1.0 - h) * (1.0 - alarm))]
    w = pd.DataFrame(index=h.index)
    for col, x in parts:
        w[col] = w[col] + x if col in w else x
    return _clean(w)


def parallel(w_main, a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    """`w_main` (a number or a daily series) of the weights `a` and the rest of the weights `b`, columns added."""
    w = pd.Series(float(w_main), a.index) if np.isscalar(w_main) else w_main.reindex(a.index)
    out = a.mul(w, axis=0).add(b.mul(1.0 - w, axis=0), fill_value=0.0)
    return _clean(out)


def compose(slice_w: pd.DataFrame, base: dict, weight: float) -> pd.DataFrame:
    """A portfolio of the constant weights `base` and a slice of `weight` (columns added); with an empty `base` and weight 1 the slice alone."""
    w = slice_w * weight
    for col, x in base.items():
        w[col] = w[col] + x if col in w else x
    return w


def leg_returns(w: pd.DataFrame, rets: pd.DataFrame) -> pd.Series:
    """Daily return of the target weights `w` held from the close of each day: sum of the weight of t - 1 times the return of t (no cost)."""
    return (w.shift(1) * rets[w.columns]).sum(axis=1).fillna(0.0)


# ---- Octa K6 ------------------------------------------------------------------------------------------------------

def octa_votes(px: pd.Series) -> pd.DataFrame:
    """The 8 votes on QQQ: close above SMA10, EMA200, SMA250, EMA250; ROC 20, 60 and 120 above 0; RSI14 above 50."""
    return pd.DataFrame({"sma10": ma_signal(px, 10), "ema200": ma_signal(px, 200, kind="ema"), "sma250": ma_signal(px, 250), "ema250": ma_signal(px, 250, kind="ema"),
                         "roc20": roc_signal(px, 20), "roc60": roc_signal(px, 60), "roc120": roc_signal(px, 120), "rsi14": rsi_signal(px, 14)})


def octa_state(px: pd.Series, k: int = 6) -> pd.Series:
    """Octa Price K6: on with at least `k` of the 8 votes."""
    return vote(octa_votes(px), k)


def octa_slacks(px: pd.Series) -> pd.DataFrame:
    """How far each vote is from flipping, as a fraction: |close / average - 1| for the averages, |ROC| and |RSI - 50| / 50; NaN in a warm-up."""
    from oq_tools.signals.trend import ema, sma
    out = {"sma10": (px / sma(px, 10) - 1).abs(), "ema200": (px / ema(px, 200) - 1).abs(), "sma250": (px / sma(px, 250) - 1).abs(), "ema250": (px / ema(px, 250) - 1).abs()}
    out.update({f"roc{n}": roc(px, n).abs() for n in (20, 60, 120)})
    out["rsi14"] = (rsi(px, 14) - 50).abs() / 50
    return pd.DataFrame(out)


def signal_margin(votes: pd.DataFrame, slacks: pd.DataFrame, state: pd.Series, bounds=(0.0025, 0.005)) -> dict:
    """On each switch of the Octa state, the smallest slack among the votes that changed value that day (the ones that could undo it with a small move of the close); the share of switches under each bound and the share of sessions with 5 or 6 votes (one from the threshold)."""
    sw = state.diff().abs().fillna(0) > 0
    flipped = votes.diff().abs().fillna(0) > 0
    mins = slacks.where(flipped).min(axis=1)[sw].dropna()
    n = votes.sum(axis=1)
    return {"switches": int(sw.sum()), "with_slack": int(len(mins)), "share_5_or_6_votes": float(((n >= 5) & (n <= 6)).mean()),
            **{f"under_{b * 100:g}pct": float((mins < b).mean()) if len(mins) else float("nan") for b in bounds}}


def div_leg(div: str, index: pd.DatetimeIndex, h_base: pd.Series, h_gold: pd.Series) -> pd.DataFrame:
    """The parallel slice of Octa as target weights summing to 1: D0 T-bills (the TBILL column), D1 managed futures, D2 gold, D3 gold while its held state is 1 and IEF otherwise, D4 half and half,
    D5 the base slice (UPRO while its held state is 1, IEF otherwise)."""
    one = pd.Series(1.0, index)
    if div == "D0":
        return pd.DataFrame({"TBILL": one})
    if div == "D1":
        return pd.DataFrame({"MF": one})
    if div == "D2":
        return pd.DataFrame({"GLD": one})
    if div == "D3":
        return pd.DataFrame({"GLD": h_gold, "IEF": 1.0 - h_gold})
    if div == "D4":
        return pd.DataFrame({"MF": one / 2, "GLD": one / 2})
    if div == "D5":
        return pd.DataFrame({"UPRO": h_base, "IEF": 1.0 - h_base})
    raise ValueError(f"unknown slice {div!r}: the registered slices are D0 to D5")


def octa_leg(h_octa: pd.Series, leg: str) -> pd.DataFrame:
    """Octa as target weights: the leveraged fund `leg` (QLD or TQQQ) while the held state is 1, ZROZ otherwise."""
    return pd.DataFrame({leg: h_octa, "ZROZ": 1.0 - h_octa})


def octa_config_names() -> list[str]:
    """The 30 configurations of a leg and an execution: Octa alone, D1 to D5 at four fixed weights and at IV36 (25), and the T-bill control D0 at the four fixed weights."""
    return ["OCTA", *[f"{d}_{round(w * 100)}" for d in SLICES for w in FIXED_W], *[f"{d}_IV36" for d in SLICES], *[f"D0_{round(w * 100)}" for w in FIXED_W]]


def control_of(name: str) -> str:
    """The T-bill control a combination is compared with: D0 at its own fixed weight, and for IV36 the matched control (the same variable weight, 'D0_IV36_<slice>')."""
    d, _, w = name.partition("_")
    return f"D0_{w}" if w != "IV36" else f"D0_IV36_{d}"


def octa_recommendation(tests: dict, sharpe: dict, sharpe_long: dict, p_min: float = 0.95) -> str | None:
    """The legacy's criterion: among the combinations (not the D5 control) whose Sharpe is above its T-bill control's with P of at least `p_min`, the highest Sharpe on MAIN, provided its Sharpe on
    LONG is above Octa alone's; None when no combination diversifies."""
    ok = [k for k, p in tests.items() if not k.startswith(("D5", "D0")) and p >= p_min]
    if not ok:
        return None
    best = max(ok, key=lambda k: sharpe[k])
    return best if sharpe_long[best] > sharpe_long["OCTA"] else None


# ---- the statistics -----------------------------------------------------------------------------------------------

def sortino_of(excess) -> float:
    """Annualised Sortino of monthly excess returns: the mean over the downside deviation (the root mean square of min(excess, 0)), times the square root of 12; 0 when nothing is below zero."""
    x = np.asarray(excess, dtype=float)
    dd = math.sqrt(float((np.minimum(x, 0.0) ** 2).mean()))
    return float(x.mean() / dd * math.sqrt(12)) if dd > 1e-12 else 0.0


def sortino_p(a, b, *, paths: int = 5000, mean_block: float = 12, seed: int = 0) -> float:
    """P(Sortino of `a` above Sortino of `b`): paired stationary bootstrap of two monthly excess-return series of the same months."""
    x = np.column_stack([np.asarray(a, dtype=float), np.asarray(b, dtype=float)])
    n = len(x)
    rng = np.random.default_rng(seed)
    wins = 0
    for _ in range(paths):
        y = x[stationary_indices(n, n, mean_block, rng)]
        dd = np.sqrt((np.minimum(y, 0.0) ** 2).mean(axis=0))
        s = np.divide(y.mean(axis=0), dd, out=np.zeros(2), where=dd > 1e-12)
        wins += s[0] > s[1]
    return float(wins / paths)


def episodes_of_alarm(held_state: pd.Series, alarm: pd.Series, spy_r: pd.Series, ief_r: pd.Series) -> pd.DataFrame:
    """The episodes in which MACRO differs from the base: runs of sessions with the base off and the alarm off (MACRO sits in SPY where the base sits in IEF). For each, the return of SPY over it,
    IEF's, and the gain (SPY's less IEF's, positive = the filter helped)."""
    act = ((held_state == 0) & (alarm == 0)).astype(int)
    grp = (act != act.shift()).cumsum()
    rows = []
    for _, g in act.groupby(grp):
        if g.iloc[0] != 1:
            continue
        s, i = (1 + spy_r.loc[g.index]).prod() - 1, (1 + ief_r.loc[g.index]).prod() - 1
        rows.append({"start": g.index[0], "end": g.index[-1], "days": int(len(g)), "spy": float(s), "ief": float(i), "gain": float(s - i)})
    return pd.DataFrame(rows, columns=["start", "end", "days", "spy", "ief", "gain"])


def macro_alarm(rates_long: pd.Series, rates_short: pd.Series, unrate: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """The recession alarm of TAT-SMA200-MACRO on the sessions of `index` (`oq_tools.signals.recession_alarm`: the curve DGS10 - DTB3 or the unemployment rise, 45 sessions after the stamp)."""
    return recession_alarm(rates_long, rates_short, unrate, index)


# ---- the frozen swap rule -----------------------------------------------------------------------------------------

def decide(row: dict, rule: dict) -> dict:
    """The swap rule on one upgrade: `row` holds `p_cagr` (P(CAGR above the base's) in P on MAIN, after tax), `gates` (the pass/fail of the gates on the difference curve) and `mdd_gap` (its maximum
    drawdown less the base's, negative = deeper). Each clause is reported; the swap needs all three."""
    gates = {g: bool(row["gates"].get(g, False)) for g in rule["gates"]}
    clauses = {"p_cagr": row["p_cagr"] >= rule["p_cagr_min"], "gates": all(gates.values()), "drawdown": row["mdd_gap"] >= -rule["mdd_worse_max"]}
    return {"swap": bool(all(clauses.values())), "clauses": {k: bool(v) for k, v in clauses.items()}, "failed": [k for k, v in clauses.items() if not v], "gates_detail": gates}
