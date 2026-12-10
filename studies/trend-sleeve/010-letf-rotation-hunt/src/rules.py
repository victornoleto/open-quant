"""Study trend-sleeve/010: the five rotation families as target-weight builders on top of `oq_tools.signals`, the 366 configurations
of the registered grid, the signal source of each pass (`main`: the underlying index; `legacy`: the leveraged fund the legacy read),
the month-end sampling of the rule the post states, the Carver sizing (IDM, cap at 1, inertia, residual in ZROZ), the top-k rank,
the daily HRP and ERC weights and the 5-year cohorts. The engine (`engine.py`) turns the targets into returns.

Everything takes the `Market` (a frame of prices) so the tests run on synthetic prices.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.optimization.optimizer import erc, hrp
from oq_tools.signals.composite import vote
from oq_tools.signals.trend import ar1, clenow, ewmac, ma_signal, sma, vol_signal

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
END = "2026-11-27"
CALENDAR_START = "1986-01-02"
PASSES = ("main", "legacy")
_A = META["grid"]["assets"]
UNDERLYING = _A["underlying"]
FUND = {k: v for k, v in _A.items() if k != "underlying"}          # name -> series of the store
FUND |= {"QQQ": "QQQSIM", "SPY": "SPYSIM"}
# YAML 1.1 reads the keys `on` and `off` as booleans: put them back
_T1 = {{True: "on", False: "off"}.get(k, k): v for k, v in META["grid"]["t1"].items()}
ON_FUNDS, OFF_ASSETS, KINDS, LOOKBACKS = _T1["on"], _T1["off"], _T1["kinds"], _T1["lookbacks"]
POOL = ["UPRO", "QLD", "UGL", "TMF"]
CASH, ZROZ = "BIL", "ZROZ"
FAMILIES = ("t1", "t2", "t3", "t4", "t5")


# ---- the market -----------------------------------------------------------------------------------------

class Market:
    """The prices, the calendar the targets live on and a cache of indicators. `frame` holds one column per series of the
    store (total return); the calendar is its sessions from `start`. Every indicator is computed on the whole history of its
    own series (so an average needs no warm-up inside the window) and then read on the calendar: 0 (off) or NaN before the
    series exists."""

    def __init__(self, frame: pd.DataFrame, start: str | None = CALENDAR_START):
        self.frame = frame
        self.idx = frame.index[frame.index >= pd.Timestamp(start)] if start else frame.index
        self._cache: dict = {}

    def px(self, series: str) -> pd.Series:
        if series not in self.frame:
            raise KeyError(f"{series} is not in the frame: load it with load_prices")
        return self.frame[series].dropna()

    def on_calendar(self, s: pd.Series, fill: float) -> np.ndarray:
        return s.reindex(self.idx).fillna(fill).to_numpy(float)

    def returns(self, series: str) -> np.ndarray:
        """Daily simple returns on the calendar (0 where the series has no price; the first day of a series has none)."""
        key = ("ret", series)
        if key not in self._cache:
            p = self.frame[series].ffill()
            self._cache[key] = self.on_calendar(p.pct_change(fill_method=None), 0.0)
        return self._cache[key]

    def returns_matrix(self, series: list[str]) -> np.ndarray:
        return np.column_stack([self.returns(s) for s in series])

    def cached(self, key, make):
        if key not in self._cache:
            self._cache[key] = make()
        return self._cache[key]

    def state_ma(self, series: str, kind: str, n: int, enter: float = 0.0, exit: float = 0.0) -> np.ndarray:
        return self.cached(("ma", series, kind, n, enter, exit),
                           lambda: self.on_calendar(ma_signal(self.px(series), n, kind=kind, enter=enter, exit=exit), 0))

    def state_vol(self, series: str, n: int, cap: float) -> np.ndarray:
        return self.cached(("vol", series, n, cap), lambda: self.on_calendar(vol_signal(self.px(series), n, cap), 0))


@dataclass
class Window:
    i0: int
    T: int
    dates: pd.DatetimeIndex


def make_window(m: Market, start, end) -> Window:
    """The sessions of the calendar in [start, end]; the first is the base day."""
    sel = np.flatnonzero((m.idx >= pd.Timestamp(start)) & (m.idx <= pd.Timestamp(end)))
    if len(sel) < 2:
        raise ValueError(f"the window {start} to {end} holds {len(sel)} sessions of the calendar")
    return Window(int(sel[0]), len(sel), m.idx[sel])


def signal_series(asset: str, pass_: str) -> str:
    """The series whose indicators drive `asset`: the leveraged fund itself in `legacy`, its underlying index in `main`."""
    if pass_ not in PASSES:
        raise ValueError(f"pass must be one of {PASSES}: got {pass_!r}")
    return FUND[asset] if pass_ == "legacy" else UNDERLYING[asset]


# ---- the configurations -----------------------------------------------------------------------------------

@dataclass(eq=False)
class Cfg:
    id: str
    family: str                  # t1 .. t5
    sub: str                     # the legacy name of the block: t1, t2a .. t2f, t3a .. t3d_ext, t3m, thr, post, t4a .. t4d, t5a .. t5d
    p: dict = field(default_factory=dict)


MEMBERS = [("ma", "sma", 200), ("ma", "sma", 50), ("vol", 21, 0.40), ("ar", 30, 0.0)]


def _members(*, kind="sma", long=200, short=50, vol_window=21, vol_cap=0.40, ar_window=30, band_on=0.0, band_off=0.0, ar_thr=0.0):
    return [("ma", kind, long, band_on, band_off), ("ma", kind, short, band_on, band_off), ("vol", vol_window, vol_cap),
            ("ar", ar_window, ar_thr)]


def cells() -> list[Cfg]:
    """The 366 configurations of the registered grid, in a fixed order; the counts are asserted per block."""
    out: list[Cfg] = []
    # T1
    for on in ON_FUNDS:
        for off in OFF_ASSETS:
            for kind in KINDS:
                for n in LOOKBACKS:
                    out.append(Cfg(f"t1_{on}_{off}_{kind}{n}", "t1", "t1", dict(on=on, off=off, kind=kind, n=n)))
    assert len(out) == 300
    # T2: (sub, basket, off mode)
    t2 = [("t2a", {"UPRO": .55, "TMF": .45}, "full_off"), ("t2a", {"UPRO": .55, "TMF": .45}, "half_off"),
          ("t2b", {"UPRO": .60, "TMF": .40}, "full_off"), ("t2b", {"UPRO": .65, "TMF": .35}, "full_off"),
          ("t2b", {"UPRO": .70, "TMF": .30}, "full_off"), ("t2c", {"TQQQ": .55, "TMF": .45}, "full_off"),
          ("t2c", {"TQQQ": .60, "TMF": .40}, "full_off"), ("t2d", {"UPRO": .60, "ZROZ": .40}, "full_off"),
          ("t2e", {"UPRO": .50, "TMF": .30, "UGL": .20}, "full_off"), ("t2f", {"TQQQ": .55, "TMF": .45}, "half_off")]
    for sub, basket, mode in t2:
        name = "_".join(f"{a.lower()}{round(w * 100)}" for a, w in basket.items())
        out.append(Cfg(f"{sub}_{name}_{mode}", "t2", sub, dict(basket=basket, mode=mode, equity=next(iter(basket)))))
    assert len(out) == 310
    # T3: QLD in, ZROZ out unless noted
    base = dict(on="QLD", off="ZROZ")
    t3 = [Cfg("t3a_sma200_vol21", "t3", "t3a", dict(base, members=[("ma", "sma", 200), ("vol", 21, 0.40)], k=2)),
          Cfg("t3b_vix_managed", "t3", "t3b", dict(base, vix=(252, 21))),
          Cfg("t3c_sma200_ar30", "t3", "t3c", dict(base, members=[("ma", "sma", 200), ("ar", 30, 0.0)], k=2))]
    t3 += [Cfg(f"t3d_k{k}", "t3", "t3d", dict(base, members=_members(), k=k)) for k in (2, 3, 4)]
    ext = {"b": dict(long=250, short=100), "c": dict(kind="ema"), "d": dict(vol_cap=0.30), "e": dict(vol_window=42),
           "f": dict(ar_window=60)}
    for tag, over in ext.items():
        for k in (2, 3):
            t3.append(Cfg(f"t3d_ext_{tag}_k{k}", "t3", "t3d_ext", dict(base, members=_members(**over), k=k)))
    for on in ("UPRO", "QLD", "TQQQ"):
        for off in ("ZROZ", "IEF", "TLT"):
            if (on, off) != ("QLD", "ZROZ"):
                t3.append(Cfg(f"t3m_{on}_{off}_k2", "t3", "t3m", dict(on=on, off=off, members=_members(), k=2)))
    assert len(t3) == 24
    thr = [Cfg(f"thr_smabuf_{x}", "t3", "thr", dict(base, members=_members(band_on=x / 100, band_off=x / 100), k=2)) for x in (0.5, 1, 2, 3, 5)]
    thr += [Cfg(f"thr_hyst_{x}on", "t3", "thr", dict(base, members=_members(band_on=x / 100, band_off=0.0), k=2)) for x in (2, 3, 5)]
    thr += [Cfg(f"thr_ar1buf_{x}", "t3", "thr", dict(base, members=_members(ar_thr=x), k=2)) for x in (0.05, 0.10, 0.15)]
    assert len(thr) == 11
    post = [Cfg("post_stated", "t3", "post", dict(base, members=_members(long=250, short=100, band_on=0.05, band_off=0.05), k=2, monthly=True))]
    out += t3 + thr + post
    assert len(out) == 310 + 24 + 11 + 1
    # T4
    spy = dict(pool=POOL, off="ZROZ")
    out += [Cfg("t4a_clenow_top2", "t4", "t4a", dict(spy, k=2, score="clenow", volgate=False)),
            Cfg("t4b_clenow_top3", "t4", "t4b", dict(spy, k=3, score="clenow", volgate=False)),
            Cfg("t4c_ewmac_top2", "t4", "t4c", dict(spy, k=2, score="ewmac", volgate=False)),
            Cfg("t4d_clenow_top2_volgate_soxl", "t4", "t4d", dict(pool=POOL + ["SOXL*"], off="ZROZ", k=2, score="clenow", volgate=True))]
    # T5
    c = dict(off="ZROZ", inertia=0.10, vol_window=21, fdm=1.41)
    for s in (0.15, 0.20, 0.25, 0.30, 0.35):
        out.append(Cfg(f"t5a_qld_sigma{round(s * 100)}", "t5", "t5a", dict(c, pool=["QLD"], sigma=s, idm=1.0, weights=None)))
    for idm in (1.5, 2.0, 2.5):
        out.append(Cfg(f"t5c_multi4_idm{round(idm * 10)}", "t5", "t5c", dict(c, pool=POOL, sigma=0.25, idm=idm, weights=None)))
    out.append(Cfg("t5c_nogold_idm22", "t5", "t5c", dict(c, pool=["UPRO", "QLD", "TMF"], sigma=0.25, idm=2.2, weights=None)))
    out.append(Cfg("t5c_nobond_idm22", "t5", "t5c", dict(c, pool=["UPRO", "QLD", "UGL"], sigma=0.25, idm=2.2, weights=None)))
    for idm in (2.2, 2.5):
        out.append(Cfg(f"t5c_trinity_idm{round(idm * 10)}", "t5", "t5c", dict(c, pool=["UPRO", "TMF", "UGL"], sigma=0.25, idm=idm, weights=None)))
    for method in ("hrp", "erc"):
        for s in (0.25, 0.30):
            out.append(Cfg(f"t5d_{method}_multi4_sigma{round(s * 100)}", "t5", "t5d", dict(c, pool=POOL, sigma=s, idm=1.0, weights=method)))
    counts = {f: sum(x.family == f for x in out) for f in FAMILIES}
    assert counts == {"t1": 300, "t2": 10, "t3": 36, "t4": 4, "t5": 16}, counts
    assert len(out) == META["grid"]["cells"] == 366
    assert len({x.id for x in out}) == 366
    return out


# ---- signals ------------------------------------------------------------------------------------------------

def month_ends(index: pd.DatetimeIndex) -> np.ndarray:
    """True on the last session of each calendar month in `index` (and on the last row, whose month may be partial)."""
    key = index.year * 12 + index.month
    return np.r_[key[1:] != key[:-1], True]


def monthly(state: np.ndarray, index: pd.DatetimeIndex) -> np.ndarray:
    """The state read on the last session of each month and held until the next one (off before the first month-end). The
    value decided on a month-end close is the one held from that close on."""
    last = month_ends(index)
    held = pd.Series(np.where(last, state, np.nan)).ffill().fillna(0).to_numpy()
    return held


def warm_bars(member: tuple) -> int:
    """Sessions of the series a member needs before it means anything: its average, its volatility window plus the return, its
    AR(1) window plus two (the return and its lag)."""
    kind = member[0]
    return member[2] if kind == "ma" else member[1] + 1 if kind == "vol" else member[1] + 2


def vote_state(m: Market, series: str, members: list[tuple], k: int) -> np.ndarray:
    """The k-of-n vote of `members` on one series, on the calendar. A member is ("ma", kind, n, band_on, band_off) (band_* optional),
    ("vol", window, cap) or ("ar", window, threshold). The AR(1) is the legacy's: `window` returns, window - 1 pairs, which is
    `ar1(px, window - 1)` (the library counts pairs). Nothing counts before the slowest member is ready: the legacy left the whole vote undefined until then."""
    def make() -> np.ndarray:
        px = m.px(series)
        cols = {}
        for i, mem in enumerate(members):
            if mem[0] == "ma":
                enter, exit_ = (mem[3], mem[4]) if len(mem) > 3 else (0.0, 0.0)
                cols[i] = ma_signal(px, mem[2], kind=mem[1], enter=enter, exit=exit_)
            elif mem[0] == "vol":
                cols[i] = vol_signal(px, mem[1], mem[2])
            elif mem[0] == "ar":
                cols[i] = (ar1(px, mem[1] - 1) > mem[2]).astype(int)
            else:
                raise ValueError(f"unknown vote member {mem!r}")
        votes = pd.DataFrame(cols)
        ready = max(warm_bars(x) for x in members)
        votes.iloc[:ready] = 0
        return m.on_calendar(vote(votes, k), 0)
    return m.cached(("vote", series, tuple(map(tuple, members)), k), make)


def vix_weight(m: Market, baseline: int, recent: int) -> np.ndarray:
    """The VIX-managed weight (the legacy's): clip(mean of the last `baseline` closes of VXX / mean of the last `recent`, 0, 1);
    0 (all in the off asset) while VXX does not exist or is warming up."""
    v = m.px("VXX")
    w = (sma(v, baseline) / sma(v, recent)).clip(0.0, 1.0)
    return m.on_calendar(w.ffill(), 0.0)


# ---- the target-weight builders ----------------------------------------------------------------------------

def binary_target(state: np.ndarray, on: str, off: str) -> tuple[np.ndarray, list[str]]:
    """100% in `on` while the state is 1 and 100% in `off` otherwise."""
    s = np.asarray(state, float)
    return np.column_stack([s, 1 - s]), [FUND[on], FUND[off]]


def t1_target(m: Market, p: dict, pass_: str):
    state = m.state_ma(signal_series(p["on"], pass_), p["kind"], p["n"])
    return binary_target(state, p["on"], p["off"])


def t2_target(m: Market, p: dict, pass_: str):
    """The basket while the SMA200 of the equity leg's signal is on. Off: 100% BIL (`full_off`) or 100% TMF (`half_off`, what the
    legacy code did: the bond sleeve scaled up to fill, whatever the name suggests)."""
    s = m.state_ma(signal_series(p["equity"], pass_), "sma", 200)[:, None]
    names = list(p["basket"])
    w_on = np.array([p["basket"][a] for a in names])[None, :]
    if p["mode"] == "full_off":
        return np.hstack([s * w_on, 1 - s]), [FUND[a] for a in names] + [FUND[CASH]]
    if p["mode"] == "half_off":
        bond = np.array([a == "TMF" for a in names], float)[None, :]
        return s * w_on + (1 - s) * bond, [FUND[a] for a in names]
    raise ValueError(f"unknown off mode {p['mode']!r}")


def t3_target(m: Market, p: dict, pass_: str):
    series = signal_series(p["on"], pass_)
    if "vix" in p:
        w = vix_weight(m, *p["vix"])
        return np.column_stack([w, 1 - w]), [FUND[p["on"]], FUND[p["off"]]]
    state = vote_state(m, series, p["members"], p["k"])
    if p.get("monthly"):
        state = monthly(state, m.idx)
    return binary_target(state, p["on"], p["off"])


def score_matrix(m: Market, pool: list[str], score: str, volgate: bool, pass_: str) -> np.ndarray:
    """T x len(pool) ranking scores on the calendar: Clenow (90 days), or the EWMAC composite (16/64 + 64/256) / 2 with Carver's
    scalars 3.75 and 1.91 in `main` and 3.75 twice in `legacy` (the legacy's bug). An asset whose 21-day volatility is 40% or more
    is out of the ranking (NaN) when `volgate`."""
    cols = []
    for a in pool:
        s = signal_series(a, pass_)
        if score == "clenow":
            x = m.cached(("clenow", s), lambda s=s: m.on_calendar(clenow(m.px(s), 90), np.nan))
        else:
            scalar2 = 1.91 if pass_ == "main" else 3.75
            x = m.cached(("ewmac2", s, scalar2), lambda s=s, c=scalar2: m.on_calendar(
                (ewmac(m.px(s), 16, 64, scalar=3.75) + ewmac(m.px(s), 64, 256, scalar=c)) / 2.0, np.nan))
        if volgate:
            x = np.where(m.state_vol(s, 21, 0.40) == 1, x, np.nan)
        cols.append(x)
    return np.column_stack(cols)


def topk_target(scores: np.ndarray, gate: np.ndarray, k: int) -> np.ndarray:
    """T x (n + 1) weights: 1/k on the k best scores while the gate is on and at least k assets have a score, else 100% in the
    last column (the off asset). A negative score is held when it is still among the k best (the legacy's rule); ties go to
    the asset listed first."""
    T, n = scores.shape
    valid = np.isfinite(scores)
    order = np.argsort(-np.where(valid, scores, -np.inf), axis=1, kind="stable")
    on = (gate == 1) & (valid.sum(axis=1) >= k)
    W = np.zeros((T, n + 1))
    rows = np.flatnonzero(on)
    for j in range(k):
        W[rows, order[rows, j]] = 1.0 / k
    W[~on, n] = 1.0
    return W


def t4_target(m: Market, p: dict, pass_: str):
    scores = score_matrix(m, p["pool"], p["score"], p["volgate"], pass_)
    gate = m.state_ma("SPYSIM", "sma", 200)
    W = topk_target(scores, gate, p["k"])
    return W, [FUND[a] for a in p["pool"]] + [FUND[p["off"]]]


def carver_positions(F: np.ndarray, V: np.ndarray, sigma: float, idm: float, inertia: float,
                     X: np.ndarray | None = None) -> np.ndarray:
    """Carver's long-only vol-targeted positions, T x (n + 1) with the residual in the last column. `F` is the forecast (T x n),
    `V` the daily volatility of each fund (T x n), `X` optional per-asset weights (HRP, ERC) that replace the IDM by `weight x n`.
    Per session: a positive forecast sizes the asset at (sigma / sqrt(252) / vol) x forecast / 10 x IDM; a sum above 1 is cut to 1;
    the rest goes to the residual; a weight that moved by less than `inertia` of its new value keeps the old one (the residual too);
    the row is then renormalised to 1."""
    if sigma <= 0 or inertia < 0:
        raise ValueError("sigma must be positive and inertia 0 or more")
    T, n = F.shape
    daily = sigma / np.sqrt(252)
    out = np.zeros((T, n + 1))
    prev = np.zeros(n + 1)
    for t in range(T):
        f, v = F[t], V[t]
        ok = np.isfinite(f) & np.isfinite(v) & (v > 0) & (f > 0)
        mult = idm if X is None else np.nan_to_num(X[t]) * n
        tgt = np.zeros(n + 1)
        tgt[:n] = np.where(ok, daily / np.where(ok, v, 1.0) * np.where(ok, f, 0.0) / 10.0 * mult, 0.0)
        tot = tgt[:n].sum()
        if tot > 1:
            tgt[:n] /= tot
        tgt[n] = max(0.0, 1.0 - tgt.sum())
        tgt = np.where(np.abs(tgt - prev) < inertia * np.abs(tgt), prev, tgt)
        s = tgt.sum()
        if s > 0:
            tgt = tgt / s
        out[t] = prev = tgt
    return out


def pool_weights(R: np.ndarray, method: str, lookback: int = 252, min_periods: int = 126) -> np.ndarray:
    """Daily HRP or ERC weights (T x n) from the covariance of the last `lookback` returns of the pool (`R`, T x n; a row with a
    missing return is skipped), NaN until `min_periods` rows exist."""
    if method not in ("hrp", "erc"):
        raise ValueError(f"method must be 'hrp' or 'erc': got {method!r}")
    T, n = R.shape
    out = np.full((T, n), np.nan)
    finite = np.isfinite(R).all(axis=1)
    for i in range(T):
        rows = R[max(0, i + 1 - lookback):i + 1][finite[max(0, i + 1 - lookback):i + 1]]
        if len(rows) < min_periods:
            continue
        S = np.cov(rows, rowvar=False)
        if not (np.diag(S) > 0).all():
            continue
        out[i] = hrp(S) if method == "hrp" else erc(S / np.diag(S).mean())   # ERC is scale-free: unit variances converge cleanly
    return out


def t5_target(m: Market, p: dict, pass_: str):
    pool = p["pool"]
    funds = [FUND[a] for a in pool]
    cols_f, cols_v = [], []
    for a, fund in zip(pool, funds):
        s = signal_series(a, pass_)
        f = m.cached(("fc", s), lambda s=s: m.on_calendar(((ewmac(m.px(s), 16, 64, scalar=3.75) + ewmac(m.px(s), 64, 256, scalar=1.91)) / 2.0
                                                          * p["fdm"]).clip(-20.0, 20.0), np.nan))
        v = m.cached(("dv", fund, p["vol_window"]), lambda fund=fund: m.on_calendar(
            m.px(fund).pct_change().rolling(p["vol_window"], min_periods=p["vol_window"]).std(), np.nan))
        cols_f.append(f)
        cols_v.append(v)
    X = None
    if p["weights"]:
        R = m.returns_matrix(funds)
        R[0] = np.nan                                  # the first session of the calendar has no return
        X = m.cached(("pw", tuple(funds), p["weights"]), lambda: pool_weights(R, p["weights"]))
    W = carver_positions(np.column_stack(cols_f), np.column_stack(cols_v), p["sigma"], p["idm"], p["inertia"], X)
    return W, funds + [FUND[p["off"]]]


BUILDERS = {"t1": t1_target, "t2": t2_target, "t3": t3_target, "t4": t4_target, "t5": t5_target}


def target(m: Market, cfg: Cfg, pass_: str) -> tuple[np.ndarray, list[str]]:
    """Target weights (calendar x columns) of one configuration and the series behind its columns."""
    return m.cached(("target", cfg.id, pass_), lambda: BUILDERS[cfg.family](m, cfg.p, pass_))


# ---- cohorts ------------------------------------------------------------------------------------------------

def cohort_cagr(r: np.ndarray, dates: pd.DatetimeIndex, start, years: int = 5, minimum: float = 1.0) -> tuple[float, float]:
    """(CAGR, years held) of the daily returns `r` entered at the close of the first session on or after `start` and held for `years`
    years or to the end of the series, whichever comes first (the post's last two entry dates are younger than 5 years). It needs
    `minimum` years of history after the entry."""
    s = int(dates.searchsorted(pd.Timestamp(start)))
    e = int(dates.searchsorted(pd.Timestamp(start) + pd.DateOffset(years=years), side="right")) - 1
    if s >= len(dates) - 1 or (dates[e] - dates[s]).days / 365.25 < minimum:
        raise ValueError(f"the window from {start} holds less than {minimum} years of the series")
    held = (dates[e] - dates[s]).days
    return float(np.prod(1 + r[s + 1:e + 1]) ** (365.25 / held) - 1), held / 365.25
