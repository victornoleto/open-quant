"""Rules of study portfolio/006 that are new and small: how a candidate's decided weights become the slice's held target on the account's sessions, the frozen
objective (admissibility and the winner), the read of the bootstrap paths and the verdicts of H1 to H8 from the measured numbers (so the tests can recompute them from
the written results). The candidates, the account and the statistics are the source studies' and `oq_tools`'; see run.py.

Everything takes plain frames and series, so the tests run on synthetic data.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
RULE = META["decision_rule"]
TH = RULE["thresholds"]
TD = 252


def prefixed(df: pd.DataFrame, prefix: str) -> pd.DataFrame:
    """The same frame with `prefix:` before every column (one source study's legs never mix with another's)."""
    return df.rename(columns=lambda c: f"{prefix}:{c}")


def held(decided: pd.DataFrame, sessions: pd.DatetimeIndex, *, delay: int, off: str, tol: float = 1e-9) -> pd.DataFrame:
    """The slice's target on `sessions`: the last weights decided at or before each session (the decision calendar may differ from the account's), `delay` sessions
    later; before the first decision, or the first `delay` sessions, everything in `off`. Raises when a row does not add up to 1."""
    if delay < 0:
        raise ValueError(f"delay must be at least 0, got {delay}")
    cols = list(dict.fromkeys([*decided.columns, off]))
    d = decided.reindex(columns=cols).sort_index()
    w = d.reindex(d.index.union(sessions)).ffill().reindex(sessions).shift(delay)
    empty = w.isna().all(axis=1)
    w = w.fillna(0.0)
    w.loc[empty, off] = 1.0
    bad = (w.sum(axis=1) - 1).abs() > tol
    if bad.any():
        raise ValueError(f"the decided weights do not add up to 1 on {bad.idxmax():%Y-%m-%d} ({float(w.loc[bad.idxmax()].sum())}): check the candidate's decided frame")
    return w


def admissible(row: dict, th: dict = TH) -> dict:
    """The clauses of the frozen objective for one (candidate, weight) row: (a) drawdown on LONG and REAL, (b) P over the reference on LONG, (c) the gap on REAL, at 3x cost and
    one session later. `row` carries mdd_long, mdd_real, p_long, gap_real, gap_cost3, gap_d2."""
    a = row["mdd_long"] >= th["mdd_floor"] and row["mdd_real"] >= th["mdd_floor"]
    b = row["p_long"] is not None and row["p_long"] >= th["p_min"]
    c = all(row[k] is not None and row[k] > th["gap_min"] for k in ("gap_real", "gap_cost3", "gap_d2"))
    return {"a_drawdown": bool(a), "b_p": bool(b), "c_gap": bool(c), "admissible": bool(a and b and c)}


def decide(rows: dict[str, dict], th: dict = TH, reference: str = RULE["reference"], weights=tuple(RULE["weights"])) -> dict:
    """The winner under the frozen objective. `rows` is keyed `"<candidate>|<weight>"` with the admissibility fields and `cagr_long`; the reference's own rows carry only
    mdd_long, mdd_real and cagr_long. With no admissible pair the reference stays at the larger weight that clears the drawdown clause, 20% if neither."""
    adm = {k: r for k, r in rows.items() if not k.startswith(f"{reference}|") and admissible(r, th)["admissible"]}
    if adm:
        k = max(adm, key=lambda x: adm[x]["cagr_long"])
        cand, w = k.split("|")
        return {"winner": cand, "weight": float(w), "key": k, "admissible": sorted(adm), "kept_reference": False}
    ok = [w for w in sorted(weights, reverse=True)
          if rows[f"{reference}|{w}"]["mdd_long"] >= th["mdd_floor"] and rows[f"{reference}|{w}"]["mdd_real"] >= th["mdd_floor"]]
    w = ok[0] if ok else min(weights)
    return {"winner": reference, "weight": float(w), "key": f"{reference}|{w}", "admissible": [], "kept_reference": True}


def contrib_days(L: int, every: int) -> np.ndarray:
    """The sessions (0-based) at whose close `joint_bootstrap` adds the contribution: t with t % every == every - 1."""
    return np.arange(every - 1, L, every)


def path_irr(final: np.ndarray, *, initial: float, contrib: float, every: int, L: int, iters: int = 100) -> np.ndarray:
    """The yearly internal rate of each bootstrap path (the money-weighted CAGR): -initial at 0, -contrib after each contribution session, +final at the end of `L`
    sessions; vectorised bisection on [-0.99, 10]."""
    final = np.asarray(final, float)
    tc = (L - (contrib_days(L, every) + 1)) / TD
    T = L / TD

    def fv(r):
        g = 1.0 + r
        return initial * g ** T + (contrib * (g[:, None] ** tc[None, :]).sum(axis=1) if contrib > 0 and len(tc) else 0.0)

    lo, hi = np.full(final.shape, -0.99), np.full(final.shape, 10.0)
    for _ in range(iters):
        mid = (lo + hi) / 2
        up = fv(mid) < final
        lo, hi = np.where(up, mid, lo), np.where(up, hi, mid)
    return (lo + hi) / 2


def mc_read(cand: pd.DataFrame, ref: pd.DataFrame, *, floor: float, initial: float, contrib: float, every: int, L: int) -> dict:
    """One (candidate, weight) against the reference at the same weight, both from `joint_bootstrap` on the same rows and seed (path i is the same days in both)."""
    if not np.array_equal(cand["path"].to_numpy(), ref["path"].to_numpy()):
        raise ValueError("the candidate's and the reference's paths are not aligned: run both on the same rows and seed")
    irr = path_irr(cand["final"].to_numpy(), initial=initial, contrib=contrib, every=every, L=L)
    return {"p_mdd_ok": float((cand["max_dd"] >= floor).mean()), "mdd_median": float(cand["max_dd"].median()), "mdd_p5": float(cand["max_dd"].quantile(0.05)),
            "irr_median": float(np.median(irr)), "irr_p5": float(np.quantile(irr, 0.05)),
            "p_beats_ref": float((cand["final"].to_numpy() > ref["final"].to_numpy()).mean()), "p_beats_core": float(cand["beats_core"].mean())}


def crash_return(unit: pd.Series, a, b) -> float | None:
    """The curve's return from the last session at or before `a` to the last at or before `b` (None when the curve does not cover `a`)."""
    u = unit.loc[:pd.Timestamp(str(b))]
    x = unit.loc[:pd.Timestamp(str(a))]
    if x.empty or u.empty:
        return None
    return float(u.iloc[-1] / x.iloc[-1] - 1)


def verdicts(s: dict, bars: dict | None = None) -> dict:
    """H1 to H8 from the summary's numbers."""
    th = TH
    rows, dec = s["objective"]["rows"], s["objective"]["decision"]
    win = dec["key"]
    out = {}
    out["H1"] = admissible(rows["ADAPTIVE|0.3"], th)["admissible"]
    mdd = rows[win]["mdd_long"]
    out["H2"] = (not dec["kept_reference"]) and th["mdd_floor"] <= mdd <= -0.40
    out["H3"] = all(r["mdd_real"] >= th["mdd_floor"] for k, r in rows.items() if k.endswith("|0.3"))
    out["H4"] = not any(admissible(rows[f"MED44|{w}"], th)["admissible"] for w in RULE["weights"])
    out["H5"] = s["pbo"]["pbo"] < 0.5
    out["H6"] = s["gates"]["dsr_p_family"] > 0.05
    e = s["eras_spx"]
    out["H7"] = e["BASE"] < e["TBILL"] + 0.02 and e["ADAPTIVE_SPX"] < e["TBILL"]
    mc = s["mc"][win] if win in s["mc"] else None
    out["H8"] = bool(mc and mc["p_mdd_ok"] >= 0.80 and (dec["kept_reference"] or mc["p_beats_ref"] >= 0.60))
    return {k: bool(v) for k, v in out.items()}
