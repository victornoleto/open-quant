---
id: book-trade-your-way-to-financial-freedom-van-k-tharp-1998
title: "Trade Your Way to Financial Freedom"
authors: "Van K. Tharp (foreword by David Mobley, Sr.)"
year: "1998"
topics: ["position-sizing", "risk-management", "trend-following", "trading-psychology", "behavioral-finance", "systematic-trading", "backtesting", "volatility"]
source: {"pdf": "trade-your-way-to-financial-freedom-van-k-tharp-1998.pdf", "sha256": "c58510e0fe1a7750c5075c3fa240cd3905dd82f9a8585d7f0ea1f354e3622be2", "pages": 183}
distilled: {"date": "2026-12-04", "input_sha256": "5b8e33b8013439be5c8b2b39e912673d5e2621372bc8b067538869bb022301ca", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 8, "cost_usd": 2.6107, "input_tokens": 374026, "output_tokens": 96462, "seconds": 657.741}
alerts: ["number '2 of 40' (Players finishing above starting $1,000) does not appear in the input", "number '1.44 ATR' (Mean MAE of losing trades) does not appear in the input"]
---

# Trade Your Way to Financial Freedom

Van K. Tharp (foreword by David Mobley, Sr.), 1998

## TL;DR

- Judge a system by its expectancy per dollar risked and by how many trades it gets, not by its win rate. Express every trade as an R multiple (P&L divided by the initial risk set by the stop). A system that wins 36% of the time can beat one that wins 60% if its winners are much larger. Compare systems on expectancy times opportunity, after costs. (p. 76, p. 80, p. 81, p. 82, p. 89, p. 148)
- Position sizing is the biggest lever, after psychology. On the same 595 Dow trades (45-day breakout entry, 3x volatility trailing exit), sizing alone moved total profit from $32,567 to $2,109,266. Prefer equity-based (anti-martingale) models: percent risk suits wide-stop trend followers, percent volatility suits tight stops. (p. 151, p. 161, p. 163, p. 164)
- Entry matters much less than people think. Coin-flip entry with a 3x ATR trailing stop and 1% risk sizing made money in every simulated run. LeBeau and Lucas found most oscillators and moving-average crossovers did no better than random over 5 to 20 days. (p. 111, p. 126)
- Exits decide expectancy. Place the initial stop beyond noise (2.7 to 3.4 times the 10-day ATR, a dev-stop, or just past the maximum adverse excursion of past winners). Use several simple exits at once. Avoid scaling out, which puts full size on the losers and only part on the big winners. (p. 129, p. 131, p. 143, p. 144)
- Keep degrees of freedom to about four or five for the whole system and avoid optimizing. Watch for look-ahead bias, data errors (especially intraday) and the law of small numbers. Prefer setups built on independent data types over filters that re-slice the same prices. (p. 23, p. 28, p. 29, p. 100)
- Plan for losing streaks and fat tails. Even 60% win-rate systems produce runs of 10 straight losses. Risk under 1% per position with other people's money and under 3% with your own. Rehearse worst-case scenarios before trading. (p. 27, p. 37, p. 80, p. 84, p. 158)

## Key concepts

### R multiple

- **Definition:** Trade P&L divided by the initial risk R, where R is the distance from entry to the initial protective stop, per unit.
- **Intuition:** This puts every trade, market and price level on one risk-normalized scale. A system then becomes a bag of marbles with known payoffs.
- **When to use:** Recording and comparing trades, estimating expectancy, choosing sizing and leverage.
- **Where:** p. 76, p. 83, p. 128

### Expectancy per dollar risked

- **Definition:** Average net profit per dollar of initial risk over many trades. Equivalently, the probability-weighted sum of R multiples.
- **Intuition:** It combines hit rate and payoff size. A high hit rate with rare big losses can be negative.
- **When to use:** Evaluating a system after removing sizing effects (one unit, or 100-share blocks). The author's benchmark for a good long-term system is at least 100 trades and more than 50 cents per dollar risked.
- **Where:** p. 80, p. 85, p. 90

### Opportunity factor

- **Definition:** Number of trades available per period. The relative merit of a system is expectancy times opportunity.
- **Intuition:** A lower-expectancy system that trades more often can earn more per unit of time.
- **When to use:** Comparing systems with different trade frequencies, after costs.
- **Where:** p. 82, p. 89, p. 147, p. 148

### Six key variables

- **Definition:** Reliability, size of wins relative to losses, cost per trade, opportunity, capital size and the position-sizing model.
- **Intuition:** The first four make up the snowball-fight solid of expectancy and opportunity. Equity sets how big the wall is. Sizing sets how many snowballs fly at once.
- **When to use:** Diagnosing where a system's performance comes from.
- **Where:** p. 76, p. 77, p. 79, p. 168

### Position sizing

- **Definition:** The part of a system that answers 'how much' throughout a trade, usually as a function of current equity. It is distinct from stops, diversification or risk avoidance.
- **Intuition:** With positive expectancy, sizing decides whether results are tiny, huge or ruinous.
- **When to use:** After building a positive-expectancy system, choose a sizing model that fits your drawdown and return objectives.
- **Where:** p. 49, p. 151, p. 164

### Anti-martingale vs martingale

- **Definition:** Martingale increases size after losses. Anti-martingale increases size as equity grows.
- **Intuition:** Under martingale a long enough losing streak bankrupts you. Anti-martingale presses when you are winning.
- **When to use:** All of the recommended sizing models are anti-martingale.
- **Where:** p. 153

### Low-risk idea

- **Definition:** A positive-expectancy idea with acceptable reward to risk (return over maximum drawdown), traded small enough to survive short-run worst cases.
- **Intuition:** This was the only thing Tharp found common to about 50 top traders with different methods.
- **When to use:** As the design target for any system.
- **Where:** p. 17, p. 29, p. 170

### Maximum adverse excursion (MAE)

- **Definition:** The worst intraday move against a position during the life of the trade (Sweeney).
- **Intuition:** Winners rarely go far against you. Setting the stop just beyond typical winner MAE cuts losses without stopping out good trades.
- **When to use:** Calibrating protective stops from a test run with a wide stop. Recheck as markets change.
- **Where:** p. 130, p. 131

### Setup vs filter

- **Definition:** A setup is a precondition, ideally drawn from a data type other than price. A filter re-processes the same price data.
- **Intuition:** Independent information adds; redundant filters only add curve fitting.
- **When to use:** When adding conditions to an entry, prefer time, fundamental, volume, breadth or volatility setups.
- **Where:** p. 100, p. 101, p. 109

### Degrees of freedom bias

- **Definition:** Each free parameter makes it easier to fit the past and less likely the system works in the future.
- **Intuition:** Optimization is curve fitting. Understanding the concept reduces the need to test.
- **When to use:** Limit the whole system to about four or five parameters.
- **Where:** p. 28, p. 29, p. 46

### Postdictive error

- **Definition:** Using data a test could not have had at decision time, such as today's close.
- **Intuition:** Results that look too good usually contain it.
- **When to use:** Audit every backtest rule.
- **Where:** p. 29, p. 32

### Efficiency ratio (Kaufman)

- **Definition:** Net price change over N days divided by the sum of absolute daily changes. It runs from 0 (all noise) to 1 (no noise).
- **Intuition:** It measures how cleanly price is trending, which lets trend speed adapt.
- **When to use:** Driving an adaptive moving average, gating entries (for example ER above 0.6), or exiting on extreme ER (for example 0.8).
- **Where:** p. 106, p. 124, p. 145

### Judgmental biases

- **Definition:** Heuristics that distort system design: representation, reliability of data, lotto (entry obsession), law of small numbers, conservatism, randomness, need to understand, gambler's fallacy, conservatism with profits and risk-seeking with losses, and the need for the current trade to win.
- **Intuition:** People trade their beliefs about markets. Biases push them toward entries and being right instead of exits and sizing.
- **When to use:** As a checklist during design, testing and live trading.
- **Where:** p. 21, p. 24, p. 25, p. 30, p. 31, p. 32

### Objectives-first design

- **Definition:** Set return targets, tolerable drawdown, time available, capital and temperament before designing a system. The author says this should take 20 to 50% of design time.
- **Intuition:** A system is good only if it fits its user and goals.
- **When to use:** Before any system development.
- **Where:** p. 34, p. 39, p. 44

## Formulas

### Expectancy (simple)

$$
E = (PW \times AW) - (PL \times AL)
$$

- $PW, PL$: probability of a win, of a loss
- $AW, AL$: average win, average loss per dollar risked
- **Use:** Average profit per dollar risked over many trades
- **Where:** p. 80

### Expectancy (payoff distribution)

$$
E = \sum_{i=1}^{n} PW_i \, AW_i - \sum_{j=1}^{m} PL_j \, AL_j
$$

- $PW_i, AW_i$: probability and payoff multiple (in units of minimum loss or R) of win class i
- $PL_j, AL_j$: probability and loss multiple of loss class j
- **Use:** Expectancy from a grouped R-multiple distribution
- **Where:** p. 80, p. 86

### R multiple

$$
R\text{-multiple} = \frac{\text{P\&L per unit}}{|P_{entry} - P_{stop}|}
$$

- $P_{entry}$: entry price
- $P_{stop}$: initial protective stop price
- **Use:** Normalizes trade results by initial risk
- **Where:** p. 76, p. 83

### Opportunity-adjusted merit

$$
V = E_{net} \times N
$$

- $E_{net}$: expectancy per dollar risked after costs
- $N$: number of trades per period
- **Use:** Comparing systems with different trade frequencies
- **Where:** p. 82, p. 148

### Percent risk sizing

$$
N = \left\lfloor \frac{f \cdot \text{Equity}}{|P_{entry} - P_{stop}| \cdot PV} \right\rfloor
$$

- $f$: fraction of equity risked per position
- $PV$: dollar value of one point per unit
- $N$: number of contracts or shares
- **Use:** Equalizes 1R across positions as a fixed share of equity
- **Where:** p. 77, p. 157

### Percent volatility sizing

$$
N = \left\lfloor \frac{v \cdot \text{Equity}}{ATR \cdot PV} \right\rfloor
$$

- $v$: allowed daily volatility as a fraction of equity
- $ATR$: average true range in points (for example a 10- or 20-day average)
- $PV$: dollar value per point
- **Use:** Equalizes expected daily fluctuation per position
- **Where:** p. 159

### Drawdown recovery

$$
g = \frac{d}{1-d}
$$

- $d$: fractional drawdown
- $g$: fractional gain needed to recover
- **Use:** Shows why large drawdowns are nearly unrecoverable (50% needs 100%, 90% needs 900%)
- **Where:** p. 152

### True range

$$
TR_t = \max(H_t - L_t,\ |H_t - C_{t-1}|,\ |L_t - C_{t-1}|)
$$

- $H_t, L_t$: today's high and low
- $C_{t-1}$: prior close
- **Use:** Basis of ATR for stops, breakouts and sizing
- **Where:** p. 159, p. 175

### Volatility breakout

$$
\text{Buy if } P \ge C_{t-1} + k\,ATR_n;\ \text{Short if } P \le C_{t-1} - k\,ATR_n
$$

- $k$: multiplier (0.8 in Wilder's example; 1.5 in the order-theory example)
- $ATR_n$: n-day average true range
- $C_{t-1}$: yesterday's close
- **Use:** Entry or confirmation of a predicted move
- **Where:** p. 73, p. 116

### Kaufman efficiency ratio

$$
ER = \frac{|C_t - C_{t-n}|}{\sum_{i=0}^{n-1} |C_{t-i} - C_{t-i-1}|}
$$

- $C$: closing price
- $n$: lookback (10 days in the book)
- **Use:** Measures trend efficiency against noise
- **Where:** p. 106, p. 124

### Adaptive moving average

$$
SC = ER(SC_f - SC_s) + SC_s,\quad SC_x = \frac{2}{N_x+1},\quad AMA_t = AMA_{t-1} + SC^2 (P_t - AMA_{t-1})
$$

- $SC_f, SC_s$: fast (2-day, 0.66667) and slow (30-day, 0.06452) smoothing constants
- $P_t$: current price
- $AMA_t$: adaptive moving average
- **Use:** A trend line that speeds up in efficient moves and stays still in noise
- **Where:** p. 124

### Directional movement index

$$
DX = 100 \cdot \frac{|DI^+ - DI^-|}{DI^+ + DI^-},\quad ADX = \text{MA}_N(DX)
$$

- $DI^+, DI^-$: N-day sums of up and down directional movement divided by N-day ATR
- $N$: lookback (Wilder 14; LeBeau and Lucas found 18 optimal)
- **Use:** Trend strength without direction
- **Where:** p. 118

### Profit retracement stop

$$
\text{Stop} = P_{entry} + (1-f)\,(P_{max} - P_{entry})
$$

- $f$: allowed give-back fraction (for example 30% at 2R, tightening to 5 to 10% at 4R or more)
- $P_{max}$: best price since entry (long)
- **Use:** Limits giving back open profit after a threshold such as 2R
- **Where:** p. 140, p. 141

### Gallacher capital per unit

$$
\text{Equity per unit} = K_n \cdot \frac{\text{daily range in } \$}{1000}
$$

- $K_n$: $40,000 if traded alone, $28,000 with one other unit, $20,000 with three others
- **Use:** Volatility-adjusted units-per-equity sizing aimed at avoiding a 50% drawdown
- **Where:** p. 166

### Arms Index (TRIN)

$$
TRIN = \frac{\text{Advances}/\text{Declines}}{\text{Up volume}/\text{Down volume}}
$$

- $Advances, Declines$: number of advancing and declining issues
- $Up/Down volume$: volume in advancing and declining issues
- **Use:** About a 5-day average: above 1.2 suggests a potential bottom, below 0.8 a potential top
- **Where:** p. 101

## Strategies

### Random entry with volatility trailing stop and 1% risk sizing

- **Edge:** The profit comes from exits and position sizing that cut losses and let winners run. Entry is irrelevant.
- **Signals:** Flip a coin for long or short and stay in the market at all times, re-entering after each exit. Volatility = 10-day EMA of ATR. Initial stop = 3 x volatility. Trail the stop by the same distance from the close, moving it only in the trade's favour.
- **Parameters:** 10 futures markets; stop multiple 3; 1% of equity risked per trade; Basso's version used $100 per contract for costs
- **Limitations:** Simulated only; results vary from run to run; reliability is about 38%; needs a diversified futures portfolio and enough capital; no details on period or markets.
- **Where:** p. 111, p. 139

### 55/21 channel breakout (sizing testbed)

- **Edge:** Trend following through new extremes, so no major trend is missed.
- **Signals:** Buy stop at a new 55-day high, sell stop at a new 55-day low. Initial and trailing exit at the 21-day extreme on the opposite side, recalculated daily and moved only in the trade's favour.
- **Parameters:** $1 million; 10 commodities; 1981-1991; sizing by percent risk (best compromise around 1 to 2.5%) or percent volatility on 20-day ATR (suggested 0.5 to 1%)
- **Limitations:** Whipsaws; reliability not much better than random; needs about 15 or more markets and roughly $1 million; large drawdowns at aggressive sizing; scanned tables contain OCR errors.
- **Where:** p. 114, p. 154, p. 157, p. 159

### Dow 30 long-only 45-day breakout

- **Edge:** Captures stock uptrends; sizing scales the payoff.
- **Signals:** Buy at a 45-day high. Exit on a trailing stop of 3 x volatility, which serves as both loss and profit exit.
- **Parameters:** Current Dow 30 members; Jan 1992 to Jun 1997; 0.5% cost; best sizing 1% risk or 0.5% volatility on 10-day ATR
- **Limitations:** Single bull-market period; survivorship bias from using current members; sizing levels not matched for risk.
- **Where:** p. 161, p. 162, p. 163

### Volatility breakout entry

- **Edge:** A large one-day move away from the prior close tends to continue. Also works as confirmation for predictive setups such as cycles or Elliott Wave dates.
- **Signals:** Buy at prior close + 0.8 x ATR, short at prior close - 0.8 x ATR. In the prediction variant, only within the forecast date window plus or minus 1 day, with trigger = 1.5 x 10-day ATR.
- **Parameters:** k = 0.8 (Wilder example) or 1.5; ATR 10-day
- **Limitations:** Needs proper stops, exits and sizing; no test statistics given in the book.
- **Where:** p. 73, p. 116, p. 117

### Kaufman adaptive moving average trend system

- **Edge:** Trades fast in efficient trends and stays almost idle in noise.
- **Signals:** Compute the 10-day ER and AMA with fast 2 and slow 30 and squared SC. Buy when the AMA rises from its low by more than a filter; sell when it falls from its high by more than the filter. Exit when the AMA turns the other way, or when ER reaches a very high value such as 0.8.
- **Parameters:** Filter = percentage x standard deviation of 1-day AMA changes over 20 days: about 10% for futures and forex, about 100% for equities and rates
- **Limitations:** Kaufman presents it as a sample, not a full strategy; no sizing or protective stop is specified; no results given.
- **Where:** p. 106, p. 124, p. 125, p. 145

### Trend retracement entry with oscillator

- **Edge:** Enters with the major trend after a pullback, with a tight stop and high reward to risk.
- **Signals:** 1) Clear trend. 2) Pullback to an oscillator extreme, such as RSI oversold in an uptrend. 3) Enter when price resumes, for example by regaining the previous high. Stop at the reaction extreme.
- **Parameters:** Oscillator choice and thresholds left to the user
- **Limitations:** Untested idea; tight stops lower reliability and raise costs; needs a re-entry rule.
- **Where:** p. 99, p. 120, p. 121

### High R-multiple: tight stop plus 20R target

- **Edge:** A few very large winners pay for many small losses.
- **Signals:** Entry where a surge may start (for example breakout then retracement). Tight initial stop that is never moved. Exit only at a profit objective of about 20R (or 10R or more), with no trailing stop or a very wide one.
- **Parameters:** Example: $1 stop on a $100 stock; target 20R; expected hit rate under 35% (about 1 in 6 in the example)
- **Limitations:** Long losing streaks are psychologically hard; slippage and gaps can make losses exceed 1R; high commission drag; large open profits given back.
- **Where:** p. 48, p. 142, p. 145

### Multi-exit trend-following design

- **Edge:** Several simple exits cover different failure modes.
- **Signals:** (a) 3 x volatility initial stop, trailed daily from the close. (b) Exit on a one-day adverse move greater than 2 x daily volatility from yesterday's close. (c) After 4R profit, tighten the trail to 1.6 x ATR. Only the exit closest to price is active.
- **Parameters:** Multipliers 3, 2, 1.6; profit threshold 4R
- **Limitations:** Explicitly untested; parameters are illustrative.
- **Where:** p. 143

### Narrow-range setups

- **Edge:** Volatility contraction tends to precede forceful moves.
- **Signals:** NR1: trend condition (side of a moving average, high ADX) plus 5-day range at or below 60% of the 50-day range, then the entry signal. NR2: inside day that is also the narrowest range of the last X days, then trade a breakout in either direction, short term.
- **Parameters:** 60% ratio, 5/50 days; X unspecified
- **Limitations:** The claimed gain of 10 to 15 cents per dollar risked is not backed by data in the book.
- **Where:** p. 102

### Foolish Four (Dow dividend yield)

- **Edge:** High-yield Dow large caps are claimed to outperform the index.
- **Signals:** Each January (or November 1 to May 1 per O'Higgins), rank Dow 30 stocks by yield. Buy ranks 2 to 5: 40% in rank 2, 20% each in ranks 3 to 5. Rebalance yearly. The author suggests buying only on a 20-day breakout.
- **Parameters:** Annual holding period; no stop
- **Limitations:** No stop or real exit; a bear market could cost 30% or more; only valid for large caps; performance claims come from others' studies.
- **Where:** p. 105, p. 123, p. 124, p. 136, p. 165

### Gap climax reversal (short-term countertrend)

- **Edge:** Extreme gaps tend to fill, and reversal days tend to follow through.
- **Signals:** New extreme; optional condition that 5-day ATR is 2 to 3 times 50-day ATR; weakness shown by a close at the opposite end of the range or the gap starting to fill; enter countertrend.
- **Parameters:** ATR ratio 2 to 3 (5-day vs 50-day)
- **Limitations:** Dangerous, like stopping a freight train; for short-term traders only; untested.
- **Where:** p. 99

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 80 percent | Share of runs that were profitable | Random coin-flip entry, 3x volatility trailing stop, 10 futures markets, one contract per market | backtest | p. 111 |
| 100 percent | Share of runs that were profitable | Same random-entry system with 1% risk sizing added | backtest | p. 111 |
| 38 percent | Reliability (win rate) | Random-entry trend system | backtest | p. 111 |
| $32,567 | Total profit | Dow 30 45-day breakout, 100 shares per trade, 1992 to mid-1997, $1 million | backtest | p. 161 |
| $1,840,493 | Total profit (20.92 compounded annual return, 14.14 percent max drawdown) | Same Dow system, 1% risk sizing | backtest | p. 163 |
| $2,109,266 | Total profit (22.93 percent compounded annual, 16.61 percent max drawdown) | Same Dow system, 0.5% volatility sizing on 10-day ATR | backtest | p. 163 |
| 45.9 percent | Win rate over 595 trades | Dow 30 45-day breakout test | backtest | p. 161 |
| 7.20% | Annual gain (13.20% max drawdown) | 55/21 breakout, 10 commodities 1981-1991, 1% risk per position | backtest | p. 157 |
| 19.20% | Annual gain (29.10% max drawdown) | 55/21 breakout, 2.5% risk per position | backtest | p. 157 |
| 40.00% | Annual gain (49.50% max drawdown) | 55/21 breakout, 1% volatility sizing on 20-day ATR | backtest | p. 159 |
| 84 percent | Max drawdown at best reward-to-risk sizing | 55/21 breakout at about 25% risk per position | backtest | p. 158 |
| $20,000 | Capital per contract at which fixed-unit sizing breaks down (loss, 402 rejected trades) | 55/21 breakout, units per fixed amount of money | backtest | p. 155 |
| 0.78 | Expectancy per dollar risked | Marble game 2 (36% wins) vs game 1 at 0.2 (60% wins) | argument | p. 81 |
| 2 of 40 | Players finishing above starting $1,000 | Ralph Vince experiment: Ph.D.s betting on a 60% win game, 100 trials | argument | p. 30 |
| 1.44 ATR | Mean MAE of losing trades | British pound 1985-1992, channel breakout with 3x ATR stop; no winner had MAE above 1.5 ATR | backtest | p. 131 |
| 2.7 and 3.4 | Range of multiples of 10-day ATR for stops | Recommended stop beyond noise for long-term trend followers | argument | p. 129 |
| 45 and 55 percent | Typical reliability of random entry | Benchmark an entry must beat (55% or better at 1 to 5 days) | argument | p. 46 |
| 15 to 20 percent | Fraction of time markets trend | Author's assertion about markets in general | argument | p. 96 |
| 40.1 percent | Return over 60 trials (12.3 percent drawdown) | Marble-game simulation betting 1% of equity | argument | p. 84 |
| 61 percent | Net annual return in 1996 (53 percent in 1997) | Mobley's hedge fund, self-reported | live | p. 5 |
| 91.5 percent | Return variability explained by asset allocation | Brinson, Singer and Beebower study of 82 pension plans, cited | argument | p. 167 |

## Limitations

- Most performance claims are anecdotes or self-reported track records, such as Mobley's 40%+ per year, Kelly's 40 to 60%, the floor trader's $1.7 million and the 76% speaker. None are audited. (p. 5, p. 25, p. 62, p. 148)
- The position-sizing backtests use one system and one period each (10 commodities 1981-1991; Dow 30 1992-1997, current members, so survivorship bias). Models are compared at unmatched risk levels, so return gaps partly reflect leverage. (p. 154, p. 161, p. 163)
- Several worked examples contain arithmetic inconsistencies. The Table 6-2 expectancy does not reconcile with its totals, the 12.5R cattle example does not compute, and the stated SEC fee does not match 0.003%. (p. 48, p. 65, p. 85)
- Many proposed entries, setups and exits (narrow range, acceleration, multi-exit design, breakout filter on Foolish Four) are explicitly untested ideas. (p. 102, p. 122, p. 124, p. 143)
- The scanned tables (12-2, 12-4, 12-6, 11-1) have OCR errors in digits. Some drawdown and profit values conflict with the text and should be checked against the print edition. (p. 148, p. 155, p. 157, p. 159)
- Kaufman's drawdown odds assume normal returns, but the author himself argues price changes have fat tails. Percent risk also understates true risk because stops do not guarantee fills. (p. 27, p. 166, p. 167)
- Behavioral statistics, such as fewer than 1 in 1,000 traders checking signal reliability and the 60/30/10 split of psychology, sizing and system, are asserted without sources. (p. 16, p. 23)

## Quotes

> "you do not have a trading system unless you know exactly when you will get out of a market position" (p. 128)

> "position sizing, in my opinion, accounts for most of the variation in performance of various money managers" (p. 164)

> "You don't trade or invest in markets—you trade or invest according to your beliefs about the markets." (p. 43)

## Glossary

- **R / R multiple**: R is the initial per-unit risk set by the initial stop. An R multiple is a trade's profit or loss expressed in units of R.
- **Expectancy**: Average net profit per dollar risked over many trades.
- **Reliability**: Percentage of trades that are winners.
- **Opportunity**: How often the system trades in a given period.
- **Position sizing**: The algorithm that sets how many units to hold throughout a trade, usually based on equity.
- **Anti-martingale**: Sizing that increases as equity or wins increase.
- **MAE**: Maximum adverse excursion: the worst move against an open position during the trade.
- **Dev-stop**: Kase's stop: ATR plus 1 or 2 standard deviations of ATR, with 10% or 20% skew corrections.
- **Setup**: Conditions that must hold before an entry trigger is considered.
- **Stalking**: Dropping to a shorter time frame to find a lower-risk entry point.
- **Low-risk idea**: A positive-expectancy idea traded small enough to survive short-term worst cases.
- **LEED**: Gallacher's largest expected equity drop that the trader can tolerate.
- **Reward-to-risk ratio**: Annual return divided by maximum peak-to-trough drawdown (above 3 is excellent), or average win divided by average loss.
- **Postdictive error**: Look-ahead bias: using data unavailable at decision time.
- **Turtle Soup**: Connors-Raschke setup that fades 20-day breakouts expected to fail.
- **Efficiency ratio**: Kaufman's ratio of net movement to total path length; 0 is all noise, 1 is a clean trend.
