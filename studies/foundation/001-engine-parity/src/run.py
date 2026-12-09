"""Study foundation/001: runs the cross-library cases, writes results/crosslib.json, the figures and the REPORT tables.

`uv run --with bt --with vectorbt --with quantstats python studies/foundation/001-engine-parity/src/run.py`
The parity summary (results/parity.json) comes from parity.py, run against the private suite.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crosslib  # noqa: E402

from oq_tools.report.tables import markdown_table

STUDY = Path(__file__).resolve().parents[1]
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"


def stat_check(curve: pd.Series) -> dict:
    """oq_tools' own statistics (risk-free 0) against quantstats on the same curve.

    Conventions differ and are aligned where quantstats allows it: quantstats counts years as returns / `periods`
    (252 by default), oq_tools as calendar days / 365.25, so `periods` is set to the calendar rate. Sharpe is left
    as is: quantstats uses the sample standard deviation (ddof 1), oq_tools the population one (ddof 0), a relative
    difference of about 1 / (2n)."""
    import quantstats as qs
    from oq_tools.core.backtest import stats

    rets = curve.pct_change().dropna()
    ours = stats(curve, float(curve.iloc[-1]), np.zeros(len(curve) - 1), float(curve.iloc[0]))
    per_year = len(rets) / ((curve.index[-1] - curve.index[0]).days / 365.25)
    theirs = {"cagr": float(qs.stats.cagr(rets, periods=per_year)) * 100, "sharpe": float(qs.stats.sharpe(rets, periods=252)),
              "max_drawdown": float(qs.stats.max_drawdown(curve)) * 100}
    return {k: {"oq_tools": float(ours[k]), "quantstats": theirs[k]} for k in theirs}


def run_cases() -> tuple[dict, dict]:
    results, curves = {}, {}
    for case in crosslib.CASES:
        px = crosslib.prices(case)
        ours = crosslib.ours(case, px)
        with_bt, dates = crosslib.with_bt(case, px)
        with_vbt = crosslib.with_vectorbt(case, px, dates)
        results[case] = {"start": ours.index[0].strftime("%Y-%m-%d"), "end": ours.index[-1].strftime("%Y-%m-%d"),
                         "bt_trade_days": len(dates), "vs_bt": crosslib.compare(ours, with_bt),
                         "vs_vectorbt": crosslib.compare(ours, with_vbt), "stats": stat_check(ours)}
        curves[case] = {"oq_tools": ours, "bt": with_bt, "vectorbt": with_vbt}
    return results, curves


def crosslib_table(results: dict) -> str:
    rows = [{"Case": case, "Library": lib, "Days": r[key]["days"], "Max curve gap": r[key]["max_rel_gap"],
             "Return corr.": r[key]["ret_corr"], "Δ CAGR": r[key]["d_cagr"], "Δ MaxDD": r[key]["d_maxdd"]}
            for case, r in results.items() for lib, key in (("bt", "vs_bt"), ("vectorbt", "vs_vectorbt"))]
    fmt = {"Max curve gap": "{:.1e}", "Return corr.": "{:.12f}", "Δ CAGR": "{:.1e}", "Δ MaxDD": "{:.1e}"}
    return markdown_table(rows, list(rows[0]), fmt)


def stats_table(results: dict) -> str:
    rows = [{"Case": case, "Metric": metric, "oq_tools": v["oq_tools"], "quantstats": v["quantstats"],
             "Difference": v["oq_tools"] - v["quantstats"]}
            for case, r in results.items() for metric, v in r["stats"].items()]
    return markdown_table(rows, list(rows[0]), {"oq_tools": "{:.6f}", "quantstats": "{:.6f}", "Difference": "{:.1e}"})


def parity_table(summary: dict) -> str:
    rows = [{"Tool": tool, **{k: s[k] for k in ("cases", "numeric_fields", "outside_tolerance", "failed_tests")},
             "p99 rel. error": s["p99_rel_err"], "Max rel. error": s["max_rel_err"]}
            for tool, s in summary["tools"].items()]
    return markdown_table(rows, list(rows[0]), {"p99 rel. error": "{:.1e}", "Max rel. error": "{:.1e}"})


def figures(curves: dict) -> None:
    from oq_tools.report import charts

    c = curves["sma200"]  # the busiest case; the other two overlap just as closely (see the table)
    start = c["bt"].index[0]
    df = pd.DataFrame({lib: s.loc[start:] / s.loc[start:].iloc[0] for lib, s in c.items()})
    charts.save(charts.line(df, title="SMA200 timing in three engines", log=True, y_title="growth of 1 (log)", x_title="date",
                            subtitle="SPY above its 200-day average, else IEF; the three lines overlap exactly"),
                ASSETS / "fig01-crosslib-curves.png")
    gaps = {}
    for case, cc in curves.items():
        a, b = cc["oq_tools"].align(cc["bt"], join="inner")
        gaps[case] = ((a / a.iloc[0]) / (b / b.iloc[0]) - 1).abs().resample("ME").max().clip(lower=1e-16)
    charts.save(charts.line(pd.DataFrame(gaps), title="Gap between oq_tools and bt", log=True,
                            y_title="|oq_tools / bt − 1|, monthly max", x_title="month",
                            subtitle="Shrinks as portfolios grow: chart values are rounded to cents"),
                ASSETS / "fig02-crosslib-gap.png")


def main() -> None:
    results, curves = run_cases()
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "crosslib.json").write_text(json.dumps(results, indent=1) + "\n")
    figures(curves)
    tables = [crosslib_table(results), stats_table(results)]
    if (RESULTS / "parity.json").exists():
        tables.append(parity_table(json.loads((RESULTS / "parity.json").read_text())))
    print("\n\n".join(tables))


if __name__ == "__main__":
    main()
