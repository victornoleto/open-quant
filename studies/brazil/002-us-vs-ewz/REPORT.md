---
title: "Adding 20% of Brazil to the United States lowers the chance of a losing five-year stretch from 5.9% to 0.2% in dollars and adds 0.4 to 0.5 points a year over 2000-2026, but it wins only 35% of the ten-year races, the gain depends on the yearly rebalance, in reais the best mix is 50% EWZ and since 2015 it costs 0.9 points a year"
slug: brazil/002-us-vs-ewz
date: 2026-12-11
status: draft
language: en
origin_post:
  url: https://www.reddit.com/r/investimentos/comments/1c5uj1y/investir_nos_eua_brasil/
  id: 1c5uj1y
  date: 2024-04-16
series: brazil
asset_class: [us-etf, brazil-etf]
topics: [geography, rebalancing, rolling-windows, currency]
related: [brazil/000-brazilian-investor-brl, static-leverage/004-ex-us-rolling-windows]
---

# Adding 20% of Brazil to the United States lowers the chance of a losing five-year stretch from 5.9% to 0.2% in dollars and adds 0.4 to 0.5 points a year over 2000-2026, but it wins only 35% of the ten-year races, the gain depends on the yearly rebalance, in reais the best mix is 50% EWZ and since 2015 it costs 0.9 points a year

**TL;DR**

- **The post's table reproduces (H1 holds).** From 2001-12-31 to 2024-03-28 (month ends, yearly rebalance, no cost) the store gives EWZ 7.95% a year with a 73.66% drawdown, the total United States market 9.44% with 50.82% and the 80/20 mix 10.14% with 51.65%; the post printed 7.96% / 73.67%, 9.38% / 50.84% and 10.10% / 51.67%. The largest gap is 0.06 points of growth rate and 0.02 points of drawdown; the volatilities match within 0.02 points (35.00%, 15.48%, 17.46% against 34.99%, 15.48%, 17.46%).
- **The video's headline does not reproduce as stated (H2 fails on one of three parts).** On the video's window (2003-02-03 to 2024-04-15) the 80/20 does end above each fund alone (a: +981% against +793% and +734%, the video said +711%) and the best weight of EWZ is 30%, inside the registered 10% to 30% (c). But only 15 of 4,076 five-year windows of the 80/20 lose money, 0.37%, not 5.66% (218 of 3,850): bar (b) of 2.66% to 8.66% fails. Re-run after the fact on bare prices (not total return, a description added once H2 had failed) the share is 5.37% and the best weight 20%: the video's numbers look like a price-only series.
- **Over the whole life of EWZ the mix wins on average, not on the ten-year races (H3 fails, H4 holds).** 2000-07-14 to 2026-11-27, dollars, base cost: 8.76% a year for the 80/20 against 8.28% for the total market alone (+0.48 points; +0.42 if the window ends one session earlier, 2026-11-25, before EWZ's jump of the last day: 2026-11-26 was a US holiday) and 6.01% for EWZ; the share of five-year windows that lose money is 0.20% against 5.86% (H4: -5.66 points), but the 80/20 ends above the United States alone in only 34.7% of the ten-year windows (bar 50%; median ratio 0.925, 2.6 independent windows). Without the yearly rebalance the edge is -0.37 points and a monthly rebalance halves it (+0.23): the gain depends on the rebalance, which fits a rebalancing premium of a volatile asset, a mechanism this study did not test.
- **In reais the lens changes the answer (H5 fails: (a) holds, (b) fails).** The correlation of monthly returns of the United States and EWZ is 0.58 in dollars and -0.02 in reais (a: holds). The share of losing five-year windows in reais is 21.1% for the United States alone, 7.9% for the 80/20 and 0.0% for 50 to 70% EWZ; the weight that minimizes it is 50%, not at most the 30% of dollars (b: fails). Reais returns of the 80/20 are 13.5% a year against 13.0% for the United States alone.
- **Since 2015 the mix costs 0.9 points a year (H6 holds, as the author wrote in the comments)**: 11.79% against 12.66% for the total market, and EWZ alone 4.17%. The edge by entry date goes from +0.48 points (2000) to -2.17 (2010) and -1.67 (2020). The daily excess of the 80/20 over the United States alone passes 2 of the 5 required gates at the family's n of 43 (H7 holds: at most 4).

## Why

The post (r/investimentos, 2024-04-16, #182) came from a 15-minute video that compared the S&P 500 fund IVV with the Brazilian fund EWZ, both in dollars, over 2003-2024 with data from Economatica. As a commenter summarised it: over one-year windows Brazil sometimes returns more than 100%, a rarity in the United States; over five-year windows the chance of a negative return rises sharply in Brazil; the allocation that minimized losses was 80% IVV and 20% EWZ, with 218 negative five-year windows against 3,632 positive, and an accumulated return of 711%, above each ETF alone. The author of the post ran the same idea in a portfolio-backtest site (monthly, 2002-01 to 2024-03, US$ 10,000) and printed a table: EWZ 7.96% a year, the United States 9.38%, 80% United States / 20% Brazil 10.10%, with the 80/20 drawdown (51.67%) close to the United States' (50.84%). In the comments the author added that the result from 2015 is less optimistic, a commenter that with contributions it does not pay, and the author that perhaps other emerging markets would be better than Brazil alone.

This study rebuilds the question on the market store: the post's three portfolios over its own window; the video's window and its two claims (the 80/20 beats each fund; it minimizes the losing five-year windows at 20%); a grid of 21 mixes from 0% to 100% EWZ over two United States series (the total market, the post's "United States", and the S&P 500, the video's IVV), yearly rebalanced, in dollars over the whole life of EWZ; the same mixes in reais at the PTAX, the lens of an investor who spends in reais; the relative equity and the telltale (every holding period of 1, 3, 5 and 10 years) of the 80/20 and of EWZ against the United States alone; and since 2015. It is born of the Brazilian-investor lens of brazil/000 (the PTAX of the day) and sister of static-leverage/004, which asked the same question for VXUS. The bars are registered in `meta.yaml` (commit 1c04311) before any run. The only market data read before were dates, counts and, by the planner, the growth rates of SPYSIM, VTISIM and EWZ from 2001-12-31 to 2024-03-31, only to tell which series is the post's "United States" and that the store's EWZ already carries its dividends; no mix, rolling window, reais value or gate was looked at, so the bars are numbers written from the post and the video, not from the rebuilt series.

## Data & method

- **Series.** SPYSIM (S&P 500 total return, `reference`, 1885-03-20 to 2026-11-27), VTISIM (total US market, `reference`, 1926-06-30 to 2026-11-27), EWZ (`alpaca`, 2000-07-14 to 2026-11-27, 6,633 sessions; the close is adjusted for dividends) and the PTAX sell rate (`bcb` SGS 1). The common window `full` is 2000-07-14 to 2026-11-27, 26.4 years, with one hole over 5 days (2001-09-17, the closure after September 11). The post's "United States" is VTISIM (its market correlation is 1.00), the video's IVV is SPYSIM. EWZ of `alpaca` and `yfinance`'s adjusted close agree to 0.0001 points of growth rate (1.5e-6), but differ by up to 9.22% in one day, 2020-03-17 (the two vendors disagree on 2020-03-16 and 17 and the difference reverses).
- **One simulator.** A mix is one `oq_tools.core.sim.simulate` of two series at fixed weights, bought at the first close and rebalanced at the close of the last session of each calendar year (`period_ends(index, 'Yearly')`); the post does not state its rebalance, so yearly (the site's usual default) is an assumption, with monthly and none as robustness. Base cost is 5 bps of the traded value at every order. The dollar curve is simulated once; the lens in reais multiplies it by the PTAX of the last day up to each session. Nothing else is modelled: no tax, no IOF, no exchange spread (those are brazil/000 and brazil/001).
- **21 trials (`n_trials`).** The weight of EWZ in 0%, 10%, ..., 100% over VTISIM (11 mixes) and over SPYSIM (10 more: the 100% EWZ is the same series). They join the family `us-vs-ex-us-equity` (22 before, 43 now). Not trials: the reais lens, the post and video windows, the rolling windows, monthly and no rebalance, costs 2x and 3x, D+1, since 2015, the extension before 2000 and the breakpoints by entry date.
- **Statistics.** The post-window table is computed from month-end values the way the site prints them: growth rate over calendar days / 365.25, standard deviation of monthly returns times the square root of 12, best and worst complete calendar year, maximum drawdown of month-end values, Sharpe and Sortino from the monthly excess over CASHX (Sortino with the downside deviation of the excess). The windows are `oq_tools.core.relative.windows`: every holding period of 252 x years returns, entering on each session, so they overlap (the telltale's `independent` is the honest n). The share of losing windows is the share whose growth is below 1.
- **Identities, all inside the registered tolerances** (`results/summary.json`, `identities`): (i) the ratio of the 80/20 to the United States in reais equals the ratio in dollars (gap 6.7e-16; tolerance 1e-12); (ii) the 0% and 100% EWZ mixes with no cost equal their legs' curves (2.2e-16 and 2.2e-16; tolerance 1e-12); (iii) EWZ of `alpaca` against `yfinance`'s adjusted close, gap of growth rate 1.5e-6 (tolerance 5e-4).

## The post, redone

![US$ 10,000 in the post's three portfolios](assets/fig01-post-parity.png)

Window `post`: 2001-12-31 to 2024-03-28, 22.24 years, VTISIM as the United States, 80/20 rebalanced yearly, no cost.

| | EWZ post | EWZ store | US post | US store | 80/20 post | 80/20 store |
|---|---:|---:|---:|---:|---:|---:|
| Final (US$, from 10,000) | 54,920 | 54,807 | 73,581 | 74,326 | 84,989 | 85,655 |
| Growth rate a year | 7.96% | 7.95% | 9.38% | 9.44% | 10.10% | 10.14% |
| Standard deviation | 34.99% | 35.00% | 15.48% | 15.48% | 17.46% | 17.46% |
| Best calendar year | 121.86% | 121.99% | 33.45% | 33.49% | 47.98% | 48.03% |
| Worst calendar year | -54.30% | -54.32% | -36.98% | -36.96% | -40.44% | -40.43% |
| Maximum drawdown | -73.67% | -73.66% | -50.84% | -50.82% | -51.67% | -51.65% |
| Sharpe | 0.36 | 0.36 | 0.57 | 0.57 | 0.56 | 0.56 |
| Sortino | 0.54 | 0.54 | 0.83 | 0.84 | 0.83 | 0.83 |
| Correlation to the market | 0.59 | 0.60 | 1.00 | 1.00 | 0.94 | 0.95 |

H1 holds: every growth rate is within 0.30 points of the post's (the largest gap is +0.06) and every drawdown within 3.0 points (the largest is 0.02). The rebuild is the post's table within 0.06 points of growth rate and 0.02 of drawdown. Two of the things it relies on were inputs to the pre-registration (the post's "United States" is the total market, and EWZ in the store is dividend-adjusted), so they are confirmed by the parity but were not an independent test. The rebalance was not an input: a check added after the validation round (not registered) puts the 80/20 of this window under four frequencies, and the yearly one is the closest to the post's 10.10% and 47.98% best year (yearly 10.14% and 48.03%; quarterly 9.99% and 45.60%; monthly 9.87% and 45.35%; none 9.17% and 71.41%).

![Annual returns, 2002 to 2024](assets/fig02-annual-returns.png)

The annual returns follow the post's second image (read by eye: 2002 EWZ -36%, United States -20%, 80/20 -23%, here -36.3%, -20.5%, -23.6%; 2008 -54%, -37%, -40%, here -54.3%, -37.0%, -40.4%; 2015 EWZ -41%, here -41.8%). The mix is mostly the United States with a thin layer of EWZ's best years (2003: EWZ +117%, United States +31%, 80/20 +48%).

## The video, redone

Window `video`: 2003-02-03 to 2024-04-15, daily sessions, SPYSIM for IVV, no cost, 80/20 rebalanced yearly.

| claim | the video | store (total return) | bar | verdict |
|---|---:|---:|---|---|
| (a) accumulated return of the 80/20 above each fund alone | 711% | 80/20 +981%, United States +793%, EWZ +734% | above both | holds |
| (b) losing five-year windows of the 80/20 | 5.66% (218 of 3,850) | 0.37% (15 of 4,076) | 2.66% to 8.66% | **fails** |
| (c) weight of EWZ that minimizes them | 20% | 30% (0.17%) | 10% to 30% | holds |

H2 fails because of (b). The shape of the video is right (the share of losing five-year windows is U-shaped in the weight of EWZ: 8.68% at 0%, 2.23% at 10%, 0.37% at 20%, 0.17% at 30%, 1.59% at 40%, 43.2% at 100%), the level is not: the video's mix loses in a fraction of windows 15 times larger. Two readings fit the numbers; the first (bare prices) was checked after H2 failed and is not part of the registered plan, and the monthly and no-rebalance reruns below were added after the first validation round, also not registered: (1) the video's series are bare prices (a price-only data source leaves the funds' dividends out), or (2) its windows are counted differently (3,850 windows against 4,076). On the bare prices (SPY's price for IVV, EWZ's price, same window, same yearly rebalance; the other frequencies on total returns give 1.03% of losing windows with the best weight at 20% for monthly and 10.72% at 10% for none, so the bare prices stay the closest reading) the 80/20 loses in 5.37% of the five-year windows, the minimizing weight is 20% and the accumulated return is +565%: the video's 5.66% and 20%, with an accumulated return (+565%) below the video's 711%, which the window or the funds' series may explain. This is a likely explanation, not a proof.

## The mixes over 2000-2026

![Share of five-year holding periods that lose money](assets/fig04-loss-share-by-weight.png)

Window `full`, VTISIM leg, yearly rebalance, 5 bps. Dollars, then reais (the same dollar curves times the PTAX).

| weight EWZ | growth rate USD | volatility | max drawdown USD | losing 5y USD | growth rate BRL | max drawdown BRL | losing 5y BRL |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0% | 8.28% | 19.21% | -55.43% | 5.86% | 12.98% | -49.28% | 21.07% |
| 10% | 8.58% | 19.77% | -55.05% | 1.43% | 13.29% | -42.55% | 16.42% |
| 20% | 8.76% | 20.73% | -55.19% | 0.20% | 13.48% | -40.30% | 7.93% |
| 30% | 8.82% | 22.04% | -56.24% | 0.07% | 13.54% | -40.03% | 1.58% |
| 40% | 8.77% | 23.62% | -58.96% | 1.28% | 13.48% | -42.18% | 0.15% |
| 50% | 8.60% | 25.44% | -61.55% | 4.86% | 13.31% | -44.68% | 0.00% |
| 70% | 7.92% | 29.66% | -66.44% | 14.39% | 12.59% | -51.47% | 0.00% |
| 100% | 6.01% | 37.24% | -77.25% | 36.09% | 10.60% | -61.02% | 10.70% |

In dollars every mix from 10% to 60% EWZ has a higher growth rate than the United States alone and every mix from 10% to 50% a smaller chance of a losing five-year stretch, at the price of volatility (19.8% at 10%, 23.6% at 40%) and of a deeper drawdown from 30% (-56.2% at 30% against -55.4% at 0%, -77.3% for EWZ alone). The SPYSIM leg tells the same story (80/20: 8.67% against 8.14% for the S&P 500 alone, 0.32% of losing five-year windows against 8.28%). The curves in reais are 4.6 to 4.7 points higher (the dollar rose against the real over the window) and the ranking moves: the minimum of the losing-window share sits at 50% to 70% EWZ in reais (0.00%), not at 30%, because the United States alone lost money in 21.1% of the five-year windows in reais, and EWZ, which carries the real's moves in its dollar price, may offset part of that (a reading, not tested).

The correlation of monthly returns of the United States and EWZ over the window is 0.58 in dollars and -0.02 in reais; the rolling 36-month correlation in reais is below the one in dollars in every month, between -0.54 and 0.46 (dollars: -0.02 to 0.86).

![Correlation of the United States and EWZ](assets/fig06-rolling-correlation.png)

H5 holds in its first half (a gap of -0.60, bar -0.20) and fails in its second: the minimizer in reais is 50%, above the dollar's 30%.

## Relative equity and the telltale

![Relative equity against the United States alone](assets/fig03-relative-equity.png)

Against 100% United States, the 80/20 ends at 1.124 (+0.44 points a year as the annualized ratio of the two curves, (1.0876 / 1.0828) - 1, which is not the +0.48 difference of the two growth rates), is above 1 on 92.1% of the days after the first year, and its worst relative drawdown is -32.1% (from a peak ratio of 1.57); the lowest the ratio reached was 0.90, on 2002-10-16. EWZ alone ends at 0.571 (-2.10 points a year), is above 1 on 62.8% of the days and its relative drawdown is -92.0%: it won for years and gave it all back (the ratio fell to 0.455 on 2024-12-26). The ratio in reais is the same as in dollars (identity i).

Telltale (final ratio to the United States alone over every holding period, dollars and reais):

| holding period | independent windows | 80/20 above US | 80/20 median ratio | 80/20 P10 to P90 | EWZ above US | EWZ median ratio |
|---:|---:|---:|---:|---:|---:|---:|
| 1 year | 26.3 | 46.6% | 0.995 | 0.936 to 1.100 | 44.0% | 0.957 |
| 3 years | 8.8 | 50.2% | 1.001 | 0.870 to 1.242 | 40.2% | 0.893 |
| 5 years | 5.3 | 38.2% | 0.969 | 0.849 to 1.361 | 33.3% | 0.694 |
| 10 years | 2.6 | 34.7% | 0.925 | 0.765 to 1.488 | 27.6% | 0.425 |

![Ten-year ratio to the United States alone, by entry date](assets/fig05-ten-year-ratio.png)

H3 fails: the 80/20 ends above the United States alone in 34.7% of the ten-year holding periods (bar 50%), and the median ten-year ratio is below 1 (0.925). The paradox with the whole-window gain of +0.48 points a year is the entry date (see the figure and the table by entry year below): the gain was made by the earliest entries, the best ten-year ratio is 1.57 and the 4,113 windows are only 2.6 independent ones. H4 holds: the share of five-year windows that lose money is 0.20% for the 80/20 and 5.86% for the United States, a gap of -5.66 points.

## Since 2015, and by entry date

Window `since_2015` (2015-01-02 to 2026-11-27, dollars, VTISIM, base cost): the United States alone returns 12.66% a year, the 80/20 11.79% (gap -0.87 points, H6 holds) and EWZ 4.17%; maximum drawdowns -35.0% (United States), -38.2% (80/20) and -57.0% (EWZ). The author's remark in the comments ("from 2015 the results are less optimistic") is right, and it is not a story of one window: by the first session of each entry year the growth-rate gap of the 80/20 over the United States is

| entry | 2000-07-14 | 2005-01-03 | 2010-01-04 | 2015-01-02 | 2020-01-02 |
|---|---:|---:|---:|---:|---:|
| 80/20 less United States, points a year | +0.48 | +0.07 | -2.17 | -0.87 | -1.67 |
| losing five-year windows, United States | 5.86% | 1.41% | 0.00% | 0.00% | 0.00% |
| losing five-year windows, 80/20 | 0.20% | 0.00% | 0.00% | 0.00% | 0.00% |

The benefit in return exists only for the earliest entries (2000 and, marginally, 2005); from 2010 on the benefit in losing windows is zero (the United States alone has no losing five-year window from entry dates of 2010 on) and the cost is 0.9 to 2.2 points a year.

## Robustness

Gates (H7), on the daily excess `cumprod(1 + r_80/20 - r_VTISIM)` over `full`, at the family's n of 43 (ledger snapshot of 66 rows): of the 5 required gates two pass (the PBO, 0.473 over the 21 configurations, and the cost stress, Sharpe 0.127 at 1x, 0.127 at 2x and 0.126 at 3x); the deflated Sharpe fails (p = 0.941), the bootstrap's 99.9% interval for the Sharpe (-0.49 to 0.72) includes zero and the walk-forward has 4 of 8 positive windows (the first three and the seventh). The two monitoring gates fail (12 months: -1.14%; 3 months: -0.48%). The SPYSIM leg passes the same two. H7 holds. The table cell for the power (20 years, Sharpe 0.0, n 1,000) is 0.0, which reads as the false-pass rate of the five gates at this n; the cell for the expected Sharpe of 0.1 was clamped down to 0.0, so the chance of passing a small true edge was not measured.

| variant (leg) | 80/20 less United States, full window | ten-year windows above | losing 5y, gap | since 2015, gap |
|---|---:|---:|---:|---:|
| base (VTISIM) | +0.48 | 34.7% | -5.66 | -0.87 |
| cost 2x | +0.47 | 34.7% | -5.66 | -0.87 |
| cost 3x | +0.47 | 34.5% | -5.66 | -0.88 |
| D+1 | +0.53 | 35.5% | -5.66 | -0.82 |
| monthly rebalance | +0.23 | 31.2% | -5.45 | -0.99 |
| no rebalance | -0.37 | 27.6% | -1.84 | -1.22 |
| base (SPYSIM) | +0.53 | 35.5% | -7.97 | -0.96 |
| no rebalance (SPYSIM) | -0.35 | 27.9% | -2.83 | -1.27 |

The verdicts do not change in any variant: H3 fails (27.6% to 36.1% of the ten-year windows), H4 and H6 hold. Costs of 10 and 15 bps change the gap by 0.01 points (the mixes trade once a year). The delay of one session helps a little. The size of the edge depends on the rebalance: monthly halves it and with no rebalance it is negative (-0.37 points), so the full-window gain is tied to the yearly rebalance; a rebalancing premium of a volatile asset would fit, but the study did not test that mechanism.

Extension before 2000 (descriptive, not in the verdicts): with the Ibovespa (price only) over the PTAX as Brazil before 2000-07-14 and EWZ after, from 1994-07-05, the 80/20 returns 11.40% a year against 11.05% for the total market and 7.79% for Brazil, loses in 4.7% of the five-year windows against 10.5% for the United States, and ends above it in 51.2% of the ten-year windows (3.2 independent).

## Hypotheses

| | claim | bar | result |
|---|---|---|---|
| H1 | parity with the post | growth rate within 0.30 points, drawdown within 3.0 | **holds** (0.06 and 0.02 at most) |
| H2 | the video resolved | (a) above both, (b) 2.66% to 8.66%, (c) 10% to 30% | **fails** on (b): 0.37% |
| H3 | the mix wins the ten-year races | at least 50% of windows | **fails**: 34.7% |
| H4 | the mix loses less | share of losing five-year windows at most the United States' | **holds**: 0.20% against 5.86% |
| H5 | the reais lens | correlation at least 0.20 lower; minimizing weight at most the dollar's | **fails**: (a) holds (-0.60), (b) fails (50% against 30%) |
| H6 | since 2015 it is worse | growth-rate gap below 0 | **holds**: -0.87 points |
| H7 | the gates | at most 4 of 5 required | **holds**: 2 of 5 |

## What changed vs the original post

| item | the post (and the video) | rebuilt | why |
|---|---|---|---|
| Table of three portfolios, 2002-01 to 2024-03 | 7.96% / 9.38% / 10.10% a year; 73.67% / 50.84% / 51.67% drawdown | 7.95% / 9.44% / 10.14%; 73.66% / 50.82% / 51.65% | The same data within 0.06 points; the 0.06-point gap in the United States leg may be (not tested) the store's VTISIM (a simulated total market, no expense ratio) against the site's fund series |
| Rebalance | not stated | yearly, assumed | The site's usual default; it matters: with no rebalance the 80/20 is 0.37 points a year below the United States |
| United States leg | "EUA", 1.00 market correlation | VTISIM (total market); SPYSIM for the video | The planner's identification from the correlation, confirmed by the parity |
| EWZ | the site's fund series | `alpaca`'s dividend-adjusted close | Agrees with `yfinance`'s adjusted close to 1.5e-6 in growth rate |
| Video window | 2003-02-03 to April 2024; 3,850 windows | 2003-02-03 to 2024-04-15; 4,076 windows of 252 x 5 returns | The video's count is not reproducible from the summary; perhaps Economatica's calendar or its end date differs (untested) |
| Video: losing five-year windows of the 80/20 | 218 of 3,850 (5.66%) | 15 of 4,076 (0.37%) on total returns; 5.37% on bare prices | Bare prices (no dividends) come closest to it (5.37% against 5.66%); a likely, unproven explanation |
| Video: accumulated return | 711% | +981% on total returns; +565% on bare prices | Same reason |
| Video: weight that minimizes losses | 20% | 30% on total returns; 20% on bare prices | Same reason |
| Reais | not examined (dollars only) | correlation -0.02 against 0.58; the minimizing weight rises to 50% | The post and video are in dollars; a Brazilian investor spends reais |
| "From 2015 less optimistic" | a remark | -0.87 points a year since 2015; the return benefit exists only for the 2000 entry and, marginally, 2005 | Measured |
| "With contributions it does not pay" | a remark | not tested | Out of scope (contributions are brazil/001's tool) |
| Other emerging markets | a remark | not tested | Out of scope |

## Conclusion / what I'd run

What the numbers say, for a Brazilian who holds United States equities: a 20% to 30% slice of EWZ, rebalanced once a year, lowers the chance of a losing five-year stretch in dollars from 5.9% to about 0.2% and raised the growth rate by about 0.5 points a year over 2000-2026; in reais the effective hedge is bigger (21.1% of the five-year windows lose money in reais with only the United States, 7.9% with 20% EWZ, 0.0% with 50% to 70%). The price is more volatility (20.7% against 19.2% at 20%), a deeper drawdown from 30% EWZ and a result that does not hold by entry date: the edge was made by the earliest entries and since 2015 the mix costs 0.9 points a year. The 80/20 is not a better allocation than the total market, it is a different bet on the Brazilian cycle, and the video's headline (5.66% losing windows, 711%) rests on numbers this study cannot reproduce from total returns.

I would not hold an EWZ slice as a permanent core for the return. If I held one, it would be for the reais hedge, 20% to 30%, rebalanced once a year, with the Brazilian-resident costs of brazil/001 (spread, IOF, 30% withholding on EWZ's dividends, 15% on the gain) added: this study prices none of them and they cut into a 0.5-point edge. Do not read the result as advice to hold EWZ; read it as the shape of the question, and the answer to "does adding Brazil lower the loss risk" is yes in dollars and yes more in reais, while "does it raise the return" is "it did, for the earliest entries".

## Fund due diligence (Rule 6)

Read 2026-12-11 through search results (the issuer pages themselves were not opened); the net-assets figures are the latest dated ones the searches returned, older than a month for EWZ (2026-08-25), for IVV (2026-10-21) and for the VTI ETF class (2026-06-30); the three-year standard deviation of EWZ is of 2026-10-31 and the US$ 2.3 trillion of VTI (all share classes) has no date in the sources; the fee, index and risk lines are from the same pages.

- **EWZ** (iShares MSCI Brazil ETF, NYSE Arca): expense ratio 0.59%; about US$ 8.1 billion net assets on 2026-08-25, the latest figure the iShares and BlackRock pages gave (274.35 million shares at a NAV of US$ 30.06 on 2026-11-18 is about US$ 8.2 billion, an estimate); tracks the MSCI Brazil 25/50 Index (Net), a capped index that is not the Ibovespa; three-year standard deviation 24.08% (2026-10-31); no closure risk at this size. A US fund: a Brazilian resident pays the 30% withholding on its dividends and the Law 14,754 tax, none of which is in this study.
- **IVV** (iShares Core S&P 500 ETF): 0.03%; about US$ 890 billion (iShares UK page, 2026-10-21); S&P 500. The video's United States fund; this study uses SPYSIM in its place, a simulation with no fee.
- **VTI** (Vanguard Total Stock Market ETF): 0.03%; about US$ 2.3 trillion for the fund (all share classes; the ETF class US$ 663 billion on 2026-06-30); CRSP US Total Market Index (the Vanguard pages show a rename to a Morningstar index from July 2026). The post's United States leg is the total market; this study uses VTISIM.

None is recommended: the study holds them as the post's own legs.

## Caveats

- **EWZ is not the Ibovespa.** It tracks the MSCI Brazil 25/50 index in dollars with a 0.59% fee; the post's "Brazil" is EWZ, so this study's is too. The extension before 2000 uses the Ibovespa as a price index (no dividends) over the PTAX and is spliced by returns onto EWZ; it is descriptive.
- **Taxes, withholding, IOF and exchange spread are not modelled** (see brazil/001). The 30% American withholding on EWZ's dividends is the largest of them and is not in the store's adjusted close.
- **The lens in reais is the PTAX of the day.** The PTAX is a fixing of about 13:00 in Brasilia and the American close is later, so a daily return in reais mixes two clocks; it matters little for months and years.
- **The jump of the last days.** EWZ rose 9.81% from 2026-11-25 to 2026-11-27 in both vendors. The Ibovespa over the PTAX shows a rise of 12.4% in dollars in the same two sessions (+5.9% in reais), so the move is in the market, not an error of one vendor; the study keeps the window to 2026-11-27 and the figures end with that jump. The jump matters for the headline: cutting the window at 2026-11-25 the 80/20 returns 8.63% a year against 8.21% for the United States (+0.42 points, not +0.48; added after the validation round, not registered), and in reais 13.60% against 13.16% (+0.44), against 13.48% and 12.98% (+0.50) at the end of the window; the PTAX fell 5.77% in the same two sessions, which lowers every growth rate in reais. A 2020-03-16/17 disagreement of up to 9.22% in one day between the vendors reverses and is inside identity iii.
- **SPYSIM and VTISIM carry no expense ratio**, while EWZ carries 0.59%: the United States leg is favoured by the fee of IVV or VTI (0.03%) against the funds of the real world.
- **Overlapping windows.** The 4,113 ten-year windows are 2.6 independent ones; a share like 34.7% is a reading of one or two paths of history, not a frequency.
- **The video's numbers could not be reproduced and the explanation is a description added after the verdict.** The bare-price rerun was not in the registered robustness list; it is reported as a likely reason, not as a test.
- **The rebalance is assumed (yearly)**; the post does not state it, and the size of the edge depends on it (monthly: +0.23 points, none: -0.37).
- **No contributions and no other emerging markets**, both raised in the comments (out of scope).
- **Power.** The registered power cell of the gates at the family's n of 43 over 26.4 years is 0.0 (the Sharpe 0.1 column clamps down to Sharpe 0.0, so it is a false-pass rate): H7, which predicts a failure, was close to guaranteed, and the study does not measure the gates' power against a small true edge.

## Reproduce

```bash
uv run python studies/brazil/002-us-vs-ewz/src/run.py   # about 15 seconds; writes results/ and assets/
uv run python studies/brazil/002-us-vs-ewz/src/run.py --tables   # results/tables.md from results/summary.json, with no run
uv run pytest studies/brazil/002-us-vs-ewz/tests
```

The run reads SPYSIM, VTISIM and CASHX (`reference`), EWZ (`alpaca` and `yfinance`), SPY's price, the Ibovespa (`yfinance`) and the PTAX (`bcb` SGS 1) from the store; it is deterministic (seed 0) and writes nothing to the database.

## References

- Post #182, r/investimentos, 2024-04-16: [Investir nos EUA + BRASIL](https://www.reddit.com/r/investimentos/comments/1c5uj1y/investir_nos_eua_brasil/), with its three images and the video it cites (YouTube `bqETUIl-yE0`, summarised in comment 2.2).
- Studies brazil/000-brazilian-investor-brl (the PTAX convention) and static-leverage/004-ex-us-rolling-windows (the same question for VXUS); the repository's `oq_tools.core.sim`, `oq_tools.core.relative` and `oq_tools.validation`.
- Funds: [iShares EWZ](https://www.ishares.com/us/products/239612/ishares-msci-brazil-etf), [iShares IVV](https://www.ishares.com/us/products/239726/ishares-core-sp-500-etf-ivv), [Vanguard VTI](https://investor.vanguard.com/investment-products/mutual-funds/profile/VTI) (search results of 2026-12-11).

<!-- validation: Opus validator, 2 rounds, both keep-draft. Round 1: reproduction byte for byte, tests, numbers, pre-registration (one meta.yaml commit, 1c04311, before the run) and the code confirmed; 1 factual error (the relative-drawdown wording) and 4 claims of cause or mechanism stated as fact, fixed in cb2abf2 together with three post-hoc descriptive blocks, disclosed as unregistered. Round 2: reproduction, numbers, verdicts (identical before and after cb2abf2) and pre-registration confirmed again; 4 text and disclosure problems (the jump window is one session, not two; which video reading is post-hoc; the age of every net-assets figure of the due diligence; the H5 label in the TL;DR) and 8 cosmetic remarks, all applied in a3ac4cc. Nobody re-read the round-2 corrections (the limit is 2 rounds), so the status stays draft; the validator judged that after items 1 to 4 the report could be published without a new full round. To publish: re-read the diff of a3ac4cc, set `status: published`, regenerate the index (`uv run python -m oq_tools.report.studies`) and commit. -->
