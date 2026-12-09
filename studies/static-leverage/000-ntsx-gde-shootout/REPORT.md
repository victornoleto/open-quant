---
title: "NTSX+GDE against SPY, NTSX, GDE and SSO/ZROZ/GLD, and the managed-futures edit"
slug: static-leverage/000-ntsx-gde-shootout
date: 2026-12-08
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1swopeg/is_there_anything_actually_better_than_ntsxgde/
  id: 1swopeg
  date: 2026-04-27
series: static-leverage
asset_class: [us-etf, letf]
topics: [static-allocation, return-stacking, managed-futures]
related: [foundation/002-relative-equity-vs-benchmark]
---

# NTSX+GDE against SPY, NTSX, GDE and SSO/ZROZ/GLD, and the managed-futures edit

**TL;DR**

- The post's five static portfolios, rebuilt with fund series and an explicit NTSX proxy over 1986-01-02 to 2026-11-27,
  keep the post's ranking: the NTSX 66% / GDE 34% blend has the highest Sharpe in excess of T-bills (0.60, against 0.51
  for SPY) and the best 5th percentile of the rolling 10-year CAGR (5.4%, with GDE next at 5.3%; both are above the post's 5% line).
- Two of the four pre-registered bars fail. The Sharpe gain over SPY is +0.09 with p = 0.055 (0.0503 by bootstrap), just
  short of 0.05 either way (H1).
  The telltale against SPY is the real miss: the blend ends ahead of SPY in 66% of 10-year windows, not the 75% the
  bar asked for (H4), although it is 99% over 20 years.
- The KMLM edit (NTSX 40 / GDE 35 / KMLM 25) passes its bar from 1987-12-31: Sharpe +0.11 and a maximum drawdown of
  -28.8% against -44.9%. That is an in-sample pass: the author picked the edit on this same sample among six sleeve
  candidates, the Sharpe gain is +0.09, under the bar, with daily rebalancing, and the sleeve rests on a KMLM
  simulated before 2020. It costs 0.5 points of CAGR over the whole window and 2.2 points since 2010.
- The post's tables reproduce through the parity engine once the post's own caveat, "daily reweighting", is used: 19 of
  20 headline cells and 17 of 18 in the edit window are within the registered tolerance. The pre-registered yearly
  parity matches 17 of 20 and matches the reference site's own output in the author's reply (13.31% for the blend).
  Only SSO/ZROZ/GLD stays 0.4 points of CAGR short (12.6% against 13.0%).
- No study here promotes a product to a portfolio. The funds the conclusion keeps (NTSX, GDE, KMLM) have a due
  diligence dated 2026-12-07 below.

## Why

Post #65 asked whether anything beats a 66% NTSX / 34% GDE blend, which the author already held. It ran five
portfolios from 1986 on a backtesting site's synthetic series, ranked them on Sharpe, on the rolling-window CAGR
distribution and on six stress periods, and then added a managed-futures sleeve in an edit. The replies named the
weak points: gold had just had a very strong year, Sharpe hides time under water, KMLM's simulation before 2007 is a
trend model on a narrow universe, and the 40 years cross three rate regimes.

This study rebuilds the numbers from the market store, reads them through the relative lens of study foundation/002, and
registers the four claims that matter (the Sharpe ranking, the rolling floor, the KMLM edit and the telltale against
SPY) with bars written before the first run.

## Data & method

- **Data**: total-return series from the market store, read through `oq_tools.core.backtest.load_prices`: SPYSIM,
  IEFSIM, GLDSIM, GDESIM, ZROZSIM, SSOSIM, KMLMSIM and CASHX, plus the real NTSX (from 2018-08-02), GDE (2022-03-17),
  KMLM (2020-12-02), SSO (2006-06-21), ZROZ (2009-11-04) and GLD (2004-11-18).
- **Two versions of each portfolio.**
  - *Parity*: the post's allocation by component (NTSX = 90 SPY + 60 IEF - 50 cash, GDE = 90 S&P + 90 gold), no cost,
    yearly rebalancing (SSO/ZROZ/GLD monthly with the post's 0.89% drag), through `oq_tools.core.backtest.run`, the
    engine that mirrors the reference site. Window 1986-01-02 to 2026-04-24, the last session before the post. The
    registered setting is yearly rebalancing; a second parity run with daily rebalancing, the post's own caveat
    ("daily reweighting instead of true monthly/yearly rebal"), was added after the first independent validation.
  - *Rebuilt* (the base of the study): portfolios of funds, as an investor holds them. Each fund is its real series
    from launch, spliced by returns onto the series that stands for it before: NTSX onto the proxy below, GDE onto
    GDESIM, KMLM onto KMLMSIM, SSO onto SSOSIM, ZROZ onto ZROZSIM, GLD onto GLDSIM less 0.40% a year (GLDSIM is the gold
    price and does not carry the fund's expense ratio; the overlap check below confirms it). SPY is the simulated total
    return, the same series as the benchmark. Simulated with `oq_tools.core.sim.simulate`, orders at the close of the
    rebalance day, 5 bps a side, last session of each year (each month for SSO/ZROZ/GLD).
- **NTSX proxy** (the market store has no NTSXSIM): the daily return of the 90/60 stack,
  `0.9 r(SPYSIM) + 0.6 r(IEFSIM) - 0.5 r(CASHX) - 0.20% / 252`, that is 90% equity, 60% intermediate Treasuries
  financed at the 3-month T-bill, less the fund's 0.20% expense ratio.
- **Weights**: SPY 100; NTSX 100; NTSX+GDE 66 / 34; GDE 100; SSO / ZROZ / GLD 50 / 25 / 25; the edit NTSX 40 / GDE 35 /
  KMLM 25 from 1987-12-31, the day KMLMSIM starts.
- **Statistics**: two Sharpe ratios. The program's is in excess of CASHX; the post's has a zero risk-free rate and an
  arithmetic mean (SPY: 0.68 against 0.51). Rolling CAGR uses windows of 10 and 20 years of 252 sessions, entering on
  every session. Stress periods are the post's: a period that starts on January 1 is measured from the previous close,
  the others from the close of their first day. The telltale is study foundation/002's (`oq_tools.core.relative`), with a
  one-year warmup.
- **Pre-registration** (`meta.yaml`, committed before the first run; family `static-leverage-blends`, n = 6: the five
  portfolios and the edit). The author chose the edit among several sleeve candidates (see Caveats); only 40/35/25 is read here.

Overlap of each fund with the series that stands for it, on the days both exist:

| Pair | From | Sessions | Correlation | CAGR fund | CAGR stand-in | Tracking error |
|---|---|---:|---:|---:|---:|---:|
| NTSX vs its proxy | 2018-08-03 | 2091 | 0.9449 | 11.65% | 11.81% | 5.97% |
| GDE vs GDESIM | 2022-03-18 | 1179 | 0.9936 | 20.59% | 20.52% | 3.07% |
| KMLM vs KMLMSIM | 2020-12-03 | 1503 | 0.9420 | 6.73% | 6.77% | 4.97% |
| SSO vs SSOSIM | 2006-06-22 | 5141 | 0.9997 | 14.90% | 14.92% | 0.89% |
| ZROZ vs ZROZSIM | 2009-11-05 | 4291 | 0.9998 | 1.74% | 1.75% | 0.51% |
| GLD vs GLDSIM | 2004-11-19 | 5540 | 1.0000 | 9.60% | 10.04% | 0.00% |
| GLD vs GLDSIM less 0.40% | 2004-11-19 | 5540 | 1.0000 | 9.60% | 9.60% | 0.00% |
| SPY vs SPYSIM | 1993-02-01 | 8515 | 1.0000 | 10.61% | 10.72% | 0.00% |

GLDSIM runs 0.44 points a year above GLD and the gap closes exactly once 0.40% a year is taken out. The NTSX proxy
follows the fund with a correlation of 0.94 and a 6.0% tracking error, and runs 0.16 points a year ahead of it.

## Results: the five portfolios

| Portfolio | CAGR | Vol | Sharpe (excess of CASHX) | Sharpe (rf 0) | Max DD | End × start |
|---|---:|---:|---:|---:|---:|---:|
| SPY | 11.4% | 18.4% | 0.51 | 0.68 | -55.1% | 82 |
| NTSX | 12.2% | 16.7% | 0.58 | 0.77 | -45.1% | 110 |
| NTSX+GDE | 12.8% | 17.4% | 0.60 | 0.78 | -44.9% | 138 |
| GDE | 13.3% | 22.4% | 0.53 | 0.67 | -52.7% | 164 |
| SSO/ZROZ/GLD | 12.4% | 18.7% | 0.55 | 0.72 | -51.2% | 120 |

NTSX+GDE has the highest Sharpe in excess of CASHX (0.60 against 0.58 for NTSX, 0.55, 0.53 and 0.51 for SPY). GDE
has the highest CAGR and the highest volatility. The paired Sharpe difference of the blend over SPY is +0.09, with a
95% bootstrap interval of -0.02 to +0.19, a one-sided Jobson-Korkie-Memmel p of 0.055, and 94.97% of
bootstrap resamples above zero (a one-sided bootstrap p of 0.0503).

![Growth of 1, 1986-2026](assets/fig01-equity.png)

![Drawdown from the previous peak](assets/fig02-drawdowns.png)

### Rolling windows

| Portfolio | Window (y) | Mean | Min | 5th pct | P(< 5%) | Windows |
|---|---:|---:|---:|---:|---:|---:|
| SPY | 10 | 10.5% | -4.1% | -0.5% | 14.2% | 7786 |
| SPY | 20 | 8.9% | 4.4% | 6.1% | 0.2% | 5266 |
| NTSX | 10 | 11.7% | -1.1% | 2.7% | 8.3% | 7786 |
| NTSX | 20 | 10.5% | 7.0% | 8.3% | 0.0% | 5266 |
| NTSX+GDE | 10 | 12.0% | 0.9% | 5.4% | 3.3% | 7786 |
| NTSX+GDE | 20 | 11.4% | 8.3% | 9.3% | 0.0% | 5266 |
| GDE | 10 | 12.2% | 3.2% | 5.3% | 3.1% | 7786 |
| GDE | 20 | 12.5% | 6.0% | 8.0% | 0.0% | 5266 |
| SSO/ZROZ/GLD | 10 | 11.8% | -1.7% | 2.8% | 7.3% | 7786 |
| SSO/ZROZ/GLD | 20 | 10.8% | 7.7% | 8.6% | 0.0% | 5266 |

NTSX+GDE has the highest 5th percentile of the 10-year CAGR (5.4%, GDE next at 5.3%, both above 5%), but GDE has a slightly lower share of windows under 5% (3.1% against 3.3%) and a much higher worst window
(3.2% against 0.9%). At 20 years the blend has the best 5th percentile (9.3%) and the best worst case (8.3%).

![Rolling 10-year CAGR by entry date](assets/fig03-rolling-10y-cagr.png)

### Stress periods

| Period | SPY | NTSX | NTSX+GDE | GDE | SSO/ZROZ/GLD | NTSX+GDE+KMLM |
|---|---:|---:|---:|---:|---:|---:|
| 1987 crash | -33% | -30% | -28% | -26% | -32% | — |
| dot-com | -47% | -34% | -36% | -41% | -44% | -24% |
| GFC | -55% | -45% | -44% | -41% | -51% | -22% |
| COVID | -34% | -28% | -30% | -33% | -30% | -20% |
| calendar 2008 | -37% | -26% | -28% | -31% | -31% | -11% |
| calendar 2022 | -18% | -26% | -24% | -20% | -30% | -10% |

The blend wins none of the stress rows among the five: NTSX is best in the dot-com, COVID and 2008 rows, GDE in the
GFC and 1987, and SPY in 2022. The blend is better than SPY in every row but 2022 (-24% against -18%), where the bond
leg hurt. SSO/ZROZ/GLD is the worst of the five in 2022 (-30%) and the second worst in the GFC (-51%, after SPY's
-55%).

### Sub-periods and the entry date

| Portfolio | Window | CAGR | Sharpe (excess) | Max DD |
|---|---|---:|---:|---:|
| SPY | Full window | 11.4% | 0.51 | -55.1% |
| SPY | To 2024-12-31 | 11.3% | 0.51 | -55.1% |
| SPY | Since 2010-01-01 | 13.8% | 0.76 | -33.7% |
| SPY | From the 2000-03-24 peak | 8.0% | 0.40 | -55.1% |
| NTSX | Full window | 12.2% | 0.58 | -45.1% |
| NTSX | To 2024-12-31 | 12.2% | 0.59 | -45.1% |
| NTSX | Since 2010-01-01 | 13.3% | 0.79 | -31.3% |
| NTSX | From the 2000-03-24 peak | 8.9% | 0.48 | -45.1% |
| NTSX+GDE | Full window | 12.8% | 0.60 | -44.9% |
| NTSX+GDE | To 2024-12-31 | 12.6% | 0.59 | -44.9% |
| NTSX+GDE | Since 2010-01-01 | 15.1% | 0.84 | -30.8% |
| NTSX+GDE | From the 2000-03-24 peak | 11.1% | 0.57 | -44.9% |
| GDE | Full window | 13.3% | 0.53 | -52.7% |
| GDE | To 2024-12-31 | 12.7% | 0.52 | -52.7% |
| GDE | Since 2010-01-01 | 18.0% | 0.77 | -34.6% |
| GDE | From the 2000-03-24 peak | 14.8% | 0.61 | -52.7% |
| SSO/ZROZ/GLD | Full window | 12.4% | 0.55 | -51.2% |
| SSO/ZROZ/GLD | To 2024-12-31 | 12.4% | 0.55 | -51.2% |
| SSO/ZROZ/GLD | Since 2010-01-01 | 14.8% | 0.81 | -36.8% |
| SSO/ZROZ/GLD | From the 2000-03-24 peak | 9.8% | 0.50 | -51.2% |
| NTSX+GDE+KMLM | Full window | 12.0% | 0.71 | -28.8% |
| NTSX+GDE+KMLM | To 2024-12-31 | 11.8% | 0.71 | -28.8% |
| NTSX+GDE+KMLM | Since 2010-01-01 | 12.9% | 0.90 | -19.9% |
| NTSX+GDE+KMLM | From the 2000-03-24 peak | 10.8% | 0.68 | -28.8% |

The conclusions do not depend on the 2025 gold run: the blend's Sharpe is 0.59 to the end of 2024. Entering at the
2000-03-24 peak the blend returns 11.1% a year against 8.0% for SPY.

## Results: the KMLM edit

From 1987-12-31, the six portfolios (rebuilt, same cost):

| Portfolio | CAGR | Vol | Sharpe (excess) | Sharpe (rf 0) | Max DD |
|---|---:|---:|---:|---:|---:|
| SPY | 11.3% | 18.0% | 0.52 | 0.69 | -55.1% |
| NTSX | 12.1% | 16.3% | 0.60 | 0.78 | -45.1% |
| NTSX+GDE | 12.5% | 17.1% | 0.60 | 0.78 | -44.9% |
| GDE | 12.6% | 22.2% | 0.51 | 0.64 | -52.7% |
| SSO/ZROZ/GLD | 12.1% | 18.2% | 0.55 | 0.72 | -51.2% |
| NTSX+GDE+KMLM | 12.0% | 13.0% | 0.71 | 0.94 | -28.8% |

| Variant | Blend Sharpe | Edit Sharpe | Sharpe gain | Blend Max DD | Edit Max DD | Drawdown gain |
|---|---:|---:|---:|---:|---:|---:|
| base | 0.60 | 0.71 | +0.11 | -44.9% | -28.8% | +16.1% |
| no_cost | 0.60 | 0.71 | +0.11 | -44.9% | -28.8% | +16.2% |
| cost_2x | 0.60 | 0.71 | +0.11 | -44.9% | -28.8% | +16.1% |
| cost_3x | 0.60 | 0.71 | +0.11 | -44.9% | -28.8% | +16.1% |
| d_plus_1 | 0.60 | 0.71 | +0.11 | -44.9% | -28.8% | +16.1% |
| daily_rebalance | 0.60 | 0.69 | +0.09 | -44.5% | -31.8% | +12.7% |

The edit lifts the Sharpe from 0.60 to 0.71 and cuts the maximum drawdown from -44.9% to -28.8%, with volatility down
from 17.1% to 13.0%. It gives up 0.5 points of CAGR over the window (12.5% to 12.0%) and 2.2 points since 2010
(15.1% to 12.9%, table above). The Sharpe gain is +0.11 in the base case and +0.09 with daily rebalancing, just under
the registered +0.10; the drawdown gain stays at 12.7 points or more in every variant.

![The KMLM edit: growth of 1](assets/fig06-kmlm-edit.png)

![The KMLM edit: drawdown](assets/fig07-kmlm-edit-drawdown.png)

## Results: the relative lens against SPY

| Portfolio | Days above SPY | Min ratio | Min on | End ratio | Excess / yr | Peak-entry days above | Peak-entry end ratio |
|---|---:|---:|---|---:|---:|---:|---:|
| NTSX | 98.8% | 0.95 | 1987-10-14 | 1.33 | 0.7% | 99.9% | 1.25 |
| NTSX+GDE | 63.9% | 0.77 | 2000-05-18 | 1.67 | 1.3% | 98.6% | 2.13 |
| GDE | 48.1% | 0.35 | 2001-02-20 | 1.99 | 1.7% | 93.0% | 5.06 |
| SSO/ZROZ/GLD | 83.9% | 0.89 | 2001-05-15 | 1.45 | 0.9% | 93.2% | 1.56 |
| NTSX+GDE+KMLM | 50.6% | 0.63 | 2000-04-04 | 1.25 | 0.6% | 99.8% | 1.97 |

| Portfolio | Horizon (y) | Windows | Independent | P(ratio > 1) | Median ratio | p10 ratio | Excess / yr (median) |
|---|---:|---:|---:|---:|---:|---:|---:|
| NTSX | 1 | 9802 | 39.9 | 55.2% | 1.01 | 0.95 | 0.6% |
| NTSX | 3 | 9298 | 13.3 | 60.2% | 1.02 | 0.93 | 0.7% |
| NTSX | 5 | 8794 | 8.0 | 66.0% | 1.06 | 0.90 | 1.1% |
| NTSX | 10 | 7534 | 4.0 | 82.8% | 1.14 | 0.88 | 1.3% |
| NTSX | 15 | 6274 | 2.7 | 87.4% | 1.28 | 0.94 | 1.6% |
| NTSX | 20 | 5014 | 2.0 | 100.0% | 1.42 | 1.07 | 1.8% |
| NTSX | 30 | 2494 | 1.3 | 100.0% | 1.49 | 1.19 | 1.3% |
| NTSX+GDE | 1 | 9802 | 39.9 | 53.3% | 1.00 | 0.94 | 0.5% |
| NTSX+GDE | 3 | 9298 | 13.3 | 55.2% | 1.02 | 0.88 | 0.6% |
| NTSX+GDE | 5 | 8794 | 8.0 | 60.6% | 1.03 | 0.87 | 0.5% |
| NTSX+GDE | 10 | 7534 | 4.0 | 66.4% | 1.12 | 0.83 | 1.2% |
| NTSX+GDE | 15 | 6274 | 2.7 | 87.7% | 1.44 | 0.98 | 2.5% |
| NTSX+GDE | 20 | 5014 | 2.0 | 98.6% | 1.63 | 1.29 | 2.5% |
| NTSX+GDE | 30 | 2494 | 1.3 | 100.0% | 1.60 | 1.39 | 1.6% |
| GDE | 1 | 9802 | 39.9 | 51.1% | 1.00 | 0.85 | 0.5% |
| GDE | 3 | 9298 | 13.3 | 53.1% | 1.03 | 0.68 | 1.0% |
| GDE | 5 | 8794 | 8.0 | 54.9% | 1.14 | 0.58 | 2.6% |
| GDE | 10 | 7534 | 4.0 | 62.0% | 1.21 | 0.44 | 1.9% |
| GDE | 15 | 6274 | 2.7 | 77.5% | 1.80 | 0.54 | 4.0% |
| GDE | 20 | 5014 | 2.0 | 88.7% | 2.15 | 0.86 | 3.9% |
| GDE | 30 | 2494 | 1.3 | 80.7% | 1.79 | 0.94 | 2.0% |
| SSO/ZROZ/GLD | 1 | 9802 | 39.9 | 55.2% | 1.01 | 0.93 | 0.9% |
| SSO/ZROZ/GLD | 3 | 9298 | 13.3 | 58.4% | 1.04 | 0.90 | 1.3% |
| SSO/ZROZ/GLD | 5 | 8794 | 8.0 | 59.1% | 1.05 | 0.89 | 0.9% |
| SSO/ZROZ/GLD | 10 | 7534 | 4.0 | 63.8% | 1.10 | 0.91 | 1.0% |
| SSO/ZROZ/GLD | 15 | 6274 | 2.7 | 88.7% | 1.24 | 0.99 | 1.5% |
| SSO/ZROZ/GLD | 20 | 5014 | 2.0 | 98.1% | 1.44 | 1.17 | 1.9% |
| SSO/ZROZ/GLD | 30 | 2494 | 1.3 | 100.0% | 1.47 | 1.35 | 1.3% |
| NTSX+GDE+KMLM | 1 | 9297 | 37.9 | 52.8% | 1.01 | 0.91 | 0.6% |
| NTSX+GDE+KMLM | 3 | 8793 | 12.6 | 54.9% | 1.02 | 0.83 | 0.5% |
| NTSX+GDE+KMLM | 5 | 8289 | 7.6 | 47.9% | 0.99 | 0.81 | -0.2% |
| NTSX+GDE+KMLM | 10 | 7029 | 3.8 | 57.2% | 1.04 | 0.77 | 0.4% |
| NTSX+GDE+KMLM | 15 | 5769 | 2.5 | 82.7% | 1.34 | 0.87 | 2.0% |
| NTSX+GDE+KMLM | 20 | 4509 | 1.9 | 100.0% | 1.58 | 1.36 | 2.3% |
| NTSX+GDE+KMLM | 30 | 1989 | 1.3 | 100.0% | 1.41 | 1.31 | 1.1% |

From 1986 the blend is above SPY on 64% of days and touches 0.77 of SPY on 2000-05-18; entering at the 2000 peak it
is above SPY on 99% of days. Against SPY the ordering is not the ordering of Sharpe: NTSX alone ends ahead in 83% of
10-year windows and 100% of 20-year windows, the blend in 66% and 99%, GDE in 62% and 89%. The ratio chart below shows where the blend trails SPY. Over 20 years there are two
independent windows, so the 99% is a handful of observations, not certainty.

![Equity relative to SPY](assets/fig04-relative-to-spy.png)

![P(ends ahead of SPY) by holding period](assets/fig05-telltale.png)

## Verdicts on the pre-registered bars

| Hypothesis | Measured | Result |
|---|---|---|
| H1 top excess Sharpe and beats SPY | blend 0.60, best: NTSX+GDE 0.60; diff vs SPY +0.09, p = 0.055 (Jobson-Korkie-Memmel), 0.0503 (bootstrap) | fail |
| H2 top 10y 5th percentile, at least 5.0% | blend 5.4%, best: NTSX+GDE 5.4% | pass |
| H3 KMLM edit: Sharpe +0.10, drawdown 8 points shallower | Sharpe +0.11, drawdown +16.1% | pass |
| H4 telltale vs SPY at 10 and 20 years: P >= 0.75, excess >= 1.0% | 10y P 66%, excess 1.2%; 20y P 99%, excess 2.5% | fail |

H1 fails narrowly on its second clause: the ranking holds, the paired test does not reach 5%. The registered text says
"p < 0.05" without naming the test; the code reads the one-sided Jobson-Korkie-Memmel p (0.055), and the bootstrap
reading (0.0503) fails too. H4 fails clearly at 10 years. H2 and H3 pass; H3 is an in-sample pass (see Caveats). The
bars were not changed after the run.

## Robustness

| Portfolio | Variant | CAGR | Sharpe (excess) | Max DD | 10y 5th pct | P(>1) 10y | P(>1) 20y | Excess 10y |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| SPY | base | 11.4% | 0.51 | -55.1% | -0.5% | — | — | — |
| SPY | no_cost | 11.4% | 0.51 | -55.1% | -0.5% | — | — | — |
| SPY | cost_2x | 11.4% | 0.51 | -55.1% | -0.5% | — | — | — |
| SPY | cost_3x | 11.4% | 0.51 | -55.1% | -0.5% | — | — | — |
| SPY | d_plus_1 | 11.4% | 0.51 | -55.1% | -0.5% | — | — | — |
| SPY | daily_rebalance | 11.4% | 0.51 | -55.1% | -0.5% | — | — | — |
| NTSX | base | 12.2% | 0.58 | -45.1% | 2.7% | 82.8% | 100.0% | 1.3% |
| NTSX | no_cost | 12.2% | 0.58 | -45.1% | 2.7% | 82.8% | 100.0% | 1.3% |
| NTSX | cost_2x | 12.2% | 0.58 | -45.1% | 2.7% | 82.8% | 100.0% | 1.3% |
| NTSX | cost_3x | 12.2% | 0.58 | -45.1% | 2.7% | 82.8% | 100.0% | 1.3% |
| NTSX | d_plus_1 | 12.2% | 0.58 | -45.1% | 2.7% | 82.8% | 100.0% | 1.3% |
| NTSX | daily_rebalance | 12.2% | 0.58 | -45.1% | 2.7% | 82.8% | 100.0% | 1.3% |
| NTSX+GDE | base | 12.8% | 0.60 | -44.9% | 5.4% | 66.4% | 98.6% | 1.2% |
| NTSX+GDE | no_cost | 12.8% | 0.60 | -44.9% | 5.4% | 66.5% | 98.6% | 1.2% |
| NTSX+GDE | cost_2x | 12.8% | 0.60 | -44.9% | 5.4% | 66.4% | 98.6% | 1.2% |
| NTSX+GDE | cost_3x | 12.8% | 0.60 | -44.9% | 5.4% | 66.4% | 98.5% | 1.2% |
| NTSX+GDE | d_plus_1 | 12.8% | 0.60 | -44.9% | 5.5% | 66.6% | 98.7% | 1.2% |
| NTSX+GDE | daily_rebalance | 12.8% | 0.60 | -44.5% | 5.5% | 66.4% | 98.1% | 1.2% |
| GDE | base | 13.3% | 0.53 | -52.7% | 5.3% | 62.0% | 88.7% | 1.9% |
| GDE | no_cost | 13.3% | 0.53 | -52.7% | 5.3% | 62.0% | 88.7% | 1.9% |
| GDE | cost_2x | 13.3% | 0.53 | -52.7% | 5.3% | 62.0% | 88.7% | 1.9% |
| GDE | cost_3x | 13.3% | 0.53 | -52.7% | 5.3% | 62.0% | 88.7% | 1.9% |
| GDE | d_plus_1 | 13.3% | 0.53 | -52.7% | 5.3% | 62.0% | 88.7% | 1.9% |
| GDE | daily_rebalance | 13.3% | 0.53 | -52.7% | 5.3% | 62.0% | 88.7% | 1.9% |
| SSO/ZROZ/GLD | base | 12.4% | 0.55 | -51.2% | 2.8% | 63.8% | 98.1% | 1.0% |
| SSO/ZROZ/GLD | no_cost | 12.4% | 0.55 | -51.2% | 2.9% | 64.4% | 98.3% | 1.0% |
| SSO/ZROZ/GLD | cost_2x | 12.4% | 0.55 | -51.2% | 2.8% | 63.4% | 98.1% | 1.0% |
| SSO/ZROZ/GLD | cost_3x | 12.4% | 0.55 | -51.3% | 2.8% | 63.1% | 98.0% | 0.9% |
| SSO/ZROZ/GLD | d_plus_1 | 12.7% | 0.57 | -50.0% | 3.1% | 68.5% | 98.1% | 1.1% |
| SSO/ZROZ/GLD | daily_rebalance | 13.0% | 0.57 | -48.8% | 3.9% | 75.6% | 99.9% | 1.5% |
| NTSX+GDE+KMLM | base | 12.0% | 0.71 | -28.8% | 7.5% | 57.2% | 100.0% | 0.4% |
| NTSX+GDE+KMLM | no_cost | 12.0% | 0.71 | -28.8% | 7.5% | 57.2% | 100.0% | 0.4% |
| NTSX+GDE+KMLM | cost_2x | 12.0% | 0.71 | -28.8% | 7.4% | 57.0% | 100.0% | 0.4% |
| NTSX+GDE+KMLM | cost_3x | 12.0% | 0.71 | -28.8% | 7.4% | 57.0% | 100.0% | 0.4% |
| NTSX+GDE+KMLM | d_plus_1 | 12.0% | 0.71 | -28.8% | 7.4% | 56.8% | 100.0% | 0.3% |
| NTSX+GDE+KMLM | daily_rebalance | 11.9% | 0.69 | -31.8% | 7.4% | 56.0% | 100.0% | 0.3% |

Costs of 2x and 3x move CAGR, Sharpe and drawdown by 0.1 point or less: the portfolios trade at most once a year, and
three of them hold one fund. The largest move is SSO/ZROZ/GLD's 10-year P(> 1), from 63.8% to 63.1% at 3x.
D+1 execution and daily rebalancing move the blend by less than 0.1 point of CAGR. SSO/ZROZ/GLD, the only monthly
portfolio, is the one that moves: daily rebalancing lifts its CAGR from 12.4% to 13.0%.

The seven gates of `oq_tools.validation`, with n = 6 for the family:

| Portfolio | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | Required 5 |
|---|---|---|---|---|---|---|---|---|
| SPY | pass | pass | pass | pass | pass | pass | fail | pass |
| NTSX | pass | pass | pass | pass | pass | pass | fail | pass |
| NTSX+GDE | pass | pass | pass | pass | pass | pass | fail | pass |
| GDE | pass | pass | pass | pass | pass | fail | fail | pass |
| SSO/ZROZ/GLD | pass | pass | pass | pass | pass | fail | fail | pass |
| NTSX+GDE+KMLM | pass | pass | pass | pass | pass | pass | fail | pass |

All six portfolios pass the five required gates, SPY included. The gates ask whether a curve has a positive edge
over zero (PBO 0.05 on the six-curve matrix, DSR p at most 0.0016, 8 of 8 positive walk-forward windows,
lower bound of the 99.9% Sharpe interval between 0.22 and 0.47), not whether it beats SPY, which the verdicts above
and the telltale do. The monitoring gates are read after promotion: the 12-month return is negative for GDE and
SSO/ZROZ/GLD, and the 3-month return is negative for all six.

## What changed vs the original post

Parity run, the post's allocation and the post's window (1986-01-02 to 2026-04-24), against the numbers the post
printed from its links to the reference site (not queried again; see Caveats), and the rebuilt version over the same
window and to the end of the data:

| Portfolio | Metric | Post | Parity (yearly) | Within | Parity (daily) | Within (daily) | Rebuilt to 2026-04-24 | Rebuilt to 2026-11-27 |
|---|---|---|---|---|---|---|---|---|
| SPY | Sharpe (rf 0) | 0.68 | 0.68 | yes | 0.68 | yes | 0.68 | 0.68 |
| SPY | CAGR | 11.5% | 11.5% | yes | 11.5% | yes | 11.5% | 11.4% |
| SPY | Vol | 18.5% | 18.5% | yes | 18.5% | yes | 18.5% | 18.4% |
| SPY | Max DD | -55.0% | -55.1% | yes | -55.1% | yes | -55.1% | -55.1% |
| NTSX | Sharpe (rf 0) | 0.80 | 0.80 | yes | 0.80 | yes | 0.78 | 0.77 |
| NTSX | CAGR | 12.6% | 12.5% | yes | 12.6% | yes | 12.3% | 12.2% |
| NTSX | Vol | 16.6% | 16.3% | yes | 16.6% | yes | 16.8% | 16.7% |
| NTSX | Max DD | -45.0% | -43.2% | yes | -45.0% | yes | -45.1% | -45.1% |
| NTSX+GDE | Sharpe (rf 0) | 0.82 | 0.81 | yes | 0.81 | yes | 0.80 | 0.78 |
| NTSX+GDE | CAGR | 13.4% | 13.3% | yes | 13.4% | yes | 13.2% | 12.8% |
| NTSX+GDE | Vol | 17.3% | 17.1% | yes | 17.3% | yes | 17.4% | 17.4% |
| NTSX+GDE | Max DD | -44.0% | -43.5% | yes | -44.4% | yes | -44.9% | -44.9% |
| GDE | Sharpe (rf 0) | 0.71 | 0.71 | yes | 0.71 | yes | 0.71 | 0.67 |
| GDE | CAGR | 14.2% | 14.1% | yes | 14.1% | yes | 14.1% | 13.3% |
| GDE | Vol | 22.2% | 22.2% | yes | 22.2% | yes | 22.2% | 22.4% |
| GDE | Max DD | -53.0% | -52.7% | yes | -52.7% | yes | -52.7% | -52.7% |
| SSO/ZROZ/GLD | Sharpe (rf 0) | 0.72 | 0.70 | yes | 0.71 | yes | 0.74 | 0.72 |
| SSO/ZROZ/GLD | CAGR | 13.0% | 11.9% | no | 12.6% | no | 12.8% | 12.4% |
| SSO/ZROZ/GLD | Vol | 19.5% | 18.6% | no | 19.3% | yes | 18.6% | 18.7% |
| SSO/ZROZ/GLD | Max DD | -48.0% | -51.7% | no | -49.2% | yes | -51.2% | -51.2% |

| Portfolio | Statistic | Post | Parity (yearly) | Parity (daily) | Rebuilt |
|---|---|---|---|---|---|
| SPY | 10y mean | 10.4% | 10.4% | 10.4% | 10.5% |
| SPY | 10y min | -4.1% | -4.1% | -4.1% | -4.1% |
| SPY | 10y 5th pct | -0.5% | -0.5% | -0.5% | -0.5% |
| SPY | 10y P(< 5%) | 14.5% | 14.5% | 14.5% | 14.2% |
| SPY | 20y mean | 8.8% | 8.8% | 8.8% | 8.9% |
| SPY | 20y min | 4.4% | 4.4% | 4.4% | 4.4% |
| SPY | 20y 5th pct | 6.1% | 6.1% | 6.1% | 6.1% |
| NTSX | 10y mean | 11.9% | 11.9% | 11.9% | 11.7% |
| NTSX | 10y min | -0.9% | -0.4% | -0.9% | -1.1% |
| NTSX | 10y 5th pct | 2.9% | 3.4% | 2.9% | 2.7% |
| NTSX | 10y P(< 5%) | 8.3% | 7.9% | 8.3% | 8.3% |
| NTSX | 20y mean | 10.7% | 10.7% | 10.7% | 10.5% |
| NTSX | 20y min | 7.3% | 7.5% | 7.3% | 7.0% |
| NTSX | 20y 5th pct | 8.5% | 8.7% | 8.5% | 8.3% |
| NTSX+GDE | 10y mean | 12.2% | 12.1% | 12.2% | 12.0% |
| NTSX+GDE | 10y min | 1.2% | 1.4% | 1.2% | 0.9% |
| NTSX+GDE | 10y 5th pct | 5.7% | 5.9% | 5.7% | 5.4% |
| NTSX+GDE | 10y P(< 5%) | 2.9% | 2.7% | 2.9% | 3.3% |
| NTSX+GDE | 20y mean | 11.6% | 11.5% | 11.6% | 11.4% |
| NTSX+GDE | 20y min | 8.5% | 8.5% | 8.5% | 8.3% |
| NTSX+GDE | 20y 5th pct | 9.5% | 9.5% | 9.5% | 9.3% |
| GDE | 10y mean | 12.0% | 12.0% | 12.0% | 12.2% |
| GDE | 10y min | 3.2% | 3.2% | 3.2% | 3.2% |
| GDE | 10y 5th pct | 5.3% | 5.3% | 5.3% | 5.3% |
| GDE | 10y P(< 5%) | 3.2% | 3.2% | 3.2% | 3.1% |
| GDE | 20y mean | 12.4% | 12.4% | 12.4% | 12.5% |
| GDE | 20y min | 6.0% | 6.0% | 6.0% | 6.0% |
| GDE | 20y 5th pct | 7.9% | 7.9% | 7.9% | 8.0% |
| SSO/ZROZ/GLD | 10y mean | 12.1% | 10.9% | 11.7% | 11.8% |
| SSO/ZROZ/GLD | 10y min | -0.9% | -2.4% | -1.3% | -1.7% |
| SSO/ZROZ/GLD | 10y 5th pct | 3.7% | 2.0% | 3.2% | 2.8% |
| SSO/ZROZ/GLD | 10y P(< 5%) | 6.8% | 8.8% | 7.3% | 7.3% |
| SSO/ZROZ/GLD | 20y mean | 11.2% | 9.9% | 10.8% | 10.8% |
| SSO/ZROZ/GLD | 20y min | 8.1% | 6.9% | 7.6% | 7.7% |
| SSO/ZROZ/GLD | 20y 5th pct | 9.0% | 7.8% | 8.6% | 8.6% |

| Period | Portfolio | Post | Parity (yearly) | Parity (daily) | Rebuilt |
|---|---|---|---|---|---|
| dot-com | SPY | -47% | -47% | -47% | -47% |
| dot-com | NTSX | -34% | -31% | -34% | -34% |
| dot-com | NTSX+GDE | -36% | -35% | -36% | -36% |
| dot-com | GDE | -41% | -41% | -41% | -41% |
| dot-com | SSO/ZROZ/GLD | -43% | -45% | -44% | -44% |
| GFC | SPY | -55% | -55% | -55% | -55% |
| GFC | NTSX | -45% | -43% | -45% | -45% |
| GFC | NTSX+GDE | -42% | -42% | -43% | -44% |
| GFC | GDE | -40% | -41% | -41% | -41% |
| GFC | SSO/ZROZ/GLD | -46% | -51% | -48% | -51% |
| COVID | SPY | -33% | -34% | -34% | -34% |
| COVID | NTSX | -28% | -26% | -28% | -28% |
| COVID | NTSX+GDE | -29% | -29% | -30% | -30% |
| COVID | GDE | -32% | -33% | -33% | -33% |
| COVID | SSO/ZROZ/GLD | -30% | -30% | -31% | -30% |
| calendar 2022 | SPY | -18% | -18% | -18% | -18% |
| calendar 2022 | NTSX | -25% | -26% | -25% | -26% |
| calendar 2022 | NTSX+GDE | -23% | -24% | -23% | -24% |
| calendar 2022 | GDE | -20% | -20% | -20% | -20% |
| calendar 2022 | SSO/ZROZ/GLD | -30% | -31% | -30% | -30% |
| calendar 2008 | SPY | -37% | -37% | -37% | -37% |
| calendar 2008 | NTSX | -26% | -23% | -26% | -26% |
| calendar 2008 | NTSX+GDE | -27% | -26% | -27% | -28% |
| calendar 2008 | GDE | -31% | -31% | -31% | -31% |
| calendar 2008 | SSO/ZROZ/GLD | -26% | -31% | -28% | -31% |
| 1987 crash | SPY | -32% | -33% | -33% | -33% |
| 1987 crash | NTSX | -29% | -31% | -30% | -30% |
| 1987 crash | NTSX+GDE | -28% | -29% | -28% | -28% |
| 1987 crash | GDE | -25% | -26% | -26% | -26% |
| 1987 crash | SSO/ZROZ/GLD | -32% | -32% | -33% | -32% |

From 1987-12-31, the window of the edit image in the post:

| Portfolio | Metric | Post (edit image) | Parity (yearly) | Within | Parity (daily) | Within (daily) | Rebuilt to 2026-04-24 | Rebuilt to 2026-11-27 |
|---|---|---|---|---|---|---|---|---|
| SPY | Sharpe (rf 0) | 0.69 | 0.69 | yes | 0.69 | yes | 0.69 | 0.69 |
| SPY | CAGR | 11.5% | 11.5% | yes | 11.5% | yes | 11.5% | 11.3% |
| SPY | Max DD | -55.0% | -55.1% | yes | -55.1% | yes | -55.1% | -55.1% |
| NTSX | Sharpe (rf 0) | 0.82 | 0.83 | yes | 0.82 | yes | 0.79 | 0.78 |
| NTSX | CAGR | 12.6% | 12.5% | yes | 12.6% | yes | 12.3% | 12.1% |
| NTSX | Max DD | -45.0% | -43.2% | yes | -45.0% | yes | -45.1% | -45.1% |
| NTSX+GDE | Sharpe (rf 0) | 0.81 | 0.82 | yes | 0.81 | yes | 0.80 | 0.78 |
| NTSX+GDE | CAGR | 13.2% | 13.1% | yes | 13.1% | yes | 12.9% | 12.5% |
| NTSX+GDE | Max DD | -44.0% | -43.5% | yes | -44.4% | yes | -44.9% | -44.9% |
| GDE | Sharpe (rf 0) | 0.69 | 0.68 | yes | 0.68 | yes | 0.68 | 0.64 |
| GDE | CAGR | 13.6% | 13.5% | yes | 13.5% | yes | 13.5% | 12.6% |
| GDE | Max DD | -53.0% | -52.7% | yes | -52.7% | yes | -52.7% | -52.7% |
| SSO/ZROZ/GLD | Sharpe (rf 0) | 0.73 | 0.70 | no | 0.72 | yes | 0.74 | 0.72 |
| SSO/ZROZ/GLD | CAGR | 12.8% | 11.6% | no | 12.4% | no | 12.5% | 12.1% |
| SSO/ZROZ/GLD | Max DD | -48.0% | -51.7% | no | -49.2% | yes | -51.2% | -51.2% |
| NTSX+GDE+KMLM | Sharpe (rf 0) | 0.96 | 0.98 | yes | 0.96 | yes | 0.97 | 0.94 |
| NTSX+GDE+KMLM | CAGR | 12.5% | 12.5% | yes | 12.4% | yes | 12.4% | 12.0% |
| NTSX+GDE+KMLM | Max DD | -32.0% | -28.0% | no | -31.7% | yes | -28.8% | -28.8% |

And the 1968-04-01 to 2024-12-31 window of the author's reply to "what if you stop at the end of 2024", whose Sharpe
is over T-bills:

| Portfolio | Metric | Post (OP reply) | Parity | Within tolerance |
|---|---|---|---|---|
| SPY | Sharpe (excess) | 0.42 | 0.42 | yes |
| SPY | CAGR | 10.6% | 10.6% | yes |
| SPY | Vol | 17.1% | 17.1% | yes |
| SPY | Max DD | -55.1% | -55.1% | yes |
| NTSX | Sharpe (excess) | 0.47 | 0.47 | yes |
| NTSX | CAGR | 11.3% | 11.3% | yes |
| NTSX | Vol | 15.6% | 15.6% | yes |
| NTSX | Max DD | -45.6% | -45.6% | yes |
| NTSX+GDE | Sharpe (excess) | 0.51 | 0.51 | yes |
| NTSX+GDE | CAGR | 12.4% | 12.4% | yes |
| NTSX+GDE | Vol | 16.6% | 16.6% | yes |
| NTSX+GDE | Max DD | -43.5% | -43.5% | yes |
| GDE | Sharpe (excess) | 0.45 | 0.45 | yes |
| GDE | CAGR | 13.0% | 13.0% | yes |
| GDE | Vol | 23.2% | 23.2% | yes |
| GDE | Max DD | -67.9% | -67.9% | yes |
| SSO/ZROZ/GLD | Sharpe (excess) | 0.40 | 0.39 | yes |
| SSO/ZROZ/GLD | CAGR | 10.7% | 10.5% | yes |
| SSO/ZROZ/GLD | Vol | 18.8% | 18.5% | yes |
| SSO/ZROZ/GLD | Max DD | -50.9% | -51.7% | yes |

The differences, in order of size:

1. **Sharpe convention.** The post's Sharpe has a zero risk-free rate. In excess of T-bills every Sharpe is 0.14 to 0.19
   lower for the five portfolios (SPY 0.68 and 0.51) and 0.23 lower for the edit, and the gap between portfolios
   shrinks. The ranking is nearly unchanged: SPY and GDE swap places (SPY 0.68 and GDE 0.67 with a zero risk-free
   rate, GDE 0.53 and SPY 0.51 in excess).
2. **Rebalancing.** The post's caveats say "Daily reweighting instead of true monthly/yearly rebal". With daily
   rebalancing the parity run reproduces the post's tables: 19 of 20 headline cells and 17 of 18 in the edit window
   are within the registered tolerance (0.3 points of CAGR, 0.03 of Sharpe, 0.5 of volatility, 2 of drawdown), and
   the rolling cells land within 0.5 points of the post's and the stress cells within 2.5 points (SSO/ZROZ/GLD's
   GFC and 2008 rows are the widest). The registered parity setting, yearly, differs mostly in drawdown (the blend's
   -43.5% against -44.0%, the edit's -28.0% against -32.0%) and matches the reference site's own output in the
   author's reply (first table below; the image does not state the setting, the match implies yearly). The same
   yearly request on the 1968-2024 window falls within the tolerance for all 20 cells of that reply (last table
   above); for SSO/ZROZ/GLD the gaps there are 0.27 points of CAGR, 0.3 of volatility and 0.8 of drawdown, so the
   engine is close to the reference site's but not exact for the mix. The post's tables came from the author's own
   daily-rebalanced runs.
3. **SSO/ZROZ/GLD.** The post's largest divergence under the registered setting (CAGR 11.9% against 13.0%, drawdown
   -51.7% against -48.0%) closes with daily rebalancing and the post's 0.89% drag: 12.6% CAGR, 19.3% volatility,
   -49.2% drawdown, 0.71 Sharpe, so only the CAGR stays outside the tolerance (0.4 points below the post's); the
   0.27-point residual in the 1968-2024 window has the same sign, so part of that gap is the engine's. Without
   the drag the CAGR is 13.6%, above the post's number (second table below). The drag also counts the expense ratio of
   SSO twice, because SSOSIM already carries it (SSO against SSOSIM, 14.90% against 14.92%); the rebuilt version has
   no drag and gets 12.4%, and 12.8% over the post's window.
4. **Longer window.** The data runs to 2026-11-27, seven months past the post. The rebuilt blend's CAGR goes from 13.2%
   over the post's window to 12.8%, GDE's from 14.1% to 13.3%. Over the post's own window the rebuilt GDE (14.1%)
   and blend (13.2%) come within 0.2 points of the post's 14.2% and 13.4%.
5. **Fund costs.** The rebuilt NTSX carries a 0.20% expense ratio the parity version lacks, and is the real fund after
   2018: over the post's window its CAGR is 12.3% against 12.6% in the daily parity run. The post said NTSX and GDE
   already carried theirs; GDESIM does, and the 90/60 stack does not.
6. **The edit's drawdown.** The post's edit image reads -32% for NTSX+GDE+KMLM; daily parity gives -31.7%, yearly
   parity -28.0% and the rebuilt version -28.8%. The difference is the rebalancing, not the KMLM series.
7. **The post's own text.** The edit's text mixes windows: "CAGR 12.5% vs 13.2%" is the 1988-2026 figure, while the headline table has 13.4% for
   the blend over 1986-2026. The text's "Sharpe from 0.82" is the 1986 headline figure (the 1988 image gives the blend 0.81). All are
   reproduced above.

The reference site's own output for the blend and SPY, in the author's reply (1986-01-02 to 2026-04-24), against the
yearly parity run:

| Portfolio | Metric | Reference site (OP reply) | Parity (yearly) | Within |
|---|---|---|---|---|
| NTSX+GDE | CAGR | 13.3% | 13.3% | yes |
| NTSX+GDE | Vol | 17.1% | 17.1% | yes |
| NTSX+GDE | Max DD | -43.5% | -43.5% | yes |
| NTSX+GDE | Sharpe (excess) | 0.63 | 0.63 | yes |
| SPY | CAGR | 11.5% | 11.5% | yes |
| SPY | Vol | 18.5% | 18.5% | yes |
| SPY | Max DD | -55.1% | -55.1% | yes |
| SPY | Sharpe (excess) | 0.51 | 0.51 | yes |

The SSO/ZROZ/GLD mix under each rebalancing frequency and drag, against the post's table:

| SSO/ZROZ/GLD, parity engine | CAGR | Vol | Max DD | Sharpe (rf 0) |
|---|---:|---:|---:|---:|
| monthly, drag 0.89 (registered) | 11.9% | 18.6% | -51.7% | 0.70 |
| monthly, no drag | 12.9% | 18.6% | -51.1% | 0.75 |
| yearly, drag 0.89 | 12.4% | 18.3% | -41.6% | 0.73 |
| yearly, no drag | 13.4% | 18.3% | -41.5% | 0.78 |
| daily, drag 0.89 | 12.6% | 19.3% | -49.2% | 0.71 |
| daily, no drag | 13.6% | 19.3% | -48.5% | 0.76 |
| the post's table | 13.0% | 19.5% | -48.0% | 0.72 |

## Conclusion / what I'd run

- **NTSX+GDE 66/34 is a sound core, but the evidence for it over SPY is weaker than the post's tone.** The ranking
  and the 10-year floor hold. The edge over SPY is a Sharpe difference of +0.09 that does not clear 5%, a 10-year
  win rate against SPY of two thirds, and a maximum drawdown of -44.9%, ten points shallower than SPY's -55.1%, and a worse 2022
  than SPY.
- **NTSX alone is the steadier version of the same bet** against SPY: it ends ahead in 83% of 10-year windows and
  100% of 20-year ones, with a Sharpe 0.02 below the blend's; gold adds the floor and the tail, not consistency.
- **The KMLM sleeve is a risk tool, not a return tool.** A 25% sleeve takes the drawdown from -44.9% to -28.8% and the
  Sharpe up by 0.11, for 0.5 points of CAGR. Treat the size as unsettled: the edit was selected in-sample among six candidate sleeves, and KMLM's history
  before 2020 is a simulation of a narrower, trend-only universe.
- Nothing here argues for SSO/ZROZ/GLD over the stacks: it has the weakest 2022 and its Sharpe is behind the blend's.

Fund due diligence (Rule 6), read from each issuer's page on 2026-12-07; none of the pages mentions closure or
liquidation of the fund:

- **NTSX**, WisdomTree U.S. Efficient Core Fund: net expense ratio 0.20% (0.22% including acquired fund fees),
  total assets about $1.29 billion, inception 2018-08-02; large-cap U.S. equities plus U.S. Treasury futures, with
  derivatives that "will give rise to leverage". Source: wisdomtree.com fund page, 2026-12-07.
- **GDE**, WisdomTree Efficient Gold Plus Equity Strategy Fund: net expense ratio 0.20%, total assets about $355
  million, inception 2022-03-17; gold futures and U.S. large-cap equities through futures, with weights of 93% gold
  futures and 88% equities of the fund on 2026-12-04. Its latest distribution, $8.58 per share (ex-date 2026-10-27), shows on the page as an 18% distribution yield and
  is a taxable event in a taxable account.
  Source: wisdomtree.com fund page, 2026-12-07.
- **KMLM**, KraneShares Mount Lucas Managed Futures Index Strategy ETF: expense ratio 0.90%, net assets $470 million,
  inception 2020-12-01; tracks the KFA MLM Index of twenty-two futures (11 commodities, 6 currencies, 5 bond
  markets) through a Cayman subsidiary, non-diversified. Its 3-year return is 0.57% a year and its 5-year 5.66%
  (month-end 2026-11-30). Source: kraneshares.com fund page, 2026-12-07.

## Caveats

- The links to the reference site in the post were not queried again: its API spends credits. The comparison uses the
  numbers the post printed from them, read from the post's tables and images and from the author's replies, and a
  parity engine that reproduces the author's own 1968-2024 numbers.
- The post's chart of the edit shows six sleeve candidates beside its five portfolios (KMLM 50/35/15 and 40/35/25,
  RSSB+GDE+KMLM 50/30/20, RSST 50/35/15 and 40/35/25, NTSX+RSST 50/50); the edit is the best-Sharpe pick of them, and
  the H3 pass is in-sample. `meta.yaml` registered six trials (the five portfolios and the edit) and says "about ten"
  for the author's search, an estimate made before the chart was counted; with the five portfolios the chart holds
  eleven curves. At n = 11 the
  DSR p of the edit is 0.000014, so the gate verdict does not move, but the selection bias is real.
- KMLMSIM before 2020 is a simulation of a trend model, "trend on a narrow universe" in the replies' words; the real
  KMLM's rules (carry, a wider universe) differ. The edit's numbers depend on it for 33 of 39 years.
- 40 years of falling rates and a rising U.S. market: the window crosses three rate regimes and the bond legs had a
  tailwind for most of it. U.S. equities and USD only; no international exposure.
- GDE is simulated before 2022-03-17 (GDESIM) and NTSX before 2018-08-02 (the proxy above, 6.0% tracking error against
  the fund). GLDSIM is the gold price and the study takes its 0.40% expense ratio out.
- The telltale at 15 years and more holds fewer than three independent periods.
- The author's reply image for the period since 2010 (the blend against QQQSIM and leveraged QQQSIM) is not reproduced.
- The "Full window" rows of NTSX+GDE+KMLM in the sub-period table start on 1987-12-31, the day KMLMSIM starts.
- No taxes and no cash interest; GDE's large distributions would matter in a taxable account.
- Sharpe and the gates treat volatility as the risk; the post's critics asked for time under water and CVaR, which
  this study does not add.
- No fund due diligence for SPY, SSO, ZROZ and GLD: they appear only as historical series; the conclusion keeps none.
  RSSB, RSST and IEF are named only as the post's other candidates and components; no due diligence either.

## Reproduce

```bash
uv run python studies/static-leverage/000-ntsx-gde-shootout/src/run.py
uv run pytest -p no:cacheprovider studies/static-leverage/000-ntsx-gde-shootout/tests
```

## References

- Post #65, "Is there anything actually better than NTSX+GDE? 5-portfolio shootout, 1986-2026 (40 years)", r/LETFs,
  2026-04-27, with the author's replies on the 1968-2024 window.
- WisdomTree, NTSX and GDE fund pages, and KraneShares, KMLM fund page (all read on 2026-12-07).
- D. Bailey and M. Lopez de Prado, "The Deflated Sharpe Ratio" (2014); M. Lopez de Prado, *Advances in Financial
  Machine Learning* (2018), ch. 11.
- Study foundation/002 (`oq_tools.core.relative`) and `oq_tools.validation` (this repository).
