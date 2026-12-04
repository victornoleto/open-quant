---
id: book-machine-learning-for-asset-managers-marcos-lopez-de-prado-2020
title: "Machine Learning for Asset Managers"
authors: "Marcos M. López de Prado"
year: "2020"
topics: ["machine-learning", "portfolio-construction", "backtest-overfitting", "statistical-testing", "optimization", "cross-validation", "position-sizing", "new:random-matrix-theory"]
source: {"pdf": "machine-learning-for-asset-managers-marcos-lopez-de-prado-2020.pdf", "sha256": "519f6f62d373659944ddce6ca3982314ed27885c26b09d6a26f203fd9f04cbb6", "pages": 152}
distilled: {"date": "2026-12-04", "input_sha256": "ae3b19d4203e4c5c327cd2cc743448a533b4d3ab68c6d03ecf1e092d9feeaab3", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 5, "cost_usd": 1.4086, "input_tokens": 156718, "output_tokens": 51333, "seconds": 334.312}
alerts: ["number '.6768' (Fitted noise variance sigma^2 (about 32.32% of variance is signal)) does not appear in the input", "number '0.7%' (Largest relative overestimate of the theorem vs experiment (near K≈50)) is not on p. 118 or the page next to them", "number '0.0608' (Familywise false positive probability alpha_K) does not appear in the input", "number '0.0249' (Familywise Type II error beta_K) does not appear in the input", "copied from the source: frac 1 beta k theta 1 beta k theta 1 1 alpha k"]
---

# Machine Learning for Asset Managers

Marcos M. López de Prado, 2020

## TL;DR

- Build theories, not backtested trading rules. Use ML to find which variables matter (feature importance separates the search for variables from the search for a functional form), write down a causal mechanism, then test that mechanism out of sample on implications other than the ML predictions. Backtests cannot establish cause and effect. (p. 5, p. 8, p. 9, p. 10, p. 111)
- Denoise empirical correlation matrices before using them. Fit the Marcenko-Pastur distribution to the eigenvalues with a kernel density estimate. Replace the eigenvalues below the fitted lambda_+ with their average. Optionally remove the market component (detoning). In Monte Carlo tests this cut the error in max-Sharpe weights far more than Ledoit-Wolf shrinkage did. (p. 30, p. 32, p. 35, p. 36, p. 41, p. 42)
- Mean-variance instability also comes from signal: clusters of correlated assets raise the condition number, and more data does not fix this. Nested Clustered Optimization handles it by clustering assets, optimizing within each cluster, then optimizing across the near-diagonal cluster covariance. In simulation this roughly halved the weight RMSE compared with Markowitz. (p. 101, p. 102, p. 104, p. 105, p. 108)
- p-values break down under multicollinearity and model misspecification, and they are in-sample. Use MDI and cross-validated MDA instead, computed on clusters of features (clustered feature importance) so that substitution effects do not distort the rankings. (p. 81, p. 82, p. 86, p. 87, p. 90, p. 92)
- Correct for selection bias under multiple testing. The expected maximum Sharpe ratio among K unskilled trials grows with K (False Strategy theorem). Use ONC clustering to estimate the effective number of trials and the variance of Sharpe ratios across them, then compute the Deflated Sharpe Ratio or a Šidák-adjusted familywise error rate. (p. 114, p. 115, p. 119, p. 120, p. 123, p. 124)
- How you label the data defines the problem. Fixed-horizon labels are non-stationary and ignore the price path. Triple-barrier and trend-scanning labels fix this. Meta-labeling trains a second model to size bets once a primary model has chosen the side, giving up recall to gain precision. (p. 71, p. 72, p. 73, p. 75, p. 76)

## Key concepts

### Marcenko-Pastur denoising (constant residual eigenvalue)

- **Definition:** Treat eigenvalues of the correlation matrix that fall below the fitted Marcenko-Pastur upper edge lambda_+ as noise. Replace all of them with their average, which keeps the trace unchanged, then rescale the matrix back to a unit diagonal.
- **Intuition:** Random-matrix theory gives the eigenvalue spectrum of pure noise. Anything above it is signal. Flattening the noise eigenvalues lifts the smallest eigenvalue without diluting the signal eigenvalues, which shrinkage does.
- **When to use:** Before inverting any covariance or correlation matrix, or X'X in a regression, in optimization, risk, clustering or Monte Carlo work, especially when T/N is low.
- **Where:** p. 30, p. 32, p. 35, p. 42, p. 43

### Detoning

- **Definition:** Remove the market component (the first eigenvector, whose loadings are roughly N^{-1/2}) from a denoised correlation matrix, then renormalize.
- **Intuition:** A dominant market factor hides partial shared exposures such as sectors. Removing it is similar to working with beta-adjusted returns.
- **When to use:** Before clustering. The resulting matrix is singular, so mean-variance optimization must run on the surviving principal components and be mapped back to asset weights.
- **Where:** p. 36, p. 37, p. 38

### Signal-induced instability (Markowitz's curse)

- **Definition:** Clusters of highly correlated assets make the eigenvalue spectrum uneven, which raises the condition number and makes V^{-1} explode, whatever the sample size.
- **Intuition:** Markowitz weights are guaranteed stable only when correlations are near zero, which is exactly when you do not need an optimizer.
- **When to use:** To diagnose why optimized portfolios are concentrated and turn over heavily.
- **Where:** p. 100, p. 101, p. 102, p. 103

### Optimal Number of Clusters (ONC)

- **Definition:** k-means run over k = 2..maxK with several random initializations, keeping the partition that maximizes q = mean(silhouette)/std(silhouette). Clusters whose quality is below average are then re-clustered recursively, and the new split is accepted only if average cluster quality improves.
- **Intuition:** Picks the number of clusters from the data rather than from an arbitrary elbow threshold, and refines weak clusters.
- **When to use:** To cluster assets for NCO, features for clustered feature importance, or backtest trials to estimate the effective number of trials.
- **Where:** p. 60, p. 61, p. 62, p. 63, p. 69

### Information-theoretic distances

- **Definition:** Mutual information, variation of information VI = H[X,Y] - I[X,Y], and normalized VI. Normalized VI is a true metric in [0,1] that captures nonlinear dependence.
- **Intuition:** Correlation is linear, sensitive to outliers, and blind to relationships such as y = |x|. For y=100|x|+e, normalized MI is about 0.64 while correlation is about 0.
- **When to use:** For codependence measures, clustering and feature redundancy when relationships may be nonlinear. Choose the number of bins with the optimal-binning formulas.
- **Where:** p. 48, p. 49, p. 51, p. 55, p. 56

### Triple-barrier labeling

- **Definition:** Label an observation by the first barrier the price touches: profit-taking (label 1), stop-loss (label -1), or the maximum holding period (label 0 or the sign of the return). Barriers are scaled by volatility.
- **Intuition:** Labels then follow the path of a realistic trade rather than the return at one fixed horizon.
- **When to use:** For supervised learning of trading outcomes. A weakness is that whether a barrier is touched can be decided by a tiny margin.
- **Where:** p. 72, p. 73

### Trend-scanning labeling

- **Definition:** For each t, regress x_{t+l} on l over several look-forward windows L. Pick the window with the largest |t-value| of the slope. The label is the sign of that t-value, and the t-value itself can serve as a weight or regression target.
- **Intuition:** Lets trends run, with no fixed horizon or barriers, and attaches a significance level to each label.
- **When to use:** For classification or regression labels where the trend direction is the quantity of interest.
- **Where:** p. 73, p. 74, p. 75

### Meta-labeling

- **Definition:** A secondary classifier learns whether each signal from a primary (side) model ends in a gain (1) or a loss (0). Its predicted probability sets the bet size.
- **Intuition:** Sizing is the decision that matters. Filtering out false positives trades recall for precision and can raise F1.
- **When to use:** When the side comes from a model or theory, for example a factor or technical rule, but sizing and timing are uncertain.
- **Where:** p. 75, p. 76, p. 24

### Clustered feature importance (CFI)

- **Definition:** Cluster the features with ONC, then compute MDI by summing members' importances, and compute MDA by shuffling all features of a cluster together.
- **Intuition:** Redundant features share importance (MDI) or mask each other (MDA). Working at cluster level removes this substitution effect without changing the basis to something hard to interpret.
- **When to use:** To screen features in multicollinear financial data before building a theory.
- **Where:** p. 90, p. 91, p. 92, p. 94, p. 95

### False Strategy theorem and Deflated Sharpe Ratio

- **Definition:** Even when the true Sharpe ratio is zero, the expected maximum Sharpe over K independent trials is positive and grows with K and with the variance of Sharpe ratios across trials. The DSR tests the observed Sharpe against that expected maximum, adjusting for skewness, kurtosis and sample length.
- **Intuition:** Picking the best of many backtests inflates performance. The hurdle has to rise with the number of trials.
- **When to use:** Whenever a strategy is chosen after several backtests. Estimate K and V by clustering the trials.
- **Where:** p. 114, p. 115, p. 119, p. 120, p. 122

### Precision of discoveries under a low prior

- **Definition:** Precision = (1-β)θ / ((1-β)θ + α), where θ is the odds that a candidate strategy is true. A strategy is more likely false than true when (1-β)θ < α.
- **Intuition:** When true strategies are rare, significance at 5% still produces mostly false discoveries.
- **When to use:** To argue for gathering evidence that a strategy should exist before backtesting it.
- **Where:** p. 111, p. 112, p. 113

## Formulas

### Marcenko-Pastur eigenvalue density

$$
f[\lambda]=\frac{T}{N}\frac{\sqrt{(\lambda_+-\lambda)(\lambda-\lambda_-)}}{2\pi\lambda\sigma^2},\quad \lambda_\pm=\sigma^2\left(1\pm\sqrt{N/T}\right)^2
$$

- $T$: number of observations
- $N$: number of variables
- $\sigma^2$: variance of the noise (fitted to the data)
- $\lambda_\pm$: upper and lower edges of the noise eigenvalue spectrum
- **Use:** Separating noise eigenvalues from signal eigenvalues; the density is zero outside [lambda_-, lambda_+].
- **Where:** p. 30

### Constant residual eigenvalue denoising

$$
\lambda_j=\frac{1}{N-i}\sum_{k=i+1}^{N}\lambda_k,\ j=i+1..N;\quad C_1=\tilde C_1\left[(\mathrm{diag}[\tilde C_1])^{1/2}(\mathrm{diag}[\tilde C_1])^{1/2}\right]^{-1}
$$

- $i$: index of the last eigenvalue above lambda_+ (eigenvalues sorted in descending order)
- $\tilde C_1$: W\tilde\Lambda W', rebuilt from the adjusted eigenvalues
- $\mathrm{diag}[\cdot]$: operator that sets off-diagonal elements to zero
- **Use:** Denoising a correlation matrix while keeping its trace.
- **Where:** p. 35

### Targeted shrinkage

$$
C_1=W_L\Lambda_LW_L'+\alpha W_R\Lambda_RW_R'+(1-\alpha)\mathrm{diag}[W_R\Lambda_RW_R']
$$

- $L$: eigencomponents with eigenvalues above lambda_+ (signal)
- $R$: eigencomponents with eigenvalues at or below lambda_+ (noise)
- $\alpha$: shrinkage parameter applied to the noise part only
- **Use:** Shrinking only the noise part of the matrix.
- **Where:** p. 35

### Detoned correlation

$$
\tilde C_2=C_1-W_M\Lambda_MW_M',\quad C_2=\tilde C_2\left[(\mathrm{diag}[\tilde C_2])^{1/2}(\mathrm{diag}[\tilde C_2])^{1/2}\right]^{-1}
$$

- $M$: market components (usually the first eigenvector)
- $C_1$: denoised correlation matrix
- **Use:** Removing the market mode before clustering.
- **Where:** p. 38

### Correlation distances

$$
d_\rho=\sqrt{\tfrac12(1-\rho)},\qquad d_{|\rho|}=\sqrt{1-|\rho|}
$$

- $\rho$: correlation between X and Y
- **Use:** Metric distances: d_rho for long-only settings, d_|rho| for long-short settings where strongly negative pairs count as similar.
- **Where:** p. 45

### Variation of information

$$
VI[X,Y]=H[X,Y]-I[X,Y],\quad \widetilde{VI}=1-\frac{I[X,Y]}{H[X,Y]}
$$

- $H[X,Y]$: joint entropy
- $I[X,Y]$: mutual information = H[X]+H[Y]-H[X,Y]
- **Use:** Nonlinear distance between variables, normalized to [0,1].
- **Where:** p. 48, p. 49

### Optimal number of bins (bivariate)

$$
B_X=B_Y=\mathrm{round}\left[\frac{1}{\sqrt2}\sqrt{1+\sqrt{1+\frac{24N}{1-\hat\rho^2}}}\right]
$$

- $N$: number of observations
- $\hat\rho$: estimated correlation
- **Use:** Discretization for estimating MI and VI.
- **Where:** p. 51

### Silhouette and clustering quality

$$
S_i=\frac{b_i-a_i}{\max\{a_i,b_i\}},\quad q=\frac{E[\{S_i\}]}{\sqrt{V[\{S_i\}]}}
$$

- $a_i$: mean distance from i to the other members of its cluster
- $b_i$: mean distance from i to the members of the nearest other cluster
- $q$: quality score of the partition, maximized by ONC
- **Use:** Choosing the number of clusters in ONC.
- **Where:** p. 61, p. 62

### Trend-scanning regression

$$
x_{t+l}=\beta_0+\beta_1 l+\varepsilon_{t+l},\ l=0..L-1;\quad \hat t_{\hat\beta_1}=\hat\beta_1/\hat\sigma_{\hat\beta_1}
$$

- $L$: look-forward window length, scanned over a set of values
- $\hat t_{\hat\beta_1}$: t-value of the slope; the label is the sign of the t-value with the largest absolute value
- **Use:** Labeling trends.
- **Where:** p. 73, p. 74

### Bet size from expected Sharpe (meta-labeling)

$$
z=\frac{p-\frac12}{\sqrt{p(1-p)}},\quad m=2Z[z]-1
$$

- $p$: predicted probability of success
- $Z$: standard Normal CDF
- $m$: bet size in [-1,1]
- **Use:** Turning a meta-label probability into a position size.
- **Where:** p. 76

### Ensemble bet size

$$
t=\frac{\hat p-1/2}{\sqrt{\hat p(1-\hat p)}}\sqrt n,\quad m=2t_{n-1}[t]-1
$$

- $\hat p$: mean of the n binary predictions from the meta-classifiers
- $n$: number of classifiers
- $t_{n-1}$: Student-t CDF with n-1 degrees of freedom
- **Use:** Bet sizing from an ensemble of IID classifiers.
- **Where:** p. 76

### MDI impurity gain

$$
\Delta g[t,f]=i[t]-\frac{N_t^{(0)}}{N_t}i[t^{(0)}]-\frac{N_t^{(1)}}{N_t}i[t^{(1)}]
$$

- $i[t]$: impurity at node t (entropy or Gini)
- $N_t^{(0)},N_t^{(1)}$: number of samples in each child node
- $N_t$: number of samples at node t
- $f$: feature used for the split
- **Use:** MDI feature importance, computed as the weighted average gain per feature.
- **Where:** p. 84

### Probability-weighted accuracy

$$
PWA=\frac{\sum_n y_n(p_n-K^{-1})}{\sum_n(p_n-K^{-1})}
$$

- $p_n$: highest predicted class probability for observation n
- $y_n$: 1 if the prediction is correct, else 0
- $K$: number of classes
- **Use:** Scoring classifiers so that confident errors are penalized.
- **Where:** p. 89

### Minimum-variance / max-Sharpe weights

$$
\omega^*=\frac{V^{-1}a}{a'V^{-1}a}
$$

- $V$: covariance matrix
- $a$: 1_N gives minimum variance; \mu gives maximum Sharpe
- **Use:** Allocator inside NCO and the Markowitz benchmark.
- **Where:** p. 99

### Precision under multiple testing

$$
\text{precision}=\frac{(1-\beta^K)\theta}{(1-\beta^K)\theta+1-(1-\alpha)^K},\quad \text{recall}=1-\beta^K
$$

- $\theta$: odds ratio of true to false strategies
- $\alpha,\beta$: Type I and Type II error rates of a single test
- $K$: number of independent trials
- **Use:** Estimating the share of discoveries that are true.
- **Where:** p. 112, p. 113

### Sharpe ratio asymptotic distribution (Mertens)

$$
(\widehat{SR}-SR)\xrightarrow{a}N\left[0,\frac{1+\frac12SR^2-\gamma_3SR+\frac{\gamma_4-3}{4}SR^2}{T}\right]
$$

- $\gamma_3$: skewness of returns
- $\gamma_4$: kurtosis of returns
- $T$: number of observations
- **Use:** Standard error of the Sharpe ratio for non-Normal returns.
- **Where:** p. 114

### False Strategy theorem

$$
\frac{E[\max_k\{\widehat{SR}_k\}]}{\sqrt{V[\{\widehat{SR}_k\}]}}\approx(1-\gamma)Z^{-1}\left[1-\frac1K\right]+\gamma Z^{-1}\left[1-\frac{1}{Ke}\right]
$$

- $K$: number of independent trials
- $\gamma$: Euler-Mascheroni constant (≈0.5772)
- $e$: Euler's number
- $Z^{-1}$: inverse standard Normal CDF
- **Use:** Expected maximum Sharpe ratio under zero skill.
- **Where:** p. 115, p. 134

### Deflated Sharpe Ratio

$$
\widehat{DSR}=Z\left[\frac{(\widehat{SR}-E[\max_k\{\widehat{SR}_k\}])\sqrt{T-1}}{\sqrt{1-\hat\gamma_3\widehat{SR}+\frac{\hat\gamma_4-1}{4}\widehat{SR}^2}}\right]
$$

- $\widehat{SR}$: non-annualized Sharpe of the selected strategy
- $T$: number of return observations
- $\hat\gamma_3,\hat\gamma_4$: sample skewness and kurtosis
- **Use:** Testing whether the selected strategy beats the hurdle implied by multiple testing.
- **Where:** p. 119

### Cluster aggregation and Sharpe variance across trials

$$
w_k=\frac{\Sigma_k^{-1}1_k}{1_k'\Sigma_k^{-1}1_k},\ S_{k,t}=\sum_{i\in C_k}w_{k,i}r_{i,t},\ E[V[\{\widehat{SR}_k\}]]=\frac{V[\{\widehat{aSR}_k\}]}{Frequency_{k^*}}
$$

- $C_k$: cluster k of trials
- $\Sigma_k$: covariance of trial returns within cluster k
- $\widehat{aSR}_k$: annualized Sharpe of cluster k = \widehat{SR}_k\sqrt{Frequency_k}
- $k^*$: selected cluster
- **Use:** Estimating V for the DSR.
- **Where:** p. 120, p. 122

### Šidák-adjusted familywise test

$$
\hat z[SR^*]=\frac{(\widehat{SR}-SR^*)\sqrt{T-1}}{\sqrt{1-\hat\gamma_3\widehat{SR}+\frac{\hat\gamma_4-1}{4}\widehat{SR}^2}},\quad \alpha_K=1-Z[\hat z[0]]^{E[K]}
$$

- $E[K]$: effective number of trials, estimated by ONC
- $\alpha_K$: familywise false positive probability
- $SR^*$: hypothesized true Sharpe ratio
- **Use:** Familywise Type I error of the best strategy.
- **Where:** p. 123, p. 124

### Familywise Type II error

$$
\beta_K=\left(Z\left[Z^{-1}[(1-\alpha_K)^{1/K}]-\theta\right]\right)^K,\quad \theta=\frac{SR^*\sqrt{T-1}}{\sqrt{1-\hat\gamma_3\widehat{SR}+\frac{\hat\gamma_4-1}{4}\widehat{SR}^2}}
$$

- $\theta$: noncentrality term (not the odds ratio of Section 8.2)
- $SR^*$: true Sharpe under the alternative hypothesis
- **Use:** Power analysis: the smallest detectable true Sharpe ratio.
- **Where:** p. 126, p. 129

## Strategies

### Nested Clustered Optimization (NCO) allocation

- **Edge:** Confines signal-induced instability inside clusters, so that the optimization across clusters runs on a nearly diagonal covariance. This cuts estimation error in the weights and the turnover it causes.
- **Signals:** (1) Denoise the covariance with the Marcenko-Pastur fit and constant residual eigenvalues (when T/N is low). (2) Run ONC/k-means on the correlation matrix, or on |corr| for long-short books with negative correlations. (3) Compute minimum-variance or max-Sharpe weights within each cluster. (4) Form the reduced covariance wIntra' V wIntra and reduced means wIntra' mu. (5) Optimize across clusters. (6) Final weight = intra-cluster weight × inter-cluster weight.
- **Parameters:** maxNumClusters = half the number of assets; n_init=10; KDE bandwidth .01 for denoising (0 = no denoising); allocator minVarPort or max-Sharpe (any allocator, such as CLA or Black-Litterman, can be plugged in). Rebalancing frequency is not specified.
- **Limitations:** Evidence comes only from Monte Carlo on a block-diagonal correlation matrix, not from market backtests. It depends on the clusters being well identified. Adding Ledoit-Wolf shrinkage made results worse. The book has an inconsistency on block sizes and shrinkage figures. Run Monte Carlo on your own {mu, V} to choose the method.
- **Where:** p. 104, p. 105, p. 106, p. 107, p. 108, p. 109, p. 110

### Meta-labeled bet sizing on a primary signal

- **Edge:** Separates the choice of side from the choice of size. Filtering out false positives raises precision, and probability-based sizing puts larger bets on higher-confidence signals.
- **Signals:** The primary model (theory, factor or rule) gives the side. Label each primary signal by its outcome, for example with the triple-barrier method (1 = gain, 0 = loss). Train a secondary classifier, possibly using the primary prediction as a feature. Size with m = 2Z[z]-1, where z = (p-1/2)/sqrt(p(1-p)), or with the ensemble t-statistic version.
- **Parameters:** Exercise setup: E-mini S&P 500 volume bars; triple barrier with maximum holding period = average number of bars per day and horizontal barriers at two standard deviations of bar returns; random-forest primary model with features mean return, volatility, skewness, kurtosis and moving-average differences.
- **Limitations:** No empirical performance is reported. Ensemble sizing assumes IID classifiers. Precision is gained at the cost of recall.
- **Where:** p. 75, p. 76, p. 79

### Multiple-testing screen for strategy selection (DSR / FWER)

- **Edge:** Rejects strategies whose best backtested Sharpe is consistent with luck once the number of trials and the shape of returns are accounted for.
- **Signals:** Record every trial. Cluster trial returns with ONC to get E[K]. Aggregate each cluster with minimum-variance weights. Annualize Sharpe ratios and compute V. Compute E[max SR] with the False Strategy theorem and then the DSR. Alternatively compute z[0] and alpha_K = 1 - Z[z]^{E[K]}, and reject unless alpha_K is small. Check power with beta_K.
- **Parameters:** Book example: SR 0.0791 non-annualized, skewness -3, kurtosis 10, T=1,250 daily observations, E[K]=10, giving alpha_K≈0.0608.
- **Limitations:** Assumes stationary, ergodic returns. E[K] from clustering is described as conservative. Results are sensitive to estimates of V and K. It cannot catch overfitting from trials that were not recorded.
- **Where:** p. 119, p. 120, p. 122, p. 123, p. 124, p. 126

### Clustered feature importance screen

- **Edge:** Identifies the variables that carry information before any functional form is specified, and is robust to multicollinearity.
- **Signals:** Cluster features with ONC on a correlation or VI distance, residualizing if silhouettes are low. Fit bagged trees. Compute clustered MDI (sum within cluster) and clustered MDA (shuffle the whole cluster; 10-fold CV; negative log-loss or PWA). Drop clusters whose importance is about zero.
- **Parameters:** Bagged entropy trees: max_features=1, class_weight balanced, n_estimators=1000; KFold n_splits=10; ONC maxNumClusters=10.
- **Limitations:** MDA is computationally costly and unbounded. MDI is in-sample. Plain KFold on financial time series needs purging (not covered here). Rankings depend on the labeling method.
- **Where:** p. 85, p. 88, p. 91, p. 92, p. 93, p. 97

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 59.85% | Reduction in RMSE of minimum-variance weights from denoising | Monte Carlo, 10 blocks of 50 assets, intrablock correlation 0.5, T=1,000, 1,000 iterations | backtest | p. 41 |
| 30.22% | Reduction in RMSE of minimum-variance weights from Ledoit-Wolf shrinkage | Same Monte Carlo | backtest | p. 41 |
| 1.70E-03 | Minimum-variance weight RMSE with denoising plus shrinkage (vs 4.95E-03 raw) | Same Monte Carlo | backtest | p. 41 |
| 94.44% | Reduction in RMSE of max-Sharpe weights from denoising | Same Monte Carlo; RMSE 9.48E-01 raw vs 5.27E-02 denoised | backtest | p. 41, p. 42 |
| 70.77% | Reduction in RMSE of max-Sharpe weights from Ledoit-Wolf shrinkage | Same Monte Carlo | backtest | p. 42 |
| .6768 | Fitted noise variance sigma^2 (about 32.32% of variance is signal) | Synthetic matrix, 1,000 columns, 100 injected factors | argument | p. 34 |
| 251 | Condition number | 500x500 correlation matrix with two equal blocks, intrablock correlation 0.5 | argument | p. 103 |
| 47.02% | Reduction in RMSE of minimum-variance weights, NCO vs Markowitz | Monte Carlo, 1,000 covariance draws of 1,000 observations; RMSE 7.95E-03 vs 4.21E-03 | backtest | p. 108 |
| 54.83% | Reduction in RMSE of max-Sharpe weights, NCO vs Markowitz | Same Monte Carlo; RMSE 7.02E-02 vs 3.17E-02 | backtest | p. 108, p. 109 |
| 86.09% | False discovery rate at p-value 0.05 | Illustration: prior of 1 true strategy in 100, alpha 0.05, beta 0.2 | argument | p. 112 |
| 3.26 | Expected maximum Sharpe ratio across 1,000 trials with true SR zero and V=1 | False Strategy theorem / Monte Carlo | projection | p. 117 |
| 0.7% | Largest relative overestimate of the theorem vs experiment (near K≈50) | Monte Carlo validation, K from 10 to 10^6 | backtest | p. 118 |
| 6,385 | Number of backtested return series on one universe, clustered by ONC into 4 effective strategies | Real research example of estimating the effective number of trials | live | p. 120 |
| 0.0608 | Familywise false positive probability alpha_K | Illustration: annualized SR approx. 1.25, skewness -3, kurtosis 10, 1,250 daily observations, E[K]=10 (0.0062 if E[K]=1; 0.0261 if returns were Normal) | argument | p. 124 |
| 0.0249 | Familywise Type II error beta_K | True annualized SR 1.0, ten trials, alpha_K≈0.0608; individual beta≈0.6913 | argument | p. 126 |
| 0.64 | Normalized mutual information (correlation approx. 0) | Synthetic y=100\|x\|+e, 5,000 draws | argument | p. 55 |
| 10% | Intraday S&P 500 drop relative to the open during the May 6, 2010 flash crash, followed by a 5% rally into the close | Author's account of HFT liquidity-provision systems | live | p. 8 |
| 0.65% | Share of Economics ∩ Statistics & Probability journal articles that mention ML terms | Web of Science, November 26, 2018 (89 of 13,772) | argument | p. 20 |

## Limitations

- Almost all quantitative evidence comes from Monte Carlo experiments on stylized block-diagonal data-generating processes, not from out-of-sample market performance. (p. 38, p. 107)
- Conclusions drawn from synthetic data depend on how well the estimated data-generating process represents reality. (p. 14, p. 131)
- Several figures and code snippets in the book are internally inconsistent: '0.04%' vs a 94.44% reduction, NCO block sizes, shrunk Markowitz RMSE exceeding the raw RMSE despite a claimed reduction, trend-scanning code storing the wrong t1, and the sign of NegAL. (p. 41, p. 75, p. 89, p. 107, p. 108)
- A detoned correlation matrix is singular, so it cannot be fed directly into mean-variance optimization. (p. 38)
- MDA can understate the importance of dependent features, is unbounded and is costly to compute. MDI is in-sample. PCA orthogonalization does not remove nonlinear redundancy. (p. 86, p. 87, p. 90)
- The False Strategy theorem assumes independent Gaussian trials and gives no error bound. Its validity is checked only by simulation. (p. 115, p. 118)
- Entropy-based measures need discretization, and the estimates depend on the choice of bins. (p. 47, p. 51)
- Fixed-horizon labels are non-stationary under time bars and ignore the price path. Triple-barrier labels depend on barrier touches that can be decided by a thin margin. (p. 72, p. 73)
- Backtests cannot simulate black swans or explain why a strategy profits. They can show a false positive but cannot prove a true positive. (p. 9, p. 15)

## Quotes

_None identified._

## Glossary

- **Condition number**: Ratio of the largest to the smallest eigenvalue (by modulus) of a matrix. High values mean an unstable inverse.
- **Train-set overfitting**: A specification flexible enough to fit noise. Remedies are cross-validation, regularization and ensembles.
- **Test-set overfitting**: Selection bias from repeatedly testing on the same data and keeping the best result.
- **SBuMT**: Selection bias under multiple testing.
- **FWER**: Familywise error rate: the probability of at least one false positive across K tests.
- **Šidák correction**: Single-test alpha = 1-(1-alpha_K)^{1/K}. Bonferroni is its first-order approximation.
- **MDI**: Mean-decrease impurity: impurity gain from a feature, weighted across tree nodes.
- **MDA**: Mean-decrease accuracy (permutation importance): the drop in out-of-sample score after shuffling a feature.
- **CPCV**: Combinatorial purged cross-validation, which generates many backtest paths.
- **ONC**: Optimal Number of Clusters algorithm based on silhouette quality and recursive re-clustering.
- **NCO**: Nested Clustered Optimization: optimize within clusters, then across clusters.
- **HRP**: Hierarchical risk parity, an ML-based allocation method from López de Prado (2016).
- **Variation of information**: H[X|Y]+H[Y|X], a metric of the information two variables do not share.
- **Meta-labeling**: Secondary model that predicts whether a primary signal succeeds, used for sizing.
- **PWA**: Probability-weighted accuracy, which penalizes confident misclassifications.
- **Effective number of trials**: Number of independent strategy clusters among all backtested variants, estimated with ONC.
