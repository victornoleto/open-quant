---
title: "Bitcoin, small-cap value and momentum satellites on a return-stacked stack: the drift, the tail rule and what the factors add, 2000-2026"
slug: static-leverage/005-satellites-btc-scv-momentum
date: 2026-12-08
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/ETFs/comments/1t343kn/i_tested_a_capitalefficient_etf_portfolio_with/
  id: 1t343kn
  date: 2026-05-04
second_post:
  title: "unpublished draft of an earlier bitcoin-allocation study (no url)"
  date: null
series: static-leverage
asset_class: [us-equity, treasuries, gold, managed-futures, crypto]
topics: [return-stacking, bitcoin, factor-investing, satellites, monte-carlo]
related: [static-leverage/002-beat-spy-static-stacks, return-stacking/001-rssx-vs-gde, return-stacking/002-factor-etfs-momentum-and-quality]
---

# Bitcoin, small-cap value and momentum satellites on a return-stacked stack: the drift, the tail rule and what the factors add, 2000-2026

**TL;DR**

- **The earlier answer, "bitcoin 0%, small-cap value and momentum justified" (0% is the legacy draft's; the factor half is the legacy base F5 keeping SPMO and AVUV), does not reproduce on the bitcoin half, and on the factor half it agrees with the legacy factor-mix study that the dose barely matters but not that the sleeves are justified.** The legacy tail rule (a paired Monte Carlo that asks how much the fifth percentile of the CAGR and the chance of a 40% drawdown worsen in pessimistic scenarios) gives a cap of **2.5%** on the static stack B4, not 0% (H3 fails; it is 2.5% on the legacy base F5 too, and 5% at 16 years on F5), and the two factor satellites are not justified on B4: over 2000-2026 small-cap value adds +0.16 points of CAGR a year and momentum -0.05, at probabilities of beating B4 of 0.68 and 0.43, under the 0.80 bar (H6 fails). Three of the eight registered bars pass (H2, H7, H8) and five fail (H1, H3, H4, H5, H6; H1 only by 0.54 points of drawdown). The bars were fixed after reading post #56 and the legacy study, so they test the reconstruction, not a fresh claim. No portfolio passes the five required gates (family n = 57; deflated Sharpe p 0.12 to 0.33, SPY 0.33).
- **A 5% bitcoin satellite lifted B4 by +2.81 points a year over 2014-09 to 2026-11, and about two thirds of that is bitcoin's drift.** B4 made 11.66% with a maximum drawdown of -26.4% and a Sharpe of 0.71; with 5% bitcoin it made 14.47%, -29.0% and 0.84, and was ahead in every 3- and 5-year window (the worst 5-year lead is +0.2 points; bootstrap probability 0.988, interval +0.7 to +5.2). H1 fails only because the drawdown is 2.54 points deeper than B4's, against a limit of 2.0. With bitcoin's mean shifted to gold's (same volatility) the gain is +1.02 points and the probability 0.78: 36% of the gain is left (H2 passes). The window starts in 2014 and is dominated by 2017 (+43.0% against +22.5% for B4).
- **How much bitcoin: the rule says 2.5%, and the cell that stops 5% is the joint-crash scenario by 0.26 points.** At 5% the fifth percentile of the CAGR is within the limit in every scenario, but in the joint crash (S4) the chance of a drawdown deeper than 40% is +5.26 points over B4's, against a limit of +5.0. Over 10 years the median gain of 5% bitcoin is +2.87 points in the history scenario (probability ahead 0.98), +1.08 at gold's drift (0.80), +0.57 with bitcoin at zero drift (0.68) and -0.09 with bitcoin dying (0.48). So bitcoin is "worth it" by the legacy reading, with a small cap.
- **Bitcoin is not a hedge, and its share of the risk grows faster than its weight (H8 passes).** Its beta to the S&P 500 on the worst 1% of days is **+1.45** (t 3.8, positive: it falls with the market), its daily correlation with SPY is 0.39 since 2020 and about 0 in 2014-2019, and 5% of the weight is 9% of the portfolio's risk, 10% is 24%, 20% is 55%.
- **The factor satellites buy return but not enough Sharpe, and the post's reading of their cost is half right.** With bitcoin (H4) the preferred satellite portfolio SAT has a higher CAGR than B4 plus 5% bitcoin (16.95% against 14.47%) **and a higher Sharpe** (0.95 against 0.84; the post found a lower one), at a deeper drawdown (-30.1% against -29.0%). Without bitcoin (H5, 2000-2026) FAC (the same portfolio with the 5% back in ZROZ) has a drawdown more than 7 points deeper (-37.8% against -30.2%) and a Sharpe 0.02 above B4's (0.74 against 0.72 monthly; on the daily Sharpe it is 0.650 against 0.659, lower, as the post found). Funding everything from ZROZ (H7) adds 1.2 points of CAGR and 3.6 points of drawdown (passes); and ZROZ cut both ways: replacing it with cash lifts B4's Sharpe from 0.71 to 0.88 (the 2022 rate shock), but cutting it deepens the drawdown of the 2020 and 2008-09 crashes.

## Why

Post #56 (r/ETFs, 2026-05-04) tested "a capital-efficient ETF portfolio with BTC, small-cap value and momentum": the static stack B4 (25% NTSX, 25% GDE, 25% RSST, 25% ZROZ, the portfolio of study static-leverage/002) plus a 5% bitcoin satellite, 10% small-cap value (VBRSIM standing for AVUV) and 10% momentum (MTUMSIM standing for SPMO and FMTM), over 2010-2026 and, without bitcoin, 2000-2026. It reported that bitcoin carried most of the result (B4 plus 5% bitcoin 23.18% a year against 14.64% for B4), that the satellites raised the CAGR a little further at a deeper drawdown and a lower Sharpe, that the factor satellite without bitcoin worsened the drawdown and the Sharpe, and asked how to fund the satellites and whether 5% is too much. An unpublished draft of an earlier study by the same author (legacy bitcoin-allocation study, base F5: 35% RSST, 30% GDE, 20% SPMO, 15% AVUV, Brazilian tax, 2014-2026) answered the same question with a tail rule and concluded 0% bitcoin; its base portfolio F5 holds SPMO and AVUV, and the legacy factor-mix study concluded that the dose of factors hardly matters (AVUV, AVLV and SPMO in place of SPY added +0.8 points a year with a probability of 0.06 on one of its two bases and nothing on the other). Both answers are hypotheses here (H1 to H8, fixed before the first run), and the commenter's two stress tests (bitcoin sideways for five years; long bonds stop being the crash hedge) are run as scenarios.

## Data & method

**Series.** Everything is read through `oq_data.store` and `oq_tools.core.backtest.load_prices`, total return, on the sessions of SPYSIM. Each fund is the real ETF from its first session and a stand-in before it: NTSX (real 2018-08-02; before it study static-leverage/000's proxy), GDE (2022-03-17; GDESIM), RSST (2023-09-06; RSSTSIM), ZROZ (2009-11-04; ZROZSIM), AVUV (2019-09-26; VBRSIM), SPMO (2015-10-12; study return-stacking/002's proxy, SPY plus a beta on Ken French's momentum factor less the fee, alpha 0) and bitcoin: IBIT from 2024-01-11, spliced on BTC-USD (yfinance, seven days a week, folded onto the market's sessions) less 0.25% a year before. Where study static-leverage/002's rule says a simulation is an index, the expense ratio is deducted (GDE, ZROZ and AVUV: the data check deducted 0.0 because the stand-ins already carry their cost). The last session is 2026-11-27. The series that the post used and this study does not have: BTCSIM (bitcoin before 2014-09-17), MTUMSIM and SPMOSIM (the reference site's simulations; study return-stacking/002's proxies stand in) and FBTC.

| Series | First date | Last date |
|---|---|---|
| BTC-USD | 2014-09-17 | 2026-11-27 |
| IBIT | 2024-01-11 | 2026-11-27 |
| AVUV | 2019-09-26 | 2026-11-27 |
| VBRSIM | 1926-07-01 | 2026-11-27 |
| SPMO | 2015-10-12 | 2026-11-27 |
| MTUM | 2013-04-18 | 2026-11-27 |
| SPYSIM | 1885-03-20 | 2026-11-27 |
| SPY | 1993-01-29 | 2026-11-27 |
| GLDSIM | 1968-04-01 | 2026-11-27 |
| CASHX | 1885-03-20 | 2026-11-27 |
| NTSX | 2018-08-02 | 2026-11-27 |
| GDE | 2022-03-17 | 2026-11-27 |
| RSST | 2023-09-06 | 2026-11-27 |
| ZROZ | 2009-11-04 | 2026-11-27 |
| GDESIM | 1968-04-01 | 2026-11-27 |
| ZROZSIM | 1962-01-02 | 2026-11-27 |
| KMLMSIM | 1987-12-31 | 2026-11-27 |
| RSSTSIM | 1999-12-31 | 2026-11-27 |
| IEFSIM | 1962-01-02 | 2026-11-27 |
| DBMFSIM | 2000-01-03 | 2026-11-27 |

How well the stand-ins follow the real funds over the real fund's life (the stand-in rows use weekly returns; the momentum fits are daily regressions, with the tracking error of monthly returns):

| Fit | From | To | Beta | Alpha a year | R² | Weekly corr. | Tracking error | Gap in CAGR (pp) |
|---|---|---|---|---|---|---|---|---|
| SPMO on MOM | — | — | 0.313 | 3.1% | 0.243 | — | 7.2% | +0.45 |
| MTUM on MOM | — | — | 0.386 | 0.1% | 0.457 | — | 6.6% | +0.52 |
| AVUV: stand-in against real | 2019-09-26 | 2026-11-27 | — | — | — | 0.975 | 6.6% | -3.04 |
| IBIT: stand-in against real | 2024-01-11 | 2026-11-27 | — | — | — | 0.991 | 6.1% | +0.58 |
| RSST: stand-in against real | 2023-09-06 | 2026-11-27 | — | — | — | 1.000 | 0.1% | +0.01 |
| GDE: stand-in against real | 2022-03-17 | 2026-11-27 | — | — | — | 1.000 | 0.5% | -0.08 |
| ZROZ: stand-in against real | 2009-11-04 | 2026-11-27 | — | — | — | 1.000 | 0.4% | +0.01 |

The momentum proxies are fitted on the real fund to 2026-09-30 (beta 0.31 for SPMO and 0.39 for MTUM; the fit explains 24% and 46% of the daily active return, close to study return-stacking/002's). AVUV is the weak spot: VBRSIM, the long stand-in, made 3.04 points a year **less** than the real AVUV since 2019-09-26 (weekly correlation 0.975, tracking error 6.6%), so before 2019 the small-cap value leg is probably a conservative stand-in for the fund, which did not exist. IBIT's gap to the spliced BTC-USD less the fee is +0.58 points over its life; the RSST, GDE and ZROZ stand-ins are within 0.1 points of the real funds.

**Windows** (the first session of each is its base day): `btc` 2014-09-17 to 2026-11-27 (bitcoin's first price is 2014-09-17), the base of H1 to H4, H7 and H8; `no_btc` 2000-01-03 to 2026-11-27 (H5, H6); `post_2010`, `post_btc` and `post_2000` end on 2026-05-01, the session before the post, for the parity table; four sub-periods of the bitcoin window. **Portfolios** are rebalanced at the close of the last session of each month, 5 bps a side, no tax (the post is that of an American investor), through the program's simulator; B4_BTC*b* is B4 scaled to 1-*b* with *b* in bitcoin; SAT is 15 NTSX / 25 GDE / 25 RSST / 10 ZROZ / 10 SCV / 10 MOM / 5 BTC; SAT_ZROZ 25 / 25 / 25 / 0 / 10 / 10 / 5; FAC the same as SAT without bitcoin (the 5% back in ZROZ); FAC_PRO 20 each of the four funds plus 10 and 10; FAC_ZROZ 25 / 25 / 25 / 5 / 10 / 10; B4_SCV10 and B4_MOM10 are B4 scaled to 90% and 10% of one factor; F5 is the legacy base (35 RSST, 30 GDE, 20 SPMO, 15 AVUV). **The weights are readings:** the post lists no weights for its rows, so "B4 + 5% BTC" is 95% B4 pro rata and 5% bitcoin and the funded variants are the ones above. **Metrics:** CAGR over calendar days; volatility from daily returns times the square root of 252; the Sharpe is in excess of `CASHX`, computed from month-end returns times the square root of 12 (the daily Sharpe appears only in the paired bootstrap and the parity); maximum drawdown from daily closes; the paired stationary bootstrap of the CAGR gap (mean block 63 sessions, 5,000 draws, seed 0, 90% interval); rolling windows of 3 and 5 years. **The tail rule** is rebuilt as the legacy one: a paired stationary bootstrap Monte Carlo (5,000 paths, 10 years, mean block of 21 sessions, rebalanced every 21 sessions, with no cost) of every weight on a grid of 0, 2.5, 5, 7.5, 10, 15 and 20% bitcoin, in five scenarios: S1 the history, S2 bitcoin at gold's drift, S3 bitcoin at zero drift, S4 a joint crash (in a year of 252 sessions, bitcoin -80% and the equity legs -35% in beta terms) and S5 bitcoin's death (-95% in a quarter, then noise); **the cap is the largest weight whose fifth-percentile CAGR is not more than 0.5 points worse than 0% and whose chance of a drawdown deeper than 40% is not more than 5 points higher, in every one of S2 to S5**. S2 (gold's drift) is this study's addition to the legacy list of pessimistic scenarios (zero drift, Student t, Markov switching, Markov with a doubled crash, joint crash, death); it never changes a cap (the same caps come out of S3 to S5 alone). The legacy parametric (Student t) and Markov-switching generators are not rebuilt (no `hmmlearn` in the workspace). **Pre-registration:** `meta.yaml` was committed (90ff195) with the hypotheses, bars, trial family (22 configurations; 57 in the family with the 35 legacy trials not rebuilt) and power before the first run; nothing in it changed after.

## Bitcoin on the stack: history (H1)

Over 2014-09-17 to 2026-11-27 (3,068 sessions, 12.2 years), with real IBIT only from 2024:

| Portfolio | CAGR | Vol | Sharpe | Max DD | Calmar | Worst 5 years a year | Growth of 1 |
|---|---|---|---|---|---|---|---|
| B4 | 11.66% | 14.6% | 0.71 | -26.4% | 0.44 | 5.2% | 3.8 |
| B4_BTC2.5 | 13.07% | 14.7% | 0.78 | -27.5% | 0.48 | 5.3% | 4.5 |
| B4_BTC5 | 14.47% | 14.9% | 0.84 | -29.0% | 0.50 | 5.4% | 5.2 |
| B4_BTC7.5 | 15.85% | 15.4% | 0.89 | -30.4% | 0.52 | 5.5% | 6.0 |
| B4_BTC10 | 17.22% | 16.0% | 0.92 | -32.1% | 0.54 | 5.6% | 6.9 |
| B4_BTC15 | 19.88% | 17.6% | 0.95 | -35.4% | 0.56 | 5.7% | 9.1 |
| B4_BTC20 | 22.47% | 19.5% | 0.97 | -38.7% | 0.58 | 5.8% | 11.8 |
| SAT | 16.95% | 16.8% | 0.95 | -30.1% | 0.56 | 8.7% | 6.7 |
| SAT_ZROZ | 18.13% | 18.3% | 0.97 | -33.7% | 0.54 | 8.0% | 7.6 |
| FAC | 13.50% | 15.7% | 0.81 | -28.1% | 0.48 | 4.5% | 4.7 |
| FAC_PRO | 12.28% | 14.7% | 0.76 | -25.8% | 0.48 | 4.9% | 4.1 |
| FAC_ZROZ | 14.69% | 17.1% | 0.85 | -31.6% | 0.47 | 3.7% | 5.3 |
| B4_SCV10 | 11.79% | 14.6% | 0.72 | -25.2% | 0.47 | 4.7% | 3.9 |
| B4_MOM10 | 12.16% | 14.6% | 0.75 | -25.6% | 0.47 | 5.9% | 4.1 |
| F5 | 16.64% | 19.2% | 0.90 | -35.6% | 0.47 | 2.5% | 6.5 |
| SPY | 13.13% | 17.5% | 0.77 | -33.7% | 0.39 | 3.3% | 4.5 |

![Growth of 1 on the bitcoin window, B4, B4 plus bitcoin, the satellite portfolios and SPY](assets/fig01-growth-btc.png)

![Drawdowns on the bitcoin window](assets/fig02-drawdowns.png)

**B4 plus 5% bitcoin beats B4 by 2.81 points a year, in every rolling window, and fails its bar on the drawdown by 0.54 points.** The bar asked for at least +1.0 points (met: +2.81), a higher Sharpe (met: 0.84 against 0.71) and a maximum drawdown at most 2.0 points deeper (missed: -29.0% against -26.4%, 2.54 points). The paired bootstrap puts the CAGR gap at +2.82 points (90% interval +0.7 to +5.2; probability 0.988). In 3-year windows the lead's worst is +0.38 points and its median +3.06; in 5-year windows +0.23 and +3.23, and for the five years that end on the last session it was only +0.35 points (from 2024-01-11 the gap in CAGR is 0.4 points). Against SPY, B4 on this window was behind (-1.48 points, probability 0.295), and B4 plus 5% bitcoin ahead by +1.34 points with a probability of 0.67 and an interval from -3.2 to +6.2.

| Bitcoin | CAGR | Gain over B4 (pp) | Sharpe | Max DD | DD change (pp) | Bitcoin's share of risk |
|---|---|---|---|---|---|---|
| 0.0% | 11.66% | +0.00 | 0.71 | -26.4% | +0.00 | 0% |
| 2.5% | 13.07% | +1.42 | 0.78 | -27.5% | -1.08 | 4% |
| 5.0% | 14.47% | +2.81 | 0.84 | -29.0% | -2.54 | 9% |
| 7.5% | 15.85% | +4.19 | 0.89 | -30.4% | -3.98 | 16% |
| 10.0% | 17.22% | +5.56 | 0.92 | -32.1% | -5.65 | 24% |
| 15.0% | 19.88% | +8.22 | 0.95 | -35.4% | -9.01 | 40% |
| 20.0% | 22.47% | +10.81 | 0.97 | -38.7% | -12.25 | 55% |

![Bitcoin weight grid: CAGR gain, Sharpe, drawdown and share of risk](assets/fig03-btc-grid.png)

More bitcoin kept adding CAGR and Sharpe up to 20% in this history (+10.81 points at 20%, Sharpe 0.97), at drawdowns of -27.5% (2.5%) to -38.7% (20%); that is the history's answer, and it is dominated by one episode: B4 plus 5% bitcoin trailed B4 in 2014, 2018 (-11.6% against -7.3%), 2022 (-24.2% against -21.8%), 2025 and 2026 (five of 13 years), and by sub-period it was ahead by 7 points a year in 2014-2017 (19.3% against 12.3%, with +43.0% against +22.5% in 2017 alone), behind in 2018-2019 (11.1% against 12.1%), ahead by 3 points in 2020-2023 and by 0.4 in 2024 to now:

| Period | SPY CAGR / max DD | B4 CAGR / max DD | B4_BTC5 CAGR / max DD | SAT CAGR / max DD | SAT_ZROZ CAGR / max DD | FAC CAGR / max DD |
|---|---|---|---|---|---|---|
| 2014-09 to 2017 | 11.6% / -13.0% | 12.3% / -11.5% | 19.3% / -11.3% | 19.7% / -11.7% | 19.8% / -12.0% | 12.6% / -11.7% |
| 2018 to 2019 | 11.7% / -19.3% | 12.1% / -16.5% | 11.1% / -18.8% | 10.6% / -21.6% | 10.6% / -23.0% | 11.5% / -18.6% |
| 2020 to 2023 | 11.9% / -33.7% | 9.0% / -26.4% | 12.1% / -29.0% | 16.2% / -30.1% | 17.9% / -33.7% | 12.2% / -28.1% |
| 2024-01-11 to the end | 17.3% / -18.7% | 14.7% / -16.0% | 15.1% / -16.2% | 19.6% / -19.3% | 21.9% / -20.8% | 18.1% / -18.4% |

| Year | SPY | B4 | B4_BTC5 | SAT | FAC |
|---|---|---|---|---|---|
| 2014 | 3.5% | 11.2% | 8.9% | 6.6% | 9.4% |
| 2015 | 1.3% | -2.0% | 0.3% | 0.8% | -1.7% |
| 2016 | 12.1% | 9.6% | 14.2% | 16.5% | 11.5% |
| 2017 | 21.8% | 22.5% | 43.0% | 44.0% | 23.0% |
| 2018 | -4.5% | -7.3% | -11.6% | -12.3% | -7.7% |
| 2019 | 31.3% | 35.8% | 40.1% | 40.3% | 35.3% |
| 2020 | 18.5% | 30.5% | 39.6% | 37.8% | 29.0% |
| 2021 | 28.9% | 18.7% | 22.2% | 28.7% | 23.7% |
| 2022 | -18.1% | -21.8% | -24.2% | -18.0% | -16.4% |
| 2023 | 26.3% | 18.3% | 23.5% | 26.4% | 20.2% |
| 2024 | 25.0% | 15.2% | 19.9% | 27.5% | 20.7% |
| 2025 | 17.8% | 25.6% | 24.2% | 27.5% | 27.6% |
| 2026 | 7.7% | 0.5% | -0.9% | 1.7% | 3.0% |

![CAGR against maximum drawdown, the portfolios of the bitcoin window](assets/fig04-cagr-vs-mdd.png)

![Five-year rolling CAGR gap against B4](assets/fig05-rolling5y-vs-b4.png)

| Window | Pair | Years | Share ahead | Median gap (pp) | Worst (pp) | Latest (pp) | Windows |
|---|---|---|---|---|---|---|---:|
| btc | B4_BTC5 vs B4 | 3 | 100% | +3.06 | +0.38 | +0.71 | 2312 |
| btc | B4_BTC5 vs B4 | 5 | 100% | +3.23 | +0.23 | +0.35 | 1808 |
| btc | SAT vs B4_BTC5 | 3 | 85% | +2.61 | -4.51 | +4.34 | 2312 |
| btc | SAT vs B4_BTC5 | 5 | 88% | +2.24 | -2.00 | +4.55 | 1808 |
| btc | SAT vs B4 | 3 | 100% | +7.07 | -0.38 | +5.05 | 2312 |
| btc | SAT vs B4 | 5 | 100% | +6.34 | +2.44 | +4.90 | 1808 |
| btc | B4_BTC5 vs SPY | 3 | 58% | +1.46 | -6.99 | -1.59 | 2312 |
| btc | B4_BTC5 vs SPY | 5 | 66% | +2.05 | -5.12 | -4.28 | 1808 |
| btc | B4 vs SPY | 3 | 30% | -2.88 | -9.59 | -2.30 | 2312 |
| btc | B4 vs SPY | 5 | 31% | -1.26 | -8.39 | -4.63 | 1808 |
| btc | FAC vs B4 | 3 | 83% | +1.93 | -3.60 | +3.32 | 2312 |
| btc | FAC vs B4 | 5 | 88% | +1.67 | -1.63 | +3.50 | 1808 |
| no_btc | FAC vs B4 | 3 | 60% | +0.43 | -4.15 | +3.32 | 6011 |
| no_btc | FAC vs B4 | 5 | 63% | +0.43 | -3.09 | +3.50 | 5507 |
| no_btc | B4_SCV10 vs B4 | 3 | 56% | +0.12 | -2.55 | +0.13 | 6011 |
| no_btc | B4_SCV10 vs B4 | 5 | 55% | +0.07 | -1.32 | +0.46 | 5507 |
| no_btc | B4_MOM10 vs B4 | 3 | 45% | -0.10 | -2.00 | +1.17 | 6011 |
| no_btc | B4_MOM10 vs B4 | 5 | 52% | +0.03 | -1.34 | +0.98 | 5507 |
| no_btc | F5 vs B4 | 3 | 63% | +1.26 | -8.64 | +8.73 | 6011 |
| no_btc | F5 vs B4 | 5 | 63% | +1.12 | -6.90 | +9.25 | 5507 |
| no_btc | B4 vs SPY | 3 | 61% | +2.48 | -9.59 | -2.30 | 6011 |
| no_btc | B4 vs SPY | 5 | 62% | +1.33 | -8.39 | -4.63 | 5507 |

The rolling-window ratios (an ending-wealth ratio over the window) say the same: B4 plus 5% bitcoin was ahead of B4 in all 2,060 3-year windows and 1,556 5-year windows, with a worst ratio of 1.01. They are not independent windows (about 2.2 independent 5-year windows in 12 years):

| Window | Pair | Years | Windows | Share > 1 | P10 ratio | Median ratio | Worst |
|---|---|---|---:|---|---|---|---|
| btc | B4_BTC5 vs B4 | 3 | 2060 | 1.00 | 1.03 | 1.08 | 1.01 |
| btc | B4_BTC5 vs B4 | 5 | 1556 | 1.00 | 1.04 | 1.15 | 1.01 |
| btc | SAT vs B4 | 3 | 2060 | 1.00 | 1.05 | 1.19 | 0.99 |
| btc | SAT vs B4 | 5 | 1556 | 1.00 | 1.21 | 1.33 | 1.13 |
| btc | B4_BTC5 vs SPY | 3 | 2060 | 0.53 | 0.87 | 1.01 | 0.83 |
| btc | B4_BTC5 vs SPY | 5 | 1556 | 0.61 | 0.86 | 1.08 | 0.81 |
| btc | B4 vs SPY | 3 | 2060 | 0.33 | 0.82 | 0.93 | 0.77 |
| btc | B4 vs SPY | 5 | 1556 | 0.24 | 0.79 | 0.93 | 0.70 |
| no_btc | FAC vs B4 | 3 | 5759 | 0.62 | 0.95 | 1.01 | 0.88 |
| no_btc | FAC vs B4 | 5 | 5255 | 0.65 | 0.93 | 1.02 | 0.87 |
| no_btc | B4 vs SPY | 3 | 5759 | 0.59 | 0.85 | 1.06 | 0.77 |
| no_btc | B4 vs SPY | 5 | 5255 | 0.60 | 0.84 | 1.04 | 0.70 |
| no_btc | B4_SCV10 vs B4 | 3 | 5759 | 0.54 | 0.97 | 1.00 | 0.93 |
| no_btc | B4_SCV10 vs B4 | 5 | 5255 | 0.53 | 0.96 | 1.00 | 0.94 |
| no_btc | B4_MOM10 vs B4 | 3 | 5759 | 0.47 | 0.97 | 1.00 | 0.95 |
| no_btc | B4_MOM10 vs B4 | 5 | 5255 | 0.55 | 0.96 | 1.00 | 0.94 |

The paired bootstrap of every pair this report compares (CAGR gap in points, probability that it is above zero, 90% interval; the Sharpe gap is the daily one):

| Window | Pair | CAGR gap (pp) | P(gap > 0) | 90% interval (pp) | Sharpe gap (daily) |
|---|---|---|---|---|---|
| btc | B4_BTC5>B4 | +2.82 | 0.988 | +0.7 to +5.2 | +0.15 |
| btc | SAT>B4_BTC5 | +2.48 | 0.952 | +0.0 to +4.9 | +0.05 |
| btc | SAT_ZROZ>SAT | +1.18 | 0.955 | +0.0 to +2.4 | -0.01 |
| btc | B4_BTC5>SPY | +1.34 | 0.673 | -3.2 to +6.2 | +0.17 |
| btc | B4>SPY | -1.48 | 0.295 | -6.0 to +3.2 | +0.01 |
| btc | SAT>B4 | +5.30 | 0.993 | +1.6 to +9.2 | +0.21 |
| btc | FAC>B4 | +1.85 | 0.941 | -0.1 to +3.7 | +0.07 |
| btc | B4_BTC5N>B4 | +1.03 | 0.782 | -1.0 to +3.3 | +0.05 |
| no_btc | B4_SCV10>B4 | +0.16 | 0.677 | -0.5 to +0.8 | +0.01 |
| no_btc | B4_MOM10>B4 | -0.05 | 0.434 | -0.5 to +0.4 | -0.00 |
| no_btc | FAC>B4 | +0.64 | 0.795 | -0.7 to +1.9 | -0.01 |
| no_btc | FAC_PRO>B4 | +0.10 | 0.597 | -0.8 to +1.0 | -0.00 |
| no_btc | FAC_ZROZ>B4 | +0.74 | 0.721 | -1.5 to +2.8 | -0.05 |
| no_btc | F5>B4 | +1.61 | 0.808 | -1.5 to +4.6 | -0.06 |
| no_btc | B4>SPY | +2.99 | 0.903 | -0.7 to +6.8 | +0.26 |

## Is it the drift? (H2)

Bitcoin's own CAGR over the window was 48.7% (volatility 66%); gold's was 9.4%. B4_BTC5N is B4 plus 5% of the same bitcoin path with its log returns shifted so that the mean equals gold's (same volatility, and the drift is gold's):

| Measure | Value |
|---|---|
| CAGR of the bitcoin leg / of the same path at gold's drift / of gold | 48.7% / 9.4% / 9.4% |
| Gain in CAGR over B4: B4_BTC5 / B4_BTC5N (pp) | +2.81 / +1.02 |
| Share of the gain left without the drift | 36% |
| Gain in Sharpe over B4: B4_BTC5 / B4_BTC5N | +0.13 / +0.03 |
| B4_BTC5N: CAGR / Sharpe / max DD | 12.68% / 0.74 / -29.9% |
| P(B4_BTC5 beats B4) / P(B4_BTC5N beats B4) in the paired bootstrap | 0.988 / 0.782 |

**About two thirds of the gain is the drift, and the rest, +1.02 points and +0.03 of Sharpe, is what a volatile, weakly correlated asset adds by being rebalanced** (H2 passes: 36% against a limit of 50%). That remainder is not distinguishable from zero on this history (probability 0.782, interval -1.0 to +3.3), so the evidence that bitcoin at gold's drift would help B4 is weak. This is the same reading as study return-stacking/001's, on a different portfolio.

## How much: the legacy tail rule (H3)

The Monte Carlo applies the rule of the legacy study to B4 over 10 years (and, as robustness, to the legacy base F5 and over 16 years). In each cell the first number is the change in the fifth-percentile CAGR against the same scenario at 0% bitcoin, the second the change in the probability of a drawdown deeper than 40%, both in points:

| Base | Horizon | Bitcoin | S2: p5 CAGR (pp) / P(DD>40%) (pp) | S3: p5 CAGR (pp) / P(DD>40%) (pp) | S4: p5 CAGR (pp) / P(DD>40%) (pp) | S5: p5 CAGR (pp) / P(DD>40%) (pp) | Passes |
|---|---|---|---|---|---|---|---|
| B4 | 10y | 2.5% | +0.3 / +0 | +0.0 / +1 | +0.7 / +2 | -0.1 / +0 | yes |
| B4 | 10y | 5.0% | +0.4 / +2 | -0.1 / +2 | +1.3 / +5 | -0.2 / +2 | no |
| B4 | 10y | 7.5% | +0.4 / +3 | -0.3 / +4 | +1.8 / +10 | -0.4 / +4 | no |
| B4 | 10y | 10.0% | +0.3 / +6 | -0.6 / +7 | +2.2 / +15 | -0.7 / +7 | no |
| B4 | 10y | 15.0% | -0.2 / +14 | -1.6 / +18 | +2.6 / +29 | -1.8 / +24 | no |
| B4 | 10y | 20.0% | -0.9 / +26 | -2.7 / +31 | +2.9 / +42 | -3.0 / +58 | no |
| B4 | 10y | cap | — | — | — | — | 2.5% |
| B4 | 16y | 2.5% | +0.4 / +1 | +0.2 / +1 | +1.0 / +2 | +0.2 / -0 | yes |
| B4 | 16y | 5.0% | +0.6 / +2 | +0.1 / +3 | +1.8 / +5 | +0.3 / +1 | no |
| B4 | 16y | 7.5% | +0.7 / +5 | +0.0 / +7 | +2.5 / +10 | +0.1 / +3 | no |
| B4 | 16y | 10.0% | +0.7 / +9 | -0.2 / +12 | +3.1 / +16 | -0.0 / +7 | no |
| B4 | 16y | 15.0% | +0.5 / +21 | -0.9 / +26 | +4.1 / +30 | -0.6 / +25 | no |
| B4 | 16y | 20.0% | +0.0 / +37 | -1.8 / +44 | +4.9 / +44 | -1.4 / +58 | no |
| B4 | 16y | cap | — | — | — | — | 2.5% |
| F5 | 10y | 2.5% | +0.3 / +1 | +0.1 / +1 | +0.8 / +2 | -0.0 / -1 | yes |
| F5 | 10y | 5.0% | +0.3 / +2 | -0.2 / +3 | +1.2 / +5 | -0.3 / -0 | no |
| F5 | 10y | 7.5% | +0.1 / +4 | -0.6 / +5 | +1.6 / +9 | -0.5 / +1 | no |
| F5 | 10y | 10.0% | -0.0 / +6 | -0.9 / +8 | +2.0 / +13 | -0.9 / +5 | no |
| F5 | 10y | 15.0% | -0.7 / +13 | -2.1 / +16 | +2.3 / +22 | -1.9 / +18 | no |
| F5 | 10y | 20.0% | -1.7 / +25 | -3.5 / +29 | +2.3 / +31 | -3.2 / +45 | no |
| F5 | 10y | cap | — | — | — | — | 2.5% |
| F5 | 16y | 2.5% | +0.2 / +1 | +0.0 / +2 | +0.9 / +1 | +0.2 / -1 | yes |
| F5 | 16y | 5.0% | +0.5 / +3 | -0.0 / +4 | +1.7 / +4 | +0.1 / -0 | yes |
| F5 | 16y | 7.5% | +0.5 / +6 | -0.2 / +8 | +2.4 / +8 | -0.1 / +1 | no |
| F5 | 16y | 10.0% | +0.4 / +10 | -0.5 / +12 | +3.0 / +12 | -0.3 / +4 | no |
| F5 | 16y | 15.0% | -0.1 / +21 | -1.6 / +24 | +3.7 / +21 | -0.9 / +18 | no |
| F5 | 16y | 20.0% | -0.8 / +34 | -2.7 / +39 | +4.3 / +30 | -1.7 / +42 | no |
| F5 | 16y | cap | — | — | — | — | 5.0% |

![Tail rule: which weights pass in which scenario](assets/fig06-mc-tail-rule.png)

**The cap on B4 is 2.5%, not 0%** (H3 fails), at both horizons; on F5 it is 2.5% at 10 years and 5.0% at 16. In the history (S1) the median CAGR over 10 years rises by +2.87 points at 5% (probability 0.98), and the pessimistic scenarios do not remove the gain except bitcoin's death:

| Base | Scenario | Bitcoin | CAGR p5 / p50 / p95 | Max DD p5 / p50 | P(DD > 30 / 40 / 50%) | Median gain over 0% (pp) | P(ahead) |
|---|---|---|---|---|---|---|---|
| B4 | S1 | 0% | 4.1% / 11.8% / 19.9% | -39% / -25% | 25% / 4% / 0% | — | — |
| B4 | S1 | 5% | 6.1% / 14.6% / 23.7% | -39% / -25% | 24% / 4% / 0% | +2.87 | 0.98 |
| B4 | S2 | 0% | 4.1% / 11.8% / 19.9% | -39% / -25% | 25% / 4% / 0% | — | — |
| B4 | S2 | 5% | 4.5% / 12.8% / 21.7% | -40% / -26% | 29% / 5% / 1% | +1.08 | 0.80 |
| B4 | S3 | 0% | 4.1% / 11.8% / 19.9% | -39% / -25% | 25% / 4% / 0% | — | — |
| B4 | S3 | 5% | 4.0% / 12.3% / 21.2% | -41% / -26% | 30% / 6% / 1% | +0.57 | 0.68 |
| B4 | S4 | 0% | 1.0% / 8.5% / 16.4% | -49% / -32% | 57% / 21% / 4% | — | — |
| B4 | S4 | 5% | 2.3% / 10.5% / 19.2% | -51% / -33% | 64% / 26% / 6% | +2.07 | 0.94 |
| B4 | S5 | 0% | 4.1% / 11.8% / 19.9% | -39% / -25% | 25% / 4% / 0% | — | — |
| B4 | S5 | 5% | 3.9% / 11.8% / 20.2% | -40% / -26% | 28% / 5% / 0% | -0.09 | 0.48 |
| F5 | S1 | 0% | 6.7% / 16.6% / 27.3% | -48% / -32% | 56% / 19% / 4% | — | — |
| F5 | S1 | 5% | 8.6% / 19.3% / 30.9% | -48% / -32% | 57% / 18% / 4% | +2.69 | 0.98 |
| F5 | S2 | 0% | 6.7% / 16.6% / 27.3% | -48% / -32% | 56% / 19% / 4% | — | — |
| F5 | S2 | 5% | 6.9% / 17.5% / 28.9% | -49% / -33% | 59% / 21% / 4% | +0.83 | 0.74 |
| F5 | S3 | 0% | 6.7% / 16.6% / 27.3% | -48% / -32% | 56% / 19% / 4% | — | — |
| F5 | S3 | 5% | 6.5% / 16.9% / 28.3% | -50% / -33% | 60% / 21% / 5% | +0.30 | 0.59 |
| F5 | S4 | 0% | 2.3% / 11.8% / 22.1% | -59% / -39% | 82% / 45% / 17% | — | — |
| F5 | S4 | 5% | 3.5% / 13.8% / 24.8% | -60% / -40% | 85% / 51% / 20% | +1.90 | 0.93 |
| F5 | S5 | 0% | 6.7% / 16.6% / 27.3% | -48% / -32% | 56% / 19% / 4% | — | — |
| F5 | S5 | 5% | 6.4% / 16.3% / 27.1% | -48% / -32% | 58% / 18% / 4% | -0.33 | 0.41 |

![Median gain of 5% bitcoin by scenario](assets/fig07-mc-gain.png)

Three readings. (i) **5% is a hair over the rule, not far.** On B4 at 10 years its only failing cell is S4's chance of a drawdown deeper than 40%: +5.26 points against the limit of 5.0; the fifth-percentile CAGR cost is -0.16 points (S5) and -0.07 (S3), under the 0.5 limit. The rule is a threshold on a grid of seven weights, so the difference between 2.5% and 5% is one cell by a quarter of a point (13 paths of 5,000); the registered answer is 2.5%, and "somewhere between 2.5% and 5%" is my reading, not the rule's. (ii) **The gain survives the pessimistic cases:** at gold's drift +1.08 points a year (probability 0.80), with bitcoin sideways (S3) +0.57 (0.68), after the joint crash +2.07 (0.94, because bitcoin's later drift pays) and with bitcoin's death -0.09 (0.48), so by the legacy reading of "worth it" (the cap is above 0 and the S1 median gain is above 0 with probability at least 0.60) bitcoin is worth a small satellite. (iii) **The legacy 0% came mostly from the joint crash.** The legacy draft says the same of its own run: in five of its six pessimistic scenarios up to 7.5% passes and in the joint crash nothing does (there 2.5% bitcoin raised the chance of a drawdown below -40% by 6.6 points; here by +2.0 on B4 and +2 on F5). Take S4 out of the rule and the cap on B4 is 7.5% at 10 years and 5% at 16, the draft's own figures; on F5, the draft's base, it is 5% at both horizons (at 10 years 7.5% fails S3's fifth-percentile CAGR, -0.6 points against the limit of -0.5), so the joint crash explains most of the gap on F5 but not all of it. The Monte Carlo of the draft is before tax and the vehicles are another question, so tax and vehicles are not the reason. In the draft the base's median drawdown in S4 is already -42.7%, right at the 40% line; here F5's is -39%. The cause is in how S4 hits the base (the base's legs, the construction of the overlay); I did not isolate it.

## What bitcoin is in the portfolio (H8)

| Period | Correlation | Beta | Beta, worst 1% of days | Bitcoin vol |
|---|---|---|---|---|
| whole window | 0.24 | 0.88 | +1.45 (t 3.8) | 66% |
| from 2020-01-02 | 0.39 | 1.16 | — | — |
| 2014-09 to 2017 | 0.02 | 0.11 | +0.64 (t 0.9) | 72% |
| 2018 to 2019 | 0.00 | 0.00 | +0.21 (t 0.1) | 74% |
| 2020 to 2023 | 0.38 | 1.12 | +1.50 (t 2.7) | 67% |
| 2024-01-11 to the end | 0.42 | 1.28 | +1.07 (t 2.3) | 49% |

![Bitcoin's correlation and tail beta by sub-period](assets/fig08-btc-role.png)

**Bitcoin was no hedge: on the worst 1% of days of the S&P 500 its beta to the index is +1.45 (t 3.8), above its +0.88 on all days, and its daily correlation with SPY is 0.39 from 2020-01-02** (the regression is that of Baur and Lucey (2010), with dummies for the 10%, 5% and 1% tails and White standard errors; both parts of H8 pass). In 2014-2019 it was uncorrelated (0.02 and 0.00; the tail betas of those periods are not different from zero), so a portfolio test on 2014-2019 would call it a diversifier, and one since 2020 would not. **5% in weight is 9% of the portfolio's risk, 10% is 24% and 20% is 55%** (the Euler share of the daily covariance; fifth column of the grid): sizing in weight understates what bitcoin does to the stack as the weight grows.

## Factor satellites with and without bitcoin (H4, H5, H6)

**With bitcoin (H4, window btc).** SAT, B4 with a 10% small-cap value sleeve, a 10% momentum sleeve and 5% bitcoin funded from NTSX and ZROZ, made 16.95% a year against 14.47% for B4 plus 5% bitcoin (+2.47 points; bootstrap +2.48, probability 0.952, interval +0.0 to +4.9), with a drawdown of -30.1% against -29.0% and **a Sharpe of 0.95 against 0.84** (the post found 1.41 against 1.47, lower; on the daily Sharpe SAT is also above, by +0.05 in the bootstrap table; H4 fails on the Sharpe). SAT was ahead of B4 plus 5% bitcoin in 85% of 3-year and 88% of 5-year windows. The factor sleeves, in other words, were a good use of 20% of the portfolio over 2014-2026, mostly 2020-2026 (SAT made 16.2% against 12.1% in 2020-2023 and 19.6% against 15.1% from 2024-01-11).

**Without bitcoin (H5, H6, window no_btc, 2000-2026).**

| Portfolio | CAGR | Vol | Sharpe | Max DD | Calmar | Worst 5 years a year | Growth of 1 |
|---|---|---|---|---|---|---|---|
| B4 | 11.14% | 14.7% | 0.72 | -30.2% | 0.37 | 2.2% | 17.1 |
| FAC | 11.78% | 16.2% | 0.74 | -37.8% | 0.31 | 0.0% | 20.0 |
| FAC_PRO | 11.23% | 15.0% | 0.74 | -34.7% | 0.32 | 0.4% | 17.5 |
| FAC_ZROZ | 11.88% | 17.9% | 0.71 | -43.3% | 0.27 | -1.9% | 20.5 |
| B4_SCV10 | 11.29% | 14.9% | 0.73 | -33.1% | 0.34 | 1.1% | 17.8 |
| B4_MOM10 | 11.09% | 14.8% | 0.73 | -31.8% | 0.35 | 1.6% | 16.9 |
| F5 | 12.75% | 20.2% | 0.70 | -46.9% | 0.27 | -2.5% | 25.2 |
| SPY | 8.15% | 19.3% | 0.47 | -55.1% | 0.15 | -8.3% | 8.2 |

![Growth of 1 from 2000, without bitcoin](assets/fig09-no-btc-2000.png)

FAC (15 NTSX / 25 GDE / 25 RSST / 15 ZROZ / 10 SCV / 10 MOM) made 11.78% against 11.14% for B4 (bootstrap +0.64 points, probability 0.795, interval -0.7 to +1.9) with a Sharpe of 0.74 against 0.72 and a maximum drawdown **more than 7 points deeper** (-37.8% against -30.2%); the bar asked for a lower Sharpe **and** a deeper drawdown, so H5 fails on the registered monthly Sharpe by 0.02 and holds on the drawdown (on the daily Sharpe, the bootstrap table's, FAC is lower, 0.650 against 0.659, and the bar would pass: the verdict depends on the convention). The funding matters for the drawdown, not for the CAGR: pro-rata (FAC_PRO) -34.7% with a CAGR of 11.23% (+0.10 points, probability 0.60), ZROZ-only (FAC_ZROZ) -43.3% with 11.88% (+0.74, 0.72). **The sleeves taken one at a time do not clear H6:** B4_SCV10 made 11.29% (+0.16 points, probability 0.677, interval -0.5 to +0.8) at a Sharpe of 0.73 and a drawdown of -33.1%, and B4_MOM10 11.09% (-0.05 points, probability 0.434), 0.73 and -31.8%; each has a Sharpe at least equal to B4's (0.73 against 0.72) but neither reaches the probability of 0.80 (SCV 0.68; MOM 0.43 and 0.76 with SPMO's fitted alpha kept). Over rolling 5-year windows B4_SCV10 was ahead of B4 in 55% of them (median +0.07 points) and B4_MOM10 in 52% (+0.03). The post's own warning for this block ("without BTC, the factor satellite adds a bit of CAGR in some versions, but worsens drawdown and Sharpe") is right about the drawdown and the CAGR; about the Sharpe it is right on the daily measure and not on the monthly one.

**The legacy base F5** (35 RSST, 30 GDE, 20 SPMO, 15 AVUV) made 12.75% from 2000 at -46.9%, a Sharpe of 0.70 and a worst 5 years of -2.5% a year; against B4 it was +1.61 points (probability 0.81, interval -1.5 to +4.6), with a daily Sharpe 0.06 lower. It is a higher-octane version of the same trade.

## ZROZ as the hedge, and bitcoin sideways (the commenter's two tests)

A commenter on the post (#4) said the design is robust only if it survives two stresses: **(1) bitcoin goes sideways for five years** and **(2) long-duration bonds stop being the crash hedge.** The first is S3 of the Monte Carlo (zero drift, 10 years): 5% bitcoin still adds +0.57 points of median CAGR with a probability of 0.68 and costs 0.07 points of the fifth percentile (the rebalancing return of a volatile asset); S3 is harsher than the five years the commenter asked about, because the drift is zero over all 10 years. The second is a replacement of the ZROZ leg by cash on the same sessions:

| Portfolio | CAGR | Sharpe | Max DD |
|---|---|---|---|
| B4 | 11.66% → 12.40% | 0.71 → 0.88 | -26.4% → -25.0% |
| B4_BTC5 | 14.47% → 15.18% | 0.84 → 1.00 | -29.0% → -25.4% |
| SAT | 16.95% → 17.21% | 0.95 → 0.99 | -30.1% → -31.2% |
| FAC | 13.50% → 13.91% | 0.81 → 0.89 | -28.1% → -29.7% |

**ZROZ cost return and Sharpe over this window and cut the drawdown of the equity crashes.** With cash instead of ZROZ, B4's Sharpe goes from 0.71 to 0.88 (CAGR 11.66% to 12.40%) and B4 plus 5% bitcoin's from 0.84 to 1.00. B4's own worst drawdown is 2022's (-26.4% with ZROZ; -25.0% with cash, and then the worst is the March 2020 low), most likely because the 2022 rate shock is in the window and ZROZ's effective duration is 27 years (not isolated). For SAT and FAC, whose worst drawdown is the equity crash, cash is worse than ZROZ: -31.2% against -30.1% and -29.7% against -28.1%. **A commenter (#1) defended ZROZ as "the one leg that actually saved you in a 2020-style equity crash", and the data bear that out:** the worst drawdown of SAT (-30.1%) and of SAT_ZROZ (-33.7%) are both the March 2020 low (troughs 2020-03-20 and 2020-03-23, from the `recovery` blocks of the summary), and in 2000-2026 the worst drawdown of every no-bitcoin portfolio is the 2009-03-09 low (`no_btc.recovery`) and deepens as ZROZ shrinks: B4 -30.2% (25% ZROZ), FAC_PRO -34.7% (20%), FAC -37.8% (15%), FAC_ZROZ -43.3% (5%), with the factor sleeves the same in the last three. SAT_ZROZ, which has no ZROZ, made 18.13% against SAT's 16.95% at a drawdown 3.6 points deeper (H7 passes) and **at a similar Sharpe (0.97 against 0.95)**: cutting ZROZ to fund satellites buys 1.2 points of CAGR at a similar Sharpe and pays for it in the drawdown of a crash.

## Due diligence of the funds of the satellites (read on 2026-12-08; AVUV and SPMO on 2026-12-14)

The report discusses these funds and prefers a small bitcoin sleeve, so each gets a line. Sources are the issuers' own pages where the search reached them and aggregator pages (Pensions & Investments, Yahoo Finance, ETF Database, TradingView) where it did not; the as-of date of each figure is given and the figures of different pages do not always match. One asset figure is more than a month older than the read date (IBIT 2026-04-08), because no fresher page was reachable: treat it as an order of magnitude; none feeds a test; this is an exception to the one-month freshness of the checklist, declared. AVUV and SPMO were read again on 2026-12-14 (issuer page where it showed figures, SEC filings, Yahoo Finance): no change in expense ratio, index or status since 2026-12-08, so nothing changes for the study. Nothing here is a recommendation. The funds of B4 (NTSX, GDE, RSST, ZROZ) were read for study static-leverage/002 on the same date and are quoted from it.

| Fund | Issuer, index or method | Expense ratio | Assets | Holdings | Last change | Closure risk | Source |
|---|---|---|---|---|---|---|---|
| NTSX | WisdomTree U.S. Efficient Core Fund; large-cap U.S. equities plus Treasury futures | 0.20% net (0.22% with acquired fund fees) | about $1.29 billion (2026-12-07) | n/a | none found | low | wisdomtree.com fund page, as read for study static-leverage/002 (2026-12-07) |
| GDE | WisdomTree Efficient Gold Plus Equity Strategy Fund; gold futures and large-cap U.S. equities | 0.20% net | about $355 million (2026-12-07) | n/a | a taxable distribution of $8.58 a share (ex-date 2026-10-27) | low to moderate | wisdomtree.com fund page, as read for study static-leverage/002 (2026-12-07) |
| RSST | Return Stacked U.S. Stocks & Managed Futures ETF; $1 of large-cap equity and $1 of managed futures per $1 | 0.99% | $536.30 million (2026-12-04) | n/a | none found | low to moderate | returnstackedetfs.com (2026-12-04), as read for study static-leverage/002 |
| ZROZ | PIMCO 25+ Year Zero Coupon U.S. Treasury Index ETF; ICE BofA Long U.S. Treasury Principal STRIPS Index | 0.15% gross (effective 2026-10-30) | about $1.92 billion (2026-12-04) | n/a | none found | low | pimco.com fund page (2026-12-04), as read for study static-leverage/002 |
| AVUV | Avantis U.S. Small Cap Value ETF; actively managed, no index (the page compares it with the Russell 2000 Value Index) | 0.25% net (gross 0.25%, as of 2026-01-01) | about $32.06 billion (Yahoo Finance, 2026-12-14, as-of date not printed); $31.83 billion on StockAnalysis (2026-12-14) | about 793 (StockAnalysis, 2026-12-14, undated) | none found (the 2026 filings are a statement of additional information supplement of 2026-05-05 and a prospectus dated 2026-01-01) | low | avantisinvestors.com/avantis-investments/avantis-us-small-cap-value-etf (2026-12-14); sec.gov 497 of 2026-05-04 (American Century ETF Trust); finance.yahoo.com/quote/AVUV (2026-12-14); stockanalysis.com/etf/avuv (2026-12-14) |
| SPMO | Invesco S&P 500 Momentum ETF; S&P 500 Momentum Index, reconstituted and rebalanced twice a year (third Fridays of March and September) | 0.13% net | about $19.85 billion (Yahoo Finance, 2026-12-14, as-of date not printed) | 97 on 2026-07-17 (etf.pionline.com; older than a month, not found again) | a portfolio manager left on 2026-07-01 (SEC 497K of 2026-06-10); no index, fee or methodology change found | low | invesco.com fund page (2026-12-14: loads its figures by script and showed none); finance.yahoo.com/quote/SPMO (2026-12-14); sec.gov 497K of 2026-06-10 |
| IBIT | iShares Bitcoin Trust ETF (BlackRock), a spot bitcoin trust | 0.25% sponsor fee, other expenses 0.00% (a 0.12% introductory waiver on the first $5 billion for 12 months from 2024-01-11) | $55.9 billion (2026-04-08, iShares); $67 billion on Yahoo (undated) | n/a | none found | low | ishares.com/us/products/333011; ishares.com/ch/professionals/en/products/333011 (2026-04-08); finance.yahoo.com/quote/IBIT/profile |

**The expense ratios used (NTSX 0.20, GDE 0.20, RSST 0.99, ZROZ 0.15, AVUV 0.25, SPMO 0.13, IBIT 0.25) match the table**; the only difference to the registered figures is IBIT's introductory waiver, which the real series carries in 2024 and the stand-in before it does not (it is charged the full 0.25%). The sizes of AVUV and SPMO were re-read on 2026-12-14 (AVUV about $32.06 billion against $29.8 billion on 2026-07-17; SPMO about $19.85 billion against $20.9 billion) and still differ by source and date; none of them feeds a test.

## Robustness

**Costs, timing and rebuilt pieces.** Each variant recomputes the bitcoin gain, the satellite gain, the factor portfolio's Sharpe gap and the probabilities of H6, and the flags of the bars:

| Variant | B4_BTC5 − B4 CAGR (pp) | B4_BTC5 − B4 Sharpe | SAT − B4_BTC5 CAGR (pp) | FAC − B4 Sharpe | P(SCV10 > B4) / P(MOM10 > B4) | Bars H1 / H4 / H5 / H6 / H7 |
|---|---|---|---|---|---|---|
| base | +2.81 | +0.13 | +2.47 | +0.02 | 0.68 / 0.43 | no / no / no / no / yes |
| no_cost | +2.82 | +0.13 | +2.47 | +0.02 | 0.68 / 0.43 | no / no / no / no / yes |
| cost_2x | +2.81 | +0.13 | +2.47 | +0.02 | 0.68 / 0.43 | no / no / no / no / yes |
| cost_3x | +2.80 | +0.13 | +2.47 | +0.02 | 0.68 / 0.44 | no / no / no / no / yes |
| d_plus_1 | +2.89 | +0.14 | +2.43 | +0.02 | 0.68 / 0.42 | no / no / no / no / yes |
| yearly | +6.06 | +0.23 | +2.44 | +0.02 | 0.64 / 0.39 | no / no / no / no / yes |
| mom_alpha | +2.81 | +0.13 | +2.51 | +0.03 | 0.68 / 0.76 | no / no / no / no / yes |
| rsst_kmlm | +2.83 | +0.14 | +2.50 | +0.03 | 0.69 / 0.47 | no / no / no / no / yes |
| btc_no_fee | +2.83 | +0.13 | +2.47 | +0.02 | 0.68 / 0.43 | no / no / no / no / yes |

**No variant flips a verdict.** Zero cost, 2x and 3x the cost (the 5 bps a side barely matter: the portfolios rebalance monthly and bitcoin's turnover is small), D+1 execution, RSST as study static-leverage/002's stand-in (SPY plus KMLM less cash and 0.99%) and bitcoin without the 0.25% fee leave H1, H4, H5 and H6 failing and H7 holding. Yearly rebalancing is the one that moves a number (the gain of 5% bitcoin goes to +6.06 points; a less frequent rebalance lets the bitcoin sleeve run in its good years, not isolated here), and the probability of H6's momentum sleeve reaches 0.76 with SPMO's fitted alpha (it was 0.43), still under the bar of 0.80.

**The gates** (the program's five required: PBO, deflated Sharpe, walk-forward, bootstrap and cost stress; the out-of-sample block is reported as an extra; PBO on the sixteen historical portfolios):

| Series | PBO | DSR p (family n) | Walk-forward | Passes | Required five pass |
|---|---|---|---|---|---|
| B4 | 0.223 | 0.286 | 7/8 | pbo, walk_forward, bootstrap, cost_stress, oos_block | no |
| B4_BTC5 | 0.223 | 0.142 | 7/8 | pbo, walk_forward, bootstrap, cost_stress | no |
| SAT | 0.223 | 0.115 | 7/8 | pbo, walk_forward, bootstrap, cost_stress, oos_block | no |
| FAC | 0.223 | 0.226 | 7/8 | pbo, walk_forward, bootstrap, cost_stress, oos_block | no |
| F5 | 0.223 | 0.213 | 8/8 | pbo, walk_forward, bootstrap, cost_stress, oos_block | no |
| SPY | 0.223 | 0.332 | 8/8 | pbo, walk_forward, bootstrap, oos_block | no |

**No portfolio passes all the required gates**: the deflated Sharpe's p (family n of 57; 0.12 to 0.33) is not under 0.05 for any, SPY included, and B4 plus 5% bitcoin also misses the out-of-sample block. The other four required gates pass for every portfolio except SPY's cost stress, which has no result (a buy-and-hold has no rebalancing cost to re-simulate); the PBO of 0.22 on 16 portfolios and the walk-forward (7 or 8 of 8 windows) say the ranking of the sixteen is not an artifact of one fit. The family's n of 57 counts 22 configurations of this study plus 35 legacy trials not rebuilt; the weights of the post are chosen among variants that are not counted, so the deflated Sharpe is a floor.

**Where it breaks.** The bitcoin window is 12 years, the first four of which are the strongest of bitcoin's life; the Monte Carlo draws blocks of 21 sessions from the same 12 years, so it cannot make a scenario that history does not contain except through S2 to S5; and the legs before 2018 (NTSX, GDE, RSST, AVUV, SPMO) are stand-ins. These are limits, not tests.

## What changed vs the original post

**Post #56** printed ten rows of numbers (CAGR, maximum drawdown, Sharpe for five portfolios on 2010-2026 and for five on 2000-2026, 30 cells in all, of which this study can compare 21 on the same window and 9 on a shorter one). The parity table runs the post's own components (the reference site's series are replaced: study return-stacking/002's proxy for MTUMSIM, VBRSIM and BTC-USD, an explicit drag of the weighted expense ratios) in the program's engine and in the rebuilt version (monthly, 5 bps a side). The tolerances registered for the parity are 0.5 points of CAGR, 2 points of drawdown and 0.05 of Sharpe, wider than study static-leverage/002's because bitcoin and momentum are other series, and are judged on the engine column; **of the 21 comparable cells 6 are within tolerance, of the 9 whose window differs 1**.

| Cell | Post | Engine (post's components) | Rebuilt (5 bps) | Kind | Within tolerance |
|---|---|---|---|---|---|
| SPY cagr, post_2010 | 0.147 | 0.149 | 0.149 | comparable | yes |
| SPY max_drawdown, post_2010 | -0.337 | -0.337 | -0.337 | comparable | yes |
| SPY sharpe, post_2010 | 0.893 | 0.816 | 0.816 | comparable | no |
| B4 cagr, post_2010 | 0.146 | 0.136 | 0.141 | comparable | no |
| B4 max_drawdown, post_2010 | -0.258 | -0.251 | -0.264 | comparable | yes |
| B4 sharpe, post_2010 | 1.091 | 0.940 | 0.926 | comparable | no |
| B4_BTC5 cagr, post_btc | 0.232 | 0.155 | 0.159 | window_differs | no |
| B4_BTC5 max_drawdown, post_btc | -0.273 | -0.277 | -0.290 | window_differs | yes |
| B4_BTC5 sharpe, post_btc | 1.472 | 0.962 | 0.940 | window_differs | no |
| SAT cagr, post_btc | 0.244 | 0.175 | 0.186 | window_differs | no |
| SAT max_drawdown, post_btc | -0.299 | -0.265 | -0.301 | window_differs | no |
| SAT sharpe, post_btc | 1.412 | 0.986 | 0.992 | window_differs | no |
| SAT_ZROZ cagr, post_btc | 0.255 | 0.188 | 0.198 | window_differs | no |
| SAT_ZROZ max_drawdown, post_btc | -0.336 | -0.300 | -0.337 | window_differs | no |
| SAT_ZROZ sharpe, post_btc | 1.351 | 0.976 | 0.978 | window_differs | no |
| B4 cagr, post_2000 | 0.123 | 0.112 | 0.116 | comparable | no |
| B4 max_drawdown, post_2000 | -0.290 | -0.291 | -0.302 | comparable | yes |
| B4 sharpe, post_2000 | 0.881 | 0.697 | 0.695 | comparable | no |
| FAC cagr, post_2000 | 0.127 | 0.116 | 0.123 | comparable | no |
| FAC max_drawdown, post_2000 | -0.377 | -0.341 | -0.378 | comparable | no |
| FAC sharpe, post_2000 | 0.836 | 0.674 | 0.684 | comparable | no |
| FAC_PRO cagr, post_2000 | 0.120 | 0.111 | 0.117 | comparable | no |
| FAC_PRO max_drawdown, post_2000 | -0.348 | -0.317 | -0.347 | comparable | no |
| FAC_PRO sharpe, post_2000 | 0.844 | 0.677 | 0.691 | comparable | no |
| FAC_ZROZ cagr, post_2000 | 0.128 | 0.117 | 0.124 | comparable | no |
| FAC_ZROZ max_drawdown, post_2000 | -0.433 | -0.399 | -0.433 | comparable | no |
| FAC_ZROZ sharpe, post_2000 | 0.774 | 0.629 | 0.638 | comparable | no |
| SPY cagr, post_2000 | 0.083 | 0.083 | 0.083 | comparable | yes |
| SPY max_drawdown, post_2000 | -0.552 | -0.551 | -0.551 | comparable | yes |
| SPY sharpe, post_2000 | 0.509 | 0.410 | 0.410 | comparable | no |

The engine's windows and the series, which is the part that does not match the post:

| Portfolio | Window of the engine | Engine CAGR / max DD / Sharpe | Rebuilt CAGR / max DD / Sharpe (daily) |
|---|---|---|---|
| SPY | 2010-07-20 to 2026-05-01 | 14.89% / -33.7% / 0.82 | 14.89% / -33.7% / 0.82 |
| B4 | 2010-07-20 to 2026-05-01 | 13.56% / -25.1% / 0.94 | 14.12% / -26.4% / 0.93 |
| B4_BTC5 | 2014-09-17 to 2026-05-01 | 15.45% / -27.7% / 0.96 | 15.91% / -29.0% / 0.94 |
| SAT | 2014-09-17 to 2026-05-01 | 17.51% / -26.5% / 0.99 | 18.57% / -30.1% / 0.99 |
| SAT_ZROZ | 2014-09-17 to 2026-05-01 | 18.75% / -30.0% / 0.98 | 19.79% / -33.7% / 0.98 |
| SPY | 2014-09-17 to 2026-05-01 | 13.67% / -33.7% / 0.71 | 13.67% / -33.7% / 0.71 |
| B4 | 2014-09-17 to 2026-05-01 | 12.37% / -25.1% / 0.78 | 12.85% / -26.4% / 0.77 |
| B4 | 2000-01-03 to 2026-05-01 | 11.21% / -29.1% / 0.70 | 11.64% / -30.2% / 0.69 |
| FAC | 2000-01-03 to 2026-05-01 | 11.64% / -34.1% / 0.67 | 12.31% / -37.8% / 0.68 |
| FAC_PRO | 2000-01-03 to 2026-05-01 | 11.10% / -31.7% / 0.68 | 11.71% / -34.7% / 0.69 |
| FAC_ZROZ | 2000-01-03 to 2026-05-01 | 11.75% / -39.9% / 0.63 | 12.40% / -43.3% / 0.64 |
| SPY | 2000-01-03 to 2026-05-01 | 8.27% / -55.1% / 0.41 | 8.27% / -55.1% / 0.41 |

**Why the cells differ.** (i) **Bitcoin before 2014-09-17 is not in the database** (the post's rows with bitcoin start in 2010-07-20 with the reference site's BTCSIM): B4 plus 5% bitcoin, SAT and SAT_ZROZ (9 cells) are on a window 4 years shorter and are marked `window_differs`; they cannot match by construction, and the post's 23.18% for B4 plus 5% bitcoin (2010-2026) is 15.5% (engine) to 15.9% (rebuilt) here (2014-2026). The gap of 7.7 points to the engine is mostly the four missing bitcoin years, but the other differences below are mixed into it, so I cannot split them: **the post's headline number cannot be reproduced without bitcoin's first four years.** (ii) **The Sharpe convention differs** (the post does not state it; this one is in excess of cash, daily in the parity): SPY's 0.893 against 0.816 is a convention gap, since the SPY CAGR and drawdown match within 0.2 points and 0.0. (iii) **B4 is 0.5 points of CAGR and 0.6 of drawdown away from the post** (rebuilt 14.12% and -26.4% against 14.64% and -25.8%; the engine with the post's components 13.56% and -25.1%), over 16 years of different stand-ins. (iv) **MTUMSIM is a proxy here**, and the post tested a 10% sleeve of MTUMSIM where this study holds 10% SPMO (with 5% FMTM in the "live" idea, which has 20 months of history and is not rebuilt). (v) **The post's no-bitcoin rows (2000+) are 0.3 to 0.7 points of CAGR higher than the rebuild** (B4 12.27% against 11.64%) and the engine's drawdowns for the factor portfolios are 3 to 4 points shallower than the post's, whereas the rebuilt ones match the post's (-37.8%, -34.7%, -43.3% against -37.7%, -34.8%, -43.3%); the ordering of the post's rows holds in the rebuild (FAC_ZROZ highest CAGR and deepest drawdown, B4 shallowest drawdown) except FAC_PRO against B4 (post 11.98% below B4's 12.27%; rebuilt 11.71% above 11.64%, a difference of 0.07 points). (vi) **End date**: the post's windows end on 2026-05-01; the study's own results run to 2026-11-27.

**Against the unpublished legacy draft** (base F5, Brazilian tax, vehicles, 2014-2026-10), which has no tolerance because the base, the tax and the vehicles differ; this study is on B4, without tax, and does not rebuild the vehicles or the Student t and Markov generators:

| Quantity | Legacy draft (F5, tax) | This study (B4, no tax) |
|---|---|---|
| CAGR of 5% bitcoin over 0% | +2.5 points (16.5% to 19.0%) | +2.81 (B4) |
| Sharpe gain of 5% bitcoin | +0.09 (0.92 to 1.01) | +0.13 |
| Bitcoin at gold's drift, gain over 0% | +0.9 points (16.5% to 17.4%) | +1.02 (B4_BTC5N) |
| Correlation of bitcoin with SPY, from 2014 / since 2020 | 0.20 / 0.35 to 0.41 (2020-2023, 2024 on) | 0.24 / 0.39 |
| Beta on the 1% worst days | +0.87 (t 2.5) | +1.45 (t 3.8) |
| Monte Carlo, 10 years: 5% against 0%, history / gold's drift / zero drift / death | +2.50 (97% ahead) / +0.86 (74%) / +0.31 (59%) / -0.39 (40%) | +2.87 (0.98) / +1.08 (0.80) / +0.57 (0.68) / -0.09 (0.48) |
| Chance of a drawdown below -40% in the joint crash, 2.5% bitcoin against 0% | +6.6 points | +2.0 (B4), +2 (F5) |
| Tail-rule cap without the joint crash, 10 / 16 years | 7.5% / 5% | 7.5% / 5% (B4); 5% / 5% (F5) |
| Tail-rule cap | 0% | 2.5% (B4 and F5, 10 years) |

The signs and the orders of magnitude agree, with the scenario gains here higher than the draft's. The two runs part on one scenario, the joint crash: **the draft's 2.5% raised the chance of a drawdown below -40% by 6.6 points, here by +2.0 on B4 and +2 on F5, and without that scenario the cap on B4 is the draft's (7.5% at 10 years, 5% at 16; on F5 5% and 5%).** On the data and the overlay of this study the cap is 2.5%; why the draft's overlay hits its base harder was not isolated (the draft's generators, base series and overlay construction differ).

## Conclusion / what I'd run

- **Bitcoin: the rule says 2.5%; my own reading, 2.5% to 5%, sized by its risk and not its weight.** A 5% satellite lifted B4 by 2.8 points a year over 12 years and, at gold's drift, by about 1 point; the registered rule gives 2.5%, 5% fails it by a quarter of a point on one cell (13 paths of 5,000), and 5% of weight is already 9% of the risk. I would not read the history as a forecast: two thirds of the gain is a drift of 49% a year that the data of 2014-2026 contains and a 10-year future need not.
- **Small-cap value and momentum: not justified one at a time on B4.** Small-cap value adds +0.16 points of CAGR and momentum -0.05, at probabilities below the bar (0.68 and 0.43) over 27 years, and together they deepen the drawdown by more than 7 points without bitcoin. With bitcoin the combination did lift the Sharpe over 2014-2026 (+0.1), in a period that favoured them (2020-2026). If I held a factor sleeve I would hold it for diversification of the equity legs and size it as a tilt, not as a source of CAGR.
- **ZROZ: it cost Sharpe in this window, it was the hedge in 2020 and 2008-09 and the main loss in 2022.** Replacing it with cash lifts B4's Sharpe from 0.71 to 0.88 (the 2022 rate shock), but the worst drawdowns of the satellite portfolios are the March 2020 low, where ZROZ helped (SAT -30.1% against -31.2% with cash), and cutting it to fund the satellites deepens that drawdown by 3.6 points for a similar Sharpe. In 2022, when rates rose, ZROZ is what made B4's worst drawdown (-26.4%). The post's worry about cutting ZROZ is right about the drawdown in an equity crash and not about the Sharpe.
- **What I would not conclude:** that bitcoin hedges (its tail beta is +1.45), that the post's 23% is a property of the stack (on this study's data, four years shorter, the same portfolio made 15.5% to 15.9%), or that the 2.5% cap is anything more than the output of a rule on a bootstrap of 12 years, in which one scenario (the joint crash) decides between 2.5% and 7.5% on B4.

## Caveats

- **The bars were fixed after reading post #56 and the legacy study** (H1, H4, H5, H7 after the post; H2, H3, H6, H8 after the legacy study), so they test the reconstruction; the family n of 57 is a floor for the deflated Sharpe, because the weights of the post are chosen among variants that are not counted.
- **The family's n is a floor.** The legacy ledger also records 8 configurations of a replication of an asset manager's 60/40 plus bitcoin paper under the same bitcoin-allocation study (a different base), which are not among the 35 legacy trials counted; the deflated Sharpe already fails, so this changes nothing here.
- **The bitcoin window is 12 years and starts in 2014.** The post's 2010-2014 bitcoin years are not in the data; the study's own bitcoin return is the strongest of its life in 2014-2017. IBIT is real only from 2024-01-11 (its first 12 months carried a waiver that halved the fee; the stand-in before it is charged the full 0.25%).
- **Stand-ins:** NTSX before 2018, GDE before 2022, RSST before 2023, AVUV before 2019 (VBRSIM, 3.04 points a year below the real AVUV since 2019: the small-cap value leg is probably conservative before then) and SPMO before 2015 (a beta on a factor, not the index). A series that did not exist is a model.
- **Historical-only tickers:** VBR, MTUM, FMTM, BTC-USD and FBTC are history or references in this study, not recommendations, and have no due diligence here.
- **The Monte Carlo** is a stationary bootstrap of the legs' own history (5,000 paths, 10 and 16 years); S4 and S5 are parametric overlays chosen by the legacy study and the Student t and Markov-switching generators are not rebuilt.
- **Tax and costs.** No tax (post #56 is American; the legacy draft's Brazilian tax is not applied), 5 bps a side at a monthly rebalance; the funds' expense ratios are inside their prices.
- **The Sharpe** is the monthly one in excess of cash; the post does not state its convention and the parity's Sharpe cells use a daily one, so they compare only loosely.
- **Statistics.** The tail beta uses White standard errors, not autocorrelation-robust; the bootstrap is paired and stationary on daily returns; rolling windows overlap.
- **The reference site** (the source of the post's simulated series) is not used.

## Reproduce

```sh
systemd-run --user --scope uv run python studies/static-leverage/005-satellites-btc-scv-momentum/src/run.py
```

Writes `results/summary.json`, `results/tables.md` and `assets/fig01` to `fig09` (the figures need Chrome through kaleido, which does not start under a pipe: run it in a `systemd-run --user --scope` or any ordinary terminal). Bars, windows, expense ratios and the family come from `meta.yaml`, committed before the first run; the run reproduces the summary and the figures byte for byte. It needs `oq-data sync` of the tickers of `meta.yaml` (`datasets.tickers`) and the Ken French factors (`MOM`). Offline tests: `uv run pytest studies/static-leverage/005-satellites-btc-scv-momentum/tests`.

## References

- Baur, D. and Lucey, B. (2010). Is gold a hedge or a safe haven? An analysis of stocks, bonds and gold. Financial Review 45(2) (the tail regression applied here to bitcoin).
- Politis, D. and Romano, J. (1994). The stationary bootstrap. Journal of the American Statistical Association 89(428); Bailey, D. and Lopez de Prado, M. (2014). The deflated Sharpe ratio. Journal of Portfolio Management 40(5).
- Jegadeesh, N. and Titman, S. (1993). Returns to buying winners and selling losers. Journal of Finance 48(1); Kenneth French's data library (daily MOM to 2026-09-30).
- Posts: r/ETFs 1t343kn (2026-05-04), and the unpublished draft of the earlier bitcoin-allocation study (context only). Studies static-leverage/000 (splice, schedule, the NTSX proxy), static-leverage/002 (B4, the expense-ratio rule, the RSST stand-in), return-stacking/001 (bitcoin on the market's calendar, the drift-neutral series, the paired bootstrap) and return-stacking/002 (the momentum proxy and the rolling comparisons); the issuers' and aggregators' pages of the due diligence table (2026-12-08).
