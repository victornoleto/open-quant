---
title: "Five leveraged-ETF rotation families in one search: the winner of the post stays near the top and is not overfit by PBO, but the deflated Sharpe fails at the honest n, the 95% relative-equity bar misses by 0.003 points, and QQQ is a harder benchmark than SPY in CAGR but not in Sortino over the whole window"
slug: trend-sleeve/010-letf-rotation-hunt
date: 2026-12-10
status: draft
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1t7q8or/40year_letf_rotation_backtest_5_strategy_families/
  id: 1t7q8or
  date: 2026-05-09
series: trend-sleeve
asset_class: [us-equity, letf, treasuries]
topics: [rotation, moving-average, overfit, deflated-sharpe, pbo, relative-equity, tax, vote, volatility-target, leveraged-etf]
related: [trend-sleeve/008-lrs-sweep-and-overfit, trend-sleeve/009-lrs-fees-and-taxes, foundation/002-relative-equity-vs-benchmark]
---

# Five leveraged-ETF rotation families in one search: the winner of the post stays near the top and is not overfit by PBO, but the deflated Sharpe fails at the honest n, the 95% relative-equity bar misses by 0.003 points, and QQQ is a harder benchmark than SPY in CAGR but not in Sortino over the whole window

**TL;DR**

- **The legacy reproduces; the post's headline does not survive a tradeable rule.** On the legacy's own terms (signals read on the leveraged fund, same close, no cost, 1986 to April 2026) the post's winner (a vote of 2 of 4 signals, QLD in, ZROZ out) makes Sortino 1.309 (post 1.325), Sharpe without a risk-free rate 0.909 (0.919) and CAGR 30.33% (31.08%): H1 passes. Read on the underlying index, decided at the close and traded the next session with 5 bps a side (the `main` pass, 1987-2026), the same rule makes Sortino 1.035, Sharpe 0.660 and CAGR 24.2%, with a drawdown of −74.9%.
- **The family is the best, and the winner is near the top, but the winner is not the best configuration.** T3 (composite signals) beats every other family by at least 0.131 of Sortino (H2 passes); the post's winner ranks 6 of 366 (H3 passes), behind a volatility-below-30% variant (1.121) and four threshold-sweep variants; the rule the post states in words ranks 8 (1.010) and turns over 2.4 times its capital a year (traded value, buys plus sells) against 13.1 for the winner.
- **The search is not overfit by PBO, and the deflated Sharpe fails at every registered n.** PBO 0.271 over the whole matrix of 366 columns (H4 passes; the post's 0.18 has no source in the legacy report for the winner's grid). The deflated Sharpe p of the winner's raw daily returns is 0.0603 at the 503 configurations the author ran (bar 0.05: H5 fails), 0.0546 at the post's 426 and 0.632 at the n of the family; it passes only at the unregistered n of 366 rebuilt configurations (0.0496); on the registered metric (excess of T-bills, a reading added after the first run) it is 0.137, 0.126 and 0.787, and 0.117 at 366. The five-gate check fails at the family's n (H9) and the expected power there is about 0.
- **Relative equity holds in the long windows and misses the bar by a hair.** The winner is above SPY on 94.997% of days after the first 252 sessions (bar 95%: H6 fails by 0.003 points; the post said 99.86%), above SPY in 100% of the rolling 10-, 15- and 20-year windows and above QQQ in 100% of them too. The Sortino edge over QQQ is +0.134 (bar 0.10: H7 passes).
- **Tax and cohorts.** Taxed 15% a year marked to market the winner keeps +0.151 of Sortino over SPY (H8 passes) and, under Law 14,754 (tax computed in reais), 21.6% a year liquidated against 10.3% for SPY and 13.4% for QQQ. It beats SPY on the 5-year CAGR from 5 of the post's 8 entry dates (bar 6: H10 fails); the legacy pass beats it from 7. The last 12 months of the store are −8.3% for the winner.

## Why

Post #50 (2026-05-09) is the author's second large post: a 40-year hunt over five leveraged-ETF rotation families built in the legacy repository (426 configurations in the title), with a winner that "clears every gate", a deflated Sharpe p of 0.04, "above SPY on 99.86% of days" and "100% of the rolling 10, 15 and 20 year windows", and an edge that "survives tax". Readers asked four things: whether the benchmark should be QQQ and not SPY; whether the indicators are read on QQQ or on QLD; what the US 20 or 30% tax does; and whether the edge comes from the crashes the strategy was designed around (2000, 2008). This study rebuilds the five families as one search on one engine, with a cost and a decision one session before the trade, reproduces the legacy numbers first on a second pass, counts every configuration, and applies the relative-equity lens of `foundation/002` against SPY and against QQQ.

## Data & method

- **Data.** `oq_data.store` through `load_prices` (total return): the simulated series of the store for the underlyings and funds (`SPYSIM`, `QQQSIM`, `QLD`, `TQQQ`, `UPRO`, `SSO`, `SOXL*` as a proxy, `UGL` as a proxy, `ZROZ`, `TLT`, `TMF`, `IEF`, `BIL`, `CASHX`) and `VXX` from 2009-01-30 for the volatility-managed T3b. VXX was synced from Tiingo before the pre-registration (4,485 rows read; the run reads it up to 2026-11-27). The `main` window is 1987-03-11 to 2026-11-27 (10,006 sessions); the `legacy` window is 1986-01-02 to 2026-04-30 (10,160 sessions), the post's.
- **Two passes.** `main`: signals on the underlying index, delay 1 (decide at the close of t, trade at t+1, the position earns from t+2), 5 bps a side. `legacy`: signals on the leveraged fund itself, delay 0, no cost, for parity only. n_trials counts both: 2 × 366 = 732.
- **The five families, 366 configurations.** T1 one fund in, one asset out, SMA or EMA with a lookback of 50 to 250, 6 funds × 5 assets × 2 × 5 = 300 (it contains T1a, T1b and the post's T1c: QLD in, ZROZ out, SMA200); T2 a binary HFEA basket on SMA200 of the equity leg, 10; T3 composite signal or vote of K, 36 (24 base configurations including the VIX-managed one, 11 threshold-sweep variants of the K2 base, and the rule the post states in words); T4 cross-sectional ranking (momentum, Clenow), 4; T5 Carver volatility target (EWMAC forecasts, HRP or ERC pool weights), 16. The code asserts every count.
- **Engine.** A vectorised engine written for this study with an exact solve of the fee (v = 1 − cost · Σ|w'v − drift|, eight fixed-point iterations) and the opening purchase from cash paying one side. It is checked against `oq_tools.core.sim` (relative gap 1e-12 without cost; 3.7e-7 on the winner with the cost) in `tests/` and in the run. The tax runs and the gates use the tools: `core.sim` regimes `m2` (15% marked to market, carried loss) and `br` (Law 14,754, PTAX, realised), `core.relative`, the PBO (CSCV, 16 blocks) and the DSR of `oq_tools.validation`.
- **Measures.** Sortino as the legacy computes it (target 0, no risk-free rate, the denominator over all days); Sharpe in excess of `CASHX` (the program's metric and the gates'), Sharpe without a risk-free rate for parity only; CAGR; maximum drawdown.
- **n.** n_trials = 732; n_hunt = 503 (the 434 distinct configurations the legacy ran, plus 69 SOXL sweep combinations); 426 (the post's title); n_family = 1,609,155. The legacy configurations not rebuilt (EDV 64, HMM 1, carry 4, SOXL sweeps 69) are one ledger row of 138 in `studies/TRIALS.csv`.
- **Anchors** fixed in `meta.yaml` before the first run: `winner` = `t3d_ext_b_k2`, `canonical` = `t3d_k2`, `t1c` = `t1_QLD_ZROZ_sma200`, `post_stated` = the rule the post describes in words.

![Growth of 1, best configuration of each family against SPY and QQQ](assets/fig01-family-best-growth.png)

## Registered hypotheses

The bars were written in `meta.yaml` before the first run (commit `427e6dc`). The numbers come from `results/summary.json`.

| H | Claim and bar | Measured | Result |
|---|---|---|---|
| H1 | Legacy parity: winner Sharpe within 0.05 of 0.919 and CAGR within 1.5 points of 31.08%; T1c Sharpe within 0.05 of 0.752; SPY within 0.03 of 0.682 | 0.909 (−0.010) and 30.33% (−0.75); 0.754 (+0.002); 0.683 (+0.001) | passes |
| H2 | Best T3 Sortino above the best of each other family by 0.05 or more | T3 1.121; margins 0.155 (T1), 0.237 (T2), 0.172 (T4), 0.131 (T5) | passes |
| H3 | The post's winner in the top 10% of 366 by Sortino | rank 6 (1.6%); the limit was rank 36 | passes |
| H4 | PBO (CSCV, 16 blocks, 366 columns) below 0.5 | 0.271 (post 0.18) | passes |
| H5 | DSR p below 0.05 at n = n_hunt (503) | raw returns 0.0603 (426: 0.0546; 732: 0.0746; 366: 0.0496; family: 0.632); registered excess metric 0.137 (426: 0.126; 732: 0.162; 366: 0.117; family: 0.787) | fails |
| H6 | Above SPY on at least 95% of days after 252 sessions; ratio above 1 in 100% of rolling 10, 15, 20-year windows | 94.997%; 100%, 100%, 100%; telltale p>1 = 1.0 | fails (by 0.003 points) |
| H7 | Sortino edge over QQQ at least 0.10 | +0.134 (1.035 against 0.901) | passes |
| H8 | `m2` Sortino edge over taxed SPY at least 0.10; `br` liquidated CAGR above SPY's and QQQ's | +0.151; 21.6% against 10.3% and 13.4% | passes |
| H9 | Five gates with the family's n | DSR fails (p 0.632 on raw returns, 0.787 on excess); PBO, walk-forward, bootstrap, cost stress pass; power 0.0 | fails |
| H10 | Beats SPY on the 5-year CAGR from at least 6 of 8 entry dates | 5 of 8 (legacy pass: 7) | fails |

H1, H2, H3, H4, H7 and H8 pass; H5, H6, H9 and H10 fail. A failed bar is reported, not moved.

## Parity with the post (legacy pass)

| rule | Sortino | post | Sharpe no rf | post Sharpe | CAGR | % days > SPY | final / SPY |
|---|---|---|---|---|---|---|---|
| T3 winner (T3d-ext b) | 1.309 | 1.325 | 0.909 | 0.919 | 30.3% | 100.00% | 539x |
| T1c (QLD / ZROZ SMA200) | 1.070 | 1.07 | 0.754 | 0.752 | 23.3% | 100.00% | 58x |
| T3d K2 (SMA200/50) | 1.195 | 1.222 | 0.836 | — | 26.9% | 100.00% | 186x |
| SPY buy and hold | 0.959 | 0.958 | 0.683 | 0.682 | 11.5% | — | 1x |

The winner, T1c and SPY reproduce inside the bars; the T1c drawdown is −75.1% (post −75%) and the winner's −63.4%. The final ratio against SPY is 539 times here against the post's 256 times: not explained (the window and the starting base are the candidates; none tested). The post's T2c 55/45 gives Sortino 0.922 and Sharpe 0.648 (post 0.92 and 0.653); T4b gives 1.211 and 0.844 (post Sharpe 0.823). The post's best T5, the ERC multi-asset 4 with a 30% volatility target, does not reproduce: 0.920 and 0.653 here against 1.1399 and 0.799 in the post (the best T5 on this pass is `t5c_multi4_idm25` at 0.966). The PBO of the post's iteration 022 (12 configurations) on the legacy pass is 0.464 against the legacy report's own 0.421 for the same 12 (the post's 0.18 has no legacy source for them).

## The search and the order of the families (`main` pass)

| family | configs | best | Sortino | Sharpe | CAGR | MDD | median Sortino | worst |
|---|---:|---|---|---|---|---|---|---|
| T1 one fund | 300 | t1_QLD_ZROZ_ema100 | 0.966 | 0.600 | 20.2% | -65% | 0.746 | 0.289 |
| T2 HFEA basket | 10 | t2c_tqqq55_tmf45_full_off | 0.885 | 0.533 | 16.3% | -69% | 0.752 | 0.642 |
| T3 composite signal | 36 | t3d_ext_d_k2 | 1.121 | 0.716 | 26.5% | -61% | 0.958 | 0.643 |
| T4 cross-sectional | 4 | t4b_clenow_top3 | 0.949 | 0.566 | 16.2% | -57% | 0.751 | 0.734 |
| T5 vol target | 16 | t5c_multi4_idm25 | 0.990 | 0.601 | 18.0% | -63% | 0.883 | 0.823 |

SPY buy and hold makes Sortino 0.902 and QQQ 0.901 on the same window. The share of configurations above SPY's Sortino is 6.7% in T1, 0% in T2, 66.7% in T3, 25% in T4 and 31.2% in T5: T3 is the only family where most configurations beat the index, and T1, the largest, has a median of 0.746 and a worst of 0.289. The top of the search:

| # | configuration | family | Sortino | Sharpe | CAGR | MDD |
|---:|---|---|---|---|---|---|
| 1 | t3d_ext_d_k2 | t3 | 1.121 | 0.716 | 26.5% | -61% |
| 2 | thr_smabuf_5 | t3 | 1.084 | 0.695 | 26.3% | -60% |
| 3 | thr_smabuf_3 | t3 | 1.083 | 0.693 | 26.1% | -68% |
| 4 | thr_hyst_5on | t3 | 1.060 | 0.676 | 24.9% | -71% |
| 5 | thr_ar1buf_0.05 | t3 | 1.044 | 0.664 | 24.2% | -64% |
| 6 | t3d_ext_b_k2 | t3 | 1.035 | 0.660 | 24.2% | -75% |
| 7 | thr_smabuf_2 | t3 | 1.015 | 0.646 | 23.6% | -69% |
| 8 | post_stated | t3 | 1.010 | 0.641 | 23.8% | -78% |
| 9 | t3d_ext_e_k2 | t3 | 1.005 | 0.641 | 23.3% | -65% |
| 10 | t5c_multi4_idm25 | t5 | 0.990 | 0.601 | 18.0% | -63% |

Nine of the top ten are T3: the family wins, as the post says. But the top of a list this size is a close race: the winner of the post is sixth, and the first five differ from it by 0.01 to 0.09 of Sortino. The anchors:

| rule | id | rank (Sortino) | Sortino | Sharpe | CAGR | MDD |
|---|---|---:|---|---|---|---|
| winner | t3d_ext_b_k2 | 6 | 1.035 | 0.660 | 24.2% | -75% |
| canonical | t3d_k2 | 11 | 0.989 | 0.629 | 22.7% | -72% |
| t1c | t1_QLD_ZROZ_sma200 | 90 | 0.860 | 0.534 | 17.7% | -66% |
| post_stated | post_stated | 8 | 1.010 | 0.641 | 23.8% | -78% |
| SPY buy and hold | SPYSIM | — | 0.902 | 0.479 | 10.7% | -55% |
| QQQ buy and hold | QQQSIM | — | 0.901 | 0.512 | 13.8% | -83% |

![Sortino by family](assets/fig03-sortino-by-family.png)

### Indicators on QQQ or on QLD?

A commenter asked which series the post's signals read. The legacy read the fund (QLD); an investor can read the index (QQQ). Same window, delay 0, no cost, so only the source changes:

| family | mean Sortino, fund signal | mean Sortino, underlying signal | mean gap | median gap |
|---|---|---|---|---|
| T1 one fund | 0.813 | 0.849 | +0.036 | +0.026 |
| T2 HFEA basket | 0.858 | 0.960 | +0.103 | +0.118 |
| T3 composite signal | 1.114 | 1.072 | -0.041 | -0.059 |
| T4 cross-sectional | 1.006 | 1.046 | +0.040 | -0.003 |
| T5 vol target | 0.908 | 1.008 | +0.100 | +0.095 |

The winner goes from 1.309 on the fund's signal to 1.122 on the underlying's, both on the legacy window. Across configurations the Sortinos of the two sources have a Spearman of 0.841 and a mean gap of +0.033, so the ordering is mostly kept: but the family that wins is the one that loses most from the change (T3 is the only family with a negative mean gap) while T2 and T5 gain about 0.10. Moving the underlying-signal winner to the `main` window changes it again, and the delay and the cost do the rest (Sortino of the winner, `main` window): 1.023 with no delay and no cost, 1.059 with one session of delay and no cost (the delay helps here), 1.035 with the 5 bps. So the 1.122 to 1.035 step is mostly the window (−0.098, 1987-2026 against 1986-April 2026 plus the different sessions), not the timing: the delay adds 0.036 and the cost takes 0.023.

![Signal source, fund against underlying](assets/fig05-signal-source.png)

## Is the winner overfit?

| measure | value | reference |
|---|---|---|
| PBO (CSCV, 16 blocks, 366 columns) | 0.271 | post 0.18 (no source in the legacy for the winner's grid) |
| PBO, iteration 022 (12 configurations, 10 blocks, legacy pass) | 0.464 | legacy 0.421 (post 0.18, no legacy source) |
| median logit | 1.92 | below 0: the in-sample winner is below the median out of sample |
| Spearman of the Sharpe, era 1 against era 2 | 0.330 | 1987-1999 against 2000-2026 |
| winner's rank by Sharpe, era 1 / era 2 | 2 / 34 | of 366 |

PBO is below 0.5 over 12,870 splits, so the best in-sample configuration usually stays above the median out of sample, and H4 passes; the post's 0.18 has no source in the legacy report for the winner's grid (its only 0.18 is the 4-configuration T5d iteration), the legacy's own PBO for the 12 configurations of iteration 022 is 0.421, and the same 12 on the legacy pass here give 0.464. The eras tell the commenter's point: the winner's Sortino is 1.428 in 1987-1999 and 0.824 in 2000-2026, against SPY's 1.349 and 0.710 and QQQ's 1.577 and 0.615. The edge over SPY is there in both eras (+0.08 and +0.11) but over QQQ it is negative in the first and positive in the second (−0.15 and +0.21); the rank of the winner by Sharpe goes from 2 to 34. The edge is not only the dot-com crash (the commenter named 2000 and 2008), and it is not constant.

![PBO logits](assets/fig06-pbo-logits.png)

## The deflated Sharpe at an honest n

| n | trials | DSR p-value |
|---|---|---|
| n_hunt | 503 | 0.0603 |
| post_426 | 426 | 0.0546 |
| n_trials | 732 | 0.0746 |
| n_rebuilt | 366 | 0.0496 |
| n_family | 1,609,155 | 0.6318 |

The post's p of 0.04 does not reproduce with the post's own n (0.0546 here, on the `main` winner). The bar of 0.05 is passed only at the 366 distinct configurations rebuilt here (0.0496), and at the 503 the author ran it is 0.0603. These p-values are of the raw daily returns, which is also what `run_gates` reads (it takes an equity curve): the registered metric of `meta.yaml` is the Sharpe in excess of `CASHX` (0.660 against 0.734 raw), and on it the p-values are 0.137 (503), 0.126 (426), 0.162 (732), 0.117 (366) and 0.787 (family): H5 fails on both readings and the post's 0.04 is not reproduced on either. The author picked the winner after seeing the whole sample, so any of these is a floor of the true deflation. At the n of the family the gate fails (p 0.632 for the winner, 0.703 for the canonical, 0.866 for T1c). The five gates:

| series | PBO | DSR (family n) | walk-forward | bootstrap | cost stress | all five |
|---|---|---|---|---|---|---|
| winner | pass | 0.632 fail | 8/8 pass | 0.28 pass | pass | no |
| canonical | pass | 0.703 fail | 8/8 pass | 0.22 pass | pass | no |
| t1c | pass | 0.866 fail | 8/8 pass | 0.14 pass | pass | no |

The expected power of the gates at that n is 0.0. The two monitoring checks of the toolkit are negative: the last 12 months are −8.3% and the last 3 months −21.9% for the winner.

## Relative equity, against SPY and against QQQ

| rule | % days above SPY | % days above QQQ | Sortino edge vs SPY | vs QQQ | windows 10y > SPY | windows 15y > SPY | windows 20y > SPY | windows 10y > QQQ | windows 20y > QQQ |
|---|---|---|---|---|---|---|---|---|---|
| winner | 94.997% | 97.75% | +0.133 | +0.134 | 100% | 100% | 100% | 100% | 100% |
| canonical | 89.49% | 89.15% | +0.087 | +0.088 | 100% | 100% | 100% | 100% | 100% |
| t1c | 76.23% | 69.85% | -0.042 | -0.041 | 96% | 100% | 100% | 70% | 94% |
| post_stated | 83.41% | 81.07% | +0.107 | +0.108 | 97% | 100% | 100% | 99% | 100% |

Monthly entries, ratio of the winner's final value to the index's over the window (post column: the post's own table):

| horizon | post | vs SPY | windows | worst ratio | vs QQQ | worst ratio vs QQQ |
|---|---|---|---:|---|---|---|
| 3 years | 88.6% | 83.9% | 441 | 0.50 | 84.6% | 0.64 |
| 5 years | 96.5% | 95.9% | 417 | 0.62 | 93.8% | 0.85 |
| 10 years | 100.0% | 100.0% | 357 | 1.23 | 100.0% | 1.06 |
| 15 years | 100.0% | 100.0% | 297 | 1.66 | 100.0% | 2.07 |
| 20 years | 100.0% | 100.0% | 237 | 2.88 | 100.0% | 2.87 |

The long-window claim stands: 100% of the 357, 297 and 237 windows of 10, 15 and 20 years end above SPY and above QQQ, with a worst ratio of 1.23, 1.66 and 2.88 against SPY (1.06 over 10 years against QQQ). The 10-year telltale of `foundation/002` is 1.0 (median ratio 3.88, 10th percentile 2.06, worst 1.11). The share-of-days claim is where the post overstates: 94.997% against 99.86%, missing the 95% bar by 0.003 points (H6 fails), and the short horizons are weaker (83.9% over 3 years, with a worst ratio of 0.50). Against the benchmark the comments asked for, the winner's Sortino edge is +0.134, the same as against SPY (+0.133), because QQQ and SPY have the same Sortino here (0.901 and 0.902); QQQ is harder in CAGR, in the 5- and 10-year windows and in the first era, but not in the share of days (97.75% above QQQ against 95.00% above SPY) or in the Sortino over the whole window. The worst 1.23 ratio comes from the monthly entries and the worst 1.11 from the daily telltale. T1c, the post's simplest rule, keeps 100% of the 15- and 20-year windows above SPY but fails on the share of days (76.23%), on the 10-year windows (96%) and on the Sortino edge (−0.042).

![Winner relative to SPY](assets/fig02-relative-to-spy.png)

![Rolling windows, share above the index](assets/fig04-rolling-win-share.png)

![Telltale, 10-year windows](assets/fig08-telltale.png)

## Tax

Winner, SPY and QQQ taxed alike and liquidated at the end, US$ 10,000 start:

| regime | series | CAGR gross | CAGR net | CAGR liquidated | Sortino (net) | tax paid (x initial) | final liquidated (x) |
|---|---|---|---|---|---|---|---|
| none | winner | 24.2% | 24.2% | 24.2% | 1.035 | 0.0 | 5550 |
| none | SPY | 10.7% | 10.7% | 10.7% | 0.903 | 0.0 | 57 |
| none | QQQ | 13.8% | 13.8% | 13.8% | 0.901 | 0.0 | 171 |
| m2 | winner | 24.2% | 21.1% | 21.1% | 0.943 | 389.9 | 2002 |
| m2 | SPY | 10.7% | 9.2% | 9.2% | 0.792 | 5.3 | 33 |
| m2 | QQQ | 13.8% | 12.0% | 12.0% | 0.806 | 14.7 | 89 |
| br | winner | 24.2% | 21.7% | 21.6% | 0.959 | 458.5 | 2337 |
| br | SPY | 10.7% | 10.7% | 10.3% | 0.903 | 0.0 | 49 |
| br | QQQ | 13.8% | 13.8% | 13.4% | 0.901 | 0.0 | 145 |

The edge survives tax in both regimes (H8 passes): under `m2` the winner's Sortino is 0.943 against 0.792 for SPY (+0.151; the post said 0.226 with a net Sortino of 1.183 and a CAGR near 24%), and under `br` the liquidated CAGR is 21.6% against 10.3% and 13.4%. The tax paid is 389.9 times the initial capital under `m2` and 458.5 times under `br` (about US$ 3.9 million and US$ 4.6 million on US$ 10,000); the tax takes 3.2 points of CAGR under `m2` and 2.7 under `br` (CAGR gross minus liquidated), which is more than the 1.6 to 1.7 the 3x SPY rotation paid in study `trend-sleeve/009`, because this rule turns over 13.1 times its capital a year in traded value (about 6.5 switches), against about 1.5 for the 3x SPY rotation. The US rates the commenters asked about (20 to 30%, short against long term) are in `trend-sleeve/009` for the 3x SPY rotation; they were not re-run for this winner. `m2` in the tool marks to market every ticker held, the legacy's M2; the M1 regime of the legacy is not in the tool and was not run.

![Tax tracks](assets/fig07-tax-tracks.png)

## Cohorts: what the entry date does

Five-year CAGR from the post's eight entry dates, winner against SPY:

| entry | post strategy | post SPY | main strategy | main SPY | beats (main) | legacy strategy | legacy SPY |
|---|---|---|---|---|---|---|---|
| 1987-08-25 | 24.7% | 7.6% | 5.1% | 7.6% | no | 23.1% | 7.6% |
| 2000-03-24 | -1.6% | -3.7% | -14.1% | -3.7% | no | -1.8% | -3.7% |
| 2007-10-09 | 16.7% | 0.6% | 5.2% | 0.6% | yes | 13.5% | 0.6% |
| 2020-02-19 | 21.6% | 14.5% | 35.3% | 14.5% | yes | 21.4% | 14.5% |
| 2021-12-27 | 8.2% | 11.3% | 7.9% | 10.5% | no | 9.2% | 11.5% |
| 2003-03-11 | 9.3% | 12.6% | 17.0% | 12.6% | yes | 13.1% | 12.6% |
| 2009-03-09 | 33.5% | 25.3% | 30.7% | 25.3% | yes | 34.6% | 25.3% |
| 2022-10-12 | 41.9% | 23.4% | 31.1% | 20.5% | yes | 42.0% | 23.6% |

The `main` winner beats SPY from 5 of the 8 dates (bar 6: H10 fails); the legacy pass beats it from 7. The two worst entries are the dot-com top (−14.1% against −3.7%) and the first one (5.1% against 7.6%), exactly where the legacy pass (−1.8% and 23.1%) says the fund signal would have helped. Two cohorts cannot hold five years inside the store (2021-12-27 holds 4.92 years, 2022-10-12 holds 4.13): the CAGR is taken to the last session, a rule added at the run and not in the pre-registration (see Caveats).

## Robustness

| configuration | base Sortino | cost 2x | cost 3x | same close | 2 sessions | era 1 | era 2 | traded a year (x) |
|---|---|---|---|---|---|---|---|---|
| t3d_ext_b_k2 | 1.035 | 1.012 | 0.989 | 0.999 | 0.965 | 1.428 | 0.824 | 13.1 |
| t3d_k2 | 0.989 | 0.961 | 0.933 | 0.984 | 0.942 | 1.235 | 0.859 | 15.9 |
| t1_QLD_ZROZ_sma200 | 0.860 | 0.836 | 0.811 | 0.879 | 0.834 | 1.163 | 0.696 | 13.3 |
| post_stated | 1.010 | 1.006 | 1.001 | 0.978 | 0.971 | 1.337 | 0.835 | 2.4 |
| t1_QLD_ZROZ_ema100 | 0.966 | 0.917 | 0.868 | 0.970 | 0.980 | 1.369 | 0.751 | 24.9 |
| t2c_tqqq55_tmf45_full_off | 0.885 | 0.848 | 0.811 | 0.895 | 0.833 | 1.001 | 0.824 | 16.5 |
| t3d_ext_d_k2 | 1.121 | 1.091 | 1.061 | 1.086 | 1.030 | 1.280 | 1.038 | 16.2 |
| t4b_clenow_top3 | 0.949 | 0.907 | 0.865 | 1.029 | 0.918 | 1.191 | 0.824 | 16.4 |
| t5c_multi4_idm25 | 0.990 | 0.965 | 0.939 | 0.982 | 0.983 | 0.991 | 0.989 | 10.4 |
| SPY buy and hold | 0.902 | — | — | — | — | 1.349 | 0.710 | — |
| QQQ buy and hold | 0.901 | — | — | — | — | 1.577 | 0.615 | — |

The winner is not fragile to cost or to delay: at 3 times the cost the Sortino is 0.989 and at two sessions of delay 0.965, still above SPY's and QQQ's 0.90. The anchor that loses least to cost is the one that trades least (`post_stated`, 2.4 times its capital a year: 1.010 to 1.001 at 3 times the cost, against 1.035 to 0.989 for the winner); delay is another matter (two sessions take 0.039 off `post_stated` and 0.026 off T1c). Every anchor is below its own legacy-pass number: the fund-signal pass gave the winner 1.309. T5 `t5c_multi4_idm25` is the flattest across eras (0.991 and 0.989); of the family bests only `t1_QLD_ZROZ_ema100` stays above SPY's Sortino in both eras (1.369 and 0.751 against 1.349 and 0.710); `t3d_ext_d_k2` has the best second era (1.038) but 1.280 in the first, below SPY's 1.349.

## What changed vs the original post

| | Post #50 | Here | Why |
|---|---|---|---|
| Signal source | "on the QQQ underlying" in the prose; the code reads the leveraged fund itself (QLD), and a 40% volatility cap | the underlying index in the `main` pass; the fund in the `legacy` pass | a signal on the index can be traded; on the legacy window the winner goes from 1.309 to 1.122 with only the source changed |
| Execution and cost | same close, no cost in the code; "T+1 execution at month-end" in the prose | decide at the close, trade at t+1, 5 bps a side | D+0 is not tradeable; the delay and the cost move the winner by +0.036 and −0.023 on the `main` window (the window itself −0.098) |
| n of the deflated Sharpe | 426 | 503 (counted here from the legacy report: 434 distinct plus 69 SOXL sweep combinations), 732, 366 and the family's 1,609,155 | the post's own n gives 0.0546 here, not 0.04 |
| PBO | 0.18 (the legacy's own PBO for the 12-configuration grid is 0.421) | the whole matrix of 366 columns, 0.271 (the 12 configurations, legacy pass: 0.464) | the post's figure has no source for the winner's grid; the whole search is the honest one |
| Metric of the winner | Sortino chosen after the Sharpe ranking | Sortino and Sharpe both reported; the winner ranks 6 by Sortino | the choice of the metric is a degree of freedom; both are in the tables |
| The rule | a vote of 2 of 4 signals (SMA250 and SMA100 "with 5% buffer", vol below 40%, AR(1) above 0), "T+1 at month-end"; the code has no band and runs daily | the code's rule (`t3d_ext_b_k2`) and the rule the prose states (banded, monthly): `post_stated`, 1.010 and 2.4 turns of capital a year | the code and the prose describe two different rules; the stated one trades a fifth as much and is 0.026 below the winner |
| T4 pool | QLD, TQQQ, UPRO and SSO in the prose | UPRO, QLD, UGL and TMF as the code does | the code's pool is the one that produced the numbers |
| Threshold sweep | SMA buffer 0, 2.5, 5 and 7.5% | 0.5 to 5% as the code does (11 variants) | same |
| T1 exit asset | GLD among the six off assets | TMF in the grid as the code does | same |
| Walk-forward | 7 of 8 | 8 of 8 (winner, canonical and T1c) | different windows and rule |
| `half_off` in T2 | ambiguous in the prose | 100% TMF (what the legacy code does) | the reading of the code, not of the prose |
| EWMAC scalar | a bug in the legacy | the toolkit's `signals.trend.ewmac` with the scalar of Carver | the legacy's T5 best (ERC multi-asset 4, 30% volatility target) does not reproduce: 0.920 against 1.1399 |
| SOXL, UGL, EDV | SOXL and UGL series and an EDV series | `SOXL*` and `UGL` proxies of the store; EDV, HMM, carry and the SOXL sweeps not rebuilt (138 in the ledger) | SOXL* behaves like the TQQQ columns; UGL's expense ratio is 1% in the store against the legacy's 3%; no EDV in the store |
| Tax | M2 (15% marked to market, carried loss), US 20 to 30% asked about in the comments | `m2` and `br` for the winner and the comparators, liquidated; the US rates are in `trend-sleeve/009` | the same tax and liquidation for the comparators |
| Window | 1986-2026 plus a synthetic backfill to 1969 for cross-checks | 1986/1987 to 2026 | the store's simulated series that all five families need start there |
| Final ratio against SPY | 256x | 539x on the legacy pass | not explained |
| Cohorts | 6 of 8 | 5 of 8 (`main`), 7 of 8 (`legacy`) | the tradeable rule loses the 1987 and 2000 entries |
| Share of days above SPY | 99.86% | 94.997% (`main`) and 100.00% (`legacy`) | on the fund's own signal at the same close the winner is above SPY on every day after the warm-up; on the tradeable rule it is not |

The commenters' four points: the QQQ benchmark is H7 and the table above (edge +0.134, 100% of the long windows); "QQQ or QLD" is the signal-source section (the winner loses 0.19 in Sortino by reading the index); the US 20 or 30% tax is `trend-sleeve/009`; and "a lot of your outperformance comes from the crashes around which the strategy was designed (2000, 2008)" is the era split (the winner's edge over SPY is in both eras, over QQQ only in the second).

## Conclusion / what I'd run

Of the post's claims, the order of the families, the position of the winner near the top, the PBO, the 10-, 15- and 20-year windows, the edge against QQQ and the edge after tax survive a rule that can be traded. The headline numbers do not: the Sortino falls from 1.31 to 1.04 and the CAGR from 30.3% to 24.2% when the signal is read on the index, decided at the close and traded the next session with a cost; the deflated Sharpe of the raw returns is 0.0603 at the author's own n and 0.632 at the n of the family (0.137 and 0.787 on the registered excess metric); the share of days above SPY is 94.997% against the 99.86% reported; and the drawdown is −74.9%. If I ran a rotation like this, I would take the family and not the configuration: the five best are within 0.08 of Sortino of each other, a vote of K with a buffer or a hysteresis is as good as the winner and the rule the post states in words turns over its capital 2.4 times a year instead of 13.1 for 0.026 less Sortino, so it would be the one to run, sized by its −78% drawdown (−75% for the winner) and not by the CAGR. This study recommends no fund; QLD, TQQQ, UPRO, SSO, ZROZ, TMF and the others are simulated history or comparators and no due diligence was read for them.

## Caveats

- **Funds are historical series, no due diligence.** QLD, TQQQ, UPRO, SSO, SOXL*, UGL, ZROZ, TLT, TMF, IEF, BIL and VXX are inputs and comparators, not recommendations or holdings: no due diligence was read for them.
- **Proxies.** `SOXL*` is a proxy that behaves like the TQQQ columns; the store's UGL carries a 1% expense ratio against the legacy's 3%. Before each fund's launch the series are simulated by the store.
- **Not rebuilt.** EDV (64 configurations), the HMM (1), the carry variant (4) and the SOXL sweeps (69) are one ledger row of 138; the store has no EDV and no QQQ dividend yield, the HMM package is not installed and the legacy labels looked ahead. The ledger counts them.
- **VXX.** The VIX-managed T3b (`t3b_vix_managed`, Sortino 0.938, rank 33 of 366) has no VXX before 2009-01-30, so it sits entirely in ZROZ for the first 57.7% of the `main` window's days (before 2010-02); afterwards the decay of VXX keeps its weight at or above 0.99 on most days, so it behaves like the plain rule.
- **Ties.** T4 QLD and SOXL* tie in the `main` pass because the proxy tracks the same series.
- **Tax.** `m2` marks every ticker held to market, the legacy's M2; M1 is not in the tool and was not run; the tax is paid in January in the simulator; the US rates were not re-run for this winner (see `trend-sleeve/009`).
- **Added after the pre-registration.** The cohort CAGR is truncated to the last session for the two entry dates that cannot hold five years (2021-12-27 with 4.92 years, 2022-10-12 with 4.13); neither a hypothesis nor a bar changed.
- **A third pass and a 366-trial DSR, added after the registration.** The signal-source section (and figure 5) runs the 366 configurations a third time, with the signal on the underlying, no delay and no cost, on the legacy window; `meta.yaml` registers only `main` and `legacy`. The `path` of the winner (the delay, cost and window steps) is a separate run of the winner alone on the `main` window, at delay 0 and 1 without cost and at delay 1 with the cost. The third pass re-runs configurations already counted, so it adds nothing to n_trials (732), like the other robustness runs; counted as a third rule set it would make n = 1,098, which only raises the DSR p above its value at 732 (0.0746), so no verdict changes. The DSR at n = 366 is a fifth reading added to the four registered for H5 (n_hunt, 426, n_trials, family).
- **Deflated Sharpe metric.** `meta.yaml` registers the Sharpe in excess of `CASHX` as the gates' metric, but the run's DSR (`run_gates` included, which reads an equity curve) uses the raw daily returns; the excess reading was added to `summary.json` after the validation round and is reported next to it. H5 fails and H9 fails on both.
- **Text typos in `meta.yaml`.** The meta says `ar1(px, 31)`; the implementation is the legacy's 30 returns, 29 pairs (`ar1(px, 29)`), checked in `tests/`: the text of the meta is the typo. H4 also says the post's PBO 0.18 was "computed per tier of 12 configurations": the legacy report has no such figure for the winner's grid (its PBO for the 12 configurations of iteration 022 is 0.421, its only 0.18 is the 4-configuration T5d iteration), so that description has no source. The titles of H3 ("winner of the search") and H4 ("The search is overfit") read stronger than their bars (top 10%; PBO below 0.5): the bars are what was tested.
- **H6 fails by 0.003 points.** 94.997% against the 95% bar; the bar is reported as failed.
- **Not explained.** The final ratio against SPY (539x here, 256x in the post) and the T5 best of the post are not reproduced; the candidates are the window and the base of the ratio, none tested.
- **One history.** One path since 1987, simulated before the funds existed; the −75% drawdown is the model's; the last 12 months are −8.3% for the winner.
- **The winner was picked after the whole sample** by the author and again here by the anchors, so every p-value is a floor of the true deflation.

## Reproduce

```sh
uv run python studies/trend-sleeve/010-letf-rotation-hunt/src/run.py    # about 20 seconds, writes results/ and assets/
uv run pytest studies/trend-sleeve/010-letf-rotation-hunt/tests
```

## References

- Post #50: https://www.reddit.com/r/LETFs/comments/1t7q8or/40year_letf_rotation_backtest_5_strategy_families/ (the legacy repository's report of the hunt and its 426 configurations).
- Bailey, D., Lopez de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5).
- Bailey, D., Borwein, J., Lopez de Prado, M., Zhu, Q. (2017). The probability of backtest overfitting. *Journal of Computational Finance* 20(4).
- Carver, R. (2015). *Systematic Trading*; Clenow, A. (2015). *Stocks on the Move*; Lopez de Prado, M. (2016). Building diversified portfolios that outperform out of sample (HRP). *Journal of Portfolio Management* 42(4).
- Brazil, Law 14,754/2023, art. 9 (capital gains of offshore investments, 15%, loss carried forward).
- Studies `trend-sleeve/008-lrs-sweep-and-overfit`, `trend-sleeve/009-lrs-fees-and-taxes`, `foundation/002-relative-equity-vs-benchmark`.

<!-- validation: keep-draft. Two Opus rounds (fixes ff6b71f and 11cb8dd). Round 1: the DSR ran on raw returns, not the registered excess metric; the 1.122 to 1.035 step was mostly the window; several prose claims unsupported. Round 2: eight text errors (DSR wording, PBO 0.18 source, volatility-target wording, rounding, a misquoted comment, two undeclared additions), all applied after round 2 and not re-validated. Run, tests, numbers, pre-registration and ledger checked clean in both rounds. Publish only after one more read of the changed lines. -->
