---
title: "RSSX rebuilt the way its prospectus says, against GDE and a 100/100 GDE: the short real period, the bitcoin stress and the 35% slot"
slug: return-stacking/001-rssx-vs-gde
date: 2026-12-08
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1xnypgf/i_rebuilt_rssx_sp_500_goldbitcoin_return_stacked/
  id: 1xnypgf
  date: 2026-11-04
series: return-stacking
asset_class: [us-equity, gold, bitcoin]
topics: [return-stacking, risk-parity, capital-efficiency, static-allocation, proxy-validation]
related: [static-leverage/000-ntsx-gde-shootout, return-stacking/000-return-stacked-core, static-leverage/004-ex-us-rolling-windows]
---

# RSSX rebuilt the way its prospectus says, against GDE and a 100/100 GDE: the short real period, the bitcoin stress and the 35% slot

**TL;DR**

- All eight registered bars pass, but every bar was fixed after reading the post and the legacy study, so they test the rebuild, not a fresh claim. From 2016-11-04 to 2026-11-27 the rebuilt RSSX (S&P 500 plus a gold and bitcoin leg sized by risk parity, 0.67% a year) made 31.96% a year with a maximum drawdown of -44.4%, against 21.08% and -34.4% for the rebuilt GDE and 22.85% and -37.9% for a hypothetical 100/100 GDE; SPY made 15.14% and -33.7%. The probability that RSSX beats GDE on CAGR is 0.957 in a stationary bootstrap, with a 90% interval of +0.3 to +23.9 points a year.
- The edge is the bitcoin bet, not the stacking. With bitcoin's average return cut to gold's (same path and volatility, so the same weights) RSSX falls to 22.91%, level with the 100/100 GDE (22.85%): the probability that it beats the 100/100 GDE is 0.495. The 100/100 GDE itself is a small, near-certain gain over GDE (+1.8 points a year, probability 0.975). The split of the sample says the same: RSSX made 46.6% a year from 2016-11 to 2021-10 and 19.0% from 2021-11 to 2026-11, where GDE made 19.8% (cut a month earlier, at 2026-10-26, RSSX made 25.1% against 23.5%: the sign of the second half depends on the end date).
- The real common period is short and decides nothing. The real RSSX has existed since 2025-05-30 (377 sessions, 1.49 years): it returned +6.9% against +25.8% for the real GDE. The proxy follows it closely (weekly correlation 0.994, CAGR gap -1.1 points a year, higher than the fixed 80/20 version's 0.987 and +4.0), but the post found the gap with the opposite sign on its window (+1.6 points, another bitcoin series, a month shorter), and 78 weekly returns cannot tell a 60-session rule from a 504-session one on returns alone.
- The published holdings do tell them apart. Over six dates from 2025-07-31 to 2026-11-03 the model's bitcoin share of the leg is 6.8 points away from the fund's with a 60-session volatility window and 1.6 points away with 504; a regression of the real fund's weekly returns on SPY, GLD and IBIT implies 30.6% bitcoin (R2 0.996), against a 38.4% mean for the 60-session model and 29.6% for the 504-session one. The 60-session window is the post's choice; the CAGR moves by at most 3.3 points across nine window variants.
- In the 35% slot of the current portfolio, after the 15% tax, RSSX adds 3.5 points a year to GDE (20.6% against 17.2%, liquidation basis; probability 0.949, interval -0.0 to +7.7) at a deeper drawdown (-41.9% against -39.0%); with bitcoin at gold's drift the gain is +0.7 points and the probability 0.588. The owner's 20/15 split adds 1.5 points (probability 0.952). The gain is concentrated in the first half of the sample: from 2021-11 it is close to zero, with a sign that depends on the end date (CUR_RSSX 12.4% a year against 12.7% for CUR_GDE to 2026-11-27, 16.7% against 16.3% to 2026-10-26; on the net curve). No series passes the five required gates (the deflated Sharpe of RSSX is p = 0.072 for a family of n = 21, a floor).

## Why

The post that this study rebuilds (2026-11-04) asked whether RSSX should replace GDE in the 35% slot of the portfolio its author runs. RSSX holds $1 of S&P 500 and $1 of a gold and bitcoin leg per dollar invested, and sizes the leg by risk parity, so bitcoin's weight rises when its volatility falls against gold's. The fund launched in May 2025, so almost everything about it is simulated: the question is how far a simulation of that rule can be trusted, how much of its result is bitcoin's drift, and what a swap in one slot of a portfolio is worth after tax. This study repeats the post's tests on the program's own data, makes the long proxy explicit, and tests it against the real fund over the real period with a bar fixed before the run.

## Data & method

**Series.** Everything comes through `oq_data.store` and `oq_tools.core.backtest.load_prices` (total return). SPY is `SPYSIM`; gold is `GLDSIM`, the price of gold with the 0.40% expense ratio the series carries after 2004 (its daily correlation with the real GLD is 1.0 and the 0.44-point CAGR gap is that ratio: the funds here hold futures, so the cost enters through the fund fee and the spread); cash is `CASHX`. Bitcoin is `BTC-USD` (yfinance, seven days a week, from 2014-09-17) carried on the S&P 500 sessions with the last price, so Monday's return holds the weekend; after the reindex there is no gap. The post used the reference site's `BTCSIM` from 2010-07-19, which the database does not have, and the Kaggle one-minute BTCUSD table in the database is not used (a different source from the one the fund's holdings follow, and minute bars are not total-return closes).

**The funds** are rebuilt as the post describes, in dollars that sum to one with the borrowed cash negative: GDE is 90% SPY + 90% gold - 80% cash with a 0.20% fee, rebalanced daily; the hypothetical GDE100 is 100/100/-100 with the same fee. RSSX is 100% SPY + 100% x ((1 - w) gold + w bitcoin) - 100% cash with a 0.67% fee. With two assets, equal risk contribution has a closed form: w = (1 / sd_btc) / (1 / sd_gold + 1 / sd_btc), the standard deviation of the daily simple returns of the last 60 sessions up to the previous close (the correlation cancels), the target restored at the last session of each week and the positions left to drift in between. The fee is charged per session as fee / 252, and the borrowed leg pays `CASHX` plus a spread. RSSX80 is the fixed 80/20 gold and bitcoin version without fee or spread (the post's author's own backtest on the reference site), RSSX80_COST the same with both. RSSX_BTCN shifts bitcoin's daily log returns by a constant so that their mean over the evaluated window equals gold's (same path, same volatility of log returns), with the weights the RSSX itself uses. Both fees were read on the issuers' pages on 2026-12-08 (RSSX 0.67%, GDE 0.20%) before the run.

**The spread** is calibrated on the real GDE as the post did: the value on a grid of 0 to 2% a year in steps of 0.05 points for which the rebuilt GDE's CAGR equals the real GDE's from 2022-03-17 to 2026-11-27. It is 0.70% a year over `CASHX` (the post found 0.90%); at zero the rebuilt GDE would be 0.7 points a year above the real one. The same spread finances every stacked fund.

**Windows.** `main`, the base, runs 2016-11-04 to 2026-11-27 (the last session common to `CASHX`, RSSX and GDE); `post` is the post's own window (to 2026-10-26), for parity; `long` starts on 2015-09-17, the first session with 252 daily bitcoin returns on the S&P 500 calendar, and replaces the post's 2011-07 window (four years shorter, because `BTCSIM` is not here); `real` is 2025-05-30 to 2026-11-27, the period in which RSSX, GDE, SPY, GLD and IBIT are all real. Metrics: CAGR over calendar days, volatility from daily returns times the square root of 252, Sharpe from monthly returns in excess of `CASHX` times the square root of 12, maximum drawdown from daily closes.

**Bootstrap.** The difference of CAGRs (252 sessions a year, from the mean log return) on paired daily returns, resampled with the stationary bootstrap (mean block 63 sessions, 5,000 draws, seed 0); the probability is the share of draws with a positive difference and the interval the 5th to 95th percentile.

**The portfolio** is the one of the post: RSST 30 / RSIT 15 / the slot 35 / a 20% SMA sleeve, with JPFP modelled as RSST as in the post. RSST is study return-stacking/000's RSSTSIM before 2023-09-06; RSIT is study static-leverage/004's stand-in, r(VXUS) + r(RSST) - r(SPY); the sleeve is UPRO while SPYSIM closes above its 200-day average plus 2% and IEF below it less 2%, with 5 bps on each leg at every switch (study static-leverage/004's rule). The slot holds the rebuilt GDE, GDE100, RSSX or RSSX_BTCN (study static-leverage/003's GDE in a robustness line). The weights are restored at the close of the last session of each month with one session of delay, through `oq_tools.core.sim` with 5 bps a side and the 15% tax of Law 14,754/2023 (average cost per ticker, paid on the first session of the next year). The headline after tax is the liquidation value (the simulator's recommendation: it also deducts the tax still owed on the unrealised gain); the net curve, which only deducts the tax already paid, is shown beside it. The bootstrap runs on the net curve.

## The real common period

RSSX launched on 2025-05-30, so the period in which the real fund can be compared with anything real is 377 sessions, 1.49 years. What it shows, with RSSX, GDE, SPY, GLD and IBIT all real:

| series | total return | CAGR | volatility | max drawdown |
|---|---|---|---|---|
| RSSX | 6.9% | 4.6% | 34.8% | -37.3% |
| GDE | 25.8% | 16.6% | 30.7% | -34.6% |
| SPY | 25.6% | 16.5% | 13.8% | -11.5% |
| GLD | 10.1% | 6.7% | 26.7% | -34.9% |
| IBIT | -43.1% | -31.4% | 42.6% | -53.7% |

The real RSSX returned +6.9% in these 18 months against +25.8% for the real GDE, with a deeper drawdown (-37.3% against -34.6%); bitcoin itself, through IBIT, lost 43.1%, and the weekly correlation of the real RSSX is 0.91 with the real GDE, 0.775 with SPY, 0.762 with GLD and 0.698 with IBIT. The real fund spent the period behind GDE, the opposite of the ten-year rebuild below. Nothing about a decade can be decided on 18 months, 78 weekly returns and one bitcoin drawdown; the period is reported because it is the only real history that exists, and because it is where the proxy has to be tested.

## Does the proxy match the real fund?

**H1 and H2 (returns).** The rebuilt series against the real ones, on weekly returns (last close of each week):

| rebuilt | against | from | to | weeks | weekly correlation | tracking error | CAGR gap (points a year) | return, rebuilt | return, real |
|---|---|---|---|---:|---|---|---|---|---|
| RSSX_60W | real RSSX | 2025-05-30 | 2026-11-27 | 78 | 0.994 | 3.7% | -1.1 | 5.2% | 6.9% |
| RSSX_504W | real RSSX | 2025-05-30 | 2026-11-27 | 78 | 0.997 | 2.4% | +1.9 | 9.9% | 6.9% |
| RSSX80_COST | real RSSX | 2025-05-30 | 2026-11-27 | 78 | 0.987 | 5.2% | +4.0 | 13.0% | 6.9% |
| RSSX80 | real RSSX | 2025-05-30 | 2026-11-27 | 78 | 0.987 | 5.2% | +5.4 | 15.3% | 6.9% |
| GDE | real GDE | 2022-03-17 | 2026-11-27 | 245 | 0.983 | 4.6% | -0.0 | 140.8% | 140.9% |
| GDE100 | real GDE | 2022-03-17 | 2026-11-27 | 245 | 0.983 | 5.2% | +1.4 | 154.2% | 140.9% |

The same fit cut at 2026-10-26, the end of the post's window (not registered; the bars use the table above):

| rebuilt | against | from | to | weeks | weekly correlation | tracking error | CAGR gap (points a year) | return, rebuilt | return, real |
|---|---|---|---|---:|---|---|---|---|---|
| RSSX_60W | real RSSX | 2025-05-30 | 2026-10-26 | 74 | 0.993 | 3.7% | -0.1 | 32.8% | 32.9% |
| RSSX_504W | real RSSX | 2025-05-30 | 2026-10-26 | 74 | 0.996 | 2.3% | +3.5 | 38.3% | 32.9% |
| RSSX80_COST | real RSSX | 2025-05-30 | 2026-10-26 | 74 | 0.982 | 5.3% | +3.1 | 37.7% | 32.9% |
| RSSX80 | real RSSX | 2025-05-30 | 2026-10-26 | 74 | 0.982 | 5.3% | +4.8 | 40.4% | 32.9% |
| GDE | real GDE | 2022-03-17 | 2026-10-26 | 241 | 0.981 | 4.7% | +0.3 | 176.2% | 173.5% |
| GDE100 | real GDE | 2022-03-17 | 2026-10-26 | 241 | 0.981 | 5.2% | +2.2 | 196.6% | 173.5% |

H1 passes: the 60-session RSSX has a weekly correlation of 0.994 with the real fund and a CAGR gap of -1.1 points a year (the bar was at least 0.98 and at most 3.0 in absolute value), and the correlation is higher than the fixed 80/20 version's (0.987). H2 passes: the calibrated spread is 0.70% (the bar was 0.5 to 1.5) and the rebuilt GDE's weekly correlation with the real one is 0.983 (at least 0.97), with a CAGR gap of -0.0 points a year by construction. Three cautions. The sign of the RSSX gap is not stable: the post found the simulation 1.6 points above the real fund over its window (to 2026-10-26, with another bitcoin series) and this run finds it 1.1 below to 2026-11-27. The same fit cut at 2026-10-26 (not registered, below) gives -0.1, so the extra month accounts for about a point of the difference and the bitcoin series for the rest; the gap is read as within about two points of zero. The fixed 80/20 is +4.0 (+5.4 without fee and spread), so on returns alone the 80/20 is the worst proxy and the two risk-parity windows are indistinguishable at this sample size. And the 100/100 GDE tracks the real GDE less well (gap +1.4) because it is a different fund.

**H7 (the holdings).** The fund publishes its holdings (SEC N-CSRS, N-PORT and N-CSR filings and the issuer's page). Bitcoin's share of the gold and bitcoin leg at the six dates the study could read, against the model's share for five volatility windows (as of the last session on or before each date):

| date | real bitcoin share | 20 sessions | 60 sessions | 120 sessions | 252 sessions | 504 sessions | leg, % of NAV | net assets |
|---|---|---|---|---|---|---|---|---|
| 2025-07-31 | 25.1% | 35.0% | 39.6% | 33.3% | 26.7% | 24.2% | 100% | $11M |
| 2025-10-31 | 28.5% | 47.0% | 38.0% | 38.5% | 31.1% | 25.9% | 100% | $37M |
| 2026-01-31 | 31.1% | 33.1% | 32.7% | 35.3% | 34.2% | 27.2% | 100% | $62M |
| 2026-04-30 | 32.7% | 43.7% | 38.1% | 39.7% | 39.2% | 32.3% | 96% | $68M |
| 2026-07-31 | 34.1% | 41.4% | 40.8% | 40.4% | 39.6% | 33.8% | 99% | $61M |
| 2026-11-03 | 34.7% | 46.2% | 37.6% | 39.5% | 39.6% | 36.0% | 100% | $101M |
| mean absolute error |  | 10.0 points | 6.8 points | 6.7 points | 4.0 points | 1.6 points |  |  |

The model with 504 sessions is 1.6 points from the real share on average and the one with 60 sessions 6.8 points (H7 passes: the slower window is closer). The 60-session model holds more bitcoin than the fund on all six dates; the real share rises slowly, from 25.1% to 34.7%, like a volatility estimate of about two years. The prospectus wording the post quotes expects 5% to 25% in bitcoin; the real fund was above it on all six dates (25.1% on the first). The second check does not depend on the model's returns at all: a regression, with an intercept, of the real fund's weekly returns on those of SPY, GLD and IBIT.

| weeks | from | to | beta SPY | beta GLD | beta IBIT | R2 | implied bitcoin share | model, 60 sessions (mean) | model, 504 sessions (mean) |
|---:|---|---|---|---|---|---|---|---|---|
| 78 | 2025-06-06 | 2026-11-27 | 0.96 | 0.70 | 0.31 | 0.996 | 30.6% | 38.4% | 29.6% |

The betas (0.96 on SPY, 0.70 on GLD, 0.31 on IBIT) say the real fund holds about the stock and gold exposure of its description and imply 30.6% bitcoin in the leg, between the 504-session model (29.6%) and the 60-session one (38.4%) over the same weeks. The issuer's page on 2026-12-08 shows 25.99% in CME bitcoin futures and 6.89% in IBIT against 66.54% in micro gold futures, a bitcoin share of 33.1% of the leg (computed from those weights); the 60-session model reads 39.4% on 2026-11-27. The model's rule is the right one in direction and level only for a slow window; the post kept 60 sessions because the author had fixed it before looking at the holdings, and so does this study, with the 504-session window as one of the nine variants.

**The weight over the sample.** The 60-session weight of bitcoin over the window `main`:

| mean | lowest | highest | below 5% | above 25% | latest (2026-11-27) | volatility ratio, median | volatility ratio, 2018 | volatility ratio, latest |
|---|---|---|---|---|---|---|---|---|
| 20.9% | 6.6% | 46.2% | 0% | 24% | 39.4% | 4.1 | 7.6 | 1.5 |

It was above the prospectus's 25% on 24% of the sessions and never below 5%, and the volatility ratio of bitcoin to gold, a median 4.1, was 7.6 in 2018 and is 1.5 now.

## Results: the funds alone (H3, H5)

| series | CAGR | volatility | Sharpe (monthly) | max drawdown | Calmar | $10k ends at |
|---|---|---|---|---|---|---|
| GDE | 21.1% | 23.5% | 0.89 | -34.4% | 0.61 | 68,511 |
| GDE100 | 22.8% | 26.1% | 0.89 | -37.9% | 0.60 | 79,289 |
| RSSX | 32.0% | 29.9% | 1.01 | -44.4% | 0.72 | 162,845 |
| RSSX80_COST | 34.7% | 30.3% | 1.07 | -45.7% | 0.76 | 200,814 |
| RSSX80 | 36.6% | 30.3% | 1.11 | -45.0% | 0.81 | 230,327 |
| RSSX_BTCN | 22.9% | 29.8% | 0.77 | -47.3% | 0.48 | 79,665 |
| SPY | 15.1% | 18.1% | 0.84 | -33.7% | 0.45 | 41,311 |
| GOLD | 10.8% | 16.7% | 0.57 | -34.7% | 0.31 | 27,983 |
| BTC | 55.5% | 66.2% | 0.90 | -83.0% | 0.67 | 851,300 |

Gold and bitcoin are the raw series; RSSX80 and RSSX80_COST are the fixed 80/20 versions. RSSX has the highest CAGR of the rebuilt funds (31.96%), the deepest drawdown (-44.4%) and a Sharpe of 1.01 against 0.89 for GDE and 0.84 for SPY. H3 passes: its CAGR is above GDE's by 10.9 points, its drawdown is deeper by 10.0 points, and the probability of beating GDE is 0.957. The bootstrap of the pairs:

| window | pair | P(first above second) | difference (points a year) | 90% interval |
|---|---|---|---|---|
| main | RSSX>GDE | 0.96 | +10.9 | +0.3 to +23.9 |
| main | GDE100>GDE | 0.98 | +1.8 | +0.3 to +3.6 |
| main | RSSX>GDE100 | 0.92 | +9.1 | -1.3 to +21.5 |
| main | RSSX>RSSX80_COST | 0.15 | -2.8 | -8.0 to +1.4 |
| main | RSSX>SPY | 0.98 | +16.9 | +3.1 to +32.6 |
| main | RSSX_BTCN>GDE100 | 0.50 | +0.1 | -10.0 to +11.4 |
| long | RSSX>GDE | 0.98 | +13.8 | +2.8 to +26.1 |
| long | GDE100>GDE | 0.98 | +1.8 | +0.4 to +3.4 |
| long | RSSX>GDE100 | 0.97 | +12.0 | +1.3 to +23.9 |
| long | RSSX>RSSX80_COST | 0.34 | -1.3 | -6.1 to +3.0 |
| long | RSSX>SPY | 1.00 | +20.3 | +7.4 to +34.8 |
| long | RSSX_BTCN>GDE100 | 0.58 | +1.2 | -8.8 to +12.1 |

H5 passes: GDE100 beats GDE by 1.8 points a year (inside the bar of 0 to 3), with probability 0.975 on the main window. RSSX against the 100/100 GDE is +9.1 points with probability 0.92 and an interval that touches zero (-1.3 to +21.5), and risk parity trails the fixed 80/20 by 2.8 points (probability 0.15 that it is ahead), most of it in 2017, when the fixed version made 145% against 85% (bitcoin was many times as volatile as gold and the parity weight was small). The monthly correlation of RSSX and GDE is 0.875.

![Growth of 1, 2016-2026: RSSX, GDE 100/100, GDE, gold and the S&P 500](assets/fig01-growth.png)

![Drawdown from the previous peak](assets/fig05-drawdowns.png)

The calendar shows where the result lives:

| year | RSSX | RSSX_BTCN | GDE100 | GDE | SPY |
|---|---|---|---|---|---|
| 2016 | 10% | 8% | -5% | -5% | 8% |
| 2017 | 85% | 77% | 36% | 32% | 22% |
| 2018 | -22% | -25% | -9% | -7% | -4% |
| 2019 | 66% | 58% | 51% | 46% | 31% |
| 2020 | 88% | 75% | 45% | 41% | 18% |
| 2021 | 37% | 30% | 22% | 20% | 29% |
| 2022 | -35% | -39% | -21% | -19% | -18% |
| 2023 | 68% | 56% | 35% | 32% | 26% |
| 2024 | 71% | 59% | 49% | 44% | 25% |
| 2025 | 56% | 41% | 84% | 75% | 18% |
| 2026 | -18% | -27% | -14% | -12% | 8% |

![Calendar-year returns of RSSX, GDE and SPY](assets/fig06-calendar.png)

RSSX made 85% in 2017 and 88% in 2020, lost 22% in 2018 and 35% in 2022 (GDE lost 7% and 19%), and in 2025, when gold rose and bitcoin fell, it trailed GDE (56% against 75%). 2026 is partial, to November.

## Results: the bitcoin stress (H4)

H4 passes: with bitcoin's drift cut to gold's, RSSX_BTCN makes 22.91% a year, against 22.85% for the 100/100 GDE, and the probability that it beats it is 0.495 (interval -10.0 to +11.4): a toss-up, as the post found (0.49). The stacking itself, two volatile and weakly correlated assets held with an equal-risk rule, leaves a small rebalancing bonus, not the 32%; in the long window (from 2015-09) the same stress gives 23.7% against 22.6% for the 100/100 GDE, with probability 0.58, not the 0.81 the post got over 2011-2026.

![RSSX with bitcoin's drift cut to gold's](assets/fig07-btc-neutral.png)

![Bootstrap of the CAGR difference](assets/fig10-bootstrap.png)

## Results: does the volatility window matter? (H6)

| variant | CAGR | above GDE |
|---|---|---|
| 60W | 32.0% | yes |
| 20W | 31.2% | yes |
| 20M | 32.0% | yes |
| 60M | 33.0% | yes |
| 120W | 32.7% | yes |
| 120M | 33.1% | yes |
| 252W | 33.7% | yes |
| 252M | 34.5% | yes |
| 504W | 33.7% | yes |

H6 passes: the nine variants span 31.2% to 34.5%, 3.3 points, all above GDE's 21.1%. The slower windows are 0.7 to 2.5 points above the 60-session weekly one (the 20-session weekly is 0.8 below, the 20-session monthly ties); nothing in this range changes the conclusion.

![RSSX CAGR by volatility window](assets/fig08-lookback.png)

## Results: in the portfolio (H8) and the 20/15 split

| portfolio | CAGR before tax | CAGR after tax (liquidation) | CAGR of the net curve | volatility | Sharpe (monthly) | max drawdown | P(beats CUR_GDE) | interval (points a year) |
|---|---|---|---|---|---|---|---|---|
| CUR_GDE | 19.2% | 17.2% | 18.2% | 22.7% | 0.80 | -39.0% | n/a | n/a |
| CUR_GDE100 | 19.8% | 17.7% | 18.8% | 23.5% | 0.80 | -40.0% | 0.98 | +0.1 to +1.2 |
| CUR_RSSX | 23.0% | 20.6% | 21.7% | 24.7% | 0.85 | -41.9% | 0.95 | -0.0 to +7.7 |
| CUR_BTCN | 20.0% | 17.8% | 18.8% | 24.7% | 0.75 | -42.0% | 0.59 | -2.8 to +4.6 |
| SPLIT_25_10 | 20.3% | 18.2% | 19.2% | 23.2% | 0.82 | -39.8% | 0.95 | +0.0 to +2.2 |
| SPLIT_20_15 | 20.8% | 18.7% | 19.7% | 23.5% | 0.83 | -40.2% | 0.95 | +0.0 to +3.3 |
| SPY | 15.1% | n/a | n/a | 18.1% | 0.84 | -33.7% | n/a | n/a |

H8 passes: with RSSX in the 35% slot the portfolio makes 20.6% a year after tax on the liquidation basis against 17.2% for the GDE version (+3.5 points), the probability that it is ahead is 0.949 (the interval of the bar's bootstrap, -0.0 to +7.7, touches zero) and it is ahead in 99.9% of the 3-year windows (1,521 overlapping windows, 3 independent ones; the worst has it at 0.998 of the GDE version's wealth, the telltale below); the Sharpe, from monthly returns, is 0.85 against 0.80. It costs a deeper drawdown (-41.9% against -39.0%) and more tax (4,055 against 2,483 dollars on a 10,000 start, because the stacked fund realises more). With bitcoin at gold's drift the portfolio (CUR_BTCN) makes 17.8%, 0.7 points above the GDE version, with probability 0.588: the gain is bitcoin's. A 100/100 GDE adds 0.6 points (17.7%) with probability 0.976. The owner's split of 2026-11-04, GDE 20 / RSSX 15, makes 18.7% (+1.5 points over CUR_GDE, probability 0.952, interval 0.0 to +3.3) at a drawdown of -40.2%; 25/10 makes 18.2%.

![The 35% slot of the current portfolio, after tax](assets/fig09-portfolio.png)

![RSSX relative to GDE](assets/fig11-relative.png)

## Robustness

**Gates.** The seven gates of `oq_tools.validation` on the window `main`, with the honest trial count (21; no legacy trials, since the legacy study looked at the same set). The funds alone are re-run without cost variants (they charge fees and spread, not trading costs), so their cost-stress gate cannot pass; the portfolio gates read the pre-tax curve.

| series | PBO | DSR p (family n) | walk-forward | bootstrap low | cost stress | all five |
|---|---|---|---|---|---|---|
| RSSX | 0.290 | 0.072 | 6/8 | 0.10 | fail | fail |
| GDE | 0.290 | 0.154 | 7/8 | 0.04 | fail | fail |
| GDE100 | 0.290 | 0.163 | 7/8 | 0.02 | fail | fail |
| CUR_RSSX | 0.290 | 0.135 | 7/8 | 0.01 | pass | fail |
| CUR_GDE | 0.290 | 0.192 | 7/8 | -0.05 | pass | fail |
| SPLIT_20_15 | 0.290 | 0.162 | 7/8 | -0.02 | pass | fail |
| SPY | 0.290 | 0.205 | 7/8 | -0.00 | fail | fail |

No series passes the five required gates. The deflated Sharpe and the forward stress fail for all of them and the out-of-sample block for every one but SPY, RSSX's p being 0.072 for a family of n = 21 (0.806 for the program's 70,570 trials); the family is a floor, because the 60-day window was the author's, chosen before reading the holdings, and the portfolio and the 20/15 split are the author's too. The power of the five gates at 10 years and a Sharpe of 0.8 for this many trials is about 1% (the table's cell: 12 of 1,000 simulations).

**Financing, fees and the other GDE.** The funds with the spread 0.5 points lower and higher, the RSSX fee doubled, study static-leverage/003's GDE (GDESIM spliced on the real GDE) and the real funds spliced onto the rebuilt ones (the real RSSX from 2025-05-30 and the real GDE from 2022-03-17), over the window `main`:

| variant | GDE | GDE100 | RSSX | P(RSSX beats GDE) | GDE_007 |
|---|---|---|---|---|---|
| spread_minus_0.5 | 21.6% | 23.5% | 32.6% | 0.96 |  |
| spread_plus_0.5 | 20.6% | 22.2% | 31.3% | 0.95 |  |
| rssx_fee_2x | 21.1% | 22.8% | 31.1% | 0.94 |  |
| gde_of_study_007 |  | 22.8% | 32.0% | 0.95 | 21.4% |
| real funds spliced onto the rebuilt ones | 21.1% |  | 32.2% | 0.97 |  |

Nothing moves the order: RSSX stays 10 to 11 points above GDE with probability 0.94 to 0.97. The "GDE_007" column is the GDE of study static-leverage/003 (21.4%; its daily correlation with the rebuilt GDE is 0.964).

**Portfolio costs, delay and financing.** After-tax CAGR (liquidation basis) with no cost, 2x and 3x cost, execution at the same close instead of one session later, and the funds rebuilt with the other financing:

| variant | CUR_GDE | CUR_GDE100 | CUR_RSSX | CUR_BTCN | SPLIT_20_15 | CUR_RSSX minus CUR_GDE (points) |
|---|---|---|---|---|---|---|
| base | 17.2% | 17.7% | 20.6% | 17.8% | 18.7% | +3.5 |
| no_cost | 17.2% | 17.8% | 20.7% | 17.9% | 18.7% | +3.5 |
| cost_2x | 17.1% | 17.7% | 20.6% | 17.8% | 18.6% | +3.5 |
| cost_3x | 17.1% | 17.7% | 20.6% | 17.8% | 18.6% | +3.5 |
| d_plus_0 | 17.1% | 17.7% | 20.6% | 17.8% | 18.6% | +3.5 |
| spread_minus_0.5 | 17.3% | 17.9% | 20.8% | 18.0% | 18.8% | +3.5 |
| spread_plus_0.5 | 17.0% | 17.6% | 20.4% | 17.6% | 18.5% | +3.4 |
| rssx_fee_2x | 17.2% | 17.7% | 20.4% | 17.6% | 18.5% | +3.2 |

The gap of CUR_RSSX over CUR_GDE is +3.2 to +3.5 points in every variant; the cost and the delay barely matter at monthly rebalancing.

**Sub-periods and stress.** The two halves of the sample and the stress windows:

| series | 2016-11 to 2021-10 CAGR | 2021-11 to 2026-11 CAGR | 2016-11 to 2021-10 max drawdown | 2021-11 to 2026-11 max drawdown | calendar 2018 | COVID | calendar 2022 |
|---|---|---|---|---|---|---|---|
| RSSX | 46.6% | 19.0% | -43.2% | -44.4% | -21.8% | -42.1% | -34.6% |
| GDE | 22.3% | 19.8% | -34.4% | -34.3% | -7.3% | -33.1% | -18.9% |
| GDE100 | 24.5% | 21.1% | -37.7% | -37.9% | -8.5% | -36.2% | -21.3% |
| SPY | 19.4% | 11.0% | -33.7% | -24.4% | -4.5% | -33.7% | -18.1% |

This is the study's main caveat on the result: RSSX made 46.6% a year from 2016-11 to 2021-10 against 22.3% for GDE, and 19.0% from 2021-11 to 2026-11 against 19.8%. Bitcoin's rise is in the first half; in the second RSSX lost more than GDE in 2022 (-34.6% against -18.9%) and in the COVID window (-42.1% against -33.1%).

The same halves for the portfolios of the window main, on the net curve (the tax already paid):

| portfolio | 2016-11 to 2021-10 CAGR | 2021-11 to 2026-11 CAGR | 2016-11 to 2021-10 max drawdown | 2021-11 to 2026-11 max drawdown |
|---|---|---|---|---|
| CUR_GDE | 23.8% | 12.7% | -39.0% | -22.8% |
| CUR_GDE100 | 24.6% | 13.2% | -40.0% | -23.4% |
| CUR_RSSX | 31.8% | 12.4% | -41.9% | -27.7% |
| CUR_BTCN | 29.4% | 9.1% | -42.0% | -29.0% |
| SPLIT_25_10 | 26.1% | 12.6% | -39.8% | -23.7% |
| SPLIT_20_15 | 27.2% | 12.6% | -40.2% | -24.6% |

The edge is concentrated in the first half in the portfolio too: CUR_RSSX is 7.9 points a year ahead of CUR_GDE in the first half and 0.3 behind in the second, and its drawdown in the second half is deeper (-27.7% against -22.8%). The sign of that second half depends on the last month. Cut at 2026-10-26, the end of the post's window (not registered, a sensitivity), the second half is 25.1% for RSSX against 23.5% for GDE and 16.7% for CUR_RSSX against 16.3% for CUR_GDE:

| series | 2016-11 to 2021-10 CAGR | 2021-11 to 2026-11 CAGR |
|---|---|---|
| RSSX | 46.6% | 25.1% |
| GDE | 22.3% | 23.5% |
| GDE100 | 24.5% | 25.4% |
| SPY | 19.4% | 12.4% |
| CUR_GDE | 23.8% | 16.3% |
| CUR_GDE100 | 24.6% | 16.9% |
| CUR_RSSX | 31.8% | 16.7% |
| CUR_BTCN | 29.4% | 13.3% |
| SPLIT_25_10 | 26.1% | 16.4% |
| SPLIT_20_15 | 27.2% | 16.5% |

The real RSSX lost about 20% in November 2026 (+32.9% since launch on 2026-10-26, +6.9% on 2026-11-27), and that month turns a second half slightly ahead of GDE into one slightly behind. So the claim is that RSSX's advantage over GDE is concentrated in the first five years and is close to zero in the second, with a sign that depends on the end date.

**The long window.** From 2015-09-17 to 2026-11-27, 11.2 years, the same funds (no 504-session variant; the bitcoin history is too short):

| series | CAGR | volatility | Sharpe (monthly) | max drawdown | Calmar | $10k ends at |
|---|---|---|---|---|---|---|
| GDE | 20.8% | 22.9% | 0.90 | -34.4% | 0.60 | 82,730 |
| GDE100 | 22.6% | 25.5% | 0.89 | -37.9% | 0.59 | 97,491 |
| RSSX | 34.5% | 29.1% | 1.09 | -44.4% | 0.78 | 275,807 |
| RSSX_BTCN | 23.7% | 29.1% | 0.80 | -47.8% | 0.50 | 108,532 |
| RSSX80_COST | 35.8% | 29.4% | 1.11 | -45.7% | 0.78 | 307,173 |
| RSSX80 | 37.7% | 29.4% | 1.16 | -45.0% | 0.84 | 357,839 |
| SPY | 14.2% | 17.8% | 0.81 | -33.7% | 0.42 | 44,357 |
| GOLD | 11.0% | 16.6% | 0.60 | -34.7% | 0.32 | 32,255 |
| BTC | 64.4% | 65.1% | 0.98 | -83.0% | 0.78 | 2,605,038 |

RSSX beats GDE with probability 0.98 (interval +2.8 to +26.1) and the stressed version still ties the 100/100 GDE (0.58).

**Three-year windows.** The program's telltale on the relative curves, 3-year windows (a 10-year window does not fit in 10 years of data): the share of windows in which the first is ahead (`p_gt1`), the mean and the median of the final-wealth ratio, its percentiles and the annualised excess. There are about three independent windows, so these are descriptive.

| pair (3-year windows) | n_windows | independent | p_gt1 | mean | median | gmean | p10 | p25 | p75 | p90 | excess_ann_p50 | excess_ann_p10 | mean_when_lose | worst | best |
|---|---:|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RSSX vs GDE | 1521 | 3.00 | 1.00 | 1.32 | 1.28 | 1.31 | 1.10 | 1.17 | 1.46 | 1.55 | 0.09 | 0.03 | — | 1.01 | 1.78 |
| RSSX vs GDE100 | 1521 | 3.00 | 0.94 | 1.25 | 1.23 | 1.24 | 1.04 | 1.11 | 1.38 | 1.47 | 0.07 | 0.01 | 0.97 | 0.93 | 1.65 |
| RSSX_BTCN vs GDE100 | 1521 | 3.00 | 0.53 | 1.02 | 1.01 | 1.01 | 0.79 | 0.91 | 1.14 | 1.23 | 0.00 | -0.08 | 0.88 | 0.70 | 1.38 |
| CUR_RSSX vs CUR_GDE | 1521 | 3.00 | 1.00 | 1.10 | 1.09 | 1.09 | 1.03 | 1.05 | 1.14 | 1.16 | 0.03 | 0.01 | 1.00 | 1.00 | 1.22 |
| CUR_BTCN vs CUR_GDE | 1521 | 3.00 | 0.64 | 1.02 | 1.02 | 1.02 | 0.95 | 0.98 | 1.06 | 1.09 | 0.01 | -0.02 | 0.96 | 0.90 | 1.15 |
| CUR_GDE100 vs CUR_GDE | 1521 | 3.00 | 1.00 | 1.02 | 1.02 | 1.02 | 1.01 | 1.01 | 1.03 | 1.04 | 0.01 | 0.00 | 1.00 | 1.00 | 1.04 |

## What changed vs the original post

The post (2026-11-04, r/LETFs) is the source of every bar. The comparison on its own window (2016-11-04 to 2026-10-26), cell by cell with the tolerances of `meta.yaml` (CAGR 0.5 points, Sharpe 0.05, volatility 1 point, drawdown 2 points, correlation 0.005, probability 0.05; the bitcoin series is another one, so these are wider than study static-leverage/000's):

| series | CAGR | volatility | Sharpe (monthly) | max drawdown | Calmar | $10k ends at |
|---|---|---|---|---|---|---|
| GDE | 23.0% | 23.1% | 0.98 | -34.4% | 0.67 | 78,575 |
| GDE100 | 25.0% | 25.7% | 0.97 | -37.7% | 0.66 | 92,509 |
| RSSX | 35.4% | 29.4% | 1.12 | -44.4% | 0.80 | 205,509 |
| RSSX80_COST | 37.8% | 29.9% | 1.16 | -45.7% | 0.83 | 244,734 |
| RSSX80 | 39.7% | 29.9% | 1.20 | -45.0% | 0.88 | 280,342 |
| RSSX_BTCN | 25.6% | 29.4% | 0.86 | -47.5% | 0.54 | 97,058 |
| SPY | 15.9% | 18.0% | 0.88 | -33.7% | 0.47 | 43,409 |
| GOLD | 11.9% | 16.5% | 0.65 | -26.3% | 0.45 | 30,769 |
| BTC | 60.7% | 66.3% | 0.94 | -83.0% | 0.73 | 1,137,694 |

| cell | post | rebuilt | within tolerance |
|---|---|---|---|
| SPY CAGR | 0.159 | 0.159 | yes |
| SPY volatility | 0.18 | 0.18 | yes |
| SPY Sharpe (monthly) | 0.85 | 0.879 | yes |
| SPY max drawdown | -0.337 | -0.337 | yes |
| GOLD CAGR | 0.119 | 0.119 | yes |
| GOLD volatility | 0.165 | 0.165 | yes |
| GOLD Sharpe (monthly) | 0.73 | 0.645 | no |
| GOLD max drawdown | -0.263 | -0.263 | yes |
| BTC CAGR | 0.605 | 0.607 | yes |
| BTC volatility | 0.66 | 0.663 | yes |
| BTC Sharpe (monthly) | 0.93 | 0.942 | yes |
| BTC max drawdown | -0.828 | -0.83 | yes |
| GDE CAGR | 0.231 | 0.23 | yes |
| GDE volatility | 0.237 | 0.231 | yes |
| GDE Sharpe (monthly) | 1.02 | 0.979 | yes |
| GDE max drawdown | -0.345 | -0.344 | yes |
| GDE100 CAGR | 0.247 | 0.25 | yes |
| GDE100 volatility | 0.257 | 0.257 | yes |
| GDE100 Sharpe (monthly) | 0.99 | 0.973 | yes |
| GDE100 max drawdown | -0.377 | -0.377 | yes |
| RSSX CAGR | 0.356 | 0.354 | yes |
| RSSX volatility | 0.293 | 0.294 | yes |
| RSSX Sharpe (monthly) | 1.12 | 1.12 | yes |
| RSSX max drawdown | -0.448 | -0.444 | yes |
| RSSX80_COST CAGR | 0.374 | 0.378 | yes |
| RSSX80_COST volatility | 0.297 | 0.299 | yes |
| RSSX80_COST Sharpe (monthly) | 1.15 | 1.16 | yes |
| RSSX80_COST max drawdown | -0.459 | -0.457 | yes |
| RSSX_BTCN CAGR | 0.259 | 0.256 | yes |
| RSSX_BTCN volatility | 0.293 | 0.294 | yes |
| RSSX_BTCN Sharpe (monthly) | 0.87 | 0.856 | yes |
| RSSX_BTCN max drawdown | -0.479 | -0.475 | yes |
| RSSX weekly correlation with the real fund | 0.994 | 0.993 | yes |
| RSSX gap to the real fund (a year) | 0.016 | -0.00107 | no |
| RSSX80_COST weekly correlation with the real fund | 0.984 | 0.982 | yes |
| RSSX80_COST gap to the real fund (a year) | 0.036 | 0.031 | yes |
| GDE rebuilt weekly correlation with the real GDE | 0.981 | 0.981 | yes |
| GDE rebuilt gap to the real GDE (a year) | 0.001 | 0.00272 | yes |
| holdings mean error, 60-session window (points) | 5.9 | 6.75 | no tolerance registered |
| holdings mean error, 504-session window (points) | 1.9 | 1.57 | no tolerance registered |
| P(RSSX>GDE) | 0.95 | 0.964 | yes |
| P(GDE100>GDE) | 0.96 | 0.991 | yes |
| P(RSSX_BTCN>GDE100) | 0.49 | 0.529 | yes |
| CUR_GDE CAGR after tax | 0.206 | 0.201 | no |
| CUR_GDE volatility | 0.222 | 0.224 | yes |
| CUR_GDE Sharpe (monthly) | 0.91 | 0.887 | yes |
| CUR_GDE max drawdown | -0.338 | -0.39 | no |
| CUR_GDE100 CAGR after tax | 0.211 | 0.208 | yes |
| CUR_GDE100 volatility | 0.23 | 0.232 | yes |
| CUR_GDE100 Sharpe (monthly) | 0.91 | 0.891 | yes |
| CUR_GDE100 max drawdown | -0.349 | -0.4 | no |
| CUR_RSSX CAGR after tax | 0.246 | 0.241 | no |
| CUR_RSSX volatility | 0.241 | 0.243 | yes |
| CUR_RSSX Sharpe (monthly) | 0.97 | 0.954 | yes |
| CUR_RSSX max drawdown | -0.369 | -0.419 | no |
| CUR_BTCN CAGR after tax | 0.215 | 0.209 | no |
| CUR_BTCN volatility | 0.241 | 0.243 | yes |
| CUR_BTCN Sharpe (monthly) | 0.86 | 0.842 | yes |
| CUR_BTCN max drawdown | -0.371 | -0.421 | no |
| SPLIT_25_10 CAGR after tax (legacy split) | 0.217 | 0.212 | yes |
| SPLIT_25_10 Sharpe (legacy split, monthly) | 0.93 | 0.911 | yes |
| SPLIT_25_10 max drawdown (legacy split) | -0.347 | -0.398 | no |
| SPLIT_20_15 CAGR after tax (legacy split) | 0.223 | 0.218 | no |
| SPLIT_20_15 Sharpe (legacy split, monthly) | 0.94 | 0.922 | yes |
| SPLIT_20_15 max drawdown (legacy split) | -0.352 | -0.402 | no |

On the post's window 51 of 63 cells that carry a registered tolerance are inside it (two more, the holdings errors, are shown without one). The portfolio Sharpe is compared on monthly returns, like the post's own funds table, and the portfolio cells are read on the net curve (the tax already paid), not on the liquidation basis of the headline. The funds alone match well: the CAGR, volatility and drawdown of SPY, gold (but its Sharpe), bitcoin, GDE, GDE100, RSSX, RSSX80_COST and RSSX_BTCN are all within; the three probabilities of the bootstrap too (0.964, 0.991 and 0.529 against 0.95, 0.96 and 0.49), and the weekly correlations against the real funds. The 12 cells outside are of three kinds. The gold Sharpe (0.645 against 0.73) misses and this study did not find why. The RSSX gap to the real fund is -0.1 on the post's window where the post had +1.6 (the six checks against the real funds are cut at the post's end, 2026-10-26, in this table; to 2026-11-27 the gap is -1.1): the bitcoin series is another one, and the extra month moves the gap by a point. And all the portfolio cells that miss (CAGR after tax 0.5 points low, maximum drawdown 5 points deeper) come from the sleeves: the post's sleeves are the reference site's RSSTSIM, RSITSIM and its own tactical engine; here RSST is study return-stacking/000's proxy, RSIT is built from study static-leverage/004's stand-in, the 200-day sleeve is study static-leverage/004's rule and the tax is the program's simulator. I did not trace which of the three explains the deeper drawdown, which is present in every portfolio alike (the gaps between portfolios do compare: CUR_RSSX over CUR_GDE is +4.0 points on the net curve and +3.9 on the liquidation basis on the post's window, against +4.0 in the post; +3.5 on the window main).

What is different from the post, and why:

| | The post | This study | Why |
|---|---|---|---|
| Bitcoin series | the reference site's BTCSIM, from 2010-07-19 | `BTC-USD` (yfinance), from 2014-09-17, on the S&P 500 sessions | the database has no BTCSIM; the Kaggle one-minute table is not used |
| Long window | 2011-07 to 2026-10 (RSSX_BTCN 23.4%, probability 0.81 against the 100/100 GDE) | 2015-09-17 to 2026-11-27 (23.7%, 0.58) | four years shorter, so the stressed gain is less certain |
| End of the sample | 2026-10-26 | 2026-11-27 | the real RSSX's total return since launch is +6.9% to 2026-11-27 (the legacy report printed +31.8% for its window); the main-window CAGR of RSSX is 31.96% against 35.4% on the post's window |
| GDE | GDESIM, the site's series, calibration on the real GDE to 2026-10 | the database's real `GDE` for the calibration; spread 0.70% against 0.90% | the calibration window and the real series differ |
| Bootstrap | moving blocks of 63 sessions, 5,000 draws, difference of CAGR from log means | stationary blocks (mean 63), 5,000 draws, seed 0, difference of CAGRs | the program's tool; wider intervals (RSSX over GDE on the post's window: +0.8 to +25.5 against +0.2 to +19.4) |
| RSIT, RSST, sleeve, tax | RSITSIM, RSSTSIM, the site's tactical engine, "my country's annual tax" | RSIT built (no RSITSIM), study return-stacking/000's RSST, study static-leverage/004's sleeve, the simulator's Law 14,754 tax | the stand-ins are what the database has; the drawdown differs |
| Real-fund check | the engine reproduces the reference site's backtest of the fixed 80/20 | not repeated | the reference site's output is not in the repository |
| Holdings and weights | the six dates, 60-session error 5.9 points, 504-session 1.9 | the same dates, 6.8 and 1.6 | different bitcoin series and calendar |
| Slot split | not in the post (the legacy study's `split.json`) | SPLIT_25_10 and SPLIT_20_15 in the portfolio table | the owner chose GDE 20 / RSSX 15 on 2026-11-04 |

The post's own comment thread says the 504-session window may be the better version for a public simulation; the holdings test here agrees on the level (1.6 points against 6.8). The post's conclusion, "I'm keeping GDE", is a judgement about bitcoin that the study does not make.

## Conclusion / what I'd run

The rebuild supports the post. RSSX beat GDE by 10.9 points a year over ten years with a 0.957 probability, and that is bitcoin's drift: remove it and the fund ties a 100/100 GDE. In the 35% slot after tax the swap adds 3.5 points at a 3.0-point deeper drawdown, but the interval of the gain touches zero, and the edge is in the first half of the sample, at the fund level and in the portfolio: from 2016-11 to 2021-10 CUR_RSSX makes 31.8% a year against 23.8% for CUR_GDE, from 2021-11 to 2026-11 12.4% against 12.7% (the owner's 20/15 split, 12.6%), on the net curve. The real fund, in the 18 months it has existed, trailed GDE by 18.9 points of total return. The proxy tracks the real fund's weekly returns closely over 18 months (correlation 0.994, a gap of -1.1 points a year, the holdings' bitcoin share 6.8 points off with 60 sessions and 1.6 with 504), which supports reading the rebuilt series, but 18 months with one bitcoin cycle cannot show that it holds across the ten years, and the returns alone do not say which volatility window the fund uses.

What I would run: the owner's split, GDE 20 / RSSX 15, only if the owner holds the view that bitcoin keeps beating gold; the study cannot give that view, and its gates do not confirm the edge (the deflated Sharpe p is above 0.05 for every series). The sub-period split is the warning: since 2021-11 RSSX has not beaten GDE. The 100/100 GDE is the cheaper way to more of the same exposure, but it does not exist as an ETF.

## Caveats

- **The bars were fixed after reading the post and the legacy study.** They test the reconstruction; the family of 21 has no legacy trials and is a floor for the deflated Sharpe, since the 60-day window, the portfolio and the 20/15 split are the author's.
- **Ten years is about one bitcoin cycle.** Bitcoin's maximum drawdown in the window is -83.0% and its CAGR 55.5%; the window has no 2008 and no gold bust like 1980. The BTC = gold stress is one counterfactual, not a forecast: it removes drift and keeps volatility.
- **The real period is 18 months.** The proxy test has 78 weekly returns; H1 passing is a statement about those weeks.
- **Futures basis.** The spread is calibrated on GDE, which holds gold futures; RSSX holds bitcoin futures whose basis has at times been much higher than gold's, so the financing of the rebuilt RSSX may be too light. The gap to the real fund (-1.1 points) is the net of that and of the volatility model.
- **Stand-ins and look-ahead.** RSST before 2023 is study return-stacking/000's proxy (R2 0.874); RSIT (launched 2026-05-06) is built; JPFP has no series and is modelled as RSST; the 200-day sleeve and the SPMO proxy of the study static-leverage/003 funds are not re-derived here. The portfolio's drawdown is deeper than the post's in every variant for reasons not traced.
- **GLDSIM carries a 0.40% expense ratio** and is used as the price of gold; a gold-futures fund would pay its own cost in the fee and the spread.
- **The tax model** is the simulator's (average cost per ticker, the first session of the next year); the post's engine is not reproduced, so the after-tax figures are comparable between portfolios here, not with the post's to the decimal.
- **The calibration spread 0.70% is lower** than the post's 0.90% because the window and the real series are the database's; it was calibrated once, on the window main, and the study did not recalibrate it on the post's window, so it depends on the end date.
- **Due diligence** (read on 2026-12-08 from the issuers' own pages; nothing here is a recommendation). **RSSX**, Return Stacked U.S. Stocks & Gold/Bitcoin ETF (returnstackedetfs.com, page dated 2026-12-07): adviser Tidal Investments, sub-advisers Newfound Research and ReSolve Asset Management, inception 2025-05-29 (first session 2025-05-30), net expense ratio 0.67% (gross not shown; one aggregator lists 0.68%), net assets $77.69 million and 3,925,000 shares on 2026-12-07 (the holdings table says $76.39 million on 2026-12-08), NAV 19.79 with a 0.57% premium, a 30-day SEC yield of 0.50% (2026-11-30), distributions expected annually. The strategy is $1 of U.S. equity exposure and $1 of gold and bitcoin exposure per dollar, the split set by risk parity so each asset contributes equal risk, with no numeric range on the page. Holdings on 2026-12-08, as a share of net assets: SPYM 70.51%, S&P 500 micro E-mini futures 32.09%, micro gold futures 66.54%, CME bitcoin futures 25.99%, IBIT 6.89%, a government money-market fund 8.95%, other cash 13.64%. The page states no closure risk; at about $78 million (it held $101.3 million in the 2026-11-03 holdings used above) and 18 months old, closure is a risk to price in, and the issuer shows no fund flows. **GDE**, WisdomTree Efficient Gold Plus Equity Strategy Fund (wisdomtree.com, as of 2026-12-07): inception 2022-03-17, net expense ratio 0.20% (gross not shown), total assets about $354.9 million and 7,500,000 shares, NAV 47.315 with a 0.347% premium and a 30-day median spread of 0.41%. The stated objective is total return from U.S.-listed gold futures and U.S. large-cap equities, directly or through a wholly-owned subsidiary; the fund is actively managed and relies on quantitative models; it holds 94.03% in gold futures and 87.95% in equities with 12.05% in cash and collateral, which is not the exact 90/90 of the rebuild (the page states no 90/90 target). A large annual distribution is normal for it (US$8.58 on 2026-10-27, a yield the page annualises to 18.14%); its NAV return over the year to 2026-11-30 was -10.48%. No flow, closure or minimum-size statement is on the page; at the post's 2026-11-04 date the author reported $383 million and -$92 million of outflows year to date. **RSST, UPRO, IEF, IBIT, RSIT, JPFP** are slots of the portfolio, not the object of this study: RSST, UPRO and RSIT have a due diligence of 2026-12-04 to 2026-12-07 in studies return-stacking/000, static-leverage/003 and static-leverage/004 (RSIT: 0.98%, $82.43 million, launched 2026-05-06); IBIT appears only as a regressor and IEF is the live bond leg of the 200-day sleeve (20% of the portfolio, off-state only); neither got a due diligence here or in studies return-stacking/000 to static-leverage/004, so their closure and size risks were not read; JPFP has no series in the database and is modelled as RSST.

## Reproduce

```sh
uv run python studies/return-stacking/001-rssx-vs-gde/src/run.py
```

Writes `results/summary.json`, `results/tables.md` and `assets/fig01` to `fig11`. Bars, windows, fees and the family come from `meta.yaml`, committed before the first run; the run reproduces the summary and the figures byte for byte. Offline tests: `uv run pytest studies/return-stacking/001-rssx-vs-gde/tests`.

## References

- Politis, D. N. and Romano, J. P. (1994). The stationary bootstrap. Journal of the American Statistical Association 89(428).
- Bailey, D. H. and Lopez de Prado, M. (2014). The deflated Sharpe ratio. Journal of Portfolio Management 40(5); Bailey, Borwein, Lopez de Prado and Zhu (2017), The probability of backtest overfitting. Journal of Computational Finance 20(4).
- Maillard, S., Roncalli, T. and Teiletche, J. (2010). The properties of equally weighted risk contribution portfolios. Journal of Portfolio Management 36(4) (equal risk contribution; with two assets the weights are inverse to volatility).
- Studies static-leverage/000-ntsx-gde-shootout (splice and schedule rules), return-stacking/000-return-stacked-core (RSST proxy), static-leverage/003-return-stacking-10626-mixes (fund series) and static-leverage/004-ex-us-rolling-windows (RSIT and the SMA sleeve).
- Return Stacked ETFs, RSSX fund page (returnstackedetfs.com, 2026-12-07); WisdomTree, GDE fund page (wisdomtree.com, 2026-12-07); the post's six holdings dates are SEC filings of the Return Stacked ETF Trust (N-CSRS 2025-07-31 and 2026-07-31, N-PORT 2025-10-31 and 2026-04-30, N-CSR 2026-01-31) and the issuer's page (2026-11-03 positions).
