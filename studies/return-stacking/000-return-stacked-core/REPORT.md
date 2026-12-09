---
title: "The GDE/RSST dial, why NTSX drops, the 35/40/25 core and what account margin does to a 1.7x portfolio, 2000-2026"
slug: return-stacking/000-return-stacked-core
date: 2026-12-08
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1u8ipif/returnstacked_core_the_trendgold_dial_rsst_vs_gde/
  id: 1u8ipif
  date: 2026-06-17
  also: {url: "https://www.reddit.com/r/LETFs/comments/1u2pxh5/the_best_static_leveraged_portfolio_for_the_long/", id: 1u2pxh5, date: 2026-06-11}
series: return-stacking
asset_class: [us-equity, treasuries, gold, managed-futures]
topics: [return-stacking, static-allocation, margin, drawdown, simplex]
related: [static-leverage/002-beat-spy-static-stacks, static-leverage/000-ntsx-gde-shootout, static-leverage/001-leveraged-vt]
---

# The GDE/RSST dial, why NTSX drops, the 35/40/25 core and what account margin does to a 1.7x portfolio, 2000-2026

**TL;DR**

- The core beats SPY, the dial holds as a dial and margin lowers Sharpe at every step; the registered plateau reading, the NTSX ranking and the margin call do not hold as the posts say. Over 2000-01-03 to 2026-11-27 the 35/40/25 core (GDE 35 / RSST 40 / ZROZ 25) has a CAGR of 12.19% against SPY's 8.15% (+4.04 points) and a maximum drawdown of -31.5% against -55.1% (23.6 points shallower); the paired Sharpe difference is +0.269 with a one-sided p of 0.0260 (Jobson-Korkie-Memmel) and 0.0243 (bootstrap). H3 passes only on that one-sided reading, the tool's: the two-sided Jobson-Korkie-Memmel p is 0.052, and only the bootstrap interval of the difference (0.002 to 0.536) excludes zero.
- The dial is a smooth trade in the base window (H1 passes): from GH (GDE 50 / RSST 25 / ZROZ 25) to BAL to MF (GDE 25 / RSST 50 / ZROZ 25) the CAGR falls from 12.63% to 12.27% to 11.86% and the maximum drawdown from -33.7% to -31.9% to -30.2%; the Calmar ratio rises a little toward MF (0.375, 0.385, 0.392; range 0.017, inside the 0.05 bar), and from 1987 the CAGR order inverts (MF 14.30%, GH 13.30%). NTSX does not leave on Sharpe (H2 fails): NTSX4 (RSST 25 / NTSX 25 / GDE 25 / ZROZ 25) has 0.659 against MF's 0.653, and MF is higher in only 2 of the 8 entry dates (the bar was 6; the post said MF's was higher); NTSX4 gives up 0.72 points of CAGR for the same drawdown.
- The plateau by entry date fails the registered bar (H4 fails): with Sharpe in excess of CASHX, the registered reading, the core is within 95% of the best of the 231 nodes of the 5% simplex at 6 of 8 entry dates (0.933 and 0.943 of the best at 2012-01-03 and 2014-01-02, when the best node has no ZROZ). A diagnostic added after that first reading, not registered and moving no verdict, shows that with the post's own convention, no risk-free rate, the core is inside at all 8 (0.965 and 0.976 at those two dates), on the rebuilt series and on the post's proxies. Over the whole window the best node is GDE 45 / RSST 25 / ZROZ 30, the post's argmax.
- Account margin on top of the embedded 1.65x to 1.70x lowers the Sharpe at every step from 1x to 2x for the three mixes (H5 passes: GH 0.682 to 0.630) while the CAGR rises to 19.2% and the maximum drawdown deepens to -59.0% at 2x (3.30x of gross exposure). The margin call does not happen where the post's formula puts it (H6 fails): with a monthly reset the worst fall of a mix inside a month is 21.6% (GH) and a 1.5x account with a 50% requirement is called after 33.3%; only 1.75x with 50% is called (2008-10, all three mixes), and 2x with 50% on the first day.
- The gates do not separate these portfolios: every one, SPY included, fails the required PBO (0.540 over the 231 nodes) and the deflated Sharpe (p 0.090 to 0.124 at n = 254, which counts this study's 248 configurations and six rejected ones of the legacy work; SPY 0.592), a floor, since the legacy optimiser that chose 35/40/25 is not in the ledger. RSST before its launch is RSSTSIM, an equity plus managed-futures series (R2 0.874 on SPY, DBMF and KMLM) about 1% a year below the post's formula; its construction is measured below. Fund due diligence for GDE, RSST and ZROZ is at the end of the conclusion; nothing in it mentions a closure.

## Why

Post 44 (r/LETFs, 2026-06-11) argued that the best static leveraged portfolio is three return-stacked and duration funds: gold stacked on equity (GDE), managed futures stacked on equity (RSST) and long zero-coupon Treasuries (ZROZ), at GDE 35 / RSST 40 / ZROZ 25, and showed it on a simplex of weights, with the claim that the choice sits on a plateau and survives eight entry dates. Post 43 (2026-06-17) turned the idea into a dial (ZROZ fixed at 25%, the other 75% slid from gold to trend), explained why a fourth fund, NTSX, is skipped, and asked what a broker's margin does to a portfolio whose funds already carry about 1.7 times of exposure. The replies doubted the weights (overfit) and the decade (gold and long Treasuries had a good one), and one asked what happens to the stack with real margin.

Six claims are registered with bars before the first run (`meta.yaml`, family `return-stacked-core-dial`, 248 trials of this study plus six rejected configurations of the legacy work, 254 in the family): H1 the dial, H2 NTSX goes out, H3 the core beats SPY, H4 the plateau by entry date, H5 margin lowers Sharpe, H6 the margin call. This study merges the two posts. It builds on study static-leverage/002 (the same funds and the RSST problem), static-leverage/000 (NTSX proxy, splice) and static-leverage/001 (leverage and financing).

## Data & method

- **Data**: total-return series of the market store, read through `oq_tools.core.backtest.load_prices` (SPYSIM, IEFSIM, GLDSIM, GDESIM, ZROZSIM, TMFSIM, SSOSIM, UPROSIM, KMLMSIM, DBMFSIM, RSSTSIM, CASHX, EFFRX and the real funds NTSX, GDE, RSST, ZROZ). RSSTSIM and DBMFSIM start on 1999-12-31 and 2000-01-03, which sets the start at 2000-01-03; the last session every series shares is 2026-11-27.
- **Funds**: each fund is its real series from launch, spliced by returns onto the series that stands for it before: GDE is GDESIM, ZROZ is ZROZSIM, NTSX is the proxy of study static-leverage/000 (0.9 SPYSIM + 0.6 IEFSIM - 0.5 CASHX less 0.20% a year; there is no NTSXSIM; imported from that study, not copied) and RSST is RSSTSIM until its launch on 2023-09-06. SPY is SPYSIM, buy-and-hold, with no expense ratio (it favours SPY by about 0.09% a year). Expense ratios follow study static-leverage/002's registered rule (the part before launch pays the ratio only when its simulation is the index itself, or leads the fund by at least half the ratio); measured on the overlap, before any portfolio was run:

| Fund | ER (% a year) | Overlap from | Correlation | CAGR gap (sim − fund) | Identical | Paid before launch (% a year) |
|---|---:|---|---:|---:|---|---:|
| GDE | 0.20 | 2022-03-18 | 0.9936 | -0.08% | no | 0.00 |
| ZROZ | 0.15 | 2009-11-05 | 0.9998 | 0.01% | no | 0.00 |

  GDE and ZROZ pay nothing before launch (their simulations already run at the cost of the fund); NTSX's proxy pays its 0.20%; RSSTSIM pays nothing extra.
- **What RSSTSIM is** (its construction is checked here): a regression of its daily return plus cash on SPYSIM, DBMFSIM and KMLMSIM in excess of cash, from 2000-01-04 to the day before the launch, with no intercept and no lag (a lag of one day in either direction gives a correlation of -0.05 to -0.08):

| Measure | Value |
|---|---|
| Betas on SPYSIM / DBMFSIM / KMLMSIM (excess of cash) | 1.004 / 0.732 / 0.251 |
| R2 of the regression (all three legs) | 0.874 |
| R2 of the managed-futures part alone | 0.62 |
| Correlation with the post's raw formula (lag -1 / 0 / +1) | -0.076 / 0.935 / -0.048 |
| Mean residual against the raw formula (% a year) | -0.98 |
| Mean residual against the formula less 2% a year (% a year) | +1.02 |
| Daily standard deviation of the residual (raw formula) | 0.52% |
| CAGR RSSTSIM / SPYSIM, 2000-01-04 to 2023-09-05 | 11.06% / 6.91% |

  RSSTSIM is a stack of equity and managed futures at about 70/30 DBMF/KMLM on cash, that is, the post's raw formula `SPY + 0.7 DBMF + 0.3 KMLM - cash`, but about 1 point a year below it (close to the fund's 0.99% ratio) and with a daily residual of 0.52% that the formula does not explain (the correlation with the formula is 0.935, and R2 is 0.874; the managed-futures part alone explains 0.62). The post's own formula charges 2% a year on top of cash; RSSTSIM sits 1.02 points above that version, so the post's proxy is the more pessimistic of the two. From launch RSSTSIM is the real RSST (study static-leverage/002). Against the real fund since 2023-09-07:

| RSST stand-in | From | Sessions | Correlation | CAGR RSST | CAGR stand-in | Tracking error (daily) | Tracking error (monthly) |
|---|---|---:|---:|---:|---:|---:|---:|
| rsstsim | 2023-09-07 | 810 | 1.0000 | 16.35% | 16.36% | 0.23% | 0.06% |
| post_formula | 2023-09-07 | 810 | 0.9293 | 16.35% | 16.93% | 9.04% | 5.78% |
| kmlm | 2023-09-07 | 810 | 0.8520 | 16.35% | 10.57% | 12.62% | 10.61% |
| rsstsim_er | 2023-09-07 | 810 | 1.0000 | 16.35% | 15.21% | 0.23% | 0.06% |

- **Portfolios** (weights by fund): GH = GDE 50 / RSST 25 / ZROZ 25; BAL = 37.5 / 37.5 / 25; MF = 25 / 50 / 25 (the dial); CORE = GDE 35 / RSST 40 / ZROZ 25; ARGMAX = 45 / 25 / 30 (the post's best node); NTSX4 = RSST 25 / NTSX 25 / GDE 25 / ZROZ 25; two ablations of post 44, NO_ZROZ (the core without ZROZ, renormalised) and EW (a third each); and SPY. The embedded gross exposure of each fund is GDE 1.8, RSST 2.0, NTSX 1.5, ZROZ 1.0, so GH carries 1.65x, MF 1.70x and NTSX4 1.575x. Weights are restored at the close of the last session of each month, orders at the close, 5 bps a side (`oq_tools.core.sim.simulate`); robustness variants are the same weights with the cost doubled and tripled, one session later (D+1), yearly and daily rebalancing.
- **The simplex**: the 231 GDE / RSST / ZROZ weights in steps of 5% that sum to 100%, each simulated from the base start and from each of 8 entry dates (2000-01-04, 2002-01-02, 2004-01-02, 2006-01-03, 2008-01-02, 2010-01-04, 2012-01-03, 2014-01-02) to the end; the plateau is the set of nodes with a Sharpe (in excess of CASHX) of at least 95% of the best at that date.
- **Account margin**: on the unlevered equity curve of a mix (already with its 5 bps), an account at leverage L holds L times its equity in the mix and borrows (L - 1) times; the loan grows at CASHX plus 2% a year (the post's model; the variant is EFFRX plus 1.5%, the retail spread the post cites); leverage is restored to L at the close of the last session of each month and the traded value pays 5 bps (the post's model), or never (the loan taken once and held, descriptive). The account is called at the first close where equity over assets is below the maintenance requirement (25%, 30% or 50%), checked daily at the close (intraday is not modelled); on a call it sells everything, keeps what is left and follows the mix at 1x to the end. The post's formula for the fall that calls a freshly reset account is (1 - mL) / (L(1 - m)).
- **The dual criterion** is strict: a portfolio beats SPY on a window when its CAGR is higher and the maximum drawdown inside the window is shallower.
- **Sharpe** is in excess of CASHX (the program's convention); the posts' own Sharpe has no risk-free rate, which is also reported. The paired test is `oq_tools.validation.bootstrap.sharpe_diff`; it counts as passed when both its Jobson-Korkie-Memmel p and its bootstrap p are below 0.05 (both one-sided: the registration said "p < 0.05" without the side).
- **Power** (`oq_tools.validation.power`: the table's cell at or below the request, 20 years, Sharpe 0.5, n 1000, for a family of 254): 0.005, the chance that a strategy with a true Sharpe of 0.5 passes the five required gates. They are a weak filter at this n and the study does not lean on them.

## Results: the six bars

| Hypothesis | Measured | Result |
|---|---|---|
| H1 the dial: CAGR down, drawdown shallower at each step GH → BAL → MF, Calmar range <= 0.05 | CAGR 12.63% → 12.27% → 11.86%; max DD -33.7% → -31.9% → -30.2%; Calmar range 0.017 | pass |
| H2 NTSX4 below MF on CAGR and Sharpe, drawdown not shallower by more than 1 pp, MF's Sharpe higher in >= 6 of 8 entry dates | CAGR 11.14% vs 11.86%; Sharpe 0.659 vs 0.653; max DD -30.2% vs -30.2%; MF higher in 2 of 8 | fail |
| H3 CORE beats SPY on CAGR and max drawdown and the paired Sharpe test has p < 0.05 | CAGR +4.04 pp, max DD +23.62 pp; Sharpe diff +0.269, p = 0.0260 (Jobson-Korkie-Memmel), 0.0243 (bootstrap) | pass |
| H4 CORE within 95% of the best simplex Sharpe at all 8 entry dates | in the plateau at 6 of 8 | fail |
| H5 Sharpe falls at every step of account leverage 1 → 2 | GH 0.682 → 0.660 → 0.646 → 0.636 → 0.630; BAL 0.675 → 0.652 → 0.638 → 0.628 → 0.622; MF 0.653 → 0.631 → 0.617 → 0.608 → 0.602 | pass |
| H6 monthly-reset account called at 1.5x / 50% and 1.75x / 25% in all three mixes, not at 1.25x | called at 1.5x/50%: 0 of 3; 1.75x/25%: 0 of 3; 1.25x: 0 of 3 at 25%, 0 of 3 at 30%, 0 of 3 at 50% | fail |

The three that fail are claims about stability (the plateau by entry date, which holds in the post's Sharpe convention but not in the registered one; a call that needs a deep fall inside a month) or about a ranking that the post's own table showed as a near tie (NTSX4 against MF). They are reported as measured; no bar was moved.

## Results: the dial

| Mix | Weights | Gross | CAGR | Max DD | Calmar | Sharpe (excess) |
|---|---|---:|---:|---:|---:|---:|
| GH | GDE 50 / RSST 25 / ZROZ 25 | 1.650x | 12.63% | -33.66% | 0.375 | 0.682 |
| BAL | GDE 37.5 / RSST 37.5 / ZROZ 25 | 1.675x | 12.27% | -31.88% | 0.385 | 0.675 |
| MF | GDE 25 / RSST 50 / ZROZ 25 | 1.700x | 11.86% | -30.24% | 0.392 | 0.653 |

![Growth of 1](assets/fig01-dial-equity.png)

![Drawdowns](assets/fig07-underwater.png)

Each step from GH to BAL to MF takes 0.36 to 0.41 points of CAGR and buys 1.6 to 1.8 points of drawdown; the Calmar ratio improves slightly (0.375, 0.385, 0.392), so the dial is closer to a free trade of CAGR for drawdown than to a pure risk dial, but the Sharpe falls (0.682, 0.675, 0.653): in this window the gold end of the dial has the higher Sharpe. The embedded gross exposure moves the other way, from 1.65x to 1.70x (RSST carries 2.0x, GDE 1.8x). The direction is a property of the window: from 1987-12-31 (the long window in Robustness) the CAGR order inverts, with MF at 14.30%, BAL 13.83% and GH 13.30% for the same drawdown ordering. All nine portfolios:

| Portfolio | Gross | CAGR | Vol | Sharpe (excess of CASHX) | Sharpe (no risk-free) | Max DD | Calmar | End × start |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GH | 1.65x | 12.63% | 16.6% | 0.68 | 0.80 | -33.66% | 0.375 | 24.5 |
| BAL | 1.68x | 12.27% | 16.3% | 0.67 | 0.79 | -31.88% | 0.385 | 22.5 |
| MF | 1.70x | 11.86% | 16.2% | 0.65 | 0.77 | -30.24% | 0.392 | 20.4 |
| CORE | 1.68x | 12.19% | 16.2% | 0.67 | 0.79 | -31.52% | 0.387 | 22.1 |
| ARGMAX | 1.61x | 12.22% | 15.8% | 0.69 | 0.81 | -30.16% | 0.405 | 22.2 |
| NTSX4 | 1.57x | 11.14% | 14.7% | 0.66 | 0.79 | -30.15% | 0.369 | 17.1 |
| NO_ZROZ | 1.91x | 13.52% | 21.6% | 0.61 | 0.70 | -46.04% | 0.294 | 30.3 |
| EW | 1.60x | 11.70% | 15.2% | 0.68 | 0.81 | -26.70% | 0.438 | 19.6 |
| SPY | 1.00x | 8.15% | 19.3% | 0.40 | 0.50 | -55.14% | 0.148 | 8.2 |

![CAGR against maximum drawdown](assets/fig02-cagr-vs-drawdown.png)

## Results: why NTSX goes out

| Portfolio | Weights | Gross | CAGR | Max DD | Calmar | Sharpe (excess) |
|---|---|---:|---:|---:|---:|---:|
| MF | GDE 25 / RSST 50 / ZROZ 25 | 1.700x | 11.86% | -30.24% | 0.392 | 0.653 |
| NTSX4 | RSST 25 / NTSX 25 / GDE 25 / ZROZ 25 | 1.575x | 11.14% | -30.15% | 0.369 | 0.659 |

NTSX4 replaces a quarter of GDE and RSST by NTSX (equity plus intermediate Treasuries at 1.5x): the drawdown does not change (-30.15% against -30.24%), the CAGR is 0.72 points lower and the Calmar falls from 0.392 to 0.369, but the Sharpe is slightly higher (0.659 against 0.653) because the volatility is lower (14.7% against 16.2%). By entry date:

| Entry date | Sharpe MF | Sharpe NTSX4 | MF higher |
|---|---:|---:|---|
| 2000-01-04 | 0.664 | 0.668 | no |
| 2002-01-02 | 0.740 | 0.745 | no |
| 2004-01-02 | 0.714 | 0.730 | no |
| 2006-01-03 | 0.710 | 0.717 | no |
| 2008-01-02 | 0.704 | 0.709 | no |
| 2010-01-04 | 0.823 | 0.845 | no |
| 2012-01-03 | 0.765 | 0.755 | yes |
| 2014-01-02 | 0.761 | 0.743 | yes |

MF has the higher Sharpe only from the 2012 and 2014 entries. So the case for leaving NTSX out is a case about CAGR per unit of drawdown and about concentration (a fund that duplicates the equity leg that GDE and RSST already carry), not about Sharpe, and the registered bar (MF ahead in 6 of 8) is not met. The post's own table has MF ahead by 0.003 (0.819 against 0.816, Sharpe with no risk-free rate); the parity run on its proxies has NTSX4 ahead (0.835 against 0.826), as the rebuilt series do, so the post's ranking by Sharpe does not reproduce, only the near tie.

## Results: the core against SPY

| Portfolio | CAGR gap vs SPY (pp) | Max DD gap vs SPY (pp) | Better CAGR | Shallower DD | Both |
|---|---:|---:|---|---|---|
| GH | +4.48 | +21.48 | yes | yes | yes |
| BAL | +4.12 | +23.26 | yes | yes | yes |
| MF | +3.71 | +24.90 | yes | yes | yes |
| CORE | +4.04 | +23.62 | yes | yes | yes |
| ARGMAX | +4.08 | +24.99 | yes | yes | yes |
| NTSX4 | +2.99 | +24.99 | yes | yes | yes |
| NO_ZROZ | +5.38 | +9.10 | yes | yes | yes |
| EW | +3.55 | +28.44 | yes | yes | yes |

All eight portfolios beat SPY on both criteria over the full window. The core's gaps are +4.04 points of CAGR and +23.6 points of drawdown, with a Sharpe of 0.672 against SPY's 0.402. The ablations behave as the post says: taking ZROZ out of the core (NO_ZROZ) raises the CAGR to 13.52% and takes the maximum drawdown from -31.5% to -46.0% (the post: -31% to -45%), and the Sharpe falls to 0.606. By entry date, over 10-year windows (descriptive, not a bar):

| Portfolio | Entry dates | Both criteria | CAGR alone | Drawdown alone | Neither | Better CAGR | Shallower DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| GH | 4247 | 74.8% | 0.0% | 25.2% | 0.0% | 74.8% | 100.0% |
| BAL | 4247 | 69.8% | 4.8% | 23.8% | 1.6% | 74.6% | 93.6% |
| MF | 4247 | 69.3% | 4.6% | 24.3% | 1.7% | 73.9% | 93.6% |
| CORE | 4247 | 69.7% | 4.8% | 23.9% | 1.6% | 74.5% | 93.6% |
| ARGMAX | 4247 | 65.6% | 0.0% | 34.4% | 0.0% | 65.6% | 100.0% |
| NTSX4 | 4247 | 65.2% | 0.0% | 34.8% | 0.0% | 65.2% | 100.0% |
| NO_ZROZ | 4247 | 53.4% | 46.0% | 0.0% | 0.6% | 99.4% | 53.4% |
| EW | 4247 | 63.1% | 0.0% | 36.9% | 0.0% | 63.1% | 100.0% |

| Portfolio | Windows | Independent | P(ratio > 1) | Median ratio | p10 ratio | Excess / yr (median) |
|---|---:|---:|---:|---:|---:|---:|
| GH | 3995 | 2.6 | 73.2% | 1.19 | 0.90 | 1.7% |
| BAL | 3995 | 2.6 | 73.0% | 1.17 | 0.91 | 1.6% |
| MF | 3995 | 2.6 | 72.3% | 1.15 | 0.89 | 1.4% |
| CORE | 3995 | 2.6 | 72.9% | 1.17 | 0.91 | 1.6% |
| ARGMAX | 3995 | 2.6 | 63.4% | 1.17 | 0.84 | 1.6% |
| NTSX4 | 3995 | 2.6 | 63.0% | 1.16 | 0.83 | 1.5% |
| NO_ZROZ | 3995 | 2.6 | 99.3% | 1.45 | 1.09 | 3.8% |
| EW | 3995 | 2.6 | 60.8% | 1.15 | 0.81 | 1.4% |

The core beats SPY on both criteria in 69.7% of the 4,247 ten-year entry dates, and has the better CAGR in 74.5% (the "CAGR alone" column is the share where only that criterion is won); it has the shallower drawdown in 93.6% of them. Since 2010-01-01:

| Portfolio | Window | CAGR | Sharpe (excess) | Max DD | Both vs SPY |
|---|---|---:|---:|---:|---|
| GH | Full window | 12.6% | 0.68 | -33.7% | yes |
| GH | Since 2010-01-01 | 14.4% | 0.83 | -27.0% | yes |
| GH | To 2026-05-21 (post 43's window) | 13.4% | 0.73 | -33.7% | yes |
| BAL | Full window | 12.3% | 0.67 | -31.9% | yes |
| BAL | Since 2010-01-01 | 14.2% | 0.84 | -25.0% | yes |
| BAL | To 2026-05-21 (post 43's window) | 13.0% | 0.72 | -31.9% | yes |
| MF | Full window | 11.9% | 0.65 | -30.2% | yes |
| MF | Since 2010-01-01 | 13.9% | 0.83 | -25.0% | yes |
| MF | To 2026-05-21 (post 43's window) | 12.4% | 0.69 | -30.2% | yes |
| CORE | Full window | 12.2% | 0.67 | -31.5% | yes |
| CORE | Since 2010-01-01 | 14.1% | 0.84 | -25.0% | yes |
| CORE | To 2026-05-21 (post 43's window) | 12.9% | 0.71 | -31.5% | yes |
| ARGMAX | Full window | 12.2% | 0.69 | -30.2% | yes |
| ARGMAX | Since 2010-01-01 | 13.6% | 0.82 | -27.2% | no |
| ARGMAX | To 2026-05-21 (post 43's window) | 13.0% | 0.73 | -30.2% | yes |
| NTSX4 | Full window | 11.1% | 0.66 | -30.2% | yes |
| NTSX4 | Since 2010-01-01 | 13.2% | 0.85 | -26.4% | no |
| NTSX4 | To 2026-05-21 (post 43's window) | 11.7% | 0.70 | -30.2% | yes |
| NO_ZROZ | Full window | 13.5% | 0.61 | -46.0% | yes |
| NO_ZROZ | Since 2010-01-01 | 17.3% | 0.81 | -34.4% | no |
| NO_ZROZ | To 2026-05-21 (post 43's window) | 14.4% | 0.64 | -46.0% | yes |
| EW | Full window | 11.7% | 0.68 | -26.7% | yes |
| EW | Since 2010-01-01 | 13.0% | 0.81 | -25.6% | no |
| EW | To 2026-05-21 (post 43's window) | 12.3% | 0.72 | -26.7% | yes |
| SPY | Full window | 8.1% | 0.40 | -55.1% | — |
| SPY | Since 2010-01-01 | 13.8% | 0.76 | -33.7% | — |
| SPY | To 2026-05-21 (post 43's window) | 8.4% | 0.41 | -55.1% | — |

The core still beats SPY on both criteria since 2010 (14.1% against 13.8%, -25.0% against -33.7%), by little: ARGMAX, NTSX4, NO_ZROZ and EW do not.

## Results: the simplex plateau by entry date

| Entry date | Best Sharpe | Best weights (GDE / RSST / ZROZ) | Plateau nodes | CORE Sharpe | CORE / best | CORE in plateau |
|---|---:|---|---:|---:|---:|---|
| 2000-01-04 | 0.696 | 45 / 25 / 30 | 59 | 0.682 | 0.981 | yes |
| 2002-01-02 | 0.772 | 50 / 25 / 25 | 70 | 0.761 | 0.985 | yes |
| 2004-01-02 | 0.747 | 50 / 25 / 25 | 73 | 0.734 | 0.983 | yes |
| 2006-01-03 | 0.732 | 50 / 30 / 20 | 85 | 0.725 | 0.990 | yes |
| 2008-01-02 | 0.717 | 45 / 35 / 20 | 84 | 0.714 | 0.996 | yes |
| 2010-01-04 | 0.837 | 40 / 40 / 20 | 78 | 0.832 | 0.994 | yes |
| 2012-01-03 | 0.816 | 45 / 55 / 0 | 54 | 0.762 | 0.933 | no |
| 2014-01-02 | 0.817 | 60 / 40 / 0 | 58 | 0.771 | 0.943 | no |
| base window | 0.686 | 45 / 25 / 30 | 59 | 0.672 | 0.979 | yes |

![Sharpe over the simplex](assets/fig03-simplex-sharpe.png)

![The core against the best node by entry date](assets/fig04-plateau-by-start.png)

The picture of the post is right for the whole window and for entries up to 2010: the plateau is a diagonal band of 59 to 85 nodes, the core is inside it (0.979 to 0.996 of the best) and the best node moves between GDE 40 and 50 with RSST 25 to 40 and ZROZ 20 to 30. For the two latest entries the best node moves to no ZROZ at all (GDE 45 / RSST 55 and 60 / 40; 54 and 58 nodes on the plateau) and, with Sharpe in excess of CASHX, the core falls to 0.933 and 0.943 of it, under the 95% line. Those windows drop 2000-2011 and keep 2022, when long zero-coupon Treasuries lost the most (without ZROZ the core's 2022 loss is -8% instead of -17%). The failure depends on how the Sharpe is read, though. This table is a diagnostic added after the first reading of the results (the first validation round pointed at the convention); it is not registered and moves no verdict: the post's convention (no risk-free rate) puts the core inside at every entry date, on the rebuilt series and on the post's own proxies:

| Entry date | Rebuilt, excess (registered): CORE / best | in plateau | Rebuilt, no risk-free: CORE / best | in plateau (rf0) | Parity, no risk-free: CORE / best | in plateau (parity rf0) | Parity, excess: CORE / best | in plateau (parity excess) |
|---|---:|---|---:|---|---:|---|---:|---|
| 2000-01-04 | 0.981 | yes | 0.979 | yes | 0.978 | yes | 0.973 | yes |
| 2002-01-02 | 0.985 | yes | 0.986 | yes | 0.981 | yes | 0.972 | yes |
| 2004-01-02 | 0.983 | yes | 0.988 | yes | 0.986 | yes | 0.977 | yes |
| 2006-01-03 | 0.990 | yes | 0.995 | yes | 0.991 | yes | 0.982 | yes |
| 2008-01-02 | 0.996 | yes | 0.999 | yes | 0.998 | yes | 0.994 | yes |
| 2010-01-04 | 0.994 | yes | 1.000 | yes | 0.997 | yes | 0.990 | yes |
| 2012-01-03 | 0.933 | no | 0.965 | yes | 0.964 | yes | 0.935 | no |
| 2014-01-02 | 0.943 | no | 0.976 | yes | 0.959 | yes | 0.925 | no |

So the post's claim ("on the plateau at all 8 entry dates") reproduces in its own convention and does not in the registered one, where the cash rate enters the Sharpe and the best node drifts to the no-ZROZ edge for the latest entries. Either way the optimum moves with the period: the plateau is a ridge of near-equal Sharpe ratios, not a peak, and its best node is the overfit objection the replies raised.

## Results: account margin and calls

Account leverage on the three mixes, monthly reset, financing at CASHX + 2% (and, below it, at EFFRX + 1.5%):

| Financing | Mix | Account leverage | Gross | CAGR | Max DD | Sharpe (excess) | Sharpe (no risk-free) |
|---|---|---:|---:|---:|---:|---:|---:|
| CASHX + 2% | GH | 1.00x | 1.65x | 12.6% | -33.7% | 0.68 | 0.80 |
| CASHX + 2% | GH | 1.25x | 2.06x | 14.5% | -40.8% | 0.66 | 0.75 |
| CASHX + 2% | GH | 1.50x | 2.47x | 16.2% | -47.4% | 0.65 | 0.72 |
| CASHX + 2% | GH | 1.75x | 2.89x | 17.7% | -53.4% | 0.64 | 0.70 |
| CASHX + 2% | GH | 2.00x | 3.30x | 19.2% | -59.0% | 0.63 | 0.69 |
| CASHX + 2% | BAL | 1.00x | 1.68x | 12.3% | -31.9% | 0.67 | 0.79 |
| CASHX + 2% | BAL | 1.25x | 2.09x | 14.0% | -38.7% | 0.65 | 0.75 |
| CASHX + 2% | BAL | 1.50x | 2.51x | 15.7% | -45.1% | 0.64 | 0.72 |
| CASHX + 2% | BAL | 1.75x | 2.93x | 17.2% | -50.9% | 0.63 | 0.70 |
| CASHX + 2% | BAL | 2.00x | 3.35x | 18.6% | -56.2% | 0.62 | 0.68 |
| CASHX + 2% | MF | 1.00x | 1.70x | 11.9% | -30.2% | 0.65 | 0.77 |
| CASHX + 2% | MF | 1.25x | 2.12x | 13.5% | -37.2% | 0.63 | 0.73 |
| CASHX + 2% | MF | 1.50x | 2.55x | 15.1% | -43.6% | 0.62 | 0.70 |
| CASHX + 2% | MF | 1.75x | 2.98x | 16.5% | -49.6% | 0.61 | 0.68 |
| CASHX + 2% | MF | 2.00x | 3.40x | 17.7% | -55.1% | 0.60 | 0.66 |
| EFFRX + 1.5% | GH | 1.00x | 1.65x | 12.6% | -33.7% | 0.68 | 0.80 |
| EFFRX + 1.5% | GH | 1.25x | 2.06x | 14.6% | -40.8% | 0.66 | 0.76 |
| EFFRX + 1.5% | GH | 1.50x | 2.47x | 16.4% | -47.4% | 0.65 | 0.73 |
| EFFRX + 1.5% | GH | 1.75x | 2.89x | 18.1% | -53.4% | 0.65 | 0.71 |
| EFFRX + 1.5% | GH | 2.00x | 3.30x | 19.6% | -59.0% | 0.64 | 0.70 |
| EFFRX + 1.5% | BAL | 1.00x | 1.68x | 12.3% | -31.9% | 0.67 | 0.79 |
| EFFRX + 1.5% | BAL | 1.25x | 2.09x | 14.2% | -38.7% | 0.66 | 0.75 |
| EFFRX + 1.5% | BAL | 1.50x | 2.51x | 15.9% | -45.0% | 0.65 | 0.73 |
| EFFRX + 1.5% | BAL | 1.75x | 2.93x | 17.5% | -50.8% | 0.64 | 0.71 |
| EFFRX + 1.5% | BAL | 2.00x | 3.35x | 19.0% | -56.2% | 0.63 | 0.69 |
| EFFRX + 1.5% | MF | 1.00x | 1.70x | 11.9% | -30.2% | 0.65 | 0.77 |
| EFFRX + 1.5% | MF | 1.25x | 2.12x | 13.6% | -37.1% | 0.64 | 0.73 |
| EFFRX + 1.5% | MF | 1.50x | 2.55x | 15.3% | -43.5% | 0.62 | 0.70 |
| EFFRX + 1.5% | MF | 1.75x | 2.98x | 16.8% | -49.5% | 0.62 | 0.69 |
| EFFRX + 1.5% | MF | 2.00x | 3.40x | 18.2% | -55.0% | 0.61 | 0.67 |

![Sharpe against drawdown with account margin](assets/fig05-margin-sharpe-drawdown.png)

Every step of leverage adds CAGR (1.3 to 1.9 points per quarter of leverage, less at each step) and drawdown (5.3 to 7.2 points), and takes Sharpe down by 0.006 to 0.023 (less at each step). The gross exposure of a 2x account on GH is 3.30x. The variant's financing (EFFRX + 1.5%) is cheaper than the post's in this window: it adds 0.1 to 0.5 points of CAGR at 1.25x to 2x, with the same Sharpe ordering and the same drawdown.

The post compares the fall that calls an account with the whole maximum drawdown of the leveraged path. With a monthly reset the account is only exposed to the fall since the last reset, so the comparison that decides a call is the worst fall of the mix inside a month (21.6% for GH, 19.8% for BAL, 17.9% for MF, the same for every L) against the fall that calls:

| Mix | Account leverage | Max DD with reset | Worst drop in a month | Lowest equity / assets | Called at 25% | Called at 30% | Called at 50% |
|---|---:|---:|---:|---:|---|---|---|
| GH | 1.25x | -40.8% | -21.6% | 0.744 | no | no | no |
| GH | 1.50x | -47.4% | -21.6% | 0.574 | no | no | no |
| GH | 1.75x | -53.4% | -21.6% | 0.452 | no | no | 2008-10-10 |
| GH | 2.00x | -59.0% | -21.6% | 0.361 | no | no | 2000-01-04 |
| BAL | 1.25x | -38.7% | -19.8% | 0.750 | no | no | no |
| BAL | 1.50x | -45.1% | -19.8% | 0.584 | no | no | no |
| BAL | 1.75x | -50.9% | -19.8% | 0.465 | no | no | 2008-10-10 |
| BAL | 2.00x | -56.2% | -19.8% | 0.375 | no | no | 2000-01-04 |
| MF | 1.25x | -37.2% | -17.9% | 0.756 | no | no | no |
| MF | 1.50x | -43.6% | -17.9% | 0.593 | no | no | no |
| MF | 1.75x | -49.6% | -17.9% | 0.477 | no | no | 2008-10-24 |
| MF | 2.00x | -55.1% | -17.9% | 0.389 | no | no | 2000-01-04 |

| Account leverage | Maintenance | Drop that calls | GH: post's rule | GH: loan held | BAL: post's rule | BAL: loan held | MF: post's rule | MF: loan held |
|---:|---:|---:|---|---|---|---|---|---|
| 1.25x | 25% | 73.3% | safe | no | safe | no | safe | no |
| 1.25x | 30% | 71.4% | safe | no | safe | no | safe | no |
| 1.25x | 50% | 60.0% | safe | no | safe | no | safe | no |
| 1.50x | 25% | 55.6% | safe | no | safe | no | safe | no |
| 1.50x | 30% | 52.4% | safe | no | safe | no | safe | no |
| 1.50x | 50% | 33.3% | called | no | called | no | called | no |
| 1.75x | 25% | 42.9% | called | no | called | no | called | no |
| 1.75x | 30% | 38.8% | called | no | called | no | called | no |
| 1.75x | 50% | 14.3% | called | 2001-03-16 | called | 2000-11-10 | called | 2000-11-08 |
| 2.00x | 25% | 33.3% | called | no | called | no | called | no |
| 2.00x | 30% | 28.6% | called | 2002-07-23 | called | no | called | no |
| 2.00x | 50% | 0.0% | called | 2000-01-04 | called | 2000-01-04 | called | 2000-01-04 |

![Margin calls](assets/fig06-margin-calls.png)

The post's rule (the whole leveraged drawdown against the fall that calls) marks 1.5x with a 50% requirement and everything from 1.75x up as called; on the monthly-reset path none of 1.25x, 1.5x with 50%, nor 1.75x with 25% or 30% is called, because no month loses more than 21.6% of the mix. 1.75x with 50% is called (2008-10-10 for GH and BAL, 2008-10-24 for MF) and 2x with 50% on the first day (the account opens exactly at the requirement, so the first session on which the mix returns less than the loan costs calls it: 2000-01-04). A loan taken once and held, without monthly reset, is a different animal: the fall accumulates in the equity and the 1.75x account with 50% is called in 2000-2001 in all three mixes, and GH at 2x with 30% in 2002 (the 1.25x and 1.5x accounts are never called):

| Mix | Account leverage | Maintenance | Called | Lowest equity / assets | Account CAGR, whole window | Max DD | End × start |
|---|---:|---:|---|---:|---:|---:|---:|
| GH | 1.75x | 50% | 2001-03-16 | 0.495 | 12.0% | -34.9% | 21.2 |
| GH | 2.00x | 30% | 2002-07-23 | 0.297 | 10.5% | -55.9% | 14.5 |
| GH | 2.00x | 50% | 2000-01-04 | 0.478 | 12.4% | -33.7% | 23.4 |
| BAL | 1.75x | 50% | 2000-11-10 | 0.499 | 11.7% | -33.1% | 19.6 |
| BAL | 2.00x | 50% | 2000-01-04 | 0.478 | 12.1% | -31.9% | 21.5 |
| MF | 1.75x | 50% | 2000-11-08 | 0.498 | 11.3% | -32.0% | 17.8 |
| MF | 2.00x | 50% | 2000-01-04 | 0.477 | 11.7% | -30.2% | 19.4 |

Those accounts sell during the first bear market and end with a CAGR close to the 1x mix (GH 12.0% at 1.75x): a call turns a leveraged account into an unleveraged one after the loss. Two limits: the check is on the daily close (an intraday fall can call earlier), and the maintenance requirement a broker applies to leveraged funds can be higher than 25% to 50% (Caveats).

## Robustness

- **Costs and cadence**: the CAGR changes by 0.0 to 0.1 points when the cost is doubled or tripled; D+1 adds 0.1 to 0.2 points (the monthly close was not the best day), yearly rebalancing adds 0.2 to 0.4 points to the CAGR and makes the drawdown shallower (the core -28.7% against -31.5%), daily adds 0.3 to 0.4. No variant of the five portfolios shown loses the dual criterion against SPY.

| Portfolio | Variant | CAGR | Sharpe (excess) | Max DD | 10y 5th pct | Both vs SPY |
|---|---|---:|---:|---:|---:|---|
| GH | base | 12.6% | 0.68 | -33.7% | 10.8% | yes |
| GH | no_cost | 12.6% | 0.68 | -33.7% | 10.9% | yes |
| GH | cost_2x | 12.6% | 0.68 | -33.7% | 10.8% | yes |
| GH | cost_3x | 12.6% | 0.68 | -33.7% | 10.8% | yes |
| GH | d_plus_1 | 12.8% | 0.69 | -33.7% | 11.0% | yes |
| GH | yearly_rebalance | 13.0% | 0.70 | -30.8% | 11.1% | yes |
| GH | daily_rebalance | 13.0% | 0.70 | -33.8% | 11.2% | yes |
| GH | rsst_post_formula | 12.4% | 0.68 | -32.7% | 10.5% | yes |
| GH | rsst_kmlm | 12.5% | 0.69 | -31.1% | 10.4% | yes |
| GH | rsst_rsstsim_er | 12.4% | 0.67 | -33.7% | 10.6% | yes |
| BAL | base | 12.3% | 0.67 | -31.9% | 11.0% | yes |
| BAL | no_cost | 12.3% | 0.68 | -31.9% | 11.0% | yes |
| BAL | cost_2x | 12.2% | 0.67 | -31.9% | 10.9% | yes |
| BAL | cost_3x | 12.2% | 0.67 | -31.9% | 10.9% | yes |
| BAL | d_plus_1 | 12.4% | 0.68 | -31.9% | 11.2% | yes |
| BAL | yearly_rebalance | 12.6% | 0.69 | -29.0% | 11.1% | yes |
| BAL | daily_rebalance | 12.6% | 0.69 | -32.0% | 11.4% | yes |
| BAL | rsst_post_formula | 11.9% | 0.67 | -30.4% | 10.5% | yes |
| BAL | rsst_kmlm | 12.0% | 0.68 | -31.6% | 10.1% | yes |
| BAL | rsst_rsstsim_er | 11.9% | 0.65 | -32.0% | 10.6% | yes |
| MF | base | 11.9% | 0.65 | -30.2% | 10.5% | yes |
| MF | no_cost | 11.9% | 0.65 | -30.2% | 10.5% | yes |
| MF | cost_2x | 11.8% | 0.65 | -30.3% | 10.5% | yes |
| MF | cost_3x | 11.8% | 0.65 | -30.3% | 10.5% | yes |
| MF | d_plus_1 | 12.0% | 0.66 | -30.1% | 10.7% | yes |
| MF | yearly_rebalance | 12.1% | 0.67 | -27.4% | 10.7% | yes |
| MF | daily_rebalance | 12.2% | 0.67 | -30.2% | 10.9% | yes |
| MF | rsst_post_formula | 11.4% | 0.65 | -28.2% | 9.4% | yes |
| MF | rsst_kmlm | 11.5% | 0.66 | -34.3% | 8.9% | yes |
| MF | rsst_rsstsim_er | 11.4% | 0.63 | -30.5% | 10.0% | yes |
| CORE | base | 12.2% | 0.67 | -31.5% | 11.0% | yes |
| CORE | no_cost | 12.2% | 0.67 | -31.5% | 11.0% | yes |
| CORE | cost_2x | 12.2% | 0.67 | -31.5% | 11.0% | yes |
| CORE | cost_3x | 12.1% | 0.67 | -31.5% | 11.0% | yes |
| CORE | d_plus_1 | 12.4% | 0.68 | -31.5% | 11.2% | yes |
| CORE | yearly_rebalance | 12.5% | 0.69 | -28.7% | 11.1% | yes |
| CORE | daily_rebalance | 12.6% | 0.69 | -31.7% | 11.5% | yes |
| CORE | rsst_post_formula | 11.9% | 0.67 | -29.9% | 10.3% | yes |
| CORE | rsst_kmlm | 11.9% | 0.68 | -32.0% | 9.9% | yes |
| CORE | rsst_rsstsim_er | 11.8% | 0.65 | -31.7% | 10.6% | yes |
| NTSX4 | base | 11.1% | 0.66 | -30.2% | 9.7% | yes |
| NTSX4 | no_cost | 11.2% | 0.66 | -30.1% | 9.7% | yes |
| NTSX4 | cost_2x | 11.1% | 0.66 | -30.2% | 9.7% | yes |
| NTSX4 | cost_3x | 11.1% | 0.66 | -30.2% | 9.7% | yes |
| NTSX4 | d_plus_1 | 11.3% | 0.67 | -29.9% | 9.9% | yes |
| NTSX4 | yearly_rebalance | 11.4% | 0.68 | -27.4% | 9.9% | yes |
| NTSX4 | daily_rebalance | 11.5% | 0.67 | -30.0% | 10.0% | yes |
| NTSX4 | rsst_post_formula | 10.9% | 0.65 | -29.2% | 9.0% | yes |
| NTSX4 | rsst_kmlm | 11.0% | 0.66 | -29.4% | 8.8% | yes |
| NTSX4 | rsst_rsstsim_er | 10.9% | 0.64 | -30.3% | 9.5% | yes |
| SPY | base | 8.1% | 0.40 | -55.1% | 0.5% | — |

- **RSST before 2023-09-06** (the base is RSSTSIM): the post's formula with its 2% a year, study static-leverage/002's SPY + KMLM proxy and RSSTSIM less 0.99% lower the CAGR of every portfolio by 0.2 to 0.5 points and move the Sharpe by at most 0.03; none loses the dual criterion.

| Portfolio | RSST before 2023-09-06 | CAGR | Max DD | Sharpe (excess) | Both vs SPY |
|---|---|---:|---:|---:|---|
| GH | RSSTSIM (base) | 12.63% | -33.66% | 0.682 | yes |
| GH | post formula, 2% a year | 12.41% | -32.68% | 0.676 | yes |
| GH | study static-leverage/002 proxy | 12.45% | -31.06% | 0.689 | yes |
| GH | RSSTSIM less 0.99% | 12.38% | -33.74% | 0.669 | yes |
| BAL | RSSTSIM (base) | 12.27% | -31.88% | 0.675 | yes |
| BAL | post formula, 2% a year | 11.95% | -30.38% | 0.669 | yes |
| BAL | study static-leverage/002 proxy | 11.99% | -31.58% | 0.681 | yes |
| BAL | RSSTSIM less 0.99% | 11.90% | -32.01% | 0.655 | yes |
| MF | RSSTSIM (base) | 11.86% | -30.24% | 0.653 | yes |
| MF | post formula, 2% a year | 11.45% | -28.24% | 0.648 | yes |
| MF | study static-leverage/002 proxy | 11.46% | -34.30% | 0.656 | yes |
| MF | RSSTSIM less 0.99% | 11.37% | -30.51% | 0.627 | yes |
| CORE | RSSTSIM (base) | 12.19% | -31.52% | 0.672 | yes |
| CORE | post formula, 2% a year | 11.85% | -29.92% | 0.666 | yes |
| CORE | study static-leverage/002 proxy | 11.89% | -32.03% | 0.678 | yes |
| CORE | RSSTSIM less 0.99% | 11.80% | -31.66% | 0.650 | yes |
| NTSX4 | RSSTSIM (base) | 11.14% | -30.15% | 0.659 | yes |
| NTSX4 | post formula, 2% a year | 10.91% | -29.16% | 0.652 | yes |
| NTSX4 | study static-leverage/002 proxy | 10.95% | -29.40% | 0.665 | yes |
| NTSX4 | RSSTSIM less 0.99% | 10.89% | -30.29% | 0.644 | yes |

- **A longer window** (from 1987-12-31, with RSST the study static-leverage/002 proxy until RSSTSIM starts and RSSTSIM after, the post's second window):

| Portfolio | CAGR | Max DD | Sharpe (excess) | Both vs SPY | 10y both-criteria share |
|---|---:|---:|---:|---|---:|
| GH | 13.30% | -33.66% | 0.676 | yes | 70.1% |
| BAL | 13.83% | -31.88% | 0.712 | yes | 75.1% |
| MF | 14.30% | -30.24% | 0.733 | yes | 80.7% |
| CORE | 13.93% | -31.52% | 0.717 | yes | 76.4% |
| ARGMAX | 13.11% | -30.16% | 0.684 | yes | 65.1% |
| NTSX4 | 13.10% | -30.15% | 0.713 | yes | 73.7% |
| NO_ZROZ | 15.22% | -46.04% | 0.657 | yes | 68.3% |
| EW | 13.31% | -26.70% | 0.710 | yes | 70.9% |
| SPY | 11.35% | -55.14% | 0.522 | — | — |

  The CAGR of the core is 13.93% to 2026-11-27 and 14.21% to the post's end date of 2026-06-10 (the post: 13.96%, see What changed); the share of 10-year entry dates won on both criteria rises to 76.4% (MF 80.7%), and the dial inverts: MF has the highest CAGR (14.30%) and Sharpe (0.733) of the three mixes with the shallowest drawdown, GH the lowest of each, so the trade of CAGR for drawdown on the dial is a feature of 2000-2026, not of the longer history.
- **Stress**:

| Period | GH | BAL | MF | CORE | ARGMAX | NTSX4 | NO_ZROZ | EW | SPY |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dot-com | -18% | -15% | -13% | -15% | -14% | -16% | -32% | -9% | -47% |
| GFC | -24% | -24% | -24% | -24% | -20% | -25% | -40% | -17% | -55% |
| COVID | -22% | -23% | -23% | -23% | -20% | -21% | -34% | -19% | -34% |
| calendar 2008 | -10% | -9% | -8% | -8% | -6% | -8% | -26% | -2% | -37% |
| calendar 2022 | -20% | -18% | -15% | -17% | -21% | -22% | -8% | -20% | -18% |

  The core loses 15% in the dot-com bear, 24% in the financial crisis and 23% in the COVID fall against SPY's 47%, 55% and 34%; 2022 is the one stress where it is close to SPY (-17% against -18%; GH, at -20%, loses more): stocks and long Treasuries fell together. Without ZROZ (NO_ZROZ) the 2022 loss is only -8%, and every other stress is worse.
- **Gates** (the seven of `oq_tools.validation.gates`, with the PBO on the 231 simplex nodes, the real search, and the deflated Sharpe at n = 254):

| Portfolio | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | Required 5 |
|---|---|---|---|---|---|---|---|---|
| GH | fail | fail | pass | pass | pass | fail | fail | fail |
| BAL | fail | fail | pass | pass | pass | pass | fail | fail |
| MF | fail | fail | pass | pass | pass | pass | fail | fail |
| CORE | fail | fail | pass | pass | pass | pass | fail | fail |
| ARGMAX | fail | fail | pass | pass | pass | fail | fail | fail |
| NTSX4 | fail | fail | pass | pass | pass | pass | fail | fail |
| SPY | fail | fail | pass | pass | pass | pass | fail | fail |

| Portfolio | n (family, with the legacy rejections) | DSR p (family) | DSR p (program) | PBO (231 nodes) |
|---|---:|---:|---:|---:|
| GH | 254 | 0.098 | 0.103 | 0.540 |
| BAL | 254 | 0.103 | 0.107 | 0.540 |
| MF | 254 | 0.124 | 0.129 | 0.540 |
| CORE | 254 | 0.105 | 0.110 | 0.540 |
| ARGMAX | 254 | 0.090 | 0.094 | 0.540 |
| NTSX4 | 254 | 0.106 | 0.110 | 0.540 |
| SPY | 254 | 0.592 | 0.602 | 0.540 |

  Every portfolio fails the PBO (0.540 over 16 blocks and 12,870 combinations: the best node of the in-sample half is below the median of the out-of-sample half about half of the time, as for a flat plateau) and the deflated Sharpe, SPY included; walk-forward, bootstrap and cost stress pass for all; the out-of-sample block of 12 months fails for GH and ARGMAX; forward-stress monitoring fails for all. The deflated Sharpe is a floor: the legacy work chose 35/40/25 with a static grid optimiser with seeds and a genetic search, none of it counted.
- **Legacy rejections as trials of the family**: `rsc-us-35-40-25` (the same 35/40/25 core, rejected by walk-forward 5 of 9 and a lower bound of -4.12% a year for the excess over the simulated SPY in the 99.9% interval) and `orthogonal-sleeve-spike` (five candidates for a fifth factor sleeve, killed at the gate: every one null out of sample, |t| below 0.5). They enter the ledger as 6 trials of this family, so the deflated Sharpe above deflates by 254, not 248.

## What changed vs the original post

Post 43's proxies as daily fund series (GDE = 0.9 SPY + 0.9 GLD - 0.8 cash less 0.45% a year; RSST = SPY + 0.7 DBMF + 0.3 KMLM - cash less 2% a year; NTSX = 0.9 SPY + 0.6 IEF - 0.5 cash less 0.20% a year; ZROZ bare), monthly rebalancing, no trade cost, 2000-01-04 to 2026-05-21. The Sharpe of the post has no risk-free rate; "Rebuilt" is this study's series over the same window and to 2026-11-27 (Calmar and the multiple of $1 are shown without a tolerance):

| Portfolio | Metric | Post's number | Parity | Within | Rebuilt (same window) | Rebuilt to 2026-11-27 |
|---|---|---|---|---|---|---|
| GH | CAGR | 13.10% | 13.35% | yes | 13.42% | 12.63% |
| GH | Max DD | -33.10% | -32.62% | yes | -33.66% | -33.66% |
| GH | Sharpe | 0.84 | 0.86 | yes | 0.85 | 0.80 |
| GH | Calmar | 0.39 | 0.41 | — | 0.40 | 0.38 |
| GH | End × start | 25.4 | 27.3 | — | 27.7 | 24.5 |
| BAL | CAGR | 12.50% | 12.78% | yes | 12.96% | 12.27% |
| BAL | Max DD | -31.20% | -30.34% | yes | -31.88% | -31.88% |
| BAL | Sharpe | 0.84 | 0.85 | yes | 0.84 | 0.79 |
| BAL | Calmar | 0.40 | 0.42 | — | 0.41 | 0.38 |
| BAL | End × start | 22.2 | 23.8 | — | 24.9 | 22.5 |
| MF | CAGR | 11.80% | 12.16% | no | 12.44% | 11.86% |
| MF | Max DD | -29.30% | -28.16% | yes | -30.24% | -30.24% |
| MF | Sharpe | 0.82 | 0.83 | yes | 0.81 | 0.77 |
| MF | Calmar | 0.41 | 0.43 | — | 0.41 | 0.39 |
| MF | End × start | 19.2 | 20.6 | — | 22.0 | 20.4 |
| NTSX4 | CAGR | 11.20% | 11.59% | no | 11.68% | 11.14% |
| NTSX4 | Max DD | -29.40% | -29.08% | yes | -30.15% | -30.15% |
| NTSX4 | Sharpe | 0.82 | 0.83 | yes | 0.83 | 0.79 |
| NTSX4 | Calmar | 0.38 | 0.40 | — | 0.39 | 0.37 |
| NTSX4 | End × start | 16.5 | 18.0 | — | 18.4 | 17.1 |
| SPY | CAGR | 8.50% | 8.54% | yes | 8.37% | 8.15% |
| SPY | Max DD | -55.10% | -55.14% | yes | -55.14% | -55.14% |
| SPY | Sharpe | 0.52 | 0.52 | yes | 0.51 | 0.50 |
| SPY | Calmar | 0.15 | 0.15 | — | 0.15 | 0.15 |
| SPY | End × start | 8.7 | 8.7 | — | 8.3 | 8.2 |

The dial reproduces: 13 of the 15 CAGR, drawdown and Sharpe cells of the table are within the registered tolerance; MF and NTSX4 miss on CAGR by 0.36 and 0.39 points (the tolerance is 0.30). The numbers the author printed in the comments of post 44, from the same series:

| Portfolio | Metric | Post's number | Parity | Within |
|---|---|---|---|---|
| CORE | CAGR | 12.50% | 12.66% | yes |
| CORE | Max DD | -30.80% | -29.88% | yes |
| CORE | Sharpe | 0.85 | 0.85 | yes |
| 100% GDE | CAGR | 16.30% | 16.29% | yes |
| 100% GDE | Max DD | -52.70% | -52.79% | yes |
| 100% GDE | Sharpe | 0.75 | 0.75 | yes |
| SPY | CAGR | 8.50% | 8.54% | yes |
| SPY | Max DD | -55.10% | -55.14% | yes |
| SPY | Sharpe | 0.52 | 0.52 | yes |

The post's simplex (231 nodes, Sharpe with no risk-free rate, same window):

| Measure | Post | Parity |
|---|---:|---:|
| Plateau nodes (95% of the best, Sharpe with no risk-free) | 60 | 62 |
| Best weights (GDE / RSST / ZROZ) | 45 / 25 / 30 | 45 / 25 / 30 |
| Best Sharpe | 0.866 | 0.865 |
| CORE's Sharpe | 0.847 | 0.846 |
| Plateau nodes, Sharpe in excess of CASHX | — | 58 |

The margin table of post 43 (CAGR and drawdown by account leverage; the post prints them rounded to 0.1 and 1 points) and its Sharpe and gross figures:

| Mix | Account leverage | Post CAGR | Parity CAGR | CAGR within | Post max DD | Parity max DD | Max DD within | Parity gross | Rebuilt CAGR | Rebuilt max DD |
|---|---:|---:|---:|---|---:|---:|---|---:|---:|---:|
| GH | 1.00x | 13.1% | 13.4% | yes | -33% | -32.6% | yes | 1.65x | 12.6% | -33.7% |
| GH | 1.25x | 15.1% | 15.4% | no | -40% | -39.6% | yes | 2.06x | 14.5% | -40.8% |
| GH | 1.50x | 16.9% | 17.4% | no | -47% | -46.0% | yes | 2.47x | 16.2% | -47.4% |
| GH | 1.75x | 18.7% | 19.2% | no | -53% | -52.0% | yes | 2.89x | 17.7% | -53.4% |
| GH | 2.00x | 20.3% | 20.9% | no | -58% | -57.4% | yes | 3.30x | 19.2% | -59.0% |
| BAL | 1.00x | 12.5% | 12.8% | yes | -31% | -30.3% | yes | 1.68x | 12.3% | -31.9% |
| BAL | 1.25x | 14.4% | 14.7% | no | -38% | -36.9% | yes | 2.09x | 14.0% | -38.7% |
| BAL | 1.50x | 16.1% | 16.6% | no | -44% | -43.0% | yes | 2.51x | 15.7% | -45.1% |
| BAL | 1.75x | 17.8% | 18.3% | no | -50% | -48.7% | yes | 2.93x | 17.2% | -50.9% |
| BAL | 2.00x | 19.3% | 19.9% | no | -55% | -53.9% | yes | 3.35x | 18.6% | -56.2% |
| MF | 1.00x | 11.8% | 12.2% | no | -29% | -28.2% | yes | 1.70x | 11.9% | -30.2% |
| MF | 1.25x | 13.6% | 14.0% | no | -36% | -34.8% | yes | 2.12x | 13.5% | -37.2% |
| MF | 1.50x | 15.2% | 15.7% | no | -42% | -41.0% | yes | 2.55x | 15.1% | -43.6% |
| MF | 1.75x | 16.8% | 17.3% | no | -47% | -47.3% | yes | 2.98x | 16.5% | -49.6% |
| MF | 2.00x | 18.2% | 18.7% | no | -53% | -53.4% | yes | 3.40x | 17.7% | -55.1% |

| Mix | Post Sharpe 1x → 2x | Parity Sharpe 1x → 2x (no risk-free) | Parity Sharpe 1x → 2x (excess) | Post gross at 1.5x | Parity gross at 1.5x |
|---|---|---|---|---:|---:|
| GH | 0.84 → 0.73 | 0.858 → 0.742 | 0.739 → 0.684 | 2.48x | 2.47x |
| BAL | — | 0.850 → 0.731 | 0.727 → 0.671 | 2.51x | 2.51x |
| MF | 0.82 → 0.70 | 0.826 → 0.707 | 0.701 → 0.646 | 2.55x | 2.55x |

The parity CAGR is above the post's in every cell of the margin table, by 0.25 to 0.62 points (within the registered 0.30 tolerance in 2 of 15 cells; the drawdowns are within 2 points in 15 of 15): the difference at 1x (0.25 to 0.36 points, the same one as in the dial table: the author's engine and its series against the program's) is scaled up by the account leverage. The shape reproduces: CAGR up, Sharpe down and drawdown deeper at every step, and the gross at 1.5x within 0.01.

Post 44's table is the reference site's, with the RSST of the post's first comment (`100 SPYSIM + 70 DBMFSIM?FB=KMLMSIM + 30 KMLMSIM - 100 CASHX?E=-2`, the 2% a year spread on cash included), monthly rebalancing, no drag, 1987-12-31 to 2026-06-10, Sharpe in excess of T-bills:

| Row | Metric | Post's number | Parity | Within |
|---|---|---|---|---|
| RSST40/GDE35/ZROZ25 | CAGR | 13.96% | 13.99% | yes |
| RSST40/GDE35/ZROZ25 | Max DD | -30.16% | -29.33% | yes |
| RSST40/GDE35/ZROZ25 | Sharpe | 0.74 | 0.74 | yes |
| RSST25/GDE45/ZROZ30 | CAGR | 13.33% | 13.28% | yes |
| RSST25/GDE45/ZROZ30 | Max DD | -29.50% | -29.01% | yes |
| RSST25/GDE45/ZROZ30 | Sharpe | 0.71 | 0.71 | yes |
| RSST25/NTSX25/GDE25/ZROZ25 | CAGR | 13.14% | 13.23% | yes |
| RSST25/NTSX25/GDE25/ZROZ25 | Max DD | -29.33% | -29.50% | yes |
| RSST25/NTSX25/GDE25/ZROZ25 | Sharpe | 0.73 | 0.73 | yes |
| 50/25/25 | CAGR | 12.85% | 12.52% | no |
| 50/25/25 | Max DD | -50.34% | -51.12% | yes |
| 50/25/25 | Sharpe | 0.59 | 0.58 | yes |
| HFEA | CAGR | 16.51% | 16.44% | yes |
| HFEA | Max DD | -70.82% | -70.83% | yes |
| HFEA | Sharpe | 0.56 | 0.56 | yes |

| Row | Metric | Post's number | Rebuilt, 1987-12-31 to 2026-06-10 | Rebuilt, to 2026-11-27 |
|---|---|---|---|---|
| RSST40/GDE35/ZROZ25 | CAGR | 13.96% | 14.21% | 13.93% |
| RSST40/GDE35/ZROZ25 | Max DD | -30.16% | -31.52% | -31.52% |
| RSST40/GDE35/ZROZ25 | Sharpe | 0.74 | 0.74 | 0.72 |
| RSST25/GDE45/ZROZ30 | CAGR | 13.33% | 13.42% | 13.11% |
| RSST25/GDE45/ZROZ30 | Max DD | -29.50% | -30.16% | -30.16% |
| RSST25/GDE45/ZROZ30 | Sharpe | 0.71 | 0.71 | 0.68 |
| RSST25/NTSX25/GDE25/ZROZ25 | CAGR | 13.14% | 13.35% | 13.10% |
| RSST25/NTSX25/GDE25/ZROZ25 | Max DD | -29.33% | -30.15% | -30.15% |
| RSST25/NTSX25/GDE25/ZROZ25 | Sharpe | 0.73 | 0.73 | 0.71 |

| Difference | Post | Here | Why |
|---|---|---|---|
| RSST before 2023-09-06 | `SPY + 0.7 DBMF + 0.3 KMLM - cash` with a 2% a year spread on cash (and, before 2000, DBMFSIM falling back to KMLMSIM) | RSSTSIM (the store's series), the post's formula and two others as variants, a long window with the study static-leverage/002 proxy before 2000 | the store's series is the fund itself from launch and already about 1% a year below the raw formula; the post's version is a variant, with its tracking measured |
| Funds | proxies of the text (GDE, NTSX) and simulated components | real funds from launch (NTSX 2018, GDE 2022, RSST 2023, ZROZ 2009), simulations before, with the expense-ratio rule | the real series carry the funds' own costs and tracking |
| Trade cost | none | 5 bps a side | the program's convention |
| Window | 2000-01-04 to 2026-05-21 (post 43), 1987-12-31 to 2026-06-10 (post 44) | 2000-01-03 to 2026-11-27, and 1987-12-31 to 2026-11-27 as the long window | the same start, six months more of data |
| Sharpe | no risk-free rate (the author's engine); excess of T-bills on the site | excess of CASHX, with the rf = 0 version beside it | the program's convention; both reported |
| Margin call | the whole leveraged maximum drawdown against the formula's fall | the path: daily check, monthly reset, with the held loan beside it | with a monthly reset the account is exposed to the fall since the last reset, not to the cumulative one |
| NTSX against MF | MF's Sharpe higher (0.819 against 0.816), so NTSX is skipped | NTSX4's Sharpe higher in the rebuilt series (0.659 against 0.653) and in the parity run (0.835 against 0.826); MF higher in 2 of 8 entry dates | the near tie does not reproduce as a ranking; the case for leaving NTSX out rests on CAGR for the same drawdown |
| Plateau by entry date | the core on the plateau at all 8 entry dates (Sharpe with no risk-free rate) | reproduced with no risk-free rate (8 of 8, on the rebuilt series and on the post's proxies); 6 of 8 with Sharpe in excess of CASHX, the registered reading | the cash rate enters the Sharpe: the best node drifts to the no-ZROZ edge for the 2012 and 2014 entries |
| Gates | a walk-forward and a PBO on four assets | the program's seven, the PBO on the 231 nodes | the program's own battery |
| Ablations and the HFEA and 50/25/25 rows | equal weight, no-ZROZ renormalised, ZROZ to cash, NTSX swap, 100% of each fund, HFEA, SSO/UPRO | EW and NO_ZROZ rebuilt; the 50/25/25 mix and HFEA only in parity; the others not rebuilt | out of scope: the question is the dial, the core and the margin |

The posts' numbers reproduce closely, with one exception: post 43's dial table 13 of 15 cells (22 of 24 with the post-44 comments), post 44's table 14 of 15 (the 50/25/25 mix misses on CAGR: 12.52% against 12.85%, the site probably carries its own SSO series), the simplex within two nodes of the plateau (62 against 60, in the post's Sharpe convention) and at the same best node (GDE 45 / RSST 25 / ZROZ 30). What differs between the post's numbers and the rebuilt ones is the funds (real series and a RSSTSIM that is lower than the formula), the cost and the six months from 2026-05-21 to the end of the data: the core goes from 12.9% to 12.2% (CAGR) over them, and GH's multiple of the start from 27.7x to 24.5x.

## Conclusion / what I'd run

- **The core is a good static answer to the question the post asked, not an optimum.** GDE 35 / RSST 40 / ZROZ 25 beats SPY on CAGR and maximum drawdown over 2000-2026, since 2010 and in every stress period (2022 by one point), and its Sharpe is above SPY's with a one-sided p of 0.026. It is not special inside its family: the seven other portfolios also beat SPY on both criteria over the whole window, the plateau around it is wide, and where it sits changes with the entry date.
- **Choose the dial by the drawdown you can hold, not by Sharpe**: in 2000-2026 each step from 25% to 50% of RSST costs about 0.4 points of CAGR for 1.6 to 1.8 points of drawdown (from 1987 it costs nothing: the long window has MF ahead on CAGR and Sharpe). Keep ZROZ: without it the drawdown goes from -31.5% to -46.0% in the whole window, but 2022 and the entries from 2012 show what it costs when long Treasuries lose.
- **NTSX is neither needed nor harmful here**: it matches the Sharpe and gives up 0.7 points of CAGR; it is a choice of simplicity (fewer funds), not of performance.
- **Margin is a poor trade on a portfolio that already carries 1.7x**: each quarter of leverage buys 1.3 to 1.9 points of CAGR for 5.3 to 7.2 points of drawdown and a lower Sharpe, and 3.3x of gross exposure at 2x is where the real risk is: the margin call on the monthly path is not what stops 1.25x to 1.5x here (no call in 26 years with 50% at 1.5x), but a broker's maintenance requirement for leveraged and managed-futures funds can be higher than the 25% to 50% of the post, and a loan held without reset at 1.75x with a 50% requirement is called in the first bear market.
- The evidence is a history: the three funds are 3 to 17 years old, RSST's past is a series that is not the fund, the weights came out of an optimiser on this history and the gates do not separate anything.

Fund due diligence (Rule 6) for the three funds the conclusion keeps. All the figures below are within a month of this report; none of the pages mentions closure. GDE and RSST were read on 2026-12-08, ZROZ is the reading of study static-leverage/002 (its issuer page returned "not found" on the direct link when read again; a search the same day found only older third-party snapshots, about $1.6 billion in September 2026, which do not contradict it):

- **GDE**, WisdomTree Efficient Gold Plus Equity Strategy Fund: net expense ratio 0.20%, total assets $354.9 million, inception 2022-03-17; gold futures and U.S. large-cap equities, directly or through a wholly-owned subsidiary. Source: wisdomtree.com fund page (capital-efficient address), as of 2026-12-07, read 2026-12-08. The last distribution was $8.58 a share (ex-date 2026-10-27), a taxable event in a taxable account; the fund's NAV return for the year to 2026-11-30 was -12.13%.
- **RSST**, Return Stacked U.S. Stocks & Managed Futures ETF: net and gross expense ratio 0.99%, total net assets $536.30 million, inception 2023-09-05 (first session 2023-09-06); designed to give $1 of large-cap U.S. equity and $1 of a managed futures strategy for each $1 invested, with ReSolve as the futures trading advisor. Source: returnstackedetfs.com home page, which prints "as of 12/07/2026" for these figures (read 2026-12-08; study static-leverage/002 dated the same $536.30 million 2026-12-04; the fund page was not read).
- **ZROZ**, PIMCO 25+ Year Zero Coupon U.S. Treasury Index ETF: gross expense ratio 0.15% (aggregators list 0.15% net), total net assets about $1.92 billion, inception 2009-10-30, effective duration 27.1 years; tracks the ICE BofA Long U.S. Treasury Principal STRIPS Index. Source: pimco.com fund page, 2026-12-04 (study static-leverage/002).

## Caveats

- **Selection.** The 35/40/25 core came out of a static grid optimiser with seeds and a genetic search in the legacy work (the last phase of its evolution log recommends not resuming broad optimisation without a new pre-registered mechanism), and two other legacy configurations were rejected. The ledger counts the 248 configurations of this study and the six rejected ones; it does not count the legacy search, so the deflated Sharpe is a lower bound. The results are in-sample as to the weights, and the best node moves with the entry date.
- **The decade.** Gold and long Treasuries had a good window up to 2020 and a bad one after 2021; the plateau by entry date is the test of that, and it fails for the two latest entries.
- **RSST before 2023-09-06 is RSSTSIM**, a store series that is not the fund: R2 of 0.874 against its constituents, about 1% a year below the post's raw formula, with 2023-2026 the only period in which it is the real RSST. DBMF (2019) and KMLM (2020) are components of the proxy only, and SSO, UPRO, TMF, GLD and IEF appear only as simulated components of the parity runs; none is recommended here, so none has a due diligence; the managed-futures sleeve of RSST is a trend-following strategy chosen by an adviser, and its record is short.
- **Margin**: the call is checked on the daily close (an intraday fall can call earlier); the financing is CASHX plus 2% (or EFFRX plus 1.5%), not a broker's rate card; the maintenance requirement that a broker applies to leveraged and managed-futures funds can be higher than 25% to 50%, so the margin results are optimistic; no tax, no forced-liquidation slippage, and after a call the account is assumed to stay at 1x. The account that opens at the requirement (2x with 50%) is called on the first session on which the mix returns less than the loan costs, by construction.
- **NTSX** is the study static-leverage/000 proxy before 2018-08-02 and appears only in NTSX4; its due diligence is in study static-leverage/000.
- **SPY has no expense ratio** here (about 0.09% a year in favour of SPY); taxes are not modelled (distributions of the stacked funds are taxable in a taxable account).
- **Not rebuilt**: the post's ablations of ZROZ to cash, the NTSX swap, 100% of each fund, the HFEA and the SSO/UPRO mixes, the walk-forward and PBO of four assets of post 43. The HFEA and the 50/25/25 mix are only in parity.
- The reference site could not be queried (its API spends credits): the posts' numbers are read from their tables, images and comments, and the parity version is the site's formula as the program implements it.

## Reproduce

```bash
uv run python studies/return-stacking/000-return-stacked-core/src/run.py      # about one minute
uv run pytest -p no:cacheprovider studies/return-stacking/000-return-stacked-core/tests
```

## References

- The posts, "Return-stacked core: the trend-gold dial (RSST vs GDE, bonds fixed), why I skip NTSX, and what IBKR margin really does when your funds are already ~1.7x leveraged" (r/LETFs, 2026-06-17) and "The Best Static Leveraged Portfolio for the Long Term" (r/LETFs, 2026-06-11).
- Study static-leverage/002 (`studies/static-leverage/002-beat-spy-static-stacks`, RSST stand-ins and the expense-ratio rule), study static-leverage/000 (`studies/static-leverage/000-ntsx-gde-shootout`, NTSX proxy and splice), study static-leverage/001 (`studies/static-leverage/001-leveraged-vt`, financing at CASHX plus a spread), study foundation/002 (`oq_tools.core.relative`) and `oq_tools.validation` (this repository).
- WisdomTree, GDE fund page (2026-12-07); Return Stacked ETFs, RSST (2026-12-07); PIMCO, ZROZ (2026-12-04).
- D. Bailey and M. Lopez de Prado, "The Deflated Sharpe Ratio" (2014).
