---
title: "F5 against CART-UPRO: the portfolio without the leveraged slice, the one with it, and a weight search that finds nothing a fixed mix does not already give, 2000-2026"
slug: portfolio/001-f5-and-cart-upro
date: 2026-12-09
status: published
language: en
series: portfolio
asset_class: [us-equity, letf, treasuries, gold, managed-futures]
topics: [return-stacking, f5, cart-upro, weight-search, overfitting, tax, gates]
related: [return-stacking/002-factor-etfs-momentum-and-quality, static-leverage/005-satellites-btc-scv-momentum, return-stacking/004-return-stacking-part2, portfolio/000-return-stacking-final-portfolio]
---

# F5 against CART-UPRO: the portfolio without the leveraged slice, the one with it, and a weight search that finds nothing a fixed mix does not already give, 2000-2026

**TL;DR**

- **CART-UPRO beats F5, but by less than the point estimate suggests.** From 1999-12-31 to 2026-11-27, after the Brazilian 15% tax, CART-UPRO (40 RSST / 40 GDE / a 20% slice on SPY's 200-day average) makes **13.71% a year with a maximum drawdown of -40.6%**, F5 (35 RSST / 30 GDE / 20 SPMO / 15 AVUV, fixed, rebalanced yearly) makes **12.62% and -47.0%**, SPY 8.11% and -55.1%. The one bar gives "holds" (P = 0.824, bar 0.80), and it clears the bar by 0.024: it turns into a tie with one session of delay (P = 0.698) and with RSST discounted by 4 points a year (P = 0.774).
- **F5 beats SPY** (+4.51 points a year, 8.2 points shallower, P above 0.999) **and does not pass the gates**: 4 of the 5 required gates pass (only the deflated Sharpe fails, at n = 1,814, p = 0.402; the three-month stress, reported but not required, also fails at -12.6%), so verdict A is out, and the secondary criterion that backs the edge in 2000-2026 (lower bound +1.91%) does not back it in 1988-1999 (-1.35%). **The legacy verdict C reproduces**, by a different route: the legacy ran its gates on the daily excess of F5 over SPY at n = 106,612.
- **The weight search picks nothing.** Of the 1,771 cells of the F5 simplex, F5 is 501st by Sharpe (28% of the cells are better); the PBO is 0.786, the deflated Sharpe of the best cell has p = 0.351, and re-optimising every year ends at 11.81% against 14.17% for the fixed F5 over the same years. In the CART grid no cell beats 40/40 or 45/35 with P above 0.803 (bar 0.95), and the CAGR rises with the GDE weight in all 17 cells (Spearman 1.0), so the grid is a gold-weight dial, not a maximum.
- **The slice is not shown to be insurance.** Against 50/50 without it, the slice adds 0.90 points of CAGR and 5.8 points of drawdown protection at the point estimate, but the paired bootstrap gives P(CAGR higher) = 0.812 and P(drawdown at least 5 points shallower) = 0.198; neither reaches 0.95. Registered as expected, and it is why this study does not call the 40/40/20 a finding.
- **Everything here is in-sample and most of it simulated**: SPMO before 2015 is a proxy (R² 0.24 with a fitted alpha of 3.1% a year), AVUV before 2019 a stand-in 3.04 points a year below the real fund over 2019-2026, RSST and GDE are simulated before 2023 and 2022. All eight registered hypotheses came out as registered; that says the rebuild behaves as the legacy did, not that the portfolio works out of sample.

## Why

The owner could not be sure of access to UPRO (nor to JPFP) at the broker. On 2026-11-06 the legacy diary starts F5 for that reason: the best portfolio without the leveraged slice, with the 15% of AVUV and 20% of SPMO standing in for the equity beta that UPRO would have given. On 2026-11-08 it keeps F5 and fixes the contribution rule (monthly contributions as the rebalancing). On 2026-11-18 the target becomes CART-UPRO, the portfolio of study portfolio/000 (the slice is the portfolio/000 one), and on 2026-11-23 the weights are fixed at 40 / 40 after a grid over RSST / GDE.

There is no post for this study. The legacy work is three studies of the old repository (`etf/f5-gates`, with verdict C; `etf/no-upro-fixed-mix`; `portfolio/cart-upro-weights`), and this one rebuilds them on the market store as one: F5 against CART-UPRO against SPY under the one bar of study portfolio/000, the gates and the A / B / C verdict, then the two weight searches with the trials counted. The conclusions of studies return-stacking/002 and static-leverage/005 (the factor ETFs and the satellites) are read from their summaries, not recomputed.

Eight hypotheses (H1 to H8), their bars and the trial count were registered in `meta.yaml` and committed before the first run, in a new trial family, `stack-weight-search`: 1,790 configurations of this study (1,771 simplex cells, 17 grid cells, 2 named portfolios) plus 24 that the legacy looked at and this study does not rebuild, n = 1,814. The bars were set after reading the legacy studies and the summaries of return-stacking/002, static-leverage/005 and portfolio/000: they test the rebuild, not a fresh claim.

## Data & method

- **Data**: the market store (`oq_data.store`) through study return-stacking/004's fund frame (SPY, RSST, GDE, SPMO, AVUV, UPRO, IEF and T-bills), 1999-12-31 to 2026-11-27, 6,768 sessions. Each fund is its real total-return series from launch, spliced onto the simulation that stands for it before: RSST by RSSTSIM (study return-stacking/000), GDE by GDESIM, UPRO by UPROSIM less 0.91% a year, IEF by IEFSIM less 0.15%. SPMO before 2015 is SPY plus a fitted alpha plus beta times the momentum factor (study return-stacking/002: R² 0.2435, alpha 3.18% a year on its own fit; 3.08% on this frame's 2,757 sessions); AVUV before 2019-09-26 is the small-cap value simulation VBRSIM less the expense ratio, which study static-leverage/005 puts 3.04 points a year below the real AVUV.
- **Portfolios**: F5 is 35 / 30 / 20 / 15 in RSST / GDE / SPMO / AVUV, back to target on the last close of each year. CART-UPRO is 40 RSST / 40 GDE / a 20% slice held in UPRO while SPY closes above 1.02 times its 200-day average and in IEF below 0.98 times (read at the close of t, traded at the close of t+1), back to target on the last close of each month and on switch days; it is study portfolio/000's `R40_IEF`, and the run checks the identity to the last digit. The named alternatives: 45 / 35 / 20 (study portfolio/000's final portfolio), 50 / 50 with no slice, F4 with SPMO held as IEF when the signal is off, and the legacy's fixed mixes F1 (40 / 40 / 20 SPMO), F3 (25 each) and F4 (30 / 30 / 25 / 15).
- **Simulator and tax**: `oq_tools.core.sim.simulate`, closes, 5 bps a side, the Brazilian rule (15% of the net gain realised in each calendar year, paid on the first session of the next, final sale deferred); "after tax" is the `net` curve. SPY is buy and hold with no tax. The simplex curves are computed in vectorised form, before tax, and the run checks them against the simulator (largest relative difference 6.7e-16).
- **The one bar** is study portfolio/000's: "holds" if P(CAGR of C above A) is at least 0.80 on a paired stationary bootstrap (2,000 paths, 12-month blocks, seed 0) and the maximum drawdown is not deeper by more than 2 points; "undoes" if P is at most 0.20 and the drawdown is not shallower by 2 points; else "tie".
- **The gates** are the seven of `oq_tools.validation` on the pre-tax curve (five required: PBO, DSR, walk-forward, bootstrap, cost stress; the 12-month block and the 3-month forward stress are reported). The PBO is over eight portfolios (F5, CART, 45 / 35, no slice, F4 with IEF, F1, F3, F4) and is a diagnostic; the DSR uses the family's n of 1,814.
- **The legacy A / B / C verdict**: A if the five required gates pass; B if not A and the secondary criterion holds in every rebuilt window; C otherwise. The secondary criterion is the lower bound of the 90% interval of the annualised excess of F5 over SPY after tax (stationary bootstrap, 63-session blocks, 5,000 resamples, seed 7) above zero. The legacy used three windows; **the 1972-1987 one is not rebuilt** (the store has no managed-futures series before 1987-12-31), so this study asks for two windows of two.
- **The long window** (1987-12-31 to 1999-12-31) is built from the same code on the long frame; the run checks that it equals the base frame from 1999-12-31 (largest difference 7e-15).

## F5 against CART-UPRO against SPY

Base window, after tax. Sharpe is the post-style one (monthly returns in excess of T-bills, times the square root of 12); "x SPY" is the wealth ratio over SPY across the rolling windows.

<!-- t_head -->
| portfolio | CAGR before tax | CAGR after tax | max drawdown | Sharpe | x SPY | worst 10y | median 10y | 2000-02 | 2008 | 2022 |
|---|---|---|---|---|---|---|---|---|---|---|
| F5 (35 RSST / 30 GDE / 20 SPMO / 15 AVUV) | 13.00% | 12.62% | -47.0% | 0.70 | 1.63 | 6.4% | 13.4% | -15.2% | -28.2% | -8.2% |
| CART-UPRO (40 RSST / 40 GDE / 20 slice) | 14.83% | 13.71% | -40.6% | 0.67 | 2.06 | 7.7% | 15.3% | -20.2% | -20.8% | -18.5% |
| 45 RSST / 35 GDE / 20 slice | 14.65% | 13.56% | -40.5% | 0.66 | 2.02 | 7.4% | 15.2% | -19.7% | -20.4% | -17.6% |
| 50 RSST / 50 GDE (no slice) | 13.58% | 12.81% | -46.4% | 0.66 | 1.74 | 7.0% | 13.8% | -20.9% | -27.1% | -8.9% |
| F4 with SPMO held as IEF when off | 13.32% | 12.55% | -36.5% | 0.75 | 1.61 | 8.5% | 13.2% | -3.3% | -17.8% | -12.7% |
| F1 (40 / 40 / 20 SPMO) | 13.30% | 12.93% | -45.5% | 0.70 | 1.78 | 6.2% | 14.1% | -21.3% | -28.0% | -9.1% |
| F3 (25 each) | 12.85% | 12.47% | -48.5% | 0.70 | 1.56 | 6.4% | 12.9% | -11.3% | -28.9% | -8.5% |
| F4 (30 / 30 / 25 / 15) | 13.02% | 12.64% | -47.0% | 0.70 | 1.64 | 6.4% | 13.4% | -15.2% | -28.5% | -8.8% |
| SPY | 8.11% | 8.11% | -55.1% | 0.46 | 1.00 | -1.8% | 10.0% | -36.7% | -36.2% | -18.6% |

$10,000 becomes $317,426 in CART-UPRO, $244,656 in F5 and $81,436 in SPY. CART-UPRO switches the slice 1.52 times a year. Its 45 / 35 neighbour is study portfolio/000's final portfolio to the last digit (13.56%, -40.5%).

![Growth of 1 after the 15% tax](assets/fig01-growth-after-tax.png)

![Drawdowns after tax](assets/fig02-drawdowns.png)

Under the one bar:

<!-- t_bars -->
| H | C | A | P(CAGR C > A) | CAGR gap | drawdown gap | verdict | registered |
|---|---|---|---|---|---|---|---|
| H1 | CART | F5 | 0.824 | +1.10 pp | +6.4 pp | holds | holds |
| H2 | F5 | SPY | 1.000 | +4.51 pp | +8.2 pp | holds | holds |
| H3 | CART | SPY | 1.000 | +5.61 pp | +14.5 pp | holds | holds |

Two things in the table are worth reading before the "holds". First, CART-UPRO's edge over F5 is **a drawdown edge as much as a return one**: 1.10 points of CAGR at P = 0.824, and 6.4 points of drawdown. The slice is not free in every episode: CART-UPRO is worse than F5 in 2000-02 (-20.2% against -15.2%) and in 2022 (-18.5% against -8.2%; the cause was not isolated, and IEF's own loss that year is the first suspect), and better in 2008 (-20.8% against -28.2%). Second, the sub-windows split the 1.10 points almost evenly:

<!-- t_subwindows -->
| window | F5 | CART | 45/35 | SPY | F5 - SPY | CART - F5 | F5 drawdown | CART drawdown | SPY drawdown |
|---|---|---|---|---|---|---|---|---|---|
| 2000-2012 | 8.66% | 9.86% | 9.51% | 1.77% | +6.89 pp | +1.19 pp | -47.0% | -40.6% | -55.1% |
| 2013-2026 | 16.32% | 17.28% | 17.30% | 14.27% | +2.05 pp | +0.96 pp | -35.3% | -33.9% | -33.7% |
| 1988-1999 (1987-12-31 to 1999-12-31) | 20.81% | — | — | 18.98% | +1.82 pp | — | -16.7% | — | -19.2% |

F5's edge over SPY shrinks from 6.89 points in 2000-2012 to 2.05 in 2013-2026, and in 1988-1999 it is 1.82 points. The relative wealth of F5 over SPY never falls below 1.03 after the 252-session warm-up (its worst day is 2001-01-24); CART-UPRO's falls to 0.93 (2001-02-15) and its largest relative drawdown against SPY is -21.5%, against -15.3% for F5. The relative path, not the point estimate, is where the slice hurts.

## The gates and the A / B / C verdict

<!-- t_gates -->
| portfolio | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | required passed | verdict A |
|---|---|---|---|---|---|---|---|---|---|
| F5 | pass | fail | pass | pass | pass | pass | fail | 4 of 5 | no |
| CART | pass | fail | pass | pass | pass | fail | fail | 4 of 5 | no |

F5 fails the DSR (p = 0.402 at the family's n of 1,814; p = 0.888 at the program's 1,140,939 trials) and the three-month stress (-12.6%, 2026-08-27 to 2026-11-27); the 12-month block is +7.2%. CART-UPRO fails the same two and the 12-month block (-0.1%). The PBO passes at 0.159 but is over eight related portfolios, so it is a diagnostic and not a gate that clears anything. Seven of eight walk-forward windows are positive for F5 (the one that is not is the 2000-03 one, -5.7%).

<!-- t_secondary -->
| RSST scenario | window | excess | interval low | interval high | passes |
|---|---|---|---|---|---|
| main (0 pp) | base | 4.18% | 1.91% | 6.53% | yes |
| main (0 pp) | long | 1.53% | -1.35% | 4.41% | no |
| legacy (2 pp) | base | 3.47% | 1.21% | 5.79% | yes |
| legacy (2 pp) | long | 0.81% | -2.03% | 3.66% | no |
| harsher (4 pp) | base | 2.76% | 0.52% | 5.06% | yes |
| harsher (4 pp) | long | 0.10% | -2.71% | 2.92% | no |

The secondary criterion holds on 2000-2026 and fails on 1988-1999 in every RSST scenario (the discount is 0, 2 or 4 points a year on RSST's returns, since the fund is young and its simulation may be generous). The verdict is **C in all three**: the edge over SPY after tax is positive in the sample the portfolio was chosen on and is not backed in the sample before it. That is the legacy's verdict. The legacy asked for at least two windows of three and also failed its 1972-1987 window (excess +4.80%, interval -0.56% to +11.24%); that window is not rebuilt, so here the C rests on the 1988-1999 failure alone and the 1972-1987 evidence is the legacy's, not reproduced.

## The weight search: the F5 simplex

The four-leg simplex in steps of 5% (RSST, GDE, SPMO, AVUV; all weights non-negative and summing to 1) has 1,771 cells, each rebalanced yearly, before tax. F5 and its three legacy cousins in it:

<!-- t_simplex -->
| cell | CAGR | CAGR rank (of 1771) | Sharpe | Sharpe rank | max drawdown | cells with a higher Sharpe |
|---|---|---:|---|---:|---|---|
| F5 | 13.00% | 616 | 0.716 | 501 | -46.9% | 28.2% |
| F1 | 13.30% | 423 | 0.717 | 490 | -45.4% | 27.6% |
| F3 | 12.85% | 726 | 0.717 | 479 | -48.2% | 27.0% |
| F4 | 13.02% | 604 | 0.724 | 354 | -47.0% | 19.9% |
| best by Sharpe: RSST 0 / GDE 40 / SPMO 55 / AVUV 5 | 13.39% | — | 0.751 | — | -46.3% | — |
| best by CAGR: RSST 0 / GDE 100 / SPMO 0 / AVUV 0 | 14.69% | — | 0.674 | — | -52.7% | — |

<!-- t_search -->
| test | value | bar |
|---|---|---|
| PBO of the 1,771 cells (CSCV, 10 blocks) | 0.786 | >= 0.5 |
| deflated Sharpe of the best cell, p at n = 1814 | 0.351 | > 0.05 |
| re-optimised every year since 2004-12-31 (22 picks, 19 cells), CAGR after tax | 11.81% | below F5 fixed (14.17%) |
| spread of Sharpe over the cells (max - min) | 0.215 | — |

![The 1,771 cells of the simplex](assets/fig03-simplex-cells.png)

![Ten-year windows of F5 and CART-UPRO](assets/fig05-ten-year.png)

The whole simplex lives inside a Sharpe band of 0.215 (5th to 95th percentile 0.608 to 0.742), and every fixed mix of the legacy sits in the middle of it. The best Sharpe cell (0 RSST, 40 GDE, 55 SPMO, 5 AVUV) has no RSST at all, a hole the owner would not take, and its Sharpe is 0.035 above F5's; the best CAGR cell is 100% GDE, and that is the **2000-2012 gold bull market** doing the work (a real run of gold, carried by a GDE that is a simulation before 2022; nothing here says it repeats). The PBO of 0.786 says that the cell that wins the first half of the sample is below the median in the second one more often than not, and the best cell's deflated Sharpe at the family's n has p = 0.351.

The honest test is the one that does not look ahead: choose the best cell by Sharpe each December from at least 60 months of history, hold it the next year, after tax. It makes 11.81% (maximum drawdown -58.8%) against 14.17% for F5 held fixed over the same 22 years, and it ends below by 2.36 points. It changes cell almost every year (19 distinct cells in 22 picks, the picks of December 2004, 2005 and 2006 are 100% AVUV, held in 2005 to 2007). **A search over the weights is worth less than not searching**, which is H6.

![Walk-forward: the re-optimised path against fixed F5](assets/fig06-walk-forward.png)

## The weight search: RSST / GDE of CART-UPRO

With the 20% slice fixed, the RSST / GDE split moves from 0 / 80 to 80 / 0 in steps of 5 (17 cells), after tax, each cell against both 40 / 40 and 45 / 35 by a paired bootstrap that shares the index paths:

<!-- t_grid -->
| RSST / GDE | CAGR after tax | Sharpe | max drawdown | P over 40/40 (CAGR) | P over 40/40 (Sharpe) | P over 45/35 (CAGR) | P over 45/35 (Sharpe) |
|---|---|---|---|---|---|---|---|
| 0 / 80 | 14.97% | 0.694 | -44.3% | 0.793 | 0.643 | 0.793 | 0.666 |
| 5 / 75 | 14.81% | 0.695 | -43.8% | 0.793 | 0.664 | 0.794 | 0.685 |
| 10 / 70 | 14.66% | 0.695 | -43.3% | 0.794 | 0.684 | 0.795 | 0.706 |
| 15 / 65 | 14.51% | 0.694 | -42.8% | 0.795 | 0.704 | 0.796 | 0.726 |
| 20 / 60 | 14.35% | 0.692 | -42.4% | 0.795 | 0.724 | 0.796 | 0.742 |
| 25 / 55 | 14.19% | 0.688 | -42.0% | 0.796 | 0.742 | 0.795 | 0.754 |
| 30 / 50 | 14.03% | 0.684 | -41.5% | 0.795 | 0.753 | 0.795 | 0.769 |
| 35 / 45 | 13.87% | 0.678 | -41.0% | 0.795 | 0.769 | 0.796 | 0.786 |
| 40 / 40 | 13.71% | 0.671 | -40.6% | 0.000 | 0.000 | 0.797 | 0.802 |
| 45 / 35 | 13.56% | 0.664 | -40.5% | 0.203 | 0.198 | 0.000 | 0.000 |
| 50 / 30 | 13.40% | 0.655 | -40.6% | 0.203 | 0.185 | 0.203 | 0.169 |
| 55 / 25 | 13.24% | 0.645 | -41.1% | 0.203 | 0.169 | 0.203 | 0.148 |
| 60 / 20 | 13.07% | 0.634 | -41.7% | 0.203 | 0.149 | 0.201 | 0.142 |
| 65 / 15 | 12.91% | 0.622 | -42.3% | 0.200 | 0.142 | 0.199 | 0.134 |
| 70 / 10 | 12.74% | 0.610 | -42.9% | 0.199 | 0.134 | 0.197 | 0.125 |
| 75 / 5 | 12.56% | 0.597 | -43.5% | 0.194 | 0.125 | 0.192 | 0.117 |
| 80 / 0 | 12.38% | 0.583 | -44.2% | 0.188 | 0.116 | 0.185 | 0.102 |

![The CART-UPRO weight grid](assets/fig04-cart-grid.png)

The CAGR is monotone in the GDE weight (Spearman 1.0 for the CAGR, 0.99 for the Sharpe) from 12.38% to 14.97%, so the grid has no interior maximum to find: every step towards gold buys CAGR, and the Sharpe rises with it up to 5 / 75 (0.695) and flattens, while the drawdown is shallowest at 45 / 35 (-40.5%) and deepens to -44.3% at 0 / 80. **No cell beats 40 / 40 with P at or above 0.95**; the highest is 0.796 in CAGR (the 25 / 55 cell), and against 45 / 35 the highest is 0.802 in Sharpe (40 / 40 itself). 40 / 40 over 45 / 35 is P = 0.797 in CAGR on the base window (0.907 on the legacy's window, where the legacy has 0.924). The choice between 40 / 40 and 45 / 35 is a five-point-of-weight preference with 0.16 points of CAGR and 0.1 of drawdown between them, and the data do not separate any two cells of the grid.

## The slice as insurance

The legacy asked whether the slice is worth having against the same weights without it, and answered "it does not hold" (P 0.917 and 0.222 with 45 / 35 against 56.25 / 43.75). With this study's pair, 40 / 40 / 20 slice against 50 / 50:

<!-- t_slice -->
| measure | CART-UPRO | no slice | gap |
|---|---|---|---|
| CAGR after tax | 13.71% | 12.81% | +0.90 pp |
| maximum drawdown | -40.6% | -46.4% | +5.8 pp |
| P(CAGR higher) | 0.812 | — | bar < 0.95 |
| P(maximum drawdown at least 5 points shallower) | 0.198 | — | bar < 0.95 |

H8, as registered, passes: neither probability reaches 0.95. The point estimates read well (0.90 points of CAGR, 5.8 points of drawdown), but a bootstrap of the maximum drawdown of two curves of one path says the drawdown gain is not repeatable: the median cut is 1.26 points and a cut of 5 or more happens in 19.8% of the paths. **The same pair under the one bar of study portfolio/000 is "holds"** (P of a higher CAGR above 0.80 and a drawdown not deeper), so the bar's verdict and H8's are different questions: one asks whether the slice is at least not worse, the other whether it is better with 95% confidence. The registered text of H8 calls the slice "insurance"; the bar (both probabilities below 0.95) can only show that insurance is not established, not that it is absent, and the 5.8-point point estimate is why the slice stays in CART-UPRO.

## Robustness

<!-- t_robust -->
| scenario | F5 CAGR | CART CAGR | SPY CAGR | H1 P | H1 | H2 P | H2 | H3 P | H3 |
|---|---|---|---|---|---|---|---|---|---|
| base | 12.62% | 13.71% | 8.11% | 0.824 | holds | 1.000 | holds | 1.000 | holds |
| cost_2x | 12.62% | 13.66% | 8.11% | 0.814 | holds | 1.000 | holds | 1.000 | holds |
| cost_3x | 12.61% | 13.61% | 8.11% | 0.802 | holds | 1.000 | holds | 1.000 | holds |
| one_session_later | 12.71% | 13.31% | 8.11% | 0.698 | tie | 1.000 | holds | 0.998 | holds |
| f5_monthly | 12.32% | 13.71% | 8.11% | 0.882 | holds | 0.999 | holds | 1.000 | holds |
| rsst_minus_2 | 11.85% | 12.83% | 8.11% | 0.800 | holds | 0.996 | holds | 0.993 | holds |
| rsst_minus_4 | 11.08% | 11.96% | 8.11% | 0.774 | tie | 0.984 | holds | 0.975 | holds |

H2 and H3 survive every scenario (P 0.974 or more). **H1 does not**: it holds at 2x and 3x costs (P 0.814 and 0.802, 0.002 above the bar at 3x), at a monthly rebalance of F5 (0.882, where F5 gets worse at 12.32%) and at RSST minus 2 points (0.800, exactly on the bar), and it becomes a tie with trades one session later (P 0.698) and with RSST minus 4 points (0.774). A 0.80 bar sits on a point estimate of 0.824; the correct reading is "CART-UPRO is probably a little better than F5 and the sample cannot say it is".

## Hypotheses

<!-- t_hyp -->
| H | passes | measured |
|---|---|---|
| H1 | yes | verdict holds, registered holds, p 0.824, cagr_gap 0.011, mdd_gap 0.064 |
| H2 | yes | verdict holds, registered holds, p 1.000, cagr_gap 0.045, mdd_gap 0.082 |
| H3 | yes | verdict holds, registered holds, p 1.000, cagr_gap 0.056, mdd_gap 0.145 |
| H4 | yes | required_passed 4, all_passed 5 |
| H5 | yes | verdict C, registered C, secondary_base True, secondary_long False, gates_pass False |
| H6 | yes | pbo 0.786, dsr_p 0.351, reopt_cagr 0.118, f5_cagr 0.142, reopt_below_f5 True |
| H7 | yes | nothing_beats_the_references True, spearman_gde_cagr 1.000 |
| H8 | yes | p_cagr 0.812, p_mdd_cut 0.198 |

All eight pass as registered. That is a statement about reproducing the legacy, written down before the run: the hypotheses were registered from what the legacy found, so passing them says the rebuild agrees with it. The fragility of H1 (above) and the 12 parity cells outside their tolerance (below) are the parts of this study that are not "as expected".

## What changed vs the legacy

There is no post; the comparison is with the three legacy studies (`etf/f5-gates`, `etf/no-upro-fixed-mix`, `portfolio/cart-upro-weights`) on their own windows: `f5-gates` ends on 2026-10-26 and carries RSST minus 2 points a year, so the parity run reproduces that frame. 39 cells were compared with a tolerance fixed before the run; **27 are within it and 12 are outside**. Two corrections to the registered design, both found by the validator and both made in the run, not in `meta.yaml`: (1) `meta.yaml` rebuilt all the legacy cells at RSST minus 2 points, but `no-upro-fixed-mix` carries RSST with no discount (its own REPORT; the `f5-gates` decomposition reproduces its 12.33% as the "old" run), so its nine cells are rebuilt at 0 points; the registered scenario gave F5 12.27% against 12.33% and all nine within tolerance, which was two differences cancelling, not a parity. (2) `cart-upro-weights` runs to 2026-11-20 (its SPEC), not 2026-10-26, and between those dates GDE falls 19%, so its eight cells are rebuilt to 2026-11-20 (RSST minus 2 points, as its SPEC says); on that window all eight are within tolerance. The legacy numbers of `cart-upro-weights` are read from its key `base_historical_law_liq` (after its BRL tax, with the final liquidation), which `meta.yaml`'s comment calls "before the tax".

| | Legacy | Rebuilt here | Why |
|---|---|---|---|
| Currency and tax | BRL, with PTAX conversion and a final liquidation | USD, the 15% rule on the realised gain, final sale deferred | the database has no PTAX series and the study measures the portfolio, not the broker's conversion; the legacy's own decomposition puts the final liquidation at -0.52 points of F5's CAGR, the BRL tax at -0.07 and the simulation fees at -0.06 |
| SPMO | SPMOSIM | a proxy (SPY plus alpha plus beta times the momentum factor) | study return-stacking/002 builds it that way; the fit has R² 0.2435 |
| Slice of `cart-upro-weights` | the macro-filtered slice (its gross CAGR 18.7%) | the SMA200 slice with the ±2% band | the macro-filtered and the NDX-dip slices are not in the rebuild (studies trend-sleeve/004 and trend-sleeve/007 own them); the 45 / 35 / 20 of `f5-gates` is the SMA200 slice and reproduces, and so do the 45 / 35 and 40 / 40 of `cart-upro-weights` on its own window (the CAGR differs by 0.1 point), which says the slice difference is small in this sample |
| No-slice portfolio | 56.25 / 43.75 | 50 / 50 | the legacy's weights are 45 / 35 scaled to 100%; the question is 40 / 40 against its scaled twin, so the pair is 40 / 40 / 20 against 50 / 50 |
| Gates | on the daily excess of F5 over SPY after tax, DSR at n = 106,612 | on F5's own pre-tax curve, DSR at n = 1,814 (1,140,939 for the program) | a different series and a different n, the likeliest cause of 6 of 7 gates passing here against 3 in the legacy (not recomputed on the legacy's series); the verdict C here comes from the DSR and the secondary criterion |
| PBO | 0.752 on six portfolios | 0.113 on the parity window and 0.159 on the base, over eight | the legacy's six include its "current" portfolio, 30 RSST / 15 RSIT / 35 GDE / 20 slice (RSIT, ex-US stock plus trend, is not rebuilt), where this study has CART and the no-slice mix instead; cause not isolated, and a PBO that swings from 0.11 to 0.75 on the membership of a handful of related portfolios is a diagnostic either way |
| Windows | three, down to 1972-03-20 | two (1987-12-31 on, 1999-12-31 on) | no managed-futures series before 1987-12-31 in the database |

The 12 cells outside the tolerance, by cause:

- **F5 CAGR 12.27% against 10.92%, F5 Sharpe 0.68 against 0.61, SPY CAGR 8.33% against 7.64%, F5 and SPY in 1988-1999 (19.94% against 18.02%, 18.98% against 17.06%), the excess in 2000+ (3.64% against 3.05%)**: the rebuilt portfolios are above the legacy's in return, on the same data window. The legacy's own decomposition gives 0.65 points of the 1.35 gap in F5 (the liquidation, BRL and fee steps the rebuild does not carry); the other 0.70 points, and the same gap on SPY (0.69 points, from a buy and hold the legacy also taxes on liquidation), are **not isolated**; the `no-upro-fixed-mix` cells at 0 points (below) show the same 0.5 to 0.75 points above the legacy before any of those three steps. The 1988-1999 cells differ by the same 1.9 points for F5 and for SPY, which points at a common cause (the final liquidation of a twelve-year gain is the first candidate) and not at the portfolio.
- **The `no-upro-fixed-mix` CAGRs at 0 points for F5 (13.04% against 12.33%) and F1 (13.42% against 12.68%)**: 0.7 points above the legacy, in the same direction as the `f5-gates` cells; their Sharpe and drawdown are within tolerance. Candidates are the SPMO proxy and the AVUV stand-in against the legacy's simulations (both are legs of F5 and F1); **not isolated**.
- **The "current" CAGR of `no-upro-fixed-mix` (14.11% against 13.58%)**: not a parity, the legacy's "current" is 30 RSST / 15 RSIT / 35 GDE / 20 slice and this study has no RSIT; the Sharpe and drawdown cells of the same row are within tolerance and are not parities either.
- **The no-slice CAGR of `f5-gates` (12.19% against 11.35%)**: the legacy's no-slice portfolio is 56.25 / 43.75, this one 50 / 50, so the two are different portfolios and the cell is not a parity; the drawdown is within tolerance.
- **PBO 0.113 against 0.752 and gates passed 6 against 3 (of 7)**: the candidate sets differ (above), and the gates are run on a different series and at a different n (first row of the table); the PBO difference is **not isolated**. The base window's 4 of 5 required gates is the number this study reports. Of the 12 cells outside, two compare different portfolios (the no-slice mix and "current") and are not parities.

On the cells within tolerance (27), including the secondary criterion in 1988 (+0.81% against +0.82%), 45 / 35 / 20 against the `f5-gates` number, the eight cells of `cart-upro-weights` on its window (45 / 35 at 12.25% against 12.12%, 40 / 40 at 12.51% against 12.37%, P of 40 / 40 over 45 / 35 at 0.907 and 0.911 against 0.924 and 0.927), the P of the slice (0.883 against 0.917, 0.234 against 0.222) the rebuild gives the same answer as the legacy. The full table is `results/parity.csv`; the 39 cells are:

<!-- t_parity -->
| step | cell | legacy | rebuilt | tolerance | within |
|---|---|---|---|---|---|
| f5-gates 2000+ | F5: CAGR | 0.1092 | 0.1227 | 0.0050 | no |
| f5-gates 2000+ | F5: max drawdown | -0.4774 | -0.4731 | 0.0200 | yes |
| f5-gates 2000+ | F5: Sharpe | 0.6050 | 0.6795 | 0.0500 | no |
| f5-gates 2000+ | SPY: CAGR | 0.0764 | 0.0833 | 0.0050 | no |
| f5-gates 2000+ | SPY: max drawdown | -0.5520 | -0.5514 | 0.0200 | yes |
| f5-gates 2000+ | SPY: Sharpe | 0.4430 | 0.4780 | 0.0500 | yes |
| f5-gates 1988-99 | F5: CAGR | 0.1802 | 0.1994 | 0.0050 | no |
| f5-gates 1988-99 | F5: max drawdown | -0.1812 | -0.1685 | 0.0200 | yes |
| f5-gates 1988-99 | SPY: CAGR | 0.1706 | 0.1898 | 0.0050 | no |
| f5-gates 1988-99 | SPY: max drawdown | -0.1920 | -0.1918 | 0.0200 | yes |
| f5-gates secondary 2000 | excess over SPY | 0.0305 | 0.0364 | 0.0050 | no |
| f5-gates secondary 2000 | lower bound of the 90% interval | 0.0089 | 0.0135 | 0.0100 | yes |
| f5-gates secondary 1988 | excess over SPY | 0.0082 | 0.0081 | 0.0050 | yes |
| f5-gates secondary 1988 | lower bound of the 90% interval | -0.0177 | -0.0203 | 0.0100 | yes |
| f5-gates gates | PBO | 0.7516 | 0.1132 | 0.1500 | no |
| f5-gates gates | gates passed (of 7) | 3.0000 | 6.0000 | 1.0000 | no |
| f5-gates slice | 45/35/20: CAGR | 0.1272 | 0.1311 | 0.0050 | yes |
| f5-gates slice | 45/35/20: max drawdown | -0.4074 | -0.4117 | 0.0200 | yes |
| f5-gates slice | no slice (legacy 56.25/43.75, here 50/50): CAGR | 0.1135 | 0.1219 | 0.0050 | no |
| f5-gates slice | no slice (legacy 56.25/43.75, here 50/50): max drawdown | -0.4602 | -0.4670 | 0.0200 | yes |
| f5-gates slice | P(slice CAGR higher) (legacy 45/35 against 56.25/43.75, here 40/40 against 50/50) | 0.9174 | 0.8830 | 0.1000 | yes |
| f5-gates slice | P(drawdown at least 5 points shallower) (same pairs) | 0.2222 | 0.2335 | 0.1000 | yes |
| no-upro-fixed-mix B | F5: CAGR | 0.1233 | 0.1304 | 0.0050 | no |
| no-upro-fixed-mix B | F5: max drawdown | -0.4740 | -0.4698 | 0.0200 | yes |
| no-upro-fixed-mix B | F5: Sharpe | 0.6890 | 0.7219 | 0.0500 | yes |
| no-upro-fixed-mix B | F1: CAGR | 0.1268 | 0.1342 | 0.0050 | no |
| no-upro-fixed-mix B | F1: max drawdown | -0.4623 | -0.4547 | 0.0200 | yes |
| no-upro-fixed-mix B | F1: Sharpe | 0.6950 | 0.7275 | 0.0500 | yes |
| no-upro-fixed-mix B | current (45/35/20 here): CAGR | 0.1358 | 0.1411 | 0.0050 | no |
| no-upro-fixed-mix B | current (45/35/20 here): max drawdown | -0.4138 | -0.4047 | 0.0200 | yes |
| no-upro-fixed-mix B | current (45/35/20 here): Sharpe | 0.6830 | 0.6923 | 0.0500 | yes |
| cart-upro-weights | R45G35 (45/35): CAGR | 0.1212 | 0.1225 | 0.0050 | yes |
| cart-upro-weights | R45G35 (45/35): Sharpe | 0.5980 | 0.5984 | 0.0500 | yes |
| cart-upro-weights | R45G35 (45/35): max drawdown | -0.4070 | -0.4117 | 0.0200 | yes |
| cart-upro-weights | R40G40 (40/40): CAGR | 0.1237 | 0.1251 | 0.0050 | yes |
| cart-upro-weights | R40G40 (40/40): Sharpe | 0.6100 | 0.6108 | 0.0500 | yes |
| cart-upro-weights | R40G40 (40/40): max drawdown | -0.4070 | -0.4108 | 0.0200 | yes |
| cart-upro-weights | P(40/40 over 45/35) in CAGR | 0.9240 | 0.9070 | 0.1000 | yes |
| cart-upro-weights | P(40/40 over 45/35) in Sharpe | 0.9270 | 0.9105 | 0.1000 | yes |

**Reused from other studies** (read from their `summary.json` by key, never recomputed):

<!-- t_cited -->
| study | key | value | source |
|---|---|---|---|
| d010 | spmo_proxy_r2 | 0.2435 | studies/return-stacking/002-factor-etfs-momentum-and-quality/results/summary.json#proxy_check.SPMO.r2 |
| d010 | spmo_proxy_alpha_per_year | 0.0318 | studies/return-stacking/002-factor-etfs-momentum-and-quality/results/summary.json#proxy_check.SPMO.alpha_per_year |
| d010 | spmo_cagr_real | 0.1922 | studies/return-stacking/002-factor-etfs-momentum-and-quality/results/summary.json#proxy_check.SPMO.cagr_real |
| d010 | spmo_cagr_proxy_alpha | 0.1966 | studies/return-stacking/002-factor-etfs-momentum-and-quality/results/summary.json#proxy_check.SPMO.cagr_proxy_alpha |
| d010 | spmo_cagr_proxy_base | 0.1578 | studies/return-stacking/002-factor-etfs-momentum-and-quality/results/summary.json#proxy_check.SPMO.cagr_proxy_base |
| d011 | b4_scv10_diff | 0.0016 | studies/static-leverage/005-satellites-btc-scv-momentum/results/summary.json#bootstrap.no_btc.B4_SCV10>B4.diff |
| d011 | b4_scv10_p | 0.6770 | studies/static-leverage/005-satellites-btc-scv-momentum/results/summary.json#bootstrap.no_btc.B4_SCV10>B4.p_better |
| d011 | b4_mom10_diff | -0.0005 | studies/static-leverage/005-satellites-btc-scv-momentum/results/summary.json#bootstrap.no_btc.B4_MOM10>B4.diff |
| d011 | b4_mom10_p | 0.4340 | studies/static-leverage/005-satellites-btc-scv-momentum/results/summary.json#bootstrap.no_btc.B4_MOM10>B4.p_better |
| d011 | f5_no_btc_cagr | 0.1275 | studies/static-leverage/005-satellites-btc-scv-momentum/results/summary.json#no_btc.headline.F5.cagr |
| d011 | f5_no_btc_mdd | -0.4692 | studies/static-leverage/005-satellites-btc-scv-momentum/results/summary.json#no_btc.headline.F5.max_drawdown |
| d011 | b4_no_btc_cagr | 0.1114 | studies/static-leverage/005-satellites-btc-scv-momentum/results/summary.json#no_btc.headline.B4.cagr |
| d011 | avuv_stand_in_gap | -0.0304 | studies/static-leverage/005-satellites-btc-scv-momentum/results/summary.json#proxy_check.stand_in_vs_real.AVUV.gap |
| d015 | r40_ief_cagr | 0.1371 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.R40_IEF.headline_net.cagr |
| d015 | r40_ief_mdd | -0.4059 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.R40_IEF.headline_net.max_drawdown |
| d015 | final_cagr | 0.1356 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.cagr |
| d015 | spy_cagr | 0.0811 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.cagr |
| d015 | spy_mdd | -0.5514 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.max_drawdown |

Studies return-stacking/002 and static-leverage/005 carry what bears on F5's two equity legs: SPMO's proxy is fitted to the fund's daily active return against the momentum factor with R² 0.24 (the monthly correlation of proxy and fund is 0.92), and the proxy with the fitted alpha makes 19.66% against 19.22% for the real fund (without alpha 15.78%), so the alpha is doing the work in F5's SPMO leg before 2015; the small-cap value and momentum satellites on study static-leverage/005's B4 mix (25 NTSX / 25 GDE / 25 RSST / 25 ZROZ, not F5) are ties at P = 0.677 and 0.434 (+0.16 and -0.05 points), the nearest tested evidence on those two legs and not a test of F5's; and the AVUV stand-in is 3.04 points a year below the real fund, so F5's AVUV leg before 2019 is probably understated, not flattered (the gap is measured over 2019-2026 and assumed to hold earlier). Study static-leverage/005's F5 without the Bitcoin satellite, on its own frame, is 12.75% and -46.9%, close to this study's 12.62% and -47.0%.

**Integrity** checks against study portfolio/000 and the frame, all at the digit:

<!-- t_integrity -->
| identity | this study | study portfolio/000 | abs diff |
|---|---|---|---|
| CART_cagr | 0.137144 | 0.137144 | 0.00e+00 |
| CART_mdd | -0.405929 | -0.405929 | 0.00e+00 |
| CART45_cagr | 0.135557 | 0.135557 | 0.00e+00 |
| SPY_cagr | 0.081060 | 0.081060 | 0.00e+00 |
| long frame = base frame from 1999-12-31 (max abs diff of the levels) | — | — | 7.11e-15 |

## Conclusion / what I'd run

CART-UPRO over F5 is the better portfolio in this sample: +1.10 points of CAGR after tax (P = 0.824), 6.4 points of drawdown, and the same ordering against SPY. It is a modest edge on one path, it turns into a tie with a session of delay or with RSST discounted by 4 points, and **the owner's choice does not depend on it**: F5 beats SPY by 4.5 points a year with 8.2 points less drawdown, and it is what an account without UPRO can run. F5 is not backed by the gates (4 of 5 required, a deflated Sharpe at p = 0.40) nor by the 1988-1999 window (the lower bound is below zero), so the verdict is C as before: an edge that is positive where it was chosen and not shown elsewhere. One cost sits outside every number above: GDE's distributions pay 30% withholding to a non-resident of the US, which the engine does not model. The legacy puts the drag at 1.70 points a year on F5 (a ceiling, from a 12-month yield of 16.66%), and CART-UPRO holds 10 points more GDE than F5, which at that yield is about 0.5 points a year (0.10 x 16.66% x 30%, a back-of-the-envelope from the legacy's figures) against CART-UPRO: **about half of H1's 1.10-point edge**.

What I would not do is search the weights. Nothing in the simplex and nothing in the CART grid is distinguishable from the fixed mixes, a yearly re-optimisation does 2.4 points worse than not searching, and the cells that "win" lean on the simulated gold of the 2000s. **I would keep 40 / 40 / 20, or 35 / 30 / 20 / 15 without UPRO, as they are, and not tune them.** If a drawdown of 40 to 47 points is too deep, F4 with SPMO held as IEF when the signal is off (12.55%, -36.5%, Sharpe 0.75) is the protective variant in the study, and it is one cell of a family counted at 1,814, not a recommendation. Contributions as the rebalancing (the owner's 08/11 rule, the slice moving as a block on a switch) is not what the backtest does and its tax effect is not tested here.

**Fund due diligence (Rule 6).** The funds this study recommends or keeps (F5 and CART-UPRO), read on 2026-12-09, each figure with its date. The net-assets figures are the newest found: RSST and GDE come from the legacy's due diligence of 2026-11-12 and 2026-11-13 (`f5-gates` REPORT, not re-read on 2026-12-09; both are now older than a month, as is UPRO's), and my own search on 2026-12-09 found only older ones for them. **SPMO and AVUV were read again on 2026-12-14** on the issuers' pages, the SEC filings and Yahoo Finance: no change in expense ratio, index or status since the previous reading, and nothing changes for the portfolio (one item: SPMO's portfolio manager Tony Seisser left on 2026-07-01, a team change that is not a change of index). SPY is only the signal and is not held.

| Fund | Role | Expense ratio | Net assets | Inception | Source | What to watch |
|---|---|---:|---:|---|---|---|
| RSST | 35% of F5 and 40% of CART-UPRO: stock plus trend | 0.99% | US$572.9M on 2026-11-12 (Yahoo Finance, from the legacy's due diligence); my search found US$528.93M as of 2026-09-09 (older than a month) | 2023-09-05 | [Yahoo Finance quote](https://finance.yahoo.com/quote/RSST/), read 2026-11-12 and 2026-12-09 | young fund; the listings found disagree on its size (US$292M to US$634M, undated); trend futures drag in equity rallies; a change of manager or mandate breaks the thesis; the one fund in the study whose simulation is discounted in the robustness table (2 and 4 points a year) |
| GDE | 30% of F5 and 40% of CART-UPRO: stock plus gold | 0.20% | US$383.7M on 2026-11-13 (StockAnalysis, from the legacy's due diligence; US$494M on 2026-06-26, so assets fell 22% in under five months) | 2022-03-17 | [WisdomTree GDE page](https://www.wisdomtree.com/investments/etfs/capital-efficient/gde), read 2026-12-09 | real drawdowns of -30.8% (2022) and -25.5% (2026, to 2026-11-27) on monthly closes (-34.6% on daily closes on 2026-11-20, computed from the store); a distribution of US$8.58 on 2026-10-27 (about 17% of the price), ordinary income, subject to 30% withholding for a non-resident; the simulation the search favours (the 100% GDE cell); gold futures add leverage |
| SPMO | 20% of F5: momentum | 0.13% net | US$19.85B (Yahoo Finance, read 2026-12-14; as-of date not printed; US$21.4B in the legacy's due diligence of 2026-11-12, so the figure fell 7%) | 2015-10-09 | [Yahoo Finance quote](https://finance.yahoo.com/quote/SPMO/), read 2026-12-14; the [Invesco page](https://www.invesco.com/us/en/financial-products/etfs/invesco-sp-500-momentum-etf.html) loads its figures by script and showed none, so the expense ratio is the aggregator's; [SEC 497K of 2026-06-10](https://www.sec.gov/Archives/edgar/data/1378872/000119312526265086/d21745d497k.htm), read 2026-12-14 | no change in expense ratio, index (S&P 500 Momentum Index, reconstituted twice a year) or status since the previous reading, and no merger, liquidation or fee notice found in the filings or a web search of 2026-12-14; the one 2026 supplement removes a portfolio manager (effective 2026-07-01); the holdings count (97 on 2026-07-17, older than a month) was not found again, so the fund can turn over a large part of itself between two rebalances; the pre-2015 series here is a proxy with a fitted alpha |
| AVUV | 15% of F5: small-cap value | 0.25% net (gross 0.25%, as of 2026-01-01) | US$32.06B (Yahoo Finance, read 2026-12-14; as-of date not printed; US$31.83B on StockAnalysis the same day; US$32.5B in the legacy's due diligence of 2026-11-12); the issuer's page does not show net assets | 2019-09-24 | [Avantis AVUV page](https://www.avantisinvestors.com/avantis-investments/avantis-us-small-cap-value-etf/), read 2026-12-14 (expense ratio, management style); [SEC 497 of 2026-05-04](https://www.sec.gov/Archives/edgar/data/1710607/000171060726000080/acetft485b-avantisetfs.htm) (inception, prospectus dates 2026-01-01 and 2026-05-05); [Yahoo Finance quote](https://finance.yahoo.com/quote/AVUV/) | no change in expense ratio, management (actively managed, no index; the Russell 2000 Value Index is only the page's comparison) or status since the previous reading, and no merger, closure or strategy notice found in the filings or a web search of 2026-12-14; the stand-in used before 2019 is 3.04 points a year below the real fund over 2019-2026 (assumed, not measured, to hold earlier); the real fund's own history is seven years |
| UPRO | the "on" asset of the slice in CART-UPRO | 0.89% | US$5.45B on 2026-09-18 (older than a month) | 2009-06-25 | [Yahoo Finance quote](https://finance.yahoo.com/quote/UPRO/), read 2026-12-09 | 3x the daily S&P 500 return: other holding periods differ materially; the study deducts 0.91% a year before launch; a search on 2026-12-09 found no closure or merger notice, and a ProShares release of May 2026 on share splits of 17 ETFs was too truncated to confirm whether UPRO is on its list (check the issuer's page) |
| IEF | the "off" asset of the slice | 0.15% | about US$44.1B on 2026-11-11 | 2002-07-22 | [iShares IEF page](https://www.ishares.com/us/products/239456/ishares-7-10-year-treasury-bond-etf), read 2026-12-09 | effective duration 6.93 years on 2026-12-01: in 2022 the IEF exit lost more than T-bills would have; a search on 2026-12-09 found no notice of an index, manager or fee change |

## Caveats

- **In-sample, and the required gates fail.** The deflated Sharpe (p = 0.402 at n = 1,814) and the three-month stress (-12.6%) fail; every number from 2000 to 2026 was seen before the portfolios were chosen (the legacy chose F5 in November 2026 on this data), so the deflated Sharpe is a floor.
- **No post, and the 1972-1987 window is not rebuilt.** The legacy's third window used a managed-futures proxy that the database does not carry; verdict C is asked of two windows, not three.
- **The money is BRL, the study is USD.** The PTAX conversion and the broker's tax cycle are not modelled; the legacy's decomposition puts the final liquidation at about half a point of CAGR, the BRL tax at 0.07 and the simulation fees at 0.06. The 30% US withholding on GDE's distributions is not modelled either: the legacy quotes -1.70 points a year on F5 and -1.40 on its excess over SPY (a ceiling, 12-month yield of 16.66%), treats it as the expected case for 2026, and the weight is 30% in F5 and 40% in CART-UPRO, which takes about half of H1's edge (see the Conclusion).
- **Proxies**: SPMO before 2015 follows study return-stacking/002's fit (R² 0.24, alpha 3.1% a year, a large share of the leg's return); AVUV before 2019 is a stand-in 3.04 points a year below the real fund; RSST and GDE are simulated before 2023 and 2022. JPFP is the same series as RSST here (it launched on 2026-05-27; the first session in the store is 2026-05-28) and is not held in either portfolio.
- **The gold premise is outside the test.** The legacy flags that the grid only resamples the history, in which gold is at the 98th percentile of its real price since 1975, and that its ex-ante central case has gold 1.7 points a year below cash; the monotone CAGR in the GDE weight is that history, not a forecast, and the choice of the GDE weight stays the owner's.
- **The macro-filtered and NDX-dip slices are not rebuilt** (studies trend-sleeve/004 and trend-sleeve/007), so ten legacy cells of `cart-upro-weights` have no counterpart and the legacy slice comparison is read through the SMA200 slice only.
- **The 100% GDE cell is the 2000-2012 gold run**, and the best Sharpe cell of the simplex has no RSST; neither is a candidate.
- **The PBO of eight portfolios is a diagnostic**, not a gate that clears anything: they are close relatives.
- **H1 is fragile.** A tie with trades one session later (P = 0.698) and with RSST discounted by 4 points (P = 0.774); the five scenarios that hold it do so by 0.00 to 0.08 over the bar.
- **A new trial family was opened** (`stack-weight-search`, n = 1,814) instead of adding this study's 1,790 trials to `stack-final-portfolio`: study portfolio/000's ledger test pins that family's sum at 116. The DSR here counts 1,814, the honest n for the weight search; with the final portfolio's family added the n would be larger.
- **The re-optimisation** starts after 60 months and is one rule (best Sharpe, held a year); another rule could do better or worse, and only this one is counted.

## Reproduce

```
uv run python studies/portfolio/001-f5-and-cart-upro/src/run.py    # under a minute, writes results/ and assets/
uv run pytest studies/portfolio/001-f5-and-cart-upro/tests
```

The run reads only the market store (`oq_data.store`) and the registered `meta.yaml`; it loads studies return-stacking/004 and portfolio/000's code from their files (never edited) and reads the numbers of studies return-stacking/002, static-leverage/005 and portfolio/000 from their `summary.json`.

## References

- Hoffstein, Faber and Braun, *Return Stacking*.
- Bailey and Lopez de Prado, the probability of backtest overfitting and the deflated Sharpe ratio.
- Politis and Romano, the stationary bootstrap.
- Studies return-stacking/002, static-leverage/005, return-stacking/004 and portfolio/000 of this repository; the legacy studies `etf/f5-gates`, `etf/no-upro-fixed-mix` and `portfolio/cart-upro-weights`.

<!-- validation: Opus validator, 2 rounds, both keep-draft. Round 1 (fixed in c8394a9): parity of no-upro-fixed-mix at the wrong RSST scenario, the 1972-87 reasoning, the gates' different series and n, a non-required gate presented as required, a wrong bar in the TL;DR, due-diligence figures, an unsupported causal claim, the withholding caveat. Round 2 (fixed after it, not re-validated): the cart-upro-weights cells rebuilt on the wrong window (now to 2026-11-20, all eight within tolerance), the "current" portfolio of no-upro-fixed-mix carrying RSIT (not a parity), the study static-leverage/005 base (B4), the gold-artifact wording, and nits. The two deviations of the run from the registered parity scenario are declared in "What changed". Publication waits for a third look at those round-2 fixes; the numbers reproduce byte for byte. -->
