---
id: book-quantitative-trading-ernest-p-chan-2021
title: "Quantitative Trading: How to Build Your Own Algorithmic Trading Business (Second Edition)"
authors: "Ernest P. Chan"
year: "2021"
topics: ["algorithmic-trading", "backtesting", "backtest-overfitting", "kelly-criterion", "mean-reversion", "statistical-arbitrage", "risk-management", "machine-learning"]
source: {"pdf": "quantitative-trading-ernest-p-chan-2021.pdf", "sha256": "f7dbdf28d1f6a2f534bfeadcb9ef4855628170278f86c586ab655f459ba797fe", "pages": 256}
distilled: {"date": "2026-12-04", "input_sha256": "de25169afad639b5cb90af6be844f73a9902fc69496fe7d099558b555c32a347", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 6, "cost_usd": 1.8331, "input_tokens": 220512, "output_tokens": 64841, "seconds": 432.17}
---

# Quantitative Trading: How to Build Your Own Algorithmic Trading Business (Second Edition)

Ernest P. Chan, 2021

## TL;DR

- Leverage should come from the Kelly formula, F* = C^{-1}M, with each f_i equal to m_i/s_i^2 for independent strategies. Use half-Kelly in practice, and also cap leverage at the maximum tolerable one-period drawdown divided by the worst historical one-period loss. Rebalance daily and re-estimate on a trailing window, about six months for strategies that hold roughly a day. (p. 134, p. 136, p. 143, p. 146, p. 147)
- With Kelly leverage, the maximum compounded growth is g = r + S^2/2, so the Sharpe ratio counts for more than raw return. A short-horizon strategy with a high Sharpe and low raw return beats one with high return and a low Sharpe. Levered low-beta portfolios should also beat unlevered high-beta ones. (p. 43, p. 45, p. 136, p. 213)
- To limit data snooping: use at most about five parameters, set a minimum backtest or paper-trading length from the Sharpe ratio (Bailey and López de Prado), test out of sample, run sensitivity analysis and simplify, and spread capital across parameter sets. Check for look-ahead bias by truncating the data and confirming that the positions come out identical. (p. 83, p. 84, p. 85, p. 95, p. 96)
- Transaction costs, survivorship bias and noisy high/low prints can wipe out backtested edges. The Khandani-Lo reversal strategy on S&P 500 stocks in 2006 had a Sharpe of about 0.25 before costs and about -3.19 after 5 bp one-way costs. A toy low-price strategy returned -42% on survivorship-free data and 388% on biased data. (p. 69, p. 70, p. 98, p. 99)
- Machine learning works best as a tuner, not as a market predictor. Metalabeling and Conditional Parameter Optimization predict the returns of your own strategy, which nobody else is trying to predict, and pick parameters for each day. On GLD out of sample, CPO lifted the Sharpe from 1.947 to 2.325. (p. 14, p. 53, p. 163, p. 170)
- Mean reversion is more common across a cross-section or in cointegrated spreads than in single price series. Use the Ornstein-Uhlenbeck half-life as the holding period. Stop losses suit momentum but not reversal. Equity seasonals have faded, while energy-futures seasonals still show an edge. (p. 158, p. 194, p. 198, p. 207, p. 215)

## Key concepts

### Kelly optimal leverage and allocation

- **Definition:** If strategy returns are Gaussian, the allocation that maximizes long-run compounded growth is F* = C^{-1}M, where C is the covariance matrix of the strategies' excess returns and M is their mean excess returns. For a single strategy this reduces to f = m/s^2.
- **Intuition:** Variance drags compounded growth down by s^2/2, so the best leverage trades off mean return against that drag.
- **When to use:** Setting overall leverage and splitting capital across strategies. Recompute daily as equity changes and re-estimate from trailing data.
- **Where:** p. 134, p. 135, p. 155, p. 156

### Half-Kelly and fat-tail leverage cap

- **Definition:** Halve the Kelly leverage, and also limit it to the maximum tolerable one-period drawdown divided by the worst historical one-period loss. Use whichever is smaller.
- **Intuition:** Estimated parameters are uncertain and real returns have fat tails. Lower leverage also means less forced selling during contagion episodes.
- **When to use:** Always, before deploying Kelly-sized positions.
- **Where:** p. 136, p. 146, p. 147

### Sharpe ratio conventions

- **Definition:** Mean excess return divided by its standard deviation, annualized by multiplying by sqrt(N_T), where N_T is the number of periods per year. Do not subtract the risk-free rate for dollar-neutral or intraday strategies that carry no financing cost.
- **Intuition:** Short-sale proceeds and the margin balance earn about the risk-free rate, so the return is already an excess return.
- **When to use:** Comparing strategies. For hourly bars during NYSE hours, N_T is 1,638, not 6,048.
- **Where:** p. 45, p. 72, p. 73

### Maximum drawdown and duration

- **Definition:** Drawdown is the distance of current equity from the running high watermark. Maximum drawdown is the deepest such fall. Maximum duration is the longest stretch before a new high.
- **Intuition:** Measures the pain a trader has to sit through. The deepest drawdown and the longest one usually happen at different times.
- **When to use:** Screening strategies against your own tolerance, e.g. 20% and three months.
- **Where:** p. 47, p. 48, p. 77

### Look-ahead bias truncation test

- **Definition:** Run the backtest on all the data, then rerun it with the last N days removed (N from 10 to 100). The positions over the shared period must match exactly.
- **Intuition:** If a signal uses future data, removing that future data changes earlier positions.
- **When to use:** Any backtest written in code, where lagging the inputs is easy to forget.
- **Where:** p. 82, p. 83

### Data-snooping mitigation

- **Definition:** Keep parameters to five or fewer, require a minimum sample length given the Sharpe ratio, validate out of sample, run sensitivity analysis, remove conditions, average across parameter sets, or optimize parameters on a rolling basis.
- **Intuition:** With little independent financial data, flexible models fit noise.
- **When to use:** During strategy development, and when live results fall short of the backtest.
- **Where:** p. 84, p. 85, p. 86, p. 95, p. 129

### Conditional Parameter Optimization (CPO)

- **Definition:** A supervised model (boosted random forest) is trained on market-condition features plus parameter values to predict the strategy's next-period return. Each day the parameter set with the highest prediction is used.
- **Intuition:** Parameters can adapt to the regime faster than walk-forward optimization allows, and the prediction target is private to the trader, so it is not crowded.
- **When to use:** When you already have a base strategy with a few adjustable parameters and want regime-adaptive tuning.
- **Where:** p. 162, p. 163, p. 165, p. 166, p. 170

### Cointegration vs. correlation

- **Definition:** Cointegration means a linear combination of nonstationary prices is stationary (I(0)). Correlation describes how returns co-move over a short horizon.
- **Intuition:** Correlated stocks can still drift apart over time, while a cointegrated spread keeps reverting. KO/PEP returns are correlated at 0.4849, yet the pair is not cointegrated.
- **When to use:** Choosing pairs for spread mean reversion. Test with CADF or Engle-Granger.
- **Where:** p. 171, p. 178, p. 179

### Ornstein-Uhlenbeck half-life

- **Definition:** Regress the daily change of the spread on its lagged deviation from the mean to estimate theta. The half-life is ln(2)/theta.
- **Intuition:** The expected spread decays exponentially toward its mean. The estimate uses the whole series, not only the days with trades, so it is robust.
- **When to use:** Setting the holding period or time stop for mean-reversion trades.
- **Where:** p. 194, p. 195

### Factor models

- **Definition:** Excess returns R = Xb + u. Time-series factors are returns of hedge portfolios (Fama-French market, SMB, HML, WML). Cross-sectional factors use observed exposures such as P/E. Statistical factors come from PCA.
- **Intuition:** Factor returns are more autocorrelated than single-stock returns, so using the current factor return as the forecast can rank stocks.
- **When to use:** Ranking stocks by expected return over longer holding periods. Expect drawdowns when the regime changes.
- **Where:** p. 184, p. 185, p. 186, p. 187, p. 193

### Capacity and niches

- **Definition:** Capacity is how much capital a strategy can absorb before its returns suffer. Low-capacity niches, such as very frequent trading, few names, or rare seasonal trades, are left alone by institutions.
- **Intuition:** Small traders can act as liquidity providers. Large funds have to demand liquidity and pay for it.
- **When to use:** Picking strategies as an independent trader, and deciding when to add new strategies.
- **Where:** p. 54, p. 218, p. 221

### Stop losses and regimes

- **Definition:** A stop helps only when further moves in the same direction are expected (momentum). In mean reversion it exits at the worst point. Moves driven by news tend to persist, while large moves without news are usually liquidity events that revert.
- **Intuition:** A stop cannot prevent a catastrophic loss when prices gap through it.
- **When to use:** Designing exits.
- **Where:** p. 147, p. 148, p. 198

## Formulas

### Information ratio

$$
IR = \frac{\overline{R_p - R_b}}{\sigma(R_p - R_b)}
$$

- $R_p$: portfolio return
- $R_b$: benchmark return (the risk-free rate gives the Sharpe ratio)
- $\sigma$: standard deviation
- **Use:** Risk-adjusted performance relative to a benchmark that matches the traded universe.
- **Where:** p. 45

### Sharpe annualization

$$
S_{ann} = \sqrt{N_T}\, S_T
$$

- $S_T$: Sharpe ratio measured over periods of length T
- $N_T$: number of periods of length T in a year (252 for daily; 1,638 for hourly bars during NYSE hours)
- **Use:** Convert a per-period Sharpe ratio to an annual one, assuming returns are serially uncorrelated.
- **Where:** p. 73

### MAR ratio

$$
MAR = \frac{CAGR}{\text{MaxDD}}
$$

- $CAGR$: compound annual growth rate
- $\text{MaxDD}$: maximum drawdown
- **Use:** Return per unit of drawdown. Only partly independent of leverage.
- **Where:** p. 71

### Drawdown recursion

$$
C_t=(1+C_{t-1})(1+r_t)-1,\; HWM_t=\max(HWM_{t-1},C_t),\; DD_t=\frac{1+C_t}{1+HWM_t}-1
$$

- $C_t$: cumulative compounded return
- $r_t$: period return
- $HWM_t$: high watermark
- $DD_t$: drawdown (non-positive); its duration resets to 0 when DD_t = 0 and otherwise grows by 1
- **Use:** Compute maximum drawdown and its duration.
- **Where:** p. 77, p. 79

### Dividend adjustment factor

$$
\text{adj} = \frac{Close(T-1)-d}{Close(T-1)}
$$

- $d$: dividend with ex-date T
- $Close(T-1)$: close on the day before the ex-date
- **Use:** Multiply all prices before T by this factor. For an N-for-1 split, multiply them by 1/N.
- **Where:** p. 65

### Cross-sectional mean-reversion weights (Khandani-Lo)

$$
w_i = -\frac{r_i - r_{mkt}}{N}
$$

- $w_i$: capital weight of stock i
- $r_i$: previous-period return of stock i
- $r_{mkt}$: equal-weighted mean return across the universe
- $N$: number of stocks with valid prices
- **Use:** Buy the previous period's losers and short its winners.
- **Where:** p. 97, p. 98

### Net P&L after costs

$$
PnL^{net}_t = PnL_t - c\sum_i |w_{i,t}-w_{i,t-1}|
$$

- $c$: one-way cost per unit traded (e.g. 0.0005)
- $w_{i,t}$: weight of stock i at time t
- **Use:** Charge transaction costs on turnover.
- **Where:** p. 99

### Kelly allocation

$$
F^* = C^{-1}M,\quad f_i = \frac{m_i}{s_i^2}\text{ (independent strategies)}
$$

- $F^*$: vector of optimal leverages, one per strategy
- $C$: covariance matrix of strategy excess returns
- $M$: vector of mean one-period simple excess returns
- $m_i, s_i$: mean and standard deviation of strategy i's excess return
- **Use:** Optimal leverage and capital split across strategies.
- **Where:** p. 134, p. 135

### Growth rate under leverage

$$
g(f) = r + f m - \frac{s^2 f^2}{2}
$$

- $g$: long-run compounded growth rate
- $f$: leverage
- $r$: risk-free rate
- $m, s$: mean and standard deviation of excess return
- **Use:** Setting dg/df = 0 gives f = m/s^2.
- **Where:** p. 155, p. 156

### Maximum growth rate

$$
g^* = r + \frac{S^2}{2},\quad S = \sqrt{F^{*T} C F^*}
$$

- $S$: Sharpe ratio of the portfolio
- $r$: risk-free rate
- **Use:** Shows that the best achievable growth depends on Sharpe squared.
- **Where:** p. 136, p. 137, p. 140

### Fat-tail leverage cap

$$
l_{max} = \frac{\text{max tolerable one-period drawdown}}{\text{max historical one-period loss}}
$$

- $l_{max}$: maximum leverage; use the smaller of this and half-Kelly
- **Use:** Guards against fat tails.
- **Where:** p. 146, p. 147

### Leverage cap rescaling

$$
f_i \leftarrow f_i \frac{l}{\sum_j |f_j|}
$$

- $l$: maximum allowed leverage (2 overnight, 4 intraday under Reg T)
- **Use:** Scale Kelly weights down to fit regulatory limits.
- **Where:** p. 136

### Factor model

$$
R = Xb + u
$$

- $R$: N excess returns
- $X$: N x F exposure matrix
- $b$: F factor returns
- $u$: N specific returns
- **Use:** Break returns into common factors and stock-specific parts.
- **Where:** p. 184

### Ornstein-Uhlenbeck process and half-life

$$
dz = -\theta(z-\mu)dt + dW,\quad t_{1/2} = \frac{\ln 2}{\theta}
$$

- $z$: spread value
- $\mu$: long-run mean of the spread
- $\theta$: speed of mean reversion
- $dW$: Gaussian noise
- **Use:** Holding period for mean-reversion trades.
- **Where:** p. 194

### EMA z-score for CPO strategy

$$
Z(t)=\frac{Spread(t)-EMA(t)}{\sqrt{VAR(t)}},\; Spread(t)=GLD(t)-w\,GDX(t)
$$

- $w$: GDX hedge weight
- $EMA, VAR$: exponential moving average and variance of the spread over the lookback (weight about 2/lookback; reconstructed from garbled text)
- **Use:** Entry and exit signal in Example 7.1.
- **Where:** p. 164, p. 171

## Strategies

### GLD/GDX cointegrated pair (Example 3.6)

- **Edge:** GLD tracks gold and GDX holds gold miners, so their spread is stationary and mean-reverting.
- **Signals:** spread = GLD - h*GDX, with h from a no-intercept OLS on the training set. z = (spread - mean_train)/sd_train. Go long the spread (long GLD, short GDX) when z <= -2 and short it when z >= 2. Exit longs when z >= -1 and shorts when z <= 1.
- **Parameters:** Training set is the first 252 days (h about 1.63). Entry at 2 SD, exit at 1 SD. A variant with entry at 1 and exit at 0.5 is also tested. Daily adjusted closes from 2006 to 2007. The expected hold is about the half-life of 7.8 to 10 days.
- **Limitations:** Costs are not included. The training Sharpe is about 1.9 to 2.3 and the test Sharpe about 1.5, depending on the language. The variant thresholds were compared using test-set results. The cointegration evidence differs across MATLAB, Python and R. The relationship may break.
- **Where:** p. 87, p. 88, p. 89, p. 90, p. 91, p. 195

### CPO-tuned GLD Bollinger mean reversion (Example 7.1)

- **Edge:** A GLD-GDX lead-lag spread reverts intraday, and machine-learning tuning adapts the parameters to the day's conditions.
- **Signals:** Buy GLD when the EMA z-score is below -entry and short when it is above +entry. Exit at -0.6*entry for longs, and symmetrically for shorts. Flatten at 16:00. Each evening, a boosted random forest predicts next-day strategy return for all 400 parameter combinations, and the best one is used.
- **Parameters:** 1-minute bars, 2006 to 2020, 80/20 train/test split. GDX weight {2, 2.5, 3, 3.5, 4}. Entry threshold has 10 values from 0.2 to about 2 or more. Lookback {30, 60, 90, 120, 180, 240, 360, 720} minutes. 115 features from TA indicators on GLD and GDX over lookbacks of 50 to 3200 minutes.
- **Limitations:** The book states no cost assumption. It depends on the PredictNow.ai service. The parameter grid is partly garbled in the text. The results are a vendor demonstration.
- **Where:** p. 164, p. 165, p. 166, p. 170

### Khandani-Lo daily cross-sectional reversal (Examples 3.7, 3.8)

- **Edge:** Short-term liquidity provision: the previous day's losers tend to bounce and winners tend to fall back.
- **Signals:** Weights w_i = -(r_i - r_mkt)/N, rebalanced daily at the close. The Example 3.8 variant rebalances at the open.
- **Parameters:** S&P 500 in 2006. One-way cost 5 bp.
- **Limitations:** In large caps the Sharpe is about 0.25 before costs and about -3.19 after. The original profits come mostly from small and micro caps. The universe has survivorship bias. The book says rebalancing at the open is very positive but gives no figures.
- **Where:** p. 96, p. 97, p. 98, p. 99, p. 102

### ES Bollinger band mean reversion (cost illustration)

- **Edge:** Intraday reversion of E-mini S&P futures.
- **Signals:** Short when price is 2 moving SDs above its moving average and buy when 2 SDs below. Exit when price comes back within 1 SD. Decisions every 5 minutes.
- **Parameters:** Lookback not stated.
- **Limitations:** Sharpe about 3 before costs and -3 with a 1 bp cost.
- **Where:** p. 50

### PCA statistical factor long-short (Example 7.4)

- **Edge:** Factor returns persist into the next period.
- **Signals:** Each day, run PCA on 252 days of returns and regress returns on the top 5 factors. The fitted value is the expected return. Go long the top 50 and short the bottom 50.
- **Parameters:** S&P 600 small caps. Lookback 252, 5 factors, topN 50, no costs.
- **Limitations:** Annual return of only 2% to 4% and a Sharpe of 0.21 to 0.58, before costs.
- **Where:** p. 188, p. 189, p. 191

### January effect small-cap reversal (Example 7.6)

- **Edge:** December tax-loss selling pushes down the year's losers, which recover in January.
- **Signals:** At the end of December, rank S&P 600 stocks by that year's return. Go long the bottom decile and short the top decile, and hold to the end of January.
- **Parameters:** Cost of 5 bp one-way on each leg.
- **Limitations:** Returns were -2.4% in 2006, -0.7% in 2007 and +8.8% in 2008. There is only one trade a year.
- **Where:** p. 199, p. 200

### Year-on-year same-month seasonal (Heston-Sadka, Example 7.7)

- **Edge:** Stocks that did well in a calendar month were claimed to do well in the same month the next year.
- **Signals:** Each month, go long the top decile by return in the same month a year earlier and short the bottom decile.
- **Parameters:** S&P 500 constituents, monthly rebalancing.
- **Limitations:** Annual return was -1.29% with a Sharpe of -0.12. The effect is gone, and the universe has survivorship bias.
- **Where:** p. 203, p. 204

### Gasoline spring seasonal

- **Edge:** Demand rises ahead of the North American summer driving season.
- **Signals:** Buy one May RB contract at the close on April 13 (or the next trading day) and sell at the close on April 25 (or the previous trading day).
- **Parameters:** One contract. QU minis are half the size but illiquid.
- **Limitations:** Losses in 2009 (-890) and 2012 (-7,997). Drawdowns from entry reach -8,742. One trade a year makes data snooping hard to rule out.
- **Where:** p. 207, p. 208

### Natural gas spring seasonal

- **Edge:** Summer power demand for air conditioning.
- **Signals:** Buy the June NG contract at the close on February 25 (or the next trading day) and exit on April 15 (or the previous trading day).
- **Parameters:** One contract, or QG minis for half the size.
- **Limitations:** Weaker out of sample, with losses in 2009, 2010, 2012 and 2015. Very volatile, with drawdowns down to -10,657.
- **Where:** p. 209, p. 210

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 0.789317538 | Sharpe ratio | Long-only IGE, Nov 2001 to Nov 2007, 4% risk-free rate subtracted | backtest | p. 74 |
| 0.783681 | Sharpe ratio | IGE long, SPY short, dollar-neutral, same period | backtest | p. 76 |
| 497 | Maximum drawdown duration (trading days) | IGE-SPY hedge | backtest | p. 78 |
| -0.0953 | Maximum drawdown | IGE-SPY hedge, MATLAB (the Excel version reports about 10.53%) | backtest | p. 78 |
| 681 | Data points needed | Backtest Sharpe of 1 gives 95% confidence that the true Sharpe is at least 0 (2.71 years of daily data) | argument | p. 85 |
| 2,739 | Data points needed | Backtest Sharpe of 1.5 needed for the true Sharpe to be at least 1 (10.87 years of daily data) | argument | p. 85 |
| 174 | Data points needed | Backtest Sharpe of 2 gives true Sharpe at least 0 | argument | p. 85 |
| -42 percent | Total return | Toy strategy buying the 10 lowest-priced of the top 1,000 stocks, 2001, survivorship-free data | backtest | p. 69 |
| 388 percent | Total return | Same toy strategy on survivorship-biased data | backtest | p. 70 |
| 1.4887 | Test-set Sharpe | GLD/GDX pair, MATLAB, no costs (training 2.0822) | backtest | p. 90 |
| 3.0 | Test-set Sharpe | GLD/GDX with entry at 1 SD and exit at 0.5 SD (training 2.9) | backtest | p. 91 |
| 0.25 | Sharpe ratio before costs | Khandani-Lo reversal, S&P 500, 2006 | backtest | p. 98 |
| 4.47 | Sharpe ratio | Original Khandani-Lo claim for 2006, before costs | backtest | p. 96 |
| -3 | Sharpe ratio after costs | ES Bollinger strategy at 1 bp cost (about 3 before costs) | backtest | p. 50 |
| 5 basis points | One-way transaction cost | S&P 500 stocks, excluding commissions; ES about 1 bp | argument | p. 49 |
| 2.528 | Kelly leverage | SPY with 11.23% mean return, 16.91% SD and 4% risk-free rate | argument | p. 137 |
| 13.14 | Levered compounded growth rate (%) | SPY at full Kelly | argument | p. 137 |
| 0.1529 | Compounded growth rate | Kelly portfolio of OIH/RKH/RTH, F = (1.2919, 1.1723, -1.4882), S = 0.4751, in-sample | backtest | p. 140 |
| 20.47 | Worst one-day loss (%) | S&P 500, Oct 19 1987. Implies max leverage of about 1 vs. half-Kelly of 1.26 | argument | p. 147 |
| 2.325 | Sharpe ratio | CPO-tuned GLD strategy, 3-year test ending Dec 2020 (unconditional version 1.947) | backtest | p. 170 |
| 19.77% | Annual return | CPO GLD (unconditional version 17.29%). Calmar 1.454 vs. 0.984 | backtest | p. 170 |
| 7.839031 | Half-life (days) | GLD-GDX spread, Ornstein-Uhlenbeck fit | backtest | p. 196 |
| 0.4849 | Daily return correlation | KO vs. PEP, which are not cointegrated | backtest | p. 179 |
| 0.211120 | Sharpe ratio | PCA factor strategy, S&P 600, no costs, MATLAB (annual return 0.020205) | backtest | p. 189 |
| 0.0881 | January return | January-effect strategy, S&P 600, Jan 2008 | backtest | p. 200 |
| -0.0129 | Average annual return | Year-on-year seasonal, S&P 500 | backtest | p. 204 |
| -7,997 | P&L ($) | Gasoline RB seasonal, 2012, out of sample | backtest | p. 208 |
| 30 to 40 percent | Typical R^2 | Good 50-factor model on monthly returns of 1,000 stocks (Grinold and Kahn) | argument | p. 186 |
| 22.5 percent | Fund loss | Goldman Sachs Global Alpha, August 2007 quant meltdown | live | p. 144 |
| 1 percent | Maximum order size as a share of average daily volume | Rule of thumb to limit market impact | argument | p. 125 |

## Limitations

- Kelly and the growth formulas assume Gaussian returns with fixed parameters. Fat tails and events with no historical precedent are not captured. (p. 134, p. 147)
- Several examples use survivorship-biased universes, such as current S&P 500 constituents, and most ignore transaction costs. Results are upper bounds. (p. 97, p. 188, p. 203)
- MATLAB, Python and R outputs disagree in several places: GLD/GDX Sharpe, cointegration t-statistics, the R Kelly allocation, PCA returns, and Excel vs. code drawdown. The MATLAB drawdown function uses max where it should use min. (p. 78, p. 79, p. 90, p. 142, p. 175, p. 191)
- The CPO results come from a vendor demonstration with no stated cost assumption, and the entry-threshold grid is garbled in the text. (p. 164, p. 170)
- Seasonal strategies trade about once a year, so data snooping is hard to rule out. The text gives conflicting win-streak claims for the energy trades. (p. 207, p. 209, p. 210)
- The GLD/GDX threshold variant was judged partly on test-set performance, which turns the test set into training data. (p. 91)
- Regime shifts (decimalization, short-sale rule changes) make older backtests unrepresentative. Only the last decade or so of data is really usable. (p. 51, p. 83, p. 129, p. 130)
- High-frequency strategies are hard to backtest without quote and order-book data, and their results depend heavily on technology. (p. 212)

## Quotes

> "No backtest performance is realistic without incorporating transaction costs." (p. 96)

> "the one golden rule in risk management is to keep the size of your portfolio under control at all times." (p. 153)

> "Thus, a reversal model for entry signals will never recommend a stop loss." (p. 198)

## Glossary

- **Dollar-neutral**: A portfolio whose long market value equals its short market value.
- **Market-neutral**: A portfolio with a beta near zero to the market index.
- **Regulation T**: SEC margin rule that limits retail leverage to 2x overnight and 4x intraday.
- **Survivorship bias**: Inflated backtests caused by databases that leave out delisted or merged stocks.
- **Look-ahead bias**: Using information in a backtest that was not available at the time of the trade.
- **Data-snooping bias**: Overfitting parameters or design choices to noise in historical data.
- **Slippage**: The gap between the price that triggered an order and the price at which it filled.
- **High watermark**: The highest equity level reached so far.
- **Capacity**: The capital a strategy can absorb without its returns degrading.
- **Metalabeling**: Using machine learning to predict whether your own strategy's signals will be profitable.
- **CPO**: Conditional Parameter Optimization: machine-learning choice of strategy parameters for each period, based on market features.
- **Cointegration**: Nonstationary series that have a stationary linear combination.
- **Half-Kelly**: Half of the Kelly-optimal leverage.
- **Dark pool**: Off-exchange venue where orders are matched without displayed quotes.
- **Proprietary trading firm**: A firm that gives members leverage beyond Reg T in exchange for rules and fees. Members need FINRA Series 7.
- **PEAD**: Post-earnings announcement drift: momentum that follows earnings surprises.
