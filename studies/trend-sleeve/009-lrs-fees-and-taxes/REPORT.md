---
title: "Do fees and taxes kill the leveraged rotation? Not the 3x SPY rotation: the tax costs 1.6 to 1.7 points a year, the US bracket matters less than the post's drag suggests, and the evidence stays thin"
slug: trend-sleeve/009-lrs-fees-and-taxes
date: 2026-12-10
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1p776r6/do_fees_kill_lrs/
  id: 1p776r6
  date: 2025-11-26
series: trend-sleeve
asset_class: [us-equity, letf, treasuries]
topics: [moving-average, tax, brazil-tax, us-tax, short-term-gain, spread, commission, execution, leveraged-etf]
related: [trend-sleeve/008-lrs-sweep-and-overfit, trend-sleeve/000-sma200-band-overfit, trend-sleeve/001-sleeve-verification, foundation/002-relative-equity-vs-benchmark]
---

# Do fees and taxes kill the leveraged rotation? Not the 3x SPY rotation: the tax costs 1.6 to 1.7 points a year, the US bracket matters less than the post's drag suggests, and the evidence stays thin

**TL;DR**

- **The tax takes about a tenth of the CAGR, and more than half of the final value over 58.7 years.** LRS (SPY above its 125-day EMA by 5%: 3x SPY, otherwise T-bills; one-session delay, 5 bps a side), 1968-2026: 15.70% gross, 13.99% under Law 14,754 in reais (drag 1.71 points a year), 14.12% under the US middle bracket by lot (1.57), 13.14% at the top US bracket (2.55) and 12.11% at 30% (3.59). The final value is 58% lower than gross in Brazil and 55% lower in the US, over 58.7 years; over 31-year windows the median is 37% lower (the post said "50% lower").
- **LRS stays ahead of SPY and of SSO/ZROZ/GLD when all three pay alike and are liquidated.** In the Brazilian regime: 14.58% against 10.44% and 11.29% over the post's 58 years, 21.36% against 10.55% and 12.37% over its 30, 13.99% against 10.42% and 11.09% to 2026; the final value passes SPY's in 25 of 26 rolling 31-year windows (H3 passes). At the top US bracket it is still 3 points ahead of SPY (H5 passes).
- **Short term against long term is not what the comment predicted.** The US lot report charges LRS *less* than the Brazilian rule (1.57 against 1.71 points; bar: at least 0.5 more; H4 fails), because LRS holds for years: 82% of its realized gain is long term; the high-turnover Gayed rule (SMA200, 0% band) realizes 27% short term (bar: 80%) and also pays a little less in the US (1.49 against 1.58). The exchange rate costs the Brazilian investor another 0.17 points on LRS and 0.28 on Gayed.
- **The post's number does not reproduce; the legacy's does.** The post's drag (2.28 and 2.07 points) comes out here as 1.60 and 2.09 (H1 fails on the 58-year half and on the median total drag, 0.355 against 0.470); the legacy's tax engine reproduces to 0.03 and 0.12 points (H2 passes). The ranking of 132 settings does not change with the tax (Spearman 0.998 in Brazil, 0.994 in the US; H6 passes), and fees and spread after the tax cost LRS 0.17 points at 3x plus the US$ 1 commission and the Gayed rule 1.18 (H7 passes).
- **The evidence has not improved.** LRS on the net curve fails the deflated Sharpe with the family's 1,608,285 trials (p 0.76) and the expected power is about 0 (H9 passes as a "does not pass"); the drawdown is −83%, and next-open execution on the real fund is 1.10 points from the same-close result, a hair outside the 1.0 bar (H8 fails), inside a spread of 2.2 to 4.2 points across the delays.

## Why

Post #79 (2025-11-26) answers the main objection to the author's leveraged rotation (readers of post #83 asked about the capital-gains tax). He takes the SPY EMA125 5% 3x rule, cuts 15% a year off the line (his country's rate), compares it with untaxed SPY and SSO/ZROZ/GLD 50/25/25, finds it still ahead (15.68% against 10.73% and 12.58% over 58 years; 21.06% against 11.11% and 13.97% over 30), and says the ranking of his 220,000 settings did not change when he scored them with the drag. Readers raised three things: what about 30% (u/bestsalmon), long against short term (u/BAMred), and "with two trades per year or more, simply assume the tax eats your CAGR" (u/grogi81, who then works 20% down to 17%). This study redoes it with the tools: the Brazilian regime in reais with the dollar rate (Law 14,754), the US regime lot by lot, the same tax and the same liquidation for the comparators, the spread, the broker's per-order commission and, on the real fund, execution at the next open.

## Data & method

- **Data.** `oq_data.store` through `load_prices` (total return): `SPYSIM` (the signal, from 1885, so the 125-day EMA is warm in 1968), `UPROSIM` (the 3x fund: the store's formula, the formula as study trend-sleeve/000 reads it: financing of 1.1 × (L − 1) × (funding rate + 0.4%) and 0.5% a year per unit of leverage above 1; the real UPRO's fee is not taken from a prospectus here), `CASHX` (the exit; in `core.sim` what the target leaves out is cash without return, so the exit is the T-bill ticker), `SSOSIM`, `ZROZSIM`, `GLDSIM` (from 1968-04-01), `IEFSIM`; the real `UPRO` (bars with an open since 2009-06-25) for the execution test; the PTAX (`market.load_ptax()`, flat at its first Real value before 1994-07-01). No sync was needed. Windows: `post58` 1968-04-01 to 2025-11-25 and `post30` 1995-01-01 to 2025-11-25 (the post's, which came out before the open of the 26th); `main` to the last session of the store (2026-11-27), 14,763 sessions, 58.7 years; 26 `rolling` windows of 31 calendar years (first session of January Y to the last of December Y+30, Y = 1970 to 1995; the post's table shows 1982 to 1995); `real` 2009-06-26 to 2026-11-27.
- **Rule and tools.** `oq_tools.tactical`: allocation On (100% fund) while Price(SPYSIM) is above its SMA or EMA by the band, otherwise Off (100% exit); `delay: 1` on both indicators is D+1, the base (decide at the close, the position of t+1 is the decision of t−1), like study 008; no delay is D+0, the site's default, used only for the post's parity. Brazil: `tactical.simulate` through `core.sim` (shares, average cost, 15% of the year's realized result, loss carried forward, paid on the first session of the next year, with the PTAX when the regime says so). US: `turnover_tax.tactical_report` (lots, FIFO, long term above 365 days, offsetting between the two terms and loss carried forward, **with `liquidate_at_end`**: the open lots are sold at the last close, so the buy-and-hold comparators pay too). The EMA and the liquidation are two small extensions to the tools made for this study (commit `28d7c5d`).
- **Regimes.** `br_usd` (15% a year in dollars, what the post plausibly did, net curve, no liquidation), `br` (Law 14,754 in BRL, liquidated: the main regime), `br_old` (loss only within its year, H2), `us_base` (24% short, 15% long), `us_high` (40.8% and 23.8%, with the 3.8% net investment income tax), `br30` (a sensitivity). Law 14,754 is applied to the whole history as a counterfactual.
- **Measures.** CAGR liquidated = (value if everything were sold at the last close, net of the tax still due ÷ US$ 10,000)^(1/years) − 1; drag = gross CAGR − taxed CAGR; total drag = 1 − taxed final ÷ gross final (the post's column); Sharpe in excess of `CASHX`.
- **Costs.** 5 bps a side on every order in the Brazilian runs (a full switch is two orders, 10 bps); the US lot report charges the one-way turnover of a trade, so its runs use twice the base and a full switch costs the same 10 bps in both. The US$ 1 minimum commission of IBKR Fixed (Brazilian runs only; the per-share part is not modelled because adjusted prices do not give real share counts) goes on an initial capital of US$ 10,000.
- **Counted trials.** 133: the 132 settings of the ranking (SMA or EMA × lookbacks 50 to 300 × tolerances 0 to 5%) and the legacy's TAT. The 132 re-run cells already counted by study 008, on purpose. The family `leveraged-sleeve-signal` stands at 1,608,285; the expected power of the gates there is 0.0 (a floor of the table). Comparators, regimes, cost multiples, delays and windows are robustness, not trials.
- **Anchors.** `lrs` = SPYSIM EMA125 5% → UPROSIM / CASHX; `gayed` = SPYSIM SMA200 0% → UPROSIM / CASHX (many switches: the short-term contrast); `tat` = SPYSIM SMA200 2% → UPROSIM / IEFSIM (the legacy's part A rule).

![Growth of 1 by regime, 1968-2026](assets/fig01-growth-by-regime.png)

## Registered hypotheses

Bars were written in `meta.yaml` before the first run (commit `801314b`); one timing probe of the base LRS rule preceded it and is declared there.

| H | Claim and bar | Measured | Result |
|---|---|---|---|
| H1 | Parity of the post's drag (D+0, no cost, 15% in dollars, net curve): within 0.5 points of 2.28 (58 years) and 2.07 (30), median total drag of 14 windows within 0.05 of 0.470 | 1.60 (−0.68) and 2.09 (+0.02); median 0.355 (−0.115) | fails |
| H2 | The tool matches the legacy tax engine (TAT, 2000-2026, D+1): drag in `br` liquidated within 0.3 of 2.14, in `br_old` within 0.3 of 2.34 | 2.11 and 2.22 | passes |
| H3 | LRS CAGR above SPY's and SSO/ZROZ/GLD's (taxed alike, liquidated) on `post58`, `post30`, `main`; final value above SPY's in at least 75% of 26 windows | ahead in all three; 25 of 26 (96%) | passes |
| H4 | `us_base` drag minus `br` drag at least 0.5 points on LRS; Gayed short-term share at least 80% and its gap above LRS's | −0.14 on LRS, −0.09 on Gayed; short share 27% | fails |
| H5 | At the top US bracket LRS stays above SPY | 13.14% against 10.22% | passes |
| H6 | Spearman of gross and taxed CAGR over 132 settings at least 0.9 (`br`); the same for `us_base` is H6b | 0.998; 0.994 | passes; H6b passes |
| H7 | 5 bps to 15 bps plus US$ 1 per order: under 0.3 points off LRS, at least 0.5 off Gayed | 0.17 and 1.18 | passes |
| H8 | Next open on the real fund within 1.0 point of D+0 at the close | +1.10 points | fails |
| H9 | LRS does not pass the five required gates with the family's n | DSR p 0.76 fails; four of five pass | passes (no evidence) |

## Parity with the post (D+0, no cost, 15% a year in dollars)

| window | series | CAGR here | CAGR post | taxed here | taxed post | drag here (pp) | drag post | max drawdown here | post |
|---|---|---|---|---|---|---|---|---|---|
| 58 years | LRS | 18.72% | 17.96% | 17.12% | 15.68% | 1.60 | 2.28 | −61.0% | −57.88% |
| 58 years | SPY | 10.75% | 10.73% | | | | | −55.1% | −55.15% |
| 58 years | SSO/ZROZ/GLD | 12.36% | 12.58% | | | | | −45.7% | −46.26% |
| 30 years | LRS | 23.58% | 23.13% | 21.49% | 21.06% | 2.09 | 2.07 | −52.7% | −51.34% |
| 30 years | SPY | 11.14% | 11.11% | | | | | −55.1% | −55.15% |
| 30 years | SSO/ZROZ/GLD | 13.70% | 13.97% | | | | | −41.6% | −46.26% |

The buy-and-hold SPY matches to 0.02 and 0.03 points; the gross LRS is 0.76 and 0.45 points above the post's (not explained: the fund model, which study 008 already failed to match, and the EMA definition are candidates, neither tested), and the drag matches on the 30-year window to 0.02 points but not on the 58-year one (1.60 against 2.28). The 14 rolling 31-year rows of the post's second image give a median total drag of 0.470 and a median drag of 2.45 points a year; the same windows here give 0.355 and 1.71, with the gross CAGR 1.23 points above the post's. The post's `cagr_with_drag` formula lives in a query that is in no repository, so the difference is reported, not explained. The reader's rule of thumb (taxed CAGR = 0.85 × gross) gives 15.91% for the 58 years; the measured 17.12% is 1.2 points better, and 1.45 on the 30-year window.

Rolling windows (the post's rows, LRS at D+0 with no cost, 15% in dollars; full table in `results/tables.md`): taxed CAGR 18.95% to 23.40% here (post 17.00% to 20.81%), total drag 0.329 to 0.411 here (post 0.445 to 0.493).

![Total drag of the tax over 31-year windows](assets/fig02-rolling-total-drag.png)

The figure plots LRS at D+1 with the Brazilian regime liquidated against the post's D+0 rows, so the curves are not like for like; the windows starting in 1994 and 1995 reach 0.51 in Brazil.

**The legacy's tax engine reproduces** (H2). TAT (SMA200 with a 2% band, UPROSIM / IEFSIM), 2000-01-03 to 2026-11-20, D+1, 5 bps: gross 16.93% (legacy 16.93%), `br_old` drag 2.22 (legacy 2.34), `br` liquidated drag 2.11 (legacy 2.14), `br` on the net curve 2.02, `br_usd` 1.92.

## Brazil in reais against the US by lot

Base case, `main` window 1968-2026, D+1, 5 bps a side, liquidated at the end (the `br_usd` line is the liquidated 14.15%; on its net curve without liquidation, as defined under Regimes, it is 14.19%). The maximum drawdown and Sharpe are of the curve net of the tax already paid.

| series | regime | CAGR taxed | drag (pp) | final value (US$) | max drawdown | Sharpe |
|---|---|---|---|---|---|---|
| LRS | gross | 15.70% | | 51.8 M | −81.8% | 0.47 |
| LRS | Brazil in dollars (`br_usd`) | 14.15% | 1.54 | | −83.2% | 0.43 |
| LRS | Brazil in reais (`br`) | 13.99% | 1.71 | 21.6 M | −83.2% | 0.43 |
| LRS | US 24% / 15% | 14.12% | 1.57 | 23.2 M | −83.2% | 0.43 |
| LRS | US 40.8% / 23.8% | 13.14% | 2.55 | 14.0 M | −84.0% | 0.41 |
| LRS | Brazil at 30% | 12.11% | 3.59 | | −84.6% | 0.38 |
| Gayed | Brazil in reais | 10.46% | 1.58 | 3.42 M | −80.7% | 0.34 |
| Gayed | US 24% / 15% | 10.55% | 1.49 | 3.59 M | −80.7% | 0.34 |
| SPY | Brazil in reais | 10.42% | 0.31 | 3.35 M | −55.1% | 0.42 |
| SPY | US 24% / 15% | 10.42% | 0.31 | | −55.1% | 0.40 |
| SSO/ZROZ/GLD | Brazil in reais | 11.09% | 1.04 | 4.77 M | −47.6% | 0.43 |
| SSO/ZROZ/GLD | US 24% / 15% | 11.20% | 1.02 | | −46.4% | 0.43 |

- **The tax is a tenth of the CAGR.** LRS pays 1.71 of 15.70 points in Brazil, a total of US$ 4.5 M of tax in 40 of the 59 years (US$ 4.4 M in 24 of them in the US; the two totals are not on the same base: the Brazilian one counts every year's tax, 2026's still due included, but not the tax on the unrealized gain at the end; the US one includes it), and it is the late years that pay: US$ 2.3 M of the Brazilian total falls in 2025-26 (figure 3 shows the 2023-2027 block, US$ 2.4 M). Counting the tax paid out of the portfolio, the final value is 58% below gross in Brazil and 55% in the US, and the median over the 26 windows of 31 years is 37% and 35% (the post's own: 47%).
- **The comparators pay too, and less.** SPY loses 0.31 points once its gain is liquidated (the post compared against untaxed SPY); SSO/ZROZ/GLD loses 1.04, most likely because its yearly rebalance realizes gains. LRS's lead over them narrows from 5.0 points over SPY and 3.6 over SSO/ZROZ/GLD (gross, `main`) to 3.6 and 2.9 (all taxed alike).
- **At 30% the lead survives, at the US top bracket too.** Brazil at 30%: LRS 12.11% against SPY 10.05% and SSO/ZROZ/GLD 9.89%.
- **The exchange rate is a small extra cost.** With the PTAX the Brazilian regime costs LRS 0.17 points more than the same 15% in dollars on `main` (0.16 on `post58`, 0.35 on `post30`), the Gayed rule 0.28 (0.28 and 0.58): the base of the tax moves with the real, and the tax is paid back in dollars.

![Tax paid by LRS in five-year blocks](assets/fig03-tax-by-year.png)

## Short term against long term

H4 fails: two of its three parts fail (LRS's gap of −0.14 points against the bar of +0.5; Gayed's short-term share of 27% against 80%) and the third passes only because both gaps are negative (Gayed −0.09 is larger than LRS −0.14). LRS switches about 0.75 times a year (44 switch events in 58.7 years) and holds each position for months to years, so 82% of its realized gross gain (US$ 44.8 M of 54.6 M) is long term and only US$ 9.8 M is short term; the Gayed rule (5.7 switches a year) realizes 27% short term. Both pay less in the US middle bracket than under the Brazilian rule (LRS −0.14 points, Gayed −0.09). Two readings, neither tested here: the Brazilian rule taxes every gain at 15%, short or long, and each January it sells the holding pro rata to pay the tax, which realizes gains the lots would defer; and FIFO sells the oldest lots first. Where the US rule would bite is the top bracket (2.55 points on LRS, 2.45 on Gayed) and the short-term share of a rule that trades more, which the data here do not contain: even Gayed's 27% is far below the 80% the bar assumed. The wash-sale rule is not modelled; counting the candidate losses (a sale at a loss followed by a repurchase of the same fund within 30 days), LRS has 1 of 11 loss sales and Gayed 155 of 213, so the Gayed rule's US tax is understated while LRS's is not.

## The ranking and the costs

**The ranking does not change.** Over the 132 settings on `post58` (D+1, 5 bps), the Spearman correlation between gross CAGR and CAGR after the Brazilian tax is 0.998 (0.994 for the US middle bracket); 9 of the top 10 settings are the same, and the best is EMA75 5% both gross (16.81%) and taxed (14.77%). The drag across the 132 settings runs from 0.99 to 2.05 points in Brazil (median 1.62) and from 0.95 to 2.24 in the US (median 1.57), and it is only weakly and negatively related to how much the setting trades (Spearman with switch days a year −0.28; the count includes the cash-residue adjustments of `core.sim`). The post's sentence holds for this slice of the search; its own search was ~220,000 results and is not rebuilt.

![The 132 settings: gross against taxed CAGR](assets/fig04-ranking-before-after-tax.png)

**Fees and spread after the tax** (`main`, Brazilian regime, liquidated):

| cost | LRS CAGR taxed | Gayed CAGR taxed |
|---|---|---|
| none | 14.07% | 11.03% |
| 5 bps a side | 13.99% | 10.46% |
| 10 bps | 13.90% | 9.88% |
| 15 bps | 13.82% | 9.31% |
| 15 bps + US$ 1 per order | 13.82% | 9.28% |

Going from 5 to 15 bps with the commission takes 0.17 points off LRS and 1.18 off Gayed (H7 passes). The US$ 1 commission alone costs 0.006 and 0.029 points: over 58 years it adds up to US$ 124 for LRS and US$ 694 for Gayed on a US$ 10,000 start, so the per-order commission is not what hurts here; the spread on a rule that switches about 6 times a year is.

## Execution on the real fund

The real `UPRO` from 2009-06-26, Brazilian regime liquidated, 5 bps and US$ 1 per order:

| execution | CAGR | CAGR taxed | drag (pp) | max drawdown |
|---|---|---|---|---|
| D+0 at the close | 21.00% | 18.37% | 2.63 | −53.3% |
| next open (`next_open`) | 22.17% | 19.47% | 2.70 | −52.8% |
| D+1 at the close | 23.44% | 20.53% | 2.91 | −53.3% |
| D+2 at the close | 25.72% | 22.61% | 3.11 | −58.0% |
| SPY buy and hold | 14.72% | 13.69% | 1.03 | −33.7% |

The next open is 1.10 points above D+0 at the close, outside the 1.0 bar by 0.10 (H8 fails). The sign is the opposite of what a "realistic execution costs you" intuition says, and so are D+1 and D+2: delaying the order helped by 2 to 4 points, which this study does not explain (a path effect over 17 years is one candidate, untested); it cannot say the next open is better, only that on the real fund the same-close number is the lowest of the four, so it is not an optimistic reading there. The drag moves by only 0.07 points between D+0 and the next open. The simulated series (`*SIM`) have no open, so `next_open` is tested only on the real fund (a `next_open` on a `SIM` would be D+0 in disguise).

![LRS on the real fund: three executions](assets/fig05-execution-real-upro.png)

## Robustness

- **Gates** (LRS, `main`, Brazilian regime, net curve): PBO 0.499 (16 blocks over the 132 settings, passes by a hair), walk-forward 8 of 8 windows positive, bootstrap Sharpe 0.55 with a 99.9% interval of 0.15 to 0.95, cost stress holds (Sharpe 0.549 at 2x and 0.547 at 3x); the **DSR fails: p 0.76** with the family's 1,608,285 trials (the program's n, 1,683,867, gives 0.77), so the five required gates are not all passed (H9). The out-of-sample year (2025-11 to 2026-11: −23.6%) and the last three months (−21.6%) are not required gates and fail. The expected power of the gates at that n is about 0, so the fail reads as "no evidence".
- **Relative to SPY** (both Brazilian, net): LRS ends 5.6 times SPY, is ahead on 59% of the days, was as low as 0.37 times SPY (1988-08-22) and has a relative drawdown of −79%. Entered on a random day, it is ahead of SPY 67% of the time at 3 years, 68% at 5 and 64% at 10 (median excess +5.9, +5.4 and +5.2 points a year; the 10th percentile −15.7, −10.0 and −5.2): the tax does not change that the lead is a long-horizon one.

![LRS over SPY, with and without tax](assets/fig06-telltale.png)

- **Costs** 2x and 3x are in the table above; **delays** D+0, D+1 (base) and D+2 on the real fund above; **windows** 58 years, 30 years, to 2026 and 26 rolling ones in the sections above; **the exchange rate** with and without the PTAX above. D+0 matters most for the level: the same LRS makes 18.72% at D+0 with no cost and 16.37% at D+1 with 5 bps over the post's 58 years, so the post's numbers are the optimistic reading of the same rule. D+2 and the carry-off (`br_old`) were run only on the real fund and on TAT, not on LRS over the long windows.

## What changed vs the original post

| | Post #79 | Here | Why |
|---|---|---|---|
| Tax model | 15% a year off the CAGR ("drag"), formula lost | Brazil in reais by `core.sim` with the PTAX; the US lot by lot; 24/15, 40.8/23.8, 30% | the post's `cagr_with_drag` is in no repository; the tools' engines are tested and compared with the legacy |
| Drag (58 / 30 years) | 2.28 / 2.07 points | 1.60 / 2.09 (D+0, 15% in dollars) | not explained: the post's formula is lost; the 30-year half matches, the 58-year half does not |
| Median total drag, 31-year windows | 0.470 | 0.355 (same windows, D+0), 0.371 (26 windows, D+1, Brazil in reais) | same |
| Gross LRS | 17.96% / 23.13% | 18.72% / 23.58% | not explained; candidates, none tested: the fund (`UPROSIM` of the store's formula, not the site's `Lev 3x` ticker; study 008 failed that parity too) and the EMA definition |
| Comparators | untaxed SPY and SSO/ZROZ/GLD | taxed and liquidated like LRS | SPY pays 0.31 points when liquidated, SSO/ZROZ/GLD 1.04 |
| End of window | not liquidated: buy and hold paid no tax | liquidated (`liquidate_at_end`, a tool extension) | else the comparison favors the strategy that never sells |
| Execution and cost | D+0, no cost | D+1 with 5 bps a side (base), plus spread stress, US$ 1 commission and the next open on the real fund | D+0 is not tradeable; the base costs 2.3 points of gross CAGR |
| "The ranking did not change" | 220,000 results, `cagr_with_drag` in the score | 132 settings, Spearman 0.998 | holds on the slice rebuilt here |
| "50% less over 30-year periods" | median over its windows | 37% (Brazil) and 35% (US) at the base case; 35.5% on the post's rows at D+0 | the post's ratio is 47% on its own 14 windows |
| Max drawdown of LRS (58 years) | −55.88% in the table, −57.88% in the image | −61.0% (D+0, no cost) | the table is a typo against the site's own image |

The comments' three questions: 30% (u/bestsalmon) is the `br30` line (12.11%, still ahead of SPY at 10.05%); long against short term (u/BAMred) is the US lot report: LRS is 82% long term; the rule of thumb of u/grogi81 is conservative by 1.2 to 1.5 points for a rule that trades less than twice a year.

## Conclusion / what I'd run

The tax does not kill the 3x SPY rotation, and neither do the spread and the commission: 1.6 to 1.7 points a year of 15.7 at 15%, 2.55 at the top US bracket, 3.6 at 30%, with the lead over taxed SPY and taxed SSO/ZROZ/GLD kept on the post's two windows and the main one, and over SPY's final value in 25 of 26 rolling windows. The conclusion of the post survives; its drag does not reproduce, and "half the final value" is closer to 37% in 31-year windows (the individual windows run from 29% to 51% in Brazil). What the tax does not touch is what was already weak: the deflated Sharpe (p 0.76), a −83% drawdown, a lead that depends on a long horizon, and, over 58 years, a same-close, no-cost number 2.3 points above the base case. If I ran a rotation like this, I would size it by the drawdown and not by the CAGR, and treat the Brazilian reais regime as a 0.16 to 0.35 point headwind from the exchange rate against the same 15% in dollars, not as a reason to prefer or avoid it. This study recommends no fund; the funds named are simulated history or comparators and no fund-level due diligence was read for them.

## Caveats

- **The Brazilian law is applied to the whole history.** Before 1994-07-01 the PTAX is flat at its first Real value, so the Brazilian tax in reais equals the one in dollars there; the `core.sim` pays on the first session of January while the DIRPF pays in May; a loss carried forward is the law's, the sale pro rata to pay the tax is the simulator's.
- **US tax: federal only, no wash-sale rule, FIFO lots.** No state tax; the lot report does not model the wash-sale rule (155 of 213 Gayed loss sales have a repurchase within 30 days, 1 of 11 for LRS, so Gayed's US tax is understated); the liquidation at the end of the window has no sale cost (at 5 bps it is under 0.01 points); T-bill interest in `CASHX` is taxed as an ordinary realized gain in both regimes; the fund's dividends are inside the total-return series and no withholding is modelled.
- **Cost conventions.** The US lot report charges the one-way turnover; the study doubles its `trading_cost` so a full switch costs the same 10 bps as in the simulator. The per-share part of the commission is not modelled; US$ 1 an order on a US$ 10,000 start is not the commission of a large account.
- **Two things done in the run were not in the pre-registration.** The commission runs and the real-fund runs set `min_change` to 1 percentage point of target: with the simulator's default of rebalancing every session, the cash residue the fees leave would be topped up by an order of a few cents each session (about 250 orders a year); the setting changes the CAGR by 0.000 points (checked, "1x+min_change" in `results/summary.json`). And `rules.is_us` was fixed in the run commit so the gross regime, which names no engine, can be asked (with a test). Neither touches a hypothesis, a bar, the count or `meta.yaml`.
- **Tool differences against the signal of study 008.** The tactical tool starts a window with a plain comparison where study 008's band starts off, and ties compare with `>`; this can move the first switch of a window, not the rule.
- **No due diligence on the real series.** UPRO (the real fund, execution test only), UPROSIM, SPY, IEF and CASHX are inputs, not recommendations or holdings, so no DD was read for them.
- **The comparators.** SSO/ZROZ/GLD is rebalanced yearly on the first session of the year (the post does not say; the site's default); SSO, ZROZ and GLD are historical comparators and no due diligence was done on them.
- **One history.** One path from 1968, simulated before the funds existed; the 3x drawdown of −83% is the model's; the last twelve months of the store are −23.6% for LRS.
- **Single window ends.** The post's windows end on 2025-11-25; `main` runs to 2026-11-27, and the difference of one year is in the numbers (`main` 13.99% against `post58` 14.58%).
- **Timing probe.** One timing probe of the base LRS rule ran before the pre-registration commit (declared in `meta.yaml`); the bars come from the post and the legacy, not from it.

## Reproduce

```sh
uv run python studies/trend-sleeve/009-lrs-fees-and-taxes/src/run.py            # about 100 seconds, writes results/ and assets/
uv run python studies/trend-sleeve/009-lrs-fees-and-taxes/src/run.py --render   # tables only, from the stored summary
uv run pytest studies/trend-sleeve/009-lrs-fees-and-taxes/tests
```

## References

- Post #79: https://www.reddit.com/r/LETFs/comments/1p776r6/do_fees_kill_lrs/ (images `post-01` and `post-02`; comments by u/bestsalmon, u/BAMred, u/grogi81).
- Brazil, Law 14,754/2023, art. 9 (capital gains of offshore investments, 15%, loss carried forward); IRS Topic 409 (capital gains, one-year holding period); the 3.8% net investment income tax (IRC section 1411).
- Bailey, D., Lopez de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5).
- Studies `trend-sleeve/008-lrs-sweep-and-overfit` (the sweep and the 15% tax in dollars), `trend-sleeve/000-sma200-band-overfit`, `trend-sleeve/001-sleeve-verification`, `foundation/002-relative-equity-vs-benchmark`.
