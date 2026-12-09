---
title: "The 20% slice under verification: SMA200 ±2% on SPY into UPRO or IEF, 2000-2026. The signal is clean, the return comes from the long episodes, and the slice passes four of the five required gates alone against zero in 2000-2026"
slug: trend-sleeve/001-sleeve-verification
date: 2026-12-09
status: draft
language: en
series: trend-sleeve
asset_class: [us-equity, letf, treasuries, gold, managed-futures]
topics: [sleeve, integrity, attribution, gates, overfitting, tax]
related: [return-stacking/004-return-stacking-part2, trend-sleeve/000-sma200-band-overfit, portfolio/000-return-stacking-final-portfolio, portfolio/001-f5-and-cart-upro]
---

# The 20% slice under verification: SMA200 ±2% on SPY into UPRO or IEF, 2000-2026. The signal is clean, the return comes from the long episodes, and the slice passes four of the five required gates alone against zero in 2000-2026

**TL;DR**

- **The signal and the execution are clean; three of the registered bars fail (H2, H3, H7), none of them on a point that breaks the slice; a fourth registered identity, the 1962 slice against study return-stacking/004, misses its tolerance by 1.1e-4.** The band equals an independent loop on all 35,489 sessions since 1885 (0 days of difference) and the state does not change when the panel is cut at 20 random dates (20 of 20); the new asset is held from s+2 at the registered lag, with a residual of 1.1e-16, and the tax is 15% of the gain to 5.4e-13. Three bars fail: the cost on a switch day matches c x (sold + bought) only to 9.2e-8 (the bar was 1e-9; cause not isolated), the IEF simulation was expected to fail the correlation test over the whole period and does not (it is already the real fund after launch: correlation 1.000000 from 2002-07-29), and the slice is not left unprotected in every fast fall as registered (Covid: +41.7 points over UPRO held, bar below 30).
- **The return of the slice (15.00% a year after tax, maximum drawdown -58.5%, 1999-12-31 to 2026-11-27, against 8.11% and -55.1% for SPY) comes from the long episodes.** In gross log-return a year, the 14 long episodes add 18.2 points, the 7 whipsaws subtract 4.2, the time in IEF adds 1.9 and the tax takes 1.9; the slice is on UPRO 74.7% of the days. In the 26 drawdowns of 20% or more since 1988, 15 (58%) see no change of state between peak and trough: the slice is not a drawdown insurance in the fast falls it does not see.
- **Alone, against zero, it passes 4 of the 5 required gates; only the deflated Sharpe fails, and it fails at the family's n (1,068,415, p = 0.949, the registered reading; p = 0.010 at n = 3 and 0.128 at n = 30, for information; with gold or with T-bills as the exit it is also 4 of 5, the DSR the one that fails).** Against SPY it passes 3 of 5 for each of the three exits, and over the longer rulers (1987-2026 and 1968-2026) the PBO fails too. Inside study portfolio/000's final portfolio the slice adds 0.93 points of CAGR a year (13.56% against 12.63%) and cuts the maximum drawdown by 5.2 points (-45.7% to -40.5%), but P(CAGR higher) is 0.822 and the difference passes 2 of 5 gates: the slice is not shown to be worth its place beyond doubt.
- **A gold and managed-futures slice beside it lifts the Sharpe beyond de-leveraging and, in an exploratory comparison, beyond the slice alone, at a cost in CAGR.** The 50 / 50 slice at 80 / 70 / 60 / 50% has P over T-bills at the same weight of 0.999 / 0.998 / 0.998 / 0.997 (1.000 in the first run, whose control held idle cash; see Caveats) and P over the TAT alone of 0.991 / 0.990 / 0.988 / 0.986 (Sharpe 0.575 to 0.660 against 0.538, CAGR 0.6 to 2.2 points lower, maximum drawdown 9.8 to 26.9 points shallower); with the inverse-volatility weight it does not reach 0.95 (0.851). Two cautions: the registered bar is against T-bills (the comparison with the TAT is not registered, and the legacy's same P was lower, 0.956 to 0.972), and the 50 / 50 sub-slice held alone has a higher Sharpe (0.632) than the TAT (0.538), with the combinations at only 0.40 to 0.56 over it. The final portfolio is not beaten by the 14 variants study portfolio/000 built (SPA p = 0.111; Reality Check p = 0.552), a result that rests on 323 months and on variants that differ by tenths of a point.
- **Nine of the twelve registered hypotheses came out as registered and three failed (H2, H3, H7); the parity with the legacy is 71 cells of 74 within the tolerance fixed before the run.** Everything is in-sample, on simulated series before 1993 (SPY), 2009 (UPRO) and 2002 (IEF), after a 15% USD tax; passing four required gates says the rule is not an accident of the code, not that it will work.

## Why

The slice (20% of study portfolio/000's final portfolio: UPRO while SPY closes above 1.02 times its 200-day average, IEF below 0.98 times, held in between) was chosen on 2000-2026 in studies return-stacking/004 to portfolio/000, and the legacy verified it in four pieces of work: `etf/sleeve-final-verification` (part A: implementation and look-ahead), `etf/tat-anatomy` (where the return comes from), `etf/rotation-absolute-gates` (the seven gates alone) and part B of `etf/tat-sma200-diversifier` (gold and managed futures in parallel). This study rebuilds the four on the market store, after the 15% tax and 5 bps a side, with the trial family counted, and adds what the legacy did not have: the slice's contribution inside study portfolio/000's final portfolio and a light SPA over the variants study portfolio/000 built. There is no post.

Twelve hypotheses (H1 to H12), their bars, the 30 configurations and the family were registered in `meta.yaml` and committed before the first run (the pre-registration commit, then the rules and their tests, then the run). The bars come from the legacy's numbers, so they test the rebuild; three of them fail and are reported as failures, not adjusted.

## Data & method

- **Data**: the market store (`oq_data.store`) through the frames of studies return-stacking/004 and portfolio/000, loaded from their files and never edited; base window 1999-12-31 to 2026-11-27 (ruler S2, 6,768 sessions), a long window from 1987-12-31 (S1, 9,801 sessions) and the band check runs over SPYSIM from 1885. The slice alone runs from 1999-12-31 (S2), 1987-12-31 (S1) and 1968-04-01 (L). SPY is SPYSIM (real SPY from 1993-02), UPRO is UPROSIM less 0.91% a year before 2009-06, IEF is IEFSIM less 0.15% before launch. SPMO before 2015 is the proxy of study return-stacking/002 (R² 0.2435, alpha 3.1% a year) inside the final portfolio.
- **The slice**: a signal at the close of t, the switch at the close of t+1 (`lag=1`), so the new asset earns from t+2; 5 bps a side; the Brazilian rule of 15% on the net gain realised in each calendar year (USD, final sale deferred); SPY and UPRO held are buy and hold with no tax. The slice alone at 100% in UPRO / IEF is the series of the legacy's absolute gates; with gold or T-bills as the exit, the other two. T-bills are CASHX (the series of study return-stacking/004's `long_frame`) held as an asset, so the exit earns its daily return; the simulator's own `CASH` column is uninvested money with no interest and is not used for it.
- **Integrity** (H1 to H4): an independent loop of the band against `oq_tools.signals.trend.ma_signal`; 20 cuts of the panel at random dates (seed 0); the alignment at lags 0, 1 and 2 on the first signal change after 1999-12-31 (2000-10-06, to IEF); the cost on every full-switch day against c x (sold + bought), i.e. 2c - 2c² of the NAV; the tax of a two-year synthetic case; the correlation and the annualised difference of the simulated against the real series; the signal on the price without dividends against the total return.
- **Anatomy** (H5 to H7): the log-return a year split into the long on episodes, the whipsaws (an on episode of fewer than 63 sessions that loses), the time in IEF and the tax; the drawdowns of 20% or more since 1988; eleven crisis windows.
- **The gates** are the seven of `oq_tools.validation` on the curve before tax with 5 bps (five required: PBO, DSR, walk-forward, bootstrap, cost stress; the 12-month block and the 3-month forward stress are reported). The slice alone is run against zero and against SPY (the difference in daily log-returns), three exits as the PBO's configurations; the final portfolio is run on its own curve, against SPY, and on the difference from the same legs without the slice. The DSR counts the family's n (1,068,415) and, as extra information, n = 3 and n = 30.
- **Diversifiers** (H11): a slice in managed futures (D1), gold (D2), gold with trend (D3) or 50 / 50 managed futures and gold (D4) beside the slice at 80 / 70 / 60 / 50% or an inverse-volatility weight over 756 sessions (IV36), against T-bills (CASHX held as an asset, D0) at the same weight and against the slice alone (a paired stationary bootstrap of the monthly excess returns, 5,000 resamples, mean block 12 months, seed 0).
- **SPA** (H12): Hansen's SPA and the Reality Check over the monthly returns after tax of the 14 variants of the final portfolio that study portfolio/000 built, relative to the final portfolio itself (5,000 resamples, mean block 12 months, seed 0).
- **Trials**: 30 configurations (5 named, 25 of part B of the diversifier) in the family `leveraged-sleeve-signal` (which already held the trials of studies return-stacking/004 and trend-sleeve/000 and the legacy's), plus 69 legacy trials this study does not rebuild (the 44 challengers of the battery and the 25 portfolios of part C), so n = 1,068,415 with the ledger's rows. The power of the bars is not tabulated at this n (the table stops below it).

## Integrity: the signal, the dates, the cost and the series

<!-- t_integrity -->
| check | result | legacy |
|---|---|---|
| band against the independent loop | 0 days of difference in 35,489 sessions since 1885-03-20 | 0 of 35,468 |
| look-ahead cuts | 20 of 20 | 20 of 20 |
| alignment at lag0, first signal change after 1999-12-31 (2000-10-06, to IEF) | new asset from s+1, residual 1.1e-16 | s+1, s+2, s+3 |
| alignment at lag1, first signal change after 1999-12-31 (2000-10-06, to IEF) | new asset from s+2, residual 1.1e-16 | s+1, s+2, s+3 |
| alignment at lag2, first signal change after 1999-12-31 (2000-10-06, to IEF) | new asset from s+3, residual 1.1e-16 | s+1, s+2, s+3 |
| cost on a full-switch day (all switch days) | largest gap to c x (sold + bought) 9.2e-08 over 41 switches | — |
| tax in the synthetic case | paid 208.1316, 15% of the gain 208.1316, gap 5.4e-13 | — |

H1 passes, H2 fails. The signal is causal and the dates are what the model says: the lag, the tax and the 20 cuts pass to the digit. **H2 fails on one clause**: the cost identity was registered to 1e-9 and the largest gap over the 41 switch days is 9.2e-8. The gap is 9.2e-8 of the NAV (about a thousandth of a basis point), measured on the 41 real switch days; its cause is not isolated (the lag and the tax identities pass to the digit); the bar as registered was not met and is not moved. Each extra multiple of the base cost takes 0.17 points off the slice's CAGR (below).

<!-- t_data -->
| series | from | sessions | daily correlation | annualised difference (sim - real) | passes |
|---|---|---:|---|---|---|
| SPY | 1993-02-01 | 8515 | 1.000000 | +0.104 pp | pass |
| UPRO | 2009-06-26 | 4383 | 1.000000 | +0.001 pp | pass |
| IEF | 2002-07-29 | 6124 | 1.000000 | -0.000 pp | pass |
| IEF_2004 | 2004-01-05 | 5762 | 1.000000 | -0.000 pp | pass |

**H3 fails**: the registered expectation was that the IEF simulation fails the correlation test over the whole period (the legacy: 0.9985) and passes from 2004. In the store the IEF series after its launch is already the real fund (IEFSIM is spliced onto the real series), so the comparison is the fund against itself; the legacy's own comparison is not rebuilt. SPY and UPRO pass as registered; note that the simulated SPY after 1993 is the real SPY plus a small drift, and the IEF is the fund itself, so only UPRO is a real test of a simulation here; the clause that fails is about a defect the store does not have.

### The signal on the price without dividends

<!-- t_price -->
| measure | value |
|---|---|
| days in the same state | 97.0% |
| switches, signal on the price / on total return | 59 / 49 |
| FINAL CAGR after tax, total return / price | 13.56% / 13.01% |
| difference | -0.55 pp |
| state at 2026-11-27, total return | OFF (IEF): close / SMA200 = 0.9967; on above +2% (+2.34% from the close), off at or below -2% (-1.68% from the close) |
| state at 2026-11-27, price only | OFF (IEF): close / SMA200 = 0.9932; on above +2% (+2.70% from the close), off at or below -2% (-1.32% from the close) |

H4 passes: the price signal switches more (59 against 49) and costs 0.55 points of the final portfolio's CAGR (bar 0.3). The two signals agree on 97.0% of the days, and the slice has to be read on the adjusted chart. As of 2026-11-27 the slice is **off** (in IEF) on both signals: the close is 1.68% above the line that switched it off and would need to rise 2.34% to switch it back on (total-return series).

<!-- t_switches -->
| # | total return | price only |
|---:|---|---|
| 1 | 2022-03-25 to ON (UPRO) | 2022-03-28 to ON (UPRO) |
| 2 | 2022-04-22 to OFF (IEF) | 2022-04-12 to OFF (IEF) |
| 3 | 2023-01-23 to ON (UPRO) | 2023-01-26 to ON (UPRO) |
| 4 | 2023-10-27 to OFF (IEF) | 2023-10-26 to OFF (IEF) |
| 5 | 2023-11-02 to ON (UPRO) | 2023-11-03 to ON (UPRO) |
| 6 | 2025-03-11 to OFF (IEF) | 2025-03-11 to OFF (IEF) |
| 7 | 2025-05-12 to ON (UPRO) | 2025-05-13 to ON (UPRO) |
| 8 | 2026-03-27 to OFF (IEF) | 2026-03-26 to OFF (IEF) |
| 9 | 2026-04-08 to ON (UPRO) | 2026-04-09 to ON (UPRO) |
| 10 | 2026-11-20 to OFF (IEF) | 2026-11-19 to OFF (IEF) |

## Where the return comes from

<!-- t_anatomy -->
| window | gross log-return a year | long on episodes | whipsaws | time off (IEF) | tax | on / off episodes | whipsaws (count) | median give-back | share of days on UPRO |
|---|---|---|---|---|---|---|---:|---|---|
| 2000-2026 (1999-12-31 to 2026-11-27) | 15.9% | 18.2% | -4.2% | 1.9% | -1.9% | 21 / 22 | 7 | -24% | 74.7% |
| 1988-2026 (1987-12-31 to 2026-11-27) | 17.2% | 19.1% | -3.6% | 1.8% | -1.8% | 28 / 29 | 9 | -25% | 78.2% |
| 1962-1999 (1962-01-02 to 1999-12-31) | 13.5% | 13.5% | -2.4% | 2.4% | -1.4% | 25 / 25 | 6 | -27% | 75.5% |

H5 passes on 2000-2026: the long episodes add 18.2 points a year (bar 15), the whipsaws -4.2 (bar -2), the time in IEF +1.9 (above zero), the tax -1.9 and the share of days on UPRO is 74.7% (70 to 80%). The IEF leg is a small, positive part of the return; the off episodes in which IEF lost cost 0.36 points a year of log-return. The time on UPRO, not the exit, is where the return is; the median give-back of the episodes is -24% (the table's column).

### Drawdowns with no exit

<!-- t_drawdowns -->
| window | drawdowns of 20% or more | with no change of state | share |
|---|---:|---:|---|
| 2000-2026 | 20 | 11 | 55% |
| 1988-2026 | 26 | 15 | 58% |
| 1962-1999 | 19 | 9 | 47% |

| peak | trough | depth | sessions down | changes of state |
|---|---|---|---:|---:|
| 1988-06-22 | 1988-08-22 | -21.0% | 42 | 0 |
| 1988-10-21 | 1988-11-16 | -20.4% | 18 | 0 |
| 1989-10-09 | 1990-08-24 | -53.2% | 222 | 5 |
| 1994-02-02 | 1994-12-08 | -32.5% | 214 | 2 |
| 1996-05-22 | 1996-07-23 | -23.8% | 42 | 0 |
| 1997-02-18 | 1997-04-11 | -29.8% | 37 | 0 |
| 1997-10-07 | 1997-10-27 | -32.2% | 14 | 0 |
| 1998-07-17 | 2002-04-11 | -55.7% | 937 | 8 |
| 2004-03-05 | 2004-10-25 | -31.3% | 161 | 2 |
| 2006-05-09 | 2006-07-17 | -28.7% | 47 | 2 |
| 2007-07-19 | 2009-07-10 | -46.9% | 498 | 6 |
| 2010-01-19 | 2010-02-08 | -22.7% | 14 | 0 |
| 2010-04-23 | 2010-05-26 | -33.8% | 23 | 0 |
| 2011-04-29 | 2011-08-05 | -33.1% | 68 | 0 |
| 2012-09-14 | 2012-11-15 | -21.3% | 42 | 0 |
| 2014-09-18 | 2014-10-16 | -21.0% | 20 | 0 |
| 2015-05-21 | 2016-06-27 | -47.3% | 277 | 4 |
| 2018-01-26 | 2018-04-02 | -29.3% | 44 | 0 |
| 2018-09-20 | 2019-06-03 | -36.9% | 174 | 4 |
| 2020-02-19 | 2020-03-09 | -44.5% | 13 | 2 |
| 2020-09-02 | 2020-09-23 | -26.7% | 14 | 0 |
| 2022-01-03 | 2023-03-13 | -55.0% | 298 | 4 |
| 2024-07-16 | 2024-08-05 | -24.4% | 14 | 0 |
| 2025-02-19 | 2025-05-23 | -28.8% | 66 | 2 |
| 2026-01-12 | 2026-03-30 | -26.9% | 53 | 0 |
| 2026-08-13 | 2026-11-20 | -33.0% | 70 | 0 |

H6 passes: 15 of 26 drawdowns of 20% or more since 1988 (58%, bar 50%) end with no change of state between the peak and the trough. The slice's own drawdown of -33.0% from 2026-08-13 to 2026-11-20 had no change of state before the trough day, which is the day of the exit: it is the most recent example.

## Crises

<!-- t_crises -->
| window | dates | slice | SPY | UPRO held | slice - UPRO | on at the start | share of days on | first exit | SPY at the exit |
|---|---|---|---|---|---|---|---|---|---|
| 1987 crash | 1987-08-25 to 1987-12-04 | -76.2% | -32.8% | -80.4% | +4.2 pp | yes | 54% | 1987-10-20 | -29.3% |
| 1990 | 1990-07-16 to 1990-10-11 | -30.8% | -19.2% | -51.5% | +20.7 pp | yes | 40% | 1990-08-20 | -10.6% |
| LTCM 1998 | 1998-07-17 to 1998-10-08 | -48.3% | -18.2% | -51.3% | +3.1 pp | yes | 54% | 1998-09-01 | -15.6% |
| 2000-02 | 2000-03-24 to 2002-10-09 | -28.4% | -47.4% | -92.9% | +64.6 pp | yes | 25% | 2000-10-10 | -9.8% |
| 2008 | 2007-10-09 to 2009-03-09 | -23.3% | -55.1% | -95.7% | +72.3 pp | yes | 13% | 2007-11-14 | -5.6% |
| 2011 | 2011-04-29 to 2011-10-03 | -28.8% | -18.6% | -51.7% | +22.9 pp | yes | 63% | 2011-08-08 | -17.3% |
| 2015-16 | 2015-05-21 to 2016-02-11 | -42.1% | -12.9% | -39.3% | -2.8 pp | yes | 61% | 2015-08-25 | -11.9% |
| Q4 2018 | 2018-09-20 to 2018-12-24 | -33.9% | -19.3% | -50.3% | +16.4 pp | yes | 53% | 2018-10-26 | -9.2% |
| Covid | 2020-02-19 to 2020-03-23 | -35.1% | -33.7% | -76.8% | +41.7 pp | yes | 58% | 2020-03-03 | -11.3% |
| 2022 | 2022-01-03 to 2022-10-12 | -50.6% | -24.4% | -63.9% | +13.3 pp | yes | 28% | 2022-02-24 | -10.3% |
| 2025 tariffs | 2025-02-19 to 2025-04-08 | -24.8% | -18.7% | -48.9% | +24.1 pp | yes | 46% | 2025-03-13 | -10.0% |

**H7 fails.** In the two slow falls the slice returns 64.6 and 72.3 points more than UPRO held (bar 30): it left on 2000-10-10 and 2007-11-14 with SPY 9.8% and 5.6% down, and was on UPRO 25% and 13% of the days. In the fast falls the registered claim was that the difference stays below 30 points; it does in the 1987 crash (+4.2: the first exit on 1987-10-20, in the crash itself, with SPY already 29.3% down) and does not in Covid (+41.7: the slice left on 2020-03-03, with SPY 11.3% down, and came out of the fall at -35.1% against -76.8% for UPRO held). So the slice protects in slow falls, protects in a fast one when the first move is a modest one (Covid), and does not when the fall is all in a few sessions (1987). The registered claim (the slice does not protect in the fast falls) is too strong for Covid. In Covid the slice also re-entered on 2020-03-04 for five sessions and lost 14.7% before leaving again (a whipsaw). The slice lost more than UPRO held in one window, 2015-16 (-42.1% against -39.3%): it left on 2015-08-25, re-entered on 2015-10-30 and the episode that followed lost 20.0% (a whipsaw).

## The slice and the benchmarks

<!-- t_slice -->
| series | CAGR before tax | CAGR after tax | max drawdown | Sharpe | growth of $10,000 |
|---|---|---|---|---|---|
| slice, exit IEF | 17.20% | 15.00% | -58.5% | 0.54 | 429,550 |
| slice, exit gold | 19.10% | 16.74% | -54.7% | 0.58 | 643,626 |
| slice, exit T-bills | 15.51% | 13.46% | -54.7% | 0.50 | 298,680 |
| SPY | — | 8.11% | -55.1% | 0.46 | — |
| UPRO held | — | 5.41% | -98.5% | 0.32 | — |

SPY and UPRO held are buy-and-hold with no tax. Switches a year 1.52; share of days on UPRO 74.7%.

![Growth of the slice and its benchmarks](assets/fig01-growth-slice.png)

![Where the return comes from](assets/fig02-attribution.png)

![Drawdowns of 20% or more](assets/fig03-drawdowns.png)

![Crises](assets/fig04-crises.png)

## The seven gates

<!-- t_gates -->
| ruler | base | series | pbo | dsr | walk_forward | bootstrap | cost_stress | required passed | monitoring 12m / 3m | all 7 | DSR p at n = 3 / 30 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S2 | absolute | SLICE_IEF | pass | fail | pass | pass | pass | 4 of 5 | fail / fail | 4 of 7 | 0.010 / 0.128 |
| S2 | absolute | SLICE_GLD | pass | fail | pass | pass | pass | 4 of 5 | fail / fail | 4 of 7 | 0.006 / 0.094 |
| S2 | absolute | SLICE_CASH | pass | fail | pass | pass | pass | 4 of 5 | fail / fail | 4 of 7 | 0.016 / 0.174 |
| S2 | against SPY | SLICE_IEF | pass | fail | pass | fail | pass | 3 of 5 | fail / fail | 3 of 7 | 0.092 / 0.454 |
| S2 | against SPY | SLICE_GLD | pass | fail | pass | fail | pass | 3 of 5 | fail / fail | 3 of 7 | 0.056 / 0.355 |
| S2 | against SPY | SLICE_CASH | pass | fail | pass | fail | pass | 3 of 5 | fail / fail | 3 of 7 | 0.137 / 0.548 |
| S1 | absolute | SLICE_IEF | fail | fail | pass | pass | pass | 3 of 5 | fail / fail | 3 of 7 | 0.001 / 0.025 |
| S1 | absolute | SLICE_GLD | fail | fail | pass | pass | pass | 3 of 5 | fail / fail | 3 of 7 | 0.001 / 0.025 |
| S1 | absolute | SLICE_CASH | fail | fail | pass | pass | pass | 3 of 5 | fail / fail | 3 of 7 | 0.001 / 0.039 |
| S1 | against SPY | SLICE_IEF | fail | fail | fail | fail | pass | 1 of 5 | fail / fail | 1 of 7 | 0.074 / 0.407 |
| S1 | against SPY | SLICE_GLD | fail | fail | fail | fail | pass | 1 of 5 | fail / fail | 1 of 7 | 0.069 / 0.394 |
| S1 | against SPY | SLICE_CASH | fail | fail | fail | fail | pass | 1 of 5 | fail / fail | 1 of 7 | 0.118 / 0.511 |
| L | absolute | SLICE_IEF | fail | fail | pass | pass | pass | 3 of 5 | fail / fail | 3 of 7 | 0.000 / 0.007 |
| L | absolute | SLICE_GLD | fail | fail | pass | pass | pass | 3 of 5 | fail / fail | 3 of 7 | 0.000 / 0.008 |
| L | absolute | SLICE_CASH | fail | fail | pass | pass | pass | 3 of 5 | fail / fail | 3 of 7 | 0.000 / 0.013 |
| L | against SPY | SLICE_IEF | fail | fail | pass | fail | pass | 2 of 5 | fail / fail | 2 of 7 | 0.063 / 0.368 |
| L | against SPY | SLICE_GLD | fail | fail | pass | fail | pass | 2 of 5 | fail / fail | 2 of 7 | 0.058 / 0.354 |
| L | against SPY | SLICE_CASH | fail | fail | fail | fail | pass | 1 of 5 | fail / fail | 1 of 7 | 0.113 / 0.493 |
| S2_after_tax | absolute | SLICE_IEF | pass | fail | pass | pass | pass | 4 of 5 | fail / fail | 4 of 7 | 0.019 / 0.194 |
| S2_after_tax | absolute | SLICE_GLD | pass | fail | pass | pass | pass | 4 of 5 | fail / fail | 4 of 7 | 0.012 / 0.150 |
| S2_after_tax | absolute | SLICE_CASH | pass | fail | pass | fail | pass | 3 of 5 | fail / fail | 3 of 7 | 0.030 / 0.248 |
| S2_after_tax | against SPY | SLICE_IEF | pass | fail | pass | fail | pass | 3 of 5 | fail / fail | 3 of 7 | 0.160 / 0.586 |
| S2_after_tax | against SPY | SLICE_GLD | pass | fail | pass | fail | pass | 3 of 5 | fail / fail | 3 of 7 | 0.107 / 0.489 |
| S2_after_tax | against SPY | SLICE_CASH | pass | fail | pass | fail | pass | 3 of 5 | fail / fail | 3 of 7 | 0.222 / 0.673 |

**H8 passes**: on 2000-2026 against zero, with IEF as the exit, 4 of the 5 required gates pass and the one that fails is the DSR (p = 0.949 at n = 1,068,415, with the observed periodic Sharpe 0.0392 against the 0.0594 a search of that size would find by chance; p = 0.010 at n = 3 and 0.128 at n = 30). The PBO over the three exits is 0.217, 7 of the 8 walk-forward windows are positive, the 99.9% bootstrap interval of the Sharpe is 0.07 to 1.16 and the Sharpe at 2x and 3x the cost is 0.619 and 0.614 against 0.623. With T-bills as the exit the same five gates give 4 of 5 as well (the bootstrap interval of the Sharpe, 0.001 to 1.120, clears zero by 0.001; it did not in the first run, which read the exit as idle cash). **H9 passes**: against SPY, at most 3 of 5 for the three exits (the parity run on the legacy's window counts 4 of 7 against the legacy's 3 of 7, within the tolerance of 1). The two monitoring gates fail on every row: the slice made -15.0% in the last 12 months (to 2026-11-27) and -21.6% in the last three; that is the drawdown of 2026-08 to 2026-11 above. The legacy's absolute 6 of 7 is on its window, which ends on 2026-09-30, before most of that fall (it began on 2026-08-13) (the parity table reproduces 6 of 7 on that window).

Reading across the rulers: the PBO fails on the longer rulers (S1, L) and the bootstrap against SPY fails on all twelve rows against SPY (the nine of S2, S1 and L and the three of S2_after_tax); after tax (S2_after_tax) the counts of gates do not change for IEF and gold (the DSR p at n = 3 goes from 0.010 to 0.019 for IEF), and the T-bills exit goes from 4 to 3 of 5 (its bootstrap interval no longer clears zero).

![Gates](assets/fig05-gates.png)

### Inside the final portfolio

<!-- t_gates_portfolio -->
| series | pbo | dsr | walk_forward | bootstrap | cost_stress | required passed | all 7 | PBO | bootstrap Sharpe low | walk-forward positive windows |
|---|---|---|---|---|---|---|---|---|---|---|
| FINAL | fail | fail | pass | pass | pass | 3 of 5 | 4 of 7 | 0.514 | 0.21 | 7 of 8 |
| FINAL against SPY | fail | fail | pass | pass | pass | 3 of 5 | 3 of 7 | 0.514 | 0.02 | 8 of 8 |
| FINAL - the same legs without the slice | fail | fail | pass | fail | pass | 2 of 5 | 2 of 7 | 0.514 | -0.31 | 7 of 8 |

| measure | with the slice | without | gap |
|---|---|---|---|
| CAGR after tax | 13.56% | 12.63% | +0.93 pp |
| maximum drawdown | -40.5% | -45.7% | +5.2 pp |
| P(CAGR with the slice above without) | 0.822 | — | bar < 0.95 |

**H10 passes**: the slice's contribution (the final portfolio minus the same legs without it) passes 2 of 5 required gates (at most 3), and P(CAGR with the slice above without) is 0.822 (below 0.95): the slice adds growth, 0.93 points of CAGR and a maximum drawdown 5.2 points shallower at the point estimate, but not beyond doubt. The PBO over the 15 configurations (the final portfolio and the 14 variants) is 0.514, and the final portfolio alone passes 3 of 5, so the slice is part of a portfolio that does not clear the gates as a whole. The 0.822 is of the same order as study portfolio/001's 0.812 for the 40 / 40 / 20 version, and below the legacy's 0.917.

## Gold and managed futures in parallel

<!-- t_div -->
<!-- window main: 1999-12-31 to 2026-11-27 -->
| configuration | CAGR after tax | max drawdown | Sharpe | P over cash at the same weight | P over the sub-slice alone | P over the TAT alone |
|---|---|---|---|---|---|---|
| TAT_alone | 15.00% | -58.5% | 0.538 | — | — | — |
| D0_80 | 13.00% | -49.4% | 0.531 | — | — | — |
| D0_70 | 11.85% | -44.4% | 0.527 | — | — | — |
| D0_60 | 10.62% | -39.0% | 0.521 | — | — | — |
| D0_50 | 9.31% | -33.3% | 0.515 | — | — | — |
| D1_80 | 14.08% | -48.4% | 0.562 | 0.988 | 0.526 | 0.957 |
| D1_70 | 13.48% | -42.9% | 0.576 | 0.986 | 0.556 | 0.951 |
| D1_60 | 12.78% | -37.1% | 0.593 | 0.980 | 0.591 | 0.943 |
| D1_50 | 12.01% | -30.9% | 0.612 | 0.973 | 0.640 | 0.930 |
| D1_IV36 | 9.10% | -20.9% | 0.590 | 0.743 | 0.628 | 0.669 |
| D2_80 | 14.73% | -49.1% | 0.585 | 0.984 | 0.579 | 0.964 |
| D2_70 | 14.42% | -44.1% | 0.613 | 0.977 | 0.631 | 0.954 |
| D2_60 | 14.00% | -38.9% | 0.642 | 0.969 | 0.698 | 0.941 |
| D2_50 | 13.47% | -34.4% | 0.670 | 0.955 | 0.772 | 0.924 |
| D2_IV36 | 11.92% | -31.9% | 0.665 | 0.847 | 0.843 | 0.808 |
| D3_80 | 14.39% | -50.1% | 0.575 | 0.981 | 0.743 | 0.956 |
| D3_70 | 13.91% | -45.7% | 0.597 | 0.976 | 0.781 | 0.949 |
| D3_60 | 13.29% | -41.2% | 0.620 | 0.968 | 0.829 | 0.932 |
| D3_50 | 12.55% | -36.5% | 0.641 | 0.952 | 0.878 | 0.907 |
| D3_IV36 | 10.28% | -27.4% | 0.612 | 0.759 | 0.924 | 0.704 |
| D4_80 | 14.42% | -48.7% | 0.575 | 0.999 | 0.398 | 0.991 |
| D4_70 | 13.98% | -43.3% | 0.598 | 0.998 | 0.441 | 0.990 |
| D4_60 | 13.44% | -37.7% | 0.626 | 0.998 | 0.493 | 0.988 |
| D4_50 | 12.82% | -31.6% | 0.660 | 0.997 | 0.560 | 0.986 |
| D4_IV36 | 10.17% | -21.1% | 0.674 | 0.891 | 0.636 | 0.851 |

<!-- window long: 1987-12-31 to 2026-11-27 -->
| configuration | CAGR after tax | max drawdown | Sharpe | P over cash at the same weight | P over the sub-slice alone | P over the TAT alone |
|---|---|---|---|---|---|---|
| TAT_alone | 16.68% | -60.2% | 0.544 | — | — | — |
| D0_80 | 14.59% | -49.4% | 0.535 | — | — | — |
| D0_70 | 13.39% | -44.4% | 0.529 | — | — | — |
| D0_60 | 12.09% | -39.0% | 0.523 | — | — | — |
| D0_50 | 10.71% | -33.3% | 0.516 | — | — | — |
| D1_80 | 16.10% | -48.4% | 0.580 | 0.999 | 0.566 | 0.997 |
| D1_70 | 15.61% | -42.9% | 0.603 | 0.999 | 0.625 | 0.996 |
| D1_60 | 15.00% | -37.1% | 0.629 | 0.999 | 0.691 | 0.995 |
| D1_50 | 14.28% | -32.7% | 0.657 | 0.998 | 0.771 | 0.991 |
| D1_IV36 | 11.77% | -25.9% | 0.672 | 0.941 | 0.886 | 0.899 |
| D2_80 | 15.24% | -49.1% | 0.554 | 0.812 | 0.941 | 0.679 |
| D2_70 | 14.32% | -44.1% | 0.558 | 0.787 | 0.954 | 0.654 |
| D2_60 | 13.29% | -38.9% | 0.559 | 0.746 | 0.968 | 0.606 |
| D2_50 | 12.16% | -34.4% | 0.553 | 0.688 | 0.979 | 0.547 |
| D2_IV36 | 9.43% | -31.9% | 0.480 | 0.401 | 0.992 | 0.337 |
| D3_80 | 15.35% | -50.1% | 0.556 | 0.902 | 0.957 | 0.772 |
| D3_70 | 14.50% | -45.7% | 0.563 | 0.883 | 0.967 | 0.747 |
| D3_60 | 13.51% | -41.2% | 0.567 | 0.848 | 0.975 | 0.702 |
| D3_50 | 12.42% | -36.5% | 0.568 | 0.801 | 0.984 | 0.640 |
| D3_IV36 | 9.57% | -36.1% | 0.517 | 0.495 | 0.998 | 0.414 |
| D4_80 | 15.69% | -48.7% | 0.568 | 0.999 | 0.759 | 0.981 |
| D4_70 | 15.00% | -43.3% | 0.584 | 0.999 | 0.792 | 0.979 |
| D4_60 | 14.20% | -37.7% | 0.603 | 0.997 | 0.831 | 0.977 |
| D4_50 | 13.30% | -31.6% | 0.624 | 0.995 | 0.877 | 0.970 |
| D4_IV36 | 10.15% | -25.4% | 0.617 | 0.811 | 0.951 | 0.736 |

D0 is T-bills (CASHX held as an asset, so it earns its daily return: the de-leveraging control), D1 managed futures, D2 gold, D3 gold with trend, D4 half managed futures and half gold; the number is the weight kept in the slice. "P over the sub-slice alone" compares the combination with the managed-futures / gold slice held alone (the legacy's "against managed futures and gold alone"); "P over the TAT alone" compares it with the slice alone.

**H11 passes as registered**: for the four fixed weights of the 50 / 50 slice, P over T-bills at the same weight is 0.999, 0.998, 0.998 and 0.997 (the bar: at least 0.95 for one of them), so the diversifier is better than lowering the weight of the slice. The control earns CASHX: de-leveraging into T-bills moves the Sharpe only from 0.531 at 80% to 0.515 at 50% (0.535 to 0.516 on the long window), where the first run, which held idle cash, showed 0.515 to 0.456 and 0.513 to 0.431, so part of what that run credited to the diversifiers was a handicap on the control; with the correct control the conclusion stands, with a smaller margin (1.000 became 0.997 to 0.999). Against the slice itself (the TAT alone) the same four rows give 0.991, 0.990, 0.988 and 0.986: the Sharpe goes from 0.538 to 0.575-0.660 at the cost of 0.6 to 2.2 points of CAGR a year and with a maximum drawdown 9.8 to 26.9 points shallower (-48.7% to -31.6% against -58.5%). The gold slice alone (D2) reaches 0.924 to 0.964 and managed futures alone (D1) 0.930 to 0.957, so it is the 50 / 50 mix that clears 0.95 in every row. With the inverse-volatility weight no combination reaches 0.95 against the TAT (0.669 to 0.851), and against the 50 / 50 sub-slice alone the combinations are at 0.398 to 0.560: the TAT adds nothing distinguishable to the sub-slice. The other slices are weaker over T-bills than they looked: at fixed weights P over T-bills is 0.973 to 0.988 for D1, 0.955 to 0.984 for D2 and 0.952 to 0.981 for D3 on the main window, and on the long window it is 0.998 to 0.999 for D1 but 0.688 to 0.812 for D2 and 0.801 to 0.902 for D3, which no longer clear 0.95 there; with the inverse-volatility weight no slice reaches 0.95 over T-bills (0.743 to 0.891 on the main window, 0.401 to 0.941 on the long one). The long window (1987-2026) agrees on the 50 / 50 slice: P over T-bills 0.995 to 0.999 and over the TAT alone 0.970 to 0.981 at fixed weights. The comparison is on 323 monthly returns after tax; it is a statement about the Sharpe on this sample, in a study that also looked at 25 diversifier configurations.

![Diversifiers](assets/fig06-diversifier.png)

## SPA against the variants of study portfolio/000

<!-- t_spa -->
| variant | mean monthly return gap to FINAL | CAGR gap |
|---|---|---|
| plain SMA200, no band | -0.068 pp | -0.94 pp |
| exit into T-bills | -0.023 pp | -0.32 pp |
| UPRO fixed 20% | -0.060 pp | -1.60 pp |
| H1 vol target 60% / 21 d | +0.004 pp | +0.08 pp |
| H2 exit ZROZ | +0.013 pp | +0.16 pp |
| H2 exit TLT | -0.000 pp | -0.01 pp |
| H5 yearly rebalance | +0.030 pp | +0.38 pp |
| H6 3 closes in a row | -0.011 pp | -0.18 pp |
| H7 slice 35 | +0.065 pp | +0.51 pp |
| H11 SSO 30 for UPRO 20 | -0.080 pp | -0.73 pp |
| H13 back after 5 closes | +0.012 pp | +0.22 pp |
| H14 vol filter 25% | +0.015 pp | +0.25 pp |
| H15 exit KMLM | -0.007 pp | -0.07 pp |
| the same legs without the slice | -0.087 pp | -0.93 pp |

Reality Check p 0.552, SPA p 0.111, best variant HUNT_H7 (14 variants, 323 months, 5,000 resamples).

**H12 passes**: the SPA p of 0.111 is above 0.05, so no variant is shown to beat the final portfolio once the best is corrected for the search (the best, HUNT_H7, is +0.51 points of CAGR at the point estimate). Seven of the 14 variants are within 0.3 points of CAGR of the final portfolio on either side, and the best (a slice of 35 instead of 20, +0.51 points) is the one with the larger UPRO weight. The test has little power on 323 months of differences this small: it says that nothing here beats the portfolio, not that nothing could. The 44 challengers of the legacy battery are not rebuilt (below).

## Robustness

<!-- t_robust -->
| scenario | slice CAGR | slice max drawdown | FINAL CAGR | FINAL max drawdown |
|---|---|---|---|---|
| base | 15.00% | -58.5% | 13.56% | -40.5% |
| cost_2x | 14.83% | -58.6% | 13.51% | -40.5% |
| cost_3x | 14.66% | -58.8% | 13.46% | -40.6% |
| one_session_later | 12.57% | -61.6% | 13.15% | -41.3% |
| lag0_same_close | 12.35% | -57.4% | 13.07% | -41.8% |

<!-- t_windows -->
| ruler | window | SLICE_IEF | SLICE_GLD | SLICE_CASH | SPY | switches a year |
|---|---|---|---|---|---|---|
| S2 | 1999-12-31 to 2026-11-27 | 15.00% | 16.74% | 13.46% | 8.11% | 1.52 |
| S1 | 1987-12-31 to 2026-11-27 | 16.68% | 16.89% | 15.31% | 11.35% | 1.44 |
| L | 1968-04-01 to 2026-11-27 | 14.21% | 14.40% | 12.95% | 10.73% | 1.40 |

| window | slice | FINAL | SPY | slice - SPY | FINAL - SPY |
|---|---|---|---|---|---|
| 2000-2009 | 8.26% | 7.57% | -0.82% | +9.07 pp | +8.39 pp |
| 2010-2019 | 21.00% | 15.51% | 13.37% | +7.63 pp | +2.14 pp |
| 2020-2026 | 15.70% | 19.32% | 14.09% | +1.61 pp | +5.24 pp |

| entry | slice | FINAL | SPY |
|---|---|---|---|
| 2003-01-02 | 18.44% | 16.45% | 11.18% |
| 2010-01-04 | 19.24% | 17.32% | 13.72% |
| 2015-01-02 | 14.37% | 16.43% | 13.16% |

The cost is not what moves the slice: 3x the base cost takes 0.34 points of CAGR. **The execution date is**: one session later costs 2.43 points of the slice's CAGR (12.57%) and the same-close execution (lag 0, which the model does not allow) 2.65; the final portfolio loses 0.4 and 0.5. The slice's advantage over SPY is 9.1 points a year in 2000-2009, 7.6 in 2010-2019 and 1.6 in 2020-2026, and over the three later entry points it makes 14.4% to 19.2% against SPY's 11.2% to 13.7%: the edge has narrowed in the latest window, which includes the 2026 drawdown.

![The relative record against SPY](assets/fig07-relative.png)

## Hypotheses

<!-- t_hyp -->
| H | passes | measured |
|---|---|---|
| H1 | yes | mismatch_days 0, days 35489, cuts_passed 20 |
| H2 | no | lags_ok True, cost_max_abs_dev 9.220e-08, tax_abs_diff 5.400e-13 |
| H3 | no | spy True, upro True, ief_full_passes True, ief_2004_passes True, ief_corr 1.000, ief_2004_corr 1.000 |
| H4 | yes | switches_price 59, switches_tr 49, cagr_delta -0.006 |
| H5 | yes | on_trend 0.182, on_whipsaw -0.042, off 0.019, tax -0.019, time_on 0.747 |
| H6 | yes | n 26, n_no_exit 15, share_no_exit 0.577 |
| H7 | no | slow {2000-02 0.646, 2008 0.723}, fast {1987 crash 0.042, Covid 0.417} |
| H8 | yes | required_passed 4, required {pbo True, dsr False, walk_forward True, bootstrap True, cost_stress True}, all_passed 4 |
| H9 | yes | required_passed {SLICE_IEF 3, SLICE_GLD 3, SLICE_CASH 3} |
| H10 | yes | required_passed 2, p_cagr 0.822, cagr_gap 0.009 |
| H11 | yes | d4_fixed_p {D4_80 0.999, D4_70 0.998, D4_60 0.998, D4_50 0.997}, tat_sharpe 0.538 |
| H12 | yes | spa_p 0.111, rc_p 0.552, best_variant HUNT_H7 |

Nine pass and three fail; the failures are not adjusted. The failures are H2 (the cost identity: 9.2e-8 against a registered 1e-9), H3 (the IEF simulation is already the real fund, so the registered failure of the whole-period correlation does not exist) and H7 (Covid is not a fast fall the slice misses). None of them touches the main findings: the signal is causal, the series match the real funds where they exist, the return is in the long episodes, and the slice passes four of five required gates alone. The bars were set from the legacy's numbers (H1, H4 to H6, H8, H9 and H11 among them), so passing them says the rebuild agrees with it. After the T-bills fix H9 and H11 still pass, on numbers that moved: H9's bar is against SPY, where the T-bills exit still passes 3 of 5, and H11's P over T-bills went from 1.000 to 0.997 to 0.999.

## What changed vs the legacy

There is no post; the comparison is with the four legacy pieces of work (`etf/sleeve-final-verification`, `etf/tat-anatomy`, `etf/rotation-absolute-gates` and part B of `etf/tat-sma200-diversifier`). 74 cells were compared with a tolerance fixed before the run, each on the legacy's own window (to 2026-09-30 for the verification and the absolute gates, to 2026-11-20 for the anatomy and the diversifier): **71 are within the tolerance and 3 are outside**.

| | Legacy | Rebuilt here | Why |
|---|---|---|---|
| Tax | BRL with the PTAX, the law's two modes and a final liquidation | USD, 15% of the net gain realised each year, final sale deferred | the database has no PTAX series; the study measures the slice, not the broker's conversion |
| Gates series | the curve after tax, DSR at the legacy's n | the slice's own curve before tax (after tax too in one ruler, S2_after_tax), DSR at 1,068,415 | the study return-stacking/004 to portfolio/001 convention for the main table, and a different n; the DSR fails at the family's n and at n = 30, passes at n = 3 |
| IEF | IEFSIM compared with IEF over the whole period fails (0.9985) | IEFSIM is the real fund after launch: 1.000000 from 2002-07-29 | the store's IEF splices the real series; the cell is outside the tolerance (below) |
| Battery | 44 challengers, SPA, MCS, PBO over 45 | 14 variants of study portfolio/000, SPA and Reality Check | the other families belong to other studies; the MCS has no implementation here |
| Part C of the diversifier | the combined slice in the portfolio (25 portfolios) | not rebuilt | study portfolio/001 holds the slice against no slice; counted in the family |
| Windows | to 1928 for the month-end check and the walk-forward of the choice | the band check from 1885, the slice from 1968 | the month-end check of 1928-1961 and the walk-forward of the choice are not rebuilt |

The three cells outside the tolerance:

- **The IEF correlation (0.9985 against 1.0000)**: the registered H3 expectation; the store's IEFSIM is already the real IEF after launch (above), so the legacy's lower figure compares the fund with a different simulation. Not a difference in the slice.
- **The lowest Sharpe of the combinations of part B (0.60 against 0.546)**: the 0.60 is the rounded headline registered in `meta.yaml`; the legacy's own table has 0.569 as the lowest (managed futures at 80%), which is 0.023 from the rebuilt value and within the tolerance, so this cell is an artefact of the registered number. The **P over the managed-futures / gold slice alone for the inverse-volatility 50 / 50 combination (0.906 against 0.609)** is the same quantity as the legacy's "against managed futures and gold alone"; the rebuilt Sharpe of the TAT alone (0.522, within tolerance) is 0.03 below the legacy's, and the combinations carry that gap; for the inverse-volatility cell the candidate is the registered weight rule (fixed at the last session of the month, traded in the next, 50 / 50 until 756 sessions exist). **Not isolated**, with one cause now named: the legacy's managed-futures / gold sub-slice alone has a Sharpe of 0.562 against 0.632 here (D1 0.471 against 0.552, D2 0.486 against 0.532), so the rebuilt sub-slice is a stronger series and the P over it falls; the 0.03 of the TAT is the smaller part. The P over cash for the fixed weights (0.9962 to 0.9984 against 0.989 to 0.995) is within tolerance; for the inverse-volatility row the P over cash of 0.888 (0.947 in the legacy) compares with a cash control at the nearest fixed weight (50%) rather than the legacy's control with the same inverse-volatility weights, so that parity cell compares two different controls and the label "at the same weight" does not hold for the IV36 rows.

One identity registered with the return-stacking/004 study does not hold to the tolerance: the slice alone from 1962 with IEF, before tax, study return-stacking/004's lag 2 (this study's `lag=1`) and 5 bps, rebuilt through the simulator, gives 15.573% a year against 15.584% in study return-stacking/004 (a difference of 1.1e-4; the registered tolerance is 1e-6). The cause is not isolated; the alignment test (new asset from s+2, residual 1.1e-16) and the 2000-2026 identities pass, so the gap is specific to the 1962 start. The final portfolio's identities with study portfolio/000 hold to the last digit (CAGR 13.5557%, maximum drawdown -40.4712%, SPY 8.1060%). This is a failure of a registered bar, reported as such.

<!-- t_identities -->
| identity | this study | cited | abs diff |
|---|---|---|---|
| FINAL_cagr | 0.135557 | 0.135557 | 0.00e+00 |
| FINAL_mdd | -0.404712 | -0.404712 | 0.00e+00 |
| SPY_cagr | 0.081060 | 0.081060 | 0.00e+00 |
| SLICE_IEF_cagr_1962 | 0.155726 | 0.155841 | 1.14e-04 |

## Conclusion / what I'd run

- **Keep the slice as the rule is.** The signal is causal (0 of 35,489 sessions and 20 of 20 cuts), the dates and the tax are what the model says, the return is in the long episodes, and alone it passes four of five required gates with only the DSR failing. In 2000-2019 it adds 7.6 to 9.1 points a year over SPY; in 2020-2026 only 1.6.
- **Read it on the adjusted chart, and plan for the drawdown.** The price-only signal costs 0.55 points; as of 2026-11-27 the slice is off, with a rise of 2.34% needed to turn it back on, after a -33% fall that ended with the exit; 58% of its drawdowns of 20% or more happen with no change of state, so a 20% slice in a portfolio can still lose half of itself.
- **Inside the portfolio the legacy found no gain from the combined slice** (its part C: Sharpe 0.640 against 0.635 and CAGR 0.55 points lower, not rebuilt here), so the Sharpe lift below is a statement about the slice alone, not about the final portfolio.
- **A 50 / 50 gold and managed-futures slice beside it is the only addition that clears 0.95 against the slice alone at every fixed weight** (P 0.986 to 0.991 at fixed weights), at 0.6 to 2.2 points of CAGR a year less, and it is a Sharpe result on 323 months after 25 configurations; managed-futures funds also need their own due diligence before any weight (study trend-sleeve/002 and later).
- **The execution date is the risk worth watching.** One session later costs 2.4 points a year of the slice's CAGR; the cost model moves it by 0.17 points per extra multiple of the base cost.
- **Not shown**: that the slice adds beyond doubt to the final portfolio (P 0.822), that it works out of sample, or that the exit asset matters (gold as the exit gives 1.7 points more in this window and T-bills 1.5 less, and the three pass 4 of 5 gates against zero with the DSR failing; the exit asset is study trend-sleeve/002's question).

**Fund due diligence (Rule 6).** The two funds the slice holds, read on 2026-12-09, each figure with its date. RSST, GDE and JPFP (the portfolio's other legs) are in study portfolio/001's due diligence of the same day and were not re-read here (within a month); SPY is the signal and is not held; gold (GLD), KMLM and DBMF appear only in the exit and diversifier comparisons and are not recommended here.

| Fund | Role | Expense ratio | Net assets | Inception | Source | Risks and notes |
|---|---|---|---|---|---|---|
| UPRO | the "on" asset of the slice | 0.88% net (waiver through 2027-09-30) | US$4.63B (the ProShares page, no as-of date shown; its NAV is of 2026-12-08); another listing gave US$5.45B on 2026-09-18 | 2009-06-23 | [ProShares UPRO page](https://www.proshares.com/our-etfs/leveraged-and-inverse/upro), read 2026-12-09 | 3x the daily S&P 500 return: other holding periods differ materially; the study deducts 0.91% a year before launch; the slice holds it 74.7% of the days, and UPRO held had a maximum drawdown of -98.5% in this window |
| IEF | the "off" asset of the slice | 0.15% | US$44.97B on 2026-12-08 | 2002-07-22 | [iShares IEF page](https://www.ishares.com/us/products/239456/ishares-7-10-year-treasury-bond-etf), read 2026-12-09 | effective duration 6.92 years on 2026-12-07: the off episodes in which IEF lost cost the slice 0.36 points a year of log-return in this window; no notice of an index, manager or fee change found on 2026-12-09 |

## Caveats

- **The first run of this study held the T-bills exit and the D0 control as idle cash, contrary to the registration, and was corrected.** `meta.yaml` registered the exit as CASHX (T-bills) and D0 as CASHX (the de-leveraging control); the code put both in the simulator's `CASH` column, which is uninvested money with no interest, and the Sharpe is measured in excess of T-bills, so the exit was understated and D0 was penalised. The independent validation of 2026-12-09 found it; the fix is `affcc26` (both now hold the `TBILL` column, CASHX's level) and the rerun is `a65321f`. What moved, before to after: the T-bills exit's CAGR after tax 13.03% to 13.46%, its maximum drawdown -55.6% to -54.7%, its required gates alone on 2000-2026 3 to 4 of 5 (the bootstrap); H9 did not flip (3 of 5 against SPY for the three exits in both runs); H11 did not flip, with P over T-bills for the 50 / 50 slice at fixed weights 1.000 to 0.997-0.999 and the D0 Sharpe from 80% down to 50% (main window) from a fall of 0.515 to 0.456 to a fall of 0.531 to 0.515; the PBO over the three exits did not change on the base ruler (0.217). The identity with study trend-sleeve/002's cash exit, which failed by 4.3e-3 in the first run, now holds, and that study was refreshed (`245fb91`). No bar was changed and no hypothesis re-tuned.
- **In-sample.** Every number from 2000 to 2026 was seen before the rule was chosen; the slice was selected on this window in studies return-stacking/004 and portfolio/000, so the DSR at the family's n is a floor and the gates are a check of the code and the rule, not a forecast.
- **Simulated series.** SPY before 1993-02, UPRO before 2009-06 and the final portfolio's RSST, GDE, SPMO and AVUV before their launches are simulations or proxies (SPMO's proxy has a monthly correlation of 0.916 with the real fund; the R² of 0.24 is that of the factor regression on the active return, study return-stacking/002); the slice before 1987 is built on SPYSIM and IEFSIM only.
- **USD and the 15% rule, not BRL.** The PTAX conversion, the broker's tax cycle and the 30% US withholding on distributions are not modelled; study portfolio/001 quantifies the part of them that bears on the other legs.
- **The monitoring gates fail on the last twelve and three months** (-15.0% and -21.6% for the slice), by the 2026 drawdown; they are not required and say the slice is in a bad stretch, not that the rule broke.
- **Three registered bars failed** (H2, H3, H7) and one registered identity (the 1962 slice against study return-stacking/004); each is described above and none was adjusted.
- **The trial family** `leveraged-sleeve-signal` (already holding the trials of studies return-stacking/004 and trend-sleeve/000 and the legacy's) takes 30 configurations of this study and 69 legacy trials not rebuilt, n = 1,068,415; the registered DSR reading is at that n, and the n = 3 and n = 30 columns are information next to it.
- **The SPA has little power** on 323 months of differences of a few tenths of a point.
- **GLD, KMLM and DBMF** are only comparisons here and carry no due diligence; the exit asset is study trend-sleeve/002's question.

## Reproduce

```
systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0 --working-directory="$PWD" -E PATH="$PATH" \
  uv run python studies/trend-sleeve/001-sleeve-verification/src/run.py    # about a minute and a quarter, writes results/ and assets/
uv run pytest studies/trend-sleeve/001-sleeve-verification/tests
```

The run reads only the market store (`oq_data.store`) and the registered `meta.yaml`; it loads studies return-stacking/004 and portfolio/000's code from their files (never edited) and reads the numbers it cites from their `summary.json`.

## References

- Hoffstein, Faber and Braun, *Return Stacking*.
- Bailey and Lopez de Prado, the probability of backtest overfitting and the deflated Sharpe ratio.
- Hansen, a test for superior predictive ability; White, a reality check for data snooping.
- Politis and Romano, the stationary bootstrap.
- Studies return-stacking/004, trend-sleeve/000, portfolio/000 and portfolio/001 of this repository; the legacy studies `etf/sleeve-final-verification`, `etf/tat-anatomy`, `etf/rotation-absolute-gates` and `etf/tat-sma200-diversifier`.

<!-- validation: Opus validator, 2 rounds, both keep-draft. Round 1 (fixed in c804597): the diversifier column "P over the slice alone" was the comparison with the managed-futures / gold sub-slice, not with the TAT slice, which inverted the H11 reading (now both are reported); the long episodes counted 21 instead of 14; a drawdown described with the wrong sign; the distance to the turn-on line; the cost-gap and the 1962-identity causes asserted without evidence; the bootstrap interval (99.9%, not 90%); the trial family described as new; unsupported superlatives; the hypotheses table without measures for H2, H7 and H9. Round 2 (fixed after it, not re-validated): the cause of the 0.906 against 0.609 cell (a stronger sub-slice here, Sharpe 0.632 against 0.562), the cash control of the inverse-volatility rows, the conclusion that the 50 / 50 slice is the "one" addition, the exploratory status of the comparison with the TAT and the legacy's part C, "four of five gates" qualified as against zero in 2000-2026, the 2015-16 and Covid whipsaws, the twelve rows against SPY, the lag convention, the R² of SPMO's proxy, the fall that began before the legacy's window ended, the failed 1962 identity in the TL;DR. Publication waits for a third look at those round-2 fixes; the numbers reproduce byte for byte. -->
