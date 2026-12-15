---
title: "Do you really need that much return? Contributions against returns on real history, with 2x, 3x, small-cap value, QQQ and NTSX+GDE"
slug: static-leverage/006-contributions-vs-returns
date: 2026-12-11
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/ETFs/comments/1c7f18k/do_you_really_need_all_this_profitability/
  id: 1c7f18k
  date: 2024-04-18
series: static-leverage
asset_class: [us-etf, letf]
topics: [savings-rate, compounding, leverage, rolling-windows]
related: [static-leverage/000-ntsx-gde-shootout, static-leverage/001-leveraged-vt, static-leverage/005-satellites-btc-scv-momentum]
---

# Do you really need that much return? Contributions against returns on real history, with 2x, 3x, small-cap value, QQQ and NTSX+GDE

**TL;DR**

- **The post's calculator reproduces to the cent.** All 120 cells of the three tables agree with the sheet's own arithmetic (it rounds to the cent every year), and with the unrounded closed form to within $0.08. The three claims hold: at 8.45% the saver with half the contribution is never ahead in 20 years, at 12% it first passes in year 19, and 0 plus 1,000 a month passes 50,000 plus 500 a month in year 12 (H1 passes).
- **"Practically twice" is right at 20 years and wrong at the other horizons.** The constant return that ties 1,000 a month with 2,000 a month at 6.45% is **11.68%, 1.81 times 6.45%** (H2 passes), but 17.0% (2.64 times) at 10 years, 9.80% (1.52 times) at 30 and 8.86% (1.37 times) at 40: the longer the plan, the less extra return it takes to offset half the contribution.
- **On real history, doubling the contribution beats a better vehicle in most 20-year windows, but not by the registered 75% for the leveraged ones (H3 fails).** Putting 10,000 plus 1,000 a month in SPY at 2x ends behind 10,000 plus 2,000 a month in SPY in **67.5%** of the 1928-2026 windows, SPY at 3x in **56.1%**, small-cap value in **81.3%**; QQQ and NTSX+GDE (1986-2026, 251 windows, about two independent 20-year periods) in **100%**. A leveraged vehicle is worth far less than a doubled contribution, but it is not dominated.
- **The contribution a SPY saver would need to match a better vehicle grows with the horizon for SPY at 2x (1.18, 1.35, 1.41, 1.61 times at 10, 20, 30 and 40 years) and not for SPY at 3x (1.29, 1.47, 1.35, 1.32)** (H4 fails on the 3x row). The 3x row peaks at 20 years and falls after; this study does not isolate why.
- **A head start loses, as the post says (H5 passes), but only after a decade.** Starting from zero with 1,000 a month finishes ahead of 50,000 plus 500 a month in **81.3%** of the 20-year windows (35.4% at 10 years, 92.7% at 30), and passes it after 10.5 years at the median (among the windows in which it passes at all). It also pays in more (240,000 against 170,000 over 20 years, 41% more), which is part of why it leads (see What changed). The answer for leverage moves with the starting era: SPY at 2x loses to doubling the contribution in 13.3% of the 20-year windows that start before 1950, in 91.2% of those that start in 1950-1985 and in 83.7% of those since 1986.

## Why

Post #181 (r/ETFs, 2024-04-18, the author's own) asked whether the profitability that people chase in QQQ-like funds matters more than how much they save. Its arithmetic: two identical savers, one putting 10% of income and one 20%; the first is "luckier" and earns 2 points more a year for 20 years, and still never has more than the second ("at no time"); the return that would tie them is "practically twice" as high; and a saver who starts today with 1,000 a month overtakes one who starts with 50,000 and adds 500 a month in the 12th year. A commenter (littlebobbytables9) put the conclusion as "saving rate matters a lot more than returns". The post used a constant-rate calculator, not history.

This study checks that arithmetic and then asks the same question of real return sequences, with contributions that keep their purchasing power. Because the series is static-leverage, the question that matters is whether a leveraged or factor vehicle compensates for saving less: how much bigger a contribution does a plain S&P 500 saver need to match someone who holds 2x or 3x, QQQ, NTSX+GDE or small-cap value, and does the answer depend on the horizon and on the era in which the plan starts?

Hypotheses (registered in `meta.yaml` before the first run; H1 to H5 were fixed after reading the post, and none was changed after the run):

- **H1**, the calculator reproduces: 120 cells within $0.01 of the sheet's recurrence and $0.10 of the closed form, plus the three claims.
- **H2**, "practically twice": r* at 20 years is at least 1.75 times 6.45%.
- **H3**, the contribution beats the leverage over 20 years: for each of five vehicles, 10,000 plus 2,000 a month in SPY ends ahead of 10,000 plus 1,000 a month in the vehicle in at least 75% of the monthly 20-year windows.
- **H4**, return matters more the longer the plan: the median multiplier of the contribution needed to tie grows strictly with the horizon (10, 20, 30, 40 years) for SPY at 2x and SPY at 3x.
- **H5**, the head start loses: 0 plus 1,000 a month ends ahead of 50,000 plus 500 a month in at least 75% of the 20-year windows in SPY.

## Data & method

**Engine.** The savings plans run on `oq_tools.retirement.lifecycle` (`CONTRIBUTE_FIXED_AMOUNT`, monthly, adjusted for inflation), not on `lumpsum_dca`: `lumpsum_dca` splits a fixed sum between contributions and has no contribution that follows inflation, and the question here is a savings plan. The contribution is constant in start-of-plan dollars (the nominal amount grows with `INFLATION`), it is paid every 21 sessions, the initial deposit sits at the close of day 0, and the final wealth is deflated at the end. Each deposit pays 5 bps and is invested net of it.

**One series per vehicle.** Each vehicle enters as a single daily series, its time-weighted curve. With pro rata contributions and calendar rebalancing the time-weighted curve does not depend on the flows, so one asset is enough. With one asset the final wealth is linear, `sv x A + c x B` (initial deposit `sv`, monthly contribution `c`), so `simulate` runs twice per vehicle, horizon and variant (one unit of initial deposit, one unit of monthly contribution) and every saver is a combination. On real data (SPY at 2x, 20 years, 947 windows) the combination matches a direct run of saver A to a relative error of 1.4e-14 (bar 1e-9). The IRR of a saver is `sequence_risk.mwrr` on the real flows; the calculator is `tvm.future_value`.

**Savers.** A: 10,000 initial plus 1,000 a month in vehicle X. B: 10,000 plus 2,000 a month in SPY (the post's pair). C: 0 plus 1,000 a month in SPY. D: 50,000 plus 500 a month in SPY. The multiplier `M_X = B_X / B_SPY` (unit monthly contribution, no initial deposit) is how many times the contribution of a SPY saver must exceed the contribution of an X saver for the two to tie: 1 is the same contribution, 2 is double, below 1 means X needs less. (The registered `meta.yaml` writes the formula the other way round, `B_SPY / B_X`, but its own description and the plan define M as the contribution a SPY saver needs, which is `B_X / B_SPY`; the code and every number here use that.)

**Vehicles** (read with `load_prices`, total return, on the sessions of SPYSIM):

| Vehicle | Chain | Window |
|---|---|---|
| SPY | SPYSIM, no expense ratio (the program's convention) | LONG |
| SPY2X | SSO from 2006-06-21 on SSOSIM | LONG |
| SPY3X | UPRO from 2009-06-25 on UPROSIM | LONG |
| SCV | AVUV from 2019-09-26 on DFSVX (from 1993-03-01) on VBRSIM less 0.25% a year, the chain of study trend-sleeve/013 | LONG |
| QQQ | QQQ from 1999-03-10 on QQQSIM (starts 1986-01-02) | MODERN |
| NTSX_GDE | NTSX 66 / GDE 34, rebalanced yearly, the funds and rules of study static-leverage/000, 5 bps a side | MODERN |

LONG is 1928-01-03 to 2026-11-27 (98.9 years); MODERN is 1986-01-02 to 2026-11-27 (40.9 years). One session of each chain has no level on its splice day (SSO, UPRO, AVUV and QQQ); the level is carried forward and the next day's return holds both days. SSOSIM and UPROSIM use the store's EFFRX as the financing rate, which has an old splice before the Fed Funds series.

**Windows.** A window starts at the first session of each month and runs `252 x horizon` sessions. LONG horizons are 10, 20, 30 and 40 years (1,067, 947, 827 and 707 windows); MODERN horizons are 10, 20 and 30 (371, 251 and 131). The windows overlap heavily: the LONG period holds about 4.9 independent 20-year periods and MODERN about 2.0. D+1 starts each window one session later. The 2x and 3x costs add (mult - 1) times the vehicle's expense ratio a year (0.89, 0.91, 0.25, 0.20, 0.20 for SPY2X, SPY3X, SCV, QQQ, NTSX_GDE; SPY has none) and raise the deposit cost to 10 and 15 bps; the deposit cost applies to A and B alike, so it cancels in the shares and in the multiplier and only the extra drag moves those rows.

## The post's calculator, rebuilt

| check | value | largest gap |
|---|---|---|
| cells within $0.01 of the sheet's recurrence | 120 of 120 | $0.00 |
| cells within $0.10 of the closed form | 120 of 120 | $0.08 |
| 8.45%: first year A is ahead | None |  |
| 12%: first year A is ahead | 19 |  |
| 0 + 1,000 passes 50,000 + 500 in year | 12 |  |

The sheet compounds once a year on the balance plus 12 contributions paid at the start of the year, and rounds to the cent each year; that recurrence matches all 120 cells exactly. The closed form of `tvm.future_value` differs by up to $0.08 because it does not round.

![The post's calculator rebuilt](assets/fig01-calculator.png)

The break-even return r* (the constant return that makes 10,000 plus 1,000 a month tie with 10,000 plus 2,000 a month at 6.45%), in the post's convention:

| years | r* | r* over 6.45% |
|---|---:|---:|
| 10 | 17.01% | 2.64x |
| 20 | 11.68% | 1.81x |
| 30 | 9.80% | 1.52x |
| 40 | 8.86% | 1.37x |

![Break-even return](assets/fig02-breakeven.png)

## The market numbers of the post

The post's 6.45% (the real return of the US market, a link whose period is not shown) is assumed to span 1972-01-03 to 2024-03-28; the other cells are the 2011 and 2013 windows of its images (CAGR and maximum drawdown on month-end levels, tolerance 0.3 and 3 points):

| image | series | metric | post value (%) | rebuilt (%) | diff (pp) | pass |
|---|---|---|---:|---:|---:|---|
| post_03 | VTISIM | cagr_nominal | 10.66 | 10.91 | +0.25 | yes |
| post_03 | VTISIM | max_drawdown | -50.89 | -50.82 | +0.07 | yes |
| post_03 | VTISIM | cagr_real | 6.45 | 6.69 | +0.24 | yes |
| post_02 | QQQ | cagr | 18.24 | 18.11 | -0.13 | yes |
| post_02 | QQQ | max_drawdown | -32.58 | -32.58 | +0.00 | yes |
| post_02 | VOO | cagr | 13.48 | 13.43 | -0.05 | yes |
| post_02 | VOO | max_drawdown | -23.91 | -23.91 | -0.00 | yes |
| post_02 | SCHG | cagr | 15.78 | 15.69 | -0.09 | yes |
| post_02 | SCHG | max_drawdown | -31.80 | -31.80 | -0.00 | yes |
| post_05 | QQQ | cagr | 19.66 | 19.34 | -0.32 | no |
| post_05 | QQQ | max_drawdown | -32.58 | -32.58 | +0.00 | yes |
| post_05 | SCHG | cagr | 17.27 | 17.00 | -0.27 | yes |
| post_05 | SCHG | max_drawdown | -31.80 | -31.80 | -0.00 | yes |

FAANG (31.73%) and the two asset-class rows (10.72%, 11.97%) are not reproducible with the store.

## 20 years on real history

Savers A and B at 20 years, base case, real terms:

**LONG window, 20 years.**

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 947 | 100.0% | 100.0% | 0.51 | 0.52 | 0.53 | 1.00 | 1.00 | 1.00 | 0.00 | -0.04 |
| SPY2X | 947 | 67.5% | 45.1% | 0.35 | 0.70 | 2.22 | 0.68 | 1.35 | 4.24 | 1.14 | 2.54 |
| SPY3X | 947 | 56.1% | 20.5% | 0.21 | 0.74 | 9.48 | 0.40 | 1.47 | 17.73 | -0.82 | 2.98 |
| SCV | 947 | 81.3% | 42.0% | 0.42 | 0.81 | 1.25 | 0.80 | 1.54 | 2.36 | 3.25 | 3.83 |

**MODERN window, 20 years.**

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 251 | 100.0% | 100.0% | 0.51 | 0.52 | 0.52 | 1.00 | 1.00 | 1.00 | 0.00 | -0.00 |
| SPY2X | 251 | 83.7% | 45.0% | 0.34 | 0.63 | 1.16 | 0.64 | 1.21 | 2.27 | 0.07 | 1.61 |
| SPY3X | 251 | 65.7% | 3.6% | 0.15 | 0.59 | 2.02 | 0.29 | 1.18 | 4.04 | -3.43 | 1.16 |
| SCV | 251 | 92.8% | 35.9% | 0.37 | 0.69 | 1.03 | 0.71 | 1.31 | 1.98 | 3.03 | 2.48 |
| QQQ | 251 | 100.0% | 29.5% | 0.63 | 0.73 | 0.94 | 1.20 | 1.38 | 1.83 | 2.83 | 2.92 |
| NTSX_GDE | 251 | 100.0% | 100.0% | 0.57 | 0.71 | 0.87 | 1.10 | 1.36 | 1.67 | 2.60 | 2.55 |

How to read it: "B ahead" is the share of windows in which the saver with 2,000 a month in SPY finishes above the saver with 1,000 a month in X. "A never ahead" is the share in which A never leads at any month end after the start (the post's "at no time"). "A/B" is the ratio of final wealth (1 is a tie). "TWR gap" is the median difference of the real time-weighted CAGR of X and SPY, and "IRR gap" the median difference of the savers' money-weighted real IRR, A minus B.

![A over B at 20 years](assets/fig03-ratio-20y.png)

Findings (all from the tables above):

- **The post's number holds for QQQ and NTSX+GDE in 1986-2026, but that is one era, and the post's "at no time" holds for NTSX+GDE only.** A median real return advantage of 2.8 and 2.6 points a year over SPY (the post assumed 2) leaves A at 73% and 71% of B's wealth at the median, and B ahead in every one of the 251 windows. A never leads at any month end in all of the NTSX+GDE windows and in only 29.5% of the QQQ windows. The calculator says the same: 12% against 6.45% is 5.5 points and needs 19 years.
- **Leverage is a different animal.** SPY at 2x has a median real TWR advantage of only 1.1 points over 20 years in the LONG window and SPY at 3x a *negative* median gap of 0.8 points (consistent with volatility drag, which this study does not isolate), with wide tails: the 3x A/B has a p95 of 9.5 and a p5 of 0.21. B is ahead in 67.5% of the LONG windows for 2x and 56.1% for 3x, and A never leads at any month end in only 45.1% and 20.5%.
- **The money-weighted return is higher for A in every leveraged row, and A still loses most of the time.** The median over windows of the IRR difference (A minus B) is +2.5 points for SPY at 2x and +3.0 for 3x: the saver in the better vehicle earns more per dollar and ends behind because there are half as many dollars.
- **Small-cap value is in between.** B is ahead in 81.3% of the 20-year LONG windows and 92.8% of the MODERN ones; its median TWR gap is +3.3 points, and A finished ahead of the doubled contribution in 18.7% of the windows.

## The horizon

H3 asks about 20 years; H4 asks how the answer moves. The same table for the other horizons (LONG window):

**LONG window, 10 years.**

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 1067 | 100.0% | 100.0% | 0.52 | 0.53 | 0.54 | 1.00 | 1.00 | 1.00 | 0.00 | -0.01 |
| SPY2X | 1067 | 86.1% | 74.7% | 0.37 | 0.64 | 1.23 | 0.73 | 1.18 | 2.17 | 1.95 | 3.23 |
| SPY3X | 1067 | 66.4% | 28.1% | 0.24 | 0.67 | 2.97 | 0.48 | 1.29 | 4.74 | 0.79 | 4.18 |
| SCV | 1067 | 98.1% | 92.7% | 0.43 | 0.60 | 0.95 | 0.82 | 1.11 | 1.76 | 3.46 | 2.41 |

**LONG window, 30 years.**

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 827 | 100.0% | 100.0% | 0.51 | 0.52 | 0.52 | 1.00 | 1.00 | 1.00 | 0.00 | -0.00 |
| SPY2X | 827 | 68.8% | 21.9% | 0.39 | 0.75 | 3.14 | 0.73 | 1.41 | 6.02 | 1.14 | 1.91 |
| SPY3X | 827 | 59.1% | 11.6% | 0.19 | 0.73 | 16.88 | 0.37 | 1.35 | 33.33 | -0.78 | 1.76 |
| SCV | 827 | 46.9% | 5.4% | 0.58 | 1.03 | 1.89 | 1.10 | 1.94 | 3.57 | 3.64 | 3.51 |

**LONG window, 40 years.**

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 707 | 100.0% | 100.0% | 0.51 | 0.51 | 0.52 | 1.00 | 1.00 | 1.00 | 0.00 | -0.00 |
| SPY2X | 707 | 63.8% | 19.4% | 0.42 | 0.85 | 2.80 | 0.84 | 1.61 | 5.57 | 1.48 | 1.80 |
| SPY3X | 707 | 61.1% | 1.1% | 0.14 | 0.71 | 11.51 | 0.29 | 1.32 | 22.67 | 0.24 | 1.18 |
| SCV | 707 | 14.9% | 0.0% | 0.67 | 1.62 | 2.41 | 1.27 | 3.09 | 4.62 | 4.28 | 4.15 |

MODERN window, 10 and 30 years:

**MODERN window, 10 years.**

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 371 | 100.0% | 100.0% | 0.52 | 0.53 | 0.54 | 1.00 | 1.00 | 1.00 | 0.00 | -0.03 |
| SPY2X | 371 | 94.6% | 81.9% | 0.36 | 0.71 | 1.01 | 0.72 | 1.33 | 1.84 | 2.22 | 5.08 |
| SPY3X | 371 | 63.1% | 28.0% | 0.23 | 0.85 | 1.73 | 0.44 | 1.58 | 3.12 | 0.79 | 8.31 |
| SCV | 371 | 99.2% | 88.9% | 0.39 | 0.54 | 0.95 | 0.74 | 1.02 | 1.77 | 0.11 | 0.15 |
| QQQ | 371 | 94.9% | 64.7% | 0.48 | 0.66 | 1.00 | 0.92 | 1.24 | 1.86 | 3.83 | 3.93 |
| NTSX_GDE | 371 | 100.0% | 100.0% | 0.45 | 0.57 | 0.78 | 0.84 | 1.07 | 1.45 | 1.24 | 1.34 |

**MODERN window, 30 years.**

| vehicle | windows | B ahead | A never ahead | A/B p5 | A/B median | A/B p95 | M p5 | M median | M p95 | TWR gap (pp) | IRR gap (pp) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPY | 131 | 100.0% | 100.0% | 0.51 | 0.52 | 0.52 | 1.00 | 1.00 | 1.00 | 0.00 | 0.01 |
| SPY2X | 131 | 83.2% | 0.0% | 0.62 | 0.82 | 1.06 | 1.20 | 1.57 | 2.07 | 2.04 | 2.39 |
| SPY3X | 131 | 66.4% | 0.0% | 0.44 | 0.83 | 1.50 | 0.87 | 1.62 | 3.02 | 0.90 | 2.44 |
| SCV | 131 | 100.0% | 0.0% | 0.49 | 0.62 | 0.85 | 0.92 | 1.18 | 1.63 | 1.58 | 0.98 |
| QQQ | 131 | 42.0% | 0.0% | 0.90 | 1.01 | 1.20 | 1.72 | 1.91 | 2.23 | 3.50 | 3.41 |
| NTSX_GDE | 131 | 100.0% | 100.0% | 0.72 | 0.76 | 0.86 | 1.38 | 1.48 | 1.66 | 1.63 | 2.05 |

![Share of windows with A ahead](assets/fig04-share-ahead.png)

![Median multiplier](assets/fig05-multiplier.png)

- **SPY at 2x: the contribution multiple that matches it rises with the horizon** (median M 1.18, 1.35, 1.41, 1.61 at 10, 20, 30 and 40 years), the pattern H4 expected. **SPY at 3x does not follow it** (1.29, 1.47, 1.35, 1.32), so H4 fails on the 3x row: its median peaks at 20 years and falls at 30 and 40; the study does not isolate the cause.
- **Small-cap value in the LONG window is the clearest case of return mattering more with time.** Its median M is 1.11, 1.54, 1.94 and 3.09 at 10 to 40 years (that is, a SPY saver would need three times the contribution at 40 years), and B is ahead in 98.1%, 81.3%, 46.9% and 14.9% of the windows. In the MODERN window it does not repeat (median M 1.02, 1.31 and 1.18, B ahead in 99.2%, 92.8% and 100%), so the LONG pattern is not only the horizon. By start era (table below) the 20-year result is weakest for the 1950-1985 starts (B ahead in 65.0%, and 22.5% at 30 years) and the pre-1950 starts hold B ahead in 100%, 97.0%, 60.6% and 0.0% at 10, 20, 30 and 40 years; the eras rest on few independent paths. It is not part of H4's registered rows.
- **QQQ at 30 years (MODERN, 131 windows, about 1.4 independent periods) is the one place in the MODERN window where doubling the contribution stops winning** (small-cap value does it in the LONG window at 30 and 40 years): B is ahead in 42.0% and the median M is 1.91, close to 2.
- **At 10 years, doubling the contribution wins in every row, by a wide margin except for SPY at 3x** (86.1% for SPY at 2x, 66.4% for 3x, 98.1% for small-cap value, 94.9% for QQQ and 100% for NTSX+GDE; 63.1% for 3x in MODERN).

## The head start

C (0 plus 1,000 a month) against D (50,000 plus 500 a month), both in SPY:

| window | years | C ahead | C never ahead | C/D median | C/D p5 | C/D p95 | first year ahead (median) |
|---|---|---|---|---:|---:|---:|---:|
| LONG | 10 | 35.4% | 64.6% | 0.92 | 0.75 | 1.20 | 8.1 |
| LONG | 20 | 81.3% | 18.7% | 1.16 | 0.90 | 1.43 | 10.5 |
| LONG | 30 | 92.7% | 7.3% | 1.19 | 0.98 | 1.49 | 12.8 |
| LONG | 40 | 96.7% | 3.3% | 1.26 | 1.02 | 1.52 | 11.9 |
| MODERN | 10 | 32.3% | 67.7% | 0.88 | 0.78 | 1.18 | 8.2 |
| MODERN | 20 | 98.8% | 1.2% | 1.15 | 1.02 | 1.42 | 12.3 |
| MODERN | 30 | 100.0% | 0.0% | 1.16 | 1.10 | 1.24 | 16.4 |

![Head start](assets/fig06-head-start.png)

The post's year 12 is at the calculator's constant 6.45%; on real SPY paths C passes D after 10.5 years at the median at the 20-year horizon (8.1 years at the 10-year horizon), the median taken over the windows in which C is above D at some month end. At 20 years C is ahead in 81.3% of the LONG windows (H5 passes at 75%) and in 98.8% of the MODERN ones; at 10 years it is ahead in only about a third.

## The era the plan starts in

Share of windows in which B is ahead, by the decade the window starts (before 1950, 1950-1985, since 1986):

| window | years | vehicle | before_1950 | 1950_to_1985 | since_1986 |
|---|---:|---|---|---|---|
| LONG | 10 | SPY2X | 61.7% (n 264) | 93.8% (n 432) | 94.6% (n 371) |
| LONG | 10 | SPY3X | 45.5% (n 264) | 82.2% (n 432) | 63.1% (n 371) |
| LONG | 10 | SCV | 100.0% (n 264) | 96.1% (n 432) | 99.2% (n 371) |
| LONG | 20 | SPY2X | 13.3% (n 264) | 91.2% (n 432) | 83.7% (n 251) |
| LONG | 20 | SPY3X | 9.5% (n 264) | 78.9% (n 432) | 65.7% (n 251) |
| LONG | 20 | SCV | 97.0% (n 264) | 65.0% (n 432) | 92.8% (n 251) |
| LONG | 30 | SPY2X | 15.5% (n 264) | 97.0% (n 432) | 83.2% (n 131) |
| LONG | 30 | SPY3X | 1.5% (n 264) | 92.1% (n 432) | 66.4% (n 131) |
| LONG | 30 | SCV | 60.6% (n 264) | 22.5% (n 432) | 100.0% (n 131) |
| LONG | 40 | SPY2X | 23.1% (n 264) | 90.3% (n 432) | 0.0% (n 11) |
| LONG | 40 | SPY3X | 10.6% (n 264) | 93.5% (n 432) | 0.0% (n 11) |
| LONG | 40 | SCV | 0.0% (n 264) | 21.8% (n 432) | 100.0% (n 11) |
| MODERN | 10 | SPY2X | n/a | n/a | 94.6% (n 371) |
| MODERN | 10 | SPY3X | n/a | n/a | 63.1% (n 371) |
| MODERN | 10 | SCV | n/a | n/a | 99.2% (n 371) |
| MODERN | 10 | QQQ | n/a | n/a | 94.9% (n 371) |
| MODERN | 10 | NTSX_GDE | n/a | n/a | 100.0% (n 371) |
| MODERN | 20 | SPY2X | n/a | n/a | 83.7% (n 251) |
| MODERN | 20 | SPY3X | n/a | n/a | 65.7% (n 251) |
| MODERN | 20 | SCV | n/a | n/a | 92.8% (n 251) |
| MODERN | 20 | QQQ | n/a | n/a | 100.0% (n 251) |
| MODERN | 20 | NTSX_GDE | n/a | n/a | 100.0% (n 251) |
| MODERN | 30 | SPY2X | n/a | n/a | 83.2% (n 131) |
| MODERN | 30 | SPY3X | n/a | n/a | 66.4% (n 131) |
| MODERN | 30 | SCV | n/a | n/a | 100.0% (n 131) |
| MODERN | 30 | QQQ | n/a | n/a | 42.0% (n 131) |
| MODERN | 30 | NTSX_GDE | n/a | n/a | 100.0% (n 131) |

The 20-year result for leverage depends on the era, and the early one rests on very few independent paths (the windows that start before 1950 are about two non-overlapping 20-year periods, one of which holds the 1929 crash): SPY at 2x loses to doubling the contribution in only 13.3% of the windows that start before 1950 (windows that start between 1928 and 1949 and end between 1948 and 1969) and in 91.2% of those that start in 1950-1985. SPY at 3x: 9.5% and 78.9%. The "since 1986" column for 40 years holds 11 windows and is not a result.

## Relative to SPY

Each vehicle against buy-and-hold SPY (equity ratio, `oq_tools.core.relative`, warmup 252 sessions):

| vehicle | window | end vs SPY | excess CAGR | days above | 10y P(ahead) | 10y median ratio | 20y P(ahead) | 20y median ratio |
|---|---|---:|---|---|---|---:|---|---:|
| SPY2X | LONG | 2.67 | 1.0% | 65.0% | 63.5% | 1.21 | 58.6% | 1.24 |
| SPY2X | MODERN | 2.52 | 2.3% | 83.0% | 65.8% | 1.15 | 47.5% | 0.98 |
| SPY3X | LONG | 0.31 | -1.2% | 2.0% | 52.4% | 1.09 | 46.7% | 0.87 |
| SPY3X | MODERN | 1.73 | 1.3% | 37.9% | 49.0% | 0.95 | 30.1% | 0.48 |
| SCV | LONG | 9.03 | 2.2% | 84.8% | 76.7% | 1.39 | 95.6% | 1.83 |
| SCV | MODERN | 1.29 | 0.6% | 67.8% | 53.9% | 1.03 | 83.7% | 1.73 |
| QQQ | MODERN | 2.92 | 2.7% | 85.6% | 89.4% | 1.43 | 96.2% | 1.72 |
| NTSX_GDE | MODERN | 1.67 | 1.3% | 63.9% | 66.4% | 1.12 | 98.6% | 1.63 |

![Relative equity](assets/fig07-relative.png)

SPY at 3x finishes the LONG window at 0.31 of SPY, with its relative equity above 1 on 2.0% of the days: its relative low is on 1942-04-28.

## Robustness

**Costs and D+1** (share of 20-year windows in which B is ahead; D+1 starts every window one session later; 2x and 3x add the vehicle's expense ratio a year again, and the deposit cost, which cancels in these shares):

| window | vehicle | base | d_plus_1 | cost_2x | cost_3x |
|---|---|---|---|---|---|
| LONG | SPY2X | 67.5% | 67.5% | 73.2% | 78.4% |
| LONG | SPY3X | 56.1% | 56.3% | 58.9% | 61.8% |
| LONG | SCV | 81.3% | 81.2% | 83.6% | 87.1% |
| MODERN | SPY2X | 83.7% | 83.7% | 93.2% | 99.6% |
| MODERN | SPY3X | 65.7% | 66.5% | 72.1% | 77.3% |
| MODERN | SCV | 92.8% | 92.8% | 94.8% | 99.2% |
| MODERN | QQQ | 100.0% | 100.0% | 100.0% | 100.0% |
| MODERN | NTSX_GDE | 100.0% | 100.0% | 100.0% | 100.0% |

D+1 moves the share by 0.8 points at most. The extra costs push the share up in every row that carries an expense ratio beyond SPY's (QQQ and NTSX+GDE stay at 100%): SPY at 2x goes from 67.5% to 73.2% and 78.4% in LONG, and from 83.7% to 93.2% and 99.6% in MODERN; SPY at 3x from 56.1% to 58.9% and 61.8% in LONG. H3 would still fail on the two leveraged rows at 2x costs in LONG.

**Gates.** The five required gates of `oq_tools.validation.gates` run on each vehicle's own daily curve over its window (the sixth and seventh, the last 12 and 3 months, are monitoring only). PBO is computed on the daily returns of the six vehicles in 1986-2026 (0.222), and the DSR uses the family's n of 10 (ledger rows 61).

| vehicle | window | pbo | dsr | walk_forward | bootstrap | cost_stress | all five |
|---|---|---|---|---|---|---|---|
| SPY | 1928-01-03 to 2026-11-27 | yes | yes | yes | yes | yes | yes |
| SPY2X | 1928-01-03 to 2026-11-27 | yes | yes | yes | yes | yes | yes |
| SPY3X | 1928-01-03 to 2026-11-27 | yes | yes | yes | yes | yes | yes |
| SCV | 1928-01-03 to 2026-11-27 | yes | yes | yes | yes | yes | yes |
| QQQ | 1986-01-02 to 2026-11-27 | yes | yes | yes | yes | yes | yes |
| NTSX_GDE | 1986-01-02 to 2026-11-27 | yes | yes | yes | yes | yes | yes |

All six pass all five gates. That is a robustness reading of each curve, not a ranking or a recommendation: the study did not search for a vehicle, it asked what a better vehicle is worth in contributions. The cost-stress Sharpe is the gate's own (daily returns, not in excess of cash): 0.78 at the base for NTSX+GDE and 0.755 at 3x costs; 0.475 for SPY at 2x and 0.427 at 3x costs; 0.436 for SPY at 3x and 0.403. The last 12 months were positive for every vehicle (monitoring gate) and the last 3 months negative for all six. At the program's n (138,470,954 trials in the ledger at the time) the DSR p-values are 0.15 (SCV), 0.37 (SPY), 0.78 (NTSX+GDE), 0.85 (SPY at 2x), 0.92 (SPY at 3x) and 0.95 (QQQ), so none passes there; the registered reading is the family's n of 10. The cost-stress gate passes SPY trivially because its expense ratio is zero.

## What changed vs the original post

| | The post | Rebuilt here | Why it differs |
|---|---|---|---|
| Returns | A constant real rate (6.45%, 8.45%, 12%) | Real daily return sequences, monthly rolling windows, 1928-2026 and 1986-2026 | The post's question is about sequences; a constant rate has no bad decade |
| Contributions | 12 contributions at the start of each year, annual compounding | One contribution every 21 sessions at the close, 5 bps per deposit, constant in start-of-plan dollars | Closer to how people save; the calculator is reproduced separately with the post's convention |
| Calculator | A sheet that rounds to the cent every year | The same recurrence, and the closed form | Cells match exactly; the closed form differs by up to $0.08 |
| 6.45% "US stock market" | A link to the reference site; the period is not shown | Assumed 1972-01-03 to 2024-03-28 (the image post-03's window): VTISIM gives 10.91% nominal against 10.66%, a month-end drawdown of -50.82% against -50.89% and 6.69% real against 6.45% | The window is an assumption; all three are within the tolerance (0.3 and 3 points) but the real CAGR is 0.24 points higher |
| QQQ, VOO, SCHG (2011 and 2013 windows) | CAGR and drawdown from the reference site | Rebuilt on month-end levels: 9 of these 10 cells are within tolerance (12 of 13 with the VTISIM rows); QQQ from 2013 gives 19.34% against 19.66% (-0.32 points, outside the 0.3 point tolerance by 0.02) | The cause is not isolated (the month-end base, the series definition and the data source are candidates); reported as a miss, not adjusted |
| FAANG (31.73%) and the asset-class series (10.72%, 11.97%) | Reference site | Not reproducible | The five shares exist in the store from 2016-01-04 and the asset-class series are not in it |
| What the extra return is | "2% more" | Measured: QQQ +2.8, NTSX+GDE +2.6, small-cap value +3.3, SPY at 2x +1.1, SPY at 3x -0.8 points a year (median real TWR gap, 20 years) | History gives a spread, and for leverage it is not 2 points |
| Money paid in | A commenter (ramitdamnit) noted that the 0 plus 1,000 saver pays in about $70,000 more out of pocket over 20 years than the 50,000 plus 500 saver, and said he would test more scenarios; the author offered the spreadsheet | The same question on real return sequences, six vehicles, four horizons; H5 keeps the post's unequal money paid in (240,000 against 170,000 over 20 years, 41% more). The commenter's own scenario (C drops to 500 a month once the money paid in is equal) was **not run** | C has paid in as much as D only after 8.3 years (50,000 / 500 a month is 100 months), and from then on D's money has been invested longer, so at a constant positive return D leads at equal money paid in. At a constant return C's lead at 20 years therefore comes from the extra money paid in; on real return paths the equal-money scenario was not run, so how much of H5's 81.3% survives it is unknown. This study is not the requested test of more scenarios |
| Wording | "profitability" | Real return (time-weighted) and the saver's IRR | The comment by littlebobbytables9 is right that "profitability" is a factor in its own right; the post conceded it |
| The conclusion | The post's arithmetic: saving rate against return (the commenter littlebobbytables9 put it as "saving rate matters a lot more than returns") | Holds for QQQ, NTSX+GDE and small-cap value over 10 to 20 years, and for 2x leverage in most eras but not before 1950 (B ahead in 13.3%, 15.5% and 23.1% of the 20-, 30- and 40-year windows that start then, and 61.7% at 10 years); for 3x B leads in 56% to 61% of the 20- to 40-year LONG windows, and the split by era runs from 9.5% to 78.9% at 20 years | The post's numbers are a constant-return case |

The post's first half (QQQ against SCHG, FAANG, growth against value, recency bias) enters only as parity and context; it has no hypothesis.

**Legacy simulation.** The legacy has no code, only the JSON of one run: a Brazilian investor putting 50,000 BRL plus 7,500 BRL every 21 sessions into five lines at a fixed rate of 5.0 BRL per USD, with the broker's FX cost, over 484 deposits from 1986-01-03 to 2026-04-17. Only SPY and V1 (NTSX 67 / GDE 33) have a definition; V0 (a pure 90/60/30 with free leverage, and with a 4% margin drag), V2 (2x LETFs: SSO, UBT, UGL, BIL) and V3 (3x LETFs: UPRO, TMF, GLD, BIL) have no weights in any legacy file and are quoted, not rebuilt (their multipliers are 152.2, 37.9, 65.8 and 77.4 against SPY's 16.1).

| line | version | final USD | multiplier BRL | IRR (the JSON's rows: `irr_approx`) |
|---|---|---:|---:|---:|
| BENCH_SPYSIM_buyhold | legacy JSON | 11,841,171 | 16.12 | 9.01% |
| BENCH_SPYSIM_buyhold | rebuilt, fixed 5.0 | 11,874,997 | 16.17 | 10.96% |
| BENCH_SPYSIM_buyhold | rebuilt, PTAX | 51,293,078 | 69.41 | 15.96% |
| BENCH_SPYSIM_buyhold | since 1994-07, fixed 5.0 | 4,552,337 | 7.83 | 10.71% |
| BENCH_SPYSIM_buyhold | since 1994-07, PTAX | 14,714,952 | 25.15 | 16.04% |
| V1_NTSX_GDE_67_33 | legacy JSON | 36,892,156 | 50.23 | 12.13% |
| V1_NTSX_GDE_67_33 | rebuilt, fixed 5.0 | 21,210,016 | 28.88 | 12.97% |
| V1_NTSX_GDE_67_33 | rebuilt, PTAX | 93,011,064 | 125.86 | 17.98% |
| V1_NTSX_GDE_67_33 | since 1994-07, fixed 5.0 | 7,927,123 | 13.63 | 13.27% |
| V1_NTSX_GDE_67_33 | since 1994-07, PTAX | 26,645,220 | 45.54 | 18.70% |

![Legacy](assets/fig08-legacy.png)

- **SPY reproduces on the multiplier and the final value** (16.17 against 16.12, +0.3% on the final USD) **and its IRR miss is the legacy's metric, not the rebuild.** The JSON's `irr_approx` is 9.01%; the IRR of the flows the JSON itself implies (484 deposits and a final of 59.2 million BRL, 11,841,171 USD at 5.0) is 10.95%, against 10.96% for the rebuilt flows. In all six legacy lines `irr_approx` is 0.816 to 0.823 of that exact IRR (V1 12.13% against 14.86%; V0 15.25% against 18.63%), so the JSON's IRR column understates by about 18% and its convention is not documented. The registered bar compares against `irr_approx` and is reported as failed, as registered.
- **V1 does not reproduce, and the gap is in its curve, not in the savings engine.** The final USD is 42.5% below the JSON's (21.2 million against 36.9 million). The legacy's time-weighted CAGR for the same period and 10,150 bars is 11.49% for SPY and 15.42% for V1 (its `ITER035` variants file); the rebuild gives 11.47% and 13.19%: SPY's curve and the engine agree, V1's curve compounds 2.2 points a year less. Diagnostic, not registered and without a bar: the legacy's ITER035 file records how it built the two funds before 2018 and 2022 (`synth_construction`: NTSX = 0.90 SPYSIM + 0.60 IEFSIM and GDE = 0.90 SPYSIM + 0.90 GLDSIM, each less 0.20% a year, with no financing cost on the borrowed leg, the free leverage of the legacy's own V0). Rebuilding V1 that way (67/33, yearly rebalance) gives 37.0 million USD (+0.2% on the JSON, inside the 10% bar), multiplier 50.33 against 50.23, time-weighted CAGR 15.40% against 15.42%. That closes the gap and is the cause: the legacy's V1 was built without the financing cost that the registered rebuild charges (the funds and financing of study static-leverage/000), and the registered V1 stays 42.5% below. The legacy's V1 series itself is not in the files, so the match is of the result and of the recorded recipe, not of the series.
- **The PTAX variants** convert the same BRL deposits at the PTAX of the day and report the final in BRL at the last PTAX. `load_ptax` holds the rate flat before the Real (1994-07-01), which makes the 1986-1994 deposits buy unrealistically many dollars, so the full-window PTAX rows are not meaningful; the since-1994 rows are (added after the first run, no bar): SPY multiplies the BRL by 25.2 with the PTAX against 7.8 at a fixed 5.0, and V1 by 45.5 against 13.6, which is the nominal depreciation of the Real against the dollar.

## Conclusion / what I'd run

- The post's central claim is **right as arithmetic and about right as history over 20 years for QQQ, NTSX+GDE and small-cap value**: for these, a saver who doubles the contribution beats the saver in the better vehicle in about 80 to 100% of 20-year windows (small-cap value in the LONG window falls to 47% at 30 years and 15% at 40), and the return needed to offset half the contribution ("practically twice") is 1.8 times the base return at 20 years.
- **It is not true of leverage as a rule.** SPY at 2x and 3x were worth a contribution 1.35 and 1.47 times larger at the median over 20 years, not twice, and the leveraged saver was ahead in a third (2x) to 44% (3x) of the 20-year windows. Moving to 2x was a bet worth about a third more contribution, with a wide range (the 5th to 95th percentile of M at 20 years is 0.68 to 4.24 for 2x).
- **For leverage the era in which the plan starts matters more than the horizon.** The 2x result flips for plans that began before 1950 (13.3% against 91.2% of 20-year windows), and the 3x median multiplier is not monotonic with the horizon. For small-cap value the horizon matters a lot (B ahead in 98.1% of 10-year windows and 14.9% of 40-year ones), but the horizons also cover different start dates (the 40-year windows start between 1928 and 1986, the 10-year ones up to 2016), so horizon and era are confounded.
- What I'd run, as a savings rule and not as a fund pick: raise the contribution first; treat a leveraged or factor vehicle as worth, over 20 years, a contribution about 1.2 to 1.5 times larger, not double (the median multiplier at 20 years is 1.18 to 1.54 across the five vehicles other than SPY and both windows; it is larger for small-cap value at 30 and 40 years and for QQQ at 30); and take a head start seriously only over 10 years or less (and the 0 plus 1,000 saver also pays in 41% more over 20 years, which is part of that lead). Over 30 to 40 years the multiple can be larger: the median M is 1.57 to 1.62 for SPY at 2x and 3x in MODERN at 30 years and 1.61 for SPY at 2x at 40 years, and 1.91 for QQQ at 30 years, 1.94 and 3.09 for small-cap value at 30 and 40 years.

## Caveats

- **Overlapping windows.** The monthly windows overlap; there are about 4.9 independent 20-year periods in LONG and 2.0 in MODERN. The shares are descriptive, not tests; QQQ and NTSX+GDE rest on two periods, and the windows that start before 1950 are about two non-overlapping 20-year periods (one holds the 1929 crash), so the era split of 20-year results is thin.
- **Simulated history.** SPY at 2x and 3x before 2006 and 2009 are SSOSIM and UPROSIM (EFFRX as financing, with an old splice before the Fed Funds series), small-cap value before 1993 is VBRSIM less 0.25% a year, QQQ before 1999 is QQQSIM, and the registered expense ratios (0.89, 0.91, 0.25, 0.20, 0.20) are not re-checked against the funds' current documents.
- **One series per vehicle.** The time-weighted curve stands for the fund; fund-level flows, bid-ask and tracking are not modelled. Contributions pay 5 bps; no tax (the post is an American investor's arithmetic) and no FX.
- **The deflator** is the store's daily `INFLATION` series.
- **Horizon against era.** Each horizon has its own set of start dates (the longer the horizon, the earlier the last start), so a change across horizons mixes the horizon with the era; the era table separates the two only in part (small-cap value is in it too, and its era columns have few independent paths).
- **Gates.** The cost-stress gate uses the Sharpe of daily returns, not in excess of cash. The six vehicles are not searched for a best, and the gates are a reading of each curve.
- **Settled before the pre-registration commit (nothing in `meta.yaml` changed after it).** The H1 tolerance was set at $0.01 against the sheet's recurrence and $0.10 against the closed form after checking the transcription of the post's cells (no market data), when it showed that the sheet rounds every year.
- **Direction of the multiplier M.** `meta.yaml` (frozen) writes `savers.multiplier` with the formula `B_SPY / B_X`, while its own description and the text of H4 define M as the contribution a SPY saver needs to tie, which is `B_X / B_SPY`. The code was written with `B_X / B_SPY` before the rules commit, and the results and H4's verdict are read by that registered definition. Under the formula as written (the reciprocal, `median_m_formula_reading` in `results/summary.json`) the medians are 0.85, 0.74, 0.71, 0.62 for SPY at 2x (falling with the horizon) and 0.77, 0.68, 0.74, 0.76 for SPY at 3x (not monotonic), so H4 fails under either reading. `meta.yaml` was not changed.
- **Additions and corrections found while running, before the rules commit or after the run, without bars:** the PTAX variant since 1994-07-01 (after the first run); the carried splice session (the first attempt stopped on the missing level before producing a number); and the multiplier, first coded as `B_SPY / B_X`, whose first tables showed M below 1 for the leveraged vehicles against the registered description, so it was inverted to `B_X / B_SPY` before the rules commit. Fig. 8 still draws the full-window PTAX bars (69.4 and 125.9), which the text above calls not meaningful; the since-1994 rows (25.2 and 45.5) are in the table. At the third reading (2026-12-14), without bars: the exact IRR of the legacy JSON's flows (`irr_check`), the time-weighted CAGR of the rebuilt SPY and V1 against the legacy's (`twr_cagr`), the V1 diagnostic with no financing cost (`V1_free_financing_probe`) and H4 under the formula written in `meta.yaml` (`median_m_formula_reading`); the run was reproduced byte for byte on 2026-12-14 before these additions.
- **Head start and money paid in.** H5 compares savers who pay in unequal amounts (240,000 against 170,000 over 20 years). It tests the post's claim as stated, not the head start net of the extra money paid in; at a constant positive return D leads at equal money paid in, and the equal-money scenario was not run on real paths (see What changed).
- **Due diligence.** The study recommends no fund. SPY, SSO, UPRO, QQQ, NTSX, GDE, AVUV, DFSVX, VOO and SCHG appear as historical examples, and UBT, UGL, BIL, TMF and GLD only as the legacy's lines that are quoted and not rebuilt; none has due diligence.
- **Not verified.** The V1 gap to the legacy is located in its curve (13.19% against 15.42% a year, -42.5% at the end) and the legacy's recorded construction without financing cost closes it (+0.2%), but the legacy's own series is not in the files; the legacy's `irr_approx` is about 18% below the exact IRR of its own flows (0.816 to 0.823 of it, in all six lines) and its formula is not documented; the QQQ post-05 cell misses by 0.02 points; the window of the 6.45% is assumed.

## Reproduce

```sh
uv run python studies/static-leverage/006-contributions-vs-returns/src/run.py
uv run pytest -q studies/static-leverage/006-contributions-vs-returns/tests
```

The run takes about three minutes (the savings paths dominate). `results/summary.json` holds every number; `results/tables.md` and `results/calculator_cells.csv` hold the tables and the 120 cells.

## References

- Post #181, "Do you really need all this profitability?", r/ETFs, 2024-04-18 (https://www.reddit.com/r/ETFs/comments/1c7f18k/do_you_really_need_all_this_profitability/).
- Studies static-leverage/000 (NTSX+GDE), static-leverage/001 (leveraged VT and the financing cost), static-leverage/005 (satellites) and trend-sleeve/013 (the small-cap value chain).
- The legacy contribution simulation (JSON of one run, no code) and the legacy's ITER035 variants validation JSON (`iter035_variants`, the time-weighted CAGR of its SPY and V1 curves).
- `oq_tools.retirement.lifecycle`, `oq_tools.calculators.tvm`, `oq_tools.core.relative`, `oq_tools.validation.gates`.

<!-- validation: keep-draft. Third reading (2026-12-14, two Opus rounds, commits 4917c39, 52c1309, 485e668 and this one): the run reproduced byte for byte, every number matches results/summary.json, pre-registration clean, the three task points resolved (legacy IRR: irr_approx is ~0.82 of the exact IRR of the JSON's own flows; V1 gap: the legacy's recorded synthetic construction, with no financing cost, closes it at +0.2%; M direction: declared in Caveats, H4 fails under both readings). Round 2 found 4 wording problems and the V1 probe missing GDE's expense ratio; all were fixed after it and have NOT been re-read by a validator (the procedure allows two rounds). What blocks publishing: one quick reread of the lines changed in the last commit (REPORT.md Money paid in row of What changed, the V1 bullet of the Legacy simulation section, the Conclusion's last bullet, the era sentence in the horizon bullets, and the Head start / Not verified Caveats). -->
