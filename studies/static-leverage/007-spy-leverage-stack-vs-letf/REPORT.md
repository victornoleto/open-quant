---
title: "I hold the S&P 500 and want more than $1 of exposure per $1: stack a diversifier or lever the S&P itself? The same-risk comparison, the break-even premium, ten Monte Carlo stress tests and the CART-F5 swap"
slug: static-leverage/007-spy-leverage-stack-vs-letf
date: 2026-12-11
status: published
language: en
series: static-leverage
asset_class: [us-etf, letf]
topics: [leverage, return-stacking, volatility-drag, monte-carlo, break-even, managed-futures, gold]
related: [return-stacking/001-rssx-vs-gde, return-stacking/003-rsst-vs-rssy, static-leverage/002-beat-spy-static-stacks, portfolio/001-f5-and-cart-upro]
---

# I hold the S&P 500 and want more than $1 of exposure per $1: stack a diversifier or lever the S&P itself?

**TL;DR**

- **There was no published post: the "original post" here is an unpublished draft** (`quantlab/studies/portfolio/spy-leverage/post/reddit-full.md`, written 2026-11-19, the merge of its two halves). Its numbers are the parity targets, not the bars. Of 279 comparable cells, **243 (87%) agree within the registered tolerances**; the misses are listed in "What changed".
- **H2, the headline test, fails by a hair.** At the same volatility the 50/50 of RSST and GDE led the levered S&P by +3.6 points a year in 2000-2026 (90% interval -0.1 to +7.5, P(better) 0.94); the registered bar was a lower bound above zero, and it is -0.10 points. Starting the window one session later (the first run's window) the interval is 0.0 to +7.4 and the lower bound +0.002, so the result sits on the edge. In 1988-2026 it is a tie (+1.9, -1.1 to +4.9). **No stack loses in any window (H3 passes)**, and only GDE (2000-2026, lower bound +0.04) and RSSX (2015-2026) clear zero on their own.
- **Where stacking wins clearly is the tail, not the average.** At the same volatility the 50/50 has a maximum drawdown of -47% against -61% for SPY/SSO (every stack at least 12.9 points shallower, H4 passes). In 20-year Monte Carlo paths the chance of a drawdown worse than -40% is lower for the stack in all ten variants (H8 passes), though it is thin where everything crashes together (94% against 96% in the doubled-crash model).
- **The return side is a bet on the premium.** The break-even premium against the levered S&P is **1.2% a year for trend (1.8% from 1988) and 2.4% for gold (2.8%)**, closed form within 0.1 point (H5 passes); carry's is about -0.1%. With the trend and gold premia set to zero the stack ends ahead in only **31% of 20-year paths** (H9 passes); at the break-even, 63%.
- **CART-F5 does not change (H7 passes).** Swapping its 65% stack slice for SPY/SSO at the same volatility loses 2.4 points of CAGR after tax from 2000 (P(better) 0.05) and 1.4 points from 1988. **Three hypotheses fail:** H1 (the RSST stack does not beat the 50/50 split with trend at the 90% level: lower bound -0.1 points), H2 (above) and H10 (in the Covid crash the stack is 3.1 points ahead of the levered S&P, over the 3.0 bar).

## Why

There was no published post. In November 2026 the author drafted one for r/ETFs (the file above) and did not publish it; the draft is the "original post" for this study and everything it says about "the post" refers to that draft. It asks what to do with the second dollar of exposure when the core is the S&P 500: more S&P (SSO, UPRO, or a SPY/SSO mix) or something else stacked on top (RSST = S&P + trend, GDE = S&P + gold, RSSY = S&P + carry, RSSX = S&P + gold and bitcoin). Its argument has three steps, which are the three comparisons here: stacking against splitting the dollar is rigged (the stack carries twice the exposure); the fair fight is at the same volatility, with the S&P levered by a SPY/SSO mix until it matches the stack; and the number worth carrying away is the break-even premium, how much the diversifier must earn over cash for the stack to tie. A Monte Carlo of ten variants and a swap test on the author's portfolio (CART-F5) follow.

Hypotheses (registered in `meta.yaml` before the first run, after reading the draft and the legacy study; none changed afterwards):

- **H1**, stacking beats splitting the dollar, for trend and for gold (lower bound of the 90% interval above zero in 2000-2026, same sign from 1988).
- **H2**, the 50/50 RSST/GDE beats the levered S&P at the same volatility in 2000-2026 (lower bound above zero).
- **H3**, no stack loses to the levered S&P at the same volatility in any window (upper bound not below zero).
- **H4**, the tail is shallower: every stack's maximum drawdown at least 10 points shallower than the levered S&P's.
- **H5**, the break-even premium is low (trend at most 2.0%, gold at most 3.0%, in both windows) and the closed form `g = m - sigma^2/2` lands within 0.5 points of the simulation.
- **H6**, `g = m - sigma^2/2` explains the gain over SPY within 0.5 points a year for every portfolio of the decomposition.
- **H7**, CART-F5 does not change (the swap changes the portfolio only if P >= 0.95 from 2000 and the median excess is non-negative from 1988).
- **H8**, the tail survives all ten Monte Carlo variants.
- **H9**, with the premium set to zero the stack ends ahead in fewer than half the paths.
- **H10**, stacking helps in slow bears (2000-02, 2008, 2022) and not in fast crashes (Covid, April 2025; at most 3 points ahead).
- **H11**, the 50/50 does not pass the five required gates at the family's n of 298 (the deflated Sharpe fails).

## Data & method

**Series.** All market data come from the store through `oq_tools.core.backtest.load_prices` (total return, simulated before inception). SPY is SPYSIM less 0.0945% a year; SSO and UPRO are SSOSIM and UPROSIM as they are (net of their own costs); cash is CASHX; gold is GLDSIM less 0.40%; trend before 2000 is the S&P plus KMLMSIM less cash (gross, no fee), from 2000 RSSTSIM, with **2 points a year taken off the whole RSST series** (the draft's haircut for the gap between the real fund and its simulation; 0 is a sensitivity). GDE is rebuilt (90% S&P, 90% gold, financed at cash + 0.90%, fee 0.20%, daily rebalance) with the function of study return-stacking/001; RSSX with its risk-parity weight of bitcoin, loaded from the same study; RSSY is the S&P plus a **synthetic carry leg** (study return-stacking/003's recipe: a weekly regression of the real carry leg on the S&P and on trend since 2024-05-30, bootstrapped residuals, 1,000 seeds) under three premium scenarios (0, +3.22% from AQR 2000+, -0.68% from AQR 2016-11+). Financing above cash is 0.90% a year (the draft's value; return-stacking/001 calibrated 0.70% on the real GDE, kept as a sensitivity). The siblings' code is loaded from their files, never copied.

**Windows.** `L2000` 2000-01-03 to 2026-11-27 (every SIM exists; 6,767 sessions counting the base day, whose own return is ignored; the main one), `L1988` from 1988-01-04 (9,800 sessions; no carry, no bitcoin), `long` from 2015-09-17 (2,816 sessions; the first session with 252 daily returns of BTC-USD, which starts 2014-09-17; used for RSSX and the trio of RSST, GDE and RSSX), and the real funds from each launch.

**Portfolios.** Target weights restored on the last session of each month, 5 bps a side, pre-tax, daily returns. The levered S&P, `LEV(k)`, is built by bands: SPY plus cash up to k = 1, SPY plus SSO from 1 to 2, SSO plus UPRO from 2 to 3. For each stack, **k\* is solved by bisection so that LEV(k\*) has the stack's volatility** (in-sample by construction); the sensitivities match with SSO plus cash, SSO plus IEF, and the **maximum drawdown** instead of the volatility. The comparison is the CAGR difference with a 90% stationary bootstrap (block 21, 5,000 resamples, seed 7) of the daily log excess; "beats" means the interval is above zero.

**Break-even.** Each diversifier leg (excess over cash net of fund costs: trend = RSST - SPY, gold = GLDSIM - cash - 1.10%, gold plus bitcoin = RSSX - SPY, carry = the synthetic leg) is shifted to a mean premium from -5% to +10% in 31 steps; everything rebalances daily, so `g = m - sigma^2/2` holds and the crossing against the split and against LEV(k\*) is found on the grid. Reported: the historical path, the median and the 95th percentile of 1,000 bootstrap paths (the premium needed for P = 0.95), and the closed form.

**Monte Carlo.** Part B: stationary bootstrap of L2000 (block 21), 5,000 paths of 10 and 20 years, eleven portfolios. Part C: ten variants times eleven portfolios, each path built from four primitives (S&P gross, cash, the trend leg, gold gross) from which every fund is rebuilt, so the leveraged funds stay consistent with the S&P: bootstraps of L1988 and L2000 with block 21 and 63; the trend and gold premia set to zero and to the break-even; a multivariate Student-t (3.04 degrees of freedom, the median of three fits, scaled to the sample covariance) and a three-state Gaussian HMM fitted on L1988, both with the means halved toward cash; the HMM with the chance of entering the crash state doubled; and random financing (spread U(0.5%, 1.5%), the implicit cost of SSO and UPRO scaled U(0.5, 1.5)). The HMM (Baum-Welch, 5 starts, log-likelihood -37,786) is a new tool, `oq_tools.retirement.regimes`, written for this study (hmmlearn is not installed). SSO and UPRO costs are implied from the SIMs: 1.97% and 3.11% a year, correlation 0.997 with SSOSIM.

**CART-F5.** 35 RSST / 30 GDE / 20 SPMO / 15 AVUV, rebalanced yearly with one session of delay, 5 bps a side, 15% tax in dollars on realised gains (study portfolio/001's setup), against CART-F5-LEV, the same with the 65% slice in SPY and SSO at the volatility of the 35/30 slice in L2000 (k = 1.128: 56.7 SPY, 8.3 SSO). The k is frozen in L1988. The same two portfolios are run through `oq_tools.core.sim` with the tax computed in reais (PTAX, loss carried forward) as a sensitivity.

**Checks on the sources.** The simulated SSO and UPRO match the real funds: weekly correlation 0.99999 and 0.9999999, CAGR gap 0.014 and 0.001 points a year (since each launch). The tool and the study's rules have their own tests; the results are the same byte for byte across two runs.

## Stack against splitting the dollar

![Growth of $1 from 2000](assets/fig01-growth.png)

| 2000-2026, same diversifier | stack minus split (points a year) | 90% interval | P(better) | from 1988 |
|---|---:|---|---:|---:|
| RSST against 50 SPY / 50 trend | +3.1 | -0.1 to +6.4 | 0.95 | +4.9 |
| GDE against 50 SPY / 50 gold | +4.4 | +1.2 to +7.6 | 0.99 | +3.0 |
| RSSX against 50 SPY / 50 gold-bitcoin (2015-2026) | +13.1 | +5.1 to +21.3 | 1.00 | |

The stack is ahead of the split in every cell, as the draft says, and by almost the draft's amounts (+3.3 and +4.6). **H1 fails** only because the registered bar was a lower bound above zero for both, and RSST's is -0.1 points. The comparison is uninformative about the second dollar: 100/100 RSST is the 50/50 split with twice the exposure, and the break-even premium for the stack to beat the split is negative (-3.6% for trend and -2.2% for gold in 2000-2026, -4.8% for gold from 1988, and below the grid's -5% for trend from 1988 and for gold plus bitcoin), so the diversifier could have lost money and the stack would still have won. What matters is whether the second dollar should be trend or gold or more S&P.

## Stack against the levered S&P at the same risk

![Stack minus levered S&P at the same volatility](assets/fig02-same-risk.png)

Portfolios in 2000-2026 (pre-tax, monthly restore; `results/tables.md` has the other windows):

| | CAGR | Vol | Sharpe | Max DD | Longest underwater | Worst 10y |
|---|---:|---:|---:|---:|---:|---:|
| SPY | 8.1% | 19.3% | 0.40 | -55% | 6.6 yr | -1.8% |
| SSO | 8.6% | 38.1% | 0.36 | -89% | 14.6 yr | -11.9% |
| UPRO | 5.9% | 57.8% | 0.36 | -98% | 19.6 yr | -24.2% |
| 60 SSO / 40 cash | 7.2% | 22.1% | 0.34 | -66% | 13.1 yr | -5.1% |
| SPY/SSO at the 50/50's volatility (k 1.13) | 8.3% | 21.7% | | -61% | 6.9 yr | |
| RSST | 9.5% | 23.1% | 0.42 | -49% | 3.5 yr | +1.7% |
| GDE | 14.2% | 24.1% | 0.59 | -53% | 3.9 yr | +8.2% |
| 50/50 RSST/GDE | 12.2% | 21.7% | 0.55 | -47% | 3.7 yr | +5.6% |
| 50 SPY / 50 trend | 6.2% | 11.4% | 0.41 | -27% | 3.3 yr | +2.7% |
| 50 SPY / 50 gold | 9.4% | 13.3% | 0.59 | -33% | 3.8 yr | +5.5% |

Stack minus LEV(k\*) with SPY/SSO at the same volatility, points a year (90% interval):

| stack | 2000-2026 | 1988-2026 | 2015-2026 |
|---|---|---|---|
| RSST | +1.0 (-3.5 to +5.7), k 1.21 | +2.3 (-1.7 to +6.4) | -2.3 (-8.0 to +3.8) |
| GDE | **+5.2 (0.0 to +10.6)**, k 1.27 | -0.2 (-4.0 to +3.8) | +3.4 (-4.0 to +11.2) |
| 50/50 RSST/GDE | +3.6 (-0.1 to +7.5), k 1.13 | +1.9 (-1.1 to +4.9) | +1.6 (-3.3 to +6.7) |
| STACK-F5 (35/30) | +3.5 (-0.2 to +7.3) | +1.9 (-1.0 to +5.0) | +1.3 (-3.4 to +6.4) |
| RSSX | | | **+12.7 (+2.8 to +23.4)**, k 1.65 |
| RSST + GDE + RSSX | | | +5.7 (0.0 to +11.6) |

- **H2 fails, by a hair.** The 50/50's lower bound is -0.10 points. It is below zero with D+1 execution (-0.09), at 2x costs (-0.5) and at 3x (-0.9), and about zero with the spread at 0.70% (-0.02); it is +0.9 with no RSST discount. The point estimate stays at +3.6, +3.6, +3.2 and +2.8, and the first run's window (the base day one session later) gives +3.7 (0.0 to +7.4). Read it as "likely better, not established"; the one session that moves the bound by 0.1 point is 2000-01-04, a day on which the 50/50 fell much more than the levered S&P, so dropping it favoured the stack.
- **H3 passes: no cell's upper bound is below zero** (the lowest upper bounds are +2.8 for carry at the AQR 2000+ premium, which is the 95th percentile over the seeds and not an interval, and +3.8 for GDE in 1988-2026).
- **Matching the drawdown instead of the volatility is brutal for the S&P.** To fall only as much as the 50/50 (-47%), SPY/SSO needs k = 0.80, less S&P than plain SPY; the 50/50 then wins by +4.9 points a year (P 0.99, and +3.7 from 1988, interval +0.9 to +6.6).
- **The window matters more than the stack.** From 1988 gold earned 2.4% over cash against 7.9% from 2000, and GDE's edge over the levered S&P goes to -0.2 points. It is a tie in every 1988 cell except the drawdown matching.
- **The real funds since launch are short and mixed.** RSST (2023-09-08 to 2026-11-27, 809 sessions) trails LEV at the same volatility by -5.6 points (-15.1 to +5.0; the draft said -6.0), GDE leads by +4.9 (-8.8 to +20.4), RSSY trails by -5.5 (-16.8 to +9.9) and RSSX by -20.4 (-41.9 to +8.0) in 1.5 years; every interval contains zero.
- **Carry (RSSY, synthetic, 2000-2026).** Its break-even is about -0.1% net of the 0.99% fee, because the carry leg has a negative beta to the S&P (-0.21). Against the levered S&P at the same volatility (k 0.98) it wins by +2.7 points at the AQR 2000+ premium in all 1,000 seeds, and loses by -0.8 at zero premium and -1.6 at the AQR 2016-11+ premium in all of them: the premium decides, not the drag. The real RSSY since 2024-05-31 trails LEV by -5.5 (-16.8 to +9.9).

## Where the extra growth comes from

![Decomposition](assets/fig04-decomposition.png)

| vs SPY, 2000-2026 (points a year) | extra average return | extra volatility drag | extra growth |
|---|---:|---:|---:|
| SSO | +6.0 | -5.4 | +0.5 |
| UPRO | +12.9 | -14.8 | -2.0 |
| LEV(k\*) of the 50/50 | +0.7 | -0.5 | +0.2 |
| RSST | +2.1 | -0.8 | +1.3 |
| GDE | +6.5 | -1.0 | +5.5 |
| 50/50 RSST/GDE | +4.3 | -0.5 | +3.8 |

**H6 passes**: `g = m - sigma^2/2` matches the realised growth within 0.14 points a year in every portfolio (the worst is UPRO). Levering one asset k times multiplies the drag by k^2; trend and gold had about zero correlation with the S&P, so the 50/50 pays a tenth of SSO's extra drag (-0.5 against -5.4 points) for 1.7 points less of extra return. The catch is the left column: the stack gains only if the diversifier earns something.

## The break-even premium

![Break-even](assets/fig03-breakeven.png)

| diversifier | window | break-even vs LEV(k\*) | needed for P 0.95 | it earned | closed form |
|---|---|---:|---:|---:|---:|
| trend | 2000-2026 | **1.2%** | 5.7% | 2.1% | 1.2% |
| trend | 1988-2026 | **1.8%** | 5.5% | 3.9% | 1.8% |
| gold (100/100) | 2000-2026 | **2.4%** | 7.7% | 7.9% | 2.4% |
| gold (100/100) | 1988-2026 | **2.8%** | 7.0% | 2.4% | 2.8% |
| gold + bitcoin | 2015-2026 | **7.0%** | not reached by 10% | 19.0% | 7.0% |
| carry | 2000-2026 | -0.1% | -0.0% | scenario | -0.1% |

All values are percent a year over cash after the fund's costs and financing. **H5 passes**: trend at most 1.8% and gold at most 2.8% on the historical path, and the closed form is within 0.1 point everywhere. Trend clears the bar in 2000-2026 by 0.9 points (it earned 2.1% after the 2-point haircut against a 1.2% need), and gold in 1988-2026 does not (2.4% earned against 2.8% needed), which is the tie in that window. Against the split the break-even is below zero everywhere (-4.9% to -2.2% for trend, gold and carry, and below the grid's -5% in two cells).

## Monte Carlo

Part B, plain bootstrap of L2000 (block 21, 5,000 paths, 20 years; the 10-year table is in `results/tables.md`):

| portfolio | median CAGR | 5th pct | P(beats SPY) | P(DD < -40%) | P(DD < -60%) |
|---|---:|---:|---:|---:|---:|
| SPY | 8.0% | 1.4% | | 59% | 8% |
| SSO | 8.6% | -4.9% | 55% | 100% | 86% |
| UPRO | 5.8% | -13.9% | 40% | 100% | 100% |
| LEV(k 1.13) of the 50/50 | 8.3% | 0.8% | 71% | 75% | 16% |
| RSST | 9.5% | 1.7% | 66% | 77% | 15% |
| 50/50 RSST/GDE | 12.1% | 4.9% | 94% | 57% | 5% |
| 50 SPY / 50 gold | 9.6% | 5.1% | 72% | 5% | 0% |

![Monte Carlo variants](assets/fig05-monte-carlo.png)

Part C, 20 years, 50/50 RSST/GDE against LEV-RSST/GDE (k 1.13 frozen, not refitted per path), 5,000 paths per variant:

| variant | median CAGR stack / levered / SPY | P(DD < -40%) stack / levered | P(stack ahead) | median gap |
|---|---|---|---:|---:|
| bootstrap 1988+, block 21 | 13.8 / 11.9 / 11.4% | 35 / 52% | 75% | +2.0 |
| bootstrap 1988+, block 63 | 13.8 / 11.9 / 11.3% | 37 / 56% | 76% | +1.9 |
| bootstrap 2000+, block 21 | 12.1 / 8.2 / 8.0% | 57 / 75% | 92% | +3.9 |
| bootstrap 2000+, block 63 | 12.3 / 8.4 / 8.1% | 55 / 76% | 93% | +4.0 |
| at the break-even premium | 12.8 / 11.9 / 11.4% | 38 / 52% | 63% | +1.0 |
| **zero premium** | **10.4 / 11.9 / 11.4%** | **47 / 52%** | **31%** | **-1.4** |
| Student-t, means halved | 8.3 / 7.0 / 7.0% | 70 / 77% | 68% | +1.3 |
| HMM, means halved | 8.2 / 7.1 / 7.1% | 82 / 84% | 67% | +1.3 |
| HMM, crash 2x as likely | 8.5 / 7.0 / 7.0% | 94 / 96% | 70% | +1.6 |
| random financing | 13.6 / 11.8 / 11.3% | 36 / 52% | 75% | +1.9 |

- **The tail benefit survives all ten variants (H8 passes)**, but it narrows where everything crashes together: 94% against 96% in the doubled-crash model and 82% against 84% in the HMM, against 70% and 77% in the Student-t variant.
- **The return benefit is a bet on the premium (H9 passes).** With zero premium the levered S&P wins in 69% of the paths; at the break-even the stack wins 63%, not 50%, because the variant sets each leg's premium to the break-even found for a 100/100 stack in 1988-2026 while the paths hold the 90/90 GDE and the monthly restore (the stack's shallower drawdowns compound into a better median); with the main bootstrap windows it wins 75% to 93%.
- **Halving the expected returns does not change who is ahead**: the stack ends ahead in 67% to 70% of paths in the three parametric variants, a little below the 75% to 76% of the 1988 bootstraps, with a median gap of +1.3 to +1.6 points.
- **The regime model says what it says about fast crashes.** Its crash state (7.7% of days, 72% chance of staying a day) has annualised mean log returns of -60% for the S&P, -34% for gold and -64% for trend: gold and trend fall with the S&P there, and the stack's protection comes from the slow states.
- SSO alone has a median of 8.6% in the 2000 bootstrap and an 86% chance of a drawdown worse than -60% over 20 years.

## Episodes

![Episodes](assets/fig06-episodes.png)

| episode | SPY | SSO | SPY/SSO same vol | RSST | GDE | 50/50 RSST/GDE |
|---|---:|---:|---:|---:|---:|---:|
| Dot-com (2000-03 to 2002-10) | -48% | -79% | -53% | -28% | -42% | -35% |
| GFC (2007-10 to 2009-03) | -55% | -85% | -61% | -43% | -42% | -42% |
| Covid (2020-02-19 to 03-23) | -34% | -59% | -37% | -35% | -33% | -34% |
| 2022 | -18% | -39% | -21% | +1% | -19% | -9% |
| Tariffs (2025-02-19 to 04-08) | -19% | -35% | -21% | -29% | -16% | -23% |
| Q1 2026 | -4% | -10% | -5% | -1% | +3% | +1% |

**H10 fails by 0.1 point.** The 50/50 is ahead of the levered S&P by 18.7, 19.3 and 12.0 points in the three slow episodes and by 3.1 (Covid) and -1.8 (tariffs) in the fast ones; the registered bar for the fast ones was at most 3.0. The reading in the draft stands (stacking helps in slow bears and not in fast crashes: RSST fell more than SPY in the 2025 tariff crash, -29% against -19%), but the registered test did not pass. The real funds agree on the tariff episode: RSST -29%, RSSY -24%.

## CART-F5: swapping the stack slice for SPY/SSO

![CART-F5](assets/fig07-cart-f5.png)

| after 15% tax | CART-F5 | CART-F5-LEV | difference | P(LEV better) |
|---|---|---|---:|---:|
| 2000-2026 | 11.9% CAGR, -47% max DD | 9.5%, -57% | -2.4 points of CAGR; bootstrap excess -2.1 (-4.3 to 0.0) | 0.05 |
| 1988-2026 (k frozen) | 14.1%, -47.5% | 12.7%, -57.5% | -1.4 points of CAGR; bootstrap excess -1.3 (-3.1 to +0.6) | 0.13 |

The registered criterion (P >= 0.95 from 2000 **and** a non-negative median from 1988) is met in neither window, so **the portfolio does not change (H7 passes)**. With the tax computed in reais on the same two portfolios the CAGR difference is -2.4 points as well (11.3% against 8.9% after liquidation). The draft's levels are about one point lower (10.9% and 8.4% in 2000-2026) with the same gap (-2.5 points, P 0.04). The levels are **not reconciled**: the tax currency moves the CAGR by about 0.1 point here (11.4% in dollars against 11.3% in reais, both after liquidation), the final liquidation by about 0.5 point (the 11.9% above is the curve before it), and the remaining 0.4 point is unexplained.

## Robustness

**Gates.** The seven gates of `oq_tools.validation.gates` run on each portfolio's daily curve in 2000-2026, with the DSR at the family's n of 298 (ledger rows 63) and the PBO over the 13 L2000 portfolios (0.134).

| portfolio | pbo | dsr | walk_forward | bootstrap | cost_stress | all five |
|---|---|---|---|---|---|---|
| 50/50 RSST/GDE | yes | **no** (p 0.33) | yes (7 of 8) | yes | yes | no |
| RSST | yes | no (p 0.60) | yes (6 of 8) | yes | yes | no |
| GDE | yes | no (p 0.28) | yes (7 of 8) | yes | yes | no |
| STACK-F5 | yes | no (p 0.35) | yes (7 of 8) | yes | yes | no |
| LEV(k\*) of the 50/50 | yes | no (p 0.66) | yes (6 of 8) | **no** (lower bound -0.049) | yes | no |

**H11 passes**: the 50/50 fails the DSR and so the five-gate bar; at the program's n of 138 million trials the DSR p-values are 0.988 or higher for all five. The monitoring gates: the last 12 months were positive for every portfolio but GDE (-9.0%), and **the last three months were negative for all five** (50/50 -15.3%, GDE -24.0%, LEV -6.3%). The levered S&P fails the bootstrap gate that the stacks pass, which is the same finding as the same-risk table in another form.

**Costs and timing** (50/50 against LEV(k\* frozen), 2000-2026): the excess is +3.6 (base, -0.1 to +7.5), +3.6 with each restore one session later (-0.1 to +7.5), +3.2 at 2x costs (-0.5 to +7.0) and +2.8 at 3x costs (-0.9 to +6.6), with P(better) 0.94, 0.95, 0.92 and 0.90. **Sensitivities:** with no RSST discount the 50/50 leads by +4.7 (+0.9 to +8.6) and RSST by +3.0 (-1.6 to +7.9); with the 0.70% spread the 50/50 leads by +3.7 (0.0 to +7.6) and RSST by +1.0 (-3.5 to +5.7); with the base day one session later (2000-01-04) the 50/50 leads by +3.7 (0.0 to +7.4).

**Relative lens** (against SPY, after a 252-day warm-up): the 50/50 beats SPY in 85% of rolling 10-year windows and 76% of 5-year ones in 2000-2026, with a maximum relative drawdown of -32%; the levered S&P at the same volatility beats SPY in 89% of 10-year windows, with a maximum relative drawdown of -17% (the levered S&P wins more often; the 50/50 ends far ahead, 2.76 against 1.06 times SPY).

## What changed vs the original post

| | The draft | Rebuilt here | Why it differs |
|---|---|---|---|
| Publication | Never published | This report | The draft is the original post; its comparisons and numbers are the parity targets |
| End of data | 2026-10-26 | 2026-11-27 | The store has a month more |
| Bitcoin window | 2011-2026 with BTCSIM | 2015-09-17 to 2026-11-27 with BTC-USD (store starts 2014-09-17) | BTCSIM is not in the store. RSSX against the levered S&P: +12.7 (+2.8 to +23.4) against the draft's +13.8 (+3.8 to +24.3); against the split +13.1 against +16.2; break-even 7.0% against 7.8%; earned 19.0% against 20.6%. The 2011-2014 bitcoin years are missing, and the direction is the same |
| Trend before 2000 | A published-data proxy from an earlier study | The S&P plus KMLMSIM less cash, gross | The proxy's code is not in this repository. L1988 reproduces: RSST +2.3 (-1.7 to +6.4) against +2.3 (-1.6 to +6.5); the 50/50 +1.9 against +2.0; GDE -0.2 against 0.0 |
| Start of the main window | 2000-2026 with SPY at 8.2% a year | 2000-01-03 as the base day (SPY 8.1%) | The registered window keeps the return of 2000-01-04 (a large fall for every portfolio); the draft's SPY CAGR (8.2%) and its portfolio table match a base one session later, which is why the 2000-2026 table and decomposition cells miss more here (44 of 54 and 14 of 18) than in the first run (49 and 18) |
| Longest underwater | SPY 4.9 yr, GDE 1.7, 50/50 1.9, 50 SPY / 50 gold 1.7 | 6.6, 3.9, 3.7, 3.8 (daily equity, longest stretch below the previous peak) | The draft does not document its measure; four of the nine underwater cells of the 2000-2026 table miss the 0.5-year tolerance and are **not reconciled** |
| GDE CAGR (2000-2026) | 14.8% | 14.4% | Not reconciled (GDE is rebuilt, not the draft's series); with the 0.70% spread the rebuild gives 14.6% |
| Part B bootstrap | Daily-rebalanced mixes | Daily restore with no cost, as the draft; Part C restores monthly at 5 bps | A deviation from the registered portfolios (monthly, 5 bps), kept because it is the draft's method and the registered Part B bars do not depend on it; 7 of 34 cells miss (SSO median 8.6% against 9.2% and 5th percentile -4.9% against -4.2%; UPRO median 5.8% against 6.8%, 5th percentile -13.9% against -13.1% and P(beats SPY) 40% against 43%; the 50/50's median 12.1% against 12.8% and its P(DD < -40%) 57% against 52%); the cause is not isolated |
| Part C | Ten variants | The same ten, 66 of 70 cells within tolerance | The four misses are the stack's P(DD < -40%) in the 2000 bootstrap (57% against 52%, 55% against 52%), with random financing (36% against 33%), and its median CAGR in the 2000 bootstrap (12.1% against 12.7%). The first run's Student-t sampler did not scale the covariance by (df - 2) / df, which made its volatility far too high (see Caveats); corrected |
| Regime model | Three-state HMM, 11% of days in the crash state | Own Baum-Welch tool, 7.7% of days; means -60%, -34%, -64% | A new tool, since the draft's library is not installed |
| CART-F5 tax | Brazilian Law 14,754 in reais | 15% in dollars, plus the reais version as a sensitivity | portfolio/001's setup; levels are about one point higher here and the gap is the same (-2.4 against -2.5 points) |
| Real RSST against LEV | -6.0 (-15.6 to +4.4) | -5.6 (-15.1 to +5.0) | Within tolerance; the real window runs a month longer (to 2026-11-27) |
| Same-risk and stack-against-split cells (all windows) | 29 cells | 24 within tolerance (22 of 26 and 2 of 3) | The misses are the 2015-2026 cells for GDE (-0.4 against +3.4), the 50/50 (0.0 against +1.6), RSSX (see above) and its split |
| Not in the draft | | H1 to H11 with bars fixed before the run; the gates and the DSR at n of 298; costs 2x and 3x; the carry seeds | The draft states its claims without bars; here the three that failed (H1, H2, H10) are reported as failed |

**Parity overall: 243 of 279 cells within tolerance** (episodes 36 of 36, the drawdown matching 3 of 3, the costs of SSO and UPRO 3 of 3, the real RSST block 3 of 3, the decomposition 14 of 18, the 2000-2026 portfolio table 44 of 54, same-risk 22 of 26, stack against split 2 of 3, Part C 66 of 70, Part B 27 of 34, break-even 16 of 18, CART-F5 7 of 11). The tolerances are in `meta.yaml`; the per-cell values are in `results/parity_cells.csv`.

## Conclusion / what I'd run

- **For someone who holds the S&P and wants more than 1x**, the evidence supports a *conditional* version of the draft's claim. A stack that diversifies the S&P (gold especially, trend a little less) did not lose to levered S&P at the same volatility in any window, and had much shallower drawdowns (-47% against -61%). It beat the levered S&P clearly only where the diversifier had a great run (GDE from 2000, RSSX from 2015); the 50/50 led by 3.6 points from 2000 but its interval includes zero by 0.1 point, and the rest tied. Take the tail benefit as the robust part and the return benefit as a bet that trend earns more than about 1.2 to 1.8% and gold more than 2.4 to 2.8% over cash after fees.
- **The holding I would not make on this evidence**: 100% RSST. Its edge over the levered S&P is a tie in every window and -5.6 points over its 3.2 years of real data; its case rests on the premium and on drawdowns that only help in slow bears.
- **What I'd run**: no change to CART-F5 (the swap loses 2.4 points a year after tax and fails the registered test in both windows). The same-risk test should be re-run when RSST has more than the 3.2 years of real data it has now.

## Caveats

- **In-sample leverage.** k\* is solved on the window it is tested on, which flatters the levered S&P if anything; the Monte Carlo freezes k.
- **H2 is a knife-edge.** It fails on the registered window (lower bound -0.10 points) and passes by 0.002 points when the base day is one session later; the first run used that later base by mistake (the window dropped the first session because DBMFSIM has no return on 2000-01-03), and the second validation round caught it.
- **Simulated history.** Almost everything before 2022-2025 is SIMs: SSO and UPRO before 2006 and 2009, GDE before 2022 (rebuilt), RSST before 2023 (RSSTSIM less 2 points; KMLMSIM-based before 2000), carry synthetic, BTC-USD for the bitcoin window. The 2-point haircut is the draft's and was not re-estimated here; the draft attributes it to the real fund trailing its simulation by about 4 points a year.
- **Windows overlap**: 26.9 years hold fewer than three independent 10-year periods; the intervals are bootstraps of daily excess, not independent samples.
- **Real funds are short**: RSSX has 1.5 years, RSSY 2.5, RSST 3.2, GDE 4.7; their intervals all contain zero.
- **The carry cell of H3** uses the spread over 1,000 seeds, not a bootstrap interval, because the leg is synthetic.
- **The last three months** were negative for every stack tested (-6% to -24%), and GDE's last 12 months were -9%; the gates' monitoring flags are not passed.
- **Four parity cells in Part C and seven in Part B miss, and four underwater-time cells are unexplained** (see the table above).
- **Corrected after the validation rounds** (each time the study was run again): (1) the real-fund block and the carry fit dropped every Monday, because the store's calendar carries the weekend rows of BTC-USD and a return across two NaN rows is NaN; the real RSST block had 629 sessions instead of 809, and RSSY's sign against the levered S&P flipped (from +2.8 to -5.5); (2) the Student-t sampler used the sample covariance as the scale matrix, which for 3 degrees of freedom triples the variance; it is now scaled by (df - 2) / df, and its P(DD < -40%) for the stack fell from 100% to 70%; neither changed a verdict; (3) the L2000 window began one session late (2000-01-04 instead of the registered 2000-01-03), because DBMFSIM has no return on its first day and the window started at the first row where every column was present; with the registered base day **H2 flipped from pass to fail**, and the 2000-2026 portfolio and decomposition cells moved away from the draft (parity from 252 to 243 of 279). The registered count of 36 levered-S&P configurations is conservative: the run executes 27.
- **Due diligence (Rule 6)** on the funds the study keeps or compares, read on 2026-12-11, except SPMO and AVUV, read on 2026-12-14 (issuer pages, SEC filings and Yahoo Finance; no change in expense ratio, index or status since the previous reading, so nothing changes for the portfolio), and the RSST and GDE figures taken from study portfolio/001's due diligence of 2026-11-12/13; a figure older than a month is marked.

| fund | role | expense ratio | net assets | source and date |
|---|---|---|---|---|
| RSST | 35% of CART-F5 | 0.99% | US$528.93M on 2026-09-09 (older than a month); US$572.9M on 2026-11-12 (portfolio/001's due diligence) | Yahoo Finance quote, read 2026-12-11; young fund (2023-09), listings disagree on size; trend futures drag in equity rallies |
| GDE | 30% of CART-F5 | 0.20% | US$454.2M on 2026-10-20 (older than a month); US$383.7M on 2026-11-13 (portfolio/001's due diligence, a different source) | WisdomTree product page, read 2026-12-11; the two figures disagree; gold futures add leverage; real drawdown -30.8% in 2022 |
| SPMO | 20% of CART-F5 | 0.13% net | US$19.85B (Yahoo Finance, read 2026-12-14; as-of date not printed) | Yahoo Finance quote, read 2026-12-14 (the Invesco page loads its figures by script and showed none); SEC 497K of 2026-06-10 (a portfolio manager left on 2026-07-01, no index or fee change); no merger or closure found; S&P 500 Momentum Index, reconstituted twice a year |
| AVUV | 15% of CART-F5 | 0.25% net (gross 0.25%, as of 2026-01-01) | US$32.06B (Yahoo Finance, read 2026-12-14; as-of date not printed; US$31.83B on StockAnalysis the same day) | Avantis AVUV page, read 2026-12-14 (expense ratio; actively managed, no index); SEC 497 of 2026-05-04; Yahoo Finance quote for net assets; no merger, closure or strategy change found |
| SPY | the benchmark and the core of every LEV | 0.0945% gross | US$818.4B on 2026-10-20 (older than a month) | State Street fund page, read 2026-12-11; expense ratio as of 2026-07-21 |
| SSO | the levered leg of every LEV | 0.87% net (the waiver that makes it net ran to 2026-09-30; I did not find its renewal, so the ratio may be out of date) | US$8.81B on 2026-09-18 (older than a month) | Yahoo Finance quote and ProShares fact sheet of 2026-06-30, read 2026-12-11; daily reset, a -89% drawdown in this study's 2000-2026 simulation |

  UPRO, RSSY, RSSX, DBMF, KMLM, GLD, IEF and BIL appear only as historical examples or inputs and have no due diligence here; the study recommends none of them.
- **Not verified**: the draft's definition of underwater time; the cause of the Part B differences; any figure marked older than a month above.

## Reproduce

```sh
uv run python studies/static-leverage/007-spy-leverage-stack-vs-letf/src/run.py
uv run pytest -q studies/static-leverage/007-spy-leverage-stack-vs-letf/tests
```

The run takes about six minutes (Part C dominates; wrap it in `systemd-run --user -p MemoryMax=10G`). `results/summary.json` holds every number; `results/tables.md` the tables of every window; `results/parity_cells.csv` the 279 comparison cells.

## References

- The unpublished draft, `quantlab/studies/portfolio/spy-leverage/post/reddit-full.md` (2026-11-19), and its two halves `reddit.md` and `reddit-montecarlo.md`.
- Studies return-stacking/001 (GDE and RSSX), return-stacking/003 (the synthetic carry leg), static-leverage/002, portfolio/001 (CART-F5, the setup and the due diligence of 2026-11-12/13).
- `oq_tools.retirement.regimes` (the HMM tool of this study), `oq_tools.core.relative`, `oq_tools.validation.gates`, `oq_tools.core.sim`.
- Fund pages and quotes read on 2026-12-11: Yahoo Finance (RSST, SSO), WisdomTree (GDE), State Street (SPY), ProShares (SSO fact sheet).

<!-- validation: published on 2026-12-11 by the owner's decision, without a third Opus round; the open items below (round-2 lines, SPMO/AVUV due diligence) were not re-read. Earlier verdict: keep-draft. Two Opus rounds (commits 9b42d7d -> 1b07609 -> 3e37597 -> this one). Round 1 reproduced the run byte for byte and found three code errors, all fixed in 1b07609: the real-fund block and the carry fit dropped every Monday (RSSY against the levered S&P flipped sign, parity 244 -> 252), the Student-t sampler did not scale the covariance by (df - 2) / df, and a false statement that Part B restores monthly. Round 2 reproduced the run again and found that the L2000 window began one session after the registered base day, which flipped H2 from pass to fail (lower bound -0.10 points); fixed in 3e37597 together with five text corrections, and the 2000-2026 parity moved to 243 of 279. No third round was run: read the lines that changed in 3e37597 (TL;DR bullet 2, the same-risk bullets, Robustness, Caveats, the Start-of-window row of What changed) before publishing. The due diligence of SPMO and AVUV rests on portfolio/001's reading of 2026-11-12 and goes stale on 2026-12-12; re-read it before publishing. -->
