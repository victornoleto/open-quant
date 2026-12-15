---
title: "10,626 static return-stacked mixes, the premium they borrow from the past, how overfit the best one is and 938 dynamic rules that lose, 2000-2026"
slug: static-leverage/003-return-stacking-10626-mixes
date: 2026-12-08
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1xejrbz/return_stacking_backtest_10626_mixes_of_rsst_gde/
  id: 1xejrbz
  date: 2026-10-24
series: static-leverage
asset_class: [us-equity, treasuries, gold, managed-futures, small-cap-value, momentum]
topics: [return-stacking, static-allocation, overfitting, dynamic-allocation, relative-drawdown]
related: [return-stacking/000-return-stacked-core, static-leverage/002-beat-spy-static-stacks, static-leverage/000-ntsx-gde-shootout]
---

# 10,626 static return-stacked mixes, the premium they borrow from the past, how overfit the best one is and 938 dynamic rules that lose, 2000-2026

**TL;DR**

- All eight registered bars pass, but each was set after reading the post's numbers, so they test the rebuild, not the claim. Over 1999-12-31 to 2026-11-27 the 40/35/25 mix (ZMIX: RSST 40 / GDE 35 / ZROZ 25) has a CAGR of 12.12% against SPY's 8.11% and a maximum drawdown of -31.5% against -55.1%; the paired Sharpe difference is +0.267 (0.668 against 0.400), p = 0.027 (Jobson-Korkie-Memmel) and 0.025 (bootstrap), with a 95% interval of 0.001 to 0.522: a real edge on this history, measured loosely. It is wide, not a point: 97.3% of the 10,626 mixes of RSST, GDE, ZROZ, AVUV and SPMO in steps of 5% beat SPY on both criteria (the post says 95.5%), thinning where a mix holds no ZROZ (93.8%) or more than half in it (78.7%).
- It depends on the premium the diversifiers earned in 2000-2026, mostly gold. With half of it the five main mixes make 9.8% to 11.0% (SPY 8.1%) and 89.5% of the 10,626 still win on both criteria; with none they make 7.6% to 8.6%, level with SPY, 40.5% of the 10,626 win on both and 96.4% still have a shallower drawdown. A 2x ZROZ or TMF sleeve in place of the 25% ZROZ adds 0.45 points of CAGR at best, lowers the Sharpe and loses 28.3% and 30.0% in 2022 against 17.1%. In bootstrap paths at half the premium the chance of a drawdown worse than SPY's is 2.4% for ZMIX and 1.4% for ZAV, and 45.1%, 54.6% and 57.2% for NOB_SSO, R30G60S10 and R10G90.
- Picking the best of the 10,626 is overfit: the probability of backtest overfitting is 0.877 (the post says 0.92; a parity run on the post's window gives 0.742, still above the 0.5 bar). The deflated-Sharpe p at the family's n of 70,252 is 0.592 for ZMIX, and no portfolio, SPY included, passes the five required gates (the deflated Sharpe and the PBO fail for every one): by the study's own gates no mix here is a deployable edge.
- The 938 rebuilt dynamic rules lose to the fixed mixes out of sample (2006-2026, 5 bps, D+1, 15% tax): the track that re-picks the best CAGR rule each December makes 10.89% after tax against 13.73% for NOB, the track that re-picks by Sharpe has a Sharpe of 0.498 against ZMIX's 0.681, and the PBO of the 938 rules is 0.869. The rule that wins in hindsight over the full window (mom_rel, 17.1%) is C1's pick in only 7 of 21 Decembers, from 2017 on.
- In the SPY-relative lens, ZUPRO (RSST 40 / GDE 30 / ZROZ 20 / UPRO 10) has its longest stretch behind SPY at 36 months against 120 for ZAV, and the best of 53,130 mixes with a worst point no deeper than -15% (RSST 5 / GDE 50 / SPMO 35 / UPRO 10) holds 10% in UPRO and ends at 2.08 times SPY's wealth; at half the premium that falls to 1.50 times. The post's search result (REL, 2.01 times) is not reproduced exactly, and the winner holds 35% of SPMO, a proxy before 2015.

## Why

Post 19 (r/LETFs, 2026-10-24) is the first of a four-post series on return stacking. It runs the five funds the series uses (RSST: S&P 500 plus managed futures; GDE: S&P 500 plus gold; ZROZ: 25+ year zero-coupon Treasuries; AVUV: small-cap value; SPMO: S&P 500 momentum) through eight steps: the best mix, what long Treasuries add, what happens if gold, trend, bonds and the factors pay half of their 2000-2026 premium or nothing, whether 2x ZROZ or TMF is better than ZROZ, how likely a drawdown worse than SPY's is, whether fine-tuning the weights is overfit, whether 944 dynamic rules beat the fixed mixes, and what changes if "drawdown" means falling behind SPY. This study rebuilds all eight on the market store and puts the post's claims to registered bars.

Eight hypotheses (H1 to H8) are registered with bars before the first run (`meta.yaml`, family `return-stacking-mix-search`). The ledger counts every configuration looked at: 70,246 for this study (the union of the three weight grids, 69,300; four off-grid portfolios; 938 rules; four walk-forward processes) and six legacy gradient-boosting rules that are not rebuilt, 70,252 in the family, which is the n the deflated Sharpe and the PBO read. The study builds on static-leverage/002 (the static stacks and the dual criterion), return-stacking/000 (RSSTSIM and the core mix) and static-leverage/000 (the series splices).

## Data & method

- **Data**: total-return series of the market store, read through `oq_tools.core.backtest.load_prices` and `oq_data.store` (SPYSIM, GLDSIM, TLTSIM, GDESIM, ZROZSIM, VBRSIM, UPROSIM, SSOSIM, TMFSIM, RSSTSIM, CASHX, the Ken French momentum factor and CPI, and the real funds). The base day is 1999-12-31 and the last session is 2026-11-27 (6,768 sessions); the post ends on 2026-09-30, so a parity run on that window sits beside the rebuilt one.
- **Funds**: each fund is its real series from launch, spliced by returns onto the simulation that stands for it before (RSST: RSSTSIM, built in study return-stacking/000). SPY is buy-and-hold. Expense ratios are taken at the fund's rate from launch and, before it, only where the simulation does not already carry it:

| Fund | ER (% a year) | Overlap from | Correlation | CAGR gap (sim − fund) | Identical | Paid before launch (% a year) |
|---|---:|---|---:|---:|---|---:|
| GDE | 0.20 | 2022-03-18 | 0.9936 | -0.08% | no | 0.00 |
| ZROZ | 0.15 | 2009-11-05 | 0.9998 | 0.01% | no | 0.00 |
| AVUV | 0.25 | 2019-09-27 | 0.9721 | -3.04% | no | 0.00 |
| UPRO | 0.91 | 2009-06-26 | 1.0000 | 0.00% | yes | 0.91 |
| SSO | 0.89 | 2006-06-22 | 0.9997 | 0.01% | no | 0.00 |
| TMF | 1.05 | 2009-04-17 | 0.9998 | -0.09% | no | 0.00 |

  UPRO is the only series the rule charges before launch (0.91% a year), because UPROSIM is a gross simulation of three times the index. The AVUV simulation is the Vanguard small-cap value series, which runs 3.04 points a year below the real fund over the overlap (correlation 0.972), a known gap that is not corrected.
- **SPMO**: there is no simulation of the momentum fund in the store (the post uses its own SPMOSIM). Before the 2015 launch SPMO is a proxy, SPY plus an intercept plus a beta on the Ken French momentum factor, fitted on the real fund from 2015-10-13 to 2026-09-30:

| Measure | Value |
|---|---|
| Fit window | 2015-10-13 to 2026-09-30 (2757 sessions) |
| Intercept (% a year) / beta on MOM | 3.08 / 0.313 |
| R2 (daily) | 0.243 |
| Correlation, daily / monthly | 0.868 / 0.916 |
| Monthly tracking error (annualised) | 7.17% |
| CAGR of the real fund / of the proxy | 19.22% / 19.66% |

  The fit is weak (R2 0.24 daily, correlation 0.916 monthly) and carries an intercept of 3.08% a year, which flatters the proxy; a variant with no intercept is in the robustness section. This proxy is the largest source of difference from the post.
- **The engine**: a fixed-weight mix is simulated by monthly rebalancing at the close of the last session of the month, 5 bps a side on the traded value, with the first purchase at the close of the base day. The 10,626 mixes (and the grids of 53,130 and 10,626 for the relative lens) are not simulated one by one: a vectorised engine replays the simulator's cash and holdings month by month for 2,000 mixes at a time and keeps the month-end equity and running sums, and the tests prove it equal to `oq_tools.core.sim.simulate` on synthetic data. The named portfolios go through the simulator itself.
- **Premium haircuts**: to give a diversifier half or none of its premium, a constant daily drag is solved for each leg so that its growth equals the geometric blend of the real series and a baseline (gold to CPI; trend and bonds to cash; AVUV and SPMO to SPY). The drag is rebuilt with the leverage of each fund (GDE carries -0.9 of the gold drag, 2x ZROZ -2 of the ZROZ drag, TMF -3 of the TLT drag):

| Premium kept | gold | trend | zroz | tlt | avuv | spmo |
|---|---:|---:|---:|---:|---:|---:|
| half | 3.42% | 1.56% | 1.49% | 1.07% | 1.44% | 1.78% |
| none | 6.84% | 3.12% | 2.98% | 2.15% | 2.88% | 3.56% |

- **Portfolios**: ZMIX = RSST 40 / GDE 35 / ZROZ 25; ZAV = RSST 40 / GDE 30 / ZROZ 20 / AVUV 10; NOB = RSST 50 / GDE 30 / AVUV 20 (no bonds); EVEN = RSST 40 / GDE 40 / AVUV 10 / SPMO 10; HALF = RSST 50 / GDE 50; REL = RSST 40 / GDE 40 / AVUV 10 / UPRO 10 (the post's best mix for the relative lens); the others are in the tables. All weights are in the summary.
- **The dual criterion** is strict: a portfolio beats SPY on a window when its CAGR is higher and the maximum drawdown inside the window is shallower. Sharpe is the daily excess return over CASHX annualised by the square root of 252; the post's monthly Sharpe (excess of T-bills, square root of 12) is shown as "post's".
- **The dynamic rules**: 938 rules in 13 families (relative and absolute momentum, dual momentum, risk parity and minimum variance, volatility targeting, regime switches, correlation gates, drawdown control, mixes of those with volatility targeting, and ridge regressions), rebuilt in numpy on the grid of the legacy work. Optimisers (minimum variance, maximum Sharpe, maximum diversification, ERC, HRP) are exact long-only solvers by active-set enumeration, not SLSQP. Each December from 2005 to 2025 a track picks one rule from the data up to that day (C1: the best CAGR among the rules whose maximum drawdown is not worse than SPY's, with a fallback to NOB; C2: the best Sharpe, with ZMIX as reference), the rule decides on the last session of each month and trades one session later (D+1), 5 bps a side, with the Brazilian 15% tax on realised gains (`sim.simulate(tax_rate)`). Two static controls pick among the 10,626 fixed mixes the same way.
- **Bootstrap**: stationary bootstrap of the daily returns (mean block 252 sessions, 2,000 paths, the same indices for every curve), counting the paths in which a portfolio's maximum drawdown is worse than SPY's in the same path.
- **PBO**: CSCV with 10 blocks of monthly excess returns ranked by Sharpe (252 combinations); 16 blocks (12,870 combinations) as a robustness for the smaller spaces.
- **The relative lens**: month-end entries; for each of the horizons 3, 5, 10, 15 and 20 years the ratio of the mix's wealth to SPY's; final wealth over SPY is the average of the horizons weighted 3:5:10:15:20, the share of windows ahead, the worst point of the ratio below its start (daily closes for the named mixes, month ends in the searches) and the longest stretch behind SPY in windows of 10 years.
- **Gates**: `oq_tools.validation.run_gates` with the family's n (70,252) for the deflated Sharpe; the PBO gate is computed outside (over each portfolio's own search space) and the five required gates are recomputed from the rest.

## Results: the eight bars

Every bar is the registered one; the table recomputes each from `results/summary.json`.

| Hypothesis | Measured | Result |
|---|---|---|
| H1 ZMIX beats SPY on CAGR and max drawdown, paired Sharpe test p < 0.05 (both readings), Sharpe above NOB's | CAGR +4.01 pp, max DD +23.62 pp; Sharpe diff +0.267, p = 0.0270 (JKM), 0.0247 (bootstrap); Sharpe ZMIX 0.668 vs NOB 0.596 | pass |
| H2 at least 90% of the 10,626 mixes beat SPY on both criteria | 97.3% (10342 of 10626) | pass |
| H3 half premium: CAGR above SPY for the five mixes; no premium: max drawdown shallower than SPY | half CAGR ZMIX 9.8%, ZAV 10.0%, NOB 10.8%, EVEN 10.9%, HALF 11.0% (SPY 8.1%); no-premium max DD ZMIX -32.9%, ZAV -36.9%, NOB -49.9%, EVEN -48.4%, HALF -47.7% (SPY -55.1%) | pass |
| H4 ZMIX beats 2x ZROZ and TMF on Sharpe and on calendar 2022 | Sharpe ZMIX 0.668, ZMIX_2XZROZ 0.634, ZMIX_TMF 0.615; 2022 ZMIX -17.1%, ZMIX_2XZROZ -28.3%, ZMIX_TMF -30.0% | pass |
| H5 half premium: P(max DD worse than SPY's) at most 5% for ZMIX and ZAV, at least 40% for NOB_SSO, R30G60S10, R10G90 | ZMIX 2.4%, ZAV 1.4%, NOB_SSO 45.2%, R30G60S10 54.6%, R10G90 57.2% | pass |
| H6 PBO of the 10,626 mixes at least 0.5 | 0.877 (10 blocks, 252 combinations) | pass |
| H7 out of sample, with 5 bps, D+1 and 15% tax: C1's CAGR below NOB's, C2's Sharpe below ZMIX's, PBO of the 938 rules at least 0.5 | CAGR after tax C1 10.89% vs NOB 13.73%; Sharpe after tax C2 0.498 vs ZMIX 0.681; PBO 0.869 | pass |
| H8 ZUPRO's longest stretch behind SPY at most half of ZAV's; the 53,130 search with worst point >= -15% holds 5% to 15% UPRO | stretch 36 vs 120 months; argmax RSST 5 / GDE 50 / SPMO 35 / UPRO 10 (worst point -14.1%) | pass |

## Results: the mixes (steps 1 and 2)

![Growth of 1 on a log scale for ZMIX, ZAV, NOB, REL and SPY](assets/fig01-growth.png)

![Drawdown from the previous peak for ZMIX, ZAV, NOB, REL and SPY](assets/fig02-underwater.png)

| Portfolio | Weights | CAGR | Vol | Sharpe (excess of CASHX) | Sharpe (monthly, post's) | Max DD | Calmar | Worst 10y CAGR | 10y windows ahead of SPY | End × start |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ZMIX | RSST 40 / GDE 35 / ZROZ 25 | 12.12% | 16.2% | 0.67 | 0.73 | -31.52% | 0.384 | 8.8% | 73.5% | 21.7 |
| ZAV | RSST 40 / GDE 30 / ZROZ 20 / AVUV 10 | 12.25% | 16.6% | 0.66 | 0.74 | -34.91% | 0.351 | 8.6% | 80.4% | 22.4 |
| NOB | RSST 50 / GDE 30 / AVUV 20 | 13.00% | 21.0% | 0.60 | 0.69 | -47.14% | 0.276 | 7.2% | 98.5% | 26.8 |
| EVEN | RSST 40 / GDE 40 / AVUV 10 / SPMO 10 | 13.38% | 20.7% | 0.62 | 0.72 | -46.27% | 0.289 | 7.2% | 100.0% | 29.3 |
| HALF | RSST 50 / GDE 50 | 13.58% | 21.7% | 0.61 | 0.70 | -46.43% | 0.292 | 7.3% | 99.5% | 30.8 |
| REL | RSST 40 / GDE 40 / AVUV 10 / UPRO 10 | 13.25% | 24.0% | 0.56 | 0.63 | -55.93% | 0.237 | 4.8% | 100.0% | 28.4 |
| SPY | SPY 100 | 8.11% | 19.3% | 0.40 | 0.46 | -55.14% | 0.147 | -1.8% | — | 8.1 |

Seven more portfolios of the post, the single funds and the variants:

| Portfolio | Weights | CAGR | Sharpe (excess of CASHX) | Max DD | Worst 10y CAGR | CAGR gap vs SPY (pp) | Max DD gap vs SPY (pp) |
|---|---|---:|---:|---:|---:|---:|---:|
| R40G60 | RSST 40 / GDE 60 | 13.87% | 0.62 | -47.59% | 7.9% | +5.77 | +7.55 |
| NOB_SSO | RSST 40 / GDE 30 / AVUV 20 / SSO 10 | 12.82% | 0.57 | -52.78% | 5.8% | +4.72 | +2.37 |
| R30G60S10 | RSST 30 / GDE 60 / SSO 10 | 13.70% | 0.59 | -51.56% | 6.4% | +5.59 | +3.59 |
| R10G90 | RSST 10 / GDE 90 | 14.54% | 0.61 | -51.32% | 9.1% | +6.44 | +3.82 |
| ZMIX_2XZROZ | RSST 40 / GDE 35 / ZROZ2X 25 | 12.57% | 0.63 | -33.61% | 9.2% | +4.46 | +21.53 |
| ZMIX_TMF | RSST 40 / GDE 35 / TMF 25 | 11.83% | 0.61 | -35.02% | 9.0% | +3.73 | +20.12 |
| TMF13 | RSST 47 / GDE 40 / TMF 13 | 12.76% | 0.64 | -37.20% | 8.3% | +4.65 | +17.94 |
| ZUPRO | RSST 40 / GDE 30 / ZROZ 20 / UPRO 10 | 12.28% | 0.59 | -44.52% | 5.7% | +4.17 | +10.62 |
| R40G50U10 | RSST 40 / GDE 50 / UPRO 10 | 13.53% | 0.56 | -54.61% | 4.8% | +5.43 | +0.53 |
| C32 | RSST 50 / UPRO 25 / ZROZ 25 | 10.94% | 0.48 | -58.22% | 0.7% | +2.83 | -3.08 |
| RSST100 | RSST 100 | 11.60% | 0.51 | -47.03% | 4.1% | +3.49 | +8.11 |
| GDE100 | GDE 100 | 14.69% | 0.61 | -52.71% | 9.2% | +6.59 | +2.44 |
| AVUV100 | AVUV 100 | 11.25% | 0.49 | -61.94% | 5.1% | +3.15 | -6.80 |
| SPMO100 | SPMO 100 | 12.01% | 0.58 | -45.80% | 2.1% | +3.90 | +9.35 |
| ZROZ100 | ZROZ 100 | 5.05% | 0.24 | -65.52% | -6.0% | -3.06 | -10.38 |

ZMIX has the shallowest drawdown among the named mixes (-31.5%) and the highest Sharpe of the five (0.668, ZAV 0.664); the no-bond mixes buy 0.9 to 1.5 points of CAGR with 15 points of drawdown. REL, the post's best mix for the relative lens, does not beat SPY on drawdown from a peak (-55.9% against -55.1%).

| Portfolio | CAGR gap vs SPY (pp) | Max DD gap vs SPY (pp) | Better CAGR | Shallower DD | Both |
|---|---:|---:|---|---|---|
| ZMIX | +4.01 | +23.62 | yes | yes | yes |
| ZAV | +4.14 | +20.23 | yes | yes | yes |
| NOB | +4.89 | +8.00 | yes | yes | yes |
| EVEN | +5.27 | +8.88 | yes | yes | yes |
| HALF | +5.47 | +8.72 | yes | yes | yes |
| R40G60 | +5.77 | +7.55 | yes | yes | yes |
| NOB_SSO | +4.72 | +2.37 | yes | yes | yes |
| R30G60S10 | +5.59 | +3.59 | yes | yes | yes |
| R10G90 | +6.44 | +3.82 | yes | yes | yes |
| ZMIX_2XZROZ | +4.46 | +21.53 | yes | yes | yes |
| ZMIX_TMF | +3.73 | +20.12 | yes | yes | yes |
| TMF13 | +4.65 | +17.94 | yes | yes | yes |
| ZUPRO | +4.17 | +10.62 | yes | yes | yes |
| REL | +5.14 | -0.79 | yes | no | no |
| R40G50U10 | +5.43 | +0.53 | yes | yes | yes |
| C32 | +2.83 | -3.08 | yes | no | no |
| RSST100 | +3.49 | +8.11 | yes | yes | yes |
| GDE100 | +6.59 | +2.44 | yes | yes | yes |
| AVUV100 | +3.15 | -6.80 | yes | no | no |
| SPMO100 | +3.90 | +9.35 | yes | yes | yes |
| ZROZ100 | -3.06 | -10.38 | no | no | no |

The edge is not uniform over time. Over every month-end entry with 10 years ahead (4,248 of them), ZMIX beats SPY on both criteria in 69.7% and ZAV in 75.3%; the no-bond mixes win on CAGR in 98% to 100% of the windows but on drawdown in only 53%, and REL on drawdown in 0.4%.

| Portfolio | Entry dates | Both criteria | CAGR alone | Drawdown alone | Neither | Better CAGR | Shallower DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| ZMIX | 4248 | 69.7% | 4.8% | 23.9% | 1.6% | 74.5% | 93.6% |
| ZAV | 4248 | 75.3% | 5.0% | 18.4% | 1.3% | 80.3% | 93.6% |
| NOB | 4248 | 53.4% | 44.9% | 0.0% | 1.8% | 98.2% | 53.4% |
| EVEN | 4248 | 53.4% | 46.4% | 0.0% | 0.2% | 99.8% | 53.4% |
| HALF | 4248 | 53.4% | 45.9% | 0.0% | 0.7% | 99.3% | 53.4% |
| REL | 4248 | 0.4% | 99.6% | 0.0% | 0.0% | 100.0% | 0.4% |

The windows overlap, so the share of wins is not a probability: the ratio of ending wealth over 10 years (the telltale) has about 2.6 independent windows in 26.9 years.

| Portfolio | Windows | Independent | P(ratio > 1) | Median ratio | p10 ratio | Excess / yr (median) |
|---|---:|---:|---:|---:|---:|---:|
| ZMIX | 3996 | 2.6 | 72.9% | 1.17 | 0.91 | 1.6% |
| ZAV | 3996 | 2.6 | 79.0% | 1.15 | 0.95 | 1.4% |
| NOB | 3996 | 2.6 | 98.1% | 1.33 | 1.06 | 2.9% |
| EVEN | 3996 | 2.6 | 99.8% | 1.40 | 1.10 | 3.4% |
| HALF | 3996 | 2.6 | 99.2% | 1.46 | 1.10 | 3.8% |
| REL | 3996 | 2.6 | 100.0% | 1.48 | 1.28 | 4.0% |

The stress periods are where ZMIX and ZAV earn their place: -15% in the dot-com bust against SPY's -47%, -24% in the financial crisis against -55%. 2022 is the exception, with ZMIX (-17%) level with SPY (-18%) and the no-bond mixes far ahead (NOB -5%), since both stocks and long bonds fell:

| Period | ZMIX | ZAV | NOB | EVEN | HALF | REL | SPY |
|---|---:|---:|---:|---:|---:|---:|---:|
| dot-com | -15% | -15% | -26% | -30% | -32% | -43% | -47% |
| GFC | -24% | -30% | -45% | -43% | -40% | -54% | -55% |
| COVID | -23% | -27% | -37% | -35% | -34% | -40% | -34% |
| calendar 2008 | -8% | -12% | -27% | -27% | -26% | -37% | -37% |
| calendar 2022 | -17% | -14% | -5% | -8% | -9% | -14% | -18% |

By decade, ZMIX beats SPY on both criteria in the 2000s and to 2019, and not in the 2010s (CAGR 14.5% against 13.5%, but a drawdown of -19.9% against -19.3%), the 2020s (13.6% against 14.2%) or since 2022 (8.7% against 10.6%). The 2000s carry the full-window result: SPY made -0.9% a year there.

| Portfolio | Window | CAGR | Sharpe (excess) | Max DD | Both vs SPY |
|---|---|---:|---:|---:|---|
| ZMIX | Full window | 12.1% | 0.67 | -31.5% | yes |
| ZMIX | 2000s | 8.8% | 0.42 | -31.5% | yes |
| ZMIX | 2010s | 14.5% | 1.09 | -19.9% | no |
| ZMIX | 2020s | 13.6% | 0.63 | -25.0% | no |
| ZMIX | to 2019 | 11.6% | 0.69 | -31.5% | yes |
| ZMIX | since 2022 | 8.7% | 0.33 | -23.7% | no |
| ZAV | Full window | 12.2% | 0.66 | -34.9% | yes |
| ZAV | 2000s | 8.6% | 0.40 | -34.9% | yes |
| ZAV | 2010s | 14.4% | 1.06 | -20.8% | no |
| ZAV | 2020s | 14.5% | 0.66 | -28.0% | yes |
| ZAV | to 2019 | 11.5% | 0.67 | -34.9% | yes |
| ZAV | since 2022 | 9.7% | 0.38 | -21.8% | no |
| NOB | Full window | 13.0% | 0.60 | -47.1% | yes |
| NOB | 2000s | 7.3% | 0.31 | -47.1% | yes |
| NOB | 2010s | 14.4% | 0.84 | -25.7% | no |
| NOB | 2020s | 19.6% | 0.76 | -37.0% | no |
| NOB | to 2019 | 10.8% | 0.53 | -47.1% | yes |
| NOB | since 2022 | 15.5% | 0.61 | -24.1% | yes |
| EVEN | Full window | 13.4% | 0.62 | -46.3% | yes |
| EVEN | 2000s | 7.3% | 0.30 | -46.3% | yes |
| EVEN | 2010s | 14.9% | 0.89 | -24.2% | no |
| EVEN | 2020s | 20.4% | 0.80 | -35.2% | no |
| EVEN | to 2019 | 11.0% | 0.55 | -46.3% | yes |
| EVEN | since 2022 | 16.6% | 0.65 | -22.5% | yes |
| HALF | Full window | 13.6% | 0.61 | -46.4% | yes |
| HALF | 2000s | 7.4% | 0.31 | -46.4% | yes |
| HALF | 2010s | 14.9% | 0.86 | -25.8% | no |
| HALF | 2020s | 21.1% | 0.80 | -34.3% | no |
| HALF | to 2019 | 11.1% | 0.53 | -46.4% | yes |
| HALF | since 2022 | 17.1% | 0.64 | -22.8% | yes |
| REL | Full window | 13.2% | 0.56 | -55.9% | no |
| REL | 2000s | 4.8% | 0.21 | -55.9% | no |
| REL | 2010s | 16.8% | 0.88 | -27.5% | no |
| REL | 2020s | 21.3% | 0.76 | -40.5% | no |
| REL | to 2019 | 10.6% | 0.48 | -55.9% | no |
| REL | since 2022 | 16.6% | 0.60 | -25.7% | no |
| SPY | Full window | 8.1% | 0.40 | -55.1% | — |
| SPY | 2000s | -0.9% | -0.05 | -55.1% | — |
| SPY | 2010s | 13.5% | 0.90 | -19.3% | — |
| SPY | 2020s | 14.2% | 0.62 | -33.7% | — |
| SPY | to 2019 | 6.1% | 0.32 | -55.1% | — |
| SPY | since 2022 | 10.6% | 0.44 | -24.4% | — |

## Results: the 10,626 mixes (steps 1 and 5)

![CAGR against maximum drawdown for the 10,626 mixes, by ZROZ weight](assets/fig03-10626-cagr-vs-drawdown.png)

97.3% of the 10,626 mixes beat SPY on both criteria (H2 passes against a bar of 90%), 98.6% on CAGR and 98.6% on drawdown. The median mix makes 11.9% with a maximum drawdown of -40.1%:

| Premium | Mixes | CAGR and drawdown beat SPY | CAGR beats SPY | Drawdown shallower |
|---|---:|---:|---:|---:|
| full (base) | 10626 | 97.3% | 98.6% | 98.6% |
| half | 10626 | 89.5% | 91.5% | 97.7% |
| none | 10626 | 40.3% | 43.3% | 96.4% |
| full, SPMO proxy with no intercept | 10626 | 96.8% | 98.2% | 98.5% |

| Statistic | 5th percentile | Median | 95th percentile |
|---|---:|---:|---:|
| CAGR | 0.093 | 0.119 | 0.136 |
| Max DD | -0.514 | -0.401 | -0.279 |
| Sharpe (excess) | 0.540 | 0.638 | 0.704 |

By the weight of ZROZ the picture is the one of the figure: without bonds a mix is deeper (median -48.4%) and 93.8% still win; 20% to 50% of ZROZ gives shallower drawdowns (-33.6% and -30.1%) and every mix wins; from 55% the bonds take over and the CAGR median falls to 8.9%:

| ZROZ weight | Mixes | Beat SPY on both | Median CAGR | Median max DD |
|---|---:|---:|---:|---:|
| 0% | 1771 | 93.8% | 12.7% | -48.4% |
| 5-15% | 4010 | 99.5% | 12.3% | -43.0% |
| 20-30% | 2465 | 100.0% | 11.6% | -33.6% |
| 35-50% | 1665 | 100.0% | 10.5% | -30.1% |
| 55-100% | 715 | 78.7% | 8.9% | -39.8% |

The top mixes by CAGR are corners of gold (GDE 100%: 14.69%, -52.7%); by Sharpe they hold 30% of ZROZ, 40% to 50% of small-cap value and momentum and no RSST, with a CAGR near 11.6%:

| Ranked by | Rank | Weights | CAGR | Max DD | Sharpe (excess) |
|---|---:|---|---:|---:|---:|
| CAGR | 1 | GDE 100 | 14.69% | -52.71% | 0.607 |
| CAGR | 2 | GDE 95 / SPMO 5 | 14.63% | -51.83% | 0.613 |
| CAGR | 3 | RSST 5 / GDE 95 | 14.62% | -52.01% | 0.611 |
| CAGR | 4 | GDE 95 / AVUV 5 | 14.61% | -52.33% | 0.612 |
| CAGR | 5 | GDE 90 / SPMO 10 | 14.56% | -50.95% | 0.619 |
| Sharpe | 1 | GDE 25 / ZROZ 30 / AVUV 15 / SPMO 30 | 11.65% | -29.61% | 0.726 |
| Sharpe | 2 | GDE 25 / ZROZ 30 / AVUV 10 / SPMO 35 | 11.65% | -29.20% | 0.725 |
| Sharpe | 3 | GDE 30 / ZROZ 30 / AVUV 10 / SPMO 30 | 11.79% | -29.47% | 0.725 |
| Sharpe | 4 | GDE 30 / ZROZ 30 / AVUV 15 / SPMO 25 | 11.80% | -29.78% | 0.724 |
| Sharpe | 5 | GDE 20 / ZROZ 30 / AVUV 15 / SPMO 35 | 11.49% | -29.46% | 0.724 |

The gap between ranking by CAGR and by Sharpe is what the PBO below measures. The post's own ranking (Sharpe of monthly returns) puts RSST 5 / GDE 25 / ZROZ 20 / AVUV 5 / SPMO 45 first (Sharpe 0.706).

## Results: half the premium, or none (step 3)

![CAGR of the five main mixes and SPY at the full, half and no premium](assets/fig04-premium-cagr.png)

The haircut leaves SPY alone and charges each diversifier. At half the premium the five mixes make 9.8% to 11.0% (SPY 8.1%) and keep a drawdown 7 to 23 points shallower than SPY's; with none they make 7.6% to 8.6% and still hold a shallower drawdown (-32.9% to -49.9%). Part of the drawdown protection survives, and a part of the return does not: this is the history of gold (9.85% a year over the window against inflation's 2.62%), of trend and of long bonds that did not repeat.

| Portfolio | CAGR full | CAGR half | CAGR none | Max DD full | Max DD half | Max DD none |
|---|---:|---:|---:|---:|---:|---:|
| ZMIX | 12.1% | 9.8% | 7.6% | -31.5% | -32.2% | -32.9% |
| ZAV | 12.2% | 10.0% | 7.9% | -34.9% | -35.9% | -36.9% |
| NOB | 13.0% | 10.8% | 8.6% | -47.1% | -48.2% | -49.9% |
| EVEN | 13.4% | 10.9% | 8.6% | -46.3% | -47.2% | -48.4% |
| HALF | 13.6% | 11.0% | 8.4% | -46.4% | -47.1% | -47.7% |
| SPY | 8.1% | 8.1% | 8.1% | -55.1% | -55.1% | -55.1% |

## Results: 2x ZROZ and TMF (step 4)

![Growth of 1 for ZMIX, ZMIX_2XZROZ, ZMIX_TMF and SPY](assets/fig05-bond-sleeves.png)

| Portfolio | Weights | CAGR | CAGR, half premium | Sharpe (excess) | Max DD | Calendar 2022 | CAGR since 2022 |
|---|---|---:|---:|---:|---:|---:|---:|
| ZMIX | RSST 40 / GDE 35 / ZROZ 25 | 12.1% | 9.8% | 0.67 | -31.5% | -17.1% | 8.7% |
| ZMIX_2XZROZ | RSST 40 / GDE 35 / ZROZ2X 25 | 12.6% | 9.9% | 0.63 | -33.6% | -28.3% | 2.9% |
| ZMIX_TMF | RSST 40 / GDE 35 / TMF 25 | 11.8% | 9.1% | 0.61 | -35.0% | -30.0% | 2.8% |
| TMF13 | RSST 47 / GDE 40 / TMF 13 | 12.8% | 10.1% | 0.64 | -37.2% | -19.8% | 9.5% |

A sleeve of 2x ZROZ buys 0.45 points of CAGR at full premium (12.57%) and 0.04 at half (9.86% against 9.82%), the Sharpe falls from 0.668 to 0.634, the drawdown deepens (-33.6%) and 2022 costs 28.3% instead of 17.1%. TMF (the 3x ten-year fund) lowers the CAGR as well. TMF13 (RSST 47 / GDE 40 / TMF 13) is the least bad (Sharpe 0.64, 2022 at -19.8%) but still below ZMIX. The 2x ZROZ sleeve is built here (two times the ZROZ return less a financing cost at CASHX, with no real fund), so it is an upper bound for what a fund of that kind delivers. Alone over the post's window, ZROZ makes 4.72%, 2x ZROZ 0.68% and TMF -0.42%:

| Sleeve alone | CAGR (post's window) | CAGR (rebuilt) |
|---|---:|---:|
| ZROZ | 4.72% | 5.05% |
| 2x ZROZ | 0.68% | — |
| TMF | -0.42% | — |

## Results: a drawdown worse than SPY's (step 5)

![Chance that the maximum drawdown is worse than SPY's, by portfolio](assets/fig06-bootstrap-drawdown.png)

| Portfolio | P(max DD worse than SPY), half premium | Median max DD, half | P(worse), full premium | Median max DD, full |
|---|---:|---:|---:|---:|
| ZMIX | 2.4% | -32.2% | 0.9% | -31.5% |
| ZAV | 1.4% | -35.9% | 0.5% | -34.7% |
| NOB | 18.2% | -48.0% | 14.4% | -46.6% |
| EVEN | 17.8% | -47.2% | 13.0% | -46.2% |
| HALF | 24.8% | -47.1% | 17.1% | -46.4% |
| R40G60 | 31.4% | -48.3% | 20.5% | -47.6% |
| NOB_SSO | 45.2% | -52.9% | 34.8% | -51.6% |
| R30G60S10 | 54.6% | -52.1% | 44.0% | -51.6% |
| R10G90 | 57.2% | -52.5% | 45.7% | -51.3% |
| ZMIX_2XZROZ | 13.1% | -36.7% | 7.7% | -33.6% |
| ZMIX_TMF | 16.6% | -38.1% | 10.8% | -35.0% |
| TMF13 | 8.1% | -38.4% | 4.6% | -37.2% |
| ZUPRO | 10.4% | -45.5% | 5.9% | -44.5% |
| REL | 82.1% | -56.1% | 71.0% | -55.4% |
| R40G50U10 | 81.7% | -55.9% | 62.2% | -54.6% |
| C32 | 87.4% | -56.6% | 81.0% | -55.6% |
| RSST100 | 27.3% | -47.0% | 21.9% | -45.2% |
| GDE100 | 66.2% | -54.9% | 53.8% | -52.7% |
| AVUV100 | 81.3% | -57.8% | 78.5% | -56.8% |
| SPMO100 | 14.6% | -46.9% | 9.1% | -44.8% |
| ZROZ100 | 71.0% | -60.5% | 66.0% | -57.9% |

H5 passes: at half the premium ZMIX (2.4%) and ZAV (1.4%) are under 5%, and NOB_SSO (45.1%), R30G60S10 (54.6%) and R10G90 (57.2%) are over 40%. Gold-heavy mixes and an SSO slice put the portfolio on SPY's side of the drawdown; the bonds are what keep ZMIX away. The bootstrap breaks the order of returns inside a block of a year but keeps the correlation between funds, and cannot create a regime the history does not hold.

## Results: overfitting (step 6)

![Probability of backtest overfitting for each search space](assets/fig07-pbo.png)

| Space | Configurations | PBO, 10 blocks | Combinations | PBO, 16 blocks |
|---|---:|---:|---:|---:|
| 10,626 mixes | 10626 | 0.877 | 252 | — |
| 1,771 mixes without ZROZ | 1771 | 0.730 | 252 | 0.833 |
| 231 mixes of RSST, GDE and ZROZ | 231 | 0.710 | 252 | 0.687 |
| dynamic rules (938) | 938 | 0.869 | 252 | 0.914 |

H6 passes: the PBO of the 10,626 mixes is 0.877 (median logit -1.45): in 88% of the 252 splits the mix that had the best Sharpe in the first half ranks below the median in the second. The smaller spaces do not escape (0.730 without ZROZ, 0.710 for the 231 mixes of RSST, GDE and ZROZ), and neither do the 938 dynamic rules (0.869). The 16-block run of the 10,626 was not made: 12,870 combinations of 10,626 mixes in float64 need 1.1 GB a matrix with about ten alive at once, over the 10 GB ceiling.

## Results: the dynamic rules (step 7)

![Out-of-sample equity of C1, C2, NOB, ZMIX and SPY](assets/fig08-dynamic-oos.png)

H7 passes on all three clauses. Over 2006-01-03 to 2026-11-27, after 5 bps, a one-session delay and 15% tax on realised gains:

| Track | CAGR | Sharpe (excess) | Sharpe (no risk-free) | Max DD | CAGR after tax | Sharpe after tax |
|---|---:|---:|---:|---:|---:|---:|
| C1 | 12.97% | 0.60 | 0.68 | -37.17% | 10.89% | 0.51 |
| C2 | 9.20% | 0.59 | 0.72 | -26.34% | 7.88% | 0.50 |
| C1_static | 10.09% | 0.51 | 0.60 | -41.24% | 9.49% | 0.48 |
| C2_static | 8.62% | 0.53 | 0.65 | -30.63% | 7.73% | 0.47 |
| NOB | 14.55% | 0.66 | 0.74 | -47.02% | 13.73% | 0.62 |
| ZMIX | 13.29% | 0.74 | 0.84 | -31.52% | 12.24% | 0.68 |
| SPY | 10.82% | 0.54 | 0.63 | -55.14% | 10.82% | 0.54 |

C1 makes 12.97% before tax and 10.89% after (SPY: 10.82%, no tax paid on buy-and-hold), against 14.55% and 13.73% for the fixed no-bond mix NOB. C2 has a Sharpe of 0.498 after tax against 0.681 for ZMIX. Costs matter more to C1 than to the fixed mixes (C1 after tax: 10.37% at 2x costs, 9.85% at 3x; NOB: 13.71% and 13.70%). The static controls, which choose among the 10,626 fixed mixes the same way, do worse still.

| Track | Cost | CAGR | CAGR after tax | Sharpe after tax |
|---|---|---:|---:|---:|
| C1 | cost_2x | 12.39% | 10.37% | 0.49 |
| C1 | cost_3x | 11.81% | 9.85% | 0.47 |
| C2 | cost_2x | 9.00% | 7.69% | 0.49 |
| C2 | cost_3x | 8.79% | 7.51% | 0.47 |
| C1_static | cost_2x | 10.05% | 9.45% | 0.48 |
| C1_static | cost_3x | 10.01% | 9.42% | 0.48 |
| C2_static | cost_2x | 8.59% | 7.70% | 0.47 |
| C2_static | cost_3x | 8.56% | 7.67% | 0.47 |
| NOB | cost_2x | 14.53% | 13.71% | 0.62 |
| NOB | cost_3x | 14.52% | 13.70% | 0.62 |
| ZMIX | cost_2x | 13.27% | 12.22% | 0.68 |
| ZMIX | cost_3x | 13.24% | 12.20% | 0.68 |

Eight sub-blocks of the out-of-sample window say the same: C1 beats NOB in 3 of 8, C2 beats ZMIX in 2 of 8.

| Track | Metric | Reference | Wins of 8 (after tax) | Wins of 8 (before tax) |
|---|---|---|---:|---:|
| C1 | CAGR | NOB | 3 | 3 |
| C2 | Sharpe | ZMIX | 2 | 2 |
| C1_static | CAGR | NOB | 2 | 2 |
| C2_static | Sharpe | ZMIX | 3 | 3 |

The tracks pick the same few families over and over (December by December):

| December | C1 chooses | C2 chooses |
|---|---|---|
| 2005 | mom_rel\|score=retvol\|L=1\|k=3\|weight=iv | risk\|method=hrp\|window=3\|est=sample\|cap=1.0 |
| 2006 | mom_abs\|signal=excess\|L=3\|cut=prorata\|base=ZMIX | risk\|method=hrp\|window=3\|est=sample\|cap=1.0 |
| 2007 | mom_rel\|score=retvol\|L=1\|k=3\|weight=iv | risk\|method=hrp\|window=3\|est=sample\|cap=1.0 |
| 2008 | mom_abs\|signal=excess\|L=3\|cut=prorata\|base=ZMIX | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2009 | mom_abs\|signal=excess\|L=3\|cut=prorata\|base=ZMIX | regime\|signal=sma12\|on=R40G60\|off=CASH |
| 2010 | mom_rel\|score=ret\|L=3\|k=1\|weight=ew | risk\|method=hrp\|window=3\|est=sample\|cap=1.0 |
| 2011 | mom_rel\|score=ret\|L=3\|k=1\|weight=ew | risk\|method=hrp\|window=3\|est=sample\|cap=1.0 |
| 2012 | mom_rel\|score=ret\|L=3\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2013 | mom_rel\|score=ret\|L=3\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2014 | mom_rel\|score=ret\|L=3\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2015 | mom_rel\|score=ret\|L=3\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2016 | mom_rel\|score=retvol\|L=3\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2017 | mom_rel\|score=retvol\|L=4\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2018 | mom_rel\|score=retvol\|L=4\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2019 | mom_rel\|score=retvol\|L=2\|k=2\|weight=iv | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2020 | mom_rel\|score=retvol\|L=3\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2021 | mom_rel\|score=retvol\|L=4\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2022 | mom_rel\|score=retvol\|L=4\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2023 | mom_rel\|score=retvol\|L=4\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2024 | mom_rel\|score=retvol\|L=4\|k=1\|weight=ew | risk\|method=minvar\|window=3\|est=sample\|cap=1.0 |
| 2025 | mom_rel\|score=retvol\|L=4\|k=1\|weight=ew | risk\|method=hrp\|window=3\|est=sample\|cap=0.4 |

Picked in hindsight over the out-of-sample window, a rule does much better than any walk-forward track (the best of the 938 makes 19.9% with a drawdown 26 points shallower than SPY's); the gap between the dots in the figure is what choosing the rule in advance costs, family by family.

![Sharpe picked in hindsight against walk-forward, by family](assets/fig09-families.png)

| Family | Rules | C1 best in hindsight, CAGR | C1 walk-forward, CAGR | C2 best in hindsight, Sharpe | C2 walk-forward, Sharpe |
|---|---:|---:|---:|---:|---:|
| mom_rel | 120 | 19.9% | 13.0% | 0.84 | 0.63 |
| mom_abs | 160 | 14.4% | 11.6% | 0.73 | 0.29 |
| dual_mom | 30 | 14.3% | 11.6% | 0.77 | 0.67 |
| risk | 100 | 12.9% | 10.7% | 0.78 | 0.68 |
| mv | 192 | 14.0% | 10.3% | 0.81 | 0.53 |
| vol_target | 120 | 13.9% | 11.8% | 0.76 | 0.69 |
| regime | 120 | 16.7% | 15.3% | 0.80 | 0.71 |
| corr_gate | 12 | 15.1% | 14.9% | 0.79 | 0.78 |
| dd_control | 30 | 14.3% | 11.2% | 0.76 | 0.64 |
| regime_vt | 24 | 13.0% | 12.6% | 0.69 | 0.57 |
| mom_vt | 12 | 11.8% | 10.5% | 0.67 | 0.55 |
| risk_vt | 12 | 11.5% | 10.9% | 0.74 | 0.71 |
| ml | 6 | 13.6% | 11.6% | 0.68 | 0.54 |
| all | 938 | 19.9% | 13.0% | 0.84 | 0.59 |

The rule the post singles out (a regime switch: R40G60 when SPY is above its 8-month average, ZMIX otherwise) makes 15.16% over the full window with a Sharpe of 0.74 and a drawdown of -31.6%. A block permutation test of the order of its monthly weights (Sharpe with no risk-free deduction: 0.84 against a permuted median of 0.72) gives p = 0.004, where the post reports 0.03; the timing is not nothing, but the test is for one rule singled out after the fact, so its p ignores the search. Counted at the family's n, its deflated-Sharpe p is 0.490 and it passes three of the five required gates (walk-forward, bootstrap, cost stress), failing the deflated Sharpe and the PBO (and, outside the required five, the monitoring gates of the last 12 and 3 months).

| Rule | CAGR | Sharpe (excess) | Max DD | DSR p (family) | Permutation p (Sharpe) | Permutation median Sharpe | Gates passed (required) |
|---|---:|---:|---:|---:|---:|---:|---:|
| regime\|signal=sma8\|on=R40G60\|off=ZMIX | 15.16% | 0.74 | -31.61% | 0.490 | 0.004 | 0.72 | 3 |
| mom_rel\|score=retvol\|L=4\|k=1\|weight=ew (best in hindsight) | 17.12% | 0.74 | -31.48% | — | — | — | — |

## Results: the lens relative to SPY (step 8)

![Wealth relative to SPY for ZAV, NOB, ZUPRO and REL](assets/fig10-relative-to-spy.png)

| Portfolio | Final wealth × SPY | Windows ahead | Worst point (daily) | Worst point (month ends) | Longest stretch behind (months) | Half premium: final wealth | Half premium: worst point |
|---|---:|---:|---:|---:|---:|---:|---:|
| ZAV | 1.60 | 76.8% | -25.7% | -24.5% | 120 | 1.21 | -39.7% |
| NOB | 1.70 | 88.0% | -16.9% | -16.2% | 115 | 1.28 | -28.3% |
| HALF | 1.94 | 90.3% | -23.4% | -22.9% | 116 | 1.39 | -35.2% |
| ZUPRO | 1.77 | 91.2% | -17.7% | -16.8% | 36 | 1.36 | -23.1% |
| REL | 1.92 | 96.5% | -14.9% | -13.0% | 40 | 1.44 | -19.5% |
| R40G50U10 | 2.05 | 95.5% | -16.9% | -15.9% | 58 | 1.51 | -23.4% |

ZUPRO swaps 10% of ZAV's gold-and-trend into UPRO and cuts the longest stretch behind SPY from 120 months to 36, with a worst point of -17.7%; REL has the shallowest worst point (-14.9%) and 96.5% of windows ahead. At half the premium every row falls (REL: 1.45 times SPY, worst point -19.5%), and ZAV, NOB and HALF are behind SPY for as long as 10 years. The search of 53,130 mixes shows the same trade: without a cap the best final wealth is a gold-and-UPRO mix with a worst point of -29.4%, and caps of -18% and -15% on the worst point bring in 10% of UPRO and 25% to 35% of momentum.

![Final wealth over SPY against the worst point for the 53,130 mixes](assets/fig11-search-53130.png)

| Search | Premium | Cap on the worst point | Best mix | Final wealth × SPY | Worst point | Windows ahead |
|---|---|---|---|---:|---:|---:|
| search_53130 | full | none | GDE 80 / UPRO 20 | 2.35 | -29.4% | 94.2% |
| search_53130 | full | -18% | RSST 5 / GDE 60 / SPMO 25 / UPRO 10 | 2.15 | -16.8% | 95.6% |
| search_53130 | full | -15% | RSST 5 / GDE 50 / SPMO 35 / UPRO 10 | 2.08 | -14.1% | 97.4% |
| search_10626_zroz | full | none | GDE 80 / UPRO 20 | 2.35 | -29.4% | 94.2% |
| search_10626_zroz | full | -18% | RSST 35 / GDE 55 / UPRO 10 | 2.09 | -17.3% | 94.8% |
| search_10626_zroz | full | -15% | RSST 40 / GDE 45 / AVUV 5 / UPRO 10 | 1.99 | -14.2% | 96.2% |
| search_53130 | half | none | GDE 55 / UPRO 45 | 1.76 | -61.7% | 83.7% |
| search_53130 | half | -18% | RSST 25 / GDE 40 / SPMO 20 / UPRO 15 | 1.54 | -17.9% | 94.6% |
| search_53130 | half | -15% | RSST 20 / GDE 45 / SPMO 25 / UPRO 10 | 1.50 | -14.5% | 90.8% |
| search_10626_zroz | half | none | GDE 55 / UPRO 45 | 1.76 | -61.7% | 83.7% |
| search_10626_zroz | half | -18% | RSST 35 / GDE 35 / UPRO 20 / ZROZ 10 | 1.53 | -17.6% | 94.4% |
| search_10626_zroz | half | -15% | RSST 45 / GDE 30 / AVUV 5 / UPRO 15 / ZROZ 5 | 1.47 | -14.3% | 93.0% |

Of the 53,130 mixes, 14.9% keep a worst point of -15% or better, and 24.0% of -18% or better. H8 passes: ZUPRO's stretch is 36 months against ZAV's 120 (at most half), and the best capped mix holds 10% of UPRO. The price of the lens is the drawdown from a peak: REL's bootstrap chance of a worse drawdown than SPY's is 82%, ZUPRO's 10%.

| Portfolio | CAGR | Max DD | P(max DD worse than SPY), half premium |
|---|---:|---:|---:|
| ZUPRO | 12.3% | -44.5% | 10.4% |
| REL | 13.2% | -55.9% | 82.1% |

## Robustness

- **Costs, execution and cadence**: the five main mixes keep the dual-criterion win under no cost, 2x and 3x costs (5, 10, 15 bps a side), a delay of one session and yearly or daily rebalancing; REL's drawdown fails in all but yearly rebalancing. The CAGR moves by under 0.05 points at 3x costs.

| Portfolio | Variant | CAGR | Sharpe (excess) | Max DD | 10y 5th pct | Both vs SPY |
|---|---|---:|---:|---:|---:|---|
| ZMIX | base | 12.1% | 0.67 | -31.5% | 11.0% | yes |
| ZMIX | no_cost | 12.1% | 0.67 | -31.5% | 11.0% | yes |
| ZMIX | cost_2x | 12.1% | 0.67 | -31.5% | 11.0% | yes |
| ZMIX | cost_3x | 12.1% | 0.67 | -31.5% | 11.0% | yes |
| ZMIX | d_plus_1 | 12.3% | 0.68 | -31.5% | 11.2% | yes |
| ZMIX | yearly_rebalance | 12.4% | 0.69 | -28.7% | 11.1% | yes |
| ZMIX | daily_rebalance | 12.5% | 0.68 | -31.7% | 11.4% | yes |
| ZAV | base | 12.2% | 0.66 | -34.9% | 11.0% | yes |
| ZAV | no_cost | 12.3% | 0.66 | -34.9% | 11.1% | yes |
| ZAV | cost_2x | 12.2% | 0.66 | -34.9% | 11.0% | yes |
| ZAV | cost_3x | 12.2% | 0.66 | -34.9% | 11.0% | yes |
| ZAV | d_plus_1 | 12.4% | 0.67 | -34.4% | 11.2% | yes |
| ZAV | yearly_rebalance | 12.4% | 0.68 | -32.3% | 11.3% | yes |
| ZAV | daily_rebalance | 12.6% | 0.68 | -34.6% | 11.4% | yes |
| NOB | base | 13.0% | 0.60 | -47.1% | 10.0% | yes |
| NOB | no_cost | 13.0% | 0.60 | -47.1% | 10.1% | yes |
| NOB | cost_2x | 13.0% | 0.60 | -47.1% | 10.0% | yes |
| NOB | cost_3x | 13.0% | 0.59 | -47.2% | 10.0% | yes |
| NOB | d_plus_1 | 13.1% | 0.60 | -47.0% | 10.1% | yes |
| NOB | yearly_rebalance | 12.9% | 0.59 | -47.4% | 9.9% | yes |
| NOB | daily_rebalance | 13.0% | 0.60 | -47.0% | 10.1% | yes |
| EVEN | base | 13.4% | 0.62 | -46.3% | 10.6% | yes |
| EVEN | no_cost | 13.4% | 0.62 | -46.3% | 10.6% | yes |
| EVEN | cost_2x | 13.4% | 0.62 | -46.3% | 10.6% | yes |
| EVEN | cost_3x | 13.3% | 0.62 | -46.3% | 10.5% | yes |
| EVEN | d_plus_1 | 13.4% | 0.62 | -46.2% | 10.6% | yes |
| EVEN | yearly_rebalance | 13.3% | 0.61 | -46.6% | 10.5% | yes |
| EVEN | daily_rebalance | 13.4% | 0.62 | -46.1% | 10.6% | yes |
| HALF | base | 13.6% | 0.61 | -46.4% | 11.0% | yes |
| HALF | no_cost | 13.6% | 0.61 | -46.4% | 11.0% | yes |
| HALF | cost_2x | 13.6% | 0.61 | -46.4% | 11.0% | yes |
| HALF | cost_3x | 13.6% | 0.61 | -46.4% | 10.9% | yes |
| HALF | d_plus_1 | 13.6% | 0.61 | -46.3% | 11.0% | yes |
| HALF | yearly_rebalance | 13.5% | 0.61 | -46.5% | 10.9% | yes |
| HALF | daily_rebalance | 13.6% | 0.61 | -46.3% | 11.0% | yes |
| REL | base | 13.2% | 0.56 | -55.9% | 8.9% | no |
| REL | no_cost | 13.3% | 0.56 | -55.9% | 8.9% | no |
| REL | cost_2x | 13.2% | 0.56 | -55.9% | 8.9% | no |
| REL | cost_3x | 13.2% | 0.56 | -56.0% | 8.8% | no |
| REL | d_plus_1 | 13.4% | 0.56 | -55.4% | 9.1% | no |
| REL | yearly_rebalance | 13.5% | 0.57 | -53.1% | 9.4% | yes |
| REL | daily_rebalance | 13.5% | 0.56 | -55.3% | 9.2% | no |

- **Gates**: no portfolio, SPY included, passes the five required gates: the deflated Sharpe at n = 70,252 and the PBO fail for every one (and the monitoring gate of the last three months fails as well). The deflated Sharpe is a floor, since the named mixes were chosen by the post after seeing the data and those looks are in no ledger of this program; the power table's nearest cell (20 years, Sharpe 0.5, n of 100,000) passes the required gates in 0 of 1,000 simulations, so the verdict is a property of the n, not only of these mixes.

| Portfolio | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | pbo | Required 5 |
|---|---|---|---|---|---|---|---|---|
| ZMIX | fail | pass | pass | pass | pass | fail | fail | fail |
| ZAV | fail | pass | pass | pass | pass | fail | fail | fail |
| NOB | fail | pass | pass | pass | pass | fail | fail | fail |
| EVEN | fail | pass | pass | pass | pass | fail | fail | fail |
| HALF | fail | pass | pass | pass | pass | fail | fail | fail |
| REL | fail | pass | pass | pass | pass | fail | fail | fail |
| SPY | fail | pass | fail | pass | pass | fail | fail | fail |
| C1 (track) | fail | pass | pass | pass | pass | fail | fail | fail |
| C2 (track) | fail | pass | pass | pass | pass | fail | fail | fail |

| Portfolio | n (family) | DSR p (family) | DSR p (program) | PBO, 10,626 mixes | PBO, 938 rules |
|---|---:|---:|---:|---:|---:|
| ZMIX | 70252 | 0.592 | 0.592 | 0.877 | — |
| ZAV | 70252 | 0.605 | 0.605 | 0.877 | — |
| NOB | 70252 | 0.771 | 0.771 | 0.877 | — |
| EVEN | 70252 | 0.736 | 0.736 | 0.877 | — |
| HALF | 70252 | 0.757 | 0.758 | 0.877 | — |
| REL | 70252 | 0.840 | 0.841 | 0.877 | — |
| SPY | 70252 | 0.957 | 0.957 | 0.877 | — |
| C1 (track) | 70252 | 0.882 | 0.882 | — | 0.869 |
| C2 (track) | 70252 | 0.849 | 0.849 | — | 0.869 |

- **SPMO proxy without its intercept**: with alpha set to zero the share of the 10,626 that beat SPY on both is 96.8% (97.3% with the intercept); the bar holds.
- **16-block PBO**: 0.833 for the 1,771 mixes without ZROZ, 0.687 for the 231 and 0.914 for the 938 rules, all above 0.5.

## What changed vs the original post

"Parity" is the same pipeline over the post's window (to 2026-09-30) and weights, with this study's fund series; it separates the effect of the window from the effect of the data. Where the post and the parity run differ the cause is the series (mainly the SPMO proxy); where parity and the rebuilt run differ the cause is the two months from 2026-10-01 to 2026-11-27 (ZMIX's end multiple falls from 23.4 to 21.7, about -7%, of which 0.5% is the 5 bps a side that the parity run, like the post's steps 1 to 6, does not charge).

Steps 1 and 2: the mixes that do not hold SPMO match the post within the registered tolerances (CAGR 0.3 points, Sharpe 0.03, drawdown 2 points) on the post's window. EVEN does not (CAGR 14.0% against 13.6%) and SPMO alone does not (CAGR 12.9% against 9.0%, drawdown -45.8% against -61.9%): the post's SPMOSIM is not in the store, and the proxy is a regression on the real fund that ran 19.2% a year since 2015, with an intercept of 3.1% a year.

| Portfolio | Metric | Post's number | Parity | Within | Rebuilt |
|---|---|---|---|---|---|
| SPY | CAGR | 8.3% | 8.3% | yes | 8.1% |
| SPY | Sharpe | 0.48 | 0.48 | yes | 0.46 |
| SPY | Max DD | -55.1% | -55.1% | yes | -55.1% |
| SPY | Worst 10y CAGR | -1.8% | -1.8% | yes | -1.8% |
| ZMIX | CAGR | 12.5% | 12.5% | yes | 12.1% |
| ZMIX | Sharpe | 0.75 | 0.75 | yes | 0.73 |
| ZMIX | Max DD | -31.5% | -31.5% | yes | -31.5% |
| ZMIX | Worst 10y CAGR | 8.8% | 8.8% | yes | 8.8% |
| ZAV | CAGR | 12.6% | 12.6% | yes | 12.2% |
| ZAV | Sharpe | 0.76 | 0.76 | yes | 0.74 |
| ZAV | Max DD | -34.9% | -34.9% | yes | -34.9% |
| ZAV | Worst 10y CAGR | 8.6% | 8.6% | yes | 8.6% |
| NOB | CAGR | 13.5% | 13.5% | yes | 13.0% |
| NOB | Sharpe | 0.71 | 0.71 | yes | 0.69 |
| NOB | Max DD | -47.1% | -47.1% | yes | -47.1% |
| NOB | Worst 10y CAGR | 7.2% | 7.2% | yes | 7.2% |
| EVEN | CAGR | 13.6% | 14.0% | no | 13.4% |
| EVEN | Sharpe | 0.73 | 0.75 | yes | 0.72 |
| EVEN | Max DD | -46.5% | -46.3% | yes | -46.3% |
| EVEN | Worst 10y CAGR | 6.6% | 7.2% | no | 7.2% |
| HALF | CAGR | 14.2% | 14.2% | yes | 13.6% |
| HALF | Sharpe | 0.73 | 0.73 | yes | 0.70 |
| HALF | Max DD | -46.4% | -46.4% | yes | -46.4% |
| HALF | Worst 10y CAGR | 7.3% | 7.3% | yes | 7.3% |
| RSST100 | CAGR | 12.1% | 12.1% | yes | 11.6% |
| RSST100 | Sharpe | 0.59 | 0.59 | yes | 0.57 |
| RSST100 | Max DD | -47.0% | -47.0% | yes | -47.0% |
| RSST100 | Worst 10y CAGR | 4.1% | 4.1% | yes | 4.1% |
| GDE100 | CAGR | 15.5% | 15.5% | yes | 14.7% |
| GDE100 | Sharpe | 0.71 | 0.71 | yes | 0.67 |
| GDE100 | Max DD | -52.7% | -52.7% | yes | -52.7% |
| GDE100 | Worst 10y CAGR | 9.2% | 9.2% | yes | 9.2% |
| AVUV100 | CAGR | 11.3% | 11.3% | yes | 11.3% |
| AVUV100 | Sharpe | 0.54 | 0.54 | yes | 0.54 |
| AVUV100 | Max DD | -61.9% | -61.9% | yes | -61.9% |
| AVUV100 | Worst 10y CAGR | 5.1% | 5.1% | yes | 5.1% |
| SPMO100 | CAGR | 9.0% | 12.9% | no | 12.0% |
| SPMO100 | Sharpe | 0.48 | 0.75 | no | 0.69 |
| SPMO100 | Max DD | -61.9% | -45.8% | no | -45.8% |
| SPMO100 | Worst 10y CAGR | -5.3% | 2.1% | no | 2.1% |
| ZROZ100 | CAGR | 4.7% | 4.7% | yes | 5.0% |
| ZROZ100 | Sharpe | 0.23 | 0.23 | yes | 0.24 |
| ZROZ100 | Max DD | -65.1% | -65.1% | yes | -65.5% |
| ZROZ100 | Worst 10y CAGR | -6.1% | -6.0% | yes | -6.0% |

The share of the 10,626 that win and the top mix:

| Measure | Post | Parity | Rebuilt |
|---|---|---|---|
| Mixes that beat SPY on CAGR and max drawdown | 95.5% | 96.8% | 97.3% |
| Top mix by CAGR | 100% GDE, 15.5% | GDE 100, 15.5% | GDE 100, 14.7% |
| Gold CAGR over the window | 10.4% | 10.4% | 9.9% |

Step 3, the premium haircuts (the parity run reproduces the post's CAGR at half within 0.1 points for the four mixes without SPMO, and the maximum drawdown to 0.1 points):

| Portfolio | Post CAGR full / half | Parity CAGR full / half / none | Post max DD half | Parity max DD half | Rebuilt CAGR full / half / none |
|---|---|---|---|---|---|
| ZMIX | 12.5% / 10.1% | 12.5% / 10.1% / 7.8% | -32.3% | -32.3% | 12.1% / 9.8% / 7.6% |
| ZAV | 12.6% / 10.3% | 12.6% / 10.3% / 8.1% | -35.9% | -36.0% | 12.2% / 10.0% / 7.9% |
| NOB | 13.5% / 11.2% | 13.5% / 11.1% / 8.8% | -48.3% | -48.3% | 13.0% / 10.8% / 8.6% |
| EVEN | 13.6% / 11.3% | 14.0% / 11.4% / 8.8% | -47.4% | -47.3% | 13.4% / 10.9% / 8.6% |
| HALF | 14.2% / 11.5% | 14.2% / 11.4% / 8.7% | -47.1% | -47.1% | 13.6% / 11.0% / 8.4% |
| range with no premium | 7.8% to 9.0% | 7.8% to 8.8% | — | — | — |

Step 4, the bond sleeves. Calendar 2022 is the one number that does not reproduce, for any of the four (the post's is 1.2 to 3.0 points deeper: ZMIX -19.7%, here -17.1%): the cause is not isolated. The other columns match the parity run within 0.2 points; the since-2022 CAGR in the rebuilt run is the window effect above.

| Portfolio | Metric | Post's number | Parity | Rebuilt |
|---|---|---|---|---|
| ZMIX | CAGR | 12.5% | 12.5% | 12.1% |
| ZMIX | CAGR, half premium | 10.1% | 10.1% | 9.8% |
| ZMIX | Sharpe | 0.75 | 0.75 | 0.73 |
| ZMIX | Max DD | -31.5% | -31.5% | -31.5% |
| ZMIX | Calendar 2022 | -19.7% | -17.1% | -17.1% |
| ZMIX | CAGR since 2022 | 10.7% | 10.7% | 8.7% |
| ZMIX_2XZROZ | CAGR | 12.9% | 12.9% | 12.6% |
| ZMIX_2XZROZ | CAGR, half premium | 10.1% | 10.1% | 9.9% |
| ZMIX_2XZROZ | Sharpe | 0.67 | 0.67 | 0.65 |
| ZMIX_2XZROZ | Max DD | -33.6% | -33.6% | -33.6% |
| ZMIX_2XZROZ | Calendar 2022 | -29.4% | -28.2% | -28.3% |
| ZMIX_2XZROZ | CAGR since 2022 | 4.2% | 4.2% | 2.9% |
| ZMIX_TMF | CAGR | 12.2% | 12.2% | 11.8% |
| ZMIX_TMF | CAGR, half premium | 9.4% | 9.3% | 9.1% |
| ZMIX_TMF | Sharpe | 0.66 | 0.65 | 0.63 |
| ZMIX_TMF | Max DD | -35.2% | -35.0% | -35.0% |
| ZMIX_TMF | Calendar 2022 | -31.3% | -30.0% | -30.0% |
| ZMIX_TMF | CAGR since 2022 | 4.1% | 4.2% | 2.8% |
| TMF13 | CAGR | 13.3% | 13.3% | 12.8% |
| TMF13 | CAGR, half premium | 10.5% | 10.5% | 10.1% |
| TMF13 | Sharpe | 0.73 | 0.72 | 0.70 |
| TMF13 | Max DD | -37.2% | -37.2% | -37.2% |
| TMF13 | Calendar 2022 | -22.8% | -19.8% | -19.8% |
| TMF13 | CAGR since 2022 | 12.0% | 12.0% | 9.5% |

Step 5, the bootstrap (the post's "at most 5% / at least 40%" reading holds in all three):

| Portfolio | Post CAGR / half / max DD | Parity CAGR / half / max DD | Post P(worse) | Parity P(worse) | Rebuilt P(worse) |
|---|---|---|---|---|---|
| ZAV | 12.6% / 10.3% / -34.9% | 12.6% / 10.3% / -34.9% | 1% | 1.1% | 1.4% |
| ZMIX | 12.5% / 10.1% / -31.5% | 12.5% / 10.1% / -31.5% | 2% | 1.7% | 2.4% |
| EVEN | 13.6% / 11.3% / -46.5% | 14.0% / 11.4% / -46.3% | 16% | 12.7% | 17.8% |
| HALF | 14.2% / 11.5% / -46.4% | 14.2% / 11.4% / -46.4% | 18% | 16.6% | 24.8% |
| NOB | 13.5% / 11.2% / -47.1% | 13.5% / 11.1% / -47.1% | 18% | 16.5% | 18.2% |
| R40G60 | 14.6% / 11.6% / -47.6% | 14.6% / 11.6% / -47.6% | 23% | 20.8% | 31.4% |
| NOB_SSO | 13.3% / 11.2% / -52.7% | 13.3% / 11.2% / -52.8% | 45% | 42.0% | 45.2% |
| R30G60S10 | 14.4% / 11.7% / -51.6% | 14.4% / 11.6% / -51.6% | 50% | 47.1% | 54.6% |
| R10G90 | 15.3% / 11.8% / -51.3% | 15.3% / 11.7% / -51.3% | 53% | 50.1% | 57.2% |

Step 6, the PBO. All three spaces are above 0.5 in the post, in the parity run and in the rebuilt one, but the size does not reproduce for the 10,626 mixes (0.742 in the parity run against the post's 0.92; 0.877 in the rebuilt run, whose window is two months longer). The cause is not isolated; the post's SPMOSIM is a different series, and a PBO over this many mixes moves with the series and the window.

| Space | Post's PBO | Parity | Rebuilt |
|---|---:|---:|---:|
| 10,626 mixes | 0.92 | 0.742 | 0.877 |
| 1,771 mixes without ZROZ | 0.8 | 0.635 | 0.730 |
| 231 mixes of RSST, GDE and ZROZ | 0.65 | 0.647 | 0.710 |

Step 7, the dynamic rules. Both runs agree on the direction: C1 trails NOB and C2's Sharpe trails ZMIX's. The size differs: the post's C1 (9.1% before tax) is 6 points below its NOB (15.2%), the rebuilt C1 (13.0%) is 1.6 points below NOB (14.5%); C2's Sharpe is 0.64 against 0.83 in the post and 0.58 against 0.80 here (monthly, excess of T-bills, in both). The cause is not isolated: the rules are rebuilt in numpy with exact optimisers where the post used SLSQP, and 938 of the 944 are rebuilt. The post's PBO of C1 and C2 (0.58 and 0.83) is for a different selection than the PBO of the 938 rules (0.869) read here.

| Track | Post CAGR / Sharpe / max DD / CAGR after tax | Rebuilt CAGR / Sharpe (monthly, excess) / max DD / CAGR after tax |
|---|---|---|
| C1 | 9.1% / 0.46 / -39% / 7.4% | 13.0% / 0.65 / -37% / 10.9% |
| NOB | 15.2% / 0.80 / -47% / 14.4% | 14.5% / 0.77 / -47% / 13.7% |
| C2 | 10.0% / 0.64 / -25% / 8.5% | 9.2% / 0.58 / -26% / 7.9% |
| ZMIX | 13.6% / 0.83 / -32% / 12.6% | 13.3% / 0.80 / -32% / 12.2% |
| SPY | 11.2% / 0.67 / -55% / 11.2% | 10.8% / 0.65 / -55% / 10.8% |

Step 8, the relative lens. Final wealth matches the post within 5%, the worst point within one point and the longest stretch exactly; the share of windows ahead does not (ZAV 77% against the post's 90%, up to 13 points off): its definition is not reproduced and the cause is not resolved.

| Portfolio | Post: wealth / ahead / worst / stretch | Parity | Rebuilt | Post half: wealth / worst | Parity half | Rebuilt half |
|---|---|---|---|---|---|---|
| ZAV | 1.65 / 90% / -25% / 120 | 1.62 / 77% / -26% / 120 | 1.60 / 77% / -26% / 120 | 1.21 / -40% | 1.20 / -40% | 1.21 / -40% |
| NOB | 1.75 / 97% / -17% / 115 | 1.70 / 88% / -17% / 115 | 1.70 / 88% / -17% / 115 | 1.28 / -29% | 1.26 / -29% | 1.28 / -28% |
| HALF | 2.02 / 97% / -23% / 116 | 1.94 / 90% / -23% / 116 | 1.94 / 90% / -23% / 116 | 1.39 / -36% | 1.36 / -36% | 1.39 / -35% |
| ZUPRO | 1.84 / 98% / -18% / 36 | 1.78 / 91% / -18% / 36 | 1.77 / 91% / -18% / 36 | 1.37 / -23% | 1.35 / -23% | 1.36 / -23% |
| REL | 2.01 / 99% / -15% / 40 | 1.93 / 97% / -15% / 40 | 1.92 / 97% / -15% / 40 | 1.46 / -20% | 1.42 / -20% | 1.44 / -19% |
| R40G50U10 | 2.16 / 99% / -17% / 58 | 2.06 / 95% / -17% / 58 | 2.05 / 96% / -17% / 58 | 1.52 / -24% | 1.48 / -24% | 1.51 / -23% |

Comments of the post. None of the differences below is isolated. The likeliest sources are series: the 1972-1999 rows run on the store's pre-2000 simulations, and the post's UPRO is a 3x simulation of SPY with a financing cost modelled separately (its own note), where here UPRO pays 0.91% a year before launch:

| Comment | Post | Rebuilt |
|---|---|---|
| 3.2: 50 RSST / 25 UPRO / 25 ZROZ (CAGR, max DD, Sharpe) | 11.5% / -58% / 0.55 | 10.9% / -58% / 0.52 |
| 4.1: CAGR 2000-2019, SPY / HALF / REL | 6.1% / 11.1% / 10.7% | 6.1% / 11.1% / 10.6% |
| 4.1: HALF minus SPY, CAGR by decade (2000s / 2010s / 2020-26) | — | +8.3 pp / +1.4 pp / +6.9 pp |
| 4.1: REL minus SPY, CAGR by decade | — | +5.7 pp / +3.2 pp / +7.1 pp |
| 10.1: SPY, 1972-1999 (CAGR, max DD) | 14.0% / -43% | 14.0% / -45% |
| 10.1: 40SPY/35GDE/25ZROZ, 1972-1999 (CAGR, max DD) | 13.9% / -34% | 13.7% / -40% |
| 10.1: 50SPY/50GDE, 1972-1999 (CAGR, max DD) | 14.2% / -42% | 14.2% / -45% |

Step 7, the static controls (re-picking a fixed mix every December among the 10,626). The post finds the C1 control (10.8%) above its dynamic C1 (9.1%) and the C2 control's Sharpe (0.58) below the dynamic one (0.64), and both dynamic processes beating their fixed mix in only 2 of 8 sub-blocks. Here the C1 control (10.1% before tax) is below the dynamic C1 (13.0%), reversing the post's order, the C2 control's Sharpe (0.54) is below the dynamic one (0.58), as in the post, and C1 beats NOB in 3 of 8 blocks, C2 beats ZMIX in 2 of 8. The cause of the reversal is not isolated (the rebuilt dynamic C1 is the one that differs most from the post).

Step 8, the searches. The post's uncapped winner is 75 GDE / 25 UPRO (2.53 times SPY's wealth, a worst point of -37%); here it is 80 GDE / 20 UPRO (2.35 times, -29.4%). With a cap on the worst point the post finds R40G50U10 (-18%, 2.16 times) and REL (-15%, 2.01 times); here the winners are RSST 5 / GDE 60 / SPMO 25 / UPRO 10 (2.15 times) and RSST 5 / GDE 50 / SPMO 35 / UPRO 10 (2.08 times). The post's search with ZROZ ends at 2.17 times; here 2.09 (cap -18%) and 1.99 (cap -15%). The capped winners hold 25% to 35% of SPMO, which before 2015 is the proxy with a 3.08% a year intercept, and the post's winners sit near RSST 35 to 45; the search was not re-run with the intercept set to zero, so the proxy is the probable cause but it is not shown.

Other differences:

| Difference | Post | Here | Why |
|---|---|---|---|
| SPMO before 2015 | SPMOSIM | SPY plus alpha plus beta on the momentum factor | the post's series is not in the store; the proxy is documented and its intercept varied |
| Costs | none in steps 1 to 6 | 5 bps a side everywhere | the program's base cost; the effect is under 0.05 points of CAGR at 3x |
| Window end | 2026-09-30 | 2026-11-27 | the store's last common session; shown by the parity run |
| Sharpe | monthly excess of T-bills | daily excess of CASHX (the post's also shown) | the program's definition; the gap is 0.06 to 0.10 for the main mixes |
| PBO at 16 blocks of the 10,626 | not applicable | not run | 12,870 combinations of 10,626 mixes do not fit in 10 GB; 10 blocks are the bar |
| Six gradient-boosting rules | in the 944 | not rebuilt, counted in the family's n | no scikit-learn in the workspace; the six are one ledger line |
| Finalist bootstrap and the 1990-1999 holdout of step 7 | reported (the holdout inconclusive) | not rebuilt | outside the eight registered bars |
| Optimisers of the dynamic rules | SLSQP | exact active-set solvers | exact and fast, but the rules are not the same numbers |
| Optimisers of the registration | not stated | `meta.yaml` says "projected gradient on the capped simplex" | the code solves every long-only problem exactly by active-set enumeration (Newton for ERC), checked against brute force in the tests; a deviation from the registered description of the method, not of the rule grid |
| Hypotheses | none | eight bars | registered before the first run, after reading the post |

## Conclusion / what I'd run

The static result stands on this history: a mix of RSST, GDE and long bonds beats SPY on CAGR and on drawdown from a peak, in 97% of the 10,626 mixes, and keeps most of the drawdown protection with none of the premium. It stops there. The premium the post borrows from the past (gold above all) is worth 2.2 to 2.6 points a year at half and 4.4 to 5.1 at full, the best of the 10,626 is picked by noise (PBO 0.88), the gates fail for every portfolio at the family's n, and no dynamic rule survives walk-forward. If I held one, it would be ZMIX or ZAV at their weights, with the bonds, and with the expectation of the half-premium column (9.8% to 10.0% a year, a drawdown near -32% to -36%), not of the headline. For the relative lens, ZUPRO (a 10% UPRO slice on ZAV) is the version that keeps the stretch behind SPY short without giving up the bonds; REL is the one that wins the lens by giving up the drawdown. I would not tune weights, add 2x ZROZ or TMF, add SSO, or rotate.

Not financial advice.

**Fund due diligence (Rule 6).** Each fund the study keeps in a portfolio, read on 2026-12-08, except AVUV and SPMO, read again on 2026-12-14 (no change in expense ratio, index or status since the previous reading; nothing changes for the portfolio). Yahoo Finance prints no as-of label next to its expense ratio and net assets; its price on those pages is the 2026-12-07 close and they are read on the day of this report.

| Fund | Role | Expense ratio | Net assets | Inception | Source | What to watch |
|---|---|---:|---:|---|---|---|
| RSST | the stock plus trend leg of every mix | 0.99% net | $538.6M | 2023-09-05 | [Yahoo Finance quote](https://finance.yahoo.com/quote/RSST/), 2026-12-08 | young fund, trend futures drag in equity rallies |
| GDE | the stock plus gold leg | 0.20% (gross and net), as of 2026-12-07 | $354.9M, as of 2026-12-07 | 2022-03-17 | [WisdomTree GDE page](https://www.wisdomtree.com/investments/etfs/capital-efficient/gde), 2026-12-07 | assets fell from $689.9M in April 2026 (Yahoo, as quoted then): closure risk to monitor; a 30-day median spread of 0.41%; gold futures give rise to leverage |
| ZROZ | the long zero-coupon Treasury leg | 0.15% net | $1.91B ($1.83B on 2026-11-10 in a Yahoo snapshot) | 2009-10-30 | [Yahoo Finance quote](https://finance.yahoo.com/quote/ZROZ/), 2026-12-08 | duration near 27 years: 2022 cost 40% to 50% of the sleeve |
| AVUV | small-cap value | 0.25% net (gross 0.25%, as of 2026-01-01) | $32.06B (Yahoo Finance, as-of date not printed); $31.83B on StockAnalysis | 2019-09-24 | [Avantis AVUV page](https://www.avantisinvestors.com/avantis-investments/avantis-us-small-cap-value-etf/) and [Yahoo Finance quote](https://finance.yahoo.com/quote/AVUV/), 2026-12-14 | actively managed, no index; its simulation here is the Vanguard series and runs 3 points a year below it; no merger, closure or strategy change found (SEC 497 of 2026-05-04, web search of 2026-12-14) |
| SPMO | the momentum leg | 0.13% net | $19.85B (Yahoo Finance, as-of date not printed) | 2015-10-09 | [Yahoo Finance quote](https://finance.yahoo.com/quote/SPMO/), 2026-12-14 (the Invesco page loads its figures by script and showed none); [SEC 497K of 2026-06-10](https://www.sec.gov/Archives/edgar/data/1378872/000119312526265086/d21745d497k.htm) | about 100 S&P 500 stocks with the highest momentum, rebalanced twice a year; a portfolio manager left on 2026-07-01, no index or fee change found; before 2015 here it is a proxy |
| UPRO | the 10% leveraged slice (ZUPRO, REL) | 0.88% (gross and net; contractual waiver through 2027-09-30) | $4.57B, Snapshot of 2026-12-07 | 2009-06-25 | [ProShares UPRO page](https://www.proshares.com/our-etfs/leveraged-and-inverse/upro), 2026-12-07 | 3x of the daily S&P 500 return: returns over other holding periods differ materially; a 30-day median spread of 0.04%; the study deducts 0.91% before launch |

The issuer pages of RSST and ZROZ returned 404 on 2026-12-08, so their figures are the aggregator's; AVUV's issuer page was read on 2026-12-14 (expense ratio and management style) and its net assets are still the aggregator's. The ZROZ index is the ICE BofA Long U.S. Treasury Principal STRIPS Index at 80% or more of assets, and the 2009 launch date is that of Yahoo's page.

TMF, SSO and the synthetic 2x ZROZ appear only as historical or simulated series (sleeves tested and rejected, or variants of the post); none is recommended or held here, so none has a fund due diligence.

## Caveats

- **The deflated Sharpe and the PBO are floors.** The named mixes were chosen by the post after seeing the data and are not in the ledger; the six gradient-boosting rules are counted but not rebuilt; the eight bars were set knowing the post's numbers, so a pass confirms the rebuild, not the claim.
- **SPMO before 2015 is a proxy**: R2 0.24 daily, correlation 0.916 monthly, a 3.08% a year intercept that flatters it, and a tracking error of 7.2% a year against the real fund. The 96.8% share with no intercept is a sensitivity, not a bound. The intercept is the fund's 2015-2026 outperformance projected back over 2000-2015, which looks ahead of the data it is applied to; it feeds the 10,626 grid, the dynamic rules and the 53,130 search alike.
- **Most of the history is simulated**: RSST launched in 2023 and GDE in 2022; before that they are RSSTSIM and GDESIM. The AVUV simulation is 3 points a year below the real fund over the overlap.
- **The window is one path**: 26.9 years with about 2.6 independent 10-year windows. The 2000s (SPY at -0.9% a year) carry the full-window result, and gold made 9.85% a year over the window against inflation's 2.62%, a decade of gold that may not repeat.
- **Taxes are Brazilian** (a flat 15% on realised gains, in step 7 only); steps 1 to 6 carry none. UPRO, TMF, SSO and 2x ZROZ are in the study as sleeves in historical or synthetic series only, and none of them is a fund this study recommends holding: TMF and SSO are leveraged ETFs with daily resets whose multi-year paths differ from three and two times the index; the 2x ZROZ sleeve has no real fund behind it.
- **The ledger omits 28 evaluations**: the 26 per-family walk-forwards behind the families table (13 families, two goals) and the two mixes of the 1972 comment are looked at but not counted in the 70,246. They are 0.04% of n and move no verdict.
- **A gold-heavy history sets the premium haircut**: the baseline of each leg (CPI, cash, SPY) is a choice, and the drag is constant, so the haircut does not model a regime.

## Reproduce

```
systemd-run --user --scope -p MemoryMax=10G uv run python studies/static-leverage/003-return-stacking-10626-mixes/src/run.py
uv run pytest studies/static-leverage/003-return-stacking-10626-mixes/tests
```

The run takes about two minutes and stays under 10 GB; `results/summary.json`, `results/tables.md` and the figures in `assets/` are byte-identical across runs (checked twice). The tables of this report are the ones of `results/tables.md`.

## References

- Origin post: [Return stacking backtest: 10,626 mixes of RSST, GDE, ZROZ, AVUV and SPMO (2000-2026), stress-tested with half the premiums](https://www.reddit.com/r/LETFs/comments/1xejrbz/return_stacking_backtest_10626_mixes_of_rsst_gde/) (r/LETFs, 2026-10-24).
- Studies of this repository: static-leverage/000-ntsx-gde-shootout, static-leverage/002-beat-spy-static-stacks, return-stacking/000-return-stacked-core.
- Bailey, Borwein, Lopez de Prado and Zhu (2017), The probability of backtest overfitting, Journal of Computational Finance.
- Bailey and Lopez de Prado (2014), The deflated Sharpe ratio, Journal of Portfolio Management.
- Politis and Romano (1994), The stationary bootstrap, Journal of the American Statistical Association.
- Jobson and Korkie (1981) and Memmel (2003) on the test of the difference between two Sharpe ratios.
- Kenneth R. French data library, the momentum factor.
