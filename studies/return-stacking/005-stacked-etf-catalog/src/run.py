"""Study return-stacking/005: the stacked-ETF catalog (post #8): issuer facts, statistics since launch, and how much of each leg a fund carries.

`systemd-run --user --scope -p MemoryMax=10G -p MemorySwapMax=0 uv run python studies/return-stacking/005-stacked-etf-catalog/src/run.py`
writes results/ and assets/ (the figures need a session where the browser opens, not `--pipe`). A catalog has no bars and no gates:
the issuer facts come from catalog.yaml (read from the issuers' pages on meta.as_of), the statistics from `oq_data.store`
through `load_prices`, the leg table from `oq_tools.factors.factor_regression`.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_tools.core.backtest import load_prices
from oq_tools.factors import factor_regression
from oq_tools.report.tables import markdown_table

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
LAST = C.CUTOFF
POST_AUM_DATE = "2026-11-12"  # the post gives AUM "as of Nov 12-13, 2026"
REG = META["regression"]
LEGS = REG["legs"]
# The legs of comment 13 are on Yahoo adjusted closes; parity cells only (meta.parity.cells, copied here so the check is explicit).
COMMENT_13 = {t: tuple(v) for t, v in META["parity"]["cells"].items()}
PARITY_WINDOW = [str(d) for d in META["parity"]["window"]]
EPISODE = [str(d) for d in META["parity"]["episode"]["window"]]
TOL = META["parity"]["tolerance"]
KMLM_SWAP = {"RSST": ["SPY", "KMLM"], "RSBT": ["BND", "KMLM"], "PRAE": ["SPY", "KMLM"]}  # robustness (b)
LEG_CLASS = {"SPY": "Equity", "VT": "Equity", "SPDW": "Equity", "EEM": "Equity", "BND": "Bonds", "GOVT": "Bonds", "IEF": "Bonds",
             "TLT": "Bonds", "SCHP": "Bonds", "DBMF": "Trend", "KMLM": "Trend", "GLD": "Gold or miners", "GDX": "Gold or miners", "PDBC": "Commodities",
             "BTC-USD": "Bitcoin"}
GROUP = {"1": "Alternative-leg stacks (sections 1 to 3)", "2": "Alternative-leg stacks (sections 1 to 3)", "3": "Alternative-leg stacks (sections 1 to 3)"}
OTHER, SPY_GROUP = "Other stacks (sections 4 to 8, new)", "SPY (window of RSST)"


def plain(x):
    """JSON-safe, rounded so two runs write the same bytes."""
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, float):
        return round(x, 6)
    if hasattr(x, "item"):
        return plain(x.item())
    if hasattr(x, "isoformat"):
        return x.isoformat()
    return x


def post_aum_usd_m(text: str | None) -> float | None:
    """The post's AUM cell as $ millions ('$563M', '$1.34B'); a range ('$2M-86M*'), euro and 'n/a' cells are None."""
    m = re.fullmatch(r"\$([\d.]+)([MB])", text or "")
    return float(m.group(1)) * (1000 if m.group(2) == "B" else 1) if m else None


def prices(rows: list[dict]) -> pd.DataFrame:
    wanted = [r["ticker"] for r in rows if r["status"] in ("listed", "watchlist", "new")]
    legs = {leg for v in LEGS.values() for leg in v} | {"SPY", "KMLM"}
    return load_prices(sorted({*wanted, *legs}))


def fund_stats(rows: list[dict], px: pd.DataFrame) -> dict[str, dict]:
    out = {}
    for r in rows:
        t = r["ticker"]
        if r["status"] not in ("listed", "watchlist", "new"):
            continue
        s = px[t].dropna()
        start = C.launch_start(t, r["inception"] or str(s.index[0].date()), s.index[0], C.OVERRIDES)
        stats = C.since_launch_stats(px[t], px["SPY"], start)
        spy = C.since_launch_stats(px["SPY"], px["SPY"], start)
        out[t] = {**stats, "start_override": t in C.OVERRIDES, "first_bar": str(s.index[0].date()), "last_bar": str(s.index[-1].date()),
                  "regression_eligible": C.eligible(start, LAST) and t in LEGS,
                  "spy": {k: spy[k] for k in ("total_return", "cagr", "volatility", "max_drawdown")}}
    return out


def price_move(row: dict, full: pd.DataFrame) -> dict | None:
    """The fund's price change from the post's AUM date (2026-11-12) to the date of today's AUM (the last store bar on or before it): a net-assets gap that
    price explains is not a correction of the post. Undated aggregator figures use 2026-12-11, the date of their prices."""
    if row["ticker"] not in full.columns or not row["aum_usd_m"] or not post_aum_usd_m(row["post_aum"]):
        return None
    end = row["aum_as_of"] if str(row["aum_as_of"])[:2] == "20" else "2026-12-11"
    px = full[row["ticker"]].dropna().loc[:end]
    start = full[row["ticker"]].dropna().loc[:POST_AUM_DATE]
    if not len(start) or not len(px):
        return None
    return {"pct": float((px.iloc[-1] / start.iloc[-1] - 1) * 100), "from": str(start.index[-1].date()), "to": str(px.index[-1].date())}


def regress(fund: str, legs: list[str], freq: str, start: str | None) -> dict:
    res = factor_regression.run(C.regression_body(fund, legs, freq, start, LAST))
    betas = {c["factor"]: {"beta": c["beta"], "t": c["t_stat"], "ci": [c["ci_lower"], c["ci_upper"]]} for c in res["coefficients"]}
    return {"legs": legs, "frequency": freq, "n_obs": res["n_obs"], "start": res["effective_start_date"], "end": res["effective_end_date"],
            "r2": res["r2"], "alpha_pct_per_period": res["alpha"], "alpha_t": res["alpha_t_stat"], "betas": betas,
            "effective_leverage": sum(b["beta"] for b in betas.values())}


def regressions(rows: list[dict], stats: dict[str, dict]) -> tuple[dict, dict]:
    eligible = [t for t, s in stats.items() if s["regression_eligible"]]
    main = {t: regress(t, LEGS[t], REG["frequency"], None) for t in eligible}
    last24 = str(pd.Timestamp(LAST) - pd.DateOffset(years=2))[:10]
    rob = {"a_daily": {t: regress(t, LEGS[t], "DAILY", None) for t in eligible},
           "b_kmlm": {t: regress(t, legs, REG["frequency"], None) for t, legs in KMLM_SWAP.items() if t in eligible},
           "c_last24m": {t: regress(t, LEGS[t], REG["frequency"], last24) for t in eligible}}
    return main, rob


def parity(px: pd.DataFrame) -> dict:
    cut = px.loc[:PARITY_WINDOW[1]]
    cells = {}
    for t, (cagr, dd) in COMMENT_13.items():
        s = C.since_launch_stats(cut[t], cut["SPY"], PARITY_WINDOW[0])
        cells[t] = {"cagr": C.parity_check(s["cagr"], cagr, TOL["cagr_pp"]), "max_drawdown": C.parity_check(s["max_drawdown"], dd, TOL["drawdown_pp"]),
                    "start": s["start"], "end": s["end"]}
    ep = px.loc[EPISODE[0]:EPISODE[1]]
    expected = META["parity"]["episode"]
    episode = {t: {"return": float((ep[t].iloc[-1] / ep[t].iloc[0] - 1) * 100), "post": expected[t]} for t in ("SPY", "RSST")}
    for v in episode.values():
        v["check"] = C.parity_check(v["return"], v["post"], TOL["drawdown_pp"])
    inside = sum(c[k]["within"] for c in cells.values() for k in ("cagr", "max_drawdown")) + sum(v["check"]["within"] for v in episode.values())
    return {"cells": cells, "episode": episode, "cells_total": 2 * len(cells) + len(episode), "cells_within": inside}


def build() -> dict:
    rows = C.load_catalog()
    full = prices(rows)
    px = full.loc[:LAST]
    stats = fund_stats(rows, px)
    main, rob = regressions(rows, stats)
    catalog = []
    for r in rows:
        t = r["ticker"]
        post_aum = post_aum_usd_m(r["post_aum"])
        move = price_move(r, full)
        ratio = r["aum_usd_m"] / post_aum if r["aum_usd_m"] and post_aum else None
        catalog.append({**r, "stats": stats.get(t), "post_aum_usd_m": post_aum, "aum_vs_post": ratio, "price_move_since_post": move,
                        "aum_vs_post_ex_price": ratio / (1 + move["pct"] / 100) if ratio and move else None})
    status = lambda s: sum(r["status"] == s for r in rows)  # noqa: E731
    counts = {"listed": status("listed"), "watchlist": status("watchlist"), "ucits": status("ucits"), "closed": status("closed"),
              "filed": status("filed"), "excluded": status("excluded"), "new_in_rule": status("new"), "with_stats": len(stats),
              "short": sum(s["short"] for s in stats.values()), "regression_eligible": len(main),
              "cagr_available": sum(s["cagr"] is not None for s in stats.values())}
    return plain({"as_of": META["as_of"], "last_session": LAST, "catalog": catalog, "regressions": main, "robustness": rob,
                  "parity": parity(px), "counts": counts})


# ---- tables ----------------------------------------------------------------------------------------------

def t_catalog(s: dict) -> str:
    rows = [{"Ticker": r["ticker"], "Issuer": r["issuer"].split(" (")[0], "Stack": r["stack"], "Leverage": r["leverage"],
             "ER %": r["er_net"] if r["er_net"] is not None else r["er_gross"], "AUM $M": r["aum_usd_m"], "AUM as of": r["aum_as_of"],
             "Inception": r["inception"]} for r in s["catalog"] if r["status"] in ("listed", "watchlist", "new")]
    return markdown_table(rows, list(rows[0]), {"ER %": "{:.2f}", "AUM $M": "{:,.2f}"})


def t_stats(s: dict) -> str:
    rows = [{"Ticker": r["ticker"], "From": r["stats"]["start"], "Sessions": r["stats"]["sessions"], "Total %": r["stats"]["total_return"],
             "CAGR %": r["stats"]["cagr"] if r["stats"]["cagr"] is not None else "n/a <1y", "Vol %": r["stats"]["volatility"],
             "Max DD %": r["stats"]["max_drawdown"], "SPY max DD %": r["stats"]["spy"]["max_drawdown"],
             "Corr SPY d": r["stats"]["corr_spy_daily"], "Corr SPY w": r["stats"]["corr_spy_weekly"],
             "Flag": "short" if r["stats"]["short"] else ""} for r in s["catalog"] if r["stats"]]
    return markdown_table(rows, list(rows[0]), {"Total %": "{:+.1f}", "CAGR %": "{:.1f}", "Vol %": "{:.1f}", "Max DD %": "{:.1f}",
                                                "SPY max DD %": "{:.1f}", "Corr SPY d": "{:.2f}", "Corr SPY w": "{:.2f}"})


def t_legs(s: dict) -> str:
    rows = []
    for t, g in s["regressions"].items():
        issuer = next(r["leverage_x"] for r in s["catalog"] if r["ticker"] == t)
        rows.append({"Fund": t, "Legs": ", ".join(g["betas"]), "Betas": ", ".join(f"{b['beta']:.2f}" for b in g["betas"].values()),
                     "t": ", ".join(f"{b['t']:.1f}" for b in g["betas"].values()), "Sum of betas": g["effective_leverage"], "Issuer": issuer,
                     "Alpha %/mo": g["alpha_pct_per_period"], "R2": g["r2"], "n": g["n_obs"]})
    return markdown_table(rows, list(rows[0]), {"Sum of betas": "{:.2f}", "Issuer": "{:.2f}", "Alpha %/mo": "{:+.2f}", "R2": "{:.2f}"})


def t_robustness(s: dict) -> str:
    rows = []
    for t, g in s["regressions"].items():
        row = {"Fund": t, "Base betas": ", ".join(f"{b['beta']:.2f}" for b in g["betas"].values()), "Base R2": g["r2"]}
        for key, label in (("a_daily", "Daily"), ("c_last24m", "Last 24m")):
            h = s["robustness"][key][t]
            row[f"{label} betas"] = ", ".join(f"{b['beta']:.2f}" for b in h["betas"].values())
            row[f"{label} R2"] = h["r2"]
        k = s["robustness"]["b_kmlm"].get(t)
        row["KMLM betas"] = ", ".join(f"{b['beta']:.2f}" for b in k["betas"].values()) if k else None
        row["KMLM R2"] = k["r2"] if k else None
        rows.append(row)
    return markdown_table(rows, list(rows[0]), {c: "{:.2f}" for c in ("Base R2", "Daily R2", "Last 24m R2", "KMLM R2")})


def t_parity(s: dict) -> str:
    p = s["parity"]
    rows = [{"Fund": t, "CAGR here": c["cagr"]["store"], "CAGR comment": c["cagr"]["post"], "diff pp": c["cagr"]["diff"],
             "DD here": c["max_drawdown"]["store"], "DD comment": c["max_drawdown"]["post"], "diff DD pp": c["max_drawdown"]["diff"],
             "Inside": "yes" if c["cagr"]["within"] and c["max_drawdown"]["within"] else "no"} for t, c in p["cells"].items()]
    rows += [{"Fund": f"{t} {EPISODE[0]} to {EPISODE[1]}", "CAGR here": None, "CAGR comment": None, "diff pp": None, "DD here": v["return"],
              "DD comment": v["post"], "diff DD pp": v["check"]["diff"], "Inside": "yes" if v["check"]["within"] else "no"} for t, v in p["episode"].items()]
    return markdown_table(rows, list(rows[0]), {c: "{:.1f}" for c in ("CAGR here", "CAGR comment", "DD here", "DD comment")} | {"diff pp": "{:+.1f}", "diff DD pp": "{:+.1f}"})


def t_post(s: dict) -> str:
    rows = [{"Ticker": r["ticker"], "Post stack": r["post_stack"], "Post leverage": r["post_leverage"], "Post AUM": r["post_aum"],
             "AUM now $M": r["aum_usd_m"], "Price move %": r["price_move_since_post"]["pct"] if r["price_move_since_post"] else None,
             "Now / post": r["aum_vs_post"], "Now / post, price removed": r["aum_vs_post_ex_price"]} for r in s["catalog"] if r["status"] in ("listed", "watchlist", "new") and r["post_stack"]]
    return markdown_table(rows, list(rows[0]), {"AUM now $M": "{:,.2f}", "Price move %": "{:+.1f}", "Now / post": "{:.2f}", "Now / post, price removed": "{:.2f}"})


TABLES = (t_catalog, t_stats, t_legs, t_robustness, t_parity, t_post)


# ---- figures and files ---------------------------------------------------------------------------------------

def figures(s: dict) -> None:
    from oq_tools.report import charts
    held = [r for r in s["catalog"] if r["stats"]]
    risk = pd.DataFrame([{"ticker": r["ticker"], "cagr": r["stats"]["cagr"], "vol": r["stats"]["volatility"], "group": GROUP.get(r["section"][0], OTHER)}
                         for r in held if r["stats"]["cagr"] is not None])
    spy = next(r["stats"]["spy"] for r in held if r["ticker"] == "RSST")
    risk.loc[len(risk)] = ["SPY", spy["cagr"], spy["volatility"], SPY_GROUP]
    f = charts.scatter(risk, x="vol", y="cagr", label="ticker", color="group", title="Volatility and CAGR since launch, funds with at least one year",
                       subtitle=f"Total return of the store's adjusted price to {s['last_session']}; each fund from its own launch, so windows differ",
                       x_title="annualised volatility (%)", y_title="CAGR (%)")
    charts.save(f, ASSETS / "fig01-risk-return.png")
    betas = pd.DataFrame({t: {} for t in s["regressions"]}).T
    classes = {}
    for t, g in s["regressions"].items():
        for leg, b in g["betas"].items():
            classes.setdefault(LEG_CLASS[leg], {})
            classes[LEG_CLASS[leg]][t] = classes[LEG_CLASS[leg]].get(t, 0.0) + b["beta"]
    betas = pd.DataFrame(classes).reindex(list(s["regressions"])).fillna(0.0)
    betas["Total (effective leverage)"] = betas.sum(axis=1)
    text = betas.map(lambda v: "" if v == 0 else f"{v:.2f}")  # a blank cell is a leg the fund does not have; the number is the second channel
    f = charts.heatmap(betas, title="How much of each leg the funds carry (monthly regression on the legs)", text=text,
                       subtitle="Sum of the betas by leg class, funds older than two years; the last column is the effective leverage")
    charts.save(f, ASSETS / "fig02-leg-betas.png")
    corr = pd.DataFrame({"Daily correlation with SPY": {r["ticker"]: r["stats"]["corr_spy_daily"] for r in held}}).sort_values("Daily correlation with SPY", ascending=False)
    f = charts.bar(corr, title="Correlation of daily returns with SPY since launch", orientation="h", value_format="{:.2f}",
                   subtitle="Funds with under 60 sessions (SPXP, DBAR, SMTJ, WSLS) are shown but not read; each fund from its own launch")
    charts.save(f, ASSETS / "fig03-corr-spy.png")


def write(s: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(s)}" for t in TABLES) + "\n")
    cols = ["ticker", "section", "status", "issuer", "stack", "leverage", "er_net", "er_gross", "aum_usd_m", "aum_as_of", "inception", "read_on",
            "start", "sessions", "total_return", "cagr", "volatility", "max_drawdown", "corr_spy_daily", "corr_spy_weekly", "short"]
    with (RESULTS / "catalog.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in s["catalog"]:
            flat = {**r, **(r["stats"] or {})}
            w.writerow(["" if flat.get(c) is None else flat[c] for c in cols])


def main() -> None:
    s = build()
    write(s)
    figures(s)
    print(json.dumps(s["counts"]), "parity", s["parity"]["cells_within"], "of", s["parity"]["cells_total"], file=sys.stderr)


if __name__ == "__main__":
    main()
