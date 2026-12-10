---
title: "A 30% M4UX sleeve lifts a 55 GDE / 45 RSST core from 14.7% to 21.6% IRR after tax (1988-2026; 17.2% to 22.7% on real ETFs) with a shallower worst year on the long panel, but with no sleeve edge it beats the core in only 42% of 10-year paths, and the acceptance bootstrap (62.6%) and the tax rule of selling GDE against RSST (+12.6% tax, bar 20%) do not pass"
slug: portfolio/002-core-plus-m4ux
date: 2026-12-10
status: published
language: en
series: portfolio
asset_class: [us-etf, letf, managed-futures, gold]
topics: [core-sleeve, tax, rebalancing, tactical]
related: [composer/001-blend4-to-m4ux, return-stacking/000-return-stacked-core, portfolio/000-return-stacking-final-portfolio]
---

# A 30% M4UX sleeve lifts a 55 GDE / 45 RSST core from 14.7% to 21.6% IRR after tax (1988-2026; 17.2% to 22.7% on real ETFs) with a shallower worst year on the long panel, but with no sleeve edge it beats the core in only 42% of 10-year paths, and the acceptance bootstrap (62.6%) and the tax rule of selling GDE against RSST (+12.6% tax, bar 20%) do not pass

**TL;DR**

- **The sleeve improves the core, on both panels (H1 holds).** One account, 10,000 USD at the start and 1,000 USD a month, after the single 15% tax: the core alone (55 GDE / 45 RSST) has an IRR of 14.7%, Sharpe 0.645 and maximum drawdown -46.9% from 1988; the 70/30 account has 21.6%, 0.825 and -38.4% (+6.9 points of IRR, +0.181 Sharpe, +8.6 points of drawdown). On the real ETFs from 2011-02-23: 17.2%, 0.793 and -34.3% against 22.7%, 0.985 and -32.8%.
- **The return rises in a straight line with the share; the drawdown is U-shaped (H2, H3 hold).** The IRR goes from 14.7% (0%) to 36.2% (100%) in steps of 1.7 to 2.4 points; the shallowest drawdown is at 20% (-37.1%) and the sleeve alone has -62.8%. On the real panel the drawdown is flat (-32.7% to -34.3%) up to 100%, because the real history has no 2000-2002.
- **The transfer rule matters, the contribution rule does not, and the tax rule fails its bar (H5 fails).** With no transfer the sleeve's share reaches 99.3% (target 30%). Fixed or shortfall contribution differ by 0.03 points of IRR, the band and the annual transfer by 0.53 points. Selling GDE against RSST costs 12.6% more tax and 0.06 points of IRR, below the registered 20% (the legacy: +40%).
- **The gain is a bet on the sleeve's edge (H6 holds, as registered).** In 3,000 resampled 10-year paths the 30% account beats the core alone in 96.3% with the historical edge, 79.2% with half of it and 42.4% with none. The acceptance bootstrap of the legacy (P(improves) at least 70%) gives 62.6% (H4 fails, as the legacy's 62%): the Sharpe improves in 99.5% of the paths, the drawdown in 62.8%.
- **Gates: 4 of 5 required pass at the family's n of 2,959 (H9 holds).** Only the deflated Sharpe fails (p = 0.264); the forward-stress monitoring gate also fails (-10.3% over the last 3 months to 2026-11-06). In the window after the trees' last edit (about three years, descriptive) the core alone is ahead of the 70/30 account (IRR 23.4% against 23.0%, Sharpe 1.09 against 0.99).

## Why

The portfolio in use is not two studies glued together: it is one account. 70% sits in a return-stacked core (GDE and RSST, never sold to rebalance), 30% in a tactical sleeve (the M4UX of composer/001: TQQQ, PSQ, ZROZ and BIL, a few dozen trades a year). A 5 point band moves money between the two when the sleeve's share leaves 25% to 35%; each month's contribution goes to the side below its target; and the 15% tax is paid once, on the realized result of the two sides together. The legacy (reports 03 and 06 of the tactical-backtester) ran this account before the sleeve's rules were re-estimated and before the tax was in the account's engine.

This study joins studies of two groups: the core of return-stacking/000 and the sleeve of composer/001 (which chose the M4UX among the 2,699 rule trees and 242 configurations of the family `composer-catalog-decay`). It asks five things (A to E in `meta.yaml`): does the sleeve improve the core after tax; how much sleeve; which transfer and contribution rules matter; does the gain survive when the sleeve's historical edge is taken away; and what is the risk and the robustness. The bars are registered in `meta.yaml` (commit 95b8ad6) before any account was simulated.

## Data & method

- **The account** (`oq_tools.tactical.core_sleeve.simulate_account`, tool 9 of the queue): core 55 GDE / 45 RSST bought at the first close and never sold (except in one configuration); the sleeve's daily target weights (an order at the next open only when a weight moves by more than 5 points, 5 bps a side); target 30%, `band` 5 points, 1,000 USD a month by shortfall (split by how far each bucket is below its target), one 15% tax on the sum of the two sides' realized results, paid on the first session of the next year, no loss carried. Metrics are of the time-weighted curve (`unit`: contributions are not returns) after the tax; the IRR is the investor's, liquidated at the end after the tax on the unrealized gain. The sleeve enters as weights, not as a curve (tool 10), so the cost and the tax of the M4UX's own orders are inside the account.
- **The core:** return-stacking/000's `build_funds(rsst="long")`: the real GDE (from 2022-03-17) and RSST (from 2023-09-06) spliced by returns onto GDESIM and RSSTSIM (from 1999-12-31) and, before it, onto static-leverage/002's proxy (SPY + KMLM - cash less 0.99% a year; KMLMSIM, a simulated index, from 1987-12-31). The sleeve: composer/001's `m4ux_weights`, loaded from that study's files; its trees are read there by store id. Nothing here is copied or edited.
- **Two panels.** *Long:* 1988-01-04 to 2026-11-06 (9,786 sessions), the sleeve in simulated series (TQQQSIM, QQQSIM short, ZROZSIM, CASHX) with the order filled at the signal day's close (no opens: optimistic). *Real:* 2011-02-23 to 2026-11-06 (3,951 sessions), the sleeve in real ETFs with the next open. The end is the last session BIL and SHY share (composer/001's); the 15 later sessions are not used. Neither panel has a missing close or open in any account column.
- **18 configurations** (`n_trials`): 11 shares (0% to 100%, base rule) and 7 rules at 30% (fixed + never, shortfall + never, fixed + annual, shortfall + annual, fixed + band 5, shortfall + band 10, shortfall + band 5 with the core rebalanced at 5 points). They enter the family `composer-catalog-decay` (2,941 + 18 = 2,959). Not trials: entry dates, the 29 rolling windows, crashes, costs, delay, the Monte Carlo and the benchmarks.
- **Identities, both exact:** the account at target 1 with no contribution reproduces composer/001's M4UX net equity (largest relative gap 0.0); at target 0 with no tax, cost or contribution it is the 55/45 bought-and-held core (4e-16).
- Every number below is in `results/summary.json` (tables in `results/tables.md`). The run takes about 30 seconds and is deterministic.

## The account: the sleeve against the core alone (H1)

| | IRR | Sharpe | Max DD | Worst year |
|---|---:|---:|---:|---:|
| Long panel, core alone (0%) | 14.7% | 0.645 | -46.9% | -27.2% |
| Long panel, 70/30 (in use) | 21.6% | 0.825 | -38.4% | -11.3% |
| Long panel, sleeve alone (100%) | 36.2% | 0.872 | -62.8% | -29.3% |
| Real panel, core alone | 17.2% | 0.793 | -34.3% | -10.1% |
| Real panel, 70/30 | 22.7% | 0.985 | -32.8% | -10.4% |
| Real panel, sleeve alone | 34.8% | 1.071 | -34.3% | -13.4% |
| QQQ, same contribution and tax (long / real) | 13.8% / 17.0% | 0.54 / 0.82 | -83.0% / -35.1% | |
| SPY, same contribution and tax (long / real) | 10.4% / 12.9% | 0.52 / 0.74 | -55.1% / -33.7% | |

The 70/30 account ends at 7.8 times the core alone over 1988-2026 (relative equity, long) and 2.1 times from 2011; over rolling 5-year holdings it is ahead of the core in 95% (long) and 100% (real) of the windows (`telltale`), of QQQ in 85% and 90%, of SPY in 97% and 100%. The late 1990s are the weak stretch: against QQQ the ratio falls for years, to 0.52 on 2000-03-13, and recovers in the crash (figure 7). The tax paid over the 38 years by the 70/30 account is 12.9M against a final value of 141.6M; the core alone pays none during the run (it never sells; its tax drag below is the tax on the unrealized gain at liquidation).

![Value of one unit after tax](assets/fig02-equity.png)

![Drawdowns](assets/fig03-drawdowns.png)

## How much sleeve (H2, H3)

Long panel, after tax (full table for both panels in `results/tables.md`):

| Sleeve | IRR | Sharpe | Max DD | Worst year | Real share (min-max) | Transfers/yr |
|---:|---:|---:|---:|---:|---:|---:|
| 0% | 14.7% | 0.64 | -46.9% | -27.2% | | 0.0 |
| 10% | 17.1% | 0.73 | -40.0% | -18.4% | 6%-15% | 0.3 |
| 20% | 19.4% | 0.79 | -37.1% | -9.8% | 15%-25% | 0.8 |
| 30% | 21.6% | 0.83 | -38.4% | -11.3% | 25%-35% | 1.4 |
| 50% | 26.3% | 0.87 | -43.4% | -13.4% | 45%-55% | 2.1 |
| 70% | 30.4% | 0.88 | -52.5% | -19.6% | 65%-75% | 1.4 |
| 100% | 36.2% | 0.87 | -62.8% | -29.3% | | 0.0 |

The IRR is strictly increasing (H3 holds). The smallest drawdown is at 20% (-37.1%) and the one at 100% is 25.7 points deeper (H2 holds, the bar was 10). The Sharpe flattens near 60% to 70% (0.88). The legacy chose 30% because it keeps the drawdown close to the core's: here it is 8.6 points shallower than the core's and 1.3 points deeper than the minimum. On the real panel the drawdown is nearly flat across the share (-32.7% to -34.3%) because the sleeve's worst stretch, 2000-2002, is not there.

![The share of the sleeve](assets/fig01-sweep.png)

**The legacy's acceptance bootstrap fails, as it did (H4).** Resampling the daily returns of the 30% and the 0% accounts together (2,000 stationary resamples, mean block 20), `improves` (a Sharpe higher by 0.02 without a deeper drawdown, or a drawdown shallower by 1 point without a lower Sharpe) holds in 62.6% (bar 70%; the legacy 62%). The Sharpe is higher in 99.5% of the paths, the drawdown shallower in 62.8%: the sleeve almost always raises the return per unit of risk, but only in six paths of ten does it also lower the worst drawdown.

## Transfer and contribution rules (H5)

30% sleeve, long panel:

| Rule | IRR | Sharpe | Max DD | Real share (min-max) | Transfers/yr | Tax paid |
|---|---:|---:|---:|---:|---:|---:|
| shortfall + band 5 (in use) | 21.6% | 0.83 | -38.4% | 25%-35% | 1.4 | 12.9M |
| fixed + never | 31.7% | 0.92 | -54.6% | 19%-99% | 0.0 | 474.6M |
| shortfall + never | 31.0% | 0.91 | -54.1% | 22%-99% | 0.0 | 386.7M |
| fixed + annual | 22.1% | 0.83 | -41.6% | 20%-56% | 1.0 | 15.3M |
| shortfall + annual | 22.1% | 0.83 | -42.5% | 22%-57% | 1.0 | 15.4M |
| fixed + band 5 | 21.6% | 0.82 | -37.8% | 25%-35% | 1.5 | 13.0M |
| shortfall + band 10 | 22.0% | 0.83 | -37.4% | 20%-40% | 0.4 | 13.2M |
| shortfall + band 5 + core band 5 | 21.6% | 0.82 | -40.5% | 25%-35% | 1.3 | 14.5M |

- **Without a transfer it is not a 30% sleeve (H5a holds).** The sleeve earns about twice the core, the contribution does not hold it back, and its share goes to 99.3%; the 31% IRR is "it became the sleeve", with a -54% drawdown.
- **Fixed against shortfall contribution: a tie** (0.03 points of IRR, H5b holds). **Band 5 against annual:** 0.53 points of IRR (H5c holds); the annual transfer earns 0.5 points more and its share swings from 22% to 57%; the band keeps it inside 25% to 35% and its drawdown is 4 points shallower.
- **Selling GDE against RSST (H5d fails by its bar).** It pays 12.6% more tax in total than the base rule (bar: at least 20%; the legacy 40%) and lowers the IRR by 0.06 points, so it does not help; the registered tax threshold is not met, and H5 fails as a whole.

![Share drift](assets/fig04-share-drift.png)

## The one tax (H10)

The IRR without the tax less the IRR with it is 2.3 points a year for the 70/30 account (long panel; 2.4 real), against 0.6 (1.3 real) for the core alone and 5.7 for the sleeve alone: at most 3.0 and larger than the core's (H10 holds). The drag rises with the share because the sleeve realizes gains every year; the core's own drag is the tax on its unrealized gain when it is liquidated at the end, since it never sells during the run.

## Does it depend on the sleeve's edge? (H6)

Joint bootstrap (`joint_bootstrap`; the daily returns of the core alone and the sleeve alone, resampled together in blocks of 20 sessions, 3,000 paths, 10 years, 1,000 USD every 21 sessions, band 5 points). "Half the edge" and "no edge" take from the sleeve half and all of the mean daily difference to the core.

| Share | Historical edge | Half the edge | No edge | Historical, 20 years | No edge, 20 years |
|---:|---:|---:|---:|---:|---:|
| 10% | 96% | 80% | 44% | 100% | 43% |
| 30% | 96.3% | 79.2% | 42.4% | 100% | 39% |
| 50% | 96% | 77% | 40% | 99% | 35% |
| 100% | 94% | 71% | 33% | 99% | 25% |

At 30% the bars hold (at least 90% with the edge, at most 50% without it; the legacy 98% and 43%), and the gain falls to a coin flip, slightly worse, without the sleeve's historical edge: the sleeve is a bet that the rules keep some of it. The 30% account's 10-year distribution is 218k at the 5th percentile, 456k median and 988k at the 95th (core alone: 162k, 309k, 601k); a drawdown deeper than 40% happens in 16% of the paths (core alone 21%). The sleeve was selected among 2,941 configurations and composer/001 (a draft) finds its edge weak after the trees' last edit; this study's own post-edit window (Robustness) agrees. The no-edge column is the honest prior.

![Monte Carlo](assets/fig06-monte-carlo.png)

## Risk (H7)

At 30% the sleeve accounts for 43.3% of the variance of the two-sided portfolio (bar 30%: it is the riskier side; the account's annual volatility is 23.3% and the sleeve's beta on the core 1.08). The correlation between the two is 0.574 over all days, 0.373 on the core's down days and 0.119 on the core's worst 5% (H7 holds): the diversification is real exactly when the core is falling. Both sides are long US stocks; the gain comes from when the sleeve is out, not from a different asset. The sleeve's worst stretch is 2000-2002 and the core's 2007-2009, so a moderate mix has a shallower worst case than either (crashes below).

| Sleeve | 1990 | 1998 | 2000-02 | 2007-09 | 2018 | covid | 2022 | 2025 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0% | -11% | -14% | -31% | -41% | -18% | -34% | -12% | -21% |
| 30% | -21% | -18% | -33% | -18% | -20% | -23% | -6% | -26% |
| 100% | -43% | -28% | -48% | 57% | -23% | 3% | 3% | -35% |

The 30% account falls more than the core in 1990, 1998, 2000-02, 2018 and 2025 and less in 2007-09, covid and 2022.

## Rolling 10-year windows (H8)

29 starts (the first session of January 1988 to 2016), each its own account. The 30% account has a higher IRR than the core alone in all 29 (H8 holds): median 20.4% against 12.7%, worst window 12.9% against 6.1%; the median maximum drawdown is -31.9% against -34.8%, the worst -39.3% against -47.2%.

![Rolling windows](assets/fig05-windows-10y.png)

## Robustness

- **The gates (H9 holds: 4 of 5 required).** On the 30% account's net curve, real panel, at n = 2,959: PBO (over the 18 configurations) 0.311 passes; walk-forward 8 of 8 windows positive passes; the bootstrap lower bound of the Sharpe (0.43) passes; the Sharpe at costs x2 and x3 stays above 1.0 and passes; **the deflated Sharpe fails** (p = 0.264 at the family's n; p = 0.010 at n = 18 alone, a description with no bar). Of the monitoring gates, the 12-month out-of-sample block passes (+7.5%) and the 3-month forward stress fails (-10.3% to 2026-11-06). The power of the five required gates for a true Sharpe of 0.97 at this n is 0.1% (the lookup's closest cell, 10 years, Sharpe 0.8, n 100,000): the gates are not built to pass a strategy chosen among thousands.
- **Costs, delay, same close (30% / 100%).**

| Panel | Share | Base IRR (Sharpe) | Costs x2 | Costs x3 | One session late | Same close |
|---|---:|---:|---:|---:|---:|---:|
| Long | 30% | 21.6% (0.83) | 21.0% (0.80) | 20.3% (0.78) | 18.6% (0.73) | 21.6% (0.82) |
| Long | 100% | 36.2% (0.87) | 33.8% (0.83) | 31.5% (0.78) | 25.5% (0.68) | 36.2% (0.87) |
| Real | 30% | 22.7% (0.98) | 21.8% (0.95) | 21.4% (0.94) | 22.3% (0.96) | 24.6% (1.05) |
| Real | 100% | 34.8% (1.07) | 32.6% (1.02) | 30.3% (0.96) | 33.1% (1.01) | 42.0% (1.23) |

  The 70/30 account loses 3.0 points a year of IRR to a one-session delay on the long panel (the sleeve alone 10.7) and 0.4 on the real one. The same-close order (the sleeve fills at the signal day's own close) is optimistic on the real panel (+1.9 points at 30%, +7.2 at 100%) and is not a result to rely on. The core alone does not move with the sleeve's cost or delay.
- **Entry dates.** The 30% account beats the core alone from every start tested: 1988 (21.6% against 14.7%), 2000 (22.1% against 15.3%, Sharpe 0.81 against 0.62), 2011 (22.7% against 17.2%) and 2019 (25.7% against 21.4%, drawdown -32.8% against -34.3%).
- **The window after the trees' last edit** (2023-10-10 to 2026-11-06, real panel, descriptive, about three years): **the core alone wins.** The core alone has an IRR of 23.4%, Sharpe 1.093 and maximum drawdown -22.2%; the 70/30 account 23.0%, 0.993 and -25.0%; the sleeve alone 19.5%, 0.654 and -31.9% (against 34.8% and 1.071 over the whole real panel). In the stretch the trees can no longer have been fitted to, the sleeve neither adds return nor lowers the drawdown; the registered bars do not include this window, and it is a short one, but it is the same warning the no-edge Monte Carlo gives.

![Telltale](assets/fig07-telltale.png)

## Hypotheses

| | Hypothesis | Measured | Verdict |
|---|---|---|---|
| H1 | The sleeve improves the core (+3.0 points IRR, +0.08 Sharpe, drawdown not deeper by 2 points, both panels) | long +6.9 / +0.181 / +8.6 points; real +5.5 / +0.192 / +1.5 points | holds |
| H2 | U-shaped drawdown (minimum at 10-40%, 100% at least 10 points deeper) | minimum at 20% (-37.1%), 100% is 25.7 points deeper | holds |
| H3 | IRR strictly increasing with the share | smallest step +1.7 points | holds |
| H4 | Acceptance bootstrap P(improves) at least 70% | 62.6% | **fails** |
| H5 | Transfer matters, contribution does not (a to d) | a, b, c hold; d: +12.6% tax against the bar of +20% | **fails** |
| H6 | Beats the core at least 90% with the edge, at most 50% without | 96.3% and 42.4% | holds |
| H7 | Sleeve at least 30% of the variance; worst-5%-day correlation below the all-days one | 43.3%; 0.119 against 0.574 | holds |
| H8 | Beats the core in at least 90% of the 29 10-year windows | 29 of 29 | holds |
| H9 | Fewer than 5 of 5 required gates at n = 2,959 | 4 of 5 (the deflated Sharpe fails) | holds |
| H10 | Tax drag at most 3.0 points and above the core's | 2.3 points against 0.6 | holds |

## What changed vs the legacy study

The legacy (reports 03 and 06 of the tactical-backtester) reports the same account; its numbers are for parity only (`results/parity.csv`, 52 rows).

| | Legacy | Rebuilt | Why |
|---|---|---|---|
| 70/30, long, after tax: IRR / Sharpe / drawdown | 20.9% / 0.80 / -35% | 21.6% / 0.825 / -38.4% | The sleeve is composer/001's M4UX (trees as they stand today, TQQQ-only form) on the market store, and the tax is the repository's engine on both sides, once on the sum |
| Core alone, long, after tax | 14.6% / 0.64 / -47% | 14.7% / 0.645 / -46.9% | Same core (RSST before 2000 is a proxy in both) |
| 70/30 from 2011, real | 22.1% / 0.97 / -32% | 22.7% / 0.985 / -32.8% | |
| Sweep without tax (legacy 06): 30% / 100% IRR | 23.3% / 39.3% | 23.9% / 41.8% | Run only for parity (`sweep_no_tax.csv`) |
| Smallest drawdown | at 20% (-34%) | at 20% (-37.1%) | |
| Bootstrap at 30% | 62% | 62.6% | |
| Monte Carlo at 30%, 10 years (historical / half / none) | 98% / 82% / 43% (06); 95% / 76% / 43% (03) | 96.3% / 79.2% / 42.4% | |
| Risk share of a 20% sleeve; correlations | 28%; 0.56 / 0.36 / 0.13 | 43.3% at 30%; 0.574 / 0.373 / 0.119 | The share is for 30% here |
| Rules: selling GDE against RSST, extra tax | +40% | +12.6% | The bar of 20% registered before the run is not met |
| End of data | 2026-11 | 2026-11-06 | BIL and SHY end there; nothing was synced |
| Bonds bucket (IEF, TLT, ZROZ, BND) of report 06 | tested | not rebuilt | Out of scope in `meta.yaml` |
| M4UX-3 and M4UX-2, the four rules as sleeves | tested | not rebuilt | They are composer/001's |
| Tax on transfers inside the Monte Carlo | none | none | The tool resamples returns that are already net |

## Conclusion / what I'd run

The data support a 30% sleeve in this account only as a bet on the sleeve's edge. With the edge, the account beats the core alone in 96% of 10-year paths; with none it beats it in 42%, and the sleeve was chosen among thousands of configurations (the family's deflated Sharpe fails). What the data support without the edge is smaller than the headline: the diversification (the correlation with the core is 0.12 on its worst days) is measured over the whole history and does not need the edge, but the shallower drawdown and the Sharpe that rises in 99.5% of the bootstrap paths are historical readings with the edge inside, and in the window after the trees' last edit the 70/30 account's drawdown is deeper than the core's (-25.0% against -22.2%). What the data say about the rules: keep the band (or the annual transfer: a tie on IRR, the band keeps the share and the drawdown tighter); the contribution rule does not matter; do not sell GDE against RSST.

What I'd hold, for someone who believes the sleeve keeps some of its edge: the core and a sleeve no larger than the current 30% (without that belief, the core alone): 20% is the share with the smallest drawdown (the legacy's bootstrap passed it at 76%; this study did not rerun it), and in the window after the trees' last edit the core alone was ahead. The six funds (GDE, RSST, TQQQ, PSQ, ZROZ, BIL) have the due diligence below. This study does not change the other composer/001 caveats: that study's M4UX is a draft whose own robustness is not established.

## Fund due diligence (Rule 6)

The account holds GDE, RSST (the core) and TQQQ, PSQ, ZROZ and BIL (the sleeve). The pages were read on 2026-12-10, except as noted (within a month).

| Fund | Role | Expense ratio | Net assets | Source | Risks and notes |
|---|---|---|---|---|---|
| GDE | 55% of the core | 0.20% net | US$357.8M on 2026-12-09 | [WisdomTree GDE page](https://www.wisdomtree.com/investments/etfs/capital-efficient/gde), read 2026-12-10 | US-listed gold futures and US large-cap equities on the same dollar, through a subsidiary; leverage and reliance on quantitative models; live only since 2022-03-17; no notice of closure |
| RSST | 45% of the core | 0.99% net and gross | US$531.9M on 2026-12-08 | [Return Stacked ETFs](https://returnstackedetfs.com/), read 2026-12-10 | 1 USD of US large-cap equity plus 1 USD of a trend-following managed-futures overlay (run by ReSolve) per 1 USD; no fee waiver listed; live only since 2023-09-06; no notice of closure |
| TQQQ | 3x leg of the sleeve | 0.94% gross, 0.78% net; the page says the waiver runs through 2026-09-30, which has passed, so the net figure is unconfirmed | US$29.87B (no as-of date of its own; page price block 2026-12-09) | [ProShares TQQQ page](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq), read 2026-12-10 | 3x the daily Nasdaq-100 return; other holding periods differ materially; swaps and futures; no notice of closure |
| PSQ | the -1x hedge | 0.96% gross, 0.95% net (waiver through 2027-09-30) | US$603.1M (no as-of date of its own; page price block 2026-12-09) | [ProShares PSQ page](https://www.proshares.com/our-etfs/leveraged-and-inverse/psq), read 2026-12-10 | -1x the daily Nasdaq-100 return; the smallest fund of the six and rarely held (net-short days): check liquidity before sizing; no notice of closure |
| ZROZ | the long defense while above its SMA200 | 0.15% net | about US$1.91B (Yahoo Finance quote page, trailing returns dated 2026-12-08; the profile page had no data) | [Yahoo Finance ZROZ](https://finance.yahoo.com/quote/ZROZ/), read 2026-12-10 | long zero-coupon Treasury STRIPS: very long duration, so rate rises hurt; no notice of closure found; the issuer's page was not readable on 2026-12-10 |
| BIL | the cash leg | 0.1352% gross | US$52.51B on 2026-12-08 | [SPDR BIL page](https://www.ssga.com/us/en/individual/etfs/spdr-bloomberg-1-3-month-t-bill-etf-bil), read 2026-12-10 | tracks the Bloomberg 1-3 Month U.S. Treasury Bill Index; no notice of closure (the page footer's "Expiration Date" is an advertising code, not a fund event) |

## Caveats

- **Mostly simulated history.** The real GDE exists since 2022 and RSST since 2023; before that the core is GDESIM, RSSTSIM and, before 2000, a proxy built on KMLMSIM (itself simulated before 2020). The long panel's sleeve is constructed (TQQQ as TQQQSIM, the short PSQ from QQQSIM, ZROZ from ZROZSIM and BIL as CASHX) and fills at the signal day's close; the real panel is the honest reading from 2011.
- **A peak sample.** TQQQ's whole real life is a bull market; the real panel's QQQ returned 17% a year.
- **The sleeve was selected.** It is the product of a search of 2,699 trees and 242 configurations (composer/001, itself a draft). The Monte Carlo's no-edge column is the prior; resampling the past cannot create a crisis that did not happen.
- **The trees are a third party's private content.** A third party cannot reproduce the run without the private provider; `results/` holds our statistics only, and the sleeve is described only as "the M4UX of composer/001".
- **The tax is a model.** 15% of the realized result of the two sides together, no loss carried, one rate, in USD; the Monte Carlo resamples returns already net and charges nothing on the transfers.
- **A fixed contribution** is not adjusted for inflation; it matters in the 10-year windows, not in the 38-year run.
- **Execution:** 5 bps a side and the next open; slippage on size, financing of the leveraged funds and the broker's permissions are not modeled.
- **The sleeve's 15 sessions after 2026-11-06** (BIL and SHY end there) are not used.
- **Tickers other than the six funds above.** QQQ and SPY (benchmarks, QQQSIM and SPYSIM) and the simulated series appear only as history; none is recommended or kept, and no due diligence was done for them.

## Reproduce

```bash
uv run python studies/portfolio/002-core-plus-m4ux/src/run.py   # about 30 seconds under systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0; writes results/ and assets/
uv run python studies/portfolio/002-core-plus-m4ux/src/run.py --tables   # results/tables.md from results/summary.json, with no run
uv run pytest studies/portfolio/002-core-plus-m4ux/tests
```

The run needs the private provider in the store (the sleeve's trees, read by composer/001's code) and is deterministic (seed 0).

## References

- Studies this one joins: **return-stacking/000** (the core: GDE and RSST and their series), **composer/001** (the sleeve: the M4UX), and portfolio/000 (the group's earlier portfolio study, for the account's frame).
- The repository's `oq_tools.tactical.core_sleeve` (the account, `risk_split`, `joint_bootstrap`) and `oq_tools.validation`.
- Politis and Romano (1994), "The Stationary Bootstrap"; Bailey and Lopez de Prado (2014, the deflated Sharpe) and Bailey, Borwein, Lopez de Prado and Zhu (2017, the probability of backtest overfitting).
- The legacy reports 03 and 06 of the tactical-backtester (private, read-only), for the numbers in "What changed".
