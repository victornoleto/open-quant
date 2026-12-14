"""Study trend-sleeve/014: the Adaptive Trend rule of the post (its machine, sizing and TMF state, on one series or on a panel of paths and parameter sets), the configurations of the
study (the 3^6 grid, the 28 one-at-a-time moves, the 6 ablations) and the account in the author's convention (the target held every session, or left to drift, at the next open or a
later close, a cost per side on the traded value, no tax).

The machine is study trend-sleeve/007's `dip_shield` (oq_tools.signals.composite) with the trend condition widened by the 100-day return, plus the sizing; a test checks that with the
return condition off it is `dip_shield` exactly. Everything here takes plain arrays, series or frames, so the tests run on synthetic data; nothing reads the store.
"""

from __future__ import annotations

from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

STUDY = Path(__file__).resolve().parents[1]
META_PATH = STUDY / "meta.yaml"
PPY = 252
_FLAGS = {"use_mom": True, "use_dip": True, "use_size": True, "use_crisis": True, "use_tmf": True, "hold_warmup": False, "vol_log": False}
_INT = ("sma", "mom_n", "rsi_len", "rising", "vol_s", "vol_l", "crisis_n")


def meta() -> dict:
    return yaml.safe_load(META_PATH.read_text())


DEFAULTS: dict = {**meta()["rule"]["defaults"], **_FLAGS}
ABLATIONS = {"NO_DIP": {"use_dip": False}, "NO_SIZE": {"use_size": False}, "NO_CRISIS": {"use_crisis": False}, "NO_MOM": {"use_mom": False}, "NO_TMF": {"use_tmf": False},
             "SMA_ONLY": {"use_mom": False, "use_dip": False, "use_size": False, "use_tmf": False}}


# ---- the configurations ---------------------------------------------------------------------------------------------

def cell_name(p: dict) -> str:
    axes = meta()["grid"]["factorial"]
    return "|".join(f"{k}={p[k]:g}" for k in axes)


def factorial() -> dict[str, dict]:
    """The 3^6 grid of meta.yaml `grid.factorial`, every other parameter at the post's value; keyed by `cell_name`."""
    axes = meta()["grid"]["factorial"]
    out = {}
    for vals in product(*axes.values()):
        p = {**DEFAULTS, **dict(zip(axes, vals))}
        out[cell_name(p)] = p
    return out


def _round_half_up(x: float) -> int:
    return int(np.floor(x + 0.5))


def oat() -> dict[str, dict]:
    """Each of the 14 parameters times 0.75 and 1.25, the others at the post's value; the integer windows rounded half up."""
    out = {}
    for k, v in meta()["rule"]["defaults"].items():
        for m in (0.75, 1.25):
            x = v * m
            out[f"{k}*{m:g}"] = {**DEFAULTS, k: _round_half_up(x) if k in _INT else round(x, 10)}
    return out


def ablations() -> dict[str, dict]:
    return {k: {**DEFAULTS, **v} for k, v in ABLATIONS.items()}


# ---- indicators on a panel (sessions x columns), one window per column ------------------------------------------------

def _by_window(x: np.ndarray, windows: np.ndarray, fn) -> np.ndarray:
    """fn(sub-panel, n) for the columns of each distinct window n, put back in column order."""
    out = np.full(x.shape, np.nan)
    for n in np.unique(windows):
        cols = np.flatnonzero(windows == n)
        out[:, cols] = fn(x[:, cols], int(n))
    return out


def _sma(x: np.ndarray, n: int) -> np.ndarray:
    return pd.DataFrame(x).rolling(n, min_periods=n).mean().to_numpy()


def _shift(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(x.shape, np.nan)
    out[n:] = x[:-n]
    return out


def _vol(x: np.ndarray, n: int, log: bool = False) -> np.ndarray:
    """oq_tools.signals.trend.realized_vol on every column: the sample standard deviation of the last n simple (or log) returns x sqrt 252."""
    r = np.log(pd.DataFrame(x)).diff() if log else pd.DataFrame(x).pct_change()
    return (r.rolling(n).std() * np.sqrt(PPY)).to_numpy()


def _rsi(x: np.ndarray, n: int) -> np.ndarray:
    """Wilder's RSI on every column, as oq_tools.signals.trend.rsi: seeded with the simple mean of the first n changes; a zero average loss gives 100."""
    T, P = x.shape
    out = np.full((T, P), np.nan)
    if T <= n:
        return out
    ch = np.diff(x, axis=0)
    gain, loss = np.maximum(ch, 0.0), np.maximum(-ch, 0.0)
    g = np.array([gain[:n, j].mean() for j in range(P)])
    lo = np.array([loss[:n, j].mean() for j in range(P)])

    def of(g, lo):
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(lo == 0, 100.0, 100 - 100 / (1 + g / lo))

    out[n] = of(g, lo)
    for t in range(n + 1, T):
        g = (g * (n - 1) + gain[t - 1]) / n
        lo = (lo * (n - 1) + loss[t - 1]) / n
        out[t] = of(g, lo)
    return out


def _col(params: list[dict], key: str) -> np.ndarray:
    return np.array([p[key] for p in params])


# ---- the machine ----------------------------------------------------------------------------------------------------

OFF, ON, DIP = 0, 1, 2


def machine_panel(px: np.ndarray, params: list[dict]) -> dict[str, np.ndarray]:
    """The rule on a panel of closes (sessions x columns, every column positive and finite), one parameter set per column. Returns `state` (0 off, 1 trend, 2 dip), `size` (the
    sizing weight 0, 0.5 or 1) and `fund` (the weight decided in the 3x fund at each close)."""
    px = np.asarray(px, float)
    if px.ndim != 2 or px.shape[1] != len(params):
        raise ValueError(f"px must be sessions x columns with one parameter set per column: got shape {px.shape} for {len(params)} sets")
    if (~np.isfinite(px) | (px <= 0)).any():
        raise ValueError("px has a missing or non-positive close: pass positive, finite closes")
    T, P = px.shape
    c = {k: _col(params, k) for k in [*DEFAULTS]}
    avg = _by_window(px, c["sma"], _sma)
    avg_up = avg > _by_window(avg, c["rising"], _shift)                  # NaN compares false
    roc = px / _by_window(px, c["mom_n"], _shift) - 1
    low_rsi = _by_window(px, c["rsi_len"], _rsi) < c["rsi_buy"]
    use_mom, use_dip = c["use_mom"].astype(bool), c["use_dip"].astype(bool)
    ready = ~np.isnan(avg) & (~use_mom | ~np.isnan(roc))
    buy = (px > avg * (1 + c["band"])) & (~use_mom | (roc > c["mom"]))
    sell = (px < avg * (1 - c["band"])) | (use_mom & (roc < -c["mom"]))
    state = np.zeros((T, P), np.int8)
    s = np.zeros(P, np.int8)
    entry = np.zeros(P)
    for t in range(T):
        x = px[t]
        new = s.copy()
        on, not_on = s == ON, s != ON
        new[on & sell[t]] = OFF
        new[not_on & buy[t]] = ON
        dip = (s == DIP) & ~buy[t]
        new[dip & (x / np.where(entry > 0, entry, 1.0) - 1 <= -c["stop"])] = OFF
        go = (s == OFF) & ~buy[t] & use_dip & low_rsi[t] & avg_up[t]
        new[go] = DIP
        entry = np.where(go, x, entry)
        new[~ready[t]] = OFF
        s = new
        state[t] = s
    size = sizing_panel(px, params)
    eligible = state != OFF
    fund = np.where(eligible, size, 0.0)
    warm = c["hold_warmup"].astype(bool) & np.isnan(avg)
    fund = np.where(warm, 1.0, fund)
    return {"state": state, "size": size, "fund": fund}


def sizing_panel(px: np.ndarray, params: list[dict]) -> np.ndarray:
    """1 while vol(vol_s) <= max(vol_floor, vol(vol_l)), 0.5 above it, 0 while vol(crisis_n) > crisis; a missing vol(vol_s) gives 1, a missing vol(vol_l) counts as 0."""
    c = {k: _col(params, k) for k in ("vol_s", "vol_l", "vol_floor", "crisis", "crisis_n", "use_size", "use_crisis", "vol_log")}
    lg = c["vol_log"].astype(bool)

    def vol(key):
        out = _by_window(px, c[key], _vol)
        if lg.any():                                          # the addendum's LOGVOL: the columns that read log returns
            out[:, lg] = _by_window(px[:, lg], c[key][lg], lambda a, n: _vol(a, n, log=True))
        return out

    vs, vl, vc = (vol(k) for k in ("vol_s", "vol_l", "crisis_n"))
    w = np.where(vs <= np.maximum(c["vol_floor"], np.nan_to_num(vl, nan=0.0)), 1.0, 0.5)
    w = np.where(np.isnan(vs), 1.0, w)
    w = np.where(c["use_crisis"].astype(bool) & (vc > c["crisis"]), 0.0, w)
    return np.where(c["use_size"].astype(bool), w, 1.0)


def _params(kw: dict) -> dict:
    unknown = set(kw) - set(DEFAULTS)
    if unknown:
        raise TypeError(f"unknown parameters {sorted(unknown)}: expected some of {sorted(DEFAULTS)}")
    return {**DEFAULTS, **kw}


def machine(px: pd.Series, **kw) -> pd.DataFrame:
    """`machine_panel` on one series: columns `state`, `size`, `fund`."""
    out = machine_panel(px.to_numpy(float)[:, None], [_params(kw)])
    return pd.DataFrame({k: v[:, 0] for k, v in out.items()}, px.index)


def states(px: pd.Series, **kw) -> pd.DataFrame:
    """The 0/1 `trend` and `dip` columns of the machine (the shape of `dip_shield`)."""
    st = machine(px, **kw)["state"]
    return pd.DataFrame({"trend": (st == ON).astype(int), "dip": (st == DIP).astype(int)}, px.index)


def sizing(px: pd.Series, **kw) -> pd.Series:
    return pd.Series(sizing_panel(px.to_numpy(float)[:, None], [_params(kw)])[:, 0], px.index)


def band_state_panel(px: np.ndarray, n: int, band: float | np.ndarray) -> np.ndarray:
    """1 once the close is strictly above SMA(n) x (1 + band), 0 once strictly under SMA(n) x (1 - band), held between; 0 until the SMA exists."""
    px = np.asarray(px, float)
    avg = _sma(px, n)
    band = np.broadcast_to(np.asarray(band, float), px.shape[1:])
    up, dn = px > avg * (1 + band), px < avg * (1 - band)
    out = np.zeros(px.shape, np.int8)
    s = np.zeros(px.shape[1], np.int8)
    for t in range(len(px)):
        s = np.where(np.isnan(avg[t]), 0, np.where(up[t], 1, np.where(dn[t], 0, s))).astype(np.int8)
        out[t] = s
    return out


def band_state(px: pd.Series, n: int, band: float) -> pd.Series:
    return pd.Series(band_state_panel(px.to_numpy(float)[:, None], n, band)[:, 0], px.index)


def decided(fund: pd.Series, tmf_on: pd.Series, *, use_tmf: bool = True) -> pd.DataFrame:
    """The weights decided at each close: FUND (the 3x fund), TMF (the rest while TMF's state is on) and CASH (T-bills); rows add to 1."""
    f = fund.astype(float)
    on = tmf_on.reindex(f.index).fillna(0).astype(float) if use_tmf else pd.Series(0.0, f.index)
    return pd.DataFrame({"FUND": f, "TMF": (1 - f) * on, "CASH": (1 - f) * (1 - on)}, f.index)


# ---- the account in the author's convention ------------------------------------------------------------------------

def account(W: np.ndarray, r: np.ndarray | None, rc: np.ndarray, *, fill: str, delay: int, bp: float, drift: bool = False,
            gap: np.ndarray | None = None, intra: np.ndarray | None = None) -> np.ndarray:
    """The daily returns (sessions x paths) of the target weights `W` (sessions x paths x assets, decided at each close; the rest is cash earning `rc`), no tax.

    fill "close": the target decided at the close of t - delay is traded at the close of t (delay 1 = the next close). fill "open": it is traded at the open of t (delay 1 = the next
    open): the overnight `gap` is earned at the old weights, the `intra` day at the new ones, and cash earns only the day (study trend-sleeve/007's OPEN filler). The cost, `bp` per
    side, is taken off the day's return on the change of the target (the site's convention, the target held every session); with `drift` the weights drift between changes of the
    target and a change trades the real difference. Holdings start at the first target with no cost; the first return is 0."""
    if fill not in ("close", "open"):
        raise ValueError(f"fill must be 'close' or 'open', got {fill!r}")
    if fill == "open" and (gap is None or intra is None):
        raise ValueError("the open fill needs the overnight gap and the intraday returns")
    if delay < 1:
        raise ValueError(f"delay must be at least 1 (a decision at the close is traded later), got {delay}")
    W = np.asarray(W, float)
    T = W.shape[0]
    tgt = np.concatenate([np.repeat(W[:1], delay, axis=0), W[:-delay]]) if delay < T else np.repeat(W[:1], T, axis=0)
    h = tgt[0].copy()
    out = np.zeros(W.shape[:2])
    for s in range(1, T):
        if fill == "close":
            grow = h * (1 + r[s])
            nav = grow.sum(-1) + (1 - h.sum(-1)) * (1 + rc[s])
            hn = grow / nav[..., None]
            new = tgt[s]
            if drift:
                changed = np.any(new != tgt[s - 1], axis=-1)
                traded = np.where(changed, np.abs(new - hn).sum(-1), 0.0)
                h = np.where(changed[..., None], new, hn)
            else:
                traded = np.abs(new - tgt[s - 1]).sum(-1)
                h = new
            out[s] = nav - 1 - bp * traded
        else:
            g = h * (1 + gap[s])
            nav1 = g.sum(-1) + (1 - h.sum(-1))
            h1 = g / nav1[..., None]
            new = tgt[s]
            if drift:
                changed = np.any(new != tgt[s - 1], axis=-1)
                traded = np.where(changed, np.abs(new - h1).sum(-1), 0.0)
                h1 = np.where(changed[..., None], new, h1)
            else:
                traded = np.abs(new - tgt[s - 1]).sum(-1)
                h1 = new
            grow = h1 * (1 + intra[s])
            nav2 = grow.sum(-1) + (1 - h1.sum(-1)) * (1 + rc[s])
            h = grow / nav2[..., None] if drift else h1
            out[s] = nav1 * nav2 - 1 - bp * traded
    return out


def stats(r: pd.Series) -> dict:
    """CAGR on calendar years (365.25 days), maximum drawdown and the final value of 1 of a daily return series."""
    nav = (1.0 + r).cumprod()
    years = (r.index[-1] - r.index[0]).days / 365.25
    return {"cagr": float(nav.iloc[-1] ** (1 / years) - 1), "mdd": float((nav / nav.cummax() - 1).min()), "multiple": float(nav.iloc[-1]), "years": float(years),
            "start": str(r.index[0].date()), "end": str(r.index[-1].date())}


def path_stats(r: np.ndarray) -> dict[str, np.ndarray]:
    """CAGR (252 sessions a year) and maximum drawdown of each column of a sessions x paths return matrix."""
    nav = np.cumprod(1.0 + r, axis=0)
    years = r.shape[0] / PPY
    return {"cagr": nav[-1] ** (1 / years) - 1, "mdd": (nav / np.maximum.accumulate(nav, axis=0) - 1).min(axis=0)}


def trades_per_year(fund: pd.Series) -> float:
    """Sessions on which the weight decided in the fund changes, a year."""
    years = (fund.index[-1] - fund.index[0]).days / 365.25
    return float((fund.diff().abs().iloc[1:] > 1e-12).sum() / years)
