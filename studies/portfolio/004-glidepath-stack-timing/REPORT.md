---
title: "When should the stack come in? Return-stacked funds from month 1 or from year 13, over 323 rolling 30-year plans since 1970: entering early beats waiting, but from 1988 no path of the stack on a US core ends above plain equity in the median window"
slug: portfolio/004-glidepath-stack-timing
date: 2026-12-14
status: draft
language: en
origin_post: none
series: portfolio
asset_class: [us-equity, treasuries, managed-futures]
topics: [glide-path, accumulation, return-stacking, contributions, rolling-windows]
related: [static-leverage/006-contributions-vs-returns, return-stacking/000-return-stacked-core, portfolio/000-return-stacking-final-portfolio, portfolio/003-montecarlo-stress]
---

# When should the stack come in? Return-stacked funds from month 1 or from year 13, over 323 rolling 30-year plans since 1970: entering early beats waiting, but from 1988 no path of the stack on a US core ends above plain equity in the median window

**TL;DR**

- **Entering the stack at month 1 beats entering at year 13 in 95.4% of the 323 windows (216 of them low fidelity; median gap +0.46 of the terminal multiple), and in 86.0% of the 107 windows that start from 1988 (median +0.29); the gain shrinks as the start moves later.** The legacy said 98.1% and +0.39 with a nominal contribution; the same arithmetic on the legacy's window reproduces it, and the real contribution, a 5 bps turnover cost and five more windows take it to the figures above (the bridge is in "What changed"). Early entry loses to year 13 in 15 windows, the first starting 1995-09 and the last winning start being 1995-08. Under the decay of trend (2 points a year off the managed-futures leg) it wins 70.0% of all windows (66.4% from 1988); with the financing spread and the turnover cost at three times their base it wins 26.9% (37.4% from 1988); the all-window shares include the low-fidelity windows.
- **On a US core the stack does not beat plain equity in the windows whose managed-futures leg is real.** From 1988 the median terminal multiple is 3.44 for 100% equity and 3.02 for the full terminal mix, 2.93 for the early entry, 2.62 for year 13; the full mix ends above equity in 10.3% of those windows and the early entry in 6.5%; with the fund's own sleeve (0.7 DBMF plus 0.3 KMLM from 2000) the full mix ends above equity in 47.7% of them, median 3.36 against 3.44. With a global core (VT) the full mix is the exception: median 2.47 against 2.41 for plain VT from 1988, while the early global path is at 2.31. Over all starts (216 of them low fidelity) the early entry is above equity in 69.0%. What the stack buys is the drawdown: the median maximum drawdown from 1988 is -19.5% for the full mix and -25.4% for the early entry against -48.4% for equity.
- **The partial entry the legacy recommended (RSST 15% from month 1, then the same ramp) ends above year 13 in 100.0% of the windows (216 of the 323 low fidelity), with the decay too (100.0%), and keeps 80% of the early entry's median gain; but part of that is exposure, not timing.** It carries more gross exposure than year 13 in every month before the ramps meet, and against plain equity the same path ends above it in 65.3% of all windows and in 0.0% from 1988. As a fixed book, RSST 15 / SPY 85 is above SPY in 100% of the 323 30-year windows since 1970 (216 low fidelity) with at most 60 months under SPY in a row, against 91.0% and 191 months for RSBT 15 / SPY 85: the change of the entry fund from RSBT to RSST holds.
- **Neither the full dose nor the partial mix passes the gates, and the partial mix's excess over SPY does not survive three times the costs.** The excess of the full mix over SPY (a curve from 1970-01, its first 18 years low fidelity) passes 1 of the five required gates, the partial mix 2; the excess of the partial mix has a positive Sharpe at twice the costs and a negative one at three times. What the store can check of the issuers' articles is reported as context only: gold's excess over cash from 1975 (1.55 points a year), a stock-bond correlation that has been positive since 2022 (88% of the months), and a managed-futures sleeve that gained in all four episodes.
- **All ten registered hypotheses pass; the bars came from the legacy's numbers, so this says the legacy's decision survives, not that the stack pays.** The parity run (the legacy's arithmetic on the legacy's last month) matches 162 of 170 cells within the tolerance fixed before the run; the 8 outside are listed in "What changed".

## Why

A saver who adds a constant real amount every month for 30 years can hold equity only, or move part of the book into return-stacked funds: RSST (one dollar of US equity plus one dollar of a trend-following managed-futures overlay), RSBT (bonds plus the same overlay) and long zero-coupon Treasuries. The legacy planned to bring the stack in late, from year 13 (RSBT) and year 21 (RSST), on the argument that in the first years the contributions dominate the shape of the portfolio. Study static-leverage/006 showed that with a contribution stream the early years carry little money, and return-stacking/000 built the stacked core; the legacy glide-path study put the two together and concluded that the stack should not wait for year 13 and that a partial entry belongs in Phase 1.

This study asks it again on the market store, with every reading carrying a bar written down before the first run. The legacy has no post: its REPORT is the origin, and the last section compares with its decision. Ten hypotheses (H1 to H10), their bars, the 21 configurations and the family `stack-entry-timing` were registered in `meta.yaml` and committed before the first run (the pre-registration commit, then the rules and their tests, then the run). The legacy's results were read before the registration, and the bars come from them; H5, H6 and H10 are new and have no legacy number.

## Data & method

- **Data**: the market store (`oq_data.store`) through `oq_tools.core.backtest.load_prices` for SPYSIM, IEFSIM, ZROZSIM, GLDSIM, CASHX, VTSIM, VXUSSIM, UPROSIM, KMLMSIM and DBMFSIM; Ken French's momentum factor and risk-free rate (daily, percent), the CPI (CPIAUCSL) and the AQR carry composite from the same store. Nothing was synced and nothing was written to the database. The matrix runs from 1970-01 to 2026-10, 682 months: the last month every series has in full (SPYSIM stops on 2026-11-27, before the last session of November). The CPI has no value for 2025-10 (no release); that one month is interpolated linearly.
- **The matrix** is monthly: daily total returns composed by calendar month, the stack rebalanced to its target every month. RSST is SPY plus the managed-futures leg minus (cash plus 2 points a year), RSBT the same on IEF, RSIT on VXUS, and the 1x-stock-plus-1x-bond fund (RSSB) is SPY plus IEF minus (cash plus 2 points). **Before 1988-01 the managed-futures leg is the Ken French momentum factor plus the risk-free rate, a spliced proxy of low fidelity**, with the excess over cash halved (the splice overstates a managed-futures Sharpe about threefold); from 1988-01 it is KMLMSIM as is. Every window that starts before 1988-01 holds some of those months: 216 of the 323 windows are low fidelity, 107 are not, and every table below says which it shows.
- **The plan**: 360 months; at the start of month t the contribution enters, constant **in real terms** (the nominal amount is the CPI of month t over the CPI of the window's first month); the balance is put at the month's target weights, paying 5 bps a side on the traded value (the contribution included), and earns the month's return. The terminal multiple is the real wealth at month 360 over the 360 real units paid in; the maximum drawdown is peak to trough of the real wealth with its contributions, over the whole path and over the last 120 months. One window per monthly start from 1970-01: 323 windows, the last starting 1996-11 and ending 2026-10. They overlap: about two independent 30-year paths in all of them and about one from 1988, so every share and quantile is a direction, not a significance.
- **The variants** share the terminal mix RSST 27 / RSBT 16 / ZROZ 7 / SPY 35 / cash 15 (43% of the book in the stack, equity exposure 0.62) and differ only in when the stack turns on: `never_stack` (100% SPY), `late_yr13` (SPY to month 143, linear to the terminal mix over months 144 to 312), `mid_yr7` (to month 83, then the same end), `early_yr1` (linear from month 0 to month 168), `flat_terminal`, `rssb_flat` (RSSB 35 / SPY 30 / managed futures 20 / cash 15), and `partial_yr1`, new here (RSST 15 / SPY 85 to month 143, then the ramp of `late_yr13`). Sensitivities: the un-haircut splice (`rawMF`); the managed-futures leg charged 2 points a year more (`decayMF`); a global version (VT as the core, RSIT on VXUS, the stack's 27 split 18 RSST and 9 RSIT); and the sleeve the fund really holds, 0.7 DBMFSIM plus 0.3 KMLMSIM from 2000 (`mfblend`).
- **Costs and execution**: the 2 points a year of financing are inside every stack fund (the legacy's convention) and the 5 bps a side on the monthly turnover is new. The stress multiplies both by 2 and 3 (spread of 4 and 6 points, turnover cost of 10 and 15 bps). D+1 puts the contribution and the rebalance one session after the month turns.
- **The relative lens** (the legacy's addendum): fixed books, monthly, no contribution, the ratio of the book's wealth to SPY's over every 10-, 20- and 30-year window; four books: RSST 15 / SPY 85, RSBT 15 / SPY 85, RSBT 15 / SPY 78 / UPRO 7, and the terminal mix.
- **Gates**: the seven of `oq_tools.validation` on the monthly curve `cumprod(1 + r_X - r_SPY)` from 1970-01 to 2026-10, for X the full terminal mix and X the partial mix (RSST 15 / SPY 85), with the family's n of 21 and the PBO over the nine fixed books listed in `meta.yaml`. The gates annualise their Sharpe with 252, which does not fit monthly data: only its sign is read.
- **Trials**: 21 configurations (7 timing variants, 4 managed-futures sensitivities, 3 global, 3 fund-sleeve, 4 lens books). Two columns of the PBO matrix, the flat versions of the global and fund-sleeve variants, are read only there, and `rec_terminal` is the same mix as `flat_terminal`. The Robustness text also reads three comparators outside the 21, `never_stack_global`, `flat_terminal_global` and `flat_terminal_mfblend` (the last two are also PBO columns), so the effective count is 24; the deflated Sharpe fails at 21 (p = 0.99 and 0.58) and three more trials can only raise those p-values, so no gate verdict depends on it.

## Timing: month 1 against year 13

216 of the 323 windows start before 1988-01: low fidelity; the first table holds all of them, the second only the 107 that start from 1988-01.

**All 323 windows, real contribution, 5 bps turnover, terminal multiple of real wealth over real money paid in**

| Variant | p5 | median | p95 | worst | median max DD | worst max DD | median max DD, last 10 y | windows above `never_stack` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `never_stack` | 2.66 | 3.43 | 5.67 | 2.01 | -48.3% | -50.9% | -46.2% | n/a |
| `late_yr13` | 2.47 | 3.44 | 6.90 | 2.28 | -36.9% | -45.6% | -27.0% | 61.9% |
| `mid_yr7` | 2.49 | 3.56 | 7.02 | 2.29 | -34.1% | -37.9% | -24.8% | 62.8% |
| `early_yr1` | 2.53 | 4.02 | 7.23 | 2.31 | -26.0% | -27.5% | -16.9% | 69.0% |
| `partial_yr1` | 2.59 | 3.84 | 7.22 | 2.37 | -37.2% | -42.2% | -26.8% | 65.3% |
| `flat_terminal` | 2.63 | 4.11 | 7.26 | 2.40 | -24.9% | -27.5% | -16.9% | 70.3% |
| `rssb_flat` | 2.47 | 3.21 | 5.31 | 2.29 | -25.8% | -27.2% | -25.8% | 46.4% |

**The 107 windows that start from 1988-01 (the managed-futures leg is real the whole path)**

| Variant | p5 | median | p95 | worst | median max DD | worst max DD | median max DD, last 10 y | windows above `never_stack` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `never_stack` | 3.01 | 3.44 | 4.15 | 2.74 | -48.4% | -49.7% | -27.2% | n/a |
| `late_yr13` | 2.41 | 2.62 | 2.95 | 2.28 | -41.6% | -45.6% | -12.2% | 0.0% |
| `mid_yr7` | 2.42 | 2.68 | 3.05 | 2.29 | -37.1% | -37.9% | -12.1% | 0.0% |
| `early_yr1` | 2.43 | 2.93 | 3.36 | 2.31 | -25.4% | -26.3% | -12.0% | 6.5% |
| `partial_yr1` | 2.51 | 2.77 | 3.19 | 2.37 | -41.2% | -42.2% | -12.2% | 0.0% |
| `flat_terminal` | 2.53 | 3.02 | 3.48 | 2.40 | -19.5% | -23.9% | -12.1% | 10.3% |
| `rssb_flat` | 2.39 | 2.64 | 3.15 | 2.29 | -23.7% | -25.4% | -18.4% | 0.0% |

Head to head, `early_yr1` against `late_yr13` (the share of windows in which early ends above, the median and the p5 of the gap of the terminal multiple, and the gap of the last-10-year drawdown in points, early minus late):

| Windows | n | share of windows the first path ends above | median gap | p5 gap | median gap of the max DD, last 10 y (points) |
| --- | ---: | ---: | ---: | ---: | ---: |
| all starts (216 of the 323 windows start before 1988-01: low fidelity) | 323 | 95.4% | +0.46 | +0.01 | +2.2 |
| starts from 1988-01 | 107 | 86.0% | +0.29 | -0.07 | +0.0 |
| starts 1970-79 (low fidelity) | 120 | 100.0% | +0.43 | +0.33 | +0.6 |
| starts 1980-87 (low fidelity) | 96 | 100.0% | +0.52 | +0.47 | +8.3 |
| starts 1988-96 | 107 | 86.0% | +0.29 | -0.07 | +0.0 |

With the managed-futures leg charged 2 points a year more (decay):

| Windows | n | share of windows the first path ends above | median gap | p5 gap | median gap of the max DD, last 10 y (points) |
| --- | ---: | ---: | ---: | ---: | ---: |
| all starts (216 of the 323 windows start before 1988-01: low fidelity) | 323 | 70.0% | +0.14 | -0.12 | +2.1 |
| starts from 1988-01 | 107 | 66.4% | +0.09 | -0.20 | +0.1 |
| starts 1970-79 (low fidelity) | 120 | 49.2% | -0.00 | -0.11 | +0.6 |
| starts 1980-87 (low fidelity) | 96 | 100.0% | +0.23 | +0.16 | +7.9 |
| starts 1988-96 | 107 | 66.4% | +0.09 | -0.20 | +0.1 |

H1, H2 and H3 pass: 95.4% with a median gap of +0.46 (bar 75% and +0.10), 86.0% from 1988 (bar 75%), and 70.0% and 66.4% under the decay (bars 60% and above 50%). The reading of the gain by start is in the figure: it is large for the starts of the 1970s and the 1980s (early wins every window of both decades; under the decay it ties in the 1970s, 49.2%) and falls to +0.29 at the median for the starts from 1988; the first start at which early loses to year 13 is 1995-09 and the last at which it wins is 1995-08; in all it loses in 15 windows. The windows that start in the 1980s are the most favourable and the least trustworthy: their managed-futures leg is the momentum splice for the first years of the path.

![Gap by start](assets/fig02-gap-by-start.png)

**H4 passes on a clause that is not good news.** From 1988 the p5 of the gap is -0.07 (bar: at most +0.05) and the median gap of the last-10-year drawdown is +0.01 points (bar: at most 1.0 in absolute value): entering early buys no protection in the worst windows. Over all starts the median gap of that drawdown is +2.2 points, and it comes from the starts of the 1980s (+8.3 points), where the splice has the strongest trend.

The first table says what the head-to-head hides. **Against plain equity**, over all starts the stack paths end above `never_stack` in 69.0% (early), 61.9% (year 13) and 70.3% (the full mix) of the windows; from 1988 they end above it in 6.5%, 0.0% and 10.3%. The full mix ends above equity in 100% of the 1970s starts, 100% of the 1980-87 starts (both low fidelity) and 10.3% of the 1988-96 starts, with a median gap of -0.41 of the multiple. Entering early is less bad than waiting for year 13 in those windows (from 1988 the median multiple is 2.93 for the early path against 2.62 for year 13); it does not make the stack worth holding in them. What the stack changes is the drawdown (the median maximum drawdown of -19.5% for the full mix from 1988 against -48.4% for equity) and the real money at the end of the window is lower for it.

![Terminal multiples](assets/fig01-terminal-multiples.png)

**The construct of the first article, a 1x-stock-1x-bond fund as the core (`rssb_flat`), does not serve accumulation (H7 passes):** its median multiple is 3.21 against 3.43 for equity and it ends above equity in 46.4% of the windows (0.0% from 1988).

![Stack weight](assets/fig03-stack-weight.png)

## The partial entry

The legacy's recommendation, a partial dose in Phase 1, was tested there only as a fixed book. Here it is a glide path of its own, `partial_yr1`: RSST 15% and SPY 85% for the first 12 years, then the ramp of `late_yr13` to the terminal mix.

| Windows | n | share of windows the first path ends above | median gap | p5 gap | median gap of the max DD, last 10 y (points) |
| --- | ---: | ---: | ---: | ---: | ---: |
| all starts (216 of the 323 windows start before 1988-01: low fidelity) | 323 | 100.0% | +0.37 | +0.09 | -0.0 |
| starts from 1988-01 | 107 | 100.0% | +0.20 | +0.08 | -0.0 |
| starts 1970-79 (low fidelity) | 120 | 100.0% | +0.43 | +0.32 | -0.1 |
| starts 1980-87 (low fidelity) | 96 | 100.0% | +0.40 | +0.30 | +0.3 |
| starts 1988-96 | 107 | 100.0% | +0.20 | +0.08 | -0.0 |

With the decay: 100.0% of all windows (100.0% from 1988, median gap +0.10 there and +0.19 over all starts). H5 passes (bars 75% and 60%) and so does H6: the median gap is +0.37 against +0.46 for the early entry, 80% of it (bar one third). Against the partial entry itself, the early entry ends above in 83.0% of the windows (median gap +0.05) and in 72.9% of those from 1988.

Two readings keep this from being a plain win. First, `partial_yr1` holds more exposure than `late_yr13` in every month before the ramps meet (1.15 of gross exposure against 1.00 for the first 12 years, both ending at 1.43; cash counted, as the legacy counted it), so a share of its gain over year 13 is the extra exposure; the comparison does not isolate timing from dose, and H5 passes in 100% of the windows partly for that reason. Second, against plain equity the same path ends above `never_stack` in 65.3% of all windows and in 0.0% of those from 1988, and the ramp that follows takes the book to 0.62 of equity; the flat terminal mix holds that 0.62 from the start and does no better, so the study cannot say which of the two explains the result.

The fixed book is the cleaner test of the dose. Over every 30-year window since 1970, RSST 15 / SPY 85 against SPY (the relative lens, no contribution):

| Book | hit rate | geometric terminal ratio | minimum ratio | worst relative drawdown | longest run under SPY (months) | mean max DD of the book | mean max DD of SPY |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `accum_rsst15` | 100.0% | 1.24 | 1.12 | -6.7% | 60 | -45.9% | -48.5% |
| `accum_rsbt15` | 91.0% | 1.13 | 0.92 | -29.0% | 191 | -38.4% | -48.5% |
| `accum_rsbt15_upro_complete` | 100.0% | 1.24 | 1.07 | -11.1% | 146 | -45.3% | -48.5% |
| `rec_terminal` | 84.2% | 1.30 | 0.72 | -61.2% | 191 | -24.8% | -48.5% |

*Starts 1970-01 to 1996-11 (323 windows; 216 of them low fidelity).* H8 passes: `accum_rsst15` is above SPY in 100% of them (bar 95%) and its longest run under SPY is 60 months against 191 for `accum_rsbt15`. The reason is the legacy's: RSST adds the trend leg on top of a full dollar of equity and takes nothing from it, RSBT gives up equity to buy bonds.

At 10 and 20 years the hit rates are lower, and the windows hold fewer independent paths:

| Window | Horizon | Book | windows | hit rate | geometric terminal ratio | longest run under SPY (months) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1970+ | 10 y | `accum_rsst15` | 563 | 88.3% | 1.06 | 80 |
| 1970+ | 10 y | `accum_rsbt15` | 563 | 70.0% | 1.02 | 120 |
| 1970+ | 30 y | `accum_rsst15` | 323 | 100.0% | 1.24 | 60 |
| 1970+ | 30 y | `accum_rsbt15` | 323 | 91.0% | 1.13 | 191 |
| 2000+ | 10 y | `accum_rsst15` | 203 | 67.5% | 1.02 | 80 |
| 2000+ | 10 y | `accum_rsbt15` | 203 | 46.3% | 0.96 | 120 |
| 2000+ | 20 y | `accum_rsst15` | 83 | 100.0% | 1.06 | 50 |
| 2000+ | 20 y | `accum_rsbt15` | 83 | 16.9% | 0.94 | 93 |

The windows labelled 1970+ include low-fidelity months, and so does this single history: its first 18 years, to 1987-12, rest on the momentum splice; the 2000+ windows (starts from 2000-01) are real. On the single history from 1970-01 to 2026-10 the book RSST 15 / SPY 85 is 97.9% of months above SPY (after a 12-month warm-up), ends at 1.35 times SPY with an excess of 0.53% a year, and its deepest relative drawdown is -6.7%; the full terminal mix ends at 0.95 times SPY (-0.09% a year) after a relative drawdown of -61.2%, and RSBT 15 / SPY 85 at 1.02.

![Lens, 30-year windows](assets/fig04-lens-30y.png)

## What the store can check of the issuers' articles

The legacy audited five articles of the funds' issuer. Only what has a number of its own that the store can reproduce is kept here, as context; the articles are cited by topic in the References and no figure of theirs is used. Merger arbitrage has no series in the store and is not tested.

- **Gold over cash.** The excess of GLDSIM over CASHX, compounded monthly, is 1.55 points a year from 1975-01 (the registered range was 0 to 3; the legacy's 1.90 ended in 2026-05, and rebuilt on that window the figure is 1.90 (parity), so the difference to 1.55 is the five later months), 3.82 from 1971-08 (the price was administered before then), 0.24 from 1980-01 and 8.03 from 2000-01. It depends on the starting year by an order of magnitude; held inside a stack, its hurdle is cash.
- **The stock-bond correlation.** The 36-month correlation of SPYSIM and IEFSIM averages +0.334 in 1970-99, -0.311 in 2000-20 and +0.425 since 2022 (last value +0.340), with 87.9% of the months since 2022 positive (H9 passes: the gold range and a mean above 0 with at least 75% of months positive). It is the regime in which duration has not hedged equity.
- **Four episodes**, with the sleeve the fund holds (0.7 DBMFSIM plus 0.3 KMLMSIM), total return over the episode's months:

| Episode | SPY | IEF | managed futures | managed futures per unit of equity loss |
| --- | ---: | ---: | ---: | ---: |
| dotcom_2000-03_2002-09 | -38.3% | +40.4% | +33.8% | 0.88 |
| gfc_2007-10_2009-03 | -45.9% | +22.3% | +36.2% | 0.79 |
| covid_2019-12_2020-03 | -17.1% | +9.5% | +3.7% | 0.21 |
| inflation_2021-12_2022-09 | -20.3% | -16.1% | +35.8% | 1.76 |

  The sleeve gained in all four, and by the least in the fastest fall (the 2020 episode), where it returned 0.21 of the equity loss against 1.76 in 2022, the one episode in which bonds fell with equity.
- **Carry.** The AQR composite scaled to 10% volatility on its whole history returns 2.96% a year with 7.69% volatility from 2000-01 to 2026-02 (314 months).

![Correlation](assets/fig05-stock-bond-correlation.png)

![Episodes](assets/fig06-episodes.png)

## Robustness

**The decay, the un-haircut splice and the geography.** The decay rows are above. `flat_terminal_rawMF` (no halving of the pre-1988 excess) has a median multiple of 4.12 against 4.11 for the haircut one over all starts and 3.02 against 3.02 from 1988: the haircut changes only the low-fidelity windows, by the top of the distribution (p95 8.28 against 7.26). The two sensitivities the legacy could not run:

*All rows start in 1970-01 or later; 216 of the 323 windows start before 1988 and rest on the momentum splice (low fidelity), and the columns from 1988 are the real ones.*

| Sensitivity | early over late, all | median gap | early over late, from 1988 | median gap | partial over late, all | median gap | partial over late, from 1988 | median gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| global (VT core, RSIT on VXUS) | 100.0% | +0.47 | 100.0% | +0.20 | 100.0% | +0.31 | 100.0% | +0.15 |
| the fund's sleeve (0.7 DBMF + 0.3 KMLM from 2000) | 100.0% | +0.51 | 100.0% | +0.41 | 100.0% | +0.37 | 100.0% | +0.24 |

With a global core the early entry wins every window, with a median gap of +0.47 over all starts and +0.20 from 1988; from 1988 `never_stack_global` has a median multiple of 2.41 against 2.31 for the early global path, so the early path does not beat plain global equity; the full global mix does, narrowly (`flat_terminal_global` 2.47 against 2.41; no paired share of wins against VT is computed, and the `p_beats_never_stack` of the global variants in the summary is measured against SPY). With the fund's own sleeve the early entry wins every window as well and the full mix ends above equity in 47.7% of the windows from 1988 (median 3.36 against 3.44).

**Costs and execution** (windows from 1970 and from 1988; the share of windows in which the first path ends above the second):

*All rows start in 1970-01 or later; 216 of the 323 windows start before 1988 and rest on the momentum splice (low fidelity), and the columns from 1988 are the real ones.*

| Scenario | early over late, all | median gap, all | early over late, from 1988 | partial over late, all | partial over late, from 1988 | full mix over equity, all | full mix over equity, from 1988 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| base (5 bps, 2 points) | 95.4% | +0.46 | 86.0% | 100.0% | 100.0% | 70.3% | 10.3% |
| 2x (10 bps, 4 points) | 69.7% | +0.14 | 66.4% | 100.0% | 100.0% | 59.8% | 0.0% |
| 3x (15 bps, 6 points) | 26.9% | -0.11 | 37.4% | 77.7% | 64.5% | 18.6% | 0.0% |
| D+1 execution | 96.9% | +0.47 | 90.7% | 100.0% | 100.0% | 72.1% | 15.9% |

At twice the costs the early entry still wins 70% of all windows; at three times it wins 27% and its median gap turns -0.11. The partial entry holds up better (78% at three times) because it puts a smaller dose where the cost is paid. D+1 reverses nothing: it moves the shares up (86.0% to 90.7% and 10.3% to 15.9% from 1988) and leaves the median gap as at the base. The multipliers act on the spread and the turnover cost together; the bridge in "What changed" shows what the turnover cost alone does to the base head-to-head.

**The gates** on the monthly excess of the book over SPY, from 1970-01 to 2026-10 (the family's n is 21; the PBO matrix has nine columns):

*The curve starts in 1970-01: its first 18 years, to 1987-12, rest on the momentum splice (low fidelity).*

| Gate | full terminal mix minus SPY | RSST 15 / SPY 85 minus SPY |
| --- | --- | --- |
| PBO (lower than 0.5) | pass (0.002) | pass (0.002) |
| DSR at n = 21 (p below 0.05) | fail (p = 0.992) | fail (p = 0.577) |
| walk-forward (6 of 8 windows positive) | fail (4 of 8) | pass (7 of 8) |
| bootstrap (lower bound of the Sharpe above 0) | fail (lower bound -2.28) | fail (lower bound -0.73) |
| cost stress (Sharpe above 0 at 2x and 3x) | fail (sign -0.72, -1.14) | fail (sign +0.38, -0.29) |
| required passed | 1 of 5 | 2 of 5 |

H10 passes: neither passes all five (the bar was at most four). The power of the five gates for 56.8 years, Sharpe 0 and n = 21 is read from the power table's cell at 40 years, Sharpe 0 and n = 1000 (years clamp down and n up, as registered) and is 0.000: the gates were expected to fail. The full mix has no excess over SPY on the whole history (-0.09% a year, positive in 4 of 8 sub-periods); the partial mix has 0.53% a year and fails on the deflated Sharpe, the bootstrap interval (lower bound -0.73) and the cost stress.

## Hypotheses

*H1, H3, H5, H6 and H8 use windows from 1970 and include the 216 low-fidelity ones; H2 and the 1988 clause of H4 use real windows only.*

|  | measured | bar from | verdict |
| --- | --- | --- | --- |
| H1 | p_early_wins 0.954, median_gap 0.457 | legacy 98.1%, +0.39 | pass |
| H2 | p_early_wins 0.86 | legacy 94.1% | pass |
| H3 | p_base 0.7, p_from_1988 0.664 | legacy 81.1%, 74.5% | pass |
| H4 | p5_gap -0.0721, median_mdd10_gap_pp 0.0145 | legacy p5 -0.00, drawdown gap 0.0 | pass |
| H5 | p_base 1, p_decay 1 | new (bar = H1 and H3) | pass |
| H6 | median_gap_ratio 0.799 | new | pass |
| H7 | median 3.21, median_never_stack 3.43, p_beats_never_stack 0.464 | legacy 2.39 vs 2.47; 46.2% | pass |
| H8 | hit_rsst15 1, under_months_rsst15 60, under_months_rsbt15 191 | legacy 100%; 60 vs 191 | pass |
| H9 | gold_1975 1.55, corr_mean_2022 0.425, corr_share_positive 0.879 | legacy +1.90; +0.426; 86.8% | pass |
| H10 | required_passed flat_terminal 1/partial_mix 2 | new (the legacy ran no gates) | pass |

The bars came from the legacy's numbers or, for H5, H6 and H10, from the same bars applied to new rows. A pass says that the legacy's decision survives a rebuild with a real contribution and costs; H5 and H6 are close to mechanical (more exposure for longer). None of the ten tests the stack against plain equity from 1988 (H7 does it only for the RSSB construct), which is the finding the bars did not ask for.

## What changed vs the original study

The origin is the legacy's REPORT (there is no post). Its decision was: **"The stack should not wait for year 13. A partial entry already in Phase 1 is the reading the local data support; what does not change is the terminal size of the stack."**

| | Legacy | Here | Why |
|---|---|---|---|
| contribution | a constant nominal unit; wealth divided by the CPI and by 360 | constant real: the nominal amount grows with the CPI; the multiple is real wealth over 360 real units | the legacy's SPEC says "constant real contribution" and its arithmetic did not do it |
| window | 318 windows ending 2026-05, the last month partial | 323 windows ending 2026-10, complete months only | the store has five more complete months |
| costs | 2 points a year of financing only | the same plus 5 bps a side on the monthly turnover; stress at 2x and 3x | the repository's cost convention |
| execution | the turn of the month | the same, and D+1 | the repository's robustness rule |
| partial entry | only as a fixed book in the lens | `partial_yr1`, a glide path of its own (H5, H6) | the legacy recommended it without testing it as a path |
| geography | US-only (no ex-US series in its checkout); RSIT folded into RSST | a global sensitivity: VT core, RSIT on VXUS | the series exist in the store now |
| managed-futures leg | splice, haircut, raw, decay | the same four, and the fund's own 0.7 DBMF plus 0.3 KMLM from 2000 | the legacy used the fund's blend only in the part A episodes |
| lens | 12 fixed books | 4 (RSST 15, RSBT 15, RSBT 15 with 7% UPRO, the terminal mix), 10-, 20- and 30-year | the other eight answer an equity-beta question, not a timing one |
| gates | none | the seven on two excess curves, with the family's n | the repository's rule |
| the five articles | an audit of five articles, with the issuer's own numbers beside the local ones | four numbers the store can check; no number of the issuers is used; merger arbitrage not tested | the text of an issuer is not a number of this study |
| factor sleeves, IPCA+ floor | replaced by VT or SPY and cash | the same | as in the legacy's SPEC |

**From the legacy's number to this one.** Each row changes one thing over the one above it, for the head-to-head `early_yr1` against `late_yr13`:

*All rows start in 1970-01 or later; 216 of the 323 windows start before 1988 and rest on the momentum splice (low fidelity), and the columns from 1988 are the real ones.*

| Step | windows | early wins, all | median gap | p5 gap | early wins, from 1988 | median gap | p5 gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy arithmetic to 2026-05 | 318 | 98.1% | +0.36 | +0.07 | 94.1% | +0.30 | -0.00 |
| real contribution | 318 | 96.9% | +0.46 | +0.06 | 90.2% | +0.32 | -0.03 |
| turnover cost 5 bps | 318 | 96.9% | +0.46 | +0.06 | 90.2% | +0.32 | -0.03 |
| windows to 2026-10 | 323 | 95.4% | +0.46 | +0.01 | 86.0% | +0.29 | -0.07 |

The first row is the legacy's arithmetic on the store's matrix (the legacy: 98.1%, +0.39, +0.07 over 318 windows; 94.1%, +0.30, -0.00 over 102). The real contribution costs 1.3 points of the share, the turnover cost 0.0, and the five extra windows, the latest starts, the rest.

**Parity.** In the legacy's arithmetic (a nominal unit, no turnover cost) on its last month, 162 of 170 cells agree within the tolerance written before the run (multiples 0.05, shares 2 points, drawdowns 1 point, correlation 0.02, gold and carry 0.30 points, episodes 1 point, lens 2 points, 0.03 and 6 months). The cells outside:

*These cells use 318 windows from 1970, 216 of them low fidelity.*

| table | row | metric | legacy | rebuilt | tolerance |
| --- | --- | --- | ---: | ---: | ---: |
| variants | mid_yr7 | p95 | 3.98 | 3.93 | 0.05 |
| variants | early_yr1 | p95 | 4.15 | 4.07 | 0.05 |
| variants | flat_terminal | p95 | 4.18 | 4.10 | 0.05 |
| variants | flat_terminal_rawMF | p95 | 4.93 | 4.83 | 0.05 |
| variants | early_yr1_decayMF | p95 | 3.51 | 3.44 | 0.05 |
| h2h_early_late_decay | base | p_a_wins | 0.811 | 0.723 | 0.02 |
| part_a_crisis | dotcom_2000-03_2002-09 | mf | 28.7 | 33.8 | 1 |
| part_a_crisis | gfc_2007-10_2009-03 | mf | 27.4 | 36.2 | 1 |

The p95 of five variants sits 0.05 to 0.10 below the legacy's, the share of windows in which the decayed early entry beats the decayed late one is 72.3% against 81.1%, and the managed-futures sleeve's return in the dot-com and the 2008 episodes is 5 to 9 points above the legacy's. The likely causes, not isolated here (the run reads the store only and none of the legacy's caches): a different vintage of the Ken French momentum series, which moves the pre-1988 windows, and a different DBMFSIM, which moves the 2000s episodes. Nothing was adjusted.

**The decision, against the legacy's.** "The stack should not wait for year 13": **kept as a ranking of two paths** (H1, H2, H3, H5), with three reservations the legacy did not draw: the advantage fades for later starts and the early entry loses to year 13 in 15 windows, it disappears at three times the costs, and from 1988 neither path ends above plain US equity in the median window. "A partial entry in Phase 1" and "RSST, not RSBT": **kept** (H8; the fixed book is above SPY in all 30-year windows since 1970 and in all 20-year windows from 2000), with the caveat that the gain is small (0.53% a year on the whole history) and does not pass the gates. "The terminal size does not change": **not tested here as a return claim**; this study gives no return reason for the 43% stack, only the drawdown.

## Conclusion / what I'd run

- **If the plan includes the stack, start it at month 1, not at year 13.** Over 323 windows (216 of them low fidelity) the early entry beat the late one in 95% (86% from 1988), and under decay and D+1 as well. It is the less bad of two ways to hold the stack, not a case for holding it: from 1988 no path of the stack on a US core ended above plain equity in the median window (with a global core the full mix is narrowly above plain VT, 2.47 against 2.41). Two reservations: the advantage shrinks for later starts (the 15 most recent windows all lose), and at three times the costs the early entry wins only 26.9% of the windows (37.4% from 1988).
- **Start with the legacy's dose, RSST at 15% of the book from month 1, funded by nothing** (the fund holds a full dollar of equity). As a fixed book it was above SPY in every 30-year window since 1970 and every 20-year one from 2000, with the longest stretch under SPY at 60 months over 30-year windows (50 over the 20-year ones from 2000), the excess measured from 1970-01 with its first 18 years on the low-fidelity splice. Keep the bar low: the edge is 0.53% a year, it turns negative at three times the costs (the cost-stress gate), and its statistics do not separate it from zero.
- **RSBT and ZROZ stay for the years near the withdrawal only as the legacy's choice, not as a finding**: the halving of the median maximum drawdown belongs to the whole terminal mix (with RSST and cash), no variant isolates RSBT or ZROZ, duration has not hedged equity since 2022, and the due diligence on RSBT is partial (home page only). This study does not support the 43% terminal stack on return grounds and does not test the withdrawal phase.
- **What I would watch**: the real MF leg. The 107 windows from 1988 are one path; the splice behind the favourable decades is a momentum factor and not a trend index. A partial entry at 15% costs 0.15 times the financing spread a year, about 0.30%; if the funds' fees and spread rise, the edge is gone first.

## Fund due diligence (Rule 6)

The study keeps RSST (the partial entry) and, as the legacy's destination, RSBT and ZROZ. RSST and ZROZ were read on 2026-12-10 for study portfolio/002 (within a month) and are reused; RSBT was read on 2026-12-14.

| Fund | Role | Expense ratio | Net assets | Source | Risks and notes |
|---|---|---|---|---|---|
| RSST | the partial entry, RSST 15% | 0.99% net and gross | US$531.9M on 2026-12-08 | [Return Stacked ETFs](https://returnstackedetfs.com/), read 2026-12-10 (study portfolio/002) | 1 USD of US large-cap equity plus 1 USD of a trend-following managed-futures overlay per 1 USD; no fee waiver listed; live only since 2023-09-06; no notice of closure |
| RSBT | the terminal mix (16%), near the withdrawal | 1.01% gross and net, no waiver shown | US$171.42M as of 2026-12-10 | [Return Stacked ETFs](https://returnstackedetfs.com/), home page tables read 2026-12-14 (the fund's own page returned 404 that day, so its fact sheet and prospectus were not read) | the page lists 100% bonds plus 100% managed futures (trend) and names ReSolve Asset Management SEZC as futures trading advisor; leverage and derivatives raise the potential for loss and principal loss is possible; live since 2023-02-07; no notice of closure shown |
| ZROZ | the terminal mix (7%) | 0.15% net | about US$1.91B (Yahoo Finance, trailing returns dated 2026-12-08) | [Yahoo Finance ZROZ](https://finance.yahoo.com/quote/ZROZ/), read 2026-12-10 (study portfolio/002) | long zero-coupon Treasury STRIPS: very long duration, so rate rises hurt; no notice of closure found; the issuer's page was not readable on 2026-12-10 |

## Caveats

- **Before 1988 the managed-futures leg is a momentum splice**, not a trend index, with half of its excess over cash removed by a haircut chosen by the legacy; 216 of the 323 windows hold some of it and every table that uses them says so. The windows from 1988 have a real fund series but are 107 overlapping starts of one path.
- **About two independent 30-year paths in the 1970+ windows and one from 1988.** Nothing in this report is a significance test.
- **Gold was administered until 1971-08**, which matters only for part A's first gold row.
- **The partial entry is not timing alone**: it carries more exposure than year 13 for most of the path, and the comparison does not remove it.
- **The CPI of 2025-10 is interpolated** (no release); the Ken French series ends in 2026-09 and the carry composite in 2026-02, but only the part of the Ken French series before 1988 and the part of the carry composite from 2000-01 to 2026-02 are used.
- **Merger arbitrage has no series in the store** and is not tested; the factor sleeves and the IPCA+ floor of the legacy's full glide path are replaced by SPY (or VT) and cash.
- **No tax and no fund fees beyond the 2 points a year of financing already in the stack**: the funds' expense ratios (about 1% on a 15% dose is 0.15 points a year, inside the spread) are not charged on top.
- **A global sensitivity** rests on VTSIM and VXUSSIM, simulated series; the fund sleeve's DBMFSIM is simulated before the fund launched.
- **The PBO matrix** holds nine columns, two of which (the flat global and fund-sleeve versions) are read only there, and one pair (`flat_terminal`, `rec_terminal`) is the same mix.
- **Tickers kept only as history**: SPY, IEF, VT, VXUS, UPRO, GLD, KMLM, DBMF and RSSB (and their simulated series) appear only as history; none is recommended, and no due diligence was done for them. RSIT is historical only (the global sensitivity), with no due diligence.

## Reproduce

```sh
uv run python studies/portfolio/004-glidepath-stack-timing/src/run.py
uv run pytest -q studies/portfolio/004-glidepath-stack-timing/tests
```

The run takes about ten seconds and reads the store only. The CPI month with no release (2025-10) is interpolated inside the run; the summary records it.

## References

- Pardo, R. (2008). The Evaluation and Optimization of Trading Strategies: every start date as its own out-of-sample path.
- Lopez de Prado, M. (2018). Advances in Financial Machine Learning: overlapping windows, the probability of backtest overfitting and the deflated Sharpe ratio.
- Baltas, N. and Kosowski, R.: the decay of the trend premium after 1990 (the reason for the decay stress); Baltussen, G., Swinkels, L. and van Vliet, P. (2021). Global factor premiums, Journal of Financial Economics.
- Jegadeesh, N. and Titman, S. (1993) and Moskowitz, T., Ooi, Y. H. and Pedersen, L. H. (2012): the momentum and time-series momentum literature behind the pre-1988 proxy.
- The funds' issuer published five articles on the stacked funds (on the stock-bond funding problem, on trend and the stock-bond correlation, on carry, on merger arbitrage and on gold and bitcoin); this study uses none of their figures and reproduces only the numbers the store can check.
- Studies this one joins: static-leverage/006 (contributions against returns), return-stacking/000 (the stacked core), portfolio/003 (the bootstrap stress of the same funds).
- The repository's `oq_tools.core.relative`, `oq_tools.validation` and `oq_tools.report.charts`; the legacy `glidepath_stack_timing` study (REPORT, SPEC, `run.py`, `relative_lens.py`).

<!-- validation: Opus validator, 2 rounds, both keep-draft. Round 1: run and summary reproduce byte for byte; numbers match the summary; 5 material text problems and 10 cosmetic ones, fixed in 8252720. Review fix e04b873: the global-core exception to "no path above plain equity", US-core scope, effective n 24. Round 2: reproduction and numbers again exact; 3 material text problems (an unqualified "neither path ends above plain equity", the count of extra trials in the DSR remark, low-fidelity marks on all-window shares) and 8 cosmetic ones, fixed in the commit that carries this comment. No third read; the report stays draft until one. -->
