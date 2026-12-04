---
id: book-the-evaluation-and-optimization-of-trading-strategies-robert-pardo-2008
title: "The Evaluation and Optimization of Trading Strategies, Second Edition"
authors: "Robert Pardo"
year: "2008"
topics: ["backtesting", "backtest-overfitting", "optimization", "systematic-trading", "risk-management", "position-sizing", "new:walk-forward-analysis", "trading-psychology"]
source: {"pdf": "the-evaluation-and-optimization-of-trading-strategies-robert-pardo-2008.pdf", "sha256": "12d666b69279fd0e67ad845a333cc0886440bfaaac3b3526eb96e5e009748d3e", "pages": 367}
distilled: {"date": "2026-12-04", "input_sha256": "758a86cc3c0d97ed4e29356a0591c21acbab03d64c95472330bbe47f3ec9337f", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 11, "cost_usd": 2.9572, "input_tokens": 362007, "output_tokens": 108215, "seconds": 714.854}
alerts: ["number '16 CTAs out of 375' (CTAs with five-year annualized compound return of 25 percent or better) does not appear in the input", "number '$30,129,600' (Perfect Profit summed over five time degrees) does not appear in the input", "number '19.9%' (Average per-window WFE (SD 177.6%)) does not appear in the input"]
---

# The Evaluation and Optimization of Trading Strategies, Second Edition

Robert Pardo, 2008

## TL;DR

- Treat optimization as legitimate and overfitting as optimization done badly. The usual causes are too few remaining degrees of freedom, too small a data or trade sample, too many optimizable parameters, scan steps that are too fine, and dependence on one big win. Walk-Forward Analysis is the cure the author recommends. (p. 246, p. 324, p. 325, p. 329, p. 330, p. 331)
- Walk-Forward Analysis (WFA): optimize on a window, trade the chosen parameter set on the next unseen window, roll forward, and judge the strategy only on the stitched-together out-of-sample results. Walk-Forward Efficiency (annualized OOS profit divided by annualized IS profit) should be above about 50-60%. A WFE near 25% points to overfitting. (p. 270, p. 271, p. 272, p. 284)
- Choose a robust parameter region rather than the best single point. A sound optimization profile has at least ~20% of parameter sets profitable, a smooth surface where the top set has profitable neighbours, and a small dispersion of results. Isolated spikes are probably chance. (p. 261, p. 262, p. 263, p. 266, p. 268)
- Do not rank parameter sets by net profit. Use risk-aware, sample-penalised objective functions such as Pessimistic Return on Margin (PROM), especially the variants that remove the biggest win or biggest winning run, combined with floors and ceilings on profit, drawdown and trade count. (p. 235, p. 238, p. 239, p. 241, p. 242)
- Size required capital from maximum drawdown with a safety multiple (2x or 3x MDD plus margin). Fix a strategy stop-loss before trading starts. In live trading, compare each trade-profile statistic with its evaluation-profile value and look for an explanation when it falls outside 50%-150%. (p. 304, p. 339, p. 341, p. 350)
- Make simulations realistic: round to valid ticks, avoid ambiguous fills when two orders could execute in the same bar, require penetration before counting a limit-order fill, charge conservative slippage, use back-adjusted continuous futures, and treat locked-limit days as untradable. (p. 142, p. 144, p. 146, p. 150, p. 151, p. 158)

## Key concepts

### Walk-Forward Analysis (WFA)

- **Definition:** A rolling optimization. Parameters are optimized on an in-sample window, the top set by objective function is traded on the following out-of-sample window, both windows are moved forward by a step, and the process repeats over a long history. Only the concatenated OOS results are evaluated.
- **Intuition:** It mimics how an optimizable strategy is actually run live: periodic reoptimization followed by trading on data the optimizer never saw. That separates a repeatable edge from curve-fit.
- **When to use:** As the final go/no-go stage before live trading. Also to choose the optimization window length and the reoptimization frequency, and to get realistic risk and return estimates for capitalization.
- **Where:** p. 270, p. 271, p. 275, p. 284, p. 287

### Walk-Forward Efficiency (WFE)

- **Definition:** Annualized out-of-sample profit divided by annualized in-sample profit.
- **Intuition:** It measures how much of the optimized performance survives on unseen data, which is a test of the optimization procedure itself.
- **When to use:** To judge a WFA run and to detect overfitting. Robust strategies reportedly show WFE above 50-60%; around 25% suggests an unsound or overfit strategy. Live WFE should stay close to the WFA value.
- **Where:** p. 271, p. 272, p. 324

### Theory of Relevant Data

- **Definition:** The look-back window should be as long as statistical requirements, current market conditions and the strategy's nature allow. Statistical rigor in WFA comes mainly from the total walk-forward length, not from the length of each optimization window.
- **Intuition:** Short windows adapt parameters to current conditions. Concatenating many OOS windows over 10-20 years still provides an adequate sample.
- **When to use:** When setting optimization and OOS window sizes.
- **Where:** p. 276, p. 277

### Optimization profile robustness

- **Definition:** The strategy is judged on the full set of simulations from an optimization: the share of profitable sets, the distribution of results (mean, standard deviation, max-min range) and the shape of the surface (smooth versus spiky).
- **Intuition:** A real edge produces broad plateaus of profitable parameters. Chance produces isolated peaks.
- **When to use:** After each optimization and before choosing parameters. Reject the run if fewer than about 5% of sets are profitable; aim for at least 20%.
- **Where:** p. 260, p. 261, p. 262, p. 263, p. 264, p. 266

### Degrees of freedom budget

- **Definition:** Each data point is one degree of freedom. Each rule, and each data point an indicator needs, uses one up. At least 90% should remain after rules, indicators and start-up overhead are counted.
- **Intuition:** Long indicators and many rules on a short sample leave too little independent data to support any conclusion.
- **When to use:** When sizing test windows and choosing indicator lengths and parameter counts.
- **Where:** p. 163, p. 325, p. 326, p. 327

### Perfect Profit and Model Efficiency

- **Definition:** Perfect Profit is the hindsight total from buying every bottom and selling every top, i.e. the sum of absolute swing sizes. Model Efficiency is net profit divided by Perfect Profit.
- **Intuition:** It normalizes strategy profit by how much opportunity the market offered, so markets and years can be compared.
- **When to use:** To compare strategies across markets and periods, and to judge stability: a stable ME from year to year suggests robustness. The author regards ME of 5% or more as very good.
- **Where:** p. 54, p. 237, p. 307

### Pessimistic Return on Margin (PROM)

- **Definition:** An annualized return on margin computed after cutting the number of wins by the square root of wins and raising the number of losses by the square root of losses. Stricter variants remove the largest win or the largest winning run first.
- **Intuition:** It applies a standard-error haircut that hits small trade samples hardest, which favours robust, well-sampled parameter sets.
- **When to use:** As the main objective function for ranking parameter sets in optimization and WFA.
- **Where:** p. 238, p. 239, p. 240, p. 241

### CECPP

- **Definition:** The correlation between a strategy's equity curve and the cumulative Perfect Profit curve, ranging from -1 to +1.
- **Intuition:** It rewards strategies that earn when opportunity grows and give little back in quiet markets.
- **When to use:** As an alternative objective function that captures how evenly profit is distributed.
- **Where:** p. 237, p. 238

### Overscanning

- **Definition:** Scanning with steps that are too fine or ranges that are too wide. Equal unit steps then mean very unequal percentage changes in the parameter.
- **Intuition:** Near-duplicate simulations inflate the count of profitable sets and shrink the dispersion, which makes the strategy look more robust than it is.
- **When to use:** When designing scan ranges. Keep steps roughly proportional in percentage terms and candidate counts similar across parameters.
- **Where:** p. 252, p. 330, p. 331

### Prioritized step search

- **Definition:** Scan one parameter at a time while holding the others fixed, in descending order of impact, and iterate until results stop changing.
- **Intuition:** It is fast and shows which parameters matter. Parameters with little impact can be fixed as constants or dropped.
- **When to use:** For a quick look at a multidimensional space and for pruning parameters.
- **Where:** p. 218, p. 220, p. 221

### Strategy stop-loss and evaluation-vs-trade profile

- **Definition:** A strategy-level abandonment point (MDD times a safety factor) set before trading. The trade profile from live results is compared statistic by statistic with the evaluation profile.
- **Intuition:** Live performance should look like the test. Deviations in either direction need an explanation.
- **When to use:** Throughout live trading.
- **Where:** p. 338, p. 339, p. 342, p. 350

### Market types

- **Definition:** Bull, bear, cyclic (trading range) and congested markets, defined by regression slope and swing behaviour.
- **Intuition:** Most strategies suffer in congestion. Test samples should contain every type.
- **When to use:** When choosing test windows and when explaining drawdowns.
- **Where:** p. 165, p. 167, p. 168, p. 170

## Formulas

### Walk-Forward Efficiency

$$
WFE = \frac{P^{OOS}_{ann}}{P^{IS}_{ann}}
$$

- $P^{OOS}_{ann}$: annualized out-of-sample (walk-forward) profit
- $P^{IS}_{ann}$: annualized in-sample (optimization) profit
- **Use:** Tests the quality of the optimization and projects live profit as IS profit times WFE.
- **Where:** p. 271, p. 293, p. 294

### Pessimistic Return on Margin

$$
PROM = \frac{AW\,(N_W - \sqrt{N_W}) - AL\,(N_L + \sqrt{N_L})}{Margin}
$$

- $AW$: average winning trade
- $AL$: average losing trade (absolute value)
- $N_W$: number of winning trades (annualized basis)
- $N_L$: number of losing trades (annualized basis)
- $Margin$: exchange margin for the position
- **Use:** Objective function that penalises small samples. The book's one-line formula prints a minus on the loss adjustment, but its text and worked examples use a plus.
- **Where:** p. 238, p. 239, p. 240

### Remaining degrees of freedom

$$
Rdf\% = 100\left[1 - \frac{Udf}{Odf}\right]
$$

- $Udf$: degrees of freedom used by rules and indicator data points
- $Odf$: original degrees of freedom (data points)
- **Use:** Should exceed 90%.
- **Where:** p. 163, p. 327

### Standard error

$$
SE = \frac{\sigma}{\sqrt{N}},\quad SE\% = \frac{1}{\sqrt{N}}
$$

- $\sigma$: standard deviation of the trade statistic (e.g. winning trades)
- $N$: number of trades
- **Use:** Shows how uncertain a backtest statistic is. It argues for at least 30-50 trades.
- **Where:** p. 160, p. 161, p. 328

### Required capital

$$
RC = Margin + k \cdot MDD,\quad k\in\{1,2,3\}
$$

- $RC$: required capital
- $MDD$: maximum drawdown
- $k$: safety multiple (the author recommends 2 or 3)
- **Use:** Capitalization that survives a repeat of the maximum drawdown and leaves enough to keep trading.
- **Where:** p. 304, p. 341

### Strategy stop-loss and capital link

$$
SSL = MDD \times DSF,\quad RC = \frac{SSL}{L\%}
$$

- $SSL$: strategy stop-loss in dollars
- $DSF$: drawdown safety factor
- $L\%$: maximum fraction of capital the trader will lose
- **Use:** Sets the abandonment threshold and the matching account size.
- **Where:** p. 339, p. 341

### Risk-adjusted return

$$
RAR_{ann} = \frac{AP}{Margin + 2\,MDD}
$$

- $AP$: annualized profit
- $MDD$: maximum drawdown
- **Use:** The author's preferred measure for comparing strategies.
- **Where:** p. 306

### Reward-to-risk ratio

$$
RRR_{ann} = \frac{AP}{MDD}
$$

- $AP$: annualized profit
- $MDD$: maximum drawdown
- **Use:** A simpler risk-adjusted measure. The author sets a threshold of 3 or better.
- **Where:** p. 306

### Model Efficiency

$$
ME = 100\times\frac{NP}{PP}
$$

- $NP$: strategy net profit
- $PP$: Perfect Profit (sum of absolute swing values)
- **Use:** Normalizes profit by the opportunity the market offered.
- **Where:** p. 307

### CECPP (Pearson correlation)

$$
r = \frac{\sum (x_i - M_x)(y_i - M_y)}{(n-1) SD_x SD_y}
$$

- $x_i$: cumulative Perfect Profit on day i
- $y_i$: strategy equity on day i
- $M_x, M_y$: means
- $SD_x, SD_y$: standard deviations
- $n$: number of days
- **Use:** Objective function rewarding equity growth that tracks the market's opportunity.
- **Where:** p. 237, p. 238

### Neighbour-averaged objective

$$
F(\theta_j) = \frac{1}{3}\left(P_{j-1} + P_j + P_{j+1}\right)
$$

- $P_j$: performance of parameter value j
- $P_{j\pm1}$: performance of the adjacent parameter values
- **Use:** Smooths the selection toward robust plateaus instead of spikes.
- **Where:** p. 268

### Book's Kelly sizing (as printed)

$$
K\% = \frac{W\% - L\%}{AvgWin/AvgLoss},\quad N = \left\lfloor \frac{E\cdot K\%}{R_c} \right\rfloor
$$

- $W\%, L\%$: win and loss percentages
- $E$: account equity
- $R_c$: risk per contract
- $N$: number of contracts
- **Use:** Position-sizing illustration. It differs from the standard Kelly form f = W - (1-W)/R, and the author warns that the inputs are noisy.
- **Where:** p. 123, p. 124

### Volatility-adjusted position size

$$
N = \left\lfloor \frac{E\cdot f}{R_c} \right\rfloor
$$

- $E$: equity
- $f$: fixed fraction of equity risked
- $R_c$: trade risk per contract
- **Use:** Fixed-fractional sizing.
- **Where:** p. 122, p. 123

## Strategies

### Walk-Forward Analysis protocol (RSI CT worked example)

- **Edge:** A validation and parameter-selection procedure rather than an alpha source. It checks that an optimizable strategy earns on unseen data and supplies the current parameter set.
- **Signals:** Each window: optimize all parameter combinations on the in-sample window, pick the best set by PROM, trade it unchanged on the next OOS window, record the results, then roll forward by the step.
- **Parameters:** Example: S&P futures, 1990 onwards, 36-month optimization window, 6-month OOS window, 6-month step, 30 walk-forwards. RSI period 2-50 in steps of 2; overbought and oversold levels 0-80 in steps of 20. General guidance: OOS window about 25-35% of the IS window (rule of thumb 1/8 to 1/3). Fast systems use 1-2 year IS windows, slow ones 3-6 years. Total WFA span at least 10-20 years. Reoptimize live on the same schedule.
- **Limitations:** The worked example has profit concentrated in long trades (shorts net only $10,500). Per-window WFE varies widely (-409.7% to 501.7%), and the book's figures are internally inconsistent (net profit $154,350 vs $168,113; WFE 135% vs an average per-window WFE of 19.9%). No cost assumptions are stated. Results depend on the window sizes chosen, which can themselves be overfit.
- **Where:** p. 282, p. 288, p. 289, p. 291, p. 292, p. 293

### Turtle-style channel breakout (simplified)

- **Edge:** Trend persistence after an n-day range breakout, derived from Donchian.
- **Signals:** Go long when price exceeds the highest high of the past x days; go short when it breaks the lowest low of the past x days. Exit a long on a break of the y-day low and a short on a break of the y-day high, with y < x.
- **Parameters:** The book gives no values for x or y.
- **Limitations:** Uses no information beyond the breakout. Richard Dennis is reported secondhand to have said the method no longer works.
- **Where:** p. 53, p. 174

### Momentum Surge Strategy (illustration)

- **Edge:** Hypothesis that an unusually large move relative to recent range starts a new trend in that direction.
- **Signals:** Buy when price rises 55% of the 3-day average daily range above the previous close. Sell short when it falls 75% of that range below the previous close. Exit and reverse on the opposite signal.
- **Parameters:** Long threshold 0.55 x 3-day average range; short threshold 0.75 x; average range over 3 days.
- **Limitations:** Offered as a narrative example. Its claimed profitability is hypothetical, with no figures.
- **Where:** p. 78

### Volatility breakout (specification example)

- **Edge:** A range expansion from the prior close signals direction.
- **Signals:** Buy stop at prior close + 125% of the prior day's range. Sell-short stop at prior close - 145% of the prior day's range. Stop and reverse.
- **Parameters:** Multipliers 1.25 (long) and 1.45 (short) on the 1-day range.
- **Limitations:** Used only to illustrate complete specification. Not tested in the book.
- **Where:** p. 179

### Two-moving-average crossover (stop and reverse)

- **Edge:** Trend following by crossovers of a fast and a slow average.
- **Signals:** Go long at the next open when the fast MA crosses above the slow MA. Go short at the next open on the opposite cross. Always in the market; an optional risk stop and profit target can be added.
- **Parameters:** Code example uses 10/30 days, with the slow length at least twice the fast. Optimization examples scan MA1 1-10 and MA2 15-60, and a preliminary multimarket test uses 5/20.
- **Limitations:** Gets whipsawed in congested markets. The 5x20 multimarket test was judged questionable (crude oil, yen, coffee, S&P and T-bonds gave mixed segment results). A pork bellies test lost $5,804.
- **Where:** p. 184, p. 186, p. 201, p. 207, p. 247

### Live monitoring and strategy stop rule

- **Edge:** Risk control: catches a broken strategy early while avoiding panic during drawdowns that fall within the tested profile.
- **Signals:** Set SSL = MDD x safety factor before trading and stop when it is hit. Compare each live statistic with its evaluation value; investigate if it is below 50% or above 150%. Suspend if a losing run exceeds the mean plus one standard deviation in both dollars and trade count under comparable volatility, unless there is a good explanation.
- **Parameters:** Safety factor 2-3 on MDD. Capital = margin + MDD x safety factor, or SSL divided by the maximum loss percentage of capital.
- **Limitations:** Needs a statistically meaningful number of live trades. Tested MDD is itself uncertain because returns are fat-tailed and samples small. Some practitioners apply the stop with discretion.
- **Where:** p. 338, p. 339, p. 341, p. 343, p. 350

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 16 CTAs out of 375 | CTAs with five-year annualized compound return of 25 percent or better | Barclay Trading Group data as of June 2007 | live | p. 55 |
| $4,696,777 | Perfect Profit total, daily data, five markets | Crude, Eurodollars, yen, soybeans, S&P, Jan 2002-Dec 2006, hindsight benchmark | argument | p. 54 |
| $30,129,600 | Perfect Profit summed over five time degrees | S&P index futures, 01/2002-12/2006 | argument | p. 308 |
| 35.6 percent | Annual return of Renaissance Medallion fund since March 1988 (vs 17.9 percent for the S&P 500) | Quoted secondhand in the preface | live | p. 27 |
| $185,450.00 | Total net profit, 113 trades, profit factor 1.81 | XTct (38, 38, 3) on S&P, 1/1/1999-12/31/2000 | backtest | p. 58 |
| $85,062.50 | Total net profit, 91 trades, 45.05% winners, max intraday drawdown ($25,487.50) | XT99AWK on Japanese yen, 1/1/1990-12/31/2006 | backtest | p. 95 |
| $338,625 | Net profit, MDD $149,100, 218 trades, 66.9 percent winners | PTIx on S&P futures, 01/01/1989-12/31/2006 | backtest | p. 127 |
| ($75,925.00) | Annual net profit in 2002 after +$174,175.00 in 1999 | PTIx WF SP annual breakdown, showing year-to-year instability | backtest | p. 141 |
| 30 percent | Share of limit orders that may go unfilled (attributed to Perry Kaufman) | Argument for requiring penetration before counting a limit fill | argument | p. 146 |
| $15,000 loss | Result of a 200-trade, $10,000-gross system after $125 per trade in costs | Illustration of cost impact on active systems | argument | p. 150 |
| 90 percent | Minimum remaining degrees of freedom | Rule of thumb for valid tests | argument | p. 163, p. 327 |
| 20 percent | Minimum share of parameter sets producing significant profit | Optimization profile guideline | argument | p. 262 |
| 25 percent | WFE level indicating an unsound or overfit strategy | WFA guidance; robust strategies above 50 or 60 percent | argument | p. 272 |
| 341 percent | WFE of a single walk-forward | RSI CT on S&P, 48-month optimization window, 6-month trading window | backtest | p. 283 |
| $154,350.00 | OOS total net profit, 218 trades, 51.38% winners, profit factor 1.26, max intraday drawdown ($112,875.00) | RSI CT WFA on S&P, 1/1/1990-12/31/2007 | backtest | p. 292 |
| 135% | Aggregate WFE (annualized OOS $11,208 over IS $8,278) | RSI CT 30-window WFA | backtest | p. 293 |
| 19.9% | Average per-window WFE (SD 177.6%) | Table 11.1, RSI CT WFA | backtest | p. 291 |
| $1,643,688 | Net P&L, 119 trades, max equity drawdown ($226,250) | XT99AP2dumo evaluation profile, S&P, 1/2/1990-12/31/2005 | backtest | p. 346 |
| 98 percent | PROM versus 150 percent unadjusted return on margin | Illustration with 49 wins and 36 losses | argument | p. 239 |
| 1,911,735 | Combinations in a 4-parameter grid (531 hours at 1 s per test) | Illustration of why grid search does not scale | argument | p. 217 |

## Limitations

- Many worked tables have internal inconsistencies: mismatched totals, a WFA trading window that overlaps its in-sample period, and 'all tests' averages that do not reconcile. Treat the figures as illustrative. (p. 262, p. 283, p. 289, p. 293)
- Most backtest tables do not state commission or slippage assumptions. Several have 'account size required' equal to max drawdown, which inflates return-on-account figures. (p. 58, p. 95, p. 201)
- WFA is called '99 percent foolproof' and 'idiot-proof' on the author's assertion, without a controlled study. The author sells WFA software, a commercial interest. (p. 34, p. 273, p. 352)
- WFE thresholds (50-60%) are attributed to unspecified 'research'. (p. 272)
- Correlation for basket diversification is computed on closing price levels, not returns, which can overstate relationships. (p. 204)
- The Kelly formula is printed in a nonstandard form, and Kelly/optimal-f inputs are noisy. Sophisticated sizing is out of scope. (p. 123, p. 124)
- The degrees-of-freedom accounting ignores the number of optimization trials, so it does not address multiple-testing bias directly. (p. 164, p. 325)
- Maximum drawdown estimates are unreliable because of small samples and fat-tailed, non-Gaussian returns. Live drawdowns can exceed tested ones. (p. 300, p. 340)
- Simulations using daily bars cannot resolve the order of fills when two orders could execute within one bar, and they assume fills at the open or close that live orders rarely get. (p. 145, p. 149)
- The standard error is applied as if it were the range of individual trade outcomes, although it measures uncertainty in the mean. (p. 161)

## Quotes

> "A sound strategy has many profitable parameter sets." (p. 261)

> "With enough variables, a curve can be fit perfectly to any time series." (p. 321)

> "We are not looking for the optimum method; we are looking for the hardiest method." (p. 191)

## Glossary

- **Objective function**: The criterion that ranks simulations in an optimization; also called fitness or search function.
- **Out-of-sample (OOS)**: Data not used in optimization, on which the selected parameters are tested.
- **Overfitting**: Choosing parameters that do well in-sample and poorly out-of-sample, usually by breaking development rules.
- **Grid search**: Brute-force simulation of every parameter combination in the scan ranges.
- **Hill climbing**: A direct search that only accepts improvements. It can get stuck on local maxima; the multipoint variant starts from several points.
- **Simulated annealing**: A search that sometimes accepts worse moves, with a probability that falls as the 'temperature' cools.
- **Genetic algorithm**: Evolutionary search using fitness-proportional selection, crossover and mutation.
- **Particle swarm optimization**: Stochastic search in which candidate sets move with velocities pulled toward personal and global bests.
- **Maximum drawdown (MDD)**: The largest decline in equity from a high to a later low.
- **Maximum run-up (MRU)**: The largest rise in equity from a low to a later high.
- **Tick math**: Rounding data and order prices to valid tick increments in simulation.
- **Phantom trade**: A fill that is wrongly added or omitted because the order of prices within a bar is unknown.
- **Back-adjusted continuous contract**: Spliced front-month futures with roll gaps removed by shifting earlier prices.
- **Trade slippage**: The cost of trades missed or worsened because limit orders did not fill.
- **Strategy stop-loss (SSL)**: A preset loss at which a strategy is abandoned, typically MDD times a safety factor.
- **Start-up overhead**: Data consumed before the longest indicator can produce its first signal.
