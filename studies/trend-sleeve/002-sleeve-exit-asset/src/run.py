"""Study trend-sleeve/002: the asset the 20% slice (SMA200 +-2% on SPY -> UPRO) holds while it is off: IEF against KMLM, DBMF, RSBT, RSBT with a decay, half IEF and half KMLM, and T-bills as the control,
in study portfolio/000's final portfolio (P1, P2) and on the slice alone (S1, S2), with the paired difference against IEF, the Reality Check and the SPA, the seven gates on the difference, the profile of
the off sessions, the calendar years that carry the gain, the window of the four real funds and the legacy's numbers.

`uv run python studies/trend-sleeve/002-sleeve-exit-asset/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, gates, dates and the family come from meta.yaml, written before the first run.
The *base* runs to the end of the database with study portfolio/000's conventions (RSST without discount, the 15% tax in USD); the *parity* versions cut at the legacy's end and use DBMFSIM as it is.
Study return-stacking/004's, portfolio/000's and trend-sleeve/001's code is loaded from their files, not copied. Nothing here writes to the database: RSBT before its launch is an explicit proxy, calibrated on the real fund.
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
C17, C15, C13 = C.load_017(), C.load_015(), C.load_013()
R13, R15 = C.load_run_013(), C.load_run_015()
BARS, VALIDATION, SEED = META["bars"], META["validation"], META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["costs"]["tax_rate"]
TEST = META["tests"]
LP = META["legacy_parity"]
TOL = LP["tolerance"]
WIN = META["windows"]
EXITS, CHALLENGERS = C.EXITS, C.CHALLENGERS
INITIAL = C13.INITIAL
FAMILY_N = trials.family_n(VALIDATION["dsr"]["family"], rows=VALIDATION["dsr"]["ledger_rows"])
SUB = "5 bps a side, after the 15% tax"
LABEL = {"IEF": "IEF (the base exit)", "KMLM": "KMLM", "DBMF": "DBMF", "RSBT": "RSBT (proxy, real from 2023-02)", "RSBT_DECAY": "RSBT less 2% a year", "IEF_KMLM": "50 IEF / 50 KMLM",
         "CASH": "T-bills (control)", "SPY": "SPY"}
NOTE_RSBT = "no RSBTSIM in the store: the explicit proxy (IEF + MF - CASHX - d, calibrated on the real fund) stands in for the legacy's series"
RSBT_EXITS = ("RSBT", "RSBT_DECAY")


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def head(eq: pd.Series, cash: pd.Series) -> dict:
    return R13.head(eq, cash)


def daily(px: pd.DataFrame, col: str) -> pd.Series:
    return px[col].dropna().pct_change()


def monthly_ret(eq: pd.Series) -> np.ndarray:
    x = eq.to_numpy(float)[C13.month_end_positions(eq.index)]
    return x[1:] / x[:-1] - 1


# ---- the frames and the rulers ----------------------------------------------------------------------------

def alone_frame(px: pd.DataFrame, start: str, end: str | None = None) -> pd.DataFrame:
    """Study return-stacking/004's `long_frame` (SPY, CASH, UPRO, IEF; UPRO and IEF less their ratios before launch) from the first session on or after `start` to `end`, rebased to 1; TBILL is CASH."""
    f = C13.long_frame(px, upro_er=True)[["SPY", "CASH", "UPRO", "IEF"]].loc[pd.Timestamp(start):None if end is None else pd.Timestamp(end)].dropna()
    f = f / f.iloc[0]
    f["TBILL"] = f["CASH"]
    return f


def cut(f: pd.DataFrame, end: str) -> pd.DataFrame:
    g = f.loc[:pd.Timestamp(str(end))]
    return g / g.iloc[0]


def exit_frame(f: pd.DataFrame, px: pd.DataFrame, d: float, *, parity: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The frame `f` with one level column per exit (KMLM, DBMF, RSBT, RSBT_DECAY, IEF_KMLM, CASH; IEF is the frame's own) and the daily returns of the seven. `parity` reads DBMFSIM as it
    is (no expense ratio, no real fund), the legacy's."""
    dbmf_cut = pd.Timestamp("2100-01-01") if parity else px["DBMF"].dropna().index[0]
    r = C.exit_returns(f.index, ief=f["IEF"].pct_change(), cash=f["TBILL"].pct_change(), kmlm=daily(px, "KMLMSIM"), dbmf_sim=daily(px, "DBMFSIM"), dbmf_real=daily(px, "DBMF"),
                       rsbt_real=daily(px, "RSBT"), dbmf_cut=dbmf_cut, rsbt_cut=px["RSBT"].dropna().index[0], er_dbmf=0.0 if parity else META["costs"]["er"]["DBMF"] / 100,
                       decay=META["rsbt_proxy"]["decay"], rsbt_d=d)
    g = f.copy()
    for e in EXITS[1:-1]:                  # CASH is the frame's own TBILL column
        g[e] = C.levels(r[e])
    return g, r


class Ruler:
    """One ruler: a fund frame with the exit columns, the signal's state on its sessions, a cache of curves through study return-stacking/004's simulator. A portfolio holds study portfolio/000's FINAL weights and a
    20% slice; the slice alone holds 100%. The slice is UPRO while the state of the session before is 1 and the exit asset otherwise."""

    def __init__(self, tag: str, kind: str, f: pd.DataFrame, state: pd.Series, r: pd.DataFrame):
        self.tag, self.kind, self.f, self.state, self.r = tag, kind, f, state.astype(int), r
        self.idx, self.cash, self.spy = f.index, f["TBILL"], f["SPY"]
        self.base = dict(R15.BASE_F) if kind == "portfolio" else {}
        self.weight = META["sleeve_rule"]["weight"] if kind == "portfolio" else 1.0
        self.exits = [e for e in EXITS if e in r.columns and C.available(r[e], int(5))]
        self._c: dict = {}

    def sliced(self, start: str) -> "Ruler":
        g = self.f.loc[pd.Timestamp(str(start)):]
        return Ruler(f"{self.tag}@{start}", self.kind, g / g.iloc[0], self.state.loc[g.index], self.r.loc[g.index])

    def curve(self, exit_: str, *, cost: float = COST, tax: float = 0.0, lag: int = 1) -> pd.Series:
        key = (exit_, cost, tax, lag)
        if key not in self._c:
            # the simulator keeps a column named CASH as uninvested money (no interest), so the T-bill exit is the TBILL column (study portfolio/000's FINAL_TBILL)
            w = C13.sleeve_weights(self.state, self.base, self.weight, "UPRO", "TBILL" if exit_ == "CASH" else exit_, "asset", lag)
            self._c[key] = C13.portfolio_curve(w, self.f, cost, tax=tax, freq="M")
        return self._c[key]

    def spy_curve(self) -> pd.Series:
        return INITIAL * self.spy / self.spy.iloc[0]

    def held(self) -> pd.Series:
        """1 on the sessions the slice earns UPRO, 0 on those it earns the exit (the signal of the close of t acts at the close of t+1, so the new asset earns from t+2)."""
        return C13.position(self.state, 2)


def build_rulers(px: pd.DataFrame, state_full: pd.Series, funds: pd.DataFrame, d: float, *, end: str | None = None, parity: bool = False) -> dict[str, Ruler]:
    """P1, P2, S1 and S2, to the end of the database or to `end`."""
    out = {}
    specs = {"P1": ("portfolio", cut(funds, end) if end else funds), "P2": ("portfolio", R15.long_funds(px, str(WIN["long"]["from"]), end, 1.0)),
             "S1": ("slice_alone", alone_frame(px, str(WIN["long"]["from"]), end)), "S2": ("slice_alone", alone_frame(px, str(WIN["base"]["from"]), end))}
    for tag, (kind, f) in specs.items():
        g, r = exit_frame(f, px, d, parity=parity)
        out[tag] = Ruler(tag + ("_parity" if parity else ""), kind, g, state_full.reindex(g.index), r)
    return out


def calibration(px: pd.DataFrame, f: pd.DataFrame) -> dict:
    """`d` of the RSBT proxy on the real fund (the first return of the real fund to the end), and the same for the variant with KMLMSIM as the only managed-futures leg."""
    idx = f.index
    ief, cash = f["IEF"].pct_change(), f["CASH"].pct_change()
    kml, dbm = daily(px, "KMLMSIM").reindex(idx), daily(px, "DBMFSIM").reindex(idx)
    real = daily(px, "RSBT").reindex(idx)
    first = real.first_valid_index()
    target = real.loc[first:]
    mf = kml.where(idx <= pd.Timestamp("2000-01-03"), dbm)
    d = C.calibrate_d(C.rsbt_model(ief, mf, cash, 0.0), target)
    d_kml = C.calibrate_d(C.rsbt_model(ief, kml, cash, 0.0), target)
    model, model_kml = C.rsbt_model(ief, mf, cash, d), C.rsbt_model(ief, kml, cash, d_kml)
    fid = C.fidelity(model, real, start=first)
    return {"d": d, "d_kmlm_only": d_kml, "calibration_from": str(first.date()), "calibration_to": str(real.last_valid_index().date()), "sessions": int(target.notna().sum()),
            "fidelity_proxy": fid, "fidelity_kmlm_only": C.fidelity(model_kml, real, start=first), "fidelity_uncalibrated": C.fidelity(C.rsbt_model(ief, mf, cash, 0.0), real, start=first)}


# ---- the gates -----------------------------------------------------------------------------------------------

def gates_of(eq: pd.Series, rerun, mat: np.ndarray) -> dict:
    """The seven gates on `eq` (DSR with the family's n, and the deflated Sharpe at the other registered n's for reference)."""
    cfg = {k: v for k, v in VALIDATION.items() if k in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = run_gates(eq, config=cfg, seed=SEED, rerun=rerun, pbo_returns=mat)
    required = {k: bool(g["passes"].get(k, False)) for k in REQUIRED}
    rets = eq.dropna().pct_change().dropna()
    return {"passes": {k: bool(v) for k, v in g["passes"].items()}, "required": required, "required_passed": int(sum(required.values())), "overall_pass": all(required.values()),
            "all_passed": int(sum(bool(v) for v in g["passes"].values())), "detail": g["gates"], "dsr_p_at_n": {str(n): float(dsr(rets, n)["p_value"]) for n in VALIDATION["dsr_also_at_n"]}}


def ruler_gates(R: Ruler) -> dict:
    """The gates of each challenger on the curve of its daily log-return difference over IEF (before tax, 5 bps); the PBO over the exits the ruler holds."""
    pre = {e: R.curve(e) for e in R.exits}
    mat = np.column_stack([pre[e].pct_change().fillna(0.0).to_numpy() for e in R.exits])
    out = {}
    for e in (x for x in CHALLENGERS if x in R.exits):
        out[e] = gates_of(C17.diff_equity(pre[e], pre["IEF"]), lambda m, e=e: C17.diff_equity(R.curve(e, cost=COST * m), R.curve("IEF", cost=COST * m)), mat)
    return out


# ---- a ruler's numbers ---------------------------------------------------------------------------------------

def ruler_block(R: Ruler, crises: bool = True) -> dict:
    """Each exit after tax: the headline, the window drawdowns, the worst year; and against IEF the average yearly gain and P(ends ahead) (the same resampled months for every exit), plus the
    Reality Check and the SPA over the exits other than IEF (cash is a control column)."""
    nets = {e: R.curve(e, tax=TAX) for e in R.exits}
    others = [e for e in R.exits if e != "IEF"]
    D = np.column_stack([C.log_diff_monthly(nets[e], nets["IEF"]) for e in others])
    P = C.p_beats(D, paths=TEST["bootstrap"]["paths"], block=TEST["bootstrap"]["mean_block_months"], seed=SEED)
    Ds = np.column_stack([monthly_ret(nets[e]) - monthly_ret(nets["IEF"]) for e in others])
    sp = reality_check(Ds, resamples=TEST["spa"]["resamples"], block_mean=TEST["spa"]["mean_block_months"], seed=SEED)
    rows = {}
    for e in R.exits:
        h = head(nets[e], R.cash)
        row = {**h, "cagr_pre": head(R.curve(e), R.cash)["cagr"], "worst_year": float(R15.calendar_returns(nets[e]).min()), "growth_10k": float(nets[e].iloc[-1])}
        if crises:
            row["crises"] = {str(k): R15.window_mdd(nets[e], str(a), str(b)) for k, (a, b) in WIN["crises"].items()}
        if e != "IEF":
            i = others.index(e)
            row["delta"], row["p"] = C.delta_annual(D[:, i]), float(P[i])
        rows[e] = row
    return {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "sessions": int(len(R.idx)), "months": int(len(D)), "exits": list(R.exits), "kind": R.kind,
            "switches_per_year": C13.switches_per_year(R.held()), "rows": rows,
            "spa": {"N": sp["N"], "T": sp["T"], "rc_p": sp["rc_p"], "spa_p": sp["spa_p"], "best": others[sp["k_best"]], "resamples": TEST["spa"]["resamples"]}}


def decision_block(blocks: dict, gates: dict) -> dict:
    """The frozen rule on every candidate, in the portfolio (P1 against P2) and on the slice alone (S2 against S1)."""
    rule, out = META["decision_rule"]["swap_only_if"], {}
    for ctx, (pri, lng) in {"portfolio": ("P1", "P2"), "slice_alone": ("S2", "S1")}.items():
        rows, b, bl = {}, blocks[pri], blocks[lng]
        for e in (x for x in META["decision_rule"]["candidates"] if x in b["exits"]):
            row = {"spa_p": b["spa"]["spa_p"], "p_primary": b["rows"][e]["p"], "p_long": bl["rows"][e]["p"] if e in bl["rows"] else None,
                   "mdd_gap": b["rows"][e]["max_drawdown"] - b["rows"]["IEF"]["max_drawdown"], "switches_per_year": b["switches_per_year"], "required_passed": gates[pri][e]["required_passed"]}
            rows[e] = {**row, **C.decide(row, rule)}
        out[ctx] = {"primary": pri, "long": lng, "rows": rows, "swap": [e for e, v in rows.items() if v["swap"]], "keep_ief": not any(v["swap"] for v in rows.values())}
    out["recommended"] = next((e for ctx in ("portfolio", "slice_alone") for e in out[ctx]["swap"]), META["decision_rule"]["recommended_if_none"])
    return out


# ---- the off sessions, the years, the real-fund window ---------------------------------------------------------

def off_block(rulers: dict) -> dict:
    out = {}
    for tag in ("S1", "S2"):
        R = rulers[tag]
        rets = {k: R.r[k] for k in ("RSBT", "IEF", "KMLM", "CASH") if C.available(R.r[k])}
        if C.available(R.r["DBMF"]):
            rets["DBMF"] = R.r["DBMF"]
        rets["SPY"] = R.f["SPY"].pct_change()
        out[tag] = {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], **C.off_profile(R.held(), rets)}
    return out


def years_block(rulers: dict) -> dict:
    out = {}
    for tag in ("P1", "S2"):
        R = rulers[tag]
        base = R.curve("IEF", tax=TAX)
        out[tag] = {}
        for e in (x for x in ("RSBT", "KMLM", "DBMF") if x in R.exits):
            yd = C.year_diffs(R.curve(e, tax=TAX), base)
            out[tag][e] = {"years": {str(y): float(v) for y, v in yd.items()}, "top": C.top_k_share(yd, BARS["h7"]["top_k"])}
    return out


def real_window(px: pd.DataFrame, rulers: dict) -> dict:
    """The four real funds from their common first session (2023-02-08): P1 and S2 with each exit read from its fund, descriptive (a handful of switches)."""
    out = {}
    for tag in ("P1", "S2"):
        R = rulers[tag]
        g = R.f.loc[pd.Timestamp(str(WIN["real_funds"]["from"])):]
        g = g / g.iloc[0]
        r = pd.DataFrame({"IEF": g["IEF"].pct_change(), "KMLM": daily(px, "KMLM").reindex(g.index), "DBMF": daily(px, "DBMF").reindex(g.index), "RSBT": daily(px, "RSBT").reindex(g.index),
                          "CASH": g["TBILL"].pct_change()})
        r["IEF_KMLM"] = C.mix_returns(r["IEF"], r["KMLM"])
        if r.iloc[1:].isna().any().any():
            raise ValueError(f"the real-fund window has gaps: {r.isna().sum().to_dict()}")
        h = g.copy()
        for e in (c for c in r.columns[1:] if c != "CASH"):
            h[e] = C.levels(r[e])
        W = Ruler(f"{tag}_real", R.kind, h, R.state.loc[h.index], r)
        b = ruler_block(W, crises=False)
        held = W.held()
        b.update({"off_sessions": int((held == 0).sum()), "state_changes": int((W.state.diff().fillna(0) != 0).sum()), "spy": head(W.spy_curve(), W.cash)})
        out[tag] = b
    return out


# ---- robustness -----------------------------------------------------------------------------------------------

def scenario(nets: dict, cash: pd.Series) -> dict:
    out = {}
    for e, eq in nets.items():
        h = head(eq, cash.reindex(eq.index))
        out[e] = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "sharpe_post": h["sharpe_post"]}
        if e != "IEF":
            out[e]["delta"] = C.delta_annual(C.log_diff_monthly(eq, nets["IEF"]))
    return out


def robustness(rulers: dict) -> dict:
    out = {}
    for tag in ("P1", "S2"):
        R, o = rulers[tag], {}
        for name, kw in (("base", {}), ("cost_2x", {"cost": COST * 2}), ("cost_3x", {"cost": COST * 3}), ("one_session_later", {"lag": 2})):
            o[name] = scenario({e: R.curve(e, tax=TAX, **kw) for e in R.exits}, R.cash)
        o["sub_windows"] = {}
        for name, (a, b) in WIN["sub_windows"].items():
            nets = {}
            for e in R.exits:
                x = R.curve(e, tax=TAX).loc[str(a):None if b is None else str(b)]
                nets[e] = x / x.iloc[0]
            o["sub_windows"][name] = scenario(nets, R.cash)
        o["entries"] = {}
        for start in WIN["entry_dates"]:
            S = R.sliced(str(start))
            o["entries"][str(start)] = scenario({e: S.curve(e, tax=TAX) for e in S.exits}, S.cash)
        out[tag] = o
    return out


def relative_block(rulers: dict, rec: str) -> dict:
    out = {}
    for tag in ("P1", "S2"):
        R = rulers[tag]
        for e in dict.fromkeys(["IEF", rec]):
            eq, spy = R.curve(e, tax=TAX), R.spy_curve()
            out[f"{tag}_{e}"] = {"relative": relative_summary(relative_equity(eq, spy), warmup=BARS["warmup"]),
                                 "telltale": {str(h): telltale(windows(eq, spy, h, warmup=BARS["warmup"]), h) for h in (5, 10)}}
    return out


# ---- the legacy's own numbers ------------------------------------------------------------------------------------

def pcell(cells: list, step: str, name: str, post, got, key: str, note: str | None = None) -> None:
    R13.cell(cells, step, name, post, got, TOL[key])
    if note:
        cells[-1]["note"] = note


def parity_block(px: pd.DataFrame, state_full: pd.Series, funds: pd.DataFrame, d: float, cal: dict, t0: float) -> dict:
    """The legacy's cells against the four rulers cut at its end (2026-09-30), DBMFSIM as it is. Each cell is compared with the registered tolerance; the ones that rest on RSBT carry the note."""
    cells: list = []
    par = build_rulers(px, state_full, funds, d, end=str(WIN["parity_legacy"]["to"]), parity=True)
    blocks, gates = {}, {}
    for tag, R in par.items():
        blocks[tag] = ruler_block(R, crises=False)
        if tag in ("P1", "S2"):
            gates[tag] = ruler_gates(R)
        t0 = tick(f"parity {tag}", t0)
    for tag, spec in LP["rulers"].items():
        b = blocks[tag]
        for e, leg in spec.items():
            if e == "spa_p":
                pcell(cells, f"{tag} SPA", "SPA p", leg, b["spa"]["spa_p"], "p")
                continue
            note = NOTE_RSBT if e in RSBT_EXITS else None
            row = b["rows"].get(e)
            step = f"sleeve-off-mf {tag}"
            for k, key, got in (("cagr", "cagr", None if row is None else row["cagr"]), ("max_drawdown", "max_drawdown", None if row is None else row["max_drawdown"]),
                                ("sharpe", "sharpe", None if row is None else row["sharpe_post"]), ("delta", "diff", None if row is None else row.get("delta")),
                                ("p", "p", None if row is None else row.get("p"))):
                if k in leg:
                    pcell(cells, step, f"{e}: {k}", leg[k], got, key, note)
            if "gates_passed" in leg:
                pcell(cells, step, f"{e}: gates passed (of 7)", leg["gates_passed"], gates[tag][e]["all_passed"], "gates_passed", note)
    lop = LP["off_profile"]
    t_par = par["S1"]
    op = C.off_profile(t_par.held(), {k: t_par.r[k] for k in ("RSBT", "IEF", "KMLM", "CASH")} | {"SPY": t_par.f["SPY"].pct_change()})
    pcell(cells, "sleeve-off-mf off sessions", "share of sessions off", lop["off_share"], op["off_share"], "share")
    for k in ("RSBT", "SPY", "IEF", "KMLM", "CASH"):
        pcell(cells, "sleeve-off-mf off sessions", f"{k}: annualised return on the off sessions", lop[k], op[k]["ann"], "log_return", NOTE_RSBT if k == "RSBT" else None)
    fid = LP["fidelity"]
    pcell(cells, "sleeve-off-mf calibration", "d of the proxy (yearly)", LP["calibration"]["d"], d, "diff", NOTE_RSBT)
    pcell(cells, "sleeve-off-mf fidelity", "model against the legacy's own RSBT series: monthly correlation", fid["model_vs_own_series_corr"], None, "corr", NOTE_RSBT)
    pcell(cells, "sleeve-off-mf fidelity", "the legacy's own series against the real fund: monthly correlation", fid["own_series_vs_real_corr"], None, "corr", NOTE_RSBT)
    pcell(cells, "sleeve-off-mf fidelity", "model with KMLMSIM against the real fund: monthly correlation", fid["model_vs_real_corr"], cal["fidelity_kmlm_only"]["corr"], "corr", NOTE_RSBT)
    return {"n": len(cells), "within": sum(c["within"] is True for c in cells), "outside": sum(c["within"] is False for c in cells), "not_comparable": sum(c["within"] is None for c in cells),
            "cells": cells, "window_end": str(WIN["parity_legacy"]["to"]), "decision": {k: v for k, v in decision_block(blocks, gates).items() if k != "recommended"},
            "off_profile": {k: v for k, v in op.items()}}


# ---- the cited numbers and the identities ------------------------------------------------------------------------

def cited_block() -> dict:
    return {k: {kk: C15.cited(v["study"], key) for kk, key in v["keys"].items()} for k, v in META["cited"].items() if v["keys"]}


def identities(rulers: dict) -> dict:
    spec, out = META["integrity"], {}
    P1, S2 = rulers["P1"], rulers["S2"]
    for name, ruler, e in (("FINAL_IEF_is_015", P1, "IEF"), ("FINAL_CASH_is_015", P1, "CASH"), ("FINAL_KMLM_is_015", P1, "KMLM"), ("S2_IEF_is_017", S2, "IEF"), ("S2_CASH_is_017", S2, "CASH")):
        s = spec[name]
        h = head(ruler.curve(e, tax=TAX), ruler.cash)
        row = {"exit": e, "ruler": ruler.tag, "tolerance": s["tolerance"]}
        for key, got in (("cagr_key", h["cagr"]), ("mdd_key", h["max_drawdown"])):
            if key in s:
                want = C15.cited(s["study"], s[key])
                row[key[:-4]] = {"this": got, "cited": want["value"], "source": want["source"], "abs_diff": abs(got - want["value"])}
        out[name] = row
    return out


# ---- hypotheses ---------------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    b, h = BARS, {}
    dec, R = s["decision"], s["rulers"]
    h["H1"] = {"pass": bool(dec["portfolio"]["keep_ief"] and dec["slice_alone"]["keep_ief"]), "swap_portfolio": dec["portfolio"]["swap"], "swap_slice": dec["slice_alone"]["swap"],
               "failed_clauses": {c: {e: v["failed"] for e, v in dec[c]["rows"].items()} for c in ("portfolio", "slice_alone")}}
    b2 = b["h2"]
    best, rsbt_ok = {}, True
    for tag in b2["rulers"]:
        d = {e: R[tag]["rows"][e]["delta"] for e in b2["among"]}
        best[tag] = max(d, key=d.get)
        rsbt_ok = rsbt_ok and best[tag] == "RSBT" and d["RSBT"] > b2["delta_min"] and R[tag]["rows"]["RSBT"]["p"] < b2["p_max"]
    h["H2"] = {"pass": bool(rsbt_ok), "best": best, "rsbt": {t: {"delta": R[t]["rows"]["RSBT"]["delta"], "p": R[t]["rows"]["RSBT"]["p"]} for t in b2["rulers"]}}
    k_gain = R["P1"]["rows"]["KMLM"]["max_drawdown"] - R["P1"]["rows"]["IEF"]["max_drawdown"]
    h["H3"] = {"pass": bool(R["S2"]["rows"]["KMLM"]["delta"] < b["h3"]["s2_delta_max"] and k_gain >= b["h3"]["p1_mdd_gain_min"]), "s2_delta": R["S2"]["rows"]["KMLM"]["delta"], "p1_mdd_gain": k_gain}
    ap = s["off_profile"][b["h4"]["window"]]
    h["H4"] = {"pass": bool(all(ap["IEF"]["ann"] > ap[x]["ann"] for x in b["h4"]["ief_over"])), "ann": {k: ap[k]["ann"] for k in ("IEF", "KMLM", "CASH", "RSBT", "SPY")}, "off_share": ap["off_share"]}
    h["H5"] = {"pass": bool(R["S2"]["rows"]["IEF_KMLM"]["delta"] <= b["h5"]["mix_s2_delta_max"] and R["S2"]["rows"]["RSBT"]["delta"] > b["h5"]["rsbt_s2_delta_min"]),
               "mix_delta": R["S2"]["rows"]["IEF_KMLM"]["delta"], "rsbt_delta": R["S2"]["rows"]["RSBT"]["delta"]}
    h["H6"] = {"pass": bool(all(R[t]["rows"]["CASH"]["delta"] < b["h6"]["delta_max"] for t in b["h6"]["rulers"])), "delta": {t: R[t]["rows"]["CASH"]["delta"] for t in b["h6"]["rulers"]}}
    top = s["years"][b["h7"]["ruler"]]["RSBT"]["top"]
    h["H7"] = {"pass": bool(top["exceeds"]), "years": top["years"], "top": top["top"], "total": top["total"]}
    g8, ok = {}, True
    for t in b["h8"]["rulers"]:
        d = {e: R[t]["rows"][e]["delta"] for e in CHALLENGERS if e in R[t]["rows"]}
        e = max(d, key=d.get)
        g8[t] = {"best": e, "required_passed": s["gates"][t][e]["required_passed"], "required": s["gates"][t][e]["required"]}
        ok = ok and g8[t]["required_passed"] <= b["h8"]["required_passed_max"]
    spa = {t: R[t]["spa"]["spa_p"] for t in b["h8"]["spa_rulers"]}
    h["H8"] = {"pass": bool(ok and all(p >= b["h8"]["spa_p_min"] for p in spa.values())), "gates": g8, "spa_p": spa}
    fid = s["data"]["fidelity_proxy"]
    h["H9"] = {"pass": bool(fid["corr"] < b["h9"]["corr_max"]), "corr": fid["corr"], "te": fid["te"], "months": fid["months"], "corr_kmlm_only": s["data"]["fidelity_kmlm_only"]["corr"]}
    return h


def verdicts(s: dict) -> dict:
    return {k: v["pass"] for k, v in s["hypotheses"].items()}


# ---- the run ----------------------------------------------------------------------------------------------

def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = load_prices(META["datasets"]["tickers"])
    mom = store.read("factor", "MOM") / 100
    S13, _, _, info = R13.build(px, mom)
    funds, _ = R15.extended(S13.funds, px, R15.META["costs"]["er"]["JPFP"])
    state_full = ma_signal(px["SPYSIM"].dropna(), 200, enter=0.02, exit=0.02)
    cal = calibration(px, alone_frame(px, str(WIN["base"]["from"])))
    d = cal["d"]
    t0 = tick("funds and calibration ready", t0)
    rulers = build_rulers(px, state_full, funds, d)
    blocks = {}
    for tag, R in rulers.items():
        blocks[tag] = ruler_block(R)
        t0 = tick(f"ruler {tag}", t0)
    gates = {}
    for tag in ("P1", "S2"):
        gates[tag] = ruler_gates(rulers[tag])
        t0 = tick(f"gates {tag}", t0)
    dec = decision_block(blocks, gates)
    off, years = off_block(rulers), years_block(rulers)
    real = real_window(px, rulers)
    t0 = tick("off sessions, years, real window", t0)
    rob = robustness(rulers)
    t0 = tick("robustness", t0)
    rel = relative_block(rulers, dec["recommended"])
    par = parity_block(px, state_full, funds, d, cal, t0)
    t0 = tick("parity", t0)
    summary = {"window": [str(rulers["S2"].idx[0].date()), str(rulers["S2"].idx[-1].date())], "long_window": [str(rulers["S1"].idx[0].date()), str(rulers["S1"].idx[-1].date())],
               "data": {**cal, "er_pre": info["er_pre"], "rsbt_first": str(px["RSBT"].dropna().index[0].date()), "dbmf_first": str(px["DBMF"].dropna().index[0].date()),
                        "kmlm_real_first": str(px["KMLM"].dropna().index[0].date()), "ruler_sessions": {k: int(len(v.idx)) for k, v in rulers.items()}},
               "trials": {"registered": META["n_trials"], "counted": len(EXITS) * 2, "family": META["n_trials_family"], "ledger_family": int(FAMILY_N)},
               "rulers": blocks, "gates": gates, "decision": dec, "off_profile": off, "years": years, "real_window": real, "robustness": rob, "relative": rel, "parity": par,
               "identities": identities(rulers), "cited": cited_block(), "spy": {t: head(rulers[t].spy_curve(), rulers[t].cash) for t in ("P1", "S2")}}
    summary["hypotheses"] = hypotheses(summary)
    summary["verdicts"] = verdicts(summary)
    tick("done", t0)
    return summary, {"rulers": rulers, "rec": dec["recommended"]}


# ---- tables ----------------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%"


def pp(x, d: int = 2) -> str:
    return "—" if x is None else f"{x * 100:+.{d}f} pp"


def tb(rows: list, cols: list) -> str:
    return markdown_table(rows, cols)


def yn(v) -> str:
    return "pass" if v else "fail"


def t_data(s: dict) -> str:
    d = s["data"]
    rows = [{"measure": "d of the proxy (a year)", "value": f"{d['d'] * 100:+.3f}%"}, {"measure": "d of the variant with KMLMSIM only", "value": f"{d['d_kmlm_only'] * 100:+.3f}%"},
            {"measure": "calibration window", "value": f"{d['calibration_from']} to {d['calibration_to']} ({d['sessions']} returns)"}]
    for k, lab in (("fidelity_proxy", "proxy"), ("fidelity_uncalibrated", "proxy with d = 0"), ("fidelity_kmlm_only", "variant with KMLMSIM only")):
        f = d[k]
        rows.append({"measure": f"{lab} against the real fund: monthly correlation / tracking error / yearly growth (model, real)",
                     "value": f"{f['corr']:.3f} / {f['te'] * 100:.1f} pp / {pc(f['cagr_model'], 2)}, {pc(f['cagr_real'], 2)} ({f['months']} months)"})
    return tb(rows, ["measure", "value"])


def t_ruler(s: dict, tag: str) -> str:
    b = s["rulers"][tag]
    cr = list(next(iter(b["rows"].values())).get("crises", {}))
    rows = []
    for e, r in b["rows"].items():
        rows.append({"exit": LABEL[e], "CAGR": pc(r["cagr"], 2), "max drawdown": pc(r["max_drawdown"]), "Sharpe": f"{r['sharpe_post']:.2f}", "worst year": pc(r["worst_year"]),
                     **{c: pc(r["crises"][c], 1) for c in cr}, "gain over IEF": pp(r.get("delta")), "P(ends ahead)": "—" if "p" not in r else f"{r['p']:.3f}"})
    sp = b["spa"]
    return tb(rows, ["exit", "CAGR", "max drawdown", "Sharpe", "worst year", *cr, "gain over IEF", "P(ends ahead)"]) + (
        f"\n\n{b['window'][0]} to {b['window'][1]}, {b['months']} months, {b['switches_per_year']:.2f} switches a year. Reality Check p {sp['rc_p']:.3f}, SPA p {sp['spa_p']:.3f}, best {sp['best']} "
        f"({sp['N']} exits other than IEF, {sp['resamples']:,} resamples)")


def t_p1(s: dict) -> str:
    return t_ruler(s, "P1")


def t_p2(s: dict) -> str:
    return t_ruler(s, "P2")


def t_s1(s: dict) -> str:
    return t_ruler(s, "S1")


def t_s2(s: dict) -> str:
    return t_ruler(s, "S2")


def t_spa(s: dict) -> str:
    rows = [{"ruler": k, "window": f"{b['window'][0]} to {b['window'][1]}", "exits tested": b["spa"]["N"], "months": b["spa"]["T"], "Reality Check p": f"{b['spa']['rc_p']:.3f}", "SPA p": f"{b['spa']['spa_p']:.3f}",
             "best": b["spa"]["best"]} for k, b in s["rulers"].items()]
    return tb(rows, ["ruler", "window", "exits tested", "months", "Reality Check p", "SPA p", "best"])


def t_gates(s: dict) -> str:
    cols = ["ruler", "challenger", *REQUIRED, "required passed", "monitoring 12m / 3m", "all 7", f"DSR p at n = {VALIDATION['dsr_also_at_n'][0]} / {VALIDATION['dsr_also_at_n'][1]}"]
    rows = []
    for tag, d in s["gates"].items():
        for e, g in d.items():
            rows.append({"ruler": tag, "challenger": e, **{k: yn(g["passes"][k]) for k in REQUIRED}, "required passed": f"{g['required_passed']} of 5",
                         "monitoring 12m / 3m": f"{yn(g['passes'].get('oos_block'))} / {yn(g['passes'].get('forward_stress'))}", "all 7": f"{g['all_passed']} of 7",
                         cols[-1]: " / ".join(f"{g['dsr_p_at_n'][str(n)]:.3f}" for n in VALIDATION["dsr_also_at_n"])})
    return tb(rows, cols)


def t_decision(s: dict) -> str:
    rows = []
    for ctx in ("portfolio", "slice_alone"):
        for e, v in s["decision"][ctx]["rows"].items():
            rows.append({"context": f"{ctx} ({s['decision'][ctx]['primary']} against {s['decision'][ctx]['long']})", "candidate": e, "SPA p": f"{v['spa_p']:.3f}", "P primary": f"{v['p_primary']:.3f}",
                         "P long": "—" if v["p_long"] is None else f"{v['p_long']:.3f}", "drawdown vs IEF": pp(v["mdd_gap"], 1), "switches a year": f"{v['switches_per_year']:.2f}",
                         "required gates": f"{v['required_passed']} of 5", "swap": "yes" if v["swap"] else "no", "clauses that fail": ", ".join(v["failed"]) or "none"})
    return tb(rows, ["context", "candidate", "SPA p", "P primary", "P long", "drawdown vs IEF", "switches a year", "required gates", "swap", "clauses that fail"]) + f"\n\nRecommended exit: {s['decision']['recommended']}"


def t_off(s: dict) -> str:
    rows = []
    for tag, p in s["off_profile"].items():
        for k, v in p.items():
            if isinstance(v, dict):
                rows.append({"window": f"{tag}: {p['window'][0]} to {p['window'][1]}", "asset": k, "annualised return on the off sessions": pc(v["ann"], 1), "sessions": v["days"], "share of sessions off": pc(p["off_share"], 1)})
    return tb(rows, ["window", "asset", "annualised return on the off sessions", "sessions", "share of sessions off"])


def t_years(s: dict) -> str:
    rows = []
    for tag, d in s["years"].items():
        for e, v in d.items():
            rows.append({"ruler": tag, "exit": e, "best three years": ", ".join(map(str, v["top"]["years"])), "their log difference": f"{v['top']['top'] * 100:+.1f} pp", "whole period": f"{v['top']['total'] * 100:+.1f} pp",
                         "best years worth more than the whole": "yes" if v["top"]["exceeds"] else "no"})
    yd = s["years"]["S2"]["RSBT"]["years"]
    return tb(rows, ["ruler", "exit", "best three years", "their log difference", "whole period", "best years worth more than the whole"]) + "\n\n" + tb(
        [{"year": y, "RSBT less IEF, S2 (log-return)": pp(v, 1)} for y, v in yd.items()], ["year", "RSBT less IEF, S2 (log-return)"])


def t_real(s: dict) -> str:
    rows = []
    for tag, b in s["real_window"].items():
        for e, r in b["rows"].items():
            rows.append({"ruler": f"{tag}: {b['window'][0]} to {b['window'][1]}", "exit": LABEL.get(e, e), "CAGR": pc(r["cagr"], 2), "max drawdown": pc(r["max_drawdown"]), "gain over IEF": pp(r.get("delta")),
                         "P(ends ahead)": "—" if "p" not in r else f"{r['p']:.3f}"})
        rows.append({"ruler": f"{tag}", "exit": "SPY", "CAGR": pc(b["spy"]["cagr"], 2), "max drawdown": pc(b["spy"]["max_drawdown"]), "gain over IEF": "—", "P(ends ahead)": "—"})
    foot = "; ".join(f"{t}: {b['off_sessions']} sessions off, {b['state_changes']} state changes, {b['months']} months" for t, b in s["real_window"].items())
    return tb(rows, ["ruler", "exit", "CAGR", "max drawdown", "gain over IEF", "P(ends ahead)"]) + f"\n\n{foot}"


def t_robust(s: dict) -> str:
    rows = []
    for tag, o in s["robustness"].items():
        for name in ("base", "cost_2x", "cost_3x", "one_session_later"):
            rows.append({"ruler": tag, "scenario": name, **{e: f"{pc(v['cagr'], 2)} ({pp(v.get('delta', 0.0))})" for e, v in o[name].items()}})
    cols = ["ruler", "scenario", *EXITS]
    sub = []
    for tag, o in s["robustness"].items():
        for grp, lab in (("sub_windows", "window"), ("entries", "entry")):
            for k, sc in o[grp].items():
                sub.append({"ruler": tag, lab: k, **{e: pc(v["cagr"], 2) + ("" if "delta" not in v else f" ({pp(v['delta'])})") for e, v in sc.items()}})
    out = tb(rows, cols) + "\n\nCAGR after tax (gain over IEF).\n\n"
    for lab in ("window", "entry"):
        part = [r for r in sub if lab in r]
        out += tb(part, ["ruler", lab, *EXITS]) + "\n\n"
    return out.rstrip()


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
        for m in ("cagr", "mdd"):
            if m in v:
                rows.append({"identity": f"{k} ({v['ruler']}, exit {v['exit']}): {m}", "this study": f"{v[m]['this']:.6f}", "cited": f"{v[m]['cited']:.6f}", "abs diff": f"{v[m]['abs_diff']:.2e}"})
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


TABLES = (t_data, t_p1, t_p2, t_s1, t_s2, t_spa, t_gates, t_decision, t_off, t_years, t_real, t_robust, t_parity, t_cited, t_identities, t_hyp)


# ---- figures ---------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    R, rec = extra["rulers"], extra["rec"]
    S2 = R["S2"]
    # fig01: growth of the slice alone with each exit (log); each line has its own dash, the benchmark is black
    eq = pd.DataFrame({LABEL[e]: S2.curve(e, tax=TAX) for e in S2.exits})
    eq["SPY"] = S2.spy_curve()
    _save(charts.line(eq, title="The slice alone with each exit asset: growth of $10,000, 2000-2026", log=True, benchmark="SPY", dashes=True, y_title="growth (log)", x_title="date", subtitle=SUB), "fig01-growth-s2.png")
    # fig02, fig03: the gain over IEF and P(ends ahead), labelled bars (the sign is in the label), the two primary rulers
    others = [e for e in EXITS if e != "IEF"]
    gain = pd.DataFrame({"P1 portfolio": {LABEL[e]: s["rulers"]["P1"]["rows"][e]["delta"] for e in others}, "S2 slice alone": {LABEL[e]: s["rulers"]["S2"]["rows"][e]["delta"] for e in others}})
    _save(charts.bar(gain, title="Average yearly gain over IEF as the exit", subtitle=SUB + "; exp(12 x the mean monthly log difference) - 1", y_title="gain a year", value_format="{:+.2%}"), "fig02-gain.png")
    pdf = pd.DataFrame({"P1 portfolio": {LABEL[e]: s["rulers"]["P1"]["rows"][e]["p"] for e in others}, "S2 slice alone": {LABEL[e]: s["rulers"]["S2"]["rows"][e]["p"] for e in others}})
    _save(charts.bar(pdf, title="Probability that the exit ends ahead of IEF", subtitle="Paired stationary bootstrap of the monthly difference, 5,000 resamples; the bar to swap is 0.95", y_title="P(ends ahead)", value_format="{:.2f}"), "fig03-p.png")
    # fig04: return on the sessions the slice is off
    assets = ["RSBT", "SPY", "IEF", "KMLM", "CASH"]
    off = pd.DataFrame({f"{t}: {p['window'][0][:4]}-{p['window'][1][:4]}": {a: p[a]["ann"] for a in assets} for t, p in s["off_profile"].items()})
    _save(charts.bar(off, title="What each asset earned on the sessions the slice is off", subtitle="Annualised geometric return, gross of cost and tax; the exit is held only on these sessions", y_title="return a year", value_format="{:.1%}"), "fig04-off-sessions.png")
    # fig05: the calendar years of RSBT less IEF on the slice alone
    yd = s["years"]["S2"]["RSBT"]["years"]
    _save(charts.bar(pd.DataFrame({"RSBT less IEF": yd}), title="The slice alone: RSBT less IEF as the exit, by calendar year", subtitle=SUB + "; log-return difference", y_title="difference in the year", value_format="{:+.0%}"), "fig05-years.png")
    # fig06: the gates of each challenger, as a table of check marks
    cols, cell, z, names = [*REQUIRED, "12m", "3m"], {}, {}, []
    for t, d in s["gates"].items():
        for e, g in d.items():
            key = f"{t} {e}"
            names.append(key)
            vals = [g["passes"][k] for k in REQUIRED] + [g["passes"].get("oos_block", False), g["passes"].get("forward_stress", False)]
            cell[key], z[key] = ["✓ pass" if v else "✗ fail" for v in vals], [1.0 if v else 0.0 for v in vals]
    zdf, tdf = pd.DataFrame(z, index=cols).T.loc[names], pd.DataFrame(cell, index=cols).T.loc[names]
    _save(charts.heatmap(zdf, title="The seven gates on the difference over IEF", subtitle="Dark with ✓: pass; light with ✗: fail. The last two columns are monitoring only", text=tdf), "fig06-gates.png")
    # fig07: wealth relative to SPY with the recommended exit
    P1 = R["P1"]
    spy = P1.spy_curve()
    rel = pd.DataFrame({f"FINAL, exit {rec} / SPY": P1.curve(rec, tax=TAX) / spy, f"slice alone, exit {rec} / SPY": S2.curve(rec, tax=TAX).reindex(spy.index) / spy})
    rel = rel / rel.iloc[0]
    _save(charts.line(rel, title="Wealth relative to SPY after tax, 2000-2026", dashes=True, log=True, y_title="relative wealth (log, 1 = SPY)", x_title="date", subtitle=SUB), "fig07-relative.png")


def _plain(o):
    return R13._plain(o)


def main() -> None:
    summary, extra = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    summary = _plain(summary)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    figures(summary, extra)
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")
    pd.DataFrame(summary["parity"]["cells"]).to_csv(RESULTS / "parity.csv", index=False)
    rows = [{"ruler": t, "exit": e, **{k: v for k, v in r.items() if k != "crises"}} for t, b in summary["rulers"].items() for e, r in b["rows"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "rulers.csv", index=False, float_format="%.8g")
    pd.DataFrame([{"ruler": t, "exit": e, "year": int(y), "log_diff": v} for t, d in summary["years"].items() for e, x in d.items() for y, v in x["years"].items()]).to_csv(RESULTS / "year_diffs.csv", index=False, float_format="%.8g")
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
