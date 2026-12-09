---
title: "Three upgrades of the 20% slice, and none replaces the base: a window that follows the volatility loses to the fixed SMA200, MACRO adds 0.25 points in the portfolio but fails the gates, and Octa K6 only diversifies through what sits beside it"
slug: trend-sleeve/004-sleeve-signal-upgrades
date: 2026-12-09
status: draft
language: en
series: trend-sleeve
asset_class: [us-equity, letf, treasuries, gold, managed-futures]
topics: [sleeve, signal, dynamic-window, macro-filter, octa, gates]
related: [return-stacking/004-return-stacking-part2, portfolio/000-return-stacking-final-portfolio, trend-sleeve/001-sleeve-verification, trend-sleeve/002-sleeve-exit-asset, trend-sleeve/003-sleeve-vehicle]
---

# Three upgrades of the 20% slice, and none replaces the base: a window that follows the volatility loses to the fixed SMA200, MACRO adds 0.25 points in the portfolio but fails the gates, and Octa K6 only diversifies through what sits beside it

**TL;DR**

- **The base slice stays; no upgrade meets the swap rule fixed before the run.** The rule asks, in study portfolio/000's final portfolio after the 15% tax with the final liquidation, for P(CAGR above the base's) of at least 0.95, the gates pbo, walk-forward, bootstrap and cost-stress on the difference curve, and a drawdown no more than 2 points deeper. Of the configurations looked at (223; the 60 Octa ones on the same close are judged on their own tests, not against the base), none passes: the best dynamic window reaches P = 0.755 (the best cell of the fixed map, 0.788), MACRO passes the probability and the drawdown clauses and fails two gates, and the Octa combinations fail all four.
- **A window that follows the volatility does not help.** Over the 45 dynamic rules (9 rules on 5 vehicles) the median gap of the Sharpe to the fixed SMA200 of the same vehicle is -0.02 when the window shortens in turbulence and -0.03 when it lengthens, 12% and 0% of the variants are above zero, and the SPA over the 45 against the base has p = 0.51 (bar: 0.05). The base is already out on 87.8% of the sessions with the VIX above its 90th percentile (645 of 735).
- **MACRO is a replication, and a small gain in the portfolio.** On the slice alone TAT-SMA200-MACRO (SPY instead of IEF while the base is off and the recession alarm is quiet) adds +1.44 points a year on 2000-2026 (P = 0.995), +1.67 on 1988-2026 and +1.43 on 1968-1999, as the legacy found. In the portfolio it adds +0.25 points, with P = 0.990: the gain dilutes, but not below the bar I registered for H7 (that hypothesis fails). It does not swap because two gates fail: the bootstrap on its tiny difference curve and the PBO of its family (0.96 in the portfolio).
- **Octa K6 diversifies only through its companion.** Octa on QLD or TQQQ beside managed futures and gold at inverse-volatility weights beats Octa beside T-bills with P between 0.997 and 0.9996, but on MAIN one session later it does not beat managed futures and gold alone (P = 0.33 and 0.26; on LONG it is ahead by +0.10 and +0.09 of Sharpe, with P = 0.83 and 0.79), and in the portfolio it loses 1.4 to 1.5 points a year to the base (P = 0.08 and 0.09).
- **Everything here is in-sample and a rebuild.** MACRO and Octa were chosen by the legacy after it saw the same data (the only new data is 2026-11-20 to 2026-11-27); the deflated Sharpe uses n = 1,068,682 and is a floor; the legacy parity has 266 of 327 cells inside the tolerance and 61 outside, grouped below by cause (three groups have no isolated cause).

## Why

Studies return-stacking/004 to trend-sleeve/003 fixed a 20% slice inside study portfolio/000's final portfolio: SMA200 with a 2% band on SPY, UPRO while it is on, IEF while it is off, switched one session after the signal. They verified the slice (trend-sleeve/001), chose its exit asset (trend-sleeve/002) and its vehicle (trend-sleeve/003). The legacy tried three ways of making the slice itself better, each in its own study:

- `tat-dynamic-window`: let the window of the average follow the volatility, over a map of five vehicles by five windows with SMA and EMA.
- `tat-sleeve-upgrade`: adopt TAT-SMA200-MACRO, where the slice sits in SPY at 1x while the signal is off and a recession alarm is quiet, and in IEF otherwise, plus seven other configurations.
- `octa-k6-diversifier`: Octa Price K6, a vote of 8 trend signals on QQQ, on QLD or TQQQ beside a parallel slice of managed futures, gold, both, or the slice itself.

This study rebuilds all three on the market store, with the tax model of study trend-sleeve/003 and one frozen swap rule for the three, counting every configuration looked at.

## Data & method

- **Rulers.** `S` is the slice alone (100%); `P` is study portfolio/000's FINAL portfolio (45% RSST, with JPFP modelled as RSST, 35% GDE, 20% slice). The deciding window is MAIN (first return 2000-01-03 to 2026-11-27); LONG starts on 1987-12-31 (managed futures); OOS is 1968-01-02 to 1999-12-31 (only the rules with no managed futures and no QQQ). The base reproduces study trend-sleeve/001's slice (CAGR 15.00%, tax deferred) and study portfolio/000's FINAL (13.56% and -40.47%) to 1e-6.
- **After-tax measure.** 5 bps a side; 15% tax in USD with the final liquidation (study trend-sleeve/003's convention). The earlier studies' deferred sale is a sensitivity column in the tables.
- **A, the dynamic window.** The window N_t of the average follows a volatility metric (the VIX, lagged one session, or 21-session realised volatility) through its expanding median and 60th and 90th percentiles (at least 504 observations; N = 200 before). Discrete maps: A is 225 / 200 / 100 for calm / medium / tense, B is 150 / 200 / 300. Continuous maps: N = clip(round(200 (median / m)^k), 50, 300), k = +1 (A) or -1 (B). A ninth rule is VIDYA with the 200-day constant. The band is +-2%, the rule is off until 300 closes exist. Each of the 9 rules runs on 5 vehicles (SSO, UPRO, QLD, TQQQ, SPY>TQQQ): 45 rules, plus the 50 cells of the fixed map (vehicle x windows 50 to 225 x SMA/EMA). The average with a variable length (`oq_tools.signals.trend.variable_sma`) and VIDYA were added to the library for this study, with tests; the states do not change when the series is cut at a date (20 random cuts per rule, all pass).
- **B, MACRO.** The recession alarm is `oq_tools.signals.recession_alarm` (10-year less 3-month curve, or unemployment above its value a year earlier, seen 45 sessions after the stamp). The eight configurations of the legacy are run against the base. UNRATE had stopped in 2026-05 in the database; one keyless sync brought it to 2026-11-01 before the first run, so the last month the alarm sees is September 2026.
- **C, Octa.** 8 votes on QQQ (price above SMA10, EMA200, SMA250, EMA250; ROC20, 60, 120 above zero; RSI14 above 50), on with at least 6; QLD or TQQQ while on, ZROZ while off. The parallel slice is T-bills (the control), managed futures, gold, gold with trend, managed futures and gold half and half (D4), or the base slice (D5), at 80 / 70 / 60 / 50% Octa or at an inverse-volatility weight over 756 sessions (IV36). 30 configurations per leg and execution, on two executions (the legacy's "delay 0", the same close, and the base, one session later).
- **Tests.** The gap to the base is the monthly log-return difference after tax; its P is the paired stationary bootstrap (5,000 paths, mean block 12 months); the Reality Check and the SPA use the same blocks; the gates run on the daily log-return difference before tax (study trend-sleeve/001's `diff_equity`), except the PBO, which is the CSCV of the family's own curves before tax (A: the 45 rules and the base; B: the 8 configurations and the base; C: the 30 of the leg). The Sortino is the mean excess over the downside deviation.
- **Counting.** 223 configurations: 95 in A (the 50 cells and the 45 rules), 8 in B, 120 in C. The family's cumulative n is 1,068,682. Power is 0.0 at that n (`oq_tools.validation.power`): the five required gates are passable only in theory, as in the legacy, so the DSR is reported and not required.

## A: a window that follows the volatility

![Growth of 10,000 dollars, the slice alone with each upgrade](assets/fig01-growth.png)

**The fixed map first.** In the portfolio the base cell (UPRO, SMA200) has CAGR 13.19%, Sharpe 0.64, maximum drawdown -40.5%. Every other window of UPRO is worse, by 0.45 points (SMA225) to 1.68 (SMA50); EMA beats SMA on 9 of the 25 vehicle and window pairs (UPRO at 50 and 100 days among them) and loses on the rest. Six of the 49 other cells are above the base in CAGR, by +0.06 to +0.67 points (the largest, SPY>TQQQ SMA200, +0.67 in the table below with P = 0.788, pays with a drawdown 6 points deeper), and the SPA over the 49 against the base has p = 0.457: the map is noise.

| P, MAIN | CAGR | max drawdown | Sharpe | gap to base | P(ends ahead) |
|---|---|---|---|---|---|
| UPRO SMA200 (base) | 13.19% | -40.5% | 0.64 | — | — |
| SSO SMA200 | 12.40% | -38.7% | 0.65 | -0.70 pp | 0.038 |
| QLD SMA200 | 12.62% | -42.3% | 0.63 | -0.50 pp | 0.220 |
| TQQQ SMA200 | 13.42% | -45.4% | 0.61 | +0.20 pp | 0.573 |
| SPY>TQQQ SMA200 | 13.95% | -46.4% | 0.63 | +0.67 pp | 0.788 |
| UPRO SMA225 | 12.68% | -41.3% | 0.61 | -0.45 pp | 0.151 |
| UPRO SMA150 | 12.23% | -41.8% | 0.60 | -0.85 pp | 0.034 |
| UPRO SMA50 | 11.29% | -43.7% | 0.56 | -1.68 pp | 0.019 |

**The dynamic rules.** The gap of each rule to the fixed SMA200 of its own vehicle, in the portfolio:

![Gap of the Sharpe of each dynamic rule to the fixed SMA200](assets/fig02-dynamic-gap.png)

| ruler | direction | variants | median gap of the Sharpe | share above zero | median gap of the CAGR |
|---|---|---:|---|---|---|
| P, MAIN | A (shorter when tense) | 25 | -0.02 | 12% | -0.18 pp |
| P, MAIN | B (longer when tense) | 20 | -0.03 | 0% | -0.43 pp |
| S, MAIN | A | 25 | -0.02 | 12% | -1.18 pp |
| S, MAIN | B | 20 | -0.07 | 0% | -2.24 pp |
| S, LONG | A | 25 | -0.02 | 40% | -0.36 pp |
| S, OOS (1968-99) | A | 10 | +0.03 | 80% | +0.88 pp |
| S, OOS (1968-99) | B | 8 | +0.00 | 75% | +0.17 pp |

The SPA p over the 25 variants of A is 0.833 and over the 20 of B is 1.000; over all 45 against the base, 0.513 (Reality Check 0.522). The best of the 45 in the portfolio is SPY>TQQQ with the discrete B map on realised volatility: +0.57 points, P = 0.755, a drawdown 6.0 points deeper, 2 of 7 gates. No dynamic rule passes the swap rule; the most gates any passes is 3 of 7 (the legacy: 3). On the 9 rules of the SPY leg (the same state on its three vehicles) the dynamic state differs from the base's on only 2.0% to 7.6% of the days, so the rules are the base with small edits, and the edits do not pay.

The one window where the shortening helps is 1968 to 1999 (80% of the 10 variants that run there beat their fixed window by a median 0.88 points); on the 1988 to 2026 window it is 40% and on MAIN 12%. Read it with care: the pre-registration limited the 1968-1999 window to the rules on realised volatility, and the run also includes the VIX variants and VIDYA (10 variants of A and 8 of B instead of 4 and 4); the VIX series starts in 1986, so before it those variants have N = 200 and equal the fixed SMA200. It is a reason to look at that period again, not a reason to change the slice.

**The SMA200 already filters the volatility.** Of the 735 sessions of MAIN with the VIX above its expanding 90th percentile, the base is off on 645 (87.8%; the legacy: 77%) and it is on 74.7% of all sessions. There is little left for a shorter window to catch.

![How often the base slice is already out when the VIX is high](assets/fig03-vix-base.png)

## B: TAT-SMA200-MACRO and the legacy's other seven

![MACRO against the base slice, relative wealth after tax](assets/fig04-macro.png)

| S, MAIN | CAGR | max drawdown | Sharpe | Sortino | gap to base | P(ends ahead) | P(Sortino ahead) |
|---|---|---|---|---|---|---|---|
| TAT (base) | 14.86% | -58.5% | 0.53 | 0.83 | — | — | — |
| MACRO | 16.52% | -53.8% | 0.58 | 0.91 | +1.44 pp | 0.995 | 0.992 |
| MACRO-UPRO | 19.41% | -64.0% | 0.62 | 0.99 | +3.96 pp | 0.969 | 0.883 |
| MACRO-TQQQ | 16.18% | -86.2% | 0.52 | 0.81 | +1.15 pp | 0.597 | 0.492 |
| SPY>TQQQ | 14.51% | -86.2% | 0.49 | 0.76 | -0.30 pp | 0.492 | 0.368 |
| SSO | 12.06% | -45.1% | 0.55 | 0.84 | -2.44 pp | 0.117 | 0.717 |
| TAT50+MFGLD50 | 12.63% | -31.6% | 0.65 | 1.03 | -1.94 pp | 0.261 | 0.974 |
| TAT+MFGLD-IV | 9.94% | -21.1% | 0.65 | 1.06 | -4.28 pp | 0.169 | 0.825 |
| MACRO+MFGLD-IV | 10.23% | -21.1% | 0.67 | 1.10 | -4.03 pp | 0.189 | 0.853 |

**MACRO replicates on the slice alone.** The gap is +1.44 points on MAIN (P = 0.995), +1.67 on LONG (0.999) and +1.43 on OOS (0.985), against the legacy's +1.62, +1.94 and +1.59. The two definitions differ: the legacy's gap is the simple difference of the CAGRs, here it is exp(12 x the mean monthly log-difference) - 1, which is about (1 + CAGR of the rule) / (1 + CAGR of the base) - 1 and so smaller when the CAGRs are high; on the legacy's window the simple difference is +1.62 here too. It holds in the three sub-windows (+0.86, +1.94, +1.58), at 2x and 3x cost (+1.43 both), one session later (+1.83) and from the three entry dates (+1.62, +1.78, +2.54). The mechanism is small: in 11 episodes (median 39 sessions) the base was in IEF while the alarm was quiet and MACRO was in SPY, and SPY beat IEF in 9 of them (sum of the log gains +0.42); the alarm was on in 47.8% of the sessions, and on the last session (2026-11-27) it is off.

**In the portfolio the gain dilutes to +0.25 points (P = 0.990)**, with the same drawdown (a gap of -0.0 points), 4 of 7 gates (the family's PBO of 0.96, the bootstrap and the DSR fail; walk-forward and cost-stress pass) and 2 of the 5 required. It is stable (+0.25 at 2x and 3x cost, +0.33 one session later, positive in all three sub-windows, +0.16, +0.32 and +0.28), and that is why the probability is high: a difference with a tiny variance. The legacy's loop found +0.29 in the portfolio, and I registered H7 as a P below 0.95; here it is 0.990, so H7 fails. The swap rule is about the gates too, and a difference curve with a Sharpe this small does not clear the bootstrap at the 99.9% level, and the nine near-identical curves of the family give a PBO of 0.96 (0.12 on the slice alone, where it passes).

**MACRO-UPRO** (UPRO also while the base is off and the alarm is quiet) is the highest CAGR of the eight: +3.96 points on the slice alone, P = 0.969, but a drawdown 5.6 points deeper; in the portfolio +0.75 points, P = 0.983, a drawdown 0.5 points deeper and 4 of 7 gates, so it also fails the gates. It loses 0.82 points a year against the base in 2020-2026 on the slice alone. **The two fronts of H9 hold**: the highest Sortino (MACRO+MFGLD-IV) has P(Sortino above the base's) of 0.853, and the highest CAGR fails the bootstrap gate. The inverse-volatility versions with managed futures and gold cut the drawdown from 58.5% to 21.1% and give up 4 points of CAGR (the 50/50 version, -31.6% and -1.9 points): they are a different asset (see C), not an upgrade of the signal.

## C: Octa K6 beside a parallel slice

![Octa K6 on QLD: the Sharpe by weight and parallel slice](assets/fig05-octa-sharpe.png)

Octa alone is a poor slice after tax: on QLD one session later its CAGR is 8.11% with a drawdown of -67.0% and a Sharpe of 0.34 (the base: 14.86%, -58.5%, 0.53); on TQQQ, 8.76%, -75.2%, 0.36. It switches 21.7 times a year (the legacy: 21.7), and 22% of the switches are within 0.25% of slack in the closes and 42% within 0.5%, so each of them is fragile.

| S, MAIN, one session later | CAGR | max drawdown | Sharpe | P(Sharpe above its T-bill control) |
|---|---|---|---|---|
| Octa on QLD alone | 8.11% | -67.0% | 0.34 | — |
| Octa 50% + T-bills | 5.87% | -41.4% | 0.33 | — |
| Octa 50% + MF and gold | 9.19% | -38.7% | 0.49 | 0.999 |
| Octa IV36 + MF and gold (D4_IV36) | 8.70% | -24.7% | 0.54 | 0.999 |
| Octa IV36 + T-bills (matched control) | 4.09% | -22.4% | 0.26 | — |
| Octa IV36 + gold | 9.61% | -37.8% | 0.51 | 0.968 |
| Octa IV36 + the base slice (D5) | 12.85% | -59.4% | 0.51 | 0.983 |

**H10 holds**: D4_IV36 beats Octa plus T-bills at the same weight with P between 0.997 and 0.9996 in the four cases (QLD and TQQQ, the same close and one session later), by 0.23 to 0.28 of Sharpe. **But the diversification is the companion's**: managed futures and gold alone have a Sharpe above the combination's, P(D4_IV36 above them) = 0.33 on QLD and 0.26 on TQQQ one session later (H11). The monthly correlation of Octa with the companion is 0.15 to 0.23, with the base slice 0.57 to 0.60; in Octa's worst months the base slice loses 6.1%, managed futures gain 0.5%.

**Against the base slice nothing swaps.** On the slice alone D4_IV36 on QLD gives up 5.4 points a year (P = 0.158) and cuts the drawdown by 34 points (on TQQQ, 5.1 points, P = 0.166, 24 points); in the portfolio it gives up 1.5 and 1.4 points (P = 0.084 and 0.089), with a drawdown 2.4 and 2.0 points shallower and 0 of 5 required gates. Applied here, the legacy's criterion picks D4_IV36 in three of the four cases (on TQQQ with the same close, D4_50; the legacy: D4_IV36 in all four), and the recommendation does not survive the rule that decides against the base (H12).

## The gates

![The seven gates on the difference against the base, in the portfolio](assets/fig06-gates.png)

| rule | pbo | dsr | walk-forward | bootstrap | cost-stress | required passed | all 7 | DSR p at n = 223 / Octa's family |
|---|---|---|---|---|---|---|---|---|
| SPY>TQQQ, D-disc-B-RV (best dynamic) | fail | fail | fail | fail | pass | 1 of 5 | 2 of 7 | 0.978 / 1.000 |
| MACRO | fail | fail | pass | fail | pass | 2 of 5 | 4 of 7 | 0.964 / 1.000 |
| MACRO-UPRO | fail | fail | pass | fail | pass | 2 of 5 | 4 of 7 | 0.955 / 1.000 |
| Octa QLD D4_IV36 | fail | fail | fail | fail | fail | 0 of 5 | 2 of 7 | 1.000 / 1.000 |
| Octa TQQQ D4_IV36 | fail | fail | fail | fail | fail | 0 of 5 | 2 of 7 | 1.000 / 1.000 |

The DSR is reported and not required; at n = 1,068,682 a Sharpe of 0.5 over 27 years cannot pass it. The columns are the daily log-return difference against the base before tax, in the portfolio, except the PBO, which is the CSCV of the whole family's curves (0.81 for A, 0.96 for B in the portfolio and 0.12 on the slice alone).

## Robustness

- **Cost.** MACRO's gap is the same at 2x and 3x the cost (+0.25 points in P, +1.43 in S at both); the Octa combination, which switches more, falls further behind (QLD D4_IV36 on the slice alone: -5.36, -5.76 and -6.16 points at 1x, 2x and 3x).
- **One session later (D+1).** The base falls to 12.41% on the slice alone and MACRO's gap widens to +1.83 points; in P it is +0.33.
- **Windows.** MACRO's gap is positive in 2000-2009, 2010-2019 and 2020-2026 in both rulers and from the three entry dates. MACRO-UPRO is not: -0.82 points a year in 2020-2026 on the slice alone.
- **Tax.** With the final sale deferred (studies return-stacking/004 to trend-sleeve/002) the base is 15.00% and MACRO 16.66% on the slice alone; MACRO's gap is the same to the second decimal; MACRO-UPRO moves from +3.96 to +3.97.
- **Lookahead.** Five of the nine dynamic rules (D-disc-A-VIX, D-cont-B-VIX, D-cont-A-RV, D-disc-B-RV and VIDYA200, on the SPY signal series from 1990) and Octa's state, recomputed on the series cut at 20 random dates, match the full series' state up to there (all pass); the window N_t is an integer in [50, 300] and 200 in the warm-up; the variable-length SMA with a constant N equals the rolling mean to 1e-9.

## Wealth against SPY

![Wealth relative to SPY after tax in the portfolio](assets/fig07-relative.png)

In the portfolio the base ends at 3.45 times SPY's wealth (a CAGR 4.7 points above, after tax); MACRO ends at 3.69, MACRO-UPRO at 4.22, the best dynamic rule at 4.02 and Octa QLD D4_IV36 at 2.31. The base stays above SPY on 96.4% of the days after the first year; the best dynamic rule on 94.2%, with a relative drawdown of 32%.

## Hypotheses

| H | result | measured |
|---|---|---|
| H1 shorter when tense does not help | holds | median gap of the Sharpe -0.020 over 25 variants, 12% above zero, SPA p 0.833 |
| H2 longer when tense does not help | holds | median -0.029 over 20 variants, none above zero, SPA p 1.000 |
| H3 none of the 45 passes the rule | holds | none swaps; SPA over the 45 p 0.513; at most 3 of 7 gates |
| H4 the base already filters the VIX | holds | off on 87.8% of the 735 tense sessions (bar 70%) |
| H5 the map is noise | holds | SPA over the 49 cells p 0.457 |
| H6 MACRO beats the base on the slice alone | holds | +1.44 pp (P 0.995), +1.67 on LONG, +1.43 on OOS |
| H7 the gain dilutes in the portfolio (P below 0.95) | **fails** | +0.25 pp, P 0.990 |
| H8 MACRO does not pass the rule | holds | fails the gates (pbo, bootstrap); P and drawdown clauses pass |
| H9 the legacy's two fronts promote nothing | holds | best Sortino P 0.853; best CAGR fails the bootstrap |
| H10 Octa + MF and gold beats Octa + T-bills | holds | P 0.997 to 0.9996 in four cases |
| H11 the combination does not beat its companion | holds | P 0.33 (QLD), 0.26 (TQQQ) |
| H12 no Octa combination takes the base's seat | holds | no swap; Octa QLD Sharpe 0.34 against 0.53 |

## Decision

The frozen rule, on the five upgrades that came closest (P, MAIN, after tax with the final liquidation):

| upgrade | P(CAGR above base) | clause (i) at least 0.95 | gates pbo / walk-forward / bootstrap / cost | drawdown gap | clause (iii) | swap |
|---|---|---|---|---|---|---|
| SPY>TQQQ D-disc-B-RV | 0.755 | fail | fail / fail / fail / pass | -6.0 pp | fail | no |
| MACRO | 0.990 | pass | fail / pass / fail / pass | -0.0 pp | pass | no |
| MACRO-UPRO | 0.983 | pass | fail / pass / fail / pass | -0.5 pp | pass | no |
| Octa QLD D4_IV36 | 0.084 | fail | fail / fail / fail / fail | +2.4 pp | pass | no |
| Octa TQQQ D4_IV36 | 0.089 | fail | fail / fail / fail / fail | +2.0 pp | pass | no |

**The base slice stays.** MACRO and MACRO-UPRO are shadows to monitor, not swaps.

## What changed vs the legacy

Of 327 cells (the legacy's tables and tests, rebuilt to its end of 2026-11-20), 266 are inside the registered tolerance and 61 outside. By cause:

- **The rate series.** The legacy took the curve from ^TNX less ^IRX; here DGS10 less DTB3 (the series the library's alarm reads). On the legacy's window MACRO's simple CAGR difference is +1.62 points here too (see the gap definition below). The share of tense sessions with the base off (87.8% against 77%) is not isolated to one cause: the VIX chain (VXO before 1990) and the ruler differ.
- **The simulated vehicles and their ratios.** The fixed SMA200 of TQQQ and SPY>TQQQ has a CAGR 0.7 to 1.0 points below the legacy's on the slice alone (the real funds' expense ratios are taken off before launch here and the raw simulation was used there); every cell that depends on TQQQ moves with it, including MACRO-TQQQ and SPY>TQQQ (their CAGR gaps to the base are 0.6 to 1.5 points lower).
- **The tax.** The legacy's Octa study taxed with 15% on the gain realised in the year (same_year_usd); here the final liquidation. The legacy's dynamic-window study used the law_liq convention, which is the one used here; the BRL tax with the exchange gain is not modelled (the database has no PTAX).
- **Octa's series.** The legacy used QQQ, ZROZ and managed-futures series it downloaded; here the store's simulated QQQ, ZROZ and DBMF. D4_IV36 has a Sharpe of 0.65 and 0.54 here against 0.72 and 0.60 (same close, one session later, QLD), and the mean Octa weight of IV36 is 0.30 (0.26). With the same close, the drawdown of D4_IV36 on TQQQ is -32.3% here (-22.6% there). The legacy's P(D4_IV36 above the slice alone) is 0.88, 0.45, 0.92 and 0.50 against 0.77, 0.35, 0.66 and 0.28 here (and the Sharpe gaps 0.10, -0.02, 0.13 and 0.00 against 0.06, -0.05, 0.03 and -0.08), so the companion's edge is smaller here, and the legacy's choice of D4_IV36 on TQQQ with the same close does not hold. The legacy's conclusions on the dynamic window and on the rest of Octa hold; on MACRO the legacy adopted it, and here it replicates on the slice alone but does not swap the base in the portfolio.
- **The SPA and the PBO.** The SPA p over the 49 cells and over the 45 variants is 0.48 and 0.53 on the legacy's window (0.46 and 0.51 on the full one) against 0.82 and 0.86 there; the PBO is 0.81 (0.66). No cause isolated; the conclusion is the same: the gap to the base is noise.
- **The legacy's delay 1 is this study's base execution** (the legacy's delay 0 is the same close, run here for Octa and for the parity of the same-close cells). The parity cells for the gates and the PBO come from the run on the full window (to 2026-11-27), not the one cut at 2026-11-20.
- **The gates.** The legacy counted the gates in its own form (a count of 3 for D4_IV36; here 5 of 7 on the absolute curve); the swap rule here uses the gates of the difference curve against the base. The legacy counted the execution delay as a configuration (190 and 120); here the delay is a column and not a trial.
- **No cause isolated** for four groups: the OOS CAGRs of TAT, SSO, MACRO and MACRO-UPRO (0.6 to 0.9 points below the legacy's; TAT 12.65% against 13.40%), the MAIN cells of the two managed-futures versions (CAGR, a Sharpe 0.07 lower, a Sortino 0.13 lower: the managed-futures series differ) the SSO's P(Sortino) and its drawdown gap on LONG, MACRO-UPRO's CAGR on LONG (22.2% there, 21.7% here), and the six d_cagr cells that stay 0.2 to 0.55 points outside even on the simple difference (SSO and TAT50+MFGLD50 on MAIN and LONG, TAT+MFGLD-IV and MACRO+MFGLD-IV on LONG; the base's own CAGR is 0.4 points lower here, inside its tolerance, and the rule's is not). The conclusions of those cells do not change.
- **The gap definition.** Seventeen of the cells outside are d_cagr cells: the tolerance compares this study's geometric gap with the legacy's simple difference of CAGRs, which is larger when the CAGRs are high (MACRO on LONG: +1.94 there, +1.65 here, where the simple difference is +1.92 and 1.92 / 1.163 = 1.65). On the simple difference 7 of the 17 come back inside the tolerance (MACRO on MAIN and LONG, MACRO-UPRO on MAIN, LONG and OOS, TAT+MFGLD-IV and MACRO+MFGLD-IV on MAIN), 4 belong to the TQQQ group above and 6 are in the group with no isolated cause.
- **Not rebuilt.** The legacy's rolling windows of 5 to 20 years and its 1963-99 sub-periods other than OOS (descriptive), the brokerage permissions for leveraged ETFs (cited, not tested) and the 4 trial rows of the strategy loop that wrote the macro alarm (counted in the ledger).

## Conclusion / what I'd run

- **Keep the base slice**: SMA200 +-2% on SPY, UPRO while on, IEF while off. A volatility-driven window, a different vehicle or window of the map, and Octa K6 beside any companion do not beat it with P of at least 0.95 and the gates in the portfolio after tax; some are ahead on the point estimate (SPY>TQQQ +0.67 points, MACRO-TQQQ +0.92 with P = 0.865) and none clears the rule.
- **MACRO is the one worth a shadow.** +0.25 points a year in the portfolio, +1.4 on the slice alone, the same drawdown, stable across costs, windows and entry dates. It adds a macro dependency (a rates and an unemployment series, with a lag of 45 sessions), it was chosen by the legacy after it saw this data, and the gates fail; I would run it as a paper shadow for a year before it takes IEF's place, and treat its first out-of-sample months as the test.
- **Octa K6 is not a slice.** If a trend-and-hedge sleeve with a shallow drawdown is the goal, managed futures and gold alone do it with a higher Sharpe than Octa beside them on the deciding window and execution (MAIN, one session later); on the longer window Octa beside them is ahead.
- **Not shown.** The tax in BRL on the exchange gain, MACRO's alarm with real-time data (the series are final, not as first published) and the broker's permissions.

**Fund due diligence (Rule 6).** The funds this study keeps are those of the base slice and of study portfolio/000's portfolio, read on 2026-12-09 for studies portfolio/000, trend-sleeve/001 and trend-sleeve/003 (within a month) and cited here. SPY, SSO, QLD, TQQQ, ZROZ, GLD, DBMF and KMLM appear only as alternatives that were tested and are not recommended or kept; they got no due diligence (see Caveats).

| Fund | Role | Expense ratio | Net assets | Source | Risks and notes |
|---|---|---|---|---|---|
| UPRO | the "on" asset of the slice | 0.88% net (waiver through 2027-09-30) | US$4.63B (the ProShares page, no as-of date shown; NAV of 2026-12-08); another listing gave US$5.45B on 2026-09-18 | [ProShares UPRO page](https://www.proshares.com/our-etfs/leveraged-and-inverse/upro), read 2026-12-09 (study trend-sleeve/001) | 3x the daily S&P 500 return: other holding periods differ materially; the study deducts 0.91% a year before launch |
| IEF | the "off" asset | 0.15% | US$44.97B on 2026-12-08 | [iShares IEF page](https://www.ishares.com/us/products/239456/ishares-7-10-year-treasury-bond-etf), read 2026-12-09 (studies trend-sleeve/001 and trend-sleeve/003) | effective duration 6.92 years on 2026-12-07; no notice of an index, manager or fee change |
| RSST | 30% stock plus trend | 0.99% | US$528.93M, trailing returns as of 2026-09-09 (older than a month) | [Yahoo Finance quote](https://finance.yahoo.com/quote/RSST/), read 2026-12-09 (study portfolio/000) | young fund; the listings found disagree on its size; trend futures drag in equity rallies |
| JPFP | 15% stock plus trend | 0.59% | US$142M on 2026-12-01 | [stockanalysis.com](https://stockanalysis.com/etf/jpfp/), read 2026-12-09 (study portfolio/000; aggregator) | five months of history, so every backtest number models it as RSST |
| GDE | 35% stock plus gold | 0.20% | US$495.95M on 2026-06-30 (the issuer's fact sheet; older than a month) | [WisdomTree GDE page](https://www.wisdomtree.com/investments/etfs/capital-efficient/gde), read 2026-12-09 (study portfolio/000) | real drawdowns of -30.8% (2022) and -16.0% (2026) on monthly closes; gold futures add leverage |

## Caveats

- **In-sample, and MACRO and Octa were chosen after the result.** The legacy saw MAIN, LONG and 1968-1999 before it recommended them; the only data it had not seen is 2026-11-20 to 2026-11-27. H6 is a replication on the same data and not a test. The family's n is 1,068,682 and the deflated Sharpe is a floor.
- **The probability of ending ahead can be high on a tiny gap.** MACRO's P = 0.990 is on +0.25 points a year with a low-variance difference; it is not a reason to swap, which is what the gates are for, and the gates have no power at this n (power 0.0).
- **The macro alarm uses final data.** UNRATE and the rates are the revised series, with the lag of 45 sessions; the alarm as it would have printed in real time differs, and UNRATE had to be synced for this study (its last stamp is 2026-11-01).
- **Simulated before launch.** UPRO, SSO, QLD, TQQQ, ZROZ and the managed-futures series are simulated before their funds (UPRO before 2009, TQQQ before 2010); the real funds' expense ratios are taken off, the financing costs of the swaps are not published.
- **The tax is a model**: 15% of each year's realised gain in USD with the final liquidation; Law 14,754 taxes the gain in BRL and the PTAX is not in the database.
- **The parity** has 61 cells outside the tolerance of 327; the groups are above.
- **Counting.** The 223 configurations include three duplicates (the UPRO / SMA200 cell is the base; SSO and SPY>TQQQ of B are cells of the map), so 220 are distinct and the count is conservative. The `data.er_pre` field of the summary lists study return-stacking/004's ratios; the ones this study applies are in `meta.yaml` (`costs.er`).
- **Sub-windows.** The tax liquidation falls on the last session, so the sub-windows 2000-2009 and 2010-2019 are cuts of the after-tax curve with no liquidation and 2020-2026 carries the tax on the gain accumulated since 2000; compare them within a window, not across windows.
- **The lookahead test** covers five of the nine dynamic rules (on the SPY signal series) and Octa, not every rule.
- **No due diligence of the alternatives.** SPY, SSO, QLD, TQQQ, ZROZ, GLD, DBMF and KMLM are cited as tested alternatives only; none is recommended or kept. If MACRO becomes a shadow worth running, SPY gets a due diligence before.
- **Broker practicalities** (the permission for leveraged ETFs, the margin) were not tested.

## Reproduce

```
uv run python studies/trend-sleeve/004-sleeve-signal-upgrades/src/run.py    # about four minutes, writes results/ and assets/
uv run python studies/trend-sleeve/004-sleeve-signal-upgrades/src/run.py --tables    # the tables again from results/summary.json
uv run pytest studies/trend-sleeve/004-sleeve-signal-upgrades/tests
```

The run reads the market store (`oq_data.store`) and the registered `meta.yaml`; it loads the code of studies return-stacking/004, portfolio/000, trend-sleeve/001, trend-sleeve/002 and trend-sleeve/003 from their files (never edited), reads the numbers it cites from their `summary.json`, takes the signals from `oq_tools.signals`, and writes nothing to the database.

## References

- Hoffstein, Faber and Braun, *Return Stacking*.
- Kaufman, *Trading Systems and Methods*: the adaptive moving average; Chande, the variable index dynamic average (VIDYA).
- Bailey and Lopez de Prado, the probability of backtest overfitting and the deflated Sharpe ratio; Hansen, the superior predictive ability test; Politis and Romano, the stationary bootstrap.
- Estrella and Mishkin, the yield curve as a predictor of recessions.
- Studies return-stacking/004, portfolio/000, trend-sleeve/001, trend-sleeve/002 and trend-sleeve/003 of this repository; the legacy studies `etf/tat-dynamic-window`, `etf/tat-sleeve-upgrade` and `etf/octa-k6-diversifier`.

<!-- validation: Opus validator, 2 rounds, both keep-draft. Round 1 (results reproduced byte for byte, pre-registration order confirmed) found a wrong cause for the MACRO gap against the legacy (the gap definition), unexplained parity groups, the PBO described as measured on the difference curve, a few claims stronger than the results (the fixed map, the Octa conclusion, generalisations from MACRO), and the 1968-1999 window run with more rules than registered; fixed in the commit titled 'fixes from the first validation round'. Round 2 confirmed those fixes and left eleven text items (a miscounted d_cagr group, one parity cell with no group, the PBO scope, an order swap in the LONG Octa numbers, the lookahead coverage wording), fixed in the commit that adds this note, with no re-validation and no change to any result. Kept as draft per the verdict; no 3rd round. -->
