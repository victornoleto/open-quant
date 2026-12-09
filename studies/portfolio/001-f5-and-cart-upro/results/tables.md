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

<!-- t_bars -->
| H | C | A | P(CAGR C > A) | CAGR gap | drawdown gap | verdict | registered |
|---|---|---|---|---|---|---|---|
| H1 | CART | F5 | 0.824 | +1.10 pp | +6.4 pp | holds | holds |
| H2 | F5 | SPY | 1.000 | +4.51 pp | +8.2 pp | holds | holds |
| H3 | CART | SPY | 1.000 | +5.61 pp | +14.5 pp | holds | holds |

<!-- t_gates -->
| portfolio | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | required passed | verdict A |
|---|---|---|---|---|---|---|---|---|---|
| F5 | pass | fail | pass | pass | pass | pass | fail | 4 of 5 | no |
| CART | pass | fail | pass | pass | pass | fail | fail | 4 of 5 | no |

<!-- t_secondary -->
| RSST scenario | window | excess | interval low | interval high | passes |
|---|---|---|---|---|---|
| main (0 pp) | base | 4.18% | 1.91% | 6.53% | yes |
| main (0 pp) | long | 1.53% | -1.35% | 4.41% | no |
| legacy (2 pp) | base | 3.47% | 1.21% | 5.79% | yes |
| legacy (2 pp) | long | 0.81% | -2.03% | 3.66% | no |
| harsher (4 pp) | base | 2.76% | 0.52% | 5.06% | yes |
| harsher (4 pp) | long | 0.10% | -2.71% | 2.92% | no |

Verdict by scenario: {'main': 'C', 'legacy': 'C', 'harsher': 'C'}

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

<!-- t_slice -->
| measure | CART-UPRO | no slice | gap |
|---|---|---|---|
| CAGR after tax | 13.71% | 12.81% | +0.90 pp |
| maximum drawdown | -40.6% | -46.4% | +5.8 pp |
| P(CAGR higher) | 0.812 | — | bar < 0.95 |
| P(maximum drawdown at least 5 points shallower) | 0.198 | — | bar < 0.95 |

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

<!-- t_subwindows -->
| window | F5 | CART | 45/35 | SPY | F5 - SPY | CART - F5 | F5 drawdown | CART drawdown | SPY drawdown |
|---|---|---|---|---|---|---|---|---|---|
| 2000-2012 | 8.66% | 9.86% | 9.51% | 1.77% | +6.89 pp | +1.19 pp | -47.0% | -40.6% | -55.1% |
| 2013-2026 | 16.32% | 17.28% | 17.30% | 14.27% | +2.05 pp | +0.96 pp | -35.3% | -33.9% | -33.7% |
| 1988-1999 (1987-12-31 to 1999-12-31) | 20.81% | — | — | 18.98% | +1.82 pp | — | -16.7% | — | -19.2% |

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

<!-- t_integrity -->
| identity | this study | study portfolio/000 | abs diff |
|---|---|---|---|
| CART_cagr | 0.137144 | 0.137144 | 0.00e+00 |
| CART_mdd | -0.405929 | -0.405929 | 0.00e+00 |
| CART45_cagr | 0.135557 | 0.135557 | 0.00e+00 |
| SPY_cagr | 0.081060 | 0.081060 | 0.00e+00 |
| long frame = base frame from 1999-12-31 (max abs diff of the levels) | — | — | 7.11e-15 |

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
