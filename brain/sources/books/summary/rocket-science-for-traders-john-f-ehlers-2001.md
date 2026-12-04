---
id: book-rocket-science-for-traders-john-f-ehlers-2001
title: "Rocket Science for Traders: Digital Signal Processing Applications"
authors: "John F. Ehlers"
year: "2001"
topics: ["cycle-analysis", "technical-analysis", "time-series", "regime-detection", "trend-following", "systematic-trading", "futures", "new:digital-signal-processing"]
source: {"pdf": "rocket-science-for-traders-john-f-ehlers-2001.pdf", "sha256": "61c12218c34b6dcd63cd9e906d737f618627ed5ae554da17d947d798988ef77a", "pages": 272}
distilled: {"date": "2026-12-04", "input_sha256": "83480d0c5ff516a3c061a5d7c1336b58182fc5a36274cb18e25cde15849bc608", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 5, "cost_usd": 1.643, "input_tokens": 186496, "output_tokens": 63913, "seconds": 424.632}
alerts: ["number '.015' (Price-to-trendline deviation that forces Trend Mode) is not on p. 131-135 or the page next to them"]
---

# Rocket Science for Traders: Digital Signal Processing Applications

John F. Ehlers, 2001

## TL;DR

- Indicator lookbacks should not be fixed. Measure the dominant cycle period bar by bar, preferably with the Homodyne Discriminator applied to Hilbert-transform InPhase/Quadrature components, and set every lookback to a fraction of that period (half a cycle for RSI and Stochastic, a full cycle for the trendline and CCI). (p. 20, p. 39-40, p. 95, p. 246-253)
- The model has two market modes. In Trend Mode price behaves like a diffusion random walk, so trade it with smoothers and moving averages. In Cycle Mode it is a persistent walk (Telegrapher's Equation), so trade it with oscillators. Trend Mode is the default. A bar counts as Cycle Mode when the Sinewave Indicator recently crossed or the phase advances at close to the dominant-cycle rate, and price more than 1.5% from the Instantaneous Trendline forces Trend Mode back. (p. 30-33, p. 131-135)
- Lag is the main cost of every smoother. Lag is (n-1)/2 for an SMA and (n-1)/3 for a WMA, and an EMA has alpha = 1/(lag+1). Gaussian IIR filters (an EMA applied N times) have about half the lag of a Butterworth with the same number of poles. Lag can be reduced by adding gain times momentum inside an EMA, or with 2*MA - MA(MA). (p. 50, p. 177-180, p. 187, p. 230)
- The SineTrend system trades Instantaneous Trendline crossovers in Trend Mode and Sine/LeadSine crossovers in Cycle Mode. On back-adjusted T-bond futures from 1984 to 2000 it made about $92,875 net with a $1,000 stop, rising to $113,525 after optimization. Almost all of the edge came from the Cycle Mode trades. All results are in-sample with no costs. (p. 141-143, p. 145)
- Signal-to-noise ratio is defined as the power of the cycle amplitude over the average high-low range. Avoid cycle trading when it is below 6 dB. The Enhanced SNR has only 4 bars of lag, so it can be used in practice. (p. 97-107, p. 111)
- FFTs are a poor tool for markets. They resolve only an integer number of cycles in the window and need long, stationary records. MESA (maximum entropy) gives high resolution from less than one cycle of data, which matches the short-lived coherence of market cycles. (p. 215-221)

## Key concepts

### Trend Mode vs Cycle Mode

- **Definition:** There are two market states. In Trend Mode each step is equally likely up or down, giving the Diffusion Equation. In Cycle Mode steps persist with a skewed probability, giving the Telegrapher's Equation and harmonic motion.
- **Intuition:** Cycles behave like river meanders. They are coherent over short horizons and random over long ones, so they can be exploited briefly and then disappear.
- **When to use:** Pick the tool family first: trend followers in Trend Mode, oscillators in Cycle Mode.
- **Where:** p. 28-33

### Dominant cycle and adaptive lookback

- **Definition:** Usually a single dominant cycle exists, and any harmonics are related to it. Its period is measured every bar and each indicator's window is set as a fraction of it.
- **Intuition:** A fixed lag can be trivial on a long cycle and a quarter cycle on a short one. Scaling the window to the cycle keeps the phase effect constant.
- **When to use:** Any indicator with a lookback, such as SMA, RSI, Stochastic, CCI or a trendline.
- **Where:** p. 32, p. 39-40, p. 245-255

### Hilbert transform InPhase/Quadrature

- **Definition:** A truncated 4-tap Hilbert transformer (0.0962, 0.5769, -0.5769, -0.0962 on lags 0, 2, 4, 6) applied to smoothed, detrended price gives Quadrature. InPhase is the detrender delayed 3 bars. Together they form an analytic signal with amplitude sqrt(I^2+Q^2) and phase arctan(Q/I).
- **Intuition:** Splitting price into two orthogonal components gives amplitude and phase on every bar. A plain oscillator gives neither directly.
- **When to use:** Base calculation for period measurement, SNR, phasor plots and MAMA.
- **Where:** p. 71-79

### Homodyne Discriminator

- **Definition:** Multiply the complex signal by the complex conjugate of its value one bar earlier. The angle of the product is the phase change per bar, so the period is 360 divided by that angle. The result is smoothed and limited in its rate of change.
- **Intuition:** The rate of phase change defines a cycle, and two consecutive samples are enough to measure it.
- **When to use:** Recommended cycle-period estimator. It has a constant 20.5-bar lag and handled steps and noise best in the book's tests.
- **Where:** p. 85-88, p. 91-95

### Instantaneous Trendline

- **Definition:** An SMA whose length equals the measured dominant period, followed by a 4-3-2-1 WMA.
- **Intuition:** A window holding exactly one cycle cancels that cycle and leaves the trend, at the cost of half a cycle of lag.
- **When to use:** Trend Mode signals (crosses with SmoothPrice) and mode detection based on bars since the last cross.
- **Where:** p. 40-41, p. 125-130

### Sinewave Indicator

- **Definition:** Correlate smoothed price with sine and cosine at the dominant period to get DCPhase. Plot sin(DCPhase) and sin(DCPhase+45).
- **Intuition:** The two lines cross 1/16 of a cycle before a Cycle Mode turn. In a trend the phase stalls, so crossovers become rare and whipsaws are limited.
- **When to use:** Timing turns in Cycle Mode and helping identify the mode.
- **Where:** p. 113-123

### Momentum cannot lead

- **Definition:** Differencing produces a 90-degree lead only on a pure cycle. It cannot anticipate events in general, and it always adds noise.
- **Intuition:** A derivative boosts high frequencies, and its response grows with frequency.
- **When to use:** Treat momentum as a leading indicator only after confirming Cycle Mode.
- **Where:** p. 51-58

### Gaussian IIR filter

- **Definition:** N cascaded EMAs. Alpha is solved from the -3 dB cutoff period.
- **Intuition:** Lag is about half that of a Butterworth with the same poles, and short periods are delayed less.
- **When to use:** Low-lag smoothing that needs more rejection than a single EMA.
- **Where:** p. 177-184

### Ehlers filter

- **Definition:** A nonlinear FIR filter whose weights are a detrended statistic, such as 5-bar absolute momentum or summed squared price distances, kept in time order and normalized by their sum.
- **Intuition:** It smooths heavily in ranges and follows sharp, sustained moves with little lag.
- **When to use:** Nonstationary data with abrupt shifts.
- **Where:** p. 203-213

### Optimum Predictive filter

- **Definition:** The detrended signal minus its EMA, with EMA alpha set from the measured period and the result scaled by 1.4. It is valid only when amplitude is bounded and zero crossings are Poisson-like, which in practice means Cycle Mode.
- **Intuition:** At the EMA cutoff the EMA lags 45 degrees, so the vector difference leads the signal by 45 degrees.
- **When to use:** Anticipating cycle turns. The signals are invalid in trends.
- **Where:** p. 223-231

## Formulas

### SMA frequency response

$$
H(P)=\frac{\sin(\pi W/P)}{\pi W/P}
$$

- $W$: window width in bars
- $P$: cycle period in bars
- **Use:** Nulls fall at integer W/P. Cycles longer than about 2W pass with little attenuation.
- **Where:** p. 42, p. 163-164

### EMA lag and SMA equivalence

$$
\alpha=\frac{1}{L+1},\quad \alpha=\frac{2}{n+1}
$$

- $\alpha$: EMA smoothing constant
- $L$: lag in bars
- $n$: length of the SMA with equal lag
- **Use:** Choose alpha for a target lag.
- **Where:** p. 47, p. 50

### EMA cutoff period

$$
P_0=\frac{-2\pi}{\ln(1-\alpha)},\quad \alpha=1-e^{-2\pi/P_0}
$$

- $P_0$: cutoff (passband) period in bars
- $\alpha$: EMA constant
- **Use:** Sets the EMA cutoff from a measured cycle (the impulse-invariant RC equivalent).
- **Where:** p. 48-49, p. 158

### Hilbert quadrature with amplitude correction

$$
Q=(0.0962x+0.5769x_{2}-0.5769x_{4}-0.0962x_{6})(0.075P_{1}+0.54)
$$

- $x_k$: input (smoothed price or detrender) k bars ago
- $P_1$: cycle period measured on the previous bar
- **Use:** Detrends price and computes the quadrature component.
- **Where:** p. 75-77

### Homodyne period

$$
Re=I_2I_{2,1}+Q_2Q_{2,1},\; Im=I_2Q_{2,1}-Q_2I_{2,1},\; P=\frac{360}{\arctan(Im/Re)}
$$

- $I_2,Q_2$: smoothed complex-averaged InPhase/Quadrature
- $I_{2,1},Q_{2,1}$: the same values one bar earlier
- $P$: period in bars, clamped to 0.67-1.5 times the prior value and to 6-50, then smoothed 0.2/0.8
- **Use:** Measures the dominant cycle.
- **Where:** p. 85-88

### Enhanced SNR

$$
SNR=0.33\cdot10\log_{10}\frac{I_3^2+Q_3^2}{N}+0.67\,SNR_1,\quad N=0.1\cdot0.25(H-L)^2+0.9N_1
$$

- $Q_3$: 2-bar momentum of smoothed price times (0.1759 SmoothPeriod + 0.4607), all times 0.5
- $I_3$: 1.57 times the average of Q_3 over int(SmoothPeriod/2) bars
- $H,L$: bar high and low
- **Use:** Skip cycle trading when SNR is below 6 dB.
- **Where:** p. 103-107

### Instantaneous Trendline

$$
IT=\frac{1}{D}\sum_{n=0}^{D-1}Price_n,\quad TL=\frac{4IT+3IT_1+2IT_2+IT_3}{10}
$$

- $D$: integer dominant cycle period (times CycPart in the optimized version)
- $Price$: (H+L)/2
- **Use:** Trend estimate with the dominant cycle removed.
- **Where:** p. 126-129, p. 143

### ZeroLag EMA

$$
ZEMA=\alpha\big(P+K(P-P_3)\big)+(1-\alpha)ZEMA_1
$$

- $K$: velocity gain (0.5)
- $P_3$: price 3 bars ago
- $\alpha$: EMA constant (0.25 in the illustration, 0.33 in the system)
- **Use:** Reduces EMA lag with a constant-gain alpha-beta (Kalman-like) correction.
- **Where:** p. 187-189

### Gaussian filter alpha

$$
\beta=\frac{1-\cos(2\pi/P)}{1.414^{2/N}-1},\quad \alpha=-\beta+\sqrt{\beta^2+2\beta}
$$

- $P$: -3 dB cutoff period
- $N$: number of poles (cascaded EMAs)
- **Use:** Design a low-lag multipole smoother. Example 2-pole recursion: y = a^2 x + 2(1-a)y_1 - (1-a)^2 y_2.
- **Where:** p. 179-180

### MAMA / FAMA

$$
\alpha=\mathrm{clip}\left(\frac{FastLimit}{\Delta\phi},\,0.05,\,0.5\right),\; MAMA=\alpha P+(1-\alpha)MAMA_1,\; FAMA=0.5\alpha MAMA+(1-0.5\alpha)FAMA_1
$$

- $\Delta\phi$: phase change per bar in degrees, from arctan(Q1/I1), floored at 1
- $FastLimit$: 0.5
- **Use:** Moving average that adapts to the phase rate. MAMA/FAMA crossovers serve as signals.
- **Where:** p. 198-201

### KAMA

$$
KAMA=S P+(1-S)KAMA_1,\; S=E(f-s)+s,\; E=\frac{|P-P_N|}{\sum_{i=0}^{N-1}|P_i-P_{i+1}|}
$$

- $f,s$: fastest 0.6667 and slowest 0.0645 constants (2 and 30 bars), as printed
- $N$: efficiency-ratio length, default 10
- **Use:** Volatility-adaptive comparison filter (Kaufman).
- **Where:** p. 196-197

### Optimum predictor

$$
Predict=1.4\,(S_2-EMA_\alpha(S_2)),\; \alpha=1-e^{-2\pi/P}
$$

- $S_2$: 4-bar WMA of (0.5 Smooth - 0.5 Smooth_2)
- $P$: Homodyne period
- **Use:** Cross of Predict and S_2 gives a Cycle Mode signal.
- **Where:** p. 226-229

### Predictive moving average

$$
Pred=2WMA_7(P)-WMA_7(WMA_7(P)),\; Trig=\frac{4Pred+3Pred_1+2Pred_2+Pred_3}{10}
$$

- $WMA_7$: 7-bar linearly weighted MA (weights 7..1, divisor 28)
- **Use:** Low-lag smoothed line, with crossings of the trigger as signals.
- **Where:** p. 230-231

### Adaptive RSI

$$
RSI=\frac{100\,CU}{CU+CD},\; window=\mathrm{int}(CycPart\cdot SmoothPeriod)
$$

- $CU,CD$: sums of up and down close-to-close changes in the window
- $CycPart$: fraction of the cycle, default 0.5
- **Use:** RSI with a lookback tied to the cycle. The Stochastic is adapted the same way, and CCI uses a full cycle.
- **Where:** p. 246-255

## Strategies

### SineTrend Automatic Trading System

- **Edge:** Uses separate rules per mode: trend following when no cycle is present and cycle-turn anticipation when one is.
- **Signals:** Mode flag: Trend=1 by default. Set Trend=0 if Sine/LeadSine crossed within the last 0.5*SmoothPeriod bars, or if the phase change per bar lies between 0.67 and 1.5 times 360/SmoothPeriod. Force Trend=1 if |SmoothPrice-Trendline|/Trendline >= 0.015. Trend Mode: buy when SmoothPrice crosses above the Instantaneous Trendline and sell when it crosses below. On the first trend bar, reverse a position that is against the trendline. Cycle Mode: buy when LeadSine crosses above Sine and sell when it crosses below. The system is always in the market, long or short.
- **Parameters:** Price=(H+L)/2. SmoothPrice is a 4-bar WMA. Homodyne period bounded 6-50. CycPart 1.0 originally and 1.15 optimized (1.10 on the currency test). Money-management stop $1,000 (original), $1,100 (optimized), $2,200 (currency). One contract on back-adjusted futures.
- **Limitations:** Optimized in-sample with no out-of-sample test, commissions or slippage. The Trend Mode leg alone lost money in the original version. Sinewave entries can come too early on long cycles. Mode switching chatters near the boundary. The author admits the first version ignores real trading conditions.
- **Where:** p. 131-148

### ZeroLag intraday system (S&P futures)

- **Edge:** A low-lag EMA crossing a cycle-adaptive trendline, filtered to outside days and opening-range strength.
- **Signals:** Trade only on outside days (today's high above yesterday's high or today's low below yesterday's low). On the second bar, if flat: go long if ZeroLag > Trendline, the second open and high exceed the first bar's, and the first bar closed in the upper two-thirds of its range. Shorts mirror this. On any bar: buy when ZeroLag crosses above the Trendline with high below the prior high and the close in the upper half. Sell when it crosses below with low above the prior low and the close in the lower half (the code says upper half, so check). Exit at end of day.
- **Parameters:** ZEMA gain 0.5, alpha 0.33, 3-bar momentum. Trendline is the Instantaneous Trendline from the Homodyne period. $1,500 stop.
- **Limitations:** Backtest from 1997-2000 only, with no costs or out-of-sample test. The code listing has no explicit stop or end-of-day exit, and the text and code disagree on the sell rule.
- **Where:** p. 187-193

### MAMA/FAMA crossover

- **Edge:** Adaptive averages ratchet, so they cross only on major direction changes.
- **Signals:** Long when MAMA crosses above FAMA, short when it crosses below.
- **Parameters:** FastLimit 0.5, SlowLimit 0.05. FAMA uses half the alpha.
- **Limitations:** Supported only by chart illustration, with no backtest. The listing uses an undefined 'Speed' variable and has no upper clamp.
- **Where:** p. 197-202

### Optimum Predictor / Predictive MA crossover

- **Edge:** A phase-leading line built from the detrended signal minus an EMA tuned to the cycle, or from 2*WMA - WMA(WMA).
- **Signals:** Buy or sell on crosses of Predict and Smooth2, or of the predictive WMA and its 4-bar WMA trigger. Optionally confirm with the LeadSine turning point.
- **Parameters:** EMA alpha = 1 - exp(-6.28/Period). Scale factor 1.4. WMA length 7, trigger WMA 4.
- **Limitations:** Valid only in Cycle Mode. In trends it signals too early. No performance statistics are given, and the author suggests adding rules to remove false signals.
- **Where:** p. 223-231

### Phasor InPhase turning-point timing

- **Edge:** Anticipates cycle crests and troughs by compensating for the known 7-bar computation lag, net of the 90-degree lead from detrending.
- **Signals:** Sell at the InPhase maximum and buy at the minimum, acting early by (7*360/Period - 90)/360*Period bars. Examples: 3.5 bars on a 14-bar cycle, about 2 bars on a 21-bar cycle. Whiffles or stalled phase rotation on the I/Q plot warn that Trend Mode is starting.
- **Parameters:** I1/Q1 from the Homodyne pipeline, viewed on about 30 bars of the I/Q scatter.
- **Limitations:** Based on hindsight chart reading only, with no systematic test.
- **Where:** p. 236-243

### Hilbert Oscillator

- **Edge:** Two averages of the quadrature series (half-cycle and quarter-cycle) cross about 22.5 degrees before ideal cycle turns.
- **Signals:** I3 is 1.57 times the half-period average of Q3. Value1 is 1.25 times the quarter-period average of Q3. Trade their crosses.
- **Parameters:** Q3 from 2-bar momentum of smoothed price with period-based gain.
- **Limitations:** The 2 bars of lag in Q3 cancel some of the lead. Evidence is a single chart.
- **Where:** p. 108-110

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| $92,875.00 | Total net profit, original SineTrend | T-bond back-adjusted futures, 9 Jul 1984 to Jun 2000, $1,000 stop, no costs | backtest | p. 142 |
| 40.77% | Percent profitable, original SineTrend | T-bonds 1984-2000 | backtest | p. 142 |
| 1.86 | Profit factor, original SineTrend | T-bonds 1984-2000; max intraday drawdown ($12,500.00) | backtest | p. 142 |
| 0.66 | Profit factor, Trend Mode trades only (original) | T-bonds 1984-2000, 81 trades, 18.52% profitable | backtest | p. 143 |
| $113,525.00 | Total net profit, optimized SineTrend | T-bonds 1984-2000, CycPart 1.15, $1,100 stop, 191 trades, in-sample optimization | backtest | p. 143 |
| 2.24 | Profit factor, optimized SineTrend | T-bonds; max intraday drawdown ($8,137.50); average trade $594.37 | backtest | p. 143 |
| $43,062.50 | Net profit, Trend Mode only, optimized | T-bonds 1984-2000, CycPart 1.15, $1,500 stop, 67 trades, profit factor 1.77 | backtest | p. 145 |
| $139,212.50 | Net profit, SineTrend on Swiss Franc (caption says Deutschemark) | Back-adjusted futures, Feb 1975 to Jun 2000, CycPart 1.10, $2,200 stop, 460 trades, 50.87% profitable, profit factor 1.61 | backtest | p. 146-147 |
| $146,450.00 | Net profit, ZeroLag intraday system | S&P futures, 1 Jan 1997 to 7 Jun 2000, 283 trades, 50.18% profitable, profit factor 1.77, max drawdown ($17,650.00) | backtest | p. 188 |
| 6 dB | Minimum SNR for cycle trading | Signal amplitude twice the noise (half the range) | argument | p. 98, p. 111 |
| 20.5 bars | Constant lag of the Homodyne Discriminator | Cycle-period measurement pipeline | argument | p. 88 |
| .015 | Price-to-trendline deviation that forces Trend Mode | Empirical mode-override threshold | argument | p. 131-135 |

## Limitations

- Every trading result is a single-path backtest with no commissions or slippage. Parameters (CycPart, stop size) were optimized on the same sample used for evaluation, and re-optimized on the transfer market. (p. 142-147)
- Several systems and indicators (MAMA/FAMA, the optimum predictor, the Hilbert Oscillator, the adaptive RSI, Stochastic and CCI) are supported only by chart illustrations, with no statistics. (p. 110, p. 199-202, p. 229, p. 247-255)
- The extracted text has scan and printing inconsistencies in code and formulas: the WMA weight typo, the 7-bar-cycle phase claim, the DCPhase quadrant test, the sell condition in the ZeroLag code, the sign of the Gaussian table B4, and the Swiss Franc versus Deutschemark label. Verify before implementing. (p. 43, p. 78-79, p. 116-117, p. 147, p. 183, p. 193)
- The two-mode model is heuristic. The mode boundary is fuzzy and automated switching chatters. The author states that mode determination dominates results. (p. 131, p. 148)
- The claims that markets have become more volatile and that persistent cycles get arbitraged away are asserted without data. (p. 11, p. 216)
- The book states that EasyLanguage's limited floating-point precision can make IIR filters blow up or show limit cycles. (p. 170)

## Quotes

> "there is absolutely no reason to use static periods in your indicators" (p. 20)

> "Momentum can never lead the event." (p. 52)

> "There is absolutely no accommodation for real trading situations" (p. 137)

## Glossary

- **Nyquist frequency**: Half the sampling rate. The shortest resolvable cycle is 2 bars, and 5-6 bars is the practical minimum.
- **Aliasing**: Distortion that occurs when a cycle has fewer than two samples per period. Smoothing before analysis prevents it.
- **Decibel**: Ten times the log10 of a power ratio. -3 dB is half power, or 0.707 of amplitude.
- **Phasor**: A vector rotating about the origin of the complex plane. Its length is the amplitude and its angle is the cycle phase.
- **InPhase / Quadrature**: The real component and the component 90 degrees away from it in the complex representation of the cycle.
- **Analytic signal**: A complex signal that contains only positive or only negative frequencies.
- **FIR / IIR**: A finite impulse response filter depends only on inputs inside its window (e.g. SMA, WMA). An infinite impulse response filter is recursive (e.g. EMA, Butterworth, Gaussian).
- **Group delay**: The engineering term for filter lag.
- **Whiffle**: A small loop on the I/Q phasor plot caused by a faster subordinate cycle.
- **MESA**: Maximum Entropy Spectral Analysis. It fits a noise-driven filter to a short data window to get a high-resolution spectrum.
- **CycPart**: A multiplier that sets an indicator lookback as a fraction of the measured dominant period.
