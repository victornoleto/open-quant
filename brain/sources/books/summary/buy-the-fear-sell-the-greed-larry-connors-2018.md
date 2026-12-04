---
id: book-buy-the-fear-sell-the-greed-larry-connors-2018
title: "Buy the Fear, Sell the Greed: 7 Behavioral Quant Strategies for Traders"
authors: "Laurence A. Connors (Connors Research, LLC)"
year: "2018"
topics: ["mean-reversion", "behavioral-finance", "volatility", "technical-analysis", "systematic-trading", "options", "risk-management", "trend-following"]
source: {"pdf": "buy-the-fear-sell-the-greed-larry-connors-2018.pdf", "sha256": "6731441878b9c455fffda03a71488dfb21b53dcc736e644c304475d21c1d4914", "pages": 214}
distilled: {"date": "2026-12-04", "input_sha256": "b0559790a0c8ccaa4c3d915e4999a0b790d6847d4a8b36d97cf8b8024081f756", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 4, "cost_usd": 0.9991, "input_tokens": 108719, "output_tokens": 37501, "seconds": 268.282}
---

# Buy the Fear, Sell the Greed: 7 Behavioral Quant Strategies for Traders

Laurence A. Connors (Connors Research, LLC), 2018

## TL;DR

- The book argues that short-term edges in stocks and ETFs come mostly from behavior, chiefly fear and to a lesser degree greed, rather than from technical or fundamental analysis. Buying at measurable fear extremes in uptrends, defined by price above the 200-day SMA and a short-period RSI or ConnorsRSI oversold, has historically given win rates above 80-90% with holds of 3-7 days. (p. 15, p. 21, p. 32)
- RSI PowerZones on SPY (above the 200-day SMA, 4-period RSI under 30, add a unit under 25, exit when RSI(4) closes above 55) shows 202 trades, 90.59% winners and a 1.73% average gain over 1993-2017. The 2009-2017 period after publication was stronger than the earlier period. (p. 33, p. 34, p. 35)
- VXX loses value structurally: contango roll costs about 4% a month, and implied volatility has been above realized volatility more than 80% of the time. Short VXX on short-term overbought spikes (Vol Panics) or on a 10/30 moving-average downtrend (Trend). Use deep in-the-money puts or long calls to fix the risk, because short squeezes and overnight gaps can exceed 100%. (p. 79, p. 81, p. 89, p. 99, p. 104)
- Scaling in with rising weights (1-2-3-4 or 2-3-5) as fear deepens raises win rates. TPS on SPY reached 94.79% (1-2-3-4), and the Vol Panics 1-2-3-4 version reached 97.12%. The trade-off is smaller average gains and open-ended risk on the tranches added last. (p. 93, p. 135, p. 149)
- Where fear shows up changes the edge. Fear that builds over several days beats a single bad day, gaps down help, and intraday panic is among the best entries (Terror Gaps, Trading New Highs pullbacks). Fear inside bull markets reverses more reliably than fear in bear markets. (p. 25, p. 157, p. 164)
- Results exclude commissions and slippage, and the backtests use no stops. The author warns that stops are only partial insurance against gaps and recommends fixed-risk option structures and controls on correlated signals. (p. 20, p. 23, p. 186, p. 196)

## Key concepts

### Fear-driven mean reversion

- **Definition:** Panicked holders sell at any price and leave a liquidity hole. Prices recover once the selling stops, not when buyers rush in.
- **Intuition:** Following DeMark, a bottom forms when the last seller has sold. Buyers come back gradually and at higher prices, so whoever buys near peak fear captures most of the move.
- **When to use:** Liquid equity indexes and ETFs that sit in an uptrend and show several days of selling, especially when a widely publicized story or an authority figure is driving it.
- **Where:** p. 30, p. 31, p. 48, p. 165

### 200-day SMA regime filter

- **Definition:** Only go long when price is above its 200-day simple moving average, and only short when it is below.
- **Intuition:** Fear is shorter-lived in bull markets, so a reversal is more likely when the long-term trend is up.
- **When to use:** As the regime gate for RSI PowerZones and TPS.
- **Where:** p. 21, p. 24, p. 133, p. 144

### Short-period RSI

- **Definition:** Wilder's RSI computed over 2-4 periods instead of the default 14, which makes it track short-term swings.
- **Intuition:** Extreme readings measure fear or greed. Useful rules of thumb: RSI(2) below 10 is oversold and above 90 overbought.
- **When to use:** Timing short-term entries and exits in equity indexes.
- **Where:** p. 22, p. 208

### ConnorsRSI (CRSI)

- **Definition:** A composite oscillator from 0 to 100: the average of RSI(Close,3), a 2-period RSI of the up/down streak length, and the 100-day percent rank of the one-day return.
- **Intuition:** It reaches extremes less easily than plain RSI. Averaging lets one strong component make up for a slightly weak one, a 'majority rules' blend.
- **When to use:** Defining rare extremes in CRASH, Trading New Highs and Terror Gaps.
- **Where:** p. 23, p. 207, p. 213

### VXX structural decay

- **Definition:** VXX is always long front-month VIX futures and rolls them under contango (F1 < F2). The futures it holds are also usually priced above the volatility that later occurs.
- **Intuition:** Each roll sells low and buys high, and the holder keeps paying an insurance premium. The book's directional prior is that the path of least resistance is down.
- **When to use:** Gives a directional prior for the short-VXX strategies.
- **Where:** p. 74, p. 78, p. 81, p. 82

### Know your counterparty

- **Definition:** The author names five VXX buyer types: asset-gathering advisors, uninformed retail, fearful hedgers, bearish speculators and gamblers.
- **Intuition:** Trading against uninformed, fearful or gambling money gives a behavioral edge.
- **When to use:** When judging whether an edge is likely to persist.
- **Where:** p. 83, p. 87, p. 175

### 52-week high anchoring

- **Definition:** Following George and Hwang (2004), nearness to the 52-week high predicts returns, and the high works as an anchor. A panic pullback soon after a new high tends to rebound.
- **Intuition:** Breakout buyers and informed sellers meet at the high. A failed breakout turns into panic, the stock gets cheaper while the business is unchanged, and smart money comes back.
- **When to use:** Buying deep intraday pullbacks within 20 days of a 52-week high.
- **Where:** p. 116, p. 118, p. 128

### Scale-in by tranches

- **Definition:** Build a position in rising fractions (10/20/30/40 or 20/30/50), adding each time price closes beyond the previous entry.
- **Intuition:** The largest tranche goes in at peak fear or greed. Most trades never reach full size, which raises the win rate but lowers the average gain.
- **When to use:** Index ETF reversion (TPS) and Vol Panics.
- **Where:** p. 91, p. 131, p. 149

### Overfitting check

- **Definition:** Reject a rule that has no economic rationale (arbitrage, structural inefficiency or repeatable behavior) or whose results collapse when a neighboring parameter is used.
- **Intuition:** In the author's made-up Red Sox example, a win by exactly three runs gives 80% accuracy, but four runs gives 50% and two runs 45%.
- **When to use:** Vetting any mined strategy.
- **Where:** p. 29, p. 30

### Fixed-risk trade construction

- **Definition:** Express the directional view with options (deep in-the-money puts, risk reversal credit/debit spreads, protective out-of-the-money puts) so that the maximum dollar loss is known in advance.
- **Intuition:** Short stock carries open-ended risk, and stops fail on gaps. Options cap the loss and can produce asymmetric payoffs.
- **When to use:** CRASH, the VXX strategies, TPS, and setups where a large move is expected soon.
- **Where:** p. 71, p. 99, p. 150, p. 180

## Formulas

### Relative Strength Index

$$
RSI = 100 - \frac{100}{1+RS}
$$

- $RSI$: Wilder's relative strength index, 0-100
- $RS$: Ratio of smoothed average gain to smoothed average loss over N periods (default 14; the full smoothing definition is not in the supplied text)
- **Use:** The oscillator behind PowerZones (N=4), TPS (N=2) and the CRSI components.
- **Where:** p. 208

### ConnorsRSI

$$
CRSI(3,2,100) = \frac{RSI(Close,3) + RSI(Streak,2) + PercentRank(100)}{3}
$$

- $RSI(Close,3)$: 3-period RSI of closing prices
- $RSI(Streak,2)$: 2-period RSI applied to the signed count of consecutive up closes (positive) or down closes (negative); an unchanged close resets the count to 0
- $PercentRank(100)$: Percent of the last 100 one-day returns that are smaller than today's return
- **Use:** Composite measure of overbought/oversold extremes.
- **Where:** p. 209, p. 211, p. 212, p. 213

### One-day return and percent rank

$$
r_t = \frac{P_t - P_{t-1}}{P_{t-1}},\quad PR_t = \frac{\#\{r_i < r_t\}}{L}
$$

- $P_t$: Close on day t
- $r_t$: One-day percentage return
- $L$: Look-back length (default 100)
- $PR_t$: Percent rank of today's return
- **Use:** The third component of CRSI.
- **Where:** p. 212

### Trading New Highs limit entry

$$
P_{limit} = C_t (1 - X)
$$

- $C_t$: Close on the signal day
- $X$: Pullback depth, tested at 7% and 10%
- $P_{limit}$: Next-day buy limit price
- **Use:** Entry for Trading New Highs. CRASH uses the mirror image, a short limit X above the close (3% or 5%).
- **Where:** p. 54, p. 118

### Contango condition

$$
F_1 < F_2
$$

- $F_1$: Front-month VIX futures price
- $F_2$: Second-month VIX futures price
- **Use:** When this holds, rolling long VXX exposure loses money (estimated at about 4% a month).
- **Where:** p. 78, p. 79

### Volatility risk premium

$$
IV - RV > 0
$$

- $IV$: Implied volatility (VIX)
- $RV$: Subsequent realized S&P 500 volatility
- **Use:** Explains why long-volatility products decay.
- **Where:** p. 81

### Synthetic put equivalence

$$
P_{\Delta=-80} \approx -S + C_{\Delta=20}
$$

- $P_{\Delta=-80}$: Long put with delta -80
- $S$: Underlying (VXX) shares
- $C_{\Delta=20}$: Long call with delta 20
- **Use:** Two equivalent ways to short VXX with fixed risk.
- **Where:** p. 99

### Risk reversal payoff (bullish example)

$$
\Pi(S_T) = 100\,[\max(S_T-54,0) - \max(50-S_T,0) + \max(49-S_T,0)] + 40
$$

- $S_T$: Stock price at expiry
- $50/49$: Strikes of the short and long puts in the put credit spread
- $54$: Strike of the out-of-the-money call bought with the credit
- $40$: Hypothetical credit received, which pays for the call (net premium about zero)
- **Use:** Caps risk at about the $100 spread width and keeps upside open-ended above 54 (a restatement of the book's illustration).
- **Where:** p. 181, p. 182

## Strategies

### RSI PowerZones (SPY long)

- **Edge:** Buys fear in an uptrend and exits once the fear subsides.
- **Signals:** Price is above the 200-day SMA and RSI(4) closes below 30: buy at the close. Add a second unit if RSI(4) closes below 25 while the position is open. Exit at the close when RSI(4) closes above 55. Stricter variant: enter below 25, add below 20.
- **Parameters:** 200-day SMA; RSI period 4; entry/add levels 30/25 or 25/20; exit level 55; average hold about 5 trading days.
- **Limitations:** About 9% of trades lose and there is no stop. Results exclude costs. Partly helped by the 2009-2017 bull market. Signals cluster with other long strategies.
- **Where:** p. 33, p. 34, p. 35

### CRASH (short parabolic stocks)

- **Edge:** Fades extreme greed and FOMO in speculative 'story stocks'.
- **Signals:** Close above $5, 21-day average volume of at least 1,000,000 shares, 100-day historical volatility of at least 100%, and CRSI closes at 90 or higher. Next day, short with a limit 3% or 5% above the close. Cover when CRSI closes below 30 (or below 20).
- **Parameters:** HV threshold 100% (60% and 80% also tested); CRSI 90 entry; limit 3-5%; CRSI exit 30 or 20.
- **Limitations:** Losses can be very large and unbounded. Tests ignore borrow availability. Wide option spreads. Untested in a sustained bear market. The book suggests deep in-the-money puts (delta -80) instead of short stock.
- **Where:** p. 53, p. 54, p. 69, p. 71

### Vol Panics (short VXX)

- **Edge:** VXX decays structurally, and short-term spikes driven by fear tend to reverse.
- **Signals:** VXX is above its 5-period moving average and RSI(4) is above 70: short at the close. Variants: (a) a single unit; (b) double up on a close above the entry; (c) scale in 20/30/50 or 10/20/30/40 on successive closes above the last entry. Cover at the close when VXX closes below its 5-period moving average. Alternative exit for longer holds: RSI(4) below 20.
- **Parameters:** 5-period moving average; RSI(4) above 70; scale-in weights; average hold about 3.3-4 days; test period 2009-2017.
- **Limitations:** The short can move 100% or more against you, including on gaps. Borrow is sometimes unavailable. The edge depends on VXX keeping its structure. Using VIX itself as the signal tested slightly worse. The book suggests deep in-the-money puts or short VXX plus 20-30 delta calls.
- **Where:** p. 89, p. 90, p. 91, p. 92, p. 93, p. 99

### VXX Trend Strategy

- **Edge:** Trend following on an instrument with a persistent built-in downtrend.
- **Signals:** Short VXX when the 10-period SMA crosses below the 30-period SMA (EMA variant also tested). Go to cash when the 10-period crosses back above.
- **Parameters:** 10/30 SMA or EMA; average hold 53 trading days (SMA) or 60 (EMA); 56.25% (SMA) and 50% (EMA) of trades correct.
- **Limitations:** Volatility spikes such as 2011 can nearly double VXX. Depends on continued reverse splits and an unchanged product structure. Best expressed with deep in-the-money puts, about three-month expiries.
- **Where:** p. 104, p. 108, p. 110

### Trading New Highs (TNH)

- **Edge:** 52-week-high anchoring combined with panic selling after a failed breakout.
- **Signals:** Close above $5, 21-day average volume above 1 million shares, an intraday 52-week high within the past 20 days, and CRSI below 15. Next day, buy with a limit 7% or 10% below the close. Exit at the close when CRSI closes above 70.
- **Parameters:** 20-day window; CRSI 15 entry and 70 exit; pullback 7% or 10%; hold about 4 days; test period 2001-2017.
- **Limitations:** Shorter highs (13-, 26- and 39-week) gave much smaller edges. No stops and no costs. Biotech news risk.
- **Where:** p. 117, p. 118, p. 128

### TPS Long (Time, Price, Scale-in)

- **Edge:** Scales into fear that builds over several days in uptrending ETFs.
- **Signals:** ETF above its 200-day SMA and RSI(2) below 25 on two consecutive days: buy 10% at the close. On each later close below the previous entry, add 20%, then 30%, then 40% (alternative weights 20/30/50). No new entries on a close below the 200-day. Exit everything at the close when RSI(2) is above 70.
- **Parameters:** Universe: non-leveraged ETFs with 20-day average volume of at least 250,000 shares, 2006-2017; SPY 1993-2017. Weights 1-2-3-4 or 2-3-5.
- **Limitations:** Small average gain, because most trades stay partly filled. Open-ended risk on the full position. Signals are correlated across country ETFs during global panics. The book suggests out-of-the-money puts sized to the full intended position.
- **Where:** p. 133, p. 134, p. 135, p. 149, p. 150

### TPS Short

- **Edge:** Fades greed or short-covering rallies in downtrending ETFs.
- **Signals:** ETF below its 200-day SMA and RSI(2) above 75 on two consecutive days: short 10%. Add 20%, then 30%, then 40% on closes above the previous entry. No new position on a close above the 200-day. Cover when RSI(2) is below 30.
- **Parameters:** Same universe as TPS Long; 2006-2017.
- **Limitations:** Rallies in a bear market can be violent, and short risk is unlimited. Win rate is lower than the long side.
- **Where:** p. 144, p. 146

### Terror Gaps

- **Edge:** Buys capitulation from holders in pain after several days of selling, an overnight gap down and further intraday selling.
- **Signals:** ETF closes with CRSI below 5. Next day it gaps down, and it then trades a further 1% or 2.5% below the open: buy there. Exit when CRSI closes above 70.
- **Parameters:** Universe: all ETFs including leveraged, 20-day average volume of at least 250,000 shares; test period 2006-2017; hold under 3 days.
- **Limitations:** Signals are rare. Two extreme days (10/10/2008 and 8/24/2015) that held over 30% of all signals were excluded from the published results. Leveraged ETFs add volatility.
- **Where:** p. 155, p. 156, p. 157, p. 161

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 90.59% | Percent of trades profitable | RSI PowerZones 30/25 on SPY, 1993-2017; 202 trades, 1.73% average gain, 4.95-day average hold | backtest | p. 33 |
| 92.52% | Percent of trades profitable | RSI PowerZones 25/20 on SPY, 1993-2017; 147 trades, 1.89% average gain | backtest | p. 34 |
| 96.77% | Percent of signals profitable | RSI PowerZones on SPY, 2009-2017; 60 of 62 signals | backtest | p. 35 |
| 81% | Average percent of signals followed by a rise | RSI PowerZones applied to 20 liquid sector and country ETFs, from each ETF's launch | backtest | p. 35 |
| 70% | Percent of trades profitable | CRASH short strategy, 2007-2017 | backtest | p. 67, p. 69 |
| 15% | Average gain per winning trade | CRASH with a 100% HV minimum and CRSI exit at 20 | backtest | p. 72 |
| 99.99% | VXX price decline since launch | January 2009 to December 31, 2017; five 1-for-4 reverse splits | live | p. 74 |
| 4% | Estimated monthly roll cost of VXX | Contango in VIX futures | argument | p. 79 |
| 80% | Share of time implied volatility exceeded realized | S&P 500, over more than 25 years | backtest | p. 81 |
| 74.04% | Percent of trades profitable | Vol Panics basic version, VXX 2009-2017; 104 trades | backtest | p. 89 |
| 81.73% | Percent of trades profitable | Vol Panics double-up version; 3.19% average gain | backtest | p. 90 |
| 90.38% | Percent of trades profitable | Vol Panics 2-3-5 scale-in; 4.29% average gain on cash invested; 3.32-day hold | backtest | p. 92 |
| 97.12% | Percent of trades profitable | Vol Panics 1-2-3-4 scale-in, 2009-2017; 4.86% average gain (stated 100 winners and 4 losers, which is inconsistent with 97.12%) | backtest | p. 93 |
| 56.25% | Percent of trades correct | VXX Trend, 10/30 SMA version, 2009-2017; average hold 53 days | backtest | p. 110 |
| 50% | Percent of trades correct | VXX Trend, EMA version; average hold 60 days | backtest | p. 110 |
| 79.7% | Percent of trades profitable | Trading New Highs with 10% pullback, 2001-2017; average gain over 6.4% in four days | backtest | p. 128 |
| 77% | Percent of trades profitable | Trading New Highs with 7% pullback; average gain over 4% in four days | backtest | p. 128 |
| 94.79% | Percent of trades profitable | TPS Long 1-2-3-4 on SPY, 1993-2017 (2-3-5: 91.47%) | backtest | p. 135 |
| 85.1% | Percent of trades profitable | TPS Long 2/3/5 on all liquid non-leveraged ETFs, 2006-2017 (1/2/3/4: just over 88%) | backtest | p. 135 |
| 81% | Percent of trades followed by lower prices within about a week | TPS Short 1-2-3-4 on ETFs, 2006-2017 (2-3-5: over 77%) | backtest | p. 146 |
| 81% | Percent of trades profitable | Terror Gaps with a 2.5% intraday pullback, ETFs 2006-2017 (1% pullback: over 77%) | backtest | p. 157 |
| 30% | Share of Terror Gaps signals falling on two excluded days | October 10, 2008 and August 24, 2015 | backtest | p. 161 |

## Limitations

- Backtests exclude commissions and slippage, and the results are simulated with hindsight. (p. 6, p. 20)
- No strategy was tested with stops, and short strategies carry unlimited gap risk. (p. 23, p. 99)
- Several results tables (3.1-3.3, 5.1, 6.1, 7.1, 8.1-8.4, 9.1) have no figures in the text, so drawdowns, total returns and loss sizes are not reported. (p. 54, p. 105, p. 120, p. 136, p. 157)
- The VXX edges depend on one product's structure and on continued reverse splits. The test history is short (2009-2017) and ends before the February 2018 volatility spike. (p. 89, p. 115)
- Terror Gaps results deliberately omit two extreme days. Including them would raise the results, but it also shows that the outcome is concentrated in a few events. (p. 161)
- Many long signals fire together during market-wide panics, and the book gives no method for measuring correlation or sizing positions. (p. 196, p. 197)
- Internal inconsistencies: the Vol Panics win/loss counts do not match 97.12%, the hold given for the VXX trend strategy differs between chapters, and a 10-year-yield example appears to have the wrong year. (p. 45, p. 88, p. 93)
- The results benefited from the 2009-2017 bull market, and the CRASH and TPS short strategies are untested in a sustained bear market. (p. 15, p. 70)

## Quotes

> "Fundamentals matter most in the long run. Price and sentiment matter most in the short run." (p. 27)

> "Stops are partial insurance." (p. 186)

> "Markets change - they always do. Human emotion does not change." (p. 167)

## Glossary

- **PowerZone**: A high-probability buy level for an uptrending ETF, defined by an RSI(4) threshold.
- **CRSI**: ConnorsRSI, a composite of a 3-period RSI, a 2-period RSI of the streak length, and the 100-day percent rank of the daily return.
- **Streak**: Signed count of consecutive up closes (positive) or down closes (negative); an unchanged close resets it to 0.
- **Historical Volatility (HV)**: Annualized realized volatility over a look-back; CRASH uses 100 days.
- **Contango**: A futures curve in which later months are priced above nearer ones, so rolling long positions loses money.
- **VXX**: Exchange-traded note that holds long short-term VIX futures; launched January 2009.
- **UVXY**: Leveraged version of VXX: 2x until February 2018, then 1.5x.
- **FOMO**: Fear of missing out, the greed-side driver behind parabolic run-ups.
- **Scale-in (1-2-3-4, 2-3-5)**: Building a position in 10/20/30/40% or 20/30/50% tranches as price moves further against the entry.
- **Risk reversal credit spread**: Selling a put credit spread and using the credit to buy an out-of-the-money call (or the bearish mirror), which caps risk at the spread width.
- **Vol crush**: A sharp fall in implied volatility after a feared event passes.
- **Oops pattern**: Larry Williams' trade that fades emotional opening gaps, especially after weekends.
