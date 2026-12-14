<!-- t_hypotheses -->
| H | measured | pass |
|---|---|---|
| H1 | {"winner_sharpe_raw":0.9091,"gap_winner_sharpe_raw":-0.0099,"winner_cagr":0.3033,"gap_winner_cagr":-0.0075,"t1c_sharpe_raw":0.7543,"gap_t1c_sharpe_raw":0.0023,"spy_sharpe_raw":0.6832,"gap_spy_sharpe_raw":0.0012} | yes |
| H2 | {"margin_over":{"t1":0.1554121818426485,"t2":0.23657144388014428,"t4":0.17163447163146595,"t5":0.13131580390191622},"min_margin":0.1313,"best_t3":1.1211} | yes |
| H3 | {"rank":6,"of":366,"share":0.0164,"max_rank":36} | yes |
| H4 | {"pbo":0.2712,"post":0.18} | yes |
| H5 | {"p_n_hunt":0.0603,"p_426":0.0546,"p_n_trials":0.0746,"p_family":0.6318,"post_p":0.04} | no |
| H6 | {"pct_days_above_spy":0.95,"share_windows_gt1":{"10":1.0,"15":1.0,"20":1.0},"telltale_10y_p_gt1":1.0,"telltale_10y_above_bar":true} | no |
| H7 | {"sortino_edge_qqq":0.134,"winner_sortino":1.0354,"qqq_sortino":0.9014} | yes |
| H8 | {"m2_sortino_edge_spy":0.151,"br_cagr_liquidated":{"winner":0.21569757728956973,"SPY":0.10272774001555929,"QQQ":0.13356968106459965}} | yes |
| H9 | {"passes":{"dsr":false,"walk_forward":true,"bootstrap":true,"cost_stress":true,"oos_block":false,"forward_stress":false,"pbo":true},"overall_pass":false,"n_trials_family":1609155,"p_value_family":0.6318,"power":0.0} | no |
| H10 | {"beats_main":5,"of":8,"beats_legacy":7} | no |

<!-- t_parity -->
| rule | Sortino | post | Sharpe no rf | post Sharpe | CAGR | % days > SPY | final / SPY |
|---|---|---|---|---|---|---|---|
| T3 winner (T3d-ext b) | 1.309 | 1.325 | 0.909 | 0.919 | 30.3% | 100.00% | 539x |
| T1c (QLD / ZROZ SMA200) | 1.070 | 1.07 | 0.754 | 0.752 | 23.3% | 100.00% | 58x |
| T3d K2 (SMA200/50) | 1.195 | 1.222 | 0.836 | — | 26.9% | 100.00% | 186x |
| SPY buy and hold | 0.959 | 0.958 | 0.683 | 0.682 | 11.5% | — | 1x |

<!-- t_families -->
| family | configs | best | Sortino | Sharpe | CAGR | MDD | median Sortino | worst |
|---|---:|---|---|---|---|---|---|---|
| T1 one fund | 300 | t1_QLD_ZROZ_ema100 | 0.966 | 0.600 | 20.2% | -65% | 0.746 | 0.289 |
| T2 HFEA basket | 10 | t2c_tqqq55_tmf45_full_off | 0.885 | 0.533 | 16.3% | -69% | 0.752 | 0.642 |
| T3 composite signal | 36 | t3d_ext_d_k2 | 1.121 | 0.716 | 26.5% | -61% | 0.958 | 0.643 |
| T4 cross-sectional | 4 | t4b_clenow_top3 | 0.949 | 0.566 | 16.2% | -57% | 0.751 | 0.734 |
| T5 vol target | 16 | t5c_multi4_idm25 | 0.990 | 0.601 | 18.0% | -63% | 0.883 | 0.823 |

<!-- t_top -->
| # | configuration | family | Sortino | Sharpe | CAGR | MDD |
|---:|---|---|---|---|---|---|
| 1 | t3d_ext_d_k2 | t3 | 1.121 | 0.716 | 26.5% | -61% |
| 2 | thr_smabuf_5 | t3 | 1.084 | 0.695 | 26.3% | -60% |
| 3 | thr_smabuf_3 | t3 | 1.083 | 0.693 | 26.1% | -68% |
| 4 | thr_hyst_5on | t3 | 1.060 | 0.676 | 24.9% | -71% |
| 5 | thr_ar1buf_0.05 | t3 | 1.044 | 0.664 | 24.2% | -64% |
| 6 | t3d_ext_b_k2 | t3 | 1.035 | 0.660 | 24.2% | -75% |
| 7 | thr_smabuf_2 | t3 | 1.015 | 0.646 | 23.6% | -69% |
| 8 | post_stated | t3 | 1.010 | 0.641 | 23.8% | -78% |
| 9 | t3d_ext_e_k2 | t3 | 1.005 | 0.641 | 23.3% | -65% |
| 10 | t5c_multi4_idm25 | t5 | 0.990 | 0.601 | 18.0% | -63% |

<!-- t_anchors -->
| rule | id | rank (Sortino) | Sortino | Sharpe | CAGR | MDD |
|---|---|---:|---|---|---|---|
| winner | t3d_ext_b_k2 | 6 | 1.035 | 0.660 | 24.2% | -75% |
| canonical | t3d_k2 | 11 | 0.989 | 0.629 | 22.7% | -72% |
| t1c | t1_QLD_ZROZ_sma200 | 90 | 0.860 | 0.534 | 17.7% | -66% |
| post_stated | post_stated | 8 | 1.010 | 0.641 | 23.8% | -78% |
| SPY buy and hold | SPYSIM | — | 0.902 | 0.479 | 10.7% | -55% |
| QQQ buy and hold | QQQSIM | — | 0.901 | 0.512 | 13.8% | -83% |

<!-- t_signal -->
| family | mean Sortino, fund signal | mean Sortino, underlying signal | mean gap | median gap |
|---|---|---|---|---|
| T1 one fund | 0.813 | 0.849 | +0.036 | +0.026 |
| T2 HFEA basket | 0.858 | 0.960 | +0.103 | +0.118 |
| T3 composite signal | 1.114 | 1.072 | -0.041 | -0.059 |
| T4 cross-sectional | 1.006 | 1.046 | +0.040 | -0.003 |
| T5 vol target | 0.908 | 1.008 | +0.100 | +0.095 |

<!-- t_overfit -->
| measure | value | reference |
|---|---|---|
| PBO (CSCV, 16 blocks, 366 columns) | 0.271 | post 0.18 (no source in the legacy for this grid) |
| PBO, iteration 022 (12 configurations, 10 blocks, pass legacy) | 0.464 | legacy 0.421 (post 0.18, no legacy source) |
| median logit | 1.92 | below 0: the in-sample winner is below the median out of sample |
| Spearman of the Sharpe, era 1 against era 2 | 0.330 | 1987-2000 against 2000-2026 |
| winner's rank by Sharpe, era 1 / era 2 | 2 / 34 | of 366 |

<!-- t_dsr -->
| n | trials | DSR p-value |
|---|---|---|
| n_hunt | 503 | 0.0603 |
| post_426 | 426 | 0.0546 |
| n_trials | 732 | 0.0746 |
| n_rebuilt | 366 | 0.0496 |
| n_family | 1,609,155 | 0.6318 |

<!-- t_relative -->
| rule | % days above SPY | % days above QQQ | Sortino edge vs SPY | vs QQQ | windows 10y > SPY | windows 15y > SPY | windows 20y > SPY | windows 10y > QQQ | windows 20y > QQQ |
|---|---|---|---|---|---|---|---|---|---|
| winner | 95.00% | 97.75% | +0.133 | +0.134 | 100% | 100% | 100% | 100% | 100% |
| canonical | 89.49% | 89.15% | +0.087 | +0.088 | 100% | 100% | 100% | 100% | 100% |
| t1c | 76.23% | 69.85% | -0.042 | -0.041 | 96% | 100% | 100% | 70% | 94% |
| post_stated | 83.41% | 81.07% | +0.107 | +0.108 | 97% | 100% | 100% | 99% | 100% |

<!-- t_rolling -->
| horizon | post | vs SPY | windows | worst ratio | vs QQQ | worst ratio vs QQQ |
|---|---|---|---:|---|---|---|
| 3 years | 88.6% | 83.9% | 441 | 0.50 | 84.6% | 0.64 |
| 5 years | 96.5% | 95.9% | 417 | 0.62 | 93.8% | 0.85 |
| 10 years | 100.0% | 100.0% | 357 | 1.23 | 100.0% | 1.06 |
| 15 years | 100.0% | 100.0% | 297 | 1.66 | 100.0% | 2.07 |
| 20 years | 100.0% | 100.0% | 237 | 2.88 | 100.0% | 2.87 |

<!-- t_tax -->
| regime | series | CAGR gross | CAGR net | CAGR liquidated | Sortino (net) | tax paid (x initial) | final liquidated (x) |
|---|---|---|---|---|---|---|---|
| none | winner | 24.2% | 24.2% | 24.2% | 1.035 | 0.0 | 5550 |
| none | SPY | 10.7% | 10.7% | 10.7% | 0.903 | 0.0 | 57 |
| none | QQQ | 13.8% | 13.8% | 13.8% | 0.901 | 0.0 | 171 |
| m2 | winner | 24.2% | 21.1% | 21.1% | 0.943 | 389.9 | 2002 |
| m2 | SPY | 10.7% | 9.2% | 9.2% | 0.792 | 5.3 | 33 |
| m2 | QQQ | 13.8% | 12.0% | 12.0% | 0.806 | 14.7 | 89 |
| br | winner | 24.2% | 21.7% | 21.6% | 0.959 | 458.5 | 2337 |
| br | SPY | 10.7% | 10.7% | 10.3% | 0.903 | 0.0 | 49 |
| br | QQQ | 13.8% | 13.8% | 13.4% | 0.901 | 0.0 | 145 |

<!-- t_cohorts -->
| entry | post strategy | post SPY | main strategy | main SPY | beats (main) | legacy strategy | legacy SPY |
|---|---|---|---|---|---|---|---|
| 1987-08-25 | 24.7% | 7.6% | 5.1% | 7.6% | no | 23.1% | 7.6% |
| 2000-03-24 | -1.6% | -3.7% | -14.1% | -3.7% | no | -1.8% | -3.7% |
| 2007-10-09 | 16.7% | 0.6% | 5.2% | 0.6% | yes | 13.5% | 0.6% |
| 2020-02-19 | 21.6% | 14.5% | 35.3% | 14.5% | yes | 21.4% | 14.5% |
| 2021-12-27 | 8.2% | 11.3% | 7.9% | 10.5% | no | 9.2% | 11.5% |
| 2003-03-11 | 9.3% | 12.6% | 17.0% | 12.6% | yes | 13.1% | 12.6% |
| 2009-03-09 | 33.5% | 25.3% | 30.7% | 25.3% | yes | 34.6% | 25.3% |
| 2022-10-12 | 41.9% | 23.4% | 31.1% | 20.5% | yes | 42.0% | 23.6% |

<!-- t_robustness -->
| configuration | base Sortino | cost 2x | cost 3x | same close | 2 sessions | era 1 | era 2 | traded a year (x) |
|---|---|---|---|---|---|---|---|---|
| t3d_ext_b_k2 | 1.035 | 1.012 | 0.989 | 0.999 | 0.965 | 1.428 | 0.824 | 13.1 |
| t3d_k2 | 0.989 | 0.961 | 0.933 | 0.984 | 0.942 | 1.235 | 0.859 | 15.9 |
| t1_QLD_ZROZ_sma200 | 0.860 | 0.836 | 0.811 | 0.879 | 0.834 | 1.163 | 0.696 | 13.3 |
| post_stated | 1.010 | 1.006 | 1.001 | 0.978 | 0.971 | 1.337 | 0.835 | 2.4 |
| t1_QLD_ZROZ_ema100 | 0.966 | 0.917 | 0.868 | 0.970 | 0.980 | 1.369 | 0.751 | 24.9 |
| t2c_tqqq55_tmf45_full_off | 0.885 | 0.848 | 0.811 | 0.895 | 0.833 | 1.001 | 0.824 | 16.5 |
| t3d_ext_d_k2 | 1.121 | 1.091 | 1.061 | 1.086 | 1.030 | 1.280 | 1.038 | 16.2 |
| t4b_clenow_top3 | 0.949 | 0.907 | 0.865 | 1.029 | 0.918 | 1.191 | 0.824 | 16.4 |
| t5c_multi4_idm25 | 0.990 | 0.965 | 0.939 | 0.982 | 0.983 | 0.991 | 0.989 | 10.4 |
| SPY buy and hold | 0.902 | — | — | — | — | 1.349 | 0.710 | — |
| QQQ buy and hold | 0.901 | — | — | — | — | 1.577 | 0.615 | — |

<!-- t_gates -->
| series | PBO | DSR (family n) | walk-forward | bootstrap | cost stress | all five |
|---|---|---|---|---|---|---|
| winner | pass | 0.632 fail | 8/8 pass | 0.28 pass | pass | no |
| canonical | pass | 0.703 fail | 8/8 pass | 0.22 pass | pass | no |
| t1c | pass | 0.866 fail | 8/8 pass | 0.14 pass | pass | no |
