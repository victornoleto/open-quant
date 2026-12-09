---
title: "The asset the 20% slice holds when it is off: IEF stays. RSBT is the best of the managed-futures exits, it does not pass, and with the real fund since 2023 it lost"
slug: trend-sleeve/002-sleeve-exit-asset
date: 2026-12-09
status: draft
language: en
series: trend-sleeve
asset_class: [us-equity, letf, treasuries, managed-futures]
topics: [sleeve, exit-asset, managed-futures, return-stacking, gates, tax]
related: [return-stacking/004-return-stacking-part2, portfolio/000-return-stacking-final-portfolio, trend-sleeve/001-sleeve-verification]
---

# The asset the 20% slice holds when it is off: IEF stays. RSBT is the best of the managed-futures exits, it does not pass, and with the real fund since 2023 it lost

**TL;DR**

- **IEF stays as the exit; no challenger takes the seat, in the portfolio or on the slice alone.** Of the five candidates (KMLM, DBMF, RSBT, RSBT less 2% a year, half IEF and half KMLM) none meets the rule fixed before the run: the SPA p is 0.355 / 0.369 / 0.394 / 0.383 in the four rulers (bar: below 0.05), the best P(ends ahead of IEF) is 0.810 in the portfolio and 0.741 on the slice alone (bar: 0.95), and the best challenger passes 1 of the 5 required gates in the portfolio and 2 on the slice alone. All nine registered hypotheses came out as registered.
- **RSBT is the best managed-futures exit and it gains little.** In study portfolio/000's final portfolio (1999-12-31 to 2026-11-27, after the 15% tax and 5 bps a side) the IEF exit makes 13.56% a year with a maximum drawdown of -40.5%; RSBT makes 13.77% (+0.19 points a year, P 0.810, drawdown -37.9%), DBMF +0.15 (P 0.756), KMLM -0.06 (P 0.405, drawdown -36.4%). On the slice alone IEF makes 15.00% and RSBT +0.71 points (P 0.741), DBMF +0.65, KMLM -0.90, the 50 / 50 mix -0.32, T-bills -1.34.
- **The gain sits in three years and is gone with the real fund.** On the slice alone the three best calendar years of RSBT less IEF (2008, 2002, 2000) add 44.4 points of log-return against 19.0 over the whole period. From the first session the four funds share (2023-02-08 to 2026-11-27) the real RSBT is 2.11 points a year behind IEF on the slice alone and 0.40 in the portfolio, KMLM 2.65 and 0.49 behind.
- **"Uncorrelated with stocks" is not what the exit earns on the days it is used.** On the 21.8% of the sessions since 1988 on which the slice is off, IEF earned 8.8% a year, KMLM 5.4% and T-bills 2.7%; it is the cash control that is worst as an exit (-0.28 points a year in the portfolio, -1.34 on the slice alone).
- **RSBT before 2023-02-08 is an explicit proxy, not the fund.** The store has no simulated RSBT, so the proxy is IEF + managed futures - T-bills - d with d = +4.95% a year calibrated on 45 months of the real fund; its monthly correlation with the fund is 0.811 over those months. Every RSBT number before 2023 reads the direction, not the size, and 20 of the 41 legacy cells that rest on RSBT are outside the tolerance.

## Why

The 20% slice of the final portfolio (study portfolio/000) is UPRO while SPY closes above 1.02 times its 200-day average, IEF below 0.98 times, held in between. When it is off, it holds IEF. The legacy study `sleeve-off-mf` asked whether managed futures would do better in that seat, since trend funds are uncorrelated with stocks, and tried KMLM, DBMF, RSBT (a return stack of bonds and managed futures), RSBT extended back to 1988, its decay stress and a 50 / 50 IEF / KMLM mix. It kept IEF: RSBT gained 0.38 points a year in the portfolio and 1.64 on the slice alone, with an SPA p of 0.19 to 0.28 across its four rulers and three of seven gates.

This study rebuilds that question on the market store, after the 15% tax and 5 bps a side, with the trial family counted and T-bills added as a control. Nine hypotheses (H1 to H9), their bars, the 14 configurations and the family were registered in `meta.yaml` and committed before the first run (the pre-registration commit, then the rules and their tests, then the run). The bars come from the legacy's numbers, so they test the rebuild and not a fresh claim.

## Data & method

- **Data**: the market store (`oq_data.store`) through the frames of studies return-stacking/004, portfolio/000 and trend-sleeve/001, loaded from their files and never edited; nothing was synced, imported or written: every series was already in the store. Four rulers, as in the legacy: **P1** (study portfolio/000's final portfolio, 30 RSST + 15 JPFP / 35 GDE / 20 slice, 1999-12-31 to 2026-11-27), **P2** (the same legs on the long history, RSST = JPFP = SPY + managed futures - T-bills, from 1987-12-31), **S2** (the slice alone at 100%, from 1999-12-31) and **S1** (the slice alone from 1987-12-31).
- **The slice**: the signal at the close of t, the switch at the close of t+1, so the new asset earns from t+2; 5 bps a side; the Brazilian rule of 15% on the net gain realised each calendar year (USD, final sale deferred); SPY buy and hold with no tax. The signal is `oq_tools.signals.trend.ma_signal(SPYSIM, 200, enter=0.02, exit=0.02)` on the full history.
- **The seven exits**: IEF (the base: the real fund on IEFSIM less 0.15% before 2002-07-26); KMLM (KMLMSIM as it is); DBMF (the real fund from 2019-05-08 on DBMFSIM less 0.85% a year before it); RSBT; RSBT less 2% a year over the whole period; 50% IEF / 50% KMLM rebalanced daily inside the exit; and T-bills (the control, never a candidate). An exit with no return in the first 5 sessions of a ruler is left out of it: DBMF has none before 2000-01-04, so it is out of P2 and S1.
- **RSBT before its launch**: the daily return IEF + MF - CASHX - d / 252, with MF = KMLMSIM until 2000-01-03 and DBMFSIM as it is after; d is calibrated so that the proxy's log growth equals the real RSBT's from 2023-02-09 to 2026-11-27; the real fund is spliced on by returns from 2023-02-09. The legacy had a simulated RSBT of the reference site from 2000; the store does not have one and it was not fetched (the sync spends analysis credits and runs only on purpose).
- **Tests**, on the monthly log-return of each exit's curve after tax less IEF's: the average yearly gain (exp(12 x the mean) - 1), P(ends ahead) by a paired stationary bootstrap (5,000 resamples, mean block 12 months, seed 0, the same months for every exit), and the Reality Check and Hansen's SPA over the exits other than IEF (cash included as a control column). The seven gates of `oq_tools.validation` run on the curve of the daily log-return difference over IEF before tax, in P1 and S2, with the PBO over the seven exits and the deflated Sharpe at the family's n.
- **The decision rule** (the legacy's, frozen before the run, with the five required gates in place of its seven): swap only if the SPA p is below 0.05 on the primary ruler, P is at least 0.95 on it and 0.80 on the long ruler, the maximum drawdown is no more than 3 points worse, there are at most 3 switches a year, and the five required gates pass on the primary ruler (P1 with P2 for the portfolio, S2 with S1 for the slice alone).
- **Trials**: 14 configurations (7 exits x the portfolio and the slice alone) in the family `leveraged-sleeve-signal`, so n = 1,068,429 with the ledger's rows (the legacy's own count in its family is not reused). IEF, T-bills and KMLM are in the ledger already through studies return-stacking/004 and portfolio/000 and are counted again, which is conservative. The power of the bars is not tabulated at this n (the lookup returns 0.0): the deflated numbers are a floor, and the exit was looked at on the same 2000-2026 window.

### The proxy against the real fund

| measure | value |
|---|---|
| d of the proxy (a year) | +4.952% |
| d of the variant with KMLMSIM only | -1.308% |
| calibration window | 2023-02-09 to 2026-11-27 (954 returns) |
| proxy against the real fund: monthly correlation / tracking error / yearly growth (model, real) | 0.811 / 6.8 pp / -0.13%, -0.13% (45 months) |
| proxy with d = 0 against the real fund: monthly correlation / tracking error / yearly growth (model, real) | 0.811 / 6.8 pp / 4.93%, -0.13% (45 months) |
| variant with KMLMSIM only against the real fund: monthly correlation / tracking error / yearly growth (model, real) | 0.359 / 12.0 pp / -0.13%, -0.13% (45 months) |

The calibration forces the proxy's growth over 2023-02 to 2026-11 to equal the real fund's (-0.13% a year), so its fidelity on those months is the only independent check: a monthly correlation of 0.811 and a tracking error of 6.8 points a year over 45 months (H9 passes: below 0.95). The legacy measured 0.36 for its model with KMLMSIM as the only managed-futures leg against the real fund; the same variant gives 0.359 here. A d of +4.95% a year means the proxy ran that much above the real fund over a window in which managed futures did poorly, and the same d is charged on every session before 2023.

## The portfolio (P1 and P2)

![The slice alone with each exit](assets/fig01-growth-s2.png)

P1, study portfolio/000's final portfolio:

| exit | CAGR | max drawdown | Sharpe | worst year | 2000-02 | 2008 | Covid | 2022 | gain over IEF | P(ends ahead) |
|---|---|---|---|---|---|---|---|---|---|---|
| IEF (the base exit) | 13.56% | -40.5% | 0.66 | -21.4% | -33.0% | -40.1% | -33.9% | -21.9% | — | — |
| KMLM | 13.48% | -36.4% | 0.66 | -17.9% | -35.1% | -36.4% | -33.2% | -17.9% | -0.06 pp | 0.405 |
| DBMF | 13.73% | -38.7% | 0.67 | -20.0% | -31.0% | -38.7% | -34.9% | -18.4% | +0.15 pp | 0.756 |
| RSBT (proxy, real from 2023-02) | 13.77% | -37.9% | 0.67 | -18.5% | -30.1% | -37.9% | -34.4% | -20.0% | +0.19 pp | 0.810 |
| RSBT less 2% a year | 13.67% | -38.1% | 0.67 | -18.9% | -30.6% | -38.1% | -34.4% | -20.2% | +0.10 pp | 0.672 |
| 50 IEF / 50 KMLM | 13.52% | -38.4% | 0.66 | -19.7% | -34.1% | -38.3% | -33.5% | -19.5% | -0.03 pp | 0.411 |
| T-bills (control) | 13.23% | -41.8% | 0.65 | -23.6% | -34.7% | -41.4% | -34.2% | -20.1% | -0.28 pp | 0.023 |

1999-12-31 to 2026-11-27, 323 months, 1.56 switches a year. Reality Check p 0.441, SPA p 0.355, best RSBT (6 exits other than IEF, 5,000 resamples)

P2, the same legs on the long history (DBMF has no history there):

| exit | CAGR | max drawdown | Sharpe | worst year | 2000-02 | 2008 | Covid | 2022 | gain over IEF | P(ends ahead) |
|---|---|---|---|---|---|---|---|---|---|---|
| IEF (the base exit) | 16.22% | -39.9% | 0.76 | -19.4% | -36.0% | -39.3% | -35.7% | -22.3% | — | — |
| KMLM | 16.16% | -39.5% | 0.75 | -15.5% | -38.1% | -34.8% | -35.0% | -17.1% | -0.04 pp | 0.437 |
| RSBT (proxy, real from 2023-02) | 16.37% | -37.6% | 0.76 | -18.3% | -33.2% | -37.5% | -36.2% | -19.7% | +0.13 pp | 0.761 |
| RSBT less 2% a year | 16.28% | -37.9% | 0.76 | -18.5% | -33.7% | -37.8% | -36.2% | -19.9% | +0.05 pp | 0.617 |
| 50 IEF / 50 KMLM | 16.19% | -38.1% | 0.76 | -17.4% | -37.1% | -37.0% | -35.3% | -19.6% | -0.02 pp | 0.444 |
| T-bills (control) | 15.93% | -41.3% | 0.74 | -21.3% | -37.8% | -40.7% | -35.8% | -20.5% | -0.24 pp | 0.011 |

1987-12-31 to 2026-11-27, 467 months, 1.44 switches a year. Reality Check p 0.452, SPA p 0.369, best RSBT (5 exits other than IEF, 5,000 resamples)

In the portfolio the exit is 20% of the money and the slice is off 21.8% of the sessions, so the effect is diluted: no exit moves the CAGR by more than about 0.3 points a year in either ruler (T-bills, the largest, by 0.32 points of CAGR in P1). The one visible change is the maximum drawdown: KMLM takes it from -40.5% to -36.4% (4.1 points shallower) at the cost of 0.06 points a year, RSBT to -37.9% and DBMF to -38.7%. T-bills cost 0.28 points a year and make the drawdown deeper (-41.8%).

## The slice alone (S1 and S2)

| exit | CAGR | max drawdown | Sharpe | worst year | 2000-02 | 2008 | Covid | 2022 | gain over IEF | P(ends ahead) |
|---|---|---|---|---|---|---|---|---|---|---|
| IEF (the base exit) | 15.00% | -58.5% | 0.54 | -49.2% | -38.8% | -34.3% | -44.5% | -51.1% | — | — |
| KMLM | 13.97% | -56.4% | 0.50 | -36.7% | -44.8% | -40.9% | -45.2% | -40.5% | -0.90 pp | 0.279 |
| DBMF | 15.75% | -56.3% | 0.56 | -36.6% | -35.2% | -34.3% | -44.5% | -39.7% | +0.65 pp | 0.723 |
| RSBT (proxy, real from 2023-02) | 15.81% | -57.3% | 0.56 | -45.6% | -35.5% | -33.8% | -44.2% | -42.4% | +0.71 pp | 0.741 |
| RSBT less 2% a year | 15.26% | -58.0% | 0.54 | -46.4% | -37.1% | -33.9% | -44.2% | -42.9% | +0.22 pp | 0.585 |
| 50 IEF / 50 KMLM | 14.64% | -55.3% | 0.53 | -42.7% | -40.9% | -36.1% | -44.8% | -43.9% | -0.32 pp | 0.336 |
| T-bills (control) | 13.46% | -54.7% | 0.50 | -42.7% | -42.4% | -34.3% | -45.2% | -45.6% | -1.34 pp | 0.029 |

1999-12-31 to 2026-11-27, 323 months, 1.56 switches a year. Reality Check p 0.465, SPA p 0.383, best RSBT (6 exits other than IEF, 5,000 resamples)

| exit | CAGR | max drawdown | Sharpe | worst year | 2000-02 | 2008 | Covid | 2022 | gain over IEF | P(ends ahead) |
|---|---|---|---|---|---|---|---|---|---|---|
| IEF (the base exit) | 16.68% | -60.2% | 0.54 | -49.2% | -38.8% | -34.3% | -44.5% | -51.1% | — | — |
| KMLM | 15.84% | -70.4% | 0.52 | -39.0% | -44.8% | -40.9% | -45.2% | -40.5% | -0.72 pp | 0.298 |
| RSBT (proxy, real from 2023-02) | 17.19% | -64.7% | 0.55 | -45.6% | -35.5% | -33.8% | -44.2% | -42.4% | +0.44 pp | 0.690 |
| RSBT less 2% a year | 16.71% | -65.8% | 0.54 | -46.4% | -37.1% | -33.9% | -44.2% | -42.9% | +0.03 pp | 0.518 |
| 50 IEF / 50 KMLM | 16.38% | -65.1% | 0.53 | -42.7% | -40.9% | -36.1% | -44.8% | -43.9% | -0.25 pp | 0.353 |
| T-bills (control) | 15.31% | -63.7% | 0.51 | -46.9% | -42.4% | -34.3% | -45.2% | -45.6% | -1.17 pp | 0.013 |

1987-12-31 to 2026-11-27, 467 months, 1.44 switches a year. Reality Check p 0.480, SPA p 0.394, best RSBT (5 exits other than IEF, 5,000 resamples)

Alone, the exit is the whole slice while it is off and the differences are larger and less stable: RSBT +0.71 points a year (P 0.741) and DBMF +0.65 (P 0.723) on S2, KMLM -0.90 (P 0.279), the mix -0.32 (P 0.336). On the long ruler S1 the maximum drawdown of RSBT is worse than IEF's (-64.7% against -60.2%) and KMLM's is -70.4%.

![Gain over IEF](assets/fig02-gain.png)

![P(ends ahead of IEF)](assets/fig03-p.png)

## Why "uncorrelated" is not enough: the sessions the slice is off

| window | asset | annualised return on the off sessions | sessions | share of sessions off |
|---|---|---|---:|---|
| S1: 1987-12-31 to 2026-11-27 | RSBT | 11.5% | 2134 | 21.8% |
| S1: 1987-12-31 to 2026-11-27 | IEF | 8.8% | 2134 | 21.8% |
| S1: 1987-12-31 to 2026-11-27 | KMLM | 5.4% | 2134 | 21.8% |
| S1: 1987-12-31 to 2026-11-27 | CASH | 2.7% | 2134 | 21.8% |
| S1: 1987-12-31 to 2026-11-27 | SPY | 7.3% | 2134 | 21.8% |
| S2: 1999-12-31 to 2026-11-27 | RSBT | 11.5% | 1712 | 25.3% |
| S2: 1999-12-31 to 2026-11-27 | IEF | 7.9% | 1712 | 25.3% |
| S2: 1999-12-31 to 2026-11-27 | KMLM | 4.2% | 1713 | 25.3% |
| S2: 1999-12-31 to 2026-11-27 | CASH | 1.9% | 1712 | 25.3% |
| S2: 1999-12-31 to 2026-11-27 | DBMF | 11.0% | 1711 | 25.3% |
| S2: 1999-12-31 to 2026-11-27 | SPY | -0.0% | 1712 | 25.3% |

![Return on the off sessions](assets/fig04-off-sessions.png)

The low correlation of trend with stocks is an average over all days; the exit is used only after SPY has closed below its 200-day average. On those sessions (21.8% of the days since 1988, gross of cost and tax) IEF earned 8.8% a year against 5.4% for KMLM and 2.7% for T-bills (H4 passes). RSBT earned 11.5% on them, since it keeps the bond and adds the managed futures on top; the proxy carries that number before 2023. That is the same reading as the swap against the stack: the 50 / 50 mix, which gives up half of the bond, has a gain of -0.32 points a year on S2 while RSBT has +0.71 (H5 passes).

## Where RSBT's edge comes from

| ruler | exit | best three years | their log difference | whole period | best years worth more than the whole |
|---|---|---|---|---|---|
| P1 | RSBT | 2008, 2002, 2000 | +9.6 pp | +5.1 pp | yes |
| P1 | KMLM | 2022, 2008, 2004 | +10.8 pp | -1.7 pp | yes |
| P1 | DBMF | 2022, 2000, 2008 | +8.5 pp | +4.1 pp | yes |
| S2 | RSBT | 2008, 2002, 2000 | +44.4 pp | +19.0 pp | yes |
| S2 | KMLM | 2022, 2008, 2000 | +46.2 pp | -24.2 pp | yes |
| S2 | DBMF | 2022, 2000, 2008 | +40.4 pp | +17.6 pp | yes |

| year | RSBT less IEF, S2 (log-return) |
|---|---|
| 1999 | +0.0 pp |
| 2000 | +13.9 pp |
| 2001 | -4.6 pp |
| 2002 | +14.1 pp |
| 2003 | -2.0 pp |
| 2004 | -1.2 pp |
| 2005 | -0.1 pp |
| 2006 | +3.4 pp |
| 2007 | +3.3 pp |
| 2008 | +16.4 pp |
| 2009 | -7.9 pp |
| 2010 | -0.2 pp |
| 2011 | +1.3 pp |
| 2012 | +0.2 pp |
| 2013 | -0.1 pp |
| 2014 | -0.0 pp |
| 2015 | -4.5 pp |
| 2016 | -1.8 pp |
| 2017 | +0.0 pp |
| 2018 | -2.0 pp |
| 2019 | -1.4 pp |
| 2020 | -2.6 pp |
| 2021 | +0.2 pp |
| 2022 | +6.8 pp |
| 2023 | -7.2 pp |
| 2024 | +0.0 pp |
| 2025 | -6.3 pp |
| 2026 | +1.3 pp |

![RSBT less IEF by calendar year](assets/fig05-years.png)

On the slice alone the three best calendar years of the difference (2008, 2002, 2000: +16.4, +14.1, +13.9 points) add 44.4 points of log-return against 19.0 for the whole period, so outside them RSBT is behind IEF (H7 passes). In the years the real fund trades, the difference is -7.2 points in 2023 (the whole calendar year, the proxy until the first week of February), 0.0 in 2024 and -6.3 in 2025.

## The gates and the SPA

| ruler | window | exits tested | months | Reality Check p | SPA p | best |
|---|---|---:|---:|---|---|---|
| P1 | 1999-12-31 to 2026-11-27 | 6 | 323 | 0.441 | 0.355 | RSBT |
| P2 | 1987-12-31 to 2026-11-27 | 5 | 467 | 0.452 | 0.369 | RSBT |
| S1 | 1987-12-31 to 2026-11-27 | 5 | 467 | 0.480 | 0.394 | RSBT |
| S2 | 1999-12-31 to 2026-11-27 | 6 | 323 | 0.465 | 0.383 | RSBT |

| ruler | challenger | pbo | dsr | walk_forward | bootstrap | cost_stress | required passed | monitoring 12m / 3m | all 7 | DSR p-value at n = 7 / 14 |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | KMLM | fail | fail | fail | fail | fail | 0 of 5 | fail / pass | 1 of 7 | 0.932 / 0.968 |
| P1 | DBMF | fail | fail | fail | fail | pass | 1 of 5 | pass / pass | 3 of 7 | 0.766 / 0.859 |
| P1 | RSBT | fail | fail | fail | fail | pass | 1 of 5 | pass / fail | 2 of 7 | 0.702 / 0.810 |
| P1 | RSBT_DECAY | fail | fail | fail | fail | pass | 1 of 5 | pass / fail | 2 of 7 | 0.826 / 0.901 |
| P1 | IEF_KMLM | fail | fail | fail | fail | fail | 0 of 5 | fail / pass | 1 of 7 | 0.936 / 0.969 |
| S2 | KMLM | pass | fail | fail | fail | fail | 1 of 5 | fail / pass | 2 of 7 | 0.945 / 0.974 |
| S2 | DBMF | pass | fail | fail | fail | pass | 2 of 5 | fail / pass | 3 of 7 | 0.741 / 0.841 |
| S2 | RSBT | pass | fail | fail | fail | pass | 2 of 5 | pass / fail | 3 of 7 | 0.709 / 0.816 |
| S2 | RSBT_DECAY | pass | fail | fail | fail | pass | 2 of 5 | pass / fail | 3 of 7 | 0.834 / 0.907 |
| S2 | IEF_KMLM | pass | fail | fail | fail | fail | 1 of 5 | fail / pass | 2 of 7 | 0.945 / 0.974 |

![The seven gates](assets/fig06-gates.png)

The SPA does not reject in any ruler (p 0.355 to 0.394; the Reality Check 0.441 to 0.480). On the paired difference over IEF the best challenger (RSBT) passes 1 of the 5 required gates in P1 (cost stress) and 2 on S2 (the PBO and cost stress); the DSR fails for every challenger at the family's n, and the DSR p-value at n = 7 and n = 14 reads 0.702 and 0.810 (P1) and 0.709 and 0.816 (S2) for RSBT, also failing (H8 passes).

### The decision

| context | candidate | SPA p | P primary | P long | drawdown vs IEF | switches a year | required gates | swap | clauses that fail |
|---|---|---|---|---|---|---|---|---|---|
| portfolio (P1 against P2) | KMLM | 0.355 | 0.405 | 0.437 | +4.1 pp | 1.56 | 0 of 5 | no | spa, p_primary, p_long, gates |
| portfolio (P1 against P2) | DBMF | 0.355 | 0.756 | — | +1.8 pp | 1.56 | 1 of 5 | no | spa, p_primary, gates |
| portfolio (P1 against P2) | RSBT | 0.355 | 0.810 | 0.761 | +2.6 pp | 1.56 | 1 of 5 | no | spa, p_primary, p_long, gates |
| portfolio (P1 against P2) | RSBT_DECAY | 0.355 | 0.672 | 0.617 | +2.3 pp | 1.56 | 1 of 5 | no | spa, p_primary, p_long, gates |
| portfolio (P1 against P2) | IEF_KMLM | 0.355 | 0.411 | 0.444 | +2.1 pp | 1.56 | 0 of 5 | no | spa, p_primary, p_long, gates |
| slice_alone (S2 against S1) | KMLM | 0.383 | 0.279 | 0.298 | +2.1 pp | 1.56 | 1 of 5 | no | spa, p_primary, p_long, gates |
| slice_alone (S2 against S1) | DBMF | 0.383 | 0.723 | — | +2.2 pp | 1.56 | 2 of 5 | no | spa, p_primary, gates |
| slice_alone (S2 against S1) | RSBT | 0.383 | 0.741 | 0.690 | +1.2 pp | 1.56 | 2 of 5 | no | spa, p_primary, p_long, gates |
| slice_alone (S2 against S1) | RSBT_DECAY | 0.383 | 0.585 | 0.518 | +0.5 pp | 1.56 | 2 of 5 | no | spa, p_primary, p_long, gates |
| slice_alone (S2 against S1) | IEF_KMLM | 0.383 | 0.336 | 0.353 | +3.2 pp | 1.56 | 1 of 5 | no | spa, p_primary, p_long, gates |

Recommended exit: IEF

Every candidate fails the SPA clause, the primary P bar and the required gates, and all but DBMF also fail the long-ruler bar. The clauses that hold are the drawdown (every candidate's is shallower than IEF's, by 0.5 to 4.1 points) and the switches (1.56 a year, the same for every exit). IEF stays (H1 passes).

## The real-fund window

| ruler | exit | CAGR | max drawdown | gain over IEF | P(ends ahead) |
|---|---|---|---|---|---|
| P1: 2023-02-08 to 2026-11-27 | IEF (the base exit) | 22.24% | -23.6% | — | — |
| P1: 2023-02-08 to 2026-11-27 | KMLM | 21.64% | -24.1% | -0.49 pp | 0.024 |
| P1: 2023-02-08 to 2026-11-27 | DBMF | 22.11% | -23.9% | -0.11 pp | 0.288 |
| P1: 2023-02-08 to 2026-11-27 | RSBT (proxy, real from 2023-02) | 21.75% | -24.8% | -0.40 pp | 0.063 |
| P1: 2023-02-08 to 2026-11-27 | 50 IEF / 50 KMLM | 21.94% | -23.8% | -0.25 pp | 0.025 |
| P1: 2023-02-08 to 2026-11-27 | T-bills (control) | 22.17% | -23.7% | -0.06 pp | 0.287 |
| P1 | SPY | 17.84% | -18.7% | — | — |
| S2: 2023-02-08 to 2026-11-27 | IEF (the base exit) | 20.91% | -33.0% | — | — |
| S2: 2023-02-08 to 2026-11-27 | KMLM | 17.68% | -33.0% | -2.65 pp | 0.020 |
| S2: 2023-02-08 to 2026-11-27 | DBMF | 20.10% | -33.0% | -0.66 pp | 0.277 |
| S2: 2023-02-08 to 2026-11-27 | RSBT (proxy, real from 2023-02) | 18.34% | -33.2% | -2.11 pp | 0.049 |
| S2: 2023-02-08 to 2026-11-27 | 50 IEF / 50 KMLM | 19.30% | -33.0% | -1.32 pp | 0.020 |
| S2: 2023-02-08 to 2026-11-27 | T-bills (control) | 20.49% | -33.0% | -0.34 pp | 0.281 |
| S2 | SPY | 17.84% | -18.7% | — | — |

P1: 59 sessions off, 7 state changes, 46 months; S2: 59 sessions off, 7 state changes, 46 months

From 2023-02-08 every fund is real (IEF, KMLM, DBMF and RSBT), so no proxy enters. The window has 59 sessions off and 7 changes of state, so it is descriptive and the P column is not a test. All five alternatives are behind IEF: RSBT by 2.11 points a year on the slice alone (P 0.049) and 0.40 in the portfolio (P 0.063), KMLM by 2.65 and 0.49, DBMF by 0.66 and 0.11, T-bills by 0.34 and 0.06. The window is also one in which SPY made 17.84% a year with a maximum drawdown of -18.7%, so the slice was mostly on.

## Hypotheses

| H | passes | measured |
|---|---|---|
| H1 | yes | swap_portfolio [], swap_slice [], failed_clauses {portfolio {KMLM [spa, p_primary, p_long, gates], DBMF [spa, p_primary, gates], RSBT [spa, p_primary, p_long, gates], RSBT_DECAY [spa, p_primary, p_long, gates], IEF_KMLM [spa, p_primary, p_long, gates]}, slice_alone {KMLM [spa, p_primary, p_long, gates], DBMF [spa, p_primary, gates], RSBT [spa, p_primary, p_long, gates], RSBT_DECAY [spa, p_primary, p_long, gates], IEF_KMLM [spa, p_primary, p_long, gates]}} |
| H2 | yes | best {P1 RSBT, S2 RSBT}, rsbt {P1 {delta 0.002, p 0.810}, S2 {delta 0.007, p 0.741}} |
| H3 | yes | s2_delta -0.009, p1_mdd_gain 0.041 |
| H4 | yes | ann {IEF 0.088, KMLM 0.054, CASH 0.027, RSBT 0.115, SPY 0.073}, off_share 0.218 |
| H5 | yes | mix_delta -0.003, rsbt_delta 0.007 |
| H6 | yes | delta {P1 -0.003, S2 -0.013} |
| H7 | yes | years [2008, 2002, 2000], top 0.444, total 0.190 |
| H8 | yes | gates {P1 {best RSBT, required_passed 1, required {pbo False, dsr False, walk_forward False, bootstrap False, cost_stress True}}, S2 {best RSBT, required_passed 2, required {pbo True, dsr False, walk_forward False, bootstrap False, cost_stress True}}}, spa_p {P1 0.355, P2 0.369, S1 0.394, S2 0.383} |
| H9 | yes | corr 0.811, te 0.068, months 45, corr_kmlm_only 0.359 |

All nine came out as registered. The registered bars are low for a result that "holds": H1, H4 to H6 and H8 are statements that something fails or is worse, so their passing is the absence of an edge.

## Wealth against SPY

![Relative wealth](assets/fig07-relative.png)

With IEF as the exit the final portfolio ends 3.76 times SPY after tax (13.56% against 8.11% a year, drawdown -40.5% against -55.1%) and was ahead of SPY on 96.4% of the days after the 252-session warm-up; on the slice alone the exit-IEF curve ends 5.28 times SPY (15.00% a year). Over 5-year windows the portfolio is ahead of SPY in 86.9% and over 10-year windows in 100%; the slice alone in 81.1% and 99.4%. This is the IEF base case, shown as the context of the choice.

## Robustness

| ruler | scenario | IEF | KMLM | DBMF | RSBT | RSBT_DECAY | IEF_KMLM | CASH |
|---|---|---|---|---|---|---|---|---|
| P1 | base | 13.56% (+0.00 pp) | 13.48% (-0.06 pp) | 13.73% (+0.15 pp) | 13.77% (+0.19 pp) | 13.67% (+0.10 pp) | 13.52% (-0.03 pp) | 13.23% (-0.28 pp) |
| P1 | cost_2x | 13.51% (+0.00 pp) | 13.43% (-0.06 pp) | 13.68% (+0.15 pp) | 13.72% (+0.19 pp) | 13.62% (+0.10 pp) | 13.47% (-0.03 pp) | 13.19% (-0.28 pp) |
| P1 | cost_3x | 13.46% (+0.00 pp) | 13.38% (-0.06 pp) | 13.63% (+0.15 pp) | 13.67% (+0.19 pp) | 13.57% (+0.10 pp) | 13.42% (-0.03 pp) | 13.14% (-0.28 pp) |
| P1 | one_session_later | 13.15% (+0.00 pp) | 13.09% (-0.05 pp) | 13.29% (+0.12 pp) | 13.32% (+0.14 pp) | 13.21% (+0.05 pp) | 13.12% (-0.03 pp) | 12.85% (-0.27 pp) |
| S2 | base | 15.00% (+0.00 pp) | 13.97% (-0.90 pp) | 15.75% (+0.65 pp) | 15.81% (+0.71 pp) | 15.26% (+0.22 pp) | 14.64% (-0.32 pp) | 13.46% (-1.34 pp) |
| S2 | cost_2x | 14.83% (+0.00 pp) | 13.80% (-0.90 pp) | 15.58% (+0.65 pp) | 15.64% (+0.71 pp) | 15.09% (+0.22 pp) | 14.47% (-0.32 pp) | 13.29% (-1.34 pp) |
| S2 | cost_3x | 14.66% (+0.00 pp) | 13.63% (-0.90 pp) | 15.41% (+0.65 pp) | 15.47% (+0.71 pp) | 14.92% (+0.22 pp) | 14.30% (-0.32 pp) | 13.12% (-1.34 pp) |
| S2 | one_session_later | 12.57% (+0.00 pp) | 11.60% (-0.86 pp) | 13.08% (+0.45 pp) | 13.06% (+0.43 pp) | 12.52% (-0.05 pp) | 12.23% (-0.30 pp) | 11.13% (-1.28 pp) |

CAGR after tax (gain over IEF).

| ruler | window | IEF | KMLM | DBMF | RSBT | RSBT_DECAY | IEF_KMLM | CASH |
|---|---|---|---|---|---|---|---|---|
| P1 | 2000-2009 | 7.57% | 7.95% (+0.35 pp) | 8.22% (+0.59 pp) | 8.42% (+0.79 pp) | 8.25% (+0.63 pp) | 7.76% (+0.17 pp) | 7.01% (-0.53 pp) |
| P1 | 2010-2019 | 15.51% | 14.82% (-0.60 pp) | 15.10% (-0.35 pp) | 15.36% (-0.13 pp) | 15.30% (-0.18 pp) | 15.16% (-0.30 pp) | 15.12% (-0.33 pp) |
| P1 | 2020-2026 | 19.32% | 19.42% (+0.09 pp) | 19.59% (+0.22 pp) | 19.09% (-0.20 pp) | 19.01% (-0.26 pp) | 19.39% (+0.05 pp) | 19.43% (+0.09 pp) |
| S2 | 2000-2009 | 8.26% | 8.95% (+0.64 pp) | 11.37% (+2.87 pp) | 12.13% (+3.57 pp) | 11.24% (+2.76 pp) | 8.80% (+0.50 pp) | 5.56% (-2.49 pp) |
| S2 | 2010-2019 | 21.00% | 17.15% (-3.18 pp) | 18.81% (-1.81 pp) | 20.06% (-0.78 pp) | 19.74% (-1.04 pp) | 19.11% (-1.56 pp) | 19.03% (-1.62 pp) |
| S2 | 2020-2026 | 15.70% | 15.78% (+0.07 pp) | 16.91% (+1.04 pp) | 14.37% (-1.15 pp) | 13.93% (-1.52 pp) | 15.95% (+0.22 pp) | 16.31% (+0.53 pp) |

| ruler | entry | IEF | KMLM | DBMF | RSBT | RSBT_DECAY | IEF_KMLM | CASH |
|---|---|---|---|---|---|---|---|---|
| P1 | 2003-01-02 | 16.45% | 16.47% (+0.01 pp) | 16.51% (+0.04 pp) | 16.48% (+0.02 pp) | 16.40% (-0.05 pp) | 16.46% (+0.01 pp) | 16.24% (-0.18 pp) |
| P1 | 2010-01-04 | 17.32% | 16.95% (-0.32 pp) | 17.19% (-0.11 pp) | 17.15% (-0.15 pp) | 17.08% (-0.20 pp) | 17.14% (-0.15 pp) | 17.13% (-0.16 pp) |
| P1 | 2015-01-02 | 16.43% | 16.26% (-0.15 pp) | 16.39% (-0.03 pp) | 16.16% (-0.23 pp) | 16.09% (-0.29 pp) | 16.35% (-0.07 pp) | 16.39% (-0.03 pp) |
| S2 | 2003-01-02 | 18.44% | 17.81% (-0.53 pp) | 18.60% (+0.14 pp) | 18.38% (-0.05 pp) | 17.94% (-0.42 pp) | 18.28% (-0.13 pp) | 17.40% (-0.88 pp) |
| S2 | 2010-01-04 | 19.24% | 16.99% (-1.88 pp) | 18.48% (-0.64 pp) | 18.20% (-0.87 pp) | 17.83% (-1.18 pp) | 18.24% (-0.83 pp) | 18.30% (-0.79 pp) |
| S2 | 2015-01-02 | 14.37% | 13.20% (-1.02 pp) | 14.11% (-0.22 pp) | 12.88% (-1.30 pp) | 12.51% (-1.62 pp) | 13.94% (-0.38 pp) | 14.24% (-0.11 pp) |

The gain over IEF does not depend on the cost (2x and 3x move every CAGR by about 0.05 and 0.1 points a year in the portfolio and 0.17 and 0.34 on the slice alone and leave the gains unchanged). One session later cuts the RSBT gain on S2 from +0.71 to +0.43 points and the decayed RSBT to -0.05. By sub-window, RSBT is +3.57 points on S2 in 2000-2009 and -0.78 in 2010-2019 and -1.15 in 2020-2026; entering in 2003, 2010 and 2015 the gain is -0.05, -0.87 and -1.30. The gain exists in one decade.

## What changed vs the legacy

There is no post; the comparison is with the legacy study `sleeve-off-mf`. 108 cells were compared with a tolerance fixed before the run, each on the legacy's window (the rulers cut at 2026-09-30, DBMFSIM as it is): **76 are within the tolerance, 30 are outside and 2 cannot be compared** (the legacy's simulated RSBT is not in the store).

| | Legacy | Rebuilt here | Why |
|---|---|---|---|
| RSBT before 2023-02-08 | the reference site's simulated RSBT from 2000 (RSBTSIM, and RSBTX built on it) | one explicit proxy, IEF + MF - CASHX - d, calibrated on the real fund (d = +4.95% a year) | no RSBTSIM in the store and none fetched |
| Tax | USD, 15% of the year's net realised gain, the last year's tax taken from the final equity (its `same_year_usd` default; the BRL rule with the PTAX exists in its engine but was not the mode used) | USD, 15% of the net gain each year, final sale deferred | the database has no PTAX; the two USD variants differ only in the last year's tax |
| Gates | seven, deflated at the legacy's own trial count | five required and two monitoring, DSR at 1,068,429 | `oq_tools.validation` |
| Reality Check and SPA | the legacy's challengers | 5 challengers and T-bills as a control column | cash was added as the control |
| MCS 90% | reported | not rebuilt | `oq_tools.validation` has no implementation |
| 50 / 50 IEF / KMLM | monthly rebalance with the switch-day trades | daily rebalance inside the exit (the mean of the two daily returns) | a simpler definition |
| DBMF | DBMFSIM | the real fund spliced on DBMFSIM less 0.85% (parity: DBMFSIM as it is) | study portfolio/000's convention |

Of the 30 cells outside the tolerance, **20 rest on RSBT** and are expected to differ for the first reason above: S2's RSBT and RSBT-less-2% rows (CAGR 17.90% against 16.82%, gain +1.64 against +0.72 points, P 0.88 against 0.74, and the CAGR, drawdown and gain of both), the drawdown and P of both in P2 and the CAGR and P of both in S1, the P of RSBT less 2% in P1, the return of RSBT on the off sessions (14.9% against 11.6%), the calibration's d (-0.29% against +4.95%, which are not the same quantity: the legacy's is for its KMLMSIM model against its own RSBTSIM series, here it is the DBMF model against the real fund; the closest analogue here is the KMLMSIM-only variant's -1.31%) and the correlation of the KMLMSIM-only variant (0.357 against 0.359, outside a tolerance of 0.001). Two more cells cannot be compared (the legacy's own series against the model, and against the real fund). The other 19 of the 41 cells that rest on RSBT fall inside the tolerance: the expectation that every one of them would be outside was wrong, and is reported as such (they include P1's RSBT CAGR 14.65% against 14.47%, drawdown -39.2% against -37.9%, P 0.90 against 0.81).

The **10 outside cells that do not rest on RSBT**:

- **DBMF, 5 cells** (legacy against here): P(ends ahead) in P1 (0.65 against 0.79) and on S2 (0.62 against 0.76), the CAGR on S2 (16.41% against 16.92%), its gain on S2 (+0.35 against +0.81 points) and the gates passed in P1 (3 against 1). Not isolated: the store's DBMFSIM is not the legacy's file.
- **The gates passed (of seven)**: KMLM in P1 (2 against 0) and the 50 / 50 mix in P1 (2 against 0), a different gate set and a different deflation.
- **The SPA p in P1, P2 and S1** (legacy 0.24, 0.19 and 0.23; here 0.35, 0.36 and 0.38 on the parity cut): the SPA here has T-bills as a control column and a different RSBT history. S2 (0.28 against 0.37) is inside the tolerance of 0.10. Not isolated.

**Errata to the pre-registration** (`meta.yaml` is frozen and was not edited): it described the legacy's tax as BRL with the PTAX, but the legacy ran its USD `same_year_usd` mode, and it gave the legacy's SPA / Reality Check p as 0.23 to 0.28 where the legacy reports 0.19 to 0.28. Neither enters a bar or a result.

The identities registered with the studies already migrated: the final portfolio with each exit equals study portfolio/000's to the last digit (IEF: FINAL, T-bills: FINAL_TBILL, KMLM: HUNT_H15, CAGR and maximum drawdown), and the slice alone with IEF equals study trend-sleeve/001's SLICE_IEF. **One registered identity fails**: the slice alone with cash against study trend-sleeve/001's SLICE_CASH (13.46% against 13.03%, a gap of 4.3e-3; the registered tolerance is 1e-6, so the identity fails and is reported as such). Study trend-sleeve/001 held "cash" as a column named `CASH`, which the simulator treats as uninvested money with no interest; this study holds the T-bill fund series (the `TBILL` column, as study portfolio/000's FINAL_TBILL does), so trend-sleeve/001's cash exit earns nothing. This is reported and study trend-sleeve/001 was not edited.

| identity | this study | cited | abs diff |
|---|---|---|---|
| FINAL_IEF_is_015 (P1, exit IEF): cagr | 0.135557 | 0.135557 | 0.00e+00 |
| FINAL_IEF_is_015 (P1, exit IEF): mdd | -0.404712 | -0.404712 | 0.00e+00 |
| FINAL_CASH_is_015 (P1, exit CASH): cagr | 0.132346 | 0.132346 | 0.00e+00 |
| FINAL_CASH_is_015 (P1, exit CASH): mdd | -0.417961 | -0.417961 | 0.00e+00 |
| FINAL_KMLM_is_015 (P1, exit KMLM): cagr | 0.134845 | 0.134845 | 0.00e+00 |
| FINAL_KMLM_is_015 (P1, exit KMLM): mdd | -0.364141 | -0.364141 | 0.00e+00 |
| S2_IEF_is_017 (S2, exit IEF): cagr | 0.150000 | 0.150000 | 0.00e+00 |
| S2_CASH_is_017 (S2, exit CASH): cagr | 0.134574 | 0.130304 | 4.27e-03 |

## Conclusion / what I'd run

- **Keep IEF as the slice's exit.** No challenger meets the rule in any of the four rulers, the SPA does not reject, the best challenger (RSBT) gains 0.19 points a year in the portfolio and 0.71 on the slice alone with P of 0.810 and 0.741, and it lost 2.11 points a year on the slice alone since the real fund exists.
- **If the aim is a shallower drawdown and not more return, KMLM in the seat cuts the portfolio's maximum drawdown by 4.1 points at a cost of 0.06 points a year** (P 0.405); on the slice alone it costs 0.90 points a year. That is a choice of risk, not an edge, and it rests on one managed-futures program.
- **Stacking is not swapping.** The 50 / 50 mix loses 0.32 points a year on the slice alone; the managed futures help (when they help) as an addition to the bond, which is what RSBT is and what study portfolio/000's JPFP leg already does in the portfolio.
- **Not shown**: that RSBT would be worth holding at its real fee, or that the proxy's 2000-2009 gain was real; the real fund has 3.8 years, and the proxy's 4.95% a year calibration comes from them.

**Fund due diligence (Rule 6).** Read on 2026-12-09, each figure with its date.

| Fund | Role | Expense ratio | Net assets | Inception | Source | Risks and notes |
|---|---|---|---|---|---|---|
| IEF | the recommended exit, held when the slice is off | 0.15% | about US$44.1B on 2026-11-11 (the iShares UK page); US$44.97B on 2026-12-08 (study trend-sleeve/001's reading of the US page) | 2002-07-22 | [iShares IEF page](https://www.ishares.com/us/IEF), [iShares 7-10 Year page](https://www.ishares.com/uk/professionals/en/products/239456/ishares-710-year-treasury-bond-etf), read 2026-12-09 | tracks the ICE U.S. Treasury 7-10 Year Bond Index; the study deducts 0.15% a year before the real fund exists; a US page snippet showed a fee of 0% and is read as a display error against the 0.15% of the other pages; no closure risk at this size; interest-rate risk with a duration near 7 years (6.92 years on 2026-12-07 in study trend-sleeve/001's due diligence): IEF was the worst exit on the slice alone in 2022 (-51.1% against -45.6% for T-bills) |
| UPRO | the "on" asset of the slice | see study trend-sleeve/001's due diligence of 2026-12-09 | see study trend-sleeve/001 | 2009-06-23 | study trend-sleeve/001's due diligence | not re-read here: the same day |
| RSBT | the strongest challenger, not recommended | about 1.01% to 1.02% (1.06% in a listing of 2026-06-01) | about US$134M on 2026-07-31 and US$134.0M on 2026-07-17: **older than a month**, a more recent figure was not found | 2023-02-08 | [The Right Trader](https://therighttrader.com/etf/rsbt), [Pensions & Investments](https://etf.pionline.com/fund/RSBT), [mutualfunds.com](https://www.mutualfunds.com/etfs/rsbt-tidal-trust-ii-return-stacked-bonds-managed-futures-etf/), read 2026-12-09 | actively managed (Tidal / Return Stacked), bonds with managed futures on top, so its returns are not those of the bond or the trend index of KMLM; a fee near 1% on about US$134M can lead to a closure, with no notice found; the real fund has 3.8 years |

The portfolio's other legs are in earlier due diligence and were not re-read here: RSST and GDE in study portfolio/001, JPFP in study portfolio/000.

## Caveats

- **RSBT before 2023 is a proxy**, with a monthly correlation of 0.811 to the real fund over 45 months and a d of +4.95% a year calibrated on a window of poor managed-futures returns and applied to every session since 1988; the legacy's calibration was -0.29% on its own series. A different d moves the RSBT rows, so they read the direction, not the size.
- **The sign of the proxy's bias.** The d of +4.95% a year was calibrated on 45 months in which the real RSBT earned about 5 points a year less than IEF plus the managed futures less T-bills of its model, and it is charged on every session before 2023. The legacy's own check points the other way: its simulated RSBT earned 6.85% a year against 9.14% for IEF + DBMFSIM - T-bills, an implied drag near 2.3% a year in CAGR (about 2.1% in log growth, the metric of d), so the proxy here probably understates RSBT before 2023 and "gains little" is probably understated. The decision does not move (the SPA and the gates fail by a wide margin) and no new test was run for it. The same fact explains part of the 20 RSBT cells outside the tolerance and of "+0.71 against +1.64".
- **Not the same RSBT.** The real RSBT holds an aggregate-bond ETF (about 52% AGG in January 2026, per the legacy's due diligence) and ReSolve's own trend program, not IEF and the KMLM or DBMF index; the proxy is a model of it, not a copy.
- **KMLM and DBMF** appear only as alternatives and are not recommended: their expense ratios are study portfolio/000's registered 0.90% and 0.85%, not a new reading; no new due diligence was done on either fund.
- **In-sample.** Every number from 2000 to 2026 was seen before the rule was chosen; the exit was looked at in studies return-stacking/004 and portfolio/000 (T-bills, KMLM) and counted again here. The DSR at the family's n is a floor.
- **Simulated series.** SPY before 1993, UPRO before 2009, IEF before 2002, KMLM and DBMF before their funds exist, and the final portfolio's RSST, GDE and JPFP before theirs.
- **USD and the 15% rule, not BRL**: the PTAX conversion and the broker's cycle are not modelled.
- **The real-fund window is 46 months and 7 changes of state**: it cannot overturn or confirm the 26-year result; it only shows that the sign is not the proxy's.
- **A registered identity failed** (the cash exit against study trend-sleeve/001) and the registered expectation that the RSBT cells would all be outside the tolerance was wrong for 19 of 41; both are reported above.
- **The MCS** was not rebuilt; the SPA has little power on 323 months of differences of a few tenths of a point.
- **Study trend-sleeve/001's cash exit** holds uninvested money, so its SLICE_CASH numbers (and the gates against cash) read a zero-interest exit; this study's T-bill control is not that.

## Reproduce

```
uv run python studies/trend-sleeve/002-sleeve-exit-asset/src/run.py    # about half a minute, writes results/ and assets/
uv run pytest studies/trend-sleeve/002-sleeve-exit-asset/tests
```

The run reads only the market store (`oq_data.store`) and the registered `meta.yaml`; it loads the code of studies return-stacking/004, portfolio/000 and trend-sleeve/001 from their files (never edited), reads the numbers it cites from their `summary.json`, and writes nothing to the database.

## References

- Hoffstein, Faber and Braun, *Return Stacking*.
- Bailey and Lopez de Prado, the probability of backtest overfitting and the deflated Sharpe ratio.
- Hansen, a test for superior predictive ability; White, a reality check for data snooping.
- Politis and Romano, the stationary bootstrap.
- Studies return-stacking/004, portfolio/000, portfolio/001 and trend-sleeve/001 of this repository; the legacy study `etf/sleeve-off-mf`.

<!-- validation: Opus validator, 2 rounds, both keep-draft. Round 1 found text errors (legacy tax mode, proxy-bias caveat, 45 vs 46 months, DD notes, section order), fixed in 9ee68d4; round 2 confirmed those fixes and left six one-line wording items, fixed in the commit that adds this note, with no re-validation and no change to any result. Results reproduced byte for byte. Kept as draft per the verdict; no 3rd round. -->
