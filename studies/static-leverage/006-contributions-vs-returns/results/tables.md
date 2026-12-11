## Calculator (post-06, post-01, post-04)

| check | value | largest gap |
|---|---|---|
| cells within $0.01 of the sheet's recurrence | 120 of 120 | $0.00 |
| cells within $0.10 of the closed form | 120 of 120 | $0.08 |
| 8.45%: first year A is ahead | None |  |
| 12%: first year A is ahead | 19 |  |
| 0 + 1,000 passes 50,000 + 500 in year | 12 |  |

## Market parity

| image | series | metric | post value (%) | rebuilt (%) | diff (pp) | pass |
|---|---|---|---:|---:|---:|---|
| post_03 | VTISIM | cagr_nominal | 10.66 | 10.91 | +0.25 | yes |
| post_03 | VTISIM | max_drawdown | -50.89 | -50.82 | +0.07 | yes |
| post_03 | VTISIM | cagr_real | 6.45 | 6.69 | +0.24 | yes |
| post_02 | QQQ | cagr | 18.24 | 18.11 | -0.13 | yes |
| post_02 | QQQ | max_drawdown | -32.58 | -32.58 | +0.00 | yes |
| post_02 | VOO | cagr | 13.48 | 13.43 | -0.05 | yes |
| post_02 | VOO | max_drawdown | -23.91 | -23.91 | -0.00 | yes |
| post_02 | SCHG | cagr | 15.78 | 15.69 | -0.09 | yes |
| post_02 | SCHG | max_drawdown | -31.80 | -31.80 | -0.00 | yes |
| post_05 | QQQ | cagr | 19.66 | 19.34 | -0.32 | no |
| post_05 | QQQ | max_drawdown | -32.58 | -32.58 | +0.00 | yes |
| post_05 | SCHG | cagr | 17.27 | 17.00 | -0.27 | yes |
| post_05 | SCHG | max_drawdown | -31.80 | -31.80 | -0.00 | yes |

## Break-even return r*

| years | r* | r* over 6.45% |
|---|---:|---:|
| 10 | 17.01% | 2.64x |
| 20 | 11.68% | 1.81x |
| 30 | 9.80% | 1.52x |
| 40 | 8.86% | 1.37x |

## LONG, 10 years (base)

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 1067 | 100.0% | 100.0% | 0.52 | 0.53 | 0.54 | 1.00 | 1.00 | 1.00 | 0.00 | -0.01 |
| SPY2X | 1067 | 86.1% | 74.7% | 0.37 | 0.64 | 1.23 | 0.73 | 1.18 | 2.17 | 1.95 | 3.23 |
| SPY3X | 1067 | 66.4% | 28.1% | 0.24 | 0.67 | 2.97 | 0.48 | 1.29 | 4.74 | 0.79 | 4.18 |
| SCV | 1067 | 98.1% | 92.7% | 0.43 | 0.60 | 0.95 | 0.82 | 1.11 | 1.76 | 3.46 | 2.41 |

## LONG, 20 years (base)

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 947 | 100.0% | 100.0% | 0.51 | 0.52 | 0.53 | 1.00 | 1.00 | 1.00 | 0.00 | -0.04 |
| SPY2X | 947 | 67.5% | 45.1% | 0.35 | 0.70 | 2.22 | 0.68 | 1.35 | 4.24 | 1.14 | 2.54 |
| SPY3X | 947 | 56.1% | 20.5% | 0.21 | 0.74 | 9.48 | 0.40 | 1.47 | 17.73 | -0.82 | 2.98 |
| SCV | 947 | 81.3% | 42.0% | 0.42 | 0.81 | 1.25 | 0.80 | 1.54 | 2.36 | 3.25 | 3.83 |

## LONG, 30 years (base)

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 827 | 100.0% | 100.0% | 0.51 | 0.52 | 0.52 | 1.00 | 1.00 | 1.00 | 0.00 | -0.00 |
| SPY2X | 827 | 68.8% | 21.9% | 0.39 | 0.75 | 3.14 | 0.73 | 1.41 | 6.02 | 1.14 | 1.91 |
| SPY3X | 827 | 59.1% | 11.6% | 0.19 | 0.73 | 16.88 | 0.37 | 1.35 | 33.33 | -0.78 | 1.76 |
| SCV | 827 | 46.9% | 5.4% | 0.58 | 1.03 | 1.89 | 1.10 | 1.94 | 3.57 | 3.64 | 3.51 |

## LONG, 40 years (base)

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 707 | 100.0% | 100.0% | 0.51 | 0.51 | 0.52 | 1.00 | 1.00 | 1.00 | 0.00 | -0.00 |
| SPY2X | 707 | 63.8% | 19.4% | 0.42 | 0.85 | 2.80 | 0.84 | 1.61 | 5.57 | 1.48 | 1.80 |
| SPY3X | 707 | 61.1% | 1.1% | 0.14 | 0.71 | 11.51 | 0.29 | 1.32 | 22.67 | 0.24 | 1.18 |
| SCV | 707 | 14.9% | 0.0% | 0.67 | 1.62 | 2.41 | 1.27 | 3.09 | 4.62 | 4.28 | 4.15 |

## MODERN, 10 years (base)

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 371 | 100.0% | 100.0% | 0.52 | 0.53 | 0.54 | 1.00 | 1.00 | 1.00 | 0.00 | -0.03 |
| SPY2X | 371 | 94.6% | 81.9% | 0.36 | 0.71 | 1.01 | 0.72 | 1.33 | 1.84 | 2.22 | 5.08 |
| SPY3X | 371 | 63.1% | 28.0% | 0.23 | 0.85 | 1.73 | 0.44 | 1.58 | 3.12 | 0.79 | 8.31 |
| SCV | 371 | 99.2% | 88.9% | 0.39 | 0.54 | 0.95 | 0.74 | 1.02 | 1.77 | 0.11 | 0.15 |
| QQQ | 371 | 94.9% | 64.7% | 0.48 | 0.66 | 1.00 | 0.92 | 1.24 | 1.86 | 3.83 | 3.93 |
| NTSX_GDE | 371 | 100.0% | 100.0% | 0.45 | 0.57 | 0.78 | 0.84 | 1.07 | 1.45 | 1.24 | 1.34 |

## MODERN, 20 years (base)

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 251 | 100.0% | 100.0% | 0.51 | 0.52 | 0.52 | 1.00 | 1.00 | 1.00 | 0.00 | -0.00 |
| SPY2X | 251 | 83.7% | 45.0% | 0.34 | 0.63 | 1.16 | 0.64 | 1.21 | 2.27 | 0.07 | 1.61 |
| SPY3X | 251 | 65.7% | 3.6% | 0.15 | 0.59 | 2.02 | 0.29 | 1.18 | 4.04 | -3.43 | 1.16 |
| SCV | 251 | 92.8% | 35.9% | 0.37 | 0.69 | 1.03 | 0.71 | 1.31 | 1.98 | 3.03 | 2.48 |
| QQQ | 251 | 100.0% | 29.5% | 0.63 | 0.73 | 0.94 | 1.20 | 1.38 | 1.83 | 2.83 | 2.92 |
| NTSX_GDE | 251 | 100.0% | 100.0% | 0.57 | 0.71 | 0.87 | 1.10 | 1.36 | 1.67 | 2.60 | 2.55 |

## MODERN, 30 years (base)

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 131 | 100.0% | 100.0% | 0.51 | 0.52 | 0.52 | 1.00 | 1.00 | 1.00 | 0.00 | 0.01 |
| SPY2X | 131 | 83.2% | 0.0% | 0.62 | 0.82 | 1.06 | 1.20 | 1.57 | 2.07 | 2.04 | 2.39 |
| SPY3X | 131 | 66.4% | 0.0% | 0.44 | 0.83 | 1.50 | 0.87 | 1.62 | 3.02 | 0.90 | 2.44 |
| SCV | 131 | 100.0% | 0.0% | 0.49 | 0.62 | 0.85 | 0.92 | 1.18 | 1.63 | 1.58 | 0.98 |
| QQQ | 131 | 42.0% | 0.0% | 0.90 | 1.01 | 1.20 | 1.72 | 1.91 | 2.23 | 3.50 | 3.41 |
| NTSX_GDE | 131 | 100.0% | 100.0% | 0.72 | 0.76 | 0.86 | 1.38 | 1.48 | 1.66 | 1.63 | 2.05 |

## Robustness: share of 20-year windows in which B is ahead

| window | vehicle | base | d_plus_1 | cost_2x | cost_3x |
|---|---|---|---|---|---|
| LONG | SPY2X | 67.5% | 67.5% | 73.2% | 78.4% |
| LONG | SPY3X | 56.1% | 56.3% | 58.9% | 61.8% |
| LONG | SCV | 81.3% | 81.2% | 83.6% | 87.1% |
| MODERN | SPY2X | 83.7% | 83.7% | 93.2% | 99.6% |
| MODERN | SPY3X | 65.7% | 66.5% | 72.1% | 77.3% |
| MODERN | SCV | 92.8% | 92.8% | 94.8% | 99.2% |
| MODERN | QQQ | 100.0% | 100.0% | 100.0% | 100.0% |
| MODERN | NTSX_GDE | 100.0% | 100.0% | 100.0% | 100.0% |

## Eras (by start): share of windows in which B is ahead

| window | years | vehicle | before_1950 | 1950_to_1985 | since_1986 |
|---|---:|---|---|---|---|
| LONG | 10 | SPY2X | 61.7% (n 264) | 93.8% (n 432) | 94.6% (n 371) |
| LONG | 10 | SPY3X | 45.5% (n 264) | 82.2% (n 432) | 63.1% (n 371) |
| LONG | 10 | SCV | 100.0% (n 264) | 96.1% (n 432) | 99.2% (n 371) |
| LONG | 20 | SPY2X | 13.3% (n 264) | 91.2% (n 432) | 83.7% (n 251) |
| LONG | 20 | SPY3X | 9.5% (n 264) | 78.9% (n 432) | 65.7% (n 251) |
| LONG | 20 | SCV | 97.0% (n 264) | 65.0% (n 432) | 92.8% (n 251) |
| LONG | 30 | SPY2X | 15.5% (n 264) | 97.0% (n 432) | 83.2% (n 131) |
| LONG | 30 | SPY3X | 1.5% (n 264) | 92.1% (n 432) | 66.4% (n 131) |
| LONG | 30 | SCV | 60.6% (n 264) | 22.5% (n 432) | 100.0% (n 131) |
| LONG | 40 | SPY2X | 23.1% (n 264) | 90.3% (n 432) | 0.0% (n 11) |
| LONG | 40 | SPY3X | 10.6% (n 264) | 93.5% (n 432) | 0.0% (n 11) |
| LONG | 40 | SCV | 0.0% (n 264) | 21.8% (n 432) | 100.0% (n 11) |
| MODERN | 10 | SPY2X | n/a | n/a | 94.6% (n 371) |
| MODERN | 10 | SPY3X | n/a | n/a | 63.1% (n 371) |
| MODERN | 10 | SCV | n/a | n/a | 99.2% (n 371) |
| MODERN | 10 | QQQ | n/a | n/a | 94.9% (n 371) |
| MODERN | 10 | NTSX_GDE | n/a | n/a | 100.0% (n 371) |
| MODERN | 20 | SPY2X | n/a | n/a | 83.7% (n 251) |
| MODERN | 20 | SPY3X | n/a | n/a | 65.7% (n 251) |
| MODERN | 20 | SCV | n/a | n/a | 92.8% (n 251) |
| MODERN | 20 | QQQ | n/a | n/a | 100.0% (n 251) |
| MODERN | 20 | NTSX_GDE | n/a | n/a | 100.0% (n 251) |
| MODERN | 30 | SPY2X | n/a | n/a | 83.2% (n 131) |
| MODERN | 30 | SPY3X | n/a | n/a | 66.4% (n 131) |
| MODERN | 30 | SCV | n/a | n/a | 100.0% (n 131) |
| MODERN | 30 | QQQ | n/a | n/a | 42.0% (n 131) |
| MODERN | 30 | NTSX_GDE | n/a | n/a | 100.0% (n 131) |

## Head start: C (0 + 1,000) against D (50,000 + 500), SPY

| window | years | C ahead | C never ahead | C/D median | C/D p5 | C/D p95 | first year ahead (median) |
|---|---|---|---|---:|---:|---:|---:|
| LONG | 10 | 35.4% | 64.6% | 0.92 | 0.75 | 1.20 | 8.1 |
| LONG | 20 | 81.3% | 18.7% | 1.16 | 0.90 | 1.43 | 10.5 |
| LONG | 30 | 92.7% | 7.3% | 1.19 | 0.98 | 1.49 | 12.8 |
| LONG | 40 | 96.7% | 3.3% | 1.26 | 1.02 | 1.52 | 11.9 |
| MODERN | 10 | 32.3% | 67.7% | 0.88 | 0.78 | 1.18 | 8.2 |
| MODERN | 20 | 98.8% | 1.2% | 1.15 | 1.02 | 1.42 | 12.3 |
| MODERN | 30 | 100.0% | 0.0% | 1.16 | 1.10 | 1.24 | 16.4 |

## Relative to SPY

| vehicle | window | end vs SPY | excess CAGR | days above | 10y P(ahead) | 10y median ratio | 20y P(ahead) | 20y median ratio |
|---|---|---:|---|---|---|---:|---|---:|
| SPY2X | LONG | 2.67 | 1.0% | 65.0% | 63.5% | 1.21 | 58.6% | 1.24 |
| SPY2X | MODERN | 2.52 | 2.3% | 83.0% | 65.8% | 1.15 | 47.5% | 0.98 |
| SPY3X | LONG | 0.31 | -1.2% | 2.0% | 52.4% | 1.09 | 46.7% | 0.87 |
| SPY3X | MODERN | 1.73 | 1.3% | 37.9% | 49.0% | 0.95 | 30.1% | 0.48 |
| SCV | LONG | 9.03 | 2.2% | 84.8% | 76.7% | 1.39 | 95.6% | 1.83 |
| SCV | MODERN | 1.29 | 0.6% | 67.8% | 53.9% | 1.03 | 83.7% | 1.73 |
| QQQ | MODERN | 2.92 | 2.7% | 85.6% | 89.4% | 1.43 | 96.2% | 1.72 |
| NTSX_GDE | MODERN | 1.67 | 1.3% | 63.9% | 66.4% | 1.12 | 98.6% | 1.63 |

## Gates (each vehicle's own curve)

| vehicle | window | pbo | dsr | walk_forward | bootstrap | cost_stress | all five |
|---|---|---|---|---|---|---|---|
| SPY | 1928-01-03 to 2026-11-27 | yes | yes | yes | yes | yes | yes |
| SPY2X | 1928-01-03 to 2026-11-27 | yes | yes | yes | yes | yes | yes |
| SPY3X | 1928-01-03 to 2026-11-27 | yes | yes | yes | yes | yes | yes |
| SCV | 1928-01-03 to 2026-11-27 | yes | yes | yes | yes | yes | yes |
| QQQ | 1986-01-02 to 2026-11-27 | yes | yes | yes | yes | yes | yes |
| NTSX_GDE | 1986-01-02 to 2026-11-27 | yes | yes | yes | yes | yes | yes |

## Legacy simulation

| line | version | final USD | multiplier BRL | IRR |
|---|---|---:|---:|---:|
| BENCH_SPYSIM_buyhold | legacy JSON | 11,841,171 | 16.12 | 9.01% |
| BENCH_SPYSIM_buyhold | rebuilt, fixed 5.0 | 11,874,997 | 16.17 | 10.96% |
| BENCH_SPYSIM_buyhold | rebuilt, PTAX | 51,293,078 | 69.41 | 15.96% |
| BENCH_SPYSIM_buyhold | since 1994-07, fixed 5.0 | 4,552,337 | 7.83 | 10.71% |
| BENCH_SPYSIM_buyhold | since 1994-07, PTAX | 14,714,952 | 25.15 | 16.04% |
| V1_NTSX_GDE_67_33 | legacy JSON | 36,892,156 | 50.23 | 12.13% |
| V1_NTSX_GDE_67_33 | rebuilt, fixed 5.0 | 21,210,016 | 28.88 | 12.97% |
| V1_NTSX_GDE_67_33 | rebuilt, PTAX | 93,011,064 | 125.86 | 17.98% |
| V1_NTSX_GDE_67_33 | since 1994-07, fixed 5.0 | 7,927,123 | 13.63 | 13.27% |
| V1_NTSX_GDE_67_33 | since 1994-07, PTAX | 26,645,220 | 45.54 | 18.70% |
