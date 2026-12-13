"""Monthly life-cycle engine in BRL: accumulation with a glide path, then retirement with yearly withdrawals into a
CDI account, two tax compartments (domestic and foreign) and FX costs both ways.

Ported and adapted from the legacy life-cycle study (`bt/lifecycle.py`), not rewritten. The other engines do not
cover it: `retirement.lifecycle` is a daily, phase-based Monte Carlo in USD without tax compartments, FX or a CDI
account; `core.sim.Book` holds one portfolio at a time, and this needs plans x paths rows at once.

Vectorised over N = P plans x S paths (plan-major: row n = p*S + s). All plans of one call share the horizon
(acc_years, ret_years) and see the same S paths.

Conventions:
- the contribution goes in at the start of the month, before the return; rebalancing and tax at the end of it;
- the yearly rebalance counts months from the start of the path; at the end of year y the target becomes that of
  year y+1, so the glide path steps coincide with the rebalance;
- each January of retirement what is left in the CDI account goes back to the bonds; a plan with no bond target
  (all equity) puts it in its `bonds_ret` mix, where that January's withdrawal takes it first;
- tax on realisation, average cost, losses carried inside the compartment only; "net wealth" is the value if
  everything were sold that month, less the latent tax and the FX cost of bringing the foreign part home.

A plan is a plain dict:
    equity, bonds_acc, bonds_ret   {asset: weight}; equity is foreign, bonds are domestic; bonds_ret = bonds_acc
    equity_acc, equity_ret         equity target while accumulating / retired; equity_ret = equity_acc
    glide_years (0)                years over which the target moves before retirement
    equity_path                    equity target of each month, (months,) or (months, paths); replaces equity_acc,
                                   equity_ret and glide_years. The contribution, the retirement rule and the initial
                                   amount of month t use row t; the yearly rebalance uses row t+1, the next year's
    acc_rebalance ("both")         yearly rebalance while accumulating: "both" ways or "one_way" (equity->bonds only)
    rebalance                      retirement rule: R1 yearly both ways, R2 yearly equity->bonds only,
                                   R3 band both ways, R4 band equity->bonds only
    acc_years, ret_years (30)
    withdrawal_rate (0.04)
    withdrawal ("percent")         "percent" of current net wealth every January, or "fixed_real": the rate times net
                                   wealth at the first January of retirement, then corrected by the path's inflation
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

RULES = ("R1", "R2", "R3", "R4")
WITHDRAWALS = ("percent", "fixed_real")
ACC_REBALANCES = ("both", "one_way")
_REQUIRED_PLAN = ("equity", "bonds_acc", "equity_acc", "rebalance", "acc_years")
_PLAN_KEYS = (*_REQUIRED_PLAN, "bonds_ret", "equity_ret", "glide_years", "ret_years", "withdrawal_rate",
              "withdrawal", "equity_path", "acc_rebalance")
_REQUIRED_PARAMS = ("initial", "monthly", "tax_rate", "cdi_tax", "fx_cost_out", "fx_cost_in", "band", "domestic")
_PARAM_KEYS = (*_REQUIRED_PARAMS, "single_tax_pool", "bond_loss_offset", "reinvest_cdi_leftover")


def _plan(plan: dict) -> dict:
    """`plan` with the defaults filled in, after checking everything that does not depend on the assets."""
    if unknown := sorted(set(plan) - set(_PLAN_KEYS)):
        raise ValueError(f"unknown plan key(s) {unknown}; known keys are {list(_PLAN_KEYS)}")
    has_path = "equity_path" in plan
    required = [k for k in _REQUIRED_PLAN if not (has_path and k == "equity_acc")]
    if missing := [k for k in required if k not in plan]:
        raise ValueError(f"missing plan key(s) {missing}")
    if has_path and (both := [k for k in ("equity_acc", "equity_ret") if k in plan]):
        raise ValueError(f"equity_path replaces {both}: drop them")
    p = {"bonds_ret": plan["bonds_acc"], "glide_years": 0, "ret_years": 30, "withdrawal_rate": 0.04,
         "withdrawal": "percent", "acc_rebalance": "both", **plan}
    if not has_path:
        p.setdefault("equity_ret", p["equity_acc"])
    A, Y = p["acc_years"], p["ret_years"]
    if A < 0 or Y < 0 or A + Y == 0:
        raise ValueError(f"horizon needs acc_years >= 0, ret_years >= 0 and at least one year, got {A} + {Y}")
    if not 0 <= p["glide_years"] <= A:
        raise ValueError(f"glide_years must be between 0 and acc_years ({A}), got {p['glide_years']}")
    if has_path:
        p["equity_path"] = _check_path(p["equity_path"], 12 * (A + Y))
        if p["glide_years"]:
            raise ValueError(f"equity_path is the glide path: glide_years must be 0, got {p['glide_years']}")
    else:
        for key in ("equity_acc", "equity_ret"):
            if not 0 <= p[key] <= 1:
                raise ValueError(f"{key} must be between 0 and 1, got {p[key]}")
    for key in ("equity", "bonds_acc", "bonds_ret"):
        if abs(sum(p[key].values()) - 1) > 1e-9:
            raise ValueError(f"the weights of {key} must sum to 1, got {p[key]}")
    if p["rebalance"] not in RULES:
        raise ValueError(f"rebalance must be one of {list(RULES)}, got {p['rebalance']!r}")
    if p["withdrawal"] not in WITHDRAWALS:
        raise ValueError(f"withdrawal must be one of {list(WITHDRAWALS)}, got {p['withdrawal']!r}")
    if p["acc_rebalance"] not in ACC_REBALANCES:
        raise ValueError(f"acc_rebalance must be one of {list(ACC_REBALANCES)}, got {p['acc_rebalance']!r}")
    return p


def _check_path(path, months: int) -> np.ndarray:
    """`path` as a (months, columns) array of equity targets."""
    x = np.asarray(path, float)
    if x.ndim == 1:
        x = x[:, None]
    if x.ndim != 2:
        raise ValueError(f"equity_path must be (months,) or (months, paths), got shape {x.shape}")
    if len(x) < months:
        raise ValueError(f"equity_path needs at least {months} months, got {len(x)}")
    if not ((x >= 0) & (x <= 1)).all():
        raise ValueError("equity_path values must be between 0 and 1")
    return x


def _mix_label(mix: dict) -> str:
    if len(mix) == 1:
        return next(iter(mix))
    return "+".join(f"{n}{round(w * 100)}" for n, w in mix.items())


def label(plan: dict) -> str:
    """One-line name of a plan."""
    p = _plan(plan)
    mixes = f"{_mix_label(p['equity'])} | {_mix_label(p['bonds_acc'])}->{_mix_label(p['bonds_ret'])}"
    target = "" if "equity_path" in p else (f" | {p['equity_acc'] * 100:.0f}->{p['equity_ret'] * 100:.0f}/"
                                            f"{p['glide_years']}y")
    text = f"{mixes}{target} | {p['rebalance']} | {p['acc_years']}+{p['ret_years']}"
    if p["withdrawal"] != "percent":
        text = f"{text} | {p['withdrawal']}"
    return f"{text} | path" if "equity_path" in p else text


def _phase(p: dict, year: int) -> float:
    """Fraction of the transition done in `year` (0 = full accumulation, 1 = retirement)."""
    A, G = p["acc_years"], p["glide_years"]
    if year >= A:
        return 1.0
    if G == 0 or year <= A - G:
        return 0.0
    return (year - (A - G)) / G


def _equity_in_year(p: dict, year: int) -> float:
    if "equity_path" in p:  # placeholder: `simulate` takes the target of each month from the path
        return 0.0
    return p["equity_acc"] + (p["equity_ret"] - p["equity_acc"]) * _phase(p, year)


def equity_target(plan: dict, month: int) -> float | np.ndarray:
    """Equity target weight of `plan` in month `month` of the path (one per path with a two-dimensional
    `equity_path`)."""
    p = _plan(plan)
    if "equity_path" not in p:
        return _equity_in_year(p, month // 12)
    row = p["equity_path"][month]
    return float(row[0]) if len(row) == 1 else row


def _sides(p: dict, year: int, names: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Weight per asset inside the equity side and inside the bond side in `year`."""
    f = _phase(p, year)
    equity, bonds = np.zeros(len(names)), np.zeros(len(names))
    for n, x in p["equity"].items():
        equity[names.index(n)] += x
    for mix, k in ((p["bonds_acc"], 1 - f), (p["bonds_ret"], f)):
        for n, x in mix.items():
            bonds[names.index(n)] += k * x
    return equity, bonds


def _weights(p: dict, year: int, names: list[str]) -> np.ndarray:
    """Target weight per asset in `year`."""
    share = _equity_in_year(p, year)
    equity, bonds = _sides(p, year, names)
    return share * equity + (1 - share) * bonds


class _Book:
    """Value and cost per asset, and the loss carried forward per compartment."""

    def __init__(self, N: int, is_ext: np.ndarray, params: dict, dtype: type) -> None:
        K = len(is_ext)
        self.val = np.zeros((N, K), dtype)
        self.basis = np.zeros((N, K), dtype)
        self.carry = np.zeros((N, 2), dtype)
        self.is_ext = is_ext
        self.pool = np.zeros(K, int) if params.get("single_tax_pool", False) else is_ext.astype(int)
        self.offset = params.get("bond_loss_offset", True)  # False: domestic losses offset nothing
        self.rate, self.fx_out, self.fx_in = params["tax_rate"], params["fx_cost_out"], params["fx_cost_in"]
        self.tax = np.zeros(N, dtype)
        self.fx_cost = np.zeros(N, dtype)

    def _pool_sum(self, x: np.ndarray) -> np.ndarray:
        return np.stack([x[:, self.pool == 0].sum(1), x[:, self.pool == 1].sum(1)], 1)

    def sell(self, amount: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Sell `amount` (N, K) at market value. Returns the cash net of tax on each side (domestic, foreign)."""
        frac = np.divide(amount, self.val, out=np.zeros_like(self.val), where=self.val > 0)
        gain = amount - self.basis * frac
        self.basis -= self.basis * frac
        self.val -= amount
        net = self._pool_sum(gain) - self.carry
        has = self._pool_sum(amount) > 0
        tx = np.where(has, self.rate * np.maximum(net, 0), 0)
        self.carry = np.where(has, np.maximum(-net, 0), self.carry)
        if not self.offset:
            tx[:, 0] = self.rate * np.maximum(gain[:, ~self.is_ext], 0).sum(1)
            self.carry[:, 0] = 0
        self.tax += tx.sum(1)
        # the tax leaves the side of each sale, in proportion to what each side sold inside the compartment
        sold_ext = amount[:, self.is_ext].sum(1)
        sold_br = amount[:, ~self.is_ext].sum(1)
        tax_per_amount = np.divide(tx, self._pool_sum(amount), out=np.zeros_like(tx), where=self._pool_sum(amount) > 0)
        per_asset_tax = amount * tax_per_amount[:, self.pool]
        return sold_br - per_asset_tax[:, ~self.is_ext].sum(1), sold_ext - per_asset_tax[:, self.is_ext].sum(1)

    def buy(self, br_cash: np.ndarray, ext_cash: np.ndarray, want: np.ndarray) -> None:
        """Buy `want` (N, K) with cash held at home and abroad, crossing the border only with the net flow."""
        want_ext = np.where(self.is_ext, want, 0).sum(1)
        want_br = np.where(self.is_ext, 0, want).sum(1)
        go = np.maximum(want_ext - ext_cash, 0)  # home -> abroad
        go = np.minimum(go, np.maximum(br_cash, 0))
        back = np.maximum(ext_cash - want_ext, 0)  # abroad -> home
        self.fx_cost += self.fx_out * go + self.fx_in * back
        ext_avail = ext_cash + go * (1 - self.fx_out) - back
        br_avail = br_cash - go + back * (1 - self.fx_in)
        sc_ext = np.divide(ext_avail, want_ext, out=np.zeros_like(ext_avail), where=want_ext > 0)
        sc_br = np.divide(br_avail, want_br, out=np.zeros_like(br_avail), where=want_br > 0)
        add = want * np.where(self.is_ext, sc_ext[:, None], sc_br[:, None])
        self.val += add
        self.basis += add

    def liq(self) -> np.ndarray:
        """Net wealth: everything sold now, less latent tax and the FX cost of the foreign part."""
        latent = self._pool_sum(self.val - self.basis) - self.carry
        tax = self.rate * np.maximum(latent, 0)
        gains = np.maximum(self.val - self.basis, 0)
        if not self.offset:
            tax[:, 0] = self.rate * gains[:, ~self.is_ext].sum(1)
        ext_val = self.val[:, self.is_ext].sum(1)
        if self.pool.max() == 1:
            ext_tax = tax[:, 1]
        else:
            total = gains.sum(1)
            ext_tax = tax[:, 0] * np.divide(gains[:, self.is_ext].sum(1), total, out=np.zeros_like(ext_val),
                                            where=total > 0)
        return self.val.sum(1) - tax.sum(1) - self.fx_in * np.maximum(ext_val - ext_tax, 0)


def _invest(book: _Book, cash: np.ndarray, w: np.ndarray, smart: bool) -> None:
    """Invest home cash; `smart` fills what is below target first."""
    if smart:
        total = book.val.sum(1) + cash
        gap = np.maximum(w * total[:, None] - book.val, 0)
        gsum = gap.sum(1)
        fill = np.where(gsum[:, None] > 0, gap * np.minimum(1, cash / np.where(gsum > 0, gsum, 1))[:, None], 0)
        want = fill + (cash - fill.sum(1))[:, None] * w
    else:
        want = cash[:, None] * w
    book.buy(cash, np.zeros_like(cash), want)


def _rebalance(book: _Book, w: np.ndarray, due: np.ndarray) -> None:
    """Back to the weights `w` in the rows `due`, both ways."""
    target = w * book.val.sum(1)[:, None]
    sell = np.where(due[:, None], np.maximum(book.val - target, 0), 0)
    if not sell.any():
        return
    br, ext = book.sell(sell)
    want = np.where(due[:, None], np.maximum(target - book.val, 0), 0)
    book.buy(br, ext, want)


def _one_way(book: _Book, w: np.ndarray, due: np.ndarray) -> None:
    """R2/R4: if equity is above target, sell the excess and buy bonds towards target. Never bonds for equity."""
    tot = book.val.sum(1)
    target = w * tot[:, None]
    ext = book.is_ext
    excess = book.val[:, ext].sum(1) - target[:, ext].sum(1)
    due = due & (excess > 1e-9 * np.maximum(tot, 1))
    if not due.any():
        return
    over = np.where(ext, np.maximum(book.val - target, 0), 0)
    osum = over.sum(1)
    sell = over * np.where(due, np.divide(excess, osum, out=np.zeros_like(osum), where=osum > 0), 0)[:, None]
    br, ext_cash = book.sell(sell)
    want = np.where(due[:, None] & ~ext, np.maximum(target - book.val, 0), 0)
    book.buy(br, ext_cash, want)


def _withdraw(book: _Book, due: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Sell bonds (then equity) to cover `due` net of tax. Returns the deposit and the "bonds were short" mark."""
    rate, fx_in = book.rate, book.fx_in
    br_mask = ~book.is_ext
    val_rf = book.val[:, br_mask].sum(1)
    if book.offset:
        basis_rf = book.basis[:, br_mask].sum(1)
        g = np.maximum(1 - np.divide(basis_rf, val_rf, out=np.ones_like(val_rf), where=val_rf > 0), 0)
    else:  # the sale is pro rata, so the taxed share is the sum of the gains alone
        gains = np.maximum(book.val - book.basis, 0)[:, br_mask].sum(1)
        g = np.divide(gains, val_rf, out=np.zeros_like(val_rf), where=val_rf > 0)
    gross = np.minimum(due / (1 - rate * g), val_rf)
    frac = np.divide(gross, val_rf, out=np.zeros_like(val_rf), where=val_rf > 0)
    br, _ = book.sell(np.where(br_mask, book.val * frac[:, None], 0))
    short = np.maximum(due - br, 0)
    lack = short > 1e-6 * np.maximum(due, 1)
    deposit = br
    if lack.any():
        val_x = book.val[:, book.is_ext].sum(1)
        basis_x = book.basis[:, book.is_ext].sum(1)
        gx = np.maximum(1 - np.divide(basis_x, val_x, out=np.ones_like(val_x), where=val_x > 0), 0)
        gross_x = np.where(lack, np.minimum(short / ((1 - rate * gx) * (1 - fx_in)), val_x), 0)
        fx_ = np.divide(gross_x, val_x, out=np.zeros_like(val_x), where=val_x > 0)
        _, ext = book.sell(np.where(book.is_ext, book.val * fx_[:, None], 0))
        book.fx_cost += fx_in * ext
        deposit = deposit + ext * (1 - fx_in)
    return deposit, lack


class _Lazy:
    """Computed on demand, keeping only the last value: memory does not grow with plans x horizon."""

    def __init__(self, f: Callable[[int], np.ndarray]) -> None:
        self.f, self.k, self.v = f, None, None

    def __getitem__(self, k: int) -> np.ndarray:
        if k != self.k:
            self.k, self.v = k, self.f(k)
        return self.v


def _check_params(params: dict) -> None:
    if unknown := sorted(set(params) - set(_PARAM_KEYS)):
        raise ValueError(f"unknown params key(s) {unknown}; known keys are {list(_PARAM_KEYS)}")
    if missing := [k for k in _REQUIRED_PARAMS if k not in params]:
        raise ValueError(f"missing params key(s) {missing}")
    if not any(limit >= 12 for limit, _ in params["cdi_tax"]):
        raise ValueError("cdi_tax needs [month_limit, rate] rows that reach month 12")
    if params.get("single_tax_pool", False) and not params.get("bond_loss_offset", True):
        raise ValueError("bond_loss_offset=False needs separate compartments: drop single_tax_pool")


def _check_inputs(R: np.ndarray, cdi: np.ndarray, ipca: np.ndarray, names: list[str], plans: list[dict],
                  domestic: set[str]) -> None:
    if R.ndim != 3:
        raise ValueError(f"R must be (months, paths, assets), got shape {R.shape}")
    T, S, K = R.shape
    if cdi.shape != (T, S) or ipca.shape != (T, S):
        raise ValueError(f"cdi and ipca must be (months, paths) = {(T, S)}, got {cdi.shape} and {ipca.shape}")
    if len(names) != K:
        raise ValueError(f"names has {len(names)} entries for {K} assets in R")
    if not plans:
        raise ValueError("no plans to simulate")
    horizon = plans[0]["acc_years"], plans[0]["ret_years"]
    if any((p["acc_years"], p["ret_years"]) != horizon for p in plans):
        raise ValueError("one horizon per call: group the plans by horizon (acc_years, ret_years)")
    if T < 12 * sum(horizon):
        raise ValueError(f"the paths have {T} months and the horizon needs {12 * sum(horizon)} months")
    for p in plans:
        if "equity_path" in p and p["equity_path"].shape[1] not in (1, S):
            raise ValueError(f"equity_path has {p['equity_path'].shape[1]} columns for {S} paths")
        for key in ("equity", "bonds_acc", "bonds_ret"):
            if missing := [n for n in p[key] if n not in names]:
                raise ValueError(f"{key} asset(s) {missing} not in names {names}")
            home = key != "equity"
            if wrong := [n for n in p[key] if (n in domestic) != home]:
                raise ValueError(f"{key} asset(s) {wrong} on the wrong side of params['domestic']: equity is "
                                 "foreign and bonds are domestic")


def simulate(R: np.ndarray, cdi: np.ndarray, ipca: np.ndarray, names: Sequence[str], plans: Sequence[dict],
             params: dict, *, keep_paths: bool = False, keep_weights: bool = False,
             dtype: type = np.float64) -> dict:
    """Run every plan over every path.

    `R` is (months, paths, assets) of monthly BRL returns in the order of `names`; `cdi` and `ipca` are
    (months, paths). `params`: initial, monthly, tax_rate, cdi_tax ([month_limit, rate] by month of the year of the
    withdrawal), fx_cost_out, fx_cost_in, band, domestic (assets of the domestic compartment), single_tax_pool
    (False), bond_loss_offset (True) and reinvest_cdi_leftover (True; False only to match the legacy engine).

    Returns a dict of arrays over N = plans x paths rows (Y = ret_years, H = months of the horizon):
    wealth_at_retirement_real (N), income_real (Y, N), final_real (N), tax_accumulation, tax_retirement, fx_cost,
    bond_short_years (N), ruin_year (N; first retirement year, from 0, paid short; -1 = never) and labels (one per
    plan). `keep_paths` adds net_wealth, gross_wealth and deflator (H, N); `keep_weights` adds weights (H, N, K).
    """
    names = list(names)
    plans = [_plan(p) for p in plans]
    _check_params(params)
    domestic = set(params["domestic"])
    _check_inputs(R, cdi, ipca, names, plans, domestic)

    T, S, K = R.shape
    A, Y = plans[0]["acc_years"], plans[0]["ret_years"]
    H = 12 * (A + Y)
    P = len(plans)
    N = P * S
    book = _Book(N, np.array([n not in domestic for n in names]), params, dtype)
    # weights (P, K) per year and deflator (H, S), expanded to N rows only in the month they are used
    Wp = {y: np.array([_weights(p, y, names) for p in plans], dtype) for y in range(A + Y + 1)}
    W = _Lazy(lambda y: np.repeat(Wp[y], S, axis=0))
    pathed = [i for i, p in enumerate(plans) if "equity_path" in p]

    def month_weights(t: int, year: int) -> np.ndarray:
        """Weights (N, K) of month `t` with the bond mix of `year`."""
        if not pathed:
            return W[year]
        w = W[year].copy()
        for i in pathed:
            path = plans[i]["equity_path"]
            share = path[min(t, len(path) - 1)][:, None]
            equity, bonds = _sides(plans[i], year, names)
            w[i * S:(i + 1) * S] = share * equity + (1 - share) * bonds
        return w
    defl = np.cumprod(1 + ipca[:H].astype(np.float64), axis=0).astype(dtype)
    deflN = _Lazy(lambda t: np.tile(defl[t], P))
    out = {"wealth_at_retirement_real": np.zeros(N, dtype), "income_real": np.zeros((Y, N), dtype),
           "final_real": np.zeros(N, dtype), "tax_accumulation": np.zeros(N, dtype),
           "tax_retirement": np.zeros(N, dtype), "fx_cost": np.zeros(N, dtype),
           "bond_short_years": np.zeros(N, dtype), "ruin_year": np.full(N, -1),
           "labels": [label(p) for p in plans]}
    if keep_paths:
        out.update(net_wealth=np.empty((H, N), dtype), gross_wealth=np.empty((H, N), dtype),
                   deflator=np.tile(defl, (1, P)))
    if keep_weights:
        out["weights"] = np.empty((H, N, K), dtype)
    if A == 0:
        _invest(book, np.full(N, params["initial"], dtype), month_weights(0, 0), smart=False)
        out["wealth_at_retirement_real"][:] = book.liq()

    rule = np.repeat(np.array([p["rebalance"] for p in plans]), S)
    fixed = np.repeat(np.array([p["withdrawal"] == "fixed_real" for p in plans]), S)
    wr = np.repeat(np.array([p["withdrawal_rate"] for p in plans], dtype), S)
    acc_one = np.repeat(np.array([p["acc_rebalance"] == "one_way" for p in plans]), S)
    two_way_jan, one_way_jan = rule == "R1", rule == "R2"
    band_two, band_one = rule == "R3", rule == "R4"
    cdi_tax = sorted(params["cdi_tax"])
    band = params["band"]
    # False: the legacy engine, which dropped the leftover of a plan with no bond target
    reinvest = params.get("reinvest_cdi_leftover", True)
    bonds_ret = np.zeros((P, K), dtype)
    for i, p in enumerate(plans):
        for n, x in p["bonds_ret"].items():
            bonds_ret[i, names.index(n)] = x
    bonds_ret = np.repeat(bonds_ret, S, axis=0)
    principal = np.zeros(N, dtype)  # CDI account: principal not yet withdrawn and its growth factor
    growth = np.ones(N, dtype)
    due = np.zeros(N, dtype)  # this year's withdrawal
    cdi_paid = np.zeros(N, dtype)
    # "fixed_real": the rate applies to each path's own wealth at retirement (the classic rule). Upgrade: a
    # `withdrawal_amount` key for one absolute real value across paths.
    first_due = np.zeros(N, dtype)
    first_defl = np.ones(N, dtype)

    def close_account() -> np.ndarray:
        """Redeem the whole CDI account, taxed at the lowest rate of the table, and return the net cash."""
        nonlocal principal
        bal = principal * growth
        tx = cdi_tax[-1][1] * np.maximum(bal - principal, 0)
        cdi_paid[:] += tx
        principal = np.zeros(N, dtype)
        return bal - tx

    for t in range(H):
        year = t // 12
        if t < 12 * A:
            cash = np.full(N, params["monthly"], dtype) * (deflN[t - 1] if t > 0 else 1)
            if t == 0:
                cash = cash + params["initial"]
            _invest(book, cash, month_weights(t, year), smart=t > 0)
        elif t % 12 == 0:  # January of retirement
            wy = month_weights(t, year)
            back = close_account()
            if back.any():
                bonds = np.where(book.is_ext, 0, wy)
                total = bonds.sum(1, keepdims=True)
                mix = bonds / np.maximum(total, 1e-12)
                _invest(book, back, np.where(total > 0, mix, bonds_ret) if reinvest else mix, smart=True)
            percent_due = wr * book.liq()
            if t == 12 * A:
                first_due = percent_due
                first_defl = deflN[t - 1] if t > 0 else first_defl
            inflation = (deflN[t - 1] if t > 0 else first_defl) / first_defl
            due = np.where(fixed, first_due * inflation, percent_due)
            deposit, lack = _withdraw(book, due)
            out["bond_short_years"] += lack
            ruined = (due > 0) & (deposit < due * (1 - 1e-6))
            out["ruin_year"][ruined & (out["ruin_year"] < 0)] = year - A
            principal, growth = deposit.astype(dtype), np.ones(N, dtype)
            _rebalance(book, wy, two_way_jan)
            _one_way(book, wy, one_way_jan)
        book.val *= 1 + np.tile(R[t], (P, 1)).astype(dtype)
        if t < 12 * A and (t + 1) % 12 == 0:
            next_w = month_weights(t + 1, year + 1)
            _rebalance(book, next_w, ~acc_one)
            if acc_one.any():
                _one_way(book, next_w, acc_one)
        if t >= 12 * A:  # end of a retired month: the account earns, pays 1/12, and the band is checked
            growth *= 1 + np.tile(cdi[t].astype(dtype), P)
            m = t % 12 + 1
            w_gross = np.minimum(due / 12, principal * growth)
            red = w_gross / growth
            tx = next(r for limit, r in cdi_tax if m <= limit) * np.maximum(w_gross - red, 0)
            principal = np.maximum(principal - red, 0)
            cdi_paid += tx
            out["income_real"][year - A] += (w_gross - tx) / deflN[t]
            wy = month_weights(t, year)
            tot = book.val.sum(1)
            equity = np.divide(book.val[:, book.is_ext].sum(1), tot, out=np.zeros_like(tot), where=tot > 0)
            target = wy[:, book.is_ext].sum(1)
            _rebalance(book, wy, band_two & (np.abs(equity - target) > band))
            _one_way(book, wy, band_one & (equity - target > band))
        if t == 12 * A - 1:
            out["wealth_at_retirement_real"][:] = book.liq() / deflN[t]
            out["tax_accumulation"][:] = book.tax
        if keep_paths:
            out["net_wealth"][t] = book.liq()
            out["gross_wealth"][t] = book.val.sum(1)
        if keep_weights:
            tot = book.val.sum(1)
            out["weights"][t] = book.val / np.where(tot > 0, tot, 1)[:, None]
    left = principal * growth
    left_net = left - cdi_tax[-1][1] * np.maximum(left - principal, 0)
    out["tax_retirement"][:] = book.tax - out["tax_accumulation"] + cdi_paid
    out["fx_cost"][:] = book.fx_cost
    out["final_real"][:] = (book.liq() + left_net) / deflN[H - 1]
    return out
