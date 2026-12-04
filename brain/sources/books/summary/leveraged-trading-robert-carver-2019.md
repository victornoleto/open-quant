---
id: book-leveraged-trading-robert-carver-2019
title: "Leveraged Trading: A professional approach to trading FX, stocks on margin, CFDs, spread bets and futures for all traders"
authors: "Robert Carver"
year: "2019"
topics: ["leverage", "position-sizing", "trend-following", "carry", "diversification", "risk-management", "systematic-trading", "kelly-criterion"]
source: {"pdf": "leveraged-trading-robert-carver-2019.pdf", "sha256": "76d61c0187e3ac6e0870ef2f1d25edac05400f303a5d678914f3e816c9d52c23", "pages": 305}
distilled: {"date": "2026-12-04", "input_sha256": "94ef6f114cf621601023b59c3a7f7de0735392fe2e72dd514626050a8e519066", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 6, "cost_usd": 1.8281, "input_tokens": 205586, "output_tokens": 68844, "seconds": 467.901}
---

# Leveraged Trading: A professional approach to trading FX, stocks on margin, CFDs, spread bets and futures for all traders

Robert Carver, 2019

## TL;DR

- Size by risk, not by profit goal. Exposure = target risk × capital / instrument annualised volatility. The risk target is the lowest of four limits: broker maximum leverage, prudent leverage (largest loss you can bear divided by the worst plausible instrument loss), your own appetite, and half-Kelly (expected SR / 2). For the Starter System this gives 12% a year. (p. 117, p. 118, p. 119, p. 121, p. 122)
- Treat costs in Sharpe-ratio units: annual cost divided by volatility. Do not spend more than one-third of the expected pre-cost SR on costs (0.08 per year for the Starter System). This speed limit rules out fast crossovers, most day trading and many expensive retail products. (p. 89, p. 102, p. 135, p. 288)
- Back-tested pre-cost SRs of single instruments and single rules cannot be told apart statistically, because their confidence intervals overlap. Choose instruments on cost and diversification, not past returns. (p. 101, p. 102, p. 209, p. 210)
- Adding instruments helps most. In back-tests SR goes from 0.24 with one instrument to about 0.55 with 19, against 0.36 with 19 rules. Scale instrument risk targets up by an instrument diversification multiplier (IDM), capped at 2.5. (p. 184, p. 186, p. 197, p. 211, p. 212)
- Dropping the stop loss and using stop-and-reverse on the rule's sign raised back-tested SR from 0.24 to 0.27. Sizing by forecast strength (forecasts scaled to an average absolute value of 10, capped at ±20) raised it further to 0.34. Neither gain is significant on its own rule, but both were consistent across rules. (p. 233, p. 234, p. 248, p. 250, p. 251)
- Even discretionary traders should hand position sizing and exits to rules (Semi-Automatic Trading). Raise the risk target and trading speed only on a conservative, per-trade estimate of live SR. (p. 273, p. 274, p. 275, p. 277)

## Key concepts

### Leverage factor

- **Definition:** Total exposure divided by your own cash (equity). It equals the reciprocal of the margin percentage. A borrowing ratio of X:1 corresponds to a factor of X+1.
- **Intuition:** With a factor of 5, a 10% price move becomes a 50% move in equity. Costs are scaled up by the same factor.
- **When to use:** To compare products and check that your target leverage stays inside broker limits.
- **Where:** p. 30, p. 31, p. 32

### Carry

- **Definition:** What you earn from holding an asset (rent, dividends, coupons, interest) minus the cost of funding it. In dated derivatives it is built into the gap between the futures price and spot.
- **Intuition:** It is the return you would get if the price did not move. Long and short carry differ in undated products because of the financing spread.
- **When to use:** As a trading signal (the carry rule) and to understand roll and funding costs.
- **Where:** p. 30, p. 35, p. 36, p. 52, p. 217

### Leverage invariance of the Sharpe ratio

- **Definition:** Under leverage L, excess return becomes L(r−b) and volatility becomes Ls, so the SR does not change.
- **Intuition:** SR measures the quality of a strategy, not its size. A higher SR is what lets you use more leverage.
- **When to use:** To compare strategies or products when leverage can be chosen freely.
- **Where:** p. 81, p. 82, p. 83

### Risk targeting

- **Definition:** Fix the annualised standard deviation you want for the account, then set exposure by dividing that target by the instrument's volatility.
- **Intuition:** Risk can be forecast fairly well, while returns are mostly noise, so control the part you can predict.
- **When to use:** For all position sizing, including discretionary trades.
- **Where:** p. 83, p. 84, p. 117

### Half Kelly

- **Definition:** The Kelly-optimal risk target equals the SR. Carver uses half the expected SR as the prudent target.
- **Intuition:** SR estimates are uncertain and returns are not Gaussian, so betting full Kelly on an overestimated SR leads to ruin.
- **When to use:** To set the profitability-based limit on the risk target.
- **Where:** p. 86, p. 121, p. 122

### Speed limit

- **Definition:** Annual risk-adjusted costs must not exceed one-third of the expected pre-cost SR. That is the same as allowing costs of half the post-cost SR.
- **Intuition:** It leaves a margin in case realised returns come in at only half of expectations.
- **When to use:** To filter instruments, products, rule variants, stop fractions and day-trading ideas.
- **Where:** p. 102, p. 135, p. 277

### Statistical uncertainty of back-tested SR

- **Definition:** SR estimates have sampling error with variance of about (1+0.5 SR²)/T. Carver shows 68% and 95% intervals as box-and-whisker plots.
- **Intuition:** Short histories make the apparently best and worst instruments look different when they may not be.
- **When to use:** Before choosing instruments or rules by their back-test performance.
- **Where:** p. 98, p. 101, p. 102, p. 138

### Instrument diversification multiplier (IDM)

- **Definition:** The account target risk divided by the realised risk of an equal-weighted multi-instrument portfolio. Formally 1/sqrt(W H Wᵀ). Each instrument's risk target is the account target times the IDM.
- **Intuition:** Diversification lowers portfolio risk. The IDM raises each position back up so the account still hits its target, which turns the higher SR into higher return.
- **When to use:** Whenever you trade more than one instrument. Never let it exceed 2.5.
- **Where:** p. 181, p. 197, p. 206

### Volatility-scaled trailing stop

- **Definition:** Gap = stop fraction × annual percentage volatility × price. The stop trails the best daily close since entry by that gap.
- **Intuition:** The stop widens in volatile markets. Its fraction is chosen so the holding period matches the speed of the entry rule.
- **When to use:** In discrete (binary) trading, or when most of the signal weight comes from non-trend rules such as carry.
- **Where:** p. 129, p. 130, p. 131, p. 235

### Forecast

- **Definition:** A scaled prediction of risk-adjusted return. Its average absolute value is 10, it is capped at ±20, and the sign gives the direction.
- **Intuition:** Strong signals get bigger positions. The cap limits tail risk and reflects that rules work worse at extremes.
- **When to use:** For non-binary continuous position sizing.
- **Where:** p. 250, p. 251, p. 252

### Panama back-adjustment

- **Definition:** Stitch futures expiries into one series. At each roll, add the price gap between the new and old contract to all earlier prices.
- **Intuition:** This removes false jumps at rolls that would inflate volatility and trigger spurious signals. The current adjusted price equals the price of the contract you trade.
- **When to use:** For any dated product's risk, signal and stop calculations.
- **Where:** p. 147, p. 149, p. 297, p. 298

### Semi-Automatic Trading

- **Definition:** Discretionary judgement decides direction, while the system's rules set position size, risk target and stop-loss exit.
- **Intuition:** Keeps any human insight while removing the over-betting and overtrading errors.
- **When to use:** For traders who will not follow mechanical entry rules.
- **Where:** p. 273, p. 274

## Formulas

### Leverage factor and margin

$$
L = \frac{\text{Total value}}{\text{Equity}} = \frac{1}{m},\quad \text{Equity}=\text{Total value}-\text{Loan}
$$

- $L$: leverage factor
- $m$: margin as a fraction of trade value
- **Use:** Track leverage under mark-to-market and avoid margin calls.
- **Where:** p. 30, p. 31, p. 32

### Position annual risk

$$
\text{Annual risk} = E \times \sigma_{ann}
$$

- $E$: notional exposure in home currency
- $\sigma_{ann}$: annualised standard deviation of the instrument's returns
- **Use:** Cash risk of a position.
- **Where:** p. 79, p. 80

### Annualisation

$$
\sigma_{ann} \approx 16\,\sigma_{daily}
$$

- $\sigma_{daily}$: daily return standard deviation; 16 is the square root of about 256 trading days
- **Use:** Convert daily volatility to an annual figure.
- **Where:** p. 79, p. 93, p. 299

### Sharpe ratio

$$
SR = \frac{r-b}{s}
$$

- $r$: expected annual unlevered return
- $b$: borrowing (risk-free) rate
- $s$: unlevered annual standard deviation
- **Use:** Risk-adjusted performance that does not depend on leverage.
- **Where:** p. 81, p. 94

### Required leverage

$$
L = \frac{\tau}{\sigma_i}
$$

- $\tau$: target risk, annualised
- $\sigma_i$: instrument risk, annualised
- **Use:** Leverage implied by a risk target.
- **Where:** p. 84, p. 140

### Kelly fraction and optimal risk

$$
f^*=\frac{r-b}{s^2},\quad \tau^* = s f^* = SR
$$

- $f^*$: Kelly-optimal leverage
- $\tau^*$: optimal risk target
- **Use:** Upper bound on the risk target. In practice use half of it.
- **Where:** p. 86

### Risk-adjusted costs

$$
C_{total} = TC_{risk}\times N + HC_{risk},\quad TC_{risk}=\frac{TC_{ratio}}{V},\ HC_{risk}=\frac{HC_{ratio}}{V}
$$

- $TC_{ratio}$: cost per trade as a fraction of exposure
- $HC_{ratio}$: annual holding cost (funding spread or rolls) as a fraction of exposure
- $V$: instrument annual volatility
- $N$: trades per year
- **Use:** Costs in SR units. They must be below SR_pre/3 (0.08 for the Starter System).
- **Where:** p. 91, p. 92, p. 286, p. 288

### Speed limit

$$
C_{max} = \frac{SR_{pre}}{3}
$$

- $SR_{pre}$: expected pre-cost Sharpe ratio
- **Use:** Maximum cost budget per year.
- **Where:** p. 102

### Notional exposure (binary)

$$
E = \frac{\tau \times K}{\sigma_i}
$$

- $\tau$: instrument risk target
- $K$: capital in home currency
- $\sigma_i$: instrument annual percentage volatility
- **Use:** Starter System position sizing.
- **Where:** p. 117

### Prudent leverage limit

$$
L_{prudent} = \frac{\text{max bearable loss}}{\text{worst instrument loss}},\quad \tau_{max}=L_{prudent}\,\sigma_i
$$

- $L_{prudent}$: prudent leverage
- $\tau_{max}$: maximum risk target it implies
- **Use:** Guard against gap events such as the 1987 crash or the 2015 removal of the CHF floor.
- **Where:** p. 119

### Half-Kelly target and expected return

$$
\tau = \frac{SR}{2},\quad r = SR\cdot s + b - c\cdot s
$$

- $c$: risk-adjusted cost in SR units
- $s$: risk target used
- **Use:** Set the target and project post-cost return.
- **Where:** p. 122, p. 183

### Minimum capital

$$
K_{min} = \frac{E_{min}\times\sigma_i}{\tau},\quad K'_{min}=K_{min}\frac{\tau_{old}}{\tau_{new}}
$$

- $E_{min}$: exposure of the minimum trade size
- $\tau$: risk target
- **Use:** Check whether an instrument and product is affordable. Start with twice the minimum when trading a single instrument.
- **Where:** p. 124, p. 127, p. 200

### Moving average crossover

$$
MA^n_t=\frac{1}{n}\sum_{k=0}^{n-1}P_{t-k},\quad MAC^{f,s}_t=MA^f_t-MA^s_t
$$

- $P_t$: daily (back-adjusted) close
- $f,s$: fast and slow lengths, with s = 4f
- **Use:** Trend entry signal: long if positive, short if negative.
- **Where:** p. 111, p. 112

### Stop loss

$$
G = f_{stop}\,\sigma_{\%}P,\quad Stop_{long}=\max_{\text{since entry}}P - G,\ Stop_{short}=\min_{\text{since entry}}P + G
$$

- $f_{stop}$: stop-loss fraction (0.5 for the Starter System)
- $\sigma_{\%}$: annual percentage volatility
- $P$: price
- **Use:** Volatility-scaled trailing exit, checked on daily closes.
- **Where:** p. 131

### Capital at risk per trade

$$
\text{Risk per trade} = \tau \times f_{stop}
$$

- $\tau$: risk target
- $f_{stop}$: stop fraction
- **Use:** Shows what a fixed per-trade risk rule implies. For the Starter System: 12% × 0.5 = 6%.
- **Where:** p. 132

### Breakout scaled price

$$
\tilde P = \frac{P_t - (RMAX_N+RMIN_N)/2}{RMAX_N - RMIN_N}
$$

- $RMAX_N, RMIN_N$: rolling maximum and minimum of closes over N days
- **Use:** Breakout signal on a ±0.5 scale. Long if above 0, short if below.
- **Where:** p. 213, p. 214

### Forecast-scaled exposure

$$
E = \frac{(F/10)\,\tau K}{\sigma_i},\quad F_{MAC}=\text{clip}\left(\frac{MAC}{\sigma_{\%}P}\times k,\,-20,\,20\right)
$$

- $F$: forecast (average absolute value 10, capped at ±20)
- $k$: forecast scalar (57.12 for MAC 16,64; 33.5 for breakout N=320; 30 for carry divided by volatility)
- **Use:** Non-binary continuous sizing.
- **Where:** p. 250, p. 253, p. 255, p. 256

### No-trade buffer

$$
\Delta = \frac{E_{ideal}-E_{current}}{E_{avg}},\quad E_{avg}=\frac{\tau K}{\sigma_i}
$$

- $E_{ideal}$: exposure the forecast-scaled formula gives today
- $E_{current}$: exposure held
- $E_{avg}$: exposure at forecast 10
- **Use:** Adjust the position only when |Δ| is at least 10%.
- **Where:** p. 260, p. 261, p. 262

### IDM

$$
IDM = \frac{1}{\sqrt{W H W^T}}
$$

- $W$: subsystem weights summing to 1
- $H$: correlation matrix of subsystem returns
- **Use:** Scale instrument risk targets in a portfolio.
- **Where:** p. 181, p. 206

### Performance ratio and live recalibration

$$
PR=\frac{\bar r_{trade}}{s_{trade}},\quad \tau = \frac{SR_{cons}}{2},\quad N_{max}=\frac{SR_{cons}/2 - HC_{risk}}{TC_{risk}}
$$

- $\bar r_{trade}$: mean after-cost profit per trade as a fraction of capital
- $s_{trade}$: standard deviation of per-trade profit
- $SR_{cons}$: conservative (25th percentile) SR from Table 72, capped at 1.0
- **Use:** Raise or lower the risk target and trading speed from a live record.
- **Where:** p. 275, p. 276, p. 277

### Daily return for back-adjusted series

$$
C_t = \frac{A_t - A_{t-1}}{B_{t-1}}
$$

- $A_t$: back-adjusted price
- $B_{t-1}$: price of the contract actually traded
- **Use:** Volatility estimate: 25-day standard deviation × 16.
- **Where:** p. 299

## Strategies

### Starter System (single instrument, binary trend following)

- **Edge:** Momentum or trend following, attributed to prospect-theory behaviour: traders sell winners too early and hold losers too long.
- **Signals:** Daily closes, back-adjusted for dated products. Go long when MA16 is above MA64 and short when below. Exit on a trailing stop at the best close since entry ± 0.5 × annual volatility × price, checked on daily closes. After a stop-out, do not reopen in the same direction; wait for the crossover to flip.
- **Parameters:** MAC 16,64; stop fraction 0.5; risk target 12% a year; volatility from the last 25 daily returns × 16; about 5.4 trades a year; holding period around two months. Start with twice the minimum capital. Use the cheapest product and instrument whose risk-adjusted cost is below 0.08.
- **Limitations:** Back-tested pre-cost SR of only about 0.24, projecting roughly 3.9% to 4.9% a year. A single instrument may simply not trend. Stops can gap, as Royal Mail did in October 2018. Costs of retail CFDs and spot FX funding spreads eat a large share of the SR.
- **Where:** p. 110, p. 113, p. 116, p. 122, p. 123, p. 130, p. 131, p. 151

### Multi-instrument diversified Starter System

- **Edge:** Strategy returns across asset classes have low correlation (equities against commodities about 0, bonds against STIR 0.4), which raises SR.
- **Signals:** Run the same rules on each instrument. Add instruments in order of lowest correlation to current holdings, prefer a new asset class, and require each cost to be below 0.08. Split capital equally across asset classes, then within each.
- **Parameters:** Instrument risk target = account target × IDM (two instruments across classes: 13% × 1.2 = 15.6%). IDM capped at 2.5; account target at most 25%. Remove instruments last in, first out; restore the most recently removed first.
- **Limitations:** Each instrument needs its own minimum capital. Realised back-test gains fall short of what the IDM implies, so the recommended targets are trimmed. Single-class portfolios (for example spot FX only) get a lower IDM.
- **Where:** p. 181, p. 188, p. 195, p. 197, p. 199, p. 200

### Rule ensemble: MAC, breakout and carry

- **Edge:** Rules diversify each other. Trend rules need persistent moves, while carry pays when prices stand still.
- **Signals:** MAC pairs 2/8 to 64/256; breakout scaled price with N = 10 to 320; carry = expected annual return on a long if the price is unchanged (from the futures curve, spot, or interest/dividend differential). Combine by weighted average of signals or forecasts.
- **Parameters:** Weights: carry 50%, MAC 25%, breakout 25%, split equally across variants. Drop variants above the cost limit (for example, gold spread bet keeps MAC 8/32 and slower and breakouts 20 to 320). Recalibrate the stop fraction from weighted trades per year (7.75 trades gives fraction 0.4). Account target from Table 51, capped at 30%.
- **Limitations:** Carry needs extra data and is exposed to crashes in emerging-market carry (Thai baht, 1997). Benefits from adding rules tail off faster than from adding instruments. Do not remove rules after losses, because significance is almost never reached.
- **Where:** p. 212, p. 213, p. 216, p. 217, p. 222, p. 224, p. 225, p. 227, p. 252

### Continuous no-stop, forecast-sized trading

- **Edge:** The exit is the reversal of the trend rule, and bet size follows signal strength. In back-test SR rose from 0.24 (with stop) to 0.27 (no stop) to 0.34 (non-binary).
- **Signals:** Forecast = risk-adjusted signal × scalar, capped at ±20. Combine forecasts with the rule weights. Ideal exposure = (F/10) × τK/σ. Each day compare ideal with current exposure.
- **Parameters:** Scalars: MAC 16,64 = 57.12; breakout N=320 = 33.5; carry = 30 × (carry / volatility). Trade only if the deviation is at least 10% of average exposure. Keep a stop if well over 50% of signal weight is non-trend.
- **Limitations:** Needs daily monitoring and a spreadsheet. Small accounts often cannot make the adjustments because of minimum trade sizes. The gains are not significant per rule, so the risk target should not be raised. Volatility forecasts are imperfect and daily loss is not capped.
- **Where:** p. 231, p. 233, p. 235, p. 247, p. 250, p. 253, p. 260, p. 261

### Semi-Automatic Trading

- **Edge:** Any discretionary skill the trader has, combined with systematic control of risk and holding period.
- **Signals:** Direction chosen subjectively. Size by the Starter System formula; exit with the Starter System stop.
- **Parameters:** Start with a risk target of at most 12% and stop fraction 0.5. After enough trades compute the per-trade performance ratio, take the conservative SR from Table 72 (75% confidence, capped at 1.0), set target = SR/2, and set the trade budget N_max = (SR/2 − holding cost)/cost per trade.
- **Limitations:** Skill is unknown until it is tested. A few trades prove nothing. Performance must be monitored and the settings recalibrated down if the ratio falls.
- **Where:** p. 273, p. 274, p. 275, p. 276, p. 277, p. 280

### Limit-order execution for slow systems

- **Edge:** Captures or avoids the bid-ask spread, which is the dominant cost for CFDs and spread bets.
- **Signals:** At the start of the execution window, post a limit order at the best bid (to buy) or offer (to sell). If the price moves away so the order is no longer best, or less than 10% of the window remains, cancel and send a market order. Always exit stop-losses with market orders.
- **Parameters:** Window of one trading day, or shorter at slightly higher cost.
- **Limitations:** Risk of non-fill when news moves the market. Unsuitable for fast trend following. Requires a broker that offers limit orders.
- **Where:** p. 292, p. 293, p. 294, p. 296

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 81% | share of retail accounts losing money | Broker disclosure for spread bets and CFDs, UK | live | p. 11, p. 20 |
| 89% | share of FX/CFD customers losing money | French regulator AMF study (2014) | live | p. 20 |
| 0.24 | pre-cost Sharpe ratio | Starter System MAC 16,64 with stop, averaged over the author's instruments | backtest | p. 97, p. 116 |
| 5.4 | trades per year | Starter System MAC 16,64 | backtest | p. 107, p. 116 |
| 4.9% | expected annual pre-cost return | Starter System, SR 0.24, risk 12%, borrowing rate 2% | projection | p. 123 |
| 3.9% | expected annual return after costs | Costliest allowed instruments (a third of SR lost) | projection | p. 123 |
| 12% | annual risk target | Starter System; half-Kelly binds below the leverage (32%), prudent (21.3%) and personal (24%) limits | argument | p. 122 |
| 0.08 | maximum annual risk-adjusted cost (speed limit) | Starter System, 0.24 / 3 | argument | p. 102 |
| 0.35 | annual risk-adjusted cost | Day trading AUDUSD spot FX, one round trip a day | argument | p. 104, p. 136 |
| 0.64 and 2.5 | 68% confidence interval of SR | Starter System on Italian BTP, the apparent best instrument | backtest | p. 101 |
| 0.55 | Sharpe ratio | Starter rule across 19 instruments, against 0.36 for 19 rules on one instrument | backtest | p. 212 |
| 0.30 | Sharpe ratio | Starter System on two random instruments, against 0.27 for two rules | backtest | p. 211 |
| 1.304 | IDM | Euro Stoxx 50 plus US 10-year bond CFDs; account risk 9.2% vs 12% target | backtest | p. 181 |
| 2.5 | maximum IDM | Cap on the instrument diversification multiplier | argument | p. 197 |
| 0.27 | Sharpe ratio | MAC 16,64 with no stop (stop-and-reverse), up from 0.24 | backtest | p. 234 |
| 0.34 | Sharpe ratio | MAC 16,64, no stop, non-binary forecast sizing | backtest | p. 248 |
| 57.12 | forecast scalar | MAC 16,64, averaged over 37 instruments | backtest | p. 253 |
| 33.5 | forecast scalar | Breakout N=320 | backtest | p. 255 |
| 30 | forecast scalar | Carry (annual carry divided by volatility) | argument | p. 256 |
| 0.0412 | total annual risk-adjusted cost | Euro Stoxx 50 CFD at 5.4 trades a year | argument | p. 288 |
| 0.00373 | total annual risk-adjusted cost | Corn futures at 5.4 trades a year | argument | p. 288 |
| 0.0454 | total annual risk-adjusted cost | AUDUSD spot FX at 5.4 trades a year (funding spread dominates) | argument | p. 288 |
| $1,500 or £1,100 | minimum starting capital | Starter System | argument | p. 66, p. 144 |
| 15% | average annual return | Best hedge funds over long periods (author's assertion) | argument | p. 21 |
| 0.39 | conservative expected SR | Semi-automatic example: 12 trades, performance ratio 0.513, implying risk target 19.5% | argument | p. 276, p. 277 |
| £339,327 | break-even capital, futures vs spread bet after UK tax | Gold example at 5.4 trades a year | projection | p. 109 |

## Limitations

- Risk and Kelly tables assume Gaussian, independent returns. Real fat tails mean large losses are far more frequent: a 7% daily drop in the S&P 500 should happen once in 3.4bn years, yet there were six in 40 years. (p. 79, p. 140)
- Cost and minimum-capital tables reflect the author's brokers and conditions in 2018–2019 and must be recomputed for current spreads, funding and margins. (p. 108, p. 146, p. 288)
- The gains from dropping stops and from non-binary sizing are not statistically significant per rule, and the live diary covers only a few trades from 2018, so it proves nothing. (p. 234, p. 242, p. 248, p. 172)
- Realised back-test diversification gains fall short of what the IDM implies, so the risk targets are trimmed by judgement rather than derived. (p. 198, p. 200)
- Forecast scalars and trade counts are averaged over the author's 37 futures, and continuous futures series have a long bias from bond backwardation. (p. 253, p. 175)
- The book contains several numeric inconsistencies (minimum capital $4,165, the sign in the stop-vs-no-stop summary, AUDUSD volatility of 6.84% vs 8.7%, double halving in the breakout spreadsheet formula), so verify before replicating. (p. 200, p. 242, p. 286, p. 300)
- Assumes the strategy is always in a position when computing holding costs, which is conservative for the stop-based Starter System. (p. 286)

## Quotes

> "No matter what leverage I use, the Sharpe ratio will be the same" (p. 83)

> "In general, diversification is nearly always better than using a larger account to trade a cheaper instrument" (p. 184)

> "With stop loss trades you must always use market orders, never limit orders." (p. 296)

## Glossary

- **Margin**: Your own cash deposited against a leveraged position, or that cash as a percentage of exposure.
- **Mark to market**: Daily revaluation of positions. A shortfall triggers a margin call, then auto-liquidation if the call is not met.
- **Dated vs undated product**: Dated products expire and embed carry in the price, which means roll costs. Undated products charge a funding spread instead.
- **Financing spread**: The broker's margin between borrowing and deposit rates. It is a holding cost on undated products.
- **Rolling**: Closing an expiring contract and opening the same position in a later expiry.
- **Risk-adjusted cost**: Annual cost as a percentage of exposure divided by instrument volatility. It is measured in SR units and does not depend on leverage.
- **Instrument risk**: Annualised standard deviation of an instrument's daily percentage returns.
- **Stop loss fraction**: The multiple of annual price volatility used as the trailing stop gap.
- **Forecast scalar**: Multiplier that rescales a risk-adjusted signal to an average absolute forecast of 10.
- **Performance ratio**: Mean after-cost profit per trade divided by the standard deviation of per-trade profit.
- **Counterparty risk**: Risk that the broker or other party fails. It is lower on exchanges with clearing houses than on OTC broker products.
- **Pip**: 0.0001 of an FX rate.
- **Spread bet**: UK OTC derivative staked per point. Profits are usually tax free and it is illegal in the US.
- **CFD**: OTC contract paying the price difference between open and close, with the broker as counterparty.
