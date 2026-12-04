---
id: book-option-volatility-and-pricing-sheldon-natenberg-2015
title: "Option Volatility and Pricing: Advanced Trading Strategies and Techniques (Second Edition)"
authors: "Sheldon Natenberg"
year: "2015"
topics: ["options", "volatility", "risk-management", "position-sizing", "futures", "time-series", "execution", "new:volatility-surface"]
source: {"pdf": "option-volatility-and-pricing-sheldon-natenberg-2015.pdf", "sha256": "8df52731773ad75f51c338fafe4a81f92457b0c9f5ba47e06bb4ae8886120e4c", "pages": 588}
distilled: {"date": "2026-12-04", "input_sha256": "b422c3de55f9fb1d073594b32d37e49ebaee8a19a3b62c2d9e8bba920c78ff39", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 18, "cost_usd": 5.4343, "input_tokens": 656310, "output_tokens": 202292, "seconds": 1308.745}
alerts: ["number '10.415' (Excess kurtosis of S&P 500 daily changes) is not on p. 498-500 or the page next to them", "number '$525,000' (Variance-swap buyer's profit if realized volatility reaches 50) does not appear in the input"]
---

# Option Volatility and Pricing: Advanced Trading Strategies and Techniques (Second Edition)

Sheldon Natenberg, 2015

## TL;DR

- An option's value is set by the future realized volatility of the underlying, while implied volatility only describes its price. Buy options, or positive-vega spreads, when implied volatility is below your forecast. Sell options, or negative-vega spreads, when it is above. Then delta-hedge dynamically. Over many trades the profit converges to the theoretical edge, but any single hedge can differ widely from it. (p. 108, p. 147, p. 216)
- Choose the spread and its size by how much error it can absorb, not by the size of the edge. Compute the breakeven (position implied) volatility and size up only when it is far from your forecast. A 2-point cushion may be no cushion at all. Spreads with limited risk, such as butterflies and ratio spreads, can be run larger than straddles. (p. 111, p. 183-184, p. 257, p. 440)
- Greeks describe the position only under current conditions. Delta, gamma and vega move with price, volatility and time, so stress-test the position across scenarios. Also check the net contract position left after an extreme move, and watch higher-order measures such as vanna, charm, speed and volga. Short at-the-money options close to expiration in low volatility are the most dangerous exposure. (p. 152, p. 171, p. 435-441, p. 494)
- Model assumptions break in known ways: price gaps, volatility that changes over the option's life, fat tails (S&P 500 excess kurtosis about 10.4), and volatility that depends on the price level. The skew and the term structure are how the market corrects for these. Model them, for example as a floating skew in standard-deviation units with IV as a percent of ATM IV, and trade their slope (risk reversals), their curvature (strangles against straddles) and their spacing across expirations (calendars, time butterflies). (p. 486-501, p. 507-516, p. 519-523)
- Historically, implied volatility has usually been above the realized volatility that followed it, by up to 10 points in calm years on the S&P 500 from 2002 to 2010. In crises it can be wrong by much larger amounts in either direction. Changes in the VIX did not predict changes in realized volatility (correlation +0.1561). VIX futures do not track the spot index: in contango they roll down and move less than the index. (p. 413-415, p. 539, p. 542-546)
- Put-call parity and synthetic equivalents connect every strategy to the underlying. Use them to find the cheapest way to build a position, to back out implied forwards, rates and dividends, and to recognize arbitrage (conversions, reversals, boxes, rolls). These carry their own risks: execution, pin, settlement, interest-rate and dividend risk. (p. 285, p. 291-297, p. 305-308)

## Key concepts

### Theoretical value as discounted expected value

- **Definition:** The price at which a buyer just breaks even over the long run. It equals the probability-weighted payoff at expiration, with the underlying's expected value set equal to the forward price, discounted according to how the option settles.
- **Intuition:** Like the house edge in roulette: a positive edge pays off only over many repetitions, and only if you survive the short run.
- **When to use:** As the reference for judging whether a market price is too high or too low, before any trade.
- **Where:** p. 71-78

### Volatility as an annualized standard deviation that scales with the square root of time

- **Definition:** Volatility is a one-standard-deviation percentage move over one year. Over a shorter period it scales by the square root of time; the book uses 256 trading days so that daily volatility is annual volatility divided by 16, and weekly is annual divided by about 7.2.
- **Intuition:** Lets you turn an implied volatility into daily or weekly move ranges and check it against observed moves.
- **When to use:** To sanity-check a volatility input against recent daily or weekly price changes.
- **Where:** p. 94-98

### Realized vs implied volatility

- **Definition:** Realized volatility is the annualized standard deviation of the underlying's log returns over a given window. Implied volatility is the volatility input that makes the model value equal to the market price. It depends on the model used and needs inputs observed at the same time as the price.
- **Intuition:** Realized volatility is like the climate and the forecast; implied volatility is what people in the street are wearing.
- **When to use:** Compare implied with your forecast of future realized volatility to decide whether to buy or sell options.
- **Where:** p. 102-108

### Delta, gamma, theta, vega, rho

- **Definition:** Delta is the sensitivity to the underlying price, which also serves as the hedge ratio and the equivalent underlying position. Gamma is the change in delta. Theta is time decay. Vega is the sensitivity to volatility. Rho is the sensitivity to interest rates. Position Greeks add up across legs.
- **Intuition:** Delta measures directional risk and gamma measures risk from the size of moves. Gamma and theta almost always have opposite signs: you are paid either by movement or by time, not both.
- **When to use:** Summing exposures across a position and deciding which risks to accept.
- **Where:** p. 117-135

### Dynamic hedging and replication

- **Definition:** Rebalance the delta hedge at intervals for the whole life of the option. With correct inputs, the present value of all hedge cash flows equals the theoretical value, so a trade made away from value locks in the difference on average.
- **Intuition:** Each rebalance starts a new bet that depends only on volatility. Long gamma buys low and sells high; short gamma does the reverse.
- **When to use:** To capture the gap between price and value without taking a directional view.
- **Where:** p. 136-151

### Breakeven (position) implied volatility

- **Definition:** The volatility over the option's life at which a position theoretically breaks even. A first approximation is evaluation volatility minus edge divided by vega, using signed values.
- **Intuition:** The distance between your forecast and the breakeven volatility is your margin for error.
- **When to use:** Sizing positions and comparing candidate spreads.
- **Where:** p. 133-134, p. 147, p. 251, p. 440

### Volatility-spread taxonomy by gamma/vega sign

- **Definition:** Long straddles, long strangles, short butterflies and backspreads are +gamma/+vega. Their mirror images are -gamma/-vega. A long calendar is -gamma/+vega and a short calendar is +gamma/-vega.
- **Intuition:** A calendar is the only common spread that wants realized and implied volatility to move in opposite directions, such as a quiet market waiting on news.
- **When to use:** Matching the structure to your view of both realized and implied volatility.
- **Where:** p. 195, p. 205, p. 214-215

### Gamma rent

- **Definition:** For a delta-hedged position, theta is the rent paid, or earned, for holding gamma. Over any interval the breakeven move is roughly one standard deviation.
- **Intuition:** You lose theta every day and win back hedging profits when the market moves.
- **When to use:** Quick daily P&L intuition for books that are long or short gamma.
- **Where:** p. 387

### Put-call parity and synthetics

- **Definition:** For a European option, call minus put equals the present value of the forward minus the strike. Long call plus short put at the same strike is a synthetic forward, and one option hedged with the underlying is synthetically the other option at the same strike.
- **Intuition:** A call and a put at the same strike carry the same volatility risk. Only strike and expiration matter for volatility exposure.
- **When to use:** Choosing the cheapest way to execute, inferring implied forwards, rates and dividends, and spotting conversion or reversal arbitrage.
- **Where:** p. 271-277, p. 284-291

### Volatility term structure and forward volatility

- **Definition:** Implied volatility differs by expiration. Front months move most and back months mean-revert toward a long-run level. Total variance adds over time, so a forward volatility can be computed between any two expirations.
- **Intuition:** Vegas summed across months mislead. Scale them by each month's relative responsiveness, the book's 'whippiness' factor.
- **When to use:** Measuring vega risk across months and finding a mispriced expiration month.
- **Where:** p. 408, p. 416-427

### Volatility skew (investment, demand, balanced)

- **Definition:** Implied volatility varies by strike. Equity indexes show an investment skew, with downside strikes rich because of put buying and call overwriting. Commodities show a demand skew, with upside strikes rich. Model it as a floating skew in standard deviations from ATM, with IV expressed as a percent of ATM IV.
- **Intuition:** The skew is how the market prices fat tails, gaps and volatility that depends on the price level, none of which Black-Scholes includes.
- **When to use:** Valuing away-from-the-money options, skew-adjusted deltas, risk reversals and kurtosis trades.
- **Where:** p. 503-517

### Market-implied distribution from butterflies

- **Definition:** The price of a butterfly centered at strike X, divided by the strike spacing, approximates the probability that the underlying finishes at X.
- **Intuition:** Butterfly prices across all strikes add up to the strike width, so they map out a probability distribution.
- **When to use:** Comparing your own view of the distribution with the market's to find skew or kurtosis trades.
- **Where:** p. 524-528

### Path dependence of hedged option value

- **Definition:** Even when realized volatility over the option's life is the same, a delta-hedged at-the-money straddle earns more if volatility arrives near expiration, when gamma is high. Out-of-the-money options behave the other way round.
- **Intuition:** When volatility arrives matters, not only how much of it there is.
- **When to use:** Judging long or short gamma positions around scheduled events close to expiration.
- **Where:** p. 486-489

### Variance swaps and VIX

- **Definition:** A variance swap settles on realized variance computed with zero mean and population variance. The VIX is the cost of a strip of out-of-the-money SPX options weighted by 1/X², interpolated to 30 days.
- **Intuition:** Weighting by 1/X² gives constant variance exposure, but not constant volatility exposure, which is why these contracts settle in variance.
- **When to use:** Getting volatility exposure without dynamic hedging, or hedging gamma and vega books.
- **Where:** p. 530-537, p. 552-553

## Formulas

### Stock forward price

$$
F = S(1+rt) - \sum_i d_i(1+r_i t_i) \approx S(1+rt) - D
$$

- $F$: forward price
- $S$: spot stock price
- $r$: interest rate to maturity
- $t$: time to maturity in years
- $d_i$: i-th expected dividend
- $r_i, t_i$: forward rate and time from the payment of dividend i to maturity
- $D$: total dividends
- **Use:** Center of the price distribution in pricing models; basis for cash-and-carry trades.
- **Where:** p. 32-34

### Currency forward

$$
F = S\,\frac{1+r_d t}{1+r_f t}
$$

- $S$: spot rate, domestic units per foreign unit
- $r_d$: domestic interest rate
- $r_f$: foreign interest rate
- $t$: time in years
- **Use:** Forward price for FX options (Garman-Kohlhagen).
- **Where:** p. 35, p. 116

### Implied rate and implied dividend

$$
r = \frac{(F+D)/S - 1}{t},\qquad D = S(1+rt) - F
$$

- $F$: market forward price
- $S$: spot price
- $D$: dividends
- $r$: interest rate
- $t$: time in years
- **Use:** Back out the market consensus for an input before treating a price gap as arbitrage.
- **Where:** p. 38

### Put-call parity (European)

$$
C - P = \frac{F - X}{1 + rt};\quad \text{stock approx: } C-P \approx S - X + Xrt - D
$$

- $C, P$: call and put prices, same strike and expiration
- $F$: forward price of the underlying
- $X$: strike
- $r$: interest rate
- $t$: time in years
- $S$: stock price
- $D$: dividends expected before expiration
- **Use:** Synthetics, conversion and reversal arbitrage, implied forwards for serial-month index options. With futures-type settlement, C - P = F - X.
- **Where:** p. 285, p. 289, p. 309, p. 479-480

### Box value

$$
V_{box} = \frac{X_h - X_l}{1+rt}
$$

- $X_h, X_l$: higher and lower strikes
- $r$: interest rate
- $t$: time in years
- **Use:** Pricing a box; trading a box is equivalent to borrowing or lending.
- **Where:** p. 299, p. 309

### Square-root-of-time volatility scaling

$$
\sigma_t = \sigma_{annual}\sqrt{t};\quad \sigma_{day}\approx \sigma_{annual}/16,\; \sigma_{week}\approx \sigma_{annual}/7.2
$$

- $\sigma_{annual}$: annualized volatility
- $t$: period length in years
- **Use:** Turning a volatility into expected daily or weekly move ranges.
- **Where:** p. 95-96

### Delta-gamma value approximation

$$
C_{new} \approx C + \Delta (S_2-S_1) + \tfrac{1}{2}\Gamma (S_2-S_1)^2
$$

- $C$: current option value
- $\Delta$: delta, in decimal form
- $\Gamma$: gamma
- $S_1, S_2$: old and new underlying price
- **Use:** Estimate the option value after a price move. The book prints S1 - S2, but S2 - S1 is the correct form.
- **Where:** p. 124

### Black-Scholes generalized (carry b)

$$
C = Se^{(b-r)t}N(d_1) - Xe^{-rt}N(d_2),\; d_1 = \frac{\ln(S/X) + (b+\sigma^2/2)t}{\sigma\sqrt{t}},\; d_2 = d_1 - \sigma\sqrt{t}
$$

- $S$: underlying price
- $X$: strike
- $t$: years to expiration
- $r$: domestic interest rate
- $\sigma$: annualized volatility
- $b$: carry: r for stock, 0 for futures (Black), r - r_f for currencies
- $N$: cumulative standard normal distribution
- **Use:** European option valuation. N(d2) is the probability of finishing in the money; delta is e^{(b-r)t}N(d1).
- **Where:** p. 358, p. 366-367, p. 370

### At-the-forward approximation (40% rule)

$$
TV \approx \frac{0.4\, F\, \sigma \sqrt{t}}{1+rt}
$$

- $F$: forward price (equal to the strike for an at-the-forward option)
- $\sigma$: volatility in decimal form
- $t$: time in years
- $r$: interest rate
- **Use:** Quick value of an at-the-money option without a model. It overstates slightly at high volatility and long maturities.
- **Where:** p. 369-370

### ATM theta approximation

$$
\theta \approx TV_t\left[1 - \sqrt{(t-1)/t}\right]
$$

- $TV_t$: time value with t days remaining
- $t$: days to expiration
- **Use:** Daily decay of an at-the-money option.
- **Where:** p. 161-162

### Elasticity (lambda)

$$
\Lambda = \Delta \times \frac{S}{TV}
$$

- $\Delta$: delta, decimal form
- $S$: underlying price
- $TV$: option theoretical value
- **Use:** Percent leverage of the option relative to the underlying.
- **Where:** p. 171

### Binomial (CRR) parameters

$$
u = e^{\sigma\sqrt{t/n}},\; d = 1/u,\; p = \frac{(1+bt/n) - d}{u-d},\; C_{i,j} = \frac{pC_{i+1,j+1} + (1-p)C_{i+1,j}}{1+rt/n}
$$

- $n$: number of periods
- $p$: risk-neutral up probability
- $b$: carry parameter
- $C_{i,j}$: option value at step i, height j
- **Use:** American option pricing: at each node replace the value with intrinsic value if intrinsic is larger. 50 to 100 steps are typical.
- **Where:** p. 387, p. 395-396

### Calendar-spread implied volatility (quick)

$$
\sigma_{spread} \approx \frac{O_2 - O_1}{V_2 - V_1}
$$

- $O_1, O_2$: short- and long-dated ATM option prices
- $V_1, V_2$: their vegas per volatility point
- **Use:** Fast check of whether a calendar spread is rich or cheap.
- **Where:** p. 425

### Forward volatility

$$
\sigma_f = \sqrt{\frac{\sigma_2^2 t_2 - \sigma_1^2 t_1}{t_2 - t_1}}
$$

- $\sigma_1, \sigma_2$: implied volatilities to expirations t1 and t2
- $t_1, t_2$: times to expiration
- **Use:** Finding the expiration month that is out of line with the rest of the term structure.
- **Where:** p. 426

### Close-to-close historical volatility (zero mean)

$$
\sigma = \sqrt{\frac{1}{n-1}\sum_{i=1}^n x_i^2}\Big/\sqrt{t},\quad x_i = \ln(p_i/p_{i-1})
$$

- $x_i$: log return
- $n$: number of returns
- $t$: length of the sampling interval in years
- **Use:** Realized volatility estimate. Variance swaps use population variance (divide by n) with zero mean and an annualization factor such as 252.
- **Where:** p. 400, p. 530, p. 574

### Parkinson extreme-value estimator

$$
\sigma = \frac{1}{2\sqrt{n\ln 2}\sqrt{t}}\sqrt{\sum_{i=1}^n \left(\ln\frac{h_i}{l_i}\right)^2}
$$

- $h_i, l_i$: high and low of interval i
- $n$: number of intervals
- $t$: interval length in years
- **Use:** Range-based volatility for markets that trade continuously. It reads low for markets that trade only part of the day.
- **Where:** p. 402-403

### EWMA variance

$$
\sigma^2 = \sum_{i=1}^n \alpha_i r_i^2,\; \alpha \propto \lambda^{\text{age}}(1-\lambda),\; \sum\alpha_i = 1
$$

- $r_i$: returns
- $\lambda$: decay factor, commonly about 0.94
- $\alpha_i$: weights, largest on the most recent return
- **Use:** Volatility forecast that weights recent returns more. It ignores mean reversion.
- **Where:** p. 411-412

### Variance-swap notional conversion

$$
\text{\$ per variance point} = \frac{\text{vega notional}}{2\times \sigma_{strike}};\quad PnL = N_{var}(\sigma_{realized}^2 - \sigma_{strike}^2)
$$

- $\sigma_{strike}$: traded volatility level
- $N_{var}$: dollars per variance point
- **Use:** Sizing variance swaps; shows their convexity at high volatility.
- **Where:** p. 531-532

### Skew x-axis in standard deviations

$$
x = \frac{\ln(X/S)}{\sigma\sqrt{t}}
$$

- $X$: strike
- $S$: spot price (the forward is theoretically better)
- $\sigma$: ATM implied volatility
- $t$: time to expiration
- **Use:** Normalizing the skew so it floats consistently with price, volatility and time (sticky delta).
- **Where:** p. 510

### Quadratic skew model

$$
y = a + bx + cx^2
$$

- $y$: implied volatility at a strike
- $x$: strike measure, e.g. standard deviations from ATM
- $a$: base (ATM) volatility
- $b$: skewness (tilt)
- $c$: kurtosis (curvature), almost always positive
- **Use:** Feeding the skew into the model and measuring sensitivity to its tilt and curvature.
- **Where:** p. 515-516

### Butterfly-implied probability

$$
P(S_T = X) \approx \frac{\text{Butterfly}_{X-\Delta K, X, X+\Delta K}}{\Delta K}
$$

- $\Delta K$: strike spacing
- $S_T$: underlying price at expiration
- **Use:** Recovering the market-implied distribution.
- **Where:** p. 524-525

### Gamma/theta efficiency

$$
E = \Gamma / \Theta
$$

- $\Gamma$: position gamma
- $\Theta$: position theta
- **Use:** For long-gamma spreads, a larger absolute ratio is better; for short-gamma spreads, a smaller one is better. Valid only within a single expiration.
- **Where:** p. 262-263

## Strategies

### Delta-neutral dynamic hedge of a mispriced option

- **Edge:** Captures the gap between the market price and the model value when your forecast of realized volatility is better than the implied volatility.
- **Signals:** Market price below theoretical value (implied below forecast): buy options. Price above value: sell options. Put the hedge on immediately in the underlying: sell it against long calls or short puts, buy it against short calls or long puts.
- **Parameters:** Rebalance either at fixed intervals matched to the sampling interval of your volatility estimate (daily or weekly) or when delta drift crosses a threshold (the book's examples use 500, 1,000 and 1,500 deltas). Hold to expiration, or exit early if implied volatility reprices to your forecast. Breakeven is the implied volatility at the trade price.
- **Limitations:** A single hedge can deviate widely from the expected result. Transaction costs, gaps, volatility timing (path dependence), fat tails, short-sale limits and margin calls all erode the edge. Implied volatility can move against you for long periods before converging.
- **Where:** p. 136-151, p. 218-220, p. 487

### Volatility-spread selection by IV vs forecast

- **Edge:** Expresses a view on volatility level while limiting exposure to wrong inputs.
- **Signals:** Implied below your forecast: positive-vega spreads (long straddles or strangles, short butterflies or condors, backspreads, long calendars). Implied above: the mirror structures. Calendars additionally need a view on implied volatility relative to the underlying's movement.
- **Parameters:** Start roughly delta neutral and compare spreads at similar edge using breakeven volatility, P&L across price scenarios and volga. Size in proportion to the margin for error: in the book's example, 20×10 at a 2-point margin versus 100×50 at a 7-point margin.
- **Limitations:** Straddles and strangles have the least margin for error. Butterflies cost more to execute and need large size. Adding options as adjustments makes the position grow; avoid adjustments that increase size.
- **Where:** p. 216, p. 245-262, p. 265

### Vertical spread built around the ATM option

- **Edge:** Takes a directional view whose delta sign holds under all conditions, plus a volatility edge, because the ATM leg is the most mispriced in points.
- **Signals:** Low implied volatility: buy the ATM option and sell a further OTM strike in the direction of your view. High implied volatility: sell the ATM option and buy the strike on the other side (for a bull call spread, sell the 100 call and buy the 95).
- **Parameters:** Pick the expiration to match the expected horizon of the move. Total delta is spread delta times the number of spreads. Wider strikes give more delta and a larger maximum profit and loss.
- **Limitations:** Profit is capped. Liquidity is poor in far expirations. Spreads with an OTM leg need the move to happen; spreads with an ITM leg only need the price not to fall.
- **Where:** p. 232-244

### Expiration straddle

- **Edge:** Diffusion models ignore gaps, so near-expiry ATM options are often too cheap when many traders are selling time premium.
- **Signals:** A few days before expiration, ATM options trade below their Black-Scholes value (illustration: model 0.75, market 0.65).
- **Parameters:** Buy the ATM straddle delta neutral and usually hold to expiration without adjusting, since deltas and model values are unreliable that close to expiry.
- **Limitations:** Most individual trades lose. The edge depends on occasional gaps or jumps in volatility, so risk only what you can afford to lose repeatedly. Not a trade for every expiration.
- **Where:** p. 494-495

### Calendar/time-butterfly relative month mispricing

- **Edge:** Exploits one expiration month that is mispriced against its neighbors.
- **Signals:** Plot calendar-spread implied volatilities or forward volatilities. A month below the fitted curve is cheap and one above it is rich. Buy the calendar ending in the cheap month and sell the one ending in the rich month (illustration: buy Apr/Jun 2010, sell Jun/Sep 2010 on the EuroStoxx 50).
- **Parameters:** Use ATM options of equal strike. Use the quick spread-IV formula for screening. Hedge futures-month basis with an opposite futures spread when the underlyings differ.
- **Limitations:** Settlement prices may not be tradable. Seasonality (natural gas, agriculture) and front-month instability distort the curve. Rates and dividends affect stock calendars.
- **Where:** p. 208, p. 422-427

### Risk reversal (skew slope trade)

- **Edge:** A view that the skew will steepen or flatten.
- **Signals:** Expect downside implied volatility to rise relative to upside: buy OTM puts and sell OTM calls. Expect the opposite: reverse it.
- **Parameters:** Use 25-delta calls and puts, the strikes most sensitive to skew. Choose quantities for equal vega and hedge delta with the underlying.
- **Limitations:** Delta, gamma and vega drift as conditions change. In equity indexes the relation between spot and implied volatility gives a hidden real-world delta.
- **Where:** p. 516, p. 519-521

### Kurtosis trade (strangles vs straddles, dragonfly)

- **Edge:** A view on the curvature of the skew: whether the wings get richer or cheaper.
- **Signals:** Expect fatter wings: buy OTM strangles and sell ATM straddles. Expect thinner wings: reverse it.
- **Parameters:** Size the legs vega neutral: about two strangles per straddle when the strangle has half the straddle's vega (the dragonfly). About 5-delta wings are most sensitive to kurtosis. Across months, trade strangles of equal vega in two expirations.
- **Limitations:** The vega hedge holds only at current conditions. Changes in the skew model and in overall volatility level still leak into P&L.
- **Where:** p. 521-523

### Conversion / reversal / box arbitrage

- **Edge:** Price gaps between the synthetic and the actual underlying, or between a box and the rate implied by it.
- **Signals:** Combo price above parity value: conversion (buy underlying, sell call, buy put). Below: reversal. Box below the present value of the strike difference: buy it.
- **Parameters:** Value with parity using the forward, rate and dividends. Avoid carrying short ATM options into expiration.
- **Limitations:** Opportunities are small and last seconds; mainly for low-cost professionals. Risks include execution (legging), pin risk, settlement mismatch with US futures options (delta is 100/(1+rt), not 100), interest-rate risk and dividend risk.
- **Where:** p. 283-305

### Stock index arbitrage (program trading)

- **Edge:** Futures trading away from the cost-of-carry fair value.
- **Signals:** Futures rich: sell futures and buy the stock basket. Futures cheap: buy futures and sell stocks.
- **Parameters:** Hold 1+rt units of the cash index per future. Unwind at expiration with market-on-close or market-on-open orders matching the settlement.
- **Limitations:** Floating rates, dividend estimates and short-sale limits. Hedging pressure from long-only managers pushes futures below fair value, so the cheap side is harder to arbitrage.
- **Where:** p. 470-475

### VIX futures curve spreads

- **Edge:** VIX futures follow the SPX implied-volatility term structure, not the spot index.
- **Signals:** Curve in contango with stable shape: long back month, short front month. Backwardation: the reverse. Contango flattening: sell the spread. Backwardation flattening: buy it.
- **Parameters:** Outright long or short futures: expect roll-down in contango, smaller moves than the index and convergence at expiration.
- **Limitations:** No arbitrage link to spot. Settlement on the special opening quotation can jump. Hedge VIX options with futures, and use the futures' volatility, not the index's.
- **Where:** p. 541-550

### Early exercise rules for American options

- **Edge:** Captures dividend or interest value. Short sellers of deep ITM options can also profit when holders fail to exercise.
- **Signals:** Calls: exercise on the day before ex-dividend if the dividend exceeds the interest on the strike plus the price of the OTM put at the same strike. Puts: exercise if the interest on the strike exceeds the dividend plus the price of the OTM call at the same strike, and the daily interest exceeds the companion's theta.
- **Parameters:** Never exercise a call early on a stock that pays no dividend. The blackout period for puts is dividend divided by daily interest on the strike. Futures options with futures-type settlement have no early-exercise value.
- **Limitations:** Exercising gives up the strike protection; buy the companion OTM option if implied volatility is low. Deep ITM options are illiquid.
- **Where:** p. 317-338

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 37.62 percent | Assumed known future realized volatility in the dynamic-hedging example | June 100 call bought at 5.00 (value 5.89, implied 32.40%), stock 97.70, weekly hedging for 10 weeks | argument | p. 136-142 |
| 89.21 | Present value of hedge cash flows vs predicted 89.00 | 100 calls hedged dynamically; the example was constructed to match | argument | p. 141-142 |
| 23.96 | Present value of a short-put dynamic hedge vs predicted 24.00 | Futures option example, March 60 put sold at 1.70 (value 1.46) | argument | p. 150-151 |
| 10.415 | Excess kurtosis of S&P 500 daily changes | January 2003 - December 2012, 2,535 daily changes, standard deviation 1.31% | backtest | p. 498-500 |
| 11.58% | Largest one-day S&P 500 up move (8.84 standard deviations) | 2003-2012 daily data | backtest | p. 500-501 |
| -0.7444 | Correlation of daily percent changes, VIX vs S&P 500 | 2003-2012; VIX moves about 5.7 times the S&P move in the opposite direction | backtest | p. 539 |
| +0.1561 | Correlation of VIX change with the subsequent change in 30-day realized volatility | 2003-2012; essentially no predictive power | backtest | p. 539 |
| -0.3895 | Correlation of 30-day S&P 500 price change with realized volatility | 2003-2012 | backtest | p. 541 |
| 10 percentage points | Amount by which three-month implied overstated subsequent realized volatility for much of the period | S&P 500, 2002-2010; in 2008 implied was at one point too low by almost 50 points | backtest | p. 413 |
| 5.94 | Hedged straddle value under falling volatility vs 12.82 under rising volatility (Black-Scholes 10.46) | 100 straddle, 80 days, realized 28% in both paths, daily delta hedging | argument | p. 487-488 |
| 4.37 | Gain in a 100 straddle from a gap to 105 with one day left at 15% IV | Versus 0.94 with one year left | argument | p. 492 |
| 34.90 | Linear breakeven volatility (%) of a complex position evaluated at 27% | Edge 6.00, vega -0.759; the actual breakeven was about 36% because of positive volga | argument | p. 440, p. 443 |
| 959 | Gamma/theta efficiency of a short straddle vs 1,212 (ratio spread) and 925 (butterfly) | Spreads with similar edge, May options | argument | p. 263 |
| 0.94 | Common EWMA decay factor | Risk-management practice | argument | p. 412 |
| 44.29% | Five-year compounded return of the lower-volatility manager, vs 33.20% for the manager with the higher average | Hypothetical returns showing that dispersion reduces compounded return | argument | p. 352 |
| $525,000 | Variance-swap buyer's profit if realized volatility reaches 50 | Bought at 20 with $10,000 vega notional ($250 per variance point); motivates caps | argument | p. 532 |
| 40 percent | Approximate long-run mean implied volatility of natural gas options | 2009; October options carry the highest IV because of hurricane season | backtest | p. 421 |

## Limitations

- The core models assume frictionless markets, constant rates and volatility, continuous trading without gaps, volatility independent of price, and lognormal returns. Real markets violate all of these, so model values and deltas are least reliable for high-gamma options near expiration. (p. 481-501)
- Theoretical edge is realized only on average over many trades. A single trade, even with correct inputs and continuous hedging, can lose significantly. (p. 136, p. 143, p. 529)
- Implied volatility depends on the model and on contemporaneous inputs. A stale underlying price can shift it noticeably (28.50% vs 26.95% in the example). (p. 106)
- The empirical charts (S&P 500, gold, EuroStoxx, VIX) are descriptive snapshots or single samples, not tested trading rules. The author warns against sweeping conclusions from implied-distribution snapshots. (p. 413, p. 528)
- Model-based replication can fail in crashes. Portfolio insurance in October 1987 cost far more than expected because gaps prevented continuous hedging. (p. 354, p. 493)
- Skew models are unlikely to match market prices under all conditions. Standardizing by standard deviations can produce illogical values, such as option values that rise when volatility falls. (p. 512, p. 517)
- Several printed formulas and tables contain typos (sign errors in the delta-gamma approximation, the d2 formula, breakeven arithmetic, a short-strangle Greek sign, and VIX example values). Verify them before use. (p. 124, p. 133, p. 189, p. 358, p. 534)
- The intended audience is professional floor traders. The book gives no transaction-cost-adjusted backtests and no live track record of any strategy. (p. 15, p. 144)

## Quotes

> "Adjustments do not in themselves alter the expected return; they simply reduce the short-term effects of good and bad luck." (p. 143)

> "In the final analysis, though, it is the future realized volatility that determines an option's value." (p. 108)

> "a 2 percentage point margin for error may be no margin for error at all." (p. 111)

## Glossary

- **Time value (extrinsic value)**: Option price minus intrinsic value. All of an OTM option's price is time value.
- **At the forward**: Strike equal to the forward price. Its delta is closest to 50 and it is a common benchmark.
- **Delta neutral**: Total position delta near zero, so no directional preference under current conditions.
- **Vanna**: Sensitivity of delta to volatility (equivalently, of vega to price).
- **Charm**: Sensitivity of delta to the passage of time.
- **Volga (vomma)**: Sensitivity of vega to volatility.
- **Speed**: Sensitivity of gamma to the underlying price.
- **Color**: Sensitivity of gamma to time.
- **Zomma**: Sensitivity of gamma to volatility.
- **Backspread / frontspread**: Ratio spread with more options bought than sold, or more sold than bought.
- **Iron butterfly**: Straddle combined with an opposite strangle centered on it. Selling one is equivalent to buying a butterfly.
- **Conversion / reversal**: Long underlying plus synthetic short, or short underlying plus synthetic long, at the same strike and expiration.
- **Box**: Conversion at one strike plus reversal at another. Worth the present value of the strike difference.
- **Roll**: Conversion and reversal at the same strike in different months. Value is carry on the strike minus dividends.
- **Pin risk**: Uncertainty about assignment when the underlying settles exactly at the strike.
- **Risk reversal**: OTM put against an OTM call with opposite signs, usually delta hedged. Equivalent to a collar.
- **Dragonfly**: Straddle against two opposite strangles, built to be vega neutral.
- **Floating skew / sticky strike**: Skew that shifts with price and volatility, versus one where each strike keeps a fixed implied volatility.
- **Variance swap**: OTC contract settling on realized variance minus the strike variance, times a notional per variance point.
- **Contango / backwardation**: Longer-dated futures above, or below, shorter-dated ones.
- **Fugit**: Expected time until an American option becomes optimal to exercise early.
- **SPAN**: CME's risk-based margin system, built on a grid of price and volatility scenarios.
