---
title: "The vehicle of the 3x in the 20% slice: UPRO stays. The modelled future gives back in tax what it saves in carry, and LEAPS on the real chain lose 0.41 points a year in the portfolio"
slug: trend-sleeve/003-sleeve-vehicle
date: 2026-12-09
status: published
language: en
series: trend-sleeve
asset_class: [us-equity, letf, futures, options, treasuries]
topics: [sleeve, vehicle, futures, leaps, tax, leverage-cost, gates]
related: [return-stacking/004-return-stacking-part2, portfolio/000-return-stacking-final-portfolio, trend-sleeve/001-sleeve-verification, trend-sleeve/002-sleeve-exit-asset]
---

# The vehicle of the 3x in the 20% slice: UPRO stays. The modelled future gives back in tax what it saves in carry, and LEAPS on the real chain lose 0.41 points a year in the portfolio

**TL;DR**

- **UPRO stays as the vehicle; neither alternative meets the rule fixed before the run.** The modelled micro future (MES, 0.40% a year of funding spread) in study portfolio/000's final portfolio, after the 15% tax with the final liquidation, has P(CAGR above UPRO's) of 0.617 on UPRO's real life (2009-06-25 on) and 0.781 on 2000-2026 (bar: 0.95 on both), and with a 1.00% spread its CAGR gap is -0.20 pp against UPRO (bar: above zero): all three clauses fail. LEAPS on the real SPY chain (2010-2023) are -0.41 pp a year against UPRO in the portfolio (bar: at least -0.30) with a drawdown gap of +0.4 pp (bar: at least -2 points): the return clause fails. Eight of the nine registered hypotheses came out as registered; H9 did not (the future passes 4 of the 5 required gates, the bar said at most 3).
- **The future is cheaper to carry and the tax takes it back.** UPRO costs 2.64% a year to carry 3x (median of 2010-2026, against 3 x the index less 2 x the T-bill), the modelled future 1.47%. On the slice alone (UPRO's real life) that is a CAGR gap of +0.83 pp before tax; marking the future to market every year, as the Law 14,754 reading does for derivatives, while UPRO realises only on a sale, turns it into -0.50 pp after tax with the final liquidation, a drop of 1.33 points. In the portfolio the gap is +0.17 pp before and +0.07 pp after, P 0.617: a tie.
- **LEAPS lose on the real chain and win on Black-Scholes: the model cannot be trusted.** On the slice alone the real chain gives -2.91 pp for the primary (-1.96 pp before tax); flat-VIX Black-Scholes on the same window gives +14.00 pp. The pricer underprices the calls the real chain bought by a median 16.9% and its LEAPS fund makes 40.7% a year against 18.7% for the real one (daily-return correlation 0.52). The synthetic chain is for the shape of 2000-02 and 2008, not for the size.
- **Practical limits.** Whole MES contracts keep the 20% slice within 3x +-5% only from a US$1,000,000 portfolio (US$500,000 at the S&P 500 close of 2026-11-20: the threshold moves with the index level, so H5 now fails); a 3x LEAPS slice spends 85% of the slice in premium (Black-Scholes price on 2026-11-27) and needs the broker's options permission, not the leveraged-ETF one.
- **Everything is a model or in-sample.** The store has no index future, so the MES is a modelled fund (a fixed funding spread over the T-bill, a collateral drag, a roll cost); the real chain ends in 2023; the legacy parity has 213 of 282 cells inside the tolerance and 69 outside, listed below by cause.

## Why

The 20% slice of the final portfolio (study portfolio/000) is UPRO while SPY closes above 1.02 times its 200-day average, IEF below 0.98 times, held in between; the rule has been verified (study trend-sleeve/001) and its exit asset chosen (study trend-sleeve/002). This study asks about the **vehicle** of the "on" state: UPRO costs a 0.88% to 0.91% expense ratio and pays a swap financing it does not publish, and it needs a leveraged-ETF permission that some brokers refuse. The legacy asked whether the same slice, with the same signal, would be better built with **micro E-mini S&P futures** at 3x with the collateral in T-bills (`tat-futures-vehicle`), or with **SPY LEAPS calls** at about 3x (`tat-leaps-vehicle`). It found that the future is cheaper to carry before tax and not after (the daily settlement realises the gain every year), and that LEAPS fail a non-inferiority rule on the real chain.

This study rebuilds both on the market store, after the 15% tax with the final liquidation and 5 bps a side, with the trial family counted and the tax timing modelled, since it is the whole result. Nine hypotheses (H1 to H9), their bars, the 24 configurations and the family were registered in `meta.yaml` and committed before the first run (the pre-registration commit, then the rules and their tests, then the run). The bars come from the legacy's numbers, so they test the rebuild and not a fresh claim. There is no post: the comparison is with the legacy.

## Data & method

- **Data**: the market store (`oq_data.store`) through the frames of studies return-stacking/004, portfolio/000, trend-sleeve/001 and trend-sleeve/002, loaded from their files and never edited; nothing was synced, imported or written, and no provider was created. **The store has no index future** (`future_eod` holds only the VIX future), so the MES is modelled. **It has a real SPY option chain**: `option_eod`, provider kaggle, SPY, 2010-01-04 to 2023-12-29, 3,500 sessions; the calls with 200 to 900 days to expiry (2,847,145 rows) were read through `oq_data.store.sql`, which opens the database read-only.
- **The slice and the rulers**: signal at the close of t, switch at the close of t+1, the new asset earns from t+2, 5 bps a side, 15% of each calendar year's net realised gain (USD). **S** is the slice alone at 100%; **P** is study portfolio/000's final portfolio (30 RSST + 15 JPFP / 35 GDE / 20 slice; the legacy's 45 / 35 / 20 CART-UPRO). Windows: **REAL_F** (UPRO's real life, 2009-06-25 to 2026-11-27; decides for the future), **MAIN** (1999-12-31 on), **LONG** (1987-12-31 on, descriptive), **REAL_O** (2010-01-04 to 2023-12-29, the real chain; decides for LEAPS). The synthetic LEAPS window **SYN** is MAIN.
- **The modelled MES (`FUT3`)**: the daily return of a fund of 3x the S&P 500 with its collateral in T-bills, r = (cash - h/252) + 3 (idx - cash - s/252), with idx the SPYSIM return plus 0.0945% / 252 (the SPY expense ratio given back), cash the T-bill return (CASHX), h = 0.15% a year of loss on the collateral, **s the funding spread over the T-bill: 0.40% a year (primary) and 1.00% (stress)**, fixed because there is no future to measure the basis; a quarterly roll costs 1 bp of the notional (3 bp of the equity) on the last session on or before 8 days before the third Friday of March, June, September and December. `d` keeps 3x every day (the same mechanics as UPRO); `m` goes back to 3x on the last session of each month and drifts in between. With s = h = 0 and no roll it equals cash + 3 (idx - cash) to 0e+00.
- **LEAPS**: buy SPY calls with the target delta and about 730 days to expiry (window 525 to 839; on the real chain the expiry closest to 730, then the strike with the delta closest to the target), quantity 3 x equity / (delta x spot x 100), fractional, cut so that the premium at the ask fits a cap of 95% of the slice; roll at 365 days; on the first session of each month, if the delta leverage leaves 3 +-0.5, back to 3x; off, sell everything (cash earns the T-bill, the engine holds IEF). Fills at the mid plus 25% of the half-spread (minus for a sell) and US$ 0.65 a contract; the daily mark is the mid, the last mid on a day with no quote. The simulator trades at the close on which the engine trades and the entry cost, which falls on a day the engine does not carry, is moved to the next session's return (the product of the returns is kept to 9e-15). Four configurations: d0.70 3x (primary), d0.60 3x, d0.80 with a 90% cap, d0.80 2x.
- **Two chains**: the **real chain** decides; **Black-Scholes** with sigma = VIX / 100 flat for every strike and maturity, r = the 3-month bill, q = the 12-month dividend yield of SPY (mean 1.76%) and the relative half-spread measured on the contracts the real chain bought (1.59%, 1.72%, 1.24%, 1.24%) only describes: it reaches 2000-02, 2008 and 2024-26.
- **Tax**: the MES and LEAPS are marked to market, which realises the year's gain at its last close (`oq_tools.core.sim.simulate(..., mtm=...)`, added for this study); UPRO and IEF realise on a sale. The measure is the net curve **with the final liquidation** (everything sold at the last close, the tax on the unrealised gain paid), because the study is about when the gain is realised and UPRO should not get its deferral for free; the convention of studies return-stacking/004 to trend-sleeve/002 (final sale deferred) is reported beside it. The Brazilian rule is applied in USD: the PTAX is not in the database.
- **Tests**: the monthly log-return of each vehicle's curve after tax less UPRO's; the average yearly gain (exp(12 x the mean) - 1); P(ends ahead) by a paired stationary bootstrap (5,000 resamples, mean block 12 months, seed 0). The seven gates of `oq_tools.validation` on the curve of the daily log-return difference over UPRO before tax, in P, with the PBO over the five vehicles of each family and the deflated Sharpe at the family's n.
- **Trials**: 24 configurations (4 MES, 4 LEAPS on the real chain and 4 on Black-Scholes, each on 2 rulers) in the family `leveraged-sleeve-signal`; with the ledger's 1,068,455 cumulative n (the legacy's two measured-spread configurations are added to the ledger), the power of the bars is not tabulated (0.0) and every deflated number is a floor.

| measure | value |
|---|---|
| real chain (SPY calls, DTE 200 to 900) | 2,847,145 rows, 3,500 sessions, 2010-01-04 to 2023-12-29 |
| relative half-spread of the contracts the real chain bought (median), by configuration | LEAPS-d70-3x 1.59%, LEAPS-d60-3x 1.72%, LEAPS-d80-max 1.24%, LEAPS-d80-2x 1.24% |
| mean dividend yield of SPY used by Black-Scholes, 2000 on | 1.76% |
| sessions of each ruler | S|REAL_F 4,384, P|REAL_F 4,384, S|MAIN 6,768, P|MAIN 6,768, S|LONG 9,801, P|LONG 9,801, S|REAL_O 3,522, P|REAL_O 3,522 |

## The cost of carrying 3x

![The yearly cost of carrying 3x](assets/fig01-carry-cost.png)

Per calendar year, the mean daily gap of each fund to 3 x the index less 2 x the T-bill, times 252 (positive: the fund earns less than the replica).

| year | UPRO (real fund) | UPROSIM | MES 0.40% | MES 1.00% |
|---|---|---|---|---|
| 2000 | — | 4.48% | — | — |
| 2001 | — | 4.05% | — | — |
| 2002 | — | 2.70% | — | — |
| 2003 | — | 2.67% | — | — |
| 2004 | — | 2.44% | — | — |
| 2005 | — | 3.04% | — | — |
| 2006 | — | 3.79% | — | — |
| 2007 | — | 4.67% | — | — |
| 2008 | — | 3.74% | — | — |
| 2009 | 1.77% | 1.97% | 1.47% | 3.27% |
| 2010 | 2.01% | 2.01% | 1.47% | 3.27% |
| 2011 | 2.64% | 2.63% | 1.47% | 3.27% |
| 2012 | 1.63% | 1.63% | 1.47% | 3.27% |
| 2013 | 2.55% | 2.55% | 1.47% | 3.27% |
| 2014 | 2.36% | 2.37% | 1.47% | 3.27% |
| 2015 | 2.45% | 2.45% | 1.47% | 3.27% |
| 2016 | 1.99% | 1.99% | 1.47% | 3.27% |
| 2017 | 2.49% | 2.49% | 1.47% | 3.27% |
| 2018 | 2.92% | 2.98% | 1.47% | 3.27% |
| 2019 | 2.82% | 2.82% | 1.47% | 3.27% |
| 2020 | 3.00% | 3.01% | 1.47% | 3.27% |
| 2021 | 2.63% | 2.63% | 1.47% | 3.27% |
| 2022 | 2.96% | 2.94% | 1.47% | 3.27% |
| 2023 | 3.13% | 3.10% | 1.47% | 3.27% |
| 2024 | 3.34% | 3.35% | 1.47% | 3.27% |
| 2025 | 4.34% | 4.33% | 1.47% | 3.27% |
| 2026 | 3.41% | 3.41% | 1.45% | 3.25% |
| median 2010-2026 | 2.64% | — | 1.47% | 3.27% |

UPRO's real fund costs a median of 2.64% a year over 2010 to 2026 (mean 2.75%; the legacy: 2.43% and 2.46%), and the simulation UPROSIM 3.51% on average over 2000 to 2008 (the legacy: 2.91%). The modelled future costs 1.47% with a 0.40% spread and 3.27% with 1.00%: it is built from the registered parameters, so this is arithmetic and not a finding (H2 passes: UPRO at least 2.0%, the future at most 1.5%; the future is 0.03 points inside its bar). What the result says is that UPRO's carry sits between the 0.40% and 1.00% futures: the break-even spread, derived here from the two medians as 0.40% plus a third of their gap, is near 0.79% a year.

## Futures in the slice and in the portfolio

![The slice alone with each vehicle, 2009-2026](assets/fig02-growth-futures.png)

P, UPRO's real life (REAL_F, the window that decides):

| vehicle | CAGR | before tax | tax deferred | max drawdown | Sharpe | worst year | 2000-02 | 2008 | 2011-08 | 2018-Q4 | Covid | 2022 | gap to UPRO | gap before tax | drawdown gap | P(ends ahead) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| UPRO | 18.43% | 20.45% | 19.02% | -33.9% | 0.88 | -17.9% | — | — | -17.2% | -22.4% | -33.9% | -21.9% | — | — | — | — |
| MES, 0.40% daily | 18.52% | 20.66% | 19.04% | -33.8% | 0.88 | -18.7% | — | — | -17.2% | -22.4% | -33.8% | -21.9% | +0.07 pp | +0.17 pp | +0.0 pp | 0.617 |
| MES, 1.00% daily | 18.19% | 20.29% | 18.71% | -33.8% | 0.87 | -18.8% | — | — | -17.2% | -22.4% | -33.8% | -21.9% | -0.20 pp | -0.14 pp | +0.0 pp | 0.205 |
| MES, 0.40% monthly | 18.67% | 20.82% | 19.19% | -33.4% | 0.89 | -18.8% | — | — | -17.3% | -22.4% | -33.4% | -21.9% | +0.20 pp | +0.31 pp | +0.4 pp | 0.802 |
| MES, 1.00% monthly | 18.35% | 20.46% | 18.86% | -33.4% | 0.88 | -18.9% | — | — | -17.3% | -22.4% | -33.4% | -22.0% | -0.07 pp | +0.01 pp | +0.4 pp | 0.372 |

2009-06-25 to 2026-11-27, 210 months, 1.61 switches a year. CAGR after tax with the final liquidation; the gap is the average yearly gain over UPRO.

S, the same window:

| vehicle | CAGR | before tax | tax deferred | max drawdown | Sharpe | worst year | 2000-02 | 2008 | 2011-08 | 2018-Q4 | Covid | 2022 | gap to UPRO | gap before tax | drawdown gap | P(ends ahead) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| UPRO | 22.26% | 25.37% | 22.49% | -58.5% | 0.71 | -49.2% | — | — | -29.9% | -36.1% | -44.5% | -51.1% | — | — | — | — |
| MES, 0.40% daily | 21.64% | 26.41% | 21.65% | -58.0% | 0.70 | -52.8% | — | — | -29.9% | -36.2% | -44.4% | -50.9% | -0.50 pp | +0.83 pp | +0.5 pp | 0.322 |
| MES, 1.00% daily | 19.96% | 24.51% | 19.96% | -58.2% | 0.66 | -52.9% | — | — | -29.9% | -36.3% | -44.4% | -51.1% | -1.88 pp | -0.68 pp | +0.3 pp | 0.058 |
| MES, 0.40% monthly | 22.45% | 27.33% | 22.45% | -58.1% | 0.72 | -53.0% | — | — | -30.4% | -36.3% | -43.9% | -51.2% | +0.15 pp | +1.56 pp | +0.3 pp | 0.544 |
| MES, 1.00% monthly | 20.77% | 25.44% | 20.77% | -58.4% | 0.68 | -53.2% | — | — | -30.5% | -36.5% | -44.0% | -51.4% | -1.21 pp | +0.06 pp | +0.1 pp | 0.146 |

2009-06-25 to 2026-11-27, 210 months, 1.61 switches a year. CAGR after tax with the final liquidation; the gap is the average yearly gain over UPRO.

In the portfolio the future with a 0.40% spread makes 18.52% against 18.43% for UPRO (+0.07 pp, P 0.617, drawdown gap +0.0 pp): a tie, well below the 0.95 the rule asks. On 2000-2026 (MAIN) the gap is +0.14 pp with P 0.781, and on the long history (LONG, from 1988, descriptive) +0.22 pp with P 0.940. With the stress spread the future is -0.20 pp against UPRO in P and -1.88 pp on the slice alone. The monthly rebalance (+0.20 pp in P, P 0.802) is better in this window because the exposure drifts below 3x after rises, which is leverage less, not carry saved; it was registered as a variant and not as a candidate.

MAIN and LONG:

| vehicle | CAGR | before tax | tax deferred | max drawdown | Sharpe | worst year | 2000-02 | 2008 | 2011-08 | 2018-Q4 | Covid | 2022 | gap to UPRO | gap before tax | drawdown gap | P(ends ahead) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| UPRO | 13.19% | 14.65% | 13.56% | -40.5% | 0.64 | -21.4% | -33.0% | -40.1% | -17.2% | -22.4% | -33.9% | -21.9% | — | — | — | — |
| MES, 0.40% daily | 13.35% | 14.91% | 13.67% | -39.8% | 0.65 | -20.7% | -32.6% | -39.6% | -17.2% | -22.4% | -33.8% | -21.9% | +0.14 pp | +0.22 pp | +0.7 pp | 0.781 |
| MES, 1.00% daily | 13.08% | 14.60% | 13.39% | -39.8% | 0.64 | -20.7% | -32.8% | -39.6% | -17.2% | -22.4% | -33.8% | -21.9% | -0.10 pp | -0.05 pp | +0.6 pp | 0.291 |
| MES, 0.40% monthly | 13.56% | 15.14% | 13.88% | -39.5% | 0.66 | -20.8% | -31.9% | -39.5% | -17.3% | -22.4% | -33.4% | -21.9% | +0.32 pp | +0.42 pp | +0.9 pp | 0.951 |
| MES, 1.00% monthly | 13.29% | 14.83% | 13.61% | -39.6% | 0.65 | -20.8% | -32.0% | -39.6% | -17.3% | -22.4% | -33.4% | -22.0% | +0.08 pp | +0.15 pp | +0.9 pp | 0.662 |
| LEAPS d0.70 3x (Black-Scholes) | 15.29% | 17.09% | 15.63% | -38.5% | 0.79 | -21.0% | -32.7% | -38.5% | -15.4% | -18.5% | -24.8% | -18.2% | +1.85 pp | +2.12 pp | +2.0 pp | 0.999 |
| LEAPS d0.60 3x (Black-Scholes) | 15.56% | 17.40% | 15.91% | -38.1% | 0.82 | -21.0% | -33.1% | -38.1% | -14.1% | -17.1% | -22.5% | -17.5% | +2.09 pp | +2.40 pp | +2.3 pp | 0.997 |
| LEAPS d0.80 max (Black-Scholes) | 14.68% | 16.39% | 15.02% | -38.9% | 0.76 | -21.0% | -32.3% | -38.9% | -15.7% | -20.0% | -26.9% | -18.9% | +1.31 pp | +1.51 pp | +1.5 pp | 0.994 |
| LEAPS d0.80 2x (Black-Scholes) | 13.57% | 15.13% | 13.92% | -37.9% | 0.73 | -20.4% | -30.0% | -37.9% | -14.7% | -18.7% | -27.2% | -18.5% | +0.33 pp | +0.42 pp | +2.6 pp | 0.684 |

1999-12-31 to 2026-11-27, 323 months, 1.56 switches a year. CAGR after tax with the final liquidation; the gap is the average yearly gain over UPRO.

| vehicle | CAGR | before tax | tax deferred | max drawdown | Sharpe | worst year | 2000-02 | 2008 | 2011-08 | 2018-Q4 | Covid | 2022 | gap to UPRO | gap before tax | drawdown gap | P(ends ahead) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| UPRO | 15.94% | 17.50% | 16.22% | -39.9% | 0.74 | -19.4% | -36.0% | -39.3% | -16.5% | -22.3% | -35.7% | -22.3% | — | — | — | — |
| MES, 0.40% daily | 16.20% | 17.91% | 16.44% | -39.3% | 0.75 | -20.2% | -35.4% | -38.9% | -16.5% | -22.3% | -35.6% | -22.3% | +0.22 pp | +0.35 pp | +0.6 pp | 0.940 |
| MES, 1.00% daily | 15.90% | 17.58% | 16.14% | -39.4% | 0.74 | -20.3% | -35.5% | -38.9% | -16.5% | -22.3% | -35.6% | -22.3% | -0.04 pp | +0.07 pp | +0.5 pp | 0.401 |
| MES, 0.40% monthly | 16.38% | 18.12% | 16.63% | -39.0% | 0.76 | -20.3% | -34.7% | -38.9% | -16.6% | -22.3% | -35.2% | -22.3% | +0.38 pp | +0.53 pp | +0.8 pp | 0.995 |
| MES, 1.00% monthly | 16.09% | 17.79% | 16.33% | -39.1% | 0.75 | -20.4% | -34.8% | -38.9% | -16.7% | -22.3% | -35.2% | -22.4% | +0.13 pp | +0.25 pp | +0.8 pp | 0.785 |

1987-12-31 to 2026-11-27, 467 months, 1.44 switches a year. CAGR after tax with the final liquidation; the gap is the average yearly gain over UPRO.

## Why the tax timing decides

![The CAGR gap under three tax conventions](assets/fig03-tax.png)

| ruler: vehicle | before tax | tax deferred (013-018) | after tax, liquidated | drop |
|---|---|---|---|---|
| S|REAL_F:FUT3-040-d | +0.83 pp | -0.68 pp | -0.50 pp | -1.33 pp |
| P|REAL_F:FUT3-040-d | +0.17 pp | +0.02 pp | +0.07 pp | -0.10 pp |
| S|MAIN:FUT3-040-d | +1.11 pp | +0.04 pp | +0.16 pp | -0.95 pp |
| P|MAIN:FUT3-040-d | +0.22 pp | +0.10 pp | +0.14 pp | -0.08 pp |
| S|LONG:FUT3-040-d | +1.77 pp | +0.42 pp | +0.50 pp | -1.26 pp |
| P|LONG:FUT3-040-d | +0.35 pp | +0.19 pp | +0.22 pp | -0.13 pp |
| S|REAL_O:LEAPS-d70-3x@REAL | -1.96 pp | -2.92 pp | -2.91 pp | -0.95 pp |
| P|REAL_O:LEAPS-d70-3x@REAL | -0.40 pp | -0.41 pp | -0.41 pp | -0.01 pp |
| S|REAL_O:LEAPS-d70-3x@BS | +16.15 pp | +13.99 pp | +14.00 pp | -2.15 pp |
| S|MAIN:LEAPS-d70-3x@BS | +11.59 pp | +9.85 pp | +9.92 pp | -1.67 pp |
| P|MAIN:LEAPS-d70-3x@BS | +2.12 pp | +1.83 pp | +1.85 pp | -0.27 pp |

The CAGR gap to UPRO of each vehicle under three tax conventions.

On the slice alone in UPRO's real life the future earns +0.83 pp a year more than UPRO before tax. With the tax deferred to the final sale (the convention of studies return-stacking/004 to trend-sleeve/002) it is -0.68 pp, and with the future marked to market every year and the final liquidation it is -0.50 pp: the future pays the tax on every year's gain while UPRO pays only when the rule sells, so a 15% tax taken early costs the compounding it would have earned. The legacy found the same drop (+0.89 before, -0.37 after, a fall of 1.26 points; here a fall of 1.33 points). In the portfolio the slice is a fifth of the account and the drop is 0.10 points. **Both conventions are approximations**: Law 14,754 taxes the exchange gain in BRL, which the database cannot model, and whether the daily settlement of a futures contract held in an account abroad is taxed year by year is a reading to confirm with an accountant (H3 passes as registered; the reading is the legacy's).

## LEAPS on the real chain

![The slice alone with LEAPS on the real chain](assets/fig04-growth-leaps.png)

REAL_O, P and S:

| vehicle | CAGR | before tax | tax deferred | max drawdown | Sharpe | worst year | 2000-02 | 2008 | 2011-08 | 2018-Q4 | Covid | 2022 | gap to UPRO | gap before tax | drawdown gap | P(ends ahead) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| UPRO | 15.74% | 17.58% | 16.38% | -33.9% | 0.81 | -17.9% | — | — | -17.2% | -22.4% | -33.9% | -21.9% | — | — | — | — |
| LEAPS d0.70 3x (real chain) | 15.26% | 17.11% | 15.90% | -33.4% | 0.79 | -18.8% | — | — | -16.9% | -23.0% | -33.4% | -21.9% | -0.41 pp | -0.40 pp | +0.4 pp | 0.143 |
| LEAPS d0.60 3x (real chain) | 15.17% | 17.02% | 15.79% | -33.6% | 0.78 | -19.4% | — | — | -17.2% | -23.0% | -33.6% | -22.5% | -0.49 pp | -0.48 pp | +0.3 pp | 0.098 |
| LEAPS d0.80 max (real chain) | 14.91% | 16.72% | 15.54% | -33.5% | 0.79 | -17.8% | — | — | -15.9% | -22.4% | -33.5% | -21.1% | -0.72 pp | -0.73 pp | +0.4 pp | 0.047 |
| LEAPS d0.80 2x (real chain) | 14.19% | 15.89% | 14.83% | -31.7% | 0.79 | -15.2% | — | — | -15.5% | -20.7% | -31.7% | -20.0% | -1.34 pp | -1.44 pp | +2.1 pp | 0.023 |
| LEAPS d0.70 3x (Black-Scholes) | 18.68% | 20.97% | 19.31% | -24.8% | 1.05 | -12.8% | — | — | -15.4% | -18.5% | -24.8% | -18.2% | +2.54 pp | +2.88 pp | +9.1 pp | 0.997 |
| LEAPS d0.60 3x (Black-Scholes) | 19.13% | 21.49% | 19.75% | -23.3% | 1.10 | -11.4% | — | — | -14.1% | -17.1% | -22.5% | -17.5% | +2.93 pp | +3.32 pp | +10.6 pp | 0.994 |
| LEAPS d0.80 max (Black-Scholes) | 17.77% | 19.94% | 18.42% | -26.9% | 0.98 | -14.3% | — | — | -15.7% | -20.0% | -26.9% | -18.9% | +1.75 pp | +2.00 pp | +6.9 pp | 0.984 |
| LEAPS d0.80 2x (Black-Scholes) | 16.10% | 18.06% | 16.75% | -27.2% | 0.94 | -12.4% | — | — | -14.7% | -18.7% | -27.2% | -18.5% | +0.32 pp | +0.41 pp | +6.6 pp | 0.620 |

2010-01-04 to 2023-12-29, 168 months, 1.64 switches a year. CAGR after tax with the final liquidation; the gap is the average yearly gain over UPRO.

| vehicle | CAGR | before tax | tax deferred | max drawdown | Sharpe | worst year | 2000-02 | 2008 | 2011-08 | 2018-Q4 | Covid | 2022 | gap to UPRO | gap before tax | drawdown gap | P(ends ahead) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| UPRO | 19.22% | 22.18% | 19.52% | -58.5% | 0.66 | -49.2% | — | — | -29.9% | -36.1% | -44.5% | -51.1% | — | — | — | — |
| LEAPS d0.70 3x (real chain) | 15.74% | 19.78% | 16.02% | -59.8% | 0.57 | -53.1% | — | — | -28.5% | -38.6% | -40.4% | -51.1% | -2.91 pp | -1.96 pp | -1.4 pp | 0.048 |
| LEAPS d0.60 3x (real chain) | 14.91% | 18.95% | 15.15% | -61.9% | 0.55 | -54.9% | — | — | -29.9% | -38.2% | -38.7% | -53.1% | -3.61 pp | -2.64 pp | -3.4 pp | 0.016 |
| LEAPS d0.80 max (real chain) | 14.43% | 18.17% | 14.71% | -55.9% | 0.56 | -49.9% | — | — | -23.7% | -36.0% | -39.8% | -48.2% | -4.01 pp | -3.28 pp | +2.6 pp | 0.023 |
| LEAPS d0.80 2x (real chain) | 12.27% | 15.35% | 12.51% | -45.9% | 0.57 | -41.2% | — | — | -21.6% | -27.3% | -28.2% | -39.6% | -5.82 pp | -5.59 pp | +12.6 pp | 0.038 |
| LEAPS d0.70 3x (Black-Scholes) | 35.93% | 41.94% | 36.26% | -35.3% | 1.36 | -31.4% | — | — | -21.0% | -19.4% | -4.3% | -28.8% | +14.00 pp | +16.15 pp | +23.2 pp | 0.998 |
| LEAPS d0.60 3x (Black-Scholes) | 37.98% | 44.22% | 38.29% | -32.9% | 1.41 | -25.4% | — | — | -14.8% | -12.7% | -5.8% | -22.3% | +15.72 pp | +18.01 pp | +25.5 pp | 0.994 |
| LEAPS d0.80 max (Black-Scholes) | 30.97% | 36.42% | 31.33% | -40.7% | 1.19 | -37.5% | — | — | -22.5% | -26.6% | -6.4% | -35.3% | +9.85 pp | +11.63 pp | +17.8 pp | 0.986 |
| LEAPS d0.80 2x (Black-Scholes) | 22.74% | 26.80% | 22.99% | -33.2% | 1.17 | -30.0% | — | — | -17.6% | -19.2% | -6.4% | -28.0% | +2.95 pp | +3.77 pp | +25.3 pp | 0.707 |

2010-01-04 to 2023-12-29, 168 months, 1.64 switches a year. CAGR after tax with the final liquidation; the gap is the average yearly gain over UPRO.

The primary (d0.70, 3x) is -0.41 pp a year against UPRO in the portfolio (P 0.143; the legacy: -0.61) and -2.91 pp on the slice alone (-1.96 pp before tax; the legacy: -3.6 and -2.6); its drawdown gap is +0.4 pp in the portfolio and -1.4 pp on the slice alone (positive: shallower). The rule asks for at least -0.30 points and -2 points of drawdown: the return clause fails (H6 passes as registered: the gap is below -0.30; H7 passes: negative after and before tax). The d0.80 2x variant, with the shallowest drawdown, is the worst on return (-1.34 pp in P). The mean delta leverage on the days on is 2.96 and the premium cap cut 6 of 26 sizings, so the premium cap bound a quarter of the sizings: a 3x call position is close to a position that spends its whole slice in premium.

| ruler | configuration | delta leverage on the days on | sizings cut by the cap | entries | mean cost of an entry | buys / sells / adjusts | days on | state mismatch days | calls held while off |
|---|---|---|---|---:|---|---|---:|---:|---:|
| S|REAL_O | LEAPS-d70-3x@REAL | 2.96 | 6 of 26 | 12 | 0.42% | 19 / 18 / 7 | 2901 | 0 | 0 |
| S|REAL_O | LEAPS-d70-3x@BS | 3.05 | 6 of 28 | 12 | 0.29% | 19 / 18 / 9 | 2901 | 0 | 0 |
| S|REAL_O | LEAPS-d60-3x@REAL | 3.07 | 1 of 21 | 12 | 0.55% | 19 / 18 / 2 | 2901 | 0 | 0 |
| S|REAL_O | LEAPS-d60-3x@BS | 3.10 | 1 of 35 | 12 | 0.29% | 19 / 18 / 16 | 2901 | 0 | 0 |
| S|REAL_O | LEAPS-d80-max@REAL | 2.68 | 51 of 57 | 12 | 0.35% | 19 / 18 / 38 | 2901 | 0 | 0 |
| S|REAL_O | LEAPS-d80-max@BS | 2.86 | 18 of 36 | 12 | 0.25% | 19 / 18 / 17 | 2901 | 0 | 0 |
| S|REAL_O | LEAPS-d80-2x@REAL | 2.00 | 0 of 19 | 12 | 0.26% | 19 / 18 / 0 | 2901 | 0 | 0 |
| S|REAL_O | LEAPS-d80-2x@BS | 2.06 | 0 of 19 | 12 | 0.18% | 19 / 18 / 0 | 2901 | 0 | 0 |
| S|MAIN | LEAPS-d70-3x@BS | 3.05 | 7 of 45 | 21 | 0.30% | 32 / 32 / 13 | 5055 | 0 | 0 |
| S|MAIN | LEAPS-d60-3x@BS | 3.12 | 1 of 58 | 21 | 0.30% | 32 / 32 / 26 | 5055 | 0 | 0 |
| S|MAIN | LEAPS-d80-max@BS | 2.84 | 39 of 65 | 21 | 0.26% | 32 / 32 / 33 | 5055 | 0 | 0 |
| S|MAIN | LEAPS-d80-2x@BS | 2.06 | 0 of 32 | 21 | 0.18% | 32 / 32 / 0 | 5055 | 0 | 0 |

## Real chain against Black-Scholes

![The same LEAPS priced two ways](assets/fig05-real-vs-bs.png)

| configuration | daily-return correlation (all / days on) | fund CAGR, real chain | fund CAGR, Black-Scholes | pricing error, median (BS - mid) / mid | median absolute | contracts |
|---|---|---|---|---|---|---:|
| LEAPS-d70-3x | 0.517 / 0.541 | 18.7% | 40.7% | -16.9% | 20.3% | 19 |
| LEAPS-d60-3x | 0.219 / 0.244 | 17.9% | 43.0% | -16.4% | 20.8% | 19 |
| LEAPS-d80-max | 0.731 / 0.755 | 17.1% | 35.2% | -14.4% | 15.2% | 19 |
| LEAPS-d80-2x | 0.763 / 0.781 | 14.3% | 25.7% | -14.4% | 15.2% | 19 |

On the same 2010-2023 window and the same rule, the primary is -2.91 pp against UPRO on the real chain and +14.00 pp on Black-Scholes with the VIX (H8 passes: the synthetic is the optimistic one). The daily returns of the two funds correlate at only 0.52; the pricer underprices the contracts the real chain bought by a median of 16.9%, because one flat 30-day VIX is a poor volatility for a two-year call (the real chain carries the skew and the term structure). The clearest visible effect is in the crashes: the flat-VIX call, which is repriced at a VIX that jumps for every maturity, loses far less than the real contract in the Covid column of the slice-alone table (-4.3% against -40.4%), so the Black-Scholes fund keeps its gain. The cause was not isolated; it is a reading of the table, not a test. On 2000-2026 the synthetic primary is +9.92 pp on the slice alone and +1.85 pp in the portfolio (the legacy's own synthetic chain: +6.0 and +1.1): it is a statement about the pricer, not about the vehicle.

## Practical: capital and contracts

| portfolio | slice | MES contracts (exact) | whole | leverage | within 3x +-5% |
|---|---|---|---:|---|---|
| US$100,000 | US$20,000 | 1.70 | 2 | 3.53x | no |
| US$250,000 | US$50,000 | 4.25 | 4 | 2.83x | no |
| US$500,000 | US$100,000 | 8.49 | 8 | 2.83x | no |
| US$1,000,000 | US$200,000 | 16.98 | 17 | 3.00x | yes |
| US$2,000,000 | US$400,000 | 33.96 | 34 | 3.00x | yes |

MES notional US$35,331 (5 x the S&P 500 close of 2026-12-11, 7,066.17); smallest portfolio from which every larger one is within the band: US$1,000,000.

| portfolio | slice | calls (exact) | whole | delta leverage | premium / slice |
|---|---|---|---:|---|---|
| US$100,000 | US$20,000 | 1.18 | 1 | 2.55x | 71% |
| US$250,000 | US$50,000 | 2.94 | 3 | 3.06x | 85% |
| US$500,000 | US$100,000 | 5.88 | 6 | 3.06x | 85% |
| US$1,000,000 | US$200,000 | 11.77 | 12 | 3.06x | 85% |
| US$2,000,000 | US$400,000 | 23.54 | 24 | 3.06x | 85% |

A call with delta 0.70 on 2026-11-27: strike 677, expiry 2028-11-26, premium US$141.22 a share (19.4% of the SPY price 728.32). Black-Scholes with the VIX of the last session (the real chain ends in 2023).

H5 fails on the store of 2026-12-11, after passing on the first run (S&P 500 close of 2026-11-20): with whole MES contracts the slice is within 3x +-5% only from a US$1,000,000 portfolio (3.53x, 2.83x, 2.83x, 3.00x and 3.00x on the grid), against the registered US$500,000. The threshold is a rounding effect of the index level: at 6,910 a US$500,000 portfolio took 9 contracts (3.11x), at 7,066 it takes 8 (2.83x), so the capital a whole-contract slice needs moves with the S&P 500 and is safe only from about US$1,000,000. A 3x LEAPS slice is 6 calls for a US$500,000 portfolio at Black-Scholes prices on 2026-11-27, with 85% of the slice in premium.

## The gates

| family | primary | pbo | dsr | walk_forward | bootstrap | cost_stress | required passed | monitoring 12m / 3m | all 7 | DSR p at n = 24 |
|---|---|---|---|---|---|---|---|---|---|---|
| MES | FUT3-040-d | pass | fail | pass | pass | pass | 4 of 5 | pass / pass | 6 of 7 | 0.696 |
| LEAPS | LEAPS-d70-3x (real chain) | fail | fail | fail | fail | fail | 0 of 5 | fail / fail | 0 of 7 | 0.996 |

![The seven gates](assets/fig06-gates.png)

The future passes 4 of the 5 required gates on the curve of its daily difference over UPRO in P (REAL_F): the PBO, the walk-forward (all 8 windows positive, a small steady gain), the bootstrap interval and the cost stress; only the deflated Sharpe fails (p 1.000 at the family's n, 0.696 at n = 24). A difference that is positive in every window and statistically small is what a cheaper carry looks like; it is not an edge of the rule, and the bar of H9 (at most 3) fails for it. The LEAPS pass 0 of 5 (a difference that is negative).

## Robustness

| ruler | scenario | vehicle | CAGR | gap to UPRO |
|---|---|---|---|---|
| S|REAL_F | base | UPRO | 22.26% | — |
| S|REAL_F | base | MES, 0.40% daily | 21.64% | -0.50 pp |
| S|REAL_F | base | MES, 1.00% daily | 19.96% | -1.88 pp |
| S|REAL_F | cost_2x | UPRO | 22.07% | — |
| S|REAL_F | cost_2x | MES, 0.40% daily | 21.35% | -0.59 pp |
| S|REAL_F | cost_2x | MES, 1.00% daily | 19.67% | -1.97 pp |
| S|REAL_F | cost_3x | UPRO | 21.89% | — |
| S|REAL_F | cost_3x | MES, 0.40% daily | 21.06% | -0.68 pp |
| S|REAL_F | cost_3x | MES, 1.00% daily | 19.38% | -2.05 pp |
| S|REAL_F | one_session_later | UPRO | 16.75% | — |
| S|REAL_F | one_session_later | MES, 0.40% daily | 16.37% | -0.32 pp |
| S|REAL_F | one_session_later | MES, 1.00% daily | 14.74% | -1.71 pp |

| ruler | scenario | vehicle | CAGR | gap to UPRO |
|---|---|---|---|---|
| P|REAL_F | base | UPRO | 18.43% | — |
| P|REAL_F | base | MES, 0.40% daily | 18.52% | +0.07 pp |
| P|REAL_F | base | MES, 1.00% daily | 18.19% | -0.20 pp |
| P|REAL_F | cost_2x | UPRO | 18.38% | — |
| P|REAL_F | cost_2x | MES, 0.40% daily | 18.45% | +0.06 pp |
| P|REAL_F | cost_2x | MES, 1.00% daily | 18.12% | -0.22 pp |
| P|REAL_F | cost_3x | UPRO | 18.32% | — |
| P|REAL_F | cost_3x | MES, 0.40% daily | 18.37% | +0.04 pp |
| P|REAL_F | cost_3x | MES, 1.00% daily | 18.04% | -0.24 pp |
| P|REAL_F | one_session_later | UPRO | 17.48% | — |
| P|REAL_F | one_session_later | MES, 0.40% daily | 17.59% | +0.09 pp |
| P|REAL_F | one_session_later | MES, 1.00% daily | 17.26% | -0.18 pp |

| ruler | scenario | vehicle | CAGR | gap to UPRO |
|---|---|---|---|---|
| S|REAL_O | base | UPRO | 19.22% | — |
| S|REAL_O | base | LEAPS d0.70 3x (real chain) | 15.74% | -2.91 pp |
| S|REAL_O | base | LEAPS d0.70 3x (Black-Scholes) | 35.93% | +14.00 pp |
| S|REAL_O | cost_2x | UPRO | 19.03% | — |
| S|REAL_O | cost_2x | LEAPS d0.70 3x (real chain) | 14.44% | -3.85 pp |
| S|REAL_O | cost_2x | LEAPS d0.70 3x (Black-Scholes) | 34.82% | +13.25 pp |
| S|REAL_O | cost_3x | UPRO | 18.84% | — |
| S|REAL_O | cost_3x | LEAPS d0.70 3x (real chain) | 13.14% | -4.79 pp |
| S|REAL_O | cost_3x | LEAPS d0.70 3x (Black-Scholes) | 33.84% | +12.60 pp |
| S|REAL_O | one_session_later | UPRO | 12.57% | — |
| S|REAL_O | one_session_later | LEAPS d0.70 3x (real chain) | 9.96% | -2.31 pp |
| S|REAL_O | one_session_later | LEAPS d0.70 3x (Black-Scholes) | 35.11% | +20.00 pp |

| ruler | scenario | vehicle | CAGR | gap to UPRO |
|---|---|---|---|---|
| P|REAL_O | base | UPRO | 15.74% | — |
| P|REAL_O | base | LEAPS d0.70 3x (real chain) | 15.26% | -0.41 pp |
| P|REAL_O | base | LEAPS d0.70 3x (Black-Scholes) | 18.68% | +2.54 pp |
| P|REAL_O | cost_2x | UPRO | 15.68% | — |
| P|REAL_O | cost_2x | LEAPS d0.70 3x (real chain) | 15.00% | -0.58 pp |
| P|REAL_O | cost_2x | LEAPS d0.70 3x (Black-Scholes) | 18.46% | +2.40 pp |
| P|REAL_O | cost_3x | UPRO | 15.63% | — |
| P|REAL_O | cost_3x | LEAPS d0.70 3x (real chain) | 14.74% | -0.76 pp |
| P|REAL_O | cost_3x | LEAPS d0.70 3x (Black-Scholes) | 18.27% | +2.29 pp |
| P|REAL_O | one_session_later | UPRO | 14.58% | — |
| P|REAL_O | one_session_later | LEAPS d0.70 3x (real chain) | 14.19% | -0.34 pp |
| P|REAL_O | one_session_later | LEAPS d0.70 3x (Black-Scholes) | 18.52% | +3.44 pp |

| ruler | window | vehicle | CAGR | gap to UPRO |
|---|---|---|---|---|
| S|MAIN | 2000-2009 | UPRO | 8.26% | — |
| S|MAIN | 2000-2009 | MES, 0.40% daily | 9.70% | +1.33 pp |
| S|MAIN | 2000-2009 | MES, 1.00% daily | 8.63% | +0.35 pp |
| S|MAIN | 2000-2009 | LEAPS d0.70 3x (Black-Scholes) | 14.65% | +5.90 pp |
| S|MAIN | 2010-2019 | UPRO | 21.00% | — |
| S|MAIN | 2010-2019 | MES, 0.40% daily | 21.16% | +0.13 pp |
| S|MAIN | 2010-2019 | MES, 1.00% daily | 19.42% | -1.30 pp |
| S|MAIN | 2010-2019 | LEAPS d0.70 3x (Black-Scholes) | 33.56% | +10.37 pp |
| S|MAIN | 2020-2026 | UPRO | 15.15% | — |
| S|MAIN | 2020-2026 | MES, 0.40% daily | 15.17% | +0.02 pp |
| S|MAIN | 2020-2026 | MES, 1.00% daily | 13.65% | -1.30 pp |
| S|MAIN | 2020-2026 | LEAPS d0.70 3x (Black-Scholes) | 34.82% | +17.04 pp |

| ruler | entry | vehicle | CAGR | gap to UPRO |
|---|---|---|---|---|
| S|MAIN | 2003-01-02 | UPRO | 18.28% | — |
| S|MAIN | 2003-01-02 | MES, 0.40% daily | 18.33% | +0.04 pp |
| S|MAIN | 2003-01-02 | MES, 1.00% daily | 16.77% | -1.27 pp |
| S|MAIN | 2003-01-02 | LEAPS d0.70 3x (Black-Scholes) | 31.29% | +10.99 pp |
| S|MAIN | 2010-01-04 | UPRO | 19.01% | — |
| S|MAIN | 2010-01-04 | MES, 0.40% daily | 18.50% | -0.43 pp |
| S|MAIN | 2010-01-04 | MES, 1.00% daily | 16.86% | -1.80 pp |
| S|MAIN | 2010-01-04 | LEAPS d0.70 3x (Black-Scholes) | 34.69% | +13.16 pp |
| S|MAIN | 2015-01-02 | UPRO | 14.06% | — |
| S|MAIN | 2015-01-02 | MES, 0.40% daily | 13.72% | -0.29 pp |
| S|MAIN | 2015-01-02 | MES, 1.00% daily | 12.16% | -1.66 pp |
| S|MAIN | 2015-01-02 | LEAPS d0.70 3x (Black-Scholes) | 33.07% | +16.65 pp |

| ruler | window | vehicle | CAGR | gap to UPRO |
|---|---|---|---|---|
| P|MAIN | 2000-2009 | UPRO | 7.57% | — |
| P|MAIN | 2000-2009 | MES, 0.40% daily | 7.85% | +0.25 pp |
| P|MAIN | 2000-2009 | MES, 1.00% daily | 7.64% | +0.06 pp |
| P|MAIN | 2000-2009 | LEAPS d0.70 3x (Black-Scholes) | 8.81% | +1.14 pp |
| P|MAIN | 2010-2019 | UPRO | 15.51% | — |
| P|MAIN | 2010-2019 | MES, 0.40% daily | 15.68% | +0.15 pp |
| P|MAIN | 2010-2019 | MES, 1.00% daily | 15.35% | -0.13 pp |
| P|MAIN | 2010-2019 | LEAPS d0.70 3x (Black-Scholes) | 17.58% | +1.79 pp |
| P|MAIN | 2020-2026 | UPRO | 17.84% | — |
| P|MAIN | 2020-2026 | MES, 0.40% daily | 18.14% | +0.25 pp |
| P|MAIN | 2020-2026 | MES, 1.00% daily | 17.82% | -0.02 pp |
| P|MAIN | 2020-2026 | LEAPS d0.70 3x (Black-Scholes) | 21.69% | +3.25 pp |

| ruler | entry | vehicle | CAGR | gap to UPRO |
|---|---|---|---|---|
| P|MAIN | 2003-01-02 | UPRO | 16.04% | — |
| P|MAIN | 2003-01-02 | MES, 0.40% daily | 16.19% | +0.13 pp |
| P|MAIN | 2003-01-02 | MES, 1.00% daily | 15.88% | -0.13 pp |
| P|MAIN | 2003-01-02 | LEAPS d0.70 3x (Black-Scholes) | 18.40% | +2.04 pp |
| P|MAIN | 2010-01-04 | UPRO | 16.73% | — |
| P|MAIN | 2010-01-04 | MES, 0.40% daily | 16.83% | +0.09 pp |
| P|MAIN | 2010-01-04 | MES, 1.00% daily | 16.51% | -0.19 pp |
| P|MAIN | 2010-01-04 | LEAPS d0.70 3x (Black-Scholes) | 19.53% | +2.40 pp |
| P|MAIN | 2015-01-02 | UPRO | 15.61% | — |
| P|MAIN | 2015-01-02 | MES, 0.40% daily | 15.74% | +0.11 pp |
| P|MAIN | 2015-01-02 | MES, 1.00% daily | 15.42% | -0.17 pp |
| P|MAIN | 2015-01-02 | LEAPS d0.70 3x (Black-Scholes) | 19.11% | +3.02 pp |

Costs of 2x and 3x, one session later, sub-windows and entry dates are in the table (every cell of the table is in `results/summary.json`). The future's gap in P on UPRO's real life is +0.06 and +0.04 points under 2x and 3x costs and +0.09 one session later, and on the slice alone -0.59, -0.68 and -0.32; the real-chain LEAPS are -3.85 and -4.79 points on the slice alone under 2x and 3x costs and -0.58 and -0.76 in the portfolio, and Black-Scholes stays positive (+13.25 and +12.60 on the slice alone, +2.40 and +2.29 in the portfolio).

## Wealth against SPY

![Wealth relative to SPY](assets/fig07-relative.png)

With UPRO, the final portfolio ends 3.45x SPY's wealth after tax over 2000-2026 (4.71% a year of excess CAGR, above SPY on 96% of the days; the median 10-year window is 1.54x). The vehicle does not change that picture: the future is within +0.14 pp of UPRO in the same portfolio.

## Hypotheses

| H | passes | measured |
|---|---|---|
| H1 | yes | p {REAL_F 0.617, MAIN 0.781} |
| H2 | yes | upro_median 0.026, mes_median 0.015 |
| H3 | yes | gross 0.008, after_tax -0.005, deferred -0.007, drop 0.013 |
| H4 | yes | delta -0.002 |
| H5 | no | min_size_within 1000000.000, leverage {100000 3.533, 250000 2.826, 500000 2.826, 1000000 3.003, 2000000 3.003} |
| H6 | yes | delta -0.004, delta_mdd 0.004 |
| H7 | yes | after_tax -0.029, gross -0.020 |
| H8 | yes | real -0.029, bs 0.140, bs_2000_2026 0.099 |
| H9 | no | required_passed {FUT3-040-d 4, LEAPS-d70-3x 0} |

H9 is the one that failed: the registered bar said that each primary passes at most 3 of the 5 required gates, and the future passes 4 (every gate but the deflated Sharpe) because its difference over UPRO is small and steady. The other eight came out as registered.

## Decision

| rule | measured | passes |
|---|---|---|
| futures: P(CAGR above UPRO) of FUT3-040-d in P, REAL_F, at least 0.95 | 0.617 | fail |
| futures: the same on MAIN | 0.781 | fail |
| futures: CAGR gap of the stress spread (FUT3-100-d) above zero, P, REAL_F | -0.20 pp | fail |
| LEAPS: CAGR gap of LEAPS-d70-3x at least -0.30 pp a year, P, REAL_O, real chain | -0.41 pp | fail |
| LEAPS: drawdown gap at least -2 pp | +0.4 pp | pass |

Futures recommended: no. LEAPS as a route with no leveraged-ETF permission: no. Vehicle: UPRO.

**UPRO stays.** The future is not recommended: it is a tie in the portfolio (P 0.617 and 0.781, against a bar of 0.95) and it loses with a 1.00% spread, which the practical part (a US$1,000,000 portfolio, a futures permission, the tax reading) would not rescue even if the first part had passed. LEAPS are not recommended as a route with no leveraged-ETF permission: the return clause fails by 0.11 points a year in the portfolio, on a 2010-2023 sample, with a premium cap that bound a quarter of the sizings.

## What changed vs the legacy

There is no post; the comparison is with the legacy studies `tat-futures-vehicle` and `tat-leaps-vehicle` (ended 2026-11-20). 282 cells were compared with the tolerances registered before the run: **213 within, 69 outside**. Every cell, with the legacy value, the rebuilt one and the tolerance, is in `results/parity.csv`; the cells outside are grouped by cause.

| group of cells | cells | outside | largest gap | note |
|---|---|---|---|---|
| futures: the slice alone, every configuration, 3 windows | 66 | 1 | 0.0022 | one cell of 66 (a CAGR gap of the legacy's real-window row) |
| futures: the portfolio, every configuration, 3 windows | 66 | 12 | 0.3120 | the p cells (P of a higher CAGR) are 0.12 to 0.31 higher here (primary on UPRO's real life 0.617 against the legacy's 0.363) while the CAGR gaps sit within tolerance but for the stressed spread on that window; the legacy's own spread was measured from the E-mini basis and this one is fixed, so a probable cause, not tested, is a different carry; P is a steep function of a small gap |
| futures: tax decomposition of the legacy's FUT3-med-d (gross, old and new tax) | 12 | 2 | 0.0025 | the legacy's primary used the E-mini spread measured from the basis, which is not rebuilt (no index future in the store); this study's own primary is FUT3-040-d, so the cells compare a different fund |
| futures: cost of carry (UPRO real, UPROSIM 2000-2008) | 3 | 1 | 0.0060 | the real-fund median and mean are within tolerance; the 2000-2008 simulated cost is 3.51% here against 2.91%, a probable cause, not tested, is that the index here is SPYSIM with the SPY expense ratio given back and the legacy's was a total-return index |
| futures: capital grid | 10 | 0 | 0.0000 |  |
| futures: gates passed by the primary | 1 | 1 | 3.0000 | this study's primary is FUT3-040-d (6 of 7 gates) and the gates are those of `oq_tools.validation`, on the difference curve over UPRO, against the legacy's seven on the fund |
| LEAPS, real chain: the slice alone | 26 | 11 | 0.0278 | the legacy's chain is its OptionsDX file and this one is the store's kaggle chain, cut by the same rules; a probable cause, not tested, is the different quotes and contract cut; the tax is in USD with the final liquidation |
| LEAPS, real chain: the portfolio | 26 | 3 | 0.0036 | same cause; the primary's after-tax gap is -0.41 points here against -0.61 |
| LEAPS, synthetic chain: the slice alone | 26 | 22 | 0.4076 | flat-VIX Black-Scholes stands in for the legacy's certified pricer (term structure, skew); it prices the calls cheaper than the real chain, so every synthetic number is higher (primary +10.4 points on the slice alone against +6.0); declared before the run |
| LEAPS, synthetic chain: the portfolio | 26 | 14 | 0.4552 | same cause (primary +1.95 points against +1.08) |
| LEAPS: gates passed by the primary | 1 | 1 | 2.0000 | the difference curve over UPRO passes none of the five required gates here, the legacy's primary passed 2 of 7 |
| LEAPS: integrity (share of sizings cut by the premium cap) | 4 | 1 | 0.1355 | 6 of 26 sizings (23%) cut here, 9.5% in the legacy |
| LEAPS: practical grid | 15 | 0 | 0.0000 |  |

What differs by design: the E-mini spread measured from the basis (not rebuilt: no index future in the store; fixed at 0.40% and 1.00%); the legacy's certified pricer for the LEAPS chain (VIX term structure, skew, SKEW) against flat-VIX Black-Scholes; the store's kaggle chain of SPY against the legacy's OptionsDX file (the same period; measuring the overlap is not possible); the tax in USD with the mark-to-market and the final liquidation against the legacy's BRL with the PTAX; the end 2026-11-27 against 2026-11-20 (the parity cells are cut at the legacy's end); the five required and two monitoring gates of `oq_tools.validation` against the legacy's seven; the family `leveraged-sleeve-signal` against `medio-rotacao` and `alto-opcoes`. The legacy's measured-spread configurations (FUT3-med-d and FUT3-med-m) enter the trial ledger as two not-rebuilt lines. What did not change: UPRO stays, the future does not meet the rule, LEAPS fail non-inferiority, the tax timing takes back the carry saved, the capital threshold is US$500,000.

| study | key | value | source |
|---|---|---|---|
| d015 | final_cagr | 0.1356 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.cagr |
| d015 | final_mdd | -0.4047 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.max_drawdown |
| d015 | spy_cagr | 0.0811 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.cagr |
| d015 | spy_mdd | -0.5514 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.max_drawdown |

| identity | this study | cited | abs diff |
|---|---|---|---|
| S_UPRO_is_017 (S|MAIN): cagr | 0.150000 | 0.150000 | 0.00e+00 |
| FINAL_UPRO_is_015 (P|MAIN): cagr | 0.135557 | 0.135557 | 0.00e+00 |
| FINAL_UPRO_is_015 (P|MAIN): mdd | -0.404712 | -0.404712 | 0.00e+00 |
| fut3_replica | max abs diff 0.00e+00 | 0 | 0.00e+00 |
| mtm_identity | max abs diff 0.00e+00 | 0 | 0.00e+00 |
| mes_weights_equal_upro | max abs diff 0.00e+00 | 0 | 0.00e+00 |
| state of LEAPS-d70-3x@REAL | 0 days apart, 0 held while off | 0 and 0 | — |
| state of LEAPS-d70-3x@BS | 0 days apart, 0 held while off | 0 and 0 | — |
| state of LEAPS-d60-3x@REAL | 0 days apart, 0 held while off | 0 and 0 | — |
| state of LEAPS-d60-3x@BS | 0 days apart, 0 held while off | 0 and 0 | — |
| state of LEAPS-d80-max@REAL | 0 days apart, 0 held while off | 0 and 0 | — |
| state of LEAPS-d80-max@BS | 0 days apart, 0 held while off | 0 and 0 | — |
| state of LEAPS-d80-2x@REAL | 0 days apart, 0 held while off | 0 and 0 | — |
| state of LEAPS-d80-2x@BS | 0 days apart, 0 held while off | 0 and 0 | — |
| entry cost moved to the next session: product of the returns | worst relative error 9.44e-15 | 0 | 9.44e-15 |

## Conclusion / what I'd run

- **Keep UPRO as the slice's vehicle.** The future's carry saving (the gap between the two median carry costs, 1.17 points a year, at a 0.40% spread) is +0.17 pp in the portfolio before tax and +0.07 pp after, and it turns negative with a 1.00% spread; LEAPS lose on the real chain.
- **If UPRO is not available** (a broker that refuses the leveraged-ETF permission), the future is the closer substitute, not LEAPS: in the portfolio it is a tie with UPRO if its spread stays near 0.40%, at the price of a US$500,000 portfolio and a tax treatment to confirm. LEAPS cost -0.41 pp a year in the portfolio and -2.91 pp on the slice alone.
- **Not shown**: the real E-mini basis (no future in the store), the real LEAPS chain before 2010 and after 2023, the Brazilian tax on the exchange gain, and the broker's margin treatment of the future.

**Fund due diligence (Rule 6).** UPRO and IEF are the funds this study keeps; they were read on 2026-12-09 for study trend-sleeve/001, within a month, and are cited here. The MES and the SPY options are exchange contracts, so each gets a note, read on 2026-12-09.

| Instrument | Role | Cost | Size | Source | Risks and notes |
|---|---|---|---|---|---|
| UPRO | the "on" vehicle that stays | 0.88% net expense ratio (waiver through 2027-09-30) | US$4.63B (the ProShares page, no as-of date shown; NAV of 2026-12-08); another listing US$5.45B on 2026-09-18 | [ProShares UPRO page](https://www.proshares.com/our-etfs/leveraged-and-inverse/upro), read 2026-12-09 (study trend-sleeve/001) | 3x the daily S&P 500 return: other holding periods differ materially; the study deducts 0.91% a year before launch; the swap financing is not published; it needs the leveraged-ETF permission |
| IEF | the "off" asset | 0.15% | US$44.97B on 2026-12-08 | [iShares IEF page](https://www.ishares.com/us/products/239456/ishares-7-10-year-treasury-bond-etf), read 2026-12-09 (study trend-sleeve/001); study trend-sleeve/002's due diligence of the same day | duration 6.92 years on 2026-12-07; no notice of an index, manager or fee change |
| Micro E-mini S&P 500 (MES) | the alternative vehicle, modelled | $5 times the index, tick 0.25 point ($1.25); the funding cost is in the futures price | notional 5 x the index (US$34,552 at 6,910.39, the database's last S&P 500 close of 2026-11-20); initial margin reported between about US$2,300 and US$2,900 for one contract in 2026 sources, set by the exchange and changing | [CME: Micro E-mini FAQ](https://www.cmegroup.com/education/frequently-asked-questions-micro-e-mini-equity-index-futures), [TradeZero specification page](https://tradezero.com/en-us/support/questions/what-are-the-contract-specifications-for-the-micro-e-mini-s-and-p-500-mes-tradezero-america), read 2026-12-09 | an exchange contract with no manager and no closure risk; the margin figures conflict across sources and are not authoritative; the broker's futures permission requirements were not found, and the tax reading of the daily settlement is to be confirmed |
| SPY options (LEAPS) | the alternative vehicle, tested on the real chain | commission modelled at US$ 0.65 a contract | each standard contract is 100 shares; SPY options are American-style, monthly expiries on the third Friday | [OCC: equity options specifications](https://www.theocc.com/clearing/clearing-services/specifications-equity-options.jsp), [OCC: ETF options](https://prd-web.theocc.com/clearance-and-settlement/clearing/etf-options), [Interactive Brokers: option permission levels](https://www.interactivebrokers.com/support/faq/content/levels-option-trading-permissions-1421263358), read 2026-12-09 | buying calls needs Level 2 (margin accounts can request levels 1 to 4; cash accounts must pay in full), separate from a leveraged-ETF permission; the model prices a European call, while SPY options are American (early exercise of a deep in-the-money call is rarely optimal while the stock pays little) |

## Caveats

- **The MES is a model.** The store has no index future: the fund is 3x SPYSIM plus 0.0945% a year, with a fixed funding spread (0.40% and 1.00% a year, not measured), a 0.15% collateral drag and a 1 bp roll cost. The result depends on the spread: UPRO's carry is between the two, near 0.79% (derived from the medians, not measured).
- **The Black-Scholes LEAPS are descriptive.** Flat VIX for every strike and maturity (no term structure, no skew), r the 3-month bill, q the trailing dividend yield, a European formula on American options; it underprices the real chain's calls by a median 16.9% (n = 19 contracts) and its fund returns are not those of the real one (correlation 0.52). The 2000-2026 synthetic numbers are the shape of the vehicle in 2000-02 and 2008, not its size.
- **The real chain covers 2010 to 2023 only**, with 3,522 sessions on the ruler and 3,500 with a chain in the store (a contract with no quote on a session is marked at its last mid; those days were not counted), and the decisions rest on 12 entries; the contracts are fractional (no whole-contract rounding in the backtest), the simulator's initial equity is US$100,000 and the commission does not scale with the account, the fills and the strike choice use the quotes of the trading close, and the legacy's chain (OptionsDX) and this one (kaggle) are not compared line by line.
- **The LEAPS cost is counted twice, on purpose.** The fund already pays the spread and the commission on every option trade, and the engine charges 5 bps a side when the slice switches asset; the overlap is about 0.16 points a year on the slice alone and 0.03 in the portfolio (an estimate, not a result), which does not turn the verdict of H6 (the gap to the bar is 0.11 points).
- **Losses are not carried forward.** A year's realised loss is not offset against later gains (`carry_loss` is off, as in studies return-stacking/004 to trend-sleeve/002); with the derivatives marked to market every year this matters more than for UPRO and favours UPRO slightly.
- **The tax is a model**: 15% of each year's realised gain in USD, the derivatives marked to market at the year's last close, the final liquidation counted; Law 14,754 taxes the gain in BRL and the treatment of futures and options inside it is a reading to confirm with an accountant.
- **In-sample.** Every number from 2000 to 2026 was seen before the rule was chosen; UPRO, SPY and IEF are simulated before 2009, 1993 and 2002; the family's n is 1,068,455 and the deflated Sharpe is a floor.
- **The parity** has 69 cells outside the tolerance of 282; the groups are above. The legacy-end cut (2026-11-20) applies to the futures and the synthetic chain only; the real chain ends in 2023.
- **Broker practicalities** (margin, futures and options permissions, the CLP permission that motivated the legacy's LEAPS question) were read in public pages and not tested.

## Reproduce

```
uv run python studies/trend-sleeve/003-sleeve-vehicle/src/run.py    # about half a minute, writes results/ and assets/
uv run pytest studies/trend-sleeve/003-sleeve-vehicle/tests
```

The run reads the market store (`oq_data.store`, the option chain through `store.sql` with filters) and the registered `meta.yaml`; it loads the code of studies return-stacking/004, portfolio/000, trend-sleeve/001 and trend-sleeve/002 from their files (never edited), reads the numbers it cites from their `summary.json`, and writes nothing to the database. For a big read, wrap it as in `.claude/rules/data.md` (`systemd-run ... -p MemoryMax=10G`).

## References

- Hoffstein, Faber and Braun, *Return Stacking*.
- Carver, *Advanced Futures Trading Strategies* and *Leveraged Trading*: the notional and the carry of a future.
- Natenberg, *Option Volatility and Pricing*; Sinclair, *Volatility Trading*: the call as a forward plus a put, the premium paid over realised volatility.
- Bailey and Lopez de Prado, the probability of backtest overfitting and the deflated Sharpe ratio; Politis and Romano, the stationary bootstrap.
- CME Group, Micro E-mini FAQ; Options Clearing Corporation, equity and ETF option specifications; Interactive Brokers, option permission levels.
- Studies return-stacking/004, portfolio/000, trend-sleeve/001 and trend-sleeve/002 of this repository; the legacy studies `etf/tat-futures-vehicle` and `options/tat-leaps-vehicle`.
