---
title: "GPA, RSI/volatility and Olympus against the SMA200 slice: none replaces it (0 of 16 swaps, the best +0.64 points a year at P 0.95 fails the bootstrap gate), the whole Olympus has a drawdown 9 points shallower than the final portfolio but its +1.34 points a year (P 0.80) come from one decade"
slug: trend-sleeve/013-gpa-olympus-vs-sma200
date: 2026-12-10
status: draft
language: en
series: trend-sleeve
asset_class: [us-equity, letf, gold, managed-futures, treasuries]
topics: [rebalancing, rsi, volatility-filter, replication, overfit, tax, leveraged-etf, placebo]
related: [trend-sleeve/001-sleeve-verification, trend-sleeve/004-sleeve-signal-upgrades, trend-sleeve/007-tqqq-dipbuy-shield, trend-sleeve/012-public-rules-vs-sleeve, portfolio/000-return-stacking-final-portfolio]
---

# GPA, RSI/volatility and Olympus against the SMA200 slice: none replaces it (0 of 16 swaps, the best +0.64 points a year at P 0.95 fails the bootstrap gate), the whole Olympus has a drawdown 9 points shallower than the final portfolio but its +1.34 points a year (P 0.80) come from one decade

**TL;DR**

- **The original post is a draft that was never published**: the unpublished `post/reddit.md` of the legacy study, which sets u/hillionman's three public strategies (GPA, RSI/volatility, Olympus) against a 45 RSST / 35 GDE / 20 slice portfolio. This study rebuilds its numbers cell by cell and then asks the question the draft did not: does any of it replace the published slice?
- **No configuration replaces the slice** (SMA200 +-2% of SPY into UPRO, IEF while off; 20% of the final portfolio of `portfolio/000`). Of 16 candidates under the swap rule frozen in `trend-sleeve/004`, 0 swap (H3 holds). Two reach P(CAGR above the base) of 0.95: H3_ROTV (+0.53 points a year, P 0.958) and H4_ROTVR (+0.64, P 0.954), the hybrids that put the volatility filter in front of UPRO; both fail the bootstrap gate. Olympus itself is 0.41 points a year below the slice (P 0.30).
- **The whole Olympus does not replace the whole final portfolio** (H4 holds): a gap of +1.34 points a year after tax on MAIN (14.71% against 13.19%, a plain difference of +1.52) at P 0.80, and -0.13 against the 100% rotation (P 0.48). What is robust is the drawdown: -31.5% against -40.5%, 9.0 points shallower, and shallower in 91% of the rolling 10-year windows of the draft's 1988 path to 2026-09-30 (H5 holds).
- **The gain is one decade** (H6 holds): Olympus minus the final portfolio is +5.5 points a year in 2000-2009 and -1.0 from 2010 to the end; from three later entry dates the gap is +0.24, -0.89 and -0.04.
- **Two registered hypotheses fall.** The V2 placebo gives p(max drawdown) 0.050 against a bar of less than 0.05 (H7 falls by the width of a hair; p(CAGR) 0.109), and the 125 RSI cells have a rank correlation of +0.065 between the 1988-1999 and later Sharpes, not at most 0 (H8 falls: no sign of a fit, and no sign of persistence either). The replication of the author reproduces 8 of 9 cells (H1) and the parity with the draft 319 of 348 (H2).

## Why

`trend-sleeve/000` to `/012` settled a slice (SPY against its SMA200 with a 2% band, UPRO on, IEF off) and then tested replacements for it: other indicators, other vehicles, a dip-buy shield, 65 public rules. u/hillionman's strategies are a different kind of candidate: they do not time the market with one indicator but hold five assets (TQQQ, gold, small-cap value in the US and abroad, managed futures), trim the TQQQ slice when it grows, and move it to refuge assets when the volatility of the QQQ jumps; the third post combines that book (the GPA) with a tactical RSI/volatility book into the Olympus. The legacy repository ran a study on them, wrote a post of it and never published it. The draft compares Olympus with a 45 RSST / 35 GDE / 20 slice portfolio, which is the repository's final portfolio under another name (the backtest models JPFP as RSST, so 30 RSST / 15 JPFP equals 45 RSST).

The questions registered before the decision passes ran: (a) does any of the 16 configurations replace the slice in the final portfolio, and (b) does the whole Olympus replace the whole final portfolio, which is the draft's comparison. The expected answer, written before the decision passes ran, was no to both, with the drawdown as the robust part.

## Data & method

- **Data.** `oq_data.store` (total return, simulated before inception): `TQQQ`, `SQQQ` (a -3x of the QQQ, simulated before launch), the gold chain (real GLD, a simulation before; the 2x `UGL` chain for the GPA of post 1), the KMLM chain (from 1987-12-31), AVUV (from 1926) and AVDV (from 1969) chains, `IEFSIM`, `UPROSIM`, `SPYSIM`, `QQQSIM` (volatility and RSI) with the QQQ's real overnight gap, `CASHX` and `VXUSSIM`. The yfinance sync added DFSVX (8,505 rows from 1993-02-26) and DISVX (8,040 rows from 1994-12-29) for the small-cap chains. The store's frame ends on 2026-11-27; no leg is stale.
- **The 152 configurations** (`meta.yaml`, registered before any decision pass ran; family `leveraged-sleeve-signal`): 14 of the legacy's family (GPA with UGL, HMEA without V2, the repository preset GPA_REPO, R4, OLYMPUS, RSI5, and GPA_OG at the eight phases of the 24-month calendar), 124 more RSI cells (period {10, 12, 14, 16, 18} x oversold {25 to 35} x overbought {75 to 85}), 8 more V2 cells (exit {0.30, 0.35, 0.40} x re-entry {0.20, 0.25, 0.30}), 2 variants of post 2 and the 4 hybrids of the legacy (H1_MIX, H2_P45V, H3_ROTV, H4_ROTVR). 152 = 14 + 124 + 8 + 2 + 4. The author declares about 300 trials, so the DSR is also read at 152, 149, 153 and 300.
- **The rules.** GPA: 20% each of TQQQ, gold, AVUV, AVDV and KMLM, TQQQ trimmed back when it reaches 40% of the book, a band of 20 points on the diversifiers, a full rebalance every 24 months. V2 filter (GPA OG): when the 20-day volatility of the QQQ passes 35% annualised, the TQQQ slice moves half to KMLM and half to gold, until it falls under 25%. R4: the tactical book of post 3 (thirds TQQQ / KMLM / gold, the RSI(14) dip bought only above the SMA200 of the QQQ, a 10-point band). Olympus: 70% GPA OG + 30% R4, back to 70 / 30 every 24 months. RSI5: RSI(14) above 80 to SQQQ, below 30 to TQQQ, half size when the volatility is high.
- **Three rulers.** *S*: the rule alone at 100%. *P*: the rule in the 20% slice of the final portfolio of `portfolio/000` (30 RSST / 15 JPFP / 35 GDE / 20 slice); this is decision (a). *W*: the candidate at 100% in the S ruler against the whole final portfolio in P; this is decision (b). All three are D+1 (decide at the close of t, trade at the close of t + 1; the books' own trim, band and calendar trades act at the close of the day they trigger, as the draft's), 5 bps a side, the 15% tax of Law 14.754 with the final liquidation, monthly rebalance schedule.
- **A price-only pre-pass.** The books are path-dependent (the trim, the band and the calendar depend on the weights the book itself drifted to), so they run first without cost or tax on a batch axis; the days on which they trade (their events, the month ends and day 0) go to the repository's simulator as the schedule, and the simulator then reproduces the book's NAV (relative error at most 3e-15 for OLYMPUS, GPA_OG and R4; the tolerance is 1e-9). Passing the trade days as the schedule matters: without it a rebalance back to the identical target is skipped and the identity fails (a regression test pins it).
- **The swap rule** (frozen in `trend-sleeve/004`, copied from the decision rule of `trend-sleeve/012`): (i) P(CAGR above the base) at least 0.95 by the paired stationary bootstrap of the monthly log-return difference (5,000 paths, mean block 12 months), (ii) the gates `pbo`, `walk_forward`, `bootstrap` and `cost_stress` pass on the daily difference curve before tax, (iii) the maximum drawdown is at most 2 points deeper. The DSR is reported, not required. Clauses (i) and (iii) are cheap and decide first; the gates are computed for every candidate that passes both and for the best gap.
- **"Gap".** In the P and W rulers the gap is the annualised mean of the monthly log-return difference between candidate and base, `exp(12 x mean) - 1`, the quantity the paired bootstrap tests; it is not the difference of the two printed CAGRs (Olympus against the final portfolio: gap +1.34, plain difference 14.71% - 13.19% = +1.52 points). The S-ruler tables and the era columns (2000-09, 2010-26) print the plain CAGR difference and say so in their header; H6 is registered on it, and on the log gap the eras are smaller in absolute size (not tabulated here).
- **Windows.** MAIN starts 1999-12-31 and ends 2026-11-27; the long window starts 1988-01-04 (the first session of the KMLM chain); the draft's own windows end 2026-09-30; entry dates 2003-01-02, 2010-01-04 and 2015-01-02; eras 2000-09 and 2010-26.
- **Integrity before reading anything.** The base on the S ruler equals `slice.SLICE_IEF.net.cagr` of `trend-sleeve/001` (15.00%, difference 0), the base in P equals `portfolio.FINAL.headline_net` of `portfolio/000` (13.56% CAGR, -40.47% maximum drawdown, difference under 2e-16; this is the headline, taxed as it goes, and the decision metric also taxes the final liquidation, which gives the 13.19% on MAIN used everywhere below), every weight row sums to 1 (4.4e-16), and cutting the inputs at 12 dates and rebuilding OLYMPUS, GPA_OG and RSI5 moves none of the rows before the cut (0 changes).

| identity | this | cited | abs diff |
|---|---|---|---|
| S_base_is_017.cagr | 0.14999975 | 0.14999975 | 0.00e+00 |
| FINAL_base_is_015.cagr | 0.13555676 | 0.13555676 | 0.00e+00 |
| FINAL_base_is_015.mdd | -0.40471187 | -0.40471187 | 1.67e-16 |
| pre-pass is the simulator, OLYMPUS | 1.8e-15 | 0 | 1.8e-15 |
| pre-pass is the simulator, GPA_OG | 2.8e-15 | 0 | 2.8e-15 |
| pre-pass is the simulator, R4 | 2.9e-15 | 0 | 2.9e-15 |
| weights sum to 1 | 4.4e-16 | 0 | 4.4e-16 |
| no look-ahead | 0 | 0 | 0 |

## Registered hypotheses

| hypothesis | bar | result | verdict |
|---|---|---|---|
| H1 replication of the author | at least 75% of 9 cells within 1.5 pts CAGR and 3 pts max DD | 8 of 9 (89%); failed: gpa_og_no_v2 | holds |
| H2 parity with the draft | at least 75% of the draft's cells inside the tolerances; gates count exact | 319 of 348 (92%); gates 2 of 6 against the final portfolio and 1 of 6 against ROT100, as the draft | holds |
| H3 decision (a) | none of 16 candidates swaps | 0 swap; 2 reach P >= 0.95; best gap +0.64 pts (H4_ROTVR) | holds |
| H4 decision (b) | Olympus replaces neither the final portfolio nor ROT100 | 0 swap; P 0.80 against the final portfolio, 0.48 against ROT100 | holds |
| H5 drawdown is the robust part | >= 5 pts shallower and in >= 90% of the 10-year windows | +9.0 pts; 91.3% | holds |
| H6 one decade | >= +3 pts in 2000-09 and <= 0 from 2010 | +5.5 and -1.0 | holds |
| H7 V2 cuts drawdown, not return | p(max DD) < 0.05 and p(CAGR) >= 0.05 | p(max DD) 0.050, p(CAGR) 0.109 | falls |
| H8 the RSI is a fit | rank correlation <= 0 | +0.065 (n 125) | falls |
| H9 execution weighs | same close >= 5 pts above next close | 31.7% against 21.3% (+10.4) | holds |
| H10 V2 does not serve the SPY | H3_ROTV 5 pts below the base in 1988-99 and a deeper drawdown | -10.3 pts; -71.3% against -60.2% | holds |

## Replication: the author's own convention

Each rule is rebuilt in the author's convention (no tax, the author's cost, the author's fill) on the store's data, one row per number the author published. The windows are each cell's own (five of the nine start in 1995 or 1999, the others in 1988; the legacy's author panel starts in 1986 for three cells).

| cell | rule | window | fill | cost (bps) | author CAGR | rebuilt CAGR | diff (pts) | author max DD | rebuilt max DD | diff DD (pts) | legacy CAGR / max DD | reproduces |
|---|---|---|---|---:|---|---|---|---|---|---|---|---|
| gpa_post1_ugl | GPA | 1995-01-03 to 2026-07-10 | close | 0 | 20.57% | 20.22% | -0.35 | -45.3% | -43.8% | +1.5 | 20.46% / -43.9% | yes |
| rsi_vol_next_open | RSI5 | 1999-03-10 to 2026-11-27 | open | 10 | 27.70% | 27.68% | -0.02 | -27.5% | -27.6% | -0.1 | 28.40% / -27.6% | yes |
| rsi_vol_next_close | RSI5 | 1999-03-10 to 2026-11-27 | close | 10 | 20.70% | 21.27% | +0.57 | — | -38.5% | — | 21.68% / -38.3% | yes |
| rsi_vol_no_sqqq | RSI5_NOSQQQ | 1999-03-10 to 2026-11-27 | open | 10 | 25.20% | 25.27% | +0.07 | — | -27.6% | — | 25.92% / -27.6% | yes |
| rsi_vol_full_dip | RSI5_FULLDIP | 1999-03-10 to 2026-11-27 | open | 10 | 29.40% | 28.39% | -1.01 | -45.0% | -45.4% | -0.4 | 29.43% / -45.4% | yes |
| gpa_og | GPA_OG | 1988-01-04 to 2026-11-27 | close | 0 | 17.75% | 16.72% | -1.03 | -36.1% | -34.7% | +1.4 | 17.03% / -34.7% | yes |
| gpa_og_no_v2 | HMEA | 1988-01-04 to 2026-11-27 | close | 0 | 18.40% | 17.23% | -1.17 | -46.6% | -40.5% | +6.1 | 17.72% / -40.6% | no |
| olympus_minus_gpa_og | OLYMPUS | 1988-01-04 to 2026-11-27 | close | 5 | 0.90% | 0.70% | -0.20 | — | -31.3% | — | 0.64% / None | yes |
| gpa_repo_preset | GPA_REPO | 1988-01-04 to 2024-03-28 | close | 0 | 19.30% | 18.91% | -0.39 | -38.0% | -37.7% | +0.3 | 18.93% / -37.7% | yes |

Eight of nine reproduce. RSI5 at the next open (27.68% against 27.7%, -27.6% against -27.5%) and without SQQQ (25.27% against 25.2%) match; the next close is 0.57 points above the author's 20.7%. The cell that fails is the GPA OG without the V2 filter: the CAGR is 1.17 points below the author's, but the drawdown is -40.5% against -46.6%, and the legacy's rebuild on its own data also gives -40.6%, so neither port finds the author's -46.6%. A failed replication is a result and is not adjusted.

## The draft's numbers, rebuilt after tax

The draft's tables (full period, decades, trailing windows, rolling windows, calendar years, the six gates) are rebuilt after tax with the draft's convention on the draft's window (to 2026-09-30). In its first table the draft's Olympus makes 16.1% from 1988 and this study 16.2%; the 100% rotation 17.7% against 17.3%; the SPY 11.3% against 11.4%.

| holding | 1988 | 2000 | 2016 |
|---|---|---|---|
| OLYMPUS | 16.2% (17.9%) / -32% / 0.79  [draft 16.1% / -32% / 0.79] | 15.5% (17.1%) / -32% / 0.86  [draft 15.4% / -32% / 0.86] | 20.3% (22.3%) / -20% / 1.05  [draft 20.1% / -21% / 1.04] |
| ROT100 | 17.3% (19.5%) / -60% / 0.56  [draft 17.7% / -59% / 0.57] | 16.5% (18.8%) / -58% / 0.59  [draft 16.1% / -58% / 0.59] | 23.3% (26.0%) / -58% / 0.67  [draft 24.1% / -58% / 0.67] |
| FINAL | 16.6% (17.9%) / -40% / 0.78  [draft 15.7% / -41% / 0.74] | 14.3% (15.5%) / -40% / 0.71  [draft 14.3% / -40% / 0.72] | 21.8% (23.3%) / -34% / 0.96  [draft 22.0% / -34% / 0.96] |
| P40 | 16.3% (17.7%) / -39% / 0.77  [draft 15.5% / -41% / 0.73] | 14.5% (15.7%) / -41% / 0.72  [draft 14.4% / -41% / 0.73] | 22.0% (23.5%) / -34% / 0.97  [draft 22.2% / -34% / 0.97] |
| GPA_OG | 15.6% (17.1%) / -35% / 0.77  [draft 15.7% / -35% / 0.77] | 15.2% (16.5%) / -35% / 0.84  [draft 15.1% / -35% / 0.84] | n/a |
| SPY | 11.4% (11.4%) / -55% / 0.62  [draft 11.3% / -55% / 0.61] | 8.4% (8.4%) / -55% / 0.49  [draft 8.3% / -55% / 0.49] | 15.9% (15.9%) / -34% / 0.85  [draft 15.8% / -34% / 0.85] |

| period | OLYMPUS | ROT100 | FINAL | Olympus - final (pts) | Olympus - ROT100 (pts) |
|---|---|---|---|---|---|
| 1988-89 | 17.5% / -13% | 32.3% / -23% | 27.4% / -12% | -9.9 | -14.8 |
| 1990s | 17.8% / -22% | 18.8% / -51% | 19.1% / -22% | -1.3 | -1.0 |
| 2000s | 12.8% / -32% | 7.8% / -49% | 7.3% / -40% | +5.4 | +5.0 |
| 2010s | 15.0% / -20% | 21.5% / -53% | 17.9% / -26% | -2.8 | -6.5 |
| 2020- | 20.5% / -20% | 19.8% / -58% | 22.5% / -36% | -2.1 | +0.7 |

| last | OLYMPUS | ROT100 | FINAL |
|---|---|---|---|
| 1 years | 23.1% / -11% | 1.6% / -29% | 21.7% / -17% |
| 3 years | 24.9% / -20% | 32.6% / -29% | 34.5% / -22% |
| 5 years | 18.0% / -20% | 11.2% / -58% | 20.1% / -25% |
| 10 years | 19.1% / -20% | 22.4% / -58% | 21.5% / -36% |
| 15 years | 18.0% / -20% | 22.3% / -58% | 20.3% / -36% |
| 20 years | 16.5% / -32% | 19.3% / -58% | 17.8% / -40% |
| 25 years | 16.6% / -32% | 18.1% / -58% | 17.4% / -40% |
| 30 years | 16.6% / -32% | 17.1% / -60% | 16.2% / -40% |

| window | windows | beats final (CAGR) | smaller DD than final | beats ROT100 (CAGR) | smaller DD than ROT100 |
|---|---:|---|---|---|---|
| 1 years | 453 | 46% | 64% | 46% | 96% |
| 3 years | 429 | 49% | 67% | 52% | 100% |
| 5 years | 405 | 48% | 77% | 50% | 100% |
| 10 years | 345 | 45% | 91% | 35% | 100% |
| 15 years | 285 | 60% | 100% | 33% | 100% |
| 20 years | 225 | 70% | 100% | 40% | 100% |

![Growth of US$ 10,000 since 1988](assets/fig01-growth-1988.png)

![Wealth ratio of Olympus](assets/fig02-wealth-ratio.png)

![Drawdowns](assets/fig03-drawdowns.png)

![CAGR by decade](assets/fig04-cagr-by-decade.png)

![Win rates by window length](assets/fig05-win-rates.png)

319 of 348 cells are inside the registered tolerances (H2 holds). 27 of the 29 misses involve the final portfolio (the draft's 45 / 35 / 20 is this repository's 30 / 15 / 35 / 20 in the backtest, so the composition is the same; the cause of the gap is not isolated: the misses are confined to the 1988 path of the final portfolio, which is built from the long-history funds of `portfolio/000`, while the 2000 and 2016 cells of the final portfolio match); the other two are Olympus in 1988-89 (17.5% against the draft's 16.1%) and the gap to ROT100 that depends on it. The comparison with the final portfolio is therefore not reproduced where it matters most: the draft reads Olympus ahead of the final portfolio in 69%, 81% and 89% of the rolling 10, 15 and 20-year windows; here it is 45%, 60% and 70% (the 10, 15 and 20-year rows of the rolling table above), because the final portfolio rebuilt here is stronger in the 2010s (17.9% against the draft's 15.8%). The drawdown shares (smaller than the final portfolio in 91%, 100% and 100%) hold.

The six gates of the draft are rebuilt with the draft's own tests. Against the final portfolio 2 of 6 pass and against ROT100 1 of 6, the draft's counts exactly:

| test | final: rebuilt | final: draft | ROT100: rebuilt | ROT100: draft |
|---|---|---:|---|---:|
| average gap (pts/yr) | 1.19 | 1.1 | -0.68 | -0.9 |
| bootstrap ahead (%) | 79.34 | 76 | 43.74 | 41 |
| PBO | 0.15 | 0.16 | 0.40 | 0.41 |
| DSR p (n 149) | 0.98 | 0.98 | 1.00 | 1.0 |
| walk-forward positive of 8 | 5.00 | 5 | 5.00 | 5 |
| 99.9% interval, lower end (pts/yr) | -3.20 | -3.3 | -12.73 | -14.5 |
| gap at 2x costs (pts/yr) | 1.19 | 1.1 | -0.58 | -0.8 |
| gap at 3x costs (pts/yr) | 1.20 | 1.0 | -0.48 | -0.7 |
| gap from 2016-11-04 (pts/yr) | -1.12 | -1.3 | -1.73 | -1.8 |
| last 3 years (%) | -15.02 | -15.7 | -16.53 | -17.0 |
| gates passed | 2.00 | 2 | 1.00 | 1 |

## Decision (a): the 16 candidates in the slice's place

Each candidate takes the place of the slice in the final portfolio (the P ruler, MAIN, after tax with the final liquidation). The base makes 13.19% a year.

| rule | CAGR after tax | base CAGR | gap (pts) | P(beats) | max DD | DD vs base (pts) | fails | swap |
|---|---|---|---|---|---|---|---|---|
| GPA | 12.7% | 13.2% | -0.46 | 0.29 | -44.4% | -3.9 | p_cagr, drawdown | no |
| HMEA | 12.4% | 13.2% | -0.69 | 0.18 | -43.7% | -3.2 | p_cagr, drawdown | no |
| GPA_REPO | 13.0% | 13.2% | -0.20 | 0.38 | -42.6% | -2.1 | p_cagr, drawdown | no |
| R4 | 13.0% | 13.2% | -0.21 | 0.40 | -39.9% | +0.5 | p_cagr | no |
| OLYMPUS | 12.7% | 13.2% | -0.41 | 0.30 | -41.5% | -1.0 | p_cagr | no |
| RSI5 | 13.7% | 13.2% | +0.41 | 0.66 | -41.2% | -0.7 | p_cagr | no |
| GPA_OG@2 | 12.5% | 13.2% | -0.58 | 0.22 | -42.5% | -2.0 | p_cagr, drawdown | no |
| GPA_OG@5 | 12.5% | 13.2% | -0.57 | 0.23 | -43.0% | -2.5 | p_cagr, drawdown | no |
| GPA_OG@8 | 12.6% | 13.2% | -0.52 | 0.24 | -42.5% | -2.0 | p_cagr, drawdown | no |
| GPA_OG | 12.6% | 13.2% | -0.49 | 0.26 | -42.1% | -1.7 | p_cagr | no |
| GPA_OG@14 | 12.7% | 13.2% | -0.45 | 0.28 | -42.1% | -1.6 | p_cagr | no |
| GPA_OG@17 | 12.5% | 13.2% | -0.60 | 0.22 | -41.7% | -1.2 | p_cagr | no |
| GPA_OG@20 | 12.5% | 13.2% | -0.61 | 0.22 | -41.8% | -1.3 | p_cagr | no |
| GPA_OG@23 | 12.5% | 13.2% | -0.63 | 0.21 | -42.2% | -1.7 | p_cagr | no |
| H3_ROTV | 13.8% | 13.2% | +0.53 | 0.96 | -40.5% | -0.0 | gates | no |
| H4_ROTVR | 13.9% | 13.2% | +0.64 | 0.95 | -40.0% | +0.5 | gates | no |

Thirteen of the 16 are behind the base (the Olympus -0.41 points, P 0.30; GPA_OG at the author's phase -0.49, P 0.26). RSI5 is ahead by +0.41 (P 0.66). The two hybrids that put the V2 filter in front of UPRO (H3_ROTV: UPRO only while SPY is above its SMA200 +-2% **and** the QQQ volatility is under the V2 limit; H4_ROTVR is the same rule with a 50% KMLM / 50% gold refuge in place of IEF) are ahead by +0.53 and +0.64 at P 0.958 and 0.954, with a maximum drawdown equal to the base's for H3_ROTV (difference 0.0 points) and 0.5 points shallower for H4_ROTVR. They pass clauses (i) and (iii) and fail the gates: the bootstrap gate fails on the daily difference curve (the interval of the Sharpe difference of H4_ROTVR is [-0.31, 0.71]), while the PBO (0.31) and the walk-forward (7 of 8) pass. The family as a whole has no superior candidate: SPA p 0.316 and reality-check p 0.438 over the 16.

| ruler | candidate | pbo | walk_forward | bootstrap | cost_stress | DSR p (family n) | PBO | walk-forward | swap | fails |
|---|---|---|---|---|---|---|---|---|---|---|
| P | H3_ROTV | pass | pass | fail | pass | 1.000 | 0.31 | 7 of 8 | no | gates |
| P | H4_ROTVR | pass | pass | fail | pass | 1.000 | 0.31 | 7 of 8 | no | gates |
| W | OLYMPUS vs FINAL | pass | pass | fail | pass | 1.000 | 0.10 | 6 of 8 | no | p_cagr, gates |
| W | GPA_OG vs FINAL | pass | fail | fail | pass | 1.000 | 0.10 | 5 of 8 | no | p_cagr, gates |
| W | H1_MIX vs FINAL | pass | pass | fail | pass | 1.000 | 0.10 | 6 of 8 | no | p_cagr, gates |
| W | OLYMPUS vs ROT100 | pass | fail | fail | pass | 1.000 | 0.00 | 4 of 8 | no | p_cagr, gates |

The slice alone (ruler S; this table prints the plain CAGR difference) shows where the hybrids come from: from 1999 H3_ROTV makes +3.10 points a year over the base (P 0.96) from 1999 only (the rule was not decomposed by episode); from 1988 the same rule is -1.15 points behind (P 0.32) with a maximum drawdown of -71% against -60%, and in 1988-1999 it makes 10.2% against the base's 20.5% (H10 holds: in the 1990s the volatility filter keeps the rotation out of the run-up).

| rule | window | CAGR after tax | max DD | base CAGR | base max DD | CAGR difference (pts) | P(beats) |
|---|---|---|---|---|---|---|---|
| GPA | 1999-12-31 to 2026-11-27 | 14.4% | -44% | 14.9% | -58% | -0.41 | 0.46 |
| GPA | 1988-01-04 to 2026-11-27 | 15.9% | -44% | 16.6% | -60% | -0.67 | 0.44 |
| HMEA | 1999-12-31 to 2026-11-27 | 13.1% | -41% | 14.9% | -58% | -1.73 | 0.34 |
| HMEA | 1988-01-04 to 2026-11-27 | 15.6% | -41% | 16.6% | -60% | -0.94 | 0.41 |
| GPA_REPO | 1999-12-31 to 2026-11-27 | 15.9% | -38% | 14.9% | -58% | +1.06 | 0.59 |
| GPA_REPO | 1988-01-04 to 2026-11-27 | 16.6% | -38% | 16.6% | -60% | +0.00 | 0.50 |
| R4 | 1999-12-31 to 2026-11-27 | 15.4% | -29% | 14.9% | -58% | +0.55 | 0.54 |
| R4 | 1988-01-04 to 2026-11-27 | 16.7% | -29% | 16.6% | -60% | +0.07 | 0.50 |
| OLYMPUS | 1999-12-31 to 2026-11-27 | 14.7% | -32% | 14.9% | -58% | -0.15 | 0.48 |
| OLYMPUS | 1988-01-04 to 2026-11-27 | 15.6% | -32% | 16.6% | -60% | -1.00 | 0.41 |
| RSI5 | 1999-12-31 to 2026-11-27 | 18.8% | -38% | 14.9% | -58% | +3.92 | 0.76 |
| RSI5 | 1988-01-04 to 2026-11-27 | 18.2% | -44% | 16.6% | -60% | +1.63 | 0.62 |
| GPA_OG@2 | 1999-12-31 to 2026-11-27 | 13.8% | -36% | 14.9% | -58% | -1.10 | 0.40 |
| GPA_OG@2 | 1988-01-04 to 2026-11-27 | 14.3% | -36% | 16.6% | -60% | -2.27 | 0.30 |
| GPA_OG@5 | 1999-12-31 to 2026-11-27 | 13.8% | -39% | 14.9% | -58% | -1.03 | 0.40 |
| GPA_OG@5 | 1988-01-04 to 2026-11-27 | 14.4% | -39% | 16.6% | -60% | -2.19 | 0.30 |
| GPA_OG@8 | 1999-12-31 to 2026-11-27 | 14.1% | -36% | 14.9% | -58% | -0.74 | 0.43 |
| GPA_OG@8 | 1988-01-04 to 2026-11-27 | 14.9% | -36% | 16.6% | -60% | -1.72 | 0.35 |
| GPA_OG | 1999-12-31 to 2026-11-27 | 14.3% | -35% | 14.9% | -58% | -0.53 | 0.45 |
| GPA_OG | 1988-01-04 to 2026-11-27 | 15.0% | -35% | 16.6% | -60% | -1.57 | 0.36 |
| GPA_OG@14 | 1999-12-31 to 2026-11-27 | 14.5% | -35% | 14.9% | -58% | -0.33 | 0.47 |
| GPA_OG@14 | 1988-01-04 to 2026-11-27 | 15.0% | -35% | 16.6% | -60% | -1.55 | 0.36 |
| GPA_OG@17 | 1999-12-31 to 2026-11-27 | 13.7% | -32% | 14.9% | -58% | -1.18 | 0.39 |
| GPA_OG@17 | 1988-01-04 to 2026-11-27 | 14.0% | -32% | 16.6% | -60% | -2.60 | 0.27 |
| GPA_OG@20 | 1999-12-31 to 2026-11-27 | 13.6% | -32% | 14.9% | -58% | -1.23 | 0.39 |
| GPA_OG@20 | 1988-01-04 to 2026-11-27 | 14.0% | -32% | 16.6% | -60% | -2.54 | 0.27 |
| GPA_OG@23 | 1999-12-31 to 2026-11-27 | 13.5% | -35% | 14.9% | -58% | -1.36 | 0.38 |
| GPA_OG@23 | 1988-01-04 to 2026-11-27 | 14.1% | -35% | 16.6% | -60% | -2.53 | 0.28 |
| H3_ROTV | 1999-12-31 to 2026-11-27 | 18.0% | -53% | 14.9% | -58% | +3.10 | 0.96 |
| H3_ROTV | 1988-01-04 to 2026-11-27 | 15.4% | -71% | 16.6% | -60% | -1.15 | 0.32 |
| H4_ROTVR | 1999-12-31 to 2026-11-27 | 18.6% | -53% | 14.9% | -58% | +3.72 | 0.95 |
| H4_ROTVR | 1988-01-04 to 2026-11-27 | 15.2% | -74% | 16.6% | -60% | -1.40 | 0.32 |
| RSI5_NOSQQQ | 1999-12-31 to 2026-11-27 | 17.7% | -38% | 14.9% | -58% | +2.88 | 0.69 |
| RSI5_NOSQQQ | 1988-01-04 to 2026-11-27 | 18.9% | -44% | 16.6% | -60% | +2.28 | 0.67 |
| RSI5_FULLDIP | 1999-12-31 to 2026-11-27 | 17.2% | -54% | 14.9% | -58% | +2.35 | 0.66 |
| RSI5_FULLDIP | 1988-01-04 to 2026-11-27 | 17.1% | -54% | 16.6% | -60% | +0.56 | 0.54 |

![The V2 placebo](assets/fig09-placebo.png)

## Decision (b): the whole Olympus against the whole final portfolio

The ruler W puts the candidate at 100% (the S ruler) against the final portfolio (the P ruler). It is the comparison of the draft, with the repository's final portfolio.

| candidate | against | CAGR after tax | base CAGR | gap (pts) | P(beats) | max DD | base max DD | DD vs base (pts) | CAGR difference 2000-09 (pts) | CAGR difference 2010-26 (pts) |
|---|---|---|---|---|---|---|---|---|---|---|
| OLYMPUS | final portfolio | 14.7% | 13.2% | +1.34 | 0.80 | -31.5% | -40.5% | +9.0 | +5.5 | -1.0 |
| GPA_OG | final portfolio | 14.3% | 13.2% | +1.00 | 0.74 | -34.7% | -40.5% | +5.7 | +5.4 | -1.5 |
| H1_MIX | final portfolio | 14.0% | 13.2% | +0.73 | 0.78 | -33.3% | -40.5% | +7.2 | +3.1 | -0.6 |
| OLYMPUS | ROT100 | 14.7% | 14.9% | -0.13 | 0.48 | -31.5% | -58.5% | +27.0 | +4.8 | -3.3 |

Olympus is 1.34 points a year ahead of the final portfolio on MAIN in the gap of the monthly log returns (14.71% against 13.19%, a plain difference of 1.52; P 0.80) with a maximum drawdown of -31.5% against -40.5%; it does not clear P 0.95 and fails the bootstrap gate, so there is no swap. Against the 100% rotation (the base slice alone) it gives up 0.13 points (P 0.48) for a drawdown 27 points shallower. In calendar years (the draft's path, 1988 to 2026-09-30) Olympus is ahead of the final portfolio in 19 of 39. The decade split is the result: +5.5 points a year in 2000-2009 (13.0% against 7.5%) and -1.0 from 2010 (15.8% against 16.8%).

![Rolling 10-year gap](assets/fig06-rolling-10y-gap.png)

![Calendar years](assets/fig07-calendar-gap.png)

The relative lens (P ruler, so the candidate sits in the 20% slice of the final portfolio, not at 100%; after tax, from 1999-12-31): the final portfolio with the base slice stays above SPY on 96.4% of days and ends at 3.45 times SPY; with Olympus in the slice it is above SPY on 99.8% of days and ends at 3.09 times, and ends at 0.9 times the final portfolio with the base slice (above it on 46.6% of days, a maximum relative drawdown of 28.9% against it). This is the slice swap of decision (a), not the whole Olympus of decision (b).

## The filter and the RSI

- **V2 placebo.** GPA OG from 1988 in the author's convention makes 16.72% with a maximum drawdown of -34.7%. The same durations out of the market placed on 1,000 random dates make a median 15.39% and -40.5% (24 V2 runs). p(max DD) is 0.050 and p(CAGR) 0.109: the filter cuts the drawdown by a margin that is at the edge of what chance gives (H7 falls on the bar, not by much) and the CAGR against random placements is inside the noise (p 0.109; the cost against having no filter, 17.23% to 16.72%, is not tested by the placebo).
- **V2 grid.** The 9 cells make between 13.78% and 16.93% a year and between -31.9% and -38.0% drawdown; the author's 0.35 / 0.25 (16.72%, -34.7%) is not the best cell by Sharpe (0.83; 0.30 / 0.30 makes 16.93%, -31.9%, 0.84). The cell without V2 (HMEA) makes 17.23% and -40.5%.
- **Calendar phase.** The GPA OG at the eight phases of the 24-month calendar makes between 15.49% and 16.72% (median 15.92%); the author's phase 11 is the best of the eight, by 0.8 points over the median.
- **The RSI grid.** The 125 RSI cells have a rank correlation of +0.065 between the monthly Sharpe of 1988-1999 (same close) and of 1999-03-10 to the end (next open); the author's 14 / 30 / 80 ranks 48th before and 37th after of 125 (H8 falls: the bar was a correlation of at most 0, the correlation is positive and near zero, which reads as no persistence and no anti-persistence).
- **Execution.** RSI5 from 1999-03-10 makes 31.7% at the same close, 27.7% at the next open and 21.3% at the next close: the unreachable fill is worth 10.4 points a year over the next close (H9 holds).

| item | value |
|---|---|
| V2 placebo: real CAGR / max DD | 16.72% / -34.7% |
| V2 placebo: median draw | 15.39% / -40.5% |
| V2 placebo: p(CAGR), p(max DD) | 0.109, 0.050 (1000 draws, 24 runs out) |
| calendar phases: min / median / max CAGR | 15.49% / 15.92% / 16.72% (1.22 pts) |
| RSI grid: Spearman of the monthly Sharpe, before and after 1999 | +0.065 (n 125) |
| RSI grid: rank of 14/30/80 by Sharpe, after / before 1999 | 37 / 48 of 125 |
| RSI5 from 1999-03-10: same close / next open / next close CAGR | 31.7% / 27.7% / 21.3% |

![The 125 RSI cells](assets/fig08-rsi-grid.png)

## Robustness

The gaps against the base, after tax:

| ruler | rule | gap 2x cost (pts) | gap 3x cost (pts) | gap D+0 (pts) | gap D+2 (pts) | CAGR difference 2000-09 (pts) | CAGR difference 2010-26 (pts) | gap from 2003-01-02 (pts) | gap from 2010-01-04 (pts) | gap from 2015-01-02 (pts) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | OLYMPUS | -0.38 | -0.36 | -0.00 | -0.07 | +0.6 | -1.2 | -0.73 | -1.00 | -0.17 |
| P | RSI5 | +0.35 | +0.29 | +2.28 | -0.14 | +1.3 | -0.1 | -0.13 | -0.07 | +0.58 |
| P | GPA_OG | -0.46 | -0.44 | -0.09 | -0.14 | +0.6 | -1.3 | -0.81 | -1.11 | -0.29 |
| P | H3_ROTV | +0.53 | +0.53 | +0.67 | +0.71 | +0.4 | +0.7 | +0.35 | +0.63 | +0.88 |
| P | H4_ROTVR | +0.64 | +0.64 | +0.80 | +0.80 | +0.6 | +0.8 | +0.57 | +0.71 | +1.24 |
| W | OLYMPUS | +1.35 | +1.35 | +1.68 | +1.59 | +5.5 | -1.0 | +0.24 | -0.89 | -0.04 |
| W | GPA_OG | +1.02 | +1.03 | +1.27 | +1.31 | +5.4 | -1.5 | -0.08 | -1.42 | -0.56 |
| W | H4_ROTVR | +4.65 | +4.53 | +3.86 | +3.90 | +3.6 | +6.6 | +4.75 | +5.60 | +4.95 |

- **Costs.** At 2x and 3x the 5 bps the Olympus gap in P is -0.38 and -0.36 points (from -0.41 at 1x); the whole-portfolio gap (W) is +1.35 and +1.35 (from +1.34). Costs are not what separates the books.
- **Timing.** At D+0 and D+2 the Olympus gap in P is -0.00 and -0.07; in W it is +1.68 and +1.59. RSI5, whose edge is the fill, goes from +0.41 at D+1 to +2.28 at D+0 and to -0.14 at D+2.
- **Eras and entries.** In W Olympus is +5.5 in 2000-09 and -1.0 in 2010-26; from 2003-01-02 +0.24, from 2010-01-04 -0.89, from 2015-01-02 -0.04. The hybrids are the stable ones in P (H4_ROTVR +0.57, +0.71 and +1.24 from the three entries) and are on the wrong side of the 1988 start.
- **Gates.** The four required gates are in the table of decision (a). The DSR p is about 1.000 at the family's n; at 149 to 300 trials it is 0.935 to 0.960 for H4_ROTVR and 0.957 to 0.974 for Olympus against the final portfolio (`dsr_p_at_n`). It is reported, not required.

## What changed vs the original post

| | The draft | Here | Why |
|---|---|---|---|
| Status | a draft of the legacy (`post/reddit.md`), never published | the draft is the "original post" of a replication | the images of the draft do not exist in the legacy |
| Comparison portfolio | 45 RSST / 35 GDE / 20 slice, "FINAL" | the repository's final portfolio, 30 RSST / 15 JPFP / 35 GDE / 20 slice (JPFP is RSST in the backtest, so the same weights); the draft's P45X variant (RSSX in place of a sleeve) is not rebuilt | the swap rule of `trend-sleeve/004` is defined on this portfolio; RSSX needs the bitcoin series and the calibrated spread of `return-stacking/001` |
| Ex-US equity | `VEASIM` | `VXUSSIM` | `VEASIM` is not in this store |
| Funds before launch | the draft's own series | real GLD and KMLM after launch and the real DFSVX and DISVX mutual funds before AVUV and AVDV, the store's simulation before them (as the draft) | the store's convention; only `VXUSSIM` for `VEASIM` differs |
| Tax and liquidation | after tax, per the draft's convention | 15% (Law 14.754) with the final liquidation | the decision metric of the repository |
| Window | to 2026-09-30 | MAIN to 2026-11-27, the draft's windows to 2026-09-30 for parity | the store's end |
| Gates | six tests of the draft (average gap, bootstrap, PBO, DSR, walk-forward, interval, costs, 2016 entry, last 3 years) | the swap rule of `trend-sleeve/004` (clause i, four gates, clause iii) | the repository's frozen decision rule; the draft's six are also rebuilt and match its counts |
| Author panel | the author's own data from 1986 | the store from 1988 | KMLM chain starts 1987-12-31 |
| Lessons of the draft | lesson 3: the V2 placebo has p(max DD) between 0.007 and 0.047; lesson 4: the RSI ranking reverses between 1988-1999 and later (rank correlation -0.24, the author's panel from 1986) | p(max DD) 0.050; correlation +0.065 | the first does not hold on the bar, the second does not hold at all; both are reported as falling (H7, H8) |
| Windows won | Olympus ahead of the final portfolio in 69%, 81% and 89% of the rolling 10, 15 and 20-year windows, and in 21 of 39 calendar years | 45%, 60% and 70%, and 19 of 39 | the rebuilt final portfolio is stronger in the 2010s; see parity |
| Not rebuilt | the author's panel errors (section 8.1 of the draft), the 46 switches, the day of 1987-10-19 | not rebuilt | they need the author's panel, which this store does not have |
| First run | | the replication and parity passes were first run in an exploratory form before the pre-registration commit landed (the commit hook runs the whole suite and takes minutes); no bar or hypothesis was changed after that | declared, not hidden |

## Conclusion / what I'd run

Keep the slice. None of the 16 candidates replaces it under the swap rule: 13 are behind it, RSI5 is +0.41 points at P 0.66, and the two hybrids that reach P 0.95 (+0.53 and +0.64 points a year) fail the bootstrap gate and, on the S ruler, do worse than the base from 1988. Olympus is a better drawdown, not a better return: against the final portfolio it has a maximum drawdown 9.0 points shallower on MAIN (and a shallower one in 91% of the 10-year windows of the draft's 1988 path), at a gap of +1.34 points a year (P 0.80) that is +5.5 in 2000-2009 and -1.0 since 2010. Against the 100% rotation it is -0.13 points a year with a drawdown 27 points shallower, which is the trade the author sells.

What I would do before changing the answer: (1) test the Olympus in a final portfolio that is built for it, with the 30% tactical book replacing a part of RSST or GDE instead of the slice, since the question here was the slice; (2) look at H3_ROTV and H4_ROTVR on data that neither the 35% limit nor the SMA200 band was chosen on, since their gain exists only from 1999.

## Caveats

- **Due diligence (Rule 6).** Funds the study keeps in the portfolio: the base slice's UPRO ("on") and IEF ("off") and the final portfolio's RSST, JPFP and GDE (decision (b) keeps the whole portfolio). UPRO and IEF, read in `trend-sleeve/001` on 2026-12-09 (within a month): UPRO expense ratio 0.88% net with a waiver through 2027-09-30 and US$4.63B (the ProShares page, no as-of date; another listing gave US$5.45B on 2026-09-18), IEF 0.15% and US$44.97B on 2026-12-08; a search on 2026-12-10 found UPRO at 0.88% to 0.91% with a fact sheet that mentions a waiver through 2026-09-30, and IEF at US$44.1B on 2026-11-11 (iShares). The waiver date for UPRO is not reconciled (the wording found belongs to sister funds of ProShares) and the prospectus was not read; every ruler holds the same UPRO, so it moves no difference. RSST, JPFP and GDE: the due diligence of `portfolio/000` and `portfolio/001` of 2026-12-09 (RSST 0.99% and about US$529M as of 2026-09-09, older than a month there, JPFP 0.59% and US$142M, GDE 0.20% and US$384M), not re-read here. Funds the candidates hold, read on 2026-12-10: TQQQ net expense ratio 0.78% (gross 0.94%), US$29.4B on 2026-11-17, ProShares, waiver stated through 2026-09-30 and not confirmed beyond it; KMLM (KraneShares Mount Lucas Managed Futures Index Strategy ETF) 0.90%, US$328.5M on 2026-07-16 and US$412.6M in a Yahoo snapshot of 2026-09-16, the smallest fund of the book and the one with the closure risk; AVUV 0.25%, about US$29.8B on 2026-07-17; AVDV 0.36%, about US$19 to 20.5B (undated aggregators). The gold leg is the study's GLD chain: GLD itself was not read (the cheaper GLDM is 0.10% with US$31.2B on 2026-07-31, SSGA). UGL, SQQQ, DFSVX and DISVX are history-only lines (UGL for GPA post 1, SQQQ for RSI5, the mutual funds as chain sources before AVUV and AVDV; H2_P45V is the same as H3_ROTV on the P ruler and is not reported twice): no due diligence was done on them.
- **Simulated before launch.** Most legs are simulations before their funds exist, including most of the final portfolio that decision (b) keeps: RSST (launched 2023-09-05) and GDE (2022-03-17) are simulated before, JPFP (2026-05-27) is modelled as RSST throughout, and GLD starts in 2004; the candidates' legs are TQQQ 2010, SQQQ 2010, KMLM 2020-12-02, UPRO 2009); AVUV and AVDV (2019) are chained to the real DFSVX and DISVX mutual funds (from 1993 and 1995) and to a simulation before; the gaps since 2010 (-1.0 for Olympus against the final portfolio) therefore rest largely on simulated legs, and the whole history before 2010 is a formula applied to the chains, not a tradable history.
- **The PBO of Olympus against ROT100 is weak.** It is read on a two-column matrix [ROT100, Olympus] and gives 0.00; with two columns it carries little information, and the decision does not use it (the candidate fails p_cagr first).
- **The draft's images do not exist** in the legacy, only `post/reddit.md`; the tables of the draft are compared as text.
- **The V2 switch has no cost in the replication.** The author's convention ignores the cost of moving the TQQQ slice to refuge; the rulers P, S and W do charge 5 bps a side.
- **H7 fails by the width of a hair.** p(max DD) is exactly 0.050 against a bar of less than 0.05 (50 of the 1,000 draws are as good as the real filter); the bar is kept as registered.
- **H8 is registered as "at most 0"** and is +0.065. It reads as no persistence of the grid across the 1999 split, not as evidence that the author's cell was chosen by fit.
- **Parity misses.** 29 of 348 draft cells are outside the tolerances, 27 of them involving the final portfolio (the cause is not isolated, see the parity section); the draft's P45X variant (RSSX) is not rebuilt.
- **Replication of GPA OG without V2** (the maximum drawdown) does not reproduce, and neither did the legacy's.
- **The 152 are not independent.** The author picked the rules after seeing the history, so every deflated number is a floor of the honest n; the family count is 138,395,362.
- **One history.** One path since 1999 (1988 for the long window); H3_ROTV and H4_ROTVR are ahead only from 1999.

## Reproduce

```sh
uv run python studies/trend-sleeve/013-gpa-olympus-vs-sma200/src/run.py    # about 2 minutes, writes results/ and assets/
uv run pytest studies/trend-sleeve/013-gpa-olympus-vs-sma200/tests
```

## References

- u/hillionman: [the GPA](https://www.reddit.com/r/LETFs/comments/1uvpq3z/final_sortino_ratio_of_122_strategy_portfolio/), [the RSI/volatility book](https://www.reddit.com/r/LETFs/comments/1xqq0ok/27_cagr_27_max_dd_tqqqsqqq_based_strategy_please/) and [GPA OG and Olympus](https://www.reddit.com/r/LETFs/comments/1xtmzc8/1775_cagr_since_1986_strategy_that_combines_both/) (Reddit, r/LETFs); the unpublished draft is the legacy's `studies/etf/hillionman-gpa-olympus/post/reddit.md`.
- Hansen, P. R. (2005). A test for superior predictive ability. *Journal of Business and Economic Statistics* 23(4). White, H. (2000). A reality check for data snooping. *Econometrica* 68(5).
- Bailey, D., Lopez de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5). Bailey, Borwein, Lopez de Prado, Zhu (2017). The probability of backtest overfitting. *Journal of Computational Finance* 20(4).
- Brazil, Law 14,754/2023, art. 9 (capital gains of offshore investments, 15%).
- Fund pages read on 2026-12-10: [ProShares UPRO fact sheet](https://www.proshares.com/globalassets/proshares/fact-sheet/prosharesfactsheetUPRO.pdf), [ProShares TQQQ](https://www.proshares.com/our-etfs/leveraged-and-inverse/TQQQ), [KMLM at Pensions & Investments](https://etf.pionline.com/fund/KMLM), [iShares IEF](https://www.ishares.com/us/IEF), [AVUV](https://etf.pionline.com/fund/AVUV), [AVDV](https://etf.pionline.com/fund/AVDV), [SSGA GLDM](https://www.ssga.com/us/en/etfs/spdr-gold-minishares-trust-gldm).
- Studies `trend-sleeve/001-sleeve-verification`, `trend-sleeve/004-sleeve-signal-upgrades`, `trend-sleeve/007-tqqq-dipbuy-shield`, `trend-sleeve/012-public-rules-vs-sleeve`, `portfolio/000-return-stacking-final-portfolio`.

<!-- validation: keep-draft. Opus validator, two rounds. Round 1 (keep-draft): reproduction byte for byte, pre-registration order and swap rule hold; ten fixes applied in 590631e (relative lens relabelled as the P ruler, H4_ROTVR described correctly, the parity-miss suspect dropped, DSR range corrected, "gap" defined, due-diligence pointers added, the false "real GLD/KMLM" row removed, the draft's lessons 3 and 4 and the unrebuilt sections added, KMLM launch date corrected, the ROT100 PBO rebuilt on a matrix that contains ROT100 with every summary number unchanged). Round 2 (keep-draft, no number changes needed): three text fixes applied (era columns relabelled as plain CAGR differences, "registered before the first run" reconciled with the exploratory replication and parity passes, the simulated-before-launch caveat extended to RSST, GDE, JPFP and GLD) plus eight optional wording fixes; the validator said no third round is needed once they are in. Kept as draft because both rounds returned keep-draft; not verified by the validator: the fund pages, the legacy numbers quoted in meta.yaml, and whether any bar changed after the exploratory runs that preceded the pre-registration commit. -->
