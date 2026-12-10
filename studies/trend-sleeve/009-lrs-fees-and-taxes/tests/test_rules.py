"""Study trend-sleeve/009 rules on synthetic prices, offline: the body is the registered rule (EMA band, delay), a zero tax is the gross run, the Brazilian
and the US engines agree on a simple swap, buy and hold trades once and the 50/25/25 once a year, the liquidation taxes buy and hold, the
rolling set has 26 windows, the grid 132 cells, and the wash-sale count only counts a loss followed by a repurchase."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import rules as R  # noqa: E402

from oq_tools.core import backtest as bt, market  # noqa: E402
from oq_tools.signals.trend import ema  # noqa: E402
from oq_tools.tactical import tactical  # noqa: E402


def frame(seed=1, days=300, start="2020-01-02") -> pd.DataFrame:
    """A drifting, noisy index S (signal), its 3x fund F, a flat cash C and a second asset B."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, periods=days)
    r = rng.normal(0.0006, 0.012, days)
    r[0] = 0.0
    s = 100 * np.cumprod(1 + r)
    return pd.DataFrame({"S": s, "F": 100 * np.cumprod(1 + 3 * r), "C": np.full(days, 1.0), "B": 50 * np.cumprod(1 + rng.normal(0.0002, 0.006, days))},
                        index=idx)


@pytest.fixture
def world(monkeypatch):
    """Patches the readers so that the tools see the synthetic frame (set `world.df`)."""
    class W:
        df = frame()

    w = W()
    monkeypatch.setattr(bt, "load_prices", lambda tickers, window=None: w.df[[t for t in tickers if t in w.df]])
    monkeypatch.setattr(tactical, "ticker_series", lambda t: w.df[t])
    monkeypatch.setattr(market, "open_ratio", lambda t: None)
    monkeypatch.setattr(bt, "has", lambda kind, t: False)
    return w


def rule(world, **kw):
    d = world.df.index
    args = dict(kind="ema", n=20, tol=0.0, on="F", off="C", signal="S", delay=0, start=d[0].strftime("%Y-%m-%d"), end=d[-1].strftime("%Y-%m-%d"))
    return R.ma_body(**{**args, **kw})


def test_the_body_holds_the_fund_while_the_price_is_above_its_ema(world):
    body = rule(world)
    p = tactical.path(body)
    s = world.df["S"]
    above = (s > ema(s, 20)).reindex(p["px"].index)
    on = p["pick"][:-1] == 0                       # the last session keeps the decision of the one before
    assert np.array_equal(on, above.to_numpy()[:-1])
    assert 0.2 < on.mean() < 0.95                  # the series does cross its average, so the test sees both states


def test_delay_one_shifts_the_decision_by_a_session(world):
    now, late = tactical.path(rule(world, delay=0)), tactical.path(rule(world, delay=1))
    a, b = pd.Series(now["pick"], now["px"].index), pd.Series(late["pick"], late["px"].index)
    common = b.index[2:-1]
    assert (b.loc[common] == a.shift(1).loc[common]).all()


def test_the_band_holds_the_state_inside_it(world):
    flat = world.df.copy()
    base = np.r_[np.linspace(100, 100, 40), [104, 102, 100, 97, 99, 103, 106, 94, 90, 99, 104, 108]]
    flat = pd.DataFrame({"S": base, "F": base, "C": 1.0, "B": 1.0}, index=pd.bdate_range("2020-01-02", periods=len(base)))
    world.df = flat
    d = flat.index
    p = tactical.path(R.ma_body("sma", 10, 3, "F", "C", signal="S", delay=0, start=d[0].strftime("%Y-%m-%d"), end=d[-1].strftime("%Y-%m-%d")))
    avg = flat["S"].rolling(10).mean().reindex(p["px"].index)
    price = flat["S"].reindex(p["px"].index)
    on = (p["pick"][:-1] == 0)
    # never on at or below the lower band, never off above the upper one, and it holds in between
    assert not on[(price <= avg * 0.97).to_numpy()[:-1]].any() and on[(price > avg * 1.03).to_numpy()[:-1]].all()
    inside = ((price > avg * 0.97) & (price <= avg * 1.03)).to_numpy()[:-1]
    assert inside.any() and (on[1:][inside[1:]] == on[:-1][inside[1:]]).all()


def test_ma_body_rejects_an_unknown_average():
    with pytest.raises(ValueError, match="sma"):
        R.ma_body("wma", 20, 0, "F", "C", start="2020-01-01", end="2021-01-01")


def test_a_zero_tax_regime_is_the_gross_run(world):
    res = R.run_br(rule(world, cost=0.05), "none")
    assert res.net is res.gross
    assert R.with_tax(rule(world), "none") == rule(world)


def test_regimes_set_the_keys_of_their_engine(world):
    body = rule(world, cost=0.05)
    br = R.with_tax(body, "br")
    assert (br["tax_rate"], br["tax_carry_loss"]) == (15, True) and br["trading_cost"] == 0.05
    us = R.with_tax(body, "us_base")
    assert (us["short_term_tax_rate"], us["long_term_tax_rate"], us["tax_lot_method"], us["liquidate_at_end"]) == (24, 15, "FIFO", True)
    assert us["trading_cost"] == pytest.approx(0.10)       # the US report charges the one-way turnover: twice the base
    assert R.with_tax(body, "us_high")["long_term_tax_rate"] == 23.8
    assert R.with_tax(body, "br_old")["tax_carry_loss"] is False and R.with_tax(body, "br30")["tax_rate"] == 30
    assert [R.is_us(r) for r in ("none", "br", "us_base")] == [False, False, True] and [R.uses_fx(r) for r in ("none", "br", "br_usd", "us_base")] == [False, True, False, False]


def test_the_ptax_only_goes_to_the_regimes_that_take_it(world):
    d = world.df.index
    fx = pd.Series(np.linspace(5.0, 6.0, len(d)), index=d)
    body = rule(world)
    usd, brl = R.run_br(body, "br_usd", fx=fx), R.run_br(body, "br", fx=fx)
    assert usd.net.taxes["realized"].sum() != pytest.approx(brl.net.taxes["realized"].sum())   # BRL realized result vs USD
    same = R.run_br(body, "br_usd")
    assert usd.net.equity.equals(same.net.equity)       # fx is ignored by `br_usd`


def test_the_two_engines_charge_the_same_tax_on_a_simple_swap(world, monkeypatch):
    """Fund up 50% inside 2020, sold into cash (flat) before the new year: 15% of 5,000 in both."""
    d = pd.bdate_range("2020-12-23", periods=12)       # the sale is on 2020-12-30, the new year starts on the 8th session
    world.df = pd.DataFrame({"S": [1, 1, 1, 3, 5] + [1] * 7, "F": [100.0] * 5 + [150.0] * 7, "C": 1.0, "B": 1.0}, index=d)
    monkeypatch.setitem(R.REGIMES, "br_flat", {"tool": "tactical.simulate", "tax_rate": 15, "tax_carry_loss": True})
    monkeypatch.setitem(R.REGIMES, "us_flat", {"tool": "turnover_tax", "short_term_tax_rate": 15, "long_term_tax_rate": 15,
                                               "tax_lot_method": "FIFO", "liquidate_at_end": True})
    body = R.ma_body("sma", 2, 0, "F", "C", signal="S", delay=0, start="2020-12-23", end="2021-01-08")
    br = R.br_row(R.run_br(body, "br_flat"), liquidated=True)
    us = R.us_row(R.run_us(body, "us_flat"))
    assert br["gross_final"] == pytest.approx(15_000, rel=1e-9) and us["gross_final"] == pytest.approx(15_000, rel=1e-9)
    assert br["gross_final"] - br["net_final"] == pytest.approx(750, rel=1e-6)
    assert us["gross_final"] - us["net_final"] == pytest.approx(750, rel=1e-6)
    assert br["drag_pp"] == pytest.approx(us["drag_pp"], rel=1e-6)


def test_buy_and_hold_trades_once_and_the_yearly_mix_once_a_year(world):
    df = frame(days=900, start="2020-01-02")
    closes = df[["S", "B"]]
    hold = R.run_static_br({"S": 1.0}, "none", "br", closes=closes)
    assert hold.net.trade_days == 1
    yearly = R.run_static_br({"S": 0.6, "B": 0.4}, "yearly", "none", closes=closes)
    years = closes.index.year.nunique()
    assert 2 <= yearly.net.trade_days <= years and yearly.net.trade_days > hold.net.trade_days


def test_the_liquidation_taxes_buy_and_hold(monkeypatch):
    from oq_tools.tactical import turnover_tax

    df = pd.DataFrame({"S": np.linspace(100, 200, 40), "INFLATION": 1.0, "CASHX": 1.0}, index=pd.bdate_range("2020-01-02", periods=40))
    monkeypatch.setattr(bt, "market", lambda base, synthetic=None, strict=False: (df, df))
    run = lambda regime: R.us_row(R.run_static_us({"S": 1.0}, "none", regime, start="2020-01-02", end="2030-01-01"))      # noqa: E731
    monkeypatch.setitem(R.REGIMES, "us_kept", {**R.REGIMES["us_base"], "liquidate_at_end": False})
    assert run("us_kept")["tax_paid"] == 0 and run("us_kept")["net_final"] == run("us_kept")["gross_final"]
    sold = run("us_base")
    assert sold["tax_paid"] == pytest.approx(0.24 * 10_000)         # a 100% gain inside a year: all short term
    assert sold["st_share"] == pytest.approx(1.0) and sold["net_final"] == pytest.approx(sold["gross_final"] - 2400)
    assert turnover_tax.LONG_TERM_DAYS == 365


def test_rolling_windows_are_26_of_31_calendar_years():
    dates = pd.bdate_range("1960-01-01", "2030-12-31")
    w = R.rolling_windows(dates)
    assert len(w) == 26 and [y for y, *_ in w] == list(range(1970, 1996))
    y, a, b = w[0]
    assert (a, b) == ("1970-01-01", "2000-12-29")                # first weekday of 1970, last weekday of 2000
    assert w[-1][1:] == ("1995-01-02", "2025-12-31")


def test_the_grid_has_132_cells_and_the_registered_shape():
    cells = R.grid_cells()
    assert len(cells) == len(set(cells)) == 132
    assert {k for k, _, _ in cells} == {"sma", "ema"} and {t for *_, t in cells} == {0, 1, 2, 3, 4, 5}
    assert {n for _, n, _ in cells} == set(range(50, 301, 25))
    assert ("ema", 125, 5) in cells and R.META["n_trials"] == 133 == len(cells) + 1


def test_wash_sale_candidates_count_a_loss_followed_by_a_repurchase():
    sale = lambda d, t, g, k="allocation_switch": {"date": d, "ticker": t, "realized_gain": g, "event_type": k}      # noqa: E731
    sales = [sale("2020-03-02", "F", -100.0), sale("2020-06-01", "F", -50.0), sale("2020-09-01", "F", 80.0),
             sale("2020-11-02", "B", -10.0), sale("2020-12-31", "F", -5.0, "liquidation")]
    buys = [{"date": "2020-03-20", "ticker": "F"},      # 18 days after the first loss: a candidate
            {"date": "2020-07-15", "ticker": "F"},      # 44 days after the second: not
            {"date": "2020-09-10", "ticker": "F"},      # after a gain: not
            {"date": "2020-11-05", "ticker": "F"}]      # another ticker's loss: not
    assert R.wash_sale_candidates(sales, buys) == 1
    assert R.wash_sale_candidates(sales, buys, days=60) == 2
    assert R.wash_sale_candidates([], buys) == 0


def test_purchases_lists_the_buys_of_the_events():
    rep = {"turnover": {"events": [{"date": "2020-01-02", "trades": [{"ticker": "F", "buy_weight": 100}, {"ticker": "C", "buy_weight": 0}]}]}}
    assert R.purchases(rep) == [{"date": "2020-01-02", "ticker": "F"}]


def test_metrics():
    idx = pd.bdate_range("2020-01-01", periods=3)
    assert R.mdd(pd.Series([1.0, 2.0, 1.0, 3.0])) == pytest.approx(-0.5)
    assert R.cagr(400, 100, 2) == pytest.approx(1.0)
    cash = pd.Series([1.0, 1.0, 1.0], idx)
    assert R.sharpe_excess(pd.Series([1.0, 1.01, 1.0201], idx), cash) != R.sharpe_excess(pd.Series([1.0, 1.02, 1.0], idx), cash)
    assert np.isnan(R.sharpe_excess(pd.Series([1.0, 1.0, 1.0], idx), cash))
    assert R.st_share({"short_term_gain": 8.0, "long_term_gain": 2.0}) == pytest.approx(0.8) and R.st_share({"short_term_gain": 0, "long_term_gain": 0}) is None
    assert R.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0) and R.spearman([1, 2, 3], [3, 2, 1]) == pytest.approx(-1.0)
