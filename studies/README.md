# Studies

Generated from each REPORT.md frontmatter by `uv run python -m oq_tools.report.studies`; do not edit by hand.

## foundation

### infrastructure

- [foundation/000 · Where should market data live? Parquet vs DuckDB vs Postgres vs TimescaleDB vs SQLite on 57M real rows](foundation/000-market-storage-benchmark/REPORT.md) — published

### validation

- [foundation/001 · Can the backtest engine be trusted? Parity with a reference site and a cross-check against bt and vectorbt](foundation/001-engine-parity/REPORT.md) — published

### relative-equity

- [foundation/002 · Relative equity against the benchmark, and why the start date decides it](foundation/002-relative-equity-vs-benchmark/REPORT.md) — published

## static-leverage

### static-allocation

- [static-leverage/000 · NTSX+GDE against SPY, NTSX, GDE and SSO/ZROZ/GLD, and the managed-futures edit](static-leverage/000-ntsx-gde-shootout/REPORT.md) — published

### leverage

- [static-leverage/001 · Leveraged VT (1.5x, 2x, 3x) against VT, SPY and the NTSX+GDE stack](static-leverage/001-leveraged-vt/REPORT.md) — published
- [static-leverage/007 · I hold the S&P 500 and want more than $1 of exposure per $1: stack a diversifier or lever the S&P itself? The same-risk comparison, the break-even premium, ten Monte Carlo stress tests and the CART-F5 swap](static-leverage/007-spy-leverage-stack-vs-letf/REPORT.md) — published

### return-stacking

- [static-leverage/002 · Do B2, T1, B4 and L1 beat SPY on CAGR and max drawdown at once? Four static stacks, 1987-2026](static-leverage/002-beat-spy-static-stacks/REPORT.md) — published
- [static-leverage/003 · 10,626 static return-stacked mixes, the premium they borrow from the past, how overfit the best one is and 938 dynamic rules that lose, 2000-2026](static-leverage/003-return-stacking-10626-mixes/REPORT.md) — published
- [static-leverage/005 · Bitcoin, small-cap value and momentum satellites on a return-stacked stack: the drift, the tail rule and what the factors add, 2000-2026](static-leverage/005-satellites-btc-scv-momentum/REPORT.md) — published

### international-diversification

- [static-leverage/004 · US against ex-US stocks in rolling windows, 1970-2026: the premium as noise, and the global 60/30/10 as an applied test](static-leverage/004-ex-us-rolling-windows/REPORT.md) — published

### savings-rate

- [static-leverage/006 · Do you really need that much return? Contributions against returns on real history, with 2x, 3x, small-cap value, QQQ and NTSX+GDE](static-leverage/006-contributions-vs-returns/REPORT.md) — published

## return-stacking

### return-stacking

- [return-stacking/000 · The GDE/RSST dial, why NTSX drops, the 35/40/25 core and what account margin does to a 1.7x portfolio, 2000-2026](return-stacking/000-return-stacked-core/REPORT.md) — published
- [return-stacking/001 · RSSX rebuilt the way its prospectus says, against GDE and a 100/100 GDE: the short real period, the bitcoin stress and the 35% slot](return-stacking/001-rssx-vs-gde/REPORT.md) — published
- [return-stacking/003 · RSST vs RSSY: trend, carry or both? The live record since 2024, the carry premium that would justify the 50/50, and why there is no RSSYSIM](return-stacking/003-rsst-vs-rssy/REPORT.md) — published
- [return-stacking/004 · Return stacking, part 2: leveraged sleeves, the 15% tax, and how the SMA200 ±2% rule was picked without overfitting it, 2000-2026](return-stacking/004-return-stacking-part2/REPORT.md) — published
- [return-stacking/005 · The stacked-ETF catalog, revised: what the issuers' pages and filings say about 39 funds on 2026-12-14, how each has traded since launch, and how much of each leg the older ones carry](return-stacking/005-stacked-etf-catalog/REPORT.md) — draft

### factor-investing

- [return-stacking/002 · Momentum ETFs over 32 years and eight recipes, the 2026 crash, the 50/50 blend and quality as a new leg](return-stacking/002-factor-etfs-momentum-and-quality/REPORT.md) — published

## trend-sleeve

### moving-average

- [trend-sleeve/000 · The SPY 200-day +4%/−3% TQQQ rule against 762,960 alternatives: a point on a plateau, and a search that does not survive re-optimising](trend-sleeve/000-sma200-band-overfit/REPORT.md) — published
- [trend-sleeve/008 · Leveraged rotation, swept and counted: the SPY average is the better signal mostly before 2000, the best of 5,280 is a lucky pick, and the five-leg portfolio dies in the deflated Sharpe](trend-sleeve/008-lrs-sweep-and-overfit/REPORT.md) — published
- [trend-sleeve/009 · Do fees and taxes kill the leveraged rotation? Not the 3x SPY rotation: the tax costs 1.6 to 1.7 points a year, the US bracket matters less than the post's drag suggests, and the evidence stays thin](trend-sleeve/009-lrs-fees-and-taxes/REPORT.md) — published

### sleeve

- [trend-sleeve/001 · The 20% slice under verification: SMA200 ±2% on SPY into UPRO or IEF, 2000-2026. The signal is clean, the return comes from the long episodes, and the slice passes four of the five required gates alone against zero in 2000-2026](trend-sleeve/001-sleeve-verification/REPORT.md) — published
- [trend-sleeve/002 · The asset the 20% slice holds when it is off: IEF stays. RSBT is the best of the managed-futures exits, it does not pass, and with the real fund since 2023 it lost](trend-sleeve/002-sleeve-exit-asset/REPORT.md) — published
- [trend-sleeve/003 · The vehicle of the 3x in the 20% slice: UPRO stays. The modelled future gives back in tax what it saves in carry, and LEAPS on the real chain lose 0.41 points a year in the portfolio](trend-sleeve/003-sleeve-vehicle/REPORT.md) — published
- [trend-sleeve/004 · Three upgrades of the 20% slice, and none replaces the base: a window that follows the volatility loses to the fixed SMA200, MACRO adds 0.25 points in the portfolio but fails the gates, and Octa K6 only diversifies through what sits beside it](trend-sleeve/004-sleeve-signal-upgrades/REPORT.md) — published

### aroon

- [trend-sleeve/005 · Aroon(180) beats the SMA200 on the Nasdaq since 1986 and loses on the S&P before it: the page's 40.5% is reproduced, (180, 60) is the top cell of its grid on TQQQ only, and no Aroon rule replaces the base slice](trend-sleeve/005-aroon-vs-sma200/REPORT.md) — published

### leveraged-nasdaq

- [trend-sleeve/006 · A 3x Nasdaq-100 fund held for 20 years ends ahead of QQQ about half the time, trend rules win the history but not the simulations, and no QLD or TQQQ rule replaces the base slice](trend-sleeve/006-nasdaq-sleeve-horizon/REPORT.md) — published

### dip-buy

- [trend-sleeve/007 · The TQQQ SMA200 dip-buy and volatility shield replicates, beats QQQ in every overlapping 20-year Nasdaq window, and still does not replace the base slice: the QQQ exit and IEF help, a 4% band is picked by every criterion, and the drawdown fails the swap rule](trend-sleeve/007-tqqq-dipbuy-shield/REPORT.md) — published

### rotation

- [trend-sleeve/010 · Five leveraged-ETF rotation families in one search: the winner of the post stays near the top and is not overfit by PBO, but the deflated Sharpe fails at the honest n, the 95% relative-equity bar misses by 0.003 points, and QQQ is a harder benchmark than SPY in CAGR but not in Sortino over the whole window](trend-sleeve/010-letf-rotation-hunt/REPORT.md) — published
- [trend-sleeve/011 · Post #49's 13 QLD/TQQQ rotation rules rebuilt: the table reproduces (14 of 15 rows), but a one-day delay costs Quad K2, Octa K6 and the Rearm rules 2 to 14 points a year, the next open is worse than the same close for 11 of 13 rules, T-bills are the worst exit for all 7 on/off rules, and no rule passes the gates at the honest n](trend-sleeve/011-qld-tqqq-rotation/REPORT.md) — draft
- [trend-sleeve/012 · Sixty-five public leveraged-rotation and tactical-allocation rules against the SMA200 slice: none replaces it, because the two that win (MED41 and MED44, +2.9 and +3.2 points a year at P 0.99) pay for it with a drawdown 10 and 5 points deeper, and the family's best clears the SPA test (p 0.004) but not the deflated Sharpe at the honest n](trend-sleeve/012-public-rules-vs-sleeve/REPORT.md) — draft

### rebalancing

- [trend-sleeve/013 · GPA, RSI/volatility and Olympus against the SMA200 slice: none replaces it (0 of 16 swaps, the best +0.64 points a year at P 0.95 fails the bootstrap gate), the whole Olympus has a drawdown 9 points shallower than the final portfolio but its +1.34 points a year (P 0.80) come from one decade](trend-sleeve/013-gpa-olympus-vs-sma200/REPORT.md) — draft

### trend

- [trend-sleeve/014 · Adaptive Trend (TQQQ, TMF, volatility sizing) replicates, keeps its edge when every setting moves by 25%, and is the first rule of the series to pass the frozen swap rule at its registered fill: +3.5 points a year over the base slice at P 1.00 with a drawdown 1.9 points shallower. The pass depends on TMF, and the rule cannot be told apart from TAT-NDXDIP-MACRO](trend-sleeve/014-adaptive-trend/REPORT.md) — draft

## composer

### overfit

- [composer/000 · The better a public symphony's backtest, the worse what came after its last edit: the rebuild reproduces the decay (rank correlation -0.19, 85% beating QQQ before and 27% after), the next open and one session of delay cut the median CAGR from 54% to 39% and 25%, and the best backtest still passes all five gates](composer/000-composer-2000-symphonies/REPORT.md) — draft
- [composer/001 · One of 242 configurations is accepted for the leveraged Blend 4 (a lower-risk point), the best pure gain fails deflation (p = 0.998), and the move to M4UX adds +0.05 Sharpe that fails in synthetic markets (P = 0.455 against the M4X), two of five required gates and the window after the trees' last edit (0.65 against 0.91)](composer/001-blend4-to-m4ux/REPORT.md) — draft

## portfolio

### return-stacking

- [portfolio/000 · Return stacking, final part: the portfolio I'm actually running (30 RSST + 15 JPFP / 35 GDE / 20 UPRO on a 200-day SMA) and the 12 decisions that got me there, under one bar, 2000-2026](portfolio/000-return-stacking-final-portfolio/REPORT.md) — published
- [portfolio/001 · F5 against CART-UPRO: the portfolio without the leveraged slice, the one with it, and a weight search that finds nothing a fixed mix does not already give, 2000-2026](portfolio/001-f5-and-cart-upro/REPORT.md) — published
- [portfolio/005 · Return stacking back to 1968: with a managed-futures leg proxied by trend on commodities, bonds and currencies and calibrated three ways, the 45/35/20 portfolio earns 15.1% a year in 1968-87 against SPY's 9.5%, and both known weaknesses, 1980-82 and 1987, reproduce](portfolio/005-final-portfolio-1968-mf-proxy/REPORT.md) — draft

### core-sleeve

- [portfolio/002 · A 30% M4UX sleeve lifts a 55 GDE / 45 RSST core from 14.7% to 21.6% IRR after tax (1988-2026; 17.2% to 22.7% on real ETFs) with a shallower worst year on the long panel, but with no sleeve edge it beats the core in only 42% of 10-year paths, and the acceptance bootstrap (62.6%) and the tax rule of selling GDE against RSST (+12.6% tax, bar 20%) do not pass](portfolio/002-core-plus-m4ux/REPORT.md) — published
- [portfolio/006 · The tactical slice shoot-out: under a high-risk objective frozen before the run (the highest after-tax CAGR with the account's drawdown no deeper than -55% and P 0.95 over the M4UX), Aroon(180) at 30% wins by 0.1 point over Adaptive Trend on log volatility, a tie the data cannot separate, bought with a drawdown 7 points deeper](portfolio/006-tactical-sleeve-shootout/REPORT.md) — published
- [portfolio/007 · The account in use measured in full: 55 GDE / 45 RSST plus LOGVOL at 30% makes 23.2% a year after tax from 1988 (core alone 15.0%, SPY 11.3%) with a -37.4% drawdown, beats the core in every 10-year window, and no rebalancing rule beats the one in use at P 0.95; it fails the deflated Sharpe, and with no slice edge it beats the core in only a third of 20-year paths](portfolio/007-account-in-use/REPORT.md) — published

### monte-carlo

- [portfolio/003 · Reshuffling the same days 5,000 times: P1 and P2 beat SPY in 83% and 78% of the paths at the same Sharpe and a deeper tail, the current portfolio beats it in every path, and a portfolio allocator adds nothing over P1's assets but moves the current portfolio's return by up to 8 points](portfolio/003-montecarlo-stress/REPORT.md) — published

### glide-path

- [portfolio/004 · When should the stack come in? Return-stacked funds from month 1 or from year 13, over 323 rolling 30-year plans since 1970: entering early beats waiting, but from 1988 no path of the stack on a US core ends above plain equity in the median window](portfolio/004-glidepath-stack-timing/REPORT.md) — draft

## brazil

### currency

- [brazil/000 · Measured in reais, the 70/30 portfolio's worst drawdown is -25.7% against -31.9% in dollars and its IRR 29.6% against 23.9%; a bucket of IMA-B 5 costs 1.8 points of IRR and removes 2.5 points of drawdown per 10 points, ties with IMA-B and beats Treasuries (IEF, ZROZ) by 1.3 to 1.5 points of IRR and 9 to 13 points of drawdown, but it fails the deflated-Sharpe gate at the family's n of 3,021](brazil/000-brazilian-investor-brl/REPORT.md) — published
- [brazil/001 · From Brazil, the S&P 500 in reais returns 19.6% a year through IVVB11, 19.7% through VOO on the Inter global account, 19.9% through VOO on Interactive Brokers and 20.2% through the Irish CSPX; the post's IVVB11 win was VOO's missing dividends, the 30% withholding costs R$ 6,671 against R$ 1,427 for spread and IOF, and the edge of the cheap paths passes only 2 of 5 gates](brazil/001-ivvb11-vs-voo/REPORT.md) — draft

### geography

- [brazil/002 · Adding 20% of Brazil to the United States lowers the chance of a losing five-year stretch from 5.9% to 0.2% in dollars and adds 0.4 to 0.5 points a year over 2000-2026, but it wins only 35% of the ten-year races, the gain depends on the yearly rebalance, in reais the best mix is 50% EWZ and since 2015 it costs 0.9 points a year](brazil/002-us-vs-ewz/REPORT.md) — draft

### dividends

- [brazil/003 · Picking B3 stocks by dividend growth returned 5.6% a year over 2014-2026 against 9.4% for the Ibovespa and 10.1% for DIVO11, and the ranking behind it cannot be rebuilt from the exchange's own data](brazil/003-b3-dividend-growth/REPORT.md) — published

### trend

- [brazil/004 · A trend book on five Brazilian futures proxies returned 16.2% a year against 10.4% for the CDI over 2006-2026, fails three of the five gates, and none of carry, COPOM or skew passes them on top of it](brazil/004-br-macro-trend-book/REPORT.md) — published

### fixed-income

- [brazil/005 · Half in Brazilian inflation-linked bonds matched the S&P 500 in reais from 1996 (8.6% against 8.8% real a year) with half the volatility, but it lost 82% of the ten-year races that started from 2006 and, with monthly deposits, ended with 21% less](brazil/005-brazil-fixed-income-static/REPORT.md) — published
- [brazil/007 · Holding more Brazilian bonds when the real yield is high beat a fixed 40/60 and lost to a fixed 60/40; the yield forecast the bonds, and its slope on stocks in reais was negative](brazil/007-brazil-real-yield-tilt/REPORT.md) — published

### life-cycle

- [brazil/006 · With a Brazilian real rate of 3.5% to 5%, a 30-year saver's bad futures paid 27% to 71% more with inflation-linked bonds in the glide path than with 100% equity; a cheap Brazil, or history replayed, says the opposite](brazil/006-brazil-lifecycle-glide-path/REPORT.md) — published
