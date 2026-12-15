"""Core plus sleeve in one account: band and annual transfers, monthly contributions, one tax on the sum of the two
sides, risk split and the joint bootstrap.

Hand-built prices with answers worked out by hand; no market database."""

import numpy as np
import pandas as pd
import pytest

from oq_tools.core.backtest import DAYS_PER_YEAR
from oq_tools.core.sim import simulate
from oq_tools.tactical.core_sleeve import joint_bootstrap, risk_split, simulate_account


def frame(vals, cols=("A",), start="2021-03-01"):
    idx = pd.bdate_range(start, periods=len(vals))
    return pd.DataFrame(vals, index=idx, columns=list(cols), dtype=float)


def dated(index, **cols):
    return pd.DataFrame(cols, index=index, dtype=float)


def weights(index, **cols):
    return pd.DataFrame(cols, index=index, dtype=float)


def account(core, sleeve, closes, opens=None, **kw):
    kw.setdefault("exec", "close")
    return simulate_account(core, sleeve, closes if opens is None else opens, closes, **kw)


# ------------------------------------------------------------------------------------------------ the band
def test_a_band_that_never_fires_sells_nothing():
    idx = pd.bdate_range("2021-03-01", periods=60)
    path = 100 * 1.01 ** np.arange(60)
    c = dated(idx, A=path, B=path)
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, band=0.05, tax_rate=0.15).net
    assert r.ledger.side.tolist() == ["BUY", "BUY"] and set(r.ledger.date) == {idx[0]}
    assert sorted(r.ledger.book) == ["core", "sleeve"]
    assert r.transfers.empty and (r.taxes.realized_core == 0).all() and (r.taxes.realized_sleeve == 0).all()
    assert r.share.tolist() == pytest.approx([0.3] * 60, abs=1e-12)
    assert r.unit.tolist() == pytest.approx((1.01 ** np.arange(60)).tolist())  # no contribution: the equity itself
    assert r.equity.tolist() == pytest.approx(10_000 * 1.01 ** np.arange(60), rel=1e-12)


def test_a_drift_inside_the_band_sells_nothing():
    # B climbs 20% in a straight line: the sleeve ends at 3,600 / 10,600 = 0.3396, inside 0.30 ± 0.05
    idx = pd.bdate_range("2021-03-01", periods=40)
    c = dated(idx, A=100.0, B=np.linspace(100, 120, 40))
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, band=0.05, tax_rate=0.15).net
    assert r.share.iloc[-1] == pytest.approx(0.36 / 1.06)
    assert "SELL" not in set(r.ledger.side) and r.transfers.empty


def test_the_band_fires_and_the_tax_falls_only_on_the_realized_gain():
    idx = pd.bdate_range("2020-12-01", "2021-01-29")
    b = np.where(idx < "2020-12-15", 100.0, 200.0)
    c = dated(idx, A=100.0, B=b)
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, band=0.05, tax_rate=0.15)
    net, gross = r.net, r.gross
    # 2020-12-15: sleeve 6,000 of 13,000 (0.4615): 2,100 leave it (10.5 B, gain 1,050) and buy 21 A
    assert net.transfers.date.tolist() == [pd.Timestamp("2020-12-15")]
    assert net.transfers.amount.tolist() == [pytest.approx(2100)]
    assert net.transfers.share.iloc[0] == pytest.approx(6000 / 13000)
    sells = net.ledger[net.ledger.side == "SELL"]
    assert sells.iloc[0].qty == pytest.approx(10.5) and sells.iloc[0].pnl == pytest.approx(1050)
    assert sells.iloc[0].book == "sleeve"
    buys = net.ledger[(net.ledger.date == "2020-12-15") & (net.ledger.side == "BUY")]
    assert buys.iloc[0].book == "core" and buys.iloc[0].qty == pytest.approx(21)
    assert net.share.loc["2020-12-15"] == pytest.approx(0.3)
    # 2021-01-04: the tax of 2020 (157.50) is paid by the sleeve, the only side with a gain: 0.7875 B sold
    t = net.taxes.set_index("year")
    assert t.loc[2020, ["realized_core", "realized_sleeve", "tax"]].tolist() == pytest.approx([0, 1050, 157.5])
    assert not t.loc[2020, "pending"] and t.loc[2021, "pending"]
    assert t.loc[2021, "realized_sleeve"] == pytest.approx(78.75) and t.loc[2021, "tax"] == pytest.approx(11.8125)
    assert net.equity.iloc[-1] == pytest.approx(12_842.5)
    # at the end: 18.7125 B bought at 100 and worth 200: the unrealized gain 1,871.25 and the year's 78.75 are taxed
    assert net.liquidation_after_tax == pytest.approx(12_842.5 - 0.15 * (78.75 + 1871.25))
    assert gross.equity.iloc[-1] == pytest.approx(13_000) and gross.liquidation_after_tax == pytest.approx(13_000)
    assert gross.taxes.tax.sum() == 0 and len(gross.transfers) == 1


def test_an_unrealized_gain_pays_no_tax_on_the_way():
    idx = pd.bdate_range("2021-06-01", "2022-12-30")
    n = len(idx)
    c = dated(idx, A=np.linspace(100, 150, n), B=np.linspace(100, 120, n))
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, transfer="never", tax_rate=0.15)
    assert (r.net.taxes.tax == 0).all() and r.net.ledger.side.eq("BUY").all()
    assert r.net.equity.tolist() == pytest.approx(r.gross.equity.tolist())
    gain = 70 * (150 - 100) + 30 * (120 - 100)
    assert r.net.liquidation_after_tax == pytest.approx(r.net.equity.iloc[-1] - 0.15 * gain)


def test_the_tax_is_on_the_sum_of_the_two_sides():
    # core 50/50 in A and C, sleeve in S1 then S2. A quadruples and the core rebalances on 2021-10-01 (gain 2,812.50);
    # the sleeve sells S1 at a loss of 1,000 on 2021-10-15: the tax is 15% of 1,812.50, paid by the core
    idx = pd.bdate_range("2021-09-01", "2022-01-31")
    c = dated(idx, A=np.where(idx < "2021-10-01", 100.0, 400.0), C=100.0, S2=100.0,
              S1=np.where(idx < "2021-10-01", 100.0, 80.0))
    w = weights(idx, S1=np.where(idx < "2021-10-15", 1.0, 0.0), S2=np.where(idx < "2021-10-15", 0.0, 1.0))
    r = account({"A": 0.5, "C": 0.5}, w, c, target=0.5, transfer="never", core_band=0.05, tax_rate=0.15).net
    t = r.taxes.set_index("year")
    assert t.loc[2021, ["realized_core", "realized_sleeve"]].tolist() == pytest.approx([2812.5, -1000])
    assert t.loc[2021, "tax"] == pytest.approx(0.15 * 1812.5)
    sleeve_sells = r.ledger[(r.ledger.book == "sleeve") & (r.ledger.side == "SELL")]
    assert sleeve_sells.ticker.tolist() == ["S1"] and sleeve_sells.pnl.tolist() == [pytest.approx(-1000)]
    jan3 = r.ledger[r.ledger.date == "2022-01-03"]
    assert set(jan3.book) == {"core"}  # the sleeve has no positive result: it pays nothing
    assert r.equity.iloc[-1] == pytest.approx(12_500 - 0.15 * 1812.5 + 4000)


def test_a_loss_in_the_sum_pays_nothing():
    idx = pd.bdate_range("2021-12-01", "2022-01-10")
    c = dated(idx, A=100.0, B=np.where(idx < "2021-12-10", 100.0, 50.0), D=100.0)
    w = weights(idx, B=np.where(idx < "2021-12-15", 1.0, 0.0), D=np.where(idx < "2021-12-15", 0.0, 1.0))
    r = account({"A": 1}, w, c, target=0.3, transfer="never", tax_rate=0.15).net
    assert r.taxes.set_index("year").loc[2021, ["realized_sleeve", "tax"]].tolist() == pytest.approx([-1500, 0])
    assert r.equity.iloc[-1] == pytest.approx(7000 + 1500)


# ------------------------------------------------------------------------------------------ contributions
def _contrib_prices(b):
    idx = pd.bdate_range("2021-01-04", "2021-03-31")
    return idx, dated(idx, A=100.0, B=np.where(idx < "2021-01-11", 100.0, b))


def test_the_contribution_goes_to_the_side_below_target():
    idx, c = _contrib_prices(50.0)
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, transfer="never", contrib=1000).net
    feb = r.ledger[r.ledger.date == "2021-02-01"]
    # tot = 1,500 + 7,000 + 1,000; the sleeve is 1,350 short and the core above its own target: all 1,000 go to B
    assert feb.book.tolist() == ["sleeve"] and feb.qty.tolist() == [pytest.approx(20)]
    mar = r.ledger[r.ledger.date == "2021-03-01"]  # 2,500 / 7,000 / +1,000: 650 to the sleeve and 350 to the core
    assert dict(zip(mar.book, mar.qty)) == {"sleeve": pytest.approx(13), "core": pytest.approx(3.5)}
    assert r.flows[r.flows != 0].to_dict() == {pd.Timestamp("2021-02-01"): 1000, pd.Timestamp("2021-03-01"): 1000}
    assert r.unit.loc["2021-02-01"] == pytest.approx(r.unit.loc["2021-01-29"])  # the money in is not a return
    assert r.equity.loc["2021-02-01"] - r.equity.loc["2021-01-29"] == pytest.approx(1000)


def test_the_contribution_goes_to_the_core_when_the_sleeve_is_above_target():
    idx, c = _contrib_prices(200.0)
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, transfer="never", contrib=1000).net
    feb = r.ledger[r.ledger.date == "2021-02-01"]
    assert feb.book.tolist() == ["core"] and feb.qty.tolist() == [pytest.approx(10)]


def test_a_fixed_contribution_follows_the_target():
    idx, c = _contrib_prices(50.0)
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, transfer="never", contrib=1000,
                contrib_mode="fixed").net
    feb = r.ledger[r.ledger.date == "2021-02-01"]
    assert dict(zip(feb.book, feb.qty)) == {"sleeve": pytest.approx(6), "core": pytest.approx(7)}  # 300 / 50, 700 / 100


def test_the_core_share_of_a_contribution_goes_to_the_ticker_that_is_short():
    idx = pd.bdate_range("2021-01-04", "2021-03-31")
    up = np.where(idx < "2021-01-11", 100.0, 200.0)
    c = dated(idx, A=up, C=100.0, B=up)
    r = account({"A": 0.5, "C": 0.5}, weights(idx, B=1.0), c, target=0.3, transfer="never", contrib=1000).net
    feb = r.ledger[r.ledger.date == "2021-02-01"]
    assert feb.ticker.tolist() == ["C"] and feb.qty.tolist() == [pytest.approx(10)]


def test_a_contribution_with_no_sleeve_or_all_sleeve():
    idx, c = _contrib_prices(50.0)
    w = weights(idx, B=1.0)
    core_only = account({"A": 1}, w, c, target=0, contrib=1000).net
    assert set(core_only.ledger[core_only.ledger.date == "2021-02-01"].book) == {"core"}
    sleeve_only = account({"A": 1}, w, c, target=1, contrib=1000).net
    assert set(sleeve_only.ledger[sleeve_only.ledger.date == "2021-02-01"].book) == {"sleeve"}


def test_money_that_comes_in_before_the_sleeve_has_positions_waits_in_cash():
    idx = pd.bdate_range("2021-01-27", periods=8)  # 2021-02-01 is the 4th session
    c = dated(idx, A=100.0, B=100.0)
    w = weights(idx, B=np.where(idx < "2021-02-03", 0.0, 1.0))
    r = account({"A": 1}, w, c, target=0.5, transfer="never", contrib=1000, exec="next_open").net
    feb = r.ledger[r.ledger.date == "2021-02-01"]
    assert set(feb.book) == {"core"}  # the sleeve has nothing to buy into: the 500 it got stay in cash
    assert r.sleeve.loc["2021-02-01"] == pytest.approx(5500)


# ------------------------------------------------------------------------------------ identities and modes
def _panel(seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2021-03-01", periods=380)  # crosses the end of the year
    c = dated(idx, A=100 * np.exp(np.cumsum(rng.normal(0.0005, 0.02, 380))),
              B=100 * np.exp(np.cumsum(rng.normal(0.0003, 0.015, 380))),
              C=100 * np.exp(np.cumsum(rng.normal(0.0002, 0.01, 380))))
    o = c * (1 + rng.normal(0, 0.004, c.shape))
    w = pd.DataFrame(0.0, idx, ["A", "B", "C"])
    for i in range(0, 380, 40):
        v = rng.random(3)
        w.iloc[i:] = v / v.sum() * rng.choice([1.0, 0.7])
    return w, o, c


@pytest.mark.parametrize("ex", ["close", "next_open"])
def test_all_in_the_sleeve_is_the_simulator(ex):
    w, o, c = _panel()
    ref = simulate(w, o, c, exec=ex, cost=0.0005, min_change=0.05, tax_rate=0.15, rebalance="on_change")
    r = simulate_account({"A": 1}, w, o, c, target=1, exec=ex, cost=0.0005, min_change=0.05, tax_rate=0.15,
                         core_band=0.05, contrib_mode="fixed")
    assert r.net.equity.tolist() == pytest.approx(ref.net.equity.tolist(), rel=1e-12)
    assert r.net.liquidation_after_tax == pytest.approx(ref.net.liquidation_after_tax, rel=1e-12)
    assert r.net.taxes.tax.sum() == pytest.approx(ref.net.taxes.tax.sum(), rel=1e-12) and ref.net.taxes.tax.sum() > 0
    led = r.net.ledger.drop(columns="book").reset_index(drop=True)
    pd.testing.assert_frame_equal(led, ref.net.ledger, check_exact=False, rtol=1e-12, check_dtype=False)
    assert r.gross.liquidation_after_tax == pytest.approx(ref.gross.liquidation_after_tax, rel=1e-12)
    assert (r.net.ledger.book == "sleeve").all()


def test_all_in_the_core_is_buy_and_hold():
    w, o, c = _panel()
    core = {"A": 0.5, "B": 0.3, "C": 0.2}
    r = simulate_account(core, w, o, c, target=0, exec="next_open").net
    path = sum(wt * c[t] / c[t].iloc[0] for t, wt in core.items())
    assert r.equity.tolist() == pytest.approx((10_000 * path).tolist(), rel=1e-12)
    assert len(r.ledger) == 3 and set(r.ledger.date) == {c.index[0]} and r.transfers.empty
    assert (r.sleeve == 0).all()


def test_the_core_weights_are_normalized():
    w, o, c = _panel()
    a = simulate_account({"A": 2, "B": 1}, w, o, c, target=0).net.equity
    b = simulate_account({"A": 2 / 3, "B": 1 / 3}, w, o, c, target=0).net.equity
    assert a.tolist() == pytest.approx(b.tolist())


def test_the_annual_transfer_waits_for_the_first_session_of_the_year():
    idx = pd.bdate_range("2021-11-01", "2022-01-31")
    c = dated(idx, A=100.0, B=np.where(idx < "2021-11-15", 100.0, 200.0))
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, transfer="annual").net
    assert r.transfers.date.tolist() == [pd.Timestamp("2022-01-03")]
    assert r.share.loc["2021-12-31"] == pytest.approx(6000 / 13000)  # far from the target all of December
    assert r.share.loc["2022-01-03"] == pytest.approx(0.3, abs=1e-12)


def test_the_annual_transfer_does_nothing_when_the_share_is_at_the_target():
    idx = pd.bdate_range("2021-11-01", "2022-01-31")
    r = account({"A": 1}, weights(idx, B=1.0), dated(idx, A=100.0, B=100.0), target=0.3, transfer="annual").net
    assert r.transfers.empty


def test_the_monthly_transfer_fires_on_the_first_session_of_each_month():
    idx = pd.bdate_range("2021-11-01", "2022-01-31")
    c = dated(idx, A=100.0, B=np.where(idx < "2021-11-15", 100.0, 200.0))
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, transfer="monthly").net
    # 2021-11-01 is a first of month but the first session (no month change); January is already at the target
    assert r.transfers.date.tolist() == [pd.Timestamp("2021-12-01")]
    assert r.share.loc["2021-11-30"] == pytest.approx(6000 / 13000)
    assert r.share.loc["2021-12-01"] == pytest.approx(0.3, abs=1e-12)


def test_a_side_contribution_buys_the_core_at_its_weights():
    idx = pd.bdate_range("2021-01-04", "2021-03-31")
    up = np.where(idx < "2021-01-11", 100.0, 200.0)
    c = dated(idx, A=up, C=100.0, B=up)
    r = account({"A": 0.5, "C": 0.5}, weights(idx, B=1.0), c, target=0.3, transfer="never", contrib=1000,
                contrib_mode="side").net
    feb = r.ledger[r.ledger.date == "2021-02-01"]
    # 7,000 A / 3,500 C / 6,000 B + 1,000: the sleeve is over 30%, so all 1,000 go to the core at 50/50, not to the short C
    assert dict(zip(feb.ticker, feb.qty)) == {"A": pytest.approx(2.5), "C": pytest.approx(5)}


def test_a_side_contribution_splits_by_the_shortfall_of_the_two_sides():
    idx, c = _contrib_prices(50.0)
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, transfer="never", contrib=1000, contrib_mode="side").net
    mar = r.ledger[r.ledger.date == "2021-03-01"]  # as the bucket shortfall with one core ticker: 650 / 350
    assert dict(zip(mar.book, mar.qty)) == {"sleeve": pytest.approx(13), "core": pytest.approx(3.5)}


def test_a_sleeve_below_the_target_is_topped_up_from_the_core():
    idx = pd.bdate_range("2021-03-01", periods=10)
    c = dated(idx, A=100.0, B=np.where(idx < "2021-03-05", 100.0, 50.0))
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, band=0.05).net
    # 1,500 of 8,500 (0.176): the sleeve needs 1,050, the core sells 10.5 A and the sleeve buys 21 B
    assert r.transfers.amount.tolist() == [pytest.approx(-1050)]
    assert r.share.iloc[-1] == pytest.approx(0.3)
    assert r.ledger[r.ledger.side == "SELL"].book.tolist() == ["core"]


def test_the_core_band_rebalances_on_the_first_session_of_the_month():
    idx = pd.bdate_range("2021-01-04", "2021-03-31")
    c = dated(idx, A=np.where(idx < "2021-01-12", 100.0, 200.0), C=100.0, B=100.0)
    w = weights(idx, B=1.0)
    r = account({"A": 0.5, "C": 0.5}, w, c, target=0, core_band=0.05).net
    sells = r.ledger[r.ledger.side == "SELL"]
    assert sells.date.tolist() == [pd.Timestamp("2021-02-01")] and sells.ticker.tolist() == ["A"]
    cv = r.ledger.groupby("ticker").qty.sum()
    assert r.equity.loc["2021-02-01"] == pytest.approx(15_000)
    assert sells.qty.iloc[0] * 200 == pytest.approx(2500)  # from 10,000 / 5,000 to 7,500 / 7,500
    assert cv["C"] == pytest.approx(50 + 25)
    quiet = account({"A": 0.5, "C": 0.5}, w, c, target=0).net  # no band: never rebalanced
    assert "SELL" not in set(quiet.ledger.side)
    inside = account({"A": 0.5, "C": 0.5}, w, c, target=0, core_band=0.5).net  # drift of 0.167 < 0.5
    assert "SELL" not in set(inside.ledger.side)


def test_a_curve_as_the_sleeve():
    idx = pd.bdate_range("2021-03-01", periods=30)
    curve = pd.Series(100 * 1.003 ** np.arange(30), idx, name="S")
    c = dated(idx, A=100.0)
    full = account({"A": 1}, curve, c, target=1).net
    assert full.equity.tolist() == pytest.approx((10_000 * curve / curve.iloc[0]).tolist())
    part = account({"A": 1}, curve, c, target=0.3, band=0.5).net
    assert part.sleeve.tolist() == pytest.approx((3000 * curve / curve.iloc[0]).tolist())
    assert set(part.ledger[part.ledger.book == "sleeve"].ticker) == {"S"}
    unnamed = account({"A": 1}, curve.rename(None), c, target=1).net
    assert set(unnamed.ledger.ticker) == {"SLEEVE"}


def test_next_open_buys_the_sleeve_at_the_open_of_the_next_session():
    idx = pd.bdate_range("2021-03-01", periods=4)
    c, o = dated(idx, B=[100, 110, 121, 121]), dated(idx, B=[100, 105, 115, 121])
    r = account({"B": 1}, weights(idx, B=1.0), c, opens=o, target=1, exec="next_open").net
    assert r.equity.iloc[:2].tolist() == pytest.approx([10_000, 10_000 * 110 / 105])
    assert r.ledger.price.tolist() == [105] and r.ledger.date.tolist() == [idx[1]]


def test_a_ticker_on_both_sides_has_one_average_cost_per_side():
    idx = pd.bdate_range("2021-03-01", periods=5)
    c = dated(idx, A=[100, 100, 200, 200, 200])
    r = account({"A": 1}, weights(idx, A=1.0), c, target=0.5, band=0.05).net
    assert r.ledger.groupby("book").ticker.nunique().tolist() == [1, 1]
    assert r.equity.iloc[-1] == pytest.approx(20_000 - 0)


def test_a_zero_open_falls_back_to_the_close():
    idx = pd.bdate_range("2021-03-01", periods=4)
    c, o = dated(idx, B=[100, 110, 121, 121]), dated(idx, B=[100, 0, 115, 121])
    r = account({"B": 1}, weights(idx, B=1.0), c, opens=o, target=1, exec="next_open").net
    assert r.ledger.price.tolist() == [110]


# ----------------------------------------------------------------------------------------------------- irr
def test_irr_without_contributions_or_tax_is_the_growth_rate():
    idx = pd.to_datetime(["2020-01-01", "2020-07-01", "2022-01-01"])
    c = dated(idx, A=[100, 110, 121])
    r = account({"A": 1}, weights(idx, A=1.0), c, target=0).net
    years = (idx[-1] - idx[0]).days / DAYS_PER_YEAR
    assert r.irr() == pytest.approx(1.21 ** (1 / years) - 1, abs=1e-9)


def test_irr_with_flat_prices_and_contributions_is_zero():
    idx = pd.bdate_range("2021-01-04", "2021-06-30")
    c = dated(idx, A=100.0, B=100.0)
    r = account({"A": 1}, weights(idx, B=1.0), c, target=0.3, contrib=500).net
    assert r.irr() == pytest.approx(0, abs=1e-9)
    assert r.liquidation_after_tax == pytest.approx(10_000 + 500 * 5)
    assert r.initial == 10_000


# ------------------------------------------------------------------------------------------- risk split
def test_risk_split_of_a_sleeve_that_doubles_the_core():
    rng = np.random.default_rng(1)
    core = pd.Series(rng.normal(0, 0.01, 400), pd.bdate_range("2021-01-04", periods=400))
    f = 0.3
    out = risk_split(core, 2 * core, f)
    assert out["corr"] == pytest.approx(1) and out["beta"] == pytest.approx(2)
    assert out["risk_share"] == pytest.approx(2 * f / (1 + f))
    assert out["vol"] == pytest.approx((1 + f) * core.std() * np.sqrt(252))
    assert out["corr_down"] == pytest.approx(1) and out["corr_worst5"] == pytest.approx(1)


def test_risk_split_of_uncorrelated_sides():
    sign = np.array([1, 1, -1, -1] * 50, dtype=float)
    other = np.array([1, -1, 1, -1] * 50, dtype=float)
    idx = pd.bdate_range("2021-01-04", periods=200)
    out = risk_split(pd.Series(0.01 * sign, idx), pd.Series(0.01 * other, idx), 0.3)
    assert out["corr"] == pytest.approx(0, abs=1e-12) and out["beta"] == pytest.approx(0, abs=1e-12)
    assert out["risk_share"] == pytest.approx(0.09 / (0.49 + 0.09))


def test_risk_split_uses_the_common_days_and_has_no_share_without_variance():
    idx = pd.bdate_range("2021-01-04", periods=10)
    flat = pd.Series(0.001, idx)
    out = risk_split(flat, flat.iloc[2:], 0.2)
    assert np.isnan(out["risk_share"]) and np.isnan(out["beta"]) and out["vol"] == 0


# ------------------------------------------------------------------------------------ joint bootstrap
def _const(a, b, n=300):
    idx = pd.bdate_range("2015-01-05", periods=n)
    return pd.Series(a, idx), pd.Series(b, idx)


def test_the_bootstrap_of_constant_returns_is_deterministic():
    a, b = 0.0004, 0.001
    core, sleeve = _const(a, b)
    out = joint_bootstrap(core, sleeve, shares=(0.0, 0.2, 0.5), years=2, paths=5, band=None)
    L = 2 * 252
    assert len(out) == 15 and list(out.columns) == ["share", "path", "final", "max_dd", "beats_core", "sleeve_final"]
    for f, g in out.groupby("share"):
        assert g.final.tolist() == pytest.approx([10_000 * ((1 - f) * (1 + a) ** L + f * (1 + b) ** L)] * 5)
        assert (g.max_dd == 0).all()
    assert not out[out.share == 0].beats_core.any() and out[out.share > 0].beats_core.all()
    assert out[out.share == 0.5].sleeve_final.iloc[0] == pytest.approx(
        0.5 * (1 + b) ** L / (0.5 * (1 + a) ** L + 0.5 * (1 + b) ** L))


def test_a_sleeve_that_pays_the_shift_is_the_core():
    a, b = 0.0004, 0.001
    core, sleeve = _const(a, b)
    out = joint_bootstrap(core, sleeve, shares=(0.0, 0.3), years=1, paths=3, band=None, shift=b - a)
    base = out[out.share == 0].final.iloc[0]
    assert out[out.share == 0.3].final.tolist() == pytest.approx([base] * 3)
    assert out[out.share == 0.3].sleeve_final.tolist() == pytest.approx([0.3] * 3)
    worse = joint_bootstrap(core, sleeve, shares=(0.3,), years=1, paths=3, band=None, shift=0.01)
    assert not worse.beats_core.any()  # the base (share 0) is computed even when it is not asked for


def test_the_bootstrap_band_pulls_the_share_back():
    core, sleeve = _const(0.0, 0.002)
    out = joint_bootstrap(core, sleeve, shares=(0.3,), years=2, paths=4, band=0.02)
    assert ((out.sleeve_final - 0.3).abs() <= 0.02 + 1e-12).all()
    free = joint_bootstrap(core, sleeve, shares=(0.3,), years=2, paths=4, band=None)
    assert (out.sleeve_final < free.sleeve_final).all()


def test_the_bootstrap_contribution_goes_to_the_side_below_target():
    core, sleeve = _const(0.0, 0.0)
    L, every = 252, 21
    out = joint_bootstrap(core, sleeve, shares=(0.0, 0.3, 1.0), years=1, paths=3, band=None, contrib=1000,
                          every=every)
    assert out.final.tolist() == pytest.approx([10_000 + 1000 * (L // every)] * 9)
    assert out[out.share == 0.3].sleeve_final.tolist() == pytest.approx([0.3] * 3)  # the shortfall splits it right
    assert out[out.share == 1.0].sleeve_final.tolist() == [1.0] * 3


def test_the_bootstrap_is_repeatable_and_paired():
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2015-01-05", periods=400)
    core, sleeve = pd.Series(rng.normal(0, 0.01, 400), idx), pd.Series(rng.normal(0, 0.02, 400), idx)
    kw = dict(shares=(0.0, 0.3), years=1, paths=20, seed=4)
    one, two = joint_bootstrap(core, sleeve, **kw), joint_bootstrap(core, sleeve, **kw)
    pd.testing.assert_frame_equal(one, two)
    assert len(one) == 40 and one.path.nunique() == 20
    base = one[one.share == 0]
    assert (one[one.share == 0.3].beats_core.to_numpy() == (one[one.share == 0.3].final.to_numpy()
                                                            > base.final.to_numpy())).all()
    assert (base.max_dd <= 0).all() and (base.max_dd < 0).any()
    other = joint_bootstrap(core, sleeve, **{**kw, "seed": 5})
    assert not other.final.equals(one.final)


# ----------------------------------------------------------------------------------------- validation
def _ok():
    idx = pd.bdate_range("2021-03-01", periods=20)
    return idx, dated(idx, A=100.0, B=100.0)


@pytest.mark.parametrize("kw, msg", [
    ({"target": 1.5}, "target must be in"),
    ({"target": -0.1}, "target must be in"),
    ({"transfer": "weekly"}, "transfer must be one of"),
    ({"contrib_mode": "x"}, "contrib_mode must be one of"),
    ({"exec": "open"}, "exec must be one of"),
    ({"band": 0}, "band must be > 0"),
    ({"contrib": -1}, "contrib must be >= 0"),
    ({"core_band": 0}, "core_band must be > 0"),
    ({"initial": 0}, "initial must be > 0"),
])
def test_an_account_with_bad_parameters_is_refused(kw, msg):
    idx, c = _ok()
    with pytest.raises(ValueError, match=msg):
        simulate_account({"A": 1}, weights(idx, B=1.0), c, c, **{"target": 0.3, **kw})


@pytest.mark.parametrize("core, msg", [({}, "core is empty"), ({"A": 0}, "core weights must be > 0"),
                                       ({"A": -1, "B": 2}, "core weights must be > 0")])
def test_a_bad_core_is_refused(core, msg):
    idx, c = _ok()
    with pytest.raises(ValueError, match=msg):
        simulate_account(core, weights(idx, B=1.0), c, c, target=0.3)


def test_a_ticker_missing_from_the_prices_is_named():
    idx, c = _ok()
    with pytest.raises(ValueError, match="Z.*opens and closes"):
        simulate_account({"Z": 1}, weights(idx, B=1.0), c, c, target=0.3)
    with pytest.raises(ValueError, match="Y.*opens and closes"):
        simulate_account({"A": 1}, weights(idx, Y=1.0), c, c, target=0.3)
    with pytest.raises(ValueError, match="B.*opens and closes"):
        simulate_account({"A": 1}, weights(idx, B=1.0), c[["A"]], c, target=0.3)


def test_a_missing_close_inside_the_period_says_where_to_start():
    idx = pd.bdate_range("2021-03-01", periods=10)
    late = dated(idx, A=100.0, B=[np.nan] * 3 + [100.0] * 7)
    with pytest.raises(ValueError, match=r"B has no close on 2021-03-01; start on or after 2021-03-04"):
        simulate_account({"A": 1}, weights(idx, B=1.0), late, late, target=0.3)
    with pytest.raises(ValueError, match=r"A has no close on 2021-03-01; start on or after 2021-03-04"):
        simulate_account({"A": 1}, weights(idx, A=1.0), late.rename(columns={"A": "B", "B": "A"}),
                         late.rename(columns={"A": "B", "B": "A"}), target=0.3)
    ok = simulate_account({"A": 1}, weights(idx, B=1.0), late, late, target=0.3, start="2021-03-04", exec="close")
    assert len(ok.net.equity) == 7


def test_a_ticker_with_no_close_at_all_is_said_so():
    idx = pd.bdate_range("2021-03-01", periods=5)
    c = dated(idx, A=100.0, B=np.nan)
    with pytest.raises(ValueError, match="B has no close on 2021-03-01; it has no close at all"):
        simulate_account({"A": 1}, weights(idx, B=1.0), c, c, target=0.3)


def test_a_missing_close_of_a_ticker_the_sleeve_is_not_holding_is_fine():
    idx = pd.bdate_range("2021-03-01", periods=10)
    c = dated(idx, A=100.0, B=100.0, D=[np.nan] * 5 + [100.0] * 5)
    w = weights(idx, B=np.where(np.arange(10) < 5, 1.0, 0.0), D=np.where(np.arange(10) < 5, 0.0, 1.0))
    assert len(simulate_account({"A": 1}, w, c, c, target=0.3, exec="close").net.equity) == 10


def test_a_curve_cannot_take_the_name_of_a_price_column():
    idx, c = _ok()
    with pytest.raises(ValueError, match="already a column"):
        simulate_account({"A": 1}, pd.Series(100.0, idx, name="B"), c, c, target=0.3)


def test_the_sleeve_weights_are_checked_like_in_the_simulator():
    idx, c = _ok()
    with pytest.raises(ValueError, match="sum of weights > 1"):
        simulate_account({"A": 1}, weights(idx, B=0.8, A=0.8), c, c, target=0.3)


@pytest.mark.parametrize("kw, msg", [
    ({"shares": (0.2, 1.5)}, "shares must be in"), ({"years": 0}, "years must be >= 1"),
    ({"paths": 0}, "paths must be >= 1"), ({"every": 0}, "every must be >= 1"),
    ({"band": 0.0}, "band must be > 0"), ({"block": 0.5}, "block must be >= 1"),
])
def test_a_bad_bootstrap_is_refused(kw, msg):
    core, sleeve = _const(0.0, 0.0)
    with pytest.raises(ValueError, match=msg):
        joint_bootstrap(core, sleeve, **kw)


def test_a_bootstrap_needs_two_common_days():
    core, sleeve = _const(0.0, 0.0, n=5)
    with pytest.raises(ValueError, match="at least 2 common days"):
        joint_bootstrap(core.iloc[:1], sleeve)
