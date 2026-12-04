---
id: book-cycle-analytics-for-traders-john-f-ehlers-2013
title: "Cycle Analytics for Traders: Advanced Technical Trading Concepts"
authors: "John F. Ehlers"
year: "2013"
topics: ["cycle-analysis", "technical-analysis", "time-series", "mean-reversion", "systematic-trading", "regime-detection", "backtesting", "new:digital-signal-processing"]
source: {"pdf": "cycle-analytics-for-traders-john-f-ehlers-2013.pdf", "sha256": "91a9bf008f7a0001895621fbbf81aca7e3bf38782686a2cd652490079364bb5c", "pages": 252}
distilled: {"date": "2026-12-04", "input_sha256": "62f0634571c4726f8aab5a7e7b3ab69eb7788cb60685cde1c3e97c57baf662af", "schema": 1, "models": ["claude-sonnet-5-5", "claude-opus-5-5"], "calls": 5, "cost_usd": 1.6626, "input_tokens": 186347, "output_tokens": 60881, "seconds": 414.38599999999997}
alerts: ["number '-13.3 dB' (first stop-band lobe attenuation of an SMA) does not appear in the input", "number '25 percent' (maximum change between successive DC measurements) is not on p. 75 or the page next to them"]
---

# Cycle Analytics for Traders: Advanced Technical Trading Concepts

John F. Ehlers, 2013

## TL;DR

- Every common smoother or oscillator is a ratio of polynomials in the one-bar delay operator. The only things that separate them are their coefficients and the lag-versus-smoothing trade-off that follows. Keep filters simple (at most two poles) because extra complexity adds lag. (p. 18, p. 27, p. 29)
- Use the two-pole SuperSmoother (about 10-bar cutoff) in place of SMAs and EMAs. It gives much less lag for the same smoothing, and its 12 dB/octave roll-off nearly removes aliasing noise near Nyquist. Ehlers recommends applying it to all data. (p. 49, p. 50, p. 52)
- Spectral Dilation: in fractal price data, longer cycles have larger amplitudes, which pushes RSI and Stochastic toward their bounds during trends. A roofing filter (two-pole high-pass at about 48 bars, then a SuperSmoother at about 10 bars) gives a near-zero-mean input before any indicator is computed. (p. 93, p. 95, p. 99, p. 105)
- Measure the dominant cycle with the autocorrelation periodogram (Pearson correlations at lags 3-48, then a DFT, then AGC, then center of gravity). Use the result to set indicator lookbacks: RSI at half the DC, Stochastic and CCI at the full DC, band-pass at 0.9 of the DC. (p. 118, p. 119, p. 148, p. 174)
- Lag kills confirmation-style oscillator rules. On 10 years of S&P futures, buying a Stochastic crossing above 20% failed, while buying the crossing below 20% (anticipating the turn) was generally profitable. Anticipatory entries need a safety-valve exit based on time or a price channel. (p. 236, p. 237, p. 240)
- Assess strategies by Monte Carlo resampling of daily trade profits rather than by one equity curve. Use few parameters (at least 30 trades per parameter), run one-at-a-time sensitivity checks, and keep parameters fixed out of sample. (p. 234, p. 242, p. 243, p. 244)

## Key concepts

### Transfer response / unified filter theory

- **Definition:** A filter's output divided by its input, written as a numerator polynomial (FIR part) over a denominator polynomial (recursive part) in Z^{-1}. Zeros cancel chosen frequencies and poles boost them.
- **Intuition:** SMA, EMA, Butterworth and band-pass are one family that differs only in coefficients. More terms need more data, and more data means more lag.
- **When to use:** For designing or comparing smoothers and oscillators by frequency response instead of by name.
- **Where:** p. 17, p. 18, p. 19, p. 25

### Critical period

- **Definition:** The period at which output power falls to half (-3 dB, amplitude 0.707). For an N-bar SMA it is about 2N bars.
- **Intuition:** This is the effective cutoff. An SMA's nominal length understates how long a cycle it actually suppresses.
- **When to use:** For matching smoothers fairly, e.g. a 5-bar SMA against a 10-bar SuperSmoother.
- **Where:** p. 33, p. 50

### SuperSmoother

- **Definition:** A two-pole Butterworth-style recursive low-pass that adds a two-bar average in the numerator to place a zero at Nyquist.
- **Intuition:** It smooths more than a moving average of the same lag and removes aliasing noise at short periods.
- **When to use:** As the default smoother, as a replacement for any moving average, and as the low-pass stage of a roofing filter.
- **Where:** p. 49, p. 50, p. 52

### Decycler

- **Definition:** The input minus a one-pole high-pass output, which is equivalent to a one-pole low-pass. The decycler oscillator is the difference of two two-pole high-passes with different cutoffs.
- **Intuition:** Removing the cycles leaves an 'instantaneous trend line' with very low lag. Its filtering is weaker than the SuperSmoother's.
- **When to use:** For a low-lag trend line with a relatively long cutoff (e.g. 30-60 bars). Do not use it to remove aliasing.
- **Where:** p. 55, p. 57, p. 58, p. 59

### Band-pass filter and Q

- **Definition:** A two-pole filter centered on a period P with fractional bandwidth δ. Q is the center divided by the half-power bandwidth (30% bandwidth gives Q = 3.33).
- **Intuition:** It detrends and smooths together. High Q is selective but rings, low Q adapts faster. Tuning shorter than the actual cycle gives phase lead, tuning longer gives lag.
- **When to use:** For isolating a cycle near the dominant period. Ehlers treats a 30% bandwidth as a good compromise.
- **Where:** p. 63, p. 64, p. 66, p. 67, p. 69

### Automatic gain control (AGC)

- **Definition:** A fast-attack, slow-decay peak tracker. The peak decays by K (0.991 for amplitude, 0.995 for power) each bar and jumps to |x| whenever |x| is larger. Output is x/peak.
- **Intuition:** Indicators become bounded to ±1 and comparable across price levels and instruments.
- **When to use:** After band-pass or roofing filters, in spectrum normalization, and before Fisher-type transforms.
- **Where:** p. 70, p. 71, p. 147

### Spectral Dilation

- **Definition:** Ehlers's term for the way cycle amplitude grows with period in fractal (1/F^α) market data.
- **Intuition:** Long cycles dominate, so short-lookback indicators still sit near their extremes in trends and do not have a zero mean.
- **When to use:** Remove it with a roofing filter (or extra high-pass) before computing RSI, Stochastic, CCI or a spectrum. In a DFT or comb filter, compensate by dividing by the period.
- **Where:** p. 93, p. 95, p. 132, p. 147

### Roofing filter

- **Definition:** A two-pole high-pass (about 48 bars) followed by a SuperSmoother (about 10 bars), which passes roughly 10-48-bar cycles.
- **Intuition:** A wide band-pass that strips trend and aliasing and leaves the tradable swing band with near-zero mean.
- **When to use:** As the input to all oscillators and spectral estimators, or on its own as an indicator.
- **Where:** p. 93, p. 95, p. 98

### Hurst coefficient via fractal dimension

- **Definition:** D is estimated from price-range box counts over two half-windows and the full window. H = 2 − D. H > 0.5 means persistence, H < 0.5 means antipersistence.
- **Intuition:** A rough classifier of trend mode versus cycle mode relative to the chosen window.
- **When to use:** Only as a regime descriptor. Ehlers says it has no predictive value and depends heavily on window length.
- **Where:** p. 81, p. 82, p. 85, p. 90

### Two-mode market model (drunkard's walk)

- **Definition:** Even odds give diffusion, which corresponds to trend mode. Skewed odds that a move persists give the telegrapher's equation, which corresponds to harmonic cycle mode.
- **Intuition:** Like river meanders, cycles are coherent for short spans and random over long ones. Switch strategy by mode.
- **When to use:** For a conceptual basis for regime switching between cycle and trend tools. Infer trend mode when cycle tools fail.
- **Where:** p. 86, p. 87, p. 88, p. 90

### Autocorrelation periodogram

- **Definition:** Pearson correlations of roofing-filtered data with lagged copies (3-bar averaging) at lags 3-48, transformed by a DFT over periods 10-48, smoothed by an EMA, normalized by AGC, with the dominant cycle taken as the center of gravity.
- **Intuition:** Correlations are bounded, so no dilation compensation is needed. Estimates form within about half a cycle and resolution does not depend on windowing.
- **When to use:** Ehlers's preferred dominant-cycle estimator for auto-tuning indicators.
- **Where:** p. 118, p. 119, p. 129, p. 148

### Adaptive indicators

- **Definition:** RSI, Stochastic, CCI and band-pass whose lookbacks come from the measured dominant cycle: RSI 0.5·DC, Stochastic and CCI 1·DC, band-pass center 0.9·DC.
- **Intuition:** A tuned indicator reaches its extremes only after a real cyclic swing. Tuning the band-pass slightly short gives about 60° of lead.
- **When to use:** In place of fixed-length oscillators when the market is in cycle mode.
- **Where:** p. 151, p. 152, p. 158, p. 163, p. 168, p. 174

### Even Better Sinewave

- **Definition:** A one-pole high-pass with critical period equal to Duration, then a 10-bar SuperSmoother, normalized as the 3-bar mean wave divided by the square root of 3-bar mean power.
- **Intuition:** A near-binary ±1 output that flips quickly at swings and stays pinned during trends.
- **When to use:** For position direction and for confirming or exiting anticipatory swing trades.
- **Where:** p. 176, p. 177, p. 178

### Fisher, inverse Fisher and cube transforms

- **Definition:** Fisher maps a bounded zero-mean indicator to an approximately Gaussian one. Inverse Fisher soft-limits it. The cube suppresses small values.
- **Intuition:** They change only the shape of the indicator, with no added lag, so signals become easier to read.
- **When to use:** Fisher for RSI extremes (±2), inverse Fisher for Stochastic crossovers, cube for the band-pass. All require a nearly zero-mean input.
- **Where:** p. 211, p. 212, p. 214, p. 216, p. 217

### Modified Hilbert transformer

- **Definition:** Real = AGC-normalized roofing filter output. Imag = AGC-normalized one-bar difference of Real, optionally SuperSmoothed.
- **Intuition:** The quadrature (cosine) part leads the real part by 90°, so its crossovers anticipate turns.
- **When to use:** For predicting swing turns, confirmed by EBSW. Ehlers advises against using it to measure the cycle period.
- **Where:** p. 197, p. 198, p. 201, p. 202

### SwamiCharts

- **Definition:** A heat map of an indicator computed at every lookback (e.g. 5-48) against time, colored green (high), yellow (middle) or red (low).
- **Intuition:** A fuzzy view across lookbacks that sidesteps choosing a single lookback and exposes indicators that carry no information.
- **When to use:** As a diagnostic and context display for any oscillator rescaled to 0-1.
- **Where:** p. 219, p. 220, p. 223, p. 232

### Convolution plumes

- **Definition:** For each lookback N, the Pearson correlation between the filtered series and its time-folded copy, sharpened with an inverse Fisher transform and colored by slope.
- **Intuition:** At a V-shaped turn the folded halves correlate strongly, so plumes point back to major reversals.
- **When to use:** For visual identification of major reversals. The display is shifted 4 bars back, so it is not available in real time as drawn.
- **Where:** p. 181, p. 184, p. 185, p. 187

## Formulas

### General transfer response

$$
H(z)=\frac{b_0+b_1Z^{-1}+\dots+b_NZ^{-N}}{a_0+a_1Z^{-1}+\dots+a_NZ^{-N}}
$$

- $Z^{-1}$: one bar of delay
- $b_i$: numerator (input) coefficients
- $a_i$: denominator (feedback) coefficients, a_0 usually 1
- **Use:** General form of every linear filter used in the book.
- **Where:** p. 18

### SMA frequency response

$$
H(f)=\frac{\sin(N\pi f)}{N\sin(\pi f)}
$$

- $N$: SMA length
- $f$: frequency in cycles per bar (1/period)
- **Use:** Shows the SMA's zeros at multiples of 1/N and its weak stop-band attenuation (first lobe about -13.3 dB).
- **Where:** p. 21, p. 33

### Single/two-pole alpha

$$
\alpha=\frac{\cos(K\cdot360/P)+\sin(K\cdot360/P)-1}{\cos(K\cdot360/P)}
$$

- $P$: critical period in bars
- $K$: 1 for single-pole, 0.707 for two-pole high-pass, 1.414 for two-pole low-pass
- $\alpha$: filter coefficient (trigonometric arguments in degrees)
- **Use:** Sets EMA and high-pass coefficients so the filter is at -3 dB at the critical period.
- **Where:** p. 27, p. 28

### EMA and SMA equivalence

$$
y_t=\alpha x_t+(1-\alpha)y_{t-1},\quad \alpha=\frac{2}{N+1},\quad \alpha=\frac{1}{L+1}
$$

- $x_t$: input
- $y_t$: EMA output
- $N$: equivalent SMA length
- $L$: lag in bars on a unit ramp
- **Use:** EMA definition and conversions. The book's key-points page misprints 2/(N-1).
- **Where:** p. 34, p. 35, p. 39

### Two-pole high-pass

$$
HP_t=(1-\alpha/2)^2(C_t-2C_{t-1}+C_{t-2})+2(1-\alpha)HP_{t-1}-(1-\alpha)^2HP_{t-2}
$$

- $C_t$: close at bar t
- $\alpha$: coefficient from the alpha formula with K=0.707
- $HP_t$: high-pass output
- **Use:** Detrending stage of the roofing filter and the decycler oscillator.
- **Where:** p. 60, p. 98, p. 154

### SuperSmoother

$$
a=e^{-1.414\pi/P},\ c_2=2a\cos(1.414\cdot180/P),\ c_3=-a^2,\ c_1=1-c_2-c_3;\ y_t=c_1\frac{x_t+x_{t-1}}{2}+c_2y_{t-1}+c_3y_{t-2}
$$

- $P$: critical period (cosine argument in degrees)
- $x_t$: input
- $y_t$: smoothed output
- $c_1,c_2,c_3$: filter coefficients
- **Use:** Low-lag smoothing and anti-aliasing.
- **Where:** p. 49

### Decycler

$$
D_t=\frac{\alpha}{2}(C_t+C_{t-1})+(1-\alpha)D_{t-1}
$$

- $\alpha$: single-pole alpha (K=1) at the cutoff period (default 60)
- $D_t$: decycler output
- $C_t$: close
- **Use:** Low-lag trend line made by subtracting a high-pass from the input.
- **Where:** p. 55, p. 56

### Band-pass filter

$$
BP_t=0.5(1-\sigma)(x_t-x_{t-2})+\lambda(1+\sigma)BP_{t-1}-\sigma BP_{t-2},\ \lambda=\cos(360/P),\ \gamma=\frac{1}{\cos(360\delta/P)},\ \sigma=\gamma-\sqrt{\gamma^2-1}
$$

- $P$: center period
- $\delta$: fractional bandwidth (e.g. 0.3)
- $x_t$: input (often high-passed or roofing-filtered)
- $\sigma,\lambda,\gamma$: intermediate coefficients
- **Use:** Isolates the cycle near P. Basis of the comb filter and the adaptive band-pass.
- **Where:** p. 64, p. 73

### AGC normalization

$$
Peak_t=\max(K\cdot Peak_{t-1},|x_t|),\quad s_t=x_t/Peak_t
$$

- $K$: decay factor: 0.991 for amplitude, 0.995 for power
- $x_t$: raw indicator
- $s_t$: normalized output bounded to ±1
- **Use:** Scale-free, bounded indicators and spectra.
- **Where:** p. 71, p. 73, p. 147

### Q factor

$$
Q=\frac{P_c}{BW_{-3dB}}
$$

- $P_c$: center period
- $BW_{-3dB}$: half-power bandwidth in bars
- **Use:** Measures selectivity against ringing. Example: 20/(23-17) = 3.33.
- **Where:** p. 67

### Fractal dimension and Hurst

$$
D=\frac{\log(N_1+N_2)-\log N_3}{\log 2},\quad H=2-D
$$

- $N_1,N_2$: price range over each half-window divided by half-window length
- $N_3$: price range over the full window divided by window length
- $H$: Hurst coefficient
- **Use:** Regime descriptor: H > 0.5 trend, H < 0.5 cycle.
- **Where:** p. 82, p. 84

### Pearson correlation (autocorrelation)

$$
r=\frac{MS_{xy}-S_xS_y}{\sqrt{(MS_{xx}-S_x^2)(MS_{yy}-S_y^2)}}
$$

- $M$: averaging length (e.g. 3, or equal to the lag)
- $S_x,S_y$: sums of the filtered series and its lagged copy
- $S_{xx},S_{yy},S_{xy}$: sums of squares and cross products
- **Use:** Input to the autocorrelation periodogram and the reversal detector.
- **Where:** p. 112

### Autocorrelation periodogram power

$$
Cp_P=\sum_{n=3}^{48}r_n\cos(360n/P),\ Sp_P=\sum_{n=3}^{48}r_n\sin(360n/P),\ R_P=0.2(Cp_P^2+Sp_P^2)^2+0.8R_{P,prev}
$$

- $r_n$: correlation at lag n
- $P$: trial period, 10 to 48
- $R_P$: smoothed power (the code squares the sum of squares again)
- **Use:** Spectrum estimate. The code prints 370 instead of 360, which is probably a typo.
- **Where:** p. 121, p. 122

### Dominant cycle by center of gravity

$$
DC=\frac{\sum_{P:Pwr_P\ge0.5}P\cdot Pwr_P}{\sum_{P:Pwr_P\ge0.5}Pwr_P}
$$

- $Pwr_P$: AGC-normalized power at period P
- $P$: period in bars (10-48)
- **Use:** Power-weighted dominant period used to tune adaptive indicators.
- **Where:** p. 119, p. 147

### Simplified RSI

$$
RSI=\frac{CU}{CU+CD}
$$

- $CU$: sum of up changes over the lookback
- $CD$: sum of absolute down changes
- **Use:** The book's RSI form (scaled to 0-1). Lookback should be half the dominant cycle.
- **Where:** p. 102, p. 152

### Adaptive CCI

$$
Ratio=\frac{x-\bar x}{0.015\cdot RMS},\quad RMS=\sqrt{\tfrac{1}{DC}\sum (x-\bar x)^2}
$$

- $x$: roofing-filtered price
- $\bar x$: average over DC bars
- $DC$: dominant cycle length
- **Use:** CCI with its channel length set to the dominant cycle.
- **Where:** p. 163, p. 167

### Even Better Sinewave

$$
\alpha=\frac{1-\sin(360/D)}{\cos(360/D)},\ HP_t=0.5(1+\alpha)(C_t-C_{t-1})+\alpha HP_{t-1},\ EBSW=\frac{(F_t+F_{t-1}+F_{t-2})/3}{\sqrt{(F_t^2+F_{t-1}^2+F_{t-2}^2)/3}}
$$

- $D$: Duration input (default 40 bars)
- $F_t$: 10-bar SuperSmoother of HP
- $EBSW$: output in [-1, 1]
- **Use:** Trend-holding swing indicator.
- **Where:** p. 178

### Fisher transform

$$
y=0.5\ln\frac{1+x}{1-x},\ |x|\le0.999
$$

- $x$: zero-mean indicator in (-1, 1), e.g. 1.5·2(RSI-0.5)
- $y$: approximately Gaussian output
- **Use:** Turns RSI extremes into ±2 signal levels.
- **Where:** p. 212, p. 213

### Inverse Fisher transform

$$
y=\frac{e^{2Kx}-1}{e^{2Kx}+1}
$$

- $x$: zero-mean indicator, e.g. 2(Stoch-0.5)
- $K$: gain (3 in the Stochastic example)
- $y$: soft-limited output in (-1, 1)
- **Use:** Gives near-digital crossover signals. Also used to sharpen convolution correlations (K = 1.5 there, i.e. e^{3r}).
- **Where:** p. 214, p. 215, p. 187

### Cosine from band-pass

$$
Cosine_t=\frac{P}{2\pi}(BP_t-BP_{t-1})
$$

- $P$: estimated cycle period
- $BP_t$: narrow band-pass output (the sine)
- **Use:** Amplitude-corrected quadrature signal that leads the sine by a quarter cycle.
- **Where:** p. 238, p. 239

### Hilbert dual-differentiator period

$$
Period=\frac{2\pi(R^2+I^2)}{-R\cdot\dot I+I\cdot\dot R}
$$

- $R$: real (in-phase) component
- $I$: imaginary (quadrature) component
- $\dot R,\dot I$: one-bar differences
- **Use:** Research-only period estimate. Ehlers says not to trade it.
- **Where:** p. 203, p. 205

### Expected cumulative profit (simulation)

$$
E[\text{cum}]_n=n\left[(PF+1)\frac{W}{100}-1\right]
$$

- $n$: trade number
- $PF$: payout per winning trade, with a loss of 1 per losing trade
- $W$: percent winning trades
- **Use:** Benchmark line for randomized equity-curve simulations.
- **Where:** p. 243

## Strategies

### Anticipatory oscillator reversal (Strategy B)

- **Edge:** Mean reversion of a roofing-filtered, SuperSmoothed oscillator. Entering as the oscillator crosses into the extreme zone offsets about 4 bars of computational lag plus 1 bar of entry lag.
- **Signals:** Long when the two-pole Stochastic crosses BELOW 20%. Reverse to short when it crosses ABOVE 80%. Always in the market. Also applicable to the band-pass and the two-pole RSI.
- **Parameters:** Stochastic length 10 (assumes a ~20-day monthly cycle), roofing high-pass 48, SuperSmoother 10. Enter on the next bar. No stop loss in the demonstration.
- **Limitations:** Shown only as an equity curve on 10 years of S&P futures, with no statistics or costs reported. Ehlers says it is not a complete system. It needs a safety-valve exit because a new trend leaves it on the wrong side. The mirror confirmation rule (Strategy A: buy on a cross above 20%) failed badly in the same test.
- **Where:** p. 235, p. 236, p. 237

### Roofing filter turning-point indicator

- **Edge:** A near-zero-mean filtered swing component with low lag.
- **Signals:** Buy at a trough, i.e. when the filter crosses above its own value 2 bars earlier. Exit long or sell short at a peak, i.e. when it crosses below its value 2 bars earlier.
- **Parameters:** Two-pole high-pass period 80, SuperSmoother period 40 (Ehlers calls these arbitrary). Tune per instrument. Optional AGC.
- **Limitations:** Ehlers presents it as a discretionary aid. A mechanical system needs additional rules. No backtest is given.
- **Where:** p. 97, p. 98, p. 99

### Band-pass with leading trigger

- **Edge:** The band-pass isolates the cycle. A high-pass trigger at the band's upper critical frequency leads the band-pass and crosses it near peaks and valleys.
- **Signals:** Trigger crossing above the AGC-normalized band-pass signal = valley (buy). Crossing below = peak (sell).
- **Parameters:** Period 20, bandwidth 0.3, pre-high-pass at 0.25·bandwidth, trigger high-pass at 1.5·bandwidth, AGC decay 0.991.
- **Limitations:** Badly wrong during trends (DG example, 2012). Trust it only when its output looks like a sine wave. Chart illustration only.
- **Where:** p. 73, p. 74, p. 75

### Adaptive band-pass crossover

- **Edge:** Tuning the center to 0.9×DC gives about 60° of phase lead on the measured cycle.
- **Signals:** Trigger = 0.9 × Signal one bar earlier. Take Signal/trigger crossings that occur above +0.7 (sell) or below -0.7 (buy).
- **Parameters:** DC from the autocorrelation periodogram (10-48), bandwidth 0.3, AGC decay 0.991, roofing filter 48/10.
- **Limitations:** Works only in cycle mode and depends on accurate DC. Crossings happen after the band-pass extreme. Visual illustration only.
- **Where:** p. 168, p. 172, p. 173

### Even Better Sinewave position rule

- **Edge:** A strongly normalized one-pole-high-passed wave flips fast at swings and stays saturated in trends, which reduces whipsaws.
- **Signals:** Long when EBSW is near +1. Short (or flat if long-only) when it is near -1.
- **Parameters:** Duration = 40 bars by default (expected maximum trade length). Use 20 for more, shorter trades. SuperSmoother 10. 3-bar wave and power averages.
- **Limitations:** No statistics are given. Shorter Duration makes results more sensitive to timing and lag. Longer Duration accepts larger drawdowns. Ehlers has not studied intraday use extensively.
- **Where:** p. 176, p. 177, p. 178, p. 179

### Inverse-Fisher adaptive Stochastic crossover

- **Edge:** The soft limiter turns an adaptive, roofing-filtered Stochastic into near-binary swings.
- **Signals:** Buy when IFish crosses above the trigger (0.9 × IFish one bar earlier). Sell short or exit long when it crosses below.
- **Parameters:** Stochastic lookback = DC. Input v = 2(AS-0.5). Gain K = 3.
- **Limitations:** The input must have near-zero mean. Chart illustration only.
- **Where:** p. 215, p. 216

### Fisher RSI extremes

- **Edge:** After the Fisher transform, values beyond ±2 are rare and mark swing exhaustion.
- **Signals:** Fisher RSI below -2 signals an upturn (buy). Above +2 signals a downturn (sell or exit).
- **Parameters:** Adaptive RSI with lookback DC/2. x = 1.5·2(RSI-0.5), clipped to ±0.999.
- **Limitations:** Signals are rare, and Ehlers suggests pairing them with trend trading. His probability readings (32%/8%/2%) are his own reading of the levels, not test results.
- **Where:** p. 211, p. 213

### Cosine/sine quarter-cycle lead (Strategy C)

- **Edge:** The one-bar difference of a narrow band-pass is a cosine that leads by 90°, which synthetically removes lag.
- **Signals:** Aggressive: buy when the sine (band-pass) crosses below zero, sell when it crosses above. Conservative: buy when the cosine crosses above itself delayed 1-2 bars, sell when it crosses below. Whipsaw filter: require the cosine to confirm the sine zero-crossing.
- **Parameters:** Narrow band-pass at the estimated period P. Cosine = (P/2π)(BP-BP[1]). Trigger delay 1-2 bars.
- **Limitations:** Needs a period estimate and removal of Spectral Dilation. No backtest is given. Requires a safety-valve exit.
- **Where:** p. 238, p. 239, p. 245

### Autocorrelation reversal detector

- **Edge:** At price reversals the correlations at many lags flip across 0.5 at the same time.
- **Signals:** Count the lags (3-48) whose rescaled correlation crossed 0.5 since the previous bar. Flag a reversal when the count exceeds 24. Direction comes from price context.
- **Parameters:** HP 48 (hardcoded), LPLength 10 for holds of a few days to a week or 20 for holds of 10-20 bars, AvgLength 3 (about 3-bar delay).
- **Limitations:** Gives no direction. Very sensitive to LPLength. No performance statistics.
- **Where:** p. 126, p. 128, p. 129

### Hilbert quadrature crossover

- **Edge:** The smoothed quadrature component leads the real component and anticipates swing turns.
- **Signals:** Imag crossing above Real predicts an up-turn (buy). Crossing below predicts a down-turn (sell). Exit quickly if EBSW does not confirm.
- **Parameters:** Roofing high-pass 48, LPPeriod 20, Imag smoothed by a 10-bar SuperSmoother, AGC decay 0.991.
- **Limitations:** The smoothing adds several bars of lag and breaks orthogonality. The predicted turn may instead be the start of a trend.
- **Where:** p. 197, p. 201, p. 202

### Decycler oscillator trend switch

- **Edge:** The difference of two high-passes keeps the intermediate trend component as a zero-mean oscillator.
- **Signals:** Crossing above zero = start of an uptrend. Crossing below zero = start of a downtrend.
- **Parameters:** HPPeriod1 30, HPPeriod2 60. Optimize by experiment.
- **Limitations:** No performance figures are given.
- **Where:** p. 59, p. 60

### Safety-valve exits and stops

- **Edge:** Caps the losses of anticipatory entries that run into a new trend without choking winners.
- **Signals:** Price exit: long exits (or reverses) when price falls below a lower channel made from SuperSmoothed lows, optionally minus a fraction of average range. Time exit: leave if the trade is not profitable about halfway through the expected hold (about 5 of 10 bars), or after 1-2 bars for a quick out. Disaster stop: close beyond PctLoss% from entry, exit next open. Long-stock exit: SuperSmoothed close crosses below its own value delayed a few bars.
- **Parameters:** PctLoss 2-5% for most stocks, somewhat smaller for futures. Expected trade about 10 bars for a 20-bar cycle.
- **Limitations:** Ehlers finds ordinary tight stops whipsaw good trades out. Stops built into the core logic hurt robustness. Smoother and delay values for the stock exit are not specified.
- **Where:** p. 240, p. 241, p. 242

## Numbers

| Value | Metric | Context | Nature | Where |
|---|---|---|---|---|
| 60 percent | illustrative win rate | Even 60% winners is close to 50-50 for any single trade, so a few trades cannot judge a strategy | argument | p. 13 |
| -13.3 dB | first stop-band lobe attenuation of an SMA | Theoretical SMA frequency response | argument | p. 33 |
| -25 dB | stop-band rejection | [1 2 2 1]/6 symmetric FIR smoother | argument | p. 43 |
| 12 dB per octave | SuperSmoother attenuation slope | Compared with aliasing noise growth of 6 dB per octave toward Nyquist | argument | p. 52 |
| 10 dB | systemic noise level below cyclic information | Author's experience: systemic noise is rarely more than this far below the cycles | argument | p. 51 |
| 65-degree | phase lag/lead from mistuning | Band-pass (30% bandwidth) tuned to 17 or 23 bars on a 20-bar sine | argument | p. 66 |
| 3.33 | Q of a 30% bandwidth band-pass | 20-bar center, half-power points at 17 and 23 | argument | p. 67 |
| 0.991 | AGC decay factor per bar | Derived from a 1.5 dB gain slope across 10-48-bar cycles (ratio 0.841 over 19 bars) | argument | p. 71 |
| 25 percent | maximum change between successive DC measurements | Zero-crossing dominant-cycle measurer | argument | p. 75 |
| 24 | lag-flip count threshold | Autocorrelation reversal flag fires when more than 24 of lags 3-48 cross 0.5 | argument | p. 129 |
| 31 percent | FFT resolution between allowed periods | 64-bar window, allowed periods 16 and 21.3 bars | argument | p. 131 |
| 60 degrees | phase lead of adaptive band-pass | Center at 90% of DC. Example: 18-bar DC gives 3-bar lead | argument | p. 168 |
| 40 bars | default EBSW Duration | Expected maximum trend-trade length, about two months of daily bars | argument | p. 176 |
| 32 percent | claimed probability of lower prices at Fisher value -1 | Author's reading of Fisher-transformed indicator (8 percent at -2, 2 percent at -3). Does not match standard normal tails | argument | p. 211 |
| 10 years | backtest length | S&P futures: Stochastic confirmation rule (Strategy A) unprofitable, anticipatory rule (Strategy B) generally profitable. No statistics reported | backtest | p. 236 |
| 8 bars | effective entry lateness | Confirmation rule on a 10-bar swing, from about 4 bars of computation plus signal and entry delays | argument | p. 236 |
| 30 trades | minimum trades per parameter | Rule of thumb against curve fitting (4 parameters need 120 trades). Ehlers calls it low | argument | p. 234 |
| 2 to 5 percent | disaster stop loss | Percent of entry price that works for most stocks in Ehlers's experience. Somewhat smaller for futures | argument | p. 242 |
| 55 | percent winners in the simulation spreadsheet | With profit factor 1.5 over 500 randomized trades, given as representative of a good system | argument | p. 242, p. 243 |
| 10,000 | Monte Carlo synthetic years | Each year = 260 random draws with replacement of per-day trade profits | argument | p. 243, p. 244 |

## Limitations

- Almost all evidence consists of chart illustrations (mostly one stock, Dollar General, over about a year) or synthetic sine and chirp data. Only the Stochastic A/B comparison is a backtest, and it reports no statistics, costs or slippage. (p. 73, p. 157, p. 184, p. 236)
- Cycle tools fail in trends. Ehlers concedes that cycles are short-lived, often buried in noise, and should not be fought when a trend dominates. (p. 12, p. 73, p. 175)
- Many filter lengths (48/10 roofing, 80/40, Duration 40) are described as arbitrary or to be tuned per instrument, which invites overfitting if they are optimized. (p. 97, p. 98, p. 176)
- The listings contain likely typos: 370 instead of 360 in the periodogram, 1 + α/2 instead of 1 − α/2 in high-passes, inconsistent decay constants (0.991 vs 0.995), α = 2/(N−1) on a key-points page, and unused or undeclared inputs. Verify before trading. (p. 39, p. 73, p. 77, p. 121, p. 127, p. 156)
- The convolution heat map is shifted 4 bars back, so the plotted plumes were not available in real time. (p. 184)
- Hurst and Hilbert-based cycle measurements are described as non-predictive or too noisy to trade. (p. 81, p. 202)
- The randomized equity spreadsheet treats profit factor as a per-trade payout ratio, unlike the gross-wins/gross-losses definition, and its printed cell references appear off by one row. (p. 235, p. 243)
- No complete trading system is given. StockSpotter results are hypothetical and the book is partly promotional (the author is a cofounder). (p. 244, p. 245)

## Quotes

> "Hope has a negative value in trading." (p. 240)

> "Monte Carlo analysis is the best and most reliable way to assess trading strategy performance." (p. 246)

> "works extraordinarily well when the market is in a trend mode" (p. 176)

## Glossary

- **Nyquist frequency**: 0.5 cycles per bar (2-bar period), the highest frequency that can be represented at one sample per bar.
- **Critical period**: Period at which a filter's output power is halved (-3 dB).
- **FIR / IIR**: Nonrecursive (finite impulse response) and recursive (infinite impulse response) filters.
- **Zero / pole**: Roots of the numerator (frequencies cancelled) and of the denominator (frequencies amplified) of a transfer response.
- **Decibel**: 20·log10 of amplitude ratio. -3 dB = half power, -6 dB = half amplitude.
- **Octave**: A 2:1 ratio in frequency or period.
- **Aliasing**: Spurious low-frequency content caused by undersampling. It dominates near Nyquist.
- **Dominant cycle (DC)**: The power-weighted central period of the current cycle spectrum, used to tune indicator lookbacks.
- **Spectral Dilation**: Growth of cycle amplitude with period in fractal market data, which distorts indicators.
- **Roofing filter**: High-pass plus SuperSmoother cascade passing roughly 10-48-bar cycles.
- **AGC**: Automatic gain control: normalization by a fast-attack, slowly decaying peak.
- **Q**: Center period divided by half-power bandwidth, a measure of band-pass selectivity.
- **Quadrature**: Component 90° out of phase with the in-phase signal (cosine relative to sine).
- **Profit factor**: Gross winnings divided by gross losses.
- **Maximum adverse excursion**: Worst open loss during a trade. Used to place disaster stops.
- **Telegrapher's equation**: Wave-like diffusion equation from a random walk with directional memory. Ehlers's model for cycle mode.
