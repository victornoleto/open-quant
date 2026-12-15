---
title: "The tactical slice shoot-out: under a high-risk objective frozen before the run (the highest after-tax CAGR with the account's drawdown no deeper than -55% and P 0.95 over the M4UX), Aroon(180) at 30% wins by 0.1 point over Adaptive Trend on log volatility, a tie the data cannot separate, bought with a drawdown 7 points deeper"
slug: portfolio/006-tactical-sleeve-shootout
date: 2026-12-15
status: published
language: en
origin_post: null
series: portfolio
asset_class: [us-equity, letf, treasuries, managed-futures]
topics: [core-sleeve, tactical-sleeve, letf, trend, objective, drawdown, bootstrap, pbo, dsr, tax]
related: [portfolio/002-core-plus-m4ux, trend-sleeve/005-aroon-vs-sma200, trend-sleeve/007-tqqq-dipbuy-shield, trend-sleeve/012-public-rules-vs-sleeve, trend-sleeve/014-adaptive-trend, composer/001-blend4-to-m4ux]
---

# The tactical slice shoot-out: seven rules at 20% and 30% of the account in use, under a high-risk objective

## TL;DR

- **The registered decision is Aroon(180) +-60 (study trend-sleeve/005's full rule) at 30% of the account.** From 1988 to 2026, after the single 15% tax, 5 bps a side and a D+1 close, the account makes 23.4% a year with a maximum drawdown of -44.5%, against 18.5% and -45.7% for the M4UX at 30% (P 0.999). On the REAL window from 2011 it makes 25.4% with -44.4%. The drawdown being bought: -60% at the 5th percentile of the bootstrap and -27% in its worst calendar year (LOGVOL at 30%: -50.5% and -17.5%).
- **The win is a tie, and the runner-up has much less risk.** LOGVOL (study trend-sleeve/014's Adaptive Trend with the volatility on log returns) at 30% makes 23.2% with -37.4% (REAL: 26.3%, -32.3%). Aroon is ahead by 0.14 points of CAGR on LONG at P 0.53 (not registered, descriptive), and behind on REAL (P 0.30). For that 0.14 point Aroon carries a drawdown 7 points deeper, a Sharpe of 0.77 against 0.85, a slice that loses 90% on its own (LOGVOL: 56%) and a 12% chance of breaching -55% in 20 bootstrapped years (LOGVOL: 2%).
- **10 of the 12 challenger accounts are admissible.** Every Nasdaq rule (Aroon, TAT-NDXDIP-MACRO, ADAPTIVE, LOGVOL, MED44) beats the M4UX at P 0.99 or more on LONG at both weights, keeps the account above -55%, and stays ahead at 3x cost, one session later and on REAL. Only the base slice (SMA200 +-2% of SPY into UPRO) is not: it trails the M4UX by 1.7 and 2.4 points.
- **The overfit is the usual one.** The PBO of the 14 accounts is 0.17, but the winner's excess over the M4UX fails the deflated Sharpe at the family's n of 138 million trials (p 1.00) and at n = 14 alone (p 0.61), and its bootstrap interval spans zero: 3 of the 5 required gates pass. On the S&P before 1986 Aroon's slice makes 0.9% a year against 6.9% for T-bills.
- **Decision (addendum, after the results):** the slice moves from the M4UX to **LOGVOL at 30%**, the lower-risk end of the tie. The pick among the tied rules is post hoc; leaving the M4UX is the robust part. From 2026-12-15 it is tracked out of sample against M4UX, ADAPTIVE and AROON shadows (`addendum.yaml`), and trades at the next open (addendum 2), which on 2011-2026 cannot be told apart from the next close (+0.45 points, P 0.70).

## Why

Five rules have been held or proposed for the slice of the account: the SMA200 +-2% of SPY into UPRO (studies trend-sleeve/000 to /004, portfolio/000), Aroon (trend-sleeve/005), the M4UX (composer/001, portfolio/002, the slice held until this study), TAT-NDXDIP-MACRO (trend-sleeve/007, a shadow) and Adaptive Trend (trend-sleeve/014, draft). Aroon, TAT-NDXDIP-MACRO, Adaptive Trend and MED44 (trend-sleeve/012) were judged by study trend-sleeve/004's swap rule, whose third clause refuses a drawdown more than 2 points deeper than the base's. That clause alone stopped MED44 (5.3 points deeper); with a failed bootstrap gate it stopped Aroon (2.5) and TAT-NDXDIP-MACRO (3.8). I accept a deeper drawdown for more return in this slice, so this study states a high-risk objective, freezes it before the run, and runs every past candidate under it in the account I actually hold.

## Data & method

- **The account** is study portfolio/002's, unchanged: 55% GDE / 45% RSST bought once (return-stacking/000's funds, the real ETFs spliced onto their simulations), the slice beside it, a 5-point band between the sides, 10,000 USD at the start and 1,000 USD a month to the side below target, and one 15% tax on the realized result of both sides, paid the next January, no loss carried (`oq_tools.tactical.core_sleeve.simulate_account`). The slice's orders cost 5 bps a side, trade only when a weight moves by more than 5 points, and are filled at the close of the session after the signal (D+1 close). CAGR and drawdown are read on the time-weighted unit curve after tax.
- **The candidates** run their source study's frozen configuration, loaded from that study's files and never edited: BASE and TAT-NDXDIP-MACRO (trend-sleeve/007), AROON (trend-sleeve/005's full rule: Aroon(180) +-60 on the Nasdaq-100 into TQQQ, SQQQ while off, a volatility trim into TMF and an RSI bounce entry, as its author published them), M4UX (composer/001 through portfolio/002's loaders), ADAPTIVE and LOGVOL (trend-sleeve/014 and its addendum), and MED44 (trend-sleeve/012), the best rule of studies 010 to 013 against the base by the frozen rule in `meta.yaml` (+3.23 points at P 0.998 in ruler P; studies 010 and 011 never ran ruler P).
- **The windows.** LONG, 1988-01-04 to 2026-11-06 (portfolio/002's long panel: simulated funds before the ETFs) decides; REAL, 2011-02-23 to 2026-11-06, is the real-ETF window. The slice alone runs on the Nasdaq from 1987 and on the S&P from 1962 (the S&P versions of ADAPTIVE and Aroon, into UPRO).
- **The objective (frozen in `meta.yaml`, chosen by me before the run).** A (candidate, weight) pair is admissible if (a) the account's maximum drawdown is no deeper than -55% on LONG and on REAL; (b) P(CAGR above the M4UX account at the same weight) on LONG is at least 0.95 (paired stationary bootstrap of the monthly log-return difference, 5,000 paths, mean block 12 months); and (c) the CAGR gap over the M4UX stays above zero on REAL, at 3x cost and one session later. The winner is the admissible pair with the highest CAGR on LONG. PBO, DSR, the gates, the bootstrap paths, the eras and the tax stress are reported and do not veto.
- **Integrity.** The base slice in portfolio/000's final portfolio reproduces that study's curve to 1.4e-8; the M4UX at 30% with portfolio/002's exact account reproduces its IRR, CAGR and drawdown exactly (both panels); the account at 0% equals the core bought and held to 4e-16; every candidate's weights add up to 1; and ADAPTIVE's weights do not change when its inputs are cut (12 cuts).

## Registered hypotheses

| hypothesis | claim | holds |
|---|---|---|
| H1 | ADAPTIVE at 30% is admissible | yes |
| H2 | the winner's LONG drawdown is between -40% and -55% | yes (-44.5%) |
| H3 | on REAL every one of the 14 accounts clears -55% | yes (deepest -44.4%) |
| H4 | MED44 is not admissible | **no**: admissible at both weights |
| H5 | PBO of the 14 accounts below 0.5 | yes (0.166) |
| H6 | the winner's excess over the M4UX fails the DSR at the family's n | yes (p 1.00) |
| H7 | on the S&P in 1962-85 the base makes less than T-bills + 2 points and ADAPTIVE less than T-bills | **no**: base 11.7%, ADAPTIVE 7.0%, T-bills 6.9% |
| H8 | the winner keeps -55% in 80% of the bootstrap paths and beats the M4UX in 60% | yes (88%, 97%) |

## The 14 accounts

After the single 15% tax, 5 bps a side, D+1 close; gap and P against the M4UX at the same weight on LONG.

| account | CAGR LONG | max DD LONG | Sharpe | worst year | CAGR REAL | max DD REAL | gap (pp) | P | admissible |
|---|---|---|---|---|---|---|---|---|---|
| M4UX 20% (reference) | 17.5% | -44.4% | 0.72 | -20.1% | 19.9% | -33.6% | | | |
| BASE 20% | 15.9% | -39.7% | 0.65 | -20.6% | 17.9% | -34.5% | -1.67 | 0.04 | no |
| AROON 20% | 20.5% | -44.7% | 0.75 | -20.6% | 22.4% | -40.5% | +2.93 | 0.996 | yes |
| TAT 20% | 20.0% | -45.2% | 0.75 | -25.7% | 22.1% | -36.4% | +2.43 | 0.997 | yes |
| ADAPTIVE 20% | 20.5% | -39.1% | 0.81 | -16.6% | 23.1% | -32.3% | +2.93 | 1.000 | yes |
| LOGVOL 20% | 20.6% | -38.6% | 0.81 | -16.4% | 23.1% | -33.4% | +3.06 | 1.000 | yes |
| MED44 20% | 20.1% | -45.9% | 0.76 | -30.2% | 24.0% | -39.3% | +2.57 | 0.994 | yes |
| M4UX 30% (reference) | 18.5% | -45.7% | 0.73 | -20.3% | 21.5% | -33.2% | | | |
| BASE 30% | 16.1% | -39.3% | 0.64 | -23.8% | 18.4% | -33.7% | -2.38 | 0.05 | no |
| **AROON 30%** | **23.4%** | -44.5% | 0.77 | -27.3% | 25.4% | -44.4% | +4.86 | 0.999 | **yes, winner** |
| TAT 30% | 22.4% | -45.3% | 0.77 | -25.0% | 24.5% | -37.7% | +3.87 | 0.997 | yes |
| ADAPTIVE 30% | 23.0% | -38.3% | 0.84 | -18.7% | 26.1% | -32.2% | +4.46 | 1.000 | yes |
| LOGVOL 30% | 23.2% | -37.4% | 0.85 | -17.5% | 26.3% | -32.3% | +4.72 | 1.000 | yes |
| MED44 30% | 22.2% | -47.6% | 0.77 | -33.3% | 27.0% | -42.7% | +3.64 | 0.991 | yes |

![Return against drawdown of the 30% accounts](assets/fig08-account-risk.png)

The objective is decided by a CAGR ranking among the admissible pairs, and the top three are within 0.4 points. Measured with the same paired bootstrap (not registered, descriptive), AROON 30% over LOGVOL 30% has P 0.53 on LONG and 0.30 on REAL; over ADAPTIVE 30%, 0.60 and 0.33. The data cannot tell them apart in return; they differ in risk.

![CAGR against maximum drawdown](assets/fig03-cagr-vs-drawdown.png)

![Value of one unit of the account](assets/fig01-equity-long.png)

![Drawdown of the account](assets/fig02-drawdown-long.png)

## The drawdown being bought

- **On the history (LONG).** AROON at 30%: -44.5% maximum, -27.3% in the worst calendar year, -25.7% in 2000-02, -40.1% in 2007-09 and -21.3% in 2022. LOGVOL at 30%: -37.4%, -17.5%, -21.1%, -31.0% and -20.2%. The M4UX at 30%: -45.7%, -20.3%, -39.6%, -38.4% and -16.4%.
- **In the bootstrap** (5,000 paths of 20 years drawn in stationary blocks of 63 sessions from the 1988-2026 rows, the same paths for every account, 10,000 USD + 1,000 USD every 21 sessions): AROON 30% stays above -55% in 88.4% of the paths (median -44.5%, 5th percentile -60.2%; median IRR 25.0%) and beats the M4UX in 96.8%. LOGVOL 30%: 98.1% (median -36.8%, 5th percentile -50.5%; median IRR 24.4%), and beats the M4UX in 99.0%.
- **The slice on its own** (target 1, no contribution, after tax, Nasdaq from 1987): Aroon 31.0% with -89.8%, -62% in 2000-02; LOGVOL 40.2% with -55.6%, -5% in 2000-02; the M4UX 22.9% with -76.4%. The account's band rebalances into a falling slice, so a deeper slice drawdown is also more money moved into it at the bottom.
- **The M4UX's own drawdown is deeper here than in portfolio/002** (-45.7% against -38.4% at 30%): study portfolio/002 filled its orders at the next open, which on the long panel (no opens) is the signal's own close; this study fills at the close of the next session. At D+2 the M4UX account falls to -56.0% on LONG.

## Decision (addendum)

Registered in `addendum.yaml` after the report draft: the account's slice becomes LOGVOL at 30% in place of the M4UX at 30%. The reason is the tie above. AROON's 0.14-point CAGR lead over LOGVOL has a paired P of 0.53 on LONG and 0.30 on REAL, and LOGVOL has the shallower drawdown on every reading. The choice is made after seeing the results, so this study's statistics do not validate LOGVOL over AROON, ADAPTIVE or TAT. What they do support is leaving the M4UX.

- **From 2026-12-15 everything is out of sample.** The account is tracked against three shadows at 30% (M4UX, ADAPTIVE, AROON) and reviewed at the end of 2027 and 2028, re-running this study's account on the forward window only, with no re-tuning.
- **Stop and review** if the account falls more than 55% from its peak after 2026-12-15, or if LOGVOL's slice trails the M4UX shadow by more than 10 points cumulative at a review date.
- **State at registration** (bars to 2026-12-11): the Nasdaq-100 is 6.7% under its SMA200, and the trend has been off since 2026-11-20, when the dip state was stopped out. TMF is under its own band, so the rule's target is 100% T-bills. The switch therefore sells the M4UX's legs (a realized result under the single 15% tax) and parks the slice in T-bills until the rule turns on.

## Execution (addendum 2)

`addendum2.yaml` (commit 235bc55, registered before its run) runs the owner's account at three fills: 55% GDE / 45% RSST, LOGVOL at 30%, 5 bps and the single 15% tax. Addendum 1 traded at the next close. The three fills are the next close (D1_CLOSE), the next open (D1_OPEN), and a decision at 15:30 New York time traded at that day's close (T1530_MOC). The 15:30 decision comes from study trend-sleeve/014's addendum 2. It reads the Nasdaq-100 through QQQ's 30-minute bars, which exist from 2016, so the decision window is 2016-01-04 to 2026-11-06 (INTRA). SAME_CLOSE trades at the close the decision reads, so it is an optimistic bound, not a fill. LOGVOL's legs get the real funds' opens (level x open / close of the day's bar). The D1_CLOSE run equals this study's REAL row exactly. Numbers: `results/execution.md`.

| fill | REAL 2011-2026: CAGR after tax | max DD | worst year | INTRA 2016-2026: CAGR after tax | max DD | gap vs D1 close (pts) | P(above D1 close) |
|---|---:|---:|---:|---:|---:|---:|---:|
| D1 close (addendum 1) | 26.33% | -32.3% | -17.7% | 29.22% | -32.0% | | |
| **D1 open** | 26.78% | -31.6% | -14.3% | 31.14% | -31.5% | +1.92 | 0.999 |
| 15:30, traded at the close | — | — | — | 29.10% | -32.7% | -0.13 | 0.453 |
| same close (bound, not executable) | 26.46% | -34.2% | -15.5% | 31.21% | -32.3% | +1.98 | 0.991 |

At 4x and 6x the cost (20 and 30 bps a side; the multiplier also hits the core's trades), D1 open makes 26.30% and 25.88% on REAL, against 26.33% for D1 close at 5 bps (H11 falls). The sleeve trades about 8 times a year at every fill.

- **By the registered rule the execution becomes the next open** (H9 holds, H10 falls). The open beats the next close on INTRA at P 0.999 with a drawdown 0.5 points shallower. The 15:30 decision does not beat the next close.
- **The edge of the open is not established.** The rule decides on INTRA, and the slice-alone run of study trend-sleeve/014 had already shown that the open led there (`seen_before`). Over 2011-2026 the open's lead shrinks to 0.45 points at P 0.70. On the slice alone, year by year (`slice_by_year` in `results/execution.json`), the open trailed the next close in 4 of the 5 years from 2011 to 2015 and led in 7 of the 10 from 2016 to 2025. In the point estimates the open is not worse on REAL by any reading (CAGR, drawdown, worst year), provided the opening spread stays below about 20 bps a side (at 20 bps it is 26.30% against 26.33%).
- **The 15:30 comparison rests on a few years.** On the slice alone the same-close bound ends 2025 53% richer than the 15:30 decision, while 2020 and 2026 go the other way (0.90 and 0.85) and most other years are within 2%. The gap is a few volatile stretches, not a steady cost.
- **In practice:** decide on the close of t, trade at the open of t+1 with limit orders near the opening price, not market orders into the opening auction. The simulation fills exactly at the open; limit orders were not tested and carry a risk of not filling. This is the execution of the forward record from 2026-12-15.

## The rules on each index (addendum 3)

`addendum3.yaml` (commit 8a4b21a, registered before its run) puts the seven rules on the Nasdaq-100 and on the S&P 500, each beside the index held and its 3x fund held, under the slice-alone account (100% in the rule, 5 bps, D+1 close, the 15% tax). It is descriptive: the settings are the frozen ones, nothing is selected and the account does not change. SMA200 on the Nasdaq is QQQ's own average into TQQQ; BASE elsewhere in this report is the S&P version. The M4UX has no S&P version. A hold never realizes a gain, so "sold at the end" charges it the tax it postponed. Numbers: `results/indices.md`.

### Nasdaq-100, 1987-01-02 to 2026-11-06

| rule | CAGR | CAGR sold at the end | max DD | Sharpe | worst year | 10-year windows above QQQ | 2011-2026: CAGR / max DD |
|---|---|---|---|---|---|---|---|
| LOGVOL | 40.2% | 39.9% | -55.6% | 0.87 | -35.6% | 100% | 46.6% / -50.4% |
| ADAPTIVE | 40.1% | 39.8% | -55.6% | 0.87 | -36.2% | 100% | 45.8% / -50.4% |
| MED44 | 34.3% | 34.0% | -63.1% | 0.77 | -52.2% | 100% | 47.2% / -61.6% |
| TAT | 33.0% | 32.7% | -83.8% | 0.74 | -49.0% | 100% | 38.3% / -59.7% |
| AROON | 31.0% | 30.7% | -89.8% | 0.70 | -65.1% | 99% | 39.8% / -67.3% |
| M4UX | 22.9% | 22.8% | -76.4% | 0.64 | -41.6% | 99% | 30.6% / -39.8% |
| SMA200 | 18.0% | 17.9% | -85.0% | 0.53 | -53.7% | 79% | 24.5% / -63.3% |
| **QQQ held** | 14.5% | 14.1% | -83.0% | 0.54 | -41.7% | n/a | 17.9% / -35.1% |
| TQQQ held | 12.1% | 11.7% | -100.0% | 0.50 | -91.8% | 58% | 36.4% / -81.7% |

![Growth of one dollar on the Nasdaq-100](assets/fig04-ndx-growth.png)

![Return against drawdown on the Nasdaq-100](assets/fig05-ndx-risk.png)

- **Every rule beat QQQ, and TQQQ held did not** (12.1% against 14.5%, with a drawdown of practically everything in 2000-09).
- **The drawdown is what separates them.** ADAPTIVE, LOGVOL, MED44 and the M4UX fell less than QQQ's -83.0%; TAT, the SMA200 and Aroon fell as much or more.
- **From 2011 the bar is higher:** TQQQ held made 36.4%, above the SMA200 and the M4UX.

### S&P 500, 1962-01-02 to 2026-11-06

| rule | CAGR | CAGR sold at the end | max DD | Sharpe | worst year | 10-year windows above SPY | 1987-2026: CAGR / max DD | 2011-2026: CAGR / max DD |
|---|---|---|---|---|---|---|---|---|
| LOGVOL | 17.1% | 17.0% | -65.4% | 0.49 | -47.6% | 78% | 23.7% / -65.4% | 27.9% / -58.2% |
| ADAPTIVE | 17.1% | 16.9% | -65.4% | 0.49 | -48.0% | 78% | 23.8% / -65.4% | 27.6% / -58.5% |
| TAT | 15.6% | 15.5% | -82.0% | 0.46 | -46.0% | 62% | 20.7% / -82.0% | 25.0% / -61.2% |
| SMA200 | 13.9% | 13.8% | -79.9% | 0.43 | -49.2% | 72% | 14.7% / -79.3% | 18.7% / -58.5% |
| MED44 | 12.8% | 12.7% | -87.5% | 0.39 | -70.1% | 64% | 16.2% / -87.5% | 16.3% / -76.8% |
| **SPY held** | 10.5% | 10.2% | -55.1% | 0.42 | -36.7% | n/a | 11.2% / -55.1% | 13.7% / -33.7% |
| UPRO held | 8.3% | 8.1% | -98.5% | 0.33 | -86.0% | 36% | 12.0% / -98.5% | 27.1% / -76.8% |
| AROON | 5.0% | 4.8% | -95.3% | 0.25 | -77.8% | 42% | 7.0% / -95.3% | 11.5% / -83.0% |

![Growth of one dollar on the S&P 500](assets/fig06-spx-growth.png)

![Return against drawdown on the S&P 500](assets/fig07-spx-risk.png)

- **Five of the six rules beat SPY in return and none had a shallower drawdown.** The best Sharpe is 0.49 against SPY's 0.42.
- **Aroon lost to SPY and to UPRO held.** Its settings come from the Nasdaq.
- **The edge is smaller and less steady than on the Nasdaq:** the best rule was above SPY in 78% of the 10-year windows, against 100% above QQQ. The windows overlap, so they are far fewer independent cases than the count suggests.

## Robustness

The stressed columns are LONG gaps, to be read against the LONG column; REAL is the other window.

| at 30%, gap over the M4UX (pp) | LONG | REAL | cost 2x | cost 3x | D+2 | tax 0% | tax 22.5% |
|---|---|---|---|---|---|---|---|
| AROON | +4.86 | +3.90 | +5.52 | +6.03 | +5.57 | +5.22 | +4.50 |
| TAT | +3.87 | +3.04 | +4.38 | +4.81 | +5.21 | +4.29 | +3.94 |
| ADAPTIVE | +4.46 | +4.67 | +5.03 | +5.57 | +5.06 | +5.22 | +4.38 |
| LOGVOL | +4.72 | +4.87 | +5.11 | +5.50 | +5.07 | +5.13 | +4.51 |
| MED44 | +3.64 | +5.49 | +3.97 | +4.26 | +4.73 | +4.45 | +3.38 |

- **Cost and delay hurt the M4UX more than the challengers**: every gap widens at 3x cost and D+2. The gaps hold from each entry date (2000, 2003, 2011, 2015: `results/tables.md`).
- **Overfit.** PBO of the 14 accounts on REAL before tax, 16 blocks: 0.166. The seven gates on AROON 30%'s daily excess over the M4UX at 30% (before tax, REAL): PBO, walk-forward (7 of 8), cost stress and the out-of-sample block pass; the deflated Sharpe fails at the family's n (p 1.00) and at n = 14 (p 0.61), the bootstrap interval of the Sharpe is [-0.28, 1.14], and the forward stress fails. Every candidate is the survivor of its own study's search, counted in the family `leveraged-sleeve-signal` (138,396,128 trials).
- **Eras.** On the S&P from 1962 to 1985 (slice alone, after tax) the base makes 11.7%, ADAPTIVE on the S&P 7.0%, Aroon on the S&P 0.9% (with -89.6%), T-bills 6.9%. The Nasdaq rules' edge is a Nasdaq edge of 1987-2026; the S&P before 1986 does not repeat it, and for Aroon it reverses.

## Conclusion / what I'd run

The registered answer is **Aroon(180) at 30%**: about +4.9 points a year over the M4UX at 30% after tax from 1988, with an account drawdown of about -45%. Read beside its neighbours, though, the objective picked the top of a three-way tie in return, and the one with the most risk: LOGVOL at 30% earns the same within noise (P 0.53 for Aroon on LONG, 0.30 on REAL) with a drawdown 7 points shallower, a far better slice-alone history (no -90% leg) and a sixth of the chance of breaching -55% in the bootstrap. The objective as frozen ranks on CAGR alone, so I report Aroon as its result. The account moves to **LOGVOL at 30%** (Decision, `addendum.yaml`): it clears every clause by a wide margin, and the drawdown it buys is about -37% on the history and -50% at the 5th percentile of 20-year paths. That choice was made after seeing the results, so it is not this study's verdict; it is registered and tracked out of sample from 2026-12-15. The move out of the M4UX itself is the robust finding: five different Nasdaq rules beat it at P 0.99 or more on LONG, at both weights, and stay ahead through cost, delay and on REAL. Aroon's excess fails the deflated Sharpe at the honest n, and the other four, LOGVOL included, were not put through the gates against the M4UX here, so the edge is historical, not established.

The account as held from 2026-12-15: 55% GDE / 45% RSST and LOGVOL at 30%, decided on the close and traded at the next open with limit orders (addendum 2; limit orders untested). The open is the registered pick, but over 2011-2026 it cannot be told apart from the next close. Being late is what costs: trading at the close two sessions after the signal cost the slice 10.0 points a year against the next open (LOGVOL on the real TQQQ, 2010-2026; study trend-sleeve/014, addendum 2).

## Fund due diligence (Rule 6)

The account held from 2026-12-15 (Decision) keeps GDE and RSST (the core) and LOGVOL's legs: TQQQ, TMF and T-bills, held as BIL. The figures are quoted from the due diligence of the studies that read them, all within a month; TMF was read for this study.

| Fund | Role | Expense ratio | Net assets | Source | Risks and notes |
|---|---|---|---|---|---|
| GDE | 55% of the core | 0.20% net | US$357.8M on 2026-12-09 | WisdomTree's GDE page, read 2026-12-10 (study portfolio/002) | US-listed gold futures and US large-cap equities on the same dollar, through a subsidiary; live only since 2022-03-17; no notice of closure |
| RSST | 45% of the core | 0.99% | US$521.7M on 2026-12-10 | [issuer page](https://www.returnstackedetfs.com/rsst-return-stacked-us-stocks-managed-futures/), read 2026-12-14 (study return-stacking/005) | 1 USD of US large-cap equity plus 1 USD of trend-following managed futures per 1 USD; live only since 2023-09-05; no notice of closure |
| TQQQ | LOGVOL's 3x leg | 0.94% gross, 0.78% net; the page's waiver ran through 2026-09-30, so the net figure is unconfirmed | US$29.87B (page price block 2026-12-09) | ProShares' TQQQ page, read 2026-12-10 (study portfolio/002) | 3x the daily Nasdaq-100 return; other holding periods differ materially; swaps and futures; no notice of closure |
| TMF | LOGVOL's bond leg while TMF is above its band | 0.90% (no gross/net split or waiver shown) | US$1.76B (no as-of date; page checked 2026-12-15) | [stockanalysis.com, TMF](https://stockanalysis.com/etf/tmf/), an aggregator, read 2026-12-15; the issuer's page refused (HTTP 403) | 3x the daily ICE BofA US Treasury Bond (20+ Y) index; inception 2009-04-16; very long duration at 3x, so a rate rise costs about three times a long Treasury fund; exposure method not shown by the aggregator; no notice of closure, merger or reverse split on the page |
| BIL | LOGVOL's T-bill leg | 0.1352% gross | US$52.51B on 2026-12-08 | SPDR's BIL page, read 2026-12-10 (study portfolio/002) | tracks the Bloomberg 1-3 Month U.S. Treasury Bill Index; no notice of closure |

## Caveats

- **Simulated history.** Before 2010-2011 every slice leg and, before 2022-2023, both core funds are simulations (portfolio/002's and the source studies' splices). SQQQ and TMF in the Aroon rule are the store's leveraged modifiers on QQQSIM and TLTSIM, not the real funds, even on REAL.
- **One correction after the first run.** `validation.dsr.ledger_rows` was registered as 32 (the family's row count); the gate reads a snapshot of the whole ledger, so it was set to 90 (commit a66c737; two overlapping commits put the correction into the code commit instead of its own). The family n, the bars and the objective did not change, and the DSR does not veto. The results commit (fe239a2) also replaced the core in the Nasdaq slice-alone runs with T-bills (no core exists before 1988, and it holds nothing at target 1), as `meta.yaml` registers, and added the post hoc pairwise P's.
- **H3's check in the code** (`shootout.py`) reads the seven 30% accounts only; the registered claim covers all 14, and the 20% accounts' deepest REAL drawdown is -40.5%, so all 14 clear -55%.
- **A timing smoke** (seven account runs, no statistic read) ran after the pre-registration was written and staged, before its commit finished (the pre-commit suite takes several minutes).
- **The post hoc pairwise P's** (Aroon against LOGVOL and the others) are not registered; they describe the tie and do not change the decision.
- **The tax engine** keeps one average cost per side, where the Brazilian rule has one per asset in the account; this changes the year a gain is realized, not its total (portfolio/002).
- **Execution (addendum 2).** The next open won the registered comparison on a window where it was already known to lead; on 2011-2026 the open and the close cannot be told apart. 15:30 is measured only from 2016, through QQQ as the Nasdaq-100 proxy, and the open is charged 5 bps a side: at about 20 bps its lead on REAL is gone.
- **Tickers other than the five funds above.** UPRO, SPXU, SQQQ, PSQ, ZROZ and IEF (the other candidates' legs) appear only as history and in the untraded shadows; none is recommended or kept, and no due diligence was done for them.

## Reproduce

```sh
systemd-run --user --scope uv run python studies/portfolio/006-tactical-sleeve-shootout/src/run.py   # about two minutes; figures need kaleido outside a pipe
uv run python studies/portfolio/006-tactical-sleeve-shootout/src/execution.py   # addendum 2; needs study trend-sleeve/014's 30m bars of QQQ, TQQQ and TMF in the store
systemd-run --user --scope uv run python studies/portfolio/006-tactical-sleeve-shootout/src/indices.py   # addendum 3, seconds
uv run pytest -p no:cacheprovider studies/portfolio/006-tactical-sleeve-shootout/tests
```

`--tables` rebuilds `results/tables.md` from `results/summary.json` with no run.

## References

- Studies portfolio/002 (the account and the M4UX), trend-sleeve/004 (the swap rule this objective replaces), trend-sleeve/005, /007, /012 and /014 (the candidates), composer/001 (the M4UX) and portfolio/000 (the base's final portfolio).
- Bailey, Borwein, Lopez de Prado and Zhu, "The Probability of Backtest Overfitting" (2017); Bailey and Lopez de Prado, "The Deflated Sharpe Ratio" (2014); Politis and Romano, "The Stationary Bootstrap" (1994).
