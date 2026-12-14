---
title: "The stacked-ETF catalog, revised: what the issuers' pages and filings say about 39 funds on 2026-12-14, how each has traded since launch, and how much of each leg the older ones carry"
slug: return-stacking/005-stacked-etf-catalog
date: 2026-12-14
status: draft
language: en
kind: catalog
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1xv7ye3/comprehensive_list_of_stacked_capitalefficient/
  id: 1xv7ye3
  date: 2026-11-13
series: return-stacking
asset_class: [us-equity, managed-futures, bonds, gold, bitcoin, multi-asset]
topics: [return-stacking, catalog, due-diligence, etf-list]
related: [return-stacking/000-return-stacked-core, return-stacking/001-rssx-vs-gde, return-stacking/003-rsst-vs-rssy, static-leverage/000-ntsx-gde-shootout, portfolio/000-return-stacking-final-portfolio]
---

# The stacked-ETF catalog, revised

**TL;DR**

- **The list holds, with two additions: 36 US-listed funds, 2 on the watchlist and 1 new.** Every fund of the post that is still trading was read on 2026-12-14 on its issuer's page where the page loaded, on its SEC filing where one was read, and on an aggregator for what neither gave (MATE, SPXP, DBAR and PRAE rest on the aggregator alone; the four UCITS lines were not read). WSLS (WisdomTree small-cap long/short, Texas Stock Exchange; comment 8) was missing and is added. GMIX (BlackRock, launched 2026-11-17) is new: the issuer states no leverage in prose, but its holdings file shows stocks at 80% of net assets and gross futures and swaps notionals of 247% and 362%. RSGT is still only filed, and no closure was found since the post. 8 listed funds hold under $10 million (HOLD, DBAR, LCTO, WDIG, GDT, ESBG, ISBG, ISSB): closure risks.
- **The issuers' pages settle comments 7 and 9 and differ from the post on two net-assets figures and one mandate.** The bond sleeve of RSBT and RSBY is a broad US bond sleeve (Aggregate-like), not 50% AGG and 50% GOVT; HOLD's trend manager is PanAgora; GOLY took its present strategy only on 2025-01-05. RSSX has $25.37M against the post's $103M and SPLS $48.65M against $90M, and the price moves in the store do not explain either (the store's series end before the AUM dates, so the move is approximate). Other gaps are mostly price (BTGD, ISBG and ISSB fell 39%, 46% and 51% from 2026-11-12 to 2026-12-11) or flows the data cannot separate.
- **Since launch, 22 funds have a year of history and 3 of them out-earned SPY over their own window** (GDE, GDMN and ENDW; ENDW by 0.3 points in 1.6 years, which is noise). The bond stacks RSBT and RSBY made -0.1% and -2.5% a year against 17.7% and 13.5% for SPY. 5 funds have under 60 sessions and are shown but not read.
- **The leg regression finds the issuers' stacks, and comment 13's numbers reproduce.** On the 14 funds older than two years the betas add up to 1.94 for RSST (issuer 2.0), 1.38 for NTSX (1.5), 1.75 for GDE and 2.01 for BTGD (2.0), with R-squared of 0.73 to 1.00 for 12 of the 14; the exceptions are RSSY (0.45) and RSBY (0.13), whose carry leg is not in the store. Against comment 13, 13 of 14 cells are inside the tolerance; RSSB's CAGR is the one outside (+1.2 points against 1.0).
- **Not a ranking.** The records are of one regime and of very different lengths (6 to 2091 sessions); the statistics describe, they do not choose.

## Why

Post #8 is a list, rebuilt on 2026-11-13 after the original was removed: 35 US-listed funds, 2 on the watchlist and 4 UCITS lines (its header says 41 funds), each with issuer, stack, leverage and AUM, and no performance. A list like this goes stale in weeks (funds launch, close, change manager), and its values came from issuer pages and aggregators on two days. The commenters corrected it from the first hours. This catalog is the living version: the table re-read from the issuers' pages on a stated day, the statistics the post did not have (return, volatility, drawdown, correlation with the S&P 500 since each fund's launch), a regression that says how much of each leg a fund really carries, and the due diligence of Rule 6 for every fund on the list, since the list itself is the recommendation. It is a catalog, not a test: there is no hypothesis, no bar and no gate, and `meta.yaml` carries `n_trials: 0`.

## Data & method

- **Inclusion rule (the post's, fixed in `meta.yaml`).** US-listed ETF; more than 100% total notional across two or more asset classes or strategies, as the issuer states it; no single-stock pairs; UCITS in a separate list; a watchlist for a fund whose mandate or manager changed. Out: 100% notional or less, a 2x of a single asset, and funds listed outside the US. The post also left out funds whose total notional is undisclosed, but it listed JPFP ('not disclosed'), SMTJ ('varies') and others on the strength of a described stack; this revision keeps the post's judgment for them (see Caveats) and takes the issuer's holdings file as the issuer stating the notional (GMIX).
- **Issuer facts (`catalog.yaml`).** One row per fund: issuer, stack, leverage, expense ratio, net assets and its date, inception, the source read and the date it was read (2026-12-14). Source order: the issuer's page; if it refused (HTTP 403: WisdomTree, Man, Direxion), the SEC 497K summary prospectus for the stack and the fees where one was read (WisdomTree, JPMorgan, PIMCO), then stockanalysis.com for net assets and the launch date. MATE, SPXP, DBAR and PRAE rest on stockanalysis alone (no 497K was read for them). Whatever no source showed is left empty, not filled in. The post's own cell (stack, leverage, AUM) sits beside each row for the comparison.
- **Statistics (`oq_data.store` through `load_prices`).** Total return of the adjusted price, not NAV, from the first store bar on or after the issuer's launch date to 2026-11-27 (the last session of SPY; the Yahoo funds run to 2026-12-11 but are cut so that every fund has SPY beside it; the AUM comparison below uses prices to the AUM date, or to the store's last bar when the series ends earlier: 2026-11-25 to 2026-12-07 for 15 funds, so those price moves are approximate). Two starts are overridden because a different fund ran under the same ticker: SPLS from 2026-01-16 (the store also holds a 2016 series under that ticker) and GOLY from 2025-01-06 (the strategy and name changed on 2025-01-05). CAGR needs 252 sessions; a fund under 60 sessions is marked `short`. Volatility is the daily standard deviation times the square root of 252. SPY's figures on each fund's window are in `results/summary.json`.
- **Leg regression (`oq_tools.factors.factor_regression`).** Monthly, T-bills as the risk-free rate (CASHX; the Fama-French RF ends 2026-09-30), the fund's excess return on the excess returns of its legs, for funds with more than two years (first bar on or before 2024-11-27). The legs are the ones the issuer describes, fixed before the run (`meta.yaml`). The sum of the betas is the effective leverage.
- **Parity.** The post has no return numbers; comment 13 does (Yahoo adjusted closes, 2024-05-29 to the post date). The six CAGR / worst-fall pairs and the RSST episode are recomputed on the same window.

## The catalog

Every row below was read on 2026-12-14; the SEC links carry the filing date (the document, not the day it was read). Leverage is the issuer's wording; where the issuer gives no total, the cell says so rather than repeating the post's figure. Expense ratios are percent; "gross" marks a figure the source did not label as net.

### 1 Equity + Managed Futures

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| RSST | Return Stacked | 100% US large-cap equity + 100% managed futures (trend; 30% top-down / 70% bottom-up replication) | about $2 of exposure per $1 invested | 0.99 | 521.7 (as of 2026-12-10) | 2023-09-05 | [issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rsst-return-stacked-us-stocks-managed-futures/) | 2026-12-14 |
| RSIT | Return Stacked | 100% international large-cap equity (SPDW-type ETF plus MSCI EAFE futures) + 100% managed futures (trend) | $1 + $1 per $1 invested | 0.98 | 80.52 (as of 2026-12-10) | 2026-05-06 | [issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rsit-international-stocks-managed-futures/) | 2026-12-14 |
| JPFP | J.P. Morgan Investment Management | US large-cap equity (stocks and/or index futures) + managed futures (trend and systematic macro; up to 25% of assets in a Cayman subsidiary), full exposure to each; leg percentages not stated | aggregate notional exceeds net assets; total not stated | 0.59 | 139.1 (as-of date not shown) | 2026-05-27 | [SEC 497K 2026-04-15](https://www.sec.gov/Archives/edgar/data/0001485894/000119312526156145/d435761d497k.htm); [stockanalysis](https://stockanalysis.com/etf/jpfp/) | 2026-12-14 |
| MATE | Man Group | US large-cap equity (IVV about 50% of holdings) + trend-following futures overlay; the page says the fund uses leverage to create 100% exposure to each strategy | 100% + 100% (page wording); total not stated | 0.97 | 37.08 (as-of date not shown) | 2025-12-16 | [stockanalysis](https://stockanalysis.com/etf/mate/) | 2026-12-14 |
| SPXP | Direxion | 100% long S&P 500 E-mini futures + 100% managed futures (Auspice U.S. Equity Plus Trend index) | 100% + 100% (page wording) | 0.92 | 17.57 (as-of date not shown) | 2026-10-07 | [stockanalysis](https://stockanalysis.com/etf/spxp/) | 2026-12-14 |
| HOLD | Harbor Capital | equity beta + dynamic trend-following managed futures; the page's blended benchmark is 75% S&P 500 + 75% SG Trend Index - 50% T-bills | about 1.5x (benchmark weights; fund notional not stated) | 0.70 gross | 4.39 (as of 2026-12-11) | 2025-08-13 | [issuer: harborcapital.com](https://harborcapital.com/etf/hold) | 2026-12-14 |
| DBAR | iMGP / DBi | about 30% US equity (SPYM plus E-mini futures) + 100% DBi managed futures (stockanalysis holdings teaser) | total not stated | 0.86 | 3.57 (as-of date not shown) | 2026-09-30 | [stockanalysis](https://stockanalysis.com/etf/dbar/) | 2026-12-14 |
| SMTJ | Synera Funds | Japan equity portfolio + systematic futures strategy (long or short); leg sizes not stated | not stated | 0.86 (gross 2.01) | 88.27 (as-of date not shown) | 2026-10-06 | [issuer: synerafunds.com](https://synerafunds.com); [stockanalysis](https://stockanalysis.com/etf/smtj/) | 2026-12-14 |

### 2 Equity + Carry

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| RSSY | Return Stacked | 100% US large-cap equity + 100% futures yield (carry: long and short across commodities, currencies, bonds, equities) | $1 + $1 per $1 invested | 0.99 | 97.99 (as of 2026-12-10) | 2024-05-28 | [issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rssy-return-stacked-us-stocks-futures-yield/) | 2026-12-14 |

### 3 Bonds + Alternatives

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| RSBT | Return Stacked | 100% broad US bonds (Treasuries, broad bond ETFs such as SPAB, Treasury futures; duration tracks the Bloomberg US Aggregate) + 100% managed futures | $1 + $1 per $1 invested | 1.01 | 171.4 (as of 2026-12-10) | 2023-02-07 | [issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rsbt-return-stacked-bonds-managed-futures/) | 2026-12-14 |
| RSBY | Return Stacked | 100% broad US bonds (same sleeve as RSBT) + 100% futures yield (carry) | $1 + $1 per $1 invested | 1.01 | 45.61 (as of 2026-12-10) | 2024-08-20 | [issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rsby-return-stacked-bonds-futures-yield/) | 2026-12-14 |
| RSBA | Return Stacked | 100% US Treasuries (predominantly a Treasury futures ladder; maturities not named) + 100% merger arbitrage (AlphaBeta Merger Arbitrage Index) | $1 + $1 per $1 invested | 1.01 | 51.29 (as of 2026-12-10) | 2024-12-17 | [issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rsba-return-stacked-bonds-merger-arbitrage/) | 2026-12-14 |

### 4 Equity + Bonds

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| NTSX | WisdomTree | about 90% US large-cap equity + Treasury futures of about 60% notional | about 1.5x (90% + 60%) | 0.22 | 1,300 (as-of date not shown) | 2018-08-02 | [SEC 497K 2026-10-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926013499/ntsx83126497k.htm); [stockanalysis](https://stockanalysis.com/etf/ntsx/) | 2026-12-14 |
| RSSB | Return Stacked | 100% global equities (market-cap weighted) + 100% US Treasury futures ladder (2-30 years; roughly equal 2y, 5y, 10y and Long Bond) | $1 + $1 per $1 invested | 0.39 | 470.6 (as of 2026-12-10) | 2023-12-04 | [issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rssb-return-stacked-global-stocks-bonds/) | 2026-12-14 |
| NTSI | WisdomTree | about 90% developed ex-US (and ex-Canada) equity + Treasury futures of about 60% notional | about 1.5x | 0.28 | 483.0 (as-of date not shown) | 2021-05-20 | [SEC 497K 2026-10-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926013498/ntsi83126497k.htm); [stockanalysis](https://stockanalysis.com/etf/ntsi/) | 2026-12-14 |
| SPLS | PIMCO | about 98% S&P 500 through IVV + swaps and options on PIMCO active short-duration bond ETFs; the 497K says fixed income notional is expected at or above net assets | total not stated (above 1x) | 0.18 (gross 0.38) | 48.65 (as of 2026-12-10) | 2026-01-15 | [issuer: pimco.com](https://www.pimco.com/us/en/investments/etf/pimco-us-stocks-plus-active-bond-exchange-traded-fund/usetf-usd); [SEC 497K 2026-10-30](https://www.sec.gov/Archives/edgar/data/0001450011/000119312526434039/d802771d497k.htm) | 2026-12-14 |
| NTSE | WisdomTree | about 90% emerging-markets equity + Treasury futures of about 60% notional | about 1.5x | 0.34 | 48.60 (as-of date not shown) | 2021-05-20 | [SEC 497K 2026-10-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926013497/ntse83126497k.htm); [stockanalysis](https://stockanalysis.com/etf/ntse/) | 2026-12-14 |
| LCTO | Kurv | US large-cap equity (ETFs and derivatives on them) backed by an income sleeve (municipal bonds, preferred securities); leg sizes not stated | not stated | 0.70 (gross 1.00) | 0.45 (as of 2026-12-11) | 2026-07-06 | [issuer: kurvinvest.com](https://www.kurvinvest.com/etf/lcto) | 2026-12-14 |

### 5 Equity + Equity

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| NTSD | WisdomTree | US large-cap equity (90-100% of net assets) + international equity index futures of about 60% notional | about 1.5x | 0.36 | 49.22 (as-of date not shown) | 2026-03-19 | [SEC 497K 2026-10-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926013496/ntsd83126497k.htm); [stockanalysis](https://stockanalysis.com/etf/ntsd/) | 2026-12-14 |
| WTLS | WisdomTree | about equal exposure to a long-only US large-cap strategy and a long/short US equity strategy (100% long, about 90% short) | not stated as one figure | 0.89 | 19.36 (as-of date not shown) | 2026-01-22 | [SEC 497K 2026-12-01](https://www.sec.gov/Archives/edgar/data/1350487/000121465926014926/wtls113026497k.htm); [stockanalysis](https://stockanalysis.com/etf/wtls/) | 2026-12-14 |
| WSLS | WisdomTree | about equal exposure to a long-only US small-cap strategy and a long/short US small-cap strategy (100% long, about 90% short) | not stated as one figure | 0.45 | — | 2026-10-08 | [SEC 497K 2026-12-01](https://www.sec.gov/Archives/edgar/data/1350487/000121465926014924/wsls1130263497k.htm); [stockanalysis](https://stockanalysis.com/etf/wsls/) | 2026-12-14 |

### 6 Equity + Gold / Metals

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| GDE | WisdomTree | US large-cap equity + US-listed gold futures, approximately equal exposure, rebalanced quarterly | not stated as a figure in the 497K (the post says 90% + 90%) | 0.20 | 357.8 (as-of date not shown) | 2022-03-17 | [SEC 497K 2026-09-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926012303/gde926497k.htm); [stockanalysis](https://stockanalysis.com/etf/gde/) | 2026-12-14 |
| GDMN | WisdomTree | about 90% global gold-miner equities + gold futures of about 90% notional | about 1.8x | 0.45 | 126.7 (as-of date not shown) | 2021-12-16 | [SEC 497K 2026-09-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926012304/gdmn926497k.htm); [stockanalysis](https://stockanalysis.com/etf/gdmn/) | 2026-12-14 |
| RSSX | Return Stacked | 100% US large-cap equity + 100% gold/bitcoin (equal risk contribution; gold mostly through futures, bitcoin through ETFs, ETPs and futures) | $1 + $1 per $1 invested | 0.67 | 25.37 (as of 2026-12-10) | 2025-05-29 | [issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rssx-return-stacked-us-stocks-gold-bitcoin/) | 2026-12-14 |
| WDIG | WisdomTree | about 90% strategic-metals and rare-earth miners + commodity-metals futures of about 90% notional | about 1.8x | 0.55 | 2.85 (as-of date not shown) | 2026-05-07 | [SEC 497K 2026-09-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926012316/wdig926497k.htm); [stockanalysis](https://stockanalysis.com/etf/wdig/) | 2026-12-14 |

### 7 Multi-asset (3+ legs)

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| ALLW | State Street | all-weather asset allocation as of 2026-12-10: global nominal bonds 70.49%, equities 43.04%, inflation-linked bonds 37.49%, commodities 32.37% (notional, in derivatives where needed) | about 1.8x (the four exposures sum to 183%) | 0.85 gross | 1,681 (as of 2026-12-10) | 2025-03-05 | [issuer: ssga.com](https://www.ssga.com/us/en/intermediary/etfs/spdr-bridgewater-all-weather-etf-allw) | 2026-12-14 |
| RPAR | Evoke Advisors | risk parity across equities, commodities, Treasuries and TIPS (holdings include gold through GLDM and Treasury futures); no target weights on the page | not stated | 0.52 | 508.1 (as of 2026-12-11) | 2019-12-12 | [issuer: rparetf.com](https://rparetf.com/rpar) | 2026-12-14 |
| ENDW | Cambria | endowment-style mix of Cambria ETFs (value, yield, real estate, managed futures through MFUT and DBMF) plus 10-year Treasury futures (about 30% of assets) | 130%-150% notional (issuer) | 0.22 | 174.3 (as-of date not shown) | 2025-04-10 | [issuer: cambriafunds.com](https://cambriafunds.com/endw); [stockanalysis](https://stockanalysis.com/etf/endw/) | 2026-12-14 |
| GOLY | Strategy Shares | bond component (investment-grade corporate bond ETFs) + gold and commodity exposure through total-return swaps and a Cayman subsidiary | not stated as a figure | 0.90 gross | 55.08 (as of 2026-12-09) | 2021-05-17 | [issuer: strategysharesetfs.com](https://strategysharesetfs.com/etfs/goly/) | 2026-12-14 |
| UPAR | Evoke Advisors | levered version of RPAR: the same four asset classes with leverage (Treasury and Ultra Bond futures, gold, equity index futures); no target weights on the page | not quantified on the page | 0.68 | 53.77 (as of 2026-12-11) | 2022-01-03 | [issuer: rparetf.com](https://rparetf.com/upar) | 2026-12-14 |
| WTIP | WisdomTree | inflation-protected Treasuries (TIPS) + a basket of 15 to 20 commodity futures + up to 10% bitcoin (ETP and CME futures), through a Cayman subsidiary | not stated as a figure | 0.65 (gross 0.66) | 24.22 (as-of date not shown) | 2025-06-18 | [SEC 497K 2026-02-26](https://www.sec.gov/Archives/edgar/data/1350487/000121465926002569/wtip22626497k.htm); [stockanalysis](https://stockanalysis.com/etf/wtip/) | 2026-12-14 |
| GDT | WisdomTree | TIPS (mostly under 5 years) + gold futures, approximately equal exposure, rebalanced quarterly (the aggregator's holdings show gold futures at 92%) | not stated as a figure | 0.20 | 9.94 (as-of date not shown) | 2026-01-22 | [SEC 497K 2026-09-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926012369/gdt926497k.htm); [stockanalysis](https://stockanalysis.com/etf/gdt/) | 2026-12-14 |
| ESBG | First Trust | about 70% S&P 500 + 70% intermediate Treasuries + 70% gold (futures exposure on 2026-12-11: equities 66.88%, commodities 66.67%, interest rates 40.81%) | about 2.1x (post) | 0.95 | 1.71 (as of 2026-12-11) | 2025-11-18 | [issuer: ftportfolios.com](https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker=ESBG) | 2026-12-14 |

### 8 Crypto stacks

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| BTGD | Quantify Funds | bitcoin strategy + gold strategy through futures and ETPs (Cayman subsidiary); 'exposure to two assets' | 200% (issuer) | 1.09 | 23.38 (as-of date not shown) | 2024-10-15 | [issuer: quantifyfunds.com](https://quantifyfunds.com/stackedbitcoingoldetf/btgd/); [stockanalysis](https://stockanalysis.com/etf/btgd/) | 2026-12-14 |
| ISBG | Quantify Funds | $1 of bitcoin + $1 of gold exposure through long calls, income from short calls and puts | $2 of assets per $1 invested | 1.14 (gross 1.29) | 4.25 (as-of date not shown) | 2026-01-20 | [issuer: quantifyfunds.com](https://quantifyfunds.com/optionsbasedincome/isbg/); [stockanalysis](https://stockanalysis.com/etf/isbg/) | 2026-12-14 |
| ISSB | Quantify Funds | $1 of large-cap US stocks + $1 of bitcoin exposure through long calls, income from short calls and puts | $2 of assets per $1 invested | 1.19 (gross 1.29) | 1.17 (as-of date not shown) | 2026-01-20 | [issuer: quantifyfunds.com](https://quantifyfunds.com/optionsbasedincome/issb/); [stockanalysis](https://stockanalysis.com/etf/issb/) | 2026-12-14 |

### Watchlist: mandate or manager changed

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| CTAP | Simplify | 100% notional US large-cap equity + 100% notional managed futures (total-return swap on the Simplify Managed Futures Strategy ETF, CTA) | 100% + 100% (page wording) | 0.13 | 120.2 (as of 2026-12-11) | 2025-12-08 | [issuer: simplify.us](https://www.simplify.us/etfs/ctap-simplify-us-equity-plus-managed-futures-strategy-etf) | 2026-12-14 |
| PRAE | PlanRock | tactical equity rotation (value, small-cap value, equal weight ETFs) + currency, VIX and other alternatives through futures (aggregator top holdings sum to 139%); leg sizes not disclosed | not disclosed | 1.49 | 13.04 (as-of date not shown) | 2023-12-19 | [stockanalysis](https://stockanalysis.com/etf/prae/) | 2026-12-14 |

### UCITS (Europe), not read today

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| NTSG / WGEC | WisdomTree | Global Efficient Core: 90% global equity + 60% govt bond futures | 1.5x (post) | — | — | — | issuer page refused (HTTP 403) | not read (attempted 2026-12-14) |
| NTSX / WTEF | WisdomTree | US Efficient Core: 90% US large cap + 60% Treasury futures | 1.5x (post) | — | — | — | issuer page refused (HTTP 403) | not read (attempted 2026-12-14) |
| NTSZ / WEEC | WisdomTree | Eurozone Efficient Core: 90% Eurozone equity + 60% bond futures | 1.5x (post) | — | — | — | issuer page refused (HTTP 403) | not read (attempted 2026-12-14) |
| MAET | Man Group | Man UCITS twin of MATE (comments [9] and [14]: the equity leg is MSCI World, not the S&P 500) | 2.0x (post) | — | — | — | issuer page refused (HTTP 403) | not read (attempted 2026-12-14) |

### New since 2026-11-13

| Ticker | Issuer | Stack (as the issuer states it) | Leverage | ER % | Net assets $M (as of) | Inception | Source | Read on |
|---|---|---|---|---:|---:|---|---|---|
| GMIX | BlackRock | US large-cap equity (about 80% of net assets in stocks) + a macro allocation through futures and swaps (global equity index, rates and credit-index exposure, with a Cayman subsidiary); leg sizes not stated | no figure stated in prose; the issuer's holdings file of 2026-12-11 shows stocks at 80% of net assets and derivative notionals of 247% (futures) and 362% (swaps) of net assets gross, long and short books together | 0.85 | 41.68 (as of 2026-12-11) | 2026-11-17 | [issuer: ishares.com](https://www.ishares.com/us/products/354518/ishares-macro-alphabeta-active-etf); [issuer: ishares.com](https://www.ishares.com/us/products/354518/ishares-macro-alphabeta-active-etf/latest-holdings.csv); SEC 497K of 2026-10-20 (accession 0001193125-26-426804) | 2026-12-14 |


Row notes:

- **JPFP.** Issuer page returned no fund content; AUM and inception from stockanalysis.
- **MATE.** Issuer page refused (HTTP 403). The page does not name AHL; the post's 'AHL trend' is not re-confirmed.
- **SPXP.** Issuer page refused (HTTP 403). Under 60 sessions of history.
- **HOLD.** Sub-adviser is PanAgora, not Altis (the question in comment [9]).
- **DBAR.** Issuer page (imgp.com/us) shows no fund data. Under 60 sessions of history.
- **SMTJ.** AUM known from one aggregator only; the post said it differs a lot between providers. Under 60 sessions of history.
- **RSBT.** The bond sleeve is a broad US bond sleeve (page example: 75% SPDR Portfolio Aggregate Bond ETF + 25% Treasury futures), not 50% AGG / 50% GOVT.
- **RSBY.** Same bond-sleeve correction as RSBT (comment [7]).
- **RSBA.** The page names no 2/5/10/20-year ladder.
- **NTSX.** Issuer page refused (HTTP 403); strategy and fees from the 497K, AUM from stockanalysis.
- **NTSI.** Issuer page refused (HTTP 403).
- **SPLS.** Name today: PIMCO US Stocks PLUS Active Bond ETF. The store carries an older SPLS series from 2016 (a different, earlier fund or listing); statistics start at 2026-01-16.
- **NTSE.** Issuer page refused (HTTP 403).
- **LCTO.** Net assets of $0.45 million: closure risk.
- **NTSD.** Issuer page refused (HTTP 403).
- **WTLS.** Issuer page refused (HTTP 403).
- **WSLS.** Missing from the post (comment [8]); same structure as WTLS in small caps. The 497K says the fund commenced operations on 2026-10-08 (first bar in the store 2026-10-12); the aggregator shows no AUM. Added to the list; not in the store before this study (yfinance sync, 44 bars).
- **GDE.** Issuer page refused (HTTP 403).
- **GDMN.** Issuer page refused (HTTP 403).
- **RSSX.** The post's $103M is not what the issuer shows (1,350,000 shares at a NAV of $18.79).
- **WDIG.** Issuer page refused (HTTP 403). Net assets under $3 million: closure risk.
- **GOLY.** Strategy and name changed on 2025-01-05 (from Gold-Hedged Bond ETF), so the stack in the post exists only from then; statistics start at 2025-01-06. The page shows a NAV return of -35.83% year to date (to 2026-11-30).
- **WTIP.** Issuer page refused (HTTP 403). The 85% and 80% notionals of the post are not in the 497K.
- **GDT.** Issuer page refused (HTTP 403). Net assets under $10 million.
- **ESBG.** Net assets of $1.7 million: closure risk. The 70/70/70 weights are the post's; the page shows only the futures exposure.
- **BTGD.** Issuer page gives stack and leverage only; ER, AUM and inception from the aggregator.
- **ISSB.** Net assets of $1.2 million: closure risk.
- **CTAP.** The page still says CTA is 'powered by Altis Partners'; the post's report of Altis leaving (2026-08-31) is not on the page and was not re-confirmed.
- **PRAE.** Issuer page unreachable (TLS handshake failure); the 2026-09-14 rename is not on the aggregator page.

Not on the list (reasons in the changelog): the four funds closed before the post (OOSB, OOQB, LQPE, WTIB) and RSGT (filed, not launched).

## Since launch

Each fund from its launch (or its override) to 2026-11-27; the SPY column is SPY's worst fall on the same window.

| Ticker | From | Sessions | Total % | CAGR % | Vol % | Max DD % | SPY max DD % | Corr SPY d | Corr SPY w | Flag |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| RSST | 2023-09-06 | 810 | +62.9 | 16.3 | 24.0 | -30.8 | -18.8 | 0.85 | 0.88 |  |
| RSIT | 2026-05-06 | 142 | -5.7 | n/a <1y | 21.4 | -15.3 | -11.5 | 0.80 | 0.87 |  |
| JPFP | 2026-05-28 | 127 | -8.3 | n/a <1y | 22.6 | -18.9 | -11.5 | 0.92 | 0.95 |  |
| MATE | 2025-12-17 | 237 | +17.9 | n/a <1y | 23.6 | -17.3 | -11.5 | 0.83 | 0.88 |  |
| SPXP | 2026-10-07 | 36 | -9.8 | n/a <1y | 23.5 | -14.5 | -11.4 | 0.96 | 0.97 | short |
| HOLD | 2025-08-14 | 324 | +7.9 | 6.1 | 15.6 | -15.6 | -11.5 | 0.61 | 0.71 |  |
| DBAR | 2026-09-30 | 41 | -4.7 | n/a <1y | 17.4 | -9.5 | -11.5 | 0.66 | 0.94 | short |
| SMTJ | 2026-10-07 | 36 | -13.8 | n/a <1y | 31.1 | -19.6 | -11.4 | 0.90 | 0.97 | short |
| RSSY | 2024-05-29 | 627 | +25.8 | 9.6 | 17.6 | -29.6 | -18.8 | 0.76 | 0.74 |  |
| RSBT | 2023-02-08 | 954 | -0.5 | -0.1 | 13.3 | -23.6 | -18.8 | 0.37 | 0.41 |  |
| RSBY | 2024-08-21 | 569 | -5.6 | -2.5 | 13.0 | -23.3 | -18.8 | -0.26 | -0.27 |  |
| RSBA | 2024-12-18 | 486 | +6.2 | 3.1 | 5.2 | -6.2 | -18.8 | 0.15 | -0.11 |  |
| NTSX | 2018-08-02 | 2091 | +150.1 | 11.6 | 18.2 | -31.3 | -33.7 | 0.93 | 0.96 |  |
| RSSB | 2023-12-05 | 747 | +54.9 | 15.8 | 17.1 | -16.2 | -18.8 | 0.86 | 0.89 |  |
| NTSI | 2021-05-20 | 1387 | +30.5 | 4.9 | 15.6 | -34.0 | -24.5 | 0.75 | 0.77 |  |
| SPLS | 2026-01-16 | 216 | +4.1 | n/a <1y | 17.6 | -12.5 | -11.5 | 0.98 | 0.99 |  |
| NTSE | 2021-05-20 | 1387 | +17.2 | 2.9 | 20.6 | -42.8 | -24.5 | 0.66 | 0.65 |  |
| LCTO | 2026-07-07 | 101 | -4.9 | n/a <1y | 18.1 | -13.0 | -11.5 | 0.98 | 0.99 |  |
| NTSD | 2026-03-19 | 175 | +13.3 | n/a <1y | 24.4 | -16.6 | -11.5 | 0.96 | 0.98 |  |
| WTLS | 2026-01-23 | 213 | +10.5 | n/a <1y | 20.6 | -14.2 | -11.5 | 0.90 | 0.95 |  |
| WSLS | 2026-10-12 | 33 | -7.3 | n/a <1y | 25.2 | -10.7 | -11.3 | 0.51 | 0.85 | short |
| GDE | 2022-03-17 | 1179 | +140.9 | 20.6 | 27.1 | -34.6 | -22.1 | 0.69 | 0.77 |  |
| GDMN | 2021-12-16 | 1241 | +213.1 | 25.9 | 50.1 | -60.2 | -24.5 | 0.30 | 0.31 |  |
| RSSX | 2025-05-30 | 376 | +6.9 | 4.6 | 34.8 | -37.3 | -11.5 | 0.76 | 0.77 |  |
| WDIG | 2026-05-07 | 141 | -48.4 | n/a <1y | 52.3 | -56.1 | -11.5 | 0.71 | 0.82 |  |
| ALLW | 2025-03-06 | 435 | +16.9 | 9.5 | 12.2 | -10.8 | -13.7 | 0.68 | 0.64 |  |
| RPAR | 2019-12-13 | 1747 | +22.9 | 3.0 | 12.6 | -30.2 | -33.7 | 0.57 | 0.67 |  |
| ENDW | 2025-04-10 | 410 | +41.7 | 23.8 | 10.9 | -9.4 | -11.5 | 0.88 | 0.88 |  |
| GOLY | 2025-01-06 | 475 | -0.3 | -0.1 | 30.1 | -47.2 | -18.8 | 0.31 | 0.22 |  |
| UPAR | 2022-01-04 | 1229 | -14.1 | -3.1 | 17.8 | -39.0 | -24.5 | 0.56 | 0.63 |  |
| WTIP | 2025-06-18 | 363 | +18.5 | 12.5 | 15.5 | -18.4 | -11.5 | 0.16 | 0.30 |  |
| GDT | 2026-01-22 | 214 | -25.5 | n/a <1y | 28.4 | -33.7 | -11.5 | 0.42 | 0.49 |  |
| ESBG | 2025-11-19 | 256 | -8.3 | -8.2 | 25.9 | -31.1 | -11.5 | 0.70 | 0.76 |  |
| BTGD | 2024-10-16 | 530 | -18.2 | -9.0 | 56.5 | -67.4 | -18.8 | 0.46 | 0.36 |  |
| ISBG | 2026-01-21 | 215 | -67.5 | n/a <1y | 76.5 | -70.7 | -11.5 | 0.55 | 0.39 |  |
| ISSB | 2026-01-21 | 215 | -38.6 | n/a <1y | 60.6 | -46.7 | -11.5 | 0.66 | 0.54 |  |
| CTAP | 2025-12-09 | 243 | +0.4 | n/a <1y | 27.3 | -27.5 | -11.5 | 0.29 | 0.55 |  |
| PRAE | 2023-12-19 | 737 | +33.6 | 10.3 | 14.6 | -17.7 | -18.8 | 0.71 | 0.80 |  |
| GMIX | 2026-11-18 | 6 | -1.2 | n/a <1y | 49.0 | -5.3 | -5.5 | 0.94 | — | short |

- Of the 22 funds with a CAGR, **3 beat SPY over their own window**: GDE (+7.8 points), GDMN (+15.0) and ENDW (+0.3). GDE and GDMN paid for it with deeper drawdowns than SPY's (-34.6% against -22.1%, and -60.2% against -24.5%).
- **Most stacks with a trend or carry leg fell further than the S&P 500 in its worst episode.** On their own windows RSST fell -30.8% against SPY's -18.8%, RSSY -29.6% against -18.8%, HOLD -15.6% against -11.5%; PRAE (-17.7% against -18.8%) did not. The daily correlation of RSST and RSSY with SPY is 0.85 and 0.76. The bond stacks lost money over their windows (RSBT -0.5% and RSBY -5.6% in total), and RSBY's daily correlation with SPY is -0.26 (RSBA: 0.15, merger arbitrage on Treasuries).
- **Equity plus Treasuries stayed close to SPY with shallower falls:** RSSB 15.8% a year (SPY 18.4%) with a -16.2% worst fall (-18.8%), and NTSX 11.6% (13.8%) with -31.3% (-33.7%). The ex-US versions trailed: NTSI 4.9% and NTSE 2.9% against 12.2% for SPY over 2021-26.
- **The short histories do not say anything yet:** SPXP, DBAR, SMTJ and WSLS have 33 to 41 sessions each, GMIX 6. Twelve more funds have 101 to 243 sessions and no CAGR (shown as n/a <1y).
- **The crypto and options stacks and the new metals fund are the worst so far:** BTGD -9.0% a year with a -67.4% fall; ISBG -67.5% in 215 sessions; ISSB -38.6%; WDIG -48.4% in 141.

![Volatility and CAGR since launch](assets/fig01-risk-return.png)

![Correlation with SPY](assets/fig03-corr-spy.png)

## How much of each leg

| Fund | Legs | Betas | t | Sum of betas | Issuer | Alpha %/mo | R2 | n |
|---|---|---|---|---:|---:|---:|---:|---:|
| RSST | SPY, DBMF | 1.08, 0.86 | 13.1, 8.8 | 1.94 | 2.00 | -0.52 | 0.89 | 37 |
| RSSY | SPY | 0.92 | 4.7 | 0.92 | 2.00 | -0.20 | 0.45 | 29 |
| RSBT | BND, DBMF | 0.90, 0.93 | 5.2, 10.3 | 1.83 | 2.00 | -0.51 | 0.73 | 44 |
| RSBY | BND | 1.05 | 1.9 | 1.05 | 2.00 | -0.19 | 0.13 | 26 |
| NTSX | SPY, IEF | 0.91, 0.47 | 102.0, 22.6 | 1.38 | 1.50 | -0.02 | 0.99 | 98 |
| RSSB | VT, GOVT | 1.09, 0.87 | 23.8, 7.9 | 1.96 | 2.00 | -0.08 | 0.96 | 34 |
| NTSI | SPDW, IEF | 0.84, 0.50 | 31.7, 9.0 | 1.34 | 1.50 | +0.01 | 0.98 | 65 |
| NTSE | EEM, IEF | 1.01, 0.43 | 57.1, 10.3 | 1.44 | 1.50 | +0.14 | 0.99 | 65 |
| GDE | SPY, GLD | 0.88, 0.87 | 29.4, 33.9 | 1.75 | — | -0.03 | 0.98 | 55 |
| GDMN | GDX, GLD | 0.90, 0.88 | 30.7, 13.7 | 1.79 | 1.80 | -0.02 | 0.99 | 58 |
| RPAR | VT, TLT, SCHP, PDBC, GLD | 0.38, 0.36, 0.51, 0.07, 0.15 | 18.1, 12.9, 6.4, 4.5, 9.3 | 1.47 | — | -0.20 | 0.97 | 82 |
| UPAR | VT, TLT, SCHP, PDBC, GLD | 0.55, 0.53, 0.60, 0.10, 0.20 | 11.6, 9.1, 4.1, 3.1, 6.9 | 1.97 | — | -0.30 | 0.97 | 57 |
| BTGD | BTC-USD, GLD | 1.01, 1.00 | 65.2, 30.4 | 2.01 | 2.00 | -1.06 | 1.00 | 24 |
| PRAE | SPY, DBMF | 0.79, 0.60 | 8.9, 5.7 | 1.39 | — | -0.66 | 0.82 | 34 |

Betas are on monthly excess returns; "Issuer" is the leverage the issuer states (empty where it states none). The eight funds whose legs are all in the store and whose issuer states a figure sit within 0.18 of it: RSST 1.94 (2.0), RSBT 1.83 (2.0), NTSX 1.38 (1.5), RSSB 1.96 (2.0), NTSI 1.34 (1.5), NTSE 1.44 (1.5), GDMN 1.79 (1.8), BTGD 2.01 (2.0). **RSSY and RSBY are the exception by construction**: the store has no daily carry series, so the regression sees only the equity (0.92) or bond (1.05) leg and R-squared (0.45 and 0.13) is the share of the fund the legs explain; the rest includes the carry leg, noise, fees and alpha. For GDE the betas (0.88 on SPY, 0.87 on gold) are close to the post's 90% and 90%. For RPAR and UPAR the sum is 1.47 and 1.97; the post says about 1.2 and 1.7, and the issuer states neither.

![Betas by leg class](assets/fig02-leg-betas.png)

## Robustness

A catalog has no trading rule, so costs at 2x and 3x, D+1 execution and the seven gates do not apply. What can be varied is the regression and the correlation:

| Fund | Base betas | Base R2 | Daily betas | Daily R2 | Last 24m betas | Last 24m R2 | KMLM betas | KMLM R2 |
|---|---|---:|---|---:|---|---:|---|---:|
| RSST | 1.08, 0.86 | 0.89 | 1.11, 0.84 | 0.86 | 1.09, 0.86 | 0.91 | 1.28, 0.61 | 0.76 |
| RSSY | 0.92 | 0.45 | 0.80 | 0.57 | 0.86 | 0.43 | — | — |
| RSBT | 0.90, 0.93 | 0.73 | 1.07, 0.85 | 0.47 | 0.47, 0.91 | 0.66 | 0.85, 0.49 | 0.18 |
| RSBY | 1.05 | 0.13 | 1.15 | 0.15 | 0.75 | 0.06 | — | — |
| NTSX | 0.91, 0.47 | 0.99 | 0.89, 0.47 | 0.90 | 0.93, 0.51 | 0.99 | — | — |
| RSSB | 1.09, 0.87 | 0.96 | 0.99, 0.95 | 0.90 | 1.10, 0.78 | 0.95 | — | — |
| NTSI | 0.84, 0.50 | 0.98 | 0.86, 0.48 | 0.96 | 0.73, 0.58 | 0.93 | — | — |
| NTSE | 1.01, 0.43 | 0.99 | 0.97, 0.48 | 0.98 | 1.03, 0.47 | 0.98 | — | — |
| GDE | 0.88, 0.87 | 0.98 | 0.87, 0.89 | 0.88 | 0.89, 0.86 | 1.00 | — | — |
| GDMN | 0.90, 0.88 | 0.99 | 0.84, 0.96 | 0.98 | 0.95, 0.78 | 0.99 | — | — |
| RPAR | 0.38, 0.36, 0.51, 0.07, 0.15 | 0.97 | 0.36, 0.31, 0.55, 0.05, 0.14 | 0.90 | 0.33, 0.54, 0.23, 0.07, 0.18 | 0.97 | — | — |
| UPAR | 0.55, 0.53, 0.60, 0.10, 0.20 | 0.97 | 0.51, 0.50, 0.52, 0.08, 0.18 | 0.83 | 0.45, 0.83, 0.16, 0.09, 0.24 | 0.97 | — | — |
| BTGD | 1.01, 1.00 | 1.00 | 0.95, 1.04 | 0.90 | 1.03, 0.98 | 1.00 | — | — |
| PRAE | 0.79, 0.60 | 0.82 | 0.51, 0.56 | 0.66 | 0.65, 0.88 | 0.89 | 0.93, 0.16 | 0.65 |

- **(a) Daily instead of monthly.** The betas of the clean stacks barely move (RSST 1.11 / 0.84; NTSX 0.89 / 0.47; GDE 0.87 / 0.89); R-squared falls (RSST 0.86, RSSB 0.90, NTSX 0.90, GDE 0.88); the cause was not isolated, since all the legs of NTSX and GDE are US ETFs. RSBT is the outlier (R-squared 0.47 against 0.73 monthly).
- **(b) KMLM instead of DBMF as the trend leg.** RSST: 1.28 on SPY, 0.61 on KMLM, R-squared 0.76 (0.89 with DBMF); RSBT: R-squared 0.18 (0.73); PRAE: 0.65 (0.82). DBMF fits the fund better than KMLM in all three.
- **(c) The last 24 months only.** RSBT drops to 0.47 on bonds and RSBY to 0.75, with R-squared 0.66 and 0.06: the bond leg is the unstable part of the Return Stacked bond funds. The equity and gold stacks keep their betas (NTSX 0.93 / 0.51; GDE 0.89 / 0.86; BTGD 1.03 / 0.98).
- **(d) Weekly against daily correlation with SPY** is in the statistics table: the weekly number is higher than the daily one for 29 of the 38 funds with a weekly figure and lower or equal for 9 (RSST 0.88 against 0.85; SMTJ 0.97 against 0.90; BTGD 0.36 against 0.46), so neither is a clean measure; read both.

## What changed vs the original post

**Parity with comment 13** (2024-05-29 to 2026-11-13, CAGR and worst fall; tolerance 1.0 point on CAGR and 1.5 on the fall): 13 of 14 cells are inside.

| Fund | CAGR here | CAGR comment | diff pp | DD here | DD comment | diff DD pp | Inside |
|---|---:|---:|---:|---:|---:|---:|---|
| SPY | 17.2 | 16.9 | +0.3 | -18.8 | -18.8 | +0.0 | yes |
| NTSX | 15.2 | 15.1 | +0.1 | -16.8 | -16.8 | -0.0 | yes |
| RSSB | 16.1 | 14.9 | +1.2 | -16.2 | -16.1 | -0.1 | no |
| RSST | 15.3 | 15.0 | +0.3 | -30.8 | -30.8 | +0.0 | yes |
| RSSY | 10.6 | 10.3 | +0.3 | -29.6 | -29.6 | +0.0 | yes |
| GDE | 32.8 | 32.5 | +0.3 | -22.7 | -22.9 | +0.2 | yes |
| SPY 2025-02-19 to 2025-04-08 | — | — | — | -18.8 | -18.8 | +0.0 | yes |
| RSST 2025-02-19 to 2025-04-08 | — | — | — | -29.0 | -29.0 | +0.0 | yes |

RSSB is the only cell outside (CAGR +1.2 points). The comment used Yahoo adjusted closes and this study the store's total-return series; the cause of the gap was not isolated. The other five CAGR cells agree within 0.3 points and every fall within 0.2. The comment's episode (SPY -18.8%, RSST -29%) reproduces to the decimal.

**The table, post against the issuers' pages.** Stack, leverage and AUM of the post beside what was read today. Net assets are of different dates (the post's are of 2026-11-12/13, today's of 2026-12-09 to 2026-12-11, or the store's last bar for funds whose series ends 2026-11-27), so the table also gives the fund's price move over the same dates and the ratio with that move removed ("price removed"); a ratio far from 1 after that is flows or a wrong figure, and the data cannot say which:

| Ticker | Post stack | Post leverage | Post AUM | AUM now $M | Price move % | Now / post | Now / post, price removed |
|---|---|---|---|---:|---:|---:|---:|
| RSST | 100% US stocks + 100% MF | 2.0x | $563M | 521.66 | -5.1 | 0.93 | 0.98 |
| RSIT | 100% developed ex-US stocks + 100% MF | 2.0x | $78M | 80.52 | -4.3 | 1.03 | 1.08 |
| JPFP | 100% US large cap + systematic MF overlay | not disclosed | $146M | 139.05 | -8.4 | 0.95 | 1.04 |
| MATE | 100% S&P 500 + 100% AHL trend | 2.0x | $39M | 37.08 | -5.1 | 0.95 | 1.00 |
| SPXP | 100% S&P 500 + 100% Auspice trend | 2.0x | $18M | 17.57 | -5.5 | 0.98 | 1.03 |
| HOLD | 75% S&P 500 + 75% trend | 1.5x | $5M | 4.39 | -6.6 | 0.88 | 0.94 |
| DBAR | 30% US stocks + 100% DBMF-style MF | 1.3x | $4M | 3.57 | -4.5 | 0.89 | 0.93 |
| SMTJ | 80-100% Japan stocks + MF overlay | varies | $2M-86M* | 88.27 | — | — | — |
| RSSY | 100% US stocks + 100% futures yield/carry | 2.0x | $99M | 97.99 | -2.0 | 0.99 | 1.01 |
| RSBT | 100% bonds (~50 AGG / 50 GOVT) + 100% MF | 2.0x | $162M | 171.42 | -0.3 | 1.06 | 1.06 |
| RSBY | 100% bonds (~50 AGG / 50 GOVT) + 100% carry | 2.0x | $45M | 45.61 | +3.7 | 1.01 | 0.98 |
| RSBA | 100% Treasuries (2/5/10/20y ladder) + 100% merger arb | 2.0x | $53M | 51.29 | +1.0 | 0.97 | 0.96 |
| NTSX | 90% US large cap + 60% Treasury futures | 1.5x | $1.34B | 1,300.00 | -3.1 | 0.97 | 1.00 |
| RSSB | 100% global stocks + 100% Treasury ladder | 2.0x | $499M | 470.63 | -2.8 | 0.94 | 0.97 |
| NTSI | 90% developed ex-US + 60% Treasury futures | 1.5x | $490M | 482.96 | -2.4 | 0.99 | 1.01 |
| SPLS | ~100% S&P 500 + short-duration active bonds via swaps | >=1.0x | $90M | 48.65 | -5.5 | 0.54 | 0.57 |
| NTSE | 90% EM + 60% Treasury futures | 1.5x | $51M | 48.60 | -6.2 | 0.95 | 1.02 |
| LCTO | ~100% US large cap + ~55-60% munis | ~1.6x | $0.5M | 0.45 | -7.5 | 0.91 | 0.98 |
| NTSD | 90% US large cap + 60% international equity futures | 1.5x | $52M | 49.22 | -9.6 | 0.95 | 1.05 |
| WTLS | 90% US large cap + 90% long/short equity | 1.8x | $17M | 19.36 | -14.8 | 1.14 | 1.34 |
| GDE | 90% S&P 500 + 90% gold | 1.8x | $384M | 357.79 | -8.7 | 0.93 | 1.02 |
| GDMN | 90% gold miners + 90% gold | 1.8x | $145M | 126.72 | -7.9 | 0.87 | 0.95 |
| RSSX | 100% S&P 500 + 100% gold/bitcoin, inverse-vol weighted (~2:1 gold:BTC) | 2.0x | $103M | 25.37 | -13.5 | 0.25 | 0.28 |
| WDIG | ~85% metals miners + ~85% metals futures | ~1.7x | $3M | 2.85 | -18.1 | 0.95 | 1.16 |
| ALLW | ~72% global bonds + 44% equities + 42% linkers + 33% commodities | ~1.9x | $1.80B | 1,680.80 | -2.0 | 0.93 | 0.95 |
| RPAR | 25% equity + 35% Treasuries + 35% TIPS + 15% commodities + 10% gold | ~1.2x | $546M | 508.07 | -1.7 | 0.93 | 0.95 |
| ENDW | endowment-style ETFs (incl. MF) + 10y Treasury futures | 1.3-1.5x | $177M | 174.32 | -5.3 | 0.98 | 1.04 |
| GOLY | ~90% corp bonds + 100% gold + 100% commodities | ~2.9x | $67M | 55.08 | +0.9 | 0.82 | 0.82 |
| UPAR | levered RPAR | ~1.7x | $56M | 53.77 | -2.4 | 0.96 | 0.98 |
| WTIP | ~85% TIPS + ~80% commodity momentum basket + up to 10% bitcoin | ~1.7x | $26M | 24.22 | -2.6 | 0.93 | 0.96 |
| GDT | 90% TIPS + 90% gold | 1.8x | $11M | 9.94 | -3.5 | 0.90 | 0.94 |
| ESBG | 70% S&P 500 + 70% intermediate Treasuries + 70% gold | 2.1x | $2M | 1.71 | -7.3 | 0.85 | 0.92 |
| BTGD | 100% bitcoin + 100% gold | 2.0x | $40M | 23.38 | -38.8 | 0.58 | 0.96 |
| ISBG | 1x bitcoin + 1x gold + options income | ~2.0x | $7M | 4.25 | -45.9 | 0.61 | 1.12 |
| ISSB | 1x US stocks + 1x bitcoin + options income | ~2.0x | $2M | 1.17 | -51.0 | 0.58 | 1.19 |
| CTAP | 100% US stocks + 100% CTA | 2.0x | $152M | 120.24 | -13.1 | 0.79 | 0.91 |
| PRAE | tactical equity rotation + MF / vol-hedge alts | not disclosed | $14M | 13.04 | -7.0 | 0.93 | 1.00 |
| GMIX | filed (US equity + macro overlay) | — | filed | 41.68 | — | — | — |

- **RSSX.** $25.37M today (1,350,000 shares at a NAV of $18.79) against the post's $103M: ratio 0.25, 0.28 with the price move removed. The post's figure is not the issuer's, or the fund lost three quarters of its assets in four weeks; the data do not say which (the store's series ends 2026-11-27, so the price move is understated; the ratio stays near 0.3 either way).
- **SPLS.** $48.65M (the issuer, 2026-12-10) against $90M: 0.54, 0.57 with the price move removed. The fund is the PIMCO US Stocks PLUS Active Bond ETF, incepted 2026-01-15; the store's older series under SPLS is another listing.
- **Where price explains the gap, and where it does not.** GOLY stays at 0.82 with a price move of +0.9%, so about a fifth of its assets left; WTLS, WDIG, ISSB and ISBG end above the post's figure once price is removed (1.34, 1.16, 1.19, 1.12). BTGD, ISBG and ISSB fell 38.8%, 45.9% and 51.0% from 2026-11-12 to 2026-12-11; their ratios are 0.58, 0.61 and 0.58 before the move is removed and 0.96, 1.12 and 1.19 after. CTAP 0.79 becomes 0.91, WTLS 1.14 becomes 1.34.
- **RSBT and RSBY: bond sleeve.** The pages describe a broad US bond sleeve (Treasuries, broad bond ETFs such as SPAB, Treasury futures; duration of the Aggregate), not 50% AGG and 50% GOVT. Comment 7 was right.
- **GOLY.** The post lists a stack of about 90% corporate bonds, 100% gold and 100% commodities. The fund held that mandate only from 2025-01-05; its statistics here start on 2025-01-06.
- **HOLD.** The sub-adviser is PanAgora (comment 9 asked whether it was Altis); the 75% S&P 500 and 75% SG Trend weights are the fund's benchmark, not a stated notional.
- **Detail the pages do not carry.** RSBA's page names no 2/5/10/20-year ladder (Treasury futures, predominantly a ladder); CTAP's page still says the underlying CTA fund is "powered by Altis Partners", so the post's report that Altis left on 2026-08-31 is not confirmed from the issuer and the fund stays on the watchlist; SMTJ's issuer page shows no net assets (the aggregator shows $88.27M, above the post's range of $2M to $86M).
- **MATE and MAET (comments 9 and 14).** The issuer pages refused, so the equity leg of the UCITS twin (MSCI World, per the commenters) is not confirmed from the source and MATE's "AHL trend" is not named on the aggregator's page.

## Changelog

- **2026-12-14 (this revision).**
  - *New and passing the rule:* GMIX (BlackRock, launched 2026-11-17; the post listed it as filed; comment 12). The issuer states no leverage in prose, but its holdings file of 2026-12-11 shows stocks at 80% of net assets and gross notionals of 247% (futures) and 362% (swaps); the signed sum of the three, about 145%, nets long against short books and is not a leverage measure. It was first left out for the missing figure and added after the validation read found the holdings file.
  - *Added, not new:* WSLS launched on 2026-10-08, before the post, and is the small-cap counterpart of WTLS (comment 8).
  - *Filed:* RSGT is still not launched (485APOS of 2026-10-02, no 485BPOS through 2026-12-14; the issuer's site does not list it).
  - *Closed since 2026-11-13:* none found. Every fund of the list returned a live page with prices to 2026-12-11, and a web search for closures and launches of stacked funds in November and December 2026 returned nothing about them. This is a check by absence.
  - *Out of scope, named by the comments:* RGBM (Canada-listed, comment 6), PSLDX (a mutual fund, comment 10), Winton Trend Enhanced Global Equity (a fund, not an ETF, comment 11).
  - *Corrections:* the list above.
- **2026-11-13 (the post).** Rebuilt list: RSIT, JPFP, SPXP, DBAR, SMTJ, SPLS, LCTO, NTSD, WTLS, GDT, WDIG, ISBG, ISSB added; CTAP and PRAE moved to the watchlist; OOSB, OOQB, LQPE and WTIB closed; RSGT filed.

## Due diligence (Rule 6), read on 2026-12-14

Every fund on the list is covered, because the list is the recommendation. Net assets and expense ratios are the issuers' where the issuer's page showed them (Return Stacked, SSGA, PIMCO, Evoke, Harbor, Kurv, Simplify, First Trust, Strategy Shares, Cambria's expense table) and an aggregator's (stockanalysis.com, whose pages carry a "last checked 2026-12-12" stamp and no as-of date for net assets) where the issuer refused or showed none. The SEC links give the filing date of the document the stack and fees come from. No closure, liquidation, merger or manager-change notice appeared on any page read, apart from the facts below; this is a check by absence on the pages, not a news review.

- **RSST** ([issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rsst-return-stacked-us-stocks-managed-futures/); read 2026-12-14): net assets $521.7 million (as of 2026-12-10); expense ratio 0.99%; inception 2023-09-05. Stack: 100% US large-cap equity + 100% managed futures (trend; 30% top-down / 70% bottom-up replication).
- **RSIT** ([issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rsit-international-stocks-managed-futures/); read 2026-12-14): net assets $80.52 million (as of 2026-12-10); expense ratio 0.98%; inception 2026-05-06. Stack: 100% international large-cap equity (SPDW-type ETF plus MSCI EAFE futures) + 100% managed futures (trend).
- **JPFP** ([SEC 497K 2026-04-15](https://www.sec.gov/Archives/edgar/data/0001485894/000119312526156145/d435761d497k.htm); [stockanalysis](https://stockanalysis.com/etf/jpfp/); read 2026-12-14): net assets $139.1 million (as-of date not shown); expense ratio 0.59%; inception 2026-05-27. Stack: US large-cap equity (stocks and/or index futures) + managed futures (trend and systematic macro; up to 25% of assets in a Cayman subsidiary), full exposure to each; leg percentages not stated. Issuer page returned no fund content; AUM and inception from stockanalysis.
- **MATE** ([stockanalysis](https://stockanalysis.com/etf/mate/); read 2026-12-14): net assets $37.08 million (as-of date not shown); expense ratio 0.97%; inception 2025-12-16. Stack: US large-cap equity (IVV about 50% of holdings) + trend-following futures overlay; the page says the fund uses leverage to create 100% exposure to each strategy. Issuer page refused (HTTP 403). The page does not name AHL; the post's 'AHL trend' is not re-confirmed.
- **SPXP** ([stockanalysis](https://stockanalysis.com/etf/spxp/); read 2026-12-14): net assets $17.57 million (as-of date not shown); expense ratio 0.92%; inception 2026-10-07. Stack: 100% long S&P 500 E-mini futures + 100% managed futures (Auspice U.S. Equity Plus Trend index). Issuer page refused (HTTP 403). Under 60 sessions of history.
- **HOLD** ([issuer: harborcapital.com](https://harborcapital.com/etf/hold); read 2026-12-14): net assets $4.39 million (as of 2026-12-11); expense ratio 0.70 gross (the page labels it 'net expense ratio' but adds 'expense ratio shown is gross expenses'); inception 2025-08-13. Stack: equity beta + dynamic trend-following managed futures; the page's blended benchmark is 75% S&P 500 + 75% SG Trend Index - 50% T-bills. Sub-adviser is PanAgora, not Altis (the question in comment [9]).
- **DBAR** ([stockanalysis](https://stockanalysis.com/etf/dbar/); read 2026-12-14): net assets $3.57 million (as-of date not shown); expense ratio 0.86%; inception 2026-09-30. Stack: about 30% US equity (SPYM plus E-mini futures) + 100% DBi managed futures (stockanalysis holdings teaser). Issuer page (imgp.com/us) shows no fund data. Under 60 sessions of history.
- **SMTJ** ([issuer: synerafunds.com](https://synerafunds.com); [stockanalysis](https://stockanalysis.com/etf/smtj/); read 2026-12-14): net assets $88.27 million (as-of date not shown); expense ratio 0.86% (gross 2.01%) (waiver of 1.15 points until at least 2027-12-31); inception 2026-10-06. Stack: Japan equity portfolio + systematic futures strategy (long or short); leg sizes not stated. AUM known from one aggregator only; the post said it differs a lot between providers. Under 60 sessions of history.
- **RSSY** ([issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rssy-return-stacked-us-stocks-futures-yield/); read 2026-12-14): net assets $97.99 million (as of 2026-12-10); expense ratio 0.99%; inception 2024-05-28. Stack: 100% US large-cap equity + 100% futures yield (carry: long and short across commodities, currencies, bonds, equities).
- **RSBT** ([issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rsbt-return-stacked-bonds-managed-futures/); read 2026-12-14): net assets $171.4 million (as of 2026-12-10); expense ratio 1.01%; inception 2023-02-07. Stack: 100% broad US bonds (Treasuries, broad bond ETFs such as SPAB, Treasury futures; duration tracks the Bloomberg US Aggregate) + 100% managed futures. The bond sleeve is a broad US bond sleeve (page example: 75% SPDR Portfolio Aggregate Bond ETF + 25% Treasury futures), not 50% AGG / 50% GOVT.
- **RSBY** ([issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rsby-return-stacked-bonds-futures-yield/); read 2026-12-14): net assets $45.61 million (as of 2026-12-10); expense ratio 1.01%; inception 2024-08-20. Stack: 100% broad US bonds (same sleeve as RSBT) + 100% futures yield (carry). Same bond-sleeve correction as RSBT (comment [7]).
- **RSBA** ([issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rsba-return-stacked-bonds-merger-arbitrage/); read 2026-12-14): net assets $51.29 million (as of 2026-12-10); expense ratio 1.01%; inception 2024-12-17. Stack: 100% US Treasuries (predominantly a Treasury futures ladder; maturities not named) + 100% merger arbitrage (AlphaBeta Merger Arbitrage Index). The page names no 2/5/10/20-year ladder.
- **NTSX** ([SEC 497K 2026-10-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926013499/ntsx83126497k.htm); [stockanalysis](https://stockanalysis.com/etf/ntsx/); read 2026-12-14): net assets $1,300 million (as-of date not shown); expense ratio 0.22% (total annual fund operating expenses in the 497K; the aggregator shows 0.20%); inception 2018-08-02. Stack: about 90% US large-cap equity + Treasury futures of about 60% notional. Issuer page refused (HTTP 403); strategy and fees from the 497K, AUM from stockanalysis.
- **RSSB** ([issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rssb-return-stacked-global-stocks-bonds/); read 2026-12-14): net assets $470.6 million (as of 2026-12-10); expense ratio 0.39%; inception 2023-12-04. Stack: 100% global equities (market-cap weighted) + 100% US Treasury futures ladder (2-30 years; roughly equal 2y, 5y, 10y and Long Bond).
- **NTSI** ([SEC 497K 2026-10-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926013498/ntsi83126497k.htm); [stockanalysis](https://stockanalysis.com/etf/ntsi/); read 2026-12-14): net assets $483.0 million (as-of date not shown); expense ratio 0.28%; inception 2021-05-20. Stack: about 90% developed ex-US (and ex-Canada) equity + Treasury futures of about 60% notional. Issuer page refused (HTTP 403).
- **SPLS** ([issuer: pimco.com](https://www.pimco.com/us/en/investments/etf/pimco-us-stocks-plus-active-bond-exchange-traded-fund/usetf-usd); [SEC 497K 2026-10-30](https://www.sec.gov/Archives/edgar/data/0001450011/000119312526434039/d802771d497k.htm); read 2026-12-14): net assets $48.65 million (as of 2026-12-10); expense ratio 0.18% (gross 0.38%) (waiver of 0.20 points through 2027-10-31); inception 2026-01-15. Stack: about 98% S&P 500 through IVV + swaps and options on PIMCO active short-duration bond ETFs; the 497K says fixed income notional is expected at or above net assets. Name today: PIMCO US Stocks PLUS Active Bond ETF. The store carries an older SPLS series from 2016 (a different, earlier fund or listing); statistics start at 2026-01-16.
- **NTSE** ([SEC 497K 2026-10-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926013497/ntse83126497k.htm); [stockanalysis](https://stockanalysis.com/etf/ntse/); read 2026-12-14): net assets $48.60 million (as-of date not shown); expense ratio 0.34%; inception 2021-05-20. Stack: about 90% emerging-markets equity + Treasury futures of about 60% notional. Issuer page refused (HTTP 403).
- **LCTO** ([issuer: kurvinvest.com](https://www.kurvinvest.com/etf/lcto); read 2026-12-14): net assets $0.45 million (as of 2026-12-11); expense ratio 0.70% (gross 1.00%) (net 0.70% with acquired-fund fees (0.55% without); the page says the contractual cap ran through 2026-10-31, a date already past); inception 2026-07-06. Stack: US large-cap equity (ETFs and derivatives on them) backed by an income sleeve (municipal bonds, preferred securities); leg sizes not stated. Net assets of $0.45 million: closure risk.
- **NTSD** ([SEC 497K 2026-10-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926013496/ntsd83126497k.htm); [stockanalysis](https://stockanalysis.com/etf/ntsd/); read 2026-12-14): net assets $49.22 million (as-of date not shown); expense ratio 0.36%; inception 2026-03-19. Stack: US large-cap equity (90-100% of net assets) + international equity index futures of about 60% notional. Issuer page refused (HTTP 403).
- **WTLS** ([SEC 497K 2026-12-01](https://www.sec.gov/Archives/edgar/data/1350487/000121465926014926/wtls113026497k.htm); [stockanalysis](https://stockanalysis.com/etf/wtls/); read 2026-12-14): net assets $19.36 million (as-of date not shown); expense ratio 0.89%; inception 2026-01-22. Stack: about equal exposure to a long-only US large-cap strategy and a long/short US equity strategy (100% long, about 90% short). Issuer page refused (HTTP 403).
- **WSLS** ([SEC 497K 2026-12-01](https://www.sec.gov/Archives/edgar/data/1350487/000121465926014924/wsls1130263497k.htm); [stockanalysis](https://stockanalysis.com/etf/wsls/); read 2026-12-14): net assets not found; expense ratio 0.45%; inception 2026-10-08. Stack: about equal exposure to a long-only US small-cap strategy and a long/short US small-cap strategy (100% long, about 90% short). Missing from the post (comment [8]); same structure as WTLS in small caps. The 497K says the fund commenced operations on 2026-10-08 (first bar in the store 2026-10-12); the aggregator shows no AUM. Added to the list; not in the store before this study (yfinance sync, 44 bars).
- **GDE** ([SEC 497K 2026-09-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926012303/gde926497k.htm); [stockanalysis](https://stockanalysis.com/etf/gde/); read 2026-12-14): net assets $357.8 million (as-of date not shown); expense ratio 0.20%; inception 2022-03-17. Stack: US large-cap equity + US-listed gold futures, approximately equal exposure, rebalanced quarterly. Issuer page refused (HTTP 403).
- **GDMN** ([SEC 497K 2026-09-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926012304/gdmn926497k.htm); [stockanalysis](https://stockanalysis.com/etf/gdmn/); read 2026-12-14): net assets $126.7 million (as-of date not shown); expense ratio 0.45%; inception 2021-12-16. Stack: about 90% global gold-miner equities + gold futures of about 90% notional. Issuer page refused (HTTP 403).
- **RSSX** ([issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/rssx-return-stacked-us-stocks-gold-bitcoin/); read 2026-12-14): net assets $25.37 million (as of 2026-12-10); expense ratio 0.67%; inception 2025-05-29. Stack: 100% US large-cap equity + 100% gold/bitcoin (equal risk contribution; gold mostly through futures, bitcoin through ETFs, ETPs and futures). The post's $103M is not what the issuer shows (1,350,000 shares at a NAV of $18.79).
- **WDIG** ([SEC 497K 2026-09-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926012316/wdig926497k.htm); [stockanalysis](https://stockanalysis.com/etf/wdig/); read 2026-12-14): net assets $2.85 million (as-of date not shown); expense ratio 0.55%; inception 2026-05-07. Stack: about 90% strategic-metals and rare-earth miners + commodity-metals futures of about 90% notional. Issuer page refused (HTTP 403). Net assets under $3 million: closure risk.
- **ALLW** ([issuer: ssga.com](https://www.ssga.com/us/en/intermediary/etfs/spdr-bridgewater-all-weather-etf-allw); read 2026-12-14): net assets $1,681 million (as of 2026-12-10); expense ratio 0.85 gross (no waiver shown on the page); inception 2025-03-05. Stack: all-weather asset allocation as of 2026-12-10: global nominal bonds 70.49%, equities 43.04%, inflation-linked bonds 37.49%, commodities 32.37% (notional, in derivatives where needed).
- **RPAR** ([issuer: rparetf.com](https://rparetf.com/rpar); read 2026-12-14): net assets $508.1 million (as of 2026-12-11); expense ratio 0.52% (includes acquired-fund fees; 0.50% without); inception 2019-12-12. Stack: risk parity across equities, commodities, Treasuries and TIPS (holdings include gold through GLDM and Treasury futures); no target weights on the page.
- **ENDW** ([issuer: cambriafunds.com](https://cambriafunds.com/endw); [stockanalysis](https://stockanalysis.com/etf/endw/); read 2026-12-14): net assets $174.3 million (as-of date not shown); expense ratio 0.22% ('total expense ratio' on the page, net or gross not labelled); inception 2025-04-10. Stack: endowment-style mix of Cambria ETFs (value, yield, real estate, managed futures through MFUT and DBMF) plus 10-year Treasury futures (about 30% of assets).
- **GOLY** ([issuer: strategysharesetfs.com](https://strategysharesetfs.com/etfs/goly/); read 2026-12-14): net assets $55.08 million (as of 2026-12-09); expense ratio 0.90 gross; inception 2021-05-17. Stack: bond component (investment-grade corporate bond ETFs) + gold and commodity exposure through total-return swaps and a Cayman subsidiary. Strategy and name changed on 2025-01-05 (from Gold-Hedged Bond ETF), so the stack in the post exists only from then; statistics start at 2025-01-06. The page shows a NAV return of -35.83% year to date (to 2026-11-30).
- **UPAR** ([issuer: rparetf.com](https://rparetf.com/upar); read 2026-12-14): net assets $53.77 million (as of 2026-12-11); expense ratio 0.68% (includes acquired-fund fees; 0.66% without); inception 2022-01-03. Stack: levered version of RPAR: the same four asset classes with leverage (Treasury and Ultra Bond futures, gold, equity index futures); no target weights on the page.
- **WTIP** ([SEC 497K 2026-02-26](https://www.sec.gov/Archives/edgar/data/1350487/000121465926002569/wtip22626497k.htm); [stockanalysis](https://stockanalysis.com/etf/wtip/); read 2026-12-14): net assets $24.22 million (as-of date not shown); expense ratio 0.65% (gross 0.66%) (waiver of 0.01 point tied to the bitcoin ETP fee, through 2026-12-31); inception 2025-06-18. Stack: inflation-protected Treasuries (TIPS) + a basket of 15 to 20 commodity futures + up to 10% bitcoin (ETP and CME futures), through a Cayman subsidiary. Issuer page refused (HTTP 403). The 85% and 80% notionals of the post are not in the 497K.
- **GDT** ([SEC 497K 2026-09-30](https://www.sec.gov/Archives/edgar/data/1350487/000121465926012369/gdt926497k.htm); [stockanalysis](https://stockanalysis.com/etf/gdt/); read 2026-12-14): net assets $9.94 million (as-of date not shown); expense ratio 0.20%; inception 2026-01-22. Stack: TIPS (mostly under 5 years) + gold futures, approximately equal exposure, rebalanced quarterly (the aggregator's holdings show gold futures at 92%). Issuer page refused (HTTP 403). Net assets under $10 million.
- **ESBG** ([issuer: ftportfolios.com](https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker=ESBG); read 2026-12-14): net assets $1.71 million (as of 2026-12-11); expense ratio 0.95%; inception 2025-11-18. Stack: about 70% S&P 500 + 70% intermediate Treasuries + 70% gold (futures exposure on 2026-12-11: equities 66.88%, commodities 66.67%, interest rates 40.81%). Net assets of $1.7 million: closure risk. The 70/70/70 weights are the post's; the page shows only the futures exposure.
- **BTGD** ([issuer: quantifyfunds.com](https://quantifyfunds.com/stackedbitcoingoldetf/btgd/); [stockanalysis](https://stockanalysis.com/etf/btgd/); read 2026-12-14): net assets $23.38 million (as-of date not shown); expense ratio 1.09% (aggregator; net or gross not labelled); inception 2024-10-15. Stack: bitcoin strategy + gold strategy through futures and ETPs (Cayman subsidiary); 'exposure to two assets'. Issuer page gives stack and leverage only; ER, AUM and inception from the aggregator.
- **ISBG** ([issuer: quantifyfunds.com](https://quantifyfunds.com/optionsbasedincome/isbg/); [stockanalysis](https://stockanalysis.com/etf/isbg/); read 2026-12-14): net assets $4.25 million (as-of date not shown); expense ratio 1.14% (gross 1.29%) (fee waiver through at least 2027-03-31); inception 2026-01-20. Stack: $1 of bitcoin + $1 of gold exposure through long calls, income from short calls and puts.
- **ISSB** ([issuer: quantifyfunds.com](https://quantifyfunds.com/optionsbasedincome/issb/); [stockanalysis](https://stockanalysis.com/etf/issb/); read 2026-12-14): net assets $1.17 million (as-of date not shown); expense ratio 1.19% (gross 1.29%) (the page shows 1.19% but its waiver footnote says 1.14% through at least 2027-03-31); inception 2026-01-20. Stack: $1 of large-cap US stocks + $1 of bitcoin exposure through long calls, income from short calls and puts. Net assets of $1.2 million: closure risk.
- **CTAP** ([issuer: simplify.us](https://www.simplify.us/etfs/ctap-simplify-us-equity-plus-managed-futures-strategy-etf); read 2026-12-14): net assets $120.2 million (as of 2026-12-11); expense ratio 0.13% ('total annual operating expenses' on the page, no waiver line); inception 2025-12-08. Stack: 100% notional US large-cap equity + 100% notional managed futures (total-return swap on the Simplify Managed Futures Strategy ETF, CTA). The page still says CTA is 'powered by Altis Partners'; the post's report of Altis leaving (2026-08-31) is not on the page and was not re-confirmed.
- **PRAE** ([stockanalysis](https://stockanalysis.com/etf/prae/); read 2026-12-14): net assets $13.04 million (as-of date not shown); expense ratio 1.49%; inception 2023-12-19. Stack: tactical equity rotation (value, small-cap value, equal weight ETFs) + currency, VIX and other alternatives through futures (aggregator top holdings sum to 139%); leg sizes not disclosed. Issuer page unreachable (TLS handshake failure); the 2026-09-14 rename is not on the aggregator page.
- **NTSG / WGEC** (read 2026-12-14): Not verified today: the issuer pages refused (HTTP 403) and the aggregator has no page for these lines. The row repeats the post; no ER, AUM or inception was read. Outside the US-listed rule, so no store statistics.
- **NTSX / WTEF** (read 2026-12-14): Not verified today: the issuer pages refused (HTTP 403) and the aggregator has no page for these lines. The row repeats the post; no ER, AUM or inception was read. Outside the US-listed rule, so no store statistics.
- **NTSZ / WEEC** (read 2026-12-14): Not verified today: the issuer pages refused (HTTP 403) and the aggregator has no page for these lines. The row repeats the post; no ER, AUM or inception was read. Outside the US-listed rule, so no store statistics.
- **MAET** (read 2026-12-14): Not verified today: the issuer pages refused (HTTP 403) and the aggregator has no page for these lines. The row repeats the post; no ER, AUM or inception was read. Outside the US-listed rule, so no store statistics.
- **RSGT** (SEC EDGAR: 485APOS of 2026-10-02, no 485BPOS through 2026-12-14; [issuer: returnstackedetfs.com](https://www.returnstackedetfs.com/); read 2026-12-14): net assets not found; expense ratio not found; inception not found. Stack: 100% gold + 100% managed futures (per the post and comment [2]). Not launched on 2026-12-14: the issuer site does not list it, EDGAR shows only the 485APOS of 2026-10-02, and Yahoo has no data. The 75-day effectiveness of the 485APOS falls on about 2026-12-16. Re-check at the next update.
- **GMIX** ([issuer: ishares.com](https://www.ishares.com/us/products/354518/ishares-macro-alphabeta-active-etf); [issuer: ishares.com](https://www.ishares.com/us/products/354518/ishares-macro-alphabeta-active-etf/latest-holdings.csv); SEC 497K of 2026-10-20 (accession 0001193125-26-426804); read 2026-12-14): net assets $41.68 million (as of 2026-12-11); expense ratio 0.85%; inception 2026-11-17. Stack: US large-cap equity (about 80% of net assets in stocks) + a macro allocation through futures and swaps (global equity index, rates and credit-index exposure, with a Cayman subsidiary); leg sizes not stated. Launched after the post, which listed it as filed (US equity plus a macro overlay); comment 12 reported it. Passes the rule through the issuer's holdings file: gross notional of futures and swaps is several times net assets (the signed sum of equity, futures and swaps is about 145% of net assets, but long and short books offset, so that sum is not a leverage measure). First store bar 2026-11-18: under 60 sessions.

- **Closed (no due diligence):** OOSB, OOQB, LQPE, WTIB, closed before the post, per the post; not re-read.
- **Closure risk:** net assets under $10 million: HOLD, DBAR, LCTO, WDIG, GDT, ESBG, ISBG, ISSB. Fee waivers and caps to watch: WTIP's ends 2026-12-31, ISBG's and ISSB's 2027-03-31, SPLS's 2027-10-31, SMTJ's 2027-12-31; LCTO's cap ended 2026-10-31 according to its page. WSLS's net assets were not found.
- **Not verified:** the four UCITS lines (issuer pages refused, HTTP 403); the issuer pages of WisdomTree, Man (MATE), Direxion (SPXP), PlanRock (PRAE, TLS error), JPMorgan (JPFP, empty page), iMGP (DBAR) and Synera (SMTJ net assets); the % notionals of GDE, GDT, WTIP and WDIG beyond what the 497K states; the holdings of every fund; the NAV return figures; the Altis change at CTAP; the 2026-09-14 rename at PRAE.

## Conclusion / what I'd run

The list is right in structure and wrong in a handful of values, and the corrections matter more for the small funds than for the big ones: RSST, RSSB, NTSX, NTSI, GDE, GDMN, RPAR, RSSY and RSBT have $98 million to $1.3 billion and more than two years of record, while 8 listed funds have under $10 million and may close. As a record so far, most funds that stack equity on a trend or carry leg fell further than the S&P 500 (RSST -30.8% against -18.8%), the bond stacks lost money, and what beat SPY was gold (GDE, GDMN) and, by noise, ENDW. The windows run from 6 sessions to 8 years and are mostly one regime: a record, not a test of the idea. The catalog's use is the list and the leg table, not a ranking; the studies of this series (000, 001, 003) are where the choice between funds is argued. The next revision should re-check RSGT (its effectiveness date is about 2026-12-16), the fee-waiver expiries above and the funds under $10 million.

## Caveats

- **Price, not NAV.** The statistics are total returns of the store's adjusted price; the issuers quote NAV, and the size of the gap was not measured.
- **Short histories.** Windows differ by fund (from 6 to 2091 sessions), so CAGRs and drawdowns of two funds are not comparable unless the SPY columns of their windows are looked at; 5 funds are under 60 sessions.
- **Daily against weekly correlation.** The weekly figure is below the daily one for 9 funds (BTGD, ISBG, ISSB, NTSE among them), so out-of-step closes are not the whole story; neither column is a clean measure.
- **Aggregator facts.** AUM, ER and inception of most WisdomTree funds, MATE, SPXP, DBAR, JPFP, SMTJ, PRAE, ENDW, BTGD, ISBG and ISSB come from stockanalysis.com, whose pages show no as-of date for net assets; the 497K filings are from 2026-02-26 to 2026-12-01 and the fees can have moved since.
- **The legs of the regression are the issuers' description, not the holdings.** RSSY and RSBY have no carry leg in the store; PRAE's legs are a guess (the issuer does not disclose them), and its R-squared is a result of that guess.
- **Mandate changes.** GOLY's history before 2025-01-06 is another fund and was left out; SPLS's before 2026-01-16 is another listing. CTAP and PRAE stay on the watchlist: the stack on paper is not the stack back-tested at launch.
- **Funds closed or not launched** (OOSB, OOQB, LQPE, WTIB; RSGT) have no due diligence beyond the lines above.
- **The notional rule is applied with the post's judgment.** Many listed funds describe their legs but state no total (JPFP, SMTJ, LCTO, DBAR, WTLS, WSLS, RPAR, GOLY, WTIP, GDE, GDT among them) and stay because the post kept them; the figures in their rows are the issuer's wording, not a confirmed total above 100%.
- **`meta.yaml` is frozen before the run and still lists GMIX as excluded and outside the store.** The first validation read found the issuer's holdings file and GMIX was added in a later commit (the GMIX row, WSLS's inception date and GOLY's note in `catalog.yaml`; `run.py` gained the price-move column; a re-run); the text of `meta.yaml` was not changed.
- **No decision rule.** This is a catalog: it ranks nothing and no number here is a trading signal.

## Reproduce

```sh
systemd-run --user --scope -p MemoryMax=10G -p MemorySwapMax=0 uv run python studies/return-stacking/005-stacked-etf-catalog/src/run.py
uv run pytest -q -p no:cacheprovider studies/return-stacking/005-stacked-etf-catalog/tests
```

The run (a few seconds) writes `results/summary.json`, `results/tables.md`, `results/catalog.csv` and `assets/fig01` to `fig03`. Two runs give the same files byte for byte. The issuer facts are not computed: they are in `catalog.yaml`, read on 2026-12-14 from the pages named in each row; a new revision re-reads them and changes `meta.yaml`'s `as_of`.

## References

- Post: r/LETFs 1xv7ye3 (2026-11-13) and its 27 comments (corrections 6 to 14; the returns of comment 13).
- Issuer pages: returnstackedetfs.com (RSST, RSIT, RSSY, RSBT, RSBY, RSBA, RSSB, RSSX), SSGA (ALLW), PIMCO (SPLS), Evoke (RPAR, UPAR), Harbor (HOLD), Kurv (LCTO), Simplify (CTAP), First Trust (ESBG), Strategy Shares (GOLY), Cambria (ENDW), Quantify (BTGD, ISBG, ISSB), Synera (SMTJ), iShares (GMIX); SEC EDGAR 497K summary prospectuses of WisdomTree Trust (NTSX, NTSI, NTSE, NTSD, WTLS, WSLS, GDE, GDMN, WDIG, WTIP, GDT), JPMorgan (JPFP) and PIMCO (SPLS); stockanalysis.com for net assets and launch dates where the issuer gave none.
- Studies return-stacking/000, 001 and 003 (RSST, RSSX, GDE and the RSSY due diligence); static-leverage/000 (NTSX and GDE).

<!-- validation: Opus validator, two rounds (stage 6), verdict keep-draft. Numbers, code, tests and a sample of live issuer pages reproduced; the wording fixes of round 2 (GMIX leverage, price-move window, AUM-gap wording, source order) were applied and not re-read by a third round. -->
