---
title: "A 3x Nasdaq-100 fund held for 20 years ends ahead of QQQ about half the time, trend rules win the history but not the simulations, and no QLD or TQQQ rule replaces the base slice"
slug: trend-sleeve/006-nasdaq-sleeve-horizon
date: 2026-12-09
status: draft
language: en
series: trend-sleeve
asset_class: [us-equity, letf, treasuries]
topics: [leveraged-nasdaq, horizon, kelly, monte-carlo, telltale, rotation, qld, tqqq, swap-rule]
related: [foundation/002-relative-equity-vs-benchmark, return-stacking/004-return-stacking-part2, portfolio/000-return-stacking-final-portfolio, trend-sleeve/001-sleeve-verification, trend-sleeve/004-sleeve-signal-upgrades, trend-sleeve/005-aroon-vs-sma200]
---

# A 3x Nasdaq-100 fund held for 20 years ends ahead of QQQ about half the time, trend rules win the history but not the simulations, and no QLD or TQQQ rule replaces the base slice

**TL;DR**

- **Held for 20 years, TQQQ is a coin flip against QQQ with a deep left tail** (Monte Carlo C1, 10,000 paths of the Nasdaq sample, after the 15% tax with the final liquidation): P(ends ahead of QQQ) = 0.47, P(ends below the capital) = 0.25, P(a drawdown worse than -80%) = 0.97, median ratio 0.84 (H1 holds). The odds hardly move with the horizon (0.49 at 10 years, 0.46 at 30; H2 holds), so waiting does not fix it.
- **3x is past the Kelly point.** On the Nasdaq sample from 1986 k* = 2.12 (mu 14.0%, sigma 25.6%); the realised log growth is 13.8% for 1x, 15.7% for 2x and 12.2% for 3x, so 2x is the best leg and 3x grows less than 1x (H5 holds). The median of the Student-t scenario says the same (13.8%, 15.6%, 11.9%).
- **Trend rules win the history and not the simulations.** In the 237 historical windows of 20 years, TAT-NDX200, R08 and AROON_X3 end ahead of QQQ in every one (telltale P = 1.00; TQQQ held: 0.27; H8 holds). In the simulations with the same trend rules, P is 0.50, 0.45 and 0.43 (H4, H6, H12 hold), and with a short block it is 0.37 for TAT-NDX200 (C2a) against 0.63 with a long one (C2b). None of the eight strategies passes the persistence criterion; the 50/50 mix of TQQQ and IEF passes one of five checks (H3 holds).
- **The five QLD/TQQQ rotation rules earn their edge in the 1990s.** On the slice alone after tax, they beat the base by +13.8 to +25.5 points a year in 1986 to 1999 and by -6.5 to +1.1 from 2000 on (H9 holds). The signal at the same close instead of the next one is worth 13.9 points a year to OCTA_K6_TQQQ before tax (H10 holds): the rule is an execution-timing result before it is a signal.
- **No candidate replaces the base slice** (H11 holds). In study portfolio/000's final portfolio none reaches P(CAGR above the base) of 0.95: R08 is the closest at 0.79 (+0.81 points a year, a drawdown 2.8 points deeper), REARM_T20D120 is at 0.67 (+0.47, 4.7 deeper); none passes the four gates the rule requires (each passes 0 or 1 of them). The base slice (SMA200 ±2% on SPYSIM into UPRO or IEF) stays.

## Why

The legacy (`etf/ndx-letf-horizon`, `etf/sleeve-vs-letf-rotation`) asked two questions that the earlier studies of this repository left open: what does a leveraged Nasdaq fund do over a 10, 20 or 30 year horizon against QQQ, and does a rotation between QLD, TQQQ and cash do better than the base slice that study portfolio/000's portfolio holds. A third legacy study (`etf/ndx-letf-loop`, a search over 25 rules) is kept as context only; it is not rebuilt.

This study rebuilds both parts on the market store and on `oq_tools.signals`, counts every configuration it looks at (22 trials in a family of 1,069,058), and adds what the legacy did not have: the final wealth against QQQ read through the telltale of `oq_tools.core.relative` (study foundation/002), and one swap rule for the candidates, the one frozen in study trend-sleeve/004 and used in study trend-sleeve/005. There is no post behind it.

## Data & method

- **Data.** Total-return series of the store (`oq_data.store`), simulated before each fund's inception, to 2026-11-27. The Monte Carlo and the windows use frozen samples (the Nasdaq from 1986-01-03 and the S&P from 1928-01-03, both to 2026-09-30, the legacy's end), so a later sync does not move them. Each real fund runs from its launch on its simulation less its stated expense ratio before it (UPRO 0.91%, QLD 0.95%, TQQQ 0.84%, SSO 0.87%, IEF and ZROZ 0.15%); QQQ and SPY are the index total return, cash is CASHX.

| item | value |
|---|---|
| series end (simulated total returns) | 2026-11-27 |
| parity cut (the legacy's end for the rulers) | 2026-09-30 |
| sessions of SPYSIM | 35,489 |
| first session of the legs | SPY 1885-03-20, QQQ 1986-01-02, CASH 1885-03-20, UPRO 1885-03-20, SSO 1885-03-20, QLD 1986-01-02, TQQQ 1986-01-02, IEF 1962-01-02, ZROZ 1962-01-02, QLD12 1986-01-02, TQQQ12 1986-01-02 |
| share of sessions on since 1986 (SMA200 +-2% / stretched / Aroon(180) +-60 / base) | 74.2% / 14.6% / 83.9% / 78.8% |

- **Execution.** The signal of the close of t is traded at the close of t+1 and the new asset earns from t+2 (the legacy's delay 1); 5 bps a side; tax 15% of the gain realised in each year of 252 sessions (a loss offsets only within the year), paid on the first session of the next year by a pro rata sale, with a final liquidation that taxes the unrealised gain (study trend-sleeve/003's `curve`). The same close (delay 0), one session later (D+1) and 2x and 3x cost are in Robustness.
- **Part A, history.** A path engine in numpy (`src/core.py`) runs every strategy on all paths at once: the account is the one of study return-stacking/004's simulator and agrees with it (identities below). Windows of 3, 5, 10, 15, 20 and 30 years enter every 21 sessions after a 252-session warm-up of the signals, as a lump sum and with a monthly contribution. The telltale of `oq_tools.core.relative` reads the final ratio to QQQSIM (SPYSIM on the S&P) of every holding period of 10, 20 and 30 years on the continuous curves before tax.
- **Part B, Monte Carlo.** 10,000 paths of 30 years (seed 20261121, chunks of 1,000 by `SeedSequence.spawn`, so the number of processes does not change the numbers): C1 stationary bootstrap of the Nasdaq sample with a 63-session mean block (`oq_tools.validation.bootstrap`), C2a and C2b blocks of 21 and 252, C3 the S&P sample, C4a the 1x index mean moved to the S&P's (C4b a further -2 points), C5a Student-t with 4 degrees of freedom, C5b a 3-state Gaussian HMM (this study's own Baum-Welch in numpy: hmmlearn is not installed and no dependency was added), C6 the HMM with the crash entry doubled, C7 a further 1 point a year of cost per unit of leverage, E1 (exploratory) a block of 756. The 2x and 3x funds of the parametric scenarios are derived as k r - (k - 1) cash less the cost implied by the simulated legs.
- **Strategies.** Eight counted: X2_BH and X3_BH (the 2x and 3x fund held), SMA_X2, TAT-NDX200 (QQQ SMA200 ±2%: the 3x fund while on, IEF while off), R08 (TAT-NDX200 that drops to the 1x fund while the index is stretched: the distance of the price from its SMA200 in units of realised volatility goes above 1.0, and back to the 3x fund at 0.5 or below), MIX-50 (half the 3x fund, half IEF, rebalanced yearly), AROON_X2 and AROON_X3 (Aroon(180) ±60 on the 1x total return). TAT-SMA200 (the S&P fund) is the control. Every signal comes from `oq_tools.signals`; the studies return-stacking/004 to trend-sleeve/005 are loaded from their files, never copied.
- **Part C, Kelly.** g(k) = cash + k mu - k² sigma²/2 - cost(k), k* = mu / sigma²: mu is the mean excess return of the 1x index over cash and sigma its volatility; the cost of k is the mean daily gap of the leg to k r - (k - 1) cash.
- **Part R, the rotation rules.** QUAD_K2, REARM_T35D60, REARM_T20D120, OCTA_K6_QLD and OCTA_K6_TQQQ run on the slice alone (100% in the rule) and inside study portfolio/000's final portfolio (30% RSST, 15% JPFP, 35% GDE, 20% slice) against the base slice (SMA200 ±2% on SPYSIM into UPRO or IEF), together with the three horizon candidates TAT-NDX200, R08 and AROON_X3. LRS_UPRO, the post-style baseline, is reported and not a candidate. The swap rule is study trend-sleeve/004's, frozen: P(CAGR above the base's) of at least 0.95 by a paired stationary bootstrap, the gates pbo, walk_forward, bootstrap and cost_stress passed on the difference curve, and a maximum drawdown no more than 2 points deeper.
- **Counting.** 8 strategies × 2 flows (lump sum and monthly) + 6 rotation rules = 22 trials; the family `leveraged-sleeve-signal` stands at 1,069,058 with the legacy loop's 275, and the power of the gates, registered in `meta.yaml` for a Sharpe of 0.5 over 26.9 years and 1,069,058 trials, is 0.0. The deflated Sharpe is reported at the family's n, at n = 22 and at n = 16. In Parts A and B the QQQ held sits on the same account as the strategies (5 bps of entry and the 15% on the final liquidation, as in the legacy); the telltale's benchmark is QQQSIM before tax.

| block | configs |
|---|---:|
| 8 horizon strategies, lump sum and monthly flow | 16 |
| 6 rotation rules (the base slice is the control) | 6 |
| counted here | 22 |
| registered in meta.yaml and TRIALS.csv | 22 |
| family n used by the deflated Sharpe | 1,069,058 |

## The Kelly arithmetic

| sample | mu (excess) | sigma | k* | g(1x) / g(2x) / g(3x), formula | g(1x) / g(2x) / g(3x), realised | cost of 2x / 3x | sigma at which 3x meets 1x |
|---|---|---|---|---|---|---|---|
| Nasdaq-100, 1986 to 2026-09 | 14.0% | 25.6% | 2.12 | 13.79% / 15.71% / 12.27% | 13.79% / 15.70% / 12.21% | 2.18% / 3.14% | 24.9% |
| S&P 500, 1928 to 2026-09 | 8.2% | 18.6% | 2.37 | 9.78% / 10.17% / 8.28% | 9.77% / 10.17% / 8.05% | 2.61% / 4.04% | 17.6% |

On the Nasdaq sample the optimum leverage is 2.1: the 2x fund has the highest log growth, and the 3x fund grows less than the 1x. The 3x fund would meet the 1x only at a volatility of 24.9%, against the sample's 25.6%. The S&P sample puts k* at 2.4 and the 3x fund below the 1x too. The same ordering holds in the Student-t scenario:

| leg | median log growth a year in C5a (Student-t paths), 20 years |
|---|---|
| 1x | 13.77% |
| 2x | 15.58% |
| 3x | 11.89% |

The formula and the realised growth agree to 0.06 points on the Nasdaq (13.79% / 15.71% / 12.27% against 13.79% / 15.70% / 12.21%), so the formula describes the growth of the legs well; the cost of the funds (2.2% and 3.1% a year implied by the simulated legs) is part of it.

## History: the windows and the telltale

Share of the historical windows that end above the 1x index, lump sum, after tax with the final liquidation:

**Nasdaq sample (1986 to 2026-09)**, share of windows that end above the 1x index, lump sum

| horizon | windows | independent | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---:|---:|---|---|---|---|---|---|---|---|---|
| 3y | 441 | 13.6 | 67% | 61% | 61% | 63% | 69% | 71% | 76% | 70% | 62% |
| 5y | 417 | 8.1 | 66% | 61% | 62% | 68% | 74% | 79% | 82% | 76% | 66% |
| 10y | 357 | 4.1 | 63% | 57% | 72% | 83% | 90% | 95% | 94% | 85% | 78% |
| 15y | 297 | 2.7 | 40% | 38% | 88% | 94% | 96% | 100% | 100% | 100% | 97% |
| 20y | 237 | 2.0 | 28% | 27% | 100% | 100% | 100% | 100% | 100% | 100% | 96% |
| 30y | 117 | 1.4 | 91% | 0% | 100% | 100% | 100% | 100% | 100% | 100% | 95% |

**S&P sample (1928 to 2026-09)**, share of windows that end above the 1x index, lump sum

| horizon | windows | independent | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---:|---:|---|---|---|---|---|---|---|---|---|
| 3y | 1134 | 32.8 | 61% | 58% | 65% | 67% | 66% | 58% | 61% | 56% | 67% |
| 5y | 1110 | 19.7 | 59% | 54% | 73% | 73% | 71% | 58% | 61% | 57% | 73% |
| 10y | 1050 | 9.8 | 58% | 50% | 82% | 80% | 70% | 63% | 70% | 62% | 80% |
| 15y | 990 | 6.6 | 60% | 50% | 88% | 84% | 75% | 66% | 72% | 67% | 84% |
| 20y | 930 | 4.9 | 53% | 43% | 93% | 86% | 81% | 67% | 72% | 72% | 86% |
| 30y | 810 | 3.3 | 57% | 43% | 98% | 92% | 90% | 57% | 76% | 68% | 92% |

On the Nasdaq every trend rule ends ahead of QQQ in every window of 20 and 30 years, and the 3x fund held ends ahead in none of the 117 windows of 30 years (these overlap: 2.0 independent windows at 20 years and 1.4 at 30). The 2x fund is ahead in 91% of the 30-year windows (the 3x fund in none). With a monthly contribution the picture is the same:

| sample | horizon | windows | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---|---:|---|---|---|---|---|---|---|---|---|
| NDX | 3y | 441 | 70% | 64% | 61% | 65% | 69% | 71% | 76% | 72% | 62% |
| NDX | 5y | 417 | 69% | 64% | 63% | 68% | 73% | 80% | 85% | 79% | 68% |
| NDX | 10y | 357 | 64% | 61% | 73% | 83% | 94% | 96% | 96% | 87% | 81% |
| NDX | 15y | 297 | 49% | 50% | 86% | 98% | 98% | 100% | 100% | 100% | 97% |
| NDX | 20y | 237 | 49% | 49% | 100% | 100% | 100% | 100% | 100% | 100% | 99% |
| NDX | 30y | 117 | 91% | 58% | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| SPX | 3y | 1134 | 61% | 59% | 65% | 68% | 66% | 58% | 61% | 57% | 68% |
| SPX | 5y | 1110 | 60% | 56% | 72% | 74% | 73% | 59% | 60% | 58% | 74% |
| SPX | 10y | 1050 | 61% | 56% | 84% | 82% | 73% | 65% | 72% | 63% | 82% |
| SPX | 15y | 990 | 63% | 55% | 89% | 84% | 77% | 67% | 73% | 72% | 84% |
| SPX | 20y | 930 | 62% | 52% | 91% | 88% | 84% | 70% | 75% | 75% | 88% |
| SPX | 30y | 810 | 62% | 50% | 97% | 88% | 88% | 60% | 75% | 73% | 88% |

The 20-year windows in detail:

| sample | strategy | median ratio to the 1x index | 5th percentile | worst | share below the capital | median max drawdown | worst entry |
|---|---|---|---|---|---|---|---|
| NDX | X2_BH | 0.59 | 0.36 | 0.25 | 2.1% | -99% | 2000-03-20 |
| NDX | X3_BH | 0.10 | 0.03 | 0.02 | 60.8% | -100% | 2000-03-20 |
| NDX | SMA_X2 | 3.09 | 1.23 | 1.02 | 0.0% | -65% | 2002-09-24 |
| NDX | TAT-NDX200 | 3.54 | 1.68 | 1.08 | 0.0% | -85% | 1987-09-01 |
| NDX | R08 | 6.04 | 2.39 | 2.13 | 0.0% | -67% | 2002-09-24 |
| NDX | MIX-50 | 2.15 | 1.41 | 1.06 | 0.0% | -85% | 1989-05-31 |
| NDX | AROON_X2 | 5.55 | 1.98 | 1.73 | 0.0% | -78% | 2002-09-24 |
| NDX | AROON_X3 | 6.69 | 2.79 | 1.83 | 0.0% | -95% | 2000-03-20 |
| NDX | TAT-SMA200 | 2.29 | 1.17 | 0.47 | 0.0% | -58% | 1987-09-01 |
| SPX | X2_BH | 1.05 | 0.42 | 0.23 | 1.9% | -77% | 1929-09-05 |
| SPX | X3_BH | 0.73 | 0.14 | 0.02 | 12.6% | -92% | 1929-09-05 |
| SPX | SMA_X2 | 1.81 | 0.95 | 0.70 | 0.0% | -45% | 1974-10-04 |
| SPX | TAT-NDX200 | 3.14 | 0.70 | 0.53 | 0.0% | -60% | 1975-01-06 |
| SPX | R08 | 1.91 | 0.64 | 0.43 | 0.0% | -56% | 1980-11-28 |
| SPX | MIX-50 | 1.21 | 0.51 | 0.43 | 0.2% | -58% | 1965-01-28 |
| SPX | AROON_X2 | 1.37 | 0.62 | 0.54 | 0.0% | -59% | 1971-02-05 |
| SPX | AROON_X3 | 1.72 | 0.32 | 0.21 | 1.1% | -78% | 1971-02-05 |
| SPX | TAT-SMA200 | 3.14 | 0.70 | 0.53 | 0.0% | -60% | 1975-01-06 |

![Historical windows above QQQ](assets/fig04-history-windows.png)

The telltale reads the continuous curves before tax from the first session with a signal. The final ratio to QQQ since the warm-up is 0.40 for the 3x fund held and 7.4, 32.2 and 47.4 for TAT-NDX200, R08 and AROON_X3, and the P of ending ahead after 20 years is 1.00 for all three against 0.27:

**Nasdaq-100 against QQQSIM**

| strategy | final ratio since the warm-up | share of days ahead | worst relative drawdown | P(ahead) 10y | P(ahead) 20y | P(ahead) 30y | median excess a year, 20y | 10th pct excess a year, 20y | ratio since the 2000 peak |
|---|---|---|---|---|---|---|---|---|---|
| X2_BH | 1.91 | 44% | -95% | 0.64 | 0.29 | 0.92 | -2.6 | -4.6 | 0.39 |
| X3_BH | 0.40 | 16% | -100% | 0.58 | 0.27 | 0.00 | -11.6 | -14.9 | 0.03 |
| SPY_BH | 0.31 | 13% | -80% | 0.10 | 0.04 | 0.00 | -2.7 | -3.8 | 1.27 |
| SMA_X2 | 4.38 | 69% | -66% | 0.78 | 1.00 | 1.00 | +7.1 | +2.8 | 3.46 |
| TAT-NDX200 | 7.41 | 68% | -85% | 0.86 | 1.00 | 1.00 | +8.1 | +5.2 | 3.68 |
| R08 | 32.16 | 72% | -78% | 0.95 | 1.00 | 1.00 | +12.1 | +7.1 | 14.20 |
| AROON_X2 | 22.98 | 93% | -67% | 0.95 | 1.00 | 1.00 | +9.5 | +4.5 | 4.68 |
| AROON_X3 | 47.39 | 82% | -83% | 0.88 | 1.00 | 1.00 | +10.8 | +6.3 | 3.63 |
| TAT-SMA200 | 2.05 | 52% | -90% | 0.84 | 0.96 | 1.00 | +5.6 | +2.6 | 12.83 |
| MIX-50 | 1.92 | 96% | -73% | 0.66 | 0.65 | 1.00 | +0.3 | -0.7 | 0.72 |

**S&P 500 against SPYSIM**

| strategy | final ratio since the warm-up | share of days ahead | worst relative drawdown | P(ahead) 10y | P(ahead) 20y | P(ahead) 30y | median excess a year, 20y | 10th pct excess a year, 20y |
|---|---|---|---|---|---|---|---|---|
| X2_BH | 1.02 | 28% | -91% | 0.58 | 0.54 | 0.57 | +0.3 | -3.5 |
| X3_BH | 0.09 | 1% | -100% | 0.50 | 0.43 | 0.43 | -1.6 | -8.4 |
| SPY_BH | 1.00 | 100% | -0% | 0.06 | 0.02 | 0.00 | -0.0 | -0.0 |
| SMA_X2 | 59.96 | 99% | -66% | 0.86 | 0.98 | 1.00 | +4.2 | +1.1 |
| TAT-NDX200 | 500.10 | 98% | -80% | 0.83 | 0.91 | 0.98 | +7.4 | +0.3 |
| R08 | 132.65 | 96% | -80% | 0.77 | 0.92 | 1.00 | +5.2 | +0.4 |
| AROON_X2 | 5.62 | 85% | -71% | 0.74 | 0.77 | 0.84 | +2.3 | -1.6 |
| AROON_X3 | 9.96 | 80% | -83% | 0.64 | 0.74 | 0.72 | +3.4 | -4.2 |
| TAT-SMA200 | 500.10 | 98% | -80% | 0.83 | 0.91 | 0.98 | +7.4 | +0.3 |
| MIX-50 | 1.21 | 66% | -65% | 0.61 | 0.58 | 0.56 | +0.5 | -2.5 |

H8 holds (the 3x fund held 0.27 at most 0.40; TAT-NDX200 1.00 at least 0.90).

![Relative to QQQ since 1987](assets/fig05-relative-qqq.png)

The telltale on the S&P is weaker: after 20 years TAT-NDX200 ends ahead 91% of the time, AROON_X3 74%, the 3x fund 43%. The history is two crashes and one long bull market; the rules cut the falls (TAT-NDX200 has a maximum drawdown of -85% and AROON_X3 of -95% on the slice alone, against -100% for the 3x fund held) but did not avoid them.

## Monte Carlo

C1, the central scenario, at 10, 20 and 30 years:

| years | strategy | P(above the 1x index) | median ratio | 5th percentile | P(below the capital) | median max drawdown | P(drawdown worse than -80%) | median wealth |
|---|---|---|---|---|---|---|---|---|
| 10 | X2_BH | 0.61 | 1.27 | 0.27 | 0.17 | -76% | 0.40 | 4.6 |
| 10 | X3_BH | 0.49 | 0.98 | 0.03 | 0.30 | -91% | 0.82 | 3.5 |
| 10 | SMA_X2 | 0.52 | 1.04 | 0.30 | 0.13 | -61% | 0.07 | 3.6 |
| 10 | TAT-NDX200 | 0.51 | 1.04 | 0.13 | 0.23 | -80% | 0.49 | 3.5 |
| 10 | R08 | 0.49 | 0.97 | 0.14 | 0.22 | -75% | 0.36 | 3.3 |
| 10 | MIX-50 | 0.69 | 1.23 | 0.62 | 0.08 | -59% | 0.05 | 4.4 |
| 10 | AROON_X2 | 0.53 | 1.07 | 0.25 | 0.18 | -72% | 0.27 | 3.6 |
| 10 | AROON_X3 | 0.46 | 0.87 | 0.06 | 0.31 | -88% | 0.75 | 3.0 |
| 10 | TAT-SMA200 | 0.42 | 0.83 | 0.16 | 0.19 | -64% | 0.15 | 2.8 |
| 20 | X2_BH | 0.63 | 1.54 | 0.19 | 0.09 | -85% | 0.67 | 21.4 |
| 20 | X3_BH | 0.47 | 0.84 | 0.01 | 0.25 | -97% | 0.97 | 11.7 |
| 20 | SMA_X2 | 0.50 | 1.00 | 0.18 | 0.05 | -70% | 0.18 | 13.1 |
| 20 | TAT-NDX200 | 0.50 | 0.98 | 0.05 | 0.15 | -87% | 0.78 | 12.9 |
| 20 | R08 | 0.45 | 0.84 | 0.06 | 0.14 | -84% | 0.63 | 11.1 |
| 20 | MIX-50 | 0.75 | 1.48 | 0.57 | 0.03 | -67% | 0.13 | 20.1 |
| 20 | AROON_X2 | 0.51 | 1.03 | 0.13 | 0.10 | -81% | 0.52 | 13.8 |
| 20 | AROON_X3 | 0.43 | 0.68 | 0.01 | 0.24 | -94% | 0.95 | 9.0 |
| 20 | TAT-SMA200 | 0.37 | 0.63 | 0.07 | 0.10 | -75% | 0.34 | 8.2 |
| 30 | X2_BH | 0.66 | 1.87 | 0.14 | 0.06 | -89% | 0.80 | 100.2 |
| 30 | X3_BH | 0.46 | 0.71 | 0.00 | 0.21 | -98% | 1.00 | 39.0 |
| 30 | SMA_X2 | 0.49 | 0.96 | 0.11 | 0.02 | -74% | 0.29 | 49.4 |
| 30 | TAT-NDX200 | 0.49 | 0.94 | 0.02 | 0.10 | -91% | 0.91 | 48.1 |
| 30 | R08 | 0.43 | 0.70 | 0.03 | 0.09 | -88% | 0.79 | 35.9 |
| 30 | MIX-50 | 0.77 | 1.74 | 0.54 | 0.01 | -71% | 0.20 | 91.7 |
| 30 | AROON_X2 | 0.50 | 1.00 | 0.09 | 0.06 | -85% | 0.69 | 52.1 |
| 30 | AROON_X3 | 0.41 | 0.51 | 0.00 | 0.19 | -97% | 0.99 | 27.9 |
| 30 | TAT-SMA200 | 0.32 | 0.49 | 0.03 | 0.06 | -80% | 0.48 | 23.8 |

The 3x fund held has a median ratio to QQQ of 0.84 after 20 years, a 25% chance of ending below the capital and a median maximum drawdown of -97%. H1 holds (P in [0.40, 0.60]; below the capital 0.25 at least 0.15; a drawdown worse than -80% in 97% of the paths at least 0.90), and so does H2: 0.49 at 10 years and 0.46 at 30.

P(ends above the 1x index) and the median ratio after 20 years in each scenario:

**P(ends above the 1x index), 20 years**

| scenario | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---|---|---|---|---|---|---|---|---|
| C1 | 0.63 | 0.47 | 0.50 | 0.50 | 0.45 | 0.75 | 0.51 | 0.43 | 0.37 |
| C2a | 0.64 | 0.46 | 0.37 | 0.37 | 0.31 | 0.66 | 0.45 | 0.38 | 0.28 |
| C2b | 0.65 | 0.50 | 0.62 | 0.63 | 0.69 | 0.84 | 0.73 | 0.62 | 0.50 |
| C3 | 0.54 | 0.44 | 0.49 | 0.51 | 0.42 | 0.54 | 0.43 | 0.41 | 0.51 |
| C4a | 0.35 | 0.21 | 0.36 | 0.29 | 0.29 | 0.49 | 0.31 | 0.22 | 0.62 |
| C4b | 0.23 | 0.12 | 0.31 | 0.21 | 0.23 | 0.37 | 0.25 | 0.15 | 0.73 |
| C5a | 0.62 | 0.44 | 0.29 | 0.28 | 0.24 | 0.65 | 0.35 | 0.31 | 0.25 |
| C5b | 0.63 | 0.46 | 0.45 | 0.42 | 0.37 | 0.76 | 0.46 | 0.40 | 0.36 |
| C6 | 0.15 | 0.06 | 0.31 | 0.16 | 0.19 | 0.42 | 0.23 | 0.10 | 0.23 |
| C7 | 0.58 | 0.41 | 0.45 | 0.44 | 0.40 | 0.63 | 0.46 | 0.38 | 0.29 |
| E1 | 0.65 | 0.51 | 0.64 | 0.68 | 0.77 | 0.89 | 0.87 | 0.79 | 0.57 |

**Median ratio to the 1x index, 20 years**

| scenario | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---|---|---|---|---|---|---|---|---|
| C1 | 1.54 | 0.84 | 1.00 | 0.98 | 0.84 | 1.48 | 1.03 | 0.68 | 0.63 |
| C2a | 1.51 | 0.80 | 0.69 | 0.53 | 0.43 | 1.30 | 0.86 | 0.51 | 0.46 |
| C2b | 1.66 | 1.00 | 1.33 | 1.65 | 2.12 | 1.67 | 1.95 | 1.85 | 0.99 |
| C3 | 1.11 | 0.77 | 0.97 | 1.04 | 0.80 | 1.05 | 0.87 | 0.68 | 1.04 |
| C4a | 0.65 | 0.16 | 0.69 | 0.39 | 0.43 | 0.98 | 0.58 | 0.20 | 1.48 |
| C4b | 0.45 | 0.07 | 0.62 | 0.28 | 0.33 | 0.83 | 0.47 | 0.13 | 2.18 |
| C5a | 1.45 | 0.70 | 0.52 | 0.31 | 0.29 | 1.29 | 0.65 | 0.37 | 0.37 |
| C5b | 1.51 | 0.77 | 0.85 | 0.68 | 0.57 | 1.63 | 0.90 | 0.55 | 0.58 |
| C6 | 0.26 | 0.01 | 0.52 | 0.12 | 0.17 | 0.85 | 0.35 | 0.05 | 0.29 |
| C7 | 1.27 | 0.57 | 0.87 | 0.75 | 0.68 | 1.22 | 0.88 | 0.49 | 0.47 |
| E1 | 1.71 | 1.11 | 1.43 | 1.95 | 2.97 | 1.77 | 3.06 | 3.96 | 1.21 |

![P of ending above QQQ](assets/fig01-p-above-qqq.png)

![Ratio to QQQ after 20 years, C1](assets/fig02-ratio-quantiles.png)

What the scenarios say:

- The trend rules need long blocks. With a 21-session block (C2a) TAT-NDX200 ends ahead 37% of the time, with 63 (C1) 50% and with 252 (C2b) 63% (H6 holds): the rule pays when trends last a year or more and costs whipsaws when they do not (a reading of the pattern across C2a, C1 and C2b; the scenarios were not built to test it).
- The history's 100% is not in the simulations. In C1 P(TAT-NDX200) = 0.50, P(R08) = 0.45, P(AROON_X3) = 0.43 (R08 is above TAT-NDX200 in 43% of the paths and AROON_X3 in 43%; H4 and H12 hold). One reading, not tested here: the history has one 2000 and one 2008, and a bootstrap with blocks of a few months seldom recreates falls of that scale in that order.
- A lower equity premium (C4a, the S&P's mean on the Nasdaq) takes the 3x fund to P = 0.21 (H7 holds) and the trend rules to 0.22 to 0.36; C4b lowers it further. The one strategy that rises is TAT-SMA200 (0.62): its S&P legs are not shifted while its benchmark, the Nasdaq index, is.
- The crash scenario (C6) leaves the 3x fund at 0.06; the 50/50 mix at 0.42.
- E1 (a block of 756, exploratory and outside every criterion) is where the trend rules look best: 0.68 for TAT-NDX200, 0.77 for R08, 0.79 for AROON_X3.

![Maximum drawdown against the ratio to QQQ, C1 at 20 years](assets/fig03-drawdown-vs-ratio.png)

Share of the paths that end below the capital invested, 20 years:

| scenario | X2_BH | X3_BH | SMA_X2 | TAT-NDX200 | R08 | MIX-50 | AROON_X2 | AROON_X3 | TAT-SMA200 |
|---|---|---|---|---|---|---|---|---|---|
| C1 | 0.09 | 0.25 | 0.05 | 0.15 | 0.14 | 0.03 | 0.10 | 0.24 | 0.10 |
| C2a | 0.09 | 0.24 | 0.10 | 0.23 | 0.23 | 0.03 | 0.11 | 0.26 | 0.16 |
| C2b | 0.11 | 0.25 | 0.02 | 0.07 | 0.05 | 0.02 | 0.04 | 0.13 | 0.04 |
| C3 | 0.12 | 0.27 | 0.07 | 0.15 | 0.16 | 0.06 | 0.13 | 0.27 | 0.15 |
| C4a | 0.27 | 0.50 | 0.18 | 0.37 | 0.34 | 0.12 | 0.27 | 0.49 | 0.10 |
| C4b | 0.39 | 0.64 | 0.28 | 0.50 | 0.46 | 0.20 | 0.37 | 0.60 | 0.10 |
| C5a | 0.09 | 0.25 | 0.15 | 0.32 | 0.30 | 0.04 | 0.13 | 0.29 | 0.22 |
| C5b | 0.10 | 0.25 | 0.10 | 0.22 | 0.20 | 0.03 | 0.13 | 0.27 | 0.15 |
| C6 | 0.51 | 0.77 | 0.39 | 0.63 | 0.58 | 0.28 | 0.47 | 0.72 | 0.51 |
| C7 | 0.11 | 0.28 | 0.06 | 0.17 | 0.16 | 0.03 | 0.11 | 0.28 | 0.14 |
| E1 | 0.10 | 0.25 | 0.01 | 0.04 | 0.02 | 0.01 | 0.01 | 0.06 | 0.01 |

A monthly contribution of 1% of the first capital every 21 sessions, 20 years:

| scenario | strategy | P(above the 1x index) | P(below the invested) | median ratio |
|---|---|---|---|---|
| C1 | X2_BH | 0.69 | 0.08 | 1.65 |
| C1 | X3_BH | 0.56 | 0.18 | 1.34 |
| C1 | SMA_X2 | 0.53 | 0.05 | 1.06 |
| C1 | TAT-NDX200 | 0.55 | 0.13 | 1.19 |
| C1 | R08 | 0.49 | 0.12 | 0.98 |
| C1 | MIX-50 | 0.78 | 0.02 | 1.46 |
| C1 | AROON_X2 | 0.55 | 0.09 | 1.14 |
| C1 | AROON_X3 | 0.50 | 0.19 | 0.98 |
| C1 | TAT-SMA200 | 0.38 | 0.10 | 0.74 |
| C3 | X2_BH | 0.60 | 0.11 | 1.18 |
| C3 | X3_BH | 0.52 | 0.21 | 1.06 |
| C3 | SMA_X2 | 0.51 | 0.07 | 1.01 |
| C3 | TAT-NDX200 | 0.55 | 0.14 | 1.13 |
| C3 | R08 | 0.45 | 0.14 | 0.91 |
| C3 | MIX-50 | 0.58 | 0.05 | 1.08 |
| C3 | AROON_X2 | 0.47 | 0.12 | 0.95 |
| C3 | AROON_X3 | 0.46 | 0.23 | 0.89 |
| C3 | TAT-SMA200 | 0.55 | 0.14 | 1.13 |
| C4a | X2_BH | 0.42 | 0.22 | 0.85 |
| C4a | X3_BH | 0.30 | 0.40 | 0.47 |
| C4a | SMA_X2 | 0.39 | 0.17 | 0.79 |
| C4a | TAT-NDX200 | 0.33 | 0.32 | 0.59 |
| C4a | R08 | 0.34 | 0.30 | 0.62 |
| C4a | MIX-50 | 0.53 | 0.11 | 1.03 |
| C4a | AROON_X2 | 0.35 | 0.23 | 0.73 |
| C4a | AROON_X3 | 0.28 | 0.41 | 0.44 |
| C4a | TAT-SMA200 | 0.64 | 0.10 | 1.47 |

The model behind C5b and C6:

| item | value |
|---|---|
| premium gap, Nasdaq less S&P (a year) | 4.43% |
| implied cost of the 2x / 3x leg (a year) | 2.18% / 3.14% |
| HMM: stay probability of each state | 0.890, 0.911, 0.933 |
| HMM: stationary share of each state | 0.081, 0.449, 0.470 |
| HMM: stationary share with the crash entry doubled | 0.151, 0.419, 0.429 |

**The persistence criterion** (the legacy's: P above 1x of at least 0.90 in C1, at least 0.75 in C3 and C4a, a median ratio above 1 in all ten scenarios, and at most 5% of the paths below the capital in C1):

| strategy | P above 1x in C1 | P in C3 | P in C4a | P below the capital in C1 | median ratio above 1 in all 10 | checks passed | persistent winner |
|---|---|---|---|---|---|---|---|
| X2_BH | 0.63 | 0.54 | 0.35 | 0.09 | no | 0 of 5 | no |
| X3_BH | 0.47 | 0.44 | 0.21 | 0.25 | no | 0 of 5 | no |
| SMA_X2 | 0.50 | 0.49 | 0.36 | 0.05 | no | 0 of 5 | no |
| TAT-NDX200 | 0.50 | 0.51 | 0.29 | 0.15 | no | 0 of 5 | no |
| R08 | 0.45 | 0.42 | 0.29 | 0.14 | no | 0 of 5 | no |
| MIX-50 | 0.75 | 0.54 | 0.49 | 0.03 | no | 1 of 5 | no |
| AROON_X2 | 0.51 | 0.43 | 0.31 | 0.10 | no | 0 of 5 | no |
| AROON_X3 | 0.43 | 0.41 | 0.22 | 0.24 | no | 0 of 5 | no |

None of the eight passes (H3 holds). The 50/50 mix of TQQQ and IEF is the closest in C1 (P = 0.75, 3% of the paths below the capital) and fails the other four checks: its P falls to 0.54 in C3 and 0.49 in C4a, and its median ratio is below 1 in C4a, C4b and C6.

## QLD and TQQQ rotation rules against the slice

The slice alone, 1986-01-03 to 2026-11-27, after the 15% tax with the final liquidation, 5 bps a side, signal at t traded at t+1. The gap to the base is the monthly log difference, annualised and P is the paired stationary bootstrap of the same difference:

| rule | CAGR after tax | max DD | Sharpe | CAGR before tax | switches/yr | $10k after tax | gap to base (pts) | P(beats base) |
|---|---|---|---|---|---|---|---|---|
| BASE | 14.9% | -79% | 0.50 | 17.1% | 1.4 | 2,949,210 | — | — |
| LRS_UPRO | 11.3% | -80% | 0.41 | 13.1% | 5.8 | 804,842 | -3.1 | 0.04 |
| QUAD_K2 | 21.4% | -59% | 0.63 | 24.5% | 9.1 | 27,953,429 | +5.7 | 0.87 |
| REARM_T35D60 | 22.7% | -63% | 0.62 | 26.0% | 13.2 | 42,320,966 | +6.7 | 0.91 |
| REARM_T20D120 | 24.1% | -64% | 0.63 | 27.6% | 13.4 | 67,347,452 | +7.9 | 0.94 |
| OCTA_K6_QLD | 15.1% | -67% | 0.49 | 17.9% | 21.4 | 3,175,480 | +0.2 | 0.50 |
| OCTA_K6_TQQQ | 16.8% | -75% | 0.49 | 19.9% | 21.4 | 5,771,076 | +1.7 | 0.59 |
| TAT-NDX200 | 17.9% | -85% | 0.52 | 20.4% | 2.4 | 8,445,959 | +2.6 | 0.67 |
| R08 | 21.2% | -79% | 0.58 | 24.8% | 3.4 | 26,266,881 | +5.5 | 0.82 |
| AROON_X3 | 24.4% | -95% | 0.61 | 25.9% | 0.3 | 75,002,645 | +8.2 | 0.89 |
| QQQ_BH | 13.9% | -83% | 0.54 | 14.4% | 0.0 | 2,063,314 | -0.9 | 0.43 |
| SPY_BH | 10.9% | -55% | 0.55 | 11.4% | 0.0 | 696,487 | -3.5 | 0.20 |
| TQQQ_BH | 11.3% | -100% | 0.48 | 11.7% | 0.0 | 783,259 | -3.2 | 0.42 |

By era (the slice alone, after tax, each era run on its own with its own liquidation):

| rule | 1986 to 1999, after tax | gap to base (pts) | 2000 to the end, after tax | gap to base (pts)  | all eras, before tax: 1986-99 / 2000-26 |
|---|---|---|---|---|---|
| BASE | 15.0% | +0.0 | 15.5% | +0.0 | 16.9% / 17.1% |
| LRS_UPRO | 15.5% | +0.5 | 9.8% | -5.7 | 17.5% / 10.8% |
| QUAD_K2 | 39.5% | +24.5 | 13.3% | -2.2 | 44.6% / 15.2% |
| REARM_T35D60 | 40.1% | +25.1 | 14.8% | -0.6 | 45.1% / 17.1% |
| REARM_T20D120 | 40.5% | +25.5 | 16.6% | +1.1 | 45.7% / 19.0% |
| OCTA_K6_QLD | 28.8% | +13.8 | 8.9% | -6.5 | 33.1% / 10.6% |
| OCTA_K6_TQQQ | 32.4% | +17.4 | 9.9% | -5.5 | 37.0% / 11.9% |
| TAT-NDX200 | 29.2% | +14.2 | 12.9% | -2.6 | 32.1% / 14.7% |
| R08 | 30.8% | +15.8 | 16.6% | +1.1 | 35.6% / 19.5% |
| AROON_X3 | 49.1% | +34.1 | 13.7% | -1.7 | 50.8% / 14.6% |
| QQQ_BH | 25.7% | +10.7 | 7.5% | -7.9 | 27.0% / 8.3% |
| SPY_BH | 16.7% | +1.7 | 7.6% | -7.9 | 17.9% / 8.1% |
| TQQQ_BH | 47.8% | +32.8 | -4.4% | -19.9 | 49.3% / -4.0% |

![The slice alone by era](assets/fig06-rules-by-era.png)

The five Nasdaq rules (QUAD_K2, the two REARM, the two OCTA) are +13.8 to +25.5 points above the base in 1986 to 1999 and between -6.5 and +1.1 from 2000 (H9 holds). The two OCTA fall behind the base after 2000 (-6.5 and -5.5 points). TQQQ held earns 47.8% in the 1990s and -4.4% since 2000.

**Execution timing.** The signal at the same close, one close later and two closes later, OCTA K6:

| rule | delay | CAGR before tax | CAGR after tax | max DD after tax |
|---|---|---|---|---|
| OCTA_K6_QLD | 0 | 26.8% | 23.3% | -61% |
| OCTA_K6_QLD | 1 | 17.9% | 15.1% | -67% |
| OCTA_K6_QLD | 2 | 17.3% | 14.6% | -66% |
| OCTA_K6_TQQQ | 0 | 33.8% | 29.6% | -67% |
| OCTA_K6_TQQQ | 1 | 19.9% | 16.8% | -75% |
| OCTA_K6_TQQQ | 2 | 19.1% | 16.1% | -73% |

OCTA_K6_TQQQ gives 33.8% before tax at delay 0 and 19.9% at delay 1, a loss of 13.9 points a year (H10 holds; the bar was 5). Most of the rule's published edge is the same-close execution; delay 0 is an upper bound that a real account does not get, delay 1 is the base execution of this repository's studies, and delay 2 gives 19.1% before tax.

**Calibration.** On the convention of the r/LETFs post the legacy compared with (no cost, no tax, delay 0, 1986-01-03 to 2026-04-17), the rules rebuilt here against the numbers the post published:

| rule | CAGR | posted CAGR | max DD | posted max DD |
|---|---|---|---|---|
| LRS_UPRO | 16.6% | 16.4% | -71.6% | -71.2% |
| QUAD_K2 | 29.8% | 31.1% | -63.4% | -64.5% |
| REARM_T35D60 | 32.7% | 36.7% | -55.7% | -55.5% |
| REARM_T20D120 | 35.8% | 39.0% | -55.7% | -55.5% |
| OCTA_K6_QLD | 30.2% | 32.0% | -58.6% | -57.8% |
| OCTA_K6_TQQQ | 37.7% | 40.3% | -65.0% | -64.2% |

LRS_UPRO is within 0.2 points of the post. The other five come out 1.2 to 3.9 points below the post's CAGR (the same sign in every rule), and the legacy's own rebuild was also below the post's, by 0.8 to 4.0 points; this rebuild matches the legacy's (REARM_T35D60 32.7% and REARM_T20D120 35.8% in both, the other three within 0.5 points). The post's numbers are not fully reproducible on this data.

## The portfolio and the decision

Study portfolio/000's final portfolio (30% RSST, 15% JPFP, 35% GDE, 20% slice) from 1999-12-31 to 2026-11-27 (MAIN, the ruler that decides), after tax with the final liquidation:

| slice rule | CAGR after tax | max DD | Sharpe | gap to base (pts) | P(beats base) | max DD vs base (pts) | $10k after tax |
|---|---|---|---|---|---|---|---|
| BASE | 13.2% | -40.5% | 0.64 | — | — | — | 280,513 |
| LRS_UPRO | 12.0% | -43.2% | 0.58 | -1.02 | 0.00 | -2.7 | 212,628 |
| QUAD_K2 | 12.9% | -41.3% | 0.65 | -0.26 | 0.34 | -0.8 | 261,212 |
| REARM_T35D60 | 13.2% | -45.1% | 0.64 | +0.04 | 0.49 | -4.6 | 283,306 |
| REARM_T20D120 | 13.7% | -45.2% | 0.65 | +0.47 | 0.67 | -4.7 | 318,046 |
| OCTA_K6_QLD | 12.0% | -39.3% | 0.61 | -1.09 | 0.14 | +1.1 | 208,645 |
| OCTA_K6_TQQQ | 12.6% | -41.9% | 0.60 | -0.52 | 0.32 | -1.4 | 243,945 |
| TAT-NDX200 | 13.4% | -45.4% | 0.61 | +0.20 | 0.57 | -5.0 | 296,155 |
| R08 | 14.1% | -43.3% | 0.65 | +0.81 | 0.79 | -2.8 | 348,358 |
| AROON_X3 | 13.7% | -47.3% | 0.60 | +0.49 | 0.65 | -6.8 | 320,011 |

The decision of the frozen rule, in MAIN and in three variants:

| window | candidate | P(CAGR above base) | gap (pts) | max DD vs base (pts) | rule gates | required gates | all gates | failed clauses | swap |
|---|---|---|---|---|---|---|---|---|---|
| MAIN 2000 to the end | QUAD_K2 | 0.344 | -0.26 | -0.8 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| MAIN 2000 to the end | REARM_T35D60 | 0.495 | +0.04 | -4.6 | 0 of 4 | 0 of 5 | 0 of 7 | p_cagr, gates, drawdown | no |
| MAIN 2000 to the end | REARM_T20D120 | 0.672 | +0.47 | -4.7 | 1 of 4 | 1 of 5 | 1 of 7 | p_cagr, gates, drawdown | no |
| MAIN 2000 to the end | OCTA_K6_QLD | 0.145 | -1.09 | +1.1 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| MAIN 2000 to the end | OCTA_K6_TQQQ | 0.315 | -0.52 | -1.4 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| MAIN 2000 to the end | TAT-NDX200 | 0.573 | +0.20 | -5.0 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| MAIN 2000 to the end | R08 | 0.791 | +0.81 | -2.8 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| MAIN 2000 to the end | AROON_X3 | 0.646 | +0.49 | -6.8 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | QUAD_K2 | 0.377 | -0.23 | -0.8 | 0 of 4 | 0 of 5 | 1 of 7 | p_cagr, gates | no |
| to the parity cut | REARM_T35D60 | 0.552 | +0.11 | -4.6 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | REARM_T20D120 | 0.725 | +0.54 | -4.7 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | OCTA_K6_QLD | 0.131 | -1.16 | +1.1 | 0 of 4 | 0 of 5 | 1 of 7 | p_cagr, gates | no |
| to the parity cut | OCTA_K6_TQQQ | 0.329 | -0.52 | -1.4 | 0 of 4 | 0 of 5 | 1 of 7 | p_cagr, gates | no |
| to the parity cut | TAT-NDX200 | 0.637 | +0.32 | -5.0 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | R08 | 0.829 | +0.93 | -2.8 | 1 of 4 | 1 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| to the parity cut | AROON_X3 | 0.711 | +0.67 | -6.8 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| one session later | QUAD_K2 | 0.544 | +0.14 | -2.9 | 1 of 4 | 1 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| one session later | REARM_T35D60 | 0.709 | +0.62 | -6.4 | 1 of 4 | 1 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| one session later | REARM_T20D120 | 0.831 | +1.09 | -6.6 | 1 of 4 | 1 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| one session later | OCTA_K6_QLD | 0.250 | -0.68 | +3.1 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| one session later | OCTA_K6_TQQQ | 0.451 | -0.08 | +0.9 | 0 of 4 | 0 of 5 | 0 of 7 | p_cagr, gates | no |
| one session later | TAT-NDX200 | 0.586 | +0.25 | -4.3 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| one session later | R08 | 0.784 | +0.78 | -3.1 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| one session later | AROON_X3 | 0.802 | +1.14 | -4.9 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates, drawdown | no |
| from 2010 | QUAD_K2 | 0.357 | -0.33 | +1.8 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | REARM_T35D60 | 0.691 | +0.63 | +2.6 | 2 of 4 | 2 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | REARM_T20D120 | 0.811 | +1.14 | +2.6 | 2 of 4 | 2 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | OCTA_K6_QLD | 0.158 | -1.36 | +2.0 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | OCTA_K6_TQQQ | 0.446 | -0.20 | +0.3 | 0 of 4 | 0 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | TAT-NDX200 | 0.762 | +0.82 | -2.4 | 2 of 4 | 2 of 5 | 3 of 7 | p_cagr, gates, drawdown | no |
| from 2010 | R08 | 0.833 | +1.25 | +1.4 | 1 of 4 | 1 of 5 | 2 of 7 | p_cagr, gates | no |
| from 2010 | AROON_X3 | 0.985 | +2.72 | -8.9 | 2 of 4 | 2 of 5 | 3 of 7 | gates, drawdown | no |

![The decision](assets/fig07-decision.png)

No candidate swaps in any window. The clauses that fail: in MAIN every candidate fails P at 0.95 and the four gates (from 2010 AROON_X3 reaches P = 0.985 and fails the gates and the drawdown clause); the horizon candidates and the two REARM also fail the drawdown clause (2.8 to 6.8 points deeper). The gates in MAIN, with the deflated Sharpe at the three counts:

| candidate | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | PBO | walk-forward | DSR p at n=22 | DSR p at n=16 | DSR p at the family n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| QUAD_K2 | fail | fail | fail | fail | fail | pass | pass | 0.85 | 4 of 8 | 0.978 | 0.970 | 1.000 |
| REARM_T35D60 | fail | fail | fail | fail | fail | fail | fail | 0.85 | 3 of 8 | 0.953 | 0.938 | 1.000 |
| REARM_T20D120 | fail | fail | fail | fail | pass | fail | fail | 0.85 | 4 of 8 | 0.894 | 0.866 | 1.000 |
| OCTA_K6_QLD | fail | fail | fail | fail | fail | pass | pass | 0.85 | 4 of 8 | 0.995 | 0.993 | 1.000 |
| OCTA_K6_TQQQ | fail | fail | fail | fail | fail | pass | pass | 0.85 | 5 of 8 | 0.979 | 0.971 | 1.000 |
| TAT-NDX200 | fail | fail | fail | fail | pass | pass | fail | 0.85 | 5 of 8 | 0.939 | 0.920 | 1.000 |
| R08 | fail | fail | fail | fail | pass | pass | fail | 0.85 | 5 of 8 | 0.834 | 0.796 | 1.000 |
| AROON_X3 | fail | fail | fail | fail | pass | pass | fail | 0.85 | 5 of 8 | 0.916 | 0.892 | 1.000 |

R08 is the best candidate, at P = 0.79 and +0.81 points a year, and its drawdown is 2.8 points deeper. The PBO is 0.85 over the nine columns (the base and the eight candidates). The p-value of the deflated Sharpe at the family's n is 1.000 for all, so no candidate survives the family's n; at n = 22 it is 0.83 (R08) to 0.99. H11 holds: the base stays.

## Robustness

The slice alone at one session later (D+1) and at 2x and 3x cost, CAGR after tax:

| rule | base | one session later | 2x cost | 3x cost |
|---|---|---|---|---|
| BASE | 14.9% | 13.8% | 14.8% | 14.6% |
| LRS_UPRO | 11.3% | 10.8% | 10.7% | 10.1% |
| QUAD_K2 | 21.4% | 20.0% | 20.4% | 19.4% |
| REARM_T35D60 | 22.7% | 22.7% | 21.5% | 20.3% |
| REARM_T20D120 | 24.1% | 24.1% | 22.8% | 21.6% |
| OCTA_K6_QLD | 15.1% | 14.6% | 12.9% | 10.7% |
| OCTA_K6_TQQQ | 16.8% | 16.1% | 14.5% | 12.2% |
| TAT-NDX200 | 17.9% | 16.0% | 17.6% | 17.4% |
| R08 | 21.2% | 19.7% | 20.8% | 20.5% |
| AROON_X3 | 24.4% | 24.9% | 24.3% | 24.3% |

OCTA_K6_TQQQ goes from 16.8% to 12.2% when the cost triples (the base: 14.9% to 14.6%): 21 switches a year are expensive. AROON_X3 changes least with cost (0.3 switches a year) and has the deepest drawdown (-95% alone, -6.8 points in the portfolio).

The portfolio from three later entry dates (the gap to the base, P and the drawdown gap; no gates):

| entry | slice rule | CAGR after tax | gap to base (pts) | P(beats base) | max DD vs base (pts) |
|---|---|---|---|---|---|
| 2003-01-02 | LRS_UPRO | 14.9% | -0.96 | 0.01 | -2.7 |
| 2003-01-02 | QUAD_K2 | 15.3% | -0.61 | 0.23 | -0.8 |
| 2003-01-02 | REARM_T35D60 | 15.9% | -0.11 | 0.46 | -4.6 |
| 2003-01-02 | REARM_T20D120 | 16.5% | +0.37 | 0.63 | -4.7 |
| 2003-01-02 | OCTA_K6_QLD | 14.1% | -1.63 | 0.06 | +1.1 |
| 2003-01-02 | OCTA_K6_TQQQ | 15.1% | -0.84 | 0.25 | -1.4 |
| 2003-01-02 | TAT-NDX200 | 16.6% | +0.52 | 0.71 | -5.0 |
| 2003-01-02 | R08 | 17.2% | +0.99 | 0.83 | -2.8 |
| 2003-01-02 | AROON_X3 | 17.4% | +1.21 | 0.85 | -6.8 |
| 2010-01-04 | LRS_UPRO | 15.6% | -1.00 | 0.04 | +1.2 |
| 2010-01-04 | QUAD_K2 | 16.3% | -0.33 | 0.36 | +1.8 |
| 2010-01-04 | REARM_T35D60 | 17.5% | +0.63 | 0.69 | +2.6 |
| 2010-01-04 | REARM_T20D120 | 18.1% | +1.14 | 0.81 | +2.6 |
| 2010-01-04 | OCTA_K6_QLD | 15.1% | -1.36 | 0.16 | +2.0 |
| 2010-01-04 | OCTA_K6_TQQQ | 16.5% | -0.20 | 0.45 | +0.3 |
| 2010-01-04 | TAT-NDX200 | 17.7% | +0.82 | 0.76 | -2.4 |
| 2010-01-04 | R08 | 18.2% | +1.25 | 0.83 | +1.4 |
| 2010-01-04 | AROON_X3 | 19.9% | +2.72 | 0.99 | -8.9 |
| 2015-01-02 | LRS_UPRO | 15.3% | -0.30 | 0.27 | +1.2 |
| 2015-01-02 | QUAD_K2 | 15.9% | +0.28 | 0.60 | +1.8 |
| 2015-01-02 | REARM_T35D60 | 17.9% | +1.99 | 0.94 | +2.6 |
| 2015-01-02 | REARM_T20D120 | 18.5% | +2.51 | 0.97 | +2.6 |
| 2015-01-02 | OCTA_K6_QLD | 15.5% | -0.11 | 0.48 | +2.0 |
| 2015-01-02 | OCTA_K6_TQQQ | 17.2% | +1.39 | 0.79 | +0.3 |
| 2015-01-02 | TAT-NDX200 | 17.9% | +2.01 | 0.97 | -2.4 |
| 2015-01-02 | R08 | 18.5% | +2.53 | 0.97 | +1.4 |
| 2015-01-02 | AROON_X3 | 19.0% | +2.94 | 0.97 | -8.9 |

Later entries lean toward the rules: from 2015, REARM_T20D120 reaches P = 0.97 with a +2.5 point gap and a drawdown 2.6 points shallower than the base, and AROON_X3 reaches 0.97 but 8.9 points deeper. The window is short (12 years) and the best of 8 candidates is selected on it; these are the cells of a search and are not evidence of a swap. From 2010 AROON_X3 has P = 0.99 and a drawdown 8.9 points deeper, which the frozen rule does not allow.

## Hypotheses

| hypothesis | bar | result | verdict |
|---|---|---|---|
| H1 | C1, TQQQ held, 20y: P in [0.40, 0.60], P(below capital) >= 0.15, P(drawdown worse than -80%) >= 0.90 | P 0.47, below capital 0.25, drawdown < -80% 0.97 | holds |
| H2 | TQQQ held in C1: |P(10y) - P(30y)| <= 0.05 | 10y 0.49, 30y 0.46 (gap 0.04) | holds |
| H3 | none of the 8 strategies passes the persistence criterion | winners: none; checks passed X2_BH 0/5, X3_BH 0/5, SMA_X2 0/5, TAT-NDX200 0/5, R08 0/5, MIX-50 1/5, AROON_X2 0/5, AROON_X3 0/5 | holds |
| H4 | C1, 20y: P(R08 above TAT-NDX200) < 0.90 | P 0.43 | holds |
| H5 | k* in [1.5, 3.0] and g(3x) < g(1x) on the Nasdaq sample | k* 2.12; g(1x) 13.79%, g(3x) 12.21% | holds |
| H6 | TAT-NDX200, 20y: P(C2a) < P(C1) < P(C2b) | C2a 0.37, C1 0.50, C2b 0.63 | holds |
| H7 | C4a, TQQQ held, 20y: P <= 0.35 | P 0.21 | holds |
| H8 | 20y telltale: P(TQQQ held) <= 0.40 and P(TAT-NDX200) >= 0.90 | TQQQ held 0.27, TAT-NDX200 1.00 | holds |
| H9 | 1986-99: each of 5 Nasdaq rules >= +10 pts over the base; 2000 on: none above +2.5 pts | 1986-99: QUAD_K2 +24.5, REARM_T35D60 +25.1, REARM_T20D120 +25.5, OCTA_K6_QLD +13.8, OCTA_K6_TQQQ +17.4; 2000 on: QUAD_K2 -2.2, REARM_T35D60 -0.6, REARM_T20D120 +1.1, OCTA_K6_QLD -6.5, OCTA_K6_TQQQ -5.5 | holds |
| H10 | OCTA_K6_TQQQ before tax: delay 0 less delay 1 >= 5 pts | delay 0 33.8%, delay 1 19.9%: +13.9 pts | holds |
| H11 | no candidate passes the frozen swap rule in P | QUAD_K2 P 0.34, REARM_T35D60 P 0.49, REARM_T20D120 P 0.67, OCTA_K6_QLD P 0.14, OCTA_K6_TQQQ P 0.32, TAT-NDX200 P 0.57, R08 P 0.79, AROON_X3 P 0.65 | holds |
| H12 | C1, 20y: P(AROON_X3 above TAT-NDX200) < 0.90 | P 0.43 | holds |

All twelve hold: none of the registered bars was missed.

## Decision

**Keep the base slice.** No candidate passes the frozen swap rule in the portfolio on MAIN, on the cut at the legacy's end, one session later or from 2010. Shadows to monitor, not recommended: R08 (the closest, P = 0.79 and a drawdown 2.8 points deeper) and REARM_T20D120 (+0.47 points a year, a drawdown 4.7 deeper). The 3x fund is not a buy-and-hold asset in this study's evidence: it has a median ratio to QQQ of 0.84 after 20 years in C1 and ends ahead in none of the lump-sum windows of 30 years, and the Kelly arithmetic puts the best leverage at 2.

## The legacy search loop (reference only)

The legacy's `etf/ndx-letf-loop` searched 25 Nasdaq rules and one audit against the base TAT-NDX200 slice, in its own convention (the slice alone 1998 to 2026 after tax: 23.9% a year, a -84.9% maximum drawdown, P of 0.67 in the portfolio). None of the 25 reached the first stage; the best by gates was rule 08, with 4 of 7, and the highest P in the portfolio was 0.87. It counts 275 configurations of its own, which are in this study's family count. Its results are not reproduced here: a search whose size is its main result is not rebuilt, and this study's 22 trials are the ones it can be judged on.

## What changed vs the legacy

The legacy's numbers are compared cell by cell with the ones rebuilt here (tolerances in `meta.yaml`): 630 cells, 567 inside the tolerance, 63 outside.

| step | cells | within tolerance | outside |
|---|---:|---:|---:|
| kelly NDX | 9 | 9 | 0 |
| kelly SPX | 9 | 5 | 4 |
| mc C1 10y | 25 | 25 | 0 |
| mc C1 20y | 25 | 25 | 0 |
| mc C1 30y | 25 | 25 | 0 |
| mc C2a 20y | 25 | 25 | 0 |
| mc C2b 20y | 25 | 25 | 0 |
| mc C3 20y | 25 | 23 | 2 |
| mc C4a 20y | 25 | 25 | 0 |
| mc C4b 20y | 25 | 25 | 0 |
| mc C5a 20y | 25 | 25 | 0 |
| mc C5b 20y | 25 | 25 | 0 |
| mc C6 20y | 25 | 8 | 17 |
| mc C7 20y | 25 | 25 | 0 |
| mc E1 20y | 25 | 24 | 1 |
| mc monthly C1 20y | 10 | 10 | 0 |
| mc monthly C3 20y | 10 | 8 | 2 |
| mc monthly C4a 20y | 10 | 10 | 0 |
| hmm | 5 | 3 | 2 |
| model | 4 | 4 | 0 |
| windows NDX 3y | 7 | 7 | 0 |
| windows NDX 5y | 7 | 7 | 0 |
| windows NDX 10y | 7 | 7 | 0 |
| windows NDX 15y | 7 | 7 | 0 |
| windows NDX 20y | 19 | 19 | 0 |
| windows NDX 30y | 7 | 7 | 0 |
| windows SPX 3y | 7 | 7 | 0 |
| windows SPX 5y | 7 | 7 | 0 |
| windows SPX 10y | 7 | 7 | 0 |
| windows SPX 15y | 7 | 7 | 0 |
| windows SPX 20y | 19 | 18 | 1 |
| windows SPX 30y | 7 | 6 | 1 |
| telltale NDX | 6 | 1 | 5 |
| telltale SPX | 6 | 1 | 5 |
| aroon extension windows 5y | 3 | 3 | 0 |
| aroon extension windows 10y | 3 | 3 | 0 |
| aroon extension windows 15y | 3 | 3 | 0 |
| aroon extension windows 20y | 3 | 3 | 0 |
| aroon extension windows 30y | 3 | 3 | 0 |
| aroon extension mc C1 20y | 3 | 3 | 0 |
| aroon extension mc C2a 20y | 3 | 3 | 0 |
| aroon extension mc C2b 20y | 3 | 3 | 0 |
| aroon extension mc E1 20y | 3 | 3 | 0 |
| aroon extension mc C4a 20y | 3 | 3 | 0 |
| aroon extension mc C7 20y | 3 | 3 | 0 |
| calibration (the post's convention) | 24 | 19 | 5 |
| rules alone, to the parity cut | 35 | 31 | 4 |
| rules alone, era_1986_1999 | 7 | 0 | 7 |
| rules alone, era_2000_2026 | 7 | 2 | 5 |
| rules alone, same close | 2 | 0 | 2 |
| portfolio, to the parity cut | 20 | 20 | 0 |

The 63 cells outside, by cause (a cause marked probable was not isolated):

- **The HMM** (19 cells: 17 in C6, 2 in the model's own rows). The stationary share of the crash state is 0.081 here and 0.184 in the legacy (0.151 and 0.309 with the crash entry doubled); the HMM is this study's own Baum-Welch with 8 starts, not hmmlearn, and the likelihood probably has more than one optimum (not checked). C5b stays inside the tolerance on every cell; C6 does not, and its numbers are less certain (the 3x fund: P = 0.06 here, 0.02 in the legacy).
- **The expense ratio before launch** (probable; 17 cells: the Kelly of the S&P 4, the S&P windows 2, the 2x and the mix on C3 and its monthly version 4, the 3x median of E1 1, the slice alone to the cut for the base and LRS_UPRO 4, the same-close OCTA cells 2). The stated ratio is taken off the simulated legs before each fund's launch, 0.84% to 0.95% a year; the legacy took the simulations as built. The S&P 2x growth is 10.2% here and 10.9% in the legacy; LRS_UPRO before tax is 14.1% against 14.8% to the cut. The REARM rules, which hold the 1.2x legs, are inside the tolerance on every cell of the slice alone to the parity cut (four REARM cells of the separate eras are not).
- **The eras run on their own** (12 cells). Each era is a separate run with its own final liquidation (study trend-sleeve/003's tax), and the legacy's `same_year_usd` tax differs; the base slice is 15.5% in 2000 to 2026 against the legacy's 16.0%. The run of an era starts in the rule's off asset (the convention of studies trend-sleeve/003 to trend-sleeve/005, which read the decision on the window's own sessions), so the first sessions of 2000, a day of -12% for UPRO and -21% for TQQQ (2000-01-04, the second session of 2000), is spent in IEF: the base is 17.8% before tax in the separate run against 17.1% in the same period of the whole curve. That convention is declared here and was not changed; that explains the 2000 cells only. For the 1986 to 1999 cells the probable causes are the final liquidation of each era and the expense ratio before launch (UPROSIM less 0.91% a year). None was isolated.
- **The calibration** (5 cells). Each of the five rotation rules is 1.2 to 3.9 points below the post's CAGR (LRS_UPRO is 0.2 above); the cells against the legacy's own rebuild are all inside the tolerance (see the calibration table above).
- **The telltale's final ratios** (10 cells). The ordering is the legacy's (R08 above TAT-NDX200 above the 2x fund above QQQ above the 3x fund) but the magnitudes are not: here R08 ends 32.2 times QQQ against 14.6, TAT-NDX200 7.4 against 5.3 and the 3x fund 0.40 against 0.68. The cause was not isolated. The expense ratio before launch explains only the 3x cell; R08 and TAT-NDX200 are above the legacy (x2.20 and x1.41), so the curve convention (the continuous curve before tax) is the only candidate for them.

| step | cell | legacy | rebuilt | diff |
|---|---|---|---|---|
| kelly SPX | g(2x) formula | 0.1086 | 0.1017 | -0.0069 |
| kelly SPX | g(2x) realised | 0.1086 | 0.1017 | -0.0069 |
| kelly SPX | g(3x) formula | 0.0903 | 0.0828 | -0.0075 |
| kelly SPX | g(3x) realised | 0.0880 | 0.0805 | -0.0075 |
| mc C3 20y | X2_BH P(above the 1x index) | 0.6056 | 0.5438 | -0.0618 |
| mc C3 20y | MIX-50 P(above the 1x index) | 0.6116 | 0.5402 | -0.0714 |
| mc C6 20y | X2_BH P(above the 1x index) | 0.0801 | 0.1521 | +0.0720 |
| mc C6 20y | X2_BH median ratio | - | x1.66 the legacy | - |
| mc C6 20y | X2_BH P(below the capital) | 0.6598 | 0.5147 | -0.1451 |
| mc C6 20y | X3_BH median ratio | - | x3.01 the legacy | - |
| mc C6 20y | X3_BH P(below the capital) | 0.8769 | 0.7697 | -0.1072 |
| mc C6 20y | TAT-NDX200 P(above the 1x index) | 0.1109 | 0.1636 | +0.0527 |
| mc C6 20y | TAT-NDX200 median ratio | - | x1.59 the legacy | - |
| mc C6 20y | TAT-NDX200 P(below the capital) | 0.7605 | 0.6285 | -0.1320 |
| mc C6 20y | R08 median ratio | - | x1.50 the legacy | - |
| mc C6 20y | R08 P(below the capital) | 0.7175 | 0.5847 | -0.1328 |
| mc C6 20y | MIX-50 P(above the 1x index) | 0.2830 | 0.4165 | +0.1335 |
| mc C6 20y | MIX-50 median ratio | - | x1.30 the legacy | - |
| mc C6 20y | MIX-50 P(below the capital) | 0.4364 | 0.2771 | -0.1593 |
| mc C6 20y | MIX-50 median max drawdown | -0.8639 | -0.8281 | +0.0358 |
| mc C6 20y | TAT-SMA200 median ratio | - | x1.23 the legacy | - |
| mc C6 20y | TAT-SMA200 P(below the capital) | 0.6594 | 0.5099 | -0.1495 |
| mc C6 20y | P(R08 above TAT-NDX200) | 0.7378 | 0.6814 | -0.0564 |
| mc E1 20y | X3_BH median ratio | - | x0.83 the legacy | - |
| mc monthly C3 20y | X2_BH P(above the 1x index) | 0.6537 | 0.5963 | -0.0574 |
| mc monthly C3 20y | MIX-50 P(above the 1x index) | 0.6433 | 0.5782 | -0.0651 |
| hmm | stationary share of the crash state | 0.1837 | 0.0810 | -0.1027 |
| hmm | stationary share of the crash state, doubled | 0.3094 | 0.1512 | -0.1582 |
| windows SPX 30y | X2_BH share of windows above the 1x index | 0.7136 | 0.5716 | -0.1420 |
| windows SPX 20y | X3_BH median ratio | - | x0.84 the legacy | - |
| telltale NDX | X2_BH final ratio to the 1x index | - | x0.71 the legacy | - |
| telltale NDX | X3_BH final ratio to the 1x index | - | x0.59 the legacy | - |
| telltale NDX | TAT-NDX200 final ratio to the 1x index | - | x1.41 the legacy | - |
| telltale NDX | R08 final ratio to the 1x index | - | x2.20 the legacy | - |
| telltale NDX | TAT-SMA200 final ratio to the 1x index | - | x1.64 the legacy | - |
| telltale SPX | X2_BH final ratio to the 1x index | - | x0.48 the legacy | - |
| telltale SPX | X3_BH final ratio to the 1x index | - | x0.42 the legacy | - |
| telltale SPX | TAT-NDX200 final ratio to the 1x index | - | x3.34 the legacy | - |
| telltale SPX | R08 final ratio to the 1x index | - | x5.70 the legacy | - |
| telltale SPX | TAT-SMA200 final ratio to the 1x index | - | x3.34 the legacy | - |
| calibration (the post's convention) | QUAD_K2 CAGR against the post's number | 0.3106 | 0.2984 | -0.0122 |
| calibration (the post's convention) | REARM_T35D60 CAGR against the post's number | 0.3666 | 0.3272 | -0.0394 |
| calibration (the post's convention) | REARM_T20D120 CAGR against the post's number | 0.3901 | 0.3583 | -0.0318 |
| calibration (the post's convention) | OCTA_K6_QLD CAGR against the post's number | 0.3205 | 0.3017 | -0.0188 |
| calibration (the post's convention) | OCTA_K6_TQQQ CAGR against the post's number | 0.4026 | 0.3774 | -0.0252 |
| rules alone, to the parity cut | OURS CAGR after tax | 0.1603 | 0.1550 | -0.0053 |
| rules alone, to the parity cut | LRS_UPRO CAGR after tax | 0.1299 | 0.1219 | -0.0080 |
| rules alone, to the parity cut | LRS_UPRO CAGR after tax, sale deferred | 0.1299 | 0.1237 | -0.0062 |
| rules alone, to the parity cut | LRS_UPRO CAGR before tax | 0.1484 | 0.1407 | -0.0077 |
| rules alone, era_1986_1999 | OURS CAGR after tax | 0.1609 | 0.1500 | -0.0109 |
| rules alone, era_2000_2026 | OURS CAGR after tax | 0.1600 | 0.1546 | -0.0054 |
| rules alone, era_1986_1999 | LRS_UPRO CAGR after tax | 0.1675 | 0.1548 | -0.0127 |
| rules alone, era_2000_2026 | LRS_UPRO CAGR after tax | 0.1108 | 0.0976 | -0.0132 |
| rules alone, era_1986_1999 | QUAD_K2 CAGR after tax | 0.4116 | 0.3946 | -0.0170 |
| rules alone, era_2000_2026 | QUAD_K2 CAGR after tax | 0.1418 | 0.1329 | -0.0089 |
| rules alone, era_1986_1999 | REARM_T35D60 CAGR after tax | 0.4106 | 0.4006 | -0.0100 |
| rules alone, era_2000_2026 | REARM_T35D60 CAGR after tax | 0.1604 | 0.1482 | -0.0122 |
| rules alone, era_1986_1999 | REARM_T20D120 CAGR after tax | 0.4157 | 0.4054 | -0.0103 |
| rules alone, era_2000_2026 | REARM_T20D120 CAGR after tax | 0.1785 | 0.1661 | -0.0124 |
| rules alone, era_1986_1999 | OCTA_K6_QLD CAGR after tax | 0.3004 | 0.2882 | -0.0122 |
| rules alone, era_1986_1999 | OCTA_K6_TQQQ CAGR after tax | 0.3385 | 0.3244 | -0.0141 |
| rules alone, same close | OCTA_K6_QLD CAGR before tax at delay 0 | 0.2749 | 0.2679 | -0.0070 |
| rules alone, same close | OCTA_K6_TQQQ CAGR before tax at delay 0 | 0.3475 | 0.3379 | -0.0096 |

Differences of method, none of which changes a verdict:

- **The AR(1) filter of QUAD_K2 uses 29 pairs, not 31.** `meta.yaml` (frozen before the first run) registers `ar1_signal(QLD, 31)`; the legacy's formula reads a window of 30 returns, which is 29 pairs, and the code reproduces the legacy's states with 29 (31 diverges; the test compares the two on a synthetic path). The docstring of `oq_tools.signals.trend.ar1` says "pass n+1" and is wrong (29 pairs is `ar1_signal(px, 29)`); `tools/` is not touched here.
- **The rearm gate reads the state from the first session with every vote ready.** The first rebuild fed it the 249 warm-up sessions of Quad K2 as off, which opened a false window of the 1.2x TQQQ in early 1987 that the legacy's gate, which ignored its undefined days, does not have; the independent validation found it. After the fix (a test, and `rearm_state` as documented in `oq_tools.signals.rearm`) the REARM calibration cells equal the legacy's (32.7% and 35.8%) and every REARM cell of the slice alone to the parity cut is inside the tolerance (four REARM cells of the separate eras are not). The era of 1986 to 1999 falls from +27.7 and +27.9 points to +25.1 and +25.5 for the two REARM; MAIN, the portfolio and H11 do not change, because the false window is in 1987.
- **The engine caps the tax due at the wealth and floors the account at zero.** The first full run found a few paths of AROON_X3 in which a year's realised gain left more tax due than the wealth left after a crash (a negative account: 2, 4 and 5 of the 10,000 paths of C1 at 10, 20 and 30 years); the pro rata sale now cannot sell more than the position and the liquidated wealth is floored at 0. The fix (`4c2468e`, with its test) came before the committed results; it affects the extreme tail of the 3x strategies only, where the account is below the capital and below the benchmark either way.
- **Four workers.** Eight processes at 1,000 paths a chunk exceed the 10 GB the run is limited to in the parametric scenarios; the numbers do not depend on the number of workers (checked).
- **The Aroon reads the total return of the 1x fund**, as in study trend-sleeve/005; the legacy read its own series.
- **The tax is the 15% of study trend-sleeve/003 for the slice and the portfolio**, and the horizon part reports before-tax curves for the telltale.
- **The engine identity is checked on a 3-year window.** `meta.yaml` registers the full STAND window; the run compares the liquidated CAGR of TAT-NDX200 from the engine and from study trend-sleeve/003's curve on one 3-year window of the Nasdaq path (the table below), and the independent validation compared the before-tax NAV with `oq_tools.core.sim.simulate` (equal but for the 5 bps of entry).

## Identities

| identity | this study | cited | abs diff |
|---|---|---|---|
| S_base_is_017: cagr | 0.150000 | 0.150000 | 0.00e+00 |
| FINAL_base_is_015: cagr | 0.135557 | 0.135557 | 0.00e+00 |
| FINAL_base_is_015: mdd | -0.404712 | -0.404712 | 1.67e-16 |
| engine_is_simulator | -0.102708 | -0.102791 | 8.28e-05 |
| weights_sum | 0.0 | 0 | 0.00e+00 |
| no_look_ahead | 0 | 0 | 0 |
| mc_reproducible | 0.0 | 0 | 0.00e+00 |

| study | key | value | source |
|---|---|---|---|
| d015 | final_cagr | 0.1356 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.cagr |
| d015 | final_mdd | -0.4047 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.FINAL.headline_net.max_drawdown |
| d015 | spy_cagr | 0.0811 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.cagr |
| d015 | spy_mdd | -0.5514 | studies/portfolio/000-return-stacking-final-portfolio/results/summary.json#portfolio.SPY.headline_net.max_drawdown |

## Conclusion / what I'd run

The base slice (SMA200 ±2% on SPYSIM into UPRO, IEF while off) stays. The evidence for a leveraged Nasdaq sleeve is a history with two crashes that the trend rules cut but did not avoid; the simulations that take the same rules into other histories give a probability near one half, a deeper drawdown and a result that depends on whether trends last a year. If a Nasdaq rule is monitored, it is R08 (QQQ SMA200 ±2% with the 1x fund while stretched), in a shadow account, with the rule that it replaces the base only at P of 0.95, the four gates and a drawdown within 2 points. Holding the 3x fund for decades is what the Kelly arithmetic argues against (k* = 2.1, so the 3x fund grows less than the 1x), and the 2x leg is the one with the best growth; QLD is that leg, and its edge over QQQ is real in the simulations (P = 0.63 after 20 years in C1) but not in the 20-year windows (28%).

## Caveats

- **In-sample on one history.** The Nasdaq sample has 40 years, two crashes and 2.0 independent 20-year windows, so every historical P is close to a statement about two periods; the Monte Carlo resamples the same 40 years.
- **The simulations are not independent of the sample.** C1 to C4 resample the same days (C4 shifts the mean), C5a and C5b fit a model to them, and C6 doubles an entry probability of a fitted chain; the scenarios do not test a regime absent from the sample, except through C4 and C6.
- **The HMM is this study's own.** C6 is outside the legacy's tolerance on 17 of 25 cells; its numbers are an order of magnitude, not a result.
- **The p-value of the deflated Sharpe at the family's n is 1.000 for every candidate and the power of the gates is 0.0**: the gates reject a candidate; they cannot confirm one. The PBO of 0.85 reads 9 columns, not the 22 trials.
- **The rotation rules at delay 1.** The rules were published at delay 0; at the base execution they lose most of their edge, and OCTA more than the others (H10). The same-close fill that the published numbers assume is not what a real account gets.
- **Simulated before launch.** QLD before 2006, UPRO before 2009 and TQQQ before 2010 are simulations less a stated expense ratio; the swap financing is not published. The 3x fund held shows a -100% drawdown in the simulation, which the real fund has not had.
- **The tax is a model**: 15% of each year's realised gain in USD with the final liquidation; Law 14,754 taxes the gain in BRL and the PTAX is not in the database. Losses are not carried forward.
- **Fund due diligence (Rule 6).** The funds the study keeps are the base slice's (UPRO, IEF) and the rest of study portfolio/000's final portfolio (RSST, JPFP, GDE), read on 2026-12-09 for studies portfolio/000 and trend-sleeve/001 (the same day) and cited here with the date of each figure; figures older than a month are marked. Study portfolio/000's search of 2026-12-09 found no net-assets figure younger than a month for RSST and GDE; for UPRO the ProShares page shows US$4.63B with no as-of date (study trend-sleeve/001).

| Fund | Role | Expense ratio | Size | Source | Risks and notes |
|---|---|---|---|---|---|
| UPRO | the "on" asset of the base slice | 0.88% net (waiver through 2027-09-30; the study deducts 0.91% before launch) | US$4.63B (the ProShares page, no as-of date; NAV of 2026-12-08); US$5.45B on 2026-09-18 (aggregator, older than a month) | [ProShares UPRO page](https://www.proshares.com/our-etfs/leveraged-and-inverse/upro), read 2026-12-09 (study trend-sleeve/001) | 3x the daily S&P 500 return: other holding periods differ materially; the swap financing is not published; it needs the leveraged-ETF permission |
| IEF | the "off" asset of the base slice | 0.15% | US$44.97B on 2026-12-08 | [iShares IEF page](https://www.ishares.com/us/products/239456/ishares-7-10-year-treasury-bond-etf), read 2026-12-09 (study trend-sleeve/001) | effective duration 6.92 years on 2026-12-07; no notice of an index, manager or fee change on 2026-12-09 |
| RSST | 30% of the final portfolio | 0.99% | US$528.93M, trailing returns as of 2026-09-09 (older than a month) | [Yahoo Finance quote](https://finance.yahoo.com/quote/RSST/), read 2026-12-09 (study portfolio/000) | young fund (2023-09-05); the listings disagree on its size; trend futures drag in equity rallies |
| JPFP | 15% of the final portfolio | 0.59% | US$142M on 2026-12-01 (aggregator) | [stockanalysis.com](https://stockanalysis.com/etf/jpfp/), read 2026-12-09 (study portfolio/000) | five months of history, so every backtest number models it as RSST |
| GDE | 35% of the final portfolio | 0.20% | US$495.95M on 2026-06-30 (the issuer's fact sheet), older than a month | [WisdomTree GDE page](https://www.wisdomtree.com/investments/etfs/capital-efficient/gde), read 2026-12-09 (study portfolio/000) | real drawdowns of -30.8% (2022) and -16.0% (2026) on monthly closes; gold futures add leverage |

- **No due diligence of the other tickers.** SPY (the signal and a control), QQQ, QLD, TQQQ, SSO and ZROZ appear only as tested legs or as the signal's underlying; none is recommended or kept, and a fund that becomes a shadow gets its due diligence first.
- **Not rebuilt**: the legacy loop's 25 rules, the Brazilian tax in BRL, the real-fund (not simulated) forward tracking of any candidate, and the broker practicalities (the leveraged-ETF permission, the margin).

## Reproduce

```
uv run python studies/trend-sleeve/006-nasdaq-sleeve-horizon/src/run.py            # about ten minutes with 4 workers; writes results/ and assets/
uv run python studies/trend-sleeve/006-nasdaq-sleeve-horizon/src/run.py --tables   # the tables again from results/summary.json
uv run pytest studies/trend-sleeve/006-nasdaq-sleeve-horizon/tests
```

The Monte Carlo needs up to 10 GB: run it inside `systemd-run --user --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0`. The run reads the market store (`oq_data.store`) and the registered `meta.yaml`; it loads the code of studies return-stacking/004, portfolio/000, trend-sleeve/001, trend-sleeve/002, trend-sleeve/003, trend-sleeve/004 and trend-sleeve/005 from their files (never edited), reads the numbers it cites from their `summary.json`, takes the signals from `oq_tools.signals` and the paired bootstrap from `oq_tools.validation`. Nothing is written to the database. The figures are `assets/fig01` to `fig07`, the tables `results/tables.md`.


## References

- Kelly, J. L. (1956), "A new interpretation of information rate"; Thorp, E. O., on the Kelly criterion and leverage.
- Politis, D. and Romano, J. (1994), the stationary bootstrap; Bailey, D. and Lopez de Prado, M., the probability of backtest overfitting and the deflated Sharpe ratio.
- The r/LETFs post whose published numbers the calibration compares with, as cited by the legacy study `etf/sleeve-vs-letf-rotation` (its author is not named here).
- Studies foundation/002, return-stacking/004, portfolio/000, trend-sleeve/001, trend-sleeve/002, trend-sleeve/003, trend-sleeve/004 and trend-sleeve/005 of this repository; the legacy studies `etf/ndx-letf-horizon`, `etf/sleeve-vs-letf-rotation` and `etf/ndx-letf-loop`.

<!-- validation: 2 rounds, both keep-draft. Round 1: the REARM gate read the Quad K2 warm-up as off (false 1.2x TQQQ window in 1987), fixed in 2b4484f. Round 2: sentences of Decision and Conclusion and some labels overstated the evidence (QLD and Kelly, "every 30-year window", the parity tolerance, the DSR wording, the figure 6 subtitle, the account of the benchmark), fixed after the round with no third round. -->
