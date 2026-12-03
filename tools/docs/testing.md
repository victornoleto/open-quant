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

`mutmut` 3 on the six engines, December 2026. Every survivor became a test (hand-computed values or invariants, never
a regenerated snapshot) or is classified below; the per-mutant list is kept out of the repository.

| module | generated | killed | equivalent | dead code |
|---|---:|---:|---:|---:|
| `withdrawal_policies` | 199 | 186 | 12 | 1 (`_reviews`, removal pending) |
| `efficient_frontier` | 1,079 | 1,026 | 53 | 0 |
| `montecarlo` | 2,225 | 2,151 | 60 | 14 (removed) |
| `tactical` | 2,123 | 2,048 | 74 | 1 (removed) |
| `lifecycle` | 3,315 | 3,189 | 106 | 20 (removal pending) |
| `backtest` | 4,035 | 3,850 | 185 | 2 (removed, outside the counts) |

The equivalent mutants fall into a few classes:

- **defaults read the same way**: a default replaced by `None`, an empty value or an unknown key that the code
  treats identically (no offset, no band, current weights, the monthly fallback);
- **dtype dropped**: `dtype=None`, `astype(None)` or a missing `dtype=float` where the result is float64 anyway;
- **exact float boundaries**: `<` against `<=` where the two sides differ only at an exact float equality;
- **warnings only**: `np.errstate` and `warnings` arguments;
- **unread values**: base-day rows, keys of an internal dict that nothing reads, outputs read only by another tool
  whose stored cases do not distinguish them (stated per mutant);
- **algebraic identities**: a positive constant factor or shift that cancels (ratios, drawdowns, correlation, the root
  of an NPV), an affine map of a search objective, `rng.integers(h)` against `rng.integers(0, h)`;
- **empty or degenerate input**: a guarded empty case that yields NaN or the same empty list either way;
- **masked results**: `np.divide(..., where=...)` without `out` (uninitialised memory) or a branch of `np.where` that
  is discarded, only where the holdings are zero;
- **equivalent with today's data**: the market database makes the two sides equal (the 10-year and 2-year yields
  start on the same day; the database ends on the anchor day of the tactical price scale). A data change can make
  them killable.

### Running it

Manual only, never in pre-commit: a whole module takes hours. One module per run, from the repository root:

```sh
uv run python tools/scripts/mutate.py <module> [--max-children N] [mutant names...]
uv run python tools/scripts/mutate.py --coverage <module>   # line coverage of the module by its selection
```

`mutate.py` holds the selection of each module (`SELECTIONS`: its source file, the test files and the stored cases
that reach it), writes `tools/setup.cfg`, runs workers under `nice -n 10` with forkserver (DuckDB connections are not
fork-safe), one BLAS thread and a 512 MB DuckDB cache each. Results stay in `tools/mutants/` (untracked); a rerun
resumes the unchecked mutants. With 30 GB of RAM, more than 6 workers on `backtest` runs out of memory.

When to run it again: after rewriting an engine, on that module only, and preferably only on the mutants of the
functions that changed (pass their names). It takes minutes that way.
