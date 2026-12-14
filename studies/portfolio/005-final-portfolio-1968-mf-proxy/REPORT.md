---
title: "Return stacking back to 1968: with a managed-futures leg proxied by trend on commodities, bonds and currencies and calibrated three ways, the 45/35/20 portfolio earns 15.1% a year in 1968-87 against SPY's 9.5%, and both known weaknesses, 1980-82 and 1987, reproduce"
slug: portfolio/005-final-portfolio-1968-mf-proxy
date: 2026-12-14
status: draft
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1xlg11h/return_stacking_part_45_my_final_portfolio_back/
  id: 1xlg11h
  date: 2026-11-01
series: portfolio
asset_class: [us-equity, treasuries, gold, managed-futures]
topics: [return-stacking, managed-futures, proxy, backtest-extension, sma200, gold, drawdown]
related: [portfolio/000-return-stacking-final-portfolio, portfolio/004-glidepath-stack-timing, return-stacking/000-return-stacked-core]
---

# Return stacking back to 1968: with a managed-futures leg proxied by trend on commodities, bonds and currencies and calibrated three ways, the 45/35/20 portfolio earns 15.1% a year in 1968-87 against SPY's 9.5%, and both known weaknesses, 1980-82 and 1987, reproduce

**TL;DR**

- **The proxy is moderate, not strong.** The best of three candidates, `GFP_XEQ` (trend on futures of commodities, bonds and currencies, equities left out), correlates 0.557 with KMLM over 1988-2016, above the registered bar of 0.50 and explaining about 31% of the variance of the target. The other two score 0.528 (`GFP_MA`) and 0.431 (an MLM-style rule rebuilt on 23 markets, mostly spot). Every number before 1988 depends on this link and on how the proxy is scaled.
- **In 1968-87 (the proxy era, after Brazilian tax) the 45 stack / 35 GDE / 20 SMA200-slice portfolio earns 15.1% a year with a calibration that gives the proxy KMLM's mean excess return (C2), 11.5% with zero excess (C3) and 23.4% at the ceiling (C1); SPY earns 9.5% and 60/40 8.9%.** Without any managed futures the same book earns 12.3%, so the leg is worth 2.8 points in C2 and costs 0.8 in C3 (11.5% against 12.3%). The bootstrap puts C2 above SPY with P = 0.89.
- **Both weaknesses the post named reproduce.** In 1980-82 the portfolio falls -38.5% inside the window and ends it -8.8%, while SPY falls -19.7% and ends +3.7%: GDE loses 44% over it. In 1987 it falls -40.4% against SPY's -32.9%, with the slice in UPRO in 51% of the sessions. The maximum drawdown of the whole history is the 1987 fall, -40.4%, not 2008 (-39.3%).
- **Over the whole history to 2026-11-27 the portfolio (C2) earns 15.8% against SPY's 10.7%, with a maximum drawdown of -40.4% against -55.1%; the 1988-onward part (two thirds of the years), where the managed-futures leg is the simulated KMLM and DBMF series, earns 16.3% against 11.3%.** The worst 10-year CAGR is 3.0% (SPY -3.4%).
- **H0 to H8 hold and H9 fails: the excess over SPY passes all five required gates, where the registered expectation was at most four; the rebuild matches 290 of 301 cells of the legacy.** PBO is 0.016, walk-forward 7 of 8, the bootstrap interval stays above zero, and the deflated Sharpe passes at the family's n of 10 (p = 0.011) but not at the program's 138,560,752 trials (p = 0.97). The last 12 months (-5.4%) and last 3 months (-9.6%) of the excess are negative. The 11 cells outside the parity tolerance are drawdowns and a few CAGRs, and the legacy's own code re-run once (a one-off diagnostic, not reproduced by the run) returns this study's drawdown (-40.4%), not the published -41.6%.

## Why

The post "Return stacking, part 4.5" laid out a final portfolio: 45% in a return-stacked sleeve (one dollar of US equity plus one dollar of managed futures, financed at the cash rate), 35% in GDE (gold plus equity), and 20% in a slice that holds UPRO while SPY is above its 200-day average and IEF otherwise. The weaknesses the post named were 1980-82 and 1987. Study portfolio/000 rebuilt that portfolio on the funds' simulated series; this study pushes it back to April 1968, the first month of GDESIM in the store, and asks the question of the post's title: what would the same rules have done before there was a managed-futures fund to hold?

The honest difficulty is that the managed-futures leg of 1968-87 does not exist. It has to be a proxy, and the proxy has to be chosen and scaled by a rule written down before looking at the result. `meta.yaml` fixes ten hypotheses (H0 to H9) with their bars, the family `stack-final-portfolio-1968`, the ten counted portfolios and the periods, and it was committed before the first run (the pre-registration commit, then the rules and their tests, then the run). The legacy results were read before the registration and the bars come from them; H9 is new (the legacy ran no gates) and was registered as an expected failure, with a power of 0.0 recorded for it.

## Data & method

- **Data**: the market store (`oq_data.store`), through `oq_tools.core.backtest.load_prices`, for SPYSIM, CASHX, SHYSIM, IEFSIM, TLTSIM, GDESIM, GLDSIM, UPROSIM, KMLMSIM and DBMFSIM; the series are the reference site's simulations, which extend the funds back before their launch. The proxy candidates read three more groups from the store: 14 Pink Sheet commodity series (current vintage of 2026-12), the Federal Reserve's H.10 currencies, and the Global Factor Premiums table (GFP, Baltussen, Swinkels and van Vliet 2021, figshare 14237024). Nothing was synced and nothing was written to the database. The runs go from 1968-04-02 to 2026-11-27 (14,763 sessions counting the base day, 58.65 years); 2026-11-27 is the last session of the store.
- **The proxy**: a monthly series of the managed-futures excess return for 1968-04 to 1987-12, from three candidates. `GFP_MA` is the GFP moving-average column; `GFP_XEQ` is the mean of its fixed-income, commodity and currency trend columns; `MLM_REP` is a replica of the 12-month rule of the MLM index on 23 markets (14 Pink Sheet commodity series with a one-month skip, six currencies against the dollar, three rate funds as excess over cash). The selection rule is the highest correlation with KMLMSIM's excess over cash in 1988-01 to 2016-12; below 0.50 the proxy counts as weak and H1 to H4 turn descriptive.
- **The calibration** (three, because the choice is the main unknown): with `g` the proxy month, `b` the ratio of KMLM's to the proxy's volatility in 1988-2016, `mu_g(P)` the proxy's mean over 1968-87, C1 = mu_k(O) - b mu_g(O) + b g (the ceiling: the proxy keeps the premium it earned in 1968-87, scaled), C2 = b (g - mu_g(P)) + mu_k(O) (central: over 1968-87 the mean is KMLM's mean of 1988-2016 and the volatility is the proxy's, scaled; the registered name "KMLM's Sharpe" is loose, since the proxy's volatility is higher in 1968-87 and the Sharpe comes out below KMLM's), C3 = b (g - mu_g(P)) (zero excess, the floor). Each month's return is spread over its sessions by a geometric root, so no session of 1968-87 carries information from inside its month: the crash of 1987-10-19 is invisible to the proxy by construction.
- **The stack and the portfolio**: the stack is a synthetic asset, base 1 on 1968-04-01, that earns SPY's return plus the managed-futures excess until 1987-12-31 and SPY plus the managed-futures fund minus cash after it (KMLMSIM up to 2000-01-03, DBMFSIM after). The portfolio holds the stack 45%, GDESIM 35% and the slice 20%; the slice reads SPYSIM against its 200-day average with a 2% band, holds UPROSIM when the state is on and IEFSIM otherwise, and the signal lags one session. The simulator (`oq_tools.core.sim`) rebalances at the close of each month's last session, charges 5 bps a side, and applies the 15% tax of Law 14,754 on realised gains (the Brazilian investor of the post); every CAGR below is after that tax unless said. In 1988 onward the three calibrations coincide (the proxy is not used), and the check that this stack equals a stack built the portfolio/000 way (the `SMFX` stack, rebuilt inside this study) differs by at most 2.4e-15.
- **Periods**: T is the whole history (1968-04-02 to 2026-11-27); A is 1968-04-02 to 1987-12-31, the proxy era, a prefix of the same run (the engine is causal); B is a fresh run from 1988-01-04, where the managed-futures leg is the KMLMSIM and DBMFSIM series (simulations of the funds, not a proxy built here). Comparators are SPY, 60/40 (SPY and IEF, rebalanced monthly) and the same portfolio with the stack replaced by SPY alone (the "no managed futures" book). SPY and 60/40 are benchmarks and are not counted.
- **Bootstrap and gates**: a stationary bootstrap of the monthly log differences in A (mean block 12, 5,000 resamples, seed 0) gives P(portfolio above comparator). The seven gates of `oq_tools.validation` run on `cumprod(1 + r_C2 - r_SPY)` daily from 1968-04, with the PBO over the ten counted portfolios and the deflated Sharpe at the family's n of 10, and are also read at the program's n.
- **Trials**: ten counted portfolios, three proxies times three calibrations plus the book without managed futures (SPY and 60/40 are benchmarks). The PBO matrix has ten columns.

## The proxy: choice and calibration

| Candidate | Correlation with KMLM, 1988-2016 | Correlation, 1988-2004 | Beta | Share of SPY's 12 worst months with the right sign |
|---|---|---|---|---|
| `GFP_MA`: trend of all asset classes | 0.528 | 0.437 | 0.71 | 92% |
| **`GFP_XEQ`: trend without equities (chosen)** | 0.557 | 0.483 | 1.39 | 92% |
| `MLM_REP`: the MLM rule on 23 markets | 0.431 | 0.376 | 1.35 | 75% |

The selection is `GFP_XEQ`, by the registered rule, with a correlation of 0.557 (not weak). Its correlation falls to 0.483 over 1988-2004, the stretch closest to the proxy era, and it calls the right direction in 92% of SPY's twelve worst months. A correlation of 0.56 is a loose link month by month; no correlation over longer horizons was measured here.

| Calibration of `GFP_XEQ` | Excess over cash a year, 1968-04 to 1987-12 | Volatility a year | Sharpe |
|---|---|---|---|
| C1, ceiling: KMLM's mean and volatility over 1988-2016 | 23.5% | 21.2% | 1.11 |
| C2, central: KMLM's mean excess, the proxy's scaled volatility | 7.4% | 21.2% | 0.35 |
| C3, floor: zero excess | 0.0% | 21.2% | 0.00 |
| KMLMSIM, the target, 1988-01 to 2016-12 | 7.4% | 17.4% | 0.43 |

The three calibrations span the unknown: the leg earns 23.5% a year over cash in the ceiling, 7.4% in the central case and nothing in the floor. KMLM's own mean in 1988-2016 was 7.4%.

![Proxy validation](assets/fig06-proxy-validation.png)

## The portfolio

**1968-04 to 1987-12 (A, the proxy era; the managed-futures leg here is a proxy).**

| A, 1968-87 | **Portfolio, C2** | Portfolio, C3 | Portfolio, C1 | No managed futures | SPY | 60/40 |
|---|---|---|---|---|---|---|
| CAGR after tax | 15.1% | 11.5% | 23.4% | 12.3% | 9.5% | 8.9% |
| CAGR in excess of cash | 6.9% | 3.5% | 14.5% | 4.3% | 1.7% | 1.1% |
| Maximum drawdown | -40.4% | -41.2% | -39.7% | -43.8% | -44.9% | -29.3% |
| Sharpe | 0.39 | 0.25 | 0.69 | 0.29 | 0.17 | 0.14 |
| $10,000 became | $162k | $86k | $632k | $99k | $60k | $53k |
| Worst calendar year | -21% (1969) | -24% (1969) | -15% (1969) | -24% (1981) | -26% (1974) | -15% (1974) |

**1968-04 to 2026-11-27 (T, the whole history).**

| T, 1968 to the end | **Portfolio, C2** | Portfolio, C3 | Portfolio, C1 | No managed futures | SPY | 60/40 |
|---|---|---|---|---|---|---|
| CAGR after tax | 15.8% | 14.6% | 18.5% | 12.7% | 10.7% | 8.6% |
| CAGR in excess of cash | 10.7% | 9.6% | 13.3% | 7.8% | 5.9% | 3.8% |
| Maximum drawdown | -40.4% | -41.2% | -39.8% | -45.3% | -55.1% | -33.8% |
| Sharpe | 0.61 | 0.55 | 0.72 | 0.49 | 0.45 | 0.43 |
| $10,000 became | $55.1M | $29.6M | $212.6M | $11.2M | $3.9M | $1.3M |
| Worst calendar year | -21% (1969) | -24% (1969) | -19% (2022) | -28% (2008) | -37% (2008) | -18% (2008) |

**1988-01 to 2026-11-27 (B, a fresh run; the managed-futures leg is the KMLMSIM and DBMFSIM simulated series).**

| B, 1988 to the end | **Portfolio, C2** | Portfolio, C3 | Portfolio, C1 | No managed futures | SPY | 60/40 |
|---|---|---|---|---|---|---|
| CAGR after tax | 16.3% | 16.3% | 16.3% | 13.0% | 11.3% | 8.5% |
| CAGR in excess of cash | 12.8% | 12.8% | 12.8% | 9.7% | 8.0% | 5.4% |
| Maximum drawdown | -39.8% | -39.8% | -39.8% | -45.3% | -55.1% | -33.8% |
| Sharpe | 0.76 | 0.76 | 0.76 | 0.63 | 0.61 | 0.62 |
| $10,000 became | $3.5M | $3.5M | $3.5M | $1.2M | $633k | $243k |
| Worst calendar year | -19% (2022) | -19% (2022) | -19% (2022) | -28% (2008) | -37% (2008) | -18% (2008) |

In the proxy era the portfolio's edge over SPY is large in C2 and C1 and shrinks to 2.0 points in C3, which is what a leg with no premium leaves: GDE and the slice. The bootstrap, on 237 monthly differences:

| 1968-87, bootstrap | C1 (ceiling) | C2 (central) | C3 (floor) |
|---|---|---|---|
| Portfolio minus SPY | +12.7 points a year, P = 1.00 | +5.1 points a year, P = 0.89 | +1.8 points a year, P = 0.66 |
| Portfolio minus 60/40 | +13.3 points a year, P = 1.00 | +5.8 points a year, P = 0.91 | +2.5 points a year, P = 0.71 |
| Portfolio minus the portfolio without managed futures | +9.8 points a year, P = 1.00 | +2.5 points a year, P = 0.83 | -0.7 points a year, P = 0.38 |

C2 against SPY is the registered H2 (0.89, bar 0.80). The managed-futures leg alone, the C3 and C2 books against the book without it, has a sign only when the proxy carries a premium, and then not firmly: C2 is above it with P = 0.83, C3 below it (-0.7 points, P = 0.38).

![Growth of $10,000 from 1968](assets/fig01-growth-1968.png)

![Drawdowns](assets/fig02-drawdowns.png)

![Calendar years 1968-87](assets/fig05-calendar-1968-87.png)

## The four crises and the two weaknesses

Fall inside the window / return of the window, after tax (the window returns from the last close before it starts). Proxy era.

| Window (proxy era) | Portfolio, C2 | SPY | 60/40 | No managed futures | Slice in UPRO |
|---|---|---|---|---|---|
| 1968-11 to 1970-06 | -33.6% / -23.7% | -32.7% / -25.5% | -22.5% / -16.9% | -35.1% / -27.4% | 36% of the sessions |
| 1973-01 to 1974-12 | -31.5% / +15.9% | -44.9% / -37.3% | -29.3% / -21.7% | -31.1% / -11.4% | 16% of the sessions |
| 1980-11 to 1982-08 | -38.5% / -8.8% | -19.7% / +3.7% | -12.2% / +10.9% | -43.8% / -19.0% | 48% of the sessions |
| 1987-08 to 1987-12 | -40.4% / -29.7% | -32.9% / -21.4% | -22.3% / -11.4% | -40.6% / -29.6% | 51% of the sessions |

| Legs of the book, proxy era | SPY + managed futures (C2) | GDE | UPRO | IEF | Gold |
|---|---|---|---|---|---|
| 1969-70 | -32.9% / -19.8% | -44.1% / -35.3% | -78.5% / -72.3% | -7.4% / -2.6% | -20.7% / -9.0% |
| 1973-74 | -47.5% / +14.3% | -41.8% / +53.7% | -90.6% / -87.6% | -5.4% / +7.6% | -29.1% / +187.4% |
| 1980-82 | -19.9% / +36.0% | -64.4% / -43.5% | -75.0% / -49.2% | -8.7% / +25.1% | -54.5% / -34.6% |
| 1987 | -32.2% / -21.5% | -27.0% / -16.0% | -80.4% / -69.9% | -7.5% / +2.8% | -4.9% / +4.7% |

**1980-82** is the first weakness, and it reproduces in full: the portfolio's fall is 18.8 points deeper than SPY's (bar: 10), and it ends the window -8.8% while SPY ends +3.7%. The attribution by leg shows where it comes from:

| Leg | Weight | Return of the leg over the window | Weight x return |
|---|---|---|---|
| Stack, SPY + managed futures (C2) | 45% | +36.0% | +16.2% |
| GDE | 35% | -43.5% | -15.2% |
| Slice, UPRO or IEF | 20% | -10.9% | -2.2% |
| Sum of the three contributions | | | -1.2% |
| The portfolio itself, rebalanced and switching | | | -8.8% |

The stack gains over the window and GDE, 35% of the book, loses 44% (gold itself -35%); the slice sits in UPRO in 48% of the sessions. The three contributions sum to -1.2%; the portfolio's own -8.8% is lower and this residual is not decomposed here (rebalancing between the legs and the tax on realised gains are candidates, not measured).

**1987** is the second, and the worst of the history: a fall of -40.4% against SPY's -32.9%, with the slice in UPRO in 51% of the sessions. On 1987-10-19 the stack falls -20.48% against SPY's -20.40%: the proxy part of that day is -0.075%, as the spreading of monthly returns across sessions makes it. The 1987 result therefore says nothing on whether a real trend leg would have cushioned the crash; UPRO falls 61% that day, and the slice was in UPRO in 51% of the window's sessions.

**1973-74** is where the book beats SPY, and the leg does not explain the fall. The fall inside the window is -31.5% against SPY's -44.9%, smaller in all three calibrations (C1 -26.8%, C3 -34.0%), but the book without managed futures falls -31.1% and the stack itself falls -47.5%. GDE itself falls -41.8% inside the window and gains +54% by its end (gold +187%), and the slice sat in UPRO in 16% of the sessions; how the legs combine into the shallower fall was not decomposed. The return of the window is where the leg shows: the book ends +15.9% against -11.4% for the book without it and -37.3% for SPY. **1969-70** is mixed: a fall of -33.6% against SPY's -32.7%, and a window return of -23.7% against -25.5%.

![Falls inside the crisis windows](assets/fig03-crisis-falls.png)

## Hypotheses

| | Registered bar | Measured | Result |
|---|---|---|---|
| H0 | `GFP_XEQ` is chosen with a correlation of at least 0.50 in 1988-2016 | GFP_XEQ, r = 0.557 | **holds** |
| H1 | C3, 1968-87: Sharpe above SPY's and a shallower maximum drawdown | Sharpe 0.25 against 0.17; drawdown -41.2% against -44.9% | **holds** |
| H2 | C2, 1968-87: P(portfolio above SPY) of at least 0.80 | P = 0.894 | **holds** |
| H3 | 1973-74: a smaller fall than SPY's in C1, C2 and C3 | -26.8%, -31.5%, -34.0% against -44.9% | **holds** |
| H4 | C2, 1968-87: CAGR above the portfolio without managed futures | 15.1% against 12.3% | **holds** |
| H5 | 1980-82, C2: a fall at least 10 points deeper than SPY's and a window return below SPY's | fall -38.5% against -19.7% (gap 18.8 points); window -8.8% against +3.7% | **holds** |
| H6 | 1987, C2: a fall deeper than SPY's and the slice in UPRO in at least 40% of the sessions | fall -40.4% against -32.9%; slice in UPRO in 51% | **holds** |
| H7 | C3, 1968-87: CAGR not above the portfolio without managed futures | 11.5% against 12.3% | **holds** |
| H8 | Whole history, C2: CAGR above SPY's and a shallower maximum drawdown | 15.8% against 10.7%; -40.4% against -55.1% | **holds** |
| H9 | The excess over SPY passes at most 4 of the 5 required gates | 5 of 5 passed | **fails** |

H0 to H8 hold. H9 fails: the registered expectation (the legacy ran no gates) was that the excess of the portfolio over SPY would pass at most four of the five required gates; it passes all five. The bar is reported as registered; the gates' reading is in the next section.

## Gates and what they do and do not say

| Gate | Reading | Result |
|---|---|---|
| PBO, required | 0.016 over 10 columns and 12,870 combinations (bar below 0.5) | passes |
| Deflated Sharpe, required | p = 0.011 at the family's n of 10; p = 0.97 at the program's 138,560,752 trials (bar below 0.05) | passes at the family's n |
| Walk-forward, required | 7 of 8 windows positive (bar 6) | passes |
| Bootstrap of the Sharpe, required | 0.10 to 0.97 at 99.9%, Sharpe of the excess curve 0.51 | passes |
| Cost stress, required | Sharpe of the excess curve 0.50 at 2x and 0.50 at 3x, against 0.51 | passes |
| Last 12 months, monitoring | -5.4%, 2025-11-27 to 2026-11-27 | negative |
| Last 3 months, monitoring | -9.6%, 2026-08-27 to 2026-11-27 | negative |

The excess curve is `cumprod(1 + r_C2 - r_SPY)`, daily, from 1968-04. Five of five required gates pass at the family's n of 10. The deflated Sharpe is the one that depends on how the trials are counted: at the program's 138,560,752 trials p is 0.97, and the registered family's n is what the pre-registration fixed. Two limits weaken that reading. The post says the 45/35/20 weights were chosen on 2000-2026, about 27 of the 59 years of the gates' sample, and the family's n of 10 does not count that search. And the nine PORT columns of the PBO matrix are identical from 1988 (the check of B differs by at most 6e-15), about two thirds of the sample, so the PBO compares the proxies and the leg's absence almost only in 1968-87. The two monitoring gates, the last 12 and the last 3 months, are negative: the portfolio has trailed SPY lately (-5.4% and -9.6%), which is not part of the required count. In the relative view the portfolio ends 14.0 times SPY's wealth with an excess CAGR of 4.6%, and beats it in 84% of 12,242 overlapping 10-year windows (about 6 independent ones); the deepest relative drawdown against SPY is -43.1%.

## Robustness

**The three proxies against the three calibrations (1968-87).** The calibration pins the proxy's mean and scales its volatility by one factor, so the CAGR and the Sharpe of C2 and C3 hardly move with the proxy; what the choice changes is the path, and it shows in the drawdown and in C1:

| Proxy (CAGR / drawdown / Sharpe, 1968-87) | C1 | C2 | C3 |
|---|---|---|---|
| `GFP_MA` | 23.8% / -44.8% / 0.70 | 15.1% / -46.1% / 0.39 | 11.5% / -46.7% / 0.25 |
| `GFP_XEQ` | 23.4% / -39.7% / 0.69 | 15.1% / -40.4% / 0.39 | 11.5% / -41.2% / 0.25 |
| `MLM_REP` | 24.6% / -41.1% / 0.72 | 15.1% / -41.9% / 0.39 | 11.5% / -44.0% / 0.25 |

**Costs, delay and tax.**

| Portfolio C2 | CAGR, 1968-87 | Drawdown, 1968-87 | CAGR, whole history | Drawdown, whole history |
|---|---|---|---|---|
| Base: 5 bps a side, one session of lag | 15.1% | -40.4% | 15.8% | -40.4% |
| Costs at 2x | 15.1% | -40.4% | 15.8% | -40.4% |
| Costs at 3x | 15.0% | -40.4% | 15.7% | -40.4% |
| D+1: one more session of delay | 15.1% | -40.1% | 15.6% | -40.1% |
| Portfolio C2, before tax | 16.5% | -40.4% | 17.2% | -40.4% |
| Without managed futures, before tax | 13.4% | -42.1% | 13.9% | -44.3% |
| SPY, before tax | 9.5% | -44.9% | 10.7% | -55.1% |
| 60/40, before tax | 9.2% | -29.1% | 9.3% | -32.6% |

Costs at three times and one more session of delay leave the CAGR within 0.1 points in 1968-87; the tax takes 1.4 points of the portfolio's CAGR in that period.

**Two halves of the proxy era (the first half is a prefix of the T run, the second a fresh run).**

| CAGR / drawdown, after tax | Portfolio C2 | Without managed futures | SPY |
|---|---|---|---|
| 1968-04-02 to 1977-12-31 | 14.1% / -33.6% | 8.7% / -35.1% | 3.9% / -44.9% |
| 1978-01-02 to 1987-12-31 | 16.5% / -40.4% | 16.3% / -43.6% | 15.4% / -32.9% |

**Rolling 10-year windows over the whole history.**

| 10-year CAGR, after tax, whole history | Worst (window ends) | Median |
|---|---|---|
| Portfolio, C2 (central) | 3.0% (2009-02) | 15.5% |
| Portfolio, C3 (floor) | 3.0% (2009-02) | 14.6% |
| Portfolio, C1 (ceiling) | 3.0% (2009-02) | 17.5% |
| Without managed futures | 1.2% (2009-02) | 12.8% |
| SPY | -3.4% (2009-02) | 12.6% |
| 60/40 | 0.1% (2009-02) | 8.7% |

The portfolio beats SPY in 13 of the 20 calendar years of 1968-87 and in 37 of 59 years of the whole history.

![Rolling 10-year CAGR](assets/fig04-rolling-10y.png)

## What changed vs the original post

The post's numbers come from the legacy study, which ended on 2026-09-30 and ran on its own engine. Three columns: the legacy (and the post), this study at the post's window end, and this study to 2026-11-27.

| Whole history, after tax | The legacy (the post rounds some of these, e.g. 16.0% for C2's 15.9%) | Rebuilt, to 2026-09-30 | Rebuilt, to 2026-11-27 |
|---|---|---|---|
| Portfolio, C2 (central): CAGR | 15.9% | 16.1% | 15.8% |
| Portfolio, C3 (floor): CAGR | 14.7% | 14.9% | 14.6% |
| Portfolio, C1 (ceiling): CAGR | 18.7% | 18.8% | 18.5% |
| Without managed futures: CAGR | 12.9% | 13.0% | 12.7% |
| SPY: CAGR | 10.8% | 10.8% | 10.7% |
| 60/40: CAGR | 8.6% | 8.6% | 8.6% |
| Portfolio, C2 (central): maximum drawdown | -41.6% | -40.4% | -40.4% |
| SPY: maximum drawdown | -55.1% | -55.1% | -55.1% |
| Portfolio, C2 (central): Sharpe | 0.62 | 0.62 | 0.61 |
| SPY: Sharpe | 0.46 | 0.46 | 0.45 |
| Portfolio C2: $10,000 became | $57.4M | $63.0M | $55.1M |
| 1968-87, Portfolio, C2 (central): CAGR | 15.0% | 15.1% | 15.1% |
| 1968-87, Portfolio, C3 (floor): CAGR | 11.4% | 11.5% | 11.5% |
| 1968-87, Portfolio, C1 (ceiling): CAGR | 23.2% | 23.4% | 23.4% |
| 1968-87, Without managed futures: CAGR | 12.2% | 12.3% | 12.3% |
| 1968-87, SPY: CAGR | 9.5% | 9.5% | 9.5% |
| 1968-87, Portfolio C2: maximum drawdown | -40.4% | -40.4% | -40.4% |
| 1988 to the end, Portfolio C2: CAGR | 16.5% | 16.7% | 16.3% |
| 1988 to the end, Portfolio C2: maximum drawdown | -41.6% | -39.8% | -39.8% |

| Cell, 1968-87 (C2 unless said) | Legacy | Rebuilt, to 2026-11-27 |
|---|---|---|
| Fall inside 1973-74, portfolio | -31.5% | -31.5% |
| Fall inside 1980-82, portfolio | -38.5% | -38.5% |
| Fall inside 1987, portfolio | -40.4% | -40.4% |
| Return of the window 1987, portfolio | -30.9% | -29.7% |
| Return of the window 1980-82, portfolio | -8.8% | -8.8% |
| Slice in UPRO, 1980-82 / 1987 | 48% / 50% | 48% / 51% |
| Bootstrap against SPY | +5.0 points, P = 0.89 | +5.1 points, P = 0.89 |
| Calendar years above SPY, 1968-87 / 1968 to the end | 13 / 38 | 13 / 37 of 59 |
| Worst 10-year CAGR / median, portfolio C2 | 2.8% / 15.2% | 3.0% / 15.5% |

- **The window.** The post stops on 2026-09-30; this study runs to 2026-11-27, two more months. The parity column is the rebuild at the post's own end, the way the table above reads it; 290 of 301 cells fall within the tolerance fixed before the run.
- **The engine is new.** The legacy used its own loop; this study uses `oq_tools.core.sim`: orders at the close, 5 bps a side, the 15% tax. The legacy's published drawdown was not reproducible from the legacy repository when checked once: re-run on its own cache the legacy code gives a CAGR of 16.10%, a maximum drawdown of -40.35% and a 2008 fall of -39.34%, which is this study's (16.13%, -40.35%, -39.33%), where its published file says -41.59%. The difference sits in the legacy's published file, not in its code, and its cause is most likely an older data vintage; that was not traced further. The re-run is a one-off diagnostic, stored as literals in `run.py` and `summary.json` and not recomputed by the study's own run; no number of the study uses it.
- **The maximum drawdown now lands in 1987, not 2008.** The post and the legacy read -41.6% for the whole history; rebuilt it is -40.4%, the 1987 fall, with 2008 at -39.3%. The legacy publishes the same figure for 2008 and for the whole history.
- **The two 1980-82 figures are two measures.** The fall inside the window is -38.5%; the return from the last close before the window to its last is -8.8%. The legacy REPORT quotes the second, its WRITEUP and the post text the first (as meta.yaml records); both are reported here, and the registered bar (H5) reads both.
- **The worst calendar year** of the portfolio (C2) is -21% (1969), in the proxy era; 2008 is -19.1%. The post's table reads -23% (2008) for the same cell; the rebuild does not reproduce it and the difference was not traced.
- **The MLM replica** is rebuilt from the current Pink Sheet vintage (2026-12), not the 2025 one the legacy read; the two cells of `MLM_REP` outside the tolerance say so.
- **Years above SPY**: 37 of 59 here; the post said 38.

The 11 cells outside the tolerance, with the legacy and rebuilt values at the post's window:

| Table | Row | Metric | Legacy | Rebuilt | Tolerance | Note |
|---|---|---|---|---|---|---|
| stats_T | PORT_C1 | mdd | -0.4159 | -0.3984 | 0.01 |  |
| stats_T | PORT_C2 | mdd | -0.4159 | -0.4035 | 0.01 |  |
| stats_B | PORT_C1 | mdd | -0.4158 | -0.3984 | 0.01 |  |
| stats_B | PORT_C2 | mdd | -0.4158 | -0.3984 | 0.01 |  |
| stats_B | PORT_C3 | mdd | -0.4158 | -0.3984 | 0.01 |  |
| rolling10_T | PORT_C1 | median | 0.1713 | 0.1746 | 0.003 |  |
| crisis_window_A | 60/40 | 1987 | -0.1291 | -0.1141 | 0.015 |  |
| robustness_A | MLM_REP_C1 | cagr | 0.2492 | 0.2461 | 0.003 | the Pink Sheet vintage differs (2026-12 against 2025) |
| robustness_A | MLM_REP_C3 | mdd | -0.4210 | -0.4400 | 0.01 | the Pink Sheet vintage differs (2026-12 against 2025) |
| crash_T | PORT_C2 | 2008 | -0.4159 | -0.3933 | 0.015 |  |
| bridge_2000_2026 | PORT_C2 | cagr | 0.1464 | 0.1504 | 0.003 |  |

Nothing was adjusted to bring them inside.

## Conclusion / what I'd run

- **What the evidence supports**: in the 58 years of data the book earns more than SPY with a shallower maximum drawdown, and in the proxy era it does so with a proxy of moderate quality and a leg whose scale is a choice; in the proxy era C3, the floor with no premium in the leg, is still 2.0 points above SPY, but the bootstrap gives P = 0.66 for that, so it is not established; the size of the edge depends on the leg. Calling it 15.1% against 9.5% is calling C2; the honest range of the proxy era is 11.5% to 23.4%.
- **What it does not support**: the 1987 fall, because the proxy cannot see a one-day crash; the 1980-82 numbers as a forecast, because GDE, which carries the loss (44% over the window, gold -35%), exists only as a simulation before 2022, and gold was not freely tradable before 1974-12-31; and any claim that the managed-futures leg earned its keep in 1968-87, which C3 says it need not have.
- **What I'd run**: the history does not argue against the post's portfolio, and it adds the size of the worst case: falls of 40.4% (1987), 39.3% (2008), 38.5% (1980-82), 36.0% (2000-02) and 35.7% (Covid), and a 10-year stretch that earned 3.0% a year. The extension is supporting evidence of moderate quality, not a reason to size the position up.

## Fund due diligence (Rule 6)

The funds the portfolio holds, read on 2026-12-14 unless stated, with the date of each figure. SPY is the signal only; KMLM and DBMF appear only as series.

| Fund | Role | Expense ratio | Net assets | Inception | Source | What to watch |
|---|---|---|---|---|---|---|
| RSST | the stack (45% with JPFP; the model is the simulated stack, not either fund) | 0.99% | US$521.66M as of 2026-12-10 (the issuer's home page); US$531.91M at the close of 2026-12-11 (stockanalysis.com) | 2023-09-05 | returnstackedetfs.com, read 2026-12-14 | a young fund; trend drag in equity rallies; a change of manager would break the thesis |
| JPFP | the stack, with RSST | 0.59% | US$142M on 2026-12-01 (stockanalysis.com, read 2026-12-09, five days before this report) | 2026-05-27 | stockanalysis.com, read 2026-12-09 | six months of history; the study's stack is SPY plus the simulated KMLM and DBMF legs minus cash, so no number of it is the fund's |
| GDE | gold plus equity, 35% | 0.20% | US$357.79M, the figure checked 2026-12-12 (stockanalysis.com, read 2026-12-14; the issuer's page returned HTTP 403, so the figure is from the aggregator only) | 2022-03-17 | stockanalysis.com | a stacked gold-and-equity fund; it lost 44% in the 1980-82 rebuild |
| UPRO | the slice, when SPY is above its average | 0.88% (a waiver to 2027-09-30) | US$4.198B as of 2026-12-11 (proshares.com); US$4.63B (stockanalysis.com, undated) | 2009-06-25 | proshares.com, read 2026-12-14 | the daily reset: -61% on 1987-10-19 in the rebuild |
| IEF | the slice, when SPY is below its average | 0.15% | about US$44.1B on 2026-11-11 (iShares page, read 2026-12-09, older than a month), effective duration 6.93 | 2002-07-22 | iShares, read 2026-12-09 | duration risk when rates rise with equities |

No closure, adviser change or merger was mentioned on the pages read. The aggregator and issuer figures for RSST and UPRO differ (2% and 10%); the issuer's figure is the one used.

## Caveats

- **The proxy explains about 31% of the variance** of the thing it replaces, so the 1968-87 managed-futures leg is a scaled guess; the three calibrations bracket the premium but not the shape.
- **The proxy is spread over each month**, so its 1987-10-19 and any other one-day crash is not in it.
- **Gold was not investable until 1974-12-31** and GDE is a simulation until its launch in 2022; the 1969-70 numbers and the 1973-74 window (gold +187% to 1974-12-31, which an American investor could not hold) lean on it.
- **Spot instead of futures, hard red winter instead of soft red wheat, 23 of 25 markets** in `MLM_REP`: the replica is not the MLM index. Selection and calibration read `GFP_XEQ`, which is not affected.
- **The CAGRs are nominal**, so the 1970s' inflation lifts all of them; the comparison with SPY is like with like, the absolute levels are not.
- **The Brazilian tax of 15% is applied to the whole history**, including the years before Law 14,754 existed; before tax the proxy-era CAGR of C2 is 16.5%.
- **GFP is recorded as CC BY 4.0 with a request for the authors' consent for commercial use** (meta.yaml); check the terms at the source before any commercial reuse. KMLM and DBMF are used as series, not recommended funds.
- **The weights were chosen on 2000-2026**, as the post says, so the 1968-87 and 1988-1999 results are out of sample for the weights but not for the slice's signal, and the family's n does not count that search.
- **The stack modelled is not a fund**: it is SPY plus the simulated KMLM and DBMF legs minus cash; RSST and JPFP are not in any number.
- **Overlapping windows**: the 10-year windows are not independent (6 independent ones in the whole history); read the shares as directions.
- **H9 is a result, not a bug**: the registered bar failed and is reported as such.

## Reproduce

```sh
uv run python studies/portfolio/005-final-portfolio-1968-mf-proxy/src/run.py
uv run pytest -q studies/portfolio/005-final-portfolio-1968-mf-proxy/tests
```

The run takes about eleven seconds and reads the store only. The legacy numbers it compares with are embedded as literals in `run.py` (parity cells only).

## References

- Baltussen, G., Swinkels, L. and van Vliet, P. (2021). Global factor premiums, Journal of Financial Economics: the data (GFP), figshare 14237024, CC BY 4.0, the source of `GFP_MA` and `GFP_XEQ`.
- World Bank, Commodity Price Data (the Pink Sheet), monthly series; Federal Reserve Board, Statistical Release H.10 (foreign exchange rates).
- Mount Lucas Management, the MLM Index rule (12-month average, equal weights), the model of `MLM_REP`.
- Lopez de Prado, M. (2018). Advances in Financial Machine Learning: the probability of backtest overfitting and the deflated Sharpe ratio.
- Politis, D. and Romano, J. (1994). The stationary bootstrap, Journal of the American Statistical Association.
- Studies this one joins: portfolio/000 (the portfolio from 1988), portfolio/004 (the stack's timing), return-stacking/000 (the stacked core).
- The legacy `mf-long-proxy` study (SPEC, WRITEUP, REPORT, `results/proxies.json`, `results/long_run.json`) and the post "Return stacking, part 4.5 … back to 1968" (r/LETFs, 2026-11-01).

<!-- validation: Opus validator, 2 rounds, both keep-draft. Round 1: run and summary reproduce byte for byte, numbers match; 10 material text problems (GFP authors, simulated rather than real fund series, 1973-74 cause, a conclusion on sign, the gold caveat, an unmeasured quarters claim, the 1980-82 GDE cause and residual, tax as a source of edge, the legacy re-run wording) and 11 cosmetic, fixed in eb131f1. Round 2: reproduction and numbers exact again; 4 material problems (the gates section omits that the weights were chosen on 2000-2026 and that the PBO columns coincide from 1988; the 1973-74 cause; the worst-case frequency in the conclusion; the worst calendar year 2008 against the post) and 13 cosmetic, fixed in the commit that carries this comment. No third read; the report stays draft until one. -->
