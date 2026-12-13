"""Monthly BRL life-cycle engine: accumulation, glide path, retirement withdrawals, taxes and FX costs."""

import json

import numpy as np
import pytest

from oq_tools.retirement import brl_lifecycle as bl

PARAMS = {"initial": 0.0, "monthly": 1000.0, "tax_rate": 0.15, "cdi_tax": [[6, 0.225], [12, 0.20]],
          "fx_cost_out": 0.011, "fx_cost_in": 0.005, "band": 0.05, "domestic": ["A", "A2", "A3"]}
NOFX = {**PARAMS, "fx_cost_out": 0.0, "fx_cost_in": 0.0}


def plan(**kw):
    return {"equity": {"B": 1.0}, "bonds_acc": {"A": 1.0}, "equity_acc": 0.5, "rebalance": "R1", "acc_years": 1,
            "ret_years": 0, **kw}


def run(rows, plans, params, names=("A", "B"), cdi=0.0, ipca=0.0, **kw):
    R = np.array(rows, float)
    R = R[:, None, :] if R.ndim == 2 else R
    T, S, _ = R.shape
    if kw.get("keep_paths"):
        kw.setdefault("keep_weights", True)
    return bl.simulate(R, np.full((T, S), cdi), np.full((T, S), ipca), list(names), plans, params, **kw)


# --- accumulation ------------------------------------------------------------------------------------------------

def test_lump_sum_with_annual_rebalance_by_hand():
    params = {**NOFX, "initial": 10000.0, "monthly": 0.0, "single_tax_pool": True}
    rows = [[0.0, 0.0]] * 24
    rows[11], rows[23] = [0.0, 1.0], [1.0, 0.0]
    out = run(rows, [plan(acc_years=2)], params, keep_paths=True)
    # year 1: sell 2500 of B (gain 1250, tax 187.50); year 2: sell 3562.50 of A (gain 1781.25, tax 267.1875)
    assert out["tax_accumulation"][0] == pytest.approx(187.5 + 267.1875)
    assert out["gross_wealth"][-1, 0] == pytest.approx(21857.8125)
    assert out["net_wealth"][-1, 0] == pytest.approx(21857.8125 - 0.15 * 9281.25)


def test_monthly_contributions_with_annual_rebalance_by_hand():
    rows = [[0.0, 0.0]] * 23 + [[0.0, 1.0]]
    out = run(rows, [plan(acc_years=2)], {**NOFX, "single_tax_pool": True}, keep_paths=True)
    # 12000 a side; B doubles; sell 6000 of B (gain 3000, tax 450); latent gain left 9000
    assert out["gross_wealth"][-1, 0] == pytest.approx(35550)
    assert out["net_wealth"][-1, 0] == pytest.approx(34200)


def test_contribution_follows_the_path_inflation():
    out = run([[0.0, 0.0]] * 12, [plan(equity_acc=0.0)], NOFX, ipca=0.01, keep_paths=True)
    expected = sum(1000 * 1.01 ** t for t in range(12))
    assert out["gross_wealth"][-1, 0] == pytest.approx(expected, rel=1e-6)
    assert out["wealth_at_retirement_real"][0] == pytest.approx(expected / 1.01 ** 12, rel=1e-6)
    assert out["deflator"][-1, 0] == pytest.approx(1.01 ** 12)


def test_glide_is_linear_or_a_single_switch():
    p = plan(equity_acc=0.8, equity_ret=0.4, glide_years=10, acc_years=20)
    got = [bl.equity_target(p, 12 * y) for y in (0, 9, 10, 15, 19, 20, 25)]
    assert got == pytest.approx([0.8, 0.8, 0.8, 0.6, 0.44, 0.4, 0.4])
    assert bl.equity_target(p, 12 * 11 - 1) == pytest.approx(0.8)
    assert bl.equity_target(p, 12 * 11) == pytest.approx(0.76)
    q = plan(equity_acc=0.8, equity_ret=0.4, acc_years=20)
    assert bl.equity_target(q, 12 * 20 - 1) == 0.8 and bl.equity_target(q, 12 * 20) == 0.4
    assert bl.equity_target(plan(equity_acc=0.8, equity_ret=0.3, acc_years=0, ret_years=1), 0) == pytest.approx(0.3)


def test_glide_reaches_the_retirement_target_in_the_last_month():
    p = plan(equity_acc=1.0, equity_ret=0.2, glide_years=1, acc_years=2)
    out = run([[0.0, 0.0]] * 24, [p], NOFX, keep_paths=True)
    assert out["weights"][-1, 0] == pytest.approx([0.8, 0.2])  # A (bonds), B (equity)
    assert out["weights"][11, 0] == pytest.approx([0.0, 1.0])  # year 1 is still all equity


def test_bond_mix_changes_along_the_glide():
    p = plan(bonds_ret={"A2": 1.0}, equity_ret=0.5, glide_years=1, acc_years=2)
    out = run([[0.0, 0.0, 0.0]] * 24, [p], NOFX, names=("A", "A2", "B"), keep_paths=True)
    assert out["weights"][11, 0] == pytest.approx([0.5, 0.0, 0.5])
    assert out["weights"][-1, 0] == pytest.approx([0.0, 0.5, 0.5])


def test_foreign_loss_does_not_offset_a_bond_gain():
    # 50/50 of 10000; month 12: A +100% -> 10000 (cost 5000), B -50% -> 2500 (cost 5000).
    # Rebalance sells 3750 of A, gain 1875, tax 281.25 (the loss on B is not realised). Left: A latent +3125,
    # B latent -2500. One pool: latent tax 0.15 x 625; separate pools: 0.15 x 3125.
    params = {**NOFX, "initial": 10000.0, "monthly": 0.0}
    rows = [[0.0, 0.0]] * 11 + [[1.0, -0.5]]
    sep = run(rows, [plan()], params, keep_paths=True)
    one = run(rows, [plan()], {**params, "single_tax_pool": True}, keep_paths=True)
    assert sep["tax_accumulation"][0] == pytest.approx(281.25)
    assert one["tax_accumulation"][0] == pytest.approx(281.25)
    assert one["net_wealth"][-1, 0] - sep["net_wealth"][-1, 0] == pytest.approx(0.15 * 2500, rel=1e-6)


def test_fx_cost_both_ways():
    out = run([[0.0, 0.0]] * 12, [plan(equity_acc=1.0)], {**PARAMS, "initial": 1000.0, "monthly": 0.0},
              keep_paths=True)
    assert out["gross_wealth"][-1, 0] == pytest.approx(1000 * (1 - 0.011))
    assert out["net_wealth"][-1, 0] == pytest.approx(1000 * (1 - 0.011) * (1 - 0.005))
    assert out["fx_cost"][0] == pytest.approx(11.0)


def test_bonds_pay_no_fx_cost():
    out = run([[0.0, 0.0]] * 12, [plan(equity_acc=0.0)], {**PARAMS, "initial": 1000.0, "monthly": 0.0},
              keep_paths=True)
    assert out["net_wealth"][-1, 0] == pytest.approx(1000.0) and out["fx_cost"][0] == 0


def test_rebalance_pays_fx_on_the_net_flow_only():
    # 50/50; B doubles; sell 250 of B (gain 125, tax 18.75) and bring 231.25 home
    params = {**PARAMS, "initial": 1000.0, "monthly": 0.0, "fx_cost_out": 0.0}
    out = run([[0.0, 0.0]] * 11 + [[0.0, 1.0]], [plan()], params, keep_paths=True)
    assert out["fx_cost"][0] == pytest.approx(0.005 * (250 - 0.15 * 125), rel=1e-5)


def test_batches_give_the_same_result():
    R = np.random.default_rng(3).normal(0.008, 0.05, (36, 5, 2))
    p = plan(equity_acc=0.8, equity_ret=0.4, glide_years=2, acc_years=3)
    others = [plan(equity_acc=a, equity_ret=0.2, glide_years=1, acc_years=3) for a in (0.6, 1.0)]
    alone, batch = run(R, [p], PARAMS), run(R, [*others, p], PARAMS)
    assert (alone["wealth_at_retirement_real"] == batch["wealth_at_retirement_real"][10:15]).all()


def test_label():
    p = plan(equity={"RSST": 0.45, "GDE": 0.55}, bonds_acc={"IMAB5": 1.0}, bonds_ret={"SELIC": 0.5, "IMAB5": 0.5},
             equity_acc=0.8, equity_ret=0.4, glide_years=10, rebalance="R2", acc_years=20, ret_years=30)
    assert bl.label(p) == "RSST45+GDE55 | IMAB5->SELIC50+IMAB550 | 80->40/10y | R2 | 20+30"
    assert bl.label({**p, "withdrawal": "fixed_real"}).endswith("| 20+30 | fixed_real")


# --- retirement --------------------------------------------------------------------------------------------------

def ret_plan(equity=0.5, rebalance="R3", ret_years=1, **kw):
    return plan(equity_acc=equity, rebalance=rebalance, acc_years=0, ret_years=ret_years, **kw)


RET = {**NOFX, "initial": 10000.0, "monthly": 0.0}


def b_value(out):
    return out["weights"][:, 0, 1] * out["gross_wealth"][:, 0]


def test_withdrawal_comes_from_bonds_only():
    out = run([[0.0, 0.0]] * 12, [ret_plan()], RET, keep_paths=True)
    assert out["income_real"][0, 0] == pytest.approx(400)
    assert b_value(out) == pytest.approx(np.full(12, 5000.0))
    assert out["bond_short_years"][0] == 0


def test_short_bonds_sell_equity_and_are_flagged():
    out = run([[0.0, 0.0]] * 12, [ret_plan(equity=0.99)], RET, keep_paths=True)
    assert out["income_real"][0, 0] == pytest.approx(400)
    assert b_value(out)[-1] == pytest.approx(9900 - 300)
    assert out["bond_short_years"][0] == 1
    assert out["ruin_year"][0] == -1


def test_no_bonds_at_all_does_not_divide_by_zero():
    out = run([[0.0, 0.0]] * 24, [ret_plan(equity=1.0, rebalance="R2", ret_years=2)], RET, keep_paths=True)
    assert np.isfinite(out["gross_wealth"]).all()
    assert out["income_real"][:, 0] == pytest.approx([400, 0.04 * 9600])
    assert out["bond_short_years"][0] == 2


def test_cdi_account_tax_falls_with_the_holding_period():
    out = run([[0.0, 0.0]] * 12, [ret_plan(equity=0.0)], {**RET, "initial": 30000.0}, cdi=0.01)
    expected = sum(100 - (0.225 if m <= 6 else 0.20) * (100 - 100 / 1.01 ** m) for m in range(1, 13))
    assert out["income_real"][0, 0] == pytest.approx(expected, rel=1e-5)
    assert out["tax_retirement"][0] == pytest.approx(1200 - expected, rel=1e-4)


def test_cdi_account_leftover_returns_to_bonds_in_january():
    out = run([[0.0, 0.0]] * 24, [ret_plan(equity=0.0, ret_years=2)], {**RET, "initial": 30000.0}, cdi=0.01,
              keep_paths=True)
    principal = 1200 - sum(100 / 1.01 ** m for m in range(1, 13))
    balance = principal * 1.01 ** 12
    left = balance - 0.20 * (balance - principal)
    assert out["gross_wealth"][12, 0] == pytest.approx((28800 + left) * 0.96, rel=1e-5)


@pytest.mark.parametrize("reinvest, carried", [(True, True), (False, False)])
def test_cdi_leftover_of_an_all_equity_retirement(reinvest, carried):
    params = {**RET, "initial": 30000.0, "reinvest_cdi_leftover": reinvest}
    out = run([[0.0, 0.0]] * 24, [ret_plan(equity=1.0, rebalance="R2", ret_years=2)], params, cdi=0.01,
              keep_paths=True)
    principal = 1200 - sum(100 / 1.01 ** m for m in range(1, 13))
    balance = principal * 1.01 ** 12
    left = balance - 0.20 * (balance - principal) if carried else 0.0  # False: the legacy engine dropped it
    assert out["gross_wealth"][12, 0] == pytest.approx((28800 + left) * 0.96, rel=1e-5)


def test_cdi_leftover_without_a_bond_target_goes_to_the_retirement_bond_mix():
    rows = [[0.0, 0.0, -0.99]] + [[0.0, 0.0, 0.0]] * 23  # A, A2, B: equity all but gone, the leftover beats the due
    out = run(rows, [ret_plan(equity=1.0, rebalance="R2", ret_years=2, bonds_ret={"A2": 1.0})],
              {**RET, "initial": 30000.0}, names=("A", "A2", "B"), cdi=0.01, keep_paths=True)
    bonds = out["weights"][12, 0, :2] * out["gross_wealth"][12, 0]
    assert bonds[0] == 0 and bonds[1] > 0


def test_income_is_in_real_terms():
    out = run([[0.0, 0.0]] * 12, [ret_plan(equity=0.0)], RET, ipca=0.01)
    assert out["income_real"][0, 0] == pytest.approx(sum(400 / 12 / 1.01 ** m for m in range(1, 13)), rel=1e-5)


def test_retirement_only_starts_from_the_initial_amount():
    out = run([[0.0, 0.0]] * 12, [ret_plan()], {**RET, "initial": 100.0})
    assert out["income_real"][0, 0] == pytest.approx(4.0)
    assert out["wealth_at_retirement_real"][0] == pytest.approx(100.0)


def crash(rebalance):
    rows = [[0.0, -0.5]] + [[0.0, 0.0]] * 35
    return run(rows, [ret_plan(rebalance=rebalance, ret_years=3)], RET, keep_paths=True)


@pytest.mark.parametrize("rebalance", ["R2", "R4"])
def test_r2_and_r4_never_buy_equity(rebalance):
    assert (np.diff(b_value(crash(rebalance))) <= 1e-3).all()


def test_r1_buys_equity_after_a_fall():
    b = b_value(crash("R1"))
    assert b[12] > b[11] + 100


def test_r2_sells_equity_above_target_into_bonds():
    out = run([[0.0, 0.0]] * 24, [ret_plan(rebalance="R2", ret_years=2)], RET, keep_paths=True)
    # the first January takes 400 from bonds, leaving equity at 5000/9600; R2 sells the excess
    assert out["weights"][0, 0] == pytest.approx([0.5, 0.5], abs=1e-6)


@pytest.mark.parametrize("rebalance", ["R3", "R4"])
def test_r3_and_r4_stay_put_inside_the_band(rebalance):
    out = run([[0.0, 0.17]] + [[0.0, 0.0]] * 11, [ret_plan(rebalance=rebalance, withdrawal_rate=0.0)], RET,
              keep_paths=True)
    assert b_value(out)[-1] == pytest.approx(5850)  # 53.9%: inside the band


def test_r3_acts_outside_the_band():
    out = run([[0.0, 0.3]] + [[0.0, 0.0]] * 11, [ret_plan(withdrawal_rate=0.0)], RET, keep_paths=True)
    assert b_value(out)[0] == pytest.approx(5750)  # 6500/11500 = 56.5% -> back to 50%


def test_r4_does_not_buy_equity_below_the_band():
    out = run([[0.0, -0.3]] + [[0.0, 0.0]] * 11, [ret_plan(rebalance="R4", withdrawal_rate=0.0)], RET,
              keep_paths=True)
    assert b_value(out)[-1] == pytest.approx(3500)


def test_plans_with_different_rules_in_one_batch():
    rows = [[0.0, -0.5]] + [[0.0, 0.0]] * 35
    both = run(rows, [ret_plan(rebalance="R1", ret_years=3), ret_plan(rebalance="R2", ret_years=3)], RET)
    assert both["final_real"] == pytest.approx([crash("R1")["final_real"][0], crash("R2")["final_real"][0]])


# --- fixed real withdrawal and ruin ------------------------------------------------------------------------------

@pytest.mark.parametrize("acc_years", [0, 1])
def test_fixed_real_withdrawal_follows_the_path_inflation(acc_years):
    p = ret_plan(equity=0.0, ret_years=2, withdrawal="fixed_real") | {"acc_years": acc_years}
    months = 12 * (acc_years + 2)
    out = run([[0.0, 0.0]] * months, [p], RET, ipca=0.01, keep_paths=True)
    second = 400 * 1.01 ** 12
    assert out["gross_wealth"][12 * acc_years + 12, 0] == pytest.approx(9600 - second)
    deflator = 1.01 ** (12 * acc_years)
    expected = [sum(w / 12 / (deflator * 1.01 ** (12 * y + m)) for m in range(1, 13))
                for y, w in enumerate((400, second))]
    assert out["income_real"][:, 0] == pytest.approx(expected)
    assert out["ruin_year"][0] == -1


def test_ruin_is_flagged_in_the_first_short_year_and_percent_never_ruins():
    rows = [[-0.5, -0.5]] + [[0.0, 0.0]] * 59
    plans = [ret_plan(rebalance="R2", ret_years=5, withdrawal_rate=0.3, withdrawal=w)
             for w in ("fixed_real", "percent")]
    out = run(rows, plans, RET)
    assert out["income_real"][:, 0] == pytest.approx([3000, 3000, 500, 0, 0])
    assert out["ruin_year"].tolist() == [2, -1]
    assert (out["income_real"][:, 1] > 0).all()


# --- no loss offset in the domestic compartment ------------------------------------------------------------------

THIRDS = {"A": 1 / 3, "A2": 1 / 3, "A3": 1 / 3}


def test_without_offset_each_domestic_gain_is_taxed_on_its_own():
    # 3000 each; month 12: A +20%, A2 -5%, A3 -90%. Rebalance to 2250 sells 1350 of A (gain 225) and 600 of A2
    # (loss 600/19). Left: A latent +375, A2 and A3 below cost.
    params = {**NOFX, "initial": 9000.0, "monthly": 0.0}
    rows = [[0.0] * 4] * 11 + [[0.2, -0.05, -0.9, 0.0]]
    p, names = plan(bonds_acc=THIRDS, equity_acc=0.0), ("A", "A2", "A3", "B")
    offset = run(rows, [p], params, names=names, keep_paths=True)
    plain = run(rows, [p], {**params, "bond_loss_offset": False}, names=names, keep_paths=True)
    assert offset["tax_accumulation"][0] == pytest.approx(0.15 * (225 - 600 / 19))
    assert plain["tax_accumulation"][0] == pytest.approx(0.15 * 225)
    assert offset["net_wealth"][-1, 0] == pytest.approx(offset["gross_wealth"][-1, 0])
    assert plain["net_wealth"][-1, 0] == pytest.approx(plain["gross_wealth"][-1, 0] - 0.15 * 375)


def test_without_offset_the_withdrawal_grosses_up_exactly():
    params = {**NOFX, "initial": 10000.0, "monthly": 0.0, "bond_loss_offset": False}
    rows = [[0.0, 0.0, 0.0]] * 24
    rows[11] = [0.5, -0.4, 0.0]
    p = plan(bonds_acc={"A": 0.5, "A2": 0.5}, equity_acc=0.0, ret_years=1)
    out = run(rows, [p], params, names=("A", "A2", "B"))
    assert out["income_real"][0, 0] == pytest.approx(0.04 * out["wealth_at_retirement_real"][0])
    assert out["bond_short_years"][0] == 0


# --- output and validation ---------------------------------------------------------------------------------------

def test_output_is_plain_arrays_and_float32_agrees():
    rng = np.random.default_rng(4)
    R = rng.normal(0.008, 0.05, (36, 3, 2))
    plans = [plan(acc_years=2, ret_years=1, equity_ret=0.3, glide_years=1)]
    wide = run(R, plans, PARAMS, cdi=0.008, ipca=0.004)
    narrow = run(R, plans, PARAMS, cdi=0.008, ipca=0.004, dtype=np.float32)
    assert narrow["income_real"].dtype == np.float32 and wide["income_real"].dtype == np.float64
    for key in ("wealth_at_retirement_real", "income_real", "final_real"):
        assert narrow[key] == pytest.approx(wide[key], rel=1e-4)
    assert wide["labels"] == [bl.label(plans[0])]
    assert not {"net_wealth", "weights"} & set(wide)
    json.dumps({k: v if isinstance(v, list) else v.tolist() for k, v in wide.items()})


def check(message, plans=None, params=None, shape=(12, 1, 2), cdi=None, ipca=None, names=("A", "B")):
    with pytest.raises(ValueError, match=message):
        bl.simulate(np.zeros(shape), np.zeros(shape[:2]) if cdi is None else cdi,
                    np.zeros(shape[:2]) if ipca is None else ipca, list(names),
                    [plan()] if plans is None else plans, PARAMS if params is None else params)


def test_rejects_bad_matrices():
    check("months, paths, assets", shape=(12, 2), cdi=np.zeros(12), ipca=np.zeros(12))
    check("cdi and ipca", cdi=np.zeros((12, 2)))
    check("cdi and ipca", ipca=np.zeros((11, 1)))
    check("names has 1", names=("A",))
    check("12 months", shape=(11, 1, 2))


@pytest.mark.parametrize(("change", "message"), [
    ({"equity": {"C": 1.0}}, "not in names"),
    ({"equity": {"A": 1.0}}, "domestic"),
    ({"bonds_acc": {"B": 1.0}}, "domestic"),
    ({"bonds_ret": {"B": 1.0}}, "domestic"),
    ({"equity": {"B": 0.9}}, "sum to 1"),
    ({"equity_acc": 1.1}, "between 0 and 1"),
    ({"equity_ret": -0.1}, "between 0 and 1"),
    ({"glide_years": 2}, "glide_years"),
    ({"glide_years": -1}, "glide_years"),
    ({"acc_years": -1}, "horizon"),
    ({"acc_years": 0}, "horizon"),
    ({"ret_years": -1}, "horizon"),
    ({"rebalance": "R5"}, "rebalance"),
    ({"withdrawal": "vpw"}, "withdrawal"),
    ({"rv": 1}, "unknown plan key"),
])
def test_rejects_bad_plans(change, message):
    check(message, plans=[plan(**change)])


def test_rejects_incomplete_or_mixed_plans():
    check("missing plan key", plans=[{"equity": {"B": 1.0}}])
    check("no plans", plans=[])
    check("group the plans by horizon", plans=[plan(), plan(acc_years=2)])


@pytest.mark.parametrize(("change", "message"), [
    ({"cdi_tax": []}, "cdi_tax"),
    ({"cdi_tax": [[6, 0.225]]}, "cdi_tax"),
    ({"single_tax_pool": True, "bond_loss_offset": False}, "bond_loss_offset"),
    ({"compartment": {}}, "unknown params key"),
])
def test_rejects_bad_params(change, message):
    check(message, params={**PARAMS, **change})


def test_rejects_missing_params():
    check("missing params key", params={"initial": 0.0})


# --- a monthly equity target per path, one-way rebalance while accumulating --------------------------------------

def path_plan(path, **kw):
    return {"equity": {"B": 1.0}, "bonds_acc": {"A": 1.0}, "rebalance": "R4", "acc_years": 1, "ret_years": 0,
            "equity_path": path, **kw}


def test_constant_equity_path_is_the_constant_target():
    R = np.random.default_rng(5).normal(0.008, 0.05, (36, 4, 2))
    horizon = {"acc_years": 2, "ret_years": 1}
    fixed = run(R, [plan(equity_acc=0.4, rebalance="R4", **horizon)], PARAMS, cdi=0.008, ipca=0.004,
                keep_paths=True)
    path = run(R, [path_plan(np.full(36, 0.4), **horizon)], PARAMS, cdi=0.008, ipca=0.004, keep_paths=True)
    for key in ("gross_wealth", "net_wealth", "income_real", "final_real", "tax_accumulation", "fx_cost"):
        assert (path[key] == fixed[key]).all(), key
    assert path["labels"][0].endswith("| path") and "->0/" not in path["labels"][0]


def test_contribution_goes_to_the_side_below_the_path_target_without_selling():
    path = np.r_[np.full(6, 0.6), np.full(6, 0.2)]
    out = run([[0.0, 0.0]] * 12, [path_plan(path)], NOFX, keep_paths=True)
    b = b_value(out)
    assert b[5] == pytest.approx(3600)
    assert b[6] == pytest.approx(3600) and out["weights"][6, 0] == pytest.approx([3400 / 7000, 3600 / 7000])
    assert out["tax_accumulation"][0] == 0


def test_one_way_never_sells_bonds_and_trims_equity_at_the_year_end():
    params = {**NOFX, "initial": 10000.0, "monthly": 0.0, "single_tax_pool": True}
    up = [[0.0, 0.0]] * 11 + [[1.0, 0.0]] + [[0.0, 0.0]] * 12  # bonds double: a two-way rebalance would sell them
    both = run(up, [plan(acc_years=2)], params, keep_paths=True)
    one = run(up, [plan(acc_years=2, acc_rebalance="one_way")], params, keep_paths=True)
    assert both["tax_accumulation"][0] > 0 and one["tax_accumulation"][0] == 0
    assert one["gross_wealth"][-1, 0] == pytest.approx(15000)
    down = [[0.0, 0.0]] * 11 + [[0.0, 1.0]]  # equity doubles: sell 2500 of B, gain 1250, tax 187.50
    out = run(down, [plan(acc_rebalance="one_way")], params, keep_paths=True)
    assert out["tax_accumulation"][0] == pytest.approx(187.5)
    assert out["weights"][-1, 0] == pytest.approx([7312.5 / 14812.5, 7500 / 14812.5])  # the tax leaves the bond side


def test_year_end_rebalance_uses_the_next_month_of_the_path():
    params = {**NOFX, "initial": 10000.0, "monthly": 0.0}
    path = np.r_[np.full(12, 0.5), np.full(12, 0.2)]
    out = run([[0.0, 0.0]] * 24, [path_plan(path, acc_years=2, acc_rebalance="one_way")], params, keep_paths=True)
    assert out["weights"][11, 0] == pytest.approx([0.8, 0.2])


def test_each_path_follows_its_own_target():
    path = np.stack([np.full(12, 0.2), np.full(12, 0.8)], axis=1)
    out = run(np.zeros((12, 2, 2)), [path_plan(path), plan(equity_acc=0.5)], NOFX, keep_paths=True)
    assert out["weights"][-1, :, 1] == pytest.approx([0.2, 0.8, 0.5, 0.5])
    one = run(np.zeros((12, 2, 2)), [path_plan(np.full(12, 0.3))], NOFX, keep_paths=True)
    assert one["weights"][-1, :, 1] == pytest.approx([0.3, 0.3])


def test_retirement_band_uses_the_target_of_the_month():
    path = np.r_[np.full(6, 0.5), np.full(6, 0.3)]
    p = path_plan(path, acc_years=0, ret_years=1, withdrawal_rate=0.0)
    out = run([[0.0, 0.0]] * 12, [p], RET, keep_paths=True)
    b = b_value(out)
    assert b[5] == pytest.approx(5000) and b[6] == pytest.approx(3000)


def test_equity_target_reads_the_path():
    path = np.linspace(0.2, 0.6, 12)
    assert bl.equity_target(path_plan(path), 3) == pytest.approx(path[3])


@pytest.mark.parametrize(("change", "message"), [
    ({"equity_path": np.full(11, 0.5)}, "at least 12 months"),
    ({"equity_path": np.full((12, 1, 1), 0.5)}, "months, paths"),
    ({"equity_path": np.full((12, 3), 0.5)}, "columns"),
    ({"equity_path": np.full(12, 1.1)}, "between 0 and 1"),
    ({"equity_path": np.full(12, np.nan)}, "between 0 and 1"),
    ({"glide_years": 1}, "glide_years"),
    ({"equity_acc": 0.5}, "replaces"),
    ({"acc_rebalance": "never"}, "acc_rebalance"),
])
def test_rejects_bad_equity_paths(change, message):
    check(message, plans=[path_plan(np.full(12, 0.5)) | change])
