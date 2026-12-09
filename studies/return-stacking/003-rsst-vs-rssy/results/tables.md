<!-- data_table -->
| Series | First date | Last date |
|---|---|---|
| RSST | 2023-09-06 | 2026-11-27 |
| RSSY | 2024-05-29 | 2026-11-27 |
| SPY | 1993-01-29 | 2026-11-27 |
| SPYSIM | 1885-03-20 | 2026-11-27 |
| CASHX | 1885-03-20 | 2026-11-27 |
| RSSTSIM | 1999-12-31 | 2026-11-27 |
| GDE | 2022-03-17 | 2026-11-27 |
| GDESIM | 1968-04-01 | 2026-11-27 |
| SPMO | 2015-10-12 | 2026-11-27 |
| AVUV | 2019-09-26 | 2026-11-27 |
| VBRSIM | 1926-07-01 | 2026-11-27 |
| KMLMSIM | 1987-12-31 | 2026-11-27 |
| DBMFSIM | 2000-01-03 | 2026-11-27 |
| IEFSIM | 1962-01-02 | 2026-11-27 |
| ZROZ | 2009-11-04 | 2026-11-27 |
| ZROZSIM | 1962-01-02 | 2026-11-27 |
| NTSX | 2018-08-02 | 2026-11-27 |
| MTUM | 2013-04-18 | 2026-11-27 |
| BTC-USD | 2014-09-17 | 2026-11-27 |
| IBIT | 2024-01-11 | 2026-11-27 |
| GLDSIM | 1968-04-01 | 2026-11-27 |

<!-- live_table -->
| Portfolio | CAGR | Vol | Sharpe | Max DD | Years under water | $10,000 became |
|---|---|---|---|---|---|---|
| RSST100 | 12.70% | 25.1% | 0.44 | -30.8% | 1.20 | 13,472 |
| MIX70_30 | 11.97% | 21.5% | 0.44 | -30.2% | 1.23 | 13,257 |
| MIX50_50 | 11.39% | 19.6% | 0.44 | -29.8% | 1.25 | 13,086 |
| MIX30_70 | 10.74% | 18.3% | 0.43 | -29.4% | 1.30 | 12,895 |
| RSSY100 | 9.63% | 17.6% | 0.38 | -29.6% | 1.67 | 12,575 |
| F5 | 19.27% | 22.3% | 0.72 | -22.5% | 0.35 | 15,518 |
| F5_RSSY10 | 19.01% | 21.2% | 0.74 | -21.9% | 0.35 | 15,436 |
| F5_RSSY17 | 18.81% | 20.4% | 0.75 | -21.5% | 0.35 | 15,370 |
| F5_RSSY25 | 18.59% | 19.6% | 0.76 | -21.1% | 0.36 | 15,300 |
| F5_RSSY35 | 18.28% | 18.7% | 0.77 | -20.5% | 0.34 | 15,201 |
| SPY | 15.35% | 16.8% | 0.69 | -18.7% | 0.35 | 14,285 |

<!-- boot_table -->
| Pair | CAGR gap (pp) | 90% interval (pp) | P(gap > 0) | Sharpe gap | Sharpe 90% interval |
|---|---|---|---|---|---|
| MIX50_50>RSST100 | -1.31 | -10.3 to +7.1 | 0.38 | +0.00 | -0.31 to +0.40 |
| MIX50_50>RSSY100 | +1.77 | -6.8 to +9.8 | 0.66 | +0.06 | -0.40 to +0.46 |
| F5_RSSY17>F5 | -0.46 | -3.8 to +2.6 | 0.39 | +0.03 | -0.08 to +0.16 |
| RSST100>SPY | -2.66 | -14.7 to +12.8 | 0.38 | -0.25 | -0.69 to +0.19 |
| MIX50_50>SPY | -3.97 | -14.8 to +9.3 | 0.30 | -0.25 | -0.73 to +0.32 |

<!-- legs_table -->
| Measure | Value |
|---|---|
| Trend leg: mean a year / volatility / compounded | -0.6% / 13.5% / -3.6% |
| Carry leg: mean a year / volatility / compounded | -5.0% / 12.0% / -13.2% |
| Correlation, weekly (90% interval) | -0.08 (-0.22 to +0.07), 130 weeks |
| Correlation, daily (90% interval) | -0.07 (-0.15 to +0.02) |
| Correlation, monthly | +0.26 (31 months) |
| Rolling 63-session correlation: min / max / share below zero / March-April 2026 mean / latest | -0.54 (2024-10-01) / +0.48 (2026-09-28) / 70% / -0.01 / +0.29 |
| Beta to the S&P 500 by least squares: RSST / RSSY; weekly correlation of the legs with those betas | 1.33 / 0.81; +0.04 |
| Weekly correlation of each leg with the S&P 500 (trend / carry) | +0.45 / -0.25 |

<!-- beta_grid_table -->
| Trend leg subtracts | Carry leg 0.9x | Carry leg 1.0x | Carry leg 1.1x |
|---|---|---|---|
| 0.9x SPY | -0.03 | -0.10 | -0.17 |
| 1.0x SPY | -0.02 | -0.08 | -0.13 |
| 1.1x SPY | -0.00 | -0.05 | -0.08 |

<!-- episodes_table -->
| Episode | Window | S&P 500 | RSST | RSSY | 50/50 | Trend leg | Carry leg | Better leg | 50/50 drawdown shallower than both |
|---|---|---|---|---|---|---|---|---|---|
| E1 | 2024-07-31 to 2024-08-09 | -3.2% | -6.1% | -3.1% | -4.6% | -2.8% | 0.0% | carry | no |
| E2 | 2025-04-02 to 2025-04-08 | -12.1% | -19.0% | -16.9% | -18.0% | -7.6% | -5.4% | carry | no |
| E2r | 2025-04-08 to 2025-05-13 | 18.2% | 20.0% | 15.5% | 17.7% | 1.4% | -2.3% | trend | no |
| E3 | 2024-12-31 to 2025-12-31 | 17.8% | 19.9% | -3.5% | 7.7% | 2.8% | -18.3% | trend | no |
| E4 | 2025-12-31 to 2026-03-31 | -4.3% | -0.2% | 15.9% | 7.8% | 4.5% | 20.8% | carry | no |
| E5 | 2025-05-29 to 2026-05-29 | 29.8% | 56.4% | 48.6% | 53.1% | 21.5% | 13.9% | trend | yes |
| E6 | 2024-05-29 to 2025-05-29 | 13.7% | -8.8% | -13.4% | -11.1% | -19.0% | -24.1% | trend | no |
| E7 | 2024-07-16 to 2024-08-05 | -8.4% | -17.4% | -6.9% | -12.3% | -9.7% | 1.5% | carry | no |
| E8 | 2025-02-19 to 2025-04-08 | -18.7% | -29.0% | -23.6% | -26.4% | -12.1% | -6.0% | carry | no |
| E9 | 2026-01-27 to 2026-03-30 | -8.9% | -10.8% | 10.9% | -0.3% | -2.0% | 21.4% | carry | no |
| E10 | 2026-10-06 to 2026-11-20 | -11.4% | -16.6% | -12.5% | -14.6% | -5.7% | -1.4% | carry | no |

<!-- claims_table -->
| Claim | What the issuer says | Data | Verdict |
|---|---|---|---|
| A1 | RSST +57.06% and RSSY +48.48% in the 12 months to 2026-05-29, each more than 18 points above the S&P 500 (about +29.8%) | RSST 56.4%, RSSY 48.6%, S&P 500 29.8% | confirmed |
| A2 | the trend and carry overlays have low correlation, and turned negative during the Iran war | weekly -0.08 (-0.22 to +0.07); rolling March-April 2026 mean -0.01 | confirmed |
| A3 | carry has low correlation to stocks and positive returns in prolonged equity drawdowns | correlation with the S&P 500 -0.25; carry leg positive in 3 of 6 episodes | not confirmed |
| A4 | in the 12 months to May 2026 the 50/50 (rebalanced yearly) had less volatility and a smaller maximum drawdown than each fund | max drawdown 50/50 -6.9%, RSST -11.7%, RSSY -7.4%; vol 15.8%, 22.2%, 13.3% | confirmed |
| A5 | in the 12 months to May 2025 both overlays did badly at the same time, with zero correlation | E6 legs: trend -19.0%, carry -24.1%; 50/50 -11.1% against the S&P 500 13.7%; weekly correlation -0.00 | confirmed |
| A6 | carry was net short equities from July 2025 to March 2026 while trend was long | weekly beta: carry -0.47, trend +0.89 | confirmed |
| A7 | the carry leg was 'frustrating, arguably disappointing' from launch to the end of 2025 | carry leg to 2025-12-31 -26.8% | confirmed |
| A8 | combined, trend and carry are 'more robust' than either alone | Sharpe gap of the 50/50 against RSST +0.00 (90% -0.31 to +0.40) | not confirmed |

<!-- live_variants_table -->
| Variant | RSST100 CAGR | MIX50_50 CAGR | RSSY100 CAGR | F5 CAGR | F5_RSSY17 CAGR | 50/50 CAGR below RSST |
|---|---|---|---|---|---|---|
| base | 12.7% | 11.4% | 9.6% | 19.3% | 18.8% | yes |
| no_cost | 12.7% | 11.4% | 9.6% | 19.3% | 18.8% | yes |
| cost_2x | 12.7% | 11.4% | 9.6% | 19.2% | 18.8% | yes |
| cost_3x | 12.7% | 11.4% | 9.6% | 19.2% | 18.8% | yes |
| d_plus_1 | 12.7% | 11.4% | 9.6% | 19.2% | 18.7% | yes |
| yearly | 12.7% | 11.5% | 9.6% | 19.6% | 19.5% | yes |

<!-- f5_table -->
| Slice | RSST / RSSY in the slot | CAGR | Vol | Sharpe | Max DD |
|---|---|---|---|---|---|
| F5 | 35 / 0 | 19.27% | 22.3% | 0.72 | -22.5% |
| F5_RSSY10 | 25 / 10 | 19.01% | 21.2% | 0.74 | -21.9% |
| F5_RSSY17 | 17.5 / 17.5 | 18.81% | 20.4% | 0.75 | -21.5% |
| F5_RSSY25 | 10 / 25 | 18.59% | 19.6% | 0.76 | -21.1% |
| F5_RSSY35 | 0 / 35 | 18.28% | 18.7% | 0.77 | -20.5% |

<!-- calendar_table -->
| Year | SPY | RSST100 | MIX50_50 | RSSY100 |
|---|---|---|---|---|
| 2024 | 12.5% | -0.5% | 0.3% | 1.1% |
| 2025 | 17.8% | 19.9% | 7.7% | -3.5% |
| 2026 | 7.7% | 13.0% | 21.2% | 29.0% |

<!-- telltale_table -->
| Fund | Years | Windows | Share > 1 | P10 ratio | Median ratio | Worst | Note |
|---|---|---:|---|---|---|---|---|
| RSST100 | 1 | 250 | 0.97 | 1.03 | 1.14 | 0.99 | — |
| RSST100 | 2 | — | — | — | — | — | 628 common sessions (warmup 126) do not cover one window of 2 years (504 returns) |
| MIX50_50 | 1 | 250 | 0.78 | 0.93 | 1.15 | 0.90 | — |
| MIX50_50 | 2 | — | — | — | — | — | 628 common sessions (warmup 126) do not cover one window of 2 years (504 returns) |
| RSSY100 | 1 | 250 | 0.74 | 0.84 | 1.13 | 0.81 | — |
| RSSY100 | 2 | — | — | — | — | — | 628 common sessions (warmup 126) do not cover one window of 2 years (504 returns) |

<!-- mu_table -->
| RSST assumption | Isolated, median rule | Isolated, P >= 0.95 | F5 slice, median rule (tax) | F5 slice, P >= 0.95 | Closed form | Trend premium before the fee | Break-even Sharpe |
|---|---|---|---|---|---|---|---|
| RSST 2 points below its simulation (planning case) | 1.43% | 1.79% | 1.71% | 1.99% | 1.39% | 3.01% | 0.12 |
| RSST as simulated | 3.43% | 3.79% | 3.73% | 3.99% | 3.39% | 5.01% | 0.29 |

<!-- scenarios_table -->
| Premium scenario | RSST100 CAGR (median) | MIX50_50 CAGR (median) | RSSY100 CAGR (median) | Sharpe RSST / 50-50 / RSSY | Max DD RSST / 50-50 / RSSY |
|---|---|---|---|---|---|
| aqr_2016 (-0.68%) | 9.4% | 8.3% | 6.4% | 0.42 / 0.41 / 0.32 | -48.8% / -47.6% / -52.9% |
| zero (0.00%) | 9.4% | 8.7% | 7.1% | 0.42 / 0.43 / 0.36 | -48.8% / -47.3% / -51.9% |
| aqr_2000 (3.22%) | 9.4% | 10.4% | 10.6% | 0.42 / 0.51 / 0.53 | -48.8% / -46.0% / -48.5% |
| aqr_1926 (5.32%) | 9.4% | 11.6% | 13.0% | 0.42 / 0.57 / 0.64 | -48.8% / -45.2% / -46.5% |
| S&P 500 over the same days | 8.1% | — | — | 0.40 | -55.1% |

<!-- slice_scenarios_table -->
| Scenario | Slice | F5 CAGR after tax (median) | Slice CAGR | Gain (pp) | P(beats F5) |
|---|---|---|---|---|---|
| aqr_2016 | F5_RSSY10 | 11.04% | 10.79% | -0.25 | 0.00 |
| aqr_2016 | F5_RSSY17 | 11.04% | 10.59% | -0.44 | 0.00 |
| aqr_2016 | F5_RSSY25 | 11.04% | 10.39% | -0.65 | 0.00 |
| aqr_2016 | F5_RSSY35 | 11.04% | 10.09% | -0.95 | 0.00 |
| zero | F5_RSSY10 | 11.04% | 10.86% | -0.17 | 0.00 |
| zero | F5_RSSY17 | 11.04% | 10.72% | -0.32 | 0.00 |
| zero | F5_RSSY25 | 11.04% | 10.56% | -0.47 | 0.00 |
| zero | F5_RSSY35 | 11.04% | 10.34% | -0.69 | 0.00 |
| aqr_2000 | F5_RSSY10 | 11.04% | 11.20% | +0.17 | 1.00 |
| aqr_2000 | F5_RSSY17 | 11.04% | 11.32% | +0.28 | 1.00 |
| aqr_2000 | F5_RSSY25 | 11.04% | 11.42% | +0.39 | 1.00 |
| aqr_2000 | F5_RSSY35 | 11.04% | 11.54% | +0.51 | 1.00 |
| aqr_1926 | F5_RSSY10 | 11.04% | 11.43% | +0.40 | 1.00 |
| aqr_1926 | F5_RSSY17 | 11.04% | 11.72% | +0.68 | 1.00 |
| aqr_1926 | F5_RSSY25 | 11.04% | 11.99% | +0.96 | 1.00 |
| aqr_1926 | F5_RSSY35 | 11.04% | 12.35% | +1.31 | 1.00 |

<!-- sens_table -->
| Sensitivity | mu* with RSST 2 points below | mu* with RSST as simulated |
|---|---|---|
| normal_noise | 1.44% | 3.44% |
| correlation_stress | 1.43% | 3.43% |
| window_2010 | 0.26% | 2.26% |
| no_cost (RSST 2 points below) | 1.41% | — |
| cost_2x (RSST 2 points below) | 1.45% | — |
| cost_3x (RSST 2 points below) | 1.47% | — |
| d_plus_1 (RSST 2 points below) | 1.36% | — |
| yearly (RSST 2 points below) | 1.61% | — |
| slice_pre_tax (RSST 2 points below) | 1.65% | — |

<!-- decision_table -->
| Condition | Value | Holds |
|---|---|---|
| 1. F5_RSSY17 beats F5 in at least 95% of paths at the AQR 2000+ premium | P = 1.00 (median gain +0.28 pp) | yes |
| 2. median gain at a zero premium is at least zero | -0.32 pp | no |
| 3. the 90% interval of the weekly correlation of the legs stays below 0.50 | upper end +0.07 | yes |
| Verdict | keep_rsst | — |

<!-- proxy_table -->
| Candidate | Months | Monthly correlation | Gap in the mean (pp a year) | Tracking error | 2025: candidate / real | Jan-Feb 2026: candidate / real | Passes 0.70 |
|---|---:|---|---|---|---|---|---|
| C0 | 21 | 0.14 | +12.0 | 14.8% | -9.6% / -18.3% | 5.2% / 7.9% | no |
| C1 | 21 | 0.11 | +9.2 | 18.6% | -15.5% / -18.3% | 4.7% / 7.9% | no |
| AQR premium (scaled to 10% vol) 1926+ / 2000+ / 2016-11+ | — | — | — | — | 5.32% / 3.22% / -0.68% | — | — |

<!-- gates_table -->
| Window | Series | PBO | DSR p (family n) | Walk-forward | Passes | Required five pass |
|---|---|---|---|---|---|---|
| live | RSST100 | 0.505 | 0.899 | 6/8 | walk_forward, cost_stress, oos_block | no |
| live | MIX50_50 | 0.505 | 0.887 | 5/8 | cost_stress, oos_block | no |
| live | RSSY100 | 0.505 | 0.899 | 5/8 | cost_stress, oos_block | no |
| live | F5 | 0.505 | 0.793 | 6/8 | walk_forward, cost_stress, oos_block | no |
| live | F5_RSSY17 | 0.505 | 0.772 | 6/8 | walk_forward, cost_stress, oos_block | no |
| long | RSST100 | 0.083 | 0.351 | 6/8 | pbo, walk_forward, bootstrap, cost_stress, oos_block | no |
| long | F5 | 0.083 | 0.123 | 7/8 | pbo, walk_forward, bootstrap, cost_stress, oos_block | no |

<!-- parity_table -->
| Cell | Post | Rebuilt | Tolerance | Label |
|---|---|---|---|---|
| live CAGR RSST100 | 0.1340 | 0.1341 | 0.005 | within |
| live CAGR MIX50_50 | 0.1150 | 0.1152 | 0.005 | within |
| live CAGR RSSY100 | 0.0920 | 0.0919 | 0.005 | within |
| live CAGR SPY | 0.1570 | 0.1580 | 0.005 | within |
| live Sharpe MIX50_50 | 0.4500 | 0.4501 | 0.05 | within |
| live Sharpe RSST100 | 0.4700 | 0.4677 | 0.05 | within |
| live growth of $10k SPY (thousands) | 14.3000 | 14.3657 | 0.01 | outside |
| live growth of $10k RSST100 (thousands) | 13.6000 | 13.6364 | 0.01 | outside |
| live growth of $10k MIX50_50 (thousands) | 13.1000 | 13.0841 | 0.01 | outside |
| live growth of $10k RSSY100 (thousands) | 12.4000 | 12.4176 | 0.01 | outside |
| weekly correlation of the legs | -0.0600 | -0.0666 | 0.05 | within |
| ... interval low | -0.2100 | -0.2162 | 0.05 | within |
| ... interval high | 0.0900 | 0.0837 | 0.05 | within |
| carry leg a year | -0.0560 | -0.0571 | 0.01 | within |
| trend leg a year | -0.0020 | -0.0032 | 0.01 | within |
| rolling 63 min | -0.5400 | -0.5394 | 0.05 | within |
| rolling 63 max | 0.4800 | 0.4817 | 0.05 | within |
| rolling 63 share below zero | 0.7000 | 0.7061 | 0.05 | within |
| rolling 63 mean Mar-Apr 2026 | -0.0100 | -0.0085 | 0.05 | within |
| beta OLS RSST | 1.3600 | 1.3622 | 0.05 | within |
| beta OLS RSSY | 0.8100 | 0.8159 | 0.05 | within |
| weekly correlation with OLS betas | 0.0500 | 0.0421 | 0.05 | within |
| A1 RSST | 0.5640 | 0.5641 | 0.01 | within |
| A1 RSSY | 0.4860 | 0.4859 | 0.01 | within |
| A1 SPY | 0.2970 | 0.2980 | 0.01 | within |
| A3 correlation carry with SPY | -0.2200 | -0.2245 | 0.05 | within |
| A4 max drawdown MIX50_50 | -0.0690 | -0.0693 | 0.02 | within |
| A4 max drawdown RSST | -0.1170 | -0.1171 | 0.02 | within |
| A4 max drawdown RSSY | -0.0740 | -0.0736 | 0.02 | within |
| A5 E6 trend | -0.1890 | -0.1896 | 0.01 | within |
| A5 E6 carry | -0.2400 | -0.2409 | 0.01 | within |
| A5 E6 mix | -0.1110 | -0.1108 | 0.01 | within |
| A5 E6 spy | 0.1360 | 0.1369 | 0.01 | within |
| A6 beta carry | -0.5300 | -0.4734 | 0.05 | outside |
| A6 beta trend | 0.8000 | 0.8878 | 0.05 | outside |
| A7 carry leg to 2025-12-31 | -0.2670 | -0.2682 | 0.01 | within |
| A8 Sharpe difference diff | -0.0200 | -0.0176 | 0.05 | within |
| A8 Sharpe difference low | -0.3300 | -0.3329 | 0.05 | within |
| A8 Sharpe difference high | 0.3900 | 0.3885 | 0.05 | within |
| E1 trend leg | -0.0280 | -0.0284 | 0.01 | within |
| E1 carry leg | 0.0010 | 0.0004 | 0.01 | within |
| E2 trend leg | -0.0760 | -0.0757 | 0.01 | within |
| E2 carry leg | -0.0540 | -0.0541 | 0.01 | within |
| E2r trend leg | 0.0140 | 0.0136 | 0.01 | within |
| E2r carry leg | -0.0230 | -0.0231 | 0.01 | within |
| E3 trend leg | 0.0280 | 0.0275 | 0.01 | within |
| E3 carry leg | -0.1820 | -0.1826 | 0.01 | within |
| E4 trend leg | 0.0460 | 0.0455 | 0.01 | within |
| E4 carry leg | 0.2080 | 0.2082 | 0.01 | within |
| E5 trend leg | 0.2170 | 0.2151 | 0.01 | within |
| E5 carry leg | 0.1400 | 0.1390 | 0.01 | within |
| E6 trend leg | -0.1890 | -0.1896 | 0.01 | within |
| E6 carry leg | -0.2400 | -0.2409 | 0.01 | within |
| E7 trend leg | -0.0960 | -0.0966 | 0.01 | within |
| E7 carry leg | 0.0150 | 0.0150 | 0.01 | within |
| E8 trend leg | -0.1210 | -0.1212 | 0.01 | within |
| E8 carry leg | -0.0600 | -0.0601 | 0.01 | within |
| E9 trend leg | -0.0200 | -0.0201 | 0.01 | within |
| E9 carry leg | 0.2140 | 0.2137 | 0.01 | within |
| F5 vol | 0.2180 | 0.2183 | 0.01 | within |
| F5 max drawdown | -0.2250 | -0.2249 | 0.02 | within |
| F5 CAGR | 0.2070 | 0.2067 | 0.005 | within |
| F5 Sharpe | 0.7800 | 0.7849 | 0.05 | within |
| F5_RSSY17 vol | 0.1990 | 0.1986 | 0.01 | within |
| F5_RSSY17 max drawdown | -0.2150 | -0.2147 | 0.02 | within |
| F5_RSSY17 CAGR | 0.2000 | 0.2000 | 0.005 | within |
| F5_RSSY17 Sharpe | 0.8100 | 0.8134 | 0.05 | within |
| beta_S | -0.2000 | -0.2069 | 0.05 | within |
| beta_T | 0.0500 | 0.0474 | 0.05 | within |
| carry leg volatility a year | 0.1200 | 0.1199 | 0.01 | within |
| mu* isolated_h2 (median rule, post window) | 0.0160 | 0.0155 | 0.003 | within |
| mu* isolated_h0 (median rule, post window) | 0.0360 | 0.0355 | 0.003 | within |
| mu* f5_h2 (median rule, post window) | 0.0190 | 0.0183 | 0.003 | within |
| mu* f5_h0 (median rule, post window) | 0.0390 | 0.0384 | 0.003 | within |
| mu* isolated_h2 (P>=0.95, post window) | 0.0200 | 0.0197 | 0.003 | within |
| mu* isolated_h0 (P>=0.95, post window) | 0.0400 | 0.0397 | 0.003 | within |
| mu* f5_h2 (P>=0.95, post window) | 0.0240 | 0.0232 | 0.003 | within |
| mu* f5_h0 (P>=0.95, post window) | 0.0440 | 0.0435 | 0.003 | within |
| closed form mu* h2 | 0.0150 | 0.0151 | 0.003 | within |
| closed form mu* h0 | 0.0350 | 0.0351 | 0.003 | within |
| trend premium before fee h2 | 0.0310 | 0.0312 | 0.003 | within |
| trend premium before fee h0 | 0.0510 | 0.0512 | 0.003 | within |
| AQR premium aqr_1926 | 0.0530 | 0.0532 | 0.003 | within |
| AQR premium aqr_2000 | 0.0320 | 0.0322 | 0.003 | within |
| AQR premium aqr_2016 | -0.0070 | -0.0068 | 0.003 | within |
| mu* 2010+ h2 | 0.0060 | 0.0026 | 0.003 | outside |
| rule c1 P | 1.0000 | 1.0000 | 0.05 | within |
| rule c1 median gain | 0.0025 | 0.0028 | 0.005 | within |
| rule c2 gain | -0.0035 | -0.0032 | 0.005 | within |
| rule c3 upper | 0.0900 | 0.0716 | 0.05 | within |
