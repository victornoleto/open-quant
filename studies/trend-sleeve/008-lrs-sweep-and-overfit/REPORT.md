---
title: "Leveraged rotation, swept and counted: the SPY average is the better signal mostly before 2000, the best of 5,280 is a lucky pick, and the five-leg portfolio dies in the deflated Sharpe"
slug: trend-sleeve/008-lrs-sweep-and-overfit
date: 2026-12-10
status: draft
language: en
origin_post:
  - url: https://www.reddit.com/r/LETFs/comments/1ouf2ml/leveraged_rotation_strategy_lrs_parameter/
    id: 1ouf2ml
    date: 2025-11-11
  - url: https://www.reddit.com/r/LETFs/comments/1p1l1sa/qqq_x_spy_in_leveraged_rotation_strategy/
    id: 1p1l1sa
    date: 2025-11-19
  - url: https://www.reddit.com/r/LETFs/comments/1p4t114/the_best_optimization_for_leveraged_rotation/
    id: 1p4t114
    date: 2025-11-23
series: trend-sleeve
asset_class: [us-equity, letf, gold, treasuries]
topics: [moving-average, tolerance, overfitting, pbo, deflated-sharpe, signal-choice, leveraged-etf]
related: [trend-sleeve/000-sma200-band-overfit, foundation/002-relative-equity-vs-benchmark]
---

# Leveraged rotation, swept and counted: the SPY average is the better signal mostly before 2000, the best of 5,280 is a lucky pick, and the five-leg portfolio dies in the deflated Sharpe

**TL;DR**

- **The SPY average is the better signal over the whole window, by a small margin that is mostly pre-2000.** Over the 1,320 paired settings with QQQ as the held index, the SPY signal has the higher Sharpe in 68.7% (67.2% with SPY held), with a median gap of +0.021. At the post's own point (EMA125 5%, Gold25, 3x) SPY → QQQ has a Sharpe of 0.63 against 0.47 for QQQ → QQQ and 0.54 for SPY → SPY. H2 passes as registered, but split at 2000 the QQQ-held edge is 78.5% of pairs in 1987-99 and 45.1% in 2000-26 (median gap −0.006).
- **The sweep is overfit.** The probability of backtest overfitting over the 5,280 settings is 0.59 (16 blocks); the Sharpe ranks of 1987-1999 and 2000-2026 are uncorrelated (Spearman −0.06); and the author's own "ranking until 2010" check correlates 0.94 with the full ranking only because the two overlap, against 0.15 when it is set against windows that start in 2010. No setting is shown to beat the plain SMA200 once the search is paid for (Reality Check p 0.41 to 0.72). H4 passes. Parity with the posts is partial (H1 fails): buy and hold SPY matches to 0.02 points, the six #84 rules are within 1.3 points of CAGR, and the #92 SPY anchor is 5.2 points off in drawdown.
- **The author's score does not crown his own winner here, and the tolerance cuts the switches (H5).** Rebuilt on 237 rolling windows of whole calendar years from 1970, EMA125 5% 2x Gold75 ranks 38th of 1,320 (bar: top 10; H3 fails; the score is a reconstruction, his query is lost). SMA200 0% 3x Gold0 switches 5.7 times a year and EMA125 5% 0.74 (the post: 322 and 42 trades in 55 years; here 324 and 42 in 56.9 years); tripling the cost to 15 bps a side takes 0.15 points of CAGR off the post's winner and 0.64 off SMA200 0% (bar: 1.0, so H6 fails on its second half).
- **EQ5_3x dies in the deflated Sharpe, as in the legacy, but the rebuild is weaker.** With financing in the funds and 15% tax it makes 19.8% a year (legacy: 26.75%; H7's 3-point bar fails), and its DSR p-value with the family's 1,608,152 trials is 0.68 (legacy: 0.226 with 873,221). It passes four of the five required gates and fails the DSR; none of the seven anchors passes (H8 passes). The expected power of the gates at that n is 0.0, so the fail is close to guaranteed and reads as "no evidence", not as proof of no edge.

## Why

Three posts by the author on r/LETFs, 12 days apart (2025-11-11, 2025-11-19, 2025-11-23), study one rule: hold a 2x or 3x leveraged fund while the index closes above its simple or exponential moving average by a tolerance, and otherwise hold a mix of gold and T-bills. Post #92 swept the settings and published two winners; post #84 noticed that the SPY average works as a signal for leveraged QQQ; post #83 ranked 960 combinations over about 230 rolling windows with a score of his own, picked EMA125 5% 3x Gold0 for his own use, and was told by a reader that he had probably overfit. This study puts the sweep, the signal choice, the score and the overfit question on one engine, counts the whole search, and ends where the legacy ended: a five-leg portfolio (EQ5_3x) judged by the deflated Sharpe ratio with the family's trials in the ledger.

## Data & method

- **Data.** `oq_data.store` through `load_prices`: total-return series, simulated before inception (`SPYSIM`, `QQQSIM`, `IWMSIM`, `XLKSIM`, `GLDSIM`, the 2x and 3x funds `SSOSIM`, `UPROSIM`, `QLDSIM`, `TQQQSIM`, `TECLSIM`, `ZROZSIM`, `IEFSIM`, `CASHX`). No sync was needed. The main window runs from 1987-03-11 (the first session with 300 sessions of QQQSIM behind it) to 2026-11-27: 10,006 sessions, 39.7 years. The 1970 window (SPY → SPY, the post #83 window) starts on 1970-01-02.
- **The grid, 5,280 cells.** Signal (SPY or QQQ index) × held index (SPY or QQQ) × SMA or EMA × 11 lookbacks (50 to 300) × 6 symmetric tolerances (0 to 5%) × 2x or 3x × 5 gold shares of the exit (0 to 100%, the rest in T-bills, rebalanced daily while out). The held fund is `SSOSIM`/`UPROSIM` (SPY 2x/3x) or `QLDSIM`/`TQQQSIM` (QQQ 2x/3x): the reference site's leverage formula with financing, like study trend-sleeve/000. The state of every tolerance comes from `oq_tools.signals.band_grid` in one matrix per (signal, average, lookback); the rest is array arithmetic, never a backtest per cell.
- **Execution.** Decide at the close of t, trade at the close of t+1, the new position earns from t+2 (D+1); same close (D+0) and one more session (D+2) are robustness. Cost: 5 bps a side on the value traded; a switch trades the fund (one side) and the gold sleeve (its share of a side), so it pays 5 bps × (1 + gold). No tax in the grid; a 15% tax run (Law 14,754 in dollars, average cost, paid the next January) is a robustness line.
- **Honest n.** 5,280 grid cells + 8 EQ configurations + 1 selection rule = 5,289, plus two legacy rows that are not rebuilt (the posts' own searches, 2,560; the legacy `etf/lrs` phases, 530,693), so the family `leveraged-sleeve-signal` stands at 1,608,152 trials when this study's DSR is read (1,683,734 for the program). The expected power of the five required gates at that n is 0.0 (the table has no cell at or above 1,608,152; its n = 100,000 cell is 0.0, a floor of the table, so read it as "close to zero" and not as an exact zero).
- **Anchors.** The settings the posts discuss: #92 SPY (EMA125 5% 2x Gold0) and QQQ (EMA75 1% 2x Gold100); #83 winner (EMA125 5% 2x Gold75), pick (EMA125 5% 3x Gold0) and the Gayed rule (SMA200 0% 3x Gold0) with the comment's 4% version; #84 (SPY → QQQ, EMA125 5% 3x Gold25).

![Growth of 1 for the anchors against buy and hold, 1987-2026](assets/fig01-anchors-growth.png)

## Registered hypotheses

Bars were written in `meta.yaml` before any run (commit `3a17a12`).

| H | Claim and bar | Measured | Result |
|---|---|---|---|
| H1 | Parity with #92: both anchors within 0.3 points of CAGR and 2 of drawdown | SPY anchor +0.68 / −5.18 points; QQQ anchor −1.70 / −2.01 | fails |
| H2 | SPY signal wins on Sharpe in ≥ 50% of the 1,320 QQQ-asset pairs, and at the #84 point beats both others | 68.7%; 0.63 against 0.47 and 0.54 | passes |
| H3 | The #83 winner is in the top 10 of the rebuilt score | rank 38 of 1,320 | fails |
| H4 | PBO ≥ 0.5, era Spearman < 0.5, honest "until 2010" Spearman below the post's | 0.595; −0.062; 0.148 against 0.941 | passes |
| H5 | SMA200 0% switches ≥ 4 a year, EMA125 5% ≤ 1 | 5.69 and 0.74 | passes |
| H6 | Cost 3x: winner loses < 1.0 point of CAGR, SMA200 0% loses ≥ 1.0 | 0.15 and 0.64 points | fails |
| H7 | EQ5_3x within 3 points of 26.75% and DSR p ≥ 0.05 | 19.76% (−6.99 points); p 0.677 | fails (CAGR bar); the DSR half holds |
| H8 | No anchor and not EQ5_3x pass the five required gates | 0 of 8 pass | passes |

## Parity with the three posts

Buy and hold SPY from 1995-01-03 to 2025-11-10 gives 11.18% and −55.14% against the post's 11.16% and −55.15%: the data match. Buy and hold QQQ gives 15.17% and −82.97% against 15.80% and −82.97%: the drawdown matches and the CAGR is 0.63 points lower, so the site's QQQ series differs a little from `QQQSIM`.

The leveraged rules were run the way the posts ran them: same close (D+0), no trading cost, the post's fixed drag of 0.87% a year on the leveraged fund and 0.20% × the gold share while out. Variant A (registered before the run) holds `<index>SIM?L=<lev>&E=0` minus that drag; B holds the grid's own funds with no drag; C holds `SIM?L=<lev>` with the default fund fee plus the drag (counting the fee twice); D is a diagnostic that was not registered and gives the position of a session the state of that same close (earning on the signal day). D overshoots everything (21.6% and 65.6% on the two #92 anchors, 48.9% on SMA200 0%), so the site's delay 0 is not that reading.

| post | rule | variant | CAGR post | CAGR here | gap pp | MDD post | MDD here | gap pp  |
|---|---|---|---|---|---|---|---|---|
| #92 | SPY EMA125 5% 2x Gold0 | A | 17.82% | 18.50% | +0.68 | -33.04% | -38.22% | -5.18 |
| #92 | SPY EMA125 5% 2x Gold0 | B | 17.82% | 18.63% | +0.81 | -33.04% | -37.18% | -4.14 |
| #92 | SPY EMA125 5% 2x Gold0 | C | 17.82% | 18.05% | +0.23 | -33.04% | -38.44% | -5.40 |
| #92 | SPY EMA125 5% 2x Gold0 | D | 17.82% | 21.62% | +3.80 | -33.04% | -28.32% | +4.72 |
| #92 | QQQ EMA75 1% 2x Gold100 | A | 24.69% | 22.99% | -1.70 | -56.27% | -58.28% | -2.01 |
| #92 | QQQ EMA75 1% 2x Gold100 | B | 24.69% | 23.39% | -1.30 | -56.27% | -57.99% | -1.72 |
| #92 | QQQ EMA75 1% 2x Gold100 | C | 24.69% | 22.55% | -2.14 | -56.27% | -58.44% | -2.17 |
| #92 | QQQ EMA75 1% 2x Gold100 | D | 24.69% | 65.57% | +40.88 | -56.27% | -33.50% | +22.77 |
| #84 | SPY 2x EMA125 5% Gold25 | A | 18.24% | 19.01% | +0.77 | -34.68% | -37.59% | -2.91 |
| #84 | SPY 2x EMA125 5% Gold25 | C | 18.24% | 18.56% | +0.32 | -34.68% | -37.82% | -3.14 |
| #84 | SPY 3x EMA125 5% Gold25 | A | 23.71% | 24.91% | +1.20 | -52.53% | -52.36% | +0.17 |
| #84 | SPY 3x EMA125 5% Gold25 | C | 23.71% | 23.96% | +0.25 | -52.53% | -52.70% | -0.17 |
| #84 | QQQ 2x EMA125 5% Gold25 | A | 16.66% | 17.34% | +0.68 | -85.49% | -88.03% | -2.54 |
| #84 | QQQ 2x EMA125 5% Gold25 | C | 16.66% | 16.92% | +0.26 | -85.49% | -88.06% | -2.57 |
| #84 | QQQ 3x EMA125 5% Gold25 | A | 17.98% | 19.24% | +1.26 | -95.51% | -96.87% | -1.36 |
| #84 | QQQ 3x EMA125 5% Gold25 | C | 17.98% | 18.37% | +0.39 | -95.51% | -97.01% | -1.50 |
| #84 | SPY -> QQQ 2x EMA125 5% Gold25 | A | 28.93% | 28.70% | -0.23 | -64.32% | -64.22% | +0.10 |
| #84 | SPY -> QQQ 2x EMA125 5% Gold25 | C | 28.93% | 28.21% | -0.72 | -64.32% | -64.32% | +0.00 |
| #84 | SPY -> QQQ 3x EMA125 5% Gold25 | A | 36.44% | 36.20% | -0.24 | -83.66% | -83.57% | +0.09 |
| #84 | SPY -> QQQ 3x EMA125 5% Gold25 | C | 36.44% | 35.17% | -1.27 | -83.66% | -83.66% | +0.00 |
| #83 | SPY SMA200 0% 3x Gold0 | A | 16.13% | 17.00% | +0.87 | -71.51% | -71.16% | +0.35 |
| #83 | SPY SMA200 0% 3x Gold0 | C | 16.13% | 16.13% | -0.00 | -71.51% | -71.51% | +0.00 |
| #83 | SPY SMA200 0% 3x Gold0 | D | 16.13% | 48.89% | +32.76 | -71.51% | -37.72% | +33.79 |
| #83 | SPY EMA125 5% 3x Gold0 | A | 17.19% | 19.43% | +2.24 | -57.88% | -60.30% | -2.42 |
| #83 | SPY EMA125 5% 3x Gold0 | C | 17.19% | 18.51% | +1.32 | -57.88% | -61.88% | -4.00 |
| #83 | SPY EMA125 5% 3x Gold0 | D | 17.19% | 23.99% | +6.80 | -57.88% | -47.57% | +10.31 |

- **#92 (H1 fails).** The SPY anchor makes 18.50% here against 17.82% and the drawdown is −38.2% against −33.0%; the QQQ anchor 22.99% against 24.69%, −58.3% against −56.3%. B and C move the CAGR by less than a point. They do not close the SPY anchor's drawdown gap (−4.1 with B, −5.4 with C); for the QQQ anchor B brings it to −1.7, inside the 2-point bar.
- **#84.** The two SPY → QQQ rules match within 0.25 points of CAGR, 0.1 of drawdown and 0.01 of Sharpe (0.79 and 0.79 for the 3x rule). The four single-index rules are 0.7 to 1.3 points high in CAGR and two drawdowns are 2.5 to 2.9 points deeper.
- **#83.** SMA200 0% 3x Gold0 comes within 0.9 points of CAGR, 0.4 of drawdown and 0.02 of Sharpe, and counts 321 switches against 322 trades. EMA125 5% 3x Gold0 is 2.2 points high and 2.4 deeper, 39 switches against 42. The winner makes 17.5 times the final wealth of buy and hold from 1970 (post: 12 times) with a drawdown 2.4 points shallower than SPY (post: 12.8).

The shapes and the ranking of the rules reproduce. Variant C, which counts the fund fee twice, is closer than the registered A in CAGR for 7 of the 10 rules (it reproduces the #83 SMA200 rule to 0.00 points of CAGR and drawdown), so part of the gap is the fund model (the site's formula with financing here, a fixed drag there; see "What changed"). The drawdown gap of the #92 SPY anchor (−5.2 points with A, −5.4 with C) is not explained by any variant. H1 is judged on A, as registered.

## The sweep

| pair | rule | Sharpe | CAGR | MDD | switches/yr |
|---|---|---|---|---|---|
| SPY->SPY | EMA75 5% 2x Gold100 | 0.57 | 15.5% | -49.1% | 1.0 |
| SPY->SPY | EMA75 5% 2x Gold75 | 0.57 | 15.2% | -47.4% | 1.0 |
| SPY->SPY | EMA125 5% 2x Gold100 | 0.57 | 15.8% | -66.5% | 0.7 |
| SPY->SPY | EMA125 5% 2x Gold75 | 0.57 | 15.6% | -65.6% | 0.7 |
| SPY->SPY | EMA75 5% 2x Gold50 | 0.57 | 14.8% | -45.7% | 1.0 |
| SPY->QQQ | EMA125 5% 2x Gold100 | 0.65 | 22.7% | -67.3% | 0.7 |
| SPY->QQQ | EMA125 5% 2x Gold75 | 0.64 | 22.5% | -66.6% | 0.7 |
| SPY->QQQ | EMA125 5% 3x Gold100 | 0.64 | 26.1% | -85.2% | 0.7 |
| SPY->QQQ | EMA125 5% 2x Gold50 | 0.64 | 22.1% | -65.9% | 0.7 |
| SPY->QQQ | EMA125 5% 3x Gold75 | 0.64 | 25.8% | -84.9% | 0.7 |
| QQQ->SPY | SMA275 5% 2x Gold100 | 0.53 | 15.2% | -61.6% | 0.9 |
| QQQ->SPY | SMA250 5% 2x Gold100 | 0.53 | 15.1% | -61.0% | 0.9 |
| QQQ->SPY | SMA250 5% 2x Gold75 | 0.53 | 14.9% | -60.2% | 0.9 |
| QQQ->SPY | SMA300 5% 2x Gold100 | 0.53 | 15.2% | -60.1% | 0.8 |
| QQQ->SPY | SMA275 5% 2x Gold75 | 0.53 | 14.8% | -60.9% | 0.9 |
| QQQ->QQQ | EMA225 0% 3x Gold100 | 0.60 | 23.1% | -80.7% | 6.0 |
| QQQ->QQQ | EMA225 0% 3x Gold75 | 0.60 | 23.0% | -80.2% | 6.0 |
| QQQ->QQQ | EMA225 0% 2x Gold75 | 0.60 | 20.4% | -61.3% | 6.0 |
| QQQ->QQQ | EMA225 0% 2x Gold100 | 0.60 | 20.5% | -62.3% | 6.0 |
| QQQ->QQQ | EMA225 0% 2x Gold50 | 0.60 | 20.3% | -60.3% | 6.0 |

Median over the cells of each pair, main window (Sharpe is in excess of T-bills; buy and hold SPY: Sharpe 0.48, CAGR 10.7%, drawdown −55.1%; buy and hold QQQ: 0.51, 13.8%, −83.0%):

| Pair (signal → held) | Median Sharpe | Median CAGR | Cells above buy and hold on Sharpe | Cells above on CAGR and drawdown |
|---|---:|---:|---:|---:|
| SPY → SPY | 0.46 | 12.9% | 35.3% | 2.7% |
| SPY → QQQ | 0.55 | 18.7% | 74.8% | 35.7% |
| QQQ → SPY | 0.43 | 11.7% | 6.6% | 4.2% |
| QQQ → QQQ | 0.52 | 17.1% | 59.8% | 42.0% |

- **Most of the grid is not a free lunch on SPY.** In SPY → SPY only 2.7% of the cells beat SPY on both CAGR and drawdown, the claim in the TL;DR of post #92; the best Sharpe is 0.57 (EMA75 5% 2x Gold100, 15.5%, −49.1%, 1.0 switch a year), 0.09 above buy and hold.
- **Leverage and gold are small levers on Sharpe, big ones on drawdown.** In SPY → SPY the median Sharpe is 0.463 at 2x and 0.456 at 3x while the median drawdown goes from −63.8% to −81.9%; gold from 0 to 100% of the exit moves the median Sharpe from 0.449 to 0.467 and the median drawdown from −70.7% to −73.3%.
- **The tolerance trades less.** In SPY → SPY the median switches a year fall from 7.7 (0%) to 0.7 (5%) while the median Sharpe goes from 0.41 to 0.49; in QQQ → QQQ the switches go from 7.4 to 1.5 and the Sharpe stays at 0.51-0.53.
- **For SPY → SPY, lookbacks below 100 are worse and 150 to 300 are on a flat shelf** (median Sharpe 0.34 at 50, 0.47 to 0.49 from 150 to 300).

| pair | tolerance | median Sharpe | median CAGR | median switches/yr |
|---|---|---|---|---|
| SPY->SPY | 0% | 0.41 | 11.1% | 7.7 |
| SPY->SPY | 1% | 0.43 | 11.9% | 3.3 |
| SPY->SPY | 2% | 0.44 | 12.1% | 2.0 |
| SPY->SPY | 3% | 0.48 | 13.6% | 1.1 |
| SPY->SPY | 4% | 0.49 | 13.8% | 0.9 |
| SPY->SPY | 5% | 0.49 | 14.1% | 0.7 |
| SPY->QQQ | 0% | 0.53 | 17.5% | 7.7 |
| SPY->QQQ | 1% | 0.55 | 18.5% | 3.3 |
| SPY->QQQ | 2% | 0.53 | 17.7% | 2.0 |
| SPY->QQQ | 3% | 0.56 | 19.1% | 1.1 |
| SPY->QQQ | 4% | 0.56 | 19.3% | 0.9 |
| SPY->QQQ | 5% | 0.57 | 19.5% | 0.7 |
| QQQ->SPY | 0% | 0.43 | 11.8% | 7.4 |
| QQQ->SPY | 1% | 0.43 | 12.0% | 3.7 |
| QQQ->SPY | 2% | 0.42 | 11.7% | 2.6 |
| QQQ->SPY | 3% | 0.41 | 11.3% | 2.0 |
| QQQ->SPY | 4% | 0.43 | 11.8% | 1.7 |
| QQQ->SPY | 5% | 0.45 | 12.5% | 1.5 |
| QQQ->QQQ | 0% | 0.52 | 16.9% | 7.4 |
| QQQ->QQQ | 1% | 0.52 | 17.7% | 3.7 |
| QQQ->QQQ | 2% | 0.52 | 16.8% | 2.6 |
| QQQ->QQQ | 3% | 0.51 | 16.5% | 2.0 |
| QQQ->QQQ | 4% | 0.52 | 17.4% | 1.7 |
| QQQ->QQQ | 5% | 0.53 | 17.4% | 1.5 |

![CAGR by lookback and tolerance for SPY → SPY 3x Gold0 with the EMA](assets/fig02-heatmap-lookback-tolerance.png)

![Switches a year by tolerance](assets/fig09-switches-by-tolerance.png)

The anchors on the main window (before tax, D+1, 5 bps), with their Sharpe rank among the 5,280 cells:

| Anchor | Sharpe | CAGR | Max drawdown | Switches a year | Sharpe 1987-99 / 2000-26 | Rank of 5,280 |
|---|---:|---:|---:|---:|---|---:|
| #92 SPY, EMA125 5% 2x Gold0 | 0.54 | 14.5% | −62.9% | 0.73 | 0.49 / 0.58 | 1,127 |
| #92 QQQ, EMA75 1% 2x Gold100 | 0.52 | 16.3% | −80.2% | 6.87 | 0.72 / 0.41 | 1,756 |
| #83 winner, EMA125 5% 2x Gold75 | 0.57 | 15.6% | −65.6% | 0.73 | 0.45 / 0.64 | 473 |
| #83 pick, EMA125 5% 3x Gold0 | 0.53 | 17.0% | −81.8% | 0.73 | 0.48 / 0.57 | 1,330 |
| #84, SPY → QQQ EMA125 5% 3x Gold25 | 0.63 | 25.1% | −84.3% | 0.73 | 0.73 / 0.58 | 12 |
| Gayed, SMA200 0% 3x Gold0 | 0.42 | 12.0% | −80.0% | 5.97 | 0.41 / 0.43 | 4,163 |
| Comment, SMA200 4% 3x Gold0 | 0.51 | 16.1% | −81.8% | 0.68 | 0.44 / 0.56 | 1,946 |

The #92 QQQ anchor, picked on 1995-2025, is the clearest case of a pick that does not carry: its Sharpe falls from 0.72 in 1987-99 to 0.41 in 2000-26 and it ranks 1,756th over the whole window.

## SPY against QQQ, as the signal and as the held index (H2)

| asset | pairs | SPY signal wins on Sharpe | median Sharpe gap | SPY signal wins on CAGR | SPY signal shallower MDD | median MDD gap (pp) |
|---|---:|---|---|---|---|---|
| QQQ | 1320 | 68.7% | +0.021 | 69.2% | 54.0% | +0.8 |
| SPY | 1320 | 67.2% | +0.022 | 65.1% | 48.0% | -0.1 |

| signal -> asset | Sharpe | CAGR | MDD | vol | switches/yr |
|---|---|---|---|---|---|
| SPY->QQQ | 0.63 | 25.1% | -84.3% | 56.1% | 0.7 |
| QQQ->QQQ | 0.47 | 14.7% | -94.1% | 54.3% | 1.7 |
| SPY->SPY | 0.54 | 17.4% | -82.2% | 38.4% | 0.7 |
| QQQ->SPY | 0.36 | 9.3% | -84.0% | 39.0% | 1.7 |

- **The SPY average is the better signal for both held indexes over the whole window.** With QQQ held, the SPY signal has the higher Sharpe in 68.7% of the 1,320 pairs and the higher CAGR in 69.2%; with SPY held, 67.2% and 65.1%. The median Sharpe gap is +0.021 and +0.022, so the effect is consistent and small. It is stronger with the SMA (75.3% of pairs) than with the EMA (62.1%), and the same at 2x (69.4%) and 3x (68.0%).
- **The edge is concentrated before 2000 for QQQ.** Split at 2000 (the same eras as the overfit section; Sharpe of the same cells in each era):

| asset | era 1987-99 wins | era 1 median gap | era 2000-26 wins | era 2 median gap |
|---|---|---|---|---|
| QQQ | 78.5% | +0.082 | 45.1% | -0.006 |
| SPY | 66.7% | +0.053 | 57.7% | +0.011 |

With QQQ held the SPY signal wins 78.5% of the pairs in 1987-99 and 45.1% in 2000-26, where the median gap is −0.006; with SPY held it is 66.7% and 57.7%. Over 2000-2026 the claim is a coin flip for QQQ and a small edge for SPY, so the whole-window 68.7% is largely the 1987-99 era.
- **It is not a drawdown story.** The SPY signal has the shallower drawdown in only 54.0% of the pairs with QQQ held and 48.0% with SPY held (median +0.8 and −0.1 points), so the post's explanation, that the SPY index triggers the exit before QQQ and so saves the drawdown, is not what the grid shows; the gain is in return per unit of volatility.
- **The post's point is real and is one of the better cells.** SPY → QQQ EMA125 5% 3x Gold25 ranks 12th of 5,280 by Sharpe; the post's observation that SPY → QQQ has the higher Sharpe holds here (0.63 against 0.47 for QQQ → QQQ and 0.54 for SPY → SPY), with a CAGR of 25.1% against 14.7% and 17.4% and 0.7 switches a year against 1.7 and 0.7.

![Sharpe with the SPY signal minus Sharpe with the QQQ signal](assets/fig03-signal-gap.png)

## The author's score, rebuilt (H3)

Post #83 ranked 960 settings by a score built from the difference with buy and hold in Calmar (weight 0.5), Sortino (0.35) and Sharpe (0.15), averaged over rolling windows of 5 to 30 years and winsorised. His SQL is lost, so the choices here are registered in `meta.yaml`: windows of whole calendar years starting each January from 1970 (237 windows: 52, 47, 42, 37, 32 and 27 of 5, 10, 15, 20, 25 and 30 years, the post's "about 230"), the three differences winsorised at the 5th and 95th percentile across the 1,320 SPY → SPY cells within each window, averaged by window length, combined with the weights, and the lengths averaged weighted by their years.

| rank | rule | score | Sharpe | CAGR | MDD |
|---:|---|---|---|---|---|
| 1 | SMA225 3% 2x Gold50 | 0.091 | 0.52 | 15.4% | -60.4% |
| 2 | SMA225 3% 2x Gold25 | 0.091 | 0.52 | 15.2% | -59.7% |
| 3 | EMA100 5% 2x Gold25 | 0.088 | 0.52 | 15.0% | -63.8% |
| 4 | EMA75 5% 2x Gold50 | 0.088 | 0.53 | 15.2% | -45.7% |
| 5 | EMA75 5% 2x Gold25 | 0.087 | 0.52 | 14.8% | -44.1% |
| 6 | EMA100 5% 2x Gold0 | 0.086 | 0.50 | 14.5% | -62.9% |
| 7 | EMA100 5% 2x Gold50 | 0.086 | 0.53 | 15.5% | -64.7% |
| 8 | EMA200 3% 2x Gold50 | 0.085 | 0.52 | 15.4% | -63.5% |
| 9 | SMA225 3% 2x Gold0 | 0.085 | 0.51 | 14.8% | -58.9% |
| 10 | SMA225 3% 2x Gold75 | 0.084 | 0.52 | 15.6% | -61.2% |

- **The post's winner is 38th.** EMA125 5% 2x Gold75 has a score of 0.078; the top of the list is SMA225 3% 2x Gold50 (0.091). The post's pick (EMA125 5% 3x Gold0) is 250th and the Gayed rule 857th of 1,320. The top 10 here are all 2x with tolerances of 3% to 5%, lookbacks from 75 to 225 (the post's list had seven 2x and three 3x, lookbacks 125 and 150). With the winsorising done across the windows of each setting instead (a sensitivity, not registered as a hypothesis) the winner is 16th and the top setting is EMA75 5% 2x Gold25.
- **The "ranking until 2010" is a function of the overlap.** The post's check correlates the score over windows that end by 2010 (147 windows) with the score over all windows: Spearman 0.941. The check the reader asked for sets it against the windows that start in 2010 or later (21 windows of 5, 10 and 15 years): Spearman 0.148.
- **As a selection rule it would have lost.** The setting with the best score over the windows that end by 2010 is SMA275 2% 2x Gold25. Over 2011 to 2026 its Sharpe is 0.57 (23.6th percentile of the 1,320) and its CAGR 13.7%, against a median setting of 0.61 and 16.4%; it ranks 994th when the score is computed on the windows from 2010. The post's winner, picked with all the data, had 0.73 and 17.9% in the same years.

![The score over windows ending by 2010 against windows starting in 2010 or later](assets/fig08-score-until-2010.png)

## The overfit lesson (H4, H5, H6)

| measure | value |
|---|---|
| PBO, CSCV 16 blocks, 5,280 cells | 0.595 |
| PBO SPY->SPY (1,320 cells) | 0.412 |
| PBO SPY->QQQ (1,320 cells) | 0.432 |
| PBO QQQ->SPY (1,320 cells) | 0.671 |
| PBO QQQ->QQQ (1,320 cells) | 0.791 |
| Spearman of Sharpe, era 1 against era 2 | -0.062 |
| Spearman of CAGR, era 1 against era 2 | 0.078 |
| Spearman of MDD, era 1 against era 2 | 0.231 |
| post's check: score until 2010 against all windows | 0.941 |
| honest check: score until 2010 against windows from 2010 | 0.148 |
| Reality Check / SPA p, SPY->SPY against SMA200 0% | 0.501 / 0.278 |
| Reality Check / SPA p, SPY->QQQ against SMA200 0% | 0.719 / 0.491 |
| Reality Check / SPA p, QQQ->SPY against SMA200 0% | 0.405 / 0.326 |
| Reality Check / SPA p, QQQ->QQQ against SMA200 0% | 0.639 / 0.308 |

- **PBO is 0.59.** CSCV with 16 blocks and 12,870 splits over the 5,280 daily-return columns: the in-sample winner of a split lands below the out-of-sample median in 59% of the splits (median logit −0.42). By pair: 0.41 (SPY → SPY), 0.43 (SPY → QQQ), 0.67 (QQQ → SPY), 0.79 (QQQ → QQQ). The SPY signal is also the one whose search overfits least.
- **The eras disagree.** The Spearman correlation of Sharpe ranks between 1987-1999 and 2000-2026 is −0.06 over the whole grid (0.02, −0.26, 0.01 and −0.17 by pair; CAGR 0.08, drawdown 0.23). Of the cells in the top 5% in era 1, 15% are in the top half in era 2, fewer than a coin flip. The best cell of era 1 (SPY → QQQ EMA175 0% 2x Gold0, Sharpe 0.88) has 0.32 in era 2; the best of era 2 (SPY → SPY EMA100 5% 2x Gold100, 0.67) has 0.36 in era 1.
- **No setting is shown to beat the plain SMA200 once the search is paid for.** White's Reality Check against SMA200 0% of the same pair, leverage and gold, over the 1,320 cells of each pair: p 0.50, 0.72, 0.41 and 0.64; Hansen's SPA 0.28, 0.49, 0.33 and 0.31. The best cell of each pair is a 3x Gold100 setting with the 5% tolerance, at the edge of the grid in leverage, gold share and tolerance (EMA125 or SMA300). This is an absence of evidence: the Gayed rule itself ranks 4,163rd of 5,280 by Sharpe, and a test with a grid this large has little power to separate one rule from its neighbours.
- **The picks are local peaks.** Five of the seven anchors have a Sharpe at or above all their neighbours one step away in lookback and tolerance (for #92 SPY: 0.54 against a neighbour mean of 0.50; for #84: 0.63 against 0.59), the usual footprint of the best point of a search; the Gayed rule is the opposite (all five neighbours are better: 0.42 against a mean of 0.44), and the #92 QQQ anchor has a quarter of its neighbours above it.
- **H5, the tolerance cuts the switches.** On the 1970 window SMA200 0% 3x Gold0 switches 5.69 times a year (324 times in 56.9 years) and EMA125 5% 0.74 (42 times); the comment's SMA200 4% makes 40, close to the "45 trades" a commenter mentioned.
- **H6, costs.** Tripling the cost to 15 bps a side takes the post's winner from 15.55% to 15.40% (0.15 points) and SMA200 0% 3x from 12.85% to 12.21% (0.64 points). The second half of the bar (≥ 1.0 point) fails because 5.7 switches a year at 10 extra bps cost only 0.6 points. Costs are not what separates the rules.

![CSCV logits of the in-sample winner](assets/fig05-pbo-logits.png)

![Sharpe percentile of each cell in 1987-1999 against 2000-2026](assets/fig04-eras-rank.png)

## Relation to study trend-sleeve/000

Study `trend-sleeve/000` (sma200-band-overfit) measured the overfit of the **band** on one rule: 762,960 cells of SMA or EMA × lookback × entry band × exit band × confirmation × check frequency, 10 universes. It found a flat plateau (99 cells from 14.7% to 18.6% a year on SPY → UPRO since 1928), a PBO of 0.59 (10 blocks, SPY → UPRO, by Sharpe) and 0.79 (QQQ → TQQQ), and that re-picking the best cell each year loses to the fixed rule. This study measures the search that came **before** it: the author's own sweep over the other dials (tolerance, leverage, gold share, and which index is the signal), on a grid about 144 times smaller. It lands in the same place by an independent route: PBO 0.595 over 5,280 cells at 16 blocks (0.41 to 0.79 by pair), an era correlation of −0.06, and a Reality Check that does not show any setting beating SMA200 0%. What this study adds that 000 did not measure is the **signal index**: its effect is small and depends on the era. With QQQ held the SPY signal wins in 68.7% of pairs, a median gap of +0.02 Sharpe, but that is a pre-2000 result (78.5% of pairs in 1987-99, 45.1% in 2000-26). Against the other dials, read in SPY → SPY (differences of the pair's median Sharpe, not paired gaps like the signal's): the signal's +0.02 is about the size of the gold share's (0.449 to 0.467, 0.019, from 0 to 100% gold) and smaller than the lookback's (0.34 at 50, 0.47 to 0.49 from 150) or the tolerance's (0.41 at 0%, 0.49 at 5%). That ranking is for the SPY signal; with the QQQ signal the tolerance moves the median Sharpe only 0.006 (QQQ → QQQ) to 0.024 (QQQ → SPY), about as much as the signal does, and the gold share about 0.003.

## EQ5_3x and the deflated Sharpe (H7)

The legacy's last rule, EQ5_3x, holds five legs at 20% each, every one switched by its own average (SPY SMA295 → UPRO; QQQ EMA255 → TQQQ; IWM EMA50 → a 3x IWM; XLK SMA85 → TECL; GLD EMA290 → a 2x gold fund; each out to ZROZ, QQQ's to IEF), rebalanced to equal weights each month, with the 15% tax. The legacy reported 26.75% with financing in the funds (31.21% without) and a DSR p-value of 0.226 with n = 873,221. The rebuild uses `IWMSIM?L=3` and `GLDSIM?L=2` for the two funds that have no simulated ticker (`TNASIM`, `UGLSIM`), and the gold leg is 2x in every variant, as in the legacy's correction.

| variant | CAGR before tax | after 15% tax | MDD after tax | Sharpe after tax (raw, no T-bill deduction) |
|---|---|---|---|---|
| EQ5_3x | 22.4% | 19.8% | -63% | 0.71 |
| EQ5_2x | 18.7% | 16.4% | -54% | 0.76 |
| EQ4_3x | 20.7% | 18.0% | -63% | 0.70 |
| SPY leg | 16.1% | 14.1% | -78% | 0.54 |
| QQQ leg | 21.5% | 19.2% | -85% | 0.60 |
| IWM leg | 14.7% | 12.0% | -88% | 0.48 |
| XLK leg | 19.5% | 16.5% | -87% | 0.56 |
| GLD leg | 12.3% | 11.0% | -61% | 0.50 |

- **CAGR.** EQ5_3x makes 22.4% a year before tax and 19.8% after the 15% tax (legacy 26.75%), with a maximum drawdown of −63.0% and a Sharpe of 0.71 after tax (raw: the T-bill return is not deducted, unlike the anchors' Sharpe elsewhere in this report); buy and hold SPY made 10.7% and −55.1% over the same window. The 7-point gap to the legacy fails H7's 3-point bar: the rebuild has a monthly (not 21-session) rebalance, a gold leg at 2x, the site's financing in all funds and a different tax engine, and the legacy's signals were tuned on its own sample.
- **DSR.** The deflated Sharpe p-value with the family's 1,608,152 trials is 0.677 after tax (0.515 before tax; 0.680 with the program's 1,683,734): the periodic Sharpe of 0.0450 is below the 0.0496 that the best of that many random trials would reach, so the Sharpe cannot be told from luck. The legacy's 0.226 already failed the 0.05 bar; the larger n here only makes it fail by more. The expected power of the five gates at this n is 0.0, so a strategy with a real edge would almost never pass either (the table's floor; read it as close to zero): the DSR verdict is "no evidence", not proof of no edge.
- **The other gates.** EQ5_3x passes four of the five: PBO 0.051 (the CSCV of the eight EQ configurations, 16 blocks), walk-forward 8 of 8 windows positive, the bootstrap 99.9% interval of the Sharpe (0.24 to 1.18) above zero, and a positive Sharpe at 2x and 3x costs (0.69 and 0.66). The DSR is the one that fails, and it is the one that counts the search.
- **Diversification helps the drawdown, not the verdict.** The legs alone make 11.0% (GLD) to 19.2% (QQQ) after tax with drawdowns of −61% to −88%; the portfolio is −63%, better than every leg but GLD's. Dropping the QQQ leg (EQ4_3x) costs 1.8 points of CAGR.

![Growth of 1 for EQ5_3x against buy and hold](assets/fig06-eq5-growth.png)

## Robustness

**Execution and cost (CAGR / Sharpe, main window, before tax).**

| rule | no cost | D+1 | cost 2x | cost 3x | D+0 | D+2 |
|---|---|---|---|---|---|---|
| post92_spy | 14.5% / 0.54 | 14.5% / 0.54 | 14.4% / 0.54 | 14.4% / 0.54 | 15.7% / 0.59 | 15.4% / 0.57 |
| post92_qqq | 17.1% / 0.54 | 16.3% / 0.52 | 15.5% / 0.50 | 14.7% / 0.48 | 18.9% / 0.58 | 19.1% / 0.58 |
| post83_winner | 15.7% / 0.57 | 15.6% / 0.57 | 15.5% / 0.57 | 15.4% / 0.56 | 16.9% / 0.62 | 16.5% / 0.60 |
| post83_pick | 17.0% / 0.53 | 17.0% / 0.53 | 17.0% / 0.53 | 16.9% / 0.53 | 19.3% / 0.58 | 18.4% / 0.56 |
| post84_cross | 25.1% / 0.63 | 25.1% / 0.63 | 25.0% / 0.63 | 25.0% / 0.63 | 26.4% / 0.65 | 25.3% / 0.63 |
| gayed | 12.4% / 0.43 | 12.0% / 0.42 | 11.7% / 0.41 | 11.3% / 0.40 | 14.4% / 0.47 | 11.5% / 0.41 |
| comment_4pct | 16.1% / 0.51 | 16.1% / 0.51 | 16.1% / 0.51 | 16.0% / 0.51 | 18.5% / 0.56 | 15.2% / 0.49 |

On the main window same-close execution (D+0) flatters every rule by 1.2 to 2.6 points of CAGR over D+1, but that gap is one session (see the window from 1988 below). The QQQ anchor of #92 is the most sensitive, at 18.9% with D+0, 16.3% with D+1 and 19.1% with D+2, with a drawdown that goes from −58.8% to −80.2% to −67.4%: its 6.9 switches a year make the result depend on the day of the trade, not on the signal. At 3x costs the two rules that switch about 6 times a year lose 0.7 (Gayed) and 1.6 points (QQQ anchor); the others lose 0.2 or less.

**The window from 1988 (added after the validation round; not pre-registered).** The main window starts on 1987-03-11, seven months before 1987-10-19. That session alone sets the drawdowns and the D+0 gap: 71.2% of the 5,280 cells lose more than 20% in it (median cell −40.8%, worst −61.3%, the 3x funds). The anchors and the grid re-run on 1988-01-04 to 2026-11-27 (9,800 sessions):

| rule | D+1 CAGR | D+0 CAGR | D+0 minus D+1 pp | D+1 MDD (from 1988) | D+1 MDD (main window) |
|---|---|---|---|---|---|
| post92_spy | 16.6% | 16.3% | -0.32 | -38.5% | -62.9% |
| post92_qqq | 16.5% | 19.0% | +2.47 | -80.2% | -80.2% |
| post83_winner | 17.8% | 17.5% | -0.27 | -38.9% | -65.6% |
| post83_pick | 20.9% | 20.3% | -0.51 | -53.2% | -81.8% |
| post84_cross | 28.2% | 27.6% | -0.63 | -84.3% | -84.3% |
| gayed | 15.6% | 15.3% | -0.29 | -57.4% | -80.0% |
| comment_4pct | 19.9% | 19.5% | -0.39 | -50.0% | -81.8% |

D+0 earns less than D+1 for six of the seven rules from 1988 (by 0.27 to 0.63 points; the QQQ anchor of #92, at 6.9 switches a year, is the exception at +2.47), so "D+0 flatters" is a property of the crash day, not of the execution. The drawdowns are 23 to 32 points shallower for the SPY-held rules (the #92 SPY anchor −38.5% against −62.9%, the #83 winner −38.9% against −65.6%, the pick −53.2% against −81.8%), and the main-window figures in this report carry the 1987 crash. The Spearman of Sharpe between 1988-99 and 2000-26 is 0.157 instead of −0.062 (still below the 0.5 bar, so H4 holds), and the SPY signal wins on Sharpe in 63.6% of the QQQ-held pairs and 63.0% of the SPY-held ones (median gaps +0.017 and +0.020).

**15% tax (Law 14,754 in dollars, average cost, paid the next January).**

| rule | CAGR before tax (sim, both-sides cost) | after 15% tax | drag pp | MDD after tax | liquidation CAGR |
|---|---|---|---|---|---|
| post92_spy | 14.4% | 12.7% | 1.67 | -63% | 12.7% |
| post92_qqq | 16.3% | 13.8% | 2.48 | -82% | 13.8% |
| post83_winner | 15.5% | 13.7% | 1.81 | -66% | 13.6% |
| post83_pick | 17.0% | 15.1% | 1.89 | -82% | 15.0% |
| post84_cross | 25.0% | 22.7% | 2.31 | -86% | 22.7% |
| gayed | 11.7% | 10.0% | 1.73 | -80% | 9.9% |
| comment_4pct | 16.1% | 14.4% | 1.70 | -82% | 14.2% |

The tax takes 1.7 to 2.5 points a year from every rule, whether it switches 0.7 or 6 times a year. The "before tax" column is the sim engine's own run, which charges its per-order cost itself, so it differs from the D+1 column above by up to 0.3 points (Gayed 11.7% against 12.0%).

**Relative to buy and hold** (the benchmark is SPY, or QQQ for the QQQ-held rules; the telltale of study `foundation/002`):

| series | benchmark | end ratio | excess CAGR | ahead 5y | ahead 10y |
|---|---|---|---|---|---|
| post92_spy | SPYSIM | 3.72 | 3.4% | 90% | 97% |
| post92_qqq | QQQSIM | 2.34 | 2.2% | 66% | 75% |
| post83_winner | SPYSIM | 5.50 | 4.4% | 91% | 98% |
| post83_pick | SPYSIM | 8.93 | 5.7% | 93% | 98% |
| post84_cross | QQQSIM | 42.23 | 9.9% | 91% | 98% |
| gayed | SPYSIM | 1.59 | 1.2% | 75% | 94% |
| comment_4pct | SPYSIM | 6.58 | 4.9% | 89% | 98% |
| EQ5_3x | SPYSIM | 54.06 | 10.6% | 95% | 100% |

Every anchor except the QQQ one ends well ahead of its index and is ahead in more than 90% of the 10-year windows; the Gayed SMA200 0% is ahead in 94%. Staying ahead in 98% of the 10-year windows of a single 40-year history is a statement about one path, not a verdict, and it does not change the PBO.

![Strategy over SPY buy and hold, the telltale](assets/fig07-telltale.png)

**The seven gates (before tax for the anchors, after tax for EQ5_3x; the DSR uses the family's 1,608,152 trials).**

| series | pbo | dsr | walk_forward | bootstrap | cost_stress | DSR p (family) | overall |
|---|---|---|---|---|---|---|---|
| post92_spy | fail | fail | pass | pass | pass | 0.776 | fail |
| post92_qqq | fail | fail | pass | pass | pass | 0.874 | fail |
| post83_winner | fail | fail | pass | pass | pass | 0.733 | fail |
| post83_pick | fail | fail | pass | pass | pass | 0.852 | fail |
| post84_cross | fail | fail | pass | pass | pass | 0.742 | fail |
| gayed | fail | fail | pass | pass | pass | 0.958 | fail |
| comment_4pct | fail | fail | pass | pass | pass | 0.882 | fail |
| EQ5_3x | pass | fail | pass | pass | pass | 0.677 | fail |

None of the eight series passes: every anchor fails the PBO (0.595 over the grid; by pair the two SPY-signal pairs are under the 0.5 bar at 0.41 and 0.43, so on a per-pair reading their PBO gate would pass) and the DSR (p 0.73 to 0.96; the power of the gates at this n is at the table's floor of 0.0, so passing would take an extreme Sharpe), and the walk-forward, bootstrap and cost-stress gates do not discriminate (all pass). The `oos_block` and `forward_stress` monitors are in the summary and do not enter the verdict.

## What changed vs the original post

| Item | Post | Here | Why |
|---|---|---|---|
| Fund model | the reference site's leveraged ticker with a fixed 0.87% drag (and 0.20% × gold) | `SSOSIM`, `UPROSIM`, `QLDSIM`, `TQQQSIM`: the site's formula with financing; parity runs use `SIM?L=<lev>&E=0` minus the post's drag | the grid has to price 3x with financing; the drag in the post is a flat expense |
| Execution | same close, no cost | decide at the close, trade at the next, 5 bps a side (parity: same close, no cost) | no lookahead; same-close is only the parity run |
| #92 SPY anchor | 17.82%, −33.04% (1995-2025) | 18.50%, −38.22% in parity; 14.5%, −62.9% on 1987-2026 with D+1 (−38.5% from 1988) | model and window; the 1987 crash |
| #92 QQQ anchor | 24.69%, −56.27% | 22.99%, −58.28% in parity; 16.3%, −80.2% in the main run | model; the pick does not carry (Sharpe 0.72 then 0.41) |
| #84 SPY → QQQ 3x | 36.44%, −83.66%, Sharpe 0.79 | 36.20%, −83.57%, 0.79 | matches |
| #83 SMA200 0% 3x | 16.13%, −71.51%, 322 trades | 17.00%, −71.16%, 321 switches | within 0.9 points |
| #83 EMA125 5% 3x | 17.19%, −57.88%, 42 trades | 19.43%, −60.30%, 39 switches | model |
| #83 winner | 12 times buy and hold, drawdown 12.8 points better | 17.5 times, 2.4 points better | model and window (the post's image shows 15.57% and −48.09% under the label Gold 25%) |
| Search size | 800 per ticker (1,600) and 960 combinations | 5,280 cells counted, the posts' searches as a legacy row of 2,560 | the original grids are lost |
| Score | his SQL (lost) | rebuilt, registered choices | the post's winner is 38th, not 1st |
| Overfit check | "ranking until 2010" against all windows (0.94) | against windows from 2010 (0.15), PBO 0.59, eras −0.06 | the reader's point, measured |
| EQ5_3x | CAGR 26.75%, DSR p 0.226, n 873,221 | 19.76%, p 0.677, n 1,608,152 | legacy tuned on its sample; the family's n grew |

## Conclusion / what I'd run

- **Do not run anything this sweep selected as the winner.** The argmax of the sweep is a lucky pick (PBO 0.59, era correlation −0.06, no cell is shown to beat SMA200 0% by the Reality Check), and not one of the seven anchors or the five-leg portfolio passes the required gates with the family's trials counted.
- **If a leveraged-rotation sleeve is held at all, read the plateau and not the peak.** A 5% tolerance cuts the switches to 0.7 to 1.5 a year at a median Sharpe at or above the 0% tolerance in all four pairs (3% and 4% do so with the SPY signal; with the QQQ signal 4% is level with 0%, 0.43 and 0.52 against 0.43 and 0.52, and 3% is below it, 0.41 and 0.51; with that signal the gain at 5% is 0.006 to 0.024 of Sharpe, small), a lookback from 150 to 300 sits on a flat shelf for SPY → SPY, the gold share of the exit hardly matters, and 2x has a much shallower drawdown than 3x at the same Sharpe.
- **The SPY average is the safer default for the signal, with a small and period-dependent edge.** It wins in about two thirds of the pairs over the whole window (+0.02 Sharpe), but with QQQ held the edge is a 1987-99 result (78.5% of pairs) and a coin flip in 2000-26 (45.1%); with SPY held it holds in both eras (66.7% and 57.7%). It is small, and it depends on the era.
- **Do not size it by the backtest.** The anchor drawdowns are −63% to −84% on 1987-2026 and −38% to −84% from 1988, which leaves out the 1987 crash (the QQQ-held 3x rule stays at −84%); the author's own 25% of capital is a ceiling, not a floor.
- This study recommends no fund, so the due diligence below only records that.

## Fund due diligence (Rule 6)

The Conclusion recommends and holds no fund: `SSOSIM`, `UPROSIM`, `QLDSIM`, `TQQQSIM`, `TECLSIM`, `GLDSIM`, `ZROZSIM`, `IEFSIM` and the `?L=` series are simulated history, not recommendations, and no fund-level DD was read for this report.

## Caveats

- **The posts' exact grids are lost** (a gist and a Drive file). The grid here is a plausible superset; the posts' own searches are a legacy row of the ledger, which makes the family n larger and the DSR harder to pass than if they were left out.
- **The score of #83 is a reconstruction.** Its SQL is lost; the registered choices (calendar-year windows, winsorising across cells, weighted by length) are mine, and a different winsorising puts the post's winner at 16th, not 38th.
- **Fund model and parity.** The grid funds follow the site's formula with financing; the posts used a fixed drag. H1 fails on that gap, not on the signal (the state machine matches the post's trade counts to within 1 for SMA200 and 3 for EMA125).
- **QQQSIM is not the site's QQQ.** Buy and hold QQQ is 0.63 points lower here than in post #92.
- **EQ5 differs from the legacy in four ways:** monthly instead of every-21-session rebalance, `IWMSIM?L=3` instead of TNA, `GLDSIM?L=2` instead of UGL, and the tax engine (15% in dollars on average cost, not the BRL DARF with the dollar rate), so the CAGR is 7 points below the legacy's.
- **Tax is the Law 14,754 reading in dollars**; the Brazilian-reais version with PTAX and the US tax are the subject of the next study of the queue (lrs-fees-and-taxes).
- **One history.** Every result is one path from 1987 (1970 for the long window), simulated before the funds existed; the drawdowns of 3x funds in 1987, 2000-02 and 2008 are the model's.
- **No fund due diligence.** No fund is recommended, so no fund-level DD was done (see the section above).
- **The 1987 crash is in the main window.** The window starts seven months before 1987-10-19, which sets most of the drawdowns and the D+0 gap; the window from 1988 is reported in Robustness.
- **PBO and eras use daily returns and two eras** (1987-1999, 2000-2026) chosen for the comparison with study 000; other splits would give other numbers.

## Reproduce

```sh
uv run python studies/trend-sleeve/008-lrs-sweep-and-overfit/src/run.py            # about 2 minutes, writes results/ and assets/
uv run python studies/trend-sleeve/008-lrs-sweep-and-overfit/src/run.py --fresh    # ignore the grid cache in cache/
uv run pytest studies/trend-sleeve/008-lrs-sweep-and-overfit/tests
```

Run it inside `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0` like any heavy job of this repository (the 16-block PBO over 5,280 columns needs a few GB).

## References

- Gayed, M. (2016). *Leverage for the Long Run: A Systematic Approach to Managing Risk and Magnifying Returns in Stocks.* SSRN 2741701.
- Bailey, D., Borwein, J., Lopez de Prado, M., Zhu, Q. (2017). The probability of backtest overfitting. *Journal of Computational Finance* 20(4).
- Bailey, D., Lopez de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5).
- White, H. (2000). A reality check for data snooping. *Econometrica* 68(5). Hansen, P. (2005). A test for superior predictive ability. *Journal of Business & Economic Statistics* 23(4).
- Post #92: https://www.reddit.com/r/LETFs/comments/1ouf2ml/leveraged_rotation_strategy_lrs_parameter/ · Post #84: https://www.reddit.com/r/LETFs/comments/1p1l1sa/qqq_x_spy_in_leveraged_rotation_strategy/ · Post #83: https://www.reddit.com/r/LETFs/comments/1p4t114/the_best_optimization_for_leveraged_rotation/
- Study `trend-sleeve/000-sma200-band-overfit`; `foundation/002-relative-equity-vs-benchmark`.

<!-- validation: keep-draft. Opus validator, 2 rounds: round 1 (keep-draft) fixed in 4044ad4 (era split of the SPY-signal edge, the window from 1988, parity variant C, power of the DSR, tax and Sharpe labels); round 2 (keep-draft) found two overstated sentences (signal index versus lookback and tolerance; tolerance cutting switches at the same Sharpe) plus wording nits, corrected in the commit that carries this note without a third read. Numbers reproduce byte for byte and the pre-registration is intact; publication waits for a fresh read of the corrected text. -->
