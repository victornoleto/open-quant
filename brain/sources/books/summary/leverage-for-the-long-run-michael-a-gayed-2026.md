---
id: book-leverage-for-the-long-run-michael-a-gayed-2026
title: "Leverage for the Long Run: A Systematic Approach to Managing Risk and Magnifying Returns in Stocks (Revised Empirical Study)"
authors: "Michael A. Gayed, CFA"
year: "2026"
topics: ["leverage", "trend-following", "leveraged-etfs", "tactical-allocation", "risk-management", "backtesting", "technical-analysis", "statistical-testing"]
source: {"pdf": "leverage-for-the-long-run-michael-a-gayed-2026.pdf", "sha256": "d647c214ae76eec1f48fc6649b544664e63710d0016061288cd6a1d8d1a1ea2a", "pages": 32}
distilled: {"date": "2026-12-04", "input_sha256": "148faa08a067b7bc49fdd70a1acc865aed9ce61550de91673d9da83410c5367a", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 1, "cost_usd": 0.3161, "input_tokens": 26519, "output_tokens": 6100, "seconds": 51.097}
---

# Leverage for the Long Run: A Systematic Approach to Managing Risk and Magnifying Returns in Stocks (Revised Empirical Study)

Michael A. Gayed, CFA, 2026

## TL;DR

- Leverage applied only when the S&P 500 total-return index closes strictly above its 200-session simple moving average, with T-bills otherwise, gave 14.00% CAGR and a -46.51% max drawdown at 2x. Unlevered S&P 500 TR gave 11.45% and -55.25% over 1988-2026. Risk-adjusted improvement is marginal (Sharpe 0.55 vs 0.54). (p. 1, p. 6)
- The rule mainly earns its keep against constant leverage at the same multiplier. Constant 2x and 3x reached similar or higher CAGR but drew down -88.75% and -98.29%, versus -46.51% and -65.99% for the timed versions. In the 1928-2026 French-market proxy, constant 3x came within a hair of wiping out (-99.89%). (p. 10, p. 16, p. 17)
- Under constant frictionless leverage, the order of daily returns does not change terminal wealth, because the leveraged factors simply multiply. Streaks matter only when a signal changes the exposure along the path, or through drawdowns and cash flows. (p. 2, p. 21)
- Statistical evidence is weak. The bootstrap 95% CI for the CAGR difference is -2.52% to 7.97%, the HAC alpha p-value is 0.093, the Holm-adjusted p-value is 0.373, and every ETF block-bootstrap interval includes zero. (p. 6, p. 23)
- Results depend heavily on the lookback. Short SMAs (10, 20, 50) with leverage were disastrous, with drawdowns as deep as -98%. Only the 200-session average gave attractive outcomes, so judge the 200-day choice with that in mind. (p. 12, p. 13, p. 14)
- The penalty for execution delay does not grow steadily with the delay. On SSO/BIL, a 2-session shift cut CAGR from 13.72% to 11.63%, while a 5-session shift gave 13.69%. Choosing the best delay after the fact would be overfitting. (p. 18, p. 19, p. 22)

## Key concepts

### Conditional (trend-gated) leverage

- **Definition:** Hold leveraged equity exposure only while a trend filter is positive, and switch to a cash proxy when it is not.
- **Intuition:** When the index is below its moving average, volatility is far higher (29.19% vs 13.25% annualized) and extreme down days cluster there, so cutting leverage in that state avoids the volatility drag and crash risk that destroy constant-leverage portfolios.
- **When to use:** When you want magnified equity exposure without the near-ruin drawdowns of permanent leverage.
- **Where:** p. 2, p. 31

### Permutation invariance of constant leverage

- **Definition:** With a fixed daily multiplier and no frictions, terminal wealth equals the product of (1+L r_t), which is the same in any order.
- **Intuition:** Multiplication is commutative. Return order affects interim drawdowns but not the end point, unless exposure depends on the path.
- **When to use:** To push back on claims that streaks by themselves make leveraged ETFs outperform.
- **Where:** p. 2, p. 21

### Matched-leverage comparison

- **Definition:** Benchmark a timed leveraged strategy against constant exposure at the same multiplier with identical financing and fees, as well as against unlevered equity.
- **Intuition:** A higher CAGR versus 1x may just reflect a higher average risk exposure. The matched comparison isolates the effect of timing.
- **When to use:** Whenever you evaluate leverage-timing rules.
- **Where:** p. 3, p. 8, p. 21

### Relative drawdown

- **Definition:** How far the ratio of strategy wealth to control wealth has fallen below its highest value so far.
- **Intuition:** Measures how far the strategy falls behind a comparator. It can be severe even while both portfolios make money.
- **When to use:** To judge the tracking-error pain an investor must sit through (-81.21% versus SSO buy-and-hold).
- **Where:** p. 26

### Paired circular block bootstrap

- **Definition:** Resample contiguous blocks of months jointly for strategy and benchmark, wrapping at the sample ends, to get intervals for the difference in growth.
- **Intuition:** Preserves serial dependence and the contemporaneous correlation between the two series.
- **When to use:** For uncertainty in relative performance of autocorrelated strategy returns.
- **Where:** p. 5, p. 22

### Same-day-close execution with a one-row shift

- **Definition:** The signal is assumed known before the market-on-close cutoff. The new position earns only returns from the following close-to-close period onward.
- **Intuition:** Avoids look-ahead bias (a zero-row shift) while not adding an extra session of delay.
- **When to use:** When implementing daily close-based signals in backtests.
- **Where:** p. 4, p. 14

## Formulas

### Constant-leverage terminal wealth

$$
W_T = \prod_{t=1}^{T} (1 + L r_t)
$$

- $W_T$: terminal wealth from 1 unit
- $L$: constant daily leverage multiplier
- $r_t$: unleveraged daily return on day t
- **Use:** Shows terminal wealth does not depend on return order under constant frictionless leverage.
- **Where:** p. 2

### Local log-growth approximation

$$
E[\log(1+L r)] \approx L\,E[r] - \tfrac{1}{2} L^2 E[r^2],\quad E[r^2]=\sigma^2+\mu^2
$$

- $L$: leverage multiplier
- $r$: per-period return
- $\mu$: mean return
- $\sigma^2$: return variance
- **Use:** Intuition for the volatility drag on leverage before financing costs. Unreliable when losses are large or tails are fat.
- **Where:** p. 3, p. 21

### Synthetic leveraged active-state return

$$
R_t = L r_t - (L-1)\left(\frac{c_{t-1}\cdot 252 + s}{365.25}\right) d_t - \frac{f}{365.25} d_t
$$

- $R_t$: strategy return when risk-on
- $r_t$: daily index total return
- $c_{t-1}$: previous daily cash-proxy return (annualized by 252)
- $s$: financing spread (0, 1%, 2%; central 1%)
- $d_t$: calendar days accrued
- $f$: annual leveraged-product fee (1%)
- **Use:** Models borrowing on the incremental exposure plus the fee for leveraged variants. This is a reconstruction of the verbal spec; the calendar-day accrual is described for the 1928 experiment.
- **Where:** p. 3, p. 16

### Moving-average state

$$
S_t = \mathbb{1}\left[P_t > \frac{1}{N}\sum_{i=0}^{N-1} P_{t-i}\right],\quad w_{t+1} = S_t
$$

- $P_t$: S&P 500 total-return index close
- $N$: lookback (central 200)
- $S_t$: risk-on indicator (equality counts as risk-off)
- $w_{t+1}$: state applied to the next close-to-close return
- **Use:** Signal definition with the one-row execution shift.
- **Where:** p. 3, p. 14

## Strategies

### 200-day SMA leveraged rotation (S&P 500 TR / T-bills)

- **Edge:** Avoids the high-volatility, crash-prone regime below the trend line, where leverage destroys compounded wealth.
- **Signals:** At each close, compare the S&P 500 total-return index level with the simple average of its last 200 closes, including today. If strictly above, hold L times equity exposure; if equal or below, hold the T-bill proxy. Apply the new state from the next close-to-close return.
- **Parameters:** N=200 sessions. L=2 is the principal case (1, 1.25 and 3 tested). Financing is the cash rate plus a 1% spread on (L-1) exposure. Leveraged variants pay a 1% annual fee. Trading costs are 5 bp per unit of changed equity notional. Holding periods vary: median spell about 4-5 sessions, longest 577 sessions.
- **Limitations:** Sharpe is only marginally better than buy-and-hold, and the alpha is not significant after Holm adjustment. Whipsaw is frequent: 35 of 53 SSO spells lasted 10 sessions or fewer. Shorter lookbacks fail badly. Drawdowns are still -46.51%, with a 1979-session underwater spell and the strategy underwater at the end of the sample. It lagged in years such as 2007, 2010, 2011 and 2015. Margin liquidation, real borrowing rates and intraday signal stability are not modeled.
- **Where:** p. 3, p. 6, p. 9, p. 26, p. 30

### Leveraged ETF rotation (SSO or UPRO vs BIL)

- **Edge:** The same trend gate applied to real 2x/3x ETFs, whose returns already include fund costs and volatility decay.
- **Signals:** Hold SSO (or UPRO) when the S&P 500 TR index is above its 200-session SMA, otherwise hold BIL.
- **Parameters:** 5 bp per one-way traded notional, so a full switch costs 10 bp. Same-day-close execution.
- **Limitations:** Over 2009-2026, CAGR was below buy-and-hold SSO and UPRO (17.58% vs 25.13%), though drawdowns were much shallower. Relative drawdown versus SSO reached -81.21%. Results are sensitive to execution delay (2-session shift: 11.63% vs 13.72%).
- **Where:** p. 3, p. 11, p. 18, p. 26

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 14.00% | CAGR, 2x rotation | S&P 500 TR synthetic, 1988-10-17 to 2026-08-31 | backtest | p. 6 |
| -46.51% | Max drawdown, 2x rotation | S&P 500 TR synthetic, 1988-2026 | backtest | p. 6 |
| 11.45% | CAGR, S&P 500 TR benchmark | 1988-2026 | backtest | p. 6 |
| -55.25% | Max drawdown, S&P 500 TR | 1988-2026 | backtest | p. 6 |
| 0.62 | Sharpe, 1x rotation | 1988-2026; highest Sharpe in the table | backtest | p. 6 |
| -2.52% to 7.97% | Bootstrap 95% CI, annualized CAGR difference (2x rotation vs S&P TR) | 12-month blocks, 1,500 draws | backtest | p. 6 |
| 0.373 | Holm-adjusted p-value for alpha | 2x rotation; unadjusted HAC p = 0.093, alpha 4.70%/yr | backtest | p. 6 |
| -88.75% | Max drawdown, 2x constant leverage | S&P synthetic 1988-2026, CAGR 14.59% | backtest | p. 10 |
| -98.29% | Max drawdown, 3x constant leverage | S&P synthetic 1988-2026, CAGR 15.18% | backtest | p. 10 |
| 18.76% | CAGR, 2x rotation, post-publication | 2021-01-04 to 2026-08-31; S&P TR 15.12% | backtest | p. 8 |
| 16.19% | CAGR, 2x trend, French market proxy | 1928-2026; 2x constant 11.44% with -98.44% max drawdown | backtest | p. 16 |
| -76.75% | CAGR, 2x constant during the Depression | Sept 1929-July 1932; 2x trend -15.97% | backtest | p. 17 |
| 17.58% | CAGR, SSO rotation | 2009-06-26 to 2026-08-31; SSO buy-and-hold 25.13%, SPY 15.14% | backtest | p. 11 |
| 11.63% | CAGR, SSO/BIL with 2-session execution shift | 2007-2026; 1-session 13.72%, 5-session 13.69% | backtest | p. 18 |
| 29.19% | Annualized market volatility in the risk-off state | vs 13.25% risk-on; 71 vs 25 worst-1% days | backtest | p. 31 |
| 0.9922 | Daily correlation, French market vs S&P TR | 1988-2026, 9,716 observations | backtest | p. 18 |
| 1979 sessions | Longest underwater spell, 2x rotation | 1988-2026 | backtest | p. 9 |

## Limitations

- Same-day-close execution is assumed. There are no intraday snapshots, so signal stability and fills at the close are unverified. (p. 4, p. 14)
- Margin requirements, maintenance-margin liquidation, futures reset costs and realistic borrowing rates are not modeled. The cash proxy is not an executable financing rate. (p. 3, p. 16)
- The post-publication period is a retrospective look, not an untouched holdout. The Holm correction covers only five principal tests, not the earlier research search. (p. 5, p. 8)
- The 1928 experiment uses the French market proxy, not S&P data, and does not assume leverage was actually available historically. (p. 16, p. 18)
- Exact reproduction requires private archived inputs. Fresh downloads may differ. (p. 32)
- All block-bootstrap intervals against SPY and SSO include zero. The leave-one-year-out test shows 2008 strongly drives the comparison. (p. 23, p. 24)

## Quotes

> "The simplicity of the rule is a reason to test it carefully, not a reason to assume it works." (p. 2)

> "Selecting the best delay retrospectively would be optimization, not a correction to the original rule." (p. 22)

> "A deep drawdown may be economically unacceptable even when terminal wealth ultimately recovers." (p. 11)

## Glossary

- **Rotation**: The strategy that switches between L-times equity and the cash proxy based on the moving-average state.
- **SSO / UPRO / BIL**: 2x S&P 500 ETF, 3x S&P 500 ETF, and a 1-3 month T-bill ETF used as the cash leg.
- **Up/down capture**: Mean strategy monthly return divided by mean benchmark monthly return, computed separately over benchmark up months and down months.
- **HAC standard errors**: Heteroskedasticity- and autocorrelation-consistent errors; five daily lags are used here.
- **Holm procedure**: A step-down family-wise error correction for multiple hypothesis tests.
- **Spell**: A run of consecutive sessions in the same lagged allocation state.
- **Annualized log points**: Twelve times the mean monthly difference in log returns, multiplied by 100. This is not a difference between two CAGRs.
