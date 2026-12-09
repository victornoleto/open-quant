---
title: "Relative equity against the benchmark, and why the start date decides it"
slug: foundation/002-relative-equity-vs-benchmark
date: 2026-12-07
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/LETFs/comments/1t5mstd/are_drawdowns_even_the_right_metric_for_letf/
  id: 1t5mstd
  date: 2026-05-06
series: foundation
asset_class: [us-etf, letf]
topics: [relative-equity, telltale, drawdown]
related: [foundation/001-engine-parity]
---

# Relative equity against the benchmark, and why the start date decides it

**TL;DR**

- The original post argued that a leveraged strategy should be judged by its equity relative to SPY buy-and-hold,
  not by its absolute drawdown. The lens is useful, but **measured from one start date (1986) it hides most of the
  risk**: the same QLD/ZROZ SMA200 rotation that was above SPY on 100% of days from 1986 was above SPY on only
  27% of days for an investor who entered at the March 2000 peak, and sat at 0.29× SPY two years later.
- The fix is the **telltale**: the final strategy ÷ SPY ratio for every holding period of a given length, entering on
  every session. Over 1 year the three strategies end ahead of SPY only 56–70% of the time; over 10 years 87–100%;
  over 15 years and more, almost always. That is the honest version of the post's claim, and it is now
  `oq_tools.core.relative` for every later study.
- Redone on the market store with costs, the post's numbers shrink: the vote-of-2 rotation ends 75× SPY, not 256×,
  and its worst post-warmup ratio is 0.85, not 1.44; the HFEA basket, which the post said fails the lens, passes
  it here (99% of days above SPY), so the post's counter-example does not reproduce.
- All three pass both pre-registered relative bars and the DSR at n = 3, and fail the required gates on PBO, which
  is not informative with three unrelated strategies (see Caveats). No strategy is promoted by this study.

## Why

Post #53 made a methodological point: a 2× or 3× LETF strategy inherits a deep drawdown from the asset class itself,
so rejecting it for a −75% drawdown filters on the wrong thing. What an investor gives up is the benchmark they would
otherwise hold. The post plotted strategy ÷ SPY from 1986 and called a strategy better if that ratio stayed above 1.

The most upvoted reply named the flaw: the plot depends on the start date ("move the start to just before the
dot-com crash"). Another asked for rolling periods. This study builds the metric so that both objections are part of
it, and reruns the post's three strategies through it.

## Data & method

- **Data**: total-return series from the market store, read through `oq_tools.core.backtest.load_prices`:
  QQQSIM (signal), QLDSIM, ZROZSIM, UPROSIM, TMFSIM and the benchmark SPYSIM, 1986-01-02 to 2026-11-27. Before each
  fund's inception the series is simulated from its index (daily-reset leverage with financing and fees).
- **Strategies** (the post's three; no parameter chosen here):
  1. *QLD/ZROZ SMA200*: QQQ above its 200-day average → 100% QLD, else 100% ZROZ.
  2. *QLD/ZROZ vote 2*: at least 2 of [QQQ > SMA200, QQQ > SMA50, 21-day volatility < 40%, 30-day AR(1) > 0] →
     QLD, else ZROZ.
  3. *HFEA 55/45*: UPRO 55% / TMF 45%, rebalanced on the last session of each quarter.
- **Simulation**: `oq_tools.core.sim.simulate`, signal and order at the same close, 5 bps a side on traded value.
- **Metric** (`oq_tools.core.relative`): `relative_equity` is strategy ÷ benchmark, both set to 1 on the first
  common date; `relative_summary` reports the share of days above 1 after a 252-session warmup, the minimum, the end
  ratio, its annualised excess and the drawdown of the ratio itself. `windows` + `telltale` take every holding
  period of 1–30 years entering on each session after the warmup and report P(ratio > 1), quantiles of the final
  ratio, the annualised median excess and the average ratio when behind. "Independent" is the number of
  non-overlapping periods the history holds: at 20 years there are two, so a 100% there is two observations.
- **Pre-registration** (`meta.yaml`, committed before the first run): H1, the 1986 view overstates (from the 2000
  peak both rotations spend material time below SPY, and the 10-year telltale is lower than the share of days above
  SPY from 1986); H2, the HFEA basket fails both lenses. Bars: the post's (≥ 95% of days above SPY) and the
  telltale's (P ≥ 0.75 and median excess ≥ 3 pp a year at 10 and 20 years), plus the seven gates of
  `oq_tools.validation`. Trial family `relative-equity-lens`, n = 3; power of the required gates 0.56 (40 years,
  Sharpe 0.5, n = 3, from the regenerated power table).

## Results: the post's lens

| Strategy | CAGR | Sharpe | Max DD | End × start | Days above SPY | Min ratio | End ratio | Excess / yr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QLD/ZROZ SMA200 | 20.2% | 0.67 | -78.6% | 1866 | 100.00% | 1.42 | 22.7 | 7.9% |
| QLD/ZROZ vote 2 | 23.8% | 0.72 | -85.3% | 6203 | 99.71% | 0.85 | 75.3 | 11.1% |
| HFEA 55/45 | 16.1% | 0.63 | -70.8% | 445 | 99.04% | 0.89 | 5.4 | 4.2% |
| SPY (benchmark) | 11.4% | 0.68 | -55.1% | 82 | — | — | — | — |

![Growth of 1](assets/fig01-equity.png)

![Equity relative to SPY from 1986](assets/fig02-relative-1986.png)

From 1986 the picture is the post's: all three strategies are above SPY on 99–100% of days after the first year.

## Results: the same lens from another start date

| Strategy | From | Days above SPY | Min ratio | Min on | End ratio | Excess / yr |
|---|---|---:|---:|---|---:|---:|
| QLD/ZROZ SMA200 | 1986-01-02 | 100.0% | 1.42 | 1987-01-07 | 22.65 | 7.9% |
| QLD/ZROZ SMA200 | 2000-03-24 | 27.4% | 0.29 | 2002-03-19 | 1.33 | 1.1% |
| QLD/ZROZ vote 2 | 1986-01-02 | 99.7% | 0.85 | 1986-12-31 | 75.31 | 11.1% |
| QLD/ZROZ vote 2 | 2000-03-24 | 60.7% | 0.23 | 2002-04-10 | 5.50 | 6.6% |
| HFEA 55/45 | 1986-01-02 | 99.0% | 0.89 | 1990-10-11 | 5.40 | 4.2% |
| HFEA 55/45 | 2000-03-24 | 71.5% | 0.70 | 2002-07-29 | 2.22 | 3.0% |

![Equity relative to SPY from the 2000 peak](assets/fig03-relative-2000.png)

Entering on 2000-03-24 changes the verdict. The SMA200 rotation lost 70% relative to SPY within two years and only
crossed back above 1 for good in April 2023; it was above SPY on 27% of days. The vote-of-2 rotation needed nine
years to get back above 1 (November 2009) and stayed above from November 2012.
The 1986 curve was ahead in 2000 only because of the 1990s it had already banked.

## Results: the telltale

| Strategy | Horizon (y) | Windows | Independent | P(ratio > 1) | Median ratio | p10 ratio | Excess / yr (median) | Mean when behind |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| QLD/ZROZ SMA200 | 1 | 9802 | 39.9 | 56.4% | 1.05 | 0.77 | 4.7% | 0.85 |
| QLD/ZROZ SMA200 | 3 | 9298 | 13.3 | 74.4% | 1.20 | 0.83 | 6.2% | 0.84 |
| QLD/ZROZ SMA200 | 5 | 8794 | 8.0 | 83.2% | 1.32 | 0.94 | 5.7% | 0.89 |
| QLD/ZROZ SMA200 | 10 | 7534 | 4.0 | 98.3% | 1.98 | 1.23 | 7.1% | 0.94 |
| QLD/ZROZ SMA200 | 15 | 6274 | 2.7 | 99.6% | 2.78 | 1.70 | 7.1% | 0.93 |
| QLD/ZROZ SMA200 | 20 | 5014 | 2.0 | 99.6% | 3.90 | 2.51 | 7.0% | 0.89 |
| QLD/ZROZ SMA200 | 30 | 2494 | 1.3 | 100.0% | 8.92 | 6.43 | 7.6% | — |
| QLD/ZROZ vote 2 | 1 | 9802 | 39.9 | 70.0% | 1.11 | 0.86 | 10.7% | 0.87 |
| QLD/ZROZ vote 2 | 3 | 9298 | 13.3 | 83.8% | 1.38 | 0.94 | 11.2% | 0.85 |
| QLD/ZROZ vote 2 | 5 | 8794 | 8.0 | 91.9% | 1.77 | 1.03 | 12.1% | 0.85 |
| QLD/ZROZ vote 2 | 10 | 7534 | 4.0 | 100.0% | 3.14 | 1.93 | 12.1% | — |
| QLD/ZROZ vote 2 | 15 | 6274 | 2.7 | 100.0% | 5.50 | 2.81 | 12.0% | — |
| QLD/ZROZ vote 2 | 20 | 5014 | 2.0 | 100.0% | 10.97 | 5.18 | 12.7% | — |
| QLD/ZROZ vote 2 | 30 | 2494 | 1.3 | 100.0% | 32.38 | 23.82 | 12.3% | — |
| HFEA 55/45 | 1 | 9802 | 39.9 | 59.3% | 1.04 | 0.84 | 3.8% | 0.88 |
| HFEA 55/45 | 3 | 9298 | 13.3 | 69.0% | 1.17 | 0.74 | 5.2% | 0.78 |
| HFEA 55/45 | 5 | 8794 | 8.0 | 73.7% | 1.34 | 0.81 | 6.0% | 0.78 |
| HFEA 55/45 | 10 | 7534 | 4.0 | 87.4% | 1.78 | 0.94 | 5.9% | 0.86 |
| HFEA 55/45 | 15 | 6274 | 2.7 | 99.9% | 2.34 | 1.54 | 5.8% | 0.98 |
| HFEA 55/45 | 20 | 5014 | 2.0 | 100.0% | 3.21 | 2.01 | 6.0% | — |
| HFEA 55/45 | 30 | 2494 | 1.3 | 100.0% | 6.31 | 3.41 | 6.3% | — |

![P(strategy ends ahead of SPY) by holding period](assets/fig04-telltale.png)

The telltale answers the question an investor actually faces: *if I start now and hold N years, how often do I end
ahead of SPY, and by how much?* At one year the answer is barely better than a coin for SMA200 (56%); it reaches 98%
at 10 years and the median ratio grows about 7% a year. The vote-of-2 rotation is the strongest at every horizon.
The HFEA basket is the weakest at 3–10 years (69–87%), then catches up.

## Results: crises

| Strategy | Crisis | Trough | Drawdown | Ratio at trough (from 1986) | Days above SPY inside | Ratio at crisis end (from crisis start) |
|---|---|---|---:|---:|---:|---:|
| QLD/ZROZ SMA200 | 1987 crash | 1987-10-19 | -27.4% | 2.06 | 62.5% | 1.48 |
| QLD/ZROZ SMA200 | 2000-02 dot-com | 2002-04-01 | -77.9% | 4.96 | 0.2% | 0.57 |
| QLD/ZROZ SMA200 | 2007-09 GFC | 2008-08-29 | -56.9% | 7.64 | 35.4% | 1.84 |
| QLD/ZROZ SMA200 | 2020 COVID | 2020-03-19 | -50.9% | 13.79 | 0.0% | 0.87 |
| QLD/ZROZ SMA200 | 2022 rates | 2022-10-10 | -57.2% | 16.65 | 0.0% | 0.59 |
| QLD/ZROZ vote 2 | 1987 crash | 1987-10-19 | -49.2% | 0.96 | 33.3% | 1.03 |
| QLD/ZROZ vote 2 | 2000-02 dot-com | 2002-04-09 | -82.5% | 3.21 | 0.2% | 0.41 |
| QLD/ZROZ vote 2 | 2007-09 GFC | 2008-03-10 | -64.3% | 5.15 | 55.1% | 1.95 |
| QLD/ZROZ vote 2 | 2020 COVID | 2020-03-19 | -48.4% | 42.27 | 0.0% | 0.91 |
| QLD/ZROZ vote 2 | 2022 rates | 2022-10-12 | -53.1% | 50.23 | 0.0% | 0.63 |
| HFEA 55/45 | 1987 crash | 1987-10-19 | -56.0% | 0.89 | 0.0% | 0.83 |
| HFEA 55/45 | 2000-02 dot-com | 2002-07-23 | -63.4% | 1.72 | 1.4% | 0.79 |
| HFEA 55/45 | 2007-09 GFC | 2009-03-09 | -65.4% | 1.94 | 22.2% | 0.78 |
| HFEA 55/45 | 2020 COVID | 2020-03-18 | -44.2% | 9.05 | 79.2% | 1.14 |
| HFEA 55/45 | 2022 rates | 2022-10-12 | -67.2% | 6.45 | 0.0% | 0.45 |

The post's table measured the ratio at each trough from 1986, which grows with every year banked before the crisis.
Measured from the start of each crisis, the rotations were behind SPY at the end of the dot-com bust (0.41–0.57),
COVID and 2022, and ahead after 1987 and the GFC.

![Drawdown, absolute and relative](assets/fig05-drawdowns.png)

The relative drawdown (fall of the strategy ÷ SPY ratio from its peak) of the SMA200 rotation reached −73% after
2000 and −54% in 2022: the leveraged strategy does not just fall further in absolute terms, it also falls behind the
benchmark by a comparable amount, for years.

## Robustness

| Strategy | Variant | CAGR | Sharpe | Days above SPY | P(>1) 10y | P(>1) 20y | Excess 10y | Excess 20y |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| QLD/ZROZ SMA200 | base | 20.2% | 0.67 | 100.0% | 98.3% | 99.6% | 7.1% | 7.0% |
| QLD/ZROZ SMA200 | no_cost | 21.0% | 0.69 | 100.0% | 99.5% | 99.9% | 7.8% | 7.9% |
| QLD/ZROZ SMA200 | cost_2x | 19.4% | 0.65 | 100.0% | 96.5% | 99.4% | 6.4% | 6.2% |
| QLD/ZROZ SMA200 | cost_3x | 18.7% | 0.63 | 100.0% | 91.8% | 99.1% | 5.8% | 5.5% |
| QLD/ZROZ SMA200 | d_plus_1 | 19.7% | 0.66 | 98.1% | 96.2% | 100.0% | 6.6% | 9.9% |
| QLD/ZROZ vote 2 | base | 23.8% | 0.72 | 99.7% | 100.0% | 100.0% | 12.1% | 12.7% |
| QLD/ZROZ vote 2 | no_cost | 24.8% | 0.74 | 99.8% | 100.0% | 100.0% | 13.1% | 13.9% |
| QLD/ZROZ vote 2 | cost_2x | 22.8% | 0.71 | 99.7% | 99.8% | 100.0% | 11.2% | 11.6% |
| QLD/ZROZ vote 2 | cost_3x | 21.8% | 0.69 | 99.6% | 99.4% | 100.0% | 10.3% | 10.5% |
| QLD/ZROZ vote 2 | d_plus_1 | 23.2% | 0.71 | 94.8% | 100.0% | 100.0% | 13.3% | 13.1% |
| HFEA 55/45 | base | 16.1% | 0.63 | 99.0% | 87.4% | 100.0% | 5.9% | 6.0% |
| HFEA 55/45 | no_cost | 16.1% | 0.63 | 99.0% | 87.5% | 100.0% | 6.0% | 6.0% |
| HFEA 55/45 | cost_2x | 16.0% | 0.63 | 99.0% | 87.3% | 100.0% | 5.9% | 6.0% |
| HFEA 55/45 | cost_3x | 16.0% | 0.63 | 99.0% | 87.2% | 100.0% | 5.9% | 5.9% |
| HFEA 55/45 | d_plus_1 | 16.0% | 0.63 | 98.8% | 87.4% | 100.0% | 5.9% | 6.0% |

Costs at 2× and 3× (10 and 15 bps a side) and executing one session later (D+1) move the end ratios and the
excess, and change one verdict: with D+1 the vote-of-2 rotation is above SPY on 94.8% of days, just under the post's
95% bar. Every variant keeps the telltale bar. The rotations switch 7–8 times a year and the HFEA basket rebalances
four times, so costs are small.

| Strategy | pbo | dsr | walk_forward | bootstrap | cost_stress | oos_block | forward_stress | Required 5 | Post bar | Telltale bar |
|---|---|---|---|---|---|---|---|---|---|---|
| QLD/ZROZ SMA200 | fail | pass | pass | pass | pass | fail | fail | fail | pass | pass |
| QLD/ZROZ vote 2 | fail | pass | pass | pass | pass | fail | fail | fail | pass | pass |
| HFEA 55/45 | fail | pass | pass | pass | pass | fail | fail | fail | pass | pass |

- **DSR** passes for all three at the family's n = 3 (p ≤ 0.001): with a 40-year history and no search, the
  Sharpe ratios are not luck.
- **Walk-forward, bootstrap and cost stress** pass.
- **PBO** fails (0.66) for all three. CSCV asks whether the in-sample best of the configurations tried stays best
  out of sample; three unrelated strategies are not a search, so this is a diagnostic here, not evidence of
  overfitting (the gate warns below four configurations).
- **Monitoring** (last 12 and 3 months) fails for all three: from 2026-08-27 to 2026-11-27 QQQ fell 10% and QLD
  22% while both rotations were still in QLD, and HFEA lost 12%. These gates are retirement triggers, not part of the
  verdict.

## What changed vs the original post

| Strategy | Metric | Post #53 | No cost, to the post's date | Now (base) |
|---|---|---|---|---|
| QLD/ZROZ SMA200 | Sharpe | 0.752 | 0.707 | 0.669 |
| QLD/ZROZ SMA200 | Max DD | -75% | -78% | -79% |
| QLD/ZROZ SMA200 | Days above SPY | 99.83% | 100.00% | 100.00% |
| QLD/ZROZ SMA200 | Min ratio (post-warmup) | — | 1.42 | 1.42 |
| QLD/ZROZ SMA200 | End ratio | 60.5 | 36.2 | 22.7 |
| QLD/ZROZ vote 2 | Sharpe | 0.853 | 0.765 | 0.725 |
| QLD/ZROZ vote 2 | Max DD | -75% | -84% | -85% |
| QLD/ZROZ vote 2 | Days above SPY | 100.00% | 99.79% | 99.71% |
| QLD/ZROZ vote 2 | Min ratio (post-warmup) | 1.44 | 0.86 | 0.85 |
| QLD/ZROZ vote 2 | End ratio | 256.0 | 127.9 | 75.3 |
| HFEA 55/45 | Sharpe | 0.653 | 0.649 | 0.633 |
| HFEA 55/45 | Max DD | — | -71% | -71% |
| HFEA 55/45 | Days above SPY | 59.00% | 99.03% | 99.04% |
| HFEA 55/45 | Min ratio (post-warmup) | 0.38 | 0.89 | 0.89 |
| HFEA 55/45 | End ratio | 4.5 | 6.1 | 5.4 |

- **End ratios are a third to a half of the post's.** The middle column removes costs and the six months since the
  post (the late-2026 fall): that recovers 22.7 → 36.2 for SMA200 and 75 → 128 for the vote. The rest of the gap
  (36 vs 60.5, 128 vs 256) comes from the series and conventions: the post used the reference site's simulated funds,
  this study the market store's, and the post's warmup and start dates are not recorded.
- **The vote-of-2 rotation dips below SPY** once: its minimum, 0.85, falls on the first session after the one-year
  warmup (1986-12-31), so the post's 1.44 must have used a longer warmup. Its drawdown is −85%, not −75%. The post did
  not record its vote conventions (moving-average type, volatility estimator, warmup), so this is the closest
  faithful reading of the text, not a byte-level reproduction.
- **The HFEA counter-example does not reproduce.** The post's 59% of days above SPY and 0.38 minimum came from the
  best of 11 gated "T2" variants, whose rules were not published; plain UPRO 55% / TMF 45% rebalanced quarterly
  stays above SPY on 99% of days from 1986. Its weakness shows instead in the telltale (69% at 3 years) and in 2022
  (0.45× SPY from the start of that crisis).
- **The start-date objection is right**, and the telltale now answers it by construction.
- **Taxes**, asked about in the comments, are left for the LETF rotation studies that follow (the rotation hunt and QLD/TQQQ rotation).

## Conclusion / what I'd run

H1 is supported in its main part: entering at the 2000 peak, the SMA200 rotation spent 73% of days below SPY and the
vote-of-2 rotation 39%. Its second part holds only for SMA200 (10-year telltale 98.3% < 100% of days above from
1986); for the vote-of-2 rotation the 10-year telltale is 100%. H2 is refuted: plain HFEA passes both bars.

The lesson is about the lens. A relative curve from one start date is an anecdote; the telltale is the distribution
of that anecdote over every start date. Every later study reports `telltale` at the horizons it cares about, with
the number of independent periods beside each probability, and keeps absolute drawdown as a column, not a filter.

## Caveats

- Most of the history is simulated: QLD before 2006, ZROZ before 2009, UPRO and TMF before 2009 come from their
  indexes with modelled financing and fees.
- At 15 years and more the telltale holds fewer than three independent periods; its 100% are a handful of
  observations, not certainty.
- Close-to-close execution with a single cost rate; no taxes, no cash interest.
- PBO is not meaningful with three strategies; the gate result is reported as computed.
- The trial ledger starts with this study: the vote-of-2 rule came from a large search in an earlier, unported
  repository, so its DSR at n = 3 is optimistic.
- No fund due diligence (Rule 6): the study recommends no product; QLD, ZROZ, UPRO and TMF appear only as
  historical examples.

## Reproduce

```bash
uv run python studies/foundation/002-relative-equity-vs-benchmark/src/run.py
uv run pytest -p no:cacheprovider studies/foundation/002-relative-equity-vs-benchmark/tests
```

## References

- Post #53, "Are drawdowns even the right metric for LETF strategies? A case for 'relative equity vs benchmark'",
  r/LETFs, 2026-05-06.
- M. Gayed, *Leverage for the Long Run* (2016): the SMA200 rotation and the 40% volatility cap.
- D. Bailey and M. Lopez de Prado, "The Deflated Sharpe Ratio" (2014); M. Lopez de Prado, *Advances in Financial
  Machine Learning* (2018), ch. 11 (CSCV/PBO).
- `oq_tools.core.relative`, `oq_tools.validation` (this repository).
