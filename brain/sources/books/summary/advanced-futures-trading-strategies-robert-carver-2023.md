---
id: book-advanced-futures-trading-strategies-robert-carver-2023
title: "Advanced Futures Trading Strategies: 30 fully tested strategies for multiple trading styles and time frames"
authors: "Robert Carver"
year: "2023"
topics: ["systematic-trading", "futures", "trend-following", "carry", "position-sizing", "volatility-targeting", "portfolio-construction", "risk-management"]
source: {"pdf": "advanced-futures-trading-strategies-robert-carver-2023.pdf", "sha256": "daab923595c5f36b430bc936c215fa02bf7ec7eda61b97a81109dd2ceb1c2f69", "pages": 699}
distilled: {"date": "2026-12-03", "input_sha256": "9a299f14c0d412ce666b7ac6468a11fc3d7eb167f6fe2bcc0018c75f9473c88b", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 13, "cost_usd": 4.7707, "input_tokens": 542482, "output_tokens": 185306, "seconds": 1177.326}
---

# Advanced Futures Trading Strategies: 30 fully tested strategies for multiple trading styles and time frames

Robert Carver, 2023

## TL;DR

- Size every position by volatility. Contracts = forecast/10 × capital × IDM × instrument weight × τ ÷ (multiplier × price × FX × annualised % vol). The vol estimate is a 32-day-span EWMA blended 70/30 with a long-run estimate. In the backtests, risk targeting alone roughly trebled the median single-instrument Sharpe ratio, from 0.13 to 0.34, compared with buy-and-hold. (p. 71, p. 89, p. 97, p. 183)
- Diversifying across instruments is worth far more than adding rule variations. Going from one instrument to the 102-instrument Jumbo portfolio multiplies the Sharpe ratio by roughly 3 to 5. Going from one trend rule to six rule families with 30 variations only took the Sharpe ratio from 1.14 to 1.31. (p. 272, p. 383)
- All signals are expressed as forecasts on a common scale: risk-adjusted, scaled to an average absolute value of 10 and capped at ±20. Rules are then combined with top-down equal weights, filtered by a cost speed limit and multiplied by an FDM. The combined forecast drives one position, which is buffered by 10% of the average position to cut turnover. (p. 180, p. 184, p. 193, p. 216, p. 221)
- A 60% trend / 40% carry mix (EWMAC 2 to 64 plus carry spans 5 to 120) is the core system, with a backtested Jumbo Sharpe ratio of 1.27, beta 0.30 and positive monthly skew. Carry and trend have a correlation of only 0.36. (p. 259, p. 267, p. 271)
- Treat backtests as overstating the future. Choose instruments on cost and minimum capital, not on past Sharpe ratio, because the error bars on Sharpe ratio estimates overlap. Spend no more than a third of the expected pre-cost Sharpe ratio on costs: 0.10 SR units per instrument and 0.15 per rule. Keep τ at or below half-Kelly: 20% with a diversified portfolio and never above 25%. (p. 78, p. 111, p. 143, p. 216, p. 464)
- Small accounts can use dynamic optimisation: a greedy integer search that minimises tracking error to the full Jumbo portfolio's positions, plus a cost penalty and a tracking-error buffer. In the backtest it came close to Jumbo performance with 1% of the capital (Sharpe 1.22 vs 1.27, correlation 0.99). (p. 447, p. 458, p. 461, p. 466)

## Key concepts

### Risk target τ and half-Kelly

- **Definition:** The annualised standard deviation of portfolio returns you aim for. It should be the lowest of four limits: margin, worst-case loss, personal risk appetite, and half the expected Sharpe ratio.
- **Intuition:** For Gaussian returns the Kelly-optimal risk equals the Sharpe ratio. Fat tails and uncertain Sharpe estimates argue for half of that.
- **When to use:** When setting leverage for any strategy. Use 10% for one instrument and 20% only if every asset class is covered.
- **Where:** p. 73, p. 78, p. 79, p. 143

### Variable risk scaling

- **Definition:** Positions are resized daily as volatility changes, using a 32-span EWMA standard deviation weighted 0.7 and blended with a 0.3 weight on a long-run average.
- **Intuition:** Volatility clusters, so it can be forecast over days to weeks. Mean reversion in volatility limits how large positions get just before a crisis.
- **When to use:** In every strategy from strategy three onward.
- **Where:** p. 95, p. 97, p. 98

### Forecast

- **Definition:** A number proportional to the expected risk-adjusted return. It is scaled so the average absolute value is 10 and capped at ±20.
- **Intuition:** A common scale lets any rule (trend, carry, skew and so on) feed one position-sizing formula, and lets rules be averaged.
- **When to use:** When building or combining trading rules in Parts One to Three.
- **Where:** p. 179, p. 180, p. 184

### Instrument diversification multiplier (IDM)

- **Definition:** A multiplier above 1 applied to all positions so that a diversified portfolio still reaches τ: 1/sqrt(w ρ w'), where ρ is the correlation of sub-strategy returns, with negative correlations floored at 0 and the result capped at 2.5.
- **Intuition:** Imperfect correlation lowers portfolio risk. Leverage turns that lower risk back into extra return.
- **When to use:** In multi-instrument portfolios. Approximate values are in table 16.
- **Where:** p. 122, p. 135, p. 689

### Forecast diversification multiplier (FDM)

- **Definition:** The same idea applied to forecasts: 1/sqrt(w ρ w') using forecast correlations, capped at 2. It restores the average absolute forecast to 10 after averaging rules.
- **Intuition:** Averaging imperfectly correlated forecasts shrinks their magnitude.
- **When to use:** When combining rule variations. See tables 36 and 52.
- **Where:** p. 220, p. 269, p. 688

### Risk-adjusted cost and speed limit

- **Definition:** The cost per trade divided by annualised risk, in Sharpe ratio units. Annual cost is this figure times (turnover + 2 × rolls). The limit is 0.10 SR per instrument and 0.15 SR per rule.
- **Intuition:** It makes costs comparable across instruments and keeps at least two thirds of the expected edge.
- **When to use:** When screening instruments and deciding which rule speeds each instrument can afford.
- **Where:** p. 100, p. 111, p. 112, p. 216

### Buffering

- **Definition:** No trade while the current position lies inside optimal ± 0.1 × the average position. Outside the band, trade only as far as the nearest edge.
- **Intuition:** It cuts small, low-value trades without hurting the signal.
- **When to use:** In all daily strategies. For spreads, buffer the base leg only. For dynamic optimisation, buffer in tracking-error units.
- **Where:** p. 192, p. 193, p. 535, p. 461

### Carry

- **Definition:** The part of a futures return earned if the spot price does not move. It is measured from price differences between expiries, annualised and divided by annual price volatility, which makes it an expected Sharpe ratio.
- **Intuition:** It is a risk premium: dividends minus funding, bond yield minus repo, the rate differential in FX, convenience yield in commodities, and the downward-sloping curve in VIX and STIR.
- **When to use:** As a convergent rule alongside trend. Smooth it to deal with noise and seasonality.
- **Where:** p. 232, p. 233, p. 238, p. 241

### Divergent vs convergent styles

- **Definition:** Divergent rules (trend, breakout, acceleration) profit as prices move away from equilibrium. Convergent rules (carry, value, skew, mean reversion) profit as prices move back toward it.
- **Intuition:** Weights are set top-down by style first (60/40), then equally across rules and variations.
- **When to use:** When setting forecast weights.
- **Where:** p. 219, p. 266, p. 405

### Back-adjusted price (Panama method)

- **Definition:** A continuous price series built by shifting older contracts' prices by the price gap on each roll date, working backwards from the current contract.
- **Intuition:** Daily changes then reflect the excess-return P&L of holding and rolling (spot return plus carry). The series can go negative.
- **When to use:** As the input to every trend rule and P&L calculation. Use the current contract's price for sizing.
- **Where:** p. 30, p. 64, p. 678

### Volatility regime

- **Definition:** The ratio V of current % volatility to its ten-year average. Q is the quantile of V within the instrument's own history to date.
- **Intuition:** In the backtests, trend rules reliably lose in the high-volatility regime, while carry roughly breaks even there.
- **When to use:** To scale trend forecasts down when volatility is high, and in safer mean reversion.
- **Where:** p. 297, p. 299, p. 300, p. 301

### Dynamic optimisation

- **Definition:** A daily greedy search over integer contract positions that minimises tracking error to the unrounded optimal positions, with a 50× cost penalty, a 1% tracking-error buffer and a rule that positions keep the forecast's sign.
- **Intuition:** It lets small accounts approximate a diversified portfolio by using correlated, smaller instruments as proxies.
- **When to use:** With capital below about $50m in any Part One to Three strategy.
- **Where:** p. 445, p. 447, p. 458, p. 461

### Exogenous risk overlay

- **Definition:** A multiplier of at most 1 applied to all positions. It is the minimum of four multipliers (portfolio risk, jump risk, correlation-shock risk, leverage), each limited at about the 99th percentile of its own backtest history.
- **Intuition:** It caps days of excessive risk without changing behaviour on most days. In the backtest it was active just under 5% of the time.
- **When to use:** In live risk management on top of any strategy.
- **Where:** p. 647, p. 649, p. 656, p. 657

## Formulas

### Position size with forecast

$$
N_{i,t}=\frac{F_{i,t}\times Capital\times IDM\times w_i\times\tau}{10\times M_i\times P_{i,t}\times FX_{i,t}\times\sigma_{\%,i,t}}
$$

- $N_{i,t}$: contracts held (sign gives direction)
- $F_{i,t}$: combined capped forecast
- $IDM$: instrument diversification multiplier
- $w_i$: instrument weight
- $\tau$: annualised risk target
- $M_i$: futures multiplier
- $P_{i,t}$: price of the contract currently held (not back-adjusted)
- $FX_{i,t}$: exchange rate into the account currency
- $\sigma_{\%,i,t}$: annualised % volatility estimate
- **Use:** Core sizing for strategies three to twenty-five (reconstructed from the prose).
- **Where:** p. 71, p. 122, p. 183

### EWMA decay from span

$$
\lambda=\frac{2}{N+1}
$$

- $\lambda$: EWMA decay weight
- $N$: span in business days
- **Use:** Used for volatility estimates (span 32, λ about 0.06) and for the EWMAC moving averages.
- **Where:** p. 96, p. 97, p. 228, p. 670

### Blended volatility

$$
\sigma_t=0.3\,\sigma_{long,t}+0.7\,\sigma_{EWMA(32),t}
$$

- $\sigma_{EWMA(32),t}$: exponentially weighted standard deviation, span 32
- $\sigma_{long,t}$: long-run average of the volatility estimate
- **Use:** Standard volatility forecast for sizing (reconstructed from the stated weights).
- **Where:** p. 97, p. 116

### Daily price-unit volatility

$$
\sigma_p=\frac{P\times\sigma_\%}{16}
$$

- $\sigma_p$: daily standard deviation in price points
- $16$: square root of 256 business days
- **Use:** Denominator for risk-adjusting trend forecasts.
- **Where:** p. 72, p. 180, p. 673

### EWMAC trend forecast

$$
F=\max\left(\min\left(s_N\frac{EWMA_N(p)-EWMA_{4N}(p)}{\sigma_p},20\right),-20\right)
$$

- $p$: back-adjusted price
- $N$: fast span: 2, 4, 8, 16, 32 or 64
- $s_N$: forecast scalar: 12.1, 8.53, 5.95, 4.10, 2.79, 1.91
- **Use:** Trend rule family behind strategies seven to nine.
- **Where:** p. 180, p. 191, p. 204

### Carry forecast

$$
C=\frac{(P_{near}-P_{held})/\Delta t}{P\times\sigma_\%},\quad F=\max(\min(30\,EWMA_{span}(C),20),-20)
$$

- $P_{near},P_{held}$: price of the nearer contract and of the held contract. If the front is held, use P_held − P_further instead
- $\Delta t$: years between the two expiries
- $span$: smoothing span: 5, 20, 60 or 120 days
- **Use:** Strategy ten carry rule (reconstructed).
- **Where:** p. 238, p. 240, p. 247

### Combined forecast

$$
F^{comb}_i=\max\left(\min\left(FDM\sum_j w_{i,j}F_{i,j},20\right),-20\right)
$$

- $w_{i,j}$: forecast weight of rule j for instrument i (weights sum to 1)
- $FDM$: forecast diversification multiplier
- **Use:** Combining rules into one forecast per instrument.
- **Where:** p. 209, p. 222

### Diversification multipliers

$$
IDM\text{ or }FDM=\frac{1}{\sqrt{w\,\rho\,w^T}}
$$

- $w$: vector of weights
- $\rho$: correlation matrix, negative values floored at 0
- **Use:** Cap the FDM at 2 and the IDM at 2.5. Re-estimate annually and smooth with a 30-day EWMA.
- **Where:** p. 688, p. 689

### Buffer zone

$$
B=0.1\,\bar N,\; B^L=\mathrm{round}(N-B),\;B^U=\mathrm{round}(N+B)
$$

- $\bar N$: average position, i.e. the position at forecast +10
- $N$: unrounded optimal position
- **Use:** No trade if B^L ≤ current ≤ B^U; otherwise trade to the nearest edge.
- **Where:** p. 193

### Minimum capital

$$
Capital_{min}=\frac{4\times M\times P\times FX\times\sigma_\%}{IDM\times w\times\tau}
$$

- $4$: minimum of four contracts at the average position
- **Use:** Instrument eligibility.
- **Where:** p. 86, p. 127

### Sharpe ratio standard error

$$
se(SR)=\sqrt{\frac{1+0.5SR^2}{N}}
$$

- $N$: number of return observations
- **Use:** Shows that performance differences between instruments are rarely significant.
- **Where:** p. 117

### Annualisation

$$
\sigma_{ann}=16\,\sigma_{daily},\quad SR_{ann}=16\,SR_{daily}
$$

- $16$: \sqrt{256}
- **Use:** Valid only with no autocorrelation and well-behaved returns.
- **Where:** p. 47, p. 49

### Tail ratios

$$
LT=\frac{q_{1}/q_{30}}{4.43},\quad UT=\frac{q_{99}/q_{70}}{4.43}
$$

- $q_k$: k-th percentile of demeaned daily returns
- $4.43$: value of the raw ratio under a Gaussian distribution
- **Use:** Robust fat-tail measure. Values above 1 mean fatter than normal (reconstructed).
- **Where:** p. 50, p. 52

### Volatility regime multiplier

$$
M_t=EWMA_{10}(2-1.5\,Q_t),\quad V_t=\sigma_{\%,t}/\overline{\sigma}_{10y}
$$

- $Q_t$: quantile of V_t within the instrument's history to date
- $M_t$: multiplier applied to the raw forecast before scaling
- **Use:** Strategy thirteen (on trend rules) and strategy twenty-seven.
- **Where:** p. 297, p. 301, p. 509

### Normalised price

$$
P^N_t=P^N_{t-1}+100\frac{p_t-p_{t-1}}{\sigma_{p,t}}
$$

- $P^N_t$: volatility-normalised cumulative price
- **Use:** Input to strategies seventeen to nineteen and twenty-two. The asset-class index averages the daily changes of P^N across instruments.
- **Where:** p. 353, p. 363

### Breakout forecast

$$
F=EWMA_{h/4}\left(40\frac{p_t-\tfrac{1}{2}(\max_h+\min_h)}{\max_h-\min_h}\right)\times s_h
$$

- $h$: lookback: 10, 20, 40, 80, 160 or 320 days
- $s_h$: scalar between 0.60 and 0.74
- **Use:** Strategy twenty-one (reconstructed).
- **Where:** p. 390, p. 393

### Acceleration

$$
A_{N,t}=F^{EWMAC(N,4N)}_t-F^{EWMAC(N,4N)}_{t-N}
$$

- $F^{EWMAC}$: scaled EWMAC forecast
- **Use:** Strategy twenty-three, N = 8 to 64, scalars about 1.9 to 2.05 (reconstructed).
- **Where:** p. 411, p. 412

### Minimum-variance spread ratio

$$
p^{\Delta}=Rp_a-p_b,\quad R=\sigma_{p,b}/\sigma_{p,a}
$$

- $R$: hedge ratio (correlation term dropped)
- $\sigma_{p}$: daily price-change standard deviation
- **Use:** Strategy twenty-eight spreads.
- **Where:** p. 521, p. 548

### Dynamic optimisation objective

$$
TE=\sqrt{e^T\Sigma e}+50\,\delta,\quad e=w^*-w
$$

- $w^*$: candidate integer-contract weights
- $w$: unrounded optimal weights
- $\Sigma$: covariance of instrument % returns
- $\delta$: trading cost in weight units
- **Use:** Strategy twenty-five, with the buffer B_σ = 0.05τ.
- **Where:** p. 449, p. 458, p. 472

### Overlay multiplier

$$
m=\min\left(1,\frac{X_{max}}{X}\right)
$$

- $X$: portfolio risk (limit 30%), jump risk (75%), correlation-shock risk (65%) or leverage (20)
- **Use:** The final multiplier is the minimum of the four (reconstructed).
- **Where:** p. 649, p. 650, p. 652, p. 654, p. 655

## Strategies

### Strategy 4: risk-parity buy-and-hold portfolio

- **Edge:** Collects risk premia (equity, bond, commodity) across many instruments, with each sized to an equal risk share.
- **Signals:** None. Always long, with daily volatility resizing.
- **Parameters:** τ = 20%. Handcrafted weights (equal by asset class, then by group, then by instrument). IDM from table 16. Instruments need cost < 0.01 SR, volume ≥ 100 contracts/day, and capital for 4 contracts.
- **Limitations:** Backtest flattered by secular falls in rates and repricing of equities. Instruments can fall together, so average drawdown is larger (-24.7%). A single instrument does not justify a 20% risk target.
- **Where:** p. 118, p. 127, p. 131, p. 141

### Strategy 9: multiple EWMAC trend

- **Edge:** Trend-following risk premium and behavioural persistence, with positive skew.
- **Signals:** EWMAC(N,4N) for N = 2, 4, 8, 16, 32, 64 on back-adjusted prices, risk-adjusted, scaled and capped. Rules that break the 0.15 SR cost limit are dropped and the rest equal-weighted with the FDM.
- **Parameters:** Turnover per rule: 98.5, 50.2, 25.4, 13.2, 7.6, 5.2. Buffer F = 0.1. Trade daily on closing prices.
- **Limitations:** Fast rules (EWMAC2/4) stopped working after about 1990 and are expensive. Returns roughly halved after 2010. Equity trend is weak. Worst backtest year was 2018 (-12%).
- **Where:** p. 202, p. 212, p. 221, p. 226

### Strategy 10: carry

- **Edge:** Carry risk premium. Realised return was 1.15 per unit of expected carry in the backtest.
- **Signals:** Annualised, risk-adjusted carry from adjacent expiries, smoothed with EWMA spans 5/20/60/120, scaled ×30 and capped at ±20.
- **Parameters:** FDM 1.04 with 4 spans. Turnover 1.2 to 5.8 per span. Hold a fixed month for seasonal commodities.
- **Limitations:** Mismeasured when the front contract is held (seasonality in Bund, Eurostoxx dividends). Single instruments show negative skew. Flat since late 2017. Weak in agriculturals.
- **Where:** p. 238, p. 246, p. 253, p. 258

### Strategy 11: 60/40 trend and carry

- **Edge:** Combines two weakly correlated premia (correlation 0.36).
- **Signals:** Trend weight 60% split over the affordable EWMAC speeds; carry 40% split over the affordable spans. FDM from table 52. Combined forecast capped at ±20.
- **Parameters:** For example, Eurodollar uses EWMAC32/64 at 30% each and the four carry spans at 10% each. τ = 20%.
- **Limitations:** The trend/carry mix was chosen from backtest results. Diversification benefits depend on holding many instruments.
- **Where:** p. 264, p. 267, p. 268, p. 271

### Strategy 13: volatility-regime scaled trend

- **Edge:** Trend rules lose money in high-volatility regimes.
- **Signals:** Multiply the raw EWMAC forecast by M = EWMA10(2 − 1.5Q), where Q is the historical quantile of current vol relative to its 10-year average. Then scale and cap.
- **Parameters:** Apply to trend only. Adjusting carry adds nothing; if carry is adjusted, its scalar drops to 23.
- **Limitations:** Somewhat worse skew. Underperformed in 2008, which was a high-vol year that suited trend.
- **Where:** p. 297, p. 301, p. 303

### Strategy 16: trend/carry allocation by relative performance

- **Edge:** Relative performance of trend versus carry shows positive autocorrelation at a one-year horizon.
- **Signals:** RP = 256-day sum of (trend return − carry return) ÷ τ. Trend weight = EWMA30 of clip(0.5 + RP/2, 0, 1). Variant: equities at 10% trend / 90% carry.
- **Parameters:** One-year lookback, 30-day smoothing.
- **Limitations:** Factor timing is hard. Gains are small. The equity tilt was chosen after seeing results.
- **Where:** p. 333, p. 334, p. 337

### Strategy 21: breakout

- **Edge:** Trend-like signal that is less dependent on volatility normalisation.
- **Signals:** Price position within the rolling h-day range, scaled ×40 and smoothed with span h/4, for h = 10 to 320.
- **Parameters:** Scalars 0.60 to 0.74. Turnover 74.7 down to 2.0. In combination, trend 30% and breakout 30%.
- **Limitations:** Correlation with EWMAC is 0.97, so it adds little diversification.
- **Where:** p. 390, p. 393, p. 396, p. 400

### Strategy 22: value (5-year mean reversion)

- **Edge:** Very slow mean reversion. Its negative correlation with trend helps diversify.
- **Signals:** Minus the 5-year average daily outperformance of the normalised price relative to its asset-class index, smoothed with span 30.
- **Parameters:** Scalar 7.27. 5% forecast weight inside the convergent bucket.
- **Limitations:** Loses on its own (Sharpe -0.06). The weight was fitted in-sample.
- **Where:** p. 404, p. 406, p. 407

### Strategy 23: acceleration

- **Edge:** Detects trends starting and ending earlier than EWMAC. Low beta.
- **Signals:** Change in the EWMAC(N,4N) forecast over N days, for N = 8, 16, 32, 64.
- **Parameters:** Scalars 1.87 to 2.05. FDM 1.55 for 4 variations. 30% of the divergent weight.
- **Limitations:** Expensive (turnover 15 to 64). Weaker than EWMAC on its own.
- **Where:** p. 411, p. 417, p. 419

### Strategy 24: skew

- **Edge:** Investors overpay for positive skew, so holding negatively skewed assets earns a premium.
- **Signals:** Minus the rolling skew of % returns over 60/120/240 days, smoothed with span w/4.
- **Parameters:** Scalars 33.3, 37.2, 39.2. Weight 20% of the forecast (half the convergent bucket).
- **Limitations:** Long-biased, with beta 0.62. Skew estimates are not robust to single outliers.
- **Where:** p. 424, p. 428, p. 431, p. 438

### Strategy 25: dynamic optimisation

- **Edge:** Lets small accounts approximate a large diversified portfolio.
- **Signals:** Greedy integer search minimising tracking error plus 50 × cost, starting from zero positions and adding one contract at a time in the forecast's direction.
- **Parameters:** Covariance from 32-day vol and 6-month weekly correlations. Buffer = 0.05τ. Trade fraction α = max((T − B)/T, 0).
- **Limitations:** Needs code. May miss the global optimum. Forecast sign flips force full closes.
- **Where:** p. 446, p. 447, p. 458, p. 461

### Strategy 27: safer fast mean reversion

- **Edge:** Mean reversion over a few days, run only in the direction of the trend.
- **Signals:** Forecast = (EWMA5 of daily closes − price) ÷ σ_p, checked hourly. Set to zero if its sign disagrees with EWMAC16. Multiply by the vol multiplier M.
- **Parameters:** Scalar about 20 (9.3 without the overlay), cap ±20. One-lot limit orders bracketing the price. Market order if more than one contract away. No buffering. Cancel orders overnight.
- **Limitations:** Only about 10 years of hourly data. The author distrusts a backtested Sharpe above 2. Capacity is limited. Needs full automation. Single instruments have ugly skew.
- **Where:** p. 479, p. 484, p. 499, p. 505

### Strategy 28: cross-instrument spreads

- **Edge:** Hedges out market direction, giving low-correlation return streams.
- **Signals:** EWMAC or carry applied to the synthetic price R·p_a − p_b.
- **Parameters:** R = σ_b/σ_a, rounded. τ = 10%. Buffer the b leg only.
- **Limitations:** Requires high leverage and carries correlation risk. Costs about 8× the outright legs. Sharpe close to zero for carry in US bond spreads.
- **Where:** p. 518, p. 521, p. 541, p. 547

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 0.31 | Sharpe ratio | S&P 500 micro, buy and hold one contract, 41 years | backtest | p. 52 |
| 0.34 | Median Sharpe ratio across instruments | Strategy two, fixed risk scaling (strategy one was 0.13) | backtest | p. 89 |
| 0.85 | Sharpe ratio | Jumbo 102-instrument buy-and-hold portfolio (strategy four) | backtest | p. 142 |
| 1.14 | Sharpe ratio | Strategy nine multiple trend, Jumbo portfolio | backtest | p. 224 |
| 0.94 | Sharpe ratio | Strategy ten carry, Jumbo portfolio | backtest | p. 257 |
| 1.27 | Sharpe ratio | Strategy eleven 60/40 trend/carry, Jumbo portfolio; return 26.5%, beta 0.30 | backtest | p. 271 |
| 0.36 | Correlation | Between strategy nine trend and strategy ten carry returns | backtest | p. 259 |
| 1.39 | Sharpe ratio | Strategy eleven with vol-regime adjustment on EWMAC only | backtest | p. 303 |
| 1.38 | Sharpe ratio | Carry, trend and skew combined, Jumbo portfolio | backtest | p. 438 |
| 1.22 | Sharpe ratio | Dynamic optimisation, $500,000, 100 instruments; correlation 0.99 with the $50m Jumbo portfolio | backtest | p. 464, p. 466 |
| 1.06 | Sharpe ratio | Dynamic optimisation at $100,000 (adjusted static selection: 0.73) | backtest | p. 468 |
| 2.14 | Sharpe ratio | Strategy twenty-seven safer fast mean reversion, Jumbo, hourly data since 2013 | backtest | p. 505 |
| 0.8 | Sharpe ratio | Strategy twenty-six fast mean reversion since 2013 (shown as 0.80); monthly skew -1.46 | backtest | p. 492 |
| 38% | Kelly-optimal risk target | S&P 500 buy and hold, compounded over 40 years; final value goes to zero near 60% | backtest | p. 78 |
| 0.15 | Sharpe ratio after costs | EWMAC2 on all Jumbo instruments with costs of -9.3% a year | backtest | p. 205 |
| 0.6% | Spread cost saved by the execution algo | Author's personal trading, Sept 2020 to April 2022; about one sixth of market-order cost | live | p. 621 |
| 30% | Average margin usage | Author's account running τ = 25% | live | p. 627 |
| $72,000 | Minimum capital | S&P 500 micro, 4 contracts, τ = 20% | argument | p. 87 |
| $50 million | Capital assumed | To trade the 102-instrument Jumbo portfolio without rounding problems | argument | p. 141 |
| 1.15 | Realised return per $1 of expected carry | Carry backtest across instruments | backtest | p. 237 |
| just under 5% | Fraction of time the risk overlay is active | Strategy eleven backtest | backtest | p. 657 |

## Limitations

- Costs are today's risk-adjusted costs projected onto history, so past costs are likely understated. This matters most for fast rules that looked profitable mainly before 1990. (p. 116, p. 155, p. 214)
- Long-only and long-biased results are flattered by secular falls in rates and inflation and by equity repricing (US P/E rose from about 10 to nearly 40). This is unlikely to repeat. (p. 124, p. 174)
- The universe is selected with today's liquidity screens, which introduces survivorship bias (for example, delisted pork bellies). The author judges it minor. (p. 146)
- Several choices were made in-sample: the 60/40 mix, the 5% value weight, the 40/60 spot-trend blend and the equity trend down-weighting. (p. 267, p. 313, p. 339, p. 406)
- The fast mean-reversion tests use under ten years of hourly data and approximate limit-order fills. Capacity is limited. (p. 488, p. 505)
- Relative value spreads need high leverage, carry correlation risk and high costs. Spread carry did not work on US bond spreads. (p. 519, p. 547)
- Data and method exclusions: closing prices only, no volume data, no fundamental data, no intraday finer than hourly, and no single stocks or options. (p. 15, p. 16)
- The risk overlay did not act during the 2020 COVID crash or the 2022 Ukraine invasion. (p. 657)
- The backtests use non-compounded fixed capital. Live trading must compound, or use half-compounding, so that positions shrink after losses. (p. 83, p. 634)

## Quotes

> "Carry seems like free money. But there are no free lunches in finance, apart from perhaps diversification." (p. 237)

> "I do not trust a backtested Sharpe ratio over two." (p. 505)

> "If you receive a margin call, then your risk management process has already gone badly wrong!" (p. 645)

## Glossary

- **Jumbo portfolio**: The 102 instruments that pass liquidity and cost filters, run with $50m notional capital and handcrafted weights.
- **EWMAC**: Exponentially weighted moving average crossover: fast EWMA minus slow EWMA, with slow span four times the fast span.
- **Forecast scalar**: The constant that sets a rule's average absolute forecast to 10, pooled across instruments.
- **Turnover**: Number of times per year the average position is traded.
- **Handcrafting**: Top-down equal weighting by asset class, then group, then instrument (or by style, then rule, then variation for forecasts).
- **Back-adjustment**: Stitching expiries into a continuous price by shifting older prices by the gap at each roll.
- **Contango/backwardation**: Upward-sloping curve (negative carry) and downward-sloping curve (positive carry).
- **Synthetic spot**: Back-adjusted price with the cumulative carry removed.
- **Butterfly/triplet**: Three-leg relative value position: short the body, long the two wings.
- **Half compounding**: Notional capital is capped at its starting value, so profits are withdrawn while losses reduce position size.
- **First notice date**: Earliest date a long holder can be assigned delivery. Roll before it.
- **Samuelson effect**: Futures volatility rises as expiry approaches.
