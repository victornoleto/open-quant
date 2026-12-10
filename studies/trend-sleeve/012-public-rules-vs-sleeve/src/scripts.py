"""Study trend-sleeve/012, the TradingView family: Python ports of eight TradingView scripts at the defaults of their Pine source, and the 24 rules built on them
(12 per universe). Ported from the legacy `tradingview-letf` study (src/indicators.py and src/rules.py).

Pine conventions kept: `ta.sma`, `ta.stdev` (population), `math.sum`, `ta.highest` and `ta.lowest` include the current bar and are NaN until the window fills;
`ta.ema` seeds on the first value and `ta.rma` on the simple mean of the first n; a comparison with NaN is false. Everything is causal: the value at t reads bars up to t.
Each indicator takes an OHLCV frame (open, high, low, close, volume) on the index's own calendar; `rule_weights` carries the states to the sessions of the ruler.
The open of the S&P 500 index is not reliable (it repeats the previous close on most days), so no rule reads it beyond the one feature of the neural network that needs it.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from oq_tools.signals.trend import alma, atr, ma_signal, williams_vix_fix

MINTICK = 0.01   # the S&P 500 and the Nasdaq-100 on TradingView
TV_UNIVERSES = ("SPX", "NDX")
TV_SUBSTITUTES = ["TTR", "MLNN", "FDCT", "SO"]
TV_OVERLAYS = ["WVF", "WVF_EXIT", "WVF_ENTRY", "TOPG", "TOPG_EXIT", "TOPG_ENTRY", "VCP", "DDC"]
TV_RULES = TV_SUBSTITUTES + TV_OVERLAYS
TV_LEGS = {"SPX": ("UPRO", "IEF"), "NDX": ("TQQQ", "IEF")}
SO_WARM = 200     # the oscillator takes the RMS of 100 bars twice: before that it has no scale
VCP_LEVEL, DDC_LEVEL = 90.0, 5


# ---------- Pine building blocks ----------

def sma(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).rolling(n).mean().to_numpy()


def stdev(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).rolling(n).std(ddof=0).to_numpy()


def rsum(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).rolling(n).sum().to_numpy()


def highest(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).rolling(n).max().to_numpy()


def lowest(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).rolling(n).min().to_numpy()


def shift(x: np.ndarray, k: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    if k < len(x):
        out[k:] = x[:len(x) - k]
    return out


def _recursive(x: np.ndarray, n: int, alpha: float, seed_sma: bool) -> np.ndarray:
    """Pine's recursion: `ta.rma` seeds on the simple mean of the first n values (NaN before), `ta.ema` on the first valid value."""
    out = np.full(len(x), np.nan)
    prev = np.nan
    s = sma(x, n) if seed_sma else x
    for i in range(len(x)):
        if np.isnan(prev):
            prev = s[i]
        elif not np.isnan(x[i]):
            prev = alpha * x[i] + (1 - alpha) * prev
        out[i] = prev
    return out


def ema(x: np.ndarray, n: int) -> np.ndarray:
    return _recursive(np.asarray(x, float), n, 2.0 / (n + 1), False)


def rma(x: np.ndarray, n: int) -> np.ndarray:
    return _recursive(np.asarray(x, float), n, 1.0 / n, True)


def rsi(c: np.ndarray, n: int) -> np.ndarray:
    ch = np.diff(c, prepend=np.nan)
    up = rma(np.where(np.isnan(ch), np.nan, np.maximum(ch, 0.0)), n)
    dn = rma(np.where(np.isnan(ch), np.nan, np.maximum(-ch, 0.0)), n)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(dn == 0, 100.0, np.where(up == 0, 0.0, 100 - 100 / (1 + up / dn)))
    r[np.isnan(up) | np.isnan(dn)] = np.nan
    return r


def linreg(x: np.ndarray, n: int) -> np.ndarray:
    """`ta.linreg(x, n, 0)`: the least-squares line evaluated on the current bar."""
    out = np.full(len(x), np.nan)
    t = np.arange(n, dtype=float)
    tm = t.mean()
    den = ((t - tm) ** 2).sum()
    for i in range(n - 1, len(x)):
        y = x[i - n + 1:i + 1]
        slope = ((t - tm) * (y - y.mean())).sum() / den
        out[i] = y.mean() + slope * (n - 1 - tm)
    return out


def percentrank(x: np.ndarray, n: int) -> np.ndarray:
    """`ta.percentrank`: the percentage of the n previous values (not the current one) at or below the current one."""
    out = np.full(len(x), np.nan)
    for i in range(n, len(x)):
        w = x[i - n:i]
        if np.isnan(x[i]) or np.isnan(w).any():
            continue
        out[i] = (w <= x[i]).sum() / n * 100
    return out


def _arr(df: pd.DataFrame, c: str) -> np.ndarray:
    return df[c].to_numpy(float)


def _series(df: pd.DataFrame, c: str) -> pd.Series:
    return df[c].astype(float)


# ---------- S1: Trend Target Ribbon [BOSWaves] ----------

def ttr(df: pd.DataFrame, alma_len: int = 34, alma_offset: float = 0.85, alma_sigma: float = 6.0, dev_len: int = 34, dev_mult: float = 0.65, slope_len: int = 3,
        slope_min: float = 0.08, atr_len: int = 14) -> pd.Series:
    """+1 / -1 / 0: bullish when the ALMA is rising (3-bar slope over the ATR above 0.08) and the close is above the ALMA plus 0.65 deviations, bearish on the mirror; the state holds."""
    c = _arr(df, "close")
    a = alma(_series(df, "close"), alma_len, alma_offset, alma_sigma).to_numpy()
    dev = stdev(c, dev_len)
    at = atr(_series(df, "high"), _series(df, "low"), _series(df, "close"), atr_len).to_numpy()
    with np.errstate(invalid="ignore"):
        slope = np.where(at > 0, (a - shift(a, slope_len)) / at, 0.0)
    bull = (slope > slope_min) & (c > a + dev * dev_mult)
    bear = (slope < -slope_min) & (c < a - dev * dev_mult)
    out, tr = np.zeros(len(c), int), 0
    for i in range(len(c)):
        if tr != 1 and bull[i]:
            tr = 1
        elif tr != -1 and bear[i]:
            tr = -1
        out[i] = tr
    return pd.Series(out, index=df.index, name="TTR")


# ---------- S2: Machine Learning Neural Network Engine ----------

ML_PRESETS = {  # response: (normalisation window, horizon, learning rate, warm-up, entry confirmations, exit confirmations)
    "Fast": (60, 5, 0.0045, 100, 2, 1), "Balanced": (100, 8, 0.0030, 150, 3, 2), "Smooth": (160, 13, 0.0018, 220, 5, 3)}
ML_SELECT = {"Responsive": (0.51, 0.43), "Balanced": (0.55, 0.39), "Selective": (0.59, 0.35)}


def mlnn(df: pd.DataFrame, response: str = "Balanced", selectivity: str = "Balanced") -> pd.Series:
    """The script's online 6-5-1 network (RMSprop, sine-seeded weights, no random numbers) blended with a structural score, a crisis detector and entry / exit
    confirmations; True while the model is long. Presets "Balanced" / "Balanced"."""
    norm_len, H, lr, warm_n, ent_conf, ex_conf = ML_PRESETS[response]
    ent_thr, ex_thr = ML_SELECT[selectivity]
    NI, NH, DECAY, EPS, REG = 6, 5, 0.99, 1e-6, 0.0002
    c, o, h, l = _arr(df, "close"), _arr(df, "open"), _arr(df, "high"), _arr(df, "low")
    v = _arr(df, "volume")
    n = len(c)

    def clamp(x, a, b):
        return np.minimum(b, np.maximum(a, x))

    def ratio(num, den, fb):
        num, den = np.asarray(num, float), np.asarray(den, float)
        bad = np.isnan(num) | np.isnan(den) | (np.abs(den) <= 1e-10)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(bad, fb, num / np.where(bad, 1.0, den))

    a14 = atr(_series(df, "high"), _series(df, "low"), _series(df, "close"), 14).to_numpy()
    e21, e34, e55, e120, e250 = (ema(c, k) for k in (21, 34, 55, 120, 250))
    f_level = clamp(ratio(e21 - e55, a14, 0.0) / 3.0, -1, 1)
    f_slope = clamp((rsi(c, 14) - 50) / 50, -1, 1)
    f_curve = clamp(ratio(c - linreg(c, 20), a14, 0.0) / 2.0, -1, 1)
    f_trend = clamp(ratio(c - shift(c, 10), rsum(np.abs(np.diff(c, prepend=np.nan)), 10), 0.0), -1, 1)
    f_vol = clamp(ratio(a14, sma(a14, norm_len), 1.0) - 1.0, -1, 1)
    uv = np.where(np.isnan(v), 1.0, v)
    rel_v = clamp(ratio(uv, sma(uv, 50), 1.0), 0, 3)
    f_press = clamp(ratio(c - o, h - l, 0.0) * rel_v / 2.0, -1, 1)
    F = np.column_stack([f_level, f_slope, f_curve, f_trend, f_vol, f_press])
    ready = ~np.isnan(F).any(1)
    target = clamp(ratio(c - shift(c, H), np.fmax(shift(a14, H), MINTICK * 4) * np.where(np.isnan(shift(a14, H)), np.nan, 1.0), 0.0), -1, 1)
    structural = clamp(f_level * 0.32 + f_slope * 0.13 + f_curve * 0.10 + f_trend * 0.35 - f_vol * 0.10, -1, 1)

    Wi = np.array([math.sin((k + 1) * 12.9898) * 0.10 for k in range(NI * NH)]).reshape(NH, NI)
    bh = np.zeros(NH)
    Wo = np.array([math.sin((k + 1) * 7.233) * 0.08 for k in range(NH)])
    bo = 0.0
    mWi, mbh, mWo, mbo = np.zeros((NH, NI)), np.zeros(NH), np.zeros(NH), 0.0

    def tanh(x):
        x = np.clip(x, -10, 10)
        return 2.0 / (1.0 + np.exp(-2.0 * x)) - 1.0

    def predict(x):
        hid = tanh(bh + Wi @ x)
        return float(tanh(bo + Wo @ hid))

    neural = np.zeros(n)
    model_err = base_err = np.nan
    resolved = 0
    hi63 = highest(c, 63)
    vr = ratio(a14, sma(a14, 100), 1.0)
    ret10 = ratio(c, shift(c, 10), 1.0) - 1.0
    dd63 = ratio(c, hi63, 1.0) - 1.0
    fdt = np.maximum(0.06, ratio(a14, c, 0.01) * 6.0)
    crisis = ((ret10 <= -fdt) & (vr >= 1.45)) | ((dd63 <= -0.14) & (c < e120) & (vr >= 1.25))
    c20 = shift(c, 20)
    long_, ent_n, ex_n = True, 0, 0
    out = np.zeros(n, bool)
    for t in range(n):
        can = t > norm_len + H + 60 and ready[t]
        if can:
            x = F[t - H]
            hid = tanh(bh + Wi @ x)
            y = float(tanh(bo + Wo @ hid))
            err = min(0.5, max(-0.5, target[t] - y))
            g_out = err * (1 - y * y)
            g_hid = g_out * Wo * (1 - hid * hid)          # with the old output weights
            gw = g_out * hid
            mWo = DECAY * mWo + (1 - DECAY) * gw * gw
            Wo = Wo + lr * gw / np.sqrt(mWo + EPS) - lr * REG * Wo
            mbo = DECAY * mbo + (1 - DECAY) * g_out * g_out
            bo = bo + lr * g_out / math.sqrt(mbo + EPS)
            gi = np.outer(g_hid, x)
            mWi = DECAY * mWi + (1 - DECAY) * gi * gi
            Wi = Wi + lr * gi / np.sqrt(mWi + EPS) - lr * REG * Wi
            mbh = DECAY * mbh + (1 - DECAY) * g_hid * g_hid
            bh = bh + lr * g_hid / np.sqrt(mbh + EPS)
        neural[t] = predict(F[t]) if ready[t] else 0.0
        if can and t >= H:
            ce = abs(target[t] - neural[t - H])
            cb = abs(target[t] - structural[t - H])
            if not np.isnan(cb):
                model_err = ce if np.isnan(model_err) else model_err * 0.98 + ce * 0.02
                base_err = cb if np.isnan(base_err) else base_err * 0.98 + cb * 0.02
                resolved += 1
        skill = np.nan if (np.isnan(model_err) or np.isnan(base_err) or base_err <= EPS) else 1 - model_err / base_err
        if resolved < warm_n:
            infl = min(0.30, resolved * 0.30 / warm_n)
        else:
            infl = min(0.70, max(0.35, 0.45 + skill)) if (not np.isnan(skill) and skill > 0) else 0.20
        comb = min(1.0, max(-1.0, neural[t] * infl + structural[t] * (1 - infl))) if ready[t] else np.nan
        bull_p = 1 / (1 + math.exp(-min(30, max(-30, comb * 2.6)))) if ready[t] else np.nan
        if ready[t]:
            raw_exit = crisis[t] or (bull_p <= ex_thr and c[t] < e120[t] and c[t] < e250[t])
            raw_entry = bull_p >= ent_thr and c[t] > e34[t] and (c[t] > c20[t] or c[t] > e120[t])
            if long_:
                ex_n = ex_n + 1 if raw_exit else 0
                ent_n = 0
                if crisis[t] or ex_n >= ex_conf:
                    long_, ex_n = False, 0
            else:
                ent_n = ent_n + 1 if (raw_entry and not crisis[t]) else 0
                ex_n = 0
                if ent_n >= ent_conf:
                    long_, ent_n = True, 0
        out[t] = long_ and bool(ready[t])
    return pd.Series(out, index=df.index, name="MLNN")


# ---------- S3: Fractal Drift Continuity Trend ----------

def fdct(df: pd.DataFrame, fractal_len: int = 24, dim_smooth: int = 3, atr_len: int = 14, drift_len: int = 3, drift_infl: float = 1.5, disp_infl: float = 0.30,
         press_smooth: int = 3, rev_thr: float = 0.18, frac_prot: float = 0.25, impulse: bool = True, imp_thr: float = 1.20) -> pd.Series:
    """+1 / -1 / 0 from an adaptive (fractal-dimension) trend line, its drift and displacement in ATRs, and an impulse override."""
    c, h, l = _arr(df, "close"), _arr(df, "high"), _arr(df, "low")
    src = (h + l) / 2
    n = len(c)
    full = fractal_len - fractal_len % 2
    half = full // 2
    rec = highest(h, half) - lowest(l, half)
    prev = highest(shift(h, half), half) - lowest(shift(l, half), half)
    comp = highest(h, full) - lowest(l, full)
    n1, n2, n3 = rec / half, prev / half, comp / full
    dim = np.full(n, 1.5)
    trend = np.full(n, np.nan)
    d = 1.5
    for i in range(n):
        if i >= full - 1 and n1[i] > 0 and n2[i] > 0 and n3[i] > 0:
            d = max(1.0, min(2.0, (math.log(n1[i] + n2[i]) - math.log(n3[i])) / math.log(2.0)))
        dim[i] = d
        al = max(0.01, min(1.0, math.exp(-4.6 * (d - 1.0))))
        trend[i] = src[i] if i == 0 or np.isnan(trend[i - 1]) else al * src[i] + (1 - al) * trend[i - 1]
    at = atr(_series(df, "high"), _series(df, "low"), _series(df, "close"), atr_len).to_numpy()
    safe = np.maximum(np.where(np.isnan(at), h - l, at), MINTICK)
    hist = shift(trend, drift_len)
    hist = np.where(np.isnan(hist), trend, hist)
    drift = (trend - hist) / (safe * drift_len)
    disp = np.clip((c - trend) / safe, -2.5, 2.5)
    press = ema(drift * drift_infl + disp * disp_infl, press_smooth)
    cong = np.clip(ema(dim, dim_smooth) - 1.0, 0.0, 1.0)
    thr = rev_thr + frac_prot * cong
    bull_ev = (press > thr) & (c > trend)
    bear_ev = (press < -thr) & (c < trend)
    ph, pl = shift(h, 1), shift(l, 1)
    bull_imp = impulse & (c > trend + imp_thr * safe) & (c > ph)
    bear_imp = impulse & (c < trend - imp_thr * safe) & (c < pl)
    warm = max(full, atr_len) + drift_len + press_smooth
    out, sq = np.zeros(n, int), 0
    for i in range(n):
        if i >= warm and not np.isnan(at[i]) and not np.isnan(press[i]):
            if sq == 0:
                sq = 1 if press[i] >= 0 else -1
            elif sq == -1 and (bull_ev[i] or bull_imp[i]):
                sq = 1
            elif sq == 1 and (bear_ev[i] or bear_imp[i]):
                sq = -1
        out[i] = sq
    return pd.Series(out, index=df.index, name="FDCT")


# ---------- S4: Synthetic Oscillator (Ehlers, TASC 2026.04) ----------

def _coef(period: float) -> tuple[float, float, float]:
    q = math.exp(-1.414 * math.pi / period)
    return q, 2.0 * q * math.cos(1.414 * math.pi / period), q * q


def synthetic_oscillator(df: pd.DataFrame, lb: int = 15, ub: int = 25) -> pd.Series:
    """Ehlers' synthetic oscillator in [-1, 1]: a band-passed price, its dominant cycle from the analytic signal, and a sine of the accumulated phase."""
    src = _arr(df, "close")
    n = len(src)
    hw = np.array([1 - math.cos(2 * math.pi * k / 13) for k in range(1, 13)])   # Hann(12), k = 1 is the current bar
    price = np.zeros(n)
    for i in range(n):
        acc = 0.0
        for k in range(12):
            acc += hw[k] * (src[i - k] if i - k >= 0 else 0.0)
        price[i] = acc / hw.sum()

    def hp(x, period):
        _, c1, c2 = _coef(period)
        a0 = (1 + c1 + c2) / 4
        out = np.zeros(n)
        for i in range(4, n):
            out[i] = a0 * (x[i] - 2 * x[i - 1] + x[i - 2]) + c1 * out[i - 1] - c2 * out[i - 2]
        return out

    def supersmoother(x, period):
        _, c1, c2 = _coef(period)
        a0 = (1 - c1 + c2) / 2
        out = x.copy()
        for i in range(4, n):
            out[i] = a0 * (x[i] + x[i - 1]) + c1 * out[i - 1] - c2 * out[i - 2]
        return out

    def ultimate(x, period):
        _, c1, c2 = _coef(period)
        a0 = (1 + c1 + c2) / 4
        out = x.copy()
        for i in range(4, n):
            out[i] = (1 - a0) * x[i] + (2 * a0 - c1) * x[i - 1] + (c2 - a0) * x[i - 2] + c1 * out[i - 1] - c2 * out[i - 2]
        return out

    def rms(x, k):
        s2 = rsum(x * x, k)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(np.isnan(s2) | (s2 == 0), 0.0, np.sqrt(s2 / k))

    lp = supersmoother(hp(price, ub), lb)
    r = rms(lp, 100)
    re = np.where(r != 0, lp / np.where(r != 0, r, 1), 0.0)
    roc = re - shift(re, 1)
    roc[0] = np.nan
    q = rms(np.nan_to_num(roc), 100)
    q[:100] = 0.0                       # `math.sum` with the first `roc` NaN stays NaN for 100 bars, so the RMS is 0
    im = np.where(q != 0, np.nan_to_num(roc) / np.where(q != 0, q, 1), 0.0)
    mid = int(math.sqrt(lb * ub))
    bp = ultimate(hp(src, mid), mid)
    out = np.zeros(n)
    ph, so_prev = 0.0, np.nan
    for i in range(n):
        if i == 0 or np.isnan(roc[i]):
            dc = 0.0
        else:
            den = roc[i] * im[i] - (im[i] - im[i - 1]) * re[i]
            dc = 6.28 * (re[i] ** 2 + im[i] ** 2) / den if den != 0 else 0.0
        dc = max(lb, min(ub, dc))
        ph += 2 * math.pi / dc
        if i > 0 and bp[i] > 0 >= bp[i - 1]:
            ph = math.pi / dc
        elif i > 0 and bp[i] < 0 <= bp[i - 1]:
            ph = math.pi + math.pi / dc
        so = math.sin(ph)
        if not np.isnan(so_prev):
            if 0 < ph < math.pi / 2 and so < so_prev:
                so = so_prev
            elif math.pi < ph < 3 * math.pi / 2 and so > so_prev:
                so = so_prev
        out[i] = so_prev = so
    return pd.Series(out, index=df.index, name="SO")


# ---------- O1: Williams Vix Fix Bottoms and Tops ----------

def wvf_events(df: pd.DataFrame, highs: bool, pd_: int = 22, bbl: int = 20, mult: float = 2.0, lb: int = 50, ph: float = 0.85, pl: float = 1.01, lt_lb: int = 40,
               mt_lb: int = 14, strength: int = 3) -> pd.Series:
    """`alert3` (the filtered entry) of the "Highs" mode (tops) or the "Lows" mode (bottoms). The bottoms use `oq_tools.signals.trend.williams_vix_fix`."""
    c, h, l = _arr(df, "close"), _arr(df, "high"), _arr(df, "low")
    if highs:
        lo = lowest(c, pd_)
        w = (lo - h) / lo * 100
    else:
        w = williams_vix_fix(_series(df, "close"), _series(df, "low"), pd_).to_numpy()
    sd = mult * stdev(w, bbl)
    mid = sma(w, bbl)
    lower, upper = mid - sd, mid + sd
    r_hi = highest(w, lb) * (pl if highs else ph)
    r_lo = lowest(w, lb) * (ph if highs else pl)
    w1, up1, lo1, rh1, rl1 = (shift(x, 1) for x in (w, upper, lower, r_hi, r_lo))
    if highs:
        filt = ((w1 <= lo1) | (w1 <= rl1)) & (w > lower) & (w > r_lo)
        rng = (h < shift(h, 1)) & (c < shift(l, 1))
        ev = rng & (c < shift(c, strength)) & ((c > shift(c, lt_lb)) | (c > shift(c, mt_lb))) & filt
    else:
        filt = ((w1 >= up1) | (w1 >= rh1)) & (w < upper) & (w < r_hi)
        rng = (l > shift(l, 1)) & (c > shift(h, 1))
        ev = rng & (c > shift(c, strength)) & ((c < shift(c, lt_lb)) | (c < shift(c, mt_lb))) & filt
    return pd.Series(ev, index=df.index, name="WVF_" + ("TOP" if highs else "BOTTOM"))


# ---------- O2: Top G indicator [BigBeluga] ----------

def topg_events(df: pd.DataFrame, length: int = 150, roc_thr: float = 2.0) -> pd.DataFrame:
    """The strict top (`top`) and bottom (`bottom`, the script's G) events: a pivot at the 150-bar extreme confirmed two bars later with the ROC(8) over its 200-bar deviation beyond +-2."""
    c, h, l = _arr(df, "close"), _arr(df, "high"), _arr(df, "low")
    lo, hi = lowest(l, length), highest(h, length)
    with np.errstate(invalid="ignore", divide="ignore"):
        roc = 100 * (c - shift(c, 8)) / shift(c, 8)
        roc = roc / stdev(roc, 200)
    roc2 = shift(roc, 2)
    top = (h < hi) & (shift(h, 1) == shift(hi, 1)) & (roc2 > roc_thr) & (lo == shift(lo, 5))
    g = (shift(l, 1) == shift(lo, 1)) & (l > lo) & (shift(l, 2) == shift(lo, 2)) & (roc2 < -roc_thr)
    return pd.DataFrame({"top": top, "bottom": g}, index=df.index)


# ---------- O3: Vol-Control Fund Positioning ----------

def vcp_pctl(df: pd.DataFrame, bond: pd.Series, target: float = 10.0, max_lev: float = 150.0, lag: int = 2, lookback: int = 1260, lam_s: float = 0.94,
             lam_l: float = 0.97, win_b: int = 21, win_c: int = 63, eq_share: float = 0.60) -> pd.Series:
    """The percentile of the estimated exposure of a volatility-control fund (the preset "Blend of Four Designs") within its last 1,260 values; `bond` is the bond price on the index's calendar."""
    c = _arr(df, "close")
    b = bond.reindex(df.index).to_numpy(float)
    n = len(c)
    tv, ml = target / 100, max_lev / 100
    r = np.log(c / shift(c, 1))
    r2 = np.nan_to_num(r * r)
    rb = np.log(b / shift(b, 1))
    vs = vl = ps = pl = np.nan
    n_ret = n_port = 0
    sb, sc = rsum(r2, win_b), rsum(r2, win_c)
    exp_t = np.full(n, np.nan)

    def lev(v):
        return np.nan if np.isnan(v) else (ml if v <= 0 else min(ml, tv / v))

    for i in range(n):
        if not np.isnan(r[i]):
            n_ret += 1
            vs = r2[i] if np.isnan(vs) else lam_s * vs + (1 - lam_s) * r2[i]
            vl = r2[i] if np.isnan(vl) else lam_l * vl + (1 - lam_l) * r2[i]
        warm = n_ret >= max(win_c, win_b, 63)
        va = math.sqrt(252 * max(vs, vl)) if warm else np.nan
        vb = math.sqrt(252 * sb[i] / win_b) if warm else np.nan
        vc = math.sqrt(252 * sc[i] / win_c) if warm else np.nan
        if not np.isnan(r[i]) and not np.isnan(rb[i]):
            rp2 = (eq_share * r[i] + (1 - eq_share) * rb[i]) ** 2
            n_port += 1
            ps = rp2 if np.isnan(ps) else lam_s * ps + (1 - lam_s) * rp2
            pl = rp2 if np.isnan(pl) else lam_l * pl + (1 - lam_l) * rp2
        vd = math.sqrt(252 * max(ps, pl)) if (warm and n_port >= 63) else np.nan
        ks = [lev(va), lev(vb), lev(vc), eq_share * lev(vd) if not np.isnan(vd) else np.nan]
        ks = [k for k in ks if not np.isnan(k)]
        exp_t[i] = sum(ks) / len(ks) if ks else np.nan
    live = shift(exp_t, lag)
    n_live = np.cumsum(~np.isnan(live))
    pr = percentrank(live, lookback)
    pr[n_live <= lookback] = np.nan
    return pd.Series(pr, index=df.index, name="VCP_PCTL")


# ---------- O4: Distribution Day Counter ----------

def ddc(df: pd.DataFrame, min_drop: float = 0.2, window: int = 25, rally: float = 5.0) -> pd.Series:
    """Distribution days in the window: a close down 0.2% or more on higher volume, dropped after 25 bars or a 5% rally from its close; the running count."""
    c, v = _arr(df, "close"), _arr(df, "volume")
    n = len(c)
    out = np.zeros(n, int)
    bars: list[int] = []
    closes: list[float] = []
    for i in range(n):
        keep = [(b, x) for b, x in zip(bars, closes) if not (i - b >= window or (rally > 0 and c[i] >= x * (1 + rally / 100)))]
        bars, closes = [b for b, _ in keep], [x for _, x in keep]
        has = i > 0 and not np.isnan(v[i]) and not np.isnan(v[i - 1]) and v[i - 1] > 0
        if has and c[i] < c[i - 1] * (1 - min_drop / 100) and v[i] > v[i - 1]:
            bars.append(i)
            closes.append(c[i])
        out[i] = len(bars)
    s = pd.Series(out, index=df.index, name="DDC")
    s[np.isnan(v)] = 0
    return s


# ---------- the rules ----------

def to_sessions(s: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """A boolean state on the index's calendar, read on the ruler's sessions: the last value dated on or before each session, False before the first."""
    x = s.astype(float)
    return x.reindex(x.index.union(index)).ffill().reindex(index).fillna(0.0).astype(bool)


def events_to_sessions(ev: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """An event on the index's calendar lands once, on the first session on or after it."""
    cum = ev.astype(int).cumsum()
    c = cum.reindex(cum.index.union(index)).ffill().fillna(0).reindex(index)
    return (c.diff().fillna(c) > 0).astype(bool)


def latch(base: pd.Series, top: pd.Series | None, bottom: pd.Series | None) -> pd.Series:
    """The event latch: a top puts it outside, a bottom inside, any change of the base resets it to neutral. ON = (base on and not outside) or (base off and inside)."""
    b = base.to_numpy(bool)
    t = np.zeros(len(b), bool) if top is None else top.reindex(base.index, fill_value=False).to_numpy(bool)
    d = np.zeros(len(b), bool) if bottom is None else bottom.reindex(base.index, fill_value=False).to_numpy(bool)
    out, lk = np.zeros(len(b), bool), 0       # 0 neutral, -1 outside, +1 inside
    for i in range(len(b)):
        if i > 0 and b[i] != b[i - 1]:
            lk = 0
        if t[i]:
            lk = -1
        elif d[i]:
            lk = 1
        out[i] = (b[i] and lk != -1) or (not b[i] and lk == 1)
    return pd.Series(out, index=base.index)


def indicator_outputs(df: pd.DataFrame, bond: pd.Series) -> dict:
    """The raw outputs of the eight scripts on the index's calendar."""
    so = synthetic_oscillator(df)
    so.iloc[:SO_WARM] = np.nan
    return {"TTR": ttr(df), "MLNN": mlnn(df), "FDCT": fdct(df), "SO": so, "WVF_TOP": wvf_events(df, True), "WVF_BOTTOM": wvf_events(df, False),
            "TOPG": topg_events(df), "VCP": vcp_pctl(df, bond), "DDC": ddc(df)}


def tv_states(universe: str, outputs: dict, base: pd.Series, index: pd.DatetimeIndex) -> dict[str, pd.Series]:
    """The 12 rules of one universe as a boolean ON state on `index`. TTR, MLNN, FDCT and SO substitute for the base (off before their warm-up); the others are overlays
    on `base` (the base itself before their warm-up): VCP and DDC veto it in a risk state, WVF and TOPG are latches of events (both, only the tops: `_EXIT`, only the bottoms: `_ENTRY`)."""
    o = outputs
    states = {"TTR": to_sessions(o["TTR"] == 1, index), "MLNN": to_sessions(o["MLNN"], index), "FDCT": to_sessions(o["FDCT"] == 1, index), "SO": to_sessions(o["SO"] > 0, index)}
    for name, (top, bot) in {"WVF": (o["WVF_TOP"], o["WVF_BOTTOM"]), "TOPG": (o["TOPG"].top, o["TOPG"].bottom)}.items():
        t, b = events_to_sessions(top, index), events_to_sessions(bot, index)
        states[name] = latch(base, t, b)
        states[f"{name}_EXIT"] = latch(base, t, None)
        states[f"{name}_ENTRY"] = latch(base, None, b)
    states["VCP"] = base & ~to_sessions(o["VCP"] >= VCP_LEVEL, index)
    states["DDC"] = base & ~to_sessions(o["DDC"] >= DDC_LEVEL, index)
    return {f"{universe}_{k}": states[k] for k in TV_RULES}


def tv_weights(universe: str, state: pd.Series) -> pd.DataFrame:
    on, off = TV_LEGS[universe]
    return pd.DataFrame({on: state.astype(float), off: 1.0 - state.astype(float)})


def tv_base(px: pd.Series) -> pd.Series:
    """The base of a universe: SMA200 with a +-2% band of the total-return level (SPYSIM for SPX, QQQSIM for NDX)."""
    return ma_signal(px, 200, enter=0.02, exit=0.02).astype(bool)
