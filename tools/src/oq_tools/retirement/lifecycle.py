"""Life Cycle Monte Carlo: one continuous plan of phases (accumulation, coasting,
withdrawal), each with its own portfolio and cashflow rule, over a single sequence of historical blocks.

Rules:

- Phase duration rounded up to the quarter (× 252 sessions), counted from the phase's actual entry. Without
  horizon_years, the horizon is the sum of the durations; the last phase runs to the end of the plan, with no exit.
- Transition (optional): DURATION (duration since entry), PLAN_YEAR (absolute plan year) or NONE, and/or a
  value target (AT_LEAST/AT_MOST, REAL in start-of-plan dollars or NOMINAL), checked after the day's return and
  flows; the phase ends when any is met. A phase already satisfied on entry is skipped.
- On entry, wealth is reallocated to the new phase's weights; the cashflow calendar restarts in the phase.
- Fixed: amount in start-of-plan purchasing power (with the inflation accrued before and during the phase, if
  adjusted), paid every 1/5/21/42/63/84/126/252 sessions since entry; a withdrawal is capped at the balance.
- % of balance: rate per payment, after the return and the drag.
- Policies (withdrawal_policies): paid at cashflow_freq; initial budget over the phase's entry value;
  indexing (if adjusted) only by inflation since entry; "final years" guardrails by the planned time left on entry; fail_after_cuts
  marks the phase as breached (the simulation goes on unchanged). A policy entering with balance ≤ 0 fails at start.
- Return and risk metrics on a separate performance index (starts at 100, same portfolio switches, no
  flows); account values and withdrawals include the flows.
"""

from __future__ import annotations

import numpy as np

from oq_tools.core import backtest as bt
from oq_tools.retirement import montecarlo as mc
from oq_tools.retirement import withdrawal_policies as wp
from oq_tools.core.validate import checked

TD = bt.TRADING_DAYS
FLOW_DAYS = {"Daily": 1, "Weekly": 5, "Monthly": 21, "Bi-monthly": 42, "Quarterly": 63, "Every 4 Months": 84,
             "Semiannually": 126, "Yearly": 252}
REBALANCE_DAYS = {**FLOW_DAYS, "Every 2 Years": 504, "Every 5 Years": 1260}
FIXED = ("CONTRIBUTE_FIXED_AMOUNT", "WITHDRAW_FIXED_AMOUNT")
REASONS = {1: "time", 2: "goal", 3: "both", 4: "plan_end", 5: "skipped"}


def quarter_days(years: float) -> int:
    return int(round(np.ceil(years * 4 - 1e-9) / 4 * TD))


def kind(mode: str) -> str:
    return {"NO_CASHFLOWS": "coasting", "CONTRIBUTE_FIXED_AMOUNT": "accumulation"}.get(mode, "withdrawal")


def prepare(phase: dict, tickers: list[str], last: bool, advanced: bool) -> dict:
    """Weights, groups (Level3: reserve × growth), calendar and exit rule of a phase."""
    port = phase["portfolio"]
    w = np.array([port["allocation"].get(t, 0) for t in tickers], dtype=float) / 100
    mode = phase.get("cashflow_mode", "NO_CASHFLOWS")
    res = np.array([t in (port.get("reserve_tickers") or []) for t in tickers]) if mode == "WITHDRAW_LEVEL3" \
        else np.zeros(len(tickers), bool)
    groups = [g for g in (~res, res) if g.any() and w[g].sum() > 0]
    tr = (phase.get("transition") or {}) if advanced else {}
    rule = tr.get("time_rule", "DURATION")
    days = quarter_days(phase["years"])
    end = (lambda t: np.inf) if last else \
        (lambda t: t + days) if rule == "DURATION" else \
        (lambda t: quarter_days(tr["end_year"])) if rule == "PLAN_YEAR" else (lambda t: np.inf)
    pol = phase.get({"WITHDRAW_TIME_BASED": "time_policy", "WITHDRAW_WEALTH_BASED": "wealth_policy",
                     "WITHDRAW_GUARDRAILS": "guardrail_policy", "WITHDRAW_LEVEL3": "level3_policy"}.get(mode, ""), None)
    return {"w": w, "res": res, "groups": groups, "targets": [np.where(g, w, 0) / w[g].sum() for g in groups],
            "mode": mode, "phase": phase, "pol": pol or {}, "end": end, "goal": None if last else tr.get("goal"),
            "reb": REBALANCE_DAYS.get(port.get("rebalance_freq", "Yearly")),
            "drag": port.get("drag", 0) / 100 / TD,
            "flow_days": FLOW_DAYS.get(phase.get("cashflow_freq") or "Monthly", 21)}


def _goal_met(goal: dict | None, tot: np.ndarray, infl: np.ndarray) -> np.ndarray:
    if not goal:
        return np.zeros(len(tot), bool)
    x = tot / infl if goal.get("basis", "REAL") == "REAL" else tot
    return x >= goal["amount"] if goal.get("comparison", "AT_LEAST") == "AT_LEAST" else x <= goal["amount"]


def _review(kk: np.ndarray, freq: str, from_first_day: bool = False) -> np.ndarray:
    """Review days since entry: after each complete period (day k+1, 2k+1…); Level3 starts on day 1."""
    k = wp.REVIEW_DAYS[freq]
    return np.ones(len(kk), bool) if k == 1 else ((kk - 1) % k == 0) & (from_first_day | (kk > k))


def simulate(phases: list[dict], R: np.ndarray, infl_idx: np.ndarray, sv: float, n: int) -> dict:
    """Runs the plan in every scenario. R: scenarios × n × assets; infl_idx: scenarios × (n+1), base 1 at the start."""
    sims, _, k = R.shape
    P = len(phases)
    h, hp = np.zeros((sims, k)), np.zeros((sims, k))
    h[:] = sv * phases[0]["w"]
    hp[:] = 100 * phases[0]["w"]
    ph = np.full(sims, -1)
    e, base, I0 = np.zeros(sims, int), np.zeros(sims), np.ones(sims)
    end_at, length = np.full(sims, np.inf), np.zeros(sims)
    spend, gidx, peak = np.zeros(sims), np.ones(sims), np.ones(sims)
    res0, rcount, rfirst = np.zeros(sims), np.zeros(sims, int), np.zeros(sims, bool)
    shape = (sims, P)
    entry, exit_, reason = np.full(shape, -1), np.full(shape, -1), np.zeros(shape, int)
    start_v, end_v = np.full(shape, np.nan), np.full(shape, np.nan)
    cuts, ups = np.zeros(shape, int), np.zeros(shape, int)
    breach, init_fail = np.zeros(shape, bool), np.zeros(shape, bool)
    first_limit = np.full(shape, -1)
    vals, perf = np.empty((sims, n + 1)), np.empty((sims, n + 1))
    vals[:, 0], perf[:, 0] = sv, 100
    flows, sched = np.zeros((sims, n)), np.zeros((sims, n))
    sched_real = np.zeros((sims, n))  # scheduled policy payment without the inflation index (SWR Calculator)
    occ = np.empty((sims, n), int)
    plan_left = np.zeros(sims)  # Level3: periods left in the refill window
    breach_t = np.full(sims, n + 9)
    res_paid, forced, exhausted = np.zeros(sims), np.zeros(sims, bool), np.zeros(sims, bool)  # Level3

    def enter(mask: np.ndarray, t: int) -> None:
        todo = mask.copy()
        while todo.any():
            ph[todo] += 1
            for p in np.unique(ph[todo]):
                m = todo & (ph == p)
                f = phases[p]
                tot = h[m].sum(axis=1)
                h[m] = tot[:, None] * f["w"]
                hp[m] = hp[m].sum(axis=1)[:, None] * f["w"]
                e[m], base[m], I0[m] = t, tot, infl_idx[m, t]
                entry[m, p], start_v[m, p] = t, tot
                end_at[m] = f["end"](t)
                length[m] = np.minimum(end_at[m], n) - t
                pol = f["pol"]
                if f["mode"] in wp.POLICY_MODES:
                    init_fail[m, p] = tot <= 0
                if f["mode"] in ("WITHDRAW_GUARDRAILS", "WITHDRAW_LEVEL3"):
                    spend[m] = pol.get("initial_annual_rate_pct", 5) / 100 * tot
                if f["mode"] == "WITHDRAW_WEALTH_BASED":
                    spend[m] = _band_rate(pol, np.ones(m.sum())) / 100 * tot
                if f["mode"] == "WITHDRAW_LEVEL3":
                    res0[m] = h[m][:, f["res"]].sum(axis=1)
                    gidx[m], peak[m], rcount[m], rfirst[m] = 1, 1, 0, False
                    plan_left[m] = 0
                skip = (p < P - 1) & ((end_at[m] <= t) | _goal_met(f["goal"], tot, infl_idx[m, t]))
                ids = np.nonzero(m)[0]
                exit_[ids[skip], p], reason[ids[skip], p], end_v[ids[skip], p] = t, 5, tot[skip]
                todo[ids[~skip]] = False

    enter(np.ones(sims, bool), 0)
    for d in range(n):
        t = d + 1
        for p in range(P):
            m = ph == p
            if not m.any():
                continue
            f, pol, mode = phases[p], phases[p]["pol"], phases[p]["mode"]
            res = f["res"]
            hm, hpm = h[m], hp[m]
            g_before = hm[:, ~res].sum(axis=1)
            r = R[m, d] - f["drag"]
            hm, hpm = hm * (1 + r), hpm * (1 + r)
            tot = hm.sum(axis=1)
            kk = t - e[m]
            adjust = f["phase"].get("adjust_cashflows_for_inflation")
            rel = infl_idx[m, t] / I0[m] if adjust else np.ones(m.sum())
            want, contrib, sch = np.zeros(len(tot)), np.zeros(len(tot)), np.zeros(len(tot))
            first_grp = None
            if mode in FIXED:
                pay = kk % f["flow_days"] == 0
                amt = f["phase"].get("cashflow_amount") or 0
                amt = np.where(pay, amt * (infl_idx[m, t] if f["phase"].get("adjust_cashflows_for_inflation") else 1), 0)
                if mode == "CONTRIBUTE_FIXED_AMOUNT":
                    contrib = amt
                else:
                    want = sch = amt
            elif mode == "WITHDRAW_PERCENT_OF_PORTFOLIO":
                pay = kk % f["flow_days"] == 0
                want = np.where(pay, tot * (f["phase"].get("cashflow_percent") or 0) / 100, 0)
            elif mode in wp.POLICY_MODES:
                real = tot / rel
                b = base[m]
                if mode == "WITHDRAW_TIME_BASED":
                    phs = sorted(pol["phases"], key=lambda x: x["end_year"])
                    ends = np.array([x["end_year"] * TD for x in phs])
                    rates = np.array([x["annual_rate_pct"] for x in phs] + [0.0])
                    annual = rates[np.searchsorted(ends, kk, side="left")] / 100 * b
                else:
                    sp = spend[m]
                    rv = _review(kk, pol.get("review_frequency", "DAILY" if mode == "WITHDRAW_WEALTH_BASED" else "ANNUAL"),
                                 from_first_day=mode == "WITHDRAW_LEVEL3")
                    if mode == "WITHDRAW_WEALTH_BASED":
                        # the band always uses real wealth (deflated since entry), even when spending is not indexed
                        wr = tot / (infl_idx[m, t] / I0[m])
                        sp = np.where(rv, _band_rate(pol, np.divide(wr, b, out=np.zeros_like(b), where=b > 0)) / 100 * b, sp)
                    elif mode == "WITHDRAW_GUARDRAILS":
                        r0 = pol.get("initial_annual_rate_pct", 5) / 100
                        rate = np.divide(sp, real, out=np.full(len(sp), np.inf), where=real > 0)
                        can_cut = (length[m] - kk + 1) > pol.get("disable_cuts_final_years", 0) * TD
                        cut = rv & (rate > r0 * (1 + pol.get("upper_deviation_pct", 20) / 100)) & (real > 0)
                        up = rv & (rate < r0 * (1 - pol.get("lower_deviation_pct", 20) / 100))
                        ids = np.nonzero(m)[0]
                        blocked = cut & ~can_cut & (first_limit[ids, p] < 0)
                        first_limit[ids[blocked], p] = t
                        cut &= can_cut
                        sp = np.where(cut, sp * (1 - pol.get("spending_reduction_pct", 10) / 100),
                                      np.where(up, sp * (1 + pol.get("spending_increase_pct", 10) / 100), sp))
                        cuts[ids, p] += cut
                        ups[ids, p] += up
                        limit = pol.get("fail_after_cuts")
                        if limit:
                            newb = (cuts[ids, p] >= limit) & ~breach[ids, p]
                            breach_t[ids[newb]] = np.minimum(breach_t[ids[newb]], t)
                            breach[ids, p] |= cuts[ids, p] >= limit
                    else:  # Level3
                        g_after = hm[:, ~res].sum(axis=1)
                        gi = gidx[m] * np.divide(g_after, g_before, out=np.ones_like(g_after), where=g_before > 0)
                        pk = np.maximum(peak[m], gi)
                        rf_ = rfirst[m]
                        rc = rcount[m]
                        if rv.any():
                            dd = (gi / pk - 1) * 100
                            rf_ = np.where(rv, dd < -pol.get("drawdown_threshold_pct", 5), rf_)
                            per_year = TD / wp.REVIEW_DAYS[pol.get("review_frequency", "ANNUAL")]
                            # Refill: on the 1st normal review with a shortfall a window of
                            # refill_years × reviews/year periods opens; each normal review with a window moves
                            # current shortfall ÷ periods left (capped at the growth sleeve); a review in a
                            # drawdown cancels the window.

                            short = np.maximum(res0[m] * rel - hm[:, res].sum(axis=1), 0)
                            ids_ = np.nonzero(m)[0]
                            normal = rv & (rc > 0) & ~rf_
                            periods = pol.get("refill_years", 2) * per_year
                            new = normal & (plan_left[ids_] <= 0) & (short > 0)
                            plan_left[ids_[new]] = periods
                            act = normal & (plan_left[ids_] > 0)
                            move = np.where(act, short / np.maximum(plan_left[ids_], 1), 0)
                            plan_left[ids_[act]] -= 1
                            plan_left[ids_[rv & rf_]] = 0
                            move = np.minimum(move, hm[:, ~res].sum(axis=1))
                            if res.any() and move.any():
                                hm = wp._shift(hm, ~res, res, move, f["targets"])
                            rc = rc + rv
                        gidx[m], peak[m], rfirst[m], rcount[m] = gi, pk, rf_, rc
                        first_grp = np.where(rf_[:, None], res, ~res)
                    spend[m] = sp
                    annual = sp
                pay = kk % f["flow_days"] == 0  # paid at the flow frequency: yearly × days of the period ÷ 252
                want = sch = np.where(pay, annual * f["flow_days"] / TD * rel, 0)
                sched_real[m, d] = np.where(pay, annual * f["flow_days"] / TD, 0)
            tot = hm.sum(axis=1)
            got = np.minimum(want, tot)
            if first_grp is not None:
                r_before = hm[:, res].sum(axis=1)
                hm = wp._take(hm, first_grp, got)
                from_res = r_before - hm[:, res].sum(axis=1)
                ids = np.nonzero(m)[0]
                res_paid[ids] += from_res
                forced[ids] |= rfirst[m] & (got - from_res > 1e-9)
                exhausted[ids] |= res.any() & (hm[:, res].sum(axis=1) <= 1e-9)
            else:
                hm = hm * np.divide(tot - got, tot, out=np.zeros_like(tot), where=tot > 0)[:, None]
            if contrib.any():
                t2 = hm.sum(axis=1)
                hm = np.where((t2 > 0)[:, None], hm * np.divide(t2 + contrib, t2, out=np.ones_like(t2), where=t2 > 0)[:, None],
                              contrib[:, None] * f["w"])
            if f["reb"]:
                rb = kk % f["reb"] == 0
                if rb.any():
                    for g, tg in zip(f["groups"], f["targets"]):
                        sub = hm[rb]
                        sub[:, g] = sub[:, g].sum(axis=1)[:, None] * tg[g]
                        hm[rb] = sub
                    hpm[rb] = hpm[rb].sum(axis=1)[:, None] * f["w"]
            h[m], hp[m] = hm, hpm
            flows[m, d] = contrib - got
            sched[m, d] = sch
        occ[:, d] = ph
        tot = h.sum(axis=1)
        vals[:, t], perf[:, t] = tot, hp.sum(axis=1)
        ex = np.zeros(sims, bool)
        for p in range(P - 1):
            m = ph == p
            if not m.any():
                continue
            time_hit = t >= end_at[m]
            goal_hit = _goal_met(phases[p]["goal"], tot[m], infl_idx[m, t])
            hit = time_hit | goal_hit
            ids = np.nonzero(m)[0][hit]
            exit_[ids, p], end_v[ids, p] = t, tot[ids]
            reason[ids, p] = np.where(time_hit[hit] & goal_hit[hit], 3, np.where(time_hit[hit], 1, 2))
            ex[ids] = True
        if ex.any():
            enter(ex, t)
    ids = np.arange(sims)
    exit_[ids, ph], end_v[ids, ph], reason[ids, ph] = n, vals[:, n], 4
    return {"values": vals, "perf": perf, "flows": flows, "scheduled": sched, "scheduled_real": sched_real, "occupancy": occ, "entry": entry,
            "exit": exit_, "reason": reason, "start_value": start_v, "end_value": end_v, "cuts": cuts,
            "increases": ups, "breach": breach, "breach_day": breach_t, "reserve_paid": res_paid, "forced_growth_sales": forced,
            "reserve_exhausted": exhausted, "init_fail": init_fail, "first_cut_limit_day": first_limit}


def _band_rate(pol: dict, mult: np.ndarray) -> np.ndarray:
    bands = sorted(pol["bands"], key=lambda b: b["min_real_wealth_multiple"])
    mins = np.array([b["min_real_wealth_multiple"] for b in bands])
    rates = np.array([b["annual_rate_pct"] for b in bands])
    return rates[np.clip(np.searchsorted(mins, mult, side="right") - 1, 0, None)]


# ---------------------------------------------------------------- report

M = mc.MONTH
PHASE_LABELS = {"starting_value": ("Starting Value", "currency"), "ending_value": ("Ending Value", "currency"),
                "contributions": ("Contributions", "currency"), "withdrawals": ("Actual Withdrawals", "currency"),
                "cagr": ("Performance CAGR", "percent")}


def _pct(mask: np.ndarray, valid: np.ndarray | None = None) -> np.ndarray:
    num = mask.sum(axis=0) if valid is None else (mask & valid).sum(axis=0)
    den = np.full(mask.shape[1], mask.shape[0]) if valid is None else valid.sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / den * 100, np.nan)


def _ps(days: np.ndarray, values: np.ndarray) -> dict:
    return {"years": (days / TD).tolist(), "values": [None if np.isnan(x) else float(x) for x in values]}


def _stats_block(key: str, label: str, fmt: str, x: np.ndarray) -> dict:
    x = x[~np.isnan(x)]
    return {"key": key, "label": label, "format": fmt,
            **(mc.summary_stats(x) if len(x) else dict.fromkeys(mc.SUMMARY_FIELDS))}


def _ctx(sim: dict, phases: list[dict], infl_idx: np.ndarray, n: int) -> dict:
    """Daily masks derived from the simulation (day t = 1..n in columns 0..n−1)."""
    sims = len(sim["values"])
    paid, contrib = np.maximum(-sim["flows"], 0), np.maximum(sim["flows"], 0)
    sched = sim["scheduled"]
    short = (sched > 0) & (paid < sched - 1e-9)
    init_day = np.zeros_like(short)
    for p in range(len(phases)):
        ids = np.nonzero(sim["init_fail"][:, p])[0]
        init_day[ids, np.maximum(sim["entry"][ids, p] - 1, 0)] = True
    breach_day = np.zeros_like(short)  # day the phase reaches the cut limit (counts from then on)
    return {"sims": sims, "paid": paid, "contrib": contrib, "short": short, "init_day": init_day,
            "failed": np.c_[np.zeros((sims, 1), bool), np.cumsum(short | init_day, axis=1) > 0]}


def _success(body, sim, phases, ctx, infl_idx, n, dynamic) -> list[dict]:
    v = sim["values"]
    real_v = v / infl_idx
    sv = body["start_val"]
    grid = np.arange(0, n + 1, M)
    cum = lambda x: np.c_[np.zeros((len(x), 1)), np.cumsum(x, axis=1)]
    paid, contrib = ctx["paid"], ctx["contrib"]
    plan = [{"key": "positive_balance", "label": "Balance above zero", "path_series": _ps(grid, _pct(v[:, grid] > 0))}]
    req = [p for p, f in enumerate(phases) if f["mode"] in ("WITHDRAW_FIXED_AMOUNT",) + wp.POLICY_MODES]
    if req and not dynamic:
        pay_days = np.nonzero((sim["scheduled"] > 0).any(axis=0))[0] + 1
        ok = ~ctx["failed"][:, pay_days]
        policy = any(phases[p]["mode"] in wp.POLICY_MODES for p in req)
        plan.append({"key": "requested_withdrawals_funded" if policy else "fixed_withdrawals_funded",
                     "label": "Requested withdrawals fully funded" if policy else "Fixed withdrawals fully funded",
                     "path_series": _ps(pay_days, _pct(ok))})
    elif req:
        # entered every requested withdrawal phase, already paying, with no shortfall up to the date
        t = np.arange(n + 1)
        entered_all = np.ones((ctx["sims"], n + 1), bool)
        for p in req:
            first_pay = np.where((sim["scheduled"][:, :] > 0) & (sim["occupancy"] == p), np.arange(1, n + 1), n + 9)
            fp = np.minimum(first_pay.min(axis=1), np.where(sim["init_fail"][:, p], sim["entry"][:, p], n + 9))
            entered_all &= t[None, :] >= fp[:, None]
        funded = entered_all & ~ctx["failed"]
        plan.append({"key": "entered_withdrawals_funded",
                     "label": "Entered all requested-withdrawal phases and funded to date",
                     "path_series": _ps(grid, _pct(funded[:, grid]))})
        if any(phases[p]["pol"].get("fail_after_cuts") for p in req):
            ok = funded & (t[None, :] < sim["breach_day"][:, None])
            plan.append({"key": "withdrawal_criteria", "label": "Meets withdrawal criteria",
                         "path_series": _ps(grid, _pct(ok[:, grid]))})
    real_cum = lambda x: cum(x / infl_idx[:, 1:])
    profit = v + cum(paid) > sv + cum(contrib)
    profit_r = real_v + real_cum(paid) > sv + real_cum(contrib)
    g1 = grid[1:]
    groups = [{"key": "plan", "label": "Plan Outcomes", "series": plan},
              {"key": "profit", "label": "Profit", "series": [
                  {"key": "profit_nominal", "label": "Profit", "path_series": _ps(g1, _pct(profit[:, g1]))},
                  {"key": "profit_real", "label": "Profit (Inflation Adjusted)", "path_series": _ps(g1, _pct(profit_r[:, g1]))}]}]
    if not dynamic:
        pres = []
        for p, f in enumerate(phases):
            if kind(f["mode"]) == "accumulation":
                continue
            e0, e1 = int(sim["entry"][0, p]), int(sim["exit"][0, p])
            days = np.arange(e0, e1 + 1, M)
            start = sim["start_value"][:, p]
            valid = (start > 0)[:, None] & np.ones(len(days), bool)
            name = f"{p + 1}. {f['phase'].get('name') or f'Phase {p + 1}'}"
            rel = infl_idx[:, days] / infl_idx[:, [e0]]
            pres += [{"key": f"preservation_phase_{p + 1}_nominal", "label": name,
                      "path_series": _ps(days, _pct(v[:, days] >= start[:, None], valid))},
                     {"key": f"preservation_phase_{p + 1}_real", "label": f"{name} (Inflation Adjusted)",
                      "path_series": _ps(days, _pct(v[:, days] / rel >= start[:, None], valid))}]
        if pres:
            groups.append({"key": "preservation", "label": "Capital Preservation", "series": pres})
    return groups


def _phase_metrics(sim, p, ctx, infl_idx) -> tuple[dict, dict]:
    run_ = (sim["entry"][:, p] >= 0) & (sim["exit"][:, p] > sim["entry"][:, p])  # ran at least one day
    e = np.maximum(sim["entry"][:, p], 0)
    x = np.maximum(sim["exit"][:, p], 0)
    rows = np.arange(ctx["sims"])
    in_p = sim["occupancy"] == p
    perf = sim["perf"]
    years = np.maximum(x - e, 1) / TD
    cagr = ((perf[rows, x] / perf[rows, e]) ** (1 / years) - 1) * 100
    ie, ix = infl_idx[rows, e], infl_idx[rows, x]
    rperf = perf / infl_idx
    rcagr = ((rperf[rows, x] / rperf[rows, e]) ** (1 / years) - 1) * 100
    nom = {"starting_value": sim["start_value"][:, p], "ending_value": sim["end_value"][:, p],
           "contributions": np.where(in_p, ctx["contrib"], 0).sum(axis=1),
           "withdrawals": np.where(in_p, ctx["paid"], 0).sum(axis=1), "cagr": cagr}
    real = {"starting_value": nom["starting_value"] / ie, "ending_value": nom["ending_value"] / ix,
            "contributions": np.where(in_p, ctx["contrib"] / infl_idx[:, 1:], 0).sum(axis=1),
            "withdrawals": np.where(in_p, ctx["paid"] / infl_idx[:, 1:], 0).sum(axis=1), "cagr": rcagr}
    pick = lambda d: {k: np.where(run_, v, np.nan) for k, v in d.items()}
    return pick(nom), pick(real)


def _phases(body, sim, phases, ctx, infl_idx, n, dynamic) -> list[dict]:
    out, t0 = [], 0
    for p, f in enumerate(phases):
        nom, real = _phase_metrics(sim, p, ctx, infl_idx)
        summ = lambda d: [_stats_block(k, *PHASE_LABELS[k], d[k]) for k in PHASE_LABELS]
        dist = lambda d: [{"key": k, "label": PHASE_LABELS[k][0], "format": PHASE_LABELS[k][1],
                           "values": [None if np.isnan(x) else float(x) for x in d[k]]} for k in ("ending_value", "cagr")]
        entered = (sim["entry"][:, p] >= 0) & (sim["reason"][:, p] != 5)
        accum = kind(f["mode"]) == "accumulation"
        policy = f["mode"] in wp.POLICY_MODES
        t1 = min(t0 + quarter_days(f["phase"]["years"]), n) if p < len(phases) - 1 else n
        out.append({
            "level3_diagnostics": None, "name": f["phase"].get("name") or f"Phase {p + 1}", "cashflow_mode": f["mode"],
            "start_year": None if dynamic else t0 / TD, "end_year": None if dynamic else t1 / TD,
            "progression": _progression(sim, p, f, ctx, infl_idx, n) if dynamic else None,
            "cut_limit_failures": int(sim["breach"][:, p].sum()) if f["pol"].get("fail_after_cuts") else None,
            "policy_initialization_failures": int(sim["init_fail"][:, p].sum()),
            "preservation_eligible_simulations": None if accum else int((entered & (sim["start_value"][:, p] > 0)).sum()),
            "metric_summaries": summ(nom), "real_metric_summaries": summ(real),
            "distributions": {"metrics": dist(nom), "real_metrics": dist(real)}})
        t0 = t1
    return out


def _progression(sim, p, f, ctx, infl_idx, n) -> dict:
    reason, entry, exit_ = sim["reason"][:, p], sim["entry"][:, p], sim["exit"][:, p]
    reached = entry >= 0
    skipped = reached & (reason == 5)
    entered = reached & ~skipped
    done = entered & np.isin(reason, (1, 2, 3))
    in_p = sim["occupancy"] == p
    sched = np.where(in_p, sim["scheduled"], 0)
    has_pay = (sched > 0).any(axis=1)
    short = (np.where(in_p, ctx["short"], False)).any(axis=1)
    eligible = entered & (has_pay | sim["init_fail"][:, p])
    funded = eligible & ~short & ~sim["init_fail"][:, p]
    sv0, ev = sim["start_value"][:, p], sim["end_value"][:, p]
    pres_ok = entered & (sv0 > 0) & (kind(f["mode"]) != "accumulation")
    rel = infl_idx[np.arange(len(ev)), np.maximum(exit_, 0)] / infl_idx[np.arange(len(ev)), np.maximum(entry, 0)]
    yrs = lambda x, m: np.where(m, x / TD, np.nan)
    return {"entered": int(entered.sum()), "skipped": int(skipped.sum()), "never_reached": int((~reached).sum()),
            "target_exits": int((reason == 2).sum()), "time_exits": int((reason == 1).sum()),
            "simultaneous_exits": int((reason == 3).sum()), "skipped_target": 0, "skipped_time": 0,
            "active_at_horizon": int((entered & (reason == 4)).sum()),
            "entry_years": _stats_block("entry_year", "Entry year", "years", yrs(entry, entered)),
            "exit_years": _stats_block("exit_year", "Transition year", "years", yrs(exit_, done)),
            "duration_years": _stats_block("duration", "Observed duration", "years", yrs(exit_ - entry, entered)),
            "preservation_percent": float((ev[pres_ok] >= sv0[pres_ok]).mean() * 100) if pres_ok.any() else None,
            "real_preservation_percent": float((ev[pres_ok] / rel[pres_ok] >= sv0[pres_ok]).mean() * 100)
            if pres_ok.any() else None,
            "withdrawal_events": int((sched > 0).sum()), "entries_without_payment": int((entered & ~has_pay).sum()),
            "funding_eligible": int(eligible.sum()),
            "funded_given_entry_percent": float(funded.sum() / eligible.sum() * 100) if eligible.any() else None,
            "entered_and_funded_percent": float(funded.mean() * 100) if eligible.any() else None}


def _scenario_withdrawals(sim, phases, ctx, infl_idx, n, i) -> dict:
    paid = ctx["paid"][i]
    wd_phase = np.isin(sim["occupancy"][i], [p for p, f in enumerate(phases) if kind(f["mode"]) == "withdrawal"])
    cols = np.nonzero(wd_phase & ((sim["scheduled"][i] > 0) | (paid > 0)))[0]
    per_year = np.array([TD / phases[sim["occupancy"][i, c]]["flow_days"] for c in cols])
    yrs = np.arange(1, n // TD + 1)
    yearly = lambda x: x[: len(yrs) * TD].reshape(len(yrs), TD).sum(axis=1)
    real = paid / infl_idx[i, 1:]
    first = np.nonzero(ctx["short"][i])[0]
    has_limit = any(f["pol"].get("fail_after_cuts") for f in phases)
    return {"full_horizon_rate_pct": None, "real_full_horizon_rate_pct": None, "lowest_annual_rate_pct": None,
            "real_lowest_annual_rate_pct": None,
            "annualized_withdrawals": {"years": ((cols + 1) / TD).tolist(), "values": (paid[cols] * per_year).tolist()},
            "real_annualized_withdrawals": {"years": ((cols + 1) / TD).tolist(), "values": (real[cols] * per_year).tolist()},
            "annual_withdrawals": {"years": yrs.astype(float).tolist(), "values": yearly(paid).tolist()},
            "real_annual_withdrawals": {"years": yrs.astype(float).tolist(), "values": yearly(real).tolist()},
            "first_shortfall_day": int(first[0]) + 1 if len(first) else None,
            "spending_cut_count": int(sim["cuts"][i].sum()), "spending_increase_count": int(sim["increases"][i].sum()),
            "first_cut_limit_day": int(sim["breach_day"][i]) if sim["breach_day"][i] <= n else None,
            "meets_withdrawal_criteria": bool(not ctx["failed"][i, -1] and not sim["breach"][i].any()) if has_limit else None}


def _withdrawals(sim, phases, ctx, infl_idx, n, dynamic) -> dict:
    paid = ctx["paid"]
    real = paid / infl_idx[:, 1:]
    yrs = n // TD
    yearly = lambda x: x[:, : yrs * TD].reshape(len(x), yrs, TD).sum(axis=2)
    rows = lambda y: [{"key": key, "label": label, "path_series": {"years": list(map(float, range(1, yrs + 1))), "values": (
        y.min(axis=0) if key == "minimum" else y.max(axis=0) if key == "maximum" else np.percentile(y, q, axis=0)).tolist()}}
        for key, label, q in mc.RANGE]
    fixed = np.isin(sim["occupancy"], [p for p, f in enumerate(phases) if f["mode"] == "WITHDRAW_FIXED_AMOUNT"])
    sched = sim["scheduled"] > 0
    policy = any(f["mode"] in wp.POLICY_MODES for f in phases)
    limit = any(f["pol"].get("fail_after_cuts") for f in phases)
    count = (lambda m: int(m.sum())) if dynamic else (lambda m: int(m[0].sum()))
    short_any = ctx["short"].any(axis=1)
    first = np.where(short_any, np.argmax(ctx["short"], axis=1) / TD, np.nan)
    has_req = sched.any()
    breach = sim["breach"].any(axis=1)
    return {"annual_period_lengths": [1.0] * yrs, "annual_range_paths": rows(yearly(paid)),
            "real_annual_range_paths": rows(yearly(real)),
            "total": _stats_block("withdrawals", "Total Actual Withdrawals", "currency", paid.sum(axis=1)),
            "real_total": _stats_block("withdrawals", "Total Actual Withdrawals", "currency", real.sum(axis=1)),
            "event_count_basis": "ALL_SIMULATIONS" if dynamic else "PER_PATH_SCHEDULE",
            "fixed_withdrawal_events": count(sched & fixed), "requested_withdrawal_events": count(sched),
            "requested_first_shortfall": _stats_block("first_shortfall", "First shortfall year", "years", first)
            if short_any.any() else None,
            "requested_shortfall_percent": float(short_any.mean() * 100) if has_req else None,
            "policy_initialization_failure_percent": float(sim["init_fail"].any(axis=1).mean() * 100) if policy else None,
            "meets_withdrawal_criteria_percent": float((~ctx["failed"][:, -1] & ~breach).mean() * 100) if limit else None,
            "cut_limit_failure_percent": float(breach.mean() * 100) if limit else None,
            "first_shortfall": None if dynamic or not short_any.any() else
            _stats_block("first_shortfall", "First shortfall year", "years", first),
            "shortfall_percent": None if dynamic else float(short_any.mean() * 100)}


def report(body: dict, sim: dict, phases: list[dict], rf, infl, infl_idx, n: int, dynamic: bool) -> dict:
    v, perf = sim["values"], sim["perf"]
    real_v = v / infl_idx
    ctx = _ctx(sim, phases, infl_idx, n)
    pth = mc._path(perf, rf, infl, infl_idx)
    nominal = {**pth["nominal"], "ending_value": v[:, -1]}
    real = {**pth["real"], "ending_value": real_v[:, -1]}
    keys = mc.NOMINAL_KEYS
    rows = []
    # Scenario: the one nearest to the interpolated percentile by the exact floating-point difference (argmin).
    # Halfway between two ranks the gap is ~1e-11, so the side of a tie depends on the last bits of the final
    # values. The Monte Carlo simulator uses another rule (`mc._pick`: within tolerance, the first index); Life
    # Cycle does not.

    pick = lambda q: int(np.argmin(np.abs(v[:, -1] - np.percentile(v[:, -1], q))))
    for key, label, q in mc.SCENARIOS:
        i = pick(q)
        cf = lambda end: {**dict.fromkeys(("end_val", "cagr", "max_drawdown", "avg_drawdown", "max_drawdown_years",
                                           "std", "sharpe", "sortino", "calmar", "ulcer_index", "upi")), "end_val": float(end)}
        rows.append({"withdrawals": _scenario_withdrawals(sim, phases, ctx, infl_idx, n, i), "portfolio_2_withdrawals": None,
                     "key": key, "name": label, "cashflow_stats": cf(v[i, -1]), "real_cashflow_stats": cf(real_v[i, -1]),
                     "no_cashflow_stats": mc._scenario_stats(pth["nominal"], perf[i], i),
                     "real_no_cashflow_stats": mc._scenario_stats(pth["real"], pth["real_v"][i], i),
                     "cashflow_path_series": mc._series(v[i], 1), "real_cashflow_path_series": mc._series(real_v[i], 1),
                     "no_cashflow_path_series": mc._series(perf[i], 1),
                     "real_no_cashflow_path_series": mc._series(pth["real_v"][i], 1), **mc._empty_row()})
    grid = np.arange(0, n + 1, M)
    # phase active at the end of the day (after the day's switch): entry ≤ t < exit; the last one runs to n
    t = np.arange(n + 1)
    occ = np.full((len(v), n + 1), -1)
    for p in range(len(phases)):
        live = (sim["entry"][:, p] >= 0) & (sim["reason"][:, p] != 5)
        inside = (t[None, :] >= sim["entry"][:, [p]]) & ((t[None, :] < sim["exit"][:, [p]]) | (sim["reason"][:, [p]] == 4))
        occ = np.where(live[:, None] & inside, p, occ)
    return {
        "summary": {"metric_summaries": mc._summ(nominal, keys), "real_metric_summaries": mc._summ(real, keys),
                    "portfolio_value_range_paths": mc._range_paths(v), "real_portfolio_value_range_paths": mc._range_paths(real_v),
                    "portfolio_success_groups": _success(body, sim, phases, ctx, infl_idx, n, dynamic)},
        "distributions": {"metrics": mc._dist(nominal, keys), "real_metrics": mc._dist(real, keys)},
        "phases": _phases(body, sim, phases, ctx, infl_idx, n, dynamic),
        "withdrawals": _withdrawals(sim, phases, ctx, infl_idx, n, dynamic),
        "scenarios": {"rows": rows, "portfolio_2_rows": [], "difference_rows": [], "ratio_rows": [],
                      "withdrawal_rate_scenarios": None},
        "dynamic_transitions": dynamic,
        "phase_occupancy": [_ps(grid, _pct(occ[:, grid] == p)) for p in range(len(phases))] if dynamic else [],
        "scenario_phases": {r["key"]: [{"phase_index": p, "start_year": sim["entry"][r_i, p] / TD,
                                        "end_year": sim["exit"][r_i, p] / TD}
                                       for p in range(len(phases)) if sim["entry"][r_i, p] >= 0 and sim["reason"][r_i, p] != 5]
                            for r, r_i in ((r, pick(q)) for r, (_, _, q) in zip(rows, mc.SCENARIOS))}
        if dynamic else {}}


def horizon_days(body: dict) -> int:
    if body.get("horizon_years"):
        return quarter_days(body["horizon_years"])
    return sum(quarter_days(p["years"]) for p in body["phases"])


@checked(zero_start=True, required=("phases",))
def run(body: dict) -> dict:
    ports = [p["portfolio"] for p in body["phases"]]
    data = mc.sample(body, ports)
    n = horizon_days(body)
    dynamic = any(p.get("transition") for p in body["phases"])
    phases = [prepare(p, data["tickers"], i == len(body["phases"]) - 1, dynamic) for i, p in enumerate(body["phases"])]
    idx = mc.draw(np.random.default_rng(body.get("seed")), len(data["R"]), n, body)
    return evaluate(body, data, phases, idx, n, dynamic)


def evaluate(body: dict, data: dict, phases: list[dict], idx: np.ndarray, n: int, dynamic: bool) -> dict:
    R, rf, infl = data["R"][idx], data["rf"][idx], data["infl"][idx]
    infl_idx = np.c_[np.ones(len(idx)), np.cumprod(1 + infl, axis=1)]
    sim = simulate(phases, R, infl_idx, body["start_val"], n)
    return {"target_currency": body.get("target_currency", "USD"),
            "simulation_count": body["simulations"], "horizon_years": n / TD, "seed_used": body.get("seed"),
            "sample_start_date": data["index"][1].strftime("%Y-%m-%d"),
            "sample_end_date": data["index"][-1].strftime("%Y-%m-%d"),
            **report(body, sim, phases, rf, infl, infl_idx, n, dynamic), "errors": []}
