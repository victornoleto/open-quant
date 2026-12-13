---
title: "Half in Brazilian inflation-linked bonds matched the S&P 500 in reais from 1996 (8.6% against 8.8% real a year) with half the volatility, but it lost 82% of the ten-year races that started from 2006 and, with monthly deposits, ended with 21% less"
slug: brazil/005-brazil-fixed-income-static
date: 2026-12-13
status: published
language: en
origin_post: none
series: brazil
asset_class: [us-etf, brazilian-fixed-income]
topics: [fixed-income, currency, rolling-windows, tax]
related: [brazil/000-brazilian-investor-brl, brazil/002-us-vs-ewz]
---

# Half in Brazilian inflation-linked bonds matched the S&P 500 in reais from 1996, but the result belongs to its start date

**TL;DR**

- **The headline of the original study reproduces (H1 and H2 hold), for a lump sum started in 1996.** From 1996-05 to 2026-10, after the 15% tax, 50% IMA-B 5 + 50% S&P 500 grew 8.64% a year above inflation against 8.82% for 100% S&P 500 and 8.01% for 100% IMA-B 5, with 10.7% of volatility against 21.1% and a maximum drawdown, in nominal reais, of -13.3% against -47.4% (-21.3% against -61.8% after inflation). The bond index is a proxy for the first 89 months, 68 of them CDI at 15.5% real a year; from 2004-01, with no proxy month, the 50/50 trails by 0.28 points a year (6.28% against 6.55%), still inside the H2 bar.
- **It depends on when you start (H4, H5, H6 hold).** The 50/50 ends ahead in 56.3% of all ten-year windows, but in 100% of those starting up to 2005 and 17.6% of those starting from 2006. Without the months where the bond index is a proxy (starts from 2003-10) it wins 31.6%. From 2010 the S&P made 13.75% a year and the 50/50 9.15%. The real Selic of the 12 months before the start explains half of the spread (R² 0.51).
- **The risk part is mostly robust (H3 fails, narrowly).** Volatility is half in the main window and every start year. The nominal drawdown is under 0.30 times the S&P's in three of the four, and 0.46 times from 2010 (-12.2% against -26.5%), above the registered 0.40. In the three earlier starts, part of the smaller fall is the real losing value in crises: with the real exchange rate locked, the ratio is 0.42 to 0.43 in all four.
- **With monthly deposits the answer flips.** R$ 1,000 a month (indexed by the IPCA) ended with R$ 1.35 million of 1996 reais in the 50/50 and R$ 1.72 million in the S&P alone (real internal rate of return 7.5% against 8.8% a year).
- **Part of the S&P's return was the real.** With the real exchange rate locked at its 1996 value, the S&P falls from 8.82% to 6.42% a year and the 50/50 (7.34%) comes out ahead (H7 holds). The 50/50's excess over the S&P is noise or worse: it passes 1 of the 5 required gates (H8 holds).

## Why

A private backtest (the "original study", life-cycle project) reported that for a Brazilian with global equity, 50% Brazilian fixed income plus 50% S&P 500 returned about as much as 100% S&P 500 with half the volatility and about a quarter of the drawdown. Its own review found that the return half of that sentence depends on the start date. The question here: **should a Brazilian investor who holds global equity always hold Brazilian fixed income?**

It was rebuilt on the market store with the repository's engine, a trading cost, start years, the real rate at the start, the exchange rate separated out, and gates. There is no post behind it (`origin_post: none`). The original results had been seen before the bars were written, so H1 to H5 are a **confirmation**, not an independent test; the `honesty` field of `meta.yaml` lists every number seen. H6 and H7 were priors the original study never measured.

## Data & method

- **Grid (the honest n is 115).** Four Brazilian fixed income series (Selic, IMA-B 5, IMA-B, IMA-B 5+) with three equity series (S&P 500, world, Nasdaq 100), from 0% to 100% equity in steps of 10 points, duplicates counted once. IMA-B 5, IMA-B and IMA-B 5+ are ANBIMA's inflation-linked government bond indices (up to 5 years, all, above 5 years).
- **Everything in reais.** A dollar asset is its dollar level times the month-end PTAX. Dividends of US assets are net of 30% withholding. Index sources pay the fee of the real fund (LFTS11 0.15%, B5P211 0.20%, IMAB11 and IB5M11 0.25%, IVV 0.03%).
- **One account.** Monthly steps on `oq_tools.core.sim`: constant targets, a trade only when a weight drifts more than 5 points, 5 bps of cost on each order, 15% tax on the realized gain of the year with losses carried forward (Law 14,754), and the unrealized gain charged at the end. The lump sum is R$ 10,000. The contribution account deposits R$ 1,000 × IPCA at the start of each month and buys what is below target without selling (`contribution_mode="shortfall"`, added to the engine for this study).
- **Real returns** are after tax, deflated by the IPCA. Volatility and Sharpe are monthly × √12. Drawdowns are on month ends and in nominal reais (the registered H3 measure) unless marked "after inflation".
- **Proxy months.** ANBIMA's indices do not reach 1996. The table shows what stands in. Every table below that uses a proxy says so.

| Series | Proxy months (from 1996-05) | Stand-in |
|---|---:|---|
| IMA-B 5, IMA-B, IMA-B 5+ | 89 of 366, to 2003-09 | CDI for 68 months (to 2001-12), then IMA-C (21 months) |
| Selic (IMA-S) | 68, to 2001-12 | compounded daily Selic |
| World (VT) | 146, to 2008-06 | 50/50 VTSMX + VGTSX |
| Nasdaq 100 | 35, to 1999-03 | ^NDX price plus a 0.3% dividend |
| S&P 500 | none | |

The CDI months are not a small detail: the stand-in grew 15.5% a year above inflation with almost no volatility, which is not how an inflation-linked index behaves. The CDI runs to 2001-12 because the first IMA-C return is in 2002-01.

## The headline, rebuilt

![Real wealth of the three portfolios](assets/fig01-real-wealth.png)

| 1996-05 to 2026-10, lump sum (IMA-B 5 is proxy for 89 months) | 100% IMA-B 5 † | 50/50 † | 100% S&P 500 |
|---|---:|---:|---:|
| Real growth a year, after tax | 8.01% | 8.64% | 8.82% |
| Volatility | 3.6% | 10.7% | 21.1% |
| Maximum drawdown, nominal reais | -1.8% | -13.3% | -47.4% |
| Maximum drawdown, after inflation | -7.2% | -21.3% | -61.8% |
| Sharpe over the CDI | 0.39 | 0.21 | 0.19 |

† uses proxy months.

![Drawdown after inflation](assets/fig07-drawdowns.png)

Against 100% S&P, the 50/50 finished at 0.92 of its wealth, was ahead in 69% of the months after the first year, and the ratio between the two fell as much as 58.7% from its peak. The jump visible in the first figure is the devaluation of January 1999, when the unhedged S&P leapt in reais.

## The grid

![Real growth by equity weight](assets/fig02-grid.png)

Real growth a year, after tax, 1996-05 to 2026-10. Every column but "100% equity" holds a fixed income series with proxy months (†), and so do the world and Nasdaq rows.

| Fixed income + equity | 100% fixed income | 50% equity | 100% equity |
|---|---:|---:|---:|
| Selic + S&P † | 6.69% | 8.00% | 8.82% |
| IMA-B 5 + S&P † | 8.01% | 8.64% | 8.82% |
| IMA-B + S&P † | 8.35% | 8.87% | 8.82% |
| IMA-B 5+ + S&P † | 8.79% | 9.08% | 8.82% |
| IMA-B 5 + world † | 8.01% | 7.44% | 6.59% |
| IMA-B 5 + Nasdaq 100 † | 8.01% | 10.82% | 12.53% |

The answer depends on which equity you hold. Next to the world fund, which lagged in this window, the Brazilian bonds raised the return and lowered the risk. Next to the Nasdaq 100 they cost 1.7 points a year. Longer bonds (IMA-B 5+) returned more than short ones with a deeper drawdown (-19.8% in the 50/50 against -13.3% nominal; -25.8% against -21.3% after inflation). Nothing here was chosen from the grid: the headline pair was fixed before the run.

## The start of the window

![Ten-year advantage by start month](assets/fig03-advantage-by-start.png)

Share of windows in which IMA-B 5 + S&P 50/50 ends above 100% S&P. Each window is its own account. Windows starting before 2003-10 use proxy months (†); the world row also uses the VT stand-in up to 2008-06.

| Length | 3 years | 5 years | 10 years | 15 years | 20 years |
|---|---:|---:|---:|---:|---:|
| Windows † | 331 | 307 | 247 | 187 | 127 |
| IMA-B 5 + S&P | 43.2% | 43.0% | 56.3% | 58.3% | 77.2% |
| IMA-B 5 + world (against 100% world) | 53.2% | 50.2% | 58.7% | 69.0% | 92.1% |
| IMA-B 5 + Nasdaq 100 (against 100% Nasdaq) | 42.0% | 44.0% | 43.7% | 50.3% | 46.5% |

![Share of windows above 100% S&P by equity weight](assets/fig05-share-by-weight.png)

The weight barely changes who wins: from 0% to 80% S&P the share moves by less than 5 points at every length. The length matters more, and the start matters most:

| Ten-year windows, 50/50 against S&P | Windows | Share above the S&P |
|---|---:|---:|
| Starting 1996-05 to 2005-12 † | 116 | 100% |
| Starting 2006-01 to 2016-11 | 131 | 17.6% |
| Starting from 2003-10 (no proxy month) | 158 | 31.6% |

The last row was added after the first run (no bar): among windows with real index data only, the median 50/50 trailed the S&P by 3.7 points a year. The 56.3% of H4 leans on the proxy years.

By start month, to 2026-10 († where the window has proxy months):

| Start | 100% S&P | 50/50 | 100% IMA-B 5 | 50/50 drawdown / S&P drawdown, nominal | Real Selic, 12 months before |
|---|---:|---:|---:|---:|---:|
| 1996-05 † | 8.82% | 8.64% | 8.01% | -13.3% / -47.4% | 21.3% |
| 2000-01 † | 5.16% | 6.06% | 6.62% | -12.6% / -47.4% | 15.3% |
| 2004-01 | 6.55% | 6.28% | 5.49% | -12.2% / -47.4% | 12.8% |
| 2008-07 | 12.03% | 8.55% | 4.68% | -12.2% / -26.5% | 4.9% |
| 2010-01 | 13.75% | 9.15% | 4.21% | -12.2% / -26.5% | 5.4% |
| 2016-01 | 10.59% | 7.54% | 4.02% | -12.0% / -26.5% | 2.3% |

H5 holds: the share is at least 90% for starts up to 2005 (100%), at most 30% after (17.6%), and from 2010 the S&P is 4.6 points a year ahead (bar: 2.0). H3 fails on one cell: from 2010 the S&P's own drawdown was shallow, so the 50/50's -12.2% is 0.46 of it (bar 0.40). Volatility was 0.49 to 0.51 of the S&P's in all four start years. After inflation (not the registered measure) the drawdown ratios are 0.34, 0.33, 0.34 and 0.55 for the starts of 1996-05, 2000-01, 2004-01 and 2010-01.

## The real rate at the start

![Advantage against the real rate](assets/fig04-advantage-vs-real-rate.png)

A straight line of (50/50 minus S&P, a year) on the real Selic of the 12 months before the start, over the ten-year windows (†): slope 0.60, R² 0.51 (H6 holds; bar: positive slope, R² at least 0.30). With the real Selic of the first year instead (not knowable at the start) the R² is 0.37. It is similar for the other fixed income series (R² 0.49 to 0.51).

| Real Selic before the start † | Windows | 50/50 ahead |
|---|---:|---:|
| below 4% | 56 | 5% |
| 4% to 7% | 54 | 9% |
| 7% to 10% | 46 | 87% |
| 10% and above | 91 | 100% |

Read this as a description, not a forecasting rule. The 247 windows overlap and hold about 3 independent decades. High real rates and early starts are largely the same dates, many of them in the proxy years, so the fit cannot tell the rate apart from the period.

## The currency

![Real growth under three views of the currency](assets/fig06-currency.png)

The real went from 0.99 to 5.42 per dollar (5.7% a year), 2.3% a year more than the gap between Brazilian and US inflation explains. Two other views of the same accounts:

- **Dollars** (the same reais account divided by the PTAX, deflated by US CPI). It cannot change who wins: both accounts are divided by the same factor, so their ratio is the same in both currencies by construction. The S&P made 6.41% and the 50/50 6.23%. In dollars 100% IMA-B 5 is not a calm asset: its drawdown is -42.7%.
- **Real exchange rate locked** at its value when the window starts (a new simulation in which the PTAX moves only with the two inflations). This one removes the depreciation.

| Real growth a year (S&P / 50/50) | actual PTAX | locked real rate |
|---|---:|---:|
| from 1996-05 † | 8.82% / 8.64% | 6.42% / 7.34% |
| from 2000-01 † | 5.16% / 6.06% | 4.29% / 5.64% |
| from 2004-01 | 6.55% / 6.28% | 6.58% / 6.25% |
| from 2010-01 | 13.75% / 9.15% | 9.52% / 6.99% |

The lock also changes the risk. The 50/50's nominal drawdown from 1996 goes from -13.3% to -20.8% while the S&P's stays near -48%, and the ratio between them is 0.42 to 0.43 in all four starts, above the 0.40 of H3 (not the registered measure). Volatility stays about half: 0.52 to 0.53 of the S&P's.

H7 holds: from 1996 the S&P loses 2.4 points a year (bar: 1.0) and the 50/50 is ahead. The currency does not explain the start-date effect: with the rate locked, from 2010 the S&P is still 2.5 points ahead, and the share of ten-year windows the 50/50 wins barely moves (58.7% against 56.3%).

## Contributions

R$ 1,000 at the start of each month, indexed by the IPCA (R$ 366,000 of 1996 reais invested), 1996-05 to 2026-10 (†).

| | 100% IMA-B 5 † | 50/50 † | 100% S&P 500 |
|---|---:|---:|---:|
| Final wealth, after tax (1996 reais) | R$ 1,039,247 | R$ 1,353,247 | R$ 1,715,592 |
| Real internal rate of return | 6.1% | 7.5% | 8.8% |

A likely reason, not tested: much of a contributor's money was invested only for the later years, and those belonged to the S&P. The same holds for the Selic, IMA-B and IMA-B 5+ pairs with the S&P (all end below 100% S&P, `results/grid.csv`). The original study's numbers say the same (R$ 1.34 million against R$ 1.72 million).

## Robustness

**Costs and delay** (50/50 against 100% S&P; D+1 means the band trade decided at a month end executes at the next):

| | gap in real growth | ten-year windows won | 50/50 volatility | 50/50 drawdown, nominal |
|---|---:|---:|---:|---:|
| base † | -0.19 pts | 56.3% | 10.7% | -13.3% |
| costs × 2 † | -0.19 pts | 56.3% | 10.7% | -13.4% |
| costs × 3 † | -0.19 pts | 56.3% | 10.7% | -13.4% |
| D+1 † | -0.14 pts | 56.3% | 10.8% | -12.3% |

H2 and H4 hold in every variant. The account trades in 22 months out of 366, so costs do not matter.

**Gates** on the monthly excess of the 50/50 over 100% S&P, 1996-05 to 2026-10 † (family n = 115). The excess lost 2.3% a year (Sharpe -0.16, monthly × √12).

| Gate | Result |
|---|---|
| PBO below 0.5 | pass (0.00) |
| Deflated Sharpe, p below 0.05 | fail (p = 1.00) |
| Walk-forward, 6 of 8 windows positive | fail (3 of 8) |
| Bootstrap lower bound above zero | fail |
| Sharpe positive at 2× and 3× costs | fail |
| Last 12 and 3 months (monitoring) | fail, fail |

H8 holds (at most 4 of 5; it passes 1). With a negative excess this was close to certain: the gates test whether the 50/50 *adds* return to the S&P, and it does not. They say nothing against holding bonds for the lower risk. The registered power of the gates for this design is 0.0.

**Parity and identities.** A one-asset account with no cost and no tax equals its index (2e-16); the D+1 iteration with no delay equals the engine's band exactly.

## What changed vs the original study

| Main window, lump sum | original | rebuilt, no cost | rebuilt, 5 bps |
|---|---:|---:|---:|
| 100% IMA-B 5: growth / vol / drawdown † | 8.02% / 3.57% / -1.85% | 8.02% / 3.57% / -1.85% | 8.01% / 3.57% / -1.85% |
| 100% S&P 500 | 8.82% / 21.06% / -47.39% | 8.82% / 21.06% / -47.39% | 8.82% / 21.06% / -47.39% |
| 50/50 IMA-B 5 + S&P † | 8.62% / 10.38% / -13.35% | 8.64% / 10.70% / -13.32% | 8.64% / 10.70% / -13.33% |
| 50/50 Selic + S&P † | 8.02% / 10.38% / -14.58% | 8.01% / 10.68% / -14.01% | 8.00% / 10.68% / -14.03% |
| 50/50 IMA-B 5 + world † | 7.44% / 9.77% / -15.30% | 7.44% / 9.99% / -14.99% | 7.44% / 9.99% / -15.01% |

- **Volatility of the mixes (about 0.3 points higher).** Without any tax the two engines give the same volatility for the 50/50 (10.61%) and the single assets match to the digit. The difference is when the tax is paid: the original takes it in the month of the sale, the rebuild in January of the next year, as Law 14,754 does. In January 1999 the original nets the tax against a large gain; here it falls on a later month.
- **Trading cost** is new and worth about 0.01 points a year.
- **Ten-year share:** 56.3% in both (the original used an annual rebalance, the rebuild the band); 3, 5, 15 and 20 years moved by 1 point or less.
- **The start table.** 100% S&P and 100% IMA-B 5 match the original review within 0.1 points at all five of its starts. The 50/50 differs by up to 0.3 points (8.63% against 8.6% from 1996-07, 6.06% against 6.2% from 2000-01, 6.51% against 6.6% from 2003-10, 9.15% against 9.3% from 2010-01, 7.54% against 7.8% from 2016-01); the review used a yearly rebalance.
- **Added:** the grid's n, the start years, the no-proxy windows, the real rate at the start measured before the window (the review used the first year after), the currency split, D+1, the gates. Not ported: the Monte Carlo and IRF-M.

**The reference site's table.** The original study could not reproduce the 50/50 row of the site it mirrors (2004-02 to 2026-01, gross, full dividends). Rebuilt here, the two assets alone are close to the page (accumulated 11.52 against 11.50 for IMA-B 5 and 15.62 against 15.59 for the S&P), and the 50/50 is not under the usual rules:

| Rebalance | never | monthly | quarterly | half-yearly | yearly | December | band | August | page |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Accumulated | 13.57 | 14.63 | 14.57 | 14.72 | 15.32 | 15.58 | 15.19 | 15.62 | 15.62 |

A yearly rebalance in August lands within 0.0004 of the page. It is a **candidate, not an explanation**: it was the best of 33 rules tried (every calendar month, and the window shifted a month each way), both assets alone already sit 0.02 above the page, and the August account's volatility and drawdown (7.97%, -10.8%) do not match the page's (8.42%, -12.6%). The gap stays open. The page's annual growth also implies about 21.6 years for its accumulated figures, in all three rows, against 22 in calendar months, which suggests a daily calendar; only monthly rules were tried.

## Conclusion / what I'd run

**No, not "always", and not for return.** Hold Brazilian fixed income next to global equity if you want a much smaller fall, and accept that it may cost return. Over 1996-2026 the price was 0.2 points a year for half the volatility. Without the proxy years, the median ten-year window trailed by 3.7 points a year. A contributor paid it in full: 21% less wealth.

If I held a sleeve, it would be IMA-B 5 through B5P211, the short inflation-linked index, for its small drawdown (-1.8% in nominal reais, -7.2% after inflation). The longer bonds (IMA-B 5+) added 0.4 points a year to the 50/50, with a drawdown of -19.8% instead of -13.3%. Size it by the drawdown you can stand, not by the 1996 return. I would not set it from the real rate on the strength of the fit above; this study does not test that as a rule.

### Fund due diligence (Rule 6)

| Fund | Role | Fee | Net assets | Index and notes | Source, read |
|---|---|---:|---|---|---|
| B5P211 (It Now IMA-B5 P2, Itau) | the fixed income sleeve | 0.20% a year | R$ 4.9 billion (2026-12-03) | ANBIMA IMA-B 5 P2, a close relative of the IMA-B 5 used here, not the same index; Brazilian sovereign inflation-linked bonds up to 5 years; 15% tax on sale, not offset against foreign gains; no closure notice found | [It Now](https://www.itnow.com.br/b5p211/preco-yield/), [ETFs Brasil](https://www.etfsbrasil.com.br/etfs/b5p211), search results of 2026-12-13 |
| IVV (iShares Core S&P 500) | the equity leg of the headline | 0.03% | about US$ 853 billion (2026-11-30, Fidelity); US$ 875 billion attributed to the issuer's page (2026-11-13) | S&P 500; no closure risk at this size | [Fidelity](https://digital.fidelity.com/prgw/digital/research/quote/dashboard/summary?symbol=IVV), [BlackRock](https://www.blackrock.com/us/financial-professionals/products/239726/ishares-core-sp-500-etf), search results of 2026-12-13 |

The issuer pages were not opened; figures come from search results. The other funds named for fees (LFTS11, IMAB11, IB5M11, QQQ) and the world and Nasdaq series are historical series here: none was checked and none is recommended.

## Caveats

- **Proxy years carry weight.** The bond indices are CDI or IMA-C for 89 of 366 months, the years of the highest real rates. The 1996 headline, the early ten-year windows and the real-rate fit all lean on them.
- **One country, one currency history.** 30 years with one large devaluation (1999) and about 3 independent ten-year windows. Shares of overlapping windows are descriptions of one path.
- **The bars were written after the original results were seen** (H1 to H5).
- **Tax of the Brazilian ETF.** The study puts one 15% on the account's sum, with losses carried forward. A Brazilian ETF withholds its own 15% on sale and does not offset losses against foreign assets.
- **No DD for the other tickers.** LFTS11, IMAB11, IB5M11 and QQQ (and the world series' funds) are cited only as historical series or fee sources.
- **Indices, not funds.** No premium, discount or tracking error; B5P211 tracks a P2 variant of the index.
- **IOF and the exchange spread** of sending money abroad are not modelled (brazil/001 prices them); they would reduce the equity side.
- **The world series is a mutual-fund blend until 2008-06**, and Yahoo's adjusted close of mutual funds includes capital gain distributions, here taxed like dividends.
- **Monthly data.** Drawdowns are on month ends and understate daily ones. D+1 is a one-month delay.
- **The August candidate** for the site's table is a search result, not a finding.

## Reproduce

```bash
uv run python studies/brazil/005-brazil-fixed-income-static/src/run.py            # about 2 minutes on 8 workers
uv run python studies/brazil/005-brazil-fixed-income-static/src/run.py --tables   # results/tables.md, no run
uv run pytest studies/brazil/005-brazil-fixed-income-static/tests
```

The run reads ANBIMA's indices (`anbima`), PTAX, CDI, Selic, IPCA and the IMA-B family (`bcb`), US series (`yfinance`), US CPI (`reference`) and the 10-year real yield (`tesouro`) from the market store; it is deterministic and writes nothing to the database. Every number above is in `results/`.

## References

- The original study and its review (private, read only), 2026-12.
- Law 14,754/2023; ANBIMA IMA index family; Central Bank of Brazil, SGS series 1, 11, 12, 433, 12466, 12467, 12468.
- brazil/000-brazilian-investor-brl (the PTAX convention), brazil/002-us-vs-ewz; `oq_tools.core.sim`, `oq_tools.core.relative`, `oq_tools.validation`.
