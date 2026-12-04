---
id: book-dual-momentum-investing-gary-antonacci-2014
title: "Dual Momentum Investing: An Innovative Strategy for Higher Returns with Lower Risk"
authors: "Gary Antonacci"
year: "2015"
topics: ["momentum", "trend-following", "tactical-allocation", "systematic-trading", "behavioral-finance", "backtest-overfitting", "risk-management", "portfolio-construction"]
source: {"pdf": "dual-momentum-investing-gary-antonacci-2014.pdf", "sha256": "ffd56074613c0bcfa4fab99a0120b7e21f2f29c5f08fae94c6ed9a2217983cb2", "pages": 248}
distilled: {"date": "2026-12-04", "input_sha256": "eadecece1e36607ad1380082c4ebf010a7343f585ff6005d08493d5f019728da", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 5, "cost_usd": 1.5172, "input_tokens": 188049, "output_tokens": 52948, "seconds": 345.689}
---

# Dual Momentum Investing: An Innovative Strategy for Higher Returns with Lower Risk

Gary Antonacci, 2015

## TL;DR

- Global Equities Momentum (GEM) is a monthly rule over three indexes. First pick whichever of the S&P 500 and MSCI ACWI ex-US did better over the past 12 months. Hold it only if its 12-month return beat T-bills; otherwise hold US aggregate bonds. In the 1974-2013 backtest it returned 17.43% a year with 12.64% volatility, a Sharpe ratio of 0.87 and a maximum drawdown of 22.7%. (p. 125, p. 127)
- Relative (cross-sectional) momentum raises returns but does little to cut volatility or drawdown. Absolute (time-series) momentum works as a trend filter and cuts drawdowns sharply. The two are complementary: their monthly returns correlate at 0.69, and each helped in different years. (p. 48, p. 122, p. 123, p. 129)
- A 12-month look-back is the single parameter. The author picks it because it appears again and again in the literature, from Cowles and Jones (1937) to Moskowitz et al. (2012), and works for both momentum types. Using one well-established parameter limits overfitting. Look-backs of 3 to 12 months all beat ACWI on Sharpe ratio and drawdown. (p. 128, p. 136, p. 139, p. 173)
- Absolute momentum can sit on top of almost any asset or portfolio. Applied to 60/40 and to an equal-weight 'parity' mix, it raised the Sharpe ratio, cut maximum drawdown and raised the share of profitable months for every asset tested over 1974-2012. It also did not raise the average correlation between assets. (p. 175, p. 182, p. 186)
- The author argues that most enhancements, short backtests of about 15 years and heavily optimized rules are likely overfit. He cites multiple-comparison problems, Lopez de Prado on backtest overfitting, and variance ratios showing that 1999-2013 was mean-reverting in a way unlike other periods. (p. 140, p. 141, p. 143)
- On a risk-adjusted basis, stock-level momentum (AQR index, about 0.7% a year in costs) did worse than simply applying absolute momentum to the Russell 1000. Industry/sector momentum is a cheaper way to capture most of the stock momentum effect. (p. 149, p. 155)

## Key concepts

### Absolute (time-series) momentum

- **Definition:** The signal is the sign of an asset's own excess return over T-bills across the look-back. If positive, hold the asset; if not, move to a safe asset (bonds or T-bills).
- **Intuition:** Trends persist, so a negative trailing excess return points to a regime that is likely to keep losing. It acts like a stop loss that comes with its own rule for getting back in.
- **When to use:** As a drawdown-control overlay on any asset or portfolio, including portfolios with only one asset.
- **Where:** p. 109, p. 119, p. 121, p. 172

### Relative (cross-sectional) momentum

- **Definition:** Rank assets by past return over a look-back and hold the strongest.
- **Intuition:** Winners keep winning because investors underreact first (anchoring, disposition effect) and overreact later (herding).
- **When to use:** To choose among two or more assets with comparable risk premia; it adds return but does not protect against bear markets.
- **Where:** p. 45, p. 108, p. 122

### Dual momentum

- **Definition:** Apply relative momentum first to choose the asset, then absolute momentum to decide whether to hold it or the safe asset.
- **Intuition:** Relative momentum captures return in bull markets and absolute momentum sidesteps bear markets.
- **When to use:** Building a concentrated tactical allocation across high-premium equity markets.
- **Where:** p. 124, p. 129

### Variance ratio

- **Definition:** The variance of k-period returns divided by k times the variance of one-period returns.
- **Intuition:** A value above 1 means returns trend (positive autocorrelation) and below 1 means they mean-revert. The regime of a sample decides whether its backtest says anything about the future.
- **When to use:** Checking whether a short backtest window is representative of the long run.
- **Where:** p. 141, p. 143

### Multiple comparisons / backtest overfitting

- **Definition:** Testing many configurations makes it likely that some look significant by chance. At a 5% level, roughly 1 in 20 will be a false positive.
- **Intuition:** The better the backtest after heavy search, the worse the live results tend to be.
- **When to use:** Judging proposed enhancements or parameter choices.
- **Where:** p. 140, p. 141

### Fund separation for risk preference

- **Definition:** Choose the portfolio with the highest Sharpe ratio, then set the risk level by mixing it with bonds or by borrowing to lever it.
- **Intuition:** This is the capital market line, which offers a better reward-to-risk than moving along the efficient frontier.
- **When to use:** Adapting GEM for conservative investors (GEM 70 / bonds 30) or aggressive ones (30% leverage).
- **Where:** p. 137, p. 138

### Disposition effect and underreaction/overreaction

- **Definition:** Investors sell winners early and hold losers. Together with anchoring and conservatism this produces underreaction to news; herding later produces overreaction.
- **Intuition:** Because these biases have psychological and physiological roots, the author expects momentum to persist.
- **When to use:** As the theoretical case for why momentum should survive out of sample.
- **Where:** p. 66, p. 67, p. 68

## Formulas

### Absolute momentum signal

$$
s_t = \mathbb{1}\left[\prod_{j=1}^{12}(1+r_{t-j}) - \prod_{j=1}^{12}(1+r^{f}_{t-j}) > 0\right]
$$

- $s_t$: 1 = hold the risky asset, 0 = hold bonds/T-bills
- $r_{t-j}$: monthly total return of the asset (for GEM, the S&P 500)
- $r^{f}_{t-j}$: monthly T-bill return
- **Use:** Monthly risk-on/risk-off decision.
- **Where:** p. 119, p. 125

### Variance ratio

$$
VR(k)=\frac{\mathrm{Var}(r_k)}{k\,\mathrm{Var}(r_1)}
$$

- $r_k$: k-period return
- $r_1$: one-period return
- $k$: aggregation horizon
- **Use:** Detect trending (VR>1) or mean-reverting (VR<1) regimes.
- **Where:** p. 141

### Sharpe ratio

$$
S=\frac{\bar R - R_f}{\sigma}
$$

- $\bar R$: mean monthly return
- $R_f$: risk-free rate (T-bills)
- $\sigma$: monthly standard deviation of returns
- **Use:** Reward-to-risk; the author says to compute it from monthly means rather than CAGR.
- **Where:** p. 113, p. 202, p. 215

### CAPM / factor regression

$$
R_i-R_f=\alpha_i+\beta_i(R_m-R_f)+\sum_k \gamma_k F_k+\epsilon_i
$$

- $\alpha_i$: abnormal return (intercept)
- $\beta_i$: market sensitivity
- $F_k$: additional factors (size, value, momentum, bond excess return)
- $\gamma_k$: factor loadings
- $\epsilon_i$: residual
- **Use:** Attribution of GEM and parity-momentum returns, with Newey-West t-statistics.
- **Where:** p. 51, p. 134, p. 194

### Value Line price momentum factor

$$
PM=\frac{\text{10-week avg relative performance}}{\text{52-week avg relative price}}
$$

- $PM$: price momentum score
- **Use:** Historical relative strength ranking.
- **Where:** p. 38

### 52-week-high nearness

$$
H_t=\frac{P_t}{\max_{\tau\in[t-52w,t]}P_\tau}
$$

- $P_t$: current price
- $H_t$: nearness to 52-week high
- **Use:** Stock momentum enhancement (George and Hwang 2004).
- **Where:** p. 150

### Shiller CAPE

$$
CAPE=\frac{P}{\frac{1}{10}\sum_{y=1}^{10}E^{real}_{t-y}}
$$

- $P$: S&P 500 price
- $E^{real}$: inflation-adjusted annual earnings
- **Use:** Valuation timing, which the author rejects as a substitute for momentum timing.
- **Where:** p. 147

## Strategies

### Global Equities Momentum (GEM)

- **Edge:** Relative momentum between US and non-US equities captures leadership. An absolute-momentum filter on the S&P 500 exits equities in sustained bear markets (2000-02, 2008).
- **Signals:** At each month-end, compute 12-month total returns of the S&P 500, MSCI ACWI ex-US (MSCI World ex-US before 1988) and T-bills. If the S&P 500 beats ACWI ex-US, the candidate is the S&P 500, otherwise ACWI ex-US. If the S&P 500's 12-month return beats T-bills, hold the candidate; else hold the Barclays US Aggregate Bond index.
- **Parameters:** 12-month look-back (about 252 trading days with ETFs, using total-return charts); monthly rebalance; 100% in one asset. Suggested ETFs are Vanguard S&P 500, FTSE All-World ex-US and Total Bond (average expense ratio of about 10 bp). Trades are infrequent, roughly 0.83 equity switches per year for the absolute leg.
- **Limitations:** Lags in V-shaped rebounds (1975, late 2002, early 2009) and was hurt when T-bills yielded up to 20% in the early 1980s. Does not react to short crashes such as October 1987 and never exits at exact tops. Backtest results exclude costs, taxes and fees. Concentration risk and periods of underperformance can tempt investors to abandon it.
- **Where:** p. 122, p. 124, p. 125, p. 127, p. 136, p. 146

### Absolute momentum on S&P 500 (trend filter)

- **Edge:** Time-series momentum in equity returns avoids most bear-market losses.
- **Signals:** Hold the S&P 500 if its 12-month excess return over T-bills is positive; otherwise hold aggregate bonds until the excess return turns positive again.
- **Parameters:** 12-month look-back, monthly. Over 1974-2013 it was in stocks 70% of the time with 31 trades in 40 years. A 10-month moving average gave similar results with 49 trades.
- **Limitations:** Whipsaws in sharp corrections and gives back some gains at tops. The moving-average lengths popular in the literature (10-month/200-day) may themselves be data-mined.
- **Where:** p. 119, p. 121, p. 146

### Absolute momentum overlay on 60/40 and equal-weight parity

- **Edge:** Cuts drawdowns and equity-correlation risk while keeping returns at market level.
- **Signals:** Apply the 12-month excess-return-over-T-bills rule to each asset. Assets with a positive signal are held; those with a negative signal go to T-bills. Parity portfolio: equal 20% each in MSCI US, long Treasuries, credit bonds, REITs and gold.
- **Parameters:** Formation period tested from 2 to 18 months, with the best results clustered at 12; one-month holding; 20 bp cost per switch in the per-asset tests. An optional leveraged parity version uses 1.85:1 leverage, borrowing at fed funds + 25 bp.
- **Limitations:** No costs were deducted for monthly rebalancing of the portfolios. Leverage adds fat-tail, liquidity and counterparty risk. Bond-heavy mixes are exposed to rising rates.
- **Where:** p. 172, p. 173, p. 182, p. 185, p. 192, p. 204

### Generic relative stock momentum

- **Edge:** Past 6-12-month winners have beaten losers by about 1% per month (Jegadeesh and Titman).
- **Signals:** Rank stocks by return over the past 6-12 months, often skipping the most recent month; buy the top 10-30%.
- **Parameters:** Hold 1-3 months, then rebalance.
- **Limitations:** Costs are high (AQR estimates about 70 bp a year), and the strategy does not reduce drawdowns.
- **Where:** p. 45, p. 47, p. 119

### Global Balanced Momentum (GBM)

- **Edge:** Uses dual momentum to choose the fixed-income sleeve of a 70% GEM / 30% bond portfolio.
- **Signals:** The 30% sleeve rotates by dual momentum among several bond indexes (including Barclays US Long Treasury); the exact list is lost in the OCR.
- **Parameters:** 70/30 split; 12-month look-back; monthly.
- **Limitations:** Proprietary, so the rules are not fully disclosed; the author reports more than 150 bp a year over 70/30 GEM in backtest.
- **Where:** p. 153, p. 154

### Dual Momentum Sector Rotation (DMSR)

- **Edge:** Industry momentum drives most stock momentum at lower cost. The rotation can move into defensive sectors ahead of market tops.
- **Signals:** Rank the 11 Morningstar US sectors by relative strength and hold an equal-weighted basket of the leaders, with an absolute momentum filter to bonds.
- **Parameters:** The number of sectors held and the exact rules are not legible; backtest period 1993-2013.
- **Limitations:** Proprietary and only partly specified; short backtest history.
- **Where:** p. 155, p. 156

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 17.43% | GEM average annual return | 1974-2013, index data, excluding costs | backtest | p. 127 |
| 12.64% | GEM annual standard deviation | 1974-2013 | backtest | p. 127 |
| 0.87 | GEM Sharpe ratio | 1974-2013 | backtest | p. 127 |
| 22.7% | GEM maximum drawdown | 1974-2013, month-end | backtest | p. 127 |
| 556 | Annual return added by relative momentum over ACWI (bp) | S&P 500 vs ACWI ex-US, 1974-2013 | backtest | p. 122 |
| 381 | Annual return added by absolute momentum over ACWI (bp) | 1974-2013; also cut maximum drawdown by more than 60% | backtest | p. 122 |
| 0.69 | Correlation of monthly returns, relative vs absolute momentum | ACWI components, 1974-2013 | backtest | p. 123 |
| 17.0 | GEM average annual return without emerging markets | MSCI World ex-US variant; Sharpe 0.84, max DD -22.72 | backtest | p. 202 |
| -0.61 | GEM return skewness | vs ACWI -1.05, full sample | backtest | p. 202 |
| 0.83 | Trades per year, 12-month absolute momentum on S&P 500 | 1974-2013; vs 1.2 for a 10-month moving average | backtest | p. 146 |
| -0.17 | US/non-US monthly equity correlation in bull markets | returns one standard deviation above average; 0.76 when one below | backtest | p. 118 |
| 0.4% | Monthly spread, top vs bottom third by price momentum | US equities from 1801, Geczy and Samonov, t-stat 5.7 | backtest | p. 46 |
| 13.6% | Long-only momentum average annual excess return | 86 years, Israel and Moskowitz; Sharpe 0.62 vs value 0.47, size 0.44 | backtest | p. 106 |
| 70 basis points | Estimated annual trading cost of the AQR US momentum index | AQR estimate | projection | p. 47 |
| 0.92 | Monthly correlation of 60/40 with S&P 500 | 1974-2012; falls to 0.67 with absolute momentum | backtest | p. 181, p. 182 |
| 0.33 | Lowest switches per year (REITs) under absolute momentum | up to 1.08 for high yield; 20 bp cost per switch | backtest | p. 172 |
| 3.82 | Annualized alpha (%), six-factor model, parity with momentum | 1974-2012, Newey-West t = 4.10 | backtest | p. 194 |
| 1.8% | CTA excess return over T-bills per year | 930 CTAs, 1994-2012, not significant | backtest | p. 82 |
| 10.3% | Annual outperformance of new smart beta indexes in the 5 years before launch | versus trailing by 1.0% in the 5 years after (Dickson et al. 2012) | live | p. 102 |
| 0.43% | Monthly outperformance of fresh vs stale winners | US stocks 1926-2006, Chen, Kadan, Kose | backtest | p. 152 |

## Limitations

- All GEM and Appendix B results are hypothetical index backtests. They exclude management fees, transaction costs, taxes and expenses, and the indexes themselves are not investable. (p. 168, p. 204)
- GEM underperforms in sharp rebounds after bear markets and when T-bill yields are very high (early 1980s). It does not catch short crashes. (p. 120, p. 127)
- Maximum drawdowns are measured on month-end values; daily measurement would show larger drawdowns. (p. 115, p. 202)
- Using the S&P 500 as the absolute-momentum signal for all equities assumes US market leadership continues. (p. 122)
- The sector rotation and balanced models are proprietary and their rules are not fully disclosed, so they cannot be replicated. (p. 153, p. 155)
- The choice of a 12-month look-back draws on the same literature that motivates the strategy, so it is not a fully independent out-of-sample choice. The author himself warns that the 10-month moving-average length may be data-mined. (p. 146, p. 173)

## Quotes

> "The premier market anomaly is momentum." (p. 46)

> "The better the backtested results, the worse the subsequent real-time results." (p. 140)

## Glossary

- **Absolute momentum**: Persistence of an asset's performance judged against its own history and T-bills; also called time-series momentum.
- **Relative momentum**: Using an asset's past performance compared with other assets to predict its future performance.
- **Dual momentum**: Relative and absolute momentum used together.
- **Look-back (formation) period**: The number of prior months used to measure performance for the signal.
- **ACWI ex-US**: MSCI All Country World index excluding the US, covering developed and emerging markets.
- **Variance ratio**: The variance of multi-period returns relative to k times the variance of single-period returns; indicates trending or mean reversion.
- **Ergodicity**: The property that any large sample represents the whole process; the author argues financial markets lack it.
- **False discovery rate**: A multiple-testing correction that estimates the expected share of false positives.
- **Roll yield**: Return from rolling futures into later-dated contracts.
- **Risk parity**: Weighting assets so each contributes equal volatility, often with leverage.
- **Disposition effect**: Selling winners too early and holding losers too long.
