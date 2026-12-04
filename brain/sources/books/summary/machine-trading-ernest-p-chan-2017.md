---
id: book-machine-trading-ernest-p-chan-2017
title: "Machine Trading: Deploying Computer Algorithms to Conquer the Markets"
authors: "Ernest P. Chan"
year: "2017"
topics: ["factor-investing", "machine-learning", "time-series", "options", "market-microstructure", "kelly-criterion", "volatility", "backtesting"]
source: {"pdf": "machine-trading-ernest-p-chan-2017.pdf", "sha256": "012e1fe8e728704c299b8bfdc7127c484faed9ca4d28f8efec1e1b2c53a862d1", "pages": 267}
distilled: {"date": "2026-12-04", "input_sha256": "1ef15a6e9c35a4046c7fdf58c5e9e4ddb105864435ac4681590f610442c076cc", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 8, "cost_usd": 2.2521, "input_tokens": 262922, "output_tokens": 81469, "seconds": 538.038}
---

# Machine Trading: Deploying Computer Algorithms to Conquer the Markets

Ernest P. Chan, 2017

## TL;DR

- Kelly allocation F* = C^{-1}M maximizes long-run compound growth and is proportional to the tangency (max-Sharpe) portfolio. The maximum growth rate is S*^2/2. Because returns have fat tails, real leverage should sit below Kelly: cut it until the backtest drawdown across several crises is tolerable. (p. 29, p. 35, p. 36)
- Most published factors weaken or vanish on S&P 500 large caps in 2007-2013: Fama-French next-day prediction, ROE/BM in market-neutral form, and implied moments. Two still worked in the author's large-cap backtests: PCA statistical factors refit on a rolling 252-day window (CAGR 15.6%) and a liquidity factor with the opposite sign to the literature (8.4%). (p. 48, p. 55, p. 61, p. 64, p. 66, p. 71)
- Overfitting is the central danger. Simple, linear and heavily constrained models generalize best: stepwise regression and linear SVM beat deep or many-neuron networks out of sample. Bagging or random forests help, while boosting did not. Pooling many stocks into one model, after volatility normalization, adds training data. (p. 104, p. 112, p. 113, p. 116, p. 124, p. 127, p. 131)
- Profitable option strategies mostly amount to shorting volatility. GARCH forecasts the direction of next-day realized volatility about 66-69% of the time out of sample, and realized volatility tends to move opposite to VXX day to day. A one-day VXX trade on that signal backtested at CAGR 81%, Calmar 1.9. (p. 143, p. 145, p. 146, p. 171)
- Execution and data quality decide whether intraday results are real. Consolidated open/close prints differ from primary-exchange auction prices and inflate mean-reversion backtests. Assuming midprice fills inflates option and order-flow results. FX last-look rejections destroyed an order-flow strategy that looked profitable in simulation. (p. 192, p. 199, p. 207, p. 172)
- Signed order flow, from aggressor tags or ITCH messages, predicts short-horizon price moves in ES futures and bitcoin. Bulk volume classification (BVC) estimates were much weaker. (p. 202, p. 207, p. 210, p. 224)

## Key concepts

### Kelly optimal leverage/allocation

- **Definition:** For one strategy, leverage = mean excess return / variance of excess return. For several assets the allocation is F* = C^{-1}M.
- **Intuition:** This maximizes expected log growth. Going above it lowers CAGR, and at high enough leverage ruin is almost certain.
- **When to use:** Sizing a portfolio of strategies or assets with constant daily rebalancing. Scale it down because of fat tails.
- **Where:** p. 29, p. 35, p. 36

### Calmar vs MAR ratio

- **Definition:** Calmar = CAGR divided by the absolute maximum drawdown over the most recent three years. MAR uses the drawdown over the full history.
- **Intuition:** Drawdown is an asymmetric tail measure that does not assume Gaussian returns, unlike Sharpe.
- **When to use:** Evaluating backtests. The author wants a backtest Calmar of at least 1.
- **Where:** p. 29

### Time-series vs cross-sectional vs statistical factors

- **Definition:** Time-series factors (HML, SMB) vary over time and are the same for all stocks; loadings are estimated by regression. Cross-sectional loadings (P/E, ROE) are observed and the factor returns are estimated. Statistical factors use PCA eigenvectors of the covariance matrix.
- **Intuition:** Factor risk cannot be diversified away, so factor premia persist longer than alpha.
- **When to use:** Building predictive regressions of next-period returns (eq. 2.2) or describing risk.
- **Where:** p. 44, p. 45, p. 49, p. 66

### Ranking and multisort instead of regression

- **Definition:** Sort stocks by one loading, then sort within the resulting quantiles by the next loading. Go long the top-of-top and short the bottom-of-bottom.
- **Intuition:** Ranks are robust to outliers (high-leverage points), much as Spearman correlation is robust compared with Pearson.
- **When to use:** Combining several cross-sectional factors. Choose the sort order on the training set only.
- **Where:** p. 69, p. 70

### Risk parity and contagion

- **Definition:** Capital is allocated in inverse proportion to each asset's volatility, ignoring covariances.
- **Intuition:** When many funds follow the same risk rules, rising volatility forces them all to liquidate at once.
- **When to use:** When only covariances can be trusted. The author suggests equalizing maximum drawdown across components instead.
- **Where:** p. 38

### State space model / Kalman filter

- **Definition:** A hidden state follows x(t)=A x(t-1)+B u(t) and is observed through y(t)=C x(t)+D ε(t). B and D are fitted by maximum likelihood.
- **Intuition:** Adaptive estimation of a moving average or of a hedge ratio.
- **When to use:** Dynamic hedge ratios for pairs (EWA-EWC, XIV-SPY). Constrain the noise matrices to limit overfitting.
- **Where:** p. 87, p. 92, p. 140

### Bagging / random forest

- **Definition:** Train trees on bootstrap resamples of the training set and average their predictions. A random forest also draws a random subset of predictors at each split.
- **Intuition:** The injected randomness and averaging reduce variance and overfitting.
- **When to use:** Tree learners on noisy financial data. The book reports better results with a small number of bags (K=5).
- **Where:** p. 109, p. 111, p. 112

### Gamma scalping

- **Definition:** Hold a long straddle or strangle as a tail hedge and run mean reversion on the underlying at fixed levels around the strike.
- **Intuition:** Profit comes from oscillation of the underlying. The options cap losses on large trending moves but cost theta.
- **When to use:** Liquid futures with options during quiet periods with no scheduled announcements.
- **Where:** p. 153, p. 154, p. 155

### Dispersion (correlation) trading

- **Definition:** Go long straddles on component stocks and short the index straddle, delta-neutral and optionally vega-neutral.
- **Intuition:** Index options are overpriced because of demand for protection, so the position is short implied correlation.
- **When to use:** Index option markets. Watch the tail-dependence risk when correlations spike.
- **Where:** p. 158, p. 159

### Adverse selection

- **Definition:** On average, prices fall after a passive order buys and rise after it sells, because the counterparty is informed.
- **Intuition:** Passive (resting) orders get filled mostly when the market is about to move against them.
- **When to use:** Choosing order types and dark pools. Measure it as the P&L of unfilled orders minus that of filled orders.
- **Where:** p. 190, p. 191

### Order flow

- **Definition:** Signed volume: +size for trades initiated by buy market orders, -size for trades initiated by sell market orders.
- **Intuition:** Aggressive traders are on average better informed, so following their direction pays.
- **When to use:** Intraday trend-following in futures or crypto where aggressor tags exist.
- **Where:** p. 202

### Implied-out calendar spread quotes

- **Definition:** Outright futures quotes generated from resting calendar spread limit orders.
- **Intuition:** They add depth, and a market order on one leg can fill the spread order.
- **When to use:** Futures backtests require vendor data that include implied quotes.
- **Where:** p. 200, p. 201

## Formulas

### Kelly leverage (single strategy)

$$
f = \frac{E[r - r_F]}{\mathrm{Var}(r - r_F)}
$$

- $f$: optimal leverage
- $r$: strategy return per period
- $r_F$: risk-free rate
- **Use:** Upper bound on leverage for compound growth.
- **Where:** p. 29

### Net vs log mean return

$$
\mu \approx m - \frac{s^2}{2}
$$

- $\mu$: mean log return
- $m$: mean net return
- $s$: standard deviation of returns
- **Use:** Converts arithmetic mean to compound growth; exact in the continuous limit.
- **Where:** p. 31

### Kelly portfolio allocation

$$
F^* = C^{-1}M,\quad g_{max} = \frac{S^{*2}}{2}
$$

- $F^*$: vector of capital allocations
- $C$: covariance matrix of returns
- $M$: vector of expected net returns
- $g_{max}$: maximum compound growth rate
- $S^*$: maximum attainable Sharpe ratio
- **Use:** Maximizes F^TM - 0.5 F^TCF. Normalized to unit leverage it equals the tangency portfolio.
- **Where:** p. 35, p. 36

### Predictive factor regression

$$
R(t+1,s) - r_F = \alpha(s) + \sum_k \beta_k(s) F_k(t) + \varepsilon(t,s)
$$

- $R(t+1,s)$: next-period return of stock s
- $\beta_k(s)$: loading of stock s on factor k
- $F_k(t)$: factor k value at t
- $\alpha(s)$: stock-specific intercept
- $\varepsilon$: idiosyncratic noise
- $r_F$: risk-free rate
- **Use:** Predictive (rather than contemporaneous) use of factor models.
- **Where:** p. 46

### Two-factor ROE

$$
ROE(i,s) = 1 + \frac{X(i,s)}{Book(i-1,s)}
$$

- $X(i,s)$: net income before extraordinary items, quarter i
- $Book(i-1,s)$: prior quarter book value
- **Use:** The regressors are log(ROE) and log(BM).
- **Where:** p. 53, p. 54

### Option-implied moments

$$
Vol=\tfrac{CIV(0.5)+PIV(-0.5)}{2},\; Skew=CIV(0.25)-PIV(-0.25),\; Kurt=CIV(0.25)+PIV(-0.25)-CIV(0.5)-PIV(-0.5)
$$

- $CIV(\delta)$: call implied volatility at delta \delta, 30-day tenor
- $PIV(\delta)$: put implied volatility at delta \delta
- **Use:** Cross-sectional stock factors (Bali, Hu, Murray).
- **Where:** p. 58

### Put-call IV spread

$$
VS(t,s)=\sum_j w_j(t,s)\,[IV^{call}_j(t,s)-IV^{put}_j(t,s)]
$$

- $w_j$: average open interest weight of option pair j
- $IV_j$: implied vol of pair j (same strike and expiry)
- **Use:** Long top quintile, short bottom quintile, hold one week.
- **Where:** p. 62

### AR(p)

$$
Y(t)=\mu+\sum_{i=1}^p \phi_i Y(t-i)+\varepsilon(t)
$$

- $Y$: price (midprice)
- $\phi_i$: autoregressive coefficients
- $\mu$: constant
- $\varepsilon$: Gaussian innovation
- **Use:** One-step price forecast. The order p is chosen by BIC.
- **Where:** p. 76

### VEC

$$
\Delta Y(t)=M+CY(t-1)+\sum_{i=1}^k A_i\Delta Y(t-i)+\varepsilon(t)
$$

- $C$: error correction matrix
- $A_i$: lagged difference coefficient matrices
- $M$: constant vector
- $Y$: vector of prices
- $\varepsilon$: noise vector
- **Use:** Negative diagonal entries of C indicate mean reversion. Cointegration appears as a significantly negative eigenvalue.
- **Where:** p. 85, p. 86

### Sector-neutral weights

$$
w_i=\frac{r_i-\langle r\rangle}{\sum_j |r_j-\langle r\rangle|}
$$

- $r_i$: predicted return of stock i
- $\langle r\rangle$: group mean predicted return
- **Use:** Turns VAR or SSM forecasts into a dollar-neutral portfolio with gross value $1.
- **Where:** p. 85

### State space model

$$
x(t)=A(t)x(t-1)+B(t)u(t),\quad y(t)=C(t)x(t)+D(t)\varepsilon(t)
$$

- $x$: hidden state vector
- $y$: observations
- $u,\varepsilon$: unit-variance white Gaussian noises
- $A,B,C,D$: system matrices
- **Use:** Kalman filtering of moving averages and hedge ratios.
- **Where:** p. 87

### Gini diversity index

$$
GDI = 1 - p_+^2 - p_-^2
$$

- $p_+$: fraction of positive returns in node
- $p_-$: fraction of negative returns in node
- **Use:** Split criterion for classification trees.
- **Where:** p. 114

### GARCH(p,q)

$$
r_t=\sigma_t\epsilon_t,\quad \sigma_t^2=\omega+\sum_{i=1}^p\alpha_i\sigma_{t-i}^2+\sum_{i=1}^q\beta_i r_{t-i}^2
$$

- $r_t$: log return
- $\sigma_t^2$: conditional variance
- $\epsilon_t$: white noise, unit variance
- $\omega,\alpha_i,\beta_i$: parameters fitted by maximum likelihood (MATLAB p/q convention)
- **Use:** Forecasts whether next-day realized volatility will rise or fall.
- **Where:** p. 142, p. 143

### Dispersion sizing

$$
n_{i,t}=\frac{1}{100S_{i,t}},\quad n_{SPX,t}=-\frac{\sum_{i}n_{i,t}\nu_{i,t}}{\nu_{SPX,t}}
$$

- $n$: number of straddles
- $S_{i,t}$: unadjusted close of stock i
- $\nu$: vega of one straddle
- **Use:** Each stock straddle covers $1 of underlying. The index straddle is sized so total vega is zero.
- **Where:** p. 165

### Option leverage

$$
L=\frac{\Delta S}{V}
$$

- $\Delta$: option delta
- $S$: underlying price
- $V$: option price
- **Use:** Shows that OTM options carry high embedded leverage.
- **Where:** p. 169

### Bulk volume classification

$$
\text{Net flow}=V\left[2Z\left(\frac{\Delta P}{\sigma_{\Delta P}}\right)-1\right]
$$

- $V$: bar volume
- $\Delta P$: bar-to-bar price change
- $\sigma_{\Delta P}$: std of price changes
- $Z$: standard normal CDF
- **Use:** Estimates order flow from bars when aggressor tags are unavailable.
- **Where:** p. 204

### Order book imbalance

$$
\rho=\frac{V_B-V_S}{V_B+V_S}
$$

- $V_B$: total bid size
- $V_S$: total offer size
- **Use:** Predicts short-term midprice change.
- **Where:** p. 212

## Strategies

### PCA statistical factor long-short (SPX)

- **Edge:** Rolling statistical factors capture short-term predictable co-movement in large caps, where fundamental factors failed.
- **Signals:** Each day, run PCA on the past 252 days of returns (dropping stocks with missing data) and keep 5 factors. For each stock, regress next-day return on the factor values, excluding the last day of the window. Predict from the last day's factors. Buy $1 of each of the top 50 predictions and short $1 of each of the bottom 50.
- **Parameters:** numFactors=5, lookback=252, topN=50, daily rebalance, one-day hold.
- **Limitations:** Parameters were chosen arbitrarily. Transaction costs are not mentioned. The backtest covers only 2007-2013.
- **Where:** p. 66, p. 67, p. 68, p. 69

### Liquidity factor (SPX, reversed sign)

- **Edge:** In SPX stocks, the most liquid names outperformed the least liquid, the opposite of Ibbotson's result for broader universes.
- **Signals:** Liquidity = average volume over the last 21 days divided by latest shares outstanding. Long the 50 most liquid stocks, short the 50 least liquid. Rebalance daily.
- **Parameters:** 21-day volume window, 50 names per side, daily.
- **Limitations:** The sign depends on the universe. Costs are not modeled. Sample is 2007-2013.
- **Where:** p. 64

### Fundamental cross-sectional regression (27 factors)

- **Edge:** Size-independent fundamentals give a weak but tradeable forecast of next-quarter return (R^2 0.015).
- **Signals:** Pool all stocks and training quarters into one linear regression of the 63-day forward return on 27 ratios. At the next day's close, go long if the prediction is positive and short if negative. Hold 63 days; positions overlap.
- **Parameters:** 63-day hold, first half of the sample as training set, Sharadar fundamentals.
- **Limitations:** Using all 112 factors overfits badly. Long and short sides are not balanced.
- **Where:** p. 49, p. 51, p. 52, p. 53

### Days-to-cover short interest

- **Edge:** Heavily shorted stocks, measured by DTC, underperform: short sellers are informed.
- **Signals:** DTC = shares borrowed / 20-day average volume. Long the lowest-DTC decile, short the highest. Rebalance daily.
- **Parameters:** 20-day volume MA, deciles, daily.
- **Limitations:** The sign appears to have reversed since 2012. The SIR measure gives the opposite sign.
- **Where:** p. 64

### AR(10) on AUD.USD minute bars

- **Edge:** Small autocorrelations in one-minute midprices.
- **Signals:** Fit AR(p) by BIC on the training set. Go long if the predicted next midprice is above the current one, short if below.
- **Parameters:** p=10, chosen from up to 60 lags; one-minute midprices.
- **Limitations:** Assumes fills at midprice, which needs low-latency limit-order management. ARMA(2,5) did worse out of sample.
- **Where:** p. 77, p. 78, p. 81

### VAR(1) sector-neutral (computer hardware)

- **Edge:** Cross-predictability among stocks in the same industry.
- **Signals:** Fit VAR(1) on prices of AAPL, EMC, HPQ, NTAP, SNDK. Compute predicted returns and weight them with the demeaned, normalized formula w_i.
- **Parameters:** Lag 1 chosen by BIC; 6 years training, 2013 as test.
- **Limitations:** Tiny universe and one test year; Sharpe 0.9.
- **Where:** p. 83, p. 84, p. 85

### Kalman hedge-ratio pair (EWA-EWC)

- **Edge:** Mean reversion of a dynamically hedged spread.
- **Signals:** Forecast error e = y - forecast. Buy EWC and short EWA when e < -sqrt(forecast variance), and exit when e rises above that level. Do the mirror trade for e > +sqrt(forecast variance).
- **Parameters:** B is a full 2x2 matrix and D a scalar, both fitted by MLE on the first 1250 observations.
- **Limitations:** The equity curve flattens late in the training set, most likely because B is overfit or the pair lost cointegration.
- **Where:** p. 92, p. 93, p. 94, p. 96

### SPY stepwise regression mean reversion

- **Edge:** Next-day SPY return reverses against the past 2-day return.
- **Signals:** Stepwise regression picks only ret2, with a negative coefficient. Long $1 SPY if the prediction is positive, short otherwise. Hold one day.
- **Parameters:** Candidate predictors: 1-, 2-, 5- and 20-day returns. First half of the sample used for training.
- **Limitations:** Most of the out-of-sample profit came in 2009-2011. Sharpe 0.7 is below significance.
- **Where:** p. 103, p. 104

### SPY linear SVM direction

- **Edge:** A linear classifier overfits less than trees.
- **Signals:** fitcsvm on the sign of the next-day return, with 1-, 2-, 5- and 20-day returns as predictors and 5-fold CV. Long if the predicted class is up, short otherwise.
- **Parameters:** KFold=5, linear kernel.
- **Limitations:** The same approach lost money on bitcoin.
- **Where:** p. 116, p. 223

### GARCH realized-volatility VXX trade

- **Edge:** Realized volatility moves opposite to VXX day to day, and its direction is predictable.
- **Signals:** If the GARCH(1,2) forecast of variance is higher than today's, short VXX at the close; if lower, go long. Hold one day.
- **Parameters:** GARCH order chosen by BIC over 10x9 models. Training data 2005-2011.
- **Limitations:** Single test period; VXX tail risk.
- **Where:** p. 144, p. 145, p. 146

### VX-ES / XIV-SPY roll-return

- **Edge:** Collects the volatility futures roll premium with an equity hedge.
- **Signals:** Buy VX and ES (ratio 0.3906:1) when the VX roll return is -10% or below (backwardation). Short both when it is +10% or above (contango). Lag the signal one day because of settlement timing. The XIV-SPY version uses a Kalman hedge ratio.
- **Parameters:** Roll threshold ±10%; fixed ratio 0.3906, or a dynamic Kalman ratio.
- **Limitations:** A fixed hedge ratio overweights VX in high volatility. Drawdowns are large.
- **Where:** p. 139, p. 140, p. 141

### Short crude straddle in the quiet week

- **Edge:** Collects option premium between weekly EIA reports, when realized volatility is low.
- **Signals:** Short the ATM LO straddle on the front CL contract at 9:00 a.m. ET on the day after the release. Buy back at 10:29 a.m. ET the following Wednesday. A 5% OTM strangle variant also tested.
- **Parameters:** Option tenor about 2 weeks. Entry at midprice by limit order, exit by market order.
- **Limitations:** Only one year of data; commissions excluded; spreads up to 1.2%.
- **Where:** p. 150, p. 151

### CL gamma scalping with strangle

- **Edge:** Mean reversion of the underlying, with option legs as a tail hedge.
- **Signals:** Buy the strangle at 9:00 a.m. ET Thursday. For each level k=1..N%, short one CL contract if the move from the initial price exceeds +k% and exit after a 1% reversion; mirror on the downside. Liquidate everything at 2:30 p.m. ET Friday.
- **Parameters:** N=1, level width 1%, strangle 5% OTM.
- **Limitations:** The straddle version loses money. Calmar is weak.
- **Where:** p. 155, p. 156, p. 157

### SPX dispersion trade

- **Edge:** Index options are overpriced relative to options on the components (short implied correlation).
- **Signals:** Each day, buy straddles on the 50 SPX stocks with the highest theta. Use the nearest expiry with at least 28 days, the minimum net delta, and |delta| ≤ 0.25. Short the SPX straddle sized for vega neutrality. Rebalance at the close.
- **Parameters:** 50 stocks, 28-day minimum tenor, maxNetDelta 0.25.
- **Limitations:** Midprice fills and no commissions. Selection requires next-day quotes (possible look-ahead). Tail dependence risk.
- **Where:** p. 159, p. 160, p. 162, p. 165

### Cross-sectional implied-volatility mean reversion

- **Edge:** Relative mispricing in implied volatility closes across options.
- **Signals:** For each SPX stock, take the nearest expiry with at least 28 days. Buy the 50 lowest-IV calls and short the 50 highest-IV puts. Hold one day.
- **Parameters:** 50 per side, daily.
- **Limitations:** Returns are levered through OTM options. Wide spreads. Not delta-neutral and net short vega.
- **Where:** p. 169, p. 170

### Order flow trend following (ES, bitcoin)

- **Edge:** Aggressor order flow predicts short-term price moves.
- **Signals:** Compute signed flow over the past 60 seconds. Market-buy if flow > entry threshold, market-sell if flow < -threshold. Exit when flow ≤ 0 (or is of opposite sign).
- **Parameters:** ES: entry 66 (about the 95th percentile), exit 0. Bitcoin: entry 90, exit 0. Lookback 60 seconds.
- **Limitations:** One day (ES) or one month (BTC) of data; fees excluded. Decisions only on trade ticks. The BVC version lost money.
- **Where:** p. 205, p. 206, p. 207, p. 224, p. 226

### Bitcoin Bollinger band

- **Edge:** Intraday mean reversion in bitcoin.
- **Signals:** Buy when the midprice is 2 moving standard deviations below the 60-minute MA; sell when 2 standard deviations above. Exit at the MA.
- **Parameters:** lookback 60 one-minute bars, entryZscore 2 (not optimized).
- **Limitations:** Assumes midprice fills. Exchange credit risk.
- **Where:** p. 221, p. 222

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 1127 percent | CAGR from 1% per trading day | Illustration of compounding versus 252 percent simple annualized | argument | p. 28 |
| 242 percent | in-sample CAGR (Sharpe 3.7) | Fama-French 3-factor next-day long/short of 50 stocks per side, SPX 2007-2013; out-of-sample returns were negative | backtest | p. 48 |
| 12.3 percent | out-of-sample CAGR (Sharpe 1.7, max DD 7.6 percent) | 27-factor fundamental cross-sectional model, SPX | backtest | p. 52 |
| 20.2 percent | test CAGR, ROE-only model (Sharpe 1.3) | SPX, July 2010-2013, net long; about zero when hedged with SPY | backtest | p. 54 |
| 9.68 percent | unlevered annual return, implied moments factor | Bali, Hu, Murray, all optionable US stocks 1999-2012; author's SPX replication gave about zero | backtest | p. 58, p. 61 |
| 12.4 percent | unlevered CAGR, put-call IV spread | Cremers and Weinbaum, US stocks 1996-2005; 3.7 percent in the last three years | backtest | p. 62 |
| 5.8 percent | unlevered CAGR (Sharpe 1.1), DTC factor | SPX, January 2007 to December 2013, daily | backtest | p. 64 |
| 8.4 percent | CAGR, long most liquid / short least liquid | SPX 50 per side, February 2007 to December 2013 | backtest | p. 64 |
| 15.6 percent | CAGR (Sharpe 1.4), PCA statistical factors | SPX, 2007-2013 | backtest | p. 66 |
| 158 percent | out-of-sample annualized return | AR(10) on AUD.USD 1-minute midprices, August 2014 to August 2015, midprice fills | backtest | p. 78 |
| 60 percent | out-of-sample annualized return | ARMA(2,5) on AUD.USD | backtest | p. 81 |
| 48 percent | annualized return (Sharpe 0.9) | VAR(1) sector-neutral, computer hardware stocks, 2013 test | backtest | p. 85 |
| 10.6 percent | out-of-sample CAGR (Sharpe 0.7) | SPY stepwise regression, September 2009 to June 2014 | backtest | p. 104 |
| 7.2 percent | out-of-sample CAGR (Sharpe 0.5) | SPY regression-tree bagging (effectively a random forest), K=5 | backtest | p. 111 |
| 13.3 percent | out-of-sample CAGR (Sharpe 0.8) | SPY linear SVM with 5-fold CV | backtest | p. 116 |
| 0.0059 | measurement noise variance D^2 | Kalman hedge-ratio model for EWA-EWC, fitted by MLE | projection | p. 93 |
| 0.19 | Calmar ratio of -0.88 x VX | Kelly-levered short VX vs SPY (0.084), April 2004 to August 2015; max DD -91.8% | backtest | p. 138 |
| 0.97 | Calmar, XIV-SPY roll-return with Kalman hedge | November 2010 to August 2015, vs 0.41 for fixed-ratio VX-ES | backtest | p. 141 |
| 69 percent | GARCH(1,2) out-of-sample accuracy on the direction of realized volatility | SPY, December 2011 to November 2015 | backtest | p. 145 |
| 81 percent | CAGR (Calmar 1.9) | RV(t+1)-RV(t) VXX strategy, GARCH test set | backtest | p. 145, p. 146 |
| $13,270 | profit per straddle per year (max DD about $4,050) | Short CL straddle in the quiet week between EIA reports, about one year 2012-2013 | backtest | p. 150 |
| 19 percent | CAGR (Calmar 0.4, max DD 51 percent) | SPX dispersion trade 2007-2013, midprice fills | backtest | p. 159 |
| $300 | daily P&L ($4 per trade) with market orders | ES order flow, aggressor tag, October 1, 2012; $762.50 at midprice | backtest | p. 207 |
| -$3,975 | daily P&L with market orders | ES order flow using BVC volume bars, same day | backtest | p. 210 |
| $32.54 | gross P&L per coin, December 2014 | BitStamp BTC.USD order flow, 336 trades, fills at trade price | backtest | p. 224, p. 226 |
| 42 percent | CAGR | BTC.USD Bollinger band, test period September 2014 to January 2015 | backtest | p. 222 |
| 7 percent | 2015 loss of Bridgewater All Weather | Risk parity contagion example | live | p. 38 |
| 71.49 percent | share of mini flash crashes caused by ISOs | Golub, Keane, Poon study | backtest | p. 187 |
| 45 percent | share of bitcoin exchanges that failed | Johansson and Tjernstrom, 2014 | live | p. 219 |

## Limitations

- The example strategies are prototypes that contain hidden biases. They need independent backtests and data cleaning before live use. (p. 12)
- Past returns predict future returns poorly, so mean-variance and Kelly weights estimated in sample may not be optimal later. Covariances are easier to estimate. (p. 37)
- Kelly and Sharpe assume Gaussian returns. Fat tails mean Kelly leverage can wipe out equity on a crash day. (p. 29)
- Many factor premia decay over time (SMB, put-call IV, implied market volatility, DTC), and many fail on large caps. (p. 71)
- Many results are reported without transaction costs or assume midprice fills. Option spreads can exceed 1.2% even in CL, and market-order versions are often unprofitable. (p. 149, p. 172, p. 207)
- State space models and other parameter-rich models overfit easily. The author recommends constraining lags and noise structure, or getting more data. (p. 90, p. 96)
- ML results depend on random seeds and fold splits. Boosting and larger neural nets increased overfitting. (p. 109, p. 113, p. 124)
- Consolidated open/close prices and missing ticks in vendor data can produce fictitious mean-reversion profits. (p. 198, p. 199, p. 200)
- FX last look and adverse selection can make momentum backtests and forward tests unreliable. (p. 192, p. 193)
- Intraday edges depend on market microstructure, which can change quickly. The ES and bitcoin tests use only one day or one month of data. (p. 211, p. 212)
- Bitcoin arbitrage profits may just be compensation for exchange credit risk. (p. 228)
- Possible look-ahead bias: the factor-selection period for the stock-selection ML example appears to span the full data range, and dispersion candidates are filtered on next-day quotes. (p. 129, p. 162)

## Quotes

> "Past returns are not a good predictor of future returns." (p. 37)

> "Clearly, the Fama-French factors are not terribly useful for short-term predictions!" (p. 48)

> "In trading, complexity doesn't pay." (p. 131)

## Glossary

- **CAGR**: Compound annual growth rate, assuming constant leverage and no cash flows.
- **Calmar ratio**: CAGR divided by the absolute maximum drawdown over the last three years.
- **HML / SMB / UMD**: Value, size and momentum long-short factor returns.
- **Smart beta**: Loading on a non-market factor.
- **BIC**: Bayesian information criterion, used to choose model order by penalizing parameter count.
- **Bagging**: Bootstrap aggregation: averaging models trained on resampled data.
- **Out-of-bag**: Observations left out of a bootstrap sample, used as a test set.
- **Viterbi**: Algorithm that finds the most probable sequence of hidden states in an HMM.
- **Gamma**: Rate of change of an option's delta with the underlying price.
- **Roll return**: Return of a futures position from contango or backwardation.
- **NBBO**: National best bid and offer across US exchanges.
- **ISO**: Intermarket sweep order. It bypasses Reg NMS routing; the sender sweeps the better protected quotes separately.
- **Hide-and-light**: Exchange order modifier that reprices a hidden limit order while keeping its time priority.
- **IOC**: Immediate-or-cancel order.
- **Last look**: Right of an FX liquidity provider to reject a fill after seeing the order.
- **Aggressor tag**: Flag marking which side initiated a trade with a market order.
- **Volume bar**: Bar containing a fixed traded volume, with variable duration.
- **Primary exchange auction**: Opening or closing auction on the listing venue, where MOO/MOC orders execute.
- **CPPI**: Constant proportion portfolio insurance: leverage is reduced as a strategy loses.
- **Herstatt risk**: FX settlement risk that one leg is paid and the counterparty fails before paying the other.
