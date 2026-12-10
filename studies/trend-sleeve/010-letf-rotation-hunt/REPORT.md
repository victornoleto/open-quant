---
title: "Five leveraged-ETF rotation families in one search: the winner of the post stays near the top and is not overfit by PBO, but the deflated Sharpe fails at the honest n, the 95% relative-equity bar misses by 0.003 points, and QQQ is a harder benchmark than SPY"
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

# Five leveraged-ETF rotation families in one search: the winner of the post stays near the top and is not overfit by PBO, but the deflated Sharpe fails at the honest n, the 95% relative-equity bar misses by 0.003 points, and QQQ is a harder benchmark than SPY

**TL;DR**

- **The legacy reproduces; the post's headline does not survive a tradeable rule.** On the legacy's own terms (signals read on the leveraged fund, same close, no cost, 1986 to April 2026) the post's winner (a vote of 2 of 4 signals, QLD in, ZROZ out) makes Sortino 1.309 (post 1.325), Sharpe without a risk-free rate 0.909 (0.919) and CAGR 30.33% (31.08%): H1 passes. Read on the underlying index, decided at the close and traded the next session with 5 bps a side (the `main` pass, 1987-2026), the same rule makes Sortino 1.035, Sharpe 0.660 and CAGR 24.2%, with a drawdown of −74.9%.
- **The family is the best, and the winner is near the top, but the winner is not the best configuration.** T3 (composite signals) beats every other family by at least 0.131 of Sortino (H2 passes); the post's winner ranks 6 of 366 (H3 passes), behind a volatility-below-30% variant (1.121) and four threshold-sweep variants; the rule the post states in words ranks 8 (1.010) and trades 2.4 times a year against 13.1 for the winner.
- **The search is not overfit by PBO, and the deflated Sharpe sits on the line.** PBO 0.271 over the whole matrix of 366 columns (H4 passes; the post's 0.18 was per tier of 12). The deflated Sharpe p is 0.0603 at the 503 configurations the author ran (bar 0.05: H5 fails), 0.0546 at the post's 426, and 0.632 at the n of the family, where the five-gate check fails (H9). Expected power at that n is about 0.
- **Relative equity holds in the long windows and misses the bar by a hair.** The winner is above SPY on 94.997% of days after the first 252 sessions (bar 95%: H6 fails by 0.003 points; the post said 99.86%), above SPY in 100% of the rolling 10-, 15- and 20-year windows and above QQQ in 100% of them too. The Sortino edge over QQQ is +0.134 (bar 0.10: H7 passes).
- **Tax and cohorts.** Taxed 15% a year marked to market the winner keeps +0.151 of Sortino over SPY (H8 passes) and, in reais under Law 14,754, 21.6% a year liquidated against 10.3% for SPY and 13.4% for QQQ. It beats SPY on the 5-year CAGR from 5 of the post's 8 entry dates (bar 6: H10 fails); the legacy pass beats it from 7. The last 12 months of the store are −8.3% for the winner.

## Why

Post #50 (2026-05-09) is the author's second large post: a 40-year hunt over five leveraged-ETF rotation families built in the legacy repository (426 configurations in the title), with a winner that "clears every gate", a deflated Sharpe p of 0.04, "above SPY on 99.86% of days" and "100% of the rolling 10, 15 and 20 year windows", and an edge that "survives tax". Readers asked four things: whether the benchmark should be QQQ and not SPY; whether the indicators are read on QQQ or on QLD; what the US 20 or 30% tax does; and whether the edge is just the drops the 200-day average was built for. This study rebuilds the five families as one search on one engine, with a cost and a decision one session before the trade, reproduces the legacy numbers first on a second pass, counts every configuration, and applies the relative-equity lens of `foundation/002` against SPY and against QQQ.

## Data & method

- **Data.** `oq_data.store` through `load_prices` (total return): the simulated series of the store for the underlyings and funds (`SPYSIM`, `QQQSIM`, `QLD`, `TQQQ`, `UPRO`, `SSO`, `SOXL*` as a proxy, `UGL` as a proxy, `ZROZ`, `TLT`, `TMF`, `IEF`, `BIL`, `CASHX`) and `VXX` from 2009-01-30 for the volatility-managed T3b. VXX was synced from Tiingo before the pre-registration (4,493 rows; the run reads it up to 2026-11-27). The `main` window is 1987-03-11 to 2026-11-27 (10,006 sessions); the `legacy` window is 1986-01-02 to 2026-04-30 (10,160 sessions), the post's.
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
| H5 | DSR p below 0.05 at n = n_hunt (503) | 0.0603 (426: 0.0546; 732: 0.0746; 366: 0.0496; family: 0.632) | fails |
| H6 | Above SPY on at least 95% of days after 252 sessions; ratio above 1 in 100% of rolling 10, 15, 20-year windows | 94.997%; 100%, 100%, 100%; telltale p>1 = 1.0 | fails (by 0.003 points) |
| H7 | Sortino edge over QQQ at least 0.10 | +0.134 (1.035 against 0.901) | passes |
| H8 | `m2` Sortino edge over taxed SPY at least 0.10; `br` liquidated CAGR above SPY's and QQQ's | +0.151; 21.6% against 10.3% and 13.4% | passes |
| H9 | Five gates with the family's n | DSR fails (p 0.632); PBO, walk-forward, bootstrap, cost stress pass; power 0.0 | fails |
| H10 | Beats SPY on the 5-year CAGR from at least 6 of 8 entry dates | 5 of 8 (legacy pass: 7) | fails |

H1, H2, H3, H4, H7 and H8 pass; H5, H6, H9 and H10 fail. A failed bar is reported, not moved.

## Parity with the post (legacy pass)

| rule | Sortino | post | Sharpe no rf | post Sharpe | CAGR | % days > SPY | final / SPY |
|---|---|---|---|---|---|---|---|
| T3 winner (T3d-ext b) | 1.309 | 1.325 | 0.909 | 0.919 | 30.3% | 100.00% | 539x |
| T1c (QLD / ZROZ SMA200) | 1.070 | 1.07 | 0.754 | 0.752 | 23.3% | 100.00% | 58x |
| T3d K2 (SMA200/50) | 1.195 | 1.222 | 0.836 | — | 26.9% | 100.00% | 186x |
| SPY buy and hold | 0.959 | 0.958 | 0.683 | 0.682 | 11.5% | — | 1x |

The winner, T1c and SPY reproduce inside the bars; the T1c drawdown is −75.1% (post −75%) and the winner's −63.4%. The final ratio against SPY is 539 times here against the post's 256 times: not explained (the window and the starting base are the candidates; none tested). The post's T2c 55/45 gives Sortino 0.922 and Sharpe 0.648 (post 0.92 and 0.653); T4b gives 1.211 and 0.844 (post Sharpe 0.823). The post's best T5, the ERC multi-asset 4 with a 30-day sigma, does not reproduce: 0.920 and 0.653 here against 1.1399 and 0.799 in the post (the best T5 on this pass is `t5c_multi4_idm25` at 0.966). The PBO of the post's iteration 022 (12 configurations) on the legacy pass is 0.464 against the post's 0.18.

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

The winner goes from 1.309 on the fund's signal to 1.122 on the underlying's. Across configurations the Sortinos of the two sources have a Spearman of 0.841 and a mean gap of +0.033, so the ordering is mostly kept: but the family that wins is the one that loses most from the change (T3 is the only family with a negative mean gap) while T2 and T5 gain about 0.10. The delay of one session and the 5 bps then take the winner from 1.122 to 1.035. In other words the source of the signal costs the winner 0.19 and the tradeable timing another 0.09.

![Signal source, fund against underlying](assets/fig05-signal-source.png)

## Is the winner overfit?

| measure | value | reference |
|---|---|---|
| PBO (CSCV, 16 blocks, 366 columns) | 0.271 | post 0.18 (12 configurations) |
| PBO, iteration 022 (12 configurations, 10 blocks, legacy pass) | 0.464 | post 0.18 |
| median logit | 1.92 | below 0: the in-sample winner is below the median out of sample |
| Spearman of the Sharpe, era 1 against era 2 | 0.330 | 1987-2000 against 2000-2026 |
| winner's rank by Sharpe, era 1 / era 2 | 2 / 34 | of 366 |

PBO is below 0.5 over 12,870 splits, so the best in-sample configuration usually stays above the median out of sample, and H4 passes; the post's 0.18 came from a different, smaller question (12 configurations of one tier) and the same 12 on the legacy pass give 0.464. The eras tell the commenter's point: the winner's Sortino is 1.428 in 1987-2000 and 0.824 in 2000-2026, against SPY's 1.349 and 0.710 and QQQ's 1.577 and 0.615. The edge over SPY is there in both eras (+0.08 and +0.11) but over QQQ it is negative in the first and positive in the second (−0.15 and +0.21); the rank of the winner by Sharpe goes from 2 to 34. The edge is not only the dot-com crash, and it is not constant.

![PBO logits](assets/fig06-pbo-logits.png)

## The deflated Sharpe at an honest n

| n | trials | DSR p-value |
|---|---|---|
| n_hunt | 503 | 0.0603 |
| post_426 | 426 | 0.0546 |
| n_trials | 732 | 0.0746 |
| n_rebuilt | 366 | 0.0496 |
| n_family | 1,609,155 | 0.6318 |

The post's p of 0.04 does not reproduce with the post's own n (0.0546 here, on the `main` winner). The bar of 0.05 is passed only at the 366 distinct configurations rebuilt here, and at the 503 the author ran it is 0.0603. The author picked the winner after seeing the whole sample, so any of these is a floor of the true deflation. At the n of the family the gate fails (p 0.632 for the winner, 0.703 for the canonical, 0.866 for T1c). The five gates:

| series | PBO | DSR (family n) | walk-forward | bootstrap | cost stress | all five |
|---|---|---|---|---|---|---|
| winner | pass | 0.632 fail | 8/8 pass | 0.28 pass | pass | no |
| canonical | pass | 0.703 fail | 8/8 pass | 0.22 pass | pass | no |
| t1c | pass | 0.866 fail | 8/8 pass | 0.14 pass | pass | no |

The expected power of the gates at that n is 0.0. The two monitoring checks of the toolkit are negative: the last 12 months are −8.3% and the last 3 months −21.9% for the winner.

## Relative equity, against SPY and against QQQ

| rule | % days above SPY | % days above QQQ | Sortino edge vs SPY | vs QQQ | windows 10y > SPY | windows 15y > SPY | windows 20y > SPY | windows 10y > QQQ | windows 20y > QQQ |
|---|---|---|---|---|---|---|---|---|---|
| winner | 95.00% | 97.75% | +0.133 | +0.134 | 100% | 100% | 100% | 100% | 100% |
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

The long-window claim stands: 100% of the 357, 297 and 237 windows of 10, 15 and 20 years end above SPY and above QQQ, with a worst ratio of 1.23, 1.66 and 2.88 against SPY (1.06 over 10 years against QQQ). The 10-year telltale of `foundation/002` is 1.0 (median ratio 3.88, 10th percentile 2.06, worst 1.11). The share-of-days claim is where the post overstates: 94.997% against 99.86%, missing the 95% bar by 0.003 points (H6 fails), and the short horizons are weaker (83.9% over 3 years, with a worst ratio of 0.50). Against the benchmark the comments asked for, the winner's Sortino edge is +0.134, the same as against SPY (+0.133), because QQQ and SPY have the same Sortino here (0.901 and 0.902); the QQQ comparison is harder in CAGR and in the first era, not in the Sortino over the whole window. T1c, the post's simplest rule, does not clear the bar on any of this (Sortino edge −0.042).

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

The edge survives tax in both regimes (H8 passes): under `m2` the winner's Sortino is 0.943 against 0.792 for SPY (+0.151; the post said 0.226 with a net Sortino of 1.183 and a CAGR near 24%), and under `br` the liquidated CAGR is 21.6% against 10.3% and 13.4%. The tax paid is 389.9 times the initial capital under `m2` and 458.5 times under `br` (about US$ 3.9 million and US$ 4.6 million on US$ 10,000); the tax takes 3.1 points of CAGR under `m2` and 2.6 under `br`, which is more than the 1.6 to 1.7 the 3x SPY rotation paid in study `trend-sleeve/009`, because this rule trades 13.1 times a year, not twice. The US rates the commenters asked about (20 to 30%, short against long term) are in `trend-sleeve/009` for the 3x SPY rotation; they were not re-run for this winner. `m2` in the tool marks to market every ticker held, the legacy's M2; the M1 regime of the legacy is not in the tool and was not run.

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

The winner is not fragile to cost or to delay: at 3 times the cost the Sortino is 0.989 and at two sessions of delay 0.965, still above SPY's and QQQ's 0.90. The anchor that loses least to timing is the one that trades least (`post_stated`, 2.4 times a year, 1.010 to 1.001 over 2 and 3 times the cost). Every anchor is below its own legacy-pass number: the fund-signal pass gave the winner 1.309. T5 `t5c_multi4_idm25` is the flattest across eras (0.991 and 0.989); `t3d_ext_d_k2` (1.280 and 1.038) is the one family-best that keeps the edge over SPY in both eras by the widest margin.

## What changed vs the original post

| | Post #50 | Here | Why |
|---|---|---|---|
| Signal source | the leveraged fund itself (QLD), 40% volatility cap on QQQ | the underlying index in the `main` pass; the fund in the `legacy` pass | a signal on the index can be traded; the winner goes from 1.309 to 1.122 with only the source changed |
| Execution and cost | same close, no cost | decide at the close, trade at t+1, 5 bps a side | D+0 is not tradeable; the delay and the cost take the winner from 1.122 to 1.035 |
| n of the deflated Sharpe | 426 | 503 (the author's own count), 732, 366, and the family's 1,609,155 | the post's own n gives 0.0546 here, not 0.04 |
| PBO | per tier of 12 configurations, 0.18 | the whole matrix of 366 columns, 0.271 (12 configurations, legacy pass: 0.464) | the post's question was smaller; the whole search is the honest one |
| Metric of the winner | Sortino chosen after the Sharpe ranking | Sortino and Sharpe both reported; the winner ranks 6 by Sortino | the choice of the metric is a degree of freedom; both are in the tables, and the gates use the Sharpe in excess of T-bills |
| The rule | a vote of 2 of 4 signals (SMA250, SMA100, vol below 40%, AR(1) above 0), no band, daily | the same, plus the rule the post states in words (banded, monthly): `post_stated`, 1.010 and 2.4 trades a year | the code and the prose of the post describe two different rules; the stated one trades a fifth as much and is 0.025 below the winner |
| `half_off` in T2 | ambiguous in the prose | 100% TMF (what the legacy code does) | the reading of the code, not of the prose |
| EWMAC scalar | a bug in the legacy | the toolkit's `signals.trend.ewmac` with the scalar of Carver | the legacy's T5 best (ERC multi-asset 4, 30-day sigma) does not reproduce: 0.920 against 1.1399 |
| SOXL, UGL, EDV | SOXL and UGL series and an EDV series | `SOXL*` and `UGL` proxies of the store; EDV, HMM, carry and the SOXL sweeps not rebuilt (138 in the ledger) | SOXL* behaves like the TQQQ columns; UGL's expense ratio is 1% in the store against the legacy's 3%; no EDV in the store |
| Tax | M2 (15% marked to market, carried loss), US 20 to 30% asked about in the comments | `m2` and `br` for the winner and the comparators, liquidated; the US rates are in `trend-sleeve/009` | the same tax and liquidation for the comparators |
| Window | 1970 for some series | 1986/1987 to 2026 | the store's simulated series that all five families need start there |
| Final ratio against SPY | 256x | 539x on the legacy pass | not explained |
| Share of days above SPY | 99.86% | 94.997% (`main`) and 100.00% (`legacy`) | on the fund's own signal at the same close the winner is above SPY on every day after the warm-up; on the tradeable rule it is not |

The commenters' four points: the QQQ benchmark is H7 and the table above (edge +0.134, 100% of the long windows); "QQQ or QLD" is the signal-source section (the winner loses 0.19 in Sortino by reading the index); the US 20 or 30% tax is `trend-sleeve/009`; and "the edge comes from the drops the SMA was designed for" is the era split (the winner's edge over SPY is in both eras, over QQQ only in the second).

## Conclusion / what I'd run

Of the post's claims, the order of the families, the position of the winner near the top, the PBO, the 10-, 15- and 20-year windows, the edge against QQQ and the edge after tax survive a rule that can be traded. The headline numbers do not: the Sortino falls from 1.31 to 1.04 and the CAGR from 30.3% to 24.2% when the signal is read on the index, decided at the close and traded the next session with a cost; the deflated Sharpe is 0.0603 at the author's own n and 0.632 at the n of the family; the share of days above SPY is 94.997% against the 99.86% reported; and the drawdown is −74.9%. If I ran a rotation like this, I would take the family and not the configuration: the five best are within 0.09 of Sortino of each other, a vote of K with a buffer or a hysteresis is as good as the winner and the rule the post states in words trades 2.4 times a year instead of 13.1 for 0.025 less Sortino, so it would be the one to run, sized by the −75% drawdown and not by the CAGR. This study recommends no fund; QLD, TQQQ, UPRO, SSO, ZROZ, TMF and the others are simulated history or comparators and no due diligence was read for them.

## Caveats

- **Funds are historical series, no due diligence.** QLD, TQQQ, UPRO, SSO, SOXL*, UGL, ZROZ, TLT, TMF, IEF, BIL and VXX are inputs and comparators, not recommendations or holdings: no due diligence was read for them.
- **Proxies.** `SOXL*` is a proxy that behaves like the TQQQ columns; the store's UGL carries a 1% expense ratio against the legacy's 3%. Before each fund's launch the series are simulated by the store.
- **Not rebuilt.** EDV (64 configurations), the HMM (1), the carry variant (4) and the SOXL sweeps (69) are one ledger row of 138; the store has no EDV and no QQQ dividend yield, the HMM package is not installed and the legacy labels looked ahead. The ledger counts them.
- **VXX.** The VIX-managed T3b only exists from 2009-01-30, and the decay of VXX makes its weight close to 1 on most days, so T3b adds little to the family.
- **Ties.** T4 QLD and SOXL* tie in the `main` pass because the proxy tracks the same series.
- **Tax.** `m2` marks every ticker held to market, the legacy's M2; M1 is not in the tool and was not run; the tax is paid in January in the simulator; the US rates were not re-run for this winner (see `trend-sleeve/009`).
- **Added after the pre-registration.** The cohort CAGR is truncated to the last session for the two entry dates that cannot hold five years (2021-12-27 with 4.92 years, 2022-10-12 with 4.13); neither a hypothesis nor a bar changed. The `meta.yaml` text says `ar1(px, 31)`; the implementation is the legacy's 30 returns, 29 pairs (`ar1(px, 29)`), checked in `tests/`: the text of the meta is the typo.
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
