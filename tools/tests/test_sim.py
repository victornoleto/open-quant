"""Share-based simulator: execution at the close or the next open, rebalancing rules, costs and the yearly tax.

Hand-built prices; no market database."""

import numpy as np
import pandas as pd
import pytest

from oq_tools.core.sim import simulate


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
