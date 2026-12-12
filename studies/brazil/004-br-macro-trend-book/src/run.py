"""Study brazil/004: a Carver trend book on Brazilian futures proxies with CDI as the floor, then carry, COPOM and skew layers.

`uv run python studies/brazil/004-br-macro-trend-book/src/run.py` writes results/ and assets/ and prints the verdicts. Legs, windows, costs, bars and the
family come from meta.yaml, written before the first run. Reads the market database only through `oq_data.store`; writes nothing to it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

import oq_data.store as store  # noqa: E402
from oq_tools.core import relative  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
WIN = META["windows"]
DATA_START = pd.Timestamp(str(WIN["data_start"]))


def window(name: str) -> tuple[pd.Timestamp, pd.Timestamp]:
    return pd.Timestamp(str(WIN[name]["start"])), pd.Timestamp(str(WIN[name]["end"]))


EVAL, PARITY, LEGACY = window("evaluation"), window("parity"), window("legacy_span")
COSTS = META["costs"]["base"]
BOOK = META["book"]
WEIGHTS = BOOK["blend_weights"]
HEAD, PAR = META["grid"]["headline"], META["grid"]["parity"]
TAX = META["tax"]["rate"]
GATES = {k: v for k, v in META["validation"].items() if k != "series"}


# Calendar-year returns of the legacy parity book, copied from the legacy equity curve after the first run of this study, only to locate the parity gap.
LEGACY_YEARLY = {2004: 0.1073, 2005: 0.0966, 2006: 0.2195, 2007: 0.1503, 2008: 0.1560, 2009: 0.1489, 2010: 0.1646, 2011: 0.1932, 2012: 0.2735,
                 2013: 0.2504, 2014: 0.0792, 2015: 0.4002, 2016: 0.0815, 2017: 0.0815, 2018: 0.0867, 2019: 0.2091, 2020: 0.3147, 2021: 0.0049,
                 2022: -0.0716, 2023: 0.0768, 2024: 0.5039, 2025: 0.2037}


def cell(speed: str, tau: float) -> str:
    return f"{speed}_tau{round(tau * 100):02d}"


def clip(s: pd.Series | pd.DataFrame, w: tuple) -> pd.Series | pd.DataFrame:
    return s.loc[w[0]:w[1]]


# ---------- data ----------

def read(kind: str, name: str, provider: str) -> pd.Series:
    s = store.read(kind, name, provider=provider)
    s.index = pd.DatetimeIndex(s.index).normalize()
    return s.sort_index().loc[: EVAL[1]].astype(float)


def bars(name: str, provider: str, field: str = "c") -> pd.Series:
    s = store.bars(name, provider=provider)[field]
    s.index = pd.DatetimeIndex(s.index).normalize()
    return s.sort_index().loc[: EVAL[1]].astype(float)


def gaps(s: pd.Series) -> list[dict]:
    """Runs of sessions with no value after the series starts: the leg is closed in them."""
    missing = s.loc[s.first_valid_index():].isna()
    run = (missing != missing.shift()).cumsum()[missing]
    return [{"first": f"{x.index[0]:%Y-%m-%d}", "last": f"{x.index[-1]:%Y-%m-%d}", "sessions": int(len(x))} for _, x in run.groupby(run)]


def load() -> dict:
    cdi = read("rate", "SGS12", "bcb").loc[DATA_START:] / 100.0
    calendar = cdi.index
    ptax = read("price", "SGS1", "bcb").loc[DATA_START:]
    irx = bars("^IRX", "yfinance")
    imab = C.splice(read("total", "SGS12466", "bcb"), read("total", "IMA-B", "anbima"), "2023-05-22")
    spot = bars("XAUUSD", "kaggle").loc[DATA_START:]
    gld = bars("GLD", "yfinance", "adj_c")
    y = {t: read("yield", f"BRPRE{t}Y", "tesouro") / 100.0 for t in (1, 2, 3)}     # the store quotes percent a year
    series = {"rates": imab.loc[DATA_START:], "fx": C.leg_fx(ptax, irx), "equity": bars("^BVSP", "yfinance").loc[DATA_START:],
              "gold_brl": C.leg_gold(spot, gld, ptax, "2026-01-30"), "spx_brl": C.leg_in_brl(bars("^SP500TR", "yfinance").loc[DATA_START:], ptax)}
    legs = C.align(series, calendar)
    di1 = C.align({"rates": C.leg_rates_di1(y[2].loc[DATA_START:])}, calendar)["rates"]
    on_cal = C.align({"irx": irx, "slope": y[3] - y[1]}, calendar)
    raw = {"rates": on_cal["slope"], "fx": on_cal["irx"] / 100.0 - 252.0 * cdi}
    target = read("rate", "SGS432", "bcb")
    target = target.reindex(target.index.union(calendar)).ffill().reindex(calendar)
    ibov = C.align({"ibov": series["equity"]}, calendar)["ibov"]
    coverage = {n: {"first": f"{s.first_valid_index():%Y-%m-%d}", "last": f"{s.last_valid_index():%Y-%m-%d}", "sessions_missing": int(s.loc[s.first_valid_index():].isna().sum()),
                    "gaps": gaps(s)}
                for n, s in {**{n: legs[n] for n in legs}, "rates_di1_proxy": di1, "carry_slope": raw["rates"]}.items()}
    return {"cdi": cdi, "legs": legs, "di1": di1, "raw": raw, "target": target, "ibov": ibov, "coverage": coverage}


# ---------- books ----------

def overlay(d: dict, layer: str, variant) -> dict[str, pd.Series]:
    if layer == "carry":
        return C.carry_overlay(d["legs"], d["raw"], variant)
    if layer == "copom":
        return C.copom_overlay(d["legs"], d["target"], int(variant))
    return C.skew_overlay(d["legs"], str(variant))


class Book:
    """One book: its forecasts and positions, re-simulated at any cost multiplier or delay."""

    def __init__(self, d: dict, *, speed: str = HEAD["speed"], tau: float = HEAD["tau"], layers: tuple = (), legs: pd.DataFrame | None = None,
                 trend: pd.DataFrame | None = None) -> None:
        self.d = d
        self.legs = d["legs"] if legs is None else legs
        trend = C.trend_forecasts(self.legs, speed) if trend is None else trend
        self.forecasts = C.stack_forecasts(trend, [(o, w) for o, w in layers])
        self.pos = C.positions(self.forecasts, self.legs, tau, idm=BOOK["idm"], buffer=BOOK["buffer"], gross_cap=BOOK["gross_cap"])
        self.returns, self.pnl, self.cost = self.run()

    def run(self, mult: float = 1.0, lag: int = 1):
        return C.book(self.pos, self.legs, self.d["cdi"], COSTS, lag=lag, cost_mult=mult)

    def describe(self, w: tuple = EVAL) -> dict:
        r = clip(self.returns, w)
        years = (r.index[-1] - r.index[0]).days / 365.25
        return {**C.stats(r, self.d["cdi"], TAX), "turnover": float(clip(self.pos, w).diff().abs().sum().sum() / years),
                "gross": float(clip(self.pos, w).abs().sum(axis=1).mean()), "cost_per_year": float(clip(self.cost, w).sum().sum() / years)}


def gates(equity: pd.Series, matrix: pd.DataFrame, rerun) -> dict:
    res = run_gates(equity, config=GATES, rerun=rerun, pbo_returns=matrix.to_numpy(), seed=SEED)
    return {**res, "n_passed": sum(res["passes"][g] for g in REQUIRED)}


def run_layers(d: dict, trend: pd.DataFrame) -> tuple[dict, Book, list, dict]:
    """The layers in order: the candidate's increment over the last accepted book meets the gates."""
    accepted, base = [], Book(d, trend=trend)
    out, curves = {}, {}
    for layer in META["layers"]["order"]:
        spec, w = META["layers"][layer], WEIGHTS[layer]
        books = {str(v): Book(d, trend=trend, layers=(*[(o, lw) for _, o, lw in accepted], (overlay(d, layer, v), w))) for v in spec["variants"]}
        matrix = pd.DataFrame({v: clip(b.returns - base.returns, EVAL) for v, b in books.items()})
        cand = books[str(spec["candidate"])]
        increment = clip(cand.returns - base.returns, EVAL)
        res = gates(C.curve(increment), matrix, lambda m, c=cand, b=base: C.curve(clip(c.run(m)[0] - b.run(m)[0], EVAL)))
        corr = {}
        for name, forecast in overlay(d, layer, spec["candidate"]).items():
            pair = pd.concat([clip(trend[name], EVAL), clip(forecast, EVAL)], axis=1)
            corr[name] = float(pair.iloc[:, 0].corr(pair.iloc[:, 1]))
        before, after = base.describe(), cand.describe()
        out[layer] = {"candidate": str(spec["candidate"]), "base": [a[0] for a in accepted], "variants": {v: b.describe() for v, b in books.items()},
                      "gates": res, "accepted": res["overall_pass"], "forecast_correlation_with_trend": corr,
                      "increment": {"cagr": after["cagr"] - before["cagr"], "sharpe": after["sharpe"] - before["sharpe"],
                                    "max_drawdown": after["max_drawdown"] - before["max_drawdown"],
                                    "mean_per_year": float(increment.mean() * 252),
                                    "sharpe_of_increment": float(increment.mean() / increment.std() * np.sqrt(252)) if increment.std() > 0 else 0.0}}
        curves[layer] = C.curve(increment)
        if res["overall_pass"]:
            accepted.append((layer, overlay(d, layer, spec["candidate"]), w))
            base = cand
    return out, base, accepted, curves


def telltale(book: pd.Series, bench: pd.Series, years: int) -> dict:
    return relative.telltale(relative.windows(book, bench, years), years)


def build() -> tuple[dict, dict]:
    d = load()
    cdi = d["cdi"]
    trends = {s: C.trend_forecasts(d["legs"], s) for s in META["grid"]["speeds"]}
    grid = {cell(s, t): Book(d, tau=t, trend=trends[s]) for s in META["grid"]["speeds"] for t in META["grid"]["taus"]}
    head_name, par_name = cell(HEAD["speed"], HEAD["tau"]), cell(PAR["speed"], PAR["tau"])
    head, par = grid[head_name], grid[par_name]

    parity = par.describe(PARITY)
    legacy, bar = META["legacy_parity"], META["bars"]
    gap_cagr, gap_mdd = parity["cagr"] - legacy["cagr"], parity["max_drawdown"] - legacy["max_drawdown"]

    parity_years = clip(par.returns, PARITY).groupby(clip(par.returns, PARITY).index.year).apply(lambda r: float((1 + r).prod() - 1))
    parity_yearly = {str(y): {"rebuilt": float(v), "legacy": LEGACY_YEARLY[y]} for y, v in parity_years.items()}

    # Not registered, added after the parity gap was seen: the parity cell with the rates leg continued by the ETF the legacy used (IMAB11), as the store
    # has it today. It describes the data; nothing is chosen from it.
    etf = bars("IMAB11.SA", "yfinance")
    etf_leg = C.align({"rates": C.splice(read("total", "SGS12466", "bcb"), etf, "2023-05-22").loc[DATA_START:]}, cdi.index)["rates"]
    etf_book = Book(d, tau=PAR["tau"], speed=PAR["speed"], legs=d["legs"].assign(rates=etf_leg))
    moves = etf.pct_change().loc["2023-05-23":str(PARITY[1].date())]
    parity_etf = {**etf_book.describe(PARITY), "flat_share": float((moves == 0).mean()), "largest_move": float(moves.abs().max()),
                  "largest_move_date": f"{moves.abs().idxmax():%Y-%m-%d}"}

    excess = pd.DataFrame({n: clip(b.returns - cdi, EVAL) for n, b in grid.items()})
    head_gates = gates(C.curve(excess[head_name]), excess, lambda m: C.curve(clip(head.run(m)[0] - cdi, EVAL)))

    di1_legs = d["legs"].assign(rates=d["di1"])
    di1 = Book(d, legs=di1_legs)

    layers, final, accepted, layer_curves = run_layers(d, trends[HEAD["speed"]])

    stacks = {"trend": head}
    acc = []
    for name, label in (("carry", "trend_carry"), ("copom", "trend_carry_copom"), ("skew", "trend_carry_copom_skew")):
        acc.append((overlay(d, name, META["layers"][name]["candidate"]), WEIGHTS[name]))
        stacks[label] = Book(d, trend=trends[HEAD["speed"]], layers=tuple(acc))
    compositions = {n: {"legacy_span": b.describe(LEGACY), "evaluation": b.describe()} for n, b in stacks.items()}

    fr = clip(final.returns, EVAL)
    eq_book, eq_cdi = C.curve(fr), C.curve(clip(cdi, EVAL))
    ibov = d["ibov"].reindex(eq_book.index.union(d["ibov"].index)).ffill().reindex(eq_book.index)
    eq_ibov = ibov / ibov.iloc[0]
    horizon = bar["h7"]["horizon_years"]
    tell = {"cdi": telltale(eq_book, eq_cdi, horizon), "ibovespa": telltale(eq_book, eq_ibov, horizon)}

    years = (fr.index[-1] - fr.index[0]).days / 365.25
    contributions = {n: {"excess_per_year": float(clip(final.pnl[n], EVAL).sum() / years), "cost_per_year": float(clip(final.cost[n], EVAL).sum() / years),
                         "mean_abs_position": float(clip(final.pos[n], EVAL).abs().mean()), "mean_position": float(clip(final.pos[n], EVAL).mean())}
                     for n in final.pos.columns}
    yearly = {str(y): {"final": float((1 + g).prod() - 1), "trend": float((1 + clip(head.returns, EVAL).loc[str(y)]).prod() - 1),
                       "cdi": float((1 + clip(cdi, EVAL).loc[str(y)]).prod() - 1)} for y, g in fr.groupby(fr.index.year)}

    no_gold = Book(d, legs=d["legs"].drop(columns="gold_brl"), layers=tuple((({k: v for k, v in o.items() if k != "gold_brl"}), w) for _, o, w in accepted))
    robustness = {}
    for label, book in (("trend", head), ("final", final)):
        for mult in META["costs"]["stress"]:
            robustness[f"{label}_costs_{mult}x"] = C.stats(clip(book.run(mult)[0], EVAL), cdi, TAX)
        robustness[f"{label}_one_day_later"] = C.stats(clip(book.run(lag=2)[0], EVAL), cdi, TAX)
        robustness[f"{label}_from_2009"] = C.stats(clip(book.returns, (LEGACY[0], EVAL[1])), cdi, TAX)
    robustness["final_without_gold"] = C.stats(clip(no_gold.returns, EVAL), cdi, TAX)

    ibov_returns = clip(d["ibov"].pct_change(fill_method=None).fillna(0.0), EVAL)
    benchmarks = {"cdi": C.stats(clip(cdi, EVAL), cdi, TAX), "ibovespa": C.stats(ibov_returns, cdi, TAX)}

    s = {
        "window": {"start": f"{clip(head.returns, EVAL).index[0]:%Y-%m-%d}", "end": f"{clip(head.returns, EVAL).index[-1]:%Y-%m-%d}", "years": years},
        "coverage": d["coverage"], "n_trials": META["n_trials"], "headline": head_name,
        "grid": {n: b.describe() for n, b in grid.items()}, "trend_gates": head_gates,
        "parity": {**parity, "cell": par_name, "gap_cagr": gap_cagr, "gap_max_drawdown": gap_mdd, "legacy": legacy, "yearly": parity_yearly},
        "parity_etf_splice_post_hoc": parity_etf,
        "di1_proxy": {**di1.describe(), "first_position": f"{di1.pos['rates'][di1.pos['rates'] != 0].index[0]:%Y-%m-%d}"}, "layers": layers, "accepted": [a[0] for a in accepted], "final": final.describe(),
        "compositions": compositions, "telltale": tell, "contributions": contributions, "yearly": yearly, "robustness": robustness,
        "benchmarks": benchmarks, "positive_excess_years": sum(v["final"] > v["cdi"] for v in yearly.values()),
    }
    hyp = {
        "H1": {"value": {"gap_cagr": gap_cagr, "gap_max_drawdown": gap_mdd}, "pass": abs(gap_cagr) <= bar["h1"]["cagr_tol"] and abs(gap_mdd) <= bar["h1"]["mdd_tol"]},
        "H2": {"value": s["grid"][head_name]["gap"], "pass": s["grid"][head_name]["gap"] >= bar["h2"]["cagr_gap_min"]},
        "H3": {"value": head_gates["n_passed"], "pass": head_gates["overall_pass"]},
        **{h: {"value": layers[n]["gates"]["n_passed"], "pass": layers[n]["accepted"]} for h, n in (("H4", "carry"), ("H5", "copom"), ("H6", "skew"))},
        "H7": {"value": tell["cdi"]["p_gt1"], "pass": tell["cdi"]["p_gt1"] >= bar["h7"]["p_gt1_min"]},
        "H8": {"value": s["di1_proxy"]["gap"], "pass": s["di1_proxy"]["gap"] >= bar["h8"]["cagr_gap_min"]},
    }
    s["hypotheses"] = hyp
    s["verdicts"] = {h: bool(v["pass"]) for h, v in hyp.items()}
    series = {"grid": grid, "head": head, "final": final, "di1": di1, "eq": {"book": eq_book, "cdi": eq_cdi, "ibov": eq_ibov},
              "layer_curves": layer_curves, "cdi": cdi}
    return s, series


# ---------- outputs ----------

def rounded(x):
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return round(float(x), 10) if np.isfinite(x) else None
    return x


def write_results(s: dict, ser: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(rounded(s), indent=1, sort_keys=True) + "\n")
    out = lambda frame, name, **kw: frame.to_csv(RESULTS / name, float_format="%.8f", **kw)  # noqa: E731
    out(pd.DataFrame(s["grid"]).T.rename_axis("cell"), "grid.csv")
    out(pd.DataFrame(s["yearly"]).T.rename_axis("year"), "yearly.csv")
    out(pd.DataFrame(s["robustness"]).T.rename_axis("variant"), "robustness.csv")
    layers = {f"{n}:{v}": x for n, lay in s["layers"].items() for v, x in lay["variants"].items()}
    out(pd.DataFrame(layers).T.rename_axis("layer_variant"), "layers.csv")
    curves = pd.DataFrame({"trend": C.curve(clip(ser["head"].returns, EVAL)), "final": ser["eq"]["book"], "di1_proxy": C.curve(clip(ser["di1"].returns, EVAL)),
                           "cdi": ser["eq"]["cdi"], "ibovespa": ser["eq"]["ibov"]})
    out(curves.rename_axis("date"), "curves.csv")


def figures(s: dict, ser: dict) -> None:
    ASSETS.mkdir(exist_ok=True)
    sv = lambda fig, name: charts.save(fig, ASSETS / name)  # noqa: E731
    span = f"{s['window']['start']} to {s['window']['end']}"
    eq = ser["eq"]
    trend = C.curve(clip(ser["head"].returns, EVAL))
    same = not s["accepted"]
    books = {"Trend book (final)" if same else "Trend book": trend, **({} if same else {"Final book": eq["book"]}),
             "DI1 proxy": C.curve(clip(ser["di1"].returns, EVAL)), "Ibovespa": eq["ibov"], "CDI": eq["cdi"]}
    f1 = pd.DataFrame(books)
    sv(charts.line(f1, title="R$ 1 in the trend book, the CDI and the Ibovespa", subtitle=f"{span}, before tax, log scale", y_title="R$", log=True,
                   benchmark="CDI", dashes=True), "fig01-equity.png")
    f2 = f1.drop(columns="CDI")
    sv(charts.line(f2 / f2.cummax() - 1, title="Drawdowns", subtitle=span, percent=True, dashes=True), "fig02-drawdown.png")
    f3 = pd.DataFrame({f"{n} increment": c for n, c in ser["layer_curves"].items()}) - 1
    f3["no change"] = 0.0
    sv(charts.line(f3, title="What each layer adds to the last accepted book", subtitle=f"{span}; cumulative return of the daily differences", percent=True,
                   benchmark="no change", dashes=True), "fig03-layers.png")
    f4 = pd.DataFrame({"excess over CDI": {n: v["excess_per_year"] for n, v in s["contributions"].items()},
                       "turnover cost": {n: -v["cost_per_year"] for n, v in s["contributions"].items()}})
    fig = charts.bar(f4, title="Contribution of each leg to the final book", subtitle=f"Mean per year, {span}", orientation="h", value_format="{:.2%}")
    sv(fig.update_xaxes(tickformat=".0%"), "fig04-contributions.png")
    win = relative.windows(eq["book"], eq["cdi"], META["bars"]["h7"]["horizon_years"])
    f5 = pd.DataFrame({"final book over CDI": win["ratio"].to_numpy(), "equal": 1.0}, index=pd.DatetimeIndex(win["start"]))
    sv(charts.line(f5, title="Three years in the book against three years at CDI", subtitle="Final wealth ratio by entry date; above 1 the book is ahead",
                   benchmark="equal", dashes=True), "fig05-telltale.png")
    g = pd.DataFrame({f"tau {t:.2f}": {sp: s["grid"][cell(sp, t)]["gap"] for sp in META["grid"]["speeds"]} for t in META["grid"]["taus"]})
    text = g.apply(lambda c: c.map(lambda v: f"{v:+.1%}"))
    sv(charts.heatmap(g, title="CAGR over CDI by speed and volatility target", subtitle=span, text=text), "fig06-grid.png")


def main() -> None:
    s, ser = build()
    write_results(s, ser)
    figures(s, ser)
    print(json.dumps(s["verdicts"]))
    print(json.dumps({"accepted": s["accepted"], "headline_gap": s["grid"][s["headline"]]["gap"], "final": s["final"]["cagr"]}))


if __name__ == "__main__":
    main()
