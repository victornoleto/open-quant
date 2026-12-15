"""Study portfolio/006, addendum 3 (`addendum3.yaml`): the seven rules on the Nasdaq-100 and on the S&P 500, each beside the index held and its 3x fund held.

`uv run python studies/portfolio/006-tactical-sleeve-shootout/src/indices.py` writes results/indices.json, results/indices.md and assets/fig04 to fig08; `--tables` rewrites the
table from the JSON with no run. The rules, the prices and the account are run.py's (loaded, not copied). Nothing here writes to the database.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as R  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.report import charts  # noqa: E402

S = R.S
ADD = yaml.safe_load((R.STUDY / "addendum3.yaml").read_text())
WIN = {k: (pd.Timestamp(str(v["from"])), pd.Timestamp(str(v["to"]))) for k, v in ADD["windows"].items()}
# label -> (key in the world's decided frames, what it holds before its first decision)
RULES = {
    "NDX": {"SMA200": ("SMA_NDX", "T:IEF"), "AROON": ("AROON", "A:CASH"), "TAT": ("TAT", "T:IEF"), "ADAPTIVE": ("ADAPTIVE", "T:CASH"), "LOGVOL": ("LOGVOL", "T:CASH"),
            "MED44": ("MED44", "T:CASH"), "M4UX": ("M4UX", "M:BIL"), "QQQ": ("HOLD_QQQ", "T:QQQ"), "TQQQ": ("HOLD_TQQQ", "T:TQQQ")},
    "SPX": {"SMA200": ("BASE", "T:IEF"), "AROON": ("AROON_SPX", "A:CASH"), "TAT": ("TAT_SPX", "T:IEF"), "ADAPTIVE": ("ADAPTIVE_SPX", "T:CASH"), "LOGVOL": ("LOGVOL_SPX", "T:CASH"),
            "MED44": ("MED44_SPX", "T:CASH"), "SPY": ("HOLD_SPY", "T:SPY"), "UPRO": ("HOLD_UPRO", "T:UPRO")},
}
INDEX = {"NDX": "QQQ", "SPX": "SPY"}
BLOCKS = {"NDX": ("NDX", "NDX", "long"), "NDX_FUNDS": ("NDX", "FUNDS", "long"), "SPX": ("SPX", "SPX", "spx"), "SPX_1987": ("SPX", "SPX_1987", "spx"), "SPX_FUNDS": ("SPX", "FUNDS", "spx")}
NAMES = {"SMA200": "SMA200 ±2%", "AROON": "Aroon(180)", "TAT": "SMA200 + dip-buy + shield", "ADAPTIVE": "Adaptive Trend", "LOGVOL": "Adaptive Trend (log vol)",
         "MED44": "250-day median band", "M4UX": "M4UX", "QQQ": "QQQ held", "TQQQ": "TQQQ held", "SPY": "SPY held", "UPRO": "UPRO held"}


def add_rules(w) -> None:
    """The decided frames the main run does not have: the SMA200 on QQQ, TAT, LOGVOL and MED44 on the S&P, and the four holds."""
    w7, A, cal = w.w7, w.A, w.w7.cal
    T = lambda d: S.prefixed(d, "T")  # noqa: E731
    C7 = w.R7.C
    w.dec["SMA_NDX"] = T(w7.decided["TAT-NDX200"])
    st = C7.states_of(w7.sim["SPY"], C7.ADOPTED).reindex(cal).fillna(0).astype(int)
    w.dec["TAT_SPX"] = T(C7.dip_weights(st, on="UPRO", protect="IEF", alarm=w7.alarm, x1="SPY"))
    cfg = w.r14.LOGVOL
    on = A.band_state(w7.levels["TMF"].dropna(), 200, cfg["tmf_band"])
    d = A.decided(A.machine(w.R7.C21.index_price(w.w14.spx, cal), **cfg)["fund"], on).rename(columns={"FUND": "UPRO"}).reindex(cal)
    d["CASH"] = d["CASH"].fillna(1.0)
    w.dec["LOGVOL_SPX"] = T(d.fillna(0.0))
    r12 = R._load("rules_012_spx", R.STUDIES / "trend-sleeve/012-public-rules-vs-sleeve" / "src" / "rules.py")
    px = load_prices(["SPYSIM", "UPROSIM"])
    spy = px["SPYSIM"].dropna()
    m = r12.github("MED44", qqq=spy, tqqq=px["UPROSIM"].reindex(spy.index), spy=spy, nfci=store.read("indicator", "NFCI").dropna())
    w.dec["MED44_SPX"] = T(m.rename(columns={"TQQQ": "UPRO"}))
    for f in ("QQQ", "TQQQ", "SPY", "UPRO"):
        w.dec[f"HOLD_{f}"] = pd.DataFrame({f"T:{f}": 1.0}, cal)
    R.OFF.update({key: off for rules in RULES.values() for key, off in rules.values()})


def rolling_share(unit: pd.Series, index: pd.Series, years: int = 10) -> dict:
    """The share of `years`-long windows, one from the first session of each month, whose growth is above the index's."""
    firsts = unit.groupby([unit.index.year, unit.index.month]).head(1).index
    wins = n = 0
    for a in firsts:
        stop = a + pd.DateOffset(years=years)
        if stop > unit.index[-1]:
            break
        b = unit.index[unit.index.searchsorted(stop)]
        wins += unit[b] / unit[a] > index[b] / index[a]
        n += 1
    return {"share": float(wins / n) if n else None, "n": n}


def block(w, index: str, window: str, panel: str) -> tuple[dict, dict]:
    lo, hi = WIN[window]
    runs = {k: R.run(w, key, 1.0, panel, start=lo, end=hi, contrib=0.0, core={"T:CASH": 1.0}) for k, (key, _) in RULES[index].items()}
    units = {k: r.net.unit for k, r in runs.items()}
    rows = {}
    for k, r in runs.items():
        s = R.st(w, r, panel)
        rows[k] = {"cagr": s["cagr"], "cagr_sold": float((s["final"] / R.ACC["initial"]) ** (1 / s["years"]) - 1), "mdd": s["max_dd"], "sharpe": s["sharpe"], "worst_year": s["worst_year"],
                   "rolling10": rolling_share(units[k], units[INDEX[index]])}
    return {"window": [str(units[INDEX[index]].index[i].date()) for i in (0, -1)], "rows": rows}, units


def tables(s: dict) -> str:
    out = ["# portfolio/006, addendum 3: the rules on each index\n", "Generated by src/indices.py from results/indices.json. After the 15% tax on realized gains, 5 bps a side, D+1 close, 100% in the rule.\n"]
    for b, v in s["blocks"].items():
        idx = INDEX[BLOCKS[b][0]]
        out.append(f"## {b}: {v['window'][0]} to {v['window'][1]}\n\n" + R.tb([
            {"rule": k, "CAGR": R.pc(r["cagr"]), "CAGR sold at the end": R.pc(r["cagr_sold"]), "max DD": R.pc(r["mdd"]), "Sharpe": f"{r['sharpe']:.2f}", "worst year": R.pc(r["worst_year"]),
             f"10-year windows above {idx}": "n/a" if k == idx or r["rolling10"]["share"] is None else f"{r['rolling10']['share']:.0%} of {r['rolling10']['n']}"}
            for k, r in sorted(v["rows"].items(), key=lambda x: -x[1]["cagr"])]) + "\n")
    return "\n".join(out)


def end_labels(fig, eq: pd.DataFrame, gap: float = 0.045) -> None:
    """Each line's name at its right end instead of a legend, in the line's color, pushed apart by at least `gap` of the log axis (reading must not depend on color)."""
    y = np.log10(eq.iloc[-1]).sort_values()
    step = gap * (np.log10(eq.max().max()) - np.log10(eq.min().min()))
    at = y.to_numpy().copy()
    for i in range(1, len(at)):
        at[i] = max(at[i], at[i - 1] + step)
    color = {t.name: t.line.color for t in fig.data}
    for name, v in zip(y.index, at):
        fig.add_annotation(x=1.005, xref="paper", xanchor="left", y=float(v), yref="y", text=name, font=dict(color=color[name], size=13))
    fig.update_layout(showlegend=False, margin=dict(r=230, t=96))


def risk_chart(pts: pd.DataFrame, title: str, subtitle: str, path: Path) -> None:
    fig = charts.scatter(pts, x="dd", y="cagr", label="rule", color="kind" if "kind" in pts else None, title=title, subtitle=subtitle,
                         x_title="maximum drawdown", y_title="return a year, after tax")
    pad = 0.14 * (pts["dd"].max() - pts["dd"].min())
    fig.update_xaxes(tickformat=".0%", range=[pts["dd"].min() - pad, pts["dd"].max() + pad])
    fig.update_yaxes(tickformat=".0%")
    charts.save(fig, path)


def figures(s: dict, units: dict) -> None:
    for (b, title), n in zip((("NDX", "Nasdaq-100"), ("SPX", "S&P 500")), (4, 6)):
        idx = INDEX[b]
        order = [k for k in ("LOGVOL", "AROON", "SMA200", "TAT", "MED44", "M4UX", "TQQQ", "UPRO") if k in units[b]]      # ADAPTIVE overlaps LOGVOL: table only
        eq = pd.DataFrame({NAMES[k]: units[b][k] for k in (*order, idx)})
        start = s["blocks"][b]["window"][0][:4]
        fig = charts.line(eq, title=f"{title}: growth of $1 since {start}", log=True, benchmark=NAMES[idx],
                          subtitle="100% in each rule, after a 15% tax on realized gains, 5 bps a side, traded one session after the signal, log scale. Simulated before the funds existed")
        fig.update_yaxes(tickvals=[10.0 ** k for k in range(-1, 7)], ticktext=["$0.1", "$1", "$10", "$100", "$1k", "$10k", "$100k", "$1M"])
        end_labels(fig, eq)
        charts.save(fig, R.ASSETS / f"fig{n:02d}-{b.lower()}-growth.png")
        rows = s["blocks"][b]["rows"]
        pts = pd.DataFrame([{"rule": NAMES[k], "dd": r["mdd"], "cagr": r["cagr"], "kind": "held" if k in (idx, "TQQQ", "UPRO") else "timing rule"}
                            for k, r in rows.items() if k != "ADAPTIVE"])
        risk_chart(pts, f"{title}: return against the worst drawdown since {start}", "Up and to the right is better. Same runs as the growth chart",
                   R.ASSETS / f"fig{n + 1:02d}-{b.lower()}-risk.png")
    acc = json.loads((R.RESULTS / "summary.json").read_text())["objective"]["rows"]
    label = {"BASE": NAMES["SMA200"]}
    pts = pd.DataFrame([{"rule": label.get(c, NAMES.get(c)), "dd": acc[f"{c}|0.3"]["mdd_long"], "cagr": acc[f"{c}|0.3"]["cagr_long"]} for c in R.CANDS])
    risk_chart(pts, "The same portfolio with each rule as its 30% slice, 1988-2026", "70% in a 55 GDE / 45 RSST core, after tax. Up and to the right is better",
               R.ASSETS / "fig08-account-risk.png")


def main() -> None:
    path = R.RESULTS / "indices.json"
    if "--tables" in sys.argv:
        (R.RESULTS / "indices.md").write_text(tables(json.loads(path.read_text())))
        return
    t0 = time.time()
    w = R.World()
    add_rules(w)
    t0 = R.tick("world", t0)
    s, units = {"slug": R.META["slug"], "addendum": 3, "blocks": {}}, {}
    for b, (index, window, panel) in BLOCKS.items():
        s["blocks"][b], units[b] = block(w, index, window, panel)
        t0 = R.tick(b, t0)
    # the rows the main run already has must come out the same
    main_ = json.loads((R.RESULTS / "summary.json").read_text())["slice"]
    for b, tag, pairs in (("NDX", "SYN_NDX", {k: k for k in ("AROON", "TAT", "ADAPTIVE", "LOGVOL", "MED44", "M4UX")}),
                          ("SPX", "SYN_SPX", {"SMA200": "BASE", "AROON": "AROON_SPX", "ADAPTIVE": "ADAPTIVE_SPX"})):
        for k, m in pairs.items():
            if abs(s["blocks"][b]["rows"][k]["cagr"] - main_[tag][m]["cagr"]) > 1e-9:
                raise RuntimeError(f"{b} {k} does not reproduce the main run's {tag} {m}: {s['blocks'][b]['rows'][k]['cagr']} against {main_[tag][m]['cagr']}")
    s = R.plain(s)
    path.write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    (R.RESULTS / "indices.md").write_text(tables(s))
    figures(s, units)


if __name__ == "__main__":
    main()
