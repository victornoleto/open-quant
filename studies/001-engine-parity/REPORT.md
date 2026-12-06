---
title: "Can the backtest engine be trusted? Parity with a reference site and a cross-check against bt and vectorbt"
slug: 001-engine-parity
date: 2026-12-06
status: published
language: en
series: foundation
asset_class: [us-etf]
topics: [validation, infrastructure, backtesting]
related: [000-market-storage-benchmark]
---

# Can the backtest engine be trusted?

**TL;DR**

- Every later study runs on `oq_tools`, this repository's backtest library. Before trusting 40 studies to it, I checked it two ways: against a commercial backtesting site it was built to match, and against two open-source libraries that share none of its code.
- **Open libraries:** a 60/40 portfolio, a 3-asset band-rebalanced portfolio and an SMA200 timing rule, 2004–2026, give the **same daily curve** in `oq_tools`, `bt` and `vectorbt`: the largest gap on any day is **7e-12**, which is the rounding of chart values to cents. `quantstats` computes the same CAGR and max drawdown to the last digit.
- **Reference site:** 41 tools, 253 stored requests, 43.8 million numeric fields compared. The median tool's 99th-percentile relative error is 9e-08; 28 of 41 tools stay under 1e-6 at the 99th percentile, and the rest are explained (fields the site rounds, a factor-data vintage, a tie in a median scenario). The 34 tests the suite rejects all fail on **wording**, never on a number: error messages and notes were rewritten so that no prose is copied from the site.
- The previous engine (April 2026) failed this same kind of check against every library, and nobody found out why before the harness was deleted. This time the check is part of the study and reruns with one command.

![The three portfolios in the three engines](assets/fig01-crosslib-curves.png)

## Why

Every number in the studies that follow (CAGR, drawdown, Sharpe, the date a signal fired) comes out of `oq_tools`. If the engine is subtly wrong, every conclusion inherits the error and no amount of robustness testing will reveal it, because the robustness tests run on the same engine.

There are two independent ways to catch an engine bug: compare against an implementation you trust, or compare against implementations that share nothing with yours. This study does both.

## Data & method

**Parity with the reference site.** `oq_tools` started as a local reimplementation of a commercial backtesting site. A private test suite stores the site's responses for 253 requests across 41 tools and compares every field of the local result against them. The site's terms forbid redistributing its results, so the stored responses stay private; this report publishes only aggregates per tool (how many cases and numeric fields were compared, and the distribution of the relative error). The aggregation is a pytest hook that wraps the suite's comparator; `src/parity.py` refuses any summary that carries more than those aggregates.

**Cross-library check.** Three portfolios on total-return series of SPY, IEF and GLD from the market database (`oq_data.store`), from 2004-11-18 (first common session) to the last close, with zero costs:

| Case | Rule | oq_tools engine |
|---|---|---|
| `static_6040` | SPY 60 / IEF 40, rebalanced on the last session of each month | `core.backtest` |
| `band_3asset` | SPY 50 / IEF 30 / GLD 20, full rebalance when any weight drifts more than 5 p.p. | `core.backtest` |
| `sma200` | SPY when SPY closes above its 200-day average, IEF otherwise | `tactical` |

The libraries are set up to follow `oq_tools`' conventions, read from its source: trades happen at the close of the decision day and earn from the next session, and the band is checked at every close. `bt` runs with fractional shares and no commission; it has no band rule, so a 10-line custom algo provides one. `vectorbt` runs target-percent orders at the close; it has no band rule either, so for `band_3asset` it replays the rebalance dates `bt` chose (it checks the accounting of the same trades, not the trigger). Each curve is compared on common dates after renormalizing to 1. `quantstats` then recomputes CAGR, Sharpe and max drawdown on the `oq_tools` curve.

## Cross-library results

| Case | Library | Days | Max curve gap | Return corr. | Δ CAGR | Δ MaxDD |
|---|---|---:|---:|---:|---:|---:|
| static_6040 | bt | 5541 | 5.7e-12 | 1.000000000000 | -1.0e-14 | -2.7e-12 |
| static_6040 | vectorbt | 5541 | 5.7e-12 | 1.000000000000 | -1.0e-14 | -2.7e-12 |
| band_3asset | bt | 5541 | 5.0e-12 | 1.000000000000 | -2.1e-14 | -2.7e-12 |
| band_3asset | vectorbt | 5541 | 5.0e-12 | 1.000000000000 | -2.2e-14 | -2.7e-12 |
| sma200 | bt | 5342 | 6.9e-12 | 1.000000000000 | -5.7e-14 | 1.5e-13 |
| sma200 | vectorbt | 5342 | 6.9e-12 | 1.000000000000 | -5.7e-14 | 1.5e-13 |

![Daily gap between oq_tools and bt](assets/fig02-crosslib-gap.png)

The gap is not drift: it **shrinks** over time. `oq_tools` reports chart values rounded to cents, and on a 1e9 starting value a cent is 1e-11 of the portfolio; as the portfolio grows, the same cent becomes a smaller fraction. With the default 10,000 starting value, the same rounding showed up as a 5e-7 gap, which is how it was found.

**Statistics against quantstats** (risk-free rate 0, on the `oq_tools` curve):

| Case | Metric | oq_tools | quantstats | Difference |
|---|---|---:|---:|---:|
| static_6040 | cagr | 7.868680 | 7.868680 | 0.0e+00 |
| static_6040 | sharpe | 0.766492 | 0.766423 | 6.9e-05 |
| static_6040 | max_drawdown | -32.599874 | -32.599874 | 0.0e+00 |
| band_3asset | cagr | 8.848573 | 8.848573 | 2.3e-14 |
| band_3asset | sharpe | 0.887913 | 0.887833 | 8.0e-05 |
| band_3asset | max_drawdown | -27.264026 | -27.264026 | 0.0e+00 |
| sma200 | cagr | 8.794878 | 8.794878 | 0.0e+00 |
| sma200 | sharpe | 0.747874 | 0.747806 | 6.8e-05 |
| sma200 | max_drawdown | -25.563800 | -25.563800 | 0.0e+00 |

CAGR and max drawdown match once the year convention is aligned: `quantstats` counts years as the number of returns divided by 252, `oq_tools` as calendar days divided by 365.25; left unaligned, that alone moves the CAGR by 0.015 percentage points. The Sharpe ratio differs by about 9e-5 in relative terms, which is exactly √(n / (n − 1)) for n ≈ 5,500 days: `quantstats` uses the sample standard deviation, `oq_tools` the population one.

## Parity with the reference site

| Tool | cases | numeric_fields | outside_tolerance | failed_tests | p99 rel. error | Max rel. error |
|---|---:|---:|---:|---:|---:|---:|
| analyze | 2 | 6388081 | 147024 | 0 | 5.4e-05 | 1.0e+00 |
| backtest | 33 | 20884065 | 154592 | 0 | 2.0e-04 | 1.5e+00 |
| backtest_optimizer | 5 | 100 | 0 | 0 | 6.7e-07 | 8.8e-07 |
| calculators | 7 | 93153 | 0 | 2 | 0.0e+00 | 1.2e-13 |
| chart | 5 | 18849 | 0 | 0 | 2.0e-12 | 2.3e-12 |
| dividend_analyzer | 5 | 127703 | 19 | 0 | 1.5e-05 | 2.3e-01 |
| dual_signal | 4 | 294639 | 0 | 0 | 7.8e-06 | 1.0e-02 |
| dynamic_allocation_goal | 3 | 141634 | 0 | 0 | 2.2e-07 | 3.8e-05 |
| dynamic_withdrawal | 5 | 376617 | 0 | 0 | 2.4e-08 | 1.0e+00 |
| efficient_frontier | 7 | 6386 | 0 | 0 | 2.1e-06 | 1.2e-03 |
| factor_regression | 3 | 6615 | 0 | 0 | 4.9e-02 | 1.2e+00 |
| grid_search | 1 | 58 | 0 | 0 | 1.7e-07 | 1.7e-07 |
| interactive_frontier | 16 | 6388 | 3 | 5 | 3.0e-08 | 6.9e-06 |
| letf_analysis | 4 | 352304 | 39 | 1 | 4.8e-07 | 1.0e+00 |
| letf_calculator | 4 | 128521 | 16 | 2 | 2.0e-16 | 2.1e-14 |
| letf_slippage | 8 | 92435 | 1907 | 4 | 1.0e-03 | 1.4e+00 |
| lifecycle | 2 | 443281 | 20314 | 0 | 3.1e-01 | 4.6e-01 |
| lumpsum_dca | 6 | 330695 | 241 | 0 | 8.6e-08 | 5.5e-04 |
| mc_optimizer | 3 | 13632 | 0 | 0 | 3.5e-15 | 1.0e+00 |
| montecarlo | 9 | 4307303 | 0 | 0 | 2.2e-08 | 1.0e+00 |
| multi_tree | 5 | 453 | 0 | 0 | 5.5e-08 | 8.0e-07 |
| nine_sig | 8 | 978248 | 284 | 0 | 2.2e-08 | 1.0e+00 |
| optimizer | 7 | 723 | 0 | 0 | 4.1e-15 | 1.0e+00 |
| pca | 3 | 75 | 0 | 0 | 1.2e-07 | 1.3e-07 |
| portfolio_comparison | 3 | 685143 | 0 | 0 | 1.1e-03 | 1.0e+00 |
| rebalancing_sensitivity | 4 | 28852 | 0 | 0 | 4.7e-08 | 5.5e-08 |
| research_charts | 12 | 2623 | 42 | 12 | 9.0e-06 | 1.0e-04 |
| sequence_risk | 5 | 119859 | 0 | 0 | 0.0e+00 | 2.4e-06 |
| signal | 7 | 58304 | 0 | 0 | 1.5e-08 | 2.3e-04 |
| sp500_fair_value | 5 | 4159 | 1 | 3 | 0.0e+00 | 0.0e+00 |
| sp500_price_target | 5 | 2217 | 0 | 2 | 0.0e+00 | 0.0e+00 |
| swr_calculator | 13 | 1113200 | 0 | 0 | 1.9e-08 | 6.1e-04 |
| tactical | 19 | 5458480 | 4853 | 0 | 4.2e-07 | 1.0e+00 |
| tactical_dca | 2 | 59924 | 0 | 0 | 5.7e-10 | 2.7e-09 |
| tactical_what_if | 2 | 4820 | 0 | 0 | 1.5e-08 | 7.4e-06 |
| total_real_returns | 2 | 431976 | 6 | 0 | 1.1e-06 | 1.0e+00 |
| treasury_yields | 3 | 434132 | 0 | 0 | 2.3e-04 | 2.0e-03 |
| turnover_tax | 5 | 220862 | 0 | 0 | 2.2e-06 | 1.0e+00 |
| tvm | 2 | 4876 | 0 | 0 | 2.1e-14 | 2.3e-14 |
| value_investing | 5 | 5282 | 9 | 3 | 0.0e+00 | 5.6e-16 |
| walk_forward | 4 | 171845 | 4 | 0 | 2.0e-07 | 1.0e+00 |

How to read it:

- **Numeric fields** counts every number compared, list positions included: one backtest response carries tens of thousands (daily curves, rolling windows, drawdown episodes).
- **Relative error** is |a − b| / max(|a|, |b|). The **p99** is what the typical field looks like. The **max** is dominated by numbers the site rounds before sending: a value the site shows as 0.00 against a local 0.004 counts as a relative error of 1.
- **Outside tolerance** counts fields that miss the comparator's tolerance *before* the documented exceptions each test applies afterwards (fields the site rounds to 2 or 3 decimals, values it blanks without a reproducible pattern). **Failed tests** is what the suite actually rejects; see Caveats for each one.

## What the old cross-library check taught

In April 2026 the previous engine (a custom one in another repository) went through the same kind of test: a leveraged-ETF strategy and its three legs reproduced in `vectorbt`, `bt`, `backtrader` and `quantstats`. **Every library refuted the engine's numbers**, on every variant. The verdict was "blocked, investigate"; the investigation never happened, and the harness was deleted in October. The strategy is dead and the engine was replaced, but the cause was never found.

Three things changed:

1. **The check lives with the study.** `src/crosslib.py` and `tests/` rerun with one command, and the committed results are tested against limits declared in `meta.yaml` before writing a single conclusion.
2. **Conventions are written down before comparing.** Every gap here was explained before it was accepted: the 5e-7 curve gap (cents), the 0.015 p.p. CAGR gap (year count), the 9e-5 Sharpe gap (degrees of freedom). An unexplained gap would have stopped the study.
3. **Two oracles, not one.** Parity with the reference site catches wrong features; the open libraries catch an error both implementations could share.

## Robustness

- **The two libraries agree with each other** to 1e-14 on every case, so the comparison is not checking `oq_tools` against one library's quirks.
- **The rebalancing path matters, not just the end value:** the band case rebalances on dates the engine itself chooses, and `bt` chose the same ones (a different date would leave a gap far above 1e-9 from that day on).
- **Parity covers 43.8 million numeric fields**, including stress paths (cash flows, withdrawals, leverage modifiers, taxes) that the cross-library cases do not touch.

## Conclusion / what I'd run

`oq_tools` is trusted as the engine for every later study: its accounting matches two independent libraries to numerical precision, and its features match the reference site within the suite's tolerances. The cross-library cases stay as a regression check: rerun them after any change to `core.backtest`, `core.sim` or `tactical`.

## Caveats

- **Failed tests are wording only.** `calculators` (2), `interactive_frontier` (5), `letf_analysis` (1), `letf_calculator` (2), `letf_slippage` (4), `research_charts` (12), `sp500_fair_value` (3), `sp500_price_target` (2), `value_investing` (3): every one compares a message or a note that was reworded on purpose, so the code carries no text from the site. The numbers in those responses are still compared and counted in the table.
- **`lifecycle`** has a p99 of 0.31 because one row of its 50-scenario report is the median scenario, and the median falls exactly between two ranks: a difference of 3e-8 in the final values picks the neighbor rank, so the whole row (thousands of fields) comes from the other scenario. The test checks that the local row is that neighbor.
- **`factor_regression`**: the Fama-French factors the site uses are an older vintage of the files; SMB and HML differ by up to ~0.1 points a month, and the test allows that.
- **Rounded fields:** the site rounds many outputs to 2 or 3 decimals before sending them, so the max relative error of most large tools is 1 (a 0.004 shown as 0.00). The p99 is the column to read.
- **Not covered by the cross-library cases:** leveraged synthetic tickers, cash flows, taxes and costs. They are covered by the reference-site parity only.
- **Library conventions were matched to `oq_tools`**, not the other way around. A study that needs a different execution convention (next open, for example) needs its own check.

## Reproduce

```bash
uv run --with bt --with vectorbt --with quantstats python studies/001-engine-parity/src/run.py   # cross-library, figures, tables
uv run pytest studies/001-engine-parity/tests
```

The parity summary needs the private suite and its stored responses, which are not in the repository: `PARITY_SUMMARY=<file> uv run --with httpx --with pyyaml pytest tools/private/tests`, then `uv run python studies/001-engine-parity/src/parity.py <file>`.

## References

- bt: flexible backtesting for Python — https://pmorissette.github.io/bt/
- vectorbt — https://vectorbt.dev/
- QuantStats: portfolio analytics for quants — https://github.com/ranaroussi/quantstats
