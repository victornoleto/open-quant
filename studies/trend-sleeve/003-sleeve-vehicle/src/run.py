"""Study trend-sleeve/003: the vehicle of the 3x in the 20% slice (SMA200 +-2% on SPY -> vehicle, IEF while off): UPRO against a modelled micro E-mini future (MES) and SPY LEAPS calls (the real chain of the
store, 2010-2023, and Black-Scholes with the VIX), in study portfolio/000's final portfolio (P) and on the slice alone (S), after the 15% tax with the final liquidation, with the mark-to-market of the
derivatives, the cost of carrying 3x, the capital, the paired difference against UPRO, the seven gates and the legacy's numbers.

`uv run python studies/trend-sleeve/003-sleeve-vehicle/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows, costs and the family come from meta.yaml, written before the first run.
Study return-stacking/004's, portfolio/000's, trend-sleeve/001's and trend-sleeve/002's code is loaded from their files, not copied. Nothing here writes to the database: the chain is read through `oq_data.store.sql` with filters.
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

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
C18, C17, C15, C13 = C.load_018(), C.load_017(), C.load_015(), C.load_013()
R13, R15 = C.load_run_013(), C.load_run_015()
BARS, VALIDATION, SEED = META["bars"], META["validation"], META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["tax"]["rate"]
TEST = META["tests"]
LP = META["legacy_parity"]
TOL = LP["tolerance"]
WIN = META["windows"]
INITIAL = C13.INITIAL
FAMILY_N = trials.family_n(VALIDATION["dsr"]["family"], rows=VALIDATION["dsr"]["ledger_rows"])
MES = list(C.MES_CONFIGS)
LEAPS = list(C.LEAPS_CONFIGS)
PRIMARY_MES, PRIMARY_LEAPS = "FUT3-040-d", "LEAPS-d70-3x"
SUB = "5 bps a side, after the 15% tax with the final liquidation"
IDX_ER = 0.000945                       # SPY's expense ratio given back to reach the index total return
EQUITY0 = 100_000.0
LEGACY_END = str(WIN["parity_legacy"]["to"])
LABEL = {"UPRO": "UPRO", "FUT3-040-d": "MES, 0.40% daily", "FUT3-100-d": "MES, 1.00% daily", "FUT3-040-m": "MES, 0.40% monthly", "FUT3-100-m": "MES, 1.00% monthly",
         "LEAPS-d70-3x": "LEAPS d0.70 3x", "LEAPS-d60-3x": "LEAPS d0.60 3x", "LEAPS-d80-max": "LEAPS d0.80 max", "LEAPS-d80-2x": "LEAPS d0.80 2x", "SPY": "SPY"}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def head(eq: pd.Series, cash: pd.Series) -> dict:
    return R13.head(eq, cash)


def label(v: str) -> str:
    base, _, chain = v.partition("@")
    return LABEL[base] + ({"REAL": " (real chain)", "BS": " (Black-Scholes)"}.get(chain, ""))


# ---- the market inputs ------------------------------------------------------------------------------------

class Market:
    """The series the vehicles are built from, all on SPY's sessions: the index and T-bill returns, the Black-Scholes inputs and the real chain (read once, with filters)."""

    def __init__(self, px: pd.DataFrame):
        spy = px["SPYSIM"].dropna()
        self.idx_r = spy.pct_change() + IDX_ER / C.TRADING_DAYS
        self.cash_r = px["CASHX"].dropna().pct_change()
        price, total = px["SPY.price"].dropna(), px["SPY"].dropna()
        # the dollar price of SPY (the strikes of the chain are in it): the unadjusted close of the yfinance series; `SPY.price` of `load_prices` is a rebased level
        close = store.sql("select b.d, b.c from bar_1d b join instrument i on i.id = b.instrument_id where i.symbol = 'SPY' and i.provider = 'yfinance' order by b.d")
        sessions = spy.index[spy.index >= pd.Timestamp(close["d"].iloc[0])]
        self.spot = pd.Series(close["c"].to_numpy(float), pd.to_datetime(close["d"])).reindex(sessions).ffill()
        both = pd.concat([total, price], axis=1, keys=["t", "p"], sort=True).dropna()
        self.q = C.dividend_yield(both["t"], both["p"]).reindex(sessions)
        self.vix = store.read("indicator", "VIX").reindex(sessions).ffill()
        self.r = (store.read("rate", "DTB3") / 100.0).reindex(sessions).ffill()
        self.chain: C.RealChain | None = None

    def load_chain(self, start: str, end: str) -> dict:
        """Reads the calls of SPY (provider kaggle) with DTE 200 to 900 between `start` and `end`: only through `store.sql`, never a write."""
        df = store.sql("""select quote_date, expiry, strike, bid, ask, mid, delta, underlying_last
                          from option_eod o join instrument i on i.id = o.instrument_id
                          where i.symbol = 'SPY' and i.provider = 'kaggle' and o.kind = 'C' and datediff('day', quote_date, expiry) between 200 and 900
                                and quote_date between ? and ?""", [start, end])
        self.chain = C.RealChain(df)
        return {"rows_read": int(len(df)), "sessions": int(len(self.chain.dates)), "first": str(self.chain.dates[0].date()), "last": str(self.chain.dates[-1].date())}

    def bs(self, half_spread: float) -> C.BSChain:
        return C.BSChain(self.spot, self.vix, self.r, self.q, half_spread)


# ---- the rulers -------------------------------------------------------------------------------------------

def alone_frame(px: pd.DataFrame, start: str, end: str | None = None) -> pd.DataFrame:
    """Study return-stacking/004's `long_frame` (SPY, CASH, UPRO, IEF; UPRO and IEF less their ratios before launch) from the first session on or after `start` to `end`, rebased to 1; TBILL is CASH."""
    f = C13.long_frame(px, upro_er=True)[["SPY", "CASH", "UPRO", "IEF"]].loc[pd.Timestamp(start):None if end is None else pd.Timestamp(end)].dropna()
    f = f / f.iloc[0]
    f["TBILL"] = f["CASH"]
    return f


def cut(f: pd.DataFrame, start: str | None, end: str | None) -> pd.DataFrame:
    g = f.loc[None if start is None else pd.Timestamp(str(start)):None if end is None else pd.Timestamp(str(end))]
    return g / g.iloc[0]


class Ruler:
    """One ruler: a fund frame, the signal's state on its sessions and a cache of curves through study return-stacking/004's simulator. A portfolio holds study portfolio/000's FINAL weights and a 20% slice; the slice alone
    holds 100%. The slice is the vehicle while the state of the session before is 1 and IEF otherwise. A vehicle's column is built on this ruler's sessions the first time it is asked for."""

    def __init__(self, tag: str, kind: str, f: pd.DataFrame, state: pd.Series, mk: Market, shared: dict, *, mult_window: str = ""):
        self.tag, self.kind, self.f, self.state, self.mk, self.shared = tag, kind, f.copy(), state.astype(int), mk, shared
        self.idx, self.cash, self.spy = f.index, f["TBILL"], f["SPY"]
        self.base = dict(R15.BASE_F) if kind == "portfolio" else {}
        self.weight = META["sleeve_rule"]["weight"] if kind == "portfolio" else 1.0
        self.window = mult_window or tag
        self._c: dict = {}

    # a vehicle's fund return, shared by the two rulers of a window (they have the same sessions)
    def fund(self, v: str, lag: int = 1, mult: float = 1.0) -> pd.Series:
        key = (self.window, v, lag, mult)
        if key not in self.shared:
            self.shared[key] = self._build(v, lag, mult)
        return self.shared[key]

    def _build(self, v: str, lag: int, mult: float):
        idx = self.idx
        idx_r, cash_r = self.mk.idx_r.reindex(idx), self.f["TBILL"].pct_change()
        idx_r.iloc[0] = cash_r.iloc[0] = 0.0
        if v in C.MES_CONFIGS:
            spread, mode = C.MES_CONFIGS[v]
            return C.fut_fund(idx_r, cash_r, spread=spread, rebalance=mode, roll_bp=1e-4 * mult, rolls=C.roll_dates(idx))
        cfg, _, chain = v.partition("@")
        delta, L, pcap = C.LEAPS_CONFIGS[cfg]
        want = self.state.shift(lag, fill_value=0)
        if chain == "REAL":
            ch = self.mk.chain
        else:
            ch = self.mk.bs(self.shared["half_spread"][cfg])
        return C.leaps_fund(want, ch, cash_r, delta=delta, L=L, pcap=pcap, fill=0.25 * mult, fee=0.65 * mult, equity0=EQUITY0)

    def col(self, v: str, lag: int = 1, mult: float = 1.0) -> str:
        if v == "UPRO":
            return "UPRO"
        name = f"{v}|{lag}|{mult}"
        if name not in self.f:
            f = self.fund(v, lag, mult)
            r = f.ret if isinstance(f, C.LeapsRun) else f
            self.f[name] = C18.levels(r)
        return name

    def curves(self, v: str, *, cost: float = COST, tax: float = 0.0, lag: int = 1, mult: float = 1.0) -> C.Curves:
        key = (v, cost, tax, lag, mult)
        if key not in self._c:
            col = self.col(v, lag, mult)
            w = C13.sleeve_weights(self.state, self.base, self.weight, col, "IEF", "asset", lag)
            self._c[key] = C.curve(w, self.f, cost, tax=tax, mtm=() if v == "UPRO" else (col,))
        return self._c[key]

    def pre(self, v: str, **kw) -> pd.Series:
        return self.curves(v, **kw).gross

    def after(self, v: str, **kw) -> pd.Series:
        return self.curves(v, tax=TAX, **kw).after_tax

    def deferred(self, v: str, **kw) -> pd.Series:
        return self.curves(v, tax=TAX, **kw).net

    def spy_curve(self) -> pd.Series:
        return INITIAL * self.spy / self.spy.iloc[0]

    def held(self) -> pd.Series:
        return C13.position(self.state, 2)

    def sliced(self, start: str, end: str | None = None) -> "Ruler":
        g = cut(self.f[[c for c in self.f.columns if "|" not in c]], start, end)
        return Ruler(f"{self.tag}@{start}", self.kind, g, self.state.loc[g.index], self.mk, {"half_spread": self.shared["half_spread"]}, mult_window=f"{self.window}@{start}:{end}")


def build_windows(px: pd.DataFrame, state_full: pd.Series, funds: pd.DataFrame, mk: Market, half_spread: dict, *, end: str | None = None) -> dict[str, Ruler]:
    """The rulers `S|window` and `P|window` of the four windows, to the end of the database or to `end`; the two rulers of a window share the vehicle funds."""
    out = {}
    wf, wl = WIN["futures"], WIN["leaps"]
    long_p = R15.long_funds(px, str(wf["LONG"]["from"]), end, 1.0)
    specs = {"REAL_F": (str(wf["REAL_F"]["from"]), None), "MAIN": (str(wf["MAIN"]["from"]), None), "LONG": (str(wf["LONG"]["from"]), None),
             "REAL_O": (str(wl["REAL_O"]["from"]), str(wl["REAL_O"]["to"]))}
    for name, (a, b) in specs.items():
        e = b if b else end
        shared = {"half_spread": half_spread}
        s_f = alone_frame(px, a, e)
        p_f = long_p if name == "LONG" else cut(funds, a, e)
        if name == "LONG":
            p_f = cut(long_p, a, e)
        for kind, tag, f in (("slice_alone", "S", s_f), ("portfolio", "P", p_f)):
            out[f"{tag}|{name}"] = Ruler(f"{tag}|{name}", kind, f, state_full.reindex(f.index), mk, shared, mult_window=name + (f"_end{end}" if end else ""))
        if not out[f"S|{name}"].idx.equals(out[f"P|{name}"].idx):
            raise ValueError(f"the slice and the portfolio of {name} do not share their sessions: align them before sharing the vehicle funds")
    return out


# ---- the gates ----------------------------------------------------------------------------------------------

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


def vehicle_gates(R: Ruler, primary: str, family: list[str]) -> dict:
    """The gates of `primary` on the curve of its daily log-return difference over UPRO (before tax, 5 bps); the PBO over `family` (UPRO and the four vehicles of the family)."""
    mat = np.column_stack([R.pre(v).pct_change().fillna(0.0).to_numpy() for v in family])
    return gates_of(C17.diff_equity(R.pre(primary), R.pre("UPRO")),
                    lambda m: C17.diff_equity(R.pre(primary, cost=COST * m, mult=m), R.pre("UPRO", cost=COST * m)), mat)


# ---- a ruler's numbers ------------------------------------------------------------------------------------

def window_crises(eq: pd.Series) -> dict:
    out = {}
    for k, (a, b) in WIN["crises"].items():
        x = eq.loc[str(a):str(b)]
        out[str(k)] = None if len(x) < 5 or x.index[0] > pd.Timestamp(str(a)) + pd.Timedelta(days=10) or x.index[-1] < pd.Timestamp(str(b)) - pd.Timedelta(days=10) else R15.window_mdd(eq, str(a), str(b))
    return out


def ruler_block(R: Ruler, vehicles: list[str], crises: bool = True) -> dict:
    """Each vehicle after tax with the final liquidation: the headline, the drawdowns, the worst year; and against UPRO the CAGR gap (after tax, before tax and with the tax deferred), the
    drawdown gap and P(ends ahead) (the same resampled months for every vehicle)."""
    veh = ["UPRO", *[v for v in vehicles if v != "UPRO"]]
    nets, pres, defs = {v: R.after(v) for v in veh}, {v: R.pre(v) for v in veh}, {v: R.deferred(v) for v in veh}
    others = veh[1:]
    D = np.column_stack([C18.log_diff_monthly(nets[v], nets["UPRO"]) for v in others])
    P = C18.p_beats(D, paths=TEST["bootstrap"]["paths"], block=TEST["bootstrap"]["mean_block_months"], seed=SEED)
    rows = {}
    for v in veh:
        h = head(nets[v], R.cash)
        row = {**h, "cagr_pre": head(pres[v], R.cash)["cagr"], "cagr_deferred": head(defs[v], R.cash)["cagr"], "worst_year": float(R15.calendar_returns(nets[v]).min()),
               "growth_10k": float(nets[v].iloc[-1])}
        if crises:
            row["crises"] = window_crises(nets[v])
        if v != "UPRO":
            i = others.index(v)
            row["delta"], row["p"] = C18.delta_annual(D[:, i]), float(P[i])
            row["delta_gross"] = C18.delta_annual(C18.log_diff_monthly(pres[v], pres["UPRO"]))
            row["delta_deferred"] = C18.delta_annual(C18.log_diff_monthly(defs[v], defs["UPRO"]))
            row["delta_mdd"] = h["max_drawdown"] - rows["UPRO"]["max_drawdown"]
        rows[v] = row
    return {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "sessions": int(len(R.idx)), "months": int(len(D)), "vehicles": veh, "kind": R.kind,
            "switches_per_year": C13.switches_per_year(R.held()), "rows": rows}


def vehicles_of(window: str) -> list[str]:
    if window == "REAL_O":
        return [f"{c}@REAL" for c in LEAPS] + [f"{c}@BS" for c in LEAPS]
    return MES + ([f"{c}@BS" for c in LEAPS] if window == "MAIN" else [])


# ---- the cost of carrying 3x, the capital and the contracts ----------------------------------------------------------

def costs_block(px: pd.DataFrame, mk: Market) -> dict:
    """UPRO's yearly cost of carry (the real fund from its first return and UPROSIM before), the modelled future's, and the medians the bars read."""
    lo, hi = META["bars"]["h2"]["years"]
    real = px["UPRO"].dropna().pct_change().dropna()
    sim = px["UPROSIM"].dropna().pct_change().dropna()
    out = {"years_bar": [lo, hi]}
    idx_r, cash_r = mk.idx_r.reindex(real.index), mk.cash_r.reindex(real.index)
    out["upro_real"] = {str(y): float(v) for y, v in C.carry_cost(real, idx_r, cash_r).items()}
    s_idx, s_cash = mk.idx_r.reindex(sim.index), mk.cash_r.reindex(sim.index)
    sim_cost = C.carry_cost(sim, s_idx, s_cash)
    out["upro_sim"] = {str(y): float(v) for y, v in sim_cost.items()}
    out["upro_real_median"] = C.median_year(C.carry_cost(real, idx_r, cash_r), lo, hi)
    out["upro_real_mean"] = float(C.carry_cost(real, idx_r, cash_r).loc[lo:hi].mean())
    out["upro_sim_2000_2008_mean"] = float(sim_cost.loc[2000:2008].mean())
    for v in ("FUT3-040-d", "FUT3-100-d"):
        spread, mode = C.MES_CONFIGS[v]
        f = C.fut_fund(idx_r.fillna(0.0), cash_r.fillna(0.0), spread=spread, rebalance=mode, rolls=C.roll_dates(real.index))
        yc = C.carry_cost(f.iloc[1:], idx_r.iloc[1:], cash_r.iloc[1:])  # the fund earns nothing on its first session, so that session is not compared
        out[v] = {"by_year": {str(y): float(x) for y, x in yc.items()}, "median": C.median_year(yc, lo, hi)}
    return out


def gspc_last() -> tuple[str, float]:
    row = store.sql("""select b.d, b.c from bar_1d b join instrument i on i.id = b.instrument_id where i.symbol = '^GSPC' and i.provider = 'yfinance' order by b.d desc limit 1""")
    return str(row["d"].iloc[0].date()), float(row["c"].iloc[0])


def practical_block(mk: Market) -> dict:
    d, close = gspc_last()
    grid = BARS["h5"]["grid"]
    cap = C.capital_table(5.0 * close, grid, band=BARS["h5"]["band"])
    last = mk.spot.index[-1]
    bs = mk.bs(0.0)
    exp, K = bs.pick(last, 0.70)
    q = bs.quote(last, exp, K)
    spot = float(mk.spot.iloc[-1])
    return {"mes": {"gspc_date": d, "gspc": close, "notional": 5.0 * close, "rows": cap, "min_size_within": C.min_size_within(cap), "band": BARS["h5"]["band"]},
            "leaps": {"date": str(last.date()), "spot": spot, "strike": K, "expiry": str(exp.date()), "delta": q["delta"], "premium": q["mid"], "premium_frac_of_spot": q["mid"] / spot,
                      "rows": C.leaps_contract_table(q["mid"], q["delta"], spot, grid), "note": "Black-Scholes with the VIX of the last session (the real chain ends in 2023)"}}


# ---- the LEAPS funds: statistics, integrity and the fidelity of Black-Scholes --------------------------------------------

def leaps_stats(R: Ruler, v: str) -> dict:
    run: C.LeapsRun = R.fund(v)
    want = R.state.shift(1, fill_value=0)
    on = run.npos == 1
    eq_prev = run.equity.shift(1).fillna(EQUITY0)
    entries = run.entry_cost > 0
    kinds = run.trades.kind.value_counts().to_dict()
    return {"exposure_on_mean": float(run.exposure[on].mean()) if on.any() else None, "cap_hit_frac": run.cap_hits / run.sizings if run.sizings else None, "sizings": run.sizings,
            "cap_hits": run.cap_hits, "entries": int(entries.sum()), "entry_cost_mean": float((run.entry_cost[entries] / eq_prev[entries]).mean()) if entries.any() else None,
            "trades": {k: int(x) for k, x in kinds.items()}, "half_spread_median": float(np.median(run.half_spreads)) if run.half_spreads else None,
            "state_mismatch_days": int((run.npos.to_numpy() != want.to_numpy()).sum()), "positions_when_off": int(((want == 0) & on).sum()),
            "days_on": int(on.sum()), "cost_shift_rel_err": float(abs((1 + run.ret).prod() / (run.equity.iloc[-1] / EQUITY0) - 1)), "final_equity": float(run.equity.iloc[-1])}


def fidelity_block(R: Ruler, mk: Market, half_spread: dict) -> dict:
    """Black-Scholes against the real chain on REAL_O: the daily-return correlation of the two LEAPS funds, the CAGR of each fund and the median pricing error on the contracts the real chain bought."""
    out = {}
    years = (R.idx[-1] - R.idx[0]).days / 365.25
    for cfg in LEAPS:
        real, bs = R.fund(f"{cfg}@REAL"), R.fund(f"{cfg}@BS")
        both = pd.concat([real.ret, bs.ret], axis=1, keys=["r", "b"]).iloc[1:]
        bought = real.trades[real.trades.kind == "buy"]
        err = C.pricing_error(mk.bs(half_spread[cfg]), bought)
        out[cfg] = {"corr": float(both["r"].corr(both["b"])), "cagr_real": float((1 + real.ret).prod() ** (1 / years) - 1), "cagr_bs": float((1 + bs.ret).prod() ** (1 / years) - 1),
                    "pricing_error": err, "half_spread": half_spread[cfg]}
        on = (real.npos == 1) & (bs.npos == 1)
        out[cfg]["corr_on_days"] = float(both["r"][on.iloc[1:]].corr(both["b"][on.iloc[1:]]))
    return out


# ---- decisions, decomposition -------------------------------------------------------------------------------------------

def decisions(blocks: dict) -> dict:
    rule = META["decision_rule"]
    row = {"p_real_f": blocks["P|REAL_F"]["rows"][PRIMARY_MES]["p"], "p_main": blocks["P|MAIN"]["rows"][PRIMARY_MES]["p"],
           "stress_delta": blocks["P|REAL_F"]["rows"]["FUT3-100-d"]["delta"]}
    fut = {**row, **C.decide_mes(row, rule["futures_thresholds"])}
    lv = blocks["P|REAL_O"]["rows"][f"{PRIMARY_LEAPS}@REAL"]
    lrow = {"delta_cagr": lv["delta"], "delta_mdd": lv["delta_mdd"]}
    leaps = {**lrow, **C.decide_leaps(lrow, rule["leaps_thresholds"])}
    return {"futures": fut, "leaps": leaps, "recommended": PRIMARY_MES if fut["recommend"] else rule["recommended_if_none"], "leaps_route_without_leveraged_etf_permission": leaps["recommend"]}


def decomposition(blocks: dict) -> dict:
    out = {}
    for ruler, v in (("S|REAL_F", PRIMARY_MES), ("P|REAL_F", PRIMARY_MES), ("S|MAIN", PRIMARY_MES), ("P|MAIN", PRIMARY_MES), ("S|LONG", PRIMARY_MES), ("P|LONG", PRIMARY_MES),
                     ("S|REAL_O", f"{PRIMARY_LEAPS}@REAL"), ("P|REAL_O", f"{PRIMARY_LEAPS}@REAL"), ("S|REAL_O", f"{PRIMARY_LEAPS}@BS"), ("S|MAIN", f"{PRIMARY_LEAPS}@BS"), ("P|MAIN", f"{PRIMARY_LEAPS}@BS")):
        r = blocks[ruler]["rows"][v]
        out[f"{ruler}:{v}"] = {"gross": r["delta_gross"], "deferred": r["delta_deferred"], "after_tax": r["delta"], "drop_after_vs_gross": r["delta"] - r["delta_gross"]}
    return out


# ---- robustness -----------------------------------------------------------------------------------------------------

def scenario(R: Ruler, vehicles: list[str], **kw) -> dict:
    """The CAGR after tax of UPRO and of each vehicle, the gap to UPRO and the drawdown, with the same cost, lag and cost multiplier for every one."""
    mult = kw.get("mult", 1.0)
    base = R.after("UPRO", cost=COST * mult, lag=kw.get("lag", 1))
    out = {"UPRO": {"cagr": head(base, R.cash)["cagr"], "max_drawdown": head(base, R.cash)["max_drawdown"]}}
    for v in vehicles:
        eq = R.after(v, cost=COST * mult, **kw)
        h = head(eq, R.cash)
        out[v] = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "delta": C18.delta_annual(C18.log_diff_monthly(eq, base)), "delta_mdd": h["max_drawdown"] - out["UPRO"]["max_drawdown"]}
    return out


def robustness(R: dict) -> dict:
    out = {}
    plans = {"REAL_F": [PRIMARY_MES, "FUT3-100-d"], "REAL_O": [f"{PRIMARY_LEAPS}@REAL", f"{PRIMARY_LEAPS}@BS"]}
    for w, veh in plans.items():
        for kind in ("S", "P"):
            ruler, o = R[f"{kind}|{w}"], {}
            for name, kw in (("base", {}), ("cost_2x", {"mult": 2.0}), ("cost_3x", {"mult": 3.0}), ("one_session_later", {"lag": 2})):
                o[name] = scenario(ruler, veh, **kw)
            out[f"{kind}|{w}"] = o
    main_veh = [PRIMARY_MES, "FUT3-100-d", f"{PRIMARY_LEAPS}@BS"]
    for kind in ("S", "P"):
        ruler, o = R[f"{kind}|MAIN"], {"sub_windows": {}, "entries": {}}
        for name, (a, b) in WIN["sub_windows"].items():
            nets = {v: ruler.after(v) for v in ["UPRO", *main_veh]}
            sub = {}
            for v, eq in nets.items():
                x = eq.loc[str(a):None if b is None else str(b)]
                sub[v] = x / x.iloc[0]
            o["sub_windows"][name] = {v: {"cagr": head(eq, ruler.cash.reindex(eq.index))["cagr"], "max_drawdown": head(eq, ruler.cash.reindex(eq.index))["max_drawdown"],
                                          **({} if v == "UPRO" else {"delta": C18.delta_annual(C18.log_diff_monthly(eq, sub["UPRO"]))})} for v, eq in sub.items()}
        for start in WIN["entry_dates"]:
            o["entries"][str(start)] = scenario(ruler.sliced(str(start)), main_veh)
        out[f"{kind}|MAIN"] = o
    return out


def relative_block(R: dict, rec: str) -> dict:
    out = {}
    for tag in ("P|MAIN", "S|MAIN"):
        ruler = R[tag]
        for v in dict.fromkeys(["UPRO", rec]):
            eq, spy = ruler.after(v), ruler.spy_curve()
            out[f"{tag}:{v}"] = {"relative": relative_summary(relative_equity(eq, spy), warmup=BARS["warmup"]),
                                 "telltale": {str(h): telltale(windows(eq, spy, h, warmup=BARS["warmup"]), h) for h in (5, 10)}}
    return out


# ---- the legacy's own numbers ------------------------------------------------------------------------------------------

NOTE_SYN = "BS with the VIX stands in for the legacy's pricer (VIX term structure, skew, SKEW)"
NOTE_MED = "the legacy's primary used the measured E-mini spread; here the spread is fixed at 0.40%"
FUT_W = {"REAL": "REAL_F", "MAIN": "MAIN", "LONG": "LONG"}


def pcell(cells: list, step: str, name: str, post, got, key: str, note: str | None = None) -> None:
    R13.cell(cells, step, name, post, got, TOL[key])
    if note:
        cells[-1]["note"] = note


def parity_block(px, state_full, funds, mk, half_spread, base_blocks: dict, costs: dict, prac: dict, gates: dict, stats: dict, t0: float) -> dict:
    """The legacy's cells against the rulers cut at its end (2026-11-20) for the futures and the synthetic chain, and against the base rulers for the real chain (it ends in 2023)."""
    cells: list = []
    par = build_windows(px, state_full, funds, mk, half_spread, end=LEGACY_END)
    blocks = {}
    for tag, R in par.items():
        w = tag.split("|")[1]
        if w == "REAL_O":
            blocks[tag] = base_blocks[tag]
            continue
        blocks[tag] = ruler_block(R, vehicles_of(w), crises=False)
        t0 = tick(f"parity {tag}", t0)

    def row(tag: str, v: str):
        return blocks[tag]["rows"].get(v)

    for name, legs in LP["futures"].items():
        for k, leg in legs.items():
            kind, w = k.split("_")[0], FUT_W[k.split("_")[1]]
            r = row(f"{kind}|{w}", "UPRO" if name == "UPRO" else name)
            for key, ours in (("cagr", "cagr"), ("max_drawdown", "max_drawdown"), ("d_cagr", "delta"), ("d_mdd", "delta_mdd"), ("p", "p")):
                if key in leg:
                    pcell(cells, f"tat-futures-vehicle {k}", f"{name}: {key}", leg[key], None if r is None else r.get(ours), {"d_cagr": "diff", "d_mdd": "max_drawdown"}.get(key, key))
    for k, leg in LP["futures_decomposition_primary"].items():
        kind, w = k.split("_")[0], FUT_W[k.split("_")[1]]
        r = row(f"{kind}|{w}", PRIMARY_MES)
        for key, ours in (("gross", "delta_gross"), ("old_liq", "delta_deferred"), ("law_liq", "delta")):
            pcell(cells, f"tat-futures-vehicle decomposition {k}", f"FUT3-med-d: gap {key}", leg[key], None if r is None else r[ours], "diff", NOTE_MED)
    fc = LP["futures_costs"]
    pcell(cells, "tat-futures-vehicle costs", "UPRO cost of carry, real fund: median", fc["upro_cost_real_median"], costs["upro_real_median"], "cost")
    pcell(cells, "tat-futures-vehicle costs", "UPRO cost of carry, real fund: mean", fc["upro_cost_real_mean"], costs["upro_real_mean"], "cost")
    pcell(cells, "tat-futures-vehicle costs", "UPRO cost of carry, UPROSIM 2000-2008: mean", fc["upro_cost_sim_2000_2008_mean"], costs["upro_sim_2000_2008_mean"], "cost")
    for size, leg in LP["futures_capital"].items():
        mine = next(x for x in prac["mes"]["rows"] if int(x["size"]) == int(size))
        pcell(cells, f"tat-futures-vehicle capital US${int(size):,}", "whole MES contracts", leg["contracts"], mine["contracts"], "count")
        pcell(cells, f"tat-futures-vehicle capital US${int(size):,}", "leverage with whole contracts", leg["leverage"], mine["leverage"], "leverage")
    pcell(cells, "tat-futures-vehicle gates", "primary: gates passed (of 7)", LP["futures_gates_primary"]["passed"], gates["MES"]["all_passed"], "gates_passed", NOTE_MED)
    for name, legs in LP["leaps"].items():
        for k, leg in legs.items():
            kind, chain = k.split("_")
            w, suf, note = ("REAL_O", "@REAL", None) if chain == "REAL" else ("MAIN", "@BS", NOTE_SYN)
            v = "UPRO" if name == "UPRO" else name + suf
            r = row(f"{kind}|{w}", v)
            for key, ours in (("cagr", "cagr"), ("max_drawdown", "max_drawdown"), ("d_cagr", "delta"), ("d_cagr_gross", "delta_gross"), ("d_mdd", "delta_mdd"), ("p", "p")):
                if key in leg:
                    pcell(cells, f"tat-leaps-vehicle {k}", f"{name}: {key}", leg[key], None if r is None else r.get(ours), {"d_cagr": "diff", "d_cagr_gross": "diff", "d_mdd": "max_drawdown"}.get(key, key), note)
    pcell(cells, "tat-leaps-vehicle gates", "primary: gates passed (of 7)", LP["leaps_gates_primary"]["passed"], gates["LEAPS"]["all_passed"], "gates_passed")
    li = LP["leaps_integrity"]
    s = stats[f"{PRIMARY_LEAPS}@REAL"]
    pcell(cells, "tat-leaps-vehicle integrity", "delta leverage on the days on", li["REAL_exposure_on_mean"], s["exposure_on_mean"], "leverage")
    pcell(cells, "tat-leaps-vehicle integrity", "share of sizings cut by the premium cap", li["REAL_cap_hit_frac"], s["cap_hit_frac"], "p")
    pcell(cells, "tat-leaps-vehicle integrity", "entries", li["REAL_entries"], s["entries"], "count")
    pcell(cells, "tat-leaps-vehicle integrity", "mean cost of an entry (share of equity)", li["REAL_entry_cost_mean"], s["entry_cost_mean"], "cost")
    for size, leg in LP["leaps_practical"].items():
        mine = next(x for x in prac["leaps"]["rows"] if int(x["size"]) == int(size))
        pcell(cells, f"tat-leaps-vehicle practical US${int(size):,}", "whole calls", leg["contracts"], mine["contracts"], "count", "the legacy's SPX chain scaled to SPY on 2026-11-19; here Black-Scholes on the last session")
        pcell(cells, f"tat-leaps-vehicle practical US${int(size):,}", "delta leverage", leg["leverage"], mine["leverage"], "leverage", "the legacy's SPX chain scaled to SPY on 2026-11-19; here Black-Scholes on the last session")
        pcell(cells, f"tat-leaps-vehicle practical US${int(size):,}", "premium as a share of the slice", leg["premium_frac"], mine["premium_frac"], "p", "the legacy's SPX chain scaled to SPY on 2026-11-19; here Black-Scholes on the last session")
    return {"n": len(cells), "within": sum(c["within"] is True for c in cells), "outside": sum(c["within"] is False for c in cells), "not_comparable": sum(c["within"] is None for c in cells),
            "cells": cells, "window_end": LEGACY_END}


# ---- the cited numbers and the identities ------------------------------------------------------------------------------------

def cited_block() -> dict:
    return {k: {kk: C15.cited(v["study"], key) for kk, key in v["keys"].items()} for k, v in META["cited"].items()}


def identities(R: dict, mk: Market, px: pd.DataFrame, funds: pd.DataFrame, stats: dict) -> dict:
    spec, out = META["integrity"], {}
    for name, ruler, w in (("S_UPRO_is_017", R["S|MAIN"], None), ("FINAL_UPRO_is_015", R["P|MAIN"], None)):
        s = spec[name]
        h = head(ruler.deferred("UPRO"), ruler.cash)
        row = {"ruler": ruler.tag, "tolerance": s["tolerance"]}
        for key, got in (("cagr_key", h["cagr"]), ("mdd_key", h["max_drawdown"])):
            if key in s:
                want = C15.cited(s["study"], s[key])
                row[key[:-4]] = {"this": got, "cited": want["value"], "source": want["source"], "abs_diff": abs(got - want["value"])}
        out[name] = row
    idx_r, cash_r = mk.idx_r.reindex(R["S|MAIN"].idx), R["S|MAIN"].cash.pct_change()
    idx_r.iloc[0] = cash_r.iloc[0] = 0.0
    f = C.fut_fund(idx_r, cash_r, spread=0.0, drag=0.0, roll_bp=0.0)
    out["fut3_replica"] = {"max_abs_diff": float((f.iloc[1:] - (cash_r + 3.0 * (idx_r - cash_r)).iloc[1:]).abs().max()), "tolerance": 1e-12}
    out["leaps_state"] = {k: {"state_mismatch_days": v["state_mismatch_days"], "positions_when_off": v["positions_when_off"]} for k, v in stats.items()}
    out["cost_shift"] = {k: v["cost_shift_rel_err"] for k, v in stats.items()}
    r = R["S|REAL_F"]
    w = C13.sleeve_weights(r.state, r.base, r.weight, "UPRO", "IEF", "asset", 1)
    ref = C13.portfolio_curve(w, r.f, COST, tax=TAX)
    out["mtm_identity"] = {"max_abs_diff": float((C.curve(w, r.f, COST, tax=TAX, mtm=()).net - ref).abs().max()), "tolerance": 1e-12}
    wm = C13.sleeve_weights(r.state, r.base, r.weight, r.col(PRIMARY_MES), "IEF", "asset", 1)
    out["mes_weights_equal_upro"] = {"max_abs_diff": float((wm[r.col(PRIMARY_MES)] - w["UPRO"]).abs().max())}
    return out


# ---- hypotheses -----------------------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    b, R, h = BARS, s["rulers"], {}
    b1 = b["h1"]
    p = {w: R[f"P|{w}"]["rows"][b1["vehicle"]]["p"] for w in b1["windows"]}
    h["H1"] = {"pass": bool(all(x < b1["p_max"] for x in p.values())), "p": p}
    b2 = b["h2"]
    u, m = s["costs"]["upro_real_median"], s["costs"][PRIMARY_MES]["median"]
    h["H2"] = {"pass": bool(u >= b2["upro_cost_min"] and m <= b2["mes_cost_max"]), "upro_median": u, "mes_median": m}
    b3 = b["h3"]
    r3 = R[f"{b3['ruler']}|{b3['window']}"]["rows"][PRIMARY_MES]
    h["H3"] = {"pass": bool(r3["delta_gross"] > b3["gross_delta_min"] and r3["delta_gross"] - r3["delta"] >= b3["tax_drop_min"]), "gross": r3["delta_gross"], "after_tax": r3["delta"],
               "deferred": r3["delta_deferred"], "drop": r3["delta_gross"] - r3["delta"]}
    b4 = b["h4"]
    d4 = R[f"{b4['ruler']}|{b4['window']}"]["rows"][b4["vehicle"]]["delta"]
    h["H4"] = {"pass": bool(d4 < b4["delta_max"]), "delta": d4}
    cap = s["practical"]["mes"]
    h["H5"] = {"pass": bool(cap["min_size_within"] == b["h5"]["min_portfolio_usd"]), "min_size_within": cap["min_size_within"], "leverage": {str(int(r["size"])): r["leverage"] for r in cap["rows"]}}
    b6 = b["h6"]
    r6 = R[f"{b6['ruler']}|{b6['window']}"]["rows"][f"{b6['vehicle']}@REAL"]
    h["H6"] = {"pass": bool(r6["delta"] < b6["delta_max"]), "delta": r6["delta"], "delta_mdd": r6["delta_mdd"]}
    b7 = b["h7"]
    r7 = R[f"{b7['ruler']}|{b7['window']}"]["rows"][f"{b7['vehicle']}@REAL"]
    h["H7"] = {"pass": bool(r7["delta"] < b7["delta_max"] and r7["delta_gross"] < b7["gross_delta_max"]), "after_tax": r7["delta"], "gross": r7["delta_gross"]}
    b8 = b["h8"]
    rr = R[f"{b8['ruler']}|{b8['window']}"]["rows"]
    real, syn = rr[f"{b8['vehicle']}@REAL"]["delta"], rr[f"{b8['vehicle']}@BS"]["delta"]
    h["H8"] = {"pass": bool(syn > real), "real": real, "bs": syn, "bs_2000_2026": R["S|MAIN"]["rows"][f"{b8['vehicle']}@BS"]["delta"]}
    b9 = b["h9"]
    g9 = {"FUT3-040-d": s["gates"]["MES"]["required_passed"], "LEAPS-d70-3x": s["gates"]["LEAPS"]["required_passed"]}
    h["H9"] = {"pass": bool(all(x <= b9["required_passed_max"] for x in g9.values())), "required_passed": g9}
    return h


# ---- the run ----------------------------------------------------------------------------------------------------------

def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = load_prices(META["datasets"]["tickers"])
    mom = store.read("factor", "MOM") / 100
    S13, _, _, info = R13.build(px, mom)
    funds, _ = R15.extended(S13.funds, px, R15.META["costs"]["er"]["JPFP"])
    state_full = ma_signal(px["SPYSIM"].dropna(), 200, enter=0.02, exit=0.02)
    mk = Market(px)
    chain_info = mk.load_chain(str(WIN["leaps"]["REAL_O"]["from"]), str(WIN["leaps"]["REAL_O"]["to"]))
    t0 = tick("funds, market and the real chain ready", t0)
    half_spread: dict = {}
    R = build_windows(px, state_full, funds, mk, half_spread)
    # the real chain first: the median half-spread of the contracts it chose sets the one the Black-Scholes chain uses
    for cfg in LEAPS:
        half_spread[cfg] = float(np.median(R["S|REAL_O"].fund(f"{cfg}@REAL").half_spreads))
    t0 = tick("real-chain LEAPS runs", t0)
    blocks = {}
    for tag, ruler in R.items():
        blocks[tag] = ruler_block(ruler, vehicles_of(tag.split("|")[1]))
        t0 = tick(f"ruler {tag}", t0)
    stats = {f"{c}@{k}": leaps_stats(R["S|REAL_O"], f"{c}@{k}") for c in LEAPS for k in ("REAL", "BS")}
    stats_main = {f"{c}@BS": leaps_stats(R["S|MAIN"], f"{c}@BS") for c in LEAPS}
    gates = {"MES": vehicle_gates(R["P|REAL_F"], PRIMARY_MES, ["UPRO", *MES]), "LEAPS": vehicle_gates(R["P|REAL_O"], f"{PRIMARY_LEAPS}@REAL", ["UPRO", *[f"{c}@REAL" for c in LEAPS]])}
    t0 = tick("gates", t0)
    costs, prac = costs_block(px, mk), practical_block(mk)
    fid = fidelity_block(R["S|REAL_O"], mk, half_spread)
    dec = decisions(blocks)
    rel = relative_block(R, dec["recommended"])
    t0 = tick("costs, practical, fidelity, decision", t0)
    rob = robustness(R)
    t0 = tick("robustness", t0)
    par = parity_block(px, state_full, funds, mk, half_spread, blocks, costs, prac, gates, stats, t0)
    t0 = tick("parity", t0)
    summary = {"window": {w: [blocks[f"S|{w}"]["window"][0], blocks[f"S|{w}"]["window"][1]] for w in ("REAL_F", "MAIN", "LONG", "REAL_O")},
               "data": {"chain": chain_info, "half_spread": half_spread, "q_mean": float(mk.q.loc["2000":].mean()), "vix_first": str(mk.vix.first_valid_index().date()), "er_pre": info["er_pre"],
                        "sessions": {k: int(len(v.idx)) for k, v in R.items()}, "idx_er": IDX_ER},
               "trials": {"registered": META["n_trials"], "counted": (len(MES) + 2 * len(LEAPS)) * 2, "family": META["n_trials_family"], "ledger_family": int(FAMILY_N)},
               "costs": costs, "rulers": blocks, "decomposition": decomposition(blocks), "leaps_stats": {"S|REAL_O": stats, "S|MAIN": stats_main}, "fidelity": fid, "practical": prac, "gates": gates,
               "decision": dec, "relative": rel, "robustness": rob, "parity": par, "identities": identities(R, mk, px, funds, stats), "cited": cited_block(),
               "spy": {t: head(R[t].spy_curve(), R[t].cash) for t in ("P|MAIN", "S|MAIN")}}
    summary["hypotheses"] = hypotheses(summary)
    summary["verdicts"] = {k: v["pass"] for k, v in summary["hypotheses"].items()}
    tick("done", t0)
    return summary, {"R": R, "rec": dec["recommended"]}


# ---- tables ----------------------------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%"


def pp(x, d: int = 2) -> str:
    return "—" if x is None else f"{x * 100:+.{d}f} pp"


def tb(rows: list, cols: list) -> str:
    return markdown_table(rows, cols)


def yn(v) -> str:
    return "pass" if v else "fail"


def t_data(s: dict) -> str:
    d, c = s["data"], s["data"]["chain"]
    rows = [{"measure": "real chain (SPY calls, DTE 200 to 900)", "value": f"{c['rows_read']:,} rows, {c['sessions']:,} sessions, {c['first']} to {c['last']}"},
            {"measure": "relative half-spread of the contracts the real chain bought (median), by configuration", "value": ", ".join(f"{k} {v * 100:.2f}%" for k, v in d["half_spread"].items())},
            {"measure": "mean dividend yield of SPY used by Black-Scholes, 2000 on", "value": pc(d["q_mean"], 2)},
            {"measure": "sessions of each ruler", "value": ", ".join(f"{k} {v:,}" for k, v in d["sessions"].items())}]
    return tb(rows, ["measure", "value"])


def t_costs(s: dict) -> str:
    c = s["costs"]
    years = sorted(set(c["upro_real"]) | set(c["FUT3-040-d"]["by_year"]) | {y for y in c["upro_sim"] if int(y) <= 2009})
    rows = [{"year": y, "UPRO (real fund)": pc(c["upro_real"].get(y), 2), "UPROSIM": pc(c["upro_sim"].get(y), 2), "MES 0.40%": pc(c["FUT3-040-d"]["by_year"].get(y), 2),
             "MES 1.00%": pc(c["FUT3-100-d"]["by_year"].get(y), 2)} for y in years if int(y) >= 2000]
    rows.append({"year": f"median {c['years_bar'][0]}-{c['years_bar'][1]}", "UPRO (real fund)": pc(c["upro_real_median"], 2), "UPROSIM": "—", "MES 0.40%": pc(c["FUT3-040-d"]["median"], 2),
                 "MES 1.00%": pc(c["FUT3-100-d"]["median"], 2)})
    return tb(rows, ["year", "UPRO (real fund)", "UPROSIM", "MES 0.40%", "MES 1.00%"])


def t_ruler(s: dict, tag: str) -> str:
    b = s["rulers"][tag]
    cr = list(next(iter(b["rows"].values())).get("crises", {}))
    rows = []
    for v, r in b["rows"].items():
        rows.append({"vehicle": label(v), "CAGR": pc(r["cagr"], 2), "before tax": pc(r["cagr_pre"], 2), "tax deferred": pc(r["cagr_deferred"], 2), "max drawdown": pc(r["max_drawdown"]),
                     "Sharpe": f"{r['sharpe_post']:.2f}", "worst year": pc(r["worst_year"]), **{c: pc(r["crises"][c], 1) for c in cr}, "gap to UPRO": pp(r.get("delta")),
                     "gap before tax": pp(r.get("delta_gross")), "drawdown gap": pp(r.get("delta_mdd"), 1), "P(ends ahead)": "—" if "p" not in r else f"{r['p']:.3f}"})
    return tb(rows, ["vehicle", "CAGR", "before tax", "tax deferred", "max drawdown", "Sharpe", "worst year", *cr, "gap to UPRO", "gap before tax", "drawdown gap", "P(ends ahead)"]) + (
        f"\n\n{b['window'][0]} to {b['window'][1]}, {b['months']} months, {b['switches_per_year']:.2f} switches a year. CAGR after tax with the final liquidation; the gap is the average yearly gain over UPRO.")


def _ruler_tables() -> list:
    out = []
    for w in ("REAL_F", "MAIN", "LONG", "REAL_O"):
        for k in ("P", "S"):
            tag = f"{k}|{w}"
            f = (lambda s, tag=tag: t_ruler(s, tag))
            f.__name__ = "t_" + k.lower() + "_" + w.lower()
            out.append(f)
    return out


def t_decomp(s: dict) -> str:
    rows = [{"ruler: vehicle": k, "before tax": pp(v["gross"]), "tax deferred (013-018)": pp(v["deferred"]), "after tax, liquidated": pp(v["after_tax"]), "drop": pp(v["drop_after_vs_gross"])} for k, v in s["decomposition"].items()]
    return tb(rows, ["ruler: vehicle", "before tax", "tax deferred (013-018)", "after tax, liquidated", "drop"]) + "\n\nThe CAGR gap to UPRO of each vehicle under three tax conventions."


def t_leaps(s: dict) -> str:
    rows = []
    for ruler, d in s["leaps_stats"].items():
        for k, v in d.items():
            rows.append({"ruler": ruler, "configuration": k, "delta leverage on the days on": "—" if v["exposure_on_mean"] is None else f"{v['exposure_on_mean']:.2f}",
                         "sizings cut by the cap": f"{v['cap_hits']} of {v['sizings']}", "entries": v["entries"], "mean cost of an entry": pc(v["entry_cost_mean"], 2),
                         "buys / sells / adjusts": f"{v['trades'].get('buy', 0)} / {v['trades'].get('sell', 0)} / {v['trades'].get('adjust', 0)}",
                         "days on": v["days_on"], "state mismatch days": v["state_mismatch_days"], "calls held while off": v["positions_when_off"]})
    return tb(rows, ["ruler", "configuration", "delta leverage on the days on", "sizings cut by the cap", "entries", "mean cost of an entry", "buys / sells / adjusts", "days on", "state mismatch days", "calls held while off"])


def t_fidelity(s: dict) -> str:
    rows = [{"configuration": k, "daily-return correlation (all / days on)": f"{v['corr']:.3f} / {v['corr_on_days']:.3f}", "fund CAGR, real chain": pc(v["cagr_real"], 1), "fund CAGR, Black-Scholes": pc(v["cagr_bs"], 1),
             "pricing error, median (BS - mid) / mid": pc(v["pricing_error"]["median"], 1), "median absolute": pc(v["pricing_error"]["median_abs"], 1), "contracts": v["pricing_error"]["n"]}
            for k, v in s["fidelity"].items()]
    return tb(rows, ["configuration", "daily-return correlation (all / days on)", "fund CAGR, real chain", "fund CAGR, Black-Scholes", "pricing error, median (BS - mid) / mid", "median absolute", "contracts"])


def t_practical(s: dict) -> str:
    p = s["practical"]
    m = [{"portfolio": f"US${int(r['size']):,}", "slice": f"US${int(r['slice']):,}", "MES contracts (exact)": f"{r['contracts_exact']:.2f}", "whole": r["contracts"], "leverage": f"{r['leverage']:.2f}x",
          "within 3x +-5%": "yes" if r["within"] else "no"} for r in p["mes"]["rows"]]
    lp = p["leaps"]
    k = [{"portfolio": f"US${int(r['size']):,}", "slice": f"US${int(r['slice']):,}", "calls (exact)": f"{r['contracts_exact']:.2f}", "whole": r["contracts"], "delta leverage": f"{r['leverage']:.2f}x",
          "premium / slice": pc(r["premium_frac"], 0)} for r in lp["rows"]]
    return (tb(m, ["portfolio", "slice", "MES contracts (exact)", "whole", "leverage", "within 3x +-5%"]) + f"\n\nMES notional US${p['mes']['notional']:,.0f} (5 x the S&P 500 close of {p['mes']['gspc_date']}, {p['mes']['gspc']:,.2f}); "
            f"smallest portfolio from which every larger one is within the band: US${p['mes']['min_size_within']:,.0f}.\n\n" + tb(k, ["portfolio", "slice", "calls (exact)", "whole", "delta leverage", "premium / slice"]) +
            f"\n\nA call with delta {lp['delta']:.2f} on {lp['date']}: strike {lp['strike']:.0f}, expiry {lp['expiry']}, premium US${lp['premium']:.2f} a share ({pc(lp['premium_frac_of_spot'], 1)} of the SPY price {lp['spot']:.2f}). {lp['note']}.")


def t_gates(s: dict) -> str:
    cols = ["family", "primary", *REQUIRED, "required passed", "monitoring 12m / 3m", "all 7", f"DSR p at n = {VALIDATION['dsr_also_at_n'][0]}"]
    rows = []
    for fam, g in s["gates"].items():
        rows.append({"family": fam, "primary": PRIMARY_MES if fam == "MES" else PRIMARY_LEAPS + " (real chain)", **{k: yn(g["passes"][k]) for k in REQUIRED}, "required passed": f"{g['required_passed']} of 5",
                     "monitoring 12m / 3m": f"{yn(g['passes'].get('oos_block'))} / {yn(g['passes'].get('forward_stress'))}", "all 7": f"{g['all_passed']} of 7",
                     cols[-1]: " / ".join(f"{g['dsr_p_at_n'][str(n)]:.3f}" for n in VALIDATION["dsr_also_at_n"])})
    return tb(rows, cols)


def t_decision(s: dict) -> str:
    d = s["decision"]
    f, lv = d["futures"], d["leaps"]
    rows = [{"rule": "futures: P(CAGR above UPRO) of FUT3-040-d in P, REAL_F, at least 0.95", "measured": f"{f['p_real_f']:.3f}", "passes": yn(f["clauses"]["p_real_f"])},
            {"rule": "futures: the same on MAIN", "measured": f"{f['p_main']:.3f}", "passes": yn(f["clauses"]["p_main"])},
            {"rule": "futures: CAGR gap of the stress spread (FUT3-100-d) above zero, P, REAL_F", "measured": pp(f["stress_delta"]), "passes": yn(f["clauses"]["stress"])},
            {"rule": "LEAPS: CAGR gap of LEAPS-d70-3x at least -0.30 pp a year, P, REAL_O, real chain", "measured": pp(lv["delta_cagr"]), "passes": yn(lv["clauses"]["cagr"])},
            {"rule": "LEAPS: drawdown gap at least -2 pp", "measured": pp(lv["delta_mdd"], 1), "passes": yn(lv["clauses"]["drawdown"])}]
    return tb(rows, ["rule", "measured", "passes"]) + f"\n\nFutures recommended: {'yes' if f['recommend'] else 'no'}. LEAPS as a route with no leveraged-ETF permission: {'yes' if lv['recommend'] else 'no'}. Vehicle: {d['recommended']}."


def _scen_cols(rows: dict) -> list:
    return list(rows)


def t_robust(s: dict) -> str:
    out = ""
    for tag, o in s["robustness"].items():
        rows = []
        for name in ("base", "cost_2x", "cost_3x", "one_session_later"):
            if name in o:
                rows += [{"ruler": tag, "scenario": name, "vehicle": label(v), "CAGR": pc(r["cagr"], 2), "gap to UPRO": pp(r.get("delta"))} for v, r in o[name].items()]
        if rows:
            out += tb(rows, ["ruler", "scenario", "vehicle", "CAGR", "gap to UPRO"]) + "\n\n"
        for grp, lab in (("sub_windows", "window"), ("entries", "entry")):
            if grp in o:
                part = [{"ruler": tag, lab: k, "vehicle": label(v), "CAGR": pc(r["cagr"], 2), "gap to UPRO": pp(r.get("delta"))} for k, sc in o[grp].items() for v, r in sc.items()]
                out += tb(part, ["ruler", lab, "vehicle", "CAGR", "gap to UPRO"]) + "\n\n"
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
        if "cagr" in v or "mdd" in v:
            for m in ("cagr", "mdd"):
                if m in v:
                    rows.append({"identity": f"{k} ({v['ruler']}): {m}", "this study": f"{v[m]['this']:.6f}", "cited": f"{v[m]['cited']:.6f}", "abs diff": f"{v[m]['abs_diff']:.2e}"})
        elif "max_abs_diff" in v:
            rows.append({"identity": k, "this study": f"max abs diff {v['max_abs_diff']:.2e}", "cited": "0", "abs diff": f"{v['max_abs_diff']:.2e}"})
    for k, v in s["identities"]["leaps_state"].items():
        rows.append({"identity": f"state of {k}", "this study": f"{v['state_mismatch_days']} days apart, {v['positions_when_off']} held while off", "cited": "0 and 0", "abs diff": "—"})
    worst = max(s["identities"]["cost_shift"].values())
    rows.append({"identity": "entry cost moved to the next session: product of the returns", "this study": f"worst relative error {worst:.2e}", "cited": "0", "abs diff": f"{worst:.2e}"})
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


TABLES = (t_data, t_costs, *_ruler_tables(), t_decomp, t_leaps, t_fidelity, t_practical, t_gates, t_decision, t_robust, t_parity, t_cited, t_identities, t_hyp)


# ---- figures ---------------------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    R = extra["R"]
    # fig01: the yearly cost of carrying 3x, each line with its own dash and marker
    c = s["costs"]
    yrs = [y for y in sorted(c["upro_real"]) if int(y) >= 2010]
    cost = pd.DataFrame({"UPRO (real fund)": {y: c["upro_real"][y] for y in yrs}, "MES, 0.40%": {y: c["FUT3-040-d"]["by_year"][y] for y in yrs}, "MES, 1.00%": {y: c["FUT3-100-d"]["by_year"][y] for y in yrs}})
    cost.index = [int(y) for y in cost.index]
    _save(charts.line(cost, title="What it costs a year to carry 3x: UPRO against the modelled future", dashes=True, y_title="cost a year", x_title="calendar year",
                      subtitle="Mean daily gap to 3 x the index less 2 x the T-bill, times 252; the last year is partial"), "fig01-carry-cost.png")
    # fig02: the slice alone in UPRO's real life
    S = R["S|REAL_F"]
    eq = pd.DataFrame({label(v): S.after(v) for v in ("UPRO", "FUT3-040-d", "FUT3-100-d")})
    eq["SPY"] = S.spy_curve()
    _save(charts.line(eq, title="The slice alone with each vehicle: growth of $10,000, 2009-2026", log=True, benchmark="SPY", dashes=True, y_title="growth (log)", x_title="date", subtitle=SUB), "fig02-growth-futures.png")
    # fig03: the tax convention decides the futures
    dec = s["decomposition"]
    bars = pd.DataFrame({r: {"before tax": dec[f"{r}:{PRIMARY_MES}"]["gross"], "tax deferred (013-018)": dec[f"{r}:{PRIMARY_MES}"]["deferred"], "after tax, liquidated": dec[f"{r}:{PRIMARY_MES}"]["after_tax"]}
                         for r in ("S|REAL_F", "P|REAL_F")})
    _save(charts.bar(bars, title="MES (0.40%) over UPRO: the CAGR gap under three tax conventions", subtitle="Marking the future to market every year takes back what carrying it saves", y_title="gap a year",
                     value_format="{:+.2%}"), "fig03-tax.png")
    # fig04: the slice alone on the real chain
    O = R["S|REAL_O"]
    eq = pd.DataFrame({label(v): O.after(v) for v in ["UPRO", *[f"{k}@REAL" for k in LEAPS]]})
    eq["SPY"] = O.spy_curve()
    _save(charts.line(eq, title="The slice alone with LEAPS on the real chain: growth of $10,000, 2010-2023", log=True, benchmark="SPY", dashes=True, y_title="growth (log)", x_title="date", subtitle=SUB), "fig04-growth-leaps.png")
    # fig05: real chain against Black-Scholes in the same window
    eq = pd.DataFrame({"UPRO": O.after("UPRO"), "LEAPS d0.70, real chain": O.after(f"{PRIMARY_LEAPS}@REAL"), "LEAPS d0.70, Black-Scholes": O.after(f"{PRIMARY_LEAPS}@BS")})
    _save(charts.line(eq, title="The same LEAPS, priced by the real chain and by Black-Scholes with the VIX, 2010-2023", log=True, dashes=True, y_title="growth of $10,000 (log)", x_title="date",
                      subtitle=SUB + "; the slice alone"), "fig05-real-vs-bs.png")
    # fig06: the gates of each primary, as a table of check marks
    cols, cell, z = [*REQUIRED, "12m", "3m"], {}, {}
    for fam, g in s["gates"].items():
        key = f"{PRIMARY_MES if fam == 'MES' else PRIMARY_LEAPS + ' (real)'}"
        vals = [g["passes"][k] for k in REQUIRED] + [g["passes"].get("oos_block", False), g["passes"].get("forward_stress", False)]
        cell[key], z[key] = ["✓ pass" if v else "✗ fail" for v in vals], [1.0 if v else 0.0 for v in vals]
    names = list(z)
    _save(charts.heatmap(pd.DataFrame(z, index=cols).T.loc[names], title="The seven gates on the difference over UPRO, in the portfolio",
                         subtitle="Dark with ✓: pass; light with ✗: fail. The last two columns are monitoring only", text=pd.DataFrame(cell, index=cols).T.loc[names]), "fig06-gates.png")
    # fig07: wealth relative to SPY with UPRO (the vehicle that stays) and with the futures
    P = R["P|MAIN"]
    spy = P.spy_curve()
    rel = pd.DataFrame({"FINAL, UPRO / SPY": P.after("UPRO") / spy, "FINAL, MES 0.40% / SPY": P.after(PRIMARY_MES) / spy, "slice alone, UPRO / SPY": R["S|MAIN"].after("UPRO").reindex(spy.index) / spy})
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
    rows = [{"ruler": t, "vehicle": v, **{k: x for k, x in r.items() if k != "crises"}} for t, b in summary["rulers"].items() for v, r in b["rows"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "rulers.csv", index=False, float_format="%.8g")
    pd.DataFrame([{"kind": "carry_cost", "vehicle": v, "year": int(y), "value": x} for v, d in (("UPRO", summary["costs"]["upro_real"]), ("FUT3-040-d", summary["costs"]["FUT3-040-d"]["by_year"]),
                                                                                                ("FUT3-100-d", summary["costs"]["FUT3-100-d"]["by_year"])) for y, x in d.items()]).to_csv(RESULTS / "carry_cost.csv", index=False, float_format="%.8g")
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
