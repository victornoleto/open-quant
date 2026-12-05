---
id: book-volatility-trading-euan-sinclair-2013
title: "Volatility Trading (Second Edition)"
authors: "Euan Sinclair"
year: "2013"
topics: ["volatility", "options", "risk-management", "position-sizing", "kelly-criterion", "behavioral-finance", "leveraged-etfs", "new:variance-premium"]
source: {"pdf": "volatility-trading-euan-sinclair-2013.pdf", "sha256": "1c32b3c0d846654a84aa4c6498b6155958c4809ba16eab148056221db56abf7e", "pages": 298}
distilled: {"date": "2026-12-05", "input_sha256": "f7acd6e71dd3e33b18961e6577551674a212bbbf0cbc5f33f7f7adc1d5c1e6f6", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 8, "cost_usd": 2.6263, "input_tokens": 289362, "output_tokens": 100559, "seconds": 653.2860000000001}
alerts: ["number '65 to 80 percent' (variance of implied volatility surface changes explained by parallel shifts) does not appear in the input", "number '$7,952' (average profit when hedging five times daily vs $9,791 weekly (expected $10,000)) does not appear in the input", "number '2,615.2' (standard deviation of hedged P/L with daily hedging (5,714.6 weekly)) does not appear in the input"]
---

# Volatility Trading (Second Edition)

Euan Sinclair, 2013

## TL;DR

- The main source of option edge is the gap between your own forecast of realized volatility and the market's implied volatility. To first order, the expected hedged P/L is vega × (implied − realized). Use BSM to translate between prices and volatility, not to measure risk. (p. 15, p. 25, p. 26, p. 30)
- Index implied volatility usually sits above subsequent realized volatility. The book's S&P 500 spread is largest when VIX is low and turns negative above 50. In the author's backtests on Dow stocks the premium is largely missing for single names, so short-variance trades belong mostly on indices. (p. 79, p. 80, p. 226, p. 230, p. 231)
- Point forecasts are not enough. Judge implied volatility against volatility cones (the historical distribution of realized volatility by horizon) and against the market-wide implied/realized spread, and trade only when the edge is clear and you can explain where it comes from. (p. 75, p. 77, p. 82, p. 260)
- Discrete hedging makes P/L strongly path-dependent: a correct volatility forecast can still lose money. P/L dispersion is about sqrt(pi/4)·vega·σ/sqrt(N). Hedging at implied volatility gives a smooth path but an uncertain final result; hedging at realized does the reverse. Utility-based no-trade bands (Zakamouline) are cheaper than fixed-interval hedging for the same risk. (p. 109, p. 122, p. 136, p. 140, p. 143)
- Size with Kelly or fractional Kelly (f ≈ μ/σ² when the edge is small), knowing that overbetting hurts more than underbetting. Estimates from small samples always oversize. For mean-reverting spreads, the optimal log-utility rule adds to the position as it first moves against you, up to about 1.4 standard deviations. Avoid arbitrary P/L stops. (p. 151, p. 152, p. 159, p. 168, p. 175)
- Structural and behavioral effects give tradable patterns: implied volatility rises into earnings, VIX futures converge toward cash VIX, back-month implied volatility overreacts to front-month moves, and the VIX/VXV term-structure ratio can be used to time VXX/VXZ allocations. (p. 90, p. 106, p. 238, p. 240)

## Key concepts

### Volatility estimators (CC, Parkinson, Garman-Klass, Rogers-Satchell, Yang-Zhang)

- **Definition:** Ways of measuring past volatility. Close-to-close uses only closes. The range-based estimators also use open, high and low, and gain efficiency at the cost of bias from discrete sampling, drift or opening jumps.
- **Intuition:** Range estimators squeeze more information from each day. When they diverge from close-to-close, that says something about intraday behavior.
- **When to use:** Measuring historical volatility before forecasting. Run several estimators side by side as a diagnostic; for example, a high Parkinson/close-to-close ratio points to large intraday ranges that matter for hedging.
- **Where:** p. 33, p. 39, p. 40, p. 41, p. 46, p. 47

### First exit time estimator

- **Definition:** Estimates volatility from how long log price takes to touch barriers ±Δ around its current value: σ = Δ/sqrt(E[τ]). The raw estimate is biased high and needs a 1/(1+1/(4n))-type correction.
- **Intuition:** Measures how fast price moves rather than how far, and it holds up against bid-ask noise.
- **When to use:** Online estimation with high-frequency data.
- **Where:** p. 42, p. 43, p. 44, p. 45

### Stylized facts of volatility

- **Definition:** Volatility clusters, mean-reverts and has long memory. Volatility rises when prices fall (the leverage effect, mainly in equities and indices). It correlates strongly with volume, and its distribution is close to log-normal with heavy right skew.
- **Intuition:** Clustering and mean reversion are what make volatility more predictable than price.
- **When to use:** Building forecasts, and adjusting BSM inputs rather than switching to complex models.
- **Where:** p. 54, p. 55, p. 57, p. 60, p. 61, p. 63

### Volatility cone

- **Definition:** The distribution (max, quartiles, min) of realized volatility over nonoverlapping or bias-corrected overlapping windows at several horizons.
- **Intuition:** Shows whether current implied volatility is extreme compared with what has actually happened.
- **When to use:** Deciding whether to sell or buy implied volatility, for example selling only at historically high percentiles.
- **Where:** p. 75, p. 76, p. 77

### Variance premium

- **Definition:** The tendency of implied volatility, especially for indices, to exceed subsequent realized volatility. Explanations offered include payment for insurance, dislike of negative skew and kurtosis, and loss aversion.
- **Intuition:** Selling index volatility earns a risk premium that behaves like beta, much as the long-run equity drift does.
- **When to use:** As a base short-volatility position, as the hurdle any long-volatility trade must clear, and to remove bias from forecasts before comparing them with implied.
- **Where:** p. 79, p. 81, p. 225, p. 226, p. 233, p. 234

### Sticky strike vs sticky delta

- **Definition:** Two rules for how the smile moves with spot. Under sticky strike, each strike keeps its implied volatility. Under sticky delta, the smile floats with spot. A 'backbone' adjustment makes ATM volatility fall as price rises.
- **Intuition:** Which regime holds changes the effective delta: total delta = BSM delta + vega·dσ/dS.
- **When to use:** Hedging so the position stays truly direction-neutral. Derman found sticky strike in range-bound markets and sticky delta in trending ones.
- **Where:** p. 96, p. 97, p. 98

### Corrado-Su implied moments

- **Definition:** A Gram-Charlier extension of BSM that adds skewness and kurtosis terms. It is fitted by least squares across the strikes of one expiry to give implied σ, skew and kurtosis.
- **Intuition:** Replaces one implied volatility per strike with three parameters that can be tracked over time.
- **When to use:** Monitoring smile shape and building skew and kurtosis cones. Only valid for mild non-normality, because the fitted density can go negative.
- **Where:** p. 102, p. 103, p. 104, p. 105

### Utility-based hedging bands

- **Definition:** Hodges-Neuberger finds optimal no-trade bands around a modified delta given risk aversion and costs. Whalley-Wilmott and Zakamouline give closed-form approximations. When delta leaves the band, trade only back to the band edge.
- **Intuition:** Weighs hedging cost against the risk of a mis-hedge. Bands are tighter for short-gamma positions and with higher risk aversion.
- **When to use:** Delta-hedging option positions where transaction costs matter.
- **Where:** p. 114, p. 115, p. 117, p. 120, p. 122

### Choice of hedging volatility

- **Definition:** Hedging at implied volatility gives smooth P/L that depends on the path through gamma. Hedging at realized volatility gives a more certain final P/L but a noisy path.
- **Intuition:** When long gamma in a trend, hedge with a higher volatility and let deltas run. When long gamma in a choppy market, use a lower volatility. Reverse both when short gamma.
- **When to use:** Choosing hedge parameters for a volatility position.
- **Where:** p. 138, p. 139, p. 140, p. 141, p. 143

### Kelly criterion and fractional Kelly

- **Definition:** Bet the fraction of bankroll that maximizes expected log wealth. For small edges with continuous outcomes, f = r/σ².
- **Intuition:** Maximizes long-run growth. Growth falls symmetrically on either side of the optimum but volatility does not, so it pays to err on the small side.
- **When to use:** Position sizing. Fractional Kelly is a crude Bayesian discount on an estimated edge and a way to reduce drawdowns.
- **Where:** p. 148, p. 150, p. 151, p. 152, p. 153

### Volatility drag in leveraged ETFs

- **Definition:** A leveraged ETF with continuous rebalancing equals the naive leveraged return times exp(−½λ(λ−1)σ²t).
- **Intuition:** These products are perpetual instruments exposed to realized volatility, a kind of power option. They do not inevitably decay to zero.
- **When to use:** Trading leveraged ETFs, building long-ETF/short-reference spreads, and pricing options on leveraged ETFs.
- **Where:** p. 243, p. 245, p. 246, p. 247

### Model-free implied variance (VIX)

- **Definition:** The risk-neutral expected variance taken from a strip of OTM puts and calls weighted by 1/X². VIX interpolates the first two S&P 500 expiries to 30 days.
- **Intuition:** Measures variance without assuming any dynamics for the underlying. Cash VIX cannot be traded; VIX futures can.
- **When to use:** Analyzing the volatility level and trading VIX futures, ETNs and options.
- **Where:** p. 235, p. 236, p. 237

## Formulas

### BSM equation from the hedged portfolio

$$
\tfrac12\sigma^2S^2\Gamma+\theta-r(C-\Delta S)=0
$$

- $\sigma$: volatility of returns
- $S$: underlying price
- $\Gamma$: second derivative of option value with respect to S
- $\theta$: time decay
- $r$: interest rate
- $C$: option value
- $\Delta$: hedge ratio
- **Use:** Breaks hedged P/L into gamma gains, theta cost and financing.
- **Where:** p. 23, p. 24

### Instantaneous hedged P/L

$$
\text{P/L}\propto\tfrac12S^2\Gamma(\sigma^2-\sigma_{implied}^2)\approx vega(\sigma-\sigma_{implied})
$$

- $\sigma$: realized volatility
- $\sigma_{implied}$: implied volatility at purchase
- $vega$: sensitivity of price to implied volatility
- $S,\Gamma$: underlying price and gamma
- **Use:** Gives the expected edge of a delta-hedged long option. Reverse the sign for a short.
- **Where:** p. 25, p. 26

### Parkinson estimator

$$
\sigma=\sqrt{\frac{1}{4N\ln2}\sum_{i=1}^N\left(\ln\frac{h_i}{l_i}\right)^2}
$$

- $h_i,l_i$: high and low of period i
- $N$: number of periods
- **Use:** Range-based volatility estimate, about five times more efficient than close-to-close under GBM but biased low.
- **Where:** p. 39

### Yang-Zhang estimator

$$
\sigma=\sqrt{\sigma_o^2+k\sigma_c^2+(1-k)\sigma_{rs}^2},\quad k=\frac{0.34}{1.34+\frac{N+1}{N-1}}
$$

- $\sigma_o^2$: overnight (close-to-open) variance
- $\sigma_c^2$: open-to-close variance
- $\sigma_{rs}^2$: Rogers-Satchell variance
- $N$: number of periods
- **Use:** Minimum-error estimator that handles drift and opening jumps. Check the printed component ratios against the original paper before coding.
- **Where:** p. 41

### Volatility from mean absolute return

$$
\sigma\approx19.896\cdot\frac1N\sum_{t=1}^N|R_t|
$$

- $R_t$: daily return
- $N$: number of days
- **Use:** Rule of thumb: annualized volatility is roughly 20 times the average absolute daily move.
- **Where:** p. 38

### GARCH(1,1) term-structure forecast

$$
E[\sigma_{t+\tau}^2]=V+(\alpha+\beta)^\tau(\sigma_t^2-V),\quad V=\frac{\omega}{1-\alpha-\beta}
$$

- $\omega,\alpha,\beta$: GARCH parameters
- $V$: long-run variance
- $\sigma_t^2$: current conditional variance
- $\tau$: forecast horizon
- **Use:** Forecasts the variance term structure with exponential reversion to the long-run level.
- **Where:** p. 70

### EWMA variance

$$
\sigma_t^2=\lambda\sigma_{t-1}^2+(1-\lambda)r^2
$$

- $\lambda$: decay factor, typically 0.9 to 0.99
- $r$: most recent return
- **Use:** Simple volatility update. It has no mean reversion, so its term structure is flat.
- **Where:** p. 69

### Overlapping-sample variance correction (Hodges-Tompkins)

$$
m=\left[1-\frac{h}{n}+\frac{h^2-1}{3n^2}\right]^{-1},\quad n=T-h+1
$$

- $h$: subseries length
- $T$: total number of observations
- $m$: multiplier applied to variance
- **Use:** Corrects volatility cones built from rolling windows.
- **Where:** p. 76

### Variance premium vs higher moments (Bakshi-Madan)

$$
\frac{\sigma_{rn}^2-\sigma^2}{\sigma^2}\approx-\gamma\sigma\,skew+\frac{\gamma^2}{2}\sigma^2(kurtosis-3)
$$

- $\sigma_{rn}$: risk-neutral (implied) volatility
- $\sigma$: physical volatility
- $\gamma$: risk aversion
- $skew, kurtosis$: physical return moments
- **Use:** Backs out the risk aversion implied by one market and applies it to another to compare relative richness.
- **Where:** p. 79

### Implied event volatility

$$
\sigma_E=\sqrt{(\sigma_1^2-\sigma_2^2)\frac{T_1T_2}{T_2-T_1}},\quad E|R|=\sqrt{2/\pi}\,\sigma_E
$$

- $\sigma_1,\sigma_2$: front- and second-month ATM implied volatility
- $T_1,T_2$: times to expiry
- $E|R|$: expected absolute move on the event
- **Use:** Extracts the jump priced around earnings and compares it with the expected actual move.
- **Where:** p. 95, p. 96

### Leland adjusted volatility

$$
\hat\sigma=\sigma\sqrt{1\mp\frac{\lambda}{\sigma}\sqrt{\frac{8}{\pi\Delta t}}}
$$

- $\lambda$: proportional transaction cost
- $\Delta t$: time between rebalances
- $\mp$: minus for a long option, plus for a short
- **Use:** Estimates the edge lost to hedging costs before entering a trade.
- **Where:** p. 116

### Whalley-Wilmott hedging band

$$
\Delta=\frac{\partial V}{\partial S}\pm\left(\frac32\frac{e^{-r(T-t)}\lambda S\Gamma^2}{\gamma}\right)^{1/3}
$$

- $\lambda$: proportional cost
- $\gamma$: risk aversion
- $\Gamma$: portfolio gamma
- $S$: underlying price
- **Use:** Analytic no-trade band around the BSM delta.
- **Where:** p. 117

### Zakamouline hedging band

$$
\Delta=\frac{\partial V(\sigma_m)}{\partial S}\pm(H_1+H_0),\;H_0=\frac{\lambda}{\gamma S\sigma^2T},\;H_1=1.12\lambda^{0.31}T^{0.05}\left(\frac{e^{-rT}}{\sigma}\right)^{0.25}\left(\frac{|\Gamma|}{\gamma}\right)^{0.5},\;\sigma_m^2=\sigma^2(1-K),\;K=-4.76\frac{\lambda^{0.78}}{T^{0.02}}\left(\frac{e^{-rT}}{\sigma}\right)^{0.25}(\gamma S^2|\Gamma|)^{0.15}
$$

- $\lambda$: proportional cost
- $\gamma$: risk aversion
- $\sigma_m$: modified volatility used for the band center
- $T$: time to expiry
- **Use:** Near-optimal hedging bands; dominated the other methods in the cited simulations.
- **Where:** p. 120, p. 122

### Hedged P/L dispersion (Kamal-Derman)

$$
\sigma_{P/L}\approx\sqrt{\frac\pi4}\,Vega\frac{\sigma}{\sqrt N}
$$

- $Vega$: position vega
- $\sigma$: volatility
- $N$: number of rehedges
- **Use:** Estimates the noise in hedged option P/L as a function of hedging frequency.
- **Where:** p. 136

### Kelly fraction, binary and continuous

$$
f=\frac{pw-ql}{wl};\quad f\approx\frac{r}{\sigma^2};\quad GR=\left(f-\frac{f^2}{2}\right)\frac{r^2}{\sigma^2}
$$

- $p,q$: win and loss probabilities
- $w,l$: win and loss sizes
- $r,\sigma^2$: expected excess return and variance of the trade
- $f$: fraction of bankroll (in GR, the multiple of full Kelly)
- **Use:** Position sizing; growth rate at a given multiple of full Kelly.
- **Where:** p. 148, p. 151

### Probability of reaching B before A

$$
P(A,B)=\frac{1-A^{1-2/f}}{B^{1-2/f}-A^{1-2/f}}
$$

- $A,B$: lower and upper wealth multiples
- $f$: Kelly multiple
- **Use:** Drawdown risk under fractional Kelly. At full Kelly the chance of halving before doubling is one in three.
- **Where:** p. 152

### Bayesian win rate and Kelly shrinkage

$$
\langle p\rangle=\frac{w+1}{N+2},\quad f=\frac{2w-N}{N+2}
$$

- $w$: number of wins
- $N$: number of trials
- **Use:** Corrects the oversizing that comes from naive small-sample estimates of the win rate.
- **Where:** p. 157, p. 159

### Browne goal-seeking fraction

$$
f^*=\frac{1}{\sigma\sqrt T}\frac{Be^{-rT}}{W}n\left(N^{-1}\left(\frac{We^{rT}}{B}\right)\right)
$$

- $B$: wealth goal
- $W$: current wealth
- $T$: time remaining to the goal
- $n,N$: standard normal density and CDF
- $r$: interest rate
- $\sigma$: asset volatility
- **Use:** Maximizes the probability of reaching a target by a deadline. It is equivalent to delta-hedging a digital call.
- **Where:** p. 163, p. 164

### Optimal holding in an Ornstein-Uhlenbeck spread

$$
\text{holding}=-\frac{W\sigma}{2}
$$

- $W$: wealth at risk
- $\sigma$: current deviation from the mean in standard deviations
- **Use:** Log-optimal mean-reversion sizing; the position is largest at σ = sqrt(2).
- **Where:** p. 168, p. 169

### Cross-product ratio test of persistence

$$
CPR=\frac{GG\cdot BB}{GB\cdot BG},\quad z=\frac{\ln CPR}{\sqrt{1/GG+1/BB+1/GB+1/BG}}
$$

- $GG,BB,GB,BG$: counts of above-median (G) and below-median (B) outcomes in two consecutive periods
- **Use:** Tests whether relative performance persists from one period to the next.
- **Where:** p. 193, p. 194

### Model-free implied variance

$$
E[V_{0,T}]=\frac2Te^{rT}\left[\int_0^F\frac{P(T,X)}{X^2}dX+\int_F^\infty\frac{C(T,X)}{X^2}dX\right]
$$

- $F$: forward price
- $P,C$: OTM put and call prices
- $X$: strike
- $T$: time to expiry
- $r$: interest rate
- **Use:** The basis of VIX and variance-swap pricing.
- **Where:** p. 235

### Leveraged ETF value under GBM

$$
L=L_0\left(\frac{S}{S_0}\right)^\lambda\exp\left(-\tfrac12\lambda(\lambda-1)\sigma^2t\right)
$$

- $L,S$: leveraged ETF and reference prices
- $\lambda$: leverage ratio
- $\sigma$: realized volatility of the reference
- $t$: elapsed time
- **Use:** Quantifies volatility drag and gives the payoff of the long-ETF/short-reference spread.
- **Where:** p. 245, p. 246

## Strategies

### Short index strangle/straddle (variance premium) with a VIX filter

- **Edge:** Index implied volatility persistently exceeds realized volatility.
- **Signals:** Sell QQQ second-month strangles (10, 20 or 30 delta) or ATM straddles, delta hedged and rebalanced weekly. Level filter: sell only when VIX < 35. Trend filter: sell only when VIX is below its EWMA (decay 0.95).
- **Parameters:** Second expiration; weekly rebalance; strategy-based margin; $100,000 starting capital; January 2000 to April 2010.
- **Limitations:** Large drawdowns (about 20 to 34% unfiltered) make it a poor fit for leveraged firms and funds facing redemptions. The trend filter is much less robust and at real risk of curve fitting; most of its outperformance comes before 2004. Transaction costs are not stated. On Dow single stocks the premium is weak or absent.
- **Where:** p. 226, p. 227, p. 228, p. 229, p. 230, p. 231

### Long pre-earnings straddle

- **Edge:** Front-month implied volatility tends to rise in the weeks before earnings.
- **Signals:** Buy the front-month straddle about 10 trading days before the announcement and sell at the close the day before. Works best in the top quartile of analyst dispersion, (high − low estimate)/average.
- **Parameters:** $10,000 notional per trade; 73 large caps; Q1 2005 to Q3 2010; 2-cent stock spread assumed.
- **Limitations:** Win rate is only 43% with a highly skewed P/L. Costs are modelled at present-day levels. Vega plus gamma gains must outrun decay. Only liquid names are suitable.
- **Where:** p. 90, p. 91, p. 92, p. 93

### Short straddle over earnings

- **Edge:** Implied volatility collapses after the announcement, and the jump priced in is often larger than the move that follows.
- **Signals:** Sell the front-month straddle at the close the day before the announcement and buy it back at the close the day after. Favor high analyst dispersion; be wary of high-PE stocks. Compare the implied event move sqrt(2/π)σ_E with the expected actual move.
- **Parameters:** Same 73-stock sample and $10,000 sizing; one-day hold.
- **Limitations:** Negative skew (−2.1) and fat tails: win/loss size ratio is 0.69. Single extreme moves can dominate.
- **Where:** p. 93, p. 94, p. 95

### VIX mean-reversion Bollinger bands (illustrative)

- **Edge:** Large VIX moves tend to reverse.
- **Signals:** Sell when VIX is 2 standard deviations above its EWMA; buy when 2 below. Exit at the next day's close.
- **Parameters:** Bands at ±2 SD; one-day hold; VIX data from 1990.
- **Limitations:** Spot VIX cannot be traded. Illustrative only.
- **Where:** p. 90

### VIX futures basis convergence

- **Edge:** VIX futures drift toward cash VIX, so the basis predicts futures moves.
- **Signals:** Short the front future when it is above cash and expected daily convergence exceeds 0.1 VIX points; go long when it is below cash with the same threshold. Optionally hedge with S&P 500 futures in the same direction as the VIX futures position, using a regression hedge ratio.
- **Parameters:** 5-day hold; 0.1-point daily convergence threshold; sample 2006 to 2011.
- **Limitations:** Strong negative correlation with equities produces unhedged blowups. Hedging lowers profit per trade. Results come from a single study.
- **Where:** p. 237, p. 238, p. 239

### IVTS-weighted VXX/VXZ allocation (Donninger)

- **Edge:** The implied term-structure ratio predicts VIX futures moves, and the roll yield in contango hurts VXX.
- **Signals:** IVTS = VIX/VXV. Weights (VXX, VXZ): IVTS ≤ 0.91: −0.60, 0.40; 0.91 to 0.97: −0.32, 0.68; 0.97 to 1.05: −0.25, 0.75; > 1.05: −0.10, 0.90.
- **Parameters:** Daily rebalance at the close; full reinvestment; mid-August 2010 to mid-August 2012.
- **Limitations:** Two-year sample, costs not stated, and possible overfitting of the IVTS thresholds.
- **Where:** p. 240, p. 241

### VIX put calendar in contango

- **Edge:** Front-month puts gain more as futures roll down.
- **Signals:** Long the at-the-money VIX put in the nearest month, short the next month's put at that strike, both legs sized to the same dollar value.
- **Parameters:** Same strike; equal dollar weighting; tested 2009 to 2011.
- **Limitations:** In a VIX spike both legs expire worthless. Short sample.
- **Where:** p. 241

### Long leveraged ETF / short reference

- **Edge:** The position is exposed only to realized volatility, with a straddle-like payoff.
- **Signals:** Buy $1 of a λ-leveraged ETF and short λ dollars of the reference. It profits on large persistent moves.
- **Parameters:** For λ = 2, breakevens are S/S0 = e^{σ²t}(1 ± sqrt(1 − e^{−σ²t})).
- **Limitations:** Loses from volatility drag in choppy markets. Funding and transaction costs are ignored.
- **Where:** p. 246

### Short single-name implied volatility around a catalyst (AAPL life cycle)

- **Edge:** Implied volatility is well above the forecast both in absolute terms and relative to the index implied/realized spread, and there is a hyped catalyst.
- **Signals:** Short when implied minus the realized forecast is clearly wider than usual. Hedge within Zakamouline bands. Exit when the edge has been realized, the forecast changes, or expiry arrives; do not exit on loss alone.
- **Parameters:** Example: sold July options at about 41 implied against a 29 forecast; band of 800 to 1,000 shares; seven-day hold.
- **Limitations:** Path dependence: a held-to-expiry paper trade fell to a loss of $(7,795) after one jump before recovering.
- **Where:** p. 251, p. 253, p. 254, p. 256, p. 257, p. 258

### Mean-reversion scaling-in

- **Edge:** Ornstein-Uhlenbeck reversion makes the trade more attractive as the deviation grows.
- **Signals:** Hold −Wσ/2, adding up to σ = sqrt(2) standard deviations. If using a single entry, the optimal threshold is about 0.75σ; err toward entering less often.
- **Parameters:** Independent of reversion speed; use partial Kelly through the choice of W.
- **Limitations:** Too aggressive with fat-tailed innovations. A structural shift in the mean (for example, the InterOil case) can ruin the trade. Frictions apply.
- **Where:** p. 168, p. 170, p. 171, p. 172, p. 173, p. 174

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 25 percent | possible error in a 30-day close-to-close volatility estimate (95% confidence) | Theoretical, normal returns | argument | p. 37 |
| 0.021186 | standard deviation of sample volatility at N=100 with true volatility 0.3 | Table 2.2, theoretical | argument | p. 37 |
| 0.55 | Parkinson variance / true variance at sample size 5 | Garman-Klass 1980 simulation | backtest | p. 39 |
| 14 times | Yang-Zhang efficiency relative to close-to-close | Some simulations | backtest | p. 41 |
| 85 percent | share of total volatility occurring intraday | Most U.S. stocks; about 90% for indices and 60 to 70% for ADRs | live | p. 50 |
| 21.3 | excess kurtosis of daily log returns | S&P 500, 1950 to 2011 | live | p. 58 |
| 0.96 | annualized volatility of VIX from daily returns (0.84 weekly, 0.59 monthly) | VIX 1990 to 2011; variance ratio evidence of mean reversion | live | p. 57 |
| 21.6 percent | median 30-day volatility below the 200-day MA (12.1% above) | S&P 500, 1990 to 2011 | live | p. 63 |
| 27.75% | average implied/realized spread when VIX < 20 | S&P 500, January 1990 to May 2012 | live | p. 80 |
| -11.52% | average implied/realized spread when VIX > 50 | S&P 500, January 1990 to May 2012, 56 days | live | p. 80 |
| 3.09 | average VIX minus 30-day realized volatility | S&P 500 proxy for the variance premium | live | p. 81 |
| 62.2 percent | winning trades of the VIX Bollinger band reversal rule | VIX since January 1990; untradable spot index | backtest | p. 90 |
| forty-three percent | share of profitable pre-earnings long straddles (win/loss size 1.70) | 73 large caps, 2005 to 2010 | backtest | p. 91 |
| sixty-four percent | share of profitable short straddles over earnings (win/loss size 0.69) | 73 large caps, 2005 to 2010 | backtest | p. 93 |
| 6.53 percent | return from buying straddles in unemployment-report weeks | Carr Futures study, January 1994 to December 1996 | backtest | p. 95 |
| 65 to 80 percent | variance of implied volatility surface changes explained by parallel shifts | Alexander PCA | live | p. 84 |
| $7,952 | average profit when hedging five times daily vs $9,791 weekly (expected $10,000) | Monte Carlo, short 1,000 vega, 40 vs 50 volatility, $0.1 spread | backtest | p. 109 |
| 15.9 percent | implied volatility needed to break even selling a fair-10% option with 1% spread and daily rehedge | Leland adjustment illustration | argument | p. 116 |
| 2,615.2 | standard deviation of hedged P/L with daily hedging (5,714.6 weekly) | Simulation, $1,000 vega one-year calls, 30 vol | backtest | p. 134 |
| 0.667 | probability of doubling before halving at full Kelly (0.941 at 0.4 Kelly) | Table 8.1, theoretical | argument | p. 152 |
| 10,286 years | time for Kelly to beat all-stock by 10% with 95% probability | Browne illustration: 15% return, 30% vol, 7% cash | argument | p. 156 |
| 0.75 | optimal single entry threshold in standard deviations for mean reversion | Toy model and VIX simulation | argument | p. 173 |
| 1.32 | Sharpe ratio of short 10-delta QQQ strangle (largest drawdown 20.6 percent) | QQQ, January 2000 to April 2010 | backtest | p. 227 |
| 1.68 | Sharpe ratio of short 20-delta strangle with VIX trend filter (drawdown 10.3 percent) | QQQ, 2000 to 2010 | backtest | p. 230 |
| 0.69 | Sharpe ratio of short 30-delta risk reversal | QQQ, second expiration | backtest | p. 232 |
| 1.12 | Sharpe ratio of short 30-delta strangles on JNJ (AA -0.22) | Dow constituents, 2002 to 2010 | backtest | p. 231 |
| $656 | mean P/L of unhedged short VIX futures basis trades (53 winners / 29 losers) | Simon and Campasano, 2006 to 2011 | backtest | p. 238 |
| 2.62 | Sharpe ratio of IVTS VXX/VXZ strategy (99 percent annualized return, 12 percent max drawdown) | Mid-August 2010 to mid-August 2012 | backtest | p. 241 |
| 15.2 percent | annualized return of VIX put calendar (Sharpe 1.2, drawdown 18 percent) | 2009 to end 2011 | backtest | p. 241 |
| 3.26 percent | average VIX variance premium | Barnea and Hogan, October 2006 to November 2010 | live | p. 241 |
| 0.9 | average fall in implied volatility points when approaching a 52-week high | Driessen, Lin, Van Hemert 2011 | live | p. 220 |
| 23.9 percent | return on haircut for the AAPL short-volatility trade ($18,390 in seven days) | June 25 to July 3, 2007 | live | p. 256 |
| 0.04 | critical (Kelly) leverage for FXI in October-November 2008 | 146% realized vol; double-leveraged FXP fell 49.2% while FXI rose 9.0% | argument | p. 244, p. 246 |

## Limitations

- Most strategy backtests (QQQ strangles, IVTS, VIX calendar) do not state transaction costs, and some cover short samples (about 2 to 3 years). (p. 226, p. 241)
- The VIX trend filter is fragile and at risk of curve fitting; its outperformance comes mainly before 2004. (p. 230)
- The earnings straddle tests use present-day spreads rather than historical ones, so they overstate what was achievable at the time. (p. 91)
- GARCH parameters are unstable when re-estimated, fitting needs at least about 1,000 data points, and the model cannot produce humped term structures. (p. 71, p. 73, p. 74)
- Range-based estimators are biased low under discrete trading and opening jumps. Several printed estimator formulas (Rogers-Satchell, Yang-Zhang, Garman-Klass close term) contain apparent typos. (p. 39, p. 40, p. 41)
- Hedged P/L depends on the path even when the volatility forecast is correct. Dynamic hedging cannot protect against jumps, so static option hedges are needed. (p. 130, p. 136, p. 157)
- Kelly sizing assumes a known edge. Small samples always oversize, the long run can take centuries, and the optimal mean-reversion rule is too aggressive under fat tails. (p. 156, p. 159, p. 170)
- Corrado-Su can produce negative prices and is valid only for mild skew and kurtosis. (p. 104, p. 105)
- The Bakshi-Madan model predicts a larger premium at high VIX, the opposite of what the data show. (p. 80)
- The Sharpe ratio carries large sampling error (simulated standard deviation 1.61 over 100 days) and is vulnerable to peso problems in short-option strategies. (p. 185)

## Quotes

> "never estimate the magnitude of risks from within the same model that you priced them with." (p. 30)

> "It seems that the variance premium is largely an index effect." (p. 230)

> "We should never get stopped out of a trade just because we have lost money." (p. 258)

## Glossary

- **Vega**: Change in option value per one-point change in implied volatility.
- **Gamma**: Rate of change of delta with respect to the underlying price.
- **Variance premium**: The excess of implied variance over subsequent realized variance.
- **Volatility cone**: The range of historical realized volatility plotted by horizon.
- **Efficiency (estimator)**: Ratio of close-to-close estimator variance to the variance of an alternative estimator.
- **IVTS**: VIX divided by VXV (3-month implied volatility). Values above 1 indicate backwardation.
- **VXX / VXZ**: iPath ETNs tracking short-term (rolling 30-day) and mid-term (4th to 7th month) VIX futures.
- **Haircut**: Margin posted at the clearing firm; a financing requirement, not a measure of risk.
- **Sticky strike**: Smile rule in which each strike's implied volatility stays fixed as spot moves.
- **Dispersion trade**: Short index volatility against long component volatility; in effect a short position in correlation.
- **Volatility drag**: Loss of compound return caused by variance, scaled by λ(λ−1)/2 for leveraged ETFs.
- **Calmar ratio**: Excess return divided by maximum drawdown.
- **K ratio**: Slope of cumulative log returns divided by the standard error of that slope.
- **Proebsting's paradox**: Kelly sizing that adds to bets as odds improve can lead to ruin unless existing positions are marked to market.
