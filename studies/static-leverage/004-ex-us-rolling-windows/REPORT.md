---
title: "US against ex-US stocks in rolling windows, 1970-2026: the premium as noise, and the global 60/30/10 as an applied test"
slug: static-leverage/004-ex-us-rolling-windows
date: 2026-12-08
status: published
language: en
series: static-leverage
asset_class: [us-equity, intl-equity, emerging-equity, managed-futures, gold]
topics: [international-diversification, rolling-windows, home-bias, valuation, static-allocation]
related: [static-leverage/001-leveraged-vt, return-stacking/000-return-stacked-core, static-leverage/003-return-stacking-10626-mixes]
---

# US against ex-US stocks in rolling windows, 1970-2026: the premium as noise, and the global 60/30/10 as an applied test

**TL;DR**

- All seven registered bars pass (H4 only on the floor-of-levels reading of its wording, adopted after a first run with the paired reading failed), but each bar was fixed after reading the unpublished draft's numbers and the legacy study's, so they test the rebuild, not a fresh claim. From 1969-12-31 to 2026-10-30 US stocks (VTI) grew at 11.01% a year and ex-US stocks (VXUS) at 8.74%, against 11.07% for SPY; $10,000 ended at $3.79 million in VTI and $1.17 million in VXUS. VXUS beat SPY on CAGR in 40% of the rolling 10-year windows and in 0% of the 30-year ones, and its median 10-year final wealth was 0.83 of SPY's.
- The US premium is positive but not distinguishable from zero over the whole record: VTI minus VXUS is +2.07 points a year with a 95% bootstrap interval of -1.7 to +5.5 and p = 0.259, so about 147 years of data would be needed to see it. Leadership comes in long regimes (10-year windows entered in 1969-72 and 1976-81 and 1982-85 led by ex-US, 1972-76, 1985-97 and 2003-16 by the US, 1997-2003 by ex-US), and the last 10-year window ahead (entered 2016-10) favoured the US by 5.8 points a year. The valuation signal is weak: the Spearman correlation between the CAPE at the start and the next decade's gap is +0.17, and the lowest third of CAPE is the only one where ex-US won more often than not.
- Ex-US did not cut the drawdown in USD. The maximum drawdown deepens at every 20% step of VXUS (-55.4% for VTI, -61.4% for VXUS), VXUS has a smaller drawdown than SPY in 16% of 10-year windows, and a 20% slice costs 0.4 points a year at the median while lifting the 10th-percentile 10-year CAGR by 0.26 points (a floor gain that is positive at 3 and 10 years only). The correlation of monthly returns went from about 0.5 before 2000 to about 0.85 since.
- The global 60/30/10 factor portfolio (G60) made 9.97% a year over 2000-2026 against 13.64% for CURRENT, the portfolio the legacy work kept (-3.7 points, with the maximum drawdown -51.7% against -42.2%), and 12.06% for its US-only mirror. The legacy study's pre-tax gap to CURRENT was -4.8 points; this rebuild finds -3.9 (the 60/30/10 reads a little better here). G60 trails its US mirror by 2.1 points a year, and by 1.5 with 30% of each moved to GDE; that gap mixes geography with stand-ins of unequal generosity (the SPMO proxy carries a +3.1% a year intercept fitted on 2015-2026 and the ex-US factor funds carry no premium before their launches), and it is 1.8 and 1.3 points with the intercept at zero and 2.2 and 1.6 since 2019-09-26, when every factor fund is real. The paired Sharpe differences in favour of the mirror are +0.079 (one-sided p = 0.038) and +0.057 (one-sided p = 0.034), with intervals that touch zero.
- By the study's own gates one portfolio passes the five required ones: MIRROR_GDE30 (the US mirror with 30% GDE), at a deflated-Sharpe p of 0.040 for a family of n = 22 that is a floor, because the weights were chosen looking at 2000-2026. G60, G60_GDE30, US_MIRROR, CURRENT and SPY all fail the deflated Sharpe, and SPY also fails the bootstrap lower bound.

## Why

"Should I own ex-US stocks?" is usually answered with one cherry-picked decade. The honest object is the distribution over every entry date: how often ex-US won, by how much, and how many independent observations that is. This study rebuilds an unpublished draft that did this for 1970 to 2026 with the reference site's simulated series, and applies the answer to a concrete decision from the legacy work: a global 60/30/10 factor portfolio (RSST 30 / SPMO 20 / AVUV 10 on the US side, RSIT 15 / IDMO 10 / AVDV 5 ex-US, AVEM 10 in emerging markets) that the legacy study rejected for the portfolio it already held (-4.3 points a year after the Brazilian tax). The rolling section is descriptive; the applied section is the test.

## Data & method

**Series.** Everything comes through `oq_data.store` and `oq_tools.core.backtest.load_prices` (total return). The long panel starts on 1969-12-31, the first day of the simulated ex-US series (VXUSSIM), and ends on 2026-10-30, the last complete month in the database. VTI is the real fund from 2001-05-31 spliced by returns onto VTISIM; VXUS is the real fund from 2011-01-28 on VXUSSIM; SPY is SPYSIM (the program's convention: no expense ratio); VT does not exist before 2008-06-26, so it is study static-leverage/001's proxy of 0.52 x VTISIM + 0.48 x VXUSSIM (the weight that minimises the monthly tracking error against the real fund, 1.23% a year) until the launch and the real fund after it. No extra expense ratio is charged before a launch (0.03% to 0.09% a year; the Caveats say what that is worth). The real VEA and VWO are left out: there is no VEASIM or VWOSIM, VEA was identical to VXUS before 1996 in the draft itself, and VWO would only have two real decades.

**Windows.** A window enters at each month end and runs 1, 3, 5, 10, 15, 20 or 30 years. For each it records the CAGR (from month-end levels), the Sharpe (monthly returns in excess of CASHX, times the square root of 12) and the maximum drawdown (daily closes inside the window), and the final-wealth ratio against SPY and against VT, ((1 + CAGR_p) / (1 + CAGR_b)) to the power of the years. Windows overlap, so the independent count is the panel's 56.8 years divided by the horizon.

**The simulated ex-US series closes before New York.** The correlation of daily VTISIM and VXUSSIM returns with the ex-US series shifted by -1, 0 and +1 days is [0.060, 0.435, 0.111] in 1970-1989, [0.166, 0.524, -0.005] in 1990-2007 and [-0.098, 0.887, -0.078] in 2008-2026: the same-day correlation dominates everywhere, but the neighbours are not zero before 2008. It is the asynchronous close, not a shifted series (study static-leverage/001's validator had flagged it). Windows, Sharpe and correlations therefore use monthly returns; only the maximum drawdown stays daily, as in the draft.

**The premium.** The monthly gap of log returns, log(1 + r_VTI) - log(1 + r_X), resampled with the stationary bootstrap (mean block 12 months, 10,000 draws, seed 0). The premium is twelve times the mean; the interval is the 2.5 to 97.5 percentile; p is two-sided, the share of resampled means at least as far from the sample mean as the sample mean is from zero; the years needed are (1.96 x annual standard deviation / premium) squared.

**The applied test.** Six portfolios over 1999-12-31 to 2026-11-27, weights restored at the last session of each month, 5 bps a side, through `oq_tools.core.sim`, before tax. G60 is RSST 30 / SPMO 20 / AVUV 10 / RSIT 15 / IDMO 10 / AVDV 5 / AVEM 10; G60_BETA is the same exposure with the factor funds replaced by their market (RSST 30 / SPY 30 / RSIT 15 / VXUS 25); US_MIRROR is RSST 50 / SPMO 33.3 / AVUV 16.7; G60_GDE30 and MIRROR_GDE30 are those two times 0.7 plus 30% GDE; CURRENT is RSST 30 / RSIT 15 / GDE 35 / a 20% sleeve. The fund series of RSST, GDE, AVUV, SPMO and UPRO are study static-leverage/003's (which imports return-stacking/000, static-leverage/002 and static-leverage/000): RSST is RSSTSIM before 2023, SPMO a proxy of SPY plus a momentum-factor loading and a +3.1% a year intercept before 2015 (both fitted on the real fund's 2015-2026 history, so the intercept carries look-ahead), AVUV is VBRSIM before 2019, UPRO is UPROSIM less 0.91% a year before 2009. Four things are stand-ins built here because the database has no such series:

- **RSIT** (launched 2026-05-06, so seven months of history) is built as r(VXUS) + r(RSST) - r(SPY): the ex-US base under the same trend leg as RSST. The gap of RSIT over RSST is therefore the geography alone **by construction**; the correlation of the two trend legs is 1.000 by definition.
- **IDMO** is real from 2016-03-21 (its index changed that day; before it the fund held high beta) on VXUS less 0.25% a year; **AVDV** is real from 2019-09-26 on VXUS less 0.36%; **AVEM** is real from 2019-09-19 on VXUS less 0.33%. The monthly tracking error of each against VXUS over their real history is 7.6%, 6.9% and 7.9% a year (correlations 0.87, 0.95 and 0.91): they are not the market. No ex-US factor premium is added before the launches, because the database has no ex-US Ken French factors; the legacy work did the same for IDMO and AVEM and used factors (R2 0.68) for AVDV.
- **The sleeve** is UPRO while SPYSIM closes above its 200-day average plus 2%, IEF while it closes below it less 2%, the state held in between; the signal is read at the close and acts the next session, with 5 bps on each leg at every switch. It was in UPRO on 75% of the sessions and switched 41 times.

AVEM came from Tiingo (1,814 rows from 2019-09-19); the Alpaca sync failed with a DuckDB error inside the provider, which is outside this study's scope.

## Results: how often did ex-US win?

| fund | horizon | windows | independent | CAGR above SPY | Sharpe above SPY | shallower drawdown | median ratio | P10 | P90 | worst | best |
|---|---|---:|---:|---|---|---|---|---|---|---|---|
| VXUS | 1y | 671 | 56.8 | 42% | 42% | 28% | 0.96 | 0.83 | 1.18 | 0.74 | 1.43 |
| VXUS | 3y | 647 | 18.9 | 34% | 34% | 23% | 0.89 | 0.71 | 1.40 | 0.52 | 2.06 |
| VXUS | 5y | 623 | 11.4 | 39% | 39% | 19% | 0.79 | 0.60 | 1.46 | 0.42 | 2.13 |
| VXUS | 10y | 563 | 5.7 | 40% | 34% | 16% | 0.83 | 0.44 | 1.46 | 0.28 | 1.76 |
| VXUS | 15y | 503 | 3.8 | 22% | 21% | 14% | 0.77 | 0.35 | 1.41 | 0.27 | 1.96 |
| VXUS | 20y | 443 | 2.8 | 11% | 8% | 11% | 0.59 | 0.42 | 1.03 | 0.35 | 1.87 |
| VXUS | 30y | 323 | 1.9 | 0% | 0% | 10% | 0.54 | 0.24 | 0.73 | 0.20 | 0.92 |
| VT | 1y | 671 | 56.8 | 42% | 47% | 44% | 0.99 | 0.92 | 1.08 | 0.86 | 1.18 |
| VT | 3y | 647 | 18.9 | 37% | 38% | 35% | 0.95 | 0.85 | 1.18 | 0.72 | 1.41 |
| VT | 5y | 623 | 11.4 | 40% | 40% | 29% | 0.91 | 0.78 | 1.23 | 0.65 | 1.43 |
| VT | 10y | 563 | 5.7 | 44% | 46% | 32% | 0.97 | 0.67 | 1.28 | 0.54 | 1.43 |
| VT | 15y | 503 | 3.8 | 30% | 31% | 41% | 0.91 | 0.60 | 1.28 | 0.54 | 1.50 |
| VT | 20y | 443 | 2.8 | 19% | 21% | 33% | 0.81 | 0.68 | 1.10 | 0.59 | 1.42 |
| VT | 30y | 323 | 1.9 | 7% | 12% | 11% | 0.82 | 0.53 | 0.96 | 0.49 | 1.12 |
| VTI | 1y | 671 | 56.8 | 52% | 50% | 21% | 1.00 | 0.97 | 1.03 | 0.92 | 1.10 |
| VTI | 3y | 647 | 18.9 | 47% | 40% | 13% | 1.00 | 0.95 | 1.06 | 0.90 | 1.11 |
| VTI | 5y | 623 | 11.4 | 49% | 43% | 10% | 1.00 | 0.94 | 1.08 | 0.89 | 1.16 |
| VTI | 10y | 563 | 5.7 | 52% | 42% | 1% | 1.00 | 0.94 | 1.11 | 0.90 | 1.18 |
| VTI | 15y | 503 | 3.8 | 63% | 52% | 0% | 1.02 | 0.92 | 1.09 | 0.86 | 1.16 |
| VTI | 20y | 443 | 2.8 | 59% | 51% | 0% | 1.03 | 0.93 | 1.10 | 0.88 | 1.14 |
| VTI | 30y | 323 | 1.9 | 75% | 28% | 0% | 1.02 | 0.98 | 1.09 | 0.94 | 1.12 |
| M80_20 | 1y | 671 | 56.8 | 47% | 49% | 45% | 1.00 | 0.96 | 1.04 | 0.92 | 1.11 |
| M80_20 | 3y | 647 | 18.9 | 42% | 44% | 32% | 0.98 | 0.92 | 1.09 | 0.85 | 1.18 |
| M80_20 | 5y | 623 | 11.4 | 39% | 39% | 27% | 0.97 | 0.89 | 1.12 | 0.80 | 1.19 |
| M80_20 | 10y | 563 | 5.7 | 46% | 50% | 24% | 0.98 | 0.83 | 1.16 | 0.74 | 1.25 |
| M80_20 | 15y | 503 | 3.8 | 45% | 44% | 31% | 0.98 | 0.80 | 1.15 | 0.76 | 1.25 |
| M80_20 | 20y | 443 | 2.8 | 32% | 27% | 22% | 0.94 | 0.83 | 1.09 | 0.80 | 1.15 |
| M80_20 | 30y | 323 | 1.9 | 15% | 22% | 1% | 0.94 | 0.80 | 1.03 | 0.75 | 1.12 |
| M60_40 | 1y | 671 | 56.8 | 43% | 46% | 45% | 0.99 | 0.93 | 1.07 | 0.88 | 1.16 |
| M60_40 | 3y | 647 | 18.9 | 38% | 39% | 34% | 0.96 | 0.87 | 1.16 | 0.76 | 1.34 |
| M60_40 | 5y | 623 | 11.4 | 39% | 40% | 28% | 0.93 | 0.82 | 1.21 | 0.69 | 1.34 |
| M60_40 | 10y | 563 | 5.7 | 45% | 47% | 31% | 0.98 | 0.72 | 1.24 | 0.59 | 1.39 |
| M60_40 | 15y | 503 | 3.8 | 38% | 36% | 39% | 0.93 | 0.66 | 1.24 | 0.60 | 1.42 |
| M60_40 | 20y | 443 | 2.8 | 19% | 21% | 31% | 0.85 | 0.72 | 1.10 | 0.66 | 1.33 |
| M60_40 | 30y | 323 | 1.9 | 7% | 17% | 11% | 0.86 | 0.61 | 0.96 | 0.55 | 1.11 |

The full-period record, for the same eight series:

| fund | CAGR | volatility | max drawdown | Sharpe (daily, excess of CASHX) | Sharpe (monthly) | $10k ends at |
|---|---|---|---|---|---|---|
| VTI | 11.01% | 16.7% | -55.4% | 0.443 | 0.462 | 3,789,120 |
| VXUS | 8.74% | 18.3% | -61.4% | 0.306 | 0.318 | 1,168,753 |
| VT | 10.15% | 16.2% | -58.3% | 0.404 | 0.423 | 2,437,236 |
| M80_20 | 10.72% | 16.0% | -56.4% | 0.439 | 0.457 | 3,255,827 |
| M60_40 | 10.34% | 15.8% | -57.6% | 0.420 | 0.438 | 2,683,623 |
| M40_60 | 9.89% | 16.2% | -58.9% | 0.389 | 0.405 | 2,121,946 |
| M20_80 | 9.35% | 17.0% | -60.2% | 0.349 | 0.363 | 1,608,877 |
| SPY | 11.07% | 17.2% | -55.1% | 0.438 | 0.476 | 3,895,143 |

VXUS beat SPY on CAGR in 42% of 1-year windows, 40% of 10-year windows, 22% of 15-year, 11% of 20-year and none of the 30-year ones; its Sharpe was above SPY's in 34% of 10-year windows. The 10-year share sits inside the bar of H1 (30% to 50%) and the 30-year share inside its cap (10%): **H1 passes**. Two cautions. The numbers are those of one path: there are 5.7 independent 10-year windows and 1.9 independent 30-year ones in 56.8 years. And the share beating SPY is not a symmetric coin: where ex-US won, the margin was smaller than where it lost. In 10-year windows the median final-wealth ratio against SPY is 0.83, the 10th percentile 0.44 and the 90th 1.46; in 30-year windows the median is 0.54 and even the 90th percentile is 0.73 (figure 3).

![Growth of 1, 1970-2026](assets/fig01-growth-and-ratio.png)

![Share of windows in which the fund beat SPY](assets/fig02-scoreboard.png)

![VXUS wealth over SPY's by horizon](assets/fig03-wealth-ratio.png)

## Results: is it a cycle?

The gap between the 10-year CAGR of VTI and of VXUS changes sign in long regimes. Stretches of at least 12 consecutive entry months with the same sign:

| from | to | starts | leader | mean gap (points a year) |
|---|---|---:|---|---|
| 1969-12 | 1972-07 | 32 | ex-US | 3.4 |
| 1972-08 | 1976-02 | 43 | US | 2.6 |
| 1976-03 | 1981-12 | 70 | ex-US | 3.4 |
| 1982-08 | 1985-08 | 37 | ex-US | 2.1 |
| 1985-09 | 1997-06 | 142 | US | 7.1 |
| 1997-07 | 2003-10 | 76 | ex-US | 2.2 |
| 2003-11 | 2016-10 | 156 | US | 6.4 |

The US led in 62% of all 10-year entries. The last window entered (2016-10-31) had the US ahead by 5.8 points a year. VXUS beat VTI in 25 of the 56 complete calendar years from 1970 to 2025; in the last 12 months to 2026-10-30 VXUS made +13.2% and VTI +12.0%. The ratio VXUS / VTI peaked at 2.30 on 1988-11-16 and is 0.31 on 2026-10-30.

![Who led, by the start of the 10-year window](assets/fig04-leadership.png)

## Results: signal or noise? (H2)

| pair and period | months | premium (points a year) | 95% interval | p (two-sided) | years to see it |
|---|---:|---|---|---|---|
| VTI-VXUS 1970-2026 | 682 | +2.07 | -1.7 to +5.5 | 0.259 | 147 |
| VTI-VXUS 1970-1997 | 336 | +1.11 | -5.7 to +7.6 | 0.737 | 806 |
| VTI-VXUS 1998-2026 | 346 | +3.00 | -0.5 to +6.2 | 0.082 | 32 |
| VTI-VXUS 1994-2026 (post hoc) | 394 | +4.32 | +0.8 to +7.8 | 0.018 | 16 |
| VTI-VT 1970-2026 | 682 | +0.78 | -1.0 to +2.4 | 0.384 | 245 |

Over the whole record the premium is +2.07 points a year with p = 0.259: positive, inside noise, and it would take about 147 years to see it at this volatility. **H2 passes** (positive, p at least 0.05). The split is uneven: +1.1 points (p = 0.737) before 1998 and +3.0 points (p = 0.082) since. The last row, from 1994, is a **post hoc** cut (the draft added it after seeing its result): +4.32 points, p = 0.018, 16 years to see it. It is the only row that rejects zero, and it was chosen because it does. VTI minus VT, the cost of the ex-US half of the world, is +0.78 points a year (p = 0.384).

## Results: how much ex-US is worth holding? (H3, H4)

Change against 100% VTI by VXUS weight (yearly rebalanced mixes, no cost). The median column is the median of the paired differences window by window; the percentile columns compare the percentile of the mix's own distribution with VTI's, the floor an investor would have faced; the "paired P10" column is the percentile of the paired differences:

| mix | median 10y | P10 10y | P10 Sharpe 10y | median 30y | P10 30y | P10 3y | paired P10 10y | median of levels 10y | share ahead 10y |
|---|---|---|---|---|---|---|---|---|---|
| M80_20 | -0.41 | +0.26 | +0.035 | -0.28 | -0.80 | +1.08 | -1.69 | -1.27 | 43% |
| M60_40 | -0.88 | -0.26 | +0.061 | -0.66 | -1.69 | +1.03 | -3.41 | -2.26 | 42% |
| M40_60 | -1.41 | -0.62 | +0.041 | -1.15 | -2.70 | +1.17 | -5.16 | -3.39 | 41% |
| M20_80 | -2.00 | -1.69 | -0.005 | -1.74 | -3.70 | +0.20 | -6.95 | -4.45 | 39% |
| VXUS | -2.67 | -2.73 | -0.065 | -2.43 | -4.80 | -0.44 | -8.88 | -5.41 | 38% |

![Median change in CAGR against 100% VTI](assets/fig05-mix-heatmap.png)

H4 asks whether a 20% slice is insurance with a price: the median 10-year CAGR is below VTI's (-0.41 points a year) and the 10th percentile is above it (+0.26 points; the Sharpe at the 10th percentile is also higher, +0.035). On that reading **H4 passes**. It is a thin pass and it depends on the reading. The median on levels is also below VTI's (-1.27 points). The floor gain of the 20% mix is positive only at 3 and 10 years: at 1, 5, 15, 20 and 30 years it is -0.67, -0.02, -0.22, -0.55 and -0.80 points. The registered wording says "the 10th percentile is above it", which is the comparison of the two distributions' floors, and that is how the draft printed it; the first run of this study had implemented the other reading, the 10th percentile of the paired differences, which is -1.69 points and would have failed. That first run was not committed (the author's log is the only record of it), so the reading is disclosed here rather than proved by the history; the bar and the wording in `meta.yaml` were not changed, and the table above prints both readings. The floor gain is also negative from a 40% slice at 10 years.

## Results: the bad times (H3)

| fund | kind | depth | peak | trough | recovered | months, peak to recovery |
|---|---|---|---|---|---|---:|
| VTI | nominal | -55.4% | 2007-10 | 2009-03 | 2012-03 | 53 |
| VTI | real | -55.2% | 1972-12 | 1974-09 | 1983-04 | 124 |
| SPY | nominal | -55.1% | 2007-10 | 2009-03 | 2012-03 | 54 |
| SPY | real | -53.9% | 2000-08 | 2009-02 | 2013-05 | 153 |
| VT | nominal | -58.3% | 2007-10 | 2009-03 | 2013-05 | 66 |
| VT | real | -55.4% | 2007-10 | 2009-02 | 2013-12 | 74 |
| VXUS | nominal | -61.4% | 2007-10 | 2009-03 | 2017-05 | 114 |
| VXUS | real | -59.0% | 2007-10 | 2009-02 | 2018-01 | 123 |

The maximum drawdown of the full period (daily closes) is -55.4% for VTI, -56.4% for 80/20, -57.6% for 60/40, -58.9% for 40/60, -60.2% for 20/80 and -61.4% for VXUS: it deepens at every 20% step. VXUS has a smaller drawdown than SPY in 16% of the 10-year windows (cap 25%). **H3 passes.** In real terms the worst US episode was 1972-12 to 1983-04 (124 months to recover) and the worst ex-US one 2007-10 to 2018-01 (123 months): both asset classes can leave an investor underwater for ten years.

![Drawdown from the previous peak, daily](assets/fig06-underwater.png)

## Results: correlation

The 36-month correlation of monthly VTI and VXUS returns averaged 0.52 in the 1970s, 0.50 in the 1980s and 0.51 in the 1990s, then 0.85 in the 2000s, 0.85 in the 2010s and 0.85 in the 2020s; it is 0.70 at the end of October 2026 (0.69 over the whole sample). Diversification between the two came mostly from the regimes of the first three decades.

![Correlation](assets/fig07-correlation.png)

## Results: does valuation order the winner? (H5)

The US CAPE (Shiller) of the entry month against the next 10 years' CAGR gap, 563 entries:

| tercile of CAPE | starts | median gap (points a year) | US won |
|---|---:|---|---|
| 6.6 to 15.3 | 188 | -1.5 | 39% |
| 15.3 to 23.3 | 187 | +7.4 | 83% |
| 23.3 to 44.2 | 188 | +2.6 | 63% |

The Spearman correlation is +0.17, inside the band of H5 (-0.3 to 0.3): **H5 passes**; the CAPE does not order the winner linearly. The shape is not nothing: when the CAPE started in the lowest third, ex-US won 61% of the decades; in the middle third the US won 83%. For the entries with CAPE at or above 35 (a **post hoc** cut, 34 entries from 1998-03 to 2001-02) ex-US won every decade, by a median of 2.8 points a year. The CAPE was 39.4 in 2026-11: in the highest third (23.3 to 44.2), where the median gap was +2.6, and above the post hoc cut of 35, where it was -2.8.

![CAPE against the next decade](assets/fig08-cape.png)

## Results: with managed futures stacked on top

Over 1999-12-31 to 2026-11-27, no cost:

| fund | CAGR | volatility | max drawdown | Sharpe (monthly) | $10k ends at |
|---|---|---|---|---|---|
| SPY | 8.11% | 19.3% | -55.1% | 0.463 | 81,436 |
| RSST | 11.60% | 23.1% | -47.0% | 0.567 | 191,517 |
| VT | 6.70% | 19.1% | -58.3% | 0.367 | 57,238 |
| VXUS | 4.92% | 19.6% | -61.4% | 0.255 | 36,441 |
| RSIT | 8.20% | 23.8% | -52.5% | 0.388 | 83,321 |

RSST made 3.5 points a year more than SPY, and RSIT 3.3 more than VXUS, so the US-minus-ex-US gap is 3.2 points a year in the bare stocks and 3.4 in the stacked funds. RSIT beat RSST on CAGR in 24% of 10-year windows and in none of the 20-year ones. **This is by construction**: RSIT is built here as the ex-US base plus RSST's own trend leg, so the stack does not change the geography result, and no conclusion about the real RSIT (seven months old) can be drawn from this section. The correlation of daily VXUS and SPY returns is 0.83; of RSIT with RSST, 0.88.

![Stocks and their trend overlays](assets/fig09-stacked.png)

## Results: the global 60/30/10 as an applied test (H6, H7)

| portfolio | CAGR | volatility | max drawdown | Sharpe (daily, excess of CASHX) | Calmar | $10k ends at | worst point vs SPY |
|---|---|---|---|---|---|---|---|
| G60 | 9.97% | 19.3% | -51.7% | 0.489 | 0.19 | 128,898 | -11.4% |
| G60_BETA | 8.67% | 19.4% | -53.0% | 0.426 | 0.16 | 93,594 | -13.8% |
| US_MIRROR | 12.06% | 20.3% | -48.2% | 0.568 | 0.25 | 213,907 | -6.5% |
| G60_GDE30 | 11.60% | 19.6% | -49.2% | 0.561 | 0.24 | 191,867 | -11.1% |
| MIRROR_GDE30 | 13.12% | 20.1% | -46.3% | 0.618 | 0.28 | 276,069 | -7.6% |
| CURRENT | 13.64% | 22.1% | -42.2% | 0.603 | 0.32 | 312,321 | -19.4% |
| SPY | 8.11% | 19.3% | -55.1% | 0.400 | 0.15 | 81,436 | 0.0% |
| VT | 6.70% | 19.1% | -58.3% | 0.334 | 0.11 | 57,238 | -32.6% |

**H6 passes.** CURRENT makes 13.64% a year against 9.97% for G60 (+3.68 points, bar +2.0) with a maximum drawdown of -42.2% against -51.7%. The legacy study's decision, before the Brazilian tax, was -4.82 points; the rebuild finds -3.93.

**H7 passes.** The US-only mirror makes 12.06% against G60's 9.97%, and with 30% GDE on both MIRROR_GDE30 makes 13.12% against 11.60% for G60_GDE30. The paired Sharpe differences (daily excess returns of the mirror over G60) are +0.079 (Jobson-Korkie-Memmel one-sided p = 0.038, 95% bootstrap interval -0.001 to +0.155) and +0.057 (one-sided p = 0.034, interval +0.001 to +0.111): each is at the edge of significance. Over every 10-year entry, G60 was ahead of the mirror in 10% of the windows (median ratio 0.76), ahead of CURRENT in none (median 0.65) and ahead of SPY in 41% (median 0.96); it was ahead of VT in all of them (median 1.28). The "beta only" version (G60_BETA, 8.67%) is 1.3 points behind G60, and 0.9 with the SPMO intercept at zero: the factor funds are worth something over the market exposure they replace, but a large part of it is the proxy's own intercept.

![G60 against its mirror and CURRENT](assets/fig10-global-60-30-10.png)

![G60 relative to the others](assets/fig11-applied-relative.png)

![Drawdown of the applied portfolios](assets/fig12-applied-underwater.png)

## Robustness

**The five required gates, with the family's honest n.** The ledger holds 14 trials of this study (VTI, VXUS, VT, four intermediate mixes, six applied portfolios and SPY) plus 8 for the cells of the legacy GDE grid that were not rebuilt: n = 22 for the deflated Sharpe. The PBO is computed over the daily returns of the eight applied curves (the six portfolios, SPY and VT; eight clears the library's floor of 4 but is a small set, so read it as a diagnostic).

| portfolio | PBO | DSR p (family n) | walk-forward | bootstrap low | cost stress | all five |
|---|---|---|---|---|---|---|
| G60 | 0.144 | 0.134 | 6/8 | 0.04 | pass | fail |
| US_MIRROR | 0.144 | 0.068 | 6/8 | 0.17 | pass | fail |
| G60_GDE30 | 0.144 | 0.071 | 7/8 | 0.12 | pass | fail |
| MIRROR_GDE30 | 0.144 | 0.040 | 7/8 | 0.22 | pass | pass |
| CURRENT | 0.144 | 0.053 | 7/8 | 0.17 | pass | fail |
| SPY | 0.144 | 0.256 | 6/8 | -0.01 | pass | fail |

The deflated-Sharpe and bootstrap gates of the library use the Sharpe without a risk-free rate (G60's is 0.59 there against 0.489 in excess of CASHX). Only MIRROR_GDE30 passes all five, and by a thin margin on the deflated Sharpe (0.040 against the 0.05 cut). G60 fails the deflated Sharpe (0.134) and has a bootstrap lower bound of 0.04 at 99.9%; CURRENT fails it by 0.003 (0.053). Of the two monitoring gates (the last 12 and 3 months), every portfolio fails the 3-month one and CURRENT also fails the 12-month one; they are read after promotion and do not enter the verdict. The deflated Sharpe is a floor: the weights of 60/30/10 and CURRENT were chosen by the author looking at 2000-2026, and the 24 ex-US variants of another legacy study (return-stacking/004) are not counted.

**Costs, delay and cadence.** CAGR of each portfolio with no cost, at 2x and 3x the 5 bps, one session later and with yearly and daily rebalancing:

| portfolio | base | no_cost | cost_2x | cost_3x | d_plus_1 | yearly_rebalance | daily_rebalance |
|---|---|---|---|---|---|---|---|
| G60 | 9.97% | 9.98% | 9.95% | 9.94% | 10.01% | 9.88% | 10.05% |
| G60_BETA | 8.67% | 8.68% | 8.65% | 8.64% | 8.71% | 8.60% | 8.70% |
| US_MIRROR | 12.06% | 12.07% | 12.04% | 12.03% | 12.11% | 11.88% | 12.04% |
| G60_GDE30 | 11.60% | 11.62% | 11.59% | 11.57% | 11.64% | 11.54% | 11.70% |
| MIRROR_GDE30 | 13.12% | 13.14% | 13.11% | 13.09% | 13.17% | 13.01% | 13.14% |
| CURRENT | 13.64% | 13.66% | 13.62% | 13.61% | 13.73% | 13.71% | 13.83% |

No ordering changes: G60 stays below its mirror and below CURRENT in every column.

**Sub-periods and stress** (CAGR in 2000-2012 and 2013-2026, total return in four stress windows):

| portfolio | 2000-2012 CAGR | 2013-2026 CAGR | dot-com | GFC | COVID | calendar 2022 |
|---|---|---|---|---|---|---|
| G60 | 6.03% | 13.60% | -31.0% | -50.0% | -35.2% | -4.1% |
| G60_BETA | 4.38% | 12.65% | -37.7% | -51.3% | -34.3% | -7.8% |
| US_MIRROR | 7.01% | 16.84% | -23.7% | -45.8% | -35.8% | -2.6% |
| G60_GDE30 | 8.22% | 14.70% | -33.9% | -47.1% | -34.5% | -8.9% |
| MIRROR_GDE30 | 8.95% | 17.02% | -29.0% | -44.0% | -35.0% | -7.8% |
| CURRENT | 9.80% | 17.14% | -30.2% | -38.8% | -39.0% | -15.7% |
| SPY | 1.77% | 14.27% | -47.4% | -55.1% | -33.7% | -18.1% |
| VT | 2.63% | 10.48% | -47.8% | -57.9% | -34.1% | -18.0% |

G60 trails its mirror in both halves (6.0% against 7.0% to 2012; 13.6% against 16.8% since), so the result is not one era. CURRENT leads G60 in both. The price of CURRENT is in the sleeve and the 35% GDE: it is the deepest of the six in COVID (-39.0%) and in 2022 (-15.7%).

**The factor stand-ins.** The gaps that carry H6 and H7 (points a year), in the base, with the SPMO proxy's intercept at zero, and since 2019-09-26, when SPMO, AVUV, AVDV, AVEM and IDMO are all real funds:

| variant | window | mirror - G60 | mirror - G60 (30% GDE) | CURRENT - G60 | G60_BETA - G60 |
|---|---|---|---|---|---|
| base | 1999-12-31 to 2026-11-27 | +2.09 | +1.52 | +3.68 | -1.30 |
| SPMO intercept zero | 1999-12-31 to 2026-11-27 | +1.81 | +1.33 | +4.07 | -0.90 |
| since 2019-09-26 | 2019-09-26 to 2026-11-27 | +2.23 | +1.64 | +3.45 | -1.58 |

The signs and the order of H6 and H7 hold in every variant; the sizes move by 0.1 to 0.4 points.

**The panel.** The VT proxy weight of 0.50 and 0.65 instead of 0.52:

| US weight of the VT proxy | CAGR | max drawdown | CAGR above SPY, 10y | CAGR above SPY, 20y | median ratio, 20y |
|---|---|---|---|---|---|
| 0.52 | 10.15% | -58.3% | 44% | 19% | 0.81 |
| 0.5 | 10.15% | -58.3% | 45% | 19% | 0.81 |
| 0.65 | 10.14% | -58.1% | 45% | 19% | 0.84 |

The proxy weight moves VT's 10-year share by about 1 point; it matters more at 30 years (7% to 10%). With the simulated series alone (no real fund spliced in) the VXUS shares against SPY are 42%, 34%, 39%, 40%, 22%, 11% and 0% at 1, 3, 5, 10, 15, 20 and 30 years, the same as the rebuilt panel to the point. Ending the panel on 2026-09-30 (the draft's date) gives 41%, 34%, 39%, 40%, 22%, 11% and 0%; extending the headline to 2026-11-27 gives VXUS 8.66% a year, VTI 10.93%, SPY 10.98%.

## What changed vs the original post

There was no published post. The draft (`post/reddit.md` of the legacy study, never published) is the object of this section, plus the legacy study of the 60/30/10 (`global-60-30-10`, dead end). Numbers below are from the draft's own series: VTISIM, VXUSSIM and SPYSIM with no splice, 1969-12-31 to 2026-09-30, no expense ratio, yearly rebalanced mixes. 104 of 110 cells fall inside the tolerances (registered: 3 points on a share and 0.03 on a ratio; ad hoc, set in `run.py` and committed with the results (the interval and CAPE >= 35 median cells were added in the first fix round), not in `meta.yaml`: 0.3 points a year on a change against VTI, 0.005 on a premium, 0.01 on its interval, 0.05 on a p, 0.15 on an independent-window count, 0.05 and 0.02 on the VXUS / VTI peak and latest ratio, 0.03 on a correlation, 0.05 on the Spearman, 0.01 on a CAPE-tercile median gap and on the CAPE >= 35 median, 2 on the CAPE >= 35 count, 10% on a final wealth):

| cell | draft | rebuilt | within tolerance |
|---|---|---|---|
| VXUS CAGR above SPY, 1y | 0.42 | 0.416 | yes |
| VT CAGR above SPY, 1y | 0.42 | 0.425 | yes |
| VXUS Sharpe above SPY, 1y | 0.42 | 0.424 | yes |
| VXUS drawdown smaller, 1y | 0.28 | 0.276 | yes |
| independent windows, 1y | 56.7 | 56.7 | yes |
| VXUS CAGR above SPY, 10y | 0.4 | 0.4 | yes |
| VT CAGR above SPY, 10y | 0.43 | 0.459 | yes |
| VXUS Sharpe above SPY, 10y | 0.34 | 0.343 | yes |
| VXUS drawdown smaller, 10y | 0.16 | 0.16 | yes |
| independent windows, 10y | 5.7 | 5.7 | yes |
| VXUS CAGR above SPY, 20y | 0.11 | 0.113 | yes |
| VT CAGR above SPY, 20y | 0.16 | 0.19 | no |
| VXUS Sharpe above SPY, 20y | 0.08 | 0.0814 | yes |
| VXUS drawdown smaller, 20y | 0.11 | 0.113 | yes |
| independent windows, 20y | 2.8 | 2.8 | yes |
| VXUS CAGR above SPY, 30y | 0 | 0 | yes |
| VT CAGR above SPY, 30y | 0.01 | 0.0745 | no |
| VXUS Sharpe above SPY, 30y | 0 | 0 | yes |
| VXUS drawdown smaller, 30y | 0.1 | 0.102 | yes |
| independent windows, 30y | 1.9 | 1.9 | yes |
| VTI CAGR above SPY, 10y | 0.53 | 0.534 | yes |
| VTI Sharpe above SPY, 10y | 0.43 | 0.427 | yes |
| VTI drawdown shallower than SPY, 10y | 0.01 | 0.00712 | yes |
| M80_20 CAGR above SPY, 10y | 0.46 | 0.463 | yes |
| M80_20 Sharpe above SPY, 10y | 0.5 | 0.498 | yes |
| M80_20 drawdown shallower than SPY, 10y | 0.24 | 0.237 | yes |
| M60_40 CAGR above SPY, 10y | 0.46 | 0.456 | yes |
| M60_40 Sharpe above SPY, 10y | 0.48 | 0.477 | yes |
| M60_40 drawdown shallower than SPY, 10y | 0.31 | 0.306 | yes |
| VXUS wealth ratio median, 1y | 0.96 | 0.962 | yes |
| VXUS wealth ratio P10, 1y | 0.83 | 0.832 | yes |
| VXUS wealth ratio P90, 1y | 1.18 | 1.18 | yes |
| VXUS wealth ratio median, 10y | 0.83 | 0.831 | yes |
| VXUS wealth ratio P10, 10y | 0.44 | 0.437 | yes |
| VXUS wealth ratio P90, 10y | 1.46 | 1.46 | yes |
| VXUS wealth ratio median, 20y | 0.59 | 0.586 | yes |
| VXUS wealth ratio P10, 20y | 0.42 | 0.424 | yes |
| VXUS wealth ratio P90, 20y | 1.03 | 1.03 | yes |
| VXUS wealth ratio median, 30y | 0.55 | 0.545 | yes |
| VXUS wealth ratio P10, 30y | 0.24 | 0.24 | yes |
| VXUS wealth ratio P90, 30y | 0.73 | 0.73 | yes |
| VT wealth ratio median, 10y | 0.95 | 0.973 | yes |
| VT wealth ratio median, 20y | 0.78 | 0.828 | no |
| VT wealth ratio median, 30y | 0.75 | 0.836 | no |
| $10k final, SPY ($ million) | 3.93 | 3.93 | yes |
| $10k final, VTI ($ million) | 3.85 | 3.85 | yes |
| $10k final, VT ($ million) | 2.26 | 2.57 | no |
| $10k final, VXUS ($ million) | 1.21 | 1.21 | yes |
| VXUS over VTI, peak | 2.3 | 2.3 | yes |
| VXUS over VTI, now | 0.32 | 0.316 | yes |
| premium VTI-VXUS 1970-2026 | 0.02 | 0.0203 | yes |
| interval low VTI-VXUS 1970-2026 | -0.017 | -0.0176 | yes |
| interval high VTI-VXUS 1970-2026 | 0.057 | 0.0561 | yes |
| p VTI-VXUS 1970-2026 | 0.28 | 0.283 | yes |
| premium VTI-VXUS 1970-1997 | 0.011 | 0.0111 | yes |
| interval low VTI-VXUS 1970-1997 | -0.057 | -0.0566 | yes |
| interval high VTI-VXUS 1970-1997 | 0.075 | 0.0759 | yes |
| p VTI-VXUS 1970-1997 | 0.74 | 0.737 | yes |
| premium VTI-VXUS 1998-2026 | 0.029 | 0.0293 | yes |
| interval low VTI-VXUS 1998-2026 | -0.006 | -0.00559 | yes |
| interval high VTI-VXUS 1998-2026 | 0.061 | 0.0613 | yes |
| p VTI-VXUS 1998-2026 | 0.09 | 0.0853 | yes |
| premium VTI-VT 1970-2026 | 0.009 | 0.00709 | yes |
| interval low VTI-VT 1970-2026 | -0.011 | -0.0112 | yes |
| interval high VTI-VT 1970-2026 | 0.029 | 0.0244 | yes |
| p VTI-VT 1970-2026 | 0.35 | 0.438 | no |
| premium VTI-VXUS 1994-2026 | 0.046 | 0.0426 | yes |
| interval low VTI-VXUS 1994-2026 | 0.009 | 0.00557 | yes |
| interval high VTI-VXUS 1994-2026 | 0.081 | 0.0779 | yes |
| p VTI-VXUS 1994-2026 | 0.01 | 0.0191 | yes |
| M80_20 median 10y change (points a year) | -0.4 | -0.41 | yes |
| M80_20 P10 10y change (points a year) | 0.3 | 0.298 | yes |
| M80_20 median 30y change (points a year) | -0.3 | -0.275 | yes |
| M80_20 P10 30y change (points a year) | -0.8 | -0.792 | yes |
| M60_40 median 10y change (points a year) | -0.9 | -0.877 | yes |
| M60_40 P10 10y change (points a year) | -0.2 | -0.239 | yes |
| M60_40 median 30y change (points a year) | -0.7 | -0.658 | yes |
| M60_40 P10 30y change (points a year) | -1.7 | -1.69 | yes |
| M40_60 median 10y change (points a year) | -1.4 | -1.41 | yes |
| M40_60 P10 10y change (points a year) | -0.6 | -0.581 | yes |
| M40_60 median 30y change (points a year) | -1.1 | -1.15 | yes |
| M40_60 P10 30y change (points a year) | -2.7 | -2.7 | yes |
| M20_80 median 10y change (points a year) | -2 | -2 | yes |
| M20_80 P10 10y change (points a year) | -1.6 | -1.65 | yes |
| M20_80 median 30y change (points a year) | -1.7 | -1.73 | yes |
| M20_80 P10 30y change (points a year) | -3.7 | -3.7 | yes |
| VXUS median 10y change (points a year) | -2.7 | -2.66 | yes |
| VXUS P10 10y change (points a year) | -2.7 | -2.69 | yes |
| VXUS median 30y change (points a year) | -2.4 | -2.43 | yes |
| VXUS P10 30y change (points a year) | -4.8 | -4.8 | yes |
| max drawdown VTI | -0.55 | -0.554 | yes |
| max drawdown SPY | -0.55 | -0.551 | yes |
| max drawdown VT | -0.58 | -0.58 | yes |
| max drawdown VXUS | -0.61 | -0.614 | yes |
| 36-month correlation, 1970s | 0.52 | 0.521 | yes |
| 36-month correlation, 1980s | 0.5 | 0.501 | yes |
| 36-month correlation, 1990s | 0.51 | 0.509 | yes |
| 36-month correlation, 2000s | 0.85 | 0.852 | yes |
| 36-month correlation, 2010s | 0.85 | 0.848 | yes |
| 36-month correlation, 2020s | 0.86 | 0.856 | yes |
| 36-month correlation, latest | 0.72 | 0.716 | yes |
| Spearman CAPE vs 10y gap | 0.17 | 0.169 | yes |
| CAPE tercile 1 median gap | -0.015 | -0.0151 | yes |
| CAPE tercile 1 US wins | 0.38 | 0.388 | yes |
| CAPE tercile 2 median gap | 0.074 | 0.0736 | yes |
| CAPE tercile 2 US wins | 0.83 | 0.829 | yes |
| CAPE tercile 3 median gap | 0.026 | 0.0259 | yes |
| CAPE tercile 3 US wins | 0.63 | 0.631 | yes |
| CAPE >= 35 starts | 34 | 34 | yes |
| CAPE >= 35 median gap | -0.027 | -0.0274 | yes |

The six cells outside are all about VT: the draft's VT is the reference site's own series, which the database lacks, so VT here is the 0.52/0.48 proxy of the two simulated series (its $10k ends at $2.57 million against the draft's $2.26 million; 7.5% of 30-year windows ahead of SPY against 1%). Every compared cell that depends on VTI, VXUS or SPY alone reproduces (the draft's real-terms drawdown durations are not compared: its figure is the longest stretch under water, not the deepest episode).

The legacy study of the applied test, pre-tax, to 2026-09-30, rebuilt on the same window (CAGR, Sharpe, maximum drawdown; the legacy Sharpe may use another convention):

| portfolio | legacy CAGR | rebuilt CAGR | legacy Sharpe | rebuilt Sharpe | legacy max DD | rebuilt max DD | within |
|---|---|---|---|---|---|---|---|
| SPY | 8.34% | 8.34% | 0.48 | 0.41 | -55.1% | -55.1% | no |
| VT | 7.08% | 6.94% | 0.39 | 0.35 | -58.4% | -58.3% | no |
| CURRENT | 14.92% | 14.45% | 0.68 | 0.64 | -41.3% | -42.2% | no |
| G60_BETA | 9.22% | 9.04% | 0.48 | 0.44 | -53.7% | -53.0% | no |
| G60 | 10.10% | 10.51% | 0.52 | 0.52 | -52.9% | -51.7% | no |
| G60_GDE30 | 11.93% | 12.23% | 0.61 | 0.59 | -50.5% | -49.2% | yes |
| MIRROR_GDE30 | 12.88% | 13.75% | 0.67 | 0.65 | -47.3% | -46.3% | no |

Why the rebuild is not identical:

- **Ex-US proxies and no factor premium.** The legacy work used Ken French ex-US factors for AVDV and VEA/VWO series; here IDMO, AVDV and AVEM are VXUS less an expense ratio before their launches, so G60's ex-US factor sleeves carry no premium before 2016 and 2019. The legacy G60 is 10.10%, here 10.51%: higher despite the missing ex-US premium, so the gap comes from elsewhere (the SPMO intercept, the RSIT construction, the sleeve rules), and the stand-ins are not isolated one by one.
- **RSIT** is built (VXUS plus the trend leg), not a fund.
- **The window ends 2026-11-27**, two months after the legacy's; the legacy tables on its own window are the rows above.
- **No tax.** The legacy decisions are after a 15% Brazilian tax (-4.3 and -1.0 points); this study has no tax model, so the comparison is with the legacy pre-tax numbers (-4.8).
- **Sleeve of CURRENT.** The 20% sleeve is rebuilt from the rule's text (SMA 200, 2% band, signal at the close, next session, UPRO or IEF); the legacy number is 14.92% against 14.45% here.
- **VT** is a proxy before 2008 (the draft's was the site's VT).
- **Two additions of the draft** (the 1994 cut and the CAPE >= 35 cut) were made after it saw its result; here both are reported as post hoc and neither carries a bar.
- **VEA and VWO leave the scoreboard** (no VEASIM or VWOSIM).
- **No extra expense ratio** before the funds' launches (0.03% to 0.09%), as in the draft.

## Conclusion / what I'd run

The descriptive result is the strongest part: over 1970 to 2026 the US beat ex-US stocks by 2.07 points a year, with an interval from -1.7 to +5.5, and the win rate of ex-US falls with the horizon beyond 10 years (42%, 34%, 39%, 40%, 22%, 11%, 0% at 1 to 30 years). A holder of a 20% slice paid about 0.4 points a year at the median and bought a better floor at 3 and 10 years only, on the levels reading. The study does not recommend a portfolio: no fund here was chosen by a test that survived the family's n, and the one portfolio that passes the five gates (MIRROR_GDE30) is a US-only mirror with gold. On the applied question, the global 60/30/10 loses to the portfolio the legacy work kept (-3.7 points a year before tax) and to its US-only mirror (-2.1 points; -1.5 with 30% GDE), in both halves of the period, which agrees with the legacy rejection; the size of the mirror gap depends on the stand-ins (1.3 to 2.2 points across the variants). What I would run next: nothing of this as a fixed allocation; I would carry the finding, that geography has been the expensive part of the 60/30/10, into the study that compares the stacked international funds (return-stacking/004 in the migration order), with RSIT's real history when it has more than a year of it.

## Caveats

- **The bars were fixed after reading the draft and the legacy.** They test the reconstruction, not a fresh claim; the family of 22 includes 8 legacy cells and is a floor for the deflated Sharpe.
- **Overlapping windows.** The shares are of overlapping windows; the independent counts (5.7 at 10 years, 1.9 at 30) are the honest sample size.
- **H4 depends on a reading.** The registered wording passes; the paired reading fails (see the section above). The report prints both.
- **The RSIT gap is not zero.** `meta.yaml` says the gap of RSIT over RSST "is zero by construction"; what is zero by construction is the difference between the two trend legs, and the gap equals the geography gap (3.4 points), as the stacked section says. `meta.yaml` was not edited after the run.
- **Funds with no real history.** RSIT is seven months old and a built series here; IDMO, AVDV and AVEM are VXUS less an expense ratio before their launches and carry no ex-US factor premium; SPMO before 2015 is a proxy (study static-leverage/003's R2 of 0.24); RSSTSIM is a proxy before 2023 (study return-stacking/000: R2 0.874 against its components); VT before 2008 is a proxy.
- **Simulated ex-US before 1996** is the same as the developed-market series; it closes before New York (see Data & method).
- **No tax and no Brazilian currency.** USD, before the 15% tax; the program models none for this study.
- **Expense ratios before launch** are not charged on VTI, VXUS and SPY (0.03% to 0.09% a year); at 0.06% over 56 years that is about 3% of final wealth.
- **Due diligence** (dates are the pages' own; nothing here is a recommendation). VXUS: Vanguard Total International Stock ETF, expense ratio 0.05%, tracks the FTSE Global All Cap ex US Index, inception 2011-01-26, about $162 billion of ETF-class assets (stockanalysis.com, read 2026-12-08, no as-of date; the Vanguard fact sheet of 2026-09-30 shows $163.2 billion for the ETF class and $649.3 billion for the fund). VT: Vanguard Total World Stock ETF, 0.06%, tracks the FTSE Global All Cap Index by sampling, inception 2008-06-24, about $84 billion on stockanalysis.com (2026-12-08) and about $102 billion on Yahoo Finance (2026-09-25): the sources disagree and the issuer's page, which would settle it, could not be read. RSIT: Return Stacked International Stocks & Managed Futures ETF, net and gross expense ratio 0.98%, $82.43 million of net assets, inception 2026-05-06, all from the issuer's own page as of 2026-12-07; its exposure is 100% international equity plus 100% managed futures (SG Trend Index, ReSolve as advisor); the page states no closure risk, but at $82 million and seven months old closure is a risk to price in. VTI, SPMO, AVUV, IDMO, AVDV, AVEM, UPRO, IEF, GDE and RSST appear as history or as stand-ins and did not get a new due diligence here; the 2026 figures for RSST, GDE, SPMO and AVUV are in studies static-leverage/002, return-stacking/000 and static-leverage/003.

## Reproduce

```sh
uv run python studies/static-leverage/004-ex-us-rolling-windows/src/run.py
```

Writes `results/summary.json`, `results/tables.md` and `assets/fig01` to `fig12`. Bars, dates, weights and the family come from `meta.yaml`, committed before the first run; the run reproduces the summary and the figures byte for byte. Offline tests: `uv run pytest studies/static-leverage/004-ex-us-rolling-windows/tests`.

## References

- Shiller, R. J. Cyclically adjusted price-earnings ratio (online data, series in the market database as `SHILLER_CAPE`).
- Politis, D. N. and Romano, J. P. (1994). The stationary bootstrap. Journal of the American Statistical Association 89(428).
- Bailey, D. H. and Lopez de Prado, M. (2014). The deflated Sharpe ratio. Journal of Portfolio Management 40(5); Bailey, Borwein, Lopez de Prado and Zhu (2017), The probability of backtest overfitting. Journal of Computational Finance 20(4).
- Jobson, J. D. and Korkie, B. M. (1981), with Memmel's (2003) correction: Sharpe ratio difference test.
- Studies static-leverage/001-leveraged-vt (VT proxy), static-leverage/002-beat-spy-static-stacks, return-stacking/000-return-stacked-core and static-leverage/003-return-stacking-10626-mixes (fund series), static-leverage/000-ntsx-gde-shootout (splice and schedule rules).
- Return Stacked ETFs, fund pages (returnstackedetfs.com, 2026-12-07); Vanguard fact sheets for VXUS and VT.
