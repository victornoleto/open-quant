---
title: "RSST vs RSSY: trend, carry or both? The live record since 2024, the carry premium that would justify the 50/50, and why there is no RSSYSIM"
slug: return-stacking/003-rsst-vs-rssy
date: 2026-12-08
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1y0fp69/rsst_vs_rssy_i_tested_return_stackeds_diversify/
  id: 1y0fp69
  date: 2026-11-19
series: return-stacking
asset_class: [us-equity, managed-futures, carry]
topics: [return-stacking, trend, carry, diversification, break-even]
related: [static-leverage/002-beat-spy-static-stacks, return-stacking/000-return-stacked-core, return-stacking/001-rssx-vs-gde, static-leverage/005-satellites-btc-scv-momentum]
---

# RSST vs RSSY: trend, carry or both?

**TL;DR**

- **All nine pre-registered bars pass: the post's answer reproduces.** On 628 sessions since RSSY's launch (2024-05-29 to 2026-11-27) the weekly correlation of the two overlays is -0.08 (90% interval -0.22 to +0.07), the 50/50 earns 11.4% a year against 12.7% for 100% RSST (Sharpe 0.44 for both, gap +0.00, interval -0.31 to +0.40), and the carry leg lost 5.0% a year. The post's numbers are matched in 83 of 90 cells, 7 outside (listed in What changed).
- **Break-even carry premium.** On 2000-2026 with a synthetic carry leg, the 50/50 beats 100% RSST only if carry earns about **1.43% a year before the 0.99% fee** (RSST 2 points below its simulation, the planning case) or **3.43%** (RSST as simulated). Inside the 35% slot of the F5 portfolio, after 15% tax, 1.71% and 3.73%. AQR's carry premium since 2000 is +3.22%, since 2016-11 it is -0.68%, and RSSY's own leg earned -5.0% a year.
- **The decision rule says keep 100% RSST, for the post's reason.** Splitting the slot wins in every path at AQR's 2000+ premium (P = 1.00, +0.28 points a year) but loses at a zero premium (-0.32 points); the correlation condition holds (upper end +0.07). The real window is too short to say more: no portfolio passes the required gates (power 0.0 on 2.5 years).
- **There is no long proxy of the carry leg.** AQR's All Macro Carry (C0) and its four classes in risk parity (C1) correlate 0.14 and 0.11 monthly with the real leg over 21 months (bar 0.70).
- **What did not carry over.** The post's "A3" claim flips to not confirmed because a new S&P 500 drawdown (2026-10-06 to 2026-11-20, -11.4%) crossed the registered 8% threshold only after the post's last session (2026-11-17) and the carry leg lost in it (-1.4%); the 2010+ break-even is 0.26%, not 0.6%.

## Why

The issuer (ReSolve with Tidal) argues that trend (RSST) and carry (RSSY) are uncorrelated, so a 50/50 of the two funds is "more robust". Post #3 tested the claims one by one, found the low correlation true and the profit missing, and turned the long-run question round: with no RSSYSIM, how much would carry have to earn for the 50/50 to beat RSST? The author keeps 35% of the portfolio in RSST and asked whether to split that slot. This study rebuilds all of it from the repository's data, with the bars fixed before the run, and adds the checks the post did not run (the beta grid a commenter asked for, the stress on the correlation, the rolling lens, the gates).

## Data & method

Series come from `oq_data.store` through `load_prices` (total return) on the sessions of SPYSIM; the last common session is 2026-11-27. T-bills are CASHX (BIL and IVV stop on 2026-11-06 in the database). Dates measured by the data check:

| Series | First date | Last date |
|---|---|---|
| RSST | 2023-09-06 | 2026-11-27 |
| RSSY | 2024-05-29 | 2026-11-27 |
| SPY | 1993-01-29 | 2026-11-27 |
| SPYSIM | 1885-03-20 | 2026-11-27 |
| CASHX | 1885-03-20 | 2026-11-27 |
| RSSTSIM | 1999-12-31 | 2026-11-27 |
| GDE | 2022-03-17 | 2026-11-27 |
| AVUV | 2019-09-26 | 2026-11-27 |
| SPMO | 2015-10-12 | 2026-11-27 |

- **Legs.** A leg is the fund's daily return minus SPYSIM's (beta 1, as in the post): trend = RSST - SPYSIM, carry = RSSY - SPYSIM. Correlations are weekly (Friday to Friday) with a stationary bootstrap (mean block 4 weeks; 21 sessions for daily series), 5,000 resamples, seed 7, 90% intervals.
- **Portfolios.** Five isolated mixes (100/0, 70/30, 50/50, 30/70, 0/100 of RSST/RSSY) and five slices of the 35% slot of F5 (GDE 30, SPMO 20, AVUV 15, and 35/0, 25/10, 17.5/17.5, 10/25, 0/35). Live: monthly rebalancing at the last close, 5 bps a side, no tax. The Sharpe is in excess of CASHX from daily returns times sqrt(252) (the window has 2.5 years, so the monthly convention of study static-leverage/005 would leave 30 observations).
- **Part B, no RSSYSIM.** The carry leg is synthetic: `c = a + beta_S (SPYSIM - CASHX) + beta_T trend + eta`. The betas come from a weekly regression of the real carry leg on the excess S&P 500 and the real trend leg (beta_S -0.207, beta_T +0.047, weekly R-squared 0.072, 130 weeks); eta is a stationary bootstrap (21 sessions) of the real daily residuals, scaled seed by seed so the whole leg has the real leg's 12.0% volatility; `a` fixes the arithmetic mean at mu minus the 0.99% fee. 1,000 seeds, the same draws at every premium of a grid from -3.0% to +8.0% (23 points). RSST is RSSTSIM (the reference site's trend series on the S&P 500, which carries its own 0.5% drag) less a haircut of 0 or 2 points a year. The break-even mu* is the smallest premium (linear interpolation) at which the median over seeds of the CAGR gain of the 50/50 over 100% RSST reaches zero; a second version asks for a positive gain in 95% of the seeds. In the slice, yearly rebalancing executed one session later, 5 bps, 15% tax on the yearly realised gain at average cost with no loss carried, in USD (`oq_tools.core.sim`'s rules), judged on the value after liquidation. The vectorised book that runs the 1,000 paths is tested against `sim.simulate` path by path.
- **Part C.** C0 is AQR's All Macro Carry scaled to 10% volatility by the whole-sample standard deviation; C1 mixes AQR's four carry classes with weights proportional to 1/volatility over the previous 36 months and the composite scaled to 10% by its previous 36 months. Each, less 0.99%/12 a month, against the real monthly carry leg over 2024-06 to 2026-02 (21 months).
- **Pre-registration.** `meta.yaml` was committed before any portfolio was run on market data (commit 750a603); 35 trials in the family `trend-carry-overlay` (46 with the 11 legacy variants), power 0.0 on the live window and 0.001 on 2000-2026 (the table of `oq_tools.validation.power` starts at 10 years, so the 2.5-year request has no cell).

## Part A: the live window (2024-05-29 to 2026-11-27)

| Portfolio | CAGR | Vol | Sharpe | Max DD | Years under water | $10,000 became |
|---|---|---|---|---|---|---|
| RSST100 | 12.70% | 25.1% | 0.44 | -30.8% | 1.20 | 13,472 |
| MIX70_30 | 11.97% | 21.5% | 0.44 | -30.2% | 1.23 | 13,257 |
| MIX50_50 | 11.39% | 19.6% | 0.44 | -29.8% | 1.25 | 13,086 |
| MIX30_70 | 10.74% | 18.3% | 0.43 | -29.4% | 1.30 | 12,895 |
| RSSY100 | 9.63% | 17.6% | 0.38 | -29.6% | 1.67 | 12,575 |
| SPY | 15.35% | 16.8% | 0.69 | -18.7% | 0.35 | 14,285 |

![Growth of $10,000 since RSSY's launch](assets/fig01-growth-live.png)

Both funds trail the S&P 500 over the window. Mixing lowers volatility (25.1% to 19.6% for the 50/50) and the drawdown slightly (-30.8% to -29.8%), costs 1.3 points of CAGR, and leaves the Sharpe unchanged.

| Pair | CAGR gap (pp) | 90% interval (pp) | P(gap > 0) | Sharpe gap | Sharpe 90% interval |
|---|---|---|---|---|---|
| MIX50_50>RSST100 | -1.31 | -10.3 to +7.1 | 0.38 | +0.00 | -0.31 to +0.40 |
| MIX50_50>RSSY100 | +1.77 | -6.8 to +9.8 | 0.66 | +0.06 | -0.40 to +0.46 |
| F5_RSSY17>F5 | -0.46 | -3.8 to +2.6 | 0.39 | +0.03 | -0.08 to +0.16 |
| RSST100>SPY | -2.66 | -14.7 to +12.8 | 0.38 | -0.25 | -0.69 to +0.19 |
| MIX50_50>SPY | -3.97 | -14.8 to +9.3 | 0.30 | -0.25 | -0.73 to +0.32 |

H2 holds (50/50 CAGR below RSST's, Sharpe interval holds zero), but the interval is wide enough to hold almost any answer: nothing here is significant.

### The two legs

| Measure | Value |
|---|---|
| Trend leg: mean a year / volatility / compounded | -0.6% / 13.5% / -3.6% |
| Carry leg: mean a year / volatility / compounded | -5.0% / 12.0% / -13.2% |
| Correlation, weekly (90% interval) | -0.08 (-0.22 to +0.07), 130 weeks |
| Correlation, daily (90% interval) | -0.07 (-0.15 to +0.02) |
| Correlation, monthly | +0.26 (31 months) |
| Rolling 63-session correlation: min / max / share below zero / March-April 2026 mean / latest | -0.54 (2024-10-01) / +0.48 (2026-09-28) / 70% / -0.01 / +0.29 |
| Beta to the S&P 500 by least squares: RSST / RSSY; weekly correlation of the legs with those betas | 1.33 / 0.81; +0.04 |
| Weekly correlation of each leg with the S&P 500 (trend / carry) | +0.45 / -0.25 |

![Legs compounded](assets/fig02-legs.png)
![Rolling correlation](assets/fig03-rolling-corr.png)

- **H1 holds:** the weekly correlation is -0.08 and its upper end +0.07, well under 0.50. The monthly figure (+0.26, 31 months) and the latest rolling value (+0.29) show the zero is not stable.
- **H3 holds:** the carry leg's mean is -5.0% a year (compounded -13.2%); the trend leg is -0.6%. RSST (beta 1.33 on the least-squares fit) is the more equity-like fund.
- **The post's comment asked for the legs with 0.9, 1.0 and 1.1 times the S&P 500 taken off each fund, each on its own.** The weekly correlation stays between -0.17 and 0.00 in all nine cells; the conclusion does not depend on the beta-1 convention:

| Trend leg subtracts | Carry leg 0.9x | Carry leg 1.0x | Carry leg 1.1x |
|---|---|---|---|
| 0.9x SPY | -0.03 | -0.10 | -0.17 |
| 1.0x SPY | -0.02 | -0.08 | -0.13 |
| 1.1x SPY | -0.00 | -0.05 | -0.08 |

### Who saved whom

| Episode | Window | S&P 500 | RSST | RSSY | 50/50 | Trend leg | Carry leg | Better leg | 50/50 drawdown shallower than both |
|---|---|---|---|---|---|---|---|---|---|
| E1 | 2024-07-31 to 2024-08-09 | -3.2% | -6.1% | -3.1% | -4.6% | -2.8% | 0.0% | carry | no |
| E2 | 2025-04-02 to 2025-04-08 | -12.1% | -19.0% | -16.9% | -18.0% | -7.6% | -5.4% | carry | no |
| E2r | 2025-04-08 to 2025-05-13 | 18.2% | 20.0% | 15.5% | 17.7% | 1.4% | -2.3% | trend | no |
| E3 | 2024-12-31 to 2025-12-31 | 17.8% | 19.9% | -3.5% | 7.7% | 2.8% | -18.3% | trend | no |
| E4 | 2025-12-31 to 2026-03-31 | -4.3% | -0.2% | 15.9% | 7.8% | 4.5% | 20.8% | carry | no |
| E5 | 2025-05-29 to 2026-05-29 | 29.8% | 56.4% | 48.6% | 53.1% | 21.5% | 13.9% | trend | yes |
| E6 | 2024-05-29 to 2025-05-29 | 13.7% | -8.8% | -13.4% | -11.1% | -19.0% | -24.1% | trend | no |
| E7 | 2024-07-16 to 2024-08-05 | -8.4% | -17.4% | -6.9% | -12.3% | -9.7% | 1.5% | carry | no |
| E8 | 2025-02-19 to 2025-04-08 | -18.7% | -29.0% | -23.6% | -26.4% | -12.1% | -6.0% | carry | no |
| E9 | 2026-01-27 to 2026-03-30 | -8.9% | -10.8% | 10.9% | -0.3% | -2.0% | 21.4% | carry | no |
| E10 | 2026-10-06 to 2026-11-20 | -11.4% | -16.6% | -12.5% | -14.6% | -5.7% | -1.4% | carry | no |

E7 to E10 are the drawdowns of the S&P 500 of 8% or more found by rule. E10 started inside the post's window (peak 2026-10-06) but crossed the 8% threshold only after its last session (2026-11-17).

![Episodes](assets/fig04-episodes.png)

- **H4 holds: trend lost in every one of the four S&P 500 drawdowns** (-9.7%, -12.1%, -2.0%, -5.7%), and RSST fell more than the S&P 500 each time.
- **Carry's only big save is the first quarter of 2026** (E4, +20.8%; E9 is inside it, +21.4%); it lost 18.3% in 2025 and 5.4% in the tariff fall (E2), where the two overlays lost together.
- **The 50/50 had the shallower drawdown than both funds only in E5**, the issuer's own showcase year (the 12 months of claim A1); in the year before (E6) it lost 11.1% while the S&P 500 made 13.7%.

![Drawdowns](assets/fig05-drawdowns.png)

| Year | SPY | RSST100 | MIX50_50 | RSSY100 |
|---|---|---|---|---|
| 2024 | 12.5% | -0.5% | 0.3% | 1.1% |
| 2025 | 17.8% | 19.9% | 7.7% | -3.5% |
| 2026 | 7.7% | 13.0% | 21.2% | 29.0% |

2024 and 2026 are partial years (from 2024-05-29, to 2026-11-27).

### The slice of the F5 portfolio

| Slice | RSST / RSSY in the slot | CAGR | Vol | Sharpe | Max DD |
|---|---|---|---|---|---|
| F5 | 35 / 0 | 19.27% | 22.3% | 0.72 | -22.5% |
| F5_RSSY10 | 25 / 10 | 19.01% | 21.2% | 0.74 | -21.9% |
| F5_RSSY17 | 17.5 / 17.5 | 18.81% | 20.4% | 0.75 | -21.5% |
| F5_RSSY25 | 10 / 25 | 18.59% | 19.6% | 0.76 | -21.1% |
| F5_RSSY35 | 0 / 35 | 18.28% | 18.7% | 0.77 | -20.5% |

Each step toward RSSY lowers volatility (22.3% to 18.7%), the drawdown (-22.5% to -20.5%) and the CAGR (19.27% to 18.28%), and raises the Sharpe from 0.72 to 0.77, inside the noise (F5_RSSY17 against F5: Sharpe +0.03, interval -0.08 to +0.16).

### Relative to the S&P 500 (the telltale)

| Fund | Years | Windows | Share > 1 | P10 ratio | Median ratio | Worst | Note |
|---|---|---:|---|---|---|---|---|
| RSST100 | 1 | 250 | 0.97 | 1.03 | 1.14 | 0.99 | — |
| RSST100 | 2 | — | — | — | — | — | 628 common sessions (warmup 126) do not cover one window of 2 years (504 returns) |
| MIX50_50 | 1 | 250 | 0.78 | 0.93 | 1.15 | 0.90 | — |
| MIX50_50 | 2 | — | — | — | — | — | 628 common sessions (warmup 126) do not cover one window of 2 years (504 returns) |
| RSSY100 | 1 | 250 | 0.74 | 0.84 | 1.13 | 0.81 | — |
| RSSY100 | 2 | — | — | — | — | — | 628 common sessions (warmup 126) do not cover one window of 2 years (504 returns) |

Over 1-year holding windows that start after a 126-session warm-up, RSST ended ahead of the S&P 500 in 97% of 250 windows, the 50/50 in 78% and RSSY in 74%. The 2-year windows the pre-registration asked for do not fit in 2.5 years, and the 1-year windows overlap heavily, so this is a description, not evidence.

## ReSolve's claims

The claims and their rules were written into `meta.yaml` before the run:

| Claim | What the issuer says | Data | Verdict |
|---|---|---|---|
| A1 | RSST +57.06% and RSSY +48.48% in the 12 months to 2026-05-29, each more than 18 points above the S&P 500 (about +29.8%) | RSST 56.4%, RSSY 48.6%, S&P 500 29.8% | confirmed |
| A2 | the trend and carry overlays have low correlation, and turned negative during the Iran war | weekly -0.08 (-0.22 to +0.07); rolling March-April 2026 mean -0.01 | confirmed |
| A3 | carry has low correlation to stocks and positive returns in prolonged equity drawdowns | correlation with the S&P 500 -0.25; carry leg positive in 3 of 6 episodes | not confirmed |
| A4 | in the 12 months to May 2026 the 50/50 (rebalanced yearly) had less volatility and a smaller maximum drawdown than each fund | max drawdown 50/50 -6.9%, RSST -11.7%, RSSY -7.4%; vol 15.8%, 22.2%, 13.3% (the 50/50 is less volatile than RSST but not than RSSY alone) | confirmed (registered rule: volatility below the mean of the two) |
| A5 | in the 12 months to May 2025 both overlays did badly at the same time, with zero correlation | E6 legs: trend -19.0%, carry -24.1%; 50/50 -11.1% against the S&P 500 13.7%; weekly correlation -0.00 | confirmed |
| A6 | carry was net short equities from July 2025 to March 2026 while trend was long | weekly beta: carry -0.47, trend +0.89 | confirmed |
| A7 | the carry leg was 'frustrating, arguably disappointing' from launch to the end of 2025 | carry leg to 2025-12-31 -26.8% | confirmed |
| A8 | combined, trend and carry are 'more robust' than either alone | Sharpe gap of the 50/50 against RSST +0.00 (90% -0.31 to +0.40) | not confirmed |

The issuer's numbers in A1, A5 and A7 are accurate; A4 holds under the registered rule, but taken literally (less volatile than each fund) it fails against RSSY alone (15.8% against 13.3%). The one the marketing leaves out is A8: the 50/50 has the same Sharpe as RSST, and the showcase window (E5) is the best of the eleven episodes for both funds (RSST 56.4%, RSSY 48.6%), while the year before it (E6) is negative for both. A3 reads "not confirmed" here and "confirmed" in the post: the rule asks for a positive carry leg in most of the episodes E1, E2 and E7 onwards; the leg is positive in E1, E7 and E9 and negative in E2, E8 and E10, so with E10 added it is 3 of 6, not a majority (3 of 5 without it, a majority only because E1's carry leg is +0.04%). The substance did not change: the carry leg's correlation with the S&P 500 is -0.25 and its gains are concentrated in one episode (E9).

## Part B: how good does carry need to be? (2000 to 2026, no RSSYSIM)

The reference trend leg (RSSTSIM minus SPYSIM) earned 4.02% a year with 13.3% volatility over 2000-2026; the S&P 500 over the same days 8.15% a year, Sharpe 0.40, maximum drawdown -55.1%. The synthetic carry leg has the real leg's 12.0% volatility, a median weekly correlation of +0.074 with the trend leg (the real one is -0.08) and the betas of the method section.

| RSST assumption | Isolated, median rule | Isolated, P >= 0.95 | F5 slice, median rule (tax) | F5 slice, P >= 0.95 | Closed form | Trend premium before the fee | Break-even Sharpe |
|---|---|---|---|---|---|---|---|
| RSST 2 points below its simulation (planning case) | 1.43% | 1.79% | 1.71% | 1.99% | 1.39% | 3.01% | 0.12 |
| RSST as simulated | 3.43% | 3.79% | 3.73% | 3.99% | 3.39% | 5.01% | 0.29 |

![Break-even carry premium](assets/fig06-break-even.png)

- **H5 holds:** mu* (1.43%) lies between AQR's carry premium since 2016-11 (-0.68%) and since 2000 (+3.22%). The 50/50 pays only if carry returns to its 2000-2016 form; at the decade's record or at zero it does not.
- **H6 holds:** the trend premium before the fee, net of the 2-point haircut, is 3.01%; subtract mu* and diversification is worth 1.58 points a year of carry premium (bar 1.0). Without diversification the carry would have to match trend's net 3.01%.
- **H7 holds:** the closed form (growth = 252 x (mean - variance / 2) of the two daily-rebalanced portfolios) gives 1.39% and 3.39%, within 0.04 points of the simulated 1.43% and 3.43% (bar 0.5).
- **Sharpe terms:** a break-even of 0.12 (planning case) to 0.29 (raw simulation) at 12% volatility.
- **The P >= 0.95 column is conditional on the premium.** Each synthetic path earns exactly the assumed premium, so the percentile bands show path noise, not uncertainty about the premium; 27 years of a 12%-volatility series pin an average only to about +-2.3 points (one standard error). That is why the break-even, not the win rate, is the headline.

### Named premium scenarios (isolated, median over the 1,000 seeds, RSST 2 points below)

| Premium scenario | RSST100 CAGR (median) | MIX50_50 CAGR (median) | RSSY100 CAGR (median) | Sharpe RSST / 50-50 / RSSY | Max DD RSST / 50-50 / RSSY |
|---|---|---|---|---|---|
| aqr_2016 (-0.68%) | 9.4% | 8.3% | 6.4% | 0.42 / 0.41 / 0.32 | -48.8% / -47.6% / -52.9% |
| zero (0.00%) | 9.4% | 8.7% | 7.1% | 0.42 / 0.43 / 0.36 | -48.8% / -47.3% / -51.9% |
| aqr_2000 (3.22%) | 9.4% | 10.4% | 10.6% | 0.42 / 0.51 / 0.53 | -48.8% / -46.0% / -48.5% |
| aqr_1926 (5.32%) | 9.4% | 11.6% | 13.0% | 0.42 / 0.57 / 0.64 | -48.8% / -45.2% / -46.5% |
| S&P 500 over the same days | 8.1% | — | — | 0.40 | -55.1% |

### The slot of the F5 portfolio, after tax

| Scenario | Slice | F5 CAGR after tax (median) | Slice CAGR | Gain (pp) | P(beats F5) |
|---|---|---|---|---|---|
| aqr_2016 | F5_RSSY10 | 11.04% | 10.79% | -0.25 | 0.00 |
| aqr_2016 | F5_RSSY17 | 11.04% | 10.59% | -0.44 | 0.00 |
| aqr_2016 | F5_RSSY25 | 11.04% | 10.39% | -0.65 | 0.00 |
| aqr_2016 | F5_RSSY35 | 11.04% | 10.09% | -0.95 | 0.00 |
| zero | F5_RSSY10 | 11.04% | 10.86% | -0.17 | 0.00 |
| zero | F5_RSSY17 | 11.04% | 10.72% | -0.32 | 0.00 |
| zero | F5_RSSY25 | 11.04% | 10.56% | -0.47 | 0.00 |
| zero | F5_RSSY35 | 11.04% | 10.34% | -0.69 | 0.00 |
| aqr_2000 | F5_RSSY10 | 11.04% | 11.20% | +0.17 | 1.00 |
| aqr_2000 | F5_RSSY17 | 11.04% | 11.32% | +0.28 | 1.00 |
| aqr_2000 | F5_RSSY25 | 11.04% | 11.42% | +0.39 | 1.00 |
| aqr_2000 | F5_RSSY35 | 11.04% | 11.54% | +0.51 | 1.00 |
| aqr_1926 | F5_RSSY10 | 11.04% | 11.43% | +0.40 | 1.00 |
| aqr_1926 | F5_RSSY17 | 11.04% | 11.72% | +0.68 | 1.00 |
| aqr_1926 | F5_RSSY25 | 11.04% | 11.99% | +0.96 | 1.00 |
| aqr_1926 | F5_RSSY35 | 11.04% | 12.35% | +1.31 | 1.00 |

The sign of every slice is the same: it depends on the premium, never on the size of the split. The grid only shows the shape of the curve; only F5_RSSY17 enters the rule.

### The decision rule (fixed before the run)

| Condition | Value | Holds |
|---|---|---|
| 1. F5_RSSY17 beats F5 in at least 95% of paths at the AQR 2000+ premium | P = 1.00 (median gain +0.28 pp) | yes |
| 2. median gain at a zero premium is at least zero | -0.32 pp | no |
| 3. the 90% interval of the weekly correlation of the legs stays below 0.50 | upper end +0.07 | yes |
| Verdict | keep_rsst | — |

**H8 holds: the rule says keep 100% RSST, and rule 2 is the one that fails**, as in the post. In the real window, the split lowered the slot's volatility and drawdown and its CAGR (F5 table above).

## Part C: is there a proxy of the carry leg?

| Candidate | Months | Monthly correlation | Gap in the mean (pp a year) | Tracking error | 2025: candidate / real | Jan-Feb 2026: candidate / real | Passes 0.70 |
|---|---:|---|---|---|---|---|---|
| C0 | 21 | 0.14 | +12.0 | 14.8% | -9.6% / -18.3% | 5.2% / 7.9% | no |
| C1 | 21 | 0.11 | +9.2 | 18.6% | -15.5% / -18.3% | 4.7% / 7.9% | no |

AQR's carry premium, scaled to 10% volatility, is 5.32% a year over 1926+, 3.22% over 2000+ and -0.68% over 2016-11+.

![AQR against the real leg](assets/fig07-proxy.png)

**H9 holds: neither candidate comes close to 0.70.** Both have the right sign in 2025 and in January-February 2026 and miss the size, and AQR's series ends in 2026-02, so the evidence is 21 months. The issuer's index is not public: no public series tested reproduces the leg, with a weaker test than the legacy one (monthly here; the legacy's other candidates are not rebuilt).

## Robustness

**Live window** (the 2.5-year window does not allow more than to check that the sign does not move):

| Variant | RSST100 CAGR | MIX50_50 CAGR | RSSY100 CAGR | F5 CAGR | F5_RSSY17 CAGR | 50/50 CAGR below RSST |
|---|---|---|---|---|---|---|
| base | 12.7% | 11.4% | 9.6% | 19.3% | 18.8% | yes |
| no_cost | 12.7% | 11.4% | 9.6% | 19.3% | 18.8% | yes |
| cost_2x | 12.7% | 11.4% | 9.6% | 19.2% | 18.8% | yes |
| cost_3x | 12.7% | 11.4% | 9.6% | 19.2% | 18.8% | yes |
| d_plus_1 | 12.7% | 11.4% | 9.6% | 19.2% | 18.7% | yes |
| yearly | 12.7% | 11.5% | 9.6% | 19.6% | 19.5% | yes |

**Break-even** (main haircut, isolated unless said):

| Sensitivity | mu* with RSST 2 points below | mu* with RSST as simulated |
|---|---|---|
| normal_noise | 1.44% | 3.44% |
| correlation_stress | 1.43% | 3.43% |
| window_2010 | 0.26% | 2.26% |
| no_cost (RSST 2 points below) | 1.41% | — |
| cost_2x (RSST 2 points below) | 1.45% | — |
| cost_3x (RSST 2 points below) | 1.47% | — |
| d_plus_1 (RSST 2 points below) | 1.36% | — |
| yearly (RSST 2 points below) | 1.61% | — |
| slice_pre_tax (RSST 2 points below) | 1.65% | — |

- **Normal noise** instead of the bootstrapped residuals changes nothing (1.44%): the result is arithmetic of means and variances, not an artefact of the noise.
- **Correlation stress.** The registered stress raises beta_T until the synthetic correlation reaches the upper end of the real interval (+0.07). The synthetic correlation (median weekly +0.074) already is there, so the stress is the base case (1.43%): a higher correlation than the live interval allows is not tested, which is a gap.
- **Costs, D+1 and yearly rebalancing** move mu* by less than 0.2 points; yearly rebalancing and the pre-tax slice are the only ones above 1.6%.
- **2010+:** the break-even falls to 0.26% (2.26% raw) because trend's premium falls in that window, so the carry bar is lower there; the post had about 0.6% (listed as outside in the next section).

**Gates** (`oq_tools.validation`, the five required: PBO, DSR, walk-forward, bootstrap, cost stress, with the family's n = 46):

| Window | Series | PBO | DSR p (family n) | Walk-forward | Passes | Required five pass |
|---|---|---|---|---|---|---|
| live | RSST100 | 0.505 | 0.899 | 6/8 | walk_forward, cost_stress, oos_block | no |
| live | MIX50_50 | 0.505 | 0.887 | 5/8 | cost_stress, oos_block | no |
| live | RSSY100 | 0.505 | 0.899 | 5/8 | cost_stress, oos_block | no |
| live | F5 | 0.505 | 0.793 | 6/8 | walk_forward, cost_stress, oos_block | no |
| live | F5_RSSY17 | 0.505 | 0.772 | 6/8 | walk_forward, cost_stress, oos_block | no |
| long | RSST100 | 0.083 | 0.351 | 6/8 | pbo, walk_forward, bootstrap, cost_stress, oos_block | no |
| long | F5 | 0.083 | 0.123 | 7/8 | pbo, walk_forward, bootstrap, cost_stress, oos_block | no |

No series passes the required gates: the deflated Sharpe fails everywhere (p 0.12 to 0.90) and the live PBO is 0.505. This is expected: the live window has 2.5 years (the power of the gates there is zero), and the long window is RSSTSIM, a simulation, not a track record. The gates are reported, not used as evidence either way: this study does not propose a new portfolio.

## What changed vs the original post

The post's windows end on 2026-11-17 (live) and 2026-10-26 (long). The comparison below re-runs both on the post's windows ("post window"); the study's own windows run to 2026-11-27. A cell is `within` when the rebuilt value is within the tolerance of `meta.yaml` (the 90 cells are in `results/tables.md`, `parity_table`; the four decision-rule cells compare with the study window): **83 of 90 are within**.

| Item | Post | Rebuilt (post window) | Rebuilt (to 2026-11-27) | Why |
|---|---|---|---|---|
| CAGR RSST / 50/50 / RSSY / SPY | 13.4 / 11.5 / 9.2 / 15.7% | 13.41 / 11.52 / 9.19 / 15.80% | 12.70 / 11.39 / 9.63 / 15.35% | the sessions after 2026-11-17: S&P 500 -0.6%, RSST -1.2%, RSSY +1.3%, which pulls the window CAGR down for RSST and up for RSSY |
| Sharpe 50/50 / RSST | 0.45 / 0.47 | 0.450 / 0.468 | 0.44 / 0.44 | window |
| $10,000 became (SPY / RSST / 50/50 / RSSY) | 14.3k / 13.6k / 13.1k / 12.4k | 14.37k / 13.64k / 13.08k / 12.42k | 14.29k / 13.47k / 13.09k / 12.58k | outside the tolerance applied in `run.py` (0.01 thousand dollars, reusing the leg-return tolerance; tighter than the post's rounding to $100); the differences are at most $66 |
| Weekly correlation (90% interval) | -0.06 (-0.21 to +0.09) | -0.07 (-0.22 to +0.08) | -0.08 (-0.22 to +0.07) | bootstrap draws, window |
| Carry / trend leg a year | -5.6% / -0.2% | -5.7% / -0.3% | -5.0% / -0.6% | window |
| Rolling 63-session min / max / share below zero | -0.54 / +0.48 / 70% | -0.54 / +0.48 / 71% | -0.54 / +0.48 / 70% | |
| Least-squares betas RSST / RSSY; correlation with them | 1.36 / 0.81; +0.05 | 1.36 / 0.82; +0.04 | 1.33 / 0.81; +0.04 | |
| A1 (RSST, RSSY, S&P 500) | 56.4 / 48.6 / 29.7% | 56.4 / 48.6 / 29.8% | the same (window ends in May) | price against NAV |
| A6 weekly beta carry / trend | -0.53 / +0.80 | -0.47 / +0.89 | the same | **outside**: the post's regression is not documented (the legacy may have used SPY minus BIL or another week alignment); both signs hold |
| Episodes E1 to E9, trend and carry legs | listed in the post | all 20 within 1 point | | |
| F5 vol / drawdown / CAGR / Sharpe, then with RSSY17 | 21.8 to 19.9% / -22.5 to -21.5% / 20.7 to 20.0% / 0.78 to 0.81 | 21.8 to 19.9% / -22.5 to -21.5% / 20.7 to 20.0% / 0.78 to 0.81 | 22.3 to 20.4% / -22.5 to -21.5% / 19.3 to 18.8% / 0.72 to 0.75 | the later window |
| Betas of the synthetic carry; volatility | -0.20, +0.05; 12% | -0.207, +0.047; 12.0% | | |
| mu* isolated, planning case / raw | 1.6 / 3.6% | 1.55 / 3.55% | 1.43 / 3.43% | the extra months lower RSSTSIM's trend premium |
| mu* with P >= 0.95 | 2.0 / 4.0% | 1.97 / 3.97% | 1.79 / 3.79% | |
| mu* F5 slice with tax, planning case / raw | 1.9 / 3.9% | 1.83 / 3.84% | 1.71 / 3.73% | tax in USD here (the post's is Brazilian, in BRL) |
| Closed form | 1.5 / 3.5% | 1.51 / 3.51% | 1.39 / 3.39% | |
| Trend premium before the fee | 3.1 / 5.1% | 3.12 / 5.12% | 3.01 / 5.01% | |
| mu* in 2010+ (planning case) | 0.6% | | 0.26% | **outside**: the post does not give its window start; here 2010-01-04 |
| AQR premium 1926+ / 2000+ / 2016-11+ | 5.3 / 3.2 / -0.7% | 5.32 / 3.22 / -0.68% | | the convention reproduces exactly |
| Rule: P, median gain, zero-premium gain, correlation upper end | 1.00, +0.25, -0.35 pp, +0.09 | not recomputed | 1.00, +0.28, -0.32 pp, +0.07 | the rule is run on the study window only |
| Break-even Sharpe, planning case / raw | 0.13 / 0.30 | not recomputed | 0.12 / 0.29 | window |
| Best proxy correlation | the legacy's candidates (weekly) | | 0.14 (C0), 0.11 (C1), monthly | only C0 and C1 are rebuilt: the others need futures curves, foreign short rates and holdings that the database does not have |

- **Not reproduced:** the holdings-based legacy candidates (C2 to C4) and RSBY; BIL as cash (CASHX here); the Brazilian tax in BRL (USD here).
- **Added** (not in the post): E10 and the rule that finds drawdowns, the relative lens, the gates, and the registered stress on costs, D+1 and yearly rebalancing.

## Conclusion / what I'd run

**Keep 100% RSST in the slot; do not split it.** The two overlays are uncorrelated, as the issuer says, but uncorrelated is not profitable: over 2.5 years the carry leg lost 5% a year and the 50/50 has no Sharpe edge. The split needs carry to earn about 1.4% a year before the 0.99% fee (1.7% in the taxed slot), which is between AQR's two decades, so the bet is on the decade; at AQR's 2000+ premium the split wins every path by 0.28 points, at zero it loses by 0.32. The real leg has not shown it yet. What would change this: two to three more years of RSSY with a mean above about 0.4% net of the fee (break-even less 0.99%), or the real RSST converging on its simulation (which raises the bar to 3.4%).

## Due diligence (Rule 6), read on 2026-12-08

Funds in the portfolio that this study keeps or tests: RSST and RSSY (the slot), and, in F5, GDE, SPMO and AVUV.

- **RSST** ([issuer page](https://www.returnstackedetfs.com/rsst-return-stacked-us-stocks-managed-futures/), "as of 12/07/2026", holdings file dated 12/08/2026): net assets $528.59 million, NAV $31.89; expense ratio 0.99%; inception 2023-09-05; adviser Tidal Investments LLC, sub-advisers Newfound Research LLC and ReSolve Asset Management Inc. (non-discretionary), futures adviser ReSolve Asset Management SEZC (Cayman); NAV return as of 2026-11-30: one year 16.53%, three years 19.08% a year, since inception 16.78% a year. Holdings (CSV): SPYM 75.82% and S&P 500 e-mini 26.33%; managed futures short US 2-year notes (-79.45% notional), euro (-76.36%), 5-year notes (-31.80%), Australian dollar (-21.55%), sterling (-19.33%); long FTSE 100 4.57%, Bund 2.41%, soybeans 1.99%, WTI 1.78%. Money-market fund 16.55%. The page says the managed-futures sleeve is 30% top-down and 70% bottom-up replication.
- **RSSY** ([issuer page](https://www.returnstackedetfs.com/rssy-return-stacked-us-stocks-futures-yield/), "as of 12/07/2026", holdings file dated 12/08/2026): net assets $98.98 million, NAV $24.29; expense ratio 0.99%; inception 2024-05-28; same advisers; NAV return one year 24.02%, since inception 9.90% a year (as of 2026-11-30). Holdings: IVV 75.90% and e-mini 21.92%; long Australian dollar 15.43%, soybeans 15.06%, coffee 10.57%, long gilt 9.37%; short Canadian dollar (-22.19%), euro (-21.56%), yen (-21.04%), sterling (-16.25%), wheat (-12.64%). Money-market fund 15.53%. The page's disclosure link points to an "rssb" prospectus URL (a copy error on the issuer's side). The fund is small (about a fifth of RSST's assets); no closure or liquidation notice was found.
- **Filings.** The 2026 filings that matter are the 497 of 2026-03-20, which added ReSolve Asset Management Inc. as an execution sub-adviser, and the 497K of 2026-04-27 ([497](https://www.sec.gov/Archives/edgar/data/1924868/000199937126006520/returnstacked-497_032026.htm)); they are cited from the post and the legacy study, not re-read. The EDGAR list for Tidal Trust II (CIK 1924868) read today covers 2026-11-16 to 2026-12-04 and the filings opened there concern only another fund (CCLO); no RSST or RSSY filing was found in that window. No N-CSR was read.
- **Closure, merger, manager change:** none found on the issuer's pages, the EDGAR list or one web search (a general search of 2026-12-08 returned only aggregator pages). It is a check by absence, not a news review.
- **GDE:** the due diligence of study static-leverage/005 (2026-12-08) applies; it was read the same day.
- **SPMO and AVUV** (read on 2026-12-14): SPMO has an expense ratio of 0.13% net and net assets of $19.85 billion ([Yahoo Finance quote](https://finance.yahoo.com/quote/SPMO/), as-of date not printed; the [Invesco page](https://www.invesco.com/us/en/financial-products/etfs/invesco-sp-500-momentum-etf.html) loads its figures by script and showed none); the [SEC 497K of 2026-06-10](https://www.sec.gov/Archives/edgar/data/1378872/000119312526265086/d21745d497k.htm) records only a portfolio manager leaving on 2026-07-01. AVUV has an expense ratio of 0.25% gross and net as of 2026-01-01 and is actively managed with no index ([Avantis page](https://www.avantisinvestors.com/avantis-investments/avantis-us-small-cap-value-etf/)), with net assets of $32.06 billion ([Yahoo Finance quote](https://finance.yahoo.com/quote/AVUV/)). No change in expense ratio, index or status since the previous reading, and no merger or closure found: nothing changes for the F5 legs.
- **Not verified:** the issuer pages and holdings were fetched by a web-reading agent, which did no news review; the check for closure or manager change is by absence.
- **Historical or reference only (no due diligence):** SPY and SPYSIM, SPYM and IVV (the funds' equity base), BIL, AQR's series, and RSBY (not in the database).

## Caveats

- **History-only series without due diligence:** SPY, SPYSIM, SPYM, IVV, BIL, AQR's series (reference data) and RSBY (not in the database); see the Due diligence section.
- **The live window is 2.5 years** and a single episode (E9) carries the carry leg's gains; every interval crosses zero. The real window cannot pass the gates (power 0.0).
- **The synthetic leg is not RSSY.** It copies the real leg's volatility, its beta to the S&P 500 and to trend, and its residuals; the premium is a scenario. The question it answers is "what would carry need to earn?", not "what will it earn?". Its weekly correlation with trend (+0.074) is slightly above the real one (-0.08), and a higher correlation is not run.
- **RSSTSIM is the reference site's trend series, not ReSolve's model**; the planning haircut of 2 points a year stands for the gap the real RSST has shown (about 4 points, about 1.9 of them structural: the figures come from the pre-registered legacy analysis, `meta.yaml`, not from this study's runs). The two haircuts bracket it, they do not measure it.
- **Tax is USD, in `oq_tools.core.sim`'s rules**, not the post's Brazilian tax in BRL; the isolated portfolios and the live ones are pre-tax, as in the post.
- **Price against NAV:** returns are total returns of the database's prices, the issuer quotes NAV; the claims table allows 1 point for it.
- **The 2-year windows of the relative lens do not fit in the live window** (reported as such in the table).
- **Legacy trials not rebuilt:** the proxy candidates C2, C2m, C3 and C4, the RSBY leg and the three leg sensitivities of the legacy (11 trials counted in the family, 46 in all); the database has no futures curves, no foreign short rates, no holdings history and no RSBY.

## Reproduce

```sh
systemd-run --user --scope -p MemoryMax=10G -p MemorySwapMax=0 uv run python studies/return-stacking/003-rsst-vs-rssy/src/run.py
uv run pytest -q -p no:cacheprovider studies/return-stacking/003-rsst-vs-rssy/tests
```

The run writes `results/summary.json`, `results/tables.md` and `assets/fig01` to `fig07` (about 2.5 minutes; the figures need a session where the browser opens, not `--pipe`). Two runs give the same files byte for byte.

## References

- Post: r/LETFs 1y0fp69 (2026-11-19), and its comments (the beta sensitivity of 0.9/1.0/1.1; the origin of the missing RSSYSIM).
- Studies static-leverage/002 (RSSTSIM, expense-ratio rule), return-stacking/000 (the GDE/RSST dial, RSST due diligence), return-stacking/001 and static-leverage/005 (the F5 legs and the due diligence of GDE).
- Issuer pages and holdings files of RSST and RSSY (2026-12-07 and 2026-12-08); the issuer and SEC pages of SPMO and AVUV (2026-12-14); the SEC filing of 2026-03-20 (497); the ReSolve webinar, podcasts and RSSY brief cited in the claims table (`meta.yaml`, `claims`).
- AQR, Century of Factor Premia (the carry series).
