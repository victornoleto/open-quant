<!-- t_data -->
| item | value |
|---|---|
| series end (simulated total returns) | 2026-11-27 |
| parity cut (the legacy's end for the rulers) | 2026-09-30 |
| sessions of SPYSIM | 35,489 |
| first session of the legs | SPY 1885-03-20, QQQ 1986-01-02, CASH 1885-03-20, UPRO 1885-03-20, SSO 1885-03-20, QLD 1986-01-02, TQQQ 1986-01-02, IEF 1962-01-02, ZROZ 1962-01-02, QLD12 1986-01-02, TQQQ12 1986-01-02 |
| share of sessions on since 1986 (SMA200 +-2% / stretched / Aroon(180) +-60 / base) | 74.2% / 14.6% / 83.9% / 78.8% |

<!-- t_kelly -->
| sample | mu (excess) | sigma | k* | g(1x) / g(2x) / g(3x), formula | g(1x) / g(2x) / g(3x), realised | cost of 2x / 3x | sigma at which 3x meets 1x |
|---|---|---|---|---|---|---|---|
| Nasdaq-100, 1986 to 2026-09 | 14.0% | 25.6% | 2.12 | 13.79% / 15.71% / 12.27% | 13.79% / 15.70% / 12.21% | 2.18% / 3.14% | 24.9% |
| S&P 500, 1928 to 2026-09 | 8.2% | 18.6% | 2.37 | 9.78% / 10.17% / 8.28% | 9.77% / 10.17% / 8.05% | 2.61% / 4.04% | 17.6% |

<!-- t_kelly_mc -->
| leg | median log growth a year in C5a (Student-t paths), 20 years |
|---|---|
| 1x | 13.77% |
| 2x | 15.58% |
| 3x | 11.89% |

<!-- t_windows -->
**Nasdaq sample (1986 to 2026-09)**, share of windows that end above the 1x index, lump sum

| horizon | windows | independent | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---:|---:|---|---|---|---|---|---|---|---|---|
| 3y | 441 | 13.6 | 67% | 61% | 61% | 63% | 69% | 71% | 76% | 70% | 62% |
| 5y | 417 | 8.1 | 66% | 61% | 62% | 68% | 74% | 79% | 82% | 76% | 66% |
| 10y | 357 | 4.1 | 63% | 57% | 72% | 83% | 90% | 95% | 94% | 85% | 78% |
| 15y | 297 | 2.7 | 40% | 38% | 88% | 94% | 96% | 100% | 100% | 100% | 97% |
| 20y | 237 | 2.0 | 28% | 27% | 100% | 100% | 100% | 100% | 100% | 100% | 96% |
| 30y | 117 | 1.4 | 91% | 0% | 100% | 100% | 100% | 100% | 100% | 100% | 95% |

**S&P sample (1928 to 2026-09)**, share of windows that end above the 1x index, lump sum

| horizon | windows | independent | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---:|---:|---|---|---|---|---|---|---|---|---|
| 3y | 1134 | 32.8 | 61% | 58% | 65% | 67% | 66% | 58% | 61% | 56% | 67% |
| 5y | 1110 | 19.7 | 59% | 54% | 73% | 73% | 71% | 58% | 61% | 57% | 73% |
| 10y | 1050 | 9.8 | 58% | 50% | 82% | 80% | 70% | 63% | 70% | 62% | 80% |
| 15y | 990 | 6.6 | 60% | 50% | 88% | 84% | 75% | 66% | 72% | 67% | 84% |
| 20y | 930 | 4.9 | 53% | 43% | 93% | 86% | 81% | 67% | 72% | 72% | 86% |
| 30y | 810 | 3.3 | 57% | 43% | 98% | 92% | 90% | 57% | 76% | 68% | 92% |

<!-- t_windows_monthly -->
| sample | horizon | windows | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---|---:|---|---|---|---|---|---|---|---|---|
| NDX | 3y | 441 | 70% | 64% | 61% | 65% | 69% | 71% | 76% | 72% | 62% |
| NDX | 5y | 417 | 69% | 64% | 63% | 68% | 73% | 80% | 85% | 79% | 68% |
| NDX | 10y | 357 | 64% | 61% | 73% | 83% | 94% | 96% | 96% | 87% | 81% |
| NDX | 15y | 297 | 49% | 50% | 86% | 98% | 98% | 100% | 100% | 100% | 97% |
| NDX | 20y | 237 | 49% | 49% | 100% | 100% | 100% | 100% | 100% | 100% | 99% |
| NDX | 30y | 117 | 91% | 58% | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| SPX | 3y | 1134 | 61% | 59% | 65% | 68% | 66% | 58% | 61% | 57% | 68% |
| SPX | 5y | 1110 | 60% | 56% | 72% | 74% | 73% | 59% | 60% | 58% | 74% |
| SPX | 10y | 1050 | 61% | 56% | 84% | 82% | 73% | 65% | 72% | 63% | 82% |
| SPX | 15y | 990 | 63% | 55% | 89% | 84% | 77% | 67% | 73% | 72% | 84% |
| SPX | 20y | 930 | 62% | 52% | 91% | 88% | 84% | 70% | 75% | 75% | 88% |
| SPX | 30y | 810 | 62% | 50% | 97% | 88% | 88% | 60% | 75% | 73% | 88% |

<!-- t_windows_20 -->
| sample | strategy | median ratio to the 1x index | 5th percentile | worst | share below the capital | median max drawdown | worst entry |
|---|---|---|---|---|---|---|---|
| NDX | X2_BH | 0.59 | 0.36 | 0.25 | 2.1% | -99% | 2000-03-20 |
| NDX | X3_BH | 0.10 | 0.03 | 0.02 | 60.8% | -100% | 2000-03-20 |
| NDX | SMA_X2 | 3.09 | 1.23 | 1.02 | 0.0% | -65% | 2002-09-24 |
| NDX | TAT-NDX200 | 3.54 | 1.68 | 1.08 | 0.0% | -85% | 1987-09-01 |
| NDX | R08 | 6.04 | 2.39 | 2.13 | 0.0% | -67% | 2002-09-24 |
| NDX | MIX-50 | 2.15 | 1.41 | 1.06 | 0.0% | -85% | 1989-05-31 |
| NDX | AROON_X2 | 5.55 | 1.98 | 1.73 | 0.0% | -78% | 2002-09-24 |
| NDX | AROON_X3 | 6.69 | 2.79 | 1.83 | 0.0% | -95% | 2000-03-20 |
| NDX | TAT-SMA200 | 2.29 | 1.17 | 0.47 | 0.0% | -58% | 1987-09-01 |
| SPX | X2_BH | 1.05 | 0.42 | 0.23 | 1.9% | -77% | 1929-09-05 |
| SPX | X3_BH | 0.73 | 0.14 | 0.02 | 12.6% | -92% | 1929-09-05 |
| SPX | SMA_X2 | 1.81 | 0.95 | 0.70 | 0.0% | -45% | 1974-10-04 |
| SPX | TAT-NDX200 | 3.14 | 0.70 | 0.53 | 0.0% | -60% | 1975-01-06 |
| SPX | R08 | 1.91 | 0.64 | 0.43 | 0.0% | -56% | 1980-11-28 |
| SPX | MIX-50 | 1.21 | 0.51 | 0.43 | 0.2% | -58% | 1965-01-28 |
| SPX | AROON_X2 | 1.37 | 0.62 | 0.54 | 0.0% | -59% | 1971-02-05 |
| SPX | AROON_X3 | 1.72 | 0.32 | 0.21 | 1.1% | -78% | 1971-02-05 |
| SPX | TAT-SMA200 | 3.14 | 0.70 | 0.53 | 0.0% | -60% | 1975-01-06 |

<!-- t_telltale -->
**Nasdaq-100 against QQQSIM**

| strategy | final ratio since the warm-up | share of days ahead | worst relative drawdown | P(ahead) 10y | P(ahead) 20y | P(ahead) 30y | median excess a year, 20y | 10th pct excess a year, 20y | ratio since the 2000 peak |
|---|---|---|---|---|---|---|---|---|---|
| X2_BH | 1.91 | 44% | -95% | 0.64 | 0.29 | 0.92 | -2.6 | -4.6 | 0.39 |
| X3_BH | 0.40 | 16% | -100% | 0.58 | 0.27 | 0.00 | -11.6 | -14.9 | 0.03 |
| SPY_BH | 0.31 | 13% | -80% | 0.10 | 0.04 | 0.00 | -2.7 | -3.8 | 1.27 |
| SMA_X2 | 4.38 | 69% | -66% | 0.78 | 1.00 | 1.00 | +7.1 | +2.8 | 3.46 |
| TAT-NDX200 | 7.41 | 68% | -85% | 0.86 | 1.00 | 1.00 | +8.1 | +5.2 | 3.68 |
| R08 | 32.16 | 72% | -78% | 0.95 | 1.00 | 1.00 | +12.1 | +7.1 | 14.20 |
| AROON_X2 | 22.98 | 93% | -67% | 0.95 | 1.00 | 1.00 | +9.5 | +4.5 | 4.68 |
| AROON_X3 | 47.39 | 82% | -83% | 0.88 | 1.00 | 1.00 | +10.8 | +6.3 | 3.63 |
| TAT-SMA200 | 2.05 | 52% | -90% | 0.84 | 0.96 | 1.00 | +5.6 | +2.6 | 12.83 |
| MIX-50 | 1.92 | 96% | -73% | 0.66 | 0.65 | 1.00 | +0.3 | -0.7 | 0.72 |

**S&P 500 against SPYSIM**

| strategy | final ratio since the warm-up | share of days ahead | worst relative drawdown | P(ahead) 10y | P(ahead) 20y | P(ahead) 30y | median excess a year, 20y | 10th pct excess a year, 20y |
|---|---|---|---|---|---|---|---|---|
| X2_BH | 1.02 | 28% | -91% | 0.58 | 0.54 | 0.57 | +0.3 | -3.5 |
| X3_BH | 0.09 | 1% | -100% | 0.50 | 0.43 | 0.43 | -1.6 | -8.4 |
| SPY_BH | 1.00 | 100% | -0% | 0.06 | 0.02 | 0.00 | -0.0 | -0.0 |
| SMA_X2 | 59.96 | 99% | -66% | 0.86 | 0.98 | 1.00 | +4.2 | +1.1 |
| TAT-NDX200 | 500.10 | 98% | -80% | 0.83 | 0.91 | 0.98 | +7.4 | +0.3 |
| R08 | 132.65 | 96% | -80% | 0.77 | 0.92 | 1.00 | +5.2 | +0.4 |
| AROON_X2 | 5.62 | 85% | -71% | 0.74 | 0.77 | 0.84 | +2.3 | -1.6 |
| AROON_X3 | 9.96 | 80% | -83% | 0.64 | 0.74 | 0.72 | +3.4 | -4.2 |
| TAT-SMA200 | 500.10 | 98% | -80% | 0.83 | 0.91 | 0.98 | +7.4 | +0.3 |
| MIX-50 | 1.21 | 66% | -65% | 0.61 | 0.58 | 0.56 | +0.5 | -2.5 |

<!-- t_mc_c1 -->
| years | strategy | P(above the 1x index) | median ratio | 5th percentile | P(below the capital) | median max drawdown | P(drawdown worse than -80%) | median wealth |
|---|---|---|---|---|---|---|---|---|
| 10 | X2_BH | 0.61 | 1.27 | 0.27 | 0.17 | -76% | 0.40 | 4.6 |
| 10 | X3_BH | 0.49 | 0.98 | 0.03 | 0.30 | -91% | 0.82 | 3.5 |
| 10 | SMA_X2 | 0.52 | 1.04 | 0.30 | 0.13 | -61% | 0.07 | 3.6 |
| 10 | TAT-NDX200 | 0.51 | 1.04 | 0.13 | 0.23 | -80% | 0.49 | 3.5 |
| 10 | R08 | 0.49 | 0.97 | 0.14 | 0.22 | -75% | 0.36 | 3.3 |
| 10 | MIX-50 | 0.69 | 1.23 | 0.62 | 0.08 | -59% | 0.05 | 4.4 |
| 10 | AROON_X2 | 0.53 | 1.07 | 0.25 | 0.18 | -72% | 0.27 | 3.6 |
| 10 | AROON_X3 | 0.46 | 0.87 | 0.06 | 0.31 | -88% | 0.75 | 3.0 |
| 10 | TAT-SMA200 | 0.42 | 0.83 | 0.16 | 0.19 | -64% | 0.15 | 2.8 |
| 20 | X2_BH | 0.63 | 1.54 | 0.19 | 0.09 | -85% | 0.67 | 21.4 |
| 20 | X3_BH | 0.47 | 0.84 | 0.01 | 0.25 | -97% | 0.97 | 11.7 |
| 20 | SMA_X2 | 0.50 | 1.00 | 0.18 | 0.05 | -70% | 0.18 | 13.1 |
| 20 | TAT-NDX200 | 0.50 | 0.98 | 0.05 | 0.15 | -87% | 0.78 | 12.9 |
| 20 | R08 | 0.45 | 0.84 | 0.06 | 0.14 | -84% | 0.63 | 11.1 |
| 20 | MIX-50 | 0.75 | 1.48 | 0.57 | 0.03 | -67% | 0.13 | 20.1 |
| 20 | AROON_X2 | 0.51 | 1.03 | 0.13 | 0.10 | -81% | 0.52 | 13.8 |
| 20 | AROON_X3 | 0.43 | 0.68 | 0.01 | 0.24 | -94% | 0.95 | 9.0 |
| 20 | TAT-SMA200 | 0.37 | 0.63 | 0.07 | 0.10 | -75% | 0.34 | 8.2 |
| 30 | X2_BH | 0.66 | 1.87 | 0.14 | 0.06 | -89% | 0.80 | 100.2 |
| 30 | X3_BH | 0.46 | 0.71 | 0.00 | 0.21 | -98% | 1.00 | 39.0 |
| 30 | SMA_X2 | 0.49 | 0.96 | 0.11 | 0.02 | -74% | 0.29 | 49.4 |
| 30 | TAT-NDX200 | 0.49 | 0.94 | 0.02 | 0.10 | -91% | 0.91 | 48.1 |
| 30 | R08 | 0.43 | 0.70 | 0.03 | 0.09 | -88% | 0.79 | 35.9 |
| 30 | MIX-50 | 0.77 | 1.74 | 0.54 | 0.01 | -71% | 0.20 | 91.7 |
| 30 | AROON_X2 | 0.50 | 1.00 | 0.09 | 0.06 | -85% | 0.69 | 52.1 |
| 30 | AROON_X3 | 0.41 | 0.51 | 0.00 | 0.19 | -97% | 0.99 | 27.9 |
| 30 | TAT-SMA200 | 0.32 | 0.49 | 0.03 | 0.06 | -80% | 0.48 | 23.8 |

<!-- t_mc_scen -->
**P(ends above the 1x index), 20 years**

| scenario | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---|---|---|---|---|---|---|---|---|
| C1 | 0.63 | 0.47 | 0.50 | 0.50 | 0.45 | 0.75 | 0.51 | 0.43 | 0.37 |
| C2a | 0.64 | 0.46 | 0.37 | 0.37 | 0.31 | 0.66 | 0.45 | 0.38 | 0.28 |
| C2b | 0.65 | 0.50 | 0.62 | 0.63 | 0.69 | 0.84 | 0.73 | 0.62 | 0.50 |
| C3 | 0.54 | 0.44 | 0.49 | 0.51 | 0.42 | 0.54 | 0.43 | 0.41 | 0.51 |
| C4a | 0.35 | 0.21 | 0.36 | 0.29 | 0.29 | 0.49 | 0.31 | 0.22 | 0.62 |
| C4b | 0.23 | 0.12 | 0.31 | 0.21 | 0.23 | 0.37 | 0.25 | 0.15 | 0.73 |
| C5a | 0.62 | 0.44 | 0.29 | 0.28 | 0.24 | 0.65 | 0.35 | 0.31 | 0.25 |
| C5b | 0.63 | 0.46 | 0.45 | 0.42 | 0.37 | 0.76 | 0.46 | 0.40 | 0.36 |
| C6 | 0.15 | 0.06 | 0.31 | 0.16 | 0.19 | 0.42 | 0.23 | 0.10 | 0.23 |
| C7 | 0.58 | 0.41 | 0.45 | 0.44 | 0.40 | 0.63 | 0.46 | 0.38 | 0.29 |
| E1 | 0.65 | 0.51 | 0.64 | 0.68 | 0.77 | 0.89 | 0.87 | 0.79 | 0.57 |

**Median ratio to the 1x index, 20 years**

| scenario | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---|---|---|---|---|---|---|---|---|
| C1 | 1.54 | 0.84 | 1.00 | 0.98 | 0.84 | 1.48 | 1.03 | 0.68 | 0.63 |
| C2a | 1.51 | 0.80 | 0.69 | 0.53 | 0.43 | 1.30 | 0.86 | 0.51 | 0.46 |
| C2b | 1.66 | 1.00 | 1.33 | 1.65 | 2.12 | 1.67 | 1.95 | 1.85 | 0.99 |
| C3 | 1.11 | 0.77 | 0.97 | 1.04 | 0.80 | 1.05 | 0.87 | 0.68 | 1.04 |
| C4a | 0.65 | 0.16 | 0.69 | 0.39 | 0.43 | 0.98 | 0.58 | 0.20 | 1.48 |
| C4b | 0.45 | 0.07 | 0.62 | 0.28 | 0.33 | 0.83 | 0.47 | 0.13 | 2.18 |
| C5a | 1.45 | 0.70 | 0.52 | 0.31 | 0.29 | 1.29 | 0.65 | 0.37 | 0.37 |
| C5b | 1.51 | 0.77 | 0.85 | 0.68 | 0.57 | 1.63 | 0.90 | 0.55 | 0.58 |
| C6 | 0.26 | 0.01 | 0.52 | 0.12 | 0.17 | 0.85 | 0.35 | 0.05 | 0.29 |
| C7 | 1.27 | 0.57 | 0.87 | 0.75 | 0.68 | 1.22 | 0.88 | 0.49 | 0.47 |
| E1 | 1.71 | 1.11 | 1.43 | 1.95 | 2.97 | 1.77 | 3.06 | 3.96 | 1.21 |

<!-- t_mc_below -->
| scenario | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---|---|---|---|---|---|---|---|---|
| C1 | 0.09 | 0.25 | 0.05 | 0.15 | 0.14 | 0.03 | 0.10 | 0.24 | 0.10 |
| C2a | 0.09 | 0.24 | 0.10 | 0.23 | 0.23 | 0.03 | 0.11 | 0.26 | 0.16 |
| C2b | 0.11 | 0.25 | 0.02 | 0.07 | 0.05 | 0.02 | 0.04 | 0.13 | 0.04 |
| C3 | 0.12 | 0.27 | 0.07 | 0.15 | 0.16 | 0.06 | 0.13 | 0.27 | 0.15 |
| C4a | 0.27 | 0.50 | 0.18 | 0.37 | 0.34 | 0.12 | 0.27 | 0.49 | 0.10 |
| C4b | 0.39 | 0.64 | 0.28 | 0.50 | 0.46 | 0.20 | 0.37 | 0.60 | 0.10 |
| C5a | 0.09 | 0.25 | 0.15 | 0.32 | 0.30 | 0.04 | 0.13 | 0.29 | 0.22 |
| C5b | 0.10 | 0.25 | 0.10 | 0.22 | 0.20 | 0.03 | 0.13 | 0.27 | 0.15 |
| C6 | 0.51 | 0.77 | 0.39 | 0.63 | 0.58 | 0.28 | 0.47 | 0.72 | 0.51 |
| C7 | 0.11 | 0.28 | 0.06 | 0.17 | 0.16 | 0.03 | 0.11 | 0.28 | 0.14 |
| E1 | 0.10 | 0.25 | 0.01 | 0.04 | 0.02 | 0.01 | 0.01 | 0.06 | 0.01 |

<!-- t_mc_monthly -->
| scenario | strategy | P(above the 1x index) | P(below the invested) | median ratio |
|---|---|---|---|---|
| C1 | X2_BH | 0.69 | 0.08 | 1.65 |
| C1 | X3_BH | 0.56 | 0.18 | 1.34 |
| C1 | SMA_X2 | 0.53 | 0.05 | 1.06 |
| C1 | TAT-NDX200 | 0.55 | 0.13 | 1.19 |
| C1 | R08 | 0.49 | 0.12 | 0.98 |
| C1 | MIX-50 | 0.78 | 0.02 | 1.46 |
| C1 | AROON_X2 | 0.55 | 0.09 | 1.14 |
| C1 | AROON_X3 | 0.50 | 0.19 | 0.98 |
| C1 | TAT-SMA200 | 0.38 | 0.10 | 0.74 |
| C3 | X2_BH | 0.60 | 0.11 | 1.18 |
| C3 | X3_BH | 0.52 | 0.21 | 1.06 |
| C3 | SMA_X2 | 0.51 | 0.07 | 1.01 |
| C3 | TAT-NDX200 | 0.55 | 0.14 | 1.13 |
| C3 | R08 | 0.45 | 0.14 | 0.91 |
| C3 | MIX-50 | 0.58 | 0.05 | 1.08 |
| C3 | AROON_X2 | 0.47 | 0.12 | 0.95 |
| C3 | AROON_X3 | 0.46 | 0.23 | 0.89 |
| C3 | TAT-SMA200 | 0.55 | 0.14 | 1.13 |
| C4a | X2_BH | 0.42 | 0.22 | 0.85 |
| C4a | X3_BH | 0.30 | 0.40 | 0.47 |
| C4a | SMA_X2 | 0.39 | 0.17 | 0.79 |
| C4a | TAT-NDX200 | 0.33 | 0.32 | 0.59 |
| C4a | R08 | 0.34 | 0.30 | 0.62 |
| C4a | MIX-50 | 0.53 | 0.11 | 1.03 |
| C4a | AROON_X2 | 0.35 | 0.23 | 0.73 |
| C4a | AROON_X3 | 0.28 | 0.41 | 0.44 |
| C4a | TAT-SMA200 | 0.64 | 0.10 | 1.47 |

<!-- t_mc_model -->
| item | value |
|---|---|
| premium gap, Nasdaq less S&P (a year) | 4.43% |
| implied cost of the 2x / 3x leg (a year) | 2.18% / 3.14% |
| HMM: stay probability of each state | 0.890, 0.911, 0.933 |
| HMM: stationary share of each state | 0.081, 0.449, 0.470 |
| HMM: stationary share with the crash entry doubled | 0.151, 0.419, 0.429 |

<!-- t_criterion -->
| strategy | P above 1x in C1 | P in C3 | P in C4a | P below the capital in C1 | median ratio above 1 in all 10 | checks passed | persistent winner |
|---|---|---|---|---|---|---|---|
| X2_BH | 0.63 | 0.54 | 0.35 | 0.09 | no | 0 of 5 | no |
| X3_BH | 0.47 | 0.44 | 0.21 | 0.25 | no | 0 of 5 | no |
| SMA_X2 | 0.50 | 0.49 | 0.36 | 0.05 | no | 0 of 5 | no |
| TAT-NDX200 | 0.50 | 0.51 | 0.29 | 0.15 | no | 0 of 5 | no |
| R08 | 0.45 | 0.42 | 0.29 | 0.14 | no | 0 of 5 | no |
| MIX-50 | 0.75 | 0.54 | 0.49 | 0.03 | no | 1 of 5 | no |
| AROON_X2 | 0.51 | 0.43 | 0.31 | 0.10 | no | 0 of 5 | no |
| AROON_X3 | 0.43 | 0.41 | 0.22 | 0.24 | no | 0 of 5 | no |

<!-- t_rules -->
| rule | CAGR after tax | max DD | Sharpe | CAGR before tax | switches/yr | $10k after tax | gap to base (pts) | P(beats base) |
|---|---|---|---|---|---|---|---|---|
| BASE | 14.9% | -79% | 0.50 | 17.1% | 1.4 | 2,949,210 | — | — |
| LRS_UPRO | 11.3% | -80% | 0.41 | 13.1% | 5.8 | 804,842 | -3.1 | 0.04 |
| QUAD_K2 | 21.4% | -59% | 0.63 | 24.5% | 9.1 | 27,953,429 | +5.7 | 0.87 |
| REARM_T35D60 | 23.4% | -63% | 0.62 | 27.0% | 13.2 | 55,029,846 | +7.4 | 0.93 |
| REARM_T20D120 | 24.8% | -64% | 0.63 | 28.4% | 13.4 | 84,675,726 | +8.6 | 0.95 |
| OCTA_K6_QLD | 15.1% | -67% | 0.49 | 17.9% | 21.4 | 3,175,480 | +0.2 | 0.50 |
| OCTA_K6_TQQQ | 16.8% | -75% | 0.49 | 19.9% | 21.4 | 5,771,076 | +1.7 | 0.59 |
| TAT-NDX200 | 17.9% | -85% | 0.52 | 20.4% | 2.4 | 8,445,959 | +2.6 | 0.67 |
| R08 | 21.2% | -79% | 0.58 | 24.8% | 3.4 | 26,266,881 | +5.5 | 0.82 |
| AROON_X3 | 24.4% | -95% | 0.61 | 25.9% | 0.3 | 75,002,645 | +8.2 | 0.89 |
| QQQ_BH | 13.9% | -83% | 0.54 | 14.4% | 0.0 | 2,063,314 | -0.9 | 0.43 |
| SPY_BH | 10.9% | -55% | 0.55 | 11.4% | 0.0 | 696,487 | -3.5 | 0.20 |
| TQQQ_BH | 11.3% | -100% | 0.48 | 11.7% | 0.0 | 783,259 | -3.2 | 0.42 |

<!-- t_rules_eras -->
| rule | 1986 to 1999, after tax | gap to base (pts) | 2000 to the end, after tax | gap to base (pts)  | all eras, before tax: 1986-99 / 2000-26 |
|---|---|---|---|---|---|
| BASE | 15.0% | +0.0 | 15.5% | +0.0 | 16.9% / 17.1% |
| LRS_UPRO | 15.5% | +0.5 | 9.8% | -5.7 | 17.5% / 10.8% |
| QUAD_K2 | 39.5% | +24.5 | 13.3% | -2.2 | 44.6% / 15.2% |
| REARM_T35D60 | 42.7% | +27.7 | 14.8% | -0.6 | 48.2% / 17.1% |
| REARM_T20D120 | 42.9% | +27.9 | 16.6% | +1.1 | 48.4% / 19.0% |
| OCTA_K6_QLD | 28.8% | +13.8 | 8.9% | -6.5 | 33.1% / 10.6% |
| OCTA_K6_TQQQ | 32.4% | +17.4 | 9.9% | -5.5 | 37.0% / 11.9% |
| TAT-NDX200 | 29.2% | +14.2 | 12.9% | -2.6 | 32.1% / 14.7% |
| R08 | 30.8% | +15.8 | 16.6% | +1.1 | 35.6% / 19.5% |
| AROON_X3 | 49.1% | +34.1 | 13.7% | -1.7 | 50.8% / 14.6% |
| QQQ_BH | 25.7% | +10.7 | 7.5% | -7.9 | 27.0% / 8.3% |
| SPY_BH | 16.7% | +1.7 | 7.6% | -7.9 | 17.9% / 8.1% |
| TQQQ_BH | 47.8% | +32.8 | -4.4% | -19.9 | 49.3% / -4.0% |

<!-- t_rules_robust -->
| rule | base | one session later | 2x cost | 3x cost |
|---|---|---|---|---|
| BASE | 14.9% | 13.8% | 14.8% | 14.6% |
| LRS_UPRO | 11.3% | 10.8% | 10.7% | 10.1% |
| QUAD_K2 | 21.4% | 20.0% | 20.4% | 19.4% |
| REARM_T35D60 | 23.4% | 23.5% | 22.3% | 21.1% |
| REARM_T20D120 | 24.8% | 24.8% | 23.5% | 22.3% |
| OCTA_K6_QLD | 15.1% | 14.6% | 12.9% | 10.7% |
| OCTA_K6_TQQQ | 16.8% | 16.1% | 14.5% | 12.2% |
| TAT-NDX200 | 17.9% | 16.0% | 17.6% | 17.4% |
| R08 | 21.2% | 19.7% | 20.8% | 20.5% |
| AROON_X3 | 24.4% | 24.9% | 24.3% | 24.3% |

<!-- t_octa -->
| rule | delay | CAGR before tax | CAGR after tax | max DD after tax |
|---|---|---|---|---|
| OCTA_K6_QLD | 0 | 26.8% | 23.3% | -61% |
| OCTA_K6_QLD | 1 | 17.9% | 15.1% | -67% |
| OCTA_K6_QLD | 2 | 17.3% | 14.6% | -66% |
| OCTA_K6_TQQQ | 0 | 33.8% | 29.6% | -67% |
| OCTA_K6_TQQQ | 1 | 19.9% | 16.8% | -75% |
| OCTA_K6_TQQQ | 2 | 19.1% | 16.1% | -73% |

<!-- t_calibration -->
| rule | CAGR | posted CAGR | max DD | posted max DD |
|---|---|---|---|---|
| LRS_UPRO | 16.6% | 16.4% | -71.6% | -71.2% |
| QUAD_K2 | 29.8% | 31.1% | -63.4% | -64.5% |
| REARM_T35D60 | 33.7% | 36.7% | -55.7% | -55.5% |
| REARM_T20D120 | 36.7% | 39.0% | -55.7% | -55.5% |
| OCTA_K6_QLD | 30.2% | 32.0% | -58.6% | -57.8% |
| OCTA_K6_TQQQ | 37.7% | 40.3% | -65.0% | -64.2% |

<!-- t_portfolio -->
| slice rule | CAGR after tax | max DD | Sharpe | gap to base (pts) | P(beats base) | max DD vs base (pts) | $10k after tax |
|---|---|---|---|---|---|---|---|
| BASE | 13.2% | -40.5% | 0.64 | — | — | — | 280,513 |
| LRS_UPRO | 12.0% | -43.2% | 0.58 | -1.02 | 0.00 | -2.7 | 212,628 |
| QUAD_K2 | 12.9% | -41.3% | 0.65 | -0.26 | 0.34 | -0.8 | 261,212 |
| REARM_T35D60 | 13.2% | -45.1% | 0.64 | +0.04 | 0.49 | -4.6 | 283,306 |
| REARM_T20D120 | 13.7% | -45.2% | 0.65 | +0.47 | 0.67 | -4.7 | 318,046 |
| OCTA_K6_QLD | 12.0% | -39.3% | 0.61 | -1.09 | 0.14 | +1.1 | 208,645 |
| OCTA_K6_TQQQ | 12.6% | -41.9% | 0.60 | -0.52 | 0.32 | -1.4 | 243,945 |
| TAT-NDX200 | 13.4% | -45.4% | 0.61 | +0.20 | 0.57 | -5.0 | 296,155 |
| R08 | 14.1% | -43.3% | 0.65 | +0.81 | 0.79 | -2.8 | 348,358 |
| AROON_X3 | 13.7% | -47.3% | 0.60 | +0.49 | 0.65 | -6.8 | 320,011 |

<!-- t_decision -->
| window | candidate | P(CAGR above base) | gap (pts) | max DD vs base (pts) | rule gates | required gates | all gates | failed clauses | swap |
|---|---|---|---|---|---|---|---|---|---|
| MAIN 2000 to the end | QUAD_K2 | 0.344 | -0.26 | -0.8 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| MAIN 2000 to the end | REARM_T35D60 | 0.495 | +0.04 | -4.6 | 0 of 4 | 0 of 5 | 0 of 7 | p_cagr, gates, drawdown | no |
| MAIN 2000 to the end | REARM_T20D120 | 0.672 | +0.47 | -4.7 | 1 of 4 | 1 of 5 | 1 of 7 | p_cagr, gates, drawdown | no |
| MAIN 2000 to the end | OCTA_K6_QLD | 0.145 | -1.09 | +1.1 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| MAIN 2000 to the end | OCTA_K6_TQQQ | 0.315 | -0.52 | -1.4 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| MAIN 2000 to the end | TAT-NDX200 | 0.573 | +0.20 | -5.0 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| MAIN 2000 to the end | R08 | 0.791 | +0.81 | -2.8 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| MAIN 2000 to the end | AROON_X3 | 0.646 | +0.49 | -6.8 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | QUAD_K2 | 0.377 | -0.23 | -0.8 | 0 of 4 | 0 of 5 | 1 of 7 | p_cagr, gates | no |
| to the parity cut | REARM_T35D60 | 0.552 | +0.11 | -4.6 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | REARM_T20D120 | 0.725 | +0.54 | -4.7 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | OCTA_K6_QLD | 0.131 | -1.16 | +1.1 | 0 of 4 | 0 of 5 | 1 of 7 | p_cagr, gates | no |
| to the parity cut | OCTA_K6_TQQQ | 0.329 | -0.52 | -1.4 | 0 of 4 | 0 of 5 | 1 of 7 | p_cagr, gates | no |
| to the parity cut | TAT-NDX200 | 0.637 | +0.32 | -5.0 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | R08 | 0.829 | +0.93 | -2.8 | 1 of 4 | 1 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | AROON_X3 | 0.711 | +0.67 | -6.8 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| one session later | QUAD_K2 | 0.544 | +0.14 | -2.9 | 1 of 4 | 1 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| one session later | REARM_T35D60 | 0.709 | +0.62 | -6.4 | 1 of 4 | 1 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| one session later | REARM_T20D120 | 0.831 | +1.09 | -6.6 | 1 of 4 | 1 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| one session later | OCTA_K6_QLD | 0.250 | -0.68 | +3.1 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| one session later | OCTA_K6_TQQQ | 0.451 | -0.08 | +0.9 | 0 of 4 | 0 of 5 | 0 of 7 | p_cagr, gates | no |
| one session later | TAT-NDX200 | 0.586 | +0.25 | -4.3 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| one session later | R08 | 0.784 | +0.78 | -3.1 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| one session later | AROON_X3 | 0.802 | +1.14 | -4.9 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| from 2010 | QUAD_K2 | 0.357 | -0.33 | +1.8 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | REARM_T35D60 | 0.691 | +0.63 | +2.6 | 2 of 4 | 2 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | REARM_T20D120 | 0.811 | +1.14 | +2.6 | 2 of 4 | 2 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | OCTA_K6_QLD | 0.158 | -1.36 | +2.0 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | OCTA_K6_TQQQ | 0.446 | -0.20 | +0.3 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | TAT-NDX200 | 0.762 | +0.82 | -2.4 | 2 of 4 | 2 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| from 2010 | R08 | 0.833 | +1.25 | +1.4 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | AROON_X3 | 0.985 | +2.72 | -8.9 | 2 of 4 | 2 of 5 | 3 of 7 | gates, drawdown | no |

<!-- t_gates -->
| candidate | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | PBO | walk-forward | DSR p at n=22 | DSR p at n=16 | DSR p at the family n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| QUAD_K2 | fail | fail | fail | fail | fail | pass | pass | 0.85 | 4 of 8 | 0.978 | 0.970 | 1.000 |
| REARM_T35D60 | fail | fail | fail | fail | fail | fail | fail | 0.85 | 3 of 8 | 0.953 | 0.938 | 1.000 |
| REARM_T20D120 | fail | fail | fail | fail | pass | fail | fail | 0.85 | 4 of 8 | 0.894 | 0.866 | 1.000 |
| OCTA_K6_QLD | fail | fail | fail | fail | fail | pass | pass | 0.85 | 4 of 8 | 0.995 | 0.993 | 1.000 |
| OCTA_K6_TQQQ | fail | fail | fail | fail | fail | pass | pass | 0.85 | 5 of 8 | 0.979 | 0.971 | 1.000 |
| TAT-NDX200 | fail | fail | fail | fail | pass | pass | fail | 0.85 | 5 of 8 | 0.939 | 0.920 | 1.000 |
| R08 | fail | fail | fail | fail | pass | pass | fail | 0.85 | 5 of 8 | 0.834 | 0.796 | 1.000 |
| AROON_X3 | fail | fail | fail | fail | pass | pass | fail | 0.85 | 5 of 8 | 0.916 | 0.892 | 1.000 |

<!-- t_entries -->
| entry | slice rule | CAGR after tax | gap to base (pts) | P(beats base) | max DD vs base (pts) |
|---|---|---|---|---|---|
| 2003-01-02 | LRS_UPRO | 14.9% | -0.96 | 0.01 | -2.7 |
| 2003-01-02 | QUAD_K2 | 15.3% | -0.61 | 0.23 | -0.8 |
| 2003-01-02 | REARM_T35D60 | 15.9% | -0.11 | 0.46 | -4.6 |
| 2003-01-02 | REARM_T20D120 | 16.5% | +0.37 | 0.63 | -4.7 |
| 2003-01-02 | OCTA_K6_QLD | 14.1% | -1.63 | 0.06 | +1.1 |
| 2003-01-02 | OCTA_K6_TQQQ | 15.1% | -0.84 | 0.25 | -1.4 |
| 2003-01-02 | TAT-NDX200 | 16.6% | +0.52 | 0.71 | -5.0 |
| 2003-01-02 | R08 | 17.2% | +0.99 | 0.83 | -2.8 |
| 2003-01-02 | AROON_X3 | 17.4% | +1.21 | 0.85 | -6.8 |
| 2010-01-04 | LRS_UPRO | 15.6% | -1.00 | 0.04 | +1.2 |
| 2010-01-04 | QUAD_K2 | 16.3% | -0.33 | 0.36 | +1.8 |
| 2010-01-04 | REARM_T35D60 | 17.5% | +0.63 | 0.69 | +2.6 |
| 2010-01-04 | REARM_T20D120 | 18.1% | +1.14 | 0.81 | +2.6 |
| 2010-01-04 | OCTA_K6_QLD | 15.1% | -1.36 | 0.16 | +2.0 |
| 2010-01-04 | OCTA_K6_TQQQ | 16.5% | -0.20 | 0.45 | +0.3 |
| 2010-01-04 | TAT-NDX200 | 17.7% | +0.82 | 0.76 | -2.4 |
| 2010-01-04 | R08 | 18.2% | +1.25 | 0.83 | +1.4 |
| 2010-01-04 | AROON_X3 | 19.9% | +2.72 | 0.99 | -8.9 |
| 2015-01-02 | LRS_UPRO | 15.3% | -0.30 | 0.27 | +1.2 |
| 2015-01-02 | QUAD_K2 | 15.9% | +0.28 | 0.60 | +1.8 |
| 2015-01-02 | REARM_T35D60 | 17.9% | +1.99 | 0.94 | +2.6 |
| 2015-01-02 | REARM_T20D120 | 18.5% | +2.51 | 0.97 | +2.6 |
| 2015-01-02 | OCTA_K6_QLD | 15.5% | -0.11 | 0.48 | +2.0 |
| 2015-01-02 | OCTA_K6_TQQQ | 17.2% | +1.39 | 0.79 | +0.3 |
| 2015-01-02 | TAT-NDX200 | 17.9% | +2.01 | 0.97 | -2.4 |
| 2015-01-02 | R08 | 18.5% | +2.53 | 0.97 | +1.4 |
| 2015-01-02 | AROON_X3 | 19.0% | +2.94 | 0.97 | -8.9 |

<!-- t_trials -->
| block | configs |
|---|---:|
| 8 horizon strategies, lump sum and monthly flow | 16 |
| 6 rotation rules (the base slice is the control) | 6 |
| counted here | 22 |
| registered in meta.yaml and TRIALS.csv | 22 |
| family n used by the deflated Sharpe | 1,069,058 |

<!-- t_parity -->
| step | cells | within tolerance | outside |
|---|---:|---:|---:|
| kelly NDX | 9 | 9 | 0 |
| kelly SPX | 9 | 5 | 4 |
| mc C1 10y | 25 | 25 | 0 |
| mc C1 20y | 25 | 25 | 0 |
| mc C1 30y | 25 | 25 | 0 |
| mc C2a 20y | 25 | 25 | 0 |
| mc C2b 20y | 25 | 25 | 0 |
| mc C3 20y | 25 | 23 | 2 |
| mc C4a 20y | 25 | 25 | 0 |
| mc C4b 20y | 25 | 25 | 0 |
| mc C5a 20y | 25 | 25 | 0 |
| mc C5b 20y | 25 | 25 | 0 |
| mc C6 20y | 25 | 8 | 17 |
| mc C7 20y | 25 | 25 | 0 |
| mc E1 20y | 25 | 24 | 1 |
| mc monthly C1 20y | 10 | 10 | 0 |
| mc monthly C3 20y | 10 | 8 | 2 |
| mc monthly C4a 20y | 10 | 10 | 0 |
| hmm | 5 | 3 | 2 |
| model | 4 | 4 | 0 |
| windows NDX 3y | 7 | 7 | 0 |
| windows NDX 5y | 7 | 7 | 0 |
| windows NDX 10y | 7 | 7 | 0 |
| windows NDX 15y | 7 | 7 | 0 |
| windows NDX 20y | 19 | 19 | 0 |
| windows NDX 30y | 7 | 7 | 0 |
| windows SPX 3y | 7 | 7 | 0 |
| windows SPX 5y | 7 | 7 | 0 |
| windows SPX 10y | 7 | 7 | 0 |
| windows SPX 15y | 7 | 7 | 0 |
| windows SPX 20y | 19 | 18 | 1 |
| windows SPX 30y | 7 | 6 | 1 |
| telltale NDX | 6 | 1 | 5 |
| telltale SPX | 6 | 1 | 5 |
| aroon extension windows 5y | 3 | 3 | 0 |
| aroon extension windows 10y | 3 | 3 | 0 |
| aroon extension windows 15y | 3 | 3 | 0 |
| aroon extension windows 20y | 3 | 3 | 0 |
| aroon extension windows 30y | 3 | 3 | 0 |
| aroon extension mc C1 20y | 3 | 3 | 0 |
| aroon extension mc C2a 20y | 3 | 3 | 0 |
| aroon extension mc C2b 20y | 3 | 3 | 0 |
| aroon extension mc E1 20y | 3 | 3 | 0 |
| aroon extension mc C4a 20y | 3 | 3 | 0 |
| aroon extension mc C7 20y | 3 | 3 | 0 |
| calibration (the post's convention) | 24 | 17 | 7 |
| rules alone, to the parity cut | 35 | 26 | 9 |
| rules alone, era_1986_1999 | 7 | 0 | 7 |
| rules alone, era_2000_2026 | 7 | 2 | 5 |
| rules alone, same close | 2 | 0 | 2 |
| portfolio, to the parity cut | 20 | 20 | 0 |

<!-- t_parity_outside -->
| step | cell | legacy | rebuilt | diff |
|---|---|---|---|---|
| kelly SPX | g(2x) formula | 0.1086 | 0.1017 | -0.0069 |
| kelly SPX | g(2x) realised | 0.1086 | 0.1017 | -0.0069 |
| kelly SPX | g(3x) formula | 0.0903 | 0.0828 | -0.0075 |
| kelly SPX | g(3x) realised | 0.0880 | 0.0805 | -0.0075 |
| mc C3 20y | X2_BH P(above the 1x index) | 0.6056 | 0.5438 | -0.0618 |
| mc C3 20y | MIX-50 P(above the 1x index) | 0.6116 | 0.5402 | -0.0714 |
| mc C6 20y | X2_BH P(above the 1x index) | 0.0801 | 0.1521 | +0.0720 |
| mc C6 20y | X2_BH median ratio | 1.0000 | 1.6595 | +0.6595 |
| mc C6 20y | X2_BH P(below the capital) | 0.6598 | 0.5147 | -0.1451 |
| mc C6 20y | X3_BH median ratio | 1.0000 | 3.0111 | +2.0111 |
| mc C6 20y | X3_BH P(below the capital) | 0.8769 | 0.7697 | -0.1072 |
| mc C6 20y | TAT-NDX200 P(above the 1x index) | 0.1109 | 0.1636 | +0.0527 |
| mc C6 20y | TAT-NDX200 median ratio | 1.0000 | 1.5895 | +0.5895 |
| mc C6 20y | TAT-NDX200 P(below the capital) | 0.7605 | 0.6285 | -0.1320 |
| mc C6 20y | R08 median ratio | 1.0000 | 1.5001 | +0.5001 |
| mc C6 20y | R08 P(below the capital) | 0.7175 | 0.5847 | -0.1328 |
| mc C6 20y | MIX-50 P(above the 1x index) | 0.2830 | 0.4165 | +0.1335 |
| mc C6 20y | MIX-50 median ratio | 1.0000 | 1.3040 | +0.3040 |
| mc C6 20y | MIX-50 P(below the capital) | 0.4364 | 0.2771 | -0.1593 |
| mc C6 20y | MIX-50 median max drawdown | -0.8639 | -0.8281 | +0.0358 |
| mc C6 20y | TAT-SMA200 median ratio | 1.0000 | 1.2314 | +0.2314 |
| mc C6 20y | TAT-SMA200 P(below the capital) | 0.6594 | 0.5099 | -0.1495 |
| mc C6 20y | P(R08 above TAT-NDX200) | 0.7378 | 0.6814 | -0.0564 |
| mc E1 20y | X3_BH median ratio | 1.0000 | 0.8325 | -0.1675 |
| mc monthly C3 20y | X2_BH P(above the 1x index) | 0.6537 | 0.5963 | -0.0574 |
| mc monthly C3 20y | MIX-50 P(above the 1x index) | 0.6433 | 0.5782 | -0.0651 |
| hmm | stationary share of the crash state | 0.1837 | 0.0810 | -0.1027 |
| hmm | stationary share of the crash state, doubled | 0.3094 | 0.1512 | -0.1582 |
| windows SPX 30y | X2_BH share of windows above the 1x index | 0.7136 | 0.5716 | -0.1420 |
| windows SPX 20y | X3_BH median ratio | 1.0000 | 0.8360 | -0.1640 |
| telltale NDX | X2_BH final ratio to the 1x index (log ratio) | 0.0000 | -0.3446 | -0.3446 |
| telltale NDX | X3_BH final ratio to the 1x index (log ratio) | 0.0000 | -0.5351 | -0.5351 |
| telltale NDX | TAT-NDX200 final ratio to the 1x index (log ratio) | 0.0000 | 0.3407 | +0.3407 |
| telltale NDX | R08 final ratio to the 1x index (log ratio) | 0.0000 | 0.7881 | +0.7881 |
| telltale NDX | TAT-SMA200 final ratio to the 1x index (log ratio) | 0.0000 | 0.4971 | +0.4971 |
| telltale SPX | X2_BH final ratio to the 1x index (log ratio) | 0.0000 | -0.7374 | -0.7374 |
| telltale SPX | X3_BH final ratio to the 1x index (log ratio) | 0.0000 | -0.8658 | -0.8658 |
| telltale SPX | TAT-NDX200 final ratio to the 1x index (log ratio) | 0.0000 | 1.2066 | +1.2066 |
| telltale SPX | R08 final ratio to the 1x index (log ratio) | 0.0000 | 1.7406 | +1.7406 |
| telltale SPX | TAT-SMA200 final ratio to the 1x index (log ratio) | 0.0000 | 1.2066 | +1.2066 |
| calibration (the post's convention) | QUAD_K2 CAGR against the post's number | 0.3106 | 0.2984 | -0.0122 |
| calibration (the post's convention) | REARM_T35D60 CAGR, legacy rebuild | 0.3271 | 0.3370 | +0.0099 |
| calibration (the post's convention) | REARM_T35D60 CAGR against the post's number | 0.3666 | 0.3370 | -0.0296 |
| calibration (the post's convention) | REARM_T20D120 CAGR, legacy rebuild | 0.3582 | 0.3671 | +0.0089 |
| calibration (the post's convention) | REARM_T20D120 CAGR against the post's number | 0.3901 | 0.3671 | -0.0230 |
| calibration (the post's convention) | OCTA_K6_QLD CAGR against the post's number | 0.3205 | 0.3017 | -0.0188 |
| calibration (the post's convention) | OCTA_K6_TQQQ CAGR against the post's number | 0.4026 | 0.3774 | -0.0252 |
| rules alone, to the parity cut | OURS CAGR after tax | 0.1603 | 0.1550 | -0.0053 |
| rules alone, to the parity cut | LRS_UPRO CAGR after tax | 0.1299 | 0.1219 | -0.0080 |
| rules alone, to the parity cut | LRS_UPRO CAGR after tax, sale deferred | 0.1299 | 0.1237 | -0.0062 |
| rules alone, to the parity cut | LRS_UPRO CAGR before tax | 0.1484 | 0.1407 | -0.0077 |
| rules alone, to the parity cut | REARM_T35D60 CAGR after tax | 0.2393 | 0.2452 | +0.0059 |
| rules alone, to the parity cut | REARM_T35D60 CAGR after tax, sale deferred | 0.2393 | 0.2457 | +0.0064 |
| rules alone, to the parity cut | REARM_T35D60 CAGR before tax | 0.2749 | 0.2813 | +0.0064 |
| rules alone, to the parity cut | REARM_T20D120 CAGR after tax, sale deferred | 0.2535 | 0.2589 | +0.0054 |
| rules alone, to the parity cut | REARM_T20D120 CAGR before tax | 0.2904 | 0.2957 | +0.0053 |
| rules alone, era_1986_1999 | OURS CAGR after tax | 0.1609 | 0.1500 | -0.0109 |
| rules alone, era_2000_2026 | OURS CAGR after tax | 0.1600 | 0.1546 | -0.0054 |
| rules alone, era_1986_1999 | LRS_UPRO CAGR after tax | 0.1675 | 0.1548 | -0.0127 |
| rules alone, era_2000_2026 | LRS_UPRO CAGR after tax | 0.1108 | 0.0976 | -0.0132 |
| rules alone, era_1986_1999 | QUAD_K2 CAGR after tax | 0.4116 | 0.3946 | -0.0170 |
| rules alone, era_2000_2026 | QUAD_K2 CAGR after tax | 0.1418 | 0.1329 | -0.0089 |
| rules alone, era_1986_1999 | REARM_T35D60 CAGR after tax | 0.4106 | 0.4271 | +0.0165 |
| rules alone, era_2000_2026 | REARM_T35D60 CAGR after tax | 0.1604 | 0.1482 | -0.0122 |
| rules alone, era_1986_1999 | REARM_T20D120 CAGR after tax | 0.4157 | 0.4286 | +0.0129 |
| rules alone, era_2000_2026 | REARM_T20D120 CAGR after tax | 0.1785 | 0.1661 | -0.0124 |
| rules alone, era_1986_1999 | OCTA_K6_QLD CAGR after tax | 0.3004 | 0.2882 | -0.0122 |
| rules alone, era_1986_1999 | OCTA_K6_TQQQ CAGR after tax | 0.3385 | 0.3244 | -0.0141 |
| rules alone, same close | OCTA_K6_QLD CAGR before tax at delay 0 | 0.2749 | 0.2679 | -0.0070 |
| rules alone, same close | OCTA_K6_TQQQ CAGR before tax at delay 0 | 0.3475 | 0.3379 | -0.0096 |

<!-- t_cited -->
| study | key | value | source |
|---|---|---|---|
| d015 | final_cagr | 0.1356 | studies/015-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.cagr |
| d015 | final_mdd | -0.4047 | studies/015-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.max_drawdown |
| d015 | spy_cagr | 0.0811 | studies/015-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.cagr |
| d015 | spy_mdd | -0.5514 | studies/015-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.max_drawdown |

<!-- t_identities -->
| identity | this study | cited | abs diff |
|---|---|---|---|
| S_base_is_017: cagr | 0.150000 | 0.150000 | 0.00e+00 |
| FINAL_base_is_015: cagr | 0.135557 | 0.135557 | 0.00e+00 |
| FINAL_base_is_015: mdd | -0.404712 | -0.404712 | 1.67e-16 |
| engine_is_simulator | -0.102708 | -0.102791 | 8.28e-05 |
| weights_sum | 0.0 | 0 | 0.00e+00 |
| no_look_ahead | 0 | 0 | 0 |
| mc_reproducible | 0.0 | 0 | 0.00e+00 |

<!-- t_hyp -->
| hypothesis | bar | result | verdict |
|---|---|---|---|
| H1 | C1, TQQQ held, 20y: P in [0.40, 0.60], P(below capital) >= 0.15, P(drawdown worse than -80%) >= 0.90 | P 0.47, below capital 0.25, drawdown < -80% 0.97 | holds |
| H2 | TQQQ held in C1: |P(10y) - P(30y)| <= 0.05 | 10y 0.49, 30y 0.46 (gap 0.04) | holds |
| H3 | none of the 8 strategies passes the persistence criterion | winners: none; checks passed X2_BH 0/5, X3_BH 0/5, SMA_X2 0/5, TAT-NDX200 0/5, R08 0/5, MIX-50 1/5, AROON_X2 0/5, AROON_X3 0/5 | holds |
| H4 | C1, 20y: P(R08 above TAT-NDX200) < 0.90 | P 0.43 | holds |
| H5 | k* in [1.5, 3.0] and g(3x) < g(1x) on the Nasdaq sample | k* 2.12; g(1x) 13.79%, g(3x) 12.21% | holds |
| H6 | TAT-NDX200, 20y: P(C2a) < P(C1) < P(C2b) | C2a 0.37, C1 0.50, C2b 0.63 | holds |
| H7 | C4a, TQQQ held, 20y: P <= 0.35 | P 0.21 | holds |
| H8 | 20y telltale: P(TQQQ held) <= 0.40 and P(TAT-NDX200) >= 0.90 | TQQQ held 0.27, TAT-NDX200 1.00 | holds |
| H9 | 1986-99: each of 5 Nasdaq rules >= +10 pts over the base; 2000 on: none above +2.5 pts | 1986-99: QUAD_K2 +24.5, REARM_T35D60 +27.7, REARM_T20D120 +27.9, OCTA_K6_QLD +13.8, OCTA_K6_TQQQ +17.4; 2000 on: QUAD_K2 -2.2, REARM_T35D60 -0.6, REARM_T20D120 +1.1, OCTA_K6_QLD -6.5, OCTA_K6_TQQQ -5.5 | holds |
| H10 | OCTA_K6_TQQQ before tax: delay 0 less delay 1 >= 5 pts | delay 0 33.8%, delay 1 19.9%: +13.9 pts | holds |
| H11 | no candidate passes the frozen swap rule in P | QUAD_K2 P 0.34, REARM_T35D60 P 0.49, REARM_T20D120 P 0.67, OCTA_K6_QLD P 0.14, OCTA_K6_TQQQ P 0.32, TAT-NDX200 P 0.57, R08 P 0.79, AROON_X3 P 0.65 | holds |
| H12 | C1, 20y: P(AROON_X3 above TAT-NDX200) < 0.90 | P 0.43 | holds |
