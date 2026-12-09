"""Study trend-sleeve/001: the 20% slice (SMA200 +-2% on SPY -> UPRO, IEF when off) checked: integrity, where the return comes from, the seven gates alone and inside study portfolio/000's final portfolio,
a gold and managed-futures slice beside it, and a light SPA over the slice variants study portfolio/000 already built.

`uv run python studies/trend-sleeve/001-sleeve-verification/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, gates, dates and the family come from meta.yaml, written before the
first run. The *base* runs to the end of the database with study portfolio/000's conventions (RSST without discount, the 15% tax in USD, SPY untaxed); the *parity* versions cut at each legacy study's own
end. Study return-stacking/004's and study portfolio/000's code (`Setup`, `FS`, the bootstraps, the headline) is loaded from their files, not copied.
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
C15, C13 = C.load_015(), C.load_013()
R13, R15 = C.load_run_013(), C.load_run_015()
BARS, VALIDATION, SEED = META["bars"], META["validation"], META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["costs"]["tax_rate"]
BOOT = META["bootstrap"]
INITIAL = C13.INITIAL
LP = META["legacy_parity"]
TOL = LP["tolerance"]
PAR = META["windows"]["parity_legacy"]
WIN = META["windows"]
FAMILY_N = trials.family_n(VALIDATION["dsr"]["family"], rows=VALIDATION["dsr"]["ledger_rows"])
SUB = "5 bps a side, after the 15% tax"
EXITS = {"SLICE_IEF": "IEF", "SLICE_GLD": "GLD", "SLICE_CASH": C.TBILL}
RULERS = {"S2": str(WIN["base"]["from"]), "S1": str(WIN["long"]["from"]), "L": str(WIN["L"]["from"])}
SLICES = ("D1", "D2", "D3", "D4")
FIXED_W = (0.80, 0.70, 0.60, 0.50)
LABEL = {"SLICE_IEF": "slice, exit IEF", "SLICE_GLD": "slice, exit gold", "SLICE_CASH": "slice, exit T-bills", "SPY": "SPY", "UPRO": "UPRO held", "FINAL": "FINAL (30 RSST + 15 JPFP / 35 GDE / 20 slice)",
         "FINAL_NOSLICE": "the same legs without the slice", "SLICE_PRICE": "FINAL, signal on the price without dividends"}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def head(eq: pd.Series, cash: pd.Series) -> dict:
    return R13.head(eq, cash)


# ---- the slice alone ------------------------------------------------------------------------------------

def alone_frame(px: pd.DataFrame, start: str, end: str | None = None, need: tuple = ("SPY", "CASH", "UPRO", "IEF"), mf: bool = False) -> pd.DataFrame:
    """Daily levels (1 on the first session) of SPY, CASH, UPRO and IEF from study return-stacking/004's `long_frame` (UPRO and IEF less their ratios before launch) plus GLDSIM and, when `mf`, managed
    futures (KMLMSIM until 2000-01-03, DBMFSIM after), from the first session on or after `start` to `end`, on the sessions every needed series shares. TBILL is CASH's level: the asset the T-bills exit and D0 hold."""
    f = C13.long_frame(px, upro_er=True)
    f["GLD"] = px["GLDSIM"]
    f = f.loc[pd.Timestamp(start):None if end is None else pd.Timestamp(end)]
    cols = [*need, *(["GLD"] if "GLD" in need else [])]
    f = f.dropna(subset=cols)
    if mf:
        idx = f.index
        kml, dbm = (px[c].dropna().pct_change().reindex(idx) for c in ("KMLMSIM", "DBMFSIM"))
        kml.iloc[0] = 0.0
        f["MF"] = (1 + C.splice_returns(kml, dbm, "2000-01-03")).cumprod()
        cols = [*cols, "MF"]
    f = f[sorted(set(cols), key=cols.index)]
    f = f / f.iloc[0]
    f[C.TBILL] = f["CASH"]
    return f


class Alone:
    """The slice alone on one frame: the state (SMA200 +-2% on SPYSIM's full history), a cache of curves through study return-stacking/004's simulator, 100% in UPRO or in the exit asset."""

    def __init__(self, tag: str, f: pd.DataFrame, state: pd.Series):
        self.tag, self.f, self.state = tag, f, state.astype(int)
        self.idx, self.cash, self.spy = f.index, f["CASH"], f["SPY"]
        self._c: dict = {}

    def sliced(self, start: str) -> "Alone":
        g = self.f.loc[pd.Timestamp(str(start)):]
        return Alone(f"{self.tag}@{start}", g / g.iloc[0], self.state.loc[g.index])

    def curve(self, exit_: str, *, cost: float = COST, tax: float = 0.0, lag: int = 1) -> pd.Series:
        key = (exit_, cost, tax, lag)
        if key not in self._c:
            self._c[key] = C.slice_curve(self.state, self.f, "UPRO", exit_, lag=lag, cost=cost, tax=tax)
        return self._c[key]

    def spy_curve(self) -> pd.Series:
        return INITIAL * self.spy / self.spy.iloc[0]

    def held(self) -> pd.Series:
        """The asset that earns each day: the signal of the close of t acts at the close of t+1, so the new asset earns from t+2."""
        return C13.position(self.state, 2)


def make_alone(px: pd.DataFrame, state_full: pd.Series, tag: str, start: str, end: str | None = None, need: tuple = ("SPY", "CASH", "UPRO", "IEF"), mf: bool = False) -> Alone:
    f = alone_frame(px, start, end, need, mf)
    return Alone(tag, f, state_full.reindex(f.index))


# ---- the gates --------------------------------------------------------------------------------------------

def gates_of(eq: pd.Series, rerun, mat: np.ndarray, n_alt: tuple = (3, int(META["n_trials"]))) -> dict:
    """The seven gates on `eq` (DSR with the family's n, and the deflated Sharpe at the other n's for reference)."""
    cfg = {k: v for k, v in VALIDATION.items() if k in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = run_gates(eq, config=cfg, seed=SEED, rerun=rerun, pbo_returns=mat)
    required = {k: bool(g["passes"].get(k, False)) for k in REQUIRED}
    rets = eq.dropna().pct_change().dropna()
    return {"passes": {k: bool(v) for k, v in g["passes"].items()}, "required": required, "required_passed": int(sum(required.values())), "overall_pass": all(required.values()),
            "all_passed": int(sum(bool(v) for v in g["passes"].values())), "detail": g["gates"], "dsr_p_at_n": {str(n): float(dsr(rets, n)["p_value"]) for n in n_alt}}


def alone_gates(A: Alone, tax: float) -> dict:
    """Gates of each exit alone, absolute (base A) and against SPY (base B: the daily log-return difference as an equity curve)."""
    spy = A.spy_curve()
    cur = {n: A.curve(e, tax=tax) for n, e in EXITS.items()}
    diffs = {n: C.diff_equity(c, spy) for n, c in cur.items()}
    mat_a = np.column_stack([c.pct_change().fillna(0.0).to_numpy() for c in cur.values()])
    mat_b = np.column_stack([d.pct_change().fillna(0.0).to_numpy() for d in diffs.values()])
    out = {"absolute": {}, "against_spy": {}}
    for n, e in EXITS.items():
        out["absolute"][n] = gates_of(cur[n], lambda m, e=e: A.curve(e, cost=COST * m, tax=tax), mat_a)
        out["against_spy"][n] = gates_of(diffs[n], lambda m, e=e: C.diff_equity(A.curve(e, cost=COST * m, tax=tax), spy), mat_b)
    return out


# ---- integrity ---------------------------------------------------------------------------------------------

def band_check(px: pd.DataFrame) -> dict:
    s = px["SPYSIM"].dropna()
    fn = lambda p: ma_signal(p, 200, enter=0.02, exit=0.02)  # noqa: E731
    want, got = fn(s), C.band_loop(s, 200, 0.02, 0.02)
    cuts = C.lookahead_cuts(s, fn, n=META["cuts"]["n"], seed=META["cuts"]["seed"])
    return {"days": int(len(s)), "first": str(s.index[0].date()), "mismatch_days": int((got != want).sum()), "on_days": int(want.sum()), "cuts": cuts}


def alignment_check(A: Alone) -> dict:
    """H2: the first signal change after 1999-12-31 at lags 0, 1 and 2 (no cost, no tax), the cost identity on every full-switch day and the synthetic tax case."""
    s = C.first_change_after(A.state, META["alignment"]["signal_after"])
    new_is_ief = int(A.state.iloc[s]) == 0
    old, new = (A.f["UPRO"], A.f["IEF"]) if new_is_ief else (A.f["IEF"], A.f["UPRO"])
    lags = {}
    for lag in META["alignment"]["lags"]:
        nav = A.curve("IEF", cost=0.0, lag=lag)
        rows = C.alignment(nav.pct_change(), old.pct_change(), new.pct_change(), s)
        lags[f"lag{lag}"] = {"first_new_asset_offset": C.first_new_asset_offset(rows), "max_residual": max(r["residual"] for r in rows), "rows": rows}
    free, paid = A.curve("IEF", cost=0.0), A.curve("IEF", cost=COST)
    sw = [int(p) + 1 for p in np.flatnonzero(A.state.diff().fillna(0).to_numpy() != 0) if p > 0 and p + 1 < len(A.idx)]
    dev = [abs(C.switch_loss(paid, free, p) - C.expected_switch_loss(COST)) for p in sw]
    tax = C.tax_case(TAX)
    return {"signal_day": str(A.idx[s].date()), "switch_to": "IEF" if new_is_ief else "UPRO", "lags": lags,
            "cost": {"switch_days": len(sw), "max_abs_dev": float(max(dev)), "expected_loss": C.expected_switch_loss(COST), "cost": COST},
            "tax": {**tax, "abs_diff": abs(tax["tax_paid"] - tax["tax_expected"])}}


def data_check(px: pd.DataFrame) -> dict:
    """H3: each simulated series against the real ETF on the common sessions (IEF also from 2004-01-02)."""
    out = {"SPY": C.track_check(px["SPYSIM"].dropna(), px["SPY"].dropna()), "UPRO": C.track_check(px["UPROSIM"].dropna(), px["UPRO"].dropna()),
           "IEF": C.track_check(px["IEFSIM"].dropna(), px["IEF"].dropna()), "IEF_2004": C.track_check(px["IEFSIM"].dropna(), px["IEF"].dropna(), start=str(BARS["h3"]["ief_from"]))}
    b = BARS["h3"]
    for k, v in out.items():
        v["passes"] = bool(v["corr"] >= b["corr_min"] and abs(v["cagr_diff"]) <= b["cagr_diff_max"])
    return out


def price_signal(px: pd.DataFrame, S_final, parity_final=None) -> dict:
    """H4: the signal on the price without dividends against the one on total return (the 20% slice's own state), from the first session with 200 closes of the price series; and the
    final portfolio's CAGR after tax with each."""
    price = px["SPY.price"].dropna()
    st_p = ma_signal(price, 200, enter=0.02, exit=0.02)
    st_t = ma_signal(px["SPYSIM"].dropna(), 200, enter=0.02, exit=0.02).reindex(price.index)
    a = price.index[199]
    sp, tr = st_p.loc[a:], st_t.loc[a:]
    sw = lambda s: int((s.diff().fillna(0) != 0).sum())  # noqa: E731
    only_p = [str(d.date()) for d in sp.index[(sp.diff().fillna(0) != 0).to_numpy() & (tr.diff().fillna(0) == 0).to_numpy()]]
    only_t = [str(d.date()) for d in tr.index[(tr.diff().fillna(0) != 0).to_numpy() & (sp.diff().fillna(0) == 0).to_numpy()]]
    last = px["SPYSIM"].dropna().iloc[-1]
    ref = px["SPYSIM"].dropna().iloc[-200:].mean()
    pref = price.iloc[-200:].mean()
    def last_switches(s):
        ch = s[(s.diff().fillna(0) != 0)]
        return [{"date": str(d.date()), "to": "ON (UPRO)" if v else "OFF (IEF)"} for d, v in ch.iloc[-10:].items()]
    cur = {"date": str(px["SPYSIM"].dropna().index[-1].date()), "total_return": {"close": float(last), "sma200": float(ref), "ratio": float(last / ref), "on_above": float(ref * 1.02), "off_below": float(ref * 0.98),
                                                                                  "state": "ON (UPRO)" if int(st_t.iloc[-1]) else "OFF (IEF)", "last_switches": last_switches(ma_signal(px["SPYSIM"].dropna(), 200, enter=0.02, exit=0.02).loc[a:])},
           "price_only": {"close": float(price.iloc[-1]), "sma200": float(pref), "ratio": float(price.iloc[-1] / pref), "on_above": float(pref * 1.02), "off_below": float(pref * 0.98),
                          "state": "ON (UPRO)" if int(st_p.iloc[-1]) else "OFF (IEF)", "last_switches": last_switches(sp)}}
    out = {"from": str(a.date()), "same_state_share": float((sp == tr).mean()), "switches_price": sw(sp), "switches_tr": sw(tr), "only_price": only_p, "only_tr": only_t, "current": cur}
    for tag, S in (("base", S_final),):
        n, p = S.curve("FINAL", tax=TAX), S.curve("SLICE_PRICE", tax=TAX)
        out[tag] = {"final_tr": head(n, S.cash), "final_price": head(p, S.cash), "cagr_delta": head(p, S.cash)["cagr"] - head(n, S.cash)["cagr"], "window": [str(S.idx[0].date()), str(S.idx[-1].date())]}
    if parity_final is not None:
        n, p = parity_final.curve("FINAL", tax=TAX), parity_final.curve("SLICE_PRICE", tax=TAX)
        out["parity"] = {"final_tr": head(n, parity_final.cash), "final_price": head(p, parity_final.cash), "cagr_delta": head(p, parity_final.cash)["cagr"] - head(n, parity_final.cash)["cagr"],
                         "window": [str(parity_final.idx[0].date()), str(parity_final.idx[-1].date())]}
    return out


# ---- the portfolio setup -------------------------------------------------------------------------------------

class PS(R15.FS):
    """Study portfolio/000's `FS` (the funds, the signal cache, the curve cache, the portfolios of its SPECS) with two more: the final portfolio without the slice and the one with the signal on the price."""

    def __init__(self, tag: str, funds: pd.DataFrame, px: pd.DataFrame):
        super().__init__(tag, funds, px)
        price = px["SPY.price"].dropna()
        self.price_state = ma_signal(price, 200, enter=0.02, exit=0.02).reindex(self.idx, method="ffill").fillna(0).astype(int)

    def sliced(self, start: str) -> "PS":
        f = self.funds.loc[pd.Timestamp(str(start)):]
        return PS(f"{self.tag}@{start}", f / f.iloc[0], self.px)

    def weights(self, name: str, lag: int = 1) -> pd.DataFrame:
        if name == "FINAL_NOSLICE":
            return C13.fixed_weights(self.idx, C15.scaled(R15.BASE_F, 100 / 80))
        if name == "SLICE_PRICE":
            return C13.sleeve_weights(self.price_state, R15.BASE_F, 0.20, "UPRO", "IEF", "asset", lag)
        return super().weights(name, lag)


def cut(funds: pd.DataFrame, end: str) -> pd.DataFrame:
    f = funds.loc[:pd.Timestamp(str(end))]
    return f / f.iloc[0]


def pbo_matrix(S: PS, names: list) -> np.ndarray:
    return np.column_stack([S.curve(n).pct_change().fillna(0.0).to_numpy() for n in names])


def portfolio_gates(S: PS) -> dict:
    """The gates of the final portfolio (absolute and against SPY) and of the slice's contribution (FINAL less the same legs without the slice), pre-tax, the PBO over the 15 portfolios."""
    names = list(VALIDATION["portfolio"]["pbo_configs"])
    mat = pbo_matrix(S, names)
    fin, nos, spy = S.curve("FINAL"), S.curve("FINAL_NOSLICE"), S.curve("SPY")
    out = {"pbo_configs": names,
           "final": gates_of(fin, lambda m: S.curve("FINAL", cost=COST * m), mat),
           "final_vs_spy": gates_of(C.diff_equity(fin, spy), lambda m: C.diff_equity(S.curve("FINAL", cost=COST * m), spy), mat),
           "contribution": gates_of(C.diff_equity(fin, nos), lambda m: C.diff_equity(S.curve("FINAL", cost=COST * m), S.curve("FINAL_NOSLICE", cost=COST * m)), mat)}
    return out


def slice_vs_noslice(S: PS) -> dict:
    a, b = S.curve("FINAL", tax=TAX), S.curve("FINAL_NOSLICE", tax=TAX)
    boot = R13.cagr_bootstrap(a, b, BOOT["cagr"]["paths"], BOOT["cagr"]["mean_block_months"], SEED)
    ha, hb = head(a, S.cash), head(b, S.cash)
    return {"p_cagr": boot["p_above"], "gap_median": boot["gap_median"], "final": ha, "no_slice": hb, "cagr_gap": ha["cagr"] - hb["cagr"], "mdd_gap": ha["max_drawdown"] - hb["max_drawdown"],
            "wealth_ratio": float(a.iloc[-1] / b.iloc[-1])}


def spa_light(S: PS) -> dict:
    """H12: the SPA of Hansen over the monthly returns after tax of the 14 variants relative to FINAL."""
    spec = META["spa_light"]
    pos = C13.month_end_positions(S.idx)
    monthly = lambda n: (lambda x: x[pos][1:] / x[pos][:-1] - 1)(S.curve(n, tax=TAX).to_numpy(float))  # noqa: E731
    base = monthly("FINAL")
    D = np.column_stack([monthly(v) - base for v in spec["variants"]])
    r = reality_check(D, resamples=spec["resamples"], block_mean=spec["mean_block_months"], seed=SEED)
    ann = {v: float(np.expm1(12 * np.log1p(D[:, i] + base).mean()) - np.expm1(12 * np.log1p(base).mean())) for i, v in enumerate(spec["variants"])}
    return {"N": r["N"], "T": r["T"], "rc_p": r["rc_p"], "spa_p": r["spa_p"], "best_variant": spec["variants"][r["k_best"]], "mean_monthly_diff": {v: float(D[:, i].mean()) for i, v in enumerate(spec["variants"])},
            "annual_cagr_diff": ann, "resamples": spec["resamples"]}


# ---- the anatomy ------------------------------------------------------------------------------------------

def dd_summary(dd: pd.DataFrame) -> dict:
    rows = [] if dd.empty else [{"peak": str(r.peak.date()), "trough": str(r.trough.date()), "depth": float(r.depth), "days_down": int(r.days_down), "switches": int(r.switches),
                                 "loss_on": float(r.loss_on), "loss_off": float(r.loss_off), "recovered": r.recovery is not None and not pd.isna(r.recovery)} for r in dd.itertuples()]
    return {"n": len(rows), "n_no_exit": sum(r["switches"] == 0 for r in rows), "share_no_exit": (sum(r["switches"] == 0 for r in rows) / len(rows)) if rows else None, "drawdowns": rows}


def anatomy_of(A: Alone, whipsaw_days: int, dd_min: float) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    gross, net = A.curve("IEF"), A.curve("IEF", tax=TAX)
    held = A.held()
    ep = C.episodes(gross, held, A.f["SPY"], A.f["UPRO"], A.f["IEF"], whipsaw_days)
    att = C.attribution(gross, net, ep, held)
    dd = C.drawdowns(gross, held, dd_min)
    att["window"] = [str(A.idx[0].date()), str(A.idx[-1].date())]
    return {"attribution": att, "drawdowns": dd_summary(dd), "episodes": {"n": int(len(ep)), "on_long_median_days": float(ep.loc[(ep.on == 1) & ~ep.whipsaw, "days"].median()),
                                                                          "best_on": float(ep.loc[ep.on == 1, "ret"].max()), "worst_on": float(ep.loc[ep.on == 1, "ret"].min())}}, ep, dd


def anatomy_block(px: pd.DataFrame, state_full: pd.Series, A_main: Alone, A_long: Alone) -> tuple[dict, dict]:
    a = META["anatomy"]
    out, frames = {}, {}
    A_oos = make_alone(px, state_full, "oos", str(WIN["anatomy"]["oos"][0]), str(WIN["anatomy"]["oos"][1]))
    for tag, A in (("main", A_main), ("long", A_long), ("oos", A_oos)):
        out[tag], frames[tag + "_ep"], frames[tag + "_dd"] = anatomy_of(A, a["whipsaw_sessions"], a["drawdown_min"])
    # the crises read one NAV from the first IEFSIM session: no state or cost depends on the start, only the first day's buy
    A62 = make_alone(px, state_full, "crises", str(WIN["anatomy"]["oos"][0]))
    cr = C.crises(A62.curve("IEF"), A62.held(), A62.f["SPY"], A62.f["UPRO"], {str(k): tuple(str(x) for x in v) for k, v in a["crises"].items()})
    out["crises"] = cr.to_dict("records")
    frames["crises"] = cr
    # the slice's give-up after tax: how much the 15% takes a year in the base window
    out["tax_drag_main"] = out["main"]["attribution"]["tax"]
    return out, frames


# ---- the diversifier (part B) ------------------------------------------------------------------------------

def slice_leg_weights(sid: str, idx: pd.DatetimeIndex, gold_on: pd.Series) -> pd.DataFrame:
    """The slice D1 to D4 alone at 100%: its own target weights."""
    if sid == "D1":
        return C13.fixed_weights(idx, {"MF": 1.0})
    if sid == "D2":
        return C13.fixed_weights(idx, {"GLD": 1.0})
    if sid == "D3":
        return pd.DataFrame({"GLD": gold_on.astype(float), "IEF": 1.0 - gold_on})
    return C13.fixed_weights(idx, {"MF": 0.5, "GLD": 0.5})


def diversifier_block(px: pd.DataFrame, state_full: pd.Series, start: str, end: str | None, tag: str) -> dict:
    """Part B on ruler S: the TAT beside a slice of cash, managed futures, gold, gold with trend or managed futures and gold, at four fixed weights and the inverse-volatility weight, after tax."""
    A = make_alone(px, state_full, tag, start, end, need=("SPY", "CASH", "UPRO", "IEF", "GLD"), mf=True)
    f, idx = A.f, A.idx
    on = A.state.shift(1, fill_value=0)
    gold = ma_signal(px["GLDSIM"].dropna(), 200, enter=0.02, exit=0.02).reindex(idx, method="ffill").fillna(0).astype(int)
    gold_on = gold.shift(1, fill_value=0)
    tat_pre = A.curve("IEF")
    slice_pre, slice_net = {}, {}
    for sid in SLICES:
        w = slice_leg_weights(sid, idx, gold_on)
        slice_pre[sid] = C13.portfolio_curve(w, f, COST, freq="M")
        slice_net[sid] = C13.portfolio_curve(w, f, COST, tax=TAX, freq="M")

    def run(sid: str, w_tat: pd.Series) -> pd.Series:
        return C13.portfolio_curve(C.diversifier_weights(on, sid, w_tat, gold_on), f, COST, tax=TAX, freq="M")

    nets: dict[str, pd.Series] = {"TAT_alone": run("D0", pd.Series(1.0, idx))}
    mean_w: dict[str, float] = {}
    for w in FIXED_W:
        nets[f"D0_{round(w * 100)}"] = run("D0", pd.Series(w, idx))
    for sid in SLICES:
        for w in FIXED_W:
            nets[f"{sid}_{round(w * 100)}"] = run(sid, pd.Series(w, idx))
        wi = C.iv_weight(tat_pre.pct_change().fillna(0.0), slice_pre[sid].pct_change().fillna(0.0), META["strategies"]["diversifier"]["weights"]["inverse_vol"]["window"])
        nets[f"{sid}_IV36"], mean_w[sid] = run(sid, wi), float(wi.mean())
    if len(nets) != 25:
        raise ValueError(f"part B must hold the 25 registered configurations, got {len(nets)}")
    ex = {k: C.monthly_excess(v, f.CASH) for k, v in nets.items()}
    ex_slice = {sid: C.monthly_excess(v, f.CASH) for sid, v in slice_net.items()}
    boot = BOOT["sharpe"]
    P = lambda a, b: C.sharpe_p(a, b, paths=boot["paths"], mean_block=boot["mean_block_months"], seed=SEED)  # noqa: E731
    rows = {}
    for k, v in nets.items():
        h = head(v, f.CASH)
        row = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "sharpe": C.sharpe_of(ex[k]), "worst_year": float(v.resample("YE").last().pct_change().min())}
        sid, _, w = k.partition("_")
        if sid in SLICES:
            fixed = w != "IV36"
            ctl = round(float(w)) if fixed else min((round(x * 100) for x in FIXED_W), key=lambda x: abs(x / 100 - mean_w[sid]))
            row.update({"slice": sid, "weight": None if not fixed else float(w) / 100, "mean_tat_weight": mean_w[sid] if not fixed else None, "cash_control": f"D0_{ctl}",
                        "p_vs_cash": P(ex[k], ex[f"D0_{ctl}"]), "p_vs_slice_alone": P(ex[k], ex_slice[sid]), "p_vs_tat": P(ex[k], ex["TAT_alone"])})
        rows[k] = row
    alone_rows = {sid: {"cagr": head(slice_net[sid], f.CASH)["cagr"], "max_drawdown": head(slice_net[sid], f.CASH)["max_drawdown"], "sharpe": C.sharpe_of(ex_slice[sid])} for sid in SLICES}
    combos = [r for r in rows.values() if "slice" in r]
    d4 = {k: r for k, r in rows.items() if r.get("slice") == "D4" and r["weight"] is not None}
    return {"window": [str(idx[0].date()), str(idx[-1].date())], "configs": rows, "slice_alone": alone_rows, "n_configs": len(rows), "tat_sharpe": rows["TAT_alone"]["sharpe"],
            "combo_sharpe_range": [min(r["sharpe"] for r in combos), max(r["sharpe"] for r in combos)], "d4_fixed_p": {k: r["p_vs_cash"] for k, r in d4.items()},
            "d4_iv_p": rows["D4_IV36"]["p_vs_cash"], "d4_iv_p_vs_slice": rows["D4_IV36"]["p_vs_slice_alone"], "best_by_sharpe": max(combos, key=lambda r: r["sharpe"]) | {"name": max((k for k, r in rows.items() if "slice" in r), key=lambda k: rows[k]["sharpe"])}}


# ---- robustness -----------------------------------------------------------------------------------------

def alone_row(A: Alone, e: str, **kw) -> dict:
    net = A.curve(e, tax=TAX, **{k: v for k, v in kw.items() if k != "tax"})
    return head(net, A.cash)


def robustness(A: Alone, S: PS, px: pd.DataFrame, state_full: pd.Series) -> dict:
    out = {"alone": {}, "final": {}}
    base_a, base_f = alone_row(A, "IEF"), head(S.curve("FINAL", tax=TAX), S.cash)
    out["alone"]["base"], out["final"]["base"] = base_a, base_f
    for m in META["costs"]["stress"]:
        out["alone"][f"cost_{m}x"] = head(A.curve("IEF", cost=COST * m, tax=TAX), A.cash)
        out["final"][f"cost_{m}x"] = head(S.curve("FINAL", cost=COST * m, tax=TAX), S.cash)
    out["alone"]["one_session_later"] = head(A.curve("IEF", tax=TAX, lag=2), A.cash)
    out["final"]["one_session_later"] = head(S.curve("FINAL", tax=TAX, lag=2), S.cash)
    out["alone"]["lag0_same_close"] = head(A.curve("IEF", tax=TAX, lag=0), A.cash)
    out["final"]["lag0_same_close"] = head(S.curve("FINAL", tax=TAX, lag=0), S.cash)
    out["alone"]["exits"] = {n: head(A.curve(e, tax=TAX), A.cash) for n, e in EXITS.items()}
    out["alone"]["exits"]["SPY"] = head(A.spy_curve(), A.cash)
    out["windows"] = {}
    for ruler, start in RULERS.items():
        W = make_alone(px, state_full, ruler, start, need=("SPY", "CASH", "UPRO", "IEF", "GLD"))
        out["windows"][ruler] = {"window": [str(W.idx[0].date()), str(W.idx[-1].date())], **{n: head(W.curve(e, tax=TAX), W.cash) for n, e in EXITS.items()}, "SPY": head(W.spy_curve(), W.cash),
                                 "switches_per_year": C13.switches_per_year(W.state)}
    out["entries"] = {}
    for start in WIN["entry_dates"]:
        a, s = A.sliced(str(start)), S.sliced(str(start))
        out["entries"][str(start)] = {"slice": head(a.curve("IEF", tax=TAX), a.cash), "final": head(s.curve("FINAL", tax=TAX), s.cash), "spy": head(s.curve("SPY"), s.cash)}
    out["sub_windows"] = {}
    for name, (a_, b_) in WIN["sub_windows"].items():
        a_, b_ = str(a_), None if b_ is None else str(b_)
        row = {}
        for tag, eq, cash in (("slice", A.curve("IEF", tax=TAX), A.cash), ("final", S.curve("FINAL", tax=TAX), S.cash), ("spy", A.spy_curve(), A.cash)):
            x = eq.loc[a_:b_]
            row[tag] = head(x / x.iloc[0], cash.loc[a_:b_])
        row["slice_over_spy"], row["final_over_spy"] = row["slice"]["cagr"] - row["spy"]["cagr"], row["final"]["cagr"] - row["spy"]["cagr"]
        out["sub_windows"][name] = row
    return out


def relative_block(A: Alone, S: PS) -> dict:
    out = {}
    for tag, eq, spy in (("SLICE_IEF", A.curve("IEF", tax=TAX), A.spy_curve()), ("FINAL", S.curve("FINAL", tax=TAX), S.curve("SPY"))):
        out[tag] = {"relative": relative_summary(relative_equity(eq, spy), warmup=BARS["warmup"]), "telltale": {str(h): telltale(windows(eq, spy, h, warmup=BARS["warmup"]), h) for h in (5, 10)}}
    return out


def slice_block(A: Alone) -> dict:
    out = {}
    for n, e in EXITS.items():
        net, pre = A.curve(e, tax=TAX), A.curve(e)
        out[n] = {"net": head(net, A.cash), "pre": head(pre, A.cash), "growth_10k": float(net.iloc[-1])}
    out["SPY"] = {"net": head(A.spy_curve(), A.cash)}
    out["UPRO"] = {"net": head(INITIAL * A.f["UPRO"] / A.f["UPRO"].iloc[0], A.cash)}
    out["switches_per_year"] = C13.switches_per_year(A.state)
    out["share_days_on_upro"] = float(A.held().mean())
    return out


# ---- the legacy's own numbers ---------------------------------------------------------------------------------

def pcell(cells: list, step: str, name: str, post, got, key: str) -> None:
    R13.cell(cells, step, name, post, got, TOL[key])


def parity_block(px: pd.DataFrame, state_full: pd.Series, funds: pd.DataFrame, integrity: dict, t0: float) -> dict:
    cells: list = []
    a, ds = LP["sfv_a"], integrity
    pcell(cells, "sfv A2-A3", "band against the independent loop: days of difference", a["A2"]["mismatch_days"], ds["band"]["mismatch_days"], "count")
    pcell(cells, "sfv A2-A3", "look-ahead cuts that pass (of 20)", a["A3"]["cuts_pass"], ds["band"]["cuts"]["passed"], "count")
    for k, key in (("SPY", "A4_SPY"), ("UPRO", "A4_UPRO"), ("IEF", "A4_IEF")):
        pcell(cells, "sfv A4", f"{k}: correlation of daily returns", a[key]["corr"], ds["data"][k]["corr"], "corr")
        pcell(cells, "sfv A4", f"{k}: annualised difference", a[key]["diff"], ds["data"][k]["cagr_diff"], "diff")
    ps = ds["price_signal"]
    pcell(cells, "sfv A5", "share of days in the same state", a["A5"]["same_state_share"], ps["same_state_share"], "share")
    pcell(cells, "sfv A5", "switches, signal on the price", a["A5"]["switches_price"], ps["switches_price"], "count")
    pcell(cells, "sfv A5", "switches, signal on total return", a["A5"]["switches_tr"], ps["switches_tr"], "count")
    Pf = PS("parity_sfv", cut(funds, PAR["sfv_m1"]["to"]), px)
    n, p = head(Pf.curve("FINAL", tax=TAX), Pf.cash), head(Pf.curve("SLICE_PRICE", tax=TAX), Pf.cash)
    pcell(cells, "sfv A5", "FINAL CAGR after tax, signal on the price", a["A5"]["portfolio_cagr_price"], p["cagr"], "cagr")
    pcell(cells, "sfv A5", "FINAL CAGR after tax, signal on total return", a["A5"]["portfolio_cagr_tr"], n["cagr"], "cagr")
    pcell(cells, "sfv A5", "difference of the two", a["A5"]["delta"], p["cagr"] - n["cagr"], "diff")
    pcell(cells, "sfv M1", "FINAL CAGR after tax", a["M1"]["cagr"], n["cagr"], "cagr")
    pcell(cells, "sfv M1", "FINAL max drawdown", a["M1"]["max_drawdown"], n["max_drawdown"], "max_drawdown")
    tick("parity sfv", t0)
    # tat-anatomy: the slice's frames cut at the legacy's end (2026-11-20)
    end = str(PAR["anatomy"]["to"])
    an = {}
    for tag, start in (("main", str(PAR["anatomy"]["from"])), ("long", str(WIN["long"]["from"]))):
        A = make_alone(px, state_full, f"par_{tag}", start, end)
        an[tag], _, dd = anatomy_of(A, META["anatomy"]["whipsaw_sessions"], META["anatomy"]["drawdown_min"])
        att, leg = an[tag]["attribution"], LP["anatomy"][tag]
        for k, key in (("total_gross", "log_return"), ("on_trend", "log_return"), ("on_whipsaw", "log_return"), ("off", "log_return"), ("tax", "log_return"), ("n_on", "count"), ("n_off", "count"),
                       ("n_whipsaw", "count"), ("giveback_median", "share"), ("missed_rebound_median_spy", "share"), ("time_on", "share")):
            pcell(cells, f"tat-anatomy {tag}", k, leg[False if k == "off" else k], att[k], key)     # YAML 1.1 reads the unquoted key `off` of meta.yaml as False
        if tag == "long":
            d = an[tag]["drawdowns"]
            pcell(cells, "tat-anatomy long", "drawdowns of 20% or more", LP["anatomy"]["drawdowns_ge20_long"]["n"], d["n"], "count")
            pcell(cells, "tat-anatomy long", "of them with no change of state", LP["anatomy"]["drawdowns_ge20_long"]["n_no_exit"], d["n_no_exit"], "count")
    tick("parity anatomy", t0)
    ag = LP["absgates"]
    A = make_alone(px, state_full, "par_abs", str(PAR["absgates"]["from"]), str(PAR["absgates"]["to"]), need=("SPY", "CASH", "UPRO", "IEF", "GLD"))
    for n_, e in EXITS.items():
        h = head(A.curve(e, tax=TAX), A.cash)
        leg = ag["ROT_" + n_.split("_")[1]]
        pcell(cells, "rotation-absolute-gates S2", f"{n_}: CAGR after tax", leg["cagr"], h["cagr"], "cagr")
        pcell(cells, "rotation-absolute-gates S2", f"{n_}: max drawdown", leg["max_drawdown"], h["max_drawdown"], "max_drawdown")
        pcell(cells, "rotation-absolute-gates S2", f"{n_}: Sharpe", leg["sharpe"], h["sharpe_post"], "sharpe")
    hs = head(A.spy_curve(), A.cash)
    pcell(cells, "rotation-absolute-gates S2", "SPY: CAGR", ag["SPY"]["cagr"], hs["cagr"], "cagr")
    pcell(cells, "rotation-absolute-gates S2", "SPY: max drawdown", ag["SPY"]["max_drawdown"], hs["max_drawdown"], "max_drawdown")
    g = alone_gates(A, TAX)
    for n_ in EXITS:
        leg = n_.replace("SLICE_", "ROT_")
        pcell(cells, "rotation-absolute-gates S2", f"{n_}: gates passed, absolute (of 7)", ag["gates_A"][leg], g["absolute"][n_]["all_passed"], "gates_passed")
        pcell(cells, "rotation-absolute-gates S2", f"{n_}: gates passed, against SPY (of 7)", ag["gates_B"][leg], g["against_spy"][n_]["all_passed"], "gates_passed")
    tick("parity absgates", t0)
    dv = LP["diversifier"]
    S86 = make_alone(px, state_full, "par_86", "1986-01-02", str(PAR["absgates"]["to"]))
    pcell(cells, "tat-sma200-diversifier A", "slice alone 1986 to 2026-09 CAGR after tax", dv["sleeve_1986_2026_09_cagr"], head(S86.curve("IEF", tax=TAX), S86.cash)["cagr"], "cagr")
    Pd = make_alone(px, state_full, "par_div", str(PAR["diversifier"]["from"]), str(PAR["diversifier"]["to"]))
    h = head(Pd.curve("IEF"), Pd.cash)
    pcell(cells, "tat-sma200-diversifier A", "slice alone, gross: CAGR", dv["modes_sleeve_2000_2026_11"]["gross"]["cagr"], h["cagr"], "cagr")
    pcell(cells, "tat-sma200-diversifier A", "slice alone, gross: max drawdown", dv["modes_sleeve_2000_2026_11"]["gross"]["max_drawdown"], h["max_drawdown"], "max_drawdown")
    pcell(cells, "tat-sma200-diversifier A", "slice alone, gross: Sharpe", dv["modes_sleeve_2000_2026_11"]["gross"]["sharpe"], h["sharpe_post"], "sharpe")
    h = head(Pd.curve("IEF", tax=TAX), Pd.cash)
    pcell(cells, "tat-sma200-diversifier A", "slice alone, old tax mode: CAGR", dv["modes_sleeve_2000_2026_11"]["old"]["cagr"], h["cagr"], "cagr")
    pcell(cells, "tat-sma200-diversifier A", "slice alone, old tax mode: max drawdown", dv["modes_sleeve_2000_2026_11"]["old"]["max_drawdown"], h["max_drawdown"], "max_drawdown")
    pcell(cells, "tat-sma200-diversifier A", "slice alone, old tax mode: Sharpe", dv["modes_sleeve_2000_2026_11"]["old"]["sharpe"], h["sharpe_post"], "sharpe")
    al = integrity["alignment"]["lags"]
    for lag, leg in (("lag0", "s+1"), ("lag1", "s+2"), ("lag2", "s+3")):
        got = al[lag]["first_new_asset_offset"]
        pcell(cells, "tat-sma200-diversifier A", f"first session on the new asset, {lag} (legacy {leg})", int(leg[2:]), got, "count")
    tick("parity diversifier A", t0)
    return {"n": len(cells), "within": sum(c["within"] is True for c in cells), "outside": sum(c["within"] is False for c in cells), "cells": cells, "anatomy_parity": an,
            "gates_parity": {n: {"absolute": g["absolute"][n]["all_passed"], "against_spy": g["against_spy"][n]["all_passed"], "required_absolute": g["absolute"][n]["required_passed"],
                                 "required_against_spy": g["against_spy"][n]["required_passed"]} for n in EXITS}, "windows": {k: [PAR[k]["from"].__str__(), PAR[k]["to"].__str__()] for k in PAR}}


def parity_diversifier(cells: list, div_par: dict) -> None:
    pb = LP["diversifier"]["part_b"]
    pcell(cells, "tat-sma200-diversifier B", "TAT alone: Sharpe (ruler S, main window)", pb["tat_sharpe"], div_par["tat_sharpe"], "sharpe")
    pcell(cells, "tat-sma200-diversifier B", "combinations: lowest Sharpe", pb["combined_sharpe_range"][0], div_par["combo_sharpe_range"][0], "sharpe")
    pcell(cells, "tat-sma200-diversifier B", "combinations: highest Sharpe", pb["combined_sharpe_range"][1], div_par["combo_sharpe_range"][1], "sharpe")
    ps = list(div_par["d4_fixed_p"].values())
    pcell(cells, "tat-sma200-diversifier B", "P over cash at the same weight, managed futures and gold, fixed weights: lowest", pb["p_fixed_md_gold"][0], min(ps), "p")
    pcell(cells, "tat-sma200-diversifier B", "P over cash at the same weight, managed futures and gold, fixed weights: highest", pb["p_fixed_md_gold"][1], max(ps), "p")
    pcell(cells, "tat-sma200-diversifier B", "P over cash, inverse volatility, managed futures and gold", pb["p_iv36"], div_par["d4_iv_p"], "p")
    pcell(cells, "tat-sma200-diversifier B", "P over the slice alone, inverse volatility, managed futures and gold", pb["p_vs_md_gold_alone"], div_par["d4_iv_p_vs_slice"], "p")


# ---- the cited numbers and the integrity identities ---------------------------------------------------------

def cited_block() -> dict:
    return {k: {kk: C15.cited(v["study"], key) for kk, key in v["keys"].items()} for k, v in META["cited"].items() if v["keys"]}


def identities(S: PS, A62: Alone) -> dict:
    spec = META["integrity"]
    fin = head(S.curve("FINAL", tax=TAX), S.cash)
    got = {"FINAL_cagr": fin["cagr"], "FINAL_mdd": fin["max_drawdown"], "SPY_cagr": head(S.curve("SPY"), S.cash)["cagr"], "SLICE_IEF_cagr_1962": head(A62.curve("IEF"), A62.cash)["cagr"]}
    want = {"FINAL_cagr": C15.cited(spec["FINAL_is_015"]["study"], spec["FINAL_is_015"]["cagr_key"]), "FINAL_mdd": C15.cited(spec["FINAL_is_015"]["study"], spec["FINAL_is_015"]["mdd_key"]),
            "SPY_cagr": C15.cited(spec["SPY_is_015"]["study"], spec["SPY_is_015"]["cagr_key"]), "SLICE_IEF_cagr_1962": C15.cited(spec["SLICE_IEF_is_013"]["study"], spec["SLICE_IEF_is_013"]["cagr_key"])}
    return {"vs_cited": {k: {"this": got[k], "cited": want[k]["value"], "source": want[k]["source"], "abs_diff": abs(got[k] - want[k]["value"])} for k in got},
            "tolerance": BARS["tolerance_identity"], "window_1962": [str(A62.idx[0].date()), str(A62.idx[-1].date())]}


# ---- hypotheses ---------------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    b, h = BARS, {}
    ig = s["integrity"]
    h["H1"] = {"pass": bool(ig["band"]["mismatch_days"] <= b["h1"]["mismatch_days_max"] and ig["band"]["cuts"]["passed"] >= b["h1"]["cuts_pass_min"]), "mismatch_days": ig["band"]["mismatch_days"],
               "days": ig["band"]["days"], "cuts_passed": ig["band"]["cuts"]["passed"]}
    al = ig["alignment"]
    want = b["h2"]["first_new_asset_day"]
    lags_ok = all(al["lags"][f"lag{k}"]["first_new_asset_offset"] == v and al["lags"][f"lag{k}"]["max_residual"] < b["h2"]["residual_max"] for k, v in want.items())
    h["H2"] = {"pass": bool(lags_ok and al["cost"]["max_abs_dev"] <= b["h2"]["cost_identity_tol"] and al["tax"]["abs_diff"] <= b["h2"]["tax_identity_tol"] and al["tax"]["payments"] == 1),
               "lags_ok": bool(lags_ok), "cost_max_abs_dev": al["cost"]["max_abs_dev"], "tax_abs_diff": al["tax"]["abs_diff"]}
    d = ig["data"]
    h["H3"] = {"pass": bool(d["SPY"]["passes"] and d["UPRO"]["passes"] and not d["IEF"]["passes"] and d["IEF_2004"]["passes"]), "spy": d["SPY"]["passes"], "upro": d["UPRO"]["passes"], "ief_full_passes": d["IEF"]["passes"],
               "ief_2004_passes": d["IEF_2004"]["passes"], "ief_corr": d["IEF"]["corr"], "ief_2004_corr": d["IEF_2004"]["corr"]}
    ps = ig["price_signal"]
    h["H4"] = {"pass": bool(ps["switches_price"] > ps["switches_tr"] and ps["base"]["cagr_delta"] <= -b["h4"]["cagr_cost_min"]), "switches_price": ps["switches_price"], "switches_tr": ps["switches_tr"], "cagr_delta": ps["base"]["cagr_delta"]}
    a = s["anatomy"]["main"]["attribution"]
    b5 = b["h5"]
    h["H5"] = {"pass": bool(a["on_trend"] >= b5["on_trend_min"] and a["on_whipsaw"] <= b5["whipsaw_max"] and a["off"] > b5["off_min"] and a["tax"] < b5["tax_max"]
                            and b5["time_on_range"][0] <= a["time_on"] <= b5["time_on_range"][1]), "on_trend": a["on_trend"], "on_whipsaw": a["on_whipsaw"], "off": a["off"], "tax": a["tax"], "time_on": a["time_on"]}
    dd = s["anatomy"]["long"]["drawdowns"]
    h["H6"] = {"pass": bool(dd["n"] > 0 and dd["share_no_exit"] >= b["h6"]["share_no_exit_min"]), "n": dd["n"], "n_no_exit": dd["n_no_exit"], "share_no_exit": dd["share_no_exit"]}
    cr = {c["crisis"]: c for c in s["anatomy"]["crises"]}
    slow, fast = b["h7"]["slow"], b["h7"]["fast"]
    h["H7"] = {"pass": bool(all(cr[k]["slice_minus_upro"] >= b["h7"]["diff_min_slow"] for k in slow) and all(cr[k]["slice_minus_upro"] < b["h7"]["diff_max_fast"] for k in fast)),
               "slow": {k: cr[k]["slice_minus_upro"] for k in slow}, "fast": {k: cr[k]["slice_minus_upro"] for k in fast}}
    g = s["gates"]["alone"]["S2"]["absolute"]["SLICE_IEF"]
    h["H8"] = {"pass": bool(g["required_passed"] == b["h8"]["required_passed"] and not g["required"][b["h8"]["failing"]]), "required_passed": g["required_passed"], "required": g["required"], "all_passed": g["all_passed"]}
    gb = s["gates"]["alone"]["S2"]["against_spy"]
    h["H9"] = {"pass": bool(all(x["required_passed"] <= b["h9"]["required_passed_max"] for x in gb.values())), "required_passed": {k: x["required_passed"] for k, x in gb.items()}}
    gc, sl = s["gates"]["portfolio"]["contribution"], s["slice_vs_noslice"]
    h["H10"] = {"pass": bool(gc["required_passed"] <= b["h10"]["required_passed_max"] and sl["p_cagr"] < b["h10"]["p_max"]), "required_passed": gc["required_passed"], "p_cagr": sl["p_cagr"], "cagr_gap": sl["cagr_gap"]}
    dv = s["diversifier"]["main"]
    h["H11"] = {"pass": bool(max(dv["d4_fixed_p"].values()) >= b["h11"]["p_min"]), "d4_fixed_p": dv["d4_fixed_p"], "tat_sharpe": dv["tat_sharpe"]}
    h["H12"] = {"pass": bool(s["spa_light"]["spa_p"] >= b["h12"]["spa_p_min"]), "spa_p": s["spa_light"]["spa_p"], "rc_p": s["spa_light"]["rc_p"], "best_variant": s["spa_light"]["best_variant"]}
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
    t0 = tick("funds ready", t0)
    A = make_alone(px, state_full, "S2", RULERS["S2"], need=("SPY", "CASH", "UPRO", "IEF", "GLD"))
    A_long = make_alone(px, state_full, "S1", RULERS["S1"], need=("SPY", "CASH", "UPRO", "IEF", "GLD"))
    S = PS("base", funds, px)
    A62 = make_alone(px, state_full, "from1962", "1962-01-02")
    Pf = PS("parity_sfv", cut(funds, PAR["sfv_m1"]["to"]), px)
    integrity = {"band": band_check(px), "alignment": alignment_check(A), "data": data_check(px), "price_signal": price_signal(px, S, Pf), "identities": identities(S, A62)}
    t0 = tick("integrity", t0)
    anatomy, frames = anatomy_block(px, state_full, A, A_long)
    t0 = tick("anatomy", t0)
    sl = slice_block(A)
    alone_by_ruler = {}
    for ruler, start in RULERS.items():
        W = A if ruler == "S2" else A_long if ruler == "S1" else make_alone(px, state_full, "L", start, need=("SPY", "CASH", "UPRO", "IEF", "GLD"))
        alone_by_ruler[ruler] = alone_gates(W, 0.0)
        t0 = tick(f"gates alone {ruler}", t0)
    alone_by_ruler["S2_after_tax"] = alone_gates(A, TAX)
    pg = portfolio_gates(S)
    t0 = tick("gates portfolio", t0)
    vs = slice_vs_noslice(S)
    spa = spa_light(S)
    t0 = tick("spa", t0)
    div = {"main": diversifier_block(px, state_full, RULERS["S2"], None, "div_main"), "long": diversifier_block(px, state_full, RULERS["S1"], None, "div_long")}
    div_par = diversifier_block(px, state_full, str(PAR["diversifier"]["from"]), str(PAR["diversifier"]["to"]), "div_par")
    t0 = tick("diversifier", t0)
    rob = robustness(A, S, px, state_full)
    rel = relative_block(A, S)
    t0 = tick("robustness", t0)
    par = parity_block(px, state_full, funds, integrity, t0)
    parity_diversifier(par["cells"], div_par)
    par["n"], par["within"], par["outside"] = len(par["cells"]), sum(c["within"] is True for c in par["cells"]), sum(c["within"] is False for c in par["cells"])
    par["diversifier_parity_window"] = {"window": div_par["window"], "tat_sharpe": div_par["tat_sharpe"], "combo_sharpe_range": div_par["combo_sharpe_range"], "d4_fixed_p": div_par["d4_fixed_p"],
                                        "d4_iv_p": div_par["d4_iv_p"], "d4_iv_p_vs_slice": div_par["d4_iv_p_vs_slice"]}
    t0 = tick("parity", t0)
    cited = cited_block()
    summary = {"window": [str(A.idx[0].date()), str(A.idx[-1].date())], "data": {"sessions": int(len(A.idx)), "long_sessions": int(len(A_long.idx)), "er_pre": info["er_pre"], "spmo_fit": info["spmo_fit"]},
               "trials": {"registered": META["n_trials"], "counted": 5 + int(div["main"]["n_configs"]), "family": META["n_trials_family"], "ledger_family": int(FAMILY_N)},
               "integrity": integrity, "anatomy": anatomy, "slice": sl, "gates": {"alone": alone_by_ruler, "portfolio": pg}, "slice_vs_noslice": vs, "spa_light": spa, "diversifier": div, "robustness": rob,
               "relative": rel, "parity": par, "cited": cited}
    summary["hypotheses"] = hypotheses(summary)
    summary["verdicts"] = verdicts(summary)
    tick("done", t0)
    return summary, {"A": A, "S": S, "frames": frames}


# ---- tables ----------------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%"


def tb(rows: list, cols: list) -> str:
    return markdown_table(rows, cols)


def yn(v) -> str:
    return "pass" if v else "fail"


def t_integrity(s: dict) -> str:
    ig, h = s["integrity"], s["hypotheses"]
    al = ig["alignment"]
    rows = [{"check": "band against the independent loop", "result": f"{ig['band']['mismatch_days']} days of difference in {ig['band']['days']:,} sessions since {ig['band']['first']}", "legacy": "0 of 35,468"},
            {"check": "look-ahead cuts", "result": f"{ig['band']['cuts']['passed']} of {ig['band']['cuts']['n']}", "legacy": "20 of 20"}]
    for lag, r in al["lags"].items():
        rows.append({"check": f"alignment at {lag}, first signal change after 1999-12-31 ({al['signal_day']}, to {al['switch_to']})", "result": f"new asset from s+{r['first_new_asset_offset']}, residual {r['max_residual']:.1e}", "legacy": "s+1, s+2, s+3"})
    rows.append({"check": "cost on a full-switch day (all switch days)", "result": f"largest gap to c x (sold + bought) {al['cost']['max_abs_dev']:.1e} over {al['cost']['switch_days']} switches", "legacy": "—"})
    rows.append({"check": "tax in the synthetic case", "result": f"paid {al['tax']['tax_paid']:.4f}, 15% of the gain {al['tax']['tax_expected']:.4f}, gap {al['tax']['abs_diff']:.1e}", "legacy": "—"})
    return tb(rows, ["check", "result", "legacy"]) + f"\n\nH1 {yn(h['H1']['pass'])}, H2 {yn(h['H2']['pass'])}"


def t_data(s: dict) -> str:
    rows = [{"series": k, "from": v["from"], "sessions": v["n"], "daily correlation": f"{v['corr']:.6f}", "annualised difference (sim - real)": f"{v['cagr_diff'] * 100:+.3f} pp", "passes": yn(v["passes"])}
            for k, v in s["integrity"]["data"].items()]
    return tb(rows, ["series", "from", "sessions", "daily correlation", "annualised difference (sim - real)", "passes"])


def t_price(s: dict) -> str:
    p = s["integrity"]["price_signal"]
    rows = [{"measure": "days in the same state", "value": pc(p["same_state_share"], 1)},
            {"measure": "switches, signal on the price / on total return", "value": f"{p['switches_price']} / {p['switches_tr']}"},
            {"measure": "FINAL CAGR after tax, total return / price", "value": f"{pc(p['base']['final_tr']['cagr'], 2)} / {pc(p['base']['final_price']['cagr'], 2)}"},
            {"measure": "difference", "value": f"{p['base']['cagr_delta'] * 100:+.2f} pp"}]
    cur = p["current"]
    for k, lab in (("total_return", "total return"), ("price_only", "price only")):
        c = cur[k]
        up, down = c["on_above"] / c["close"] - 1, c["off_below"] / c["close"] - 1       # the two series are index levels, so only the distances to the band mean something
        rows.append({"measure": f"state at {cur['date']}, {lab}", "value": f"{c['state']}: close / SMA200 = {c['ratio']:.4f}; on above +2% ({up * 100:+.2f}% from the close), off at or below -2% ({down * 100:+.2f}% from the close)"})
    return tb(rows, ["measure", "value"])


def t_switches(s: dict) -> str:
    cur = s["integrity"]["price_signal"]["current"]
    rows = [{"#": i + 1, "total return": f"{a['date']} to {a['to']}", "price only": f"{b['date']} to {b['to']}"} for i, (a, b) in enumerate(zip(cur["total_return"]["last_switches"], cur["price_only"]["last_switches"]))]
    return tb(rows, ["#", "total return", "price only"])


def t_anatomy(s: dict) -> str:
    rows = []
    for tag, lab in (("main", "2000-2026"), ("long", "1988-2026"), ("oos", "1962-1999")):
        a = s["anatomy"][tag]["attribution"]
        rows.append({"window": f"{lab} ({a['window'][0]} to {a['window'][1]})", "gross log-return a year": pc(a["total_gross"], 1), "long on episodes": pc(a["on_trend"], 1), "whipsaws": pc(a["on_whipsaw"], 1),
                     "time off (IEF)": pc(a["off"], 1), "tax": pc(a["tax"], 1), "on / off episodes": f"{a['n_on']} / {a['n_off']}", "whipsaws (count)": a["n_whipsaw"], "median give-back": pc(a["giveback_median"], 0),
                     "share of days on UPRO": pc(a["time_on"], 1)})
    return tb(rows, ["window", "gross log-return a year", "long on episodes", "whipsaws", "time off (IEF)", "tax", "on / off episodes", "whipsaws (count)", "median give-back", "share of days on UPRO"])


def t_drawdowns(s: dict) -> str:
    rows = []
    for tag, lab in (("main", "2000-2026"), ("long", "1988-2026"), ("oos", "1962-1999")):
        d = s["anatomy"][tag]["drawdowns"]
        rows.append({"window": lab, "drawdowns of 20% or more": d["n"], "with no change of state": d["n_no_exit"], "share": pc(d["share_no_exit"], 0)})
    out = tb(rows, ["window", "drawdowns of 20% or more", "with no change of state", "share"])
    d = s["anatomy"]["long"]["drawdowns"]["drawdowns"]
    r2 = [{"peak": x["peak"], "trough": x["trough"], "depth": pc(x["depth"], 1), "sessions down": x["days_down"], "changes of state": x["switches"]} for x in d]
    return out + "\n\n" + tb(r2, ["peak", "trough", "depth", "sessions down", "changes of state"])


def t_crises(s: dict) -> str:
    rows = [{"window": c["crisis"], "dates": f"{c['start']} to {c['end']}", "slice": pc(c["slice"], 1), "SPY": pc(c["spy"], 1), "UPRO held": pc(c["upro"], 1), "slice - UPRO": f"{c['slice_minus_upro'] * 100:+.1f} pp",
             "on at the start": "yes" if c["on_at_start"] else "no", "share of days on": pc(c["share_on"], 0), "first exit": c["first_exit"] or "none", "SPY at the exit": pc(c["spy_at_exit"], 1)} for c in s["anatomy"]["crises"]]
    return tb(rows, ["window", "dates", "slice", "SPY", "UPRO held", "slice - UPRO", "on at the start", "share of days on", "first exit", "SPY at the exit"])


def t_slice(s: dict) -> str:
    sl = s["slice"]
    rows = []
    for n in (*EXITS, "SPY", "UPRO"):
        r = sl[n]["net"]
        rows.append({"series": LABEL.get(n, n), "CAGR before tax": pc(sl[n]["pre"]["cagr"], 2) if "pre" in sl[n] else "—", "CAGR after tax": pc(r["cagr"], 2), "max drawdown": pc(r["max_drawdown"]), "Sharpe": f"{r['sharpe_post']:.2f}",
                     "growth of $10,000": f"{sl[n].get('growth_10k', float('nan')):,.0f}" if "growth_10k" in sl[n] else "—"})
    return tb(rows, ["series", "CAGR before tax", "CAGR after tax", "max drawdown", "Sharpe", "growth of $10,000"]) + f"\n\nSPY and UPRO held are buy-and-hold with no tax. Switches a year {sl['switches_per_year']:.2f}; share of days on UPRO {pc(sl['share_days_on_upro'], 1)}"


def t_gates(s: dict) -> str:
    cols = ["ruler", "base", "series", *REQUIRED, "required passed", "monitoring 12m / 3m", "all 7", "DSR p at n = 3 / 30"]
    rows = []
    for ruler, d in s["gates"]["alone"].items():
        for base, lab in (("absolute", "absolute"), ("against_spy", "against SPY")):
            for n, g in d[base].items():
                rows.append({"ruler": ruler, "base": lab, "series": n, **{k: yn(g["passes"][k]) for k in REQUIRED}, "required passed": f"{g['required_passed']} of 5",
                             "monitoring 12m / 3m": f"{yn(g['passes'].get('oos_block'))} / {yn(g['passes'].get('forward_stress'))}", "all 7": f"{g['all_passed']} of 7", "DSR p at n = 3 / 30": f"{g['dsr_p_at_n']['3']:.3f} / {g['dsr_p_at_n']['30']:.3f}"})
    return tb(rows, cols)


def t_gates_portfolio(s: dict) -> str:
    cols = ["series", *REQUIRED, "required passed", "all 7", "PBO", "bootstrap Sharpe low", "walk-forward positive windows"]
    rows = []
    for n, lab in (("final", "FINAL"), ("final_vs_spy", "FINAL against SPY"), ("contribution", "FINAL - the same legs without the slice")):
        g = s["gates"]["portfolio"][n]
        d = g["detail"]
        rows.append({"series": lab, **{k: yn(g["passes"][k]) for k in REQUIRED}, "required passed": f"{g['required_passed']} of 5", "all 7": f"{g['all_passed']} of 7", "PBO": f"{d['pbo']['pbo']:.3f}",
                     "bootstrap Sharpe low": f"{d['bootstrap']['ci_low']:.2f}", "walk-forward positive windows": f"{d['walk_forward']['positive_windows']} of {d['walk_forward']['n_windows']}"})
    sl = s["slice_vs_noslice"]
    extra = tb([{"measure": "CAGR after tax", "with the slice": pc(sl["final"]["cagr"], 2), "without": pc(sl["no_slice"]["cagr"], 2), "gap": f"{sl['cagr_gap'] * 100:+.2f} pp"},
                {"measure": "maximum drawdown", "with the slice": pc(sl["final"]["max_drawdown"]), "without": pc(sl["no_slice"]["max_drawdown"]), "gap": f"{sl['mdd_gap'] * 100:+.1f} pp"},
                {"measure": "P(CAGR with the slice above without)", "with the slice": f"{sl['p_cagr']:.3f}", "without": "—", "gap": "bar < 0.95"}], ["measure", "with the slice", "without", "gap"])
    return tb(rows, cols) + "\n\n" + extra


def t_div(s: dict) -> str:
    out = []
    for tag in ("main", "long"):
        d = s["diversifier"][tag]
        rows = []
        for k, r in d["configs"].items():
            rows.append({"configuration": k, "CAGR after tax": pc(r["cagr"], 2), "max drawdown": pc(r["max_drawdown"]), "Sharpe": f"{r['sharpe']:.3f}", "P over cash at the same weight": f"{r['p_vs_cash']:.3f}" if "p_vs_cash" in r else "—",
                         "P over the sub-slice alone": f"{r['p_vs_slice_alone']:.3f}" if "p_vs_slice_alone" in r else "—",
                         "P over the TAT alone": f"{r['p_vs_tat']:.3f}" if "p_vs_tat" in r else "—"})
        out.append(f"<!-- window {tag}: {d['window'][0]} to {d['window'][1]} -->\n" + tb(rows, ["configuration", "CAGR after tax", "max drawdown", "Sharpe", "P over cash at the same weight", "P over the sub-slice alone", "P over the TAT alone"]))
    return "\n\n".join(out)


def t_spa(s: dict) -> str:
    sp = s["spa_light"]
    rows = [{"variant": LABEL.get(v, R15.LABEL.get(v, v)), "mean monthly return gap to FINAL": f"{x * 100:+.3f} pp", "CAGR gap": f"{sp['annual_cagr_diff'][v] * 100:+.2f} pp"} for v, x in sp["mean_monthly_diff"].items()]
    return tb(rows, ["variant", "mean monthly return gap to FINAL", "CAGR gap"]) + f"\n\nReality Check p {sp['rc_p']:.3f}, SPA p {sp['spa_p']:.3f}, best variant {sp['best_variant']} ({sp['N']} variants, {sp['T']} months, {sp['resamples']:,} resamples)"


def t_robust(s: dict) -> str:
    r = s["robustness"]
    rows = []
    for tag in ("base", "cost_2x", "cost_3x", "one_session_later", "lag0_same_close"):
        a, f = r["alone"][tag], r["final"][tag]
        rows.append({"scenario": tag, "slice CAGR": pc(a["cagr"], 2), "slice max drawdown": pc(a["max_drawdown"]), "FINAL CAGR": pc(f["cagr"], 2), "FINAL max drawdown": pc(f["max_drawdown"])})
    return tb(rows, ["scenario", "slice CAGR", "slice max drawdown", "FINAL CAGR", "FINAL max drawdown"])


def t_windows(s: dict) -> str:
    rows = []
    for ruler, w in s["robustness"]["windows"].items():
        rows.append({"ruler": ruler, "window": f"{w['window'][0]} to {w['window'][1]}", **{n: pc(w[n]["cagr"], 2) for n in (*EXITS, "SPY")}, "switches a year": f"{w['switches_per_year']:.2f}"})
    cols = ["ruler", "window", *EXITS, "SPY", "switches a year"]
    rows2 = [{"window": k, "slice": pc(v["slice"]["cagr"], 2), "FINAL": pc(v["final"]["cagr"], 2), "SPY": pc(v["spy"]["cagr"], 2), "slice - SPY": f"{v['slice_over_spy'] * 100:+.2f} pp", "FINAL - SPY": f"{v['final_over_spy'] * 100:+.2f} pp"}
             for k, v in s["robustness"]["sub_windows"].items()]
    rows3 = [{"entry": k, "slice": pc(v["slice"]["cagr"], 2), "FINAL": pc(v["final"]["cagr"], 2), "SPY": pc(v["spy"]["cagr"], 2)} for k, v in s["robustness"]["entries"].items()]
    return (tb(rows, cols) + "\n\n" + tb(rows2, ["window", "slice", "FINAL", "SPY", "slice - SPY", "FINAL - SPY"]) + "\n\n" + tb(rows3, ["entry", "slice", "FINAL", "SPY"]))


def t_parity(s: dict) -> str:
    rows = [{"step": c["step"], "cell": c["cell"], "legacy": f"{c['post']:.4f}", "rebuilt": "—" if c["rebuilt"] is None else f"{c['rebuilt']:.4f}", "tolerance": f"{c['tolerance']:.4f}", "within": "yes" if c["within"] else "no"}
            for c in s["parity"]["cells"]]
    return tb(rows, ["step", "cell", "legacy", "rebuilt", "tolerance", "within"])


def t_cited(s: dict) -> str:
    rows = [{"study": k, "key": kk, "value": f"{v['value']:.4f}" if isinstance(v["value"], (int, float)) else str(v["value"]), "source": v["source"]} for k, d in s["cited"].items() for kk, v in d.items()]
    return tb(rows, ["study", "key", "value", "source"])


def t_identities(s: dict) -> str:
    g = s["integrity"]["identities"]
    rows = [{"identity": k, "this study": f"{v['this']:.6f}", "cited": f"{v['cited']:.6f}", "abs diff": f"{v['abs_diff']:.2e}"} for k, v in g["vs_cited"].items()]
    return tb(rows, ["identity", "this study", "cited", "abs diff"])


def _m(v) -> str:
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float):
        return f"{v:.3e}" if v != 0 and abs(v) < 1e-3 else f"{v:.3f}"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k} {_m(x)}" for k, x in v.items()) + "}"
    return str(v)


def t_hyp(s: dict) -> str:
    rows = [{"H": k, "passes": "yes" if v["pass"] else "no", "measured": ", ".join(f"{kk} {_m(vv)}" for kk, vv in v.items() if kk != "pass")} for k, v in s["hypotheses"].items()]
    return tb(rows, ["H", "passes", "measured"])


TABLES = (t_integrity, t_data, t_price, t_switches, t_anatomy, t_drawdowns, t_crises, t_slice, t_gates, t_gates_portfolio, t_div, t_spa, t_robust, t_windows, t_parity, t_cited, t_identities, t_hyp)


# ---- figures ---------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    import plotly.graph_objects as go
    from oq_tools.report import charts

    A, S, fr = extra["A"], extra["S"], extra["frames"]
    # fig01: growth of the slice, SPY and UPRO held (log), with the sessions in IEF shaded (lightness is the second channel: shaded = IEF, plain = UPRO)
    eq = pd.DataFrame({LABEL["SLICE_IEF"]: A.curve("IEF", tax=TAX), "UPRO held": INITIAL * A.f["UPRO"] / A.f["UPRO"].iloc[0], "SPY": A.spy_curve()})
    fig = charts.line(eq, title="Growth of $10,000 after the 15% tax, 2000-2026", log=True, benchmark="SPY", dashes=True, y_title="growth (log)", x_title="date",
                      subtitle="Grey bands: the slice is in IEF; no band: it is in UPRO. " + SUB)
    held = A.held()
    grp = (held != held.shift()).cumsum()
    for _, g in held.groupby(grp):
        if int(g.iloc[0]) == 0:
            fig.add_vrect(x0=g.index[0], x1=g.index[-1], fillcolor="rgba(120,120,120,0.18)", line_width=0, layer="below")
    _save(fig, "fig01-growth-slice.png")
    # fig02: the attribution (labelled bars; the sign is in the label)
    rows = {"long on episodes": "on_trend", "whipsaws": "on_whipsaw", "time in IEF": "off", "tax": "tax"}
    df = pd.DataFrame({lab: {w: s["anatomy"][w]["attribution"][k] for w in ("main", "long", "oos")} for lab, k in rows.items()}).rename(index={"main": "2000-2026", "long": "1988-2026", "oos": "1962-1999"}).T
    _save(charts.bar(df, title="Where the slice's log-return comes from, points a year", subtitle="Gross of tax except the tax bar; 5 bps a side", y_title="log-return a year", value_format="{:+.1%}"), "fig02-attribution.png")
    # fig03: drawdowns of 20% or more since 1988: depth against sessions down; a circle is a fall with no change of state, a cross has at least one
    d = pd.DataFrame(s["anatomy"]["long"]["drawdowns"]["drawdowns"])
    fig = go.Figure()
    for sym, lab, m in (("circle", "no change of state (no exit)", d["switches"] == 0), ("x", "state changed inside the fall", d["switches"] > 0)):
        fig.add_trace(go.Scatter(x=d.loc[m, "days_down"], y=d.loc[m, "depth"], mode="markers+text", text=d.loc[m, "peak"].str[:7].where(d.loc[m, "depth"] < -0.35, ""), textposition="top center", name=lab, marker=dict(symbol=sym, size=11, color="#257de0" if sym == "circle" else "#f47230", line=dict(width=1.5))))
    fig.update_yaxes(tickformat=".0%", title="depth of the fall")
    fig.update_xaxes(title="sessions from peak to trough")
    fig.update_layout(title="Drawdowns of the slice of 20% or more since 1988 (circle: no change of state inside the fall; cross: the state changed; labels: the peak month of the falls below -35%)", template=charts.theme(), showlegend=True, height=620, width=1200)
    _save(fig, "fig03-drawdowns.png")
    # fig04: crises, slice against SPY and UPRO held, labelled
    cr = pd.DataFrame(s["anatomy"]["crises"]).set_index("crisis")[["slice", "spy", "upro"]].rename(columns={"slice": "slice", "spy": "SPY", "upro": "UPRO held"})
    _save(charts.bar(cr, title="The eleven windows of the legacy: return of the slice, SPY and UPRO held", subtitle="First to last session of each window; gross of tax", y_title="return over the window", value_format="{:+.0%}"), "fig04-crises.png")
    # fig05: the gates of the slice alone, ruler S2, as a table of check marks
    names, cols, cell, z = [], [*REQUIRED, "12m", "3m"], {}, {}
    g2 = s["gates"]["alone"]["S2"]
    for base, lab in (("absolute", "A"), ("against_spy", "B")):
        for n, g in g2[base].items():
            key = f"{lab} {n.replace('SLICE_', '')}"
            names.append(key)
            vals = [g["passes"][k] for k in REQUIRED] + [g["passes"].get("oos_block", False), g["passes"].get("forward_stress", False)]
            cell[key], z[key] = ["✓ pass" if v else "✗ fail" for v in vals], [1.0 if v else 0.0 for v in vals]
    gp = s["gates"]["portfolio"]
    for n, lab in (("final", "FINAL"), ("contribution", "FINAL - no slice")):
        names.append(lab)
        vals = [gp[n]["passes"][k] for k in REQUIRED] + [gp[n]["passes"].get("oos_block", False), gp[n]["passes"].get("forward_stress", False)]
        cell[lab], z[lab] = ["✓ pass" if v else "✗ fail" for v in vals], [1.0 if v else 0.0 for v in vals]
    zdf, tdf = pd.DataFrame(z, index=cols).T.loc[names], pd.DataFrame(cell, index=cols).T.loc[names]
    _save(charts.heatmap(zdf, title="The seven gates: the slice alone (ruler S2, A absolute, B against SPY) and in the portfolio", subtitle="Dark with ✓: pass; light with ✗: fail. The last two columns are monitoring only", text=tdf), "fig05-gates.png")
    # fig06: part B, Sharpe by TAT weight for each slice (distinct dash and marker)
    d = s["diversifier"]["main"]["configs"]
    fig = go.Figure()
    for i, sid in enumerate(("D0", *SLICES)):
        xs, ys = [], []
        for w in (50, 60, 70, 80):
            xs.append(w), ys.append(d[f"{sid}_{w}"]["sharpe"])
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines+markers", name={"D0": "T-bills", "D1": "managed futures", "D2": "gold", "D3": "gold with trend", "D4": "managed futures + gold"}[sid],
                                 line=dict(dash=charts.DASHES[i], color=charts.LIGHT[i], width=2), marker=dict(symbol=charts.SYMBOLS[i], size=10, color=charts.LIGHT[i])))
    fig.add_hline(y=d["TAT_alone"]["sharpe"], line_dash="dot", line_color="black", annotation_text="TAT alone", annotation_position="top left")
    fig.update_xaxes(title="share of the TAT in the slice, %", autorange="reversed")
    fig.update_yaxes(title="Sharpe after tax")
    fig.update_layout(title="A slice beside the TAT: Sharpe by weight, 2000-2026", template=charts.theme(), showlegend=True, height=620, width=1200)
    _save(fig, "fig06-diversifier.png")
    # fig07: relative equity of FINAL and the slice against SPY
    spy = S.curve("SPY")
    rel = pd.DataFrame({"FINAL / SPY": S.curve("FINAL", tax=TAX) / spy, "slice / SPY": A.curve("IEF", tax=TAX).reindex(spy.index) / spy})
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
    fr = extra["frames"]
    fr["main_ep"].to_csv(RESULTS / "episodes_main.csv", index=False, float_format="%.8g")
    fr["long_dd"].to_csv(RESULTS / "drawdowns_long.csv", index=False, float_format="%.8g")
    fr["crises"].to_csv(RESULTS / "crises.csv", index=False, float_format="%.8g")
    pd.DataFrame(summary["diversifier"]["main"]["configs"]).T.to_csv(RESULTS / "diversifier_main.csv", float_format="%.8g")
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
