---
id: book-time-series-analysis-james-d-hamilton-1994
title: "Time Series Analysis"
authors: "James D. Hamilton"
year: "1994"
topics: ["time-series", "statistical-testing", "volatility", "regime-detection", "new:cointegration", "new:unit-roots", "new:state-space-models", "mean-reversion"]
source: {"pdf": "time-series-analysis-james-d-hamilton-1994.pdf", "sha256": "097fa58516de459eda64b86edc545ec27f5de8e8bfb7c601867d47c0a3ffa7fc", "pages": 813}
distilled: {"date": "2026-12-04", "input_sha256": "36e037f02adcd8a259c3b6c6aa96d32254396904f7b11b9db9ed884022f10467", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 18, "cost_usd": 7.7338, "input_tokens": 973480, "output_tokens": 283340, "seconds": 1754.6680000000001}
alerts: ["number '-3.41' (5% asymptotic critical value of DF/PP t test, case 4 (constant and trend)) does not appear in the input", "number '-2.86' (5% asymptotic critical value of DF/PP t test, case 2 (constant only)) is not on p. 777 or the page next to them"]
---

# Time Series Analysis

James D. Hamilton, 1994

## TL;DR

- Unit-root tests cannot settle in general whether a series is I(1) or stationary. In a finite sample, every unit-root process has a stationary process that looks the same, and the reverse also holds. Treat the tests as a way to choose a parsimonious approximation. When it matters, estimate the model both in levels and in differences (or error-correction form) and check whether the conclusions agree. (p. 459, p. 460, p. 461, p. 530, p. 666, p. 667)
- If you regress one I(1) series on another and the two are not cointegrated, the regression is spurious. Coefficients do not converge, t-statistics grow like sqrt(T), and R^2 tends to look high. Fixes: add lagged dependent and explanatory variables, difference the data, or first establish cointegration using the special residual-based critical values. (p. 572, p. 574, p. 575, p. 576, p. 606, p. 609)
- Engle-Granger residual cointegration tests give different answers depending on which variable is the dependent one. Johansen's FIML trace and maximum-eigenvalue tests do not depend on ordering and also estimate how many cointegrating relations there are. On the same data the two approaches can disagree: in the Italy-US PPP example, the Phillips-Ouliaris test accepted no cointegration and the Johansen test rejected it. (p. 603, p. 612, p. 615, p. 651, p. 660, p. 662)
- When residuals are serially correlated or heteroskedastic, OLS and GMM inference needs a long-run variance estimate. The Newey-West Bartlett estimator is positive semidefinite by construction. The quadratic-spectral kernel and VAR prewhitening are refinements. The bandwidth choice is still a judgment call. (p. 295, p. 296, p. 297, p. 298, p. 299)
- In the literature the book cites, simple GARCH(1,1) and EGARCH do best at volatility forecasting. Out of sample, parametric models beat nonparametric ones. EGARCH captures the leverage effect, where negative surprises raise volatility more than positive ones. Under fat tails, Gaussian quasi-MLE stays consistent as long as robust sandwich standard errors are used. (p. 677, p. 678, p. 682, p. 686)
- Markov-switching models infer regimes probabilistically. The Hamilton filter and Kim smoother produce filtered and smoothed regime probabilities, and the forecast is a probability-weighted mix of regime forecasts. The usual likelihood-ratio test for the number of regimes is invalid because some parameters are not identified under the null. (p. 706, p. 707, p. 708, p. 709, p. 712)

## Key concepts

### Covariance stationarity and ergodicity

- **Definition:** A process is covariance-stationary when its mean and its autocovariances at every lag do not depend on the date. It is ergodic for the mean when the time average of a single realization converges to the population mean. Absolutely summable autocovariances are a sufficient condition.
- **Intuition:** A single historical path stands in for the ensemble only if dependence dies out quickly enough. A random level drawn once per realization gives a process that is stationary but not ergodic.
- **When to use:** Before reading any sample moment, autocorrelation or backtest average as an estimate of a population quantity.
- **Where:** p. 59, p. 60, p. 61

### Invertibility and fundamental innovations

- **Definition:** An MA process is invertible when the roots of its MA polynomial lie outside the unit circle. The process can then be written as an AR(infinity) in observable past values. Each noninvertible MA has an invertible twin with the same autocovariances.
- **Intuition:** Only the invertible form recovers shocks from current and past data. The other form would require future data.
- **When to use:** When estimating MA or ARMA models or computing forecasts. If an estimate lands in the noninvertible region, flip the roots.
- **Where:** p. 78, p. 79, p. 80, p. 81, p. 82, p. 142

### Wiener-Kolmogorov / linear projection forecasting

- **Definition:** The linear projection minimizes MSE among linear forecasts. For Gaussian processes it equals the conditional expectation. OLS consistently estimates the projection coefficients when the data are stationary and ergodic.
- **Intuition:** Forecasting needs only stable co-movement. It does not require knowing the causal direction.
- **When to use:** For forecasting from lags. Do not read forecasting coefficients as structural effects.
- **Where:** p. 87, p. 88, p. 90, p. 93, p. 116

### Parsimony (Box-Jenkins)

- **Definition:** Prefer low-order ARMA models. Each extra estimated parameter adds estimation error and tends to hurt out-of-sample forecasts.
- **Intuition:** Large 1960s macro models were often out-forecast by small univariate ARMA models.
- **When to use:** For model and lag selection in any forecasting system.
- **Where:** p. 123, p. 124

### Unit root vs trend stationarity

- **Definition:** A trend-stationary series reverts to a fixed deterministic trend, and its forecast MSE is bounded. A unit-root series accumulates shocks permanently: its forecast intercept shifts with each new observation and its forecast MSE grows linearly with the horizon.
- **Intuition:** The question is whether shocks fade or have permanent effects. That changes long-horizon forecasts and risk.
- **When to use:** For long-horizon forecasting, detrending choices, and deciding on mean-reversion assumptions.
- **Where:** p. 449, p. 453, p. 454, p. 455, p. 457

### Dickey-Fuller / ADF / Phillips-Perron tests

- **Definition:** These test rho=1 in an OLS autoregression. Under the null the statistics have nonstandard limits built from Brownian functionals, and the critical values depend on whether a constant and/or trend are included. ADF handles serial correlation by adding lagged differences. PP corrects the statistic with a long-run variance estimate.
- **Intuition:** Under a unit root the estimator converges at rate T and is skewed to the left, so ordinary t tables reject far too often.
- **When to use:** When screening series for stationarity. Choose case 2 or case 4 so that the specification is plausible under both the null and the alternative.
- **Where:** p. 501, p. 515, p. 516, p. 521, p. 528, p. 531, p. 541, p. 543

### Spurious regression

- **Definition:** This is an OLS regression among I(1) variables where no coefficient vector makes the residual stationary. The coefficient estimates stay random as T grows and the test statistics diverge.
- **Intuition:** Two independent random walks will look significantly related in large samples.
- **When to use:** Be suspicious whenever every variable in a regression is I(1) and there is no lagged dependent variable.
- **Where:** p. 558, p. 572, p. 574, p. 575

### Cointegration and error correction

- **Definition:** Each component of the vector is I(1) but some linear combination is I(0). The Granger representation theorem implies an error-correction VAR in which lagged equilibrium errors enter the equations for the differences. A VAR purely in differences is then misspecified.
- **Intuition:** Shocks can move levels permanently while a long-run equilibrium keeps the components tied together, so deviations from it are predictable.
- **When to use:** When modelling related nonstationary series, for example prices and exchange rates, or consumption and income.
- **Where:** p. 585, p. 587, p. 589, p. 594, p. 596

### Superconsistency and corrected inference on cointegrating vectors

- **Definition:** OLS estimates of a cointegrating vector converge at rate T. Their limiting distribution is biased when the errors are correlated with the regressors. Dynamic OLS (leads and lags of differenced regressors) or fully modified OLS, combined with a long-run-variance rescaling of t/F, restores the usual tables.
- **Intuition:** Fast convergence does not make naive standard errors valid.
- **When to use:** When testing hypothesised hedge ratios or long-run elasticities.
- **Where:** p. 601, p. 602, p. 617, p. 622, p. 624, p. 631

### Granger causality

- **Definition:** y fails to Granger-cause x when lags of y do not lower the MSE of forecasting x. In a VAR this is tested as zero coefficients on the lags of y.
- **Intuition:** It measures predictive content only. Forward-looking prices Granger-cause the fundamentals they anticipate, and omitted variables create spurious causality.
- **When to use:** For screening predictors. Do not use it to infer causal direction. Results are sensitive to lag length and nonstationarity.
- **Where:** p. 317, p. 319, p. 320, p. 321, p. 322, p. 568

### Orthogonalized impulse responses and variance decomposition

- **Definition:** Responses to Cholesky-orthogonalized VAR innovations, together with the shares of forecast-error variance they account for.
- **Intuition:** The results depend on how the variables are ordered. They have structural meaning only if the true contemporaneous structure is recursive.
- **When to use:** To summarise VAR dynamics. Report results under alternative orderings and attach standard errors from Monte Carlo or bootstrap draws.
- **Where:** p. 333, p. 336, p. 337, p. 338, p. 342, p. 351

### Kalman filter / state space

- **Definition:** A recursive linear projection of a latent state vector from noisy observations. It also produces the exact Gaussian likelihood through the prediction-error decomposition, and a backward pass gives smoothed estimates.
- **Intuition:** New data revise the state estimate in proportion to the surprise, weighted by relative uncertainty.
- **When to use:** For latent factors, time-varying regression coefficients (for example a drifting beta), measurement error, and exact ARMA likelihoods.
- **Where:** p. 386, p. 393, p. 394, p. 399, p. 408, p. 410, p. 414

### GMM and Hansen's overidentification test

- **Definition:** Choose parameters so that sample orthogonality conditions are close to zero, weighting them by the inverse of their long-run covariance. T times the minimised objective is chi-square with r-a degrees of freedom.
- **Intuition:** Only moment conditions are needed, not a full likelihood. The J test often fails to detect misspecification.
- **When to use:** For Euler-equation and asset-pricing moment tests and for IV problems. Prefer few, strong instruments.
- **Where:** p. 425, p. 427, p. 429, p. 436, p. 440

### Quasi-maximum likelihood

- **Definition:** Maximise a likelihood that may be misspecified, typically a Gaussian one, and use sandwich standard errors D^{-1}SD^{-1}.
- **Intuition:** A Gaussian likelihood still identifies conditional means and variances. Only the standard errors need repair.
- **When to use:** For GARCH and regression with fat-tailed returns.
- **Where:** p. 159, p. 403, p. 444, p. 445, p. 677

### ARCH/GARCH/EGARCH

- **Definition:** Models in which the conditional variance depends on past squared shocks and past variances. EGARCH models log variance with an asymmetric response to the sign of the shock.
- **Intuition:** Volatility clusters. Negative shocks raise volatility more than positive ones (the leverage effect).
- **When to use:** For volatility forecasting, risk sizing, and fat-tailed return models.
- **Where:** p. 672, p. 679, p. 681, p. 682, p. 686

### Markov-switching regimes

- **Definition:** Model parameters depend on an unobserved discrete state that follows a Markov chain. Regime probabilities are filtered and smoothed, and estimation uses ML or EM.
- **Intuition:** This captures recessions or crises that recur at random times, and it lets forecasts account for a possible change of regime.
- **When to use:** For regime detection in growth, rates or returns. Choose the number of regimes without relying on a naive LR test.
- **Where:** p. 691, p. 704, p. 706, p. 709, p. 712

### Long-memory / fractional integration

- **Definition:** In (1-L)^d y = psi(L) e, the MA weights decay hyperbolically. The process is stationary for d<1/2.
- **Intuition:** Persistence lies between I(0) and I(1).
- **When to use:** When autocorrelations of a series, for example volatility, die out very slowly.
- **Where:** p. 462, p. 463

### Spectral analysis

- **Definition:** Decomposes variance by frequency. The raw periodogram is inconsistent and needs kernel smoothing. Differencing filters remove low frequencies and amplify high ones.
- **Intuition:** No sample of length T carries information about cycles longer than T.
- **When to use:** For cycle and seasonality detection and for long-run variance at frequency zero.
- **Where:** p. 166, p. 170, p. 178, p. 181, p. 185

## Formulas

### AR(1) s-step forecast

$$
\hat Y_{t+s|t}=\mu+\phi^{s}(Y_t-\mu),\quad MSE=\sigma^2\sum_{j=0}^{s-1}\phi^{2j}
$$

- $\mu$: unconditional mean c/(1-\phi)
- $\phi$: AR coefficient, |\phi|<1
- $s$: forecast horizon
- $\sigma^2$: innovation variance
- **Use:** Mean-reversion forecasts decay geometrically back to the mean.
- **Where:** p. 94

### Augmented Dickey-Fuller regression

$$
y_t=\zeta_1\Delta y_{t-1}+\dots+\zeta_{p-1}\Delta y_{t-p+1}+\alpha+\rho y_{t-1}+\delta t+\varepsilon_t
$$

- $\rho$: sum of AR coefficients; unit root null \rho=1
- $\zeta_j$: coefficients on lagged differences (asymptotically Gaussian)
- $\alpha$: constant
- $\delta$: trend coefficient (case 4 only)
- $\varepsilon_t$: i.i.d. innovation
- **Use:** Unit-root test: compare t=(\hat\rho-1)/\hat\sigma_{\hat\rho} with Dickey-Fuller tables, not with Student t.
- **Where:** p. 531, p. 537, p. 543

### ADF rho statistic

$$
Z_{DF}=\frac{T(\hat\rho_T-1)}{1-\hat\zeta_1-\dots-\hat\zeta_{p-1}}
$$

- $T$: sample size
- $\hat\rho_T$: OLS coefficient on y_{t-1}
- $\hat\zeta_j$: OLS coefficients on lagged differences
- **Use:** Coefficient-based unit-root test; compare with Table B.5.
- **Where:** p. 536, p. 543

### Phillips-Perron corrected statistics

$$
Z_\rho=T(\hat\rho-1)-\tfrac12\frac{T^2\hat\sigma^2_{\hat\rho}}{s_T^2}(\hat\lambda^2-\hat\gamma_0),\quad Z_t=\Big(\frac{\hat\gamma_0}{\hat\lambda^2}\Big)^{1/2}t_T-\tfrac12(\hat\lambda^2-\hat\gamma_0)\frac{T\hat\sigma_{\hat\rho}}{s_T\hat\lambda}
$$

- $\hat\sigma_{\hat\rho}$: OLS standard error of \hat\rho
- $s_T^2$: OLS residual variance with divisor T-k
- $\hat\gamma_0$: residual variance with divisor T
- $\hat\lambda^2$: Newey-West long-run variance of residuals
- $t_T$: OLS t statistic for \rho=1
- **Use:** Unit-root test that is robust to serial correlation and heteroskedasticity.
- **Where:** p. 523, p. 524, p. 528

### Newey-West long-run variance

$$
\hat S=\hat\Gamma_0+\sum_{v=1}^{q}\Big(1-\frac{v}{q+1}\Big)(\hat\Gamma_v+\hat\Gamma_v'),\quad \hat\Gamma_v=\frac1T\sum_{t=v+1}^{T}h_th_{t-v}'
$$

- $q$: lag truncation; q\to\infty with q/T^{1/4}\to0
- $h_t$: moment or score vector, e.g. x_t\hat u_t
- $\hat\Gamma_v$: sample autocovariance at lag v
- **Use:** HAC standard errors for regressions, GMM and Sharpe-type estimates under autocorrelation.
- **Where:** p. 295, p. 296, p. 428

### HAC OLS covariance

$$
\widehat{Var}(b)=(X'X)^{-1}\Big\{\sum\hat u_t^2x_tx_t'+\sum_{v=1}^{q}\Big[1-\tfrac{v}{q+1}\Big]\sum_{t=v+1}^{T}(x_t\hat u_t\hat u_{t-v}x_{t-v}'+x_{t-v}\hat u_{t-v}\hat u_tx_t')\Big\}(X'X)^{-1}
$$

- $X$: T x k regressor matrix
- $\hat u_t$: OLS residuals
- $x_t$: regressor vector at t
- $q$: bandwidth
- **Use:** Robust inference on regression coefficients. With q=0 it reduces to White's estimator.
- **Where:** p. 233, p. 296, p. 432

### VAR lag-length likelihood ratio test (Sims correction)

$$
(T-k)\{\log|\hat\Omega_0|-\log|\hat\Omega_1|\}\sim\chi^2(n^2(p_1-p_0))
$$

- $\hat\Omega_0,\hat\Omega_1$: residual covariance matrices with p_0 and p_1 lags
- $k$: 1+np_1 parameters per equation
- $n$: number of variables
- **Use:** Choosing VAR lag length. The correction rejects less often in small samples.
- **Where:** p. 310, p. 311, p. 312

### Granger causality F test

$$
S_1=\frac{(RSS_0-RSS_1)/p}{RSS_1/(T-2p-1)}
$$

- $RSS_0$: residual sum of squares from the own-lags-only regression
- $RSS_1$: RSS after adding p lags of y
- $p$: lag length
- **Use:** Tests whether y helps forecast x. Valid only asymptotically, and not standard in levels when unit roots are present.
- **Where:** p. 318, p. 319, p. 568

### Kalman filter recursion

$$
\hat\xi_{t+1|t}=F\hat\xi_{t|t-1}+K_t(y_t-A'x_t-H'\hat\xi_{t|t-1}),\ K_t=FP_{t|t-1}H(H'P_{t|t-1}H+R)^{-1},\ P_{t+1|t}=F[P_{t|t-1}-P_{t|t-1}H(H'P_{t|t-1}H+R)^{-1}H'P_{t|t-1}]F'+Q
$$

- $\xi_t$: latent state vector
- $F$: state transition matrix
- $H,A$: observation loadings on state and exogenous x_t
- $Q,R$: state and observation noise covariances
- $P$: state MSE matrix
- $K_t$: Kalman gain
- **Use:** Latent-state tracking, time-varying betas, and exact Gaussian likelihood.
- **Where:** p. 393, p. 394, p. 399

### GARCH(r,m) conditional variance

$$
h_t=\kappa+\sum_{i=1}^{r}\delta_ih_{t-i}+\sum_{j=1}^{m}\alpha_ju_{t-j}^2,\quad E u_t^2=\frac{\kappa}{1-\sum(\delta_i+\alpha_j)}
$$

- $h_t$: conditional variance of u_t
- $\kappa$: constant > 0
- $\delta_i$: weights on lagged variance
- $\alpha_j$: weights on lagged squared shocks
- **Use:** Volatility forecasting. When the coefficients sum to 1 the model is IGARCH, with infinite unconditional variance.
- **Where:** p. 679, p. 680, p. 681

### EGARCH

$$
\log h_t=\kappa+\sum_{i=1}^{r}\delta_i\log h_{t-i}+\sum_{j=1}^{m}\alpha_j\{|v_{t-j}|-E|v_{t-j}|+\aleph v_{t-j}\}
$$

- $v_t$: standardized shock u_t/\sqrt{h_t}
- $\aleph$: asymmetry; \aleph<0 is the leverage effect
- $\delta_i,\alpha_j$: persistence and shock weights
- **Use:** Asymmetric volatility. Positivity holds without parameter restrictions.
- **Where:** p. 682

### Johansen trace statistic

$$
2(\mathcal L_A-\mathcal L_0)=-T\sum_{i=h+1}^{n}\log(1-\hat\lambda_i)
$$

- $\hat\lambda_i$: ordered eigenvalues of \hat\Sigma_{VV}^{-1}\hat\Sigma_{VU}\hat\Sigma_{UU}^{-1}\hat\Sigma_{UV} (squared canonical correlations of residualized \Delta y_t and y_{t-1})
- $h$: number of cointegrating relations under the null
- $n$: number of variables
- **Use:** Order-invariant test of the cointegration rank. Use Table B.10 critical values.
- **Where:** p. 651, p. 659, p. 660

### Hamilton regime filter

$$
\hat\xi_{t|t}=\frac{\hat\xi_{t|t-1}\odot\eta_t}{1'(\hat\xi_{t|t-1}\odot\eta_t)},\quad \hat\xi_{t+1|t}=P\hat\xi_{t|t},\quad \mathcal L=\sum_t\log 1'(\hat\xi_{t|t-1}\odot\eta_t)
$$

- $\hat\xi_{t|t}$: vector of filtered regime probabilities
- $\eta_t$: vector of regime-conditional densities of y_t
- $P$: transition matrix (columns sum to 1)
- $\odot$: element-wise product
- **Use:** Real-time regime probabilities and the likelihood for Markov-switching models.
- **Where:** p. 706, p. 707

### Kim smoother

$$
\hat\xi_{t|T}=\hat\xi_{t|t}\odot\{P'[\hat\xi_{t+1|T}(\div)\hat\xi_{t+1|t}]\}
$$

- $\hat\xi_{t|T}$: smoothed regime probabilities using the full sample
- $(\div)$: element-wise division
- **Use:** Ex post regime dating. It uses future data, so it is not usable in real time.
- **Where:** p. 708

### Variance-ratio statistic

$$
\hat h(s)=\frac1T\sum_t(y_{t+s}-y_t-\hat\alpha s)^2,\quad \lim_{s\to\infty}s^{-1}J(s)=\sigma^2[\psi(1)]^2
$$

- $s$: horizon
- $\hat\alpha$: mean first difference (drift)
- $J(s)$: variance of s-period change
- $\psi(1)$: permanent effect of a shock
- **Use:** Measures persistence and tests the random walk (Cochrane; Lo-MacKinlay). Unreliable unless s is much smaller than T.
- **Where:** p. 545, p. 546

## Strategies

_None identified._

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 0.72 | coefficient on lagged log real money holdings | Goldfeld (1973) U.S. money demand equation, quoted as an estimate | backtest | p. 15 |
| 0.68 | implied long-run income elasticity of money demand, 0.19/(1-0.72) | Goldfeld money demand illustration | argument | p. 21 |
| 1.31 | permanent effect of a one-unit shock, psi(1) | ARIMA(4,1,0) for 100 x log U.S. real GNP, 1952:II-1984:IV | backtest | p. 458 |
| -0.51 | Dickey-Fuller T(rho-1), case 1 (5% critical value -7.9) | U.S. 3-month T-bill rate, quarterly 1947:II-1989:I, T=168; unit root not rejected | backtest | p. 503 |
| -5.56 | DF T(rho-1), case 2 (5% critical value -13.8) | same T-bill data with a constant; unit root not rejected | backtest | p. 508 |
| -6.03 | Phillips-Perron Z_rho, case 2 (critical value -13.8) | T-bill rate, Newey-West q=4; unit root accepted | backtest | p. 526 |
| -2.60 | ADF t statistic, case 4 (5% critical value -3.44) | log U.S. GNP, AR with 4 lagged differences, T=164; unit root accepted | backtest | p. 544 |
| 0.68 | probability that chi^2(1)<1, so OLS rho is below 1 in about two-thirds of random-walk samples | case 1 Dickey-Fuller limiting distribution | argument | p. 502 |
| 0.6 | threshold the AR estimate falls below in 10% of samples when the true phi=1 | T=25, constant included (Table B.5) | projection | p. 231 |
| 1,000 | sample size in a Monte Carlo where a nominal 5% PP test rejected a true unit root in virtually every sample | Schwert (1989), MA root theta=-0.8 | projection | p. 530 |
| 20% | rate of spurious Granger causality from an independent random walk when the 5% chi-square value is wrongly used | Ohanian (1988) Monte Carlo, VAR in levels | projection | p. 568 |
| -27.9 | 5% critical value of (T-1)(rho-1) for residual cointegration test with three regressors | Table B.8, T=500 Monte Carlo | projection | p. 609 |
| -7.54 | Phillips Z_rho on PPP cointegrating residuals (5% case 3 value -27.1) | US/Italy prices and lira exchange rate, monthly 1973:1-1989:10, T=202; no cointegration not rejected | backtest | p. 612 |
| 25% | share of an unexpected real-exchange-rate rise still present in the forecast 3 years ahead | AR(13) for the US-Italy real exchange rate | backtest | p. 600 |
| -4.28 | Phillips Z_t on consumption-income residuals (5% case 3 value -3.42) | U.S. quarterly 1947:I-1989:III, q=6; no cointegration rejected | backtest | p. 614 |
| -0.48 | corrected t statistic for cointegrating vector (1,-1) in dynamic OLS | U.S. consumption and income, 1948:II-1988:III, T=162; null accepted | backtest | p. 625 |
| 38.85 | Johansen trace statistic, h=0 vs h=3 (5% value 29.5) | US price, lira rate, Italian price, 1974:2-1989:10, T=189, 12 lags; no cointegration rejected | backtest | p. 662 |
| 13.92 | LR statistic testing cointegrating vector (1,-1,-1) (5% chi^2(2) value 5.99) | Johansen PPP test; strong-form PPP rejected | backtest | p. 664 |
| 1.16 | mean quarterly GNP growth in expansion regime, mu_1 (s.e. 0.07) | Hamilton (1989) Markov-switching AR(4) for U.S. real GNP growth | backtest | p. 712 |
| -0.36 | mean quarterly GNP growth in contraction regime, mu_2 (s.e. 0.26) | same Markov-switching model | backtest | p. 712 |
| 0.90 | expansion persistence p_11 (expected duration about 10 quarters) | same Markov-switching model | backtest | p. 712 |
| 0.75 | contraction persistence p_22 (expected duration about 4 quarters) | same Markov-switching model | backtest | p. 712 |
| 0.20 | recommended prior tightness gamma on own first lag (paired with w=0.5) | Litterman/Doan Bayesian VAR prior | argument | p. 375, p. 376 |
| 0.97 | eigenvalue-modulus threshold above which VAR prewhitening estimates should be shrunk | Andrews-Monahan (1992) prewhitened HAC estimator | argument | p. 299 |
| 3.7 | upper bound (times true value) for a raw periodogram ordinate with 95% probability; lower bound 0.025 | chi^2(2) sampling distribution of periodogram | argument | p. 178 |
| -3.41 | 5% asymptotic critical value of DF/PP t test, case 4 (constant and trend) | Table B.6 (Fuller 1976) | projection | p. 777 |
| -2.86 | 5% asymptotic critical value of DF/PP t test, case 2 (constant only) | Table B.6 | projection | p. 777 |

## Limitations

- Whether a series contains a unit root, or whether shocks are permanent, cannot be tested for general processes in finite samples. Power against roots near one is essentially nil. (p. 459, p. 460, p. 461)
- PP tests over-reject a true unit root when the MA root is near -1. Low-order ADF tests tend to accept a false unit root when rho is slightly below 1. (p. 530)
- Theory gives no practical rule for the Newey-West bandwidth or for ADF lag length. Monte Carlo studies offer no simple guidance, and results are sensitive to the choice. (p. 181, p. 527, p. 544)
- Residual-based cointegration tests change with the choice of dependent variable. Different cointegration tests can reach opposite conclusions on the same data. (p. 603, p. 615, p. 662)
- Inference on cointegrating vectors is valid only if cointegration actually holds. Otherwise the regression is spurious and the corrected tests are invalid. (p. 626)
- Granger causality measures forecastability, not causation. It can run opposite to true causation when prices are forward-looking, and omitted variables can produce it spuriously. (p. 321, p. 322)
- VAR impulse responses depend on the variable ordering. Their standard errors are often disappointingly large, and convincing identifying assumptions are rare. (p. 336, p. 349, p. 353)
- Hansen's J test can easily miss misspecification. Weak instruments give very poor GMM/IV estimates. (p. 267, p. 429, p. 440)
- If moments shift or the future differs from the past, OLS-based forecasts may be poor. Structural analysis may then do better. (p. 90)
- Numerical ML (Newton, DFP, EM) finds only local maxima and can fail when the likelihood is not concave. Mixture likelihoods are unbounded as a component variance goes to zero. (p. 151, p. 156, p. 703)
- Likelihood-ratio tests for the number of Markov regimes do not follow standard distributions because parameters are unidentified under the null. (p. 712)
- The Kim smoother uses future data, so smoothed regime probabilities give look-ahead bias if used as historical signals. (p. 708)
- Gaussian-based standard errors are wrong under fat tails, and the ARCH(1) fourth moment fails to exist for large alpha_1. Use robust sandwich errors. (p. 674, p. 677)
- OLS autoregressive estimates are biased downward in small samples, and the bias worsens as phi nears 1. (p. 231)
- The Litterman prior is ill-suited to series expected to be white noise (such as returns), to seasonal data, and to cointegrated systems. (p. 376)

## Quotes

> "A regression is spurious only when the residual u_t is nonstationary for all possible values of the coefficient vector." (p. 575)

> "the goal of unit root tests is to find a parsimonious representation that gives a reasonable approximation to the true process" (p. 530)

> "there is no information in a sample of size T about cycles with period greater than T" (p. 460)

## Glossary

- **I(d)**: A series that must be differenced d times to become stationary.
- **ARIMA(p,d,q)**: An ARMA(p,q) model fitted to the d-th difference of a series.
- **Fundamental innovation**: The one-step linear forecast error given current and past data. It is the Wold or invertible-form shock.
- **Wold decomposition**: Any covariance-stationary process equals an MA(infinity) in its fundamental innovations plus a linearly deterministic part.
- **Long-run variance**: The sum of all autocovariances, equal to 2*pi times the spectrum at frequency zero. It governs the variance of the sample mean.
- **Superconsistency**: Convergence faster than sqrt(T), for example rate T for unit-root or cointegrating coefficients.
- **Beveridge-Nelson decomposition**: Splits an I(1) series into a random walk plus a stationary component.
- **Error-correction model**: A VAR in differences that includes lagged deviations from the cointegrating (equilibrium) relations.
- **Trace test**: Johansen LR test of h cointegrating relations against n.
- **Partial autocorrelation**: The last coefficient in a projection on m lags. It is zero beyond lag p for an AR(p).
- **Quasi-MLE**: Maximising a possibly misspecified likelihood and using sandwich standard errors.
- **Leverage effect**: Negative return shocks raising volatility more than positive shocks of the same size.
- **IGARCH**: GARCH whose persistence coefficients sum to one. Its unconditional variance is infinite.
- **Ergodic Markov chain**: An irreducible chain with a single unit eigenvalue. State probabilities converge to stationary values whatever the starting state.
- **Minnesota/Litterman prior**: A Bayesian VAR prior centred on a random walk for each variable, with tighter shrinkage on longer lags and on other variables' lags.
- **Dynamic OLS**: A cointegrating regression augmented with leads and lags of the differenced regressors to remove endogeneity bias.
- **Fully modified OLS**: The Phillips-Hansen correction of a cointegrating regression using long-run covariance estimates.
- **Periodogram**: The raw sample spectrum. It is unbiased but inconsistent without smoothing.
