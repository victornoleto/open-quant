"""Study brazil/007: a fixed income share that follows the real yield, against fixed mixes.

`uv run python studies/brazil/007-brazil-real-yield-tilt/src/run.py` writes results/ and assets/ and prints the
verdicts; `--tables` rebuilds results/tables.md from the written summary with no run; `--quick` is a smoke run with few
Monte Carlo paths that writes to results_quick/. Windows, rule, seeds, bars and the family come from meta.yaml, written
before the first run. Nothing here writes to the database. One process; about a minute.
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.retirement import brl_lifecycle  # noqa: E402
from oq_tools.validation import power, trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.regression import ols_hac  # noqa: E402

META, STUDY, BARS, CONFIGS = C.META, C.STUDY, C.BARS, C.CONFIGS
WIN, MC = META["windows"], META["montecarlo"]
MAIN_START, MAIN_END = str(WIN["main"]["start"]), str(WIN["main"]["end"])
FULL_YEARS = WIN["full_account"]["years"]
MIXES = list(C.MIXES)
PLAN_NAMES = ["rule", *MIXES]
SENSITIVITY = CONFIGS["sensitivity"]
FIGURES = ("fig01-signal", "fig02-wealth", "fig03-regimes", "fig04-windows", "fig05-forecasts", "fig06-montecarlo",
           "fig07-sensitivity", "fig08-matched-weight")
MATCHED_GRID = (0.40, 0.45, 0.50, 0.55, 0.60)   # fixed mixes drawn beside the rule in fig08; not registered


def plain(x):
    """JSON-safe copy: numpy scalars to python, NaN to null, dates and periods to text."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set, frozenset, np.ndarray)):
        return [plain(v) for v in x]
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer, int)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if np.isnan(x) else float(x)
    if isinstance(x, pd.Period):
        return str(x)
    if isinstance(x, (pd.Timestamp, datetime.date)):
        return x.isoformat()[:10]
    return x


# ---- the engine on the history -----------------------------------------------------------------------------

def engine(paths: tuple, plans: list[dict], params: dict, **kw) -> dict:
    return brl_lifecycle.simulate(*paths, C.NAMES, plans, params, **kw)


def account(d: pd.DataFrame, target: np.ndarray, years: int, mult: float = 1.0, **kw) -> dict:
    """One accumulation account of `years` years from the first month of `d`, for the rule and the mixes."""
    idx = np.arange(12 * years)[:, None]
    built = C.plans(target[idx], years)
    return engine(C.paths_of(d, idx), list(built.values()), C.params(mult), **kw)


def accumulation(d: pd.DataFrame, target: np.ndarray, years: int, mult: float = 1.0, starts: int | None = None) -> dict:
    """Real net wealth of every window of `years` years (of the first `starts` start months) by plan."""
    idx = C.windows(len(d), 12 * years)[:, :starts]
    built = C.plans(target[idx], years)
    out = engine(C.paths_of(d, idx), list(built.values()), C.params(mult))
    return dict(zip(PLAN_NAMES, out["wealth_at_retirement_real"].reshape(len(built), idx.shape[1])))


def retirement(d: pd.DataFrame, target: np.ndarray, years: int, mult: float = 1.0) -> dict:
    """Real yearly income (years, windows) by plan of R$ 100 retired at each start month."""
    idx = C.windows(len(d), 12 * years)
    built = C.plans(target[idx], 0, years)
    p = C.params(mult, initial=META["lifecycle"]["retirement_window_initial"], monthly=0.0)
    out = engine(C.paths_of(d, idx), list(built.values()), p)
    return dict(zip(PLAN_NAMES, np.moveaxis(out["income_real"].reshape(years, len(built), idx.shape[1]), 1, 0)))


def versus(wealth: dict) -> dict:
    """The rule against each mix over the windows."""
    return {m: {"share": float(np.mean(wealth["rule"] > wealth[m])),
                "median_ratio": float(np.median(wealth["rule"] / wealth[m])),
                "p10_ratio": float(np.percentile(wealth["rule"] / wealth[m], 10)),
                "p90_ratio": float(np.percentile(wealth["rule"] / wealth[m], 90))} for m in MIXES}


def income_stats(income: dict) -> dict:
    out = {}
    for name, x in income.items():
        m1, m2 = C.metrics(x)
        out[name] = {"m1": m1, "m2": m2, "worst": float(x.min()), "median": float(np.median(x.mean(0)))}
        if name != "rule":
            out[name]["rule_share_higher_mean"] = float(np.mean(income["rule"].mean(0) > x.mean(0)))
    return out


def measure(d: pd.DataFrame, target: np.ndarray, years: int, mult: float = 1.0) -> dict:
    """The numbers of H1 to H3 for one target on the months of `d`."""
    wealth = account(d, target, years, mult)["wealth_at_retirement_real"]
    ten = income_stats(retirement(d, target, 10, mult))
    return {"mean_rf_target": float((1.0 - target).mean()),
            "h1": {m: float(wealth[0] / wealth[i + 1]) for i, m in enumerate(MIXES)},
            "h2": {m: v["share"] for m, v in versus(accumulation(d, target, 10, mult)).items()},
            "h3": {k: {"m1": v["m1"], "m2": v["m2"]} for k, v in ten.items()}}


# ---- blocks of the run -------------------------------------------------------------------------------------

def data_block(d: pd.DataFrame, sig: pd.DataFrame, rate: pd.Series) -> dict:
    share = C.rf_share(rate.to_numpy())
    return {"first": str(d.index[0]), "last": str(d.index[-1]), "months": len(d),
            "proxy_months": {c[:-6]: int(d[c].sum()) for c in d.columns if c.endswith("_proxy")},
            "signal": {"min": float(rate.min()), "max": float(rate.max()), "median": float(rate.median()),
                       "first": float(rate.iloc[0]), "last": float(rate.iloc[-1]),
                       "months_above_5": int((rate > C.SIDE_RATE).sum()), "months_at_or_below_5": int((rate <= C.SIDE_RATE).sum()),
                       "months_at_20": int((rate <= 3).sum()), "months_at_60": int((rate >= 7).sum()),
                       "mean_rf_share": float(share.mean()),
                       "min_month": str(rate.idxmin()), "max_month": str(rate.idxmax())},
            "rate5_months_carried": [str(m) for m in sig.index[sig.rate5_carried & (sig.index <= d.index[-1])]]}


def full_block(d: pd.DataFrame, rate: pd.Series, target: np.ndarray) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """H1 and H4: the account of `FULL_YEARS` years."""
    H = 12 * FULL_YEARS
    out = account(d, target, FULL_YEARS, keep_paths=True, keep_weights=True)
    months = d.index[:H]
    real = out["net_wealth"] / out["deflator"]
    wealth = out["wealth_at_retirement_real"]
    accounts = {n: {"wealth_real": float(wealth[i]), "irr_real": C.irr_real(float(wealth[i]), H, C.PARAMS["monthly"]),
                    "tax_nominal": float(out["tax_accumulation"][i]), "fx_cost_nominal": float(out["fx_cost"][i]),
                    "mean_rf_weight": float(out["weights"][:, i, C.NAMES.index("IMAB5")].mean()),
                    "final_rf_weight": float(out["weights"][-1, i, C.NAMES.index("IMAB5")]),
                    "contributed_real": C.PARAMS["monthly"] * H}
                for i, n in enumerate(PLAN_NAMES)}
    side = rate.iloc[:H].to_numpy() > C.SIDE_RATE
    segments, crossings = C.regimes(side)
    rows, parts = [], {}
    for i, mix in enumerate(MIXES, start=1):
        log_ratio = np.log(real[:, 0].astype(float) / real[:, i].astype(float))
        contributions = C.segment_contributions(log_ratio, segments)
        parts[mix] = {"ratio": float(wealth[0] / wealth[i]), "log_ratio": float(log_ratio[-1]),
                      "contributions": contributions, "largest_share": C.largest_share(contributions)}
        rows += [{"mix": mix, "segment": k + 1, "first": str(months[a]), "last": str(months[b - 1]), "months": b - a,
                  "side": "high" if s else "low", "log_contribution": c,
                  "ratio_at_end": float(np.exp(log_ratio[b - 1]))}
                 for k, ((a, b, s), c) in enumerate(zip(segments, contributions))]
    block = {"months": H, "first": str(months[0]), "last": str(months[-1]), "accounts": accounts, "versus": parts,
             "regimes": {"count": len(segments), "switches": len(segments) - 1, "raw_crossings": crossings,
                         "segments": [{"first": str(months[a]), "last": str(months[b - 1]), "months": b - a,
                                       "side": "high" if s else "low",
                                       "mean_yield": float(rate.iloc[a:b].mean())} for a, b, s in segments]}}
    curve = pd.DataFrame(real, index=months, columns=PLAN_NAMES)
    return block, pd.DataFrame(rows), curve


def windows_block(d: pd.DataFrame, rate: pd.Series, target: np.ndarray) -> tuple[dict, pd.DataFrame]:
    """H2 and the accumulation and retirement windows."""
    out, rows = {"accumulation": {}, "retirement": {}}, []
    for years in WIN["rolling"]["accumulation_years"]:
        wealth = accumulation(d, target, years)
        n = len(wealth["rule"])
        start_rate = rate.iloc[:n].to_numpy()
        early = d.index[:n] < pd.Period("2006-01", "M")
        item = {"windows": n, "without_overlap": len(d) // (12 * years), "versus": versus(wealth)}
        for m in MIXES if years == 10 else ():   # the descriptive regression is registered for ten years
            log_diff = np.log(wealth["rule"].astype(float) / wealth[m].astype(float))
            fit = ols_hac(start_rate / 100.0, log_diff, 12 * years - 1)
            item["versus"][m] |= {"slope": fit["slope"], "r2": fit["r2"], "t": fit["t_slope"]}
        for m in MIXES:
            ahead = wealth["rule"] > wealth[m]
            item["versus"][m] |= {"share_starts_2005": float(ahead[early].mean()),
                                  "share_from_2006": float(ahead[~early].mean())}
        item["starts_2005"] = int(early.sum())
        out["accumulation"][str(years)] = item
        rows += [{"years": years, "start": str(d.index[k]), "yield": start_rate[k],
                  **{f"wealth {p}": float(wealth[p][k]) for p in PLAN_NAMES}} for k in range(n)]
    for years in WIN["rolling"]["retirement_years"]:
        income = retirement(d, target, years)
        n = income["rule"].shape[1]
        out["retirement"][str(years)] = {"windows": n, "without_overlap": len(d) // (12 * years),
                                         "plans": income_stats(income)}
    return out, pd.DataFrame(rows)


def matched_block(d: pd.DataFrame, target: np.ndarray) -> dict:
    """Added after the first run (no bar, not a trial): the rule against a fixed mix holding the mean equity target of
    the same months, which splits timing from average weight. The matched mix knows the mean of months still to
    come, so it is a control and not a strategy."""
    def pair(idx: np.ndarray, years: int) -> tuple[np.ndarray, np.ndarray]:
        own = target[idx]
        both = [C.plan_of(own, years), C.plan_of(C.matched_target(own), years)]
        out = engine(C.paths_of(d, idx), both, C.params())
        return out["wealth_at_retirement_real"].reshape(2, idx.shape[1]).astype(float), own.mean(0)

    windows = {}
    for years in WIN["rolling"]["accumulation_years"]:
        wealth, _ = pair(C.windows(len(d), 12 * years), years)
        ratio = wealth[0] / wealth[1]
        windows[str(years)] = {"windows": len(ratio), "share": float(np.mean(ratio > 1.0)),
                               "median_ratio": float(np.median(ratio)), "p10_ratio": float(np.percentile(ratio, 10)),
                               "p90_ratio": float(np.percentile(ratio, 90))}
    idx = np.arange(12 * FULL_YEARS)[:, None]
    wealth, mean_target = pair(idx, FULL_YEARS)
    fixed = engine(C.paths_of(d, idx), [C.plan_of(share, FULL_YEARS) for share in MATCHED_GRID], C.params())
    return {"windows": windows,
            "full": {"rule_wealth_real": float(wealth[0, 0]), "matched_wealth_real": float(wealth[1, 0]),
                     "ratio": float(wealth[0, 0] / wealth[1, 0]), "mean_equity_target": float(mean_target[0]),
                     "fixed_mixes": {f"{share:.2f}": float(w)
                                     for share, w in zip(MATCHED_GRID, fixed["wealth_at_retirement_real"])}}}


def prediction_block(d: pd.DataFrame, sig: pd.DataFrame) -> tuple[dict, dict, pd.DataFrame]:
    fits = {name: {} for name in ("rf", "rv", "diff", "rf_long")}
    for years in WIN["horizons_years"]:
        for name, fit in C.predictive(d, sig, years).items():
            fits[name][str(years)] = fit
    r = C.real_returns(d).rf.to_numpy()
    x = C.signal(sig, "rate10", d.index).to_numpy() / 100.0
    monthly = ols_hac(x, r, 12)
    rows = [{"return": name, "years": int(h), **v} for name, by in fits.items() for h, v in by.items()]
    return fits, monthly, pd.DataFrame(rows)


def montecarlo_block(d: pd.DataFrame, sig: pd.DataFrame, n: int, seeds: list[int]) -> tuple[dict, pd.DataFrame]:
    fit = C.fit_link(d, sig)
    acc, ret = MC["plan"]["acc_years"], MC["plan"]["ret_years"]
    H = 12 * (acc + ret)
    rows = []
    for model in ("linked", "placebo"):
        for seed in seeds:
            R, cdi, ipca, target = C.model_paths(d, fit, H, n, seed, linked=model == "linked")
            built = C.plans(target, acc, ret)
            out = engine((R, cdi, ipca), list(built.values()), C.params(), dtype=np.float32)
            income = out["income_real"].reshape(ret, len(built), n)
            wealth = out["wealth_at_retirement_real"].reshape(len(built), n)
            m1 = {}
            for i, name in enumerate(built):
                m1[name], m2 = C.metrics(income[:, i])
                rows.append({"model": model, "seed": seed, "plan": name, "m1": m1[name], "m2": m2,
                             "income_p50": float(np.median(income[:, i].mean(0))),
                             "wealth_p10": float(np.percentile(wealth[i], 10)),
                             "wealth_p50": float(np.percentile(wealth[i], 50)),
                             "mean_rf_target": float((1 - target).mean()) if name == "rule" else 1 - C.MIXES[name]})
            for r in rows[-len(built):]:
                r["ratio_to_best_mix"] = m1["rule"] / max(m1[m] for m in MIXES)
    table = pd.DataFrame(rows)
    models = {}
    for model, t in table.groupby("model", sort=False):
        mean = t.groupby("plan", sort=False)[["m1", "m2", "income_p50", "wealth_p10", "wealth_p50"]].mean()
        sd = t.groupby("plan", sort=False)[["m1", "m2"]].std(ddof=1)
        ratio = t[t.plan == "rule"].ratio_to_best_mix
        rule = t[t.plan == "rule"].set_index("seed").m1
        by_mix = {}
        for m in MIXES:
            x = rule / t[t.plan == m].set_index("seed").m1
            by_mix[m] = {"mean": float(x.mean()), "sd": float(x.std(ddof=1))}
        models[model] = {"plans": {p: {**mean.loc[p].to_dict(), "m1_sd": float(sd.loc[p, "m1"]),
                                       "m2_sd": float(sd.loc[p, "m2"])} for p in mean.index},
                         "ratio": {"mean": float(ratio.mean()), "sd": float(ratio.std(ddof=1))}, "by_mix": by_mix,
                         "mean_rf_target": float(t[t.plan == "rule"].mean_rf_target.mean())}
    block = {"fit": {k: fit[k] for k in ("phi", "mu", "a", "mean_r")} | {
        "eta_sd": float(np.std(fit["eta"])), "eps_sd": float(np.std(fit["eps"])),
        "corr_eta_eps": float(np.corrcoef(fit["eta"], fit["eps"])[0, 1])}, "n": n, "seeds": seeds, "models": models}
    return block, table


def robustness_block(raw: dict, d: pd.DataFrame, sig: pd.DataFrame, base: dict) -> dict:
    target = C.equity_targets(sig, C.MAIN, d.index)
    out = {"base": base}
    for name, config in SENSITIVITY.items():
        if config["signal"] == "rate10":
            out[name] = measure(d, C.equity_targets(sig, config, d.index), FULL_YEARS)
    ten = WIN["tenor5"]
    short = d.loc[pd.Period(str(ten["start"]), "M"):]
    out["5-year yield"] = measure(short, C.equity_targets(sig, SENSITIVITY["5-year yield"], short.index),
                                  ten["account_years"])
    out["main on the 5-year window"] = measure(short, C.equity_targets(sig, C.MAIN, short.index), ten["account_years"])
    out["D+1"] = measure(d, C.equity_targets(sig, C.MAIN, d.index, lag=2), FULL_YEARS)
    for mult in META["costs"]["stress"]:
        out[f"costs {mult}x"] = measure(d, target, FULL_YEARS, mult)
    return out


def extension_block(raw: dict, sig: pd.DataFrame) -> dict:
    """The rule with the trailing real Selic before the market yield exists: descriptive."""
    ext = WIN["proxy_extension"]
    d = C.build(raw, str(ext["start"]), MAIN_END)
    config = {**C.MAIN, "signal": "rate10_proxy"}
    target = C.equity_targets(sig, config, d.index)
    first, last = (pd.Period(str(x), "M") for x in ext["ten_year_starts"])
    starts = int((d.index <= last).sum())
    wealth = accumulation(d, target, 10, starts=starts)
    rate = C.signal(sig, "rate10_proxy", d.index)
    before = d.index < pd.Period(str(ext["signal_switch"]), "M")
    assert d.index[0] == first
    return {"windows": starts, "first": str(first), "last_start": str(last), "versus": versus(wealth),
            "proxy_months": {c[:-6]: int(d[c].sum()) for c in d.columns if c.endswith("_proxy")},
            "proxy_signal_months": int(before.sum()), "proxy_share_at_60": float((rate[before] >= 7).mean()),
            "proxy_yield_min": float(rate[before].min()), "market_share_at_60": float((rate[~before] >= 7).mean())}


def gates_block(d: pd.DataFrame, sig: pd.DataFrame) -> dict:
    H = 12 * FULL_YEARS
    months = d.index[:H]
    idx = np.arange(H)[:, None]
    paths = C.paths_of(d, idx)
    dates = months.to_timestamp(how="end").normalize()
    dates = pd.DatetimeIndex([dates[0] - pd.offsets.MonthEnd(1), *dates])

    def returns(plans: list[dict], mult: float) -> np.ndarray:
        out = engine(paths, plans, C.params(mult), keep_paths=True)
        deflator = out["deflator"].astype(float)
        before = np.vstack([np.ones(deflator.shape[1]), deflator[:-1]])
        return np.column_stack([C.twr(out["gross_wealth"][:, i].astype(float), C.PARAMS["monthly"] * before[:, i])
                                for i in range(len(plans))])

    target = lambda config: C.equity_targets(sig, config, d.index)[idx]  # noqa: E731
    configs = {"rule": target(C.MAIN),
               **{n: target(c) for n, c in SENSITIVITY.items() if c["signal"] == "rate10"}}
    plans = [C.plan_of(t, FULL_YEARS) for t in configs.values()] + [C.plan_of(s, FULL_YEARS) for s in C.MIXES.values()]
    matrix = returns(plans, 1.0)
    cfg = {k: v for k, v in META["validation"].items() if isinstance(v, dict)}
    out = {"configs": [*configs, *MIXES], "against": {}}
    for mix, share in C.MIXES.items():
        pair = [C.plan_of(configs["rule"], FULL_YEARS), C.plan_of(share, FULL_YEARS)]

        def excess(mult: float = 1.0, pair=pair) -> pd.Series:
            r = returns(pair, mult)
            return pd.Series(np.r_[1.0, np.cumprod(1.0 + r[:, 0] - r[:, 1])], dates)

        curve = excess()
        g = run_gates(curve, config=cfg, rerun=excess, pbo_returns=matrix, seed=META["seed"])
        r = curve.pct_change().dropna()
        out["against"][mix] = {"passed_required": int(sum(g["passes"].get(x, False) for x in REQUIRED)),
                               "passes": g["passes"], "detail": g["gates"], "final": float(curve.iloc[-1]),
                               "excess_a_year": float(curve.iloc[-1] ** (12 / len(r)) - 1),
                               "sharpe_monthly_x_sqrt12": float(r.mean() / r.std(ddof=1) * np.sqrt(12))}
    return out


# ---- summary -----------------------------------------------------------------------------------------------

def build_summary(quick: bool) -> tuple[dict, dict]:
    raw = C.load_raw()
    sig = C.signals(raw)
    d = C.build(raw, MAIN_START, MAIN_END)
    rate = C.signal(sig, "rate10", d.index)
    target = C.equity_targets(sig, C.MAIN, d.index)
    data = data_block(d, sig, rate)
    full, segments, curve = full_block(d, rate, target)
    windows, window_rows = windows_block(d, rate, target)
    matched = matched_block(d, target)
    prediction, monthly, prediction_rows = prediction_block(d, sig)
    n, seeds = (500, MC["seeds"][:2]) if quick else (MC["n"], MC["seeds"])
    montecarlo, mc_rows = montecarlo_block(d, sig, n, seeds)
    base = measure(d, target, FULL_YEARS)
    robust = robustness_block(raw, d, sig, base)
    extension = extension_block(raw, sig)
    gates = gates_block(d, sig)
    ratios = {name: v["ratio"] for name, v in full["versus"].items()}
    parts = {
        "h1": ratios,
        "h2": {m: windows["accumulation"]["10"]["versus"][m]["share"] for m in MIXES},
        "h3": {k: {x: v[x] for x in ("m1", "m2")} for k, v in windows["retirement"]["10"]["plans"].items()},
        "h4": {m: full["versus"][m]["largest_share"] for m in MIXES},
        "h5": {name: {h: {x: v[x] for x in ("slope", "t_slope")} for h, v in prediction[name].items()}
               for name in ("rf", "rv")},
        "h6": {model: montecarlo["models"][model]["ratio"] for model in ("linked", "placebo")},
        "h7": {m: gates["against"][m]["passed_required"] for m in MIXES},
    }
    V = C.verdicts(parts)
    rows = META["validation"]["dsr"]["ledger_rows"]
    fam = trials.family_n(META["family"], rows=rows)
    s = {"slug": META["slug"], "n_trials": META["n_trials"], "family": META["family"], "bars": BARS,
         "family_n": {"family_snapshot": fam, "program_snapshot": trials.totals(rows=rows)["program"],
                      "this_study": META["n_trials"]},
         "power": power.p_pass(years=len(d) / 12, sharpe=META["power"]["expected_sharpe"], trials=fam),
         "data": data, "full": full, "windows": windows, "matched_weight": matched, "prediction": prediction, "monthly_link": monthly,
         "montecarlo": montecarlo, "robustness": robust, "proxy_extension": extension, "gates": gates,
         "parts": parts, "verdicts": {h: v["pass"] for h, v in V.items()}, "hypotheses": V}
    signal_table = pd.DataFrame({"yield": rate, "rf_target": 1 - target}, index=d.index)
    frames = {"windows": window_rows, "segments": segments, "prediction": prediction_rows, "montecarlo": mc_rows,
              "signal": signal_table.rename_axis("month").reset_index()}
    return plain(s), {**frames, "curve": curve}


def tables(s: dict) -> str:
    def table(title: str, rows: list[dict]) -> list[str]:
        return [f"## {title}", markdown_table(rows, list(rows[0])), ""]

    pct = lambda x: f"{x:.1%}"  # noqa: E731
    out = ["# brazil/007 tables (generated by src/run.py from summary.json)", ""]
    out += table("H1: the account of 21 years", [
        {"plan": p, "real wealth": f"{v['wealth_real']:,.0f}", "real return a year": f"{v['irr_real']:.2%}",
         "mean fixed income weight": pct(v["mean_rf_weight"]), "tax (nominal R$)": f"{v['tax_nominal']:,.0f}",
         "FX cost (nominal R$)": f"{v['fx_cost_nominal']:,.0f}"} for p, v in s["full"]["accounts"].items()])
    out += table("H4: regimes", [
        {"segment": i + 1, "months": f"{x['first']} to {x['last']} ({x['months']})", "side": x["side"],
         "mean yield": f"{x['mean_yield']:.2f}%",
         **{f"log contribution vs {m}": f"{s['full']['versus'][m]['contributions'][i]:+.4f}" for m in MIXES}}
        for i, x in enumerate(s["full"]["regimes"]["segments"])])
    out += table("Accumulation windows", [
        {"years": y, "windows": v["windows"], "against": m, "rule ahead": pct(x["share"]),
         "median ratio": f"{x['median_ratio']:.3f}", "p10 ratio": f"{x['p10_ratio']:.3f}",
         "p90 ratio": f"{x['p90_ratio']:.3f}", "R2 on the start yield": f"{x['r2']:.2f}" if "r2" in x else "",
         "slope": f"{x['slope']:+.2f}" if "slope" in x else ""}
        for y, v in s["windows"]["accumulation"].items() for m, x in v["versus"].items()])
    mw = s["matched_weight"]
    out += table("Matched weight: the rule against a fixed mix with its own mean equity target (added after the first run)", [
        {"window": f"{y} years", "windows": v["windows"], "rule ahead": pct(v["share"]),
         "median ratio": f"{v['median_ratio']:.4f}", "p10 ratio": f"{v['p10_ratio']:.4f}",
         "p90 ratio": f"{v['p90_ratio']:.4f}"} for y, v in sorted(mw["windows"].items(), key=lambda kv: int(kv[0]))]
        + [{"window": f"{FULL_YEARS} years, one account", "windows": 1, "rule ahead": "",
            "median ratio": f"{mw['full']['ratio']:.4f}", "p10 ratio": "", "p90 ratio": ""}])
    out += table("Matched weight: the 21-year account by fixed equity share (added after the first run)", [
        {"plan": f"fixed {float(k):.0%} equity", "real wealth": f"{w:,.0f}"} for k, w in mw["full"]["fixed_mixes"].items()]
        + [{"plan": f"rule (mean equity target {mw['full']['mean_equity_target']:.1%})",
            "real wealth": f"{mw['full']['rule_wealth_real']:,.0f}"},
           {"plan": "fixed mix at the rule's mean target", "real wealth": f"{mw['full']['matched_wealth_real']:,.0f}"}])
    out += table("Retirement windows (R$ a year per R$ 100)", [
        {"years": y, "windows": v["windows"], "plan": p, "M1": f"{x['m1']:.2f}", "M2": f"{x['m2']:.2f}",
         "worst year": f"{x['worst']:.2f}", "median": f"{x['median']:.2f}",
         "rule's mean income higher": pct(x["rule_share_higher_mean"]) if "rule_share_higher_mean" in x else ""}
        for y, v in s["windows"]["retirement"].items() for p, x in v["plans"].items()])
    out += table("Forecasts from the 10-year real yield", [
        {"return": name, "years": h, "slope": f"{v['slope']:+.2f}", "t": f"{v['t_slope']:+.2f}",
         "R2": f"{v['r2']:.2f}", "n": v["n"], "windows without overlap": v["windows_without_overlap"]}
        for name, by in s["prediction"].items() for h, v in by.items()])
    out += table("Monte Carlo (R$ a year per R$ 1,000 a month)", [
        {"model": model, "plan": p, "M1": f"{x['m1']:,.0f} ± {x['m1_sd']:,.0f}",
         "M2": f"{x['m2']:,.0f} ± {x['m2_sd']:,.0f}", "median income": f"{x['income_p50']:,.0f}",
         "wealth p10": f"{x['wealth_p10']:,.0f}", "wealth p50": f"{x['wealth_p50']:,.0f}"}
        for model, v in s["montecarlo"]["models"].items() for p, x in v["plans"].items()])
    out += table("Sensitivity, execution and costs", [
        {"variant": name, "mean fixed income target": pct(v["mean_rf_target"]), **{f"H1 vs {m}": f"{v['h1'][m]:.3f}" for m in MIXES},
         **{f"H2 vs {m}": pct(v["h2"][m]) for m in MIXES},
         "M1 rule / 40-60 / 60-40": " / ".join(f"{v['h3'][p]['m1']:.2f}" for p in PLAN_NAMES),
         "M2 rule / 40-60 / 60-40": " / ".join(f"{v['h3'][p]['m2']:.2f}" for p in PLAN_NAMES)}
        for name, v in s["robustness"].items()])
    out += table("Gates", [
        {"against": m, "passed required": f"{v['passed_required']} of {len(REQUIRED)}",
         "excess a year": f"{v['excess_a_year']:.2%}", "Sharpe": f"{v['sharpe_monthly_x_sqrt12']:.2f}",
         **{g: "pass" if ok else "fail" for g, ok in v["passes"].items()}} for m, v in s["gates"]["against"].items()])
    out += table("Verdicts", [{"hypothesis": h, "pass": v} for h, v in s["verdicts"].items()])
    return "\n".join(out) + "\n"


def write_results(results: Path, s: dict, frames: dict) -> None:
    results.mkdir(exist_ok=True)
    (results / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    for name, df in frames.items():
        if name != "curve":
            df.to_csv(results / f"{name}.csv", index=False, float_format="%.6g")
    (results / "tables.md").write_text(tables(json.loads((results / "summary.json").read_text())))


# ---- figures -----------------------------------------------------------------------------------------------

def patterned(fig):
    """A hatch per bar series, so that they differ without color."""
    for trace, shape in zip(fig.data, ("", "/", "x")):
        trace.marker.pattern.shape = shape
    return fig


def figures(assets: Path, s: dict, frames: dict) -> None:
    assets.mkdir(parents=True, exist_ok=True)
    sv = lambda fig, name: charts.save(fig, assets / f"{name}.png")  # noqa: E731
    signal = frames["signal"]
    dates = pd.PeriodIndex(signal.month, freq="M").to_timestamp()

    f1 = pd.DataFrame({"10-year real yield (% a year)": signal["yield"].to_numpy(),
                       "fixed income target (% of the portfolio, ÷ 10)": 10 * signal.rf_target.to_numpy(),
                       "5% line (target 40%)": 5.0}, index=dates)
    fig = charts.line(f1, title="The signal and the share it sets",
                      subtitle="Real yield of the month before; the target divided by 10 (2 = 20%, 6 = 60%). Shaded: regimes above 5% of the 21-year account",
                      y_title="% a year / target ÷ 10", dashes=True)
    for seg in s["full"]["regimes"]["segments"]:
        x0, x1 = pd.Period(seg["first"], "M").to_timestamp(), pd.Period(seg["last"], "M").to_timestamp(how="end")
        high = seg["side"] == "high"
        fig.add_vrect(x0=x0, x1=x1, fillcolor="#888888", opacity=0.15 if high else 0.0, line_width=1,
                      line_dash="dot", annotation_text="high" if high else "low", annotation_position="top left")
    sv(fig, "fig01-signal")

    curve = frames["curve"] / 1000
    curve.index = curve.index.to_timestamp()
    curve.columns = ["rule", "fixed 40/60 (equity/fixed income)", "fixed 60/40"]
    sv(charts.line(curve, title="R$ 1,000 a month from 2005-08", subtitle="Real net wealth, R$ thousand of August 2005",
                   y_title="R$ thousand", dashes=True), "fig02-wealth")

    segments = s["full"]["regimes"]["segments"]
    f3 = pd.DataFrame({f"rule over {m}": [100 * c for c in s["full"]["versus"][m]["contributions"]] for m in MIXES},
                      index=[f"{x['first']} to {x['last']} ({x['side']})" for x in segments])
    sv(patterned(charts.bar(f3, title="Where the difference in wealth came from",
                            subtitle="Change of the log wealth ratio inside each regime, ×100", y_title=None,
                            orientation="h", value_format="{:+.1f}")), "fig03-regimes")

    w = frames["windows"]
    w = w[w.years == 10]
    f4 = pd.concat([pd.DataFrame({"x": w["yield"], "y": 100 * (w["wealth rule"] / w[f"wealth {m}"] - 1), "label": "",
                                  "group": f"against {m}"}) for m in MIXES])
    sv(charts.scatter(f4, x="x", y="y", label="label", color="group", title="Ten-year accumulations by the yield at the start",
                      subtitle="One point per start month, overlapping windows",
                      x_title="10-year real yield before the start (% a year)", y_title="rule's wealth over the mix's (%)"),
       "fig04-windows")

    names = {"rf": "IMA-B 5", "rv": "equity in reais", "diff": "IMA-B 5 less equity"}
    f5 = pd.DataFrame({label: [s["prediction"][k][str(h)]["t_slope"] for h in WIN["horizons_years"]]
                       for k, label in names.items()}, index=[f"{h} years" for h in WIN["horizons_years"]])
    fig = patterned(charts.bar(f5, title="What the real yield predicted",
                               subtitle="Newey-West t of the slope; the dashed lines are ±2", y_title="t statistic",
                               value_format="{:+.1f}"))
    for y in (-2, 2):
        fig.add_hline(y=y, line_dash="dash", line_width=1)
    sv(fig, "fig05-forecasts")

    models = s["montecarlo"]["models"]
    f6 = pd.DataFrame({{"rule": "rule", "40/60": "fixed 40/60", "60/40": "fixed 60/40"}[p]:
                       [models[m]["plans"][p]["m1"] / 1000 for m in ("linked", "placebo")] for p in PLAN_NAMES},
                      index=["with the link", "placebo (no link)"])
    sv(patterned(charts.bar(f6, title="Retirement income of the bad futures (M1)",
                            subtitle="30+30, thousand reais a year per 1,000 reais saved a month; the model imposes the link",
                            y_title="R$ thousand a year", value_format="{:.1f}")), "fig06-montecarlo")

    skip = ("5-year yield", "main on the 5-year window")
    variants = [v for v in s["robustness"] if v not in skip] + list(skip)
    f7 = pd.DataFrame({f"over {m}": [100 * (s["robustness"][v]["h1"][m] - 1) for v in variants] for m in MIXES},
                      index=["registered rule" if v == "base" else v for v in variants])
    sv(patterned(charts.bar(f7, title="The rule's wealth against the mixes, variant by variant",
                            subtitle="Accumulation account; the last two run from 2010-06", y_title=None,
                            orientation="h", value_format="{:+.1f}%")), "fig07-sensitivity")

    mw = s["matched_weight"]["full"]
    f8 = pd.DataFrame([{"x": 100 * float(k), "y": w / 1000, "label": f"{w / 1000:,.0f}", "group": "fixed mixes"}
                       for k, w in mw["fixed_mixes"].items()]
                      + [{"x": 100 * mw["mean_equity_target"], "y": mw["rule_wealth_real"] / 1000,
                          "label": f"rule: {mw['rule_wealth_real'] / 1000:,.0f}", "group": "rule, at its mean equity target"}])
    sv(charts.scatter(f8, x="x", y="y", label="label", color="group", title="The rule sits on the line of the fixed mixes",
                      subtitle="21-year account, real net wealth; the rule is placed at the mean of its equity target",
                      x_title="equity share (%)", y_title="R$ thousand of August 2005"), "fig08-matched-weight")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", action="store_true")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    if a.tables:
        (STUDY / "results/tables.md").write_text(tables(json.loads((STUDY / "results/summary.json").read_text())))
        return
    results = STUDY / ("results_quick" if a.quick else "results")
    s, frames = build_summary(a.quick)
    write_results(results, s, frames)
    figures(results / "assets" if a.quick else STUDY / "assets", s, frames)
    print(json.dumps(s["verdicts"]))


if __name__ == "__main__":
    main()
