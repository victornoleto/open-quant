---
title: "Sixty-five public leveraged-rotation and tactical-allocation rules against the SMA200 slice: none replaces it, because the two that win (MED41 and MED44, +2.9 and +3.2 points a year at P 0.99) pay for it with a drawdown 10 and 5 points deeper, and the family's best clears the SPA test (p 0.004) but not the deflated Sharpe at the honest n"
slug: trend-sleeve/012-public-rules-vs-sleeve
date: 2026-12-10
status: draft
language: en
series: trend-sleeve
asset_class: [us-equity, letf, treasuries, multi-asset]
topics: [rotation, trend, tactical-asset-allocation, replication, moving-average, momentum, canary, deflated-sharpe, pbo, spa, tax, leveraged-etf]
related: [trend-sleeve/001-sleeve-verification, trend-sleeve/004-sleeve-signal-upgrades, trend-sleeve/007-tqqq-dipbuy-shield, trend-sleeve/011-qld-tqqq-rotation, portfolio/000-return-stacking-final-portfolio]
---

# Sixty-five public leveraged-rotation and tactical-allocation rules against the SMA200 slice: none replaces it, because the two that win (MED41 and MED44, +2.9 and +3.2 points a year at P 0.99) pay for it with a drawdown 10 and 5 points deeper, and the family's best clears the SPA test (p 0.004) but not the deflated Sharpe at the honest n

**TL;DR**

- **No rule replaces the base slice** (SPY against its SMA200 with a 2% band, UPRO on, IEF off, 20% of the final portfolio of `portfolio/000`): 0 of 65 pass the swap rule frozen in `trend-sleeve/004` (H2 holds). Two reach P(CAGR above the base) of 0.95: MED44 (+3.23 points a year, P 0.998) and MED41 (+2.87, P 0.991); both fail the drawdown clause, 5.3 and 10.1 points deeper than the base's maximum drawdown against a limit of 2. Of the 65, 23 are ahead of the base in their own window, 28 are more than 2 points deeper, and 16 have P at or under 0.10.
- **MED44 is the one rule that survives most of the checks.** It is networthcast #44: TQQQ in the "normal" state of a band around its own 250-day median (cash when the close is more than 1.55 times the median, or in a crash state under 0.72 times it), vetoed by the NFCI above 0.4. It passes the four required gates (PBO 0.17, walk-forward 6 of 8, bootstrap, cost stress), keeps +3.3 to +3.5 points of headline CAGR at 2x and 3x the cost (+3.7 at 1x) and a gap of +3.1 at D+2, is ahead from all three later entry dates (P 1.00) and is the best of the family on the Hansen SPA test: p 0.004 over the 65 (H4 falls). The NFCI veto only acts before 2010 (MED44 and MED41 give the same result from 2010 on), so the vintage question below touches the 2000-2009 stretch only. But the gain is all in 2010-2026 (+5.8 points a year; +0.4 in 2000-2009), the stretch the author's own backtest covers, its deflated-Sharpe p-value is 0.9993 at the family's honest n (138,395,210) and 0.43 even at the 65 configurations of this study (not significant either way), and the registered control without the timing splits the gain: in the portfolio in 2010-2026 TQQQ held alone makes 20.4% a year against the base's 16.8%, 3.65 of MED44's 5.82 points, so the timing adds 2.17 (MED44 is 2.58 points ahead of TQQQ held on COMMON at P 0.99 by the paired bootstrap, before any correction for selection, with a drawdown 17 points shallower; the controls section has the numbers).
- **The registered controls do not beat the base.** In the portfolio on MAIN, LRS, QQQ, TQQQ, UPRO and SPY held make 0.2 to 1.7 points a year less than the base (P of beating it at most 0.40). On COMMON TQQQ held (+1.97 points, P 0.86, maximum drawdown -62.0%) and LRS (+0.91, P 0.81) are ahead of the base but below P 0.95. From 2007-02-28 the after-tax portfolio with the base slice ends 2.21 times SPY and 0.95 times QQQ held (before tax).
- **The replication is at the bar, not above it** (H1 holds at exactly 9 of 12 cells within 1.5 points of CAGR and 3 of drawdown; one of the 12, Carlson's, is the legacy's own backtest of the post's text, not a number the author published, and without it the count is 8 of 11, below the bar). The author's numbers come back for UPRO held (31.02% against 30.78%), LRS (32.92% against 32.8%), the GATE on the real funds (42.79% against 43.2%) and MED41 as published (83.84% a year against 83.8%, with SQQQ in the "over" state; its drawdown is 2.9 points deeper, the bar is 3). Three cells do not: the four-signal rule's best phase (29.46% against 32.96%, 9.4 points deeper), the GATE since 1987 (35.15% against 36.59%) and the GATE with TLT (36.61% against 40.95%).
- **The median rule is indistinguishable from the base, but registered H3 falls.** The bar was a median gap of zero or less; the median on the window the 65 share (2007-02-28 to 2026-11-27) is +0.008 points a year, 34 of 65 positive: zero for any practical purpose, and above the bar. Beyond that, the four-signal rules, the chimeric allocation, Carlson's BTAL switch, the TradingView scripts and global equity momentum add nothing the base lacks: the best of each family other than the GitHub one is +0.65 points or less at P 0.78 or less.
- **The four checks of the legacy hold in sign.** GEM with 2x funds gains 27.3 points a year on the slice alone in 1971-1987 (the legacy's 11.6 is not reconciled with it: with UPRO in place of the 2x ex-US fund the same rule is 3.6 points below the base, so the whole gain is the ex-US leg, which the legacy built from a series this store does not have) and loses 1.7 in the portfolio from 2015 (H5); the top detector's drawdown gain is 21.4 points from 1968 and 1.7 from 1988 (H6); the chimeric rule without the canary has a maximum drawdown 17.1 points deeper (-54.7% against -37.6%, H7); and reviewing the four-signal rule every day instead of every five sessions earns 0.71 points (H8; the legacy's 1.02 is a different comparison, the weekly trend vote alone against the daily base, which is -1.19 points here).

## Why

The slice of `trend-sleeve/000` to `/007` was chosen on one history and then defended against variations of itself: its band, its exit asset, its vehicle, its indicator, the Nasdaq version, the dip-buy shield, the 13 QLD and TQQQ rotation rules of post #49. The legacy repository also holds seven studies that took the other public rules seriously: Carlson's BTAL and QLD switch, the four-signal rule of a Reddit author, the chimeric asset allocation, ten GitHub repositories of TQQQ timing, eight TradingView scripts, and the TAA candidates of a study that asked whether the slice should be a tactical allocation instead. Each of those studies compared its rules with the slice in its own universe, with a 45/35/20 portfolio and a legacy engine, and none was ever run on the repository's ruler. This study does that: every rule is rebuilt on the market store, first in its author's own convention to check the port (the replication), then put in the slice's place in the final portfolio of `portfolio/000` under the swap rule that `trend-sleeve/004` froze before it saw the data.

There is no post. The question is the registered one: does any public rule replace the slice? The expected answer, written before the first run, was no, and the registration listed what would make it wrong (H2 to H4).

## Data & method

- **Data.** `oq_data.store` through `load_prices` (total return, simulated before inception): `SPYSIM`, `QQQSIM`, `TQQQSIM`, `QLDSIM`, `UPROSIM`, `BTALSIM`, `TLTSIM`, `VXUSSIM`, `IEFSIM`, `ZROZSIM`, `CASHX`, `EFFRX` and `VBMFX`; the chimeric allocation's legs as spliced tickers (`FUND?FROM=launch&PRIOR=(proxy)`, the proxy a levered underlying with the store's financing); bars for `^GSPC` (from 1960) and `^NDX` with the volume of QQQ; FRED series `VIXCLS`, `VIX3M`, `BAA10Y`, `NFCI`, `DGS30` and `DGS20`. NFCI, BAA10Y and the HY OAS (`BAMLH0A0HYM2`) were synced for this study.
- **The 65 configurations** (`meta.yaml`, registered before any run; the family `leveraged-sleeve-signal`): Carlson 3 (hurdles T-bills, the effective fed funds rate and zero); four-signal 13 (five review phases, the five phases staggered in tranches, daily review, four vote variants and two defences); chimeric allocation 9; GitHub 11 (GATE, GATE_TLT, GATE_VT, BOT, BOT_CB, MED41, MED44, LRS with the NFCI veto, the base with the veto, DIP and BOLL); TradingView 24 (12 scripts or overlays on each of the S&P 500 and the Nasdaq-100); TAA 5 (GEM with 2x funds, the DAA canary, three Carver trend rules). Each rule is a port of the legacy code named in its docstring, with its author's parameters; nothing is tuned.
- **Three rulers.** *Replication*: the legacy's simple engine (the target decided at the close of t is held from t + 1 + the author's delay, rebalanced to the target every session, the author's cost, no tax), in the author's window. *S*: the rule alone at 100%, decided at the close of t and traded at the close of t + 1 (D+1), 5 bps a side, the 15% tax with the final liquidation (secondary, decides nothing). *P*: the rule in the 20% slice of the final portfolio of `portfolio/000` (30 RSST, 15 JPFP, 35 GDE, 20 slice), same execution, tax and liquidation; this is the decision.
- **Controls (not counted).** LRS (QQQ above its SMA200 into TQQQ, cash off) and QQQ, TQQQ, UPRO and SPY held take the slice's place on S and P, in MAIN and COMMON, with the same execution, tax and liquidation; MED44 and MED41 are set against each of them with the same paired bootstrap. A diagnostic outside the 65 runs GEM with UPRO in place of its 2x ex-US fund.
- **Windows.** MAIN starts 1999-12-31. Each rule runs from the later of MAIN and its first deciding session (Carlson 2002-12-31, the DAA canary 2004-05-28, the nine chimeric rules 2007-02-28, the other 52 from MAIN); the base is cut to the same window. COMMON starts 2007-02-28, the first session on which all 65 have decided, and is used for the single table, the PBO and the SPA. The slice alone also runs on a long window per family: 1968-04-02 (S&P scripts and the Carver rules), 1986-01-02 (Nasdaq scripts), 1990-01-02 (GitHub rules) and 1971-01-29 (GEM).
- **The swap rule** (frozen in `trend-sleeve/004`): a rule replaces the base only if (i) P(CAGR above the base's) is at least 0.95 by the paired stationary bootstrap of the monthly log-return difference (5,000 paths, mean block 12 months), (ii) the gates `pbo`, `walk_forward`, `bootstrap` and `cost_stress` pass on the daily difference curve before tax, and (iii) its maximum drawdown is not more than 2 points deeper. The DSR is reported, not required. Clauses (i) and (iii) are cheap and decide first; the seven gates are computed for every rule that passes both and for the best gap in the rule's window and in COMMON (here MED44 for both).
- **Integrity before the run.** The base in P on MAIN equals `portfolio.FINAL.headline_net` of `portfolio/000` (CAGR 13.56%, maximum drawdown -40.47%, difference under 2e-16) and the base alone on S equals `slice.SLICE_IEF.net.cagr` of `trend-sleeve/001` (15.00%, difference 0). Every target row of every rule sums to 1; cutting the inputs at 20 random dates and rebuilding 8 representative rules does not move the 130 rows before the cut (0 changes in 160 checks).
- **Tests and tools.** `tests/test_rules.py` (rules on synthetic data: votes, hysteresis, latches, state machines, no look-ahead, hand-computed indicators) and `tests/test_results.py`. ALMA, Wilder's ATR, the 13612 momentum, the efficiency ratio and the Williams VIX Fix were added to `signals.trend` for this study (commit de1356e, 100% coverage).

## Registered hypotheses

| hypothesis | bar | result | verdict |
|---|---|---|---|
| H1 replication | >= 75% of the cells within 1.5 pts CAGR and 3 pts DD | 9 of 12 (75%); failed: fs4_phase_best, gate_long, gate_tlt | holds |
| H2 no swap | none of 65 swaps the base | 0 swap; 2 reach P >= 0.95; best gap +3.23 pts (MED44) | holds |
| H3 no edge | median gap on COMMON <= 0 | median +0.01 pts; 34 of 65 positive | falls |
| H4 no discovery | SPA p >= 0.05 | SPA p 0.004; best MED44 | falls |
| H5 GEM on the slice, not in the portfolio | >= +5 pts 1971-87 on S; <= 0 in P from 2015 | S +27.3 pts; P -1.72 pts | holds |
| H6 top detector is one event | >= 2 pts DD gain from 1968; < 2 from 1988 | +21.4 from 1968; +1.7 from 1988 | holds |
| H7 the canary matters | no canary >= 10 pts deeper | -54.7% against -37.6% (-17.1 pts) | holds |
| H8 the weekly review costs | daily >= +0.5 pts over staggered | 16.40% against 15.70% (+0.71 pts) | holds |

## Replication: the author's own convention

Twelve cells carry a number the legacy recorded (eleven are the authors' own published figures; `carlson_gross` is the legacy's backtest of the post's text, because the post's tables are images the legacy could not read: `carlson_orthogonal_alpha/SPEC.md:82-84`). GEM, the DAA canary and the TradingView scripts publish none the legacy recorded, so their ports are checked by hand-computed tests and by causality, not against a figure. Each rule is rebuilt in the author's window, delay and cost; the legs are the store's simulations before a fund exists and the real fund after it.

| cell | rule | window | delay | cost (bps) | published CAGR | rebuilt CAGR | diff (pts) | published max DD | rebuilt max DD | diff DD (pts) | reproduces |
|---|---|---|---:|---:|---|---|---|---|---|---|---|
| carlson_gross | CARLSON | 2003-01-02 to 2026-06-29 | 1 | 5 | 16.32% | 15.58% | -0.74 | -25.2% | -27.1% | -1.9 | yes |
| fs4_phase_median | FS4_P0..P4 | 2010-02-11 to 2026-05-18 | 1 | 5 | 29.39% | 28.66% | -0.73 | — | — | — | yes |
| fs4_phase_best | FS4_P0..P4 | 2010-02-11 to 2026-05-18 | 1 | 5 | 32.96% | 29.46% | -3.50 | -45.8% | -55.2% | -9.4 | no |
| upro_buy_hold | UPRO held | 2010-02-11 to 2026-05-18 | 0 | 0 | 30.78% | 31.02% | +0.24 | -76.8% | -76.8% | +0.0 | yes |
| caa_author_std | CAA_AUTHOR_STD | 2007-02-28 to 2026-06-30 | 0 | 0 | 25.95% | 27.20% | +1.25 | -32.8% | -33.8% | -1.0 | yes |
| gate_long | GATE | 1987-01-02 to 2026-08-31 | 0 | 5 | 36.59% | 35.15% | -1.44 | -46.8% | -51.8% | -5.1 | no |
| gate_real | GATE | 2010-02-11 to 2026-08-31 | 0 | 5 | 43.20% | 42.79% | -0.41 | -38.5% | -38.5% | -0.0 | yes |
| gate_tlt | GATE_TLT | 1987-01-02 to 2026-08-31 | 1 | 5 | 40.95% | 36.61% | -4.34 | -48.2% | -50.3% | -2.1 | no |
| gate_vt | GATE_VT | 1987-01-02 to 2026-08-31 | 1 | 5 | 17.84% | 17.05% | -0.79 | -28.7% | -30.8% | -2.0 | yes |
| lrs_networthcast | LRS (QQQ above SMA200 into TQQQ / cash) | 2010-02-11 to 2026-07-10 | 0 | 0 | 32.80% | 32.92% | +0.12 | -55.9% | -55.9% | -0.0 | yes |
| dip_davidwang | DIP 1.04 / 0.97 | 2000-01-03 to 2025-12-31 | 0 | 10 | 18.39% | 18.11% | -0.28 | -64.2% | -65.3% | -1.1 | yes |
| med41_original | MED41 as published (over parks in SQQQ) | 2010-02-11 to 2025-12-31 | 0 | 2 | 83.80% | 83.84% | +0.04 | -60.0% | -62.9% | -2.9 | yes |

![Replication: the author's CAGR against the rebuilt rule](assets/fig04-replication.png)

*Figure: the author's CAGR and the rebuilt one for each of the 12 cells, in the author's own window, delay and cost, no tax; the values are printed on the bars.*


Nine of 12 reproduce, which is exactly the bar of 75% (H1 holds without margin, and only as registered: without the Carlson cell it is 8 of 11). The cells that reproduce closely are the ones with the least machinery between the port and the number: UPRO held, LRS, the GATE on the real funds, DIP, MED41 as published (the "over" state parks in SQQQ, `QQQSIM?L=-3&E=0.95`, 2010-2025, 2 bps, cash at 4%: 83.84% against 83.8%, with a drawdown 2.9 points deeper) and Carlson's switch (15.58% against 16.32%, inside the bar). Three fail:

- **The four-signal rule's best phase** is 3.5 points below the author's (29.46% against 32.96%, drawdown 9.4 points deeper); the median of the five phases is inside the bar (28.66% against 29.39%). The five rebuilt phases are 29.46, 28.32, 28.96, 27.50 and 28.66 against the author's 32.96, 30.72, 23.87, 26.74 and 29.39. The credit vote is the likely cause: a third party's replication of the same post, with Baa minus the 10-year Treasury in place of the HY OAS, got 29.0% and -55% for phase 0 (`four-signal-letf/SPEC.md:12` of the legacy), and this rebuild, with the same proxy, gets 29.46%. The proxy agrees with the real HY OAS on 90.7% of the 508 sessions where both exist (below). I did not test the rebuild with the real series, which the store does not have before 2023-12-11.
- **The GATE since 1987** is 1.44 points low and 5.1 deeper (35.15% against 36.59%); on the real funds from 2010 it matches (42.79% against 43.2%). The author declared a one-day lag; the legacy found that only the same close reproduces the published numbers (`github-tqqq-repos/RELATORIO.md:63-64`: 35.1% and -51.8% at delay 0 against 33.8% at delay 1, the legacy's own table), so the cell runs at the same close, as registered. The remaining 1.4 points most likely come from the 1987-2010 window, where TQQQ is a simulation; I did not test that.
- **GATE_TLT** is 4.3 points low (36.61% against 40.95%): the author rebuilds a 20-year Treasury series from the 10-year yield, and the store's `TLTSIM` is a different construction (`RELATORIO.md:66` of the legacy). This cell runs at delay 1 while the GATE cell runs at delay 0, following the legacy's reading of each; I did not test either choice or the series as the cause, and the failure was not registered as expected.

| item | value |
|---|---:|
| sessions where both votes exist | 508 |
| first to last | 2024-11-25 to 2026-12-09 |
| day-by-day agreement of vote C | 90.7% |
| HY OAS first observation in the store | 2023-12-11 |
| BAA10Y first observation | 1986-01-02 |
| first credit vote (proxy) | 1987-01-05 |

## What each family does in the final portfolio

The decision, in its own window, after tax with the final liquidation. The gap is the average yearly gain of the rule over the base (the monthly log-return difference) and P is the paired bootstrap probability that the rule ends ahead. The full table, with every rule in the same window (COMMON), is in `results/tables.md`.

| family | rules | best in own window | best gap (pts) | its P(beats) | median gap own window (pts) | median gap COMMON (pts) | rules ahead on COMMON |
|---|---:|---|---|---|---|---|---|
| carlson | 3 | CARLSON_EFFRX | -1.13 | 0.11 | -1.16 | -0.79 | 0 of 3 |
| four_signal | 13 | FS4_DAILY | +0.25 | 0.73 | +0.03 | +0.29 | 12 of 13 |
| caa | 9 | CAA_TOP3 | +0.09 | 0.52 | -0.16 | -0.16 | 2 of 9 |
| github | 11 | MED44 | +3.23 | 1.00 | +0.05 | +1.00 | 8 of 11 |
| tradingview | 24 | NDX_TOPG | +0.65 | 0.63 | -0.98 | -0.04 | 12 of 24 |
| taa | 5 | DAA_CANARY | +0.03 | 0.51 | -1.03 | -1.05 | 0 of 5 |

| rule | family | window | CAGR after tax | base CAGR | gap (pts) | P(beats) | max DD | DD vs base (pts) | swap |
|---|---|---|---|---|---|---|---|---|---|
| CARLSON | carlson | 2002-12-31 to 2026-11-27 | 14.7% | 16.0% | -1.16 | 0.11 | -39% | +1.4 | no |
| CARLSON_EFFRX | carlson | 2002-12-31 to 2026-11-27 | 14.7% | 16.0% | -1.13 | 0.11 | -39% | +1.4 | no |
| CARLSON_ZERO | carlson | 2002-12-31 to 2026-11-27 | 14.3% | 16.0% | -1.47 | 0.06 | -38% | +2.2 | no |
| FS4_P0 | four_signal | 1999-12-31 to 2026-11-27 | 13.4% | 13.2% | +0.18 | 0.65 | -39% | +1.2 | no |
| FS4_P1 | four_signal | 1999-12-31 to 2026-11-27 | 13.3% | 13.2% | +0.13 | 0.62 | -40% | +0.3 | no |
| FS4_P2 | four_signal | 1999-12-31 to 2026-11-27 | 13.3% | 13.2% | +0.07 | 0.57 | -41% | -0.1 | no |
| FS4_P3 | four_signal | 1999-12-31 to 2026-11-27 | 13.2% | 13.2% | +0.04 | 0.52 | -40% | +0.8 | no |
| FS4_P4 | four_signal | 1999-12-31 to 2026-11-27 | 13.2% | 13.2% | +0.02 | 0.52 | -40% | +0.9 | no |
| FS4_STAG | four_signal | 1999-12-31 to 2026-11-27 | 13.2% | 13.2% | +0.03 | 0.52 | -40% | +0.5 | no |
| FS4_DAILY | four_signal | 1999-12-31 to 2026-11-27 | 13.5% | 13.2% | +0.25 | 0.73 | -40% | +0.3 | no |
| TREND_W | four_signal | 1999-12-31 to 2026-11-27 | 13.0% | 13.2% | -0.18 | 0.23 | -41% | -0.3 | no |
| S12 | four_signal | 1999-12-31 to 2026-11-27 | 13.2% | 13.2% | -0.02 | 0.48 | -43% | -2.2 | no |
| NOVIX | four_signal | 1999-12-31 to 2026-11-27 | 13.1% | 13.2% | -0.05 | 0.44 | -40% | +0.5 | no |
| NOCREDIT | four_signal | 1999-12-31 to 2026-11-27 | 13.4% | 13.2% | +0.19 | 0.64 | -42% | -1.1 | no |
| DEF_CASH | four_signal | 1999-12-31 to 2026-11-27 | 13.0% | 13.2% | -0.16 | 0.32 | -41% | -0.7 | no |
| DEF_IEF | four_signal | 1999-12-31 to 2026-11-27 | 13.2% | 13.2% | +0.02 | 0.51 | -40% | +0.6 | no |
| CAA_STD | caa | 2007-02-28 to 2026-11-27 | 15.3% | 15.3% | +0.00 | 0.49 | -40% | -0.1 | no |
| CAA_FULL | caa | 2007-02-28 to 2026-11-27 | 15.1% | 15.3% | -0.21 | 0.42 | -41% | -1.4 | no |
| CAA_NOCANARY | caa | 2007-02-28 to 2026-11-27 | 15.2% | 15.3% | -0.14 | 0.43 | -40% | -0.1 | no |
| CAA_NOCORR | caa | 2007-02-28 to 2026-11-27 | 15.2% | 15.3% | -0.11 | 0.45 | -40% | -0.2 | no |
| CAA_TOP3 | caa | 2007-02-28 to 2026-11-27 | 15.4% | 15.3% | +0.09 | 0.52 | -41% | -1.0 | no |
| CAA_TOP5 | caa | 2007-02-28 to 2026-11-27 | 14.5% | 15.3% | -0.71 | 0.27 | -39% | +0.5 | no |
| CAA_TR_ONLY | caa | 2007-02-28 to 2026-11-27 | 14.4% | 15.3% | -0.79 | 0.23 | -40% | -0.5 | no |
| CAA_UNLEV | caa | 2007-02-28 to 2026-11-27 | 13.5% | 15.3% | -1.59 | 0.11 | -40% | +0.1 | no |
| CAA_AUTHOR_STD | caa | 2007-02-28 to 2026-11-27 | 15.1% | 15.3% | -0.16 | 0.43 | -39% | +0.6 | no |
| GATE | github | 1999-12-31 to 2026-11-27 | 14.4% | 13.2% | +1.07 | 0.84 | -43% | -2.6 | no |
| GATE_TLT | github | 1999-12-31 to 2026-11-27 | 14.9% | 13.2% | +1.55 | 0.93 | -42% | -1.5 | no |
| GATE_VT | github | 1999-12-31 to 2026-11-27 | 11.8% | 13.2% | -1.20 | 0.08 | -40% | +0.6 | no |
| BOT | github | 1999-12-31 to 2026-11-27 | 13.3% | 13.2% | +0.05 | 0.51 | -44% | -3.1 | no |
| BOT_CB | github | 1999-12-31 to 2026-11-27 | 10.2% | 13.2% | -2.68 | 0.01 | -38% | +2.4 | no |
| MED41 | github | 1999-12-31 to 2026-11-27 | 16.4% | 13.2% | +2.87 | 0.99 | -51% | -10.1 | no |
| MED44 | github | 1999-12-31 to 2026-11-27 | 16.9% | 13.2% | +3.23 | 1.00 | -46% | -5.3 | no |
| LRS_NFCI | github | 1999-12-31 to 2026-11-27 | 13.2% | 13.2% | -0.02 | 0.48 | -46% | -5.2 | no |
| OURS_NFCI | github | 1999-12-31 to 2026-11-27 | 13.3% | 13.2% | +0.11 | 0.81 | -39% | +1.5 | no |
| DIP | github | 1999-12-31 to 2026-11-27 | 12.5% | 13.2% | -0.62 | 0.28 | -45% | -4.8 | no |
| BOLL | github | 1999-12-31 to 2026-11-27 | 10.6% | 13.2% | -2.33 | 0.06 | -54% | -13.5 | no |
| SPX_TTR | tradingview | 1999-12-31 to 2026-11-27 | 11.5% | 13.2% | -1.48 | 0.05 | -43% | -3.0 | no |
| SPX_MLNN | tradingview | 1999-12-31 to 2026-11-27 | 11.7% | 13.2% | -1.29 | 0.07 | -49% | -8.8 | no |
| SPX_FDCT | tradingview | 1999-12-31 to 2026-11-27 | 11.1% | 13.2% | -1.85 | 0.03 | -46% | -5.5 | no |
| SPX_SO | tradingview | 1999-12-31 to 2026-11-27 | 9.6% | 13.2% | -3.20 | 0.00 | -51% | -10.9 | no |
| SPX_WVF | tradingview | 1999-12-31 to 2026-11-27 | 12.1% | 13.2% | -1.00 | 0.28 | -59% | -18.4 | no |
| SPX_WVF_EXIT | tradingview | 1999-12-31 to 2026-11-27 | 12.2% | 13.2% | -0.91 | 0.21 | -40% | +0.2 | no |
| SPX_WVF_ENTRY | tradingview | 1999-12-31 to 2026-11-27 | 12.1% | 13.2% | -0.97 | 0.28 | -63% | -22.3 | no |
| SPX_TOPG | tradingview | 1999-12-31 to 2026-11-27 | 13.5% | 13.2% | +0.26 | 0.57 | -63% | -22.9 | no |
| SPX_TOPG_EXIT | tradingview | 1999-12-31 to 2026-11-27 | 13.7% | 13.2% | +0.48 | 0.78 | -40% | -0.0 | no |
| SPX_TOPG_ENTRY | tradingview | 1999-12-31 to 2026-11-27 | 13.0% | 13.2% | -0.21 | 0.46 | -63% | -22.9 | no |
| SPX_VCP | tradingview | 1999-12-31 to 2026-11-27 | 12.8% | 13.2% | -0.32 | 0.26 | -40% | +0.2 | no |
| SPX_DDC | tradingview | 1999-12-31 to 2026-11-27 | 11.0% | 13.2% | -1.95 | 0.02 | -38% | +2.9 | no |
| NDX_TTR | tradingview | 1999-12-31 to 2026-11-27 | 12.2% | 13.2% | -0.84 | 0.25 | -47% | -6.3 | no |
| NDX_MLNN | tradingview | 1999-12-31 to 2026-11-27 | 12.9% | 13.2% | -0.27 | 0.43 | -54% | -13.8 | no |
| NDX_FDCT | tradingview | 1999-12-31 to 2026-11-27 | 11.1% | 13.2% | -1.86 | 0.08 | -49% | -8.1 | no |
| NDX_SO | tradingview | 1999-12-31 to 2026-11-27 | 7.8% | 13.2% | -4.75 | 0.01 | -69% | -28.1 | no |
| NDX_WVF | tradingview | 1999-12-31 to 2026-11-27 | 9.7% | 13.2% | -3.06 | 0.08 | -74% | -33.3 | no |
| NDX_WVF_EXIT | tradingview | 1999-12-31 to 2026-11-27 | 11.4% | 13.2% | -1.61 | 0.11 | -40% | +0.5 | no |
| NDX_WVF_ENTRY | tradingview | 1999-12-31 to 2026-11-27 | 10.9% | 13.2% | -2.03 | 0.22 | -76% | -35.2 | no |
| NDX_TOPG | tradingview | 1999-12-31 to 2026-11-27 | 13.9% | 13.2% | +0.65 | 0.63 | -54% | -13.4 | no |
| NDX_TOPG_EXIT | tradingview | 1999-12-31 to 2026-11-27 | 13.7% | 13.2% | +0.48 | 0.65 | -42% | -1.1 | no |
| NDX_TOPG_ENTRY | tradingview | 1999-12-31 to 2026-11-27 | 13.6% | 13.2% | +0.38 | 0.59 | -60% | -20.0 | no |
| NDX_VCP | tradingview | 1999-12-31 to 2026-11-27 | 12.7% | 13.2% | -0.40 | 0.35 | -46% | -5.6 | no |
| NDX_DDC | tradingview | 1999-12-31 to 2026-11-27 | 11.6% | 13.2% | -1.38 | 0.10 | -46% | -5.9 | no |
| GEM_LETF | taa | 1999-12-31 to 2026-11-27 | 12.0% | 13.2% | -1.04 | 0.10 | -44% | -3.7 | no |
| DAA_CANARY | taa | 2004-05-28 to 2026-11-27 | 15.2% | 15.2% | +0.03 | 0.51 | -47% | -6.3 | no |
| EWMAC3 | taa | 1999-12-31 to 2026-11-27 | 11.9% | 13.2% | -1.11 | 0.01 | -41% | -0.3 | no |
| CARVER_VT | taa | 1999-12-31 to 2026-11-27 | 12.0% | 13.2% | -1.03 | 0.02 | -39% | +1.5 | no |
| CARVER_VA | taa | 1999-12-31 to 2026-11-27 | 12.2% | 13.2% | -0.89 | 0.03 | -39% | +1.3 | no |

Seven rules are worth a sentence each.

- **MED44 and MED41** (networthcast #44 and #41, TQQQ in a band around its own 250-day median) are the only rules with a large gain: 16.85% and 16.45% a year after tax against 13.19% for the base in the same window (1999-12-31 to 2026-11-27; US$ 10,000 grows to 660,539 against 280,513 for MED44). The veto of the NFCI (the only difference between MED44 and MED41) cuts the maximum drawdown in the portfolio from -50.6% to -45.8%, still 5.3 points deeper than the base's -40.5%. On the slice alone MED44 makes 30.3% a year against 14.9% (maximum drawdown -63.1% against -58.5%). Before tax its gap is +3.68 points (P 1.00).
- **GATE and GATE_TLT** are the next best (+1.07 and +1.55 points, P 0.84 and 0.93); GATE_TLT would satisfy the drawdown clause (1.5 points deeper) but is short of P 0.95 by 0.025. Both gain mostly after 2010 (GATE_TLT +2.6 in 2010-2026 and +0.4 before; GATE +2.3 and -0.5).
- **The four-signal family** is the base with noise: every variant is within 0.25 points of it (best FS4_DAILY +0.25, P 0.73; worst TREND_W -0.18), 12 of 13 are slightly ahead on COMMON, and none comes near P 0.95.
- **The chimeric allocation** equals the base on the window it shares (CAA_STD +0.00 points); its universe and ranking add nothing here, and the unlevered version (CAA_UNLEV) loses 1.59 points.
- **Carlson's BTAL and QLD switch** loses 1.1 to 1.5 points a year in all three hurdles (P 0.06 to 0.11), with a maximum drawdown 1.4 to 2.2 points shallower than the base's.
- **TradingView:** in its own window the best script is NDX_TOPG (+0.65 points, P 0.63); on COMMON 12 of 24 are ahead and the two best are the Nasdaq TOPG variants (+1.6 and +2.1 points) with 13.5 points more drawdown. The WVF and TOPG overlays that take entries have drawdowns of -54% to -76% in the portfolio; the exit-only versions (`_EXIT`) and the SPX VCP and DDC vetoes keep the drawdown within 1.1 points of the base's or shallower (SPX_DDC 2.9 shallower), and their gaps run from -1.95 to +0.48; the Nasdaq VCP and DDC vetoes do not (5.6 and 5.9 points deeper).
- **TAA:** GEM with 2x funds (-1.04 points, P 0.10), the DAA canary (+0.03, P 0.51, from 2004) and the three Carver rules (-1.11 to -0.89) do not help.

![Every rule in the final portfolio against the base slice](assets/fig01-portfolio-gap-by-rule.png)

*Figure: the gap to the base of every rule in its own window, final portfolio, after tax (the monthly-log gap, in points a year); the family is in each label and the value printed on each bar.*

![Growth of US$ 10,000](assets/fig02-growth-best-per-family.png)

*Figure: the best rule of each family against the base on COMMON (from 2007-02-28), final portfolio, after tax, log scale; each curve has its own dash pattern.*

![Drawdowns of the same curves](assets/fig03-drawdowns.png)

*Figure: the drawdowns of the same curves.*

![Relative to SPY held](assets/fig06-relative-to-spy.png)

*Figure: the same curves as a ratio to SPY held (above 1 is ahead of SPY), log scale.*

## The slice alone (ruler S)

The same rules at 100%, from MAIN: 18 of 65 are ahead of the base after tax. The slice alone is more generous to the winners (MED44 30.3% against 14.9%) and to the four-signal family (FS4_DAILY 16.4%), and more severe to the Nasdaq scripts. On the long windows, which 40 rules have, 15 are ahead of the base; `results/tables.md` has the rule-window and long-window tables.

| rule | family | window | CAGR after tax | max DD | base CAGR | base max DD | gap (pts) | P(beats) | switches/yr |
|---|---|---|---|---|---|---|---|---|---|
| CARLSON | carlson | 1999-12-31 to 2026-11-27 | 11.8% | -29% | 14.9% | -58% | -2.71 | 0.28 | 2.1 |
| CARLSON_EFFRX | carlson | 1999-12-31 to 2026-11-27 | 12.0% | -29% | 14.9% | -58% | -2.53 | 0.29 | 2.0 |
| CARLSON_ZERO | carlson | 1999-12-31 to 2026-11-27 | 10.3% | -25% | 14.9% | -58% | -3.96 | 0.20 | 2.3 |
| FS4_P0 | four_signal | 1999-12-31 to 2026-11-27 | 16.0% | -58% | 14.9% | -58% | +0.96 | 0.66 | 4.6 |
| FS4_P1 | four_signal | 1999-12-31 to 2026-11-27 | 15.7% | -60% | 14.9% | -58% | +0.73 | 0.63 | 4.3 |
| FS4_P2 | four_signal | 1999-12-31 to 2026-11-27 | 15.4% | -58% | 14.9% | -58% | +0.50 | 0.59 | 4.6 |
| FS4_P3 | four_signal | 1999-12-31 to 2026-11-27 | 15.3% | -55% | 14.9% | -58% | +0.38 | 0.55 | 4.3 |
| FS4_P4 | four_signal | 1999-12-31 to 2026-11-27 | 15.2% | -60% | 14.9% | -58% | +0.31 | 0.56 | 4.4 |
| FS4_STAG | four_signal | 1999-12-31 to 2026-11-27 | 15.7% | -58% | 14.9% | -58% | +0.73 | 0.64 | 22.1 |
| FS4_DAILY | four_signal | 1999-12-31 to 2026-11-27 | 16.4% | -57% | 14.9% | -58% | +1.34 | 0.74 | 8.2 |
| TREND_W | four_signal | 1999-12-31 to 2026-11-27 | 13.7% | -55% | 14.9% | -58% | -1.03 | 0.20 | 10.8 |
| S12 | four_signal | 1999-12-31 to 2026-11-27 | 14.8% | -70% | 14.9% | -58% | -0.06 | 0.49 | 11.7 |
| NOVIX | four_signal | 1999-12-31 to 2026-11-27 | 15.2% | -58% | 14.9% | -58% | +0.28 | 0.55 | 21.3 |
| NOCREDIT | four_signal | 1999-12-31 to 2026-11-27 | 16.2% | -62% | 14.9% | -58% | +1.14 | 0.66 | 14.9 |
| DEF_CASH | four_signal | 1999-12-31 to 2026-11-27 | 14.7% | -58% | 14.9% | -58% | -0.17 | 0.45 | 18.7 |
| DEF_IEF | four_signal | 1999-12-31 to 2026-11-27 | 15.6% | -62% | 14.9% | -58% | +0.67 | 0.63 | 18.7 |
| CAA_STD | caa | 1999-12-31 to 2026-11-27 | 14.5% | -38% | 14.9% | -58% | -0.29 | 0.48 | 6.6 |
| CAA_FULL | caa | 1999-12-31 to 2026-11-27 | 13.7% | -41% | 14.9% | -58% | -1.03 | 0.42 | 5.7 |
| CAA_NOCANARY | caa | 1999-12-31 to 2026-11-27 | 13.7% | -55% | 14.9% | -58% | -1.03 | 0.41 | 6.5 |
| CAA_NOCORR | caa | 1999-12-31 to 2026-11-27 | 14.0% | -43% | 14.9% | -58% | -0.74 | 0.44 | 6.8 |
| CAA_TOP3 | caa | 1999-12-31 to 2026-11-27 | 14.4% | -43% | 14.9% | -58% | -0.38 | 0.46 | 6.2 |
| CAA_TOP5 | caa | 1999-12-31 to 2026-11-27 | 11.8% | -35% | 14.9% | -58% | -2.65 | 0.29 | 6.8 |
| CAA_TR_ONLY | caa | 1999-12-31 to 2026-11-27 | 11.2% | -42% | 14.9% | -58% | -3.18 | 0.25 | 6.7 |
| CAA_UNLEV | caa | 1999-12-31 to 2026-11-27 | 8.5% | -22% | 14.9% | -58% | -5.54 | 0.15 | 6.7 |
| CAA_AUTHOR_STD | caa | 1999-12-31 to 2026-11-27 | 14.0% | -38% | 14.9% | -58% | -0.78 | 0.43 | 6.6 |
| GATE | github | 1999-12-31 to 2026-11-27 | 19.3% | -50% | 14.9% | -58% | +3.83 | 0.75 | 4.3 |
| GATE_TLT | github | 1999-12-31 to 2026-11-27 | 21.7% | -53% | 14.9% | -58% | +6.00 | 0.85 | 4.3 |
| GATE_VT | github | 1999-12-31 to 2026-11-27 | 10.3% | -32% | 14.9% | -58% | -3.96 | 0.18 | 149.5 |
| BOT | github | 1999-12-31 to 2026-11-27 | 13.3% | -68% | 14.9% | -58% | -1.35 | 0.37 | 8.7 |
| BOT_CB | github | 1999-12-31 to 2026-11-27 | 1.7% | -6% | 14.9% | -58% | -11.43 | 0.02 | 0.0 |
| MED41 | github | 1999-12-31 to 2026-11-27 | 27.9% | -76% | 14.9% | -58% | +11.31 | 0.96 | 8.7 |
| MED44 | github | 1999-12-31 to 2026-11-27 | 30.3% | -63% | 14.9% | -58% | +13.48 | 0.99 | 8.7 |
| LRS_NFCI | github | 1999-12-31 to 2026-11-27 | 10.9% | -87% | 14.9% | -58% | -3.45 | 0.25 | 7.1 |
| OURS_NFCI | github | 1999-12-31 to 2026-11-27 | 15.6% | -58% | 14.9% | -58% | +0.66 | 0.86 | 1.6 |
| DIP | github | 1999-12-31 to 2026-11-27 | 8.7% | -83% | 14.9% | -58% | -5.38 | 0.19 | 3.6 |
| BOLL | github | 1999-12-31 to 2026-11-27 | -0.6% | -98% | 14.9% | -58% | -13.50 | 0.03 | 4.5 |
| SPX_TTR | tradingview | 1999-12-31 to 2026-11-27 | 6.2% | -73% | 14.9% | -58% | -7.55 | 0.04 | 9.7 |
| SPX_MLNN | tradingview | 1999-12-31 to 2026-11-27 | 6.7% | -87% | 14.9% | -58% | -7.14 | 0.06 | 1.6 |
| SPX_FDCT | tradingview | 1999-12-31 to 2026-11-27 | 4.0% | -78% | 14.9% | -58% | -9.47 | 0.02 | 11.4 |
| SPX_SO | tradingview | 1999-12-31 to 2026-11-27 | -3.8% | -97% | 14.9% | -58% | -16.22 | 0.00 | 36.6 |
| SPX_WVF | tradingview | 1999-12-31 to 2026-11-27 | 7.6% | -97% | 14.9% | -58% | -6.33 | 0.24 | 3.9 |
| SPX_WVF_EXIT | tradingview | 1999-12-31 to 2026-11-27 | 10.0% | -43% | 14.9% | -58% | -4.22 | 0.22 | 1.6 |
| SPX_WVF_ENTRY | tradingview | 1999-12-31 to 2026-11-27 | 6.9% | -98% | 14.9% | -58% | -6.90 | 0.21 | 1.6 |
| SPX_TOPG | tradingview | 1999-12-31 to 2026-11-27 | 14.2% | -97% | 14.9% | -58% | -0.58 | 0.49 | 1.6 |
| SPX_TOPG_EXIT | tradingview | 1999-12-31 to 2026-11-27 | 17.7% | -58% | 14.9% | -58% | +2.51 | 0.79 | 1.6 |
| SPX_TOPG_ENTRY | tradingview | 1999-12-31 to 2026-11-27 | 11.5% | -97% | 14.9% | -58% | -2.96 | 0.37 | 1.6 |
| SPX_VCP | tradingview | 1999-12-31 to 2026-11-27 | 12.8% | -58% | 14.9% | -58% | -1.76 | 0.23 | 6.8 |
| SPX_DDC | tradingview | 1999-12-31 to 2026-11-27 | 4.5% | -64% | 14.9% | -58% | -9.04 | 0.02 | 10.8 |
| NDX_TTR | tradingview | 1999-12-31 to 2026-11-27 | 6.1% | -90% | 14.9% | -58% | -7.62 | 0.13 | 9.5 |
| NDX_MLNN | tradingview | 1999-12-31 to 2026-11-27 | 7.5% | -94% | 14.9% | -58% | -6.37 | 0.20 | 1.9 |
| NDX_FDCT | tradingview | 1999-12-31 to 2026-11-27 | 0.6% | -95% | 14.9% | -58% | -12.42 | 0.03 | 11.6 |
| NDX_SO | tradingview | 1999-12-31 to 2026-11-27 | -14.8% | -100% | 14.9% | -58% | -25.83 | 0.00 | 35.5 |
| NDX_WVF | tradingview | 1999-12-31 to 2026-11-27 | -9.4% | -100% | 14.9% | -58% | -21.14 | 0.04 | 5.4 |
| NDX_WVF_EXIT | tradingview | 1999-12-31 to 2026-11-27 | 5.3% | -64% | 14.9% | -58% | -8.35 | 0.09 | 2.3 |
| NDX_WVF_ENTRY | tradingview | 1999-12-31 to 2026-11-27 | -9.2% | -100% | 14.9% | -58% | -20.96 | 0.07 | 2.4 |
| NDX_TOPG | tradingview | 1999-12-31 to 2026-11-27 | 10.3% | -97% | 14.9% | -58% | -3.99 | 0.36 | 2.3 |
| NDX_TOPG_EXIT | tradingview | 1999-12-31 to 2026-11-27 | 15.5% | -60% | 14.9% | -58% | +0.60 | 0.52 | 2.3 |
| NDX_TOPG_ENTRY | tradingview | 1999-12-31 to 2026-11-27 | 6.6% | -99% | 14.9% | -58% | -7.20 | 0.27 | 2.4 |
| NDX_VCP | tradingview | 1999-12-31 to 2026-11-27 | 8.5% | -85% | 14.9% | -58% | -5.52 | 0.16 | 7.4 |
| NDX_DDC | tradingview | 1999-12-31 to 2026-11-27 | 5.4% | -86% | 14.9% | -58% | -8.22 | 0.07 | 10.9 |
| GEM_LETF | taa | 1999-12-31 to 2026-11-27 | 8.1% | -77% | 14.9% | -58% | -5.86 | 0.09 | 1.4 |
| DAA_CANARY | taa | 1999-12-31 to 2026-11-27 | 15.4% | -62% | 14.9% | -58% | +0.45 | 0.54 | 4.4 |
| EWMAC3 | taa | 1999-12-31 to 2026-11-27 | 10.4% | -43% | 14.9% | -58% | -3.85 | 0.05 | 44.9 |
| CARVER_VT | taa | 1999-12-31 to 2026-11-27 | 10.7% | -43% | 14.9% | -58% | -3.62 | 0.07 | 46.7 |
| CARVER_VA | taa | 1999-12-31 to 2026-11-27 | 11.4% | -41% | 14.9% | -58% | -2.99 | 0.10 | 39.2 |

## The four checks of the legacy

- **H5, GEM.** With a 2x ex-US fund and UPRO, GEM gains 27.3 points a year over the base on the slice alone from 1971-01-29 to 1987-12-31 (the legacy's number was 11.6), +7.1 over 1971-2026, and loses 1.7 points in the portfolio from 2015 (the legacy: -1.9). A diagnostic outside the 65 replaces the 2x ex-US fund with UPRO: the same rule then makes 5.1% a year against the base's 8.6% on the slice alone (-3.6 points), so the whole gain is the choice of the ex-US leg, held about a third of the sessions. The legacy built that leg from a developed-markets series (`VEASIM?L=2&E=0.95`) that this store does not have; here it is the 2x fund `EFO` from its launch (2009-06-04), 2x `EFA` from 2001-08-17 and a 2x `VXUSSIM` before that (the whole 1971-1987 window). The two are not the same experiment, and the diagnostic does not reconcile the 27.3 with the 11.6. The claim of the legacy, that the gain belongs to a regime of the slice alone, reproduces.
- **H6, the top detector.** The maximum drawdown of SPX_TOPG_EXIT on the slice alone is 21.4 points shallower than the base's from 1968-04-02 (-58.5% against -79.9%) and 1.7 from 1988-01-04 (-58.5% against -60.2%). The legacy attributes the gain to one event, the top of 1987-01-13, which took the slice out of UPRO before the October crash (the base at -78.0% from August 1987 to June 1988; `tradingview-letf/REPORT.md:87-88`). The bar is the drop below 2 points when the window starts in 1988, and the drawdown of the rule itself does not move (-58.5% in both windows), so the base's deepest episode is what the 1968 window includes and the 1988 window does not. I did not locate the date in this rebuild's own signals.
- **H7, the canary.** CAA_NOCANARY has a maximum drawdown of -54.7% on the slice alone against -37.6% for CAA_STD, 17.1 points deeper (the legacy: -54.3% against -38.5%). The canary is the whole drawdown protection of the chimeric rule.
- **H8, the review frequency.** FS4_DAILY makes 16.40% on the slice alone against 15.70% for the five phases staggered (+0.71 points). Each single phase makes 15.2% to 16.0%. The legacy's 1.02 (`four-signal-letf/REPORT.md:77`) compares the weekly trend vote alone with the daily base; the equivalent here, TREND_W against the base on the slice alone, is -1.19 points.

## The family as a whole

| item | value |
|---|---:|
| rules (N) | 65 |
| daily observations (T) | 4970 |
| SPA p | 0.004 |
| Reality Check p | 0.007 |
| best rule (largest mean) | MED44 |

The 65 daily differences to the base (final portfolio, COMMON, before tax) have a Hansen SPA p of 0.0036 and a Reality Check p of 0.0074, with MED44 the best. That is the registered test of whether the best of the family is explained by picking the best of 65, and it is not explained by that alone: H4 falls. It does not make the gain an edge out of sample (see the deflated Sharpe below). The median rule has a gap of +0.008 points on COMMON, so the family as a whole is flat (H3 falls only because the median is 0.00008 above the bar, which is nothing), and the best rule by the SPA statistic is MED44 (the SPA was not rerun without MED44 and MED41; the next by P on COMMON are NOCREDIT and GATE_TLT, both 0.93). Whether the two are an edge or an in-sample fit is the next section.

| rule | pbo | walk_forward | bootstrap | cost_stress | DSR p (family n) | PBO | walk-forward | swap | fails |
|---|---|---|---|---|---|---|---|---|---|
| MED44 | pass | pass | pass | pass | 0.999 | 0.17 | 6 of 8 | no | drawdown |

MED44's four required gates pass, but its forward-stress gate fails and its DSR p-value is 0.9993 at the family's honest n of 138,395,210 (0.43 at the 65 configurations of this study); neither is required by the swap rule, and neither is a good sign.

## The registered controls

`meta.yaml` registered five controls outside the trial count, each in the slice's place: LRS (QQQ above its SMA200 into TQQQ, cash off) and QQQ, TQQQ, UPRO and SPY held. They were first left out of the run and added after the validator's two rounds, in response to a review (see the Caveats); nothing else in `summary.json` changed. After tax with the final liquidation, D+1, 5 bps; the era columns are the CAGR of each curve in 2000-2009 and 2010-2026, cut at the window's start (on COMMON the 2000-2009 column covers only 2007-02-28 to 2009-12-31).

| ruler | window | curve | CAGR | max DD | gap to base (pts) | P(ahead of base) | era 2000-09 | era 2010-26 |
|---|---|---|---|---|---|---|---|---|
| S | MAIN 1999-12-31 | BASE | 14.86% | -58.5% | — | — | 8.2% | 19.1% |
| S | MAIN 1999-12-31 | MED44 | 30.34% | -63.1% | +13.48 | 0.989 | 5.9% | 47.5% |
| S | MAIN 1999-12-31 | MED41 | 27.86% | -76.3% | +11.31 | 0.963 | 0.5% | 47.5% |
| S | MAIN 1999-12-31 | CTRL_LRS | 9.97% | -87.0% | -4.26 | 0.202 | -5.2% | 20.1% |
| S | MAIN 1999-12-31 | CTRL_QQQ | 7.54% | -83.0% | -6.37 | 0.097 | -6.8% | 17.0% |
| S | MAIN 1999-12-31 | CTRL_TQQQ | -4.40% | -100.0% | -16.77 | 0.159 | -48.0% | 37.0% |
| S | MAIN 1999-12-31 | CTRL_UPRO | 5.05% | -98.5% | -8.54 | 0.159 | -23.6% | 26.9% |
| S | MAIN 1999-12-31 | CTRL_SPY | 7.57% | -55.1% | -6.34 | 0.071 | -0.8% | 12.9% |
| S | COMMON 2007-02-28 | BASE | 17.91% | -58.5% | — | — | 11.5% | 19.1% |
| S | COMMON 2007-02-28 | MED44 | 43.56% | -61.6% | +21.74 | 0.999 | 22.6% | 47.5% |
| S | COMMON 2007-02-28 | MED41 | 39.69% | -76.3% | +18.46 | 0.991 | 1.5% | 47.5% |
| S | COMMON 2007-02-28 | CTRL_LRS | 20.80% | -64.5% | +2.44 | 0.686 | 25.4% | 20.1% |
| S | COMMON 2007-02-28 | CTRL_QQQ | 14.74% | -53.4% | -2.69 | 0.300 | 2.5% | 17.0% |
| S | COMMON 2007-02-28 | CTRL_TQQQ | 24.98% | -94.7% | +5.99 | 0.731 | -23.2% | 35.7% |
| S | COMMON 2007-02-28 | CTRL_UPRO | 13.38% | -95.7% | -3.84 | 0.396 | -41.1% | 26.6% |
| S | COMMON 2007-02-28 | CTRL_SPY | 10.01% | -55.1% | -6.70 | 0.101 | -5.6% | 12.9% |
| P | MAIN 1999-12-31 | BASE | 13.19% | -40.5% | — | — | 7.5% | 16.8% |
| P | MAIN 1999-12-31 | MED44 | 16.85% | -45.8% | +3.23 | 0.998 | 7.9% | 22.6% |
| P | MAIN 1999-12-31 | MED41 | 16.45% | -50.6% | +2.87 | 0.991 | 6.8% | 22.6% |
| P | MAIN 1999-12-31 | CTRL_LRS | 12.96% | -45.6% | -0.21 | 0.402 | 5.8% | 17.5% |
| P | MAIN 1999-12-31 | CTRL_QQQ | 11.42% | -46.8% | -1.57 | 0.047 | 4.4% | 15.8% |
| P | MAIN 1999-12-31 | CTRL_TQQQ | 11.45% | -76.6% | -1.54 | 0.309 | -2.2% | 20.4% |
| P | MAIN 1999-12-31 | CTRL_UPRO | 11.58% | -64.6% | -1.43 | 0.194 | 1.1% | 18.3% |
| P | MAIN 1999-12-31 | CTRL_SPY | 11.27% | -46.7% | -1.69 | 0.027 | 5.3% | 15.0% |
| P | COMMON 2007-02-28 | BASE | 15.33% | -39.7% | — | — | 6.8% | 16.9% |
| P | COMMON 2007-02-28 | MED44 | 20.64% | -45.2% | +4.60 | 1.000 | 9.5% | 22.7% |
| P | COMMON 2007-02-28 | MED41 | 20.05% | -50.3% | +4.09 | 0.997 | 5.8% | 22.7% |
| P | COMMON 2007-02-28 | CTRL_LRS | 16.38% | -44.1% | +0.91 | 0.812 | 9.6% | 17.6% |
| P | COMMON 2007-02-28 | CTRL_QQQ | 14.22% | -46.1% | -0.96 | 0.172 | 4.8% | 15.9% |
| P | COMMON 2007-02-28 | CTRL_TQQQ | 17.60% | -62.0% | +1.97 | 0.861 | 2.0% | 20.5% |
| P | COMMON 2007-02-28 | CTRL_UPRO | 14.80% | -63.7% | -0.46 | 0.441 | -4.3% | 18.4% |
| P | COMMON 2007-02-28 | CTRL_SPY | 13.25% | -46.3% | -1.80 | 0.043 | 2.9% | 15.1% |

The gap of MED44 and MED41 over each control (the monthly-log gap in points a year, and P of ending ahead by the paired bootstrap):

| ruler | window | rule | over LRS | over QQQ | over TQQQ | over UPRO | over SPY |
|---|---|---|---|---|---|---|---|
| S | MAIN 1999-12-31 | MED44 | +18.52 (P 1.00) | +21.20 (P 1.00) | +36.33 (P 1.00) | +24.07 (P 1.00) | +21.16 (P 1.00) |
| S | MAIN 1999-12-31 | MED41 | +16.27 (P 1.00) | +18.89 (P 1.00) | +33.74 (P 0.99) | +21.71 (P 1.00) | +18.85 (P 1.00) |
| S | COMMON 2007-02-28 | MED44 | +18.84 (P 1.00) | +25.11 (P 1.00) | +14.86 (P 0.98) | +26.61 (P 1.00) | +30.49 (P 1.00) |
| S | COMMON 2007-02-28 | MED41 | +15.64 (P 1.00) | +21.74 (P 1.00) | +11.76 (P 0.97) | +23.19 (P 1.00) | +26.97 (P 1.00) |
| P | MAIN 1999-12-31 | MED44 | +3.45 (P 1.00) | +4.87 (P 1.00) | +4.84 (P 0.99) | +4.73 (P 1.00) | +5.01 (P 1.00) |
| P | MAIN 1999-12-31 | MED41 | +3.09 (P 1.00) | +4.51 (P 1.00) | +4.48 (P 0.99) | +4.36 (P 1.00) | +4.65 (P 1.00) |
| P | COMMON 2007-02-28 | MED44 | +3.66 (P 1.00) | +5.61 (P 1.00) | +2.58 (P 0.99) | +5.08 (P 1.00) | +6.52 (P 1.00) |
| P | COMMON 2007-02-28 | MED41 | +3.15 (P 1.00) | +5.10 (P 1.00) | +2.08 (P 0.98) | +4.57 (P 1.00) | +6.00 (P 1.00) |

- **The base is ahead of every plain hold in MAIN.** In the portfolio the five controls make 0.2 to 1.7 points a year less than the base, and none has a P of beating it above 0.40. The slice alone says the same from 1999: TQQQ held ends with a drawdown of -100.0% (the simulated fund loses nearly everything in 2000-2002) and a CAGR of -4.4%.
- **From 2007, TQQQ held is ahead of the base but short of the bar.** On COMMON it makes 17.60% a year against 15.33% (+1.97 points, P 0.86) with a maximum drawdown of -62.0% against -39.7%; LRS is +0.91 (P 0.81). Neither reaches P 0.95 and neither would pass the drawdown clause.
- **MED44 is ahead of TQQQ held.** MED44 is ahead of it by 4.84 points a year in MAIN (P 0.99) and 2.58 on COMMON (P 0.99), with a drawdown of -45.8% against -76.6% in MAIN; MED41 is ahead by 4.48 and 2.08. These are P values of an unadjusted paired bootstrap: MED44 is the best of 65 picked after the fact and its gain sits in the author's own 2010-2026 sample, so they show that it beat TQQQ held in this history, not that the timing will keep doing it.
- **Most of the 2010-2026 gain is the bet, though.** In that era the base makes 16.8% a year in the portfolio, TQQQ held 20.4% and MED44 22.6%: of MED44's 5.82 points over the base, 3.65 are what TQQQ held already earns and 2.17 are the timing. In 2000-2009 TQQQ held makes -2.2% and MED44 7.9% against the base's 7.5%, so MED44's edge over the base in that decade is small (+0.4) and its edge over TQQQ held is the avoided loss.

## Against SPY and QQQ held

The relative lens of `oq_tools.core.relative` sets the final portfolio, after tax, against 100% in SPY and in QQQ (buy and hold, before tax) from 2007-02-28: the base, the best rule of each family on COMMON and the controls TQQQ and QQQ held in the slice's place. The portfolio has 80% outside the slice, so this is the question its owner asks and not a test of the slice. The telltale is the final ratio of every holding period of 10 years entering on each session.

| curve | against | end ratio | excess CAGR (pts) | % of days above 1 | max relative DD | 10y P(ratio > 1) | 10y median ratio | 10y independent windows |
|---|---|---|---|---|---|---|---|---:|
| BASE | SPY | 2.21 | +4.11 | 100% | -25% | 1.00 | 1.32 | 2.0 |
| BASE | QQQ | 0.95 | -0.24 | 71% | -42% | 0.14 | 0.85 | 2.0 |
| CARLSON_EFFRX | SPY | 1.91 | +3.33 | 100% | -23% | 0.98 | 1.25 | 2.0 |
| CARLSON_EFFRX | QQQ | 0.82 | -0.98 | 45% | -46% | 0.01 | 0.81 | 2.0 |
| NOCREDIT | SPY | 2.54 | +4.84 | 100% | -22% | 1.00 | 1.48 | 2.0 |
| NOCREDIT | QQQ | 1.09 | +0.46 | 83% | -34% | 0.32 | 0.95 | 2.0 |
| CAA_TOP3 | SPY | 2.25 | +4.20 | 100% | -29% | 0.97 | 1.27 | 2.0 |
| CAA_TOP3 | QQQ | 0.97 | -0.16 | 66% | -50% | 0.10 | 0.83 | 2.0 |
| MED44 | SPY | 5.38 | +8.90 | 100% | -21% | 1.00 | 2.09 | 2.0 |
| MED44 | QQQ | 2.32 | +4.35 | 100% | -23% | 1.00 | 1.36 | 2.0 |
| NDX_TOPG_ENTRY | SPY | 3.32 | +6.27 | 100% | -25% | 1.00 | 1.72 | 2.0 |
| NDX_TOPG_ENTRY | QQQ | 1.43 | +1.83 | 99% | -28% | 0.69 | 1.10 | 2.0 |
| DAA_CANARY | SPY | 2.06 | +3.74 | 100% | -24% | 1.00 | 1.28 | 2.0 |
| DAA_CANARY | QQQ | 0.89 | -0.59 | 68% | -38% | 0.14 | 0.82 | 2.0 |
| CTRL_TQQQ | SPY | 3.25 | +6.16 | 99% | -25% | 1.00 | 1.84 | 2.0 |
| CTRL_TQQQ | QQQ | 1.40 | +1.72 | 92% | -27% | 1.00 | 1.17 | 2.0 |
| CTRL_QQQ | SPY | 1.83 | +3.11 | 100% | -22% | 1.00 | 1.22 | 2.0 |
| CTRL_QQQ | QQQ | 0.79 | -1.20 | 34% | -43% | 0.01 | 0.80 | 2.0 |

- **The base is ahead of SPY and level with QQQ.** It ends 2.21 times SPY (+4.11 points a year, above 1 on every session after the first year) and 0.95 times QQQ (-0.24 points, above 1 on 71% of the sessions); in the 10-year windows it finishes ahead of QQQ in 14% of them (median ratio 0.85).
- **MED44 and TQQQ held are ahead of both.** MED44 ends 5.38 times SPY and 2.32 times QQQ, ahead of QQQ in every 10-year window; TQQQ held ends 3.25 and 1.40 times (ahead of QQQ in 99.8% of the windows) with a deeper drawdown.
- **Two of the other best rules end ahead of both, three do not.** NDX_TOPG_ENTRY (3.32 times SPY, 1.43 times QQQ, 10-year P against QQQ 0.69) and NOCREDIT (2.54 and 1.09, P 0.32) end ahead of both; CARLSON_EFFRX (0.82), CAA_TOP3 (0.97) and DAA_CANARY (0.89) end ahead of SPY but behind QQQ, as QQQ held in the slice's place does (0.79).
- **The 10-year probabilities are two samples.** The 19.8 years hold about 2 independent 10-year windows (the `independent` column), so a P of 1.00 means one path that was ahead in every overlap, not a probability about the future.

## TAA inventory: the dead benchmarks

The legacy killed six tactical-allocation benchmarks before this study; none is rebuilt here, each is cited with the numbers the legacy recorded and a ledger row of 85 configurations. Five failed a test of their own: a PBO above 0.5 (HAA, long-only multi-asset momentum, the yield-curve trigger), two of five gates (dual momentum) or the bootstrap on the Sharpe (macro momentum). Faber's rule has no gate of its own (it is a benchmark only) and trails its equal-weight comparator (5.40% against 6.71%). The families of the legacy's `INVENTARIO.md` follow.

| study | rule | source | window | legacy CAGR | legacy max DD | benchmark | killed by | n |
|---|---|---|---|---|---|---|---|---:|
| faber_gtaa_benchmark | Faber's GTAA: five assets (SPY, EFA, IEF, DBC, VNQ) each in its 1/5 sleeve while above its 10-month SMA, otherwise SHV; monthly, one-day lag | Meb Faber, simple GTAA rule (title, year and SSRN id not recorded in the legacy) | 2007-01-31 to 2026-06-30 | 5.40% | -15.0% | equal-weight buy and hold: CAGR 0.0671, MDD -0.4574, Sharpe 0.5227 | no gate of its own (benchmark_only, promotion_eligible false); the earlier 5-asset PBO 0.91 and the DSR p 0.0835 are cited, not rerun | 1 |
| haa_hybrid_asset_allocation | HAA: rank the offensive assets by 13612U momentum; with TIP momentum at or below 0 hold the stronger of BIL or IEF, otherwise the top 4 at 1/4 each with non-positive ones replaced by the stronger defensive | Keller and Keuning, Hybrid Asset Allocation, SSRN 4346906 | 2004-12-31 to 2026-06-12 (yfinance) | 9.39% | -15.2% | none recorded in the legacy report; the best CAGR of the screen is 15.58% with MDD -51.01% | PBO 0.6309 against a gate under 0.5; every row also promotion_eligible false (yfinance-only data) | 11 |
| long_only_multi_asset_momentum | Nine momentum signals over 13 risk-on ETFs, top 5 at equal weight, negative-momentum slots to SHV or IEF, an optional protection cap | Zambrano and Rizzolo, Long-only multi-asset momentum: searching for absolute returns, SSRN 4199648, September 2022 | 2008-04-30 to 2026-06-29 | 7.55% | -10.6% | SPY after tax: CAGR 0.1085, MDD -0.5148, Sharpe 0.616; 60/40: 7.86% / -33.24% | PBO 0.7341 against a gate under 0.5 (and a CAGR under SPY's) | 27 |
| etf_dual_momentum | Antonacci's dual momentum on B3 ETFs (BOVA11, SMAL11, IVVB11, IMAB11, B5P211, GOLD11): top 3 by 12-month return with CDI as the absolute hurdle | Antonacci, Dual Momentum Investing, 2014 | 2010-01-01 to 2025-12-31 | 11.24% | -26.3% | ^BVSP CAGR 0.0543, MDD -0.4863; CDI 9.91% a year | 2 of 5 gates: walk-forward out-of-sample CAGR 9.72% against CDI 9.73%, timing MCPT p 0.0939 and the 3x cost stress below CDI | 24 |
| macro_momentum | Monthly volatility-targeted (10%) positions in SPY and IEF or TLT from the sign of the one-year change of five macro themes (growth, inflation, USD, 2-year yield, equity sentiment) | Jordan Brooks, A Half Century of Macro Momentum, AQR, August 2017 | 2007-04 to 2026-06 | 1.74% | -42.5% | SPY buy and hold 10.75% / -55.2% / 0.62; 60/40 8.36% / -31.4% / 0.76 | bootstrap 99.9% CI-low Sharpe above 0 fails for all 4 variants; the pre-registered one also fails the DSR | 4 |
| trigger_strategy_hunt | Monthly 10y-3m Treasury spread: hold SPYSIM above +50 bps, cash or IEFSIM when it falls under the exit threshold after 1, 3 or 6 confirming months | Estrella and Mishkin 1996 | 1962-01-02 to 2026-05-08 | 10.55% | -55.3% | SPY after tax: CAGR 0.1035, MDD -0.5514, Sharpe 0.6734 | PBO 0.5079 against a gate under 0.5 | 18 |

| family | status | n | source |
|---|---|---|---|
| Trend on the slice (average, band, confirmation) | no (anti-pattern 20) | 762,960 cells | rotation-band-overfit; taa-vs-sleeve/INVENTARIO.md:15 |
| Trend on the slice, 44 alternatives | only with new data | 44 | sleeve-final-verification; INVENTARIO.md:16 |
| Trend on the slice, overnight hunt | no | 104 portfolios (174 rows) | the legacy overnight clone hunt; INVENTARIO.md:17 |
| Trend on Nasdaq and sector LETFs | only with a real out-of-sample | 23 alternatives and others | binary_signal_rotation_check and others; INVENTARIO.md:18 |
| QLD / TQQQ rules as the slice | no | 4 rules | sleeve-vs-letf-rotation; INVENTARIO.md:19 |
| GitHub repositories | no (anti-pattern 21) | 11 | github-tqqq-repos (rebuilt here); INVENTARIO.md:20 |
| BTAL / QLD satellite | no (anti-pattern 22) | 1 | carlson-as-sleeve (rebuilt here); INVENTARIO.md:21 |
| LRS and old sweeps | no | 1,552 LRS; 7,008; 122 to 136 million | lrs, lrs_robust, market-lab-lrs and others; INVENTARIO.md:22 |
| Keller HAA (TIP canary) | as a whole allocation, no | 8 variants + 11 configurations | chimeric-asset-allocation (rebuilt here), haa_hybrid_asset_allocation (PBO 0.63); INVENTARIO.md:23 |
| Keller BAA / VAA / double canary | as a whole allocation, no | BAA 1 configuration | return_stacked_core; INVENTARIO.md:24 |
| Keller DAA | open (never implemented) | 0 | cited only in docs; INVENTARIO.md:25 (rebuilt here as DAA_CANARY) |
| Cross-asset momentum | no | 27 configurations (Zambrano) | momentum_13612_universes (top 4 ETFs 9.94% against SPY 14.22%, PBO 0.504), long_only_multi_asset_momentum, faber_gtaa_benchmark; INVENTARIO.md:26 |
| GEM / dual momentum | GEM with LETFs on the slice: open (rebuilt here as GEM_LETF) | 30 dual + 160 absolute = 944 rules | return_stacked_core, market-lab iteration 078, br/etf-dual-momentum (2 of 5 and 1 of 5 gates); INVENTARIO.md:27 |
| Dynamic leverage by volatility | no, as a binary signal x volatility | not stated | sleeve-final-verification and others; INVENTARIO.md:28 |
| Credit and macro | no | yield curve 18 configurations | trigger_strategy_hunt (PBO 0.508), HYG / IEF PBO 0.90, macro_momentum (Sharpe 0.23); INVENTARIO.md:29 |
| VIX | none passes | VIXY 8 of 8 fail | nasdaq100 and others; INVENTARIO.md:30 |
| Seasonality | no | not stated | letf_rotation_hunt iteration 003 and others; INVENTARIO.md:31 |
| Others | all dead ends | not stated | FINDINGS 13 to 19; INVENTARIO.md:32 |

The six studies' 85 configurations and the 726 cells of the public-rule grids not rebuilt (the MED41 neighbourhood of 675, the TOPG neighbourhoods of 50, the GEM diagnostic of 1) are the two new rows of the trial ledger. Two items are open in the inventory and are rebuilt here: DAA (never implemented in the legacy: DAA_CANARY, +0.03 points) and GEM with leveraged funds (GEM_LETF, -1.04). The `binary_signal_rotation_check` of `trend-sleeve/011` (235 rows, already in the ledger) is a note, not a new count.

## Robustness

Cost 2x and 3x, D+0 and D+2, the eras 2000-2009 and 2010-2026, and three later entry dates (2003-01-02, 2010-01-04, 2015-01-02), each as the gap to the base in the final portfolio after tax, in the rule's own window (the entry dates from the later of the date and the rule's start). Key rows:

| rule | headline gap 1x | 2x cost | 3x cost | gap D+0 | gap D+2 | 2000-09 | 2010-26 | from 2003 | from 2010 | from 2015 |
|---|---|---|---|---|---|---|---|---|---|---|
| MED44 | +3.66 | +3.50 | +3.33 | +4.77 | +3.10 | +0.39 | +5.82 | +3.58 | +5.06 | +5.83 |
| MED41 | +3.25 | +3.09 | +2.93 | +4.46 | +2.78 | -0.62 | +5.82 | +3.17 | +5.06 | +5.83 |
| GATE_TLT | +1.75 | +1.69 | +1.63 | +2.75 | +1.71 | +0.44 | +2.61 | +1.64 | +2.22 | +2.38 |
| GATE | +1.21 | +1.15 | +1.09 | +2.23 | +1.25 | -0.52 | +2.34 | +1.31 | +1.98 | +2.54 |
| FS4_DAILY | +0.28 | +0.18 | +0.09 | +0.69 | +0.31 | -0.47 | +0.77 | +0.45 | +0.65 | +0.73 |

Points a year. The cost columns (and the 1x column) are the differences of the headline after-tax CAGRs; the D+0, D+2, era and entry-date columns are the monthly-log gap used everywhere else (3.23 for MED44 at 1x), so the two families of columns are not on the same scale. Nearly every gain is in 2010-2026: MED44 and MED41 give the same +5.82 points there and +0.4 and -0.6 in 2000-2009, so the stretch the author's own backtest covers carries all of the gain. The gain grows with the entry date (+5.8 from 2015), as expected of a rule whose edge sits in one stretch of the sample. Tripling the cost takes 0.3 points off MED44's headline CAGR gap (3.66 to 3.33; it trades 8.7 times a year on the slice alone), and D+0 adds 1.5 points to its gap, the price of the delay the study already pays everywhere.

The full table for the 65 rules:

| rule | gap 2x cost (pts) | gap 3x cost (pts) | gap D+0 (pts) | gap D+2 (pts) | gap 2000-09 (pts) | gap 2010-26 (pts) | gap from 2003-01-02 (pts) | gap from 2010-01-04 (pts) | gap from 2015-01-02 (pts) |
|---|---|---|---|---|---|---|---|---|---|
| CARLSON | -1.34 | -1.34 | -0.59 | -0.75 | -1.8 | -1.2 | -1.18 | -0.97 | -0.01 |
| CARLSON_EFFRX | -1.30 | -1.29 | -0.53 | -0.70 | -1.7 | -1.2 | -1.14 | -0.96 | +0.01 |
| CARLSON_ZERO | -1.70 | -1.70 | -0.97 | -1.05 | -1.7 | -1.7 | -1.49 | -1.43 | -0.67 |
| FS4_P0 | +0.16 | +0.12 | +0.46 | +0.49 | -0.6 | +0.7 | +0.42 | +0.60 | +1.04 |
| FS4_P1 | +0.11 | +0.08 | +0.92 | +0.48 | -0.5 | +0.6 | +0.32 | +0.47 | +0.75 |
| FS4_P2 | +0.03 | -0.01 | +0.53 | +0.42 | -0.7 | +0.6 | +0.28 | +0.49 | +0.64 |
| FS4_P3 | +0.01 | -0.02 | +0.46 | +0.09 | -0.4 | +0.3 | +0.22 | +0.29 | +0.61 |
| FS4_P4 | -0.01 | -0.05 | +0.72 | +0.70 | -0.7 | +0.5 | +0.27 | +0.38 | +0.37 |
| FS4_STAG | -0.00 | -0.04 | +0.57 | +0.38 | -0.7 | +0.5 | +0.25 | +0.40 | +0.67 |
| FS4_DAILY | +0.18 | +0.09 | +0.69 | +0.31 | -0.5 | +0.8 | +0.45 | +0.65 | +0.73 |
| TREND_W | -0.22 | -0.23 | +0.16 | +0.18 | -0.4 | -0.1 | -0.06 | -0.09 | -0.08 |
| S12 | -0.02 | -0.03 | +0.39 | +0.40 | -1.3 | +0.8 | +0.38 | +0.64 | +0.98 |
| NOVIX | -0.09 | -0.13 | +0.51 | +0.28 | -0.7 | +0.3 | +0.16 | +0.28 | +0.40 |
| NOCREDIT | +0.20 | +0.18 | +0.50 | +0.56 | -1.3 | +1.2 | +0.61 | +1.00 | +1.47 |
| DEF_CASH | -0.21 | -0.23 | +0.35 | +0.22 | -0.7 | +0.2 | +0.01 | +0.12 | +0.52 |
| DEF_IEF | -0.00 | -0.03 | +0.55 | +0.38 | -0.2 | +0.2 | +0.08 | +0.14 | +0.49 |
| CAA_STD | -0.04 | -0.08 | +1.02 | +0.42 | +2.2 | -0.4 | +0.00 | -0.37 | +0.38 |
| CAA_FULL | -0.29 | -0.34 | +0.69 | +0.28 | +1.3 | -0.5 | -0.21 | -0.49 | +0.51 |
| CAA_NOCANARY | -0.20 | -0.24 | +0.92 | +0.25 | +2.2 | -0.6 | -0.14 | -0.54 | -0.43 |
| CAA_NOCORR | -0.17 | -0.21 | +0.80 | +0.34 | +1.4 | -0.4 | -0.11 | -0.38 | +0.19 |
| CAA_TOP3 | +0.05 | +0.00 | +1.25 | +0.57 | +2.9 | -0.4 | +0.09 | -0.36 | +0.23 |
| CAA_TOP5 | -0.86 | -0.89 | +0.18 | -0.27 | +1.0 | -1.2 | -0.71 | -1.05 | +0.02 |
| CAA_TR_ONLY | -0.96 | -1.00 | +0.15 | -0.19 | +1.5 | -1.4 | -0.79 | -1.21 | -0.34 |
| CAA_UNLEV | -1.87 | -1.90 | -0.89 | -1.09 | +0.7 | -2.3 | -1.59 | -1.95 | -1.16 |
| CAA_AUTHOR_STD | -0.23 | -0.27 | +0.82 | +0.33 | +2.3 | -0.6 | -0.16 | -0.57 | +0.33 |
| GATE | +1.15 | +1.09 | +2.23 | +1.25 | -0.5 | +2.3 | +1.31 | +1.98 | +2.54 |
| GATE_TLT | +1.69 | +1.63 | +2.75 | +1.71 | +0.4 | +2.6 | +1.64 | +2.22 | +2.38 |
| GATE_VT | -1.42 | -1.48 | -0.50 | -1.01 | -1.0 | -1.6 | -1.55 | -1.36 | -0.58 |
| BOT | -0.01 | -0.07 | +0.39 | +0.14 | -1.1 | +0.8 | +0.33 | +0.66 | +2.16 |
| BOT_CB | -3.00 | -2.96 | -2.26 | -2.33 | -1.3 | -4.2 | -3.30 | -3.51 | -2.60 |
| MED41 | +3.09 | +2.93 | +4.46 | +2.78 | -0.6 | +5.8 | +3.17 | +5.06 | +5.83 |
| MED44 | +3.50 | +3.33 | +4.77 | +3.10 | +0.4 | +5.8 | +3.58 | +5.06 | +5.83 |
| LRS_NFCI | -0.15 | -0.26 | -0.03 | +0.23 | -1.2 | +0.7 | +0.56 | +0.61 | +1.84 |
| OURS_NFCI | +0.12 | +0.12 | +0.08 | +0.08 | +0.3 | +0.0 | +0.11 | -0.00 | -0.01 |
| DIP | -0.69 | -0.69 | -0.27 | -0.52 | -1.8 | -0.0 | -0.18 | +0.01 | +1.56 |
| BOLL | -2.70 | -2.76 | -2.12 | -0.98 | -5.4 | -0.8 | -1.47 | -0.65 | +0.38 |
| SPX_TTR | -1.84 | -2.01 | -1.30 | -0.93 | -2.2 | -1.4 | -1.50 | -1.19 | -0.39 |
| SPX_MLNN | -1.46 | -1.47 | -0.89 | -0.52 | -3.3 | -0.3 | -0.31 | -0.22 | +0.43 |
| SPX_FDCT | -2.30 | -2.50 | -2.16 | -1.48 | -3.2 | -1.4 | -1.69 | -1.18 | -0.28 |
| SPX_SO | -4.33 | -5.03 | -2.36 | -2.39 | -5.5 | -2.4 | -2.41 | -2.04 | -0.58 |
| SPX_WVF | -1.18 | -1.23 | -1.05 | -1.20 | -6.0 | +2.1 | -0.08 | +1.82 | +2.45 |
| SPX_WVF_EXIT | -1.03 | -1.03 | -0.75 | -0.97 | +0.5 | -2.0 | -1.38 | -1.64 | -0.63 |
| SPX_WVF_ENTRY | -1.11 | -1.11 | -1.17 | -1.26 | -5.9 | +2.1 | +0.06 | +1.67 | +2.04 |
| SPX_TOPG | +0.30 | +0.29 | +0.34 | +0.26 | -4.5 | +3.5 | +0.67 | +2.83 | +4.08 |
| SPX_TOPG_EXIT | +0.55 | +0.55 | +0.65 | +0.66 | +0.9 | +0.4 | +0.19 | +0.31 | +1.14 |
| SPX_TOPG_ENTRY | -0.24 | -0.24 | -0.31 | -0.39 | -5.3 | +3.1 | +0.49 | +2.52 | +2.91 |
| SPX_VCP | -0.47 | -0.58 | -0.32 | -0.12 | -0.2 | -0.4 | -0.42 | -0.38 | -0.72 |
| SPX_DDC | -2.39 | -2.58 | -1.24 | -1.37 | -1.4 | -2.8 | -2.06 | -2.36 | -2.58 |
| NDX_TTR | -1.12 | -1.29 | -0.10 | -0.76 | -2.8 | +0.3 | -0.47 | +0.24 | +1.38 |
| NDX_MLNN | -0.32 | -0.33 | -0.25 | +0.02 | -2.2 | +0.9 | +0.90 | +0.83 | +1.51 |
| NDX_FDCT | -2.31 | -2.52 | -2.17 | -1.72 | -4.5 | -0.5 | -1.37 | -0.50 | -0.54 |
| NDX_SO | -6.06 | -6.73 | -2.43 | -4.32 | -9.9 | -2.4 | -2.24 | -1.93 | -1.23 |
| NDX_WVF | -3.55 | -3.64 | -3.30 | -2.64 | -10.3 | +1.2 | -0.29 | +0.99 | +1.10 |
| NDX_WVF_EXIT | -1.84 | -1.85 | -1.46 | -1.25 | -0.9 | -2.4 | -2.09 | -2.04 | -1.30 |
| NDX_WVF_ENTRY | -2.32 | -2.35 | -2.08 | -2.22 | -9.0 | +2.3 | +1.04 | +1.84 | +2.53 |
| NDX_TOPG | +0.72 | +0.69 | +0.94 | +0.91 | -0.8 | +1.7 | +1.46 | +1.43 | +3.51 |
| NDX_TOPG_EXIT | +0.52 | +0.50 | +0.66 | +0.56 | +0.8 | +0.4 | +0.25 | +0.32 | +2.17 |
| NDX_TOPG_ENTRY | +0.40 | +0.38 | +0.50 | +0.60 | -2.4 | +2.3 | +1.73 | +1.92 | +3.33 |
| NDX_VCP | -0.57 | -0.70 | -0.34 | -0.45 | -1.3 | +0.1 | -0.15 | +0.12 | +1.15 |
| NDX_DDC | -1.75 | -1.94 | -0.95 | -1.21 | -3.8 | -0.1 | -1.00 | -0.13 | +0.95 |
| GEM_LETF | -1.18 | -1.17 | -0.55 | -0.70 | -0.3 | -1.8 | -0.98 | -1.55 | -1.72 |
| DAA_CANARY | +0.01 | -0.02 | +0.41 | +0.36 | +2.3 | -0.7 | +0.03 | -0.60 | -0.70 |
| EWMAC3 | -1.26 | -1.26 | -0.68 | -0.64 | -1.3 | -1.2 | -1.21 | -1.07 | -0.46 |
| CARVER_VT | -1.17 | -1.19 | -0.65 | -0.50 | -1.0 | -1.3 | -1.23 | -1.13 | -0.65 |
| CARVER_VA | -1.02 | -1.03 | -0.52 | -0.39 | -0.6 | -1.3 | -1.15 | -1.09 | -0.70 |

![Gap to the base by era](assets/fig05-eras.png)

*Figure: the gap to the base by era, final portfolio, after tax, points a year; the number is printed in each cell and a blank cell is an era the rule's window does not cover.*

## What changed vs the authors and the legacy

| | Authors / legacy | Here | Why |
|---|---|---|---|
| Portfolio | 45 RSST / 35 GDE / 20 slice (legacy baseline 14.21% / -40.5%, 2000-2026) | the final portfolio of `portfolio/000`: 30 / 15 / 35 / 20 slice | the repository's decision portfolio; the base makes 13.19% after tax in MAIN (15.33% in COMMON) |
| Engine | the legacy's engines (a vector engine, the `sim` engine) | the repository's simulator with the 15% tax and the final liquidation, D+1, 5 bps | the swap rule of `trend-sleeve/004` is defined on it |
| Credit vote | the HY OAS assembled from third-party copies of the FRED file | Baa minus the 10-year Treasury (`BAA10Y`) with the same rolling percentile | FRED serves the HY OAS only from 2023-12-11; agreement 90.7% on the 508 sessions where both exist |
| Replication | each author's window, delay and cost | the same, one cell per published number; 9 of 12 within 1.5 points | the port is checked before it is judged |
| Carver's volatility | one blended volatility (0.7 x the exponential deviation, 0.3 x its 10-year mean) | the same, written in `rules.py` instead of the tool's `ewmac` | the tool's `ewmac` normalises by the deviation of price changes over the slow window, a different scale; a departure from the plan's "use the existing `ewmac`" |
| DAA | the legacy's VWO simulation from 1995 | VWO spliced on EEM from 2003-04 (`VWO?FROM=2005-03-10&PRIOR=EEM`), so the rule starts deciding in 2004-05 | the store has no earlier VWO |
| Chimeric legs | the legacy's simulated legs and a TBILL cash | `?L=` proxies of the levered underlyings with the store's financing, and the real fund after launch; CASHX for cash | the funds launched between 2007 and 2020 |
| Carlson legs | the raw `QLDSIM` | the repository's QLD leg (real after launch, simulation less the stated expense ratio before) in the rulers; the raw simulation in the replication cell | the ruler's leg convention; the replication follows the legacy |
| MED41 and the NFCI | MED41 shorts in "over" (SQQQ); #44 reads the NFCI as published | MED41 holds cash in "over" and "crash"; the veto reads the NFCI usable 7 days after its date, in the latest vintage | the slice holds no shorts; the vintage is a caveat |
| Honest n | each study's own count (1 to 27 per study; 675 for the MED41 neighbourhood) | 65 configurations here, 138,395,210 for the family | the ledger counts the legacy's grids as rows not rebuilt |

## Conclusion / what I'd run

Keep the base slice. Not because the public rules are all worse (23 of 65 are ahead of it in their own window, and the SPA says the best of them is not explained by choosing among 65 alone), but because the two that are ahead pay for it with a drawdown that the swap rule was written to refuse, and the pieces of them that have no drawdown cost (the exit-only overlays, the SPX VCP and DDC vetoes, GATE_TLT, the daily review of the four-signal rule) are inside the noise: their P is 0.78 or less, or 0.93 for GATE_TLT, which fails by 0.025 and is 4.3 points off its author's own number. The checks of the legacy hold, and one of them is worth repeating: the gain of global equity momentum on the slice alone in 1971-1987 (27 points here against 11.6 in the legacy, a difference I did not reconcile) does not survive in the portfolio from 2015.

The registered controls, now run, change how to read MED44 and not the verdict: TQQQ held is ahead of the base from 2007 (+1.97 points, P 0.86) and earns 3.65 of MED44's 5.82 points in 2010-2026, but MED44 stays 2.6 points ahead of TQQQ held on COMMON (P 0.99) with a drawdown 17 points shallower, so in this history its timing added to the Nasdaq bet, by less than the headline gap, before any correction for selection.

Two things I would do before changing the answer. First, MED44 against the base with the NFCI as it was published (a real-time vintage, ALFRED): the veto acts only before 2010, so this touches the 2000-2009 stretch and the drawdown gap between MED44 (5.3 points deeper) and MED41 (10.1), not the 2010-2026 gain. Second, the drawdown clause itself: it is the registered rule and I keep it, but MED44 would change the portfolio's maximum drawdown from -40.5% to -45.8% for +3.2 points a year, and whether that trade is worth taking is a decision about risk the swap rule does not make for the owner of the portfolio.

## Caveats

- **Funds are historical series; due diligence of the slice's two funds.** UPRO ("on") and IEF ("off") are the base slice's funds: their due diligence of 2026-12-09 is in `trend-sleeve/001` (UPRO expense ratio 0.88% net with a waiver through 2027-09-30, IEF 0.15%; IEF US$ 44.97B on 2026-12-08) and was not re-read here (within a month). TQQQ, QLD, SQQQ, BTAL, EURL, EDC, TNA, ERX, DIG, UGL, EDV, TMF, PDBC, DBC, EFO, EFA, VXUS, VWO, EEM, VGK, IWM, XLE, GLD, TIP, BIL, SGOV, VBMFX and TLT appear only as the legs of the rules or as comparators and carry no due diligence; none is recommended.
- **Simulated before launch.** Most legs are simulations before their funds exist (UPRO 2009, TQQQ 2010, BTAL 2011, EURL 2014, PDBC 2014, SGOV 2020); 1986 to 2009 for the Nasdaq rules and the TradingView overlays is a formula applied to the index, not a tradable history.
- **Stale legs at the end of the sample.** The bars of DBC and TIP stop on 2026-11-06, BIL on 2026-11-09 and IWM on 2026-11-20, against the study's end on 2026-11-27 (the store's other legs run to 2026-11-30); the chimeric rules read them flat (a zero return) for the last 5 to 15 sessions. No decision was made in those sessions (the last month end is 2026-10-30); only the return of a held leg is affected: DBC and BIL in the author's universe, IWM in CAA_UNLEV. Syncing these four symbols was not done: it writes to the market database that the other studies read, to remove a flat return over 5 to 15 sessions.
- **The credit vote is a proxy.** The store has no HY OAS before 2023-12-11; the four-signal rules read Baa minus the 10-year Treasury, and the author's own numbers were made with the HY OAS. The agreement is 90.7% on 508 sessions. The first credit vote is computable on 1987-01-05.
- **NFCI vintage (before 2010 only).** The veto only acts before 2010. The NFCI is revised after publication; the store holds the latest vintage, used 7 days after its observation date. MED44, LRS_NFCI and OURS_NFCI read it, so their results may include information that was not available in real time. This is not tested.
- **The TradingView scripts are ports, not readings of the live charts.** The legacy could not log in to compare them either; the ports are checked by hand-computed tests and by causality, and the heavy ones (the neural-network engine) are not independently verified. The results of the 24 scripts carry that uncertainty.
- **The replication of three cells fails** and is not adjusted: a failed replication is a result.
- **Controls added after the report.** The five registered controls, the relative lens and the GEM diagnostic were first left out of the run and added after the validator's two rounds and its keep-draft verdict, in a later run that reproduces every earlier key of `summary.json` unchanged; the controls are outside the trial count, as registered. The registered pass that sets the legacy's own numbers beside the rebuilt ones was not run as a block: the legacy figures are quoted cell by cell in the replication section.
- **The relative lens compares the whole portfolio with 100% of an index.** The curves are after tax, the benchmarks are buy-and-hold levels before tax, and the 10-year telltale has about 2 independent windows.
- **GEM's ex-US leg is not the legacy's.** The legacy's `VEASIM` is not in this store; the gain of 27.3 points is the ex-US leg (the diagnostic without it is -3.6), and the difference from the legacy's 11.6 stays unreconciled.
- **Figure 1 is the monthly-log gap.** Its bars are the average gap of the monthly log returns (the measure the swap rule uses), not the difference of the headline CAGRs.
- **The MAIN table compares rules that sit out before they decide.** Several rules are in cash or in their pre-signal asset before their first deciding session, so their gap on MAIN is not their gap in their own window (CAA_STD's CAGR gap is -0.33 on MAIN and +1.19 in its own window).
- **Added after the pre-registration.** The legs convention of the replication (the store's simulation for windows that start before a fund's launch, the repository's leg frame after it), the choice of the after-tax curve for the S-ruler drawdowns of H6 and H7, and the exclusion of the last row from the look-ahead check of monthly rules (a cut in mid-month would otherwise read the last session as a month end) were fixed while writing the run, before its first result was read; `meta.yaml` did not change. A first run showed the look-ahead check failing for the monthly rules because of that last-row artifact; the check was corrected and the run repeated. The long window of the S ruler was cut at the wrong date in the first complete run and was fixed before any commit.
- **The DSR.** The gate reads the raw returns of the difference curve; at the family's n the MED44 value is 0.9993, at the 65 configurations of this study alone it is 0.43.
- **Part of the sensitivity is by construction.** The cost grid at 2x and 3x rests on the same set of days; the eras are read on the returns of one run (the position at the era boundary carries over).
- **One history, picked after the fact.** One path since 1999 (1968 for the long windows); the rules were chosen by their authors after the history, so every p-value here is a floor of the true deflation.

## Reproduce

```sh
uv run python studies/trend-sleeve/012-public-rules-vs-sleeve/src/run.py    # about 3 minutes, writes results/ and assets/
uv run pytest studies/trend-sleeve/012-public-rules-vs-sleeve/tests
```

## References

- Carlson, orthogonal-alpha BTAL and QLD switch (the legacy `carlson_orthogonal_alpha` and `carlson-as-sleeve` studies).
- u/colon97, the four-signal rule for UPRO (Reddit, the legacy `four-signal-letf`), and the third-party replication in the same thread.
- Keller, W., Keuning, J. (2023). Hybrid Asset Allocation. SSRN 4346906. Keller, W., Keuning, J. Defensive Asset Allocation (the canary rule).
- Antonacci, G. (2014). *Dual Momentum Investing*. McGraw-Hill.
- Carver, R. (2015). *Systematic Trading*. Harriman House. (The EWMAC forecasts, the buffer and strategy 13.)
- Faber, M. (2007). A quantitative approach to tactical asset allocation. *Journal of Wealth Management*.
- Zambrano, Rizzolo (2022). Long-only multi-asset momentum. SSRN 4199648. Brooks, J. (2017). A half century of macro momentum. AQR. Estrella, A., Mishkin, F. (1996). The yield curve as a predictor of U.S. recessions. Federal Reserve Bank of New York.
- Hansen, P. R. (2005). A test for superior predictive ability. *Journal of Business and Economic Statistics* 23(4). White, H. (2000). A reality check for data snooping. *Econometrica* 68(5).
- Bailey, D., Lopez de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5). Bailey, Borwein, Lopez de Prado, Zhu (2017). The probability of backtest overfitting. *Journal of Computational Finance* 20(4).
- Brazil, Law 14,754/2023, art. 9 (capital gains of offshore investments, 15%).
- Studies `trend-sleeve/001-sleeve-verification`, `trend-sleeve/004-sleeve-signal-upgrades`, `trend-sleeve/007-tqqq-dipbuy-shield`, `trend-sleeve/011-qld-tqqq-rotation`, `portfolio/000-return-stacking-final-portfolio`.

<!-- validation: keep-draft. Opus validator, two rounds on the first pass and two on the correction cycle. First pass: both rounds keep-draft, text errors fixed. Correction cycle (after a review rejected the delivery for the registered controls and the relative lens not being run): round 1 keep-draft (run.py and every table reproduce byte for byte, all earlier summary.json keys unchanged, five text fixes applied); round 2 keep-draft with one required fix (a count and an ambiguous referent in the relative-lens bullet), applied verbatim in the last commit, with the validator stating that the study can then be published without another round. The limit of two rounds is reached, so the fix was not re-read. Open: the registered pass of the legacy numbers beside the rebuilt ones was not run as a block; the +27.3 vs +11.6 GEM gap is not reconciled (the legacy ex-US series is not in the store; without the ex-US leg GEM is -3.6 below the base); NFCI vintage untested before 2010; four legs end 5 to 15 sessions early. -->
