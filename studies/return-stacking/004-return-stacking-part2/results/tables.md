<!-- t_parity -->
| step | cells | within the tolerance | outside |
|---|---:|---:|---:|
| 9 | 27 | 27 | 0 |
| 11 | 26 | 14 | 12 |
| 12 | 33 | 33 | 0 |
| 13 | 2 | 1 | 1 |
| 14 | 55 | 46 | 9 |
| 15 | 120 | 120 | 0 |
| 16 | 86 | 78 | 8 |
| final | 9 | 7 | 2 |
| all | 358 | 326 | 32 |

<!-- t_parity_outside -->
| step | cell | post | rebuilt | tolerance |
|---|---|---|---|---|
| 11 | REF CAGR | 0.136 | 0.1398 | 0.003 |
| 11 | REF 2000-02 depth | -0.34 | -0.311 | 0.02 |
| 11 | REF odds worse DD | 0.12 | 0.178 | 0.05 |
| 11 | UPRO_FIXED x SPY | 2.16 | 2.056 | 0.05 |
| 11 | TQQQ_FIXED x SPY | 3.01 | 2.771 | 0.05 |
| 11 | UPRO_SMA x SPY | 2.16 | 2.048 | 0.05 |
| 11 | UPRO_SMA 2000-02 depth | -0.35 | -0.2852 | 0.02 |
| 11 | UPRO_SMA odds worse DD | 0.08 | 0.2555 | 0.05 |
| 11 | TQQQ_SMA x SPY | 2.65 | 2.473 | 0.05 |
| 11 | TQQQ_SMA CAGR | 0.158 | 0.1624 | 0.003 |
| 11 | TQQQ_SMA 2000-02 depth | -0.46 | -0.3084 | 0.02 |
| 11 | TQQQ_SMA odds worse DD | 0.26 | 0.445 | 0.05 |
| 13 | JPFP trend-leg correlation, first 22 weeks | 0.24 | 0.4376 | 0.1 |
| 14 | UPRO10_ZROZ10 ends ahead of SPY | 0.98 | 0.9086 | 0.05 |
| 14 | SPMO20 CAGR before tax | 0.133 | 0.141 | 0.003 |
| 14 | SPMO20 CAGR after tax | 0.125 | 0.1332 | 0.003 |
| 14 | SPMO20 x SPY | 1.62 | 1.695 | 0.05 |
| 14 | SPMO20 ends ahead of SPY | 0.95 | 0.8922 | 0.05 |
| 14 | SSO21 ends ahead of SPY | 0.94 | 0.8409 | 0.05 |
| 14 | NOB ends ahead of SPY | 0.93 | 0.8131 | 0.05 |
| 14 | UPRO_SMA x SPY | 1.85 | 1.777 | 0.05 |
| 14 | UPRO_SMA ends ahead of SPY | 0.97 | 0.8994 | 0.05 |
| 16 | sma x SPY | 1.85 | 1.777 | 0.05 |
| 16 | sma_1 x SPY | 1.93 | 1.857 | 0.05 |
| 16 | sma_2 x SPY | 2.09 | 1.995 | 0.05 |
| 16 | sma_3 x SPY | 2.08 | 1.987 | 0.05 |
| 16 | sma_5 x SPY | 2 | 1.923 | 0.05 |
| 16 | ema_5 x SPY | 2.16 | 2.054 | 0.05 |
| 16 | closes3 x SPY | 2 | 1.918 | 0.05 |
| 16 | month_end x SPY | 2.02 | 1.941 | 0.05 |
| final | corrected x SPY | 2.08 | 1.989 | 0.05 |
| final | ends ahead of SPY (share of windows), with the bug | 0.98 | 0.9117 | 0.05 |

<!-- t_step9 -->
| phase | SCV | QQQ | SPY |
|---|---|---|---|
| Dot-com boom (Dec 94 - Mar 00), per year | 18.2% | 61.5% | 28.3% |
| Dot-com crash (Mar 00 - Oct 02), total | -8.1% | -82.9% | -47.4% |
| FAANG (2013-2021), per year | 14.3% | 23.4% | 16.6% |
| 2022, total | -4.9% | -32.6% | -18.1% |
| AI (2023 - May 26), per year | 16.9% | 35.6% | 23.8% |
| 2000 - May 26, per year | 11.5% | 8.9% | 8.4% |

<!-- t_step9b -->
| portfolio | CAGR | Max DD | Sharpe |
|---|---|---|---|
| 50 RSST / 25 UPRO / 25 ZROZ | 11.3% | -58% | 0.54 |
| SPY | 8.3% | -55% | 0.48 |

<!-- t_step9c -->
| window | SPY | mixes (min - max) |
|---|---|---|
| 2000-2019 | 6.1% | 10.8% - 11.6% |
| 2010-2019 | 13.5% | 14.4% - 14.9% |
| 10-year windows ending by 2019 (121), NOB | — | beat SPY in 100% |
| 10-year windows ending by 2019 (121), EVEN | — | beat SPY in 100% |
| 10-year windows ending by 2019 (121), HALF | — | beat SPY in 100% |
| 10-year windows ending by 2019 (121), R40G60 | — | beat SPY in 100% |

<!-- t_step11 -->
| portfolio (RSST 40 / GDE 40 / 20% of ...) | x SPY | CAGR | Max DD | 2000-02 depth | odds of a worse DD than SPY | Sharpe |
|---|---|---|---|---|---|---|
| AVUV 10 / SPMO 10 (reference) | 1.83 | 13.4% | -46% | -31% | 18% | 0.62 |
| UPRO, fixed | 2.06 | 13.1% | -64% | -55% | 100% | 0.52 |
| TQQQ, fixed | 2.78 | 13.2% | -77% | -77% | 100% | 0.50 |
| TECL, fixed | 2.61 | 13.4% | -75% | -75% | 100% | 0.50 |
| UPRO, SMA200 -> T-bills | 2.04 | 13.6% | -43% | -35% | 26% | 0.60 |
| TQQQ, SMA200 -> T-bills | 2.46 | 14.6% | -46% | -46% | 44% | 0.60 |
| TECL, SMA200 -> T-bills | 2.34 | 14.5% | -45% | -44% | 48% | 0.60 |
| UPRO, SMA200 -> SPY | 2.12 | 13.7% | -49% | -42% | 45% | 0.58 |
| TQQQ, SMA200 -> QQQ | 2.64 | 14.5% | -57% | -57% | 69% | 0.58 |
| TECL, SMA200 -> XLK | 2.50 | 14.4% | -56% | -56% | 69% | 0.58 |

<!-- t_step12 -->
| mix | CAGR / max DD | beat and fell less: all | half premium | 2010+ | 2010+, 2 pp margin | before 2010, 5 pp margin |
|---|---|---|---|---|---|---|
| 40 RSST / 40 GDE / 20 UPRO, SMA200 -> T-bills | 13.6% / -43% | 93% | 92% | 88% | 2% | 90% |
| 25 RSST / 30 GDE / 21 ZROZ / 24 SSO | 11.8% / -47% | 93% | 88% | 86% | 3% | 88% |
| 40 RSST / 30 GDE / 20 ZROZ / 10 UPRO | 12.3% / -45% | 93% | 86% | 86% | 3% | 91% |
| 40 RSST / 35 GDE / 25 ZROZ | 12.1% / -32% | 84% | 73% | 39% | 38% | 94% |
| 50 RSST / 30 GDE / 20 AVUV | 13.0% / -47% | 75% | 74% | 4% | 1% | 86% |

<!-- t_margins -->
| mix | 0 pp | 0.5 pp | 1 pp | 1.5 pp | 2 pp | 3 pp | 5 pp |
|---|---|---|---|---|---|---|---|
| 40 RSST / 40 GDE / 20 UPRO, SMA200 -> T-bills | 88% | 86% | 85% | 2% | 2% | 0% | 0% |
| 40 RSST / 40 GDE / 20 UPRO, SMA200 +-2% -> T-bills | 4% | 4% | 4% | 1% | 1% | 0% | 0% |
| 25 RSST / 30 GDE / 21 ZROZ / 24 SSO | 86% | 86% | 86% | 3% | 3% | 3% | 2% |
| 40 RSST / 40 GDE / 20 SPMO | 89% | 6% | 6% | 5% | 4% | 1% | 0% |
| 50 RSST / 30 GDE / 20 AVUV | 4% | 2% | 1% | 1% | 1% | 1% | 1% |
| 40 RSST / 40 GDE / 10 UPRO / 10 ZROZ | 2% | 2% | 2% | 2% | 2% | 2% | 0% |
| 40 RSST / 40 GDE / 20 SSO | 0% | 0% | 0% | 0% | 0% | 0% | 0% |

<!-- t_covid -->
| portfolio | Covid peak to trough |
|---|---|
| 25 RSST / 30 GDE / 21 ZROZ / 24 SSO | -32.3% |
| 40 RSST / 40 GDE / 20 UPRO, SMA200 -> T-bills | -32.5% |
| 40 RSST / 40 GDE / 20 SPMO | -33.6% |
| SPY | -33.7% |
| 40 RSST / 40 GDE / 20 UPRO, SMA200 +-2% -> T-bills | -34.0% |
| 40 RSST / 40 GDE / 10 UPRO / 10 ZROZ | -35.3% |
| 50 RSST / 30 GDE / 20 AVUV | -36.9% |
| 40 RSST / 40 GDE / 20 SSO | -39.6% |

<!-- t_step13 -->
| fund | first session | weeks | weekly correlation of the trend leg with RSST's | first 22 weeks |
|---|---|---:|---|---|
| MATE | 2025-12-18 | 50 | 0.79 | — |
| JPFP | 2026-05-29 | 27 | 0.65 | 0.44 |
| CTAP | 2025-12-10 | 51 | 0.49 | — |
| SPXP | 2026-10-08 | 8 | 0.56 | — |

<!-- t_step14 -->
| mix | CAGR before -> after tax | tax cost (pp/yr) | Max DD | x SPY | x SPY at half premium | worst shortfall | ends ahead | beat and fell less: all / 2010+ |
|---|---|---|---|---|---|---|---|---|
| 40 RSST / 40 GDE / 20 SSO | 12.9% -> 12.1% | 0.80 | -56% | 1.70 | 1.32 | -14% | 94% | 2% / 0% |
| 40 RSST / 40 GDE / 10 UPRO / 10 ZROZ | 13.0% -> 12.0% | 0.92 | -51% | 1.69 | 1.28 | -16% | 91% | 75% / 2% |
| 40 RSST / 40 GDE / 20 SPMO | 13.4% -> 12.6% | 0.77 | -46% | 1.69 | 1.25 | -19% | 89% | 93% / 87% |
| 25 RSST / 30 GDE / 21 ZROZ / 24 SSO | 11.8% -> 10.9% | 0.95 | -49% | 1.49 | 1.19 | -19% | 84% | 90% / 70% |
| 50 RSST / 30 GDE / 20 AVUV | 13.0% -> 12.2% | 0.78 | -48% | 1.52 | 1.16 | -21% | 82% | 75% / 4% |
| 40 RSST / 40 GDE / 20 UPRO, SMA200 -> T-bills | 13.6% -> 12.5% | 1.03 | -43% | 1.77 | 1.38 | -19% | 90% | 92% / 84% |
| SPY | 8.1% (no tax) | — | -55% | 1.00 | — | — | — | — |

<!-- t_step15 -->
| signal | CAGR after tax | Max DD | switches/yr | beat and fell less: all / half / 2010+ | risk off into the portfolio: CAGR / Max DD | Max DD deeper by (pp) |
|---|---|---|---|---|---|---|
| SMA200 | 12.5% | -43% | 6.6 | 92% / 89% / 84% | 12.5% / -50% | 6.8 |
| SMA200 +-5% | 13.2% | -41% | 0.7 | 74% / 74% / 2% | 13.4% / -48% | 6.6 |
| EMA125 | 12.2% | -43% | 11.3 | 92% / 89% / 84% | 11.9% / -50% | 6.9 |
| EMA125 +-5% | 13.7% | -41% | 0.9 | 93% / 91% / 87% | 13.8% / -47% | 6.3 |

<!-- t_overfit -->
| horizon (years) | 1 | 3 | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|---|---|
| SMA200 | 26.2% | 18.3% | 17.2% | 16.8% | 16.8% | 16.7% | 16.7% | 16.4% |
| EMA125 | 26.5% | 18.7% | 17.5% | 16.9% | 17.1% | 16.9% | 16.9% | 17.0% |
| SMA200 +-5% | 24.5% | 17.0% | 15.9% | 15.6% | 15.8% | 15.8% | 15.8% | 15.5% |
| EMA125 +-5% | 25.7% | 17.9% | 16.4% | 15.8% | 16.0% | 16.0% | 16.1% | 15.9% |
| UPRO | 27.6% | 14.6% | 12.9% | 12.3% | 12.3% | 11.9% | 11.8% | 11.7% |
| SPY | 12.1% | 10.6% | 10.6% | 10.7% | 10.8% | 10.8% | 11.0% | 11.1% |

<!-- t_eras -->
| era | SMA200 | EMA125 | SMA200 +-5% | EMA125 +-5% | UPRO | SPY |
|---|---|---|---|---|---|---|
| 1928-1962 | 24.1% / -90% | 22.7% / -86% | 15.0% / -95% | 13.8% / -94% | 6.5% / -100% | 9.1% / -84% |
| 1962-1999 | 13.1% / -80% | 16.5% / -63% | 14.1% / -78% | 14.8% / -82% | 11.8% / -92% | 12.7% / -45% |
| 1928-1999 | 18.3% / -90% | 19.5% / -86% | 14.5% / -95% | 14.3% / -94% | 9.2% / -100% | 10.9% / -84% |
| 2000-2026 | 10.8% / -58% | 9.8% / -78% | 13.9% / -54% | 16.9% / -53% | 5.4% / -98% | 8.1% / -55% |

<!-- t_windows_share -->
| horizon (years) | windows | EMA125 +-5% beats SMA200, CAGR | EMA125 +-5% beats SMA200, max DD | EMA125 beats SMA200, CAGR |
|---|---:|---|---|---|
| 1 | 1176 | 51% | 42% | 49% |
| 3 | 1152 | 51% | 46% | 56% |
| 5 | 1128 | 49% | 47% | 57% |
| 10 | 1068 | 51% | 47% | 57% |
| 15 | 1008 | 55% | 45% | 59% |
| 20 | 948 | 56% | 38% | 49% |
| 25 | 888 | 55% | 30% | 50% |
| 30 | 828 | 52% | 25% | 52% |

<!-- t_grid_top -->
| setting | neighbourhood score | average 10y CAGR | 1928-1999 | 2000-2026 | switches/yr |
|---|---|---|---|---|---|
| SMA200 +-2% | 17.1% | 17.6% | 17.9% | 15.4% | 1.5 |
| SMA250 +-2% | 17.1% | 16.7% | 15.9% | 12.8% | 1.3 |
| SMA175 +-2% | 16.9% | 17.3% | 16.8% | 12.8% | 1.7 |
| SMA250 +-1% | 16.9% | 17.3% | 16.5% | 14.0% | 1.9 |
| SMA175 +-3% | 16.8% | 17.6% | 17.1% | 15.3% | 1.3 |

<!-- t_band -->
| band | average 10y CAGR | 1928-1999 | 2000-2026 | switches/yr |
|---|---|---|---|---|
| +-0% | 16.8% | 18.3% | 10.8% | 5.5 |
| +-1% | 17.6% | 18.7% | 12.1% | 2.3 |
| +-2% | 17.6% | 17.9% | 15.4% | 1.5 |
| +-3% | 16.9% | 16.6% | 15.1% | 1.1 |
| +-4% | 16.6% | 16.2% | 16.5% | 0.9 |
| +-5% | 15.6% | 14.5% | 13.9% | 0.8 |
| +-7.5% | 15.4% | 14.5% | 12.4% | 0.6 |
| +-10% | 13.7% | 13.6% | 7.5% | 0.4 |

<!-- t_filters -->
| filter (slice alone) | average 10y CAGR | 1928-1999 | 2000-2026 | switches/yr |
|---|---|---|---|---|
| SMA200, 3 closes in a row | 18.4% | 18.4% | 14.6% | 2.5 |
| SMA200, month-end check only | 15.9% | 14.2% | 14.0% | 1.4 |

<!-- t_step16 -->
| signal | switches/yr | CAGR after tax | Max DD | x SPY | beat and fell less: all / 2010+ | Covid |
|---|---|---|---|---|---|---|
| SMA200 | 6.6 | 12.5% | -43% | 1.77 | 92% / 84% | -32.5% |
| SMA200 +-1% | 3.1 | 12.8% | -43% | 1.85 | 75% / 5% | -37.3% |
| SMA200 +-2% | 1.5 | 13.4% | -42% | 1.98 | 75% / 4% | -34.0% |
| SMA200 +-3% | 1.0 | 13.3% | -40% | 1.97 | 75% / 4% | -35.2% |
| SMA200 +-5% | 0.7 | 13.2% | -41% | 1.91 | 74% / 2% | -35.2% |
| EMA125 +-5% | 0.9 | 13.7% | -41% | 2.04 | 93% / 87% | -33.6% |
| SMA200, 3 closes in a row | 2.7 | 13.3% | -43% | 1.91 | 75% / 4% | -35.2% |
| SMA200, month-end check only | 1.3 | 13.1% | -40% | 1.93 | 91% / 83% | -31.9% |

<!-- t_exit -->
| setting | exit | CAGR | Max DD | 1962-1999 CAGR | 2000-2026 CAGR |
|---|---|---|---|---|---|
| slice alone, 1962-01-02 to the end, before tax | IEF | 15.6% | -79% | 14.5% | 17.1% |
| slice alone, 1962-01-02 to the end, before tax | T-bills | 14.3% | -81% | 13.6% | 15.4% |
| portfolio 40 / 40 / 20, 1999-12-31 to the end, after tax | IEF | 13.7% | -41% | — | — |
| portfolio 40 / 40 / 20, 1999-12-31 to the end, after tax | T-bills | 13.4% | -42% | — | — |

<!-- t_final -->
| portfolio | CAGR before -> after tax | Max DD after tax | Sharpe | x SPY | ends ahead | beat and fell less: all / 2010+ | switches/yr | Covid | $10,000 ends at |
|---|---|---|---|---|---|---|---|---|---|
| 40 RSST / 40 GDE / 20 sleeve (SMA200 +-2% -> UPRO / IEF) | 14.8% -> 13.7% | -40.6% | 0.60 | 2.06 | 92% | 75% / 4% | 1.52 | -33.9% | 317,426 |
| the same, exit into T-bills | 14.5% -> 13.4% | -41.8% | 0.59 | 1.98 | 91% | 75% / 4% | 1.52 | -34.0% | 294,071 |
| SPY | 8.1% (no tax) | -55.1% | 0.40 | 1.00 | — | — | — | — | 81,436 |

<!-- t_bug -->
| signal | CAGR after tax | Max DD | x SPY | first session on |
|---|---|---|---|---|
| computed on the panel only (the post's) | 14.40% | -41.8% | 2.00 | 2002-03-11 |
| computed on SPYSIM's full history | 14.10% | -41.8% | 1.99 | 1999-12-31 |

<!-- t_robust -->
| variant | CAGR before tax | CAGR after tax | Max DD after tax | Sharpe after tax |
|---|---|---|---|---|
| base | 14.8% | 13.7% | -40.6% | 0.60 |
| no cost | 14.9% | 13.8% | -40.6% | 0.60 |
| cost 2x | 14.8% | 13.7% | -40.6% | 0.60 |
| cost 3x | 14.7% | 13.6% | -40.7% | 0.60 |
| switch at the signal's close | 14.3% | 13.2% | -41.7% | 0.58 |
| switch one session later | 14.4% | 13.3% | -41.7% | 0.58 |
| rebalance daily | 15.0% | 13.3% | -40.8% | 0.58 |
| rebalance yearly | 15.0% | 14.1% | -38.8% | 0.62 |
| rebalance the day after month-end | 14.9% | 13.8% | -40.5% | 0.60 |
| half premium | 12.7% | 11.7% | -41.7% | 0.52 |
| exit into T-bills | 14.5% | 13.4% | -41.8% | 0.59 |
| entry 2003-01-02 | — | 16.7% | -40.7% | 0.73 |
| SPY from 2003-01-02 | — | 11.2% | -55.1% | 0.57 |
| entry 2010-01-04 | — | 17.4% | -33.9% | 0.77 |
| SPY from 2010-01-04 | — | 13.7% | -33.7% | 0.75 |
| entry 2015-01-02 | — | 16.7% | -33.9% | 0.71 |
| SPY from 2015-01-02 | — | 13.2% | -33.7% | 0.67 |

<!-- t_subperiods -->
| period | CAGR | SPY CAGR | CAGR gap | Max DD | SPY Max DD |
|---|---|---|---|---|---|
| 2000s | 7.8% | -0.8% | 8.6% | -41% | -55% |
| 2010s | 15.5% | 13.4% | 2.2% | -27% | -19% |
| 2020s | 19.5% | 14.1% | 5.4% | -34% | -34% |

<!-- t_sleeve_robust -->
| variant | CAGR | Max DD |
|---|---|---|
| switch at the signal's close | 16.6% | -57% |
| base: switch at the next close | 15.6% | -79% |
| switch at the close after next | 14.9% | -78% |
| cost 0x | 15.7% | -79% |
| cost 1x | 15.6% | -79% |
| cost 2x | 15.4% | -79% |
| cost 3x | 15.3% | -79% |
| UPRO <-> T-bills from 1927-12-30 | 17.2% | -87% |
| UPRO <-> T-bills from 1885-03-20 | 16.1% | -87% |

<!-- t_gates -->
| series | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | required five |
|---|---|---|---|---|---|---|---|---|
| portfolio | pass | fail | pass | pass | pass | fail | fail | fail |
| sleeve tbills 1928 | fail | pass | pass | pass | pass | fail | fail | fail |
| sleeve ief 1962 | — | pass | pass | pass | pass | fail | fail | fail |

<!-- t_dsr -->
| series | n family | n program | p (family) | p (program) |
|---|---:|---:|---|---|
| portfolio | 162 | 70855 | 0.138 | 0.696 |
| sleeve tbills 1928 | 162 | 70855 | 0.000 | 0.043 |
| sleeve ief 1962 | 162 | 70855 | 0.021 | 0.318 |

<!-- t_hyp -->
| hypothesis | measured | result |
|---|---|---|
| H1 | depth_gain 0.210, deeper_than_reference_by -0.035, pbo 0.337 | fail |
| H2 | share_by_mix {UPRO_SMA 0.015, SSO21 0.029, ZUPRO10 0.026, ZMIX 0.379, NOB 0.015} | fail |
| H3 | tax_cost {SSO20 0.008, UPRO10_ZROZ10 0.009, SPMO20 0.008, SSO21 0.009, NOB 0.008, UPRO_SMA 0.010}, rotation_minus_median_fixed 0.002 | pass |
| H4 | ema_5 0.143, sma 0.183 | pass |
| H5 | deeper {sma 0.068, sma_5 0.066, ema 0.069, ema_5 0.063} | pass |
| H6 | best {kind sma, n 200, band 0.020, nb 0.171}, c10_gap 0.008, switch_ratio 0.266 | pass |
| H7 | portfolio_cagr_gap 0.003, portfolio_drawdown_gap 0.012, slice_cagr_gap_1962 0.012 | pass |
| H8 | cagr 0.137, spy_cagr 0.081, max_drawdown -0.406, spy_max_drawdown -0.551, wealth 2.064 | pass |

<!-- t_data -->
| fund | overlap from | correlation | CAGR gap | identical | ER deducted before launch (% a year) |
|---|---|---|---|---|---:|
| GDE | 2022-03-18 | 0.99362 | -0.00076 | False | 0.0 |
| ZROZ | 2009-11-05 | 0.99976 | 0.00011 | False | 0.0 |
| AVUV | 2019-09-27 | 0.97207 | -0.03043 | False | 0.0 |
| UPRO | 2009-06-26 | 1.00000 | 0.00001 | True | 0.91 |
| SSO | 2006-06-22 | 0.99973 | 0.00014 | False | 0.0 |
| TMF | 2009-04-17 | 0.99984 | -0.00094 | False | 0.0 |
| TQQQ | 2010-02-12 | 1.00000 | -0.00000 | True | 0.82 |
| TECL | 2008-12-31 | 0.99937 | 0.00712 | False | 0.94 |
| IEF | 2002-07-29 | 1.00000 | -0.00000 | True | 0.15 |
