---
title: "One of 242 configurations is accepted for the leveraged Blend 4 (a lower-risk point), the best pure gain fails deflation (p = 0.998), and the move to M4UX adds +0.05 Sharpe that fails in synthetic markets (P = 0.455 against the M4X), two of five required gates and the window after the trees' last edit (0.65 against 0.91)"
slug: composer/001-blend4-to-m4ux
date: 2026-12-10
status: draft
language: en
series: composer
asset_class: [us-etf, letf]
topics: [overfit, leverage, tactical]
related: [composer/000-composer-2000-symphonies, trend-sleeve/007-tqqq-dipbuy-shield]
---

# One of 242 configurations is accepted for the leveraged Blend 4 (a lower-risk point), the best pure gain fails deflation (p = 0.998), and the move to M4UX adds +0.05 Sharpe that fails in synthetic markets (P = 0.455 against the M4X), two of five required gates and the window after the trees' last edit (0.65 against 0.91)

**TL;DR**

- **The rules earn their keep.** The leveraged Blend 4 (M4X) has an after-tax Sharpe of 1.015 and a maximum drawdown of -34.0% (2011-02-23 to 2026-11-06). A constant-exposure book at the same mean weights has 0.749 and -53.4%: +0.266 Sharpe and 19.3 points of drawdown on the real-ETF panel, +0.344 and 29.9 points on the long simulated panel (H1 holds; bars +0.15 and 15 points).
- **The optimization finds one "accepted" configuration, and it is a lower-risk point.** Of 68 candidates of the families F1 to F7 (leveraged version), 1 is `accepted`, 3 `inconclusive`, 53 `rejected` and 11 are `risk choice`. The accepted one keeps leverage only in the QLD-to-TQQQ step: exposure 0.86 against 1.51, CAGR 22.4% against 33.0%, Sharpe +0.038, drawdown 12.3 points shallower. H2 (no `accepted`) therefore fails, as registered. The best pure gain is dropping R1 (+0.067 Sharpe, same drawdown, out-of-sample +0.111, bootstrap p 89%): it meets every other condition of `accepted`, but the registered exposure clause classes it as `risk choice` (exposure 1.39 against 1.51), it fails the in-sample window and its gain has a deflated Sharpe p of 0.998 at n = 2,941.
- **Leverage is a clean dial and R2 carries the result.** Across the 7 degrees of leverage the Sharpe range is 0.006 and the drawdown deepens at every step (H3 holds). Without R2 the M4X's Sharpe falls by 0.119, the largest of the four removals (H4 holds).
- **M4UX is a simplification, and its edge is not robust.** Four ETFs (TQQQ, PSQ, ZROZ, BIL) give 34.8% CAGR, Sharpe 1.065 and drawdown -34.3% against the M4X's 33.0%, 1.015 and -34.0%. In 200 synthetic markets the M4UX beats the M4X in 45.5% (bar 50%, H11 fails); it passes 3 of 5 required gates (the DSR p is 0.195 at the family's n of 2,941, the PBO 0.910); after the trees' last edit (2023-10-10) its Sharpe is 0.65 against the M4X's 0.91.
- **The rules sit on a peak.** Over 200 perturbations of windows and thresholds, 0% match the original M4UX Sharpe and the median change is -0.105 (H10 holds). The costs are real but moderate: costs x3 give Sharpe 0.96, one session late 1.01 with a -45.3% drawdown.

## Why

The "Blend 4" is a public four-rule blend (the rules appear here only as R1 to R4, store ids in `meta.yaml`), each rule holding 25% of the account. Its leveraged version (M4X) buys QLD where a rule says QQQ, TQQQ where it says QLD and SSO where it says SPY. A legacy study (`02-blend4-optimization`) tried 194 configurations looking for an improvement, found none that held, and then simplified the assembly into M4UX: the net Nasdaq exposure held only in TQQQ, a short leg (PSQ) on the rare days it is negative, and the idle part in ZROZ while ZROZ is above its 200-day average, else in BIL.

This study rebuilds that work on the market store and `oq_tools`, counts every configuration, writes the acceptance protocol before the run, and asks three things: (A) does any change to the weights, leverage, turnover and tax, defense asset, PSQ leg, composition or a risk layer improve the Blend 4; (B) is the unified, TQQQ-only M4UX equivalent to the M4X, and does its defense help; (C) how robust is the M4UX under the repository's robustness tool (perturbed windows and thresholds, ablated branches, synthetic markets) and the 7 gates at the honest n. It descends from composer/000, which found that the better a public backtest looks, the worse what comes after its last edit.

## Data & method

- **Rules.** R1 to R4 are four public rule trees of a strategy-sharing platform (Composer), plus AC (`U4MDrI1Gf5YZWOmcDWB2`), a fifth tree used only in the composition tests. Their rules are not described or transcribed here: the study publishes ids, our own assembly and our own statistics. Each rule is read from the store with its prices and opens (`symphony.prices`/`opens`); a rule's weights are set to zero until it has its first valid signal.
- **Assembly.** M4 = the four rules at 25% each; M4X = M4 leveraged one step; M4U = the four rules' net Nasdaq exposure B = 2(QQQ+SPY)+3QLD-PSQ built with the fewest ETFs (B above 2: TQQQ = B-2 and QLD = 3-B; B between 0 and 2: QLD = B/2; B below 0: PSQ = -B; the rest in BIL); M4UX = the M4U with QLD moved to TQQQ (QLD w becomes TQQQ 2w/3 and w/3 goes to the defense), the defense in ZROZ while ZROZ is above its SMA200, else BIL, plus the PSQ leg. Versions: `u` is the unleveraged rule set (judged against the M4) and `l` the leveraged one (judged against the M4X).
- **Panels.** Real panel: 23 ETFs with real prices, 2011-02-23 to 2026-11-06 (the BIL and SHY end), in-sample to 2018-12-31, out-of-sample from 2019-01-02; every column has a price from 2010-03-11. Long panel: 18 simulated series from `oq_tools.core.tickers` (QQQSIM, PSQ as QQQSIM at -1x, and so on), from 1986-12-11 (the first rule signal is ready 1987-09-25 to 1987-10-09), the long window from 1988-01-04, opens equal to the previous close; four eras (1988-99, 2000-10, 2011-18, 2019-end). Where both exist the simulated series correlate with the real ones at 1.0000 (QQQ and TQQQ daily returns, 2011 onward) and 0.9997 (ZROZ).
- **Engine.** `oq_tools.core.sim.simulate`: orders at the next open, 5 bps cost on each trade, 15% tax on realized gains with no loss carried. "Sharpe after tax" is the net return minus the T-bill return. Benchmark: QQQ buy-and-hold through the same engine; TQQQ as context.
- **242 configurations in 8 families:** F1 weights between rules (48), F2 leverage degree (20: lambda remap x7, partial leverage x3, cash x5 per version), F3 turnover and tax (26), F4 defense and PSQ (12), F5 composition (28), F6 risk layer (26), F7 unified defense (56), F8 path to the M4UX (26, leveraged version only). They are counted in the ledger as family `composer-catalog-decay`, so the honest n for the gates is 2,941 (the family's rows so far), not 242; the DSR at n = 242 is reported only as a descriptive reading.
- **Acceptance protocol (registered before the run).** `improves = (dSharpe > 0.02 and dDD >= -0.01) or (dDD > 0.01 and dSharpe >= -0.05)`, judged on the full, out-of-sample and pre-2011 windows; a paired stationary bootstrap (2,000 resamples, mean block 20, seed 0) gives `bs_p_accept`. Verdict: `rejected` if the full or out-of-sample window fails; `accepted` if `bs_p_accept >= 0.70`, the parameter's two neighbours also improve and the pre-2011 window improves; else `inconclusive`. An `accepted` or `inconclusive` configuration with mean exposure more than 5% below the reference and drawdown not at least 1 point shallower than the leverage frontier's is a `risk choice`, not an improvement. Parametric families are represented by the in-sample best parameter; the walk-forward is descriptive.
- **Robustness tool.** `oq_tools.tactical.symphony_robust`: perturbation of the rules' windows (20%), thresholds (25%) and a second kind of threshold (5 points) over 200 samples and a 70-point grid, 19 ablated branches, and 200 synthetic paths of 2,520 sessions (moving blocks of 20, seed 0) on which the four rules are run again.
- **Pre-registration.** `meta.yaml` was committed (9add957) before any simulation of the rules on market data (only dates and counts of the series had been read), then the rules and their tests (73107f7), one fix (aa3cbfa, see Caveats), the run (07a64c0), the report (db976e5) and two commits after the validation rounds (6536cf6 and the one that follows it) that replaced the branch labels in `perturbation.csv` and `ablation.csv` by indices and dropped the per-rule start dates from the summary; no number changed. The bars did not change after the run; the run is deterministic (three runs give byte-identical `results/`).

## Reference: what the four rules do, in four portfolios

| strategy | CAGR | Sharpe | Max DD | Trades/yr | Exposure | Long Sharpe | Long DD |
|---|---|---|---|---|---|---|---|
| M4 | 18.9% | 1.01 | -19.3% | 53 | 0.78 | 0.81 | -35.0% |
| M4X | 33.0% | 1.01 | -34.0% | 53 | 1.51 | 0.82 | -65.5% |
| M4U | 33.0% | 1.01 | -34.5% | 52 | 1.51 | 0.82 | -65.6% |
| M4U with ZROZ/BIL | 35.0% | 1.06 | -35.6% | 58 | 1.51 | 0.87 | -63.1% |
| M4UX | 34.8% | 1.07 | -34.3% | 59 | 1.51 | 0.87 | -62.8% |
| Constant exposure (M4X's mean weights) | 21.2% | 0.75 | -53.4% | 12 | 1.51 | 0.48 | -95.4% |
| QQQ (buy and hold) | 16.8% | 0.82 | -35.1% | n/a | n/a | 0.54 | -83.0% |
| TQQQ (buy and hold) | 34.9% | 0.79 | -81.7% | n/a | n/a | 0.51 | -100.0% |

All after the 15% tax and 5 bps costs. The M4 and the M4X have the same Sharpe (1.010 and 1.015): leverage here buys CAGR and drawdown in proportion, not efficiency. The constant-exposure book at the same mean weights is the test that the timing matters (H1).

Against QQQ, the M4UX's relative equity ends at 8.22x (minimum 1.217 on 2012-05-15, maximum 9.66, maximum relative drawdown -25.3%), above 1 on 100% of the 3,951 sessions after the 252-session warm-up; over 2,691 rolling five-year windows the median ratio is 2.06 (10th percentile 1.67). The relative curve is the telltale: it never crosses below QQQ in the sample, and that is the sample the rules were published from.

![Equity of the M4, M4X, M4UX, QQQ and TQQQ](assets/fig01-equity.png)

![Drawdowns](assets/fig02-drawdown.png)

![Relative equity against QQQ](assets/fig09-relative-qqq.png)

## What the optimization found (F1 to F7)

The leveraged version, 68 candidates, in the registered protocol: 1 `accepted`, 3 `inconclusive`, 53 `rejected`, 11 `risk choice`. Across both versions the 150 candidates give 1, 4, 130 and 15. The full table is `results/tables.md` and `results/candidates.csv`; the figure shows each candidate's change in Sharpe and drawdown against the M4X.

![Candidates against the M4X](assets/fig03-candidates.png)

- **F1, weights between rules (inverse volatility, equal risk contribution, inverse drawdown).** 0 accepted. ERC at 91 sessions has +0.030 Sharpe and +1.3 points of drawdown, with a bootstrap p of 80%, but it fails the out-of-sample window (+0.010 Sharpe, under the 0.02 floor) and the pre-2011 one (-0.038). The only `inconclusive` of the family is the inverse worst drawdown over 871 sessions (+0.020, +2.1 points, p 70%; the pre-2011 window fails through its drawdown, -2.5 points, and its neighbours do not hold). Equal weights are as good as any scheme tried.
- **F3, turnover and tax.** Confirmation days cost 0.145 to 0.265 Sharpe and the drift bands and minimum changes up to 0.20 change nothing (trades are already infrequent); loss carry-forward adds +0.002.
- **F4, defense and PSQ.** The defense asset (BIL, SGOV, SHY, IEF) moves Sharpe by at most 0.004; removing the PSQ leg costs 0.048 Sharpe and moving it to BIL 0.030.
- **F5, composition.** R2 carries the result: without R2 the Sharpe falls 0.119 and the drawdown deepens 6.7 points; without R1 it rises 0.067 (1.08) at the same drawdown, without R3 +0.016 (drawdown 6.9 points deeper) and without R4 +0.002 (3.4 points shallower). H4 holds: R2's removal is the largest fall. The "without R1" gain is the best pure gain of the study: it improves the full (+0.067 Sharpe, same drawdown, CAGR 34.7%), out-of-sample (+0.111) and pre-2011 windows and the bootstrap (p 89%), so it meets every condition of `accepted` but one. It is classed `risk choice` because its exposure is 8% below the M4X's (1.39 against 1.51) and the registered frontier, built on CAGR, is capped at the M4X's, so its drawdown is not 1 point shallower than the frontier's; it also fails the in-sample window (which only chooses parameters and is not part of the verdict) and the deflation: the gain's p is 0.998 at n = 2,941 (0.981 at n = 242; the undeflated PSR gives 0.60). It is the strongest candidate the study found and it is reported as the registered rule judged it, not promoted.
- **F6, risk layer (volatility target, drawdown cut).** The in-sample best of each is rejected (dSharpe +0.006 and -0.014).
- **F7, unified defense (fixed assets, trend, correlation, momentum, the consolidated M4U).** 0 accepted. The largest gains among the F7 candidates are +0.023 (TLT above its SMA167) and +0.021 (fixed GLD), both rejected.
- **F2, leverage degree (below).** The one `accepted` of the study is here.

### The leverage dial

Remapping a fraction lambda of each weight one leverage step up gives a Sharpe between 1.009 and 1.015 for the seven degrees; the drawdown goes from -19.3% (lambda 0, the M4) to -34.0% (lambda 1, the M4X) and deepens at every step (H3 holds: range 0.006, bar 0.05). Cutting risk assets to cash instead of remapping is worse at the same drawdown: 0.995 at exposure 1.21 against 1.010 for lambda 0.6 at exposure 1.22.

![The leverage dial and the cash frontier](assets/fig04-frontier.png)

| point | CAGR | Sharpe | Max DD | Exposure |
|---|---|---|---|---|
| lambda 0.0 (M4) | 18.9% | 1.010 | -19.3% | 0.78 |
| lambda 0.4 | 24.6% | 1.009 | -25.4% | 1.07 |
| lambda 0.8 | 30.2% | 1.012 | -31.3% | 1.36 |
| lambda 1.0 (M4X) | 33.0% | 1.015 | -34.0% | 1.51 |
| QLD to TQQQ only | 22.4% | 1.053 | -21.7% | 0.86 |

"QLD to TQQQ only" keeps the leverage on the Nasdaq rules' QLD leg and leaves the rest unleveraged. It is judged `accepted` by the registered protocol (bootstrap p 98%, out-of-sample +0.051 Sharpe and 12.9 points of drawdown, pre-2011 window also improves through the drawdown) and it is the one result against H2. It is a lower point on the risk dial (CAGR 22.4% against 33.0%, exposure 0.86): that it lands above the frontier of the lambda and cash dials, measured at its CAGR, is the finding, but it is a choice of risk, not free money. The legacy marked it `inconclusive` because its protocol also read synthetic markets; here they are not part of the verdict (see "What changed").

## From the Blend 4 to the M4UX

Three steps, each judged against the previous one:

1. **Unify (H5).** The M4U, the same net exposure with the fewest ETFs and a BIL remainder, against the M4X: dSharpe -0.0025 and dDD -0.5 points (bars 0.02 and 2 points). Holds.
2. **Defense in ZROZ above its SMA200, else BIL (H6).** M4U with the defense against the M4U: +0.046 Sharpe on the real panel and +0.051 on the long one; by era +0.007 (1988-99), +0.065 (2000-10), +0.139 (2011-18), +0.041 (2019-end). Holds (bars +0.02 and -0.02).
3. **TQQQ only (H7).** The M4UX against the M4U with the ZROZ/BIL defense: dSharpe +0.0075 and dDD +1.3 points on the real panel, +0.0045 and +0.27 on the long one (bars 0.03 and 3 points). Holds.

The sum, M4UX against M4X: +0.051 Sharpe and -0.3 points of drawdown on the real panel (bootstrap p of accepting: 53%; of the Sharpe alone: 76%), with a 59 trades a year against 53. The variants of the M4UX are in the figure and in `results/m4ux_variants.csv`: the defense in ZROZ above the SMA at 167, 200 and 240 gives Sharpe 1.065, 1.065 and 1.042; ZROZ always gives 1.035 but a -29.3% return in the 2021-2022 bear market; two and three times the hedge give 1.089 and 1.107.

![The M4UX and its variants](assets/fig06-m4ux-variants.png)

![Defense by era (long panel)](assets/fig05-defense-eras.png)

**PSQ (H8).** Without the hedge the M4UX gives up 0.41 points of CAGR on the real panel (0.36 long) and the 2021-2022 bear return is -11.3% instead of -3.8%, 7.5 points worse. Holds as a small insurance (bar: at most 1 point of CAGR, at least 5 points of bear return).

## Robustness

**The 7 gates at the honest n.** For the final M4UX (net curve, real panel): `walk_forward` passes (8 of 8 two-year windows positive), `bootstrap` passes (Sharpe 1.117, 99.9% interval 0.479 to 1.842), `cost_stress` passes (1.064 at x2 and 1.011 at x3); `pbo` fails (0.910 over 242 configurations and 12,870 block combinations; bar below 0.5) and `dsr` fails (p = 0.195 at the family's n of 2,941; 0.683 at the program's n of 1,145,174; 0.057 at n = 242 alone; bar 0.05). That is 3 of 5 required, so H9 (fewer than 5) holds. The two monitoring gates also fail: the last 12 months give -2.8% and the 3-month forward stress -18.9% (to 2026-11-06). The M4X passes the same 3 of 5 required and the 12-month monitor.

**Costs, delay, same close and entry dates (after tax).**

| strategy | base | cost x2 | cost x3 | one session late | same close | entry 2021 | after the last edit (2023-10-10) |
|---|---|---|---|---|---|---|---|
| M4 | 1.01, -19.3% | 0.93 | 0.84 | 0.92, -23.9% | 1.17 | 1.02 | 0.91, -18.2% |
| M4X | 1.01, -34.0% | 0.97 | 0.92 | 0.93, -43.7% | 1.16 | 0.98 | 0.91, -32.6% |
| M4UX | 1.07, -34.3% | 1.01 | 0.96 | 1.01, -45.3% | 1.23 | 0.81 | 0.65, -32.2% |

(Sharpe, with drawdown where it changes.) Starting between 2011 and 2020 the M4UX's Sharpe stays between 0.94 and 1.08; starting in 2021 it falls to 0.81. After the trees' last edit (the session after 2023-10-09) the M4UX has CAGR 22.6% and Sharpe 0.65 against the M4X's 33.2% and 0.91 and the M4's 20.5% and 0.91: the M4UX's extra Sharpe is gone and reversed in the one window the trees' author had not seen. The window is about three years, so it is descriptive, and it is not out-of-sample for the assembly: the M4UX was chosen with this window already in the sample, only the trees' parameters were fixed before it.

**The gate Sharpe and the table Sharpe.** The gates compute their own Sharpe on the net equity curve (1.117 for the M4UX, 1.064 and 1.011 at x2 and x3 costs); the tables use the Sharpe after tax net of the T-bill return (1.065). The two are different definitions: compare within a column only.

**Perturbation (H10).** Of 200 random perturbations of the rules' windows and thresholds, rebuilt into the M4UX, 0% have a Sharpe at or above the original's (1.065); the median change is -0.105 (10th to 90th percentile -0.160 to -0.042). On the 70-point grid of single-parameter changes the share at or above the original is 47%, the median -0.002, the best +0.027 and the worst -0.083. The rules sit on a peak. Holds (bar: at most 25% and a negative median).

![Perturbation](assets/fig07-perturbation.png)

**Ablation.** Of 19 branches, none is dead (each changes the M4UX when removed) and removing one lowers the Sharpe in 15 of 19; the largest change is 0.070.

**Synthetic markets (H11).** On 200 paths of 2,520 sessions with the rules run again, the median Sharpe is M4 0.719, M4X 0.771, M4UX 0.767, QQQ 0.895. P(M4X above M4) is 0.96, P(M4UX above M4X) 0.455 with a median difference of -0.0052, and P(M4UX above QQQ) 0.16. H11 fails: adopting the M4UX over the M4X assumes a structural gain that these paths do not show. The six finalists of the F2 families (the six highest bootstrap p, all at or near 100%) give P(above the M4X) of at most 0.03; the `accepted` QLD-to-TQQQ configuration (p 98%) is not among them, so its synthetic result was not measured.

![Synthetic markets](assets/fig08-synthetic.png)

**Walk-forward of the parametric families (descriptive).** Picking each two years the best parameter of the past, for the 13 leveraged parametric families, changes the Sharpe against the M4X by between -0.048 (the M4UX's SMA window) and +0.027 (momentum, 151 sessions) and the drawdown by between -2.3 and +2.1 points; three families clear the 0.02 floor (+0.023 with the drawdown 2.1 points shallower, +0.024 with +0.4 points, +0.027 with 1.4 points deeper). No verdict is attached to it. Per-family values are in `summary.json`.

## Hypotheses

| id | statement (bar) | measured | result |
|---|---|---|---|
| H1 | the rules beat a constant-exposure book (+0.15 Sharpe, 15 points) | +0.266, 19.3 points (long +0.344, 29.9) | holds |
| H2 | no `accepted` in F1 to F7 | 1: QLD to TQQQ only | fails |
| H3 | leverage is a dial (range 0.05, drawdown deeper each step) | range 0.006, deeper each step | holds |
| H4 | without R2 the Sharpe falls at least 0.08, the largest | -0.119, the largest | holds |
| H5 | unifying changes nothing (0.02, 2 points) | -0.0025, -0.5 points | holds |
| H6 | the ZROZ/BIL defense helps (+0.02 real and long, -0.02 per era) | +0.046, +0.051; eras +0.007 to +0.139 | holds |
| H7 | TQQQ only is equivalent (0.03, 3 points) | +0.0075, +1.3; long +0.0045, +0.27 | holds |
| H8 | PSQ is a small insurance (1 point of CAGR, 5 points of bear return) | -0.41 points; bear 7.5 points worse | holds |
| H9 | fewer than 5 of 5 required gates | 3 of 5 | holds |
| H10 | perturbation: at most 25% reach the original, median below zero | 0%, -0.105 | holds |
| H11 | P(M4UX above M4X) at least 0.50 in synthetic markets | 0.455 | fails |

## What changed vs the legacy study

There was no post for this study; the comparison is with the legacy report `02-blend4-optimization` and its scripts (read-only), rebuilt on the store and engine of this repository.

| item | legacy | rebuilt | reason |
|---|---|---|---|
| Configurations | 194, plus 56 for the unified version (250) | 242 | F2's lambda and partial rows counted once and judged against the M4X; same families otherwise |
| Acceptance | a materiality floor added after seeing a result | registered first, with a paired bootstrap, neighbours, the pre-2011 window and the risk-dial frontier | the floor was a deviation in the legacy |
| QLD to TQQQ only | `inconclusive` | `accepted` | the legacy also read synthetic markets; here they are not in the verdict |
| Deflation | the DSR of the best gain over 194 attempts | the family's n of 2,941 | the ledger counts every configuration of the family |
| M4 CAGR / Sharpe | 18.5% / 0.99 | 18.9% / 1.01 | store and engine differences, not isolated |
| M4X CAGR / Sharpe / DD | 32.1% / 0.997 / -36.8% | 33.0% / 1.015 / -34.0% | same |
| M4X long Sharpe / DD | 0.752 / -62.2% | 0.824 / -65.5% | same |
| M4UX CAGR / Sharpe / DD | 34.0% / 1.048 / -35.8% | 34.8% / 1.065 / -34.3% | same |
| M4UX long Sharpe / DD | 0.833 / -60.0% | 0.871 / -62.8% | same |
| M4UX bear 2021-22 | -3.9% | -3.8% | |
| Constant-exposure book | 25.7%, 0.746, -66.9% | 21.2%, 0.749, -53.4% | the legacy book is a fixed mix (66% QLD, 6% TQQQ, 27% BIL); this one holds the M4X's mean weights per asset class, so the books are not the same portfolio |
| Robustness | synthetic markets (160 paths), perturbation, same close and a walk-forward, at the legacy's n of 194 | the same families of tests (200 paths, 200 perturbations and a grid, 19 ablations), costs x2 and x3, one session late, entry dates, the window after the last edit, the 7 gates at the family's n of 2,941 | the repository's robustness protocol |

The conclusions of the legacy hold in direction: no optimization of the Blend 4 survives deflation (one `accepted` configuration is a lower-risk point), the M4UX is the Blend 4's simplification. The rebuilt numbers are close (Sharpe within 0.021 on the real panel, up to 0.07 on the long one) but not equal, and the differences are not isolated one by one.

## Conclusion / what I'd run

- **Nothing found improves the Blend 4 except by taking less risk.** No weight scheme, turnover rule, defense asset or risk layer improves it under the registered protocol; the only `accepted` configuration is a lower-risk point (exposure 0.86, CAGR 22.4%), and the best pure gain (dropping R1, +0.067 Sharpe) is not significant after deflation and is a `risk choice` by the registered rule. The lambda dial shows the trade: the Sharpe stays near 1.01 from -19% to -34% of drawdown.
- **M4UX over M4X is a convenience, not an edge.** Same exposure with four ETFs instead of up to six, +0.05 Sharpe on the real panel, but 45.5% in synthetic markets, 3 of 5 required gates, a bootstrap p of 53%, a worse Sharpe after the trees' last edit and about 7 more trades a year. Expect the M4X's performance from it.
- **Expect the real figure to be well below the headline.** The trees were published from a sample in which the relative equity never crosses below QQQ; the perturbation puts the original parameters near the top of their neighbourhood; the DSR at the honest n does not clear.
- **What I'd run:** this study recommends no new fund holding. If the Blend 4 is run at all, the M4UX's four funds (TQQQ, PSQ, ZROZ, BIL, with the due diligence below) are the ones the study keeps, sized for the drawdown of the long panel (-62.8%), not the real panel's -34%.

## Fund due diligence (Rule 6)

The M4UX holds TQQQ, PSQ, ZROZ and BIL; the pages below were read on 2026-12-10 (within a month).

| Fund | Role | Expense ratio | Net assets | Source | Risks and notes |
|---|---|---|---|---|---|
| TQQQ | the 3x Nasdaq-100 leg | 0.94% gross, 0.78% net; the page says the waiver runs through 2026-09-30, which has passed, so the net figure is unconfirmed | US$29.87B (no as-of date of its own; page price block 2026-12-09, NAV US$49.11) | [ProShares TQQQ page](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq), read 2026-12-10 | 3x the daily Nasdaq-100 return, inception 2010-02-09: other holding periods differ materially; swaps and futures; non-diversified; no notice of closure, split or index change on the page |
| PSQ | the -1x Nasdaq-100 hedge | 0.96% gross, 0.95% net (waiver through 2027-09-30) | US$603.1M (no as-of date of its own; NAV US$27.83 on 2026-12-09) | [ProShares PSQ page](https://www.proshares.com/our-etfs/leveraged-and-inverse/psq), read 2026-12-10 | -1x the daily Nasdaq-100 return, inception 2006-06-19; smallest of the four: the hedge leg is rarely held (net-short days), but liquidity should be checked before sizing; no notice of closure or change |
| ZROZ | the long zero-coupon Treasury defense while above its SMA200 | 0.15% net (0.15% gross, effective 2026-10-30, as read on 2026-12-04 for static-leverage/002) | about US$1.91B (Yahoo Finance, 2026-12-10, no as-of date shown); about US$1.92B on 2026-12-04 | [Yahoo Finance quote](https://finance.yahoo.com/quote/ZROZ/), read 2026-12-10; the issuer's page returned 404 that day, so the index and gross fee rest on the 2026-12-04 reading of the issuer's page | tracks the ICE BofA Long U.S. Treasury Principal STRIPS Index, inception 2009-10-30; very long duration, so rate rises hurt (the ZROZ-always variant returns -29.3% in the 2021-22 bear); no notice of closure or change |
| BIL | the cash leg | 0.1352% gross | US$52.51B on 2026-12-08 | [SPDR BIL page](https://www.ssga.com/us/en/intermediary/etfs/spdr-bloomberg-1-3-month-t-bill-etf-bil), read 2026-12-10 | tracks the Bloomberg 1-3 Month U.S. Treasury Bill Index, inception 2007-05-25; effective duration 0.14 years, 30-day SEC yield 3.96%; no notice of closure or change (the page footer shows an "Expiration Date" of 2027-11-30 beside an advertising-approval code, which is not a fund closure) |

## Caveats

- **Peak-sample data.** The real panel is 2011-02-23 to 2026-11-06, a period in which QQQ returned 16.8% a year; the long simulated panel adds 1988 to 2010 but its prices for TQQQ, PSQ and ZROZ are constructed from QQQ, BND and the other series, not traded.
- **The rules were fitted by their authors.** All figures use the trees as they stand today; the window after the last edit is about three years and descriptive.
- **A fix after a development run.** After the rules' commit, a development run on market data showed that a rule's weights were not zero before its first valid signal; aa3cbfa masks them and adds a test, with no change to a bar, a configuration or the registered counts; it changes the long panel and the synthetic paths only, and the development run before the fix gave the same H1 to H11 verdicts and the same verdict counts. Development runs outside the repository preceded the run commit, and commit timestamps do not by themselves prove the order: the order of the commits is the record.
- **"Accepted" is a protocol word.** The one `accepted` configuration was judged by the bars registered before the run; its exposure is 43% lower than the reference's and its CAGR 10.5 points lower. It was not hunted for after the fact, and it is not recommended here as an improvement over the M4X, only as a lower-risk point.
- **The leverage dial is counted once.** F2's lambda and partial rows are judged against the M4X for both versions, so the 150 candidates are fewer than the 242 configurations.
- **The family's n.** The DSR uses 2,941 because the 242 configurations enter their family in the ledger; at n = 242 alone the p is 0.057, still above 0.05.
- **The tax is a model**: 15% of realized gains, no loss carried, a single rate, in USD.
- **Execution.** Orders at the next open with 5 bps; real fills of TQQQ and PSQ, financing of the leveraged funds and the order size are not modeled beyond that.
- **No tests of broker practicalities** (the permission for leveraged and inverse ETFs, margin, short-sale limits).
- **The rules are private to the platform's catalog.** A third party cannot reproduce the run without the private provider; `results/` holds ids and our statistics only.
- **Tickers other than the four due-diligence funds.** QLD, SSO, QQQ, SPY, SHY, BND, IEF, TLT, TMF, GLD, KMLM, SGOV, QID, SQQQ, ROM, USD, TECL, SOXL and UUP appear only as historical or tested alternatives of the M4X or the variants, none is recommended or kept, and no fund due diligence was done for them. SGOV and KMLM are stood in by BIL and a simulated series before they exist.

## Reproduce

```bash
uv run python studies/composer/001-blend4-to-m4ux/src/run.py   # about 2 minutes under systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0; writes results/ and assets/
uv run python studies/composer/001-blend4-to-m4ux/src/run.py --tables   # results/tables.md from results/summary.json, with no run
uv run pytest studies/composer/001-blend4-to-m4ux/tests
```

The run needs the private provider in the store and is deterministic (seed 0).

## References

- Studies composer/000 (the decay of public backtests after the last edit) and trend-sleeve/007 (a TQQQ rule judged by the seven gates); the repository's `oq_tools.tactical.symphony`, `symphony_robust` and `oq_tools.validation`.
- Politis and Romano (1994), "The Stationary Bootstrap"; Bailey and Lopez de Prado (2014, the deflated Sharpe) and Bailey, Borwein, Lopez de Prado and Zhu (2017, the probability of backtest overfitting).
- The legacy report `02-blend4-optimization` of the tactical-backtester (private, read-only), for the numbers in "What changed".

<!-- validation: keep-draft after two Opus rounds (no third). Round 1 found rule parameters and branch paths in results/perturbation.csv and ablation.csv (fixed: indices only, with a test), a Conclusion that recommended funds without due diligence (rewritten to the four funds kept), and several overstated sentences (all corrected); round 2 confirmed that every number and the registered protocol check, and found per-rule start dates in summary.json (removed) and small wording issues (corrected). What blocks publication: commits 07a64c0 and db976e5 (and the study's history up to 6536cf6) still carry those rule parameters and branch paths in results/perturbation.csv, ablation.csv and summary.json, and the origin is public; the owner must rewrite the unpushed history (for instance squash 07a64c0 through 43deff8) before any push, which this queue cannot do (append-only). Open for the owner, in the frozen meta.yaml (cannot change after the run): the platform's own terms (`symphony`, `wt-cash-equal`), the line saying AC is a variant of R4, "RSI thresholds" and the listed signal and traded tickers. -->
