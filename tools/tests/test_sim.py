"""Share-based simulator: execution at the close or the next open, rebalancing rules, costs and the yearly tax.

Hand-built prices; no market database."""

import numpy as np
import pandas as pd
import pytest

from oq_tools.core.sim import IBKR_FIXED, IBKR_TIERED, simulate


def frame(vals, cols=("A",), start="2021-03-01"):
    idx = pd.bdate_range(start, periods=len(vals))
    return pd.DataFrame(vals, index=idx, columns=list(cols), dtype=float)


def dated(dates, **cols):
    return pd.DataFrame(cols, index=pd.to_datetime(dates), dtype=float)


def test_a_full_position_follows_the_asset():
    c = frame([100, 110, 99, 120])
    r = simulate(frame([1.0] * 4), c, c, exec="close")
    assert r.gross.equity.tolist() == pytest.approx([10_000, 11_000, 9_900, 12_000])


def test_cost_is_charged_on_the_traded_value():
    # 0.1% on the 9,990 bought: the order is sized so that the fee fits in the cash
    c = frame([100, 100])
    r = simulate(frame([1.0, 1.0]), c, c, exec="close", cost=0.001)
    assert r.gross.equity.iloc[0] == pytest.approx(9_990.01)


def test_next_open_fills_at_the_open_of_the_next_session():
    # the close rises 10% on day 1, but the order decided on day 0 only fills at the open of day 1 (110)
    c, o = frame([100, 110, 121, 121]), frame([100, 110, 115, 121])
    eq = simulate(frame([1.0] * 4), o, c, exec="next_open").gross.equity
    assert eq.iloc[0] == 10_000 and eq.iloc[1] == 10_000
    assert eq.iloc[2] == pytest.approx(10_000 * 121 / 110)


def test_min_change_skips_small_target_changes():
    c = frame([[100, 100]] * 3, cols=("A", "B"))
    w = frame([[0.50, 0.50], [0.53, 0.47], [0.56, 0.44]], cols=("A", "B"))
    r = simulate(w, c, c, exec="close", min_change=0.05)
    assert sorted(set(r.gross.ledger.date)) == [c.index[0], c.index[2]]  # 3 p.p. waits, 6 p.p. trades


def test_band_rebalance_with_next_open_uses_the_open_of_the_execution_day():
    c = frame([[100, 100]] * 4, cols=("A", "B"))
    o = frame([[100, 100], [100, 100], [110, 100], [100, 100]], cols=("A", "B"))
    w = frame([[0.5, 0.5]] * 4, cols=("A", "B"))
    led = simulate(w, o, c, exec="next_open", rebalance="threshold", threshold=0.01).gross.ledger
    day2 = led[led.date == c.index[2]]
    assert set(day2.side) == {"SELL", "BUY"} and day2[day2.ticker == "A"].side.iloc[0] == "SELL"


def test_a_band_rebalance_moves_the_min_change_reference():
    # the target drifts from 0.50 to 0.54: the band trades to 0.54; then 0.56 is only 2 p.p. from what was traded
    c = frame([[100, 100]] * 6, cols=("A", "B"))
    w = frame([[0.50, 0.50], [0.50, 0.50], [0.54, 0.46], [0.54, 0.46], [0.56, 0.44], [0.56, 0.44]], cols=("A", "B"))
    r = simulate(w, c, c, exec="close", min_change=0.05, rebalance="threshold", threshold=0.01)
    assert c.index[2] in set(r.gross.ledger.date)
    assert r.gross.weights["A"].iloc[-1] == pytest.approx(0.56)


def test_schedule_forces_a_rebalance_with_an_unchanged_target():
    c = frame([[100, 100], [100, 100], [200, 100], [200, 100]], cols=("A", "B"))
    r = simulate(frame([[0.5, 0.5]] * 4, cols=("A", "B")), c, c, exec="close", schedule=[c.index[3]])
    days = set(r.gross.ledger.date)
    assert c.index[3] in days and c.index[2] not in days


def test_missing_close_values_the_position_at_the_last_price():
    c = frame([100, 101, np.nan, 103, 104, 105])
    eq = simulate(frame([1.0] * 6), c, c, exec="close").gross.equity
    assert eq.iloc[2] == pytest.approx(10_100)


def test_no_price_on_the_order_day_keeps_the_position():
    c = frame([100, 100, np.nan, 100])
    r = simulate(frame([1.0, 1.0, 0.0, 0.0]), c, c, exec="close")
    assert set(r.gross.ledger.date) == {c.index[0]}  # nothing could be sold on day 2
    assert r.gross.weights["A"].iloc[2] == pytest.approx(1.0)


def test_never_invested_is_a_flat_curve():
    c = frame([100, 101, 99])
    r = simulate(frame([0.0] * 3), c, c, exec="close", tax_rate=0.15)
    assert (r.gross.equity == 10_000).all() and (r.net.equity == 10_000).all()
    assert len(r.gross.ledger) == 0 and r.net.liquidation_after_tax == pytest.approx(10_000)


def test_a_total_loss_leaves_no_weights():
    c = frame([100, 0])
    r = simulate(frame([1.0, 1.0]), c, c, exec="close")
    assert r.gross.equity.iloc[-1] == 0 and r.gross.weights["A"].iloc[-1] == 0


def test_short_positions_margin_and_unknown_modes_are_rejected():
    c = frame([[100, 100]] * 3, cols=("A", "B"))
    with pytest.raises(ValueError, match="negative weights"):
        simulate(frame([[1.0, -0.5]] * 3, cols=("A", "B")), c, c)
    with pytest.raises(ValueError, match="sum of weights"):
        simulate(frame([[1.0, 0.5]] * 3, cols=("A", "B")), c, c)
    with pytest.raises(ValueError, match="exec"):
        simulate(frame([[0.5, 0.5]] * 3, cols=("A", "B")), c, c, exec="moc")


def test_tax_is_yearly_and_a_loss_does_not_carry_forward():
    # 2020: buys at 100, sells at 150 (+5,000). 2021: buys at 150, sells at 100 (a loss that does not carry forward).
    c = dated(["2020-12-28", "2020-12-29", "2020-12-30", "2021-01-04", "2021-01-05", "2021-01-06"],
              A=[100, 150, 150, 150, 100, 100])
    w = dated(c.index, A=[1, 0, 0, 1, 0, 0])
    r = simulate(w, c, c, exec="close", tax_rate=0.15)
    tx = r.net.taxes.set_index("year")
    assert tx.loc[2020, "realized"] == pytest.approx(5_000) and tx.loc[2020, "tax"] == pytest.approx(750)
    assert tx.loc[2021, "realized"] < 0 and tx.loc[2021, "tax"] == 0
    assert r.net.equity.iloc[-1] == pytest.approx(14_250 * 100 / 150)  # 750 paid on 2021-01-04
    assert r.gross.equity.iloc[-1] == pytest.approx(10_000)


def test_the_tax_uses_the_average_cost():
    # 50 shares at 100, then 25 more at 200: the average cost is 133.33
    c = frame([100, 200, 200, 200])
    led = simulate(frame([0.5, 1.0, 0.5, 0.5]), c, c, exec="close", tax_rate=0.15).net.ledger
    sell = led[led.side == "SELL"].iloc[0]
    assert sell["pnl"] == pytest.approx(sell["qty"] * (200 - 10_000 / 75))


def test_liquidation_pays_the_tax_on_the_unrealized_gain():
    c = frame([100, 200, 200])
    r = simulate(frame([1.0] * 3), c, c, exec="close", tax_rate=0.15)
    assert r.net.liquidation_after_tax == pytest.approx(20_000 - 0.15 * 10_000)


def test_a_tax_bill_without_cash_sells_pro_rata():
    # 100 shares at 100; sells 50 at 150 (+2,500 in 2020); buys 50 back at 150, average cost 125.
    # 2021-01-04: tax 375 and no cash -> sells 2.5 shares (their 62.5 gain goes into 2021). Liquidation: 14,250.
    c = dated(["2020-12-28", "2020-12-29", "2020-12-30", "2021-01-04", "2021-01-05", "2021-01-06"],
              A=[100, 150, 150, 150, 150, 150])
    w = dated(c.index, A=[1, 0.5, 1, 1, 1, 1])
    r = simulate(w, c, c, exec="close", tax_rate=0.15)
    assert r.net.taxes.set_index("year").loc[2020, "tax"] == pytest.approx(375)
    assert r.net.equity.iloc[-1] == pytest.approx(14_625)
    assert r.net.ledger.iloc[-1]["pnl"] == pytest.approx(62.5)
    assert r.net.liquidation_after_tax == pytest.approx(14_250)


def test_the_tax_leaves_before_the_pending_order_at_the_turn_of_the_year():
    c = dated(["2020-12-28", "2020-12-29", "2020-12-30", "2020-12-31", "2021-01-04", "2021-01-05"],
              A=[100, 100, 150, 150, 150, 150])
    o = dated(c.index, A=[100, 100, 150, 150, 120, 150])
    w = dated(c.index, A=[1, 1, 0.5, 1, 1, 1])
    r = simulate(w, o, c, exec="next_open", tax_rate=0.15)
    assert r.net.ledger.iloc[-1]["qty"] == pytest.approx(7_125 / 120)  # 375 of tax goes out before the rebuy


def test_carry_loss_offsets_a_loss_against_later_gains():
    # 2020: a loss of 5,000; 2021: a gain of 5,000 -> 750 of tax without carrying the loss, none with it
    c = dated(["2020-12-28", "2020-12-29", "2020-12-30", "2021-01-04", "2021-01-05", "2022-01-03"],
              A=[100, 50, 50, 50, 100, 100])
    w = dated(c.index, A=[1, 0, 0, 1, 0, 0])
    plain = simulate(w, c, c, exec="close", tax_rate=0.15).net.taxes.set_index("year")
    carried = simulate(w, c, c, exec="close", tax_rate=0.15, carry_loss=True).net.taxes.set_index("year")
    assert plain.loc[2021, "tax"] == pytest.approx(750)
    assert carried.loc[2021, "tax"] == pytest.approx(0)


def yearly(prices):
    """One close in the middle of each year and one on its last session, so every year turn has both."""
    d = ["2020-06-01", "2020-12-31", "2021-01-04", "2021-12-31", "2022-01-03", "2022-12-30", "2023-01-03"]
    return dated(d, A=prices)


def test_mtm_realises_the_gain_every_year_and_without_it_nothing_is_paid_until_the_sale():
    c = yearly([100, 110, 110, 121, 121, 133.1, 133.1])
    w = dated(c.index, A=[1.0] * 7)
    mt = simulate(w, c, c, exec="close", tax_rate=0.15, mtm=("A",)).net.taxes.set_index("year")
    assert mt.loc[2020, "realized"] == pytest.approx(1_000) and mt.loc[2020, "tax"] == pytest.approx(150)
    assert mt.loc[2021, "tax"] > 0 and mt.loc[2022, "tax"] > 0
    plain = simulate(w, c, c, exec="close", tax_rate=0.15).net
    assert (plain.taxes["realized"] == 0).all() and (plain.taxes["tax"] == 0).all() and len(plain.ledger) == 1


def test_mtm_resets_the_average_cost_so_the_gain_is_not_taxed_twice():
    c = yearly([100, 110, 110, 110, 110, 110, 110])
    w = dated(c.index, A=[1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0])
    r = simulate(w, c, c, exec="close", tax_rate=0.15, mtm=("A",)).net
    sale = r.ledger[r.ledger.side == "SELL"].iloc[-1]
    assert sale["pnl"] == pytest.approx(0, abs=1e-9)  # the 2020 gain was realised by the mark; nothing is left to sell


def test_mtm_of_a_ticker_out_of_the_portfolio_changes_nothing():
    c = frame([[100, 100]] * 3, cols=("A", "B"))
    c = c.set_axis(pd.to_datetime(["2020-12-30", "2021-01-04", "2022-01-03"]))
    c["A"] = [100.0, 150.0, 150.0]
    w = c.copy()
    w["A"], w["B"] = 1.0, 0.0
    base = simulate(w, c, c, exec="close", tax_rate=0.15)
    for tickers in (("B",), ("Z",)):  # in the data but never held, and not in the data at all
        r = simulate(w, c, c, exec="close", tax_rate=0.15, mtm=tickers)
        assert r.net.equity.equals(base.net.equity) and r.net.taxes.equals(base.net.taxes)


def test_mtm_marks_only_what_is_held_at_the_turn_of_the_year():
    # bought in 2021, so the 2020 turn finds no shares: nothing realised in 2020
    c = yearly([100, 110, 110, 121, 121, 121, 121])
    w = dated(c.index, A=[0.0, 0.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    tx = simulate(w, c, c, exec="close", tax_rate=0.15, mtm=("A",)).net.taxes.set_index("year")
    assert tx.loc[2020, "realized"] == 0 and tx.loc[2021, "realized"] == pytest.approx(10_000 / 110 * 11)


def test_a_loss_year_with_mtm_realises_a_negative_result_and_carry_loss_offsets_it_later():
    c = yearly([100, 80, 80, 100, 100, 100, 100])
    w = dated(c.index, A=[1.0] * 7)
    plain = simulate(w, c, c, exec="close", tax_rate=0.15, mtm=("A",)).net.taxes.set_index("year")
    carried = simulate(w, c, c, exec="close", tax_rate=0.15, mtm=("A",), carry_loss=True).net.taxes.set_index("year")
    assert plain.loc[2020, "realized"] == pytest.approx(-2_000) and plain.loc[2020, "tax"] == 0
    assert plain.loc[2021, "tax"] == pytest.approx(300)       # 2,000 of gain with the loss gone
    assert carried.loc[2021, "realized"] == pytest.approx(2_000) and carried.loc[2021, "tax"] == 0


def test_an_empty_mtm_is_the_simulator_as_it_was():
    c = yearly([100, 110, 110, 121, 121, 133.1, 133.1])
    w = dated(c.index, A=[1.0, 1.0, 0.5, 1.0, 1.0, 0.0, 0.0])
    a = simulate(w, c, c, exec="close", tax_rate=0.15, cost=0.001)
    b = simulate(w, c, c, exec="close", tax_rate=0.15, cost=0.001, mtm=())
    assert a.net.equity.equals(b.net.equity) and a.net.taxes.equals(b.net.taxes)
    assert a.net.liquidation_after_tax == b.net.liquidation_after_tax


# --- the tax in BRL (`fx`) -------------------------------------------------------------------------------------------


def test_a_zero_gain_in_usd_pays_tax_in_brl_when_the_exchange_rate_rises():
    # 100 shares bought at 100 with the dollar at 5.0 (cost 50,000 BRL) and sold at 100 with it at 6.0 (60,000 BRL):
    # +10,000 BRL, tax 1,500 BRL, paid on 2021-01-04 at 6.0 = 250 USD
    c = dated(["2020-12-28", "2020-12-29", "2020-12-30", "2021-01-04"], A=[100] * 4)
    w = dated(c.index, A=[1, 1, 0, 0])
    fx = pd.Series([5.0, 5.5, 6.0, 6.0], index=c.index)
    r = simulate(w, c, c, exec="close", tax_rate=0.15, fx=fx)
    y = r.net.taxes.set_index("year").loc[2020]
    assert y.realized == pytest.approx(10_000) and y.tax == pytest.approx(250)
    assert r.net.ledger[r.net.ledger.side == "SELL"].pnl.iloc[0] == pytest.approx(10_000)
    assert r.net.equity.iloc[-1] == pytest.approx(9_750)
    assert r.gross.equity.iloc[-1] == pytest.approx(10_000)
    plain = simulate(w, c, c, exec="close", tax_rate=0.15)  # without `fx`: no gain, no tax
    assert plain.net.taxes.tax.sum() == 0 and plain.net.equity.iloc[-1] == pytest.approx(10_000)


def brl_loss_then_gain():
    """2020: buys at 6.0 and sells at 5.0 (-10,000 BRL). 2021: buys at 5.0 and sells at 6.2 (+12,000 BRL); the 2021 tax
    is paid on 2022-01-03 with the dollar at 6.0. The price stays at 100."""
    c = dated(["2020-12-28", "2020-12-29", "2021-01-04", "2021-01-05", "2022-01-03"], A=[100] * 5)
    return dated(c.index, A=[1, 0, 1, 0, 0]), c, pd.Series([6.0, 5.0, 5.0, 6.2, 6.0], index=c.index)


def test_a_loss_in_brl_offsets_the_next_year_with_carry_loss():
    w, c, fx = brl_loss_then_gain()
    carried = simulate(w, c, c, exec="close", tax_rate=0.15, fx=fx, carry_loss=True).net.taxes.set_index("year")
    plain = simulate(w, c, c, exec="close", tax_rate=0.15, fx=fx).net.taxes.set_index("year")
    assert plain.loc[2020, "realized"] == pytest.approx(-10_000) and carried.loc[2020, "tax"] == 0
    assert carried.loc[2021, "tax"] == pytest.approx(0.15 * 2_000 / 6.0)  # 50 USD
    assert plain.loc[2021, "tax"] == pytest.approx(0.15 * 12_000 / 6.0)   # 300 USD


def test_the_liquidation_value_and_the_pending_year_are_in_brl_at_the_last_rate():
    c = dated(["2020-03-02", "2020-03-03", "2020-03-04"], A=[100] * 3)
    held = simulate(dated(c.index, A=[1, 1, 1]), c, c, exec="close", tax_rate=0.15,
                    fx=pd.Series([5.0, 6.0, 6.0], index=c.index)).net
    assert held.liquidation_after_tax == pytest.approx(10_000 - 0.15 * 10_000 / 6.0)  # 9,750
    sold = simulate(dated(c.index, A=[1, 0, 0]), c, c, exec="close", tax_rate=0.15,
                    fx=pd.Series([5.0, 6.0, 6.0], index=c.index)).net
    row = sold.taxes.iloc[0]
    assert row.pending and row.realized == pytest.approx(10_000) and row.tax == pytest.approx(250)


def test_mtm_realises_the_exchange_gain_at_the_last_close_of_the_year():
    # 100 shares at 100 with the dollar at 5.0; at the last close of 2020 it is 6.0: +100 × 100 × 1.0 = 10,000 BRL
    c = yearly([100] * 7)
    fx = pd.Series([5.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0], index=c.index)
    tx = simulate(dated(c.index, A=[1.0] * 7), c, c, exec="close", tax_rate=0.15, fx=fx, mtm=("A",)).net.taxes
    tx = tx.set_index("year")
    assert tx.loc[2020, "realized"] == pytest.approx(10_000) and tx.loc[2020, "tax"] == pytest.approx(250)
    assert tx.loc[2021, "realized"] == pytest.approx(0, abs=1e-9)  # the average cost became 600: nothing more to pay


def test_fx_is_aligned_to_the_sessions_and_must_be_positive():
    c = dated(["2020-12-28", "2020-12-29", "2020-12-30"], A=[100] * 3)
    w = dated(c.index, A=[1, 1, 0])
    ok = simulate(w, c, c, exec="close", tax_rate=0.15,  # a rate on a day that is not a session and a missing first day
                  fx=pd.Series([5.0, 6.0], index=pd.to_datetime(["2020-12-29", "2020-12-30"])))
    assert ok.net.taxes.realized.iloc[0] == pytest.approx(10_000)  # sold at 6.0, bought at the next rate, 5.0 (backfilled)
    for bad in (pd.Series(dtype=float), pd.Series([5.0, 0.0, 6.0], index=c.index),
                pd.Series([np.nan] * 3, index=c.index)):
        with pytest.raises(ValueError, match="load_ptax"):
            simulate(w, c, c, exec="close", tax_rate=0.15, fx=bad)


def test_the_last_ptax_before_the_session_is_used_when_a_session_has_none():
    c = dated(["2020-12-28", "2020-12-29", "2020-12-30"], A=[100] * 3)
    fx = pd.Series([5.0, 6.0], index=pd.to_datetime(["2020-12-27", "2020-12-29"]))  # none on the 28th and the 30th
    r = simulate(dated(c.index, A=[1, 1, 0]), c, c, exec="close", tax_rate=0.15, fx=fx)
    assert r.net.taxes.realized.iloc[0] == pytest.approx(10_000)  # bought at 5.0 (the 27th), sold at 6.0 (the 29th)


def test_defaults_of_the_new_options_change_nothing():
    c = dated(["2020-12-28", "2020-12-29", "2020-12-30", "2021-01-04", "2021-01-05", "2021-01-06"],
              A=[100, 150, 150, 120, 100, 100])
    o = dated(c.index, A=[100, 140, 150, 118, 101, 100])
    w = dated(c.index, A=[1, 0.5, 1, 1, 0, 0])
    kw = dict(exec="next_open", tax_rate=0.15, cost=0.001)
    a = simulate(w, o, c, **kw)
    b = simulate(w, o, c, fx=None, commission=None, whole_shares=False, dividends=None, dividend_tax=0.0,
                 contributions=None, **kw)
    for x, y in ((a.net, b.net), (a.gross, b.gross)):
        assert x.equity.equals(y.equity) and x.ledger.equals(y.ledger) and x.taxes.equals(y.taxes)
        assert x.liquidation_after_tax == y.liquidation_after_tax
        assert (x.contributions == 0).all() and x.contributions.equals(y.contributions)
        assert (x.commissions, x.dividends, x.dividends_withheld) == (0.0, 0.0, 0.0)
    assert len(a.net.ledger) > 3 and a.net.taxes.tax.sum() > 0


# --- whole shares -----------------------------------------------------------------------------------------------------


def test_whole_shares_leave_the_rest_in_cash():
    c = frame([30, 30])
    r = simulate(frame([1.0, 1.0]), c, c, exec="close", whole_shares=True).gross
    assert r.ledger.qty.tolist() == [333] and r.weights["CASH"].iloc[-1] == pytest.approx(10 / 10_000)
    assert r.equity.iloc[-1] == pytest.approx(10_000)
    with_cost = simulate(frame([1.0, 1.0]), c, c, exec="close", whole_shares=True, cost=0.001).gross
    assert with_cost.ledger.qty.tolist() == [333] and with_cost.weights["CASH"].iloc[-1] == pytest.approx(0.01 / 9_990.01)


def test_the_fee_can_take_a_whole_share_off_the_order():
    # 0.1% fee: the target is 9,990, that is 99.9 shares at 100: 99 are bought
    c = frame([100, 100])
    r = simulate(frame([1.0, 1.0]), c, c, exec="close", whole_shares=True, cost=0.001).gross
    assert r.ledger.qty.tolist() == [99] and r.ledger.fee.tolist() == [pytest.approx(9.9)]
    assert r.weights["CASH"].iloc[-1] == pytest.approx((10_000 - 9_900 - 9.9) / 9_990.1)


def test_whole_shares_sell_first_then_buy_what_the_cash_allows():
    c = frame([[100, 50]] * 3, cols=("A", "B"))
    w = frame([[1.0, 0.0], [0.0, 1.0], [0.0, 1.0]], cols=("A", "B"))
    led = simulate(w, c, c, exec="close", whole_shares=True).gross.ledger
    assert led[["ticker", "side", "qty"]].values.tolist() == [["A", "BUY", 100], ["A", "SELL", 100], ["B", "BUY", 200]]


def unpriced_switch():
    """A has no price on the second session: its position stays and B is bought only with the cash left."""
    c = frame([[100, 50], [np.nan, 50]], cols=("A", "B"))
    return c


def test_a_buy_never_passes_the_cash_when_a_position_cannot_be_sold():
    c = unpriced_switch()
    full = simulate(frame([[1.0, 0.0], [0.0, 1.0]], cols=("A", "B")), c, c, exec="close", whole_shares=True).gross
    assert full.ledger.ticker.tolist() == ["A"] and full.ledger.qty.tolist() == [100]  # no cash: B is not bought
    half = simulate(frame([[0.5, 0.0], [0.0, 1.0]], cols=("A", "B")), c, c, exec="close", whole_shares=True).gross
    assert half.ledger.ticker.tolist() == ["A", "B"] and half.ledger.qty.tolist() == [50, 100]  # 5,000 of cash = 100 × 50
    frac = simulate(frame([[0.5, 0.0], [0.0, 1.0]], cols=("A", "B")), c, c, exec="close", commission={"min": 1.0}).gross
    assert frac.ledger.qty.tolist() == [pytest.approx(49.995), pytest.approx((4_999.5 - 1) / 50)]
    none = simulate(frame([[1.0, 0.0], [0.0, 1.0]], cols=("A", "B")), c, c, exec="close", commission={"min": 1.0}).gross
    assert none.ledger.ticker.tolist() == ["A"]  # nothing left to buy with


# --- commission per order -----------------------------------------------------------------------------------------------


def test_the_minimum_commission_is_charged_per_order():
    c = frame([100, 100, 100])
    r = simulate(frame([1.0, 0.0, 0.0]), c, c, exec="close", commission=IBKR_FIXED).gross
    assert r.ledger.qty.tolist() == [pytest.approx(99.99)] * 2 and r.ledger.fee.tolist() == [1.0, 1.0]
    assert r.commissions == 2.0 and r.equity.iloc[-1] == pytest.approx(9_998)


def test_the_commission_per_share():
    # 9,950 shares at 1.00: 0.005 per share = 49.75, and the cash left is 0.25
    c = frame([1.0, 1.0])
    r = simulate(frame([1.0, 1.0]), c, c, exec="close", commission={"per_share": 0.005}).gross
    assert r.ledger.qty.tolist() == [pytest.approx(9_950)] and r.commissions == pytest.approx(49.75)
    assert r.weights["CASH"].iloc[-1] == pytest.approx(0.25 / 9_950.25)


def test_the_commission_is_capped_at_a_share_of_the_order_value():
    # 100,000 shares at 0.10 would pay 500; the cap is 1% of the order: 99,000 shares × 0.10 → 99
    c = frame([0.1, 0.1])
    r = simulate(frame([1.0, 1.0]), c, c, exec="close", commission=IBKR_FIXED).gross
    assert r.ledger.qty.tolist() == [pytest.approx(99_000)] and r.commissions == pytest.approx(99)
    assert r.weights["CASH"].iloc[-1] == pytest.approx(1.0 / 9_901)
    assert IBKR_TIERED["min"] == 0.35  # the tiered preset is the same shape


def test_the_commission_adds_to_the_cost_and_to_the_average_cost():
    c = frame([100, 110, 110])
    led = simulate(frame([1.0, 0.0, 0.0]), c, c, exec="close", cost=0.001, commission={"min": 1.0}, tax_rate=0.15).net.ledger
    buy, sell = led.iloc[0], led.iloc[1]
    assert buy.fee == pytest.approx(buy.value * 0.001 + 1.0) and sell.fee == pytest.approx(sell.value * 0.001 + 1.0)
    assert sell.pnl == pytest.approx(sell.qty * 110 - sell.fee - (buy.value + buy.fee))


def test_whole_shares_with_a_commission():
    # est. commission 1.00 -> target 9,999 -> 99 shares at 100, paying 1.00: cash 99
    c = frame([100, 100])
    r = simulate(frame([1.0, 1.0]), c, c, exec="close", whole_shares=True, commission=IBKR_FIXED).gross
    assert r.ledger.qty.tolist() == [99] and r.commissions == 1.0
    assert r.weights["CASH"].iloc[-1] == pytest.approx(99 / 9_999)


def tax_bill_without_cash():
    """99.99 or 99 shares bought at 100 and sold all at 200 (2020), bought back; the tax of 2020 is due on 2021-01-04
    with no cash."""
    c = dated(["2020-12-28", "2020-12-29", "2020-12-30", "2021-01-04"], A=[100, 200, 200, 200])
    return dated(c.index, A=[1, 0, 1, 1]), c


def test_a_tax_bill_without_cash_sells_the_order_minimum_too():
    # sale 1: 99.99 × 200 - 1 = 19,997 against a cost of 10,000 -> 9,997, tax 1,499.55; no cash, so it sells
    # (1,499.55 + 1.00 of commission) / 200 = 7.50275 shares
    w, c = tax_bill_without_cash()
    r = simulate(w, c, c, exec="close", tax_rate=0.15, commission={"min": 1.0}).net
    assert r.taxes.set_index("year").loc[2020, "tax"] == pytest.approx(1_499.55)
    last = r.ledger.iloc[-1]
    assert last.side == "SELL" and last.qty == pytest.approx(7.50275)


def test_a_tax_bill_without_cash_sells_whole_shares_rounded_up():
    # 99 shares: 9,898 of result, tax 1,484.70, cash 97 -> (1,387.70 + 1.00) / 200 = 6.94 -> 7 shares
    w, c = tax_bill_without_cash()
    r = simulate(w, c, c, exec="close", tax_rate=0.15, commission={"min": 1.0}, whole_shares=True).net
    assert r.taxes.set_index("year").loc[2020, "tax"] == pytest.approx(1_484.70)
    assert r.ledger.iloc[-1].qty == 7
    no_fee = simulate(w, c, c, exec="close", tax_rate=0.15, whole_shares=True).net  # without commission: ceil as well
    assert no_fee.ledger.iloc[-1].qty == float(np.ceil(no_fee.ledger.iloc[-1].qty))


def test_commission_keys_are_checked():
    c = frame([100, 100])
    with pytest.raises(ValueError, match="commission keys"):
        simulate(frame([1.0, 1.0]), c, c, commission={"per_shares": 0.005})


# --- cash dividends -------------------------------------------------------------------------------------------------------


def test_a_dividend_goes_to_cash_net_of_the_withholding():
    c = frame([100, 100, 100])
    div = frame([0.0, 1.0, 0.0])
    div["B"] = 5.0  # a ticker outside the portfolio: ignored
    r = simulate(frame([1.0, 1.0, 1.0]), c, c, exec="close", dividends=div, dividend_tax=0.30).gross
    assert r.equity.tolist() == pytest.approx([10_000, 10_070, 10_070])
    assert r.weights["CASH"].iloc[1] == pytest.approx(70 / 10_070)
    assert r.dividends == pytest.approx(100) and r.dividends_withheld == pytest.approx(30)


def test_dividends_without_withholding_and_only_on_the_shares_held():
    c = frame([100, 100, 100])
    div = frame([1.0, 1.0, 1.0])
    r = simulate(frame([0.0, 1.0, 1.0]), c, c, exec="close", dividends=div).gross
    # bought at the close of day 1, so only the dividend of day 2 is received
    assert r.dividends == pytest.approx(100) and r.dividends_withheld == 0 and r.equity.iloc[-1] == pytest.approx(10_100)
    with pytest.raises(ValueError, match="dividend_tax"):
        simulate(frame([1.0] * 3), c, c, dividends=div, dividend_tax=1.5)


# --- contributions ------------------------------------------------------------------------------------------------------


def test_a_contribution_goes_to_cash_and_buys_at_the_close_of_its_session():
    c = frame([100, 100, 100, 100])
    contrib = pd.Series([1_000.0], index=[c.index[2]])
    r = simulate(frame([1.0] * 4), c, c, exec="close", contributions=contrib).gross
    assert r.equity.tolist() == pytest.approx([10_000, 10_000, 11_000, 11_000])
    assert r.contributions.tolist() == [0, 0, 1_000, 0] and r.contributions.index.equals(c.index)
    assert r.ledger.qty.tolist() == pytest.approx([100, 10]) and r.weights["CASH"].iloc[-1] == pytest.approx(0, abs=1e-12)


def test_a_contribution_with_next_open_buys_at_the_next_open():
    c, o = frame([100, 100, 100, 120]), frame([100, 100, 100, 110])
    contrib = pd.Series([1_100.0], index=[c.index[2]])
    r = simulate(frame([1.0] * 4), o, c, exec="next_open", contributions=contrib).gross
    assert r.ledger.date.tolist() == [c.index[1], c.index[3]] and r.ledger.qty.iloc[1] == pytest.approx(10)
    assert r.equity.iloc[-1] == pytest.approx(110 * 120)


def test_contributions_enter_the_average_cost_in_reais_at_the_rate_of_each_order():
    # 10,000 USD at 5.0 (50,000 BRL) + 1,000 USD at 6.0 (6,000 BRL): the gain at 6.0 is 66,000 - 56,000 = 10,000 BRL,
    # tax 1,500 BRL = 250 USD at 6.0
    c = frame([100] * 4)
    fx = pd.Series([5.0, 5.0, 6.0, 6.0], index=c.index)
    contrib = pd.Series([1_000.0], index=[c.index[2]])
    r = simulate(frame([1.0] * 4), c, c, exec="close", tax_rate=0.15, fx=fx, contributions=contrib, carry_loss=True)
    assert r.net.liquidation_after_tax == pytest.approx(11_000 - 250)
    assert r.gross.liquidation_after_tax == pytest.approx(11_000)


def test_contributions_on_dates_without_a_session_go_to_the_next_session_and_add_up():
    c = frame([100, 100, 100, 100], start="2021-03-04")  # Thu, Fri, Mon, Tue
    contrib = pd.Series([300.0, 200.0, 100.0], index=pd.to_datetime(["2021-03-06", "2021-03-07", "2021-03-08"]))
    r = simulate(frame([1.0] * 4, start="2021-03-04"), c, c, exec="close", contributions=contrib).gross
    assert r.contributions.tolist() == [0, 0, 600, 0] and r.equity.iloc[-1] == pytest.approx(10_600)


def test_a_contribution_before_the_first_session_joins_the_first_one():
    c = frame([100, 100])
    r = simulate(frame([1.0] * 2), c, c, exec="close",
                 contributions=pd.Series([500.0], index=[pd.Timestamp("2021-01-01")])).gross
    assert r.contributions.tolist() == [500, 0] and r.equity.iloc[-1] == pytest.approx(10_500)


def test_whole_shares_accumulate_the_contributions_in_cash_until_a_share_fits():
    c = frame([30] * 5)
    contrib = pd.Series([15.0, 15.0], index=[c.index[1], c.index[3]])
    r = simulate(frame([1.0] * 5), c, c, exec="close", whole_shares=True, contributions=contrib).gross
    # 333 shares and 10 of cash; +15 = 25 (no share); +15 = 40 buys one share, 10 stay in cash
    assert r.ledger.qty.tolist() == [333, 1] and r.ledger.date.iloc[1] == c.index[3]
    assert r.weights["CASH"].iloc[-1] * r.equity.iloc[-1] == pytest.approx(10)


def test_contributions_are_checked():
    c = frame([100, 100, 100])
    w = frame([1.0] * 3)
    with pytest.raises(ValueError, match="contributions must not be negative"):
        simulate(w, c, c, contributions=pd.Series([-1.0], index=[c.index[1]]))
    with pytest.raises(ValueError, match="after the last session"):
        simulate(w, c, c, contributions=pd.Series([1.0], index=[c.index[-1] + pd.Timedelta(days=5)]))


# --- contribution_mode="shortfall" --------------------------------------------------------------------------------------


def two(a, b=None):
    """A two-asset price frame: A follows `a`, B stays at 100 unless given."""
    return frame(list(zip(a, b or [100] * len(a))), cols=("A", "B"))


def half(n):
    return frame([[0.5, 0.5]] * n, cols=("A", "B"))


def deposit(prices, *days, amount=1_000.0):
    return pd.Series([amount] * len(days), index=[prices.index[d] for d in days])


def shortfall(w, o, c, contrib, **kw):
    kw.setdefault("exec", "close")
    return simulate(w, o, c, contributions=contrib, contribution_mode="shortfall", **kw).gross


def test_the_default_contribution_mode_is_the_full_rebalance():
    c = two([100, 100, 160, 130, 90], [100, 90, 80, 100, 110])
    kw = dict(exec="close", cost=0.001, rebalance="threshold", threshold=0.05, tax_rate=0.15, contributions=deposit(c, 2, 4))
    plain, named = simulate(half(5), c, c, **kw).net, simulate(half(5), c, c, contribution_mode="rebalance", **kw).net
    assert (plain.equity == named.equity).all() and plain.ledger.equals(named.ledger)
    assert "SELL" in set(plain.ledger.side[plain.ledger.date == c.index[2]])


def test_a_shortfall_deposit_never_sells_and_fills_only_what_is_below_target():
    # A doubles: 10,000 in A, 5,000 in B; with 1,000 more, the target is 8,000 each, B is 3,000 short and takes it all
    c = two([100, 100, 200])
    r = shortfall(half(3), c, c, deposit(c, 2))
    day = r.ledger[r.ledger.date == c.index[2]]
    assert day.side.tolist() == ["BUY"] and day.ticker.tolist() == ["B"] and day.value.iloc[0] == pytest.approx(1_000)
    assert r.weights.loc[c.index[2], "A"] == pytest.approx(10_000 / 16_000) and r.trade_days == 2


def test_the_leftover_of_a_shortfall_deposit_is_split_by_the_target():
    # A at 102: 5,100 and 5,000 held; 1,000 more make 11,100, 5,550 each: gaps 450 and 550, both filled
    c = two([100, 102])
    r = shortfall(half(2), c, c, deposit(c, 1))
    assert r.ledger[r.ledger.date == c.index[1]].value.tolist() == pytest.approx([450, 550])
    # the target keeps 20% in cash: gaps 0.4 x 11,100 - 5,000... the money above the gaps goes by the weights
    w = frame([[0.4, 0.4]] * 2, cols=("A", "B"))
    r = shortfall(w, c, c, deposit(c, 1, amount=10_000.0))
    eq = 4_000 * 1.02 + 4_000 + 2_000 + 10_000
    gap = [0.4 * eq - 4_080, 0.4 * eq - 4_000]
    left = 10_000 - sum(gap)
    assert r.ledger[r.ledger.date == c.index[1]].value.tolist() == pytest.approx([gap[0] + 0.4 * left, gap[1] + 0.4 * left])


def test_the_fees_of_a_shortfall_deposit_fit_in_the_deposit():
    c = two([100, 100])
    r = shortfall(half(2), c, c, deposit(c, 1), cost=0.01)
    day = r.ledger[r.ledger.date == c.index[1]]
    assert (day.value + day.fee).sum() == pytest.approx(1_000)
    cash = r.weights["CASH"] * r.equity
    assert cash.iloc[1] == pytest.approx(cash.iloc[0])   # the deposit is spent in full, the fee included
    cm = {"min": 1.0}
    r = shortfall(half(2), c, c, deposit(c, 1), commission=cm)
    day = r.ledger[r.ledger.date == c.index[1]]
    assert day.value.tolist() == pytest.approx([499, 499]) and r.commissions == pytest.approx(4.0)
    # a deposit smaller than the minimum commission buys nothing and stays in cash
    r = shortfall(half(2), c, c, deposit(c, 1, amount=0.5), commission=cm)
    assert (r.ledger.date == c.index[0]).all() and r.equity.iloc[-1] == pytest.approx(10_000 - 2 + 0.5)


def test_the_band_still_sells_after_a_shortfall_deposit():
    # A triples: 15,000 and 5,000; the 1,000 go to B, A is still at 71%: the band trades back to 50/50
    c = two([100, 300])
    r = shortfall(half(2), c, c, deposit(c, 1), rebalance="threshold", threshold=0.05)
    day = r.ledger[r.ledger.date == c.index[1]]
    assert day.side.tolist() == ["BUY", "SELL", "BUY"] and r.weights.iloc[-1].tolist() == pytest.approx([0.5, 0.5, 0.0])
    assert r.trade_days == 2


def test_a_shortfall_deposit_waits_for_a_target_with_next_open():
    c = two([100, 100, 100])
    r = shortfall(half(3), c, c, deposit(c, 0, 2), exec="next_open", initial=0.0)
    assert r.ledger.date.tolist() == [c.index[1]] * 2 + [c.index[2]] * 2
    assert r.ledger.value.tolist() == pytest.approx([500, 500, 500, 500])


def test_a_shortfall_deposit_skips_a_ticker_without_a_price():
    c = two([100, np.nan, 100])
    r = shortfall(half(3), c, c, deposit(c, 1))
    assert r.ledger[r.ledger.date == c.index[1]].ticker.tolist() == ["B"]
    assert r.weights["CASH"].iloc[1] == pytest.approx(500 / 11_000)


def test_a_shortfall_deposit_buys_whole_shares():
    # 600 buys 1 A (300) and 3 B (100); with 1,000 more each target is 800: A is 500 short (1 share), B too (5 shares)
    c = two([300, 300])
    r = shortfall(half(2), c, c, deposit(c, 1), whole_shares=True, initial=600.0)
    assert r.ledger[r.ledger.date == c.index[1]].qty.tolist() == [1.0, 5.0]
    # with a commission of 1 the 500 of A still buy one share and the 500 of B only four
    r = shortfall(half(2), c, c, deposit(c, 1), whole_shares=True, initial=602.0, commission={"min": 1.0})
    assert r.ledger[r.ledger.date == c.index[1]].qty.tolist() == [1.0, 4.0]


def test_a_shortfall_deposit_pays_the_tax_bill_first():
    # 10% of A sold at double the cost realises 1,000, taxed 150 on the first session of 2022 out of the deposit
    c = frame([[100, 100], [200, 100], [200, 100]], cols=("A", "B"), start="2021-12-30")
    w = frame([[1.0, 0.0], [0.9, 0.1], [0.9, 0.1]], cols=("A", "B"), start="2021-12-30")
    r = simulate(w, c, c, exec="close", tax_rate=0.15, contributions=deposit(c, 2), contribution_mode="shortfall").net
    assert r.taxes.tax.iloc[0] == pytest.approx(150)
    bought = r.ledger[r.ledger.date == c.index[2]]
    assert set(bought.side) == {"BUY"} and bought.value.sum() == pytest.approx(850)


def test_the_contribution_mode_is_checked():
    c = frame([100, 100])
    with pytest.raises(ValueError, match="contribution_mode must be one of"):
        simulate(frame([1.0] * 2), c, c, contribution_mode="smart")
