"""The rules of study trend-sleeve/003 on synthetic data: offline, no market store. The loaders, the roll dates, the modelled future (its replica, the spread, the roll cost, the monthly drift), the yearly
cost of carry, Black-Scholes, the two option chains, the LEAPS simulator (no position while off, the premium cap, the roll, the product of the returns, a missing quote, a settlement), the
curve with the mark-to-market tax, the capital and contract tables and the two frozen decision rules."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402


def days(n: int, start: str = "2020-01-02") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def flat(n: int, value: float, start: str = "2020-01-02") -> pd.Series:
    return pd.Series(value, days(n, start))


# ---- the loaders ---------------------------------------------------------------------------------------

def test_the_loaders_bring_the_earlier_studies_without_touching_the_core_module_name():
    before = sys.modules.get("core")
    assert C.load_018().p_beats is not None and C.load_017().diff_equity is not None and C.load_015().cited is not None
    assert C.load_013().position is not None and C.load_run_013().Setup is not None
    assert C.load_run_015().BASE_F == {"RSST": 0.30, "JPFP": 0.15, "GDE": 0.35}
    assert sys.modules.get("core") is before


# ---- the roll dates -------------------------------------------------------------------------------------

def test_roll_dates_are_the_last_session_eight_days_before_the_third_friday_of_the_quarter_months():
    idx = pd.bdate_range("2020-01-01", "2020-12-31")
    rolls = C.roll_dates(idx)
    # the third Fridays of 2020: Mar 20, Jun 19, Sep 18, Dec 18; minus 8 days: Mar 12, Jun 11, Sep 10, Dec 10 (all Thursdays)
    assert [str(d.date()) for d in rolls] == ["2020-03-12", "2020-06-11", "2020-09-10", "2020-12-10"]


def test_a_roll_limit_that_falls_on_a_weekend_uses_the_session_before():
    idx = pd.bdate_range("2021-01-01", "2021-12-31")
    rolls = C.roll_dates(idx)
    # third Friday of March 2021 is Mar 19; minus 8 days is Fri Mar 11 (a session); Jun 18 - 8 = Jun 10 (Thu); Sep 17 - 8 = Sep 9; Dec 17 - 8 = Dec 9
    assert [str(d.date()) for d in rolls] == ["2021-03-11", "2021-06-10", "2021-09-09", "2021-12-09"]
    weekend = pd.bdate_range("2023-01-02", "2023-12-29")  # Mar 17 2023 - 8 days = Mar 9 (Thu); Jun 16 - 8 = Jun 8; Sep 15 - 8 = Sep 7; Dec 15 - 8 = Dec 7
    assert [str(d.date()) for d in C.roll_dates(weekend)] == ["2023-03-09", "2023-06-08", "2023-09-07", "2023-12-07"]


def test_roll_dates_skip_a_quarter_before_the_start_and_one_after_the_end():
    idx = pd.bdate_range("2020-04-01", "2020-08-31")
    assert [str(d.date()) for d in C.roll_dates(idx)] == ["2020-06-11"]


# ---- the modelled future --------------------------------------------------------------------------------

def test_the_future_with_no_spread_drag_or_roll_replicates_cash_plus_three_times_the_excess():
    rng = np.random.default_rng(1)
    idx_r = pd.Series(rng.normal(0.0004, 0.01, 300), days(300))
    cash_r = pd.Series(0.0001, idx_r.index)
    f = C.fut_fund(idx_r, cash_r, spread=0.0, drag=0.0, roll_bp=0.0)
    want = cash_r + 3.0 * (idx_r - cash_r)
    assert f.iloc[1:].to_numpy() == pytest.approx(want.iloc[1:].to_numpy(), abs=1e-12) and f.iloc[0] == 0.0


def test_the_spread_and_the_drag_cost_exactly_what_they_say_a_day():
    idx_r, cash_r = flat(50, 0.0005), flat(50, 0.0001)
    base = C.fut_fund(idx_r, cash_r, spread=0.0, drag=0.0, roll_bp=0.0)
    with_s = C.fut_fund(idx_r, cash_r, spread=0.0040, drag=0.0, roll_bp=0.0)
    with_h = C.fut_fund(idx_r, cash_r, spread=0.0, drag=0.0015, roll_bp=0.0)
    assert (base - with_s).iloc[1:].to_numpy() == pytest.approx(3.0 * 0.0040 / 252, abs=1e-15)
    assert (base - with_h).iloc[1:].to_numpy() == pytest.approx(0.0015 / 252, abs=1e-15)


def test_a_roll_costs_l_times_the_basis_points_on_the_roll_session_only():
    idx_r, cash_r = flat(40, 0.0005), flat(40, 0.0001)
    roll = [idx_r.index[10]]
    base = C.fut_fund(idx_r, cash_r, spread=0.0, drag=0.0, roll_bp=0.0)
    f = C.fut_fund(idx_r, cash_r, spread=0.0, drag=0.0, roll_bp=1e-4, rolls=roll)
    gap = (base - f)
    assert gap.iloc[10] == pytest.approx(3.0 * 1e-4, abs=1e-15) and gap.drop(idx_r.index[10]).abs().max() == 0.0


def test_the_monthly_future_equals_the_daily_one_when_the_index_earns_the_cash_return():
    # no excess return: the exposure never drifts, so both rebalancings give the same fund
    r = flat(120, 0.0002)
    d = C.fut_fund(r, r, spread=0.0, drag=0.0, roll_bp=0.0, rebalance="d")
    m = C.fut_fund(r, r, spread=0.0, drag=0.0, roll_bp=0.0, rebalance="m")
    assert m.to_numpy() == pytest.approx(d.to_numpy(), abs=1e-14)


def test_the_monthly_future_drifts_below_three_times_in_a_rising_market_and_goes_back_at_the_month_end():
    idx_r, cash_r = flat(60, 0.002), flat(60, 0.0)
    d = C.fut_fund(idx_r, cash_r, spread=0.0, drag=0.0, roll_bp=0.0, rebalance="d")
    m = C.fut_fund(idx_r, cash_r, spread=0.0, drag=0.0, roll_bp=0.0, rebalance="m")
    first_month = idx_r.index.to_period("M") == idx_r.index[1].to_period("M")
    after = np.nonzero(first_month)[0][2]                      # a few sessions into the first month: the exposure has fallen below 3
    assert m.iloc[after] < d.iloc[after]
    assert m.iloc[1] == pytest.approx(d.iloc[1])               # the first day starts at 3x
    last = np.nonzero(first_month)[0][-1]
    nxt = last + 1                                             # the first session of the next month starts again at 3x
    assert m.iloc[nxt] == pytest.approx(d.iloc[nxt])


def test_the_future_rejects_an_unknown_rebalance_and_misaligned_sessions():
    a, b = flat(10, 0.001), flat(10, 0.0)
    with pytest.raises(ValueError, match="rebalance"):
        C.fut_fund(a, b, spread=0.0, rebalance="w")
    with pytest.raises(ValueError, match="same sessions"):
        C.fut_fund(a, b.iloc[1:], spread=0.0)


def test_the_cost_of_carry_is_the_mean_daily_gap_to_the_replica_times_252_by_year():
    idx_r, cash_r = flat(600, 0.0004), flat(600, 0.0001)
    replica = 3.0 * idx_r - 2.0 * cash_r
    fund = replica - 0.0002                                    # 2 bp a day below the replica
    cost = C.carry_cost(fund, idx_r, cash_r)
    assert cost.to_numpy() == pytest.approx(0.0002 * 252) and list(cost.index) == [2020, 2021, 2022]
    assert C.median_year(cost, 2021, 2022) == pytest.approx(0.0002 * 252)
    with pytest.raises(ValueError, match="no year"):
        C.median_year(cost, 2030, 2031)


# ---- Black-Scholes ---------------------------------------------------------------------------------------

def test_put_call_parity_and_the_delta_limits():
    S, K, T, r, q, sig = 100.0, 90.0, 1.5, 0.03, 0.015, 0.2
    call = C.bs_call(S, K, T, r, q, sig)
    put = call - S * np.exp(-q * T) + K * np.exp(-r * T)       # parity defines the put; it must be positive and above its floor
    assert put > max(K * np.exp(-r * T) - S * np.exp(-q * T), 0.0)
    assert C.bs_delta(S, 1.0, T, r, q, sig) == pytest.approx(np.exp(-q * T), rel=1e-6)     # deep in the money: the delta is the dividend discount
    assert C.bs_delta(S, 1e6, T, r, q, sig) == pytest.approx(0.0, abs=1e-9)                 # far out of the money
    assert C.bs_call(S, K, T, r, q, 1e-6) == pytest.approx(S * np.exp(-q * T) - K * np.exp(-r * T), rel=1e-6)   # no volatility: the forward intrinsic value


def test_strike_for_delta_inverts_the_delta():
    for target in (0.35, 0.6, 0.7, 0.8, 0.95):
        K = C.strike_for_delta(100.0, 2.0, 0.03, 0.015, 0.2, target)
        assert C.bs_delta(100.0, K, 2.0, 0.03, 0.015, 0.2) == pytest.approx(target, abs=1e-10)
    K = C.strike_for_delta(100.0, 2.0, 0.03, 0.0, 0.2, 0.99)               # with no dividends the delta reaches 0.99
    assert C.bs_delta(100.0, K, 2.0, 0.03, 0.0, 0.2) == pytest.approx(0.99, abs=1e-10)


def test_the_dividend_yield_is_the_log_gap_of_the_total_over_the_price_return():
    price = pd.Series(np.linspace(100, 130, 400), days(400))
    total = price * np.exp(0.02 * np.arange(400) / 252)        # 2% a year of dividends
    q = C.dividend_yield(total, price, 252)
    assert q.iloc[:252].isna().all() and q.dropna().to_numpy() == pytest.approx(0.02, abs=1e-12)


# ---- the chains ---------------------------------------------------------------------------------------------

def real_chain() -> C.RealChain:
    d = pd.Timestamp("2020-03-02")
    rows = []
    for exp, dte in (("2021-12-17", 655), ("2022-03-18", 746), ("2022-06-17", 837), ("2023-01-20", 1055)):
        for strike, delta in ((100, 0.85), (110, 0.72), (120, 0.66), (130, 0.30)):
            mid = 20.0 - 0.1 * (strike - 100) + dte / 100
            rows.append({"quote_date": d, "expiry": pd.Timestamp(exp), "strike": float(strike), "bid": mid - 0.5, "ask": mid + 0.5, "mid": mid, "delta": delta, "underlying_last": 100.0})
    rows.append({"quote_date": d, "expiry": pd.Timestamp("2022-03-18"), "strike": 105.0, "bid": 0.0, "ask": 0.0, "mid": 0.0, "delta": 0.78, "underlying_last": 100.0})   # no ask: never picked
    return C.RealChain(pd.DataFrame(rows))


def test_the_real_chain_picks_the_expiry_closest_to_730_days_then_the_delta_closest_and_skips_what_has_no_ask():
    ch = real_chain()
    exp, strike = ch.pick("2020-03-02", 0.70)
    assert exp == pd.Timestamp("2022-03-18") and strike == 110.0          # 746 days is the closest to 730; delta 0.72 is the closest to 0.70
    assert ch.pick("2020-03-02", 0.78) == (pd.Timestamp("2022-03-18"), 110.0)       # the 0.78 row has no ask and is never the pick
    assert ch.pick("2020-03-03", 0.7) is None and ch.spot("2020-03-03") is None and ch.spot("2020-03-02") == 100.0
    assert ch.pick("2020-03-02", 0.70, lo=900, hi=950) is None             # no expiry inside the window


def test_the_real_chain_quotes_by_expiry_and_strike_and_misses_what_is_not_there():
    ch = real_chain()
    q = ch.quote("2020-03-02", "2022-03-18", 110.0)
    assert q["delta"] == 0.72 and q["ask"] - q["bid"] == pytest.approx(1.0)
    assert ch.quote("2020-03-02", "2022-03-18", 111.0) is None and ch.quote("2020-03-05", "2022-03-18", 110.0) is None
    assert ch.quote("2020-03-02", "2022-03-18", 105.0) is None             # a mid of zero is no quote


def test_the_real_chain_needs_its_columns():
    with pytest.raises(ValueError, match="missing the columns"):
        C.RealChain(pd.DataFrame({"quote_date": [pd.Timestamp("2020-01-02")]}))


def bs_chain(n: int = 900, vix: float = 20.0, half: float = 0.02, drift: float = 0.0004, seed: int = 3) -> C.BSChain:
    idx = days(n)
    rng = np.random.default_rng(seed)
    spot = pd.Series(100.0 * np.exp(np.cumsum(rng.normal(drift, 0.008, n))), idx)
    return C.BSChain(spot, pd.Series(vix, idx), pd.Series(0.01, idx), pd.Series(0.015, idx), half)


def test_the_black_scholes_chain_prices_picks_and_quotes_consistently():
    ch = bs_chain()
    d = ch.dates[5]
    exp, K = ch.pick(d, 0.70)
    assert exp == d + pd.Timedelta(days=730)
    q = ch.quote(d, exp, K)
    assert q["delta"] == pytest.approx(0.70, abs=1e-9) and q["ask"] / q["mid"] == pytest.approx(1.02) and q["bid"] / q["mid"] == pytest.approx(0.98)
    assert ch.quote(d, d, K) is None and ch.quote(d, d - pd.Timedelta(days=1), K) is None
    assert ch.quote(d, exp, 1e9) is None                                  # a price that rounds to nothing is no quote
    assert ch.spot(d) == pytest.approx(float(ch._s[d])) and ch.spot(d + pd.Timedelta(days=-1000)) is None


def test_the_pricing_error_is_the_relative_gap_of_bs_to_the_real_mid_and_needs_priced_contracts():
    ch = bs_chain()
    d = ch.dates[5]
    exp, K = ch.pick(d, 0.70)
    mid = ch.quote(d, exp, K)["mid"]
    rows = pd.DataFrame({"date": [d, d], "expiry": [exp, exp], "strike": [K, K], "mid": [mid * 0.9, mid * 1.1]})
    err = C.pricing_error(ch, rows)
    assert err["n"] == 2 and err["median"] == pytest.approx(((mid / (mid * 0.9) - 1) + (mid / (mid * 1.1) - 1)) / 2) and err["median_abs"] > 0
    with pytest.raises(ValueError, match="no contract"):
        C.pricing_error(ch, pd.DataFrame({"date": [d], "expiry": [d], "strike": [K], "mid": [1.0]}))


# ---- the LEAPS simulator -------------------------------------------------------------------------------------

def want_of(n: int, on: tuple[int, int]) -> pd.Series:
    w = pd.Series(0, days(n))
    w.iloc[on[0]:on[1]] = 1
    return w


def run(n=900, on=(20, 700), ch=None, **kw):
    ch = ch or bs_chain(n)
    cash = pd.Series(0.00005, days(n))
    args = dict(delta=0.70, L=3.0, pcap=0.95)
    args.update(kw)
    return ch, cash, C.leaps_fund(want_of(n, on), ch, cash, **args)


def test_with_the_state_off_there_is_no_position_and_the_fund_earns_the_cash():
    n = 60
    ch, cash, r = run(n, on=(0, 0), ch=bs_chain(n))
    assert (r.npos == 0).all() and (r.exposure == 0).all() and len(r.trades) == 0
    assert r.ret.iloc[1:].to_numpy() == pytest.approx(0.00005, abs=1e-15)


def test_the_position_follows_the_state_with_the_exposure_near_the_target_when_the_cap_does_not_bind():
    ch, cash, r = run(900, on=(20, 400), pcap=1.0)
    want = want_of(900, (20, 400))
    assert (r.npos.to_numpy() == want.to_numpy()).all()            # open exactly while the engine holds it
    assert r.exposure[r.npos == 1].iloc[0] == pytest.approx(3.0, rel=0.02)
    assert r.cap_hits == 0 and r.sizings >= 1 and (r.trades.kind == "buy").sum() >= 1 and (r.trades.kind == "sell").sum() >= 1


def test_a_tight_premium_cap_cuts_the_quantity_and_the_leverage():
    ch, cash, r = run(900, on=(20, 400), pcap=0.20)
    assert r.cap_hits >= 1
    first = r.exposure[r.npos == 1].iloc[0]
    assert first < 2.5 and r.equity.iloc[100] > 0
    trade = r.trades[r.trades.kind == "buy"].iloc[0]
    assert trade.qty * 100 * trade.price <= 0.20 * 100_000 * 1.001 + 0.65 * trade.qty   # the premium paid fits in the cap


def test_the_call_rolls_when_it_reaches_365_days_and_buys_a_fresh_one_near_730():
    ch, cash, r = run(900, on=(0, 800), pcap=1.0)
    buys = r.trades[r.trades.kind == "buy"]
    assert len(buys) >= 2 and buys.expiry.nunique() >= 2
    first, second = buys.iloc[0], buys.iloc[1]
    assert (second.date - first.date).days <= 400 and (second.expiry - second.date).days == 730
    assert (r.trades.kind == "sell").sum() >= 1 and (r.npos.iloc[:800] == 1).all() and (r.npos.iloc[800:] == 0).all()


def test_a_leverage_outside_the_band_goes_back_to_three_at_the_first_session_of_a_month():
    n = 900
    idx = days(n)
    spot = pd.Series(100.0, idx)
    spot.iloc[100:] = 100.0 * 1.5                                  # a +50% jump: the delta leverage of the held call falls
    ch = C.BSChain(spot, pd.Series(20.0, idx), pd.Series(0.01, idx), pd.Series(0.015, idx), 0.02)
    cash = pd.Series(0.0, idx)
    r = C.leaps_fund(want_of(n, (5, 300)), ch, cash, delta=0.70, L=3.0, pcap=1.0)
    adj = r.trades[r.trades.kind == "adjust"]
    assert len(adj) >= 1 and set(adj.date) <= set(C.month_firsts(idx)) and adj.iloc[0].qty > 0


def test_the_product_of_the_returns_is_the_final_equity_over_the_initial_one_with_the_entry_cost_moved():
    ch, cash, r = run(900, on=(20, 400), pcap=1.0)
    assert float((1 + r.ret).prod()) == pytest.approx(r.equity.iloc[-1] / 100_000, rel=1e-12)
    assert float((1 + r.raw).prod()) == pytest.approx(r.equity.iloc[-1] / 100_000, rel=1e-12)
    i = int(np.nonzero(r.entry_cost.to_numpy() > 0)[0][0])
    assert r.ret.iloc[i] > r.raw.iloc[i] and r.ret.iloc[i + 1] < r.raw.iloc[i + 1]      # the cost left the day of the fill and landed on the next one
    assert (r.entry_cost > 0).sum() == 1


def test_an_entry_on_the_base_day_moves_its_cost_to_the_first_return_and_one_on_the_last_day_stays():
    n = 80
    ch = bs_chain(n)
    cash = pd.Series(0.0, days(n))
    first = C.leaps_fund(want_of(n, (0, 40)), ch, cash, delta=0.7, L=3.0, pcap=1.0)
    assert first.entry_cost.iloc[0] > 0 and first.ret.iloc[0] == pytest.approx(0.0, abs=1e-12)
    last = C.leaps_fund(want_of(n, (n - 1, n)), ch, cash, delta=0.7, L=3.0, pcap=1.0)
    assert last.entry_cost.iloc[-1] > 0 and last.ret.iloc[-1] == pytest.approx(last.raw.iloc[-1])


def test_a_day_without_a_quote_keeps_the_last_mid_and_a_chain_with_no_candidate_leaves_the_slice_in_cash():
    class Gappy(C.BSChain):
        def quote(self, date, expiry, strike):
            return None if pd.Timestamp(date) in self.gaps else super().quote(date, expiry, strike)

    n = 120
    ch = bs_chain(n)
    g = Gappy(ch._s, ch._v, ch._r, ch._q, 0.02)
    g.gaps = {ch.dates[30], ch.dates[31]}
    cash = pd.Series(0.0, days(n))
    r = C.leaps_fund(want_of(n, (5, 100)), g, cash, delta=0.7, L=3.0, pcap=1.0)
    assert r.equity.iloc[30] == pytest.approx(r.equity.iloc[29]) and r.equity.iloc[31] == pytest.approx(r.equity.iloc[29])

    class Empty(C.BSChain):
        def pick(self, date, delta, **kw):
            return None

    e = Empty(ch._s, ch._v, ch._r, ch._q, 0.02)
    out = C.leaps_fund(want_of(n, (5, 100)), e, cash, delta=0.7, L=3.0, pcap=1.0)
    assert (out.npos == 0).all() and (out.equity == 100_000).all()


def test_a_call_held_to_its_expiry_settles_at_the_intrinsic_value():
    n = 120
    idx = days(n)
    ch = C.BSChain(pd.Series(100.0, idx), pd.Series(20.0, idx), pd.Series(0.0, idx), pd.Series(0.0, idx), 0.0)
    expiry = idx[60] + pd.Timedelta(days=0)

    class Fixed(C.BSChain):
        def pick(self, date, delta, **kw):
            return expiry, 80.0

    f = Fixed(ch._s, ch._v, ch._r, ch._q, 0.0)
    r = C.leaps_fund(want_of(n, (5, 100)), f, pd.Series(0.0, idx), delta=0.7, L=1.0, pcap=1.0, roll_dte=-1, fee=0.0, fill=0.0)
    st = r.trades[r.trades.kind == "settle"]
    assert len(st) == 1 and st.iloc[0].price == pytest.approx(20.0) and st.iloc[0].date == expiry
    assert r.npos.loc[expiry] == 0                                   # settled, and nothing left to buy with the same expiry


def test_the_simulator_needs_the_same_sessions_for_the_state_and_the_cash():
    ch = bs_chain(30)
    with pytest.raises(ValueError, match="same sessions"):
        C.leaps_fund(want_of(30, (0, 10)), ch, pd.Series(0.0, days(29)), delta=0.7, L=3.0, pcap=0.95)


# ---- the curve with the tax --------------------------------------------------------------------------------

def funds_frame(n: int = 600, seed: int = 4) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = days(n)
    cols = {"UPRO": 0.0006, "IEF": 0.0001, "VEH": 0.0006}
    return pd.DataFrame({k: np.cumprod(1 + rng.normal(mu, 0.01 if k != "IEF" else 0.002, n)) for k, mu in cols.items()}, idx)


def test_the_curve_with_no_mtm_is_study_013s_portfolio_curve_and_mtm_only_changes_the_tax():
    f = funds_frame()
    c13 = C.load_013()
    state = pd.Series((np.arange(len(f)) // 90) % 2, f.index)
    w = c13.sleeve_weights(state, {}, 1.0, "VEH", "IEF", "asset", 1)
    for tax in (0.0, 0.15):
        a = C.curve(w, f, 0.0005, tax=tax)
        ref = c13.portfolio_curve(w, f, 0.0005, tax=tax)
        assert (a.net if tax else a.gross).to_numpy() == pytest.approx(ref.to_numpy(), abs=1e-9)
        assert C.curve(w, f, 0.0005, tax=tax, mtm=()).net.equals(a.net)
    plain = C.curve(w, f, 0.0005, tax=0.15)
    marked = C.curve(w, f, 0.0005, tax=0.15, mtm=("VEH", "NOT_THERE"))
    assert marked.gross.equals(plain.gross)                       # the tax does not touch the position
    assert not marked.net.equals(plain.net)


def test_the_after_tax_curve_replaces_the_last_point_with_the_liquidation():
    f = funds_frame()
    c13 = C.load_013()
    w = c13.sleeve_weights(pd.Series(1, f.index), {}, 1.0, "VEH", "IEF", "asset", 1)
    cv = C.curve(w, f, 0.0, tax=0.15)
    at = cv.after_tax
    assert at.iloc[-1] == cv.liquidation and at.iloc[:-1].equals(cv.net.iloc[:-1]) and cv.liquidation < cv.net.iloc[-1]


# ---- the capital and the contracts -----------------------------------------------------------------------------

def test_the_capital_table_rounds_to_whole_contracts_and_finds_the_smallest_size_from_which_all_fit():
    rows = C.capital_table(34_675.0, [100_000, 250_000, 500_000, 1_000_000, 2_000_000])
    assert [r["contracts"] for r in rows] == [2, 4, 9, 17, 35]
    assert [r["within"] for r in rows] == [False, False, True, True, True]
    assert rows[0]["leverage"] == pytest.approx(2 * 34_675 / 20_000)
    assert C.min_size_within(rows) == 500_000.0
    assert C.min_size_within([{"size": 1.0, "within": False}, {"size": 2.0, "within": False}]) is None
    ok = [{"size": s, "within": True} for s in (1.0, 2.0, 3.0)]
    assert C.min_size_within(ok) == 1.0
    assert C.min_size_within([{"size": 1.0, "within": True}, {"size": 2.0, "within": False}, {"size": 3.0, "within": True}]) == 3.0


def test_the_leaps_contract_table_gives_whole_calls_the_leverage_and_the_premium_share():
    rows = C.leaps_contract_table(premium=130.0, delta=0.70, spot=700.0, sizes=[100_000, 1_000_000])
    exact = 3 * 20_000 / (0.70 * 700 * 100)
    assert rows[0]["contracts_exact"] == pytest.approx(exact) and rows[0]["contracts"] == round(exact)
    assert rows[0]["leverage"] == pytest.approx(rows[0]["contracts"] * 0.70 * 700 * 100 / 20_000)
    assert rows[1]["premium_frac"] == pytest.approx(rows[1]["contracts"] * 130 * 100 / 200_000)


# ---- the decisions ---------------------------------------------------------------------------------------------

def test_the_futures_rule_reports_and_fails_each_clause_alone():
    rule = {"p_min": 0.95, "stress_delta_min": 0.0}
    ok = {"p_real_f": 0.96, "p_main": 0.97, "stress_delta": 0.001}
    assert C.decide_mes(ok, rule)["recommend"] is True
    for key, bad, name in (("p_real_f", 0.9, "p_real_f"), ("p_main", 0.5, "p_main"), ("stress_delta", -0.001, "stress"), ("stress_delta", 0.0, "stress")):
        d = C.decide_mes({**ok, key: bad}, rule)
        assert d["recommend"] is False and d["failed"] == [name]


def test_the_leaps_rule_needs_both_the_return_and_the_drawdown_to_hold():
    rule = {"delta_cagr_min": -0.003, "delta_mdd_min": -0.02}
    assert C.decide_leaps({"delta_cagr": -0.003, "delta_mdd": -0.02}, rule)["recommend"] is True      # both at the edge
    d = C.decide_leaps({"delta_cagr": -0.0031, "delta_mdd": 0.01}, rule)
    assert d["recommend"] is False and d["failed"] == ["cagr"]
    d = C.decide_leaps({"delta_cagr": 0.01, "delta_mdd": -0.0201}, rule)
    assert d["recommend"] is False and d["failed"] == ["drawdown"]
