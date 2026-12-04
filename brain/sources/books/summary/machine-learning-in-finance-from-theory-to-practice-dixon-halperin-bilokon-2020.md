---
id: book-machine-learning-in-finance-from-theory-to-practice-dixon-halperin-bilokon-2020
title: "Machine Learning in Finance: From Theory to Practice"
authors: "Matthew F. Dixon, Igor Halperin, Paul Bilokon"
year: "2020"
topics: ["machine-learning", "new:reinforcement-learning", "time-series", "portfolio-construction", "options", "factor-investing", "cross-validation", "market-microstructure"]
source: {"pdf": "machine-learning-in-finance-from-theory-to-practice-dixon-halperin-bilokon-2020.pdf", "sha256": "4b30d3bc2fbf3fc275dbb4efa2862e7dda905aaa7a470b16633c6e5c8dce0ca2", "pages": 565}
distilled: {"date": "2026-12-04", "input_sha256": "df68c894663eddd059e0df47c03a80ae4d1f9908808a664a83b6df49f384f91a", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 17, "cost_usd": 5.9443, "input_tokens": 747654, "output_tokens": 210673, "seconds": 1314.1979999999999}
---

# Machine Learning in Finance: From Theory to Practice

Matthew F. Dixon, Igor Halperin, Paul Bilokon, 2020

## TL;DR

- The book treats ML as a non-linear, non-parametric extension of econometrics that assumes no data-generating process. Models are judged on out-of-sample error and the bias-variance tradeoff, not on t-stats or p-values. Regularization (L1/L2, dropout) chosen by cross-validation does the model selection. For time series this must be walk-forward cross-validation with no look-ahead. (p. 39, p. 40, p. 44, p. 234, p. 235)
- Simple networks reduce to familiar models: one with no hidden layer is linear or logistic regression, and a linear RNN is an AR(p) with geometrically decaying lags. So Box-Jenkins tools still apply: ADF for stationarity, PACF for sequence length, Ljung-Box on residuals. Plain RNNs need stationary data. GRUs and LSTMs adapt their memory and suit non-stationary series. (p. 38, p. 264, p. 266, p. 277, p. 293)
- Feedforward networks can be read like regressions through closed-form input sensitivities (the Jacobian) and interaction terms (the Hessian). On simulated linear data this recovers OLS coefficients. Use smooth activations such as tanh: with ReLU the sensitivity variance does not converge and interactions cannot be identified. (p. 191, p. 192, p. 197, p. 198, p. 199)
- Trading, hedging and wealth management are posed as MDPs solved by batch (off-policy) RL on historical data, for example Fitted Q Iteration with linear basis functions. QLBS is a discrete-time, data-driven version of Black-Scholes: the price is minus the optimal Q-function and the hedge is the argmax action. It recovers BSM as Δt→0 and λ→0. (p. 347, p. 348, p. 386, p. 387, p. 391)
- G-learning is entropy-regularized, probabilistic Q-learning. With a quadratic (Markowitz-type) reward and no market impact it gives Gaussian policies whose mean is linear in the state: a probabilistic LQR that is semi-analytic and scales to around 100 assets. The same machinery covers multi-period portfolios and goal-based retirement plans with contributions. (p. 412, p. 418, p. 427, p. 430, p. 431)
- Inverse RL recovers rewards from observed actions. Uses include an implied risk-aversion term structure for option hedgers, investor preferences (GIRL), clustering trading strategies, and market dynamics driven by a collective agent. Finite-sample noise can look like heterogeneity between agents, so check significance by Monte Carlo. (p. 470, p. 474, p. 515, p. 518, p. 521)

## Key concepts

### Algorithmic vs statistical modeling

- **Definition:** Supervised ML estimates an input-output map without positing how the data were generated. Model selection is automated through regularization and ensembles, aiming at out-of-sample accuracy.
- **Intuition:** Swap inference on a model you assume is true for a predictive map whose complexity is tuned by validation.
- **When to use:** High-dimensional, non-linear predictors where specification tests and asymptotics are unreliable.
- **Where:** p. 39, p. 40, p. 52, p. 63

### Bias-variance tradeoff and MSE decomposition

- **Definition:** An estimator's MSE equals its variance plus squared bias. Richer models lower bias but raise variance, and the VC bound formalizes the gap between training and test error.
- **Intuition:** Minimizing error out of sample can mean accepting some bias.
- **When to use:** Choosing network width, depth, penalty strength and lag length.
- **Where:** p. 78, p. 144

### Bayesian model averaging and evidence

- **Definition:** Weight models by posterior model probability, which is proportional to prior times marginal likelihood. Bayes factors compare models directly, and the models need not be nested.
- **Intuition:** The evidence has a built-in Occam's razor: it penalizes both models that are too simple and models that are too flexible.
- **When to use:** Many competing specifications fit equally well (the Rashomon effect).
- **Where:** p. 86, p. 89, p. 92, p. 93

### Gaussian process surrogate pricing

- **Definition:** Kernel regression that puts a prior on functions. It is fitted offline to a pricing model's outputs, then gives fast prices, Greeks via analytic derivatives, and uncertainty bands.
- **Intuition:** Learn an expensive pricer once and interpolate it, with error bars that widen away from the training data.
- **When to use:** Real-time risk such as CVA, the MtM cube or Greeks for portfolios priced with Heston or Monte Carlo models.
- **Where:** p. 115, p. 117, p. 121, p. 124

### Neural network sensitivities

- **Definition:** The Jacobian of the fitted output, W2·D(I1)·W1 for one hidden layer, read like regression coefficients. Off-diagonal Hessian elements measure pairwise interactions.
- **Intuition:** A white-box ranking of factors that collapses to OLS betas when the data are linear.
- **When to use:** Interpreting deep factor models and validating them against a linear control experiment.
- **Where:** p. 191, p. 192, p. 197

### RNN as non-linear autoregression

- **Definition:** An Elman RNN with time-invariant weights. In the linear case it equals AR(p) with lag weights φx·φz^(i-1). Its PACF cuts off after the sequence length, and it is stable when |σ|≤1 (tanh qualifies).
- **Intuition:** Box-Jenkins identification and diagnostics carry over to neural sequence models.
- **When to use:** Stationary series. For non-stationary ones (an ADF null that is not rejected) use GRU or LSTM.
- **Where:** p. 263, p. 264, p. 266

### Walk-forward (time series) cross-validation

- **Definition:** Train on a fixed or expanding window, then predict the next out-of-sample block, preserving time order.
- **Intuition:** Never let future data into training.
- **When to use:** Tuning hyperparameters on any autocorrelated financial data.
- **Where:** p. 234, p. 235

### Bellman optimality and Q-learning

- **Definition:** The optimal action value equals the expected reward plus γ times the maximum of the next-step Q. Q-learning approximates this off-policy by stochastic approximation.
- **Intuition:** Learn long-run action values from transitions without a model of the environment.
- **When to use:** Sequential decisions where actions affect future states, such as market impact or inventory.
- **Where:** p. 317, p. 334, p. 338

### Fitted Q Iteration (batch RL)

- **Definition:** Regress the target r + γ max Q_{t+1} on basis functions of (s,a) across N historical trajectories, backward in time.
- **Intuition:** Turn an RL problem into a sequence of least-squares regressions on logged data.
- **When to use:** Offline learning from historical or simulated paths when online exploration is impossible.
- **Where:** p. 347, p. 348, p. 390

### Overestimation bias

- **Definition:** Using the same noisy data both to choose and to evaluate the max action inflates Q estimates. The remedies are Double Q-learning or an analytic argmax.
- **Intuition:** The max of noisy estimates is biased upward.
- **When to use:** Any sample-based Q-learning, especially in batch mode.
- **Where:** p. 348, p. 349, p. 391

### QLBS

- **Definition:** A discrete-time, distribution-free option model. The seller maximizes the negative hedge-portfolio value minus a λ-weighted variance penalty, and solves the problem with DP or FQI.
- **Intuition:** Pricing and hedging become one risk-sensitive RL problem in which mis-hedging risk has a price.
- **When to use:** Option pricing and hedging at finite rebalancing frequency, without a price model, or from suboptimal hedge data.
- **Where:** p. 369, p. 377, p. 382, p. 386

### G-learning / entropy-regularized RL

- **Definition:** Maximize reward minus (1/β) times the KL divergence to a prior policy. The optimal policy is π0·exp(β(G−F)), and a soft Bellman equation links G and F.
- **Intuition:** A probabilistic policy that tolerates noise. β sets rationality: β→∞ gives Q-learning and β→0 keeps the prior.
- **When to use:** High-dimensional, noisy portfolio problems and settings that need a likelihood for inverse RL.
- **Where:** p. 409, p. 410, p. 412

### Maximum entropy inverse RL

- **Definition:** Fit reward parameters so that a Boltzmann policy maximizes the likelihood of observed state-action data.
- **Intuition:** Infer what an agent optimizes from what it does, while allowing occasional sub-optimal actions.
- **When to use:** Inferring investor or trader preferences, implied risk aversion, or market-wide rewards.
- **Where:** p. 448, p. 457, p. 458

### GAIL / adversarial imitation

- **Definition:** Match the learner's occupancy measure to the expert's under a divergence (JS, f-divergence, Wasserstein) using a discriminator. AIRL also recovers the advantage and reward.
- **Intuition:** A generator policy tries to fool a classifier that separates expert actions from learner actions.
- **When to use:** Imitating strategies without hand-designed rewards. RS-GAIL adds a CVaR constraint.
- **Where:** p. 484, p. 486, p. 491, p. 499

### T-REX

- **Definition:** Learn a reward whose cumulative returns rank demonstrations correctly, through a pairwise softmax cross-entropy loss, then optimize a policy with RL.
- **Intuition:** Learning intent from rankings lets the agent extrapolate beyond imperfect teachers.
- **When to use:** Demonstrations are sub-optimal or include failures (bankruptcy paths).
- **Where:** p. 508, p. 512

### QED market model

- **Definition:** Stock dynamics with capital inflows and their price impact. This gives a cubic drift (a quartic potential), so default appears as a barrier-hopping instanton.
- **Intuition:** Non-linear drift, not diffusion, governs behaviour at very small and very large prices.
- **When to use:** Modeling equity and CDS jointly, and long-horizon return and default risk.
- **Where:** p. 540, p. 541, p. 544, p. 545

## Formulas

### Outperformance label for ML momentum classifier

$$
G_t=\begin{cases}1 & \frac1N\sum_i r^i_{t+h,t}-\tilde r_{t+h,t}\ge\epsilon\\0 & \frac1N\sum_i r^i_{t+h,t}-\tilde r_{t+h,t}<0\end{cases}
$$

- $r^i_{t+h,t}$: return of stock i from t to t+h
- $\tilde r_{t+h,t}$: index return over the same span
- $\epsilon$: target excess return
- $N$: number of stocks in the portfolio
- $h$: horizon (5 days)
- **Use:** Binary target for deciding whether to hold the equal-weight portfolio or the index.
- **Where:** p. 53

### MSE decomposition

$$
\mathrm{MSE}=\mathrm{tr}\,\mathrm{Var}[\hat\theta]+\|\mathrm{bias}(\hat\theta,\theta)\|_2^2
$$

- $\hat\theta$: estimator
- $\theta$: true parameter
- **Use:** Bias-variance tradeoff.
- **Where:** p. 78

### VC generalization bound

$$
R[\hat F]\le R_{emp}(\hat F)+\sqrt{\frac{h(\ln(2N/h)+1)-\ln(\eta/4)}{N}}
$$

- $R$: expected risk
- $R_{emp}$: empirical (training) risk
- $h$: VC dimension
- $N$: sample size
- $\eta$: the bound holds with probability 1-η
- **Use:** Bounds out-of-sample error. Valid only for i.i.d. data.
- **Where:** p. 144, p. 145

### Bayesian linear regression posterior (ridge equivalence)

$$
\Sigma'=(\Sigma^{-1}+\sigma_n^{-2}XX^T)^{-1},\quad \mu'=\Sigma'(\Sigma^{-1}\mu+\sigma_n^{-2}y^TX)
$$

- $\mu,\Sigma$: prior mean and covariance of weights
- $\sigma_n^2$: noise variance
- $X,y$: design matrix and targets
- **Use:** The posterior mean is the MAP estimate. With a zero-mean Gaussian prior it equals ridge regression.
- **Where:** p. 108, p. 111

### GP predictive distribution

$$
\mathbb E[f_*]=K_{X_*,X}[K_{X,X}+\sigma_n^2I]^{-1}Y,\quad \mathrm{var}=K_{X_*,X_*}-K_{X_*,X}[K_{X,X}+\sigma_n^2I]^{-1}K_{X,X_*}
$$

- $K$: kernel (covariance) matrices between training X and test X_*
- $\sigma_n^2$: noise variance
- $Y$: training outputs
- **Use:** Surrogate pricing with uncertainty. Greeks follow by differentiating the kernel.
- **Where:** p. 117, p. 124

### Network Jacobian sensitivity

$$
\partial_X\hat Y=W^{(L)}D(I^{(L-1)})W^{(L-1)}\cdots D(I^{(1)})W^{(1)},\quad D_{ii}=\sigma'(I_i)
$$

- $W^{(\ell)}$: layer weights
- $I^{(\ell)}$: pre-activation of layer ℓ
- $\sigma'$: activation derivative
- **Use:** Factor importance and interpretability of deep factor models.
- **Where:** p. 191, p. 192

### AIC for ARMA order selection

$$
AIC=\ln(\hat\sigma^2)+\frac{2k}{T}
$$

- $\hat\sigma^2$: residual sum of squares divided by T
- $k$: p+q+1 parameters
- $T$: number of observations
- **Use:** Choose the minimum AIC after maximum likelihood fitting.
- **Where:** p. 228, p. 229

### Ljung-Box statistic

$$
Q(m)=T(T+2)\sum_{l=1}^m\frac{\hat\rho_l^2}{T-l}
$$

- $\hat\rho_l$: residual autocorrelation at lag l
- $m$: maximum lag
- $T$: sample size
- **Use:** Residual whiteness test, χ² with m−p degrees of freedom for AR(p).
- **Where:** p. 229, p. 230

### GARCH(1,1) forecast and half-life

$$
\hat\sigma^2_{t+l}=\sigma^2+(\alpha_1+\beta_1)^l(\sigma_t^2-\sigma^2),\quad K=\frac{\ln 0.5}{\ln(\alpha_1+\beta_1)}
$$

- $\sigma^2$: unconditional variance α0/(1−α1−β1)
- $\alpha_1,\beta_1$: ARCH and GARCH coefficients
- $K$: half-life in steps
- **Use:** Volatility forecasting and mean-reversion speed.
- **Where:** p. 224, p. 225

### Single-period optimal risky allocation

$$
u_t^*=\frac{\mathbb E[\phi_t|S_t]}{2\lambda\mathrm{Var}[\phi_t|S_t]}
$$

- $u_t$: fraction of wealth in the risky asset
- $\phi_t$: risky asset return
- $\lambda$: risk aversion
- **Use:** Closed-form benchmark for the reward u φ − λu²Var. Used to validate LSPI.
- **Where:** p. 51, p. 354

### Bellman optimality equation

$$
Q_t^*(s,a)=\mathbb E_t\left[R_t(s,a,s')+\gamma\max_{a'}Q_{t+1}^*(s',a')\right]
$$

- $Q^*$: optimal action-value function
- $R_t$: one-step reward
- $\gamma$: discount factor
- **Use:** Foundation of DP and Q-learning.
- **Where:** p. 317

### Q-learning update

$$
Q(s,a)\leftarrow Q(s,a)+\alpha\left[R_t+\gamma\max_{a'}Q(s',a')-Q(s,a)\right]
$$

- $\alpha$: learning rate; Robbins-Monro conditions Σα=∞, Σα²<∞
- $s,a,s'$: state, action, next state
- **Use:** Off-policy temporal difference learning.
- **Where:** p. 334, p. 335, p. 338

### QLBS optimal hedge

$$
a_t^*(X_t)=\frac{\mathbb E_t\left[\Delta\hat S_t\hat\Pi_{t+1}+\frac{1}{2\gamma\lambda}\Delta S_t\right]}{\mathbb E_t[(\Delta\hat S_t)^2]}
$$

- $\Delta S_t$: S_{t+1} − e^{rΔt}S_t
- $\hat\Pi_{t+1},\Delta\hat S_t$: demeaned hedge-portfolio value and stock change
- $\lambda$: risk aversion
- $\gamma$: discount e^{−rΔt}
- **Use:** Hedge ratio. With μ=r or λ→∞ it becomes the local risk-minimizing delta, and tends to the BS delta as Δt→0.
- **Where:** p. 385

### QLBS ask price

$$
C_t^{(QLBS)}(S_t,ask)=-Q_t(S_t,a_t^*)
$$

- $Q_t$: optimal action-value function
- $a_t^*$: optimal hedge
- **Use:** Risk-adjusted option price.
- **Where:** p. 386

### G-learning optimal policy

$$
\pi(a|s)=\pi_0(a|s)e^{\beta(G_t(s,a)-F_t(s))},\quad F_t=\frac1\beta\log\sum_a\pi_0e^{\beta G_t}
$$

- $\pi_0$: prior (reference) policy
- $G_t$: entropy-regularized action-value
- $F_t$: free energy (soft value)
- $\beta$: inverse temperature
- **Use:** Stochastic policies for portfolio and wealth management.
- **Where:** p. 410

### Gaussian G-learning policy update (LQR case)

$$
\tilde\Sigma_p^{-1}=\Sigma_p^{-1}-2\beta Q^{(uu)},\ \tilde u=\tilde\Sigma_p(\Sigma_p^{-1}\bar u+\beta Q^{(u)}),\ \tilde v=\tilde\Sigma_p(\Sigma_p^{-1}\bar v+\beta Q^{(ux)})
$$

- $\bar u,\bar v,\Sigma_p$: prior policy mean intercept, slope, covariance
- $Q^{(\cdot)}$: coefficients of the quadratic G-function
- $\tilde u+\tilde vx$: optimal trade mean, linear in positions x
- **Use:** Semi-analytic multi-period portfolio optimization.
- **Where:** p. 418, p. 430

### QED / quartic-potential stock dynamics

$$
dX_t=\kappa X_t\left(\frac{\theta}{\kappa}-X_t-\frac{g}{\kappa}X_t^2\right)dt+\sigma X_t\,dW_t,\ g=\mu\lambda,\ \kappa=\mu\phi-\lambda,\ \theta=r_f-c+\phi
$$

- $X_t$: rescaled market cap
- $\mu$: market impact
- $\phi,\lambda$: linear and quadratic capital inflow coefficients
- $c$: dividend rate
- $r_f$: risk-free rate
- **Use:** Equity model with defaults as instantons (signal term omitted here).
- **Where:** p. 541

### T-REX ranking loss

$$
\mathcal L=-\sum_{\tau_i\prec\tau_j}\log\frac{\exp\sum_{\tau_j}\hat r_\theta}{\exp\sum_{\tau_i}\hat r_\theta+\exp\sum_{\tau_j}\hat r_\theta}
$$

- $\tau_i\prec\tau_j$: trajectory j ranked above i
- $\hat r_\theta$: learned reward
- **Use:** Reward learning from ranked, possibly sub-optimal demonstrations.
- **Where:** p. 508

## Strategies

### ML momentum: equal-weight vs index switch classifier

- **Edge:** A non-linear classifier learns when a systematic stock-selection rule beats the S&P 500, using past returns of the whole universe.
- **Signals:** Features are the 5-day realized returns of all 500 S&P stocks at t. The label is G_t=1 if the equal-weight portfolio's h-day return minus the index return is at least ε, and 0 if it is below zero. A feedforward network is the classifier.
- **Parameters:** h=5 days, decision taken weekly. ε small to avoid class imbalance. The universe may be a subset (e.g. last period's top-decile performers) to limit costs. About ten years of daily closes. The target could instead be a Sharpe or information-ratio threshold.
- **Limitations:** Illustrative setup only, with no performance reported. Predictive accuracy does not imply profit. Transaction costs on large universes are a concern. Raising ε creates outlier-detection imbalance. Index membership changes over time.
- **Where:** p. 53, p. 54, p. 55

### LOB mid-price prediction for market making

- **Edge:** Predict price flips to pre-empt adverse selection by requoting before an adverse move.
- **Signals:** Queue sizes at each book level plus engineered market-order features, fed to an RNN predicting the next mid or VWAP move (up, same, down). ADF and Ljung-Box guide architecture and lag choice.
- **Parameters:** Tick data. ZN futures demo with 1033492 observations. Plain RNN is sufficient when the data are stationary.
- **Limitations:** Ignores queue position, matching rules, latency, position limits and price impact. Supervised learning cannot capture market impact, so the book prefers RL. No P&L is reported.
- **Where:** p. 55, p. 56, p. 57, p. 277, p. 278

### Deep fundamental factor stock selection (Russell 3000)

- **Edge:** A non-linear map from factor exposures to next-month returns gives better stock ranking than OLS.
- **Signals:** Up to 50 Bloomberg factors (value, size, trading activity, earnings variability, volatility, growth, GICS codes). A network predicts monthly returns, and the strategy buys the top-n predicted stocks. Performance is measured by information ratio versus the Russell 3000.
- **Parameters:** 3290 stocks, monthly data Nov 2008 to Nov 2018. Two hidden layers of 50 ReLU units. L1 penalty and widths set by cross-validation in the toy version.
- **Limitations:** No numeric IR is given in the text. No transaction costs or train/test scheme are described. ReLU conflicts with the book's own interpretability advice. The S&P 250 toy version is explicitly not a real factor model.
- **Where:** p. 200, p. 202, p. 203, p. 204, p. 205

### QLBS option hedging and pricing via Fitted Q Iteration

- **Edge:** Prices and hedges at finite rebalancing frequency, with an explicit charge for mis-hedging risk and without a price model. Can learn from suboptimal hedges.
- **Signals:** State X_t = log S_t with the drift removed. The hedge a_t comes from the analytic formula with basis-function regression. Q-coefficients are fitted backward by least squares on the Bellman targets. Ask price is −Q.
- **Parameters:** Example: S0=100, μ=0.05, σ=0.15, r=0.03, T=1y, ATM put K=100, rehedge every Δt=1/24, 50,000 paths, 12 cubic B-splines, λ=0.001, ridge 10^-3 when inverting matrices.
- **Limitations:** Quadratic risk can give negative fair prices unless λ is high enough. Assumes no market impact or transaction costs (extensions need convex optimization). Multi-asset basis sets grow exponentially. Do not take the argmax of the fitted Q (overestimation bias).
- **Where:** p. 376, p. 387, p. 391, p. 392, p. 393, p. 398

### G-learning multi-asset portfolio (probabilistic LQR)

- **Edge:** Multi-period Markowitz with alpha signals, costs and risk penalty. It is solved semi-analytically and gives stochastic policies that tolerate noise.
- **Signals:** Mean-reverting (OU) signals z_t drive expected returns r−r_f = Wz_t − M^T u_t + ε. Reward is the expected return of positions minus λ times portfolio variance minus a quadratic cost ηu^TCu. Trades are drawn from a Gaussian with mean ũ+ṽx.
- **Parameters:** β inverse temperature (a hyperparameter). Prior π0 = N(û, Σp) with constant correlation. Terminal liquidation x_T=0 or benchmark tracking. Signal time scale must exceed the rebalancing step.
- **Limitations:** Zero-impact case only for the analytic solution. Ignoring the self-financing constraint in the Gaussian integration can be inaccurate. Non-zero impact needs iterative linearization or variational EM.
- **Where:** p. 402, p. 403, p. 415, p. 418, p. 419, p. 420

### G-learning goal-based defined-contribution retirement plan

- **Edge:** Jointly sets contributions and allocations to meet a wealth target with a convex, unconstrained objective.
- **Signals:** Reward is −Σu − λE[(P̂_{t+1} − (1+r_t)(x_t+u_t))²] − u^TΩu. The contribution is c_t = 1^T u_t. The target P̂ = (1−ρ)B_t + ρη·1^T x.
- **Parameters:** Simulation: 100 assets, 30 steps. Set the target well above the expected value, because the square loss also penalizes upside.
- **Limitations:** The symmetric penalty punishes outperformance. Practical caps (0 ≤ c ≤ c_max) need constrained least squares. Simulation only.
- **Where:** p. 424, p. 425, p. 431, p. 519

### RL optimal execution and toy market making

- **Edge:** SARSA or Q-learning trades off impact against inventory risk, or quotes using book imbalance.
- **Signals:** Execution: state (inventory, price grid, time), sell 0 to 3 blocks, reward n·a·S − λn·Var[S_{t+1}X_{t+1}]. Market making: state (inventory −1/0/1, imbalance q^a/(q^a+q^b) bucket), actions bid, sell or hold, reward is expected P&L net of cost.
- **Parameters:** Execution: N=10 blocks of 1000 shares, 12 price levels, 10 steps, ε-greedy with ε tapered over episodes.
- **Limitations:** Toy models: no market orders, queue position or cancellations. SARSA and Q-learning policies differ noticeably in execution. No performance figures.
- **Where:** p. 339, p. 340, p. 341, p. 342, p. 343

### Inverse-RL sentiment and strategy identification

- **Edge:** Rewards learned by GP inverse RL give higher-level features than raw sentiment or account statistics.
- **Signals:** Market-wide Thomson-Reuters sentiment for S&P 500 stocks, discretized high/medium/low and treated as the collective action. For HFT identification: book imbalance at 3 levels plus inventory as state, and 22-dim binary order actions.
- **Parameters:** One month of E-mini S&P 500 audit trail at millisecond resolution (HFT study).
- **Limitations:** Results are reported qualitatively with no figures. Few financial IRL studies exist. Rewards are identifiable only up to shaping and scaling.
- **Where:** p. 515, p. 516, p. 523, p. 524

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 4.90 ± 0.12 | QLBS ATM put price (DP and on-policy FQI) | Simulated GBM, S0=100, K=100, T=1, σ=0.15, λ=0.001, bi-weekly hedging, 50,000 paths | projection | p. 392, p. 393 |
| 4.53 | Black-Scholes price of the same ATM put | Benchmark for the QLBS simulation | argument | p. 392 |
| 25% | Model-predicted decline in prepayment | Freddie Mac 30y FRM, model fitted on 2001 originations and applied to 2006 originations observed to 2015 | backtest | p. 62 |
| 56% | Actual decline in prepayment (approximately) | Same mortgage test; shows the model failing under distribution shift (tighter lending standards) | backtest | p. 62 |
| 0.94 | Cross-validated R^2 | One-hidden-layer network with 8 units on the simulated Friedman benchmark, 500 observations, σ=1 | backtest | p. 194 |
| 1.015 | OLS coefficient on X1 (true value 1) | Simulated linear data, 400 samples; NN0 gives 1.018, NN1 gives 1.014 | argument | p. 197 |
| 0.10898393 | Std dev of NN sensitivity β̂1 with 2 hidden units | Simulated linear model; falls to 0.026156902 with 200 units | argument | p. 198 |
| 95.6% | Variance share of first yield-curve principal component | 25 years of daily yield curve changes; 4.07% and 0.34% for the 2nd and 3rd components; the autoencoder gives 95.63% | backtest | p. 289, p. 290 |
| -3.9706 | ADF test statistic | First 200k ZN futures tick VWAP observations; stationary at 99% | backtest | p. 278 |
| approximately 23 days | GARCH volatility half-life | α1+β1 = 0.97 on daily data | argument | p. 225 |
| 0.231 | Chi-squared statistic for confusion matrix vs white noise | 24 out-of-sample binary predictions; critical value 6.635, null not rejected | argument | p. 233 |
| 316 | Number of 'factors' studied by Harvey et al. (2016) | Asset pricing factor zoo | argument | p. 28 |
| 1,013 | Possible multiplicative interactions among 10 features | 2^p − p − 1 with p = 10 | argument | p. 28 |
| 0.406 | GIRL estimate of ρ (true 0.4) | Simulated G-learner portfolio; λ 0.000987 vs 0.001, η 1.0912 vs 1.01, ω 0.149 vs 0.15 | projection | p. 521 |
| around $500 | Optimal periodic contribution | G-learning retirement plan, 100 assets, 30 time steps, simulated | projection | p. 431 |
| $15 trillion | US mortgage debt outstanding | Roughly equal to total federal debt | argument | p. 57 |
| 4.3 | Optimal expected return v1(600) of the allocation {200,200,200} | Toy 3-market allocation with fill probabilities (Example 1.4) | argument | p. 49 |

## Limitations

- Supervised learning is offline and assumes no feedback. It cannot capture market impact, so execution and market-making need RL. (p. 45, p. 57)
- Better forecasting accuracy does not mean a profitable strategy. Queue position, latency, costs and position limits decide P&L, and strategy design and backtesting are outside the book's scope. (p. 55, p. 57)
- Cross-validation cannot guard against distribution shift in long-horizon models. The mortgage model missed the post-2008 regime change because no pre-crisis data on lending standards existed. (p. 62)
- VC bounds and much of the learning theory assume i.i.d. data, and little is known for autocorrelated series. The feedforward chapter is not meant for time series. (p. 145, p. 133)
- Plain RNNs and CNN filters with fixed weights suit only stationary data. Deep stacked RNNs suffer vanishing or exploding gradients. (p. 43, p. 280)
- Box-Jenkins and AIC give only mild protection against overfitting and do not test out of sample. (p. 230)
- The generalized RNN for heteroscedastic errors is untested in practice. (p. 269)
- Deep Q-learning is hard to use in finance because it has so many tunable parameters. Finance also has a low signal-to-noise ratio and very high action dimensionality compared with games. (p. 356, p. 367)
- Linear-architecture RL depends on basis choice, and tensor-product bases are intractable beyond a few dimensions. (p. 347, p. 398)
- Inverse RL is ill-posed. Rewards are recovered only up to scaling and shaping, transfer across environments is not guaranteed, and financial applications are few. (p. 440, p. 446, p. 513, p. 531)
- Short histories make per-agent MLE so noisy that apparent heterogeneity may be noise. With 10 months of data, estimate std dev is about equal to its mean. (p. 474)
- The deep factor examples are illustrative, report no numeric IR and ignore costs. (p. 202, p. 204)

## Quotes

> "While machine learning techniques are often effective, they remain poorly understood and are often mathematically indefensible." (p. 6)

> "We do not recommend using ReLU activation because it does not permit identification of the interaction terms and has provably non-convergent sensitivity variances" (p. 199)

> "a purely model-independent method for inverse problems does not exist." (p. 440)

## Glossary

- **Discriminative model**: Learns the conditional output or decision boundary directly (e.g. neural network, decision tree). The book's main focus.
- **PACF**: Partial autocorrelation: correlation at lag h after removing intermediate lags. Used to choose AR order or RNN sequence length.
- **ADF test**: Augmented Dickey-Fuller test whose null is a unit root (non-stationarity).
- **Dropout**: Randomly removes inputs or units during training to reduce variance. Related to ridge regression with a g-prior.
- **GRU / LSTM**: Gated RNNs whose learned smoothing and reset gates give variable, long memory.
- **Autoencoder**: Network that reconstructs its input through a bottleneck. In the linear case it spans the same subspace as PCA.
- **MDP**: Markov decision process: states, actions, transition probabilities, rewards and a discount factor.
- **SARSA**: On-policy TD control whose update uses the next action actually taken.
- **Experience replay**: A rolling buffer of past transitions sampled to train value functions.
- **LSPI**: Least squares policy iteration: model-free, off-policy approximate policy iteration with linear architectures.
- **Occupancy measure**: Discounted state-action visitation density under a policy.
- **Behavioral cloning**: Supervised regression of actions on states. Ignores dynamics and compounds errors.
- **Inverse temperature β**: Weight of reward relative to the KL penalty to a prior policy. It sets the degree of rationality.
- **Instanton**: Noise-driven, nearly instantaneous hop over a potential barrier. In QED this represents corporate default.
- **Kriging**: Another name for Gaussian process regression.
