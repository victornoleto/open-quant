---
title: "The TQQQ SMA200 dip-buy and volatility shield replicates, beats QQQ in every overlapping 20-year Nasdaq window, and still does not replace the base slice: the QQQ exit and IEF help, a 4% band is picked by every criterion, and the drawdown fails the swap rule"
slug: trend-sleeve/007-tqqq-dipbuy-shield
date: 2026-12-09
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1y5om4l/stresstesting_the_tqqq_200day_sma_dipbuy/
  id: 1y5om4l
  date: 2026-11-26
series: trend-sleeve
asset_class: [us-equity, letf, treasuries]
topics: [dip-buy, volatility-shield, tqqq, selection, monte-carlo, telltale, swap-rule]
related: [foundation/002-relative-equity-vs-benchmark, portfolio/000-return-stacking-final-portfolio, trend-sleeve/001-sleeve-verification, trend-sleeve/004-sleeve-signal-upgrades, trend-sleeve/005-aroon-vs-sma200, trend-sleeve/006-nasdaq-sleeve-horizon]
---

# The TQQQ SMA200 dip-buy and volatility shield replicates, beats QQQ in every overlapping 20-year Nasdaq window, and still does not replace the base slice: the QQQ exit and IEF help, a 4% band is picked by every criterion, and the drawdown fails the swap rule

**TL;DR**

- **The page replicates.** On the page's own conventions (10 bps, no tax) the full rule makes 37.0% a year with a -83.9% maximum drawdown on the synthetic 3x fund of the ^NDX (1985-10 to 2026-11-24) and 44.9% with -57.6% on the real TQQQ (H1 holds). The pieces only work together: the dip-buy alone has a -96.3% drawdown against -90.8% for the SMA alone, and the full rule's 37.0% beats the SMA alone (20.3%), the shield alone (25.4%) and the dip-buy alone (28.2%) (H2 holds).
- **On this repository's ruler the edge is large and comes from the 1990s and the 2010s.** The slice alone after the 15% tax makes 32.9% a year from 1986-11 to 2026-09 against 19.0% for TAT-NDX200: a gap of +11.7 points a year (see Data & method for the gap), P(CAGR above) 1.00 (H3 holds). All 243 neighbouring cells beat TAT-NDX200 and the post's default ranks 9th (H4 holds), but the rule makes 45.4% in 1986-99, 5.0% in 2000-09 and 42.6% in 2010-26, and on the S&P (UPRO) it loses to the base in 1963-87 (6.8% against 10.5%, H5 holds) while winning on the longer windows.
- **The selection does not survive its own filter, and the adopted cell is the three criteria's own pick.** None of the 20 best cells has P(DIP above SMA_X3) of 0.90 at 20 years (the best is 0.76; H6 holds, the holdout criterion falls back to its highest median ratio), and all three criteria pick a 4% band: `4|30|40|2|50` twice and `4|30|50|1|50` once. With the QQQ exit the adopted rule ends above MACRO in 0.78 of the central Nasdaq paths and 0.31 when the premium is cut (H7 holds), and in 0.38 of the S&P paths and 0.25 of its 20-year windows (H8 holds). The QQQ exit does not help in every scenario: it is 0.09 points behind cash in the 756-session blocks (H9 does not hold).
- **TAT-NDXDIP-MACRO (the adopted rule, QQQ exit, IEF) has the highest Nasdaq Monte Carlo median and the most persistence checks, and is still no persistent winner.** P(ends above QQQ at 20 years) is 0.80 in the central scenario and 0.54 when the premium is cut, it ends above QQQ in all of the telltale's 20-year windows since 1986, which overlap (about two independent periods; H10 holds), and IEF is no worse than cash in the four scenarios (H11 holds); but no version passes the persistence criterion (H12 holds: it passes 2 of 4 checks).
- **It does not replace the base slice** (H13 holds). In study portfolio/000's final portfolio the gain is +2.89 points a year with P 1.00, but the drawdown is 3.8 points deeper than the base's (the limit is 2) and the bootstrap gate fails; on the parity cut all four rule gates pass and only the drawdown fails. The base slice stays; TAT-NDXDIP-MACRO is a shadow to monitor, and 2026 is why: the full rule lost 42.9% between 2026-06-02 and 2026-11-24 on the real TQQQ.

## Why

Post #1 of the r/LETFs thread (2026-11-26) stress-tests a rule published on letftest.com: the SMA200 ±3% of the Nasdaq-100 into TQQQ, a dip-buy while out (RSI(10) below 30 with the SMA rising over 50 sessions, stopped 2% under the entry) and a volatility shield (10-day volatility above 50% a year goes to cash, half TQQQ again when the RSI is below 35 for two closes). The post replicates the page, runs it with frictions, looks at 243 neighbouring settings, picks one by three rules written beforehand, runs rolling windows and a Monte Carlo on the Nasdaq (1986+) and the S&P (1885+), and adopts `TAT-NDXDIP-MACRO` as a deliberate bet: 4% band, RSI 30, volatility 40%, stop 2%, rising over 50 sessions, with QQQ in place of cash while the trend is off and no recession alarm is on, and cash replaced by IEF in the follow-up.

This study rebuilds that on the market store and `oq_tools` with every configuration counted (544 trials in a family of 1,069,610), and adds what the post did not have: the swap rule frozen in study trend-sleeve/004 applied in study portfolio/000's final portfolio, the path engine of study trend-sleeve/006 (one asset at a time on 10,000 paths after tax), and the telltale of `oq_tools.core.relative`. The state machine is `oq_tools.signals.composite.dip_shield`; this study's tools commit added `dip_shield_panel`, the same machine over many paths at once, tested column by column against it.

## Data & method

| item | value |
|---|---|
| series end (simulated total returns) | 2026-11-27 |
| sessions of SPYSIM | 35,489 |
| page cut (the legacy's end) | 2026-11-24 |
| last session read | 2026-12-08 |

- **Data.** Total-return series of the store (`oq_data.store`), simulated before each fund's inception, to 2026-11-27; the page's own backtests use the ^NDX price, the ^IRX rate and the real TQQQ with its open (`store.bars`). Nothing is synced and nothing is written to the database. The Monte Carlo and the windows use frozen samples (the Nasdaq from 1986-01-03 and the S&P from 1885-03-20, both to 2026-09-30, the legacy's end).
- **Execution.** Five rulers. **A**, the page: the port of `runBacktest` (fills CLOSE, NEXT and OPEN, 10 bps a side, no tax). **S**, the slice alone: the signal at the close of t, the whole position switches at the close of t+1 and the new asset earns from t+2, 5 bps a side, 15% tax on the gain realised in each year with a final liquidation (study trend-sleeve/003's `curve`). **H**, the path engine of study trend-sleeve/006 (loaded from its file): the wealth liquidated after tax at 10, 20 and 30 years from the historical windows and the Monte Carlo. **T**, the telltale: the continuous curves before tax relative to QQQSIM (SPYSIM on the S&P) through `oq_tools.core.relative`. **P**, study portfolio/000's final portfolio (30% RSST, 15% JPFP, 35% GDE, 20% slice), where the swap decision is made on MAIN (1999-12-31 to the end).
- **The rule.** The states (trend, dip, shield, half) come from `dip_shield`. The weights are this study's: the fund while the trend is on or in a dip; the protection leg in the shield; half and half in the panic; and while off, cash or the protection leg (the cash versions) or, with the MACRO exit, the 1x fund (QQQ, SPY) while the recession alarm is off. The signal of the rules of ruler B is the ^NDX (^GSPC) price, as in the legacy; the selection, the Monte Carlo and the telltale read the total return of the 1x fund, as the legacy selection did.
- **The gap.** The gap of a rule over a comparison is the annualised mean of the monthly log-return difference of their after-tax curves, `exp(12 x mean) - 1`, the quantity the paired bootstrap tests; it is not the difference of the two CAGRs (D_FULL 32.9% less TAT-NDX200 19.0% is 13.9 points; the gap is +11.7). "CAGR difference" below is the plain difference.
- **The grid.** 3^5 = 243 cells: band {2, 3, 4}%, RSI {25, 30, 35}, volatility {40, 50, 60}%, stop {1, 2, 3}%, rising lookback {25, 50, 100} sessions. A cell is written `band|rsi|vol|stop|roc`; the post's default is `3|30|50|2|50` and the adopted setting `4|30|40|2|50`.
- **The selection.** The 20 best cells of this study's own ranking (the legacy's list is not read), on the 3x and 2x funds, in the central scenario and the cut one on both samples. Three criteria written before the run: a holdout (the S&P 1885-1967, filter P(DIP above SMA_X3) of at least 0.90 at 20 years in b63 on the Nasdaq; the winner has the highest median ratio over the 732 historical 20-year windows of the S&P that end by 1967), the mean rank of the median CAGR on six measures, and the centre of the plateau.
- **Monte Carlo.** 10,000 paths of 30 years (seed 20261121, chunks of 1,000 by `SeedSequence.spawn`): b63 (the central one, a mean block of 63 sessions), b21, b252, b756, `cut` (the index premium removed: on the Nasdaq the daily mean moved to the S&P's, on the S&P -2 points a year) and `fin` (+1 point a year of cost per unit of leverage above 1x); `ief-flat` is the b63 check that IEF's edge is not duration luck.
- **Counting.** The configurations of every comparison table, counted once on the base execution:

| block | configs |
|---|---:|
| ruler B rules (the grid holds D_FULL and S_FULL) | 8 |
| grid, Nasdaq and S&P | 486 |
| selection on the 2x fund, less the default's duplicates | 38 |
| DIP-MACRO versions of the distinct cells, two universes | 6 |
| TAT-NDXDIP-MACRO | 1 |
| OCTA_K6_TQQQ | 1 |
| counted here | 540 |
| registered in meta.yaml and TRIALS.csv | 544 |
| family n used by the deflated Sharpe | 1,069,610 |

  The registered 544 is the maximum of the pre-registration (the selection on the 2x fund registered at 38 and at most five distinct cells for the MACRO versions); this run counted 540, so the deflated Sharpe uses the registered family n of 1,069,610 (and is reported at n = 544 and at n = 88, the legacy selection's own count). The DCA addendum of the legacy (7 configurations) and the 50/50 mix of the OCTA comparison (1) are in the ledger as their own rows and are not rebuilt.

## The page's backtest and its ablation

The post downloads the page's engine and replicates it. Here is the port: the synthetic 3x fund on the ^NDX from 1985-10-01 with the next close as the fill, and the real TQQQ from 2010-02-11 with the next open, 10 bps a side, no tax, to 2026-11-24.

![The page's ablation](assets/fig08-page-ablation.png)

| fund | fill | rule | CAGR | max DD | 1985-99 | 2000-09 | 2010-26 |
|---|---|---|---|---|---|---|---|
| synthetic | NEXT | FULL | 37.0% | -83.9% | 54.5% | 8.6% | 42.0% |
| synthetic | NEXT | SMA | 20.3% | -90.8% | 36.4% | -6.8% | 25.9% |
| synthetic | NEXT | SHIELD | 25.4% | -83.1% | 36.7% | 8.2% | 27.2% |
| synthetic | NEXT | DIP | 28.2% | -96.3% | 51.3% | -13.3% | 40.5% |
| synthetic | NEXT | NOROC | 35.3% | -93.2% | 59.8% | -1.1% | 41.4% |
| synthetic | CLOSE | FULL | 39.7% | -77.3% | 58.8% | 7.1% | 46.6% |
| synthetic | CLOSE | SMA | 19.5% | -93.6% | 38.7% | -10.4% | 24.9% |
| synthetic | CLOSE | SHIELD | 26.1% | -75.7% | 41.8% | -0.4% | 31.2% |
| synthetic | CLOSE | DIP | 30.7% | -96.4% | 57.0% | -10.2% | 39.7% |
| synthetic | CLOSE | NOROC | 41.8% | -77.3% | 61.9% | 10.9% | 46.7% |
| synthetic | - | held | 14.8% | -100.0% | — | — | — |
| real | OPEN | FULL | 44.9% | -57.6% | — | — | — |
| real | OPEN | SMA | 26.7% | -63.1% | — | — | — |
| real | OPEN | SHIELD | 28.6% | -63.1% | — | — | — |
| real | OPEN | DIP | 42.9% | -62.1% | — | — | — |
| real | OPEN | NOROC | 44.8% | -67.2% | — | — | — |
| real | NEXT | FULL | 43.7% | -63.0% | — | — | — |
| real | NEXT | SMA | 27.2% | -62.1% | — | — | — |
| real | NEXT | SHIELD | 28.7% | -62.1% | — | — | — |
| real | NEXT | DIP | 41.9% | -68.9% | — | — | — |
| real | NEXT | NOROC | 43.1% | -73.5% | — | — | — |
| real | CLOSE | FULL | 48.5% | -63.2% | — | — | — |
| real | CLOSE | SMA | 26.5% | -66.1% | — | — | — |
| real | CLOSE | SHIELD | 32.7% | -55.9% | — | — | — |
| real | CLOSE | DIP | 41.7% | -66.1% | — | — | — |
| real | CLOSE | NOROC | 48.5% | -71.8% | — | — | — |
| real | - | held | 38.1% | -81.7% | — | — | — |

The full rule on the page's own fill makes 37.0% with a -83.9% drawdown on the synthetic fund and 44.9% with -57.6% on the real TQQQ, the post's numbers to the decimal (H1 holds). The pieces only work together (H2 holds): the trend alone makes 20.3% with -90.8%, the shield alone 25.4% with -83.1%, the dip-buy alone 28.2% with -96.3% (deeper than the trend alone), and the full rule 37.0%. Removing the rising-SMA filter (NOROC) costs 1.7 points of CAGR and 9 points of drawdown. The fill matters: at the same close the full rule makes 39.7% (-77.3%) and on the real TQQQ 48.5%.

Read to the last session the numbers do not move (the real TQQQ ends 2026-11-27):

| cut | fund | CAGR | max DD | first | last |
|---|---|---|---|---|---|
| 2026-11-24 | synthetic | 37.0% | -83.9% | 1985-10-01 | 2026-11-24 |
| 2026-11-24 | real | 44.9% | -57.6% | 2010-02-11 | 2026-11-24 |
| 2026-12-08 | synthetic | 37.0% | -83.9% | 1985-10-01 | 2026-12-08 |
| 2026-12-08 | real | 44.9% | -57.6% | 2010-02-11 | 2026-11-27 |

## The rules on this repository's ruler

Ruler B of the legacy, on the slice alone (100% in the rule, one session delay, 5 bps, the 15% tax with the final liquidation), from 1986-11-03 to 2026-09-30. The signal is the ^NDX price, as in the legacy.

| rule | CAGR after tax | max DD | Sharpe | CAGR before tax | switches/yr | $10k after tax | gap to TAT-NDX200 (pts) | P(beats) |
|---|---|---|---|---|---|---|---|---|
| BASE | 14.8% | -79% | 0.50 | 17.1% | 1.4 | 2,507,340 | -3.5 | 0.26 |
| TAT-NDX200 | 19.0% | -85% | 0.53 | 21.7% | 2.4 | 10,214,665 | — | — |
| D_FULL | 32.9% | -84% | 0.74 | 36.5% | 4.6 | 857,153,352 | +11.7 | 1.00 |
| D_SMA | 16.6% | -92% | 0.50 | 19.4% | 1.7 | 4,634,468 | -2.0 | 0.17 |
| D_SHIELD | 21.5% | -85% | 0.58 | 24.6% | 3.3 | 23,892,379 | +2.2 | 0.77 |
| D_DIP | 24.3% | -97% | 0.63 | 27.4% | 3.1 | 58,222,134 | +4.5 | 0.82 |
| D_NOROC | 31.4% | -93% | 0.71 | 35.2% | 6.1 | 545,631,426 | +10.5 | 0.94 |
| D_FULL_IEF | 34.3% | -84% | 0.76 | 38.0% | 4.6 | 1,296,447,702 | +12.9 | 1.00 |
| D_FULL_QLD | 25.8% | -69% | 0.73 | 28.9% | 4.6 | 93,870,407 | +5.7 | 0.93 |
| TAT-NDXDIP-MACRO | 33.9% | -84% | 0.76 | 37.9% | 6.4 | 1,135,969,829 | +12.5 | 1.00 |
| DIP-ADOPTED_CASH | 32.7% | -84% | 0.74 | 36.8% | 5.9 | 795,271,118 | +11.5 | 1.00 |
| OCTA_K6_TQQQ | 16.4% | -75% | 0.48 | 19.6% | 21.9 | 4,347,830 | -2.1 | 0.35 |
| MACRO | 16.8% | -78% | 0.55 | 19.3% | 1.5 | 4,931,009 | -1.8 | 0.38 |
| TQQQ_BH | 12.6% | -100% | 0.50 | 13.0% | 0.0 | 1,119,487 | -5.4 | 0.33 |
| QQQ_BH | 14.4% | -83% | 0.56 | 14.8% | 0.0 | 2,113,774 | -3.9 | 0.21 |
| SMA_TQQQ_CASH | 15.7% | -90% | 0.48 | 18.4% | 2.4 | 3,412,342 | -2.7 | 0.01 |
| SMA_QLD_CASH | 14.6% | -75% | 0.47 | 16.9% | 2.4 | 2,273,868 | -3.7 | 0.05 |

The full rule makes 32.9% against 19.0% for TAT-NDX200 (SMA200 ±2% of QQQ into TQQQ, IEF while off): a gap of +11.7 points a year, P 1.00 (H3 holds; the post: 34.0% against 19.5%). The ablation repeats the page's: the trend alone into TQQQ is 16.6%, the shield adds 4.9 points, the dip-buy 7.7, together 16.3 over the trend alone. The cost is the switching: 4.6 trades a year against 2.4, and a drawdown of -84%, no better than TAT-NDX200's -85%. Holding IEF while off adds 1.4 points (34.3%) and the 2x fund gives 25.8% with a -69% drawdown.

By era (after tax), the edge is not spread evenly:

| rule | 1986-99 after tax | 2000-09 after tax | 2010-26 after tax | 2003-26 after tax |
|---|---|---|---|---|
| BASE | 13.3% | 7.8% | 20.6% | 19.2% |
| TAT-NDX200 | 31.0% | -2.6% | 24.2% | 20.6% |
| D_FULL | 45.4% | 5.0% | 42.6% | 34.0% |
| D_SMA | 29.7% | -10.1% | 25.3% | 20.9% |
| D_SHIELD | 29.9% | 3.7% | 26.7% | 22.4% |
| D_DIP | 42.0% | -15.6% | 41.0% | 32.3% |
| D_NOROC | 49.9% | -2.9% | 42.0% | 37.3% |
| D_FULL_IEF | 46.3% | 8.8% | 42.4% | 34.9% |
| D_FULL_QLD | 36.2% | 6.9% | 30.2% | 25.2% |
| TAT-NDXDIP-MACRO | 42.6% | 11.0% | 42.4% | 35.2% |
| DIP-ADOPTED_CASH | 41.3% | 6.9% | 43.7% | 35.3% |
| OCTA_K6_TQQQ | 31.0% | -1.1% | 17.0% | 11.6% |
| MACRO | 16.0% | 8.6% | 22.7% | 21.1% |
| TQQQ_BH | 51.9% | -47.5% | 40.0% | 28.2% |
| QQQ_BH | 28.0% | -6.4% | 18.0% | 15.5% |
| SMA_TQQQ_CASH | 28.2% | -8.5% | 22.9% | 18.4% |
| SMA_QLD_CASH | 24.9% | -2.0% | 17.5% | 14.7% |

The rule makes 45.4% in 1986-99, 5.0% in 2000-09 (TQQQ held lost 47.5% a year there) and 42.6% in 2010-26; the 2000-09 result is 7.6 points over TAT-NDX200 but 2.8 points below the base slice's 7.8%.

![The rules by era](assets/fig06-rules-by-era.png)

**It does not travel to the S&P in the post's own era, and wins on longer windows.** On the S&P (the signal on the ^GSPC into UPRO, cash while off):

| window | rule | CAGR after tax | max DD | Sharpe | CAGR before tax | switches/yr | $10k after tax | gap to BASE (pts) | P(beats) |
|---|---|---|---|---|---|---|---|---|---|
| P1 | BASE | 10.5% | -78% | 0.30 | 12.1% | 1.3 | 121,573 | — | — |
| P1 | S_FULL | 6.8% | -83% | 0.22 | 8.2% | 2.6 | 51,591 | -3.4 | 0.08 |
| P1 | S_SMA | 7.9% | -78% | 0.23 | 9.5% | 1.2 | 67,531 | -2.3 | 0.12 |
| P1 | S_FULL_SSO | 8.3% | -65% | 0.19 | 9.7% | 2.6 | 73,190 | -2.0 | 0.24 |
| P1 | MACRO | 10.9% | -78% | 0.31 | 12.6% | 1.4 | 132,532 | +0.3 | 0.69 |
| P1 | SPY_BH | 9.2% | -45% | 0.21 | 9.8% | 0.0 | 90,266 | -1.2 | 0.40 |
| P1 | UPRO_BH | 2.1% | -92% | 0.14 | 2.3% | 0.0 | 16,650 | -7.6 | 0.08 |
| P1 | SSO_BH | 6.2% | -77% | 0.13 | 6.8% | 0.0 | 45,445 | -3.9 | 0.19 |
| P1 | SMA_UPRO_CASH | 7.8% | -79% | 0.23 | 9.3% | 1.5 | 64,867 | -2.5 | 0.11 |
| P1 | SMA_SSO_CASH | 8.7% | -61% | 0.20 | 10.2% | 1.5 | 80,248 | -1.6 | 0.28 |
| M3 | BASE | 14.1% | -80% | 0.44 | 16.1% | 1.4 | 22,607,032 | — | — |
| M3 | S_FULL | 16.0% | -83% | 0.48 | 18.1% | 2.3 | 60,437,621 | +1.7 | 0.83 |
| M3 | S_SMA | 13.1% | -82% | 0.42 | 15.0% | 1.1 | 13,832,378 | -0.8 | 0.24 |
| M3 | S_FULL_SSO | 13.7% | -65% | 0.47 | 15.7% | 2.3 | 19,204,959 | -0.3 | 0.43 |
| M3 | MACRO | 15.7% | -79% | 0.48 | 17.9% | 1.5 | 51,916,650 | +1.4 | 1.00 |
| M3 | SPY_BH | 10.4% | -55% | 0.43 | 10.7% | 0.0 | 3,403,718 | -3.2 | 0.17 |
| M3 | UPRO_BH | 8.0% | -98% | 0.31 | 8.3% | 0.0 | 933,470 | -5.3 | 0.13 |
| M3 | SSO_BH | 10.4% | -89% | 0.34 | 10.8% | 0.0 | 3,422,501 | -3.2 | 0.17 |
| M3 | SMA_UPRO_CASH | 10.8% | -82% | 0.36 | 12.5% | 1.7 | 4,158,154 | -2.8 | 0.02 |
| M3 | SMA_SSO_CASH | 10.0% | -64% | 0.34 | 11.6% | 1.7 | 2,768,913 | -3.5 | 0.03 |
| SP_NA | BASE | 14.8% | -79% | 0.50 | 17.1% | 1.4 | 2,507,340 | — | — |
| SP_NA | S_FULL | 19.4% | -83% | 0.60 | 21.9% | 2.1 | 11,953,176 | +4.0 | 0.98 |
| SP_NA | S_SMA | 14.6% | -82% | 0.50 | 16.6% | 1.0 | 2,267,915 | -0.3 | 0.42 |
| SP_NA | S_FULL_SSO | 15.7% | -65% | 0.59 | 17.8% | 2.1 | 3,422,356 | +0.8 | 0.61 |
| SP_NA | MACRO | 16.8% | -78% | 0.55 | 19.3% | 1.5 | 4,931,009 | +1.7 | 1.00 |
| SP_NA | SPY_BH | 10.8% | -55% | 0.55 | 11.3% | 0.0 | 608,312 | -3.5 | 0.20 |
| SP_NA | UPRO_BH | 11.9% | -98% | 0.43 | 12.3% | 0.0 | 876,015 | -2.6 | 0.36 |
| SP_NA | SSO_BH | 12.9% | -89% | 0.46 | 13.4% | 0.0 | 1,265,307 | -1.7 | 0.35 |
| SP_NA | SMA_UPRO_CASH | 11.3% | -81% | 0.42 | 13.1% | 1.7 | 725,104 | -3.1 | 0.02 |
| SP_NA | SMA_SSO_CASH | 10.1% | -62% | 0.41 | 11.7% | 1.7 | 471,256 | -4.1 | 0.04 |

In 1963-87 the full rule makes 6.8% after tax against 10.5% for TAT-SMA200 (H5 holds), but in 1968-2026 it makes 16.0% against 14.1% and on the Nasdaq window 19.4% against 14.8% (P 0.98). The H5 bar was set on the era the post singles out; the windows that include the 1990s and 2010s reverse it.

### Robustness of ruler B

| window | rule | CAGR after tax | max DD | gap to TAT-NDX200 (pts) | P(beats) |
|---|---|---|---|---|---|
| base, to 2026-09 | D_FULL | 32.9% | -84% | +11.7 | 1.00 |
| base, to 2026-09 | TAT-NDXDIP-MACRO | 33.9% | -84% | +12.5 | 1.00 |
| base, to 2026-09 | DIP-ADOPTED_CASH | 32.7% | -84% | +11.5 | 1.00 |
| base, to 2026-09 | TAT-NDX200 | 19.0% | -85% | — | — |
| base, to 2026-09 | MACRO | 16.8% | -78% | -1.8 | 0.38 |
| base, to 2026-09 | TQQQ_BH | 12.6% | -100% | -5.4 | 0.33 |
| to the last session | D_FULL | 31.1% | -84% | +11.2 | 1.00 |
| to the last session | TAT-NDXDIP-MACRO | 33.0% | -84% | +12.9 | 1.00 |
| to the last session | DIP-ADOPTED_CASH | 31.8% | -84% | +11.9 | 1.00 |
| to the last session | TAT-NDX200 | 17.8% | -85% | — | — |
| to the last session | MACRO | 16.2% | -78% | -1.3 | 0.41 |
| to the last session | TQQQ_BH | 11.2% | -100% | -5.6 | 0.35 |
| from 2010-02-11 | D_FULL | 39.6% | -66% | +13.8 | 0.99 |
| from 2010-02-11 | TAT-NDXDIP-MACRO | 41.9% | -60% | +15.6 | 1.00 |
| from 2010-02-11 | DIP-ADOPTED_CASH | 43.1% | -56% | +16.6 | 1.00 |
| from 2010-02-11 | TAT-NDX200 | 22.7% | -63% | — | — |
| from 2010-02-11 | MACRO | 22.4% | -54% | -0.3 | 0.48 |
| from 2010-02-11 | TQQQ_BH | 37.2% | -82% | +11.8 | 0.94 |
| one session later | D_FULL | 30.8% | -79% | +12.0 | 1.00 |
| one session later | TAT-NDXDIP-MACRO | 33.9% | -76% | +14.7 | 1.00 |
| one session later | DIP-ADOPTED_CASH | 32.4% | -77% | +13.5 | 1.00 |
| one session later | TAT-NDX200 | 16.7% | -88% | — | — |
| one session later | MACRO | 15.8% | -78% | -0.7 | 0.45 |
| one session later | TQQQ_BH | 12.6% | -100% | -3.6 | 0.40 |
| same close (ceiling) | D_FULL | 35.9% | -78% | +15.3 | 1.00 |
| same close (ceiling) | TAT-NDXDIP-MACRO | 36.0% | -76% | +15.4 | 1.00 |
| same close (ceiling) | DIP-ADOPTED_CASH | 34.4% | -78% | +14.0 | 1.00 |
| same close (ceiling) | TAT-NDX200 | 17.9% | -91% | — | — |
| same close (ceiling) | MACRO | 18.1% | -57% | +0.2 | 0.52 |
| same close (ceiling) | TQQQ_BH | 12.6% | -100% | -4.5 | 0.36 |
| 2x cost | D_FULL | 32.4% | -84% | +11.6 | 1.00 |
| 2x cost | TAT-NDXDIP-MACRO | 33.1% | -84% | +12.2 | 1.00 |
| 2x cost | DIP-ADOPTED_CASH | 32.0% | -84% | +11.2 | 1.00 |
| 2x cost | TAT-NDX200 | 18.7% | -85% | — | — |
| 2x cost | MACRO | 16.6% | -78% | -1.7 | 0.38 |
| 2x cost | TQQQ_BH | 12.5% | -100% | -5.2 | 0.34 |
| 3x cost | D_FULL | 31.9% | -84% | +11.4 | 1.00 |
| 3x cost | TAT-NDXDIP-MACRO | 32.4% | -84% | +11.8 | 1.00 |
| 3x cost | DIP-ADOPTED_CASH | 31.4% | -84% | +11.0 | 0.99 |
| 3x cost | TAT-NDX200 | 18.4% | -85% | — | — |
| 3x cost | MACRO | 16.5% | -78% | -1.6 | 0.39 |
| 3x cost | TQQQ_BH | 12.5% | -100% | -4.9 | 0.35 |

One session later costs the full rule 2.1 points (30.8%), 2x and 3x costs 0.5 and 1.0, and the gap to TAT-NDX200 stays above +11 points in every row. From the real TQQQ's own history (2010-02) the full rule makes 39.6% with a -66% drawdown against TQQQ held's 37.2% with -82%.

## The neighbourhood of 243 cells

| universe | median | p10 | p90 | control | cells above control | cells above the SMA into cash | default rank | adopted rank | best | band 4 in the best 7 | centre |
|---|---|---|---|---|---|---:|---:|---:|---|---:|---|
| NDX | 30.4% | 27.3% | 34.7% | 21.7% | 243 of 243 | 243 | 9 | 18 | 4\|30\|50\|1\|50 (38.0%) | 7 | 4\|30\|50\|1\|50 |
| SPX | 19.2% | 17.0% | 22.0% | 17.1% | 216 of 243 | 243 | 31 | 96 | 3\|30\|60\|2\|25 (22.9%) | 0 | 3\|30\|60\|2\|25 |

All 243 cells on the Nasdaq beat TAT-NDX200 (H4 holds; the post: 243 of 243), with a median of 30.4% (the post: 31.2%). The default ranks 9th (the post: 8th) and the adopted setting 18th. The best seven are all 4% bands, as in the post. On the S&P only 216 of 243 cells beat the base and the default ranks 31st.

![The 243 cells](assets/fig02-grid-cells.png)

| rank | cell | CAGR | max DD | S&P rank |
|---:|---|---|---|---:|
| 1 | 4\|30\|50\|1\|50 | 38.0% | -84% | 169 |
| 2 | 4\|30\|50\|3\|50 | 37.8% | -84% | 128 |
| 3 | 4\|30\|50\|1\|100 | 37.5% | -84% | 153 |
| 4 | 4\|30\|50\|2\|50 | 37.0% | -84% | 143 |
| 5 | 4\|35\|50\|3\|100 | 36.8% | -84% | 201 |
| 6 | 4\|35\|50\|1\|50 | 36.6% | -84% | 209 |
| 7 | 4\|35\|50\|3\|50 | 36.6% | -84% | 190 |
| 8 | 4\|35\|60\|3\|100 | 36.5% | -84% | 176 |
| 9 | 3\|30\|50\|2\|50 | 36.5% | -84% | 31 |
| 10 | 3\|30\|50\|1\|50 | 36.1% | -84% | 74 |
| 11 | 4\|30\|40\|1\|100 | 36.0% | -84% | 98 |
| 12 | 4\|30\|40\|1\|50 | 36.0% | -84% | 115 |
| 13 | 4\|35\|60\|3\|50 | 35.8% | -84% | 160 |
| 14 | 4\|30\|50\|2\|100 | 35.7% | -84% | 196 |
| 15 | 3\|30\|50\|1\|100 | 35.6% | -84% | 72 |
| 16 | 4\|30\|60\|3\|50 | 35.6% | -84% | 92 |
| 17 | 4\|30\|40\|3\|50 | 35.6% | -84% | 85 |
| 18 | 4\|30\|40\|2\|50 | 35.5% | -84% | 96 |
| 19 | 3\|30\|50\|3\|50 | 35.5% | -84% | 30 |
| 20 | 4\|30\|50\|3\|100 | 35.3% | -84% | 122 |
| 21 | 3\|30\|50\|2\|100 | 35.3% | -84% | 53 |
| 22 | 4\|35\|60\|1\|50 | 35.2% | -84% | 199 |
| 23 | 3\|30\|40\|2\|50 | 34.9% | -84% | 28 |
| 24 | 3\|35\|50\|1\|50 | 34.8% | -84% | 184 |
| 25 | 4\|35\|40\|1\|50 | 34.7% | -84% | 150 |

The plateau is a Nasdaq one: the seven best cells rank between 128th and 209th of 243 on the S&P.

## The selection and its honest n

The three criteria on the 20 best cells:

| rank | cell | P(DIP above SMA_X3), b63 20y | median ratio 1885-1967 | mean rank |
|---:|---|---|---|---|
| 1 | 4\|30\|50\|1\|50 | 0.74 | 0.416 | 9.7 |
| 2 | 4\|30\|50\|3\|50 | 0.75 | 0.547 | 9.5 |
| 3 | 4\|30\|50\|1\|100 | 0.76 | 0.450 | 7.5 |
| 4 | 4\|30\|50\|2\|50 | 0.75 | 0.470 | 8.3 |
| 5 | 4\|35\|50\|3\|100 | 0.72 | 0.361 | 13.0 |
| 6 | 4\|35\|50\|1\|50 | 0.71 | 0.492 | 15.5 |
| 7 | 4\|35\|50\|3\|50 | 0.72 | 0.618 | 12.0 |
| 8 | 4\|35\|60\|3\|100 | 0.52 | 0.269 | 17.2 |
| 9 | 3\|30\|50\|2\|50 | 0.75 | 0.367 | 9.7 |
| 10 | 3\|30\|50\|1\|50 | 0.74 | 0.332 | 10.7 |
| 11 | 4\|30\|40\|1\|100 | 0.72 | 0.633 | 7.8 |
| 12 | 4\|30\|40\|1\|50 | 0.70 | 0.607 | 9.3 |
| 13 | 4\|35\|60\|3\|50 | 0.52 | 0.530 | 15.3 |
| 14 | 4\|30\|50\|2\|100 | 0.76 | 0.472 | 8.5 |
| 15 | 3\|30\|50\|1\|100 | 0.76 | 0.355 | 9.8 |
| 16 | 4\|30\|60\|3\|50 | 0.57 | 0.479 | 14.7 |
| 17 | 4\|30\|40\|3\|50 | 0.73 | 0.603 | 9.5 |
| 18 | 4\|30\|40\|2\|50 | 0.74 | 0.654 | 5.5 |
| 19 | 3\|30\|50\|3\|50 | 0.75 | 0.378 | 8.0 |
| 20 | 4\|30\|50\|3\|100 | 0.76 | 0.447 | 8.5 |

| criterion | pick | grid rank | band 4 |
|---|---|---:|---|
| holdout | 4\|30\|40\|2\|50 | 18 | yes |
| robust | 4\|30\|40\|2\|50 | 18 | yes |
| centre | 4\|30\|50\|1\|50 | 1 | yes |
| (fixed) adopted | 4\|30\|40\|2\|50 | 18 | yes |
| (fixed) default | 3\|30\|50\|2\|50 | 9 | no |

Best filter probability 0.764; cells past the 0.90 filter: 0; fallback used: yes.

No cell of the 20 passes the 0.90 filter (the best is 0.764; the post: 0.771), so the holdout criterion falls back to the highest median ratio and picks `4|30|40|2|50`, the adopted setting, with a median ratio of 0.65 to SMA_X3 over the 732 S&P windows that end by 1967 (a ratio below 1: on the S&P before 1968 every candidate cell loses to the plain SMA). The robust criterion picks the same cell (mean rank 5.5, the best of 20), and the centre of the plateau is `4|30|50|1|50`. All three picks have a 4% band (H6 holds). The procedure the post wrote before running picks what the post then adopted: this is a result of the procedure, not an independent confirmation, because the adopted setting was also the author's bet and 16 of the 20 cells have a 4% band.

## Monte Carlo: the adopted rule against MACRO and QQQ

### The Nasdaq, central scenario, 20 years

| strategy | CAGR p10 | CAGR median | CAGR p90 | P(below capital) | median max DD | P(above QQQ/SPY) | P(above MACRO) | P(above SMA_X3) |
|---|---|---|---|---|---|---|---|---|
| X1_BH | 6.2% | 14.0% | 21.9% | 0.01 | -54% | 0.00 | 0.54 | 0.50 |
| X2_BH | 0.3% | 16.5% | 33.9% | 0.09 | -85% | 0.63 | 0.64 | 0.61 |
| X3_BH | -11.5% | 13.1% | 40.4% | 0.25 | -97% | 0.47 | 0.51 | 0.50 |
| SMA_X2 | 2.6% | 13.7% | 26.9% | 0.05 | -70% | 0.50 | 0.54 | 0.51 |
| SMA_X3 | -2.8% | 13.6% | 33.7% | 0.15 | -87% | 0.50 | 0.53 | 0.00 |
| SMA_X3_CASH | -4.1% | 12.3% | 32.3% | 0.18 | -88% | 0.45 | 0.47 | 0.07 |
| TAT-SMA200 | -0.3% | 11.1% | 24.2% | 0.10 | -75% | 0.37 | 0.09 | 0.39 |
| MACRO | 1.6% | 12.8% | 25.7% | 0.07 | -73% | 0.46 | 0.00 | 0.47 |
| DIP-ADOPTED_CASH | 1.9% | 19.5% | 39.7% | 0.08 | -85% | 0.71 | 0.73 | 0.74 |
| DIP-MACRO-ADOPTED | 3.2% | 20.9% | 41.1% | 0.06 | -84% | 0.76 | 0.78 | 0.79 |
| DIP-4\|30\|50\|1\|50_CASH | 0.6% | 19.0% | 40.7% | 0.09 | -87% | 0.68 | 0.70 | 0.74 |
| DIP-MACRO-4\|30\|50\|1\|50 | 2.6% | 21.1% | 42.6% | 0.07 | -86% | 0.75 | 0.77 | 0.82 |
| DIP-DEFAULT_CASH | 0.7% | 19.4% | 41.1% | 0.09 | -87% | 0.69 | 0.71 | 0.75 |
| DIP-MACRO-DEFAULT | 2.4% | 21.2% | 42.8% | 0.07 | -86% | 0.75 | 0.77 | 0.82 |
| TAT-NDXDIP-MACRO | 4.6% | 22.2% | 42.5% | 0.05 | -84% | 0.80 | 0.82 | 0.83 |
| OCTA_K6_TQQQ | -2.8% | 10.4% | 25.9% | 0.16 | -83% | 0.36 | 0.40 | 0.36 |

![Monte Carlo CAGR](assets/fig03-mc-cagr.png)

(The 0.00 of a row against itself is the comparison of the strategy with itself, not a result.) With the QQQ exit the adopted rule ends above MACRO in 0.78 of the paths at 20 years, with a median CAGR of 20.9% against MACRO's 12.8% and QQQ's 14.0%; the version with cash instead of the QQQ exit makes 19.5% and ends above MACRO in 0.73; TAT-NDXDIP-MACRO (the adopted rule, QQQ exit, IEF) makes 22.2%, ends above QQQ in 0.80 of the paths and below the capital in 0.05. The post's numbers for the same cells are 21.0%, 0.79, 19.7%, 0.74 (cash), within 0.02 on these four cells.

### The scenarios and the S&P

| sample | scenario | strategy | CAGR median | P(above QQQ/SPY) | P(above MACRO) | P(below capital) | median ratio to 1x |
|---|---|---|---|---|---|---|---|
| NDX | b63 | DIP-MACRO-ADOPTED | 20.9% | 0.76 | 0.78 | 0.06 | 3.25 |
| NDX | b63 | DIP-ADOPTED_CASH | 19.5% | 0.71 | 0.73 | 0.08 | 2.63 |
| NDX | b63 | TAT-NDXDIP-MACRO | 22.2% | 0.80 | 0.82 | 0.05 | 4.06 |
| NDX | b63 | MACRO | 12.8% | 0.46 | 0.00 | 0.07 | 0.86 |
| NDX | b63 | SMA_X3 | 13.6% | 0.50 | 0.53 | 0.15 | 0.98 |
| NDX | b21 | DIP-MACRO-ADOPTED | 16.8% | 0.61 | 0.71 | 0.11 | 1.65 |
| NDX | b21 | DIP-ADOPTED_CASH | 15.3% | 0.55 | 0.65 | 0.14 | 1.28 |
| NDX | b21 | TAT-NDXDIP-MACRO | 17.9% | 0.65 | 0.75 | 0.10 | 2.03 |
| NDX | b21 | MACRO | 11.1% | 0.35 | 0.00 | 0.12 | 0.62 |
| NDX | b21 | SMA_X3 | 10.1% | 0.37 | 0.47 | 0.23 | 0.53 |
| NDX | b252 | DIP-MACRO-ADOPTED | 26.7% | 0.92 | 0.91 | 0.01 | 8.22 |
| NDX | b252 | DIP-ADOPTED_CASH | 26.3% | 0.91 | 0.89 | 0.01 | 7.76 |
| NDX | b252 | TAT-NDXDIP-MACRO | 28.0% | 0.94 | 0.93 | 0.01 | 10.19 |
| NDX | b252 | MACRO | 15.6% | 0.60 | 0.00 | 0.02 | 1.36 |
| NDX | b252 | SMA_X3 | 16.4% | 0.63 | 0.53 | 0.07 | 1.65 |
| NDX | b756 | DIP-MACRO-ADOPTED | 30.1% | 0.98 | 0.97 | 0.00 | 14.08 |
| NDX | b756 | DIP-ADOPTED_CASH | 30.2% | 0.97 | 0.96 | 0.00 | 14.56 |
| NDX | b756 | TAT-NDXDIP-MACRO | 31.5% | 0.98 | 0.98 | 0.00 | 17.34 |
| NDX | b756 | MACRO | 16.9% | 0.69 | 0.00 | 0.01 | 1.70 |
| NDX | b756 | SMA_X3 | 17.4% | 0.68 | 0.53 | 0.04 | 1.95 |
| NDX | cut | DIP-MACRO-ADOPTED | 8.6% | 0.49 | 0.31 | 0.23 | 0.94 |
| NDX | cut | DIP-ADOPTED_CASH | 7.6% | 0.44 | 0.28 | 0.26 | 0.78 |
| NDX | cut | TAT-NDXDIP-MACRO | 9.9% | 0.54 | 0.37 | 0.20 | 1.20 |
| NDX | cut | MACRO | 12.8% | 0.72 | 0.00 | 0.07 | 2.04 |
| NDX | cut | SMA_X3 | 3.8% | 0.29 | 0.15 | 0.37 | 0.39 |
| NDX | fin | DIP-MACRO-ADOPTED | 19.1% | 0.70 | 0.78 | 0.08 | 2.43 |
| NDX | fin | DIP-ADOPTED_CASH | 17.8% | 0.65 | 0.73 | 0.09 | 1.95 |
| NDX | fin | TAT-NDXDIP-MACRO | 20.4% | 0.75 | 0.82 | 0.06 | 3.03 |
| NDX | fin | MACRO | 11.3% | 0.37 | 0.00 | 0.09 | 0.65 |
| NDX | fin | SMA_X3 | 12.1% | 0.44 | 0.53 | 0.17 | 0.75 |
| NDX | ief-flat | DIP-MACRO-ADOPTED | 20.9% | 0.76 | 0.79 | 0.06 | 3.25 |
| NDX | ief-flat | DIP-ADOPTED_CASH | 19.5% | 0.71 | 0.74 | 0.08 | 2.63 |
| NDX | ief-flat | TAT-NDXDIP-MACRO | 21.8% | 0.79 | 0.82 | 0.05 | 3.81 |
| NDX | ief-flat | MACRO | 12.5% | 0.44 | 0.00 | 0.08 | 0.82 |
| NDX | ief-flat | SMA_X3 | 12.9% | 0.47 | 0.51 | 0.16 | 0.86 |
| SPX | b63 | DIP-MACRO-ADOPTED | 8.2% | 0.46 | 0.38 | 0.21 | 0.87 |
| SPX | b63 | DIP-ADOPTED_CASH | 7.6% | 0.43 | 0.35 | 0.22 | 0.80 |
| SPX | b63 | TAT-NDXDIP-MACRO | 8.5% | 0.47 | 0.40 | 0.20 | 0.91 |
| SPX | b63 | MACRO | 9.8% | 0.56 | 0.00 | 0.14 | 1.20 |
| SPX | b63 | SMA_X3 | 9.1% | 0.52 | 0.20 | 0.16 | 1.05 |
| SPX | b21 | DIP-MACRO-ADOPTED | 6.4% | 0.37 | 0.42 | 0.26 | 0.64 |
| SPX | b21 | DIP-ADOPTED_CASH | 6.0% | 0.35 | 0.40 | 0.28 | 0.60 |
| SPX | b21 | TAT-NDXDIP-MACRO | 6.6% | 0.38 | 0.44 | 0.25 | 0.67 |
| SPX | b21 | MACRO | 7.3% | 0.42 | 0.00 | 0.21 | 0.77 |
| SPX | b21 | SMA_X3 | 6.7% | 0.39 | 0.26 | 0.23 | 0.69 |
| SPX | b252 | DIP-MACRO-ADOPTED | 11.4% | 0.64 | 0.34 | 0.12 | 1.63 |
| SPX | b252 | DIP-ADOPTED_CASH | 11.0% | 0.61 | 0.31 | 0.13 | 1.50 |
| SPX | b252 | TAT-NDXDIP-MACRO | 11.8% | 0.66 | 0.37 | 0.11 | 1.73 |
| SPX | b252 | MACRO | 13.2% | 0.76 | 0.00 | 0.06 | 2.22 |
| SPX | b252 | SMA_X3 | 12.5% | 0.72 | 0.17 | 0.07 | 1.95 |
| SPX | b756 | DIP-MACRO-ADOPTED | 13.0% | 0.74 | 0.34 | 0.06 | 2.12 |
| SPX | b756 | DIP-ADOPTED_CASH | 12.5% | 0.71 | 0.29 | 0.07 | 1.96 |
| SPX | b756 | TAT-NDXDIP-MACRO | 13.4% | 0.76 | 0.38 | 0.06 | 2.28 |
| SPX | b756 | MACRO | 14.6% | 0.85 | 0.00 | 0.03 | 2.87 |
| SPX | b756 | SMA_X3 | 13.8% | 0.81 | 0.13 | 0.03 | 2.50 |
| SPX | cut | DIP-MACRO-ADOPTED | 3.2% | 0.31 | 0.32 | 0.36 | 0.51 |
| SPX | cut | DIP-ADOPTED_CASH | 2.8% | 0.29 | 0.30 | 0.38 | 0.47 |
| SPX | cut | TAT-NDXDIP-MACRO | 3.5% | 0.32 | 0.34 | 0.35 | 0.54 |
| SPX | cut | MACRO | 5.7% | 0.43 | 0.00 | 0.25 | 0.82 |
| SPX | cut | SMA_X3 | 5.1% | 0.40 | 0.26 | 0.27 | 0.73 |
| SPX | fin | DIP-MACRO-ADOPTED | 6.5% | 0.37 | 0.37 | 0.25 | 0.64 |
| SPX | fin | DIP-ADOPTED_CASH | 6.0% | 0.35 | 0.34 | 0.27 | 0.59 |
| SPX | fin | TAT-NDXDIP-MACRO | 6.9% | 0.39 | 0.39 | 0.24 | 0.67 |
| SPX | fin | MACRO | 8.4% | 0.48 | 0.00 | 0.17 | 0.92 |
| SPX | fin | SMA_X3 | 7.7% | 0.43 | 0.20 | 0.19 | 0.81 |

The Nasdaq result is the premium: with the index premium removed (`cut`) the adopted rule ends above MACRO in 0.31 of the paths and above QQQ in 0.49, with a median CAGR of 9.9% for TAT-NDXDIP-MACRO (H7 holds: 0.78 and 0.31 against the bars of 0.70 and 0.40; the post: 0.79 and 0.31). The QQQ exit adds 1.3 points of median CAGR in b63 and between 0.5 and 1.5 points in four other scenarios, and loses 0.09 points in the 756-session blocks (30.1% against 30.2%): H9 does not hold on that one scenario.

![P(above MACRO) by scenario](assets/fig04-p-above-macro.png)

On the S&P sample (from 1885) the adopted rule ends above MACRO in 0.38 of the b63 paths and in 0.25 of the 1,436 historical 20-year windows (H8 holds; the post: 0.38 and 0.24), with a median CAGR of 8.2% against MACRO's 9.8%:

| strategy | CAGR p10 | CAGR median | CAGR p90 | P(below capital) | median max DD | P(above QQQ/SPY) | P(above MACRO) | P(above SMA_X3) |
|---|---|---|---|---|---|---|---|---|
| X1_BH | 3.9% | 9.0% | 14.6% | 0.01 | -43% | 0.00 | 0.44 | 0.48 |
| X2_BH | -0.7% | 9.7% | 21.6% | 0.12 | -75% | 0.57 | 0.49 | 0.54 |
| X3_BH | -7.8% | 8.5% | 26.9% | 0.25 | -91% | 0.47 | 0.45 | 0.49 |
| SMA_X2 | 1.0% | 8.7% | 17.5% | 0.07 | -58% | 0.48 | 0.35 | 0.45 |
| SMA_X3 | -2.3% | 9.1% | 22.6% | 0.16 | -77% | 0.52 | 0.20 | 0.00 |
| SMA_X3_CASH | -2.7% | 8.6% | 22.1% | 0.17 | -78% | 0.49 | 0.12 | 0.22 |
| TAT-SMA200 | -2.3% | 9.1% | 22.6% | 0.16 | -77% | 0.52 | 0.20 | 0.00 |
| MACRO | -1.6% | 9.8% | 23.3% | 0.14 | -76% | 0.56 | 0.00 | 0.80 |
| DIP-ADOPTED_CASH | -5.1% | 7.6% | 22.5% | 0.22 | -83% | 0.43 | 0.35 | 0.41 |
| DIP-MACRO-ADOPTED | -4.6% | 8.2% | 22.9% | 0.21 | -82% | 0.46 | 0.38 | 0.44 |
| DIP-4\|30\|50\|1\|50_CASH | -5.5% | 7.2% | 22.0% | 0.24 | -83% | 0.42 | 0.31 | 0.37 |
| DIP-MACRO-4\|30\|50\|1\|50 | -4.8% | 7.8% | 22.6% | 0.22 | -83% | 0.44 | 0.35 | 0.41 |
| DIP-DEFAULT_CASH | -5.7% | 7.2% | 22.2% | 0.24 | -84% | 0.41 | 0.31 | 0.37 |
| DIP-MACRO-DEFAULT | -5.0% | 7.7% | 22.6% | 0.22 | -84% | 0.43 | 0.35 | 0.41 |
| TAT-NDXDIP-MACRO | -4.3% | 8.5% | 23.2% | 0.20 | -82% | 0.47 | 0.40 | 0.46 |

### Horizons and the IEF check

| years | strategy | CAGR median | P(above QQQ) | P(below capital) | median max DD |
|---|---|---|---|---|---|
| 10 | DIP-MACRO-ADOPTED | 20.6% | 0.70 | 0.14 | -77% |
| 10 | TAT-NDXDIP-MACRO | 22.1% | 0.73 | 0.12 | -76% |
| 10 | MACRO | 12.8% | 0.49 | 0.15 | -62% |
| 10 | X1_BH | 13.7% | 0.00 | 0.05 | -46% |
| 20 | DIP-MACRO-ADOPTED | 20.9% | 0.76 | 0.06 | -84% |
| 20 | TAT-NDXDIP-MACRO | 22.2% | 0.80 | 0.05 | -84% |
| 20 | MACRO | 12.8% | 0.46 | 0.07 | -73% |
| 20 | X1_BH | 14.0% | 0.00 | 0.01 | -54% |
| 30 | DIP-MACRO-ADOPTED | 20.7% | 0.79 | 0.03 | -88% |
| 30 | TAT-NDXDIP-MACRO | 22.0% | 0.84 | 0.02 | -87% |
| 30 | MACRO | 13.0% | 0.43 | 0.03 | -78% |
| 30 | X1_BH | 14.2% | 0.00 | 0.00 | -59% |

The odds improve with the horizon (0.73 at 10 years, 0.80 at 20, 0.84 at 30 for TAT-NDXDIP-MACRO above QQQ), unlike the held 3x fund of study trend-sleeve/006. With the IEF leg's mean daily return set to cash's (`ief-flat`) the probability above QQQ moves from 0.797 to 0.785: the IEF edge is not duration luck. IEF is no worse than cash in b63, b21, b252 and `cut` (+0.04, +0.04, +0.02, +0.06 in P above QQQ; H11 holds). The Octa K6 rule into TQQQ ends above QQQ in 0.36 of the b63 paths and makes 10.4%: it does not come close to the adopted rule's 0.80.

## History: the windows and the telltale

| sample | years | windows | strategy | median CAGR | share above 1x | share above MACRO | share below capital |
|---|---|---:|---|---|---|---|---|
| NDX | 1 | 465 | DIP-MACRO-ADOPTED | 31.5% | 0.71 | 0.69 | 0.25 |
| NDX | 1 | 465 | TAT-NDXDIP-MACRO | 32.8% | 0.72 | 0.71 | 0.25 |
| NDX | 1 | 465 | MACRO | 16.2% | 0.60 | 0.00 | 0.29 |
| NDX | 1 | 465 | SMA_X3 | 10.6% | 0.56 | 0.48 | 0.40 |
| NDX | 3 | 441 | DIP-MACRO-ADOPTED | 34.7% | 0.85 | 0.85 | 0.11 |
| NDX | 3 | 441 | TAT-NDXDIP-MACRO | 36.0% | 0.85 | 0.87 | 0.10 |
| NDX | 3 | 441 | MACRO | 16.5% | 0.69 | 0.00 | 0.13 |
| NDX | 3 | 441 | SMA_X3 | 17.2% | 0.63 | 0.44 | 0.19 |
| NDX | 5 | 417 | DIP-MACRO-ADOPTED | 34.0% | 0.91 | 0.87 | 0.04 |
| NDX | 5 | 417 | TAT-NDXDIP-MACRO | 35.6% | 0.92 | 0.90 | 0.04 |
| NDX | 5 | 417 | MACRO | 17.0% | 0.74 | 0.00 | 0.05 |
| NDX | 5 | 417 | SMA_X3 | 19.3% | 0.68 | 0.44 | 0.13 |
| NDX | 10 | 357 | DIP-MACRO-ADOPTED | 39.1% | 1.00 | 0.98 | 0.00 |
| NDX | 10 | 357 | TAT-NDXDIP-MACRO | 39.7% | 1.00 | 1.00 | 0.00 |
| NDX | 10 | 357 | MACRO | 19.9% | 0.89 | 0.00 | 0.00 |
| NDX | 10 | 357 | SMA_X3 | 22.7% | 0.83 | 0.57 | 0.01 |
| NDX | 15 | 297 | DIP-MACRO-ADOPTED | 33.6% | 1.00 | 1.00 | 0.00 |
| NDX | 15 | 297 | TAT-NDXDIP-MACRO | 35.6% | 1.00 | 1.00 | 0.00 |
| NDX | 15 | 297 | MACRO | 18.4% | 0.97 | 0.00 | 0.00 |
| NDX | 15 | 297 | SMA_X3 | 20.0% | 0.94 | 0.65 | 0.00 |
| NDX | 20 | 237 | DIP-MACRO-ADOPTED | 32.2% | 1.00 | 1.00 | 0.00 |
| NDX | 20 | 237 | TAT-NDXDIP-MACRO | 33.8% | 1.00 | 1.00 | 0.00 |
| NDX | 20 | 237 | MACRO | 18.1% | 0.97 | 0.00 | 0.00 |
| NDX | 20 | 237 | SMA_X3 | 18.1% | 1.00 | 0.65 | 0.00 |
| NDX | 30 | 117 | DIP-MACRO-ADOPTED | 36.3% | 1.00 | 1.00 | 0.00 |
| NDX | 30 | 117 | TAT-NDXDIP-MACRO | 38.0% | 1.00 | 1.00 | 0.00 |
| NDX | 30 | 117 | MACRO | 19.7% | 1.00 | 0.00 | 0.00 |
| NDX | 30 | 117 | SMA_X3 | 22.1% | 1.00 | 0.74 | 0.00 |
| SPX | 1 | 1664 | DIP-MACRO-ADOPTED | 14.3% | 0.59 | 0.37 | 0.36 |
| SPX | 1 | 1664 | TAT-NDXDIP-MACRO | 15.2% | 0.59 | 0.38 | 0.36 |
| SPX | 1 | 1664 | MACRO | 11.0% | 0.59 | 0.00 | 0.37 |
| SPX | 1 | 1664 | SMA_X3 | 10.0% | 0.59 | 0.06 | 0.39 |
| SPX | 3 | 1640 | DIP-MACRO-ADOPTED | 12.5% | 0.63 | 0.45 | 0.28 |
| SPX | 3 | 1640 | TAT-NDXDIP-MACRO | 13.1% | 0.63 | 0.49 | 0.27 |
| SPX | 3 | 1640 | MACRO | 14.0% | 0.70 | 0.00 | 0.21 |
| SPX | 3 | 1640 | SMA_X3 | 13.2% | 0.67 | 0.11 | 0.22 |
| SPX | 5 | 1616 | DIP-MACRO-ADOPTED | 12.4% | 0.63 | 0.43 | 0.20 |
| SPX | 5 | 1616 | TAT-NDXDIP-MACRO | 12.9% | 0.65 | 0.47 | 0.19 |
| SPX | 5 | 1616 | MACRO | 14.3% | 0.75 | 0.00 | 0.15 |
| SPX | 5 | 1616 | SMA_X3 | 13.5% | 0.72 | 0.09 | 0.16 |
| SPX | 10 | 1556 | DIP-MACRO-ADOPTED | 12.7% | 0.63 | 0.35 | 0.10 |
| SPX | 10 | 1556 | TAT-NDXDIP-MACRO | 13.6% | 0.64 | 0.37 | 0.10 |
| SPX | 10 | 1556 | MACRO | 14.7% | 0.81 | 0.00 | 0.03 |
| SPX | 10 | 1556 | SMA_X3 | 14.0% | 0.79 | 0.06 | 0.04 |
| SPX | 15 | 1496 | DIP-MACRO-ADOPTED | 14.0% | 0.71 | 0.30 | 0.01 |
| SPX | 15 | 1496 | TAT-NDXDIP-MACRO | 14.3% | 0.73 | 0.32 | 0.01 |
| SPX | 15 | 1496 | MACRO | 15.4% | 0.92 | 0.00 | 0.00 |
| SPX | 15 | 1496 | SMA_X3 | 14.1% | 0.89 | 0.04 | 0.00 |
| SPX | 20 | 1436 | DIP-MACRO-ADOPTED | 13.8% | 0.81 | 0.25 | 0.00 |
| SPX | 20 | 1436 | TAT-NDXDIP-MACRO | 14.2% | 0.82 | 0.28 | 0.00 |
| SPX | 20 | 1436 | MACRO | 15.1% | 0.95 | 0.00 | 0.00 |
| SPX | 20 | 1436 | SMA_X3 | 14.5% | 0.91 | 0.02 | 0.00 |
| SPX | 30 | 1316 | DIP-MACRO-ADOPTED | 14.5% | 0.88 | 0.19 | 0.00 |
| SPX | 30 | 1316 | TAT-NDXDIP-MACRO | 15.0% | 0.89 | 0.28 | 0.00 |
| SPX | 30 | 1316 | MACRO | 15.8% | 0.99 | 0.00 | 0.00 |
| SPX | 30 | 1316 | SMA_X3 | 15.1% | 0.95 | 0.00 | 0.00 |

![Share of windows above MACRO and the 1x fund](assets/fig05-history-windows.png)

On the Nasdaq, DIP-MACRO-ADOPTED ends above MACRO in 0.98 of the 10-year windows and in every window of 15 years or more (the post: 0.98 at 10 years and 1.00 at 20 and 30); on the S&P the share is between 0.19 and 0.45 at every horizon (0.37 at one year, 0.45 at three, 0.19 at 30).

The telltale of `oq_tools.core.relative` on the continuous curves (before tax, 5 bps), against QQQ on the Nasdaq (from 1986-01-03) and against SPYSIM on the S&P (from 1885-03-20): the share of windows in which the curve ends above the benchmark, by horizon.

| sample | strategy | final ratio to 1x | 1y | 3y | 5y | 10y | 15y | 20y | 30y |
|---|---|---|---|---|---|---|---|---|---|
| NDX | X3_BH | 0.40 | 0.63 | 0.62 | 0.62 | 0.58 | 0.39 | 0.27 | 0.00 |
| NDX | SPY_BH | 0.31 | 0.33 | 0.22 | 0.16 | 0.10 | 0.08 | 0.04 | 0.00 |
| NDX | SMA_X3 | 7.41 | 0.55 | 0.65 | 0.72 | 0.86 | 0.98 | 1.00 | 1.00 |
| NDX | SMA_X3_CASH | 4.31 | 0.54 | 0.62 | 0.65 | 0.81 | 0.91 | 0.97 | 0.99 |
| NDX | MACRO | 4.33 | 0.59 | 0.72 | 0.78 | 0.91 | 0.97 | 0.99 | 1.00 |
| NDX | DIP-ADOPTED_CASH | 940.52 | 0.73 | 0.86 | 0.91 | 1.00 | 1.00 | 1.00 | 1.00 |
| NDX | DIP-MACRO-ADOPTED | 852.14 | 0.72 | 0.86 | 0.92 | 1.00 | 1.00 | 1.00 | 1.00 |
| NDX | TAT-NDXDIP-MACRO | 1,365.94 | 0.72 | 0.86 | 0.93 | 1.00 | 1.00 | 1.00 | 1.00 |
| NDX | OCTA_K6_TQQQ | 4.27 | 0.53 | 0.49 | 0.49 | 0.66 | 0.78 | 0.83 | 1.00 |
| SPX | X3_BH | 0.16 | 0.57 | 0.53 | 0.51 | 0.45 | 0.43 | 0.33 | 0.32 |
| SPX | SMA_X3 | 10,634.21 | 0.59 | 0.69 | 0.74 | 0.84 | 0.92 | 0.94 | 0.99 |
| SPX | SMA_X3_CASH | 5,266.70 | 0.59 | 0.69 | 0.72 | 0.81 | 0.90 | 0.89 | 0.93 |
| SPX | MACRO | 30,309.67 | 0.60 | 0.72 | 0.77 | 0.86 | 0.95 | 0.97 | 1.00 |
| SPX | DIP-ADOPTED_CASH | 1,810.15 | 0.60 | 0.62 | 0.64 | 0.66 | 0.75 | 0.83 | 0.89 |
| SPX | DIP-MACRO-ADOPTED | 3,378.61 | 0.60 | 0.65 | 0.66 | 0.67 | 0.76 | 0.85 | 0.90 |
| SPX | TAT-NDXDIP-MACRO | 6,049.66 | 0.61 | 0.65 | 0.68 | 0.68 | 0.78 | 0.88 | 0.92 |

TAT-NDXDIP-MACRO ends above QQQ in 1.00 of the telltale's windows at 10, 15, 20 and 30 years (the share H10 reads at 20 years, on the continuous curves before tax; the windows overlap, about two independent 20-year periods since 1986; H10 holds; P above QQQ in b63 is 0.80, in the 0.60 to 0.90 band) and its final ratio to QQQ is 1,366 over 1986-2026. The legacy's 0.69 was a run that filled at the open with a one-session delay and counted the real account; this run does neither.

![Relative wealth](assets/fig01-relative-qqq.png)

By S&P era (before tax, a continuous curve from 1885):

| strategy | 1886-1927 | 1928-62 | 1963-87 | 1988-2009 | 2010-26 |
|---|---|---|---|---|---|
| X3_BH | 7.5% | 6.5% | 2.3% | 4.0% | 27.8% |
| SMA_X3 | 14.1% | 21.6% | 12.2% | 16.3% | 22.2% |
| SMA_X3_CASH | 14.1% | 21.6% | 11.3% | 14.5% | 21.2% |
| MACRO | 14.1% | 22.3% | 12.7% | 18.5% | 24.6% |
| DIP-ADOPTED_CASH | 12.5% | 16.7% | 7.3% | 20.2% | 27.0% |
| DIP-MACRO-ADOPTED | 12.5% | 17.5% | 7.8% | 20.6% | 28.5% |
| TAT-NDXDIP-MACRO | 12.5% | 17.5% | 8.6% | 22.6% | 28.8% |
| SPYSIM held | 7.8% | 9.2% | 9.8% | 9.5% | 13.9% |

On the S&P the adopted rule is behind the plain SMA and MACRO before 1988 (7.8% against 12.2% and 12.7% in 1963-87) and ahead from 1988 (20.6% against 16.3% and 18.5%): the same era split as on the Nasdaq.

## Persistence

Study trend-sleeve/006's persistence criterion (at 20 years P(above QQQ) of at least 0.90 in b63 and 0.75 in `cut`, P(below the capital) of at most 0.05 in b63, a median ratio above 1 in all six scenarios) on every version of the second stage:

| version | checks passed | P(above QQQ) b63 | P(above QQQ) cut | P(below capital) b63 | min median ratio |
|---|---|---|---|---|---|
| DIP-ADOPTED_CASH | 0 of 4 | 0.71 | 0.44 | 0.08 | 0.78 |
| DIP-MACRO-ADOPTED | 0 of 4 | 0.76 | 0.49 | 0.06 | 0.94 |
| DIP-4\|30\|50\|1\|50_CASH | 0 of 4 | 0.68 | 0.41 | 0.09 | 0.67 |
| DIP-MACRO-4\|30\|50\|1\|50 | 0 of 4 | 0.75 | 0.48 | 0.07 | 0.90 |
| DIP-DEFAULT_CASH | 0 of 4 | 0.69 | 0.42 | 0.09 | 0.70 |
| DIP-MACRO-DEFAULT | 0 of 4 | 0.75 | 0.48 | 0.07 | 0.90 |
| TAT-NDXDIP-MACRO | 2 of 4 | 0.80 | 0.54 | 0.05 | 1.20 |

No version passes (H12 holds). TAT-NDXDIP-MACRO is the closest: it passes the check on the capital (0.0498 below it in b63, the bar is 0.05) and the one on the median ratio (above 1 in all six scenarios, 1.20 in `cut`) and misses the two on P above QQQ (0.80 in b63 and 0.54 in `cut`, against 0.90 and 0.75). The cash versions fail the ratio check too: the smallest median ratio to QQQ of DIP-ADOPTED_CASH over the six scenarios is 0.78.

## 2026 and the decision

### The diagnosis of 2026

Window 2026-06-02 to 2026-11-24.

| item | value |
|---|---:|
| FULL, real TQQQ, next open | -42.9%; max DD -53.6% |
| SMA alone | -38.5%; max DD -41.9% |
| TQQQ held | -46.1% |
| MACRO (ruler S, before tax) | -19.4% |
| sessions the trend held (return) | -41.1% |
| sessions a dip-buy held (return) | -23.5% |
| sessions in the shield | 2 |

Since 2026-06-02 the full rule on the real TQQQ lost 42.9% with a -53.6% drawdown, against 46.1% for TQQQ held and 38.5% for the SMA alone (drawdown -41.9%): neither the dip-buy nor the shield helped in this stretch. The post's numbers are the same to the decimal (-42.9%, -53.6%, -38.5%, -46.1%); the trend leg lost 41.1% and the dip-buys 23.5%, and the shield was on for 2 sessions. MACRO lost 19.4% (the post: 20.9%) before tax on ruler S. The rule's 2026 loss came from the trend and the dips, not from the shield missing a crash.

### The slice in study portfolio/000's final portfolio

| window | slice rule | CAGR after tax | max DD | Sharpe | $10k | gap to base (pts) | P(beats base) | max DD vs base (pts) |
|---|---|---|---|---|---|---|---|---|
| MAIN 2000 to the end | BASE | 13.2% | -40% | 0.64 | 280,513 | — | — | — |
| MAIN 2000 to the end | MACRO | 13.5% | -40% | 0.65 | 300,268 | +0.25 | 0.99 | -0.0 |
| MAIN 2000 to the end | TAT-NDXDIP-MACRO | 16.5% | -44% | 0.72 | 604,619 | +2.89 | 1.00 | -3.8 |
| MAIN 2000 to the end | DIP-ADOPTED_CASH | 16.3% | -46% | 0.71 | 581,262 | +2.74 | 1.00 | -5.2 |
| MAIN 2000 to the end | D_FULL | 15.7% | -45% | 0.70 | 509,661 | +2.24 | 0.99 | -4.5 |
| MAIN 2000 to the end | DIP-4\|30\|50\|1\|50_CASH | 15.6% | -45% | 0.69 | 492,810 | +2.12 | 0.99 | -4.6 |
| to the parity cut | BASE | 13.8% | -40% | 0.68 | 320,308 | — | — | — |
| to the parity cut | MACRO | 14.1% | -40% | 0.68 | 342,342 | +0.25 | 0.99 | -0.0 |
| to the parity cut | TAT-NDXDIP-MACRO | 17.1% | -44% | 0.75 | 689,485 | +2.91 | 1.00 | -3.8 |
| to the parity cut | DIP-ADOPTED_CASH | 17.0% | -46% | 0.74 | 663,009 | +2.76 | 1.00 | -5.2 |
| to the parity cut | D_FULL | 16.7% | -45% | 0.74 | 618,876 | +2.49 | 0.99 | -4.5 |
| to the parity cut | DIP-4\|30\|50\|1\|50_CASH | 16.7% | -45% | 0.74 | 622,615 | +2.52 | 1.00 | -4.6 |
| one session later | BASE | 12.8% | -41% | 0.62 | 254,589 | — | — | — |
| one session later | MACRO | 13.2% | -41% | 0.63 | 278,044 | +0.33 | 1.00 | -0.0 |
| one session later | TAT-NDXDIP-MACRO | 16.4% | -42% | 0.72 | 592,822 | +3.19 | 0.99 | -0.6 |
| one session later | DIP-ADOPTED_CASH | 16.1% | -43% | 0.71 | 559,325 | +2.97 | 0.98 | -2.2 |
| one session later | D_FULL | 15.4% | -42% | 0.68 | 467,348 | +2.28 | 0.97 | -0.3 |
| one session later | DIP-4\|30\|50\|1\|50_CASH | 15.5% | -44% | 0.69 | 483,032 | +2.41 | 0.97 | -2.9 |
| from 2010 | BASE | 16.7% | -34% | 0.81 | 136,344 | — | — | — |
| from 2010 | MACRO | 17.1% | -34% | 0.81 | 143,542 | +0.30 | 0.97 | -0.0 |
| from 2010 | TAT-NDXDIP-MACRO | 21.3% | -36% | 0.91 | 260,428 | +3.90 | 1.00 | -2.5 |
| from 2010 | DIP-ADOPTED_CASH | 21.5% | -36% | 0.92 | 269,029 | +4.10 | 1.00 | -2.5 |
| from 2010 | D_FULL | 20.9% | -36% | 0.91 | 245,801 | +3.55 | 1.00 | -2.2 |
| from 2010 | DIP-4\|30\|50\|1\|50_CASH | 20.1% | -36% | 0.86 | 220,237 | +2.88 | 0.99 | -2.2 |

| window | candidate | P(CAGR above base) | gap (pts) | max DD vs base (pts) | rule gates | required gates | all gates | failed clauses | swap |
|---|---|---|---|---|---|---|---|---|---|
| MAIN 2000 to the end | TAT-NDXDIP-MACRO | 1.000 | +2.89 | -3.8 | 3 of 4 | 3 of 5 | 5 of 7 | gates, drawdown | no |
| MAIN 2000 to the end | DIP-ADOPTED_CASH | 0.998 | +2.74 | -5.2 | 3 of 4 | 3 of 5 | 5 of 7 | gates, drawdown | no |
| MAIN 2000 to the end | D_FULL | 0.985 | +2.24 | -4.5 | 3 of 4 | 3 of 5 | 4 of 7 | gates, drawdown | no |
| MAIN 2000 to the end | DIP-4\|30\|50\|1\|50_CASH | 0.987 | +2.12 | -4.6 | 3 of 4 | 3 of 5 | 3 of 7 | gates, drawdown | no |
| to the parity cut | TAT-NDXDIP-MACRO | 0.999 | +2.91 | -3.8 | 4 of 4 | 4 of 5 | 5 of 7 | drawdown | no |
| to the parity cut | DIP-ADOPTED_CASH | 0.998 | +2.76 | -5.2 | 3 of 4 | 3 of 5 | 4 of 7 | gates, drawdown | no |
| to the parity cut | D_FULL | 0.993 | +2.49 | -4.5 | 3 of 4 | 3 of 5 | 4 of 7 | gates, drawdown | no |
| to the parity cut | DIP-4\|30\|50\|1\|50_CASH | 0.997 | +2.52 | -4.6 | 3 of 4 | 3 of 5 | 4 of 7 | gates, drawdown | no |
| one session later | TAT-NDXDIP-MACRO | 0.994 | +3.19 | -0.6 | 3 of 4 | 3 of 5 | 5 of 7 | gates | no |
| one session later | DIP-ADOPTED_CASH | 0.984 | +2.97 | -2.2 | 3 of 4 | 3 of 5 | 5 of 7 | gates, drawdown | no |
| one session later | D_FULL | 0.975 | +2.28 | -0.3 | 3 of 4 | 3 of 5 | 3 of 7 | gates | no |
| one session later | DIP-4\|30\|50\|1\|50_CASH | 0.967 | +2.41 | -2.9 | 2 of 4 | 2 of 5 | 3 of 7 | gates, drawdown | no |
| from 2010 | TAT-NDXDIP-MACRO | 1.000 | +3.90 | -2.5 | 4 of 4 | 4 of 5 | 6 of 7 | drawdown | no |
| from 2010 | DIP-ADOPTED_CASH | 1.000 | +4.10 | -2.5 | 4 of 4 | 4 of 5 | 6 of 7 | drawdown | no |
| from 2010 | D_FULL | 1.000 | +3.55 | -2.2 | 4 of 4 | 4 of 5 | 5 of 7 | drawdown | no |
| from 2010 | DIP-4\|30\|50\|1\|50_CASH | 0.991 | +2.88 | -2.2 | 3 of 4 | 3 of 5 | 3 of 7 | gates, drawdown | no |

![The decision](assets/fig07-decision.png)

TAT-NDXDIP-MACRO adds 2.89 points a year to the final portfolio on MAIN with P(CAGR above the base's) 1.000 and a Sharpe of 0.72 against 0.64: every candidate clears P 0.95 (0.985 to 1.000). What stops TAT-NDXDIP-MACRO is the drawdown (3.8 points deeper than the base's -40.5%, against 2) and, on MAIN, the bootstrap gate:

| candidate | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | PBO | walk-forward | DSR p at n=544 | DSR p at n=88 | DSR p at the family n | last 12 months (pts) | last 3 months (pts) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TAT-NDXDIP-MACRO | pass | fail | pass | fail | pass | pass | pass | 0.33 | 8 of 8 | 0.723 | 0.500 | 0.992 | +9.0 | +2.0 |
| DIP-ADOPTED_CASH | pass | fail | pass | fail | pass | pass | pass | 0.33 | 6 of 8 | 0.761 | 0.547 | 0.994 | +8.8 | +1.9 |
| D_FULL | pass | fail | pass | fail | pass | pass | fail | 0.33 | 6 of 8 | 0.877 | 0.714 | 0.998 | +2.5 | -4.3 |
| DIP-4\|30\|50\|1\|50_CASH | pass | fail | pass | fail | pass | fail | fail | 0.33 | 6 of 8 | 0.886 | 0.730 | 0.999 | -3.6 | -7.7 |

On the parity cut (to 2026-09-30) the four rule gates pass for TAT-NDXDIP-MACRO and only the drawdown clause fails; one session later the drawdown gap is only 0.6 points and the failing clause is the gates (3 of 4). The swap rule is frozen (study trend-sleeve/004) and none of the four candidates passes it in any of the four windows (H13 holds). The comparison the post made, TAT-NDXDIP-MACRO against MACRO, is reported with no decision:

| item | value |
|---|---|
| gap to MACRO (pts a year) | +2.63 |
| P(beats MACRO) | 1.00 |
| max DD vs MACRO (pts) | -3.8 |
| gates passed | 5 of 7 (dsr, bootstrap fail) |
| PBO | 0.01 |
| last 12 / last 3 months (pts) | +8.8 / +1.8 |

The post reported 4 of 7 gates and P 0.99 against MACRO; this run gets 5 of 7 and P 1.00 (for TAT-NDXDIP-MACRO against the base the deflated Sharpe's p is 0.992 at the family's n, 0.723 at n = 544 and 0.500 at the legacy's n = 88).

Three later entry dates give the same sign:

| entry | slice rule | CAGR after tax | gap to base (pts) | P(beats base) | max DD vs base (pts) |
|---|---|---|---|---|---|
| 2003-01-02 | MACRO | 16.4% | +0.29 | 0.99 | -0.0 |
| 2003-01-02 | TAT-NDXDIP-MACRO | 19.6% | +3.06 | 1.00 | -3.8 |
| 2003-01-02 | DIP-ADOPTED_CASH | 19.6% | +3.08 | 1.00 | -5.2 |
| 2003-01-02 | D_FULL | 19.1% | +2.61 | 0.99 | -4.5 |
| 2003-01-02 | DIP-4\|30\|50\|1\|50_CASH | 18.8% | +2.36 | 0.99 | -4.5 |
| 2010-01-04 | MACRO | 17.1% | +0.30 | 0.97 | -0.0 |
| 2010-01-04 | TAT-NDXDIP-MACRO | 21.3% | +3.90 | 1.00 | -2.5 |
| 2010-01-04 | DIP-ADOPTED_CASH | 21.5% | +4.10 | 1.00 | -2.5 |
| 2010-01-04 | D_FULL | 20.9% | +3.55 | 1.00 | -2.2 |
| 2010-01-04 | DIP-4\|30\|50\|1\|50_CASH | 20.1% | +2.88 | 0.99 | -2.2 |
| 2015-01-02 | MACRO | 16.2% | +0.47 | 0.99 | +0.0 |
| 2015-01-02 | TAT-NDXDIP-MACRO | 20.6% | +4.34 | 1.00 | -2.5 |
| 2015-01-02 | DIP-ADOPTED_CASH | 21.0% | +4.68 | 1.00 | -2.5 |
| 2015-01-02 | D_FULL | 20.1% | +3.84 | 1.00 | -2.2 |
| 2015-01-02 | DIP-4\|30\|50\|1\|50_CASH | 19.7% | +3.55 | 0.99 | -2.2 |

## Robustness

- **Costs.** 2x and 3x the engine's cost leave the gap to TAT-NDX200 above +11 points (table above) and TAT-NDXDIP-MACRO's CAGR difference from the base in the portfolio at 3.28 points at the base cost, 3.18 at 2x and 3.09 at 3x.
- **Delay.** One session later costs the rule 2.1 points on the slice and leaves it at +12.0 points over TAT-NDX200; the same close would add 3 points.
- **The window.** From the real TQQQ's history (2010) the gaps are larger (+13.8 points); to the last session instead of the legacy's end they are about the same.
- **Entry dates.** 2003, 2010 and 2015 give +3.06, +3.90 and +4.34 points for TAT-NDXDIP-MACRO in the portfolio, P 1.00 each, drawdown 2.5 to 3.8 points deeper.
- **Gates.** The PBO of the candidates and the base is 0.33; the DSR gate fails at every n (the p-value must be below 0.05; p 0.992 at the family's n, 0.723 at n = 544, 0.500 at n = 88) and is not required.
- **What was not robust.** The S&P: the full rule loses to the base in 1963-87 and the adopted rule loses to MACRO in the S&P Monte Carlo (0.38), and its Nasdaq edge is the 1986-99 and the 2010-26 eras.

## Hypotheses

| hypothesis | bar | result | verdict |
|---|---|---|---|
| H1 | page replicated: synthetic FULL 37.0% / -83.9%, real 44.9% / -57.6% (CAGR within 0.5 pts, drawdown within 2 pts) | synthetic 37.0% / -83.9%; real 44.9% / -57.6% | holds |
| H2 | DIP alone has a deeper max DD than SMA alone; FULL has the top CAGR of the four | max DD SMA -91%, SHIELD -83%, DIP -96%, FULL -84%; CAGR SMA 20.3%, SHIELD 25.4%, DIP 28.2%, FULL 37.0% | holds |
| H3 | D_FULL beats TAT-NDX200 by >= 5 pts after tax with P >= 0.95 | 32.9% against 19.0%: +11.7 pts, P 1.00 | holds |
| H4 | >= 90% of the 243 cells beat TAT-NDX200 and the default ranks <= 25 | 243 of 243 (100%), default rank 9 | holds |
| H5 | S_FULL < TAT-SMA200 on the S&P 1963-87 after tax | S_FULL 6.8% against TAT-SMA200 10.5% | holds |
| H6 | no cell of the best 20 passes the 0.90 filter and >= 2 criteria pick a 4% band | best filter P 0.76; picks holdout 4\|30\|40\|2\|50, robust 4\|30\|40\|2\|50, centre 4\|30\|50\|1\|50 | holds |
| H7 | 20y b63 P(above MACRO) >= 0.70 and `cut` <= 0.40, Nasdaq | b63 0.78, cut 0.31 | holds |
| H8 | 20y b63 on the S&P < 0.50 and the share of historical windows < 0.50 | b63 0.38, windows 0.25 | holds |
| H9 | DIP-MACRO-ADOPTED median CAGR >= DIP-ADOPTED_CASH in each of the six scenarios | b63 +1.3, b21 +1.5, b252 +0.5, b756 -0.1, cut +1.0, fin +1.3 pts | does not hold |
| H10 | TAT-NDXDIP-MACRO P(above QQQ) in [0.60, 0.90) in b63 and >= 0.95 of the windows | b63 0.80, windows 1.00 | holds |
| H11 | IEF no worse than cash for P(above QQQ) in b63, b21, b252, cut | b63 +0.04, b21 +0.04, b252 +0.02, cut +0.06 | holds |
| H12 | no version passes the persistence criterion | winners: none | holds |
| H13 | TAT-NDXDIP-MACRO does not pass the swap rule in P | TAT-NDXDIP-MACRO P 1.00 (stays), DIP-ADOPTED_CASH P 1.00 (stays), D_FULL P 0.99 (stays), DIP-4\|30\|50\|1\|50_CASH P 0.99 (stays) | holds |

Twelve of the thirteen hold; H9 does not (the QQQ exit loses 0.09 points in the 756-session blocks).

## What changed vs the original post

The post's numbers against this rebuild, the cells outside the tolerances of `meta.yaml`:

| step | cells | within tolerance | outside |
|---|---:|---:|---:|
| page synthetic | 10 | 9 | 1 |
| page real | 10 | 10 | 0 |
| page synthetic eras | 3 | 3 | 0 |
| rules, ruler B | 12 | 7 | 5 |
| rules, vehicles | 4 | 0 | 4 |
| grid | 8 | 4 | 4 |
| selection | 5 | 5 | 0 |
| mc NDX b63 20y | 47 | 45 | 2 |
| mc SPX b63 20y | 31 | 30 | 1 |
| stress NDX 20y | 12 | 12 | 0 |
| stress SPX 20y | 12 | 11 | 1 |
| windows NDX | 5 | 5 | 0 |
| windows SPX | 5 | 5 | 0 |
| S&P eras | 20 | 18 | 2 |
| telltale | 3 | 0 | 3 |
| diagnosis 2026 | 9 | 9 | 0 |
| post gates (against MACRO, portfolio) | 4 | 4 | 0 |

| step | cell | legacy | rebuilt | diff |
|---|---|---|---|---|
| page synthetic | SMA alone CAGR (the post's rounded number) | 0.1900 | 0.2035 | +0.0135 |
| rules, ruler B | D_FULL CAGR after tax | 0.3400 | 0.3293 | -0.0107 |
| rules, ruler B | D_FULL_QLD CAGR after tax | 0.2670 | 0.2576 | -0.0094 |
| rules, ruler B | NDX_SMA_TQQQ CAGR after tax | 0.1950 | 0.1896 | -0.0054 |
| rules, ruler B | SPX_SMA_UPRO CAGR after tax | 0.1540 | 0.1133 | -0.0407 |
| rules, ruler B | TQQQ_BH CAGR after tax | 0.1360 | 0.1255 | -0.0105 |
| rules, vehicles | TQQQ CAGR after tax | 0.3400 | 0.3293 | -0.0107 |
| rules, vehicles | QLD CAGR after tax | 0.2670 | 0.2576 | -0.0094 |
| rules, vehicles | UPRO CAGR after tax | 0.2020 | 0.1943 | -0.0077 |
| rules, vehicles | SSO CAGR after tax | 0.1640 | 0.1575 | -0.0065 |
| grid | median CAGR of the cells | 0.3120 | 0.3040 | -0.0080 |
| grid | p10 CAGR of the cells | 0.2810 | 0.2726 | -0.0084 |
| grid | p90 CAGR of the cells | 0.3560 | 0.3465 | -0.0095 |
| grid | best cell CAGR | 0.3880 | 0.3796 | -0.0084 |
| mc NDX b63 20y | SMA_X3_CASH CAGR p99 | 0.5380 | 0.5155 | -0.0225 |
| mc NDX b63 20y | SMA_X3_CASH P(above MACRO) | 0.5300 | 0.4733 | -0.0567 |
| mc SPX b63 20y | SMA_X3_CASH P(above MACRO) | 0.2100 | 0.1175 | -0.0925 |
| stress SPX 20y | cut P(above MACRO) | 0.0900 | 0.3238 | +0.2338 |
| S&P eras | SMA_X3_CASH CAGR 1928-62 | 0.1930 | 0.2162 | +0.0232 |
| S&P eras | MACRO CAGR 1928-62 | 0.2000 | 0.2233 | +0.0233 |
| telltale | P(above QQQ) at 20 years, b63 | 0.6923 | 0.7970 | +0.1047 |
| telltale | median ratio to QQQ at 20 years, b63 | - | x1.73 the legacy | - |
| telltale | median excess a year over QQQ | 0.0437 | 0.0726 | +0.0289 |

- **Rules, vehicles, grid.** Every CAGR of ruler B except SPX_SMA_UPRO (below) is 0.5 to 1.1 points below the post's (D_FULL 32.9% against 34.0%, the grid's median 30.4% against 31.2%), a near-uniform shift, probably because this study takes the stated expense ratio off each fund before its launch (TQQQ 0.84%, QLD 0.95%, UPRO 0.91%, SSO 0.87%, IEF 0.15%), which the legacy took as built, and because the tax is the 15% with the final liquidation where the legacy's `same_year_usd` taxed differently (neither cause was isolated). The rankings are the same (default 9th, post 8th; best cell identical, `4|30|50|1|50`).
- **SPX_SMA_UPRO.** The post's row reads "SPY SMA200 ±2% into UPRO, bonds while off" at 15.4%; the parity cell above compares it with this study's `SMA_UPRO_CASH` control (cash while off, 11.3%, -4.1 points), which is the wrong counterpart. The matching rule here is the base slice (SMA200 ±2% of SPYSIM into UPRO, IEF while off) at 14.8%, 0.6 points below the post's, the same near-uniform shift as the other ruler B rows; the cell is kept as computed in `results/parity.csv` rather than recomputed after the run.
- **The page's SMA alone.** The post's text gives 19% for the SMA alone on the synthetic fund; the legacy's own replication file has 20.3%, which this study reproduces (20.3%). The text's 19% is not reproduced by either.
- **The Monte Carlo.** 45 of the 47 cells of the Nasdaq b63 table and 30 of 31 of the S&P's are within tolerance; the three outside are the SMA_X3_CASH control (its p99, and P above MACRO 0.47 against 0.53 on the Nasdaq and 0.12 against 0.21 on the S&P). The S&P `cut` scenario differs: P(above MACRO) 0.32 here against the post's 0.09; the definition in `meta.yaml` (-2 points a year) may be a milder cut than the legacy's. Not reconciled. The S&P eras differ by +2.3 points in 1928-62 for the SMA_X3_CASH and MACRO controls.
- **The telltale.** P above QQQ at 20 years is 0.80 here against the legacy's 0.69 and the median ratio is 4.06 against 2.35: the legacy filled at the open with a one-session delay (not rebuilt; the store has no opening gap for the simulated legs before 1999) and counted the real account.
- **The selection's list.** The 20 cells are this study's ranking, not the legacy's; the mapping goes by the three named cells (the default, the adopted setting and the best): the default ranks 9th (post 8th), the adopted 18th (post 16th), the best 1st.
- **The ruler.** The post's portfolio part used a 45/35/20 allocation; the swap rule here runs in study portfolio/000's final portfolio (30/15/35/20) with the frozen rule of study trend-sleeve/004.
- **The signal.** Ruler B reads the ^NDX price as the legacy did; the selection, the Monte Carlo and the telltale read the total return of the 1x fund (QQQSIM), as the legacy selection did, which moves the states slightly.
- **Not rebuilt.** The DCA addendum (7 configurations), the 50/50 Octa mix (1), the telltale's fills at the open, the post's tests of the Aroon rule (study trend-sleeve/005 covers it), the BRL tax with the PTAX and the forward tracking with the real ETFs.

## Identities

| identity | this study | cited | abs diff |
|---|---|---|---|
| S_base_is_017: cagr | 0.150000 | 0.150000 | 0.00e+00 |
| FINAL_base_is_015: cagr | 0.135557 | 0.135557 | 0.00e+00 |
| FINAL_base_is_015: mdd | -0.404712 | -0.404712 | 1.67e-16 |
| panel_is_dip_shield | 0.0 | 0 | 0.00e+00 |
| engine_is_simulator | -0.102708 | -0.102791 | 8.28e-05 |
| weights_sum | 0.0 | 0 | 0.00e+00 |
| no_look_ahead | 0 | 0 | 0 |
| mc_reproducible | 0.0 | 0 | 0.00e+00 |

The base slice on MAIN equals study trend-sleeve/001's, the final portfolio equals study portfolio/000's, the vectorised panel equals `dip_shield` on 20 paths, the path engine's liquidated TAT-NDX200 equals study trend-sleeve/003's `curve` within 0.01 points a year, the target weights sum to 1, no strategy's code at t changes when the path is cut at t, and the Monte Carlo does not depend on the number of processes.

Numbers cited from earlier studies:

| study | key | value | source |
|---|---|---|---|
| d015 | final_cagr | 0.1356 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.cagr |
| d015 | final_mdd | -0.4047 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.max_drawdown |
| d015 | spy_cagr | 0.0811 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.cagr |
| d015 | spy_mdd | -0.5514 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.max_drawdown |

## Conclusion / what I'd run

- **Do not replace the base slice.** The base (SMA200 ±2% of SPYSIM into UPRO or IEF) stays. TAT-NDXDIP-MACRO has the highest gain of the candidates on MAIN (+2.89 points a year in the portfolio, P 1.00; DIP-ADOPTED_CASH is ahead from 2010) and fails the frozen rule on the drawdown (3.8 points deeper against 2) and, on MAIN, the bootstrap gate.
- **Keep TAT-NDXDIP-MACRO as a shadow to monitor** with the real ETFs, not as a position: the edge sits in 1986-99 and 2010-26 and in the Nasdaq premium (0.54 above QQQ when it is cut), the selection is an in-sample pick whose three criteria all land on a 4% band, and the 2026 drawdown (-53.6% on the real TQQQ in six months) is the cost the rule pays for the same trade-offs.
- **If it were run anyway**, with the QQQ exit and IEF in place of cash: it is the version that passes the most persistence checks (2 of 4; P above QQQ 0.80 in b63, 0.54 in `cut`, 0.0498 below the capital) and IEF's edge is not duration luck.

## Caveats

- **In-sample.** Every number was seen before the rule was chosen; the post chose the adopted setting after the search on the Nasdaq it is judged on, so every deflated number is a floor of the honest n and the three criteria agree with a choice already made.
- **Simulated series.** TQQQ before 2010-02, UPRO before 2009-06 and QLD before 2006 are simulations less a stated expense ratio; the swap financing is not published. TQQQ held shows -100% in the simulation, which the real fund has not had.
- **The tax is a model**: 15% of each year's realised gain in USD with the final liquidation; Law 14,754 taxes the gain in BRL and the PTAX is not in the database.
- **The synthetic page fund** is the page's own formula (3 × the ^NDX return plus 0.8% of dividend, less 0.88% and twice the previous day's ^IRX plus 0.45%, floored at -95%).
- **H5's bar was set on one era** (1963-87); the longer windows reverse it, and both are reported.
- **The monitoring gates**: the last 12 and 3 months are +9.0 and +2.0 points for TAT-NDXDIP-MACRO against the base, but -42.9% for the rule alone in 2026 on the real TQQQ.
- **Fund due diligence (Rule 6).** The funds the rule holds, read on 2026-12-09 (UPRO and IEF are cited from studies trend-sleeve/001 and trend-sleeve/003 of the same day); QLD and SSO appear only as historical vehicles (the 2x fund versions) and have no due diligence; the page letftest.com is the post's source and is not a fund.

| Fund | Role | Expense ratio | Size | Source | Risks and notes |
|---|---|---|---|---|---|
| TQQQ | the "on" asset of the rule | 0.78% net, 0.94% gross; the page says the waiver runs through 2026-09-30, which has passed (the study deducts 0.84% before launch) | US$29.23B, no as-of date shown | [ProShares TQQQ page](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq), read 2026-12-09 | 3x the daily Nasdaq-100 return (inception 2010-02-09): other holding periods differ materially; the swap financing is not published; it needs the leveraged-ETF permission; the page shows no notice of closure or index change |
| QQQ | the MACRO exit leg and the benchmark | 0.18% (a footnote, Bloomberg as of 2026-09-30); the study uses the index total return with no expense ratio | not shown on the page (the widget did not load) | [Invesco QQQ page](https://www.invesco.com/qqq-etf/en/home.html), read 2026-12-09 | tracks the Nasdaq-100 (inception 1999-03-10); the page does not state the legal structure; no notice of change found |
| IEF | the "off" asset of the adopted rule and of the base slice | 0.15% | US$44.97B on 2026-12-08 | [iShares IEF page](https://www.ishares.com/us/products/239456/ishares-7-10-year-treasury-bond-etf), read 2026-12-09 (study trend-sleeve/001) | effective duration 6.92 years on 2026-12-07; no notice of an index, manager or fee change |
| UPRO | the "on" asset of the base slice that stays | 0.88% net (waiver through 2027-09-30; the study deducts 0.91% before launch) | US$4.63B (the ProShares page, no as-of date; NAV of 2026-12-08) | [ProShares UPRO page](https://www.proshares.com/our-etfs/leveraged-and-inverse/upro), read 2026-12-09 (study trend-sleeve/001) | 3x the daily S&P 500 return; the swap financing is not published; it needs the leveraged-ETF permission |

## Reproduce

```bash
uv run python studies/trend-sleeve/007-tqqq-dipbuy-shield/src/run.py   # run it under `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0` (the Monte Carlo uses 4 worker processes, about 17 minutes)
uv run python studies/trend-sleeve/007-tqqq-dipbuy-shield/src/run.py --tables   # results/tables.md from results/summary.json, with no run
uv run pytest studies/trend-sleeve/007-tqqq-dipbuy-shield/tests
```

## References

- Post #1 of the r/LETFs thread, "Stress-testing the TQQQ 200-day SMA dip-buy" (2026-11-26), https://www.reddit.com/r/LETFs/comments/1y5om4l/stresstesting_the_tqqq_200day_sma_dipbuy/; the page it tests, letftest.com.
- Studies foundation/002 (relative equity and the telltale), return-stacking/004 and portfolio/000 (return stacking and the final portfolio), trend-sleeve/001 (the slice's verification), trend-sleeve/003 (the vehicle, the final liquidation), trend-sleeve/004 (the swap rule and the signal upgrades), trend-sleeve/005 (Aroon against SMA200), trend-sleeve/006 (the Nasdaq horizon and the path engine) of this repository.
- ProShares, Invesco and iShares fund pages as linked in the Caveats, read 2026-12-09.
