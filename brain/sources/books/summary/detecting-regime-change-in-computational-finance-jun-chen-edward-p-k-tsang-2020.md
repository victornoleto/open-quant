---
id: book-detecting-regime-change-in-computational-finance-jun-chen-edward-p-k-tsang-2020
title: "Detecting Regime Change in Computational Finance: Data Science, Machine Learning and Algorithmic Trading"
authors: "Jun Chen and Edward P K Tsang"
year: "2021"
topics: ["regime-detection", "machine-learning", "new:directional-change", "volatility", "mean-reversion", "risk-management", "algorithmic-trading", "market-microstructure"]
source: {"pdf": "detecting-regime-change-in-computational-finance-jun-chen-edward-p-k-tsang-2020.pdf", "sha256": "77e566b3ece48de138f07f9033e56420c287d8d1b59b39c865cfb678276866ab", "pages": 165}
distilled: {"date": "2026-12-04", "input_sha256": "1ff7726ba3d27654bd856a137f6e0087d85419d7d1c89a5b025b70253673f2c5", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 5, "cost_usd": 1.1133, "input_tokens": 131530, "output_tokens": 39457, "seconds": 262.57300000000004}
alerts: ["number '+9, -4, +9, -4' (Alarm lag in days vs reference regime start (B-Simple 1st, 2nd; B-Strict 1st, 2nd)) does not appear in the input", "number '-2, -4, -1, -4' (Alarm lag in days (B-Simple 1st, 2nd; B-Strict 1st, 2nd)) does not appear in the input", "number '+9, -6, +9, 0' (Alarm lag in days (B-Simple 1st, 2nd; B-Strict 1st, 2nd)) does not appear in the input", "number '89, 52, 46, 10' (Total true/false alarms: B-Simple true, B-Simple false, B-Strict true, B-Strict false) does not appear in the input", "number '113% / 131% / 121%' (Final wealth JC1 / CT1 / JC2) does not appear in the input", "number '83% / 134% / 102%' (Final wealth JC1 / CT1 / JC2) does not appear in the input", "number '100% / 97% / 99%' (Final wealth JC1 / CT1 / JC2) does not appear in the input", "number '82% / 97% / 84%' (Final wealth JC1 / CT1 / JC2) does not appear in the input", "number '-5% / -8% / -6%' (Maximum drawdown JC1 / CT1 / JC2) does not appear in the input", "number '-7% / -10% / -7%' (Maximum drawdown JC1 / CT1 / JC2) does not appear in the input", "number '-10% / -11% / -9%' (Maximum drawdown JC1 / CT1 / JC2) does not appear in the input", "number '26 / 25 / 21' (Number of trades JC1 / CT1 / JC2) does not appear in the input", "copied from the source: 23 06 2016 17 01 59 24 06 2016 11 15 07", "copied from the source: 14 07 2016 07 03 12 14 07 2016 07 05 01", "copied from the source: 0 1 0 2 0 3 0 4 0 5 0 6 0 7 0 8 0 9 1 0"]
---

# Detecting Regime Change in Computational Finance: Data Science, Machine Learning and Algorithmic Trading

Jun Chen and Edward P K Tsang, 2021

## TL;DR

- Directional Change (DC) sampling records a price point only after the price reverses from its last extreme by a set percentage threshold θ. This gives an event-based view of prices that complements fixed-interval time series and works tick by tick. (p. 35, p. 36, p. 37, p. 128)
- The DC Return indicator R (normalised price move per unit of trend time) is fed to a two-state Gaussian HMM, which splits trends into a calm 'normal' regime and a volatile 'abnormal' one. Around Brexit (FX, May-July 2016) it flagged the same change as an HMM on daily realised volatility, plus a short DC-only change on 14 July 2016. (p. 51, p. 53, p. 56, p. 58, p. 62)
- In a min-max normalised space of average trend duration T and average total price movement TMV, normal and abnormal regimes separate clearly across 10 markets and 10 thresholds. The abnormal regime makes bigger moves in less time. This was shown in hindsight only. (p. 71, p. 78, p. 79, p. 83)
- Real-time tracking: a Gaussian naive Bayes model, trained on hindsight HMM labels, takes the TMV and T of the current unfinished trend and outputs the probability of the abnormal regime. With rule B-Simple (larger posterior wins) or B-Strict (abnormal posterior above 0.8), both abnormal spells in DJIA, FTSE 100 and S&P 500 for 2010-2012 were caught, 8 of 12 first alarms on or before the reference date. (p. 88, p. 91, p. 97, p. 102, p. 103)
- Exiting positions when the tracker signals a regime change cut maximum drawdown compared with an otherwise identical TMV=2 contrarian strategy in every case tested. Final wealth was usually lower, though, so the signal behaves like a stop-loss and is not an alpha source. (p. 115, p. 116, p. 117)

## Key concepts

### Directional Change (DC) event and Overshoot (OS) event

- **Definition:** Given a threshold θ, a DC event is confirmed when the price has moved θ (as a fraction) away from the last extreme in the opposite direction. The overshoot runs from that confirmation point until the next opposite DC confirmation, which also confirms the preceding extreme retrospectively.
- **Intuition:** This is a formal, threshold-based zigzag. Time advances only when the price does something significant, so the data sets the sampling clock.
- **When to use:** To summarise irregular or high-frequency prices, to build volatility features that do not depend on a fixed bar size, and to make trend segmentation the basis for regime models.
- **Where:** p. 36, p. 37, p. 128, p. 129

### Ex-ante vs post-ante knowledge in DC

- **Definition:** An extreme point (peak or trough) is known only when the next DC confirmation arrives. Real-time features therefore have to be computed from the last confirmed extreme up to the current price.
- **Intuition:** Completed-trend statistics carry a delay. Using them as if they were known at the extreme introduces look-ahead.
- **When to use:** Any time you backtest DC-based signals.
- **Where:** p. 88, p. 131, p. 132

### Total Price Movement (TMV)

- **Definition:** Percentage price change between consecutive extremes, divided by θ.
- **Intuition:** Trend size measured in units of the threshold. Glattfelder et al. report that FX on average reverses at about TMV = 2.
- **When to use:** Measuring trend magnitude, as a regime feature, and as an entry trigger for contrarian or trend-following trades.
- **Where:** p. 39, p. 69, p. 108

### Trend time T and DC Return R

- **Definition:** T is the physical time between consecutive extremes. R = |TMV|·θ / T is the price change per unit time.
- **Intuition:** A large R means a big move in little time, so R is a DC volatility measure that combines magnitude and speed, two roughly orthogonal quantities.
- **When to use:** As the observation fed to an HMM for regime detection.
- **Where:** p. 39, p. 40, p. 53, p. 69, p. 70

### Two-state Gaussian HMM regime detection

- **Definition:** A hidden first-order Markov chain with two states. Each state emits Gaussian observations (log R per DC trend, or daily realised volatility), and the model is fitted by EM/Baum-Welch in R depmixS4. Each observation gets the state with the highest posterior.
- **Intuition:** States persist, so this gives smooth, hindsight segmentation into calm and volatile regimes.
- **When to use:** Labelling regimes in historical data, for example to build training labels for a real-time classifier.
- **Where:** p. 42, p. 43, p. 44, p. 52, p. 55

### DC indicator space (normalised T vs TMV)

- **Definition:** Each regime is plotted at (average T, average TMV) of its trends, with both axes min-max scaled to [0,1] within each market.
- **Intuition:** Normal regimes from different markets sit close together, and abnormal regimes have a higher TMV/T ratio. The distance between points can quantify how similar two regimes are.
- **When to use:** Profiling regimes and comparing them across assets and thresholds.
- **Where:** p. 71, p. 72, p. 78, p. 79, p. 81

### Naive Bayes regime tracking

- **Definition:** A Gaussian naive Bayes classifier on features (TMV_i, T_i) of the ongoing trend. Priors are the regime frequencies in training data, and the per-class Gaussians are fitted on HMM-labelled completed trends.
- **Intuition:** It turns a hindsight labeller into a real-time probability of being in the abnormal regime. Because it has no state memory, alarms flicker on and off instead of persisting.
- **When to use:** As an early warning of entry into a volatile regime.
- **Where:** p. 88, p. 90, p. 91, p. 92, p. 99

## Formulas

### DC confirmation condition

$$
\left| \frac{P_t - P_{EXT}}{P_{EXT}} \right| \geq \theta
$$

- $P_t$: current price
- $P_{EXT}$: price at the last extreme point (peak or trough)
- $\theta$: DC threshold (fraction)
- **Use:** Confirms a directional change and starts the overshoot.
- **Where:** p. 37

### Total Price Movement

$$
TMV_{EXT}(n) = \frac{P_{EXT}(n) - P_{EXT}(n-1)}{P_{EXT}(n-1)\,\theta}
$$

- $P_{EXT}(n)$: price at the n-th extreme point
- $\theta$: DC threshold
- **Use:** Measures trend magnitude in threshold units. The absolute value is used for regime work.
- **Where:** p. 39, p. 69

### Trend time

$$
T(n) = t_{EXT}(n) - t_{EXT}(n-1)
$$

- $t_{EXT}(n)$: time of the n-th extreme point
- **Use:** Gives the duration of a DC trend.
- **Where:** p. 39, p. 40

### DC Return (time-adjusted return)

$$
R(n) = \frac{|TMV_{EXT}(n)|}{T(n)}\,\theta
$$

- $R(n)$: price change per unit time over trend n
- $TMV_{EXT}(n)$: total price movement of trend n
- $T(n)$: duration of trend n
- $\theta$: DC threshold
- **Use:** The HMM observation (log-transformed) for regime detection.
- **Where:** p. 40, p. 54, p. 70

### Daily realised volatility

$$
RV(t) = \sum_{i=1}^{n} r_t^2(i)
$$

- $r_t(i)$: i-th 5-minute log return on day t
- $n$: number of 5-minute returns in the trading day
- **Use:** The time-series benchmark observation for the HMM.
- **Where:** p. 54

### First-order Markov property

$$
P(q_i = a \mid q_1 \dots q_{i-1}) = P(q_i = a \mid q_{i-1})
$$

- $q_i$: hidden state at step i
- $a$: a particular state
- **Use:** The HMM assumption on how hidden regimes evolve.
- **Where:** p. 42

### Naive Bayes posterior with Gaussian likelihood

$$
p(C_k\mid x) = \frac{p(C_k)\,p(x_1\mid C_k)\,p(x_2\mid C_k)}{\sum_{j=1}^{2} p(x\mid C_j)p(C_j)},\quad p(x_m\mid C_k)=\frac{1}{\sqrt{2\pi\sigma_{k}^2}}\exp\left(-\frac{(x_m-\mu_{k})^2}{2\sigma_{k}^2}\right)
$$

- $C_1, C_2$: normal (Regime 1) and abnormal (Regime 2) classes
- $x=(x_1,x_2)$: normalised (TMV, T) of the current ongoing trend
- $p(C_k)$: prior: frequency of regime k in the training data
- $\mu_k,\sigma_k$: per-class, per-feature mean and standard deviation estimated from training data
- **Use:** Real-time probability of each regime.
- **Where:** p. 90, p. 91, p. 92

### Min-max scaling

$$
x' = \frac{x - \min(x)}{\max(x) - \min(x)}
$$

- $x$: raw indicator value (T or TMV)
- $x'$: value scaled to [0,1] within a market
- **Use:** Makes regimes comparable across markets and thresholds.
- **Where:** p. 71, p. 72, p. 93

### B-Strict decision rule

$$
\text{signal } C_2 \iff p(C_2\mid x) > p(C_1\mid x) \;\wedge\; p(C_2\mid x) > \tau_2
$$

- $\tau_2$: caution threshold (threshold_2 in the book), set to 0.8. Setting it to 0.5 recovers B-Simple
- **Use:** Cuts false abnormal-regime alarms.
- **Where:** p. 97, p. 98

## Strategies

### Regime tracker (early warning of abnormal regime)

- **Edge:** The abnormal regime shows large TMV over short T. Measuring the unfinished trend from the last confirmed extreme catches it before the trend completes.
- **Signals:** Training data: completed DC trends at θ=0.3% on daily closes, labelled by a two-state Gaussian HMM on R. Fit Gaussian naive Bayes on min-max normalised (TMV, T). Live: at each bar compute TMV and T from the last confirmed extreme to now, then compute the posteriors. B-Simple signals abnormal when p(C2|x) > p(C1|x). B-Strict additionally requires p(C2|x) > 0.8.
- **Parameters:** θ=0.003. Training window 2007-2009, tracking 2010-2012. A separate model per index (DJIA, FTSE 100, S&P 500).
- **Limitations:** The 'actual' regimes are themselves HMM estimates. Only two abnormal spells per index were tested, and the indices share events. The alarm is stateless, so it flickers (89 true vs 52 false alarms for B-Simple, 46 vs 10 for B-Strict). Which sample supplies the min/max for scaling test data is not stated, which risks look-ahead. There is no sensitivity test on the 0.8 threshold and no benchmark tracker.
- **Where:** p. 88, p. 92, p. 93, p. 97, p. 99, p. 103

### CT1: DC contrarian at TMV = 2 (control)

- **Edge:** Mean reversion under DC. Scaling-law evidence says trends on average reverse near TMV = 2.
- **Signals:** In an uptrend, open short when TMV ≥ 2. In a downtrend, open long when TMV ≤ -2. Close at the next DC confirmation point. No regime information is used.
- **Parameters:** Trading threshold α ∈ {0.03 (possibly 0.003), 0.006, 0.009}. All-in sizing of M/P units, fractional units allowed. Daily closes 2010-2012.
- **Limitations:** No costs, slippage or financing are modelled. Occasional deep drawdowns, which the authors also attribute to the Alpha Engine. At α 0.006 and 0.009 most results are losses (for example S&P 500 82% final wealth at 0.006).
- **Where:** p. 108, p. 110, p. 111, p. 112, p. 115

### JC2: contrarian in normal regime only, flat on regime change

- **Edge:** Keeps the contrarian edge in calm markets and uses the tracker as a regime-based stop-loss.
- **Signals:** Same entries as CT1 while the tracker says normal. Close at the next DCC, or immediately when the tracker (B-Simple) signals a regime change. Stay flat until the regime is normal again.
- **Parameters:** θ=0.003 for the tracker, α ∈ {0.03, 0.006, 0.009}, β = B-Simple.
- **Limitations:** Lower MDD than CT1 in every case, but usually lower final wealth (DJIA 121% vs 131% at 0.03). The book's own rule list omits the DCC exit that Table 6.1 gives. There are only about 20-80 trades and no significance test.
- **Where:** p. 108, p. 110, p. 114, p. 115, p. 116

### JC1: regime-switching contrarian / trend-follower

- **Edge:** Contrarian in the normal regime. In the abnormal regime, margin calls are argued to extend trends, so it follows them.
- **Signals:** Normal regime: short at TMV ≥ 2 in an uptrend, long at TMV ≤ -2 in a downtrend. Abnormal regime: long at TMV ≥ 2 in an uptrend, short at TMV ≤ -2 in a downtrend. Close at the next DCC or when the tracker detects a regime change.
- **Parameters:** θ=0.003, α ∈ {0.03, 0.006, 0.009}, β = B-Simple. All-in sizing.
- **Limitations:** Generally worse than JC2 (for example S&P 500 at α 0.03: 83% vs 102%). The authors judge the trend-following leg too primitive. The trend-following rationale is argued, not tested.
- **Where:** p. 108, p. 109, p. 110, p. 115, p. 117

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 0.4% | DC threshold θ for Brexit regime detection | EUR-GBP, GBP-USD, EUR-USD second-by-second data, 23 May-22 July 2016. Chosen arbitrarily. | argument | p. 52 |
| 23/06/2016 17:01:59-24/06/2016 11:15:07 | DC-detected Regime 2 (volatile) period | EUR-GBP around the Brexit referendum, in-sample HMM on R | backtest | p. 58 |
| 14/07/2016 07:03:12-14/07/2016 07:05:01 | DC-only short Regime 2 period not found by time series | EUR-GBP. Coincides with the BoE rate hold and May becoming PM. | backtest | p. 58, p. 124 |
| 23/06/2016-26/06/2016 | Time-series (realised volatility) Regime 2 period | EUR-GBP, daily RV from 5-minute returns, HMM | backtest | p. 58 |
| 0.1%, 0.2%, 0.3%, 0.4%, 0.5%, 0.6%, 0.7%, 0.8%, 0.9%, 1.0% | DC thresholds used for regime classification | 10 markets (equity indices, oil, FX, Chinese indices) around four events | backtest | p. 74 |
| 0.8 | threshold_2 for the B-Strict decision rule | Naive Bayes regime tracking, investor-chosen | argument | p. 97 |
| +9, -4, +9, -4 | Alarm lag in days vs reference regime start (B-Simple 1st, 2nd; B-Strict 1st, 2nd) | DJIA, tracking 2010-2012, trained 2007-2009 | backtest | p. 103 |
| -2, -4, -1, -4 | Alarm lag in days (B-Simple 1st, 2nd; B-Strict 1st, 2nd) | FTSE 100, tracking 2010-2012 | backtest | p. 103 |
| +9, -6, +9, 0 | Alarm lag in days (B-Simple 1st, 2nd; B-Strict 1st, 2nd) | S&P 500, tracking 2010-2012 | backtest | p. 103 |
| 89, 52, 46, 10 | Total true/false alarms: B-Simple true, B-Simple false, B-Strict true, B-Strict false | Sum over DJIA, FTSE 100, S&P 500, 2010-2012 | backtest | p. 103 |
| 8 out of 12 | First alarms ahead of or on the reference regime change | Both rules, three indices, two spells each | backtest | p. 102 |
| 113% / 131% / 121% | Final wealth JC1 / CT1 / JC2 | DJIA, trading threshold 0.03, 2010-2012, no costs | backtest | p. 115 |
| 83% / 134% / 102% | Final wealth JC1 / CT1 / JC2 | S&P 500, trading threshold 0.03, 2010-2012 | backtest | p. 115 |
| 100% / 97% / 99% | Final wealth JC1 / CT1 / JC2 | FTSE 100, threshold 0.006. The only case where CT1 is not best. | backtest | p. 115 |
| 82% / 97% / 84% | Final wealth JC1 / CT1 / JC2 | S&P 500, threshold 0.009 | backtest | p. 115 |
| -5% / -8% / -6% | Maximum drawdown JC1 / CT1 / JC2 | S&P 500, threshold 0.03 | backtest | p. 116 |
| -7% / -10% / -7% | Maximum drawdown JC1 / CT1 / JC2 | S&P 500, threshold 0.009 (table captioned 0.09) | backtest | p. 116 |
| -10% / -11% / -9% | Maximum drawdown JC1 / CT1 / JC2 | FTSE 100, threshold 0.006 | backtest | p. 116 |
| 26 / 25 / 21 | Number of trades JC1 / CT1 / JC2 | DJIA, threshold 0.03, 2010-2012 | backtest | p. 114 |
| 20 to 30% | Margin by which Olsen & Associates models beat standard spreadsheet models | Foreword retrospective claim by Richard Olsen, no test details | argument | p. 16 |

## Limitations

- The authors frame the whole work as a proof of concept using simple, mature methods (two-state HMM, naive Bayes, two decision rules). It is not a comparison against state-of-the-art methods. (p. 29, p. 40, p. 104, p. 117)
- Every data set was chosen because it contains a known major event (Brexit, the 2008 crisis, the oil crash, the Chinese turbulence), so the results are conditioned on selection. The authors call for long samples without known events. (p. 74, p. 126)
- The 'actual' regimes used to score tracking come from hindsight HMM labels, not independent ground truth. Only two abnormal spells per index were evaluated. (p. 93, p. 98, p. 101)
- The trading tests ignore transaction costs, spreads, slippage and short-selling costs, use all-in sizing, and report no significance tests. The regime-aware algorithms mostly earned less than the control, and many configurations lost money. (p. 112, p. 113, p. 115)
- Only two regimes and a single tracking threshold are used. The number of regimes is acknowledged as hard to choose, and DC threshold selection was arbitrary with no optimisation. (p. 52, p. 55, p. 83, p. 126, p. 127)
- There are internal inconsistencies: CT1 is described as JC2 without tracking in one place and as JC1 without tracking in another, the JC2 exit rules differ between the table and the text, the trading threshold 0.03 may be meant as 0.003, and the MDD table caption reads 0.09. (p. 108, p. 110, p. 112, p. 114, p. 116)
- The naive Bayes tracker has no memory, so alarms flicker. B-Simple gives too many Regime 2 signals and B-Strict very few. The authors suggest averaging signals or waiting for confirmation. (p. 99, p. 127)

## Quotes

> "No forecasting is attempted." (p. 124)

## Glossary

- **DCC**: DC Confirmation point: the price at which a reversal of size θ from the last extreme is confirmed.
- **EXT**: Extreme point (peak or trough) of a DC trend, known only once the next DC event is confirmed.
- **Overshoot (OS)**: The price move from a DC confirmation point to the next extreme.
- **RCD**: Regime Change Detected by the Chapter 5 tracking method; used as an exit trigger.
- **Regime 1 / Regime 2**: Normal (calm, low R, where the market spends most of its time) and abnormal (volatile, high R) regimes.
- **B-Simple / B-Strict**: Decision rules on naive Bayes posteriors. B-Simple picks the larger posterior. B-Strict also requires the abnormal posterior to exceed 0.8.
- **Intrinsic time**: Olsen's idea that market time should advance with significant price events rather than with the clock. DC operationalises it.
- **Scale of Market Quakes (SMQ)**: A probabilistic DC-based market activity measure (Bisig et al.) proposed for crisis and regime-shift detection.
- **Alpha Engine**: Golub et al.'s automated DC contrarian trading algorithm, built on reversals near TMV = 2.
- **depmixS4**: R package used to fit the HMMs via EM.
