---
title: "The account in use measured in full: 55 GDE / 45 RSST plus LOGVOL at 30% makes 23.2% a year after tax from 1988 (core alone 15.0%, SPY 11.3%) with a -37.4% drawdown, beats the core in every 10-year window, and no rebalancing rule beats the one in use at P 0.95; it fails the deflated Sharpe, and with no slice edge it beats the core in only a third of 20-year paths"
slug: portfolio/007-account-in-use
date: 2026-12-15
status: published
language: en
origin_post: null
series: portfolio
asset_class: [us-equity, letf, treasuries, managed-futures, gold]
topics: [core-sleeve, tactical-sleeve, rebalancing, contributions, tax, rolling-windows, bootstrap, drawdown, pbo, dsr]
related: [portfolio/002-core-plus-m4ux, portfolio/005-final-portfolio-1968-mf-proxy, portfolio/006-tactical-sleeve-shootout, trend-sleeve/014-adaptive-trend, return-stacking/000-return-stacked-core]
---

# The account in use measured in full: 55 GDE / 45 RSST plus LOGVOL at 30%

## TL;DR

- **The account beats every benchmark in return, and ties its sister slices.** From 1988 to 2026 (LONG), after the single 15% tax, with 10,000 USD at the start and 1,000 USD a month, it makes 23.2% a year (IRR 23.3%). Its maximum drawdown is -37.4%, its worst year -17.5%, and its Sharpe 0.85. For comparison: the core alone makes 15.0% (-46.9%), SPY 11.3% (-55.1%), QQQ 14.6% (-83.0%) and 60/40 8.7% (-33.2%). The paired P that the account ends ahead is 0.9998 or more against each of them. Only 60/40 has a shallower drawdown. On the real ETFs from 2011, trading at the next open, it makes 26.8% with -31.6%, against the core's 16.9% with -34.3%. All eight registered hypotheses hold as written; H8 is the registered expectation that the deflated Sharpe fails, and it does.
- **It does not separate from ADAPTIVE or AROON.** P 0.86 against ADAPTIVE and 0.47 against AROON on LONG, as study portfolio/006 found. Against AROON, what it buys is a drawdown 7 points shallower.
- **The rolling windows agree, and they overlap.** A fresh account was started on each first session of the month. In all 347 of the 10-year windows the account is above the core and above SPY. Its worst 10-year CAGR is 10.3% (core 3.3%, SPY -3.4%), and its worst 10-year drawdown is -38.9%. The windows overlap, so they are far fewer independent cases than their count.
- **The gain is a bet on the slice's edge.** The bootstrap gives the 20-year account P(DD deeper than -55%) of 1.9% and P(beats the core) of 99.7% with the full historical edge. At half the edge P(beats the core) is 87.6%. With no edge it is 34.5% and the breach risk is 13.9%.
- **Rebalancing: keep the rule in use** (H4, H5). The rule in use sends each month's contribution to the bucket furthest below target and moves money between the sides at a 5-point band. No admissible rule beats it at P 0.95. Splitting the contribution only between the 70/30 sides (g) cannot be told apart from it: +0.27 points of CAGR, P 0.70, with a drawdown 1.6 points shallower on LONG (H5's bar of 0.30 points passes by 0.03). Never selling (a, e) turns the account into the slice: its share reaches 100%, the CAGR is 34% and the drawdown -50%.
- **What is not established.** The account's excess over the core fails the deflated Sharpe at the family's n of 138 million trials (p 0.99); 4 of the 5 required gates pass. The RSST proxy before 2000 failed its correlation bar (0.75 against 0.80). In 1968-87, with the S&P version of the slice and a managed-futures proxy in the core, the account makes 14.1% against the core's 15.1%: the slice's edge does not carry over to that rule, index and era.

## Why

On 2026-12-15 the account changed its slice from the M4UX to LOGVOL at 30% (study portfolio/006, addendum 1 to 3). That study ranked slices against each other; it never measured the account itself against the benchmarks an investor would hold instead. It did not look at the rolling windows or the bootstrap with the benchmarks on the same paths, and it did not ask how the money should move between the buckets. This study does, with the account frozen: no setting of the core, the slice or the weight is tuned.

The open practical question is the monthly contribution. Today it goes to whichever bucket (GDE, RSST or the slice) is furthest below its target, which pulls both the 70/30 and the 55/45 back without selling. The alternative is to split it between the two sides only. `meta.yaml` (commit 007730b) registered eight hypotheses, seven rebalancing configurations and a choice rule before any account was run.

## Data & method

- **The account** is study portfolio/006's, loaded from its files: 55% GDE / 45% RSST (return-stacking/000's `build_funds(rsst="long")`: the real funds spliced onto GDESIM and RSSTSIM and, before 1999-12-31, onto static-leverage/002's SPY + KMLMSIM - cash less 0.99% a year) and LOGVOL at 30% (study trend-sleeve/014's Adaptive Trend with the volatility on log returns). The engine is `oq_tools.tactical.core_sleeve.simulate_account`: 5 bps a side, one 15% tax on the realized result of both sides paid the next January with no loss carried, 10,000 USD + 1,000 USD a month. CAGR, drawdown, Sharpe, Sortino and Ulcer are read on the time-weighted unit curve after tax; the IRR is the investor's, liquidated at the end after tax.
- **Execution.** On LONG the slice trades at the close of the session after the signal (D+1 close), because the long panel has no opens. On REAL and INTRA it trades at the next open (portfolio/006 addendum 2). The shadows trade at D+1 close everywhere, as in study 006.
- **Windows.** LONG, 1988-01-04 to 2026-11-06, decides. REAL starts 2011-02-23 (real ETFs) and INTRA 2016-01-04. ERA, 1968-04-02 to 1987-12-31, is descriptive only. There the core is GDESIM less 0.20% and portfolio/005's managed-futures stack (`GFP_XEQ`, calibration C2, C3 as the floor) less 0.99%, and the slice is LOGVOL on the S&P 500 into UPRO (portfolio/006 addendum 3). **ERA is another rule on another index, not this account.**
- **Benchmarks**, with the same contributions, tax and cost: the core alone, SPY held, QQQ held, 60/40 SPY/IEF rebalanced monthly, and the M4UX, ADAPTIVE and AROON slices at 30% (the shadows of the forward record).
- **Rolling windows:** 5, 10, 15 and 20 years, one fresh account per first session of a month, 1,268 windows per account.
- **Bootstrap:** `joint_bootstrap` on the LONG rows every series shares, with the same seed and rows for every account. Path i is therefore the same days for all of them. Stationary blocks of mean 63 sessions, 5,000 paths, 10, 20 and 30 years, contributions included. The slice's edge is set at 100%, 50% and 0% by taking 0%, 50% and 100% of the mean daily difference between LOGVOL alone and the core alone (29.1 points a year) from the slice.
- **Rebalancing** (the 7 trials of family `core-sleeve-rebalancing`). Between the sides: a never, b annual, c monthly, d5 a 5-point band, d10 a 10-point band. The contribution goes by bucket shortfall in b, c, d5 and d10, and at fixed 70/30 and 55/45 in a. Two new contribution rules: e sends it to the side below target with no transfer, and g splits it between the sides by their shortfall only, buying the core at 55/45, with the 5-point band. f, "the contribution rebalances 70/30 and 55/45", is d5, the rule in use. The tool gained `transfer="monthly"` and `contrib_mode="side"` for this study (commit 1368cc7).
- **Choice rule (frozen).** A configuration is admissible if its maximum drawdown on LONG and on REAL is no more than 3 points deeper than the current rule's. The admissible configuration with the highest LONG CAGR wins only if it beats the current rule at paired P 0.95 (monthly log-return difference, 5,000 stationary paths, mean block 12 months); otherwise the current rule stays.
- **Integrity**, all exact: LOGVOL at 30% at D+1 close reproduces portfolio/006's LONG and REAL rows (difference 0.0), the next open reproduces its addendum 2 row (0.0), and the account at 0% with no cost, tax or contribution is the core bought and held (4e-16).

## Registered hypotheses

| hypothesis | claim | result | holds |
|---|---|---|---|
| H1 | LONG: account above the core and SPY at P 0.95, max DD not below -55% | P 1.00 and 1.00; -37.4% | yes |
| H2 | 10-year windows: account above the core and SPY in 90% or more | 100% and 100% | yes |
| H3 | 20-y bootstrap: P(DD < -55%) at most 5% and P(beats core) at least 80% with the edge; at most 50% without | 1.9%, 99.7%; 34.5% | yes |
| H4 | no rebalancing rule beats the current one under the choice rule | the best admissible (b, annual) has P 0.78 | yes |
| H5 | f and g differ by less than 0.30 points of LONG CAGR | 0.27 points | yes |
| H6 | a (never) lets the slice go above 60% and has a DD 5 points deeper | share up to 100%, DD 13.0 points deeper | yes |
| H7 | the account beats the core at cost x3, D+2, tax 22.5% and from every entry date | gaps +7.1 to +7.8 under stress, +6.6 to +9.5 by entry date | yes |
| H8 | the account's excess over the core fails the DSR at the family's n | p 0.99 | yes |

H5 holds by 0.03 points of margin.

## Q1: the account against the alternatives

After the single 15% tax, 10,000 USD + 1,000 USD a month. P is the paired probability that the account ends ahead of that row.

| LONG 1988-2026 | CAGR | IRR | Sharpe | Sortino | max DD | worst year | Ulcer | longest underwater | P(account ahead) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Account** | **23.2%** | 23.3% | 0.85 | 1.19 | -37.4% | -17.5% | 10.7% | 3.1 y | |
| Core alone | 15.0% | 14.7% | 0.64 | 0.91 | -46.9% | -27.2% | 10.3% | 4.7 y | 1.00 |
| SPY | 11.3% | 10.4% | 0.52 | 0.73 | -55.1% | -36.7% | 13.4% | 6.6 y | 1.00 |
| QQQ | 14.6% | 13.8% | 0.54 | 0.78 | -83.0% | -41.7% | 36.7% | 14.9 y | 1.00 |
| 60/40 | 8.7% | 7.8% | 0.57 | 0.80 | -33.2% | -18.1% | 6.6% | 4.2 y | 1.00 |
| M4UX at 30% | 18.5% | 18.6% | 0.73 | 1.04 | -45.7% | -20.3% | 12.4% | 3.8 y | 1.00 |
| ADAPTIVE at 30% | 23.0% | 23.1% | 0.84 | 1.18 | -38.3% | -18.7% | 11.1% | 3.1 y | 0.86 |
| AROON at 30% | 23.4% | 23.4% | 0.77 | 1.08 | -44.5% | -27.3% | 13.5% | 3.8 y | 0.47 |

| | REAL 2011-2026: CAGR | max DD | INTRA 2016-2026: CAGR | max DD |
|---|---:|---:|---:|---:|
| **Account** (next open) | **26.8%** | -31.6% | **31.1%** | -31.5% |
| Core alone | 16.9% | -34.3% | 20.6% | -34.3% |
| SPY | 13.7% | -33.7% | 14.7% | -33.7% |
| QQQ | 17.9% | -35.1% | 18.8% | -35.1% |
| 60/40 | 9.1% | -21.5% | 9.2% | -21.3% |
| ADAPTIVE at 30% (D+1 close) | 26.1% | -32.2% | 29.1% | -32.0% |

The 476,000 USD contributed from 1988 end at 229 million after tax in the account, against 19.8 million in the core alone and 5.9 million in SPY. The account paid 23.1 million of tax along the way; the core alone and SPY never sell, so they pay all of theirs at liquidation. Only 60/40 has a shallower drawdown than the account, and it earns 14.5 points a year less. The account's longest stretch under a previous peak is 3.1 years, against 6.6 for SPY. On the Ulcer index, which weighs the depth of every drawdown by its length, the account is about level with the core (10.7% and 10.3%).

![The account and its benchmarks](assets/fig01-equity-long.png)

![Drawdowns](assets/fig02-drawdown-long.png)

## Q2: rolling windows

A fresh account (10,000 USD + 1,000 USD a month, after tax) starts on each first session of a month. The windows overlap: 347 ten-year windows hold about four independent decades.

| | windows | account median CAGR | worst | core worst | SPY worst | account worst DD | above core | above SPY | above QQQ | above 60/40 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 years | 407 | 23.9% | 3.0% | -0.4% | -6.8% | -38.5% | 97% | 100% | 93% | 100% |
| 10 years | 347 | 24.6% | 10.3% | 3.3% | -3.4% | -38.9% | 100% | 100% | 95% | 100% |
| 15 years | 287 | 23.0% | 17.0% | 9.5% | 3.8% | -39.4% | 100% | 100% | 100% | 100% |
| 20 years | 227 | 22.7% | 17.0% | 9.7% | 4.8% | -39.4% | 100% | 100% | 100% | 100% |

From 10 years on, no start date left the account behind the core, SPY or 60/40; over 5 years it trailed the core in 3% of the starts. In 10-year windows the account's drawdown is shallower than SPY's in 80% and than the core's in 87%. Against ADAPTIVE and AROON it is ahead in about half the windows (63% and 49% over 10 years), which is the tie of study 006 again.

![Median rolling CAGR](assets/fig03-rolling-median.png)

## Q3: Monte Carlo

The same 5,000 paths for every account, with contributions included. Transfers inside the bootstrap pay no tax (Caveats).

| 20 years | P(DD < -55%) | P(beats core) | P(beats SPY) | final, 5th pct | median | 95th pct | IRR 5th pct | median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Account, full edge** | 1.9% | 99.7% | 99.9% | 1.42M | 5.05M | 18.98M | 14.7% | 24.4% |
| Account, half the edge | 5.6% | 87.6% | 97.7% | 0.75M | 2.51M | 9.03M | 9.7% | 19.1% |
| Account, no edge | 13.9% | 34.5% | 75.6% | 0.43M | 1.31M | 4.41M | 5.0% | 14.1% |
| Core alone | 2.9% | | 90.3% | 0.60M | 1.53M | 4.08M | 7.8% | 15.3% |
| SPY | 6.7% | 9.7% | | 0.41M | 0.96M | 2.05M | 4.6% | 11.6% |
| QQQ | 45.8% | 49.3% | 82.5% | 0.38M | 1.52M | 5.87M | 3.9% | 15.2% |
| 60/40 | 0.0% | 1.6% | 7.2% | 0.42M | 0.67M | 1.04M | 4.7% | 8.7% |
| AROON at 30% | 11.6% | 98.8% | 99.7% | 1.27M | 5.43M | 24.08M | 13.8% | 25.0% |

| account, P(beats core) | 10 years | 20 years | 30 years |
|---|---:|---:|---:|
| full edge | 97.6% | 99.7% | 100.0% |
| half the edge | 79.6% | 87.6% | 92.9% |
| no edge | 38.6% | 34.5% | 31.1% |
| P(DD < -55%), no edge | 6.2% | 13.9% | 20.4% |

With the edge, a longer horizon makes the account more certain to finish ahead. Without it, a longer horizon makes it less certain and makes a breach of -55% more likely. Even with no edge, the account beats SPY in 76% of 20-year paths, and the core alone beats SPY in 90%. The full-edge rows assume that the slice keeps its 1988-2026 edge, which was itself the basis of its selection; in my reading the half-edge and no-edge rows are the more prudent planning cases.

![Investor IRR after 20 years](assets/fig04-mc-irr-20y.png)

## Q4: rebalancing

After tax. LONG trades at D+1 close and REAL at the next open; P is against the current rule (d5) on LONG.

| rule | CAGR LONG | max DD LONG | CAGR REAL | max DD REAL | slice share (min-max) | transfers a year | turnover a year | P(above d5) | admissible |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| a never (fixed contribution) | 34.7% | -50.4% | 34.9% | -45.6% | 21%-100% | 0 | 9.4 | 0.998 | no |
| b annual | 23.9% | -39.4% | 26.9% | -34.2% | 19%-66% | 1.0 | 3.0 | 0.78 | yes, best |
| c monthly | 23.2% | -38.0% | 26.5% | -34.1% | 23%-43% | 12.0 | 3.2 | 0.29 | yes |
| **d5 = f: band 5, by bucket (in use)** | **23.3%** | **-37.4%** | **26.8%** | **-31.6%** | 25%-35% | 2.4 | 2.9 | | yes |
| d10 band 10 | 23.3% | -36.7% | 26.5% | -32.9% | 20%-40% | 0.6 | 2.8 | 0.61 | yes |
| e directed, never sells | 34.4% | -50.4% | 30.7% | -42.0% | 23%-100% | 0 | 9.4 | 0.999 | no |
| g band 5, by side | 23.5% | -35.8% | 26.7% | -31.3% | 25%-35% | 2.6 | 2.9 | 0.70 | yes |

Turnover is the value traded (the slice's own trades, the transfers and the tax sales) over the mean equity. Most of it is the slice's own trades, so it barely moves between the banded rules.

- **The registered answer: keep d5** (H4). The best admissible rule, the annual transfer, earns 0.69 points more on LONG at P 0.78, with a drawdown 2.0 points deeper on LONG and 2.6 on REAL. It also lets the slice drift to 66% between transfers, and on REAL it is ahead at P 0.55. The deflated Sharpe of its excess over d5 at n = 7 is p 0.92.
- **The central question: the contribution may rebalance only the 70/30** (H5). g splits the contribution between the sides and buys the core at 55/45. It earns 0.27 points more than d5 on LONG (P 0.70), 0.05 points less on REAL, and has a drawdown 1.6 points shallower on LONG and 0.3 on REAL. The two cannot be told apart; H5 measures only the CAGR gap, and it passes by 0.03 points. g has the shallower drawdown in the point estimates. It is also simpler to run: one order into the core at 55/45 rather than deciding which fund is short.
- **Without a sale the slice takes over** (H6). Without a sale (a, e) the slice, which earns more than the core (29 points a year more on average, the bootstrap's edge), grows to nearly the whole account: its share reaches 100%. The 34.7% and 34.4% CAGRs come from a slice share that grows along the way, with a -50% drawdown. Those runs paid 1.51 and 1.37 billion of tax on a much larger account. It is admissible under no reading of this account.
- **What the recommendation costs.** d5 sells about 2.4 times a year between the sides. Over 1988-2026 it paid 23.1 million in tax on a 229 million ending account. The annual transfer paid 28.4 million and the monthly one 27.0 million, so the band is also the cheapest of the rules that keep the slice near 30%. Against the annual transfer, the band gives up 0.69 points of CAGR (not significant) for a 2-point shallower drawdown.

![Rebalancing rules](assets/fig05-rebalancing.png)

## 1968-87: another rule on another index (descriptive)

| ERA 1968-04 to 1987-12 | CAGR | IRR | Sharpe | max DD | worst year |
|---|---:|---:|---:|---:|---:|
| Account (core with C2 proxy, LOGVOL on the S&P into UPRO) | 14.1% | 13.8% | 0.38 | -49.6% | -31.5% |
| Account, core with C3 (zero managed-futures excess) | 11.8% | 11.6% | 0.28 | -52.6% | -34.1% |
| Core alone (C2) | 15.1% | 14.0% | 0.44 | -48.3% | -25.8% |
| SPY | 9.5% | 10.5% | 0.18 | -44.9% | -26.5% |
| 60/40 | 9.0% | 9.9% | 0.16 | -29.3% | -15.1% |

In this era the account trails its own core (P 0.34 that it is ahead) and its drawdown is deeper. In 1987 it fell -41.9% against the core's -28.3%. It still beats SPY in return (P 0.83). This is the S&P version of the rule on a synthetic 3x S&P, not LOGVOL on the Nasdaq, and portfolio/006 addendum 3 reports smaller edges for every rule on the S&P. The managed-futures leg is a proxy (portfolio/005 reports a correlation of 0.56 with KMLM). The run changes the index, the core's managed-futures leg and the era at once, so it cannot say which of them removes the edge. The table says that the slice's edge is not a law of markets; it does not say what this account would have done.

![1968-87](assets/fig06-era.png)

## Robustness (Q5)

| LONG | account CAGR | account DD | core CAGR | gap |
|---|---:|---:|---:|---:|
| base | 23.25% | -37.4% | 14.99% | +8.26 |
| cost x2 | 22.95% | -38.5% | 14.98% | +7.97 |
| cost x3 | 22.77% | -38.6% | 14.98% | +7.79 |
| one session later (D+2) | 22.13% | -39.1% | 14.99% | +7.14 |
| tax 0% | 25.15% | -36.4% | 14.99% | +10.16 |
| tax 22.5% | 22.23% | -37.9% | 14.99% | +7.24 |

| entry (fresh account to 2026-11-06) | account CAGR | core CAGR | SPY CAGR | account DD | core DD | SPY DD |
|---|---:|---:|---:|---:|---:|---:|
| 2000-01-03 | 20.5% | 13.9% | 8.2% | -38.7% | -47.1% | -55.1% |
| 2003-01-02 | 24.4% | 17.0% | 11.3% | -38.6% | -47.0% | -55.1% |
| 2008-01-02 | 25.1% | 15.8% | 11.1% | -36.3% | -46.9% | -51.9% |
| 2011-02-23 | 26.3% | 16.9% | 13.7% | -32.3% | -34.3% | -33.7% |
| 2015-01-02 | 26.2% | 18.2% | 13.3% | -32.1% | -34.3% | -33.7% |

The 2000 entry is the account on RSSTSIM only, with no proxy, and it keeps a 6.6-point lead over the core.

| crash (peak to trough of the S&P 500) | account | core | SPY | 60/40 |
|---|---:|---:|---:|---:|
| 1987 (ERA only, another rule) | -41.9% | -28.3% | -32.8% | -19.9% |
| 2000-02 | -21.1% | -31.0% | -47.4% | -22.7% |
| 2008 | -31.0% | -40.9% | -55.1% | -33.2% |
| 2020 | -27.5% | -34.0% | -33.7% | -18.6% |
| 2022 | -20.2% | -11.7% | -18.0% | -17.0% |

The account fell less than the core in 2000-02, 2008 and 2020 and more in 2022.

**Overfit.** The seven gates ran on the account's daily excess over the core alone (REAL, before tax). PBO (over the seven rebalancing rules) is 0.40, walk-forward 8 of 8, bootstrap interval of the Sharpe [0.19, 1.55], cost stress and the out-of-sample block pass. The deflated Sharpe fails at the family's n of 138,396,128 (p 0.99), as does the 3-month forward stress. That makes 4 of 5 required gates. The slice is the survivor of a search counted in that family, so the honest prior is the bootstrap's no-edge row, not the history.

## Conclusion / what I'd run

The account in use keeps the edge study portfolio/006 bought it for. It earns 6.6 to 9.5 points a year over its own core after tax, depending on the entry date, and is ahead in every 10-year window since 1988. That lead survives cost, delay and tax. The drawdown advantage is less steady: over the full LONG run it is 9.5 points shallower than the core's and 17.7 shallower than SPY's, but from the 2011 and 2015 entries only about 2 points shallower than the core's, and in 2022 the account fell more than the core. It is also all historical: the deflated Sharpe at the honest n fails. With no edge left in the slice, the account beats the core in only a third of the 20-year paths, and with half the edge in 88%. The forward record from 2026-12-15 is where the edge gets tested.

For rebalancing, keep what is in place: a 5-point band between the sides, and the contribution to the side below target. Whether the contribution also steers GDE against RSST cannot be told apart in the data (0.27 points, P 0.70); splitting it by side only is simpler and had the shallower drawdown. A band of 10 points or an annual transfer is within noise. What must not be dropped is the sale: without it the slice ends as nearly the whole account.

## Caveats

- **The RSST proxy failed its registered correlation bar.** Over 2000-2023 the proxy against RSSTSIM has a monthly correlation of 0.747 (bar 0.80) and a tracking error of 13.5% a year. Its CAGR is 0.9 points lower and its drawdown 6.7 points deeper, both within their bars. The owner chose to keep LONG from 1988 after seeing this (`meta.yaml` `proxy_gate_outcome`, commit 0a933c1). Over the overlap the proxy erred on the conservative side; before 2000, where it stands alone, the sign of its error is unknown. The 2000 entry runs on RSSTSIM alone.
- **The history is in-sample.** LOGVOL, its 30% weight and the 55/45 core were chosen in studies portfolio/002 and /006 on these same years, so Q1, the rolling windows and the full-edge bootstrap confirm what the choice was based on; freezing the settings here does not make the history out of sample. The forward record from 2026-12-15 is the first test.
- **The gates read REAL only.** PBO, walk-forward and the bootstrap interval ran on the account's excess over the core from 2011, before tax (about 16 years), while the headline numbers are LONG's 39 years after tax.
- **Simulated history.** Before 2022-2023 both core funds, and before 2010 the slice's legs, are simulations; on LONG the slice trades at D+1 close because there are no opens.
- **The windows overlap**, and the bootstrap draws 30-year paths from 39 years of data: the 30-year percentiles repeat the same few decades.
- **The bootstrap charges no tax on transfers** and takes each side's returns already after its own tax (the tool's limit). The bootstrapped account is therefore slightly flattered against the never-selling core and SPY.
- **Time underwater as a share of sessions** (about 90% for every account in `results/tables.md`) counts every session below the last peak, so on daily data it says little; the longest spell is the readable figure.
- **The rebalancing DSR** was registered as "the choice-rule winner's excess over d5". The winner is d5 itself, so its excess would be zero. It is read instead on the best admissible other rule (b, annual), a reading decided after the first run, before the code was committed.
- **The full run was made three times.** The first full run wrote `summary.json` and then failed while writing the tables. The second wrote the figures, with an identical `summary.json`. The third changed only the rebalancing DSR reading above; every other number was identical, since the run is deterministic.
- **H5 holds by 0.03 points.**
- **The tax engine** keeps one average cost per side, where the Brazilian rule has one per asset in the account; this moves the year a gain is realized, not its total (portfolio/002).

## Reproduce

```sh
uv run python studies/portfolio/007-account-in-use/src/proxy.py      # the proxy gate, seconds
systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0 --working-directory="$PWD" -E PATH="$PATH" \
  uv run python studies/portfolio/007-account-in-use/src/run.py        # about 3 minutes; --smoke sizes it, --tables rebuilds the tables
uv run pytest -p no:cacheprovider studies/portfolio/007-account-in-use/tests
```

## References

- Studies portfolio/002 (the account and its engine), portfolio/005 (the managed-futures proxy of 1968-87), portfolio/006 (the slice, the shadows, the execution and the S&P rules), trend-sleeve/014 (LOGVOL), return-stacking/000 and static-leverage/002 (the core funds and the RSST proxy).
- Bailey, Borwein, Lopez de Prado and Zhu, "The Probability of Backtest Overfitting" (2017); Bailey and Lopez de Prado, "The Deflated Sharpe Ratio" (2014); Politis and Romano, "The Stationary Bootstrap" (1994).
