"""Study brazil/000: the portfolio in use (portfolio/002's 70/30 account) for an investor who contributes in reais, with the fixed income of the bucket C in
Brazilian bonds (IMA-B, IMA-B 5, the CDI) or Treasuries (IEF, ZROZ), everything measured in reais after the 15% tax on the gain in reais.

`uv run python studies/brazil/000-brazilian-investor-brl/src/run.py` writes results/ and assets/ and prints the verdicts; `--tables` rebuilds
results/tables.md from the written results with no run. Bars, windows, costs, the account and the family come from meta.yaml, written before the first
run. The sleeve's weights come from composer/001's files, whose rule trees live in a private provider of the market store (read there by store id,
never written here). Nothing here writes to the database. Run it inside `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0`.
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

import oq_data.store as store  # noqa: E402
from oq_tools.core import relative  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.core.market import load_ptax  # noqa: E402
from oq_tools.core.sim import simulate  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.validation import power, trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402

warnings.filterwarnings("ignore")
META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
COST = C.ACCOUNT["cost"]
P2 = C.load_p002()
G: dict = {}
KEYS = ("S|0.0", "S|0.3", "F|IMA-B 5|0.2")           # the accounts the robustness and the descriptive windows read
# The legacy report 04's numbers (tactical-backtester reports/04-brazilian-investor.md, tables 1 to 3 and the text around them), for the parity table only.
# Table 1 and 3: IRR in reais (irr), real IRR (irr_real), max drawdown (max_dd), worst year, the 2008 and 2022 windows (q_2008, q_2022), IRR and drawdown in dollars.
LEGACY = {
    "S|0.0": {"irr": .213, "irr_real": .150, "max_dd": -.28, "worst_year": -.16, "q_2008": -.22, "q_2022": -.17, "irr_usd": .158, "max_dd_usd": -.47},
    "S|0.1": {"irr": .236, "irr_real": .172, "max_dd": -.26, "worst_year": -.14, "q_2008": -.13, "q_2022": -.14, "irr_usd": .181, "max_dd_usd": -.39},
    "S|0.2": {"irr": .256, "irr_real": .190, "max_dd": -.27, "worst_year": -.14, "q_2008": -.05, "q_2022": -.14, "irr_usd": .200, "max_dd_usd": -.32},
    "S|0.3": {"irr": .277, "irr_real": .210, "max_dd": -.29, "worst_year": -.12, "q_2008": .04, "q_2022": -.12, "irr_usd": .220, "max_dd_usd": -.32},
    "S|0.4": {"irr": .298, "irr_real": .230, "max_dd": -.30, "worst_year": -.11, "q_2008": .14, "q_2022": -.11, "irr_usd": .241, "max_dd_usd": -.32},
    "S|0.5": {"irr": .318, "irr_real": .249, "max_dd": -.32, "worst_year": -.11, "q_2008": .24, "q_2022": -.10, "irr_usd": .261, "max_dd_usd": -.32},
    "S|0.7": {"irr": .360, "irr_real": .289, "max_dd": -.36, "worst_year": -.13, "q_2008": .48, "q_2022": -.09, "irr_usd": .303, "max_dd_usd": -.32},
    "S|1.0": {"irr": .418, "irr_real": .344, "max_dd": -.48, "worst_year": -.17, "q_2008": .86, "q_2022": -.06, "irr_usd": .361, "max_dd_usd": -.35},
    # table 2 (fixed income in the bucket C, sleeve 30%): IRR, max drawdown, worst year, the 2022 window
    "F|IMA-B|0.2": {"irr": .258, "max_dd": -.23, "worst_year": -.10, "q_2022": -.09}, "F|IMA-B|0.4": {"irr": .239, "max_dd": -.19, "worst_year": -.06, "q_2022": -.05},
    "F|IMA-B 5|0.2": {"irr": .258, "max_dd": -.23, "worst_year": -.09, "q_2022": -.08}, "F|IMA-B 5|0.4": {"irr": .240, "max_dd": -.18, "worst_year": -.03, "q_2022": -.02},
    "F|CDI|0.2": {"irr": .255, "max_dd": -.25, "worst_year": -.08, "q_2022": -.07}, "F|CDI|0.4": {"irr": .233, "max_dd": -.19, "worst_year": -.02, "q_2022": -.01},
    "F|IEF|0.2": {"irr": .252, "max_dd": -.25, "worst_year": -.14, "q_2022": -.14}, "F|IEF|0.4": {"irr": .225, "max_dd": -.28, "worst_year": -.15, "q_2022": -.14},
    "F|ZROZ|0.2": {"irr": .253, "max_dd": -.26, "worst_year": -.19, "q_2022": -.19}, "F|ZROZ|0.4": {"irr": .226, "max_dd": -.32, "worst_year": -.26, "q_2022": -.25},
    # table 3 (IMA-B 5 from 0% to 100% of the account; 0% is S|0.3): IRR, real IRR, max drawdown, worst year
    "C|IMA-B 5|0.1": {"irr": .262, "irr_real": .196, "max_dd": -.26, "worst_year": -.10}, "C|IMA-B 5|0.2": {"irr": .246, "irr_real": .181, "max_dd": -.23, "worst_year": -.09},
    "C|IMA-B 5|0.3": {"irr": .230, "irr_real": .166, "max_dd": -.19, "worst_year": -.08}, "C|IMA-B 5|0.4": {"irr": .213, "irr_real": .149, "max_dd": -.16, "worst_year": -.05},
    "C|IMA-B 5|0.5": {"irr": .197, "irr_real": .134, "max_dd": -.14, "worst_year": -.03}, "C|IMA-B 5|0.7": {"irr": .165, "irr_real": .104, "max_dd": -.10, "worst_year": .01},
    "C|IMA-B 5|1.0": {"irr": .108, "irr_real": .050, "max_dd": -.05, "worst_year": .03},
    # the text: references since 2004 in reais, the IMA-B alone, the 1995 window of the 70/30 and the dollar and the IPCA
    "ref 100% CDI": {"irr": .095}, "ref QQQ": {"irr": .213, "max_dd": -.47}, "ref SPY": {"irr": .169, "max_dd": -.51}, "ref IMA-B": {"irr": .106, "max_dd": -.14},
    "1995 S|0.3": {"irr": .280, "max_dd": -.29}, "context": {"ptax_start": 2.96, "ptax_end": 5.54, "ptax_a_year": .028, "ipca_a_year": .055}}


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


# ---------------------------------------------------------------- the data
def lenient(s: pd.Series, idx: pd.DatetimeIndex) -> pd.Series:
    """`s` on the sessions, NaN before its first date (the Brazilian series start in 2004; the accounts that do not hold them never read the NaN)."""
    return s.reindex(s.index.union(idx)).ffill().reindex(idx)


def brazilian_series() -> dict:
    ima_b = C.splice(store.read("total", "SGS12466", provider="bcb"), store.read("total", "IMA-B", provider="anbima"), "2023-05-22")
    ima_b5 = C.splice(store.read("total", "SGS12467", provider="bcb"), store.read("total", "IMA-B 5", provider="anbima"), "2023-05-22")
    cdi = C.cdi_index(store.read("rate", "SGS12", provider="bcb"))
    return {"IMA-B": ima_b, "IMA-B 5": ima_b5, "CDI": cdi}


def load() -> None:
    """The core's funds (GDE and RSST), composer/001's two panels with the M4UX weights, the PTAX, the CDI, the IPCA and the IMA series, into `G`."""
    rs, r1, c1 = P2.load_rs000(), P2.load_run_c001(), P2.load_c001()
    px = load_prices(rs.META["datasets"]["tickers"])
    er_pre = {f: r["deducted"] for f, r in rs.er_rules(px).items()}
    funds = rs.build_funds(px, er_pre, rsst="long")[list(C.CORE)]
    r1.load()                                   # composer/001's panels and trees (it closes the store when done)
    ptax, br = load_ptax(), brazilian_series()
    for name, series in {"PTAX": ptax, **br}.items():
        C.check_gaps(series, name, C.START, C.END)
    G["ptax"], G["br"], G["ipca"] = ptax, br, C.ipca_index(store.read("indicator", "SGS433", provider="bcb"))
    G["funds"] = funds
    fee = {k: C.with_fee(br[k].dropna(), f["fee"]) for k, f in zip(("IMA-B 5", "IMA-B"), (META["fixed_income"]["etf_fees"]["B5P211"], META["fixed_income"]["etf_fees"]["IMAB11"]))}
    for tag, lo in (("long", P2.LONG_START), ("real", C.START_REAL)):
        P = r1.G[tag]
        W = c1.m4ux_weights(c1.mix(P.RW), P.C)
        idx = P.C.index
        brazil = pd.DataFrame({k: lenient(v, idx) for k, v in br.items()})
        brazil_fee = brazil.assign(**{k: lenient(v, idx) for k, v in fee.items()})
        G[tag] = {"P": P, "W": W, "start": lo, "brazil": brazil, "rf_brl": C.daily_return(br["CDI"], idx),
                  "brl": C.account_prices(P.C, P.O, funds, ptax, brazil), "brl_fee": C.account_prices(P.C, P.O, funds, ptax, brazil_fee),
                  "usd": P2.account_prices(P.C, P.O, funds)}
    sessions = G["long"]["P"].C.loc[C.START:C.END].index
    G["data"] = {"main": [str(sessions[0].date()), str(sessions[-1].date()), len(sessions)],
                 "real": [str(C.START_REAL.date()), str(C.END.date()), len(G["real"]["P"].C.loc[C.START_REAL:C.END])],
                 "ptax": [str(ptax.index[0].date()), str(ptax.index[-1].date()), len(ptax)],
                 "ima_b": [str(br["IMA-B"].index[0].date()), str(br["IMA-B"].index[-1].date()), len(br["IMA-B"])],
                 "ima_b_5": [str(br["IMA-B 5"].index[0].date()), str(br["IMA-B 5"].index[-1].date()), len(br["IMA-B 5"])]}


# ---------------------------------------------------------------- one account
def sim(tag: str, cfg: C.Config | None, *, lens: str = "brl", start=None, end=C.END, W: pd.DataFrame | None = None, prices: str | None = None, **over):
    p = G[tag]
    return C.run_account(p[prices or lens], p["W"] if W is None else W, start if start is not None else p["start"], end, cfg=cfg, **over)


def rf_of(tag: str, lens: str) -> pd.Series:
    return G[tag]["rf_brl"] if lens == "brl" else G[tag]["P"].rf


def row(res, tag: str, lens: str, **tags) -> dict:
    st = P2.stats(res, rf_of(tag, lens))
    unit = res.net.unit
    out = {**tags, "lens": lens, "panel": tag, **st, **{f"q_{k}": v for k, v in C.crash_returns(unit).items()}}
    if lens == "brl":
        out["irr_real"] = C.irr_real(st["irr"], G["ipca"], unit.index[0], unit.index[-1])
    return out


def excess_returns(res, tag: str) -> pd.Series:
    unit = res.net.unit
    return unit.pct_change().iloc[1:] - rf_of(tag, "brl").reindex(unit.index).iloc[1:]


# ---------------------------------------------------------------- the 62 configurations and what hangs on them
def main_window() -> tuple[list[dict], dict]:
    rows, keep = [], {}
    for cfg in C.configs():
        res = sim("long", cfg, start=C.START)
        rows.append(row(res, "long", "brl", key=cfg.key, family=cfg.family))
        keep[cfg.key] = {"unit": res.net.unit, "share": res.net.share}
        if cfg.family == "S":
            usd = sim("long", cfg, lens="usd", start=C.START)
            rows.append(row(usd, "long", "usd", key=cfg.key, family=cfg.family))
    return rows, keep


def window_1995() -> list[dict]:
    out = []
    for cfg in (c for c in C.configs() if c.family == "S"):
        for lens in ("brl", "usd"):
            out.append(row(sim("long", cfg, lens=lens, start=C.START_1995), "long", lens, key=cfg.key, window="1995"))
    return out


def real_panel() -> tuple[list[dict], dict]:
    """The real ETFs from 2011: the three accounts as a description, and every configuration's excess daily return for the PBO matrix."""
    rows, rets = [], {}
    for cfg in C.configs():
        res = sim("real", cfg, start=C.START_REAL)
        rets[cfg.key] = excess_returns(res, "real")
        if cfg.key in KEYS:
            rows.append(row(res, "real", "brl", key=cfg.key, window="real"))
    return rows, rets


def starts() -> list[dict]:
    by, out = {c.key: c for c in C.configs()}, []
    for year, a in C.STARTS.items():
        tag = "long" if year < 2011 else "real"
        for k in KEYS:
            out.append(row(sim(tag, by[k], start=a), tag, "brl", key=k, start=year))
    return out


def references(keep: dict) -> tuple[list[dict], dict]:
    rows, units = [], {}
    cases = {"100% CDI": {"core": {"CDI": 1.0}}, "100% IMA-B": {"core": {"IMA-B": 1.0}}, "100% IMA-B 5": {"core": {"IMA-B 5": 1.0}}, "QQQ": {"core": {"QQQ": 1.0}}, "SPY": {"core": {"SPY": 1.0}}}
    for name, kw in cases.items():
        res = sim("long", None, start=C.START, target=0.0, **kw)
        rows.append(row(res, "long", "brl", key=name))
        units[name] = res.net.unit
    return rows, units


def robustness() -> list[dict]:
    by, out = {c.key: c for c in C.configs()}, []
    W = G["long"]["W"]
    for k in KEYS:
        cases = {"base": {}, "cost x2": {"cost": COST * 2}, "cost x3": {"cost": COST * 3}, "one session late (D+1)": {"W": W.shift(1).fillna(0.0)}, "same close": {"exec": "close"}}
        for case, kw in cases.items():
            out.append(row(sim("long", by[k], start=C.START, **kw), "long", "brl", key=k, case=case))
    for k in ("F|IMA-B 5|0.2", "F|IMA-B 5|0.4", "F|IMA-B|0.2", "F|IMA-B|0.4"):
        out.append(row(sim("long", by[k], start=C.START, prices="brl_fee"), "long", "brl", key=k, case="ETF fee off the index"))
    return out


def identities(ledger_irr: float | None = None) -> dict:
    by = {c.key: c for c in C.configs()}
    P, W = G["long"]["P"], G["long"]["W"]
    cols = [c for c in W.columns if c in P.C.columns]
    idx = P.C.loc[C.START:C.END].index
    a = simulate(W[cols], P.O[cols], P.C[cols], start=C.START, end=C.END, fx=G["ptax"], tax_rate=C.ACCOUNT["tax_rate"], cost=0.0)
    first_trade = a.net.ledger["date"].min()          # the capital is invested at the first order (the open of the second session), so the reais scale by that day's rate
    first = C.on_sessions(G["ptax"], idx, "PTAX").loc[first_trade]
    o, c = C.to_brl(P.O[cols], P.C[cols], G["ptax"])
    b = simulate(W[cols], o, c, start=C.START, end=C.END, tax_rate=C.ACCOUNT["tax_rate"], cost=0.0, initial=C.ACCOUNT["initial"] * first)
    i = C.identity_gaps(a, b, C.on_sessions(G["ptax"], idx, "PTAX"))
    published = json.loads((C.STUDIES / "portfolio/002-core-plus-m4ux/results/summary.json").read_text())
    pub = next(r["irr"] for r in published["configs"] if r["key"] == "S|0.3" and r["panel"] == "long")
    usd = sim("long", None, lens="usd", start=P2.LONG_START, target=0.3, core_band=None)
    ii = abs(P2.stats(usd, P.rf)["irr"] / pub - 1)
    iii_res = sim("long", by["C|IMA-B 5|1.0"], start=C.START, cost=0.0, tax_rate=0.0)
    direct = C.direct_index_account(iii_res.net.flows, G["long"]["brazil"]["IMA-B 5"], C.ACCOUNT["initial"])
    i["initial_scaled_at"] = first_trade
    return {"i_tax_in_reais_vs_fx": i, "ii_portfolio_002_irr": {"rebuilt": P2.stats(usd, P.rf)["irr"], "published": pub, "gap": ii},
            "iii_all_in_ima_b_5": {"account": float(iii_res.net.equity.iloc[-1]), "direct": direct, "gap": abs(float(iii_res.net.equity.iloc[-1]) / direct - 1)},
            "tolerance": {"i": 1e-6, "ii": 1e-9, "iii": 1e-9}}


def gates(rets: dict) -> dict:
    by = {c.key: c for c in C.configs()}
    cfg0 = by["F|IMA-B 5|0.2"]
    rf = G["real"]["rf_brl"]

    def curve(mult: float = 1.0) -> pd.Series:
        return C.excess_curve(sim("real", cfg0, start=C.START_REAL, cost=COST * mult).net.unit, rf)

    keys = [c.key for c in C.configs()]
    mat = pd.DataFrame({k: rets[k] for k in keys}).sort_index().to_numpy()
    cfg = {k: v for k, v in META["validation"].items() if isinstance(v, dict)}
    out = run_gates(curve(), config=cfg, rerun=curve, pbo_returns=mat, seed=SEED)
    return {"key": cfg0.key, "passed_required": int(sum(out["passes"].get(g, False) for g in REQUIRED)), **out}


def relative_block(keep: dict, units: dict) -> dict:
    mine = keep["F|IMA-B 5|0.2"]["unit"]
    out = {}
    for name, other in (("100% CDI", units["100% CDI"]), ("S|0.3", keep["S|0.3"]["unit"])):
        out[f"F|IMA-B 5|0.2 over {name}"] = {"summary": relative.relative_summary(relative.relative_equity(mine, other)), "telltale_5y": relative.telltale(relative.windows(mine, other, 5), 5)}
    return out


def context() -> dict:
    idx = G["long"]["P"].C.loc[C.START:C.END].index
    p = C.on_sessions(G["ptax"], idx, "PTAX")
    yrs = (idx[-1] - idx[0]).days / 365.25
    ip = G["ipca"]
    return {"ptax_start": float(p.iloc[0]), "ptax_end": float(p.iloc[-1]), "ptax_a_year": float((p.iloc[-1] / p.iloc[0]) ** (1 / yrs) - 1),
            "ipca_a_year": float((ip.asof(idx[-1]) / ip.asof(idx[0])) ** (1 / yrs) - 1), "years": yrs}


# ---------------------------------------------------------------- summary
def parity(s: dict) -> list[dict]:
    rows = {(r["key"], r["lens"]): r for r in s["configs"]}
    refs = {r["key"]: r for r in s["references"]}
    out = []
    for key, legacy in LEGACY.items():
        if key.startswith("ref "):
            mine = refs[key[4:] if key != "ref 100% CDI" else "100% CDI"] if key != "ref IMA-B" else refs["100% IMA-B"]
        elif key == "1995 S|0.3":
            mine = next(r for r in s["window_1995"] if r["key"] == "S|0.3" and r["lens"] == "brl")
        elif key == "context":
            mine = s["context"]
        else:
            mine = rows[key, "brl"]
        for metric, v in legacy.items():
            if metric in ("irr_usd", "max_dd_usd"):
                u = rows[key, "usd"]
                out.append({"item": key, "metric": metric, "legacy": v, "rebuilt": u["irr" if metric == "irr_usd" else "max_dd"]})
            else:
                out.append({"item": key, "metric": metric, "legacy": v, "rebuilt": mine[metric]})
    return out


def build_summary(rows, w95, real, st, refs, rob, ident, gate, tell, ctx, base_ret) -> dict:
    fam = trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"])
    V = C.verdicts(rows, gate["passed_required"])
    g = gate["gates"]["dsr"]
    s = {"slug": META["slug"], "n_trials": META["n_trials"], "family": META["family"], "seed": SEED, "bars": META["bars"],
         "family_n": {"family_snapshot": fam, "program_snapshot": trials.totals(rows=META["validation"]["dsr"]["ledger_rows"])["program"], "this_study": META["n_trials"]},
         "power": power.p_pass(years=15.7, sharpe=META["power"]["expected_sharpe"], trials=fam),
         "windows": {"start": str(C.START.date()), "end": str(C.END.date()), "start_1995": str(C.START_1995.date()), "start_real": str(C.START_REAL.date())}, "data": G["data"],
         "configs": rows, "window_1995": w95, "real_panel": real, "starts": st, "references": refs, "robustness": rob, "identities": ident, "gates": gate, "relative": tell,
         "context": ctx, "verdicts": {h: v["pass"] for h, v in V.items()}, "hypotheses": V,
         "dsr": {"family": g["family"], "n_family": g["n_trials_family"], "n_program": g["n_trials_program"], "p_family": g["p_value_family"], "p_program": g["p_value_program"],
                 "sharpe_periodic": g["sr_periodic"], "p_study_only_n62": dsr(base_ret, META["n_trials"])["p_value"]},
         "legacy": LEGACY}
    s["parity"] = parity(s)
    return plain(s)


# ---------------------------------------------------------------- results files
def write_results(s: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    cfg = pd.DataFrame(s["configs"])
    cfg.to_csv(RESULTS / "configs.csv", index=False, float_format="%.6f")
    cfg[cfg["family"] == "S"].to_csv(RESULTS / "sleeve_sweep.csv", index=False, float_format="%.6f")
    cfg[(cfg["family"] == "F")].to_csv(RESULTS / "fixed_income.csv", index=False, float_format="%.6f")
    cfg[cfg["family"] == "C"].to_csv(RESULTS / "bucket_c.csv", index=False, float_format="%.6f")
    for name, key in (("references", "references"), ("starts", "starts"), ("robustness", "robustness"), ("parity", "parity")):
        pd.DataFrame(s[key]).to_csv(RESULTS / f"{name}.csv", index=False, float_format="%.6f")
    pd.DataFrame(s["window_1995"] + s["real_panel"]).to_csv(RESULTS / "windows.csv", index=False, float_format="%.6f")
    (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))


def _pct(x, d=1) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:.{d}f}%"


def _f(x, d=2) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


def _money(x) -> str:
    return "—" if x is None else (f"{x / 1e9:.2f}B" if x >= 1e9 else f"{x / 1e6:.1f}M" if x >= 1e6 else f"{x / 1e3:.0f}k")


def _acct(x: dict, label: str) -> dict:
    return {"account": label, "Final": _money(x["final"]), "IRR": _pct(x["irr"]), "Real IRR": _pct(x.get("irr_real")), "Sharpe": _f(x["sharpe"]), "Max DD": _pct(x["max_dd"]),
            "Worst year": _pct(x["worst_year"]), "2008": _pct(x.get("q_2008"), 0), "2022": _pct(x.get("q_2022"), 0), "Tax paid": _money(x["tax_total"])}


def tables(s: dict) -> str:
    """The markdown tables of the report, from the summary."""
    out = []
    rows = {(r["key"], r["lens"]): r for r in s["configs"]}
    out.append("## The sleeve in reais and in dollars (main window, after the single tax)\n")
    t = []
    for x in C.SHARES:
        a, u = rows[f"S|{x:.1f}", "brl"], rows[f"S|{x:.1f}", "usd"]
        t.append({**_acct(a, f"{x:.0%} sleeve"), "IRR (USD)": _pct(u["irr"]), "Max DD (USD)": _pct(u["max_dd"]), "Sharpe (USD)": _f(u["sharpe"])})
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Fixed income in the bucket C, sleeve 30% (main window, reais)\n")
    t = [_acct(rows["S|0.3", "brl"], "no bucket C (70/30)")]
    for c in META["configs"]["F_fixed_income_choice"]["c"]:
        t += [_acct(rows[f"F|{b}|{c:.1f}", "brl"], f"{b}, {c:.0%}") for b in C.BONDS_F]
    out.append(markdown_table(t, list(t[0])))
    for bond in C.BONDS_C:
        out.append(f"\n## The bucket C from 0% to 100% in {bond} (the rest 70/30)\n")
        t = [_acct(rows["S|0.3", "brl"], "0% (70/30)")] + [_acct(rows[f"C|{bond}|{c:.1f}", "brl"], f"{c:.0%}") for c in META["configs"]["C_bucket_c_sweep"]["c"]]
        out.append(markdown_table(t, list(t[0])))
    out.append("\n## The rule of portfolio/002 against the one run here (30% sleeve, reais)\n")
    t = [_acct(rows["P002", "brl"], "portfolio/002's rule (no core band)"), _acct(rows["S|0.3", "brl"], "with core band 5 points (this study)")]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## References in reais, same contribution and tax\n")
    t = [_acct(r, r["key"]) for r in s["references"]]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Windows (1995 and the real ETFs since 2011)\n")
    t = [{"window": r["window"], "account": r["key"], "lens": r["lens"], "IRR": _pct(r["irr"]), "Sharpe": _f(r["sharpe"]), "Max DD": _pct(r["max_dd"]), "Worst year": _pct(r["worst_year"])}
         for r in s["window_1995"] + s["real_panel"]]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Entry dates (reais)\n")
    t = [{"start": r["start"], "account": r["key"], "IRR": _pct(r["irr"]), "Sharpe": _f(r["sharpe"]), "Max DD": _pct(r["max_dd"]), "Worst year": _pct(r["worst_year"])} for r in s["starts"]]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## The crashes (the unit curve over each S&P 500 peak-to-trough window, reais)\n")
    t = [{"account": k, **{c: _pct(rows[k, "brl"][f"q_{c}"], 0) for c in C.CRASHES}} for k in ("S|0.0", "S|0.3", "F|IMA-B 5|0.2", "F|IEF|0.2", "F|ZROZ|0.2", "F|CDI|0.2")]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Costs, delay, the same close and the ETF fee (reais)\n")
    t = [{"account": r["key"], "case": r["case"], "IRR": _pct(r["irr"]), "Sharpe": _f(r["sharpe"]), "Max DD": _pct(r["max_dd"])} for r in s["robustness"]]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Gates on the excess over the CDI (F|IMA-B 5|0.2, real panel)\n")
    gt = s["gates"]
    t = [{"gate": g, "pass": "yes" if gt["passes"].get(g) else "no"} for g in gt["passes"]]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Identities\n")
    i = s["identities"]
    t = [{"identity": "i: tax in reais vs `fx` (realized, max rel. gap)", "value": f"{i['i_tax_in_reais_vs_fx']['tax_realized']:.2e}"}, {"identity": "i: final equity rel. gap", "value": f"{i['i_tax_in_reais_vs_fx']['equity_final']:.2e}"},
         {"identity": "ii: S|0.3 in dollars vs portfolio/002's IRR (rel. gap)", "value": f"{i['ii_portfolio_002_irr']['gap']:.2e}"}, {"identity": "iii: all in IMA-B 5 vs direct (rel. gap)", "value": f"{i['iii_all_in_ima_b_5']['gap']:.2e}"}]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Context of the window\n")
    t = [{"measure": k, "value": _f(v, 3)} for k, v in s["context"].items()]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Verdicts\n")
    t = [{"hypothesis": h, "pass": "yes" if ok else "no"} for h, ok in s["verdicts"].items()]
    out.append(markdown_table(t, list(t[0])))
    return "\n\n".join(out) + "\n"


# ---------------------------------------------------------------- figures
def figures(s: dict, keep: dict, units: dict, tell_series: dict) -> None:
    ASSETS.mkdir(exist_ok=True)
    sv = lambda fig, name: charts.save(fig, ASSETS / name)  # noqa: E731
    rows = pd.DataFrame(s["configs"])
    sw = rows[rows["family"] == "S"].assign(share=lambda d: d["key"].str[2:].astype(float))
    f1 = pd.DataFrame({f"IRR in {n}": sw[sw["lens"] == l].set_index("share")["irr"] for l, n in (("brl", "reais"), ("usd", "dollars"))}
                      | {f"Max drawdown in {n}": sw[sw["lens"] == l].set_index("share")["max_dd"] for l, n in (("brl", "reais"), ("usd", "dollars"))})
    sv(charts.line(f1, title="The sleeve from 0% to 100%, in reais and in dollars", subtitle="After the single 15% tax, 5 bps, 10k + 1k a month in each currency, May 2004 to Nov 2026",
                   x_title="share of the account in the sleeve", percent=True, dashes=True), "fig01-sleeve-brl-usd.png")
    br = rows[(rows["lens"] == "brl") & (rows["family"] == "C")].assign(bond=lambda d: d["key"].str.split("|").str[1], c=lambda d: d["key"].str.split("|").str[2].astype(float))
    f2 = pd.DataFrame({f"{m} {b}": br[br["bond"] == b].set_index("c")[col] for col, m in (("irr", "IRR"), ("max_dd", "Max DD")) for b in C.BONDS_C})
    sv(charts.line(f2, title="The bucket C from 10% to 100%, in reais", subtitle="The rest stays 70/30 between the core's funds and the sleeve; after tax, May 2004 to Nov 2026",
                   x_title="share of the account in the bucket C", percent=True, dashes=True), "fig02-bucket-c.png")
    fc = rows[(rows["lens"] == "brl") & (rows["family"] == "F")].assign(bond=lambda d: d["key"].str.split("|").str[1], c=lambda d: d["key"].str.split("|").str[2].astype(float))
    fc = fc.assign(label=lambda d: d["bond"] + " " + (d["c"] * 100).round().astype(int).astype(str) + "%", max_dd=lambda d: d["max_dd"] * 100, irr=lambda d: d["irr"] * 100)
    sv(charts.scatter(fc, x="max_dd", y="irr", label="label", title="The 20 choices of fixed income at 30% sleeve", subtitle="Each point is an account of family F: maximum drawdown against IRR, in reais, after tax",
                      x_title="maximum drawdown (%)", y_title="IRR (% a year)"), "fig03-fixed-income-choice.png")
    curves = pd.DataFrame({"Core alone (S|0.0)": keep["S|0.0"]["unit"], "70/30 (S|0.3)": keep["S|0.3"]["unit"], "20% IMA-B 5 (F|IMA-B 5|0.2)": keep["F|IMA-B 5|0.2"]["unit"], "100% CDI": units["100% CDI"]})
    sv(charts.line(curves, title="Value of one real after tax", subtitle="Time-weighted (contributions are not returns), reais, May 2004 to Nov 2026, log scale", log=True, benchmark="100% CDI", dashes=True),
       "fig04-curves.png")
    f5 = pd.DataFrame(tell_series).assign(parity=1.0)
    sv(charts.line(f5, title="The 20% IMA-B 5 account against the alternatives", subtitle="Relative equity after tax, reais, both = 1 at the start", dashes=True), "fig05-telltale.png")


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
    rows, keep = main_window()
    tick(f"{len(C.configs())} configurations in reais, the sleeve sweep in dollars")
    w95, (real, rets), st, (refs, units) = window_1995(), real_panel(), starts(), references(None)
    tick("1995 window, real panel, entry dates, references")
    rob = robustness()
    ident = identities()
    tick("robustness and identities")
    gate = gates(rets)
    tick("gates")
    rel = relative_block(keep, units)
    tell_series = {"over 100% CDI": relative.relative_equity(keep["F|IMA-B 5|0.2"]["unit"], units["100% CDI"]), "over the 70/30": relative.relative_equity(keep["F|IMA-B 5|0.2"]["unit"], keep["S|0.3"]["unit"])}
    base_ret = rets["F|IMA-B 5|0.2"]
    s = build_summary(rows, w95, real, st, refs, rob, ident, gate, rel, context(), base_ret)
    write_results(s)
    figures(s, keep, units, tell_series)
    tick("written")
    print("\n".join(f"{h}: {'PASS' if ok else 'FAIL'}  {json.dumps(s['hypotheses'][h]['measured'], default=str)[:200]}" for h, ok in s["verdicts"].items()))


if __name__ == "__main__":
    main()
