---
id: book-151-trading-strategies-kakushadze-serur-2018
title: "151 Trading Strategies"
authors: "Zura Kakushadze, Juan Andrés Serur"
year: "2018"
topics: ["systematic-trading", "options", "statistical-arbitrage", "momentum", "mean-reversion", "futures", "volatility", "portfolio-construction"]
source: {"pdf": "151-trading-strategies-kakushadze-serur-2018.pdf", "sha256": "1bc54915eb2778b1b6a8eacfa0b07fb8c568f2cd5caa3ded45fa28f47c83c73e", "pages": 361}
distilled: {"date": "2026-12-03", "input_sha256": "509301d17dccc8c8e8bd90b27c5077039e319e5a34c713a767c4a6d9c2f46e0c", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 11, "cost_usd": 3.3227, "input_tokens": 465546, "output_tokens": 101421, "seconds": 638.04}
alerts: ["number '36 months' (factor regression window) does not appear in the input", "number 'Δ = 2%' (stop-loss threshold relative to the previous day's price) does not appear in the input", "number 'T_1 = 3, T_2 = 10, T_3 = 21' (moving-average lengths (days)) does not appear in the input", "number 'N_* = 100' (number of constituent straddles in the subset dispersion trade) does not appear in the input"]
---

# 151 Trading Strategies

Zura Kakushadze, Juan Andrés Serur, 2018

## TL;DR

- The book is a descriptive catalog of more than 150 strategies across options, stocks, ETFs, fixed income, indexes, volatility, FX, commodities, futures, structured assets, convertibles, tax arbitrage, real estate, distressed assets, crypto, global macro and infrastructure. By design it contains no backtests or empirical results, so every rule has to be validated independently. (p. 1, p. 17)
- Most cross-sectional equity and futures strategies follow one template: rank on a signal (12-1 momentum, SUE, B/P, low volatility, residual momentum, skewness, roll yield), go long the top decile and short the bottom, keep the book dollar-neutral, and weight uniformly or by 1/sigma or 1/sigma^2. (p. 41, p. 42, p. 43, p. 44, p. 46, p. 90, p. 92)
- Mean reversion is built by demeaning returns within clusters such as industries. This is equivalent to taking residuals from a regression on binary loadings, which makes the book cluster-neutral and dollar-neutral automatically. The generalization is weighted regression, and with zero specific risk it coincides with mean-variance optimization under a dollar-neutrality constraint. (p. 48, p. 49, p. 50, p. 58)
- Faint, short-lived alphas only become tradable after trading costs when many of them are combined. The Kakushadze-Yu procedure does this: normalize alpha returns, demean them serially and cross-sectionally, regress expected returns on the result, and weight alphas by residual/sigma. (p. 17, p. 60, p. 61)
- Markets are man-made and strategies can die suddenly. The book's example is the NYSE move to electronic trading from late 2006, which ended many stat-arb strategies almost overnight. Delay-1 and fully out-of-sample construction of the universe and risk model are essential, and delay-0 tests are borderline in-sample. (p. 17, p. 129)
- Several futures and volatility rules come with explicit parameters: VIX futures basis (daily roll D thresholds of ±0.10 to enter and ±0.05 to exit), trend following with w ∝ sign(R)/sigma, contrarian weekly weights w = -γ(R_i - R_m), and volatility targeting w = sigma*/sigma. (p. 82, p. 96, p. 97, p. 81, p. 112)

## Key concepts

### Trading strategy (definition)

- **Definition:** A set of instructions for reaching given asset holdings, possibly zero, by predefined times t_1, t_2, ...
- **Intuition:** Under this definition hedges and stat-arb books count as strategies, not only 'buy low, sell high' trades.
- **When to use:** When framing any systematic rule, including hedges that are not profitable on their own.
- **Where:** p. 16

### Skip period in momentum

- **Definition:** The most recent month (S=1) is left out of the 12-month formation window (T=12).
- **Intuition:** Returns over one month tend to mean-revert, possibly for liquidity or microstructure reasons, which would contaminate a momentum signal.
- **When to use:** Price, residual and sector momentum ranking.
- **Where:** p. 41, p. 46

### Cluster-neutral mean reversion via regression

- **Definition:** Residuals from regressing returns on binary cluster loadings with no intercept are the cluster-demeaned returns. Positions D_i = -γ·residual are neutral within each cluster and dollar-neutral overall.
- **Intuition:** Related stocks are correlated, so the ones that deviate from their group are expected to snap back.
- **When to use:** Stat-arb across industries or sectors, or with general factor loadings (weighted regression with z_i = 1/sigma_i^2).
- **Where:** p. 48, p. 49, p. 50

### Dollar-neutral mean-variance optimization

- **Definition:** Minimize (λ/2)w'Cw - E'w subject to Σw_i=0 using a Lagrange multiplier. The solution is the closed form w = (1/λ)[C^{-1}E - C^{-1}1 (1'C^{-1}E)/(1'C^{-1}1)].
- **Intuition:** Gives built-in risk control: weights are suppressed roughly in proportion to volatility, and with a factor model the book becomes approximately factor-neutral.
- **When to use:** Turning any expected-return vector into holdings. Use a model (positive-definite) covariance, because the sample covariance is unstable unless T>>N.
- **Where:** p. 56, p. 57, p. 58

### Alpha combination (mega-alpha)

- **Definition:** Combining very many weak alphas through normalized, demeaned return regressions to get weights w_i = η·ε_i/σ_i with Σ|w_i|=1.
- **Intuition:** Individual alphas are too faint to survive costs, but combining them diversifies noise and lowers turnover.
- **When to use:** When data mining produces large libraries of alphas.
- **Where:** p. 60, p. 61

### Delay-d out-of-sample backtesting

- **Definition:** Positions at time t may use only data at least d trading days old. Universe selection and the risk model must be recomputed using only past data.
- **Intuition:** Delay-0 shows raw signal strength but cannot be traded exactly. Delay-1 is a realistic test.
- **When to use:** Every backtest. Never use the same day's close to trade that day's open.
- **Where:** p. 129

### Volatility risk premium

- **Definition:** Implied volatility exceeds subsequently realized volatility most of the time, so selling volatility (for example S&P 500 straddles) tends to earn a premium.
- **Intuition:** Investors pay for insurance against crashes.
- **When to use:** When VIX at the start of the month exceeds realized volatility. Expect losses in volatility spikes.
- **Where:** p. 84

### Roll yield / term structure

- **Definition:** In backwardation, long futures earn positive roll yield; in contango, shorts do. The ratio φ = P_1/P_2 identifies which state applies.
- **Intuition:** A futures price converges toward spot as delivery approaches.
- **When to use:** Commodity carry, VIX futures basis and VXX/VXZ carry trades.
- **Where:** p. 90, p. 82, p. 83

### Forward premium puzzle (Fama puzzle)

- **Definition:** Uncovered interest rate parity predicts that high-rate currencies depreciate, but on average they tend to appreciate somewhat.
- **Intuition:** Lending in high-rate currencies and borrowing in low-rate ones earns carry that is not fully offset by currency moves.
- **When to use:** FX carry: high-minus-low on the forward discount, and dollar carry.
- **Where:** p. 87, p. 88

### Distress risk puzzle

- **Definition:** Firms with low bankruptcy risk tend to earn more than distressed firms, the opposite of a distress risk premium.
- **Intuition:** The healthy-minus-distressed factor has time-varying beta that turns negative after downturns, so it crashes when markets rebound.
- **When to use:** Long the safest decile and short the riskiest by bankruptcy probability, combined with volatility targeting.
- **Where:** p. 111, p. 112

### Barbell vs bullet convexity

- **Definition:** At equal duration, a barbell has higher convexity than a bullet: C - C* = w̃1w̃2(T2-T1)^2/(w̃1+w̃2)^2 > 0.
- **Intuition:** Duration is roughly linear in maturity while convexity is roughly quadratic.
- **When to use:** Protecting against parallel shifts, at the cost of lower yield.
- **Where:** p. 70, p. 71

## Formulas

### Momentum measures

$$
R_i^{cum}=\frac{P_i(S)}{P_i(S+T)}-1,\quad R_i^{risk.adj}=\frac{R_i^{mean}}{\sigma_i}
$$

- $P_i(t)$: adjusted price of stock i, t months ago
- $S$: skip period (usually 1 month)
- $T$: formation period (usually 12 months)
- $R_i^{mean}$: mean monthly return over the formation window
- $\sigma_i$: standard deviation of monthly returns over the window
- **Use:** Rank stocks for winners-minus-losers momentum.
- **Where:** p. 41

### Standardized unexpected earnings

$$
SUE_i=\frac{E_i-E'_i}{\sigma_i}
$$

- $E_i$: latest quarterly EPS
- $E'_i$: EPS four quarters earlier
- $\sigma_i$: standard deviation of E_i-E'_i over the last 8 quarters
- **Use:** Earnings momentum ranking.
- **Where:** p. 43

### Mean-reversion weights (single cluster)

$$
D_i=-\gamma\left(R_i-\frac1N\sum_j R_j\right),\quad \gamma=\frac{I}{\sum_i|\tilde R_i|}
$$

- $D_i$: dollar holding in stock i
- $R_i$: log return of stock i over the lookback
- $\tilde R_i$: demeaned return
- $I$: total gross investment
- **Use:** Dollar-neutral contrarian book within a cluster. The same form with weekly returns gives the futures contrarian strategy.
- **Where:** p. 48, p. 96

### Dollar-neutral mean-variance weights

$$
w_i=\frac1\lambda\left[\sum_j C^{-1}_{ij}E_j-\sum_j C^{-1}_{ij}\frac{\sum_{k,l}C^{-1}_{kl}E_l}{\sum_{k,l}C^{-1}_{kl}}\right]
$$

- $C$: model covariance matrix
- $E$: expected returns
- $\lambda$: risk-aversion parameter, fixed by the normalization Σ|w_i|=1
- **Use:** Stat-arb portfolio from any alpha.
- **Where:** p. 58

### Futures trend-following weights

$$
w_i=\gamma\frac{\eta_i}{\sigma_i},\quad \eta_i=\mathrm{sign}(R_i)\ \text{or}\ \tanh(R_i/\kappa),\quad \sum_i|w_i|=1
$$

- $R_i$: return over the past period T
- $\sigma_i$: historical volatility
- $\kappa$: scale, e.g. the cross-sectional standard deviation of R_i
- $\gamma$: normalization constant
- **Use:** Volatility-scaled time-series momentum across futures.
- **Where:** p. 97

### Volatility targeting

$$
w=\min\left(\frac{\sigma_*}{\hat\sigma},L\right)
$$

- $\sigma_*$: target volatility
- $\hat\sigma$: implied or forecast volatility (realized over the prior year for HMD)
- $L$: leverage cap (1 if no leverage)
- **Use:** Split between the risky asset and T-bills. Rebalance only if |Δw|/w exceeds κ.
- **Where:** p. 81, p. 112

### Cost-shrunk expected return

$$
E_i^{eff}=\mathrm{sign}(E_i)\max(|E_i|-\tau_i,0),\quad \tau_i=\zeta\frac{\sigma_i}{A_i}
$$

- $\tau_i$: linear cost per dollar traded
- $\sigma_i$: historical volatility
- $A_i$: average daily dollar volume
- $\zeta$: normalization chosen so that mean(τ)=10^{-3}
- **Use:** Approximate handling of trading costs inside the optimizer.
- **Where:** p. 127

### Fair index futures price and basis

$$
F^*(t,T)=[S(t)-D(t,T)]e^{r(T-t)},\quad B=\frac{F(t,T)-F^*(t,T)}{S(t)}
$$

- $S(t)$: index spot level
- $D(t,T)$: discounted dividends paid before delivery
- $r$: risk-free rate
- $F$: market futures price
- **Use:** Cash-and-carry arbitrage when |B| exceeds costs.
- **Where:** p. 78

### Minimum-variance two-strategy combination

$$
w_1=\frac{\sigma_2^2-\sigma_1\sigma_2\rho}{\sigma_1^2+\sigma_2^2-2\sigma_1\sigma_2\rho},\quad w_2=1-w_1
$$

- $\sigma_1,\sigma_2$: volatilities of the strategy returns
- $\rho$: correlation between the strategy returns
- **Use:** Combining FX momentum and carry.
- **Where:** p. 89

### Commodity skewness

$$
S_i=\frac{1}{\sigma_i^3T}\sum_{s=1}^T(R_{is}-\bar R_i)^3
$$

- $R_{is}$: return of commodity i at observation s
- $\bar R_i$: mean return
- $\sigma_i$: sample standard deviation
- $T$: number of observations
- **Use:** Long the bottom quintile and short the top quintile by skewness.
- **Where:** p. 92

### Covered call payoff

$$
f_T=S_T-S_0-(S_T-K)^++C,\quad P_{max}=K-S_0+C,\quad S_*=S_0-C
$$

- $S_T,S_0$: stock price at expiry and at entry
- $K$: strike
- $C$: premium received
- $(x)^+$: max(x,0)
- **Use:** Template payoff algebra used for all 50+ option structures.
- **Where:** p. 19

### Commodity allocation from inflation spread

$$
CA=\max\left(0,\min\left(\frac{HI_{YoY}-CI_{YoY}}{HI_{YoY}},1\right)\right)
$$

- $HI_{YoY}$: year-on-year headline inflation
- $CI_{YoY}$: year-on-year core inflation
- **Use:** Sets the portfolio's commodity weight as an inflation hedge.
- **Where:** p. 124

## Strategies

### Cross-sectional price momentum

- **Edge:** Inertia: past winners keep outperforming past losers.
- **Signals:** Rank stocks on 12-month cumulative, mean or risk-adjusted return, skipping the last month. Long the top decile, short the bottom decile.
- **Parameters:** T=12, S=1. Hold 1 month or longer, using overlapping portfolios for multi-month holds. Weights 1/N, 1/σ or 1/σ^2, dollar-neutral.
- **Limitations:** Pre-cost returns decline with longer holds. A long-only version may need early liquidation in crashes. Decile cut-offs are arbitrary.
- **Where:** p. 41, p. 42

### Residual momentum

- **Edge:** Momentum in residuals from a Fama-French 3-factor regression.
- **Signals:** Rank on ε_mean/σ̃ of the residuals over the formation window. Long the top decile, short the bottom.
- **Parameters:** Betas estimated over 36 months with a 1-month skip. Formation 12 months, skip 1. Hold about 1 month.
- **Limitations:** Depends on factor data. The regression intercept is deliberately excluded.
- **Where:** p. 45, p. 46

### Low-volatility anomaly

- **Edge:** Low-volatility stocks outperform high-volatility stocks going forward.
- **Signals:** Long the bottom decile by historical volatility, short the top decile, dollar-neutral.
- **Parameters:** Lookback 126 to 252 trading days, with a similar holding period. No skip period.
- **Limitations:** No empirical validation in the book.
- **Where:** p. 43, p. 44

### Cluster mean reversion / weighted regression stat-arb

- **Edge:** Correlated stocks revert toward their industry mean.
- **Signals:** Residuals of returns regressed on industry dummies or factor loadings. Positions are -γ × residual, with weights z_i = 1/σ_i^2.
- **Parameters:** Returns over a short lookback (t1,t2). Gross investment I.
- **Limitations:** Industry classification must be out-of-sample. Strategies can die with changes in market structure, as with the 2006 NYSE shift and HFT.
- **Where:** p. 47, p. 48, p. 49, p. 50, p. 17

### Moving-average crossover systems

- **Edge:** Disguised momentum or trend following.
- **Signals:** Single MA: price above or below MA(T). Two MAs: MA(10) against MA(30). Three MAs (3,10,21): long if the MAs are stacked in ascending order, close when MA(3) ≤ MA(10).
- **Parameters:** Optional 2% stop-loss relative to the previous day's price.
- **Limitations:** Deemed unscientific by many. No fundamental reason to expect forecasting power.
- **Where:** p. 51, p. 52, p. 61

### Sector momentum rotation with dual momentum

- **Edge:** Momentum at the industry level, plus a market regime filter.
- **Signals:** Rank sector ETFs on 6 to 12-month return and buy the top decile. If the broad index ETF is at or below its MA(T'), move to gold or Treasuries.
- **Parameters:** T = 6–12 months. Hold 1–3 months. T' = 100–200 days.
- **Limitations:** Few ETFs, so deciles are coarse.
- **Where:** p. 62, p. 63, p. 64

### Multi-asset ETF trend following

- **Edge:** Time-series momentum across asset classes.
- **Signals:** Hold every ETF with positive 6 to 12-month return, optionally requiring price above MA(100–200). Weights ∝ R/σ^2.
- **Parameters:** Weights sum to 1. Optional caps w_i ≤ w_max.
- **Limitations:** The 1/σ^2 weighting ignores correlations.
- **Where:** p. 66

### Short leveraged/inverse ETF pair

- **Edge:** Negative drift from daily rebalancing in LETFs.
- **Signals:** Short both the 2x/3x LETF and the inverse LETF on the same index, and invest the proceeds in Treasuries.
- **Parameters:** Same leverage and same index for both legs.
- **Limitations:** Large short-term losses if one leg rallies sharply.
- **Where:** p. 65, p. 66

### VIX futures basis trade

- **Edge:** The basis predicts changes in the VIX futures price, not changes in VIX.
- **Signals:** D = (UX1 - VIX)/T. Long UX1 if D < -0.10, exit if D > -0.05. Short if D > 0.10, exit if D < 0.05.
- **Parameters:** T is business days to settlement, at least 10. Hedge with mini-S&P futures using a regression ratio.
- **Limitations:** Sudden volatility spikes (for shorts) or collapses (for longs).
- **Where:** p. 82, p. 83

### Volatility carry (short VXX / long VXZ)

- **Edge:** Roll loss on the front of a VIX curve in contango.
- **Signals:** Short VXX and buy h = ρσ_X/σ_Z units of VXZ, or hedge with VIX futures months 4–7.
- **Parameters:** Hedge ratio from serial regression. Rebalance monthly or more often.
- **Limitations:** VXX spikes cause large drawdowns.
- **Where:** p. 83, p. 84

### Index cash-and-carry / ETF intraday arbitrage

- **Edge:** Mispricing between futures or ETF and the underlying basket.
- **Signals:** Trade when |B| exceeds costs and close at zero basis. For ETF pairs (e.g. SPY/IVV), act when the bid of one ETF is at least κ times the ask of the other.
- **Parameters:** κ = 1.002. Fill-or-kill marketable limit orders.
- **Limitations:** Opportunities are short-lived and need HFT-grade speed. Slippage and hard-to-borrow constraints.
- **Where:** p. 78, p. 80, p. 81

### Dispersion trading

- **Edge:** Index implied volatility usually exceeds the level implied by constituent volatilities and correlations.
- **Signals:** Short a near-ATM index straddle and buy constituent straddles in proportion n_i. Subset version: keep the N* = 100 names with the lowest specific variance.
- **Parameters:** About 1 month to expiry, held to expiry.
- **Limitations:** Correlations are unstable. Sometimes index implied volatility is below theoretical and the trade loses.
- **Where:** p. 78, p. 79, p. 80

### FX carry (high-minus-low) and dollar carry

- **Edge:** Forward premium puzzle.
- **Signals:** Buy forwards in the top quantile of forward discount D ≈ r_f - r_d and sell the bottom. Dollar carry: long all foreign forwards if the average discount is positive, short them if negative.
- **Parameters:** 1-month forwards, or 1–12 months for dollar carry.
- **Limitations:** Sudden appreciation of the funding currency.
- **Where:** p. 87, p. 88, p. 89

### Futures contrarian with activity filter

- **Edge:** Overreaction combined with a jump in volume.
- **Signals:** Take the top half by weekly change in log volume, then the bottom half by change in open interest within that group. Weights -γ(R_i - R_m).
- **Parameters:** Weekly returns, weekly rebalancing. Optional 1/σ scaling.
- **Limitations:** Overinvests in volatile futures unless scaled.
- **Where:** p. 96, p. 97

### Commodity roll-yield, hedging pressure, value and skewness

- **Edge:** Risk premia in commodity futures.
- **Signals:** Roll: long high φ = P1/P2, short low φ. Value: P_5yr/P_now, long top tercile, short bottom, rebalanced monthly. Skewness: long low-skew quintile, short high-skew quintile. Hedging pressure: speculator HP halves crossed with hedger HP quintiles.
- **Parameters:** Hedging pressure formation and holding about 6 months.
- **Limitations:** No empirical results in the book.
- **Where:** p. 90, p. 91, p. 92

### Healthy-minus-distressed with volatility targeting

- **Edge:** Distress risk puzzle.
- **Signals:** Long the bottom decile by bankruptcy probability (e.g. from a logit model), short the top decile.
- **Parameters:** Monthly rebalancing. Scale by σ_target/σ̂ with a target of 10–15%, σ̂ from the prior year's daily returns.
- **Limitations:** Crashes on rebounds after downturns because of negative beta.
- **Where:** p. 111, p. 112

### Trading on economic announcements

- **Edge:** Equity returns are higher on major announcement days such as FOMC.
- **Signals:** 100% equities via ETF or futures on announcement days, Treasuries on other days.
- **Parameters:** Optional technical filters.
- **Limitations:** High turnover. No figures given.
- **Where:** p. 124

### Single-stock KNN

- **Edge:** Nonparametric forecast from the stock's own price and volume features.
- **Signals:** Predict the T-day return from k nearest neighbors. Long if Y > z1, close long if Y ≤ z2; mirrored rules for shorts.
- **Parameters:** k ≈ sqrt(T*). Features normalized to [0,1]. 60/40 train/cross-validation split.
- **Limitations:** Fitted weights are often unstable out-of-sample. Over-fitting risk.
- **Where:** p. 54, p. 55, p. 56

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| over 150 | number of trading strategies described | Book scope | argument | p. 1 |
| over 550 | number of mathematical formulas | Book scope | argument | p. 1 |
| T = 12 | momentum formation period (months) | Stock price momentum, usual choice | argument | p. 41 |
| S = 1 | momentum skip period (months) | Stock price momentum | argument | p. 41 |
| 36 months | factor regression window | Residual momentum (Blitz, Huij, Martens) | argument | p. 46 |
| Δ = 2% | stop-loss threshold relative to the previous day's price | Two-MA strategy example | argument | p. 52 |
| T_1 = 3, T_2 = 10, T_3 = 21 | moving-average lengths (days) | Three-MA strategy example | argument | p. 52 |
| κ = 1.002 | entry threshold on the price ratio | Intraday SPY/IVV ETF arbitrage | argument | p. 81 |
| 0.10 | daily roll threshold for entering VIX futures trades | VIX futures basis trade; exit at 0.05 | argument | p. 82 |
| between 10% and 15% | target volatility | HMD distress strategy volatility targeting | argument | p. 112 |
| 10 bps | assumed average cost per dollar traded | Appendix A R backtest cost calibration, U.S. equities | argument | p. 127 |
| n.addv = 2000 | universe size (top tickers by ADDV) | Appendix A backtest defaults | argument | p. 130 |
| $3 = 2 × $35 - $67 | initial net credit per target share | Stock-merger arbitrage illustration | argument | p. 53 |
| N_* = 100 | number of constituent straddles in the subset dispersion trade | S&P 500 dispersion | argument | p. 80 |
| 1,000 basis points | spread over Treasuries used to define distressed debt | Distressed asset definition | argument | p. 110 |

## Limitations

- The book contains no backtests, simulations or empirical studies. Profitability is never claimed, and evidence is deferred to the cited references. (p. 17)
- Strategies can stop working abruptly when market structure changes, as stat-arb did after the NYSE electronic transition from late 2006 and then under HFT competition. (p. 17)
- Individual data-mined alphas are too weak to survive costs on their own and must be combined in large numbers. (p. 17, p. 60)
- The sample covariance is singular or unstable unless T>>N, so a model covariance is needed. (p. 56)
- Model or ML fits (commodity OU term-structure model, KNN weights, ANN hyperparameters) may have no out-of-sample power and carry a constant risk of over-fitting. (p. 93, p. 55, p. 119)
- The appendix code ignores survivorship bias, which the authors say matters for longer-horizon strategies. Delay-0 results are borderline in-sample. (p. 126, p. 129)
- Arbitrage strategies (index cash-and-carry, ETF pairs, FX triangular) are short-lived and need very fast execution, or slippage erases the profit. (p. 78, p. 81, p. 90)
- Short-volatility strategies (VRP, VXX carry, short straddles with gamma hedging) suffer large losses in volatility spikes, and hedging costs can exceed the premium collected. (p. 83, p. 84, p. 85)
- Several printed formulas appear to contain typos: the sign in the convexity definition, the R-squared sum index, the dividend credit factor, and a softmax written without exponentials. (p. 69, p. 64, p. 104, p. 120)

## Quotes

> "do not contain any numeric simulations, backtests, empirical studies, etc." (p. 17)

> "there is no magic bullet here and "fancy" does not equal "better"" (p. 93)

## Glossary

- **Dollar-neutral (zero-cost)**: A portfolio whose signed dollar holdings sum to zero.
- **SUE**: Standardized unexpected earnings: the year-over-year change in quarterly EPS divided by its standard deviation over 8 quarters.
- **IBS**: Internal bar strength: (close - low)/(high - low). Values near 1 mean rich, near 0 mean cheap.
- **Delay-d backtest**: Positions at time t use only data at least d trading days old.
- **Hedging pressure**: Long contracts divided by total (long plus short) contracts, from CFTC Commitments of Traders data, computed for hedgers and speculators.
- **Daily roll value**: VIX futures basis divided by business days to settlement.
- **CDS basis**: CDS spread minus the bond's yield spread over the risk-free rate.
- **Cents-per-share**: Realized P&L in cents divided by total shares traded.
- **eRank**: Effective rank of a matrix, used to choose the number of principal components in a statistical risk model.
- **HMD**: Healthy-minus-distressed: long the safest stocks, short the riskiest, ranked by bankruptcy probability.
- **Roll yield**: Return from rolling futures: positive for longs in backwardation and for shorts in contango.
- **Spark spread**: Electricity price minus heat rate times gas price.
