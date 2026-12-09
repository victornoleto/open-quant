---
title: "The SPY 200-day +4%/−3% TQQQ rule against 762,960 alternatives: a point on a plateau, and a search that does not survive re-optimising"
slug: trend-sleeve/000-sma200-band-overfit
date: 2026-12-08
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1xgux66/the_spy_200sma_43_tqqq_rule_isnt_special_i_tested/
  id: 1xgux66
  date: 2026-10-27
series: trend-sleeve
asset_class: [us-equity, letf, treasuries]
topics: [moving-average, band, overfitting, pbo, reality-check, walk-forward, leveraged-etf]
related: [return-stacking/004-return-stacking-part2, foundation/002-relative-equity-vs-benchmark]
---

# The SPY 200-day +4%/−3% TQQQ rule against 762,960 alternatives: a point on a plateau, and a search that does not survive re-optimising

**TL;DR**

- **Yes, +4/−3 is a point on a flat plateau, and the data cannot tell it from its neighbours.** On SPY → UPRO / T-bills since 1928 every band pair with entry 0–5% and exit 0–4% makes 14.7–18.6% a year (99 cells); the plain SMA200 makes 17.1%, ±2% 17.9% and +4/−3 17.7%, so the bands are 0.6–0.7 points from the plain rule. In 1,000 bootstrapped histories the best of 289 band pairs beats +4/−3's real edge in 92.5% of them, and +4/−3 is the winner in 0.5%.
- **The rule was picked on the best window it could have had.** In the author's own 25-cell search (TQQQ / T-bills, 2010-02-11 to 2025-09-16) +4/−3 ranks 1st; before 2010 it ranks 6th, since the rule's post (2025-09-17 to 2026-11-27) 23rd of 25. In 2010–2025 the rule as people run it (QQQ as the off asset) makes 42.1% a year with a −60% drawdown, the same CAGR as holding TQQQ (42.1%, −82%).
- **The search as a whole is overfit.** Re-picking the best cell every January makes 11.9–14.2% on SPY → UPRO (1950 on) against 17.2% for the fixed SMA200, and −1.3% to 7.7% on QQQ → TQQQ (2000 on) against 13.1%. The probability of backtest overfitting is 0.59–0.65 on SPY → UPRO and 0.68–0.79 on QQQ → TQQQ; the rank correlation between the two eras (before 2000 and from 2000) is 0.25 on SPY → UPRO and −0.31 on SPY → TQQQ / QQQ.
- **One registered bar fails, and the post's sentence "none beats the plain SMA200" is too strong.** H4 expected White's Reality Check and Hansen's SPA to give p ≥ 0.05 in all ten universes by growth and by Sharpe. The Reality Check does (lowest p 0.235); the SPA does not: three of 40 tests fall below 0.05 (0.022 to 0.049, all in universes with a 2× fund), with no correction for running 40. That is about what chance gives, but it is not "p = 0.10–1.00".
- **Bands still have one real use: fewer trades** (0.9 and 1.5 switches a year against 5.5), and in the universes that start in 1962 and exit into IEF they are 2.8–3.6 points a year ahead of the plain SMA200 (17.0% for +4/−3 against 13.5% on SPY → UPRO / IEF); this study does not separate the effect of IEF from that of the later start, since the plain rule was ahead in 1928–1961. That is the whole benefit outside the setup the rule was picked on (in U9 and U10, where +4/−3 was picked, it is 2.8–3.9 points ahead of the plain SMA200); no rule passes the five required gates (the deflated Sharpe and the PBO fail), and the last 12 months cost −15% to −22% in each.

## Why

Post #18 on r/LETFs (2026-10-27) is the third of a four-post series. It starts from a popular rule, "SPY above its 200-day average plus 4% → TQQQ; below it minus 3% → QQQ", whose author said he picked the best-performing of 25 band pairs, and asks which parameters of a leveraged rotation around a moving average are a plateau and which are a search peak. Study return-stacking/004 had picked SMA200 ±2% for a UPRO sleeve by neighbourhood score among 128 settings without a formal overfitting test; this one runs the test, on the whole grid, with the new vectorised signal tools.

The question is **"is +4/−3 a point of luck on a flat plateau?"**. Eight hypotheses (H1 to H8) with numeric bars were registered in `meta.yaml` before the first run, together with the trial family (762,970 configurations), the power of the required gates and the tolerances for comparing with the post. They are tests of the rebuild: the bars were written after reading the post, so a pass confirms the post's reading on the rebuilt engine and a fail is a finding. The ledger row is in `studies/TRIALS.csv`.

## Data & method

- **Data**: the total-return series of the market store through `oq_data.store`: SPYSIM and QQQSIM (indexes), UPROSIM, SSOSIM, TQQQSIM and QLDSIM (the funds, simulated by the store's formula before their launches and real after), IEFSIM, CASHX (T-bills) and EFFRX (the funding rate), SMH, `SMH?L=2` (USD, the store's 2× SMH), VGT, FTEC, XLKSIM, SOXLSIM and TECLSIM for the sector pairs. The grids end on 2026-11-27, one month after the post's last session (2026-10-26).
- **The grid** per universe is 2 averages (SMA, EMA) × 11 lookbacks (50 to 300, step 25) × 17 entry bands (0 to 8%, step 0.5) × 17 exit bands (independent) × 4 confirmations (1, 2, 3 or 5 closes in a row) × 3 checks (daily, weekly, monthly) = **76,296 cells**, in ten universes (below), **762,960 in all**, asserted in the code.
- **The ten universes**: U1 SPY → UPRO / T-bills (1928), U2 SPY → SSO / T-bills (1928), U3 QQQ → TQQQ / T-bills, U4 QQQ → QLD / T-bills (both from 1987, 300 sessions after QQQSIM starts), U5 SPY → UPRO / IEF and U6 SPY → SSO / IEF (1962), U7 QQQ → TQQQ / IEF, U8 QQQ → QLD / IEF, U9 SPY → TQQQ / QQQ (the +4/−3 setup, 1986) and U10 SPY → TQQQ / T-bills (1986).
- **The rule**: the state is on when the close is above the average × (1 + entry band) and off when it is at or below the average × (1 − exit band), and holds in between; the average exists only after its full lookback (the first days are off). A confirmation of k closes needs k in a row on the other side (`oq_tools.signals.confirm`); a weekly or monthly check reads the state on the last session of the period and holds it. The decision at the close of t is traded at the close of t+1 and earns from t+2. Costs are 5 bps a side: one side for a switch into T-bills, two for IEF or QQQ; a window that starts in the off asset pays the entry on day 1. No tax in the grid.
- **Vectorised**: for each block of one average and one lookback the engine builds the T × 289 matrix of band states in one pass (`oq_tools.signals.trend.band_grid`), applies the confirmation, samples the checks, and turns the states into net returns by matrix algebra, with no loop over cells. It equals a per-cell reference loop to 1e-10 (tests), and the whole grid of a universe takes about a minute on 4 processes. Monthly log returns of the 76,296 cells are cached (untracked) and feed the tests below.
- **Metrics**: G, the mean log growth × 252; S, the Sharpe of the excess over T-bills; CAGR, maximum drawdown, Calmar, switches a year and the share of days on, over the whole window and in two eras (before 2000-01-01 and from it).
- **Plateau and neighbourhood**: the score of a cell is the average of its ±1 cube in the five-dimensional grid (Pardo); a cell is an isolated peak when it exceeds its neighbours' median by two scaled MADs. The **robust region R** (registered) is the top quartile of the neighbourhood score in both eras, by G and by S, in U1 and U3 together; its medoid (L1 over the parameters) is its centre.
- **Overfitting battery**: CSCV / PBO on 10 blocks on the **whole 76,296-column matrix** of excess returns by G (the mean) and by S (the Sharpe), with 16 blocks on a seeded 2,000-cell sample as a check; the effective number of independent cells (participation ratio of the eigenvalues); the deflated Sharpe at three counts of trials (76,296, 762,960 and the effective number) with a Bonferroni haircut; White's Reality Check and Hansen's SPA (1,000 stationary bootstrap resamples, mean block 12 months) of the best cell against the plain SMA200 and against the unlevered index; an annual expanding walk-forward with four re-picking rules (argmax of G, of S, and of each neighbourhood score); the stability of the rolling argmax over 10 and 20 years.
- **Synthetic histories**: 1,000 circular block bootstraps of 252-session blocks of SPY, QQQ, T-bills and the funding rate; the 3× fund is rebuilt on each history by the store's formula (financing 1.1 × (funding rate + 0.4%), 0.5% a year per unit of leverage above 1), and the same formula applied to the real rows gives the real-world counterpart. On each history the 289 SMA200 band pairs are run and the best is compared with +4/−3's and ±2%'s real edge over the plain SMA200.
- **The author's search**: the 25 cells entry 0–5% × exit 2–5% plus no band, on TQQQ / T-bills with the SPY signal, ranked by final wealth; V-DCA exit (buy QQQ in twelfths) in the periods of the post; the five periods of the post's table.
- **Tax**: the Brazilian rule of study return-stacking/004, a flat 15% on the net gain realised in each calendar year, average cost, paid on the first session of the next year, through `oq_tools.core.sim.simulate`, on the positions of the rules.
- **Gates**: the seven gates of `oq_tools.validation.gates` (five required: PBO, deflated Sharpe, walk-forward, bootstrap and cost stress; two monitoring: the last 12 months and the last 3 months) on the anchors of U1 and the centre of R before tax, with the PBO gate taken from the 10-block CSCV of the whole matrix and the deflated Sharpe at the family count of 1,068,316 (162 of study return-stacking/004 and the sector grids of the legacy study, 305,184, and these 762,970).

## Registered hypotheses

| bar | what | measured | pass |
|---|---|---|---|
| H1 | U1 plateau | block 14.7% to 18.6%; gaps to the SMA200 0.74% (+-2%), 0.57% (+4/-3) | yes |
| H2 | author's search ranks | +4/-3 ranks 1 (2010-25), 6 (before 2010), 23 (since the post) | yes |
| H3 | bootstrap, search beats the real edge | +4/-3: 92% / 0.5%; +-2%: 89% / 0.9% | yes |
| H4 | Reality Check and SPA | lowest p 0.022 over 40 tests | NO |
| H5 | walk-forward below fixed SMA200 | U1: best re-picking 14.2% vs fixed 17.2%; U3: best re-picking 7.7% vs fixed 13.1% | yes |
| H6 | PBO, 10 blocks | U1 G 0.65, S 0.59; U3 G 0.68, S 0.79 | yes |
| H7 | Spearman of the eras | U1 0.25; U9 -0.31 | yes |
| H8 | switches a year | SMA200 0/0 5.5; SMA200 +-2% 1.5; +4/-3 0.9 | yes |

Seven bars pass and one, H4, fails. The details are in the sections below.

## The plateau (H1, H8)

![CAGR of the SMA200 band plane on SPY → UPRO / T-bills](assets/fig03-heatmap-u1.png)

The 17 × 17 map of the SMA200 (confirmation 1, daily check) is smooth: the best cell is +4/−2 at 18.6%, the plain SMA200 is 17.1% and the whole entry 0–5% × exit 0–4% block makes 14.7–18.6%. H1 asks for 14–20% in that block and for ±2% and +4/−3 within 1 point of the plain rule; they are 0.74 and 0.57 points above it.

| entry \ exit | 0% | 1% | 2% | 3% | 4% | 5% | 6% | 7% | 8% |
|---|---|---|---|---|---|---|---|---|---|
| 0% | 17.1% | 16.7% | 16.5% | 14.8% | 14.7% | 13.8% | 12.5% | 12.9% | 13.5% |
| 1% | 18.1% | 17.6% | 17.6% | 15.9% | 15.3% | 14.4% | 13.3% | 13.1% | 14.3% |
| 2% | 17.1% | 17.3% | 17.9% | 16.8% | 16.4% | 14.8% | 13.6% | 13.4% | 14.7% |
| 3% | 16.2% | 17.0% | 17.9% | 16.8% | 16.3% | 14.7% | 13.9% | 14.4% | 14.9% |
| 4% | 16.2% | 17.6% | 18.6% | 17.7% | 16.9% | 15.7% | 15.0% | 15.2% | 16.6% |
| 5% | 15.2% | 16.7% | 17.4% | 16.7% | 16.0% | 15.0% | 14.0% | 14.2% | 15.9% |
| 6% | 14.2% | 15.6% | 16.4% | 15.6% | 15.0% | 14.0% | 13.2% | 13.5% | 15.2% |
| 7% | 13.6% | 15.5% | 16.1% | 15.6% | 15.1% | 14.0% | 13.4% | 13.9% | 15.5% |
| 8% | 12.9% | 14.7% | 14.9% | 14.3% | 14.0% | 13.1% | 12.6% | 13.1% | 14.9% |

The three rules on every universe, over each universe's full window:

| universe | rule | CAGR | max DD | Sharpe | switches/yr | rank by G (of 76,296) | neighbourhood percentile, G |
|---|---|---|---|---|---|---:|---|
| U1: SPY -> UPRO / T-bills | SMA200 0/0 | 17.1% | -90% | 0.53 | 5.5 | 316 | 1.00 |
| U1: SPY -> UPRO / T-bills | SMA200 +-2% | 17.9% | -87% | 0.54 | 1.5 | 71 | 1.00 |
| U1: SPY -> UPRO / T-bills | +4/-3 | 17.7% | -87% | 0.54 | 0.9 | 100 | 1.00 |
| U2: SPY -> SSO / T-bills | SMA200 0/0 | 14.4% | -74% | 0.53 | 5.5 | 472 | 1.00 |
| U2: SPY -> SSO / T-bills | SMA200 +-2% | 15.0% | -69% | 0.55 | 1.5 | 61 | 1.00 |
| U2: SPY -> SSO / T-bills | +4/-3 | 14.9% | -72% | 0.55 | 0.9 | 97 | 1.00 |
| U3: QQQ -> TQQQ / T-bills | SMA200 0/0 | 17.8% | -87% | 0.52 | 6.7 | 34362 | 0.65 |
| U3: QQQ -> TQQQ / T-bills | SMA200 +-2% | 18.0% | -86% | 0.53 | 2.4 | 32688 | 0.57 |
| U3: QQQ -> TQQQ / T-bills | +4/-3 | 18.2% | -90% | 0.53 | 1.5 | 31111 | 0.53 |
| U4: QQQ -> QLD / T-bills | SMA200 0/0 | 16.6% | -69% | 0.52 | 6.7 | 39951 | 0.55 |
| U4: QQQ -> QLD / T-bills | SMA200 +-2% | 16.9% | -68% | 0.52 | 2.4 | 37555 | 0.50 |
| U4: QQQ -> QLD / T-bills | +4/-3 | 16.9% | -75% | 0.53 | 1.5 | 36800 | 0.46 |
| U5: SPY -> UPRO / IEF | SMA200 0/0 | 13.5% | -78% | 0.42 | 5.5 | 33275 | 0.82 |
| U5: SPY -> UPRO / IEF | SMA200 +-2% | 16.3% | -79% | 0.49 | 1.4 | 1268 | 0.99 |
| U5: SPY -> UPRO / IEF | +4/-3 | 17.0% | -80% | 0.51 | 0.8 | 260 | 1.00 |
| U6: SPY -> SSO / IEF | SMA200 0/0 | 12.5% | -59% | 0.44 | 5.5 | 45129 | 0.64 |
| U6: SPY -> SSO / IEF | SMA200 +-2% | 14.6% | -59% | 0.51 | 1.4 | 2069 | 0.98 |
| U6: SPY -> SSO / IEF | +4/-3 | 15.1% | -59% | 0.53 | 0.8 | 342 | 1.00 |
| U7: QQQ -> TQQQ / IEF | SMA200 0/0 | 18.5% | -84% | 0.53 | 6.7 | 40448 | 0.59 |
| U7: QQQ -> TQQQ / IEF | SMA200 +-2% | 19.5% | -83% | 0.55 | 2.4 | 31594 | 0.56 |
| U7: QQQ -> TQQQ / IEF | +4/-3 | 19.7% | -88% | 0.55 | 1.5 | 29281 | 0.55 |
| U8: QQQ -> QLD / IEF | SMA200 0/0 | 17.3% | -62% | 0.54 | 6.7 | 47984 | 0.46 |
| U8: QQQ -> QLD / IEF | SMA200 +-2% | 18.3% | -63% | 0.56 | 2.4 | 36754 | 0.48 |
| U8: QQQ -> QLD / IEF | +4/-3 | 18.5% | -70% | 0.56 | 1.5 | 34846 | 0.48 |
| U9: SPY -> TQQQ / QQQ | SMA200 0/0 | 21.8% | -96% | 0.58 | 5.8 | 10282 | 0.95 |
| U9: SPY -> TQQQ / QQQ | SMA200 +-2% | 22.7% | -96% | 0.59 | 1.4 | 4018 | 0.99 |
| U9: SPY -> TQQQ / QQQ | +4/-3 | 24.6% | -96% | 0.62 | 0.8 | 143 | 1.00 |
| U10: SPY -> TQQQ / T-bills | SMA200 0/0 | 21.1% | -83% | 0.57 | 5.8 | 12750 | 0.91 |
| U10: SPY -> TQQQ / T-bills | SMA200 +-2% | 22.2% | -87% | 0.59 | 1.4 | 6914 | 0.97 |
| U10: SPY -> TQQQ / T-bills | +4/-3 | 25.0% | -85% | 0.63 | 0.8 | 304 | 1.00 |

In U1, U2 the three anchors sit at the very top of the neighbourhood score (percentile 1.00) and in the top 0.1–0.6% of the 76,296 cells by growth; the rule is **a good place on the plateau, not a special cell**. In QQQ → TQQQ and QQQ → QLD (U3, U4, U7, U8) the three anchors are in the middle of the neighbourhood distribution (percentile 0.46–0.65); in U9, U10 and the IEF universes of SPY the bands are at 0.97–1.00 and the plain SMA200 at 0.64–0.95, so the bands help there (in-sample for U9 and U10, where +4/−3 was picked). The switches a year, H8's bar, are 5.5 for the plain SMA200, 1.5 for ±2% and 0.9 for +4/−3.

## The author's search and the post's table (H2)

| search | winner | rank of +4/-3 | top five (final wealth) |
|---|---|---|---|
| author_tradingview_delay1 | 4/3 | 1 of 25 | 4/3: 146.65, 4/2: 146.22, 2/3: 118.71, 2/2: 116.05, 5/3: 111.82 |
| author_tradingview_delay0 | 4/2 | 3 of 25 | 4/2: 122.04, 0/0: 121.17, 4/3: 119.82, 2/3: 101.02, 2/4: 98.38 |
| before_2010_delay1 | 3/4 | 6 of 25 | 3/4: 123.73, 4/4: 111.42, 3/3: 101.54, 3/5: 100.47, 4/5: 90.48 |
| before_2010_delay0 | 3/4 | 7 of 25 | 3/4: 206.73, 3/2: 199.59, 4/4: 182.42, 3/3: 164.21, 4/2: 149.36 |
| since_the_post_delay1 | 0/4 | 23 of 25 | 0/4: 1.01, 1/5: 1.01, 0/5: 1.01, 1/4: 1.01, 5/4: 1.01 |
| since_the_post_delay0 | 0/0 | 23 of 25 | 0/0: 0.9, 1/5: 0.84, 0/5: 0.84, 1/4: 0.84, 4/5: 0.84 |

+4/−3 is 1st of the 25 on 2010–2025, 6th before 2010 and 23rd since 2025-09-17 ("since the post" in the table is that date: the post that popularised the rule, not post #18). With the decision and the trade at the same close it is 3rd on 2010–2025 (the post: 3rd), the author's "best band" depending on the execution convention.

| period | +4/-3, QQQ off | +4/-3, T-bills off | plain SMA200, QQQ off | same close (D+0) | V-DCA exit | TQQQ held |
|---|---|---|---|---|---|---|
| author_tradingview (2010-02-11 to 2025-09-16) | 42.1% / -60% | 37.7% / -56% | 35.8% / -69% | 41.0% | 39.4% | 42.1% / -82% |
| author_reference (2003-01-01 to 2025-09-16) | 33.1% / -63% | 30.8% / -62% | 28.2% / -69% | 32.4% | 31.0% | 27.5% / -95% |
| before_2010 (1986-01-03 to 2010-02-10) | 16.8% / -96% | 20.3% / -85% | 15.2% / -96% | 18.4% | 17.7% | -3.2% / -100% |
| since_the_post (2025-09-17 to 2026-11-27) | -18.8% / -53% | -27.1% / -53% | -12.7% / -53% | -23.1% | -26.6% | 0.2% / -53% |
| whole (1986-01-03 to 2026-11-27) | 24.6% / -96% | 25.0% / -85% | 21.8% / -96% | 25.1% | 23.9% | 12.2% / -100% |

On the author's window the rule ties TQQQ held in return (42.1% against 42.1%) and cuts the drawdown from −82% to −60%. Over 1986–2026 it makes 24.6% with a −96% drawdown (the dot-com years) against 12.2% for TQQQ held. Note the "since the post" row: the data end one month after the last session of post #18 and that month was a sell-off in TQQQ, so +4/−3 is at −18.8% a year since 2025-09-17 with QQQ off, against 0.2% for TQQQ held; at the post's own end date the same run gives the post's 8.0% (see the parity section).

![Growth of 1, SPY → TQQQ / QQQ from 1986](assets/fig02-growth-u9.png)

![Growth of 1, SPY → UPRO / T-bills from 1928](assets/fig01-growth-u1.png)

## Bootstrapped histories (H3)

![Where the best of the 289 cells lands in 1,000 bootstrapped histories](assets/fig04-argmax-cloud.png)

| case | statistic | rule | real edge over SMA200 | P(best of the plane beats it) | P(the rule is the argmax) | median rank in the histories | its rank in the real history |
|---|---|---|---|---|---|---:|---:|
| U1 | G | +4/-3 | 0.49% | 92% | 0.5% | 78 | 24 |
| U1 | G | +-2% | 0.63% | 89% | 0.9% | 57 | 21 |
| U1 | S | +4/-3 | 1.25% | 93% | 0.5% | 77 | 28 |
| U1 | S | +-2% | 1.46% | 91% | 1.0% | 58 | 22 |
| U9 | G | +4/-3 | 2.42% | 77% | 0.5% | 74 | 3 |
| U9 | G | +-2% | 0.81% | 97% | 0.4% | 104 | 96 |
| U9 | S | +4/-3 | 4.14% | 76% | 0.8% | 73 | 3 |
| U9 | S | +-2% | 1.41% | 97% | 0.3% | 104 | 99 |
| U10_author | G | +4/-3 | 6.66% | 36% | 3.8% | 11 | 1 |
| U10_author | G | +-2% | 5.10% | 50% | 4.5% | 13 | 4 |
| U10_author | S | +4/-3 | 14.43% | 24% | 4.0% | 12 | 2 |
| U10_author | S | +-2% | 10.14% | 44% | 4.5% | 13 | 5 |

On SPY → UPRO / T-bills, the best of the 289 SMA200 band pairs beats +4/−3's real edge in 92% of the histories (±2%: 89%), so an edge of that size is what a search over the plane finds in almost every history; +4/−3 is the argmax in 0.5% of them and ±2% in 0.9%. The blocks of one year keep part of the trend, so this tests how unstable the optimum is, not a null of no edge (registered in `meta.yaml`). On SPY → TQQQ / QQQ the same numbers are 77% and 0.5%. The third case, the author's 25 cells on 15.6 years, gives 36% for +4/−3's 6.7-point edge, as the post found. The argmax of G on the plane has an interquartile range of 1–4% on the entry axis and 0.5–3% on the exit axis (each range holds half the histories on its own axis), so the data does not pin the band down.

## The whole search against the plain SMA200 (H4)

| universe | G: RC p / SPA p (vs SMA200) | S: RC p / SPA p (vs SMA200) | G vs the index | S vs the index | best cell by G |
|---|---|---|---|---|---|
| U1 | 0.998 / 0.914 | 0.942 / 0.361 | 0.248 / 0.115 | 0.952 / 0.927 | SMA175 +4.5/-3 k1 Daily |
| U2 | 0.998 / 0.869 | 0.964 / 0.037 | 0.269 / 0.198 | 0.717 / 0.699 | SMA175 +4.5/-3 k1 Daily |
| U3 | 0.769 / 0.232 | 0.902 / 0.303 | 0.409 / 0.342 | 0.999 / 1.000 | SMA50 +0/-6.5 k5 Daily |
| U4 | 0.633 / 0.149 | 0.841 / 0.206 | 0.299 / 0.129 | 0.914 / 0.905 | EMA50 +4/-7.5 k5 Monthly |
| U5 | 0.876 / 0.359 | 0.235 / 0.160 | 0.394 / 0.167 | 0.813 / 0.910 | EMA125 +5/-5 k3 Daily |
| U6 | 0.785 / 0.181 | 0.319 / 0.049 | 0.294 / 0.140 | 0.616 / 0.716 | EMA125 +5/-5 k3 Daily |
| U7 | 0.675 / 0.102 | 0.726 / 0.184 | 0.274 / 0.220 | 0.971 / 0.972 | SMA50 +0/-6.5 k5 Daily |
| U8 | 0.502 / 0.022 | 0.740 / 0.099 | 0.196 / 0.061 | 0.812 / 0.804 | SMA50 +0/-6.5 k5 Daily |
| U9 | 0.967 / 0.670 | 0.477 / 0.608 | 0.279 / 0.175 | 0.989 / 1.000 | SMA100 +5.5/-4.5 k1 Daily |
| U10 | 0.978 / 0.751 | 0.963 / 0.767 | 0.412 / 0.401 | 0.999 / 1.000 | EMA125 +5/-5 k3 Daily |

This is the registered bar that fails. Against the plain SMA200 of the same universe, the Reality Check does not reject in any universe (lowest p 0.235, by Sharpe in U5), but the SPA by Sharpe on SPY → SSO (p 0.037) and SPY → SSO / IEF (0.049) and the SPA by growth on QQQ → QLD / IEF (0.022) are below 0.05. Forty tests were run without a correction; at 5% about two would be expected by chance, and none of the three survives a Bonferroni correction over 40 (a post hoc check, not a registered one). Against the unlevered index the best cell gets close (lowest SPA p 0.061 in U8, 0.115 in U1) without passing. So the reading "no band, lookback or confirmation beats the plain SMA200" holds for the Reality Check, and holds for the SPA only up to three nominal rejections that the multiple testing explains.

| universe | effective N (returns) | effective N (timing against the SMA200) | best cell by S | Sharpe | DSR p, N 76,296 | DSR p, N 762,960 | DSR p, N effective |
|---|---|---|---|---|---|---|---|
| U1 | 1.4 | 3.6 | SMA175 +4.5/-3 k1 Daily | 0.58 | 0.000 | 0.000 | 0.000 |
| U2 | 1.4 | 3.6 | SMA175 +4.5/-3 k1 Daily | 0.59 | 0.000 | 0.000 | 0.000 |
| U3 | 1.3 | 4.3 | SMA50 +0/-6.5 k5 Daily | 0.68 | 0.007 | 0.012 | 0.000 |
| U4 | 1.3 | 4.4 | SMA50 +0/-6.5 k5 Daily | 0.68 | 0.007 | 0.012 | 0.000 |
| U5 | 1.4 | 3.7 | SMA100 +5.5/-2.5 k1 Daily | 0.58 | 0.001 | 0.002 | 0.000 |
| U6 | 1.4 | 3.7 | SMA100 +5.5/-2.5 k1 Daily | 0.61 | 0.000 | 0.001 | 0.000 |
| U7 | 1.3 | 4.1 | SMA50 +0/-6.5 k5 Daily | 0.70 | 0.003 | 0.005 | 0.000 |
| U8 | 1.3 | 4.1 | SMA50 +0/-6.5 k5 Daily | 0.71 | 0.002 | 0.003 | 0.000 |
| U9 | 1.1 | 4.0 | SMA100 +5.5/-4.5 k1 Daily | 0.66 | 0.001 | 0.001 | 0.000 |
| U10 | 1.4 | 4.1 | EMA125 +5/-5 k3 Daily | 0.67 | 0.017 | 0.031 | 0.000 |

The cells are not independent: the effective number of independent return series is 1.1–1.4 in each universe (3.6–4.4 once the common SMA200 timing is taken out), so the deflated Sharpe *of the best cell* at 76,296 or 762,960 trials (the table's last three columns) stays at a p of 0.000–0.03. That says the best cell's Sharpe is above zero after deflation, which any leveraged equity exposure over decades has; it is a statement about the exposure and not about the timing rule. (The gate's deflated Sharpe, at the family count of 1,068,316 and on the three rules, fails; see Robustness.) Timing skill is the Reality Check's question.

## Backtest overfitting (H6, H7)

![CSCV logits of the in-sample winner, U1](assets/fig05-pbo-logits.png)

| universe | statistic | PBO, 10 blocks | winner kept out of sample | 16 blocks, 2,000-cell sample |
|---|---|---|---|---|
| U1 | G | 0.65 | 45% | 0.50 |
| U1 | S | 0.59 | 41% | 0.59 |
| U2 | G | 0.70 | 54% | 0.55 |
| U2 | S | 0.56 | 51% | 0.59 |
| U3 | G | 0.68 | 35% | 0.51 |
| U3 | S | 0.79 | 26% | 0.80 |
| U4 | G | 0.57 | 54% | 0.36 |
| U4 | S | 0.77 | 38% | 0.74 |
| U5 | G | 0.74 | 38% | 0.67 |
| U5 | S | 0.34 | 45% | 0.38 |
| U6 | G | 0.77 | 50% | 0.70 |
| U6 | S | 0.52 | 47% | 0.46 |
| U7 | G | 0.70 | 37% | 0.55 |
| U7 | S | 0.74 | 31% | 0.77 |
| U8 | G | 0.64 | 53% | 0.42 |
| U8 | S | 0.77 | 41% | 0.75 |
| U9 | G | 0.86 | 44% | 0.55 |
| U9 | S | 0.33 | 55% | 0.26 |
| U10 | G | 0.85 | 29% | 0.57 |
| U10 | S | 0.85 | 19% | 0.64 |

On the whole matrix with 10 blocks, the PBO is 0.65 by growth and 0.59 by Sharpe on SPY → UPRO, 0.68 and 0.79 on QQQ → TQQQ, and at least 0.5 in 18 of the 20 universe-statistic pairs (the exceptions are U5 and U9 by Sharpe, 0.34 and 0.33). Out of sample, the in-sample winner keeps 45% of its growth over T-bills (by G) and 41% of its Sharpe (by S) on SPY → UPRO, and 35% and 26% on QQQ → TQQQ.

![Percentile of each cell's neighbourhood score, 1928-1999 against 2000-2026](assets/fig06-eras-percentiles.png)

| universe | Spearman G | Spearman S | top-quartile overlap G | best of era 1 sits at the percentile (era 2) | best of era 2 at (era 1) | isolated peaks (G) |
|---|---|---|---|---|---|---:|
| U1 | 0.25 | 0.24 | 32% | 0.77 | 0.15 | 2836 |
| U2 | 0.29 | 0.24 | 31% | 0.72 | 0.31 | 2850 |
| U3 | 0.39 | 0.45 | 40% | 0.59 | 0.77 | 3179 |
| U4 | 0.56 | 0.46 | 49% | 0.67 | 0.84 | 3014 |
| U5 | 0.36 | 0.29 | 38% | 0.89 | 0.82 | 2865 |
| U6 | 0.41 | 0.24 | 37% | 0.92 | 0.39 | 2797 |
| U7 | 0.31 | 0.35 | 36% | 0.52 | 0.76 | 3244 |
| U8 | 0.45 | 0.31 | 44% | 0.58 | 0.79 | 3116 |
| U9 | -0.31 | -0.13 | 14% | 0.08 | 0.26 | 2875 |
| U10 | -0.09 | 0.06 | 19% | 0.13 | 0.26 | 2765 |

The ranking of the plateau does not carry across eras: the Spearman correlation of the neighbourhood score is 0.25 on SPY → UPRO, 0.39 on QQQ → TQQQ and **−0.31 on SPY → TQQQ / QQQ** (H7 bars: below 0.5 and below 0). The best cell of 1928–1999 on SPY → UPRO sits at the 0.77 percentile of 2000–2026, but the best cell of 2000–2026 sits at the 0.15 percentile of 1928–1999.

## Walk-forward and the stability of the argmax (H5)

| universe | rule | CAGR | max DD (monthly) | Sharpe | years ahead of the SMA200 | distinct cells |
|---|---|---|---|---|---|---:|
| U1 (tests from 1950) | fixed SMA200 0/0 | 17.2% | -78% | 0.32 | — | — |
| U1 (tests from 1950) | fixed SMA200 +-2% | 18.8% | -79% | 0.36 | — | — |
| U1 (tests from 1950) | fixed +4/-3 | 19.4% | -80% | 0.38 | — | — |
| U1 (tests from 1950) | re-pick every year: argmax_G | 13.9% | -76% | 0.25 | 25 of 77 | 13 |
| U1 (tests from 1950) | re-pick every year: argmax_S | 11.9% | -54% | 0.28 | 32 of 77 | 11 |
| U1 (tests from 1950) | re-pick every year: argmax_nb_G | 14.2% | -80% | 0.26 | 31 of 77 | 16 |
| U1 (tests from 1950) | re-pick every year: argmax_nb_S | 14.1% | -66% | 0.33 | 26 of 77 | 10 |
| U3 (tests from 2000) | fixed SMA200 0/0 | 13.1% | -83% | 0.22 | — | — |
| U3 (tests from 2000) | fixed SMA200 +-2% | 13.5% | -83% | 0.23 | — | — |
| U3 (tests from 2000) | fixed +4/-3 | 13.4% | -88% | 0.23 | — | — |
| U3 (tests from 2000) | re-pick every year: argmax_G | 3.1% | -91% | 0.02 | 11 of 27 | 14 |
| U3 (tests from 2000) | re-pick every year: argmax_S | -1.3% | -84% | -0.08 | 11 of 27 | 8 |
| U3 (tests from 2000) | re-pick every year: argmax_nb_G | 1.4% | -99% | -0.01 | 11 of 27 | 9 |
| U3 (tests from 2000) | re-pick every year: argmax_nb_S | 7.7% | -88% | 0.11 | 13 of 27 | 8 |

Re-picking the best cell every January and trading it for the next year makes 11.9–14.2% on SPY → UPRO (tests from 1950) and −1.3% to 7.7% on QQQ → TQQQ (from 2000), below the fixed SMA200 in both (17.2% and 13.1%). The fixed ±2% and +4/−3 numbers (18.8% and 19.4%) were picked after seeing this period, so they are not out-of-sample; the re-picked ones are. It also beats the plain SMA200 in 25–32 of 77 years only.

| universe | window | criterion | windows | distinct argmax cells | months it jumps | median lookback | falls in R |
|---|---|---|---:|---:|---|---:|---|
| U1 | 10y | G | 1068 | 119 | 16% | 50 | 0% |
| U1 | 10y | G_nb | 1068 | 139 | 19% | 50 | 0% |
| U1 | 10y | S | 1068 | 130 | 21% | 50 | 0% |
| U1 | 10y | S_nb | 1068 | 139 | 20% | 50 | 0% |
| U1 | 20y | G | 948 | 78 | 13% | 75 | 0% |
| U1 | 20y | G_nb | 948 | 82 | 15% | 100 | 0% |
| U1 | 20y | S | 948 | 87 | 18% | 50 | 0% |
| U1 | 20y | S_nb | 948 | 101 | 19% | 100 | 0% |
| U3 | 10y | G | 358 | 45 | 17% | 50 | 0% |
| U3 | 10y | G_nb | 358 | 56 | 23% | 50 | 0% |
| U3 | 10y | S | 358 | 45 | 20% | 50 | 0% |
| U3 | 10y | S_nb | 358 | 80 | 30% | 100 | 0% |
| U3 | 20y | G | 238 | 21 | 13% | 50 | 0% |
| U3 | 20y | G_nb | 238 | 27 | 16% | 225 | 0% |
| U3 | 20y | S | 238 | 21 | 15% | 50 | 0% |
| U3 | 20y | S_nb | 238 | 32 | 23% | 175 | 0% |

The rolling argmax does not stand still: over 10- and 20-year windows it visits 21–139 different cells, moves in 13–30% of the months, favours short lookbacks (the median is 50 to 100 days on SPY → UPRO, up to 225 on QQQ → TQQQ, never the 200 of the rule), and never falls inside the robust region.

## The robust region R

Region R (top quartile): 356 cells; centre SMA250 +2/-7.5 k2 Monthly; rules inside R: none of the three.

| universe | CAGR | max DD | Sharpe | switches/yr | CAGR, era 1 / era 2 |
|---|---|---|---|---|---|
| U1 | 15.1% | -97% | 0.47 | 0.6 | 16.0% / 12.5% |
| U2 | 13.7% | -88% | 0.48 | 0.6 | 14.7% / 11.2% |
| U3 | 23.7% | -87% | 0.61 | 0.8 | 36.6% / 18.1% |
| U4 | 21.7% | -68% | 0.61 | 0.8 | 32.5% / 16.9% |
| U5 | 14.9% | -79% | 0.44 | 0.6 | 16.0% / 13.4% |
| U6 | 14.1% | -59% | 0.47 | 0.6 | 15.7% / 12.0% |
| U7 | 24.5% | -87% | 0.62 | 0.8 | 37.7% / 18.6% |
| U8 | 22.5% | -67% | 0.62 | 0.8 | 33.7% / 17.5% |
| U9 | 20.3% | -98% | 0.57 | 0.6 | 46.0% / 8.8% |
| U10 | 20.2% | -93% | 0.56 | 0.6 | 42.6% / 10.1% |

R, the top quartile of the neighbourhood score in both eras by G and S in U1 and U3, has 356 cells (the post found 357; the extra month of data, the `<=` tie rule or a tied score can each move one cell, and I did not isolate which). Its centre, SMA250 +2/−7.5 with a 2-close confirmation and a monthly check, makes 15.1% on SPY → UPRO with a −97% drawdown, below the 17.1% of the plain SMA200 there; none of the three rules is in R; and the in-region PBO on 16 blocks is 0.82–0.90, so which cell leads inside R does not persist. On QQQ → TQQQ the centre makes 23.7% against the plain SMA200's 17.8% and it is above the plain rule in U4 to U8 as well, but R was selected on U1 and U3, so those are in-sample numbers and the in-region PBO says the lead within R is not stable.

## Other pairs, and why the same rule behaves differently (sections 6 and 7 of the post)

![CAGR of the rule on each index → leveraged fund pair](assets/fig07-sector-pairs.png)

| pair | span | SMA200 0/0 | +-2% | +4/-3 | 3x held | rank of +4/-3 in the plane |
|---|---|---|---|---|---|---|
| SPY -> SSO | 1928-01-03 to 2026-11-27 | 14.4% | 15.0% | 14.9% | 11.3% | 25 of 289 |
| QQQ -> QLD | 1987-03-11 to 2026-11-27 | 16.6% | 16.9% | 16.9% | 15.5% | 118 of 289 |
| SMH -> USD (2x) | 2001-08-13 to 2026-11-27 | 16.6% | 15.7% | 17.1% | 11.1% | 167 of 289 |
| SMH -> SOXL | 2001-08-13 to 2026-11-27 | 13.1% | 11.9% | 14.6% | -5.7% | 157 of 289 |
| VGT -> TECL | 2005-04-11 to 2026-11-06 | 24.5% | 24.9% | 22.9% | 24.6% | 87 of 289 |
| XLK -> TECL | 1928-01-03 to 2026-11-27 | 14.2% | 12.5% | 9.8% | 2.8% | 185 of 289 |

On SSO and QLD the three rules are within 0.6 points of one another, and on VGT → TECL +4/−3 is 1.6 points below the plain SMA200 and 2.0 below ±2%. On SMH → SOXL +4/−3 is the best of the three (14.6%, against 13.1% and 11.9%) but only 157th of the 289 band pairs, and on XLK → TECL since 1928 it is the worst (9.8% against 14.2% for the plain SMA200; rank 185 of 289). Only the three rules and the held funds are rebuilt here, not the grids of those pairs (see What changed). By the signal used on TECL from 2015, VGT gives 37.0% and FTEC 31.0%, a 5.9-point gap between two signals that the post reports correlate at 0.999 a day (post: 42.5% and 36.3%).

![CAGR of the band plane, SMH → SOXL](assets/fig08-heatmap-semis.png)

The semiconductor pairs are two stories: 2001–2013 every rule lost money (−5.5% to −7.3% a year with USD, −9.9% to −13.7% with SOXL, against −33% for SOXL held) and 2014 on they made 43–45%. The full-period map above shows the rows with entry band at or below 3.5% making 6–18% and those from 4.5% up making 13–24%, with +4/−3 on the edge.

| index | span | volatility | 3x drag | 4% band in days | SMA200 crossings/yr | variance ratio 12m | index CAGR | 3x held CAGR |
|---|---|---|---|---|---|---|---|---|
| SPY | 2001-08-13 to 2026-11-27 | 19.0% | 10.8% | 3.3 | 6.3 | 1.12 | 9.5% | 10.7% |
| QQQ | 2001-08-13 to 2026-11-27 | 23.4% | 16.4% | 2.7 | 7.1 | 0.94 | 12.3% | 13.6% |
| XLK | 2001-08-13 to 2026-11-27 | 24.1% | 17.4% | 2.6 | 6.2 | 0.90 | 11.8% | 11.2% |
| VGT | 2005-04-11 to 2026-11-06 | 23.1% | 15.9% | 2.8 | 6.2 | 0.91 | 15.9% | n/a |
| SMH | 2001-08-13 to 2026-11-27 | 33.0% | 32.8% | 1.9 | 7.8 | 0.98 | 13.0% | -5.7% |

Volatility is the measured candidate for the difference between the pairs: the 3× volatility drag (about 3σ²) is 10.8% a year on SPY and 32.8% on SMH, which is consistent with SMH making 13.0% while SOXL held made −5.7%; and a 4% band is 3.3 days of a typical SPY move but 1.9 on SMH. The 12-month variance ratio is 0.90–1.12 for all five, so trend strength does not separate them, but five indexes cannot establish a cause.

## Tax

| run | CAGR before tax | after 15% tax | tax drag (pp) | max DD after tax | after liquidation |
|---|---|---|---|---|---|
| U1 1928+ SMA200 0/0 | 16.8% | 14.7% | 2.11 | -91% | 14.7% |
| U1 1928+ SMA200 +-2% | 17.8% | 15.5% | 2.28 | -88% | 15.5% |
| U1 1928+ +4/-3 | 17.6% | 15.4% | 2.23 | -88% | 15.4% |
| U1 1928+ centre of R | 15.0% | 13.3% | 1.76 | -97% | 13.2% |
| U1 2000+ SMA200 0/0 | 11.1% | 9.6% | 1.59 | -61% | 9.4% |
| U1 2000+ SMA200 +-2% | 15.7% | 13.7% | 2.07 | -55% | 13.5% |
| U1 2000+ +4/-3 | 16.8% | 14.8% | 2.00 | -50% | 14.7% |
| U1 2000+ centre of R | 12.6% | 10.8% | 1.82 | -78% | 10.5% |
| U5 1962+ SMA200 0/0 | 13.5% | 11.8% | 1.71 | -79% | 11.7% |
| U5 1962+ SMA200 +-2% | 16.3% | 14.3% | 1.94 | -80% | 14.3% |
| U5 1962+ +4/-3 | 17.0% | 15.0% | 1.99 | -81% | 15.0% |
| U5 1962+ centre of R | 14.9% | 13.3% | 1.61 | -79% | 13.2% |
| U5 2000+ SMA200 0/0 | 12.3% | 10.7% | 1.66 | -64% | 10.5% |
| U5 2000+ SMA200 +-2% | 17.5% | 15.2% | 2.23 | -58% | 15.1% |
| U5 2000+ +4/-3 | 18.4% | 16.2% | 2.25 | -55% | 16.1% |
| U5 2000+ centre of R | 13.5% | 11.6% | 1.93 | -78% | 11.3% |
| U9 1987+ SMA200 0/0 | 22.3% | 19.7% | 2.57 | -96% | 19.6% |
| U9 1987+ SMA200 +-2% | 23.2% | 20.4% | 2.76 | -96% | 20.3% |
| U9 1987+ +4/-3 | 25.2% | 22.4% | 2.73 | -96% | 22.4% |
| U9 1987+ centre of R | 20.8% | 18.5% | 2.29 | -98% | 18.3% |

The 15% rule costs 1.6–2.8 points a year for every rule, banded or not, and does not reorder them within a universe. Fewer switches did not buy a smaller tax; I did not measure why. The pre-tax column here comes from the share simulator's own execution, so on SPY → UPRO it is up to 0.3 points below the grid's CAGR for the same rule and window (16.8%, 17.8% and 17.6% against 17.1%, 17.9% and 17.7%), and equal to it on SPY → UPRO / IEF from 1962.

## Parity with the post

The engine reproduces the post at the post's own end date. Re-run to 2026-10-26, the three anchors on SPY → UPRO make 17.5%, 18.1% and 18.0% and the entry 0–5% × exit 0–4% block 14.9–18.9% (the post: 17.5%, 18.1%, 18.0%, 14.9–18.9%), and the author's search ranks 1, 3, 6 and 23. Every number of the five-period table is within the registered tolerance.

| group | numbers | within the tolerance | outside | no post number |
|---|---:|---:|---:|---:|
| plateau | 7 | 7 | 0 | 0 |
| period table | 30 | 30 | 0 | 0 |
| author search | 4 | 4 | 0 | 0 |
| reality check | 12 | 10 | 2 | 0 |
| pbo | 20 | 18 | 2 | 0 |
| eras | 2 | 2 | 0 | 0 |
| walk-forward | 8 | 1 | 7 | 0 |
| bootstrap | 9 | 8 | 1 | 0 |
| sectors | 26 | 17 | 9 | 0 |
| behaviour | 30 | 28 | 1 | 1 |
| region | 1 | 0 | 1 | 0 |
| all | 149 | 125 | 23 | 1 |

125 of the 149 comparisons with the post are within the tolerance of `meta.yaml`, 23 are outside and one (VGT's held 3× fund, for which the post printed a dash) has no post number. The misses:

| group | number | post | rebuilt | tolerance |
|---|---|---|---|---|
| reality check | U1 S SPA p | 0.096 | 0.361 | 0.1 |
| reality check | U3 G SPA p | 0.37 | 0.232 | 0.1 |
| pbo | U1 G kept out of sample | 0.58 | 0.4525 | 0.1 |
| pbo | U3 G kept out of sample | 0.48 | 0.353 | 0.1 |
| walk-forward | U1 fixed SMA200 0/0 CAGR | 0.177 | 0.1717 | 0.003 |
| walk-forward | U1 fixed SMA200 +-2% CAGR | 0.191 | 0.1876 | 0.003 |
| walk-forward | U1 fixed +4/-3 CAGR | 0.197 | 0.194 | 0.003 |
| walk-forward | U1 highest re-picking CAGR | 0.146 | 0.1423 | 0.003 |
| walk-forward | U3 fixed SMA200 CAGR | 0.147 | 0.1314 | 0.003 |
| walk-forward | U3 lowest re-picking CAGR | -0.001 | -0.01329 | 0.003 |
| walk-forward | U3 highest re-picking CAGR | 0.09 | 0.07664 | 0.003 |
| bootstrap | +4/-3 U9 real edge over the SMA200 | 0.021 | 0.02415 | 0.003 |
| sectors | SMH -> USD (2x) SMA200 0/0 CAGR | 0.16 | 0.1706 | 0.003 |
| sectors | SMH -> USD (2x) SMA200 +-2% CAGR | 0.149 | 0.1615 | 0.003 |
| sectors | SMH -> USD (2x) +4/-3 CAGR | 0.186 | 0.1906 | 0.003 |
| sectors | SMH -> USD (2x) held CAGR | 0.149 | 0.1337 | 0.003 |
| sectors | SMH -> SOXL SMA200 0/0 CAGR | 0.123 | 0.1407 | 0.003 |
| sectors | SMH -> SOXL SMA200 +-2% CAGR | 0.104 | 0.1289 | 0.003 |
| sectors | SMH -> SOXL +4/-3 CAGR | 0.167 | 0.1831 | 0.003 |
| behaviour | SMH index CAGR | 0.148 | 0.1399 | 0.003 |
| sectors | +-2% on TECL, signal VGT, 2015 on, CAGR | 0.425 | 0.4193 | 0.003 |
| sectors | +-2% on TECL, signal FTEC, 2015 on, CAGR | 0.363 | 0.3578 | 0.003 |
| region | cells in the robust region | 357 | 356 | 0 |

- **Walk-forward** (7 of 8 outside): the whole-grid statistics run once on the base to 2026-11-27, and the month after the post's end was a sell-off in the leveraged funds (the three anchors drop 0.3–0.4 points of CAGR on SPY → UPRO, the fixed rules of its walk-forward 0.3–0.5, and QQQ → TQQQ's fixed SMA200 1.6); the tolerance of 0.3 points does not allow for that. The conclusions do not move: the re-picking rules lose by 3 to 5 points on SPY → UPRO.
- **Reality Check and PBO**: the SPA of U1 by Sharpe is 0.361 here against the post's 0.096 and U3's by growth 0.232 against 0.37, and the share of the winner's growth kept out of sample is 45% and 35% against 58% and 48%. Both depend on the random stream (the bootstrap), on 10 blocks against 16, and on one more month; SPA's p-value is sensitive to them (the registered tolerance is 0.10).
- **VGT and FTEC on TECL** (2 outside): at the post's end date the rule makes 41.9% with VGT and 35.8% with FTEC against the post's 42.5% and 36.3%; the 0.5-point difference is inside the series' noise but outside the 0.3-point tolerance, and the extra month (to 2026-11-27) takes VGT from 41.9% to 37.0% and FTEC from 35.8% to 31.0%, so the sector section's figures sit about 5 points below the post's while the gap between the two signals stays at about 6 points.
- **SMH pairs** (USD, SOXL): SMH's own CAGR differs (14.0% here, the post 14.8%) and the three rules differ from the post's by 0.5–2.5 points on USD and SOXL, and the held USD by 1.5; I did not trace the difference to a cause (the series of SMH, USD and SOXL are not the post's).
- **Region** (356 against 357) is one cell; **bootstrap** U9's real edge 2.4 points against 2.1.

## Robustness

| rule (U1) | base | D+0 | D+2 | costs 2x | costs 3x | real UPRO spliced | UPRO / IEF from 1962 | real funds spliced, UPRO / IEF |
|---|---|---|---|---|---|---|---|---|
| SMA200 0/0 | 17.1% / -90% | 19.0% | 16.6% | 16.8% | 16.5% | 16.5% | 13.5% | 12.9% |
| SMA200 +-2% | 17.9% / -87% | 18.4% | 16.7% | 17.8% | 17.7% | 17.3% | 16.3% | 15.7% |
| +4/-3 | 17.7% / -87% | 18.7% | 17.3% | 17.6% | 17.6% | 17.1% | 17.0% | 16.4% |
| centre of R | 15.1% / -97% | 15.6% | 14.4% | 15.0% | 15.0% | 14.4% | 14.9% | 14.3% |

- **Execution**: deciding and trading at the same close (D+0) makes +4/−3 18.7% against 17.7% at D+1, and trading one session later (D+2) 17.3%; the plain SMA200 is the one that moves most (19.0%, 17.1%, 16.6%).
- **Costs**: doubling or tripling the 5 bps changes no rule by more than 0.6 points.
- **Real funds**: splicing the real UPRO from its launch onto the simulation less its expense ratio gives 17.1% for +4/−3 (the plain SMA200 16.5%), and the real UPRO and IEF from 1962 give 16.4% against 12.9%.
- **Eras on SPY → UPRO** (+4/−3 against the plain SMA200): 21.8% against 26.4% in 1928–1961, 14.8% against 13.3% in 1962–1999 and 16.7% against 11.4% from 2000, so the plain rule was ahead before 1962, and +4/−3 is ahead by 1.5 points in 1962–1999 and 5.3 points from 2000.
- **Against SPY** (the metric of study foundation/002): +4/−3 on SPY → UPRO ends 700 times SPY's wealth since 1928 (the minimum, 1.18, is in 1933), and ends ahead of SPY in 71%, 75% and 79% of the 3-, 5- and 10-year windows, with a worst 3-year window at 0.18 of SPY's wealth; its maximum drawdown relative to SPY is −87%.

| rule (U1) | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | pbo | all required |
|---|---|---|---|---|---|---|---|---|
| SMA200 0/0 | fail | pass | pass | pass | fail | fail | fail | fail |
| SMA200 +-2% | fail | pass | pass | pass | fail | fail | fail | fail |
| +4/-3 | fail | pass | pass | pass | fail | fail | fail | fail |
| centre of R | fail | pass | pass | pass | pass | fail | fail | fail |

No anchor passes the five required gates: walk-forward (8 of 8 windows positive for the three rules, 7 of 8 for the centre of R), bootstrap and cost stress pass, and the deflated Sharpe and the PBO fail: the deflated Sharpe at the family's 1,068,316 trials has p = 0.098 for +4/−3 and 0.119 for the plain SMA200, the PBO of the whole U1 matrix by Sharpe is 0.59 (the gate needs it under 0.5). The two monitoring gates also fail for the three rules: the last 12 months (−22.0% for +4/−3, −15.2% for ±2%, −16.4% for the plain rule) fail the out-of-sample block, and the last 3 months (−21.6%, −21.6%, −30.9%) fail the forward stress. The registered power of the required gates is 0.0 at 762,970 trials and 98 years (the power table's largest cell is 100,000 trials, where it is 0.005), so a strategy that did have the edge would almost never pass either.

## What changed vs the original post

| Item | Post | Rebuilt here | Why |
|---|---|---|---|
| Engine | local clone of the reference site's tactical engine, matched on 7 test cells | `oq_tools.signals` band grid and matrix algebra, equal to a per-cell loop to 1e-10 | the new tools; the anchors and tables of the post reproduce at its own end date |
| Data end | 2026-10-26 | 2026-11-27 (the base); the post's tables re-run to 2026-10-26 | one more month; anchors drop to 17.1%, 17.9%, 17.7% on SPY → UPRO |
| Tie on the band | `<` in the legacy engine | `<=` turns the state off | a float tie at exactly the band, ruled once |
| PBO | 16 blocks | 10 blocks on the whole matrix by G and S; 16 blocks on a 2,000-cell sample | 16 blocks of 76,296 columns is 8 GB per array, over the memory ceiling |
| Trials | 762,960 | 762,970 declared (grid, 8 walk-forward rules, V-DCA, ±2% with FTEC); family total 1,068,316 | honest count in `studies/TRIALS.csv`; power 0.0 |
| Reality Check / SPA | p = 0.10–1.00 | Reality Check 0.235–0.998; SPA 0.022–0.914, with three nominal rejections of 40 | measured; H4 fails |
| Haircut | Harvey-Liu with Holm and BHY | Bonferroni only (`haircut_sharpe`) | Holm and BHY are not in `oq_tools` |
| Bootstrap | the post's random stream | seed 0, circular blocks of 252 sessions | not reproducible bit for bit; the means agree (92% against 95%, 77% against 81%) |
| SPY ↔ QQQ transfer, the hybrid rules of the comments | run | not rebuilt | outside the registered scope (`not_rebuilt` in `meta.yaml`) |
| Sector grids of the other pairs | 76,296 cells each | the three rules, the held funds, the plane of the SMA200 and the two semiconductor halves | counted by the legacy row (305,184) of the ledger, not re-run |
| Sector start | the semiconductor pairs from 2001 | each pair starts at the signal's 300th close (2001-08-13 for SMH), the fund existing by then | the SMA200 needs the signal's history, not the fund's |
| "Realistic expectation" of ~11–12% | the PBO's kept share (58%) applied to the backtest | the kept share is 45% (growth) and 41% (Sharpe) on SPY → UPRO, 35% and 26% on QQQ → TQQQ; not translated into a CAGR | lower than the post's, so the discount is heavier; the translation needs the T-bill CAGR and was not registered |
| Verdict | "no band beats the plain SMA200 with statistical significance" | true for the Reality Check; the SPA rejects in 3 of 40 tests (U2, U6, U8) | H4 failed; none survives a correction for 40 tests |

## Conclusion / what I'd run

- **Is +4/−3 a lucky point on a flat plateau? On this evidence, yes.** It is on the plateau (H1), the data cannot choose it over ±2% or the plain SMA200 (H3: the best of the plane beats its edge in 92.5% of the histories), the author's own window is the one in which it ranks first (H2), the winner of the search does not keep its edge (H5, H6, H7), and the one registered bar that fails (H4) qualifies the post's sentence rather than overturning the reading: three SPA rejections in 40 tests, which a correction for multiple testing (post hoc, not registered) would remove.
- **What the bands do** is trade less: 0.9 to 1.5 switches a year, with about the same return as the plain SMA200 on SPY → UPRO / T-bills, and 2.8–3.6 points a year more in the universes that exit into IEF from 1962 (the effect of IEF and of the later start are not separated here).
- **What I'd run**: what the post's author runs, ±2% on SPY → UPRO, for the same reason (fewer trades) and not because it is better, and without re-tuning it. No rule passes the five required gates, the last 12 months were −15% to −22% for each of the three rules, and everything before 2010 is simulated.

## Fund due diligence (Rule 6)

The funds this study recommends or holds are UPRO (the "on" asset of the ±2% rule) and IEF (the "off" asset). They were read for study return-stacking/004 on 2026-12-07 and 2026-12-08, within a month of this report, and were not read again for this one.

| Fund | Role | Expense ratio | Net assets | Inception | Source | What to watch |
|---|---|---:|---:|---|---|---|
| UPRO | the "on" asset of the sleeve | 0.88% (gross and net; contractual waiver through 2027-09-30) | $4.57B, snapshot of 2026-12-07 | 2009-06-25 | [ProShares UPRO page](https://www.proshares.com/our-etfs/leveraged-and-inverse/upro), 2026-12-07 | 3× the daily S&P 500 return: other holding periods differ materially |
| IEF | the "off" asset of the sleeve | 0.15% (net, as stated in the prospectus) | $45.37B, as of 2026-12-07 | 2002-07-22 | [iShares IEF page](https://www.ishares.com/us/products/239456/ishares-7-10-year-treasury-bond-etf), 2026-12-07 | tracks the ICE U.S. Treasury 7-10 Year Bond Index (effective duration 6.92 years as of 2026-12-07): a rate shock hits the off position |

## Caveats

- **Simulated data.** The funds launched between 2006 and 2010; before that the store's formula applies leverage to the simulated SPY, QQQ and SMH, so 3× in 1929–1932 and TQQQ in 2000–2002 are stress tests, not tradable histories. TQQQ, SOXL, TECL, UPRO (3×) and SSO, QLD, USD (2×) are daily-reset leveraged funds: this study models them by formula. No due diligence was done for TQQQ, SSO, QLD, SOXL, TECL, USD, QQQ, SPY, SMH, VGT, FTEC and XLK, which appear only as tested or historical series; UPRO and IEF are in the section above.
- **The sample is one history**, 98 years for SPY and 40 for QQQ; the 1987–1999 stretch of QQQ is short and decides the robust region. "Since the post" (2025-09-17 on) is 14 months including one sell-off month; it is one more point against the pick, not a verdict.
- **No correction across the forty Reality Check and SPA tests, nor Holm or BHY haircuts**; the PBO runs on 10 blocks (the post's 16 do not fit the memory ceiling), so the PBO is coarser. The whole-grid statistics use the base to 2026-11-27, the post's tables the post's end.
- **Costs** are a flat 5 bps a side; spreads in 2008 and 2020 were wider. Taxes are only in the tax table.
- **The deflated Sharpe of the best cell** is far below 0.05 in the universes table because a leveraged equity exposure over decades has a Sharpe above zero after deflation; it says nothing about the timing rule, whose test is the Reality Check and SPA. The deflated Sharpe gate at the family count fails for the rules.
- **Post-hoc sections**: the sector pairs and behaviour of the post (sections 6 and 7) were not pre-registered there either. The SOXL, USD and VGT / FTEC results depend on series with short histories.

## Reproduce

```
uv run python studies/trend-sleeve/000-sma200-band-overfit/src/run.py    # the ten grids take about a minute each on 4 processes; --fresh rebuilds the cache, --render redraws tables and figures
uv run pytest studies/trend-sleeve/000-sma200-band-overfit/tests
```

The run reads only the market store (`oq_data.store`), the registered `meta.yaml` and the ledger. The grids are cached in `cache/` (untracked) so a crash costs only the blocks after it. Under the memory ceiling: `systemd-run --user --wait --pipe -p MemoryMax=10G -p MemorySwapMax=0 uv run python studies/trend-sleeve/000-sma200-band-overfit/src/run.py`.

## References

- White, *A Reality Check for Data Snooping* (2000), and Hansen, *A Test for Superior Predictive Ability* (2005).
- Bailey, Borwein, Lopez de Prado and Zhu, the probability of backtest overfitting (2017); Bailey and Lopez de Prado, the deflated Sharpe ratio (2014); Harvey and Liu, *Backtesting* (2015).
- Pardo, *The Evaluation and Optimization of Trading Strategies* (parameter plateaus); Carver, *Systematic Trading* (volatility-scaled rules).
- r/LETFs post #18: <https://www.reddit.com/r/LETFs/comments/1xgux66/the_spy_200sma_43_tqqq_rule_isnt_special_i_tested/>
- The post that popularised the rule: <https://www.reddit.com/r/LETFs/comments/1nhye66/spy_200sma_43_tqqqqqq_long_term_investment/>
- Study return-stacking/004 (the ±2% sleeve rule) and study foundation/002 (the relative-equity metric).
