"""Rules of study brazil/001, offline: synthetic prices, hand-computed conversions, the verdicts at the edges of their bars."""

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402


def bars(prices, start="2020-01-02", div=None, opens=None):
    i = pd.bdate_range(start, periods=len(prices))
    p = pd.Series(prices, i, dtype=float)
    return pd.DataFrame({"o": p if opens is None else pd.Series(opens, i, dtype=float), "c": p, "div": 0.0 if div is None else pd.Series(div, i, dtype=float)})


def ptax(rates, start="2020-01-02"):
    return pd.Series(rates, pd.bdate_range(start, periods=len(rates)), dtype=float)


# ---- the exchange arithmetic -----------------------------------------------------------------------------

def test_the_iof_follows_the_date_of_the_order():
    assert C.iof_at("2020-06-01") == 0.0038 and C.iof_at("2025-05-22") == 0.0038
    assert C.iof_at("2025-05-23") == 0.011 and C.iof_at("2026-01-02") == 0.011


def test_the_iof_raises_before_the_first_row_of_the_schedule():
    with pytest.raises(ValueError, match="no IOF rate in force on 2010-01-04"):
        C.iof_at("2010-01-04")
    assert C.iof_at("2010-01-04", [{"from": "2000-01-01", "rate": 0.02}]) == 0.02


def test_to_usd_and_to_brl_apply_spread_and_iof_to_the_ptax_conversion():
    assert C.to_usd(10_000, 5.0, 0.01, 0.0038) == pytest.approx(2_000 * 0.99 * 0.9962)
    assert C.to_brl(2_000, 5.0, 0.01, 0.0038) == pytest.approx(10_000 * 0.99 * 0.9962)
    assert C.to_brl(C.to_usd(10_000, 5.0, 0.0, 0.0), 5.0, 0.0, 0.0) == pytest.approx(10_000)


def test_brl_value_pays_the_tax_in_reais_outside_the_exchange():
    # 2,000 USD before the tax, 1,900 after (the tax is 100 USD = 500 BRL at 5.0): 2,000 x 5 x 0.99 x 0.9962 less 500
    assert C.brl_value(2_000, 1_900, 5.0, 0.01, 0.0038) == pytest.approx(10_000 * 0.99 * 0.9962 - 500)
    assert C.brl_value(2_000, 2_000, 5.0, 0.0, 0.0) == pytest.approx(10_000)


def test_check_gaps_raises_with_the_date_of_a_hole():
    s = pd.Series(1.0, pd.to_datetime(["2020-01-01", "2020-01-03", "2020-02-10"]))
    with pytest.raises(ValueError, match="hole of 38 days ending on 2020-02-10"):
        C.check_gaps(s, "PTAX", "2020-01-01", "2020-03-01")
    C.check_gaps(s, "PTAX", "2020-01-01", "2020-01-31")


def test_month_firsts_takes_the_first_business_day_of_each_month():
    p = ptax([5.0] * 90)                                     # 2020-01-02 .. 2020-05-06 (business days)
    got = C.month_firsts(p, "2020-02", "2020-04")
    assert [d.strftime("%Y-%m-%d") for d in got] == ["2020-02-03", "2020-03-02", "2020-04-01"]


# ---- one path --------------------------------------------------------------------------------------------

def zero(**kw):
    return {"spread": 0.0, "cost": 0.0, "commission": None, "dividend_tax": 0.0, "tax_rate": 0.0, "iof": None, "iof_return": 0.0, **kw}


def test_the_b3_path_with_no_cost_and_no_tax_is_the_price_ratio_of_one_lump_sum():
    b = bars([100, 100, 110, 120, 150])
    r = C.run_path("B3_IVVB11", b, ptax([5.0] * 5), b.index[0], b.index[-1], tax_rate=0.0, cost=0.0)
    # decided on day 0, bought at the open of day 1 (100): 100 shares, worth 150 on the last close
    assert C.final_brl(r) == pytest.approx(15_000) and C.irr(r) > 0
    assert r.paid == [(b.index[0], 10_000.0)]


def test_a_foreign_path_pays_the_exchange_on_the_way_in_and_out():
    b = bars([100.0] * 6)
    p = ptax([5.0] * 6)
    r = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], spread=0.01, cost=0.0, commission=None, dividend_tax=0.0, tax_rate=0.0, iof_return=0.0038)
    first = C.iof_at(b.index[0])
    expected = 10_000 * (1 - 0.01) * (1 - first) * (1 - 0.01) * (1 - 0.0038)
    assert C.final_brl(r) == pytest.approx(expected) and r.foreign and r.iof_in == [first]


def test_the_exchange_multiplier_scales_spread_iof_and_commission():
    b = bars([100.0] * 6)
    p = ptax([5.0] * 6)
    one = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], tax_rate=0.0)
    two = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], tax_rate=0.0, mult=2.0)
    assert two.spread == 2 * one.spread and two.iof_in == [2 * one.iof_in[0]] and two.iof_out == pytest.approx(2 * one.iof_out)
    assert two.res.gross.commissions == pytest.approx(2 * one.res.gross.commissions)


def test_the_tax_is_15_percent_of_the_gain_in_reais_the_exchange_rate_included():
    # a flat dollar price and a dollar that goes from 4 to 5: the reais gain is the whole gain, the tax is 15% of it, paid in reais
    b = bars([100.0] * 6)
    p = ptax([4.0, 4.0, 4.0, 5.0, 5.0, 5.0])
    r = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], **zero())
    free = C.final_brl(r, net=False)
    taxed = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], **{**zero(), "tax_rate": 0.15})
    assert free == pytest.approx(12_500) and C.tax_brl(taxed) == pytest.approx(0.15 * 2_500)
    assert C.final_brl(taxed) == pytest.approx(12_500 - 375) and C.final_brl(taxed, net=False) == pytest.approx(12_500)


def test_a_loss_in_reais_pays_no_tax_even_with_a_gain_in_dollars():
    b = bars([100.0, 100, 100, 110, 110, 110])
    p = ptax([5.0, 5.0, 5.0, 4.0, 4.0, 4.0])             # 10% more dollars, 20% fewer reais per dollar
    r = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], **{**zero(), "tax_rate": 0.15})
    assert C.tax_brl(r) == 0.0 and C.final_brl(r) < 10_000


def test_the_dividend_is_withheld_credited_and_reinvested_at_the_ex_date():
    b = bars([100.0] * 8, div=[0, 0, 0, 2, 0, 0, 0, 0])
    p = ptax([5.0] * 8)
    r = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], **{**zero(), "dividend_tax": 0.30})
    sim = r.res.gross
    # 2,000 USD buy 20 shares at 100; the dividend of 2 USD a share is 40 USD gross, 28 USD after the withholding, which buys 0.28 more shares
    assert sim.dividends == pytest.approx(40) and sim.dividends_withheld == pytest.approx(12)
    assert C.final_brl(r, net=False) == pytest.approx((2_000 + 28) * 5)
    assert sim.ledger.qty.round(6).tolist() == [20.0, 0.28]


def test_the_accumulating_funds_have_no_dividend_leg():
    b = bars([100.0] * 5, div=[0, 0, 5, 0, 0])
    r = C.run_path("IBKR_CSPX", b, ptax([5.0] * 5), b.index[0], b.index[-1], **zero())
    assert r.res.gross.dividends == 0.0


def test_the_cost_of_the_order_and_the_commission_come_out_of_the_value():
    b = bars([100.0] * 5)
    p = ptax([5.0] * 5)
    fee = C.run_path("B3_IVVB11", b, p, b.index[0], b.index[-1], tax_rate=0.0, cost=0.001)
    assert C.final_brl(fee, net=False) < 10_000
    base = dict(zero(), commission=None)
    cm = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], **{**base, "commission": {"per_share": 0.0, "min": 5.0}})
    assert cm.res.gross.commissions == pytest.approx(5.0) and C.final_brl(cm, net=False) == pytest.approx(10_000 - 5.0 * 5.0)


def test_the_close_mode_buys_at_the_close_of_the_entry_session():
    b = bars([100, 110, 121], opens=[90, 100, 110])
    p = ptax([5.0] * 3)
    close = C.run_path("B3_IVVB11", b, p, b.index[0], b.index[-1], tax_rate=0.0, cost=0.0, exec_mode="close")
    nxt = C.run_path("B3_IVVB11", b, p, b.index[0], b.index[-1], tax_rate=0.0, cost=0.0)
    assert C.final_brl(close) == pytest.approx(12_100) and C.final_brl(nxt) == pytest.approx(10_000 / 100 * 121)


def test_delay_buys_one_session_later():
    b = bars([100, 100, 100, 200, 200, 200], opens=[100, 100, 100, 200, 200, 200])
    p = ptax([5.0] * 6)
    now = C.run_path("B3_IVVB11", b, p, b.index[0], b.index[-1], tax_rate=0.0, cost=0.0)
    late = C.run_path("B3_IVVB11", b, p, b.index[0], b.index[-1], tax_rate=0.0, cost=0.0, delay=2)
    assert C.final_brl(now) == pytest.approx(20_000) and C.final_brl(late) == pytest.approx(10_000)


def test_whole_shares_leave_the_remainder_in_cash():
    b = bars([300.0] * 5)
    r = C.run_path("B3_IVVB11", b, ptax([5.0] * 5), b.index[0], b.index[-1], whole=True, tax_rate=0.0, cost=0.0)
    assert r.res.gross.ledger.qty.tolist() == [33.0] and C.final_brl(r) == pytest.approx(10_000)


def test_the_iof_can_be_a_flat_rate_or_zero():
    b = bars([100.0] * 5)
    p = ptax([5.0] * 5)
    flat = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], **{**zero(), "iof": 0.011})
    none = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], **zero())
    assert flat.iof_in == [0.011] and none.iof_in == [0.0]


# ---- contributions and the curves --------------------------------------------------------------------------

def test_a_monthly_contribution_is_converted_at_the_ptax_of_its_date_and_added_to_the_flows():
    b = bars([100.0] * 12)
    p = ptax([5.0] * 6 + [10.0] * 6)
    months = pd.DatetimeIndex([b.index[3], b.index[8]])
    r = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], monthly=months, monthly_brl=1_000.0, **zero())
    assert [x for _, x in r.paid] == [10_000.0, 1_000.0, 1_000.0]
    # 2,000 USD, + 200 USD (1,000 at 5) + 100 USD (1,000 at 10)
    assert r.res.gross.contributions.sum() == pytest.approx(300.0)
    assert C.final_brl(r, net=False) == pytest.approx((2_000 + 200 + 100) * 10.0)


def test_the_irr_of_a_lump_sum_is_its_annual_growth():
    b = bars([100.0] * 130 + [110.0] * 130)
    r = C.run_path("B3_IVVB11", b, ptax([5.0] * 260), b.index[0], b.index[-1], tax_rate=0.0, cost=0.0)
    years = (r.ptax.index[-1] - r.paid[0][0]).days / 365.25
    assert C.irr(r) == pytest.approx(1.10 ** (1 / years) - 1, rel=2e-3)


def test_one_contribution_on_the_first_session_equals_the_lump_sum():
    b = bars([100.0, 101, 103, 102, 105, 108, 107])
    p = ptax([5.0, 5.1, 5.0, 5.2, 5.3, 5.2, 5.4])
    lump = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], **zero())
    same = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], monthly=pd.DatetimeIndex([b.index[0]]), **zero())
    assert C.final_brl(same) == C.final_brl(lump) and C.irr(same) == C.irr(lump)


def test_the_curve_starts_at_the_reais_paid_in_and_ends_at_the_value_after_every_cost():
    b = bars([100.0, 100, 110, 121, 121])
    p = ptax([5.0] * 5)
    r = C.run_path("IBKR_VOO", b, p, b.index[0], b.index[-1], **{**zero(), "spread": 0.01, "iof_return": 0.0})
    c = C.curve(r)
    assert c.iloc[0] == 10_000 and c.iloc[-1] == pytest.approx(C.final_brl(r)) and c.index.equals(r.ptax.index)
    assert c.iloc[1] == pytest.approx(10_000 * 0.99)                            # the entry spread is the first day's return


def test_twr_returns_ignore_the_money_paid_in():
    b = bars([100.0] * 8)
    months = pd.DatetimeIndex([b.index[3]])
    r = C.run_path("B3_IVVB11", b, ptax([5.0] * 8), b.index[0], b.index[-1], monthly=months, monthly_brl=1_000.0, tax_rate=0.0, cost=0.0)
    assert np.allclose(C.twr_returns(r).to_numpy(), 0.0)


def test_excess_curve_and_tracking_error_and_max_drawdown():
    i = pd.bdate_range("2020-01-01", periods=60)
    a, base = pd.Series(np.linspace(100, 130, 60), i), pd.Series(np.linspace(100, 120, 60), i)
    ex = C.excess_curve(a, base)
    assert ex.iloc[0] > 1.0 and ex.iloc[-1] > ex.iloc[0] and len(ex) == 59
    assert C.tracking_error(a, a) == 0.0 and C.tracking_error(a, base) > 0
    assert C.max_drawdown(pd.Series([100.0, 120, 90, 110])) == pytest.approx(-0.25)
    assert C.cagr(2_000, 1_000, "2020-01-01", "2022-01-01") == pytest.approx(2 ** (365.25 / 731) - 1)


def test_synthetic_total_return_reinvests_the_share_of_the_dividends_it_keeps():
    b = bars([100.0, 100.0, 100.0], div=[0, 0, 10.0])
    p = ptax([5.0, 5.0, 6.0])
    assert C.synthetic_tr(b, p, 1.0, b.index[0], b.index[-1]) == pytest.approx(10_000 * 1.10 * 6 / 5)
    assert C.synthetic_tr(b, p, 0.7, b.index[0], b.index[-1]) == pytest.approx(10_000 * 1.07 * 6 / 5)


def test_the_post_arithmetic_redoes_shares_times_price_times_dollar():
    post = {"invested_brl": 10_000, "dollar": {"start": 3.0, "end": 5.0}, "voo": {"shares": 10.0, "price_end": 300.0, "final_brl": 14_000.0},
            "ivvb11": {"shares": 100.0, "price_end": 150.0, "final_brl": 14_000.0}}
    got = C.post_arithmetic(post)
    assert got["voo"]["final"] == 15_000 and got["voo"]["gap"] == 1_000 and got["ivvb11"]["final"] == 15_000 and got["ivvb11"]["return"] == 0.5
    assert got["dollar_change"] == pytest.approx(5 / 3 - 1) and C.component_drop(100.0, 130.0) == 30.0


# ---- the verdicts at the edges of the bars -----------------------------------------------------------------

def summary(**over):
    s = {"invested": 10_000.0,
         "post": {"price_only": {"VOO": 28_000.0, "IVVB11": 30_000.0}, "total_return": {"VOO": 30_600.0}},
         "main": {"lump": {"B3_IVVB11": {"irr": 0.10}, "INTER_VOO": {"irr": 0.098}, "IBKR_VOO": {"irr": 0.101}, "IBKR_CSPX": {"irr": 0.1016}},
                  "dca": {"B3_IVVB11": {"irr": 0.12}, "INTER_VOO": {"irr": 0.116}, "IBKR_VOO": {"irr": 0.1195}, "IBKR_CSPX": {"irr": 0.1202}}},
         "entry_dates": {"share_above": {"IBKR_CSPX": 0.75}},
         "decomposition": {"IBKR_VOO": {"retention": 1_000.0, "spread": 300.0, "iof": 400.0}},
         "gates": {"IBKR_CSPX": {"passed_required": 1}}}
    s = copy.deepcopy(s)
    for path, v in over.items():
        node = s
        keys = path.split("/")
        for k in keys[:-1]:
            node = node[k]
        node[keys[-1]] = v
    return s


def test_all_hypotheses_pass_on_a_summary_that_clears_every_bar():
    got = C.verdicts(summary())
    assert {h: v["pass"] for h, v in got.items()} == {f"H{k}": True for k in range(1, 8)}


@pytest.mark.parametrize("over,hyp", [
    ({"post/price_only/VOO": 31_000.0}, "H1"),                          # VOO's price alone is above IVVB11's: the post's sign is gone
    ({"post/total_return/VOO": 30_400.0}, "H1"),                        # 4 points of cumulative return, under 5.0
    ({"main/lump/IBKR_CSPX": {"irr": 0.1014}}, "H2"),                   # gap 0.14 points
    ({"entry_dates/share_above": {"IBKR_CSPX": 0.69}}, "H2"),
    ({"main/lump/IBKR_VOO": {"irr": 0.1026}}, "H3"),                    # 0.26 points
    ({"main/lump/INTER_VOO": {"irr": 0.1005}}, "H4"),                   # the dear channel above the benchmark
    ({"main/lump/IBKR_VOO": {"irr": 0.0975}, "main/lump/INTER_VOO": {"irr": 0.098}}, "H4"),   # above IBKR_VOO's gap
    ({"decomposition/IBKR_VOO": {"retention": 600.0, "spread": 300.0, "iof": 400.0}}, "H5"),
    ({"main/dca/IBKR_CSPX": {"irr": 0.1199}}, "H6"),
    ({"main/dca/INTER_VOO": {"irr": 0.1199}}, "H6"),                    # the toll did not repeat
    ({"gates/IBKR_CSPX": {"passed_required": 5}}, "H7"),
])
def test_each_verdict_fails_just_past_its_bar(over, hyp):
    assert not C.verdicts(summary(**over))[hyp]["pass"]


def test_h4_and_h6_fail_independently_of_the_others():
    assert C.verdicts(summary(**{"main/lump/INTER_VOO": {"irr": 0.1005}}))["H4"]["pass"] is False
    assert C.verdicts(summary(**{"main/dca/IBKR_VOO": {"irr": 0.1305}}))["H6"]["pass"] is False
    assert C.verdicts(summary(**{"main/lump/IBKR_CSPX": {"irr": 0.1015}}))["H2"]["pass"] is True


def test_the_registered_bars_and_paths():
    assert C.BARS["h1"] == {"voo_price_below_ivvb11": True, "tr_gap_min_points": 5.0} and C.BARS["h2"] == {"gap_min": 0.0015, "share_of_entry_dates_min": 0.70}
    assert C.BARS["h3"] == {"abs_gap_max": 0.0025} and C.BARS["h7"] == {"max_passed_required": 4}
    assert C.ORDER == ["B3_IVVB11", "INTER_VOO", "IBKR_VOO", "IBKR_CSPX"] and C.BASE == "B3_IVVB11" and "B3_IVVB11" not in C.FOREIGN
    assert C.META["n_trials"] == 8 and C.META["family"] == "brazil-access-path" and len(C.META["hypotheses"]) == 7
