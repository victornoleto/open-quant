---
id: book-statistically-sound-machine-learning-for-algorithmic-trading-david-aronson-and-timothy-masters-2013
title: "Statistically Sound Machine Learning for Algorithmic Trading of Financial Instruments: Developing Predictive-Model-Based Trading Systems Using TSSB"
authors: "David Aronson, with Timothy Masters (Technical Advisor)"
year: "2013"
topics: ["machine-learning", "systematic-trading", "backtesting", "cross-validation", "backtest-overfitting", "statistical-testing", "regime-detection", "portfolio-construction"]
source: {"pdf": "statistically-sound-machine-learning-for-algorithmic-trading-david-aronson-and-timothy-masters-2013.pdf", "sha256": "74983ed06349800676a5d8db35ec52a1dc24dac1f93fa61216bf4c3c9df2698b", "pages": 519}
distilled: {"date": "2026-12-04", "input_sha256": "735e6360efef8f7ce5b966ff0f90f185650624470a7020dd563835a2b6eebcbd", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 13, "cost_usd": 4.4065, "input_tokens": 637422, "output_tokens": 158817, "seconds": 1022.7189999999999}
---

# Statistically Sound Machine Learning for Algorithmic Trading of Financial Instruments: Developing Predictive-Model-Based Trading Systems Using TSSB

David Aronson, with Timothy Masters (Technical Advisor), 2013

## TL;DR

- Treat system design as prediction. Backward-looking indicators feed a model that predicts a forward-looking target. Trades fire only when the prediction crosses thresholds fitted on training data, and those thresholds maximize profit factor subject to a minimum trade fraction (typically 0.05 to 0.20 per side). Most of the information sits in the tails of the predictions, which is why R-squared can be negative while profit factor is still good. (p. 18, p. 20, p. 28, p. 205)
- Judge a system only on out-of-sample results from walkforward or cross validation. Use the OVERLAP option, set to the target lookahead minus one, to stop near-duplicate cases at the train/test boundary from biasing results upward. Targets that span several bars make ordinary significance tests invalid, so prefer one-bar-ahead or tight hit-or-miss targets. (p. 21, p. 26, p. 217, p. 448, p. 449)
- Put the effort into predictors and keep the model weak. Use few (two or three) monotonic, stationary indicators with good cross-market conformity, a linear regression model, and an AVERAGE or CONSTRAINED committee. In the book's example, out-of-sample performance fell as committee power rose. (p. 447, p. 451, p. 263, p. 471)
- Separate luck from skill. Use bootstrap tests (stationary or tapered-block versions under serial correlation), Monte-Carlo permutation of the selection process, and TRAIN PERMUTED, which retrains on shuffled price changes. The permutation runs also split total return into skill, trend and training bias. (p. 220, p. 222, p. 316, p. 318, p. 320)
- Choosing the best of several candidates inflates its measured performance. Fix the choice before the final held-out test, or select portfolios by nested walkforward on component out-of-sample results. In the stand-alone example, the pre-chosen committee had development profit factor 1.092 and held-out 2011 profit factor 1.040. (p. 460, p. 471, p. 472, p. 491)
- Specialize by regime. PRESCREEN specializes only the models, TRIGGER specializes the whole pipeline, and an oracle with HONOR PRESCREEN combines specialists. Long and short specialists merged in a portfolio usually beat one two-sided model. (p. 212, p. 287, p. 293, p. 300, p. 498)

## Key concepts

### Indicator vs target

- **Definition:** An indicator uses only data up to the current bar. A target uses only future data, for example next-day open-to-open return divided by ATR.
- **Intuition:** The model learns how past-looking quantities relate to future outcomes. The target definition also sets the holding period implicitly.
- **When to use:** In every predictive-model system. Define both carefully, because this is where the developer's judgement enters.
- **Where:** p. 19, p. 172

### Threshold-based trade conversion

- **Definition:** Go long if the prediction is at or above T_L, short if it is at or below T_S, and stay out otherwise. Both thresholds are optimized in-sample to maximize profit factor, subject to a minimum fraction of cases traded on each side.
- **Intuition:** Extreme predictions are more reliable. Thresholds trade off how often you trade against how accurate the trades are.
- **When to use:** Converting any numeric prediction into trades. Keep the training thresholds when running on test data.
- **Where:** p. 20, p. 47, p. 205

### Walkforward testing

- **Definition:** Train on a long past block, test on the following short block, move both forward, and pool all the test trades.
- **Intuition:** It imitates periodic retraining in live trading and shows how the system copes with nonstationarity.
- **When to use:** As the default validation method. Vary the test-block length (year, month, day) to see how long the model holds up.
- **Where:** p. 23, p. 281, p. 465

### Cross validation

- **Definition:** Hold out interior blocks in turn, train on the surrounding data, and in the end test every case.
- **Intuition:** It uses the data efficiently, but it is sensitive to nonstationarity and has two overlap boundaries per test block.
- **When to use:** When indicators and targets are reasonably stationary. Do not use the random-block or variable-based versions with multi-bar targets, because OVERLAP is ignored there.
- **Where:** p. 25, p. 282, p. 284, p. 285

### Overlap bias

- **Definition:** Optimistic test results caused by serially correlated indicators and multi-bar targets near train/test boundaries. It is fixed by moving the training set away from the boundary by lookahead minus one bars.
- **Intuition:** The first test case is almost a copy of the last training case.
- **When to use:** Whenever the target looks ahead more than one bar.
- **Where:** p. 26, p. 216, p. 217

### Generalizability of a performance statistic

- **Definition:** How well a statistic's in-sample value carries over out-of-sample. Profit factor generalizes well. Statistics that depend on the order of trades, such as drawdown, generalize poorly.
- **Intuition:** Optimizing a statistic that does not hold up out-of-sample gains little or nothing.
- **When to use:** When choosing the training or selection criterion.
- **Where:** p. 28, p. 29

### Historical normalization (center / scale / normalize)

- **Definition:** Centering subtracts the median of recent values. Scaling divides by the recent IQR. Normalizing does both, then compresses to the range -50 to 50 with the normal CDF.
- **Intuition:** These are robust z-scores. They impose stationarity and cross-market comparability.
- **When to use:** For indicators without built-in relativity, and for slow indicators whose trades would otherwise cluster in time.
- **Where:** p. 103, p. 104, p. 105

### Cross-market conformity

- **Definition:** In pooled multi-market models, each variable should have roughly the same distribution in every market. This is checked with Anderson-Darling, KL and interquartile-overlap (IQ) tests.
- **Intuition:** If distributions differ, a few markets dominate training and the model fits none of them well.
- **When to use:** Before training on pooled markets. IQ is the author's preferred single test.
- **Where:** p. 79, p. 80, p. 458

### Stepwise selection with retention

- **Definition:** Forward selection that keeps the N best indicator sets at each step instead of only the single best.
- **Intuition:** It finds pairs that work well together but poorly alone, which greedy selection misses.
- **When to use:** Almost always. It is preferred over XVAL STEPWISE, which costs about ten times as much.
- **Where:** p. 208, p. 209

### Committees

- **Definition:** Combining predictions from several models by averaging (AVERAGE), by regression weights (LINREG), or by non-negative weights summing to one (CONSTRAINED).
- **Intuition:** Like diversification in portfolio theory: the noise each model fits tends to cancel, while real patterns reinforce each other.
- **When to use:** Use AVERAGE for small training sets and CONSTRAINED for large ones. Avoid LINREG committees when the models are correlated.
- **Where:** p. 257, p. 260, p. 262, p. 263

### Prescreen vs trigger vs oracle

- **Definition:** PRESCREEN trains a model only on cases that meet a condition. TRIGGER restricts the whole system, including transforms, to the triggered cases. An oracle weights or switches between models according to gate variables.
- **Intuition:** Different regimes may need different models.
- **When to use:** For volatility or trend regime specialists. Combine prescreened specialists with an oracle set to HONOR PRESCREEN.
- **Where:** p. 212, p. 269, p. 287, p. 293

### Permutation training and performance decomposition

- **Definition:** Retrain on price histories whose bar-to-bar changes have been shuffled, to build a null distribution. p = (k+1)/Nreps. Total return = Skill + Trend + Bias.
- **Intuition:** Shuffling destroys patterns but keeps the drift, so permuted results estimate training bias and the trend benefit.
- **When to use:** To get a p-value from all the data and an estimate of return net of bias. It costs 100 to 1000 times the training time.
- **Where:** p. 316, p. 317, p. 318, p. 320

### Selection bias

- **Definition:** Picking the best of several competing models or portfolios favours the luckiest, so the winner's measured performance is optimistic on average.
- **Intuition:** The luck that made it win will not persist.
- **When to use:** Whenever you compare candidates. Fix choices before the final held-out test, or walk the selection step forward as well.
- **Where:** p. 322, p. 472, p. 473, p. 483

### Fractile threshold / balanced systems

- **Definition:** For multiple markets, each bar's predictions are replaced by cross-sectional ranks (2*fractile - 1). BALANCED criteria go long the top x% and short the bottom x%.
- **Intuition:** Trades spread evenly over time and the book is market-neutral.
- **When to use:** For long/short equity-universe systems.
- **Where:** p. 31, p. 204, p. 211

### PURIFY transform

- **Definition:** Regress the indicator to be purified (for example log VIX) on moving-window functions of a purifier series (trend, acceleration, volatility, z-score of OEX). The residual becomes the purified indicator.
- **Intuition:** It removes variability in the indicator that is explained by unrelated market dynamics.
- **When to use:** For sentiment indices that are polluted by price action. Allow for a very long warm-up period.
- **Where:** p. 369, p. 371, p. 373

## Formulas

### Profit factor

$$
PF=\frac{\sum \text{wins}}{\sum |\text{losses}|}
$$

- $wins$: positive trade returns (targets)
- $losses$: negative trade returns
- **Use:** Main training and selection criterion. The book prefers it to total return.
- **Where:** p. 45, p. 201, p. 325

### Threshold trading rule

$$
\text{pos}=\begin{cases}+1 & \hat y\ge T_L\\-1 & \hat y\le T_S\\0 & \text{otherwise}\end{cases}
$$

- $\hat y$: model prediction
- $T_L$: long threshold, usually positive
- $T_S$: short threshold, usually negative
- **Use:** Converts predictions into trades.
- **Where:** p. 20

### Improvement ratio

$$
IR=\frac{PF_{long\,only}}{PF_{buy\&hold}},\quad PF_{short\&hold}=1/PF_{buy\&hold}
$$

- $PF_{long only}$: profit factor of the long signals
- $PF_{buy&hold}$: profit factor of being long on every bar
- **Use:** Compares the system with a naive hold baseline.
- **Where:** p. 30, p. 31

### P_TREND indicator

$$
P_{TREND}=\frac{\text{slope}_5(\log \bar P)}{ATR_{100}}
$$

- $slope_5$: least-squares slope over 5 bars of the log mean of OHLC
- $ATR_{100}$: average true range over 100 bars
- **Use:** Trend input in the introductory examples (LINEAR PER ATR 5 100). The output is compressed to -50 to 50.
- **Where:** p. 38, p. 115

### NEXT DAY ATR RETURN target

$$
y_t=\frac{O_{t+2}-O_{t+1}}{ATR_{D}}
$$

- $O_{t+k}$: open k bars ahead
- $ATR_D$: trailing ATR over D bars (e.g. 250)
- **Use:** One-day-ahead, volatility-normalized target. The author's preferred kind of target.
- **Where:** p. 39, p. 173, p. 452

### Market scan gap measure

$$
d_t=100\cdot\frac{\max(H_t-L_t,\,|O_t-C_{t-1}|)}{\min(C_t,C_{t-1})}
$$

- $H,L,O,C$: high, low, open, close
- **Use:** Flags suspicious price jumps in the raw data.
- **Where:** p. 70

### Clean raw data rule

$$
\min\left(\frac{C_t}{C_{t-1}},\frac{C_{t-1}}{C_t}\right)<f
$$

- $f$: cleaning fraction (e.g. 0.4 to 0.65)
- **Use:** Marks a bar as erroneous so it is not used.
- **Where:** p. 54, p. 75

### Outlier ratio

$$
R=\frac{\max-\min}{F_{75}-F_{25}}
$$

- $F_{75},F_{25}$: 75th and 25th percentiles
- **Use:** Detects heavy tails or outliers in a variable. Unaffected by rescaling.
- **Where:** p. 77, p. 457

### Absorption ratio and shift

$$
AR=\frac{\sum_{i=1}^{k}\lambda_i}{\sum_{i=1}^{N}\lambda_i},\quad Shift=\frac{MA_{s}(AR)-MA_{l}(AR)}{\sigma_{l}(AR)}
$$

- $\lambda_i$: covariance eigenvalues, sorted in descending order
- $k$: number of eigenvalues kept (fraction 0.2 per Kritzman et al.)
- $MA_s, MA_l$: short and long moving averages
- $\sigma_l$: standard deviation of AR over the long window
- **Use:** Measures market coherence / fragility.
- **Where:** p. 113

### N DAY HIGH

$$
100\,\frac{N-1}{HistLength}-50
$$

- $N$: bars back to the first high above the current high (HistLength+1 if none)
- **Use:** Breakout-type indicator. The author describes it as highly unstable.
- **Where:** p. 124

### ADX acceleration

$$
ADX_0+ADX_{2\Delta}-2\,ADX_{\Delta}
$$

- $ADX_k$: ADX k bars ago
- $\Delta$: delta length
- **Use:** Curvature of trend strength.
- **Where:** p. 120

### Reactivity

$$
Reactivity=\frac{(P_0-P_{L})\cdot\frac{Range/SmRange}{Volume/SmVolume}}{SmRange}
$$

- $P_0-P_L$: price change over HistLength
- $Range$: max high minus min low over HistLength
- $Sm$: exponentially smoothed value, period about 4 times the cycle length
- **Use:** Gietzen's cycle/trend indicator.
- **Where:** p. 121, p. 122

### Follow-through index

$$
FTI=\frac{\text{mean legitimate leg length}}{\text{channel width}}
$$

- $leg length$: lengths of filtered up and down legs above a noise threshold
- $channel width$: bounds that enclose most deviations of price from the filtered price
- **Use:** Measures how much trend dominates noise (after Khalsa).
- **Where:** p. 163

### Ulcer index and Martin ratio

$$
UI=\sqrt{\frac{1}{n}\sum_t D_t^2},\quad Martin=\frac{E_{end}-E_{initial}}{UI}
$$

- $D_t$: drawdown at time t
- $E$: equity
- **Use:** Alternative objectives for fitting LINREG coefficients.
- **Where:** p. 230, p. 231

### Constrained committee

$$
\hat y=\sum_i w_i\hat y_i,\; w_i\ge0,\;\sum_i w_i=1
$$

- $\hat y_i$: prediction of component model i
- $w_i$: component weight
- **Use:** Combines models with low overfitting risk.
- **Where:** p. 262

### Permutation p-value

$$
p=\frac{k+1}{N_{reps}}
$$

- $k$: number of permuted runs that equal or beat the original
- $N_{reps}$: total runs, including the original
- **Use:** Significance test for a trained system.
- **Where:** p. 317

### Performance decomposition

$$
Total=Skill+Trend+Bias;\; Trend=\frac{B_L-B_S}{B}\sum y;\; Bias=\overline{TotalPermuted-Trend_{perm}};\; Skill=Total-Bias-Trend
$$

- $B_L,B_S,B$: bars long, bars short, total bars
- $\sum y$: target summed over all bars
- **Use:** Estimates return net of training bias and of the benefit from long/short imbalance. Equations reconstructed from the prose.
- **Where:** p. 318, p. 319, p. 320, p. 321

### Annualized Sharpe (portfolio reports)

$$
Sharpe=\frac{\mu}{\sigma}\sqrt{252}
$$

- $\mu,\sigma$: mean and standard deviation of daily equity change
- **Use:** Portfolio selection criterion in OPTIMIZE.
- **Where:** p. 484, p. 502

### Number of portfolio subsets

$$
\frac{n!}{(n-m)!\,m!}
$$

- $n$: candidate equity files
- $m$: portfolio size
- **Use:** Guides how many random trials OPTIMIZE needs.
- **Where:** p. 483

## Strategies

### Market-neutral balanced one-day-ahead S&P 100 committee

- **Edge:** Short-term trend and deviation-from-trend indicators (intraday intensity, 5-day price velocity, momentum) carry weak but stable cross-sectional predictive power. Trading the ranks makes the book market-neutral.
- **Signals:** Rank predictions across markets each day (FRACTILE THRESHOLD). Go long the top 10% and short the bottom 10% (BALANCED_10). Decide after the close, enter at the next open, exit at the following open. Size is inversely proportional to 250-day ATR.
- **Parameters:** Target NEXT DAY ATR RETURN 250 with RESTRAIN PREDICTED. Components: LIN1 (LIN_ATR_5, INT_10), LIN2 (INT_20, DINT_10), LIN3 (MOM_10_100, LINDEV_10), QUAD1 (quadratic, best 2 of 16 candidates), with STEPWISE RETENTION 10. Combine them with an AVERAGE committee. Walkforward by year with 5-year training; groups chosen by FIND GROUPS (MAX GROUPS 3, R-square cutoff 0.8). CLEAN RAW DATA 0.4. Monthly retraining is preferable.
- **Limitations:** Small edge: profit factor 1.092 in development and 1.040 on the held-out 2011 data, with no transaction costs mentioned. The design forces trades against strong predicted moves. Power decays over a year without retraining. FIND GROUPS saw all the development data, so development results are biased upward. The author warns that presumed neutrality has led traders to oversized leverage.
- **Where:** p. 452, p. 453, p. 465, p. 467, p. 469, p. 471, p. 472

### Simple linear standalone (trend + volatility)

- **Edge:** A linear model on short-term trend and volatility ratio predicts next-day ATR return in large-cap stocks, mainly at extreme predictions.
- **Signals:** Long if the prediction is at or above the trained upper threshold, short if at or below the trained lower threshold. The holding period is one day, open to open.
- **Parameters:** Inputs P_TREND = LINEAR PER ATR 5 100 and P_VOLATILITY = PRICE VARIANCE RATIO 5 4. Target NEXT DAY ATR RETURN 250. MAX STEPWISE 0, CRITERION PROFIT FACTOR, MIN CRITERION FRACTION 0.1. Walkforward by year with 10-year training, first test year 1999, on 12 stocks.
- **Limitations:** Pooled out-of-sample dual profit factor was only 1.075 against buy-and-hold 1.026, with no costs. R-squared was negative. Presented as a tutorial example.
- **Where:** p. 35, p. 37, p. 38, p. 49

### Trade filter for an existing long system

- **Edge:** A model on trend and volatility picks the better subset of an existing system's trades.
- **Signals:** Take a base-system trade only if the GRNN prediction of SCALEDPROFIT (PROFIT/ATR65) is at or above the trained long threshold. The trade file is dated at the decision point, before entry.
- **Parameters:** GRNN, inputs P_TREND and P_VOLATILITY, MAX STEPWISE 2, LONG PROFIT FACTOR, MIN CRITERION FRACTION 0.1. Walkforward by year with 5 training years from 2007, on 20 ETFs, CLEAN RAW DATA 0.65.
- **Limitations:** Only 28 of 236 signals were kept, and the impressive profit factor rests on very few trades (one fold had 5). Raising the minimum fraction admits weak predictions. Filtering is pointless if the base system is worthless.
- **Where:** p. 51, p. 53, p. 59, p. 61, p. 62

### Breakout filter via TRIGGER FIRST

- **Edge:** Some breakouts far above recent price start lasting moves. A model separates real breakouts from false ones.
- **Signals:** Trigger on the first bar where CMMA_10 > 30 (close minus 10-bar MA, compressed). A linear model then decides whether to take the long position, with a one-day target.
- **Parameters:** LINREG, candidates CMMA_5 through VMUTINF_3, MAX STEPWISE 2, LONG PROFIT FACTOR, MIN CRITERION FRACTION 0.1. Walkforward by year with 20-year training from 1983.
- **Limitations:** The threshold of 30 was chosen arbitrarily. Only 492 triggers (4.40%) and 288 out-of-sample cases, of which 42 were longs. R-squared was negative. No costs.
- **Where:** p. 291, p. 292

### Volatility-regime specialists

- **Edge:** The trend-indicator relationship differs between high and low volatility. The authors note trend systems often do better in low volatility.
- **Signals:** HI_VOLATILITY = P_VOLATILITY > 0. Train separate LINREG models on each regime (PRESCREEN or TRIGGER) and combine them with an oracle (HONOR PRESCREEN) or a portfolio. Dual trained thresholds.
- **Parameters:** Candidates LIN_TREND (a regression transform of LIN_ATR_5 and LIN_ATR_15), QUA/CUB_ATR_5 and _15. MAX STEPWISE 2, PROFIT FACTOR, fraction 0.1. Walkforward on 2011 only, with 1-year training, on OEX.
- **Limitations:** Tiny sample: one test year and 250 cases. The high-volatility model lost money (profit factor 0.944). The unguided gated oracle did worse than the prescreened one.
- **Where:** p. 296, p. 300, p. 304, p. 313, p. 314

### VIX ARMA / purified sentiment indicator for OEX

- **Edge:** The part of VIX that market dynamics cannot explain (purified residual, or standardized ARMA shock) may predict OEX.
- **Signals:** A single-indicator LINREG on PURIF_LOG or VIX10_NODIFF (standardized AR(1) shock, 50-bar window), with trained dual thresholds.
- **Parameters:** PURIFY: WINDOW 300, lookbacks 11, 22, 44, 65, 130, 260, two predictors from trend, acceleration, volatility and z-score of log OEX. Targets RETURN (NEXT DAY ATR RETURN 252) or HIT OR MISS 16 16 1 0. Walkforward with 10-year (PURIFY) or 5-year (ARMA) training from 2000.
- **Limitations:** No performance results are reported. Very long warm-up period; early purified values are seriously wrong.
- **Where:** p. 363, p. 375, p. 376, p. 479, p. 480

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 1.075 | Pooled OOS dual-thresholded profit factor | Simple standalone LINREG, 12 large-cap stocks, walkforward test years from 1999, no costs | backtest | p. 49 |
| 1.026 | Buy-and-hold profit factor baseline | Same pooled OOS sample as the simple standalone | backtest | p. 49 |
| -0.00101 | Pooled OOS R-squared | Simple standalone system; negative despite profit factor above 1 | backtest | p. 49 |
| 13.975 | Pooled OOS long-only profit factor of filtered trades | ETF trade filter, GRNN, 28 of 236 trades kept, from 2007 | backtest | p. 61 |
| 2.176 | Unfiltered base system profit factor | ETF filter example, pooled OOS | backtest | p. 61 |
| 1.995 | OOS long-only profit factor | Breakout TRIGGER FIRST system, 42 long cases out of 288 | backtest | p. 292 |
| 1.226 | OOS dual profit factor of prescreen oracle | OEX volatility specialists, test year 2011 | backtest | p. 300 |
| 1.129 | Merged portfolio profit factor | High- plus low-volatility triggered systems, OEX 2011 | backtest | p. 313 |
| 0.06 | Permutation p-value | Long-only PF of model LIN_LONG versus 99 shuffled histories | backtest | p. 317 |
| 0.11 | Permutation PF p-value of overfit model | LIN_POWER (MAX STEPWISE 4), compared with 0.01 for the weak LIN4 | backtest | p. 325 |
| 1.302 | OOS dual profit factor of FIND GROUPS committee | CONSTRAINED committee of 5 LINREG models, walkforward from 1999; components ranged 0.988 to 1.164 | backtest | p. 431, p. 432 |
| 1.070 | OOS profit factor with yearly walkforward | Balanced S&P 100 LINMOD; monthly and daily walkforward gave 1.085 | backtest | p. 465 |
| 1.092 | Development pooled OOS profit factor of AVERAGE committee COMM3 | S&P 100 balanced system, 1999 to 2010 | backtest | p. 471 |
| 1.040 | Held-out 2011 profit factor of COMM3 | Final test on untouched year | backtest | p. 472 |
| 0.305 | Sharpe of optimal file portfolio | DUAL1 + DUAL3, OEX, full model-OOS period; selection in-sample at portfolio level | backtest | p. 492 |
| 0.509 | Pooled walkforward OOS Sharpe | Optimized and all-file OEX portfolios, from 2005 | backtest | p. 493 |
| 0.16498 | Annualized Sharpe, pooled OOS | OptPort OPTIMIZE 2 OOS 3 FOLDS, LIN_1 to LIN_4, from 2009 | backtest | p. 503 |
| 0.1 | MIN CRITERION FRACTION used throughout | Recommended range 0.05 to 0.20 of cases per side | argument | p. 205 |

## Limitations

- Trading performance figures generally ignore transaction costs and slippage. (p. 49, p. 292, p. 472)
- Targets spanning several bars invalidate the t-test, the ordinary bootstrap and the permutation tests. The block bootstraps rely on shaky assumptions. (p. 26, p. 221, p. 448)
- Cross validation is sensitive to nonstationarity and trains on future data. The random-block and variable-based versions ignore OVERLAP. (p. 25, p. 284, p. 285)
- The permutation test has no version that handles serial correlation and lacks rigorous validation. TRAIN PERMUTED multiplies training time by 100 to 1000 and cannot evaluate OOS portfolios. (p. 222, p. 316, p. 322)
- Selecting among models after the fact inflates results. The FIND GROUPS committee components were chosen using all the development data. (p. 467, p. 472)
- Several examples rest on very few trades (for example 5 or 42) or a single test year, so their high profit factors are fragile. (p. 59, p. 292, p. 293)
- The author discourages random forests for noisy market data, and says GRNN overfits unless data are plentiful. (p. 235, p. 243, p. 244)
- Automatic FTI period selection and N-day high/low/narrower indicators are highly unstable. (p. 124, p. 164, p. 167)
- Data cleaning gaps remove every indicator whose lookback contains the bad bar, which can wipe out long stretches. (p. 75, p. 114)

## Quotes

> "Experience shows that profit factor is a vastly superior measure of performance than total return." (p. 325)

> "predictive power should come primarily from the predictor variables, not from the model" (p. 447)

> "out-of-sample performance is inversely related to committee power" (p. 471)

## Glossary

- **TSSB**: Trading System Synthesis and Boosting: free software for building and testing predictive-model trading systems.
- **IS / OOS**: In-sample (training fold) versus out-of-sample (test fold) performance.
- **Fold**: One partition into a training set, a test set and any cases omitted to handle overlap.
- **MIN CRITERION FRACTION**: Minimum share of training cases that must be traded on each side when optimizing thresholds.
- **RESTRAIN PREDICTED**: Monotonic compression of the target's tails before training.
- **EXCLUSION GROUP**: Models in the same group cannot share indicators. Used to build diverse committees.
- **OVERLAP**: Number of cases dropped at the train/test boundary, normally target lookahead minus one.
- **HIT OR MISS**: Target equal to +Up or -Down ATR multiples, whichever is hit first, otherwise the ATR-scaled change at the cutoff. Mimics limit and stop orders.
- **Oracle**: A committee whose model weights vary with gate variables.
- **Improvement ratio**: System profit factor divided by the profit factor of the corresponding hold strategy.
- **Uncertainty reduction**: Information-theoretic, one-sided measure of how much a predictor reduces uncertainty about the target. The preferred screening criterion.
- **Cramer's V**: Contingency-table association measure from 0 to 1, used to rank chi-square screens.
- **Benchmark equity**: Equity of random decisions with the same numbers of long and short trades. Shows the gain from trend imbalance alone.
- **Regression class**: A group of markets with similar predictor-target relationships, found by hierarchical, sequential or Leung clustering.
