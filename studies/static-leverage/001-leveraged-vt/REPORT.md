---
title: "Leveraged VT (1.5x, 2x, 3x) against VT, SPY and the NTSX+GDE stack"
slug: static-leverage/001-leveraged-vt
date: 2026-12-08
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1sxc8sr/i_backtested_leveraged_vt_15x_2x_3x_over_56_years/
  id: 1sxc8sr
  date: 2026-04-27
series: static-leverage
asset_class: [global-equity, letf]
topics: [leverage, financing-cost, static-allocation]
related: [static-leverage/000-ntsx-gde-shootout, foundation/002-relative-equity-vs-benchmark]
---

# Leveraged VT (1.5x, 2x, 3x) against VT, SPY and the NTSX+GDE stack

**TL;DR**

- The post's conclusion holds: no leveraged VT beats SPY. Over 1969-12-31 to 2026-11-27 their Sharpe in excess of
  T-bills is 0.35 (1.5x), 0.35 (2x) and 0.36 (3x), against 0.40 for VT and 0.43 for SPY, and since 2009-12-31 it is
  0.50 to 0.51 against SPY's 0.76. Their maximum drawdowns are 20.8, 31.6 and 41.5 points deeper than SPY's -55.1%
  (H2 passes).
- The post's shape does not: with the financing rebuilt (CASHX plus a 0.50% spread, 0.95% a year of fund cost) the Sharpe
  falls from 0.399 at 1x to 0.350 at 1.5x and then edges up to 0.354 and 0.359, so the ladder is not strictly
  decreasing (H1 fails). The break comes from the registered fund cost, a flat 0.95% a year for every L, which weighs most
  on 1.5x relative to its exposure: with the same financing and a fund cost that grows with the borrowing, (L - 1), the ladder falls at
  every step (0.379, 0.368, 0.358 under the site's `0.5 x (L - 1)%`; a diagnostic added after the first validation round). It is a property of the cost model, not a finding
  about markets.
- The NTSX+GDE stack of study static-leverage/000 uses a similar amount of leverage far better: Sharpe 0.54 against 0.35 for VT 1.5x
  (+0.19, p = 0.0094) and a maximum drawdown 31.0 points shallower (H3 passes). It does not win often enough by entry
  date to clear the registered bar: it ends ahead of VT 1.5x in 72% of 10-year windows and 67% of 20-year ones, not
  75% (H4 fails).
- Reset alone, with free borrowing, would lift the Sharpe with leverage (0.49, 0.54, 0.58); the financing and the fund
  cost take 3.84, 6.75 and 12.63 points of CAGR a year at 1.5x, 2x and 3x, and volatility decay a further 0.77, 2.17
  and 7.15 points.
- VT before its launch in 2008 is a fixed 52/48 mix of two simulated series, because the reference site's own `VTSIM`
  is not in the market store; the proxy tracks VT with a 1.23% monthly tracking error. No leveraged VT is recommended,
  so none has a fund due diligence; the stack's funds do (below).

## Why

The post backtested VT at 1.5x, 2x and 3x from 1969 on the reference site's `VTSIM`, found that every leveraged
version lost Sharpe to plain VT and to SPY, and asked whether anyone holds one. The replies ranged from "this is
what leverage does" to the case for diversifiers (return stacking) instead of one index. The post leaves two things open that this
study measures: what the borrowed part really costs, since the site's formula is a default and not a fund's, and
what the same leverage buys when it is spent on diversifiers instead of one equity index (the stack of study static-leverage/000).

Four claims are registered with bars before the first run (`meta.yaml`, family `leveraged-index-hold`, six trials:
SPY, VT 1x, 1.5x, 2x, 3x and the stack): the Sharpe ladder, no leveraged VT over SPY, the stack over VT 1.5x, and the
stack over VT 1.5x by entry date.

## Data & method

- **Data**: total-return series from the market store, read through `oq_tools.core.backtest.load_prices`: SPYSIM,
  VTISIM (a US total-market simulation from 1926), VXUSSIM (ex-US, from 1969-12-31, the post's start), the real VT
  (from 2008-06-26), CASHX (the T-bill series, the financing and the risk-free rate), EFFRX (the Fed funds series the
  reference site uses) and, for the stack, the series of study static-leverage/000 (NTSX from 2018-08-02, GDE from 2022-03-17, the
  simulations before them). Last session 2026-11-27.
- **VT before its launch.** `VTSIM`, the post's series, is not in the market store and the reference site's API spends
  credits, so VT is an explicit proxy: `w · r(VTISIM) + (1 - w) · r(VXUSSIM)`, rebalanced every session from
  1969-12-31, spliced by returns onto the real VT from 2008-06-26. The US weight `w` is the one in the grid 0.30 to
  0.80 (step 0.01) that minimises the tracking error of monthly returns against the real VT over 2008-06-27 to
  2026-11-27: 0.52, written into `meta.yaml` before the first run. The fit is against the fund, never against the post.
  Weights 0.50 and 0.65 are robustness. The weight is fixed by design, a simplification: the real VT is cap-weighted and its US
  share drifts with relative performance, which a fixed weight does not follow (see the Caveats).

| US weight | From | Sessions | Correlation | CAGR VT | CAGR proxy | Tracking error (daily) | Tracking error (monthly) |
|---|---|---:|---:|---:|---:|---:|---:|
| 0.52 | 2008-06-27 | 4634 | 0.9784 | 8.44% | 8.64% | 4.23% | 1.23% |
| 0.50 | 2008-06-27 | 4634 | 0.9782 | 8.44% | 8.51% | 4.24% | 1.24% |
| 0.65 | 2008-06-27 | 4634 | 0.9774 | 8.44% | 9.51% | 4.32% | 1.66% |

  The daily tracking error of 4.2% a year is day-to-day noise between two simulated series and the fund that mostly
  washes out within a month: at the monthly scale, where the fit is done, the error is 1.23%, and the CAGR of the
  proxy is 8.64% against 8.44% for VT.
- **The leveraged fund (rebuilt, the base).** Daily reset: `L · r(VT) - (L - 1) · (r(CASHX) + 0.50% / 252) -
  0.95% / 252`. The borrowed part pays the T-bill rate plus 0.50% a year of spread; 0.95% a year is the expense ratio
  of the 2x/3x leveraged funds (ProShares and Direxion, order of magnitude; no fund was read for this study). 1.5x has
  no US fund and gets the same cost. VT 1x is the VT series itself, buy-and-hold, with no extra cost. SPY is SPYSIM,
  buy-and-hold. D+1 does not apply to a buy-and-hold fund and the leveraged funds reset inside the fund: no trade cost.
- **The stack.** NTSX 66% / GDE 34%, rebalanced yearly, with the rules of study static-leverage/000 loaded from its file, not copied:
  `oq_tools.core.sim.simulate`, 5 bps a side, orders at the close of the schedule day. Its gross exposure is about
  1.6x (NTSX is 90/60, GDE 90/90), which is why VT 1.5x is its pair. Cross-check: started on 1986-01-02, this study's
  stack gives study static-leverage/000's Sharpe to the last digit.

| Stack from | Sharpe here | Sharpe in study static-leverage/000 | Difference | CAGR here | CAGR in study static-leverage/000 |
|---|---:|---:|---:|---:|---:|
| 1986-01-02 | 0.599283 | 0.599283 | 0.00e+00 | 12.80% | 12.80% |

- **Parity version.** The reference site's default `?L=` formula (`sw = 1.1`, `sp = 0.4`, financing at EFFRX, fund cost
  `0.5 · (L - 1)` % a year; the formula charges `1.1 · (EFFRX + 0.4%)` on the borrowed part) on the same spliced VT series, and SPYSIM through the parity engine
  (`oq_tools.core.backtest.run`), over the post's two windows. The parity of VT 1x isolates the proxy; parity against
  rebuilt isolates the financing model.
- **Sharpe** is in excess of CASHX, which is the post's convention here too (its SPY figure of 0.44 matches). The
  paired Sharpe test is `oq_tools.validation.bootstrap.sharpe_diff`; a test counts as passed when both its
  Jobson-Korkie-Memmel p and its bootstrap p are below 0.05 (the stricter reading of the registered "p < 0.05").
- **Pre-registered bars** (`meta.yaml`, written and committed before the first run): H1 the ladder is strictly
  decreasing and VT 1x over VT 2x has p < 0.05; H2 each leveraged VT is below SPY on Sharpe over the full window and
  since 2009-12-31 and at least 15 points deeper on maximum drawdown; H3 the stack is at least 0.10 of Sharpe above VT
  1.5x with p < 0.05 and at least 10 points shallower; H4 against VT 1.5x on the telltale at 10 and 20 years, P(ratio
  > 1) of at least 75% and a median annual excess of at least 1.0%.

## Results: the leverage ladder

| Portfolio | CAGR | Vol | Sharpe (excess of CASHX) | Max DD | End × start |
|---|---:|---:|---:|---:|---:|
| SPY | 11.0% | 17.2% | 0.43 | -55.1% | 375 |
| VT 1x | 10.1% | 16.2% | 0.40 | -58.3% | 236 |
| VT 1.5x | 10.5% | 24.4% | 0.35 | -75.9% | 293 |
| VT 2x | 11.2% | 32.5% | 0.35 | -86.7% | 428 |
| VT 3x | 10.4% | 48.7% | 0.36 | -96.6% | 285 |
| NTSX+GDE | 12.9% | 17.1% | 0.54 | -44.9% | 1017 |

The ladder is not monotone. Moving from 1x to 1.5x costs 0.05 of Sharpe; the next two steps give 0.005 back
each. All three leveraged funds sit below VT and SPY, and each one's maximum drawdown is the post's story: -75.9%,
-86.7% and -96.6%. The CAGR is nearly flat in leverage (10.5%, 11.2%, 10.4% against 10.1% for VT): the volatility goes from 16.2% for VT to 48.7% at 3x
for almost no return.

**Drag decomposition.** CAGR of VT 1x times L, what the daily reset leaves with borrowing for free ("reset only"),
what the financing and the fund cost then take, and what the rebuilt fund returns:

| Fund | CAGR 1x | L × CAGR 1x | Reset only | Decay | Financing + ER | Rebuilt |
|---|---:|---:|---:|---:|---:|---:|
| VT 1.5x | 10.07% | 15.11% | 14.34% | 0.77% | 3.84% | 10.50% |
| VT 2x | 10.07% | 20.15% | 17.98% | 2.17% | 6.75% | 11.23% |
| VT 3x | 10.07% | 30.22% | 23.07% | 7.15% | 12.63% | 10.44% |

"Decay" is the arithmetic of compounding a daily-reset multiple; it is small at 1.5x and 2x and large at 3x. The larger
bill is the financing: 12.6 points of CAGR at 3x. A reset with free borrowing would have beaten SPY's 11.0% on CAGR
at every step (14.3%, 18.0% and 23.1%), so the cost is what removes the CAGR that leverage adds.

![Growth of 1](assets/fig01-equity.png)

![Drawdown](assets/fig02-drawdowns.png)

![Sharpe by leverage](assets/fig03-sharpe-by-leverage.png)

The figure shows three cost models side by side. Only the free-borrowing line rises throughout. The reference formula
falls at every step (0.36, 0.34, 0.32 to 2026-11-27); the rebuilt model falls once and then edges up. The lines differ
in the cost of the borrowing and in the cost of the fund, and the next table separates the second.

| Fund cost rule | VT 1x | VT 1.5x | VT 2x | VT 3x |
|---|---:|---:|---:|---:|
| flat 0.95% (registered) | 0.399 | 0.350 | 0.354 | 0.359 |
| 0.5 x (L - 1)% (the site's) | 0.399 | 0.379 | 0.368 | 0.358 |
| 0.95 x (L - 1)% | 0.399 | 0.369 | 0.354 | 0.340 |

With the rebuilt financing held fixed, the ladder is strictly decreasing under both fund cost rules that grow with
leverage, and not under the registered flat 0.95%. The registered rule was the one fixed before the run and is the one
reported as the base; this table was added after the first validation round to locate the break, and is robustness, not
a trial.

## Results: against SPY

Rolling windows of 10 and 20 years, entering on every session:

| Portfolio | Window (y) | Mean | Min | 5th pct | P(< 5%) | Windows |
|---|---:|---:|---:|---:|---:|---:|
| SPY | 10 | 11.4% | -4.1% | 1.8% | 10.0% | 11830 |
| SPY | 20 | 11.1% | 4.4% | 6.5% | 0.1% | 9310 |
| VT 1x | 10 | 10.4% | -1.7% | 3.8% | 10.3% | 11830 |
| VT 1x | 20 | 10.1% | 3.0% | 5.7% | 1.1% | 9310 |
| VT 1.5x | 10 | 11.0% | -6.7% | 1.7% | 16.3% | 11830 |
| VT 1.5x | 20 | 10.6% | 1.0% | 4.8% | 6.4% | 9310 |
| VT 2x | 10 | 12.0% | -11.5% | -0.7% | 18.8% | 11830 |
| VT 2x | 20 | 11.3% | -1.0% | 3.9% | 11.2% | 9310 |
| VT 3x | 10 | 11.7% | -23.0% | -8.5% | 29.3% | 11830 |
| VT 3x | 20 | 10.5% | -7.8% | -0.6% | 32.7% | 9310 |
| NTSX+GDE | 10 | 12.8% | 0.9% | 7.3% | 2.2% | 11830 |
| NTSX+GDE | 20 | 12.4% | 8.3% | 9.6% | 0.0% | 9310 |

The 10-year floor (5th percentile) is 3.8% for VT 1x and 1.8% for SPY, and then it falls with leverage: 1.7%, -0.7% and
-8.5%. At 20 years, 3x has a 32.7% share of windows below 5% a year and a worst window of -7.8% a year.

![Rolling 10-year CAGR](assets/fig04-rolling-10y-cagr.png)

Stress periods:

| Period | SPY | VT 1x | VT 1.5x | VT 2x | VT 3x | NTSX+GDE |
|---|---:|---:|---:|---:|---:|---:|
| 1973-74 bear | -45% | -41% | -59% | -71% | -86% | -26% |
| 1987 crash | -33% | -23% | -34% | -44% | -60% | -28% |
| dot-com | -47% | -48% | -66% | -78% | -92% | -36% |
| GFC | -55% | -58% | -76% | -87% | -97% | -44% |
| COVID | -34% | -34% | -48% | -59% | -76% | -30% |
| calendar 2008 | -37% | -40% | -58% | -71% | -89% | -28% |
| calendar 2022 | -18% | -18% | -29% | -38% | -56% | -24% |

Each step of leverage deepens every drawdown: in the GFC VT loses 58%, 1.5x 76%, 2x 87% and 3x 97%. The stack falls less than SPY in every period but calendar
2022 (-24% against -18%).

Sub-periods and entry dates:

| Portfolio | Window | CAGR | Sharpe (excess) | Max DD |
|---|---|---:|---:|---:|
| SPY | Full window | 11.0% | 0.43 | -55.1% |
| SPY | Since 2009-12-31 | 13.8% | 0.76 | -33.7% |
| SPY | From the 2000-03-24 peak | 8.0% | 0.40 | -55.1% |
| SPY | From the 2007-10-09 peak | 10.5% | 0.53 | -55.1% |
| VT 1x | Full window | 10.1% | 0.40 | -58.3% |
| VT 1x | Since 2009-12-31 | 10.0% | 0.55 | -34.2% |
| VT 1x | From the 2000-03-24 peak | 6.6% | 0.33 | -58.3% |
| VT 1x | From the 2007-10-09 peak | 7.2% | 0.37 | -58.3% |
| VT 1.5x | Full window | 10.5% | 0.35 | -75.9% |
| VT 1.5x | Since 2009-12-31 | 11.8% | 0.50 | -47.9% |
| VT 1.5x | From the 2000-03-24 peak | 6.2% | 0.29 | -75.9% |
| VT 1.5x | From the 2007-10-09 peak | 7.1% | 0.33 | -75.9% |
| VT 2x | Full window | 11.2% | 0.35 | -86.7% |
| VT 2x | Since 2009-12-31 | 13.9% | 0.51 | -59.4% |
| VT 2x | From the 2000-03-24 peak | 5.9% | 0.29 | -86.7% |
| VT 2x | From the 2007-10-09 peak | 7.0% | 0.34 | -86.7% |
| VT 3x | Full window | 10.4% | 0.36 | -96.6% |
| VT 3x | Since 2009-12-31 | 15.5% | 0.51 | -76.7% |
| VT 3x | From the 2000-03-24 peak | 2.2% | 0.30 | -96.6% |
| VT 3x | From the 2007-10-09 peak | 3.2% | 0.34 | -96.6% |
| NTSX+GDE | Full window | 12.9% | 0.54 | -44.9% |
| NTSX+GDE | Since 2009-12-31 | 15.1% | 0.84 | -30.8% |
| NTSX+GDE | From the 2000-03-24 peak | 11.1% | 0.57 | -44.9% |
| NTSX+GDE | From the 2007-10-09 peak | 12.9% | 0.66 | -44.9% |

Since 2009-12-31 the leveraged funds do earn more than VT (11.8%, 13.9%, 15.5% a year against 10.0%), but SPY earned
13.8% with a Sharpe of 0.76. Entering at the 2000-03-24 peak, VT 3x made 2.2% a year over the next 26 years, VT 1x 6.6%
and SPY 8.0%.

The telltale against SPY, by holding period (entering on every session after a one-year warmup):

| Portfolio | Horizon (y) | Windows | Independent | P(ratio > 1) | Median ratio | p10 ratio | Excess / yr (median) |
|---|---:|---:|---:|---:|---:|---:|---:|
| VT 1x | 1 | 13846 | 55.9 | 42.0% | 0.99 | 0.92 | -1.4% |
| VT 1x | 3 | 13342 | 18.6 | 36.8% | 0.95 | 0.84 | -1.7% |
| VT 1x | 5 | 12838 | 11.2 | 38.9% | 0.90 | 0.78 | -2.0% |
| VT 1x | 10 | 11578 | 5.6 | 43.3% | 0.96 | 0.67 | -0.4% |
| VT 1x | 15 | 10318 | 3.7 | 27.4% | 0.90 | 0.60 | -0.7% |
| VT 1x | 20 | 9058 | 2.8 | 16.6% | 0.81 | 0.68 | -1.1% |
| VT 1x | 30 | 6538 | 1.9 | 7.3% | 0.81 | 0.53 | -0.7% |
| VT 1.5x | 1 | 13846 | 55.9 | 49.1% | 1.00 | 0.86 | -0.2% |
| VT 1.5x | 3 | 13342 | 18.6 | 39.5% | 0.95 | 0.78 | -1.9% |
| VT 1.5x | 5 | 12838 | 11.2 | 31.7% | 0.92 | 0.76 | -1.6% |
| VT 1.5x | 10 | 11578 | 5.6 | 40.6% | 0.92 | 0.69 | -0.8% |
| VT 1.5x | 15 | 10318 | 3.7 | 43.2% | 0.92 | 0.61 | -0.5% |
| VT 1.5x | 20 | 9058 | 2.8 | 28.4% | 0.86 | 0.67 | -0.7% |
| VT 1.5x | 30 | 6538 | 1.9 | 27.4% | 0.81 | 0.54 | -0.7% |
| VT 2x | 1 | 13846 | 55.9 | 55.8% | 1.02 | 0.77 | 2.5% |
| VT 2x | 3 | 13342 | 18.6 | 49.8% | 1.00 | 0.65 | -0.0% |
| VT 2x | 5 | 12838 | 11.2 | 44.6% | 0.95 | 0.68 | -0.9% |
| VT 2x | 10 | 11578 | 5.6 | 47.2% | 0.98 | 0.64 | -0.2% |
| VT 2x | 15 | 10318 | 3.7 | 52.6% | 1.06 | 0.57 | 0.4% |
| VT 2x | 20 | 9058 | 2.8 | 49.0% | 0.99 | 0.62 | -0.1% |
| VT 2x | 30 | 6538 | 1.9 | 43.9% | 0.90 | 0.57 | -0.4% |
| VT 3x | 1 | 13846 | 55.9 | 58.5% | 1.06 | 0.60 | 6.3% |
| VT 3x | 3 | 13342 | 18.6 | 53.9% | 1.07 | 0.42 | 2.3% |
| VT 3x | 5 | 12838 | 11.2 | 48.2% | 0.96 | 0.39 | -0.7% |
| VT 3x | 10 | 11578 | 5.6 | 49.4% | 0.99 | 0.33 | -0.1% |
| VT 3x | 15 | 10318 | 3.7 | 53.9% | 1.21 | 0.25 | 1.3% |
| VT 3x | 20 | 9058 | 2.8 | 43.6% | 0.80 | 0.27 | -1.1% |
| VT 3x | 30 | 6538 | 1.9 | 29.6% | 0.60 | 0.30 | -1.7% |
| NTSX+GDE | 1 | 13846 | 55.9 | 57.3% | 1.01 | 0.93 | 1.4% |
| NTSX+GDE | 3 | 13342 | 18.6 | 55.7% | 1.02 | 0.88 | 0.7% |
| NTSX+GDE | 5 | 12838 | 11.2 | 62.4% | 1.03 | 0.87 | 0.6% |
| NTSX+GDE | 10 | 11578 | 5.6 | 61.1% | 1.06 | 0.83 | 0.5% |
| NTSX+GDE | 15 | 10318 | 3.7 | 68.2% | 1.15 | 0.81 | 1.0% |
| NTSX+GDE | 20 | 9058 | 2.8 | 75.3% | 1.40 | 0.83 | 1.7% |
| NTSX+GDE | 30 | 6538 | 1.9 | 96.4% | 1.45 | 1.08 | 1.2% |

![Telltale against SPY](assets/fig05-telltale-vs-spy.png)

| Portfolio | Days above SPY | Min ratio | Min on | End ratio | Excess / yr | 2000-peak entry, end ratio | 2007-peak entry, end ratio |
|---|---:|---:|---|---:|---:|---:|---:|
| VT 1x | 55.2% | 0.60 | 2024-12-24 | 0.63 | -0.8% | 0.71 | 0.56 |
| VT 1.5x | 48.7% | 0.65 | 2020-03-18 | 0.78 | -0.4% | 0.65 | 0.56 |
| VT 2x | 67.7% | 0.62 | 1974-12-09 | 1.14 | 0.2% | 0.59 | 0.54 |
| VT 3x | 41.2% | 0.21 | 2009-03-09 | 0.76 | -0.5% | 0.23 | 0.27 |
| NTSX+GDE | 100.0% | 1.04 | 1971-06-15 | 2.71 | 1.8% | 2.13 | 1.51 |

Among the leveraged VT funds only VT 2x ends ahead of SPY (ratio 1.14, 67.7% of days above it), and that depends on the entry date: from the 2000
and 2007 peaks it ends at 0.59 and 0.54 of SPY. It is not a case for 2x: its Sharpe is 0.35.

## Results: the stack against VT 1.5x

| Horizon (y) | Windows | Independent | P(ratio > 1) | Median ratio | p10 ratio | Excess / yr (median) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 13846 | 55.9 | 51.5% | 1.01 | 0.86 | 0.5% |
| 3 | 13342 | 18.6 | 62.1% | 1.05 | 0.80 | 1.7% |
| 5 | 12838 | 11.2 | 66.3% | 1.11 | 0.79 | 2.2% |
| 10 | 11578 | 5.6 | 71.8% | 1.20 | 0.70 | 1.9% |
| 15 | 10318 | 3.7 | 65.4% | 1.38 | 0.67 | 2.2% |
| 20 | 9058 | 2.8 | 66.6% | 1.72 | 0.73 | 2.8% |
| 30 | 6538 | 1.9 | 83.2% | 1.66 | 0.85 | 1.7% |

![Stack against VT 1.5x](assets/fig06-stack-vs-vt15.png)

Over the whole window the stack ends 3.47 times ahead of VT 1.5x, gains 2.2% a year and is above it on 98.8% of days,
with its worst relative point at 0.94. By entry date the picture is weaker: 72% of 10-year windows and 67% of 20-year
ones, with 5.6 and 2.8 independent windows respectively, and a 10th-percentile ratio of 0.70 at 10 years. The 30-year
horizon (83%) holds fewer than two independent periods. The median excess is large (1.9% at 10 years, 2.8% at 20), but
the bar was a win rate, and it is not met.

## Verdicts on the pre-registered bars

| Hypothesis | Measured | Result |
|---|---|---|
| H1 Sharpe falls with every step of leverage; VT 1x over VT 2x, p < 0.05 | 0.40, 0.35, 0.35, 0.36; diff +0.04, p = 0.000 (Jobson-Korkie-Memmel), 0.0000 (bootstrap) | fail |
| H2 no leveraged VT beats SPY on Sharpe (both windows) and a drawdown 15 points deeper | VT 1.5x: Sharpe 0.35 (since 2009 0.50), drawdown -20.8%; VT 2x: Sharpe 0.35 (since 2009 0.51), drawdown -31.6%; VT 3x: Sharpe 0.36 (since 2009 0.51), drawdown -41.5%; SPY 0.43 (since 2009 0.76) | pass |
| H3 stack over VT 1.5x: Sharpe +0.10, p < 0.05, drawdown 10 points shallower | Sharpe +0.19, p = 0.0094 (Jobson-Korkie-Memmel), 0.0030 (bootstrap), drawdown +31.0% | pass |
| H4 telltale stack vs VT 1.5x at 10 and 20 years: P >= 0.75, excess >= 1.0% | 10y P 72%, excess 1.9%; 20y P 67%, excess 2.8% | fail |

H1 fails on the ladder, not on the pair: VT 1x is above VT 2x by +0.04 of Sharpe with a p of 0.000 (the daily
returns of the two are almost perfectly correlated, so the paired test is sharp), but 1.5x is below 2x and 3x. H2
passes on all three funds and both windows. H3 passes with room (+0.19 against 0.10; 31.0 points of drawdown against
10). H4 fails by three points at 10 years and eight at 20.

## Robustness

| Portfolio | Variant | CAGR | Sharpe (excess) | Max DD | 10y 5th pct | P(>1) 10y vs SPY | P(>1) 20y vs SPY |
|---|---|---:|---:|---:|---:|---:|---:|
| SPY | base | 11.0% | 0.43 | -55.1% | 1.8% | — | — |
| VT 1x | base | 10.1% | 0.40 | -58.3% | 3.8% | 43.3% | 16.6% |
| VT 1x | w050 | 10.1% | 0.40 | -58.3% | 3.9% | 43.4% | 16.5% |
| VT 1x | w065 | 10.1% | 0.40 | -58.1% | 3.5% | 44.5% | 17.0% |
| VT 1.5x | base | 10.5% | 0.35 | -75.9% | 1.7% | 40.6% | 28.4% |
| VT 1.5x | zero_cost | 14.3% | 0.49 | -75.3% | 3.8% | 74.8% | 95.8% |
| VT 1.5x | cost_2x | 9.2% | 0.30 | -76.3% | 0.5% | 28.7% | 13.2% |
| VT 1.5x | cost_3x | 7.9% | 0.25 | -76.7% | -0.7% | 17.0% | 0.4% |
| VT 1.5x | reference_formula | 10.8% | 0.36 | -75.8% | 2.1% | 45.1% | 34.2% |
| VT 1.5x | w050 | 10.5% | 0.35 | -75.9% | 1.8% | 40.4% | 27.0% |
| VT 1.5x | w065 | 10.5% | 0.35 | -75.8% | 1.2% | 39.7% | 39.2% |
| VT 2x | base | 11.2% | 0.35 | -86.7% | -0.7% | 47.2% | 49.0% |
| VT 2x | zero_cost | 18.0% | 0.54 | -86.2% | 2.4% | 88.9% | 98.8% |
| VT 2x | cost_2x | 9.6% | 0.31 | -87.0% | -2.1% | 33.8% | 29.6% |
| VT 2x | cost_3x | 8.1% | 0.27 | -87.2% | -3.5% | 23.2% | 11.0% |
| VT 2x | reference_formula | 10.8% | 0.34 | -86.8% | -1.2% | 45.8% | 43.4% |
| VT 2x | w050 | 11.2% | 0.35 | -86.7% | -0.6% | 46.8% | 48.8% |
| VT 2x | w065 | 11.2% | 0.35 | -86.6% | -1.4% | 53.8% | 50.4% |
| VT 3x | base | 10.4% | 0.36 | -96.6% | -8.5% | 49.4% | 43.6% |
| VT 3x | zero_cost | 23.1% | 0.58 | -96.4% | -4.2% | 81.2% | 90.1% |
| VT 3x | cost_2x | 8.3% | 0.32 | -97.1% | -10.3% | 36.2% | 34.7% |
| VT 3x | cost_3x | 6.2% | 0.28 | -97.6% | -12.1% | 28.4% | 21.1% |
| VT 3x | reference_formula | 8.5% | 0.32 | -96.9% | -10.1% | 39.3% | 31.0% |
| VT 3x | w050 | 10.4% | 0.36 | -96.6% | -8.4% | 47.5% | 43.0% |
| VT 3x | w065 | 10.4% | 0.36 | -97.1% | -9.7% | 55.3% | 47.0% |
| NTSX+GDE | base | 12.9% | 0.54 | -44.9% | 7.3% | 61.1% | 75.3% |
| NTSX+GDE | no_cost | 12.9% | 0.54 | -44.9% | 7.3% | 61.3% | 75.5% |
| NTSX+GDE | cost_2x | 12.9% | 0.54 | -44.9% | 7.3% | 61.1% | 75.3% |
| NTSX+GDE | cost_3x | 12.9% | 0.54 | -44.9% | 7.3% | 61.0% | 75.1% |
| NTSX+GDE | d_plus_1 | 13.0% | 0.54 | -44.9% | 7.3% | 61.9% | 76.0% |
| NTSX+GDE | daily_rebalance | 12.8% | 0.53 | -44.5% | 7.2% | 58.7% | 71.5% |

- **Costs.** Doubling and tripling the spread and the fund cost lowers the Sharpe of the leveraged funds to 0.30 and
  0.25 (1.5x), 0.31 and 0.27 (2x), 0.32 and 0.28 (3x). The stack's trade cost is immaterial: the Sharpe is 0.54 at 0,
  5, 10 and 15 bps a side.
- **The cost model decides the shape, not the sign.** Under the reference site's formula the Sharpe is 0.36, 0.34 and
  0.32 (to 2026-11-27); the CAGR 10.8%, 10.8% and 8.5%. The rebuilt model is dearer at 1.5x (a flat 0.95% fund cost
  against the site's 0.25%) and cheaper at 2x and 3x (the site charges `1.1 · (EFFRX + 0.4%)` on the borrowed part). The
  fund cost table above shows the flat 0.95% is what stops the ladder from falling at every step; no costed model
  ranks a leveraged VT above VT 1x or SPY.
- **Free borrowing** (reset only) is an upper bound, not a variant anyone can buy: Sharpe 0.49, 0.54 and 0.58, still
  above SPY's 0.43 only because borrowing costs nothing.
- **The VT proxy.** A US weight of 0.50 changes nothing (Sharpe 0.35, 0.35, 0.36). A weight of 0.65 moves the 20-year
  win rate of VT 1.5x against SPY from 28% to 39%, and no Sharpe by more than 0.01.
- **Stack execution.** One session later (D+1) gives a Sharpe of 0.54 and a 10-year win rate against SPY of 62% (61%
  at base); daily rebalancing 0.53 and 59%. The stack's Sharpe does not depend on either.
- **Gates** (`oq_tools.validation`, n = 6 trials of the family, 15 in the program):

| Portfolio | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | Required 5 |
|---|---|---|---|---|---|---|---|---|
| SPY | pass | pass | pass | pass | pass | pass | fail | pass |
| VT 1x | pass | pass | pass | pass | pass | pass | fail | pass |
| VT 1.5x | pass | pass | pass | pass | pass | pass | fail | pass |
| VT 2x | pass | pass | pass | pass | pass | pass | fail | pass |
| VT 3x | pass | pass | fail | pass | pass | pass | fail | fail |
| NTSX+GDE | pass | pass | pass | pass | pass | pass | fail | pass |

  Five required gates pass for every portfolio but VT 3x, which fails walk-forward (5 of 8 windows positive). The
  forward-stress gate is outside the five required and fails for all six. A pass here says the Sharpe is
  not noise, not that it is better than SPY: SPY and VT 1x pass too, and the cost-stress gate passes trivially for a
  buy-and-hold fund with no trade cost.
- **Power.** The registered chance that a strategy with a true Sharpe of 0.4 clears the five required gates, from the
  table's cell at or below the request (40 years, Sharpe 0.3, n 20), is 0.046, a floor: the true chance is at least as high. The gates are weak at this Sharpe and this n; read the
  verdicts on the bars, not the gates.

## What changed vs the original post

The post's tables were printed by the reference site (`VTSIM?L=x`); the parity version reproduces them with the
site's formula on the proxy, and the rebuilt version changes what the borrowing costs and the window.

| Window | Portfolio | Metric | Post | Parity | Within | Rebuilt (same window) | Rebuilt to 2026-11-27 |
|---|---|---|---|---|---|---|---|
| 1969-12-31 to 2026-04-24 | SPY | CAGR | 11.1% | 11.1% | yes | 11.1% | 11.0% |
| 1969-12-31 to 2026-04-24 | SPY | Vol | 17.3% | 17.3% | yes | 17.3% | 17.2% |
| 1969-12-31 to 2026-04-24 | SPY | Max DD | -55.1% | -55.1% | yes | -55.1% | -55.1% |
| 1969-12-31 to 2026-04-24 | SPY | Sharpe (excess) | 0.44 | 0.44 | yes | 0.44 | 0.43 |
| 1969-12-31 to 2026-04-24 | VT 1x | CAGR | 10.0% | 10.2% | yes | 10.2% | 10.1% |
| 1969-12-31 to 2026-04-24 | VT 1x | Vol | 16.4% | 16.2% | yes | 16.2% | 16.2% |
| 1969-12-31 to 2026-04-24 | VT 1x | Max DD | -58.4% | -58.3% | yes | -58.3% | -58.3% |
| 1969-12-31 to 2026-04-24 | VT 1x | Sharpe (excess) | 0.39 | 0.40 | yes | 0.40 | 0.40 |
| 1969-12-31 to 2026-04-24 | VT 1.5x | CAGR | 10.6% | 10.9% | yes | 10.6% | 10.5% |
| 1969-12-31 to 2026-04-24 | VT 1.5x | Vol | 24.6% | 24.3% | yes | 24.3% | 24.4% |
| 1969-12-31 to 2026-04-24 | VT 1.5x | Max DD | -75.9% | -75.8% | yes | -75.9% | -75.9% |
| 1969-12-31 to 2026-04-24 | VT 1.5x | Sharpe (excess) | 0.35 | 0.37 | yes | 0.36 | 0.35 |
| 1969-12-31 to 2026-04-24 | VT 2x | CAGR | 10.5% | 10.9% | no | 11.4% | 11.2% |
| 1969-12-31 to 2026-04-24 | VT 2x | Vol | 32.8% | 32.5% | yes | 32.5% | 32.5% |
| 1969-12-31 to 2026-04-24 | VT 2x | Max DD | -86.8% | -86.8% | yes | -86.7% | -86.7% |
| 1969-12-31 to 2026-04-24 | VT 2x | Sharpe (excess) | 0.33 | 0.35 | yes | 0.36 | 0.35 |
| 1969-12-31 to 2026-04-24 | VT 3x | CAGR | 8.0% | 8.7% | no | 10.7% | 10.4% |
| 1969-12-31 to 2026-04-24 | VT 3x | Vol | 49.2% | 48.7% | no | 48.7% | 48.7% |
| 1969-12-31 to 2026-04-24 | VT 3x | Max DD | -96.7% | -96.9% | yes | -96.6% | -96.6% |
| 1969-12-31 to 2026-04-24 | VT 3x | Sharpe (excess) | 0.32 | 0.33 | yes | 0.36 | 0.36 |
| 2009-12-31 to 2026-04-24 | SPY | CAGR | 14.2% | 14.2% | yes | 14.2% | 13.8% |
| 2009-12-31 to 2026-04-24 | SPY | Vol | 17.2% | 17.2% | yes | 17.2% | 17.1% |
| 2009-12-31 to 2026-04-24 | SPY | Max DD | -33.7% | -33.7% | yes | -33.7% | -33.7% |
| 2009-12-31 to 2026-04-24 | SPY | Sharpe (excess) | 0.78 | 0.78 | yes | 0.78 | 0.76 |
| 2009-12-31 to 2026-04-24 | VT 1x | CAGR | 10.4% | 10.3% | yes | 10.3% | 10.0% |
| 2009-12-31 to 2026-04-24 | VT 1x | Vol | 17.4% | 17.4% | yes | 17.4% | 17.4% |
| 2009-12-31 to 2026-04-24 | VT 1x | Max DD | -34.2% | -34.2% | yes | -34.2% | -34.2% |
| 2009-12-31 to 2026-04-24 | VT 1x | Sharpe (excess) | 0.58 | 0.57 | yes | 0.57 | 0.55 |
| 2009-12-31 to 2026-04-24 | VT 1.5x | CAGR | 13.3% | 13.1% | yes | 12.4% | 11.8% |
| 2009-12-31 to 2026-04-24 | VT 1.5x | Vol | 26.2% | 26.1% | yes | 26.1% | 26.0% |
| 2009-12-31 to 2026-04-24 | VT 1.5x | Max DD | -47.9% | -47.9% | yes | -47.9% | -47.9% |
| 2009-12-31 to 2026-04-24 | VT 1.5x | Sharpe (excess) | 0.55 | 0.55 | yes | 0.53 | 0.50 |
| 2009-12-31 to 2026-04-24 | VT 2x | CAGR | 15.3% | 15.1% | yes | 14.7% | 13.9% |
| 2009-12-31 to 2026-04-24 | VT 2x | Vol | 34.9% | 34.8% | yes | 34.8% | 34.7% |
| 2009-12-31 to 2026-04-24 | VT 2x | Max DD | -59.6% | -59.4% | yes | -59.4% | -59.4% |
| 2009-12-31 to 2026-04-24 | VT 2x | Sharpe (excess) | 0.54 | 0.54 | yes | 0.53 | 0.51 |
| 2009-12-31 to 2026-04-24 | VT 3x | CAGR | 16.6% | 16.4% | yes | 16.7% | 15.5% |
| 2009-12-31 to 2026-04-24 | VT 3x | Vol | 52.3% | 52.1% | yes | 52.1% | 52.1% |
| 2009-12-31 to 2026-04-24 | VT 3x | Max DD | -77.0% | -76.7% | yes | -76.7% | -76.7% |
| 2009-12-31 to 2026-04-24 | VT 3x | Sharpe (excess) | 0.53 | 0.53 | yes | 0.54 | 0.51 |

Parity matches 17 of 20 cells over 1969-12-31 to 2026-04-24 and all 20 of the window since 2009-12-31. SPY and VT 1x,
which carry no financing, match in every cell, so the VT proxy reproduces `VTSIM` within tolerance. The misses are
three cells at 2x and 3x: CAGR 10.9% against 10.5% at 2x, and 8.7% against 8.0% with a volatility of 48.7% against
49.2% at 3x. They are what leverage does to a small gap in the underlying: the proxy's VT 1x is 0.18 points of CAGR
above the post's and 0.19 points of volatility below it (10.18% against 10.00%, 16.23% against 16.42%), and the gap at
2x and 3x is 0.42 and 0.72 points of CAGR.

| Difference | Post | Here | Why |
|---|---|---|---|
| VT before 2008 | the site's `VTSIM` | 52/48 mix of VTISIM and VXUSSIM, fitted to the real VT | `VTSIM` is not in the store; the site's API spends credits |
| Financing and fund cost | `1.1 x (EFFRX + 0.4%)` on the borrowed part, fund cost `0.5 x (L - 1)` % | CASHX + 0.50% on the borrowed part, 0.95% fund cost | a fund-like spread and fee (order of magnitude, no fund read), not a default |
| Window | to 2026-04-24 | to 2026-11-27 | seven more months of data |
| Sharpe ladder | strictly falling | 0.399, 0.350, 0.354, 0.359 | the flat fund cost, see the fund cost table |
| The stack | none (the thread names return stacking as the alternative) | NTSX 66 / GDE 34 of study static-leverage/000 | the post's own alternative |

The post's headline rows reproduce on SPY and VT 1x; its ladder (Sharpe 0.35, 0.33, 0.32) is the reference formula's
over the same window (0.37, 0.35, 0.33, parity table), and its strict ordering is lost with the rebuilt cost model. The post's thesis, that leveraging
a world index buys nothing at the Sharpe level, is confirmed by both.

## Conclusion / what I'd run

- **Do not hold VT at 1.5x, 2x or 3x for the Sharpe.** All three lose to VT and to SPY on it, their drawdowns are 76%
  to 97%, and the 20-year floor of 3x is below zero. If one is held, it is for a leverage preference, not for a risk
  reward.
- **If leverage is wanted, return stacking is the better way to spend it**: the NTSX 66 / GDE 34 stack has a similar
  gross exposure (about 1.6x), a Sharpe of 0.54, a maximum drawdown of -44.9% and ends 3.5 times ahead of VT 1.5x. The
  evidence is weaker by entry date (72% of 10-year windows), and the stack's own caveats from study static-leverage/000 apply (its edge
  over SPY is not significant at 5%, GDE and NTSX are young funds on a simulated past).
- The stack is the only candidate here; no leveraged VT is recommended.

Fund due diligence (Rule 6) for the funds the conclusion keeps, taken from study static-leverage/000's report, which read each
issuer's page on 2026-12-07 (less than a month before this report); none of the pages mentions closure:

- **NTSX**, WisdomTree U.S. Efficient Core Fund: net expense ratio 0.20% (0.22% with acquired fund fees), total assets
  about $1.29 billion, inception 2018-08-02; large-cap U.S. equities plus U.S. Treasury futures. Source: wisdomtree.com
  fund page, 2026-12-07.
- **GDE**, WisdomTree Efficient Gold Plus Equity Strategy Fund: net expense ratio 0.20%, total assets about $355
  million, inception 2022-03-17; gold futures and U.S. large-cap equities through futures. Its distribution of $8.58 a
  share (ex-date 2026-10-27) is a taxable event in a taxable account. Source: wisdomtree.com fund page, 2026-12-07.

## Caveats

- VT before 2008-06-26 is a proxy with a fixed 52% US weight; the US share of a world index varies over the decades and a
  fixed weight cannot follow it, and VXUSSIM includes emerging markets with their own
  simulation. The proxy fits the 18 years it can be checked on; the 1970s and 1980s are the least checked part, since
  VT does not exist there.
- The proxy and the real VT differ day to day (4.2% a year of tracking error, 1.23% by month), and the date alignment
  of VXUSSIM against the US series before 2008, when no fund exists to check it on, is untested.
- The cost is a flat 0.50% spread and 0.95% fund cost for every L. 1.5x has no US fund. WLDU, the 2x world fund the
  post's comments mention, was not read; the legacy study on it asked another question (1994 onwards, 2x against a stack
  with managed futures) and is not reproduced.
- The study could not query the reference site (its API spends credits): the post's numbers are read from its tables
  and images, and the parity version is the site's formula as the program implements it.
- Sharpe and the gates treat volatility as the risk; the 3x drawdown of -96.6% is a ruin measure the Sharpe does not
  show. No taxes and no cash interest. The telltale at 15 years and more holds fewer than four independent periods.
- The stack was the best portfolio of study static-leverage/000 on 1986-2026, about 70% of this window, so H3's p-value does not
  account for that selection; and its early years rest on GDESIM, the simulated gold-plus-equity series, in a decade of
  gold repricing. Its equity leg is U.S. only, so "stacking beats leverage" is confounded here with "U.S. beats
  world".
- The post's second window (2009-12-31 to 2026-04-24) was a choice of the post's author; it is a sub-period here, not
  a trial.
- No fund due diligence for VT, SPY and the leveraged VT funds (WLDU and any other): they appear only as
  historical series and the conclusion keeps none. NTSX and GDE's history before launch is the simulated series of
  study static-leverage/000.

## Reproduce

```bash
uv run python studies/static-leverage/001-leveraged-vt/src/run.py
uv run pytest -p no:cacheprovider studies/static-leverage/001-leveraged-vt/tests
```

## References

- The post, "I backtested leveraged VT (1.5x / 2x / 3x) over 56 years and the Sharpe ratios are genuinely awful",
  r/LETFs, 2026-04-27.
- Study static-leverage/000 (`studies/static-leverage/000-ntsx-gde-shootout`, the stack and its fund due diligence), study foundation/002
  (`oq_tools.core.relative`) and `oq_tools.validation` (this repository).
- WisdomTree, NTSX and GDE fund pages (read on 2026-12-07, in study static-leverage/000).
- D. Bailey and M. Lopez de Prado, "The Deflated Sharpe Ratio" (2014).
