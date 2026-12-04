---
id: book-the-mathematics-of-money-management-ralph-vince-1992
title: "The Mathematics of Money Management: Risk Analysis Techniques for Traders"
authors: "Ralph Vince"
year: "1992"
topics: ["kelly-criterion", "position-sizing", "risk-management", "portfolio-construction", "leverage", "options", "statistical-testing", "optimization"]
source: {"pdf": "the-mathematics-of-money-management-ralph-vince-1992.pdf", "sha256": "4640e51d112efac2a291b8a7d1ffe4e7591c43a9563b9971244e3144fcdd8db4", "pages": 109}
distilled: {"date": "2026-12-04", "input_sha256": "c098677553ab9d53ae153ab397b141184dedd2908cfd1de11926ae3d102c9a6e", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 10, "cost_usd": 3.1568, "input_tokens": 379234, "output_tokens": 116265, "seconds": 784.955}
alerts: ["number '.262' (Optimal f under shrink .5 / stretch 1.6) does not appear in the input"]
---

# The Mathematics of Money Management: Risk Analysis Techniques for Traders

Ralph Vince, 1992

## TL;DR

- Position size matters as much as trade direction. Growth plotted against the fraction risked is a curve with one peak (optimal f), not a straight line. Risking more than the peak lowers growth and leads toward ruin even when the edge is positive. Missing the peak by about 15-20% on either side can cut terminal wealth by half or more. (p. 9, p. 17, p. 18)
- Optimal f is the fraction that maximizes the product of HPRs, HPR = 1 + f*(-trade/biggest loss). You size as one unit per (biggest loss / -f) of equity. Kelly gives the right answer only for two-outcome bets; applied to averaged trade data it understates f (.16 against a true .24 in the book's example). (p. 15, p. 16, p. 17)
- The fundamental equation of trading, estimated TWR = (AHPR^2 - SD^2)^(N/2), shows that cutting dispersion is worth as much as raising mean return. Stops, profit caps and options help only when they reduce SD more than they reduce the arithmetic mean. (p. 24, p. 25)
- Money management cannot rescue a negative-expectation system. It needs a positive edge that will persist. A simple system with a small edge across many markets is better than a heavily optimized high-profit one. Expect deep drawdowns at optimal f: at least f percent historically, often 30-95% for portfolios, and the longest drawdown lasting 35-55% of the sample. (p. 13, p. 18, p. 19, p. 34)
- For portfolios, compute daily HPRs of each market system at its optimal f, then find the unconstrained geometric-optimal weights where AHPR - 1 = variance. Trade one unit per (f$ / weight). For leveraged instruments, weight and quantity are different things. (p. 20, p. 82, p. 85, p. 87)
- Dilute risk dynamically. Split equity into a fixed inactive amount and an active amount traded at full optimal f. Over long horizons this beats static fractional f by a wide margin. Reallocate rarely, using investor tolerance, scenario f, share averaging or portfolio-insurance deltas, and cap active equity for margin. (p. 89, p. 90, p. 91, p. 92, p. 96)

## Key concepts

### Optimal f

- **Definition:** A number between 0 and 1. The account trades one unit for every (biggest loss / -f) dollars of equity, and the chosen f maximizes the geometric growth of a market system's HPR sequence.
- **Intuition:** Too small a stake grows the account slowly. Too large a stake lets losses compound until growth drops geometrically and eventually reaches ruin. There is a single peak between the two.
- **When to use:** Sizing a positive-expectation market system under fixed-fractional reinvestment.
- **Where:** p. 8, p. 9, p. 16, p. 17

### HPR, TWR and geometric mean

- **Definition:** HPR is 1 plus the period return. TWR is the product of HPRs, i.e. the multiple of the starting stake. G is the Nth root of TWR, the growth factor per trade.
- **Intuition:** Under compounding, it is the multiplicative mean that counts. A single HPR of 0 wipes out the account.
- **When to use:** Ranking systems or portfolios that will be traded with reinvestment.
- **Where:** p. 7, p. 14, p. 15

### Geometric average trade (GAT)

- **Definition:** (G - 1) times f$. It is the dollar expectation per contract per trade under fixed-fraction reinvestment.
- **Intuition:** Under fixed fractional sizing, losses fall on larger positions and wins on smaller ones. GAT is therefore below the arithmetic average trade.
- **When to use:** Comparing systems on a compounding basis, and as an input to the threshold to geometric.
- **Where:** p. 17, p. 18

### Fundamental equation of trading

- **Definition:** Estimated TWR = (AHPR^2 - SD^2)^(N/2). Geometrically, A^2 = G^2 + SD^2: the arithmetic mean is the hypotenuse and G and dispersion are the legs.
- **Intuition:** More dispersion requires a higher arithmetic return to keep the same geometric growth. Lowering SD raises G.
- **When to use:** Judging stops, targets, option overlays and filters.
- **Where:** p. 23, p. 24

### Market system and dependency splitting

- **Definition:** A market system is one approach applied to one market. When trades are dependent (for example, after a win versus after a loss), or when there are pyramid add-ons, each case is treated as its own market system with its own f.
- **Intuition:** Each state should get its own optimal fraction, sized as if that state were repeated indefinitely.
- **When to use:** When the runs test or serial correlation shows strong, robust dependency.
- **Where:** p. 7, p. 12, p. 28

### Threshold to geometric

- **Definition:** The equity level at which going from 1 contract to 2 starts to pay off: T = (AAT/GAT) * f$.
- **Intuition:** With whole contracts, compounding too early adds less than the arithmetic edge a single contract earns.
- **When to use:** Small accounts that cannot trade fractional units.
- **Where:** p. 26, p. 27

### Equalized optimal f

- **Definition:** Converts past trade P&L to percentages of entry price and rescales them to the current price before computing f. As a result f$ moves with price.
- **Intuition:** A $2 move at a $20 price carries different risk from a $2 move at a $100 price.
- **When to use:** Histories that span very different price levels. The author prefers this as a proxy for the next trade.
- **Where:** p. 31, p. 32

### Parametric optimal f

- **Definition:** Fits a probability distribution to the trade outcomes (Normal, the author's adjustable four-parameter distribution, or scenarios). Each discretized outcome contributes an HPR raised to its probability, and f is chosen to maximize the probability-weighted geometric mean.
- **Intuition:** This allows what-if analysis and allows for losses larger than any yet seen. It does not require a long trade history.
- **When to use:** Mechanical traders (adjustable distribution) and what-if stress testing.
- **Where:** p. 42, p. 44, p. 47, p. 54

### Adjustable characteristic distribution

- **Definition:** Y = (1/(|(X-LOC)*SCALE|^KURT + 1))^C, where C depends on SKEW. The four parameters are fitted to standardized trades by minimizing the K-S statistic, and the CDF is obtained by numerical area summation.
- **Intuition:** One flexible unimodal shape can mimic fat tails, peakedness and skew without claiming to describe the process that generated the data.
- **When to use:** Modeling trade P&L distributions that are not Normal.
- **Where:** p. 50, p. 51, p. 52, p. 53

### Bounding parameters

- **Definition:** The sigma range and number of points used to discretize a parametric distribution. The worst bound largely determines f$.
- **Intuition:** Widening both bounds pushes f toward 0. Widening only the upside pushes f toward 1. The choice should reflect the extremes expected over the finite horizon you will actually trade.
- **When to use:** Every parametric f calculation.
- **Where:** p. 44, p. 55, p. 56

### Scenario-planning f

- **Definition:** Each scenario gets a probability and an outcome, and the optimal f is solved over them. The result is the share of a resource to commit now.
- **Intuition:** This covers a range of possible futures instead of a single straight-line forecast.
- **When to use:** Discretionary traders, asset allocation, and setting the active-equity share.
- **Where:** p. 57, p. 58, p. 59, p. 92

### Geometric optimal portfolio

- **Definition:** The point on the unconstrained frontier (weights may sum to more than 1) where AHPR - 1 = V, or equivalently where the Lagrange multiplier L1 = -2. It has the highest GHPR.
- **Intuition:** Leverage is set by maximum growth, not by investor risk aversion. For a cash portfolio, the tangent portfolio scaled by q = (E - RFR)/V gives the same answer.
- **When to use:** Combining several market systems at their optimal f.
- **Where:** p. 82, p. 84, p. 85, p. 87

### Dynamic fractional f

- **Definition:** Equity is split into a constant inactive amount and an active amount. Full optimal f is traded on the active amount only, so the effective fraction floats with equity.
- **Intuition:** It carries built-in portfolio insurance with a floor at the inactive amount and asymptotically beats static dilution.
- **When to use:** Whenever full-f drawdowns cannot be tolerated.
- **Where:** p. 89, p. 90, p. 95

### Arc sine laws and drawdown duration

- **Definition:** In a random walk, the equity curve tends to spend long stretches on one side of its expectation line, and extremes cluster near the start or end of the sample.
- **Intuition:** Long periods in drawdown are normal and do not by themselves show that the system has failed.
- **When to use:** Setting client and trader expectations about time spent in drawdown.
- **Where:** p. 33, p. 34

### Type I vs Type II error in dependency

- **Definition:** Wrongly assuming dependency pushes f to the right of the peak and causes real losses. Wrongly assuming independence only costs forgone profit.
- **Intuition:** The default should be independence unless the evidence is overwhelming across markets and parameter values.
- **When to use:** Before changing system rules to exploit apparent dependency.
- **Where:** p. 12, p. 13

## Formulas

### Runs test Z

$$
Z=\frac{N(R-0.5)-X}{\left[\frac{X(X-N)}{N-1}\right]^{1/2}},\quad X=2WL
$$

- $N$: total trades
- $R$: total runs (sign changes + 1)
- $W$: winning trades
- $L$: losing trades (a zero P&L trade counts as a loss)
- **Use:** Tests win/loss sequence dependency. Negative Z means wins tend to follow wins; positive Z means wins and losses alternate. The author requires at least 95.45% confidence and 30+ trades.
- **Where:** p. 10

### Kelly criterion (Bernoulli outcomes)

$$
f=\frac{(B+1)P-1}{B}
$$

- $f$: fraction to bet
- $P$: win probability
- $B$: win amount / loss amount
- **Use:** Optimal fraction for two-outcome bets only. Applied to averaged trade data it misstates f.
- **Where:** p. 16

### Empirical optimal f HPR and TWR

$$
TWR(f)=\prod_{i=1}^{N}\left(1+f\,\frac{-Trade_i}{BiggestLoss}\right),\quad G=TWR^{1/N}
$$

- $Trade_i$: P&L of trade i on a 1-unit basis
- $BiggestLoss$: largest losing trade (negative)
- $f$: tested fraction in (0,1]
- $N$: number of trades
- **Use:** Search f from .01 to 1 and keep the f with the highest TWR. Size as one unit per BiggestLoss/(-f) of equity.
- **Where:** p. 16, p. 17

### Geometric average trade

$$
GAT=(G-1)\cdot\frac{BiggestLoss}{-f}
$$

- $G$: geometric mean HPR at optimal f
- $f$: optimal f
- **Use:** Dollar expectation per contract under fixed-fraction reinvestment.
- **Where:** p. 17, p. 18

### Estimated geometric mean / fundamental equation

$$
G\approx(AHPR^2-SD^2)^{1/2},\qquad TWR\approx(AHPR^2-SD^2)^{N/2}
$$

- $AHPR$: arithmetic mean HPR
- $SD$: population standard deviation of HPRs
- $N$: number of trades/periods
- **Use:** Shows the trade-off between mean and dispersion. Used to evaluate rule changes and option overlays.
- **Where:** p. 21, p. 23, p. 24

### Daily HPR for portfolio inputs

$$
HPR_{daily}=\frac{A}{B}+1
$$

- $A$: day's dollar P&L on 1 unit
- $B$: optimal f in dollars (f$)
- **Use:** Puts market systems on a common footing so that means, variances and correlations can be computed for portfolio optimization.
- **Where:** p. 20, p. 85

### Small-account starting allocation

$$
A=\max\left\{\frac{BiggestLoss}{-f},\ Margin+|Drawdown|\right\},\quad K=\mathrm{INT}\left(\frac{Equity-A}{BiggestLoss/(-f)}\right)+1
$$

- $A$: dollars allocated to first contract
- $Margin$: initial margin
- $Drawdown$: historical max drawdown on 1 unit
- $K$: contracts to trade
- **Use:** Starting from one contract, ensures a repeat of the historical drawdown would still leave initial margin.
- **Where:** p. 26

### Threshold to geometric

$$
T=\frac{AAT}{GAT}\cdot\frac{BiggestLoss}{-f}
$$

- $AAT$: arithmetic average trade
- $GAT$: geometric average trade
- **Use:** Equity at which to switch from 1 contract to fixed-fractional trading.
- **Where:** p. 26

### Fractional f conversion

$$
FAHPR=(AHPR-1)FRAC+1,\ FSD=SD\cdot FRAC,\ FGHPR=(FAHPR^2-FSD^2)^{1/2}
$$

- $FRAC$: fraction of optimal f used
- $AHPR, SD$: arithmetic mean HPR and SD at full f
- **Use:** Gives the growth and dispersion of a diluted f.
- **Where:** p. 29, p. 90

### Expected trades to a goal

$$
N_{static}=\frac{\ln Goal}{\ln FGHPR},\qquad N_{dynamic}=\frac{\ln\left(\frac{Goal-1}{ACTV}+1\right)}{\ln G}
$$

- $Goal$: target TWR multiple
- $ACTV$: active equity fraction
- $G$: geometric mean at full f
- **Use:** Compares static and dynamic fractional f by expected time to reach a goal.
- **Where:** p. 30, p. 90

### Parametric HPR and geometric mean

$$
HPR_i=\left(1+\frac{L_i}{W/(-f)}\right)^{P_i},\quad G=\left(\prod_i HPR_i\right)^{1/\sum_i P_i}
$$

- $L_i$: P&L of discretized outcome or scenario i
- $W$: worst outcome (negative)
- $P_i$: associated probability
- **Use:** Optimal f on the Normal distribution, the adjustable distribution, scenarios or binned data.
- **Where:** p. 47, p. 58, p. 60

### Normal what-if outcome mapping

$$
D=(U\cdot Shrink)+(S\cdot E\cdot Stretch)
$$

- $U$: mean trade
- $S$: standard deviation
- $E$: standard value
- $Shrink, Stretch$: multipliers on the mean and the dispersion
- **Use:** Stress-tests f under a deteriorating edge or wider dispersion.
- **Where:** p. 45

### K-S significance

$$
SIG=\sum_{j=1}^{\infty}\left((j\bmod 2)\cdot4-2\right)e^{-2j^2(\sqrt{N}D)^2}
$$

- $D$: max absolute CDF difference
- $N$: number of trades
- **Use:** Measures goodness of fit when fitting the adjustable distribution.
- **Where:** p. 49, p. 50

### Adjustable distribution density

$$
Y=\left(\frac{1}{|(X-LOC)\cdot SCALE|^{KURT}+1}\right)^{C},\ C=\sqrt{1+|SKEW|^{|1/(X-LOC)|}\,\mathrm{sign}(X)(-\mathrm{sign}(SKEW))}
$$

- $X$: standardized value
- $LOC$: location in standard units
- $SCALE$: >0, scale
- $KURT$: >0, peakedness
- $SKEW$: in [-1,1]
- **Use:** Flexible unimodal model of trade P&L. The CDF comes from numerical area summation.
- **Where:** p. 51, p. 52

### Long option HPR for optimal f

$$
HPR(T,U)=\left(1+f\left(\frac{Z(T,U-Y)}{S}-1\right)\right)^{P(T,U)}
$$

- $Z(T,U-Y)$: model option price at underlying U-Y with time T left
- $S$: current option price
- $P(T,U)$: 1-tailed probability of underlying at U
- $Y$: expected underlying minus current price
- **Use:** Optimal f and exit date for an option. For short options use (1 - Z/S); multi-leg positions sum the leg terms.
- **Where:** p. 67, p. 70, p. 72

### Black futures option model

$$
C=Ue^{-RT}N(H)-Ee^{-RT}N(H-V\sqrt{T}),\ H=\frac{\ln(U/E)}{V\sqrt{T}}+\frac{V\sqrt{T}}{2}
$$

- $U$: underlying price
- $E$: strike
- $T$: years to expiry
- $V$: annual volatility
- $R$: risk-free rate
- $N()$: cumulative Normal
- **Use:** Gives the Z values used in the option HPRs.
- **Where:** p. 64

### Portfolio variance

$$
V=\sum_i\sum_j X_iX_jR_{ij}S_iS_j
$$

- $X_i$: weight
- $R_{ij}$: correlation
- $S_i$: SD of component i
- **Use:** Minimized subject to return and budget constraints with Lagrange multipliers.
- **Where:** p. 75

### Geometric optimal portfolio condition

$$
AHPR-1=V\quad(\text{equivalently } L_1=-2 \text{ on the unconstrained frontier})
$$

- $AHPR$: portfolio arithmetic mean HPR
- $V$: portfolio variance of HPRs
- **Use:** Identifies the growth-maximizing portfolio.
- **Where:** p. 82, p. 87

### Optimal leverage of tangent portfolio

$$
q=\frac{E-RFR}{V}
$$

- $E$: tangent portfolio expected return
- $V$: tangent portfolio variance
- $RFR$: borrowing/lending rate (0 for futures)
- **Use:** Scales the constrained tangent weights up to the geometric optimal weights.
- **Where:** p. 87

### Share-averaging withdrawal rate

$$
P=1-INACTIVE^{1/N},\qquad N=\frac{\ln INACTIVE}{\ln(1-P)}
$$

- $INACTIVE$: inactive equity fraction
- $N$: periods until a stagnant program terminates
- $P$: percentage of total equity moved to inactive each period
- **Use:** Systematic reallocation and profit taking.
- **Where:** p. 92, p. 93

### Margin-constrained active fraction

$$
U=\frac{\sum_{i=1}^{N} f\$_i}{\left(\sum_{i=1}^{N} margin\$_i\right)N}
$$

- $f$_i$: system i optimal f$ divided by its weight
- $margin$_i$: initial margin
- $N$: number of systems
- **Use:** Upper limit on the active/total equity ratio (capped at 1, and also at 1/highest weight).
- **Where:** p. 96, p. 97

### Hedge ratio from optimal f

$$
H=f\cdot\frac{A}{E},\qquad f=\sum_i f_iW_i
$$

- $H$: hedge ratio (equal to call delta)
- $A$: active equity
- $E$: total equity
- $W_i$: portfolio weight
- **Use:** Links dynamic fractional f to portfolio insurance. Setting delta/f = A/E gives a reallocation rule.
- **Where:** p. 94, p. 95

### Fisher Z for serial correlation

$$
Z=\frac{0.5\ln\frac{1+r}{1-r}}{(1/(N-3))^{1/2}}
$$

- $r$: lag-1 correlation of trade P&Ls
- $N$: number of trades
- **Use:** Turns serial correlation into a confidence level.
- **Where:** p. 109

## Strategies

### Empirical optimal f position sizing

- **Edge:** Maximizes long-run geometric growth of a system that already has a positive edge, and minimizes expected time to a wealth target.
- **Signals:** No entry signals of its own. It sits on top of any positive-expectation system or discretionary method.
- **Parameters:** Take the 1-unit trade P&L list, net of costs. Loop f from .01 to 1 in .01 steps and stop at the first decline in TWR. f$ = biggest loss/(-f). Contracts = INT(equity/f$), always rounded down. Recompute as equity changes; use the threshold to geometric for small accounts.
- **Limitations:** Optimal only for past data. Results are highly sensitive to the biggest loss, which future trades can exceed. Drawdowns are at least f percent. Overestimated f (for example from illusory dependency) puts you right of the peak, which is costly. Requires the edge to persist.
- **Where:** p. 16, p. 17, p. 18, p. 26

### 20-day channel breakout traded with at-the-money options (OEX 1987 illustration)

- **Edge:** Long options cap the worst loss and cut dispersion more than mean return, which raises the geometric mean at optimal f.
- **Signals:** Each day, compute the 20-day highest high and lowest low. Buy on a stop at the high and sell short on a stop at the low; if the open gaps through the level, enter at the open. The system is always in the market. Option variant: buy an ATM call on a long signal and an ATM put on a short signal.
- **Parameters:** Options are 6 months to expiry and priced by Black-Scholes using 20-day historical volatility, a 6% risk-free rate and a 260.8875-day year. Sizing is at optimal f.
- **Limitations:** Only 6 trades, with theoretical rather than traded option prices; the author calls it an extreme example. Buying options is not always better than holding the underlying, so check each case with the fundamental equation.
- **Where:** p. 25

### Parametric optimal f on the Normal distribution with shrink/stretch stress

- **Edge:** Covers the full range of outcomes, needs only the mean and SD, and allows what-if tests of a decaying edge.
- **Signals:** Sizing overlay.
- **Parameters:** Bounds of ±3 to 5 sigma, with at least 10 points per sigma (example: 61 points over ±3). Inputs are the mean and population SD net of costs. Stress with shrink (for example .5) and stretch (for example 1.6). HPR_i = (1+L_i/(W/-f))^P_i, and maximize G = TWR^(1/ΣP). Trade INT(equity/(W/-f)).
- **Limitations:** Trade P&L is usually far from Normal (chi-square significance .000002419 on the example). The worst-case bound drives sizing, so a loss beyond the bound is not budgeted for. In the example the Normal fit put f slightly right of the empirical peak.
- **Where:** p. 44, p. 45, p. 47, p. 48, p. 100

### Adjustable-distribution optimal f with asymmetric bounds

- **Edge:** A smooth fitted distribution should estimate f for future trades better than a lumpy sample.
- **Signals:** Sizing overlay for mechanical systems.
- **Parameters:** Standardize the trades. Fit LOC, SCALE, SKEW and KURT by brute-force grid search minimizing the K-S statistic: SCALE and KURT first over 3 to .5, then refine. Build the CDF from density bars spanning at least 2 sigma beyond the bounds, with a step of .01 to .1. Set the loss bound beyond the historical worst (example: -4 instead of -2.96) and keep the profit bound at the historical best (+6.94); use 300 points. Refit often.
- **Limitations:** Optimal for the model, not for reality, and invalid once a bound is violated. Sizing is very sensitive to the bounds (f ranges from .053 to .999 across choices). Parameters drift. Use long options to defend against losses beyond the bounds.
- **Where:** p. 52, p. 54, p. 55, p. 56

### Scenario-planning allocation

- **Edge:** Commits the growth-optimal share of capital given subjective scenario probabilities.
- **Signals:** Discretionary scenarios, each with a probability and an outcome. Probabilities must not overlap and must sum to 1; at least one outcome must be negative and the expectation must be positive.
- **Parameters:** Solve f with the parametric HPR formula. For asset allocation, put fraction f in stocks and the rest in cash. For a single project, commit worst outcome/f. Choose between alternatives by the highest geometric mean at each one's own optimal f, not by arithmetic expectation.
- **Limitations:** Only as good as the probabilities. Drawdowns on the allocated portion can approach 100%. Three scenarios are too crude.
- **Where:** p. 57, p. 58, p. 59

### Optimal f and optimal exit date for a single option or multi-leg position

- **Edge:** With bounded downside and a widening window of outcomes, early exit can show positive geometric expectation even on a fairly priced option. Adding a directional forecast increases it.
- **Signals:** Optional directional bias, entered as a daily drift in the expected underlying price.
- **Parameters:** For each candidate exit day up to expiry, enumerate underlying ticks within ±8 SD using U*e^(±X V sqrt(t)). Use the option HPR formula with Y-correction for parity. Search f in [0,1] and pick the day and f with the highest G above 1. Contracts = INT(equity/(S/f)). Subtract commissions from Z. Rerun daily.
- **Limitations:** Inherits the pricing-model assumptions (constant volatility, lognormal prices, European exercise). Without a bias the expectation is tiny and disappears after 1-2 days in the example. The search becomes expensive with many legs. Valid only for causal or random (zero-correlation) relationships.
- **Where:** p. 67, p. 68, p. 69, p. 70, p. 71, p. 72

### Geometric optimal multi-system portfolio

- **Edge:** Low or negative correlation between system equity changes raises the geometric mean. Allocations may sum to more than 100%.
- **Signals:** Daily HPRs of each market system on 1 unit at its own optimal f, with all systems equalized or none.
- **Parameters:** Compute AHPR, SD and pairwise correlations (optionally on detrended equity). Solve the Lagrangian matrix with a non-interest-bearing cash dummy and a large weight-sum S (start at 3 × the number of systems; raise it until NIC appears). Iterate E until AHPR-1 = V. Drop components with negative weights and any zero-variance component that earns a return. Trade one unit per f$/weight. Recompute about every 3 months, or whenever markets rotate in or out.
- **Limitations:** Correlations estimated from non-overlapping trades can be misleadingly low, so adjust them upward, never downward. Each added system brings diminishing benefit and more efficiency loss from simultaneous outcomes, so prefer a handful. Expected drawdowns are large (30-95%). Weights above 1 can wipe out active equity on a repeat of the largest loss.
- **Where:** p. 20, p. 21, p. 22, p. 84, p. 85, p. 86, p. 97

### Dynamic fractional f with reallocation

- **Edge:** Trading full f on an active slice gives far faster asymptotic growth than static dilution, with a hard floor at the inactive equity.
- **Signals:** Reallocation triggers: price or equity levels (for example +100% on the initial stake, or active equity unable to support one contract), or the calendar (quarterly).
- **Parameters:** Choose the initial active % by tolerated loss, by scenario f (example .11), or by a portfolio-insurance delta divided by the sum of weights. Optionally move P = 1 - INACTIVE^(1/N) of total equity to inactive each period (example 2.2% per quarter for 80% inactive over 10 quarters), checking FG^N ≤ G^N·FRAC + 1 - FRAC. Cap active/total at the margin limit U and at 1/max weight.
- **Limitations:** After big gains, active equity dwarfs inactive and full-f drawdowns return. Over short horizons static dilution reaches a goal faster. Frequent reallocation turns the method into static f. Futures carry unlimited liability beyond the inactive floor.
- **Where:** p. 89, p. 90, p. 91, p. 92, p. 93, p. 95, p. 96

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 10.55 | TWR at optimal f = .25 | Coin game paying +2/-1 at 50/50, 40 bets | argument | p. 9 |
| 4.66 | TWR at f = .1 or .4 | Same coin game; less than half the TWR at the peak | argument | p. 9 |
| .24 | True optimal f vs Kelly-averaged .16 | 9-trade example sequence | argument | p. 16, p. 17 |
| 9313.312 | TWR at f=.24 after 900 bets (vs 3490.761 at f=.16) | 9-trade sequence repeated 100 times | argument | p. 17 |
| $127,482 | Ending stake from $2.50 at optimal f .4 | +5/-1 coin game, 40 bets | argument | p. 18 |
| 1.2166 | Geometric mean at optimal f, option version (vs 1.12445 underlying) | OEX 20-day breakout, 1987, theoretical Black-Scholes option prices, 6 trades | backtest | p. 25 |
| 224% | Gain, option version (vs 102% underlying) | OEX 20-day breakout, 1987 | backtest | p. 25 |
| $102.73 | Profit with a combined bank (vs $42.38 with separate banks) | Two negatively correlated 2:1 games, $100 start, 6 plays | argument | p. 27 |
| 31.44% | Extra time needed to double at half f vs full f | Coin game, 15.46996 vs 11.76993 trades | argument | p. 30 |
| 35 to 55% | Typical duration of the longest drawdown as a share of the period examined | Author's observation for optimal-f systems or portfolios; no data shown | argument | p. 34 |
| .744 | Optimal f from the Normal model | 232-trade example, ±3 sigma, 61 points, $1,000 per point | projection | p. 47 |
| $6,585.44 | Equity per contract, Normal parametric (vs $7,918.04 empirical) | 232-trade example | projection | p. 47, p. 48 |
| .262 | Optimal f under shrink .5 / stretch 1.6 | 232-trade example what-if; 1 contract per $31,305.92 | projection | p. 48 |
| .0835529 | K-S statistic of the adjustable distribution fit | 232 trades; LOC .02, SCALE 2.76, SKEW 0, KURT 1.78 | backtest | p. 54 |
| .837 | Optimal f with bounds -4 / +6.94 sigma | 232 trades, adjustable distribution; 1 contract per $7,936.41 | projection | p. 56 |
| $877,192.35 | Optimal commitment at f = .57 | Hypothetical XYZ new-product scenarios | argument | p. 59 |
| 1.0453 | Geometric mean of Decision Black (vs 1.0123 for White) | Scenario choice example; Black has lower arithmetic expectation | argument | p. 59 |
| .0806 | Optimal f for a 100 call exited next day | Black model, 20% volatility, 5% rate, 8 SD window, unbiased | projection | p. 70 |
| 83.49894 | Trades until geometric TWR overtakes arithmetic TWR | GHPR 1.01542 vs AHPR 1.031 | argument | p. 83 |
| 1.142833 | Geometric mean of the unconstrained geometric optimal portfolio | Toxico/Incubeast/LA Garb hypothetical; E = V = .2457 | projection | p. 85 |
| 1.919529715 | Leverage multiplier q applied to the tangent portfolio | Hypothetical three-stock example, RFR 0 | projection | p. 87 |
| 125.2458 | Days to double, dynamic .1 f (vs 269.3404 static) | Illustrative system with daily G 1.01933 | argument | p. 90 |
| .4167 | Maximum active/total equity ratio under the margin constraint | Three-system margin example | argument | p. 96 |
| 22,492 | Trials needed at 51% wins for 3-sigma confidence | Binomial sample-size illustration, 1:1 payoff | argument | p. 103 |

## Limitations

- Every method assumes a positive expectation that will persist. None of them improves entries or exits, and none can turn a losing system into a winner. (p. 5, p. 13)
- With unlimited liability, an infinite horizon implies certain ruin. Only limited-liability positions (long options), a finite horizon, or quitting at a preset goal avoid it. (p. 6, p. 63)
- Optimal f depends heavily on the biggest loss, and future losses can exceed it through gaps and limit moves. The author advises against shrinking it in calm markets. (p. 30, p. 31, p. 47)
- Optimal f produces very large drawdowns (at least f percent; typically 30-95% for portfolios). Diversification raises G but barely reduces worst-case drawdown. (p. 18, p. 19, p. 22)
- Parametric f is optimal only for the fitted model and its chosen bounds. Results swing widely with the bounds, and the distribution parameters drift. (p. 55, p. 56)
- The efficient-frontier methods require finite variance. Correlations estimated from systems that rarely held positions together can be misleadingly low. (p. 74, p. 97)
- The option-based methods inherit Black-Scholes assumptions: known constant volatility, lognormal prices, constant rates and European exercise. (p. 65)
- Most numerical results are hypothetical illustrations. The only system backtest is a 6-trade OEX example priced with theoretical options. The source also contains arithmetic and print errors, for example a margin total of $96,000 where the arithmetic gives $98,000. (p. 25, p. 96)
- Filters that reduce drawdown often just move the trader to a fraction of optimal f. Using the post-filter f brings the drawdowns back. (p. 97)

## Quotes

> "in a negative expectation game, there is no money-management scheme that will make you a winner." (p. 13)

> "Optimal f is like plutonium. It gives you a tremendous amount of power, yet it is dreadfully dangerous." (p. 19)

> "The degree of risk and safety for any investment is not a function of the investment itself, but rather a function of asset allocation." (p. 89)

## Glossary

- **HPR**: Holding period return: 1 plus the period's percentage gain or loss.
- **TWR**: Terminal wealth relative: the product of HPRs, i.e. the ending stake as a multiple of the starting stake.
- **f$**: Dollars of equity per traded unit: biggest loss divided by -f, or that amount divided by the portfolio weight.
- **Market system**: A given trading approach applied to a given market. Dependent subsets and add-ons count as separate market systems.
- **Unit**: The base trading quantity used for HPRs, such as 1 contract or 100 shares.
- **Shrink / Stretch**: What-if multipliers on the mean and the standard deviation in Normal parametric f.
- **NIC**: Non-interest-bearing cash: a dummy component with HPR 1.0 used to solve the unconstrained portfolio.
- **Active / inactive equity**: In dynamic fractional f, the inactive part is a fixed dollar amount and the active part is total equity minus that amount, traded at full f.
- **Static fractional f**: Trading a constant fraction of optimal f on total equity.
- **Threshold to geometric**: The equity level at which moving from constant contracts to fixed-fractional sizing starts to pay off.
- **Equalized data**: Trade P&L converted to percentages and rescaled to the current price.
- **Capital Market Line**: Line from the risk-free rate tangent to the efficient frontier. Its slope is the Sharpe ratio.
- **Share averaging**: Withdrawing a constant percentage or share count each period so that exits are spread over time.
- **Bounding parameters**: The sigma range and number of points used to discretize a parametric distribution.
