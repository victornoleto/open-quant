---
title: "Momentum ETFs over 32 years and eight recipes, the 2026 crash, the 50/50 blend and quality as a new leg"
slug: return-stacking/002-factor-etfs-momentum-and-quality
date: 2026-12-08
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/ETFs/comments/1xvjacz/momentum_etfs_compared_8_funds_8_different/
  id: 1xvjacz
  date: 2026-11-13
second_post:
  url: https://www.reddit.com/r/ETFs/comments/1d6db80/qualitymomentum_etfs_seeking_opinions/
  id: 1d6db80
  date: 2024-06-02
series: return-stacking
asset_class: [us-equity]
topics: [factor-investing, momentum, quality, etf-selection, proxy-validation]
related: [static-leverage/003-return-stacking-10626-mixes, static-leverage/004-ex-us-rolling-windows]
---

# Momentum ETFs over 32 years and eight recipes, the 2026 crash, the 50/50 blend and quality as a new leg

**TL;DR**

- **The quality half of this study is new: no post has numbers to compare it with.** Post #6 (2026-11-13) is replicated for momentum, with a parity table against its printed numbers; post #141 (2024-06-02) only asked which quality and momentum ETFs to own, so for QUAL, SPHQ, JQUA and QGRO the study is the first run, and the one thesis that post stated is tested out of sample (H9). Six of the nine registered bars pass (H1, H2, H3, H4, H7, H8); H5, H6 and H9 fail, and no portfolio passes the five required gates (PBO 0.802; deflated Sharpe for the family of 20 p = 0.153 to 0.343, SPY included). H1 to H6 were fixed after reading post #6 and the legacy note, so they test the reconstruction; H7 to H9 are new.
- **Momentum beat the market over 32 years, with no clear winner, on a proxy.** From 1994-06-01 to 2026-11-27 SPMO made 13.20% a year and MTUM 12.37%, against 10.81% for SPY (H1 passes: +2.4 and +1.6 points, the two 0.8 points apart). Before each launch the funds are SPY plus a beta on Ken French's MOM factor, less the fee, so this part of the comparison measures the factor, not the index recipes; the bootstrap probability that SPMO beats SPY is 0.952 and MTUM 0.835.
- **SPMO's lead is real and recent, and the long history says leads rotate.** With both funds real (2015-10-12 to 2026-11-27) SPMO beats MTUM by +3.38 points a year (probability 0.965, interval +0.3 to +6.6), ahead in every year from 2021 to 2026 and by +8.4 and +6.1 points a year on either side of MTUM's rule change (H2 and H3 pass). On the proxy MTUM is ahead of SPMO in 60% of 5-year windows, in the real period in 17%.
- **The eight momentum funds are two families, and they did not all fall together.** SPMO's closest fund by weekly active return is MTUM (0.75); the mean correlation within a family is 0.70 against 0.61 between them (H4 passes). In the 2026 crash FDMO and JMOM fell only 9.5% and 8.0% from the June peak by the end of July, under the 10% bar, so H5 fails; by early November every one of the eight was down 12.9% or more while SPY was down 3.0%.
- **The 50/50 SPMO/MTUM blend is a middle path, not a free lunch (H6 fails by a hair), and quality is a different bet rather than a better one.** The blend made 12.80% with a drawdown of -47.4%, MTUM's -46.6% being the shallower of the two (bar: no deeper). Ken French's RMW is a real premium (t = 3.15, H7 passes) but QUAL, SPHQ, JQUA and QGRO made 13.0% to 14.1% against SPY's 13.6% from 2018-09 (no interval clears zero); their active returns are on average weakly related to momentum's (0.11 against 0.70 within momentum; QGRO is the exception, 0.27 to 0.68 with the large momentum funds) and by early November they had fallen less than any momentum fund (-1.7% to 9.8% from the June peak against 12.9% to 27.3%; a negative fall is a gain; H8 passes). The post's thesis that the S&P 500 filtered SPHQ is the best quality fund fails (JQUA, not SPHQ, led after 2024-06; H9 fails), while its momentum half holds (SPMO first).

## Why

Post #6 (r/ETFs, 2026-11-13) compared eight US momentum ETFs, "8 funds, 8 different recipes", on 32 years of simulated history and reported that SPMO and MTUM both beat the S&P 500, that SPMO had led strongly since 2021, that MTUM's lag was not its new rules, that the funds form two families and that all of them fell in the 2026 crash, and recommended a 50/50 blend of the two as a default momentum sleeve ("the price of not knowing in advance"). Post #141 (r/ETFs, 2024-06-02) was a question, "quality/momentum ETFs, seeking opinions", listing QUAL, SPHQ, JQUA and QGRO next to MTUM, SPMO, JMOM, VFMO and QMOM and arguing that the S&P 500 filtered funds (SPHQ, SPMO) had proved better. This study replicates the first on the program's data with the long history made explicit, and applies the same recipe to the quality funds. **The quality half has no post with numbers to compare against**; the only claim to test is the thesis of #141, written down as H9 before any run on a quality fund.

## Data & method

**Series.** Everything is read through `oq_data.store` and `oq_tools.core.backtest.load_prices`, total return. SPY is the real fund (1993-01-29 on), cash is `CASHX`. Of the funds of the posts, SPMO (2015-10-12), MTUM (2013-04-18), QUAL (2013-07-18), SPHQ (2005-12-06), QGRO (2018-09-12) and VFMO (2018-02-15) were in the database; FDMO, JMOM, PDP, QMOM, FMTM, GARP, AVLV and JQUA were synced from Tiingo for this study (first dates in `meta.yaml`). Tiingo lacks one session in the middle of three of them (2018-05-24 for JMOM and JQUA, 2016-03-18 and 2016-11-25 for QMOM); each of those carries the previous close for that one day, listed in the summary under `data.filled_sessions`. The last session is 2026-11-27 (the Tiingo series run to 2026-12-07 and IWM ends on 2026-11-20 in the database).

**There is no simulated history of these funds here.** The reference site's SPMOSIM, MTUMSIM, QUALSIM and SPHQSIM are not in the database, and its sync spends credits that this work does not use. Instead SPMO and MTUM have a proxy before launch built on Ken French's momentum factor, and QUAL and SPHQ on his profitability factor (RMW, added to the `ken_french` provider for this study: the 5-factor daily file, of which only RMW and CMA are written, so SMB and HML still come from the 3-factor file). For each of the four the active return against SPY is regressed on the factor with an intercept over the real fund's life up to 2026-09-30 (the end of the factor files); the **base proxy** sets the intercept to zero and charges the fund's expense ratio, r = r_SPY + beta F - ER/252 (ER 0.13% SPMO, 0.15% MTUM, QUAL and SPHQ), because the fitted intercept is the 2013-2026 regime that the study questions; the **robustness variant** keeps the fitted intercept and charges no extra fee. The real fund is spliced on the proxy at its first session.

| Fund | Factor | Fit from | Beta | Alpha a year | R² | Monthly corr. | Monthly TE | Real CAGR | Proxy, no alpha | Proxy, fitted alpha | SPY CAGR |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SPMO | MOM | 2015-10-13 | 0.313 | 3.2% | 0.243 | 0.916 | 7.2% | 19.22% | 15.78% | 19.66% | 14.77% |
| MTUM | MOM | 2013-04-19 | 0.386 | 0.2% | 0.457 | 0.923 | 6.6% | 15.92% | 16.02% | 16.44% | 14.56% |
| QUAL | RMW | 2013-07-19 | 0.075 | -0.5% | 0.029 | 0.981 | 2.8% | 13.60% | 14.02% | 13.60% | 14.02% |
| SPHQ | RMW | 2005-12-07 | 0.142 | -1.4% | 0.018 | 0.899 | 6.8% | 9.87% | 11.32% | 9.93% | 11.03% |

The factor explains little of SPMO's daily active return (R2 0.24, beta 0.31) and almost none of QUAL's and SPHQ's (R2 0.03 and 0.02). The base proxy under-states SPMO's real life (15.78% against 19.22%; the fitted intercept is 3.2% a year) and is close for MTUM (16.02% against 15.92%); for QUAL and SPHQ it is SPY less a fee with a small tilt. **The limit:** before 2013 the SPMO minus MTUM gap is (beta_SPMO - beta_MTUM) x MOM, so the proxy reconstructs the slope on the factor and not the recipes of the two indexes; the 1994-2013 part of the SPMO against MTUM comparison tests the slope, not the recipes. FDMO, JMOM, PDP, VFMO, QMOM, FMTM, GARP, JQUA and QGRO have no proxy and are used only from their first session.

**Windows** (the first session of each is its base day): `long` 1994-06-01 to 2026-11-27 (`long_post` stops at 2026-11-12, the session before the post), `live` 2015-10-12 on (SPMO and MTUM both real), `etf8` 2018-02-15 on (the seven momentum funds with history; FMTM alone in its own window from 2025-03-20), `quality` 2018-09-12 on, `oos141` from 2024-05-31 (the last session before post #141 was written, so the window is the 2.5 years that follow it), the two rule periods of MTUM and three sub-periods. **Metrics:** CAGR over calendar days; volatility from daily returns times the square root of 252; the post's Sharpe (no risk-free rate, daily) and the Sharpe in excess of `CASHX`; maximum drawdown from daily closes; weekly (Friday) active return against SPY, its correlation and tracking error times the square root of 52; the stationary bootstrap of the CAGR gap on paired daily returns (mean block 63 sessions, 5,000 draws, seed 0, 90% interval). **Blends** are two funds at 50/50 restored at the last session of each year, 5 bps a side, no tax (the posts are those of an American investor), through the program's simulator. **Pre-registration:** `meta.yaml` was committed with the hypotheses, bars, trial family (18 configurations; 20 in the family with the two the legacy note looked at and this study does not rebuild) and power before the first run; nothing in it changed after.

## Momentum: the long run and the factor

The factor first. Ken French's MOM, the monthly mean over 1926-11 to 2026-09, is 7.03% a year with t = 4.63, and 13.3% of its 10-year windows have a negative mean (the 20-year windows: 2.9%). AQR's own monthly US momentum series (1927-01 to 2026-02) agrees: correlation 0.92 with Ken French's over 1190 months, 7.93% a year, t = 5.06. RMW, the profitability factor, is the quality side: 3.13% a year, t = 3.15, 7.8% of its 10-year windows below zero. Both clear the t = 2 bar (H7 passes). A premium of this size has long droughts, which is why the next sections look at windows.

| Factor | Window | Months | Mean a year | t | 10-year windows below zero |
|---|---|---:|---|---|---|
| MOM | 1926-11-03 to 2026-09-30 | 1199 | 7.03% | 4.63 | 13.3% |
| RMW | 1963-07-01 to 2026-09-30 | 759 | 3.13% | 3.15 | 7.8% |
| AQR_momentum | 1927-01 to 2026-02 (corr. with MOM 0.92) | 1190 | 7.93% | 5.06 | 3.9% |

![Ken French momentum and profitability premia, mean of the last ten years](assets/fig07-factor-premia.png)

Over the long window:

| Series | CAGR | Vol | Sharpe (no rf) | Sharpe (excess of CASHX) | Max DD | Growth of 1 |
|---|---|---|---|---|---|---|
| SPMO | 13.20% | 19.3% | 0.74 | 0.61 | -48.2% | 56 |
| MTUM | 12.37% | 19.8% | 0.69 | 0.56 | -46.6% | 44 |
| SPY | 10.81% | 18.8% | 0.64 | 0.51 | -55.2% | 28 |
| QUAL | 10.91% | 18.7% | 0.65 | 0.52 | -54.3% | 29 |
| SPHQ | 10.42% | 18.7% | 0.62 | 0.49 | -57.8% | 25 |

![Growth of 1, SPMO, MTUM, the blend and SPY](assets/fig01-growth-long.png)

SPMO and MTUM each beat SPY by more than 1 point a year and are within 1 point of each other, so H1 passes (+2.39, +1.56 and +0.83 points). The bootstrap is more modest than the point estimates: P(SPMO > SPY) = 0.952 with a 90% interval of +0.0 to +4.8 points, P(MTUM > SPY) = 0.835 (-1.1 to +4.1), P(SPMO > MTUM) = 0.879. The bars are registered as point estimates; the intervals say that the "no clear winner" half is the safer reading. Over the periods the post splits:

| Period | SPMO | MTUM | SPY | SPMO − MTUM (pp) |
|---|---|---|---|---|
| 1994-2004 | 15.1% | 15.9% | 11.4% | -0.9 |
| 2005-2014 | 8.3% | 8.1% | 7.7% | +0.2 |
| last 12 months | 4.1% | 2.0% | 7.8% | +2.1 |
| 2015-10 to now (both real) | 16.8% | 13.4% | 14.1% | +3.4 |
| 2020-12-01 to 2024-02-29 | 14.5% | 6.2% | 12.3% | +8.4 |
| 2024-03-01 to 2026-11-27 | 18.9% | 12.7% | 15.0% | +6.1 |

The "last 12 months" row is not comparable with the post's: it starts on 2025-11-28 (registered) and runs to 2026-11-27, through the November fall (see the crash section), where the post's window ended on 2026-11-12.

## Who leads, and does it rotate

| Measure | Long (proxy before launch) | Live (both real) |
|---|---|---|
| 5-year windows with MTUM ahead of SPMO | 60% | 17% |
| Calendar years SPMO ahead / MTUM ahead | 14 / 18 | 8 / 4 |
| 5-year gap SPMO − MTUM today (pp a year) | +7.7 | +7.7 |
| Largest calendar-year gap SPMO − MTUM (pp) | +12.9 in 2024 | +12.9 in 2024 |
| Largest gap before 2021 (pp) | +4.7 in 2009 | +2.5 in 2016 |
| Largest 5-year gap before 2021 (pp a year, window end) | +1.9 (2013-11-22) | — |
| SPMO behind SPY in 5-year windows | 20% | 12% |
| MTUM behind SPY in 5-year windows | 34% | 71% |
| SPMO / MTUM ahead of RSP in 5-year windows | — | 97% / 57% |

In the real period SPMO leads, and the lead is the largest of the sample: the 5-year gap is +7.7 points a year today and the largest calendar-year gap is +12.9 points in 2024. The proxy tells a different story over 1994-2026: MTUM ahead in 60% of 5-year windows and in 18 of 32 calendar years against 14 for SPMO, with the largest calendar-year gap before 2021 only +4.7 points (2009) and the largest 5-year gap before 2021 +1.9 points a year (window ending 2013-11-22). The post's "previous record" of +5.7 points in 2000, followed by about eight years of MTUM leading, is a peak of the 5-year gap in its simulated indexes; the proxy does not reproduce it (it has MTUM ahead in 2000). Because the proxy gap is (beta_SPMO - beta_MTUM) x MOM, with beta 0.31 for SPMO and 0.39 for MTUM, MTUM leads on the proxy whenever MOM is positive: the long-history "rotation" is MOM's sign times a fixed difference of 0.07, not a rotation of recipes. With the fitted intercept (robustness) the proxy gives SPMO a lead in 89% of 5-year windows instead; the intercept is the whole regime question.

![Return gap over every 5-year window](assets/fig02-rolling5y-diff.png)

Calendar years in the real period (2015 and 2026 are partial):

| Year | SPMO | MTUM | SPY | SPMO − MTUM (pp) |
|---|---|---|---|---|
| 2015 | 2.8% | 3.6% | 1.8% | -0.8 |
| 2016 | 7.4% | 4.9% | 12.0% | +2.5 |
| 2017 | 27.8% | 37.6% | 21.7% | -9.9 |
| 2018 | -0.9% | -1.8% | -4.6% | +0.9 |
| 2019 | 25.9% | 27.5% | 31.2% | -1.5 |
| 2020 | 28.3% | 29.9% | 18.4% | -1.6 |
| 2021 | 22.6% | 13.4% | 28.7% | +9.3 |
| 2022 | -10.5% | -18.3% | -18.2% | +7.8 |
| 2023 | 17.6% | 9.2% | 26.2% | +8.4 |
| 2024 | 45.8% | 32.9% | 24.9% | +12.9 |
| 2025 | 26.6% | 22.2% | 17.7% | +4.4 |
| 2026 | 4.5% | 1.7% | 7.6% | +2.9 |

![SPMO minus MTUM by calendar year](assets/fig03-calendar-diff.png)

**H2 passes:** SPMO beats MTUM by +3.38 points a year from 2015-10-12 (bar 2.0), and is ahead in each of 2021 to 2026 (+9.3, +7.8, +8.4, +12.9, +4.4, +2.9 points; 2026 to 2026-11-27). The bootstrap probability is 0.965 with an interval of +0.3 to +6.6 points. **H3 passes:** from 2020-12-01 to 2024-02-29 SPMO made 14.5% and MTUM 6.2% (SPY 12.3%), and from 2024-03-01 to 2026-11-27 18.9% against 12.7% (SPY 15.0%): MTUM lags under both rules. MTUM was behind SPY in 71% of 5-year windows in the real period, SPMO in 12%; SPMO beat the equal-weight RSP in 97% of 5-year windows and MTUM in 57%.

**Drawdowns.** On the proxy the two funds' maximum drawdown is a factor slope on SPY's (the post's -62% for SPMO, from the reference site's simulated index, is not reproduced; see What changed). In the real period it is -31.2% for SPMO and -34.1% for MTUM against -33.7% for SPY.

| Fund | Max DD, long (proxy) | Years to recover the max DD (long) | Longest time below a peak (long, years) | Longest from | Max DD, live | 2022 | 2023 |
|---|---|---|---|---|---|---|---|
| SPMO | -48.2% | 4.9 | 5.7 | 2000-03 | -31.2% | -10.5% | 17.6% |
| MTUM | -46.6% | 4.9 | 5.5 | 2000-03 | -34.1% | -18.3% | 9.2% |
| SPY | -55.2% | 4.9 | 6.6 | 2000-03 | -33.7% | -18.2% | 26.2% |

![Drawdowns](assets/fig04-drawdowns.png)

## The eight recipes in the data

Seven funds have history from 2018-02-15 (VFMO is the last to launch); FMTM only from 2025-03-20.

| Fund | CAGR | Vol | Beta | Corr. SPY | Tracking error | Max DD | CAGR − SPY (pp) |
|---|---|---|---|---|---|---|---|
| SPMO | 16.3% | 22.2% | 1.01 | 0.86 | 9.9% | -31.2% | +2.8 |
| MTUM | 11.3% | 23.4% | 1.07 | 0.87 | 10.9% | -34.1% | -2.3 |
| FDMO | 12.5% | 20.9% | 1.03 | 0.94 | 6.6% | -33.9% | -1.0 |
| JMOM | 13.9% | 20.5% | 1.00 | 0.93 | 6.3% | -34.3% | +0.4 |
| PDP | 10.3% | 23.6% | 1.10 | 0.88 | 10.5% | -34.7% | -3.2 |
| VFMO | 12.8% | 23.6% | 1.04 | 0.84 | 11.5% | -38.4% | -0.8 |
| QMOM | 10.0% | 28.2% | 1.13 | 0.76 | 18.0% | -39.1% | -3.5 |
| SPY | 13.5% | 19.1% | 1.00 | 1.00 | — | -33.7% | +0.0 |
| RSP | 11.0% | 19.2% | 0.94 | 0.93 | 7.0% | -39.0% | -2.6 |

FMTM over its own life (2025-03-20 to 2026-11-27):

| Fund | CAGR | Vol | Tracking error | Max DD |
|---|---|---|---|---|
| SPMO | 18.5% | 27.0% | 13.6% | -26.8% |
| MTUM | 14.5% | 28.2% | 14.6% | -30.0% |
| FDMO | 16.0% | 22.8% | 7.5% | -19.7% |
| JMOM | 18.8% | 20.9% | 6.7% | -17.0% |
| PDP | 13.2% | 25.9% | 12.6% | -23.1% |
| VFMO | 18.8% | 25.3% | 11.2% | -22.2% |
| QMOM | 6.2% | 26.1% | 12.4% | -23.9% |
| FMTM | 26.5% | 24.4% | 14.5% | -18.4% |
| SPY | 17.5% | 17.9% | — | -13.7% |

Only SPMO and JMOM beat SPY from 2018-02, by +2.8 and +0.4 points a year; the stationary bootstrap does not call any of the seven different from SPY (the probabilities run from 0.157 to 0.770). The families come from the weekly active return against SPY:

| Measure | Value |
|---|---|
| SPMO's most correlated fund (2018-02 to 2026-11) | MTUM |
| Active-return correlation SPMO–MTUM | 0.75 |
| Active-return correlation SPMO–FDMO | 0.68 |
| Active-return correlation SPMO–JMOM | 0.54 |
| Active-return correlation SPMO–PDP | 0.47 |
| Active-return correlation SPMO–VFMO | 0.44 |
| Active-return correlation SPMO–QMOM | 0.44 |
| Mean correlation within a family (large 4, small 3) | 0.70 (9 pairs) |
| Mean correlation between the families | 0.61 (12 pairs) |
| FMTM's life: SPMO–MTUM / FMTM–SPMO / FMTM–PDP | 0.92 / 0.12 / 0.61 |
| FMTM's active return explained by MTUM, RSP and QUAL (R²) | 0.21 |
| Active vs IWM−SPY (7 funds, range) | -0.11 to 0.62 |
| Active vs RSP−SPY: SPMO / MTUM | -0.37 / -0.34 |
| Active vs AVUV−SPY: SPMO / MTUM (2021-10 on) | -0.10 / -0.04 |
| Active vs AVLV−SPY: SPMO / MTUM (2021-10 on) | -0.01 / -0.00 |
| VFMO against VTI since 2021: weekly correlation / deviation a year | 0.87 / 10.7% |

![Correlation of the weekly active returns](assets/fig06-active-correlation.png)

**H4 passes**: SPMO's closest fund is MTUM and the mean correlation within a family (0.70, 9 pairs) is above the mean between them (0.61, 12 pairs). The grouping is the post's, taken as given: the large, cap-weighted group (SPMO, MTUM, FDMO, JMOM) and the smaller or equal-weight group (VFMO, PDP, QMOM). (`meta.yaml` labels the first group "large and equal-weight", a slip of the pre-registration that is left as committed; the post says cap-weighted, and the groups are the same.) The pair SPMO-QMOM (0.44) is what the grouping is for. FMTM is its own thing: in its life its active return is correlated 0.12 with SPMO's and 0.61 with PDP's, and MTUM, RSP and QUAL together explain only 0.21 of it (88 weeks).

What the funds load on, in daily regressions of each fund's active return on the five Ken French factors over the fund's own life (the t-statistic of MOM and RMW in brackets, classical, with no autocorrelation correction):

| Fund | Window | MOM | RMW | SMB | HML | CMA | R² |
|---|---|---|---|---|---|---|---|
| SPMO | 2015-10 to 2026-09 | +0.29 (+25) | -0.17 (-7) | -0.07 | -0.02 | +0.01 | 0.26 |
| MTUM | 2013-04 to 2026-09 | +0.37 (+50) | -0.29 (-19) | -0.02 | -0.00 | -0.12 | 0.54 |
| FDMO | 2016-09 to 2026-09 | +0.23 (+45) | -0.15 (-14) | +0.09 | -0.05 | -0.09 | 0.59 |
| JMOM | 2017-11 to 2026-09 | +0.12 (+13) | -0.17 (-9) | +0.10 | -0.03 | -0.06 | 0.19 |
| PDP | 2007-03 to 2026-09 | +0.29 (+42) | -0.24 (-16) | +0.27 | +0.06 | -0.30 | 0.40 |
| VFMO | 2018-02 to 2026-09 | +0.41 (+42) | -0.35 (-17) | +0.56 | +0.21 | -0.10 | 0.62 |
| QMOM | 2016-01 to 2026-09 | +0.56 (+37) | -0.39 (-12) | +0.57 | +0.14 | -0.19 | 0.45 |
| FMTM | 2025-03 to 2026-09 | +0.56 (+12) | -0.26 (-3) | +0.23 | +0.36 | -0.09 | 0.41 |
| QUAL | 2013-07 to 2026-09 | -0.03 (-8) | +0.11 (+12) | +0.02 | -0.06 | +0.00 | 0.08 |
| SPHQ | 2005-12 to 2026-09 | +0.13 (+18) | +0.19 (+13) | +0.16 | -0.03 | +0.06 | 0.13 |
| JQUA | 2017-11 to 2026-09 | -0.02 (-2) | +0.02 (+1) | +0.03 | -0.01 | +0.15 | 0.03 |
| QGRO | 2018-09 to 2026-09 | +0.08 (+8) | -0.11 (-5) | +0.24 | -0.17 | -0.15 | 0.30 |

Every momentum fund loads on MOM (from +0.12 for JMOM to +0.56 for QMOM and FMTM) and negatively on RMW; the small-cap funds (VFMO, QMOM, PDP) carry SMB of +0.27 to +0.57. SPMO's R2 (0.26) is lower than MTUM's (0.54) and FDMO's (0.59): a smaller part of its active return is the factor's. VFMO against the total market since 2021: weekly correlation 0.87, deviation 10.7% a year.

## The 2026 crash

The June 2026 peak is the highest close of that month for each fund; the fall is the lowest close in each window over that peak (the fund's own peak date is in the table).

| Fund | Peak (June 2026) | Fall, end of July | Fall, early November |
|---|---|---|---|
| SPMO | 2026-06-22 | 15.6% | 24.1% |
| MTUM | 2026-06-22 | 18.0% | 27.3% |
| FDMO | 2026-06-30 | 9.5% | 14.3% |
| JMOM | 2026-06-30 | 8.0% | 12.9% |
| PDP | 2026-06-22 | 17.6% | 19.3% |
| VFMO | 2026-06-30 | 14.0% | 19.8% |
| QMOM | 2026-06-02 | 12.8% | 19.9% |
| FMTM | 2026-06-30 | 15.4% | 16.0% |
| GARP | 2026-06-01 | 7.7% | 12.6% |
| QUAL | 2026-06-30 | 1.6% | -0.1% |
| SPHQ | 2026-06-30 | 7.6% | 9.8% |
| JQUA | 2026-06-30 | 1.5% | -1.7% |
| QGRO | 2026-06-15 | 5.2% | 7.2% |
| SPY | 2026-06-02 | 3.7% | 3.0% |
| RSP | 2026-06-29 | 0.5% | -1.8% |

![Fall from the June 2026 peak](assets/fig05-crash-2026.png)

**H5 fails.** At the end of July FDMO (9.5%) and JMOM (8.0%) had fallen less than the 10% bar, the other six momentum funds between 12.8% and 18.0%; SPY fell 3.7%. By early November all eight are down 12.9% to 27.3% and SPY is down 3.0%, so at the second point the bar would have held; the registered statement is both points. JMOM and FDMO fell least at both points; at the November point MTUM and SPMO fell most. The equal-weight RSP's lowest close in early November was 1.8% above its June peak.

## The 50/50 blend

| Series | CAGR | Max DD | Worst 5 years a year | 5-year windows behind SPY | Sharpe (no rf) |
|---|---|---|---|---|---|
| SPMO | 13.20% | -48.2% | -4.5% | 20% | 0.74 |
| MTUM | 12.37% | -46.6% | -3.6% | 34% | 0.69 |
| QUAL | 10.91% | -54.3% | -8.0% | 30% | 0.65 |
| SPHQ | 10.42% | -57.8% | -9.9% | 47% | 0.62 |
| SPY | 10.81% | -55.2% | -8.4% | 0% | 0.64 |
| BLEND_SM | 12.80% | -47.4% | -4.1% | 24% | 0.72 |
| BLEND_QQ | 10.70% | -55.6% | -8.8% | 49% | 0.65 |
| BLEND_MQ | 12.12% | -51.2% | -6.2% | 16% | 0.71 |

![The blends](assets/fig10-blends.png)

**H6 fails, narrowly.** The blend's CAGR (12.80%) is above the mean of the two funds' less 0.5 point (12.28%), but its maximum drawdown (-47.37%) is 0.79 points deeper than MTUM's (-46.58%), the less deep of the two. The blend's drawdown lies between its legs' (-48.2% and -46.6%), as a blend of two funds that fall in the same weeks does; the bar asked for no worse than the better leg, which would need a diversification gain, and the two proxy legs (one factor, one beta each) move together too closely for one. Its worst 5 years (-4.1% a year) also lies between its legs' (-4.5% and -3.6%), and it is behind SPY in 24% of 5-year windows (SPMO 20%, MTUM 34%). In the real period:

| Series | CAGR | Max DD | Worst 5 years a year | 5-year windows behind SPY |
|---|---|---|---|---|
| SPMO | 16.79% | -31.2% | 8.2% | 12% |
| MTUM | 13.41% | -34.1% | 4.3% | 71% |
| QUAL | 13.49% | -34.1% | 7.4% | 88% |
| SPHQ | 13.87% | -31.6% | 8.3% | 48% |
| SPY | 14.07% | -33.7% | 8.5% | 0% |
| BLEND_SM | 15.13% | -32.6% | 6.4% | 30% |
| BLEND_QQ | 13.69% | -32.8% | 7.9% | 72% |
| BLEND_MQ | 15.24% | -32.6% | 8.1% | 15% |
| SPMO (from 2019-09-26) | 18.13% | -31.2% | 13.8% | 0% |
| AVUV (from 2019-09-26) | 14.65% | -49.4% | 8.3% | 41% |
| SPY (from 2019-09-26) | 14.93% | -33.7% | 9.6% | 0% |
| BLEND_MV (from 2019-09-26) | 16.76% | -38.4% | 11.4% | 0% |

Since 2015-10 the blend made 15.13% against SPMO's 16.79% (the post's 16.1% against 17.7% on its window): you give up 1.7 points of a lead that the bootstrap puts at 0.97 to be real, and the drawdown is no better (-32.6% against -31.2%). Value as the partner (the post's suggestion, from 2019-09-26, 7.2 years) made 16.76% against SPMO's 18.13% over those years and has a drawdown 7.2 points deeper (-38.4% against -31.2%).

## Quality: the same recipe (new, no post to compare)

**Nothing here has a post to be compared with.** Post #141 has no numbers of its own; the table of its images stops at 2024-05. All results of this section are first runs, with bars fixed before they were seen.

*The factor.* RMW has a positive mean since 1963-07 with t = 3.15 and is below zero in 7.8% of its 10-year windows: a smaller and steadier premium than momentum's (3.13% a year against 7.03%).

*The funds*, September 2018 to November 2026, all real:

| Fund | CAGR | Vol | Sharpe (no rf) | Max DD | Tracking error | Fall, early Nov |
|---|---|---|---|---|---|---|
| QUAL | 13.0% | 19.3% | 0.73 | -34.1% | 3.4% | -0.1% |
| SPHQ | 13.8% | 19.5% | 0.76 | -31.6% | 5.1% | 9.8% |
| JQUA | 14.1% | 18.2% | 0.82 | -32.9% | 3.7% | -1.7% |
| QGRO | 13.4% | 22.5% | 0.67 | -32.5% | 8.6% | 7.2% |
| SPY | 13.6% | 19.4% | 0.76 | -33.7% | — | 3.0% |
| RSP | 11.0% | 19.6% | 0.63 | -39.0% | — | -1.8% |

![The four quality ETFs and the S&P 500](assets/fig08-quality-growth.png)

None of the four differs from SPY in a way the bootstrap can see: the probabilities that each beats SPY run from 0.309 to 0.616. In the real period from 2015-10 QUAL made 13.49% and SPHQ 13.87% against SPY's 14.07%, and QUAL was behind SPY in 88% of 5-year windows. On the 32-year proxy, QUAL made 10.91% and SPHQ 10.42% against 10.81%: for these two the proxy is SPY less a fee with a thin RMW tilt (R2 0.03 and 0.02), and the table above says no more than that. Their loadings (table in the previous section) are small: QUAL +0.11 and JQUA +0.02 on RMW, SPHQ +0.19 (with +0.13 on MOM), QGRO -0.11: the quality funds hardly load on Ken French's profitability factor.

*Families, and quality against momentum.* Within the four quality funds the active returns are weakly related (0.29 on average; QUAL-SPHQ 0.41, QUAL-JQUA 0.45, SPHQ-JQUA 0.42, QGRO with the others 0.11 to 0.19): QUAL, SPHQ and JQUA form a family, and QGRO (growth tilted, 187 stocks) a different bet.

| Measure | Value |
|---|---|
| Mean active correlation, quality × large momentum (16 pairs) | 0.11 |
| Mean active correlation within the large momentum family (6 pairs) | 0.70 |
| Mean active correlation within the four quality funds (6 pairs) | 0.29 |
| SPHQ − QUAL CAGR (2013-07-18 to 2026-11-27) | +0.20 pp a year |
| 5-year windows with SPHQ ahead of QUAL | 73% |
| Calendar years SPHQ ahead / QUAL ahead | 7 / 7 |
| Largest early-November fall among the four quality funds | 9.8% |
| Smallest early-November fall among the eight momentum funds | 12.9% |

**H8 passes on both counts**: the mean correlation between a quality fund and a large momentum fund is 0.11, against 0.70 within the momentum family, and in early November the quality funds' largest fall (9.8%, SPHQ) is below the momentum funds' smallest (12.9%, JMOM). The blend SPMO/QUAL (BLEND_MQ) is the registered way to use the partnership: in the real period it made 15.24% with volatility 18.0% and a drawdown of -32.6%, against SPMO's 16.79%, 20.4% and -31.2% (table above): lower risk at lower return, a drawdown that is no shallower. SPHQ against QUAL, since QUAL's launch: SPHQ made +0.20 points a year more, led in 73% of 5-year windows and in 7 of 14 calendar years: the leadership rotates year by year (the same-recipe blend SPHQ/QUAL made 13.69% in the real period).

*The thesis of post #141 after it was written.* From 2024-05-31 to 2026-11-27:

| Fund | Kind | CAGR | Max DD |
|---|---|---|---|
| SPMO | momentum | 19.2% | -26.8% |
| JMOM | momentum | 17.2% | -19.5% |
| JQUA | quality | 17.0% | -16.8% |
| SPY | benchmark | 15.2% | -18.8% |
| FDMO | momentum | 14.4% | -21.9% |
| VFMO | momentum | 14.2% | -24.4% |
| MTUM | momentum | 14.0% | -30.0% |
| SPHQ | quality | 13.7% | -16.6% |
| QUAL | quality | 12.9% | -18.0% |
| QGRO | quality | 12.1% | -23.8% |
| PDP | momentum | 11.1% | -23.8% |
| QMOM | momentum | 4.8% | -26.5% |

**H9 fails.** SPHQ (13.7%) beats QUAL (12.9%) and QGRO (12.1%) but not JQUA (17.0%), the fund the post called Gold rated; on the momentum side SPMO (19.2%) beats MTUM, JMOM, VFMO and QMOM, so that half holds. The window is 2.5 years: the bootstrap gives SPMO over MTUM 0.966 and the rest between 0.218 and 0.936, with intervals as wide as 20 points a year. This is a low-power test, as registered.

## Due diligence of the twelve funds (read on 2026-12-08)

The report compares these funds and ends up preferring some, so each gets a line. Sources are the issuers' own pages where the search reached them and aggregator pages (Pensions & Investments, Schwab, Yahoo Finance, StockAnalysis, ETF Central) where it did not; the as-of date of each figure is given and the figures of different pages do not always match. Several asset figures are dated 2026-07-17 (SPMO, JMOM, PDP, JQUA, QGRO), about five months before the read date and older than a month, because no fresher page was reachable: treat them as orders of magnitude; none of them feeds a test. Sources marked "undated" show no as-of date. Nothing here is a recommendation.

| Fund | Issuer, index or method | Expense ratio | Assets | Holdings | Last change | Closure risk | Source |
|---|---|---|---|---|---|---|---|
| SPMO | Invesco; S&P 500 Momentum Index, the ~100 S&P 500 stocks with the highest momentum scores, semi-annual reconstitution; sources disagree on the weights (market cap times score, or inverse volatility) and the primary S&P document was not read | 0.13% | about $20.9 billion (2026-07-17) | 97 | none found | low | etf.pionline.com/fund/SPMO (2026-07-17); tradingview.com (2026-12) |
| MTUM | iShares (BlackRock); MSCI USA Momentum SR Variant Index; a forward stock split took effect 2026-11-05 | 0.15% | about $16.1 billion (2026-11-30) | 125 (2025-12-18) | MSCI's SR Variant methodology document is dated February 2024 (5% aggregation factor and 25% constraint, each with a 10% buffer); a side-by-side with the earlier rules was not found, so the post's claim that the current rules took effect at the February 2024 review is taken from the post | low | ishares.com/us/products/251614 (2026-11-30) |
| FDMO | Fidelity; Fidelity U.S. Momentum Factor Index, quarterly | 0.15% | $832 million (2026-10-26) | 132 (2026-08-31) | none found | low to moderate | etfcentral.com/fund/FDMO (2026-10-26) |
| JMOM | J.P. Morgan; JP Morgan US Momentum Factor Index (Russell 1000, 12-month return over volatility), quarterly | 0.12% | about $2.4 billion (2026-07-17) | about 292 to 297 | none found | low | etf.pionline.com/fund/JMOM (2026-07-17) |
| PDP | Invesco; Dorsey Wright Technical Leaders Index, quarterly | 0.62% | about $1.47 billion (2026-07-17) | 101 (2026-10-28) | none found | low | schwab.wallst.com (2026-10-28) |
| VFMO | Vanguard; actively managed, rules-based quantitative model, benchmark Russell 3000 | 0.13% | $1.9 billion (2026-10-31) | about 668 (2025-12-31) | none found | low | fund-docs.vanguard.com/F4418.pdf; Vanguard product page (2026-10-31) |
| QMOM | Alpha Architect; actively managed, 50 to 200 high-momentum US stocks | 0.28% | $419 million (2026-10-29) | 64 | none found | moderate | schwab.wallst.com (2026-10-29) |
| FMTM | MarketDesk (Empirical Finance); active, at least 80% in US stocks with positive momentum over 1, 3, 6 or 12 months, monthly | 0.45% | about $277 to 279 million (2026-09/10) | 32 (2026-10-30) | launched 2025-03-20 | higher: 20 months old, small | etf.pionline.com/fund/FMTM (2026-09-02); schwab.wallst.com (2026-10-30) |
| QUAL | iShares; MSCI USA Sector Neutral Quality Index | 0.15% | about $48 billion (2026-11-06) | not read | none found | low | schwab.wallst.com (2026-11-06) |
| SPHQ | Invesco; S&P 500 Quality Index, the 100 highest scores on return on equity, accruals and leverage, semi-annual; one source says the fund switched to this index on 2016-03-21 (not confirmed by a primary document) | 0.15% net (some pages show 0.20% or 0.21% gross) | about $18.5 to 18.9 billion | 99 (2026-09-30); top ten about 45% | the 2016 switch, single-sourced | low | stockanalysis.com/etf/SPHQ (undated); schwab.wallst.com (2026-11-25) |
| JQUA | J.P. Morgan; JPMorgan U.S. Quality Factor ETF | 0.12% | $8.1 to 8.9 billion (2026-07-17) | not read | none found | low | etf.pionline.com/fund/JQUA (2026-07-17); schwab.wallst.com (undated) |
| QGRO | American Century; American Century U.S. Quality Growth Index (tracked since 2023-05-31, before that a STOXX-named index) | 0.29% | about $1.98 billion (2026-07-17) | 187 (2026-06-30) | index change 2023-05-31 | low | americancentury.com (2026-06-30); etf.pionline.com/fund/QGRO (undated) |

The expense ratios used for the proxies (SPMO 0.13%, MTUM 0.15%, QUAL 0.15%, SPHQ 0.15%) match the table above; the registered ER of SPHQ is the net one. The comparators (GARP, iShares MSCI USA Quality GARP ETF, 0.15%, launched 2020-01-14 per BlackRock's page; RSP, IWM, VTI, AVUV, AVLV) are not recommended here and have no due diligence in this study.

## Robustness

**Gates.** The seven gates of `oq_tools.validation` on SPMO, MTUM, QUAL, SPHQ, BLEND_SM, BLEND_MQ and SPY (real funds, 2015-10-12 to 2026-11-27), with the deflated Sharpe at the family's n of 20 and the PBO on the daily returns of the 16 configurations that have the whole history from 2019-09-26 (the 18 less FMTM and GARP):

| Series | PBO | DSR p (family n) | Walk-forward | Passes | Required five pass |
|---|---|---|---|---|---|
| SPMO | 0.802 | 0.165 | 7/8 | walk_forward, bootstrap, oos_block | no |
| MTUM | 0.802 | 0.343 | 7/8 | walk_forward, oos_block | no |
| QUAL | 0.802 | 0.214 | 7/8 | walk_forward, bootstrap, oos_block | no |
| SPHQ | 0.802 | 0.200 | 7/8 | walk_forward, bootstrap, oos_block | no |
| BLEND_SM | 0.802 | 0.230 | 7/8 | walk_forward, bootstrap, cost_stress, oos_block | no |
| BLEND_MQ | 0.802 | 0.153 | 7/8 | walk_forward, bootstrap, cost_stress, oos_block | no |
| SPY | 0.802 | 0.195 | 7/8 | walk_forward, bootstrap, oos_block | no |

No series passes the five required gates (PBO 0.802, deflated Sharpe p = 0.153 to 0.343); SPY does not either, so a gate that nothing passes says the sample is too short for the family size, not that momentum or quality is worthless. The two blends are the only ones to pass the cost stress.

**Bootstraps** of every CAGR gap that matters (stationary, mean block 63, 5,000 draws, 90% interval); the first column is the window:

| Window | Pair | CAGR gap (pp) | P(gap > 0) | 90% interval (pp) |
|---|---|---|---|---|
| long | SPMO>SPY | +2.39 | 0.952 | +0.0 to +4.8 |
| long | MTUM>SPY | +1.56 | 0.835 | -1.1 to +4.1 |
| long | SPMO>MTUM | +0.83 | 0.879 | -0.3 to +2.0 |
| long | QUAL>SPY | +0.10 | 0.608 | -0.5 to +0.7 |
| long | SPHQ>SPY | -0.39 | 0.357 | -2.1 to +1.2 |
| long | QUAL>SPHQ | +0.49 | 0.687 | -1.1 to +2.1 |
| live | SPMO>MTUM | +3.38 | 0.965 | +0.3 to +6.6 |
| live | SPMO>SPY | +2.72 | 0.809 | -2.4 to +8.4 |
| live | MTUM>SPY | -0.66 | 0.429 | -5.9 to +4.8 |
| live | QUAL>SPY | -0.59 | 0.284 | -2.3 to +1.1 |
| live | SPHQ>SPY | -0.20 | 0.441 | -2.4 to +1.9 |
| live | SPMO>RSP | +5.15 | 0.879 | -2.0 to +12.4 |
| live | MTUM>RSP | +1.76 | 0.666 | -5.2 to +8.9 |
| etf8 | SPMO>SPY | +2.79 | 0.770 | -3.4 to +9.3 |
| etf8 | MTUM>SPY | -2.27 | 0.263 | -8.3 to +4.0 |
| etf8 | JMOM>SPY | +0.41 | 0.575 | -2.7 to +3.7 |
| etf8 | FDMO>SPY | -1.05 | 0.290 | -4.2 to +2.2 |
| etf8 | VFMO>SPY | -0.78 | 0.397 | -6.0 to +5.1 |
| etf8 | PDP>SPY | -3.20 | 0.157 | -8.4 to +2.3 |
| etf8 | QMOM>SPY | -3.54 | 0.262 | -12.7 to +6.3 |
| quality | QUAL>SPY | -0.63 | 0.309 | -2.7 to +1.5 |
| quality | SPHQ>SPY | +0.13 | 0.525 | -2.6 to +2.7 |
| quality | JQUA>SPY | +0.51 | 0.616 | -2.2 to +3.1 |
| quality | QGRO>SPY | -0.22 | 0.470 | -5.1 to +5.3 |
| quality | SPHQ>QUAL | +0.76 | 0.700 | -1.7 to +3.2 |
| quality | SPMO>QUAL | +3.23 | 0.753 | -4.3 to +11.3 |
| oos141 | SPHQ>QUAL | +0.86 | 0.599 | -5.2 to +6.6 |
| oos141 | SPHQ>JQUA | -3.32 | 0.218 | -10.3 to +3.3 |
| oos141 | SPHQ>QGRO | +1.66 | 0.595 | -11.2 to +13.6 |
| oos141 | SPMO>MTUM | +5.24 | 0.966 | +0.5 to +10.1 |
| oos141 | SPMO>JMOM | +2.07 | 0.628 | -7.2 to +13.6 |
| oos141 | SPMO>VFMO | +5.03 | 0.734 | -7.4 to +18.1 |
| oos141 | SPMO>QMOM | +14.51 | 0.936 | -1.4 to +31.4 |
| oos141 | SPMO>SPY | +4.08 | 0.677 | -10.2 to +20.4 |
| long, fitted alpha | SPMO>SPY | +4.88 | 1.000 | +2.5 to +7.3 |
| long, fitted alpha | MTUM>SPY | +1.80 | 0.871 | -0.9 to +4.4 |
| long, fitted alpha | SPMO>MTUM | +3.08 | 1.000 | +2.0 to +4.2 |

**The proxy with the fitted intercept.** The base proxy gives the factor no alpha; the variant keeps the intercept the real fund earned over its life:

| Series | Base proxy | Fitted alpha |
|---|---|---|
| SPMO | 13.20% | 15.68% |
| MTUM | 12.37% | 12.61% |
| QUAL | 10.91% | 10.67% |
| SPHQ | 10.42% | 9.93% |
| SPY | 10.81% | 10.81% |
| BLEND_SM | 12.80% | 14.16% |
| BLEND_QQ | 10.70% | 10.33% |
| BLEND_MQ | 12.12% | 13.24% |

and the long sub-periods and the rotation under it:

| Period | SPMO | MTUM | SPY |
|---|---|---|---|
| 1994-2004 | 18.9% | 16.4% | 11.4% |
| 2005-2014 | 11.9% | 8.4% | 7.7% |
| 5-year windows with MTUM ahead (fitted alpha) | 11% | — | — |

With the intercept SPMO beats SPY by +4.88 points over 1994-2026 and MTUM by +1.80, but it is the same regime as the real life that the proxy was fitted on, carried back 20 years, which is why it is a robustness check and not the base. The quality funds move the other way (QUAL 10.67% and SPHQ 9.93%, both under SPY's 10.81%).

**Costs and timing.** The blends hold two funds and restore the weights once a year, so cost barely matters (a 3-times cost moves no blend by more than 0.01 point) and trading the day after changes the CAGR by at most 0.01 point:

| Blend | Window | Base (5 bps) | No cost | 2× | 3× | D+1 |
|---|---|---|---|---|---|---|
| BLEND_SM | long | 12.80% | 12.80% | 12.80% | 12.80% | 12.80% |
| BLEND_QQ | long | 10.70% | 10.70% | 10.70% | 10.70% | 10.70% |
| BLEND_MQ | long | 12.12% | 12.12% | 12.12% | 12.11% | 12.12% |
| BLEND_SM | live | 15.13% | 15.13% | 15.13% | 15.13% | 15.13% |
| BLEND_QQ | live | 13.69% | 13.69% | 13.69% | 13.69% | 13.69% |
| BLEND_MQ | live | 15.24% | 15.24% | 15.24% | 15.24% | 15.24% |
| BLEND_MV | value | 16.76% | 16.76% | 16.76% | 16.75% | 16.75% |

**Telltale.** The ratio of each fund's growth to SPY's over every 3- and 5-year window of the real period (2015-10-12 to 2026-11-27):

| Pair | Window (years) | Windows | Share > 1 | P10 ratio | Median ratio | Worst |
|---|---|---:|---|---|---|---|
| SPMO vs SPY | 3 | 1791 | 0.71 | 0.95 | 1.10 | 0.86 |
| SPMO vs SPY | 5 | 1287 | 0.86 | 0.98 | 1.12 | 0.87 |
| MTUM vs SPY | 3 | 1791 | 0.43 | 0.79 | 0.98 | 0.73 |
| MTUM vs SPY | 5 | 1287 | 0.15 | 0.81 | 0.89 | 0.76 |
| QUAL vs SPY | 3 | 1791 | 0.35 | 0.95 | 0.99 | 0.92 |
| QUAL vs SPY | 5 | 1287 | 0.14 | 0.93 | 0.96 | 0.91 |
| SPHQ vs SPY | 3 | 1791 | 0.52 | 0.97 | 1.00 | 0.92 |
| SPHQ vs SPY | 5 | 1287 | 0.61 | 0.96 | 1.01 | 0.94 |
| SPMO vs RSP | 3 | 1791 | 0.81 | 0.95 | 1.20 | 0.81 |
| SPMO vs RSP | 5 | 1287 | 0.97 | 1.05 | 1.27 | 0.95 |

![Each fund relative to SPY](assets/fig11-relative.png)

SPMO was ahead of SPY in 86% of 5-year windows, MTUM in 15%, QUAL in 14% and SPHQ in 61%; the real MTUM and QUAL have been a drag over the real period.

![The real funds against their proxies, relative to SPY](assets/fig09-proxy-fit.png)

## What changed vs the original post

**Post #141 has no numbers of its own**, only the thesis tested in H9; the table below is for post #6. The columns are the post's number, the rebuild over the post's own window (to 2026-11-12) and the rebuild over this study's window (to 2026-11-27); `kind` is `real` for cells that use real funds over the post's window and `proxy` for the long cells of SPMO and MTUM, which are not expected to match, because the post's series are the reference site's simulated indexes (the registered tolerances: CAGR 0.5 point, volatility 1 point, Sharpe 0.05, drawdown 2 points, correlation 0.05, tracking error 1 point; the other cells: shares 0.05, calendar-year counts 1, years 0.5, beta 0.05, gaps in points 1.0, crash falls 1 point). Of 103 cells with real funds, 91 are within tolerance; of 26 long proxy cells, 11 are.

| Cell | Post | Parity (to 2026-11-12) | Rebuilt (to 2026-11-27) | Kind | Within tolerance |
|---|---|---|---|---|---|
| SPMO CAGR, long | 0.128 | 0.135 | 0.132 | proxy | no |
| SPMO volatility, long | 0.209 | 0.193 | 0.193 | proxy | no |
| SPMO Sharpe (no risk-free), long | 0.684 | 0.754 | 0.738 | proxy | no |
| SPMO max drawdown, long | -0.621 | -0.482 | -0.482 | proxy | no |
| MTUM CAGR, long | 0.131 | 0.127 | 0.124 | proxy | yes |
| MTUM volatility, long | 0.205 | 0.197 | 0.198 | proxy | yes |
| MTUM Sharpe (no risk-free), long | 0.704 | 0.705 | 0.688 | proxy | yes |
| MTUM max drawdown, long | -0.561 | -0.466 | -0.466 | proxy | no |
| SPY CAGR, long | 0.110 | 0.110 | 0.108 | real | yes |
| SPY volatility, long | 0.188 | 0.188 | 0.188 | real | yes |
| SPY Sharpe (no risk-free), long | 0.648 | 0.648 | 0.640 | real | yes |
| SPY max drawdown, long | -0.552 | -0.552 | -0.552 | real | yes |
| SPMO CAGR, 1994-2004 | 0.134 | 0.151 | 0.151 | proxy | no |
| MTUM CAGR, 1994-2004 | 0.163 | 0.159 | 0.159 | proxy | yes |
| SPY CAGR, 1994-2004 | 0.114 | 0.114 | 0.114 | real | yes |
| SPMO CAGR, 2005-2014 | 0.081 | 0.083 | 0.083 | proxy | yes |
| MTUM CAGR, 2005-2014 | 0.089 | 0.081 | 0.081 | proxy | no |
| SPY CAGR, 2005-2014 | 0.076 | 0.077 | 0.077 | real | yes |
| SPMO CAGR, 2015-10 to now (both real) | 0.177 | 0.177 | 0.168 | real | yes |
| MTUM CAGR, 2015-10 to now (both real) | 0.145 | 0.144 | 0.134 | real | yes |
| SPY CAGR, 2015-10 to now (both real) | 0.146 | 0.145 | 0.141 | real | yes |
| SPMO CAGR, last 12 months | 0.125 | 0.135 | 0.041 | real | no |
| MTUM CAGR, last 12 months | 0.109 | 0.122 | 0.020 | real | no |
| SPY CAGR, last 12 months | 0.120 | 0.126 | 0.078 | real | no |
| share of 5-year windows with MTUM ahead | 0.640 | 0.596 | 0.595 | proxy | yes |
| calendar years SPMO ahead | 15.000 | 14.000 | 14.000 | proxy | yes |
| calendar years MTUM ahead | 17.000 | 18.000 | 18.000 | proxy | yes |
| SPMO minus MTUM in 2021 (points) | 9.000 | 9.292 | 9.292 | real | yes |
| SPMO minus MTUM in 2022 (points) | 8.000 | 7.810 | 7.810 | real | yes |
| SPMO minus MTUM in 2023 (points) | 8.000 | 8.410 | 8.410 | real | yes |
| SPMO minus MTUM in 2024 (points) | 13.000 | 12.949 | 12.949 | real | yes |
| SPMO minus MTUM in 2025 (points) | 4.000 | 4.417 | 4.417 | real | yes |
| SPMO minus MTUM in 2026 (points) | 2.000 | 2.059 | 2.860 | real | yes |
| prior record of the 5-year gap before 2021 (points) | 5.700 | 1.885 | 1.885 | proxy | no |
| SPMO CAGR, 2020-12 to 2024-02 | 0.145 | 0.145 | 0.145 | real | yes |
| MTUM CAGR, 2020-12 to 2024-02 | 0.062 | 0.062 | 0.062 | real | yes |
| SPY CAGR, 2020-12 to 2024-02 | 0.123 | 0.123 | 0.123 | real | yes |
| SPMO CAGR, 2024-03 to 2026-11 | 0.228 | 0.228 | 0.189 | real | yes |
| MTUM CAGR, 2024-03 to 2026-11 | 0.168 | 0.168 | 0.127 | real | yes |
| SPY CAGR, 2024-03 to 2026-11 | 0.169 | 0.169 | 0.150 | real | yes |
| SPY CAGR, etf8 | 0.140 | 0.141 | 0.135 | real | yes |
| SPMO CAGR, etf8 | 0.173 | 0.175 | 0.163 | real | yes |
| SPMO tracking error, etf8 | 0.098 | 0.100 | 0.099 | real | yes |
| MTUM CAGR, etf8 | 0.124 | 0.125 | 0.113 | real | yes |
| MTUM tracking error, etf8 | 0.110 | 0.110 | 0.109 | real | yes |
| FDMO CAGR, etf8 | 0.133 | 0.133 | 0.125 | real | yes |
| FDMO tracking error, etf8 | 0.065 | 0.065 | 0.066 | real | yes |
| JMOM CAGR, etf8 | 0.145 | 0.147 | 0.139 | real | yes |
| JMOM tracking error, etf8 | 0.063 | 0.063 | 0.063 | real | yes |
| PDP CAGR, etf8 | 0.109 | 0.110 | 0.103 | real | yes |
| PDP tracking error, etf8 | 0.106 | 0.106 | 0.105 | real | yes |
| VFMO CAGR, etf8 | 0.133 | 0.134 | 0.128 | real | yes |
| VFMO tracking error, etf8 | 0.112 | 0.116 | 0.115 | real | yes |
| QMOM CAGR, etf8 | 0.106 | 0.107 | 0.100 | real | yes |
| QMOM tracking error, etf8 | 0.180 | 0.180 | 0.180 | real | yes |
| SPMO volatility, etf8 | 0.208 | 0.221 | 0.222 | real | no |
| SPMO beta, etf8 | 1.030 | 1.003 | 1.008 | real | yes |
| SPMO correlation with SPY, etf8 | 0.880 | 0.862 | 0.864 | real | yes |
| SPMO max drawdown, etf8 | -0.283 | -0.312 | -0.312 | real | no |
| JMOM volatility, etf8 | 0.197 | 0.203 | 0.205 | real | yes |
| JMOM beta, etf8 | 1.040 | 0.993 | 0.996 | real | yes |
| JMOM correlation with SPY, etf8 | 0.950 | 0.925 | 0.926 | real | yes |
| JMOM max drawdown, etf8 | -0.321 | -0.343 | -0.343 | real | no |
| FDMO volatility, etf8 | 0.200 | 0.208 | 0.209 | real | yes |
| FDMO beta, etf8 | 1.060 | 1.030 | 1.034 | real | yes |
| FDMO correlation with SPY, etf8 | 0.950 | 0.940 | 0.941 | real | yes |
| FDMO max drawdown, etf8 | -0.320 | -0.339 | -0.339 | real | yes |
| VFMO volatility, etf8 | 0.230 | 0.236 | 0.236 | real | yes |
| VFMO beta, etf8 | 1.130 | 1.039 | 1.037 | real | no |
| VFMO correlation with SPY, etf8 | 0.880 | 0.836 | 0.837 | real | yes |
| VFMO max drawdown, etf8 | -0.357 | -0.384 | -0.384 | real | no |
| MTUM volatility, etf8 | 0.223 | 0.232 | 0.234 | real | yes |
| MTUM beta, etf8 | 1.080 | 1.061 | 1.067 | real | yes |
| MTUM correlation with SPY, etf8 | 0.870 | 0.867 | 0.868 | real | yes |
| MTUM max drawdown, etf8 | -0.319 | -0.341 | -0.341 | real | no |
| PDP volatility, etf8 | 0.220 | 0.236 | 0.236 | real | no |
| PDP beta, etf8 | 1.080 | 1.098 | 1.097 | real | yes |
| PDP correlation with SPY, etf8 | 0.880 | 0.883 | 0.885 | real | yes |
| PDP max drawdown, etf8 | -0.332 | -0.347 | -0.347 | real | yes |
| QMOM volatility, etf8 | 0.274 | 0.281 | 0.282 | real | yes |
| QMOM beta, etf8 | 1.160 | 1.129 | 1.125 | real | yes |
| QMOM correlation with SPY, etf8 | 0.760 | 0.760 | 0.761 | real | yes |
| QMOM max drawdown, etf8 | -0.387 | -0.391 | -0.391 | real | yes |
| SPY volatility, etf8 | 0.179 | 0.190 | 0.191 | real | no |
| SPY beta, etf8 | 1.000 | 1.000 | 1.000 | real | yes |
| SPY correlation with SPY, etf8 | 1.000 | 1.000 | 1.000 | real | yes |
| SPY max drawdown, etf8 | -0.318 | -0.337 | -0.337 | real | yes |
| active corr SPMO-MTUM, etf8 | 0.770 | 0.750 | 0.748 | real | yes |
| active corr VFMO-QMOM, etf8 | 0.820 | 0.801 | 0.801 | real | yes |
| active corr SPMO-QMOM, etf8 | 0.440 | 0.445 | 0.444 | real | yes |
| active corr SPMO-MTUM, FMTM's life | 0.910 | 0.917 | 0.915 | real | yes |
| active corr FMTM-SPMO, FMTM's life | 0.150 | 0.137 | 0.121 | real | yes |
| active corr FMTM-PDP, FMTM's life | 0.630 | 0.622 | 0.611 | real | yes |
| SPMO longest time below a peak, long (years) | 13.000 | 5.667 | 5.667 | proxy | no |
| MTUM longest time below a peak, long (years) | 5.400 | 5.462 | 5.462 | proxy | yes |
| SPY longest time below a peak, long (years) | 6.600 | 6.590 | 6.590 | real | yes |
| SPMO return in 2022 | -0.105 | -0.105 | -0.105 | real | yes |
| SPY return in 2022 | -0.182 | -0.182 | -0.182 | real | yes |
| SPMO return in 2023 | 0.176 | 0.176 | 0.176 | real | yes |
| SPY return in 2023 | 0.262 | 0.262 | 0.262 | real | yes |
| MTUM fall at late_jul | 0.180 | 0.180 | 0.180 | real | yes |
| SPMO fall at late_jul | 0.160 | 0.156 | 0.156 | real | yes |
| VFMO fall at late_jul | 0.140 | 0.140 | 0.140 | real | yes |
| FMTM fall at late_jul | 0.150 | 0.154 | 0.154 | real | yes |
| GARP fall at late_jul | 0.080 | 0.077 | 0.077 | real | yes |
| SPY fall at late_jul | 0.040 | 0.037 | 0.037 | real | yes |
| MTUM fall at early_nov | 0.270 | 0.273 | 0.273 | real | yes |
| SPMO fall at early_nov | 0.240 | 0.241 | 0.241 | real | yes |
| VFMO fall at early_nov | 0.200 | 0.198 | 0.198 | real | yes |
| FMTM fall at early_nov | 0.160 | 0.160 | 0.160 | real | yes |
| GARP fall at early_nov | 0.130 | 0.126 | 0.126 | real | yes |
| SPY fall at early_nov | 0.030 | 0.030 | 0.030 | real | yes |
| SPMO worst 5 years a year, long | -0.108 | -0.045 | -0.045 | proxy | no |
| SPMO share of 5-year windows behind SPY, long | 0.330 | 0.201 | 0.201 | proxy | no |
| MTUM worst 5 years a year, long | -0.052 | -0.036 | -0.036 | proxy | no |
| MTUM share of 5-year windows behind SPY, long | 0.250 | 0.338 | 0.339 | proxy | no |
| BLEND_SM CAGR, long | 0.130 | 0.131 | 0.128 | proxy | yes |
| BLEND_SM max drawdown, long | -0.540 | -0.474 | -0.474 | proxy | no |
| BLEND_SM worst 5 years a year, long | -0.069 | -0.041 | -0.041 | proxy | no |
| BLEND_SM share of 5-year windows behind SPY, long | 0.240 | 0.244 | 0.244 | proxy | yes |
| BLEND_SM CAGR since 2015 | 0.161 | 0.161 | 0.151 | real | yes |
| MTUM CAGR, etf8 (OP comment) | 0.122 | 0.125 | 0.113 | real | yes |
| RSP CAGR, etf8 (OP comment) | 0.112 | 0.111 | 0.110 | real | yes |
| SPMO beats RSP in 5-year windows (share) | 0.950 | 0.971 | 0.971 | real | yes |
| MTUM beats RSP in 5-year windows (share) | 0.470 | 0.570 | 0.569 | real | no |
| active corr SPMO with RSP less SPY | -0.380 | -0.366 | -0.369 | real | yes |
| active corr MTUM with RSP less SPY | -0.330 | -0.332 | -0.335 | real | yes |
| SPMO CAGR minus SPY, etf8 (points) | 3.200 | 3.372 | 2.782 | real | yes |
| MTUM CAGR minus SPY, etf8 (points) | -1.800 | -1.629 | -2.267 | real | yes |

What explains the differences:

- **The long window (proxy).** The post's SPMOSIM and MTUMSIM are the reference site's simulated indexes and are not in the database. The proxy here is SPY plus beta x MOM, so SPMO's long CAGR is 13.5% to 2026-11-12 against the post's 12.8% (its volatility 19.3% against 20.9%, its maximum drawdown -48.2% against -62%, the post's 13 years under a peak against 5.7 here) while MTUM's CAGR and Sharpe are inside the tolerance and its drawdown is not. The post's SPMO has a deeper tail than a factor slope on SPY can produce; the real fund, in 2015 to 2026, has a drawdown of -31.2%. The post's 62% is the index simulated through 2000-2002 and 2008, and cannot be tested here. For the same reason the post's rotation story is not reproduced: its "previous record" of +5.7 points in 2000 and the long MTUM lead after it (up to 10 points a year in the post) is much milder in the proxy, a point or two a year (largest 5-year gap before 2021: +1.9 points, window ending 2013-11-22), and the post's headline that MTUM's index came out ahead over 32 years (13.1% against 12.8%) flips in the rebuild: SPMO 13.5% against MTUM 12.7% to 2026-11-12, a difference that is the proxy's beta on MOM and not a finding about the recipes.
- **SPY** is the real fund and is inside the tolerance on the post's window (CAGR 10.81% on this study's window against 10.97% in the post, with the post's SPYSIM less 0.0945% a year).
- **The real-period cells** (rules, calendar years, the eight funds from 2018-02, the correlations, the crash, the OP's comments) match the post to its precision in most cells: 91 of 103. The twelve cells outside the tolerance are the three of the "last 12 months" row (the registered window starts on 2025-11-28; the post's start is unknown), the volatility and drawdown of the 2018-02 risk table for SPMO, JMOM, VFMO, MTUM, PDP and SPY (ours are 1 to 3 points higher or deeper; the end date of that table is unknown), VFMO's beta (1.04 against 1.13) and the share of 5-year windows in which MTUM beats RSP (0.57 against 0.47, which depends on the window of the post's comment).
- **Window end.** The post is dated 2026-11-13; the data here run to 2026-11-27, two weeks of a fall that the post could not see. The "to 2026-11-27" column shows the effect: SPMO's real-period CAGR goes from 17.7% to 16.8%, and the 12-month return of every fund shrinks.
- **Morningstar data** (style box, sectors, P/E, growth, star ratings, turnover and top ten) and the index methodologies cited in the post are not in the database and are not rebuilt; they enter only as the post's own citations and in the due diligence above.
- **Data vendors.** The eight ETFs missing from the store come from Tiingo, the others from the store; the post's numbers come from the reference site's total-return series, so differences of 0.1 to 0.2 points in CAGR are expected and are inside the tolerance.
- **Post #141** is a question: the study neither replicates nor contradicts it, it tests its thesis (SPHQ and SPMO, the S&P 500 filtered funds, are better) over the 2.5 years after it, and finds half of it.

## Conclusion / what I'd run

- **Momentum.** The factor is large and old (MOM 7.0% a year, t = 4.6; droughts of 10 years in 13% of windows), and over 32 years a momentum fund beat SPY by about +2.4 points a year on the proxy. Between SPMO and MTUM the real evidence favours SPMO for 2015 to 2026 (+3.4 points a year, probability 0.97) and says nothing about the recipes before 2015. If I held one momentum fund for the recent record, I would take SPMO (its active return is less explained by MOM than MTUM's: R-squared 0.24 against 0.46 in the proxy fit, 0.26 against 0.54 with five factors) and size it as an equity tilt, not a replacement: its drawdown in the crash was larger than SPY's 24.1% against 3.0%, it is a concentrated portfolio, and the lead of the last five years is the record, not a forecast.
- **The blend.** The 50/50 SPMO/MTUM sits between its two legs: on the long proxy its maximum drawdown is -47.4% (SPMO -48.2%, MTUM -46.6%) and its worst 5 years -4.1% a year (SPMO -4.5%, MTUM -3.6%), with the volatility of SPMO (19.3% against 19.3%); in the real period its CAGR is 15.1% against 16.8% for SPMO and 13.4% for MTUM. Whoever wants the lead of SPMO should not dilute it with MTUM, and whoever wants insurance against the rotation can accept the blend. It is not the free lunch the post's table suggests (H6).
- **Quality.** I would not buy QUAL, SPHQ or JQUA for their long-run edge: there is none in the data (no probability of beating SPY above 0.62). I would hold one as a diversifier for momentum's crashes (correlation 0.11 with the momentum funds' active returns, a 9.8% worst fall in November), and among the three similar funds JQUA has the best Sharpe since 2018-09 (14.1% a year, 0.12%, $8 to 9 billion), though no bootstrap here compares JQUA with QUAL, so that is a record and not a test, while SPHQ's lead over QUAL rotates year by year and its index is reported to have changed in 2016.
- **What I would not conclude.** That any of these beats SPY by a margin the gates accept (none does), or that the 32-year history of the funds is an estimate of their own: before launch it is a factor slope.

## Caveats

- **The long history is a proxy.** For SPMO, MTUM, QUAL and SPHQ the 1994 to launch history is SPY plus a beta on a factor, with no alpha and the fee; it is not the funds' indexes. The factor fits explain 24%, 46%, 3% and 2% of the daily active return. The base proxy leaves out SPMO's real alpha (3.2% a year over its life); the variant that keeps it is shown.
- **The bars were fixed after reading post #6 and the legacy note** (H1 to H6), so they test the rebuild; H7 to H9 were fixed before any run on a quality fund. The family n of 20 is a floor for the deflated Sharpe.
- **Quality has no benchmark post.** There is nothing to calibrate the quality results against; the factor, the exposures and the correlations are first runs.
- **Statistics.** The t-statistics of the factors are classical on monthly means and the exposures' t-statistics are classical with no autocorrelation correction; the bootstrap is paired and stationary on daily returns. The test of H9 has 2.5 years.
- **Tax and costs.** The blends have no tax (the posts are US-based) and 5 bps a side; the funds' expense ratios are inside their prices.
- **Data.** Tiingo lacks three sessions in the middle of three funds, carried one day; IWM ends on 2026-11-20 in the database, so the IWM comparison covers weeks up to then; the Ken French files end on 2026-09-30, so the exposures and the proxy fits end there and the last two months of the real funds are outside them.
- **No due diligence for comparators.** GARP, RSP, IWM, VTI, AVUV and AVLV are used as references only; AVUV and AVLV are the legs of one comparison only and were not diligenced here. The funds of the table above were read on 2026-12-08 from aggregator pages in most cases; an issuer's page may differ.
- **The reference site** (the source of the post's simulated series) is not used.

## Reproduce

```sh
uv run python studies/return-stacking/002-factor-etfs-momentum-and-quality/src/run.py
```

Writes `results/summary.json`, `results/tables.md` and `assets/fig01` to `fig11`. Bars, windows, expense ratios and the family come from `meta.yaml`, committed before the first run; the run reproduces the summary and the figures byte for byte. The factors need `oq-data sync ken_french --symbols RMW,CMA` (added to the provider by this study) and the eight ETFs `oq-data sync tiingo --symbols FDMO,JMOM,PDP,QMOM,FMTM,GARP,AVLV,JQUA`. Offline tests: `uv run pytest studies/return-stacking/002-factor-etfs-momentum-and-quality/tests`.

## References

- Jegadeesh, N. and Titman, S. (1993). Returns to buying winners and selling losers. Journal of Finance 48(1); Carhart, M. (1997). On persistence in mutual fund performance. Journal of Finance 52(1).
- Fama, E. and French, K. (2015). A five-factor asset pricing model. Journal of Financial Economics 116(1) (RMW and CMA); Kenneth French's data library, mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html (daily factors to 2026-09-30).
- Asness, C., Frazzini, A. and Pedersen, L. (2019). Quality minus junk. Review of Accounting Studies 24; AQR, Century of Factor Premia (monthly, to 2026-02).
- Politis, D. and Romano, J. (1994). The stationary bootstrap. Journal of the American Statistical Association 89(428); Bailey, D. and Lopez de Prado, M. (2014). The deflated Sharpe ratio. Journal of Portfolio Management 40(5).
- MSCI USA Momentum SR Variant Index methodology (msci.com, February 2024 and May and November 2020 versions); S&P Dow Jones Indices, S&P 500 Quality Index.
- Posts: r/ETFs 1xvjacz (2026-11-13) and 1d6db80 (2024-06-02). Studies static-leverage/000 (splice, schedule), static-leverage/003 (the proxy fit of SPMO and the fund series) and return-stacking/001 (the paired bootstrap); the issuers' and aggregators' pages of the due diligence table (2026-12-08).
