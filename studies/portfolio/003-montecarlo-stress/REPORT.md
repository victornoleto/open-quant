---
title: "Reshuffling the same days 5,000 times: P1 and P2 beat SPY in 83% and 78% of the paths at the same Sharpe and a deeper tail, the current portfolio beats it in every path, and a portfolio allocator adds nothing over P1's assets but moves the current portfolio's return by up to 8 points"
slug: portfolio/003-montecarlo-stress
date: 2026-12-13
origin_post:
  title: "unpublished Reddit draft of the legacy montecarlo-stress study (no url)"
status: published
language: en
series: portfolio
asset_class: [us-etf, letf, managed-futures, gold, bitcoin]
topics: [monte-carlo, bootstrap, allocation, return-stacking]
related: [portfolio/001-f5-and-cart-upro, portfolio/002-core-plus-m4ux, return-stacking/001-rssx-vs-gde, static-leverage/004-ex-us-rolling-windows]
---

# Reshuffling the same days 5,000 times: P1 and P2 beat SPY in 83% and 78% of the paths at the same Sharpe and a deeper tail, the current portfolio beats it in every path, and a portfolio allocator adds nothing over P1's assets but moves the current portfolio's return by up to 8 points

**TL;DR**

- **The question.** A backtest is one history. I cut the real daily returns into blocks of about a month, glued them back in random order 5,000 times (the same days for every asset and for SPY), and ran each portfolio on every reshuffle (monthly rebalance, 5 bps a side, before tax). Nine of the ten registered readings pass; the tenth, about the allocators, fails.
- **P1 (25 RSST / GDE / SPMO / SCV) and P2 (55 RSST / 45 GDE) beat SPY in 83% and 78% of the paths (H1), by leverage.** Median CAGR 15.6% and 16.1% against SPY's 14.1%; the median Sharpe is the same (0.87 and 0.84 against 0.86, H2); a drawdown worse than -40% happens in 23% and 22% of the paths against 14% (H3). From 2000 they beat SPY in 99% and 97% of the paths (H4).
- **P3 (with RSSX and the SMA200 slice) is the best of the legacy three and the least trustworthy.** 22.4% median CAGR, but 3.6 points of it are the bitcoin bull of 2010-2026 (18.8% when RSSX earns gold's drift; H5 holds: it still beats SPY in 94% of the paths) and its drawdown tail is the deepest (49% of the paths worse than -40%).
- **The current portfolio (CUR: 70% core of 55 GDE / 45 RSST plus 30% M4UX) beats SPY and P2 in every one of the 5,000 paths (H9).** Median 25.8% CAGR, Sharpe 1.19 and a median drawdown of -28.2%, with 5% of the paths worse than -40%. This is the most optimistic number of the study: the M4UX was picked from 2,699 rule trees, and a bootstrap resamples what the search already selected.
- **Allocators refitted every month inside each path do not create return over P1's assets, but over CUR's they do change it (H7 fails).** Over P1's assets all seven land within 0.2 points of equal weight and beat it in 44% to 56% of the paths; maximum Sharpe has the lowest Sharpe and swings its widest weight (SPMO) between 17% and 44%, and resampling its weights narrows the widest range to 0.29 of that (H8 holds). Over GDE / RSST / M4UX the same allocators move the median CAGR from -8.2 to +6.3 points, because they only differ in how much of the M4UX they hold.

*Not financial advice. Simulated series before each fund's launch, before tax. Caveats at the end.*

## Why

Every backtest in this repository is one path with one order: the 2020 crash in year 10, the 2022 bear in year 12. The same sessions in another order give another ending with the same mean and volatility. A stationary bootstrap (Politis and Romano, 1994) asks how much of a result is the luck of the sequence, and, run on several portfolios on the same resampled days, how often one beats another. The legacy study (`quantlab studies/portfolio/montecarlo-stress`, with an unpublished Reddit draft) did this for three fixed portfolios and for the allocators of its own library. Here every reading has a bar written down before the run (`meta.yaml`, commit `a6ead68`), the comparisons with SPY go through the repository's gates and the paired Sharpe test, and the portfolio in use (study portfolio/002) joins the legacy three.

## Data & method

- **Engine.** `oq_tools.portfolio.stress` (commit `f2d5904`): path *i* resamples the sessions with the stationary bootstrap seeded by `SeedSequence(17).spawn(n)[i]`, the same indices for every column, and **every configuration walks the same path**, so "beats SPY" is a paired comparison on the same days. A target is a weight dict (rebalanced on the last session of each month, 5 bps a side on the turnover) or an allocator from `oq_tools.optimization.allocators`, refitted at each month end on the previous 252 sessions of the path (equal weight until a path has 252 sessions).
- **Windows.** Main: 2010-10-28 to 2026-11-06 (4,031 sessions; the first session on which every leg exists, the end being the last session of the M4UX curve). Long: 2000-01-03 to 2026-11-06 (6,753 sessions; `meta.yaml` says 2000-01-04, the summary records the first session as 2000-01-03; RSST, GDE, SPMO, SCV, M4UX and SPY only, so P1, P2, CUR and SPY). Each path has the length of its sample. Mean block 21 sessions (main) and 63 (sensitivity).
- **Legs**, all rebuilt from the store (`oq_tools.core.backtest.load_prices`): RSST = RSSTSIM less 2 points a year; GDE = GDESIM; SPMO = SPMOSIM less 0.13% a year; SCV = VBRSIM less 0.25% a year up to AVUV's first price (2019-09-26), the real AVUV after; SPY = SPYSIM less 0.0945% a year; RSSX = the 60-session model of return-stacking/001 (SPY + gold + bitcoin by risk parity, weekly, financing spread 0.70% a year calibrated on the real GDE there; BTCSIM before BTC-USD); RSSX_BTCN = the same with the bitcoin it earns replaced by bitcoin at gold's mean log return; SMA_UPRO = the 100% UPROSIM / IEFSIM slice by the SMA200 ±2% rule on SPYSIM (signal at the close, next session, 5 bps a side at each switch); M4UX = the curve portfolio/002 builds (long panel, target 1, no contribution, no tax), entering the panel as an asset through `oq_tools.retirement.montecarlo.sample(..., synthetic=)`, which checks every curve against the market calendar.
- **Portfolios.** P1 25 RSST / 25 GDE / 25 SPMO / 25 SCV; P2 55 RSST / 45 GDE; P3 40 RSST / 20 GDE / 20 RSSX / 20 SMA_UPRO (P3_BTCN with RSSX_BTCN); CUR 38.5 GDE / 31.5 RSST / 30 M4UX; SPY. CUR is rebalanced every month like the others, not by the 5 point band and the "never sell the core" of portfolio/002 (see Caveats).
- **Metrics per path.** CAGR (252 sessions a year), maximum drawdown, and a Sharpe of the daily returns with a risk-free rate of 0 (the legacy's convention, kept for parity). The single real path and the gates use the repository's Sharpe in excess of CASHX.
- **Paths.** 5,000 per portfolio; 1,000 per deterministic allocator; 200 per `bootstrap_weights` variant (50 inner resamples of 10% of the 252-session window); 1,000 for the cost and D+1 runs. The whole run takes 611 seconds on 12 processes.
- **Counted configurations (n = 27, family `portfolio-bootstrap-stress`).** 15 portfolio rows (P1, P2, P3, CUR × blocks 21 and 63 on the main window = 8, P3_BTCN = 1, P1, P2, CUR × blocks on the long window = 6) and 12 allocators (7 over P1's assets, equal weight being P1 itself; 5 over CUR's). SPY is the reference, not a trial.

## The one real history

| 2010-10-28 to 2026-11-06 | CAGR | Max drawdown | Sharpe (daily, rf 0) | Sharpe in excess of CASHX | Final value of 1 |
|---|---:|---:|---:|---:|---:|
| P1 | 15.6% | -36.6% | 0.869 | 0.785 | 10.1 |
| P2 | 16.0% | -34.5% | 0.842 | 0.763 | 10.8 |
| P3 | 22.4% | -40.8% | 1.015 | 0.945 | 25.4 |
| P3_BTCN | 18.8% | -40.9% | 0.882 | 0.812 | 15.7 |
| CUR | 25.7% | -26.2% | 1.191 | 1.117 | 39.0 |
| SPY | 14.1% | -33.7% | 0.862 | 0.770 | 8.2 |

![Growth of $10,000 in the one real history](assets/fig01-history.png)

The single history is where the old post started; the bootstrap below says how much of it is sequence.

## 5,000 histories later (H1 to H4)

Main window, block 21, quantiles p5 / p50 / p95 over the 5,000 paths:

| Portfolio | CAGR | Median max DD | Median Sharpe | P(DD worse than -30%) | P(DD worse than -40%) | P(CAGR > SPY) |
|---|---|---:|---:|---:|---:|---:|
| P1 | 8.2 / 15.6 / 23.2% | -35.1% | 0.87 | 67% | 23% | 83% |
| P2 | 8.4 / 16.1 / 24.1% | -34.5% | 0.84 | 69% | 22% | 78% |
| P3 | 12.3 / 22.4 / 33.1% | -39.8% | 1.02 | 82% | 49% | 99.7% |
| P3_BTCN | 9.0 / 18.8 / 29.2% | -40.6% | 0.88 | 85% | 54% | 94% |
| CUR | 17.2 / 25.8 / 34.7% | -28.2% | 1.19 | 38% | 5% | 100% |
| SPY | 7.5 / 14.1 / 20.7% | -32.3% | 0.86 | 57% | 14% | — |

Long window (2000-01), block 21:

| Portfolio | CAGR | Median max DD | Median Sharpe | P(DD worse than -40%) | P(CAGR > SPY) |
|---|---|---:|---:|---:|---:|
| P1 | 5.4 / 11.6 / 18.0% | -42.9% | 0.65 | 63% | 99.4% |
| P2 | 6.1 / 12.5 / 19.2% | -43.3% | 0.65 | 64% | 97.5% |
| CUR | 14.0 / 21.3 / 29.1% | -37.0% | 0.94 | 34% | 100% |
| SPY | 2.4 / 8.1 / 13.9% | -44.5% | 0.51 | 69% | — |

- **P1 and P2 beat SPY on most paths, and it is leverage (H1, H2, H3 hold).** 83% and 78% of the paths (bar 75%); the median Sharpe is within 0.021 of SPY's (bar 0.05), and a drawdown worse than -40% is 9.2 and 7.9 points more likely than for SPY (bar 5 points). The extra return buys a deeper tail, not a better return per unit of risk.
- **The long window does not reverse it (H4 holds).** From 2000 the two beat SPY in 99.4% and 97.5% of the paths, with a Sharpe of 0.65 against 0.51. The bootstrap resamples only what happened.
- **P3 depends on bitcoin and on the slice's timing (H5 holds).** Replacing the bitcoin RSSX earns by gold's drift costs 3.6 points of median CAGR (bar 2.0), and P3_BTCN still beats SPY in 94.4% of the paths (bar 90%). Two inputs inflate P3 beyond that: the slice's returns carry its historical SMA200 timing (the paths resample the returns, not the signal), and the RSSX model has no bitcoin cap.
- **The block length does not change the reading (H6 holds).** Across the nine rows (four portfolios and SPY on the main window, P1, P2, CUR and SPY on the long one) the median CAGR moves by at most 0.21 points and the median drawdown by at most 2.2 points between block 21 and block 63 (bars 1.0 and 3.0).

![Annual return over the bootstrap paths, 2010-10 window](assets/fig02-cagr-main.png)

![Annual return over the bootstrap paths, 2000-01 window](assets/fig03-cagr-long.png)

![The drawdown tail, 2010-10 window](assets/fig04-drawdown-tail.png)

![How often each portfolio beats SPY on the same path](assets/fig05-beats-spy.png)

![Median return against median drawdown](assets/fig06-risk-return.png)

## The current portfolio (H9)

CUR beats SPY in 100% of the paths and P2 in 100% (bars 90% and 80%), at every block and window: 100% of the 5,000 paths in 2010-2026 at block 21 and 63, and 100% in 2000-2026. Its median CAGR is 25.8%, its median Sharpe 1.19 and its median drawdown -28.2%, shallower than SPY's -32.3% and than P1 and P2, with 5% of the paths worse than -40% (SPY 14%, P2 22%). The gap to P2 comes from the M4UX: This bootstrap keeps the M4UX's historical edge in every path. Read 100% as "no sequence of these days takes the M4UX's edge away", not as a forecast: the edge was selected from a search of 2,699 rule trees on this same history.

## Allocators refitted inside each path (H7, H8)

Main window, block 21, each against the equal-weight portfolio of the same assets on the same path.

**Over P1's assets (RSST, GDE, SPMO, SCV):**

| Allocator | Paths | CAGR p50 | Median max DD | Sharpe p50 | P(DD worse than -30%) | P(CAGR > EW) | Widest p5-p95 weight |
|---|---:|---:|---:|---:|---:|---:|---|
| Equal weight (P1) | 1,000 | 15.4% | -36.1% | 0.86 | 68% | — | — |
| inverse_vol | 1,000 | 15.4% | -35.9% | 0.86 | 67% | 45% | SCV 24-26% |
| hrp | 1,000 | 15.5% | -35.7% | 0.87 | 67% | 44% | SCV 23-27% |
| min_variance | 1,000 | 15.4% | -34.6% | 0.86 | 67% | 48% | SPMO 36-54% |
| min_cvar | 1,000 | 15.3% | -35.0% | 0.84 | 69% | 45% | SPMO 30-51% |
| max_sharpe | 1,000 | 15.6% | -36.4% | 0.81 | 77% | 49% | SPMO 17-44% |
| bootstrap(hrp) | 200 | 15.6% | -35.6% | 0.87 | 66% | 50% | SCV 24-27% |
| bootstrap(max_sharpe) | 200 | 15.6% | -35.5% | 0.86 | 68% | 56% | GDE 27-34% |

(The two bootstrap rows are compared with the equal-weight run of their own 200 paths: 15.5% CAGR, Sharpe 0.86. The widest-range column is the asset whose mean target weight has the widest p5-p95 spread.)

**Over CUR's assets (GDE, RSST, M4UX):**

| Allocator | Paths | CAGR p50 | Median max DD | Sharpe p50 | P(CAGR > EW) | M4UX mean target weight, p5 / p50 / p95 |
|---|---:|---:|---:|---:|---:|---|
| Equal weight | 1,000 | 26.5% | -28.5% | 1.21 | — | 33% |
| inverse_vol | 1,000 | 24.5% | -29.0% | 1.15 | 0% | 26 / 27 / 28% |
| hrp | 1,000 | 23.2% | -29.9% | 1.11 | 0.2% | 18 / 21.5 / 26% |
| min_cvar | 1,000 | 20.4% | -32.4% | 1.00 | 0.5% | 9 / 14 / 21% |
| min_variance | 1,000 | 18.3% | -33.6% | 0.92 | 0% | 3 / 7 / 11% |
| max_sharpe | 1,000 | 32.8% | -34.8% | 1.23 | 92% | 42 / 56 / 69% |

- **Over P1's assets nothing stands apart from equal weight, as in the legacy (the first half of H7 holds).** The medians differ by at most 0.18 points, and every share of paths with a CAGR above equal weight is between 44% and 56% (bar 40% to 60%). Equal weight is as good as any of them, and the cheapest.
- **Maximum Sharpe is the worst, and resampling its weights corrects it (H8 holds).** Its median Sharpe is the lowest of the eight (0.81 against 0.86 for equal weight), 77% of its paths have a drawdown worse than -30% (68% for equal weight), and its SPMO weight swings between 17% and 44% (a spread of 0.27). `bootstrap_weights(max_sharpe)` brings the Sharpe back to 0.86 and its widest spread (GDE, 27% to 34%) is 0.08, 0.29 of the original (bar 0.5).
- **Over CUR's assets the bar fails (H7 fails).** Equal weight (33% in M4UX) has a higher median Sharpe than four of the five: those four hold less M4UX and lose 2.0 to 8.2 points of median CAGR (inverse_vol, hrp, min_cvar, min_variance); maximum Sharpe holds a median 56% and gains 6.3 points, beating equal weight in 92% of the paths. They are not finding a better mix; they are moving along one line, the weight of one asset whose historical return is far above the others. With the M4UX's edge selected in the same sample, the high-weight allocator wins here and could not in a draw where the edge is gone. I report the failure of the registered bar and do not read it as evidence that max Sharpe is good: its single-history walk over CUR (37.4% CAGR) is the largest number in this study and the one to trust least.

![Allocators against equal weight](assets/fig07-allocators.png)

![How far the allocators' weights swing, over P1's assets](assets/fig08-weight-ranges.png)

## Robustness

- **The gates cannot separate P1 and P2 from SPY (H10 holds).** On the single history, the paired Sharpe test in excess of CASHX (Jobson-Korkie with Memmel's correction) gives P1 a difference of +0.015 (p = 0.43) and P2 -0.006 (p = 0.52) against SPY. At n = 27 both pass four of the five required gates and fail the deflated Sharpe (p = 0.078 and 0.094). P3 passes all five (DSR p = 0.024; its difference against SPY is +0.175, p = 0.077) and so does CUR (DSR p = 0.003; +0.347, p = 0.006, interval +0.07 to +0.61), the one portfolio the paired test separates. The 17 configurations of the PBO matrix give PBO 0.025. The monitoring gates: the last 12 months were positive for the four (+8.0% to +14.7%) and the last 3 months negative (P1 -8.4%, P2 -6.2%, P3 -6.6%, CUR -10.2%).
- **Costs 2× and 3×, and D+1.** At 10 and 15 bps a side the median CAGRs of the five names do not move beyond 0.1 points (P1 15.4% at 1×, 15.4% at 3×) and the shares of paths beating SPY by at most 0.3 points; with every rebalance one session after the month end the medians move by at most 0.04 points (P1 15.4%, P2 16.0%, P3 22.2%, CUR 25.7%). A monthly rebalance trades little, and this gets nothing from the execution detail.
- **Entry dates** (single history, descriptive): from 2013-01, 2016-01 and 2020-01 the CAGRs are P1 16.1%, 17.3%, 19.3%; P2 16.7%, 18.4%, 20.7%; P3 22.3%, 22.2%, 22.5%; CUR 26.8%, 29.5%, 31.4%; SPY 14.5%, 14.4%, 14.4%. The gap of P1 and P2 over SPY grows with later entry because SPY's own CAGR is flat and theirs is not.
- **Relative lens** (`oq_tools.core.relative`, single history): P1 ends at 1.23 times SPY and is above it on 47% of the sessions after the first year; over 5-year holdings it is ahead in 56% of the windows and over 10-year holdings in 81% (P2: 61% and 80%). P3 and CUR are ahead in 100% of the 5- and 10-year windows (P3_BTCN 95% and 100%).
- **Block 63** is the sensitivity of H6 above; the figures for every row are in `results/tables.csv`.

## What changed vs the original post

The post is an unpublished Reddit draft of the legacy study. Parity: 77 of the 85 legacy cells agree within a tolerance declared before the run (1.5 points of CAGR, 3 points of drawdown, 0.10 of Sharpe, 7 points on every share); the 8 that do not are the P3 and P3_BTCN drawdown cells, the three allocator shares below and bootstrap(hrp)'s median drawdown. The legs are rebuilt from the store here, so the numbers do not match to the decimal.

| | Legacy (post draft) | Here | Why |
|---|---|---|---|
| P1, single history, CAGR / MDD / Sharpe | 16.1% / -36.6% / 0.89 | 15.6% / -36.6% / 0.87 | rebuilt legs; mine is the daily Sharpe with rf 0 (0.785 in excess of CASHX) |
| P2, single history | 16.4% / -34.5% / 0.86 | 16.0% / -34.5% / 0.84 | same |
| P3, single history | 23.3% / -35.9% / 1.05 | 22.4% / -40.8% / 1.02 | the legs are rebuilt from the store and the drawdown is 5 points deeper; the cause was not isolated |
| SPY, single history | 14.4% / -33.7% / 0.88 | 14.1% / -33.7% / 0.86 | SPYSIM less 0.0945% a year |
| P1 beats SPY (5,000 paths) | 86% | 83% | within tolerance |
| P2 beats SPY | 78% | 78% | |
| P3 median CAGR, P3_BTCN | 23.3%, 19.6% | 22.4%, 18.8% | within tolerance |
| P3, P3_BTCN P(DD worse than -40%) | 30%, 37% | 49%, 54% | outside tolerance; same deeper drawdown as above |
| Widest p5-p95 weight of max_sharpe over P1's assets | GDE 18% to 48% | SPMO 17% to 44% | rebuilt legs and different samples; the widest asset differs |
| Allocators P(CAGR > EW): inverse_vol, hrp, bootstrap(hrp) | 52%, 53%, 58% | 45%, 44%, 50% | outside the 7-point parity tolerance, inside the registered bar [40%, 60%] |

What is new here and was not in the post or the legacy study:

- **The current portfolio (CUR) is a fourth portfolio** (30% M4UX as an asset through the `synthetic=` path of the Monte Carlo tool), and the allocators are also run over its assets: that is where H7 fails.
- **Every reading has a bar written down before the run, and the comparisons with SPY go through the gates** and the paired Sharpe test; the legacy was descriptive with no gates.
- **The paths share one engine and one seed** (`oq_tools.portfolio.stress`, tested to 100% coverage); every configuration walks the same path.
- **A single-history Sharpe in excess of CASHX** next to the gross daily Sharpe the legacy used for the path distributions.
- **The main window ends 2026-11-06** (the M4UX's last session) instead of 2026-10-26.
- **Bitcoin is spliced BTCSIM to BTC-USD** in the RSSX model; new here: return-stacking/001 used BTC-USD only, from 2014-09-17.

## Conclusion / what I'd run

- For the portfolio in use, the Monte Carlo says that the return does not depend on the order of the days (P(CAGR > SPY) is 100% at both blocks and in both windows), and the drawdown tail is shallower than SPY's. It does not say the edge will repeat: the sleeve was selected from this same history.
- P1 and P2 are leverage at the same Sharpe. If the aim is more return than SPY and a 40% drawdown is acceptable, they do what they say; if it is a better return per unit of risk, they do not.
- Keep the fixed weights (the 55/45 core, 70/30 with the sleeve) and do not refit allocators: over P1's assets they add nothing and over CUR's they only change how much of the M4UX is held, which is a decision about the sleeve, not an estimation problem.
- P3 is not a candidate on this evidence: its result leans on bitcoin's bull, the slice's timing and a RSSX model with no cap.

## Caveats

- **Resampling what happened.** A bootstrap contains no crash larger than the sample's and no regime that is not in it; 2010-2026 is a strong period for US equities, and blocks of 21 to 63 sessions cut trends longer than that.
- **The M4UX is selected.** CUR's results inherit the search that found the sleeve, so its 100% against SPY and P2 is an upper bound.
- **The SMA slice keeps its historical timing**; the bootstrap resamples the slice's returns, not the signal. In P3 that is optimistic.
- **The RSSX model has no bitcoin cap**; P3_BTCN shows P3 without the bull.
- **CUR here is rebalanced monthly** to 38.5 / 31.5 / 30, not by portfolio/002's 5 point band and "never sell the core" rule, and is before tax (portfolio/002's single 15% tax and its monthly contributions are outside this study).
- **The SCV splice** goes up to AVUV's first price, 2019-09-26 (pre-registration says 2019-09-25; the return of 2019-09-26 is VBRSIM's because the real fund has no return on its first day).
- **The paths are before tax**; the SIMs stand in for every fund before its launch. The bars in `meta.yaml` were not touched after the run.
- **Funds outside the portfolio in use** (SPMO, AVUV, UPRO, IEF) have no due diligence here. RSSX was read in return-stacking/001 on 2026-12-07/08: 0.67%, about US$78M.

## Fund due diligence (Rule 6)

The portfolio in use holds GDE, RSST (the core) and TQQQ, PSQ, ZROZ and BIL (the M4UX). Their pages were read on 2026-12-10 for study portfolio/002, which this report reuses (less than a month old); nothing here is a recommendation.

| Fund | Role | Expense ratio | Net assets | Source | Notes |
|---|---|---|---|---|---|
| GDE | 38.5% of CUR | 0.20% net | US$357.8M on 2026-12-09 | WisdomTree GDE page, read 2026-12-10 (portfolio/002) | gold futures plus US large-cap equities on the same dollar; live since 2022-03-17 (return-stacking/001, read 2026-12-07/08: 0.20%, about US$354.9M); a large distribution is normal for it (US$8.58 on 2026-10-27, return-stacking/001), and the paths here are before tax |
| RSST | 31.5% of CUR | 0.99% | US$531.9M on 2026-12-08 | Return Stacked ETFs, read 2026-12-10 (portfolio/002) | equity plus managed futures on the same dollar |
| TQQQ | M4UX leg | 0.94% gross, 0.78% net (waiver ran through 2026-09-30: net unconfirmed) | US$29.87B | ProShares TQQQ page, read 2026-12-10 (portfolio/002) | 3x daily Nasdaq-100; swaps and futures |
| PSQ | M4UX leg | 0.96% gross, 0.95% net | US$603.1M | ProShares PSQ page, read 2026-12-10 (portfolio/002) | -1x daily Nasdaq-100 |
| ZROZ | M4UX leg | 0.15% | about US$1.91B | Yahoo Finance, read 2026-12-10 (portfolio/002) | long zero-coupon Treasuries; issuer page not readable that day |
| BIL | M4UX leg | 0.1352% (gross) | US$52.51B on 2026-12-08 | SPDR BIL page, read 2026-12-10 (portfolio/002) | 1-3 month T-bills |

## Reproduce

```sh
systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0 \
  --working-directory="$PWD" -E PATH="$PATH" uv run python studies/portfolio/003-montecarlo-stress/src/run.py
```

About 10 minutes on 12 processes (611 seconds); `--dry` times 10 paths of each job. Writes `results/summary.json`, `results/tables.csv` and `assets/fig01` to `fig08`. Bars, windows, costs and counts come from `meta.yaml`, committed (`a6ead68`) before the run commit (`f8ac9a7`). Offline tests: `uv run pytest studies/portfolio/003-montecarlo-stress/tests`.

## References

- Politis, D. N. and Romano, J. P. (1994). The stationary bootstrap. Journal of the American Statistical Association 89(428).
- Lopez de Prado, M. (2016). Building diversified portfolios that outperform out of sample (HRP); Bailey, D. and Lopez de Prado, M. (2014). The deflated Sharpe ratio.
- Jobson, J. D. and Korkie, B. (1981) and Memmel, C. (2003): the test of a difference of Sharpe ratios.
- Studies this one joins: portfolio/001 (the RSST discount), portfolio/002 (the portfolio in use and the M4UX curve), return-stacking/001 (the RSSX model), static-leverage/004 (the SMA200 slice).
- The repository's `oq_tools.portfolio.stress`, `oq_tools.optimization.allocators`, `oq_tools.validation` and `oq_tools.core.relative`.
