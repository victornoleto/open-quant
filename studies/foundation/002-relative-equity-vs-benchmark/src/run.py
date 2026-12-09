"""Study foundation/002: the three strategies of the original post judged against SPY by relative equity and the telltale.

`uv run python studies/foundation/002-relative-equity-vs-benchmark/src/run.py` writes results/ and assets/ and prints the
REPORT tables. Bars and gates come from meta.yaml, written before the first run.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import strategies as S  # noqa: E402

from oq_tools.core import sim
from oq_tools.core.backtest import load_prices, stats
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation.gates import run_gates

STUDY = Path(__file__).resolve().parents[1]
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
SERIES = {"QQQ": "QQQSIM", "QLD": "QLDSIM", "ZROZ": "ZROZSIM", "UPRO": "UPROSIM", "TMF": "TMFSIM", "SPY": "SPYSIM"}
START, PEAK_2000, POST_DATE = "1986-01-02", "2000-03-24", "2026-05-06"
BENCH = "SPY"
NAMES = ("QLD/ZROZ SMA200", "QLD/ZROZ vote 2", "HFEA 55/45")
HORIZONS = (1, 3, 5, 10, 15, 20, 30)
CRISES = {"1987 crash": ("1987-08-25", "1987-12-04"), "2000-02 dot-com": ("2000-03-24", "2002-10-09"),
          "2007-09 GFC": ("2007-10-09", "2009-03-09"), "2020 COVID": ("2020-02-19", "2020-03-23"),
          "2022 rates": ("2022-01-03", "2022-10-12")}
INITIAL = 10_000.0


def prices() -> pd.DataFrame:
    px = load_prices(list(SERIES.values())).rename(columns={v: k for k, v in SERIES.items()})
    return px.loc[START:].dropna()


def rules(px: pd.DataFrame) -> dict[str, tuple[pd.DataFrame, pd.DatetimeIndex | None, str]]:
    """name → (target weights, forced rebalance dates, off leg for D+1)."""
    return {NAMES[0]: (S.sma200(px["QQQ"], "QLD", "ZROZ"), None, "ZROZ"),
            NAMES[1]: (S.vote2(px["QQQ"], "QLD", "ZROZ"), None, "ZROZ"),
            NAMES[2]: (S.hfea(px.index), S.quarter_ends(px.index), "TMF")}


def simulate(w: pd.DataFrame, px: pd.DataFrame, cost: float, schedule=None) -> pd.Series:
    # Close-only series: orders fill at the close of the signal day (the reference site's convention).
    return sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule,
                        initial=INITIAL).gross.equity


def headline(eq: pd.Series) -> dict:
    st = stats(eq, float(eq.iloc[-1]), np.zeros(len(eq) - 1), float(eq.iloc[0]))
    return {"cagr": st["cagr"] / 100, "sharpe": float(st["sharpe"]), "max_drawdown": st["max_drawdown"] / 100,
            "end_multiple": float(eq.iloc[-1] / eq.iloc[0])}


def lens(eq: pd.Series, bench: pd.Series) -> dict:
    """The two relative lenses on one curve: the post's (from the start) and the telltale at 10 and 20 years."""
    ratio = relative_equity(eq, bench)
    out = {"relative": relative_summary(ratio, warmup=META["bars"]["warmup"])}
    for h in META["bars"]["telltale"]["horizons"]:
        t = telltale(windows(eq, bench, h, warmup=META["bars"]["warmup"]), h)
        out[f"telltale_{h}y"] = {k: t[k] for k in ("p_gt1", "median", "excess_ann_p50", "n_windows", "independent")}
    return out


def crisis_rows(eq: pd.Series, bench: pd.Series) -> list[dict]:
    ratio = relative_equity(eq, bench)
    peak_dd = eq / eq.cummax() - 1
    rows = []
    for name, (a, b) in CRISES.items():
        trough = eq.loc[a:b].idxmin()
        inside = relative_summary(relative_equity(eq.loc[a:b], bench.loc[a:b]), warmup=0)
        rows.append({"crisis": name, "trough": trough.strftime("%Y-%m-%d"), "drawdown": float(peak_dd[trough]),
                     "ratio_at_trough": float(ratio[trough]), "pct_above_inside": inside["pct_above"],
                     "ratio_end_of_crisis": inside["end"]})
    return rows


def verdicts(item: dict) -> dict:
    bars = META["bars"]
    tel = bars["telltale"]
    post = item["relative"]["pct_above"] >= bars["post_pct_above"]
    tt = all(item[f"telltale_{h}y"]["p_gt1"] >= tel["min_p"] and item[f"telltale_{h}y"]["excess_ann_p50"]
             >= tel["min_excess"] for h in tel["horizons"])
    return {"post_bar": post, "telltale_bar": tt}


def run() -> tuple[dict, dict]:
    px = prices()
    bench = px[BENCH] / px[BENCH].iloc[0] * INITIAL
    base_cost = META["costs"]["base_bps"] / 10_000
    out = {"window": [px.index[0].strftime("%Y-%m-%d"), px.index[-1].strftime("%Y-%m-%d")],
           "benchmark": {"name": BENCH, **headline(bench)}, "strategies": {}}
    curves, base = {}, {}
    for name, (w, schedule, off) in rules(px).items():
        variants = {"base": simulate(w, px, base_cost, schedule), "no_cost": simulate(w, px, 0.0, schedule),
                    **{f"cost_{m}x": simulate(w, px, base_cost * m, schedule) for m in META["costs"]["stress"]},
                    "d_plus_1": simulate(S.d_plus_1(w, off), px, base_cost, schedule)}
        eq = variants["base"]
        item = {**headline(eq), **lens(eq, bench)}
        item["from_2000_peak"] = relative_summary(relative_equity(eq.loc[PEAK_2000:], bench.loc[PEAK_2000:]),
                                                  warmup=0)
        item["telltale"] = {h: telltale(windows(eq, bench, h, warmup=META["bars"]["warmup"]), h) for h in HORIZONS}
        item["crises"] = crisis_rows(eq, bench)
        item["robustness"] = {k: {**headline(v), **lens(v, bench)} for k, v in variants.items()}
        item["verdicts"] = verdicts(item)
        # The post's own conditions as far as they are known: no cost, history up to its publication date.
        cut = simulate(w.loc[:POST_DATE], px.loc[:POST_DATE], 0.0, schedule)
        item["post_conditions"] = {**headline(cut), "relative": relative_summary(
            relative_equity(cut, bench.loc[:POST_DATE]), warmup=META["bars"]["warmup"])}
        out["strategies"][name] = item
        curves[name], base[name] = variants, (w, schedule)
    matrix = np.column_stack([curves[n]["base"].pct_change().dropna().to_numpy() for n in NAMES])
    for name in NAMES:
        w, schedule = base[name]
        g = run_gates(curves[name]["base"], config=META["validation"], pbo_returns=matrix, seed=META["seed"],
                      rerun=lambda m, w=w, schedule=schedule: simulate(w, px, base_cost * m, schedule))
        out["strategies"][name]["gates"] = {"passes": g["passes"], "overall_pass": g["overall_pass"],
                                            "detail": g["gates"]}
    return out, {"curves": curves, "bench": bench}


# ---- REPORT tables ---------------------------------------------------------------------------------

PCT = "{:.1%}"


def summary_table(s: dict) -> str:
    rows = [{"Strategy": n, "CAGR": v["cagr"], "Sharpe": v["sharpe"], "Max DD": v["max_drawdown"],
             "End × start": v["end_multiple"], "Days above SPY": v["relative"]["pct_above"],
             "Min ratio": v["relative"]["min"], "End ratio": v["relative"]["end"],
             "Excess / yr": v["relative"]["excess_cagr"]} for n, v in s["strategies"].items()]
    b = s["benchmark"]
    rows.append({"Strategy": "SPY (benchmark)", "CAGR": b["cagr"], "Sharpe": b["sharpe"], "Max DD": b["max_drawdown"],
                 "End × start": b["end_multiple"]})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe": "{:.2f}", "Max DD": PCT, "End × start": "{:.0f}",
                                                "Days above SPY": "{:.2%}", "Min ratio": "{:.2f}",
                                                "End ratio": "{:.1f}", "Excess / yr": PCT})


def start_table(s: dict) -> str:
    rows = [{"Strategy": n, "From": start, "Days above SPY": r["pct_above"], "Min ratio": r["min"],
             "Min on": r["min_date"], "End ratio": r["end"], "Excess / yr": r["excess_cagr"]}
            for n, v in s["strategies"].items()
            for start, r in ((s["window"][0], {**v["relative"], "pct_above": v["relative"]["pct_above"]}),
                             (PEAK_2000, v["from_2000_peak"]))]
    return markdown_table(rows, list(rows[0]), {"Days above SPY": "{:.1%}", "Min ratio": "{:.2f}",
                                                "End ratio": "{:.2f}", "Excess / yr": PCT})


def telltale_table(s: dict) -> str:
    rows = [{"Strategy": n, "Horizon (y)": h, "Windows": t["n_windows"], "Independent": t["independent"],
             "P(ratio > 1)": t["p_gt1"], "Median ratio": t["median"], "p10 ratio": t["p10"],
             "Excess / yr (median)": t["excess_ann_p50"], "Mean when behind": t["mean_when_lose"]}
            for n, v in s["strategies"].items() for h, t in v["telltale"].items()]
    return markdown_table(rows, list(rows[0]), {"P(ratio > 1)": PCT, "Median ratio": "{:.2f}", "p10 ratio": "{:.2f}",
                                                "Excess / yr (median)": PCT, "Mean when behind": "{:.2f}"})


def crisis_table(s: dict) -> str:
    rows = [{"Strategy": n, "Crisis": c["crisis"], "Trough": c["trough"], "Drawdown": c["drawdown"],
             "Ratio at trough (from 1986)": c["ratio_at_trough"], "Days above SPY inside": c["pct_above_inside"],
             "Ratio at crisis end (from crisis start)": c["ratio_end_of_crisis"]}
            for n, v in s["strategies"].items() for c in v["crises"]]
    return markdown_table(rows, list(rows[0]), {"Drawdown": PCT, "Ratio at trough (from 1986)": "{:.2f}",
                                                "Days above SPY inside": PCT,
                                                "Ratio at crisis end (from crisis start)": "{:.2f}"})


def robustness_table(s: dict) -> str:
    h = META["bars"]["telltale"]["horizons"]
    rows = [{"Strategy": n, "Variant": k, "CAGR": r["cagr"], "Sharpe": r["sharpe"],
             "Days above SPY": r["relative"]["pct_above"],
             **{f"P(>1) {y}y": r[f"telltale_{y}y"]["p_gt1"] for y in h},
             **{f"Excess {y}y": r[f"telltale_{y}y"]["excess_ann_p50"] for y in h}}
            for n, v in s["strategies"].items() for k, r in v["robustness"].items()]
    fmt = {"CAGR": PCT, "Sharpe": "{:.2f}", "Days above SPY": PCT}
    fmt.update({c: PCT for c in rows[0] if c.startswith(("P(", "Excess"))})
    return markdown_table(rows, list(rows[0]), fmt)


def gates_table(s: dict) -> str:
    names = list(next(iter(s["strategies"].values()))["gates"]["passes"])
    rows = [{"Strategy": n, **{g: "pass" if v["gates"]["passes"][g] else "fail" for g in names},
             "Required 5": "pass" if v["gates"]["overall_pass"] else "fail",
             "Post bar": "pass" if v["verdicts"]["post_bar"] else "fail",
             "Telltale bar": "pass" if v["verdicts"]["telltale_bar"] else "fail"} for n, v in s["strategies"].items()]
    return markdown_table(rows, list(rows[0]))


POST = {NAMES[0]: {"sharpe": 0.752, "max_drawdown": -0.75, "pct_above": 0.9983, "min": None, "end": 60.5},
        NAMES[1]: {"sharpe": 0.853, "max_drawdown": -0.75, "pct_above": 1.0, "min": 1.44, "end": 256.0},
        NAMES[2]: {"sharpe": 0.653, "max_drawdown": None, "pct_above": 0.59, "min": 0.38, "end": 4.5}}


def changed_table(s: dict) -> str:
    rows = []
    for n, post in POST.items():
        v = s["strategies"][n]
        now = {"sharpe": v["sharpe"], "max_drawdown": v["max_drawdown"], "pct_above": v["relative"]["pct_above"],
               "min": v["relative"]["min"], "end": v["relative"]["end"]}
        pc = v["post_conditions"]
        cond = {"sharpe": pc["sharpe"], "max_drawdown": pc["max_drawdown"], "pct_above": pc["relative"]["pct_above"],
                "min": pc["relative"]["min"], "end": pc["relative"]["end"]}
        for key, label, fmt in (("sharpe", "Sharpe", "{:.3f}"), ("max_drawdown", "Max DD", "{:.0%}"),
                                ("pct_above", "Days above SPY", "{:.2%}"), ("min", "Min ratio (post-warmup)", "{:.2f}"),
                                ("end", "End ratio", "{:.1f}")):
            rows.append({"Strategy": n, "Metric": label,
                         "Post #53": "—" if post[key] is None else fmt.format(post[key]),
                         "No cost, to the post's date": fmt.format(cond[key]), "Now (base)": fmt.format(now[key])})
    return markdown_table(rows, ["Strategy", "Metric", "Post #53", "No cost, to the post's date", "Now (base)"])


TABLES = (summary_table, start_table, telltale_table, crisis_table, robustness_table, gates_table, changed_table)


# ---- figures ---------------------------------------------------------------------------------------

def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    curves, bench = extra["curves"], extra["bench"]
    eq = pd.DataFrame({n: c["base"] for n, c in curves.items()} | {BENCH: bench})
    charts.save(charts.line(eq / eq.iloc[0], title="Growth of 1, 1986-2026", log=True, benchmark=BENCH,
                            y_title="growth of 1 (log)", x_title="date",
                            subtitle="Simulated LETF series from the market store, 5 bps a side"),
                ASSETS / "fig01-equity.png")
    ratio = pd.DataFrame({n: relative_equity(c["base"], bench) for n, c in curves.items()})
    ratio[BENCH] = 1.0
    charts.save(charts.line(ratio, title="Equity relative to SPY, from 1986", log=True, benchmark=BENCH,
                            y_title="strategy ÷ SPY (log)", x_title="date",
                            subtitle="The original post's lens: above 1 the strategy is ahead of buy-and-hold"),
                ASSETS / "fig02-relative-1986.png")
    late = pd.DataFrame({n: relative_equity(c["base"].loc[PEAK_2000:], bench.loc[PEAK_2000:])
                         for n, c in curves.items()})
    late[BENCH] = 1.0
    charts.save(charts.line(late, title="Equity relative to SPY, entering at the 2000 peak", log=True,
                            benchmark=BENCH, y_title="strategy ÷ SPY (log)", x_title="date",
                            subtitle="Same strategies, start moved to 2000-03-24"),
                ASSETS / "fig03-relative-2000.png")
    p = pd.DataFrame({n: {h: v["telltale"][str(h)]["p_gt1"] for h in HORIZONS} for n, v in s["strategies"].items()})
    p.index.name = "horizon (years)"
    charts.save(charts.line(p, title="P(strategy ends ahead of SPY) by holding period", percent=True,
                            y_title="share of entry dates with ratio > 1", x_title="holding period (years)",
                            subtitle="Entering on every session after a one-year warmup"),
                ASSETS / "fig04-telltale.png")
    main = NAMES[0]
    sm = curves[main]["base"]
    rel = relative_equity(sm, bench)
    dd = pd.DataFrame({f"{main}, absolute": sm / sm.cummax() - 1, f"{main}, relative to SPY": rel / rel.cummax() - 1,
                       BENCH: bench / bench.cummax() - 1})
    charts.save(charts.line(dd, title="Drawdown: absolute and relative to SPY", percent=True, benchmark=BENCH,
                            y_title="drawdown", x_title="date",
                            subtitle="The relative drawdown measures the fall of the strategy ÷ SPY ratio"),
                ASSETS / "fig05-drawdowns.png")


def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer, np.floating)):
        return o.item()
    return o


def main() -> None:
    summary, extra = run()
    summary = _plain(summary)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    figures(summary, extra)
    print("\n\n".join(t(summary) for t in TABLES))


if __name__ == "__main__":
    main()
