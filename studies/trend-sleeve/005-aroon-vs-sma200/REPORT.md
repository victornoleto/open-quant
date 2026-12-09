---
title: "Aroon(180) beats the SMA200 on the Nasdaq since 1986 and loses on the S&P before it: the page's 40.5% is reproduced, (180, 60) is the top cell of its grid on TQQQ only, and no Aroon rule replaces the base slice"
slug: trend-sleeve/005-aroon-vs-sma200
date: 2026-12-09
status: draft
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1xzzzcm/aroon180_vs_the_classic_200day_sma_2_band_on/
  id: 1xzzzcm
  date: 2026-11-19
series: trend-sleeve
asset_class: [us-equity, letf, treasuries]
topics: [aroon, sma200, trend-filter, rotation, overfit, telltale, gates]
related: [foundation/002-relative-equity-vs-benchmark, return-stacking/004-return-stacking-part2, 014-return-stacking-post, portfolio/000-return-stacking-final-portfolio, trend-sleeve/003-sleeve-vehicle, trend-sleeve/004-sleeve-signal-upgrades]
---

# Aroon(180) beats the SMA200 on the Nasdaq since 1986 and loses on the S&P before it: the page's 40.5% is reproduced, (180, 60) is the top cell of its grid on TQQQ only, and no Aroon rule replaces the base slice

**TL;DR**

- **The page's 40.5% is reproduced from its own rules, and it leaves out the swap financing.** Ported from the page's logic, the post's settings give 40.52% a year with a -85.65% maximum drawdown and 10,000 becoming US$11.9 billion (1985-10-01 to 2026-11-18; the legacy: 40.52%, -85.65%, US$11.93bn). Turning the financing on takes 8.5 points off (32.0%); all 48 replication cells are inside the tolerance (H1 and H2 hold).
- **Head to head, Aroon(180) +-60 wins on the author's window: the higher CAGR on all six funds** (November 1986 to September 2026, no tax, one session of delay, 5 bps a side, T-bills while off): +1.7, +2.2, +2.0 points on SPY, SSO, UPRO and +4.3, +7.4, +9.1 on QQQ, QLD, TQQQ, and P(Aroon ends ahead) of 0.99, 0.99 and 0.96 on the Nasdaq trio (H3, H4 hold). The post's own statistic (the monthly log difference) reads +1.5, +2.0, +1.7 and +3.8, +6.2, +7.6, within 0.1 point of the post's.
- **The edge is the window.** On the S&P from 1963 to 1987 the sign inverts (-2.4, -4.6, -6.9 points; P of 0.03, 0.02, 0.02), over 1968 to 2026 UPRO loses 1.4 points, 2003-09 is negative on all six funds (-3.0 to -11.5), and from 2003 holding the fund beat Aroon on all six and the SMA200 on five (H5 to H7, H12 hold). On TQQQ (180, 60) is the best of 30 nearby cells, but only 13 of them beat the SMA200, and on UPRO 5 of 30 do and (180, 60) ranks 10th (H8 holds).
- **Against the Nasdaq held, Aroon is not worse than the SMA200** (new here): P(the TQQQ ends ahead of QQQ) is 0.88 after 10 years for Aroon and 0.83 for the SMA200, and 1.00 and 1.00 after 20 (H10 holds). The short leg costs 8.5 points a year (A_CASH 25.9% against A_SQQQ 17.4%, after tax; H9 holds).
- **No Aroon rule replaces the base slice** (H11 holds). The page's strategy (A_FULL_SITE) adds 2.9 points a year in study portfolio/000's final portfolio after tax (the post's log statistic, P = 0.985; 16.4% against 13.2% is 3.2 as a CAGR difference) but fails the bootstrap gate (3 of the rule's 4 gates) and its drawdown is 2.5 points deeper than the base's, against a limit of 2; the other two candidates do not reach P = 0.95. Everything here is in-sample: (180, 60) and the page's other numbers were found on the same 40 years, 79 configurations are counted (family n = 1,068,761, itself a floor of the honest count): every P is unadjusted for the selection and the DSR p-values are optimistic.

## Why

Post #4 ("Aroon(180) vs the classic 200-day SMA (+-2% band)", r/LETFs, 2026-11-19) starts from a third party's 3x Nasdaq page (letftest.com/ndx-aroon: Aroon(180) +-60 on the Nasdaq-100 price, TQQQ while the oscillator is above +60, SQQQ or TMF or cash below -60, a volatility trim and an RSI bounce on top; 40.5% a year since 1985 claimed). It reproduces the claim, and then asks the question that matters for the final portfolio of study portfolio/000: is Aroon(180) +-60 a better trend filter than the SMA200 with a 2% band that the 20% slice runs (SPY signal, UPRO while on, IEF while off), on the S&P trio (SPY, SSO, UPRO) and the Nasdaq trio (QQQ, QLD, TQQQ), with the fund while on and T-bills while off?

The legacy answered with a pre-registered SPEC (`etf/ndx-aroon-letf`). This study rebuilds it on the market store and on `oq_tools.signals`, counts every configuration it looks at, and adds what the legacy did not have: the Nasdaq buy-and-hold seen through the relative metric and the telltale of study foundation/002, and one swap rule for the three candidates, the one frozen in study trend-sleeve/004.

## Data & method

- **Data.** Total-return series of the store (`oq_data.store`, simulated before each fund's inception) from 1885 (S&P) and 1986 (Nasdaq trio) to 2026-11-27, and the Yahoo index closes `^NDX` (from 1985-10-01), `^GSPC` (from 1928-01-03), `^TYX` and `^IRX` (to 2026-12-08), synced once before the first run (keyless, 64,427 rows). The Aroon is computed on the index price (as the post), the SMA200 on the total return of the underlying (QQQSIM for the Nasdaq trio, SPYSIM for the S&P trio).

| item | value |
|---|---|
| series end (simulated total returns) | 2026-11-27 |
| parity cut (the legacy's and the post's end) | 2026-09-30 |
| page data end (replication cut) | 2026-11-18 |
| index closes | ^NDX 1985-10-01 to 2026-12-08; ^GSPC 1928-01-03 to 2026-12-08 |
| share of sessions on, Aroon(180) +-60 since 1986-11-03 | Nasdaq 84.7%, S&P 84.9% |

- **The two rules.** Aroon(180) +-60 (`oq_tools.signals.trend.aroon_signal`): on strictly above +60, off strictly below -60, held on the edges, off through the warm-up. SMA200 +-2% (`ma_signal`): on at 2% above the average, off at 2% below, held in between. Both give the fund while on and T-bills while off.
- **Execution.** The signal of the close of t is traded at the close of t+1 and the new asset earns from t+2 (the legacy's delay 1); 5 bps a side; the position goes back to its target on the last session of each month and on every day the target moves. One session later (D+1) and 2x and 3x cost are in Robustness.
- **The legs.** Each real fund from its launch on its simulation less its stated expense ratio before it (UPRO 0.91%, TQQQ 0.84%, QLD 0.95%, SSO 0.87%, IEF 0.15%; the repository's convention, studies return-stacking/004 and trend-sleeve/004); SPY and QQQ are the index total return; SQQQ, SPXU and TMF are the store's modifiers. The legacy took the simulation as built; the head to head on the raw simulation is a sensitivity (Robustness).
- **Windows.** NC (1986-11-03 to 2026-09-30, the post's window, the six funds), NA (1986-07-01, the author's era, for the rules on the slice alone), S1 (1999-12-31), E1 (2010-01-04), M3 (1968-04-02, the S&P trio), P1 (1963-01-02 to 1987-12-31, the S&P before the author's window), MAIN (1999-12-31 to 2026-11-27, where the portfolio decides). The hypotheses of the post's window (H3 to H9, H12) are read at the legacy's cut, 2026-09-30; H10 and H11 at the refreshed end.
- **The page, replicated** (Part 1). The page's regime machine (Aroon with an RSI(10) bounce, a weekly volatility trim, its synthetic funds with dynamic funding and TMF from the 30-year yield) is rebuilt in this study's own `core.py` on `oq_tools.signals.trend.aroon`, `rsi` and `realized_vol`; it is the position logic of a third party's strategy, so there is no new signal in `tools/`. Its data are `^NDX`, `^TYX` and `^IRX` with the page's fill (the yield carried forward and 7.5 before its first close, the rate 7.0).
- **The rules and the portfolio.** The fifteen rules of the legacy SPEC (A_CASH, A_SQQQ, A_TMF, A_IEF; the page's volatility trim and RSI bounce alone and together, with the page's defaults and the post's; A_QQQ, A_QLD; five rules on the S&P) run on the slice alone (100% in the rule) after the 15% tax with the final liquidation (study trend-sleeve/003's `curve`), and inside study portfolio/000's final portfolio (30% RSST, 15% JPFP modelled as RSST, 35% GDE, 20% the rule). The base slice is the SMA200 +-2% on SPYSIM, UPRO while on, IEF while off.
- **Taxes.** The head to head is without tax, as the post, with the after-tax column (15% in USD with the final liquidation, the model of studies return-stacking/004 to trend-sleeve/004) beside it. The Brazilian tax in BRL is not modelled (no PTAX in the database).
- **Tests.** The gap is the monthly log-return difference between two curves (the post's statistic) and its P is the paired stationary bootstrap (5,000 paths, mean block 12 months, seed 0). The relative equity and the telltale are `oq_tools.core.relative` (warm-up 252 sessions, holding periods of 10 and 20 years; QQQSIM as the benchmark of the Nasdaq trio, SPYSIM of the S&P trio). The gates are the seven of `oq_tools.validation.gates` on the daily log-return difference against the base in the portfolio (the PBO is the CSCV over the 15 rules and the base, 16 blocks), and the swap rule is the one frozen in study trend-sleeve/004: P(CAGR above the base) at least 0.95, the gates pbo, walk-forward, bootstrap and cost-stress, and a drawdown not more than 2 points deeper.
- **Pre-registration.** `meta.yaml` was committed (0387d61) before any rule, ruler, test or gate ran on market data: twelve hypotheses with numeric bars, the family (`leveraged-sleeve-signal`), 79 trials (15 rules + 6 SMA200 to cash + 58 grid cells), the family's cumulative n of 1,068,761 and a power of 0.0 (the table of `oq_tools.validation.power` stops at 100,000 trials). Studies return-stacking/004, portfolio/000, trend-sleeve/001, trend-sleeve/002, trend-sleeve/003 and trend-sleeve/004 are loaded from their files, never copied.

| block | configs |
|---|---:|
| the fifteen rules of the legacy SPEC | 15 |
| SMA200 to cash on the six funds | 6 |
| grid cells (2 grids of 30, less the two that are rules) | 58 |
| counted here | 79 |
| registered in meta.yaml and TRIALS.csv | 79 |
| family n used by the deflated Sharpe | 1068761 |

## Part 1: does the page's 40.5% hold up?

The page's rules, ported and run on its own data (`^NDX`, `^TYX`, `^IRX` from 1985-10-01 to the legacy's cut of 2026-11-18), give the claim to the digit. The post's settings (0.95% fee, no swap financing, a 25% volatility target on 20 days with the rest in cash, an RSI(10) below 30, a 5% stop, SQQQ while off) execute at the signal close, as the page does: the regime decided with the close of t-1 earns the return of t. There is no look-ahead in the page's code: the return series up to t is unchanged when the data is cut at t (20 random cuts, difference 0), and the 87.2% weight that took the hit on Black Monday was set on the Friday's close.

| config | CAGR | post/legacy | max DD | legacy DD | 10,000 becomes ($bn) | switches/yr |
|---|---|---|---|---|---|---|
| R_POST | 40.5% | 40.5% | -85.7% | -85.7% | 11.9 | 0.80 |
| R_SITE | 38.1% | 38.0% | -80.4% | -80.4% | 5.8 | 0.95 |
| R_POST_delay1 | 38.6% | 38.6% | -88.2% | -88.2% | 6.8 | 0.80 |
| R_SITE_delay1 | 35.3% | 35.3% | -90.2% | -90.2% | 2.5 | 0.95 |
| R_POST_fin | 32.0% | 32.0% | -85.9% | -85.9% | 0.9 | 0.80 |
| R_POST_trimTMF | 44.5% | 44.5% | -78.6% | -78.6% | 37.9 | 0.80 |
| R_POST_er088_nofin_site | 47.7% | 47.7% | -80.0% | -80.0% | 92.8 | 0.95 |

The first column is this study's number, the second the post's and the legacy's (the page's claim is 40.5%, -85.5%, US$11.5bn; the reproduction 40.52%, -85.7%, US$11.9bn). The 3x held earns 20.7% with the post's fee. By sub-period:

| sub-period | CAGR | legacy | TQQQ held |
|---|---|---|---|
| 1985-99 | 71.1% | 71.1% | — |
| 2000-09 | 3.5% | 3.5% | — |
| 2010-26 | 42.7% | 42.7% | 39.6% |
| 2003-26 | 36.6% | 36.6% | 29.6% |
| drawdown 1987 | -75.4% | -75.4% | — |
| drawdown 2000-02 | -81.9% | -81.9% | — |
| drawdown 2007-09 | -76.1% | -76.1% | — |
| drawdown 2020 | -52.9% | -52.9% | — |
| drawdown 2022 | -76.0% | -76.0% | — |

What the configurations say, all within 0.01 of the legacy: **financing is the largest single item** (32.0% against 40.5%, a drop of 8.5 points); **executing at the next close instead of the signal close costs 1.9 points** (38.6%); the page's current defaults (financing on, the trim into TMF, RSI below 31, a 2% stop) give 38.1%, 35.3% at the next close; the TMF trim alone adds 4.0 points to the post's settings (44.5%) and the page's defaults with financing off and the post's fee reach 47.7%. By sub-period the page's strategy earns about 71% a year in 1985-99, 3.5% in 2000-09 and 42.7% in 2010-26.

## Part 2: Aroon against the SMA200, same rules for both

Nov 1986 to Sep 2026, before tax, 5 bps a side:

| fund | Aroon CAGR | SMA200 CAGR | held CAGR | Aroon DD | SMA200 DD | held DD | in market (A / S) | switches/yr (A / S) |
|---|---|---|---|---|---|---|---|---|
| SPY | 11.5% | 9.9% | 11.3% | -34% | -33% | -55% | 85% / 78% | 0.30 / 1.40 |
| SSO | 15.5% | 13.3% | 13.4% | -61% | -62% | -89% | 85% / 78% | 0.30 / 1.40 |
| UPRO | 17.4% | 15.4% | 12.3% | -80% | -81% | -98% | 85% / 78% | 0.30 / 1.40 |
| QQQ | 17.2% | 12.9% | 14.8% | -40% | -37% | -83% | 85% / 76% | 0.25 / 2.43 |
| QLD | 25.3% | 18.0% | 17.1% | -72% | -68% | -99% | 85% / 76% | 0.25 / 2.43 |
| TQQQ | 29.1% | 20.0% | 13.0% | -92% | -86% | -100% | 85% / 76% | 0.25 / 2.43 |

![CAGR of each rule on six funds](assets/fig01-cagr.png)

Aroon is in the market 85% of the sessions (the SMA200 76% to 78%) and changes state 0.25 to 0.30 times a year (about a dozen times in 40 years), against 1.4 (S&P) and 2.4 (Nasdaq) for the SMA200. The maximum drawdowns are close on the S&P trio and 3 to 6 points worse for Aroon on the Nasdaq trio (QQQ -40% against -37%, TQQQ -92% against -86%).

The gap and its probability, before and after the 15% tax, and to the end of the data (2026-11-27):

| fund | gap CAGR (pts) | gap, monthly (pts) | P(Aroon ahead) | gap after tax, CAGR (pts) | gap after tax, monthly (pts) | P after tax | to the end of data (pts) | P to the end |
|---|---|---|---|---|---|---|---|---|
| SPY | +1.7 | +1.5 | 0.94 | +1.8 | +1.7 | 0.93 | +1.7 | 0.95 |
| SSO | +2.2 | +2.0 | 0.86 | +2.5 | +2.3 | 0.88 | +2.3 | 0.87 |
| UPRO | +2.0 | +1.7 | 0.73 | +2.4 | +2.1 | 0.78 | +2.0 | 0.75 |
| QQQ | +4.3 | +3.8 | 0.99 | +4.8 | +4.3 | 0.99 | +4.3 | 0.99 |
| QLD | +7.4 | +6.2 | 0.99 | +8.2 | +7.1 | 0.99 | +7.2 | 0.99 |
| TQQQ | +9.1 | +7.6 | 0.96 | +10.1 | +8.6 | 0.97 | +8.8 | 0.96 |

"gap CAGR" is the difference of the two CAGRs; "gap, monthly" is the post's statistic (the monthly log difference, as a yearly rate), which the bootstrap tests. The Nasdaq edge is significant on QQQ and QLD (P = 0.99) and TQQQ (0.96); on the S&P trio P is 0.94, 0.86 and 0.73. The tax widens the gap rather than closing it (the CAGR difference of TQQQ goes from +9.1 to +10.1, QQQ from +4.3 to +4.8), because Aroon holds on to its gains while the SMA200 realises them more often; the data after the cut change nothing of the order.

In the ETF era (2010-01-04 to 2026-09-30) the picture is the Nasdaq's and not the S&P's:

| fund | Aroon CAGR | SMA200 CAGR | held CAGR | Aroon DD | SMA200 DD | held DD | gap (pts) | P(Aroon ahead) |
|---|---|---|---|---|---|---|---|---|
| SPY | 11.4% | 10.3% | 14.2% | -34% | -19% | -34% | +1.1 | 0.78 |
| SSO | 17.5% | 16.6% | 22.7% | -59% | -36% | -59% | +0.8 | 0.62 |
| UPRO | 21.6% | 22.5% | 29.0% | -77% | -51% | -77% | -0.9 | 0.43 |
| QQQ | 18.6% | 13.0% | 19.0% | -29% | -26% | -35% | +5.6 | 0.98 |
| QLD | 31.8% | 21.6% | 31.9% | -52% | -45% | -64% | +10.1 | 0.96 |
| TQQQ | 41.9% | 28.2% | 40.9% | -70% | -60% | -82% | +13.7 | 0.94 |

On the S&P trio since 2010 the SMA200's drawdowns are much smaller (UPRO -51% against -77%, SPY -19% against -34%), and Aroon is below it on UPRO (P = 0.43).

## Eras and buy-and-hold

The gap Aroon less SMA200 in points a year, by era (the CAGR of each curve inside the era; November 1986 starts after the 1986-89 era opens, so that column is not shown):

| fund | 1990s | 2000-02 | 2003-09 | 2010s | 2020-26 | 2003-26 | all |
|---|---|---|---|---|---|---|---|
| SPY | +4.9 | +1.1 | -3.0 | +0.6 | +1.8 | -0.2 | +1.7 |
| SSO | +9.2 | +2.0 | -6.6 | +0.5 | +1.4 | -1.5 | +2.2 |
| UPRO | +13.3 | +2.8 | -10.5 | -0.5 | -1.4 | -3.9 | +2.0 |
| QQQ | +7.8 | +1.7 | -3.7 | +9.0 | +0.3 | +2.7 | +4.3 |
| QLD | +15.3 | +1.6 | -7.2 | +17.9 | -2.1 | +4.4 | +7.4 |
| TQQQ | +22.9 | +0.8 | -11.5 | +26.7 | -6.7 | +4.9 | +9.1 |

![Aroon less SMA200 by era](assets/fig02-era-gap.png)

The same gap in the post's statistic (the monthly log difference inside the era), which the legacy tabulated:

| fund | 1990s | 2000-02 | 2003-09 | 2010s | 2020-26 | 2003-26 | all |
|---|---|---|---|---|---|---|---|
| SPY | +4.3 | +1.1 | -2.8 | +0.6 | +1.6 | -0.1 | +1.5 |
| SSO | +7.9 | +2.2 | -5.8 | +0.4 | +1.1 | -1.3 | +2.0 |
| UPRO | +11.2 | +3.2 | -9.0 | -0.4 | -1.1 | -3.2 | +1.7 |
| QQQ | +6.2 | +1.7 | -3.5 | +8.3 | +0.2 | +2.4 | +3.8 |
| QLD | +11.1 | +2.0 | -6.5 | +15.6 | -1.6 | +3.7 | +6.2 |
| TQQQ | +15.6 | +1.1 | -10.4 | +22.4 | -4.6 | +4.0 | +7.6 |

The CAGR difference reads larger than the log statistic where the levels are high (TQQQ in the 1990s, +22.9 against +15.6); the post's own cells for TQQQ in 2003-09 and 2020-26 are -10.5 and -4.7, here -10.4 and -4.6.

The gap is the 1990s and the 2010s (the SMA200 trades 2.4 times a year on the Nasdaq against 0.25 for Aroon, and sits out dips in a rising market while Aroon stays long), and it flips in 2003-09 (-3.0 to -11.5); the post's reading is that Aroon stays bearish for months after the 2003 and 2009 bottoms. The Nasdaq edge of the 2010s is +9.0, +17.9 and +26.7 points on QQQ, QLD and TQQQ; in 2020-26 it is +0.3, -2.1 and -6.7.

![Share of the sessions out of the market, by era](assets/fig03-out-of-market.png)

![TQQQ drawdown with each rule](assets/fig04-drawdown.png)

Against the fund held, in points a year:

| fund | rule | 2000-02 | 2003-09 | 2010s | 2020-26 | 2003-26 | all |
|---|---|---|---|---|---|---|---|
| SPY | Aroon | +14.6 | +0.4 | -3.5 | -1.7 | -1.8 | +0.2 |
| SPY | SMA200 | +13.6 | +3.4 | -4.1 | -3.5 | -1.6 | -1.4 |
| SSO | Aroon | +29.9 | +5.0 | -7.0 | -2.5 | -1.9 | +2.1 |
| SSO | SMA200 | +27.9 | +11.6 | -7.5 | -3.8 | -0.4 | -0.1 |
| UPRO | Aroon | +41.6 | +12.2 | -10.7 | -2.7 | -0.6 | +5.1 |
| UPRO | SMA200 | +38.9 | +22.7 | -10.2 | -1.3 | +3.3 | +3.1 |
| QQQ | Aroon | +33.9 | -5.5 | +0.0 | -1.1 | -2.1 | +2.4 |
| QQQ | SMA200 | +32.2 | -1.8 | -9.0 | -1.3 | -4.7 | -1.9 |
| QLD | Aroon | +55.4 | -6.0 | +0.0 | -0.2 | -2.1 | +8.3 |
| QLD | SMA200 | +53.8 | +1.1 | -17.9 | +1.9 | -6.6 | +0.9 |
| TQQQ | Aroon | +57.7 | -4.7 | +0.0 | +2.3 | -1.1 | +16.1 |
| TQQQ | SMA200 | +56.9 | +6.8 | -26.7 | +9.0 | -6.1 | +7.0 |

![Aroon and the SMA200 less the fund held](assets/fig05-vs-held.png)

Aroon is the fund held in a bull run (0.0 on the Nasdaq trio in the 2010s) and the SMA200 lags it by 9.0 to 26.7 points there. Almost all of both rules' long-run edge is one event, 2000-02 (+57.7 and +56.9 on TQQQ). **From 2003 to 2026 holding beat Aroon on all six funds** (-0.6 on UPRO to -2.1 on QQQ and QLD) **and the SMA200 on five**, UPRO being the exception (+3.3 for the SMA200; the post: Aroon -0.7 to -2.2, SMA200 -0.3 to -6.5 and +3.3 on UPRO). That is H12.

## The S&P before the author's window

The index has 180 closes before 1963-01-02, so Aroon(180) exists for the whole of 1963-1987, a stretch the author never looked at:

| window | fund | Aroon CAGR | SMA200 CAGR | held CAGR | gap (pts) | P(Aroon ahead) | in market (A / S) |
|---|---|---|---|---|---|---|---|
| 1963-1987 | SPY | 8.8% | 11.1% | 9.8% | -2.4 | 0.03 | 66% / 72% |
| 1963-1987 | SSO | 7.0% | 11.6% | 6.8% | -4.6 | 0.02 | 66% / 72% |
| 1963-1987 | UPRO | 4.2% | 11.2% | 2.3% | -6.9 | 0.02 | 66% / 72% |
| 1968-2026-09 | SPY | 10.9% | 10.8% | 10.8% | +0.1 | 0.56 | 76% / 75% |
| 1968-2026-09 | SSO | 13.1% | 13.5% | 10.9% | -0.4 | 0.41 | 76% / 75% |
| 1968-2026-09 | UPRO | 13.8% | 15.2% | 8.6% | -1.4 | 0.29 | 76% / 75% |
| 1986-11-2026-09 | SPY | 11.5% | 9.9% | 11.3% | +1.7 | 0.94 | 85% / 78% |
| 1986-11-2026-09 | SSO | 15.5% | 13.3% | 13.4% | +2.2 | 0.86 | 85% / 78% |
| 1986-11-2026-09 | UPRO | 17.4% | 15.4% | 12.3% | +2.0 | 0.73 | 85% / 78% |

![Aroon less SMA200 on the S&P funds, by window](assets/fig06-sp-before-1987.png)

Before 1987 Aroon loses to the SMA200 on all three funds with P between 0.02 and 0.03 (H5 holds); over 1968 to 2026 it ties on SPY (+0.1) and loses on SSO and UPRO (-0.4 and -1.4; H6 holds), with P between 0.29 and 0.56. The SMA200 was in the market more than Aroon in 1963-1987 (72% against 66% of the sessions; over 1968-2026 the two are level, 76% and 75%). The post's own statistic (the monthly log difference) reads -2.1, -4.1 and -6.2 points on SPY, SSO and UPRO there, and -1.2 on UPRO over 1968-2026. The post says a post-1986 Nasdaq edge that disappears on earlier S&P data is the pattern it has seen with every Nasdaq-only rule it tested; this study tests the one rule.

## The grid: is (180, 60) a plateau?

Aroon(N) +-band to cash, N in {90, 120, 150, 180, 210, 250} and band in {0, 20, 40, 60, 80}, against the SMA200 to cash on the same fund:

| fund | window | SMA200 to cash | (180, 60) | cells above the SMA200 | best cell | rank of (180, 60) | median gap (pts) | after tax: share above | after tax: rank |
|---|---|---|---|---|---|---:|---|---|---:|
| TQQQ | 1986-11-03 to 2026-09-30 | 20.0% | 29.1% | 13 of 30 | 180 / 60 | 1 | -0.9 | 47% | 1 |
| UPRO | 1968-04-02 to 2026-09-30 | 15.2% | 13.8% | 5 of 30 | 90 / 80 | 10 | -1.9 | 17% | 10 |

**TQQQ**, CAGR before tax by length and band; the SMA200 to cash is 20.0%

| length | band 0 | band 20 | band 40 | band 60 | band 80 |
|---:|---|---|---|---|---|
| 90 | 17.4% | 10.1% | 13.6% | 18.1% | 25.4% |
| 120 | 13.2% | 12.3% | 13.4% | 22.7% | 18.3% |
| 150 | 12.6% | 13.8% | 18.9% | 24.1% | 25.2% |
| 180 | 16.6% | 20.9% | 26.6% | 29.1% | 27.4% |
| 210 | 14.0% | 19.3% | 26.7% | 26.5% | 24.8% |
| 250 | 16.0% | 18.9% | 26.4% | 25.9% | 19.8% |

**UPRO**, CAGR before tax by length and band; the SMA200 to cash is 15.2%

| length | band 0 | band 20 | band 40 | band 60 | band 80 |
|---:|---|---|---|---|---|
| 90 | 10.6% | 8.4% | 9.1% | 14.1% | 16.5% |
| 120 | 10.8% | 10.8% | 14.4% | 16.1% | 13.7% |
| 150 | 12.8% | 13.8% | 15.2% | 15.4% | 13.3% |
| 180 | 11.9% | 15.0% | 15.4% | 13.8% | 13.2% |
| 210 | 11.1% | 13.4% | 14.2% | 13.3% | 11.9% |
| 250 | 10.7% | 13.3% | 13.4% | 13.5% | 12.3% |

![Grid on TQQQ](assets/fig07-grid-tqqq.png)

![Grid on UPRO](assets/fig08-grid-upro.png)

On TQQQ (180, 60) is the top cell, ahead of (180, 80) by 1.7 points, and there is a plateau around it, as the post says: the six cells of 180 to 250 days and bands 40 and 60 earn 25.9% to 29.1%, all above the SMA200's 20.0%. Outside that block the grid is poor: only 7 of the other 24 cells beat the SMA200 (13 of 30 in all), the median cell is 0.9 points below it, and the short lengths and narrow bands lose by up to 9.9 points. On UPRO 5 of the 30 cells beat the SMA200 and the best is (90, 80). After tax the order is the same: 47% of the cells beat the SMA200 on TQQQ and 17% on UPRO, and (180, 60) ranks 1st and 10th. (180, 60) was chosen by looking at the same 40 years of the Nasdaq; the grid says a point of that kind is the top of a ridge on TQQQ and an ordinary cell on UPRO. H8 holds on the bars registered, and the honest reading is the selection bias: the more cells looked at, the more the top one is flattered.

## Against QQQ: the relative metric and the telltale

New here. Each fund and rule against the buy-and-hold of its own index, from 1986-11-03 to the end of the data. The "excess CAGR" is that of the relative equity, the "share of days ahead" and the other level statistics skip the first 252 sessions; the "P(ahead after N years)" is the share of holding periods of N years, entered on any session, that end ahead of QQQ:

| fund | rule | excess CAGR vs QQQ | share of days ahead | worst relative drawdown | P(ahead after 10y) | P(ahead after 20y) | median excess a year, 10y | 10th pct excess a year, 10y |
|---|---|---|---|---|---|---|---|---|
| QQQ | Aroon | +2.1 | 67% | -53% | 0.51 | 0.76 | +0.0 | -1.3 |
| QQQ | SMA200 | -1.6 | 22% | -71% | 0.37 | 0.69 | -3.0 | -6.1 |
| QLD | Aroon | +8.7 | 84% | -67% | 0.94 | 1.00 | +11.0 | +2.1 |
| QLD | SMA200 | +2.4 | 66% | -72% | 0.71 | 1.00 | +5.1 | -2.7 |
| QLD | BH | +1.6 | 42% | -95% | 0.62 | 0.30 | +3.7 | -12.0 |
| TQQQ | Aroon | +11.4 | 80% | -83% | 0.88 | 1.00 | +17.7 | -0.5 |
| TQQQ | SMA200 | +3.8 | 62% | -88% | 0.83 | 1.00 | +8.3 | -2.4 |
| TQQQ | BH | -2.4 | 14% | -100% | 0.57 | 0.29 | +3.6 | -29.7 |

![TQQQ with each rule, relative to QQQ](assets/fig09-relative-qqq.png)

![Telltale against QQQ](assets/fig10-telltale.png)

TQQQ with Aroon ends ahead of QQQ in 88% of the 10-year holding periods and in all the 20-year ones; the SMA200 in 83% and 99.6%; the TQQQ held in 57% and 29%, which is the usual story of a 3x fund (a median excess of +3.6% a year over 10 years and -29.7% a year at the 10th percentile). Aroon is not worse than the SMA200 on this measure, and the order does not depend on the 20-year horizon (which is, in practice, two independent windows). From the 2000-03-10 peak of the Nasdaq the relative equity of TQQQ with Aroon is 6.4 at the end and 7.2 points of excess CAGR; the SMA200 gets 2.6 and 3.7. H10 holds.

## The fifteen rules on the slice alone

After the 15% tax with the final liquidation. The base slice is the SMA200 +-2% on SPYSIM into UPRO, IEF while off; "gap to base" and its P are the monthly log difference of each rule over it. NA, 1986-07-01 to 2026-09-30 (the author's era; the Nasdaq rules and the controls):

| rule | CAGR after tax | max DD | Sharpe | CAGR before tax | $10k after tax | gap to base (pts) | P(beats base) |
|---|---|---|---|---|---|---|---|
| A_CASH | 25.9% | -94% | 0.63 | 27.5% | 106,528,130 | +10.1 | 0.95 |
| A_SQQQ | 17.4% | -99% | 0.54 | 18.6% | 6,351,570 | +2.7 | 0.61 |
| A_TMF | 24.7% | -91% | 0.62 | 26.7% | 72,494,168 | +9.1 | 0.91 |
| A_IEF | 26.3% | -92% | 0.64 | 27.9% | 121,422,176 | +10.5 | 0.95 |
| A_SQQQ_VOL | 21.1% | -97% | 0.58 | 24.6% | 21,909,752 | +5.9 | 0.76 |
| A_SQQQ_RSI | 24.4% | -99% | 0.62 | 26.8% | 65,001,321 | +8.8 | 0.83 |
| A_FULL_SITE | 30.3% | -89% | 0.69 | 33.9% | 428,793,448 | +14.0 | 0.98 |
| A_FULL_POST | 26.7% | -88% | 0.65 | 29.5% | 137,948,674 | +10.8 | 0.96 |
| A_QQQ | 15.5% | -40% | 0.67 | 16.8% | 3,344,813 | +1.0 | 0.57 |
| A_QLD | 22.8% | -77% | 0.64 | 24.2% | 38,953,386 | +7.4 | 0.93 |
| BASE | 14.4% | -79% | 0.49 | 16.6% | 2,208,277 | — | — |
| TQQQ_BH | 11.2% | -100% | 0.48 | 11.6% | 715,017 | -2.8 | 0.45 |
| QQQ_BH | 13.9% | -83% | 0.54 | 14.3% | 1,874,377 | -0.4 | 0.45 |
| NDX_SMA | 18.9% | -85% | 0.53 | 21.6% | 10,584,321 | +4.0 | 0.76 |
| NDX_SMA_CASH | 17.3% | -88% | 0.51 | 19.9% | 6,150,144 | +2.6 | 0.66 |

The short leg is where the money goes: **A_CASH earns 25.9% and A_SQQQ 17.4%, a gap of 8.5 points** (the legacy: 8.5; the post: about 9; H9 holds), and holding IEF instead of cash adds 0.4 point (A_IEF 26.3%) while TMF subtracts 1.2. The page's volatility trim and RSI bounce add 3.7 and 7.0 points to A_SQQQ (A_SQQQ_VOL 21.1%, A_SQQQ_RSI 24.4%), and the whole (A_FULL_SITE) reaches 30.3%, 33.9% before tax with a -89% drawdown (the post: about 34.5% and -89%). From 2000 (S1, 1999-12-31 to 2026-09-30):

| rule | CAGR after tax | max DD | Sharpe | CAGR before tax | $10k after tax | gap to base (pts) | P(beats base) |
|---|---|---|---|---|---|---|---|
| A_CASH | 17.3% | -93% | 0.53 | 18.8% | 714,012 | +1.3 | 0.59 |
| A_SQQQ | 4.9% | -99% | 0.39 | 6.1% | 35,821 | -9.4 | 0.15 |
| A_TMF | 15.3% | -90% | 0.50 | 17.5% | 454,127 | -0.4 | 0.49 |
| A_IEF | 17.8% | -91% | 0.54 | 19.4% | 801,893 | +1.8 | 0.62 |
| A_SQQQ_VOL | 11.4% | -97% | 0.44 | 14.6% | 177,705 | -3.8 | 0.34 |
| A_SQQQ_RSI | 14.8% | -99% | 0.52 | 17.3% | 398,954 | -0.8 | 0.51 |
| A_FULL_SITE | 24.3% | -89% | 0.63 | 27.6% | 3,356,834 | +7.4 | 0.84 |
| A_FULL_POST | 20.7% | -88% | 0.59 | 23.0% | 1,531,092 | +4.3 | 0.75 |
| A_QQQ | 11.0% | -36% | 0.60 | 12.2% | 164,210 | -4.1 | 0.15 |
| A_QLD | 16.0% | -74% | 0.55 | 17.4% | 533,606 | +0.3 | 0.52 |
| S_CASH_UPRO | 11.8% | -77% | 0.44 | 13.6% | 199,073 | -3.4 | 0.14 |
| S_IEF_UPRO | 13.0% | -77% | 0.47 | 14.9% | 265,807 | -2.3 | 0.22 |
| S_SPXU_UPRO | 2.1% | -91% | 0.24 | 3.8% | 17,312 | -11.8 | 0.02 |
| S_SSO | 10.5% | -59% | 0.45 | 12.0% | 143,858 | -4.5 | 0.06 |
| S_SPY | 7.6% | -34% | 0.51 | 8.7% | 71,006 | -7.0 | 0.04 |
| BASE | 15.7% | -58% | 0.56 | 18.2% | 499,120 | — | — |
| TQQQ_BH | -2.4% | -100% | 0.31 | -2.4% | 5,276 | -15.6 | 0.19 |
| UPRO_BH | 5.7% | -98% | 0.32 | 6.2% | 43,530 | -8.7 | 0.16 |
| QQQ_BH | 8.2% | -83% | 0.38 | 8.8% | 83,043 | -6.5 | 0.09 |
| SPY_BH | 7.8% | -55% | 0.44 | 8.3% | 73,898 | -6.9 | 0.04 |
| NDX_SMA | 13.5% | -83% | 0.47 | 16.0% | 292,748 | -2.0 | 0.33 |
| NDX_SMA_CASH | 12.1% | -86% | 0.44 | 14.5% | 214,317 | -3.1 | 0.26 |
| SPX_SMA_CASH | 14.2% | -55% | 0.52 | 16.5% | 347,091 | -1.3 | 0.03 |

The picture of S1 is different: A_SQQQ is the worst Nasdaq rule (4.9%, P = 0.15 against the base) and A_FULL_SITE the best (24.3%), with the RSI bounce doing most of it (A_SQQQ_RSI 14.8% against A_SQQQ 4.9%) and 2000-09 being negative before tax for the Nasdaq rules that hold TQQQ (A_CASH -12.2% a year, A_FULL_SITE -1.0%; the by-era table below reads the NA window). In the ETF era (E1) A_SQQQ_RSI earns 45.3% and A_FULL_SITE 43.5%, against 39.5% for A_CASH, 39.6% for TQQQ held and 20.5% for the base slice (the full table of every window is in `results/rules.csv`). On the S&P (M3 and P1), no Aroon rule beats the base slice, and the SMA200 on the S&P into UPRO with cash while off (SPX_SMA_CASH) is not worse than the base by more than 1.1 points:

**1968-04-02 to 2026-09-30**

| rule | CAGR after tax | max DD | Sharpe | CAGR before tax | $10k after tax | gap to base (pts) | P(beats base) |
|---|---|---|---|---|---|---|---|
| S_CASH_UPRO | 12.4% | -80% | 0.39 | 13.8% | 9,554,973 | -1.8 | 0.21 |
| S_IEF_UPRO | 13.6% | -80% | 0.42 | 15.0% | 17,010,558 | -0.9 | 0.35 |
| S_SPXU_UPRO | 6.4% | -91% | 0.28 | 7.8% | 375,463 | -7.1 | 0.06 |
| S_SSO | 11.9% | -61% | 0.40 | 13.1% | 7,044,693 | -2.3 | 0.18 |
| S_SPY | 9.8% | -34% | 0.45 | 10.9% | 2,338,721 | -4.2 | 0.11 |
| BASE | 14.5% | -80% | 0.45 | 16.6% | 28,046,009 | — | — |
| UPRO_BH | 8.3% | -98% | 0.32 | 8.6% | 1,058,554 | -5.4 | 0.12 |
| SPY_BH | 10.5% | -55% | 0.44 | 10.8% | 3,498,236 | -3.5 | 0.14 |
| SPX_SMA_CASH | 13.3% | -82% | 0.42 | 15.2% | 14,716,375 | -1.1 | 0.02 |

**1963-01-02 to 1987-12-31**

| rule | CAGR after tax | max DD | Sharpe | CAGR before tax | $10k after tax | gap to base (pts) | P(beats base) |
|---|---|---|---|---|---|---|---|
| S_CASH_UPRO | 3.3% | -80% | 0.09 | 4.2% | 22,470 | -6.5 | 0.01 |
| S_IEF_UPRO | 4.6% | -80% | 0.13 | 5.6% | 30,543 | -5.4 | 0.02 |
| S_SPXU_UPRO | -2.4% | -88% | 0.04 | -1.4% | 5,461 | -11.7 | 0.06 |
| S_SSO | 5.9% | -61% | 0.07 | 7.0% | 41,805 | -4.2 | 0.13 |
| S_SPY | 7.6% | -33% | 0.11 | 8.8% | 61,882 | -2.7 | 0.29 |
| BASE | 10.5% | -78% | 0.30 | 12.1% | 121,573 | — | — |
| UPRO_BH | 2.1% | -92% | 0.14 | 2.3% | 16,650 | -7.6 | 0.08 |
| SPY_BH | 9.2% | -45% | 0.21 | 9.8% | 90,266 | -1.2 | 0.40 |
| SPX_SMA_CASH | 9.7% | -79% | 0.28 | 11.2% | 100,433 | -0.8 | 0.20 |

The rules before tax, by era (NA window):

| rule | 2000-09 | 2010-26 | 2003-26 | 2000-02 |
|---|---|---|---|---|
| A_CASH | -11.3% | 42.3% | 27.9% | -31.7% |
| A_SQQQ | -28.6% | 36.3% | 11.7% | -23.9% |
| A_TMF | -7.7% | 37.1% | 24.7% | -22.6% |
| A_IEF | -9.4% | 41.8% | 27.7% | -27.1% |
| A_SQQQ_VOL | -11.8% | 35.8% | 13.7% | 31.8% |
| A_SQQQ_RSI | -19.1% | 48.6% | 40.0% | -68.9% |
| A_FULL_SITE | 1.2% | 48.6% | 39.4% | -31.8% |
| A_FULL_POST | -3.4% | 43.9% | 34.4% | -34.6% |
| A_QQQ | 2.4% | 18.7% | 14.3% | -1.9% |
| A_QLD | -2.8% | 32.0% | 22.7% | -14.9% |
| TQQQ_BH | -47.5% | 41.4% | 29.1% | -89.4% |
| QQQ_BH | -6.4% | 19.1% | 16.3% | -35.8% |

## Study portfolio/000's portfolio and the decision

Each rule in the 20% slice of the final portfolio, MAIN (1999-12-31 to 2026-11-27), after tax with the final liquidation:

| slice rule | CAGR after tax | max DD | Sharpe | gap to base (pts) | P(beats base) | max DD vs base (pts) | $10k after tax |
|---|---|---|---|---|---|---|---|
| BASE | 13.2% | -40.5% | 0.64 | — | — | — | 280,513 |
| A_CASH | 14.1% | -47.8% | 0.62 | +0.8 | 0.76 | -7.3 | 349,472 |
| A_SQQQ | 14.0% | -42.8% | 0.60 | +0.7 | 0.65 | -2.3 | 339,777 |
| A_TMF | 14.2% | -44.5% | 0.61 | +0.9 | 0.79 | -4.0 | 359,518 |
| A_IEF | 14.2% | -47.3% | 0.62 | +0.9 | 0.80 | -6.8 | 358,966 |
| A_SQQQ_VOL | 14.5% | -40.7% | 0.65 | +1.2 | 0.75 | -0.2 | 384,006 |
| A_SQQQ_RSI | 15.7% | -49.1% | 0.64 | +2.2 | 0.88 | -8.6 | 502,964 |
| A_FULL_SITE | 16.4% | -43.0% | 0.69 | +2.9 | 0.98 | -2.5 | 600,400 |
| A_FULL_POST | 15.2% | -48.0% | 0.66 | +1.8 | 0.93 | -7.6 | 452,816 |
| A_QQQ | 12.0% | -40.5% | 0.65 | -1.1 | 0.09 | -0.1 | 209,984 |
| A_QLD | 13.2% | -44.0% | 0.64 | -0.0 | 0.48 | -3.6 | 279,181 |
| S_CASH_UPRO | 12.6% | -44.9% | 0.59 | -0.5 | 0.18 | -4.5 | 243,103 |
| S_IEF_UPRO | 12.8% | -44.2% | 0.60 | -0.3 | 0.29 | -3.7 | 257,796 |
| S_SPXU_UPRO | 11.6% | -44.2% | 0.55 | -1.4 | 0.11 | -3.7 | 189,506 |
| S_SSO | 12.0% | -42.2% | 0.61 | -1.1 | 0.03 | -1.7 | 209,983 |
| S_SPY | 11.3% | -39.6% | 0.62 | -1.7 | 0.03 | +0.9 | 178,635 |

A_FULL_SITE adds 2.9 points a year in the post's statistic (16.4% against 13.2%, a CAGR difference of 3.2) with a Sharpe of 0.69 against 0.64, and its maximum drawdown is -43.0% against the base's -40.5%. The frozen swap rule on the three candidates, in four windows (MAIN, the legacy's cut, one session later and from 2010):

| window | candidate | P(CAGR above base) | gap (pts) | max DD vs base (pts) | rule gates | required gates | all gates | failed clauses | swap |
|---|---|---|---|---|---|---|---|---|---|
| MAIN 2000 to the end | A_FULL_SITE | 0.985 | +2.87 | -2.5 | 3 of 4 | 3 of 5 | 4 of 7 | gates, drawdown | no |
| MAIN 2000 to the end | S_IEF_UPRO | 0.287 | -0.31 | -3.7 | 1 of 4 | 1 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| MAIN 2000 to the end | A_IEF | 0.797 | +0.92 | -6.8 | 2 of 4 | 2 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | A_FULL_SITE | 0.990 | +3.01 | -2.5 | 3 of 4 | 3 of 5 | 4 of 7 | gates, drawdown | no |
| to the parity cut | S_IEF_UPRO | 0.280 | -0.33 | -3.7 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | A_IEF | 0.841 | +1.10 | -6.8 | 2 of 4 | 2 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| one session later | A_FULL_SITE | 0.990 | +3.32 | -5.9 | 3 of 4 | 3 of 5 | 4 of 7 | gates, drawdown | no |
| one session later | S_IEF_UPRO | 0.674 | +0.28 | -3.1 | 2 of 4 | 2 of 5 | 4 of 7 | p_cagr, gates, drawdown | no |
| one session later | A_IEF | 0.882 | +1.45 | -4.9 | 2 of 4 | 2 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| from 2010 | A_FULL_SITE | 1.000 | +3.94 | -6.8 | 3 of 4 | 3 of 5 | 4 of 7 | gates, drawdown | no |
| from 2010 | S_IEF_UPRO | 0.516 | +0.05 | -10.3 | 2 of 4 | 2 of 5 | 4 of 7 | p_cagr, gates, drawdown | no |
| from 2010 | A_IEF | 0.998 | +2.92 | -8.9 | 3 of 4 | 3 of 5 | 4 of 7 | gates, drawdown | no |

![The gates of the three candidates](assets/fig11-gates.png)

| candidate | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | PBO | walk-forward | DSR p at n=79 | DSR p at n=16 | DSR p at the family n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_FULL_SITE | pass | fail | pass | fail | pass | pass | fail | 0.26 | 7 of 8 | 0.682 | 0.432 | 0.998 |
| S_IEF_UPRO | pass | fail | fail | fail | fail | pass | pass | 0.26 | 3 of 8 | 0.996 | 0.977 | 1.000 |
| A_IEF | pass | fail | fail | fail | pass | pass | fail | 0.26 | 5 of 8 | 0.944 | 0.828 | 1.000 |

On MAIN **A_FULL_SITE clears the P bar (0.985) and fails two of the clauses**: the gates (3 of the rule's 4: the bootstrap fails, its interval for the Sharpe of the difference running from -0.18 to +0.91, while the PBO, the walk-forward with 7 of 8 blocks positive and the cost stress pass; the DSR, which the rule does not require, also fails) and the drawdown (2.5 points deeper than the base's, the limit is 2). S_IEF_UPRO (the minimal swap on the S&P) is below the base (-0.3 points, P = 0.29) and A_IEF adds 0.9 points with P = 0.80, so neither reaches the bar. The decision does not change in the three other windows: A_FULL_SITE gets to P = 0.99 to 1.00 and to a drawdown 2.5 to 6.8 points deeper. The bootstrap interval is the 99.9% one of `oq_tools.validation.gates`. The DSR p-value of A_FULL_SITE (small is good; the gate asks for 0.05) is 0.68 at n = 79, 0.43 at n = 16 (the legacy's count) and 0.998 at the family's n: the Sharpe of the difference does not survive the deflation at any of them, and the rule does not require it (the power of the gates is 0.0). H11 holds: **the base slice stays**.

## Robustness

Aroon less SMA200 in points a year (the post's monthly statistic) and, in brackets, P(Aroon ends ahead), on the head to head with one thing changed:

| variant | window | SPY | SSO | UPRO | QQQ | QLD | TQQQ |
|---|---|---|---|---|---|---|---|
| base (NC) | 1986-11-03 to 2026-09-30 | +1.5 (0.94) | +2.0 (0.86) | +1.7 (0.73) | +3.8 (0.99) | +6.2 (0.99) | +7.6 (0.96) |
| cost 2x | 1986-11-03 to 2026-09-30 | +1.6 (0.95) | +2.1 (0.87) | +1.8 (0.75) | +4.0 (0.99) | +6.5 (0.99) | +7.8 (0.97) |
| cost 3x | 1986-11-03 to 2026-09-30 | +1.7 (0.96) | +2.2 (0.88) | +1.9 (0.76) | +4.3 (1.00) | +6.7 (0.99) | +8.1 (0.97) |
| d plus 1 | 1986-11-03 to 2026-09-30 | +1.9 (0.99) | +2.9 (0.96) | +3.2 (0.92) | +4.4 (1.00) | +7.5 (0.99) | +9.6 (0.98) |
| raw simulation | 1986-11-03 to 2026-09-30 | +1.5 (0.94) | +2.0 (0.86) | +1.7 (0.74) | +3.8 (0.99) | +6.3 (0.99) | +7.7 (0.96) |
| entry 2003-01-02 | 2003-01-02 to 2026-09-30 | -0.1 (0.46) | -1.3 (0.28) | -3.2 (0.15) | +2.4 (0.89) | +3.7 (0.84) | +4.0 (0.77) |
| entry 2010-01-04 | 2010-01-04 to 2026-09-30 | +1.0 (0.78) | +0.7 (0.62) | -0.7 (0.43) | +4.9 (0.98) | +8.3 (0.96) | +10.7 (0.94) |
| entry 2015-01-02 | 2015-01-02 to 2026-09-30 | +1.7 (0.85) | +2.1 (0.73) | +1.1 (0.58) | +3.5 (0.90) | +5.3 (0.83) | +5.8 (0.76) |
| window 2000-2009 | 2000-01-03 to 2009-12-31 | -1.6 (0.11) | -3.5 (0.09) | -5.5 (0.09) | -1.9 (0.22) | -4.1 (0.21) | -7.1 (0.17) |
| window 2010-2019 | 2010-01-04 to 2019-12-31 | +0.6 (0.64) | +0.4 (0.56) | -0.4 (0.46) | +8.3 (1.00) | +15.6 (1.00) | +22.4 (1.00) |
| window 2020-2026 | 2020-01-02 to 2026-11-27 | +1.7 (0.79) | +1.4 (0.64) | -0.7 (0.46) | +0.1 (0.53) | -2.0 (0.39) | -5.4 (0.27) |

- **Costs and D+1.** Doubling and tripling the cost moves the gap by 0.5 point at most, upward (Aroon trades far less than the SMA200); one more session of delay widens it on the S&P trio (UPRO +1.7 to +3.2).
- **The raw simulation** (no expense ratio before launch, the legacy's convention) leaves the gaps where they were (UPRO +1.7, TQQQ +7.7) and brings the levels back to the legacy's (TQQQ Aroon 29.6%, the legacy's 29.7%, this study's 29.1%; TQQQ held 13.6%, the legacy's 13.6%). In the other windows too: 53 of the legacy's 54 head-to-head CAGR cells (NC, E1, M3 and P1) are inside the tolerance on the raw series (the exception is the SMA200 on UPRO in the ETF era, 0.5 point below), and A_FULL_SITE from 1986-07 earns 34.4% before tax with a -89.0% drawdown, the post's 34.5% and -89%. The after-tax rule cells of S1 and E1 stay 0.6 to 1.7 points below the legacy's on the raw series as well (2 of 20 inside); deferring the final sale brings E1 inside (see What changed), so there the difference is the final liquidation and not the expense ratio.
- **The entry date is the weak spot.** Entering in 2003 the gap is -0.1, -1.3 and -3.2 points on the S&P trio and +4.0 on TQQQ; entering in 2010, UPRO is -0.7 and TQQQ +10.7; entering in 2015, TQQQ +5.8 (P = 0.76).
- **By decade the sign changes.** 2000-2009 is negative on all six funds (TQQQ -7.1; P between 0.09 and 0.22), 2010-2019 is positive on the Nasdaq trio (TQQQ +22.4, P = 1.00) and 2020-2026 is negative on UPRO, QLD and TQQQ (-0.7, -2.0 and -5.4).
- **The gates and the swap rule** hold the decision under D+1 and from 2010 (the table above): no candidate swaps in any of the four windows.

## Hypotheses

| hypothesis | bar | result | verdict |
|---|---|---|---|
| H1 | R_POST CAGR within 1 pt of 40.5% and max DD within 3 pts of -85.5% | 40.5%, -85.7% | holds |
| H2 | financing takes at least 5 pts off | -8.5 pts | holds |
| H3 | Aroon above SMA200 on all 6 funds, from 1986-11 | 6 of 6 above (+1.7 to +9.1 pts) | holds |
| H4 | P(Aroon ahead) at least 0.95 on QQQ, QLD, TQQQ | QQQ 0.99, QLD 0.99, TQQQ 0.96 | holds |
| H5 | S&P 1963-87: gap below 0 and P at most 0.05 on SPY, SSO, UPRO | SPY -2.4 (P 0.03), SSO -4.6 (P 0.02), UPRO -6.9 (P 0.02) | holds |
| H6 | UPRO gap below 0 over 1968-2026 | -1.4 pts | holds |
| H7 | gap below 0 in 2003-09 on all 6 | -3.0 to -11.5 pts | holds |
| H8 | at most 50% (TQQQ) and 25% (UPRO) of cells beat the SMA200; (180, 60) is the best on TQQQ | TQQQ 43% (rank 1), UPRO 17% (rank 10) | holds |
| H9 | A_CASH beats A_SQQQ by at least 5 pts, after tax | 25.9% against 17.4%: +8.5 pts | holds |
| H10 | telltale P of Aroon at least the SMA200's at 10 and 20 years on TQQQ | 10y 0.88 / 0.83; 20y 1.00 / 1.00 | holds |
| H11 | no candidate passes the swap rule in P on MAIN | A_FULL_SITE: 3 of the rule's 4 gates, S_IEF_UPRO: 1 of the rule's 4 gates, A_IEF: 2 of the rule's 4 gates | holds |
| H12 | buy-and-hold beats Aroon on 6 of 6 and the SMA200 on 5 of 6 (UPRO the exception), 2003-26 | BH beats Aroon 6 of 6, the SMA200 5 of 6 | holds |

All twelve hold on the bars registered before the first run. Four of them hold by thin margins: H4 on TQQQ (0.96 against 0.95), H5 on SPY (P = 0.032 against 0.05), H8 (TQQQ share 43% against the 50% bar, UPRO 17% against 25%) and H10 at 20 years (1.000 against 0.996).

## Decision

**The base slice stays.** No candidate meets the swap rule: A_FULL_SITE (the page's strategy) fails the gates and the drawdown clause, S_IEF_UPRO and A_IEF fail the P bar. The one candidate worth a forward tracking with the real ETFs, as a shadow and not as money, is A_FULL_SITE (+2.9 points, P = 0.985, a drawdown 2.5 points deeper than the base's; A_IEF is 6.8 and A_CASH 7.3 points deeper), with the discount of everything below.

## What changed vs the original post

The legacy parity has 491 cells on this study's convention; 18 are not comparable (the 1986-89 era opens before the window starts), 412 of the other 473 are inside the registered tolerance and 61 are outside. The same cells were run again with the final sale deferred (the rule cells: 31, of which 21 inside) and on the raw simulation series, the legacy's convention (85 cells, 65 inside). By step:

| step | cells | within tolerance | outside |
|---|---:|---:|---:|
| replication | 48 | 48 | 0 |
| head_to_head NC | 72 | 63 | 9 |
| head_to_head E1 | 72 | 71 | 1 |
| head_to_head M3 | 36 | 31 | 5 |
| head_to_head P1 | 36 | 30 | 6 |
| eras_gap | 36 | 30 | 0 |
| eras_vs_bh | 96 | 84 | 0 |
| grid | 10 | 6 | 4 |
| rules NA | 20 | 10 | 10 |
| rules S1 | 16 | 8 | 8 |
| rules E1 | 16 | 6 | 10 |
| vs_ours S1 | 1 | 1 | 0 |
| vs_ours M3 | 1 | 1 | 0 |
| vs_ours P1 | 2 | 2 | 0 |
| portfolio_M1 | 18 | 11 | 7 |
| rules NA deferred sale | 11 | 7 | 4 |
| rules S1 deferred sale | 10 | 4 | 6 |
| rules E1 deferred sale | 10 | 10 | 0 |
| raw head_to_head NC | 18 | 18 | 0 |
| raw head_to_head E1 | 18 | 17 | 1 |
| raw head_to_head M3 | 9 | 9 | 0 |
| raw head_to_head P1 | 9 | 9 | 0 |
| raw rules NA | 11 | 10 | 1 |
| raw rules S1 | 10 | 2 | 8 |
| raw rules E1 | 10 | 0 | 10 |
| post | 11 | 10 | 1 |

| Item | Post / legacy | This study | Why |
|---|---|---|---|
| The page's claim, post's settings | 40.5%, -85.5%, US$11.5bn (the reproduction 40.52%, -85.7%, US$11.9bn) | 40.52%, -85.65%, US$11.93bn | the same logic on the same data, to the digit |
| Financing on | 32.0% | 32.0% | the same |
| Next close; the page's defaults; both | 38.6%; 38.1%; 35.3% | 38.6%; 38.1%; 35.3% | the same |
| The full strategy since 1986-07, before tax, one session later | about 34.5%, -89% | 33.9%, -89.0% (34.4% on the raw simulation) | the legs carry the stated expense ratio before launch; the legacy took the simulation as built |
| Head to head, CAGR of the leveraged funds (NC) | UPRO 17.9%, QLD 25.9%, TQQQ 29.7% | 17.4%, 25.3%, 29.1% | **expense ratio before launch**: 0.5 to 0.6 point on the funds that carry one; SPY, SSO and QQQ are inside the tolerance (SSO within 0.5 point). The raw-simulation run gives TQQQ 29.6% and puts 53 of the 54 head-to-head cells inside |
| The post's gap Aroon - SMA200 | +1.5, +1.9, +1.7; +3.7, +6.2, +7.6 | +1.5, +2.0, +1.7; +3.8, +6.2, +7.6 | within the tolerance; the CAGR difference reads larger (+1.7 to +9.1) because the statistic is a log difference |
| The S&P before 1987 (the monthly statistic) | -2.2, -4.3, -6.5 (P 0.02, 0.01, 0.01) | -2.1, -4.1, -6.2 (P 0.03, 0.02, 0.02) | the same sign and bar (the CAGR differences are -2.4, -4.6, -6.9) |
| 1968-2026, UPRO (monthly) | -1.3 | -1.2 (CAGR difference -1.4) | the same |
| The eras (Aroon - SMA200) | the legacy's era table: TQQQ -10.5 in 2003-09 and -4.7 in 2020-26 | -10.4 and -4.6 in the post's statistic (the monthly log difference inside the era); -11.5 and -6.7 as a CAGR difference | 30 of the 30 comparable era-gap cells and 84 of the 84 vs-held cells are inside the tolerance |
| The plateau of the grid | "a decent plateau around N 180-250 and band 40-60" | the six cells of that block earn 25.9% to 29.1%, all above the SMA200's 20.0%; 7 of the other 24 cells beat it | the same |
| The grid | TQQQ 43%, best (180, 60); UPRO 13%, rank 10 | TQQQ 43% and rank 1; UPRO 17% and rank 10 | 5 of 30 cells above the SMA200 on UPRO against 4 of 30, with the same rank; the SMA200 to cash on UPRO earns 15.2% here against 15.8%, a lower base that one more cell clears (the cause is the expense ratio before launch, which the raw run was not repeated on the grid to confirm) |
| The short leg | about 9 points | 8.5 points (the legacy 8.5) | after tax, with the final liquidation |
| The portfolio (A_FULL_SITE, to the cut) | +3.15 points, P 0.99, 4 of 7 gates, PBO 0.315, DSR p-value at n = 16 0.55 | +3.0, P 0.99, 4 of 7 gates, PBO 0.26, DSR p-value at n = 16 0.40 | the gates of `oq_tools.validation` are not the legacy's G1 to G7 (the legacy's DSR is on monthly differences, this study's on daily ones), and the PBO is over the 15 rules and the base; the last 12 and 3 months (+9.0% and -0.9% against +7.8% and -2.1%) and the after-tax CAGR (17.3% against 17.8%) differ with no cause isolated |
| **New here** | | the relative equity and the telltale against QQQ; the expense ratio before launch; the after-tax measure with the final liquidation; the swap rule of study trend-sleeve/004 for the three candidates; the grid after tax | |

Of the 61 cells outside the tolerance (on this study's convention):

- **Expense ratio before launch** (the head-to-head 21 and the grid 4): 0.5 to 1.0 point on the CAGRs of the leveraged funds. On the raw series 53 of the 54 head-to-head cells come inside; the exception, the SMA200 on UPRO in the ETF era (-0.50, at the edge of the tolerance), is not the ratio (UPRO is real from 2009, and the raw run gives the same -0.50). The grid was not rerun on the raw series.
- **The after-tax rule cells of NA, S1 and E1** (28): the expense ratio and the final liquidation act together. With the final sale deferred (the convention of studies return-stacking/004 to trend-sleeve/002) E1 comes entirely inside, NA goes from 10 cells outside to 4 and S1 from 8 to 6; on the raw series NA has 1 outside (QQQ_BH, an index with no ratio: the liquidation) and S1 and E1 stay outside. What is left, the Nasdaq rules of S1 (0.6 to 1.3 points below the legacy's with the sale deferred), is not isolated; the window's first session starts in the off asset here (the registered convention) and with the state carried in the legacy, which is the candidate cause.
- **The portfolio** (7): the gates are not the legacy's, and the last months and the after-tax CAGR are not isolated.
- **The full strategy before tax** (1): 33.9% against 34.5%; 34.4% on the raw series.

The era cells are all inside once they are read with the post's statistic. The legacy's forward tracking of A_FULL_SITE with the real ETFs from 2026-11-18 (`src/forward.py`), the 50/50 blend of Aroon and the SMA200, the drawdown-entry variant of the comments and the real-fund replication of the page (fewer than ten sessions) are not rebuilt.

## Conclusion / what I'd run

- **Keep the base slice** (SMA200 +-2% on the S&P into UPRO, IEF while off). No Aroon rule replaces it under the swap rule fixed before the run.
- **If I add anything, it is Aroon on the Nasdaq as a forward shadow, not a swap.** Its case is the 40-year Nasdaq edge (the higher CAGR on all six funds, P = 0.96 to 0.99 on the Nasdaq trio) and the telltale against QQQ; its problems are the S&P before 1987 (it loses), 2003-09, the entry-date dependence, a (180, 60) that sits on the top of a ridge found by looking at the same data, about a dozen state changes in 40 years behind every probability here, and a drawdown 2.5 points deeper in the portfolio. The shadow is A_FULL_SITE, tracked forward with the real ETFs, which are the only data the author and I have not seen.
- **Do not run the page's strategy as published**: the 40.5% is a model without swap financing and with execution at the signal close (32.0% with the financing, 38.6% at the next close and 35.3% for the page's defaults at the next close), and the SQQQ leg costs 8.5 points a year against cash.
- **Not shown**: the real-fund replication of the page, the Brazilian tax in BRL, the 50/50 blend and the drawdown-entry variant of the comments.

**Fund due diligence (Rule 6).** The funds the study keeps are the base slice's (UPRO, IEF) and the rest of study portfolio/000's final portfolio (RSST, JPFP, GDE), read on 2026-12-09 for studies portfolio/000 and trend-sleeve/001 (the same day) and cited here with the date of each figure; figures older than a month are marked. Study portfolio/000's search of 2026-12-09 found no net-assets figure younger than a month for RSST and GDE; for UPRO the ProShares page shows US$4.63B with no as-of date (study trend-sleeve/001).

| Fund | Role | Expense ratio | Size | Source | Risks and notes |
|---|---|---|---|---|---|
| UPRO | the "on" asset of the base slice | 0.88% net (waiver through 2027-09-30; the study deducts 0.91% before launch) | US$4.63B (the ProShares page, no as-of date; NAV of 2026-12-08); US$5.45B on 2026-09-18 (aggregator, older than a month) | [ProShares UPRO page](https://www.proshares.com/our-etfs/leveraged-and-inverse/upro), read 2026-12-09 (study trend-sleeve/001) | 3x the daily S&P 500 return: other holding periods differ materially; the swap financing is not published; it needs the leveraged-ETF permission |
| IEF | the "off" asset of the base slice | 0.15% | US$44.97B on 2026-12-08 | [iShares IEF page](https://www.ishares.com/us/products/239456/ishares-7-10-year-treasury-bond-etf), read 2026-12-09 (study trend-sleeve/001) | effective duration 6.92 years on 2026-12-07; no notice of an index, manager or fee change on 2026-12-09 |
| RSST | 30% of the final portfolio | 0.99% | US$528.93M, trailing returns as of 2026-09-09 (older than a month) | [Yahoo Finance quote](https://finance.yahoo.com/quote/RSST/), read 2026-12-09 (study portfolio/000) | young fund (2023-09-05); the listings disagree on its size; trend futures drag in equity rallies |
| JPFP | 15% of the final portfolio | 0.59% | US$142M on 2026-12-01 (aggregator) | [stockanalysis.com](https://stockanalysis.com/etf/jpfp/), read 2026-12-09 (study portfolio/000) | five months of history, so every backtest number models it as RSST |
| GDE | 35% of the final portfolio | 0.20% | US$495.95M on 2026-06-30 (the issuer's fact sheet), older than a month | [WisdomTree GDE page](https://www.wisdomtree.com/investments/etfs/capital-efficient/gde), read 2026-12-09 (study portfolio/000) | real drawdowns of -30.8% (2022) and -16.0% (2026) on monthly closes; gold futures add leverage |

## Caveats

- **In-sample, and (180, 60) was found on the data it is tested on.** The author chose 180 / 60 / 31 / 45 / 2 / 7 / 29 by looking at the same 40 years, with a search of unknown size, so the family's n is a floor of the honest count, every P is unadjusted for the selection and the DSR p-values are optimistic; the only data the author had not looked at is the S&P before 1987 (H5, H6), where the rule loses. The family's n is 1,068,761 and the power of the gates is 0.0.
- **The Aroon rules of S1 and E1 are after-tax and short.** The tax liquidation falls on the last session, so the after-tax CAGRs of the 2000 and 2010 windows are not comparable with the 1986 window's.
- **Few decisions behind every P.** Aroon changes state about a dozen times in 40 years; the paired bootstrap of the monthly difference counts months, not independent decisions, and the 20-year telltale is two independent windows.
- **The probability of ending ahead can be high on a small gap.** The P of A_FULL_SITE (0.985) is on +2.9 points with a deeper drawdown, which is why the gates and the drawdown clause exist.
- **Simulated before launch.** QLD and SSO are simulated before 2006, UPRO before 2009, TQQQ before 2010, and SQQQ, SPXU and TMF are the store's modifiers over the whole span; the stated expense ratios are taken off before launch, the swap financing is not published, and the TQQQ held shows a -100% drawdown in the simulation. The raw-simulation sensitivity brings the legacy's levels back.
- **The page is a model.** The replication reproduces the page's own funds (a synthetic 3x with a floored daily return, dynamic financing, TMF from the 30-year yield), not the real TQQQ, SQQQ and TMF; the page's data are Yahoo's, forward-filled.
- **The index closes are Yahoo's** (`^NDX`, `^GSPC`, synced on 2026-12-09); the Aroon reads the price index (no dividends), the SMA200 the total return, as the post; a revision of the vendor's history would move the state.
- **The tax is a model**: 15% of each year's realised gain in USD with the final liquidation; Law 14,754 taxes the gain in BRL and the PTAX is not in the database. Losses are not carried forward.
- **The parity** has 61 cells outside the tolerance of 473 compared (20 of 85 on the raw simulation, 10 of 31 with the sale deferred); the causes are above, and two of them (the first session of the window, the portfolio's last months) are not isolated. The 1986-89 era is not shown: the window starts in November 1986.
- **The PBO covers 16 columns** (the 15 rules and the base), not the 79 configurations, and it is the same number for the three candidates.
- **No due diligence of the other tickers.** SPY, SSO, QQQ, QLD, TQQQ, SQQQ, SPXU and TMF appear only as tested legs or as the signal's underlying; none is recommended or kept.
- **Not rebuilt**: the forward tracking of A_FULL_SITE against the base with the real ETFs, the 50/50 blend, the drawdown-entry variant of the comments, the Brazilian tax in BRL and the real-fund replication of the page.
- **Broker practicalities** (the leveraged-ETF permission, the margin) were not tested.

## Reproduce

```
uv run python studies/trend-sleeve/005-aroon-vs-sma200/src/run.py            # about two minutes, writes results/ and assets/
uv run python studies/trend-sleeve/005-aroon-vs-sma200/src/run.py --tables   # the tables again from results/summary.json
uv run pytest studies/trend-sleeve/005-aroon-vs-sma200/tests
```

The run reads the market store (`oq_data.store`: the simulated series and the Yahoo index closes) and the registered `meta.yaml`; it loads the code of studies return-stacking/004, portfolio/000, trend-sleeve/001, trend-sleeve/002, trend-sleeve/003 and trend-sleeve/004 from their files (never edited), reads the numbers it cites from their `summary.json`, takes the signals from `oq_tools.signals`, and writes nothing to the database. The page's regime machine and the legs are in `src/core.py`. The identities with the earlier studies, the cited numbers and the parity cells are in `results/summary.json`:

| identity | this study | cited | abs diff |
|---|---|---|---|
| S_base_is_017: cagr | 0.150000 | 0.150000 | 0.00e+00 |
| FINAL_base_is_015: cagr | 0.135557 | 0.135557 | 0.00e+00 |
| FINAL_base_is_015: mdd | -0.404712 | -0.404712 | 1.67e-16 |
| rules_identities | 0.0 | 0 | 0.00e+00 |
| weights_sum | 0.0 | 0 | 0.00e+00 |
| aroon_state | 0 | 0 | 0 |
| lookahead_state | 0 | 0 | 0 |
| lookahead_page | 0.0 | 0 | 0.00e+00 |

| study | key | value | source |
|---|---|---|---|
| d015 | final_cagr | 0.1356 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.cagr |
| d015 | final_mdd | -0.4047 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.max_drawdown |
| d015 | spy_cagr | 0.0811 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.cagr |
| d015 | spy_mdd | -0.5514 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.max_drawdown |

## References

- Chande, T., the Aroon indicator (1995).
- The page: letftest.com/ndx-aroon, and the post it came from (r/TQQQ 1xz009p); the post of this study, r/LETFs 1xzzzcm.
- Bailey and Lopez de Prado, the probability of backtest overfitting and the deflated Sharpe ratio; Politis and Romano, the stationary bootstrap.
- Studies foundation/002, return-stacking/004, trend-sleeve/000, portfolio/000, trend-sleeve/001, trend-sleeve/002, trend-sleeve/003 and trend-sleeve/004 of this repository; the legacy study `etf/ndx-aroon-letf`.

<!-- validation: the independent Opus validator gave `keep-draft` in both rounds (2026-12-09). Round 1: the era CAGR dropped the first session of each era (fixed in e673d81, with the era statistic read as the post's), the 8.6 points of the financing (8.5), the gate count of the frozen rule (4 gates, not 5), the DSR p-value read as a probability, the causes of the parity cells, the P1 attribution. Round 2: the cause of the after-tax S1 and E1 cells (isolated afterwards with the final sale deferred), S1 numbers quoted from the NA window, the legacy's DSR label, the ranges of the 18 cells, two cells wrongly assigned to the expense ratio, the 2.9 points labelled as the log statistic, the after-tax gap shown as a CAGR difference, the post's 2003 bottoms, the thin margins of H4, H5, H8 and H10, the floor wording of the n, the UPRO size line of the due diligence, the PBO label of fig11 and the first session of `era_log_gap`; all were corrected in this same commit, and the limit of two rounds means the corrections were not validated again. Publish after a third read confirms them, and after the forward tracking has data (the real-ETF replication is not rebuilt). -->
