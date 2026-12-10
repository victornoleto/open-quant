"""Rules of study portfolio/002: the 70/30 account, a core of GDE and RSST (return-stacking/000's funds) and the M4UX sleeve (composer/001's weights),
in one account with a band, a monthly contribution and one tax on the sum. The account, its risk split and its Monte Carlo are `oq_tools.tactical.core_sleeve`'s
(tools 9 and 10 of the queue); the sleeve's weights and the core's fund series come from the files of studies composer/001 and return-stacking/000, loaded
under other module names, never copied and never edited.

What lives here is new and small: the 18 configurations, how the account's prices are put together (and the error when the core has no close in a
window), the metrics of one run, the rolling windows, the acceptance bootstrap and the verdicts of H1 to H10 from the measured numbers (so the tests can
recompute them from the written results).

Everything takes plain frames and series, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.tactical.core_sleeve import joint_bootstrap, simulate_account
from oq_tools.validation.sharpe import sharpe

STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS, ACCOUNT, WIN, MC = META["bars"], META["account"], META["windows"], META["monte_carlo"]
TD = 252
SLEEVE = ["TQQQ", "PSQ", "ZROZ", "BIL"]
CORE = dict(ACCOUNT["core"])
START, END, LONG_START = (pd.Timestamp(WIN[k]) for k in ("start", "end", "long_start"))
SHARES = META["configs"]["S_share_sweep"]["target"]
CRASHES = {k: (pd.Timestamp(v[0]), pd.Timestamp(v[1])) for k, v in WIN["crashes"].items()}
STARTS = {int(k): pd.Timestamp(v) for k, v in WIN["starts"].items()}
BOOT = META["bootstrap"]["acceptance"]
BASE = "S|0.3"
_KW = ("target", "transfer", "band", "contrib", "contrib_mode", "core_band", "exec", "cost", "min_change", "tax_rate", "initial")


# ---- the files of the other studies ------------------------------------------------------------------

def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_c001():
    """Study composer/001's core (the panels, the trees' mix and `m4ux_weights`, the simulator's runner), under another module name."""
    return _load("core_c001", STUDIES / "composer/001-blend4-to-m4ux" / "src" / "core.py")


@cache
def load_run_c001():
    """Study composer/001's run (`load()` builds the real and the long panel into `G`): its module imports a sibling called `core`, so that name is pointed at
    composer/001's core while it loads and put back after, with `sys.path` as it was (this study's own `core` stays this one)."""
    saved_path, saved_core = list(sys.path), sys.modules.get("core")
    sys.modules["core"] = load_c001()
    try:
        return _load("run_c001", STUDIES / "composer/001-blend4-to-m4ux" / "src" / "run.py")
    finally:
        sys.path[:] = saved_path
        if saved_core is None:
            sys.modules.pop("core", None)
        else:
            sys.modules["core"] = saved_core


@cache
def load_rs000():
    """Study return-stacking/000's core (`er_rules`, `build_funds`: the funds' series, GDE and RSST spliced onto their simulations), under another module name."""
    return _load("core_rs000", STUDIES / "return-stacking/000-return-stacked-core" / "src" / "core.py")


# ---- the 18 configurations ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Config:
    key: str                    # "S|<share>" (the sweep) or "R|<rule>" (the rules at 30%)
    family: str                 # S or R
    kwargs: tuple               # the `simulate_account` arguments the row changes, as (name, value) pairs

    @property
    def args(self) -> dict:
        return dict(self.kwargs)


def configs() -> list[Config]:
    """The registered 18: 11 shares of the sleeve under the base rule (the 30% one is the portfolio in use) and 7 rules at 30%."""
    out = [Config(f"S|{t:.1f}", "S", (("target", t),)) for t in SHARES]
    for r in META["configs"]["R_rules_at_30"]:
        kw = {k: v for k, v in r.items() if k != "key"}
        out.append(Config(f"R|{r['key']}", "R", tuple(sorted({"target": ACCOUNT["target"], **kw}.items()))))
    return out


# ---- the account's prices ----------------------------------------------------------------------------

def account_prices(closes: pd.DataFrame, opens: pd.DataFrame, funds: pd.DataFrame, bench: tuple[str, ...] = ("QQQ", "SPY")) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(opens, closes) of the account on the panel's sessions: the sleeve's four tickers and the benchmarks from the panel, the core's funds reindexed onto
    it. The core and the benchmarks trade only at the close, so their open is the close. A window with a missing core close is not interpolated:
    `check_core` raises with the date."""
    idx = closes.index
    cl = closes[[*SLEEVE, *bench]].join(funds[list(CORE)].reindex(idx))
    op = opens[SLEEVE].join(cl[[*bench, *CORE]])
    return op, cl


def check_core(closes: pd.DataFrame, start, end) -> None:
    """Raises with the date when a core fund has no close in the window (the account would otherwise skip it silently)."""
    win = closes.loc[start:end, list(CORE)]
    bad = win.isna()
    if bad.to_numpy().any():
        row = bad.any(axis=1).to_numpy().argmax()
        col = bad.iloc[row].idxmax()
        raise ValueError(f"the core fund {col} has no close on {win.index[row]:%Y-%m-%d}: start the window after that fund's first close or rebuild the series")


def run_account(prices: tuple[pd.DataFrame, pd.DataFrame], W: pd.DataFrame, start, end=None, *, core: dict | None = None, **over):
    """`simulate_account` with the registered account (meta.yaml `account`) and `over` changed."""
    op, cl = prices
    check_core(cl, start, end)
    args = {k: ACCOUNT[k] for k in _KW} | over
    return simulate_account(core or CORE, W, op, cl, start=start, end=end, **args)


# ---- the metrics of one run --------------------------------------------------------------------------

def worst_year(unit: pd.Series, min_sessions: int = 200) -> float:
    """The worst calendar-year return of the unit curve among the years with at least `min_sessions` sessions (NaN when none)."""
    ye = unit.groupby(unit.index.year).last()
    ret = ye / ye.shift(1, fill_value=unit.iloc[0]) - 1
    n = unit.groupby(unit.index.year).size()
    ret = ret[n >= min_sessions]
    return float(ret.min()) if len(ret) else float("nan")


def stats(res, rf: pd.Series) -> dict:
    """The metrics of a run (net, after the single tax; `irr_gross` is the run without it): see meta.yaml `metrics`."""
    run, years = res.net, (len(res.net.equity) - 1) / TD
    unit = run.unit
    r = unit.pct_change().iloc[1:]
    share = run.share.iloc[21:]
    return {"final": float(run.liquidation_after_tax), "irr": run.irr(), "irr_gross": res.gross.irr(), "tax_drag": res.gross.irr() - run.irr(),
            "cagr": float(unit.iloc[-1] ** (1 / years) - 1), "sharpe": sharpe(r - rf.reindex(r.index).fillna(0.0)),
            "max_dd": float((unit / unit.cummax() - 1).min()), "worst_year": worst_year(unit),
            "share_min": float(share.min()), "share_max": float(share.max()), "share_mean": float(share.mean()),
            "transfers_year": len(run.transfers) / years, "tax_total": float(run.taxes["tax"].sum()),
            "years": years, "contributed": float(run.flows.sum() + run.initial)}


def crash_returns(unit: pd.Series) -> dict:
    """The unit curve's return over each crash window (peak to trough of the S&P 500), from a full run; NaN when the window is outside the run."""
    out = {}
    for k, (a, b) in CRASHES.items():
        s = unit.loc[a:b]
        out[k] = float(s.iloc[-1] / s.iloc[0] - 1) if len(s) > 1 and s.index[0] <= a + pd.Timedelta(days=5) else float("nan")
    return out


def rolling_windows(index: pd.DatetimeIndex, first: int = 1988, last: int = 2016, years: int = 10) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """(start, end) of the rolling windows: the first session of January of each year `first`..`last`, to the last session before the same date `years` later."""
    out = []
    for y in range(first, last + 1):
        start = index[index >= pd.Timestamp(f"{y}-01-01")][0]
        stop = index[index < start + pd.DateOffset(years=years)][-1]
        out.append((start, stop))
    return out


# ---- the acceptance bootstrap ------------------------------------------------------------------------

def improves(dsh, ddd):
    """The legacy's criterion: delta Sharpe above 0.02 without a worse drawdown, or delta drawdown above 1 point without a worse Sharpe."""
    return ((dsh > 0.02) & (ddd >= 0)) | ((ddd > 0.01) & (dsh >= 0))


def paired(rc: pd.Series, rr: pd.Series, rf: pd.Series, ix: np.ndarray) -> dict:
    """Share of resamples (indices `ix`, the same for both) in which the account `rc` improves on `rr`; the series are the unit curves' daily returns."""
    j = pd.concat([rc, rr, rf], axis=1, keys=["c", "r", "f"]).dropna()
    if len(j) != ix.shape[1]:
        raise ValueError(f"the paired bootstrap needs {ix.shape[1]} sessions in common, got {len(j)}: use boot_indices({len(j)})")
    path_stats, f = load_c001().path_stats, j["f"].to_numpy()
    sc, dc = path_stats(j["c"].to_numpy(), f, ix)
    sr, dr = path_stats(j["r"].to_numpy(), f, ix)
    return {"p_improves": float(improves(sc - sr, dc - dr).mean()), "p_sharpe": float((sc - sr > 0).mean()), "p_drawdown": float((dc - dr > 0).mean())}


def boot_indices(n: int) -> np.ndarray:
    return load_c001().boot_indices(n, BOOT["resamples"], BOOT["block_mean"], BOOT["seed"])


# ---- the Monte Carlo ---------------------------------------------------------------------------------

def edge_shifts(core_r: pd.Series, sleeve_r: pd.Series) -> dict[str, float]:
    """The daily return taken from the sleeve in each scenario: none, half and all of the mean daily difference (sleeve - core) over their common days."""
    d = float((sleeve_r - core_r).dropna().mean())
    return {"historical": 0.0, "half_edge": d / 2, "no_edge": d}


def monte_carlo(core_r: pd.Series, sleeve_r: pd.Series, *, years: int, paths: int | None = None) -> pd.DataFrame:
    """One row per scenario and share: P(beating the core alone), final value quantiles, median maximum drawdown, P(drawdown deeper than 40%)."""
    rows = []
    for name, shift in edge_shifts(core_r, sleeve_r).items():
        df = joint_bootstrap(core_r, sleeve_r, shares=MC["shares"], years=years, paths=paths or MC["paths"], block=MC["block"], band=MC["band"],
                             initial=MC["initial"], contrib=MC["contrib"], every=MC["every"], shift=shift, seed=MC["seed"])
        for share, g in df.groupby("share"):
            rows.append({"scenario": name, "years": years, "share": share, "p_beats_core": float(g["beats_core"].mean()) if share > 0 else float("nan"),
                         "final_p5": float(g["final"].quantile(.05)), "final_median": float(g["final"].median()), "final_p95": float(g["final"].quantile(.95)),
                         "max_dd_median": float(g["max_dd"].median()), "max_dd_p5": float(g["max_dd"].quantile(.05)), "p_dd_gt40": float((g["max_dd"] < -.40).mean())})
    return pd.DataFrame(rows)


# ---- the verdicts ------------------------------------------------------------------------------------

def _row(rows: list[dict], key: str, panel: str) -> dict:
    hit = [r for r in rows if r["key"] == key and r["panel"] == panel]
    if len(hit) != 1:
        raise KeyError(f"expected one row for {key!r} on the {panel!r} panel, found {len(hit)}")
    return hit[0]


def verdicts(rows: list[dict], windows: list[dict], mc: pd.DataFrame, risk: dict, boot: dict, gates_passed: int, bars: dict = BARS) -> dict:
    """H1 to H10 from the measured numbers: `rows` (the 18 configurations on both panels: key, panel, irr, sharpe, max_dd, ...), `windows` (the rolling
    windows: start, share, irr), `mc` (`monte_carlo` for 10 years), `risk` (`risk_split` at 30%), `boot` (`paired`) and the gates the base account passed."""
    out = {}
    b = bars["h1"]
    m1 = {}
    for panel in b["panels"]:
        a, c = _row(rows, "S|0.0", panel), _row(rows, BASE, panel)
        m1[panel] = {"delta_irr": c["irr"] - a["irr"], "delta_sharpe": c["sharpe"] - a["sharpe"], "delta_dd": c["max_dd"] - a["max_dd"]}
    out["H1"] = {"pass": all(v["delta_irr"] >= b["delta_irr_min"] and v["delta_sharpe"] >= b["delta_sharpe_min"] and v["delta_dd"] >= -b["dd_deeper_max"] for v in m1.values()), "measured": m1}
    sweep = sorted((r for r in rows if r["key"].startswith("S|") and r["panel"] == "long"), key=lambda r: r["key"])
    dds = {float(r["key"][2:]): r["max_dd"] for r in sweep}
    best = max(dds, key=dds.get)
    b = bars["h2"]
    out["H2"] = {"pass": b["min_share_range"][0] <= best <= b["min_share_range"][1] and dds[1.0] <= dds[best] - b["dd_gap_min"] + 1e-12,
                 "measured": {"best_share": best, "best_dd": dds[best], "dd_at_100": dds[1.0], "gap": dds[best] - dds[1.0]}}
    irrs = [r["irr"] for r in sweep]
    out["H3"] = {"pass": all(y > x for x, y in zip(irrs, irrs[1:])), "measured": {"irr": irrs, "min_step": float(np.diff(irrs).min())}}
    out["H4"] = {"pass": boot["p_improves"] >= bars["h4"]["p_min"] - 1e-12, "measured": boot}
    b, g = bars["h5"], lambda k: _row(rows, k, "long")
    base, never = g(BASE), g("R|shortfall+never")
    m5 = {"share_max_no_transfer": never["share_max"], "irr_fixed_vs_shortfall": abs(base["irr"] - g("R|fixed+band5")["irr"]),
          "irr_band_vs_annual": abs(base["irr"] - g("R|shortfall+annual")["irr"]), "core_band_tax_ratio": g("R|shortfall+band5+core5")["tax_total"] / base["tax_total"],
          "core_band_irr_gain": g("R|shortfall+band5+core5")["irr"] - base["irr"]}
    out["H5"] = {"pass": m5["share_max_no_transfer"] > b["share_above"] and m5["irr_fixed_vs_shortfall"] <= b["irr_fixed_vs_shortfall_max"] and m5["irr_band_vs_annual"] <= b["irr_band_vs_annual_max"]
                 and m5["core_band_tax_ratio"] >= b["core_band_tax_ratio_min"] and m5["core_band_irr_gain"] <= b["core_band_irr_gain_max"], "measured": m5}
    b = bars["h6"]
    at = mc[(mc["years"] == 10) & np.isclose(mc["share"], b["share"])].set_index("scenario")["p_beats_core"]
    out["H6"] = {"pass": bool(at["historical"] >= b["p_hist_min"] and at["no_edge"] <= b["p_no_edge_max"]), "measured": {k: float(v) for k, v in at.items()}}
    b = bars["h7"]
    out["H7"] = {"pass": bool(risk["risk_share"] >= b["risk_share_min"] and risk["corr_worst5"] < risk["corr"]),
                 "measured": {k: risk[k] for k in ("risk_share", "corr", "corr_down", "corr_worst5", "beta", "vol")}}
    w = pd.DataFrame(windows)
    a0, a3 = w[np.isclose(w["share"], 0.0)].set_index("start")["irr"], w[np.isclose(w["share"], 0.3)].set_index("start")["irr"]
    wins = float((a3 > a0.reindex(a3.index)).mean())
    out["H8"] = {"pass": wins >= bars["h8"]["win_share_min"] - 1e-12 and len(a3) == bars["h8"]["windows"], "measured": {"win_share": wins, "windows": len(a3)}}
    out["H9"] = {"pass": gates_passed <= bars["h9"]["max_passed_required"], "measured": {"passed_required": gates_passed}}
    base_s, core_s = g(BASE), g("S|0.0")
    out["H10"] = {"pass": base_s["tax_drag"] <= bars["h10"]["gap_max"] and base_s["tax_drag"] > core_s["tax_drag"],
                  "measured": {"tax_drag_30": base_s["tax_drag"], "tax_drag_core": core_s["tax_drag"]}}
    return out


# ---- the two identities ------------------------------------------------------------------------------

def rel_gap(a: pd.Series, b: pd.Series) -> float:
    """The largest relative gap |a / b - 1| over the dates the two series share."""
    j = pd.concat([a, b], axis=1, join="inner")
    return float((j.iloc[:, 0] / j.iloc[:, 1] - 1).abs().max())


def buy_and_hold(funds: pd.DataFrame, index: pd.DatetimeIndex, weights: dict | None = None, initial: float = ACCOUNT["initial"]) -> pd.Series:
    """The core bought at the first close of `index` at its weights (normalized to 1) and left alone: the account at target 0 with no contribution, tax or cost."""
    w = pd.Series(weights or CORE)
    w = w / w.sum()
    px = funds.reindex(index)[list(w.index)]
    return (px / px.iloc[0] * w * initial).sum(axis=1)
