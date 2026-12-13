"""Share-based simulator: a strategy's daily target weights traded as shares, at the close or at the next open, with
costs and the Brazilian capital-gains tax.

Ported from the legacy backtester (tactical-backtester, `tbt/sim.py`).

Execution:
- the target W[t] is decided at the close of t, with data up to t;
- `exec="close"` trades at that close (a market-on-close order); `exec="next_open"` trades at the open of t+1 (manual
  trading). A missing or non-positive open falls back to that day's close;
- `rebalance="on_change"` trades only when some target weight moves more than `min_change` away from the last target
  traded or marked; `"threshold"` also trades when some held weight drifts more than `threshold` from the target (a
  symphony's corridor), and that trade becomes the new reference. `schedule` (dates) forces a trade on those days,
  even with an unchanged target;
- `cost`: fraction of the traded value, paid on every order; orders are sized so that the fees fit in the portfolio;
- fractional shares; what the target leaves out stays in cash, earning nothing;
- a missing close values the position at the last valid price. An order on a day without a price leaves that position
  as it is: the order is dropped, not retried (with `"threshold"` the band trades it later).

Tax (Law 14,754/2023, as the investor applies it):
- average cost per ticker; fees go into the cost and come out of the sale;
- the realized result is summed per calendar year; tax = tax_rate × max(0, result), paid on the first session of the
  next year, when the orders execute. Without enough cash, holdings are sold pro rata (that sale counts in the new
  year);
- a loss does not carry forward, unless `carry_loss`;
- `mtm` (tickers): derivatives realise their gain every year. At the last close of each calendar year, before the
  tax is computed, each held `mtm` ticker adds shares × (close − average cost) to that year's result and its
  average cost becomes that close. No order and no fee: only the tax changes, not the position. Without `mtm`
  a gain is realised only on a sale;
- `liquidation_after_tax`: the value if everything were sold at the last close, net of the sale fee, of the tax still
  due for the last year and of the tax on the unrealized gain. Compare strategies by it: the `net` curve only deducts
  the tax already paid.

Negative weights and weights adding up to more than 1 raise `ValueError`: no short selling and no margin. Left out
until a study needs them: interest on cash and per-ticker costs.

Options, all off by default (with none of them the numbers are those of the plain simulator):
- `fx` (BRL per USD, one value per session; `oq_tools.core.market.load_ptax()` is the PTAX sell rate, constant at 1.0
  before the Real of 1994-07-01): the tax is computed in reais, as Law 14,754 asks. The average cost and the result
  of every sale, mark or unrealized gain are in BRL (cost and proceeds converted at the rate of the order day; a mark
  at the last close of the year converts at that day's rate), so a flat price with a rising exchange rate pays tax.
  The tax in BRL is converted back to USD at the rate of the payment day. Columns: `taxes.realized` and `ledger.pnl`
  are in BRL, `taxes.tax` is always the USD that left the account; do not add them up. Law 14,754 carries a loss
  forward (art. 9 §2): pass `fx=ptax, carry_loss=True`; `carry_loss` stays independent and off by default;
- `commission` (`{"per_share", "min", "max_pct"}`, all optional; `IBKR_FIXED` and `IBKR_TIERED` are the IBKR Pro US
  presets): per order, `min(max(per_share × shares, min), max_pct × order value)`, USD, added to `cost` in the order's
  fee and in the average cost, and summed in `SimRun.commissions`. A buy never spends more than the cash. The
  liquidation value does not charge the commission of the final sale;
- `whole_shares`: orders in whole shares of `closes` and `opens` (the target is floored; sells go first and a buy never
  passes the cash), the rest stays in cash. With adjusted prices the share is not the broker's share: for real shares
  pass raw `opens`/`closes` and the raw `dividends`;
- `dividends` (dates × tickers, USD per share on the ex-date, raw prices) and `dividend_tax` (fraction withheld):
  credited to cash at the start of the session, net of the withholding, over the shares held then, in both runs.
  `SimRun.dividends` and `dividends_withheld` are the gross and the withheld. Limit: the dividend is not part of the
  year's result (the 30% US withholding exceeds the 15% of Law 14,754, so no extra Brazilian tax is modelled); upgrade:
  count it in the result with a foreign-tax credit;
- `contributions` (dates, account currency): cash added on top of `initial`, e.g. a monthly deposit. A date without a
  session joins the next one (several add up); one after the last session raises. The cash arrives at the start of its
  session and forces a rebalance like `schedule` does (at that close, or at the next open with `exec="next_open"`), so
  it is bought at the average cost of that order, in reais with `fx`, and taxed with the rest. With `whole_shares` the
  cash piles up until a share fits. `SimRun.contributions` is the flow per session (zero outside);
- `contribution_mode="shortfall"` (default `"rebalance"`, the behaviour above): a deposit does not force a rebalance. At
  that session's execution price its cash buys toward the active target, each ticker by how far it is below its target
  value after the money comes in (`gap × min(1, cash / Σ gap)`), what is left by the target weights, with the fees inside
  the deposit and no sale. The `threshold` band is then checked as usual. A session that trades anyway (target change,
  `schedule`, first purchase) rebalances instead, and with `next_open` a deposit on the first session waits for the
  first order.

`Book` is the share ledger of one account (shares, average cost, cash, realized result per year); `_run` drives one, and
`oq_tools.tactical.core_sleeve` runs two of them in a single account.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

EXECUTIONS = ("close", "next_open")
REBALANCES = ("on_change", "threshold")
CONTRIBUTION_MODES = ("rebalance", "shortfall")
COMMISSION_KEYS = {"per_share", "min", "max_pct"}
# IBKR Pro US stocks/ETFs, as in the legacy backtester; check the broker's page before citing.
IBKR_FIXED = {"per_share": 0.005, "min": 1.00, "max_pct": 0.01}
IBKR_TIERED = {"per_share": 0.0035, "min": 0.35, "max_pct": 0.01}
LEDGER = ["date", "ticker", "side", "qty", "price", "value", "fee", "pnl"]


@dataclass
class SimRun:
    equity: pd.Series            # value at each close
    weights: pd.DataFrame        # weight held of each ticker at each close, plus CASH
    ledger: pd.DataFrame         # one row per order; `pnl` is the realized result of a sale (BRL with `fx`)
    taxes: pd.DataFrame          # per year: realized, tax, pending (the tax of that year was not paid yet); with `fx`
                                 # `realized` is in BRL and `tax` in USD
    liquidation_after_tax: float
    trade_days: int              # sessions with at least one order
    commissions: float = 0.0     # per-order commission paid (already in the ledger's `fee`)
    dividends: float = 0.0       # gross cash dividends received
    dividends_withheld: float = 0.0  # what the withholding took out of them
    contributions: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))  # cash added per session, 0 outside


@dataclass
class SimResult:
    gross: SimRun                # without the tax (its `taxes` show the realized result and no tax)
    net: SimRun                  # with the tax (the same run when tax_rate is 0)


class Book:
    """Shares, average cost, cash and the realized result per calendar year of one account, with the ledger of orders.
    `years[day]` is the calendar year of session `day`; every order is booked on a session. With `fx` (BRL per USD per
    session) the average cost and the realized result are in BRL; `commission` and `whole` are described in the module
    docstring."""

    def __init__(self, k: int, cash: float, cost: float, years: np.ndarray, *, fx: np.ndarray | None = None,
                 commission: dict | None = None, whole: bool = False):
        self.sh = np.zeros(k)
        self.avg = np.zeros(k)       # average cost per share (BRL with `fx`)
        self.cash = cash
        self.cost = cost
        self.years = years
        self.fx = fx
        self.commission = commission
        self.whole = whole
        self.commissions = 0.0
        self.realized: dict[int, float] = {}
        self.ledger: list[tuple] = []

    def rate(self, day: int) -> float:
        """BRL per USD of session `day` (1.0 without `fx`)."""
        return 1.0 if self.fx is None else float(self.fx[day])

    def order_fee(self, qty: float, px: float) -> float:
        """Commission of one order of `qty` shares at `px`."""
        c = self.commission
        if c is None:
            return 0.0
        return min(max(c.get("per_share", 0.0) * qty, c.get("min", 0.0)), c.get("max_pct", 1.0) * qty * px)

    def sell(self, day: int, j: int, qty: float, px: float) -> None:
        cm = self.order_fee(qty, px)
        fee = qty * px * self.cost + cm
        self.commissions += cm
        if self.fx is None:
            pnl = qty * (px - self.avg[j]) - fee
        else:
            pnl = (qty * px - fee) * self.fx[day] - qty * self.avg[j]
        self.cash += qty * px - fee
        self.sh[j] -= qty
        if self.sh[j] < 1e-12:
            self.sh[j] = 0.0
            self.avg[j] = 0.0
        y = int(self.years[day])
        self.realized[y] = self.realized.get(y, 0.0) + pnl
        self.ledger.append((day, j, "SELL", qty, px, qty * px, fee, pnl))

    def buy(self, day: int, j: int, qty: float, px: float) -> None:
        cm = self.order_fee(qty, px)
        fee = qty * px * self.cost + cm
        self.commissions += cm
        if self.fx is None:
            self.avg[j] = (self.avg[j] * self.sh[j] + qty * px + fee) / (self.sh[j] + qty)
        else:
            self.avg[j] = (self.avg[j] * self.sh[j] + (qty * px + fee) * self.fx[day]) / (self.sh[j] + qty)
        self.sh[j] += qty
        self.cash -= qty * px + fee
        self.ledger.append((day, j, "BUY", qty, px, qty * px, fee, np.nan))

    def rebalance_to(self, day: int, tgt: np.ndarray, px: np.ndarray, mark: np.ndarray) -> bool:
        """Trades to the weights `tgt` at the prices `px` (`mark` values a position that has no price). Returns whether
        any order was placed."""
        cost = self.cost
        px_ok = np.isfinite(px) & (px > 0)
        all_ok = bool(px_ok.all())
        val = self.sh * (px if all_ok else np.where(px_ok, px, mark))
        eq = self.cash + val.sum()
        tv = tgt * eq
        if not all_ok:           # no price to trade at: that position stays as it is
            tv = np.where(px_ok, tv, val)
        fees = np.abs(tv - val).sum() * cost
        if self.commission:
            fees += sum(self.order_fee(abs(tv[j] - val[j]) / px[j], px[j]) for j in np.where(np.abs(tv - val) > 1e-8)[0])
        tv = tgt * (eq - fees)   # leaves room for the fees
        if not all_ok:
            tv = np.where(px_ok, tv, val)
        if self.whole:
            return self._trade_whole(day, tv, px, px_ok)
        delta = tv - val
        traded = False
        for j in np.where(delta < -1e-8)[0]:
            self.sell(day, j, min(self.sh[j], -delta[j] / px[j]), px[j])
            traded = True
        for j in np.where(delta > 1e-8)[0]:
            q = delta[j] / px[j]
            if self.commission:  # a buy never spends more than the cash
                unit, cm = px[j] * (1 + cost), self.order_fee(q, px[j])
                if q * unit + cm > self.cash:
                    q = max(self.cash - cm, 0.0) / unit
                if q * px[j] < 1e-8:
                    continue
            self.buy(day, j, q, px[j])
            traded = True
        return traded

    def buy_shortfall(self, day: int, tgt: np.ndarray, px: np.ndarray, mark: np.ndarray, budget: float) -> bool:
        """Spends at most `budget` of the cash buying what is below the weights `tgt`, the rest of it by `tgt`; never
        sells (`contribution_mode="shortfall"`). Returns whether any order was placed."""
        px_ok = np.isfinite(px) & (px > 0)
        val = self.sh * np.where(px_ok, px, mark)
        budget = min(budget, self.cash)
        gap = np.maximum(tgt * (self.cash + val.sum()) - val, 0.0)
        fill = gap * min(1.0, budget / gap.sum()) if gap.sum() > 0 else gap
        alloc = fill + (budget - fill.sum()) * tgt
        traded = False
        for j in np.where((alloc > 1e-8) & px_ok)[0]:
            unit = px[j] * (1 + self.cost)
            q = alloc[j] / unit
            cm = self.order_fee(q, px[j])
            if cm:
                q = max(alloc[j] - cm, 0.0) / unit
            if self.whole:
                q = np.floor(q + 1e-9)
            if q * px[j] < 1e-8:
                continue
            self.buy(day, j, q, px[j])
            traded = True
        return traded

    def _trade_whole(self, day: int, tv: np.ndarray, px: np.ndarray, px_ok: np.ndarray) -> bool:
        """Trades to the target values `tv` in whole shares: sells first, then buys without passing the cash."""
        delta = np.where(px_ok, np.floor(tv / np.where(px_ok, px, 1.0) + 1e-9), self.sh) - self.sh
        traded = False
        for j in np.where(delta < -1e-9)[0]:
            self.sell(day, j, min(self.sh[j], -delta[j]), px[j])
            traded = True
        for j in np.where(delta > 1e-9)[0]:
            q, unit = delta[j], px[j] * (1 + self.cost)
            cm = self.order_fee(q, px[j])
            if q * unit + cm > self.cash + 1e-9:
                q = np.floor(max(self.cash - cm, 0.0) / unit + 1e-9)
            if q > 0:
                self.buy(day, j, q, px[j])
                traded = True
        return traded

    def raise_cash(self, day: int, amount: float, px: np.ndarray) -> None:
        """If the cash does not cover `amount`, sells pro rata what is missing, plus the fee of that sale."""
        if self.cash < amount:
            val = self.sh * px
            need = (amount - self.cash) / (1 - self.cost)
            if self.commission:
                need += self.commission.get("min", 0.0) * int((val > 0).sum())
            for j in np.where(val > 0)[0]:
                q = need * val[j] / val.sum() / px[j]
                self.sell(day, j, min(self.sh[j], np.ceil(q - 1e-9) if self.whole else q), px[j])

    def unrealized(self, close: np.ndarray) -> float:
        """Gain if everything were sold at `close`, net of the sale fee (BRL at the last session's rate with `fx`)."""
        if self.fx is None:
            return float((self.sh * (close * (1 - self.cost) - self.avg)).sum())
        return float((self.sh * close * (1 - self.cost)).sum() * self.fx[-1] - (self.sh * self.avg).sum())

    def exit_fee(self, close: np.ndarray) -> float:
        return float((self.sh * close).sum() * self.cost)

    def frame(self, dates: pd.DatetimeIndex, tickers: list[str]) -> pd.DataFrame:
        """The orders as a DataFrame with the `LEDGER` columns (empty and typed when there is none)."""
        if self.ledger:
            led = pd.DataFrame(self.ledger, columns=LEDGER)
            led["date"] = dates[led["date"].to_numpy()]
            led["ticker"] = np.asarray(tickers, dtype=object)[led["ticker"].to_numpy()]
            return led
        return pd.DataFrame({c: pd.Series(dtype="datetime64[ns]" if c == "date" else object if c in ("ticker", "side")
                                          else float) for c in LEDGER})


def _run(W: np.ndarray, O: np.ndarray, C: np.ndarray, dates: pd.DatetimeIndex, tickers: list[str], *, exec_mode: str,
         cost: float, rebalance: str, threshold: float, tax_rate: float, initial: float, min_change: float,
         carry_loss: bool, schedule: np.ndarray | None, mtm_idx: list[int], fx: np.ndarray | None,
         commission: dict | None, whole: bool, div: np.ndarray | None, div_tax: float,
         contrib: np.ndarray | None = None, shortfall: bool = False) -> SimRun:
    n, k = W.shape
    years = dates.year.to_numpy()
    Cv0 = np.nan_to_num(pd.DataFrame(C).ffill().to_numpy()) if np.isnan(C).any() else C  # last valid close
    EX = np.where(np.isfinite(O) & (O > 0), O, C) if exec_mode == "next_open" else C
    EX0 = np.nan_to_num(EX)
    book = Book(k, initial, cost, years, fx=fx, commission=commission, whole=whole)
    tax_rows: list[dict] = []
    EQ = np.empty(n)
    H = np.empty((n, k))
    trade_days = 0
    loss_bank = 0.0
    div_gross = div_withheld = 0.0

    def pay_tax(day, year, px):
        nonlocal loss_bank
        gain = book.realized.get(year, 0.0)
        taxable = gain
        if carry_loss:
            if gain < 0:
                loss_bank += -gain
                taxable = 0.0
            else:
                use = min(loss_bank, gain)
                loss_bank -= use
                taxable = gain - use
        tax = tax_rate * max(0.0, taxable) / book.rate(day)  # `taxable` in BRL with `fx`, the tax in USD
        tax_rows.append({"year": year, "realized": gain, "tax": tax, "pending": False})
        if tax <= 0:
            return
        book.raise_cash(day, tax, px)
        book.cash -= tax

    # Trades on a target change only when it moves more than `min_change` (in any asset) away from the last target
    # marked or executed; a trade triggered by the band also moves that reference.
    last = None

    def mark(i) -> bool:
        nonlocal last
        if last is None or (k and np.abs(W[i] - last).max() > min_change):
            last = W[i]
            return True
        return False

    pending = None               # target decided at the previous close (next_open)
    for i in range(n):
        if div is not None:      # cash dividends of the shares held, net of the withholding
            dv = book.sh * div[i]
            div_gross += float(dv.sum())
            div_withheld += float(dv.sum()) * div_tax
            book.cash += float((dv * (1 - div_tax)).sum())
        deposit = contrib is not None and contrib[i] > 0
        if deposit:
            book.cash += contrib[i]
        forced = deposit and not shortfall
        if i > 0 and years[i] != years[i - 1]:
            y = int(years[i - 1])
            for j in mtm_idx:    # marked to market: the year's gain is realised at its last close, no order and no fee
                if book.sh[j] > 0:
                    mark_px = Cv0[i - 1, j] * book.rate(i - 1)
                    book.realized[y] = book.realized.get(y, 0.0) + book.sh[j] * (mark_px - book.avg[j])
                    book.avg[j] = mark_px
            if tax_rate > 0:
                pay_tax(i, y, EX0[i])
        if exec_mode == "next_open":
            tgt, do = pending if pending is not None else (None, False)
        else:
            tgt, do = W[i], mark(i) or bool(schedule is not None and schedule[i]) or forced
        if tgt is not None:
            band = bought = False
            if shortfall and deposit and not do:
                bought = book.buy_shortfall(i, tgt, EX[i], Cv0[i], contrib[i])
            if not do and rebalance == "threshold" and k:
                val = book.sh * EX0[i]
                eq = book.cash + val.sum()
                band = do = bool(eq > 0 and np.abs(val / eq - tgt).max() > threshold)
            traded = do and book.rebalance_to(i, tgt, EX[i], Cv0[i])
            if traded and band:
                last = tgt
            trade_days += bool(traded or bought)
        if exec_mode == "next_open":
            pending = (W[i], mark(i) or bool(schedule is not None and schedule[i]) or forced)
        EQ[i] = book.cash + (book.sh * Cv0[i]).sum()
        H[i] = book.sh * Cv0[i] / EQ[i] if EQ[i] > 0 else 0.0

    # tax still due for the last year + tax on the unrealized gain, if everything were sold at the last close
    cl = Cv0[-1]
    final_gain = book.realized.get(int(years[-1]), 0.0) + book.unrealized(cl) - (loss_bank if carry_loss else 0.0)
    liq = EQ[-1] - book.exit_fee(cl) - tax_rate * max(0.0, final_gain) / book.rate(n - 1)

    weights = pd.DataFrame(H, dates, tickers)
    weights["CASH"] = 1.0 - weights.sum(axis=1)
    led = book.frame(dates, tickers)
    paid = {r["year"] for r in tax_rows}
    realized = book.realized
    last_rate = book.rate(n - 1)
    rows = tax_rows + [{"year": y, "realized": realized.get(y, 0.0),
                        "tax": tax_rate * max(0.0, realized.get(y, 0.0)) / last_rate, "pending": True}
                       for y in sorted(set(years.tolist())) if y not in paid]
    taxes = pd.DataFrame(rows, columns=["year", "realized", "tax", "pending"]).sort_values("year").reset_index(drop=True)
    flow = pd.Series(np.zeros(n) if contrib is None else contrib, dates)
    return SimRun(pd.Series(EQ, dates), weights, led, taxes, liq, trade_days, book.commissions, div_gross, div_withheld,
                  flow)


def _prepare(weights: pd.DataFrame, opens: pd.DataFrame, closes: pd.DataFrame, start, end,
             keep: Sequence[str] = ()) -> tuple[list[str], np.ndarray, np.ndarray, np.ndarray, pd.DatetimeIndex]:
    """Tickers (the ones with a weight, plus `keep`), weights, opens and closes as arrays over `closes` between `start`
    and `end`, with the two weight checks of the simulator."""
    tickers = [c for c in weights.columns if c != "CASH" and ((weights[c] != 0).any() or c in keep)]
    W = weights.reindex(closes.index).ffill().fillna(0.0)[tickers]
    C, O = closes[tickers], opens[tickers]
    idx = C.loc[start:end].index
    W, C, O = W.loc[idx], C.loc[idx], O.loc[idx]
    Wn = W.to_numpy(float)
    if Wn.size:
        if Wn.min() < -1e-9:
            raise ValueError("negative weights: the simulator does not model short selling (use inverse ETFs)")
        if Wn.sum(axis=1).max() > 1 + 1e-6:
            raise ValueError("sum of weights > 1: the simulator does not model margin (use leveraged ETFs or "
                             "normalize the weights)")
    return tickers, Wn, O.to_numpy(float), C.to_numpy(float), idx


def simulate(weights: pd.DataFrame, opens: pd.DataFrame, closes: pd.DataFrame, *, start=None, end=None,
             exec: str = "next_open", cost: float = 0.0, rebalance: str = "on_change", threshold: float = 0.01,
             min_change: float = 0.05, tax_rate: float = 0.0, carry_loss: bool = False, schedule=None,
             initial: float = 10_000.0, mtm: Sequence[str] = (), fx: pd.Series | None = None,
             commission: dict | None = None, whole_shares: bool = False, dividends: pd.DataFrame | None = None,
             dividend_tax: float = 0.0, contributions: pd.Series | None = None,
             contribution_mode: str = "rebalance") -> SimResult:
    """Simulates the target `weights` (dates × tickers, rows adding up to at most 1) over `opens`/`closes` (same
    tickers, adjusted prices) between `start` and `end`. `cost` and `tax_rate` are fractions (0.0005 = 5 bps). `mtm`
    names the tickers taxed marked to market (futures, options). `fx`, `commission`, `whole_shares`, `dividends` and
    `dividend_tax`, `contributions` and `contribution_mode` are described in the module docstring; `fx` is aligned to the
    sessions (the last rate up to each one) and must be positive across them."""
    if exec not in EXECUTIONS or rebalance not in REBALANCES:
        raise ValueError(f"exec must be one of {EXECUTIONS} and rebalance one of {REBALANCES}: got {exec!r} and "
                         f"{rebalance!r}")
    if contribution_mode not in CONTRIBUTION_MODES:
        raise ValueError(f"contribution_mode must be one of {CONTRIBUTION_MODES}: got {contribution_mode!r}")
    if commission and not set(commission) <= COMMISSION_KEYS:
        raise ValueError(f"commission keys must be among {sorted(COMMISSION_KEYS)}: got {sorted(commission)}")
    if not 0 <= dividend_tax <= 1:
        raise ValueError(f"dividend_tax is a fraction between 0 and 1: got {dividend_tax}")
    tickers, Wn, On, Cn, idx = _prepare(weights, opens, closes, start, end)
    deposits = None
    if contributions is not None:
        if (contributions < 0).any():
            raise ValueError("contributions must not be negative: the simulator has no withdrawals")
        pos = idx.searchsorted(pd.DatetimeIndex(contributions.index), side="left")
        if (pos >= len(idx)).any():
            raise ValueError(f"a contribution falls after the last session ({idx[-1].date()}): drop it or extend `end`")
        deposits = np.zeros(len(idx))
        np.add.at(deposits, pos, contributions.to_numpy(float))
    rates = None
    if fx is not None:
        rate = fx.reindex(fx.index.union(idx)).ffill().reindex(idx).bfill()  # the last PTAX up to each session
        if rate.isna().any() or (rate <= 0).any():
            raise ValueError("fx must be a positive BRL-per-USD series covering the simulation; load it with "
                             "oq_tools.core.market.load_ptax()")
        rates = rate.to_numpy(float)
    kw = dict(exec_mode=exec, cost=cost, rebalance=rebalance, threshold=threshold, initial=initial,
              min_change=min_change, carry_loss=carry_loss,
              schedule=None if schedule is None else idx.isin(pd.DatetimeIndex(schedule)),
              mtm_idx=[tickers.index(t) for t in mtm if t in tickers], fx=rates, commission=commission,
              whole=whole_shares, div_tax=dividend_tax, contrib=deposits, shortfall=contribution_mode == "shortfall",
              div=None if dividends is None else dividends.reindex(index=idx, columns=tickers).fillna(0.0).to_numpy(float))
    args = (Wn, On, Cn, idx, tickers)
    gross = _run(*args, tax_rate=0.0, **kw)
    return SimResult(gross, _run(*args, tax_rate=tax_rate, **kw) if tax_rate else gross)
