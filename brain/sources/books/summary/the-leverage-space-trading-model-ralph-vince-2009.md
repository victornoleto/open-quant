---
id: book-the-leverage-space-trading-model-ralph-vince-2009
title: "The Leverage Space Trading Model: Reconciling Portfolio Management Strategies and Economic Theory"
authors: "Ralph Vince"
year: "2009"
topics: ["position-sizing", "kelly-criterion", "leverage", "portfolio-construction", "risk-management", "optimization", "behavioral-finance", "new:drawdown-constraints"]
source: {"pdf": "the-leverage-space-trading-model-ralph-vince-2009.pdf", "sha256": "a4cfc587b0931fc30fe029fc2a6f306d601aab4be6f2953a938b0d6a24adcd09", "pages": 206}
distilled: {"date": "2026-12-04", "input_sha256": "1b865832ac114f94099ffd0043bfca295b0baa1f35847539628f3b867db6c2d8", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 6, "cost_usd": 1.6157, "input_tokens": 192210, "output_tokens": 59445, "seconds": 402.483}
---

# The Leverage Space Trading Model: Reconciling Portfolio Management Strategies and Economic Theory

Ralph Vince, 2009

## TL;DR

- Every position has an f coordinate, whether the trader knows it or not: f = |worst-case loss per unit| / (equity per unit), bounded 0 to 1. f measures leverage even in an unlevered cash account, and margin does not enter into it. Unless you trade a fixed fraction, your f drifts as equity changes. Holding a constant number of units pushes f toward 0 as equity rises and toward 1 as it falls. (p. 35, p. 39, p. 58, p. 164, p. 172)
- Over repeated plays, growth follows a single-peaked curve in f. Moving left of the peak cuts drawdown roughly linearly but cuts return geometrically, and the cost grows with the number of plays. Moving right of the peak adds drawdown without adding growth. Past a certain point (f = .5 for the 2:1 coin), continued play leads to ruin with certainty. Arbitrary fractions such as 'half Kelly' have no special status. (p. 54, p. 55, p. 57, p. 58)
- For several components, optimise the f vector jointly by maximising the probability-weighted geometric mean HPR over a table of joint scenarios built from discrete empirical bins. Joint probabilities replace correlation, which the author shows rises sharply on large-move days (crude/gold .18 overall vs .61 on 3-sigma days). (p. 78, p. 79, p. 85, p. 101)
- Treat risk as the probability of a given drawdown within a horizon, RD(b,q). Compute it by enumerating or randomly sampling scenario sequences, then use it as a constraint: any f set that breaches it gets GHPR = 0. In the 3-system example, the constraint cuts GHPR from 1.249 to 1.087 and gives RD(0.8) = 9.8% over 12 months. (p. 128, p. 129, p. 151)
- The estimated geometric mean is EGM = sqrt(AHPR^2 - SD^2). A drop in HPR dispersion helps growth as much as an equal rise in mean HPR. A low-expectation, low-dispersion system can therefore compound faster than a high-expectation, high-dispersion one. (p. 64, p. 66, p. 67)
- Investors want to be profitable by a set horizon more than they want maximum wealth. A 'small Martingale' migration function, with exponents z- and z+, maximises the probability of profit at horizon q under a drawdown constraint and can be run from a simple spreadsheet. (p. 156, p. 171, p. 175, p. 187, p. 188)

## Key concepts

### Optimal f

- **Definition:** The fraction f in [0,1], scaled by the worst-case loss, that maximises the geometric mean holding-period return (equivalently TWR) of a scenario distribution or a trade stream.
- **Intuition:** When bet size depends on current equity, the long-run multiple is a product of returns. Maximising its log gives the growth-optimal size, of which Kelly's formula is the two-outcome special case.
- **When to use:** Use it to find the peak of the leverage curve for one market system, as a reference point for any sizing rule.
- **Where:** p. 26, p. 32, p. 61, p. 62

### Leverage space

- **Definition:** The (N+1)-dimensional terrain of GHPR or TWR over the f values of N simultaneous components, each bounded 0 to 1.
- **Intuition:** Every portfolio sits at some point on this terrain. Being badly oversized on a single axis can pull the whole portfolio below 1.0.
- **When to use:** Use it to place any allocation or sizing scheme in context relative to the peak and the ruin region.
- **Where:** p. 34, p. 80, p. 82

### f$ and units

- **Definition:** f$ = |worst loss per unit| / f is the equity needed per unit; units = equity / f$.
- **Intuition:** Changing the assumed worst loss rescales f but leaves f$ and the number of contracts unchanged.
- **When to use:** Use it to turn an f value into share or contract counts.
- **Where:** p. 32, p. 39

### Finite-horizon optimal f / EACG

- **Definition:** The f that maximises expected average compound growth over a fixed number of plays. It starts at 1.0 for one play and falls toward optimal f as the number of plays grows.
- **Intuition:** Kelly/optimal f is strictly optimal only in the limit. For a known short horizon the best f is more aggressive.
- **When to use:** Use it when the trading horizon really is short and known.
- **Where:** p. 45, p. 50, p. 51

### Estimated geometric mean (Pythagorean relation)

- **Definition:** AHPR^2 = EGM^2 + SDHPR^2, so geometric growth is approximately sqrt(AHPR^2 - variance).
- **Intuition:** Dispersion eats compounding. Stops or profit targets help only if they cut SD by more than they cut AHPR.
- **When to use:** Use it to judge stops, targets, option overlays and system selection by their effect on compounding.
- **Where:** p. 66, p. 67, p. 68

### Joint scenario table

- **Definition:** All combinations of binned scenarios across components (n = product of bin counts). Each combination's probability is its frequency among simultaneous historical periods.
- **Intuition:** It captures dependence, including tail co-movement, without a correlation coefficient.
- **When to use:** Use it as the input to multi-component f optimisation and to drawdown-probability calculations.
- **Where:** p. 79, p. 85, p. 87, p. 98

### Risk of ruin RR(b) vs risk of drawdown RD(b)

- **Definition:** RR(b) is the probability that equity touches b times initial equity. RD(b) is the probability of falling to b times the running equity high. Both are computed over sequences of length q.
- **Intuition:** RD approaches 1 as q grows, so it is only meaningful for a finite horizon.
- **When to use:** Use it as a constraint on the leverage-space search, for example at most a 10% chance of a 20% drawdown within 12 months.
- **Where:** p. 111, p. 119, p. 120, p. 142

### Migration function

- **Definition:** Any rule that sets how one's f coordinates move as equity changes. Fixed fraction is the case that stays put. Constant units, Martingales and formula plans are others.
- **Intuition:** Every sizing method is a path through leverage space and can be designed to meet a chosen criterion.
- **When to use:** Use it to design position-sizing schedules for objectives other than maximum growth.
- **Where:** p. 164, p. 165, p. 191

### Probability of profit PP(r)

- **Definition:** The probability-weighted share of terminal branches at horizon q whose TWR - 1 is at least r.
- **Intuition:** It matches Prospect Theory: people care more about ending up profitable than about how much they make.
- **When to use:** Use it as the objective (or a constraint) when clients judge results at fixed reporting dates.
- **Where:** p. 171, p. 180, p. 181

## Formulas

### Kelly objective (two outcomes)

$$
G(f)=P\ln(1+Bf)+(1-P)\ln(1-f)
$$

- $P$: probability of a win
- $B$: amount won divided by amount lost
- $f$: fixed fraction of stake bet
- **Use:** Growth-optimal fixed fraction when there are exactly two outcomes.
- **Where:** p. 26

### Kelly closed forms

$$
f=2P-1;\quad f=\frac{(B+1)P-1}{B}=\frac{ME}{B}
$$

- $P$: win probability
- $B$: win/loss ratio
- $ME$: mathematical expectation per unit lost
- **Use:** Quick optimal f when win sizes are constant and loss sizes are constant. Not valid for real trade distributions.
- **Where:** p. 26, p. 27

### HPR and TWR from a trade stream

$$
HPR(f)_i=1+f\frac{-trade_i}{BiggestLoss},\quad TWR(f)=\prod_{i=1}^{n}HPR(f)_i,\quad GHPR(f)=TWR(f)^{1/n}
$$

- $trade_i$: P&L per unit of trade or period i
- $BiggestLoss$: largest loss in the stream (negative)
- $n$: number of trades/periods
- **Use:** Optimal f = argmax of GHPR over f in [0,1] (the 1990 formulation).
- **Where:** p. 30, p. 31, p. 32

### Scenario GHPR (single component)

$$
GHPR(f)=\prod_{i=1}^{n}\left(1+\frac{A_i}{-W/f}\right)^{P_i}
$$

- $A_i$: outcome of scenario i
- $P_i$: probability of scenario i
- $W$: worst scenario outcome (negative)
- $n$: number of scenarios
- **Use:** Optimal f for one component with any discrete distribution.
- **Where:** p. 61

### Position sizing

$$
f\$=\frac{|BiggestLoss|}{f},\qquad Units=\frac{Equity}{f\$}
$$

- $f\$$: equity required per unit
- $f$: chosen f value
- $Equity$: current account equity
- **Use:** Converts f into a share or contract count.
- **Where:** p. 32, p. 35

### Estimated geometric mean / fundamental equation of trading

$$
EGM(f)=\sqrt{AHPR(f)^2-SDHPR(f)^2},\qquad TWR(f)\approx\left(AHPR(f)^2-SDHPR(f)^2\right)^{q/2}
$$

- $AHPR$: arithmetic mean HPR
- $SDHPR$: standard deviation of HPRs
- $q$: number of periods
- **Use:** Shows the trade-off between mean and dispersion in compounding.
- **Where:** p. 66, p. 67, p. 68

### Multi-component GHPR

$$
GHPR(f_1\ldots f_N)=\prod_{k=1}^{n}\left(1+\sum_{i=1}^{N}f_i\frac{-PL_{k,i}}{BL_i}\right)^{prob_k}
$$

- $N$: number of components
- $n$: number of joint scenarios (product of bin counts)
- $PL_{k,i}$: outcome of component i in joint scenario k
- $BL_i$: worst outcome of component i
- $prob_k$: probability of joint scenario k
- $f_i$: f of component i
- **Use:** Objective maximised (e.g. by genetic algorithm) to find the optimal f vector.
- **Where:** p. 85, p. 129

### Drawdown indicator and risk of drawdown

$$
x_i=\min\left(1,\prod_{t=0}^{i-1}HPR_t\right)HPR_i-b,\quad \beta_k=\mathrm{int}\left(\frac{\sum_{i=1}^{q}x_i}{\sum_{i=1}^{q}|x_i|}\right),\quad RD(b,q)=1-\frac{\sum_{k=1}^{n^q}\beta_k p_k}{\sum_{k=1}^{n^q}p_k}
$$

- $b$: barrier as a fraction of equity (0.8 means a 20% drawdown)
- $HPR_t$: composite HPR in period t of the sequence (HPR_0 = 1)
- $q$: horizon in periods
- $p_k$: probability of sequence k, the product of its per-period scenario probabilities
- $\beta_k$: 1 if sequence k never touches the barrier, else 0
- **Use:** Probability of a drawdown of size 1-b within q periods. Dropping the min(1, .) cap gives the risk of ruin RR.
- **Where:** p. 112, p. 120, p. 126, p. 128

### Random-sample size for RD estimation

$$
N_{sample}=\left(\frac{s}{x}\right)^2p(1-p)
$$

- $s$: sigmas of confidence
- $x$: tolerated error
- $p$: null probability (0.5 is the conservative choice)
- **Use:** Number of sampled sequences when full enumeration n^q is too large.
- **Where:** p. 131, p. 132

### Asymptote fit for ruin/drawdown curve

$$
RX'(b,q)=a-A\,e^{-Bq}
$$

- $a$: asymptotic probability (fix at 1.0 for RD)
- $A,B$: fitted coefficients
- $q$: number of periods
- **Use:** Least-squares fit to computed RR/RD points so they can be extrapolated to long horizons.
- **Where:** p. 138, p. 140

### Periods to reach a goal

$$
q=\frac{\ln TWR}{\ln GHPR}
$$

- $TWR$: target multiple of stake
- $GHPR$: geometric mean HPR per period
- **Use:** Expected number of periods to reach a target. Use it as the horizon for evaluating RD.
- **Where:** p. 71, p. 143

### Small-Martingale migration function

$$
f\$_{k,i}=\frac{BL_k/(-f_k)}{\left(acctEQ_0/acctEQ_{i-1}\right)^{\frac{1}{1+z}-1}},\qquad U_{k,i}=\frac{acctEQ_{i-1}}{f\$_{k,i}}
$$

- $BL_k$: largest losing scenario of component k (negative)
- $f_k$: initial f of component k
- $acctEQ_0$: equity at start of horizon
- $acctEQ_{i-1}$: equity before period i
- $z$: exponent in (-1,0]: z+ when equity is above start, z- when below
- $U_{k,i}$: units held of component k in period i
- **Use:** Sizes positions to maximise the probability of profit at horizon q. z = 0 is fixed fraction; z = -0.5 is constant units; z < -0.5 is Martingale-like.
- **Where:** p. 173, p. 175, p. 178

### Expected utility and prospect-theory value

$$
EU=\sum_{i=1}^{n}P_iU(A_i),\qquad PTEV=\sum_{i=1}^{n}W(P_i)V(A_i)
$$

- $U$: utility function of wealth
- $V$: value function of gains/losses relative to a reference point
- $W$: probability weighting function
- **Use:** Background for replacing growth maximisation with a probability-of-profit objective.
- **Where:** p. 158, p. 160

## Strategies

### Single-system optimal f sizing

- **Edge:** Compounds at the growth-maximising fraction for the system's empirical outcome distribution, instead of at an arbitrary size.
- **Signals:** Use your own entry and exit rules. Build a P&L stream per unit (trades or fixed periods), or a binned scenario spectrum with probabilities.
- **Parameters:** Search f in [0,1] to maximise GHPR(f). Set f$ = |worst loss|/f and units = INT(equity/f$). Round units down so you stay left of the peak. Rebalance each period or trade.
- **Limitations:** Optimal f is the infinite-horizon answer. Drawdown at optimal f is at least f percent and is often severe. It depends heavily on the chosen worst case and on stationarity of the distribution, and it assumes independent trials.
- **Where:** p. 30, p. 32, p. 61, p. 83

### Leverage Space Model: drawdown-constrained multi-system allocation

- **Edge:** Joint scenario probabilities capture tail co-movement that correlation hides. Maximises geometric growth subject to a probabilistic drawdown limit.
- **Signals:** Use simultaneous per-period P&L per unit for each system (monthly in the example). Put each system's results into bins (the example uses 5 bins: min, max and 3 interior bins), using the bin mean as the outcome and the midpoint for empty bins. Build the joint table with frequency probabilities. Optionally make worst cases worse to stress the model.
- **Parameters:** Maximise the multi-component GHPR over f_1..f_N with a genetic algorithm or similar. Reject any f set with RD(b,q) > x (example: b = 0.8, q = 12 months, x = 10%). Estimate RD by enumeration, or sample 6,250,000 sequences when n^q is larger (5 sigma, error .001). Convert to f$_i = |BL_i|/f_i.
- **Limitations:** The estimate is only as good as the binned history, and here that history is 13 monthly observations. Drawdown measured on monthly data understates intraperiod drawdowns. The search is computationally heavy. Floating-point precision problems arise with very small sequence probabilities. Serial dependence is assumed away.
- **Where:** p. 86, p. 93, p. 129, p. 144, p. 151

### Probability-of-profit small Martingale

- **Edge:** Adds size after losses and cuts size once ahead, which raises the chance of being profitable at a fixed horizon. A drawdown-probability constraint limits the extra risk this creates.
- **Signals:** No timing signal. Equity relative to the horizon's starting equity drives the size via eq. 7.03, with z- applied below the start and z+ above it.
- **Parameters:** Optimise the initial f_i together with z- and z+ to maximise PP(r) at horizon q (r usually 0), subject to RD(b,q) <= x. Example (3 systems, q = 12, at most 10% chance of a 20% drawdown): f = .085/.015/.129, z- = -0.76, z+ = -0.992. In a spreadsheet: D8 = current f$ and E8 = INT(equity/f$). Update equity monthly and reset the starting equity at the horizon. Optional floors on the exponents (e.g. z- >= -.75, z+ >= -.8).
- **Limitations:** Trading effectively stops once in profit when z+ is near -1. Very large positions follow long drawdowns. It does not turn a negative expectation into a positive one. Rebalancing frequency is unresolved. Computation explodes with q and n. Only computed illustrations are given.
- **Where:** p. 175, p. 184, p. 187, p. 188, p. 189, p. 194

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| .25 | optimal f | 2:1 coin toss (win 2, lose 1, P=.5) | argument | p. 27 |
| .5 | f beyond which TWR < 1 (certain ruin with continued play) | 2:1 coin toss | argument | p. 57 |
| 4.66 | TWR after 40 plays at f=.1 and at f=.4 | 2:1 coin toss; versus 10.55 at f=.25 | argument | p. 55 |
| 10.55 | TWR after 40 plays at optimal f=.25 | 2:1 coin toss | argument | p. 55 |
| .37868 | EACG-maximising f when quitting after 3 plays | 2:1 coin toss; falls to .25 as plays go to infinity | argument | p. 50, p. 51 |
| 1.0441768 | GHPR at optimal f | Approach A: 10% win rate, pays 28 to 1, f .0678 | argument | p. 64 |
| 1.0857629 | GHPR at optimal f | Approach B: 70% win rate, pays 1 to 1, f .4; beats A despite much lower ME | argument | p. 64 |
| .61 | correlation crude oil vs gold on days crude moved 3+ standard deviations | About 20 years of daily data; .18 on all days, .09 on days with moves under 1 SD | backtest | p. 78 |
| .75 | correlation Ford vs Pfizer on days S&P 500 moved >3 standard deviations | About 20 years of daily data; .15 on all days | backtest | p. 79 |
| .23 | optimal f per game | Two simultaneous independent 2:1 coin tosses (total .46 of bankroll) | argument | p. 77 |
| 1.249 | peak GHPR at f = .307, 0.0, .693 | Three stock systems, monthly Feb-07 to Feb-08, stress-amended worst losses | backtest | p. 101 |
| 1.339 | peak GHPR at f = .304, 0.0, .696 | Same three systems, raw scenarios | backtest | p. 101 |
| 1.087 | GHPR under the drawdown constraint (f = .191, .007, .165) | Three systems; at most 10% chance of a 20% drawdown in 12 months; RD(0.8)=9.8 percent | backtest | p. 151 |
| 0.48406 | asymptotic risk of ruin RR(.6) | 2:1 coin toss at f=.25 | argument | p. 116, p. 139 |
| 0.397758 | fitted asymptotic RR(.6) | Ten-scenario real trading system at f=.45 | projection | p. 139 |
| 6,250,000 | sample size of sequences | 5 sigma, error .001, p=.5 | argument | p. 132 |
| .96875 | probability of profit at q=5 | Single 2:1 coin, small Martingale f=0.041, z- = -0.848, z+ = -0.996; RD 6.25% | projection | p. 184, p. 186 |
| .012 | drawdown probability with PP almost 100 percent | Three systems, q=12 months, small Martingale z- = -0.76, z+ = -0.992 | projection | p. 187 |
| .06 | optimal f | Blackjack counter in a very favourable deck; ruin beyond .12 | argument | p. 60 |

## Limitations

- The book presents no backtested or live performance of the sizing methods. The evidence consists of hypothetical games and one small 13-month, three-system example. (p. 86, p. 151, p. 187)
- Trials are assumed independent; serial dependency is dismissed as usually incidental, and the formula for handling it is only sketched. (p. 127, p. 152)
- Results depend on the chosen worst-case loss and on how the bins are built. Market probabilities change over time, and realised returns may depart from the input spectrums. (p. 38, p. 40, p. 94, p. 192)
- Optimal f is an asymptotic optimum. For any finite horizon the true optimum is more aggressive, and the horizon is rarely known. (p. 51, p. 52)
- Ruin and drawdown computations grow as n^q and need sampling or curve fitting. Precision and integer-overflow problems appear (RR = 1 at q = 20 comes from a Java long overflow). (p. 131, p. 135, p. 148)
- Drawdown measured on monthly data understates intramonth drawdowns. (p. 151)
- The small-Martingale exponents can stop trading entirely once in profit, or produce very large positions after long drawdowns. Rebalancing frequency is left open. (p. 188, p. 189)
- Several claims against half-Kelly and MPT are asserted without numerical proof. The text also contains several typos (e.g. Feb-08 vs Feb-07 data, 13/32 vs 31/32, f$ 24.14 vs 24.41). (p. 58, p. 91, p. 186)

## Quotes

> "counting on correlation fails you when you need it the most" (p. 77)

> "maximize not profit, but rather the probability of being profitable by a certain point in time" (p. 156)

> "People, including fund managers and individual investors, are not wealth maximizers." (p. 194)

## Glossary

- **HPR**: Holding period return: 1 plus the period's gain as a fraction of equity at the given f.
- **TWR**: Terminal Wealth Relative: the product of HPRs, i.e. the multiple on the starting stake.
- **GHPR**: Geometric mean HPR, the per-period growth factor.
- **AHPR**: Arithmetic mean HPR. AHPR - 1 is the expectation per period.
- **f$**: Equity allotted per unit traded: |worst loss| / f.
- **Market system**: One trading approach applied to one market. It is one portfolio component.
- **Scenario spectrum**: A discrete set of binned outcomes, each with a probability, standing in for a distribution.
- **EACG**: Expected average compound growth: the mean of the per-path geometric means over a finite outcome tree.
- **RR(b) / RD(b)**: Probability of touching b times initial equity (ruin) or b times the running equity high (drawdown).
- **Migration function**: A rule for how f coordinates change as equity changes.
- **PP(r)**: Probability that return at horizon q is at least r.
- **Formula plans**: Mid-20th-century rules for adding to and reducing positions (e.g. dollar cost averaging, portfolio insurance).
