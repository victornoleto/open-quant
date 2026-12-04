---
id: book-quantitative-momentum-wesley-gray-jack-vogel-2016
title: "Quantitative Momentum: A Practitioner's Guide to Building a Momentum-Based Stock Selection System"
authors: "Wesley R. Gray, Jack R. Vogel"
year: "2016"
topics: ["momentum", "factor-investing", "behavioral-finance", "portfolio-construction", "backtesting", "trend-following", "risk-management", "new:seasonality"]
source: {"pdf": "quantitative-momentum-wesley-gray-jack-vogel-2016.pdf", "sha256": "c7d39ac401f14b229c5b5064fb1d9690b49d32d6da22d54b5cbe2ef6ef43d298", "pages": 206}
distilled: {"date": "2026-12-04", "input_sha256": "1adee583fb28f57c653b16a1aeafac8221811ca785008344771db8bca396d32c", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 6, "cost_usd": 1.6164, "input_tokens": 196060, "output_tokens": 56420, "seconds": 366.605}
alerts: ["number '1.31 percent per month' (Winner-minus-loser spread, J=12/K=3) does not appear in the input"]
---

# Quantitative Momentum: A Practitioner's Guide to Building a Momentum-Based Stock Selection System

Wesley R. Gray, Jack R. Vogel, 2016

## TL;DR

- Intermediate-term cross-sectional momentum (12-month total return skipping the most recent month) is the robust form. Over 1927-2014 the value-weighted top decile compounded at 16.86% versus -1.48% for the bottom decile and 9.95% for the S&P 500, gross of costs. Look-backs of one month and of three to five years show reversal instead. (p. 99, p. 101, p. 104)
- How a stock became a winner matters. Splitting top-decile winners by frog-in-the-pan / information discreteness (the share of positive days minus the share of negative days) shows smooth winners beating jumpy, lottery-like winners by more than 4% a year in a quarterly-rebalanced mid/large-cap backtest. (p. 118, p. 119, p. 121, p. 122)
- Concentrated, frequently rebalanced portfolios capture the premium best. CAGR rises as the number of stocks falls and as the holding period shortens, so portfolios of about 50 stocks rebalanced quarterly are a practical compromise with trading costs. (p. 107, p. 108, p. 109)
- Momentum is seasonal. It is strongest in quarter-end months, especially December, and negative in January, plausibly because of window dressing and tax-loss selling. Rebalancing at the end of Feb/May/Aug/Nov adds a small edge. (p. 130, p. 132, p. 135)
- Momentum persists because it is costly to arbitrage, not because it is easy. Career risk and tracking error are the binding limits: momentum lagged passive indexes over 2008-2014, and the quantitative strategy's drawdowns reached -76.97% (1929-32) and -68.14% (2000-03). (p. 75, p. 76, p. 152, p. 159)
- The authors' recommended use is not pure momentum. They pair it with high-quality value (roughly 50/50), which shortens multiyear relative underperformance, and can add a 12-month moving-average trend overlay on the S&P 500 that cut max drawdown from -60.16% to -26.18% at a cost of about 1.5% CAGR. (p. 162, p. 163, p. 167, p. 168)

## Key concepts

### Sustainable active investing framework

- **Definition:** For an active strategy to keep working, two things must hold. Behavioral bias must create mispricing, and frictions (above all delegated managers' career risk) must make arbitrage costly for most capital. The investor running it must also be a sustainable holder.
- **Intuition:** Poker analogy: find the worst players (biased investors), work out why the best players (large institutions) cannot exploit them, then play where exploitation is cheap for you and expensive for them.
- **When to use:** To screen any anomaly before backtesting it. Ask why the security is mispriced, and why smart money is not already arbitraging it away.
- **Where:** p. 39, p. 40, p. 45, p. 54

### Time-series vs cross-sectional momentum

- **Definition:** Time-series (absolute) momentum looks at an asset's own past return, e.g. buy if the 12-month return is positive. Cross-sectional (relative strength) momentum ranks assets against each other and buys the relative winners.
- **Intuition:** If Apple rose from $25 to $100 and Google from $25 to $50, time-series momentum buys both. Cross-sectional momentum buys Apple and shorts Google.
- **When to use:** The book uses cross-sectional momentum to select stocks, and time-series rules only as a portfolio-level risk overlay.
- **Where:** p. 28, p. 29, p. 190

### Generic momentum (12-2)

- **Definition:** Cumulative total return, dividends included, over the past 12 months excluding the most recent month.
- **Intuition:** The skipped month avoids the one-month reversal effect.
- **When to use:** First screen for the momentum universe.
- **Where:** p. 104, p. 106, p. 138

### Frog-in-the-pan / information discreteness (FIP/ID)

- **Definition:** A path-quality measure for winners: the sign of the past return times (% negative days minus % positive days) over the past year. Lower (more negative) values mean information arrived continuously.
- **Intuition:** Investors with limited attention underreact to many small, gradual gains, while sudden spikes get attention and are priced about fairly. Smooth winners also tend to avoid lottery-like stocks.
- **When to use:** Second screen within the top momentum decile: keep the smoothest half.
- **Where:** p. 118, p. 119, p. 138, p. 139

### Lottery stocks / MAX

- **Definition:** MAX is the largest daily return in the previous month. Stocks with high MAX are overpriced because investors overweight low-probability large payoffs.
- **Intuition:** Long low-MAX, short high-MAX earned about 1.03% a month raw in the published study. The low-beta anomaly is concentrated in lottery-type stocks.
- **When to use:** To explain why winners with jumpy paths underperform, and as an alternative quality filter.
- **Where:** p. 114, p. 115, p. 116, p. 117

### Momentum seasonality / smart rebalancing

- **Definition:** Momentum spreads are highest in quarter-end months (December most of all) and negative in January. Smart rebalancing trades just before quarter-end months.
- **Intuition:** Window-dressing managers buy winners before reporting dates, and tax-loss sellers dump losers in December, which then reverses in January.
- **When to use:** To set the calendar for quarterly rebalancing.
- **Where:** p. 130, p. 132, p. 134, p. 135

### Overlapping portfolios

- **Definition:** With a K-month hold, 1/K of capital is formed each month and each tranche is held K months. The portfolio return is the average across live tranches.
- **Intuition:** Reduces dependence on the particular rebalance date, but also dampens seasonal timing effects.
- **When to use:** Default in academic tests with holds longer than one month. The smart-rebalance tests drop it in favor of non-overlapping portfolios.
- **Where:** p. 106, p. 134

### Limits to arbitrage

- **Definition:** Fundamental risk, noise-trader risk, implementation costs (e.g., short borrow) and, most important, career risk / tracking error. Together these stop smart money from correcting mispricing.
- **Intuition:** A pension manager prefers a strategy that beats by 1% a year with small tracking error over one that beats by 5% a year but trails for five years, because the second could get them fired.
- **When to use:** To judge whether a premium is likely to persist.
- **Where:** p. 36, p. 42, p. 43, p. 44

### Underreaction vs overreaction

- **Definition:** Value is linked to overreaction to bad news (extrapolating poor growth). Momentum is linked to underreaction to good news, through conservatism and limited attention.
- **Intuition:** In the Barberis-Shleifer-Vishny model, isolated good news is underweighted, while a long streak of good news is extrapolated.
- **When to use:** To explain why value and momentum are imperfectly correlated and work well together.
- **Where:** p. 72, p. 73, p. 74, p. 159

### Survivability

- **Definition:** How well an investor can stick with a strategy through its relative underperformance. The book measures it with rolling 5-year CAGR spreads against the benchmark.
- **Intuition:** Combining value and momentum barely raises the Sharpe ratio, but it shortens painful lagging stretches.
- **When to use:** To compare portfolio blends beyond Sharpe ratios.
- **Where:** p. 88, p. 89, p. 163, p. 164

## Formulas

### Generic momentum (cumulative return)

$$
MOM = \prod_{t=1}^{T}(1+r_t) - 1
$$

- $r_t$: monthly net total return in month t
- $T$: number of months in the look-back (11 months when the 12-month window skips the latest month)
- $1+r_t$: monthly gross return
- **Use:** Rank stocks on intermediate-term momentum.
- **Where:** p. 98, p. 106

### Frog-in-the-pan / information discreteness

$$
FIP = \mathrm{sign}(R_{past}) \times \left[\%neg - \%pos\right]
$$

- $R_{past}$: past 12-month return (skipping the latest month)
- $\%neg$: fraction of trading days with negative returns over the past 252 days
- $\%pos$: fraction of trading days with positive returns over the same window
- **Use:** Path-quality score. Lower values mean a smoother, more continuous winner, which is preferred.
- **Where:** p. 119, p. 138

### Standardized unexpected earnings

$$
SUE = \frac{EPS_q - EPS_{q-4}}{\sigma(\Delta EPS)_{8}}
$$

- $EPS_q - EPS_{q-4}$: latest year-over-year change in earnings per share
- $\sigma(\Delta EPS)_{8}$: standard deviation of earnings changes over the last eight announcements
- **Use:** Earnings-momentum signal compared with price momentum in Appendix A.
- **Where:** p. 174

### 52-week-high ratio

$$
H_t = \frac{P_{t-1}}{\max_{s \in [t-13, t-1]} P_s}
$$

- $P_{t-1}$: price one month ago
- $\max P_s$: highest price over the prior year
- **Use:** Ranks stocks by how close they trade to their 52-week high (George-Hwang).
- **Where:** p. 181

### Trend overlay rule

$$
\text{Hold portfolio if } P^{SPTR}_t - MA_{12}(P^{SPTR})_t > 0, \text{ else T-bills}
$$

- $P^{SPTR}_t$: month-end level of the S&P 500 total return index
- $MA_{12}$: average of the last 12 monthly index levels
- **Use:** Portfolio-level drawdown control for the value+momentum combination.
- **Where:** p. 167

### Sharpe ratio (monthly, annualized)

$$
Sharpe = \frac{\bar r_m - r_f}{\sigma_m}\sqrt{12}
$$

- $\bar r_m$: mean monthly return
- $r_f$: monthly risk-free rate
- $\sigma_m$: standard deviation of monthly returns
- **Use:** Performance statistic used in all tables.
- **Where:** p. 193

### Sortino ratio

$$
Sortino = \frac{\bar r_m - MAR/12}{DD_m}\sqrt{12}
$$

- $MAR$: minimum acceptable annual return (5% in the tables)
- $DD_m$: sample standard deviation of negative monthly returns
- $\bar r_m$: mean monthly return
- **Use:** Downside-risk-adjusted performance statistic.
- **Where:** p. 193

### Annualized volatility

$$
\sigma_{ann} = \sigma_m \sqrt{12}
$$

- $\sigma_m$: sample standard deviation of monthly returns
- **Use:** Volatility statistic in the tables.
- **Where:** p. 193

## Strategies

### Quantitative Momentum (Alpha Architect)

- **Edge:** Exploits underreaction to gradual good news and avoids overpriced lottery-like winners. Rebalancing is timed around window-dressing and tax-loss flows. The edge persists because of high tracking error and career risk.
- **Signals:** (1) Universe: US NYSE/AMEX/NASDAQ common stocks above the NYSE 40th-percentile market cap. (2) Rank on 12-month total return skipping the latest month and keep the top decile. (3) Within it, keep the half with the lowest FIP (smoothest path over 252 days).
- **Parameters:** Example: 1,000 stocks, top 100 by momentum, best 50 by FIP. Rebalance quarterly at the close of February, May, August and November and hold three months, non-overlapping. About 50 names (the backtest averaged 43.9). The book's step 5 suggests equal weight, but the Ch. 8 backtest is value-weighted. Assumed costs: 1% management fee plus 0.20% per rebalance (1.80% a year). Backtest 1927-2014: 15.80% CAGR net versus 9.92% for the S&P 500, Sharpe 0.60.
- **Limitations:** Drawdowns are deep and market-correlated: -76.97% in 1929-32, -68.14% in 2000-03, -62.12% in 2008-09. It lost money in 2000-2009 (-3.58% a year, value-weighted) and lagged after 2008. Four-factor alpha is only 0.85%, so the strategy is largely generic momentum with beta of about 1.17. Capacity is limited (an estimate of roughly $5B for momentum generally). Costs vary by investor, and the cost assumption is a baseline only.
- **Where:** p. 138, p. 139, p. 140, p. 141, p. 144, p. 145, p. 152, p. 157

### Value + Momentum combination

- **Edge:** Value (overreaction) and momentum (underreaction) have low correlation, so each covers the other's long lagging stretches: value in the 1990s bubble, momentum after 2008.
- **Signals:** Quantitative Momentum leg (about 40 names) plus Quantitative Value leg (cheap, high-quality stocks, about 40 names).
- **Parameters:** 50/50 split reset annually on January 1 (volatility weighting is suggested as an option). Both legs equal-weighted and rebalanced quarterly. US mid/large caps, 1974-2014, net of 2% a year: 18.10% CAGR, Sharpe 0.66, max drawdown -60.16%, versus 11.16% for the S&P 500. In Ch. 4 the generic version is 50/50 rebalanced monthly; the global equal-weighted version (US/UK/Europe/Japan, 1982-2014) gave 13.29% CAGR.
- **Limitations:** Risk-adjusted gains over value alone are marginal. Five-year underperformance stretches remain, and a long-only drawdown of about 60% is still possible.
- **Where:** p. 88, p. 89, p. 162, p. 163, p. 164

### Combination with trend-following overlay

- **Edge:** Exits equities in prolonged bear markets, cutting tail risk.
- **Signals:** Monthly: if the S&P 500 TR index is above its 12-month simple moving average, hold the value+momentum combination; otherwise hold T-bills. Appendix alternative (TSMOM): hold the momentum portfolio only if the S&P 500 12-month return exceeds the risk-free rate.
- **Parameters:** 12 monthly observations, checked monthly. 1974-2014 net: 16.57% CAGR, max drawdown -26.18%, profitable months 70.93%.
- **Limitations:** Costs about 1.5% a year of CAGR. Tracking error rises and five-year relative underperformance becomes more frequent, which makes the strategy harder to hold. Sharpe ratio is not improved.
- **Where:** p. 167, p. 168, p. 169, p. 190, p. 191

### Core-satellite

- **Edge:** Keeps some active premium while capping benchmark deviation, for investors who are sensitive to career or tracking error.
- **Signals:** 80% S&P 500 index, 20% value+momentum combination.
- **Parameters:** 1974-2014 net: 12.66% CAGR, Sharpe 0.52, max drawdown -51.86%.
- **Limitations:** Much lower long-term compounding, and drawdowns similar to the market's.
- **Where:** p. 170, p. 172

### Stop-loss on momentum holdings (Han-Zhou-Zhu)

- **Edge:** Truncates momentum crash losses.
- **Signals:** Check positions daily. If a long position falls X% within the month, move it to cash until month-end (shorts are covered when they rise X%).
- **Parameters:** X = 10% or 5%. Long-only replication 1927-2013 (top decile, equal-weighted, monthly): generic 19.34% CAGR / -71.73% max drawdown; 10% stop 15.47% / -64.02%; 5% stop 15.29% / -48.11%.
- **Limitations:** Results are highly sensitive to the threshold. Daily monitoring adds trading costs. The long-only benefit is small, and the bigger gains come in long/short versions.
- **Where:** p. 188, p. 189, p. 190

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 16.86% | CAGR, top decile on 12-2 momentum (value-weighted) | US stocks, Ken French data, 1927-2014, gross | backtest | p. 104 |
| -1.48% | CAGR, bottom momentum decile | US stocks, 1927-2014, gross | backtest | p. 104 |
| 13.46% | CAGR, prior-month losers (short-term reversal) | US value-weighted deciles, 1927-2014, versus 3.21% for prior-month winners | backtest | p. 100 |
| 1.31 percent per month | Winner-minus-loser spread, J=12/K=3 | Jegadeesh-Titman (1993) academic long/short study | backtest | p. 103 |
| 17.02% | CAGR, 50 stocks, 1-month hold | 500 largest US stocks, value-weighted, 1927-2014, gross; universe 9.77% | backtest | p. 107 |
| 15.15% | CAGR, 50 stocks, quarterly hold | 500 largest US stocks, 1927-2014, gross | backtest | p. 107, p. 108 |
| 21 percent | Name overlap between top momentum decile and top growth (low B/M) decile | US mid/large caps, 1963-2013 | backtest | p. 67 |
| 17.14% | CAGR, high-quality (smooth FIP) half of top momentum decile | US mid/large, value-weighted, quarterly overlapping, 1927-2014, gross; low quality 13.02%, generic 15.56% | backtest | p. 122 |
| 10.78% | 3-factor alpha spread, continuous minus discrete information momentum (6-month hold) | Da, Gurun, Warachka study, 1927-2007 | backtest | p. 119 |
| 1.18 | 4-factor alpha (% per month), long low-MAX / short high-MAX | Bali, Cakici, Whitelaw published study, value-weighted deciles | backtest | p. 115 |
| 2.76% | Average December momentum spread (high minus low) | US mid/large, value-weighted, 1927-2014; January spread -1.72% | backtest | p. 132 |
| 15.97% | CAGR, smart rebalance (Feb/May/Aug/Nov) generic momentum | US mid/large, Mar 1927-Dec 2014, gross; dumb timing 15.06%, overlapping 15.49% | backtest | p. 135 |
| 15.80% | CAGR, Quantitative Momentum net of 1.80% costs | US mid/large, value-weighted, Mar 1927-Dec 2014; generic net 13.45%, S&P 500 9.92% | backtest | p. 144 |
| -76.97% | Worst drawdown, Quantitative Momentum | Jan 1929-May 1932 (S&P 500 -80.67%) | backtest | p. 144, p. 152 |
| -68.14% | Drawdown, Quantitative Momentum | Feb 2000-Feb 2003 (S&P 500 -35.14%) | backtest | p. 152 |
| -3.58% | CAGR 2000-2009, Quantitative Momentum net | Decade table; S&P 500 -0.68% | backtest | p. 145 |
| 0.85% | Annual four-factor alpha, Quantitative Momentum | Full sample; CAPM alpha 6.30%, three-factor 7.44%; MOM loading 0.55 | backtest | p. 157 |
| 18.10% | CAGR, Quant Value + Quant Momentum combination net of 2% | US mid/large, equal-weighted, 1974-2014; S&P 500 11.16% | backtest | p. 163 |
| -26.18% | Max drawdown, combination with 12-month MA trend overlay | 1974-2014 net; versus -60.16% without overlay | backtest | p. 168 |
| 12.66% | CAGR, 80/20 core-satellite | 1974-2014 net | backtest | p. 172 |
| -17.65% | CAGR, momentum decile 2008-2009 | Ken French value-weighted data; S&P 500 -10.36% | backtest | p. 76 |
| 5.82% | CAGR, long-only Japan momentum | AQR data, 1982-2014; MSCI Japan 3.81% | backtest | p. 82 |
| 13.29% | CAGR, global 50/50 value-momentum | US/UK/Europe/Japan equal weight, long-only, 1982-2014 | backtest | p. 89 |
| 25.28% | CAGR, absolute-strength long/short momentum | US mid/large, equal-weighted, 1965-2014, gross; relative strength 17.97% | backtest | p. 186 |
| 14.15 percent | CAGR, top decile 52-week-high, 3-month hold | US mid/large, 1974-2014, gross; price momentum 17.10% | backtest | p. 183 |
| 0.50 percent | Illustrative all-in cost per rebalance | Reduces 50-stock quarterly CAGR from 15.15% to 13.15% | argument | p. 108 |
| 18% | Annual return of CGM Focus Fund vs typical shareholder losing 11% annually | Live fund record over the 10 years to Nov 30 (WSJ); illustrates performance chasing | live | p. 43 |

## Limitations

- Nearly all results are in-sample US backtests on CRSP/Ken French data, many of them gross of costs. Only Ch. 8-9 deduct assumed fees (1.80-2.00% a year), and the authors admit costs can differ by an order of magnitude across investors. (p. 141, p. 142)
- Momentum can fail badly for long periods: it lost over 2000-2009, lagged passive indexes over 2008-2014, and suffered market-correlated drawdowns of 60-77%. (p. 76, p. 145, p. 152)
- Most of Quantitative Momentum's alpha disappears once the momentum factor is controlled for (four-factor alpha 0.85%). The improvement over generic momentum is modest. (p. 157)
- Scalability is limited. One estimate puts momentum capacity at roughly $5 billion, and large inflows could erase net returns. (p. 108, p. 141)
- The seasonality gain from smart rebalancing is marginal for value-weighted portfolios (about 0.9% CAGR between best and worst timing). (p. 135)
- Alternative concepts (52-week high, stop-losses) are fragile to parameters, such as holding period or stop threshold, which raises data-mining concerns. (p. 182, p. 189)
- Some text and tables are internally inconsistent: the Figure 5.3 description contradicts Table 5.4, the factor-diversification statements conflict, step 5 calls for equal weight while the tests are value-weighted, and the 5% stop is mislabeled. (p. 104, p. 140, p. 157, p. 191)
- The authors run Alpha Architect, a manager of these strategies, so they have a commercial interest. (p. 15)
- The mean-variance frontier analysis uses in-sample historical means and covariances. (p. 84)

## Quotes

> "Markets can remain irrational longer than you can remain solvent." (p. 36)

> "Investors attempting to exploit return momentum should focus their efforts on quarter-ending months . . ." (p. 132)

## Glossary

- **Relative strength**: Practitioner term for cross-sectional momentum: ranking stocks by past return against their peers.
- **Disposition effect**: Tendency to sell winners too early and hold losers too long. It contributes to underreaction.
- **Window dressing**: Managers buying recent winners and selling losers just before reporting dates so their holdings look better.
- **Tax-loss selling**: Selling losers at year-end to realize tax losses. It is linked to weak December and strong January returns for losers.
- **Career risk**: The risk that a manager is fired for underperforming a benchmark. It is the main limit to arbitrage.
- **Closet indexer**: An active fund that behaves like the index: more than 100 holdings, cap weights, infrequent rebalancing.
- **Diworsification**: Over-diversifying until an active strategy converges to index returns.
- **CAR3**: Three-day cumulative market-adjusted return around an earnings announcement.
- **Absolute strength**: Momentum winners and losers defined by fixed historical percentile cutoffs of the return distribution rather than current-month ranks.
- **TSMOM**: Time-series momentum: hold an asset only when its own past return exceeds the risk-free rate.
- **Noise trader**: An investor trading on non-fundamental signals, whose unpredictable demand deters arbitrageurs.
- **Overlapping portfolio**: Portfolio made of monthly-formed tranches, each held K months.
