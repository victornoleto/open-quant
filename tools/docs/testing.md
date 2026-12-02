# Testing

How the calculation is checked, what each gate guarantees and what is still open.

## Gates

| Gate | Command | Guarantees |
| --- | --- | --- |
| Suite | `uv run pytest -q` | every test passes (~6 min) |
| Coverage | `uv run pytest -q --cov` | 100% of lines and branches of `oq_tools` (`fail_under` in the root `pyproject.toml`) |
| Pre-commit | `.githooks/pre-commit` (`git config core.hooksPath .githooks`) | both of the above before each commit |

The threshold lives in `[tool.coverage.report]`, not in `addopts`: a partial run (`pytest tools/tests/test_x.py`) is not
measured and does not fail for coverage; any run with `--cov` is.

## Layers

1. **Snapshots** (`tools/tests/test_snapshots.py`): 319 stored requests (`tools/tests/requests/<tool>/<case>.json`) and direct
   function calls (`tools/tests/requests/calls/<module>.json`) are replayed, and a digest of each result is compared with
   `tools/tests/snapshots/`. The digest keeps, for every field, the values themselves (up to 5) or their count, sum, sum of
   absolute values, minimum and maximum; text goes into a hash. A change above 1e-9 of any field fails the test.
2. **Invariants** (`tools/tests/test_invariants.py`, hypothesis, derandomized): properties that hold for any input, with no
   stored output involved. See below.
3. **Invalid inputs** (`tools/tests/test_invalid_inputs.py`, `tools/tests/test_input_errors*.py`): a malformed request raises a
   clear error, never a number.
4. **Units and edges** (`tools/tests/test_<tool>.py`, `test_backtest_edges.py`, `test_engine_guards.py`): rules
   checked against hand-computed values, empty samples, single-session windows, iteration limits.

A snapshot proves that a result did not change, not that it is right: the invariants and the unit checks carry the
correctness. After an intended change of behaviour, regenerate and review the diff:

```sh
uv run python tools/tests/test_snapshots.py [case-prefix]
git diff tools/tests/snapshots
```

The suite needs a filled market database (`data/README.md`). The snapshots were taken with one particular set of
series: with different series they will not match, and have to be regenerated. Two local settings make them match:

- `data/db/priority.toml` (untracked) lists the private provider that holds those series first, so every read without
  `provider=` gets the same series the snapshots were taken with. With the public default order the snapshots of tickers
  held by several providers do not match.
- Cases whose request carries third-party data are read from `cases/` under `OQ_TOOLS_LOCAL` (default: the folder of
  the database, `data/db/`) and are skipped when absent; coverage then falls below 100%. The value investing texts
  (`value_investing_texts.json`) live in the same folder.

## Invariants

| Property | Test |
| --- | --- |
| A 100% portfolio is the asset itself (1e-12) | `test_a_single_asset_portfolio_is_the_asset` |
| Without cashflows the day's return lies between the worst and the best asset; weights add up to 1; value follows the TWR index | `test_rebalancing_never_creates_or_destroys_money` |
| Daily rebalancing earns the target-weighted return | `test_daily_rebalancing_earns_the_target_weighted_return` |
| The start value only scales the result | `test_start_value_only_scales_the_result` |
| A cashflow moves exactly its amount, in every allocation mode, and never sells short | `test_a_cashflow_moves_exactly_its_amount` |
| Drawdown in [−100, 0], volatility ≥ 0, allocation chart adds up to 100, percentile ladders ordered | `test_backtest_bounds_and_percentile_order` |
| Distribution summary: ordered percentiles, mean between min and max, CVaR ordered | `test_distribution_summary_is_consistent` |
| Glidepath weights stay between their anchors and add up to 1 | `test_glidepath_weights_stay_between_their_anchors` |
| Risk parity equalizes risk contributions | `test_risk_parity_equalizes_risk_contributions` |
| Same seed, same Monte Carlo result; another seed, another result | `test_monte_carlo_is_a_function_of_its_seed` |
| Backtester, Portfolio Comparison, Backtest Optimizer and Asset Analyzer agree on CAGR, drawdown, volatility, Sharpe, Sortino, Calmar and Ulcer | `test_tools_agree_on_the_metrics_they_share` |
| Leverage 1 is the ticker itself | `test_leverage_of_one_is_the_ticker_itself` |

## Invalid inputs

`oq_tools.core.validate` runs before every tool that takes a request body (`@checked`). Rules:

- `start_date` / `end_date`: `YYYY-MM-DD` or empty; start not after end;
- `allocation`: at least one asset, finite weights, adding up to 100%;
- `start_val`, `years`, `horizon_years`, `simulations`, `scenarios`, `scenario_count`, `rolling_window`: above zero
  (`start_val` 0 is accepted where the balance is built from contributions: Tactical DCA, Lifecycle);
- `tickers`, `portfolios`, `backtests`, `forwards`: not empty; per tool, `signals` (Signal, Multi-Tree) and `phases`
  (Lifecycle).

Beyond the request itself:

- unknown ticker: `oq_data.store.read` raises `ValueError("unknown ticker …")`;
- window without data: `backtest.sessions` raises when fewer than two sessions are common to all assets (one for the
  Tactical path, whose single session still holds a decision);
- a fixed tactical allocation whose weights do not add up to 100%, an allocation that names an undefined signal, a
  Monte Carlo optimizer ticker without assumptions: `ValueError`;
- an option the engine does not implement: `NotImplementedError` (`oq_tools.core.validate.reject_unsupported`), never ignored.

`tools/tests/test_invalid_inputs.py` applies 13 generic corruptions to the smallest stored request of each tool. Every case
raises `ValueError`/`NotImplementedError`, except those listed in `ACCEPTED` with the reason each is a valid request.

Known gaps (raw exception, not a silent number): a request missing a required key (`KeyError`), a wrong type in a
numeric field (`TypeError`), per-ticker lists of the wrong length in the optimizers (numpy broadcast error).

## Coverage exclusions

`# pragma: no cover` / `no branch`, each with its reason in the code:

- iteration caps of converging loops (`for _ in range(N)` whose exit is always the `break`): `backtest_optimizer`,
  `factor_regression` (3), `optimizer`, `tactical_optimize`, `interactive_frontier` (7), `calculators` (2);
- defensive guards of the parametric frontier solver (`interactive_frontier`, 10): non-convergence
  and degenerate bisection branches that 1,500 fuzzed cases never reached;
- `backtest_optimizer`: rounding guard after the weight ceilings were checked on entry.

## Mutation testing

Not run yet: it takes hours of CPU and needs an explicit go-ahead. Plan: `mutmut` on `backtest`, `montecarlo`,
`lifecycle`, `withdrawal_policies`, `tactical` and `efficient_frontier`, one module at a time, each mutant running only
that module's test file with `-x`. Survivors become tests or are listed here as equivalent mutants.
