---
title: "Post #49's 13 QLD/TQQQ rotation rules rebuilt: the table reproduces (14 of 15 rows), but a one-day delay costs Quad K2, Octa K6 and the Rearm rules 2 to 14 points a year, the next open is worse than the same close for 11 of 13 rules, T-bills are the worst exit for all 7 on/off rules, and no rule passes the gates at the honest n"
slug: trend-sleeve/011-qld-tqqq-rotation
date: 2026-12-10
status: draft
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1tbnksd/i_backtested_qldtqqq_rotation_rules_from_19862026/
  id: 1tbnksd
  date: 2026-05-13
series: trend-sleeve
asset_class: [us-equity, letf, treasuries]
topics: [rotation, moving-average, vote, execution, next-open, exit-asset, weekly-check, deflated-sharpe, pbo, relative-equity, tax, leveraged-etf]
related: [trend-sleeve/010-letf-rotation-hunt, trend-sleeve/002-sleeve-exit-asset, trend-sleeve/009-lrs-fees-and-taxes]
---

# Post #49's 13 QLD/TQQQ rotation rules rebuilt: the table reproduces (14 of 15 rows), but a one-day delay costs Quad K2, Octa K6 and the Rearm rules 2 to 14 points a year, the next open is worse than the same close for 11 of 13 rules, T-bills are the worst exit for all 7 on/off rules, and no rule passes the gates at the honest n

**TL;DR**

- **The post's table reproduces.** With the post's own formula (the signal of t-1 earns the return of t, no cost, the LRS1.20 scalar, 1986-01-03 to 2026-04-17) 14 of the 15 rows are within 1.5 points of CAGR and 0.05 of Sharpe (H1 passes; bar 13). The one outside is Rearm T35D60 (35.11% against 36.66%, -1.55 points). Octa Price K6 QLD matches to the third decimal of its Sortino (1.375).
- **The order is not tradeable at the close of the same day, and a one-day delay is not free.** Decided at the close and traded at the next close with 5 bps a side (`main`, 1988 to 2026, the investable LRS1.20), Quad Risk K2 makes 23.30% a year against 25.31% at the same close (-2.01 points), the three Rearm 2.9 to 3.6, Octa K6 QLD 8.6 and Octa K6 TQQQ 14.1 (it trades 21.6 times a year). The median loss over the 13 rules is 2.014 points against a bar of 2.0 (H2 fails by 0.014); the LRS rules gain 0.2 to 1.0 from the delay.
- **The next open is worse than the same close and than the next close, for 11 of 13 rules each** (the exceptions are the two Quint rules for the same close and LRS SSO and UPRO for the next close). On the real funds (2010-02-11 to 2026-11-27) Quad Risk K2 makes 24.34% at the same close, 19.21% at the next open and 21.65% at the next close; the gap of -5.12 points misses the 1.0 bar (H3 fails; the open beats the next close for 2 rules, bar 7). The real QLD earned 21.5% a year overnight and 7.5% inside the session over those years (a diagnostic added after the run).
- **T-bills are the worst exit for all 7 on/off rules, ZROZ is not the best for most.** ZROZ has the best Sortino for 2 of 7 rules (bar 5), QQQ itself without leverage for 5; IEF beats T-bills for 7 of 7 (H4b passes); managed futures (KMLM) are below IEF for only 2 of 7 (bar 5): H4 fails on (a) and (c). For Quad Risk K2 the order of the exits across the eras 1988-2009 and 2010-2026 is slightly inverted (Spearman -0.25; bar 0.5: H5 fails).
- **No rule passes the five required gates at the honest n.** The deflated Sharpe p is 0.855 for Quad Risk K2 at the family's 138,394,334 trials (0.0124 on raw returns and 0.0405 on the excess Sharpe at the 78 configurations of this study); PBO is 0.298 over the 78 columns and walk-forward, bootstrap and cost stress pass, but DSR fails for all four series (H8 passes as registered). Quint K3 TQQQ is a regime rule: Sortino 0.33 in 1988-2009 and 1.34 in 2010-2026 (H7 passes). A weekly check loses 3.75 points of CAGR for Quad Risk K2 (H9 fails).

## Why

Post #49 (2026-05-13) is the author's third LETF post and the one the author most wanted redone: a dashboard of 13 rotation rules, "top result 39.0% CAGR, but not a free lunch", with DSR and PBO said to have failed. The post's numbers are for a signal of t-1 earning the return of t with no cost, which cannot be traded at the same close; commenters asked why only ZROZ is tested as the exit, whether T-bills would do, how the simulated series were made, what the -55% drawdown means in time under water, how often the rules trade, whether a weekly check would work, and what LRS1.20 and the override are. This study rebuilds the 13 rules on the store, reproduces the post's table first, then asks what is left of the rules when the order goes out at the close of the same day (D+0), at the next open or at the next close (D+1), when the exit asset changes (relating the answer to `trend-sleeve/002-sleeve-exit-asset`, where IEF stayed, managed futures did not enter and T-bills were the worst exit) and when the state is read once a week. The rules come from `trend-sleeve/010-letf-rotation-hunt` (Quad Risk K2 is that study's winner); the honest n includes the 136.8 million vote combinations that produced the Octa and Quint rules.

## Data & method

- **Data.** `oq_data.store` through `load_prices` (total return): the simulated series `QQQSIM`, `QLDSIM`, `TQQQSIM`, `SPYSIM`, `SSOSIM`, `UPROSIM`, `ZROZSIM`, `TLTSIM`, `IEFSIM`, `GLDSIM`, `KMLMSIM` and `CASHX`; the real `QLD`, `TQQQ`, `ZROZ`, `SSO` and `UPRO` for the pass `real`; the PTAX for the tax. Bars with an open start on 2006-06-21 (QLD, SSO), 2009-06-25 (UPRO), 2009-11-04 (ZROZ) and 2010-02-11 (TQQQ), and end on 2026-11-27. Nothing was synced.
- **The 13 rules.** Quad Risk K2 (QLD in, ZROZ out): 2 of 4 votes on the QLD (price above SMA250, above SMA100, 21-day volatility below 40%, AR(1) of 30 returns above 0). Octa Price K6 (QLD or TQQQ in): 6 of 8 votes on QQQ (price above SMA10, EMA200, SMA250, EMA250, ROC20, ROC60 and ROC120 above 0, RSI14 above 50). Quint TrendMomVol K3 (QLD or TQQQ in): 3 of 5 votes on QQQ (SMA100 above SMA250, ROC10 and ROC120 above 0, stochastic RSI14 above 50, the percentile of the 21-day volatility below 0.70). Rearm T{t}D{d} (T35D60, T20D90, T20D120): the Quad K2 shell, and after at least t sessions off the turn to on opens a window of d sessions in TQQQ in place of QLD. Quint Overlay: Rearm T35D60 where the Quint vote also swaps QLD for TQQQ. LRS SSO, UPRO, QLD and TQQQ: the fund while SPY (or QQQ) is above its SMA200, T-bills otherwise. A vote still warming up keeps the rule off.
- **LRS1.20 and the override** (the formula the commenters asked for). In the post's code the on leg of every Rearm rule is multiplied by 1.20 on every on day, not only in the window, so the exposure is 120% of QLD (or of TQQQ in the window). When the 60-day volatility of ZROZ is above its 70th percentile of the last 1260 sessions the off leg goes to T-bills instead of ZROZ and, with the rule on, 25% of the on leg also goes to T-bills (90% of QLD or TQQQ and 25% of T-bills in the code's weights, summing to 1.15). `core.sim` allows no weight sum above 1 (no margin), so `main` and `real` hold an investable version: a QLD day is 60% QLD + 40% TQQQ (2.4x, close to 1.2 x 2x), a day of the TQQQ window is 100% TQQQ (3.6x does not exist in a fund), and with the hot volatility 25% T-bills and 75% of that mix. Only the pass `parity` uses the scalar 1.20, by the formula `ret_t = sum of w(t-1) r(t)` (checked against `core.sim` to 4e-16 on the binary rules).
- **Three passes.** `parity`: the post's formula, no cost, 1986-01-03 to 2026-04-17, the indicators computed on the frame the post's panel uses (it starts 1986-01-02; the registration says so). `main`: decide at the close of t and trade at the close of t+1 (D+1), 5 bps a side, 1988-01-04 to 2026-11-27 (9,800 sessions; every signal is ready and `KMLMSIM` exists), the indicators computed on the whole history, the investable LRS1.20. `real`: the real funds with the signals on the simulated series, 2010-02-11 to 2026-11-27 (4,225 sessions).
- **Execution modes, every one through `oq_tools.core.sim`** (the tool of this queue; it trades only when the target changes, so weights drift between switches): E0 trades at the close of the day the target was decided (the post's convention; it needs an order in the closing auction); E1 trades at the open of the next session (`exec="next_open"`; only in `real`, because the simulated series have no open); E2 shifts the target one session and trades at that close (the base of `main`); D+2 shifts it two.
- **Grids and n.** 78 configurations, counted once each: the 13 rules; the 46-week high gate of the legacy (QLD while QQQ is above 85% of its 46-week high, T-bills otherwise); the exit grid (7 on/off rules x 7 exits = 49, 7 of them the post's own, so 42 new); the 13 rules checked weekly; 5 rules with the signal read on QQQ and the volatility cap scaled to 20%; and the 4 Rearm rules with the post's scalar. The execution modes, costs, windows, eras and the tax are robustness. n_family is 138,394,334: 1,609,155 before this study, plus 78, plus the 136,784,569 of the vote hunt and 532 more of the legacy (192 of the post-close loop, 8, 32, 1, 235 and 64), written to `studies/TRIALS.csv`; the overlap with earlier rows is conservative.
- **Measures.** The post's panel: years = n/252, no risk-free rate, Sortino = mean x 252 over (the deviation of the negative returns x sqrt(252)) (parity and ranking); Sharpe in excess of `CASHX` (the program's metric and the gates'); CAGR over calendar years; maximum drawdown; trades a year (sessions on which the target moved); final ratio against SPY and QQQ.
- **Tests and tools.** `tests/test_rules.py` (rules, votes, the Rearm window, the investable mapping, E0/E1/E2 against hand-built `core.sim` runs, the metrics) and `tests/test_results.py`. The simple-mean RSI, the stochastic RSI and the pandas percentile of the post's code were added to `signals.trend` for this study (commit 319b6e5, 100% coverage).

## Registered hypotheses

| | Bar (`meta.yaml`) | Result | |
|---|---|---|---|
| H1 parity | 13 of 15 rows within 1.5 pp CAGR and 0.05 Sharpe | 14 of 15 | pass |
| H2 D+0 to D+1 | median loss over 13 rules at most 2.0 pp; Quad K2 at most 2.0 | median 2.014, Quad K2 2.014 | fail |
| H3 open or close | Quad K2 open within 1.0 pp of the same close; open at or above next close in at least 7 of 13 | -5.12 pp; 2 of 13 | fail |
| H4 exit asset | (a) ZROZ first for at least 5 of 7; (b) IEF at or above T-bills for at least 5; (c) KMLM not above IEF for at least 5 | 2; 7; 2 | fail |
| H5 stable exits | Quad K2 Spearman of the exits between eras at least 0.5 | -0.25 | fail |
| H6 order survives | Spearman of the Sortino with the post at least 0.8 and Octa K6 QLD in the top 3 | 0.751; rank 6 | fail |
| H7 Quint is a regime | Quint K3 TQQQ Sortino 2010-2026 minus 1988-2009 at least 0.30 | +1.008 | pass |
| H8 gates | none of the 4 series passes the five required gates at the family's n | none passes | pass |
| H9 weekly check | Quad K2 loses at most 1.0 pp and trades at most half as often | -3.75 pp; 0.42 of the trades | fail |

## Parity with the post's table

The post's formula on the post's window (10,150 sessions), against the post's table:

| rule | CAGR | post | Sharpe | post | Sortino | post | MDD | post | within |
|---|---|---|---|---|---|---|---|---|---|
| Quad Risk K2 | 30.25% | 31.06% | 0.907 | 0.919 | 1.239 | 1.258 | -63.42% | -64.50% | yes |
| Octa Price K6 QLD | 31.77% | 32.05% | 0.985 | 0.983 | 1.375 | 1.375 | -57.86% | -57.81% | yes |
| Octa Price K6 TQQQ | 40.83% | 40.26% | 0.964 | 0.951 | 1.284 | 1.268 | -63.95% | -64.24% | yes |
| Rearm T35D60 | 35.11% | 36.66% | 0.941 | 0.962 | 1.176 | 1.207 | -55.54% | -55.48% | no |
| Rearm T20D90 | 38.28% | 38.99% | 0.968 | 0.975 | 1.216 | 1.228 | -55.54% | -55.48% | yes |
| Rearm T20D120 | 38.26% | 39.01% | 0.953 | 0.961 | 1.195 | 1.207 | -55.54% | -55.48% | yes |
| Quint Overlay | 37.74% | 38.46% | 0.865 | 0.872 | 1.071 | 1.084 | -63.73% | -64.54% | yes |
| Quint K3 QLD | 19.53% | 19.38% | 0.675 | 0.668 | 0.910 | 0.907 | -71.90% | -70.07% | yes |
| Quint K3 TQQQ | 22.20% | 21.48% | 0.650 | 0.637 | 0.846 | 0.833 | -88.70% | -87.69% | yes |
| LRS SSO | 13.69% | 13.88% | 0.658 | 0.664 | 0.751 | 0.759 | -51.78% | -51.67% | yes |
| LRS UPRO | 16.40% | 16.40% | 0.605 | 0.605 | 0.691 | 0.691 | -71.26% | -71.20% | yes |
| LRS QLD | 18.53% | 18.33% | 0.654 | 0.648 | 0.748 | 0.741 | -82.53% | -82.54% | yes |
| LRS TQQQ | 20.96% | 19.94% | 0.625 | 0.609 | 0.716 | 0.696 | -94.33% | -94.36% | yes |
| SPY B&H | 11.49% | 11.49% | 0.682 | 0.682 | 0.842 | 0.842 | -55.14% | -55.14% | yes |
| QQQ B&H | 14.58% | 14.58% | 0.659 | 0.658 | 0.868 | 0.866 | -82.97% | -82.97% | yes |

The two benchmarks, LRS UPRO and Octa K6 QLD reproduce to within 0.3 points of CAGR; LRS TQQQ and Quint K3 TQQQ come out 1.0 and 0.7 above the post, the Rearm rules 0.7 to 1.6 below it, and Quad K2 0.8 below. The Rearm rules read the volatility of ZROZ over 1260 sessions: with that percentile computed on the whole history of ZROZ (from 1962) instead of the frame of the panel, Rearm T35D60 is 33.73% (a larger gap), so the frame choice moves the result by 1.4 points for that rule; neither reading is tuned. The source of the remaining gap is not identified (the candidates are the store's simulated series against the post's, and the treatment of the warm-up). The ranking by Sortino of the 13 rules in the parity pass has a Spearman of 0.999 with the post's.

## D+0 against D+1 (pass `main`)

| rule | D+0 CAGR | D+1 CAGR | D+2 CAGR | loss D+0 to D+1 (pp) | D+1 Sortino | D+1 MDD | trades a year |
|---|---|---|---|---|---|---|---|
| Quad Risk K2 | 25.31% | 23.30% | 22.83% | 2.01 | 1.015 | -58.71% | 9.6 |
| Octa Price K6 QLD | 25.86% | 17.23% | 13.34% | 8.63 | 0.870 | -64.92% | 21.6 |
| Octa Price K6 TQQQ | 34.27% | 20.17% | 14.30% | 14.10 | 0.815 | -70.94% | 21.6 |
| Rearm T35D60 | 27.71% | 24.80% | 25.74% | 2.91 | 0.924 | -57.25% | 13.7 |
| Rearm T20D90 | 29.39% | 25.77% | 27.02% | 3.61 | 0.940 | -57.25% | 13.9 |
| Rearm T20D120 | 29.39% | 25.75% | 26.70% | 3.64 | 0.935 | -57.25% | 13.9 |
| Quint Overlay | 28.51% | 25.01% | 26.35% | 3.50 | 0.872 | -63.14% | 22.2 |
| Quint K3 QLD | 14.89% | 14.00% | 15.31% | 0.89 | 0.727 | -73.69% | 18.7 |
| Quint K3 TQQQ | 16.99% | 16.01% | 17.63% | 0.98 | 0.711 | -92.49% | 18.7 |
| LRS SSO | 12.47% | 12.66% | 12.05% | -0.19 | 0.719 | -42.79% | 6.1 |
| LRS UPRO | 14.96% | 15.25% | 14.31% | -0.29 | 0.671 | -57.81% | 6.1 |
| LRS QLD | 17.17% | 17.94% | 17.54% | -0.77 | 0.736 | -69.82% | 6.8 |
| LRS TQQQ | 19.16% | 20.18% | 19.43% | -1.02 | 0.711 | -86.96% | 6.8 |
| SPY B&H | | 11.25% | | | 0.873 | -55.14% | |
| QQQ B&H | | 14.53% | | | 0.880 | -82.97% | |

Quad Risk K2, the Rearm rules and the Quint Overlay lose 2 to 3.6 points to the delay; Octa K6 loses 8.6 (QLD) and 14.1 (TQQQ) and trades 21.6 times a year (only the Quint Overlay trades more, 22.2, and loses 3.5), and an additional session (D+2) takes the TQQQ version to 14.30%. The Quint rules lose only 0.9 to 1.0 to the delay, and one more session (D+2) gives them 1.3 to 1.6 back over D+1; the LRS rules gain 0.2 to 1.0 from D+1. The five-basis-point cost is a minor part for Quad K2 (24.48% at D+1 without cost against 23.30%); at 2 and 3 times the cost Quad K2 makes 22.13% and 20.96%. Part of the post-to-main gap is the window and not the delay: Quad Risk K2 at the same close and without cost makes 30.25% in the post's window and 26.52% from 1988; the two windows differ at both ends (the 1986-87 start is gone and the last 7 months, including the last 3 at -20.5%, are in) and use different indicator frames, so the 3.7 points are not split between them.

The rule that comes out ahead in `main` is not the post's: by Sortino at D+1 the order is Quad Risk K2 (1.015), the Rearm T20D90, T20D120 and T35D60, the Quint Overlay and Octa K6 QLD (0.870), with the buy-and-hold of QQQ at 0.880 and SPY 0.873. Octa K6 QLD, first in the post (1.375), is sixth of 13 (H6: Spearman 0.751 with the post's Sortino, bar 0.8; the post's order in the parity pass has a Spearman of 0.999).

![Growth of 1 of the post's formula and of the rule you can trade](assets/fig01-post-rules-growth.png)

## Open or close (pass `real`)

| rule | same close (D+0) | next open | next close (D+1) | open - D+0 (pp) | open - D+1 (pp) |
|---|---|---|---|---|---|
| Quad Risk K2 | 24.34% | 19.21% | 21.65% | -5.12 | -2.44 |
| Octa Price K6 QLD | 18.93% | 16.14% | 19.11% | -2.79 | -2.98 |
| Octa Price K6 TQQQ | 27.72% | 21.77% | 27.16% | -5.95 | -5.39 |
| Rearm T35D60 | 28.62% | 24.43% | 26.81% | -4.20 | -2.38 |
| Rearm T20D90 | 29.59% | 24.90% | 27.20% | -4.70 | -2.30 |
| Rearm T20D120 | 30.39% | 25.92% | 28.02% | -4.48 | -2.11 |
| Quint Overlay | 32.35% | 27.40% | 30.32% | -4.95 | -2.92 |
| Quint K3 QLD | 23.45% | 23.84% | 31.42% | 0.39 | -7.58 |
| Quint K3 TQQQ | 33.67% | 34.39% | 46.43% | 0.72 | -12.03 |
| LRS SSO | 15.04% | 13.44% | 12.94% | -1.60 | 0.49 |
| LRS UPRO | 20.29% | 17.60% | 16.92% | -2.69 | 0.68 |
| LRS QLD | 20.67% | 18.69% | 19.44% | -1.98 | -0.75 |
| LRS TQQQ | 27.63% | 24.31% | 24.66% | -3.33 | -0.36 |
| SPY B&H | | | 14.13% | | |
| QQQ B&H | | | 18.46% | | |

The next open is below the same close for 11 of the 13 rules (the exceptions are the two Quint rules, +0.4 and +0.7) and below the next close for 11 (the exceptions: LRS SSO and UPRO, by 0.5 and 0.7). H3 fails on both parts: Quad Risk K2 is 5.12 points away from its D+0 and the open beats the next close for 2 rules, not 7.

The funds' own returns are concentrated in the night. Over the real window QLD earned 21.5% a year between the close and the next open and 7.5% inside the session (total 30.6%); TQQQ 33.2% and 4.1%; SSO 15.4% and 6.2%; UPRO 21.3% and 6.2%; ZROZ 0.2% and 2.0%. A rule that switches on at the next open misses the night that a close order would have caught, and one that switches off at the open sits through the night: this fits the gap between the open and the same close, not the gap between the open and the next close, and it was not tested separately (the overnight block was added after the run). The Quint rules are the opposite case: they do better at the next close than at the next open, by 7.6 points (QLD) and 12.0 (TQQQ), and better at either than at the same close in the real window.

![CAGR by execution mode](assets/fig02-execution-gap.png)

## The exit asset (the lens of `trend-sleeve/002`)

Sortino of the 7 on/off rules over the 7 exits (pass `main`, D+1, 5 bps, 1988 to 2026; the cells of ZROZ for the first five rules and of T-bills for the two LRS rules are the post's own):

| rule | ZROZ | TLT | IEF | CASHX | GLD | QQQ 1x | KMLM | best | worst |
|---|---|---|---|---|---|---|---|---|---|
| Quad Risk K2 | 1.015 | 0.949 | 0.933 | 0.821 | 0.922 | 0.927 | 0.930 | ZROZ | CASHX |
| Octa Price K6 QLD | 0.870 | 0.790 | 0.764 | 0.614 | 0.768 | 0.842 | 0.759 | ZROZ | CASHX |
| Octa Price K6 TQQQ | 0.815 | 0.741 | 0.719 | 0.604 | 0.734 | 0.821 | 0.725 | QQQ 1x | CASHX |
| Quint K3 QLD | 0.727 | 0.708 | 0.706 | 0.635 | 0.717 | 0.809 | 0.721 | QQQ 1x | CASHX |
| Quint K3 TQQQ | 0.711 | 0.686 | 0.682 | 0.626 | 0.696 | 0.785 | 0.697 | QQQ 1x | CASHX |
| LRS QLD | 0.835 | 0.806 | 0.809 | 0.736 | 0.809 | 0.860 | 0.833 | QQQ 1x | CASHX |
| LRS TQQQ | 0.799 | 0.769 | 0.768 | 0.711 | 0.775 | 0.830 | 0.789 | QQQ 1x | CASHX |

- **T-bills are the worst exit for all 7 rules** (7 of 7 in last place), as in `trend-sleeve/002`, where T-bills were the worst exit of the 20% slice. IEF is at or above T-bills for all 7 (H4b passes). The post tested only ZROZ: it holds for Quad K2 and Octa K6 QLD, where ZROZ is first, and not for the other five rules, where the unlevered QQQ is first.
- **ZROZ is first for 2 of the 7 rules** (bar 5: H4a fails). **KMLM is not above IEF for only 2 of 7** (bar 5: H4c fails): where `trend-sleeve/002` found that managed futures do not take the seat of IEF on the sleeve, here (the store's simulated KMLM, 1988 on) the KMLM beats IEF in Sortino for 5 of 7 rules, by 0.006 to 0.024 (the two where it does not are Quad Risk K2, 0.930 against 0.933, and Octa K6 QLD, 0.759 against 0.764). The two studies ask different things: `002` is a 20% slice in a portfolio with an SPA bar, this is a rule that holds 100% of one asset or the other.
- **The order is not stable across eras** (H5): for Quad Risk K2 the best exit is ZROZ in 1988-2009 (Sortino 1.060) and QQQ 1x in 2010-2026 (1.143, with GLD 1.085 second); the Spearman of the two orders is -0.25. None of the 7 rules reaches 0.5 (Spearman between -0.46 and 0.46): ZROZ is first in the first era for 5 of 7 and gold or QQQ 1x in the second for all 7, the legacy's line that "ZROZ leads the long history, gold the recent". For Quad K2 the cash exit is the worst in both eras (0.762 and 0.930).

| exit (Quad Risk K2) | Sortino 1988-2009 | Sortino 2010-2026 | CAGR 1988-2009 | CAGR 2010-2026 |
|---|---|---|---|---|
| ZROZ | 1.060 | 0.961 | 25.70% | 20.26% |
| TLT | 0.941 | 0.975 | 22.65% | 20.74% |
| IEF | 0.914 | 0.978 | 22.40% | 21.48% |
| CASHX | 0.762 | 0.930 | 19.10% | 21.61% |
| GLD | 0.827 | 1.085 | 18.12% | 24.22% |
| QQQ 1x | 0.806 | 1.143 | 16.37% | 26.52% |
| KMLM | 0.901 | 0.990 | 20.69% | 21.43% |

![Sortino by exit asset](assets/fig03-exit-asset-sortino.png)

![Quad Risk K2: the exits by era](assets/fig04-exit-by-era.png)

## The weekly check (comment 21.1)

| rule | daily CAGR | weekly CAGR | loss (pp) | daily trades/yr | weekly trades/yr |
|---|---|---|---|---|---|
| Quad Risk K2 | 23.30% | 19.55% | 3.75 | 9.6 | 4.0 |
| Octa Price K6 QLD | 17.23% | 16.09% | 1.14 | 21.6 | 9.8 |
| Octa Price K6 TQQQ | 20.17% | 17.96% | 2.21 | 21.6 | 9.8 |
| Rearm T35D60 | 24.80% | 21.87% | 2.93 | 13.7 | 6.4 |
| Rearm T20D90 | 25.77% | 22.83% | 2.94 | 13.9 | 6.6 |
| Rearm T20D120 | 25.75% | 22.66% | 3.09 | 13.9 | 6.6 |
| Quint Overlay | 25.01% | 22.43% | 2.58 | 22.2 | 9.8 |
| Quint K3 QLD | 14.00% | 16.79% | -2.79 | 18.7 | 8.4 |
| Quint K3 TQQQ | 16.01% | 18.73% | -2.72 | 18.7 | 8.4 |
| LRS SSO | 12.66% | 12.68% | -0.02 | 6.1 | 3.1 |
| LRS UPRO | 15.25% | 15.03% | 0.22 | 6.1 | 3.1 |
| LRS QLD | 17.94% | 17.59% | 0.35 | 6.8 | 3.1 |
| LRS TQQQ | 20.18% | 19.40% | 0.78 | 6.8 | 3.1 |

Checking once a week halves the trades (Quad K2 0.42 of the daily, so the trades half of H9 passes) but costs 3.75 points of CAGR for Quad K2 (bar 1.0: H9 fails), 2.6 to 3.1 for the Rearm rules and the Overlay, and 0.8 or less for LRS (LRS SSO and UPRO about nothing). The Quint rules improve by 2.7 to 2.8 points; the cause was not tested (in `main` they lose 0.9 to 1.0 to a one-day delay but gain from a two-day one, and in `real` the next close is 8.0 and 12.8 points above the same close). The trades a year the comment [16] asked for: 9.6 (Quad K2), 13.7 to 13.9 (Rearm), 21.6 (Octa K6), 22.2 (Overlay), 18.7 (Quint K3), 6.1 to 6.8 (LRS), measured as sessions on which the target moved.

![CAGR with the daily and the weekly check](assets/fig05-weekly-vs-daily.png)

## The signal read on QQQ

Quad K2 and the Rearm rules read the QLD; the legacy `qld_tqqq_long_horizon` read QQQ with the volatility cap scaled to 20%. The five rules that read the QLD with the votes computed on QQQ and the cap at 20%:

| rule | Sortino, signal on the fund | Sortino, signal on QQQ | gap | CAGR fund | CAGR QQQ signal |
|---|---|---|---|---|---|
| Quad Risk K2 | 1.015 | 0.924 | -0.091 | 23.30% | 20.97% |
| Rearm T35D60 | 0.924 | 0.873 | -0.051 | 24.80% | 22.88% |
| Rearm T20D90 | 0.940 | 0.881 | -0.059 | 25.77% | 23.62% |
| Rearm T20D120 | 0.935 | 0.885 | -0.050 | 25.75% | 23.99% |
| Quint Overlay | 0.872 | 0.833 | -0.039 | 25.01% | 23.06% |

## The order of the post and the regime of Quint

| rule | post rank | rebuilt rank (`main`) | post Sortino | rebuilt Sortino (`main`) | rebuilt Sortino (parity) |
|---|---|---|---|---|---|
| Octa Price K6 QLD | 1 | 6 | 1.375 | 0.870 | 1.375 |
| Octa Price K6 TQQQ | 2 | 7 | 1.268 | 0.815 | 1.284 |
| Quad Risk K2 | 3 | 1 | 1.258 | 1.015 | 1.239 |
| Rearm T20D90 | 4 | 2 | 1.228 | 0.940 | 1.216 |
| Rearm T35D60 | 5 | 4 | 1.207 | 0.924 | 1.176 |
| Rearm T20D120 | 6 | 3 | 1.207 | 0.935 | 1.195 |
| Quint Overlay | 7 | 5 | 1.084 | 0.872 | 1.071 |
| Quint K3 QLD | 8 | 9 | 0.907 | 0.727 | 0.910 |
| Quint K3 TQQQ | 9 | 12 | 0.833 | 0.711 | 0.846 |
| LRS SSO | 10 | 10 | 0.759 | 0.719 | 0.751 |
| LRS QLD | 11 | 8 | 0.741 | 0.736 | 0.748 |
| LRS TQQQ | 12 | 11 | 0.696 | 0.711 | 0.716 |
| LRS UPRO | 13 | 13 | 0.691 | 0.671 | 0.691 |

Quint Risk is a regime rule: Quint K3 TQQQ has a Sortino of 0.329 in 1988-2009 (CAGR -1.74%) and 1.337 in 2010-2026 (CAGR 44.03%): +1.008 (bar 0.30, H7 passes). Quint K3 QLD goes from 0.370 (CAGR 3.13%) to 1.297 (29.90%). Over the same eras SPY goes from 0.748 to 1.043 and QQQ from 0.742 to 1.162, so part of every rule's improvement is the market's. The post's own Tiingo numbers for 2010+ (Quint K3 QLD 36.26% and -37.54%; TQQQ 53.00% and -51.03%) are not reproduced in the real window (D+0 23.45% and -65.07% for QLD, 33.67% and -72.57% for TQQQ; D+1 31.42% and -51.82%, 46.43% and -58.50%): they sit above D+0 and closer to D+1; the reason is not identified.

## Relative equity

Against QQQ buy-and-hold and SPY (pass `main`, D+1, 1988-2026, days after the first 252 sessions; rolling windows of 10 years, one entry a month):

| rule | days above QQQ | 10-year windows above QQQ | final ratio vs QQQ | days above SPY | 10-year windows above SPY | final ratio vs SPY |
|---|---|---|---|---|---|---|
| Quad Risk K2 | 99.16% | 96.83% | 17.56 | 97.84% | 100.00% | 54.10 |
| Octa Price K6 QLD | 69.11% | 68.88% | 2.47 | 75.71% | 94.24% | 7.60 |
| Octa Price K6 TQQQ | 69.82% | 81.27% | 6.47 | 76.06% | 95.68% | 19.94 |
| Rearm T35D60 | 97.54% | 86.46% | 28.61 | 96.65% | 93.08% | 88.18 |
| Rearm T20D90 | 97.82% | 91.64% | 38.73 | 97.04% | 95.68% | 119.36 |
| Rearm T20D120 | 97.08% | 91.35% | 38.43 | 96.57% | 94.81% | 118.45 |
| Quint Overlay | 96.39% | 89.91% | 30.54 | 96.02% | 92.22% | 94.12 |
| Quint K3 QLD | 0.58% | 47.84% | 0.83 | 17.68% | 59.94% | 2.56 |
| Quint K3 TQQQ | 10.78% | 41.50% | 1.64 | 17.62% | 46.40% | 5.06 |
| LRS SSO | 30.46% | 34.01% | 0.53 | 87.98% | 84.44% | 1.65 |
| LRS UPRO | 84.93% | 61.38% | 1.30 | 94.34% | 94.52% | 3.99 |
| LRS QLD | 70.19% | 76.37% | 3.17 | 75.15% | 95.39% | 9.78 |
| LRS TQQQ | 71.94% | 89.63% | 6.59 | 75.41% | 94.24% | 20.31 |
| 46-week high gate | 96.95% | 99.42% | 21.11 | 95.32% | 100.00% | 65.07 |

The rules that beat QQQ by a margin that lasts are Quad Risk K2 (above QQQ on 99.16% of the days and in 96.83% of the 10-year windows), the three Rearm rules (about 97% of the days, 86% to 92% of the windows), the Quint Overlay (96.39%, 89.91%) and the 46-week high gate (96.95%, 99.42%). Octa K6 beats QQQ on about 69% of the days only; Quint K3 QLD and LRS SSO end below QQQ (final ratio 0.83 and 0.53), and Quint K3 TQQQ ends 1.64 times ahead while being above QQQ on only 10.78% of the days. The comment [8] (a -55% drawdown, the same as SPY): Quad K2's maximum drawdown is -58.7% and the Rearm rules' -57.2% (SPY -55.1%, QQQ -83.0%); the longest time under water is 3.9 years for Quad K2, 5.7 for Rearm T35D60, 6.6 for SPY and 14.9 for QQQ.

![Drawdown from the running high](assets/fig06-drawdowns.png)

![Strategy over QQQ buy and hold](assets/fig07-relative-to-qqq.png)

The 46-week high gate (QLD while QQQ is above 85% of its 46-week high, otherwise T-bills; not in the post) makes 23.83% with a Sortino of 0.912 and a drawdown of -57.8%, trading 1.3 times a year; the legacy reported 23.42% and -63.67% on its own window.

## Tax

The 13 rules and the two benchmarks through `core.sim` with Law 14,754 (15%, the PTAX, loss carried forward), pass `main`, the CAGR if everything were sold at the end:

| rule | CAGR before tax | CAGR liquidated | tax paid (USD, on 10,000) |
|---|---|---|---|
| Quad Risk K2 | 23.30% | 20.32% | 3,031,886 |
| Octa Price K6 QLD | 17.23% | 14.72% | 438,483 |
| Octa Price K6 TQQQ | 20.17% | 17.55% | 1,045,827 |
| Rearm T35D60 | 24.80% | 21.67% | 4,734,025 |
| Rearm T20D90 | 25.77% | 22.55% | 6,298,515 |
| Rearm T20D120 | 25.75% | 22.52% | 6,247,098 |
| Quint Overlay | 25.01% | 21.76% | 5,121,161 |
| Quint K3 QLD | 14.00% | 12.13% | 163,733 |
| Quint K3 TQQQ | 16.01% | 14.18% | 315,394 |
| LRS SSO | 12.66% | 10.74% | 124,982 |
| LRS UPRO | 15.25% | 13.22% | 279,977 |
| LRS QLD | 17.94% | 15.74% | 590,885 |
| LRS TQQQ | 20.17% | 17.97% | 1,202,326 |
| SPY B&H | 11.25% | 10.79% | 0 |
| QQQ B&H | 14.53% | 14.05% | 0 |

Tax takes 1.8 to 3.3 points a year from the rotations and 0.5 from the buy-and-holds, which keeps the rotations that led ahead of QQQ: Quad Risk K2 (20.32%) and the Rearm rules (21.7% to 22.6%) against QQQ (14.05%). It does change two pairs: after tax LRS SSO falls just below SPY (10.74% against 10.79%) and LRS UPRO falls below QQQ (13.22% against 14.05%, from 15.25% against 14.53%). The tax of the LRS family and the regimes of the US are in `trend-sleeve/009`.

## Gates and the deflated Sharpe

The five required gates for the four series of the decision (pass `main`, D+1, before tax; the PBO is the CSCV of the 78 columns, 16 blocks, 12,870 splits):

| series | PBO | DSR (family n) | walk-forward | bootstrap | cost stress | all five |
|---|---|---|---|---|---|---|
| Quad Risk K2 | 0.298, pass | p 0.855, fail | 8 of 8, pass | pass | pass | fail |
| Rearm T35D60 | 0.298, pass | p 0.859, fail | pass | pass | pass | fail |
| Rearm T20D120 | 0.298, pass | p 0.852, fail | pass | pass | pass | fail |
| Octa Price K6 TQQQ | 0.298, pass | p 0.969, fail | pass | pass | pass | fail |

The deflated Sharpe p-values (smaller is better; the gate wants 0.05 or less):

| series | p raw, n = 78 | p raw, family n | p raw, vote-hunt n | p excess, n = 78 | p excess, family n | p excess, vote-hunt n |
|---|---:|---:|---:|---:|---:|---:|
| Quad Risk K2 | 0.0124 | 0.8554 | 0.8549 | 0.0405 | 0.9408 | 0.9406 |
| Rearm T35D60 | 0.0133 | 0.8594 | 0.8590 | 0.0387 | 0.9373 | 0.9370 |
| Rearm T20D120 | 0.0122 | 0.8524 | 0.8519 | 0.0347 | 0.9311 | 0.9308 |
| Octa Price K6 TQQQ | 0.0731 | 0.9686 | 0.9684 | 0.1436 | 0.9878 | 0.9877 |

Everything passes except the deflated Sharpe, and it fails by a wide margin: the p of the raw daily returns of Quad Risk K2 is 0.0124 at the 78 configurations of this study, 0.855 at the 136,784,569 combinations of the vote hunt and 0.855 at the n of the family. The registered metric (the Sharpe in excess of T-bills) gives 0.0405 at 78, 0.9406 at the vote hunt's n and 0.9408 at the family's n. The post said DSR and PBO failed; here PBO passes (0.298, over the 78 columns of this study and not over the 136 million) and DSR fails when the vote hunt is counted. The expected power of the gates at that n is about 0 (the table's floor, not an exact zero). The monitoring gates, which are not required: the last 12 months are -17.2% and the last 3 months -20.5% for Quad Risk K2.

## Robustness

| rule | D+1 CAGR | no cost | 2x cost | 3x cost | Sortino 1988-2009 | Sortino 2010-2026 | longest under water (years) |
|---|---|---|---|---|---|---|---|
| Quad Risk K2 | 23.30% | 24.48% | 22.13% | 20.96% | 1.060 | 0.961 | 3.9 |
| Octa Price K6 QLD | 17.23% | 19.79% | 14.73% | 12.28% | 0.821 | 0.963 | 3.9 |
| Octa Price K6 TQQQ | 20.17% | 22.80% | 17.61% | 15.09% | 0.715 | 0.998 | 6.6 |
| Rearm T35D60 | 24.80% | 26.14% | 23.47% | 22.16% | 0.906 | 0.966 | 5.7 |
| Rearm T20D90 | 25.77% | 27.14% | 24.42% | 23.09% | 0.936 | 0.961 | 5.5 |
| Rearm T20D120 | 25.75% | 27.11% | 24.40% | 23.07% | 0.918 | 0.975 | 4.4 |
| Quint Overlay | 25.01% | 26.98% | 23.07% | 21.16% | 0.821 | 0.961 | 9.5 |
| Quint K3 QLD | 14.00% | 16.15% | 11.89% | 9.82% | 0.370 | 1.297 | 14.0 |
| Quint K3 TQQQ | 16.01% | 18.20% | 13.87% | 11.76% | 0.329 | 1.337 | 17.1 |
| LRS SSO | 12.66% | 13.35% | 11.98% | 11.30% | 0.733 | 0.702 | 4.5 |
| LRS UPRO | 15.25% | 15.95% | 14.56% | 13.86% | 0.657 | 0.689 | 6.0 |
| LRS QLD | 17.94% | 18.74% | 17.14% | 16.35% | 0.703 | 0.797 | 10.9 |
| LRS TQQQ | 20.18% | 20.99% | 19.36% | 18.56% | 0.671 | 0.786 | 14.4 |

At 3 times the cost, five rules are below QQQ's 14.53%: Quint K3 QLD and LRS SSO already were at the base cost, and Octa K6 QLD, Quint K3 TQQQ and LRS UPRO join them. The eras and the extra session (D+2) are in the tables above.

## What changed vs the original post

| | Post #49 | Here | Why |
|---|---|---|---|
| Execution | the signal of t-1 earns the return of t, same close, no cost | D+1 with 5 bps a side in `main`; the same close, the next open and the next close in `real` | the post's convention needs a closing-auction order; a delay costs 2.0 to 14.1 points a year for Quad K2, Octa K6 and the Rearm rules, 0.9 to 1.0 for Quint, and nothing for LRS |
| Window | 1986-01-03 to 2026-04-17 | 1988-01-04 to 2026-11-27 for `main`; the post's window in `parity`; 2010-02-11 for `real` | every signal is ready and `KMLMSIM` exists from 1988; Quad K2 at the same close without cost is 3.7 points lower from 1988 (the windows differ at both ends) |
| LRS1.20 | the on leg x 1.20 on every on day, summing to 1.20 (or 1.15 with the override) | 60% QLD + 40% TQQQ (a QLD day), 100% TQQQ in the window, with the same override | `core.sim` allows no weight sum above 1; a 3.6x fund does not exist |
| Signal source | Quad K2 and the Rearm rules read the QLD (40% volatility cap); the Octa and Quint votes read QQQ | the same, plus a check with QQQ and a 20% cap (the legacy long-horizon study's choice): 0.04 to 0.09 of Sortino lower | the rules as registered; the check is a robustness cell |
| Exit | ZROZ only | 7 exits; T-bills worst for all 7 rules, QQQ 1x best for 5 | comment 2 asked for T-bills |
| Check | daily | the weekly check costs 3.75 points for Quad K2 | comment 21.1 |
| n | "DSR/PBO failed", no n | 78 here; 138,394,334 for the family; 136,784,569 vote combinations | the honest n includes the search that found Octa and Quint |
| RSI | the post's code uses simple means (a zero loss is 50) | the same, `rsi(smoothing="simple")` | the votes of Octa and Quint were built with it |
| Parity | 15 rows | 14 within 1.5 points of CAGR and 0.05 of Sharpe | the Rearm T35D60 row is 1.55 points below |
| "Top result 39.0% CAGR" | the table's best (Octa K6 TQQQ 40.26%, Rearm T20D120 39.01%) | at D+1 with 5 bps: 25.75% (Rearm T20D120); Quad Risk K2 23.30% | the delay, the cost, the window and the investable LRS1.20 |
| Quint 2010+ | 36.26% and 53.00% (Tiingo) | 23.45% and 33.67% at D+0, 31.42% and 46.43% at D+1 (real funds) | not reproduced; closer to D+1 |

The commenters' points: [2] (only ZROZ, test T-bills first) is the exit section, and its question on how the SIMs were made is answered only by the parity (14 of 15): the store's series are used as they are and their construction is not re-derived here; [8] (the -55% drawdown, time under water) is in the relative equity section; [16] (trades a year) is in the weekly section; [21.1] (weekly) is the weekly section; [5], [10] and [20] (LRS1.20 and the override) are the formula in Data & method.

## Conclusion / what I'd run

The post's table reproduces and its ranking of the rules does not survive a trade you could place: the order of the post (Octa K6 first) becomes Quad Risk K2 first, then the Rearm rules, at D+1 with 5 bps a side, with a CAGR 8 to 20 points lower for the top rows of the post. Octa K6, which trades 21.6 times a year, loses the most to a one-day delay (8.6 and 14.1 points); the next open does worse than the same close for 11 of 13 rules and than the next close for 11 of 13; and checking once a week costs 3.75 points for the best rule. Of the exits, T-bills are the worst exit for all 7 on/off rules tested and ZROZ, which the post used in 5 of its 7 on/off rules and in every Rearm, is the best for only 2 of those 7; its order against IEF, QQQ and gold changes with the era (Spearman below 0.5 for all 7). Quad Risk K2 (23.30%, Sortino 1.015, -58.7%, 3.9 years under water, against QQQ's 14.53%, 0.880, -83.0%, 14.9 years) and the Rearm rules still beat QQQ on 97% to 99% of the days, but no rule passes the deflated Sharpe at the honest n, the last 12 months are -17.2% for Quad K2, and the rules were picked after the whole sample by the author and again here. This is research, not a recommendation: nothing here says a rule is safe to run.

## Caveats

- **Funds are historical series, no due diligence.** QLD, TQQQ, SSO, UPRO, ZROZ, TLT, IEF, GLD, KMLM and the T-bills series are inputs and comparators, not recommendations or holdings: no due diligence was read for them.
- **Simulated before launch.** The `SIM` series stand in for the funds before their launch (QLD and SSO 2006, UPRO 2009, ZROZ 2009, TQQQ 2010); the real funds are only in `real`. `KMLMSIM` and `GLDSIM` are the store's simulations; DBMF is out of the exit grid (DBMFSIM starts in 2000).
- **Next open only from 2010.** The simulated series have no open, so E1 is only in `real` (4,225 sessions); the open of a leveraged fund is a thin first print, and the model fills the whole order there.
- **Investable LRS1.20.** The Rearm rules in `main` and `real` are not the post's rule: 60/40 QLD/TQQQ and 100% TQQQ in the window are close to, not equal to, 1.2 x QLD and 1.2 x TQQQ. The parity pass has the scalar and reproduces the post's table within the bars for 3 of the 4 Rearm rows.
- **Not rebuilt.** `sector_letf_risk_off` is a note: the legacy found TECL/XLK ahead in 90 of 90 ten-year entries and SOXL with ZROZ ahead of the SMH in 1 of 41; the store has no XLK, SMH or semiconductor series before 2001. `binary_signal_rotation_check` (235 rows) goes to the ledger and its comparison of public rules to study 029. The legacy trials (136,784,569 and 532) are two ledger rows, not rebuilt.
- **Added after the pre-registration.** The overnight split of the real funds (the `overnight` block of `summary.json`, a diagnostic and not a hypothesis) was added after the first run; `meta.yaml` did not change. The ledger counts it as nothing (no configuration).
- **Part of the sensitivity is by construction.** The cost grid at 2x and 3x rests on the same set of days; the eras are read on the returns of one run (the position at the era boundary carries over).
- **DSR and the metric.** `meta.yaml` names the Sharpe in excess of T-bills as the gates' metric, but the gate reads the raw returns (p 0.855 for Quad Risk K2, against 0.941 on the excess Sharpe); this is a departure from the registration, reported in the DSR table, and no verdict changes.
- **Overlap in the ledger.** The legacy vote hunt's 136.8 million may overlap with the 192 of the post-close loop and with the family's earlier rows; counting both is conservative.
- **Not explained.** The 1.55-point gap of Rearm T35D60 in the parity (and 0.7 to 0.8 of the other Rearm rules and Quad K2), and the post's Quint 2010+ numbers, are not reproduced; no explanation was tested.
- **One history.** One path since 1988 (and the post's since 1986), simulated before the funds existed; the drawdowns and the last 12 months (-17.2% for Quad K2) are the model's.
- **The rules were picked after the whole sample** by the author, so every p-value is a floor of the true deflation.

## Reproduce

```sh
uv run python studies/trend-sleeve/011-qld-tqqq-rotation/src/run.py    # about 20 seconds, writes results/ and assets/
uv run pytest studies/trend-sleeve/011-qld-tqqq-rotation/tests
```

## References

- Post #49: https://www.reddit.com/r/LETFs/comments/1tbnksd/i_backtested_qldtqqq_rotation_rules_from_19862026/ (the dashboard of 13 rules).
- Bailey, D., Lopez de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5).
- Bailey, D., Borwein, J., Lopez de Prado, M., Zhu, Q. (2017). The probability of backtest overfitting. *Journal of Computational Finance* 20(4).
- Brazil, Law 14,754/2023, art. 9 (capital gains of offshore investments, 15%, loss carried forward).
- Studies `trend-sleeve/010-letf-rotation-hunt`, `trend-sleeve/002-sleeve-exit-asset`, `trend-sleeve/009-lrs-fees-and-taxes`, `foundation/002-relative-equity-vs-benchmark`.

<!-- validation: keep-draft. Two Opus rounds. Round 1 reproduced the run byte for byte, found the pre-registration intact (single meta.yaml commit f9c8a16, before the rules and the run) and every table number matching summary.json, and listed text claims stronger than the data (ranges, "every rule", the window attribution, the pasted gates tables), all fixed in 8500cea. Round 2 checked those fixes and found one false new sentence (two pairs change after tax, not one), one untested causal remark on the weekly check, and title/conclusion wording that generalised from the 7 on/off rules to all 13; these are fixed in the verdict commit but were not re-read by a third validator (two rounds is the limit). Open items for the owner: H2 misses its bar by 0.014 pp (2.014 against 2.0); Rearm T35D60 is 1.55 pp outside the parity bar and the cause is not identified; the DSR gate reads raw returns while meta.yaml names the excess Sharpe (reported, no verdict changes); the overnight split of the real funds was added after the run as a diagnostic; no due diligence was read for the funds (historical series only). -->
