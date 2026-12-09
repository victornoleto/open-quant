---
title: "Return stacking, part 2: leveraged sleeves, the 15% tax, and how the SMA200 ±2% rule was picked without overfitting it, 2000-2026"
slug: return-stacking/004-return-stacking-part2
date: 2026-12-08
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1xh5d0i/return_stacking_backtest_part_2_exus_leveraged/
  id: 1xh5d0i
  date: 2026-10-27
series: return-stacking
asset_class: [us-equity, letf, treasuries, gold, managed-futures]
topics: [return-stacking, leveraged-sleeve, moving-average, overfitting, tax, relative-drawdown]
related: [static-leverage/003-return-stacking-10626-mixes, static-leverage/004-ex-us-rolling-windows, return-stacking/000-return-stacked-core]
---

# Return stacking, part 2: leveraged sleeves, the 15% tax, and how the SMA200 ±2% rule was picked without overfitting it, 2000-2026

**TL;DR**

- The sleeve rule born here is **SMA200 ±2% → UPRO / IEF**: 20% of the portfolio RSST 40 / GDE 40 / sleeve 20 sits in UPRO while SPY's close is above 1.02 times its 200-day average, in IEF once it closes at or below 0.98 times, and keeps its last state in between (the full rule is in the table under "The sleeve rule"). From 1999-12-31 to 2026-11-27 the portfolio makes 13.71% a year after the Brazilian 15% tax (14.83% before) with a maximum drawdown of -40.6%, against SPY's 8.11% and -55.1%, and ends at 2.06 times SPY's wealth across the rolling windows. H8 passes.
- **Two of the eight registered bars fail and are reported as they came out.** H1 expected the probability of backtest overfitting (PBO) of the ten step-11 portfolios to be at least 0.5 on excess returns over cash; it is 0.337 (the post's reading, on excess over SPY, gives 0.992, as the post did). H2 expected no mix to beat SPY with a 2-point drawdown margin in more than 10% of the windows from 2010; the 40/35/25 return-stacked core (ZMIX) does so in 37.9%, the other four in 1.5% to 2.9%.
- **SMA200 ±2% tops 128 settings by neighbourhood score** (17.1%, SMA/EMA × 8 lookbacks × 8 bands on the UPRO slice alone, 1928-2026; SMA250 ±2% is 0.005 points behind, a tie) and has 1.5 switches a year against 5.5 for the plain SMA200. The EMA125 ±5% band that wins 2000-2026 makes 14.3% in 1928-1999 against 18.3% for SMA200 (H4 passes), the sign of an overfit band.
- Sending the sleeve into the rest of the portfolio when the signal is off, instead of an off asset, makes the maximum drawdown 6.3 to 6.9 points deeper for every signal (H5 passes); the 15% tax costs 0.77 to 1.03 points a year in every mix, and the rotation costs 0.22 points more than the median fixed mix (H3 passes). IEF beats T-bills as the off asset by 1.2 points a year on the slice alone and 0.3 after tax in the portfolio (H7 passes).
- The required gates are not met: the deflated Sharpe at the family's n of 162 has p = 0.138, the last 12 months (-0.09%) fail the out-of-sample block and the last 3 months (-16.0%) fail the forward stress. Everything from 2000 is in-sample, most of it is simulated, and the "beat SPY and fall less" lens after 2010 rests on one crash.

## Why

Post #14 on r/LETFs (2026-10-27) is the second of a four-post series on return stacking. It takes the five funds of part 1 (study static-leverage/003: RSST, GDE, ZROZ, AVUV, SPMO) and asks whether a leveraged ETF in the 20% satellite does better than the factors, how fragile "beat SPY and fall less than SPY" is, what the 15% tax costs, and how a moving-average signal can be chosen without fitting it to 2000-2026. It is also where the rule that the rest of the series uses was fixed: SMA200 with a ±2% band, UPRO when on and, in the post, T-bills when off (IEF from the final-portfolio post; both are run here).

Eight hypotheses (H1 to H8) with bars were registered in `meta.yaml` before the first run, in family `leveraged-sleeve-signal` with 162 configurations looked at (the ledger row is in `studies/TRIALS.csv`). They are tests of the rebuild: the bars were set after reading the post, so a pass confirms the rebuild and a fail is information about the post.

Step 10 of the post (ex-US variants) is study static-leverage/004. The bootstrap and the 1972-1999 checks of step 9 that need the part-1 machinery are in study static-leverage/003; this study rebuilds the rest of step 9 as a sanity check.

## Data & method

- **Data**: the total-return series of the market store, read through `oq_data.store` and `oq_tools.core.backtest.load_prices`. Funds are their real series from launch, spliced by returns onto the simulation that stands for them before (RSST: RSSTSIM, study return-stacking/000; GDE: GDESIM; UPRO: UPROSIM less 0.91% a year before 2009-06-26, since the simulation carries no fee; IEF: the fund from the start of its series in July 2002, IEFSIM less 0.15% a year before). The base day is 1999-12-31 and the last session is 2026-11-27 (6,768 sessions); the post ends on 2026-09-30, so a parity run on the post's own window is kept next to the base run.
- **The slice alone** (steps 15 and 16) runs over 1928-2026 on SPYSIM and UPRO built from it, vectorised, with a 5 bps cost on each leg; T-bills is the off asset there, as in the post. The IEF variant starts in 1962, when the series does.
- **Execution of the sleeve**: the signal is read at the close of t, the switch is made at the close of t+1, and the new asset earns from t+2. Every trade costs 5 bps a side. The portfolio goes back to target at the last close of each month and on switch days.
- **Taxes**: the Brazilian rule of a flat 15% on the net gain realised in each calendar year, paid on the first trading day of the next year, with the final sale deferred. `oq_tools.core.sim.simulate` runs it with average cost per asset; the "after tax" curve is the `net` one, and SPY is buy-and-hold with no tax.
- **Rolling lens**: windows start at every month-end, horizons 3, 5, 10, 15 and 20 years, weighted by length. "Beat SPY and fall less" compares the ending wealth and the maximum drawdown of the mix and of SPY inside the same window, optionally with a margin on the drawdown.
- **Statistics**: a stationary bootstrap (2,000 paths; a mean block of 252 days for the drawdown, 12 months for the CAGR), the PBO by combinatorially symmetric cross-validation with 10 blocks on monthly returns in excess of cash (and, for the post's reading, in excess of SPY), and the five required gates plus the PBO and the deflated Sharpe of `oq_tools.validation`.
- **Expense ratios** are taken from launch, and before it only where the simulation does not already carry them:

| fund | overlap from | correlation | CAGR gap | identical | ER deducted before launch (% a year) |
|---|---|---|---|---|---:|
| GDE | 2022-03-18 | 0.99362 | -0.00076 | False | 0.0 |
| ZROZ | 2009-11-05 | 0.99976 | 0.00011 | False | 0.0 |
| AVUV | 2019-09-27 | 0.97207 | -0.03043 | False | 0.0 |
| UPRO | 2009-06-26 | 1.00000 | 0.00001 | True | 0.91 |
| SSO | 2006-06-22 | 0.99973 | 0.00014 | False | 0.0 |
| TMF | 2009-04-17 | 0.99984 | -0.00094 | False | 0.0 |
| TQQQ | 2010-02-12 | 1.00000 | -0.00000 | True | 0.82 |
| TECL | 2008-12-31 | 0.99937 | 0.00712 | False | 0.94 |
| IEF | 2002-07-29 | 1.00000 | -0.00000 | True | 0.15 |

The parity run compares 358 cells against the numbers printed in the post: 326 are inside the tolerance and 32 are outside. They are listed under "What changed vs the original post". The tolerance is the registered one (`meta.yaml`: CAGR 0.3 points, Sharpe 0.03, volatility 0.5 points, drawdown 2 points, shares 5 points, switches 0.5 a year) for the headline cells; the average CAGRs of the slice alone and the Covid drops of step 12 (105 cells) use 1 point, the wealth ratios 0.05, the PBO 0.2, the correlation 0.1, and a few others (the SCV phases, the drawdowns by era, the odds, the $10,000 end value, the worst shortfall) have their own, all set in the code and not registered (the column `tolerance` of `results/parity.csv` has each one). With the registered 0.3 points, 25 of the slice cells would be outside: the rebuilt slice runs 0.3 to 0.6 points below the post's on the post's own window.

| step | cells | within the tolerance | outside |
|---|---:|---:|---:|
| 9 | 27 | 27 | 0 |
| 11 | 26 | 14 | 12 |
| 12 | 33 | 33 | 0 |
| 13 | 2 | 1 | 1 |
| 14 | 55 | 46 | 9 |
| 15 | 120 | 120 | 0 |
| 16 | 86 | 78 | 8 |
| final | 9 | 7 | 2 |
| all | 358 | 326 | 32 |

### The sleeve rule

| Item | Rule |
|---|---|
| Name | SMA200 ±2% → UPRO / IEF |
| Signal | SPY total-return close (SPYSIM) against the simple average of its last 200 closes, today included, computed on the full history |
| Band | on when the close is above 1.02 × SMA200; off when it is at or below 0.98 × SMA200; the last state in between; off during the 200-day warm-up |
| Asset when on | UPRO |
| Asset when off | IEF (the post used T-bills; both are run, H7) |
| Execution | signal at the close of t; the whole sleeve switches at the close of t+1; 5 bps a side on each leg; the new asset earns from t+2 |
| Weight | 20% of the portfolio RSST 40 / GDE 40 / sleeve 20 |
| Rebalancing | the portfolio back to target at the close of the last session of each month, and on switch days |

## Step 9: quick checks from the comments

The post's first answers are rebuilt as a check on the data before the new steps. The 27 parity cells are inside the tolerance (the 2010-2019 range of the mixes is not a cell: the post gives 14.4% to 16.8%, here the five named mixes of study static-leverage/003 give 14.4% to 14.9%; the post's set probably included a UPRO mix, which this rebuild does not run, and the cause was not isolated):

| phase | SCV | QQQ | SPY |
|---|---|---|---|
| Dot-com boom (Dec 94 - Mar 00), per year | 18.2% | 61.5% | 28.3% |
| Dot-com crash (Mar 00 - Oct 02), total | -8.1% | -82.9% | -47.4% |
| FAANG (2013-2021), per year | 14.3% | 23.4% | 16.6% |
| 2022, total | -4.9% | -32.6% | -18.1% |
| AI (2023 - May 26), per year | 16.9% | 35.6% | 23.8% |
| 2000 - May 26, per year | 11.5% | 8.9% | 8.4% |

| portfolio | CAGR | Max DD | Sharpe |
|---|---|---|---|
| 50 RSST / 25 UPRO / 25 ZROZ | 11.3% | -58% | 0.54 |
| SPY | 8.3% | -55% | 0.48 |

| window | SPY | mixes (min - max) |
|---|---|---|
| 2000-2019 | 6.1% | 10.8% - 11.6% |
| 2010-2019 | 13.5% | 14.4% - 14.9% |
| 10-year windows ending by 2019 (121), NOB | — | beat SPY in 100% |
| 10-year windows ending by 2019 (121), EVEN | — | beat SPY in 100% |
| 10-year windows ending by 2019 (121), HALF | — | beat SPY in 100% |
| 10-year windows ending by 2019 (121), R40G60 | — | beat SPY in 100% |

The bootstrap odds of a drawdown worse than SPY's for this mix (the post's 85%) and the 1972-1999 run belong to study static-leverage/003.

## Step 11: a leveraged ETF in place of the factors

RSST 40 / GDE 40 and a 20% satellite: AVUV 10 / SPMO 10 (the reference), or UPRO, TQQQ or TECL fixed, or switched by SMA200 into T-bills or into the unleveraged index. Before tax, 5 bps a side, 1999-12-31 to 2026-11-27; the odds are the bootstrap probability, at half the diversifiers' premium, that the maximum drawdown is worse than SPY's:

| portfolio (RSST 40 / GDE 40 / 20% of ...) | x SPY | CAGR | Max DD | 2000-02 depth | odds of a worse DD than SPY | Sharpe |
|---|---|---|---|---|---|---|
| AVUV 10 / SPMO 10 (reference) | 1.83 | 13.4% | -46% | -31% | 18% | 0.62 |
| UPRO, fixed | 2.06 | 13.1% | -64% | -55% | 100% | 0.52 |
| TQQQ, fixed | 2.78 | 13.2% | -77% | -77% | 100% | 0.50 |
| TECL, fixed | 2.61 | 13.4% | -75% | -75% | 100% | 0.50 |
| UPRO, SMA200 -> T-bills | 2.04 | 13.6% | -43% | -35% | 26% | 0.60 |
| TQQQ, SMA200 -> T-bills | 2.46 | 14.6% | -46% | -46% | 44% | 0.60 |
| TECL, SMA200 -> T-bills | 2.34 | 14.5% | -45% | -44% | 48% | 0.60 |
| UPRO, SMA200 -> SPY | 2.12 | 13.7% | -49% | -42% | 45% | 0.58 |
| TQQQ, SMA200 -> QQQ | 2.64 | 14.5% | -57% | -57% | 69% | 0.58 |
| TECL, SMA200 -> XLK | 2.50 | 14.4% | -56% | -56% | 69% | 0.58 |

![Step 11: maximum drawdown of the ten portfolios](assets/fig02-step11-drawdown.png)

UPRO switched into T-bills has a maximum drawdown 20.96 points shallower than fixed UPRO (-42.7% against -63.7%) and 3.5 points shallower than the reference, so the first two parts of H1 hold. The third does not: the PBO of the ten portfolios on monthly returns in excess of cash is 0.337, below the registered 0.5, so on this reading the ranking of the ten is not pure noise. On excess over SPY, which is how the post measured it, it is 0.992 (the post's 0.99): the ten portfolios barely differ in how they beat SPY, and which one is first is arbitrary. H1 fails on the registered bar and the bar is not changed.

Fixed TQQQ and TECL at 20% take the whole portfolio to -77% and -75%, and the SMA brings them to -46% and -45%. Switching into the index instead of T-bills keeps the drawdown 6 to 11 points deeper.

## Step 12: beat SPY and fall less, in the same window

| mix | CAGR / max DD | beat and fell less: all | half premium | 2010+ | 2010+, 2 pp margin | before 2010, 5 pp margin |
|---|---|---|---|---|---|---|
| 40 RSST / 40 GDE / 20 UPRO, SMA200 -> T-bills | 13.6% / -43% | 93% | 92% | 88% | 2% | 90% |
| 25 RSST / 30 GDE / 21 ZROZ / 24 SSO | 11.8% / -47% | 93% | 88% | 86% | 3% | 88% |
| 40 RSST / 30 GDE / 20 ZROZ / 10 UPRO | 12.3% / -45% | 93% | 86% | 86% | 3% | 91% |
| 40 RSST / 35 GDE / 25 ZROZ | 12.1% / -32% | 84% | 73% | 39% | 38% | 94% |
| 50 RSST / 30 GDE / 20 AVUV | 13.0% / -47% | 75% | 74% | 4% | 1% | 86% |

This table is before tax (the after-tax shares are in steps 14 to 16). The share depends on how much margin the drawdown must beat SPY's by. From 2010 on, by the margin required:

| mix | 0 pp | 0.5 pp | 1 pp | 1.5 pp | 2 pp | 3 pp | 5 pp |
|---|---|---|---|---|---|---|---|
| 40 RSST / 40 GDE / 20 UPRO, SMA200 -> T-bills | 88% | 86% | 85% | 2% | 2% | 0% | 0% |
| 40 RSST / 40 GDE / 20 UPRO, SMA200 +-2% -> T-bills | 4% | 4% | 4% | 1% | 1% | 0% | 0% |
| 25 RSST / 30 GDE / 21 ZROZ / 24 SSO | 86% | 86% | 86% | 3% | 3% | 3% | 2% |
| 40 RSST / 40 GDE / 20 SPMO | 89% | 6% | 6% | 5% | 4% | 1% | 0% |
| 50 RSST / 30 GDE / 20 AVUV | 4% | 2% | 1% | 1% | 1% | 1% | 1% |
| 40 RSST / 40 GDE / 10 UPRO / 10 ZROZ | 2% | 2% | 2% | 2% | 2% | 2% | 0% |
| 40 RSST / 40 GDE / 20 SSO | 0% | 0% | 0% | 0% | 0% | 0% | 0% |

![Share of windows from 2010 that beat SPY and fall less, by required margin](assets/fig03-beat-and-fell-less-margin.png)

Before 2010 the edge is wide: at 5 points of margin the UPRO mix with the plain SMA200 still holds 89.6% of the windows. From 2010, one threshold decides almost everything: the Covid crash, in which SPY fell 33.7% peak to trough.

| portfolio | Covid peak to trough |
|---|---|
| 25 RSST / 30 GDE / 21 ZROZ / 24 SSO | -32.3% |
| 40 RSST / 40 GDE / 20 UPRO, SMA200 -> T-bills | -32.5% |
| 40 RSST / 40 GDE / 20 SPMO | -33.6% |
| SPY | -33.7% |
| 40 RSST / 40 GDE / 20 UPRO, SMA200 +-2% -> T-bills | -34.0% |
| 40 RSST / 40 GDE / 10 UPRO / 10 ZROZ | -35.3% |
| 50 RSST / 30 GDE / 20 AVUV | -36.9% |
| 40 RSST / 40 GDE / 20 SSO | -39.6% |

![The Covid crash, peak to trough](assets/fig04-covid.png)

Of the five mixes of H2 (UPRO with SMA200, SSO 21, ZUPRO 10, ZMIX and NOB), four are below 3% at a 2-point margin from 2010; ZMIX, the bond-heavy core with the shallowest drawdown, holds 37.9%. H2 expected all five below 10%, so it fails on ZMIX. The point stands for the rest: "falls less than SPY" after 2010 means "ties with SPY in Covid".

## Step 13: the other stacked trend funds

| fund | first session | weeks | weekly correlation of the trend leg with RSST's | first 22 weeks |
|---|---|---:|---|---|
| MATE | 2025-12-18 | 50 | 0.79 | — |
| JPFP | 2026-05-29 | 27 | 0.65 | 0.44 |
| CTAP | 2025-12-10 | 51 | 0.49 | — |
| SPXP | 2026-10-08 | 8 | 0.56 | — |

MATE's trend leg has a weekly correlation of 0.79 with RSST's over 50 weeks (the post: 0.75), which makes it a second RSST. CTAP (0.49) is a swap on a fund that stopped following trends (not rebuilt: the holdings and the Brent correlation come from the fund documents the post read). JPFP and SPXP are too young: JPFP's first 22 weeks give a correlation of 0.44 (the post: 0.24; outside the tolerance of 0.10, but 22 weekly points cannot tell them apart). RSST stays the only trend fund of the portfolio.

## Step 14: the 15% tax in six mixes

| mix | CAGR before -> after tax | tax cost (pp/yr) | Max DD | x SPY | x SPY at half premium | worst shortfall | ends ahead | beat and fell less: all / 2010+ |
|---|---|---|---|---|---|---|---|---|
| 40 RSST / 40 GDE / 20 SSO | 12.9% -> 12.1% | 0.80 | -56% | 1.70 | 1.32 | -14% | 94% | 2% / 0% |
| 40 RSST / 40 GDE / 10 UPRO / 10 ZROZ | 13.0% -> 12.0% | 0.92 | -51% | 1.69 | 1.28 | -16% | 91% | 75% / 2% |
| 40 RSST / 40 GDE / 20 SPMO | 13.4% -> 12.6% | 0.77 | -46% | 1.69 | 1.25 | -19% | 89% | 93% / 87% |
| 25 RSST / 30 GDE / 21 ZROZ / 24 SSO | 11.8% -> 10.9% | 0.95 | -49% | 1.49 | 1.19 | -19% | 84% | 90% / 70% |
| 50 RSST / 30 GDE / 20 AVUV | 13.0% -> 12.2% | 0.78 | -48% | 1.52 | 1.16 | -21% | 82% | 75% / 4% |
| 40 RSST / 40 GDE / 20 UPRO, SMA200 -> T-bills | 13.6% -> 12.5% | 1.03 | -43% | 1.77 | 1.38 | -19% | 90% | 92% / 84% |
| SPY | 8.1% (no tax) | — | -55% | 1.00 | — | — | — | — |

The tax costs 0.77 to 1.03 points a year in every mix, of which the monthly rebalance explains about a quarter in the final portfolio (a yearly rebalance costs 0.85 points against 1.11 for the monthly one; the rest was not isolated), and the rotation costs 0.22 points more than the median fixed mix (0.80). Tax does reorder the top: before tax UPRO with SMA200 is first (13.6%) and SPMO 20 second (13.4%); after tax SPMO 20 (12.6%) edges ahead of it (12.5%). The PBO of the six is 0.31 on excess over cash (on that reading the ranking is not pure noise) and 0.72 on excess over SPY (the post: 0.73), where the ordering of the six is unstable. H3 passes.

## Step 15: SMA or EMA, with and without a band

In the portfolio, after tax, with the sleeve in T-bills when off:

| signal | CAGR after tax | Max DD | switches/yr | beat and fell less: all / half / 2010+ | risk off into the portfolio: CAGR / Max DD | Max DD deeper by (pp) |
|---|---|---|---|---|---|---|
| SMA200 | 12.5% | -43% | 6.6 | 92% / 89% / 84% | 12.5% / -50% | 6.8 |
| SMA200 +-5% | 13.2% | -41% | 0.7 | 74% / 74% / 2% | 13.4% / -48% | 6.6 |
| EMA125 | 12.2% | -43% | 11.3 | 92% / 89% / 84% | 11.9% / -50% | 6.9 |
| EMA125 +-5% | 13.7% | -41% | 0.9 | 93% / 91% / 87% | 13.8% / -47% | 6.3 |

The post's registered test of EMA125 ±5% (bootstrap odds of a higher CAGR than SMA200, 96%; PBO of the four signals, 0.36) gives 97.8% and 0.226 here. The band wins in the portfolio, but the portfolio is 2000-2026. On the UPRO slice alone, over every rolling window of 1 to 30 years from 1928 to 2026 (average CAGR of the windows):

| horizon (years) | 1 | 3 | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|---|---|
| SMA200 | 26.2% | 18.3% | 17.2% | 16.8% | 16.8% | 16.7% | 16.7% | 16.4% |
| EMA125 | 26.5% | 18.7% | 17.5% | 16.9% | 17.1% | 16.9% | 16.9% | 17.0% |
| SMA200 +-5% | 24.5% | 17.0% | 15.9% | 15.6% | 15.8% | 15.8% | 15.8% | 15.5% |
| EMA125 +-5% | 25.7% | 17.9% | 16.4% | 15.8% | 16.0% | 16.0% | 16.1% | 15.9% |
| UPRO | 27.6% | 14.6% | 12.9% | 12.3% | 12.3% | 11.9% | 11.8% | 11.7% |
| SPY | 12.1% | 10.6% | 10.6% | 10.7% | 10.8% | 10.8% | 11.0% | 11.1% |

By era (CAGR / maximum drawdown of the slice alone):

| era | SMA200 | EMA125 | SMA200 +-5% | EMA125 +-5% | UPRO | SPY |
|---|---|---|---|---|---|---|
| 1928-1962 | 24.1% / -90% | 22.7% / -86% | 15.0% / -95% | 13.8% / -94% | 6.5% / -100% | 9.1% / -84% |
| 1962-1999 | 13.1% / -80% | 16.5% / -63% | 14.1% / -78% | 14.8% / -82% | 11.8% / -92% | 12.7% / -45% |
| 1928-1999 | 18.3% / -90% | 19.5% / -86% | 14.5% / -95% | 14.3% / -94% | 9.2% / -100% | 10.9% / -84% |
| 2000-2026 | 10.8% / -58% | 9.8% / -78% | 13.9% / -54% | 16.9% / -53% | 5.4% / -98% | 8.1% / -55% |

The EMA125 ±5% band wins in 2000-2026 (16.9% against 10.8% for the plain SMA200) and loses in 1928-1999 (14.3% against 18.3%). The bar of H4 (the EMA125 ±5% below the SMA200 in 1928-1999) passes, but the loss comes from 1928-1962: in 1962-1999 the band wins too (14.8% against 13.1%). Sliding a 10-year window one month at a time, the band wins 4.2% of the 10-year windows that start before 1972 (529 windows) and 96.5% of those that start from 1972 (539): the pattern of a regime, not of noise, and the 1928-2026 average that chooses the rule gives about half of its weight to the windows before 1972:

![The 10-year CAGR of EMA125 ±5% minus SMA200 by window start](assets/fig07-band-gap-by-start.png)

| horizon (years) | windows | EMA125 +-5% beats SMA200, CAGR | EMA125 +-5% beats SMA200, max DD | EMA125 beats SMA200, CAGR |
|---|---:|---|---|---|
| 1 | 1176 | 51% | 42% | 49% |
| 3 | 1152 | 51% | 46% | 56% |
| 5 | 1128 | 49% | 47% | 57% |
| 10 | 1068 | 51% | 47% | 57% |
| 15 | 1008 | 55% | 45% | 59% |
| 20 | 948 | 56% | 38% | 49% |
| 25 | 888 | 55% | 30% | 50% |
| 30 | 828 | 52% | 25% | 52% |

The band has the shallower maximum drawdown in fewer than half of the windows at every horizon, and wins the CAGR in 49% to 56% of the windows, a share that hides the regime split above.

When the sleeve goes into the rest of the portfolio instead of T-bills, the maximum drawdown is deeper by 6.3 to 6.9 points for every signal (H5, bar 3 points; the after-tax CAGR moves by -0.3 to +0.2 points, so at most 0.2 points are gained for the extra drawdown):

![Drawdown with risk off into T-bills and into RSST / GDE](assets/fig05-risk-off-drawdown.png)

## Step 16: picking the signal without overfitting it

The rules, registered in `meta.yaml` before the run but after reading the post (which calls the 1928-2026 test and the grid exploratory): judge a setting by its neighbourhood (its average 10-year CAGR averaged with its neighbours, one lookback step and one band step either way, diagonals included, so up to eight), test on 1928-2026, which includes the 1928-1999 that the portfolio tests never used, look at both eras, and take fewer switches on a tie. The grid has 128 settings, SMA and EMA × lookbacks of 50, 75, 100, 125, 150, 175, 200 and 250 days × bands of 0, 1, 2, 3, 4, 5, 7.5 and 10%.

![The SMA grid](assets/fig08-grid-sma.png)

![The EMA grid](assets/fig09-grid-ema.png)

The five best settings by neighbourhood score:

| setting | neighbourhood score | average 10y CAGR | 1928-1999 | 2000-2026 | switches/yr |
|---|---|---|---|---|---|
| SMA200 +-2% | 17.1% | 17.6% | 17.9% | 15.4% | 1.5 |
| SMA250 +-2% | 17.1% | 16.7% | 15.9% | 12.8% | 1.3 |
| SMA175 +-2% | 16.9% | 17.3% | 16.8% | 12.8% | 1.7 |
| SMA250 +-1% | 16.9% | 17.3% | 16.5% | 14.0% | 1.9 |
| SMA175 +-3% | 16.8% | 17.6% | 17.1% | 15.3% | 1.3 |

SMA200 ±2% has the best score (17.082%), and H6 passes: it is an SMA with a lookback inside 150 to 250 days and a band of at most 3%; its 10-year average CAGR is 0.8 points above the plain SMA200's (bar: within 1 point) and its switches are 26.6% of the plain SMA's (bar: at most half). The best EMA neighbourhood is 15.5%. SMA250 ±2% scores 17.077%, 0.005 points behind, and on the post's own window the order reverses (17.7279% for SMA250 ±2% against 17.7276% for SMA200 ±2%): this is a tie, not a win. The rule "fewer switches on a tie" would pick SMA250 (1.28 switches a year against 1.47); 200 is kept because it is the standard lookback that others chose before this data was seen (Faber's 10-month rule; Gayed and Bilello's 200-day), the same reasoning the post gives. "Both eras" is shown as columns of the table but was not applied as a filter (H6 does not use it). The PBO of the 128 settings on the slice alone is 0.543 (16 blocks, the slice's gate): picking the best of them is partly picking noise, which is why the rule is a convention checked by its neighbourhood and not a discovery.

By band width, on SMA200:

| band | average 10y CAGR | 1928-1999 | 2000-2026 | switches/yr |
|---|---|---|---|---|
| +-0% | 16.8% | 18.3% | 10.8% | 5.5 |
| +-1% | 17.6% | 18.7% | 12.1% | 2.3 |
| +-2% | 17.6% | 17.9% | 15.4% | 1.5 |
| +-3% | 16.9% | 16.6% | 15.1% | 1.1 |
| +-4% | 16.6% | 16.2% | 16.5% | 0.9 |
| +-5% | 15.6% | 14.5% | 13.9% | 0.8 |
| +-7.5% | 15.4% | 14.5% | 12.4% | 0.6 |
| +-10% | 13.7% | 13.6% | 7.5% | 0.4 |

![The SMA200 band curve](assets/fig10-band-curve.png)

A band of ±1% to ±3% cuts the switches from 5.5 to 1.1 to 2.3 a year at no cost on the 1928-2026 average; from ±5% up it starts to cost, and the 2000-2026 column alone peaks at ±4% (16.5%), so a band chosen on 2000-2026 alone would sit near ±4%, not at ±2%. Two other ways of cutting whipsaws, tested on the slice alone:

| filter (slice alone) | average 10y CAGR | 1928-1999 | 2000-2026 | switches/yr |
|---|---|---|---|---|
| SMA200, 3 closes in a row | 18.4% | 18.4% | 14.6% | 2.5 |
| SMA200, month-end check only | 15.9% | 14.2% | 14.0% | 1.4 |

Three closes in a row has the highest average 10-year CAGR of everything tested (18.4%), with k = 3 only, so it has no neighbourhood to judge; the month-end check loses 4.1 points in 1928-1999 against the daily SMA200.

The eight signals in the portfolio, after tax:

| signal | switches/yr | CAGR after tax | Max DD | x SPY | beat and fell less: all / 2010+ | Covid |
|---|---|---|---|---|---|---|
| SMA200 | 6.6 | 12.5% | -43% | 1.77 | 92% / 84% | -32.5% |
| SMA200 +-1% | 3.1 | 12.8% | -43% | 1.85 | 75% / 5% | -37.3% |
| SMA200 +-2% | 1.5 | 13.4% | -42% | 1.98 | 75% / 4% | -34.0% |
| SMA200 +-3% | 1.0 | 13.3% | -40% | 1.97 | 75% / 4% | -35.2% |
| SMA200 +-5% | 0.7 | 13.2% | -41% | 1.91 | 74% / 2% | -35.2% |
| EMA125 +-5% | 0.9 | 13.7% | -41% | 2.04 | 93% / 87% | -33.6% |
| SMA200, 3 closes in a row | 2.7 | 13.3% | -43% | 1.91 | 75% / 4% | -35.2% |
| SMA200, month-end check only | 1.3 | 13.1% | -40% | 1.93 | 91% / 83% | -31.9% |

EMA125 ±5% still tops this table, and this table is 2000-2026: the grid on 1928-2026 is the one that chooses. Every SMA band falls a little more than SPY in Covid (SMA200 ±2%: -34.0% against -33.7%), which is enough to take "beat and fall less after 2010" from 84% to 4%, the knife edge of step 12.

## The final rule

| portfolio | CAGR before -> after tax | Max DD after tax | Sharpe | x SPY | ends ahead | beat and fell less: all / 2010+ | switches/yr | Covid | $10,000 ends at |
|---|---|---|---|---|---|---|---|---|---|
| 40 RSST / 40 GDE / 20 sleeve (SMA200 +-2% -> UPRO / IEF) | 14.8% -> 13.7% | -40.6% | 0.60 | 2.06 | 92% | 75% / 4% | 1.52 | -33.9% | 317,426 |
| the same, exit into T-bills | 14.5% -> 13.4% | -41.8% | 0.59 | 1.98 | 91% | 75% / 4% | 1.52 | -34.0% | 294,071 |
| SPY | 8.1% (no tax) | -55.1% | 0.40 | 1.00 | — | — | — | — | 81,436 |

![Growth of 1 after tax](assets/fig01-growth-after-tax.png)

The sleeve rule keeps UPRO on 74.7% of the sessions and switches 41 times in 26.9 years (1.52 a year). After tax, the 10,000 at the start end at 317,426 against 81,436 for SPY, with a worst point of -16.4% against SPY inside any window and 91.6% of the windows ending ahead of it.

The off asset, on the slice alone from 1962 and in the portfolio:

| setting | exit | CAGR | Max DD | 1962-1999 CAGR | 2000-2026 CAGR |
|---|---|---|---|---|---|
| slice alone, 1962-01-02 to the end, before tax | IEF | 15.6% | -79% | 14.5% | 17.1% |
| slice alone, 1962-01-02 to the end, before tax | T-bills | 14.3% | -81% | 13.6% | 15.4% |
| portfolio 40 / 40 / 20, 1999-12-31 to the end, after tax | IEF | 13.7% | -41% | — | — |
| portfolio 40 / 40 / 20, 1999-12-31 to the end, after tax | T-bills | 13.4% | -42% | — | — |

IEF adds 1.2 points a year on the slice alone (T-bills: 14.3%, IEF: 15.6%) and 0.3 in the portfolio, and makes the portfolio's maximum drawdown 1.2 points shallower (H7 passes: the CAGR gap is not negative, the drawdown is not worse by more than 1 point, and the slice gap is not negative). The price is duration: in calendar 2022 the portfolio loses 18.9% with IEF against 17.0% with T-bills, while IEF is better in the dot-com (-30.9% against -33.6%) and the GFC (-37.7% against -39.0%) stress periods.

![The slice alone, exit into IEF against T-bills](assets/fig11-exit-asset.png)

![CAGR of the UPRO slice by era and signal](assets/fig06-era-cagr.png)

The post's correction note says its SMA started counting on 1999-12-31, so the sleeve sat in T-bills at the start and avoided the first leg of the dot-com crash (in the rebuild of the panel-only line it first turns on at 2002-03-11). Computed on the full history, as here, the line on the post's own window falls from 14.40% to 14.10% after tax, with the same -41.8% drawdown:

| signal | CAGR after tax | Max DD | x SPY | first session on |
|---|---|---|---|---|
| computed on the panel only (the post's) | 14.40% | -41.8% | 2.00 | 2002-03-11 |
| computed on SPYSIM's full history | 14.10% | -41.8% | 1.99 | 1999-12-31 |

## Robustness

The base case against the usual stresses (all after tax unless noted; the entry rows start the base portfolio and SPY on the same day):

| variant | CAGR before tax | CAGR after tax | Max DD after tax | Sharpe after tax |
|---|---|---|---|---|
| base | 14.8% | 13.7% | -40.6% | 0.60 |
| no cost | 14.9% | 13.8% | -40.6% | 0.60 |
| cost 2x | 14.8% | 13.7% | -40.6% | 0.60 |
| cost 3x | 14.7% | 13.6% | -40.7% | 0.60 |
| switch at the signal's close | 14.3% | 13.2% | -41.7% | 0.58 |
| switch one session later | 14.4% | 13.3% | -41.7% | 0.58 |
| rebalance daily | 15.0% | 13.3% | -40.8% | 0.58 |
| rebalance yearly | 15.0% | 14.1% | -38.8% | 0.62 |
| rebalance the day after month-end | 14.9% | 13.8% | -40.5% | 0.60 |
| half premium | 12.7% | 11.7% | -41.7% | 0.52 |
| exit into T-bills | 14.5% | 13.4% | -41.8% | 0.59 |
| entry 2003-01-02 | — | 16.7% | -40.7% | 0.73 |
| SPY from 2003-01-02 | — | 11.2% | -55.1% | 0.57 |
| entry 2010-01-04 | — | 17.4% | -33.9% | 0.77 |
| SPY from 2010-01-04 | — | 13.7% | -33.7% | 0.75 |
| entry 2015-01-02 | — | 16.7% | -33.9% | 0.71 |
| SPY from 2015-01-02 | — | 13.2% | -33.7% | 0.67 |

- **Cost**: 2 and 3 times the cost lowers the CAGR by 0.05 and 0.10 points: 1.5 switches a year make the portfolio nearly insensitive to it.
- **Execution**: switching at the same close as the signal, or one session later, moves the after-tax CAGR by -0.5 and -0.4 points (both below the base), and on the slice alone one day moves the maximum drawdown from -57% to -79%: the result is sensitive to the day of the switch, in a market-timing rule with 41 switches.
- **Rebalancing**: a daily rebalance costs 0.4 points after tax (more realised gains) and a yearly one gains 0.4 points and makes the drawdown 1.8 points shallower; the monthly rebalance of the rule is neither the best nor the worst.
- **Half premium**: with half of what gold, bonds and trend earned over the window, the CAGR is 11.7% after tax, still 3.6 points above SPY.
- **Sub-periods**:

| period | CAGR | SPY CAGR | CAGR gap | Max DD | SPY Max DD |
|---|---|---|---|---|---|
| 2000s | 7.8% | -0.8% | 8.6% | -41% | -55% |
| 2010s | 15.5% | 13.4% | 2.2% | -27% | -19% |
| 2020s | 19.5% | 14.1% | 5.4% | -34% | -34% |

- **The slice alone** (before tax, from 1962 with IEF, from 1927 and 1885 with T-bills):

| variant | CAGR | Max DD |
|---|---|---|
| switch at the signal's close | 16.6% | -57% |
| base: switch at the next close | 15.6% | -79% |
| switch at the close after next | 14.9% | -78% |
| cost 0x | 15.7% | -79% |
| cost 1x | 15.6% | -79% |
| cost 2x | 15.4% | -79% |
| cost 3x | 15.3% | -79% |
| UPRO <-> T-bills from 1927-12-30 | 17.2% | -87% |
| UPRO <-> T-bills from 1885-03-20 | 16.1% | -87% |

On the slice alone, switching at the same close as the signal adds 1.0 point a year and one session later costs 0.7, so the one-day lag of the rule costs the slice about a point.

**Gates.** The portfolio passes the PBO (0.309 over 30 configurations, 16 blocks), the walk-forward (7 of 8 windows positive), the bootstrap and the cost stress, and fails the deflated Sharpe, the 12-month out-of-sample block and the 3-month forward stress:

| series | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | required five |
|---|---|---|---|---|---|---|---|---|
| portfolio | pass | fail | pass | pass | pass | fail | fail | fail |
| sleeve tbills 1928 | fail | pass | pass | pass | pass | fail | fail | fail |
| sleeve ief 1962 | — | pass | pass | pass | pass | fail | fail | fail |

| series | n family | n program | p (family) | p (program) |
|---|---:|---:|---|---|
| portfolio | 162 | 70855 | 0.138 | 0.696 |
| sleeve tbills 1928 | 162 | 70855 | 0.000 | 0.043 |
| sleeve ief 1962 | 162 | 70855 | 0.021 | 0.318 |

The deflated Sharpe at the family's n of 162 has p = 0.138 for the portfolio (and 0.696 at the program's n of 70,855); the slice alone, over 1928-2026 on T-bills, passes it at 0.000 (0.043 at the program's n). The last 12 months return -0.09% and the last 3 months -16.0% (SPY: -5.3% over the same 3 months): the rule has a bad recent quarter, and the forward stress is the bar that exists to catch exactly this. The required five fail for all three series.

## Hypotheses

| Bar | Registered | Measured | Result |
|---|---|---|---|
| H1 | UPRO with SMA200 into T-bills at least 10 points shallower than fixed UPRO, not more than 3 points deeper than the reference, and PBO of the ten at least 0.5 | 21.0 points shallower, 3.5 shallower than the reference, PBO 0.337 | fail |
| H2 | at a 2-point margin from 2010, no mix of five above 10% | 1.5%, 2.9%, 2.6%, 37.9%, 1.5% | fail |
| H3 | tax cost of 0.5 to 1.5 points a year in six mixes, rotation within 0.5 of the median fixed mix | 0.77 to 1.03; +0.22 | pass |
| H4 | EMA125 ±5% below SMA200 on CAGR in 1928-1999 | 14.3% against 18.3% | pass |
| H5 | risk off into the portfolio at least 3 points deeper for four signals | 6.3 to 6.9 points | pass |
| H6 | best neighbourhood is an SMA in 150-250 days and bands up to 3%; SMA200 ±2% within 1 point of the plain one on CAGR and at most half its switches | SMA200 ±2% (17.1%); +0.8 points; 0.27 | pass |
| H7 | IEF not below T-bills on portfolio CAGR, not more than 1 point deeper, and not below on the slice from 1962 | +0.3 points, 1.2 points shallower, +1.2 points | pass |
| H8 | the final portfolio above SPY on CAGR and drawdown and at least 1.5 times its wealth | 13.71% against 8.11%, -40.6% against -55.1%, 2.06 times | pass |

| hypothesis | measured | result |
|---|---|---|
| H1 | depth_gain 0.210, deeper_than_reference_by -0.035, pbo 0.337 | fail |
| H2 | share_by_mix {UPRO_SMA 0.015, SSO21 0.029, ZUPRO10 0.026, ZMIX 0.379, NOB 0.015} | fail |
| H3 | tax_cost {SSO20 0.008, UPRO10_ZROZ10 0.009, SPMO20 0.008, SSO21 0.009, NOB 0.008, UPRO_SMA 0.010}, rotation_minus_median_fixed 0.002 | pass |
| H4 | ema_5 0.143, sma 0.183 | pass |
| H5 | deeper {sma 0.068, sma_5 0.066, ema 0.069, ema_5 0.063} | pass |
| H6 | best {kind sma, n 200, band 0.020, nb 0.171}, c10_gap 0.008, switch_ratio 0.266 | pass |
| H7 | portfolio_cagr_gap 0.003, portfolio_drawdown_gap 0.012, slice_cagr_gap_1962 0.012 | pass |
| H8 | cagr 0.137, spy_cagr 0.081, max_drawdown -0.406, spy_max_drawdown -0.551, wealth 2.064 | pass |

## What changed vs the original post

| | Post | Rebuilt here | Why |
|---|---|---|---|
| Step 10 (ex-US) | 24 variants, none passes | not run here | study static-leverage/004 |
| Window | 1999-12-31 to 2026-09-30 | to 2026-11-27, with a parity run on the post's window | the store carries two more months, and SPY falls 4.5% from 2026-09-30 to 2026-11-27 and is 11.4% below its high inside those two months |
| Signal | counted from 1999-12-31 on the panel only, so the slice sat in T-bills until about Oct 2000 (the rebuilt panel-only line first turns on at 2002-03-11) | computed on SPYSIM's full history | the post's own correction note; the line on the post's window loses 0.3 points |
| Off asset of the final rule | T-bills | IEF (T-bills kept as a variant) | the final-portfolio post chose IEF; H7 |
| Rebalancing on a switch day | the sleeve alone moves | the whole portfolio goes back to target | a documented rule of the engine here |
| UPRO before 2009 | the reference site's 3x simulation | UPROSIM less 0.91% a year | the simulation carries no fee; the parity variant of the slice alone keeps UPROSIM as is, the parity variant of the portfolio deducts the fee |
| CAGR of the final portfolio, after tax | 14.4% (14.07% corrected) | 13.71% (14.10% on the post's window, T-bills) | the two extra months (13.39% with T-bills over the base window) and IEF as the off asset (+0.3 points); on the post's window the rebuild agrees with the corrected post |
| × SPY of the final portfolio | 2.08 (corrected) | 2.06 (1.99 on the post's window, T-bills) | not isolated: the extra two months cannot explain it on the same window, and the portfolio's parity variant deducts UPRO's fee and rebalances the whole portfolio on switch days |

Of the 358 cells, 32 are outside the tolerance, and each belongs to one of four groups:

| step | cell | post | rebuilt | tolerance |
|---|---|---|---|---|
| 11 | REF CAGR | 0.136 | 0.1398 | 0.003 |
| 11 | REF 2000-02 depth | -0.34 | -0.311 | 0.02 |
| 11 | REF odds worse DD | 0.12 | 0.178 | 0.05 |
| 11 | UPRO_FIXED x SPY | 2.16 | 2.056 | 0.05 |
| 11 | TQQQ_FIXED x SPY | 3.01 | 2.771 | 0.05 |
| 11 | UPRO_SMA x SPY | 2.16 | 2.048 | 0.05 |
| 11 | UPRO_SMA 2000-02 depth | -0.35 | -0.2852 | 0.02 |
| 11 | UPRO_SMA odds worse DD | 0.08 | 0.2555 | 0.05 |
| 11 | TQQQ_SMA x SPY | 2.65 | 2.473 | 0.05 |
| 11 | TQQQ_SMA CAGR | 0.158 | 0.1624 | 0.003 |
| 11 | TQQQ_SMA 2000-02 depth | -0.46 | -0.3084 | 0.02 |
| 11 | TQQQ_SMA odds worse DD | 0.26 | 0.445 | 0.05 |
| 13 | JPFP trend-leg correlation, first 22 weeks | 0.24 | 0.4376 | 0.1 |
| 14 | UPRO10_ZROZ10 ends ahead of SPY | 0.98 | 0.9086 | 0.05 |
| 14 | SPMO20 CAGR before tax | 0.133 | 0.141 | 0.003 |
| 14 | SPMO20 CAGR after tax | 0.125 | 0.1332 | 0.003 |
| 14 | SPMO20 x SPY | 1.62 | 1.695 | 0.05 |
| 14 | SPMO20 ends ahead of SPY | 0.95 | 0.8922 | 0.05 |
| 14 | SSO21 ends ahead of SPY | 0.94 | 0.8409 | 0.05 |
| 14 | NOB ends ahead of SPY | 0.93 | 0.8131 | 0.05 |
| 14 | UPRO_SMA x SPY | 1.85 | 1.777 | 0.05 |
| 14 | UPRO_SMA ends ahead of SPY | 0.97 | 0.8994 | 0.05 |
| 16 | sma x SPY | 1.85 | 1.777 | 0.05 |
| 16 | sma_1 x SPY | 1.93 | 1.857 | 0.05 |
| 16 | sma_2 x SPY | 2.09 | 1.995 | 0.05 |
| 16 | sma_3 x SPY | 2.08 | 1.987 | 0.05 |
| 16 | sma_5 x SPY | 2 | 1.923 | 0.05 |
| 16 | ema_5 x SPY | 2.16 | 2.054 | 0.05 |
| 16 | closes3 x SPY | 2 | 1.918 | 0.05 |
| 16 | month_end x SPY | 2.02 | 1.941 | 0.05 |
| final | corrected x SPY | 2.08 | 1.989 | 0.05 |
| final | ends ahead of SPY (share of windows), with the bug | 0.98 | 0.9117 | 0.05 |

- **Step 11, 12 cells**: the wealth ratios of four portfolios (2.05 against 2.16 for UPRO with SMA, 2.78 against 3.01 for fixed TQQQ), the CAGR of the reference and of TQQQ with SMA (0.4 points higher here), and the 2000-02 depth and the odds of a drawdown worse than SPY's. The odds are higher here (UPRO with SMA: 25.6% against the post's 8%; TQQQ with SMA: 44.5% against 26%; the reference: 17.8% against 12%) and are computed on the base window, which ends in the fall of 2026, with UPRO's fee deducted before launch. The post's depth in 2000-02 for UPRO with SMA (-35%) matches the full-history signal (-35% in the base run) and not the panel-only one (-28.5% on the post's window), which suggests that step 11 of the post already used the full history. The causes of the wealth-ratio gap were not isolated.
- **Step 14 and 16, 17 cells**: in step 14, five shares of windows ending ahead of SPY (0.81 to 0.91 against 0.93 to 0.98), two wealth ratios (UPRO with SMA 1.78 against 1.85; SPMO 20 1.70 against 1.62) and the CAGR of SPMO 20 (0.8 points higher before tax and after tax, because SPMO before 2015 is a proxy); in step 16, the eight wealth ratios of the signals (3.5% to 5% lower, as for UPRO with SMA in step 14). The other CAGR cells of the six mixes are inside the tolerance.
- **Step 13, 1 cell**: JPFP's first 22 weeks (0.44 against 0.24), a sample too small to tell them apart.
- **Final rule, 2 cells**: the wealth ratio of the corrected signal (1.99 against 2.08) and the share of windows ending ahead of SPY with the post's bug (0.91 against 0.98).

The slice-alone cells of steps 15 and 16 are the ones that decide the rule: all 120 cells of step 15 and the 78 slice-alone cells of step 16 reproduce within 1 point on the post's window. The base run is about 0.7 points lower in average 10-year CAGR (17.6% for SMA200 ±2% against the post's 18.3%) because UPRO's fee is taken before its launch.

Two statements of the post's step 12 are not among the parity cells and do not reproduce: "about 70% of the windows before 2010 at a 5-point margin" (86% to 94% here for the three best mixes) and SSO 21 holding 74% of the 2010+ windows up to a 1-point margin (86% here). The causes were not isolated.

The two bars that fail, H1 and H2, are the post's claims put to the registered test: the post called step 11 "inconclusive" because of a PBO of 0.99 on excess over SPY, and the same measure here gives 0.992, while the registered one on excess over cash gives 0.337; and the post said the 2010+ share collapses to about 0% at a 2-point margin, which holds for four mixes and not for ZMIX (37.9%).

## Conclusion / what I'd run

The rule stays: **SMA200 ±2% → UPRO / IEF**, in RSST 40 / GDE 40 / sleeve 20. It has the best neighbourhood score of 128 settings (tied with SMA250 ±2%), scored on 1928-2026, it makes 13.71% after tax against 8.11% for SPY with a drawdown 14.5 points shallower, and it trades 1.5 times a year. The drawdown advantage comes from the 2000s: in the 2010s the portfolio's maximum drawdown is -27% against SPY's -19%, and entering in 2010 it is -33.9% against -33.7%. What it does not do is beat SPY by falling less in every crash: the claim holds in 4% of the windows after 2010 with no margin for the final rule after tax (the margin table has 1.3% at 2 points for the same rule with T-bills before tax; the Covid near-tie), and plain SMA200 or the month-end check do better on that measure. If a timing rule is not wanted, the part-1 pick (50 RSST / 30 GDE / 20 AVUV, 12.2% after tax) is the fixed alternative; 40 RSST / 40 GDE / 20 SPMO does slightly better here (12.6%, -46%) but leans on a proxy for SPMO before 2015. The fund due diligence of AVUV and SPMO is in study static-leverage/003's report (read 2026-12-08).

Run it with monthly contributions as a state, not as an event: send the 20% to UPRO while the signal is on and to IEF while it is off; when it flips, the whole sleeve moves; inside the band, nothing changes. The study backtests a rebalance every month and sells to do it; the tax drag with contributions in place of sales was not tested.

I would not run: a fixed UPRO, TQQQ or TECL at 20% (-64% to -77% in the portfolio), a band of ±5% or more, an average chosen on 2000-2026, or a risk-off that goes into the rest of the portfolio.

**Fund due diligence (Rule 6).** The funds this study holds in the rule and the portfolio, read on 2026-12-08. RSST, GDE and UPRO figures are the ones read for study static-leverage/003 on the same day; the IEF page was read for this study.

| Fund | Role | Expense ratio | Net assets | Inception | Source | What to watch |
|---|---|---:|---:|---|---|---|
| UPRO | the "on" asset of the sleeve | 0.88% (gross and net; contractual waiver through 2027-09-30) | $4.57B, snapshot of 2026-12-07 | 2009-06-25 | [ProShares UPRO page](https://www.proshares.com/our-etfs/leveraged-and-inverse/upro), 2026-12-07 | 3x the daily S&P 500 return: other holding periods differ materially; the study deducts 0.91% a year before launch |
| IEF | the "off" asset of the sleeve | 0.15% (net, as stated in the prospectus) | $45.37B, as of 2026-12-07 | 2002-07-22 | [iShares IEF page](https://www.ishares.com/us/products/239456/ishares-7-10-year-treasury-bond-etf), 2026-12-07 | tracks the ICE U.S. Treasury 7-10 Year Bond Index (14 holdings, effective duration 6.92 years as of 2026-12-07): a rate shock hits the off position |
| RSST | the stock plus trend leg (40%) | 0.99% net | $538.6M | 2023-09-05 | [Yahoo Finance quote](https://finance.yahoo.com/quote/RSST/), 2026-12-08 | young fund, trend futures drag in equity rallies |
| GDE | the stock plus gold leg (40%) | 0.20% (gross and net), as of 2026-12-07 | $354.9M, as of 2026-12-07 | 2022-03-17 | [WisdomTree GDE page](https://www.wisdomtree.com/investments/etfs/capital-efficient/gde), 2026-12-07 | assets fell from $689.9M in April 2026: closure risk to monitor; gold futures give rise to leverage |

## Caveats

- **The required gates fail and the result is in-sample.** The deflated Sharpe (p = 0.138 at n = 162), the last 12 months (-0.09%) and the last 3 months (-16.0%) fail; every number from 2000 to 2026 was seen before the mixes were chosen. The 1928-1999 data was not used by the portfolio tests, but it scores the grid of step 16, so the choice of the rule is not out of sample either.
- **Most of the history is simulated.** RSST launched in 2023 and GDE in 2022; UPRO before 2009 is a simulation, and 3x leverage before 1950 is a stress test of the signal, not a tradable history: even with the SMA, the slice alone has a maximum drawdown of -87% from 1927 (T-bills as the off asset).
- **"Fall less than SPY" is decided by a few crashes**; treat any odds on drawdown after 2010 as a tie with SPY in Covid.
- **The band was chosen after seeing the data**: the best of 128 neighbourhoods is still a maximum. The portfolio gain over the plain SMA200 (+0.8 points after tax with T-bills, 13.4% against 12.5%; +1.2 with IEF, 13.7%) is mostly a 2000-2026 number, and the advantage in drawdown is the 2000s' (2010s: -27% against SPY's -19%).
- **Taxes are Brazilian** (15% on the net gain of each year, final sale deferred; the registered after-tax liquidation at the end is not reported, and losses are not carried to later years, which would lower the tax if the rules allow it); no currency effect, no local transaction tax and no US estate tax.
- **Step 13 uses fund documents** (holdings and swaps of the post's date) that this study did not re-read; only the weekly correlations are recomputed.
- **No due diligence was done** for the tickers that appear only as historical or tested series: TQQQ, TECL, TMF, QQQ, XLK, SSO, ZROZ, AVUV, SPMO, SGOV and BIL (the T-bills of the post), MATE, JPFP, CTAP and SPXP.

## Reproduce

```
uv run python studies/return-stacking/004-return-stacking-part2/src/run.py    # about 30 s, writes results/ and assets/
uv run pytest studies/return-stacking/004-return-stacking-part2/tests
```

The run reads only the market store (`oq_data.store`) and the registered `meta.yaml`; it reuses the funds, expense ratios and half-premium haircut of study static-leverage/003 and the splice of study static-leverage/000.

## References

- Hoffstein, Faber and Braun, *Return Stacking*.
- Pardo, *The Evaluation and Optimization of Trading Strategies* (parameter plateaus).
- Bailey and Lopez de Prado, the probability of backtest overfitting and the deflated Sharpe ratio.
- Gayed and Bilello, *Leverage for the Long Run* (the 200-day rule).
- r/LETFs post #14: <https://www.reddit.com/r/LETFs/comments/1xh5d0i/return_stacking_backtest_part_2_exus_leveraged/>
