---
id: book-way-of-the-turtle-curtis-faith-2007
title: "Way of the Turtle: The Secret Methods that Turned Ordinary People into Legendary Traders"
authors: "Curtis M. Faith"
year: "2007"
topics: ["trend-following", "position-sizing", "risk-management", "futures", "backtesting", "backtest-overfitting", "behavioral-finance", "systematic-trading"]
source: {"pdf": "way-of-the-turtle-curtis-faith-2007.pdf", "sha256": "292d1302d98c45f18993f63c9b928028412359f31136449bd44a4b7b51c6cdd4", "pages": 313}
distilled: {"date": "2026-12-05", "input_sha256": "a7e6ad6d32f1b8f53b7a0828255ae1a9fe3492ad32351756a6fbc730ef0be009", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 6, "cost_usd": 1.7008, "input_tokens": 199051, "output_tokens": 60477, "seconds": 412.926}
alerts: ["number 'E70 = 1.20' (E-ratio of a 20-day breakout entry) does not appear in the input", "number 'E5 = 1.01, E10 = 1.005, E50 = 0.997' (E-ratio of random coin-flip entries) does not appear in the input", "number '16.88' (Computed unit size) does not appear in the input"]
---

# Way of the Turtle: The Secret Methods that Turned Ordinary People into Legendary Traders

Curtis M. Faith, 2007

## TL;DR

- Size every position by volatility. N is a 20-day exponential average of true range, and one unit is set so that a 1N move equals 1% of equity. Units are then capped per market (4), across closely correlated markets (6), across loosely correlated markets (10) and per direction (12). The author credits these caps with limiting the damage from the October 1987 rate gap. (p. 145, p. 146, p. 278, p. 280, p. 283)
- Long-term trend following on a diversified futures portfolio wins on only about 35-45% of trades. Its profits come from a few large outliers (10R or more), so taking every signal matters. Drawdowns come mainly from giving back open profits when trends reverse, not from losses at entry. (p. 49, p. 86, p. 174, p. 288)
- Measure entry edge with the E-ratio: average favourable excursion divided by average adverse excursion, both normalised by ATR, over a fixed window. Random entries score about 1.0. A 20-day breakout scored E70 = 1.20, and adding a 50/300-day moving-average trend filter raised it to 1.33. (p. 94, p. 95, p. 98)
- Backtest results overstate live results for four reasons: trader effects (crowding), luck, the optimization paradox and overfitting. Random entries filtered by trend can look as good as real systems over 3.5-year windows. Check for this with parameter scrambling, rolling out-of-sample windows and Monte Carlo resampling of 20-day equity blocks. (p. 179, p. 185, p. 189, p. 223, p. 224, p. 230)
- Prefer robust performance measures to ones that hinge on start and end dates. RAR% is the slope of a regression line through equity. R-cubed divides RAR% by the length-adjusted average of the five worst drawdowns. R-Sharpe divides RAR% by annualised volatility. All three are far less sensitive to the test dates than CAGR%, MAR or Sharpe. (p. 213, p. 215, p. 216, p. 217, p. 218)
- Simple systems traded across many uncorrelated markets and several system types hold up better than complex, tuned ones. In the tests, a dual moving-average system beat a triple one. Systems without stops matched or beat systems with them. Exiting after a fixed 80 days worked as well as breakout exits. (p. 171, p. 172, p. 238, p. 240, p. 246)

## Key concepts

### N (volatility unit, ATR)

- **Definition:** A 20-day exponential moving average of true range, measured in price points. Multiplying it by dollars per point gives the typical daily dollar move of one contract.
- **Intuition:** Markets with very different contract sizes become comparable when each position is sized to move roughly the same number of dollars per day.
- **When to use:** For position sizing, stop distances, pyramiding intervals and normalising signals across markets.
- **Where:** p. 60, p. 144, p. 278, p. 279

### Unit

- **Definition:** The number of contracts for which a 1N move equals 1% of account equity. Positions are built and capped in multiples of units.
- **Intuition:** Gives every market the same risk increment, so a winner in a quiet market can still offset a loser in a volatile one.
- **When to use:** For multi-market futures portfolios; the sizing sheet is recomputed weekly.
- **Where:** p. 145, p. 280, p. 282

### Unit limits (risk caps)

- **Definition:** Maximum units: 4 in a single market, 6 across closely correlated markets in one direction, 10 across loosely correlated markets, and 12 long or 12 short in total.
- **Intuition:** Correlations jump during shocks, so aggregate exposure must be capped beyond each market's own limit. The caps also screen out late-signalling, weaker markets in a group.
- **When to use:** In any multi-market trend system. Backtests that leave the caps out misrepresent the Turtle system.
- **Where:** p. 146, p. 147, p. 283, p. 284

### Expectation

- **Definition:** Average dollar profit per trade divided by average dollar amount risked. It is the long-run gain per dollar risked.
- **Intuition:** Judge a method by its long-run average outcome, not by single trades (avoids outcome bias).
- **When to use:** For comparing systems and deciding whether one is worth trading at all.
- **Where:** p. 63, p. 64

### R-multiple

- **Definition:** A trade's profit divided by the initial risk (entry-to-stop distance times contract size).
- **Intuition:** Puts trades from different markets and systems on a common scale. Trend followers lose about 1R often and occasionally win 10-30R.
- **When to use:** For building trade-outcome distributions and comparing systems.
- **Where:** p. 86, p. 87

### E-ratio (edge ratio)

- **Definition:** Average of MFE/ATR divided by average of MAE/ATR across all signals, measured over n days from entry (written En).
- **Intuition:** If an entry signal carries information, price should move further in its favour than against it over the intended holding horizon. A random entry gives about 1.0.
- **When to use:** For testing entry signals and filters on their own, before designing exits.
- **Where:** p. 92, p. 93, p. 94, p. 95

### Market states

- **Definition:** Four regimes: stable and quiet, stable and volatile, trending and quiet, trending and volatile.
- **Intuition:** Trend followers do best in trending, quiet markets. Countertrend traders do best in stable, volatile markets. States blend into each other and shift over time.
- **When to use:** For choosing portfolio filters and combining styles that complement each other.
- **Where:** p. 52, p. 53, p. 150, p. 239

### Support/resistance from cognitive biases

- **Definition:** Prices tend to stall at earlier levels because of anchoring, recency bias and the disposition effect. When a level breaks, there is no nearby anchor, and price tends to continue.
- **Intuition:** Countertrend edge comes from levels holding. Trend-following edge comes from levels breaking. Prices sitting at a level are unstable, so a trade placed there can be invalidated cheaply.
- **When to use:** For understanding why breakouts carry edge and where to put tight stops.
- **Where:** p. 102, p. 103, p. 106, p. 108, p. 109

### Optimization paradox

- **Definition:** Choosing optimal parameters improves likely future performance but makes the backtest metrics overstate it.
- **Intuition:** At the peak of a parameter hill, any drift in the true optimum makes results worse. On the slope, results are as likely to improve as to degrade.
- **When to use:** Whenever you report optimized backtest figures. Treat them as a best case.
- **Where:** p. 191, p. 197, p. 199

### Overfitting and cliffs

- **Definition:** Extra rules that improve history by changing only a handful of important trades. A cliff is a large change in results from a tiny change in a parameter.
- **Intuition:** Rules that trigger only a few times have no statistical support. Cliffs in optimization plots expose them.
- **When to use:** When reviewing any added rule, especially drawdown-scaling, seasonal or 'version II' rules.
- **Where:** p. 199, p. 200, p. 201, p. 203, p. 222

### Trader effects

- **Definition:** Results degrade once many participants trade the same pattern, through front-running and crowding.
- **Intuition:** Popular breakout levels attract people who trade ahead of the orders resting there. This is one reason the author thinks Donchian breakouts have lost some edge since 1983.
- **When to use:** When a system is popular, or trades on the next open from a known closing level in illiquid markets.
- **Where:** p. 180, p. 182, p. 183, p. 171

### Robust statistic

- **Definition:** A measure that barely changes when a small part of the data changes.
- **Intuition:** Measures dominated by single points, such as maximum drawdown or endpoint-based CAGR, reward luck and curve fitting.
- **When to use:** When ranking systems or parameter sets.
- **Where:** p. 209, p. 210, p. 214

### Block-bootstrap Monte Carlo

- **Definition:** Builds alternative histories by resampling multi-day chunks (the author uses 20 days) of net equity changes, rather than shuffling individual trades or days.
- **Intuition:** Keeps the serial correlation and the simultaneous cross-market reversals that drive the worst drawdowns. Shuffling trades understates drawdown risk.
- **When to use:** For estimating the spread of drawdowns and returns for medium- and long-term systems.
- **Where:** p. 228, p. 229, p. 230, p. 231

### System diversification

- **Definition:** Running several uncorrelated or negatively correlated systems across many markets at the same time.
- **Intuition:** The long-only and short-only halves of the Bollinger breakout combined beat either half by a wide margin on R-cubed.
- **When to use:** When there is enough capital: about $100k-$200k for one diversified long-term system, $1M or more for several.
- **Where:** p. 238, p. 246, p. 247

## Formulas

### True range

$$
TR = \max(H - L,\; H - PDC,\; PDC - L)
$$

- $H$: current day's high
- $L$: current day's low
- $PDC$: previous day's close
- **Use:** Daily range including opening gaps; the input to N.
- **Where:** p. 279

### N (Turtle ATR)

$$
N_t = \frac{19\,N_{t-1} + TR_t}{20}
$$

- $N_t$: today's volatility estimate in price points
- $N_{t-1}$: previous day's N; seeded with a 20-day simple average of TR
- $TR_t$: today's true range
- **Use:** Volatility measure used for sizing, stops and pyramiding.
- **Where:** p. 279

### Unit size

$$
\text{Unit} = \left\lfloor \frac{0.01 \times \text{Equity}}{N \times DPP} \right\rfloor
$$

- $Equity$: account (notional) equity
- $N$: current N in points
- $DPP$: dollars per point of the contract
- **Use:** Contracts per unit, truncated to whole contracts. Example: $1M, N = 0.0141, DPP 42,000 gives 16.88, truncated to 16. The book's own test systems use 0.005 instead of 0.01.
- **Where:** p. 145, p. 163, p. 280, p. 281

### Expectation

$$
E = \frac{\bar{W}}{\bar{R}}
$$

- $\bar{W}$: average dollar profit per trade (net across trades)
- $\bar{R}$: average dollar amount risked per trade
- **Use:** Long-run gain per dollar risked.
- **Where:** p. 64

### Risk per trade

$$
\text{Risk} = |P_{entry} - P_{stop}| \times Q \times CS
$$

- $P_{entry}$: entry price
- $P_{stop}$: stop price
- $Q$: number of contracts
- $CS$: contract size (units per contract)
- **Use:** Initial dollar risk; the denominator for expectation and R-multiples.
- **Where:** p. 64, p. 86

### R-multiple

$$
R = \frac{\text{Profit}}{\text{Initial risk}}
$$

- $Profit$: realized trade P&L
- $Initial risk$: dollar risk from entry to initial stop
- **Use:** Normalised trade outcome.
- **Where:** p. 86

### E-ratio

$$
E_n = \frac{\frac{1}{M}\sum_{i=1}^{M} MFE_{i,n}/ATR_i}{\frac{1}{M}\sum_{i=1}^{M} MAE_{i,n}/ATR_i}
$$

- $MFE_{i,n}$: maximum favourable excursion of signal i within n days (including the entry day)
- $MAE_{i,n}$: maximum adverse excursion of signal i within n days
- $ATR_i$: ATR at the entry of signal i
- $M$: number of signals
- **Use:** Measures entry edge; random entries give about 1.
- **Where:** p. 94

### Turtle stop

$$
S_{long} = P_{entry} - 2N, \quad S_{short} = P_{entry} + 2N
$$

- $P_{entry}$: fill price of the unit
- $N$: current N
- **Use:** Caps the loss on any unit at 2% of equity. When a unit is added, earlier stops move up by N/2.
- **Where:** p. 66, p. 290, p. 291

### Pyramid levels

$$
P_k = P_{k-1}^{fill} + \tfrac{1}{2}N,\quad k = 2,3,4
$$

- $P_k$: trigger price for unit k (long)
- $P_{k-1}^{fill}$: actual fill price of the previous unit
- $N$: current N
- **Use:** Adds a unit every half-N in the trade's favour, up to 4 units.
- **Where:** p. 287, p. 288

### Drawdown size reduction

$$
A_{trade} = A_0 \times 0.8^{k}
$$

- $A_0$: notional account at the start of the year
- $k$: number of successive 10% losses, each measured against the current (already reduced) notional account
- $A_{trade}$: equity used for sizing
- **Use:** Cuts the notional account 20% for each 10% loss until the starting equity is regained ($1M becomes $800k, then $640k).
- **Where:** p. 285

### Relative strength for simultaneous signals

$$
S = \frac{P_t - P_{t-3m}}{N_t}
$$

- $P_t$: current price
- $P_{t-3m}$: price three months earlier
- $N_t$: current N
- **Use:** Among correlated markets signalling together, buy the highest S and short the lowest.
- **Where:** p. 299

### Sharpe ratio

$$
S = \frac{R - R_f}{\sigma_R}
$$

- $R$: period return (the book says CAGR% or average return)
- $R_f$: risk-free rate (e.g. T-bill)
- $\sigma_R$: standard deviation of returns
- **Use:** Conventional risk/reward measure. The author argues it is inadequate for leveraged futures funds because smoothness is not the same as risk.
- **Where:** p. 127, p. 128, p. 129

### MAR ratio

$$
MAR = \frac{CAGR\%}{MaxDD\%}
$$

- $CAGR\%$: compound annual growth rate
- $MaxDD\%$: maximum peak-to-trough drawdown (month-end, or peak day to trough day)
- **Use:** Quick screen of return against drawdown; sensitive to the test dates.
- **Where:** p. 131

### R-cubed (robust risk/reward ratio)

$$
R^3 = \frac{RAR\%}{\overline{DD}_{5} \times (\overline{L}_{5}/365)}
$$

- $RAR\%$: regressed annual return: annualised slope of the best-fit regression line through the equity curve
- $\overline{DD}_{5}$: average of the five largest drawdowns
- $\overline{L}_{5}$: average length in days of the five longest drawdowns
- **Use:** Robust risk/reward that reflects both the depth and the duration of drawdowns. Example: 50% / (25% × 365/365) = 2.0.
- **Where:** p. 213, p. 215

### Robust Sharpe

$$
R\text{-}Sharpe = \frac{RAR\%}{\sigma_{ann}}
$$

- $RAR\%$: regressed annual return
- $\sigma_{ann}$: annualised standard deviation of monthly returns
- **Use:** Sharpe-like measure that is less sensitive to the test dates.
- **Where:** p. 216

## Strategies

### Original Turtle System 1 (20-day breakout with skip filter)

- **Edge:** Breakouts through support or resistance tend to continue because traders anchored to old levels adjust slowly. Large trends pay for many small losses.
- **Signals:** Go long 1 unit one tick above the prior 20-day high; go short one tick below the 20-day low. Enter intraday when the level trades, or on the open if price gaps through it. Skip the signal if the last 20-day breakout in that market (taken or not, either direction) would have won. A breakout counts as a loser if price moved 2N against it before a profitable 10-day exit. If a signal was skipped, enter instead at the 55-day breakout (failsafe). Add 1 unit every N/2 from the previous fill, up to 4 units. Exit all units at a 10-day low (longs) or 10-day high (shorts). Stop: 2N from the latest unit, with earlier stops raised N/2 on each add.
- **Parameters:** Entry 20 days; failsafe 55 days; exit 10 days; stop 2N; pyramid N/2; max 4 units per market, 6 closely correlated, 10 loosely correlated, 12 per direction; unit = 1% of equity per N; N = 20-day exponential ATR; notional account cut 20% per 10% loss. Liquid US futures (bonds, notes, currencies, Eurodollar, T-bill, S&P, metals, energies, softs; no grains or meats).
- **Limitations:** Most trades lose. Annual profit depends on 2-3 big trends, so a skipped signal can wreck the year. Pyramiding concentrates risk. Overnight gaps can jump well past stops: 40-60% one-day equity losses after the October 1987 crash. Breakout edge appears to have weakened since 1983 through crowding. The book gives no standalone backtest of System 1.
- **Where:** p. 285, p. 286, p. 287, p. 288, p. 291, p. 295

### Original Turtle System 2 (55-day breakout)

- **Edge:** Same trend-continuation edge over a longer horizon; fewer trades and less monitoring. The author traded 100% of his account in the long-term system.
- **Signals:** Go long 1 unit one tick above the 55-day high; go short one tick below the 55-day low. Take every breakout (no filter). Add units every N/2 up to 4. Exit all units on a 20-day low (longs) or 20-day high (shorts). Stop 2N.
- **Parameters:** Entry 55 days; exit 20 days; stop 2N; same sizing and caps as System 1. Optional whipsaw stop variant: N/2 stop (0.5% risk) per unit, re-entering if price returns to the original entry; earlier stops are not moved.
- **Limitations:** Gives back 20-100% of open profit before the 20-day exit triggers. Can go months or a year or two without a winning period. The whipsaw variant has many more losers and a lower win rate.
- **Where:** p. 88, p. 286, p. 287, p. 292, p. 295, p. 300

### Donchian Trend (simplified Turtle)

- **Edge:** A 20-day breakout plus a long-term trend filter that removes counter-trend breakouts. These are the breakouts that caused large adverse moves and rarely continued.
- **Signals:** Longs only if the 25-day EMA is above the 350-day EMA; shorts only if below. Enter on the 20-day breakout. Exit on the opposite 10-day breakout or a 2-ATR stop. (Chapter 5's E-ratio tests used a 50/300-day moving-average filter.)
- **Parameters:** 20 / 10 days; 25/350 EMA filter; 2 ATR stop; sizing 0.5% of equity per ATR in Chapter 10 tests; 27 liquid US futures, Jan 1996 to Jun 2006.
- **Limitations:** The weakest of the six Chapter 10 systems: CAGR 29.4%, MAR 0.80, longest drawdown length. The overnight shock of 1987 produced a 65% drawdown in testing.
- **Where:** p. 95, p. 98, p. 121, p. 166, p. 170

### Donchian Trend with 80-day Time Exit

- **Edge:** Shows that an entry with edge can generate all of a system's profit; a time exit often leaves before a trend breaks down.
- **Signals:** Same entry and trend filter as Donchian Trend. Exit 80 days after entry. No stop.
- **Parameters:** Hold 80 days; no stop (stops of 10 ATR or wider performed about the same as none).
- **Limitations:** Highest max drawdown of the group (43.6%). Results came from one 10.5-year sample.
- **Where:** p. 167, p. 171, p. 172

### Bollinger Breakout

- **Edge:** Volatility-channel breakout on a long moving average captures major trends.
- **Signals:** Bands = 350-day MA of closes ± 2.5 standard deviations of closes. Go long (short) on the open after a close above (below) the band. Exit when the close crosses back through the MA. Optimized variant: entry 2.4 standard deviations, exit threshold -0.8 standard deviations.
- **Parameters:** MA 350 (optimum range 150-500), entry 2.5 SD (MAR peaked at 2.4), exit 0 SD (peaked at -0.8). Rolling optimal parameters fell between MA 260-290, entry 1.7-1.8 and exit -0.5 to -0.8.
- **Limitations:** Optimized parameters overstate live results. Scrambling to 250 days / 0.0 cut R-cubed from 3.67 to 2.18. Optimal parameters drift from period to period.
- **Where:** p. 164, p. 191, p. 193, p. 195, p. 224, p. 225

### ATR Channel Breakout

- **Edge:** An asymmetric volatility channel around a long moving average catches strong trends.
- **Signals:** 350-day MA of closes; upper band = MA + 7 ATR; lower band = MA - 3 ATR. Go long (short) on the open after a close above the upper (below the lower) band. Exit when the close crosses the MA.
- **Parameters:** 350-day MA, +7 / -3 ATR; 0.5% equity per ATR.
- **Limitations:** Max drawdown about 40%. Its MAR depends heavily on the test end date.
- **Where:** p. 163, p. 170

### Dual Moving Average

- **Edge:** A very slow, always-in-the-market trend system; simple and robust.
- **Signals:** Long when the 100-day MA is above the 350-day MA, short when below. Reverse on each cross. No stops.
- **Parameters:** 100 / 350 days.
- **Limitations:** Large deterioration out of sample: CAGR fell 15.1% and max drawdown rose from 31.8% to 47.2% when the test was extended to Nov 2006. Adding any stop made results worse in testing.
- **Where:** p. 168, p. 172, p. 175

### Triple Moving Average

- **Edge:** Trades only in the direction of the major trend.
- **Signals:** Enter on the 150/250 MA crossover, only when both are on the same side of the 350-day MA. Exit when the 150 crosses back through the 250. No stops.
- **Parameters:** 150 / 250 / 350 days.
- **Limitations:** Did worse than the simpler dual MA. Max drawdown rose from 31.3% to 42.3% with five more months of data.
- **Where:** p. 169, p. 171, p. 175

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| over 80 percent per year | Average annual return of the Turtles | Turtle program, over four and a half years | live | p. 21 |
| $78,000 | Author's gain on the February 1984 heating oil trade | Practice account with a 3-contract unit, 12 contracts at most; about three times any other Turtle's gain | live | p. 15, p. 71 |
| $31 million | Profits the author reportedly made for Dennis | As reported by Stanley Angrist in the Wall Street Journal (foreword) | live | p. 12 |
| E70 = 1.20 | E-ratio of a 20-day breakout entry | 28 US futures, Jan 1, 1996 to Jun 30, 2006 | backtest | p. 95, p. 96 |
| 1.33 | E70 of breakout plus the 50/300 MA trend filter | Same data; E120 about 1.6 | backtest | p. 98 |
| 1.27 | E70 of random entries with the trend filter only | 70,000 random entries | backtest | p. 98 |
| E5 = 1.01, E10 = 1.005, E50 = 0.997 | E-ratio of random coin-flip entries | Last 10 years, average of 30 tests | backtest | p. 94, p. 95 |
| 3,746 | Number of losing trades | Donchian Trend, 22-year test; versus 1,854 winners | backtest | p. 86 |
| 43.7 percent | Average compounded growth | Donchian Trend, $100,000, Jan 1996 to May 2006; 38 percent drawdown | backtest | p. 114, p. 115 |
| 65 percent | Overnight drawdown | Donchian Trend test 1984 to end of 1987, around the October 1987 rate gap | backtest | p. 121, p. 124 |
| $11 million | Overnight loss on a $20 million Dennis account | Day after Black Monday 1987; short eurodollars and T-bills when Eurodollar gapped from 90.64 to 92.85 | live | p. 120 |
| 40 to 60 percent | Single-day equity loss of Turtle accounts | Day after the October 1987 crash, accounts loaded short in interest-rate futures | live | p. 283 |
| 1.22 | MAR ratio (month-end) | Donchian Trend Jan 1996 to Jun 2006; CAGR 27.38 percent, drawdown 22.35 percent; peak-to-trough by day gives 0.99 | backtest | p. 131, p. 132 |
| 57.8% | CAGR, Dual MA | Table 10-1, Jan 1996 to Jun 2006; MAR 1.82, Sharpe 1.55, max drawdown 31.8% | backtest | p. 170, p. 171 |
| 51.8% | CAGR, Bollinger CBO | Table 10-1; MAR 1.52, Sharpe 1.52, 130 trades, 54.6% winners, max drawdown 34.1% | backtest | p. 170, p. 171 |
| 57.2% | CAGR, Donchian with time exit | Table 10-1; MAR 1.31, max drawdown 43.6% | backtest | p. 170, p. 171 |
| 29.4% | CAGR, Donchian Trend | Table 10-1; MAR 0.80, Sharpe 0.99, 39.7% winners | backtest | p. 170, p. 171 |
| 48.4% | Change in Dual MA max drawdown | Extending the test from Jun 2006 to Nov 2006 (31.8% to 47.2%) | backtest | p. 175 |
| 16.9 percent | Best annual return of 100 random-entry systems | Coin-flip entry, 20-120 day time exit, Ch. 10 data; worst lost 20 percent per year | backtest | p. 185 |
| 53.3 percent | Best return of random entries with trend filter | Best of 100 tests; MAR 1.58, max drawdown 33.6 percent; average 32.46 percent | backtest | p. 185, p. 186 |
| 71.4 percent | Best random-entry return over 3.5 years | Jan 2003 to Jun 2006, MAR 2.07; 17 of 100 random tests beat Bollinger's MAR of 1.54 | backtest | p. 189 |
| 54.5 percent | Bollinger return with optimized 2.4 SD entry | Versus 28.2 percent at 3.0 SD; same drawdown | backtest | p. 191, p. 193 |
| 0.74 to 1.17 | MAR improvement from an overfit drawdown-scaling rule | Dual MA with 90% size cut at 38% drawdown; collapses below a 37% threshold | backtest | p. 200, p. 201 |
| 58.2 percent | Return from an overfit seasonal size-cut rule | Selected from 4,000 tests; true system 41.4 percent | backtest | p. 203, p. 204 |
| –8.6% | Average change in CAGR% versus –1.4% for RAR% | Six systems, test extended from Jun 2006 to Nov 2006 | backtest | p. 217 |
| –16.2% | Average change in MAR versus –8.0% for R-cubed | Same extension | backtest | p. 218 |
| 3.67 to 2.18 | R-cubed after parameter scrambling | Bollinger Breakout, 350/-0.8 moved to 250/0.0 | backtest | p. 224 |
| 38.2 percent | RAR% of the long half of Bollinger Breakout | Short half 14.5 percent; combined 61.2 percent with R-cubed 5.20 | backtest | p. 246, p. 247 |
| $14 million | Profit on the missed coffee trade | 1985-86, 412 contracts on a $5 million account (280 percent return); reconstruction | backtest | p. 241, p. 242 |
| $100,000 | Minimum capital for a diversified long-term futures trend system | Author's guideline | argument | p. 246 |
| 16.88 | Computed unit size | Heating oil, Dec 2002, $1M account, N 0.0141; truncated to 16 | argument | p. 281 |

## Limitations

- Nearly all the performance figures are the author's backtests on one futures portfolio over about 10.5 years (1996-2006), run with his own software company's tools. The figures are inconsistent across chapters: the Donchian CAGR appears as 43.7%, 27.38% and 29.4%, and the Dual MA baselines differ between chapters. (p. 114, p. 131, p. 170, p. 201)
- Trading costs and slippage are not explicitly stated for the Chapter 10 tests, and contract-roll methodology is only sketched. (p. 163, p. 299)
- The Turtles' live record is reported only in aggregate (over 80% per year). Many Turtles failed, and the selection process (13 picked from over 1,000 applicants) limits any claim that trading can be taught. (p. 17, p. 21, p. 74, p. 300)
- The author reports that breakout edges have decayed since 1983 because of trader effects. Five extra months of data cut CAGR by up to 15% and raised drawdowns by up to 48%. (p. 171, p. 175)
- The Turtle rules carry gap and correlation shock risk. Stops gave no protection in October 1987, when accounts lost 40-60% in one day. (p. 120, p. 145, p. 283)
- Coarse contract granularity in small accounts weakens volatility-based diversification ($100k gives 1 contract per unit in the heating oil example). (p. 282)
- Even robust measures, parameter scrambling and Monte Carlo only approximate the future. Monte Carlo inherits the biases of the backtest it starts from. (p. 223, p. 231, p. 233)
- The author describes placing fake opposite orders to improve fills. That is spoofing-type conduct, now prohibited in US futures markets; this note is the summarizer's, not the book's. (p. 183, p. 184)
- Rules that trigger rarely (seasonal patterns, bubble endings) can never build adequate samples. Fewer than 20 trades means a large error, and several hundred are preferred. (p. 203, p. 221, p. 222)

## Quotes

> "emotional and psychological strength are the most important ingredients in successful trading" (p. 71)

> "Smoothness does not equal risk!" (p. 129)

> "Thus, it is not entry risk that causes drawdowns for trend followers; it is giving back profits." (p. 174)

## Glossary

- **Loaded**: Holding the maximum units allowed at a risk level (4 in one market; 12 = completely loaded).
- **Unit**: A position block sized so that 1N equals 1% of equity.
- **N**: 20-day exponential average of true range (Turtle ATR).
- **Donchian channel**: Highest high and lowest low over the preceding N days, used for breakout entries and exits.
- **MAE / MFE**: Maximum adverse / favourable excursion of a trade after entry.
- **RAR%**: Regressed annual return: annualised slope of the best-fit line through the equity curve.
- **R-cubed**: RAR% divided by the length-adjusted average of the five largest drawdowns.
- **MAR ratio**: CAGR divided by maximum drawdown.
- **CAGR%**: Compound annual growth rate between start and end equity.
- **System death**: A previously profitable system turning unprofitable, often because of poor testing or crowding.
- **Cliff**: A sharp change in performance from a tiny parameter change; a sign of overfitting.
- **Parameter scrambling**: Shifting parameters 20-25% off their optimum to preview live degradation.
- **Whipsaw stop**: Alternative Turtle stop at N/2 per unit, with re-entry if price returns to the entry.
- **Bounce**: Random short-term oscillation used to place limit orders favourably.
- **Trader effects**: Edge decay caused by other participants exploiting the same pattern.
- **Disposition effect**: The tendency to sell winners early and hold losers.
- **Notional account**: Equity figure used for sizing that can be cut after losses regardless of actual cash.
