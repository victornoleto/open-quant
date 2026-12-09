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

H1 pass, H2 fail

<!-- t_data -->
| series | from | sessions | daily correlation | annualised difference (sim - real) | passes |
|---|---|---:|---|---|---|
| SPY | 1993-02-01 | 8515 | 1.000000 | +0.104 pp | pass |
| UPRO | 2009-06-26 | 4383 | 1.000000 | +0.001 pp | pass |
| IEF | 2002-07-29 | 6124 | 1.000000 | -0.000 pp | pass |
| IEF_2004 | 2004-01-05 | 5762 | 1.000000 | -0.000 pp | pass |

<!-- t_price -->
| measure | value |
|---|---|
| days in the same state | 97.0% |
| switches, signal on the price / on total return | 59 / 49 |
| FINAL CAGR after tax, total return / price | 13.56% / 13.01% |
| difference | -0.55 pp |
| state at 2026-11-27, total return | OFF (IEF): close / SMA200 = 0.9967; on above +2% (+2.34% from the close), off at or below -2% (-1.68% from the close) |
| state at 2026-11-27, price only | OFF (IEF): close / SMA200 = 0.9932; on above +2% (+2.70% from the close), off at or below -2% (-1.32% from the close) |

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

<!-- t_anatomy -->
| window | gross log-return a year | long on episodes | whipsaws | time off (IEF) | tax | on / off episodes | whipsaws (count) | median give-back | share of days on UPRO |
|---|---|---|---|---|---|---|---:|---|---|
| 2000-2026 (1999-12-31 to 2026-11-27) | 15.9% | 18.2% | -4.2% | 1.9% | -1.9% | 21 / 22 | 7 | -24% | 74.7% |
| 1988-2026 (1987-12-31 to 2026-11-27) | 17.2% | 19.1% | -3.6% | 1.8% | -1.8% | 28 / 29 | 9 | -25% | 78.2% |
| 1962-1999 (1962-01-02 to 1999-12-31) | 13.5% | 13.5% | -2.4% | 2.4% | -1.4% | 25 / 25 | 6 | -27% | 75.5% |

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

<!-- t_slice -->
| series | CAGR before tax | CAGR after tax | max drawdown | Sharpe | growth of $10,000 |
|---|---|---|---|---|---|
| slice, exit IEF | 17.20% | 15.00% | -58.5% | 0.54 | 429,550 |
| slice, exit gold | 19.10% | 16.74% | -54.7% | 0.58 | 643,626 |
| slice, exit T-bills | 15.51% | 13.46% | -54.7% | 0.50 | 298,680 |
| SPY | — | 8.11% | -55.1% | 0.46 | — |
| UPRO held | — | 5.41% | -98.5% | 0.32 | — |

SPY and UPRO held are buy-and-hold with no tax. Switches a year 1.52; share of days on UPRO 74.7%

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

Reality Check p 0.552, SPA p 0.111, best variant HUNT_H7 (14 variants, 323 months, 5,000 resamples)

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

<!-- t_parity -->
| step | cell | legacy | rebuilt | tolerance | within |
|---|---|---|---|---|---|
| sfv A2-A3 | band against the independent loop: days of difference | 0.0000 | 0.0000 | 2.0000 | yes |
| sfv A2-A3 | look-ahead cuts that pass (of 20) | 20.0000 | 20.0000 | 2.0000 | yes |
| sfv A4 | SPY: correlation of daily returns | 1.0000 | 1.0000 | 0.0010 | yes |
| sfv A4 | SPY: annualised difference | 0.0011 | 0.0010 | 0.0020 | yes |
| sfv A4 | UPRO: correlation of daily returns | 1.0000 | 1.0000 | 0.0010 | yes |
| sfv A4 | UPRO: annualised difference | 0.0000 | 0.0000 | 0.0020 | yes |
| sfv A4 | IEF: correlation of daily returns | 0.9985 | 1.0000 | 0.0010 | no |
| sfv A4 | IEF: annualised difference | -0.0013 | -0.0000 | 0.0020 | yes |
| sfv A5 | share of days in the same state | 0.9700 | 0.9701 | 0.0500 | yes |
| sfv A5 | switches, signal on the price | 58.0000 | 59.0000 | 2.0000 | yes |
| sfv A5 | switches, signal on total return | 48.0000 | 49.0000 | 2.0000 | yes |
| sfv A5 | FINAL CAGR after tax, signal on the price | 0.1375 | 0.1379 | 0.0050 | yes |
| sfv A5 | FINAL CAGR after tax, signal on total return | 0.1421 | 0.1425 | 0.0050 | yes |
| sfv A5 | difference of the two | -0.0046 | -0.0046 | 0.0020 | yes |
| sfv M1 | FINAL CAGR after tax | 0.1421 | 0.1425 | 0.0050 | yes |
| sfv M1 | FINAL max drawdown | -0.4050 | -0.4047 | 0.0200 | yes |
| tat-anatomy main | total_gross | 0.1564 | 0.1541 | 0.0100 | yes |
| tat-anatomy main | on_trend | 0.1792 | 0.1775 | 0.0100 | yes |
| tat-anatomy main | on_whipsaw | -0.0418 | -0.0419 | 0.0100 | yes |
| tat-anatomy main | off | 0.0189 | 0.0185 | 0.0100 | yes |
| tat-anatomy main | tax | -0.0184 | -0.0190 | 0.0100 | yes |
| tat-anatomy main | n_on | 21.0000 | 21.0000 | 2.0000 | yes |
| tat-anatomy main | n_off | 20.0000 | 21.0000 | 2.0000 | yes |
| tat-anatomy main | n_whipsaw | 7.0000 | 7.0000 | 2.0000 | yes |
| tat-anatomy main | giveback_median | -0.2499 | -0.2504 | 0.0500 | yes |
| tat-anatomy main | missed_rebound_median_spy | 0.1216 | 0.1215 | 0.0500 | yes |
| tat-anatomy main | time_on | 0.7474 | 0.7472 | 0.0500 | yes |
| tat-anatomy long | total_gross | 0.1731 | 0.1693 | 0.0100 | yes |
| tat-anatomy long | on_trend | 0.1917 | 0.1880 | 0.0100 | yes |
| tat-anatomy long | on_whipsaw | -0.0363 | -0.0364 | 0.0100 | yes |
| tat-anatomy long | off | 0.0178 | 0.0177 | 0.0100 | yes |
| tat-anatomy long | tax | -0.0192 | -0.0182 | 0.0100 | yes |
| tat-anatomy long | n_on | 28.0000 | 28.0000 | 2.0000 | yes |
| tat-anatomy long | n_off | 28.0000 | 28.0000 | 2.0000 | yes |
| tat-anatomy long | n_whipsaw | 9.0000 | 9.0000 | 2.0000 | yes |
| tat-anatomy long | giveback_median | -0.2519 | -0.2522 | 0.0500 | yes |
| tat-anatomy long | missed_rebound_median_spy | 0.1101 | 0.1101 | 0.0500 | yes |
| tat-anatomy long | time_on | 0.7825 | 0.7824 | 0.0500 | yes |
| tat-anatomy long | drawdowns of 20% or more | 26.0000 | 26.0000 | 2.0000 | yes |
| tat-anatomy long | of them with no change of state | 15.0000 | 15.0000 | 2.0000 | yes |
| rotation-absolute-gates S2 | SLICE_IEF: CAGR after tax | 0.1600 | 0.1598 | 0.0050 | yes |
| rotation-absolute-gates S2 | SLICE_IEF: max drawdown | -0.5849 | -0.5846 | 0.0200 | yes |
| rotation-absolute-gates S2 | SLICE_IEF: Sharpe | 0.5665 | 0.5664 | 0.0500 | yes |
| rotation-absolute-gates S2 | SLICE_GLD: CAGR after tax | 0.1769 | 0.1773 | 0.0050 | yes |
| rotation-absolute-gates S2 | SLICE_GLD: max drawdown | -0.5474 | -0.5472 | 0.0200 | yes |
| rotation-absolute-gates S2 | SLICE_GLD: Sharpe | 0.6075 | 0.6092 | 0.0500 | yes |
| rotation-absolute-gates S2 | SLICE_CASH: CAGR after tax | 0.1448 | 0.1442 | 0.0050 | yes |
| rotation-absolute-gates S2 | SLICE_CASH: max drawdown | -0.5459 | -0.5467 | 0.0200 | yes |
| rotation-absolute-gates S2 | SLICE_CASH: Sharpe | 0.5254 | 0.5239 | 0.0500 | yes |
| rotation-absolute-gates S2 | SPY: CAGR | 0.0834 | 0.0834 | 0.0050 | yes |
| rotation-absolute-gates S2 | SPY: max drawdown | -0.5514 | -0.5514 | 0.0200 | yes |
| rotation-absolute-gates S2 | SLICE_IEF: gates passed, absolute (of 7) | 6.0000 | 6.0000 | 1.0000 | yes |
| rotation-absolute-gates S2 | SLICE_IEF: gates passed, against SPY (of 7) | 3.0000 | 4.0000 | 1.0000 | yes |
| rotation-absolute-gates S2 | SLICE_GLD: gates passed, absolute (of 7) | 6.0000 | 6.0000 | 1.0000 | yes |
| rotation-absolute-gates S2 | SLICE_GLD: gates passed, against SPY (of 7) | 3.0000 | 4.0000 | 1.0000 | yes |
| rotation-absolute-gates S2 | SLICE_CASH: gates passed, absolute (of 7) | 6.0000 | 6.0000 | 1.0000 | yes |
| rotation-absolute-gates S2 | SLICE_CASH: gates passed, against SPY (of 7) | 3.0000 | 4.0000 | 1.0000 | yes |
| tat-sma200-diversifier A | slice alone 1986 to 2026-09 CAGR after tax | 0.1603 | 0.1565 | 0.0050 | yes |
| tat-sma200-diversifier A | slice alone, gross: CAGR | 0.1693 | 0.1666 | 0.0050 | yes |
| tat-sma200-diversifier A | slice alone, gross: max drawdown | -0.5500 | -0.5500 | 0.0200 | yes |
| tat-sma200-diversifier A | slice alone, gross: Sharpe | 0.6131 | 0.5841 | 0.0500 | yes |
| tat-sma200-diversifier A | slice alone, old tax mode: CAGR | 0.1459 | 0.1447 | 0.0050 | yes |
| tat-sma200-diversifier A | slice alone, old tax mode: max drawdown | -0.5849 | -0.5846 | 0.0200 | yes |
| tat-sma200-diversifier A | slice alone, old tax mode: Sharpe | 0.5467 | 0.5224 | 0.0500 | yes |
| tat-sma200-diversifier A | first session on the new asset, lag0 (legacy s+1) | 1.0000 | 1.0000 | 2.0000 | yes |
| tat-sma200-diversifier A | first session on the new asset, lag1 (legacy s+2) | 2.0000 | 2.0000 | 2.0000 | yes |
| tat-sma200-diversifier A | first session on the new asset, lag2 (legacy s+3) | 3.0000 | 3.0000 | 2.0000 | yes |
| tat-sma200-diversifier B | TAT alone: Sharpe (ruler S, main window) | 0.5522 | 0.5224 | 0.0500 | yes |
| tat-sma200-diversifier B | combinations: lowest Sharpe | 0.6000 | 0.5457 | 0.0500 | no |
| tat-sma200-diversifier B | combinations: highest Sharpe | 0.7000 | 0.6553 | 0.0500 | yes |
| tat-sma200-diversifier B | P over cash at the same weight, managed futures and gold, fixed weights: lowest | 0.9890 | 0.9962 | 0.1000 | yes |
| tat-sma200-diversifier B | P over cash at the same weight, managed futures and gold, fixed weights: highest | 0.9950 | 0.9984 | 0.1000 | yes |
| tat-sma200-diversifier B | P over cash, inverse volatility, managed futures and gold | 0.9470 | 0.8880 | 0.1000 | yes |
| tat-sma200-diversifier B | P over the slice alone, inverse volatility, managed futures and gold | 0.9060 | 0.6088 | 0.1000 | no |

<!-- t_cited -->
| study | key | value | source |
|---|---|---|---|
| d013 | ief_cagr | 0.1558 | studies/return-stacking/004-return-stacking-part2/results/summary.json#sleeve.ief.cagr |
| d013 | ief_mdd | -0.7934 | studies/return-stacking/004-return-stacking-part2/results/summary.json#sleeve.ief.max_drawdown |
| d013 | tbills_cagr | 0.1434 | studies/return-stacking/004-return-stacking-part2/results/summary.json#sleeve.tbills.cagr |
| d013 | switches_per_year | 1.3713 | studies/return-stacking/004-return-stacking-part2/results/summary.json#sleeve.ief.switches_per_year |
| d015 | final_cagr | 0.1356 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.cagr |
| d015 | final_mdd | -0.4047 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.max_drawdown |
| d015 | spy_cagr | 0.0811 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.cagr |
| d015 | spy_mdd | -0.5514 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.max_drawdown |

<!-- t_identities -->
| identity | this study | cited | abs diff |
|---|---|---|---|
| FINAL_cagr | 0.135557 | 0.135557 | 0.00e+00 |
| FINAL_mdd | -0.404712 | -0.404712 | 0.00e+00 |
| SPY_cagr | 0.081060 | 0.081060 | 0.00e+00 |
| SLICE_IEF_cagr_1962 | 0.155726 | 0.155841 | 1.14e-04 |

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
