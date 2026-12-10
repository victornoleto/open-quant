<!-- t_parity -->
| post | rule | variant | CAGR post | CAGR here | gap pp | MDD post | MDD here | gap pp  |
|---|---|---|---|---|---|---|---|---|
| #92 | SPY EMA125 5% 2x Gold0 | A | 17.82% | 18.50% | +0.68 | -33.04% | -38.22% | -5.18 |
| #92 | SPY EMA125 5% 2x Gold0 | B | 17.82% | 18.63% | +0.81 | -33.04% | -37.18% | -4.14 |
| #92 | SPY EMA125 5% 2x Gold0 | C | 17.82% | 18.05% | +0.23 | -33.04% | -38.44% | -5.40 |
| #92 | SPY EMA125 5% 2x Gold0 | D | 17.82% | 21.62% | +3.80 | -33.04% | -28.32% | +4.72 |
| #92 | QQQ EMA75 1% 2x Gold100 | A | 24.69% | 22.99% | -1.70 | -56.27% | -58.28% | -2.01 |
| #92 | QQQ EMA75 1% 2x Gold100 | B | 24.69% | 23.39% | -1.30 | -56.27% | -57.99% | -1.72 |
| #92 | QQQ EMA75 1% 2x Gold100 | C | 24.69% | 22.55% | -2.14 | -56.27% | -58.44% | -2.17 |
| #92 | QQQ EMA75 1% 2x Gold100 | D | 24.69% | 65.57% | +40.88 | -56.27% | -33.50% | +22.77 |
| #84 | SPY 2x EMA125 5% Gold25 | A | 18.24% | 19.01% | +0.77 | -34.68% | -37.59% | -2.91 |
| #84 | SPY 2x EMA125 5% Gold25 | C | 18.24% | 18.56% | +0.32 | -34.68% | -37.82% | -3.14 |
| #84 | SPY 3x EMA125 5% Gold25 | A | 23.71% | 24.91% | +1.20 | -52.53% | -52.36% | +0.17 |
| #84 | SPY 3x EMA125 5% Gold25 | C | 23.71% | 23.96% | +0.25 | -52.53% | -52.70% | -0.17 |
| #84 | QQQ 2x EMA125 5% Gold25 | A | 16.66% | 17.34% | +0.68 | -85.49% | -88.03% | -2.54 |
| #84 | QQQ 2x EMA125 5% Gold25 | C | 16.66% | 16.92% | +0.26 | -85.49% | -88.06% | -2.57 |
| #84 | QQQ 3x EMA125 5% Gold25 | A | 17.98% | 19.24% | +1.26 | -95.51% | -96.87% | -1.36 |
| #84 | QQQ 3x EMA125 5% Gold25 | C | 17.98% | 18.37% | +0.39 | -95.51% | -97.01% | -1.50 |
| #84 | SPY -> QQQ 2x EMA125 5% Gold25 | A | 28.93% | 28.70% | -0.23 | -64.32% | -64.22% | +0.10 |
| #84 | SPY -> QQQ 2x EMA125 5% Gold25 | C | 28.93% | 28.21% | -0.72 | -64.32% | -64.32% | +0.00 |
| #84 | SPY -> QQQ 3x EMA125 5% Gold25 | A | 36.44% | 36.20% | -0.24 | -83.66% | -83.57% | +0.09 |
| #84 | SPY -> QQQ 3x EMA125 5% Gold25 | C | 36.44% | 35.17% | -1.27 | -83.66% | -83.66% | +0.00 |
| #83 | SPY SMA200 0% 3x Gold0 | A | 16.13% | 17.00% | +0.87 | -71.51% | -71.16% | +0.35 |
| #83 | SPY SMA200 0% 3x Gold0 | C | 16.13% | 16.13% | -0.00 | -71.51% | -71.51% | +0.00 |
| #83 | SPY SMA200 0% 3x Gold0 | D | 16.13% | 48.89% | +32.76 | -71.51% | -37.72% | +33.79 |
| #83 | SPY EMA125 5% 3x Gold0 | A | 17.19% | 19.43% | +2.24 | -57.88% | -60.30% | -2.42 |
| #83 | SPY EMA125 5% 3x Gold0 | C | 17.19% | 18.51% | +1.32 | -57.88% | -61.88% | -4.00 |
| #83 | SPY EMA125 5% 3x Gold0 | D | 17.19% | 23.99% | +6.80 | -57.88% | -47.57% | +10.31 |

<!-- t_hypotheses -->
| H | measured | pass |
|---|---|---|
| H1 | {"gaps":{"spy":{"cagr_gap":0.006758747539438642,"mdd_gap":-0.05175061241571738},"qqq":{"cagr_gap":-0.017011862748662482,"mdd_gap":-0.02008078558413473}},"bar":{"cagr":0.003,"mdd":0.02}} | no |
| H2 | {"share_spy_signal_wins_on_qqq":0.6871,"pairs":1320,"point_sharpe":{"SPY->QQQ":0.6295896172523499,"QQQ->QQQ":0.4739176630973816,"SPY->SPY":0.543620228767395,"QQQ->SPY":0.3574621379375458},"point_holds":true,"bar":0.5} | yes |
| H3 | {"winner_rank":38,"of":1320,"bar":10} | no |
| H4 | {"pbo":0.5949,"era_spearman":-0.0622,"honest_spearman":0.1482,"post_version_spearman":0.9411} | yes |
| H5 | {"sma200_switches_per_year":5.6941,"ema125_switches_per_year":0.7381} | yes |
| H6 | {"winner_cagr_drop":0.0015,"sma200_cagr_drop":0.0064} | no |
| H7 | {"cagr_net":0.1976,"legacy_cagr":0.2675,"gap":-0.0699,"dsr_p_family":0.677,"dsr_p_program":0.6802,"n_trials_family":1608152} | no |
| H8 | {"overall_pass":{"post92_spy":false,"post92_qqq":false,"post83_winner":false,"post83_pick":false,"post84_cross":false,"gayed":false,"comment_4pct":false,"EQ5_3x":false},"n_passing":0} | yes |

<!-- t_top -->
| pair | rule | Sharpe | CAGR | MDD | switches/yr |
|---|---|---|---|---|---|
| SPY->SPY | EMA75 5% 2x Gold100 | 0.57 | 15.5% | -49.1% | 1.0 |
| SPY->SPY | EMA75 5% 2x Gold75 | 0.57 | 15.2% | -47.4% | 1.0 |
| SPY->SPY | EMA125 5% 2x Gold100 | 0.57 | 15.8% | -66.5% | 0.7 |
| SPY->SPY | EMA125 5% 2x Gold75 | 0.57 | 15.6% | -65.6% | 0.7 |
| SPY->SPY | EMA75 5% 2x Gold50 | 0.57 | 14.8% | -45.7% | 1.0 |
| SPY->QQQ | EMA125 5% 2x Gold100 | 0.65 | 22.7% | -67.3% | 0.7 |
| SPY->QQQ | EMA125 5% 2x Gold75 | 0.64 | 22.5% | -66.6% | 0.7 |
| SPY->QQQ | EMA125 5% 3x Gold100 | 0.64 | 26.1% | -85.2% | 0.7 |
| SPY->QQQ | EMA125 5% 2x Gold50 | 0.64 | 22.1% | -65.9% | 0.7 |
| SPY->QQQ | EMA125 5% 3x Gold75 | 0.64 | 25.8% | -84.9% | 0.7 |
| QQQ->SPY | SMA275 5% 2x Gold100 | 0.53 | 15.2% | -61.6% | 0.9 |
| QQQ->SPY | SMA250 5% 2x Gold100 | 0.53 | 15.1% | -61.0% | 0.9 |
| QQQ->SPY | SMA250 5% 2x Gold75 | 0.53 | 14.9% | -60.2% | 0.9 |
| QQQ->SPY | SMA300 5% 2x Gold100 | 0.53 | 15.2% | -60.1% | 0.8 |
| QQQ->SPY | SMA275 5% 2x Gold75 | 0.53 | 14.8% | -60.9% | 0.9 |
| QQQ->QQQ | EMA225 0% 3x Gold100 | 0.60 | 23.1% | -80.7% | 6.0 |
| QQQ->QQQ | EMA225 0% 3x Gold75 | 0.60 | 23.0% | -80.2% | 6.0 |
| QQQ->QQQ | EMA225 0% 2x Gold75 | 0.60 | 20.4% | -61.3% | 6.0 |
| QQQ->QQQ | EMA225 0% 2x Gold100 | 0.60 | 20.5% | -62.3% | 6.0 |
| QQQ->QQQ | EMA225 0% 2x Gold50 | 0.60 | 20.3% | -60.3% | 6.0 |

<!-- t_plateau -->
| pair | tolerance | median Sharpe | median CAGR | median switches/yr |
|---|---|---|---|---|
| SPY->SPY | 0% | 0.41 | 11.1% | 7.7 |
| SPY->SPY | 1% | 0.43 | 11.9% | 3.3 |
| SPY->SPY | 2% | 0.44 | 12.1% | 2.0 |
| SPY->SPY | 3% | 0.48 | 13.6% | 1.1 |
| SPY->SPY | 4% | 0.49 | 13.8% | 0.9 |
| SPY->SPY | 5% | 0.49 | 14.1% | 0.7 |
| SPY->QQQ | 0% | 0.53 | 17.5% | 7.7 |
| SPY->QQQ | 1% | 0.55 | 18.5% | 3.3 |
| SPY->QQQ | 2% | 0.53 | 17.7% | 2.0 |
| SPY->QQQ | 3% | 0.56 | 19.1% | 1.1 |
| SPY->QQQ | 4% | 0.56 | 19.3% | 0.9 |
| SPY->QQQ | 5% | 0.57 | 19.5% | 0.7 |
| QQQ->SPY | 0% | 0.43 | 11.8% | 7.4 |
| QQQ->SPY | 1% | 0.43 | 12.0% | 3.7 |
| QQQ->SPY | 2% | 0.42 | 11.7% | 2.6 |
| QQQ->SPY | 3% | 0.41 | 11.3% | 2.0 |
| QQQ->SPY | 4% | 0.43 | 11.8% | 1.7 |
| QQQ->SPY | 5% | 0.45 | 12.5% | 1.5 |
| QQQ->QQQ | 0% | 0.52 | 16.9% | 7.4 |
| QQQ->QQQ | 1% | 0.52 | 17.7% | 3.7 |
| QQQ->QQQ | 2% | 0.52 | 16.8% | 2.6 |
| QQQ->QQQ | 3% | 0.51 | 16.5% | 2.0 |
| QQQ->QQQ | 4% | 0.52 | 17.4% | 1.7 |
| QQQ->QQQ | 5% | 0.53 | 17.4% | 1.5 |

<!-- t_signal -->
| asset | pairs | SPY signal wins on Sharpe | median Sharpe gap | SPY signal wins on CAGR | SPY signal shallower MDD | median MDD gap (pp) |
|---|---:|---|---|---|---|---|
| QQQ | 1320 | 68.7% | +0.021 | 69.2% | 54.0% | +0.8 |
| SPY | 1320 | 67.2% | +0.022 | 65.1% | 48.0% | -0.1 |

| signal -> asset | Sharpe | CAGR | MDD | vol | switches/yr |
|---|---|---|---|---|---|
| SPY->QQQ | 0.63 | 25.1% | -84.3% | 56.1% | 0.7 |
| QQQ->QQQ | 0.47 | 14.7% | -94.1% | 54.3% | 1.7 |
| SPY->SPY | 0.54 | 17.4% | -82.2% | 38.4% | 0.7 |
| QQQ->SPY | 0.36 | 9.3% | -84.0% | 39.0% | 1.7 |

<!-- t_signal_eras -->
| asset | era 1987-99 wins | era 1 median gap | era 2000-26 wins | era 2 median gap |
|---|---|---|---|---|
| QQQ | 78.5% | +0.082 | 45.1% | -0.006 |
| SPY | 66.7% | +0.053 | 57.7% | +0.011 |

<!-- t_from1988 -->
| rule | D+1 CAGR | D+0 CAGR | D+0 minus D+1 pp | D+1 MDD (from 1988) | D+1 MDD (main window) |
|---|---|---|---|---|---|
| post92_spy | 16.6% | 16.3% | -0.32 | -38.5% | -62.9% |
| post92_qqq | 16.5% | 19.0% | +2.47 | -80.2% | -80.2% |
| post83_winner | 17.8% | 17.5% | -0.27 | -38.9% | -65.6% |
| post83_pick | 20.9% | 20.3% | -0.51 | -53.2% | -81.8% |
| post84_cross | 28.2% | 27.6% | -0.63 | -84.3% | -84.3% |
| gayed | 15.6% | 15.3% | -0.29 | -57.4% | -80.0% |
| comment_4pct | 19.9% | 19.5% | -0.39 | -50.0% | -81.8% |

<!-- t_score -->
| rank | rule | score | Sharpe | CAGR | MDD |
|---:|---|---|---|---|---|
| 1 | SMA225 3% 2x Gold50 | 0.091 | 0.52 | 15.4% | -60.4% |
| 2 | SMA225 3% 2x Gold25 | 0.091 | 0.52 | 15.2% | -59.7% |
| 3 | EMA100 5% 2x Gold25 | 0.088 | 0.52 | 15.0% | -63.8% |
| 4 | EMA75 5% 2x Gold50 | 0.088 | 0.53 | 15.2% | -45.7% |
| 5 | EMA75 5% 2x Gold25 | 0.087 | 0.52 | 14.8% | -44.1% |
| 6 | EMA100 5% 2x Gold0 | 0.086 | 0.50 | 14.5% | -62.9% |
| 7 | EMA100 5% 2x Gold50 | 0.086 | 0.53 | 15.5% | -64.7% |
| 8 | EMA200 3% 2x Gold50 | 0.085 | 0.52 | 15.4% | -63.5% |
| 9 | SMA225 3% 2x Gold0 | 0.085 | 0.51 | 14.8% | -58.9% |
| 10 | SMA225 3% 2x Gold75 | 0.084 | 0.52 | 15.6% | -61.2% |

<!-- t_overfit -->
| measure | value |
|---|---|
| PBO, CSCV 16 blocks, 5,280 cells | 0.595 |
| PBO SPY->SPY (1,320 cells) | 0.412 |
| PBO SPY->QQQ (1,320 cells) | 0.432 |
| PBO QQQ->SPY (1,320 cells) | 0.671 |
| PBO QQQ->QQQ (1,320 cells) | 0.791 |
| Spearman of Sharpe, era 1 against era 2 | -0.062 |
| Spearman of CAGR, era 1 against era 2 | 0.078 |
| Spearman of MDD, era 1 against era 2 | 0.231 |
| post's check: score until 2010 against all windows | 0.941 |
| honest check: score until 2010 against windows from 2010 | 0.148 |
| Reality Check / SPA p, SPY->SPY against SMA200 0% | 0.501 / 0.278 |
| Reality Check / SPA p, SPY->QQQ against SMA200 0% | 0.719 / 0.491 |
| Reality Check / SPA p, QQQ->SPY against SMA200 0% | 0.405 / 0.326 |
| Reality Check / SPA p, QQQ->QQQ against SMA200 0% | 0.639 / 0.308 |

<!-- t_costs -->
| rule | no cost | D+1 | cost 2x | cost 3x | D+0 | D+2 |
|---|---|---|---|---|---|---|
| post92_spy | 14.5% / 0.54 | 14.5% / 0.54 | 14.4% / 0.54 | 14.4% / 0.54 | 15.7% / 0.59 | 15.4% / 0.57 |
| post92_qqq | 17.1% / 0.54 | 16.3% / 0.52 | 15.5% / 0.50 | 14.7% / 0.48 | 18.9% / 0.58 | 19.1% / 0.58 |
| post83_winner | 15.7% / 0.57 | 15.6% / 0.57 | 15.5% / 0.57 | 15.4% / 0.56 | 16.9% / 0.62 | 16.5% / 0.60 |
| post83_pick | 17.0% / 0.53 | 17.0% / 0.53 | 17.0% / 0.53 | 16.9% / 0.53 | 19.3% / 0.58 | 18.4% / 0.56 |
| post84_cross | 25.1% / 0.63 | 25.1% / 0.63 | 25.0% / 0.63 | 25.0% / 0.63 | 26.4% / 0.65 | 25.3% / 0.63 |
| gayed | 12.4% / 0.43 | 12.0% / 0.42 | 11.7% / 0.41 | 11.3% / 0.40 | 14.4% / 0.47 | 11.5% / 0.41 |
| comment_4pct | 16.1% / 0.51 | 16.1% / 0.51 | 16.1% / 0.51 | 16.0% / 0.51 | 18.5% / 0.56 | 15.2% / 0.49 |

<!-- t_tax -->
| rule | CAGR before tax (sim, both-sides cost) | after 15% tax | drag pp | MDD after tax | liquidation CAGR |
|---|---|---|---|---|---|
| post92_spy | 14.4% | 12.7% | 1.67 | -63% | 12.7% |
| post92_qqq | 16.3% | 13.8% | 2.48 | -82% | 13.8% |
| post83_winner | 15.5% | 13.7% | 1.81 | -66% | 13.6% |
| post83_pick | 17.0% | 15.1% | 1.89 | -82% | 15.0% |
| post84_cross | 25.0% | 22.7% | 2.31 | -86% | 22.7% |
| gayed | 11.7% | 10.0% | 1.73 | -80% | 9.9% |
| comment_4pct | 16.1% | 14.4% | 1.70 | -82% | 14.2% |

<!-- t_eq5 -->
| variant | CAGR before tax | after 15% tax | MDD after tax | Sharpe after tax (raw, no T-bill deduction) |
|---|---|---|---|---|
| EQ5_3x | 22.4% | 19.8% | -63% | 0.71 |
| EQ5_2x | 18.7% | 16.4% | -54% | 0.76 |
| EQ4_3x | 20.7% | 18.0% | -63% | 0.70 |
| SPY leg | 16.1% | 14.1% | -78% | 0.54 |
| QQQ leg | 21.5% | 19.2% | -85% | 0.60 |
| IWM leg | 14.7% | 12.0% | -88% | 0.48 |
| XLK leg | 19.5% | 16.5% | -87% | 0.56 |
| GLD leg | 12.3% | 11.0% | -61% | 0.50 |

<!-- t_gates -->
| series | pbo | dsr | walk_forward | bootstrap | cost_stress | DSR p (family) | overall |
|---|---|---|---|---|---|---|---|
| post92_spy | fail | fail | pass | pass | pass | 0.776 | fail |
| post92_qqq | fail | fail | pass | pass | pass | 0.874 | fail |
| post83_winner | fail | fail | pass | pass | pass | 0.733 | fail |
| post83_pick | fail | fail | pass | pass | pass | 0.852 | fail |
| post84_cross | fail | fail | pass | pass | pass | 0.742 | fail |
| gayed | fail | fail | pass | pass | pass | 0.958 | fail |
| comment_4pct | fail | fail | pass | pass | pass | 0.882 | fail |
| EQ5_3x | pass | fail | pass | pass | pass | 0.677 | fail |

<!-- t_relative -->
| series | benchmark | end ratio | excess CAGR | ahead 5y | ahead 10y |
|---|---|---|---|---|---|
| post92_spy | SPYSIM | 3.72 | 3.4% | 90% | 97% |
| post92_qqq | QQQSIM | 2.34 | 2.2% | 66% | 75% |
| post83_winner | SPYSIM | 5.50 | 4.4% | 91% | 98% |
| post83_pick | SPYSIM | 8.93 | 5.7% | 93% | 98% |
| post84_cross | QQQSIM | 42.23 | 9.9% | 91% | 98% |
| gayed | SPYSIM | 1.59 | 1.2% | 75% | 94% |
| comment_4pct | SPYSIM | 6.58 | 4.9% | 89% | 98% |
| EQ5_3x | SPYSIM | 54.06 | 10.6% | 95% | 100% |
