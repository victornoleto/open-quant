---
id: book-stocks-on-the-move-andreas-f-clenow-2015
title: "Stocks on the Move: Beating the Market with Hedge Fund Momentum Strategies"
authors: "Andreas F. Clenow"
year: "2015"
topics: ["momentum", "position-sizing", "regime-detection", "backtesting", "systematic-trading", "trend-following", "portfolio-construction", "risk-management"]
source: {"pdf": "stocks-on-the-move-andreas-f-clenow-2015.pdf", "sha256": "207bda5f6bdc6242f9c991bd349001e0419250cb23a531eb030788b24d5352f6", "pages": 249}
distilled: {"date": "2026-12-04", "input_sha256": "63a924eae28985c12410262a5578826de56eb3ae0b7fe05050803867b9170f24", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 4, "cost_usd": 0.9022, "input_tokens": 114840, "output_tokens": 29758, "seconds": 213.515}
alerts: ["number '-3%' (2002 strategy return vs index -22%) is not on p. 139 or the page next to them"]
---

# Stocks on the Move: Beating the Market with Hedge Fund Momentum Strategies

Andreas F. Clenow, 2015

## TL;DR

- Classic long/short futures-style trend following (50/100 day MA filter, 50 day breakouts, 3 ATR trailing stop) loses money on S&P 500 stocks. The long-only version makes money but trails the S&P 500 total return index. The author's diagnosis is that stocks are highly correlated with each other and that shorting stocks does not pay. (p. 36, p. 42, p. 46, p. 49)
- Rank stocks by the annualized 90 day exponential regression slope multiplied by R². This rewards steady percentage trends and pushes down stocks whose gains came from one jump. Disqualify any stock below its 100 day moving average or with a move larger than 15% in the last 90 days. (p. 70, p. 73, p. 82)
- Size by risk, not by cash. Shares = account value × 0.001 / ATR(20), so each stock has about 10 bp of expected daily impact, which usually gives 20 to 30 holdings. Re-size every second week because volatility changes over time. (p. 88, p. 91, p. 228)
- Use a market regime filter: open new positions only while the S&P 500 is above its 200 day moving average. The filter does not force any sales. In the backtest it stopped the strategy from losing more than 50% in 2008. (p. 65, p. 66, p. 218)
- A realistic backtest needs point-in-time index membership, delisted stocks and data adjusted for dividends (total return). Without them, survivorship bias and false price drops on ex-dividend days distort momentum results. (p. 22, p. 23, p. 26, p. 239)
- Robustness checks: regression windows of 60, 120 and 240 days and simpler rankings give similar results. Risk-parity weighting of all 500 stocks, and even random 50-stock risk-parity portfolios, beat the cap-weighted index in the backtests. (p. 222, p. 224, p. 227, p. 234)

## Key concepts

### Momentum effect

- **Definition:** Stocks that have risen strongly tend to keep rising for a while, and the fastest risers tend to keep beating the rest.
- **Intuition:** The author attributes it to human behaviour: overreaction, underreaction and attention feedback loops.
- **When to use:** For selecting stocks in bull or normal markets. It helps little in bear markets, where all stocks fall together.
- **Where:** p. 7, p. 58, p. 60

### Trend following vs equity momentum

- **Definition:** Trend following trades long and short across diversified futures and exits on trailing stops. Equity momentum is long-only, ranks stocks relative to each other and exits on loss of relative strength.
- **Intuition:** Trend following needs uncorrelated markets. Stocks are homogeneous, and their shorts suffer violent bear-market rallies.
- **When to use:** Use futures trend following for multi-asset portfolios and relative momentum ranking for single-country equity portfolios.
- **Where:** p. 35, p. 36, p. 56

### Market regime filter

- **Definition:** New buys are allowed only while the S&P 500 is above its 200 day moving average. Existing positions are not sold because of the filter.
- **Intuition:** Correlations approach 1 in bear markets, so momentum gives no protection. As holdings exit and are not replaced, exposure falls gradually.
- **When to use:** In any long-only equity strategy. The exact long-term trend measure matters little.
- **Where:** p. 64, p. 65, p. 66, p. 220

### Volatility-adjusted momentum score

- **Definition:** Annualized slope of a regression of log price on time over 90 days, multiplied by the regression R².
- **Intuition:** It measures percentage trend in a way that is comparable across price levels, and penalizes erratic paths and one-off jumps.
- **When to use:** Ranking a large universe for medium-term momentum.
- **Where:** p. 70, p. 73, p. 225

### Risk parity position sizing

- **Definition:** Weight each position inversely to its ATR so that every stock has a similar expected daily impact on the portfolio.
- **Intuition:** With equal weights, the most volatile names would dominate profit and loss.
- **When to use:** For every position, both at entry and at the periodic re-sizing.
- **Where:** p. 83, p. 86, p. 221

### Survivorship bias in index backtests

- **Definition:** Testing on today's index members makes results look too good, because indexes add winners and drop losers.
- **Intuition:** Indexes are themselves long-term momentum systems, so today's members are survivors by construction.
- **When to use:** In any stock-universe backtest: use point-in-time membership and include delisted stocks.
- **Where:** p. 21, p. 22, p. 23

### Total return adjustment

- **Definition:** Back-adjust prices for splits and for cash dividends, assuming dividends are reinvested.
- **Intuition:** Unadjusted data shows false drops on ex-dividend days and ranks dividend payers too low.
- **When to use:** Long-term momentum tests and benchmark comparisons. Compare against the total return index, not the price index.
- **Where:** p. 23, p. 25, p. 26, p. 49

### Inverse/leveraged ETF decay

- **Definition:** Daily-rebalanced short and double-short ETFs lose value in markets that oscillate without trending.
- **Intuition:** Over periods longer than a day they behave like short-volatility (gamma) positions rather than directional (delta) bets.
- **When to use:** As a reason to avoid enhanced or inverse ETFs for longer holding periods.
- **Where:** p. 14, p. 16

## Formulas

### Exponential regression

$$
\ln P_t = a + b\,t
$$

- $P_t$: dividend-adjusted close on day t
- $a$: intercept
- $b$: slope of log price per trading day
- $t$: day index within the 90 day window
- **Use:** Estimates the average daily percentage trend.
- **Where:** p. 70, p. 77

### Annualized slope

$$
S_{ann} = \left(e^{b}\right)^{250} - 1
$$

- $b$: daily log-regression slope
- $250$: trading days per year
- $S_{ann}$: annualized slope expressed as a gain
- **Use:** Makes the slope readable. It is not a forecast. The minus 1 is an editorial addition; the book describes exponentiating and raising to the power 250.
- **Where:** p. 70, p. 77

### Momentum score

$$
\text{Score} = S_{ann} \times R^2
$$

- $S_{ann}$: annualized 90 day exponential regression slope
- $R^2$: coefficient of determination of the regression (0 to 1)
- **Use:** Sort key for the ranking.
- **Where:** p. 73, p. 98

### Position size

$$
\text{Shares} = \left\lfloor \frac{V \times r}{\text{ATR}_{20}} \right\rfloor
$$

- $V$: current account value
- $r$: risk factor, 0.001 (10 bp)
- $\text{ATR}_{20}$: 20 day average true range in dollars
- **Use:** Risk-parity share count, rounded down.
- **Where:** p. 88, p. 89, p. 98

### Regime filter

$$
\text{BuyAllowed}_t = \mathbb{1}[I_t > \text{MA}_{200}(I)_t]
$$

- $I_t$: S&P 500 level
- $\text{MA}_{200}$: 200 day moving average (averaging type not stated)
- **Use:** Gates new purchases only.
- **Where:** p. 65, p. 98

### Split adjustment

$$
P^{adj}_t = P_t \times \frac{1}{k},\; t < t_{split}
$$

- $P_t$: raw price before the split
- $k$: split ratio (7 for Apple 2014, factor 0.142857)
- **Use:** Removes false price gaps at splits.
- **Where:** p. 23

### Market capitalization

$$
\text{MC} = N_{shares} \times P
$$

- $N_{shares}$: shares outstanding
- $P$: share price
- **Use:** Basis of index weighting and index eligibility.
- **Where:** p. 30

## Strategies

### Clenow S&P 500 momentum (core strategy)

- **Edge:** Medium-term cross-sectional momentum in smooth trends, combined with risk-parity sizing and a market regime filter that leaves stocks during bear markets.
- **Signals:** Rank point-in-time S&P 500 members by 90 day annualized exponential slope × R². A stock qualifies only if it closes above its 100 day MA and has had no move larger than 15% in the past 90 days. New buys only while the S&P 500 is above its 200 day MA. Sell if the stock drops out of the top 100 (top 20%), falls below its 100 day MA, has a gap larger than 15%, or leaves the index. There are no stop losses.
- **Parameters:** Trade once a week on Wednesday, using daily data. Shares = account value × 0.001 / ATR(20). Buy from the top of the ranking until cash runs out (typically 20 to 30 stocks). Re-size positions every second Wednesday, optionally only when the deviation exceeds 5%. Start fully invested at once if the regime filter allows. No leverage. Keep idle cash in money market funds or T-bills. For S&P 1500 universes, use a top 10% or 5% cutoff instead.
- **Limitations:** Long only with high beta. Whipsaws around the 200 day MA (2005, 2006, 2010, 2011, 2014). Re-enters late after V-shaped recoveries (2009). Can lose and underperform in the same year (2011). Months spent in cash are psychologically hard. Results are simulations only; costs and slippage are not discussed in the text.
- **Where:** p. 82, p. 88, p. 95, p. 96, p. 98, p. 99, p. 243

### Futures-style trend following applied to stocks (rejected)

- **Edge:** None on stocks. On 70 diversified futures markets it earned about 17% CAGR.
- **Signals:** Trend is up if the 50 day MA is above the 100 day MA. Go long on a 50 day high in an uptrend and short on a 50 day low in a downtrend. Exit on a trailing stop of 3 ATR.
- **Parameters:** ATR-based risk-parity sizing. Point-in-time S&P 500 universe from 2000 to 2014.
- **Limitations:** The long/short stock version lost almost 30% before commissions. Hundreds of parameter variations did not fix it. The long-only version trails the S&P 500 total return index.
- **Where:** p. 40, p. 42, p. 46, p. 49

### All-time-high breakout (Wilcox & Crittenden replication)

- **Edge:** Momentum stocks outperform in normal and strong markets.
- **Signals:** Buy S&P 500 stocks that make a new all-time high, if cash is available. Exit the day after a close below a trailing stop of 10 × ATR.
- **Parameters:** 50 day ATR (the original used 40 days). Equal initial risk. No leverage and no rebalancing.
- **Limitations:** Selection is effectively arbitrary (the first breakout gets the cash). Stocks that stall stay in the portfolio and tie up capital. Exposure rebuilds slowly after crashes. Losses in 2000 to 2003 were about the same as the market's.
- **Where:** p. 50, p. 51, p. 53

### Inverse-volatility weighted S&P 500

- **Edge:** Gives small caps the same risk weight as mega caps, removing the cap-weighting bias.
- **Signals:** Hold all index constituents, weighted inversely to volatility.
- **Parameters:** Re-weight monthly and whenever stocks join or leave the index.
- **Limitations:** Still lost about half in 2008. Holding 500 positions is impractical.
- **Where:** p. 222, p. 223

### Random risk-parity portfolios (benchmark)

- **Edge:** Equal risk weighting compared with cap weighting.
- **Signals:** At each month start, sell everything and buy 50 random S&P 500 constituents.
- **Parameters:** ATR risk parity. A few hundred runs.
- **Limitations:** Not a recommendation. The index can lead over short periods.
- **Where:** p. 234, p. 236

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 77.53% | share of all US mutual funds failing to beat their benchmark over 3 years | SPIVA, periods ended Dec. 31, 2013 | live | p. 11 |
| 17% | compound annual return, futures trend model | 70 futures markets across all asset classes | backtest | p. 40 |
| 27% | maximum drawdown, futures trend model | 70 futures markets | backtest | p. 40 |
| 30% | loss (almost) of long/short trend following on stocks, before commissions | point-in-time S&P 500, 2000 to end of 2014 | backtest | p. 42 |
| 10% | annualized gain (nearly), Apple single-stock trend following with 3 ATR stop | Apple, chosen in hindsight; maximum loss 48% | backtest | p. 54 |
| 26% | annualized return, Apple buy and hold | same period; a 6 ATR stop gave 15% with 60% losses | backtest | p. 54 |
| 12% | annualized return (over 12%), momentum strategy | S&P 500 stocks over a 16 year period (1999 to 2014); the market returned 5% per year | backtest | p. 115 |
| 24% | maximum drawdown, momentum strategy | 16 year simulation | backtest | p. 115 |
| 55% | maximum drawdown, S&P 500 total return index | same period | backtest | p. 115 |
| 40% | 1999 return (over 40%) vs index +20% | year-by-year simulation | backtest | p. 124 |
| -3% | 2002 strategy return vs index -22% | year-by-year simulation | backtest | p. 139 |
| 42% | 2003 return vs index 28% | year-by-year simulation | backtest | p. 145 |
| $188 | cumulative profit on $100 since start of 1999 vs index loss of $15 | end of 2008 | backtest | p. 182 |
| 37 percent | 2013 return (over) | year-by-year simulation | backtest | p. 207 |
| +24% | 2014 return vs S&P 500 about +14% | year-by-year simulation | backtest | p. 214 |
| 50% | loss (over) in 2008 of the strategy without the index filter | robustness test | backtest | p. 218 |
| 0.001 | risk factor (10 basis points of daily impact per stock) | position sizing | argument | p. 88 |
| 15% | maximum single move allowed in 90 days before disqualification | ranking filter | argument | p. 82 |

## Limitations

- All performance figures are the author's own simulations. Most tables and charts are images, so detailed statistics are not available in the text. (p. 115, p. 218)
- Commissions, slippage and taxes are not discussed for the momentum backtest. The author also has a commercial interest in attracting asset management clients. (p. 8, p. 113)
- The strategy is long only and highly correlated with equities. It has whipsaws around the 200 day MA, re-enters late after V-shaped rebounds, and had losing and underperforming years (2006, 2011). (p. 165, p. 187, p. 197)
- The claim that stop losses would hurt is not supported by a test. (p. 94)
- Only tested on the S&P 500 in USD. Mid caps, small caps and multi-currency universes are left as suggested research. (p. 231, p. 243)
- The text gives inconsistent 2008 figures (-8% and -10%) and inconsistent names (Java vs Oracle). (p. 109, p. 180, p. 183)

## Quotes

> "volatility is the currency that we use to buy performance" (p. 68)

> "outperform in bull markets, defend in bear markets" (p. 153)

> "No one ever got fired for buying IBM" (p. 11)

## Glossary

- **ATR**: Average true range: the average over N days of the larger of the day's high-low range and the move from the previous close.
- **Tracking error**: Deviation of a fund's daily returns from its benchmark's daily returns.
- **Total return index**: Index that includes reinvested dividends, unlike a price index.
- **GICS**: Four-level sector classification (sector, industry group, industry, sub-industry), with ten sectors.
- **Risk factor**: Target daily portfolio impact per position, set to 10 bp.
- **R²**: Coefficient of determination, measuring how well the regression line fits prices.
- **SPIVA**: S&P scorecard comparing active funds with their benchmarks.
- **Survivorship bias**: Inflated backtest results caused by using only the stocks that survived to the present.
