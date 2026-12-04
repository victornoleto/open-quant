---
id: book-testing-and-tuning-market-trading-systems-timothy-masters-2018
title: "Testing and Tuning Market Trading Systems: Algorithms in C++"
authors: "Timothy Masters"
year: "2018"
topics: ["backtesting", "backtest-overfitting", "statistical-testing", "cross-validation", "optimization", "risk-management", "systematic-trading", "new:permutation-tests"]
source: {"pdf": "testing-and-tuning-market-trading-systems-timothy-masters-2018.pdf", "sha256": "cb1111a7f39eddb4b50aebafa99f3485218d98a8a4b3f815087ec1dfde445ddd", "pages": 325}
distilled: {"date": "2026-12-04", "input_sha256": "a949095183e751fc92702efb5ea2a5b4f7c1fd01dbec8790867bca09461f8559", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 8, "cost_usd": 2.2416, "input_tokens": 279244, "output_tokens": 76576, "seconds": 521.401}
alerts: ["cited id does not exist: [i-lookback]", "cited id does not exist: [i-1]"]
---

# Testing and Tuning Market Trading Systems: Algorithms in C++

Timothy Masters, 2018

## TL;DR

- Treat in-sample results as inflated by training bias and by selection bias. Pick among competing systems only on out-of-sample (OOS) results. Get the final unbiased figure from a second, untouched holdout, or from nested walkforward when two optimization stages exist (for example, picking components and then picking a portfolio). (p. 128, p. 132, p. 133, p. 178)
- In walkforward with multi-bar targets, drop min(lookback, lookahead)-1 of the most recent training cases. To avoid variance inflation, use one-bar test folds and advance by the lookahead. On random-walk data, skipping these steps gave a median t of 74.64, where the true value is zero. (p. 138, p. 141, p. 146, p. 147)
- Convert systems to one-bar-ahead returns and judge them on bar returns, not completed-trade returns. Trade-level profit factor and Sharpe ratio are unstable and can be badly misleading. Bound the mean with a t-test or the BCa bootstrap. For profit factor, bootstrap its log. (p. 161, p. 202, p. 230, p. 246)
- Drawdown risk needs a double bootstrap: an outer resample of the OOS set plus inner resamples to get a drawdown quantile. The single bootstrap can understate the frequency of catastrophic drawdowns by more than 10x. (p. 269, p. 270, p. 282)
- Monte Carlo permutation tests can check a finished system, the training process (overfitting) or a whole walkforward 'model factory'. The p-value is (k+1)/(m+1). A best-of-many variant gives a p-value corrected for selection bias. Averaging over permutations also splits in-sample return into skill, trend and training bias. (p. 289, p. 290, p. 297, p. 301)
- Indicator quality matters more than model power. Check indicators for stationarity (gap analysis, oscillation) and relative entropy (aim for 0.5 or more; use monotonic tail cleaning). Start with regularized linear models (elastic net, with lambda chosen by cross validation) before moving to nonlinear ones. (p. 25, p. 29, p. 41, p. 42, p. 66)

## Key concepts

### Log returns

- **Definition:** A return measured as the log of the exit price minus the log of the entry price.
- **Intuition:** Percent returns are asymmetric: a round trip 100 to 110 to 100 looks like a net gain. Log returns are symmetric and comparable across price levels.
- **When to use:** In every simulation and statistic in the book.
- **Where:** p. 14

### Future leak

- **Definition:** Information from the future getting into a simulation of real trading, which biases the estimates upward.
- **Intuition:** Even a tiny leak can make a nearly random system look respectable.
- **When to use:** When auditing any backtest, especially where training and test boundaries meet.
- **Where:** p. 16, p. 17

### Gap analysis of stationarity (STATN)

- **Definition:** Classify each bar's indicator value as above or below a quantile threshold, then make a histogram of run lengths in doubling bins (1, 2, 4, ... >512).
- **Intuition:** The dangerous kind of nonstationarity is slow wandering, which shows up as long runs on one side of the median.
- **When to use:** To screen trend, volatility or custom indicators before building a model.
- **Where:** p. 21, p. 22

### Oscillating indicators

- **Definition:** Express an indicator relative to a basis. Either subtract its lagged value (lag usually equal to the lookback), or subtract a long-lookback version from a short-lookback version.
- **Intuition:** This gives up level information in exchange for location stationarity. The short-minus-long form lets you tune how much of each you keep.
- **When to use:** When an indicator's center wanders over months or years.
- **Where:** p. 25

### Relative entropy of an indicator

- **Definition:** Shannon entropy of a histogram with equal-width bins, divided by log(number of bins), giving a value from 0 to 1.
- **Intuition:** Low entropy means clumps or outliers, which take training attention away from typical cases. Entropy is roughly an upper bound on useful information; it says nothing about relevance.
- **When to use:** To screen every indicator. Below 0.5 is suspicious and below 0.1 is serious.
- **Where:** p. 29, p. 30, p. 33

### Monotonic tail-only cleaning

- **Definition:** Find the shortest interior window that covers 1-2*tail_frac of the sorted data, then squash values outside it exponentially so the tails stay bounded and ordering is preserved.
- **Intuition:** This fixes wild outliers without clipping (which breaks monotonicity) and leaves the interior untouched.
- **When to use:** For indicators or targets with occasional extreme values. Use tail_frac of about 0.01-0.1.
- **Where:** p. 37, p. 38, p. 39

### Elastic-net regularized linear model

- **Definition:** Linear regression with a penalty that blends ridge (alpha=0) and lasso (alpha=1) with strength lambda. It is fit by coordinate descent with soft thresholding, using covariance updates and an active set.
- **Intuition:** Shrinking and selecting predictors cuts noise fitting. Ridge spreads weight across correlated predictors, while lasso picks one of them.
- **When to use:** For model-based systems with many candidate indicators. Use an intermediate alpha, and avoid alpha exactly 1 when predictors are perfectly correlated.
- **Where:** p. 44, p. 46, p. 47, p. 53

### Differential evolution with hill-climbing hybrid

- **Definition:** A population optimizer. Each child = Parent2 + c*(Diff1-Diff2), then crossover with Parent1, and the better of the two survives. The author adds over-initialization and occasional single-parameter hill climbs (coarse grid followed by Brent refinement).
- **Intuition:** Steps scale to the spread of the population, so the method follows narrow ridges. The hill climbs fix DE's weakness at final convergence.
- **When to use:** For nonlinear optimization of rule-based or model-based systems.
- **Where:** p. 76, p. 78, p. 79, p. 80

### Training bias

- **Definition:** How much in-sample performance exceeds out-of-sample performance.
- **Intuition:** It comes mainly from learning noise as if it were pattern, and partly from patterns being under-represented in the training data.
- **When to use:** Estimate it on every optimized system: cheaply with StocBias, more properly with walkforward or permutation.
- **Where:** p. 97, p. 128

### StocBias cheap bias estimate

- **Definition:** Use bar returns from the random (non-guided) trials of an optimizer. For each held-out bar, find the trial that is best on the remaining bars and record its return on the held-out bar. Bias = mean in-sample best minus summed OOS.
- **Intuition:** A leave-one-bar-out approximation built from an optimizer's random initial population.
- **When to use:** For a rough early check. It needs several thousand random trials.
- **Where:** p. 98, p. 101, p. 102

### Hessian-based parameter relationships

- **Definition:** Fit a quadratic to performance using the final DE individuals nearest the optimum. Invert the Hessian to get relative 'variation', parameter correlations and eigen-directions of maximum and minimum sensitivity.
- **Intuition:** These behave like maximum-likelihood standard errors but are valid only in relative terms.
- **When to use:** Optional diagnostics after optimization. Parameters must be scaled to be commensurate.
- **Where:** p. 103, p. 104, p. 111, p. 113

### Parameter sensitivity curves

- **Definition:** Plot performance as one parameter at a time moves across its range, with the others fixed at the optimum.
- **Intuition:** A broad, smooth peak suggests robustness. A narrow peak or several spiky peaks suggest luck and instability.
- **When to use:** Minimal due diligence on every optimized system.
- **Where:** p. 114, p. 115

### Selection bias

- **Definition:** Optimism in the OOS figure of the winner chosen from several competitors by their OOS results.
- **Intuition:** OOS performance mixes skill and luck, so picking the best also picks the luckiest.
- **When to use:** Whenever several systems compete. Use a second holdout, nested walkforward, or a permutation p-value corrected for selection.
- **Where:** p. 132, p. 133, p. 296

### Walkforward analysis

- **Definition:** Train on a window ending before the OOS start, test the next block, roll forward, and pool the OOS results.
- **Intuition:** Imitates live operation. Because pooled results are in time order, drawdown statistics on them are legitimate.
- **When to use:** The default validation method for trading systems. Fold sizes should match the retraining schedule you can actually run live.
- **Where:** p. 135, p. 136

### Guard buffer / OMIT

- **Definition:** Training cases dropped next to the test block: min(lookback, lookahead)-1. In cross validation they are dropped on both sides.
- **Intuition:** With overlapping indicator and target windows, adjacent cases are correlated and leak into the test.
- **When to use:** Any time both lookback and lookahead exceed one bar.
- **Where:** p. 138, p. 149

### Boundary handling for open-ended trades

- **Definition:** Five ways to handle trades that span the end of the training block. The bad one lets trades run on past the end. The good ones: force-close at the end; add a maximum holding time plus a buffer; stop entries max_lookback-1 bars early; convert to one-bar-ahead returns.
- **Intuition:** A profitable trade still open at the end of training steers the optimization and then repeats in the test period.
- **When to use:** For algorithmic systems with unknown holding time. The author prefers the maximum-holding-time method.
- **Where:** p. 159, p. 160, p. 161

### Unbounded lookback

- **Definition:** Decisions that depend on all prior history: exponential smoothing, recursive filters, or state rules such as halting after losses or entering only when flat.
- **Intuition:** With no finite lookback, a clean guard buffer is impossible.
- **When to use:** Check for it before applying lookback-based buffers.
- **Where:** p. 162

### CSCV (combinatorially symmetric cross validation)

- **Definition:** Split a matrix of one-bar returns (systems by bars) into an even number of blocks. For every half/half combination, check whether the in-sample-best system's OOS rank falls at or below the median. Report the fraction of combinations where it does.
- **Intuition:** Measures how far the optimized system dominates its competitors OOS. Values near 0.5 mean the optimization is worthless.
- **When to use:** With grid or random parameter searches (not guided ones) that produce a full return matrix.
- **Where:** p. 164, p. 165, p. 167, p. 169

### Nested walkforward

- **Definition:** Level-1 walkforward produces OOS returns for each competitor. A Level-2 selector, itself walked forward, chooses among competitors using those returns.
- **Intuition:** The second-stage choice must rest on first-stage OOS results, not in-sample ones.
- **When to use:** Portfolio selection, switching between systems, or choosing among performance criteria.
- **Where:** p. 178, p. 179

### Cross validation nested inside walkforward

- **Definition:** Inside each walkforward fold, use CV to pick model complexity or predictors, then test the choice on the next fold.
- **Intuition:** CV uses data efficiently. Its biases hit all complexity candidates roughly equally.
- **When to use:** Choosing complexity in model-based systems; it is rarely useful for rule-based ones.
- **Where:** p. 195, p. 196

### Order-statistic bounds on future returns

- **Definition:** The lower bound is the m-th smallest of n OOS (grouped) returns, with m=np or (n+1)p. The incomplete beta function gives the probability that the true failure rate exceeds a stated q.
- **Intuition:** Gives a monitoring threshold together with a measure of how uncertain that threshold is.
- **When to use:** Monitoring live monthly or quarterly returns for degradation.
- **Where:** p. 249, p. 250, p. 251

### Double bootstrap for drawdown

- **Definition:** The outer loop resamples the OOS set. The inner loop resamples each outer sample to get a drawdown quantile at DD_conf. The bound is the Bound_conf percentile of those outer quantiles.
- **Intuition:** Accounts for the OOS set itself being a random draw, which a single bootstrap ignores.
- **When to use:** Bounding the worst drawdown for a stated future period.
- **Where:** p. 270, p. 271, p. 272

### Monte Carlo permutation test (MCPT)

- **Definition:** Rerun the task on many permutations of price changes (or of target-predictor pairings) and count how often permuted performance equals or beats the original.
- **Intuition:** Permutation destroys real patterns. If the system is worthless, the original's rank is uniform among the permutations.
- **When to use:** Testing a finished system, the training process, or a model factory.
- **Where:** p. 287, p. 288, p. 289, p. 295

### Bar permutation preserving gaps

- **Definition:** Permute close-to-next-open gaps and the intrabar (high, low, close relative to open) trios as two separate series, then rebuild the bars.
- **Intuition:** Permuting open-to-open changes creates unrealistic gaps that can ruin the test.
- **When to use:** Permutation tests on OHLC bar systems.
- **Where:** p. 309, p. 310, p. 313

## Formulas

### Expected return per trade

$$
E[R]=Win\cdot P(Win)-Loss\cdot P(Loss)
$$

- $Win$: average size of a winning trade
- $Loss$: average size of a losing trade
- $P(Win), P(Loss)$: win and loss probabilities
- **Use:** Shows that win rate means nothing unless judged together with win and loss size.
- **Where:** p. 17, p. 18

### Shannon entropy and relative entropy

$$
H(X)=-\sum_{x\in\chi}p(x)\log p(x),\quad H_{rel}=H(X)/\log K
$$

- $p(x)$: proportion of cases in bin x
- $\chi$: set of bins
- $K$: number of bins
- **Use:** Screening indicators for information content.
- **Where:** p. 29

### Moving-window standardization

$$
x'_t=\frac{x_t-\mathrm{center}_W}{\mathrm{spread}_W}
$$

- $x_t$: indicator value at time t
- $center_W$: mean or median over the trailing window W
- $spread_W$: standard deviation or interquartile range over W
- **Use:** Strong stationarity induction (the formula is the note-taker's notation for the book's description).
- **Where:** p. 27

### Tail cleaning map

$$
x'=\begin{cases}min-L(1-e^{s(min-x)}) & x<min\\ max+L(1-e^{s(x-max)}) & x>max\\ x & \text{otherwise}\end{cases},\; L=(max-min)(1-cover),\; s=-1/(max-min)
$$

- $min, max$: ends of the shortest interior window covering the fraction cover of the data
- $cover$: 1-2*tail_frac
- $L$: maximum distance the tails can extend
- **Use:** Monotonic compression of outliers.
- **Where:** p. 39

### Elastic-net criterion

$$
RegErr=\frac{1}{N}\sum_{i=1}^{N}(y_i-x_i^T\beta)^2+2\lambda\sum_{j=1}^{K}\left[\frac{1-\alpha}{2}\beta_j^2+\alpha|\beta_j|\right]
$$

- $y_i$: standardized target
- $x_i$: standardized predictor vector
- $\beta$: coefficients
- $\lambda$: penalty strength
- $\alpha$: ridge/lasso mix in [0,1]
- $N, K$: number of cases and predictors
- **Use:** Training objective of the regularized linear model.
- **Where:** p. 45, p. 46

### Coordinate-descent update with soft threshold

$$
\hat\beta_j=\frac{S(arg_j,\lambda\alpha)}{1+\lambda(1-\alpha)},\; arg_j=\frac1N\sum_i x_{ij}r_i+\beta_j,\; S(z,g)=\mathrm{sign}(z)\max(|z|-g,0)
$$

- $r_i$: residual y_i - \hat y_i
- $S$: soft-threshold operator
- $x_{ij}$: predictor j of case i
- **Use:** Per-coefficient update until convergence.
- **Where:** p. 48, p. 58

### Starting lambda

$$
\lambda_{max}=\max_j\left|\frac1N\sum_i x_{ij}y_i\right|/\alpha
$$

- $\lambda_{max}$: smallest lambda at which every beta is zero
- **Use:** Top of the descending lambda path. The path is geometric down to 0.001 times the start.
- **Where:** p. 63, p. 64

### Third-degree term with reduced correlation

$$
X'=2\frac{X-Min}{Max-Min}-1,\quad X^3\rightarrow 0.5(5X'^3-3X')
$$

- $X$: raw predictor
- $Min, Max$: range from theory or a large sample
- **Use:** Polynomial expansion to make a linear model gently nonlinear.
- **Where:** p. 75

### Guard buffer size

$$
OMIT=\min(\text{lookback},\text{lookahead})-1
$$

- $lookback$: maximum indicator lookback in bars, including the current bar
- $lookahead$: target horizon in bars
- **Use:** Training cases to drop next to the test data.
- **Where:** p. 138, p. 141

### Number of CSCV combinations

$$
N_{comb}=\frac{N_{blocks}!}{(N_{blocks}/2)!\,(N_{blocks}/2)!}
$$

- $N_{blocks}$: even number of return blocks
- **Use:** Count of train/test splits in CSCV.
- **Where:** p. 169

### t-test and lower bound on the mean

$$
t=\frac{\sqrt n\,Mean}{StdDev},\; p=1-CDF_{t}(n-1,t),\; LowerBound=Mean-\frac{StdDev\cdot t_p}{\sqrt n}
$$

- $n$: number of OOS returns
- $t_p$: inverse t CDF at p with n-1 degrees of freedom
- $StdDev$: sample standard deviation (divisor n-1)
- **Use:** Significance test and confidence bound for the mean OOS return.
- **Where:** p. 222, p. 224, p. 225

### BCa bootstrap adjusted fractile

$$
\alpha'=\Phi\left(\hat z_0+\frac{\hat z_0+\Phi^{-1}(\alpha)}{1-\hat a(\hat z_0+\Phi^{-1}(\alpha))}\right),\; \hat z_0=\Phi^{-1}\left(\frac{\#[\hat\theta^{*b}<\hat\theta]}{B}\right),\; \hat a=\frac{\sum_i(\hat\theta_{(\cdot)}-\hat\theta_{(i)})^3}{6[\sum_i(\hat\theta_{(\cdot)}-\hat\theta_{(i)})^2]^{3/2}}
$$

- $\Phi$: standard normal CDF
- $\hat\theta$: full-sample statistic
- $\hat\theta^{*b}$: bootstrap estimates, b=1..B
- $\hat\theta_{(i)}$: jackknife estimate with case i left out
- $\hat\theta_{(\cdot)}$: mean of the jackknife estimates
- **Use:** Bias-corrected, accelerated confidence bounds.
- **Where:** p. 231, p. 232

### Order-statistic tail probability

$$
P(X_{(m)}>Q_q)=1-I_q(m,\,n-m+1),\quad m=\lfloor np\rfloor\text{ or }\lfloor(n+1)p\rfloor
$$

- $X_{(m)}$: m-th smallest OOS return (the bound)
- $Q_q$: true q-quantile of future returns
- $I_q$: regularized incomplete beta function
- $p$: desired failure rate
- **Use:** Probability that the empirical lower bound is too optimistic.
- **Where:** p. 249, p. 250

### Absolute drawdown of cumulative log returns

$$
DD=\max_t\left(\max_{s\le t}C_s-C_t\right),\quad DD_{\%}=100(1-e^{-DD})
$$

- $C_t$: cumulative sum of log returns up to t
- **Use:** Drawdown statistic in the bootstrap bounds.
- **Where:** p. 276, p. 285

### Permutation p-value

$$
p=\frac{k+1}{m+1}
$$

- $k$: number of permutations whose performance equals or beats the original
- $m$: number of permutations
- **Use:** Significance in an MCPT.
- **Where:** p. 289, p. 292

### Partition of total return

$$
Trend=(N_{long}-N_{short})\frac{MarketChange}{n},\; TrainingBias=\overline{PermTotal-Trend_{perm}},\; Unbiased=Total-TrainingBias,\; Skill=Unbiased-Trend
$$

- $N_{long}, N_{short}$: bar counts of long and short positions
- $MarketChange$: log(final/first price) over the training history
- $n$: number of price-change returns
- $PermTotal$: optimized total return on permuted data, averaged over permutations
- **Use:** Split in-sample return into skill, trend and noise.
- **Where:** p. 300, p. 301, p. 302

## Strategies

### Thresholded MA crossover (DEV_MA)

- **Edge:** Trend persistence on the S&P 100 index; used to demonstrate DE optimization and bias diagnostics, not as an endorsed system.
- **Signals:** On log prices, c = MA_short/MA_long - 1. Go long for the next bar if c > long threshold, short if c < -short threshold, otherwise flat. Decide at the close; return is the next bar's change.
- **Parameters:** Long lookback 2 to max_lookback (integer). Short lookback = int(0.01 * pct * long), pct 0.01-99. Thresholds 0 to max_thresh in units of x10000. Objective: total log return. Minimum 20 trades. DE population 100, 10000 overinit, max_bad_gen 300.
- **Limitations:** In-sample only. StocBias puts bias at 0.3221 of 2.671 log return. The long threshold is extremely sensitive. No costs or slippage.
- **Where:** p. 118, p. 120, p. 122, p. 123

### Elastic-net on MA oscillators (CD_MA)

- **Edge:** A regularized linear combination of many short-minus-long MA oscillators predicts the next day's log change. The coefficients came out negative, so the model is mean-reverting.
- **Signals:** Predicted next-day log return from N_long x N_short MA oscillator indicators. Trade in the direction of the prediction.
- **Parameters:** Long lookbacks = Lookback_inc x (1..N_long). Short lookbacks = long x i/(N_short+1). Example run: increment 2, 30 long, 10 short. Alpha about 0.1 (best OOS). Lambda chosen by 10-fold CV. Last year held out.
- **Limitations:** No OOS return numbers reported. Alpha near 1 dropped useful indicators. Very short long lookbacks create duplicate predictors.
- **Where:** p. 70, p. 71, p. 73, p. 74

### Long-only MA breakout (PER_WHAT / BOUND_MEAN)

- **Edge:** Breakouts above a moving average continue.
- **Signals:** Enter long when log price > (1+thresh) x MA. Exit when price < MA. Otherwise hold. Converted to one-bar returns.
- **Parameters:** MA lookback 2 to max_lookback (100 in the example). thresh = 0.01 x k, k=1..10. Walkforward with 1000 training bars and 100 test bars. Criterion: mean return per open-position bar.
- **Limitations:** On SPX it gave about 9.91 percent annualized per open-position bar with p = 0.1000, and the 90 percent lower bound was around zero. The author would not trade it. No costs.
- **Where:** p. 203, p. 207, p. 239

### Market rotation with criterion selection (CHOOSER)

- **Edge:** Markets take turns leading. The performance measure that currently picks winners best is itself chosen from its recent OOS record.
- **Signals:** Each day, for each criterion (total return, raw Sharpe, profit factor over IS_n bars), find the top market. Pick the criterion with the highest total OOS return over the last OOS1_n days. Buy that criterion's top market for one day.
- **Parameters:** IS_n = 1000 bars, OOS1_n = 100. 65 S&P 100 components. 1000-replication permutation test.
- **Limitations:** Final system 19.1151 percent annualized, p=0.027, against 8.7473 for an equal-weight basket. No costs. Current index members with long histories suggest survivorship bias (note-taker caveat). Daily turnover.
- **Where:** p. 185, p. 190, p. 193, p. 194

### Mean reversion of sharp drops in an uptrend (MCPT_BARS)

- **Edge:** A sudden one-bar fall inside a long-term rise should correct on the next bar.
- **Signals:** rise = close[i]-close[i-lookback], drop = close[i-1]-close[i]. Go long if rise >= rise_thr and drop >= drop_thr. Enter at the next open and exit at the open after that.
- **Parameters:** Lookback about 1000+ bars (set by the user). rise_thr = 0.005 x (1..50), drop_thr = 0.0005 x (1..50). Grid search on total log return.
- **Limitations:** On SPX the training permutation p-value was nearly 1.0, so the training process found nothing. The author reads SPX as anti-mean-reversion. Results differ between OEX and SPX, possibly because of different start years.
- **Where:** p. 317, p. 318, p. 319

### MA crossover grid assessed by CSCV

- **Edge:** Trend-following MA crossover on SPX.
- **Signals:** Long if short MA > long MA, short if below, flat if equal. One-bar returns.
- **Parameters:** Long lookback 2 to max_lookback (50, 100 or 150). Short lookback 1 to long-1. 10 or 12 CSCV blocks.
- **Limitations:** CSCV probability 0.004-0.036 shows the optimization adds value relative to competitors, but says nothing about risk or reward. The author noted that crossovers weakened in recent decades.
- **Where:** p. 175, p. 177

### Live-degradation monitoring rule

- **Edge:** Not a strategy but a monitoring rule: detects a system that has stopped working.
- **Signals:** Compute a lower bound on monthly or quarterly OOS returns at failure rate p (and an upper bound at p of about 0.4). One live period below the lower bound raises suspicion; a second means seriously consider abandoning or revising the system.
- **Parameters:** p of 0.05-0.1 for the lower bound. At least 100 grouped OOS returns, preferably many hundreds.
- **Limitations:** Needs long OOS histories. With only 124 quarterly returns the bounds held only moderately well.
- **Where:** p. 247, p. 251, p. 253, p. 266

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 0.958 | Relative entropy of CleanedJump indicator (lookback 20) | S&P 500, 20 bins. RawJump was 0.484 before 5 percent tail cleaning. | backtest | p. 41 |
| 0.000 | Relative entropy of the Expansion ratio indicator at lookback 7 | S&P 500. Unstable ratio indicator. | backtest | p. 41 |
| 1.63 percent | In-sample explained variance with lambda=0 | CD_MA on OEX. Its OOS result was the worst of the three runs. | backtest | p. 73 |
| 2.671 | Optimized in-sample total log return | DEV_MA thresholded MA crossover, S&P 100 from inception to mid-2017 | backtest | p. 123 |
| 0.3221 | StocBias training-bias estimate (expected return 2.3489) | DEV_MA on OEX | backtest | p. 123 |
| -0.679 | Correlation between short lookback and short threshold (from the inverse Hessian) | DEV_MA on OEX | backtest | p. 124 |
| 74.64 | Median t-score of pooled OOS returns with ntest=1 and no omission | OVERLAP simulation on random walks, lookback 100, lookahead 10; the true t is 0 | argument | p. 146 |
| 5.35 | Median t with ntest=50 and no omission (fraction p<=0.1: 0.920) | OVERLAP random-walk simulation | argument | p. 146 |
| 0.314 | Fraction of replications with p<=0.1 when omit=9 and extra=0 (variance inflation) | OVERLAP simulation; the correct value is 0.1 | argument | p. 147 |
| 0.101 | Fraction with p<=0.1 when omit=9 and extra=9 (both problems fixed) | OVERLAP simulation | argument | p. 147, p. 148 |
| 0.008 | CSCV probability that the IS-best system underperforms the OOS median | SPX MA crossover, 10 blocks, max lookback 50 | backtest | p. 177 |
| 0.036 | CSCV probability | SPX MA crossover, 10 blocks, max lookback 150 | backtest | p. 177 |
| 19.1151 | Annualized OOS return (25200 x mean), p=0.027 | CHOOSER nested walkforward, 65 S&P 100 stocks, about 20 years | backtest | p. 194, p. 322 |
| 8.7473 | Approximate annual return of equal-weight buy-and-hold basket | Same OOS2 period as CHOOSER | backtest | p. 194 |
| 17.8898 | Annualized OOS return using only the total-return criterion, p=0.076 | CHOOSER | backtest | p. 194 |
| 9.91 percent | Approximate annualized mean return per open-position bar | BOUND_MEAN MA breakout on SPX, 23,557 days, walkforward | backtest | p. 239 |
| 0.18 | Pessimistic failure-rate q at probability 0.001 for a p=0.1 bound | Illustration with 200 OOS returns, m=20 | argument | p. 250 |
| 1.021 percent | Annualized OOS return | BND_RET MA crossover on OEX, quarterly folds, 124 returns | backtest | p. 266 |
| 38.942 | 10 percent lower bound on quarterly return (annualized percent loss) | BND_RET on OEX | backtest | p. 266 |
| 13.65 | Ratio of actual to presumed drawdown-bound violation rate for the single (incorrect) bootstrap | Simulation, OOS 63, drawdown period 63, p=0.001, win prob 0.6 | argument | p. 282, p. 283 |
| 1.64 | Violation ratio for the correct double bootstrap at Bound_conf 0.8 | Same simulation setting (OOS 63, p=0.001) | argument | p. 282 |
| 0.001 | Training-process permutation p-value for the trend-following MA crossover | SPX, 1000 replications (the minimum possible p) | backtest | p. 317 |

## Limitations

- The demonstration systems leave out slippage and commissions and are not presented as profitable. (p. 13)
- Formal stationarity tests are not useful because market data almost always rejects stationarity. Assessment is visual and heuristic. (p. 19)
- The entropy threshold of 0.5 is arbitrary, and raising entropy occasionally hurts performance. (p. 29, p. 30)
- StocBias and the Hessian parameter diagnostics are crude. The Hessian is not a log-likelihood, so it can only be read in relative terms. (p. 102, p. 103)
- Cross validation leaks the future distribution under nonstationarity and is not recommended for trading systems except in unusual cases. (p. 156)
- CSCV is relative to the set of competitors: padding with poor systems inflates the result, and a narrow set of good systems deflates it. Guided optimizers cannot be used with it. (p. 165, p. 170)
- p-values depend on sample size and do not give the probability that a system is skilled. (p. 219, p. 220)
- Bootstrap bounds on raw profit factor and Sharpe ratio are unreliable, and the pivot method is worst. Drawdown bounds remain approximate even with the double bootstrap. (p. 243, p. 246, p. 270)
- Permutation tests need no serial correlation on both the predictor and target sides. Dependence inflates false rejections. Guidance on how to permute walkforward folds is mostly opinion. (p. 293, p. 295, p. 292)
- The partition into skill, trend and training bias is less rigorous than the other tests and should be taken with caution. (p. 298)

## Quotes

> "the strength of your indicators is vastly more important than the strength of the predictive model that uses them to signal trades" (p. 42)

> "you should pay minimal attention to performance metrics that are based on the net returns of trades." (p. 202)

> "we can say nothing about the probability that our system is worthless or skilled." (p. 220)

## Glossary

- **IS / OOS**: In-sample data (used for optimization) and out-of-sample data (not used for optimization).
- **Profit factor**: Sum of winning returns divided by sum of losing returns.
- **Raw Sharpe ratio**: Mean return divided by the standard deviation of returns, not annualized.
- **Lookahead**: Number of future bars the target spans, not counting the current bar.
- **Fold**: One train/test pass in walkforward or cross validation.
- **Active set**: Coefficients currently nonzero in coordinate descent.
- **Overinitialization**: Testing extra random DE individuals, each replacing the worst member if it is better.
- **Model factory**: An idea with unspecified parameters plus a fixed optimization procedure, judged by its walkforward OOS results.
- **Solo vs unbiased p-value**: Permutation p-value for one competitor alone vs. the p-value for the best of all competitors, which accounts for selection.
- **BCa**: Bias-corrected and accelerated bootstrap confidence interval.
- **DD_conf / Bound_conf**: Probability that a future drawdown stays within the value, and confidence that the computed bound covers the true DD_conf quantile.
- **Grouped returns**: Bar returns, including flat bars, combined into fixed blocks such as 10 days, a month or a quarter.
