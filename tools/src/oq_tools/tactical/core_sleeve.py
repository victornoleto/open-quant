"""Core plus sleeve in one account: a buy-and-hold core of fixed weights and a tactical sleeve (daily weights or a
curve) with a target between the two sides, transfers when the share leaves a band, a monthly contribution to the side
below its target and one tax on the sum of both sides.

Ported from the legacy backtester (tactical-backtester, `tbt/portfolio.py`), as run by its core-plus-sleeve study
(`_run` and `risk_split`; the Monte Carlo of that study's report for `joint_bootstrap`). The share ledger is the `Book` of
`oq_tools.core.sim`, the one tax engine of the repository: the account runs two of them, one per side.

The day, in this order (session `i`, the sleeve orders as in `simulate(..., rebalance="on_change")`):
1. first session of a year: the tax of the last year, 15% (`tax_rate`) of the realized result of the two sides together
   (zero when the sum is a loss), is paid at that day's execution price. Each side pays the part proportional to its
   positive result, selling pro rata what its cash does not cover (as the simulator does);
2. the sleeve orders: a target change of more than `min_change` trades, at the close (`exec="close"`) or the next open
   (`"next_open"`, a missing or non-positive open falls back to the close);
3. session 0: the core is bought at the close, at its weights (normalized to add up to 1);
4. first session of a month and `contrib > 0`: the contribution enters at the close (`flows`). `contrib_mode="shortfall"`
   (what the legacy study ran) splits it by how far each bucket (the sleeve and each core ticker) is below its target
   value after the money comes in: the sleeve gets `contrib × short(sleeve) / Σ short`, the core the rest, shared among its
   tickers by their own shortfall. The report of that study says "the side furthest below target"; the code that made its
   numbers splits by shortfall, and so does this. `"fixed"`: `target` to the sleeve and the rest to the core at its weights.
   `"side"`: split between the two sides by their shortfall only, the core's part bought at the core's weights (it does
   not steer the core's own mix);
   Inside the sleeve the money buys the positions of the day in proportion, and what was idle stays in cash;
5. first session of a month and `core_band`: if some core weight is more than `core_band` away from its own, the core
   rebalances to its weights (it sells, so it realizes and pays tax);
6. between the sides, at the close, when `0 < target < 1`: `transfer="band"` moves the sleeve back to `target` when its
   share of the account is more than `band` away from it; `"annual"` does it on the first session of every year and
   `"monthly"` on the first session of every month;
   `"never"` leaves each side alone. The side that is over is sold pro rata (that realizes gain) and the other is bought
   in the proportion it already holds.

`AccountResult` has two runs, as the simulator: `gross` (no tax) and `net`. `liquidation_after_tax` is the value if both
sides were sold at the last close, net of the sale fees, of the tax of the last year and of the tax on the unrealized gain
of the sum. `AccountRun.unit` is the time-weighted curve (contributions are not returns) and `irr()` the yearly internal
rate of the investor's cash flows, liquidated at the end.

`sleeve` is a DataFrame of target weights inside the sleeve (rows adding up to at most 1, the rest idle cash), checked as
the simulator checks, or a Series: a curve (for instance the `equity` of a symphony run) that becomes one asset held in
full. Limit: the tax paid inside a curve is not seen, only the tax of the sales the account makes to transfer; pass the
curve after tax if that matters. A ticker may be in both sides; each side keeps its own average cost, where the Brazilian
rule has one per asset in the account, which only changes the year a gain is realized, not the total. A close missing for
a ticker the account holds raises `ValueError`.

`risk_split` is the contribution of the sleeve to the variance of the two-sided portfolio, and `joint_bootstrap` a Monte
Carlo that resamples the daily returns of both sides together (the correlation, drawdowns included), rebuilds the
account for each share with the contribution and the band, and compares every share with the core alone on the same paths.

Left out until a study needs them: the `annual_band` and `annual_tol` policies of the legacy module, `carry_loss` on the
account, `rebalance="threshold"` or `schedule` on the sleeve, tax on the transfers inside the Monte Carlo (it takes the
returns of each side already net, and charges nothing to rebalance), the summary statistics (the study aggregates the
frames), and a third bucket for the "joint" portfolio (it is a core of three tickers).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from oq_tools.core.backtest import TRADING_DAYS, xirr
from oq_tools.core.sim import EXECUTIONS, Book, _prepare
from oq_tools.validation.bootstrap import stationary_indices

TRANSFERS = ("never", "band", "annual", "monthly")
CONTRIBS = ("shortfall", "fixed", "side")


@dataclass
class AccountRun:
    equity: pd.Series            # value of the account at each close (both sides)
    core: pd.Series
    sleeve: pd.Series
    flows: pd.Series             # contribution of the day (it enters at the close), 0 elsewhere
    ledger: pd.DataFrame         # `core.sim.LEDGER` plus `book` ("core" or "sleeve"); transfers are orders too
    transfers: pd.DataFrame      # date, amount (> 0: sleeve → core), share (of the sleeve before the transfer)
    taxes: pd.DataFrame          # per year: realized_core, realized_sleeve, tax (on their sum), pending
    liquidation_after_tax: float
    initial: float

    @property
    def share(self) -> pd.Series:
        return self.sleeve / self.equity

    @property
    def unit(self) -> pd.Series:
        """Time-weighted curve starting at 1: a contribution is money in, not a return."""
        if not (self.flows != 0).any():
            return self.equity / self.equity.iloc[0]
        r = (self.equity - self.flows) / self.equity.shift(1) - 1
        r.iloc[0] = 0.0
        return (1 + r).cumprod()

    def irr(self) -> float:
        """Yearly internal rate (a fraction) of -initial, -contributions and the liquidation after tax."""
        paid = self.flows[self.flows != 0]
        dates = [self.equity.index[0], *paid.index, self.equity.index[-1]]
        flows = [-self.initial, *(-paid).tolist(), self.liquidation_after_tax]
        return xirr(dates, flows) / 100


@dataclass
class AccountResult:
    gross: AccountRun            # without the tax
    net: AccountRun              # with the tax (the same numbers as `gross` when tax_rate is 0)


def _value(book: Book, px: np.ndarray) -> float:
    return book.cash + float((book.sh * px).sum())


def _put_in(book: Book, day: int, amount: float, px: np.ndarray, weights: np.ndarray | None = None) -> None:
    """Puts `amount` into the book and buys with it at `px`: `weights` (summing to at most 1; what is left stays in cash)
    or, by default, the proportion the book holds now (cash included)."""
    if amount <= 0:
        return
    if weights is None:
        val = book.sh * px
        weights = val / (book.cash + val.sum())
    book.cash += amount
    for j in np.flatnonzero(weights > 1e-12):
        book.buy(day, j, amount * weights[j] / (1 + book.cost) / px[j], px[j])


def _take_out(book: Book, day: int, amount: float, px: np.ndarray) -> float:
    """Takes `amount` out of the book, cash and positions in the same fraction (the sales realize their gain). Returns
    what came out, net of the fees."""
    frac = amount / _value(book, px)
    out = book.cash * frac
    book.cash -= out
    for j in np.flatnonzero(book.sh > 0):
        before = book.cash
        book.sell(day, j, book.sh[j] * frac, px[j])
        out += book.cash - before
        book.cash = before
    return out


def _shortfall(core: Book, sleeve: Book, wc: np.ndarray, target: float, contrib: float, px: np.ndarray,
               by_side: bool = False):
    """The part of `contrib` for the sleeve, and the weights of the part for the core. `by_side` measures the core's
    shortfall as one bucket (its total against `1 - target`), not ticker by ticker."""
    cv = core.sh * px
    tot = _value(sleeve, px) + cv.sum() + contrib
    d_sleeve = max(0.0, target * tot - _value(sleeve, px))
    d_core = np.maximum(0.0, (1 - target) * (wc if not by_side else 1.0) * tot - (cv if not by_side else cv.sum()))
    to_sleeve = contrib * d_sleeve / (d_sleeve + d_core.sum())
    to_core = contrib - to_sleeve
    need = np.maximum(0.0, wc * (cv.sum() + to_core) - cv)
    return to_sleeve, to_core, need / need.sum() if to_core > 0 else need


def _account(W: np.ndarray, O: np.ndarray, C: np.ndarray, idx: pd.DatetimeIndex, tickers: list[str], wc: np.ndarray, *,
             target: float, transfer: str, band: float, contrib: float, contrib_mode: str, core_band: float | None,
             exec_mode: str, cost: float, min_change: float, tax_rate: float, initial: float) -> AccountRun:
    n = len(idx)
    years, months = idx.year.to_numpy(), idx.month.to_numpy()
    Cv0 = np.nan_to_num(pd.DataFrame(C).ffill().to_numpy()) if np.isnan(C).any() else C  # last valid close
    EX = np.where(np.isfinite(O) & (O > 0), O, C) if exec_mode == "next_open" else C
    EX0 = np.nan_to_num(EX)
    core, sleeve = Book(len(tickers), 0.0, cost, years), Book(len(tickers), initial * target, cost, years)
    flows, SV, CV = np.zeros(n), np.empty(n), np.empty(n)
    tax_rows: list[dict] = []
    transfers: list[dict] = []
    last = None                  # last sleeve target marked or traded
    pending = None               # sleeve target decided at the previous close (next_open)

    def mark(i) -> bool:
        nonlocal last
        if last is None or np.abs(W[i] - last).max() > min_change:
            last = W[i]
            return True
        return False

    for i in range(n):
        px = Cv0[i]
        new_year = i > 0 and years[i] != years[i - 1]
        new_month = i > 0 and months[i] != months[i - 1]
        if new_year and tax_rate > 0:
            y = int(years[i - 1])
            gc, gs = core.realized.get(y, 0.0), sleeve.realized.get(y, 0.0)
            tax = tax_rate * max(0.0, gc + gs)
            tax_rows.append({"year": y, "realized_core": gc, "realized_sleeve": gs, "tax": tax, "pending": False})
            if tax > 0:          # each side pays its share of the positive results
                part_sleeve = tax * max(gs, 0.0) / (max(gs, 0.0) + max(gc, 0.0))
                for book, part in ((core, tax - part_sleeve), (sleeve, part_sleeve)):
                    if part > 0:
                        book.raise_cash(i, part, EX0[i])
                        book.cash -= part
        if exec_mode == "next_open":
            tgt, do = pending if pending is not None else (None, False)
        else:
            tgt, do = W[i], mark(i)
        if do:
            sleeve.rebalance_to(i, tgt, EX[i], px)
        if exec_mode == "next_open":
            pending = (W[i], mark(i))
        if i == 0:
            _put_in(core, i, initial * (1 - target), px, wc)
        if new_month and contrib > 0:
            if contrib_mode == "shortfall":
                to_sleeve, to_core, core_weights = _shortfall(core, sleeve, wc, target, contrib, px)
            elif contrib_mode == "side":
                to_sleeve, to_core, _ = _shortfall(core, sleeve, wc, target, contrib, px, by_side=True)
                core_weights = wc
            else:
                to_sleeve, to_core, core_weights = contrib * target, contrib * (1 - target), wc
            _put_in(sleeve, i, to_sleeve, px)
            _put_in(core, i, to_core, px, core_weights)
            flows[i] = contrib
        if new_month and core_band is not None:
            cv = core.sh * px
            if cv.sum() > 0 and np.abs(cv / cv.sum() - wc).max() > core_band:
                core.rebalance_to(i, wc, px, px)
        if i > 0 and 0 < target < 1 and transfer != "never":
            sv, kv = _value(sleeve, px), _value(core, px)
            share = sv / (sv + kv)
            period = {"annual": new_year, "monthly": new_month}.get(transfer, False)
            fire = abs(share - target) > band if transfer == "band" else period and abs(share - target) > 1e-9
            if fire:
                x = sv - target * (sv + kv)
                if x > 0:
                    _put_in(core, i, _take_out(sleeve, i, x, px), px)
                else:
                    _put_in(sleeve, i, _take_out(core, i, -x, px), px)
                transfers.append({"date": idx[i], "amount": x, "share": share})
        SV[i], CV[i] = _value(sleeve, px), _value(core, px)

    cl = Cv0[-1]
    y = int(years[-1])
    final_gain = (core.realized.get(y, 0.0) + sleeve.realized.get(y, 0.0) + core.unrealized(cl)
                  + sleeve.unrealized(cl))
    liq = SV[-1] + CV[-1] - core.exit_fee(cl) - sleeve.exit_fee(cl) - tax_rate * max(0.0, final_gain)
    paid = {r["year"] for r in tax_rows}
    pending_rows = []
    for yr in sorted(set(years.tolist()) - paid):
        gc, gs = core.realized.get(yr, 0.0), sleeve.realized.get(yr, 0.0)
        pending_rows.append({"year": yr, "realized_core": gc, "realized_sleeve": gs,
                             "tax": tax_rate * max(0.0, gc + gs), "pending": True})
    taxes = pd.DataFrame(tax_rows + pending_rows, columns=["year", "realized_core", "realized_sleeve", "tax", "pending"])
    ledger = pd.concat([core.frame(idx, tickers).assign(book="core"), sleeve.frame(idx, tickers).assign(book="sleeve")])
    ledger = ledger.astype({"date": idx.dtype}).sort_values("date", kind="stable").reset_index(drop=True)
    return AccountRun(pd.Series(SV + CV, idx), pd.Series(CV, idx), pd.Series(SV, idx), pd.Series(flows, idx), ledger,
                      pd.DataFrame(transfers, columns=["date", "amount", "share"]),
                      taxes.sort_values("year").reset_index(drop=True), liq, initial)


def _check_prices(opens: pd.DataFrame, closes: pd.DataFrame, names: Sequence[str]) -> None:
    for t in names:
        if t not in opens.columns or t not in closes.columns:
            raise ValueError(f"{t} is not a column of both opens and closes: add its prices or drop it from the "
                             f"account")


def simulate_account(core: dict[str, float], sleeve: pd.DataFrame | pd.Series, opens: pd.DataFrame,
                     closes: pd.DataFrame, *, target: float, transfer: str = "band", band: float = 0.05,
                     contrib: float = 0.0, contrib_mode: str = "shortfall", core_band: float | None = None,
                     exec: str = "next_open", cost: float = 0.0, min_change: float = 0.05, tax_rate: float = 0.0,
                     initial: float = 10_000.0, start=None, end=None) -> AccountResult:
    """One account with `core` (ticker → weight, normalized to 1, bought on the first day) and a `sleeve` (target weights
    inside the sleeve, or a curve), `target` being the share of the sleeve. See the module docstring for the rules.
    `band` and `core_band` are in share points of the account and of the core (0.05 = 5 p.p.); `contrib` is the monthly
    amount; `cost` and `tax_rate` are fractions."""
    if not 0 <= target <= 1:
        raise ValueError(f"target must be in [0, 1]: got {target!r}")
    for name, value, allowed in (("transfer", transfer, TRANSFERS), ("contrib_mode", contrib_mode, CONTRIBS),
                                 ("exec", exec, EXECUTIONS)):
        if value not in allowed:
            raise ValueError(f"{name} must be one of {allowed}: got {value!r}")
    if transfer == "band" and band <= 0:
        raise ValueError(f"band must be > 0 with transfer='band': got {band!r}")
    if contrib < 0:
        raise ValueError(f"contrib must be >= 0: got {contrib!r}")
    if initial <= 0:
        raise ValueError(f"initial must be > 0: got {initial!r}")
    if core_band is not None and core_band <= 0:
        raise ValueError(f"core_band must be > 0 (or None to never rebalance the core): got {core_band!r}")
    if not core:
        raise ValueError("core is empty: give at least one ticker and its weight")
    if min(core.values()) <= 0:
        raise ValueError(f"core weights must be > 0: got {core!r}")
    if isinstance(sleeve, pd.Series):
        name = sleeve.name or "SLEEVE"
        if name in closes.columns or name in opens.columns:
            raise ValueError(f"the sleeve curve is named {name!r}, which is already a column of the prices: rename it")
        closes, opens = closes.copy(), opens.copy()
        closes[name] = opens[name] = sleeve.reindex(closes.index)
        sleeve = pd.DataFrame(1.0, closes.index, [name])
    sleeve_tickers = [c for c in sleeve.columns if c != "CASH" and (sleeve[c] != 0).any()]
    _check_prices(opens, closes, [*core, *sleeve_tickers])
    sleeve = sleeve.assign(**{t: 0.0 for t in core if t not in sleeve.columns})
    tickers, W, O, C, idx = _prepare(sleeve, opens, closes, start, end, keep=list(core))
    wc = np.array([core.get(t, 0.0) for t in tickers])
    wc = wc / wc.sum()
    held = W > 0
    held[:, [tickers.index(t) for t in core]] = True
    gaps = np.argwhere(np.isnan(C) & held)
    if len(gaps):
        row, j = gaps[0]
        first = closes[tickers[j]].first_valid_index()
        hint = f"start on or after {first:%Y-%m-%d}" if first is not None else "it has no close at all"
        raise ValueError(f"{tickers[j]} has no close on {idx[row]:%Y-%m-%d}; {hint}")
    kw = dict(target=target, transfer=transfer, band=band, contrib=contrib, contrib_mode=contrib_mode,
              core_band=core_band, exec_mode=exec, cost=cost, min_change=min_change, initial=initial)
    args = (W, O, C, idx, tickers, wc)
    gross = _account(*args, tax_rate=0.0, **kw)
    return AccountResult(gross, _account(*args, tax_rate=tax_rate, **kw) if tax_rate else gross)


def risk_split(core: pd.Series, sleeve: pd.Series, share: float) -> dict:
    """What the sleeve adds to the risk of `(1 - share) core + share sleeve` at fixed weights, over the days both have:
    correlation (all days, the core's down days, its worst 5%), beta of the sleeve on the core, the sleeve's share of the
    variance (NaN when there is none) and the annual volatility."""
    j = pd.concat([core, sleeve], axis=1, keys=["c", "s"]).dropna()
    cov = j.cov().to_numpy()
    w = np.array([1 - share, share])
    var = float(w @ cov @ w)
    down, worst = j[j.c < 0], j[j.c <= j.c.quantile(0.05)]
    return {"corr": float(j.c.corr(j.s)), "corr_down": float(down.c.corr(down.s)),
            "corr_worst5": float(worst.c.corr(worst.s)),
            "beta": float(cov[0, 1] / cov[0, 0]) if cov[0, 0] > 0 else np.nan,
            "risk_share": float(w[1] * (cov @ w)[1] / var) if var > 0 else np.nan,
            "vol": float(np.sqrt(var * TRADING_DAYS))}


def joint_bootstrap(core: pd.Series, sleeve: pd.Series, *, shares: Sequence[float] = (0.0, 0.1, 0.2, 0.3),
                    years: int = 10, paths: int = 2000, block: float = 20, band: float | None = 0.05,
                    initial: float = 10_000.0, contrib: float = 0.0, every: int = 21, shift: float = 0.0,
                    seed: int = 0) -> pd.DataFrame:
    """Monte Carlo of the account: the daily returns of `core` and `sleeve` (rows they have in common) resampled together
    in stationary blocks of mean length `block`, `years` of sessions per path, the same paths for every share. The
    returns are already net of each side's tax, and the transfers pay none. `shift` is a daily return taken from the
    sleeve (a scenario). Every `every` sessions `contrib` goes to the side below its share (all to the core at share 0, all
    to the sleeve at 1); `band` (None = never) sends the sleeve back to its share when it is further than that away.
    One row per share and path: `final` value, `max_dd` of the time-weighted curve, `beats_core` (`final` above the same
    path with share 0, which is always computed) and `sleeve_final`, the sleeve's share at the end."""
    if min(shares) < 0 or max(shares) > 1:
        raise ValueError(f"shares must be in [0, 1]: got {tuple(shares)!r}")
    for name, value in (("years", years), ("paths", paths), ("every", every), ("block", block)):
        if value < 1:
            raise ValueError(f"{name} must be >= 1: got {value!r}")
    if band is not None and band <= 0:
        raise ValueError(f"band must be > 0 (or None for no band): got {band!r}")
    R = pd.concat([core, sleeve], axis=1).dropna().to_numpy()
    if len(R) < 2:
        raise ValueError(f"the bootstrap needs at least 2 common days of both returns: got {len(R)}")
    rng = np.random.default_rng(seed)
    L = years * TRADING_DAYS
    ix = np.stack([stationary_indices(len(R), L, block, rng) for _ in range(paths)])
    GC, GS = 1 + R[ix, 0], 1 + R[ix, 1] - shift

    def run(f: float):
        c, s = np.full(paths, initial * (1 - f)), np.full(paths, initial * f)
        unit, peak, mdd = np.ones(paths), np.ones(paths), np.zeros(paths)
        for t in range(L):
            prev = c + s
            c, s = c * GC[:, t], s * GS[:, t]
            unit *= (c + s) / prev
            peak = np.maximum(peak, unit)
            mdd = np.minimum(mdd, unit / peak - 1)
            if contrib > 0 and t % every == every - 1:
                if f <= 0:
                    c = c + contrib
                elif f >= 1:
                    s = s + contrib
                else:
                    tot = c + s + contrib
                    ds, dc = np.maximum(0.0, f * tot - s), np.maximum(0.0, (1 - f) * tot - c)
                    a = contrib * ds / (ds + dc)
                    s, c = s + a, c + contrib - a
            if band is not None and 0 < f < 1:
                tot = c + s
                x = np.where(np.abs(s / tot - f) > band, s - f * tot, 0.0)
                s, c = s - x, c + x
        return c + s, mdd, s / (c + s)

    base = run(0.0)[0]
    frames = []
    for f in shares:
        final, mdd, share = run(f)
        frames.append(pd.DataFrame({"share": f, "path": np.arange(paths), "final": final, "max_dd": mdd,
                                    "beats_core": final > base, "sleeve_final": share}))
    return pd.concat(frames, ignore_index=True)
