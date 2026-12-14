"""Rules of study brazil/007: the real-yield signal, the fixed income share it sets, the historical windows, the regimes,
the forecasts, the rate-linked Monte Carlo and the verdicts.

The engine is `oq_tools.retirement.brl_lifecycle` and the monthly splices are `brl_series`; this module only prepares
their inputs and turns their outputs into the numbers of H1 to H7. `load_raw` is the only function that reads the store;
everything else takes plain series, so the tests run on synthetic data.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

import oq_data.store as store
from oq_tools.retirement import brl_scenarios, brl_series
from oq_tools.validation.regression import ols_hac

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS = META["bars"]
CONFIGS = META["configs"]
SERIES = META["assets"]["series"]
FIXED = META["assets"]["fixed_income"]
PARAMS = META["lifecycle"]["params"]
EQUITY = CONFIGS["portfolio"]["equity"]
BONDS = CONFIGS["portfolio"]["fixed_income"]
NAMES = [*EQUITY, *BONDS]                  # the columns of every return matrix
MIXES = {name: v["equity"] for name, v in CONFIGS["comparators"].items()}
MAIN = CONFIGS["main"]
MAX_STALE_DAYS = 5                         # business days between the last yield of a month and its end
SIDE_RATE = 5.0                            # above it the fixed income target is above 40%
RSST_EXTRA_FEE = 0.0009                    # RSST's 0.99% less the 0.90% already inside KMLMSIM
IMA_B = {"IMA-B 5": "SGS12467", "IMA-B 5+": "SGS12468"}
RF_SOURCES = {"IMAB5": ("IMA-B 5", "IMA-C 5"), "IMAB5P": ("IMA-B 5+", "IMA-C 5+")}


# ---- reading the store -------------------------------------------------------------------------------------

def load_raw() -> dict:
    """The series of the study, each from an explicit provider."""
    ima = {n: store.read("total", n, provider="anbima") for n in ("IMA-C 5", "IMA-C 5+")}
    for name, code in IMA_B.items():
        ima[name] = brl_series.concat_ima(store.read("total", name, provider="anbima"),
                                          store.read("total", code, provider="bcb"))
    tickers = [v["ticker"] for v in SERIES.values()] + ["SPYSIM", "KMLMSIM", "DBMFSIM", "CASHX"]
    return {"ima": ima,
            "sim": {t: store.read("total", t, provider="reference") for t in tickers},
            "yield": {k: store.read("yield", n, provider="tesouro")
                      for k, n in (("rate10", "BRREAL10Y"), ("rate5", "BRREAL5Y"))},
            "ptax": store.read("price", "SGS1", provider="bcb"),
            "selic": store.read("rate", "SGS11", provider="bcb"),
            "cdi": store.read("rate", "SGS12", provider="bcb"),
            "ipca": store.read("indicator", "SGS433", provider="bcb")}


# ---- monthly series ----------------------------------------------------------------------------------------

def month_end_yield(daily: pd.Series) -> pd.Series:
    """The last yield of each month; NaN where it is more than `MAX_STALE_DAYS` business days before the month end."""
    s = daily.dropna()
    month = s.index.to_period("M")
    value = s.groupby(month).last()
    seen = pd.Series(s.index, s.index).groupby(month).last()
    after = (seen + pd.Timedelta(days=1)).to_numpy().astype("datetime64[D]")
    end = (value.index.to_timestamp(how="end").normalize() + pd.Timedelta(days=1)).to_numpy().astype("datetime64[D]")
    value[np.busday_count(after, end) > MAX_STALE_DAYS] = np.nan
    return value.reindex(pd.period_range(value.index[0], value.index[-1], freq="M"))


def signals(raw: dict) -> pd.DataFrame:
    """Every month-end value a target may use, in % a year: `rate10`, `rate5`, `selic_real12` (the trailing 12 months
    of Selic over those of the IPCA) and `rate10_proxy` (`selic_real12` before the market yield, then `rate10`)."""
    ipca = raw["ipca"].dropna() / 100.0
    ipca.index = ipca.index.to_period("M")
    selic = brl_series.month_compound(raw["selic"])
    year = lambda s: (1.0 + s).rolling(12).apply(np.prod, raw=True)  # noqa: E731
    out = pd.DataFrame({**{k: month_end_yield(v) for k, v in raw["yield"].items()},
                        "selic_real12": 100.0 * (year(selic) / year(ipca) - 1.0)})
    out = out.reindex(pd.period_range(out.index.min(), out.index.max(), freq="M"))
    # The 5-year curve has no quote from 2019-05-14 to 2019-08-16. It feeds one descriptive variant only, so its last
    # quote is carried over the gap (the 10-year signal of the registered rule never is); the months are flagged.
    short = raw["yield"]["rate5"].dropna()
    quoted = short.groupby(short.index.to_period("M")).last().reindex(out.index).ffill(limit=3)
    filled = quoted.where(out.index <= short.index[-1].to_period("M"))
    out["rate5_carried"] = out.rate5.isna() & filled.notna()
    out["rate5"] = out.rate5.fillna(filled)
    switch = raw["yield"]["rate10"].dropna().index[0].to_period("M")
    out["rate10_proxy"] = out.rate10.where(out.index >= switch, out.selic_real12)
    return out


def signal(sig: pd.DataFrame, column: str, months: pd.PeriodIndex, lag: int = 1) -> pd.Series:
    """The value of `column` each month of `months` acts on: the one at the end of month m - `lag`. Before the series
    has a value `lag` months back, its latest one (`lag` 1) stands in."""
    values = sig[column]
    first = values.first_valid_index()
    out = pd.Series(values.reindex(months - lag).to_numpy(), months)
    early = (months - lag) < first
    out[early] = values.reindex(months[early] - 1).to_numpy()
    if out.isna().any():
        bad = out.index[out.isna()]
        raise ValueError(f"{column}: no value {lag} month(s) before {bad[0]} (and {len(bad) - 1} other months): the "
                         "series is missing or stale there; check `oq-data status` or shorten the window")
    return out


def rf_share(rate, lo: float = 3.0, hi: float = 7.0, share_lo: float = 0.20, share_hi: float = 0.60):
    """Fixed income share: `share_lo` at `lo` % of real yield or less, `share_hi` at `hi` % or more, linear between."""
    return share_lo + (share_hi - share_lo) * np.clip((np.asarray(rate, float) - lo) / (hi - lo), 0.0, 1.0)


def rf_steps(rate):
    """The same range in steps of one point of yield: 20% below 4%, then 10 points more at 4%, 5%, 6% and 7%."""
    return 0.20 + 0.10 * np.clip(np.floor(np.asarray(rate, float) - 3.0), 0, 4)


def shares(config: dict, rate):
    """Fixed income share of one rule of `meta.yaml` at `rate`."""
    return rf_steps(rate) if config["rule"] == "steps" else rf_share(rate, config["lo"], config["hi"])


def equity_targets(sig: pd.DataFrame, config: dict, months: pd.PeriodIndex, lag: int = 1) -> np.ndarray:
    return 1.0 - shares(config, signal(sig, config["signal"], months, lag).to_numpy())


def build(raw: dict, start: str, end: str) -> pd.DataFrame:
    """The monthly matrix from `start` to `end`: RSST, GDE, IMAB5 and IMAB5P in reais, nominal and net of fees, the
    CDI, the IPCA and a `_proxy` flag per series."""
    ima, sim = raw["ima"], raw["sim"]
    cdi = brl_series.month_compound(raw["cdi"])
    fx = brl_series.month_level(raw["ptax"]).pct_change(fill_method=None)
    ipca = raw["ipca"].dropna() / 100.0
    ipca.index = ipca.index.to_period("M")
    cols: dict[str, pd.Series] = {"cdi": cdi, "ipca": ipca}
    for name, (own, proxy_name) in RF_SOURCES.items():
        r, proxy = brl_series.splice([brl_series.month_returns(ima[own]), brl_series.month_returns(ima[proxy_name]),
                                      cdi])
        cols[name], cols[f"{name}_proxy"] = brl_series.net_of_fee(r, FIXED[name]["fee"]), proxy
    for name, a in SERIES.items():
        r = brl_series.month_returns(sim[a["ticker"]])
        proxy = pd.Series(False, r.index)
        if name == "RSST":
            synthetic = brl_series.compound_months(
                brl_series.rsst_daily(sim["SPYSIM"], sim["KMLMSIM"], sim["DBMFSIM"], sim["CASHX"]), RSST_EXTRA_FEE)
            r, proxy = brl_series.splice([r, synthetic])
        r = brl_series.rv_net(r, a["fee_real"] - a["fee_embedded"], a["div_yield"])
        cols[name] = (1.0 + r) * (1.0 + fx.reindex(r.index)) - 1.0
        cols[f"{name}_proxy"] = proxy
    months = pd.period_range(start, end, freq="M")
    d = pd.DataFrame({k: v.reindex(months) for k, v in cols.items()}, index=months)
    for c in [c for c in d.columns if not c.endswith("_proxy")]:
        bad = d.index[d[c].isna()]
        if len(bad):
            raise ValueError(f"{c}: no value for {bad[0]} (and {len(bad) - 1} other months of {months[0]}.."
                             f"{months[-1]}); load the series in the store or shorten the window")
    for c in [c for c in d.columns if c.endswith("_proxy")]:
        d[c] = d[c].astype("boolean").fillna(False).astype(bool)
    return d


# ---- paths and plans ---------------------------------------------------------------------------------------

def paths_of(d: pd.DataFrame, idx: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(R, cdi, ipca) of the paths whose months are the rows `idx` (months, paths) of `d`."""
    return d[NAMES].to_numpy(np.float32)[idx], d.cdi.to_numpy(np.float32)[idx], d.ipca.to_numpy(np.float32)[idx]


def windows(months: int, length: int) -> np.ndarray:
    """(length, starts) row indices: every window of `length` months, one per start month."""
    if not 1 <= length <= months:
        raise ValueError(f"a window of {length} months does not fit in {months}")
    return np.arange(months - length + 1)[None, :] + np.arange(length)[:, None]


def plan_of(equity, acc_years: int, ret_years: int = 0) -> dict:
    """One plan: `equity` is a constant share or an equity target per month (and path)."""
    plan = {"equity": EQUITY, "bonds_acc": BONDS, "rebalance": META["lifecycle"]["withdrawal"]["rebalance"],
            "acc_rebalance": "one_way", "acc_years": acc_years, "ret_years": ret_years,
            "withdrawal_rate": META["lifecycle"]["withdrawal"]["rate"]}
    if np.ndim(equity) == 0:
        return plan | {"equity_acc": float(equity)}
    return plan | {"equity_path": equity}


def plans(rule_target: np.ndarray, acc_years: int, ret_years: int = 0) -> dict[str, dict]:
    """The rule and the fixed mixes, by name."""
    return {"rule": plan_of(rule_target, acc_years, ret_years),
            **{name: plan_of(share, acc_years, ret_years) for name, share in MIXES.items()}}


def matched_target(target: np.ndarray) -> np.ndarray:
    """A constant equity target per path: the mean of `target` (months, paths) over the path's own months."""
    return np.broadcast_to(target.mean(0, keepdims=True), target.shape).copy()


def params(mult: float = 1.0, **over) -> dict:
    """The engine's parameters with both FX costs times `mult`."""
    return PARAMS | {"fx_cost_out": PARAMS["fx_cost_out"] * mult, "fx_cost_in": PARAMS["fx_cost_in"] * mult} | over


# ---- measures ----------------------------------------------------------------------------------------------

def twr(gross: np.ndarray, contributions: np.ndarray) -> np.ndarray:
    """Monthly time-weighted returns of an account that takes `contributions` at the start of each month."""
    before = np.concatenate([[0.0], gross[:-1]]) + contributions
    return gross / before - 1.0


def irr_real(final: float, months: int, monthly: float) -> float:
    """Yearly real return of `months` real contributions of `monthly` (start of month) worth `final` at the end."""
    k = np.arange(months, 0, -1)
    lo, hi = -0.05, 0.05
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if monthly * np.sum((1 + mid) ** k) < final else (lo, mid)
    return float((1 + lo) ** 12 - 1)


def regimes(side: np.ndarray, min_months: int = 12) -> tuple[list[tuple[int, int, bool]], int]:
    """(regimes, raw crossings) of a boolean `side` per month. A regime is (first row, row after the last, side): a run
    of at least `min_months`; a shorter run belongs to the regime before it (to the first one if it opens the sample).
    With no run that long the whole sample is one regime."""
    side = np.asarray(side, bool)
    edges = np.r_[0, np.flatnonzero(side[1:] != side[:-1]) + 1, len(side)]
    runs = [(int(a), int(b), bool(side[a])) for a, b in zip(edges[:-1], edges[1:])]
    crossings = len(runs) - 1
    out: list[list] = []
    for a, b, s in runs:
        if b - a >= min_months and (not out or out[-1][2] != s):
            out.append([out[-1][1] if out else 0, b, s])
        elif out:
            out[-1][1] = b
    if not out:
        return [(0, len(side), bool(side.mean() > 0.5))], crossings
    return [(a, b, s) for a, b, s in out], crossings


def segment_contributions(log_ratio: np.ndarray, segments: list[tuple[int, int, bool]]) -> list[float]:
    """The change of `log_ratio` inside each segment; they add up to its last value."""
    at = np.r_[0.0, [log_ratio[b - 1] for _, b, _ in segments]]
    return [float(x) for x in np.diff(at)]


def largest_share(contributions: list[float]) -> float:
    total = float(np.sum(np.abs(contributions)))
    return float(np.max(np.abs(contributions)) / total) if total else 0.0


def real_returns(d: pd.DataFrame) -> pd.DataFrame:
    """Real monthly returns of the bond, the equity mix (rebalanced monthly), and the long bond."""
    deflate = lambda r: (1.0 + r) / (1.0 + d.ipca) - 1.0  # noqa: E731
    return pd.DataFrame({"rf": deflate(d.IMAB5), "rv": deflate(sum(w * d[n] for n, w in EQUITY.items())),
                         "rf_long": deflate(d.IMAB5P)})


def forward(d: pd.DataFrame, sig: pd.DataFrame, years: int) -> pd.DataFrame:
    """One row per start month with `years` full years ahead: `x`, the yield at the end of the month before (a
    fraction), and the annualised real return of the bond, the equity mix, their difference and the long bond."""
    h = 12 * years
    r = real_returns(d)
    logs = np.log1p(r).rolling(h).sum().shift(-(h - 1))
    out = np.expm1(logs / years).iloc[:len(d) - h + 1].copy()
    out["diff"] = out.rf - out.rv
    out["x"] = signal(sig, "rate10", out.index).to_numpy() / 100.0
    return out


def predictive(d: pd.DataFrame, sig: pd.DataFrame, years: int) -> dict:
    """One separate Newey-West regression per return on the starting yield."""
    f = forward(d, sig, years)
    out = {}
    for name in ("rf", "rv", "diff", "rf_long"):
        fit = ols_hac(f.x.to_numpy(), f[name].to_numpy(), 12 * years - 1)
        out[name] = fit | {"windows_without_overlap": len(d) // (12 * years)}
    return out


def metrics(income: np.ndarray) -> tuple[float, float]:
    """(M1, M2) of real yearly incomes (years, paths): 10th percentiles of the mean year and of the worst year."""
    return float(np.percentile(income.mean(0), 10)), float(np.percentile(income.min(0), 10))


# ---- the rate-linked Monte Carlo ---------------------------------------------------------------------------

def fit_link(d: pd.DataFrame, sig: pd.DataFrame) -> dict:
    """The AR(1) of the yield and the bond's return on the yield of the month before, on the months of `d`."""
    x = signal(sig, "rate10", d.index).to_numpy() / 100.0            # end of m-1
    now = sig.rate10.reindex(d.index).to_numpy() / 100.0              # end of m
    if np.isnan(now).any():
        raise ValueError("rate10: a month of the window has no end-of-month yield")
    phi, c = np.polyfit(x, now, 1)
    mu = float(x.mean())
    r = real_returns(d).rf.to_numpy()
    a = float(np.mean(r - x / 12.0))
    return {"phi": float(phi), "mu": mu, "eta": now - (c + phi * x), "a": a, "eps": r - a - x / 12.0,
            "mean_r": float(r.mean()), "x_prev": x}


def model_paths(d: pd.DataFrame, fit: dict, H: int, n: int, seed: int, *, linked: bool) -> tuple:
    """(R, cdi, ipca, equity target) of `n` paths of `H` months. Circular blocks of 12 months draw the historical month
    that gives the yield shock, the bond residual, the equity returns, the CDI and the IPCA together. `linked` False is
    the placebo: the same draws, the bond's return without the yield."""
    idx = brl_scenarios.block_indices(len(d), H, 12, n, seed, circular=True)
    R, cdi, ipca = paths_of(d, idx)
    target = np.empty((H, n))
    bond = np.empty((H, n))
    x = fit["x_prev"][idx[0]]
    for t in range(H):
        target[t] = 1.0 - rf_share(100.0 * x, MAIN["lo"], MAIN["hi"])
        expected = fit["a"] + x / 12.0 if linked else fit["mean_r"]
        bond[t] = expected + fit["eps"][idx[t]]
        x = fit["mu"] + fit["phi"] * (x - fit["mu"]) + fit["eta"][idx[t]]
    R[:, :, NAMES.index("IMAB5")] = (1.0 + bond) * (1.0 + ipca.astype(float)) - 1.0
    return R, cdi, ipca, target


# ---- verdicts ----------------------------------------------------------------------------------------------

def verdicts(parts: dict, bars: dict = BARS) -> dict:
    """H1 to H7 from what was measured; `pass` and the measured values."""
    h1, h2, h3, h4, h5, h6, h7 = (parts[f"h{i}"] for i in range(1, 8))
    slope_t = lambda name: [h5[name][h]["t_slope"] for h in h5[name]]  # noqa: E731
    rf_ok = sum(v["slope"] > 0 and v["t_slope"] >= bars["h5"]["t_min"] for v in h5["rf"].values())
    rv_ok = sum(abs(t) < bars["h5"]["t_min"] for t in slope_t("rv"))
    gap = h6["linked"]["mean"] - h6["placebo"]["mean"]
    band = bars["h6"]["sds"] * float(np.hypot(h6["linked"]["sd"], h6["placebo"]["sd"]))
    passed = {
        "H1": all(v > bars["h1"]["ratio_above"] for v in h1.values()),
        "H2": all(v >= bars["h2"]["share_min"] for v in h2.values()),
        "H3": all(h3["rule"][m] >= h3[mix][m] for mix in MIXES for m in ("m1", "m2")),
        "H4": all(v > bars["h4"]["largest_share_above"] for v in h4.values()),
        "H5": rf_ok >= bars["h5"]["horizons"] and rv_ok >= bars["h5"]["horizons"],
        "H6": gap > band,
        "H7": all(v <= bars["h7"]["max_passed_required"] for v in h7.values()),
    }
    measured = {"H1": h1, "H2": h2, "H3": h3, "H4": h4,
                "H5": {"rf_horizons_passing": rf_ok, "rv_horizons_passing": rv_ok}, "H6": {"gap": gap, "band": band},
                "H7": h7}
    return {h: {"pass": bool(v), "measured": measured[h]} for h, v in passed.items()}
