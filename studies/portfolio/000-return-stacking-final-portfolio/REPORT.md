---
title: "Return stacking, final part: the portfolio I'm actually running (30 RSST + 15 JPFP / 35 GDE / 20 UPRO on a 200-day SMA) and the 12 decisions that got me there, under one bar, 2000-2026"
slug: portfolio/000-return-stacking-final-portfolio
date: 2026-12-09
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1xipc99/return_stacking_final_part_the_portfolio_im/
  id: 1xipc99
  date: 2026-10-29
series: portfolio
asset_class: [us-equity, letf, treasuries, gold, managed-futures]
topics: [return-stacking, final-portfolio, decisions, one-bar, overfitting, tax, relative-drawdown]
related: [return-stacking/000-return-stacked-core, static-leverage/003-return-stacking-10626-mixes, static-leverage/004-ex-us-rolling-windows, return-stacking/004-return-stacking-part2, trend-sleeve/000-sma200-band-overfit]
---

# Return stacking, final part: the portfolio I'm actually running (30 RSST + 15 JPFP / 35 GDE / 20 UPRO on a 200-day SMA) and the 12 decisions that got me there, under one bar, 2000-2026

**TL;DR**

- **The portfolio** (30% RSST, 15% JPFP, 35% GDE, and a 20% slice in UPRO while SPY closes above 1.02 times its 200-day average and in IEF below 0.98 times) makes **13.56% a year after the Brazilian 15% tax from 1999-12-31 to 2026-11-27 (14.65% before), with a maximum drawdown of -40.5%**, against 8.11% and -55.1% for SPY; $10,000 becomes $305,718 and it ends at 2.02 times SPY's wealth across the rolling windows (H13 passes). On the post's own window (to 2026-09-30) it makes 14.25% after tax, against the post's 14.2%, and 96 of the 103 numbers compared with the post are inside the tolerance.
- **Five of the fifteen registered bars fail, and are reported as they came out.** The one that matters most is decision 3: "stack, do not swap" wins 3.56 points a year over the swap (P = 0.995), but the stack's maximum drawdown is 15.7 points *deeper* than the swap's (-40.5% against -24.7%), so under the one bar it is a tie (H3). Decision 8 fails too: of the 13 hunt cells rebuilt, two (yearly rebalancing and a volatility filter on the signal) undo the final portfolio inside 2000-2026 (H8).
- **The other three misses go the other way**: the post called the UPRO slice against the factors (H5b) and the ±2% band against a plain SMA200 (H6) preferences, and the second trend manager (H12) a premise, not a backtest result; the one bar gives each a "holds" (P = 0.86, 0.98 and 0.88). The first is a better result for the post than it claimed; the band's is a bootstrap of one path, not an overfit test (decision 10 is study trend-sleeve/000's, and 3 of its 40 SPA p-values are below 0.05 where the post says 0.10 to 1.00).
- **The edge over SPY is not established, as the post says, and more strongly**: the information ratio against SPY is 0.54 on daily active returns (0.58 monthly; 0.62 monthly on the post's window, where the post has 0.63) with t = 2.8 daily, and it stays significant only up to 4 independent trials (6 on the post's window, against the post's 59). With the 1,138,960 trials of the four-post series the deflated p is 0.98; at the post's own n of 59 it is 0.32.
- **The required gates are not met**: the deflated Sharpe at the family's n of 116 has p = 0.122 and the last three months (-15.1%, to 2026-11-27) fail the forward stress. Every number from 2000 is in-sample, most of it is simulated, and JPFP launched on 2026-05-27, so the post (and this study) treats it as RSST. The author's later portfolios (the F5 of 2026-11-06 among them) are later studies of this series and are not run here.

## Why

Post #13 on r/LETFs (2026-10-29) is the last of a four-post series on return stacking. It states the portfolio the author runs, with a table of results, and numbers twelve decisions ("How I got here"), each linked to the post that tested it. It also admits two things: that it held ex-US to an 80% bootstrap bar while adopting the UPRO slice at a PBO of 0.99, and that the edge over SPY is not statistically established once all the trials of the series are counted.

This study puts both admissions to a test. It rebuilds the portfolio and its alternatives on the market store, reads every decision under **one bar** written before the first run, tests every decision against the alternative the post rejected, which the post says it did not do with one rule (the earlier posts and studies static-leverage/003, static-leverage/004, return-stacking/004 and trend-sleeve/000 tested most of them one at a time, each with its own bar), reads decisions 4 and 10 from the summaries of studies static-leverage/003 and trend-sleeve/000, and counts every trial of the series against the edge over SPY.

Fifteen hypotheses (H1 to H14, with H5 split in two) with bars were registered in `meta.yaml` before the first run, in family `stack-final-portfolio` with 116 configurations looked at (25 of this study's own and 91 of the post's overnight hunt that are not rebuilt; the ledger rows are in `studies/TRIALS.csv`). The bars were set after reading the post, the legacy study and the summaries of studies static-leverage/003, return-stacking/004 and trend-sleeve/000: they test the rebuild and the one-bar reading, not a fresh claim.

## Data & method

- **Data**: total-return series of the market store (`oq_data.store`, through `oq_tools.core.backtest.load_prices`): each fund is its real series from launch, spliced by returns onto the simulation that stands for it before (RSST: RSSTSIM, study return-stacking/000; GDE: GDESIM; UPRO: UPROSIM less 0.91% a year before 2009-06-26; IEF: IEFSIM less 0.15% before its launch). The base day is 1999-12-31 and the last session is 2026-11-27 (6,768 sessions); the post ends on 2026-09-30, so a **parity run on the post's window** is kept next to the base run.
- **The slice** is study return-stacking/004's code, loaded from its file and never copied or edited; the signal is `oq_tools.signals.ma_signal(SPYSIM, 200, enter=0.02, exit=0.02)` computed on SPY's full history (off during warm-up), read at the close of t and traded at the close of t+1; each trade costs 5 bps a side; the portfolio goes back to target on the last close of each month and on switch days.
- **JPFP**: launched on 2026-05-27, so, as the post does, the base portfolio treats it as RSST (30 RSST + 15 JPFP is the same series as 45 RSST; the run checks the identity to 1e-15). Decision 12 uses an explicit proxy: JPFP = SPY + DBMFSIM - CASHX, less 0.59% a year (JPFP's expense ratio, because DBMFSIM is gross of fees), with the real fund's returns spliced on from 2026-05-28.
- **Taxes**: the Brazilian rule (Law 14,754): 15% of the net gain realised in each calendar year, average cost, paid on the first session of the next year, final sale deferred; the "after tax" curve is the `net` one of `oq_tools.core.sim.simulate`. SPY is buy-and-hold with no tax.
- **One bar for every decision**: P(CAGR of the choice > CAGR of the alternative) from a paired stationary bootstrap of monthly returns (2,000 paths, mean block 12 months, seed 0), on the after-tax curves. The verdict is **holds** if P ≥ 0.80 and the choice's maximum drawdown is not deeper than the alternative's by more than 2 points; **undoes** if P ≤ 0.20 and it is not shallower by 2 points; **tie** otherwise (a preference, not a finding). Decisions 5a, 6 and 9 are risk brakes: a drawdown at least 2 points shallower (6: or at most half the switches) with P ≥ 0.20 also holds.
- **Costs and stress**: 5 bps a side; 2x and 3x; one session later; yearly rebalancing. The re-check scenarios (windows, long simulations, a global index, gold at -9.1% real, gold and trend falling with stocks, SPY levered to the portfolio's volatility) are listed under "The post's re-check".
- **Expense ratios** follow studies static-leverage/002, return-stacking/000, static-leverage/003 and return-stacking/004 (`er_rules` reused); the DBMF and KMLM overlaps were measured before the first run (DBMF in the table below; KMLM: correlation 0.942, CAGR gap +0.03 points, deducted 0, in `meta.yaml`). Drawdowns inside a window (2000-02, 2008, Covid, 2022) are the deepest fall from the running peak of the window, the post's measure. The simulated DBMF is gross of fees; KMLMSIM already carries the cost.

| item | value |
|---|---|
| base window | 1999-12-31 to 2026-11-27 |
| parity window | 1999-12-31 to 2026-09-30 |
| sessions | 6,768 |
| first DBMFSIM return | 2000-01-04 |
| real JPFP from | 2026-05-28 |
| CPI CAGR since 1999-12 | 2.62% |
| DBMF overlap rule | corr 0.896, CAGR gap +1.25 pp, deducted 0.85 |

The parity run compares 103 cells with the numbers printed in the post. The 81 cells of the Results table, the slice, the calendar years, the bug and the trend legs use the tolerances registered in `meta.yaml` (CAGR 0.3 points, Sharpe 0.03, volatility 0.5 points, drawdown 2 points, wealth ratios 0.05, window CAGR 0.5 points, switches 0.5 a year); the 22 re-check, gate and series cells use tolerances fixed in the code before the first run, wider than those (1 point for a re-check CAGR or edge, 0.10 for the bootstrap Sharpe interval, 0.15 for the PBO, 0.10 for the information ratio, 0.5 for its t, 30 for the largest n; the column `tolerance` of `results/parity.csv` has each one).

| group | cells | within the tolerance | outside |
|---|---:|---:|---:|
| table | 52 | 50 | 2 |
| slice | 12 | 12 | 0 |
| years | 9 | 8 | 1 |
| bug | 2 | 2 | 0 |
| recheck | 15 | 12 | 3 |
| gates | 4 | 4 | 0 |
| series | 3 | 2 | 1 |
| trend legs | 6 | 6 | 0 |
| all | 103 | 96 | 7 |

Five of the 22 re-check and gate cells are inside their own tolerance and outside the registered one (0.3 points for a CAGR or an edge, 0.03 for a Sharpe; a range keeps its half width), and are listed here and not counted as outside above:

| group | cell | post | rebuilt | registered tolerance |
|---|---|---|---|---|
| recheck | edge start_2003 | 0.0665 | 0.058 | 0.0075 |
| recheck | edge end_2019 | 0.0665 | 0.05506 | 0.0075 |
| recheck | edge without_2008 | 0.0665 | 0.05292 | 0.0075 |
| recheck | edge over VT | 0.082 | 0.0731 | 0.003 |
| gates | bootstrap Sharpe interval, low | 0.26 | 0.2093 | 0.03 |

## The portfolio

On the post's window (1999-12-31 to 2026-09-30) the rebuilt columns agree with the post's table: all 52 cells of the table but two (the wealth ratios) are inside the tolerance, the drawdown of every episode included, and the slice itself reproduces cell for cell (12 of 12): 40 switches in 26.7 years, 20 periods in IEF, on UPRO on 74.6% of the days, and the look-through of the table in the post (with the signal on 136.5% S&P 500, 45% trend, 31.5% gold, 213% gross; off, 76.5%, 45%, 31.5%, 20% Treasuries, 173%).

Rebuilt on the post's window, post -> rebuilt in each cell (the last column is SPY; "40/40/20 -> IEF" is the post's pick before the re-check):

| row | FINAL | R40_IEF | NOB | SPY |
|---|---|---|---|---|
| CAGR before tax | 15.4% -> 15.4% | 15.6% -> 15.6% | 13.5% -> 13.5% | 8.3% -> 8.3% |
| CAGR after tax | 14.2% -> 14.2% | 14.4% -> 14.4% | 12.7% -> 12.7% | 8.3% -> 8.3% |
| Max drawdown after tax | -40.5% -> -40.5% | -40.6% -> -40.6% | -47.7% -> -47.7% | -55.1% -> -55.1% |
| Sharpe after tax | 0.70 -> 0.70 | 0.71 -> 0.71 | 0.67 -> 0.67 | 0.48 -> 0.48 |
| x SPY's wealth (rolling 3-20y) | 2.12 -> 2.03 | 2.17 -> 2.07 | 1.55 -> 1.53 | 1.00 -> 1.00 |
| $10k became | 350,000 -> 352,559 | 364,000 -> 367,185 | 242,000 -> 244,450 | 85,000 -> 85,260 |
| Worst 10-year CAGR | 7.5% -> 7.4% | 7.8% -> 7.7% | 6.8% -> 6.8% | -1.8% -> -1.8% |
| Median 10-year CAGR | 15.2% -> 15.2% | 15.3% -> 15.3% | 12.8% -> 12.8% | 9.8% -> 9.8% |
| 2000-02 drawdown | -32.8% -> -33.0% | -33.4% -> -33.5% | -27.0% -> -26.8% | -47.4% -> -47.4% |
| 2008 drawdown | -40.1% -> -40.1% | -40.6% -> -40.6% | -47.7% -> -47.7% | -55.1% -> -55.1% |
| Covid drawdown | -33.9% -> -33.9% | -33.9% -> -33.9% | -37.1% -> -37.0% | -33.7% -> -33.7% |
| 2022 drawdown | -22.0% -> -22.0% | -23.4% -> -23.4% | -18.9% -> -18.9% | -24.4% -> -24.4% |
| Switches per year | 1.5 -> 1.5 | 1.5 -> 1.5 | 0.0 -> 0.0 | 0.0 -> 0.0 |

On the base window (to 2026-11-27, two months more than the post) the same portfolios give:

| portfolio | CAGR before tax | CAGR after tax | Max DD | Sharpe | x SPY | $10k | worst / median 10y | Covid | 2022 | switches/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| 30 RSST + 15 JPFP / 35 GDE / 20 slice | 14.7% | 13.6% | -40.5% | 0.66 | 2.02 | 305,718 | 7.4% / 15.2% | -33.9% | -22.0% | 1.5 |
| 40 RSST / 40 GDE / 20 slice, exit IEF | 14.8% | 13.7% | -40.6% | 0.67 | 2.06 | 317,426 | 7.7% / 15.3% | -33.9% | -23.4% | 1.5 |
| 50 RSST / 30 GDE / 20 AVUV | 13.0% | 12.2% | -47.7% | 0.65 | 1.52 | 222,418 | 6.8% / 12.8% | -37.0% | -18.9% | 0.0 |
| FINAL, exit T-bills | 14.3% | 13.2% | -41.8% | 0.65 | 1.94 | 283,294 | 6.8% / 14.9% | -34.2% | -20.1% | 1.5 |
| JPFP as a proxy (SPY + DBMF - cash) | 14.9% | 13.8% | -40.1% | 0.68 | 2.09 | 320,158 | 7.5% / 15.5% | -34.5% | -22.1% | 1.5 |
| SPY | 8.1% | 8.1% | -55.1% | 0.46 | 1.00 | 81,436 | -1.8% / 10.0% | -33.7% | -24.4% | 0.0 |

![Growth of 1 after the 15% tax](assets/fig01-growth-after-tax.png)

![Drawdowns after tax](assets/fig02-drawdowns.png)

The base window has two more months, and SPY falls 4.5% from 2026-09-30 to 2026-11-27; the final portfolio loses 15.1% before tax in the last three months (2026-08-27 to 2026-11-27, the forward stress below), and the two months after the post's window account for its base-window CAGR (13.56%) being 0.7 points below the post-window one (14.25%). The 10-year window CAGR runs from 7.4% (worst, ending 2010-01-29) to 21.9% (best); SPY's worst is -1.8%. Against SPY day by day (after tax), the portfolio's wealth ratio is above 1 on 96.4% of the days, its minimum is 0.93 (2001-02-15) and its largest relative drawdown, from the ratio's own peak, is -19.9%; in rolling 5-year windows it ends ahead of SPY 86.9% of the time, in 10-year windows always (5.2 and 2.6 independent windows, so these are few trials).

![The slice: SPY, its SMA200 and the band](assets/fig03-slice-timeline.png)

![What each $1 buys](assets/fig04-exposure.png)

![10-year CAGR by window end](assets/fig06-ten-year.png)

![Calendar-year returns](assets/fig07-calendar-years.png)

It beats SPY in 18 of the 27 calendar years from 2000 (the post: 19 of 27 to September 2026), and it does not help in 2022 (-17.9% against -18.1%).

## The twelve decisions under one bar

Each row is the choice (C) against the alternative the post rejected (A), after tax, on the base window. The last column is what `meta.yaml` registered before the run; where it differs from the measured verdict the hypothesis fails.

| # | decision | C | against A | P(CAGR C > A) | dCAGR (pp) | dMaxDD (pp) | verdict | registered |
|---|---|---|---|---|---|---|---|---|
| 1 | baseline SPY | 30 RSST + 15 JPFP / 35 GDE / 20 slice | SPY | 1.000 | +5.45 | +14.7 | holds | holds |
| 2 | ex-US no | 30 RSST + 15 JPFP / 35 GDE / 20 slice | RSIT 10 (20 RSST + 15 JPFP + 10 RSIT) | 0.934 | +0.32 | +0.8 | holds | holds |
| 3 | stack, do not swap | 30 RSST + 15 JPFP / 35 GDE / 20 slice | swap (halves of SPY and the legs) | 0.995 | +3.56 | -15.7 | tie | holds |
| 5a | leverage only behind a signal | 30 RSST + 15 JPFP / 35 GDE / 20 slice | UPRO fixed 20% | 0.818 | +1.60 | +24.2 | holds | holds |
| 5b | the slice instead of the factors | 30 RSST + 15 JPFP / 35 GDE / 20 slice | AVUV 10 / SPMO 10 instead of the slice | 0.861 | +1.12 | +6.2 | holds | tie |
| 6 | the +-2% band | 30 RSST + 15 JPFP / 35 GDE / 20 slice | plain SMA200, no band | 0.984 | +0.94 | +1.3 | holds | tie |
| 9 | exit into IEF | 30 RSST + 15 JPFP / 35 GDE / 20 slice | exit into T-bills | 0.980 | +0.32 | +1.3 | holds | not undoes |
| 11a | less gold: GDE 40 | 30 RSST + 15 JPFP / 35 GDE / 20 slice | GDE 40 (25 RSST + 15 JPFP) | 0.203 | -0.16 | +0.1 | tie | tie |
| 11b | less gold: GDE 30 | 30 RSST + 15 JPFP / 35 GDE / 20 slice | GDE 30 (35 RSST + 15 JPFP) | 0.797 | +0.16 | +0.1 | tie | tie |
| 12 | two trend managers | JPFP as a proxy (SPY + DBMF - cash) | 45 RSST / 35 GDE | 0.877 | +0.19 | +0.4 | holds | tie |

![The decisions under one bar](assets/fig05-decisions.png)

Decision by decision (decisions 4 and 10 are read from other studies, below):

1. **Baseline SPY: holds** (H1). 13.56% against 8.11%, a drawdown 14.7 points shallower, P = 0.9995.
2. **Ex-US, no: holds** (H2). RSIT 10% (20 RSST + 15 JPFP + 10 RSIT) makes 13.23% against 13.56%, P = 0.934, a drawdown 0.8 points deeper. The post's P = 0.04 for RSIT is the same finding seen from the other side.
3. **Stack, do not swap: tie, H3 fails.** The swap (half SPY and half the trend or gold leg, in the same weights) has a CAGR of 9.99% and a maximum drawdown of -24.7%; the stack has 13.56% and -40.5%. Stacking is worth 3.56 points a year and costs 15.7 points of drawdown: that is a choice of return over drawdown, not a free lunch, and the one bar does not call it a finding.
4. **Dynamic allocation, no** (H4, cited from study static-leverage/003; passes). The track that re-picks the best of 938 dynamic rules each December makes 10.89% after tax out of sample against 13.73% for the fixed 50 RSST / 30 GDE / 20 AVUV mix (2.84 points less; the PBO of the 938 rules is 0.869). The post has 9.1% against 15.2%; study static-leverage/003's own figures are the ones used here.
5. **Leverage only with a signal.** Fixed UPRO at 20% in place of the slice makes 11.95% with a maximum drawdown of -64.6% (the post: -64% against -43%): the slice **holds** as a risk brake (5a: P = 0.82, a drawdown 24.2 points shallower). The slice against the factors (AVUV 10 / SPMO 10) **holds** too (5b, 13.56% against 12.43%, P = 0.86, a drawdown 6.2 points shallower; the post called it a tie at P = 0.78), and H5b fails because it was registered as a tie.
6. **The ±2% band: holds, H6 fails.** Against the plain SMA200 the band makes 0.94 points more (P = 0.98), a drawdown 1.3 points shallower and 23% of the switches. The post called it a preference because of the PBO of 0.73 it quotes in its re-check section (not recomputed here); whether the band is overfit is decision 10's question, not the bootstrap's. The part outside the era (EMA125 ±5% against SMA200 in 1928-1999) is study return-stacking/004's: 14.35% against 18.31%.
7. **The warm-up bug**: computing the SMA only from the first day of the panel inflates the after-tax CAGR of FINAL by 0.34 points (0.35 on the post's window: 14.59% against 14.25%). On the post's own comparison, the 40/40/20 with T-bills on its window, it is 14.40% against 14.10% (+0.31 points; the post: 14.4% against 14.07%). H7 passes. The panel-only slice first turns on at 2002-03-11 here (the post says it sat in cash until about October 2000, the end of the warm-up).
8. **The hunt of 104 found nothing: H8 fails.** One cell per hunt hypothesis that the frame can run (13), each against the final portfolio, under the one bar: 1 holds, 10 tie and **2 undo** the final portfolio inside 2000-2026 (yearly rebalancing: +0.38 points of CAGR and a drawdown 1.3 points shallower; a volatility filter at 25% on the signal: +0.25 points). The post's grounds for dropping them cannot be tested here: the filters were designed after looking at Covid and lost on 1962-2026 data (the frame starts in 1999), and most of the yearly gain is, in the post's reading, UPRO drifting above 20%, which the cell does not separate. So what is left is: in this window two of the post's rejected ideas are at least as good. Two tie cells matter for decision 3's drawdown cost: holding GDE as GLD when the signal is off (H3) has a maximum drawdown of -30.2%, 10.3 points shallower, for 0.14 points less CAGR, and the exit into KMLM (H15) is 4.1 points shallower for 0.07 points less.
9. **The exit, IEF instead of T-bills: holds** (H9). +0.32 points (the post: +0.31), a drawdown 1.3 points shallower (-41.8% to -40.5%), P = 0.98. Study return-stacking/004's slice alone since 1962: 15.58% with IEF against 14.34% with T-bills.
10. **Is ±2% overfit?** (H10, cited from study trend-sleeve/000; passes as registered). The Reality Check does not reject in any of the ten universes (smallest p = 0.235) and SMA200 ±2% sits 0.74 points below the best cell of the plateau block (the plateau runs from 14.67% to 18.62%). The SPA p-values are not 0.10 to 1.00 as the post says: the smallest is 0.022, and 3 of the 40 (ten universes, four statistics each) are below 0.05, about what chance gives among 40 tests at 5%.
11. **Less gold: tie, as registered** (H11). GDE 40 makes 13.71% against 13.56% (P for the final portfolio = 0.203; the post's -0.17 points becomes -0.16), GDE 30 makes 13.40% (P = 0.797); both with the same drawdown within 0.1 points.
12. **Two trend managers: holds, H12 fails.** The proxy portfolio (JPFP = SPY + DBMFSIM - CASHX less 0.59%) makes 13.75% against 13.56% for 45 RSST (P = 0.88, a drawdown 0.4 points shallower). This does not test the diversification premise (the post gives it as a premise, not a backtest result): the two legs are two different simulations (DBMFSIM is a gross-of-fee recipe, RSSTSIM a fit), and a 0.2-point gap between them is what they differ by. The real JPFP has 127 daily returns of history and a trend-leg correlation with RSST of 0.44 over 22 weeks (95% interval 0.02 to 0.73), not enough to tell it from MATE's 0.66.

The hunt cells, the warm-up bug and the numbers read from other studies:

| cell | P(CAGR FINAL > cell) | cell CAGR | cell Max DD | dCAGR FINAL - cell (pp) | dMaxDD (pp) | Covid | verdict |
|---|---|---|---|---|---|---|---|
| H1 vol target 60% / 21 d | 0.333 | 13.6% | -40.4% | -0.08 | -0.1 | -33.0% | tie |
| H2 exit ZROZ | 0.320 | 13.7% | -38.4% | -0.16 | -2.1 | -34.9% | tie |
| H2 exit TLT | 0.504 | 13.5% | -39.8% | +0.01 | -0.7 | -34.1% | tie |
| H3 GDE to GLD when off | 0.580 | 13.4% | -30.2% | +0.14 | -10.3 | -28.6% | tie |
| H4 gold trend SMA150 | 0.859 | 12.8% | -41.4% | +0.71 | +0.9 | -34.8% | holds |
| H5 yearly rebalance | 0.002 | 13.9% | -39.2% | -0.38 | -1.3 | -33.9% | undoes |
| H6 3 closes in a row | 0.711 | 13.4% | -40.8% | +0.18 | +0.3 | -35.2% | tie |
| H7 slice 35 | 0.245 | 14.1% | -39.0% | -0.51 | -1.5 | -33.9% | tie |
| H8 DBMF 10 | 0.818 | 13.2% | -35.6% | +0.32 | -4.9 | -31.5% | tie |
| H11 SSO 30 for UPRO 20 | 0.959 | 12.8% | -36.0% | +0.73 | -4.5 | -30.7% | tie |
| H13 back after 5 closes | 0.227 | 13.8% | -38.5% | -0.22 | -2.0 | -31.5% | tie |
| H14 vol filter 25% | 0.065 | 13.8% | -40.3% | -0.25 | -0.2 | -31.5% | undoes |
| H15 exit KMLM | 0.593 | 13.5% | -36.4% | +0.07 | -4.1 | -33.2% | tie |

| window | portfolio | corrected | bugged | gain from the bug (pp) | first day on (corrected / bugged) |
|---|---|---|---|---|---|
| base | 30 RSST + 15 JPFP / 35 GDE / 20 slice | 13.56% | 13.90% | +0.34 | 1999-12-31 / 2002-03-11 |
| base | 40 / 40 / 20, exit T-bills | 13.39% | 13.70% | +0.30 | 1999-12-31 / 2002-03-11 |
| parity | 30 RSST + 15 JPFP / 35 GDE / 20 slice | 14.25% | 14.59% | +0.35 | 1999-12-31 / 2002-03-11 |
| parity | 40 / 40 / 20, exit T-bills | 14.10% | 14.40% | +0.31 | 1999-12-31 / 2002-03-11 |

| decision | number | value | source |
|---|---|---|---|
| d4 | c1_after_tax_cagr | 0.1089 | static-leverage/003-return-stacking-10626-mixes#dynamic.tracks.C1.net.cagr |
| d4 | nob_after_tax_cagr | 0.1373 | static-leverage/003-return-stacking-10626-mixes#dynamic.tracks.NOB.net.cagr |
| d4 | pbo_10_blocks | 0.869 | static-leverage/003-return-stacking-10626-mixes#dynamic.pbo.n_blocks_10.pbo |
| d4 | rules | 938 | static-leverage/003-return-stacking-10626-mixes#dynamic.rules.n |
| d6_era | ema125_5_cagr_1928_1999 | 0.1435 | return-stacking/004-return-stacking-part2#hypotheses.H4.ema_5 |
| d6_era | sma200_cagr_1928_1999 | 0.1831 | return-stacking/004-return-stacking-part2#hypotheses.H4.sma |
| d9_slice | ief_cagr_1962 | 0.1558 | return-stacking/004-return-stacking-part2#sleeve.ief.cagr |
| d9_slice | tbills_cagr_1962 | 0.1434 | return-stacking/004-return-stacking-part2#sleeve.tbills.cagr |
| d10 | anchor_gap_sma200_2 | 0.007422 | trend-sleeve/000-sma200-band-overfit#hypotheses.H1.anchor_gaps.SMA200 +-2% |
| d10 | plateau_min | 0.1467 | trend-sleeve/000-sma200-band-overfit#plateau.min |
| d10 | plateau_max | 0.1862 | trend-sleeve/000-sma200-band-overfit#plateau.max |
| d10 | spa_p_min | 0.022 | trend-sleeve/000-sma200-band-overfit#hypotheses.H4.p_min |

## The post's re-check

The post's re-check tested the 40/40/20 -> T-bills version; here every scenario is run on the final portfolio after tax, against SPY on the same days.

| scenario | FINAL CAGR | SPY CAGR | edge (pp) | FINAL max DD | SPY max DD |
|---|---|---|---|---|---|
| full | 13.6% | 8.1% | +5.4 | -40.5% | -55.1% |
| start 2003 | 16.5% | 11.2% | +5.3 | -40.5% | -55.1% |
| end 2019 | 11.6% | 6.1% | +5.5 | -40.5% | -55.1% |
| end 2021 | 13.7% | 7.6% | +6.2 | -40.5% | -55.1% |
| without 2008 | 15.2% | 10.4% | +4.8 | — | — |
| sim 1988 2026 | 16.2% | 11.3% | +4.9 | -39.9% | -55.1% |
| sim 1988 2026 parity | 16.7% | 11.5% | +5.2 | -39.9% | -55.1% |
| no trend 1970 1999 | 14.2% | 13.6% | +0.6 | -43.9% | -44.9% |
| half trend 1988 1999 | 18.2% | 19.0% | -0.8 | -24.4% | -19.2% |
| full trend 1988 1999 | 20.5% | 19.0% | +1.6 | -21.7% | -19.2% |
| gold real | 8.1% | 8.1% | +0.0 | -44.5% | -55.1% |
| co fall | 11.5% | 8.1% | +3.4 | -49.8% | -55.1% |
| co fall zero | 9.5% | 8.1% | +1.4 | -51.3% | -55.1% |

- **Windows** (the table is the base window; the cells compared with the post are on its window, to 2026-09-30): the edge over SPY is 4.8 to 6.2 points a year on the base window and 5.3 to 6.2 on the post's (start 2003: 5.8; end 2019: 5.5; end 2021: 6.2; without 2008: 5.3), inside the tolerance of the post's 6.2 to 7.1 range for each window.
- **Long simulations**: 1988-2026 on the simulated trend leg (KMLMSIM until 2000, DBMFSIM after) the edge is 4.9 points. Outside 2000-2026 the edge is thin: 0.6 points in 1970-99 without a trend leg (the post: 1.8), -0.8 and +1.6 in 1988-99 with half and the whole trend leg (the post: 2.0 and 5.1, for 1985-99; KMLMSIM starts on 1987-12-31, so the window here is 1988-99), and the maximum drawdown is about SPY's in 1970-99 (-43.9% against -44.9%) and worse in 1988-99 with the half leg (-24.4% against -19.2%). The post's "partly" holds, and more than it says. The three cells are outside the tolerance and the cause was not isolated: the window (1988 against 1985), the portfolio (the post tested the 40/40/20 with T-bills; the 1970-99 cell has no trend leg at all) and the simulations differ.
- **Against a global index** (VT, built as study static-leverage/001): the edge is 6.9 points a year on the base window and 7.3 on the post's (the post: 8.2); SPY itself beats VT by 1.4 points, so most of the edge is not "the US beat the world".
- **Gold at -9.1% a year real** (the 1980-2001 pace, the gold leg keeping its noise): on the base window the portfolio's after-tax CAGR is 8.11%, level with SPY's, with a drawdown 10.6 points shallower; on the post's window it is 8.77% against SPY's 8.34%, an edge of 0.4 points against 5.9 for the unstressed portfolio (the post has 8.5% against 8.3%).
- **Gold and trend falling with stocks** (0.3 times SPY's daily move whenever SPY is down 10% over 21 sessions): the drawdown is -49.8%, and -51.3% with every premium at zero; still shallower than SPY's -55.1%, as the post says (-49% to -51%), and the edge is 3.4 and 1.4 points on the base window (3.8 and 1.8 on the post's).
- **"It's just leverage"**: SPY levered to the portfolio's volatility (1.16 times) makes 9.03% with a maximum drawdown of -61.4% on the post's window, against 15.36% and -39.7% for the portfolio before tax (the post: 9.1% and -61% against 15.3% and -41%; on the base window 8.75% against 14.65%). P(the portfolio's CAGR is higher) = 0.9995. The levered SPY is not charged the 5 bps of its daily rebalancing (a shortcut that flatters it).

## The whole series: is the edge established?

The post says it is not: its information ratio of 0.63 (t = 3.3) is significant "only up to about 59 independent trials". Here the information ratio is read as the post does, before tax, on the daily active return against SPY, deflated with `oq_tools.validation` (the deflated Sharpe) by the number of trials of the series: the cumulative n of the five families of studies return-stacking/000, static-leverage/003, static-leverage/004, return-stacking/004, trend-sleeve/000 and this one.

| quantity | value |
|---|---|
| information ratio vs SPY, daily active return, before tax, base window to 2026-11-27 | 0.54 |
| information ratio vs SPY, monthly active return, before tax, base window to 2026-11-27 | 0.58 |
| t-statistic, daily active return, before tax, base window to 2026-11-27 | 2.8 |
| t-statistic, monthly active return, before tax, base window to 2026-11-27 | 3.0 |
| largest n of independent trials still significant (p < 0.05), before tax, base window to 2026-11-27 | 4 |
| deflated p at the series' n, before tax, base window to 2026-11-27 | 0.980 |
| deflated p at this study's family n, before tax, base window to 2026-11-27 | 0.407 |
| deflated p at the post's n (59), before tax, base window to 2026-11-27 | 0.316 |
| information ratio vs SPY, daily active return, before tax, parity window to 2026-09-30 | 0.58 |
| information ratio vs SPY, monthly active return, before tax, parity window to 2026-09-30 | 0.62 |
| t-statistic, daily active return, before tax, parity window to 2026-09-30 | 3.0 |
| t-statistic, monthly active return, before tax, parity window to 2026-09-30 | 3.2 |
| largest n of independent trials still significant (p < 0.05), before tax, parity window to 2026-09-30 | 6 |
| deflated p at the series' n, before tax, parity window to 2026-09-30 | 0.972 |
| deflated p at this study's family n, before tax, parity window to 2026-09-30 | 0.347 |
| deflated p at the post's n (59), before tax, parity window to 2026-09-30 | 0.263 |
| information ratio vs SPY, daily active return, after tax | 0.46 |
| information ratio vs SPY, monthly active return, after tax | 0.49 |
| t-statistic, daily active return, after tax | 2.4 |
| t-statistic, monthly active return, after tax | 2.6 |
| largest n of independent trials still significant (p < 0.05), after tax | 2 |
| deflated p at the series' n, after tax | 0.994 |
| deflated p at this study's family n, after tax | 0.573 |
| deflated p at the post's n (59), after tax | 0.477 |
| trials of the whole series (sum of the families' cumulative n) | 1,138,960 |
| family return-stacked-core-dial | 254 |
| family return-stacking-mix-search | 70,252 |
| family us-vs-ex-us-equity | 22 |
| family leveraged-sleeve-signal | 1,068,316 |
| family stack-final-portfolio | 116 |

The post's 0.63 reproduces as a **monthly** active-return ratio on the post's window (0.62), not as the daily one (0.58). Daily, base window: 0.54 with t = 2.8; the edge stays significant up to 4 independent trials (6 on the post's window), not the post's 59, and at the post's own n of 59 it is not significant (p = 0.32 base, 0.26 on the post's window). The cause of the gap to the post's 59 was not isolated: the post does not say how it deflated an information ratio, and on the monthly active return, the one that reproduces the 0.63, the t is 3.2 against the post's 3.3. H14 passes, as registered: with every trial of the series counted, the edge over SPY is not established, and after tax (0.46) it is a little weaker.

## The seven gates

The gates run on the final portfolio before tax (the post's convention: its gates read the pre-tax curve), with a PBO matrix of the 25 configurations of this study over 16 blocks, and the deflated Sharpe at the family's n of 116 (the ledger rows registered in `meta.yaml`, `ledger_rows: 28`).

| gate | pass |
|---|---|
| pbo | yes |
| dsr | no |
| walk_forward | yes |
| bootstrap | yes |
| cost_stress | yes |
| oos_block | yes |
| forward_stress | no |

The PBO is 0.367 (12,870 combinations), the walk-forward is positive in 7 of 8 windows, the 99.9% bootstrap interval of the Sharpe has a low of 0.21 (the post: 0.26), and the Sharpe barely moves at 2x and 3x costs (0.726 to 0.722). The deflated Sharpe has p = 0.122 at n = 116 (p = 0.869 at the program's 1,139,125 trials), so **the required gates are not met**: the last 12 months make +1.1% and pass the out-of-sample block, and the last three months (2026-08-27 to 2026-11-27, -15.1%) fail the forward stress. The registered probability of passing the required gates was 0.5% (the cell of the power table at or below the request: 20 years, Sharpe 0.5, 1,000 trials; the study's own 26 years, Sharpe 0.6 and 116 trials fall between its cells).

## Robustness

| version | CAGR before tax | CAGR after tax | Max DD after tax |
|---|---|---|---|
| base | 14.7% | 13.6% | -40.5% |
| cost 2x | 14.6% | 13.5% | -40.5% |
| cost 3x | 14.5% | 13.5% | -40.6% |
| one session later | 14.2% | 13.2% | -41.3% |
| yearly rebalance | 14.8% | 13.9% | -39.2% |

The base is not fragile to costs (2x and 3x cost 0.1 points of CAGR at most), and one session of delay costs 0.4 points after tax. Yearly rebalancing is better on both measures (+0.4 points, a drawdown 1.3 points shallower): decision 8's "undoes" cell.

| period | FINAL CAGR | SPY CAGR | gap (pp) | FINAL Max DD | SPY Max DD |
|---|---|---|---|---|---|
| 2000s | 7.6% | -0.8% | +8.4 | -40.5% | -55.1% |
| 2010s | 15.5% | 13.4% | +2.1 | -27.3% | -19.3% |
| 2020s | 19.3% | 14.1% | +5.2 | -33.9% | -33.7% |

The edge over SPY is the 2000s': +8.4 points a year, and a drawdown of -40.5% against -55.1%. In the 2010s the portfolio's maximum drawdown is -27.3% against SPY's -19.3%, and in the 2020s it is level (-33.9% against -33.7%): the "falls less" claim rests on the first decade.

![Long simulation, 1988 to 2026](assets/fig08-long-simulation.png)

## The funds in the stack, live

One of the post's comments, u/laurenthu's (who builds a portfolio tool), cites the real funds' drawdowns: GDE fell 30.9% between March and September 2022 on monthly closes, was underwater from February 2026 with a low of -16.0%, and RSST fell 17.1% from January to April 2025. They are re-read here from the store:

| window | dates | max DD, daily | max DD, monthly closes | last close vs peak |
|---|---|---|---|---|
| GDE_2022 | 2022-03-17 to 2022-12-30 | -32.1% | -30.8% | -22.2% |
| GDE_2026 | 2026-01-02 to 2026-09-30 | -22.7% | -16.0% | -16.3% |
| RSST_2025 | 2025-01-02 to 2025-04-30 | -29.2% | -17.0% | -19.0% |

The monthly-close numbers reproduce the comment (-30.8%, -16.0%, -17.0%), and the daily ones are deeper, as expected (-32.1%, -22.7%, -29.2%). GDE's maximum drawdown since its launch is -34.6%. The comment's advice, to size GDE from its real 2022 and 2026 drawdowns and not from the 26-year simulation, is not tested here; the 30 / 35 / 40 weights are a tie (decision 11) in the simulation.

The trend legs, r(fund) - r(SPY) + r(cash), against RSST's, weekly and daily (the first 22 weeks of JPFP, from its launch to 2026-10-23, and all the history the fund has):

| window | fund | weekly corr (95% interval) | daily corr |
|---|---|---|---|
| parity | JPFP | 0.44 (0.02 to 0.73), n = 22 | 0.57 (n = 103) |
| parity | MATE | 0.66 (0.33 to 0.85), n = 22 | 0.62 (n = 104) |
| all | JPFP | 0.65 (0.36 to 0.83), n = 27 | 0.58 (n = 127) |
| all | MATE | 0.79 (0.66 to 0.88), n = 50 | 0.71 (n = 237) |

JPFP's leg moves less with RSST's (0.44) than MATE's (0.66) over the 22 weeks, as the post says, but the interval is wide (0.02 to 0.73), the daily numbers (0.57 against 0.62) are close, and over the whole history of each fund (JPFP 27 weeks, MATE 50) it is 0.65 against 0.79.

## Hypotheses

| hypothesis | measured | registered | pass |
|---|---|---|---|
| H1 | verdict = holds; p = 1; cagr_gap = 0.0545; mdd_gap = 0.147 | holds | yes |
| H2 | verdict = holds; p = 0.934; cagr_gap = 0.00321; mdd_gap = 0.00794 | holds | yes |
| H3 | verdict = tie; p = 0.995; cagr_gap = 0.0356; mdd_gap = -0.157 | holds | NO |
| H4 | nob_minus_c1 = 0.0284; pbo = 0.869 | bar in meta.yaml | yes |
| H5a | verdict = holds; p = 0.818; cagr_gap = 0.016; mdd_gap = 0.242 | holds | yes |
| H5b | verdict = holds; p = 0.861; cagr_gap = 0.0112; mdd_gap = 0.0615 | tie | NO |
| H6 | verdict = holds; p = 0.984; cagr_gap = 0.00937; mdd_gap = 0.0128 | tie | NO |
| H7 | cagr_gain = 0.00342 | bar in meta.yaml | yes |
| H8 | cells = 13; holds = 1; tie = 10; undoes = 2 | bar in meta.yaml | NO |
| H9 | verdict = holds; p = 0.98; cagr_gap = 0.00321; mdd_gap = 0.0132 | not undoes | yes |
| H10 | rc_p_min = 0.235; spa_p_min = 0.022; spa_below_005 = 3; anchor_gap = 0.00742 | bar in meta.yaml | yes |
| H11 | G40 tie (P = 0.20); G30 tie (P = 0.80) | bar in meta.yaml | yes |
| H12 | verdict = holds; p = 0.877; cagr_gap = 0.00195; mdd_gap = 0.00367 | tie | NO |
| H13 | cagr = 0.136; spy_cagr = 0.0811; max_drawdown = -0.405; spy_max_drawdown = -0.551; wealth = 2.02 | bar in meta.yaml | yes |
| H14 | ir = 0.544; t = 2.82; n_series = 1138960; p = 0.98; max_trials_significant = 4 | bar in meta.yaml | yes |

Ten of the fifteen pass. The five that fail: H3 (the stack is a tie with the swap because of 15.7 points of drawdown), H5b, H6 and H12 (registered as ties, from the post's own reading; the one bar gives "holds") and H8 (two hunt cells undo the final portfolio inside 2000-2026). H3 and H8 are results against the post's choices; H5b, H6 and H12 are results in their favour that the bar did not expect.

## What changed vs the original post

| | Post | Rebuilt here | Why |
|---|---|---|---|
| Window | 1999-12-31 to 2026-09-30 | to 2026-11-27, with a parity run on the post's window | the store carries two more months, in which SPY falls 4.5% |
| JPFP | simulated as RSST | the same, with a proxy portfolio for decision 12 | JPFP launched on 2026-05-27; the real fund is spliced on only in the proxy |
| After-tax CAGR of the final portfolio | 14.2% | 14.25% on the post's window; 13.56% on the base | the two extra months |
| Information ratio against SPY | 0.63, t = 3.3, significant up to 59 trials | 0.62 monthly (0.58 daily), t = 3.2 monthly (3.0 daily), up to 6 trials on the post's window | the post's 0.63 reproduces as a monthly ratio; the n of 59 does not, cause not isolated |
| PBO / deflated Sharpe | 0.25 / p = 0.002 at 106 trials | 0.367 / p = 0.122 at 116 trials | the PBO matrix here is this study's 25 configurations; the post's is the hunt's grid; the trial counts differ (116 here) |
| Bootstrap low / 3x costs | 0.26 / 14.1% | 0.21 / 14.15% (on the post's window; 13.46% on the base) | the bootstrap low is not isolated |
| Rebalancing on a switch day | the slice alone moves | the whole portfolio goes back to target | a documented rule of the engine here |
| UPRO before 2009 | the reference site's 3x simulation | UPROSIM less 0.91% a year | the simulation carries no fee |
| Hunt | 104 trials, nothing passed | 13 cells rebuilt, 2 undo the final portfolio | the post's 1962 and 1988-99 checks are not rebuilt |
| Drawdown of an episode | the deepest fall inside the window | the same (a first version measured from the window's first day; corrected) | study return-stacking/004's helper measures from the first day; the post's rows reproduce with the running peak |
| Dynamic rules (decision 4) | 944 rules, 9.1% against 15.2% | 938 rules (study static-leverage/003), 10.89% against 13.73% | study static-leverage/003's own count and figures are cited |
| EMA125 ±5% against SMA200 in 1928-99 (decision 6) | 15.2% against 19.4% | 14.35% against 18.31% (study return-stacking/004) | not isolated; the direction is the same |
| Switches of the plain SMA200 (decision 6) | 5.5 a year | about 6.6 a year (1.52 switches of FINAL over a ratio of 0.23) | not isolated |

Of the 103 compared numbers, 7 are outside the tolerance (the re-check cells and the 3x-cost cell are computed on the post's window, as the table cells are):

| group | cell | post | rebuilt | tolerance |
|---|---|---|---|---|
| table | FINAL: wealth | 2.12 | 2.027 | 0.05 |
| table | R40_IEF: wealth | 2.17 | 2.069 | 0.05 |
| years | calendar years ahead of SPY (of 27) | 19 | 18 | 0 |
| recheck | 1970-99 without trend: edge | 0.018 | 0.006106 | 0.01 |
| recheck | 1988-99 half trend leg: edge | 0.02 | -0.008231 | 0.01 |
| recheck | 1988-99 full trend leg: edge | 0.051 | 0.01555 | 0.01 |
| series | largest n still significant (before tax, parity window) | 59 | 6 | 30 |

- **Table (2 cells)**: the wealth ratio over SPY of the final portfolio and of the 40/40/20 (2.03 and 2.07 against 2.12 and 2.17, in the direction of study return-stacking/004's 1.99 against 2.08; cause not isolated). A first version of the run measured the drawdown of each episode as the fall from the window's first day (study return-stacking/004's helper); the post's is the deepest fall from the running peak inside the window, and with that measure every drawdown cell of the table reproduces (it had put NOB's 2022 at -12.0% against the post's -18.9%).
- **Years (1 cell)**: 18 calendar years ahead of SPY against 19; not isolated (2004 is the closest call: the portfolio trails SPY by 0.16 points that year).
- **Re-check (3 cells)**: the edge in 1970-99 without trend and in 1988-99 with half and the whole trend leg; the rebuilt edge is smaller than the post's in all three, and the cause was not isolated (see the long simulations above).
- **Series (1 cell)**: the largest n still significant, 6 against 59.

Not rebuilt: the forward estimate (0.7-6.7% against 2.8-6.2% for SPY, a valuation model that is not in the database); the out-of-sample haircut of the slice (58% retained in part 3, 48-49% in the re-check); the Japan scenario (EWJ starts in 1996-03); the 29 probes of the reference site (study foundation/001); the 1988-99 holdout of the hunt and the proxy correlation of part 1 (study return-stacking/000 owns the RSST proxy); the hunt cells H9, H10, H12, H16 and H17; the tax model checks (payment date, currency conversion, dividend withholding).

## Conclusion / what I'd run

The portfolio does what the post says in this sample: it beats SPY on CAGR and drawdown (13.56% against 8.11%, -40.5% against -55.1%), its neighbours are ties (GDE 30, GDE 40), the UPRO slice and the ±2% band are not undone by the bootstrap, and the portfolio keeps a smaller edge when gold and trend fall with stocks (it loses the edge in the gold-at-minus-9.1% scenario, keeping a shallower drawdown). What the study adds is the cost the post does not put on the table: **the stack is not simply better than the swap**. It makes 3.6 points more a year with a maximum drawdown 15.7 points deeper than the swap's, so the choice is a preference for return. And two of the ideas the post rejected, a yearly rebalance and a volatility filter on the signal, do at least as well in 2000-2026; the post's grounds for rejecting them live outside this frame. If 15.7 points of drawdown matter more than a tenth of a point of CAGR, two tie cells address it, GDE held as GLD when the signal is off (-30.2% maximum drawdown) and the exit into KMLM (-36.4%), neither tested outside this window.

The edge over SPY is not established: a 2.8 t-statistic on 27 years that every later choice was made on, against a series of more than a million trials. If the premise is that trend and gold keep beating T-bills, the shape (30 / 15 / 35 / 20 with the SMA200 ±2% slice and IEF off) is hard to improve on in this sample; if it is not, nothing here shows it. Sizing GDE from its real drawdowns of 2022 and 2026 (30.8% and 16.0% on monthly closes) rather than from the simulation, as the comment suggests, is not tested here.

I would run it with contributions as the rebalancing (new money to whatever is below target, the 20% slice moving as a block on a switch), not with monthly sales, which the backtest does; the tax effect of rebalancing with contributions instead of sales was not tested. I would not size JPFP above the 15% the post uses until it has two years of history, and I would not call the result "14%": the figure after the last two months is 13.6%, and the post expects much less.

**Fund due diligence (Rule 6).** The funds this portfolio holds, read on 2026-12-09, with the date of each figure. A search on 2026-12-09 found no net-assets figure newer than the ones below for RSST, GDE and UPRO, so those are older than a month and are marked as such; they are the latest available, not current. SPY is only the signal; MATE is a historical series in the trend-leg comparison and is not held.

| Fund | Role | Expense ratio | Net assets | Inception | Source | What to watch |
|---|---|---:|---:|---|---|---|
| RSST | 30% stock plus trend | 0.99% | US$528.93M, trailing returns as of 2026-09-09 (Yahoo Finance; older than a month) | 2023-09-05 | [Yahoo Finance quote](https://finance.yahoo.com/quote/RSST/), read 2026-12-09 | young fund; the listings found disagree on its size (US$292M to US$634M, undated); trend futures drag in equity rallies; a change of manager or mandate would break the thesis (the reason for the JPFP split) |
| JPFP | 15% stock plus trend | 0.59% | US$142M on 2026-12-01 (the post: about US$33M) | 2026-05-27 (the first session in the store is 2026-05-28) | [stockanalysis.com](https://stockanalysis.com/etf/jpfp/), read 2026-12-09 (aggregator) | five months of history, so every backtest number models it as RSST; it grew four-fold since the post |
| GDE | 35% stock plus gold | 0.20% | US$495.95M on 2026-06-30 (the issuer's fact sheet); US$431.57M on 2026-07-17 (Pensions & Investments); both older than a month | 2022-03-17 | [WisdomTree GDE page](https://www.wisdomtree.com/investments/etfs/capital-efficient/gde), read 2026-12-09 | real drawdowns of -30.8% (2022) and -16.0% (2026) on monthly closes; gold futures add leverage |
| UPRO | the "on" asset of the slice | 0.89% | US$5.45B on 2026-09-18 (aggregator; older than a month) | 2009-06-25 | [Yahoo Finance quote](https://finance.yahoo.com/quote/UPRO/), read 2026-12-09 | 3x the daily S&P 500 return: other holding periods differ materially; the study deducts 0.91% a year before launch |
| IEF | the "off" asset of the slice | 0.15% | about US$44.1B on 2026-11-11 | 2002-07-22 | [iShares IEF page](https://www.ishares.com/us/products/239456/ishares-7-10-year-treasury-bond-etf), read 2026-12-09 | effective duration 6.93 years on 2026-12-01: in 2022 the IEF exit lost more than T-bills (-22.0% against -20.1% for the same portfolio with T-bills, 2022) |

## Caveats

- **In-sample, and the required gates fail.** The deflated Sharpe (p = 0.122 at n = 116) and the last three months (-15.1%, before tax) fail; every number from 2000 to 2026 was seen before the portfolio was chosen, and the whole path (the weights, the band, the exit asset, the gold cut) was chosen on it, so the deflated Sharpe is a floor.
- **Most of the history is simulated.** RSST launched in 2023, GDE in 2022 and JPFP in 2026 (the base run treats it as RSST); UPRO before 2009 and the long simulations of the re-check are simulations (the trend leg is KMLMSIM until 2000, which already carries its cost, and DBMFSIM after, which is gross of fees: a ceiling).
- **The decisions are tested on one path of history.** The bootstrap resamples monthly returns of that path (blocks of 12 months); a "holds" is a statement about this sample, and the one bar is a rule fixed after reading the post.
- **The proxies**: JPFP in decision 12 is SPY + DBMFSIM - CASHX less 0.59%, a gross-of-fees simulation; SPMO and AVUV before their launch (decisions 5b and the NOB column) follow study static-leverage/003's fits; SPY levered to the portfolio's volatility is not charged for rebalancing.
- **Taxes are Brazilian** (15% of the net gain of each year, final sale deferred); losses are not carried over, and no currency effect, local transaction tax or US estate tax is modelled.
- **Decisions 4 and 10 are not recomputed**: they are read from studies static-leverage/003 and trend-sleeve/000 (the numbers and their source keys are in the table above); the post's figures for them (9.1% against 15.2%; SPA p-values from 0.10) differ from those studies' own.
- **No due diligence was done** for the tickers that appear only as historical or tested series: SPY (signal only), MATE, AVUV, SPMO, SSO, ZROZ, TLT, GLD, DBMF, KMLM, VT, VXUS, RSIT (built from VXUSSIM, RSST and SPY, as study static-leverage/004) and EWJ (listed in the datasets, unused: the Japan scenario is not rebuilt).

## Reproduce

```
uv run python studies/portfolio/000-return-stacking-final-portfolio/src/run.py    # about 15 s, writes results/ and assets/
uv run pytest studies/portfolio/000-return-stacking-final-portfolio/tests
```

The run reads only the market store (`oq_data.store`) and the registered `meta.yaml`; it loads study return-stacking/004's code from its file (never edited) and reads decisions 4 and 10 from the `summary.json` of studies static-leverage/003, return-stacking/004 and trend-sleeve/000.

## References

- Hoffstein, Faber and Braun, *Return Stacking*.
- Bailey and Lopez de Prado, the probability of backtest overfitting and the deflated Sharpe ratio.
- White (Reality Check) and Hansen (SPA), for decision 10 as read in study trend-sleeve/000.
- Studies return-stacking/000, static-leverage/003, static-leverage/004, return-stacking/004 and trend-sleeve/000 of this repository.
- r/LETFs post #13: <https://www.reddit.com/r/LETFs/comments/1xipc99/return_stacking_final_part_the_portfolio_im/>
