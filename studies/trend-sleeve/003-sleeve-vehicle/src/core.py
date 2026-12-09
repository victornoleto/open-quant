"""Study trend-sleeve/003: the rules that compare the vehicle of the 3x in the 20% slice (SMA200 +-2% on SPY -> vehicle, IEF while off): UPRO, a modelled micro E-mini future (MES: 3x SPY with a funding
spread over the T-bill, a collateral drag and a roll cost) and SPY LEAPS calls (on the real chain of the store, and on Black-Scholes with the VIX as a flat volatility).

Study return-stacking/004's code (the signal, the position, the target weights of a slice, the portfolio curve), portfolio/000's (the portfolio) and trend-sleeve/001's (the difference curve of the gates) are loaded from their
files, never copied and never edited; study trend-sleeve/002's paired difference and bootstrap likewise. The ideas are ported from the legacy `tat-futures-vehicle` and `tat-leaps-vehicle`, adapted,
not imported. Everything takes plain arrays, series or frames, so the tests run on synthetic data.
"""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from functools import cache, lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import norm

from oq_tools.core import sim

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
MES_CONFIGS = {"FUT3-040-d": (0.0040, "d"), "FUT3-100-d": (0.0100, "d"), "FUT3-040-m": (0.0040, "m"), "FUT3-100-m": (0.0100, "m")}
LEAPS_CONFIGS = {"LEAPS-d70-3x": (0.70, 3.0, 0.95), "LEAPS-d60-3x": (0.60, 3.0, 0.95), "LEAPS-d80-max": (0.80, 3.0, 0.90), "LEAPS-d80-2x": (0.80, 2.0, 0.95)}
OPEN_DTE, MIN_DTE, MAX_DTE, ROLL_DTE, BAND = 730, 525, 839, 365, 0.5
DELTA_RANGE = (0.35, 0.99)
MULT = 100.0


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_018():
    """Study trend-sleeve/002's core (`p_beats`, `log_diff_monthly`, `delta_annual`, `levels`), under another module name; it also loads studies return-stacking/004, portfolio/000 and trend-sleeve/001's code."""
    return _load("core_018", STUDIES / "trend-sleeve/002-sleeve-exit-asset" / "src" / "core.py")


def load_017():
    return load_018().load_017()


def load_015():
    return load_018().load_015()


def load_013():
    return load_018().load_013()


def load_run_013():
    return load_018().load_run_013()


def load_run_015():
    return load_018().load_run_015()


# ---- the modelled micro future ---------------------------------------------------------------------------------

def _third_friday(year: int, month: int) -> pd.Timestamp:
    first = pd.Timestamp(year=year, month=month, day=1)
    return first + pd.Timedelta(days=(4 - first.weekday()) % 7 + 14)


def roll_dates(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The quarterly roll sessions inside `index`: the last session on or before 8 calendar days before the third Friday of March, June, September and December."""
    out = []
    for year in range(index[0].year, index[-1].year + 1):
        for month in (3, 6, 9, 12):
            limit = _third_friday(year, month) - pd.Timedelta(days=8)
            pos = index.searchsorted(limit, side="right") - 1
            if 0 <= pos and limit <= index[-1]:
                out.append(index[pos])
    return pd.DatetimeIndex(sorted(set(out)))


def fut_fund(idx_r: pd.Series, cash_r: pd.Series, *, L: float = 3.0, spread: float, drag: float = 0.0015, roll_bp: float = 1e-4, rebalance: str = "d",
             rolls=()) -> pd.Series:
    """Daily return of the modelled future fund: the collateral earns the T-bill less `drag` a year and the exposure `e` times the index's excess over the T-bill less the `spread` a year,
    r = (cash - drag/252) + e (idx - cash - spread/252), and a roll costs `roll_bp` of the notional (e x roll_bp of the equity) on each date of `rolls`. `d` keeps e = L every day; `m` puts
    the exposure back at L on the last session of each month and lets the notional follow the index in between (e = notional / equity)."""
    if rebalance not in ("d", "m"):
        raise ValueError(f"rebalance must be 'd' or 'm': got {rebalance!r}")
    if not idx_r.index.equals(cash_r.index):
        raise ValueError("the index and the cash returns must share the same sessions")
    idx, cash = idx_r.to_numpy(float), cash_r.to_numpy(float)
    roll = np.isin(idx_r.index, pd.DatetimeIndex(rolls))
    month_end = np.r_[idx_r.index.to_period("M")[1:] != idx_r.index.to_period("M")[:-1], True]
    out = np.zeros(len(idx))
    e, value, notional = L, 1.0, L
    for i in range(1, len(idx)):
        r = (cash[i] - drag / TRADING_DAYS) + e * (idx[i] - cash[i] - spread / TRADING_DAYS) - (e * roll_bp if roll[i] else 0.0)
        out[i] = r
        value *= 1.0 + r
        notional *= 1.0 + idx[i]
        e = L if rebalance == "d" or month_end[i] else notional / value
        if month_end[i]:
            notional = L * value
    return pd.Series(out, idx_r.index)


def carry_cost(fund_r: pd.Series, idx_r: pd.Series, cash_r: pd.Series, L: float = 3.0) -> pd.Series:
    """Per calendar year, the mean daily gap of the replica L x index - (L - 1) x cash to the fund's return, times 252: what it costs a year to carry L times the index (positive = the
    fund earns less than the replica)."""
    gap = ((L * idx_r - (L - 1.0) * cash_r) - fund_r).dropna()
    return gap.groupby(gap.index.year).mean() * TRADING_DAYS


# ---- Black-Scholes -----------------------------------------------------------------------------------------------

def _d1(S, K, T, r, q, sigma):
    return (np.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))


def bs_call(S, K, T, r, q, sigma):
    """Black-Scholes price of a European call with a dividend yield `q`."""
    d1 = _d1(S, K, T, r, q, sigma)
    return S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d1 - sigma * np.sqrt(T))


def bs_delta(S, K, T, r, q, sigma):
    return np.exp(-q * T) * norm.cdf(_d1(S, K, T, r, q, sigma))


def strike_for_delta(S, T, r, q, sigma, delta):
    """The strike whose call has the delta `delta`."""
    d1 = norm.ppf(delta * np.exp(q * T))
    return S * np.exp(-d1 * sigma * np.sqrt(T) + (r - q + 0.5 * sigma**2) * T)


def dividend_yield(total: pd.Series, price: pd.Series, n: int = TRADING_DAYS) -> pd.Series:
    """The yearly dividend yield of the last `n` sessions: the log of the total return over the price return."""
    carry = np.log(total / price)
    return carry - carry.shift(n)


# ---- the option chains --------------------------------------------------------------------------------------------

class RealChain:
    """Calls of one underlying, one row per quote date, expiry and strike (`quote_date`, `expiry`, `strike`, `bid`, `ask`, `mid`, `delta`, `underlying_last`)."""

    def __init__(self, df: pd.DataFrame):
        need = {"quote_date", "expiry", "strike", "bid", "ask", "mid", "delta", "underlying_last"}
        if not need <= set(df.columns):
            raise ValueError(f"the chain is missing the columns {sorted(need - set(df.columns))}")
        df = df.copy()
        df["quote_date"], df["expiry"] = pd.to_datetime(df["quote_date"]), pd.to_datetime(df["expiry"])
        self._by_date = {d: g for d, g in df.groupby("quote_date", sort=True)}
        self.dates = pd.DatetimeIndex(sorted(self._by_date))

    def spot(self, date) -> float | None:
        g = self._by_date.get(pd.Timestamp(date))
        return None if g is None else float(g["underlying_last"].median())

    @lru_cache(maxsize=4)  # noqa: B019 - the chain lives as long as the run
    def _quotes(self, date: pd.Timestamp) -> dict:
        g = self._by_date.get(date)
        if g is None:
            return {}
        return {(e, k): (m, b, a, d) for e, k, m, b, a, d in zip(g["expiry"], g["strike"], g["mid"], g["bid"], g["ask"], g["delta"], strict=True)}

    def quote(self, date, expiry, strike) -> dict | None:
        row = self._quotes(pd.Timestamp(date)).get((pd.Timestamp(expiry), float(strike)))
        if row is None or not row[0] > 0:
            return None
        return {"mid": float(row[0]), "bid": float(row[1]), "ask": float(row[2]), "delta": float(row[3])}

    def pick(self, date, delta: float, *, open_dte: int = OPEN_DTE, lo: int = MIN_DTE, hi: int = MAX_DTE):
        """(expiry, strike) of the call to open: among the calls with an ask, a delta in DELTA_RANGE and DTE in [lo, hi], the expiry closest to `open_dte`, then the strike with the delta
        closest to `delta`. None when there is none."""
        date = pd.Timestamp(date)
        g = self._by_date.get(date)
        if g is None:
            return None
        dte = (g["expiry"] - date).dt.days
        ok = g[(dte >= lo) & (dte <= hi) & (g["ask"] > 0) & (g["mid"] > 0) & g["delta"].between(*DELTA_RANGE)]
        if ok.empty:
            return None
        gap = ((ok["expiry"] - date).dt.days - open_dte).abs()
        ok = ok[gap == gap.min()]
        best = ok.iloc[(ok["delta"] - delta).abs().argmin()]
        return best["expiry"], float(best["strike"])


class BSChain:
    """The same interface priced by Black-Scholes: `spot`, `vix` (percent, a flat volatility for every strike and maturity), `r` and `q` (yearly, per date) and a relative half-spread."""

    def __init__(self, spot: pd.Series, vix: pd.Series, r: pd.Series, q: pd.Series, half_spread: float):
        self._s, self._v, self._r, self._q = spot, vix, r, q
        self.half_spread = float(half_spread)
        self.dates = spot.index

    def spot(self, date) -> float | None:
        v = self._s.get(pd.Timestamp(date))
        return None if v is None or not np.isfinite(v) else float(v)

    def _inputs(self, date):
        d = pd.Timestamp(date)
        return self._s[d], self._r[d], self._q[d], self._v[d] / 100.0

    def quote(self, date, expiry, strike) -> dict | None:
        T = (pd.Timestamp(expiry) - pd.Timestamp(date)).days / 365.0
        if T <= 0:
            return None
        S, r, q, sig = self._inputs(date)
        mid = float(bs_call(S, strike, T, r, q, sig))
        if not mid > 0:
            return None
        h = self.half_spread
        return {"mid": mid, "bid": mid * (1 - h), "ask": mid * (1 + h), "delta": float(bs_delta(S, strike, T, r, q, sig))}

    def pick(self, date, delta: float, *, open_dte: int = OPEN_DTE, lo: int = MIN_DTE, hi: int = MAX_DTE):
        expiry = pd.Timestamp(date) + pd.Timedelta(days=open_dte)
        S, r, q, sig = self._inputs(date)
        return expiry, float(strike_for_delta(S, open_dte / 365.0, r, q, sig, delta))


def pricing_error(chain: BSChain, rows: pd.DataFrame) -> dict:
    """The Black-Scholes mid against the real mid on the contracts the real chain chose (`rows`: date, expiry, strike, mid): the median and the median absolute relative error (BS - mid) / mid."""
    err = []
    for d, e, k, m in zip(rows["date"], rows["expiry"], rows["strike"], rows["mid"], strict=True):
        q = chain.quote(d, e, k)
        if q is not None:
            err.append((q["mid"] - m) / m)
    if not err:
        raise ValueError("no contract could be priced: check that the Black-Scholes inputs cover the dates of the real contracts")
    return {"n": len(err), "median": float(np.median(err)), "median_abs": float(np.median(np.abs(err)))}


# ---- the LEAPS fund -----------------------------------------------------------------------------------------------

@dataclass
class LeapsRun:
    ret: pd.Series              # daily return of the fund with the cost of entering moved to the next session (the engine's column)
    raw: pd.Series              # daily return of the simulator's equity (the cost of entering on the day of the fill)
    equity: pd.Series
    exposure: pd.Series         # delta leverage at the close (0 with no position)
    npos: pd.Series             # 1 while a call is held at the close
    entry_cost: pd.Series       # absolute cost (spread and commission) of each entry, on its day
    trades: pd.DataFrame
    cap_hits: int
    sizings: int
    half_spreads: list          # relative half-spread (ask - bid) / 2 / mid of each contract bought


def leaps_fund(want: pd.Series, chain, cash_r: pd.Series, *, delta: float, L: float, pcap: float, fill: float = 0.25, fee: float = 0.65, equity0: float = 100_000.0,
               open_dte: int = OPEN_DTE, roll_dte: int = ROLL_DTE, band: float = BAND, check_dates=None) -> LeapsRun:
    """Runs the LEAPS policy day by day. `want` (0/1 per session) is the state the engine holds at that close (the state of the session before): 1 buys calls with the target `delta`, DTE
    near `open_dte`, quantity L x E / (delta x S x 100) (fractional) cut so that the premium at the ask is at most `pcap` x E (E = the equity); 0 sells everything. A call is rolled at
    DTE <= `roll_dte`; on each date of `check_dates` (default: the first session of each month) a leverage outside L +- `band` goes back to L, under the cap. Fills at mid + `fill` of the
    half-spread (buy) or mid - `fill` (sell), plus `fee` dollars a contract; the mark is the mid, the last one on a day without a quote; cash earns `cash_r`. A call that expires is
    settled at its intrinsic value."""
    idx = want.index
    if not idx.equals(cash_r.index):
        raise ValueError("`want` and `cash_r` must share the same sessions")
    cr, w = cash_r.fillna(0.0).to_numpy(float), want.to_numpy(float) > 0.5
    if check_dates is None:
        check_dates = pd.Series(idx, idx).groupby(idx.to_period("M")).min()
    checks = set(pd.DatetimeIndex(check_dates))
    cash, pos, last_mid, last_spot = equity0, None, 0.0, None
    eq, expo, npos, entry = np.zeros(len(idx)), np.zeros(len(idx)), np.zeros(len(idx), dtype=int), np.zeros(len(idx))
    trades, cap_hits, sizings, halves = [], 0, 0, []

    def mark(date):
        """The quote of the held call; the last mid stays when there is none."""
        nonlocal last_mid
        q = chain.quote(date, pos["expiry"], pos["strike"])
        if q is not None:
            last_mid = q["mid"]
        return q

    def trade(date, q, qty, kind):
        price = q["mid"] + fill * (q["ask"] - q["mid"]) if qty > 0 else max(q["mid"] - fill * (q["mid"] - q["bid"]), 0.0)
        cost = abs(qty) * MULT * abs(price - q["mid"]) + fee * abs(qty)
        trades.append({"date": date, "kind": kind, "expiry": pos["expiry"], "strike": pos["strike"], "qty": qty, "price": price, "mid": q["mid"], "delta": q["delta"], "cost": cost})
        return -qty * MULT * price - fee * abs(qty), cost

    def sell_all(date):
        nonlocal cash, pos
        q = mark(date) or {"mid": last_mid, "bid": last_mid, "ask": last_mid, "delta": 0.0}
        flow, cost = trade(date, q, -pos["qty"], "sell")
        cash += flow
        pos = None
        return cost

    def size(E, q, spot, budget):
        nonlocal cap_hits, sizings
        sizings += 1
        qty = L * E / (q["delta"] * spot * MULT)
        cap = max(budget, 0.0) / (q["ask"] * MULT)
        if qty > cap:
            cap_hits += 1
            qty = cap
        return qty

    def open_new(date, spot, E):
        nonlocal cash, pos, last_mid
        pick = chain.pick(date, delta, open_dte=open_dte)
        q = None if pick is None else chain.quote(date, *pick)
        if q is None or not q["delta"] > 0:
            return 0.0
        qty = size(E, q, spot, pcap * E)
        if qty <= 0:
            return 0.0
        pos = {"expiry": pick[0], "strike": pick[1], "qty": qty}
        last_mid = q["mid"]
        flow, cost = trade(date, q, qty, "buy")
        cash += flow
        halves.append((q["ask"] - q["bid"]) / 2.0 / q["mid"])
        return cost

    for i, date in enumerate(idx):
        if i > 0:
            cash *= 1.0 + cr[i]
        spot = chain.spot(date)
        spot = last_spot if spot is None else spot
        last_spot = spot
        entered = 0.0
        if pos is not None and pos["expiry"] <= date:
            cash += pos["qty"] * MULT * max((spot or 0.0) - pos["strike"], 0.0)
            trades.append({"date": date, "kind": "settle", "expiry": pos["expiry"], "strike": pos["strike"], "qty": -pos["qty"], "price": max((spot or 0.0) - pos["strike"], 0.0),
                           "mid": np.nan, "delta": np.nan, "cost": 0.0})
            pos = None
        q = None if pos is None else mark(date)
        equity = cash + (0.0 if pos is None else pos["qty"] * MULT * last_mid)
        if not w[i]:
            if pos is not None:
                sell_all(date)
        elif spot is not None:
            if pos is None:
                entered = open_new(date, spot, equity)
            elif (pos["expiry"] - date).days <= roll_dte:
                sell_all(date)
                entered = -open_new(date, spot, cash)  # a roll, not an entry: the sign marks it
            elif date in checks and q is not None and q["delta"] > 0:
                cur = pos["qty"] * q["delta"] * spot * MULT / equity
                if abs(cur - L) > band:
                    target = size(equity, q, spot, pcap * equity)
                    if target > pos["qty"]:
                        target = min(target, pos["qty"] + max(pcap * equity - pos["qty"] * MULT * q["mid"], 0.0) / (q["ask"] * MULT))
                    change = target - pos["qty"]
                    if abs(change) > 1e-12:
                        flow, _ = trade(date, q, change, "adjust")
                        cash += flow
                        pos["qty"] = target
        q = None if pos is None else mark(date)
        value = 0.0 if pos is None else pos["qty"] * MULT * last_mid
        eq[i] = cash + value
        npos[i] = int(pos is not None)
        if pos is not None and q is not None and spot is not None:
            expo[i] = pos["qty"] * q["delta"] * spot * MULT / eq[i]
        if entered > 0 and npos[i] and (i == 0 or npos[i - 1] == 0):
            entry[i] = entered
    prev = np.r_[equity0, eq[:-1]]
    raw = eq / prev - 1.0
    ret = raw.copy()
    for i in np.nonzero(entry > 0)[0]:  # the engine does not carry the day it buys: the cost moves to the next return, the product of the returns stays
        if i + 1 < len(ret):
            ret[i] = (eq[i] + entry[i]) / prev[i] - 1.0
            ret[i + 1] = (1.0 + raw[i + 1]) * eq[i] / (eq[i] + entry[i]) - 1.0
    return LeapsRun(pd.Series(ret, idx), pd.Series(raw, idx), pd.Series(eq, idx), pd.Series(expo, idx), pd.Series(npos, idx), pd.Series(entry, idx),
                    pd.DataFrame(trades, columns=["date", "kind", "expiry", "strike", "qty", "price", "mid", "delta", "cost"]), cap_hits, sizings, halves)


# ---- the curves ---------------------------------------------------------------------------------------------------

@dataclass
class Curves:
    gross: pd.Series            # equity before tax
    net: pd.Series              # equity after the tax paid so far (the convention of studies return-stacking/004 to trend-sleeve/002: the final sale deferred)
    liquidation: float          # the value if everything were sold at the last close, tax on the unrealised gain paid
    realized: pd.DataFrame      # the simulator's tax table of the net run

    @property
    def after_tax(self) -> pd.Series:
        """The net curve with its last point replaced by the liquidation value: the measure of this study."""
        out = self.net.copy()
        out.iloc[-1] = self.liquidation
        return out


def curve(weights: pd.DataFrame, funds: pd.DataFrame, cost: float, *, tax: float = 0.0, mtm=(), freq: str = "M") -> Curves:
    """Study return-stacking/004's `portfolio_curve` with the tax option `mtm` (tickers taxed marked to market) and with the three curves the study reads (see `Curves`)."""
    c13 = load_013()
    cols = [c for c in weights.columns if (weights[c] != 0).any()]
    px = funds[cols]
    schedule = c13.load_003().period_ends(px.index, freq)
    res = sim.simulate(weights[cols], px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, tax_rate=tax, initial=c13.INITIAL, mtm=[c for c in mtm if c in cols])
    net = res.net if tax else res.gross
    return Curves(res.gross.equity, net.equity, float(net.liquidation_after_tax), net.taxes)


# ---- the capital and the contracts --------------------------------------------------------------------------------

def capital_table(notional: float, sizes, *, slice_weight: float = 0.20, L: float = 3.0, band: float = 0.05) -> list[dict]:
    """Whole contracts of a future with `notional` dollars each that make a slice of `slice_weight` of each portfolio size L times levered: the exact and the whole number of contracts,
    the leverage the whole number gives and whether it is within L +- `band` (relative)."""
    rows = []
    for size in sizes:
        target = slice_weight * size
        exact = L * target / notional
        n = max(int(round(exact)), 0)
        lev = n * notional / target
        rows.append({"size": float(size), "slice": target, "contracts_exact": exact, "contracts": n, "leverage": lev, "within": bool(abs(lev / L - 1.0) <= band + 1e-12)})
    return rows


def min_size_within(rows: list[dict]) -> float | None:
    """The smallest size from which this one and every larger size of the table are within the band (None when even the largest is not)."""
    rows = sorted(rows, key=lambda r: r["size"])
    best = None
    for r in reversed(rows):
        if not r["within"]:
            break
        best = r["size"]
    return best


def leaps_contract_table(premium: float, delta: float, spot: float, sizes, *, slice_weight: float = 0.20, L: float = 3.0) -> list[dict]:
    """Whole calls (100 shares) for the slice of each portfolio size: the exact and the whole number, the delta leverage and the premium as a share of the slice."""
    rows = []
    for size in sizes:
        target = slice_weight * size
        exact = L * target / (delta * spot * MULT)
        n = max(int(round(exact)), 0)
        rows.append({"size": float(size), "slice": target, "contracts_exact": exact, "contracts": n, "leverage": n * delta * spot * MULT / target, "premium_frac": n * premium * MULT / target})
    return rows


# ---- the decisions ------------------------------------------------------------------------------------------------

def decide_mes(row: dict, rule: dict) -> dict:
    """The futures rule: `row` holds `p_real_f`, `p_main` (P(CAGR above UPRO's) of the primary, after tax) and `stress_delta` (the CAGR gap of the stressed spread on REAL_F). Each clause is
    reported; the futures are recommended only if all hold."""
    clauses = {"p_real_f": row["p_real_f"] >= rule["p_min"], "p_main": row["p_main"] >= rule["p_min"], "stress": row["stress_delta"] > rule["stress_delta_min"]}
    return {"recommend": bool(all(clauses.values())), "clauses": {k: bool(v) for k, v in clauses.items()}, "failed": [k for k, v in clauses.items() if not v]}


def decide_leaps(row: dict, rule: dict) -> dict:
    """The LEAPS rule (non-inferiority): `row` holds `delta_cagr` and `delta_mdd` (the LEAPS drawdown less UPRO's: negative = deeper), both after tax in P on the real chain."""
    clauses = {"cagr": row["delta_cagr"] >= rule["delta_cagr_min"], "drawdown": row["delta_mdd"] >= rule["delta_mdd_min"]}
    return {"recommend": bool(all(clauses.values())), "clauses": {k: bool(v) for k, v in clauses.items()}, "failed": [k for k, v in clauses.items() if not v]}


def median_year(cost: pd.Series, first: int, last: int) -> float:
    """The median over the calendar years `first` to `last` of a yearly cost series."""
    x = cost.loc[first:last]
    if x.empty:
        raise ValueError(f"the cost series has no year between {first} and {last}")
    return float(x.median())


def month_firsts(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The first session of each calendar month in `index`."""
    return pd.DatetimeIndex(pd.Series(index, index).groupby(index.to_period("M")).min())

