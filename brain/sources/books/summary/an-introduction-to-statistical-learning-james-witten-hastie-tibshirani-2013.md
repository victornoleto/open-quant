---
id: book-an-introduction-to-statistical-learning-james-witten-hastie-tibshirani-2013
title: "An Introduction to Statistical Learning with Applications in Python"
authors: "Gareth James, Daniela Witten, Trevor Hastie, Robert Tibshirani, Jonathan Taylor"
year: "2023"
topics: ["machine-learning", "cross-validation", "statistical-testing", "backtest-overfitting", "time-series", "optimization", "new:multiple-testing", "new:unsupervised-learning"]
source: {"pdf": "an-introduction-to-statistical-learning-james-witten-hastie-tibshirani-2013.pdf", "sha256": "ab3a23eb32906ad5fe17c3fdf2c8fccc81bb21b7c2c71dfcc0c868aaa78cc46a", "pages": 613}
distilled: {"date": "2026-12-04", "input_sha256": "89a23ce8ae50c0054f46a0bee9432194472972a06672b035de872da44aa88947", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 17, "cost_usd": 4.9692, "input_tokens": 688165, "output_tokens": 155706, "seconds": 1002.991}
---

# An Introduction to Statistical Learning with Applications in Python

Gareth James, Daniela Witten, Trevor Hastie, Robert Tibshirani, Jonathan Taylor, 2023

## TL;DR

- Judge a model by its error on data it never saw. Training error keeps falling as you add flexibility, but test error traces a U-shape: bias drops at first, then variance takes over. Use k-fold cross-validation with k = 5 or 10 to estimate test error and to choose tuning parameters. Every step, variable selection included, must be repeated inside each training fold, or the estimate is contaminated. (p. 40, p. 41, p. 42, p. 43, p. 217, p. 279)
- Predicting daily S&P 500 direction from lagged returns is close to a coin toss. With all lags, a 2005 holdout scored about 48%. A Lag1+Lag2 logistic model scored 56%, the same as always guessing Up. QDA reached about 60%. The authors call this weak, specific to the period, and in need of a bigger test set. (p. 14, p. 186, p. 187, p. 191)
- Testing many strategies or managers inflates false positives. With 100 independent tests at 0.05, the chance of at least one false rejection is about 0.994. Bonferroni and Holm control the family-wise error rate. Benjamini-Hochberg controls the false discovery rate and is far more powerful when thousands of hypotheses are screened. Picking the best and worst after looking at the data needs a Tukey or Scheffé correction. (p. 570, p. 572, p. 575, p. 576, p. 581, p. 582, p. 593)
- Regularization (ridge, lasso, PCR, PLS) cuts variance when p is large relative to n. Lasso also selects variables by setting some coefficients exactly to zero. When p ≥ n, training R², p-values and Cp/AIC/BIC tell you nothing. Report only cross-validated or held-out error. (p. 250, p. 252, p. 256, p. 271, p. 273, p. 275)
- Simple models often match complex ones on financial time series. For next-day NYSE log volume, test R² was 0.41 for a linear AR(5), 0.42 for an RNN and 0.42 for a nonlinear AR. Adding day-of-week dummies lifted all three to about 0.46–0.47. On Hitters, deep learning did no better than linear models, so choose the simplest model that performs about as well. (p. 430, p. 431, p. 432, p. 433)
- The bootstrap gives standard errors without distributional formulas. In the two-asset minimum-variance example, the bootstrap SE of the optimal weight (0.087) is close to the true sampling SE (0.083). When the model is misspecified, bootstrap SEs are more trustworthy than OLS formula SEs. (p. 220, p. 221, p. 222, p. 231)

## Key concepts

### Bias-variance trade-off

- **Definition:** Expected test MSE at a point splits into three parts: the variance of the estimate, its squared bias, and the irreducible noise variance.
- **Intuition:** Flexible models track the data closely (low bias) but change a lot from sample to sample (high variance). Rigid models do the opposite.
- **When to use:** Whenever you choose model complexity, e.g. number of features, tree depth, K in KNN, or the penalty λ.
- **Where:** p. 41, p. 42, p. 43, p. 44

### Overfitting

- **Definition:** Training error is small but test error is large, because the model has learned chance patterns. More precisely, a less flexible model would have achieved lower test error.
- **Intuition:** A model that bends to fit noise in the sample will not generalize.
- **When to use:** Diagnose by comparing training and validation/CV error. Training MSE is almost always below test MSE.
- **Where:** p. 31, p. 40

### k-fold cross-validation

- **Definition:** Randomly split the data into k folds. Fit on k−1 folds and score on the held-out fold, then average the k errors. LOOCV is the case k = n.
- **Intuition:** Recycles the data to estimate out-of-sample error with less bias than a single split and less variance than LOOCV.
- **When to use:** Choosing tuning parameters or comparing models. k = 5 or 10 is the empirically recommended range.
- **Where:** p. 214, p. 215, p. 216, p. 217

### One-standard-error rule

- **Definition:** Among the candidate models, take the simplest one whose estimated test error is within one standard error of the minimum.
- **Intuition:** CV curves are often flat near the minimum, so favor parsimony.
- **When to use:** Choosing model size or λ when several values perform about the same.
- **Where:** p. 248

### Bootstrap

- **Definition:** Draw B samples of size n with replacement from the data, recompute the statistic on each, and use the standard deviation across resamples as its standard error.
- **Intuition:** Treats the sample as a stand-in for the population.
- **When to use:** SEs of portfolio weights, coefficients under misspecification, medians and quantiles.
- **Where:** p. 220, p. 222, p. 231

### Ridge and lasso regularization

- **Definition:** Least squares plus an L2 penalty (ridge) or an L1 penalty (lasso) on the coefficients, scaled by λ ≥ 0. Only the L1 penalty produces exact zeros.
- **Intuition:** Shrinking coefficients buys a large drop in variance for a little bias. The corners of the lasso constraint region produce sparse solutions.
- **When to use:** Many correlated predictors, or p close to or above n. Standardize predictors first and tune λ by CV.
- **Where:** p. 248, p. 250, p. 252, p. 254, p. 256

### Principal components regression / PLS

- **Definition:** Regress the response on the first M linear combinations of the predictors. In PCR these are the maximum-variance directions (unsupervised); in PLS they are directions also related to the response (supervised).
- **Intuition:** Compresses correlated predictors into a few factors.
- **When to use:** High collinearity, many predictors. Choose M by CV and standardize first.
- **Where:** p. 261, p. 265, p. 268, p. 269

### Confusion matrix, sensitivity/specificity, ROC/AUC

- **Definition:** Counts of TP, FP, TN and FN at a chosen threshold. The ROC curve plots the true positive rate against the false positive rate across all thresholds, and AUC summarizes it.
- **Intuition:** A low overall error rate can hide very poor detection of the rare class.
- **When to use:** Imbalanced classification. Set the threshold by the relative costs of each error type.
- **Where:** p. 161, p. 162, p. 163, p. 165

### Family-wise error rate (FWER)

- **Definition:** The probability of making at least one false rejection among m tests.
- **Intuition:** Rises quickly with m if each test uses an unadjusted α.
- **When to use:** A small number of hypotheses where any false positive is costly.
- **Where:** p. 571, p. 572

### False discovery rate (FDR)

- **Definition:** The expected proportion of rejected hypotheses that are actually true nulls (V/R, set to 0 when R = 0).
- **Intuition:** Tolerates some false positives in return for much more power.
- **When to use:** Screening large universes, e.g. thousands of managers, signals or genes.
- **Where:** p. 579, p. 580, p. 581

### Data snooping / post-hoc selection

- **Definition:** Testing a hypothesis that was chosen after looking at the data, e.g. the best manager against the worst.
- **Intuition:** Such a comparison implicitly stands for many tests, so its nominal p-value is far too small.
- **When to use:** Any comparison chosen after seeing results. Correct with Tukey (all pairs) or Scheffé (arbitrary contrasts).
- **Where:** p. 570, p. 576, p. 577, p. 593

### Permutation (re-sampling) null

- **Definition:** Shuffle group labels many times to build the null distribution of a statistic. The p-value is the fraction of shuffled statistics at least as extreme as the observed one.
- **Intuition:** Needs no normality or large-sample theory, only exchangeability under the null.
- **When to use:** Small samples, skewed data, or statistics with no known null distribution.
- **Where:** p. 583, p. 584, p. 585, p. 588

### Autocorrelated errors

- **Definition:** Regression errors are correlated over time (residual tracking).
- **Intuition:** With positive correlation, standard errors are understated, so significance is overstated.
- **When to use:** Any regression on time series. Check residuals plotted against time.
- **Where:** p. 110, p. 111

### Collinearity and VIF

- **Definition:** VIF_j = 1/(1 − R² from regressing X_j on the other predictors). Values above 5–10 are a problem.
- **Intuition:** Correlated predictors make individual coefficients unstable and their SEs inflated.
- **When to use:** Interpreting coefficients in multi-factor regressions.
- **Where:** p. 116, p. 117

### Curse of dimensionality

- **Definition:** Local and nonparametric methods lose accuracy as p grows, because nearest neighbors become far away.
- **Intuition:** With few observations per predictor, parametric models win.
- **When to use:** Choosing between KNN or local methods and linear models when p is large.
- **Where:** p. 123, p. 124, p. 274

### Tree ensembles (bagging, random forests, boosting, BART)

- **Definition:** Averaging deep bootstrap trees (bagging), additionally decorrelating them with random feature subsets m ≈ √p (random forests), or sequentially fitting small shrunken trees to residuals (boosting).
- **Intuition:** Averaging cuts variance; slow sequential learning reduces bias.
- **When to use:** Nonlinear interactions in tabular data. Use OOB error as a cheap test-error estimate.
- **Where:** p. 350, p. 352, p. 353, p. 356

### Double descent

- **Definition:** Past the interpolation threshold, test error can fall again if the minimum-norm interpolating solution is chosen.
- **Intuition:** Among many zero-error fits, the smoothest generalizes. This happens mainly at high signal-to-noise.
- **When to use:** Do not rely on it for low-SNR problems such as finance. Ridge or early stopping usually do better.
- **Where:** p. 439, p. 441, p. 442

## Formulas

### Bias-variance decomposition

$$
E\big(y_0-\hat f(x_0)\big)^2=\mathrm{Var}(\hat f(x_0))+[\mathrm{Bias}(\hat f(x_0))]^2+\mathrm{Var}(\epsilon)
$$

- $y_0, x_0$: test response and test predictor
- $\hat f$: fitted model
- $\epsilon$: irreducible error
- **Use:** Explains why test error is U-shaped in flexibility.
- **Where:** p. 41, p. 42

### k-fold CV estimate

$$
CV_{(k)}=\frac{1}{k}\sum_{i=1}^{k}MSE_i
$$

- $k$: number of folds
- $MSE_i$: mean squared error on held-out fold i
- **Use:** Out-of-sample error estimate for model selection.
- **Where:** p. 214

### LOOCV shortcut for least squares

$$
CV_{(n)}=\frac{1}{n}\sum_{i=1}^{n}\left(\frac{y_i-\hat y_i}{1-h_i}\right)^2
$$

- $\hat y_i$: fitted value from the full-sample fit
- $h_i$: leverage of observation i
- $n$: number of observations
- **Use:** Exact LOOCV for linear or polynomial OLS at the cost of a single fit.
- **Where:** p. 213

### Two-asset minimum-variance weight

$$
\alpha=\frac{\sigma_Y^2-\sigma_{XY}}{\sigma_X^2+\sigma_Y^2-2\sigma_{XY}}
$$

- $\alpha$: fraction invested in asset X (1−α in Y)
- $\sigma_X^2,\sigma_Y^2$: return variances
- $\sigma_{XY}$: return covariance
- **Use:** Minimizes Var(αX+(1−α)Y). The plug-in estimate uses sample moments.
- **Where:** p. 220

### Bootstrap standard error

$$
SE_B(\hat\alpha)=\sqrt{\frac{1}{B-1}\sum_{r=1}^{B}\left(\hat\alpha^{*r}-\frac{1}{B}\sum_{r'=1}^{B}\hat\alpha^{*r'}\right)^2}
$$

- $B$: number of bootstrap resamples
- $\hat\alpha^{*r}$: estimate on resample r
- **Use:** Uncertainty of any estimator, e.g. portfolio weights.
- **Where:** p. 222

### Ridge objective

$$
\sum_{i=1}^{n}\Big(y_i-\beta_0-\sum_{j=1}^{p}\beta_jx_{ij}\Big)^2+\lambda\sum_{j=1}^{p}\beta_j^2
$$

- $\lambda$: penalty strength, ≥ 0
- $\beta_j$: coefficients (intercept unpenalized)
- $x_{ij}$: standardized predictor j for observation i
- **Use:** Shrinks coefficients to reduce variance.
- **Where:** p. 248

### Lasso objective

$$
\sum_{i=1}^{n}\Big(y_i-\beta_0-\sum_{j=1}^{p}\beta_jx_{ij}\Big)^2+\lambda\sum_{j=1}^{p}|\beta_j|
$$

- $\lambda$: penalty strength
- $|\beta_j|$: absolute coefficient (L1 norm)
- **Use:** Shrinkage plus variable selection.
- **Where:** p. 252

### Lasso soft-thresholding (orthonormal case)

$$
\hat\beta^L_j=\begin{cases}y_j-\lambda/2 & y_j>\lambda/2\\ y_j+\lambda/2 & y_j<-\lambda/2\\ 0 & |y_j|\le\lambda/2\end{cases}
$$

- $y_j$: least squares estimate when X is the identity
- $\lambda$: penalty
- **Use:** Shows lasso shifts toward zero by a constant, whereas ridge rescales by 1/(1+λ).
- **Where:** p. 258

### Mallows' Cp and BIC

$$
C_p=\frac{1}{n}(RSS+2d\hat\sigma^2),\quad BIC=\frac{1}{n}(RSS+\log(n)d\hat\sigma^2)
$$

- $d$: number of predictors
- $\hat\sigma^2$: error variance estimate, from the full model
- $RSS$: residual sum of squares
- **Use:** In-sample penalized criteria for model size. BIC picks smaller models.
- **Where:** p. 244, p. 245

### Variance inflation factor

$$
\mathrm{VIF}(\hat\beta_j)=\frac{1}{1-R^2_{X_j|X_{-j}}}
$$

- $R^2_{X_j|X_{-j}}$: R² from regressing X_j on all other predictors
- **Use:** Detects multicollinearity. Above 5–10 is problematic.
- **Where:** p. 117

### Logistic regression

$$
\log\frac{p(X)}{1-p(X)}=\beta_0+\beta_1X_1+\dots+\beta_pX_p
$$

- $p(X)$: Pr(Y=1 | X), e.g. probability the market goes Up
- $\beta_j$: change in log-odds per unit change in X_j
- **Use:** Probabilistic binary classifier fitted by maximum likelihood.
- **Where:** p. 149, p. 151, p. 152

### Autoregression AR(L)

$$
\hat v_t=\hat\beta_0+\hat\beta_1v_{t-1}+\hat\beta_2v_{t-2}+\dots+\hat\beta_Lv_{t-L}
$$

- $v_t$: log volume on day t
- $L$: number of lags
- **Use:** Baseline forecaster fitted by OLS on lagged values. Lags of other series can be added.
- **Where:** p. 430, p. 431

### FWER under independence

$$
\mathrm{FWER}(\alpha)=1-(1-\alpha)^m
$$

- $\alpha$: per-test level
- $m$: number of true null hypotheses tested
- **Use:** Shows how quickly the chance of a false discovery grows.
- **Where:** p. 571

### Holm step-down threshold

$$
L=\min\{j:p_{(j)}>\alpha/(m+1-j)\};\ \text{reject all }H_{0j}\text{ with }p_j<p_{(L)}
$$

- $p_{(j)}$: j-th smallest p-value
- $m$: number of tests
- $\alpha$: target FWER
- **Use:** FWER control that is uniformly more powerful than Bonferroni (reject if p < α/m).
- **Where:** p. 573, p. 575

### Benjamini-Hochberg

$$
L=\max\{j:p_{(j)}<qj/m\};\ \text{reject all }H_{0j}\text{ with }p_j\le p_{(L)}
$$

- $q$: target FDR
- $p_{(j)}$: sorted p-values
- $m$: number of tests
- **Use:** FDR ≤ q for independent or mildly dependent p-values.
- **Where:** p. 581

### Two-sample t-statistic

$$
T=\frac{\hat\mu_t-\hat\mu_c}{s\sqrt{1/n_t+1/n_c}},\quad s=\sqrt{\frac{(n_t-1)s_t^2+(n_c-1)s_c^2}{n_t+n_c-2}}
$$

- $\hat\mu_t,\hat\mu_c$: group sample means
- $s_t^2,s_c^2$: group sample variances
- $n_t,n_c$: group sizes
- **Use:** Tests equality of means assuming equal variances.
- **Where:** p. 565, p. 566

### Permutation p-value

$$
p=\frac{1}{B}\sum_{b=1}^{B}1_{(|T^{*b}|\ge|T|)}
$$

- $T^{*b}$: statistic on the b-th label permutation
- $T$: observed statistic
- $B$: number of permutations
- **Use:** Distribution-free p-value.
- **Where:** p. 584

### Plug-in re-sampling FDR

$$
\widehat{FDR}(c)=\frac{\frac{1}{B}\sum_{b=1}^{B}\sum_{j=1}^{m}1_{(|T_j^{*b}|\ge c)}}{\sum_{j=1}^{m}1_{(|T_j|\ge c)}}
$$

- $c$: rejection cutoff on |T|
- $T_j^{*b}$: permuted statistic for test j
- $m$: number of tests
- **Use:** Estimates FDR for a cutoff without theoretical p-values.
- **Where:** p. 586, p. 588

### Proportion of variance explained by PC m

$$
\mathrm{PVE}_m=\frac{\sum_{i=1}^{n}z_{im}^2}{\sum_{j=1}^{p}\sum_{i=1}^{n}x_{ij}^2}
$$

- $z_{im}$: score of observation i on component m
- $x_{ij}$: centered (usually standardized) data
- **Use:** Choosing how many components or factors to keep.
- **Where:** p. 517

### Kaplan-Meier estimator

$$
\widehat S(d_k)=\prod_{j=1}^{k}\frac{r_j-q_j}{r_j}
$$

- $d_k$: k-th distinct event time
- $r_j$: number at risk just before d_j
- $q_j$: events at d_j
- **Use:** Survival curve under right censoring, e.g. time to churn or default.
- **Where:** p. 479

### Cox partial likelihood

$$
PL(\beta)=\prod_{i:\delta_i=1}\frac{\exp(\sum_j x_{ij}\beta_j)}{\sum_{i':y_{i'}\ge y_i}\exp(\sum_j x_{i'j}\beta_j)}
$$

- $\delta_i$: 1 if the event was observed, 0 if censored
- $y_i$: observed time
- $x_{ij}$: covariates
- **Use:** Estimates proportional-hazards coefficients without specifying the baseline hazard.
- **Where:** p. 486

## Strategies

### Lagged-return logistic direction classifier (Smarket)

- **Edge:** Hypothesized weak short-term reversal in daily S&P 500 returns. The Lag1 coefficient is negative but not significant (p = 0.15).
- **Signals:** Fit logistic regression of next-day Direction (Up/Down) on Lag1 and Lag2, the previous two daily % returns. Predict Up if the fitted P(Up) > 0.5. Proposed use: buy on days predicted Up, stay out on days predicted Down.
- **Parameters:** Train 2001–2004, test 2005 (252 days). Threshold 0.5. One-day holding period. Two predictors only. Using all five lags plus volume scored worse (about 48%).
- **Limitations:** Overall accuracy of 56% equals the naive always-Up rule. The 58% hit rate on Up calls may be chance, as the authors say. No returns, costs or risk figures. The predictors were chosen from a full-sample fit that includes the test year (selection leakage). Single short test period.
- **Where:** p. 184, p. 186, p. 187

### QDA / naive Bayes direction classifier (Smarket)

- **Edge:** A quadratic boundary in (Lag1, Lag2) space may capture nonlinear dependence that linear rules miss.
- **Signals:** Fit QDA (class-specific Gaussian covariances) or Gaussian naive Bayes on Lag1 and Lag2. Predict the class with the higher posterior.
- **Parameters:** Train 2001–2004, test 2005. Default 0.5 posterior threshold. A 0.9 threshold for Down never triggered (maximum posterior 52%). KNN with K = 1 or 3 was worse (0.50–0.53).
- **Limitations:** About 60% accuracy on a single 252-day holdout. The authors want a larger test set before believing it beats the market. No P&L or transaction cost analysis. Only a 5-year sample.
- **Where:** p. 15, p. 190, p. 191, p. 192, p. 193

### Next-day trading-volume forecaster (NYSE)

- **Edge:** Log turnover is strongly autocorrelated (above 0.2 even at 20 lags), so it is predictable, unlike returns. The book suggests this helps plan trading.
- **Signals:** Inputs are 5 lags of log_volume, DJ_return and log_volatility, optionally with one-hot day-of-week of the target day. Model choices: linear AR, RNN (12 hidden units) or a feedforward nonlinear AR. Output is the forecast of today's log_volume.
- **Parameters:** L = 5. Train before 1980-01-02 (4,281 sequences), test 1,770 days to 1986. RNN dropout 0.1, RMSprop lr 0.001, batch 64.
- **Limitations:** A forecasting result, not a trading strategy. The lab fits the scaler on the full sample (possible look-ahead), and the test set doubles as validation data. Gains over linear AR are negligible. Data end in 1986.
- **Where:** p. 428, p. 429, p. 430, p. 431, p. 467, p. 468, p. 470, p. 472

### Manager or alpha screening with FDR control

- **Edge:** Separates managers (or signals) with real excess return from lucky ones when many are tested at once.
- **Signals:** For each of m managers, run a one-sample t-test of zero mean monthly excess return, t = √n·mean/sd. Apply Benjamini-Hochberg at target q and keep the rejected managers, checking the sign of the mean.
- **Parameters:** m = 2,000 managers, n = 50 months. q = 0.1 gives 146 selected (about 15 expected false). q = 0.3 gives 279. Bonferroni at 0.1 selects 0. For small sets use Holm. For best-versus-worst comparisons use Tukey HSD.
- **Limitations:** BH assumes independent or mildly dependent p-values, while manager returns are cross-correlated. The t-test assumes normality. Two-sided tests also flag negative performers. Applying corrections only to pre-selected top performers is invalid.
- **Where:** p. 573, p. 581, p. 582, p. 594, p. 595, p. 602

### Bootstrapped two-asset minimum-variance allocation

- **Edge:** Variance-minimizing mix of two risky assets, with its estimation uncertainty quantified.
- **Signals:** Estimate σ_X², σ_Y² and σ_XY from past returns and set α = (σ_Y²−σ_XY)/(σ_X²+σ_Y²−2σ_XY). Bootstrap the return pairs to get SE(α̂).
- **Parameters:** 100 return observations. B = 1,000 resamples. Simulated true α = 0.6. Estimated SE about 0.08–0.09.
- **Limitations:** Illustrated only on simulated data with i.i.d. resampling, which ignores serial dependence in returns. No out-of-sample risk evaluation.
- **Where:** p. 220, p. 221, p. 222, p. 229

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 60% | Out-of-sample direction accuracy | QDA on Lag1/Lag2, S&P 500, trained 2001–2004, tested 2005 | backtest | p. 15 |
| 0.599 | Test accuracy | QDA, Smarket 2005 holdout (252 days) | backtest | p. 191 |
| 0.5595 | Test accuracy | Logistic regression on Lag1+Lag2, Smarket 2005 | backtest | p. 187 |
| 0.5824 | Hit rate on days predicted Up | Logistic regression on Lag1+Lag2, Smarket 2005 | backtest | p. 187 |
| 0.4802 | Test accuracy | Logistic regression on all five lags plus Volume, Smarket 2005 (worse than chance) | backtest | p. 186 |
| 52.2% | Training accuracy | Full-sample logistic regression, Smarket 2001–2005 | backtest | p. 185 |
| 648 | Number of up days | Smarket, 2001–2005 (602 down days) | backtest | p. 14 |
| 0.42 | Test R² for next-day log volume | RNN, NYSE, test period 1980–1986 | backtest | p. 430 |
| 0.18 | Test R² | Naive forecast using yesterday's log volume, NYSE | backtest | p. 430 |
| 0.41 | Test R² | Linear AR(5), NYSE log volume | backtest | p. 431 |
| 0.47 | Test R² | Nonlinear AR with day_of_week, NYSE log volume | backtest | p. 431 |
| 0.4662 | Lab test R² | Nonlinear AR with day_of_week, NYSE lab run | backtest | p. 472 |
| 0.4129 | Lab test R² | Linear AR on 15 lagged features, NYSE lab | backtest | p. 468 |
| 0.2 | Autocorrelation floor | log_volume autocorrelation stays above this up to 20-day lags, NYSE 1962–1986 | backtest | p. 429 |
| 146 | Managers rejected (deemed to beat the market) | BH at FDR 0.1, Fund data, 2,000 managers, 50 months | backtest | p. 595 |
| 279 | Managers rejected | BH at q = 0.3, Fund data | backtest | p. 582 |
| 0 | Managers rejected | Bonferroni at α = 0.1, Fund data, 2,000 managers | backtest | p. 595 |
| 0.186 | Tukey-adjusted p-value | Manager One vs Two, nominal paired p = 0.038 | backtest | p. 593 |
| 0.994 | FWER | 100 independent tests at α = 0.05, all nulls true | argument | p. 572 |
| 1,024 | Prospects in the stockbroker scam | Each receives a different 10-day up/down Apple path, so one sees a perfect record by luck | argument | p. 569 |
| 0.083 | True SE of the minimum-variance weight | 1,000 simulated data sets, true α = 0.6 | argument | p. 221 |
| 0.087 | Bootstrap SE of α̂ | 1,000 bootstrap samples from one simulated data set | argument | p. 222 |
| 0.0912 | Bootstrap SE of α̂ | Portfolio data lab, B = 1,000 | backtest | p. 229 |
| 24.3% | Sensitivity (defaulters detected) | LDA on Default data, 0.5 threshold, training set | backtest | p. 162 |
| 0.95 | AUC | LDA on Default training data | backtest | p. 164 |
| 9.6% | Share of negative fitted values | OLS on Bikeshare counts | backtest | p. 177 |
| 17.7% | Estimated FDR | Rejecting the 500 smallest p-values, Khan genes (m = 2,308) | backtest | p. 589 |
| 0.733 | Harrell's C-index | Lasso-Cox on Publication data, test half | backtest | p. 493 |
| 1.8% | Test misclassification | MNIST neural net with dropout | backtest | p. 413 |
| 254.7 | Test MAE | Linear regression, Hitters salaries (lasso 252.3, neural net 257.4) | backtest | p. 433 |

## Limitations

- This is a general statistics textbook, not a trading book. Market examples (Smarket, Weekly, NYSE, Fund, Portfolio) only illustrate methods and report no P&L, transaction costs or risk metrics. (p. 13, p. 23)
- The Smarket edge is weak and tied to the period: about 56–60% accuracy on a single 252-day test year. The authors themselves warn it may be chance. (p. 14, p. 187, p. 191)
- Lag selection for the reduced Smarket model used a full-sample fit that includes the 2005 test year, which leaks test information. (p. 184, p. 187)
- In the NYSE lab, StandardScaler is fitted on the whole sample before the train/test split, and the test set is also passed as validation data. Both risk look-ahead in deployed use. (p. 467, p. 469)
- Validation-set and k-fold CV as presented use random splits that assume i.i.d. data. Serially dependent financial data call for time-ordered splits, which the Smarket and NYSE examples use but the CV theory does not discuss. (p. 210, p. 214, p. 185)
- Benjamini-Hochberg guarantees FDR control only for independent or mildly dependent p-values. Cross-correlated fund returns may violate this. (p. 581)
- The bootstrap examples resample i.i.d. observations, which ignores autocorrelation and volatility clustering in returns. (p. 222)
- In the Poisson model, overdispersion inflates z-values. The book mentions this but does not correct for it. (p. 181)
- Clustering always returns clusters, even from pure noise, and is not robust to small perturbations of the data. (p. 539, p. 541)
- Some lab outputs disagree with the text (SVM tuning grid result, matrix-completion iteration count, l0bnb penalty value). Lab results may also change with package versions. (p. 22, p. 281, p. 398, p. 548)

## Quotes

> "no one method dominates all others over all possible data sets" (p. 37)

> "parametric methods will tend to outperform non-parametric approaches when there is a small number of observations per predictor." (p. 124)

> "when faced with several methods that give roughly equivalent performance, pick the simplest." (p. 432)

## Glossary

- **Training vs test error**: Error on the data used to fit the model, versus error on new data. Only test error measures predictive skill.
- **LOOCV**: Leave-one-out cross-validation: n fits, each holding out one observation.
- **Out-of-bag (OOB) error**: In bagging, each observation is predicted only by the trees whose bootstrap samples left it out. The result is a near-LOOCV test-error estimate.
- **Bayes classifier**: Assigns each point to the class with the highest true conditional probability. It has the lowest achievable error and serves as an unattainable benchmark.
- **Null classifier**: Always predicts the majority class. It is the baseline any model must beat.
- **Hinge loss**: max(0, 1 − y·f(x)), the loss behind the SVM. It is zero for points beyond the margin.
- **Hyperparameter**: A tuning parameter not estimated by fitting, e.g. λ, K, C or tree depth. Choose it by CV.
- **Type I / Type II error**: False positive (rejecting a true null) / false negative (failing to reject a false null).
- **q-value**: The smallest FDR level at which a given hypothesis would be rejected.
- **Power**: The probability of correctly rejecting a false null.
- **Leverage h_i**: How unusual an observation's predictors are. It ranges from 1/n to 1 and measures pull on the fit.
- **Studentized residual**: Residual divided by its estimated SE. An absolute value above 3 suggests an outlier.
- **Effective degrees of freedom**: Trace of the smoother matrix. It measures the flexibility of smoothing splines or the lasso (number of nonzero coefficients).
- **Censoring**: Observing only that the event time exceeds (right censoring) or precedes (left censoring) some value.
- **Hazard function**: The instantaneous event rate at time t, given survival up to t.
- **Softmax**: Maps K scores to class probabilities exp(Z_k)/Σ exp(Z_l).
- **Dropout**: Randomly zeroing a fraction of units during training to regularize a neural network.
- **Epoch**: One full pass through the training data in stochastic gradient descent.
