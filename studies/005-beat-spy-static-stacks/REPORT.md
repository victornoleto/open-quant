---
title: "Do B2, T1, B4 and L1 beat SPY on CAGR and max drawdown at once? Four static stacks, 1987-2026"
slug: 005-beat-spy-static-stacks
date: 2026-12-08
status: draft
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1t29odo/deep_dive_a_38year_static_stack_that_beat_spy_on/
  id: 1t29odo
  date: 2026-05-03
  also: {url: "https://www.reddit.com/r/LETFs/comments/1t0i3qm/anyone_got_a_portfolio_that_beats_spy_on_both/", id: 1t0i3qm, date: 2026-05-01}
series: static-leverage
asset_class: [us-equity, treasuries, gold, managed-futures]
topics: [return-stacking, static-allocation, drawdown, walk-forward]
related: [003-ntsx-gde-shootout, 004-leveraged-vt, 002-relative-equity-vs-benchmark]
---

# Do B2, T1, B4 and L1 beat SPY on CAGR and max drawdown at once? Four static stacks, 1987-2026

**TL;DR**

- The second post's headline holds for B4, and for B2 and T1: over 1987-12-31 to 2026-11-27 B4 has a CAGR of 12.98% against
  SPY's 11.35% (+1.63 points) and a maximum drawdown of -29.4% against -55.1% (25.7 points shallower); B2 and T1 also win on
  both (H1 passes). L1 does not: its CAGR is 11.00%, 0.35 points below SPY's, so the first post's "all four beat SPY on both" fails
  (H2 fails), as the second post's own table already showed (11.06% against 11.37%).
- B4 is not the best Sharpe of the four: L1 is 0.720 and B4 0.718 (B2 0.691, T1 0.660; SPY 0.522). B4's Sharpe is above SPY's
  by 0.197 with p = 0.0327 (Jobson-Korkie-Memmel) and 0.0400 (bootstrap), so the second half of H3 holds and the first
  half, the rank, does not (H3 fails).
- By entry date the win on both criteria is not guaranteed: B4 beats SPY on CAGR and on the window's maximum drawdown at once in
  72.5% of 10-year entry dates (the bar was 75%, H4 fails) and in 100.0% of 20-year ones. In the other 27.5% of 10-year windows
  it wins only on drawdown. Since 2010-01-01 B4's CAGR is 0.92 points below SPY's, and T1 and L1 also lose on CAGR; only B2 still wins
  both over that period.
- Static weights are not beaten by optimising them (H5 passes): the Sharpe of the static portfolio is 0.737 (B4), 0.713 (B2) and
  0.688 (T1) against 0.653, 0.603 and 0.603 for a walk-forward maximum-Sharpe portfolio re-optimised every month on 5-year
  windows, even though the walk-forward weights swing between 0% and 100% in every fund.
- Parity with the posts is close (16 of 16 and 18 of 18 cells within the registered tolerance). The first post's
  numbers (yearly, no expense ratios) become the second's (monthly, expense ratios) mostly through the expense ratios; the
  rebalancing cadence matters for the SSO/ZROZ/GLD mix (maximum drawdown 10.6 points deeper monthly) and for T1 and L1, not for B4 or B2.
- The seven gates: all six portfolios, SPY included, pass the five required ones; the forward-stress monitoring gate fails for all
  and the 12-month gate for T1 and the 50/25/25 mix. The deflated Sharpe has p below 0.001 at the ledger's n = 6 and at the
  author's n = 21, and the PBO of 0.001 rests on six configurations only, so the battery does not separate these portfolios.
  RSST before its launch is a stand-in (SPY + KMLM - cash), which tracks the real fund badly (monthly tracking error 10.6%).
- Fund due diligence for B4's four funds is at the end of the conclusion; nothing in it mentions a closure.

## Why

Post 1 (r/LETFs, 2026-05-01) listed four buy-and-hold portfolios of capital-efficient funds that, from 1987 to 2026, beat SPY
on CAGR and on maximum drawdown together: B2, T1, B4 (NTSX, GDE, RSST and a duration sleeve) and L1 (NTSX, GDE, KMLM, TLT),
rebalanced yearly with no expense ratios. Post 2 (2026-05-03) answered the critics: monthly rebalancing, expense ratios
as explicit drags, seven anti-overfit gates and a walk-forward check of the weights (the "G8"), and named B4 the best
compromise. The replies left three doubts that this study measures: whether the win is a lucky decade ("all of the gain comes from
2000-2010"), whether a study that picked four winners from a sweep of 14 configurations can be believed on the same
history, and whether the weights are fitted.

Five claims are registered with bars before the first run (`meta.yaml`, family `static-stack-dual-criterion`, six trials: SPY,
B2, T1, B4, L1 and the SSO/GLD/ZROZ mix). This study merges the two posts: Post 1 is the question and Post 2 is the version used for parity.

## Data & method

- **Data**: total-return series of the market store, read through `oq_tools.core.backtest.load_prices` (SPYSIM, IEFSIM, GLDSIM,
  GDESIM, ZROZSIM, TLTSIM, TMFSIM, SSOSIM, KMLMSIM, DBMFSIM, RSSTSIM, CASHX and the real funds NTSX, GDE, RSST, KMLM, ZROZ, TLT, TMF, SSO, GLD).
  KMLMSIM starts on 1987-12-31, which sets the start; the last session every series shares is 2026-11-27.
- **Funds**: each fund is its real series from launch, spliced by returns onto the series that stands for it before: NTSX is the
  proxy of study 003 (0.9 SPYSIM + 0.6 IEFSIM - 0.5 CASHX less 0.20% a year; imported from that study, not copied), GDE is GDESIM,
  KMLM KMLMSIM, ZROZ ZROZSIM, TLT TLTSIM, TMF TMFSIM, SSO SSOSIM and GLD GLDSIM. RSST is the second post's stand-in
  `r(SPYSIM) + r(KMLMSIM) - r(CASHX)` less 0.99% a year.
- **Expense ratios are explicit and registered** (% a year: NTSX 0.20, GDE 0.20, RSST 0.99, KMLM 0.92, ZROZ 0.15, TLT 0.15, TMF
  1.05, SSO 0.89, GLD 0.40, the second post's list). The real fund series already carries its own; the part before launch pays
  the ratio only when its simulated series is the index and not a net-of-cost series, a rule written in `meta.yaml` and applied
  to the overlap before any portfolio was run: pay when the simulation is identical to the fund on the overlap
  (the store already splices it), or when its CAGR exceeds the fund's by at least half the ratio.

| Fund | ER (% a year) | Overlap from | Correlation | CAGR gap (sim − fund) | Identical | Paid before launch (% a year) |
|---|---:|---|---:|---:|---|---:|
| GDE | 0.20 | 2022-03-18 | 0.9936 | -0.08% | no | 0.00 |
| KMLM | 0.92 | 2020-12-03 | 0.9420 | 0.03% | no | 0.00 |
| ZROZ | 0.15 | 2009-11-05 | 0.9998 | 0.01% | no | 0.00 |
| TLT | 0.15 | 2002-07-29 | 1.0000 | -0.00% | yes | 0.15 |
| TMF | 1.05 | 2009-04-17 | 0.9998 | -0.09% | no | 0.00 |
| SSO | 0.89 | 2006-06-22 | 0.9997 | 0.01% | no | 0.00 |
| GLD | 0.40 | 2004-11-19 | 1.0000 | 0.44% | no | 0.40 |

  Two funds pay before launch: TLT (the store's TLTSIM is the real fund from 2002 on, an index before) and GLD (GLDSIM is the
  gold price, 0.44 points a year above the fund). The other simulations already carry costs of the order of the ratio.
- **Portfolios** (weights by fund): B2 = NTSX 30 / GDE 30 / RSST 30 / TMF 10; T1 = NTSX 20 / GDE 35 / RSST 25 / TMF 20; B4 = NTSX 25 /
  GDE 25 / RSST 25 / ZROZ 25; L1 = NTSX 40 / GDE 25 / KMLM 17.5 / TLT 17.5; the popular mix 50/25/25 = SSO 50 / GLD 25 / ZROZ 25; SPY is
  SPYSIM, buy-and-hold, with no expense ratio (it favours SPY by about 0.09% a year). The post's names are crossed: B2 is "Aggressive" in Post 1 and
  "TMF10" in Post 2, T1 is "Balanced" and "gold-heavy"; the weights are the same in both.
- **Rules**: target weights restored at the close of the last session of each month, orders at the close, 5 bps a side
  (`oq_tools.core.sim.simulate`); robustness variants of every portfolio are the same weights with the cost doubled and tripled, one
  session later (D+1), yearly rebalancing (Post 1's) and daily rebalancing.
- **The dual criterion** is strict: a portfolio beats SPY on a window when its CAGR is higher and the maximum drawdown inside the
  window is shallower. By entry date it is counted on every session with a full window of `years × 252` sessions.
- **Walk-forward (the second post's G8)**: `oq_tools.optimization.walk_forward`, objective Maximize Sharpe, a rolling 5-year training window,
  re-optimised every month (about 400 decisions per universe; chosen after timing a re-optimisation on synthetic data, about six
  minutes for the three universes), 5 bps, against the static weights over the same out-of-sample dates (the static path is the walk-forward
  engine's own benchmark: the same calendar and cost). Universes: B4 = {NTSX, GDE, RSST, ZROZ}; B2 and T1 share {NTSX, GDE, RSST, TMF}.
- **Parity version**: the posts' own components (SPYSIM, GDESIM, KMLMSIM, ZROZSIM, IEFSIM, `TLTSIM?L=3&E=1.05` and a negative
  CASHX leg for the financing) through `oq_tools.core.backtest.run`, no trade cost: Post 2 monthly with a drag per portfolio over
  1987-12-30 to 2026-04-29, Post 1 yearly without drag over 1987-12-31 to 2026-04-30.
- **Sharpe** is in excess of CASHX (the program's convention; the reference site's own is the same idea). The posts' walk-forward table uses a
  Sharpe without a risk-free rate, which is also reported. The paired Sharpe test is `oq_tools.validation.bootstrap.sharpe_diff`; a test counts as
  passed when both its Jobson-Korkie-Memmel p and its bootstrap p are below 0.05.
- **Pre-registered bars** (`meta.yaml`, committed before the first run): H1 B4 has a higher CAGR and a shallower maximum drawdown than SPY over the full
  window; H2 all of B2, T1, B4 and L1 do; H3 B4 has the highest Sharpe of the four and a paired Sharpe test against SPY with p < 0.05; H4 B4 beats SPY on both
  criteria in at least 75% of entry dates at 10 and at 20 years; H5 the static Sharpe is at least the walk-forward Sharpe in B4, B2 and T1.

## Results: the dual criterion against SPY

| Portfolio | CAGR | Vol | Sharpe (excess of CASHX) | Sharpe (no risk-free) | Max DD | End × start |
|---|---:|---:|---:|---:|---:|---:|
| SPY | 11.35% | 18.0% | 0.52 | 0.69 | -55.14% | 66 |
| B2 | 13.62% | 16.1% | 0.69 | 0.88 | -36.76% | 144 |
| T1 | 12.99% | 15.9% | 0.66 | 0.85 | -34.65% | 116 |
| B4 | 12.98% | 14.3% | 0.72 | 0.93 | -29.40% | 115 |
| L1 | 11.00% | 11.3% | 0.72 | 0.98 | -25.39% | 58 |
| 50/25/25 | 12.09% | 18.2% | 0.55 | 0.72 | -51.21% | 85 |

| Portfolio | CAGR gap vs SPY (pp) | Max DD gap vs SPY (pp) | Better CAGR | Shallower DD | Both |
|---|---:|---:|---|---|---|
| B2 | +2.27 | +18.38 | yes | yes | yes |
| T1 | +1.64 | +20.50 | yes | yes | yes |
| B4 | +1.63 | +25.74 | yes | yes | yes |
| L1 | -0.35 | +29.75 | no | yes | no |
| 50/25/25 | +0.74 | +3.93 | yes | yes | yes |

![Growth of 1](assets/fig01-equity.png)

![Drawdowns](assets/fig02-drawdowns.png)

![CAGR against maximum drawdown](assets/fig03-cagr-vs-drawdown.png)

B2, T1 and B4 sit up and to the left of SPY, the quadrant that beats it on both criteria; L1 is far to the left (a 25.4% maximum drawdown) but below the
CAGR line. B4 and L1 have the highest Sharpe (0.718 and 0.720); B2 has the highest CAGR (13.62%) and the highest terminal
multiple of the four (144 times the start against SPY's 66).

### Rolling windows

| Portfolio | Window (y) | Mean | Min | 5th pct | P(< 5%) | Windows |
|---|---:|---:|---:|---:|---:|---:|
| SPY | 10 | 10.2% | -4.1% | -0.5% | 15.2% | 7281 |
| SPY | 20 | 8.7% | 4.4% | 6.1% | 0.3% | 4761 |
| B2 | 10 | 13.3% | 3.1% | 7.1% | 1.8% | 7281 |
| B2 | 20 | 12.8% | 9.3% | 10.6% | 0.0% | 4761 |
| T1 | 10 | 13.2% | 4.8% | 8.5% | 0.1% | 7281 |
| T1 | 20 | 13.0% | 9.9% | 11.2% | 0.0% | 4761 |
| B4 | 10 | 12.8% | 4.5% | 7.8% | 0.1% | 7281 |
| B4 | 20 | 12.4% | 9.1% | 10.4% | 0.0% | 4761 |
| L1 | 10 | 10.7% | 4.2% | 7.0% | 0.4% | 7281 |
| L1 | 20 | 10.4% | 8.0% | 8.9% | 0.0% | 4761 |
| 50/25/25 | 10 | 11.7% | -1.7% | 2.7% | 7.8% | 7281 |
| 50/25/25 | 20 | 10.8% | 7.7% | 8.6% | 0.0% | 4761 |

The 5th percentile of the 10-year CAGR is -0.5% for SPY and 7.8% for B4 (7.1%, 8.5% and 7.0% for B2, T1 and L1); no window of 20 years is negative for any of them.

### Stress periods

| Period | SPY | B2 | T1 | B4 | L1 | 50/25/25 |
|---|---:|---:|---:|---:|---:|---:|
| dot-com | -47% | -30% | -22% | -21% | -17% | -44% |
| GFC | -55% | -29% | -21% | -20% | -20% | -51% |
| COVID | -34% | -23% | -18% | -18% | -16% | -30% |
| calendar 2008 | -37% | -12% | -3% | -4% | -8% | -31% |
| calendar 2022 | -18% | -22% | -30% | -21% | -16% | -30% |

The stacks hold up in the 2000-2002 and 2008 bear markets (B4 -21% and -20% against SPY's -47% and -55%). 2022 is the year that hurts: stocks and bonds fell together,
and T1 (-30%) and B2 (-22%) lost more than SPY (-18%), B4 (-21%) slightly more, and only L1 (-16%) less.

## Results: by entry date

| Portfolio | Horizon (y) | Entry dates | Both criteria | CAGR alone | Drawdown alone | Neither | Better CAGR | Shallower DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B2 | 10 | 7281 | 82.7% | 0.0% | 17.3% | 0.0% | 82.7% | 100.0% |
| B2 | 20 | 4761 | 100.0% | 0.0% | 0.0% | 0.0% | 100.0% | 100.0% |
| T1 | 10 | 7281 | 71.1% | 0.0% | 14.7% | 14.2% | 71.1% | 85.8% |
| T1 | 20 | 4761 | 100.0% | 0.0% | 0.0% | 0.0% | 100.0% | 100.0% |
| B4 | 10 | 7281 | 72.5% | 0.0% | 27.5% | 0.0% | 72.5% | 100.0% |
| B4 | 20 | 4761 | 100.0% | 0.0% | 0.0% | 0.0% | 100.0% | 100.0% |
| L1 | 10 | 7281 | 53.3% | 0.0% | 46.7% | 0.0% | 53.3% | 100.0% |
| L1 | 20 | 4761 | 91.6% | 0.0% | 8.4% | 0.0% | 91.6% | 100.0% |
| 50/25/25 | 10 | 7281 | 60.8% | 5.2% | 13.1% | 20.8% | 66.0% | 74.0% |
| 50/25/25 | 20 | 4761 | 100.0% | 0.0% | 0.0% | 0.0% | 100.0% | 100.0% |

![B4 against SPY by entry date](assets/fig05-dual-by-entry.png)

At 20 years B2, T1 and B4 beat SPY on both criteria from every entry date, L1 from 91.6%. At 10 years the drawdown criterion is almost always met (B4 100%, B2 100%, L1 100%, T1 85.8%)
and the CAGR criterion is what fails: B4 wins on CAGR in 72.5% of entry dates, B2 in 82.7%, T1 in 71.1% and L1 in 53.3%. The figure shows where B4 loses: the CAGR gap is
positive for most entries up to 2008, mixed around 2009-2011 and negative for entries from about 2011, the decade after the financial crisis, when SPY compounded at its best. The telltale of study 002 says the same in another form:

| Portfolio | Horizon (y) | Windows | Independent | P(ratio > 1) | Median ratio | p10 ratio | Excess / yr (median) |
|---|---:|---:|---:|---:|---:|---:|---:|
| B2 | 10 | 7029 | 3.8 | 82.1% | 1.29 | 0.96 | 2.6% |
| B2 | 20 | 4509 | 1.9 | 100.0% | 2.16 | 1.66 | 3.9% |
| T1 | 10 | 7029 | 3.8 | 72.4% | 1.28 | 0.84 | 2.5% |
| T1 | 20 | 4509 | 1.9 | 100.0% | 2.31 | 1.52 | 4.3% |
| B4 | 10 | 7029 | 3.8 | 71.5% | 1.28 | 0.83 | 2.5% |
| B4 | 20 | 4509 | 1.9 | 100.0% | 2.05 | 1.34 | 3.7% |
| L1 | 10 | 7029 | 3.8 | 55.2% | 1.03 | 0.71 | 0.3% |
| L1 | 20 | 4509 | 1.9 | 91.2% | 1.46 | 1.01 | 1.9% |
| 50/25/25 | 10 | 7029 | 3.8 | 68.3% | 1.15 | 0.92 | 1.4% |
| 50/25/25 | 20 | 4509 | 1.9 | 100.0% | 1.47 | 1.29 | 1.9% |

![Rolling 10-year CAGR](assets/fig04-rolling-10y-cagr.png)

### Sub-periods and the peaks

| Portfolio | Window | CAGR | Sharpe (excess) | Max DD | Both vs SPY |
|---|---|---:|---:|---:|---|
| SPY | Full window | 11.3% | 0.52 | -55.1% | — |
| SPY | Since 2000-01-03 | 8.1% | 0.40 | -55.1% | — |
| SPY | Since 2010-01-01 | 13.8% | 0.76 | -33.7% | — |
| SPY | To 2026-04-29 (the posts' window) | 11.4% | 0.53 | -55.1% | — |
| SPY | From the 2000-03-24 peak | 8.0% | 0.40 | -55.1% | — |
| SPY | From the 2007-10-09 peak | 10.5% | 0.53 | -55.1% | — |
| B2 | Full window | 13.6% | 0.69 | -36.8% | yes |
| B2 | Since 2000-01-03 | 11.6% | 0.63 | -36.8% | yes |
| B2 | Since 2010-01-01 | 14.6% | 0.86 | -26.2% | yes |
| B2 | To 2026-04-29 (the posts' window) | 14.0% | 0.72 | -36.8% | yes |
| B2 | From the 2000-03-24 peak | 11.5% | 0.63 | -36.8% | yes |
| B2 | From the 2007-10-09 peak | 12.9% | 0.72 | -34.6% | yes |
| T1 | Full window | 13.0% | 0.66 | -34.6% | yes |
| T1 | Since 2000-01-03 | 11.5% | 0.63 | -34.6% | yes |
| T1 | Since 2010-01-01 | 13.5% | 0.79 | -34.6% | no |
| T1 | To 2026-04-29 (the posts' window) | 13.4% | 0.69 | -34.6% | yes |
| T1 | From the 2000-03-24 peak | 11.3% | 0.62 | -34.6% | yes |
| T1 | From the 2007-10-09 peak | 12.2% | 0.68 | -34.6% | yes |
| B4 | Full window | 13.0% | 0.72 | -29.4% | yes |
| B4 | Since 2000-01-03 | 11.0% | 0.66 | -29.4% | yes |
| B4 | Since 2010-01-01 | 12.9% | 0.87 | -25.2% | no |
| B4 | To 2026-04-29 (the posts' window) | 13.3% | 0.74 | -29.4% | yes |
| B4 | From the 2000-03-24 peak | 10.8% | 0.66 | -29.4% | yes |
| B4 | From the 2007-10-09 peak | 11.7% | 0.74 | -27.7% | yes |
| L1 | Full window | 11.0% | 0.72 | -25.4% | no |
| L1 | Since 2000-01-03 | 9.5% | 0.68 | -25.4% | yes |
| L1 | Since 2010-01-01 | 11.1% | 0.89 | -20.5% | no |
| L1 | To 2026-04-29 (the posts' window) | 11.3% | 0.75 | -25.4% | no |
| L1 | From the 2000-03-24 peak | 9.4% | 0.67 | -25.4% | yes |
| L1 | From the 2007-10-09 peak | 10.2% | 0.76 | -25.4% | no |
| 50/25/25 | Full window | 12.1% | 0.55 | -51.2% | yes |
| 50/25/25 | Since 2000-01-03 | 10.1% | 0.51 | -51.2% | yes |
| 50/25/25 | Since 2010-01-01 | 14.8% | 0.81 | -36.8% | no |
| 50/25/25 | To 2026-04-29 (the posts' window) | 12.4% | 0.57 | -51.2% | yes |
| 50/25/25 | From the 2000-03-24 peak | 9.8% | 0.50 | -51.2% | yes |
| 50/25/25 | From the 2007-10-09 peak | 11.7% | 0.61 | -51.2% | yes |

The criticism that the edge is a 2000-2010 effect is half right. Entering at the 2000 or the 2007 peak, B2, T1 and B4 still win on both; since 2000 all three still win by 2.8 to 3.5
points of CAGR, but since 2010 the CAGR gaps are +0.73 (B2), -0.36 (T1), -0.92 (B4) and -2.69 (L1): only B2 beats SPY on both criteria in that period, and what B4 keeps
is the drawdown (8.5 points shallower since 2010). The drawdown criterion is what lasts; the CAGR criterion is what depends on the period.

## Results: monthly against yearly rebalancing

| Portfolio | Post's change (pp) | Parity yearly | Parity monthly | Parity change (pp) | Rebuilt yearly | Rebuilt monthly | Rebuilt change (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|
| B2 | -0.17 | -36.71% | -36.38% | +0.32 | -36.21% | -36.76% | -0.55 |
| T1 | -3.99 | -31.12% | -34.65% | -3.53 | -30.58% | -34.65% | -4.07 |
| B4 | -0.29 | -29.07% | -29.09% | -0.02 | -28.46% | -29.40% | -0.95 |
| L1 | -3.16 | -22.70% | -25.43% | -2.73 | -23.11% | -25.39% | -2.28 |
| 50/25/25 | -10.71 | -40.28% | -50.87% | -10.59 | -40.19% | -51.21% | -11.02 |

The second post's claim reproduces: the SSO/ZROZ/GLD mix loses 10.6 points of drawdown when rebalanced monthly in the parity engine (the post: 10.71) and 11.0 in the
rebuilt version; B4 and B2 hardly change, T1 loses 3.5 (parity) to 4.1 (rebuilt) points and L1 2.7 to 2.3. Rebuilt, the monthly rebalancing makes B4's maximum drawdown 0.95 points deeper and B2's 0.55 deeper, a little
more than the post's 0.29 and 0.17 (and the engine's +0.32 for B2 goes the other way, within the noise of a single drawdown date).

## Results: the RSST stand-in

| RSST stand-in | From | Sessions | Correlation | CAGR RSST | CAGR stand-in | Tracking error (daily) | Tracking error (monthly) |
|---|---|---:|---:|---:|---:|---:|---:|
| kmlm | 2023-09-07 | 810 | 0.8520 | 16.35% | 10.57% | 12.62% | 10.61% |
| dbmf70_kmlm30 | 2023-09-07 | 810 | 0.9293 | 16.35% | 18.11% | 9.04% | 5.78% |
| rsstsim | 2023-09-07 | 810 | 1.0000 | 16.35% | 16.36% | 0.23% | 0.06% |

The RSST that stands in before 2023-09-06 matters for B2, T1 and B4, which hold 25% to 30% of it. The post's stand-in (SPY + KMLM - cash) trails the real fund by 5.8 points
a year since its launch (10.57% against 16.35%) with a correlation of 0.85, a 10.6% monthly tracking error and a 12.6% daily one. The post's alternative from 2000 (SPY + 70% DBMF + 30% KMLM - cash) overshoots by 1.8 points
(a monthly tracking error of 5.8%); the store's own RSSTSIM tracks within 0.01 point. From 2000 on, the three versions give B4 a CAGR of 10.95%, 11.16% and 11.14% and a maximum
drawdown of -29.4%, -29.0% and -30.2% (the post's sensitivity: 11.00% and -29.60%), against SPY's 8.15% and -55.1%: the dual result does not depend on the stand-in. How much
of 1987-1999 depends on it cannot be checked: there is no RSST, and no DBMF, before 2000.

## Results: walk-forward weights (the post's G8)

| Universe | Out-of-sample | Re-optimisations | CAGR static | CAGR walk-forward | Max DD static | Max DD walk-forward | Sharpe static | Sharpe walk-forward | Sharpe no-rf static | Sharpe no-rf walk-forward |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B4 | 1993-01-04 to 2026-11-27 | 407 | 12.72% | 13.16% | -29.39% | -30.62% | 0.737 | 0.653 | 0.912 | 0.797 |
| B2 | 1993-01-04 to 2026-11-27 | 407 | 13.59% | 13.17% | -36.75% | -41.24% | 0.713 | 0.603 | 0.867 | 0.731 |
| T1 | 1993-01-04 to 2026-11-27 | 407 | 13.03% | 13.17% | -34.64% | -41.24% | 0.688 | 0.603 | 0.843 | 0.731 |

| Universe | Fund | Static weight | Walk-forward min | Walk-forward max | Range (pp) |
|---|---|---:|---:|---:|---:|
| B4 | NTSX | 25.0% | 0.0% | 85.5% | 86 |
| B4 | GDE | 25.0% | 0.0% | 91.4% | 91 |
| B4 | RSST | 25.0% | 0.0% | 100.0% | 100 |
| B4 | ZROZ | 25.0% | 0.0% | 100.0% | 100 |
| B2 | NTSX | 30.0% | 0.0% | 89.9% | 90 |
| B2 | GDE | 30.0% | 0.0% | 93.6% | 94 |
| B2 | RSST | 30.0% | 0.0% | 100.0% | 100 |
| B2 | TMF | 10.0% | 0.0% | 100.0% | 100 |
| T1 | NTSX | 20.0% | 0.0% | 89.9% | 90 |
| T1 | GDE | 35.0% | 0.0% | 93.6% | 94 |
| T1 | RSST | 25.0% | 0.0% | 100.0% | 100 |
| T1 | TMF | 20.0% | 0.0% | 100.0% | 100 |

![Walk-forward weights in the B4 universe](assets/fig06-walk-forward-weights.png)

The post's claim holds here, and more strongly: the static Sharpe (excess of CASHX) is above the walk-forward one in the three universes by 0.084 (B4), 0.110 (B2) and 0.084 (T1); without a
risk-free rate the gaps are 0.116, 0.136 and 0.112 (the post: 0.061, 0.062 and 0.029). The walk-forward weights go from 0% to 100% in RSST and ZROZ (and to 86% and 91% in NTSX and GDE): the drift is real,
the gain is not. The walk-forward path does earn a little more CAGR in B4 (13.16% against 12.72%) and in T1 (13.17% against 13.03%) and loses in B2 (13.17% against 13.59%); every walk-forward
path has the deeper drawdown (B4 -30.6% against -29.4%, B2 and T1 -41.2% against -36.8% and -34.6%). B2 and T1 share a universe, so their walk-forward paths are identical and only the static ones differ.

## Verdicts on the pre-registered bars

| Hypothesis | Measured | Result |
|---|---|---|
| H1 B4 beats SPY on CAGR and max drawdown, full window | CAGR +1.63 pp, max drawdown +25.74 pp | pass |
| H2 all four (B2, T1, B4, L1) beat SPY on both | B2 +2.27 / +18.38 pp; T1 +1.64 / +20.50 pp; B4 +1.63 / +25.74 pp; L1 -0.35 / +29.75 pp | fail |
| H3 B4 has the top Sharpe of the four and beats SPY's with p < 0.05 | Sharpe B2 0.691, T1 0.660, B4 0.718, L1 0.720; B4 over SPY +0.197, p = 0.0327 (Jobson-Korkie-Memmel), 0.0400 (bootstrap) | fail |
| H4 B4 beats SPY on both criteria in >= 75% of entry dates at 10 and 20 years | 10y 72.5% of 7281; 20y 100.0% of 4761 | fail |
| H5 static Sharpe >= walk-forward Sharpe in B4, B2 and T1 | B4 0.737 vs 0.653; B2 0.713 vs 0.603; T1 0.688 vs 0.603 | pass |

H1 passes and H5 passes; H2, H3 and H4 fail, each by a small step: L1's CAGR by 0.35 points, B4's rank by 0.002 of Sharpe, B4's 10-year share by 2.5 points. Nothing was adjusted after the
run. The bar on H4 was set at 75% before the result; at 72.5% the stack does not clear it.

## Robustness

| Portfolio | Variant | CAGR | Sharpe (excess) | Max DD | 10y 5th pct | Both vs SPY |
|---|---|---:|---:|---:|---:|---|
| SPY | base | 11.3% | 0.52 | -55.1% | -0.5% | — |
| B2 | base | 13.6% | 0.69 | -36.8% | 7.1% | yes |
| B2 | no_cost | 13.6% | 0.69 | -36.7% | 7.1% | yes |
| B2 | cost_2x | 13.6% | 0.69 | -36.8% | 7.1% | yes |
| B2 | cost_3x | 13.6% | 0.69 | -36.8% | 7.1% | yes |
| B2 | d_plus_1 | 13.7% | 0.70 | -36.8% | 7.2% | yes |
| B2 | yearly_rebalance | 13.9% | 0.71 | -36.2% | 7.5% | yes |
| B2 | daily_rebalance | 13.8% | 0.70 | -37.2% | 7.2% | yes |
| B2 | rsst_kmlm | 11.6% | 0.63 | -36.8% | 8.6% | yes |
| B2 | rsst_dbmf70_kmlm30 | 11.9% | 0.63 | -36.8% | 9.3% | yes |
| B2 | rsst_rsstsim | 11.8% | 0.62 | -38.1% | 9.9% | yes |
| T1 | base | 13.0% | 0.66 | -34.6% | 8.5% | yes |
| T1 | no_cost | 13.0% | 0.66 | -34.6% | 8.5% | yes |
| T1 | cost_2x | 13.0% | 0.66 | -34.7% | 8.4% | yes |
| T1 | cost_3x | 12.9% | 0.66 | -34.7% | 8.4% | yes |
| T1 | d_plus_1 | 13.2% | 0.67 | -34.0% | 8.5% | yes |
| T1 | yearly_rebalance | 13.5% | 0.69 | -30.6% | 9.3% | yes |
| T1 | daily_rebalance | 13.3% | 0.67 | -34.1% | 8.7% | yes |
| T1 | rsst_kmlm | 11.5% | 0.63 | -34.6% | 9.4% | yes |
| T1 | rsst_dbmf70_kmlm30 | 11.7% | 0.63 | -35.6% | 9.6% | yes |
| T1 | rsst_rsstsim | 11.7% | 0.63 | -35.7% | 9.7% | yes |
| B4 | base | 13.0% | 0.72 | -29.4% | 7.8% | yes |
| B4 | no_cost | 13.0% | 0.72 | -29.4% | 7.8% | yes |
| B4 | cost_2x | 13.0% | 0.72 | -29.4% | 7.8% | yes |
| B4 | cost_3x | 12.9% | 0.72 | -29.5% | 7.8% | yes |
| B4 | d_plus_1 | 13.1% | 0.72 | -29.5% | 7.9% | yes |
| B4 | yearly_rebalance | 13.2% | 0.74 | -28.5% | 8.3% | yes |
| B4 | daily_rebalance | 13.2% | 0.73 | -29.9% | 8.0% | yes |
| B4 | rsst_kmlm | 11.0% | 0.66 | -29.4% | 8.8% | yes |
| B4 | rsst_dbmf70_kmlm30 | 11.2% | 0.67 | -29.0% | 9.3% | yes |
| B4 | rsst_rsstsim | 11.1% | 0.66 | -30.2% | 9.7% | yes |
| L1 | base | 11.0% | 0.72 | -25.4% | 7.0% | no |
| L1 | no_cost | 11.0% | 0.72 | -25.4% | 7.0% | no |
| L1 | cost_2x | 11.0% | 0.72 | -25.4% | 7.0% | no |
| L1 | cost_3x | 11.0% | 0.72 | -25.4% | 7.0% | no |
| L1 | d_plus_1 | 11.1% | 0.73 | -25.3% | 7.2% | no |
| L1 | yearly_rebalance | 11.1% | 0.74 | -23.1% | 7.3% | no |
| L1 | daily_rebalance | 11.1% | 0.72 | -25.9% | 7.2% | no |
| 50/25/25 | base | 12.1% | 0.55 | -51.2% | 2.7% | yes |
| 50/25/25 | no_cost | 12.1% | 0.56 | -51.2% | 2.8% | yes |
| 50/25/25 | cost_2x | 12.1% | 0.55 | -51.2% | 2.7% | yes |
| 50/25/25 | cost_3x | 12.0% | 0.55 | -51.3% | 2.7% | yes |
| 50/25/25 | d_plus_1 | 12.3% | 0.57 | -50.0% | 3.0% | yes |
| 50/25/25 | yearly_rebalance | 12.8% | 0.60 | -40.2% | 5.1% | yes |
| 50/25/25 | daily_rebalance | 12.7% | 0.58 | -48.8% | 3.8% | yes |

The cost variants hardly move anything (monthly rebalancing of four funds is cheap: tripling the 5 bps changes the CAGR by 0.1 point at most), D+1 adds 0.1 to 0.25 points of CAGR (a one-day shift of the calendar, not a signal), and yearly rebalancing is slightly better for every portfolio (B4 13.18% and -28.5%; the mix 12.8% and -40.2% against 12.1% and -51.2% monthly). The three RSST stand-ins
are measured over 2000-2026 (their common window) and every B2, T1 and B4 variant still beats SPY on both criteria there.

| Portfolio | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | Required 5 |
|---|---|---|---|---|---|---|---|---|
| SPY | pass | pass | pass | pass | pass | pass | fail | pass |
| B2 | pass | pass | pass | pass | pass | pass | fail | pass |
| T1 | pass | pass | pass | pass | pass | fail | fail | pass |
| B4 | pass | pass | pass | pass | pass | pass | fail | pass |
| L1 | pass | pass | pass | pass | pass | pass | fail | pass |
| 50/25/25 | pass | pass | pass | pass | pass | fail | fail | pass |

| Portfolio | DSR p (n = 6, the ledger) | DSR p (n = 21, the author's sweep) |
|---|---:|---:|
| B2 | 0.000 | 0.000 |
| T1 | 0.000 | 0.000 |
| B4 | 0.000 | 0.000 |
| L1 | 0.000 | 0.000 |

The five required gates pass for every portfolio and for SPY, so the battery does not separate them: the PBO is 0.001 for all six because it is computed on six configurations that
share most of their returns (a six-column matrix is a weak PBO), and the deflated Sharpe has p below 0.001 at n = 6 and at n = 21 (the 14 configurations of the author's sweep, 5 international variants,
SPY and the mix) because a record of 39 years with a Sharpe above 0.7 is very long. The monitoring gates fail for the portfolios that lost money in the last
three months (all six, -5% for SPY and -9% to -12% for the others) and, over the last 12 months, for T1 (-3.4%) and the mix (-0.7%). The last 12 months matter: B4 returned 0.5% against SPY's 8.4%.

## What changed vs the original post

The posts' own numbers against the parity run (the posts' components through the engine) and the rebuilt version over the same window (to 2026-04-29, one day before Post 1's end):

| Post | Portfolio | Metric | Post's number | Parity | Within | Rebuilt (same window) | Rebuilt to 2026-11-27 |
|---|---|---|---|---|---|---|---|
| #57 | SPY | CAGR | 11.37% | 11.33% | yes | 11.45% | 11.35% |
| #57 | SPY | Max DD | -55.20% | -55.20% | yes | -55.14% | -55.14% |
| #57 | SPY | Sharpe (excess) | 0.52 | 0.52 | yes | 0.53 | 0.52 |
| #57 | B2 | CAGR | 13.89% | 13.86% | yes | 14.01% | 13.62% |
| #57 | B2 | Max DD | -36.38% | -36.38% | yes | -36.76% | -36.76% |
| #57 | B2 | Sharpe (excess) | 0.72 | 0.72 | yes | 0.72 | 0.69 |
| #57 | T1 | CAGR | 13.34% | 13.31% | yes | 13.44% | 12.99% |
| #57 | T1 | Max DD | -34.65% | -34.65% | yes | -34.65% | -34.65% |
| #57 | T1 | Sharpe (excess) | 0.69 | 0.69 | yes | 0.69 | 0.66 |
| #57 | B4 | CAGR | 13.31% | 13.16% | yes | 13.32% | 12.98% |
| #57 | B4 | Max DD | -28.94% | -29.09% | yes | -29.40% | -29.40% |
| #57 | B4 | Sharpe (excess) | 0.74 | 0.74 | yes | 0.74 | 0.72 |
| #57 | L1 | CAGR | 11.06% | 11.03% | yes | 11.32% | 11.00% |
| #57 | L1 | Max DD | -25.43% | -25.43% | yes | -25.39% | -25.39% |
| #57 | L1 | Sharpe (excess) | 0.73 | 0.73 | yes | 0.75 | 0.72 |
| #57 | 50/25/25 | Max DD | -50.55% | -50.87% | yes | -51.21% | -51.21% |
| #58 | SPY | CAGR | 11.48% | 11.48% | yes | 11.45% | 11.35% |
| #58 | SPY | Max DD | -55.14% | -55.14% | yes | -55.14% | -55.14% |
| #58 | SPY | Sharpe (excess) | 0.53 | 0.53 | yes | 0.53 | 0.52 |
| #58 | B2 | CAGR | 14.61% | 14.61% | yes | 14.01% | 13.62% |
| #58 | B2 | Max DD | -36.21% | -36.20% | yes | -36.76% | -36.76% |
| #58 | B2 | Sharpe (excess) | 0.77 | 0.77 | yes | 0.72 | 0.69 |
| #58 | T1 | CAGR | 14.19% | 14.20% | yes | 13.44% | 12.99% |
| #58 | T1 | Max DD | -30.66% | -30.64% | yes | -34.65% | -34.65% |
| #58 | T1 | Sharpe (excess) | 0.74 | 0.74 | yes | 0.69 | 0.66 |
| #58 | B4 | CAGR | 13.96% | 13.82% | yes | 13.32% | 12.98% |
| #58 | B4 | Max DD | -28.65% | -28.67% | yes | -29.40% | -29.40% |
| #58 | B4 | Sharpe (excess) | 0.80 | 0.79 | yes | 0.74 | 0.72 |
| #58 | L1 | CAGR | 11.56% | 11.56% | yes | 11.32% | 11.00% |
| #58 | L1 | Max DD | -22.27% | -22.27% | yes | -25.39% | -25.39% |
| #58 | L1 | Sharpe (excess) | 0.78 | 0.78 | yes | 0.75 | 0.72 |
| #58 | 50/25/25 | CAGR | 13.47% | 13.35% | yes | 12.44% | 12.09% |
| #58 | 50/25/25 | Max DD | -39.84% | -40.01% | yes | -51.21% | -51.21% |
| #58 | 50/25/25 | Sharpe (excess) | 0.64 | 0.63 | yes | 0.57 | 0.55 |

| Difference | Post | Here | Why |
|---|---|---|---|
| Rebalancing | yearly (Post 1), monthly (Post 2) | monthly, with yearly and daily as variants | Post 2's cadence; the change in drawdown is reproduced above |
| Expense ratios | none (Post 1), a drag per portfolio (Post 2) | one per fund, paid by the series before launch only when the simulation is an index | explicit, and the real fund series already carries its own |
| Trade cost | none | 5 bps a side | the program's convention |
| Window | 1987-12-30 to 2026-04-29 (Post 2) | 1987-12-31 to 2026-11-27 | the last session of the store; the same start day of KMLMSIM |
| RSST before launch | SPY + KMLM - cash | the same, with the post's 70/30 DBMF/KMLM version and RSSTSIM as variants | the post's long-window choice, kept as the base |
| B2 and T1 names | "Aggressive"/"Balanced" (Post 1), "TMF10"/"gold-heavy" (Post 2) | B2 and T1 by weights | the weights are the same |
| Gates | PBO, DSR, walk-forward, OOS 70/30, forward stress, bootstrap, cross-library with the post's thresholds | the program's seven (`oq_tools.validation.gates`) with its thresholds | the program's own battery, not a re-run of the post's |
| G8 | max-Sharpe on rolling 5-year windows, SLSQP | the engine's search of `oq_tools.optimization`, same objective and window, monthly, 5 bps | the post's solver is not available; the comparison is on excess Sharpe |
| Portfolios not rebuilt | B1, B3, B5, T2, T3, L2, M1-M4, LRS, SSO and UPRO buy-and-hold, G3 (TQQQ/SMA), G4 (international: RSSBSIM is not in the store) | not reproduced | the weights are not published in full, or another family of questions |

The posts' numbers reproduce closely. In Post 2's parity (monthly, with drags), all 16 cells printed are within the registered tolerance; B4's maximum drawdown is -29.09% against the post's -28.94%. In Post 1's (yearly, no drag) all 18 are. The rebuilt numbers
sit near Post 2's, not Post 1's: B4's CAGR is 13.32% rebuilt against 13.31% in Post 2 and 13.96% in Post 1. What moved the first post's numbers to the second's is the expense ratio (and the monthly cadence for T1, L1 and the mix), not a change of weights. The post's
sensitivity (SPY + 70% DBMF + 30% KMLM - cash from 2000: B4 11.00%, -29.60%, 0.671) is reproduced as 11.16%, -29.0% and 0.667. The post's walk-forward table gives static Sharpes (no risk-free rate) of 0.940, 0.886 and 0.853 against 0.879, 0.824 and 0.824; here, over 1993-2026
and with the engine's own optimiser, 0.912, 0.867 and 0.843 against 0.797, 0.731 and 0.731: the same direction, a wider gap.

## Conclusion / what I'd run

- **B4 holds as the candidate, with the caveat of the period.** NTSX 25 / GDE 25 / RSST 25 / ZROZ 25, rebalanced monthly (or yearly: the cadence barely matters for B4), beat SPY on both
  criteria over the whole window and from every 20-year entry date, with a drawdown about half of SPY's and the best 10-year floor of the stacks except T1. It is not the best Sharpe (L1 is a hair above) and it does not beat SPY on CAGR
  since 2010, nor in a quarter of the 10-year windows (the late ones).
- **The first post's quadrant is not four winners but three**: L1 gives up CAGR for the lowest drawdown. If the criterion is a smooth ride, L1 is the one; if it is "beat SPY on both",
  it is not.
- **Static weights are the right default**: the walk-forward optimisation loses to them in all three universes.
- The evidence is a history, not a forecast: the portfolios were picked from a sweep of 14 configurations on this same history (below), three of the four funds are 3 to 8 years old and RSST's past is a stand-in.

Fund due diligence (Rule 6) for the funds of B4, read on 2026-12-08 on the issuers' pages (less than a month before this report); none of the pages mentions closure:

- **NTSX**, WisdomTree U.S. Efficient Core Fund: net expense ratio 0.20% (0.22% with acquired fund fees), total assets about $1.29 billion, inception 2018-08-02; large-cap U.S. equities plus U.S. Treasury futures. Source: wisdomtree.com fund page, as of 2026-12-07.
- **GDE**, WisdomTree Efficient Gold Plus Equity Strategy Fund: net expense ratio 0.20%, total assets about $355 million, inception 2022-03-17; gold futures and U.S. large-cap equities. Source: wisdomtree.com fund page, as of 2026-12-07. A distribution is a taxable event in a taxable account (study 003 noted $8.58 a share, ex-date 2026-10-27).
- **RSST**, Return Stacked U.S. Stocks & Managed Futures ETF: net and gross expense ratio 0.99%, total net assets $536.30 million (2026-12-04; $577.64 million on 2026-09-30 on the fund page), inception 2023-09-05; designed to give $1 of large-cap U.S. equity and $1 of a managed futures strategy for each $1 invested. The issuer's page of the fund estimates a year-end capital-gains distribution of about 7% of NAV (ex-date 2026-12-29), which matters in a taxable account. Source: returnstackedetfs.com, home page (as of 2026-12-04) and fund page (as of 2026-09-30).
- **ZROZ**, PIMCO 25+ Year Zero Coupon U.S. Treasury Index ETF: gross expense ratio 0.15% (effective 2026-10-30; the page shows no net ratio), total net assets about $1.92 billion, inception 2009-10-30, effective duration 27.1 years; tracks the ICE BofA Long U.S. Treasury Principal STRIPS Index. Source: pimco.com fund page, 2026-12-04.

## Caveats

- **Selection.** B2, T1, B4 and L1 are the winners of the author's sweep of 14 configurations, plus 5 international variants seen before; the ledger counts the six this study looks at, as study 003 does, and the deflated Sharpe at n = 21 gives the same
  p below 0.001, but its p-value does not account for the selection on the same history. The history is also the one the weights were chosen on: the results are in-sample as to the weights.
- **RSST** before 2023-09-06 is a stand-in that tracks the real fund badly (10.6% monthly tracking error, a CAGR 5.8 points below it since launch); the three versions agree from 2000, nothing can be said about 1987-1999.
  RSST is 25% of B4 and 30% of B2.
- **The window has no 1980-82** (KMLMSIM starts on 1987-12-31), when gold and long Treasuries were poor; a commenter noted it. The 1987 crash is also outside it.
- **Young funds**: NTSX (2018), GDE (2022) and RSST (2023) are three to eight years old; before them the series are simulations.
- **SPY has no expense ratio** here (about 0.09% a year in favour of SPY); taxes are not modelled (the posts assume a tax-free account for static portfolios, and distributions of the stacked funds are taxable in a taxable account).
- **The paired tests and gates** treat volatility as the risk; the PBO has six columns and the deflated Sharpe's p is 0.000, which only says the record is long.
- **Not rebuilt**: B1, B3, B5, T2, T3, L2, M1-M4, LRS, SSO and UPRO buy-and-hold, G3 and G4 (RSSBSIM is not in the store). TMF (B2, T1), TLT and KMLM (L1) appear only as historical series; none is recommended, so none has a fund due diligence.
- The reference site could not be queried (its API spends credits): the posts' numbers are read from their tables and images, and the parity version is the site's formula as the program implements it.

## Reproduce

```bash
uv run python studies/005-beat-spy-static-stacks/src/run.py      # about four minutes: the walk-forward is the long part
uv run pytest -p no:cacheprovider studies/005-beat-spy-static-stacks/tests
```

## References

- The posts, "Anyone got a portfolio that beats SPY on both CAGR and max DD? Here's my best shot" (r/LETFs, 2026-05-01) and "Deep dive: a 38-year static stack that beat SPY on CAGR and max drawdown, stress-tested" (r/LETFs, 2026-05-03).
- Study 003 (`studies/003-ntsx-gde-shootout`, NTSX proxy and splice), study 004 (`studies/004-leveraged-vt`), study 002 (`oq_tools.core.relative`) and `oq_tools.validation`, `oq_tools.optimization.walk_forward` (this repository).
- WisdomTree, NTSX and GDE fund pages (2026-12-07); Return Stacked ETFs, RSST (2026-12-04); PIMCO, ZROZ (2026-12-04).
- D. Bailey and M. Lopez de Prado, "The Deflated Sharpe Ratio" (2014); V. DeMiguel, L. Garlappi and R. Uppal, "Optimal Versus Naive Diversification" (2009), cited by the post for G8.
