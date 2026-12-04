---
id: book-machine-learning-for-algorithmic-trading-stefan-jansen-2020
title: "Machine Learning for Algorithmic Trading (Second Edition): Predictive models to extract signals from market and alternative data for systematic trading strategies with Python"
authors: "Stefan Jansen"
year: "2020"
topics: ["machine-learning", "algorithmic-trading", "backtesting", "backtest-overfitting", "cross-validation", "factor-investing", "portfolio-construction", "statistical-arbitrage"]
source: {"pdf": "machine-learning-for-algorithmic-trading-stefan-jansen-2020.pdf", "sha256": "4439a7be25210efb1173f30bcb75cb67743acff78de880578dc8a6de351aa39a", "pages": 858}
distilled: {"date": "2026-12-04", "input_sha256": "d944b6edf4192667dd2d0642a74ab470e6c0f27145b2130aae209b0999739a4c", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 17, "cost_usd": 5.4131, "input_tokens": 686475, "output_tokens": 190009, "seconds": 1210.284}
alerts: ["number '0.021 / 0.025 / 0.015 / 0.001' (Mean IC of mean-reversion factor at 5D/10D/21D/42D horizons) does not appear in the input", "number '0.713 / 0.454 / -0.011 / -0.016' (Mean factor rank autocorrelation, 5D/10D/21D/42D) does not appear in the input", "number '0.96 / 0.61' (Sharpe ratio in-sample / out-of-sample, Japanese long-short) does not appear in the input", "number '27.30% / 8.00%' (Annual return in-sample / out-of-sample, US boosting long-short) does not appear in the input"]
---

# Machine Learning for Algorithmic Trading (Second Edition): Predictive models to extract signals from market and alternative data for systematic trading strategies with Python

Stefan Jansen, 2020

## TL;DR

- The book is organized around an end-to-end ML4T workflow: source point-in-time data, engineer alpha factors, tune models with time-series-aware cross-validation, turn predictions into trades, size positions, then backtest and evaluate. The backtest is treated as an attempt to reject the idea, not to confirm it. (p. 51, p. 52, p. 53, p. 54, p. 250)
- The fundamental law of active management (IR ≈ IC × √breadth) is the frame for judging signals. With wide breadth, daily ICs of 0.02 to 0.05 can be economically useful, and nearly every strategy in the book runs on ICs at that level. Turnover and rank autocorrelation decide whether costs eat the edge. (p. 42, p. 148, p. 150, p. 156, p. 157)
- Ordinary k-fold CV leaks the future into financial data. The book uses walk-forward splits with a gap equal to the label horizon (MultipleTimeSeriesCV), plus purging, embargoing and combinatorial CV. It warns that early stopping on validation data and overlapping labels inflate results. (p. 199, p. 200, p. 379, p. 408, p. 542)
- Backtest overfitting gets direct treatment. Report the number of trials, apply the deflated Sharpe ratio, respect minimum backtest length (2 years of daily data supports at most about 7 strategy variants, 5 years about 45), and model look-ahead bias, survivorship bias, costs and timing realistically. (p. 251, p. 252, p. 253, p. 254)
- In the book's own experiments, model complexity seldom buys much. Shallow trees beat random forests, regularized linear models are hard to beat on text, ICs differ little across NN architectures, and the 1/N portfolio is a strong benchmark against mean-variance. Signals tend to fade out of sample (Sharpe often halves) and are reported before realistic costs. (p. 162, p. 374, p. 411, p. 421, p. 484, p. 565)
- Alternative data (card transactions, web scraping, sentiment, satellite, geolocation) should be judged on signal content, orthogonality to known premia, capacity, history, frequency, legal risk (MNPI/PII) and exclusivity. Most datasets yield weak signals that only pay off when combined. (p. 100, p. 101, p. 102, p. 103)

## Key concepts

### Information coefficient (IC)

- **Definition:** Spearman rank correlation between a factor's predictions and subsequent forward returns, computed cross-sectionally per date or pooled.
- **Intuition:** It measures forecasting skill independently of scale. Rank correlation captures monotonic relations and is robust to outliers.
- **When to use:** Primary metric for screening alpha factors and for tuning ML return models; report mean, std, risk-adjusted IC and a t-stat.
- **Where:** p. 147, p. 148, p. 149

### Fundamental law of active management and transfer coefficient

- **Definition:** IR is approximately IC times the square root of breadth (number of independent bets). The transfer coefficient (TC), which falls below 1 under constraints such as no shorting, scales this down.
- **Intuition:** Skill can be modest if you apply it many times, and constraints waste part of it.
- **When to use:** Setting expectations for low-IC signals traded across large universes. Breadth is hard to estimate because forecasts are correlated.
- **Where:** p. 42, p. 156, p. 157

### Point-in-time data and look-ahead bias

- **Definition:** Use only information available at each decision time, with correct timestamps for filings, restatements and corporate actions.
- **Intuition:** A model trained on information it could not have had will almost certainly fail live.
- **When to use:** Every data pipeline. Where availability dates are uncertain, assume conservative reporting lags.
- **Where:** p. 52, p. 53, p. 251, p. 252, p. 726

### Purging, embargoing, combinatorial CV

- **Definition:** Purging drops training samples whose labels overlap the test period. Embargoing also drops samples right after the test set. Combinatorial CV trains on all combinations of N-k groups to produce many test paths (López de Prado).
- **Intuition:** Overlapping multi-period labels leak information across splits and inflate measured performance.
- **When to use:** Model selection with multi-day forward-return targets.
- **Where:** p. 200

### Deflated Sharpe ratio and minimum backtest length

- **Definition:** The deflated Sharpe ratio is the probability that an SR is significant after correcting for the number of trials, non-normal returns and sample length. Minimum backtest length is the history needed so that the best of N trials is not expected to have zero out-of-sample SR.
- **Intuition:** With enough trials, chance alone produces impressive Sharpe ratios.
- **When to use:** Whenever several strategy variants are tested on the same data.
- **Where:** p. 254, p. 730

### Factor turnover and rank autocorrelation

- **Definition:** Share of assets entering each quantile per period, and autocorrelation of factor ranks.
- **Intuition:** A predictive but fast-changing signal can be killed by trading costs.
- **When to use:** Alphalens evaluation before any backtest.
- **Where:** p. 150

### Alpha factor categories

- **Definition:** Momentum/sentiment, value, volatility/size, quality, each with rational (risk premium) or behavioral explanations.
- **Intuition:** Factors with an economic rationale are less likely to be data-mined false discoveries.
- **When to use:** As features and as a prior when narrowing a search to limit multiple testing.
- **Where:** p. 116, p. 118, p. 121, p. 124, p. 125

### Hierarchical risk parity (HRP)

- **Definition:** Clusters assets on correlation distance, quasi-diagonalizes the covariance matrix, then allocates top-down by inverse variance through recursive bisection.
- **Intuition:** It avoids inverting an ill-conditioned covariance matrix (the Markowitz curse) and treats only similar assets as substitutes.
- **When to use:** Allocation when covariance estimates are noisy. Results are sample-dependent.
- **Where:** p. 166, p. 167, p. 456, p. 457

### Cointegration and pairs trading

- **Definition:** Two integrated series are cointegrated if some linear combination is stationary. Engle-Granger tests residual stationarity; Johansen tests the rank of the error-correction matrix.
- **Intuition:** A stationary spread reverts to its mean, so deviations from it can be traded.
- **When to use:** Pair selection. Use cheap distance heuristics to pre-screen large universes before running the costly tests.
- **Where:** p. 307, p. 308, p. 309, p. 310, p. 313

### Bars (tick, time, volume, dollar)

- **Definition:** Aggregating ticks into OHLCV+VWAP bars by fixed time, trade count, volume or dollar value.
- **Intuition:** Volume and dollar bars sample by information flow and handle order fragmentation and splits better than time bars.
- **When to use:** Preprocessing intraday data.
- **Where:** p. 72, p. 75, p. 76

### SHAP values

- **Definition:** Game-theoretic, per-sample feature attributions for tree ensembles that are consistent and locally accurate.
- **Intuition:** They show which inputs drive each prediction and expose interactions.
- **When to use:** Interpreting gradient boosting models and checking predictions against market logic. Attribution among correlated features can be split arbitrarily.
- **Where:** p. 417, p. 418, p. 420

### Bias-variance diagnostics via learning and validation curves

- **Definition:** Train and validation error plotted against sample size or a hyperparameter.
- **Intuition:** Errors that converge at a high level mean bias (more data will not help). A persistent gap means variance (add data or regularize).
- **When to use:** Choosing model complexity versus collecting more data.
- **Where:** p. 194, p. 201, p. 202, p. 729

## Formulas

### Information ratio

$$
IR = \frac{E[R_p - R_b]}{\sigma(R_p - R_b)}
$$

- $R_p$: portfolio return
- $R_b$: benchmark return
- $\sigma(R_p-R_b)$: tracking error
- **Use:** Risk-adjusted active return. Equals the Sharpe ratio when the benchmark is the risk-free rate.
- **Where:** p. 42, p. 147, p. 155

### Fundamental law with transfer coefficient

$$
IR \approx TC \times IC \times \sqrt{\text{breadth}}
$$

- $IC$: information coefficient (forecast skill)
- $\text{breadth}$: number of independent bets per period
- $TC$: transfer coefficient, ≤ 1 under constraints
- **Use:** Expected IR from skill and breadth.
- **Where:** p. 156

### Sharpe ratio and time aggregation

$$
\widehat{SR} = \frac{\hat\mu - R_f}{\hat\sigma},\quad SR_{annual} \approx \sqrt{q}\,SR_{period}
$$

- $\hat\mu$: mean return
- $R_f$: risk-free rate
- $\hat\sigma$: return volatility
- $q$: number of periods per year
- **Use:** Performance evaluation. Square-root scaling assumes IID returns; Lo (2002) adjusts for autocorrelation.
- **Where:** p. 154, p. 155

### Kelly criterion (binary bet and multi-asset)

$$
f^* = \frac{bp + p - 1}{b},\qquad f^* = \Sigma^{-1}\mu
$$

- $b$: odds (net gain per unit staked)
- $p$: win probability
- $\Sigma$: return covariance matrix
- $\mu$: expected (excess) returns
- **Use:** Growth-optimal bet sizing. In practice often scaled down, e.g. Half-Kelly.
- **Where:** p. 164, p. 165

### Mean-variance portfolio variance

$$
\sigma_p^2 = \omega^T \Sigma \omega
$$

- $\omega$: portfolio weights
- $\Sigma$: covariance matrix
- **Use:** Objective for minimum-variance and efficient-frontier optimization.
- **Where:** p. 159

### HRP bisection weight

$$
\alpha = 1 - \frac{V_0}{V_0 + V_1}
$$

- $V_0, V_1$: variances of the two sub-clusters
- $\alpha$: multiplier for cluster 0 weights; cluster 1 gets 1-\alpha
- **Use:** Recursive top-down allocation in hierarchical risk parity.
- **Where:** p. 457

### Mean-reversion z-score factor

$$
z = \frac{r_{last} - \bar r_{1y}}{\sigma_{1y}}
$$

- $r_{last}$: latest monthly return
- $\bar r_{1y}$: mean of monthly returns over the past year
- $\sigma_{1y}$: their standard deviation
- **Use:** Short-term reversal signal for long/short selection.
- **Where:** p. 140, p. 168

### Ornstein-Uhlenbeck half-life

$$
dz_t = \theta(\mu - z_t)dt + \sigma dW_t,\quad t_{1/2} = \frac{\ln 2}{\theta}
$$

- $z_t$: spread
- $\theta$: mean-reversion speed
- $\mu$: long-run mean
- $W_t$: Brownian motion
- **Use:** Sets the rolling window (2 half-lives) for the pairs z-score.
- **Where:** p. 315

### GARCH(p,q)

$$
\sigma_t^2 = \omega + \sum_{i=1}^{p}\alpha_i\epsilon_{t-i}^2 + \sum_{j=1}^{q}\beta_j\sigma_{t-j}^2
$$

- $\sigma_t^2$: conditional variance
- $\epsilon_t$: return innovation
- $\omega,\alpha_i,\beta_j$: parameters
- **Use:** Volatility forecasting. GARCH(2,2) had the lowest RMSE on NASDAQ returns.
- **Where:** p. 298, p. 300

### Ridge and lasso objectives

$$
\hat\beta = \arg\min_\beta \sum_i (y_i - x_i^T\beta)^2 + \lambda\sum_j \beta_j^2 \;\;(\text{ridge}),\quad +\lambda\sum_j|\beta_j| \;\;(\text{lasso})
$$

- $\lambda$: regularization strength chosen by CV
- $\beta$: coefficients, intercept unpenalized
- **Use:** Shrinkage regression for return prediction. Lasso also selects features.
- **Where:** p. 223, p. 224, p. 225

### Amihud illiquidity

$$
ILLIQ_t = \frac{1}{21}\sum_{s=t-20}^{t}\frac{|r_s|}{DV_s}
$$

- $r_s$: daily return
- $DV_s$: daily dollar volume
- **Use:** Liquidity characteristic used in the conditional autoencoder.
- **Where:** p. 656, p. 752

### Q-learning update

$$
Q(S_t,A_t) \leftarrow Q(S_t,A_t) + \alpha\left[R_{t+1} + \gamma\max_a Q(S_{t+1},a) - Q(S_t,A_t)\right]
$$

- $\alpha$: learning rate
- $\gamma$: discount factor
- $R_{t+1}$: reward
- $Q$: action-value function
- **Use:** Model-free RL. DDQN uses the online network to select the action and the target network to value it.
- **Where:** p. 707, p. 711

## Strategies

### Short-term mean-reversion long/short (Zipline)

- **Edge:** Weak reversion of monthly returns toward their rolling mean.
- **Signals:** z-score of the latest monthly return against the past year's monthly returns. Long the 50 most negative, short the 50 most positive.
- **Parameters:** Universe: 1,000 stocks with highest 30-day average volume. Equal weights 1/N per side (a mean-variance variant uses PyPortfolioOpt max-Sharpe on 252+1 days). Weekly rebalance at the open.
- **Limitations:** Backtest Sharpe 0.37 overall, beta 0.25, alpha ≈ 0. IC < 0.05 with high quintile turnover (0.56-0.83), so costs threaten the edge. A toy example.
- **Where:** p. 140, p. 149, p. 150, p. 168, p. 169, p. 170, p. 175

### Cointegrated stock/ETF pairs with Kalman hedge ratio

- **Edge:** Mean reversion of a stationary spread between cointegrated assets.
- **Signals:** Quarterly Engle-Granger and Johansen tests on a 2-year lookback; trade only pairs where both agree. Spread = y + hedge ratio·x, with the hedge ratio from a Kalman rolling regression on Kalman-smoothed prices. Enter when |z| > 2 (long below -2, short above +2). Exit when z crosses zero or a negative-return stop is hit.
- **Parameters:** Rolling window = min(2 × half-life, lookback). Trading window 6 months after each test. 172 stocks × 138 ETFs, 2017-2019.
- **Limitations:** Contains look-ahead bias (pairs not closing within 6 months are dropped) and no costs. Alpha 0.08, Sharpe 0.75. Multiple testing across about 23,000 pairs; rules are static.
- **Where:** p. 313, p. 314, p. 315, p. 316, p. 318, p. 319

### Random-forest (LightGBM) long-short Japanese equities

- **Edge:** Nonlinear short-horizon return predictability from lagged returns and technical indicators.
- **Signals:** Average of the top 1-day-ahead LightGBM random-forest models. Long the 25 highest positive predictions, short the 25 most negative. Trade only if at least 15 candidates exist per side. Daily.
- **Parameters:** 1,000 most-traded Japanese stocks (Stooq), 2010-2019. Features: returns over 1, 5, 10, 21, 63 days, PPO, NATR, RSI, Bollinger, date dummies. Commission $0.05/share, no slippage.
- **Limitations:** Data quality is opaque. CV results noisy and inconsistent across lookbacks. Out-of-sample Sharpe 0.61 vs 0.96 in-sample. No slippage modeled.
- **Where:** p. 377, p. 378, p. 379, p. 382, p. 384, p. 385

### LightGBM ensemble daily long-short US equities

- **Edge:** Daily return predictability from price-based features and seasonality.
- **Signals:** 1-day forecast averaged over the 10 best LightGBM configurations (selected on 1-day quantile spread). Long top 25, short bottom 25, daily.
- **Parameters:** Quandl US equities. Validation 2015-16, test 2017. Shallow trees (4-8 leaves), learning rate 0.1-0.3, feature fraction 95%, min_data_in_leaf 250-1,000. No early stopping.
- **Limitations:** Out-of-sample annual return 8.0% vs 27.3% in-sample. Daily turnover around 115-127%, with very generous cost assumptions. Only 50% of round trips profitable.
- **Where:** p. 408, p. 410, p. 420, p. 421, p. 422, p. 423

### Feedforward DNN daily long-short US equities

- **Edge:** Nonlinear combination of momentum, volatility, lagged-return and ranking features.
- **Signals:** Average prediction of the best 3 architectures (median daily IC ≈ 0.024). Long 50 highest positive, short 50 lowest negative, provided at least 10 candidates per side. Daily.
- **Parameters:** 995 stocks, 2010-2017. Dense layers (16,8) to (64,32), tanh, dropout 0-0.2, batch 64/256, 20 epochs. Last 12 months held out.
- **Limitations:** No transaction costs. 12-month out-of-sample period with Sharpe 2.15 vs in-sample 0.72 is suspicious. R2 near zero when IC is regressed on hyperparameters.
- **Where:** p. 561, p. 562, p. 564, p. 565, p. 566, p. 567, p. 568

### CNN-TA: technical indicators as a 15×15 image

- **Edge:** A CNN learns local patterns across indicator types and lookback intervals.
- **Signals:** 15 indicators/factor betas × 15 periods (6-20), selected by mutual information and reordered by Ward clustering. Predict 1-day returns; long top 25 and short bottom 25, daily.
- **Parameters:** 500 most-traded US stocks, 2007-2017. 2 conv layers (16, 32 filters, kernel 3). Ensemble of models trained 4, 8 and 9 epochs. 5-year training window, 3-month validation.
- **Limitations:** Daily IC ≈ 0.009. Cumulative 35.6%, Sharpe 0.53 before costs. Not robust: small changes give much worse results.
- **Where:** p. 598, p. 600, p. 601, p. 602, p. 603, p. 604, p. 605

### ML long-only with HRP / equal / mean-variance weights

- **Edge:** Boosting next-day forecasts combined with alternative allocation rules.
- **Signals:** Long the 25 highest positive forecasts if at least 20 are positive, else go to cash. Daily rebalance.
- **Parameters:** 1,000 most liquid US stocks, 2015-2017. Weights from PyPortfolioOpt (HRP, MV) or 1/N.
- **Limitations:** Cumulative 207.3% MV vs 133% EW vs 75.1% HRP, but with betas of 1.67-1.87. The author says results are highly sensitive to the number of stocks and the period.
- **Where:** p. 458, p. 459, p. 460

### Conditional autoencoder factor model (after Gu, Kelly, Xiu)

- **Edge:** Latent factors with loadings that vary in time and depend nonlinearly on stock characteristics.
- **Signals:** The beta network maps 16 rank-normalized characteristics at t-1 to K loadings. The factor network maps returns to K factors. Prediction = dot product. Sort into quintiles.
- **Parameters:** About 3,900 US stocks (yfinance), 1990-2019, weekly. K = 4, 8 hidden units, 15 epochs. 20-year training window, next year predicted, folds 2015-2019.
- **Limitations:** Survivorship bias, since delisted stocks are missing. Overall IC 0.02-0.03. About 10 bps quintile spread with costs ignored. Configuration chosen on the same folds that are reported.
- **Where:** p. 653, p. 655, p. 657, p. 658, p. 659, p. 660, p. 661

### DDQN single-stock trading agent

- **Edge:** RL policy learned from lagged returns and indicators with a cost-aware reward.
- **Signals:** Actions: short, flat, long (full capital). Reward = position × daily return minus costs.
- **Parameters:** Episodes of 252 days, 10 bps trading cost, 1 bp per idle day. 2,000 episodes. ε decays linearly from 1.0 to 0.1 over 500 episodes, then by a factor of 0.995. Network: 2×64 units with dropout. AAPL.
- **Limitations:** Single stock, so overfitting risk is high. Results are training-simulation only: it beats buy-and-hold in somewhat more than half of recent episodes.
- **Where:** p. 716, p. 719, p. 720, p. 721, p. 722

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 0.021 / 0.025 / 0.015 / 0.001 | Mean IC of mean-reversion factor at 5D/10D/21D/42D horizons | Quandl US equities, about 3-year Zipline/Alphalens test | backtest | p. 149 |
| 0.713 / 0.454 / -0.011 / -0.016 | Mean factor rank autocorrelation, 5D/10D/21D/42D | Mean-reversion factor, US equities | backtest | p. 150 |
| 0.37 | Sharpe ratio (all periods) of mean-reversion long/short | Zipline backtest, out-of-sample year 2016 had 0.64 | backtest | p. 175 |
| seven | Max number of strategy variants supportable with 2 years of daily data (45 for 5 years) | Minimum backtest length, Bailey, Borwein and Prado 2016 | argument | p. 254 |
| around 3,000 months | Estimation window needed for sample-based mean-variance to beat 1/N with 25 assets (about 6,000 for 50) | DeMiguel, Garlappi, Uppal 2009 | argument | p. 162 |
| 0.017 | Pooled 3-year rank correlation (IC) of OLS daily return predictions | Top 100 US stocks by dollar volume, 2015-2017, walk-forward CV | backtest | p. 235 |
| 0.75 | Average Sharpe ratio of cointegration pairs strategy | US stocks/ETFs 2017-2019, no costs, some look-ahead bias | backtest | p. 318 |
| 0.79 percent | Share of more than 46,000 pairs where Johansen and Engle-Granger agree on cointegration (366 pairs) | Stooq stocks/ETFs 2010-2019 | backtest | p. 312 |
| 0.96 / 0.61 | Sharpe ratio in-sample / out-of-sample, Japanese long-short | LightGBM random forest, 2016-17 vs 2018-19, $0.05/share commission | backtest | p. 385 |
| 27.30% / 8.00% | Annual return in-sample / out-of-sample, US boosting long-short | LightGBM ensemble, validation 2015-16 vs test 2017 | backtest | p. 421 |
| 115.10% | Average daily turnover, US boosting long-short (all periods) | Zipline backtest 2015-2017 | backtest | p. 422 |
| 0.5 basis points | Average per-minute top-minus-bottom decile spread of intraday LightGBM signal | NASDAQ 100 minute bars, 2-year out-of-sample, before costs | backtest | p. 427 |
| 207.3 percent | Cumulative return of mean-variance weighted ML long-only (vs 133 percent EW, 75.1 percent HRP) | 1,000 liquid US stocks 2015-2017 | backtest | p. 460 |
| 2.15 | Out-of-sample Sharpe ratio of DNN long-short (0.72 in-sample) | 995 US stocks, 12-month holdout, before costs | backtest | p. 568 |
| 35.6 percent | Cumulative return of CNN-TA long-short, Sharpe 0.53 | 500 US stocks, before costs | backtest | p. 605 |
| 6.02 | Test IC (×100) of bidirectional GRU predicting 5-day post-filing returns from 10-K text | 16,355 SEC filings 2013-16, p-value 1.48% | backtest | p. 637, p. 638 |
| 35 percent | Estimated annualized return of Renaissance Medallion Fund since 1982 | Industry estimate cited | live | p. 47 |
| a quarter | Decline in anomaly excess returns from discovery to publication (over 50 percent after publication) | Factor decay research cited | argument | p. 55 |
| 0.05 or even 0.1 | IC level said to allow significant outperformance given enough breadth | Fundamental law discussion | argument | p. 148 |
| -0.0099 | IC of WorldQuant Alpha 001 vs 1-day forward returns (MI 0.0129) | 500 most-traded US stocks, 2007-2016 | backtest | p. 759 |
| 0.16 | Rank correlation between mutual-information and IC feature rankings | About 130 alpha factors, factor evaluation | backtest | p. 762 |

## Limitations

- Nearly all strategy results are backtests on free data (Quandl Wiki, Stooq, yfinance) that may contain survivorship bias, poor corporate-action adjustment and imprecise timestamps. (p. 377, p. 635, p. 653)
- Most strategies trade daily with high turnover, yet costs are omitted or generous (no slippage, flat per-share commissions). (p. 384, p. 423, p. 567, p. 605)
- Several reported results contain acknowledged biases: look-ahead in pairs-trade selection, early stopping on validation data in the 1D CNN, and models chosen and evaluated on the same folds. (p. 316, p. 318, p. 597)
- Signal-to-noise is very low. ICs are often 0.01 to 0.03, hyperparameter effects are noisy, and complex models (random forests, deeper nets) often fail to beat simpler ones. (p. 374, p. 382, p. 565, p. 724)
- Out-of-sample periods are short (often 1-2 years) and performance commonly fades sharply from in-sample. (p. 385, p. 421, p. 568)
- The author says the book offers no investment advice or ready-made algorithms, and some examples deliberately show weak results. (p. 31)
- The RL and GAN chapters are proof-of-concept: one stock, training-only evaluation, and a fidelity test (AUC 0.15) that is open to question. (p. 687, p. 689, p. 722)
- Many alternative datasets contain no alpha at all, and exclusive datasets decay as access spreads. (p. 100, p. 101, p. 102)

## Quotes

> "backtest performance is only informative if the number of trials is reported to allow for an assessment of the risk of selection bias" (p. 253)

> "backtest results will be exceedingly positive when early stopping uses out-of-sample data" (p. 542)

> "mining for signals in large datasets is prone to multiple testing bias and false discoveries" (p. 756)

## Glossary

- **ML4T workflow**: End-to-end process from data sourcing through feature engineering, model tuning, strategy design, backtesting and evaluation.
- **Alpha factor**: A transformation of market, fundamental or alternative data into one value per asset per date, meant to predict returns.
- **Alphalens**: Open-source library for evaluating factor predictive power: quantile returns, IC and turnover.
- **Zipline**: Event-driven backtester (from Quantopian) with point-in-time data bundles and a Pipeline API for cross-sectional factors.
- **pyfolio**: Library producing performance and risk tear sheets from backtest returns, positions and transactions.
- **MultipleTimeSeriesCV**: The book's custom walk-forward splitter for panel data, with set train length, test length and lookahead gap.
- **Purging / embargoing**: Removing training samples whose labels overlap or immediately follow the test window, to prevent leakage.
- **Deflated Sharpe ratio**: Sharpe ratio significance adjusted for the number of trials, non-normality and sample length.
- **Transfer coefficient**: How efficiently forecasts translate into positions under constraints. It scales the fundamental law.
- **HRP**: Hierarchical risk parity: allocation by correlation clustering plus recursive inverse-variance bisection.
- **Quantamental**: Combining discretionary fundamental analysis with systematic, data-driven methods.
- **Dollar bars**: Bars formed each time a fixed traded dollar value accumulates.
- **SHAP**: SHapley Additive exPlanations, game-theoretic per-prediction feature attribution.
- **TimeGAN**: GAN for time series that combines adversarial, supervised next-step and reconstruction losses in a learned embedding space.
- **DDQN**: Double deep Q-network: the online network selects actions, the target network evaluates them, which reduces overestimation.
- **Formulaic alphas**: Kakushadze's 101 WorldQuant-style factor expressions built from time-series and cross-sectional operators.
