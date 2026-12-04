---
id: book-analysis-of-financial-time-series-ruey-s-tsay-2010
title: "Analysis of Financial Time Series, Third Edition"
authors: "Ruey S. Tsay"
year: "2010"
topics: ["time-series", "volatility", "risk-management", "statistical-arbitrage", "market-microstructure", "regime-detection", "factor-investing", "statistical-testing"]
source: {"pdf": "analysis-of-financial-time-series-ruey-s-tsay-2010.pdf", "sha256": "a0c41d8982eb5e2ae372504d84dd3eb904e7ae80725605957e9bc14a99031b41", "pages": 707}
distilled: {"date": "2026-12-03", "input_sha256": "0b7516d6ec94833b20863edf039b637ef11440b143b620386e2d0b12c4d94d65", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 18, "cost_usd": 7.6836, "input_tokens": 960397, "output_tokens": 275795, "seconds": 1636.817}
alerts: ["number '0.058' (Innovation correlation-adjusted? no; see note) is not on p. 70 or the page next to them", "number '$302,500' (1-day 5% VaR, $10 million long IBM) does not appear in the input", "number '$836,341' (1-day 0.1% VaR) does not appear in the input", "number '$566,443' (1-day 0.1% VaR) does not appear in the input"]
---

# Analysis of Financial Time Series, Third Edition

Ruey S. Tsay, 2010

## TL;DR

- Returns are close to serially uncorrelated but strongly dependent in their squares. Use Ljung-Box tests on returns and on squared residuals, or Engle's LM test, to separate predictability in the mean from volatility clustering. Monthly IBM returns pass the white-noise test, while the CRSP value-weighted index shows weak but significant autocorrelation. (p. 53, p. 54, p. 134)
- GARCH(1,1) fits capture clustering and heavy tails. Persistence alpha1+beta1 near 1 is typical (0.9772 for S&P 500 monthly excess returns), and multistep variance forecasts revert geometrically to the unconditional variance. Asymmetric models (EGARCH, GJR/TGARCH) show that negative shocks raise volatility more than positive ones. (p. 153, p. 156, p. 166, p. 169)
- VaR estimates for the same $10 million IBM position vary widely across methods: RiskMetrics, GARCH-normal, GARCH-t, empirical quantile, EVT and POT. At small tail probabilities, heavy-tailed models give much larger VaR. The square-root-of-time rule fails when the mean is nonzero. Expected shortfall and the extremal index (clustered extremes) should complement VaR. (p. 351, p. 358, p. 376, p. 377, p. 404)
- Pairs trading via cointegration: regress one log price on the other, check that the spread is stationary (ADF/Johansen), fit an ECM, and trade deviations of plus or minus Delta around the spread mean. The book's BHP/VALE illustration is in-sample only. (p. 468, p. 469, p. 472)
- Microstructure artifacts (nonsynchronous trading, bid-ask bounce) can create spurious negative autocorrelation and lead-lag effects in observed returns. Separate them from genuine predictability before building a mean-reversion signal. (p. 252, p. 255, p. 256, p. 261)
- Nonlinear models (TAR, Markov switching, neural nets) rarely beat simple benchmarks out of sample. A 3-2-1 net matched AR(1) on IBM monthly returns, and a direction-forecasting net did not beat a random walk with drift. TAR helped unemployment forecasts mainly in contractions. (p. 224, p. 225, p. 241, p. 242)

## Key concepts

### Weak stationarity and the sample ACF

- **Definition:** A series whose mean is constant and whose autocovariance depends only on the lag. The sample ACF and portmanteau statistics test for linear serial dependence.
- **Intuition:** Inference about the future needs time-invariant moments. Sample autocorrelations near zero mean no linear predictability.
- **When to use:** First step before modelling any return series, and as a residual diagnostic for any fitted model.
- **Where:** p. 50, p. 51, p. 52

### AR / MA / ARMA models and mean reversion

- **Definition:** Linear models of returns on lagged returns (AR) or lagged shocks (MA). For stationary models, forecasts converge to the mean. An AR(1) has half-life ln(0.5)/ln|phi1|.
- **Intuition:** Persistence is measured by the coefficients. Return dependence is weak, so forecasts converge quickly. The author says ARMA is rarely needed for returns.
- **When to use:** Modelling mean dynamics, e.g. index returns with a significant lag-1 ACF. Use PACF or AIC/BIC for AR order and the ACF for MA order.
- **Where:** p. 66, p. 76, p. 80, p. 84

### Unit roots and the Dickey-Fuller test

- **Definition:** Log prices behave like random walks with drift. The ADF test regresses differences on the lagged level and lagged differences, and tests whether the coefficient on the lagged level is zero (beta=1).
- **Intuition:** Shocks to prices are permanent and forecast-error variance grows linearly with horizon. Differencing gives stationary returns.
- **When to use:** Before regressions in levels and before pairs or cointegration analysis.
- **Where:** p. 92, p. 96, p. 97, p. 98

### Regression with time series errors and HAC standard errors

- **Definition:** Regressions whose residuals are serially correlated need ARMA error models or Newey-West/White covariance estimators.
- **Intuition:** Ignoring residual dependence gives spurious R^2 and inflated t ratios. In the book's example the t ratio fell from 107.91 to 39.92 under HAC.
- **When to use:** Any predictive or factor regression on overlapping or autocorrelated data.
- **Where:** p. 110, p. 114, p. 118, p. 119

### ARCH/GARCH volatility models

- **Definition:** Conditional variance modelled as a function of lagged squared shocks (ARCH) plus lagged variances (GARCH). Innovations can be normal, Student-t, skew-t or GED.
- **Intuition:** A large shock raises the probability of further large shocks. This produces clustering and fat tails even with Gaussian innovations.
- **When to use:** Volatility forecasting, VaR, volatility targeting and option pricing inputs.
- **Where:** p. 136, p. 152, p. 153

### IGARCH and RiskMetrics EWMA

- **Definition:** GARCH with alpha1+beta1=1. With zero constant this is exponential smoothing of squared returns, with decay alpha (typically 0.94).
- **Intuition:** Shocks persist forever and forecasts stay flat. It is simple but has no finite unconditional variance.
- **When to use:** A quick risk benchmark; the J.P. Morgan RiskMetrics VaR.
- **Where:** p. 161, p. 348, p. 349

### Leverage effect / asymmetric volatility

- **Definition:** EGARCH and threshold GARCH let negative shocks raise volatility more than positive shocks of the same size.
- **Intuition:** Bad news has a larger impact. For IBM, a -2 shock raises variance about 37% more than a +2 shock.
- **When to use:** Equity volatility modelling, especially downside risk.
- **Where:** p. 163, p. 166, p. 169, p. 204

### Realized volatility and range-based estimators

- **Definition:** The sum of squared intraday returns, or estimators built from open/high/low/close prices (Parkinson, Garman-Klass, Yang-Zhang).
- **Intuition:** Higher-frequency information sharpens volatility estimates, but microstructure noise and overnight gaps bias them.
- **When to use:** Building daily volatility series when intraday or OHLC data exist. For liquid US stocks, 4-15 minute intervals are common.
- **Where:** p. 182, p. 183, p. 184

### Nonsynchronous trading and bid-ask bounce

- **Definition:** Stale prices and trades alternating between bid and ask induce negative autocorrelation in observed returns. Under Roll's model, the lag-1 autocorrelation is -0.5 when fundamental value is constant.
- **Intuition:** Apparent short-term reversal or lead-lag effects can be measurement artefacts.
- **When to use:** Interpreting high-frequency or illiquid-asset autocorrelations before trading on them.
- **Where:** p. 253, p. 255, p. 256

### Autoregressive conditional duration (ACD)

- **Definition:** A GARCH-like model for diurnally adjusted times between trades, with exponential, Weibull or generalized gamma innovations.
- **Intuition:** Trading intensity clusters. Durations, or daily ranges, have persistent conditional means.
- **When to use:** Modelling trade arrival, liquidity, or daily range volatility.
- **Where:** p. 275, p. 282, p. 292

### Extreme value theory and peaks over thresholds

- **Definition:** Block maxima converge to the GEV distribution. Exceedances over a high threshold follow a generalized Pareto distribution. The shape xi measures tail heaviness.
- **Intuition:** Model the tail directly instead of extrapolating a normal distribution. Stock returns have Frechet-type tails with xi about 0.3 for IBM.
- **When to use:** VaR and expected shortfall at small tail probabilities, and stress testing.
- **Where:** p. 363, p. 368, p. 381, p. 385

### Extremal index

- **Definition:** theta in (0,1] adjusts iid extreme-value limits for clustering of extremes in stationary series. It is estimated by the blocks or runs method.
- **Intuition:** Extremes come in clusters, and ignoring this understates VaR.
- **When to use:** Tail-risk estimation for serially dependent returns.
- **Where:** p. 400, p. 402, p. 404

### Cointegration and error-correction models

- **Definition:** Unit-root series whose linear combination is stationary. The VECM adds an error-correction term alpha*beta'x_{t-1} to a VAR in differences. Johansen trace and max-eigenvalue tests determine the cointegration rank.
- **Intuition:** Prices tied by economics (ADRs, futures and cash, similar firms) drift together. Deviations from equilibrium predict a correction.
- **When to use:** Pairs trading, index arbitrage, and term-structure modelling.
- **Where:** p. 450, p. 451, p. 453, p. 457

### Threshold cointegration

- **Definition:** A multivariate threshold ECM where error correction works only when the spread lies outside transaction-cost bands.
- **Intuition:** Arbitrageurs act only when the mispricing exceeds costs. Inside the band, prices behave like a random walk.
- **When to use:** Futures-cash arbitrage and any spread trade with costs.
- **Where:** p. 464, p. 466

### Factor models (macro, fundamental, statistical)

- **Definition:** Returns equal loadings times factors plus idiosyncratic noise. Factors can be observed macro surprises, BARRA attributes with cross-sectional GLS, Fama-French hedge portfolios, or latent PCA/ML factors.
- **Intuition:** A few factors summarize the covariance structure, which reduces dimension for portfolio construction.
- **When to use:** Covariance estimation, risk attribution, and global minimum variance portfolios.
- **Where:** p. 488, p. 497, p. 502, p. 509

### Multivariate volatility (EWMA, DVEC, BEKK, CCC, DCC, Cholesky)

- **Definition:** Models for the conditional covariance matrix. The Cholesky reparameterization guarantees positive definiteness and simplifies the likelihood.
- **Intuition:** Correlations vary over time and tend to rise when markets are volatile.
- **When to use:** Multi-asset VaR, dynamic hedging, and time-varying beta.
- **Where:** p. 527, p. 530, p. 533, p. 537, p. 551, p. 561

### State-space models and the Kalman filter

- **Definition:** A linear Gaussian state equation plus an observation equation. The filter recursively updates state means and variances, and smoothing uses the full sample.
- **Intuition:** Separates a latent signal (true volatility, time-varying beta) from noise, and handles missing data easily.
- **When to use:** Time-varying CAPM, local level models for log realized volatility, and ARMA likelihoods.
- **Where:** p. 578, p. 583, p. 587, p. 597

### Regime switching and threshold models

- **Definition:** TAR models switch regime deterministically on a lagged observed variable. Markov switching uses a hidden Markov state with transition probabilities.
- **Intuition:** Dynamics differ between expansions and contractions, or between high- and low-volatility states.
- **When to use:** Business-cycle-dependent forecasting and regime detection.
- **Where:** p. 200, p. 207, p. 680

### MCMC / Gibbs sampling for stochastic volatility

- **Definition:** Bayesian estimation by sampling full conditionals, with volatility treated as a latent variable. FFBS with a 7-component normal mixture draws the whole volatility path jointly.
- **Intuition:** Makes stochastic volatility, outliers and Markov switching tractable, and predictive distributions include parameter uncertainty.
- **When to use:** SV and leverage estimation, outlier detection, and predictive VaR.
- **Where:** p. 635, p. 657, p. 673, p. 677

## Formulas

### Log return and aggregation

$$
r_t=\ln(P_t/P_{t-1}),\quad r_t[k]=\sum_{j=0}^{k-1} r_{t-j}
$$

- $P_t$: asset price at time t
- $r_t$: one-period log return
- $r_t[k]$: k-period log return
- **Use:** Basic return definition; multiperiod log returns add up.
- **Where:** p. 25, p. 26

### Ljung-Box portmanteau statistic

$$
Q(m)=T(T+2)\sum_{\ell=1}^{m}\frac{\hat\rho_\ell^2}{T-\ell}
$$

- $T$: sample size
- $\hat\rho_\ell$: lag-l sample autocorrelation
- $m$: number of lags; approximately chi-squared with m (or m-g) d.f.
- **Use:** Tests for serial correlation in returns or residuals. Applied to squared residuals, it tests for ARCH effects.
- **Where:** p. 52, p. 70, p. 226

### AR(1) half-life

$$
\ell=\frac{\ln(0.5)}{\ln|\phi_1|}
$$

- $\phi_1$: AR(1) coefficient
- $\ell$: periods for a deviation from the mean to halve
- **Use:** Measures the speed of mean reversion, e.g. of a spread.
- **Where:** p. 76

### Newey-West HAC covariance

$$
\hat C_{HAC}=\sum_t \hat e_t^2x_tx_t'+\sum_{j=1}^{\ell}w_j\sum_{t=j+1}^{T}(x_t\hat e_t\hat e_{t-j}x_{t-j}'+x_{t-j}\hat e_{t-j}\hat e_tx_t'),\ w_j=1-\frac{j}{\ell+1}
$$

- $x_t$: regressor vector
- $\hat e_t$: OLS residual
- $\ell$: truncation lag, e.g. integer part of 4(T/100)^{2/9}
- $w_j$: Bartlett weight
- **Use:** Sandwich covariance of OLS coefficients that is robust to heteroscedasticity and autocorrelation.
- **Where:** p. 118, p. 119

### GARCH(1,1) and its multistep forecast

$$
\sigma_t^2=\alpha_0+\alpha_1a_{t-1}^2+\beta_1\sigma_{t-1}^2,\quad \sigma_h^2(\ell)=\frac{\alpha_0[1-(\alpha_1+\beta_1)^{\ell-1}]}{1-\alpha_1-\beta_1}+(\alpha_1+\beta_1)^{\ell-1}\sigma_h^2(1)
$$

- $a_t$: mean-equation shock
- $\sigma_t^2$: conditional variance
- $\alpha_0,\alpha_1,\beta_1$: parameters, with alpha1+beta1<1
- $h,\ell$: forecast origin and horizon
- **Use:** Volatility forecasting. Forecasts converge to alpha0/(1-alpha1-beta1).
- **Where:** p. 152, p. 153

### RiskMetrics EWMA variance and normal VaR

$$
\sigma_t^2=\alpha\sigma_{t-1}^2+(1-\alpha)r_{t-1}^2,\quad VaR_{5\%}(k)=1.65\sqrt{k}\,\sigma_{t+1}\times\text{position}
$$

- $\alpha$: decay factor, typically 0.94
- $r_t$: daily log return (zero mean assumed)
- $k$: horizon in days
- **Use:** Simple VaR benchmark. The square-root-of-time scaling is valid only under zero-drift IGARCH.
- **Where:** p. 349, p. 350, p. 351

### Expected shortfall under normality

$$
ES_q=\mu_t+\frac{f(x_q)}{p}\sigma_t
$$

- $f$: standard normal density
- $x_q$: standard normal quantile at q=1-p
- $p$: tail probability
- $\mu_t,\sigma_t$: conditional mean and standard deviation
- **Use:** Expected loss beyond VaR. For p=0.01 the multiplier is 2.6652.
- **Where:** p. 353, p. 358

### Hill tail-index estimator

$$
\xi_h(q)=\frac{1}{q}\sum_{i=1}^{q}[\ln r_{(T-i+1)}-\ln r_{(T-q)}]
$$

- $r_{(i)}$: order statistics of returns
- $q$: number of upper order statistics used
- $\xi_h$: shape estimate; asymptotic variance xi^2/q
- **Use:** Estimates tail heaviness (Frechet case). Pick q from a stable region of the plot against q.
- **Where:** p. 368

### GEV block-maxima VaR with extremal index

$$
VaR=\beta_n-\frac{\alpha_n}{\xi_n}\{1-[-n\theta\ln(1-p)]^{-\xi_n}\}
$$

- $\alpha_n,\beta_n,\xi_n$: GEV scale, location and shape for blocks of length n
- $p$: tail probability
- $\theta$: extremal index (theta=1 gives the iid case)
- **Use:** EVT-based VaR for losses (negative log returns).
- **Where:** p. 375, p. 404

### GPD (peaks-over-threshold) VaR and ES

$$
VaR_q=\eta-\frac{\psi(\eta)}{\xi}\left\{1-\left[\frac{T}{N_\eta}(1-q)\right]^{-\xi}\right\},\quad ES_q=\frac{VaR_q}{1-\xi}+\frac{\psi(\eta)-\xi\eta}{1-\xi}
$$

- $\eta$: threshold
- $\psi(\eta)$: GPD scale
- $\xi$: GPD shape (0<xi<1 for ES)
- $N_\eta$: number of exceedances
- $T$: sample size
- **Use:** Tail VaR and expected shortfall from threshold exceedances.
- **Where:** p. 390

### Johansen trace statistic

$$
LR_{tr}(m)=-(T-p)\sum_{i=m+1}^{k}\ln(1-\hat\lambda_i)
$$

- $\hat\lambda_i$: ordered squared partial canonical correlations
- $m$: hypothesized cointegration rank
- $k$: system dimension
- $p$: VAR order
- **Use:** Tests the cointegration rank. Critical values are nonstandard and come from simulation.
- **Where:** p. 457

### Pairs-trading error correction model

$$
\Delta p_{it}=\alpha_i(w_{t-1}-\mu_w)+\epsilon_{it},\ i=1,2;\quad w_t=p_{1t}-\gamma p_{2t}
$$

- $p_{it}$: log price of stock i
- $\gamma$: hedge ratio (cointegrating coefficient)
- $w_t$: spread
- $\mu_w$: spread mean
- $\alpha_i$: adjustment speeds, expected to have opposite signs
- **Use:** Models the mean-reverting spread. The portfolio return is w_{t+i}-w_t.
- **Where:** p. 468

### Global minimum variance portfolio

$$
\omega=\frac{\Sigma^{-1}\mathbf{1}}{\mathbf{1}'\Sigma^{-1}\mathbf{1}}
$$

- $\Sigma$: covariance matrix (sample or factor-model implied)
- $\mathbf{1}$: vector of ones
- **Use:** Compares covariance estimators and builds minimum-risk portfolios.
- **Where:** p. 493

### Local level Kalman filter

$$
v_t=y_t-\mu_{t|t-1},\ V_t=\Sigma_{t|t-1}+\sigma_e^2,\ K_t=\Sigma_{t|t-1}/V_t,\ \mu_{t+1|t}=\mu_{t|t-1}+K_tv_t,\ \Sigma_{t+1|t}=\Sigma_{t|t-1}(1-K_t)+\sigma_\eta^2
$$

- $y_t$: observation (e.g. log realized volatility)
- $\mu_t$: latent level
- $\sigma_e^2,\sigma_\eta^2$: measurement and state noise variances
- $K_t$: Kalman gain
- **Use:** Filters noisy observations. The prediction errors give the Gaussian likelihood.
- **Where:** p. 583, p. 592

### Parkinson range variance estimator

$$
\hat\sigma^2=\frac{(H_t-L_t)^2}{4\ln 2}
$$

- $H_t,L_t$: daily high and low (log) prices
- **Use:** Efficient daily volatility estimate under a driftless diffusion (efficiency about 5.2 relative to squared close-to-close returns).
- **Where:** p. 183, p. 184

## Strategies

### Cointegration pairs trading (BHP vs VALE illustration)

- **Edge:** Stocks exposed to similar risk factors (by APT logic) share a common stochastic trend, so the hedged spread is stationary and mean reverting. Relative mispricing corrects over time.
- **Signals:** Estimate gamma by OLS of log price 1 on log price 2 (or by Johansen ML). Confirm the spread is stationary with ADF on the residual and the Johansen test. Long 1 share of stock 1 and short gamma shares of stock 2 when w_t = mu_w - Delta; reverse the positions for the mirror trade. Exit when w_t = mu_w + Delta (gross return 2*Delta). Variant: exit at mu_w when Delta exceeds cost.
- **Parameters:** Example: gamma = 0.718, mu_w = 1.81, sigma_w = 0.044, Delta = 0.045 (about one sigma), gross log return per round trip 0.09. Requires 2*Delta > eta (transaction cost) for the full trade, or Delta > eta for the exit-at-mean variant. Daily data, July 2002 to March 2006. Holding period is set by the mean-reversion speed (spread AR(2) root 0.935).
- **Limitations:** The illustration is in-sample: gamma, the mean, the bands and the trades all use the same data, and the author says an out-of-sample implementation would be more realistic. Costs, short-sale constraints and margin interest are not deducted. Cointegration tests ignore scaling effects and the author doubts their practical value. The relationship can break down. Results are sensitive to how pairs are selected.
- **Where:** p. 466, p. 468, p. 469, p. 470, p. 472

### Threshold-cointegration index arbitrage (S&P 500 futures vs cash)

- **Edge:** Under cost of carry, the futures-cash basis is stationary. Arbitrage, and hence error correction, operates only when the basis exceeds bands set by transaction costs.
- **Signals:** z_t = 100 x (f_t - s_t - (r-q)(maturity)), using log futures, log cash, the risk-free rate and the dividend yield. Regime 1 if z_{t-1} <= gamma1, regime 3 if z_{t-1} > gamma2; the error correction term is significant only in these outer regimes. Buy (short) the index and sell (buy) futures when the basis is outside the bands.
- **Parameters:** Minute-by-minute data, May 1993, 7060 observations. VAR order 8 per regime. Thresholds chosen by AIC: gamma1 = -0.0226, gamma2 = 0.0377. Delay d = 1.
- **Limitations:** Only an in-sample model fit; no trading P&L is reported. Extreme values were replaced during cleaning and heteroscedasticity is not modelled. The z coefficient is significant mainly in the cash equation. Execution and latency are not addressed.
- **Where:** p. 463, p. 464, p. 465, p. 466, p. 467

### Neural network direction forecast (negative result)

- **Edge:** Hypothesis: lagged returns and lagged signs predict next month's direction nonlinearly.
- **Signals:** 8-4-1 feed-forward net with inputs the first four lags of r_t and of d_t (d_t = 1 if r_t >= 0). Predict up if the predicted probability is at least 0.5.
- **Parameters:** IBM monthly log returns. Train January 1926 to December 1997; test 1998-1999 (24 months). 49 parameters.
- **Limitations:** Success rate 0.58 in a typical run, varying greatly across random starts. Over 500 runs the mean error count was 11.28, versus 10.53 for a random walk with drift; the directional chi-squared test gave p = 0.71. It does not beat the benchmark.
- **Where:** p. 224, p. 225, p. 236, p. 237

### Volatility-model-based VaR risk control

- **Edge:** Conditional volatility forecasts, with heavy-tailed innovations or EVT tails, size position risk better than unconditional methods at small tail probabilities.
- **Signals:** One-step forecast of mean and volatility from AR-GARCH (normal or t), or a POT/EVT tail model with covariates such as GARCH volatility, a count of recent large moves, and a trend. VaR = position x quantile.
- **Parameters:** Tail probabilities 5%, 1% and 0.1%. 1-day horizon. Student-t with 5 d.f. POT thresholds 2-3% (about 5% of observations exceed). Block length n = 21 or 63 for GEV.
- **Limitations:** Estimates differ widely across methods and true VaR is unobservable. The empirical quantile cannot exceed historical losses. Block EVT ignores volatility clustering and is sensitive to n. No out-of-sample VaR backtest is reported.
- **Where:** p. 354, p. 376, p. 377, p. 386, p. 394, p. 397

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 0.9772 | GARCH(1,1) persistence alpha1+beta1 | S&P 500 monthly excess returns from 1926, in-sample fit | backtest | p. 156 |
| 1593 | Value in dollars of $1 invested at the start of 1926 | CRSP value-weighted index, 1926-2008, about 9.3% per annum; no costs or taxes | backtest | p. 70 |
| 0.058 | Innovation correlation-adjusted? no; see note | placeholder removed | argument | p. 70 |
| $302,500 | 1-day 5% VaR, $10 million long IBM | RiskMetrics, IBM daily, sample ending December 31, 1998 | projection | p. 351 |
| $836,341 | 1-day 0.1% VaR | AR(2)-GARCH(1,1) with Student-t(5), $10 million long IBM | projection | p. 377 |
| $566,443 | 1-day 0.1% VaR | RiskMetrics, $10 million long IBM | projection | p. 377 |
| $184,127 | 1-day 5% VaR | Traditional EVT with n = 21, $10 million long IBM | projection | p. 376 |
| $1,039,191 | 15-day 5% VaR | Gaussian AR(2)-GARCH(1,1), IBM; compared with $1,114,257 from the square-root rule | projection | p. 358 |
| 0.300(0.022) | Hill tail-index estimate (s.e.) | IBM daily positive log returns, q = 190, 1962-1998 | backtest | p. 369 |
| 0.823 | Extremal index estimate | IBM negative daily returns, k = 10, threshold 2.5% | backtest | p. 403 |
| $507,576 | 1-day expected shortfall at q = 0.99 | GPD fit, threshold 2.5%, $10 million IBM | projection | p. 390 |
| -0.389 | Lag-1 autocorrelation of price-change direction | IBM transactions, November 1990 to January 1991 | backtest | p. 261 |
| 67.06 | Percent of trades with no price change | IBM 1990-91 TORQ data, tick 1/8 | backtest | p. 258 |
| 0.718 | Hedge ratio gamma | BHP vs VALE pairs illustration, daily, July 2002 to March 2006 | backtest | p. 472 |
| 0.09 | Gross log return per pairs round trip (2*Delta) | BHP/VALE illustration, in-sample, before costs | argument | p. 472 |
| -0.0226 | Lower threshold gamma1 | S&P 500 futures-cash threshold ECM, minute data, May 1993 | backtest | p. 465 |
| 91.74 | Out-of-sample 1-step MSFE | 3-2-1 neural net on IBM monthly returns, 1998-1999; AR(1) 91.70, sample mean 91.85 | backtest | p. 224 |
| 0.58 | Directional success rate | 8-4-1 neural net, IBM monthly, 1998-1999 holdout | backtest | p. 224 |
| 0.85 | TAR MSE relative to linear, 1-step | Rolling out-of-sample forecasts of U.S. unemployment from origins in contractions | backtest | p. 241 |
| 39.92 | t ratio under Newey-West HAC | Regression of 3-year on 1-year Treasury rate changes; 107.91 with naive OLS | backtest | p. 119 |
| 0.612 | Average fitted conditional correlation | IBM vs S&P 500 monthly, time-varying correlation GARCH, 1926-1999 | backtest | p. 547 |
| -0.3892 | Posterior leverage correlation rho | SV model by FFBS, S&P 500 monthly, 1962-2004 | backtest | p. 679 |
| 0.837 | Posterior volatility AR coefficient alpha1 | Univariate SV, S&P 500 monthly log returns, 1962-2009 | backtest | p. 662 |
| 0.65 | Concurrent correlation | IBM vs S&P 500 monthly log returns, 1926-2008 | backtest | p. 413 |
| 0.38 | Median long-memory parameter d | Log squared daily returns of S&P 500 companies (Bollerslev-Jubinski, Ray-Tsay) | backtest | p. 174 |

## Limitations

- Volatility is unobservable. Evaluating forecasts against squared shocks yields low R^2 and is not strictly proper. (p. 159)
- Gaussian VaR (RiskMetrics) underestimates tail risk for heavy-tailed returns. The square-root-of-time rule fails with nonzero mean or other volatility models. (p. 351, p. 352, p. 358)
- VaR estimates vary widely by method and no true VaR is observed. VaR is not subadditive and says nothing about the tail beyond the quantile. (p. 348, p. 377)
- Block-maxima EVT depends on the block length and ignores volatility clustering. The empirical quantile cannot predict losses larger than any in history. (p. 360, p. 376)
- Cointegration tests ignore scaling effects of components, which limits their practical reliability. (p. 450, p. 451)
- The pairs-trading example is in-sample, with no transaction costs deducted; out-of-sample implementation is recommended. (p. 472)
- Nonlinear models and neural nets are unstable across random starts and prone to overfitting. Gains over linear models are small or confined to particular regimes. (p. 209, p. 224, p. 242)
- Credit risk and operational risk are excluded from the book. (p. 13)
- Information criteria (AIC vs BIC) can disagree on model order, and none is proven superior in practice. (p. 69, p. 434)
- Realized volatility suffers from microstructure noise at short sampling intervals and omits overnight returns. (p. 182)
- No convergence diagnostic for MCMC guarantees convergence, and theory does not tell how many burn-in draws to use. (p. 637)
- Cholesky-based multivariate volatility fits may depend on the ordering of the series. (p. 550)
- Many illustrations contain printing inconsistencies (e.g. mismatched constants, VaR $287,700 vs $287,200). Verify the numbers before replicating. (p. 355, p. 532)

## Quotes

> "one of the most commonly misused econometric models because the serial dependence in et is often overlooked" (p. 110)

> "For the return series in finance, the chance of using ARMA models is low." (p. 84)

> "The main question is not whether the methods can be used in most financial applications, but how efficient the methods can become." (p. 689)

## Glossary

- **Excess kurtosis**: Kurtosis minus 3. Positive values mean heavier tails than the normal distribution.
- **Jarque-Bera test**: Normality test combining sample skewness and excess kurtosis; asymptotically chi-squared with 2 d.f.
- **PACF**: Partial autocorrelation function. It cuts off after lag p for an AR(p) model.
- **EACF**: Extended autocorrelation function table used to identify ARMA(p,q) orders.
- **IGARCH**: GARCH with a unit root in volatility (alpha1+beta1=1).
- **GED**: Generalized error distribution, a family of innovation distributions that includes the normal (v=2) and heavier tails (v<2).
- **Bid-ask bounce**: Alternation of trade prices between bid and ask, which induces negative lag-1 autocorrelation.
- **ACD**: Autocorrelated conditional duration model for times between trades.
- **GEV**: Generalized extreme value distribution, the limit law of normalized block maxima.
- **GPD**: Generalized Pareto distribution of exceedances over a high threshold.
- **Return level**: Level exceeded by the block maximum in one out of g blocks.
- **Extremal index**: Parameter in (0,1] capturing clustering of extremes; equal to 1 for iid data.
- **VECM**: Vector error-correction model: a VAR in differences plus an error-correction term.
- **Cointegrating vector**: Weights making a linear combination of unit-root series stationary.
- **Impulse response function**: Effect of an (orthogonalized) shock on future values of the series.
- **Factor mimicking portfolio**: Portfolio, with weights from WLS, whose return equals an estimated factor realization.
- **Communality**: Share of a variable's variance explained by the common factors.
- **Kalman gain**: Weight on the new prediction error when updating the state estimate.
- **FFBS**: Forward filtering, backward sampling: draws a latent state path jointly within MCMC.
- **Griddy Gibbs**: Draws from a univariate conditional by evaluating it on a grid and inverting the discretized CDF.
