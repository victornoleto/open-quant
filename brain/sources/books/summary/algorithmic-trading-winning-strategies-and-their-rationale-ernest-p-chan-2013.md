---
id: book-algorithmic-trading-winning-strategies-and-their-rationale-ernest-p-chan-2013
title: "Algorithmic Trading: Winning Strategies and Their Rationale"
authors: "Ernest P. Chan"
year: "2013"
topics: ["mean-reversion", "statistical-arbitrage", "momentum", "backtesting", "futures", "risk-management", "kelly-criterion", "market-microstructure"]
source: {"pdf": "algorithmic-trading-winning-strategies-and-their-rationale-ernest-p-chan-2013.pdf", "sha256": "590fa362501a69ea64b5ebe61285894436caddc290119c8fc59fe81c1def7403", "pages": 225}
distilled: {"date": "2026-12-03", "input_sha256": "a5e3d2f59436b6d1111f728d079ca2009aa4757dacb2e191748918f38f04762a", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 6, "cost_usd": 1.9296, "input_tokens": 211444, "output_tokens": 71831, "seconds": 476.43}
alerts: ["copied from the source: hat beta t t hat beta t t 1 k t e t"]
---

# Algorithmic Trading: Winning Strategies and Their Rationale

Ernest P. Chan, 2013

## TL;DR

- Start with an identifiable market inefficiency, such as mean reversion, persistent futures roll returns or leveraged-ETF rebalancing at the close, and then build a simple linear strategy around it. Few parameters and few rules are the main protection against data snooping. Finish validation with a walk-forward test, ideally live at minimal leverage. Most traders would be satisfied with a live Sharpe above half the backtest Sharpe. (p. 11, p. 23, p. 25, p. 205)
- Run statistical tests before backtesting: ADF, Hurst and Variance Ratio for a single series, CADF and Johansen for portfolios. Then set the look-back to roughly the mean-reversion half-life, -log(2)/lambda, instead of brute-force optimizing it. Johansen eigenvectors serve as hedge ratios, and the eigenvector with the largest eigenvalue gives the shortest half-life. (p. 59, p. 65, p. 72, p. 75, p. 80)
- Several data pitfalls inflate mean-reversion backtests: consolidated rather than primary-exchange open and close prices, survivorship bias, bad ticks (spreads are especially sensitive), short-sale constraints and the uptick rule, and stale futures closes on intermarket spreads. Futures spreads built on price differences need price back-adjustment, and those built on ratios need return back-adjustment. (p. 26, p. 27, p. 28, p. 29, p. 30, p. 31, p. 32, p. 33, p. 101, p. 102)
- Futures total return equals spot return plus roll return. Roll return keeps its sign for long periods, which is the main source of time-series momentum in futures. It also explains why VX does not mean-revert while VIX does, and why calendar spreads can mean-revert even when spot prices do not. (p. 133, p. 136, p. 140, p. 157)
- Momentum differs from mean reversion. Interday momentum has few independent signals and lower Sharpe, and it suffers 'momentum crashes' for years after a crisis. Intraday momentum, driven by gaps, earnings announcements, leveraged-ETF rebalancing and order flow, avoids much of this. Momentum benefits from fat tails, and stop losses fit its logic. (p. 169, p. 171, p. 173)
- For leverage, use the Kelly fraction f = m/s^2 as an upper bound, and in practice half-Kelly. With fat tails, maximize simulated growth <log(1+fR)> on Pearson-fitted returns instead. To enforce a hard maximum drawdown, use CPPI. For mean-reversion strategies, set any stop loss wider than the largest drawdown seen in the backtest. (p. 190, p. 194, p. 198, p. 201, p. 204)

## Key concepts

### Augmented Dickey-Fuller (ADF) test

- **Definition:** Regresses the change in price on the lagged price level, plus an optional constant, trend and lagged changes. The null hypothesis is lambda = 0 (random walk). Rejection requires the t-statistic lambda/SE(lambda) to be below the Dickey-Fuller critical value.
- **Intuition:** If the next move is proportional to the distance from the mean, the series mean-reverts.
- **When to use:** Testing a single price series, or a spread, for mean reversion before building a strategy.
- **Where:** p. 59, p. 60, p. 61, p. 62

### Hurst exponent and Variance Ratio test

- **Definition:** The variance of log-price changes grows like tau^(2H). H<0.5 means mean-reverting, H=0.5 a random walk, H>0.5 trending. The Variance Ratio test checks whether Var(z(t)-z(t-tau))/(tau Var(z(t)-z(t-1))) equals 1.
- **Intuition:** A stationary series diffuses more slowly than a random walk. It does not have to be range-bound.
- **When to use:** Testing stationarity or trending behaviour. Treat the H estimate with care in finite samples.
- **Where:** p. 59, p. 62, p. 63, p. 64

### Half-life of mean reversion

- **Definition:** Under an Ornstein-Uhlenbeck model, expected deviations decay with half-life -log(2)/lambda, where lambda is the slope from regressing Delta y on y(t-1).
- **Intuition:** It gives the natural time scale of the strategy. If lambda > 0, do not trade mean reversion.
- **When to use:** Setting look-back windows (a small multiple of the half-life) and screening candidate spreads.
- **Where:** p. 64, p. 65, p. 66

### Cointegration (CADF and Johansen)

- **Definition:** A linear combination of non-stationary series that is stationary. CADF regresses one series on the other and runs ADF on the residual; it handles pairs only. Johansen estimates the rank of Lambda in a vector error-correction model and returns eigenvectors as hedge ratios for any number of series.
- **Intuition:** Combining assets can create a mean-reverting portfolio even when every individual asset is a random walk.
- **When to use:** Pairs or triplets of ETFs, currencies or futures with a shared economic driver. With CADF, try both regression orderings.
- **Where:** p. 68, p. 69, p. 71, p. 72, p. 73, p. 74, p. 75

### Price spread vs log spread vs ratio

- **Definition:** A price spread keeps share counts fixed. A log spread keeps capital weights fixed, which requires constant rebalancing. A ratio is stationary only when h1 = -h2.
- **Intuition:** Pick the construction that matches how positions are actually held. Ratios suit currency crosses and non-cointegrated pairs.
- **When to use:** Choosing the input for a pairs signal.
- **Where:** p. 82, p. 83, p. 84, p. 103

### Scaling-in (averaging-in)

- **Definition:** Adding position size as the deviation grows, for example with entry bands at 1, 2, ..., N standard deviations.
- **Intuition:** In-sample with a constant probability, going all-in at a single level always wins. Scaling-in may give a better realized Sharpe out of sample when volatility varies.
- **When to use:** Live trading of mean reversion with large size or unstable volatility.
- **Where:** p. 90, p. 91, p. 92

### Kalman filter dynamic regression

- **Definition:** Treats the hedge ratio and intercept as hidden states that follow a random walk, observed through y = x beta + e. Recursive predict and update steps produce beta, the forecast error e and its variance Q.
- **Intuition:** Gives an adaptive hedge ratio without the abrupt jumps a rolling window causes. The forecast error itself serves as the trading signal.
- **When to use:** Pairs whose hedge ratio drifts. A market-making variant updates fair value from trade price and size.
- **Where:** p. 93, p. 94, p. 95, p. 96, p. 98, p. 100, p. 101

### Roll return, backwardation, contango

- **Definition:** Futures total return = spot return + roll return. The model is F(t,T)=S(t)exp(gamma(t-T)). In backwardation gamma > 0 (positive roll return); in contango gamma < 0.
- **Intuition:** A futures holder earns roll return through convergence to spot, whether or not the position is rolled. Its sign persists.
- **When to use:** Futures momentum, calendar spreads, and future-versus-ETF arbitrage.
- **Where:** p. 133, p. 134, p. 136, p. 137, p. 139

### Time-series vs cross-sectional momentum and mean reversion

- **Definition:** Time-series: a series' own past returns predict its future returns. Cross-sectional: an instrument's return relative to its basket predicts its future relative return.
- **Intuition:** Cross-sectional strategies strip out the market factor and profit from serial correlation of relative returns.
- **When to use:** Stock baskets (mean reversion), commodity and stock universes (momentum).
- **Where:** p. 58, p. 120, p. 151, p. 162

### Momentum crashes

- **Definition:** Futures and stock momentum performing badly for several years after a financial crisis, mainly because short positions rebound strongly.
- **Intuition:** A regime risk that is specific to momentum.
- **When to use:** Stress-testing and allocation decisions after crises.
- **Where:** p. 169

### Kelly optimal leverage

- **Definition:** The leverage that maximizes compounded growth: f = m/s^2 for one strategy and F = C^{-1}M for several.
- **Intuition:** Overestimating leverage can cause ruin, while underestimating only lowers growth. Hence the use of half-Kelly.
- **When to use:** Sizing leverage and allocating capital across strategies.
- **Where:** p. 190, p. 191, p. 192, p. 193

### CPPI (constant proportion portfolio insurance)

- **Definition:** Trade only a fraction D of equity at the optimal leverage f and hold the rest in cash. Reset the trading subaccount at each new high-water mark. Abandon the strategy if the subaccount is wiped out.
- **Intuition:** Order size shrinks quickly during drawdowns, so total drawdown stays above -D, except for gaps.
- **When to use:** Single-strategy accounts with a hard maximum drawdown limit.
- **Where:** p. 198, p. 199, p. 200

### Leading risk indicators

- **Definition:** Variables that predict a risky next period, for example VIX>35, the TED spread, HYG, MXN, ONN/OFF and order flow.
- **Intuition:** A period that is risky for one strategy can be profitable for another, so each indicator must be tested per strategy.
- **When to use:** Deciding whether to skip trading days or periods.
- **Where:** p. 202, p. 203, p. 204

## Formulas

### ADF regression

$$
\Delta y(t)=\lambda y(t-1)+\mu+\beta t+\alpha_1\Delta y(t-1)+\dots+\alpha_k\Delta y(t-k)+\epsilon_t
$$

- $\Delta y(t)$: y(t)-y(t-1)
- $\lambda$: mean-reversion coefficient (null: 0)
- $\mu$: constant
- $\beta$: drift coefficient, usually set to 0
- $\alpha_i$: coefficients on lagged changes
- $k$: number of lags
- $\epsilon_t$: noise
- **Use:** Test for mean reversion via the t-statistic of lambda.
- **Where:** p. 60

### Hurst scaling

$$
\langle|z(t+\tau)-z(t)|^2\rangle\sim\tau^{2H}
$$

- $z$: log price
- $\tau$: lag
- $H$: Hurst exponent
- **Use:** Classify a series as mean-reverting (H<0.5), random walk (H=0.5) or trending (H>0.5).
- **Where:** p. 62, p. 63

### Variance ratio

$$
\frac{Var(z(t)-z(t-\tau))}{\tau\,Var(z(t)-z(t-1))}
$$

- $z$: log price
- $\tau$: lag
- **Use:** Equals 1 under a random walk.
- **Where:** p. 63

### Ornstein-Uhlenbeck process and half-life

$$
dy(t)=(\lambda y(t-1)+\mu)dt+d\varepsilon,\quad t_{1/2}=-\log(2)/\lambda
$$

- $y$: price or spread
- $\lambda$: reversion speed (negative)
- $\mu$: constant; equilibrium mean is -\mu/\lambda
- $\varepsilon$: Gaussian noise
- $t_{1/2}$: half-life of mean reversion
- **Use:** Set the look-back and judge whether a spread reverts fast enough to trade.
- **Where:** p. 64, p. 65

### Johansen VECM

$$
\Delta Y(t)=\Lambda Y(t-1)+M+A_1\Delta Y(t-1)+\dots+A_k\Delta Y(t-k)+\epsilon_t
$$

- $Y$: vector of prices
- $\Lambda$: matrix whose rank r is the number of cointegrating relations
- $M$: constant vector
- $A_i$: lag coefficient matrices
- $\epsilon_t$: noise vector
- **Use:** Find the number of cointegrating portfolios and their hedge ratios (eigenvectors).
- **Where:** p. 72

### Linear mean-reversion position

$$
N_t=-\frac{y_t-MA_L(y)_t}{MSTD_L(y)_t}
$$

- $N_t$: units of the (unit) portfolio held
- $y_t$: portfolio price
- $MA_L, MSTD_L$: moving mean and moving standard deviation over look-back L (about the half-life)
- **Use:** Parameter-light mean-reversion strategy.
- **Where:** p. 66, p. 67, p. 77

### Log spread return approximation

$$
\Delta\log(q)=\sum_i h_i\Delta\log(y_i)\approx\sum_i h_i\frac{\Delta y_i}{y_i}
$$

- $q$: portfolio value including implicit cash
- $h_i$: constant capital weights
- $y_i$: asset prices
- **Use:** Interpret a log-price spread as a constant-capital-weight portfolio.
- **Where:** p. 83

### Kalman filter for dynamic hedge ratio

$$
y(t)=x(t)\beta(t)+\epsilon(t);\ \beta(t)=\beta(t-1)+\omega(t-1);\ R(t|t-1)=R(t-1|t-1)+V_\omega;\ Q(t)=x(t)'R(t|t-1)x(t)+V_e;\ K(t)=R(t|t-1)x(t)/Q(t);\ \hat\beta(t|t)=\hat\beta(t|t-1)+K(t)e(t);\ R(t|t)=R(t|t-1)-K(t)x(t)R(t|t-1)
$$

- $y(t)$: observed dependent price (e.g. EWC)
- $x(t)$: [independent price, 1]
- $\beta(t)$: hidden [slope, intercept]
- $V_\omega$: state noise covariance, \delta/(1-\delta) I
- $V_e$: measurement noise variance
- $R$: state error covariance
- $Q(t)$: forecast error variance
- $e(t)$: forecast error y(t)-x(t)\hat\beta(t|t-1)
- $K(t)$: Kalman gain
- **Use:** Adaptive hedge ratio. Trade when e exceeds plus or minus sqrt(Q).
- **Where:** p. 94, p. 95, p. 96, p. 98

### Scaling-in expected profit threshold

$$
\hat p=\frac{F-L_1}{F-L_2}
$$

- $F$: reversion target price
- $L_1$: first entry level
- $L_2$: deeper entry level (L_2<L_1)
- $p$: probability the price reaches L_2 first
- **Use:** If p < p-hat, going all-in at L1 is best; otherwise all-in at L2. Averaging-in is never optimal in-sample.
- **Where:** p. 92

### Cross-sectional linear mean-reversion weights

$$
w_i=-\frac{r_i-\langle r_j\rangle}{\sum_k|r_k-\langle r_j\rangle|}
$$

- $w_i$: capital weight of stock i
- $r_i$: stock i's latest return
- $\langle r_j\rangle$: equal-weighted universe average return
- **Use:** Dollar-neutral long-short stock mean reversion with $1 gross capital.
- **Where:** p. 121

### Futures term-structure model

$$
F(t,T)=c\,e^{\alpha t}\exp(\gamma(t-T))
$$

- $F(t,T)$: futures price at time t for maturity T
- $c$: constant
- $\alpha$: spot return rate
- $\gamma$: roll return rate (positive in backwardation)
- **Use:** Separate total return (alpha+gamma) from roll return (gamma).
- **Where:** p. 136

### Currency pair portfolio return (common USD quote)

$$
r(t+1)=\frac{n_1y_{1,U}(t)r_1(t+1)+n_2y_{2,U}(t)r_2(t+1)}{|n_1|y_{1,U}(t)+|n_2|y_{2,U}(t)}
$$

- $n_i$: units of B_i.USD held
- $y_{i,U}$: quote of B_i.USD
- $r_i$: return of pair i
- **Use:** Correct return calculation for currency spreads that share a quote currency.
- **Where:** p. 127, p. 128

### Excess return with rollover interest

$$
r(t+1)=\log y_{B.Q}(t+1)-\log y_{B.Q}(t)+\log(1+i_B(t))-\log(1+i_Q(t))
$$

- $y_{B.Q}$: quote of base B in quote currency Q
- $i_B, i_Q$: daily interest rates of base and quote currencies (tripled on the appropriate weekday)
- **Use:** Include carry in currency backtests.
- **Where:** p. 131, p. 132

### Mutual fund PRESSURE factor

$$
PRESSURE(i,t)=\frac{\sum_j(Buy(j,i,t)|flow(j,t)>5\%)-\sum_j(Sell(j,i,t)|flow(j,t)<-5\%)}{\sum_j Own(j,i,t-1)}
$$

- $Buy(j,i,t)$: 1 if fund j increased its holding of stock i in quarter t
- $Sell(j,i,t)$: 1 if fund j decreased its holding
- $flow(j,t)$: fund flow as a fraction of NAV
- $Own(j,i,t-1)$: 1 if fund j held stock i at the start of the quarter
- **Use:** Rank stocks by forced fund buying or selling.
- **Where:** p. 167, p. 168

### Kelly leverage

$$
f=m/s^2,\quad F=C^{-1}M,\quad g=F^TCF/2
$$

- $m$: mean excess return
- $s^2$: variance of excess returns
- $F$: vector of leverages
- $C$: covariance matrix of strategy returns
- $M$: vector of mean excess returns
- $g$: compounded growth rate at optimal leverage
- **Use:** Optimal leverage under Gaussian returns, used as an upper bound.
- **Where:** p. 190, p. 191, p. 192

### Growth rate at arbitrary leverage

$$
g=\sum_i(F_iM_i-F_i^2s_i^2/2);\quad g(f)=\langle\log(1+fR)\rangle
$$

- $F_i$: leverage of strategy i
- $M_i$: mean excess return
- $s_i^2$: return variance
- $R$: unlevered strategy return per bar
- $f$: leverage
- **Use:** Evaluate constrained leverage; maximize numerically on simulated or historical returns.
- **Where:** p. 193, p. 195

### Gaussian significance statistic

$$
\frac{\text{mean}(r)}{\text{std}(r)}\sqrt{n}
$$

- $r$: daily strategy returns
- $n$: number of days
- **Use:** Compare against critical values (e.g. 2.326 for p=0.01) to reject a zero-mean null.
- **Where:** p. 35

### TED spread

$$
TED=LIBOR_{3M}-r_{T\text{-}bill,3M}
$$

- $LIBOR_{3M}$: three-month LIBOR
- $r_{T-bill,3M}$: three-month T-bill rate
- **Use:** Leading risk indicator of bank default risk.
- **Where:** p. 202

## Strategies

### Linear mean reversion on a Johansen portfolio (EWA-EWC-IGE)

- **Edge:** Cointegration among ETFs of commodity-driven economies or sectors.
- **Signals:** Units = -(yport - MA)/MSTD, where yport is the price of the unit portfolio weighted by the first Johansen eigenvector. Dollar positions = units x eigenvector x prices.
- **Parameters:** Look-back = round(half-life) ≈ 23 days. Johansen with p=0 (constant offset, no drift) and k=1 lag. Rebalanced daily.
- **Limitations:** Eigenvector and half-life were estimated in-sample (look-ahead bias). No transaction costs. Unlimited capital. Assumes continuous fractional trading.
- **Where:** p. 75, p. 76, p. 77, p. 78

### Bollinger band pair trade (GLD-USO price spread)

- **Edge:** Short-term mean reversion of a dynamically hedged spread.
- **Signals:** Rolling OLS hedge ratio of USO on GLD. Go long the spread when z < -entryZ and exit when z >= -exitZ; go short when z > entryZ and exit when z <= exitZ.
- **Parameters:** 20-day look-back for both the hedge ratio and the z-score; entryZ=1, exitZ=0. Position is one unit or flat.
- **Limitations:** The 20-day look-back was chosen with hindsight. GLD and USO are not cointegrated. No costs. The printed code contains sign and variable inconsistencies.
- **Where:** p. 85, p. 86, p. 88, p. 89, p. 90

### Kalman filter pair trade (EWC vs EWA)

- **Edge:** Adaptive hedge ratio and mean on a cointegrated ETF pair.
- **Signals:** Long EWC-hedged spread when the forecast error e < -sqrt(Q), exit when e > -sqrt(Q). Short when e > sqrt(Q), exit when e < sqrt(Q). Hedge ratio = beta(1,t).
- **Parameters:** delta=0.0001, Ve=0.001, Vw=delta/(1-delta) I; beta and R initialized to 0.
- **Limitations:** delta and Ve were chosen with hindsight. No costs.
- **Where:** p. 96, p. 98, p. 99

### Buy-on-gap (S&P 500 stocks, intraday)

- **Edge:** Panic selling at the open, driven by liquidity rather than news, tends to revert within the day. A momentum filter screens out stocks with bad news.
- **Signals:** At the open, select stocks whose return from yesterday's low to today's open is below -1 std (std of close-to-close returns over 90 days) and whose open is above the 20-day MA of closes. Buy the 10 lowest. Exit at the close. Optionally skip days after VIX>35 is not advised for this one, since returns rise then.
- **Parameters:** topN=10, entryZscore=1, 90-day std, 20-day MA, holding from open to close.
- **Limitations:** Survivorship-biased universe. Signal and fill cannot both use the official open (pre-open prices needed). Small capacity. Long-only. Returns diminished from 2009 in the author's live trading.
- **Where:** p. 110, p. 111, p. 112, p. 113, p. 202

### Cross-sectional linear long-short reversal (Khandani-Lo)

- **Edge:** Serial anti-correlation of each stock's return relative to the universe average.
- **Signals:** At each close, w_i = -(r_i - mean r)/sum|r_k - mean r|. Intraday variant: compute weights from the previous-close-to-open return, enter at the open, exit at the close.
- **Parameters:** S&P 500 universe, $1 gross, rebalanced daily. No free parameters.
- **Limitations:** Transaction costs excluded (doubled in the intraday version). Noise in open prices. Survivorship bias.
- **Where:** p. 120, p. 121, p. 122, p. 123

### ETF vs cointegrated components (SPY index arbitrage)

- **Edge:** A subset of SPY constituents that cointegrate with SPY gives wider deviations than the full index.
- **Signals:** Training year: keep stocks that each cointegrate with SPY at ≥90% (Johansen). Form an equal-capital log-price portfolio, retest it against SPY, use the first eigenvector as capital weights. Linear z-score on log market value.
- **Parameters:** Training 2007, testing 2008 to April 2012. Look-back 5 (chosen with hindsight).
- **Limitations:** Decay over time because the portfolio is never retrained. Survivorship bias. Cannot run Johansen on more than 12 symbols.
- **Where:** p. 115, p. 116, p. 117, p. 118, p. 119

### AUD.USD vs CAD.USD Johansen currency spread

- **Edge:** Cointegration between commodity currencies.
- **Signals:** Rolling 250-day Johansen on log prices gives the hedge ratio. Units = -z-score of unit portfolio value over 20 days.
- **Parameters:** 250-day training window, 20-day MA and std. Returns computed with the common-quote formula.
- **Limitations:** Rollover interest ignored. Parameters chosen in hindsight.
- **Where:** p. 128, p. 129, p. 130

### CL 12-month calendar spread mean reversion

- **Edge:** The log value of a calendar spread depends only on roll return gamma, which mean-reverts with a half-life of about 36 days.
- **Signals:** Estimate gamma daily from 5 nearby contracts. Take the z-score of gamma with look-back = half-life. Hold far long / near short, or the reverse, depending on the z-score sign.
- **Parameters:** Expiries 12 months apart, hold about 3 months per contract pair, roll 10 days before near-month expiry, look-back about 36.
- **Limitations:** Sign convention in the printed code should be checked. Seasonality is ignored. Unlevered returns.
- **Where:** p. 141, p. 142, p. 143, p. 144

### VX back/front ratio mean reversion

- **Edge:** Empirically, the ratio of back-month to front-month VX is stationary.
- **Signals:** Linear z-score position on the ratio.
- **Parameters:** 15-day look-back.
- **Limitations:** No theoretical explanation. Much poorer before October 2008.
- **Where:** p. 144, p. 145

### VX vs ES mean reversion

- **Edge:** Inverse relation between volatility and equity index within a single regime.
- **Signals:** Portfolio = long 0.3906 VX + long 1 ES (price regression on post-August-2008 data). Trade when it deviates by one training residual std, Bollinger style.
- **Parameters:** Training on the first 500 days after August 2008. Multipliers $1,000 (VX) and $50 (ES). Residual std $2,047.
- **Limitations:** Regime-dependent (separate pre- and post-2008 regimes).
- **Where:** p. 147, p. 148

### Time-series momentum on futures (TU, BR, HG)

- **Edge:** Persistent sign of roll return makes long-horizon returns autocorrelated.
- **Signals:** Daily, go long if close > close lookback days earlier, short if below. Position = sum of the last holddays signals, each with 1/holddays of capital.
- **Parameters:** TU 250/25; BR 100/10; HG 40/40. Pairs chosen from correlation tests on non-overlapping samples.
- **Limitations:** Few independent trades, so high data-snooping risk. Momentum crashes after crises. Corn does not fit the explanation.
- **Where:** p. 153, p. 154, p. 155, p. 156, p. 157

### Roll-return threshold signal

- **Edge:** Trade the sign of the roll return directly.
- **Signals:** Long if lagged annualized gamma > threshold, short if < -threshold, otherwise flat.
- **Parameters:** TU threshold 3% annualized.
- **Limitations:** Short test period (2009–2012).
- **Where:** p. 158

### XLE-USO roll-return arbitrage

- **Edge:** Extract CL roll return using producer equities as a spot proxy.
- **Signals:** When CL is in contango, short USO and long XLE. In backwardation, long USO and short XLE.
- **Parameters:** Daily signal from the CL term structure.
- **Limitations:** Relies on XLE tracking spot oil.
- **Where:** p. 160

### VX-ES roll-return momentum (Simon-Campasano)

- **Edge:** Large negative VX roll yield in contango, hedged with ES.
- **Signals:** If front VX - VIX > 0.1 x trading days to settlement, short 0.3906 VX and short 1 ES. If VX is below VIX by that amount, buy both. Hold one day.
- **Parameters:** Hedge ratio 0.3906 from a price regression.
- **Limitations:** Hedge ratio estimated on adjacent data.
- **Where:** p. 161, p. 162

### Cross-sectional 12-month momentum (commodities and S&P 500 stocks)

- **Edge:** Persistence of relative returns (roll returns for commodities, slow news diffusion for stocks).
- **Signals:** Rank daily by 252-day return. Commodities: long the top one, short the bottom one. Stocks: long top 50, short bottom 50. Positions overlap over the holding period.
- **Parameters:** lookback=252, holddays=25, topN=50 (stocks).
- **Limitations:** Crashed in 2008–2009 (APR -33% commodities, -30% stocks) and had not recovered at the time of writing.
- **Where:** p. 163, p. 164, p. 165

### Opening gap momentum (FSTX futures, GBPUSD)

- **Edge:** Stops triggered at the open cascade, and overnight news moves price.
- **Signals:** Long at the open if open > previous high x (1+0.1 sigma); short if open < previous low x (1-0.1 sigma). sigma = lagged 90-day std of close-to-close returns. Exit at the close. Skip the day if VIX(t-1) > 35.
- **Parameters:** entryZscore=0.1, 90-day std. For GBPUSD: open 5 a.m. ET, close 5 p.m. ET.
- **Limitations:** The printed return formula may have a sign typo. Performs poorly after high-VIX days.
- **Where:** p. 174, p. 175, p. 202

### Post-earnings announcement drift, intraday

- **Edge:** Slow diffusion of earnings news.
- **Signals:** For announcements between the previous 4 p.m. and today's 9:30 a.m., buy at the open if the close-to-open return ≥ 0.5 x the 90-day std of that return; short if ≤ -0.5 x std. Exit at the close.
- **Parameters:** lookback=90, threshold 0.5 std, capital divided by 30 (maximum daily positions).
- **Limitations:** The std is not lagged in the printed code. Denominator 30 introduces mild look-ahead. Holding overnight does not help.
- **Where:** p. 176, p. 179, p. 180

### Leveraged ETF close rebalancing momentum (DRN)

- **Edge:** Leveraged ETFs must trade in the direction of the day's move near the close.
- **Signals:** If DRN's return from the previous close to 15 minutes before the close is > 2%, buy; if < -2%, sell. Exit at the close.
- **Parameters:** Threshold ±2%, entry at close minus 15 minutes.
- **Limitations:** Depends on leveraged ETF assets and investor flows. Short backtest of about one year.
- **Where:** p. 181, p. 182

### Mutual fund pressure (Coval-Stafford)

- **Edge:** Forced buying and selling by funds with large flows.
- **Signals:** Quarterly: long the top decile and short the bottom decile of PRESSURE. Front-run predicted flows. Reverse stocks with the most selling over quarters t-4 to t-1.
- **Parameters:** Flow threshold ±5% of NAV, quarterly updates.
- **Limitations:** Holdings data arrive late. Slippage. Costly CRSP data. Returns are reported before costs.
- **Where:** p. 167, p. 168

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 30.8 percent | APR of Greenblatt magic formula | Top 30 stocks by return on capital and earnings yield, 1988-2004, vs 12.4 percent for S&P 500 (cited result) | backtest | p. 25 |
| 2.93 | Gaussian test statistic (mean/std x sqrt(n)) | TU 12-month momentum, held 1 month | backtest | p. 36, p. 37 |
| 1,166 | Number of 10,000 Monte Carlo series with average return at least as high as the backtest | TU momentum; null rejected with only 88 percent probability | backtest | p. 38 |
| 115 days | Half-life of mean reversion | USD.CAD daily | backtest | p. 66 |
| -3.64346635 | CADF t-statistic | EWA-EWC; 5% critical value -3.359 | backtest | p. 72 |
| 23 days | Half-life | EWA-EWC-IGE first Johansen eigenvector portfolio | backtest | p. 76 |
| 12.6 percent | APR (Sharpe 1.4) | Linear mean reversion on EWA-EWC-IGE, in-sample, no costs | backtest | p. 77, p. 78 |
| 10.9 percent | APR (Sharpe about 0.59) | GLD-USO linear price spread, 20-day look-back | backtest | p. 86 |
| 17.8 percent | APR (Sharpe 0.96) | GLD-USO Bollinger band, entry 1, exit 0 | backtest | p. 90 |
| 26.2 percent | APR (Sharpe 2.4) | Kalman filter EWA-EWC pair | backtest | p. 99 |
| 8.7 percent | APR (Sharpe 1.5) | Buy-on-gap, S&P 500, May 11, 2006 to April 24, 2012 | backtest | p. 112 |
| 46 percent | APR (Sharpe 1.27) | Short-on-gap mirror, same period | backtest | p. 113 |
| 4.5 percent | APR (Sharpe 1.3) | SPY vs 98 cointegrated constituents, January 2008 to April 2012 | backtest | p. 118 |
| 13.7 percent | APR (Sharpe 1.3) | Khandani-Lo cross-sectional mean reversion, S&P 500, January 2007 to December 2011 | backtest | p. 121 |
| 73 percent | APR (Sharpe 4.7) | Intraday open-to-close version of the cross-sectional reversal, before costs | backtest | p. 123 |
| 11 percent | APR (Sharpe 1.6) | AUD.USD vs CAD.USD Johansen, December 18, 2009 to April 26, 2012 | backtest | p. 130 |
| 6.2 percent | APR (Sharpe 0.54) including rollover | AUD.CAD linear mean reversion; 6.7 percent ignoring rollover | backtest | p. 133 |
| -7.1% | Annualized average roll return | CL crude oil (spot return 7.3%) | backtest | p. 139 |
| -50 percent | Average annualized VX roll return | VX in contango about three-quarters of the time (Simon and Campasano) | backtest | p. 140 |
| 8.3 percent | Unlevered APR (Sharpe 1.3) | CL 12-month calendar spread, January 2, 2008 to August 13, 2012 | backtest | p. 144 |
| 17.7 percent | APR (Sharpe 1.5) | VX back/front ratio, October 27, 2008 to April 23, 2012 | backtest | p. 145 |
| 12.3 percent | APR (Sharpe 1.4) | VX-ES mean reversion, July 29, 2010 to May 8, 2012 | backtest | p. 148 |
| 1.7 percent | APR on notional (Sharpe 1, max drawdown 2.5 percent) | TU 250/25 time-series momentum, June 2004 to May 2012 | backtest | p. 156 |
| 17.7% | APR (Sharpe 1.09) | BR 100/10 momentum | backtest | p. 157 |
| 2.1 | Sharpe ratio (APR 2.5 percent) | TU roll-return threshold strategy, 2009 to 2012 | backtest | p. 158 |
| 16 percent | APR (Sharpe about 1) | XLE-USO roll arbitrage, April 2006 to April 2012 | backtest | p. 160 |
| 6.9 percent | APR (Sharpe 1) | VX-ES roll-return momentum, July 2010 to May 2012 | backtest | p. 162 |
| -33 percent | APR | Commodity cross-sectional momentum, 2008-2009 (18 percent in 2005-2007) | backtest | p. 163 |
| 16.7 percent | Annualized average return (Sharpe 0.83) | Daniel and Moskowitz U.S. stock momentum 1947-2007 | backtest | p. 165 |
| 41 percent | Combined annualized return before costs | Coval-Stafford mutual fund pressure strategies | backtest | p. 168 |
| 13 percent | APR (Sharpe 1.4) | FSTX opening gap momentum, July 2004 to May 2012 | backtest | p. 174 |
| 6.7 percent | APR (Sharpe 1.5) | Intraday PEAD on S&P 500, January 2011 to April 2012 | backtest | p. 179 |
| 15 percent | APR (Sharpe 1.8) | DRN leveraged ETF close momentum, October 2011 to October 2012 | backtest | p. 181 |
| 0.96 | Growth rate g when all capital goes to strategy 2 vs 0.82 when scaled proportionally | Illustrative two-strategy Kelly example with broker cap of 2 | argument | p. 193 |
| 18.4 | Kelly leverage | AUD.CAD strategy test-set returns; Monte Carlo optimum about 19 | backtest | p. 194, p. 195 |
| 0.16 | Sharpe ratio on days after VIX>35 | FSTX opening gap strategy (overall Sharpe 1.4) | backtest | p. 202 |
| 457 basis points | Record TED spread | 2008 credit crisis | live | p. 202 |

## Limitations

- Backtest code omits transaction costs and often optimizes and evaluates on the same data, so results are inflated. The examples are prototypes, not tradable systems. (p. 15, p. 82, p. 205)
- Stock backtests use survivorship-biased data and consolidated open and close prices rather than primary-exchange prices. Both inflate mean-reversion results. (p. 106, p. 113)
- Several printed code listings have sign or variable inconsistencies: GLD-USO weights, the FSTX return sign, the PEAD unlagged std, the CPPI drawdown update and the calendar spread sign. Verify before reuse. (p. 86, p. 143, p. 174, p. 179, p. 199)
- For EWA-EWC-IGE the book claims three cointegrating relations at 95 percent, but the printed eigen statistics fall short of the critical values. (p. 75)
- Regime shifts (decimalization, Reg NMS, the uptick rule changes, the 2008 crisis) can make earlier backtests worthless. Momentum strategies broke down after 2008. (p. 42, p. 43, p. 169)
- Interday momentum relies on few independent trades, which raises the risk of data snooping. (p. 159, p. 169)
- Leverage optimization assumes the future return distribution matches the past. Drawdown limits derived from simulation do not bound future drawdowns. CPPI and stop losses fail against gaps and liquidity withdrawal. (p. 188, p. 197, p. 200)
- Crises are rare, so tests of risk indicators are very prone to data snooping. (p. 204)
- A high-frequency backtest may say little about live profitability, because results depend on order types, microstructure and other traders' reactions to your orders. (p. 41, p. 53)

## Quotes

> "high-frequency traders can profit only from slower traders." (p. 184)

> "prototype strategies" (p. 15)

## Glossary

- **Look-ahead bias**: Using information that was not yet available when generating a signal.
- **Data-snooping bias**: Overfitting free parameters or rules to random historical patterns.
- **Survivorship bias**: Data that exclude delisted securities.
- **Primary exchange price**: The auction open or close on the listing exchange, where MOO and MOC orders fill. It differs from the consolidated price.
- **Back-adjustment**: Removing roll gaps from continuous futures series, either additively (price) or multiplicatively (return).
- **Settlement price**: The exchange-determined daily futures price, usually reported as the close.
- **Hedge ratio**: Number of units of each asset in a spread portfolio.
- **Spread**: Market value of a long-short unit portfolio.
- **Stationary**: A series whose log-price variance grows more slowly than a random walk's (H<0.5).
- **Backwardation**: Near futures priced above far futures, giving positive roll return.
- **Contango**: Far futures priced above near futures, giving negative roll return.
- **Rollover interest**: Interest differential credited or debited on currency positions held past 5 p.m. ET.
- **Alternative uptick rule**: 2010 SEC rule: after a 10% drop, shorts must be priced above the national best bid through the next day.
- **PEAD**: Post-earnings announcement drift.
- **Order flow**: Signed transaction volume: positive for trades at the ask, negative for trades at the bid.
- **Momentum ignition (flipping)**: Posting a large bid to induce buying, then cancelling it.
- **Ticking (quote matching)**: Improving the best bid by one tick to front-run a large order.
- **Half-Kelly**: Using half of the Kelly-optimal leverage to allow for estimation error.
- **CPPI**: Constant proportion portfolio insurance: trading only a fraction D of equity to cap drawdown at D.
- **Pearson system**: Family of distributions fitted to the first four moments, used for Monte Carlo leverage optimization.
- **Colocation**: Hosting trading servers near or inside a broker's or exchange's data center to cut latency.
- **Complex event processing**: Event-driven, tick-level evaluation of compound rules.
