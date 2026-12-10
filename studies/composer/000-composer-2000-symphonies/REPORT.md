---
title: "The better a public symphony's backtest, the worse what came after its last edit: the rebuild reproduces the decay (rank correlation -0.19, 85% beating QQQ before and 27% after), the next open and one session of delay cut the median CAGR from 54% to 39% and 25%, and the best backtest still passes all five gates"
slug: composer/000-composer-2000-symphonies
date: 2026-12-09
status: draft
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1y9923k/i_rebuilt_2000_public_composer_strategies_with/
  id: 1y9923k
  date: 2026-11-30
series: composer
asset_class: [us-etf, letf, us-equity]
topics: [overfit, out-of-sample, execution]
related: [trend-sleeve/007-tqqq-dipbuy-shield, foundation/002-relative-equity-vs-benchmark]
---

# The better a public symphony's backtest, the worse what came after its last edit: the rebuild reproduces the decay (rank correlation -0.19, 85% beating QQQ before and 27% after), the next open and one session of delay cut the median CAGR from 54% to 39% and 25%, and the best backtest still passes all five gates

**TL;DR**

- **The decay replicates.** Across 1,608 symphonies, the rank correlation between the Sharpe before the author's last edit and the Sharpe after it is -0.188 (95% interval -0.236 to -0.139; the post: -0.20). 84.9% beat QQQ on Sharpe over the same window before the edit and 27.0% after it (the post: 79% and 31%). The best decile of backtests (Sharpe 2.77 before) makes 0.55 after and 19% of it beats QQQ; the worst decile makes 0.79 and 37% (H2, H3, H4 hold).
- **Execution costs a large part of the headline return.** Filling at the next open instead of the same close lowers the Sharpe in 95.1% of the sample (bar 75%) and the median CAGR from 54.3% to 39.1%; one more session of delay leaves 25.0%. The quintile that trades most loses 31.4 points of CAGR to the open, the one that trades least 4.0 (H7 holds).
- **The rebuild reproduces the official backtests' allocations but not their CAGR.** 62 of the 68 official backtests in the store match the allocation on 96% of the sessions or more (91.2%, bar 80%), but our CAGR at the same close and no cost is higher than the official curve's by 2.45 points a year at the median absolute gap (+2.39 signed; bar 1.5): H1 does not hold.
- **The Reality Check fails as registered, but the failure is a data-end artifact; the best backtest passes the gates.** The registered in-sample SPA p is 0.164 (the post: 0.02, the legacy's SPA 0.008; bar 0.05), so H6 does not hold; the three frozen-then-judged cohorts give 0.58 to 0.74 (bar above 0.10). Most symphonies end on 2026-11-06, three weeks before QQQ, and the no-gap rule drops them: judged up to that common end date the in-sample cohort has 757 columns and an SPA p of 0.002, and the three out-of-sample cohorts 0.56 to 0.88, the post's pattern (a descriptive reading added after the second validation round; the registered verdict stays). The symphony with the highest Sharpe before its edit (4.49 over 630 sessions, 0.17 after) passes the four required gates that read its own curve at the family's n of 2,699, and the fifth, the PBO, which reads a matrix it is not part of, so H8 does not hold: the gates read a curve whose collapse comes after it.
- **Perturbation agrees, synthetic markets do not.** 7% of the perturbed variants (median over 50 symphonies) match the original's pre-edit Sharpe (bar 20%) and the fragility correlates +0.74 with the decay (H9 holds, but see Robustness: the correlation is mostly the shared Sharpe before the edit); on synthetic markets that re-run the rule the median P(symphony beats QQQ on Sharpe) is 0.62, not at most 0.50 (H10 fails). Six of the ten hypotheses hold, four do not.

## Why

Post #0 of the r/LETFs thread (2026-11-30) pulled every public strategy of a public catalog ("symphonies": decision trees of if/else rules on RSI, moving averages, returns and volatility over ETFs), wrote an interpreter for the trees, and judged them four ways: do the rebuilds reproduce the platform's official backtests; does a backtest predict what happens after the author stops editing; does the execution (signal at the close, fill at the next open) cost return; and what survives robustness checks. The post's headline is the second: the better the backtest, the worse what came after.

This study rebuilds that on the market store and `oq_tools` with every tree of the catalog counted as a trial (2,699 in the family `composer-catalog-decay`), pre-registers ten hypotheses with numeric bars before the first run, and adds the robustness tools of the repository (perturbation, ablation, synthetic markets that re-run the rule; the seven gates at the honest n). The post's blends, its 3x variants and the 15-minute market-on-close test are the next studies of this thread and are not here.

## Data & method

**Catalog.** The store holds, in a private provider, the public symphony catalog of Composer: 2,702 symphonies listed, 2,699 with a tree, and the official backtest (daily equity and daily weights) of 68 of them. The catalog's terms forbid public use of its content, so this report publishes only our own statistics, computed by our interpreter on this repository's prices, and aggregate reproduction rates. A symphony appears only by its store id. No name, description, author, tree, transcribed rule or per-symphony official figure is in any tracked file of the study; the gap to the official CAGR is aggregated only.

**Interpreter and prices.** `oq_tools.tactical.symphony` evaluates each tree to target weights decided at each close, with each indicator on the ticker's whole history. Prices are the adjusted close at the level of each ticker's latest raw close; the open is the close times the day's open/close ratio.

**Window and split.** Each symphony runs from the later of its first ready session and 2012-01-03 to the last session where all its tickers have a price (QQQ's last is 2026-11-27). The author's last edit (the store's `edited_at`, as a date) splits it: before = [start, edit), after = [edit, end]. Only the last edit is known, so "before" is what the author could last tune on and "after" is the live period of that version.

**Execution** (5 bps a side, the symphony's own rebalancing rule): `next open`, the base (signal at the close of t, order at the open of t+1; a daily symphony trades only when a target moves by 5 points); `same close` (the platform's model: signal and fill at the close of t, 1% band); `late` (the previous session's target traded at the close, one session later than the same close).

**Benchmark.** QQQ bought and held over the same sessions of each symphony's window, through the same simulator. Sharpe is annual with a zero risk-free rate on the gross daily returns (the post's basis); the secondary measure is the CAGR liquidated after the 15% tax (everything sold at the last close), for the symphony and QQQ alike.

**Decay sample.** Filters fixed in `meta.yaml` before the run: the tree ran with no error and no timeout (300 seconds a symphony); at least 5 years of window; at least one `if` block; annual volatility at least 8% at the next open; no ticker with a daily move above 100% in the price used; at least 252 sessions after the edit and 250 before; no duplicate (the same CAGR, Sharpe and trades a year at the next open, rounded to 1e-9; the lowest id stays).

| step | n |
|---|---:|
| listed | 2,702 |
| with a tree (trials, the family's n) | 2,699 |
| ran cleanly | 2,607 |
| at least 5 years | 2,156 |
| and at least one `if` | 1,946 |
| decay sample (all filters) | 1,608 |

The 92 trees that did not run are trials with their error recorded: 69 need a ticker the store does not hold, 19 raise a `ValueError` (no session where every condition is defined, among others), 3 use a rebalance mode the interpreter does not support and 1 hits the recursion limit. 190 of the ran-cleanly symphonies were dropped for a ticker with a move above 100%. Every symphony of the sample has at least 250 sessions before its edit, so the paired sample is the decay sample.

**Seed and counts.** Seed 0; 2,000 bootstrap resamples; the family's n is 2,699 and the ledger holds 44 rows when the study was registered. The run takes about 7 minutes with 6 worker processes.

## Reproducing the official backtests

For each of the 68 symphonies with an official backtest, the target allocation of our interpreter is compared with the official one on the common sessions (equal when the L1 distance is below 0.05; the official placeholder columns are dropped), and our CAGR at the same close with no cost is compared with the official curve's over the same dates.

| measure | value |
|---|---:|
| official backtests rebuilt | 68 of 68 |
| allocation equal on 96% of sessions or more (bar 80%) | 91.2% (62) |
| equal on 99% or more | 89.7% |
| median share of equal sessions | 99.9% |
| 10th percentile of the share | 98.9% |
| median \|CAGR gap\| (points; bar 1.5) | 2.45 |
| 25th to 75th percentile of \|gap\| | 0.88 to 3.84 |
| median gap, signed (ours less official) | +2.39 |
| share with \|gap\| of at most 1.5 points | 38.2% |

![Share of sessions with the same allocation](assets/fig06-reproduction.png)

The allocations match; the CAGR does not, and it is higher than the official one at the median (the signed median is +2.39 points). Because the allocations agree, the rules are probably not the cause; candidates are the price series (the adjustment and dividend treatment), how the platform marks its equity, or the trades its curve assumes, and this study did not test which. H1 requires both conditions and fails on the CAGR.

## The better the backtest, the worse what came next

Sharpe before the last edit against Sharpe after it, next-open fills, gross:

| | before the edit | after the edit | QQQ before | QQQ after |
|---|---:|---:|---:|---:|
| median Sharpe | 1.43 | 0.72 | 0.90 | 0.92 |
| beats QQQ on Sharpe | 84.9% | 27.0% | | |
| beats QQQ on the CAGR liquidated after tax | 82.8% | 37.9% | | |

![Sharpe before against after the edit](assets/fig01-decay-scatter.png)

The Spearman correlation between the two Sharpes is -0.188 with a 95% interval of -0.236 to -0.139 (bootstrap of symphonies, 2,000 resamples), -0.228 after tax and -0.194 for the excess over QQQ. Inside each quarter of edits (13 quarters with at least 20 symphonies) the weighted correlation is -0.194 and 10 of the 13 are negative (76.9%), so it is not an artifact of everything being edited at the same time. The share that ends the after-edit window ahead of QQQ in equity is 39.9%, with a median ratio of 0.94.

Deciles of the Sharpe before the edit (D1 the worst backtests, D10 the best):

| decile | n | Sharpe before | Sharpe after | QQQ after | beats QQQ after |
|---|---:|---:|---:|---:|---:|
| D1 | 161 | 0.60 | 0.79 | 0.89 | 37% |
| D2 | 161 | 0.90 | 0.89 | 0.98 | 35% |
| D3 | 161 | 1.07 | 0.75 | 0.93 | 29% |
| D4 | 160 | 1.21 | 0.73 | 0.92 | 29% |
| D5 | 161 | 1.35 | 0.67 | 0.92 | 23% |
| D6 | 161 | 1.52 | 0.73 | 0.92 | 25% |
| D7 | 160 | 1.68 | 0.68 | 0.88 | 23% |
| D8 | 161 | 1.88 | 0.69 | 0.90 | 21% |
| D9 | 161 | 2.19 | 0.69 | 0.94 | 28% |
| D10 | 161 | 2.77 | 0.55 | 0.93 | 19% |

![Median Sharpe by decile](assets/fig02-deciles.png)

![Share that beats QQQ, before and after](assets/fig03-beats-qqq-before-after.png)

The deciles are selected on the Sharpe before, so their "beats QQQ before" shares (3% in D1, 100% in D10) are by construction; the after-edit shares are the result.

## Complexity

Number of `if` blocks in the tree against the share that beats QQQ after the edit (decay sample):

| `if` blocks | n | Sharpe before | Sharpe after | beats QQQ after |
|---|---:|---:|---:|---:|
| 5 or fewer | 473 | 1.08 | 0.78 | 31.7% |
| 6 to 20 | 517 | 1.38 | 0.71 | 25.0% |
| 21 to 60 | 280 | 1.71 | 0.77 | 31.8% |
| 61 to 200 | 182 | 2.05 | 0.66 | 23.6% |
| more than 200 | 156 | 2.22 | 0.64 | 14.7% |

![Complexity](assets/fig04-complexity.png)

More blocks buy a higher backtest Sharpe (1.08 to 2.22) and less of it survives, but the relation is not monotone after the edit: the 21-to-60 bucket does as well as the simplest. H5 compares the simplest (31.7%, n = 473) with the trees above 60 blocks (19.5%, n = 338) and holds.

## Reality Check

White's Reality Check and Hansen's SPA ask whether the best symphony beats QQQ beyond what the number of trials explains, on the daily Sharpe-normalised excess return (2,000 resamples, mean block 20, seed 0). The in-sample cohort is the symphonies that start by 2012-01-13, judged over the whole window; the three out-of-sample cohorts are the ones edited by the end of 2022, 2023 and 2024, judged from the next 1 January. Only columns with no gap over the window and an annual volatility of at least 8% enter, with identical columns removed. A symphony's window ends on the last session where all its tickers have a price, which is 2026-11-06 for 75.6% of the sample (QQQ goes on to 2026-11-27), so the no-gap rule drops those symphonies from every cohort over the three weeks QQQ has and they do not.

| cohort | symphonies | columns tested | sessions | Reality Check p | SPA p |
|---|---:|---:|---:|---:|---:|
| in-sample (2012 to the end) | 758 | 220 | 3,747 | 0.143 | 0.164 |
| frozen by 2022, judged from 2023 | 250 | 46 | 980 | 0.600 | 0.742 |
| frozen by 2023, judged from 2024 | 742 | 113 | 730 | 0.488 | 0.580 |
| frozen by 2024, judged from 2025 | 1,314 | 211 | 478 | 0.698 | 0.576 |

![Reality Check](assets/fig08-reality-check.png)

The out-of-sample cohorts do not reject (p well above 0.10), as in the post. The in-sample cohort does not reject either, where the post found p = 0.02: H6 requires it to, and fails as registered. Of the 758 candidate symphonies only 220 columns reach the in-sample test, against N = 501 in the legacy: 527 of the 758 end on 2026-11-06 and are dropped by the no-gap rule.

Judged instead up to the common end date 2026-11-06 (a descriptive reading added after the second validation round, not a registered test; the verdict above stays), the cohorts keep almost every column:

| cohort | symphonies | columns tested | sessions | Reality Check p | SPA p |
|---|---:|---:|---:|---:|---:|
| in-sample (2012 to 2026-11-06) | 758 | 757 | 3,733 | 0.007 | 0.002 |
| frozen by 2022, judged from 2023 | 250 | 245 | 966 | 0.929 | 0.876 |
| frozen by 2023, judged from 2024 | 742 | 726 | 716 | 0.752 | 0.561 |
| frozen by 2024, judged from 2025 | 1,314 | 1,292 | 464 | 0.821 | 0.621 |

There the in-sample cohort rejects (the best symphony beats QQQ beyond what 757 trials explain) and the three out-of-sample cohorts do not, which is the post's pattern. The registered failure of H6 is therefore a consequence of how the no-gap rule meets the end of the data, not evidence against the post's finding.

## Execution: the same close, the next open, one session late

| mode | median Sharpe | median CAGR | beats QQQ on Sharpe |
|---|---:|---:|---:|
| same close (the platform's model) | 1.59 | 54.3% | 91% |
| next open (manual trading) | 1.25 | 39.1% | 81% |
| one session late | 0.95 | 25.0% | 54% |

QQQ's median over the same windows is a Sharpe of 0.92 and a CAGR of 18.9%. The next open lowers the Sharpe against the same close in 95.1% of the sample (the post's legacy number was 88%), and one more session lowers it again for 92.3%.

By quintile of trades a year (Q1 trades least):

| quintile | n | trades a year | same close | next open | one session late | CAGR lost to the open |
|---|---:|---:|---:|---:|---:|---:|
| Q1 | 322 | 12.1 | 28.6% | 21.9% | 17.2% | 4.0% |
| Q2 | 321 | 31.2 | 50.8% | 37.1% | 24.1% | 13.8% |
| Q3 | 322 | 52.2 | 58.9% | 41.0% | 24.6% | 16.3% |
| Q4 | 321 | 85.4 | 71.1% | 49.2% | 30.0% | 22.7% |
| Q5 | 322 | 143.3 | 97.7% | 62.6% | 33.0% | 31.4% |

![Execution by quintile](assets/fig05-execution.png)

The loss is monotone in the trading frequency, as the post says of the short-RSI dip-buyers. The 15-minute test of a market-on-close order at 3:45 pm and the table of the shortlisted blends are not rebuilt here (the store has no intraday bars for this window).

## Robustness

**Costs 2x and 3x** (10 and 15 bps a side, the whole universe at the next open):

| cost | Spearman | before beats QQQ | after beats QQQ | median CAGR | median Sharpe |
|---|---:|---:|---:|---:|---:|
| 5 bps (base) | -0.188 | 84.9% | 27.0% | 39.1% | 1.25 |
| 10 bps | -0.221 | 79.9% | 19.0% | 34.4% | 1.15 |
| 15 bps | -0.207 | 74.3% | 12.7% | 30.2% | 1.06 |

The decay does not depend on the cost; the symphonies that beat QQQ after the edit fall by more than half, from 27.0% to 12.7%, between 5 and 15 bps.

**The seven gates at the honest n.** The two symphonies a user could pick: the highest Sharpe before the edit (the one chosen by the backtest) and the highest after it, each on its whole next-open curve, with the PBO over the decay sample's daily returns from 2017-01-03 (251 columns with no gap), the DSR at the family's n of 2,699, the cost stress at 2x and 3x of the symphony's own cost, and the two monitoring gates.

| gate | best backtest (`YJgJb9ZToidA1Zl34sLG`) | best after the edit (`615tjXQOKbRptHF6bjQi`) |
|---|---|---|
| PBO (below 0.5) | 0.222, passes | 0.222, passes |
| DSR p at n = 2,699 (below 0.05) | 0.035, passes | 0.990, fails |
| walk-forward (6 of 8 windows positive) | 6 of 8, passes | 7 of 8, passes |
| bootstrap, lower 99.9% bound of the Sharpe above 0 | 0.46 (Sharpe 2.35), passes | -0.25 (Sharpe 0.32), fails |
| cost stress, Sharpe above 0 at 2x and 3x | 2.15 and 1.95, passes | 0.31 and 0.29, passes |
| required gates passed (the PBO is the matrix's, not the symphony's) | 5 of 5 | 3 of 5 |
| last 12 months / last 3 months (monitoring) | -3.7% fails / +9.0% passes | +3.7% passes / +0.9% passes |

The best backtest passes all five required gates, so H8 (fewer than five) does not hold. One caveat on the first row: the PBO is computed on the matrix of the 251 symphonies that have no gap from 2017-01-03 to the last session, and the best backtest (a window from 2021-10-12 to 2026-11-06) is not a column of it, so the 0.222 is the same for all the symphonies tested and says nothing about this one; the four gates that read its own curve pass. It runs 5.1 years from 2021-10-12 with a Sharpe of 4.49 over its 630 sessions before the edit of 2024-04-16 and 0.17 over the 644 after it (QQQ: 0.46 and 0.89); it has 4,537 nodes and trades 216 days a year (values from `results/universe.csv`). The gates read the whole curve, in which the part before the edit dominates, and at the program's n of 1,144,932 its DSR p is 0.353. The gates pass a curve whose collapse the edit-split shows. The best after the edit is a symphony that trades twice a year and whose 323 post-edit sessions give a Sharpe of 18.6, a short-window artifact of a near-flat curve.

**Perturbation, ablation and synthetic markets** on the pre-registered sample (5 symphonies per decile of the Sharpe before the edit, among the trees with at most 300 nodes; 50 symphonies; 50 perturbed variants each, windows ±20%, thresholds ±25%, RSI ±5 points, metric = Sharpe over the window before the edit at the next open):

| measure | value |
|---|---:|
| median share of variants with Sharpe at least the original's (bar 0.20) | 0.07 |
| mean of that share / symphonies where no variant matched the original | 0.122 / 12 |
| median fragility (original less the median variant), in Sharpe | 0.166 |
| Spearman, fragility against decay (Sharpe before less after; bar above 0) | +0.736 |
| median share of dead branches (an ablated `if` branch that changes nothing) | 0.0 |
| median largest ablation delta, in Sharpe | 0.555 |
| median P(symphony Sharpe above QQQ's) on 50 synthetic paths (bar at most 0.50) | 0.62 |
| mean / share of symphonies with P above 0.5 | 0.587 / 60% |

![Fragility and decay](assets/fig07-perturbation-fragility.png)

A median of 7% of the perturbed variants matches the original: the backtest is at the top of its own neighbourhood. The bar of H9 asks that fragility (original less the median variant) correlate positively with the decay (Sharpe before less after) and it does (+0.736), but both contain the Sharpe before the edit: fragility correlates +0.84 with the Sharpe before and -0.12 with the Sharpe after, and the partial correlation with the decay controlling for the Sharpe before is +0.23. So the bar is met by construction; what the test adds beyond the Sharpe before is small. No branch is dead at the median: removing a branch moves the Sharpe by 0.56 at the median. On the synthetic markets (block bootstrap of 120 sessions of whole daily rows, the rule run again on each of 50 paths, the symphony against QQQ on the same path) the symphony beats QQQ on Sharpe in 62% of the paths at the median, and in more than half the paths for 60% of the symphonies, so H10 fails: the rules beat QQQ more often than not on markets whose order is shuffled, which says the tested edge does not need the exact order of the one history (this study did not test why). The median Sharpe advantage on the synthetic paths is +0.08. The paths only use sessions where every ticker of the tree has a price, so trees with leveraged ETFs resample days from 2010 on, the favourable decade the post itself points to; a symphony beating QQQ there is not evidence about other regimes.

## Hypotheses

| hypothesis | bar | result | verdict |
|---|---|---|---|
| H1 reproduction | at least 80% of the 68 equal on 96% of sessions; median \|CAGR gap\| at most 1.5 points | 91.2%; 2.45 points | does not hold |
| H2 sign of the decay | Spearman below 0 and the upper 95% limit below 0 | -0.188; upper limit -0.139 | holds |
| H3 beating QQQ | after at most 40% and at least 30 points below before | 27.0% against 84.9% (57.9 points) | holds |
| H4 deciles | D10's median Sharpe after and share beating QQQ below D1's | 0.55 against 0.79; 19% against 37% | holds |
| H5 complexity | share beating QQQ after: 5 or fewer blocks above more than 60 | 31.7% against 19.5% | holds |
| H6 Reality Check / SPA | in-sample SPA p below 0.05; out-of-sample above 0.10 | in-sample 0.164; out of sample 0.742, 0.580, 0.576 | does not hold (read to the common end date: 0.002 and above 0.5; not the registered test) |
| H7 execution | the open lowers the Sharpe in at least 75%; Q5 loses more CAGR than Q1 | 95.1%; 31.4 against 4.0 points | holds |
| H8 gates | the best backtest passes fewer than 5 of the 5 required | passes 5 of 5 (the PBO is the matrix's; the other four read its own curve and pass) | does not hold |
| H9 perturbation | median share_ge at most 0.20; fragility against decay above 0 | 0.07; +0.736 | holds |
| H10 synthetic markets | median P(symphony above QQQ) at most 0.50 | 0.62 | does not hold |

## What changed vs the original post

The post's numbers (and, where marked, the legacy report's) against this rebuild:

| cell | post or legacy | rebuilt |
|---|---|---|
| strategies listed / with a tree / ran cleanly | 2,702 / 2,699 / 2,036 | 2,702 / 2,699 / 2,607 |
| decay sample (at least 5 years, an `if`, volatility 8% or more, no duplicate, a year after the edit) | 1,571 | 1,608 |
| official backtests compared / allocation equal on 96% of days or more | 38 / 34 | 68 / 62 |
| first rebuilt symphony (store id `baeJiuASyGwMZGYRfQmn`): allocation equal on (sessions) | 99.3% (3,746) | 99.9% (3,746) |
| beats QQQ on Sharpe before / after the last edit | 79% / 31% | 85% / 27% |
| Spearman, Sharpe before against after (gross) | -0.20 | -0.19 |
| Spearman after tax / excess over QQQ | -0.22 / -0.23 (legacy) | -0.23 / -0.19 |
| within edit quarters: weighted Spearman / share negative | -0.21 / 87% (legacy) | -0.19 / 77% |
| D1 Sharpe before / after / beats QQQ | 0.54 / 0.78 / 42% | 0.60 / 0.79 / 37% |
| D10 Sharpe before / after / beats QQQ | 2.57 / 0.53 / 17% | 2.77 / 0.55 / 19% |
| 5 or fewer blocks: Sharpe after / beats QQQ | 0.79 / 38% | 0.78 / 32% |
| 61 to 200 blocks: Sharpe after / beats QQQ | 0.56 / 22% | 0.66 / 24% |
| Reality Check / SPA p, in-sample | 0.02 / 0.008 (the post says 0.02; 0.008 is the legacy's SPA) | 0.143 / 0.164 |
| Reality Check / SPA p, out of sample 2023, 2024, 2025 | 0.90/0.70, 0.77/0.78, 0.67/0.64 (legacy; the post: p between 0.64 and 0.90) | 0.60/0.74, 0.49/0.58, 0.70/0.58 |
| first symphony CAGR: same close / next open / one day late | 44.6% / 34.2% / 15.9% (legacy; the post: 45% / 34% / 16%) | 46.9% / 30.1% / 14.2% |
| first symphony CAGR at the next open with 20 bps a side | 19.1% (28.4% at the same close) (legacy; the post: 19%) | 16.9% |
| first symphony Sharpe after its edit, and QQQ's | 0.48 / 0.58 (legacy) | 0.67 / 0.78 |
| the next open lowers the Sharpe (share of the sample) | 88% (legacy, a different universe: 402 screened symphonies, Sharpe after tax) | 95% |

What agrees: the sign and size of the decay (-0.19 against -0.20; 85% to 27% against 79% to 31%), the order of the deciles, the loss at the next open and its growth with the trading frequency, the out-of-sample Reality Check, and the first symphony's allocation (99.9% of 3,746 sessions) and its mode-by-mode CAGRs within a few points. What differs, and what each difference most likely is (none was isolated by a run):

- **The funnel (2,607 ran cleanly against 2,036; a sample of 1,608 against 1,571).** The post reports 2,412 trees evaluated and 2,036 that ran cleanly after dropping tickers with broken history; this rebuild runs every tree whose tickers the store holds (69 are missing) and counts as ran cleanly the ones that finish without error (2,607), dropping the ones with a ticker that jumps more than 100% only at the sample's filter (190). The two counts are not defined the same way, so the 571 difference is not a finding; the samples that matter (1,571 and 1,608) are within 3% of each other.
- **Tree size.** The legacy screen behind the post's 2,412 evaluated trees kept only trees of at most 2,500 nodes (its `--max-nodes` default); this rebuild has no cap. 287 trees exceed it and 98 are in the decay sample, among them the best backtest (4,537 nodes). Under the cap the decay is the same (1,510 symphonies; Spearman -0.171, interval -0.218 to -0.120; 84.0% beat QQQ before and 28.1% after), and the best backtest under the cap (`jCGcapZN3bG8vyAvm0Lu`) also passes all five required gates (DSR p 0.010). So the contrast with the post's "nothing passes" does not come from the cap. These cap figures are descriptive and were added after the first validation round; they are not hypotheses.
- **Window.** A symphony here starts at the first session where every indicator is defined (or 2012-01-03), not after a fixed warm-up of 260 sessions, so more symphonies may pass the 5-year filter and the "before" windows may be longer (not measured).
- **The in-sample Reality Check (0.164 against 0.02 / 0.008).** The legacy's N is 501; ours is 220 because 527 of the 758 candidates end on 2026-11-06 and the no-gap rule drops them (see Reality Check). Judged to the common end date the in-sample SPA p is 0.002, and the post's pattern is reproduced; this was not the registered test.
- **The share that beats QQQ before and after (85% / 27% against 79% / 31%).** Same direction, a slightly larger drop; our QQQ is the store's total-return series on the symphony's own sessions and the post's is not described to the decimal.
- **The first symphony.** Same close and one day late within 2.5 points of the legacy's numbers, the next open 4.1 points lower (30.1% against 34.2%) and the Sharpe after the edit 0.67 against 0.48. Two known differences: the legacy window runs from April 2008 and this one from 2012-01-03, and the legacy's 0.48 (and QQQ's 0.58) is a Sharpe less the risk-free rate while this study's is with a zero rate (QQQ's 0.78 here against 0.58, the same shift of about 0.2). The rest (the store's prices, the open used for the fill) was not isolated.
- **Not in this study.** The 15-minute market-on-close test, the shortlist, Blend 4 and the 3x variants, the telltale back to 1987 and the live-style portfolio belong to studies 037 and 038 of the thread. The post's "nothing passes a strict multiple-testing bar" is not reproduced for the best backtest: it passes the five gates on its whole curve, and the evidence of overfitting is in the edit-split, not in the gates.

## Conclusion / what I'd run

- **Do not choose a symphony by its backtest.** A high backtest Sharpe is a warning: the best decile makes 2.77 before the edit and 0.55 after, and it beats QQQ less often (19%) than the worst decile (37%). The rank correlation is -0.19 and it is negative in 10 of the 13 quarters of edits with at least 20 symphonies, and with costs 2x and 3x, after tax and for the excess over QQQ.
- **Do not read the platform's backtest fill as achievable by a manual trader** (the post notes that the platform trades near the close live; its model is the same close). For a manual trader the base case is the next open: the median CAGR falls from 54.3% to 39.1% and the Sharpe falls in 95% of the sample; one more session of delay leaves 25.0%, and the loss is largest for the rules that trade most (31.4 points a year in the busiest quintile).
- **Do not read the gates as a certificate.** The best backtest passes all five required gates at n = 2,699; its Sharpe fell from 4.49 to 0.17 after the edit. A gate battery that reads the whole curve cannot see an edit-split; use the edit-split first; the perturbation test (7% of the variants match the original) says the backtest sits at the top of its neighbourhood, but its fragility adds little to the Sharpe before the edit (partial correlation +0.23).
- **Nothing here is a position.** No symphony, fund or leverage is recommended or kept by this study; the thread's next studies (037 and 038) look at what survives.

## Caveats

- **The catalog is private to this repository.** The catalog, the trees and the official backtests live in a private provider of the store that is not tracked; a third party cannot reproduce the run, and `results/universe.csv` is the auditable record (ids and our own statistics). The study publishes no name, description, author, rule or per-symphony official figure.
- **Only the last edit is known.** A symphony may have been tuned several times before it; "after" is the live period of the last version, not proof the author did not tune it in private, and a version edited yesterday is not in the sample (at least 252 sessions after).
- **The data floor.** 426 tickers (first price on 2016-01-04, single stocks among them) have daily bars in the store only from that date: 604 of the symphonies that ran cleanly start no earlier than that floor, 275 of them in the decay sample. Their "before" windows are shorter than the legacy's, and the numbers are not adjusted for it.
- **The unexplained CAGR gap.** The allocations match, our CAGR is 2.45 points a year above the official one at the median absolute gap (+2.39 signed; H1), and this study did not find out why; the decay and the execution numbers use our own curves throughout and do not depend on the official CAGR.
- **Dependence.** The catalog is full of remixes that share rules; only exact duplicates are removed, so the effective number of independent symphonies is below 1,608 and the bootstrap interval (-0.236 to -0.139) is too narrow.
- **Short windows.** The after-edit windows are 252 sessions to about five years; Sharpe on a short window is noisy, and a near-flat curve can show an extreme value (the best after the edit: 18.6). The median is used throughout.
- **Execution is not only the fill time.** The same close and the next open also differ in the rebalancing band (1% against 5 points), and the median trades a year go from 57.8 to 52.2; the gap between the two columns mixes both. One session late shares the same-close band.
- **No extra entry-date test.** The windows the study varies are the split at the edit and the Reality Check cohorts; it did not rerun with other start dates.
- **The fragility test and the cap figures are descriptive.** The decomposition of the fragility (+0.84 with the Sharpe before, -0.12 with the one after, partial +0.23), the tree-size cap and the common-end-date Reality Check were added after validation rounds and change no registered verdict; fig07 is the registered correlation, the partial one is the honest size of it.
- **Catalog metadata.** `results/universe.csv` publishes each symphony's edit date, node count and `if` count (the catalog's own metadata) next to our statistics; the owner decides whether that stays.
- **The power cell.** `meta.yaml` records the power of the five gates at 14 years; the table's cell is 10 years, Sharpe 1.0 and n 100,000 (the lookup clamps), and that is the 0.008.
- **The PBO has 251 columns**: only the symphonies with no gap from 2017-01-03 enter its matrix, a fraction of the sample.
- **The tax is a model**: 15% of the gain liquidated at the last close, a single rate, in USD.
- **Late means one more session** (the previous target traded at the same close), not one more day on top of the next open: the post's "one full day late" may be read either way.
- **Tickers.** ETFs and stocks that appear in the symphonies are historical inputs only, none is recommended or kept by this study, and no fund due diligence was done.
- **The first symphony's id** is the post's example by store id; its name and official CAGR are not published here.

## Reproduce

```bash
uv run python studies/composer/000-composer-2000-symphonies/src/run.py   # needs the private provider in the store; run it under `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0` (6 worker processes, about 7 minutes)
uv run python studies/composer/000-composer-2000-symphonies/src/run.py --tables   # results/tables.md from results/summary.json, with no run
uv run pytest studies/composer/000-composer-2000-symphonies/tests
```

## References

- Post #0 of the r/LETFs thread (2026-11-30), on rebuilding the public strategy catalog with realistic execution, https://www.reddit.com/r/LETFs/comments/1y9923k/i_rebuilt_2000_public_composer_strategies_with/.
- White (2000), "A Reality Check for Data Snooping", and Hansen (2005), "A Test for Superior Predictive Ability"; Bailey and Lopez de Prado (2014, the deflated Sharpe) and Bailey, Borwein, Lopez de Prado and Zhu (2017, the probability of backtest overfitting).
- Studies foundation/002 (relative equity and the telltale) and trend-sleeve/007 (a TQQQ rule judged the same way, with the seven gates), and the repository's `oq_tools.tactical.symphony` and `symphony_robust`.

<!-- validation: keep-draft after two Opus rounds (no third). Round 1 found the H9 correlation inflated by construction, the H10 reading, the post's tree-size cap and a wrong post figure; round 2 found that H6's in-sample failure is a data-end artifact (answered with a descriptive common-end-date reading), that the PBO of H8 is the matrix's and not the symphony's, mislabeled post-versus-legacy cells, and small text overreach; all were corrected in text or in a rerun, no registered verdict changed. Open for the owner: whether the per-symphony metadata in universe.csv (edit date, node_count, n_if) and the family name `composer-catalog-decay` and the legacy paths in meta.yaml (both name the platform beyond the slug and series) are acceptable in a public repository, and whether a registered re-test of the Reality Check to the common end date should replace H6's reading. -->
