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
until a study needs them: per-order commission, whole shares, the tax computed in BRL, cash dividends, interest on
cash and per-ticker costs.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

EXECUTIONS = ("close", "next_open")
REBALANCES = ("on_change", "threshold")
LEDGER = ["date", "ticker", "side", "qty", "price", "value", "fee", "pnl"]


@dataclass
class SimRun:
    equity: pd.Series            # value at each close
    weights: pd.DataFrame        # weight held of each ticker at each close, plus CASH
    ledger: pd.DataFrame         # one row per order; `pnl` is the realized result of a sale
    taxes: pd.DataFrame          # per year: realized, tax, pending (the tax of that year was not paid yet)
    liquidation_after_tax: float
    trade_days: int              # sessions with at least one order


@dataclass
class SimResult:
    gross: SimRun                # without the tax (its `taxes` show the realized result and no tax)
    net: SimRun                  # with the tax (the same run when tax_rate is 0)


def _run(W: np.ndarray, O: np.ndarray, C: np.ndarray, dates: pd.DatetimeIndex, tickers: list[str], *, exec_mode: str,
         cost: float, rebalance: str, threshold: float, tax_rate: float, initial: float, min_change: float,
         carry_loss: bool, schedule: np.ndarray | None, mtm_idx: list[int]) -> SimRun:
    n, k = W.shape
    years = dates.year.to_numpy()
    Cv0 = np.nan_to_num(pd.DataFrame(C).ffill().to_numpy()) if np.isnan(C).any() else C  # last valid close
    EX = np.where(np.isfinite(O) & (O > 0), O, C) if exec_mode == "next_open" else C
    EX0 = np.nan_to_num(EX)
    sh = np.zeros(k)
    avg = np.zeros(k)            # average cost per share
    cash = initial
    realized: dict[int, float] = {}
    tax_rows: list[dict] = []
    ledger = []
    EQ = np.empty(n)
    H = np.empty((n, k))
    trade_days = 0
    loss_bank = 0.0
    cur = 0                      # index of the current day

    def sell(j, qty, px):
        nonlocal cash
        fee = qty * px * cost
        pnl = qty * (px - avg[j]) - fee
        cash += qty * px - fee
        sh[j] -= qty
        if sh[j] < 1e-12:
            sh[j] = 0.0
            avg[j] = 0.0
        y = int(years[cur])
        realized[y] = realized.get(y, 0.0) + pnl
        ledger.append((cur, j, "SELL", qty, px, qty * px, fee, pnl))

    def buy(j, qty, px):
        nonlocal cash
        fee = qty * px * cost
        avg[j] = (avg[j] * sh[j] + qty * px + fee) / (sh[j] + qty)
        sh[j] += qty
        cash -= qty * px + fee
        ledger.append((cur, j, "BUY", qty, px, qty * px, fee, np.nan))

    def rebalance_to(tgt, px) -> bool:
        px_ok = np.isfinite(px) & (px > 0)
        all_ok = bool(px_ok.all())
        val = sh * (px if all_ok else np.where(px_ok, px, Cv0[cur]))
        eq = cash + val.sum()
        tv = tgt * eq
        if not all_ok:           # no price to trade at: that position stays as it is
            tv = np.where(px_ok, tv, val)
        tv = tgt * (eq - np.abs(tv - val).sum() * cost)  # leaves room for the fees
        if not all_ok:
            tv = np.where(px_ok, tv, val)
        delta = tv - val
        traded = False
        for j in np.where(delta < -1e-8)[0]:
            sell(j, min(sh[j], -delta[j] / px[j]), px[j])
            traded = True
        for j in np.where(delta > 1e-8)[0]:
            buy(j, delta[j] / px[j], px[j])
            traded = True
        return traded

    def pay_tax(year, px):
        nonlocal cash, loss_bank
        gain = realized.get(year, 0.0)
        taxable = gain
        if carry_loss:
            if gain < 0:
                loss_bank += -gain
                taxable = 0.0
            else:
                use = min(loss_bank, gain)
                loss_bank -= use
                taxable = gain - use
        tax = tax_rate * max(0.0, taxable)
        tax_rows.append({"year": year, "realized": gain, "tax": tax, "pending": False})
        if tax <= 0:
            return
        if cash < tax:           # sells pro rata what is missing, plus the fee of that sale
            val = sh * px
            need = (tax - cash) / (1 - cost)
            for j in np.where(val > 0)[0]:
                sell(j, min(sh[j], need * val[j] / val.sum() / px[j]), px[j])
        cash -= tax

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
        cur = i
        if i > 0 and years[i] != years[i - 1]:
            y = int(years[i - 1])
            for j in mtm_idx:    # marked to market: the year's gain is realised at its last close, no order and no fee
                if sh[j] > 0:
                    realized[y] = realized.get(y, 0.0) + sh[j] * (Cv0[i - 1, j] - avg[j])
                    avg[j] = Cv0[i - 1, j]
            if tax_rate > 0:
                pay_tax(y, EX0[i])
        if exec_mode == "next_open":
            tgt, do = pending if pending is not None else (None, False)
        else:
            tgt, do = W[i], mark(i) or bool(schedule is not None and schedule[i])
        if tgt is not None:
            band = False
            if not do and rebalance == "threshold" and k:
                val = sh * EX0[i]
                eq = cash + val.sum()
                band = do = bool(eq > 0 and np.abs(val / eq - tgt).max() > threshold)
            if do and rebalance_to(tgt, EX[i]):
                trade_days += 1
                if band:
                    last = tgt
        if exec_mode == "next_open":
            pending = (W[i], mark(i) or bool(schedule is not None and schedule[i]))
        EQ[i] = cash + (sh * Cv0[i]).sum()
        H[i] = sh * Cv0[i] / EQ[i] if EQ[i] > 0 else 0.0

    # tax still due for the last year + tax on the unrealized gain, if everything were sold at the last close
    cur = n - 1
    cl = Cv0[-1]
    unreal = float((sh * (cl * (1 - cost) - avg)).sum())
    final_gain = realized.get(int(years[-1]), 0.0) + unreal - (loss_bank if carry_loss else 0.0)
    liq = EQ[-1] - float((sh * cl).sum() * cost) - tax_rate * max(0.0, final_gain)

    weights = pd.DataFrame(H, dates, tickers)
    weights["CASH"] = 1.0 - weights.sum(axis=1)
    if ledger:
        led = pd.DataFrame(ledger, columns=LEDGER)
        led["date"] = dates[led["date"].to_numpy()]
        led["ticker"] = np.asarray(tickers, dtype=object)[led["ticker"].to_numpy()]
    else:
        led = pd.DataFrame({c: pd.Series(dtype="datetime64[ns]" if c == "date" else object if c in ("ticker", "side")
                                         else float) for c in LEDGER})
    paid = {r["year"] for r in tax_rows}
    rows = tax_rows + [{"year": y, "realized": realized.get(y, 0.0), "tax": tax_rate * max(0.0, realized.get(y, 0.0)),
                        "pending": True} for y in sorted(set(years.tolist())) if y not in paid]
    taxes = pd.DataFrame(rows, columns=["year", "realized", "tax", "pending"]).sort_values("year").reset_index(drop=True)
    return SimRun(pd.Series(EQ, dates), weights, led, taxes, liq, trade_days)


def simulate(weights: pd.DataFrame, opens: pd.DataFrame, closes: pd.DataFrame, *, start=None, end=None,
             exec: str = "next_open", cost: float = 0.0, rebalance: str = "on_change", threshold: float = 0.01,
             min_change: float = 0.05, tax_rate: float = 0.0, carry_loss: bool = False, schedule=None,
             initial: float = 10_000.0, mtm: Sequence[str] = ()) -> SimResult:
    """Simulates the target `weights` (dates × tickers, rows adding up to at most 1) over `opens`/`closes` (same
    tickers, adjusted prices) between `start` and `end`. `cost` and `tax_rate` are fractions (0.0005 = 5 bps). `mtm` names the tickers taxed marked to market
    (futures, options): see the module docstring."""
    if exec not in EXECUTIONS or rebalance not in REBALANCES:
        raise ValueError(f"exec must be one of {EXECUTIONS} and rebalance one of {REBALANCES}: got {exec!r} and "
                         f"{rebalance!r}")
    tickers = [c for c in weights.columns if c != "CASH" and (weights[c] != 0).any()]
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
    kw = dict(exec_mode=exec, cost=cost, rebalance=rebalance, threshold=threshold, initial=initial,
              min_change=min_change, carry_loss=carry_loss,
              schedule=None if schedule is None else idx.isin(pd.DatetimeIndex(schedule)),
              mtm_idx=[tickers.index(t) for t in mtm if t in tickers])
    args = (Wn, O.to_numpy(float), C.to_numpy(float), idx, tickers)
    gross = _run(*args, tax_rate=0.0, **kw)
    return SimResult(gross, _run(*args, tax_rate=tax_rate, **kw) if tax_rate else gross)
