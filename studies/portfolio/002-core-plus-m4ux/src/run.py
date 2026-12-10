"""Study portfolio/002: the 70/30 account, a core of 55 GDE / 45 RSST and the M4UX sleeve (study composer/001), in one account with a 5 point band,
a monthly contribution to the side below its target and one 15% tax on the sum of both sides.

`uv run python studies/portfolio/002-core-plus-m4ux/src/run.py` writes results/ and assets/ and prints the verdicts; `--tables` rebuilds results/tables.md
from the written results with no run. Bars, windows, costs, the account and the family come from meta.yaml, written before the first run. The sleeve's weights
come from composer/001's files, whose four rule trees live in a private provider of the market store (read there by store id, never written here).
Nothing here writes to the database. Run it inside `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0`.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_tools.core import relative  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.tactical.core_sleeve import risk_split  # noqa: E402
from oq_tools.validation import power, trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402

warnings.filterwarnings("ignore")
META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
COST = C.ACCOUNT["cost"]
PANELS = ("long", "real")
G: dict = {}
# The legacy's numbers, for the parity table only: reports/03 (after the 15% tax, 1988 start unless said) and reports/06 (no tax; its Monte Carlo and risk).
LEGACY = {
    "03 long, 0%": {"irr": .146, "sharpe": .64, "max_dd": -.47, "worst_year": -.27}, "03 long, 10%": {"irr": .168, "sharpe": .72, "max_dd": -.39, "worst_year": -.17},
    "03 long, 20%": {"irr": .189, "sharpe": .77, "max_dd": -.34, "worst_year": -.12}, "03 long, 30%": {"irr": .209, "sharpe": .80, "max_dd": -.35, "worst_year": -.12},
    "03 long, 50%": {"irr": .249, "sharpe": .84, "max_dd": -.43, "worst_year": -.15}, "03 long, 100%": {"irr": .339, "sharpe": .83, "max_dd": -.60, "worst_year": -.29},
    "03 from 2000, 0%": {"irr": .149, "sharpe": .61, "max_dd": -.47}, "03 from 2000, 30%": {"irr": .208, "sharpe": .79, "max_dd": -.37},
    "03 from 2011, 0%": {"irr": .165, "sharpe": .77, "max_dd": -.34}, "03 from 2011, 30%": {"irr": .221, "sharpe": .97, "max_dd": -.32},
    "06 long no tax, 0%": {"irr": .153, "sharpe": .65, "max_dd": -.47}, "06 long no tax, 30%": {"irr": .233, "sharpe": .88, "max_dd": -.36},
    "06 long no tax, 100%": {"irr": .393, "sharpe": .94, "max_dd": -.60},
    "03 monte carlo 30%, 10 years": {"historical": .95, "half_edge": .76, "no_edge": .43},
    "06 monte carlo 30%, 10 years": {"historical": .98, "half_edge": .82, "no_edge": .43},
    "03 risk at 20%": {"risk_share": .28, "corr": .56, "corr_down": .36, "corr_worst5": .13},
    "03 windows 10 years, 30%": {"win_share": 1.0}}


def plain(x):
    """JSON-safe copy: numpy scalars to python, NaN to null, dates to text."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set, frozenset)):
        return [plain(v) for v in x]
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer, int)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if np.isnan(x) else float(x)
    if isinstance(x, pd.Timestamp):
        return x.date().isoformat()
    return x


# ---------------------------------------------------------------- the panels
def load() -> None:
    """The core's funds (GDE and RSST) and composer/001's two panels with the M4UX weights, into `G`."""
    rs, r1, c1 = C.load_rs000(), C.load_run_c001(), C.load_c001()
    px = load_prices(rs.META["datasets"]["tickers"])
    er_pre = {f: r["deducted"] for f, r in rs.er_rules(px).items()}
    funds = rs.build_funds(px, er_pre, rsst="long")[list(C.CORE)]
    r1.load()                                   # composer/001's panels and trees (it closes the store when done)
    for tag, lo in (("long", C.LONG_START), ("real", C.START)):
        P = r1.G[tag]
        W = c1.m4ux_weights(c1.mix(P.RW), P.C)
        G[tag] = {"P": P, "W": W, "prices": C.account_prices(P.C, P.O, funds), "start": lo, "index": P.C.loc[lo:C.END].index}
    G["funds"], G["c1"] = funds, c1
    G["data"] = {"funds": {k: [str(funds[k].dropna().index[0].date()), str(funds[k].dropna().index[-1].date())] for k in funds},
                 "long": [str(G["long"]["index"][0].date()), str(G["long"]["index"][-1].date()), len(G["long"]["index"])],
                 "real": [str(G["real"]["index"][0].date()), str(G["real"]["index"][-1].date()), len(G["real"]["index"])]}


def sim(panel: str, *, start=None, end=C.END, W: pd.DataFrame | None = None, **over):
    p = G[panel]
    return C.run_account(p["prices"], p["W"] if W is None else W, start if start is not None else p["start"], end, **over)


def row(res, panel: str, **tags) -> dict:
    return {**tags, "panel": panel, **C.stats(res, G[panel]["P"].rf)}


def unit_returns(res) -> pd.Series:
    return res.net.unit.pct_change().iloc[1:]


# ---------------------------------------------------------------- the 18 configurations and what hangs on them
def configurations() -> tuple[list[dict], dict]:
    rows, keep = [], {}
    for cfg in C.configs():
        for panel in PANELS:
            res = sim(panel, **cfg.args)
            rows.append(row(res, panel, key=cfg.key, family=cfg.family))
            keep[cfg.key, panel] = {"unit": res.net.unit, "share": res.net.share, "ret": unit_returns(res)}
    return rows, keep


def benchmarks() -> dict:
    out = {}
    for panel in PANELS:
        for name in ("QQQ", "SPY"):
            res = sim(panel, core={name: 1.0}, target=0.0)
            out[name, panel] = {"unit": res.net.unit, "row": row(res, panel, key=name)}
    return out


def parity_no_tax() -> list[dict]:
    return [row(sim("long", tax_rate=0.0, **c.args), "long", key=c.key) for c in C.configs() if c.family == "S"]


def starts() -> list[dict]:
    out = []
    for year, a in C.STARTS.items():
        panel = "long" if year < 2011 else "real"
        for t in (0.0, 0.1, 0.2, 0.3):
            out.append(row(sim(panel, start=a, target=t), panel, start=year, share=t))
    return out


def rolling() -> list[dict]:
    out = []
    for a, b in C.rolling_windows(G["long"]["index"]):
        for t in META["windows"]["rolling_shares"]:
            out.append(row(sim("long", start=a, end=b, target=t), "long", start=str(a.date()), end=str(b.date()), share=t))
    return out


def robustness() -> list[dict]:
    out = []
    for panel in PANELS:
        W = G[panel]["W"]
        for t in META["robustness"]["costs"]["shares"]:
            cases = {"base": {}, "cost x2": {"cost": COST * 2}, "cost x3": {"cost": COST * 3}, "one session late (D+1)": {"W": W.shift(1).fillna(0.0)},
                     "same close": {"exec": "close"}}
            for case, kw in cases.items():
                out.append(row(sim(panel, target=t, **kw), panel, share=t, case=case))
    for t in META["robustness"]["post_edit"]["shares"]:
        out.append(row(sim("real", start=pd.Timestamp(META["windows"]["post_edit_start"]), target=t), "real", share=t, case="after the last edit"))
    return out


def crashes(keep: dict) -> list[dict]:
    out = []
    for t in (0.0, 0.1, 0.2, 0.3, 0.5, 1.0):
        out.append({"share": t, **C.crash_returns(keep[f"S|{t:.1f}", "long"]["unit"])})
    return out


def identities() -> dict:
    c1, p = G["c1"], G["real"]
    a = sim("real", target=1.0, contrib=0.0).net.equity
    b = c1.run(p["W"], p["P"], C.START, C.END).net.equity
    core = sim("real", target=0.0, contrib=0.0, tax_rate=0.0, cost=0.0).net.equity
    return {"i_sleeve_alone_vs_composer_001": C.rel_gap(a, b), "ii_core_alone_vs_buy_and_hold": C.rel_gap(core, C.buy_and_hold(G["funds"], p["index"]))}


def gates(rets: dict) -> dict:
    p = G["real"]
    eq = sim("real").net.unit

    def curve(mult: float = 1.0) -> pd.Series:
        return sim("real", cost=COST * mult).net.unit

    keys = [c.key for c in C.configs()]
    mat = pd.DataFrame({k: rets[k, "real"]["ret"] for k in keys}).sort_index().to_numpy()
    cfg = {k: v for k, v in META["validation"].items() if isinstance(v, dict)}
    out = run_gates(eq, config=cfg, rerun=curve, pbo_returns=mat, seed=SEED)
    return {"key": C.BASE, "passed_required": int(sum(out["passes"].get(g, False) for g in REQUIRED)), **out}


# ---------------------------------------------------------------- summary
def telltale(keep: dict, bench: dict) -> dict:
    out = {}
    for panel in PANELS:
        mine = keep[C.BASE, panel]["unit"]
        for name, other in (("core", keep["S|0.0", panel]["unit"]), ("QQQ", bench["QQQ", panel]["unit"]), ("SPY", bench["SPY", panel]["unit"])):
            out[f"{panel} vs {name}"] = {"summary": relative.relative_summary(relative.relative_equity(mine, other)),
                                         "telltale_5y": relative.telltale(relative.windows(mine, other, 5), 5)}
    return out


def parity(s: dict) -> list[dict]:
    rows = {(r["key"], r["panel"]): r for r in s["configs"]}
    tax0 = {r["key"]: r for r in s["no_tax_sweep"]}
    st = {(r["start"], r["share"]): r for r in s["starts"]}
    pick = {"03 long, 0%": rows["S|0.0", "long"], "03 long, 10%": rows["S|0.1", "long"], "03 long, 20%": rows["S|0.2", "long"], "03 long, 30%": rows[C.BASE, "long"],
            "03 long, 50%": rows["S|0.5", "long"], "03 long, 100%": rows["S|1.0", "long"], "03 from 2000, 0%": st[2000, 0.0], "03 from 2000, 30%": st[2000, 0.3],
            "03 from 2011, 0%": st[2011, 0.0], "03 from 2011, 30%": st[2011, 0.3], "06 long no tax, 0%": tax0["S|0.0"], "06 long no tax, 30%": tax0[C.BASE],
            "06 long no tax, 100%": tax0["S|1.0"]}
    out = []
    for item, mine in pick.items():
        for k, v in LEGACY[item].items():
            out.append({"item": item, "metric": k, "legacy": v, "rebuilt": mine[k]})
    mc = {r["scenario"]: r["p_beats_core"] for r in s["monte_carlo"] if r["years"] == 10 and abs(r["share"] - .3) < 1e-9}
    for item in ("03 monte carlo 30%, 10 years", "06 monte carlo 30%, 10 years"):
        out += [{"item": item, "metric": k, "legacy": v, "rebuilt": mc[k]} for k, v in LEGACY[item].items()]
    out += [{"item": "03 windows 10 years, 30%", "metric": "win_share", "legacy": 1.0, "rebuilt": s["hypotheses"]["H8"]["measured"]["win_share"]}]
    return out


def build_summary(rows, tax0, st, win, rob, crash, mc10, mc20, risk, boot, gate, ident, tell, bench, base_ret) -> dict:
    fam = trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"])
    V = C.verdicts(rows, win, mc10, risk, boot, gate["passed_required"])
    mc = pd.concat([mc10, mc20]).to_dict("records")
    g = gate["gates"]["dsr"]
    s = {"slug": META["slug"], "n_trials": META["n_trials"], "family": META["family"], "seed": SEED, "bars": META["bars"],
         "family_n": {"family_snapshot": fam, "program_snapshot": trials.totals(rows=META["validation"]["dsr"]["ledger_rows"])["program"], "this_study": META["n_trials"]},
         "power": power.p_pass(years=15.7, sharpe=META["power"]["expected_sharpe"], trials=fam),
         "windows": {"start": str(C.START.date()), "end": str(C.END.date()), "long_start": str(C.LONG_START.date())}, "data": G["data"],
         "configs": rows, "no_tax_sweep": tax0, "starts": st, "windows_10y": win, "robustness": rob, "crashes": crash, "monte_carlo": mc, "risk_split": risk,
         "bootstrap": boot, "gates": gate, "identities": ident, "telltale": tell, "benchmarks": {f"{k[0]} {k[1]}": v["row"] for k, v in bench.items()},
         "verdicts": {h: v["pass"] for h, v in V.items()}, "hypotheses": V,
         "dsr": {"family": g["family"], "n_family": g["n_trials_family"], "n_program": g["n_trials_program"], "p_family": g["p_value_family"], "p_program": g["p_value_program"],
                 "sharpe_periodic": g["sr_periodic"], "p_study_only_n18": dsr(base_ret, META["n_trials"])["p_value"]},
         "legacy": LEGACY}
    s["parity"] = parity(s)
    return plain(s)


# ---------------------------------------------------------------- results files
def write_results(s: dict, keep: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    cfg = pd.DataFrame(s["configs"])
    cfg.to_csv(RESULTS / "configs.csv", index=False, float_format="%.6f")
    cfg[cfg["family"] == "S"].to_csv(RESULTS / "sweep.csv", index=False, float_format="%.6f")
    cfg[cfg["family"] == "R"].to_csv(RESULTS / "rules.csv", index=False, float_format="%.6f")
    pd.DataFrame(s["starts"]).to_csv(RESULTS / "starts.csv", index=False, float_format="%.6f")
    pd.DataFrame(s["windows_10y"]).to_csv(RESULTS / "windows_10y.csv", index=False, float_format="%.6f")
    pd.DataFrame(s["crashes"]).to_csv(RESULTS / "crashes.csv", index=False, float_format="%.6f")
    pd.DataFrame(s["monte_carlo"]).to_csv(RESULTS / "monte_carlo.csv", index=False, float_format="%.6f")
    pd.DataFrame(s["robustness"]).to_csv(RESULTS / "robustness.csv", index=False, float_format="%.6f")
    pd.DataFrame(s["no_tax_sweep"]).to_csv(RESULTS / "sweep_no_tax.csv", index=False, float_format="%.6f")
    pd.DataFrame(s["parity"]).to_csv(RESULTS / "parity.csv", index=False, float_format="%.6f")
    (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))


def _pct(x, d=1) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:.{d}f}%"


def _f(x, d=2) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


def _money(x) -> str:
    return "—" if x is None else (f"{x / 1e9:.2f}B" if x >= 1e9 else f"{x / 1e6:.1f}M" if x >= 1e6 else f"{x / 1e3:.0f}k")


def _acct(x: dict, label: str) -> dict:
    return {"account": label, "Final": _money(x["final"]), "IRR": _pct(x["irr"]), "Sharpe": _f(x["sharpe"]), "Max DD": _pct(x["max_dd"]), "Worst year": _pct(x["worst_year"]),
            "Share (min-max)": f"{_pct(x['share_min'], 0)}-{_pct(x['share_max'], 0)}", "Transfers/yr": _f(x["transfers_year"], 1), "Tax paid": _money(x["tax_total"])}


def tables(s: dict) -> str:
    """The markdown tables of the report, from the summary."""
    out = []
    rows = {(r["key"], r["panel"]): r for r in s["configs"]}
    for panel, title in (("long", "long panel, 1988-2026"), ("real", "real panel, 2011-2026")):
        out.append(f"## The share of the sleeve, after the single tax ({title})\n")
        t = [_acct(rows[f"S|{x:.1f}", panel], f"{x:.0%} sleeve") for x in C.SHARES]
        out.append(markdown_table(t, list(t[0])))
    out.append("\n## The rules at 30% (long panel)\n")
    t = [_acct(rows[C.BASE, "long"], "shortfall + band 5 (in use)")] + [_acct(r, r["key"][2:]) for r in s["configs"] if r["family"] == "R" and r["panel"] == "long"]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## The tax drag (IRR without the tax less with it)\n")
    t = [{"account": f"{x:.0%} sleeve", "long": _pct(rows[f"S|{x:.1f}", "long"]["tax_drag"]), "real": _pct(rows[f"S|{x:.1f}", "real"]["tax_drag"])} for x in C.SHARES]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Entry dates\n")
    t = [{"start": r["start"], "sleeve": f"{r['share']:.0%}", "IRR": _pct(r["irr"]), "Sharpe": _f(r["sharpe"]), "Max DD": _pct(r["max_dd"]), "Worst year": _pct(r["worst_year"])} for r in s["starts"]]
    out.append(markdown_table(t, list(t[0])))
    w = pd.DataFrame(s["windows_10y"])
    out.append("\n## Rolling 10-year windows (29 starts, 1988-2016)\n")
    base = w[np.isclose(w["share"], 0.0)].set_index("start")["irr"]
    t = []
    for x, g in w.groupby("share"):
        g = g.set_index("start")
        t.append({"sleeve": f"{x:.0%}", "Median IRR": _pct(g["irr"].median()), "Worst IRR": _pct(g["irr"].min()), "Median DD": _pct(g["max_dd"].median()), "Worst DD": _pct(g["max_dd"].min()),
                  "Median final": _money(g["final"].median()), "Worst final": _money(g["final"].min()), "Beats 0%": "—" if x == 0 else _pct(float((g["irr"] > base).mean()), 0)})
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## The crashes (the unit curve over each S&P 500 peak-to-trough window)\n")
    c = pd.DataFrame(s["crashes"])
    order = ["1990", "1998", "2000-02", "2007-09", "2018", "covid", "2022", "2025"]
    t = [{"sleeve": f"{r['share']:.0%}", **{k: _pct(r[k], 0) for k in order}} for _, r in c.iterrows()]
    out.append(markdown_table(t, list(t[0])))
    mc = pd.DataFrame(s["monte_carlo"])
    for yrs in (10, 20):
        out.append(f"\n## Monte Carlo, {yrs} years: chance of ending above the core alone (3,000 paths)\n")
        t = []
        for x in sorted(mc["share"].unique()):
            if x == 0:
                continue
            g = mc[(mc["years"] == yrs) & np.isclose(mc["share"], x)].set_index("scenario")
            t.append({"sleeve": f"{x:.0%}", **{f"{lab}": _pct(g.loc[k, "p_beats_core"], 0) for k, lab in (("historical", "Historical edge"), ("half_edge", "Half the edge"), ("no_edge", "No edge"))}})
        out.append(markdown_table(t, list(t[0])))
    out.append("\n## Monte Carlo, 10 years, historical edge: the distribution\n")
    g = mc[(mc["years"] == 10) & (mc["scenario"] == "historical")]
    t = [{"sleeve": f"{r.share:.0%}", "Final 5%": _money(r.final_p5), "Median final": _money(r.final_median), "Final 95%": _money(r.final_p95), "Median max DD": _pct(r.max_dd_median, 0),
          "P(DD > 40%)": _pct(r.p_dd_gt40, 0)} for r in g.itertuples()]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Risk of the sleeve at 30%\n")
    r = s["risk_split"]
    t = [{"measure": k, "value": _f(v, 3)} for k, v in r.items()]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Costs, delay and the same close (real and long panels)\n")
    t = [{"panel": r["panel"], "sleeve": f"{r['share']:.0%}", "case": r["case"], "IRR": _pct(r["irr"]), "Sharpe": _f(r["sharpe"]), "Max DD": _pct(r["max_dd"])} for r in s["robustness"]]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Benchmarks with the same contribution and tax\n")
    t = [_acct(rows[C.BASE, p], f"30% sleeve, {p}") for p in ("long", "real")] + [_acct(rows["S|0.0", p], f"core alone, {p}") for p in ("long", "real")] + [_acct(v, k) for k, v in s["benchmarks"].items()]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Verdicts\n")
    t = [{"hypothesis": h, "pass": "yes" if ok else "no"} for h, ok in s["verdicts"].items()]
    out.append(markdown_table(t, list(t[0])))
    return "\n\n".join(out) + "\n"


# ---------------------------------------------------------------- figures
def figures(s: dict, keep: dict, bench: dict) -> None:
    ASSETS.mkdir(exist_ok=True)
    sv = lambda fig, name: charts.save(fig, ASSETS / name)  # noqa: E731
    rows = pd.DataFrame(s["configs"])
    sw = rows[rows["family"] == "S"].assign(share=lambda d: d["key"].str[2:].astype(float))
    f1 = pd.DataFrame({f"IRR, {p}": sw[sw["panel"] == p].set_index("share")["irr"] for p in PANELS} | {f"Max drawdown, {p}": sw[sw["panel"] == p].set_index("share")["max_dd"] for p in PANELS})
    sv(charts.line(f1, title="How much sleeve: IRR and maximum drawdown", subtitle="After the single 15% tax, 5 bps, 10k USD + 1k USD a month; long panel 1988-2026, real panel 2011-2026",
                   x_title="share of the account in the sleeve", percent=True, dashes=True), "fig01-sweep.png")
    curves = {"Core alone (0%)": keep["S|0.0", "long"]["unit"], "70/30 (in use)": keep[C.BASE, "long"]["unit"], "Sleeve alone (100%)": keep["S|1.0", "long"]["unit"],
              "QQQ": bench["QQQ", "long"]["unit"], "SPY": bench["SPY", "long"]["unit"]}
    eq = pd.DataFrame(curves)
    sv(charts.line(eq, title="Value of one unit after tax", subtitle="Time-weighted (contributions are not returns), long panel 1988-2026, log scale", log=True, benchmark="SPY", dashes=True),
       "fig02-equity.png")
    sv(charts.line(eq / eq.cummax() - 1, title="Drawdown from the peak", subtitle="The same curves, after tax", percent=True, benchmark="SPY", dashes=True), "fig03-drawdowns.png")
    drift = pd.DataFrame({"no transfer": keep["R|shortfall+never", "long"]["share"], "annual": keep["R|shortfall+annual", "long"]["share"], "band 5 points (in use)": keep[C.BASE, "long"]["share"]})
    sv(charts.line(drift, title="The sleeve's real share of the account", subtitle="Target 30%, shortfall contribution, long panel", percent=True, dashes=True), "fig04-share-drift.png")
    w = pd.DataFrame(s["windows_10y"])
    f5 = w.assign(year=pd.to_datetime(w["start"]).dt.year).pivot(index="year", columns="share", values="irr").rename(columns=lambda c: f"{c:.0%} sleeve")
    sv(charts.line(f5, title="IRR of every 10-year window", subtitle="29 starts, the first session of January 1988 to 2016, each its own account", percent=True, dashes=True), "fig05-windows-10y.png")
    mc = pd.DataFrame(s["monte_carlo"])
    mc = mc[(mc["years"] == 10) & (mc["share"] > 0)]
    f6 = mc.pivot(index="share", columns="scenario", values="p_beats_core")
    f6.index = [f"{x:.0%}" for x in f6.index]
    f6.columns = [{"historical": "historical edge", "half_edge": "half the edge", "no_edge": "no edge"}[c] for c in f6.columns]
    sv(charts.bar(f6[["historical edge", "half the edge", "no edge"]], title="Chance of ending above the core alone, 10 years", subtitle="3,000 paths, both sides resampled together, 1k USD a month, band 5 points",
                  y_title="share of paths", value_format="{:.0%}"), "fig06-monte-carlo.png")
    tt = {}
    for name, other in (("core alone", keep["S|0.0", "long"]["unit"]), ("QQQ", bench["QQQ", "long"]["unit"]), ("SPY", bench["SPY", "long"]["unit"])):
        tt[f"70/30 over {name}"] = relative.relative_equity(keep[C.BASE, "long"]["unit"], other)
    f7 = pd.DataFrame(tt).assign(parity=1.0)
    sv(charts.line(f7, title="The 70/30 account against the alternatives", subtitle="Relative equity after tax, long panel, both = 1 at the start", dashes=True), "fig07-telltale.png")


# ---------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", action="store_true")
    a = ap.parse_args()
    if a.tables:
        (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))
        return
    t0 = time.time()

    def tick(msg: str) -> None:
        print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)

    load()
    tick("panels loaded")
    rows, keep = configurations()
    tick(f"{len(rows) // 2} configurations on two panels")
    bench = benchmarks()
    tax0, st, win, rob = parity_no_tax(), starts(), rolling(), robustness()
    tick("parity, entry dates, windows and robustness")
    ident = identities()
    core_r, sleeve_r = unit_returns(sim("long", target=0.0, contrib=0.0)), unit_returns(sim("long", target=1.0, contrib=0.0))
    risk = risk_split(core_r, sleeve_r, 0.30)
    mc10, mc20 = C.monte_carlo(core_r, sleeve_r, years=10), C.monte_carlo(core_r, sleeve_r, years=20)
    tick("monte carlo")
    p = G["long"]
    r30, r0 = keep[C.BASE, "long"]["ret"], keep["S|0.0", "long"]["ret"]
    j = pd.concat([r30, r0, p["P"].rf], axis=1, join="inner").dropna()
    boot = C.paired(r30, r0, p["P"].rf, C.boot_indices(len(j)))
    gate = gates(keep)
    tick("gates")
    tell = telltale(keep, bench)
    s = build_summary(rows, tax0, st, win, rob, crashes(keep), mc10, mc20, risk, boot, gate, ident, tell, bench, keep[C.BASE, "real"]["ret"])
    write_results(s, keep)
    figures(s, keep, bench)
    tick("written")
    print("\n".join(f"{h}: {'PASS' if ok else 'FAIL'}  {json.dumps(s['hypotheses'][h]['measured'], default=str)[:160]}" for h, ok in s["verdicts"].items()))


if __name__ == "__main__":
    main()
