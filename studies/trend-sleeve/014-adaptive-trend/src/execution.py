"""Study trend-sleeve/014, addendum 2 (`addendum2.yaml`): the fill ladder, the cost of the open and the 15:30 decision, for ADAPTIVE and LOGVOL.

`uv run python studies/trend-sleeve/014-adaptive-trend/src/execution.py` writes results/execution.json and results/execution.md. It reuses run.py's panels, rulers and swap rule
(imported, not copied) and adaptive.py's machine; the 15:30 decision is `machine_at` below. Nothing here writes to the database.
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive as A  # noqa: E402
import run as RUN  # noqa: E402

from oq_data import store  # noqa: E402

ADD2 = yaml.safe_load((A.STUDY / "addendum2.yaml").read_text())
RULES = {"ADAPTIVE": A.DEFAULTS, "LOGVOL": RUN.LOGVOL}
CLOSE_LAGS = {"SAME_CLOSE": 0, "D1_CLOSE": 1, "D2_CLOSE": 2, "D3_CLOSE": 3}
REAL_FILLS = {"SAME_CLOSE": ("close", 0), "D1_OPEN": ("open", 1), "D1_CLOSE": ("close", 1), "D2_OPEN": ("open", 2), "D2_CLOSE": ("close", 2), "D3_CLOSE": ("close", 3)}
NY = "America/New_York"


# ---- the 15:30 decision ----------------------------------------------------------------------------------------------

def _gather(panel: np.ndarray, K: int) -> np.ndarray:
    """Row t of column t mod K."""
    t = np.arange(panel.shape[0])
    return panel[t, t % K]


def _replaced(px: np.ndarray, x: np.ndarray, K: int) -> np.ndarray:
    """K columns of `px`; column j has px_t replaced by x_t on the rows t = j mod K. A window shorter than K that ends at row t then sees x_t and the true closes before it."""
    P = np.repeat(px[:, None], K, axis=1)
    t = np.arange(len(px))
    P[t, t % K] = x
    return P


def machine_at(px: pd.Series, x: pd.Series, **kw) -> pd.DataFrame:
    """The rule decided at an intraday price: on each session t the inputs read the closes up to t - 1 and `x` as t's price (where `x` is missing, the close), and the state is carried
    from the previous intraday decision (the dip's entry and the stop read `x` too). With `x` equal to the close it is `adaptive.machine` exactly (a test checks it). Returns `state`,
    `size`, `fund` and the input flags. Limit: the Wilder RSI's memory reaches back past K rows where an earlier row is replaced too; its weight there is (1 - 1/n)^K, under 1e-11."""
    p = A._params(kw)
    c = px.to_numpy(float)
    xv = x.reindex(px.index).to_numpy(float)
    xv = np.where(np.isfinite(xv) & (xv > 0), xv, c)
    K = int(max(p["sma"] + p["rising"], p["vol_l"], p["mom_n"])) + 10      # longer than every window the decision at t reads
    P = _replaced(c, xv, K)
    avg = _gather(A._sma(P, p["sma"]), K)
    avg_prev = A._sma(c[:, None], p["sma"])[:, 0]                        # the SMA `rising` sessions earlier only reads closes before t
    avg_up = avg > A._shift(avg_prev[:, None], p["rising"])[:, 0]
    roc = xv / A._shift(c[:, None], p["mom_n"])[:, 0] - 1
    rsi = _gather(A._rsi(P, p["rsi_len"]), K)
    size = _gather(A.sizing_panel(P, [p] * K), K)
    vol = {k: _gather(A._vol(P, p[k], log=bool(p["vol_log"])), K) for k in ("vol_s", "vol_l", "crisis_n")}
    ready = ~np.isnan(avg) & (~np.isnan(roc) if p["use_mom"] else True)
    buy = (xv > avg * (1 + p["band"])) & ((not p["use_mom"]) | (roc > p["mom"]))
    sell = (xv < avg * (1 - p["band"])) | (bool(p["use_mom"]) & (roc < -p["mom"]))
    low_rsi = rsi < p["rsi_buy"]
    T = len(c)
    state = np.zeros(T, np.int8)
    stop_hit = np.zeros(T, bool)
    s, entry = A.OFF, 0.0
    for t in range(T):
        new = s
        if s == A.ON and sell[t]:
            new = A.OFF
        if s != A.ON and buy[t]:
            new = A.ON
        if s == A.DIP and not buy[t] and xv[t] / (entry if entry > 0 else 1.0) - 1 <= -p["stop"]:
            new = A.OFF
            stop_hit[t] = True
        if s == A.OFF and not buy[t] and p["use_dip"] and low_rsi[t] and avg_up[t]:
            new, entry = A.DIP, xv[t]
        if not ready[t]:
            new = A.OFF
        s = new
        state[t] = s
    fund = np.where(state != A.OFF, size, 0.0)
    crisis = vol["crisis_n"] > p["crisis"]
    return pd.DataFrame({"state": state, "size": size, "fund": fund, "buy": buy, "sell": sell, "dip_trigger": low_rsi & avg_up, "stop_hit": stop_hit, "crisis": crisis,
                         "half": size == 0.5}, px.index)


def band_state_at(px: pd.Series, x: pd.Series, n: int, band: float) -> pd.Series:
    """`adaptive.band_state` decided at an intraday price `x` (the SMA reads the closes up to t - 1 and x_t; the state is carried from the previous intraday decision)."""
    c = px.to_numpy(float)
    xv = x.reindex(px.index).to_numpy(float)
    xv = np.where(np.isfinite(xv) & (xv > 0), xv, c)
    K = n + 10
    avg = _gather(A._sma(_replaced(c, xv, K), n), K)
    out = np.zeros(len(c), np.int8)
    s = 0
    for t in range(len(c)):
        s = 0 if np.isnan(avg[t]) else (1 if xv[t] > avg[t] * (1 + band) else (0 if xv[t] < avg[t] * (1 - band) else s))
        out[t] = s
    return pd.Series(out, px.index)


# ---- the intraday prices -----------------------------------------------------------------------------------------------

def _bars_ny(sym: str) -> pd.DataFrame | None:
    """The 30m bars of `sym` (Alpaca, adjusted) on New York time; None when the store has none."""
    try:
        b = store.bars(sym, "30m", provider="alpaca")
    except Exception:                                     # the store raises when it has no such series: the 15:30 rows are then reported as not measured
        return None
    if b is None or b.empty:
        return None
    ts = pd.DatetimeIndex(b.index if "ts" not in b else b["ts"])
    return b.set_axis((ts.tz_localize("UTC") if ts.tz is None else ts).tz_convert(NY))


def half_days(qqq: pd.DataFrame) -> pd.DatetimeIndex:
    """The 13:00 closes (the day after Thanksgiving, July 3, December 24): QQQ's 15:00 bar trades under a tenth of its median volume, an after-hours bar."""
    hm = qqq.index.strftime("%H:%M")
    v = qqq["v"][hm == "15:00"]
    return pd.DatetimeIndex(v[v < 0.1 * v.median()].index.date)


def intraday(b: pd.DataFrame, half: pd.DatetimeIndex) -> pd.DataFrame:
    """The 15:30 ET price (the close of the bar that starts at 15:00) and the session's last 30m close, by session date; a half day has no 15:30 price and closes at 13:00."""
    day = pd.DatetimeIndex(b.index.date)
    hm = b.index.strftime("%H:%M")
    keep = ~(day.isin(half) & (hm >= "13:00"))
    b, day, hm = b[keep], day[keep], hm[keep]
    last = b["c"].groupby(day).last()
    p1530 = b["c"][hm == "15:00"].groupby(day[hm == "15:00"]).last()
    return pd.DataFrame({"p1530": p1530, "last": last})


def intraday_inputs(w) -> dict | None:
    """The ^NDX and TMF prices at 15:30 and the split of each fund's day at 15:30, on the sessions all three symbols have; None without the bars."""
    raw = {s: _bars_ny(s) for s in ("QQQ", "TQQQ", "TMF")}
    if any(v is None for v in raw.values()):
        return None
    half = half_days(raw["QQQ"])
    q, tq, tm = (intraday(raw[s], half) for s in ("QQQ", "TQQQ", "TMF"))
    days = q.index.intersection(tq.index).intersection(tm.index)
    days = days[days.isin(w.real.idx)]
    if len(days) == 0:
        return None

    def at_1530(level: pd.Series, iq: pd.DataFrame) -> pd.Series:
        """level of t-1 x (15:30 of t / last 30m close of t-1), on the intraday sessions; NaN where t has no 15:00 bar."""
        prev_last = iq["last"].shift()
        ratio = (iq["p1530"] / prev_last).reindex(days)
        lv = level.reindex(level.index.union(days)).ffill()
        return lv.shift().reindex(days) * ratio

    ndx_x = at_1530(w.ndx, q)
    tmf_x = at_1530(w.real.tmf_level, tm)
    split = {}
    for name, iq, legs in (("fund", tq, w.real.fund), ("tmf", tm, w.real.tmf)):
        after = (iq["last"] / iq["p1530"] - 1).reindex(days)
        r = legs["r"].reindex(days)
        to = (1 + r) / (1 + after) - 1
        split[name] = pd.DataFrame({"to": to, "after": after}).fillna({"to": r, "after": 0.0})
    track = (w.ndx.shift().reindex(days) * (q["last"] / q["last"].shift()).reindex(days) / w.ndx.reindex(days) - 1).dropna()
    return {"days": days, "ndx_x": ndx_x, "tmf_x": tmf_x, "split": split, "missing_1530": int(ndx_x.isna().sum()), "half_days": int(days.isin(half).sum()),
            "proxy_at_close": {"mean_abs": float(track.abs().mean()), "p99_abs": float(track.abs().quantile(0.99))}}


# ---- the account on the real panel ------------------------------------------------------------------------------------

def decided_real(w, cfg: dict, ndx_x: pd.Series | None = None, tmf_x: pd.Series | None = None) -> tuple[pd.Series, pd.Series]:
    """The fund and TMF weights decided on the real panel's sessions: at the close, or at 15:30 where `ndx_x` and `tmf_x` are given."""
    p = w.real
    sig = p.sig
    if ndx_x is None:
        fund = A.machine(sig, **{k: v for k, v in cfg.items() if k in A.DEFAULTS})["fund"]
        on = A.band_state(p.tmf_level, 200, cfg["tmf_band"])
    else:
        fund = machine_at(sig, ndx_x, **{k: v for k, v in cfg.items() if k in A.DEFAULTS})["fund"]
        on = band_state_at(p.tmf_level, tmf_x, 200, cfg["tmf_band"])
    fund = fund.reindex(fund.index.union(p.idx)).ffill().reindex(p.idx).fillna(0.0)
    on = on.reindex(on.index.union(p.idx)).ffill().reindex(p.idx).fillna(0.0)
    return fund, (1 - fund) * on * float(cfg["use_tmf"])


def real_returns(w, fund: pd.Series, tmf: pd.Series, *, fill: str, delay: int, bp: float, days: pd.DatetimeIndex | None = None, split: dict | None = None) -> pd.Series:
    """The daily returns on REAL (or on `days`): delay 0 trades at the decision's own price (the close, or 15:30 with `split`), through adaptive.account."""
    p = w.real
    idx = p.idx if days is None else days
    W = np.stack([fund.reindex(idx).to_numpy(), tmf.reindex(idx).to_numpy()], axis=-1)[:, None, :]
    if delay == 0:                                        # tgt[s] = W[s]: the weights decided on s are held from s on
        W = np.concatenate([W[1:], W[-1:]])
        delay = 1
    rc = p.cash.reindex(idx).to_numpy()[:, None]
    if split is not None:
        G = np.stack([split["fund"]["to"].reindex(idx).to_numpy(), split["tmf"]["to"].reindex(idx).to_numpy()], -1)[:, None, :]
        I = np.stack([split["fund"]["after"].reindex(idx).to_numpy(), split["tmf"]["after"].reindex(idx).to_numpy()], -1)[:, None, :]
        out = A.account(W, None, rc, fill="open", delay=delay, bp=bp, gap=G, intra=I)
    elif fill == "open":
        G = np.stack([p.fund["gap"].reindex(idx).to_numpy(), p.tmf["gap"].reindex(idx).to_numpy()], -1)[:, None, :]
        I = np.stack([p.fund["intra"].reindex(idx).to_numpy(), p.tmf["intra"].reindex(idx).to_numpy()], -1)[:, None, :]
        out = A.account(W, None, rc, fill="open", delay=delay, bp=bp, gap=G, intra=I)
    else:
        R = np.stack([p.fund["r"].reindex(idx).to_numpy(), p.tmf["r"].reindex(idx).to_numpy()], -1)[:, None, :]
        out = A.account(W, R, rc, fill="close", delay=delay, bp=bp)
    return pd.Series(out[:, 0], idx)


def row(r: pd.Series, fund: pd.Series) -> dict:
    s = A.stats(r)
    return {"cagr": s["cagr"], "mdd": s["mdd"], "trades": A.trades_per_year(fund.loc[r.index[0]:r.index[-1]]), "start": s["start"], "end": s["end"]}


def ladder_real(w, intra: dict | None) -> dict:
    out: dict = {}
    for name, cfg in RULES.items():
        fund, tmf = decided_real(w, cfg)
        lad = {f: row(real_returns(w, fund, tmf, fill=k, delay=d, bp=RUN.PAGE_BP), fund) for f, (k, d) in REAL_FILLS.items()}
        for f in lad:
            lad[f]["gap_to_d1_open"] = lad[f]["cagr"] - lad["D1_OPEN"]["cagr"]
        lad["SAME_CLOSE"]["note"] = "optimistic bound: trades at the close it reads"
        cost = {f"{f}@{b}": row(real_returns(w, fund, tmf, fill="open", delay=d, bp=b / 10_000), fund) for f, d in (("D1_OPEN", 1), ("D2_OPEN", 2)) for b in ADD2["costs"]["open_stress_bps"]}
        out[name] = {"REAL": lad, "open_cost": cost}
        if intra is not None:
            days = intra["days"]
            sub = {f: row(real_returns(w, fund, tmf, fill=k, delay=d, bp=RUN.PAGE_BP, days=days), fund) for f, (k, d) in REAL_FILLS.items()}
            f30, t30 = decided_real(w, cfg, intra["ndx_x"], intra["tmf_x"])
            sub["T1530_MOC"] = row(real_returns(w, f30, t30, fill="close", delay=0, bp=RUN.PAGE_BP, days=days), f30)
            sub["T1530"] = row(real_returns(w, f30, t30, fill="open", delay=0, bp=RUN.PAGE_BP, days=days, split=intra["split"]), f30)
            for f in sub:
                sub[f]["gap_to_d1_open"] = sub[f]["cagr"] - sub["D1_OPEN"]["cagr"]
            out[name]["REAL_INTRA"] = sub
            out[name]["flips"] = flips(w, cfg, intra)
    return out


def flips(w, cfg: dict, intra: dict) -> dict:
    """How often the 15:30 decision differs from the close decision on the intraday sessions: the fund weight, the TMF state and each input."""
    kw = {k: v for k, v in cfg.items() if k in A.DEFAULTS}
    days = intra["days"]
    a = machine_at(w.real.sig, w.real.sig, **kw).reindex(days)            # the close decision, through the same function (equal to adaptive.machine)
    b = machine_at(w.real.sig, intra["ndx_x"], **kw).reindex(days)
    ta = A.band_state(w.real.tmf_level, 200, cfg["tmf_band"]).reindex(days)
    tb = band_state_at(w.real.tmf_level, intra["tmf_x"], 200, cfg["tmf_band"]).reindex(days)
    years = (days[-1] - days[0]).days / 365.25
    out = {"sessions": int(len(days)), "years": years}
    for k in ("fund", "state", "buy", "sell", "dip_trigger", "stop_hit", "half", "crisis"):
        d = (a[k] != b[k])
        out[k] = {"share": float(d.mean()), "per_year": float(d.sum() / years), "n": int(d.sum())}
    d = ta != tb
    out["tmf_state"] = {"share": float(d.mean()), "per_year": float(d.sum() / years), "n": int(d.sum())}
    out["stop_events"] = {"close": int(a["stop_hit"].sum()), "t1530": int(b["stop_hit"].sum())}
    out["crisis_days"] = {"close": int(a["crisis"].sum()), "t1530": int(b["crisis"].sum())}
    return out


# ---- the rulers ---------------------------------------------------------------------------------------------------------

def decision_at(w, R, cand: str, lag: int, variants: list[str]) -> dict:
    """run.decision_block's swap rule for `cand` with every rule (the base, the candidate, the PBO's columns) at `lag`."""
    R7 = RUN.r007()
    blk, c = RUN.ruler_rows(R, w, ["BASE", "TAT-NDXDIP-MACRO", cand], lag=lag, compose=True)
    cols = ["BASE", cand, *variants]
    gross = {n: (c["cs"][n] if n in c["cs"] else R.curves(f"{n}|{lag}", R7.C20.compose(RUN.held(R, w, n, lag), R7.BASE_F, RUN.SLICE_W))).gross for n in cols}
    mat = np.column_stack([gross[n].pct_change().fillna(0.0).to_numpy() for n in cols])
    g = RUN.gates_of(R7.C17.diff_equity(c["cs"][cand].gross, c["cs"]["BASE"].gross),
                     lambda m: R7.C17.diff_equity(R.pre(f"{cand}|{lag}", c["wts"][cand], cost=RUN.COST * m), R.pre(f"BASE|{lag}", c["wts"]["BASE"], cost=RUN.COST * m)), mat)
    r = blk["rows"][cand]
    d = R7.C21.decide({"p_cagr": r["vs_base"]["p"], "gates": {k: g["passes"][k] for k in RUN.RULE["gates"]}, "mdd_gap": r["delta_mdd"]}, RUN.RULE)
    sw = {n: R7.switches_per_year(c["wts"][n]) for n in ("BASE", cand)}
    return {"rows": blk["rows"], "window": blk["window"], "decision": d, "gates": g["passes"], "pbo": g["detail"]["pbo"], "bootstrap_ci": g["detail"]["bootstrap_ci"], "walk_forward": g["detail"]["walk_forward"], "switches": sw}


def rulers(w, intra: dict | None) -> dict:
    variants = [*A.ABLATIONS, *A.oat()]
    out: dict = {"P_MAIN": {}, "S_MAIN": {}}
    s_main = RUN.s_ruler(w, "S|MAIN", str(RUN.WIN["MAIN"]["from"]))
    for f, lag in CLOSE_LAGS.items():
        out["P_MAIN"][f] = {n: decision_at(w, w.p_main, n, lag, variants) for n in RULES}
        blk, c = RUN.ruler_rows(s_main, w, ["BASE", "TAT-NDXDIP-MACRO", *RULES], lag=lag, compose=False)
        blk["switches"] = {n: RUN.r007().switches_per_year(c["wts"][n]) for n in RULES}
        out["S_MAIN"][f] = blk
    if intra is not None:
        start = str(intra["days"][0].date())
        R = RUN.p_ruler(w, start, None, "P|INTRA")
        out["P_INTRA"] = {}
        for n, cfg in RULES.items():
            base_dec = w.decided[n]
            f30, t30 = decided_real(w, cfg, intra["ndx_x"], intra["tmf_x"])
            d30 = base_dec.copy()
            days = d30.index.intersection(f30.index[f30.index >= intra["days"][0]])
            d30.loc[days, "TQQQ"] = f30.loc[days]
            d30.loc[days, "TMF"] = t30.loc[days]
            d30.loc[days, "CASH"] = 1 - f30.loc[days] - t30.loc[days]
            w.decided[f"{n}@1530"] = d30
            rows = {}
            for tag, name, lag in (("SAME_CLOSE", n, 0), ("T1530_MOC", f"{n}@1530", 0), ("D1_CLOSE", n, 1)):
                blk, _ = RUN.ruler_rows(R, w, ["BASE", name], lag=lag, compose=True)
                rows[tag] = blk["rows"][name] | {"base": blk["rows"]["BASE"]}
            out["P_INTRA"][n] = {"window": [start, str(R.idx[-1].date())], "rows": rows}
    return out


# ---- the hypotheses and the tables ------------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    b = ADD2["bars"]
    h: dict = {}
    lad = {n: s["ladder"][n]["REAL"] for n in RULES}
    exe = ("D1_OPEN", "D1_CLOSE", "D2_OPEN", "D2_CLOSE", "D3_CLOSE")
    h["H11"] = {"pass": all(lad[n][f]["cagr"] > b["h11"]["hold_cagr"] and lad[n][f]["mdd"] > b["h11"]["mdd_floor"] for n in RULES for f in exe),
                "worst": {n: {"cagr": min(lad[n][f]["cagr"] for f in exe), "mdd": min(lad[n][f]["mdd"] for f in exe)} for n in RULES}}
    pm = s["rulers"]["P_MAIN"]
    h["H12"] = {"pass": all(pm[f]["ADAPTIVE"]["decision"]["swap"] for f in ("D1_CLOSE", "D2_CLOSE", "D3_CLOSE")),
                "swap": {f: {n: pm[f][n]["decision"]["swap"] for n in RULES} for f in CLOSE_LAGS}}
    if "flips" in s["ladder"]["ADAPTIVE"]:
        fl = s["ladder"]["ADAPTIVE"]["flips"]["fund"]["share"]
        sub = s["ladder"]["ADAPTIVE"]["REAL_INTRA"]
        gap = sub["T1530_MOC"]["cagr"] - sub["D1_OPEN"]["cagr"]
        h["H13"] = {"pass": fl <= b["h13"]["flip_share_max"] and abs(gap) <= b["h13"]["cagr_gap_max"], "flip_share": fl, "moc_minus_d1_open": gap}
    else:
        h["H13"] = {"pass": None, "note": "not judged: the store has no 30m bars of QQQ, TQQQ and TMF"}
    br = {}
    for n in RULES:
        L = lad[n]
        br[n] = {"D1_OPEN": min(L["SAME_CLOSE"]["cagr"], L["D1_CLOSE"]["cagr"]) <= L["D1_OPEN"]["cagr"] <= max(L["SAME_CLOSE"]["cagr"], L["D1_CLOSE"]["cagr"]),
                 "D2_OPEN": min(L["D1_CLOSE"]["cagr"], L["D2_CLOSE"]["cagr"]) <= L["D2_OPEN"]["cagr"] <= max(L["D1_CLOSE"]["cagr"], L["D2_CLOSE"]["cagr"])}
    h["H14"] = {"pass": all(all(v.values()) for v in br.values()), **br}
    c = {n: s["ladder"][n]["open_cost"]["D1_OPEN@10"]["cagr"] - s["ladder"][n]["open_cost"]["D1_OPEN@30"]["cagr"] for n in RULES}
    h["H15"] = {"pass": all(v < b["h15"]["cost_max"] for v in c.values()), "cost_10_to_30": c}
    return h


def pc(x, d=2):
    return "—" if x is None else f"{100 * x:.{d}f}%"


def pp(x, d=2):
    return "—" if x is None else f"{100 * x:+.{d}f}"


def tables(s: dict) -> str:
    md = RUN.markdown_table
    out = "# trend-sleeve/014 addendum 2: execution\n\nGenerated by src/execution.py (results/execution.json). SAME_CLOSE trades at the close it reads: an optimistic bound, not a fill.\n\n"
    out += "### Hypotheses\n\n" + md([{"hypothesis": k, "verdict": {True: "holds", False: "falls", None: "not judged"}[v["pass"]], "detail": json.dumps({a: b for a, b in v.items() if a != "pass"})[:300]} for k, v in s["hypotheses"].items()], ["hypothesis", "verdict", "detail"]) + "\n\n"
    for n in RULES:
        L = s["ladder"][n]
        for panel in ("REAL", "REAL_INTRA"):
            if panel not in L:
                continue
            rows = [{"fill": f, "window": f"{v['start']} to {v['end']}", "CAGR": pc(v["cagr"]), "max DD": pc(v["mdd"], 1), "trades/yr": f"{v['trades']:.1f}", "gap to D1_OPEN (pts)": pp(v["gap_to_d1_open"])} for f, v in L[panel].items()]
            out += f"### {n}, {panel} (10 bps a side, no tax)\n\n" + md(rows, list(rows[0])) + "\n\n"
        rows = [{"fill @ bps a side": k, "CAGR": pc(v["cagr"]), "max DD": pc(v["mdd"], 1)} for k, v in L["open_cost"].items()]
        out += f"### {n}, the cost of the open (REAL)\n\n" + md(rows, list(rows[0])) + "\n\n"
        if "flips" in L:
            fl = L["flips"]
            rows = [{"input": k, "sessions that differ": v["n"], "share": f"{100 * v['share']:.2f}%", "a year": f"{v['per_year']:.1f}"} for k, v in fl.items() if isinstance(v, dict) and "share" in v]
            out += f"### {n}, the 15:30 decision against the close decision ({fl['sessions']} sessions)\n\n" + md(rows, list(rows[0])) + f"\n\nStop exits: {fl['stop_events']['close']} at the close, {fl['stop_events']['t1530']} at 15:30. Crisis-exit sessions: {fl['crisis_days']['close']} and {fl['crisis_days']['t1530']}.\n\n"
    for tag in ("P_MAIN", "S_MAIN"):
        rows = []
        for f, blk in s["rulers"][tag].items():
            for n in RULES:
                r = (blk[n]["rows"][n] if tag == "P_MAIN" else blk["rows"][n])
                base = (blk[n]["rows"]["BASE"] if tag == "P_MAIN" else blk["rows"]["BASE"])
                sw = blk[n]["switches"][n] if tag == "P_MAIN" else blk["switches"][n]
                d1 = (s["rulers"][tag]["D1_CLOSE"][n]["rows"][n] if tag == "P_MAIN" else s["rulers"][tag]["D1_CLOSE"]["rows"][n])["cagr"]
                row_ = {"fill": f, "rule": n, "CAGR after tax": pc(r["cagr"]), "max DD": pc(r["mdd"], 1), "switches/yr": f"{sw:.1f}", "gap to D1_CLOSE (pts)": pp(r["cagr"] - d1),
                        "base CAGR (same fill)": pc(base["cagr"]), "gap vs base (pts)": pp(r["vs_base"]["gap"]), "P(above base)": f"{r['vs_base']['p']:.3f}", "DD vs base (pts)": pp(r["delta_mdd"], 1),
                        "gap vs TAT (pts)": pp(r.get("vs_tat", {}).get("gap")), "P(above TAT)": "—" if "vs_tat" not in r else f"{r['vs_tat']['p']:.3f}"}
                if tag == "P_MAIN":
                    d = blk[n]["decision"]
                    row_["swap rule"] = "swap" if d["swap"] else f"no ({', '.join(d['failed'])})"
                    row_["PBO"] = f"{blk[n]['pbo']:.3f}"
                rows.append(row_)
        out += f"### Ruler {tag[0]} on MAIN, close fills (5 bps, after the 15% tax; the base at the same fill)\n\n" + md(rows, list(rows[0])) + "\n\n"
    if "P_INTRA" in s["rulers"]:
        rows = []
        for n, blk in s["rulers"]["P_INTRA"].items():
            for f, r in blk["rows"].items():
                rows.append({"rule": n, "fill": f, "window": f"{blk['window'][0]} to {blk['window'][1]}", "CAGR after tax": pc(r["cagr"]), "max DD": pc(r["mdd"], 1), "base CAGR (same fill)": pc(r["base"]["cagr"]),
                             "gap vs base (pts)": pp(r["vs_base"]["gap"]), "P(above base)": f"{r['vs_base']['p']:.3f}", "DD vs base (pts)": pp(r["delta_mdd"], 1)})
        out += "### Ruler P on the intraday window\n\n" + md(rows, list(rows[0])) + "\n"
    return out


def main() -> None:
    w = RUN.World()
    import time
    RUN.rulers_block(w, time.time())                    # sets w.decided, w.funds and w.p_main as the main run does
    w.decided["LOGVOL"] = RUN.adaptive_decided(w, RUN.LOGVOL)
    intra = intraday_inputs(w)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        s = {"intraday": None if intra is None else {"first": str(intra["days"][0].date()), "last": str(intra["days"][-1].date()), "sessions": len(intra["days"]), "missing_1530": intra["missing_1530"],
                                               "half_days": intra["half_days"], "proxy_at_close": intra["proxy_at_close"]},
             "ladder": ladder_real(w, intra), "rulers": rulers(w, intra)}
    s = RUN._plain(s)
    s["hypotheses"] = RUN._plain(hypotheses(s))
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    (RUN.RESULTS / "execution.json").write_text(json.dumps(s, indent=1, allow_nan=False) + "\n")
    (RUN.RESULTS / "execution.md").write_text(tables(s))
    print(json.dumps(s["verdicts"]))


if __name__ == "__main__":
    main()
