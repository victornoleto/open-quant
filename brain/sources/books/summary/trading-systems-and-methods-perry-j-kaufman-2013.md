---
id: book-trading-systems-and-methods-perry-j-kaufman-2013
title: "Trading Systems and Methods (Fifth Edition)"
authors: "Perry J. Kaufman"
year: "2013"
topics: ["trend-following", "systematic-trading", "backtesting", "backtest-overfitting", "risk-management", "position-sizing", "technical-analysis", "portfolio-construction"]
source: {"pdf": "trading-systems-and-methods-perry-j-kaufman-2013.pdf", "sha256": "76fb56032e9974cfcc004676c4b012a160a3d77fc8d1cea89cc77989969e5d6b", "pages": 1232}
distilled: {"date": "2026-12-04", "input_sha256": "31d29aff31514e02036ad733611e0c69d1bc549f2b2d983d61c9a2d9f1eeb5d3", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 29, "cost_usd": 11.8261, "input_tokens": 1428259, "output_tokens": 446613, "seconds": 2875.643}
alerts: ["number '2.80' (Profit factor, 20-40-80 three-MA crossover) does not appear in the input", "number '34,781' (Net P/L, high-volatility exit with re-entry) does not appear in the input", "number '2.26' (Profit factor, MA with fade) does not appear in the input", "number '16043' (Average profit across tests with std-dev trailing stops) does not appear in the input", "number '8.28' (Return/risk ratio, Martingale within trend, cap 8) does not appear in the input", "number '$268' (Average profit per trade, midday S/R system) is not on p. 754 or the page next to them", "number '$703' (Profit per contract, Momentum Pinball) is not on p. 766 or the page next to them"]
---

# Trading Systems and Methods (Fifth Edition)

Perry J. Kaufman, 2013

## TL;DR

- Market noise, measured with the efficiency ratio (net move divided by the sum of absolute moves), tells you which style to use. Low-noise markets (short-term rates, bonds, FX, energy) reward trend following. High-noise markets (equity indexes, most single stocks, grains) reward mean reversion or short holds. Across 17 futures, average 65-day ER lined up with the profit factor of a 65-day moving average system. (p. 30, p. 33, p. 1090, p. 1091)
- Basic trend methods all earn roughly the same when the market trends: moving average, exponential smoothing, weighted average, regression slope and N-day breakout. They differ mainly in trade count, win rate and risk per trade. Slower periods (about 50–80 days) beat fast ones in most markets, and the market chosen matters more than the method. (p. 365, p. 369, p. 978, p. 983)
- Judge robustness by the share of all parameter tests that are profitable and by the average across reasonable ranges, not by the best single run. Reserve out-of-sample data and use it once only. Space test values unevenly (a 2-day step is not a 50-day step). Expect live results to be roughly half of in-sample. (p. 937, p. 939, p. 963, p. 996)
- Price shocks are the weakest point of backtests. Optimizers pick parameters that happened to be on the right side of rare jumps, which inflates profit and hides risk. Measure shocks (e.g., true range greater than 3–5× the lagged ATR), assume no more than half of them will go your way, and keep time in the market low, since being out is the only full defense. (p. 646, p. 990, p. 1013, p. 1048)
- Size every position to equal risk (investment divided by the dollar value of ATR or volatility), scale the portfolio to a target volatility (the book uses 12%), and stabilize volatility with a lagged scaling factor. Volatility filters help: taking only lower-volatility entries, and exiting on extreme one-day moves then re-entering, both improved simple MA systems in the book's tests. (p. 72, p. 251, p. 884, p. 885, p. 1162, p. 1164)
- Correlations jump toward 1 in a crisis, so diversification and VaR fail exactly when they are needed. Stress tests, capped leverage, fewer days in the market and uncorrelated strategy types are the defenses. (p. 1012, p. 1063, p. 1066, p. 1125)

## Key concepts

### Efficiency ratio (fractal efficiency) as a noise measure

- **Definition:** Absolute net price change over n periods divided by the sum of absolute one-period changes over the same n. Values near 1 mean a clean trend; values near 0 mean noise. It is separate from volatility.
- **Intuition:** A drunken walk and a straight line can share endpoints, but the walk covers far more distance. More noise means more false trend signals.
- **When to use:** Choosing between trend and mean-reversion per market, adapting trend speed (KAMA), and ranking markets by maturity or tradability.
- **Where:** p. 30, p. 32, p. 801, p. 1090

### Conservation of capital (trend profile)

- **Definition:** Trend systems win only about 30–40% of trades but cut losses fast and hold winners much longer. They rely on a fat right tail of long directional runs.
- **Intuition:** Return distributions have more long runs than a random walk predicts. A few large trend trades pay for many small whipsaws.
- **When to use:** Setting expectations (long losing streaks are normal), and recognizing that profit targets and tight stops cut the fat tail.
- **Where:** p. 330, p. 332, p. 339, p. 1033

### Event-driven vs time-driven trends

- **Definition:** Breakout, swing and point-and-figure methods react to price levels and signal immediately on a large move. Moving averages and regression depend on time, so one jump rarely flips them, and they lag.
- **Intuition:** Breakouts are more reliable per trade but carry very large initial risk (the N-day high minus the N-day low). MAs take many small losses but lose less per trade.
- **When to use:** Matching a system to your risk tolerance and preferred holding period.
- **Where:** p. 242, p. 362, p. 369, p. 981

### Robustness via percent of profitable tests

- **Definition:** Share of all parameter combinations over reasonable, pre-set ranges that are profitable, plus the average and standard deviation of all results. The book suggests above about 70% as a good threshold.
- **Intuition:** You cannot know which parameter set will be best next, so expect the average, not the peak.
- **When to use:** Accepting or rejecting a strategy-market pair. A new rule counts as an improvement only if it raises the average without raising dispersion.
- **Where:** p. 963, p. 965, p. 983, p. 999

### Out-of-sample discipline and feedback

- **Definition:** Hold back data (alternating random segments fixed in advance are the most robust split) and test on it only once. Fixing rules after seeing out-of-sample results is feedback and causes overfitting.
- **Intuition:** Every test overfits to some degree. The only check is data never seen during development.
- **When to use:** Any development cycle, including walk-forward. Windows must be long enough for the trend speed being tested, or the test will favor fast models.
- **Where:** p. 47, p. 936, p. 937, p. 938

### Price shocks and the volatility ratio

- **Definition:** Unpredictable large moves, identified when today's true range exceeds a multiple (about 3) of the ATR measured over a lagged window. Reactions after the shock (continuation or reversal) are tradable; the shock itself is not.
- **Intuition:** Backtests treat shocks as normal days, so selected parameters often 'predicted' them, understating risk.
- **When to use:** Stress-testing backtests, crisis management (take windfalls, often hold losers a few days), and event-trading studies.
- **Where:** p. 643, p. 646, p. 651, p. 990, p. 997

### Volatility-based position sizing and target volatility

- **Definition:** Size each position as investment divided by (ATR × big point value), or by annualized volatility. Scale the whole portfolio so the annualized standard deviation of returns matches a target (12% by default).
- **Intuition:** Equal dollars give unequal risk. Equal risk stops volatile assets dominating and stabilizes portfolio volatility.
- **When to use:** All multi-market or pairs portfolios. Recompute with a lag, and use a change threshold to limit turnover.
- **Where:** p. 72, p. 251, p. 373, p. 1070, p. 1162

### Adaptive trend speed (KAMA)

- **Definition:** Exponential smoothing whose constant is the efficiency ratio mapped between fast and slow limits and then squared. The line nearly stops in noise and speeds up in clean trends.
- **Intuition:** Slow down when noise is high, speed up when the move is efficient.
- **When to use:** Trend following across markets with different noise. KAMA had the best average profit factor among the adaptive methods compared.
- **Where:** p. 800, p. 801, p. 807

### Fade versus follow trade-off

- **Definition:** Trend systems give many small losses and few large wins. Mean-reversion systems give many small wins and few large losses. You can only lower risk by accepting more small losses or fewer opportunities.
- **Intuition:** Risk cannot be engineered away, only moved elsewhere.
- **When to use:** Designing exits, stops and profit targets that suit the strategy type.
- **Where:** p. 18, p. 886, p. 1033, p. 1035

### Seasonality requires a fundamental cause

- **Definition:** Calendar patterns (harvest lows, heating demand, holiday and month-end flows) are traded only when a physical or behavioral reason exists. Use cash or unadjusted data, and patterns at monthly resolution.
- **Intuition:** With enough combinations, spurious patterns always appear, and they fail when traded.
- **When to use:** Building seasonal filters or position biases, e.g., grains, energy, airlines, end-of-month equity flows.
- **Where:** p. 450, p. 490, p. 491, p. 504

### Liquidity and execution realism

- **Definition:** Fills at daily extremes are unlikely. Trend systems pay slippage, mean-reversion systems pay about half as much. Missed fills (unables) always cost profits and never reduce losses.
- **Intuition:** Short-term edges are small, so costs and unfilled orders decide whether they survive.
- **When to use:** Backtesting fast systems; set costs realistically, neither too low nor too high.
- **Where:** p. 758, p. 762, p. 887, p. 962

## Formulas

### Efficiency ratio

$$
ER_t = \frac{|P_t - P_{t-n}|}{\sum_{i=t-n+1}^{t} |P_i - P_{i-1}|}
$$

- $P_t$: closing price at t
- $n$: lookback period (8–10 days suggested for KAMA)
- **Use:** Measures noise relative to direction, from 0 (all noise) to 1 (straight trend).
- **Where:** p. 30, p. 1090

### Kaufman Adaptive Moving Average

$$
KAMA_t = KAMA_{t-1} + sc_t (P_t - KAMA_{t-1}),\quad sc_t = [ER_t(f - s) + s]^2,\ f = \tfrac{2}{n_{fast}+1},\ s = \tfrac{2}{n_{slow}+1}
$$

- $sc_t$: adaptive smoothing constant
- $n_{fast}, n_{slow}$: fastest and slowest equivalent periods (nominally 2 and 30)
- $ER_t$: efficiency ratio
- **Use:** Trend line that slows in noise; trade on changes in its direction, with a small filter.
- **Where:** p. 800, p. 801, p. 803

### Turtle unit size

$$
Unit = \frac{0.01 \times Equity}{L \times BPV},\quad L = \frac{1}{20}\sum_{i=1}^{20} TR_i
$$

- $L$: 20-day average true range
- $BPV$: big point value (dollars per full point)
- $TR$: true range
- **Use:** Equalizes risk across markets; stops at 2L.
- **Where:** p. 250, p. 251

### Volatility (target) scaling factor

$$
VF_t = \frac{\sigma_{target}}{\sigma_{ann,t-1}},\quad \sigma_{ann} = \mathrm{stdev}(r)\sqrt{252}
$$

- $\sigma_{target}$: target annualized volatility, e.g., 0.12
- $\sigma_{ann,t-1}$: lagged rolling annualized volatility of returns
- $r$: daily returns
- **Use:** Scales all positions to keep portfolio volatility near target.
- **Where:** p. 72, p. 1162

### Sharpe and information ratio

$$
SR = \frac{AROR - r_f}{\sigma_{ann}},\quad IR = \frac{AROR}{\sigma_{ann}}
$$

- $AROR$: annualized rate of return
- $r_f$: risk-free rate
- $\sigma_{ann}$: annualized standard deviation of returns
- **Use:** Primary risk-adjusted comparison; the book prefers the information ratio.
- **Where:** p. 78, p. 961, p. 1055

### Volatility ratio (price shock detector)

$$
VR_t = \frac{TR_t}{\frac{1}{n}\sum_{i=t-m-n+1}^{t-m} TR_i}
$$

- $TR_t$: today's true range
- $n$: averaging window, typically 60
- $m$: lag, typically 30
- **Use:** VR greater than 3 flags a significant news shock for event studies or testing.
- **Where:** p. 646, p. 651

### Relative volatility (lagged)

$$
RV_t = \frac{V_t(n)}{V_{t-n}(m)},\ m \ge 5n
$$

- $V_t(n)$: volatility over the most recent n periods
- $V_{t-n}(m)$: longer, non-overlapping lagged volatility
- **Use:** Detects abnormally high or low volatility for entry filters.
- **Where:** p. 874, p. 875

### Recovery from loss

$$
G_{req} = \frac{1}{1 - L} - 1
$$

- $L$: fractional loss
- $G_{req}$: gain required to recover
- **Use:** Shows why large drawdowns are hard to recover from (a 50% loss needs a 100% gain).
- **Where:** p. 1109

### Kelly growth objective

$$
G(f) = P\ln(1 + Bf) + (1 - P)\ln(1 - f)
$$

- $f$: fraction of capital risked
- $P$: probability of a win
- $B$: average win divided by average loss
- **Use:** Maximize over f for optimal fractional sizing; the book warns that f is unstable and understates intratrade risk.
- **Where:** p. 1110, p. 1111

### Risk of ruin (equal wins and losses)

$$
R = \left(\frac{1 - A}{1 + A}\right)^c,\quad A = P - (1 - P)
$$

- $P$: proportion of winning trades
- $c$: capital in betting units
- $A$: trader's advantage
- **Use:** Probability of losing all capital; more edge or capital lowers it.
- **Where:** p. 1092

### Drawdown probability (Wolberg)

$$
\Pr(DD \ge P\%) = \left(1 - \frac{P}{100}\right)^{2\mu/\sigma^2}
$$

- $\mu$: average fractional equity change per period
- $\sigma$: standard deviation of period returns
- $P$: drawdown size in percent
- **Use:** Checks whether a live drawdown is consistent with the tested profile (assumes normal returns).
- **Where:** p. 973

### Two-asset portfolio variance

$$
\sigma_R^2 = w_1^2\sigma_1^2 + w_2^2\sigma_2^2 + 2w_1w_2\rho_{12}\sigma_1\sigma_2
$$

- $w_i$: asset weights
- $\sigma_i$: asset return volatilities
- $\rho_{12}$: return correlation
- **Use:** Basis of mean-variance allocation and variance-covariance VaR.
- **Where:** p. 1061, p. 1128

### Chi-square test of actual vs expected performance

$$
\chi^2 = \sum \frac{(O - E)^2}{E}
$$

- $O$: observed value (e.g., % winning trades)
- $E$: expected value from testing
- **Use:** Decides whether live results deviate significantly from the backtest; above 6.64 is significant at 1% for 1 degree of freedom.
- **Where:** p. 1115

### Sample error

$$
e = \frac{1}{\sqrt{N}}
$$

- $N$: number of trades or observations
- **Use:** Rough reliability of test statistics; about 400 trades for 5% error.
- **Where:** p. 48, p. 49

## Strategies

### Single moving average, trendline direction

- **Edge:** Captures policy-driven macro trends and the fat tail of long runs; trading on the line's direction cuts whipsaws compared with price crossings.
- **Signals:** Buy when the n-day MA rises versus the prior day; sell short when it falls. Always in the market. Equivalent to n-day momentum (long if P_t > P_{t-n}).
- **Parameters:** Periods of about 40–80 days in most futures; 80-day was best or near best for many markets in a 1990–2011 test with $40 round-turn costs. Anticipate the close or use a precomputed stop price.
- **Limitations:** Win rate of about 30–35%, long losing streaks. Loses in noisy equity indexes, S&P, CADUSD, gold and grains. Fast periods lose after costs.
- **Where:** p. 335, p. 339, p. 388, p. 978, p. 979

### N-day breakout / Donchian 40-20

- **Edge:** Signals immediately on new extremes and is the most reliable trend method per trade.
- **Signals:** Buy when the high exceeds the prior N-day high; short when the low breaks the prior N-day low. The Donchian variant enters on a 40-day breakout and exits on a 20-day opposite extreme.
- **Parameters:** N around 55–80 days in the 1990–2011 test (average best about 57). Long-term version holds 2–3 trades per year per market.
- **Limitations:** Initial risk equals the N-day range and can be very large. Few trades, so statistics are unreliable. Use volatility-based sizing.
- **Where:** p. 242, p. 373, p. 981, p. 983

### Turtle-style breakout with volatility units

- **Edge:** Breakout trend capture with risk-equalized sizing and pyramiding.
- **Signals:** S1: 20-day breakout entry, 10-day exit; skip the entry if the prior S1 signal was profitable. S2: 55-day entry, 20-day exit. Add a unit per favorable move of L.
- **Parameters:** Unit = 1% of equity / (20-day ATR × BPV). Initial stop 2L. Maximum 4 units per market, 6 closely correlated, 10 loosely correlated, 12 net. Cut size 20% per 10% drawdown.
- **Limitations:** Published rules are incomplete and the degree of discretion is unknown. In a copper backtest S1 profited only in the early 1980s while S2 was steady.
- **Where:** p. 250, p. 251, p. 252

### Three-trend crossover (20-40-80)

- **Edge:** Trades only when trends of three speeds agree, which emphasizes direction and filters noise.
- **Signals:** Long when the shorter averages are above the longer ones in sequence; short in the reverse order. An alternative filter enters a crossover only if a fast third MA slopes in the trade direction.
- **Parameters:** 20, 40, 80 days (each about double the previous). Eurobund 1990–mid-2011.
- **Limitations:** A single test on a trending market. Two-MA crossovers were less robust than single trends across 17 markets.
- **Where:** p. 378, p. 379, p. 987

### MA with fade (enter against the fast trend)

- **Edge:** Fast trends lose consistently in noisy markets, so they can be faded as entry timing inside a profitable slow trend.
- **Signals:** Buy when the slow MA is up and the fast MA turns down; short when the slow MA is down and the fast turns up. Exit when the slow MA reverses.
- **Parameters:** Periods not stated. NASDAQ futures, 1991–2011.
- **Limitations:** Lower total profit than the plain MA. Fewer trades reduce statistical confidence.
- **Where:** p. 970, p. 971

### Low-volatility entry filter on a trend system

- **Edge:** Low-volatility entries give better reward to risk; extreme high-volatility entries add risk faster than return.
- **Signals:** 40-day MA trendline signals, entered only when the 20-day standard deviation of returns is below a threshold. Separately, exit when the one-day return exceeds a multiple of prior volatility, and re-enter in the same direction when volatility falls back.
- **Parameters:** Low thresholds optimized below 0.35 (Eurodollar 0.25). Exit factor 10 with re-entry at one-quarter of exit-day volatility (bonds 2000–2011).
- **Limitations:** In-sample optimized; thresholds inconsistent across markets. Euro FX total profit fell.
- **Where:** p. 883, p. 884, p. 885

### Opening range breakout with inside-day filter

- **Edge:** Breakouts from compressed ranges carry more follow-through; overnight holding adds profit per contract.
- **Signals:** Buy at open + threshold, sell at open − threshold, reverse on the opposite trigger, exit on the close (or hold overnight). Trade only after an inside day, or use thresholds = factor × ATR.
- **Parameters:** Crude 5-minute bars $0.05–$1.00/bbl (2009–2011). Volatility factor up to 2.0. Optional filter: 6-day historical volatility below 100-day.
- **Limitations:** No costs in tests. The inside-day filter cuts trades to about 10%. Fixed thresholds decay over time.
- **Where:** p. 759, p. 760, p. 762, p. 764

### Midday support/resistance (S&P intraday)

- **Edge:** Quiet midday favors reversals at the morning range extremes; new extremes after midday imply continuation into the close.
- **Signals:** After 12:00, close in the bottom 25% of the morning range: go long. Top 25%: go short. A break of the morning low or high reverses to the breakout direction. Positions may be carried overnight.
- **Parameters:** 15–30 minute bars, 12:00 local, 25% zones.
- **Limitations:** No costs and no optimization reported. Suits noisy markets; trending markets may need breakout only.
- **Where:** p. 754

### Price-shock reversal (intraday)

- **Edge:** Outsized bars are more often noise and partly revert.
- **Signals:** If a bar's true range exceeds 3× (opening bar) or 2× the same-bar 100-day average and the bar closes in its top 20%, short next open; bottom 20%, buy. Use no stop for 2 bars, then stop beyond the three-bar extreme. Exit on the close.
- **Parameters:** Gold 20-minute bars; bonds with factor 2.5.
- **Limitations:** Described as unsophisticated; profitability stated without figures. Shock fills are poor.
- **Where:** p. 775, p. 776

### Fade the opening gap (S&P)

- **Edge:** The open is the likeliest time for the daily high or low, and gaps in noisy markets tend to revert intraday.
- **Signals:** After a gap of at least 0.50%, buy a gap down (sell a gap up) at the chosen signal bar. Stop-and-reverse at the day's extreme as of entry. Exit on the close.
- **Parameters:** S&P big contract, 30-minute bars, 2000–May 2011.
- **Limitations:** Very small profit per trade and no costs. Needs a volatility filter. Works worst in rates.
- **Where:** p. 717, p. 772, p. 773

### December corn seasonal short

- **Edge:** New-crop futures discount a normal crop by June; pre-harvest weakness is persistent.
- **Signals:** Sell December corn at end of February; exit at end of July. (The long from end of July to end of October was inconsistent.)
- **Parameters:** December contract only, 1990–2010.
- **Limitations:** Hindsight selection. Nonseasonal years (drought, export shocks) cause large losses. Currency moves can mask the pattern.
- **Where:** p. 484, p. 485, p. 487

### Holiday and month-end equity effects

- **Edge:** Fund flows and positioning before holidays and around month-end.
- **Signals:** Holiday: buy two days before a major holiday, exit the day before. Month-end: buy on the last or second-to-last day, exit on the fourth trading day of the new month.
- **Parameters:** Stock index / S&P futures; month-end also on bonds.
- **Limitations:** Edge has weakened since about 1975; individual months can reverse sharply.
- **Where:** p. 499, p. 500, p. 749

### 2-day RSI mean reversion (S&P)

- **Edge:** Short-term index noise reverts; behavior flipped from continuation to reversal around 1998.
- **Signals:** Buy at the next close when the 2-day-change RSI drops below 10; short above 90; exit one day later. Scale in: 100/75/50/25% at RSI <5/<10/<15/<20, mirrored for shorts.
- **Parameters:** Overlapping 2-day changes; S&P.
- **Limitations:** Regime-dependent (pre-1998 it was a trend signal). One-day trades are very cost-sensitive.
- **Where:** p. 409, p. 410

### Pairs stress indicator

- **Edge:** Short-term relative divergence between fundamentally linked assets reverts.
- **Signals:** Take the difference between the raw stochastics of the two legs, then a stochastic of that difference. Above about 95: short leg 1, buy leg 2. Below 5: reverse. Exit near neutral.
- **Parameters:** Raw stochastics over n days. Leg size = fixed $ / dollar value of 20-day ATR.
- **Limitations:** Mean-reverting only over a few days. Volatility jumps (e.g., 2008) can cause catastrophic losses; needs a low-volatility filter.
- **Where:** p. 604, p. 605, p. 606, p. 630

### Currency carry (forward bias)

- **Edge:** Money flows to the highest real yield, so high-yield currencies tend to beat the forward discount.
- **Signals:** At month-end, go long currencies whose 3-month rate exceeds the US rate and short those below it. Rebalance monthly with volatility sizing.
- **Parameters:** CME futures: EUR, CHF, CAD, AUD, GBP, MXN, JPY versus USD.
- **Limitations:** Small differentials versus large FX moves. Concentrated in the funding currency. Emerging markets add sharp adverse moves.
- **Where:** p. 616, p. 617, p. 618, p. 619

### Entry timing: wait, average in, or RSI

- **Edge:** Fresh trend signals often retrace; a better entry or averaging lowers risk.
- **Signals:** After an 80-day MA signal, wait for a pullback threshold (force entry on day 5), average in 5 units spaced 1–5 days apart, or enter when the 8-day RSI is below 30 (above 70 for shorts).
- **Parameters:** Bonds, e-mini S&P, gold, 1990–mid-2011. A 2-day spacing improved all three markets.
- **Limitations:** Missed runaway trades. Untested on fast trends and mean-reversion systems.
- **Where:** p. 1096, p. 1097, p. 1098, p. 1100

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 121042 | Average best net profit per market ($), simple MA | 17 futures, periods 2–80 days, 1990–mid-2011, $40 costs; PF 1.52, 55% of tests profitable | backtest | p. 978, p. 983 |
| 2.59 | Average profit factor, N-day breakout | Same 17-market test; regression slope 1.94, MA 1.52, LWA 1.41 | backtest | p. 983 |
| 34.7% | Winning percentage, 40-day MA | NASDAQ 100 futures, 10 years to Feb 2011; 150 trades, win/loss ratio 2.22 | backtest | p. 339 |
| 66.7% | Total return, Golden Cross (50/200-day) | SPX, 11 years from mid-1999, vs passive −7.8%; futures version 36.7% | backtest | p. 374 |
| 2.80 | Profit factor, 20-40-80 three-MA crossover | Eurobund 1990–mid-2011, 42 trades, vs 1.11 for the 40-day MA | backtest | p. 379 |
| 1.143 | Information ratio, low-volatility entry filter | Eurodollar 40-day MA; high-volatility filter gave 0.867 | backtest | p. 884, p. 885 |
| 34,781 | Net P/L, high-volatility exit with re-entry | US 30-year bonds 2000–Jul 2011, 40-day MA; no exits 4,500 | backtest | p. 885 |
| 2.26 | Profit factor, MA with fade | NASDAQ futures 1991–2011; plain MA 1.51; 72 vs 212 trades | backtest | p. 971 |
| 16043 | Average profit across tests with std-dev trailing stops | US bonds 2000–2011, MA 10–100; no stop averaged 2316 | backtest | p. 1080 |
| 8.28 | Return/risk ratio, Martingale within trend, cap 8 | Eurodollars 2000–mid-2011, 60-day MA; MA alone 6.67 | backtest | p. 1027 |
| 1.38 | Information ratio after volatility stabilization | Mixed systematic portfolio, about 17 years; original 1.27; target 12% | backtest | p. 1164 |
| $268 | Average profit per trade, midday S/R system | S&P futures Jan 2000–mid-May 2011, 8,404 trades, no costs | backtest | p. 754 |
| $703 | Profit per contract, Momentum Pinball | e-mini S&P 2000–May 2011, 1734 trades, no costs | backtest | p. 766 |
| 880% | Return, pre-holiday strategy | Stocks 1928–1975; 70% profitable; long on other days lost 41% | backtest | p. 500 |
| 81.4 | % correct, McGinley January indicator | DJIA signals since 1942 (S&P 82.1) | backtest | p. 503 |
| 1.53 | Average profit factor, KAMA | 16 futures 1990–Jul 2011; MAMA 1.36, correlation 1.22, VIDYA 1.17 | backtest | p. 807 |
| 18.6% | Annualized S&P volatility from daily returns | 1990–2010; 15.3% from monthly data, showing monthly understates risk | backtest | p. 73 |
| 7 or 8 | Kurtosis of daily returns signaling overfitting | Diagnostic threshold for system tests | argument | p. 63 |
| 50% | Typical out-of-sample return relative to in-sample | Author's rule of thumb | argument | p. 937 |
| 49.46% | Annualized return of GA-optimized strategy portfolio | 19 NASDAQ 100 strategy streams, May 1995–Jun 2002, in-sample | backtest | p. 1161 |
| 0.42 | Correlation of weekly P/L, oil/gold ratio trend vs single-market trends | 40-week MA, from 2000 | backtest | p. 625 |

## Limitations

- Most performance figures are single-period in-sample backtests without transaction costs, often on one market. Many tables report only closed-trade profit factor, which ignores open drawdowns. (p. 336, p. 978, p. 1080)
- Back-adjusted continuous futures distort old price levels (they can go negative), so percentage calculations, seasonal returns and historic support/resistance levels on them are invalid. (p. 342, p. 450, p. 914)
- Short-term edges (gaps, weekday patterns, opening range breakouts) are small per trade, decay as markets mature and noise rises, and are highly sensitive to slippage and unfilled orders. (p. 178, p. 353, p. 730, p. 762)
- Many chart, Elliott, Gann, astrology and candlestick methods are presented without systematic tests, or with anecdotes only. The book's own key-reversal and Gann-style results were weak or untested. (p. 130, p. 679, p. 691, p. 697)
- Optimization over data containing price shocks selects parameters that dodged them, understating risk. The crude oil 1990–91 example shows the optimal period jumping between tests. (p. 992, p. 993, p. 995)
- VaR, correlation-based diversification and mean-variance allocation fail in crises when correlations go to 1. Mean-variance also misprices intermittent trading returns (days with no position). (p. 1063, p. 1125, p. 1136)
- The extracted text contains numerous formula and table errors (e.g., the risk-of-ruin example, missing radicals in annualization, Dogs-of-the-Dow yield direction). Formulas need verification against the print. (p. 72, p. 666, p. 1092)
- Walk-forward testing with short windows biases toward fast models; the out-of-sample data can only be used once. (p. 938, p. 939)

## Quotes

> "There is no best system, only trade-offs." (p. 369)

> "You cannot fix anything once you have used the out-of sample data." (p. 937)

> "There is no diversification during a crisis." (p. 1122)

## Glossary

- **Profit factor**: Gross profits divided by gross losses; below 1.0 is a net loss.
- **Information ratio**: Annualized return divided by annualized standard deviation of returns (Sharpe ratio without the risk-free rate).
- **Back-adjusted series**: Continuous futures built by shifting older contracts by the roll-date price gap so no artificial jumps appear.
- **Average true range (ATR)**: Average of the daily maximum of high−low, high−previous close and previous close−low.
- **Free exposure**: Small profit gained by entering just ahead of crowded order levels (round numbers, breakouts) before followers push price.
- **Unables**: Signals that cannot be executed near the system price in fast markets, which systematically reduce profits.
- **Step-forward (walk-forward) test**: Repeated optimization on a rolling window, applied to the following unseen period, with the out-of-sample results accumulated.
- **Price shock**: An unpredictable, unusually large price move from news; flagged when true range is several times the lagged ATR.
- **Conservation of capital**: Trend profile of many small losses and few large gains with a low win rate.
- **Convenience yield**: Benefit of holding the physical commodity, reflected in the futures–spot difference beyond financing cost.
- **TPO (time-price opportunity)**: Market Profile unit marking each price traded in a half-hour period, used to define the value area.
- **Volatility stabilization**: Continually rescaling positions by target volatility divided by lagged realized volatility.
