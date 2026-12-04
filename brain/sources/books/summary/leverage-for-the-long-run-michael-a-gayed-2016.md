---
id: book-leverage-for-the-long-run-michael-a-gayed-2016
title: "Leverage for the Long Run: A Systematic Approach to Managing Risk and Magnifying Returns in Stocks"
authors: "Michael A. Gayed, CFA"
year: "2021"
topics: ["leverage", "leveraged-etfs", "trend-following", "technical-analysis", "volatility", "regime-detection", "tactical-allocation", "backtesting"]
source: {"pdf": "leverage-for-the-long-run-michael-a-gayed-2016.pdf", "sha256": "1f0f3d123629b7949336ce63ab919798b100e3eb4b6e3ef26ab0127ff608b111", "pages": 24}
distilled: {"date": "2026-12-04", "input_sha256": "8994b6eaef30be4dde6b19bbaf7f6975b6f85faa73298f7b0ba14fc2be86d469", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 3, "cost_usd": 0.4672, "input_tokens": 43286, "output_tokens": 19407, "seconds": 130.376}
alerts: ["number '14.8% vs 28.6%' (Annualized volatility above vs below the 200-day MA) does not appear in the input"]
---

# Leverage for the Long Run: A Systematic Approach to Managing Risk and Magnifying Returns in Stocks

Michael A. Gayed, CFA, 2021

## TL;DR

- Daily-reset leverage has no built-in decay from the passage of time. Whether it compounds above or below its multiplier depends on three things: the underlying trend, the path of returns (streaks versus seesaw moves) and the volatility regime. Low volatility with streaks helps leverage, and high volatility with whipsaws destroys it. (p. 4, p. 5, p. 8)
- The volatility drag is non-linear. When weekly annualized volatility is below about 40%, a 3x daily-reset position tracks or beats 3x the weekly index return. Above 40%, and especially above 70%, it falls well short. (p. 5, p. 6, p. 7)
- A simple moving average works better as a volatility-regime signal than as a trend signal. When the S&P 500 is below its MA, forward volatility is higher, the worst 1% of days cluster, and up-day streaks are less likely. The pattern holds for every common MA length and appears in several other asset classes. (p. 9, p. 12, p. 13, p. 14)
- Leverage Rotation Strategy (LRS): hold daily-leveraged S&P 500 when the close is above its 200-day MA, and T-bills when it is below. In the 1928-2020 backtest with a 1% leverage fee, 2x/3x LRS returned 19.0%/26.7% a year with Sharpe 0.61, against 9.4% and 0.32 for buy and hold. (p. 17, p. 18)
- Unleveraged MA timing mainly cuts risk, not adds return. It lags in bull markets and beats buy and hold in only 49% of rolling 3-year windows, but it halves volatility and drawdowns. (p. 8, p. 9, p. 15)
- With real ETFs over the post-2009 bull market, the LRS trailed leveraged buy and hold on return and Sharpe. Its benefit there was shallower drawdowns, not higher return. (p. 22)

## Key concepts

### Volatility drag on daily-reset leverage

- **Definition:** A position reset to a fixed multiple of daily returns raises exposure after gains and cuts it after losses. In choppy, high-volatility markets this loses value relative to the multiplier times the cumulative return.
- **Intuition:** Rebalancing to constant leverage means buying high and selling low when prices seesaw. In a trend the same mechanism compounds gains.
- **When to use:** When judging leveraged ETFs or any constant-leverage overlay over horizons longer than a day.
- **Where:** p. 4, p. 5

### Path dependency of leveraged compounding

- **Definition:** Paths with the same cumulative unleveraged return give very different leveraged outcomes depending on how volatile the daily returns are.
- **Intuition:** Six days at +3% each compound to more than 3.4x under 3x leverage. A ±14% alternating path with the same end point gives only 1.15x.
- **When to use:** When explaining why leverage needs to be conditioned on a regime.
- **Where:** p. 5

### Moving average as a volatility regime indicator

- **Definition:** Price above its simple MA is linked to lower forward volatility, higher average daily return and longer positive streaks. Below the MA the opposite holds.
- **Intuition:** The author's behavioral story: underreaction produces gradual trends above the MA, while fear and overreaction produce volatile, seesaw markets below it.
- **When to use:** As a risk-on/risk-off switch for sizing leverage.
- **Where:** p. 1, p. 9, p. 12, p. 13

### Volatility and leverage anomaly

- **Definition:** A claimed CAPM anomaly: conditional leverage can beat the market over the long run on a risk-adjusted basis.
- **Intuition:** It persists because of structural limits on leverage (mandates, margin calls, fragile hedge-fund capital) and because people remember leverage disasters.
- **When to use:** As the rationale for why the edge may not be arbitraged away.
- **Where:** p. 2, p. 3

### Behavioral risk of ruin

- **Definition:** Even when leveraged buy and hold eventually recovers, an investor who quits past a drawdown tolerance locks in the loss.
- **Intuition:** A -99.9% drawdown needs a 174,037% gain to recover, and almost nobody stays in.
- **When to use:** When deciding whether a strategy's drawdown profile is something investors can actually live with.
- **Where:** p. 20

## Formulas

### Daily-reset leveraged return and wealth

$$
r^{L}_t = L\, r_t - f/252,\quad W_T = W_0 \prod_{t=1}^{T} (1 + r^{L}_t)
$$

- $r_t$: daily total return of the S&P 500 on day t
- $L$: leverage multiple (1.25, 2, 3)
- $f$: annual leverage fee (assumed 1%; zero in Table 1)
- $W_T$: wealth at time T
- $W_0$: initial wealth
- **Use:** Simulates leveraged index products. This notation was reconstructed by the note-taker, not taken from the book.
- **Where:** p. 4, p. 17

### Simple moving average

$$
SMA_n(t) = \frac{1}{n}\sum_{i=1}^{n} P_{t-i+1}
$$

- $n$: lookback in trading days (10, 20, 50, 100, 200)
- $P_t$: daily close of the S&P 500 total return series
- **Use:** Regime signal: close above the SMA means risk-on (leveraged equity), below means risk-off (T-bills).
- **Where:** p. 8

## Strategies

### Leverage Rotation Strategy (LRS)

- **Edge:** Applies leverage only in low-volatility, streak-prone regimes, identified by price above its MA, and steps aside when volatility is high and the drag is worst.
- **Signals:** Daily close of the S&P 500 (total return) against its simple moving average. Above: hold the S&P 500 at L times daily-reset leverage. Below: hold 3-month T-bills (cash in the ETF version).
- **Parameters:** Headline MA is 200 days; 10/20/50/100 days are also reported as strong. L = 1.25x, 2x or 3x, reset daily. Leverage fee 1% a year. About 5 trades a year with the 200-day MA. ETF implementation uses SSO (2x) or UPRO (3x).
- **Limitations:** Whipsaws in sideways markets and lags in strong bull markets. Full-period 3x LRS max drawdown is still -92.2%, and the March 2020 crash produced -44.7%. After 2020 it recovered more slowly than buy and hold. Over Jul 2009-Dec 2020 with ETFs it trailed leveraged buy and hold on return and Sharpe. The backtests omit transaction costs, slippage and taxes, ETF results lag the theoretical series, and no live track record is given.
- **Where:** p. 14, p. 17, p. 18, p. 19, p. 20, p. 21, p. 22

### Unleveraged MA market timing

- **Edge:** Avoids the high-volatility regimes below the MA, where the worst days cluster.
- **Signals:** S&P 500 above its n-day SMA: hold equities. Below: hold 3-month T-bills.
- **Parameters:** n = 10, 20, 50, 100 or 200 days. Turnover runs from 38 trades a year (10-day) to 5 a year (200-day).
- **Limitations:** Beats buy and hold on absolute return in only 49% of rolling 3-year periods, and lags badly in bull markets (e.g. 164.4% against 428.8% in 2009-2018). No execution costs are modeled.
- **Where:** p. 8, p. 15

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| $2,763,322 | Growth of $1 in 3x daily-leveraged S&P 500, no financing cost | S&P 500 TR, Oct 1928-Dec 2020; compare $4,059 for unleveraged | backtest | p. 4 |
| $591,035 | Growth of $1 in 2x daily-leveraged S&P 500, no cost | Oct 1928-Dec 2020 | backtest | p. 4 |
| -2.02% | Cumulative 3x return over six days while the S&P 500 gained 0.51% | August 8-15, 2011, annualized volatility above 75% | backtest | p. 4, p. 5 |
| 1.15 | 3x cumulative return as a multiple of the 1x return on the highest-volatility path (221.40% vol) | Fictitious six-day path, 19.41% unleveraged return | argument | p. 5 |
| 3.78 million | Random runs in the Monte Carlo study of volatility drag | Normal returns, 252 days, vol 0-100%, mean 10% | projection | p. 6 |
| 14.8% vs 28.6% | Annualized volatility above vs below the 200-day MA | Russell 2000, 1979-2020 | backtest | p. 9 |
| 68.2% | Share of recession time with the S&P 500 below its 200-day MA | US recessions since 1928; 19.4% below during expansions | backtest | p. 10 |
| 0.59 | Sharpe of 200-day MA timing (unleveraged) vs 0.32 for buy and hold | S&P 500, Oct 1928-Dec 2020; max DD -49.5% vs -86.2% | backtest | p. 15 |
| 49% | Share of rolling 3-year periods in which MA timing beats buy and hold on return | Average across 10-200 day MAs | backtest | p. 15 |
| -99.9% | Max drawdown of 3x leveraged buy and hold | S&P 500, 1928-2020, with 1% fee | backtest | p. 16 |
| 26.7% | Annual return of 3x LRS (200-day) | Oct 1928-Dec 2020; vol 37.3%, Sharpe 0.61, max DD -92.2%, alpha 17.5% | backtest | p. 18 |
| 19.0% | Annual return of 2x LRS (200-day) | Oct 1928-Dec 2020; vol 24.9%, Sharpe 0.61, max DD -78.7% | backtest | p. 18 |
| 80% | Average share of rolling 3-year periods in which LRS beats the S&P 500 | 1928-2020 | backtest | p. 18, p. 19 |
| -44.7% | 3x LRS drawdown in the 2020 crash vs -33.8% for the S&P 500 | Feb 20-Mar 23, 2020 | backtest | p. 19 |
| 174,037% | Gain needed for 3x buy and hold to recover from its 1942 low | $10,000 at the Sept 1929 peak fell to $5.74 | backtest | p. 20 |
| 0.95% | Expense ratio of the largest leveraged S&P 500 ETF | As of 2021; basis for the 1% fee assumption | live | p. 17 |
| 24.2% | Annual return of UPRO 200-day LRS vs 35.4% for UPRO buy and hold | Jul 2009-Dec 2020; Sharpe 0.64 vs 0.67; max DD -51.2% vs -76.8% | backtest | p. 22 |
| -37.5% | Max drawdown of SSO 200-day LRS vs -84.7% for SSO buy and hold | Jul 2006-Dec 2020; both returned 13.2% a year | backtest | p. 22 |

## Limitations

- Every performance result is a backtest, simulation or illustration. No live track record of the LRS is given. (p. 4, p. 18, p. 22)
- Transaction costs, slippage and taxes are not included. Table 1 also assumes zero leverage cost. (p. 4, p. 8, p. 17)
- MA signals whipsaw in sideways markets and give false sells in strong bull markets. (p. 8, p. 12, p. 15)
- Ruin risk is still large: 3x LRS max drawdown is -92.2%, and the 2020 crash produced -44.7% with a slower recovery than buy and hold. (p. 18, p. 19, p. 20)
- In the Jul 2009-Dec 2020 ETF test, every LRS trailed leveraged buy and hold on return, Sharpe and Sortino, and none beat the S&P 500's 0.85 Sharpe. (p. 22)
- Actual ETFs (SSO, UPRO) lag the theoretical leveraged index series, so the index-based results may overstate what was achievable. (p. 21, p. 22)
- The Monte Carlo study assumes normal, serially independent returns and ignores autocorrelation. (p. 7)
- The tables have small inconsistencies: S&P 500 return is 9.5% vs 9.4%, Table 11 is numbered twice, and some dates appear in mixed formats. (p. 15, p. 16, p. 19, p. 22)

## Quotes

> "volatility is the enemy of leverage" (p. 1)

> "The described mechanism that volatility hurts leverage is what matters the most." (p. 23)

## Glossary

- **LRS**: Leverage Rotation Strategy: leveraged equity above the MA, T-bills below.
- **Daily reset leverage**: Exposure rebalanced each day to a fixed multiple of that day's index return, as leveraged ETFs do.
- **Decay**: Shortfall of a leveraged product's compounded return relative to the multiple times the index's cumulative return.
- **SSO / UPRO**: ProShares 2x and 3x daily-leveraged S&P 500 ETFs.
- **Seesaw market**: A choppy market whose daily returns alternate in sign, which is the most damaging path for daily-reset leverage.
- **Availability heuristic**: Judging likelihood by how easily examples come to mind. Here it means investors link leverage with well-known crashes.
