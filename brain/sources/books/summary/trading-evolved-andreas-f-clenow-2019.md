---
id: book-trading-evolved-andreas-f-clenow-2019
title: "Trading Evolved: Anyone can Build Killer Trading Strategies in Python (book version 1.1)"
authors: "Andreas F. Clenow (guest chapter by Robert Carver)"
year: "2019"
topics: ["trend-following", "momentum", "carry", "futures", "backtesting", "position-sizing", "portfolio-construction", "statistical-testing"]
source: {"pdf": "trading-evolved-andreas-f-clenow-2019.pdf", "sha256": "5094bcdd0377c5cb396a31285cdd4e07f51177aba98a1719fe157269ef0c60d0", "pages": 480}
distilled: {"date": "2026-12-04", "input_sha256": "296d92966998391289923c0fef24c72c07d6b6d693ad8e2a856ee2282ab91cb1", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 9, "cost_usd": 2.5495, "input_tokens": 317134, "output_tokens": 91372, "seconds": 630.371}
alerts: ["copied from the source: cl ho rb ng gc lc _c _s _w sb hg ct kc"]
---

# Trading Evolved: Anyone can Build Killer Trading Strategies in Python (book version 1.1)

Andreas F. Clenow (guest chapter by Robert Carver), 2019

## TL;DR

- Size positions by volatility so each one has roughly equal expected daily P&L impact. In futures this means contracts = (portfolio value × risk factor) / (std of daily price changes × point value). Ignore 'risk per trade' to a stop: a position with a tighter stop but more shares is the riskier one. (p. 42, p. 44, p. 271, p. 273)
- Simple futures rules capture the bulk of trend-following returns. Examples are an EMA 40/80 filter with 50-day breakouts and a 3-standard-deviation trailing stop, or a monthly check of price against its level 125 and 250 days ago. Both did well in the 2000-02 and 2008 equity bear markets. (p. 276, p. 277, p. 297, p. 305, p. 316)
- Combining five low-correlated styles (trend, time-return trend, counter trend, commodity carry, equity momentum) at 20% each with monthly rebalancing gave a backtest Sharpe of 1.24. Every single model in the same test stayed below 0.85. (p. 360, p. 363)
- For equity momentum, rank stocks by annualized exponential-regression slope × R² over 125 days, not by raw return. Take point-in-time S&P 500 members, require a minimum score, and weight by inverse volatility. The minimum score works as an automatic exposure reducer in bear markets. (p. 206, p. 210, p. 216, p. 219)
- Equity backtests need a point-in-time universe, dividends and delisted stocks. Test against randomly picked portfolios: in the author's backtests, almost all random 50-stock portfolios beat the cap-weighted S&P 500 Total Return index after the 1990s. (p. 138, p. 198, p. 200, p. 383, p. 388)
- Treat outperformance with statistical skepticism. In Carver's chapter, the equity momentum model's risk-adjusted excess return failed a paired t-test (p≈0.30) and a bootstrap test (14.7% chance of no outperformance). Using the full backtest to change rules or allocations is implicit fitting. (p. 403, p. 405, p. 408, p. 409)

## Key concepts

### Financial risk as value variation per unit time

- **Definition:** Risk is how much a position or portfolio's value can vary per unit of time. It is measured by volatility, depends on position size, and is reduced by low correlation.
- **Intuition:** Two positions in assets of different volatility carry equal risk once the less volatile one is made proportionally larger.
- **When to use:** Allocating risk across positions, models and portfolios, and comparing performance relative to volatility.
- **Where:** p. 37, p. 38, p. 39

### Mark to market thinking

- **Definition:** Value every holding at the latest market price, whatever its entry price. Losses are measured from current or peak value, not from cost.
- **Intuition:** Open profits are real money. A 'small loss versus entry' can be a large fall from the peak.
- **When to use:** Judging drawdowns, stops and pyramiding decisions.
- **Where:** p. 39, p. 40

### Rejection of 'risk per trade' and pyramiding

- **Definition:** Your entry price does not change future price probabilities. Pyramiding and stop-distance-based 'risk per trade' sizing rest on gambling fallacies.
- **Intuition:** The test is consistency: if you had missed the earlier entry, would you buy the full target position now?
- **When to use:** Auditing a sizing method that depends on past entries or stop placement.
- **Where:** p. 41, p. 42, p. 43, p. 44

### Accidental model / over-optimization

- **Definition:** A model whose indicators, parameters and instruments were tweaked until the backtest looked good. It fits known data and has no predictive value.
- **Intuition:** Start from a theory of market behavior. Use few rules, pick middle-of-the-road parameters, and run parameter variations side by side instead of picking an optimum.
- **When to use:** Model design, parameter selection and robustness checks.
- **Where:** p. 27, p. 28, p. 30, p. 31

### Momentum score (regression slope × R²)

- **Definition:** Annualize the slope of a linear regression of log prices on time, then multiply it by the regression's R².
- **Intuition:** An exponential slope is in percent, so it compares across price levels. R² penalizes jumpy or erratic paths such as takeover gaps.
- **When to use:** Ranking stocks for medium-term momentum.
- **Where:** p. 206, p. 207, p. 208, p. 210, p. 211

### Inverse-volatility (volatility parity) allocation

- **Definition:** Set position weights inversely proportional to the volatility of daily percentage returns (stocks) or daily price changes (futures).
- **Intuition:** With equal capital weights, very volatile names would dominate portfolio risk.
- **When to use:** Equity portfolios and multi-asset futures portfolios.
- **Where:** p. 213, p. 228, p. 270, p. 271

### Futures continuations and rolling

- **Definition:** A back-adjusted (usually ratio-adjusted) series spliced from individual contracts. Use it for analytics only, and trade the actual most-liquid contract.
- **Intuition:** Adjusted prices far back in history can be wildly off real levels (crude near 700 vs about 100). Trading the continuation directly distorts sizing granularity. Zipline builds continuations on the fly for each simulated day.
- **When to use:** Any futures backtest using long lookbacks.
- **Where:** p. 254, p. 256, p. 258, p. 260, p. 262

### Term structure carry

- **Definition:** The annualized price difference between the front contract and a deferred contract. Backwardation is positive carry and contango is negative.
- **Intuition:** If spot stays flat, deferred contracts converge toward it. That gives backwardated markets a built-in bullish drift and contango markets a bearish one.
- **When to use:** Commodity carry strategies that use only the current curve, with no price history.
- **Where:** p. 336, p. 339, p. 341

### Survivorship bias / point-in-time universe

- **Definition:** Use only stocks that were index members, or met size or liquidity limits, on each simulated day. Include delisted stocks.
- **Intuition:** Today's index members got there by rising, so testing on them flatters long strategies.
- **When to use:** Every equity backtest.
- **Where:** p. 131, p. 138, p. 198, p. 443

### Index as a strategy

- **Definition:** A cap-weighted index is itself a systematic momentum and market-cap strategy with concentrated weights.
- **Intuition:** The top 3 S&P 500 names weigh about as much as the bottom 230. Random equal-weight portfolios therefore carry a size tilt away from the giants.
- **When to use:** Choosing benchmarks and interpreting outperformance.
- **Where:** p. 388, p. 391

### Implicit fitting

- **Definition:** Changing rules or allocations after seeing the full backtest history.
- **Intuition:** A trader in 1997 could not have known how the strategy would behave after 2006. Fit only on data available at each point in time.
- **When to use:** Reviewing any model change or allocation made after looking at results.
- **Where:** p. 408, p. 409, p. 412

## Formulas

### Sharpe ratio

$$
S = \frac{R_{ann} - r_f}{\sigma_{ann}}
$$

- $R_{ann}$: annualized strategy return
- $r_f$: risk-free rate (zero is acceptable when only comparing strategies)
- $\sigma_{ann}$: annualized standard deviation of returns
- **Use:** Risk-adjusted comparison. The author says it should not be the only metric used.
- **Where:** p. 46

### Generic annualized return

$$
r_{ann} = \left(\frac{V_{end}}{V_{start}}\right)^{252/N} - 1
$$

- $V_{end}, V_{start}$: ending and starting portfolio value
- $N$: number of daily observations
- **Use:** CAGR over any window, including rolling windows.
- **Where:** p. 162, p. 166, p. 235

### Drawdown

$$
DD_t = \frac{V_t}{\max_{s\le t} V_s} - 1
$$

- $V_t$: portfolio value at t
- **Use:** Current and maximum drawdown analytics.
- **Where:** p. 165, p. 235, p. 372

### Momentum score

$$
\text{score} = \left[(e^{b})^{252} - 1\right] \times 100 \times R^2,\quad \ln P_t = a + b\,t + \epsilon_t
$$

- $b$: daily slope of the regression of log price on a zero-based day index
- $R^2$: coefficient of determination of that regression
- $P_t$: daily close
- **Use:** Rank S&P 500 stocks over a 125-day window.
- **Where:** p. 208, p. 211, p. 213

### Inverse-volatility weights

$$
w_i = \frac{1/\sigma_i}{\sum_j 1/\sigma_j}
$$

- $\sigma_i$: 20-day standard deviation of daily percentage returns of stock i
- $w_i$: portfolio weight of stock i
- **Use:** Equity momentum portfolio weights, recomputed monthly.
- **Where:** p. 215, p. 228

### Futures contract sizing

$$
N = \mathrm{int}\left(\frac{V \cdot f}{\sigma_{n} \cdot PV}\right)
$$

- $N$: number of contracts (rounded down)
- $V$: mark-to-market portfolio value
- $f$: risk factor, e.g. 0.0015 or 0.002
- $\sigma_n$: standard deviation of daily price changes over n days (40 or 60)
- $PV$: point value (multiplier)
- **Use:** Volatility parity sizing in the futures models.
- **Where:** p. 273, p. 274, p. 329

### Volatility-normalized pullback

$$
PB_t = \frac{C_t - \max(C_{t-19},\dots,C_t)}{\sigma_{40}(\Delta C)}
$$

- $C_t$: daily close
- $\sigma_{40}(\Delta C)$: 40-day standard deviation of daily price changes
- **Use:** Counter-trend entry when PB_t < -3 in an uptrend.
- **Where:** p. 323, p. 324

### Annualized carry

$$
carry = \left(\frac{P_{front}}{P_{def}}\right)^{365/\Delta d} - 1
$$

- $P_{front}$: front contract price
- $P_{def}$: deferred contract price
- $\Delta d$: days between the two expiries
- **Use:** Rank commodity curves (positive = backwardation).
- **Where:** p. 341, p. 347

### Futures P&L

$$
PnL = \Delta P \times PV \times N
$$

- $\Delta P$: price change
- $PV$: point value
- $N$: number of contracts
- **Use:** Daily mark-to-market P&L of futures positions.
- **Where:** p. 246

### Simple annualized Sharpe (Carver)

$$
SR = \frac{\bar r \times 256}{\sigma_{daily} \times 16}
$$

- $\bar r$: mean daily return
- $\sigma_{daily}$: daily standard deviation; 16 = \sqrt{256}
- **Use:** Quick strategy vs benchmark comparison that ignores funding costs.
- **Where:** p. 400, p. 401

### Risk-matched benchmark returns

$$
r^{adj}_{b,t} = r_{b,t} \times \frac{\sigma_s}{\sigma_b}
$$

- $r_{b,t}$: benchmark daily return
- $\sigma_s, \sigma_b$: strategy and benchmark volatilities
- **Use:** Compare mean returns at equal risk before t-tests or bootstraps.
- **Where:** p. 402

### Alpha-beta regression

$$
r_{s,t} = \alpha + \beta\, r_{b,t} + \epsilon_t
$$

- $\alpha$: return not explained by benchmark exposure
- $\beta$: sensitivity to benchmark returns
- $\epsilon_t$: residual
- **Use:** OLS test of whether alpha is significant.
- **Where:** p. 405, p. 406, p. 407

### EWMA return-based allocation weights

$$
m_i = \mathrm{EWMA}_{hl=2.5\times256}(r_i) + c,\quad w_i = \frac{\max(m_i,10^{-6})}{\sum_j \max(m_j,10^{-6})}
$$

- $r_i$: daily returns of asset or strategy i
- $c$: offset constant (0.16/256 in code; text cites 11% annual)
- $w_i$: allocation weight
- **Use:** Allocate between strategy and benchmark using only past data (avoids implicit fitting).
- **Where:** p. 409, p. 410

## Strategies

### Systematic equity momentum (S&P 500)

- **Edge:** Medium-term stock momentum: stocks with smooth recent uptrends tend to keep outperforming.
- **Signals:** Monthly at month start, take point-in-time S&P 500 members. Score = annualized 125-day exponential regression slope × R². Sell holdings that leave the index or whose score falls below 40. Fill free slots up to 30 with the top-ranked non-held names, buying only if score > 40; otherwise that slot stays in cash.
- **Parameters:** momentum_window 125; minimum_momentum 40; portfolio_size 30; vola_window 20 (std of daily % returns); inverse-vol weights recomputed monthly for all positions; commission 0.1% of value; slippage volume limit 2.5%, impact 0.05; start capital 100,000; test 1997-2018. Optional variant: no new buys when the S&P 500 is below its 200-day MA (not used in the main code).
- **Limitations:** High correlation to the index, with drawdowns in market stress. 2008 one-year return was -31%. Weaker in recent years. Needs point-in-time membership and dividend data. The 40 threshold is arbitrary and should be raised for shorter windows. Idle cash carries bank risk.
- **Where:** p. 204, p. 216, p. 219, p. 222, p. 228, p. 230, p. 238, p. 241

### Core trend model (futures)

- **Edge:** Sustained price trends across asset classes. Many small losses (up to 70% losers) are offset by a few large winners.
- **Signals:** Trend filter: 40-day EMA vs 80-day EMA, longs only when fast > slow, shorts only when fast < slow. Entry: close at a new 50-day high (long) or low (short), executed next day. Exit: trailing stop 3 × 40-day std of price changes from the best close since entry, or a trend filter flip, executed next day. Rolls checked daily.
- **Parameters:** risk_factor 0.0015 in code (text example 0.002); vola_window 40; breakout_window 50; stop_distance 3; entry capped at 20% of 20-day average volume; commission $0.85 + $1.5 exchange fee per contract; volume slippage capped at 20%; about 40 USD-denominated markets across currencies, agriculturals, non-agriculturals, equity indexes and rates; capital $50m in code; test 2001-2019.
- **Limitations:** Long losing stretches (2011-2013 described as poor); returns declining and drawdowns deeper in later years; needs at least $0.5-1m. Interest on cash ignored. USD markets only because of Zipline limits. Parameters chosen arbitrarily.
- **Where:** p. 267, p. 269, p. 270, p. 274, p. 276, p. 277, p. 278, p. 283, p. 289, p. 298

### Time return trend model (futures)

- **Edge:** Long-term trend persistence, captured with two price comparisons.
- **Signals:** Once a month: long if the latest close is above both the close 250 days ago and the close 125 days ago; short if below both; flat otherwise. A long exits if the close is below either reference, a short if above either. Rolls checked daily. No stops.
- **Parameters:** vola_window 60; risk_factor 0.0015; windows 125 and 250 days; inverse-volatility contract sizing; same cost model as the core trend model; capital $10m; test 2001-2018.
- **Limitations:** Volatility far too high for most traders (max DD -40.31%). No rebalancing, so position risk drifts and the author says a rebalancing mechanism is needed. Gave back much of the 2008 gain. Needs broad diversification and large capital. The author's summary claims do not match the printed backtest tables.
- **Where:** p. 301, p. 302, p. 305, p. 307, p. 311, p. 314, p. 317

### Counter trend dip buying (futures)

- **Edge:** Trend followers cluster their stops, so forced exits overshoot pullbacks, and prices tend to snap back.
- **Signals:** Long only, when EMA40 > EMA80. Buy when the close is more than 3 × 40-day std of price changes below the highest close of the last 20 days. Exit after 20 trading days or when the EMA trend turns bearish, next day. No stop or target.
- **Parameters:** high_window 20; days_to_hold 20; dip_buy -3; vola_window 40; risk_factor 0.0015; slippage volume limit 0.3; commission $0.85 + $1.5; capital $20m; test 2001-2018.
- **Limitations:** Volatile, with bad months such as -26.1% in May 2010. Crude exit logic. 2018 lost money (-19% in the table; the text says about -15%). Not curve-fit, but not production grade.
- **Where:** p. 319, p. 322, p. 323, p. 324, p. 325, p. 331, p. 334

### Commodity curve carry (long-short)

- **Edge:** Roll yield: backwardated contracts tend to drift up toward spot and contango contracts drift down.
- **Signals:** Weekly: in each of 13 commodities, find the contract closest to 12 months after the front expiry and compute annualized carry. Go long the 5 highest carry (backwardation) and short the 5 lowest (contango). Close anything not selected.
- **Parameters:** spread_months 12; pos_per_side 5; target exposure 150% per side (300% gross); equal notional per position; order capped at 25% of 10-day average volume; slippage volume limit 0.3 in code (text says 20%); markets CL, HO, RB, NG, GC, LC, _C, _S, _W, SB, HG, CT, KC; capital $1m; test 2001-2018.
- **Limitations:** Very sensitive to liquidity and slippage assumptions in deferred contracts. Small changes can produce unrealistic results (50%+ a year). Does not scale to institutional size. Not truly hedged across commodities. 2014 lost -16% and 2016 -14%.
- **Where:** p. 342, p. 344, p. 346, p. 348, p. 350, p. 355, p. 357

### Equal-weight multi-style combination

- **Edge:** Low correlation between trading styles smooths volatility and drawdowns.
- **Signals:** Allocate 20% each to trend, time return, counter trend, curve carry and equity momentum. Rebalance monthly (a percent-deviation trigger is also coded).
- **Parameters:** Weights 0.2 each; monthly calendar rebalance.
- **Limitations:** Needs many millions and real operational infrastructure. Built from backtests of demo models.
- **Where:** p. 363, p. 365, p. 374, p. 376

### Static ETF asset allocation

- **Edge:** Diversified long-term beta with low risk; also usable as a benchmark.
- **Signals:** Reset to target weights at the start of each month.
- **Parameters:** SPY 25%, TLT 30%, IEF 30%, GLD 7.5%, DBC 7.5%; test 1997-2018; capital 100,000.
- **Limitations:** Low return (rolling one-year return averaged a little over 3%). Most ETFs launched late, so exposure built up in steps and history is short.
- **Where:** p. 188, p. 192, p. 194

### Random stock portfolio benchmark ('monkey')

- **Edge:** Not a strategy. It is a hurdle: random equal or random-weighted portfolios avoid the concentration of cap weighting.
- **Signals:** Each month, sell everything and draw 50 random current S&P 500 members. Weights are equal, or proportional to random integers 1-99. Repeat for many runs.
- **Parameters:** 50 stocks (optional random 5-199); 50 runs shown; no costs; test 1996-2018; capital 100,000.
- **Limitations:** No transaction costs. Lags in the late-1990s large-cap market. The result reflects a size tilt. The randrange call excludes the last list item.
- **Where:** p. 380, p. 384, p. 386, p. 391, p. 393, p. 394

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 14.92% | Annualized return, combined five-model portfolio | 20% each, monthly rebalance, 2001-2018 | backtest | p. 363 |
| 1.24 | Sharpe ratio, combined portfolio | 2001-2018; max DD -17.55%, vol 11.81%, Calmar 0.85, Sortino 1.79 | backtest | p. 363 |
| 12.12% | Annualized return, core trend model | Futures 2001-2018; max DD -25.48%, vol 19.35%, Sharpe 0.69 | backtest | p. 360 |
| 14.89% | Annualized return, curve trading (carry) | Commodity futures 2001-2018; max DD -23.89%, vol 18.62%, Sharpe 0.84 | backtest | p. 360 |
| 11.00% | Annualized return, counter trend | Futures 2001-2018; max DD -30.09%, Sharpe 0.66 | backtest | p. 360 |
| 11.78% | Annualized return, time return model | Futures 2001-2018; max DD -40.31%, vol 21.09%, Sharpe 0.63 | backtest | p. 360 |
| 7.84% | Annualized return, systematic equity momentum | S&P 500 stocks 2001-2018; max DD -39.83%, Sharpe 0.54 | backtest | p. 360 |
| 5.60% | Annualized return, S&P 500 Total Return index | 2001-2018 benchmark; max DD -55.25%, Sharpe 0.38 | backtest | p. 360 |
| -58.20% | Max drawdown, static Dow 30 monthly top-10 momentum demo | 2003-2017, survivorship-biased universe; annual return 9.60%, Sharpe 0.6 | backtest | p. 152 |
| 0.30082053402226544 | Paired t-test p-value, equity momentum vs risk-matched S&P 500 | Daily returns, Carver guest chapter; t = 1.0347721604748643 | backtest | p. 403 |
| 14.7% | Bootstrap probability that the equity momentum model does not outperform | 5000 Monte Carlo resamples of daily difference returns | backtest | p. 405 |
| 0.706171 | Beta of equity momentum vs S&P 500 | OLS on daily returns; alpha 0.000227 daily (about 5.8% a year), intercept p = 0.041 | backtest | p. 406, p. 407 |
| 0.10207707408174886 | p-value, before vs after 2006 excess returns | Independent two-sample t-test of equity momentum outperformance | backtest | p. 408 |
| 6 contracts | Crude oil position size example | $5,000,000 portfolio, 20 bp risk factor, crude at $43.62, 40-day std $1.63 | argument | p. 273 |
| -8.75% | Annualized carry, soybeans May 2019 vs March 2019 | 907.50 vs 921.50 cents, 61 days apart | argument | p. 339, p. 341 |
| 76 | One-year return (%) of core trend model starting 2008 | Holding period table | backtest | p. 300 |
| 0.7 or 0.8 | Typical Sharpe of successful strategies | Author's rule of thumb; above 1.0 is rare | argument | p. 46 |
| 12-18% | Realistic long-run annual return for skilled professionals | Author's expectation, with drawdowns about three times that | projection | p. 469 |
| 10.5% | Combined S&P 500 weight of the top three companies | About equal to the bottom 230 stocks, at time of writing | argument | p. 388 |

## Limitations

- Models are teaching tools with arbitrary, unoptimized parameters. The author says not to trade them as shown. (p. 15, p. 216, p. 321)
- All results are Zipline backtests. Pre-2000 futures data was avoided because of a Zipline issue, futures are restricted to USD markets, and interest on cash is ignored. (p. 269, p. 278, p. 361, p. 428)
- Several text/code inconsistencies: the equity momentum summary lists an index filter the code omits; risk factor 0.0015 vs 0.2%; carry volume limit 0.3 vs 20%; time-return summary claims don't match the tables. (p. 204, p. 289, p. 342, p. 317)
- The carry model is highly sensitive to slippage and liquidity assumptions and was tested only at $1m. (p. 357)
- Random-portfolio results exclude transaction costs. (p. 384)
- The equity momentum model's outperformance is not statistically significant under the t-test and bootstrap, and it appears to have faded after about 2006. (p. 403, p. 405, p. 408)
- The printed database bundle code may not pass dividends or index membership through to Zipline. These are note-taker observations, not the author's. (p. 463, p. 465)

## Quotes

> "Financial risk is about potential value variation per unit of time." (p. 37)

> "Diversification is absolutely key to professional trading." (p. 130)

> "a simulation is only as good as the assumptions that go into it" (p. 357)

## Glossary

- **Contango**: Term structure in which each later expiry is priced higher than the one before.
- **Backwardation**: Term structure in which each later expiry is priced lower than the one before.
- **Point value (multiplier)**: Money gained or lost per one full unit move in a futures price.
- **Back-adjusted continuation**: Synthetic long futures series built by ratio-adjusting history at each roll. Used for analytics, not for trading.
- **Bundle / ingest**: Zipline's data import interface, and the step that stores data in Zipline's own format.
- **Holding period table**: Matrix of annualized returns by start year and number of years held.
- **Survivorship bias**: Upward bias from testing only on securities that survived or are index members today.
- **ETN**: Exchange traded note: a debt instrument promising index returns, carrying issuer credit risk.
- **Margin-to-equity**: Share of capital posted as futures margin, typically 10-20% for professionals.
- **Implicit fitting**: Changing a strategy or its allocation after seeing the full backtest.
