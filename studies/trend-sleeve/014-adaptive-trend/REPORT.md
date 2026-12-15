---
title: "Adaptive Trend (TQQQ, TMF, volatility sizing) replicates, keeps its edge when every setting moves by 25%, and is the first rule of the series to pass the frozen swap rule at its registered fill: +3.5 points a year over the base slice at P 1.00 with a drawdown 1.9 points shallower. The pass depends on TMF, and the rule cannot be told apart from TAT-NDXDIP-MACRO"
slug: trend-sleeve/014-adaptive-trend
date: 2026-12-14
status: draft
language: en
origin_post:
  url: https://www.reddit.com/r/TQQQ/comments/1ykd5c6/tqqq_adaptive_trend_strategy_20102026_552_cagr/
  id: 1ykd5c6
  date: 2026-12-14
series: trend-sleeve
asset_class: [us-equity, letf, treasuries]
topics: [trend, dip-buy, volatility-sizing, tqqq, tmf, replication, ablation, overfit, pbo, monte-carlo, swap-rule, tax]
related: [trend-sleeve/004-sleeve-signal-upgrades, trend-sleeve/007-tqqq-dipbuy-shield, trend-sleeve/012-public-rules-vs-sleeve, portfolio/000-return-stacking-final-portfolio]
---

# Adaptive Trend (TQQQ, TMF, volatility sizing) replicates, keeps its edge when every setting moves by 25%, and is the first rule of the series to pass the frozen swap rule at its registered fill: +3.5 points a year over the base slice at P 1.00 with a drawdown 1.9 points shallower. The pass depends on TMF, and the rule cannot be told apart from TAT-NDXDIP-MACRO

**TL;DR**

- **The post replicates** (H1 holds, 7 of 7 cells). On the real TQQQ from 2010-02-11 to 2026-12-11, trading at the next open with 10 bps a side, the rule makes 53.72% a year with a -45.56% maximum drawdown, against the author's 55.18% and -45.78%. TQQQ held matches to the hundredth (37.92% and -81.66%), so the prices are the same. The synthetic 3x Nasdaq since 1985 gives 46.92% against 47.3%, and the 3x S&P since 1962 gives 19.41% against 20.9%. Trading one session late gives 50.46% against 48.96%, which sits on the 1.5-point edge of the tolerance. An addendum registered after the main run (H10 holds) closes the headline gap: with the volatilities on log returns the rule makes 55.58% (late: 49.35%), and the mean CAGR gap over the four rule cells halves (0.6 against 1.2 points); in ruler P it changes nothing (+3.44 points against +3.48).
- **Each piece does what the commenters said** (H2 holds). On the real TQQQ the dip-buy is worth 14.1 points a year, and dropping the volatility sizing makes the drawdown 20.3 points deeper (-65.8%). TMF in place of T-bills adds 5.7 points. The 28 one-at-a-time moves of ±25% keep a median of 97% of the CAGR and at least 80% (H3 holds). The PBO of the 729-cell grid is 0.15 on the synthetic Nasdaq (H5 holds) but 0.56 on the real TQQQ alone.
- **The setting was not tuned on 2010-2026 alone** (H6 falls). The post's cell ranks 15th of 729 on the real TQQQ and 17th on the synthetic Nasdaq of 1986-2009, the history before the author's own backtest. On the 3x S&P, 1962-1985 was not below T-bills (8.4% against 6.8%; H4 falls), so the commenter's 1.7% on a large-growth index is not an S&P result.
- **In the final portfolio it passes study trend-sleeve/004's swap rule** (H7 falls). In ruler P on MAIN (1999-12-31 to 2026-11-27, 5 bps, the 15% tax with the final liquidation), ADAPTIVE makes 17.13% a year against the base's 13.19%. The gap is +3.48 points at P 1.00, the drawdown is -38.6% against -40.5%, and the four required gates pass (PBO 0.37 over 36 columns, walk-forward 8 of 8). Clauses (i) and (iii) still hold one session later and from 2003, 2010 and 2015 (the gates were run on MAIN at the registered fill only).
- **Why it is still a draft.** Without TMF the same rule fails the drawdown clause (-42.5%, 2.1 points deeper), and TMF before 2009-04 is a simulation. ADAPTIVE beats TAT-NDXDIP-MACRO, the shadow kept by study trend-sleeve/007, by only +0.57 points at P 0.82, and trails it by 0.13 points one session late. Its deflated Sharpe at the family's n (itself a floor of the trials behind the rule) is p 0.997. In the post's Monte Carlo (H8 holds: 98% and 75% on the Nasdaq) the median 20-year path still has a -75% drawdown.
- **Execution (addendum 2).** Deciding at 15:30 and trading at the close costs 2.1 points a year against the registered next open on 2016-2026 (52.63% against 54.70%), and it changes the decision on 2.7% of sessions. Trading two sessions late costs 7.5 points on the real TQQQ and 0.9 in the portfolio, and the swap rule then fails its bootstrap gate (H12 falls). A 30 bps opening spread costs 1.9 points.

## Why

Study trend-sleeve/007 tested an earlier rule from the same site (the SMA200 ±3% of the Nasdaq-100 into TQQQ, a dip-buy and a volatility shield). It kept TAT-NDXDIP-MACRO as a shadow because its drawdown failed the swap rule. The author of that page now publishes its successor, "Adaptive Trend", with three changes: a 100-day return filter on the trend, a sizing that compares short against long volatility (so a volatile market does not keep shaking the position out), and TMF instead of cash while out. The post reports 55.2% a year and a -45.8% drawdown on the real TQQQ, plus a synthetic history to 1962 and a Monte Carlo. This study asks three things. Does the post replicate? Where does the edge come from, and how fitted is it? Does it replace the base slice of the final portfolio under the rule frozen before any of these candidates were seen?

## Data & method

- **Data.** `oq_data.store`. Bars (yfinance) for ^NDX, ^GSPC, ^IRX, TQQQ, TMF and UPRO, synced on 2026-12-14 to 2026-12-11, and the store's simulations TQQQSIM, UPROSIM and TMFSIM (to 2026-11-27) through `load_prices`. The synthetic 3x Nasdaq is study trend-sleeve/007's port of the site's formula on the ^NDX. The TMF leg is the real fund from its launch, spliced onto TMFSIM, which tracks TMF within 0.1 point a year after the launch.
- **The rule** (`src/adaptive.py`, `meta.yaml` `rule`). It is study trend-sleeve/007's `dip_shield` state machine with the trend condition widened by ROC(100) ±5%. A test checks that, with that condition off, it is `dip_shield` exactly. On top of it sit the 100/50/0 sizing and the TMF state (its own SMA200 ±3%). All signals are read at the close.
- **The author's convention** (the replication, ablation, grid, eras and Monte Carlo): no tax, 10 bps a side on the change of the target, and the target held every session. The real panels trade at the next open (the overnight gap at the old weights, study trend-sleeve/007's filler) and the synthetic ones at the next close. Cash is the previous session's ^IRX.
- **The 751 configurations** (registered in `meta.yaml` before the run): the 729 cells of a 3^6 grid (band, momentum threshold, RSI level, stop, volatility floor and crisis level, each at 0.75, 1 and 1.25 of the post's value), 16 more one-at-a-time moves (the 28 moves of all 14 parameters, less 12 that are grid cells), and 6 ablations.
- **Rulers S and P** are study trend-sleeve/007's, loaded from its file: decided at the close of t and traded at the close of t + 1, 5 bps a side, the 15% tax with the final liquidation. In P the rule fills the 20% slice of study portfolio/000's final portfolio (30 RSST / 15 JPFP / 35 GDE / 20 slice).
- **The swap rule** (frozen in study trend-sleeve/004) has three clauses on MAIN. (i) P(CAGR above the base) is at least 0.95 by the paired stationary bootstrap of monthly log differences. (ii) The gates `pbo`, `walk_forward`, `bootstrap` and `cost_stress` pass on the daily difference curve before tax. (iii) The maximum drawdown is at most 2 points deeper than the base's. The PBO of clause (ii) is taken over BASE, ADAPTIVE and its 34 variants in P.
- **Integrity.** The base in P on MAIN equals portfolio/000's `FINAL.headline_net`: CAGR 13.556%, difference 1.4e-8; drawdown difference 2e-16. TQQQ held equals the post to 2e-6. Every decided row sums to 1. Cutting the inputs at 12 random dates changes no earlier row.
- **A prototype was run before the registration.** One scratch run of the rule on the real TQQQ checked that the store could replicate it, and its numbers are written in `meta.yaml` (`prototype`). H1, H2 and H9 were registered after seeing them. Their bars are the author's and commenters' claims, not the prototype's results. No grid, era, Monte Carlo or ruler S or P had been run.

## Registered hypotheses

| hypothesis | bar | result | verdict |
|---|---|---|---|
| H1 replication | ≥ 75% of 7 post cells within 1.5 pts CAGR / 3 pts DD | 7 of 7 | holds |
| H2 ablation | dip ≥ 5 pts CAGR, sizing ≥ 10 pts DD (both signs on SYN_NDX), TMF ≥ 2 pts | real: 14.1 pts, 20.3 pts, 5.7 pts; synthetic: 14.4 pts, 29.5 pts | holds |
| H3 robustness | median ≥ 85%, worst ≥ 70% of the CAGR | real 97% / 83%; synthetic 97% / 80% | holds |
| H4 eras | 3x S&P 1962-85 under T-bills; beats the 3x Nasdaq held in each era | 8.4% against 6.8% T-bills; +4.5, +64.1, +15.8 pts | falls |
| H5 grid PBO | < 0.5 on SYN_NDX | 0.145 (real TQQQ alone: 0.557) | holds |
| H6 selection on 2010+ | top quarter on REAL and not before 2010 | rank 15 and 17 of 729 | falls |
| H7 decision | no swap, and P(above TAT-NDXDIP-MACRO) < 0.95 | swap; P vs TAT 0.82 | falls |
| H8 Monte Carlo | NDX: DD ≥ 90%, CAGR ≥ 60%; SPX: DD ≥ 75%, CAGR < 60% | NDX 0.98 / 0.75; SPX 0.86 / 0.55 | holds |
| H9 execution | one session late costs ≥ 3 pts and deepens the DD | -3.26 pts; -45.6% to -52.2% | holds |
| H10 (addendum) LOGVOL | the 4 rule cells within tolerance and a smaller mean CAGR gap than the registered rule | 4 of 4; 0.62 against 1.21 pts | holds |
| H11 (addendum 2) decay | on the real TQQQ every executable fill from D1 open to D3 close beats TQQQ held (37.92%) with a drawdown above -60% | worst 46.05% / -55.2% (LOGVOL 45.58% / -55.2%) | holds |
| H12 (addendum 2) swap at every close fill | the full swap rule passes in P at D1, D2 and D3 close | passes at D1 and D3 close; fails at D2 close on the bootstrap gate | falls |
| H13 (addendum 2) the 15:30 decision | the fund weight differs from the close decision on ≤ 5% of sessions, and the 15:30 MOC CAGR is within 2 pts of D1 open (2016-2026) | 2.7% of sessions; -2.08 pts | falls |
| H14 (addendum 2) the bracket | each open's CAGR lies between its two neighbouring closes | holds for ADAPTIVE; LOGVOL's D1 open is above both | falls |
| H15 (addendum 2) cost of the open | D1 open at 30 bps a side costs < 3 pts against 10 bps | -1.87 pts (LOGVOL -2.00) | holds |

## Replication

| cell | source | panel | window | claimed CAGR | rebuilt | claimed max DD | rebuilt | within |
|---|---|---|---|---:|---:|---:|---:|---|
| TQQQ held | author | real TQQQ, next open | 2010-02-11 to 2026-12-11 | 37.92% | 37.92% | -81.66% | -81.66% | yes |
| the rule | author | real TQQQ, next open | same | 55.18% | 53.72% | -45.78% | -45.56% | yes |
| the rule, one day late | author | real TQQQ, second open | same | 48.96% | 50.46% | -52.45% | -52.23% | yes (at the edge) |
| the rule | author | synthetic 3x Nasdaq, next close | 1985-10-01 to 2026-12-11 | 47.3% | 46.92% | -60.8% | -60.73% | yes |
| 3x Nasdaq held | author | same | same | 14.8% | 14.76% | -99.98% | -99.98% | yes |
| the rule | author | 3x S&P (UPROSIM), next close | 1962-01-02 to 2026-11-27 | 20.9% | 19.41% | -66.8% | -66.65% | yes |
| 3x S&P held | author | same | same | 8.9% | 8.04% | -98.1% | -98.45% | yes |
| next close since 2010 | laurenthu | real TQQQ | 2010-02-11 to 2026-12-11 | 47.6% | 54.10% | -48.7% | -47.07% | no |
| no dip-buy, next close | laurenthu | real TQQQ | same | 38.3% | 39.28% | | | yes |
| no sizing, next close | laurenthu | real TQQQ | same | | | -70% | -66.77% | no |
| synthetic 1988-2009 | laurenthu | synthetic 3x Nasdaq | 1988-01-04 to 2009-12-31 | 42% | 40.65% | -56% | -52.01% | no |
| UPRO since 2009 | r_brockmaniv | real UPRO, next open | 2009-06-25 to 2026-12-11 | 35% | 34.22% | -48% | -48.11% | yes |

The 1.5-point gap on the headline cell does not come from costs (zero cost gives 54.66%) or from the 50% state. Holding the target every session gives 53.72%, and letting it drift until the next signal gives 52.45%, which answers the commenter's question. The author's trades a year (8.4) compare with 7.9 here. The addendum (`addendum.yaml`, commit ab864a0, one more configuration in the ledger, registered before its run) finds the cause most likely to be the volatility's definition: on log returns the four rule cells come back as 55.58%, 49.35%, 47.09% and 19.41% (the author: 55.18%, 48.96%, 47.3% and 20.9%), with 8.1 trades a year. The S&P cell does not move: the 3x S&P series, not the rule, carries that gap. The commenter's next-close figure (47.6%) is 6.5 points under this rebuild's next close (54.10%) and 7.6 points under the author's own next-open number, so that cell is not reconciled.

![Growth on the real TQQQ](assets/fig01-growth-real.png)

## Where the edge comes from

Author's convention, real TQQQ (2010-02-11 to 2026-12-11) and the synthetic 3x Nasdaq (1985-10-01 to 2026-12-11):

| rule | real CAGR | real max DD | synthetic CAGR | synthetic max DD |
|---|---:|---:|---:|---:|
| the full rule | 53.72% | -45.6% | 46.92% | -60.7% |
| no dip-buy | 39.63% | -52.2% | 32.53% | -62.8% |
| no sizing (no 50% state, no crisis exit) | 50.17% | -65.8% | 35.00% | -90.3% |
| no crisis exit (100/50 kept) | 52.70% | -47.7% | 42.86% | -65.9% |
| no 100-day return filter | 47.91% | -45.6% | 41.91% | -60.7% |
| T-bills instead of TMF | 47.99% | -45.6% | 42.61% | -60.7% |
| SMA200 ±3% alone, T-bills | 26.85% | -63.0% | 20.54% | -90.7% |
| 3x fund held | 37.92% | -81.7% | 14.76% | -100.0% |

Every piece earns its place on both histories. The dip-buy carries the return, the sizing carries the drawdown, and the 100-day filter and TMF each add about 5 points. Without the sizing, the synthetic drawdown goes to -90%.

![Drawdowns on the real TQQQ](assets/fig02-drawdowns-real.png)

## Robustness of the setting

Each of the 14 parameters was moved to 0.75 and 1.25 of its value, one at a time. The median move keeps 97% of the CAGR on both histories. The worst is the 100-day window cut to 75 sessions on the real TQQQ (83%) and the RSI level cut to 22.5 on the synthetic (80%). The drawdown is stable except when the volatility floor rises to 25% (-51.7% real, -77.2% synthetic) and when the SMA shortens to 150 sessions (-72.8% synthetic).

![One-at-a-time moves](assets/fig03-oat.png)

On the 3^6 grid the post's cell ranks 4th of 729 on the synthetic Nasdaq, 15th on the real TQQQ and 17th on the synthetic 1986-2009 alone. The grid's best cell is the same on all three histories (band 3.75%, stop 2.5%, the rest as the post). Rank before 2010 and rank after it move together (figure 4), so the setting does not look picked on the author's own sample. The grid's PBO is 0.15 over 41 years of the synthetic Nasdaq and 0.56 over the 17 years of the real TQQQ. On the shorter history alone, the in-sample winner falls below the median out of sample more often than not.

![The grid before and after 2010](assets/fig04-grid-before-after-2010.png)

## Eras

| panel | era | rule CAGR | rule max DD | 3x held CAGR | 3x held max DD | T-bills |
|---|---|---:|---:|---:|---:|---:|
| synthetic 3x Nasdaq | 1986-99 | 60.9% | -60.7% | 56.4% | -83.6% | 5.5% |
| synthetic 3x Nasdaq | 2000-09 | 17.1% | -50.9% | -47.0% | -100.0% | 2.7% |
| synthetic 3x Nasdaq | 2010-26 | 51.9% | -46.8% | 36.1% | -81.5% | 1.5% |
| 3x S&P | 1962-85 | 8.4% | -57.8% | 1.5% | -91.8% | 6.8% |
| 3x S&P | 1986-99 | 27.3% | -66.6% | 27.4% | -80.4% | 5.5% |
| 3x S&P | 2000-09 | 14.5% | -52.9% | -23.6% | -98.5% | 2.7% |
| 3x S&P | 2010-26 | 33.2% | -55.9% | 26.5% | -76.8% | 1.5% |

The rule's worst stretch on the S&P is 1962-1985: it is barely above T-bills, with a -57.8% drawdown. The commenter's 1.7% for those years was on a large-growth index the store does not hold. The largest gap over holding the fund is in 2000-2009 (+64.1 points a year on the synthetic Nasdaq, against +4.5 in 1986-1999 and +15.8 in 2010-2026).

## The Monte Carlo

The post's setup: a stationary bootstrap of joint daily rows (the index, the 3x fund, TMF and cash) with a mean block of 63 sessions, 5,000 paths of 20 years after a 252-session warm-up, and the signals rebuilt on each path.

| sample | P(shallower max DD than the 3x held) | P(higher CAGR) | rule CAGR p5 / p50 / p95 | 3x held CAGR p5 / p50 / p95 | rule max DD p50 / p5 |
|---|---:|---:|---|---|---|
| Nasdaq 1986-2026 | 0.98 | 0.75 | 5.5% / 25.6% / 51.0% | -18.0% / 15.6% / 52.8% | -75.0% / -91.7% |
| S&P 1962-2026 | 0.86 | 0.55 | -4.1% / 9.9% / 26.8% | -11.1% / 8.7% / 29.4% | -74.7% / -92.2% |

The post's shares come back (98% and 76%; 84% and 54%). What the post did not show is the level. The median path's drawdown is -75%, and in almost every path (0.99 to 1.00) the rule falls more than 50% at some point in 20 years. Reshuffling 63-session blocks likely breaks up the long trends a trend rule needs (not measured here), so read this as a harsher world than the history, not a forecast. Still, the -46% of 2010-2026 is not the rule's typical worst.

![Monte Carlo](assets/fig05-monte-carlo.png)

## The decision: the slice of the final portfolio

**Ruler S (the slice alone, after tax), MAIN 1999-12-31 to 2026-11-27:**

| rule | CAGR after tax | max DD | gap vs base (pts) | P | gap vs TAT-NDXDIP-MACRO (pts) | P |
|---|---:|---:|---:|---:|---:|---:|
| base (SMA200 ±2% SPY → UPRO / IEF) | 14.86% | -58.5% | | | | |
| TAT-NDXDIP-MACRO | 28.50% | -61.6% | +11.87 | 0.994 | | |
| ADAPTIVE | 33.19% | -52.8% | +15.96 | 0.999 | +3.66 | 0.877 |
| ADAPTIVE, T-bills instead of TMF | 29.12% | -50.6% | +12.41 | 0.997 | +0.49 | 0.562 |
| TQQQ held | -4.03% | -100.0% | -16.44 | 0.164 | | |

From 1986-11-03 ADAPTIVE makes 39.4% against 33.0% for TAT-NDXDIP-MACRO, with a drawdown of -55.6% against -83.8%.

**Ruler P (the final portfolio, after tax), MAIN:**

| slice | CAGR after tax | max DD | gap vs base (pts) | P(above base) | DD vs base (pts) | gap vs TAT (pts) | P(above TAT) |
|---|---:|---:|---:|---:|---:|---:|---:|
| base | 13.19% | -40.5% | | | | | |
| TAT-NDXDIP-MACRO | 16.47% | -44.3% | +2.89 | 1.000 | -3.8 | | |
| **ADAPTIVE** | **17.13%** | **-38.6%** | **+3.48** | **1.000** | **+1.9** | +0.57 | 0.821 |
| ADAPTIVE, T-bills instead of TMF | 16.20% | -42.5% | +2.66 | 1.000 | -2.1 | -0.23 | 0.321 |
| ADAPTIVE, no dip-buy | 15.54% | -39.5% | +2.07 | 0.987 | +1.0 | -0.80 | 0.146 |
| ADAPTIVE, no sizing | 15.82% | -50.7% | +2.32 | 0.952 | -10.2 | -0.56 | 0.314 |
| TQQQ held | 11.52% | -76.6% | -1.47 | 0.318 | -36.1 | -4.24 | 0.020 |

**The swap rule: swap.** (i) P = 1.00. (ii) pbo (0.37 over 36 columns), walk_forward (8 of 8 windows), bootstrap and cost_stress pass; oos_block and forward_stress pass too. (iii) The drawdown is 1.9 points shallower. The DSR, which the rule reports but does not require, fails: p 0.997 at the family's n of 138,396,113, 0.57 at the 751 of this study, 0.19 at the 35 columns of the PBO. The difference of the after-tax CAGRs (not the bootstrap gap above) is 3.94 points at the base cost, and 3.85 and 3.77 at 2x and 3x the cost.

![The final portfolio](assets/fig06-portfolio.png)

## Robustness

- **One session later (D+2):** +3.05 points at P 0.999, with a drawdown 3.5 points shallower than the base (still a pass on clauses i and iii). Against TAT-NDXDIP-MACRO it is -0.13 points at P 0.42.
- **Later entry dates in P:** from 2003 +3.64 points (P 1.00, drawdown +1.9), from 2010 +4.42 (+0.4) and from 2015 +4.48 (+0.4).
- **Eras in P (CAGR after tax, base / TAT-NDXDIP-MACRO / ADAPTIVE):** 2000-2009 7.5% / 8.8% / 9.6%; 2010-2026 16.8% / 21.3% / 21.9%. The gain is in both decades, larger in the second.
- **The last 12 months:** ADAPTIVE is 9.0% of wealth ahead of the base and level with TAT-NDXDIP-MACRO (-0.02%).
- **What the pass rests on:** the drawdown margin is 1.9 points against a limit of 2 deeper. Without TMF the drawdown is 2.1 points deeper and the swap fails, and TMF before its 2009 launch is TMFSIM. Dropping the sizing also fails clause (iii) (P 0.95, a drawdown 10.2 points deeper). Dropping the dip-buy keeps clauses (i) and (iii) (P 0.99, a drawdown 1.0 point shallower) with a smaller gap (+2.07 points); the gates were not run on either.

## Execution: the fill ladder and the 15:30 decision (addendum 2)

`addendum2.yaml` (commit 03d4432) was registered by the validation round, after the main run and before its own run. It measures fills the main run left out. Fills and costs count as execution, not trials, so the ledger gets no new row. Two of its cells had been seen before: D1 open and D2 open (the main run's next open and "late") and D1 and D2 close in ruler P. SAME_CLOSE trades at the very close the decision reads, so it is an optimistic bound, not a fill anyone can get. The 15:30 decision reads the ^NDX at 15:30 New York time through QQQ's 30-minute bars (Alpaca, synced for this addendum: 2,752 sessions from 2016-01-04 to 2026-12-11). On the 22 half days it keeps the close decision. Applied to the close, the proxy tracks the ^NDX within 0.03% on an average day. The rule then runs on the 15:30 price with its state carried from the previous 15:30 decision (`src/execution.py`, `machine_at`); a test checks that at the close it is the main machine exactly. Numbers: `results/execution.md`.

**Real TQQQ, 2010-02-11 to 2026-12-11** (10 bps a side, no tax; the gap is to the registered fill, D1 open):

| fill | ADAPTIVE CAGR | max DD | gap (pts) | LOGVOL CAGR | max DD | gap (pts) |
|---|---:|---:|---:|---:|---:|---:|
| same close (bound, not executable) | 52.96% | -43.8% | -0.76 | 54.66% | -43.8% | -0.93 |
| D1 open (registered) | 53.72% | -45.6% | | 55.58% | -45.6% | |
| D1 close | 54.10% | -47.1% | +0.38 | 54.91% | -47.1% | -0.67 |
| D2 open | 50.46% | -52.2% | -3.26 | 49.35% | -52.2% | -6.24 |
| D2 close | 46.23% | -52.3% | -7.49 | 45.58% | -52.3% | -10.00 |
| D3 close | 46.05% | -55.2% | -7.67 | 46.95% | -55.2% | -8.63 |

Trades a year: 7.9 (LOGVOL 8.1) at every fill. At 20 and 30 bps a side the D1 open loses 0.94 and 1.87 points (LOGVOL 1.00 and 2.00; H15 holds). The D2 open loses 0.91 and 1.82.

**Real TQQQ, 2016-01-04 to 2026-12-11** (the sessions with 30-minute bars):

| fill | ADAPTIVE CAGR | max DD | gap to D1 open (pts) | LOGVOL CAGR | max DD | gap (pts) |
|---|---:|---:|---:|---:|---:|---:|
| same close (bound) | 53.02% | -43.8% | -1.68 | 54.64% | -43.8% | -1.35 |
| decided 15:30, traded at the close (MOC) | 52.63% | -43.8% | -2.08 | 53.26% | -43.8% | -2.73 |
| decided and traded at 15:30 | 51.96% | -45.7% | -2.75 | 52.60% | -43.8% | -3.39 |
| D1 open (registered) | 54.70% | -45.6% | | 55.99% | -45.6% | |
| D1 close | 49.25% | -47.1% | -5.46 | 49.07% | -47.1% | -6.92 |
| D2 open | 46.00% | -52.2% | -8.70 | 45.05% | -52.2% | -10.94 |
| D2 close | 46.38% | -52.3% | -8.32 | 46.26% | -52.3% | -9.73 |
| D3 close | 43.43% | -55.2% | -11.27 | 42.07% | -55.2% | -13.92 |

**Ruler P on MAIN, 1999-12-31 to 2026-11-27** (after the 15% tax, 5 bps; the base runs at the same fill, so each row compares like with like):

| fill | ADAPTIVE CAGR | max DD | base CAGR | gap vs base (pts) | P | DD vs base (pts) | swap rule | LOGVOL gap (pts) | LOGVOL swap rule |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| same close (bound) | 17.21% | -37.1% | 12.71% | +3.99 | 1.000 | +4.7 | swap | +4.04 | swap |
| D1 close (registered in P) | 17.13% | -38.6% | 13.19% | +3.48 | 1.000 | +1.9 | swap | +3.44 | swap |
| D2 close | 16.23% | -37.8% | 12.79% | +3.05 | 0.999 | +3.5 | no: bootstrap gate | +2.95 | no: bootstrap gate |
| D3 close | 16.45% | -37.4% | 12.96% | +3.09 | 0.998 | +2.8 | swap | +3.11 | swap |

In ruler S on MAIN ADAPTIVE makes 33.81%, 33.19%, 28.26% and 29.50% at the same four fills, against 12.25% to 14.86% for the base. On 2016-2026, ruler P gives +5.28 points over the base at P 0.998 for the 15:30 MOC decision, against +4.14 at D1 close (the base trades at the same close in the MOC row and at the D1 close in the D1 row).

What this shows:

- **Late is expensive, and the history is noisy.** Two sessions after the signal (D2 close) cost 7.5 points a year on the real TQQQ and 0.9 points in the portfolio. Three sessions cost slightly less than two in P and S, so the steps are not a smooth decay. The order of the open and the close also flips with the window: over 2010-2026 the D1 close is 0.4 points above the D1 open, and over 2016-2026 it is 5.5 points below. Every executable fill still beats TQQQ held with a shallower drawdown (H11).
- **The swap rule does not survive every delay** (H12 falls). At the D2 close clauses (i) and (iii) hold, but the bootstrap gate fails: the interval of the difference's Sharpe is -0.01 to 1.04, and walk-forward drops to 6 of 8. It passes again at D3 close. The decision of H7 holds at the registered fill only.
- **Deciding at 15:30 rarely changes the decision.** The fund weight decided at 15:30 differs from the close decision on 75 of 2,752 sessions (2.7%, 6.9 a year). The inputs that flip are the dip trigger (20 sessions), the sell and buy conditions (19 and 18), TMF's own state (13), the 100/50 volatility state (9), the 2% stop (8) and the 45% crisis exit (4). The flips cost 0.4 points a year against the same-close bound (52.63% against 53.02%).
- **What 15:30 costs against the registered fill** (H13 falls by 0.08 points): -2.08 points a year traded at the close (MOC) and -2.75 traded at 15:30, on 2016-2026. Most of that gap is the D1 open's good run since 2016 (+5.5 points over the D1 close), not the 15:30 decision: the MOC fill beats the D1 close by 3.4 points on the same sessions. Over 2010-2026 the registered fill and the D1 close are 0.4 points apart, and 15:30 cannot be measured before 2016.
- **The opens in rulers S and P are not measured.** The rulers trade at closes, and their legs before 2010 have no open. The bracket that would stand in for them (each open between its two neighbouring closes) fails for LOGVOL, whose D1 open is above both (H14 falls). So in P the nearest closes are the measurement.
- **The intraday mechanics.** The rule checks the 2% stop and the 45% crisis exit on closes. An investor who looks once a day at 15:30 runs the same checks on the 15:30 price: over 2016-2026 that makes 8 stop exits against 10 at the close, and the same 71 crisis-exit sessions (LOGVOL 70 against 72). A resting stop order that fires on the index's intraday low is a different rule and was not tested.

## What changed vs the original post

- **The headline is 1.5 points lower with the volatility on simple returns:** 53.72% against 55.18%, with the same drawdown and TQQQ held matching exactly. Neither cost, the 50% state nor the fill closes the gap; the volatility on log returns does (55.58%, the addendum's H10). The author most likely measures volatility on log returns; the decision stays on the registered rule, and LOGVOL gives the same answer in ruler P.
- **The S&P since 1962 is 1.5 points lower** (19.41% against 20.9%). UPROSIM is the store's 3x S&P with financing and expense ratio, not the author's simulation. Held, it makes 8.04% against the author's 8.9%.
- **The post's Monte Carlo shares replicate** within 2 points. Its levels add a fact the post leaves out: a -75% drawdown on the median 20-year path.
- **The commenters:** laurenthu's split holds. The dip-buy is the return and the sizing is the drawdown, though the no-sizing drawdown here is -66.8% rather than -70%. Their next-close figure of 47.6% is not reproduced. r_brockmaniv's UPRO check holds (34.2% and -48.1% against about 35% and 48%).
- **Not rebuilt:** the author's 102 recovery variations and the other rules they tried (not counted, so the family's n is a floor), and the large-growth index back to 1928 (not in the store).

## Conclusion / what I'd run

Under the swap rule frozen in study trend-sleeve/004, ADAPTIVE replaces the base slice. It is the first candidate of the series to do so, and the gain over the base holds across entry dates, costs up to 3x and both decades. Four facts make me keep it as a draft rather than move money:

1. The pass sits on a drawdown margin that TMF provides, and TMF before 2009 is simulated.
2. Against TAT-NDXDIP-MACRO, the rule study trend-sleeve/007 already kept as a shadow, the gain is +0.57 points at P 0.82, which is not distinguishable.
3. The bootstrapped world puts the typical 20-year drawdown near -75%.
4. The swap depends on executing on time. Two sessions after the signal (D2 close) it fails the bootstrap gate, though clauses (i) and (iii) still hold (addendum 2, H12). Deciding at 15:30 and trading at the close costs 2.1 points a year against the registered next open on 2016-2026, and in the portfolio it stays ahead of the base (+5.28 points at P 0.998).

What I'd run next:

- Due diligence on TQQQ and TMF (expense ratio, assets, swap counterparties, the 2022 bond drawdown TMF lived through).
- A replication of the pre-2009 TMF leg with the 20-year Treasury yield instead of TMFSIM.
- A forward shadow of ADAPTIVE beside TAT-NDXDIP-MACRO, before any swap, executed as it would really be done (decided at 15:30, traded at the close), with the real fills logged.

## Caveats

- **Due diligence (Rule 6) not done.** The swap would put TQQQ and TMF in the portfolio; neither fund's documents were read in this study. Adoption waits for it.
- **Simulated legs.** TQQQ before 2010-02-11 (TQQQSIM less its expense ratio) and TMF before 2009-04-16 (TMFSIM) are simulations; the decision window (1999-2026) leans on both for its first decade.
- **The author's history was known.** The author built the rule on this history with "an irresponsible amount of compute" and 102 recovery variants alone; the 751 here are a floor of the trials behind it, and the DSR at the family's n is not significant.
- **Prototype before registration.** H1, H2 and H9 were written after one scratch run on the real TQQQ (`meta.yaml` `prototype`); their bars are the post's and the commenters' claims. `meta.yaml` calls it "once", but it lists three fills and three ablations, and it does not list the log-volatility run (55.6%) that `addendum.yaml` says the same prototype made: the disclosure was incomplete at registration, and the addendum is where that run first appears in the repository.
- **H1's late-fill cell sits on the edge** (+1.50 points against a 1.5-point tolerance); with LOGVOL it is +0.39.
- **The addendum came after the main results.** LOGVOL's headline had been seen in the prototype (55.6%); its other three cells and its ruler P row had not.
- **End dates differ.** The bars run to 2026-12-11 (the post's end); the simulated series, the rulers and the Monte Carlo samples end on 2026-11-27.
- **One history.** One path since 1999 decides; the Monte Carlo reshuffles it and is harsher, not independent.
- **Execution (addendum 2).** The swap passes at the registered fill and at D1 and D3 close, but fails a gate at D2 close. The 15:30 decision rests on QQQ as the ^NDX proxy and on 11 years of 30-minute bars. The opens in rulers S and P are not measured. Addendum 2 was registered by the validation round after the main results and two of its fills had been seen (`addendum2.yaml` `seen_before`).

## Reproduce

```sh
uv run oq-data sync yfinance --symbols TQQQ,TMF,QQQ,UPRO,^NDX,^GSPC
systemd-run --user --scope uv run python studies/trend-sleeve/014-adaptive-trend/src/run.py   # about a minute; figures need kaleido outside a pipe
uv run python studies/trend-sleeve/014-adaptive-trend/src/execution.py   # addendum 2; needs the 30m bars of QQQ, TQQQ and TMF (Alpaca) in the store
uv run pytest studies/trend-sleeve/014-adaptive-trend/tests
```

The run writes the addendum's LOGVOL cells beside the registered ones (`results/tables.md`, "Addendum").

## References

- u/No-State5924, [TQQQ Adaptive Trend Strategy (2010–2026)](https://www.reddit.com/r/TQQQ/comments/1ykd5c6/tqqq_adaptive_trend_strategy_20102026_552_cagr/), r/TQQQ, 2026-12-14, and its comments by u/r_brockmaniv and u/laurenthu; the author's [interactive backtest](https://letftest.com/adaptive-trend/) (not read by this study).
- Bailey, D., Lopez de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5). Bailey, Borwein, Lopez de Prado, Zhu (2017). The probability of backtest overfitting. *Journal of Computational Finance* 20(4).
- Politis, D., Romano, J. (1994). The stationary bootstrap. *Journal of the American Statistical Association* 89(428).
- Brazil, Law 14,754/2023, art. 9 (capital gains of offshore investments, 15%).
- Studies `trend-sleeve/004-sleeve-signal-upgrades` (the swap rule), `trend-sleeve/007-tqqq-dipbuy-shield` (the predecessor rule, the rulers and the site's synthetic fund), `portfolio/000-return-stacking-final-portfolio`.

<!-- validation: keep-draft. One Opus round by a validator who did not write the study. Reproduction: src/run.py rewrites results/summary.json and tables.md byte for byte (git clean after the run); the tests pass. Pre-registration: meta.yaml (ecdcf08) precedes the rule and the run (7c49e72), addendum.yaml (ab864a0) precedes LOGVOL's code (ef71118) and result (198ac4d). The `prototype` disclosure is accurate for what it lists (its six numbers match the run), but it calls the scratch run "once" and omits the log-volatility run (55.6%) that addendum.yaml later says it made; the Caveats now say so. Code against meta.yaml: the machine, the sizing, the TMF state, the open and close fills, the rulers and the swap rule match, and the look-ahead test holds. Text fixes in ff84fa4: dropping the dip-buy was said to fail the swap rule (it keeps clauses i and iii), "beats TAT by -0.13", the commenter's gap (7.6 points to the author, not 6.5), two causes stated as fact (the 2000-09 edge, the Monte Carlo blocks), the 3.94-point CAGR difference labelled, and "still passes one session later" limited to clauses i and iii. Execution (addendum2.yaml, 03d4432, registered by the validator before its run; 30m bars of QQQ, TQQQ and TMF synced from Alpaca with the owner's approval): H11 and H15 hold; H12 falls (the swap fails the bootstrap gate at the D2 close), H13 falls by 0.08 points (15:30 MOC -2.08 points against the registered D1 open on 2016-2026), H14 falls (the opens in rulers S and P stay unmeasured). Kept as draft: the study's own reasons (the TMF drawdown margin, the tie with TAT-NDXDIP-MACRO, no due diligence) stand, and the swap is not robust to a two-session delay. Not verified: the post's and the commenters' figures beyond the numbers quoted, the fund documents, and the 15:30 decision before 2016 (no 30m bars). -->
