<!-- t_data -->
| item | value |
|---|---|
| base window | 1999-12-31 to 2026-11-27 |
| parity window | 1999-12-31 to 2026-09-30 |
| sessions | 6,768 |
| first DBMFSIM return | 2000-01-04 |
| real JPFP from | 2026-05-28 |
| CPI CAGR since 1999-12 | 2.62% |
| DBMF overlap rule | corr 0.896, CAGR gap +1.25 pp, deducted 0.85 |

<!-- t_parity -->
| group | cells | within the tolerance | outside |
|---|---:|---:|---:|
| table | 52 | 50 | 2 |
| slice | 12 | 12 | 0 |
| years | 9 | 8 | 1 |
| bug | 2 | 2 | 0 |
| recheck | 15 | 12 | 3 |
| gates | 4 | 4 | 0 |
| series | 3 | 2 | 1 |
| trend legs | 6 | 6 | 0 |
| all | 103 | 96 | 7 |

<!-- t_parity_outside -->
| group | cell | post | rebuilt | tolerance |
|---|---|---|---|---|
| table | FINAL: wealth | 2.12 | 2.027 | 0.05 |
| table | R40_IEF: wealth | 2.17 | 2.069 | 0.05 |
| years | calendar years ahead of SPY (of 27) | 19 | 18 | 0 |
| recheck | 1970-99 without trend: edge | 0.018 | 0.006106 | 0.01 |
| recheck | 1988-99 half trend leg: edge | 0.02 | -0.008231 | 0.01 |
| recheck | 1988-99 full trend leg: edge | 0.051 | 0.01555 | 0.01 |
| series | largest n still significant (before tax, parity window) | 59 | 6 | 30 |

<!-- t_parity_strict -->
| group | cell | post | rebuilt | registered tolerance |
|---|---|---|---|---|
| recheck | edge start_2003 | 0.0665 | 0.058 | 0.0075 |
| recheck | edge end_2019 | 0.0665 | 0.05506 | 0.0075 |
| recheck | edge without_2008 | 0.0665 | 0.05292 | 0.0075 |
| recheck | edge over VT | 0.082 | 0.0731 | 0.003 |
| gates | bootstrap Sharpe interval, low | 0.26 | 0.2093 | 0.03 |

<!-- t_parity_table -->
| row | FINAL | R40_IEF | NOB | SPY |
|---|---|---|---|---|
| CAGR before tax | 15.4% -> 15.4% | 15.6% -> 15.6% | 13.5% -> 13.5% | 8.3% -> 8.3% |
| CAGR after tax | 14.2% -> 14.2% | 14.4% -> 14.4% | 12.7% -> 12.7% | 8.3% -> 8.3% |
| Max drawdown after tax | -40.5% -> -40.5% | -40.6% -> -40.6% | -47.7% -> -47.7% | -55.1% -> -55.1% |
| Sharpe after tax | 0.70 -> 0.70 | 0.71 -> 0.71 | 0.67 -> 0.67 | 0.48 -> 0.48 |
| x SPY's wealth (rolling 3-20y) | 2.12 -> 2.03 | 2.17 -> 2.07 | 1.55 -> 1.53 | 1.00 -> 1.00 |
| $10k became | 350,000 -> 352,559 | 364,000 -> 367,185 | 242,000 -> 244,450 | 85,000 -> 85,260 |
| Worst 10-year CAGR | 7.5% -> 7.4% | 7.8% -> 7.7% | 6.8% -> 6.8% | -1.8% -> -1.8% |
| Median 10-year CAGR | 15.2% -> 15.2% | 15.3% -> 15.3% | 12.8% -> 12.8% | 9.8% -> 9.8% |
| 2000-02 drawdown | -32.8% -> -33.0% | -33.4% -> -33.5% | -27.0% -> -26.8% | -47.4% -> -47.4% |
| 2008 drawdown | -40.1% -> -40.1% | -40.6% -> -40.6% | -47.7% -> -47.7% | -55.1% -> -55.1% |
| Covid drawdown | -33.9% -> -33.9% | -33.9% -> -33.9% | -37.1% -> -37.0% | -33.7% -> -33.7% |
| 2022 drawdown | -22.0% -> -22.0% | -23.4% -> -23.4% | -18.9% -> -18.9% | -24.4% -> -24.4% |
| Switches per year | 1.5 -> 1.5 | 1.5 -> 1.5 | 0.0 -> 0.0 | 0.0 -> 0.0 |

<!-- t_final -->
| portfolio | CAGR before tax | CAGR after tax | Max DD | Sharpe | x SPY | $10k | worst / median 10y | Covid | 2022 | switches/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| 30 RSST + 15 JPFP / 35 GDE / 20 slice | 14.7% | 13.6% | -40.5% | 0.66 | 2.02 | 305,718 | 7.4% / 15.2% | -33.9% | -22.0% | 1.5 |
| 40 RSST / 40 GDE / 20 slice, exit IEF | 14.8% | 13.7% | -40.6% | 0.67 | 2.06 | 317,426 | 7.7% / 15.3% | -33.9% | -23.4% | 1.5 |
| 50 RSST / 30 GDE / 20 AVUV | 13.0% | 12.2% | -47.7% | 0.65 | 1.52 | 222,418 | 6.8% / 12.8% | -37.0% | -18.9% | 0.0 |
| FINAL, exit T-bills | 14.3% | 13.2% | -41.8% | 0.65 | 1.94 | 283,294 | 6.8% / 14.9% | -34.2% | -20.1% | 1.5 |
| JPFP as a proxy (SPY + DBMF - cash) | 14.9% | 13.8% | -40.1% | 0.68 | 2.09 | 320,158 | 7.5% / 15.5% | -34.5% | -22.1% | 1.5 |
| SPY | 8.1% | 8.1% | -55.1% | 0.46 | 1.00 | 81,436 | -1.8% / 10.0% | -33.7% | -24.4% | 0.0 |

<!-- t_decisions -->
| # | decision | C | against A | P(CAGR C > A) | dCAGR (pp) | dMaxDD (pp) | verdict | registered |
|---|---|---|---|---|---|---|---|---|
| 1 | baseline SPY | 30 RSST + 15 JPFP / 35 GDE / 20 slice | SPY | 1.000 | +5.45 | +14.7 | holds | holds |
| 2 | ex-US no | 30 RSST + 15 JPFP / 35 GDE / 20 slice | RSIT 10 (20 RSST + 15 JPFP + 10 RSIT) | 0.934 | +0.32 | +0.8 | holds | holds |
| 3 | stack, do not swap | 30 RSST + 15 JPFP / 35 GDE / 20 slice | swap (halves of SPY and the legs) | 0.995 | +3.56 | -15.7 | tie | holds |
| 5a | leverage only behind a signal | 30 RSST + 15 JPFP / 35 GDE / 20 slice | UPRO fixed 20% | 0.818 | +1.60 | +24.2 | holds | holds |
| 5b | the slice instead of the factors | 30 RSST + 15 JPFP / 35 GDE / 20 slice | AVUV 10 / SPMO 10 instead of the slice | 0.861 | +1.12 | +6.2 | holds | tie |
| 6 | the +-2% band | 30 RSST + 15 JPFP / 35 GDE / 20 slice | plain SMA200, no band | 0.984 | +0.94 | +1.3 | holds | tie |
| 9 | exit into IEF | 30 RSST + 15 JPFP / 35 GDE / 20 slice | exit into T-bills | 0.980 | +0.32 | +1.3 | holds | not undoes |
| 11a | less gold: GDE 40 | 30 RSST + 15 JPFP / 35 GDE / 20 slice | GDE 40 (25 RSST + 15 JPFP) | 0.203 | -0.16 | +0.1 | tie | tie |
| 11b | less gold: GDE 30 | 30 RSST + 15 JPFP / 35 GDE / 20 slice | GDE 30 (35 RSST + 15 JPFP) | 0.797 | +0.16 | +0.1 | tie | tie |
| 12 | two trend managers | JPFP as a proxy (SPY + DBMF - cash) | 45 RSST / 35 GDE | 0.877 | +0.19 | +0.4 | holds | tie |

<!-- t_hunt -->
| cell | P(CAGR FINAL > cell) | cell CAGR | cell Max DD | dCAGR FINAL - cell (pp) | dMaxDD (pp) | Covid | verdict |
|---|---|---|---|---|---|---|---|
| H1 vol target 60% / 21 d | 0.333 | 13.6% | -40.4% | -0.08 | -0.1 | -33.0% | tie |
| H2 exit ZROZ | 0.320 | 13.7% | -38.4% | -0.16 | -2.1 | -34.9% | tie |
| H2 exit TLT | 0.504 | 13.5% | -39.8% | +0.01 | -0.7 | -34.1% | tie |
| H3 GDE to GLD when off | 0.580 | 13.4% | -30.2% | +0.14 | -10.3 | -28.6% | tie |
| H4 gold trend SMA150 | 0.859 | 12.8% | -41.4% | +0.71 | +0.9 | -34.8% | holds |
| H5 yearly rebalance | 0.002 | 13.9% | -39.2% | -0.38 | -1.3 | -33.9% | undoes |
| H6 3 closes in a row | 0.711 | 13.4% | -40.8% | +0.18 | +0.3 | -35.2% | tie |
| H7 slice 35 | 0.245 | 14.1% | -39.0% | -0.51 | -1.5 | -33.9% | tie |
| H8 DBMF 10 | 0.818 | 13.2% | -35.6% | +0.32 | -4.9 | -31.5% | tie |
| H11 SSO 30 for UPRO 20 | 0.959 | 12.8% | -36.0% | +0.73 | -4.5 | -30.7% | tie |
| H13 back after 5 closes | 0.227 | 13.8% | -38.5% | -0.22 | -2.0 | -31.5% | tie |
| H14 vol filter 25% | 0.065 | 13.8% | -40.3% | -0.25 | -0.2 | -31.5% | undoes |
| H15 exit KMLM | 0.593 | 13.5% | -36.4% | +0.07 | -4.1 | -33.2% | tie |

<!-- t_bug -->
| window | portfolio | corrected | bugged | gain from the bug (pp) | first day on (corrected / bugged) |
|---|---|---|---|---|---|
| base | 30 RSST + 15 JPFP / 35 GDE / 20 slice | 13.56% | 13.90% | +0.34 | 1999-12-31 / 2002-03-11 |
| base | 40 / 40 / 20, exit T-bills | 13.39% | 13.70% | +0.30 | 1999-12-31 / 2002-03-11 |
| parity | 30 RSST + 15 JPFP / 35 GDE / 20 slice | 14.25% | 14.59% | +0.35 | 1999-12-31 / 2002-03-11 |
| parity | 40 / 40 / 20, exit T-bills | 14.10% | 14.40% | +0.31 | 1999-12-31 / 2002-03-11 |

<!-- t_cited -->
| decision | number | value | source |
|---|---|---|---|
| d4 | c1_after_tax_cagr | 0.1089 | static-leverage/003-return-stacking-10626-mixes#dynamic.tracks.C1.net.cagr |
| d4 | nob_after_tax_cagr | 0.1373 | static-leverage/003-return-stacking-10626-mixes#dynamic.tracks.NOB.net.cagr |
| d4 | pbo_10_blocks | 0.869 | static-leverage/003-return-stacking-10626-mixes#dynamic.pbo.n_blocks_10.pbo |
| d4 | rules | 938 | static-leverage/003-return-stacking-10626-mixes#dynamic.rules.n |
| d6_era | ema125_5_cagr_1928_1999 | 0.1435 | return-stacking/004-return-stacking-part2#hypotheses.H4.ema_5 |
| d6_era | sma200_cagr_1928_1999 | 0.1831 | return-stacking/004-return-stacking-part2#hypotheses.H4.sma |
| d9_slice | ief_cagr_1962 | 0.1558 | return-stacking/004-return-stacking-part2#sleeve.ief.cagr |
| d9_slice | tbills_cagr_1962 | 0.1434 | return-stacking/004-return-stacking-part2#sleeve.tbills.cagr |
| d10 | anchor_gap_sma200_2 | 0.007422 | trend-sleeve/000-sma200-band-overfit#hypotheses.H1.anchor_gaps.SMA200 +-2% |
| d10 | plateau_min | 0.1467 | trend-sleeve/000-sma200-band-overfit#plateau.min |
| d10 | plateau_max | 0.1862 | trend-sleeve/000-sma200-band-overfit#plateau.max |
| d10 | spa_p_min | 0.022 | trend-sleeve/000-sma200-band-overfit#hypotheses.H4.p_min |

<!-- t_recheck -->
| scenario | FINAL CAGR | SPY CAGR | edge (pp) | FINAL max DD | SPY max DD |
|---|---|---|---|---|---|
| full | 13.6% | 8.1% | +5.4 | -40.5% | -55.1% |
| start 2003 | 16.5% | 11.2% | +5.3 | -40.5% | -55.1% |
| end 2019 | 11.6% | 6.1% | +5.5 | -40.5% | -55.1% |
| end 2021 | 13.7% | 7.6% | +6.2 | -40.5% | -55.1% |
| without 2008 | 15.2% | 10.4% | +4.8 | — | — |
| sim 1988 2026 | 16.2% | 11.3% | +4.9 | -39.9% | -55.1% |
| sim 1988 2026 parity | 16.7% | 11.5% | +5.2 | -39.9% | -55.1% |
| no trend 1970 1999 | 14.2% | 13.6% | +0.6 | -43.9% | -44.9% |
| half trend 1988 1999 | 18.2% | 19.0% | -0.8 | -24.4% | -19.2% |
| full trend 1988 1999 | 20.5% | 19.0% | +1.6 | -21.7% | -19.2% |
| gold real | 8.1% | 8.1% | +0.0 | -44.5% | -55.1% |
| co fall | 11.5% | 8.1% | +3.4 | -49.8% | -55.1% |
| co fall zero | 9.5% | 8.1% | +1.4 | -51.3% | -55.1% |

<!-- t_series -->
| quantity | value |
|---|---|
| information ratio vs SPY, daily active return, before tax, base window to 2026-11-27 | 0.54 |
| information ratio vs SPY, monthly active return, before tax, base window to 2026-11-27 | 0.58 |
| t-statistic, daily active return, before tax, base window to 2026-11-27 | 2.8 |
| t-statistic, monthly active return, before tax, base window to 2026-11-27 | 3.0 |
| largest n of independent trials still significant (p < 0.05), before tax, base window to 2026-11-27 | 4 |
| deflated p at the series' n, before tax, base window to 2026-11-27 | 0.980 |
| deflated p at this study's family n, before tax, base window to 2026-11-27 | 0.407 |
| deflated p at the post's n (59), before tax, base window to 2026-11-27 | 0.316 |
| information ratio vs SPY, daily active return, before tax, parity window to 2026-09-30 | 0.58 |
| information ratio vs SPY, monthly active return, before tax, parity window to 2026-09-30 | 0.62 |
| t-statistic, daily active return, before tax, parity window to 2026-09-30 | 3.0 |
| t-statistic, monthly active return, before tax, parity window to 2026-09-30 | 3.2 |
| largest n of independent trials still significant (p < 0.05), before tax, parity window to 2026-09-30 | 6 |
| deflated p at the series' n, before tax, parity window to 2026-09-30 | 0.972 |
| deflated p at this study's family n, before tax, parity window to 2026-09-30 | 0.347 |
| deflated p at the post's n (59), before tax, parity window to 2026-09-30 | 0.263 |
| information ratio vs SPY, daily active return, after tax | 0.46 |
| information ratio vs SPY, monthly active return, after tax | 0.49 |
| t-statistic, daily active return, after tax | 2.4 |
| t-statistic, monthly active return, after tax | 2.6 |
| largest n of independent trials still significant (p < 0.05), after tax | 2 |
| deflated p at the series' n, after tax | 0.994 |
| deflated p at this study's family n, after tax | 0.573 |
| deflated p at the post's n (59), after tax | 0.477 |
| trials of the whole series (sum of the families' cumulative n) | 1,138,960 |
| family return-stacked-core-dial | 254 |
| family return-stacking-mix-search | 70,252 |
| family us-vs-ex-us-equity | 22 |
| family leveraged-sleeve-signal | 1,068,316 |
| family stack-final-portfolio | 116 |

<!-- t_gates -->
| gate | pass |
|---|---|
| pbo | yes |
| dsr | no |
| walk_forward | yes |
| bootstrap | yes |
| cost_stress | yes |
| oos_block | yes |
| forward_stress | no |

<!-- t_robust -->
| version | CAGR before tax | CAGR after tax | Max DD after tax |
|---|---|---|---|
| base | 14.7% | 13.6% | -40.5% |
| cost 2x | 14.6% | 13.5% | -40.5% |
| cost 3x | 14.5% | 13.5% | -40.6% |
| one session later | 14.2% | 13.2% | -41.3% |
| yearly rebalance | 14.8% | 13.9% | -39.2% |

<!-- t_subperiods -->
| period | FINAL CAGR | SPY CAGR | gap (pp) | FINAL Max DD | SPY Max DD |
|---|---|---|---|---|---|
| 2000s | 7.6% | -0.8% | +8.4 | -40.5% | -55.1% |
| 2010s | 15.5% | 13.4% | +2.1 | -27.3% | -19.3% |
| 2020s | 19.3% | 14.1% | +5.2 | -33.9% | -33.7% |

<!-- t_trend -->
| window | fund | weekly corr (95% interval) | daily corr |
|---|---|---|---|
| parity | JPFP | 0.44 (0.02 to 0.73), n = 22 | 0.57 (n = 103) |
| parity | MATE | 0.66 (0.33 to 0.85), n = 22 | 0.62 (n = 104) |
| all | JPFP | 0.65 (0.36 to 0.83), n = 27 | 0.58 (n = 127) |
| all | MATE | 0.79 (0.66 to 0.88), n = 50 | 0.71 (n = 237) |

<!-- t_live -->
| window | dates | max DD, daily | max DD, monthly closes | last close vs peak |
|---|---|---|---|---|
| GDE_2022 | 2022-03-17 to 2022-12-30 | -32.1% | -30.8% | -22.2% |
| GDE_2026 | 2026-01-02 to 2026-09-30 | -22.7% | -16.0% | -16.3% |
| RSST_2025 | 2025-01-02 to 2025-04-30 | -29.2% | -17.0% | -19.0% |

<!-- t_hyp -->
| hypothesis | measured | registered | pass |
|---|---|---|---|
| H1 | verdict = holds; p = 1; cagr_gap = 0.0545; mdd_gap = 0.147 | holds | yes |
| H2 | verdict = holds; p = 0.934; cagr_gap = 0.00321; mdd_gap = 0.00794 | holds | yes |
| H3 | verdict = tie; p = 0.995; cagr_gap = 0.0356; mdd_gap = -0.157 | holds | NO |
| H4 | nob_minus_c1 = 0.0284; pbo = 0.869 | bar in meta.yaml | yes |
| H5a | verdict = holds; p = 0.818; cagr_gap = 0.016; mdd_gap = 0.242 | holds | yes |
| H5b | verdict = holds; p = 0.861; cagr_gap = 0.0112; mdd_gap = 0.0615 | tie | NO |
| H6 | verdict = holds; p = 0.984; cagr_gap = 0.00937; mdd_gap = 0.0128 | tie | NO |
| H7 | cagr_gain = 0.00342 | bar in meta.yaml | yes |
| H8 | cells = 13; holds = 1; tie = 10; undoes = 2 | bar in meta.yaml | NO |
| H9 | verdict = holds; p = 0.98; cagr_gap = 0.00321; mdd_gap = 0.0132 | not undoes | yes |
| H10 | rc_p_min = 0.235; spa_p_min = 0.022; spa_below_005 = 3; anchor_gap = 0.00742 | bar in meta.yaml | yes |
| H11 | G40 tie (P = 0.20); G30 tie (P = 0.80) | bar in meta.yaml | yes |
| H12 | verdict = holds; p = 0.877; cagr_gap = 0.00195; mdd_gap = 0.00367 | tie | NO |
| H13 | cagr = 0.136; spy_cagr = 0.0811; max_drawdown = -0.405; spy_max_drawdown = -0.551; wealth = 2.02 | bar in meta.yaml | yes |
| H14 | ir = 0.544; t = 2.82; n_series = 1138960; p = 0.98; max_trials_significant = 4 | bar in meta.yaml | yes |
