"""Study trend-sleeve/000: the post's section 6 and 7 and its tax table. Section 6 (post-hoc in the post): the three rules and the held fund of
each leveraged pair, the entry x exit plane of the SMA200 and the rank of +4/-3 in it, the halves of the semiconductor pairs and the
VGT / FTEC signals. Section 7: what makes the same rule behave differently on each index. The tax table: the 15% rule of
`oq_tools.core.sim` on the rules' own positions.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import grid as G
from oq_tools.core import sim

RULES = {"SMA200 0/0": ("sma", 200, 0.0, 0.0, 1, "Daily"), "SMA200 +-2%": ("sma", 200, 0.02, 0.02, 1, "Daily"),
         "+4/-3": ("sma", 200, 0.04, 0.03, 1, "Daily")}
PAIRS = {"SPY -> SSO": ("SPYSIM", "SSOSIM", "SPYSIM"), "QQQ -> QLD": ("QQQSIM", "QLDSIM", "QQQSIM"),
         "SMH -> USD (2x)": ("SMH", "SMH?L=2", "SMH"), "SMH -> SOXL": ("SMH", "SOXLSIM", "SMH"),
         "VGT -> TECL": ("VGT", "TECLSIM", "VGT"), "XLK -> TECL": ("XLKSIM", "TECLSIM", "XLKSIM")}


def first_valid_plus(frame: pd.DataFrame, cols, sessions: int = 300) -> pd.Timestamp:
    """The first session with `sessions` sessions of every column in `cols` behind it."""
    first = max(frame[c].first_valid_index() for c in cols)
    return frame.index[int(frame.index.get_loc(first)) + sessions]


def last_valid(frame: pd.DataFrame, cols, stop=None) -> pd.Timestamp:
    """The last session every column of `cols` has, no later than `stop`."""
    d = min(frame[c].last_valid_index() for c in cols)
    return d if stop is None else min(d, pd.Timestamp(stop))


def pair_block(frame: pd.DataFrame, signal: str, on: str, index_col: str, start, end) -> dict:
    """The three rules and the held funds of one pair over [start, end]: CAGR, maximum drawdown, switches a year."""
    s = G.build_setup(frame, signal, on, "CASHX", start, end)
    out = {"span": [str(s.window[0].date()), str(s.window[-1].date())]}
    for name, cell in RULES.items():
        pos, r = G.cell_run(s, *cell)
        m = G.summarize(r, pos, s.rc, s.window)
        out[name] = {"cagr": m["CAGR"], "mdd": m["MDD"], "tpy": m["TPY"], "sharpe": m["S"]}
    held = np.cumprod(1 + s.r_on[1:])                       # the base day's own return is not earned: the first close is the purchase
    idx = np.cumprod(1 + np.nan_to_num(frame[index_col].pct_change().iloc[s.i0 + 1:s.i0 + s.T].to_numpy()))
    years = (s.window[-1] - s.window[0]).days / 365.25
    out["held"] = {"cagr": float(held[-1] ** (1 / years) - 1), "mdd": float((held / np.maximum.accumulate(held) - 1).min())}
    out["index"] = {"cagr": float(idx[-1] ** (1 / years) - 1), "mdd": float((idx / np.maximum.accumulate(idx) - 1).min())}
    return out


def plane_rank(frame: pd.DataFrame, signal: str, on: str, start, end) -> dict:
    """CAGR of the 289-cell plane of the SMA200 (k = 1, daily) and the rank of +4/-3 in it (1 = best)."""
    s = G.build_setup(frame, signal, on, "CASHX", start, end)
    _, r = G.plane_run(s, G.BANDS, G.BANDS)
    years = (s.window[-1] - s.window[0]).days / 365.25
    cagr = np.expm1(np.log1p(r).sum(axis=0) / years).reshape(len(G.BANDS), len(G.BANDS))
    j = (int(round(0.04 / 0.005)), int(round(0.03 / 0.005)))
    flat = cagr.ravel()
    return {"cagr": cagr, "rank_4_3": int((flat > cagr[j]).sum()) + 1, "of": int(flat.size), "cagr_4_3": float(cagr[j])}


def sectors_block(frame: pd.DataFrame, stop=None) -> dict:
    """Section 6: each pair over its own full period, the two halves of the semiconductor pairs, and the VGT / FTEC signals on TECL."""
    out = {"pairs": {}, "halves": {}, "ranks": {}}
    for name, (sig, on, idx_col) in PAIRS.items():
        start = G.UNIVERSES["U1"]["start"] if sig in ("SPYSIM", "XLKSIM") else first_valid_plus(frame, [sig])   # 300 sessions of the signal; the fund exists by then
        if pd.isna(frame[on].loc[pd.Timestamp(start)]):
            raise ValueError(f"{on} has no price on {start}, the first session of the pair {name}; check the data")
        end = last_valid(frame, [sig, on, "CASHX"], stop)
        out["pairs"][name] = pair_block(frame, sig, on, idx_col, start, end)
        out["ranks"][name] = {k: v for k, v in plane_rank(frame, sig, on, start, end).items() if k != "cagr"}
    for name in ("SMH -> USD (2x)", "SMH -> SOXL"):
        sig, on, idx_col = PAIRS[name]
        a = first_valid_plus(frame, [sig])
        out["halves"][name] = {"2001-2013": pair_block(frame, sig, on, idx_col, a, "2013-12-31"),
                               "2014-end": pair_block(frame, sig, on, idx_col, "2014-01-02", last_valid(frame, [sig, on, "CASHX"], stop))}
    end = last_valid(frame, ["VGT", "FTEC", "TECLSIM", "CASHX"], stop)
    out["vgt_vs_ftec"] = {sig: rule_cagr(frame, sig, "TECLSIM", "2015-01-02", end, RULES["SMA200 +-2%"]) for sig in ("VGT", "FTEC")}
    return out


def rule_cagr(frame: pd.DataFrame, signal: str, on: str, start, end, rule: tuple) -> float:
    """CAGR of one rule on one pair over [start, end] (T-bills off)."""
    s = G.build_setup(frame, signal, on, "CASHX", start, end)
    pos, r = G.cell_run(s, *rule)
    return G.summarize(r, pos, s.rc, s.window)["CAGR"]


def map_semis(frame: pd.DataFrame, stop=None) -> np.ndarray:
    """CAGR plane of the SMA200 on SMH -> SOXL over its full period (post figure 6)."""
    sig, on, _ = PAIRS["SMH -> SOXL"]
    return plane_rank(frame, sig, on, first_valid_plus(frame, [sig]), last_valid(frame, [sig, on, "CASHX"], stop))["cagr"]


# ---- section 7: what the index is like ---------------------------------------------------------------

def variance_ratio(px: pd.Series, q: int = 12) -> float:
    """VR(q) of overlapping monthly log returns: above 1 trending, below 1 mean reverting."""
    m = np.log(px.resample("ME").last().dropna()).diff().dropna()
    return float(m.rolling(q).sum().dropna().var() / (q * m.var()))


def behaviour(frame: pd.DataFrame, col: str, held: str | None, start, end) -> dict:
    """Volatility, the 3x volatility drag, a 4% band in days of a typical move, SMA200 crossings a year (the plain rule on the index
    itself, decided and traded at the same close), the index CAGR, the CAGR of the 3x fund held and the 12-month variance ratio."""
    s = G.build_setup(frame, col, col, "CASHX", start, end)
    pos, _ = G.cell_run(s, "sma", 200, 0.0, 0.0, 1, "Daily", delay=0)
    px = frame[col].iloc[s.i0:s.i0 + s.T]
    r = px.pct_change().dropna()
    sd = float(r.std())
    years = (s.window[-1] - s.window[0]).days / 365.25
    out = {"vol": sd * np.sqrt(252), "vol_drag_3x": 3 * (sd * np.sqrt(252)) ** 2, "band4_days": 0.04 / sd,
           "crossings_per_year": float(np.abs(np.diff(pos.astype(np.int8))).sum() / years), "cagr_index": float((px.iloc[-1] / px.iloc[0]) ** (1 / years) - 1),
           "variance_ratio_12m": variance_ratio(px)}
    if held:
        h = frame[held].loc[s.window[0]:s.window[-1]]
        out["cagr_held"] = float((h.iloc[-1] / h.iloc[0]) ** (1 / years) - 1)
    return out


# ---- the 15% tax -----------------------------------------------------------------------------------

def taxed(frame: pd.DataFrame, setup: G.Setup, pos: np.ndarray, on: str, off: str, *, cost: float = G.COST, rate: float = 0.15) -> dict:
    """The position of a rule run through the share simulator with the 15% tax: the target at the close before a day's position
    is the position of that day, traded at that close (`exec="close"`), average cost, the tax paid on the next January's first session."""
    w = pd.DataFrame({on: np.r_[pos[1:], pos[-1]].astype(float), off: 1.0 - np.r_[pos[1:], pos[-1]].astype(float)}, setup.window)
    px = frame[[on, off]].loc[setup.window]
    res = sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, tax_rate=rate)
    years = (setup.window[-1] - setup.window[0]).days / 365.25

    def cagr(eq: pd.Series) -> float:
        return float((eq.iloc[-1] / eq.iloc[0]) ** (1 / years) - 1)

    return {"cagr_gross": cagr(res.gross.equity), "cagr_net": cagr(res.net.equity), "drag": cagr(res.gross.equity) - cagr(res.net.equity),
            "mdd_net": float((res.net.equity / res.net.equity.cummax() - 1).min()),
            "liquidation_cagr": float((res.net.liquidation_after_tax / res.net.equity.iloc[0]) ** (1 / years) - 1)}
