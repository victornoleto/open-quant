---
title: "Measured in reais, the 70/30 portfolio's worst drawdown is -25.7% against -31.9% in dollars and its IRR 29.6% against 23.9%; a bucket of IMA-B 5 costs 1.8 points of IRR and removes 2.5 points of drawdown per 10 points, ties with IMA-B and beats Treasuries (IEF, ZROZ) by 1.3 to 1.5 points of IRR and 9 to 13 points of drawdown, but it fails the deflated-Sharpe gate at the family's n of 3,021"
slug: brazil/000-brazilian-investor-brl
date: 2026-12-11
status: published
language: en
series: brazil
asset_class: [us-etf, letf, managed-futures, gold, brazilian-fixed-income]
topics: [currency, tax, fixed-income, core-sleeve, contributions-in-reais]
related: [portfolio/002-core-plus-m4ux, composer/001-blend4-to-m4ux, return-stacking/000-return-stacked-core]
---

# Measured in reais, the 70/30 portfolio's worst drawdown is -25.7% against -31.9% in dollars and its IRR 29.6% against 23.9%; a bucket of IMA-B 5 costs 1.8 points of IRR and removes 2.5 points of drawdown per 10 points, ties with IMA-B and beats Treasuries (IEF, ZROZ) by 1.3 to 1.5 points of IRR and 9 to 13 points of drawdown, but it fails the deflated-Sharpe gate at the family's n of 3,021

**TL;DR**

- **The exchange rate cushions the fall (H1 holds).** One account, R$ 10,000 at the start and R$ 1,000 on the first session of each month, each dollar asset bought at its dollar price times the day's PTAX, the 15% tax on the gain in reais, May 2004 to November 2026. The core alone (55 GDE / 45 RSST) has a maximum drawdown of -28.0% in reais and -47.0% in dollars (19.0 points shallower); the 70/30 account has -25.7% against -31.9% (6.2 points). The real went from 2.96 to 5.50 per dollar (2.8% a year), and the IRR in reais is higher: core IRR 21.7% in reais against 16.2% in dollars, 70/30 29.6% against 23.9%.
- **In reais the sleeve raises the return and barely touches the drawdown (H2 holds).** 70/30 against the core alone: IRR 29.6% against 21.7% (+7.9 points), Sharpe over the CDI 0.69 against 0.44, drawdown -25.7% against -28.0% (2.3 points shallower, inside the registered 3.0). On the real ETFs from 2011-02-23 the 70/30 drawdown is deeper than the core's (-28.0% against -24.7%), and on the main window the 70/30 account lost more than the core alone in the 2025 sell-off (-23% against -19%; -22% against -19% on the real ETFs).
- **Treasuries in reais do not serve (H4 holds); IMA-B 5 and IMA-B are a tie (H3 holds).** With 40% in the bucket C the drawdown is -19.0% with IMA-B 5, -19.3% with IMA-B, -18.7% with the CDI, -28.0% with IEF and -32.0% with ZROZ; the IRR is 25.4%, 25.3%, 24.7%, 24.0% and 24.1%. IMA-B 5 is within 0.10 points of IRR and 0.37 points of drawdown of the best of the others at 20% and at 40%, which is a tie with IMA-B and the CDI, not a win. IEF and ZROZ are deeper at 40% than at 20% (-25.6% to -28.0%, -28.5% to -32.0%).
- **The price of IMA-B 5 is steady (H5 holds).** From 0% to 50% of the account (the rest 70/30) the IRR falls by 1.8 points and the drawdown becomes 2.5 points shallower for every 10 points (29.6% to 20.6%; -25.7% to -13.2%). At 20% it is 25.8% and -20.7%; the Sharpe stays at 0.68 to 0.69 up to 40%.
- **Gates: 4 of 5 required pass at n = 3,021 (H6 holds, as registered).** On the F|IMA-B 5|0.2 account's return in excess of the CDI (real ETFs, 2011-2026) the deflated Sharpe fails (p = 0.461); the PBO (0.46), the walk-forward (8 of 8 windows), the bootstrap and the cost stress pass. The two non-required checks fail: the last 12 months are -1.6% and the last 3 months -5.2% against the CDI.

## Why

There is no post: this study rebuilds report 04 of the tactical-backtester (`reports/04-brazilian-investor.md`, private, read-only), which asks what the dollar portfolio looks like to someone who earns and contributes in reais, and which fixed income belongs beside it. Its answer was that in reais the portfolio falls less than in dollars and that the best fixed income for the bucket C is Brazilian and short (IMA-B 5, ETF B5P211), not Treasuries. That report was written on the previous version of the sleeve (QLD + TQQQ), before the sleeve and the core were rebuilt on the market store (composer/001, return-stacking/000), before the account was counted as a trial family (portfolio/002) and before the Brazilian series (PTAX, CDI, IPCA, IMA-B, IMA-B 5) lived in the store.

The portfolio in use is portfolio/002's account: 70% in a return-stacked core (GDE and RSST) and 30% in the M4UX sleeve of composer/001, a 5 point band and one 15% tax on the realized result. This study puts it in reais and asks four things (A to D in `meta.yaml`): does the exchange rate cushion the drawdown and does the sleeve still add return; how much sleeve, in reais and in dollars; which fixed income (IMA-B, IMA-B 5, the CDI, IEF, ZROZ) earns the bucket C; and what each 10 points of IMA-B 5 cost and remove. The bars are registered in `meta.yaml` (commit d0a1c9c) before any account was simulated.

## Data & method

- **The account** is `oq_tools.tactical.core_sleeve.simulate_account` run in reais: every dollar price (open and close of GDE, RSST, TQQQ, PSQ, ZROZ, BIL, IEF, QQQ, SPY) is multiplied by the PTAX of the session (BCB SGS 1, the last rate up to the session); the Brazilian assets (IMA-B, IMA-B 5, the CDI index) enter as they are, forward-filled onto the American sessions. A contribution of R$ 1,000 therefore buys the dollar asset at its dollar price times the day's PTAX, and the average cost and the result of each sale are in reais at the PTAX of the purchase and of the sale. That is the rule of `core.sim`'s `fx` argument (Law 14,754) and the run proves it on the sleeve alone (identity i below). The rest is portfolio/002's account: core bought at the first close, target 30% for the sleeve, band 5 points, contribution by shortfall, next open for the sleeve's orders, 5 bps a side, one 15% tax on the sum of the realized results, paid on the first session of the next year, no loss carried; plus `core_band` 5 points in every configuration (the legacy ran `core_sell = 0.05`, which keeps the bucket C on its target).
- **Series.** The core's funds, the sleeve's weights and the panels are portfolio/002's, loaded from the files of composer/001 and return-stacking/000 (nothing copied or edited; the sleeve is rebuilt, not read from a published curve). IMA-B and IMA-B 5: BCB SGS 12466/12467 to 2023-05-22 spliced by the ratio onto ANBIMA's daily index from 2023-05-19 (the two sources are identical to the last digit on 2023-05-19 and 2023-05-22; the legacy had ANBIMA weekly and interpolated). The CDI index is the product of 1 + SGS 12 / 100; the IPCA index the product of 1 + SGS 433 / 100, each month dated on the first day of the next. IEF and ZROZ come from composer/001's long panel (IEF is real from 2002-07-26). The window is 2004-05-03 (the IMA-B starts on 2004-04-30) to 2026-11-06 (the last session the sleeve's BIL and SHY share): 5,666 sessions with no missing close or open in any account column (the Brazilian series have the 2010 hole described in Caveats).
- **62 configurations** (`n_trials`), all in reais and, except P002, with the core band of 5 points: S, the sleeve from 0% to 100% with no bucket C (11); F, the sleeve at 30% and a bucket C of 10% to 40% in each of IMA-B, IMA-B 5, CDI, IEF and ZROZ (20); C, the bucket C from 10% to 100% of the account in IMA-B, IMA-B 5 or the CDI, the rest 70/30 (30); and P002, portfolio/002's own rule (no core band) at 30% (1). They enter the family `composer-catalog-decay` (2,959 + 62 = 3,021), because the sleeve was picked inside it. Not trials: the dollar lens (the same S accounts with dollar prices and dollar contributions), the 1995 window, the real-ETF accounts, the four entry dates, costs 2x and 3x, D+1, the same close, the ETF-fee copies, the crashes and the references.
- **Metrics** are of the time-weighted curve after the tax (`unit`); the IRR is the investor's in reais, liquidated at the end after the tax on the unrealized gain; the real IRR is above the IPCA (5.6% a year over the window); the Sharpe is over the CDI in reais (over CASHX in the dollar lens). The gates read the curve of the F|IMA-B 5|0.2 account's return less the CDI's (`run_gates` takes no risk-free rate and the CDI is about 10% a year).
- **Identities, all inside the registered tolerances** (`results/summary.json`, `identities`): (i) the sleeve alone run on dollar prices with `fx = PTAX` and on prices already in reais agree on the yearly taxable result (relative gap 1.9e-12) and the final equity (1.8e-15; tolerance 1e-6); the reais run starts with the dollar capital converted at the PTAX of the first order's day, since the sleeve buys at the open of the second session; (ii) S|0.3 in dollars on the long panel with portfolio/002's rule reproduces portfolio/002's published IRR (21.6%) with a gap of 0 (tolerance 1e-9); (iii) the account with the whole balance in IMA-B 5, no cost and no tax, is the index with the contributions (8.9e-16).
- Every number below is in `results/summary.json` (tables in `results/tables.md`). The run takes about 25 seconds and is deterministic.

## The exchange rate and the sleeve (H1, H2)

Main window, after the single tax, 62 accounts; the S family in reais and in dollars (full table in `results/tables.md`):

| Sleeve | IRR (R$) | Real IRR | Sharpe | Max DD (R$) | Worst year | 2008 | 2022 | IRR (US$) | Max DD (US$) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0% (core alone) | 21.7% | 15.3% | 0.44 | -28.0% | -16.2% | -22% | -17% | 16.2% | -47.0% |
| 10% | 24.6% | 18.0% | 0.54 | -24.5% | -14.2% | -12% | -15% | 19.0% | -39.7% |
| 20% | 27.0% | 20.3% | 0.62 | -25.0% | -12.3% | -3% | -13% | 21.3% | -33.0% |
| **30%** | **29.6%** | 22.8% | 0.69 | **-25.7%** | -10.1% | 8% | -10% | 23.9% | -31.9% |
| 50% | 34.5% | 27.4% | 0.79 | -29.8% | -7.9% | 32% | -8% | 28.8% | -30.7% |
| 70% | 39.6% | 32.3% | 0.86 | -34.5% | -10.0% | 60% | -6% | 34.0% | -30.9% |
| 100% | 47.0% | 39.2% | 0.91 | -44.2% | -13.6% | 107% | -3% | 41.2% | -34.9% |

- **H1 holds.** The core alone is 19.0 points shallower in reais (-28.0% against -47.0%), the 70/30 account 6.2 points (-25.7% against -31.9%). The cushion is read, not decomposed (the PTAX path inside each window was not measured; the legacy attributes it to the dollar rising in the sell-offs): in the 2008 window the core's unit curve in reais loses 22%, and the 70/30 account gains 8%. It reverses as the sleeve grows: at 100% the drawdown is -44.2% in reais against -34.9% in dollars (the legacy puts this on 2018 and 2025, when stocks and the dollar fell together; not re-checked here).
- **H2 holds, with an asterisk.** The 30% sleeve adds 7.9 points of IRR and 0.24 of Sharpe and moves the drawdown by +2.3 points (shallower). The legacy's reading, "in reais the sleeve does not reduce the drawdown", is only half repeated: it does not protect much (the drawdown is flat from 10% to 30%: -24.5%, -25.0%, -25.7%), but it is not deeper on this window. On the real ETFs from 2011 (S|0.0 and S|0.3, descriptive) it is deeper: -24.7% to -28.0%, with an IRR of 24.9% and 31.0%.
- **Entry dates (descriptive).** From 2008 the core alone has 24.1% / -26.2% and the 70/30 account 32.5% / -26.0%; from 2011, 24.9% / -24.7% and 31.0% / -28.0%; from 2015, 24.1% / -24.7% and 29.3% / -28.2%. From 1995 (the sweep alone): 20.7% / -28.6% and 28.7% / -25.8%, in dollars -47.3% and -39.9%.
- **The IRR in reais is higher than in dollars**, 5.5 points for the core and 5.7 for the 70/30 account: the real lost 2.8% a year against the dollar, which accounts for only part of the gap (the rest was not separated; the legacy adds that fixed contributions in reais bought more dollars in the early years; not separated here).

![The sleeve in reais and in dollars](assets/fig01-sleeve-brl-usd.png)

## Which fixed income in the bucket C (H3, H4)

Sleeve fixed at 30%, bucket C at 20% and 40% of the account (the rest of the core is 55 / 45 GDE and RSST); no fee on the indices, IEF and ZROZ in reais:

| Bucket C | IRR at 20% | Max DD | Worst year | 2022 | IRR at 40% | Max DD | Worst year | 2022 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| none (70/30) | 29.6% | -25.7% | -10.1% | -10% | | | | |
| IMA-B | 27.5% | -22.1% | -7.0% | -7% | 25.3% | -19.3% | -2.9% | -3% |
| **IMA-B 5** | 27.4% | -22.0% | -5.8% | -6% | 25.4% | -19.0% | -0.5% | -0% |
| CDI | 27.1% | -22.0% | -5.4% | -6% | 24.7% | -18.7% | -0.2% | -0% |
| IEF (in reais) | 26.8% | -25.6% | -11.2% | -11% | 24.0% | -28.0% | -12.6% | -12% |
| ZROZ (in reais) | 26.9% | -28.5% | -18.2% | -18% | 24.1% | -32.0% | -23.3% | -23% |

- **H3 holds, as a tie.** At 20% the IRR of IMA-B 5 is 0.10 points below IMA-B's and its drawdown 0.01 points deeper than the CDI's; at 40% it is 0.14 points above the best of the others and 0.37 points deeper than the CDI's. The registered bars (0.3 points of IRR, 1.0 point of drawdown) were written to allow ties, and that is what the data show: the three Brazilian choices are indistinguishable on IRR and drawdown, IMA-B 5 has the better Sharpe at 40% (0.79 against 0.78 and 0.76) but the CDI has the better worst year (-0.2% against IMA-B 5's -0.5% and IMA-B's -2.9%). The legacy found IMA-B 5 slightly ahead on drawdown (-23% against the CDI's -25% at 20%, -18% against -19% at 40%); here the order against the CDI is lost (see What changed).
- **H4 holds, clearly.** At 40% IEF is 8.9 points deeper than IMA-B 5 and 1.45 points lower in IRR, ZROZ 13.0 points deeper and 1.30 lower; both are deeper at 40% than at 20% (by 2.3 and 3.5 points), which means more Treasuries in reais make the portfolio worse: they add currency risk without adding return (the currency's share of the loss was not decomposed), and in the 2022 window they lose 11% to 23% while the Brazilian choices lose 0% to 7%. In the 2008 window they gain more (IEF +24%, ZROZ +31% at 20%, against IMA-B 5's +18%), the one place Treasuries help.
- **The fee is small.** Taking the ETF's expense ratio off the index (B5P211 0.20% a year, IMAB11 0.25%) moves F|IMA-B 5|0.2 from 27.4% to 27.3% and F|IMA-B 5|0.4 from 25.4% to 25.3%.

![The 20 choices](assets/fig03-fixed-income-choice.png)

## The price of IMA-B 5 (H5)

The rest stays 70/30 between the core's funds and the sleeve (63 / 27 / 10 at 10%, and so on); 0% is S|0.3:

| IMA-B 5 | Final | IRR | Real IRR | Sharpe | Max DD | Worst year |
|---|---:|---:|---:|---:|---:|---:|
| 0% | 19.1M | 29.6% | 22.8% | 0.69 | -25.7% | -10.1% |
| 10% | 14.1M | 27.6% | 20.8% | 0.68 | -23.2% | -9.6% |
| 20% | 10.7M | 25.8% | 19.1% | 0.68 | -20.7% | -7.8% |
| 30% | 8.7M | 24.4% | 17.8% | 0.69 | -18.0% | -4.0% |
| 40% | 6.3M | 22.3% | 15.8% | 0.68 | -16.3% | -3.7% |
| 50% | 4.9M | 20.6% | 14.3% | 0.69 | -13.2% | -2.1% |
| 100% | 1.1M | 10.7% | 4.9% | 0.44 | -5.4% | 2.8% |

Total contributed: R$ 10,000 and R$ 1,000 a month (R$ 280,000 contributed over the window, nominal). **H5 holds:** the IRR falls and the drawdown becomes shallower at every 10 point step to 50%; each step costs 1.80 points of IRR on average (the bar: 1.0 to 2.5) and removes 2.51 points of drawdown (the bar: at least 2.0). The legacy's were 1.6 and 3.0. The CDI and IMA-B give the same shape (`results/tables.md`); at 100% the CDI account earns 9.5% and IMA-B 5 10.7%.

![The bucket C](assets/fig02-bucket-c.png)

## References and the account against the alternatives

- In reais, same contribution and tax: 100% CDI 9.5% a year, 100% IMA-B 10.5% with a drawdown of -14.2%, 100% IMA-B 5 10.7% with -5.4%, QQQ alone 21.3% with -46.7%, SPY alone 17.2% with -50.4%. (The Sharpe of the CDI account over the CDI is not meaningful; the CDI figure is after the hole in the store's CDI series was fixed, see Caveats.)
- F|IMA-B 5|0.2 (20% IMA-B 5, 50 / 30 / 20) ends at 15.3 times the 100% CDI account (relative equity, main window) and is ahead of it in 96.0% of the 5-year holding windows (the relative drawdown is -45.0%, the low 0.59 on 2008-08-04). Against the 70/30 account it ends at 0.76 (-1.2 points a year) and is ahead in 20.5% of the 5-year windows: the bucket buys safety and costs return.
- Portfolio/002's own rule (no core band) at 30% gives 29.5% / -26.0% and 1.7M of tax; the core band of this study gives 29.6% / -25.7% and 2.1M.

![Value of one real after tax](assets/fig04-curves.png)

![Telltale](assets/fig05-telltale.png)

## Robustness (H6)

- **Gates** on the F|IMA-B 5|0.2 account's excess over the CDI, real ETFs 2011-02-23 to 2026-11-06, the family's n of 3,021 (n of the program 138,471,314): PBO 0.46 (62 configurations; passes), walk-forward 8 of 8 windows positive (passes), bootstrap and cost stress pass; the deflated Sharpe fails (p = 0.461 at the family's n; 0.096 even at this study's own n = 62, descriptive). The out-of-sample block (last 12 months, -1.6% against the CDI) and the forward stress (last 3 months, -5.2%) are not required and fail. H6 predicted the DSR failure, as in portfolio/002.
- **Costs and delay.** At 2x and 3x the cost the 70/30 account falls from 29.6% to 28.9% and 28.1% (drawdown -26.1%, -26.3%), F|IMA-B 5|0.2 from 27.4% to 26.7% and 26.0%. One more session of delay costs 4.0 points on the 70/30 account (25.6%, drawdown -30.5%) and 3.7 on F|IMA-B 5|0.2 (23.7%, -25.5%). The same close is within 0.01 points of the base on S|0.3 (29.61% against 29.60%): the long panel has no opens, so this case says little about the real fills and was not run on the real panel. The core alone has no sleeve order, so no case moves it.
- **ETF fee.** B5P211 (0.20%) and IMAB11 (0.25%) taken off the index cost 0.04 to 0.11 points of IRR (see above).
- **Crashes** (the unit curve over each S&P 500 peak-to-trough window): the core alone -22% / -23% / -17% / -19% (2008, covid, 2022, 2025); 70/30 +8% / -11% / -10% / -23%; F|IMA-B 5|0.2 +18% / -8% / -6% / -19%.

## Hypotheses

| | Hypothesis | Measured | Verdict |
|---|---|---|---|
| H1 | Drawdown in reais shallower than in dollars by 10 points (core alone) and more than 0 (70/30) | 19.0 and 6.2 points | holds |
| H2 | 70/30 against core alone in reais: IRR +3.0 points, drawdown within 3.0 points | +7.9 points; +2.3 points | holds |
| H3 | IMA-B 5 within 0.3 points of the best IRR and 1.0 point of the shallowest drawdown at 20% and 40% | -0.10 and +0.14 points; -0.01 and -0.37 points | holds (a tie) |
| H4 | IEF and ZROZ at 40%: drawdown 5 points deeper, IRR 0.5 points lower, deeper than at 20% | IEF 8.9 / 1.45 / yes; ZROZ 13.0 / 1.30 / yes | holds |
| H5 | IMA-B 5 from 0% to 50%: IRR falling, drawdown shallowing, 1.0 to 2.5 points a step, at least 2.0 removed | 1.80 and 2.51 points, all steps | holds |
| H6 | Fewer than 5 of 5 required gates at n = 3,021 | 4 of 5 (the deflated Sharpe fails) | holds |

## What changed vs the original

The original is report 04 of the tactical-backtester (there is no post). Its numbers are for parity only (`results/parity.csv`, 145 rows: the report's tables 1 to 3, the references, the 1995 window and the context).

| | Report 04 | Rebuilt | Why |
|---|---|---|---|
| 70/30, after tax: IRR / drawdown | 27.7% / -29% | 29.6% / -25.7% | The sleeve is composer/001's M4UX as it stands (the report's tables are from the previous QLD + TQQQ version, its own note says up to 0.3 points; the legacy CSVs, already on the current version, give 27.5% / -28.9% for the 30% sleeve, so the version note explains at most 0.3 points); the 2.1 points of IRR and 3.2 of drawdown that remain are in the sleeve and were not isolated (the core alone reproduces the legacy drawdown to the eighth decimal) |
| Core alone: IRR / drawdown in reais; in dollars | 21.3% / -28%; 15.8% / -47% | 21.7% / -28.0%; 16.2% / -47.0% | Same core: the drawdown agrees to the eighth decimal; the 0.4 points of IRR were not isolated |
| Sleeve sweep, IRR | 23.6% (10%) to 41.8% (100%) | 24.6% to 47.0% | The gap grows with the share (+0.4 points at 0%, +1.0 at 10%, +5.2 at 100%): the gap is in the sleeve and was not isolated (the legacy CSV gives 41.0% at 100%) |
| IMA-B 5 at 20% / 40% (sleeve 30%) | 25.8% and -23% / 24.0% and -18% | 27.4% and -22.0% / 25.4% and -19.0% | Not isolated. The order against the CDI changed: the report has IMA-B 5 the shallowest at 40% (-18% against the CDI's -19%) and the CDI deeper at 20% (-25% against -23%); here the CDI is the shallowest at 40% (-18.7% against -19.0%) and the two tie at 20% (-22.0%), so the report's headline "IMA-B 5 is the best" becomes a tie |
| IEF at 40%; ZROZ at 40% | 22.5% and -28%; 22.6% and -32% | 24.0% and -28.0%; 24.1% and -32.0% | Same drawdowns, IRR +1.5 points |
| IMA-B 5 from 0% to 100% | 27.7% to 10.8%, -29% to -5% | 29.6% to 10.7%, -25.7% to -5.4% | The 100% row agrees to 0.1 point; the gap is the sleeve |
| 100% CDI; QQQ; SPY alone | 9.5%; 21.3% / -47%; 16.9% / -51% | 9.5%; 21.3% / -46.7%; 17.2% / -50.4% | The CDI agrees (9.46%) only after the hole in the store's CDI series was fixed; the first run had 9.1% (see Caveats) |
| 1995 window, 70/30 | 28.0% / -29% | 28.7% / -25.8% | As above |
| Dollar and IPCA over the window | 2.96 to 5.54 (2.8% a year); 5.5% | 2.96 to 5.50 (2.8%); 5.6% | The window ends on 2026-11-06 here |
| IMA after May 2023 | ANBIMA weekly, interpolated | ANBIMA daily (895 points per index) | The store has the daily series since the data task |
| Tax in reais | PTAX on each price | the same, proven equal to `core.sim`'s `fx` (identity i) | Now a tested identity |
| Configurations counted | none | 62, in the family `composer-catalog-decay` (n = 3,021) | portfolio/002's method; the gates deflate by it |
| Gates, costs 2x and 3x, D+1, same close, entry dates | none | all, in reais | Added by the procedure |
| Sleeve and drawdown in reais (H2) | the 30% sleeve does not reduce the drawdown (-29% against -28%) | it reduces it (-25.7% against -28.0%), but is deeper on the real ETFs from 2011 (-28.0% against -24.7%) | The legacy's reading is not reproduced on the main window |
| Unlike the report | the three tables stood alone | the hypotheses were registered with bars before the run | |

## Conclusion / what I'd run

For someone who contributes in reais, the dollar portfolio looks better than it does to a dollar investor in drawdown and in nominal IRR: the exchange rate cushions the drawdown (-25.7% in reais against -31.9% for the 70/30 account) and fixed contributions earned 5 to 6 points more than the same contributions in dollars. It does not look better in return per unit of risk over the local cash: the Sharpe over the CDI is 0.69 for the 70/30 account (0.44 for the core) against 0.97 (0.72) over CASHX in dollars, because the CDI paid far more than the dollar's cash. Both readings come from one 22-year window in which the real lost about 2.8% a year; a window with a rising real would be expected to reverse the sign of the cushion and the extra return (not tested). The sleeve adds return in reais and, on the real ETFs since 2011, no protection.

For the bucket C the choice is between IMA-B 5, IMA-B and the CDI, and the data do not separate them on IRR and drawdown; Treasuries are worse on both and should not be held in reais as a drawdown fix. If a bucket is wanted, I would hold IMA-B 5 through B5P211 at 10% to 20% of the account (the only tie-break against IMA-B and the CDI is a small Sharpe edge, 0.72 against 0.71 at 20% and 0.79 against 0.76 at 40%; the CDI is the simpler alternative and in this window is no worse on drawdown or worst year): the price is 1.8 points of IRR per 10 points, the drawdown of the 56 / 24 / 20 account (C|IMA-B 5|0.2) falls from -25.7% to -20.7% and its worst year from -10.1% to -7.8%; and the 50 / 30 / 20 account (F|IMA-B 5|0.2) is ahead of a 100% CDI account in 96% of 5-year windows (an account against an account, not the bucket against a CDI bucket). That reading rests on the history of the IMA-B 5 index, which has no fee and no premium or discount; the gates on the excess over the CDI do not pass (the deflated Sharpe fails at the family's n, and the last 12 months are behind the CDI), so the bucket is a risk choice, not an edge. The funds of the account and B5P211 have the due diligence below. The study stays a draft until the validation round.

## Fund due diligence (Rule 6)

B5P211 is the one fund this study adds; it was read on 2026-12-11. The other six are the same funds as portfolio/002, whose due diligence was read on 2026-12-10 and is repeated here with its sources.

| Fund | Role | Expense ratio | Net assets | Source | Risks and notes |
|---|---|---|---|---|---|
| B5P211 | the IMA-B 5 bucket C | 0.20% a year (total and primary) | R$ 4,895.62M, 48,384 holders, average daily volume R$ 33.78M | [ETFs Brasil, B5P211](https://etfsbrasil.com.br/etfs/b5p211), read 2026-12-11 (the Status Invest page returned 403; its 0.20% appeared in a search snippet only) | Itau Asset ETF launched 2020-11-16 that tracks the ANBIMA IMA-B 5 P2, a close relative of the IMA-B 5 used here, not the same index; Brazilian sovereign inflation-linked bonds up to 5 years; may trade at a premium or discount; the 15% tax is paid on sale and is not offset against foreign gains; no notice of closure found |
| GDE | 55% of the core | 0.20% net | US$357.8M on 2026-12-09 | [WisdomTree GDE page](https://www.wisdomtree.com/investments/etfs/capital-efficient/gde), read 2026-12-10 | US-listed gold futures and US large-cap equities on the same dollar, through a subsidiary; leverage and reliance on quantitative models; live only since 2022-03-17; no notice of closure |
| RSST | 45% of the core | 0.99% net and gross | US$531.9M on 2026-12-08 | [Return Stacked ETFs](https://returnstackedetfs.com/), read 2026-12-10 | 1 USD of US large-cap equity plus 1 USD of a trend-following managed-futures overlay per 1 USD; live only since 2023-09-06; no notice of closure |
| TQQQ | 3x leg of the sleeve | 0.94% gross, 0.78% net; the waiver was to run through 2026-09-30, so the net figure is unconfirmed | US$29.87B | [ProShares TQQQ page](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq), read 2026-12-10 | 3x the daily Nasdaq-100 return; other holding periods differ materially; swaps and futures; no notice of closure |
| PSQ | the -1x hedge | 0.96% gross, 0.95% net (waiver through 2027-09-30) | US$603.1M | [ProShares PSQ page](https://www.proshares.com/our-etfs/leveraged-and-inverse/psq), read 2026-12-10 | -1x the daily Nasdaq-100 return; the smallest of the six, check liquidity before sizing; no notice of closure |
| ZROZ | the long defense of the sleeve | 0.15% net | about US$1.91B (quote page, 2026-12-08) | [Yahoo Finance ZROZ](https://finance.yahoo.com/quote/ZROZ/), read 2026-12-10 | long zero-coupon Treasury STRIPS: very long duration; in reais it also carries the exchange rate; no notice of closure found |
| BIL | the cash leg of the sleeve | 0.1352% gross | US$52.51B on 2026-12-08 | [SPDR BIL page](https://www.ssga.com/us/en/individual/etfs/spdr-bloomberg-1-3-month-t-bill-etf-bil), read 2026-12-10 | tracks the Bloomberg 1-3 Month U.S. Treasury Bill Index; no notice of closure |

## Caveats

- **One window, one currency path.** 2004-2026 is a period of a weaker real; the cushion and the extra IRR in reais are the exchange rate's, not a property of the portfolio. Contributions are nominal (R$ 1,000 in 2004 is worth about R$ 3,400 today).
- **Currency cost left out.** IOF and the remittance spread (the legacy's figure is about 1% to 2% today; not measured here) are not in the account, neither on the contributions nor on the transfers; this slightly favors the portfolios with more dollars and the rules with more transfers. The PTAX used is the sell rate of the day.
- **One tax on the sum.** In practice the Brazilian fixed-income ETF pays 15% on sale and does not offset against foreign gains; the account taxes both together and carries no loss.
- **Indices, not ETFs.** IMA-B, IMA-B 5 and the CDI enter gross. B5P211 charges 0.20% and tracks the IMA-B 5 P2; the fee copies cost 0.04 to 0.11 points of IRR. IMAB11 (IMA-B, 0.25%) and IEF are historical series only: no due diligence was done for them, and neither is recommended. QQQ and SPY are references only.
- **Mostly simulated history.** The real GDE and RSST exist since 2022 and 2023, and the leveraged and inverse funds since 2010 and 2006; before that the core and the sleeve are constructed series, and the long panel's sleeve fills at the signal day's close (optimistic). The real-ETF panel (2011) is the honest reading. The sleeve is rebuilt on the current files; had it failed to load, portfolio/002's published curve would have stood in.
- **The sleeve was selected** inside a search of thousands of configurations (the family's deflated Sharpe fails), and its rule trees are a third party's private content: `results/` holds this study's statistics only, and the sleeve is "the M4UX of composer/001".
- **A hole in the CDI series was found and fixed after the first report.** The validation round found that the store's CDI (BCB SGS 12) had no data from 1996-01-01 to 2005-12-31 (a transient failure of one 10-year download, swallowed by the provider), so the CDI index stood still from 2004-05 to 2006-01. The series was re-synced (10,200 rows), the provider now raises on any failure but a 404 (commit 4d28d58), the run stops on any hole of more than 10 days in the Brazilian series of the window (the BCB's IMA-B and IMA-B 5 have a 5-session hole on 2010-08-02 to 08-06, 10 calendar days, which the limit lets through; the week enters whole on 2010-08-09, -0.19% for the IMA-B 5, a negligible effect), and every number was re-run: the verdicts H1 to H6 are unchanged; the 100% CDI IRR moved from 9.1% to 9.5% and the Sharpe ratios over the CDI fell by 0.05 to 0.06 on the S accounts (the 70/30 account's from 0.74 to 0.69, the core's from 0.50 to 0.44), by 0.19 and 0.44 on the 100% IMA-B and 100% IMA-B 5 accounts, and rose by 0.03 on the 100% CDI one. The `datasets.series_dates` of `meta.yaml` (registered before the run) still shows the CDI's 7,688 rows of the broken series.
- **Power.** The registered power of the gates is 0.0 (`oq_tools.validation.power` at the family's n), so H6, which predicts a failure, was close to guaranteed.
- **Calendar.** The accounts trade on American sessions; the Brazilian series (IMA, CDI, PTAX) are forward-filled onto them, so a Brazilian holiday's return is booked on the next American session and an American holiday repeats the last Brazilian value.
- **Identity i** starts the reais run with the dollar capital converted at the PTAX of the day of the first order (the open of the second session, 2004-05-04), since that is when the money is invested; `meta.yaml` wrote it as "the first rate". With the first session's rate the gap is 0.43% (PTAX 2.9696 on 2004-05-04 against 2.9569 on 2004-05-03, read from the store), which is the exchange-rate move between the two days, not a difference of rule.
- **Not tested:** IMA-B 5+, Tesouro IPCA+, a rising-real window, IOF.

## Reproduce

```bash
uv run python studies/brazil/000-brazilian-investor-brl/src/run.py   # about 25 seconds under systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0; writes results/ and assets/
uv run python studies/brazil/000-brazilian-investor-brl/src/run.py --tables   # results/tables.md from results/summary.json, with no run
uv run pytest studies/brazil/000-brazilian-investor-brl/tests
```

The run needs the private provider in the store (the sleeve's trees, read by composer/001's code) and the Brazilian series (BCB SGS 1, 12, 433, 12466, 12467 and ANBIMA IMA-B and IMA-B 5); it is deterministic (seed 0).

## References

- Studies this one joins: **portfolio/002** (the account), **composer/001** (the sleeve) and **return-stacking/000** (the core).
- The repository's `oq_tools.tactical.core_sleeve`, `oq_tools.core.sim` (`fx`) and `oq_tools.validation`; Law 14,754/2023 (tax on foreign gains).
- Report 04 of the tactical-backtester (private, read-only), for the numbers in "What changed".
- ANBIMA, IMA index family; Central Bank of Brazil, series SGS 1, 12, 433, 12466 and 12467; the B5P211 page on ETFs Brasil.
