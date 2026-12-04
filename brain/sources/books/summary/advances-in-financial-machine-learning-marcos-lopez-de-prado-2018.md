---
id: book-advances-in-financial-machine-learning-marcos-lopez-de-prado-2018
title: "Advances in Financial Machine Learning"
authors: "Marcos López de Prado"
year: "2018"
topics: ["machine-learning", "backtest-overfitting", "cross-validation", "portfolio-construction", "position-sizing", "market-microstructure", "time-series", "statistical-testing"]
source: {"pdf": "advances-in-financial-machine-learning-marcos-lopez-de-prado-2018.pdf", "sha256": "4179e6720baea779daef33a36c54716ee04bc1a389c8a9f43584934c7369680c", "pages": 218}
distilled: {"date": "2026-12-03", "input_sha256": "30bd9e5bf1157c78db437ff634096252fbef80c8d31d045b6b300a0ade51cebd", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 3, "cost_usd": 1.2585, "input_tokens": 121641, "output_tokens": 51767, "seconds": 338.33799999999997}
alerts: ["number '-2.2252' (ADF statistic at d=0.3) does not appear in the input", "number '-3.2733' (ADF statistic at d=0.4) does not appear in the input", "number '-46.9114' (ADF statistic at d=1 (returns)) does not appear in the input", "cited id does not exist: [t-n]", "copied from the source: bar sigma 2 left bar rho frac 1 bar rho n right"]
---

# Advances in Financial Machine Learning

Marcos López de Prado, 2018

## TL;DR

- Label with the triple-barrier method, not with fixed-horizon returns. Profit-take and stop-loss levels scale with an EWMA estimate of volatility, plus a vertical time barrier. Then use meta-labeling: a primary model picks the side, and a secondary classifier learns whether to take the trade and how large to make it. (p. 12, p. 26, p. 27, p. 31, p. 32)
- Financial labels overlap in time, so samples are not IID. Weight each sample by its average uniqueness, which is the mean of 1/concurrency over the label's life. Use the sequential bootstrap, and in standard k-fold CV purge and embargo the training data to stop leakage. (p. 37, p. 38, p. 63, p. 65, p. 66)
- Fractional differentiation with a fixed-width window (FFD) finds the smallest d that makes a log-price series stationary under ADF. Integer differencing (returns) throws away memory that this approach keeps. On liquid futures the book says every series is stationary for d < 0.6. (p. 46, p. 51, p. 53, p. 55)
- Backtests should not be the research tool, because selecting from many trials inflates Sharpe ratios. Judge strategies with feature importance (MDI/MDA/SFI), combinatorial purged CV, which gives a distribution of Sharpe ratios across paths, and the deflated Sharpe ratio, which corrects for the number of trials and their variance. (p. 12, p. 69, p. 96, p. 98, p. 126, p. 127)
- Hierarchical Risk Parity builds a portfolio in three steps: tree-cluster the correlation distance, quasi-diagonalize the covariance, then bisect recursively with inverse-variance splits. It never inverts the covariance matrix, so it avoids the instability of Markowitz/CLA. The book presents it as more resilient than CLA or IVP to both idiosyncratic and common shocks. (p. 136, p. 137, p. 143, p. 146, p. 147)
- Size bets from the classifier's probability with a z-test mapped through the normal CDF. Average over active signals and discretize the result to avoid overtrading. You can also pick stop-loss and profit-take rules from O-U simulations fitted to the data, so the trading rule itself is never fitted on a historical backtest. (p. 86, p. 88, p. 89, p. 100, p. 102)

## Key concepts

### Information-driven bars

- **Definition:** Bars sampled when cumulative tick, volume or dollar activity, or the signed imbalance or run of trades, passes a threshold set by its expected value, rather than at fixed clock times.
- **Intuition:** Sampling follows the arrival of information, so the resulting returns are closer to IID and normal than time bars.
- **When to use:** Building features or labels from tick data. Use imbalance or run bars to catch informed order flow early.
- **Where:** p. 12, p. 14, p. 15, p. 16, p. 17, p. 18

### ETF trick

- **Definition:** A basket or spread is modeled as a single total-return series K_t. Holdings are reset on rebalance bars, carry and dividends are folded in, and rebalance costs are booked as a negative dividend.
- **Intuition:** Turns a multi-leg, rolled or rebalanced product into one tradable price series with no negative prices and no fake roll gaps.
- **When to use:** Modeling spreads, baskets or rolled futures as one instrument.
- **Where:** p. 19

### CUSUM filter

- **Definition:** A symmetric cumulative-sum filter that records an event when the cumulative deviation of the series from its expectation passes h, then resets that side to zero.
- **Intuition:** Samples only after a meaningful run-up or run-down, not on every bar.
- **When to use:** Choosing event times at which to label and train a model.
- **Where:** p. 23, p. 24

### Triple-barrier labeling

- **Definition:** Each event has an upper (profit-take) barrier, a lower (stop-loss) barrier and a vertical (time) barrier. Horizontal widths are multiples of the volatility target. The label is the sign of the return at whichever barrier is touched first.
- **Intuition:** Labels depend on the path and match how positions are actually managed.
- **When to use:** Supervised classification of trading outcomes.
- **Where:** p. 27, p. 28, p. 29, p. 30

### Meta-labeling

- **Definition:** A secondary binary model predicts whether the primary model's side bet will make money (label 1 if PnL > 0, else 0). Its probability then sets the bet size.
- **Intuition:** Separates side from size, filters false positives and raises the F1 of a high-recall primary model.
- **When to use:** When you already have a discretionary or fundamental signal that gives the side.
- **Where:** p. 31, p. 32, p. 33

### Average uniqueness and sequential bootstrap

- **Definition:** Uniqueness at time t is 1/c_t, with c_t the number of concurrent labels. A label's average uniqueness is the mean over its life. The sequential bootstrap draws each sample with probability proportional to its uniqueness given the samples already drawn.
- **Intuition:** Overlapping labels carry redundant information. Down-weighting them lowers correlation between bagged estimators.
- **When to use:** Bagging or random forests on overlapping labels. Set max_samples to the average uniqueness.
- **Where:** p. 36, p. 37, p. 38, p. 39, p. 60

### Fractional differentiation (FFD)

- **Definition:** Apply (1-B)^d for real d, with weights truncated below a threshold so the window has a fixed width. Choose the smallest d whose ADF statistic passes the 95% critical value.
- **Intuition:** Gets stationarity while keeping as much memory, and correlation with the original price, as possible.
- **When to use:** Building stationary features from price levels.
- **Where:** p. 46, p. 51, p. 52, p. 53

### Purging and embargo

- **Definition:** Remove training observations whose label intervals overlap a test interval (purging). Also remove a fraction of bars right after each test set (embargo).
- **Intuition:** Stops test information leaking into training through overlapping labels and serial correlation.
- **When to use:** Any CV or hyperparameter search on financial labels.
- **Where:** p. 63, p. 64, p. 65, p. 66

### MDI / MDA / SFI feature importance

- **Definition:** MDI is in-sample mean impurity decrease. MDA is the out-of-sample loss in score when a feature is permuted, under purged CV. SFI is the out-of-sample score of each feature on its own.
- **Intuition:** Research should ask which features matter, not which backtest looks best. MDI and MDA suffer from substitution effects among correlated features; SFI does not.
- **When to use:** Instead of iterating on backtests, and to check against the PCA ranking of features.
- **Where:** p. 68, p. 69, p. 70, p. 71, p. 73

### Combinatorial purged cross-validation (CPCV)

- **Definition:** Split the data into N groups and test every combination of k groups, purging and embargoing each time. The splits recombine into φ[N,k] full backtest paths.
- **Intuition:** Gives a distribution of out-of-sample Sharpe ratios instead of the single path you get from walk-forward.
- **When to use:** Backtesting a strategy while limiting false discoveries.
- **Where:** p. 96, p. 98

### Deflated Sharpe ratio

- **Definition:** The PSR evaluated against a benchmark SR* equal to the expected maximum Sharpe ratio among N trials whose Sharpe ratios have variance V.
- **Intuition:** Corrects for selection bias from multiple testing, and for non-normal returns and short samples.
- **When to use:** Reporting any strategy chosen from several trials.
- **Where:** p. 126, p. 127, p. 128

### Hierarchical Risk Parity

- **Definition:** Single-linkage clustering on the distance-of-distances matrix, quasi-diagonalization of the covariance, and recursive bisection that splits weight by the inverse-variance-weighted variance of each half.
- **Intuition:** Uses the hierarchical structure of correlations and never inverts an ill-conditioned covariance.
- **When to use:** Allocation across many correlated assets, when out-of-sample stability matters.
- **Where:** p. 137, p. 138, p. 142, p. 143, p. 146

### Structural-break / explosiveness tests (SADF)

- **Definition:** For a fixed end point, take the supremum of ADF t-statistics over all start points, to detect bubble-like explosive regimes.
- **Intuition:** Picks up a regime moving from random walk to explosive and back, which a single ADF test misses.
- **When to use:** As a feature for regime or bubble detection.
- **Where:** p. 158, p. 159, p. 160

### Microstructural features

- **Definition:** Roll spread, Corwin-Schultz high-low spread, Kyle/Amihud/Hasbrouck lambdas, PIN and VPIN.
- **Intuition:** Measure liquidity, price impact and the probability of informed trading.
- **When to use:** Feature engineering from trade and bar data.
- **Where:** p. 178, p. 179, p. 182, p. 183, p. 185, p. 186

### Entropy features

- **Definition:** Plug-in and Lempel-Ziv/Kontoyiannis estimators of the entropy rate of encoded return series. Redundancy and mutual information follow from them.
- **Intuition:** Low entropy means compressible, more predictable price action.
- **When to use:** Features for market efficiency or regime state.
- **Where:** p. 167, p. 168, p. 170, p. 172

## Formulas

### Tick imbalance bar trigger

$$
T^*=\arg\min_T\left\{\left|\sum_{t=1}^T b_t\right|\ge E_0[T]\,|2P[b_t=1]-1|\right\}
$$

- $b_t$: tick rule sign (±1, carried forward when the price is unchanged)
- $E_0[T]$: expected bar length in ticks
- $P[b_t=1]$: probability of a buy tick
- **Use:** Close a bar when signed tick imbalance exceeds its expectation
- **Where:** p. 15

### Symmetric CUSUM filter

$$
S_t^+=\max\{0,S_{t-1}^++y_t-E_{t-1}[y_t]\},\; S_t^-=\min\{0,S_{t-1}^-+y_t-E_{t-1}[y_t]\}
$$

- $y_t$: observed series, e.g. price
- $E_{t-1}[y_t]$: prior expectation of y_t
- $S^\pm$: upside and downside cumulative sums; an event fires when either passes h in absolute value
- **Use:** Event-based sampling
- **Where:** p. 23

### Fractional differencing weights

$$
\omega_0=1,\;\omega_k=-\omega_{k-1}\frac{d-k+1}{k},\;\tilde X_t=\sum_{k}\omega_k X_{t-k}
$$

- $d$: real differencing order
- $\omega_k$: weight on lag k
- $X_t$: original series, e.g. log price
- **Use:** Make a series stationary while keeping memory
- **Where:** p. 46, p. 48

### Return-attribution sample weight

$$
\tilde w_i=\left|\sum_{t=t_{i,0}}^{t_{i,1}}\frac{r_{t-1,t}}{c_t}\right|,\quad w_i=\tilde w_i I\left(\sum_j\tilde w_j\right)^{-1}
$$

- $r_{t-1,t}$: return over bar t (log return in the code)
- $c_t$: number of concurrent labels at t
- $I$: number of labels
- **Use:** Weight samples by the absolute return each label uniquely earned
- **Where:** p. 43

### Time-decay factor

$$
d=\max\{0,a+bx\},\;a=1-b\sum\bar u_i,\;b=\begin{cases}(1-c)(\sum\bar u_i)^{-1}&c\in[0,1]\\ [(c+1)\sum\bar u_i]^{-1}&c\in(-1,0)\end{cases}
$$

- $x$: cumulative uniqueness
- $\bar u_i$: average uniqueness of label i
- $c$: user parameter setting the weight of the oldest observation
- **Use:** Down-weight older observations, measured in uniqueness rather than calendar time
- **Where:** p. 44

### Bagging variance

$$
V\left[\frac1N\sum_{i=1}^N\varphi_i[c]\right]=\bar\sigma^2\left(\bar\rho+\frac{1-\bar\rho}{N}\right)
$$

- $N$: number of estimators
- $\bar\sigma^2$: average estimator variance
- $\bar\rho$: average correlation between estimators
- **Use:** Shows that bagging reduces variance only when \bar\rho<1
- **Where:** p. 56

### Bet size from probability

$$
z=\frac{\tilde p-1/\|X\|}{\sqrt{\tilde p(1-\tilde p)}},\quad m=x(2Z[z]-1)
$$

- $\tilde p$: highest predicted class probability
- $\|X\|$: number of classes
- $x$: predicted side
- $Z$: standard normal CDF
- **Use:** Map classifier confidence to a position in [-1,1]
- **Where:** p. 86

### Dynamic sizing sigmoid and limit price

$$
m[\omega,x]=\frac{x}{\sqrt{\omega+x^2}},\;\hat q=\text{Int}[m[\omega,f_i-p_t]Q],\;L[f_i,\omega,m]=f_i-m\sqrt{\frac{\omega}{1-m^2}},\;\omega=x^2(m^{*-2}-1)
$$

- $f_i$: forecast price
- $p_t$: market price
- $Q$: maximum absolute position
- $\omega$: sigmoid width, calibrated so that size m^* occurs at divergence x
- **Use:** Target position and breakeven limit price as price converges to the forecast
- **Where:** p. 90

### CPCV number of paths

$$
\varphi[N,k]=\frac kN\binom{N}{N-k}=\frac{\prod_{i=1}^{k-1}(N-i)}{(k-1)!}
$$

- $N$: number of groups
- $k$: test groups per split
- **Use:** Count the backtest paths CPCV produces
- **Where:** p. 96

### Variance of mean path Sharpe under CPCV

$$
\sigma^2[\mu_i]=\varphi^{-1}\sigma_i^2(1+(\varphi-1)\bar\rho_i)
$$

- $\sigma_i^2$: variance of Sharpe ratios across paths
- $\bar\rho_i$: average off-diagonal correlation between paths
- $\varphi$: number of paths
- **Use:** Argues CPCV gives fewer false discoveries than WF or CV
- **Where:** p. 98

### Probabilistic Sharpe ratio

$$
\widehat{PSR}[SR^*]=Z\left[\frac{(\widehat{SR}-SR^*)\sqrt{T-1}}{\sqrt{1-\hat\gamma_3\widehat{SR}+\frac{\hat\gamma_4-1}{4}\widehat{SR}^2}}\right]
$$

- $\widehat{SR}$: estimated (non-annualized) Sharpe ratio
- $SR^*$: benchmark Sharpe ratio
- $T$: number of returns
- $\hat\gamma_3,\hat\gamma_4$: skewness and kurtosis of returns
- $Z$: standard normal CDF
- **Use:** Probability that the true Sharpe exceeds the benchmark
- **Where:** p. 126

### Deflated Sharpe benchmark

$$
SR^*=\sqrt{V[\{\widehat{SR}_n\}]}\left((1-\gamma)Z^{-1}\left[1-\frac1N\right]+\gamma Z^{-1}\left[1-\frac1Ne^{-1}\right]\right)
$$

- $N$: number of independent trials
- $V[\{\widehat{SR}_n\}]$: variance of Sharpe ratios across trials
- $\gamma$: Euler-Mascheroni constant ≈0.5772156649
- $Z^{-1}$: inverse standard normal CDF
- **Use:** Expected maximum Sharpe under the null, plugged into PSR to get the DSR
- **Where:** p. 97, p. 127

### Return concentration (HHI)

$$
h^+=\frac{\sum_t (w_t^+)^2-\|w^+\|^{-1}}{1-\|w^+\|^{-1}},\quad w_t^+=r_t^+\left(\sum_t r_t^+\right)^{-1}
$$

- $r_t^+$: non-negative returns
- $\|w^+\|$: number of positive returns
- **Use:** Measure how concentrated gains are (losses use h^- on negative returns)
- **Where:** p. 123

### Sharpe from precision (symmetric and asymmetric payouts)

$$
\theta[p,n,\pi_-,\pi_+]=\frac{(\pi_+-\pi_-)p+\pi_-}{(\pi_+-\pi_-)\sqrt{p(1-p)}}\sqrt n
$$

- $p$: precision (probability of a profitable bet)
- $n$: bets per year
- $\pi_+,\pi_-$: profit-take and stop-loss payoffs
- **Use:** Strategy risk: the precision or frequency needed to hit a target Sharpe. The symmetric case reduces to (2p-1)/(2\sqrt{p(1-p)})\sqrt n
- **Where:** p. 130, p. 131

### Implied precision

$$
p=\frac{-b+\sqrt{b^2-4ac}}{2a},\;a=(n+\theta^2)(\pi_+-\pi_-)^2,\;b=(2n\pi_--\theta^2(\pi_+-\pi_-))(\pi_+-\pi_-),\;c=n\pi_-^2
$$

- $\theta$: target annualized Sharpe ratio
- $n$: bets per year
- $\pi_\pm$: payoffs
- **Use:** Minimum precision required for a target Sharpe
- **Where:** p. 131, p. 132

### O-U price process for synthetic trading-rule search

$$
P_{i,t}=(1-\varphi)E_0[P_{i,T_i}]+\varphi P_{i,t-1}+\sigma\varepsilon_{i,t},\quad \tau=-\frac{\log 2}{\log\varphi}
$$

- $E_0[P_{i,T_i}]$: forecast (target) price
- $\varphi$: autoregressive coefficient
- $\sigma$: noise volatility
- $\tau$: half-life
- **Use:** Simulate paths to choose stop-loss and profit-take without a historical backtest
- **Where:** p. 100, p. 102

### HRP correlation distance and distance of distances

$$
d_{i,j}=\sqrt{\tfrac12(1-\rho_{i,j})},\quad \tilde d_{i,j}=\sqrt{\sum_{n=1}^N(d_{n,i}-d_{n,j})^2}
$$

- $\rho_{i,j}$: correlation between assets i and j
- $N$: number of assets
- **Use:** Input to hierarchical clustering
- **Where:** p. 137

### HRP bisection split

$$
\alpha=1-\frac{V_1}{V_1+V_2},\quad V_j=\tilde w_j'\,\text{Cov}_j\,\tilde w_j,\;\tilde w_j\propto\text{diag}(\text{Cov}_j)^{-1}
$$

- $V_j$: variance of half j under within-half inverse-variance weights
- $\alpha$: scaling factor applied to the first half's weights
- **Use:** Allocate between the two halves at each recursion step
- **Where:** p. 143, p. 151

### Supremum ADF

$$
SADF_t=\sup_{t_0\in[1,t-\tau]}\frac{\hat\beta_{t_0,t}}{\hat\sigma_{\beta_{t_0,t}}},\;\Delta y_t=\alpha+\beta y_{t-1}+\sum_{l=1}^L\gamma_l\Delta y_{t-l}+\varepsilon_t
$$

- $y_t$: log price
- $\tau$: minimum sample length
- $t_0$: start of the regression window
- $L$: number of lagged differences
- **Use:** Detect explosive (bubble) behavior
- **Where:** p. 158, p. 159

### Chu-Stinchcombe-White CUSUM on levels

$$
S_{n,t}=\frac{y_t-y_n}{\hat\sigma_t\sqrt{t-n}},\;\hat\sigma_t^2=(t-1)^{-1}\sum_{i=2}^t(\Delta y_i)^2,\;c_\alpha[n,t]=\sqrt{b_\alpha+\log[t-n]}
$$

- $y_t$: log price
- $n$: reference time
- $b_\alpha$: Monte Carlo constant (4.6 at 5%)
- **Use:** Structural-break test on price levels
- **Where:** p. 157

### Corwin-Schultz spread

$$
S_t=\frac{2(e^{\alpha_t}-1)}{1+e^{\alpha_t}},\;\alpha_t=\frac{\sqrt{2\beta_t}-\sqrt{\beta_t}}{3-2\sqrt2}-\sqrt{\frac{\gamma_t}{3-2\sqrt2}}
$$

- $\beta_t$: expected sum over two bars of squared log(High/Low)
- $\gamma_t$: squared log high-low ratio over the two-bar range
- **Use:** Estimate the bid-ask spread from bar highs and lows
- **Where:** p. 179

### VPIN

$$
VPIN=\frac{\sum_{\tau=1}^n|V_\tau^B-V_\tau^S|}{nV}
$$

- $V_\tau^B,V_\tau^S$: buy- and sell-initiated volume in volume bar \tau
- $V$: volume per bar
- $n$: number of bars
- **Use:** Order-flow toxicity feature
- **Where:** p. 186

### Kyle lambda

$$
\Delta p_t=\lambda(b_tV_t)+\varepsilon_t
$$

- $b_t$: aggressor sign
- $V_t$: volume
- $\lambda$: price impact coefficient
- **Use:** Illiquidity feature
- **Where:** p. 182

### Shannon entropy and LZ entropy-rate estimator

$$
H[X]=-\sum_{x\in A}p[x]\log_2p[x],\quad \hat H_{n,k}=\left[\frac1k\sum_{i=1}^k\frac{L_i^n}{\log_2 n}\right]^{-1}
$$

- $A$: alphabet
- $L_i^n$: 1 plus the longest match length at i within a window of n
- $k$: number of positions averaged
- **Use:** Entropy features of encoded returns
- **Where:** p. 167, p. 170

### Log loss

$$
L[Y,P]=-N^{-1}\sum_{n=0}^{N-1}\sum_{k=0}^{K-1}y_{n,k}\log p_{n,k}
$$

- $y_{n,k}$: 1-of-K indicator of the true class
- $p_{n,k}$: predicted probability
- **Use:** Preferred CV scoring because it penalizes confident wrong calls, which matter when probabilities size bets
- **Where:** p. 83

## Strategies

### CUSUM-sampled triple-barrier meta-labeling

- **Edge:** A secondary ML model filters a primary side signal's trades and sizes them by predicted probability. This cuts false positives, and the labels match how trades are actually managed.
- **Signals:** Events come from a symmetric CUSUM filter on prices with threshold h. The primary model supplies a side. Triple barrier: profit-take = ptSl[0]×target and stop = ptSl[1]×target, with target = EWMA std of daily returns (span0=100). The vertical barrier is numDays after the event. The meta-label is 1 if side-adjusted return > 0, else 0. Train bagged trees with uniqueness weights and purged CV, then size = 2Z[z]-1 from the predicted probability, averaged over active bets and discretized.
- **Parameters:** span0=100; minRet filters out small targets; numDays vertical barrier; drop labels rarer than minPct (≈.05); bagging max_samples = average uniqueness; 1000 trees, entropy criterion, balanced class weights; PurgedKFold with an embargo fraction; discretization step d (0.2 in the figure)
- **Limitations:** The book gives no historical performance figures. The edge depends on the primary model. Threshold choices (h, ptSl, numDays) can be overfit. The Snippet 3.6 code has a close-argument inconsistency.
- **Where:** p. 23, p. 26, p. 27, p. 29, p. 31, p. 32, p. 60, p. 86, p. 88, p. 89

### Optimal trading rule from O-U synthetic data

- **Edge:** Chooses stop-loss and profit-take levels from a fitted process rather than from historical backtests, which avoids overfitting the rule.
- **Signals:** Fit φ and σ by OLS of price on lagged price deviation from the forecast. Simulate paths from the observed initial conditions and evaluate a mesh of (stop-loss, profit-take). Exit when PnL passes either barrier or holding exceeds maxHP. Pick the node with the highest Sharpe, or the best stop for a given target, or the best target for a given stop cap.
- **Parameters:** Mesh 20 × 20 over {0.5σ,…,10σ} for each barrier; 100,000 paths; maxHP 100; half-lives tested 5,10,25,50,100; forecasts 0,±5,±10; σ=1
- **Limitations:** Assumes an O-U process with stable parameters. A three-barrier mesh (20 × 20 × 20) is not covered. The heat-map results are images with no stated values.
- **Where:** p. 100, p. 101, p. 102, p. 103, p. 104

### Hierarchical Risk Parity allocation

- **Edge:** Avoids inverting the covariance matrix, so out-of-sample allocations are more stable and diversified than CLA, and correlation-aware unlike IVP.
- **Signals:** Correlation distance → distance of distances → single linkage → quasi-diagonal order → recursive bisection with α = 1 - V1/(V1+V2).
- **Parameters:** Monte Carlo design: estimation window sLength=260, rebalance every 22 observations, nObs=520, 10 assets (5+5 correlated), numIters=1e4
- **Limitations:** Single linkage can chain clusters. The Monte Carlo result values are not captured in this extract. Relies on a correlation estimate.
- **Where:** p. 137, p. 141, p. 143, p. 146, p. 147, p. 153

### Dynamic position sizing toward a forecast price

- **Edge:** Takes profits gradually as the price converges to the forecast and posts limit orders at breakeven prices.
- **Signals:** Target position = Int[Q·(f-p)/√(ω+(f-p)²)]. Order size = target − current position, at the limit price computed from L[f,ω,m].
- **Parameters:** ω calibrated from m*=.95 at divergence x=10; Q=100 in the example
- **Limitations:** Depends on the accuracy of the forecast price. The sigmoid form is arbitrary; a power function is offered as an alternative.
- **Where:** p. 90, p. 91

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| -2.8623 | 95% critical value of the ADF statistic | FFD stationarity test on log prices of liquid futures | argument | p. 55 |
| 0.6 | d below which the book states all series are stationary | Table 5.1, FFD on liquid futures log prices. Note: many series at d=0.3 still have ADF above -2.8623, so the book's companion claim about d < 0.3 looks loose. | backtest | p. 55 |
| -2.2252 | ADF statistic at d=0.3 | ES1 Index (E-mini S&P 500), FFD; not stationary at 95% | backtest | p. 55 |
| -3.2733 | ADF statistic at d=0.4 | ES1 Index, FFD; stationary at 95% | backtest | p. 55 |
| -46.9114 | ADF statistic at d=1 (returns) | ES1 Index | backtest | p. 55 |
| 0.2326 | ADF statistic at d=0 | G 1 Comdty log prices | backtest | p. 55 |
| 12,780 | number of combinatorially symmetric splits for S=16 (as extracted) | CSCV/PBO; the binomial coefficient C(16,8) is actually 12,870 | argument | p. 93 |
| 0.5772156649 | Euler-Mascheroni constant | Expected maximum of IID normals and deflated Sharpe ratio | argument | p. 97 |
| 112.3657 | breakeven limit price of the order | Dynamic sizing example: Q=100, f=115, p=100, order size 97 | argument | p. 90 |
| .95 | calibration bet size m* at divergence 10 | Dynamic bet sizing illustration | argument | p. 90 |
| 100,000 | simulated paths per mesh node | O-U optimal trading rule procedure | argument | p. 102 |
| 20 × 20 | mesh of stop-loss by profit-take nodes | O-U optimal trading rule procedure | argument | p. 101 |
| 14.44% | CLA weight of asset 1 | Table 16.1, simulated 10-asset example (HRP 7.00%, IVP 10.36%) | argument | p. 146 |
| 0.00% | CLA weight on assets 6, 9, 10 | Table 16.1, showing CLA concentration; HRP gives 10.19%, 7.12%, 12.79% | argument | p. 146 |
| 4.6 | b_{0.05} constant in the CSW critical value | Chu-Stinchcombe-White CUSUM test, from Monte Carlo | projection | p. 157 |
| .55 | precision in the simulation | Snippet 15.1, 1000000 symmetric ±1 bets | argument | p. 131 |
| 21 times | slowdown of ASCII vs HDF5 | Processing 10 years of SP500 quotes (603.98 seconds vs about 3.5 hours) | live | p. 216 |
| 0.9 | bet size when the probability of a larger signal is 0.1 | Concurrency-based bet sizing illustration | argument | p. 85 |
| 0.2 | discretization step for bet size | Figure 10.2 | argument | p. 89 |
| .3873 | correlation distance between assets 1 and 2 (ρ=.7) | HRP worked 3-asset example | argument | p. 137 |

## Limitations

- Most empirical results are shown as figure images: heat maps, MDI/MDA/SFI plots, HRP Monte Carlo variances. The extract has no numerical performance figures for them, so the claims are not quantified. (p. 77, p. 105, p. 153)
- The statement that most futures are stationary at d < 0.3 is looser than Table 5.1 supports: many ADF values at d=0.3 remain above -2.8623. (p. 54, p. 55)
- Bagging gives no variance reduction when estimators are highly correlated (ρ̄→1), which is common with overlapping financial labels. (p. 56)
- Walk-forward backtests trace a single path, and early decisions rest on a small share of the data. Plain CV leaks information through overlapping labels unless training data is purged and embargoed. (p. 95, p. 98, p. 63)
- Brown-Durbin-Evans and CSW CUSUM tests depend on an arbitrary starting or reference point. SADF costs O(T²) ADF fits. (p. 156, p. 157, p. 160)
- The evidence that VPIN predicts volatility is contested: Andersen and Bondarenko found it weak when tested by linear regression. (p. 186)
- Several code snippets have apparent bugs: Snippet 3.6 close argument, binSR undefined in Snippet 15.4, a continue that should be a break in Snippet 20.3, argList in mpPandasObj. Probability of strategy failure uses p(1-p) as the scale. (p. 31, p. 133, p. 135, p. 188, p. 193)
- CLA allocations react erratically to shocks; the book notes that rebalancing costs would have made CLA's performance strongly negative. (p. 147)

## Quotes

> "If we had taken into account rebalancing costs, CLA's performance would have been very negative." (p. 147)

## Glossary

- **Tick rule**: Trade sign = sign of the price change, carried forward when the price is unchanged.
- **Concurrency c_t**: Number of labels whose lifespans include bar t.
- **Vertical barrier**: Maximum holding period in triple-barrier labeling.
- **Embargo**: Bars excluded from training right after a test set.
- **PBO**: Probability of backtest overfitting, computed from the logit distribution of out-of-sample ranks across combinatorial splits.
- **IVP**: Inverse-variance portfolio: weights proportional to 1/variance.
- **CLA**: Critical Line Algorithm for mean-variance optimization.
- **Quasi-diagonalization**: Reordering a covariance matrix so similar assets sit next to each other along the diagonal.
- **Time under water**: Time between a high-water mark and the next one.
- **PIN**: Probability of informed trading, αμ/(αμ+2ε).
- **Atoms/molecules**: Indivisible tasks and the groups of them given to each processor.
- **Half-life**: Time for an O-U deviation to halve: -log2/logφ.
