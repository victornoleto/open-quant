"""Leveraged ETF Slippage: a real LETF (e.g. TQQQ) against a synthetic one
built from the underlying (e.g. QQQ) with explicit costs, plus three daily fits: the regression of the LETF on the
underlying, the slippage (mean of the real − synthetic gap, with two diagnostic OLS) and the spread and swap fit
(the SW and SP that explain the observed financing cost).


- Synthetic = the ticker `U?L=..&SP=sgn(L)·SP&SW=..&FR=..&E=..[&UE=..]`, that is `L·(r_U + UE/252) − SW·(L−1)·(FR+SP)/252 −
  E/252` (`tickers.series`). Window: intersection of the 3 series; base day = last session up to `start_date`.
- Everything in daily % (return × 100). `x` = underlying return + UE/252. Deviations with ddof 1.
- Spread and swap fit: `y = (L·x − real − E/252)·252/(L−1) = SW·(FR + SP)` (FR in % a year), regression of `y` on FR.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.letf import letf_analysis as la
from oq_tools.core import tickers
from oq_tools.core.validate import checked

TD = bt.TRADING_DAYS
NAN = float("nan")
LINE_POINTS = 100  # points of the fitted lines (from min(x) to max(x))
MIN_OBS = 252
MIN_FR_RANGE, MIN_FR_STD = 1.0, 0.25  # minimum variation of the financing rate (both must hold)
SW_BOUNDS = (1.0, 1.4)  # swap_lower_bound / swap_upper_bound
FIXED_SW = 1.1  # SW of the `fixed_swap_low_variability` mode: a constant
FR_STEP_TOL = 5e-4  # the published rate has 2 decimals; FR recovered from the index is off by ~3e-5: round within this
BLOCK_KEYS = ["target_currency", "currency_usage", "detail_level", "locked_tabs", "charts",
              "rolling_distribution_statistics", "holding_period_statistics", "income", "attribution",
              "asset_statistics", "drawdowns", "allocations", "ticker_allocations", "allocation_labels", "stats",
              "ls_stats", *[f"{k}_stats_{h}" for k in ("sw", "pw", "swr", "pwr") for h in (10, 15, 20, 25, 30, 35, 40, "rw")],
              "withdrawal_surface", "withdrawal_start_rates", "errors", "limiting_ticker", "benchmark_ticker_used",
              "benchmark_explicit", "start_date", "end_date", "annual_returns", "quarterly_returns", "monthly_returns",
              "weekly_returns", "daily_returns", "annual_return_statistics", "quarterly_return_statistics",
              "monthly_return_statistics", "weekly_return_statistics", "daily_return_statistics", "corrs", "betas",
              "weekly_corrs", "weekly_betas", "monthly_corrs", "monthly_betas", "quarterly_corrs", "quarterly_betas",
              "annual_corrs", "annual_betas", "rebalancing_stats", "rebalancing_events", "cashflow_events",
              "treasury_yield_start", "treasury_yield_end", "treasury_yield_avg", "tbill_start", "tbill_end",
              "tbill_avg", "interest_rate_series", "interest_rate_labels"]  # output order
EQUATION = "LETF return = slope × underlying return + intercept"
NOTES = [
    "Both fits run on daily returns of the fund and the underlying matched day by day over the common dates.",
    "The constrained model fixes leverage, financing rate, borrowing spread, swap exposure factor and expense ratio "
    "as entered; slippage is the mean of what the model leaves unexplained.",
]


def fmt(v: float, nd: int = 6) -> str:
    """Number with up to `nd` decimals, without trailing zeros."""
    s = f"{round(float(v), nd):.{nd}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def synthetic_ticker(under: str, L: float, sp: float, sw: float, fr: str, er: float, ue: float, nd: int = 6) -> str:
    """The synthetic ticker; `sp` is the input spread (positive): the leverage sign is applied here."""
    s = f"{under}?L={fmt(L, nd)}&SP={fmt(math.copysign(sp, L) if sp else 0.0, nd)}&SW={fmt(sw, nd)}&FR={fr}&E={fmt(er, nd)}"
    return s + (f"&UE={fmt(ue, nd)}" if ue else "")


def ols(x: np.ndarray, y: np.ndarray) -> dict:
    """Least-squares line of `y` on `x` and the residual metrics (rmse with divisor n−2, mae with n)."""
    slope, icpt = np.polyfit(x, y, 1)
    fit = slope * x + icpt
    res = y - fit
    ss = ((y - y.mean()) ** 2).sum()
    return {"slope": float(slope), "intercept_daily": float(icpt), "r2": float(1 - (res ** 2).sum() / ss) if ss else NAN,
            "rmse": float(np.sqrt((res ** 2).sum() / (len(x) - 2))), "mae": float(np.abs(res).mean()),
            "n_obs": int(len(x)),
            "fit": fit, "res": res}


class Fit:
    """Aligned series of the window (returns in %), ready for the fits."""

    def __init__(self, body: dict):
        if body.get("target_currency", "USD") != "USD":
            raise NotImplementedError("LETF Slippage is only supported in USD")
        self.body = body
        self.letf = body["letf_ticker"].upper()
        self.under = body["underlying_ticker"].upper()
        for t in (self.letf, self.under):
            if "?" in t or t.startswith("B!"):
                raise ValueError(f"ticker {t} does not accept modifiers")
        self.L = float(body["leverage"])
        self.er = float(body["expense_ratio"])
        self.ue = float(body["underlying_expense_ratio"])
        self.sw = float(body["swap_exposure_factor"])
        self.sp = float(body["borrowing_spread"])
        self.fr_code = body["financing_rate"].upper()
        self.start_value = float(body["start_value"])
        self.synthetic = synthetic_ticker(self.under, self.L, self.sp, self.sw, self.fr_code, self.er, self.ue)
        paths = {"u": tickers.series(self.under), "r": tickers.series(self.letf),
                 "s": tickers.series(self.synthetic)}
        common = paths["u"].index.intersection(paths["r"].index).intersection(paths["s"].index)
        start, end = pd.Timestamp(body["start_date"] or common[0]), pd.Timestamp(body["end_date"] or common[-1])
        first = common[common <= start]  # base day: the last session UP TO start_date (as in LETF Analysis)
        self.index = bt.sessions(common[(common >= (first[-1] if len(first) else common[0])) & (common <= end)], body)
        firsts = {self.letf: tickers.native_start(self.letf), self.under: tickers.native_start(self.under)}
        self.limiting = max(firsts, key=lambda t: firsts[t]) if start < max(firsts.values()) else ""
        self.px = pd.DataFrame(paths).loc[self.index]
        self.r_cash = bt.load_prices([bt.RISK_FREE], None)[bt.RISK_FREE].reindex(self.index).ffill().pct_change().iloc[1:]
        ret = self.px.pct_change().iloc[1:] * 100
        self.dates = ret.index
        self.x = (ret["u"] + self.ue / TD).to_numpy()
        self.y = ret["r"].to_numpy()
        self.syn = ret["s"].to_numpy()
        fr = tickers._financing(self.fr_code, self.index).iloc[1:].to_numpy() * TD * 100
        near = np.round(fr, 2)
        self.fr = np.where(np.abs(fr - near) < FR_STEP_TOL, near, fr)  # yearly rate in %

    def value(self, col: str) -> pd.Series:
        v = self.px[col]
        return v / v.iloc[0] * self.start_value


def _ts(fit: Fit) -> list[int]:
    return bt._ts(fit.dates)


def _line(x: np.ndarray, slope: float, icpt: float) -> tuple[list, list]:
    lx = np.linspace(x.min(), x.max(), LINE_POINTS)
    return lx.tolist(), (slope * lx + icpt).tolist()


def _scatter(fit: Fit, x: np.ndarray, y: np.ndarray, o: dict, with_dates: bool = True) -> dict:
    lx, ly = _line(x, o["slope"], o["intercept_daily"])
    return {"scatter_x": x.tolist(), "scatter_y": y.tolist(), "scatter_dates": [d.strftime("%Y-%m-%d") for d in fit.dates],
            "line_x": lx, "line_y": ly}


def _ols_block(fit: Fit, x: np.ndarray, y: np.ndarray, equation: str) -> dict:
    o = ols(x, y)
    return {"slope": o["slope"], "intercept_daily": o["intercept_daily"],
            "intercept_annualized": o["intercept_daily"] * TD, "r2": o["r2"], "rmse": o["rmse"], "mae": o["mae"],
            "n_obs": o["n_obs"], "equation": equation, **_scatter(fit, x, y, o),
            "fitted_chart": [_ts(fit), y.tolist(), o["fit"].tolist()], "residual_chart": [_ts(fit), o["res"].tolist()]}


def backtest(fit: Fit) -> dict:
    """Underlying, real LETF and synthetic, rebased to `start_value` over the common window."""
    ctx = type("Ctx", (), {"index": fit.index, "r_cash": fit.r_cash})()
    block = la.backtest_block(ctx, [fit.value("u"), fit.value("r"), fit.value("s")])
    block["limiting_ticker"] = fit.limiting
    return {k: block[k] for k in BLOCK_KEYS}


def regression_fit(fit: Fit) -> dict:
    out = _ols_block(fit, fit.x, fit.y, EQUATION)
    del out["equation"]
    return {**{k: out[k] for k in ("slope", "intercept_daily", "intercept_annualized", "r2", "rmse", "mae", "n_obs")},
            "equation": EQUATION, **{k: out[k] for k in out if k.startswith(("scatter", "line"))},
            "fitted_chart": out["fitted_chart"], "residual_chart": out["residual_chart"]}


def _pct(v: float, nd: int) -> str:
    return f"{v:.{nd}f}%"


def model_fit(fit: Fit) -> dict:
    gap = fit.y - fit.syn
    mean = float(gap.mean())
    avg_fr = float(fit.fr.mean())
    L = fit.L
    sp = math.copysign(fit.sp, L)
    const = -(fit.sw * (L - 1) * (avg_fr + sp) + fit.er) / TD  # daily, in %: constant part of the restricted model
    cx, cl = _line(fit.x, L, const + mean)
    under = _ols_block(fit, fit.x, gap, "LETF residual = slope × adjusted underlying return + intercept")
    fin = _ols_block(fit, fit.fr, gap, "LETF residual = slope × financing rate + intercept")
    sgn = "+" if mean >= 0 else "-"
    return {
        "daily_slippage": mean, "annualized_slippage": mean * TD, "average_financing_rate": avg_fr,
        "residual_std_daily": float(gap.std(ddof=1)), "residual_std_annualized": float(gap.std(ddof=1) * math.sqrt(TD)),
        "mean_abs_residual": float(np.abs(gap - mean).mean()), "n_obs": int(len(gap)),
        "equation": "LETF return = L × adjusted underlying return - SW × (L - 1) × (FR + SP) / 252 - E / 252 + slippage",
        "model_chart": [_ts(fit), fit.y.tolist(), fit.syn.tolist(), (fit.syn + mean).tolist()],
        "residual_chart": [_ts(fit), gap.tolist()],
        "constrained_scatter_x": fit.x.tolist(), "constrained_scatter_y": fit.y.tolist(),
        "constrained_scatter_dates": [d.strftime("%Y-%m-%d") for d in fit.dates],
        "constrained_line_x": cx, "constrained_line_y": cl,
        "constrained_equation": (f"LETF return = {fmt(L, 4)} × adjusted underlying return - (SW {fmt(fit.sw, 4)} × "
                                 f"({fmt(L, 4)} - 1) × (avg FR {_pct(avg_fr, 2)} + SP {_pct(sp, 2)}) + ER "
                                 f"{_pct(fit.er, 2)}) / 252 {sgn} {_pct(abs(mean), 4)}"),
        "residual_scatter_slope": under["slope"], "residual_scatter_intercept_daily": under["intercept_daily"],
        "scatter_x": under["scatter_x"], "scatter_y": under["scatter_y"], "scatter_dates": under["scatter_dates"],
        "line_x": under["line_x"], "line_y": under["line_y"],
        "financing_scatter_slope": fin["slope"], "financing_scatter_intercept_daily": fin["intercept_daily"],
        "financing_scatter_x": fin["scatter_x"], "financing_scatter_y": fin["scatter_y"],
        "financing_scatter_dates": fin["scatter_dates"], "financing_line_x": fin["line_x"],
        "financing_line_y": fin["line_y"],
        "underlying_residual_fit": under, "financing_residual_fit": fin,
    }


def spread_swap_fit(fit: Fit, reg: dict) -> dict:
    """Spread and swap fit: with a fixed calibration L, `y = SW·(FR + SP)` is linear in FR; SW comes from the slope
    and SP from the intercept (SP ≥ 0). With little variation of the financing rate SW stays fixed and only SP is fit."""
    L = fit.L
    n = len(fit.y)
    slope = reg["slope"]
    # The fitted slope calibrates L when it is finite, of the same sign as L and different from 1; otherwise the
    # leverage typed in holds.
    fitted = math.isfinite(slope) and slope * L > 0 and slope != 1
    Lc = slope if fitted else L
    y = (Lc * fit.x - fit.y - fit.er / TD) * TD / (Lc - 1)  # = SW·(FR + signed SP)
    frng, fstd = float(fit.fr.max() - fit.fr.min()), float(fit.fr.std(ddof=1))
    if n < MIN_OBS:
        raise NotImplementedError("Spread and swap fit with fewer than 252 observations is not supported")
    sign = math.copysign(1.0, L)
    if frng >= MIN_FR_RANGE and fstd >= MIN_FR_STD:
        mode, status = "estimated", "SW and spread were fit together."
        note = "Financing-rate variability passed the threshold, so SW and spread were fit together."
        w, c = np.polyfit(fit.fr, y, 1)
        sp_signed = c / w
        if sp_signed * sign < 0:  # a negative spread is refused: SP = 0 and SW from the line through the origin
            sp_signed = 0.0
            w = float((fit.fr * y).sum() / (fit.fr ** 2).sum())
        fixed_sw = NAN
        sw = float(min(max(w, SW_BOUNDS[0]), SW_BOUNDS[1]))
        if sw != w:  # SW clipped at the bounds: the spread refits the mean
            sp_signed = float((y / sw - fit.fr).mean())
            if sp_signed * sign < 0:
                sp_signed = 0.0
    else:
        mode, status = "fixed_swap_low_variability", "Financing variability was low, so SW was fixed."
        note = "Financing-rate variability was below the threshold, so SW was fixed and spread was fit from the average cost gap."
        sw = fixed_sw = FIXED_SW
        sp_signed = float((y / sw - fit.fr).mean())
        if sp_signed * sign < 0:
            sp_signed = 0.0
    sp = float(abs(sp_signed))
    model = Lc * fit.x - sw * (Lc - 1) / TD * (fit.fr + sp_signed) - fit.er / TD
    res = fit.y - model
    lo, hi = float(fit.fr.min()), float(fit.fr.max())
    lx = np.linspace(lo, hi, LINE_POINTS)
    return {
        "mode": mode, "status": status, "n_obs": n, "min_obs": MIN_OBS, "financing_rate_range": frng,
        "financing_rate_std": fstd, "min_financing_rate_range": MIN_FR_RANGE, "min_financing_rate_std": MIN_FR_STD,
        "input_leverage": L, "fitted_leverage": slope, "calibration_leverage": Lc,
        "calibration_leverage_source": "fitted_slope" if fitted else "entered_leverage",
        "input_borrowing_spread": fit.sp, "input_swap_exposure_factor": fit.sw, "fitted_borrowing_spread": sp,
        "fitted_swap_exposure_factor": sw, "fixed_swap_exposure_factor": fixed_sw,
        "swap_lower_bound": SW_BOUNDS[0], "swap_upper_bound": SW_BOUNDS[1],
        "daily_residual": float(res.mean()), "annualized_residual": float(res.mean() * TD),
        "residual_std_daily": float(res.std(ddof=1)), "rmse_daily": float(np.sqrt((res ** 2).mean())),
        "mae_daily": float(np.abs(res).mean()),
        "equation": "Financing cost = SW × (financing rate + signed spread)",
        "synthetic_ticker": synthetic_ticker(fit.under, Lc, sp, sw, fit.fr_code, fit.er, fit.ue, 3),
        "fitted_chart": [_ts(fit), fit.y.tolist(), (fit.y - res).tolist()], "residual_chart": [_ts(fit), res.tolist()],
        "scatter_x": fit.fr.tolist(), "scatter_y": y.tolist(),
        "scatter_dates": [d.strftime("%Y-%m-%d") for d in fit.dates],
        "line_x": lx.tolist(), "line_y": (sw * (lx + sp_signed)).tolist(),
        "notes": ["Spread and swap are fitted at the leverage the regression estimated." if fitted else
                  "Spread and swap are fitted at the leverage as entered.",
                  "The fitted terms calibrate the model; they are not the fund's published financing terms.", note],
    }


def summary_rows(fit: Fit, reg: dict, model: dict, stats: list[dict]) -> list[dict]:
    gap = stats[1]["end_val"] / stats[2]["end_val"] - 1
    return [
        {"label": "Synthetic ticker", "value": fit.synthetic},
        {"label": "Regression beta", "value": f"{reg['slope']:.4f}"},
        {"label": "Regression daily alpha", "value": f"{reg['intercept_daily']:.4f}%"},
        {"label": "Model daily slippage", "value": f"{model['daily_slippage']:.4f}%"},
        {"label": "Model annualized slippage", "value": f"{model['annualized_slippage']:.2f}%"},
        {"label": "Actual vs synthetic ending gap", "value": f"{gap * 100:.2f}%"},
        {"label": "Daily observations", "value": f"{reg['n_obs']:,}"},
    ]


@checked
def run(body: dict) -> dict:
    """Full response (deterministic: nothing is drawn)."""
    fit = Fit(body)
    bk = backtest(fit)
    reg, model = regression_fit(fit), model_fit(fit)
    names = [fit.letf, fit.under]
    return {
        "target_currency": "USD",
        "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": "USD", "converted": False}
                           for t in names],
        "effective_start_date": fit.index[0].strftime("%Y-%m-%d"),
        "effective_end_date": fit.index[-1].strftime("%Y-%m-%d"),
        "limiting_ticker": fit.limiting, "start_value": fit.start_value, "letf_ticker": fit.letf,
        "underlying_ticker": fit.under, "synthetic_ticker": fit.synthetic,
        "leverage": fit.L, "expense_ratio": fit.er, "underlying_expense_ratio": fit.ue,
        "financing_rate": fit.fr_code, "borrowing_spread": fit.sp, "swap_exposure_factor": fit.sw,
        "backtest": bk, "regression_fit": reg, "model_fit": model, "spread_swap_fit": spread_swap_fit(fit, reg),
        "summary_rows": summary_rows(fit, reg, model, bk["stats"]), "notes": NOTES + [
            f"Mean financing rate across the fitted dates: {model['average_financing_rate']:.2f}%."],
        "errors": [],
    }
