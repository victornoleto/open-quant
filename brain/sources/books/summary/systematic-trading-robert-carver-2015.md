---
id: book-systematic-trading-robert-carver-2015
title: "Systematic Trading: A unique new method for designing trading and investing systems"
authors: "Robert Carver"
year: "2015"
topics: ["systematic-trading", "position-sizing", "volatility-targeting", "trend-following", "carry", "portfolio-construction", "backtest-overfitting", "futures"]
source: {"pdf": "systematic-trading-robert-carver-2015.pdf", "sha256": "d2ebc9201b700ae3c9e2b67da32b0f7d396fdc09e5d869f8c431093c85fc5651", "pages": 330}
distilled: {"date": "2026-12-04", "input_sha256": "6258796e549f1a7cfd4052d531e4b7c397be5e9aa317c5711328f90b441f62c8", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 9, "cost_usd": 2.5521, "input_tokens": 304204, "output_tokens": 93158, "seconds": 603.512}
---

# Systematic Trading: A unique new method for designing trading and investing systems

Robert Carver, 2015

## TL;DR

- Keep forecasting rules separate from a modular position and risk framework. Forecasts are volatility-standardised, scaled to an average absolute value of 10 and capped at ±20. Position = volatility scalar × forecast / 10 × instrument weight × instrument diversification multiplier. The framework works with discretionary, constant ('no-rule') or systematic forecasts. (p. 115, p. 133, p. 134, p. 184, p. 196)
- Fitting is statistically weak. A single-instrument rule with a realistic SR of about 0.3 needs nearly 40 years of data to prove it is profitable, and telling two rules apart typically needs about 30 years. So the author picks rule variations by behaviour (speed, correlation), never by back-tested performance, pools data across instruments, and lets weights rather than exclusion handle weak rules. (p. 80, p. 81, p. 84, p. 85, p. 144)
- Set weights by handcrafting (group correlated assets, weight within and across groups using lookup tables) or by bootstrapped optimisation, not single-period Markowitz. In a back-test, handcrafting matched rolling out-of-sample bootstrapping (SR 0.54 vs 0.52). (p. 96, p. 99, p. 100, p. 106)
- Choose risk with Half-Kelly: percentage volatility target = realistic after-cost SR / 2. Haircut back-tested SR (×0.75 even for careful out-of-sample fitting), cap the expected SR at 1.0, halve the target again for negative-skew strategies, and never exceed 50%. (p. 165, p. 168, p. 169, p. 170)
- Speed limit: never pay more than a third of the expected SR in costs. That means at most 0.13 SR a year for staunch systems traders and 0.08 SR a year for the other two types. Standardised cost = 2C/(16×ICV), and annual cost = turnover × standardised cost. This rules out profitable day trading for nearly everyone. (p. 206, p. 209, p. 212, p. 213)
- A simple diversified futures system (EWMAC trend at three speeds plus carry, six instruments, handcrafted weights) back-tests at an after-cost SR of 0.53. The author claims the two rules give about 85% of the back-tested performance of his more complex system. Diversifying across instruments adds more than adding rules. (p. 142, p. 87, p. 280)

## Key concepts

### Volatility standardisation

- **Definition:** Rescale returns, forecasts and costs to a common expected risk, with risk measured as the recent standard deviation of daily percentage returns.
- **Intuition:** Once risk is standardised, one rule, one forecast scale and one cost metric can be applied to every instrument, and data can be pooled.
- **When to use:** Every forecast, position size and cost comparison in the framework.
- **Where:** p. 56, p. 133

### Forecast scaling and capping

- **Definition:** A forecast is proportional to expected return divided by expected volatility. It is scaled so its expected average absolute value is 10 and clipped to [-20, +20].
- **Intuition:** Gives forecasts a consistent meaning across rules and instruments, stops any single signal from dominating, and guards against poorly evidenced extremes.
- **When to use:** Converting any rule's raw output (or a discretionary view) into the framework's forecast scale.
- **Where:** p. 133, p. 134, p. 135

### Volatility target

- **Definition:** The expected long-run annualised standard deviation of portfolio returns. Cash target = percentage target × current trading capital; daily target = annual / 16.
- **Intuition:** A single number for risk appetite. It compounds with capital and is sized by Kelly logic.
- **When to use:** Setting overall leverage. Update capital daily so the target rolls up profits and losses.
- **Where:** p. 159, p. 171, p. 174

### Half-Kelly sizing

- **Definition:** Full Kelly sets the percentage vol target equal to the expected SR. The book recommends half that, using a haircut, realistic SR.
- **Intuition:** Risk above the geometric-growth optimum damages compounded returns. The true SR is uncertain and drawdowns at full Kelly are painful.
- **When to use:** Choosing the volatility target (Tables 25 and 26).
- **Where:** p. 165, p. 168

### Diversification multipliers (forecast and instrument)

- **Definition:** Factors that restore the expected scale of a weighted combination of imperfectly correlated forecasts or subsystems: 1/sqrt(W H W^T), with negative correlations floored at zero and a cap of 2.5.
- **Intuition:** Averaging imperfectly correlated signals or subsystems shrinks variability below target. The multiplier scales it back up.
- **When to use:** After combining forecasts and after weighting subsystems into a portfolio.
- **Where:** p. 150, p. 154, p. 193, p. 194, p. 326

### Handcrafted optimisation

- **Definition:** Group highly correlated assets, take within-group weights from a correlation lookup table (Table 8), weight across groups the same way, and multiply through. Optionally adjust for SR differences with Table 12.
- **Intuition:** Gives sensible, robust weights without optimiser instability, and avoids tweaking an optimiser until it matches prior views.
- **When to use:** Forecast weights and instrument weights when bootstrapping software is not available.
- **Where:** p. 99, p. 100, p. 107, p. 108

### Bootstrapped optimisation

- **Definition:** Optimise repeatedly on random (block) subsamples of past returns and average the resulting weights. Rule of thumb: sample length about 10% of the history, around 100 iterations.
- **Intuition:** Optimisation noise averages away, so weights move toward equal unless the differences are real.
- **When to use:** Weights in an out-of-sample (expanding window) back-test.
- **Where:** p. 96, p. 319, p. 320

### Static vs dynamic strategies

- **Definition:** Static portfolios hold fixed risk allocations. The fourth degree rebalances to constant expected risk shares (continuous risk parity). Dynamic strategies change positions according to forecasts.
- **Intuition:** A static risk-parity portfolio is a valid systematic strategy that assumes no forecasting ability.
- **When to use:** Asset allocating investors use the fourth-degree static approach.
- **Where:** p. 54, p. 55, p. 137

### Skew awareness

- **Definition:** Positive skew: many small losses and rare large gains (trend following, buying options). Negative skew: many small gains and rare large losses (carry, relative value, short volatility).
- **Intuition:** SR flatters negative-skew strategies. Steady small profits usually mean the large loss has not arrived yet.
- **When to use:** Setting the risk target (halve it for negative skew) and judging back-tests.
- **Where:** p. 48, p. 56, p. 57, p. 84

### Position inertia

- **Definition:** Do not trade unless the current position is more than 10% away from the rounded target.
- **Intuition:** Cuts costs from small back-and-forth trades. The author finds a negligible effect on pre-cost return for holding periods above a few days.
- **When to use:** Generating trades. Faster traders should use less inertia or none.
- **Where:** p. 197, p. 198, p. 200

### Law of active management

- **Definition:** SR (strictly the information ratio) grows with the square root of how many independent bets are made per year.
- **Intuition:** Explains why diversification and moderate speed help. It breaks down once costs and horizon-dependent skill are considered.
- **When to use:** Rough reasoning about how speed and diversification affect SR.
- **Where:** p. 58

### Out-of-sample fitting windows

- **Definition:** Expanding (anchored) windows are preferred. Rolling windows must be long enough. In-sample fitting is a 'time machine' and should be avoided.
- **Intuition:** Fitting only on past data mimics live conditions and limits over-fitting.
- **When to use:** Any back-test that involves fitting or weight estimation.
- **Where:** p. 71, p. 72, p. 73, p. 83

## Formulas

### Annualisation by square root of time

$$
\sigma_{ann} = 16\,\sigma_{daily},\quad \mu_{ann}=256\,\mu_{daily},\quad SR_{ann}\approx 16\,SR_{daily}
$$

- $\sigma_{daily}$: daily standard deviation of returns
- $\mu_{daily}$: mean daily return
- $256$: business days per year (\sqrt{256}=16)
- **Use:** Converting daily risk and return to annual figures. Assumes no autocorrelation.
- **Where:** p. 36, p. 47, p. 66

### Sharpe ratio

$$
SR = \frac{\bar r - r_f}{\sigma_r}
$$

- $\bar r$: mean return over the period
- $r_f$: risk free rate (omitted for derivatives)
- $\sigma_r$: standard deviation of returns over the same period
- **Use:** The main performance metric. It ignores skew.
- **Where:** p. 47, p. 299

### Scaled forecast

$$
f = \text{clip}\left(f_{raw}\times\frac{10}{\overline{|f_{raw}|}},\,-20,\,20\right)
$$

- $f_{raw}$: volatility-standardised raw rule output
- $\overline{|f_{raw}|}$: average absolute raw forecast across instruments and time (estimated without looking at performance)
- **Use:** Puts any rule on the common forecast scale.
- **Where:** p. 143, p. 326

### EWMA

$$
E_t = A P_t + (1-A)E_{t-1},\quad A = \frac{2}{L+1}
$$

- $E_t$: exponentially weighted moving average at time t
- $P_t$: price (or squared return when estimating volatility)
- $L$: look-back (span) in days
- $A$: decay weight
- **Use:** EWMAC averages and EWMA volatility (default L=36, A≈0.054).
- **Where:** p. 312, p. 327

### EWMAC forecast

$$
f = \text{clip}\left(s\cdot\frac{E^{fast}_t - E^{slow}_t}{\sigma_{price}},-20,20\right)
$$

- $E^{fast},E^{slow}$: EWMAs of price with look-backs L and 4L
- $\sigma_{price}$: daily standard deviation of price changes in price points
- $s$: forecast scalar (e.g. 3.75 for 16,64)
- **Use:** Trend-following rule.
- **Where:** p. 312, p. 313, p. 314

### Carry forecast

$$
f = \text{clip}\left(30\times\frac{\text{annualised net carry (price units)}}{16\,\sigma_{price}},-20,20\right)
$$

- $\text{net carry}$: expected annual return if prices are unchanged (e.g. futures price differential divided by years between contracts; yield minus funding)
- $\sigma_{price}$: daily price-point standard deviation
- $30$: carry forecast scalar
- **Use:** Carry rule.
- **Where:** p. 316, p. 317, p. 318

### Combined forecast

$$
f_{comb}=\text{clip}\left(FDM\sum_i w_i f_i,-20,20\right),\quad w_i\ge0,\ \sum_i w_i=1
$$

- $w_i$: forecast weight of rule variation i
- $f_i$: forecast of variation i
- $FDM$: forecast diversification multiplier (1 to 2.5)
- **Use:** Combines several rules for one instrument.
- **Where:** p. 148, p. 155

### Diversification multiplier

$$
DM = \frac{1}{\sqrt{W H W^T}}
$$

- $W$: row vector of weights summing to 1
- $H$: correlation matrix (forecasts or subsystem returns), negative entries floored at 0
- $T$: transpose
- **Use:** Forecast DM and instrument DM, capped at 2.5.
- **Where:** p. 326, p. 154, p. 194

### Volatility scalar and subsystem position

$$
VS=\frac{\text{daily cash vol target}}{\text{block value}\times\sigma_{\%}\times FX},\qquad pos_{sub}=\frac{VS\times f}{10}
$$

- $\text{block value}$: value change of one instrument block for a 1% price move
- $\sigma_{\%}$: daily percentage price volatility
- $FX$: rate converting instrument currency to account currency
- $f$: forecast
- **Use:** Position size for one instrument using all the capital.
- **Where:** p. 181, p. 182, p. 183, p. 184

### Portfolio instrument position

$$
pos = pos_{sub}\times w_{inst}\times IDM
$$

- $w_{inst}$: instrument weight
- $IDM$: instrument diversification multiplier (cap 2.5)
- **Use:** Final target before rounding and inertia.
- **Where:** p. 196, p. 199

### Kelly and Half-Kelly vol target

$$
\sigma^*_{\%}=SR,\quad \sigma_{\%}^{HK}=\frac{SR_{realistic}}{2},\quad E[r]=SR\times\sigma_{\%}
$$

- $SR$: expected annualised after-cost Sharpe ratio
- $\sigma_{\%}$: percentage volatility target
- **Use:** Setting overall risk.
- **Where:** p. 165, p. 166, p. 168

### Standardised cost and annual cost

$$
c_{SR}=\frac{2C}{16\times ICV},\qquad \text{annual cost}=\text{turnover}\times c_{SR}
$$

- $C$: one-way cost per block (half spread plus fees and taxes) in instrument currency
- $ICV$: daily instrument currency volatility = block value × % price volatility
- $\text{turnover}$: round trips per year of an average-sized position
- **Use:** Checks against the speed limit (0.13 or 0.08 SR a year).
- **Where:** p. 206, p. 209, p. 300

### Turnover estimate

$$
\text{turnover}=\frac{\text{blocks traded per year}}{2\times\text{average absolute blocks held}}
$$

- $\text{blocks}$: instrument blocks (contracts, shares, £ per point)
- **Use:** Estimating trading speed from a simple back-test.
- **Where:** p. 210, p. 211

### Maximum position check

$$
pos_{max}=2\times VS\times w_{inst}\times IDM \ \ (\ge 4\text{ blocks})
$$

- $2$: forecast 20/10 (use 1 for constant +10 forecasts)
- **Use:** Spotting lumpiness from minimum contract sizes.
- **Where:** p. 226, p. 227

### Semi-automatic trailing stop

$$
stop_{long}=High-X\sigma_{pts},\quad stop_{short}=Low+X\sigma_{pts}
$$

- $High,Low$: highest or lowest price since entry
- $X$: stop multiple (recommended 4)
- $\sigma_{pts}$: daily price standard deviation in points
- **Use:** The only exit for discretionary bets.
- **Where:** p. 237, p. 238

## Strategies

### Staunch systems trader: EWMAC + carry diversified futures

- **Edge:** Trend following (positive skew, explained by prospect theory) combined with carry (a negative-skew risk premium). The two diversify each other.
- **Signals:** EWMAC 16/64, 32/128, 64/256 (scalars 3.75, 2.65, 1.87) and carry (scalar 30). Each forecast is capped at ±20. Forecast weights 21%/8%/21%/50%, FDM 1.31, combined forecast capped at ±20. Volatility from a 36-day EWMA of squared returns. Recompute daily, round to whole contracts, apply 10% position inertia.
- **Parameters:** Instruments Eurodollar (about 3 years out), US 5y note, Euro Stoxx, V2TX, MXP/USD, Corn (December contract). Instrument weights 11.7/11.7/20/10/23.3/23.3%, IDM 1.89. Vol target 20% (SR 0.53 back-test × 0.75 = 0.40; Half-Kelly). Turnover about 12.6 a year, costs about 0.113 SR a year. Capital $250,000.
- **Limitations:** Back-test SR is only 0.53 and live results should be expected below it. Short V2TX carries strongly negative skew. The Euro Stoxx position is near the four-contract minimum. Carry can stay short long after the market turns. Correlations jump in crises.
- **Where:** p. 276, p. 277, p. 278, p. 279, p. 280, p. 281, p. 284, p. 285

### Asset allocating investor: no-rule risk parity with ETFs

- **Edge:** Diversification at roughly equal risk shares. Makes no forecasts and has low costs.
- **Signals:** Constant forecast +10 for every instrument. Rebalance weekly to volatility-scaled positions using a 20-week (100-day) look-back. Trade only if more than 10% off target. Optional SR views tilt the weights using Table 12 column B.
- **Parameters:** 10 ETFs. Handcrafted weights: developed bonds 6.67% each, EM bonds 10%, inflation-linked 10%, developed equities 10.5% each, EM equities 18%. IDM 1.61. No leverage: vol target set so that leverage is about 90% (7.5% in the example). Turnover 0.4, cost 0.032 SR.
- **Limitations:** Without leverage the vol target is capped by low-volatility bonds. Expected return is only about 3% plus the risk-free rate (projection, SR at most 0.4). Rule-of-thumb correlations fail in crises.
- **Where:** p. 253, p. 256, p. 257, p. 258, p. 260, p. 261, p. 262

### Semi-automatic trader: discretionary entry, systematic trailing stop

- **Edge:** Uses the trader's discretionary views. The stop exit turns them into early-loss-taking trend trades with positive skew.
- **Signals:** Discretionary forecast from -20 to +20 on Table 37's scale, never changed while the bet is open. Exit only on a trailing stop at X × daily point volatility from the high or low since entry. No profit targets. Pyramiding only as separate bets, with total forecast per instrument at most 40.
- **Parameters:** X=4 (average holding about 6.5 weeks, turnover 8). Vol target 15% (assumed SR 0.30). Max 4 bets, average 3: weight 25%, IDM 1.33. Eyeball volatility from a one-month chart and update it only if it changes by more than 25%. Instruments costing at most 0.01 SR (spread bets).
- **Limitations:** Cannot be back-tested. Realistic SR is at most 0.5. Costs eat about 1.2% a year plus roll costs. Results depend on forecasting skill. Spread bets are OTC with counterparty risk.
- **Where:** p. 236, p. 237, p. 238, p. 239, p. 240, p. 241, p. 242

### A and B system (illustrative)

- **Edge:** With A>B (early loss taker) it captures trends. With B>A (early profit taker) it mimics behavioural bias and loses in trends.
- **Signals:** Always long or short. Reverse when price moves A deviations in your favour from entry (target) or B deviations against you from the best price since entry (trailing stop). Deviation = daily price-point standard deviation measured at entry.
- **Parameters:** Early loss taker A=20, B=5. Early profit taker A=5, B=20. Size = $100,000 / instrument value volatility.
- **Limitations:** The author does not recommend it for real trading. It is binary and path dependent.
- **Where:** p. 310, p. 311, p. 29

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 27 | number of contracts (out of 31) where the early loss taker beat the early profit taker | 31 futures contracts, A and B system | backtest | p. 29 |
| 0.07 | SR when annually picking the best of 90 variations by prior-year SR | Early loss taker on CME gold futures, 1-year rolling window | backtest | p. 75 |
| 0.33 | SR of the equal-weighted average of all 90 variations (random choice gave 0.2) | Gold futures fitting experiment | backtest | p. 75 |
| 37 | average years of data needed to show a rule with true SR 0.3 is profitable | Simulation, t-test at 2 sigma | argument | p. 80 |
| 0.54 | SR with in-sample handcrafted weights (0.52 with rolling out-of-sample bootstrap, 0.84 with in-sample single-period optimisation) | Chapter 15 futures system | backtest | p. 106 |
| 75% | pessimism factor: share of back-tested returns likely to be available live with out-of-sample bootstrapping | Table 14 | argument | p. 111 |
| 0.53 | after-cost SR, out-of-sample bootstrapped | Six-future EWMAC + carry system | backtest | p. 280 |
| 1.0 | after-cost SR of the author's own system over a 35-year back-test | About 45 futures, 8 rules, 30 variations | backtest | p. 167 |
| 85% | share of the full system's back-tested performance captured by EWMAC + carry alone | Author's futures system | backtest | p. 142 |
| 0.40 | realistic average SR per instrument for dynamic rules | Author's experience, diversified rule set | argument | p. 63 |
| 93% | chance of losing half of capital over 10 years at a 200% vol target | SR 0.5, zero skew, Table 23 | projection | p. 163 |
| 0.13 | maximum annual cost in SR units for staunch systems traders (0.08 for others) | Speed limit = one-third of the expected SR | argument | p. 212, p. 213 |
| 0.002 | standardised cost (SR per round trip) | Euro Stoxx 50 future | argument | p. 206 |
| 0.08 | standardised cost per round trip | IGIL inflation-linked bond ETF, early 2015 | argument | p. 208 |
| -16.4 | after-cost SR with a one-hour holding period on spread bets (pre-cost 5.2) | Table 2, theoretical, assuming SR 0.40 at a 1-month holding period | argument | p. 65 |
| over 16% | size of the adverse move | EUR/CHF peg removal, January 2015 | live | p. 164 |
| 0.95 | forecast weight multiplier for a rule costing 0.10 SR more than the average | Cost adjustment using Table 12 column A | argument | p. 219 |

## Limitations

- Most back-test evidence is reported qualitatively, with no full performance statistics (e.g. the A and B comparison across 31 contracts). (p. 29)
- Handcrafting uses the full data history, so weights are mildly in-sample. The author applies a 65–70% pessimism haircut for this. (p. 105, p. 111)
- Rule-of-thumb correlations are approximate and change over time. Correlations jump in crises, which is unpredictable risk. (p. 194, p. 321)
- Using recent volatility for sizing is dangerous after very calm periods, because positions grow large just before turbulence. (p. 179, p. 180)
- Large or fast traders cannot assume half-spread execution costs. The cost framework does not cover HFT. (p. 203, p. 225)
- Minimum contract sizes make positions lumpy for small accounts, which limits diversification. (p. 226, p. 227)
- Future returns are likely lower than in the historical sample because of the one-off fall in inflation, which flatters long-biased back-tests. (p. 84, p. 168)
- The full rules for the author's system are withheld. The book specifies only EWMAC and carry. (p. 142)

## Quotes

> "diversification really is the only free lunch in investment" (p. 188)

> "a highly diversified system of systematic trading rules is unlikely to beat a Sharpe ratio (SR) of 1.0." (p. 290)

> "I personally think it ' s foolhardy to pay more than a third of your expected profits in trading costs" (p. 212)

## Glossary

- **Instrument block**: Minimum economic unit traded: one share or 100-share lot, one futures contract, or £1 per point for a spread bet.
- **Block value**: Value change of one block for a 1% price move.
- **Instrument value volatility**: Daily standard deviation of one block's value in account currency (block value × % volatility × FX).
- **Trading subsystem**: Notional system trading one instrument with all the capital and the full volatility target.
- **Turnover**: Round trips per year of an average-sized position.
- **Speed limit**: Maximum annual cost in SR units: 0.13 for staunch systems traders, 0.08 for semi-automatic traders and asset allocators.
- **Staunch systems trader**: Trader using fully systematic rules inside the framework.
- **Semi-automatic trader**: Trader using discretionary forecasts inside the systematic framework, with systematic stops.
- **Asset allocating investor**: Investor using the constant +10 'no-rule' forecast, giving risk-parity-style static portfolios.
- **Carry**: Return if prices stay unchanged: yield minus funding cost, or the futures roll-down.
- **Panama method**: Back-adjusting futures series by shifting earlier contracts in parallel so they match at roll dates.
- **Pessimism factor**: Fraction of back-tested SR expected to be available live, which depends on the fitting method.
