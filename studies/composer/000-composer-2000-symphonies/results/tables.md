# Tables (from results/summary.json)

## Funnel

| step | n |
|---|---:|
| listed | 2,702 |
| with a tree (trials) | 2,699 |
| ran cleanly | 2,607 |
| at least 5 years | 2,156 |
| and at least one `if` | 1,946 |
| decay sample | 1,608 |
| paired (250+ sessions before the edit) | 1,608 |

## Reproduction of the official backtests

| measure | value |
|---|---:|
| official backtests | 68 |
| rebuilt | 68 |
| equal on 96% of sessions or more | 91.2% |
| equal on 99% or more | 89.7% |
| median share of equal sessions | 99.9% |
| median |CAGR gap| (points) | 2.45 |
| 25th-75th percentile |gap| | 0.88-3.84 |
| median gap, signed (ours less official) | +2.39 |

## Before and after the last edit

| measure | before | after | QQQ before | QQQ after |
|---|---:|---:|---:|---:|
| Sharpe, median | 1.43 | 0.72 | 0.90 | 0.92 |
| beats QQQ on Sharpe (paired sample) | 0.85 | 0.27 | — | — |
| beats QQQ on the CAGR liquidated after tax | 0.83 | 0.38 | — | — |

Spearman -0.188 (95% interval -0.236 to -0.139, n = 1,608).

## Deciles of the Sharpe before the edit

| decile | n | sh_before | sh_after | q_sh_after | beats_after |
|---|---:|---:|---:|---:|---:|
| D1 | 161 | 0.60 | 0.79 | 0.89 | 37% |
| D2 | 161 | 0.90 | 0.89 | 0.98 | 35% |
| D3 | 161 | 1.07 | 0.75 | 0.93 | 29% |
| D4 | 160 | 1.21 | 0.73 | 0.92 | 29% |
| D5 | 161 | 1.35 | 0.67 | 0.92 | 23% |
| D6 | 161 | 1.52 | 0.73 | 0.92 | 25% |
| D7 | 160 | 1.68 | 0.68 | 0.88 | 23% |
| D8 | 161 | 1.88 | 0.69 | 0.90 | 21% |
| D9 | 161 | 2.19 | 0.69 | 0.94 | 28% |
| D10 | 161 | 2.77 | 0.55 | 0.93 | 19% |

## Complexity (`if` nodes)

| bucket | n | sh_before | sh_after | beats_after |
|---|---:|---:|---:|---:|
| <=5 | 473 | 1.08 | 0.78 | 32% |
| 6-20 | 517 | 1.38 | 0.71 | 25% |
| 21-60 | 280 | 1.71 | 0.77 | 32% |
| 61-200 | 182 | 2.05 | 0.66 | 24% |
| >200 | 156 | 2.22 | 0.64 | 15% |

## Reality Check and SPA

| cohort | n_ids | N | T | rc_p | spa_p |
|---|---:|---:|---:|---:|---:|
| in_sample | 758 | 220 | 3747 | 0.143 | 0.164 |
| oos_2023 | 250 | 46 | 980 | 0.600 | 0.742 |
| oos_2024 | 742 | 113 | 730 | 0.488 | 0.580 |
| oos_2025 | 1314 | 211 | 478 | 0.698 | 0.576 |

## Execution (median over the decay sample)

| mode | Sharpe | CAGR | beats QQQ on Sharpe |
|---|---:|---:|---:|
| close | 1.59 | 54.3% | 91% |
| open | 1.25 | 39.1% | 81% |
| late | 0.95 | 25.0% | 54% |

## Execution by quintile of trades a year

| quintile | n | trades_year | close | open | late | lost |
|---|---:|---:|---:|---:|---:|---:|
| Q1 | 322 | 12.1 | 28.6% | 21.9% | 17.2% | 4.0% |
| Q2 | 321 | 31.2 | 50.8% | 37.1% | 24.1% | 13.8% |
| Q3 | 322 | 52.2 | 58.9% | 41.0% | 24.6% | 16.3% |
| Q4 | 321 | 85.4 | 71.1% | 49.2% | 30.0% | 22.7% |
| Q5 | 322 | 143.3 | 97.7% | 62.6% | 33.0% | 31.4% |

## Costs

| cost | rho | before_beats_qqq | after_beats_qqq | median_cagr | median_sharpe |
|---|---:|---:|---:|---:|---:|
| 5bps | -0.188 | 85% | 27% | 39.1% | 1.25 |
| 10bps | -0.221 | 80% | 19% | 34.4% | 1.15 |
| 15bps | -0.207 | 74% | 13% | 30.2% | 1.06 |

## Sensitivity to the post's tree-size cap (descriptive, added after the first validation round)

| measure | value |
|---|---|
| trees over 2,500 nodes / in the decay sample | 287 / 98 |
| symphonies at or under the cap | 1,510 |
| Spearman, Sharpe before x after | -0.171 (-0.218 to -0.120) |
| beats QQQ before / after | 84.0% / 28.1% |
| best backtest under the cap | `jCGcapZN3bG8vyAvm0Lu`: 5 of 5 required gates, DSR p 0.010 |

## Reality Check judged up to the common end date (descriptive, added after the second validation round)

| cohort | n_ids | N | T | rc_p | spa_p |
|---|---:|---:|---:|---:|---:|
| in_sample | 758 | 757 | 3733 | 0.007 | 0.002 |
| oos_2023 | 250 | 245 | 966 | 0.929 | 0.876 |
| oos_2024 | 742 | 726 | 716 | 0.752 | 0.561 |
| oos_2025 | 1314 | 1292 | 464 | 0.821 | 0.621 |

Common end date 2026-11-06, the last session of 75.6% of the decay sample.


## Gates on the best backtest and the best after the edit

| gate | passed |
|---|---|
| bootstrap | True |
| cost_stress | True |
| dsr | True |
| forward_stress | True |
| oos_block | False |
| pbo | True |
| walk_forward | True |

best_before: `YJgJb9ZToidA1Zl34sLG`, 5 of 5 required.

| gate | passed |
|---|---|
| bootstrap | False |
| cost_stress | True |
| dsr | False |
| forward_stress | True |
| oos_block | True |
| pbo | True |
| walk_forward | True |

best_after: `615tjXQOKbRptHF6bjQi`, 3 of 5 required.


## Robustness (sample of 50)

| measure | value |
|---|---|
| ablated | 50 |
| dead_share_median | 0.000 |
| fragility_median | 0.166 |
| max_abs_delta_median | 0.555 |
| partial_fragility_decay | 0.235 |
| perturbed | 50 |
| sample | 50 |
| share_ge_mean | 0.122 |
| share_ge_median | 0.070 |
| share_ge_zero | 12 |
| spearman_fragility_after | -0.122 |
| spearman_fragility_before | 0.837 |
| spearman_fragility_decay | 0.736 |
| synthetic median_sharpe_diff | 0.079 |
| synthetic p_mean | 0.587 |
| synthetic p_median | 0.620 |
| synthetic sample | 50 |
| synthetic share_p_above_half | 0.600 |
| synthetic with_paths | 50 |

## Verdicts

| hypothesis | holds |
|---|---|
| H1 | False |
| H10 | False |
| H2 | True |
| H3 | True |
| H4 | True |
| H5 | True |
| H6 | False |
| H7 | True |
| H8 | False |
| H9 | True |

## The post against the rebuilt

| cell | post or legacy | rebuilt |
|---|---|---|
| strategies listed / with a tree / ran cleanly | 2,702 / 2,699 / 2,036 | 2,702 / 2,699 / 2,607 |
| decay sample (>= 5 years, a condition, vol >= 8%, no duplicate, >= 1 year after the edit) | 1,571 | 1,608 |
| official backtests compared / allocation equal on 96% of days or more | 38 / 34 | 68 / 62 |
| first rebuilt symphony: allocation equal on (sessions) | 99.3% (3,746) | 99.9% (3,746) |
| beats QQQ on Sharpe before / after the last edit | 79% / 31% | 85% / 27% |
| Spearman, Sharpe before x after (gross) | -0.20 | -0.19 |
| Spearman after tax / excess over QQQ | -0.22 / -0.23 (legacy) | -0.23 / -0.19 |
| within edit quarters: weighted Spearman / share negative | -0.21 / 87% (legacy) | -0.19 / 77% |
| D1 Sharpe before / after / beats QQQ | 0.54 / 0.78 / 42% | 0.60 / 0.79 / 37% |
| D10 Sharpe before / after / beats QQQ | 2.57 / 0.53 / 17% | 2.77 / 0.55 / 19% |
| <= 5 conditions: Sharpe after / beats QQQ | 0.79 / 38% | 0.78 / 32% |
| 61-200 conditions: Sharpe after / beats QQQ | 0.56 / 22% | 0.66 / 24% |
| Reality Check / SPA p, in-sample | 0.02 / 0.008 (the post says 0.02; 0.008 is the legacy's SPA) | 0.143 / 0.164 |
| Reality Check / SPA p, out of sample 2023, 2024, 2025 | 0.90/0.70, 0.77/0.78, 0.67/0.64 (legacy; the post: p between 0.64 and 0.90) | 0.60/0.74, 0.49/0.58, 0.70/0.58 |
| first symphony CAGR: same close / next open / one day late | 44.6% / 34.2% / 15.9% (legacy; the post: 45% / 34% / 16%) | 46.9% / 30.1% / 14.2% |
| first symphony CAGR at the next open with 20 bps a side | 19.1% (28.4% at the same close) (legacy; the post: 19%) | 16.9% |
| first symphony Sharpe after its edit, and QQQ's | 0.48 / 0.58 (legacy) | 0.67 / 0.78 |
| the next open lowers the Sharpe (share of the sample) | 88% (legacy, a different universe: 402 screened symphonies, Sharpe after tax) | 95% |
