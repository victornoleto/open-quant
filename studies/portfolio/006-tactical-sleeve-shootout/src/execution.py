"""Study portfolio/006, addendum 2 (`addendum2.yaml`): the owner's account (55/45 GDE/RSST, LOGVOL at 30%) at the next open, at 15:30 market-on-close and at the next close.

`uv run python studies/portfolio/006-tactical-sleeve-shootout/src/execution.py` writes results/execution.json and results/execution.md. The account, the prices and the
bootstrap are run.py's (loaded, not copied); the 15:30 decision is study trend-sleeve/014's `execution.py`. Nothing here writes to the database.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
STUDIES = STUDY.parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# 014's execution first: it imports 014's own `run` and `adaptive` by name from its folder
E = _load("execution_014", STUDIES / "trend-sleeve/014-adaptive-trend" / "src" / "execution.py")
R6 = _load("run_006", HERE / "run.py")
S = R6.S

from oq_data import store  # noqa: E402
from oq_tools.tactical.core_sleeve import simulate_account  # noqa: E402

ADD = yaml.safe_load((STUDY / "addendum2.yaml").read_text())
CAND, TARGET = ADD["candidate"]["rule"], float(ADD["candidate"]["weight"])
OFF = R6.OFF[CAND]
WIN = {k: (pd.Timestamp(str(v["from"])), pd.Timestamp(str(v["to"]))) for k, v in ADD["windows"].items()}
FILLS = {"D1_CLOSE": ("close", 1, "close"), "D1_OPEN": ("close", 0, "next_open"), "T1530_MOC": ("1530", 0, "close"), "SAME_CLOSE": ("close", 0, "close")}


def real_opens(O: pd.DataFrame, C: pd.DataFrame) -> pd.DataFrame:
    """LOGVOL's legs with real opens: level x (open / close) of the fund's own bar that day; the other columns as given."""
    O = O.copy()
    for col, sym in (("T:TQQQ", "TQQQ"), ("T:TMF", "TMF")):
        b = store.bars(sym, provider="yfinance")[["o", "c"]].dropna()
        ratio = (b["o"] / b["c"]).reindex(C.index)
        O[col] = np.where(ratio.notna() & (ratio > 0), C[col] * ratio, C[col])
    return O


def decided_1530(w, intra: dict) -> pd.DataFrame:
    """LOGVOL's decided frame with the 15:30 decision on the intraday sessions and the close decision before them."""
    fund, tmf = E.decided_real(w.w14, E.RULES[CAND], intra["ndx_x"], intra["tmf_x"])
    d = w.dec[CAND].copy()
    days = d.index.intersection(fund.index[fund.index >= intra["days"][0]])
    d.loc[days, "T:TQQQ"] = fund.loc[days].to_numpy()
    d.loc[days, "T:TMF"] = tmf.loc[days].to_numpy()
    d.loc[days, "T:CASH"] = 1.0 - d.loc[days, "T:TQQQ"] - d.loc[days, "T:TMF"]
    return d


def account(w, decided: pd.DataFrame, O, C, *, delay: int, exec_: str, start, end, cost_mult: float = 1.0):
    A = R6.ACC
    W = S.held(decided, C.index, delay=delay, off=OFF)
    return simulate_account(R6.CORE, W, O, C, target=TARGET, transfer=A["transfer"], band=A["band"], contrib=A["contrib"], contrib_mode=A["contrib_mode"],
                            core_band=A["core_band"], exec=exec_, cost=A["cost"] * cost_mult, min_change=A["min_change"], tax_rate=A["tax_rate"], initial=A["initial"],
                            start=start, end=end), W


def row(w, res, W: pd.DataFrame, start, end) -> dict:
    s = R6.st(w, res, "real")
    x = W.loc[start:end]
    years = (x.index[-1] - x.index[0]).days / 365.25
    trades = int((x.diff().abs().max(axis=1).iloc[1:] > R6.ACC["min_change"]).sum())
    return {"cagr": s["cagr"], "irr": s["irr"], "max_dd": s["max_dd"], "worst_year": s["worst_year"], "sharpe": s["sharpe"], "sleeve_trades_year": trades / years,
            "start": str(res.net.unit.index[0].date()), "end": str(res.net.unit.index[-1].date())}


def slice_by_year(w, intra: dict) -> dict:
    """The slice alone (study trend-sleeve/014's real panel, 10 bps, no tax): each calendar year's wealth ratio of D1_OPEN over D1_CLOSE, and of SAME_CLOSE over T1530_MOC."""
    cfg = E.RULES[CAND]
    f, t = E.decided_real(w.w14, cfg)
    ro = E.real_returns(w.w14, f, t, fill="open", delay=1, bp=E.RUN.PAGE_BP)
    rc = E.real_returns(w.w14, f, t, fill="close", delay=1, bp=E.RUN.PAGE_BP)
    f3, t3 = E.decided_real(w.w14, cfg, intra["ndx_x"], intra["tmf_x"])
    rs = E.real_returns(w.w14, f, t, fill="close", delay=0, bp=E.RUN.PAGE_BP, days=intra["days"])
    rm = E.real_returns(w.w14, f3, t3, fill="close", delay=0, bp=E.RUN.PAGE_BP, days=intra["days"])

    def by_year(a, b):
        return {str(k.year): float(v) for k, v in ((1 + a).groupby(a.index.year).prod() / (1 + b).groupby(b.index.year).prod()).set_axis(
            pd.to_datetime([f"{y}-12-31" for y in sorted(set(a.index.year))])).items()}

    return {"d1_open_over_d1_close": by_year(ro, rc), "same_close_over_t1530_moc": by_year(rs, rm)}


def main() -> None:
    w = R6.World()
    O, C = w.prices["real"]
    O = real_opens(O, C)
    intra = E.intraday_inputs(w.w14)
    if intra is None:
        raise SystemExit("the store has no 30m bars of QQQ, TQQQ and TMF: run study trend-sleeve/014's sync first (see its REPORT, Reproduce)")
    dec = {"close": w.dec[CAND], "1530": decided_1530(w, intra)}
    out: dict = {"intraday_first": str(intra["days"][0].date()), "windows": {}}
    units: dict = {}
    for wn, (a, b) in WIN.items():
        fills = ADD["windows"][wn]["fills"]
        rows = {}
        for f in fills:
            src, delay, ex = FILLS[f]
            res, W = account(w, dec[src], O, C, delay=delay, exec_=ex, start=a, end=b)
            rows[f] = row(w, res, W, a, b)
            units[(wn, f)] = res.net.unit
        for f in fills:
            if f != "D1_CLOSE":
                rows[f]["vs_d1_close"] = R6.p_over(w, units[(wn, f)], units[(wn, "D1_CLOSE")])
                rows[f]["gap_cagr"] = rows[f]["cagr"] - rows["D1_CLOSE"]["cagr"]
                rows[f]["dd_vs_d1_close"] = rows[f]["max_dd"] - rows["D1_CLOSE"]["max_dd"]
        out["windows"][wn] = rows
    a, b = WIN["REAL"]
    out["open_cost"] = {}
    for m in ADD["costs"]["open_stress"]:
        res, W = account(w, dec["close"], O, C, delay=0, exec_="next_open", start=a, end=b, cost_mult=m)
        out["open_cost"][f"D1_OPEN@{m}x"] = row(w, res, W, a, b)
    out["slice_by_year"] = slice_by_year(w, intra)
    ref = json.loads((STUDY / "results" / "summary.json").read_text())["objective"]["rows"][f"{CAND}|{TARGET:g}"]
    out["identity"] = {"d1_close_real_cagr": out["windows"]["REAL"]["D1_CLOSE"]["cagr"], "summary_cagr_real": ref["cagr_real"],
                       "abs_diff": abs(out["windows"]["REAL"]["D1_CLOSE"]["cagr"] - ref["cagr_real"])}
    out = R6.plain(out)
    I = out["windows"]["INTRA"]
    R = out["windows"]["REAL"]

    def dd_ok(f):
        return I[f]["dd_vs_d1_close"] >= -0.02 and (f not in R or R[f]["dd_vs_d1_close"] >= -0.02)

    qual = [f for f in ("D1_OPEN", "T1530_MOC") if I[f]["gap_cagr"] > 0 and I[f]["vs_d1_close"]["p"] >= 0.95 and dd_ok(f)]
    out["decision"] = {"qualified": qual, "fill": max(qual, key=lambda f: I[f]["cagr"]) if qual else None,
                       "drawdown_ok": {f: dd_ok(f) for f in ("D1_OPEN", "T1530_MOC")},
                       "note": None if qual else "no fill beats D1_CLOSE at P 0.95: the data do not separate them; the owner picks among the fills that pass the drawdown clause"}
    out["hypotheses"] = {"H9": I["D1_OPEN"]["gap_cagr"] > 0 and I["D1_OPEN"]["vs_d1_close"]["p"] >= 0.95,
                         "H10": I["T1530_MOC"]["gap_cagr"] > 0 and I["T1530_MOC"]["vs_d1_close"]["p"] >= 0.95,
                         "H11": out["open_cost"]["D1_OPEN@6x"]["cagr"] > R["D1_CLOSE"]["cagr"]}
    (R6.RESULTS / "execution.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    (R6.RESULTS / "execution.md").write_text(tables(out))
    print(json.dumps({"hypotheses": out["hypotheses"], "decision": out["decision"]["fill"], "identity": out["identity"]["abs_diff"]}))


def tables(s: dict) -> str:
    pc = lambda x, d=2: f"{100 * x:.{d}f}%"  # noqa: E731
    out = (f"# portfolio/006 addendum 2: the account's execution\n\nGenerated by src/execution.py (results/execution.json). The account: 55% GDE / 45% RSST, {CAND} at "
           f"{TARGET:.0%}, 5 bps, the single 15% tax. SAME_CLOSE trades at the close it reads: an optimistic bound, not a fill.\n\n")
    for wn, rows in s["windows"].items():
        t = [{"fill": f, "window": f"{r['start']} to {r['end']}", "CAGR after tax": pc(r["cagr"]), "IRR": pc(r["irr"]), "max DD": pc(r["max_dd"], 1),
              "worst year": pc(r["worst_year"], 1), "sleeve trades/yr": f"{r['sleeve_trades_year']:.1f}",
              "gap vs D1_CLOSE (pts)": "—" if "gap_cagr" not in r else f"{100 * r['gap_cagr']:+.2f}",
              "P(above D1_CLOSE)": "—" if "vs_d1_close" not in r else f"{r['vs_d1_close']['p']:.3f}",
              "DD vs D1_CLOSE (pts)": "—" if "dd_vs_d1_close" not in r else f"{100 * r['dd_vs_d1_close']:+.1f}"} for f, r in rows.items()]
        out += f"### {wn}\n\n" + R6.markdown_table(t, list(t[0])) + "\n\n"
    t = [{"fill": k, "CAGR after tax": pc(r["cagr"]), "max DD": pc(r["max_dd"], 1)} for k, r in s["open_cost"].items()]
    out += "### D1_OPEN at higher cost (REAL)\n\n" + R6.markdown_table(t, list(t[0])) + "\n\n"
    d = s["decision"]
    out += (f"Decision: {d['fill'] or 'none qualifies'} ({d['note'] or 'by the registered rule'}); drawdown clause: {d['drawdown_ok']}. Hypotheses: {s['hypotheses']}. "
            f"Identity: D1_CLOSE on REAL against summary.json, |diff| {s['identity']['abs_diff']:.1e}.\n")
    return out


if __name__ == "__main__":
    main()
