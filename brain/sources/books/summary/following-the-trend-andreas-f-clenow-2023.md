---
id: book-following-the-trend-andreas-f-clenow-2023
title: "Following the Trend: Diversified Managed Futures Trading (Second Edition)"
authors: "Andreas F. Clenow"
year: "2023"
topics: ["trend-following", "futures", "position-sizing", "risk-management", "diversification", "backtesting", "carry", "mean-reversion"]
source: {"pdf": "following-the-trend-andreas-f-clenow-2023.pdf", "sha256": "fcd93c122eff1f0c502d7c15df0460ec47dcc86264b4fca32d0cb2454ab39748", "pages": 339}
distilled: {"date": "2026-12-04", "input_sha256": "9d85a6e1773ecfe6e54be6f719e287cc3da95f4ab673d0b435f3ef1464dad998", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 8, "cost_usd": 2.345, "input_tokens": 279400, "output_tokens": 86234, "seconds": 566.846}
alerts: ["number '-20.1' (Trading return (%) in 2012) does not appear in the input", "number '-21.1' (Net-of-fees return (%) in 2012) does not appear in the input", "number '-8.75%' (Annualised carry, soybean May vs March 2019 contract) does not appear in the input"]
---

# Following the Trend: Diversified Managed Futures Trading (Second Edition)

Andreas F. Clenow, 2023

## TL;DR

- Most of the return of the big diversified CTAs can be replicated with a simple, unoptimised trend model: 100-day breakout entries, 50-day breakout exits, and a 50/100 EMA trend filter, run long and short on about 60-100 futures across five sectors. The edge comes from diversification and volatility-based sizing, not from the entry and exit rules. (p. 18, p. 67, p. 77, p. 92, p. 96)
- Size every position by ATR so that each one carries roughly the same theoretical daily P&L impact (risk factor 10-20 bp of equity). The risk factor works as a leverage dial: in the backtest Sharpe stays near 0.72 at every setting while drawdown scales, reaching -64.66% at 30 bp. Assume live drawdowns will be worse than the simulated ones. (p. 74, p. 96, p. 99, p. 321)
- Trend following's main value is crisis alpha. Its correlation with equities is low or slightly negative and turns negative in equity crashes (1990, 1998, 2000-03, 2008, 2020). The short side loses money on its own over time but supplies much of the gain in crises. In the backtest, a portfolio with 40-60% trend following and the rest in equities maximised Sharpe. (p. 110, p. 112, p. 116, p. 118, p. 127)
- Diversifying across styles may be the most valuable improvement. Combining trend following, a counter-trend dip-buying model and a term-structure (carry) model that uses no price history raised the backtested Sharpe from 0.72 to 1.29 and cut max drawdown to -23.8%. (p. 280, p. 282, p. 283)
- Backtest on individual contracts, building back-adjusted continuations on the fly for signals only. Load realistic costs. On launch day, take every position the model currently holds instead of waiting for fresh signals. Never optimise parameters to their peak; test different concepts instead. (p. 51, p. 53, p. 76, p. 279, p. 289, p. 322)
- Interest income and falling yields (long-bond trends) drove a large share of historical CTA returns. Both sources shrank as rates fell, which helps explain why trend following struggled from about 2012 to 2019. Rising rates should help it again. (p. 103, p. 104, p. 236, p. 320)

## Key concepts

### Diversified cross-asset trend following

- **Definition:** Systematic long/short positions in many futures markets across agriculture, energy/metals, currencies, equity indices and rates. Positions follow medium- to long-term trends, entering late and exiting late.
- **Intuition:** Most markets are trendless most of the time, but enough lasting moves occur somewhere to pay for many small losses. Win rates are often below 50% (as low as 30%), so winners must be much larger than losers.
- **When to use:** As a core absolute-return or diversifying strategy with enough capital to hold many markets (the author suggests at least US$1 million).
- **Where:** p. 25, p. 26, p. 77

### Volatility-parity (ATR) position sizing

- **Definition:** Number of contracts = risk factor × equity / (ATR × point value), fixed at entry and rounded down.
- **Intuition:** Each position gets a similar expected daily P&L impact, so high-volatility markets (equity indices) do not swamp low-volatility ones (STIRs).
- **When to use:** Any multi-market futures portfolio. Without it, the strategy is said to fail regardless of the rules.
- **Where:** p. 73, p. 74, p. 75, p. 132

### Trend filter

- **Definition:** Trade only in the direction of the longer trend, defined by a fast EMA above or below a slow EMA (50/100 in the core model, 40/80 in the counter-trend model).
- **Intuition:** Stops breakout signals from shorting pullbacks inside strong bull markets. It cuts trade count and whipsaw.
- **When to use:** Combined with breakout entries. In the backtest it raised return and Sharpe and lowered drawdown versus the plain breakout.
- **Where:** p. 78, p. 93, p. 94, p. 95

### Back-adjusted continuation series

- **Definition:** A series made by splicing contracts at roll dates and shifting all earlier history by the roll gap, so the latest price is real and trends are preserved.
- **Intuition:** Unadjusted spliced series contain artificial jumps that create false signals. Adjusted price levels are not tradeable prices, though.
- **When to use:** For computing indicators. Execution and P&L should use the actual individual contracts.
- **Where:** p. 50, p. 51, p. 52, p. 53

### Contango / backwardation and roll yield

- **Definition:** Contango means deferred contracts are priced above nearer ones; backwardation means they are priced below. As expiry nears, contracts converge to spot.
- **Intuition:** If spot stays flat, contango is a headwind for longs (bearish bias) and backwardation is a tailwind (bullish bias).
- **When to use:** Term-structure/carry signals and understanding continuation-series drift, for example natural gas.
- **Where:** p. 48, p. 57, p. 58, p. 267, p. 268, p. 269

### Crisis alpha

- **Definition:** The tendency to make money while traditional assets suffer.
- **Intuition:** Persistent selloffs in equities, rising bonds and falling commodities are trends that the model rides, mainly through the short side and long rates.
- **When to use:** To justify an allocation as an equity complement. Judge the strategy by correlation, not by absolute return in bull markets.
- **Where:** p. 109, p. 110, p. 112, p. 115

### Leverage vs risk

- **Definition:** Gross notional exposure (often over 1000% of NAV) is not a measure of risk, because volatility-based sizing gives low-volatility markets large notionals.
- **Intuition:** US$1 million of gold carries far more risk than US$1 million of Euribor. Up to 50 times the notional can be needed for equal risk.
- **When to use:** Explaining exposure to investors and regulators. Judge risk by volatility, VaR or risk-parity views.
- **Where:** p. 32, p. 64, p. 121, p. 122, p. 123, p. 124

### Style diversification

- **Definition:** Combining strategies with different return drivers (trend, counter-trend, curve/carry) in one portfolio.
- **Intuition:** Correlations between styles are moderate (counter-trend vs trend mostly 0.25-0.5), so the combined return per unit of volatility improves.
- **When to use:** Once a single-style model works and you want lower drawdowns or a product less like the average CTA.
- **Where:** p. 263, p. 280, p. 282

### Portfolio-level risk / correlation

- **Definition:** Measuring the joint risk of positions through covariance matrices or VaR, instead of sizing each position independently.
- **Intuition:** Many positions can be one macro bet (for example, risk-off). When they reverse together, actual risk far exceeds the intended risk.
- **When to use:** Before going live and at large AUM. Use log returns over several windows, and multi-day returns for markets that close at different times.
- **Where:** p. 277, p. 278, p. 279

### High-water mark and fee dampening

- **Definition:** The performance fee is charged only above the previous NAV peak. Above the HWM, the fee accrual absorbs part of gains and losses.
- **Intuition:** In a drawdown the damper disappears, so fund volatility rises. The manager may work for free for years.
- **When to use:** Business planning: the business should break even on management fees alone.
- **Where:** p. 106, p. 200, p. 294

### Going live with full model portfolio

- **Definition:** On day one, replicate every position the simulation currently holds, using sizes from the original signal dates.
- **Intuition:** Waiting for fresh signals is a discretionary override. It delays diversification and makes live results diverge from research.
- **When to use:** At launch of any diversified systematic strategy.
- **Where:** p. 132, p. 289, p. 322, p. 323

## Formulas

### True range

$$
TR_t = \max(H_t, C_{t-1}) - \min(L_t, C_{t-1})
$$

- $H_t$: high of day t
- $L_t$: low of day t
- $C_{t-1}$: previous close
- **Use:** Input to the ATR, which is an exponential moving average of TR.
- **Where:** p. 74

### ATR position size

$$
N = \left\lfloor \frac{k \cdot E}{ATR \cdot PV} \right\rfloor
$$

- $N$: number of contracts
- $k$: risk factor, e.g. 0.002 (20 bp) or 0.0015 in the core model
- $E$: account equity in account currency
- $ATR$: average true range (100-day in the basic models, 20-day in the core model), converted to account currency
- $PV$: contract point value
- **Use:** Volatility-parity sizing. The book prints 0.022 in the numerator, which conflicts with the 0.2% in its text.
- **Where:** p. 74, p. 75, p. 96

### Drawdown

$$
DD_t = \frac{V_t}{\max_{s \le t} V_s} - 1
$$

- $V_t$: portfolio value at t
- **Use:** Loss from the historical peak, used in the underwater plot and in risk planning.
- **Where:** p. 38

### Required recovery gain

$$
g = \frac{1}{1-d} - 1
$$

- $d$: drawdown as a positive fraction
- $g$: gain needed to recover
- **Use:** Shows the asymmetry: a 70% loss needs a 234% gain, and a 21% loss needs about 27%.
- **Where:** p. 99, p. 100, p. 200

### Sharpe ratio

$$
S = \frac{R - r_f}{\sigma_R}
$$

- $R$: annualised return
- $r_f$: risk-free rate (tables use zero)
- $\sigma_R$: annualised standard deviation of returns
- **Use:** Return per unit of risk. Above 0.5 is acceptable for systematic strategies. It penalises upside volatility.
- **Where:** p. 39, p. 89

### Sortino ratio

$$
So = \frac{R - R_{req}}{\sigma_{down}}
$$

- $R_{req}$: required or target return
- $\sigma_{down}$: downside deviation
- **Use:** Penalises only downside volatility.
- **Where:** p. 39

### Annualised carry (implied yield)

$$
y = \left(1 + \frac{F_{near} - F_{far}}{F_{far}}\right)^{365/D} - 1
$$

- $F_{near}$: price of the front contract
- $F_{far}$: price of the deferred contract
- $D$: days between the two expiries
- $y$: annualised roll yield (negative in contango)
- **Use:** Makes curve slopes comparable across expiries. Soybean example: (1-0.0152)^{365/61}-1 = -8.75%.
- **Where:** p. 269, p. 270

### Volatility-normalised pullback

$$
P_t = \frac{C_t - \max_{i \in [t-19,t]} C_i}{ATR_t}
$$

- $C_t$: close
- $\max C_i$: highest close of the last 20 days
- $ATR_t$: 20-day ATR; the book also mentions a 40-day standard deviation
- **Use:** Counter-trend entry fires when P_t \le -3.
- **Where:** p. 259, p. 260

### Log return

$$
r_t = \ln\left(\frac{P_t}{P_{t-h}}\right)
$$

- $P_t$: price or NAV
- $h$: horizon: 1 day, or e.g. 10 days to handle mismatched closing times
- **Use:** Input for correlations and covariances. Never correlate price levels.
- **Where:** p. 91, p. 278

### Futures P&L in base currency

$$
PnL_{base} = \frac{(P_{exit}-P_{entry}) \cdot PV \cdot N}{FX}
$$

- $PV$: point value
- $N$: contracts (signed)
- $FX$: exchange rate, quote currency per base currency, at conversion
- **Use:** FX exposure applies only to P&L, not to notional.
- **Where:** p. 44, p. 45, p. 62

### Additive back-adjustment

$$
P^{adj}_t = P_t + (P^{new}_\tau - P^{old}_\tau), \quad t < \tau
$$

- $\tau$: roll date
- $P^{new}_\tau, P^{old}_\tau$: closes of the new and old contracts on the roll date
- **Use:** Removes roll gaps from a continuation series (my formalisation of the book's method).
- **Where:** p. 51, p. 52

### Notional exposure

$$
X = \frac{N \cdot P \cdot PV \cdot FX}{NAV}
$$

- $N$: contracts
- $P$: futures price
- $PV$: point value
- $NAV$: portfolio value
- **Use:** Gross exposure = longs + shorts; net exposure = longs - shorts.
- **Where:** p. 121, p. 122

## Strategies

### Core trend-following model (filtered breakout)

- **Edge:** Captures the middle of persistent multi-month trends across uncorrelated futures sectors. It pays off especially in equity crises and when yields are falling.
- **Signals:** Trend filter: bullish if EMA50 > EMA100, bearish if below. Go long on a close at a new 100-day high while bullish; go short on a close at a new 100-day low while bearish. Exit longs at a 50-day low close or when the trend turns bearish; exit shorts at a 50-day high close or when the trend turns bullish. Act on the next day's open.
- **Parameters:** Daily data. Universe of about 70-100 liquid futures (agriculture, energy/metals, currencies, equity indices, rates). 20-day ATR sizing with a 15 bp daily target, size fixed at entry. No stop loss beyond the exits. Costs: US$1 commission plus US$1.5 exchange fee per contract, plus volume-based slippage. Excess cash in about 2-year government paper (65% of assets assumed).
- **Limitations:** Long flat periods: roughly 10 years sideways and losses in 2012, 2015, 2018 and 2019 in the backtest. Drawdowns of about 40% at 15 bp. Gaps go through exits (the heating oil example). No portfolio-level correlation control, so the number of positions (up to 54) and total risk vary. Fast single-theme reversals (2003, 2011, 2018) hurt it. Performance owes much to falling yields and to 2008. Short equity trades lose money on their own.
- **Where:** p. 94, p. 95, p. 96, p. 99, p. 103, p. 193, p. 222

### Dual EMA crossover (stop-and-reverse)

- **Edge:** Always positioned with the medium-term trend.
- **Signals:** Long when EMA50 > EMA100, short when below. Always in the market. Trade the day after the signal.
- **Parameters:** 50/100-day EMAs, 100-day ATR sizing at 20 bp, same universe and costs as the core model.
- **Limitations:** Whipsaws in sideways markets. Worst backtest drawdown -64.67%. Correlation with the breakout model is 0.89.
- **Where:** p. 82, p. 83, p. 86, p. 93

### Breakout model

- **Edge:** Enters trends after they have proven themselves through new extremes.
- **Signals:** Long on a close >= the highest close of the last 100 days; short on a close <= the lowest close of the last 100 days. Exit longs at a 50-day low close and shorts at a 50-day high close. Execute at the next open.
- **Parameters:** 100-day entry window, 50-day exit window. Not always in the market.
- **Limitations:** Can reverse against the main trend during pullbacks (it shorted the dot-com bull market). Worst backtest drawdown -47.19%.
- **Where:** p. 83, p. 86, p. 93, p. 94

### Counter-trend dip buying (long only)

- **Edge:** Buys volatility-normalised pullbacks inside established bull trends, roughly where trend followers get stopped out, and bets on the trend resuming.
- **Signals:** Regime filter: EMA40 > EMA80. Entry: the close falls 3 ATRs or more below the highest close of the last 20 days. Exit when EMA40 crosses below EMA80 (next day) or after 20 trading days.
- **Parameters:** 40/80 EMAs, 20-day high, 3 ATR threshold, 20-day holding period, ATR volatility-parity sizing. No stop and no profit target. Shorting rallies is excluded because it works poorly.
- **Limitations:** Crude exit and no risk management. Sudden sharp moves, attributed to less liquid contracts. Backtest drawdown -43.0%. Results are reported inconsistently: Sharpe 0.83 vs 0.89, and return 19.7 vs 14.7 in Table 9.2. The author presents it as a demonstration, not something to trade.
- **Where:** p. 258, p. 259, p. 260, p. 261, p. 262, p. 283

### Term-structure (curve) carry model, no time series

- **Edge:** Collects roll yield: short steep contango, long backwardation. It uses only the current futures curve.
- **Signals:** Each week, compute the annualised carry for every contract versus the front contract in each market and take the steepest liquid point. Short if annualised contango >= 15%; long if backwardation >= 7.5%. Hold one week, then recompute.
- **Parameters:** Weekly rebalance (one passage says monthly). Equal-sized positions with target gross exposure of 200%. No stops, indicators or optimisation. Backtest includes slippage and commissions but no fees.
- **Limitations:** Often needs less liquid deferred contracts, so capacity is limited (works for under about US$50 million, hard at a few hundred million). Wide spreads, so avoid market orders. The carry tailwind does not guarantee direction.
- **Where:** p. 270, p. 271, p. 272, p. 273, p. 281

### Equal-weight style-diversified portfolio

- **Edge:** Moderate correlations between trend, counter-trend and curve trading lower volatility and drawdown.
- **Signals:** Allocate 34% to trend following and 33% each to counter-trend and curve trading.
- **Parameters:** Monthly rebalancing (threshold triggers suggested in practice). Alternatives considered: overweight trend, underweight curve, or volatility-based weights.
- **Limitations:** The backtested Sharpe of 1.29 is theoretical and not to be expected live. The curve component limits scalability.
- **Where:** p. 282, p. 283

### ATR trailing stop (optional overlay)

- **Edge:** Cuts losses at a distance normalised for volatility.
- **Signals:** Trail a stop a fixed number of ATRs from the most favourable price since entry. Never move it away from price.
- **Parameters:** The first edition used 3 ATR.
- **Limitations:** Adds whipsaw and repeated stop-outs. It changes the return profile more than it improves it.
- **Where:** p. 284, p. 285

### Synthetic spread trend following

- **Edge:** Applies trend rules to the price difference between economically linked contracts (gold/silver, crack spread 3:2:1).
- **Signals:** Run standard trend rules on the spread series, holding one long leg and one short leg.
- **Parameters:** Only use pairs with a real economic link. Rebalance legs as they drift.
- **Limitations:** Low spread volatility needs large notionals and margin, which some brokers make unfundable. Coincidental relationships can decouple.
- **Where:** p. 276

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 17.4 | Annualised compound return (%), EMC Classic | Table 1.1 CTA track records, since January 1985; max DD -45.4, volatility 42.7 | live | p. 31 |
| -54.6 | Max drawdown (%) MSCI World TR | Table 1.1, from January 1988; annualised return 8.1 | live | p. 31 |
| 11.3 | Annualised return (%), Transtrend Enhanced | Table 1.1, since 1995; max DD -15.7, correlation to MSCI 0.01 | live | p. 31 |
| 17.90 | Compounded annual return (%) of the breakout model | Table 4.1, period said to start in 1992; worst DD -47.19, Sharpe 0.77 | backtest | p. 86 |
| 18.18 | Compounded annual return (%) of the EMA crossover model | Table 4.1; worst DD -64.67, volatility 28.65, Sharpe 0.73 | backtest | p. 86 |
| 4.95 | Compounded annual return (%), Barclay BTOP 50 | Table 4.1 benchmark; worst DD -17.30 | live | p. 86 |
| 0.89 | Correlation of monthly returns, EMA model vs breakout model | Table 4.3; EMA vs MSCI World -0.12, breakout vs MSCI -0.17 | backtest | p. 92 |
| 15.81 | Compounded annual return (%) of the core filtered model | Table 4.4; worst DD -39.43, Sharpe 0.70, vs breakout at 14.25/-47.19/0.62 | backtest | p. 95 |
| 25.94 | Annual return (%) at a 30 bp risk factor | Table 4.5; worst DD -64.66, volatility 49.57, Sharpe 0.71; at 7.5 bp: 8.88 return, -22.23 DD | backtest | p. 99 |
| 234% | Gain needed to recover a 70% loss | Drawdown asymmetry illustration | argument | p. 100 |
| 136.8 | Trading return (%) in 2008, before interest | Core strategy interest table; 138.7 including interest | backtest | p. 104 |
| -20.1 | Trading return (%) in 2012 | Core strategy, worst year in the 2002-2021 table | backtest | p. 104 |
| -2.13 | Annualised return (%) attributed to the short side | Table 5.2, since 2001; long side 20.37, total 18.24, short-side max DD -54.27 | backtest | p. 116 |
| 7.97 | Yearly average return contribution (%) of rates | Table 5.3 sector attribution; agriculture 5.58, equities 4.11, currencies 0.33, non-agriculture 0.26 | backtest | p. 119 |
| 1353% | Gross notional exposure | Example core portfolio on 21 May 2009, 40 positions; net 1233%, driven by STIRs | backtest | p. 121 |
| 0.96 | Sharpe ratio of a 50% futures / 50% S&P 500 TR mix | Table 5.5, monthly rebalancing; 100% futures 0.68, 0% futures 0.55 | backtest | p. 127 |
| 13.3% | Annualised return after all fees, 2002-2021 | Hypothetical US$10 million fund with 1.5% management and 15% performance fees grew to about US$121 million | backtest | p. 254 |
| 114.9 | Net-of-fees return (%) in 2008 | Table 6.81, simulated fund | backtest | p. 254 |
| -21.1 | Net-of-fees return (%) in 2012 | Table 6.81, simulated fund | backtest | p. 254 |
| 19.7 | Annualised return (%) of the counter-trend model | Table 7.1; max DD -43.0, Sharpe 0.83, 60.8% profitable months; no fees | backtest | p. 262 |
| 25.4 | Annualised return (%) of the curve trading model | Table 9.1; max DD -39.2, Sharpe 0.90 | backtest | p. 282 |
| 1.29 | Sharpe ratio of the combined three-style portfolio | Table 9.2; return 27.3, max DD -23.8, volatility 20.2 | backtest | p. 283 |
| -8.75% | Annualised carry, soybean May vs March 2019 contract | Term-structure worked example | argument | p. 270 |
| less than 16% | Share of US domestic equity funds beating their benchmark in 2011 | SPIVA 2011 | live | p. 29 |
| 20% | Long-term annualised return of the very best traders | Author's view of world-class long-term performance | argument | p. 311 |

## Limitations

- Every strategy result is an after-the-fact backtest that the author designed as a teaching tool. He warns not to trade the rules without your own replication. (p. 97, p. 251, p. 297)
- The figures are internally inconsistent: the sizing formula prints 0.022 against 0.2% in the text; breakout return is 24.5% in the text vs 17.90 in the table; the counter-trend Sharpe is 0.83 vs 0.89; Table 5.1 shows 207.4% for 2008 against 136.8% elsewhere; Table 4.4's period is ambiguous. (p. 74, p. 88, p. 95, p. 111, p. 262)
- Historical returns depend heavily on decades of falling yields (long bonds) and on interest on excess cash. Neither is likely to repeat to the same degree. (p. 104, p. 118, p. 236, p. 320)
- Sizing is per position, with no portfolio-level correlation or risk control. Correlated themes can make actual risk far exceed intended risk. (p. 222, p. 277, p. 278)
- Daily-bar models are exposed to gaps through exits and to fast risk-on/risk-off reversals. In 2008, daily swings of 20% would have been possible without intervention. (p. 174, p. 175, p. 193, p. 236)
- Drawdowns can be long. The backtest shows years of flat performance, and the strategy only kept pace with equities after 2012. Launch timing can end a manager's career. (p. 98, p. 197, p. 236, p. 253, p. 321)
- Capital requirements are high: below roughly US$1 million, contract indivisibility breaks diversification. The curve model's capacity is limited by the liquidity of deferred contracts. (p. 273, p. 288)
- Trend following does not transfer to single stocks or ETFs. Stock versions become beta-dependent momentum, and ETF leverage is expensive. (p. 305, p. 306, p. 307, p. 308)

## Quotes

> "The buy and sell rules are the least important part of a strategy" (p. 18)

> "Strategies are easy. Sticking with them in reality is a whole different ball game." (p. 24)

> "Survival must always be the first priority" (p. 321)

## Glossary

- **CTA**: Commodity Trading Advisor. A US regulatory term commonly used for managed-futures trend followers.
- **ATR**: Average True Range: a moving average of the true range, used as the volatility proxy for sizing and stops.
- **Risk factor**: Target theoretical daily P&L impact per position as a fraction of equity (e.g. 0.15%).
- **Contango**: Term structure in which deferred contracts are priced above nearer ones.
- **Backwardation**: Term structure in which deferred contracts are priced below nearer ones.
- **Back-adjustment**: Shifting historical prices at each roll to remove gaps between contracts in a continuation series.
- **First notice day**: Date when a deliverable contract can trigger delivery. Positions must be rolled before it.
- **Open interest**: Number of contracts outstanding in a delivery month. Used to pick the liquid contract for rolling.
- **STIR**: Short-term interest rate future, e.g. Eurodollar or Euribor. Very low volatility, so it needs large notionals.
- **Crisis alpha**: Positive returns during crises in traditional asset markets.
- **High-water mark**: Previous peak NAV. Performance fees are charged only on gains above it.
- **Margin-to-equity**: Initial margin used as a share of account equity. Typically 10-20% for the core strategy.
- **Crack spread**: Refinery margin spread between crude and its products, usually traded 3:2:1.
- **Underwater plot**: Chart of drawdown from the running peak over time.
