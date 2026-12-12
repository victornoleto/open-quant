"""Tactical signals: daily prices in, a 0/1 series out, on the same index.

A signal is causal (the value on day t uses prices up to t and nothing later), 0 while its indicator is still warming
up, and 0 on the first day when a tolerance band leaves the state open. Tolerances are fractions (0.04 is 4%). The
caller decides when the position changes: the series says what the rule holds at each close.

Three modules: `carver` (continuous forecasts instead of 0/1: expanding forecast scalar, blended volatility, multi-speed EWMAC, skew, forecast blend, position buffering), `trend` (moving-average band, the same band over a grid of entry and exit pairs, crossover, ROC, volatility cap, Aroon, RSI (Wilder or the simple-mean one of the post panel), stochastic RSI, AR(1), volatility percentile (strict or pandas-style), variable-length average, VIDYA, Clenow momentum score, EWMAC forecast, ALMA, Wilder's ATR, Keller's 13612 momentum, the efficiency ratio, the Williams VIX Fix) and
`composite` (k-of-n vote with hysteresis, k-closes confirmation, recession alarm, rearm window, and `dip_shield`, which returns a DataFrame of
0/1 columns: the trend, dip, shield and half states, and `dip_shield_panel`, the same machine over many paths at once).

Ported from the legacy LETF indicator registry, the voting indicator, the post strategies and the Aroon and
band-rotation studies.
"""
