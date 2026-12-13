"""Rules of study brazil/006: the monthly matrix in reais, the grid of glide-path plans and what is measured on them.

The engine and the scenarios are `oq_tools.retirement.brl_lifecycle` and `brl_scenarios`; this module only prepares
their inputs (the splice of the monthly series with its proxy flags, the RSST synthetic, fees and withholding), builds
the deduplicated grid, runs the plans in cached batches and turns the outputs into the numbers of H1 to H13.
`load_raw` is the only function that reads the store; everything else takes plain series, so the tests run on synthetic
data.
"""

from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import os
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

import oq_data.store as store
from oq_tools.core.sim import simulate as simulate_account
from oq_tools.retirement import brl_lifecycle, brl_scenarios

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS = META["bars"]
CONFIGS = META["configs"]
SERIES = META["assets"]["series"]
SPECS = {a: v["spec"] for a, v in SERIES.items()}
RF = CONFIGS["fixed_income"]
RF_FEES = META["assets"]["fixed_income_fees"]
MIXES = {**{a: {a: 1.0} for a in SERIES}, **CONFIGS["mixes"]}
CENTRALS = META["scenarios"]["centrals"]
PARAMS = META["lifecycle"]["params"]
PARITY_PARAMS = {**PARAMS, **META["lifecycle"]["parity_params"]}
WITHHOLDING = 0.30
EPS = 1e-12
BCB_LAST = "2023-05-18"        # from the next day on the IMA-B family is ANBIMA's again
IMA_B = {"IMA-B 5": "SGS12467", "IMA-B": "SGS12466", "IMA-B 5+": "SGS12468"}
RF_SOURCES = {"SELIC": ("IMA-S", ["selic"]), "IMAB5": ("IMA-B 5", ["IMA-C 5", "cdi"]),
              "IMAB": ("IMA-B", ["IMA-C", "cdi"]), "IMAB5P": ("IMA-B 5+", ["IMA-C 5+", "cdi"])}


# ---- reading the store -------------------------------------------------------------------------------------
# concat_ima, month_level, month_returns, month_compound, splice and net_of_fee are duplicated from brazil/005;
# upgrade: move to `oq_tools` when a third study needs them.

def concat_ima(anbima: pd.Series, bcb: pd.Series) -> pd.Series:
    """One index level from its two publishers: the central bank's span (up to `BCB_LAST`) where ANBIMA has no point."""
    bcb = bcb.loc[:BCB_LAST]
    return pd.concat([anbima, bcb[~bcb.index.isin(anbima.index)]]).sort_index()


def load_raw() -> dict:
    """The series of the study, each from an explicit provider."""
    ima = {n: store.read("total", n, provider="anbima") for n in ("IMA-S", "IMA-C", "IMA-C 5", "IMA-C 5+")}
    for name, code in IMA_B.items():
        ima[name] = concat_ima(store.read("total", name, provider="anbima"), store.read("total", code, provider="bcb"))
    tickers = [v["ticker"] for v in SERIES.values()] + ["KMLMSIM", "CASHX", "IEFSIM", "INFLATION"]
    return {"ima": ima,
            "sim": {t: store.read("total", t, provider="reference") for t in tickers},
            "ptax": store.read("price", "SGS1", provider="bcb"),
            "selic": store.read("rate", "SGS11", provider="bcb"),
            "cdi": store.read("rate", "SGS12", provider="bcb"),
            "ipca": store.read("indicator", "SGS433", provider="bcb"),
            "cape": store.read("indicator", "SHILLER_CAPE", provider="shiller")}


# ---- monthly series ----------------------------------------------------------------------------------------

def month_level(level: pd.Series) -> pd.Series:
    """The last value of each calendar month, on a monthly PeriodIndex with no hole (a month with no value is NaN)."""
    s = level.dropna()
    s = s.groupby(s.index.to_period("M")).last()
    return s.reindex(pd.period_range(s.index[0], s.index[-1], freq="M"))


def month_returns(level: pd.Series) -> pd.Series:
    """Month-end to month-end returns; only months with both month ends."""
    return month_level(level).pct_change(fill_method=None).dropna()


def month_compound(rate: pd.Series) -> pd.Series:
    """A daily rate in % a day compounded inside each month."""
    r = rate.dropna() / 100.0
    return (1.0 + r).groupby(r.index.to_period("M")).prod() - 1.0


def splice(sources: list[pd.Series]) -> tuple[pd.Series, pd.Series]:
    """Monthly returns from the first source that has each month, and a flag set where it was not the first one."""
    out = sources[0]
    proxy = pd.Series(False, out.index)
    for s in sources[1:]:
        older = s[~s.index.isin(out.index)]
        out = pd.concat([out, older]).sort_index()
        proxy = pd.concat([proxy, pd.Series(True, older.index)]).sort_index()
    return out, proxy


def net_of_fee(r: pd.Series, annual: float) -> pd.Series:
    return (1.0 + r) * (1.0 - annual) ** (1.0 / 12.0) - 1.0


def rv_net(r_usd: pd.Series, fee_extra: float, div_yield: float) -> pd.Series:
    """A dollar total return net of the fee the series does not charge yet and of the US withholding on dividends."""
    return net_of_fee(r_usd, max(fee_extra, 0.0)) - div_yield * WITHHOLDING / 12.0


def daily_returns(level: pd.Series) -> pd.Series:
    return level.dropna().pct_change().dropna()


def compound_months(daily: pd.Series, fee: float = 0.0) -> pd.Series:
    """Daily returns compounded inside each month, less `fee` a year."""
    return net_of_fee((1.0 + daily).groupby(daily.index.to_period("M")).prod() - 1.0, fee)


def mf_daily(dbmf: pd.Series, kmlm: pd.Series) -> pd.Series:
    """Managed futures: DBMF's daily return, KMLM's on the days before DBMF has one."""
    out = daily_returns(kmlm)
    own = daily_returns(dbmf)
    out.loc[own.index.intersection(out.index)] = own
    return out


def rsst_daily(spy: pd.Series, kmlm: pd.Series, dbmf: pd.Series, cash: pd.Series) -> pd.Series:
    """The RSST synthetic, rebalanced daily: SPY + half KMLM + half DBMF (KMLM before DBMF) - cash."""
    legs = pd.concat({"spy": daily_returns(spy), "kmlm": daily_returns(kmlm), "mf": mf_daily(dbmf, kmlm),
                      "cash": daily_returns(cash)}, axis=1, join="inner")
    return legs["spy"] + 0.5 * legs["kmlm"] + 0.5 * legs["mf"] - legs["cash"]


RSST_EXTRA_FEE = 0.0009        # RSST's 0.99% less the 0.90% already inside KMLMSIM


def synthetic_fit(raw: dict) -> dict:
    """The RSST synthetic against the official simulated series on their common months."""
    sim = raw["sim"]
    s = compound_months(rsst_daily(sim["SPYSIM"], sim["KMLMSIM"], sim["DBMFSIM"], sim["CASHX"]), RSST_EXTRA_FEE)
    o = month_returns(sim["RSSTSIM"])
    j = pd.concat([s, o], axis=1, keys=["s", "o"]).dropna().loc[:META["windows"]["main"]["end"]]
    ann = lambda r: float(np.prod(1 + r) ** (12 / len(r)) - 1)  # noqa: E731
    return {"diff_a_year": ann(j.s) - ann(j.o), "tracking_error": float((j.s - j.o).std(ddof=1) * np.sqrt(12)),
            "corr": float(j.s.corr(j.o)), "first": str(j.index[0]), "last": str(j.index[-1])}


def _asset_usd(name: str, sim: dict) -> tuple[pd.Series, pd.Series]:
    """Gross monthly dollar returns of one equity series and its proxy flags."""
    ticker = SERIES[name]["ticker"]
    if name == "RSST":
        syn = compound_months(rsst_daily(sim["SPYSIM"], sim["KMLMSIM"], sim["DBMFSIM"], sim["CASHX"]), RSST_EXTRA_FEE)
        return splice([month_returns(sim[ticker]), syn])
    if name == "MF":
        r = compound_months(mf_daily(sim[ticker], sim["KMLMSIM"]))
        return r, pd.Series(r.index <= daily_returns(sim[ticker]).index[0].to_period("M"), r.index)
    r = month_returns(sim[ticker])
    return r, pd.Series(False, r.index)


def build(raw: dict, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """The monthly matrix of the study on a PeriodIndex from `start` to `end` (the registered window by default): the
    fixed income and every equity series in reais, each in dollars (`_usd`) and flagged (`_proxy`), the auxiliary
    series and the conditions at each month."""
    start, end = start or str(META["windows"]["main"]["start"]), end or str(META["windows"]["main"]["end"])
    ima, sim = raw["ima"], raw["sim"]
    selic, cdi = month_compound(raw["selic"]), month_compound(raw["cdi"])
    rates = {"selic": selic, "cdi": cdi}
    ptax = month_level(raw["ptax"])
    fx = ptax.pct_change(fill_method=None)
    ipca = raw["ipca"].dropna() / 100.0
    ipca.index = ipca.index.to_period("M")
    cols: dict[str, pd.Series] = {}
    for name, (own, proxies) in RF_SOURCES.items():
        r, proxy = splice([month_returns(ima[own])] + [rates[x] if x in rates else month_returns(ima[x]) for x in proxies])
        cols[name], cols[f"{name}_proxy"] = net_of_fee(r, RF_FEES[name]), proxy
    for name, a in SERIES.items():
        r, proxy = _asset_usd(name, sim)
        r = rv_net(r, a["fee_real"] - a["fee_embedded"], a["div_yield"])
        cols[f"{name}_usd"], cols[f"{name}_proxy"] = r, proxy
        cols[name] = (1.0 + r) * (1.0 + fx.reindex(r.index)) - 1.0
    for col, ticker in (("cash_usd", "CASHX"), ("ust_usd", "IEFSIM"), ("us_cpi", "INFLATION")):
        cols[col] = month_returns(sim[ticker])
    cols |= {"fx": fx, "cdi": cdi, "ipca": ipca}
    year = lambda s: (1.0 + s).rolling(12).apply(np.prod, raw=True)  # noqa: E731
    cols["selic_real12"] = year(selic) / year(ipca) - 1.0
    months = pd.period_range(start, end, freq="M")
    d = pd.DataFrame({k: v.reindex(months) for k, v in cols.items()}, index=months)
    d["fx_real"] = ((1 + d.fx) * (1 + d.us_cpi) / (1 + d.ipca)).cumprod()
    d["cape"] = month_level(raw["cape"]).reindex(months).ffill(limit=6)
    must = ["cdi", "ipca", "fx", "selic_real12", "cash_usd", "ust_usd", "us_cpi", "cape", *RF,
            *(f"{a}_usd" for a in SERIES), *SERIES]
    for c in must:
        bad = d.index[d[c].isna()]
        if len(bad):
            raise ValueError(f"{c}: no value for {bad[0]} (and {len(bad) - 1} other months of {months[0]}.."
                             f"{months[-1]}); load the series in the store or shorten the window")
    for c in [c for c in d.columns if c.endswith("_proxy")]:
        d[c] = d[c].astype("boolean").fillna(False).astype(bool)
    return d


def window(d: pd.DataFrame, start=None, end=None) -> pd.DataFrame:
    return d.loc[pd.Period(str(start)[:7], "M") if start else None:pd.Period(str(end)[:7], "M") if end else None]


# ---- paths -------------------------------------------------------------------------------------------------

def _columns(assets) -> list[int] | slice:
    names = brl_scenarios.columns(RF, SPECS)[:-2]
    return [i for i, n in enumerate(names) if assets is None or n in assets]


def paths(d: pd.DataFrame, params: dict | None, n: int, seed: int, *, block: int = 12, H: int = 720,
          circular: bool = True, assets=None) -> tuple:
    """(R, cdi, ipca, names) of `n` block-bootstrap paths of the history `d`, shifted by the premises `params` (None:
    the history as it was). R is (H, n, K) float32 with the columns `names`, restricted to `assets` if given."""
    R, names = brl_scenarios.matrix(d, RF, SPECS)
    if params is not None:
        R = brl_scenarios.apply(R, brl_scenarios.shifts(d, RF, SPECS, params))
    keep = _columns(assets)
    idx = brl_scenarios.block_indices(len(R), H, block, n, seed, circular=circular)
    R = R.astype(np.float32)
    return R[:, keep][idx], R[:, -2][idx], R[:, -1][idx], [names[i] for i in keep]


def historical_paths(d: pd.DataFrame, months: int, *, assets=None) -> tuple:
    """Every window of `months` months of the history in sequence, one path per start month: (R, cdi, ipca, names,
    starts)."""
    R, names = brl_scenarios.matrix(d, RF, SPECS)
    keep = _columns(assets)
    idx = np.arange(len(R) - months + 1)[None, :] + np.arange(months)[:, None]
    R = R.astype(np.float32)
    return R[:, keep][idx], R[:, -2][idx], R[:, -1][idx], [names[i] for i in keep], d.index[:len(R) - months + 1]


# ---- the grid ----------------------------------------------------------------------------------------------

def canonical(plan: dict) -> dict:
    """`plan` with what cannot change its outcome fixed, so two names of one plan are one plan.

    An all-equity retirement only parks the CDI leftover in `bonds_ret`: the Selic is that parking place. With 0% or
    100% equity retired the end of the accumulation has already set the equity share, so no rule moves money between
    equity and fixed income; only R1, which also trades inside the retirement mix, can differ, and only if that mix
    has two assets. The others become R4."""
    if plan["equity_ret"] == 1.0 and (plan["glide_years"] == 0 or plan["equity_acc"] == 1.0):
        plan = {**plan, "bonds_ret": {"SELIC": 1.0}}
    if plan["equity_ret"] in (0.0, 1.0):
        mix = plan["equity"] if plan["equity_ret"] == 1.0 else plan.get("bonds_ret", plan["bonds_acc"])
        if plan["rebalance"] != "R1" or len(mix) == 1:
            plan = {**plan, "rebalance": "R4"}
    return plan


def signature(plan: dict, names: list[str]) -> tuple:
    """What the engine sees of a plan: horizon, rule, withdrawal and the target weights of every year."""
    p = brl_lifecycle._plan(plan)
    A, Y = p["acc_years"], p["ret_years"]
    W = np.array([brl_lifecycle._weights(p, y, names) for y in range(A + Y + 1)])
    return A, Y, p["rebalance"], p["withdrawal"], p["withdrawal_rate"], np.round(W, 12).tobytes()


def plan_grid(rvs: dict[str, dict], *, horizons=None) -> list[dict]:
    """The distinct plans of the registered grid for the equity mixes `rvs` ({name: weights})."""
    horizons = horizons or CONFIGS["horizons"]
    names = [*RF, *dict.fromkeys(a for mix in rvs.values() for a in mix)]
    out: dict[tuple, dict] = {}
    for mix, rf, ret, ea, er, glide, rule, (acc, retired) in product(
            rvs.values(), RF, CONFIGS["retirement_fixed_income"], CONFIGS["equity_accumulating"],
            CONFIGS["equity_retired"], CONFIGS["glide_years"], CONFIGS["rules"], horizons):
        plan = canonical({"equity": mix, "bonds_acc": {rf: 1.0}, "bonds_ret": {rf: 1.0} if ret == "same" else ret,
                          "equity_acc": ea, "equity_ret": er, "glide_years": glide, "rebalance": rule,
                          "acc_years": acc, "ret_years": retired})
        out.setdefault(signature(plan, names), plan)
    return list(out.values())


def reference_plan(mix: dict) -> dict:
    """The legacy screening plan with the equity mix `mix`."""
    r = CONFIGS["screening"]["plan"]
    return {"equity": mix, **{k: v for k, v in r.items() if not k.startswith("bonds")},
            "bonds_acc": {r["bonds_acc"]: 1.0}, "bonds_ret": {r["bonds_ret"]: 1.0}}


def all_equity(champion: dict, mix: dict) -> dict:
    """The comparator of `champion`: 100% of `mix` all life."""
    return canonical({**champion, "equity": mix, "equity_acc": 1.0, "equity_ret": 1.0, "glide_years": 0})


def allocation(champion: dict, mix: dict, share: float) -> dict:
    """A constant equity share of `mix` with the fixed income and rule of `champion`."""
    return canonical({**champion, "equity": mix, "equity_acc": share, "equity_ret": share, "glide_years": 0})


def mix_name(mix: dict) -> str:
    return next(n for n, w in MIXES.items() if w == mix)


def bonds_name(mix: dict) -> str:
    return "+".join(f"{n} {round(100 * w)}" for n, w in mix.items()) if len(mix) > 1 else next(iter(mix))


def plan_row(plan: dict) -> dict:
    """The plan as flat columns."""
    return {"rv": mix_name(plan["equity"]), "bonds_acc": bonds_name(plan["bonds_acc"]),
            "bonds_ret": bonds_name(plan.get("bonds_ret", plan["bonds_acc"])), "equity_acc": plan["equity_acc"],
            "equity_ret": plan.get("equity_ret", plan["equity_acc"]), "glide_years": plan.get("glide_years", 0),
            "rule": plan["rebalance"], "acc_years": plan["acc_years"], "ret_years": plan.get("ret_years", 30)}


def plan_id(plan: dict) -> str:
    return f"{brl_lifecycle.label(plan)} | {plan.get('withdrawal_rate', 0.04):g}"


# ---- running -----------------------------------------------------------------------------------------------

_JOB: dict = {}                # set before the pool is forked: the children see it without pickling
PER_PATH = ("income_mean", "income_min", "final_real", "wealth")


def metrics(out: dict, P: int, S: int, per_path: bool) -> dict:
    """Arrays over the P plans of one engine call (and (P, S) ones with `per_path`)."""
    income = out["income_real"]
    if not len(income):                                   # accumulation only: no retirement to measure
        income = np.zeros((1, P * S), np.float32)
    mean, low = income.mean(0).reshape(P, S), income.min(0).reshape(P, S)
    wealth, final = (out[k].reshape(P, S) for k in ("wealth_at_retirement_real", "final_real"))
    ruin = out["ruin_year"].reshape(P, S)
    q = lambda x, p: np.percentile(x, p, axis=1)          # noqa: E731
    m = {"m1": q(mean, 10), "m2": q(low, 10), "income_p50": q(mean, 50), "wealth_p10": q(wealth, 10),
         "wealth_p50": q(wealth, 50), "final_p10": q(final, 10), "ruin_share": (ruin >= 0).mean(1),
         "ruin_year_median": np.array([np.median(r[r >= 0]) if (r >= 0).any() else np.nan for r in ruin]),
         "bond_short_years": out["bond_short_years"].reshape(P, S).mean(1)}
    if per_path:
        m |= {"income_mean": mean, "income_min": low, "final_real": final, "wealth": wealth}
    return m


def _batch(job: tuple) -> dict:
    plans, cols, file = job
    R, cdi, ipca, names = _JOB["paths"]
    H = 12 * (plans[0]["acc_years"] + plans[0].get("ret_years", 30))
    if _JOB.get("slice", (None,))[0] != (H, cols):
        _JOB["slice"] = (H, cols), R[:H] if len(cols) == R.shape[2] else R[:H][:, :, list(cols)]
    out = brl_lifecycle.simulate(_JOB["slice"][1], cdi[:H], ipca[:H], [names[c] for c in cols], plans, _JOB["params"],
                                 dtype=np.float32)
    m = metrics(out, len(plans), R.shape[1], _JOB["per_path"])
    if file:
        tmp = file.with_suffix(".tmp")
        with open(tmp, "wb") as fh:                       # atomic: a half-written batch is never read
            np.savez(fh, **m)
        tmp.replace(file)
    return m


def run_plans(path_set: tuple, plans: list[dict], *, params: dict | None = None, workers: int = 1,
              batch_rows: int = 10_000, per_path: bool = False, cache: Path | None = None) -> pd.DataFrame:
    """Every plan over the paths, in batches of about `batch_rows` plan-paths. `cache`: a folder of this path set where
    each finished batch is written, so that a restart runs only what is missing. Returns one row per plan, in order."""
    params = params or PARAMS
    R, cdi, ipca, names = path_set
    per = max(batch_rows // R.shape[1], 1)
    groups: dict[tuple, list[int]] = {}
    for i, plan in enumerate(plans):
        key = (tuple(plan["equity"].items()), plan["acc_years"], plan.get("ret_years", 30))
        groups.setdefault(key, []).append(i)
    jobs, where = [], []
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    for members in groups.values():
        need = {n for i in members for k in ("equity", "bonds_acc", "bonds_ret") for n in
                plans[i].get(k, plans[i]["bonds_acc"])}
        cols = tuple(j for j, n in enumerate(names) if n in need)
        for k in range(0, len(members), per):
            ids = members[k:k + per]
            batch = [plans[i] for i in ids]
            file = None
            if cache:
                text = json.dumps([[plan_id(p) for p in batch], params, per_path, R.shape[1]], sort_keys=True)
                file = cache / f"{hashlib.sha1(text.encode()).hexdigest()}.npz"
            jobs.append((batch, cols, file))
            where.append(ids)
    done: list = [None] * len(jobs)
    todo = []
    for k, (_, _, file) in enumerate(jobs):
        if file and file.exists():
            with np.load(file) as z:
                done[k] = dict(z)
        else:
            todo.append(k)
    _JOB.clear()
    _JOB.update(paths=path_set, params=params, per_path=per_path)
    if workers > 1 and len(todo) > 1:
        with mp.get_context("fork").Pool(min(workers, len(todo))) as pool:
            for k, m in zip(todo, pool.map(_batch, [jobs[k] for k in todo], chunksize=1)):
                done[k] = m
    else:
        for k in todo:
            done[k] = _batch(jobs[k])
    _JOB.clear()
    cols_out: dict[str, list] = {}
    for key in done[0]:
        values = [None] * len(plans)
        for ids, m in zip(where, done):
            for j, i in enumerate(ids):
                values[i] = m[key][j]
        cols_out[key] = values
    return pd.DataFrame({"label": [brl_lifecycle.label(p) for p in plans], **cols_out})


# ---- analyses ----------------------------------------------------------------------------------------------

def breakeven(rates: list[float], ratios: list[float]) -> dict:
    """The real rate above which the ratio stays at least 1, interpolated. `where`: inside the sweep, below it (never
    under 1) or never (still under 1 at the highest rate)."""
    pairs = sorted(zip(rates, ratios))
    under = [i for i, (_, x) in enumerate(pairs) if x < 1.0]
    if not under:
        return {"rate": None, "where": "below"}
    i = under[-1]
    if i == len(pairs) - 1:
        return {"rate": None, "where": "never"}
    (r0, x0), (r1, x1) = pairs[i], pairs[i + 1]
    return {"rate": float(r0 + (r1 - r0) * (1.0 - x0) / (x1 - x0)), "where": "inside"}


def region(results: pd.DataFrame, champion_m1: float, sd: float) -> pd.DataFrame:
    """The plans within two across-seed deviations of the champion."""
    return results[results.m1 >= champion_m1 - 2.0 * sd]


def top_overlap(first: pd.Series, second: pd.Series, n: int) -> int:
    """How many of the `n` best plans of `first` are among the `n` best of `second` (M1 by plan id)."""
    return len(set(first.nlargest(n).index) & set(second.nlargest(n).index))


def advantage(plan: pd.Series, comparator: pd.Series, cond: pd.DataFrame) -> dict:
    """Window by window, the log difference of real wealth of `plan` over `comparator` (by start month) and its least
    squares fit on the conditions at the start."""
    j = pd.concat([plan, comparator], axis=1, keys=["a", "b"]).dropna()
    diff = np.log(j.a / j.b)
    c = cond.reindex(j.index)
    X = pd.DataFrame({"const": 1.0, "selic_real12": c.selic_real12, "log_fx_real": np.log(c.fx_real), "cape": c.cape},
                     index=j.index).to_numpy(float)
    coef = np.linalg.lstsq(X, diff.to_numpy(float), rcond=None)[0]
    res = diff.to_numpy() - X @ coef
    ss = float(((diff - diff.mean()) ** 2).sum())
    return {"wins": float((diff > 0).mean()), "median_log_diff": float(diff.median()), "n": int(len(diff)),
            "coef": dict(zip(("const", "selic_real12", "log_fx_real", "cape"), map(float, coef))),
            "r2": float(1.0 - (res ** 2).sum() / ss) if ss > 0 else float("nan")}


def history_metrics(r: np.ndarray, ipca: np.ndarray, cdi: np.ndarray) -> dict:
    """Numbers of a monthly return series over the history: real growth, risk and the 10 and 20-year real windows."""
    real = (1 + r) / (1 + ipca) - 1
    n = len(r)
    ann = lambda x: float(np.prod(1 + x) ** (12 / len(x)) - 1)  # noqa: E731
    curve = np.cumprod(1 + r)
    dd = curve / np.maximum(np.maximum.accumulate(curve), 1.0) - 1
    ex = r - cdi
    down = np.sqrt(np.mean(np.minimum(ex, 0) ** 2))
    out = {"real_cagr": ann(real), "vol": float(r.std(ddof=1) * np.sqrt(12)), "max_dd": float(dd.min()),
           "sharpe": float(ex.mean() / ex.std(ddof=1) * np.sqrt(12)), "sortino": float(ex.mean() / down * np.sqrt(12)),
           "ulcer": float(np.sqrt(np.mean(dd ** 2))), "cvar5": float(np.sort(r)[:max(int(0.05 * n), 1)].mean())}
    c = np.concatenate([[0.0], np.cumsum(np.log1p(real))])
    for years in (10, 20):
        m = 12 * years
        w = np.expm1((c[m:] - c[:-m]) / years) if n >= m else np.array([np.nan])
        out[f"roll{years}_median"], out[f"roll{years}_p10"] = float(np.median(w)), float(np.percentile(w, 10))
    return out


def account_curve(d: pd.DataFrame, weights: dict, cost: float) -> pd.Series:
    """Net equity of constant `weights` over the history: a 5-point band, 15% tax on realization, `cost` per trade."""
    held = [n for n, w in weights.items() if w > 0]
    months = d.index.insert(0, d.index[0] - 1)
    px = pd.DataFrame({n: np.concatenate([[1.0], np.cumprod(1 + d[n].to_numpy())]) for n in held},
                      index=months.to_timestamp(how="end").normalize())
    target = pd.DataFrame({n: weights[n] for n in held}, index=px.index)
    return simulate_account(target, px, px, rebalance="threshold", threshold=0.05, exec="close", cost=cost,
                            min_change=0.05, tax_rate=PARAMS["tax_rate"], carry_loss=True, initial=10_000.0).net.equity


def mix_weights(equity: dict, bonds: dict, share: float) -> dict:
    """Asset weights of `share` in the equity mix and the rest in the bond mix."""
    out: dict[str, float] = {}
    for mix, k in ((equity, share), (bonds, 1 - share)):
        for n, w in mix.items():
            if k * w > 0:
                out[n] = out.get(n, 0.0) + k * w
    return out


# ---- verdicts ----------------------------------------------------------------------------------------------

def verdicts(parts: dict, bars: dict | None = None) -> dict:
    """H1 to H13 from the measured `parts` against the registered `bars` (meta.yaml).

    parts: h1 {row: {values, legacy}}; h2 {m1, sd, m2, rv_m1, rv_sd, rv_m2}; h2b {window: ratio}; h3 {m1, rv_m1};
    h4 {breakeven, ratio_no_premium}; h5 {ratio}; h6 {equity_acc, equity_ret}; h7 {window: ratio of the best fixed
    income plan over 100% equity}; h8 {overlap, alpha_first, alpha_second}; h9 {first, twentieth}; h10 {champion, rv}
    (ruin shares); h11 {years: {wins, r2}}; h12 {share}; h13 {passed_required}."""
    b = BARS if bars is None else bars
    rows = {}
    for name, v in parts["h1"].items():
        new, old = np.array(v["values"]), np.array(v["legacy"])
        rows[name] = {"max_rel": float(np.abs(new / old - 1).max()), "same_peak": bool(new.argmax() == old.argmax())}
    h1 = all(r["max_rel"] <= b["h1"]["rel_max"] + EPS and r["same_peak"] for r in rows.values())
    h2 = parts["h2"]
    ratio2 = h2["m1"] / h2["rv_m1"]
    gap_sds = (h2["m1"] - h2["rv_m1"]) / float(np.hypot(h2["sd"], h2["rv_sd"]))
    h4 = parts["h4"]
    turn = h4["breakeven"]["where"] == "below" or (h4["breakeven"]["where"] == "inside"
                                                    and h4["breakeven"]["rate"] <= b["h4"]["breakeven_max"] + EPS)
    h6, h8, h9 = parts["h6"], parts["h8"], parts["h9"]
    inside = lambda x, lim: lim[0] - EPS <= x <= lim[1] + EPS  # noqa: E731
    falls = {a: h8["alpha_second"][a] < h8["alpha_first"][a] for a in b["h8"]["alphas"]}
    gap9 = (h9["first"] - h9["twentieth"]) / h9["first"]
    h11 = parts["h11"]
    wins = all(v["wins"] <= b["h11"]["share_max"] + EPS for v in h11.values())
    fits = sum(v["r2"] >= b["h11"]["r2_min"] - EPS for v in h11.values())
    out = {
        "H1": {"rows": rows, "pass": h1},
        "H2": {"ratio": ratio2, "gap_sds": gap_sds,
               "pass": ratio2 >= b["h2"]["ratio_min"] - EPS and gap_sds > b["h2"]["sds"] and h2["m2"] > h2["rv_m2"]},
        "H2b": {"ratios": parts["h2b"], "pass": all(x >= b["h2b"]["ratio_min"] - EPS for x in parts["h2b"].values())},
        "H3": {"ratio": parts["h3"]["m1"] / parts["h3"]["rv_m1"]},
        "H4": {**h4, "pass": turn and h4["ratio_no_premium"] <= b["h4"]["ratio_max_no_premium"] + EPS},
        "H5": {**parts["h5"], "pass": parts["h5"]["ratio"] < b["h5"]["ratio_below"]},
        "H6": {**h6, "pass": inside(h6["equity_acc"], b["h6"]["equity_accumulating"])
               and inside(h6["equity_ret"], b["h6"]["equity_retired"])},
        "H7": {"ratios": parts["h7"], "pass": all(x < b["h7"]["ratio_below"] for x in parts["h7"].values())},
        "H8": {"overlap": h8["overlap"], "alpha_falls": falls,
               "pass": h8["overlap"] <= b["h8"]["overlap_max"] and all(falls.values())},
        "H9": {"gap": gap9, "pass": gap9 < b["h9"]["gap_max"]},
        "H10": {**parts["h10"], "pass": parts["h10"]["champion"] < parts["h10"]["rv"]},
        "H11": {"lengths": h11, "pass": wins and fits >= b["h11"]["r2_lengths"]},
        "H12": {**parts["h12"], "pass": parts["h12"]["share"] >= b["h12"]["share_min"] - EPS},
        "H13": {**parts["h13"], "pass": parts["h13"]["passed_required"] <= b["h13"]["max_passed_required"]},
    }
    out["H3"]["pass"] = out["H3"]["ratio"] >= b["h3"]["ratio_min"] - EPS
    for v in out.values():
        v["pass"] = bool(v["pass"])
    return out


def cache_root(extra: str = "") -> Path:
    """Where the batches of this version of the study live, outside the repository: keyed by meta.yaml, these rules,
    the engine and `extra` (the digest of the data)."""
    base = Path(os.environ.get("OQ_STUDY_CACHE") or Path.home() / ".cache/open-quant")
    files = [STUDY / "meta.yaml", Path(__file__), Path(brl_lifecycle.__file__), Path(brl_scenarios.__file__)]
    text = "".join(f.read_text() for f in files) + extra
    return base / "brazil-006" / hashlib.sha1(text.encode()).hexdigest()[:12]
