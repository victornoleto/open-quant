"""Rules of study portfolio/004: when should a return-stacked sleeve enter a 30-year accumulation plan?

The matrix is monthly (daily total returns of the store composed by calendar month), the plan is a 30-year window with a constant REAL contribution, and every
variant is a path of 360 monthly weights that ends in the same terminal mix. One engine, `accumulate`, runs every window of one variant at once; the rest is the
matrix, the weight paths, the summaries and the verdicts of H1 to H10 from the measured numbers (so the tests can recompute them from the written results).

Everything takes plain frames and arrays, so the tests run on synthetic data. Reading the store happens in `run.py`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from numpy.lib.stride_tricks import sliding_window_view

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS = META["bars"]
HORIZON = META["windows"]["length_months"]
LAST10 = 120
SPREAD = META["costs"]["base"]["financing_spread_pct_a_year"] / 100 / 12   # the stack's financing drag, a month
COST = META["costs"]["base"]["turnover_bps_per_side"] / 1e4
DECAY = 0.02 / 12
CUT = pd.Timestamp("1988-01-01")                                           # before it the managed-futures leg is the momentum splice
STACKS = ("RSST", "RSBT", "RSIT")
TAGS = {"": "MF_HC", "RAW": "MF_RAW", "DECAY": "MF_DECAY", "BLEND": "MF_BLEND_HC"}


# ---- the matrix --------------------------------------------------------------------------------------------

def monthly(daily: pd.DataFrame) -> pd.DataFrame:
    """Daily simple returns composed by calendar month (a missing day counts as no return; an all-empty month stays empty)."""
    return (1.0 + daily).resample("ME").prod(min_count=1) - 1.0


def d1_monthly(daily: pd.DataFrame) -> pd.DataFrame:
    """The month's return as an investor who acts one session late earns it: from the close of the month's first session to the close of the next
    month's first session. Each daily return takes the month of the PREVIOUS session; the first session has no previous one and is dropped."""
    label = daily.index.to_series().shift(1)
    body = daily.loc[label.notna()]
    grouped = (1.0 + body).groupby(label.dropna().dt.to_period("M").to_numpy()).prod(min_count=1) - 1.0
    grouped.index = grouped.index.to_timestamp() + pd.offsets.MonthEnd(0)
    return grouped


def last_complete_month(index: pd.DatetimeIndex) -> pd.Timestamp:
    """The month before the month of the last date: a month is complete only when the series has a session after it."""
    return (index.max().to_period("M") - 1).to_timestamp() + pd.offsets.MonthEnd(0)


def kmlm_spliced(mom: pd.Series, rf: pd.Series, kmlm: pd.Series, calendar: pd.DatetimeIndex, *, start: str = "1970-01-02",
                 cutoff: str = "1987-12-31") -> pd.Series:
    """Daily managed-futures proxy: (UMD + RF) / 100 from `start` to `cutoff` (Ken French quotes percent), the KMLM returns after `cutoff`, on `calendar`.
    A day the Ken French calendar lacks stays empty; the cutoff day is the proxy's, never counted twice."""
    proxy = ((mom + rf) / 100.0).dropna().loc[start:cutoff]
    post = kmlm.dropna()
    post = post.loc[post.index > pd.Timestamp(cutoff)]
    out = pd.concat([proxy, post]).sort_index()
    return out[~out.index.duplicated(keep="last")].reindex(calendar).rename("MF_RAW")


def haircut(mf: pd.Series, cash: pd.Series, *, cut: str | pd.Timestamp = CUT, k: float = 0.5) -> pd.Series:
    """Before `cut` the leg is cash + k x (leg - cash): the splice overstates a managed-futures Sharpe about threefold."""
    out = mf.copy()
    pre = out.index < pd.Timestamp(cut)
    out[pre] = cash[pre] + k * (mf[pre] - cash[pre])
    return out


def stack(equity: pd.Series, leg: pd.Series, cash: pd.Series, drag: float) -> pd.Series:
    """One dollar of `equity` plus one dollar of `leg`, the extra dollar financed at cash plus the spread."""
    return equity + leg - (cash + drag)


def components(daily: pd.DataFrame, *, d1: bool = False) -> pd.DataFrame:
    """Monthly legs from daily returns with the columns SPY, IEF, ZROZ, GLD, CASHX, VT, VXUS, UPRO, MF_RAW (the splice) and MF_BLEND_RAW (0.7 DBMF + 0.3
    KMLM from the first DBMF return, the splice before it)."""
    need = ["SPY", "IEF", "ZROZ", "GLD", "CASHX", "VT", "VXUS", "UPRO", "MF_RAW", "DBMF", "KMLM"]
    missing = [c for c in need if c not in daily.columns]
    if missing:
        raise ValueError(f"daily returns lack {missing}; the matrix needs {need}")
    d = daily.copy()
    d["MF_BLEND_RAW"] = np.where(d["DBMF"].notna() & d["KMLM"].notna(), 0.7 * d["DBMF"] + 0.3 * d["KMLM"], d["MF_RAW"])
    m = (d1_monthly if d1 else monthly)(d[[c for c in d.columns if c not in ("DBMF", "KMLM")]])
    m["low_fidelity"] = m.index < CUT
    return m


def matrix(comp: pd.DataFrame, *, spread: float = SPREAD) -> pd.DataFrame:
    """Every column a variant can hold, from the components: the equity cores, cash, ZROZ, UPRO and the stacks of four managed-futures flavours
    (haircut, raw, decayed, the fund's blend). `spread` is the monthly financing drag of a stack."""
    cash = comp["CASHX"]
    legs = {"MF_HC": haircut(comp["MF_RAW"], cash), "MF_RAW": comp["MF_RAW"]}
    legs["MF_DECAY"] = legs["MF_HC"] - DECAY
    legs["MF_BLEND_HC"] = haircut(comp["MF_BLEND_RAW"], cash)
    out = comp[["SPY", "ZROZ", "CASHX", "VT", "UPRO"]].copy()
    out["MF_HC"] = legs["MF_HC"]
    out["RSSB_US"] = stack(comp["SPY"], comp["IEF"], cash, spread)
    for tag, leg in TAGS.items():
        sfx = f"_{tag}" if tag else ""
        out[f"RSST{sfx}"] = stack(comp["SPY"], legs[leg], cash, spread)
        out[f"RSBT{sfx}"] = stack(comp["IEF"], legs[leg], cash, spread)
        out[f"RSIT{sfx}"] = stack(comp["VXUS"], legs[leg], cash, spread)
    return out


# ---- the weight paths --------------------------------------------------------------------------------------

def ramp(start: int, end: int, start_mix: dict, target: dict, *, months: int = HORIZON) -> tuple[np.ndarray, list[str]]:
    """Weights by month: `start_mix` before `start`, linear to `target` by `end`, `target` after. Returns (months x assets, asset names)."""
    keys = sorted(set(start_mix) | set(target))
    for name, mix in (("start", start_mix), ("target", target)):
        if abs(sum(mix.values()) - 1.0) > 1e-9:
            raise ValueError(f"the {name} mix {mix} sums to {sum(mix.values()):.4f}, not 1")
    a = np.array([start_mix.get(k, 0.0) for k in keys])
    b = np.array([target.get(k, 0.0) for k in keys])
    w = np.empty((months, len(keys)))
    for t in range(months):
        if t < start:
            w[t] = a
        elif t >= end:
            w[t] = b
        else:
            w[t] = a + (t - start) / (end - start) * (b - a)
    return w, keys


CALENDARS = {"late": (144, 312), "mid": (84, 312), "early": (0, 168), "flat": (0, 0), "never": (HORIZON, HORIZON + 1)}
# name: (calendar, start mix, terminal mix, managed-futures tag or scope)
SPECS = {
    "never_stack": ("never", "core", "terminal", ""), "late_yr13": ("late", "core", "terminal", ""), "mid_yr7": ("mid", "core", "terminal", ""),
    "early_yr1": ("early", "core", "terminal", ""), "flat_terminal": ("flat", "core", "terminal", ""), "rssb_flat": ("flat", "core", "rssb", ""),
    "partial_yr1": ("late", "partial", "terminal", ""),
    "flat_terminal_rawMF": ("flat", "core", "terminal", "RAW"),
    "early_yr1_decayMF": ("early", "core", "terminal", "DECAY"), "late_yr13_decayMF": ("late", "core", "terminal", "DECAY"),
    "partial_yr1_decayMF": ("late", "partial", "terminal", "DECAY"),
    "never_stack_global": ("never", "core", "terminal", "GLOBAL"), "early_yr1_global": ("early", "core", "terminal", "GLOBAL"),
    "late_yr13_global": ("late", "core", "terminal", "GLOBAL"), "partial_yr1_global": ("late", "partial", "terminal", "GLOBAL"),
    "flat_terminal_global": ("flat", "core", "terminal", "GLOBAL"),
    "early_yr1_mfblend": ("early", "core", "terminal", "BLEND"), "late_yr13_mfblend": ("late", "core", "terminal", "BLEND"),
    "partial_yr1_mfblend": ("late", "partial", "terminal", "BLEND"), "flat_terminal_mfblend": ("flat", "core", "terminal", "BLEND"),
}


def tagged(mix: dict, tag: str) -> dict:
    """The mix with its stack funds on the managed-futures flavour `tag` (RSST becomes RSST_DECAY, and so on)."""
    return {(f"{k}_{tag}" if tag and k in STACKS else k): v for k, v in mix.items()}


def mixes(meta: dict = META) -> dict[str, dict]:
    v = meta["variants"]
    return {"terminal": v["terminal"], "partial": v["partial_mix"], "rssb": v["rssb_mix"], "core": {"SPY": 1.0},
            "terminal_global": v["terminal_global"], "partial_global": v["partial_mix_global"], "core_global": {"VT": 1.0}}


def variants(meta: dict = META) -> dict[str, tuple[np.ndarray, list[str]]]:
    """name -> (weights by month, asset columns) for every timing variant and sensitivity of the registration."""
    m = mixes(meta)
    out = {}
    for name, (cal, start, term, tag) in SPECS.items():
        scope = "_global" if tag == "GLOBAL" else ""
        mf = "" if tag == "GLOBAL" else tag
        out[name] = ramp(*CALENDARS[cal], tagged(m[start + scope], mf), tagged(m[term + scope], mf))
    return out


def fixed_mixes(meta: dict = META) -> dict[str, dict]:
    """The fixed books of the relative lens and the fixed mixes the gates and PBO read."""
    m = mixes(meta)
    books = {k: dict(v) for k, v in meta["relative_lens"]["books"].items()}
    books["flat_terminal"] = dict(m["terminal"])
    books["flat_terminal_rawMF"] = tagged(m["terminal"], "RAW")
    books["rssb_flat"] = dict(m["rssb"])
    books["flat_terminal_global"] = dict(m["terminal_global"])
    books["flat_terminal_mfblend"] = tagged(m["terminal"], "BLEND")
    return books


# ---- the engine --------------------------------------------------------------------------------------------

def windows_of(frame: pd.DataFrame, months: int = HORIZON) -> np.ndarray:
    """(windows, months, columns): every window that starts on a row and fits, from a complete frame."""
    if frame.isna().any().any():
        col = frame.columns[frame.isna().any().to_numpy()][0]
        day = frame.index[frame[col].isna().to_numpy()][0]
        raise ValueError(f"column {col} is empty on {day:%Y-%m-%d}: cut the matrix to the months every series has before running windows")
    if len(frame) < months:
        raise ValueError(f"{len(frame)} months do not cover one window of {months}")
    return np.ascontiguousarray(sliding_window_view(frame.to_numpy(float), months, axis=0).transpose(0, 2, 1))


def deflators(cpi: pd.Series, index: pd.DatetimeIndex, months: int = HORIZON) -> np.ndarray:
    """(windows, months): CPI of each month over the CPI of the window's first month."""
    level = cpi.reindex(index)
    if level.isna().any():
        raise ValueError(f"CPI is missing for {level.index[level.isna().to_numpy()][0]:%Y-%m}: fetch it with `oq-data sync fred` or cut the matrix")
    win = sliding_window_view(level.to_numpy(float), months)
    return win / win[:, :1]


def accumulate(r: np.ndarray, w: np.ndarray, defl: np.ndarray, *, real: bool = True, cost: float = 0.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """One plan per window, all windows at once. `r` is (windows, months, assets), `w` (months, assets) the target weights, `defl` (windows, months).

    At the start of month t the contribution enters (real mode: the nominal `defl[t]`, one unit of the window's first month; legacy mode: one nominal unit),
    the whole balance is put at the target weights paying `cost` on the traded value (the contribution included), and it earns the month's return. Returns the
    terminal real multiple (real wealth over `months` units), the maximum drawdown of the real wealth with its contributions, and the same over the last 120 months."""
    n, months, k = r.shape
    if w.shape != (months, k) or defl.shape != (n, months):
        raise ValueError(f"shapes disagree: returns {r.shape}, weights {w.shape}, deflators {defl.shape}")
    if not np.allclose(w.sum(axis=1), 1.0):
        raise ValueError("the weights of every month must sum to 1")
    hold, wealth = np.zeros((n, k)), np.empty((n, months))
    for t in range(months):
        bal = hold.sum(axis=1) + (defl[:, t] if real else 1.0)
        target = bal[:, None] * w[t]
        if cost:
            target = target * (1.0 - cost * np.abs(target - hold).sum(axis=1) / bal)[:, None]
        hold = target * (1.0 + r[:, t, :])
        wealth[:, t] = hold.sum(axis=1) / defl[:, t]
    dd = wealth / np.maximum.accumulate(wealth, axis=1) - 1.0
    return wealth[:, -1] / months, dd.min(axis=1), dd[:, months - LAST10:].min(axis=1)


def rolling(mat: pd.DataFrame, cpi: pd.Series, specs: dict[str, tuple[np.ndarray, list[str]]], *, real: bool = True, cost: float = 0.0) -> pd.DataFrame:
    """One row per window start: the window's end, `low_fidelity` (it starts before 1988-01) and `<variant>__mult`, `__mdd`, `__mdd10` for each variant."""
    defl = deflators(cpi, mat.index)
    n = len(defl)
    out = pd.DataFrame({"start": mat.index[:n], "end": mat.index[HORIZON - 1:]})
    out["low_fidelity"] = out["start"] < CUT
    for name, (w, keys) in specs.items():
        mult, mdd, mdd10 = accumulate(windows_of(mat[keys]), w, defl, real=real, cost=cost)
        out[f"{name}__mult"], out[f"{name}__mdd"], out[f"{name}__mdd10"] = mult, mdd, mdd10
    return out


def book_returns(mat: pd.DataFrame, mix: dict, *, cost: float = 0.0) -> pd.Series:
    """Monthly return of a fixed book rebalanced to `mix` every month, net of `cost` on the traded value (the weights drift with the month's returns)."""
    cols = list(mix)
    w = np.array([mix[c] for c in cols])
    if abs(w.sum() - 1.0) > 1e-9:
        raise ValueError(f"the mix {mix} sums to {w.sum():.4f}, not 1")
    r = mat[cols].to_numpy(float)
    gross = r @ w
    drift = w * (1.0 + r) / (1.0 + gross)[:, None]
    turn = np.zeros(len(r))            # the first month builds the book: the same entry cost for every book, left out
    turn[1:] = np.abs(w - drift[:-1]).sum(axis=1)
    return pd.Series(gross - cost * turn, index=mat.index)


# ---- the summaries -----------------------------------------------------------------------------------------

def summarize_variants(df: pd.DataFrame, names: list[str], base: str = "never_stack") -> dict:
    out = {}
    for name in names:
        mult = df[f"{name}__mult"]
        out[name] = {"p5": float(mult.quantile(0.05)), "median": float(mult.median()), "p95": float(mult.quantile(0.95)), "worst": float(mult.min()),
                     "median_mdd": float(df[f"{name}__mdd"].median()), "worst_mdd": float(df[f"{name}__mdd"].min()),
                     "median_mdd10": float(df[f"{name}__mdd10"].median()), "worst_mdd10": float(df[f"{name}__mdd10"].min()),
                     "p_beats_never_stack": float((mult > df[f"{base}__mult"]).mean())}
    return out


def head_to_head(df: pd.DataFrame, a: str, b: str) -> dict:
    """`a` against `b` over the rows of `df`: the share of windows `a` ends above, the median and p5 of the multiple gap, the median gap of the
    last-10-year drawdown in points."""
    if df.empty:
        return {"windows": 0}
    gap = df[f"{a}__mult"] - df[f"{b}__mult"]
    return {"windows": int(len(df)), "p_a_wins": float((gap > 0).mean()), "median_gap": float(gap.median()), "p5_gap": float(gap.quantile(0.05)),
            "median_mdd10_gap_pp": float((df[f"{a}__mdd10"] - df[f"{b}__mdd10"]).median() * 100)}


def cuts(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """The registered cuts of the windows by start date."""
    out = {"base": df, "from_1988": df[df["start"] >= CUT]}
    for label, (a, b) in {"1970s": ("1970-01-01", "1979-12-31"), "1980_87": ("1980-01-01", "1987-12-31"), "1988_96": ("1988-01-01", "1996-12-31")}.items():
        out[label] = df[(df["start"] >= a) & (df["start"] <= b)]
    return out


def relative_stats(port: np.ndarray, bench: np.ndarray) -> dict:
    """The curve of the book over the benchmark (fixed weights, monthly, no contribution): terminal ratio, share of months above 1, the worst relative
    drawdown, the longest run of months below the benchmark, and the absolute drawdowns of both."""
    ratio = np.cumprod(1 + port) / np.cumprod(1 + bench)
    under = ratio < 1.0
    longest = run = 0
    for u in under:
        run = run + 1 if u else 0
        longest = max(longest, run)
    return {"terminal_ratio": float(ratio[-1]), "time_above": float((~under).mean()),
            "relative_mdd": float((ratio / np.maximum.accumulate(ratio) - 1.0).min()), "longest_under_months": int(longest),
            "port_mdd": _mdd(port), "bench_mdd": _mdd(bench)}


def _mdd(r: np.ndarray) -> float:
    eq = np.concatenate([[1.0], np.cumprod(1 + r)])          # the implicit 1.0 start: a first-month crash has a peak to fall from
    return float((eq / np.maximum.accumulate(eq) - 1.0).min())


def lens_table(books: dict[str, np.ndarray], bench: np.ndarray, years: int) -> dict:
    """Per book: the statistics of every window of `years` years, summarised (hit rate, geometric terminal, minimum, worst relative drawdown, worst run
    below the benchmark, mean absolute drawdown of the book and of the benchmark)."""
    n = years * 12
    out = {}
    for name, port in books.items():
        rows = pd.DataFrame([relative_stats(port[s:s + n], bench[s:s + n]) for s in range(len(bench) - n + 1)])
        if rows.empty:
            raise ValueError(f"{len(bench)} months do not cover a window of {years} years")
        out[name] = {"n": int(len(rows)), "hit_rate": float((rows["terminal_ratio"] > 1).mean()),
                     "geo_terminal": float(np.exp(np.log(rows["terminal_ratio"]).mean())), "min_terminal": float(rows["terminal_ratio"].min()),
                     "worst_rel_mdd": float(rows["relative_mdd"].min()), "worst_under_months": int(rows["longest_under_months"].max()),
                     "mean_port_mdd": float(rows["port_mdd"].mean()), "mean_bench_mdd": float(rows["bench_mdd"].mean())}
    return out


# ---- part A: the numbers of the articles that the store can check -------------------------------------------

def excess_a_year(r: pd.Series, cash: pd.Series, start: str) -> float:
    """Monthly compounded excess of `r` over `cash` from the month of `start`, in percent a year."""
    s = (r - cash).loc[start:].dropna()
    if s.empty:
        raise ValueError(f"no month from {start} in the series")
    return float(((1 + s).prod() ** (12 / len(s)) - 1) * 100)


def corr36(spy: pd.Series, ief: pd.Series) -> dict:
    c = spy.rolling(36).corr(ief).dropna()
    since = c.loc["2022-01-01":]
    return {"mean_1970_1999": float(c.loc[:"1999-12-31"].mean()), "mean_2000_2020": float(c.loc["2000-01-01":"2020-12-31"].mean()),
            "mean_2022_now": float(since.mean()), "last": float(c.iloc[-1]), "share_positive_since_2022": float((since > 0).mean())}


def crisis(spy: pd.Series, ief: pd.Series, mf: pd.Series, episodes: dict[str, tuple[str, str]]) -> dict:
    """Return (percent) of equity, bonds and the managed-futures sleeve over each episode, and the sleeve per unit of equity loss."""
    out = {}
    for name, (a, b) in episodes.items():
        seg = pd.concat({"spy": spy, "ief": ief, "mf": mf}, axis=1).loc[a:b]
        if seg.empty or seg.isna().any().any():
            continue
        ret = {k: float((1 + seg[k]).prod() - 1) * 100 for k in seg}
        out[name] = ret | {"mf_per_unit_equity_loss": ret["mf"] / abs(ret["spy"]) if ret["spy"] < 0 else None}
    return out


def carry_stats(carry: pd.Series, months: pd.DatetimeIndex, *, target_vol: float = 0.10) -> dict:
    """The carry composite scaled so that its whole history has `target_vol` annual volatility (the legacy's scalar), then its annual return and
    volatility over the months in `months` that it covers."""
    scaled = carry * (target_vol / (carry.std(ddof=0) * np.sqrt(12.0)))
    scaled.index = scaled.index.to_period("M").to_timestamp() + pd.offsets.MonthEnd(0)
    c = scaled.reindex(months).dropna()
    if c.empty:
        raise ValueError("the carry series shares no month with the matrix")
    return {"ann_return": float((1 + c).prod() ** (12 / len(c)) - 1), "ann_vol": float(c.std() * np.sqrt(12.0)),
            "first": c.index[0].strftime("%Y-%m-%d"), "last": c.index[-1].strftime("%Y-%m-%d"), "months": int(len(c))}


# ---- the verdicts ------------------------------------------------------------------------------------------

def verdicts(s: dict, bars: dict = BARS) -> dict[str, dict]:
    """H1 to H10 from the measured numbers `s` (the summary's `h2h`, `variants`, `lens`, `part_a` and `gates`) and the registered bars."""
    h2h, var, lens, a, gates = s["h2h"], s["variants"], s["lens"], s["part_a"], s["gates"]
    out = {}

    def put(h: str, value: dict, ok: bool) -> None:
        out[h] = {"value": value, "bar": bars[h.lower()], "pass": bool(ok)}

    b, e = bars["h1"], h2h["early_late"]["base"]
    put("H1", {"p_early_wins": e["p_a_wins"], "median_gap": e["median_gap"]}, e["p_a_wins"] >= b["p_early_wins_min"] and e["median_gap"] >= b["median_gap_min"])
    e88 = h2h["early_late"]["from_1988"]
    put("H2", {"p_early_wins": e88["p_a_wins"]}, e88["p_a_wins"] >= bars["h2"]["p_early_wins_min"])
    d, d88 = h2h["early_late_decay"]["base"], h2h["early_late_decay"]["from_1988"]
    put("H3", {"p_base": d["p_a_wins"], "p_from_1988": d88["p_a_wins"]},
        d["p_a_wins"] >= bars["h3"]["p_early_wins_decay_min"] and d88["p_a_wins"] > bars["h3"]["p_early_wins_decay_1988_gt"])
    put("H4", {"p5_gap": e88["p5_gap"], "median_mdd10_gap_pp": e88["median_mdd10_gap_pp"]},
        e88["p5_gap"] <= bars["h4"]["p5_gap_max"] and abs(e88["median_mdd10_gap_pp"]) <= bars["h4"]["median_mdd10_gap_abs_max_pp"])
    p, pd_ = h2h["partial_late"]["base"], h2h["partial_late_decay"]["base"]
    put("H5", {"p_base": p["p_a_wins"], "p_decay": pd_["p_a_wins"]},
        p["p_a_wins"] >= bars["h5"]["p_partial_wins_min"] and pd_["p_a_wins"] >= bars["h5"]["p_partial_wins_decay_min"])
    ratio = p["median_gap"] / e["median_gap"] if e["median_gap"] > 0 else None
    put("H6", {"median_gap_ratio": ratio}, ratio is not None and ratio >= bars["h6"]["median_gap_ratio_min"])
    r, n = var["rssb_flat"], var["never_stack"]
    put("H7", {"median": r["median"], "median_never_stack": n["median"], "p_beats_never_stack": r["p_beats_never_stack"]},
        r["median"] < n["median"] and r["p_beats_never_stack"] <= bars["h7"]["p_beats_never_stack_max"])
    st, bt = lens["1970+"]["30"]["accum_rsst15"], lens["1970+"]["30"]["accum_rsbt15"]
    put("H8", {"hit_rsst15": st["hit_rate"], "under_months_rsst15": st["worst_under_months"], "under_months_rsbt15": bt["worst_under_months"]},
        st["hit_rate"] >= bars["h8"]["p_above_spy_min"] and st["worst_under_months"] < bt["worst_under_months"])
    lo, hi = bars["h9"]["gold_excess_1975_range_pct"]
    gold, c = a["gold_excess_pct_a_year"]["1975+"], a["corr36"]
    put("H9", {"gold_1975": gold, "corr_mean_2022": c["mean_2022_now"], "corr_share_positive": c["share_positive_since_2022"]},
        lo <= gold <= hi and c["mean_2022_now"] > bars["h9"]["corr36_since_2022_mean_min"] and c["share_positive_since_2022"] >= bars["h9"]["corr36_positive_share_min"])
    passed = {k: gates[k]["required_passed"] for k in bars["h10"]["series"]}
    put("H10", {"required_passed": passed}, all(v <= bars["h10"]["required_gates_max_passed"] for v in passed.values()))
    return out
