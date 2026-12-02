# open-quant-tools

Portfolio analysis in plain Python: every tool is a function that takes a request (a `dict`) and returns the numbers
(a `dict`). No server, no account. You bring the market data.

```python
from open_quant_tools.features import backtest

result = backtest.run({
    "start_date": "2010-01-01", "end_date": "2020-12-31", "start_val": 10000,
    "backtests": [{"name": "60/40", "allocation": {"SPY": 60, "TLT": 40}, "rebalance_freq": "Yearly"}],
})
print(result["stats"][0]["cagr"])
```

## Tools

One module per tool in `src/open_quant_tools/features/`, each with a `run(body)`:

- **Backtesting**: `backtest`, `portfolio_comparison`, `analyze`, `dividend_analyzer`, `rebalancing_sensitivity`,
  `lumpsum_dca`, `total_real_returns`, `turnover_tax`
- **Tactical allocation**: `tactical`, `tactical_dca`, `tactical_what_if`, `grid_search`, `signal`, `dual_signal`,
  `multi_tree`, `nine_sig`
- **Optimization**: `optimizer`, `backtest_optimizer`, `efficient_frontier`, `interactive_frontier`, `mc_optimizer`,
  `walk_forward`
- **Simulation and retirement**: `montecarlo`, `lifecycle`, `sequence_risk`, `swr_calculator`, `dynamic_withdrawal`,
  `dynamic_allocation_goal`, `retirement_savings`
- **Leveraged funds**: `letf_analysis`, `letf_slippage`, `letf_calculator`
- **Research**: `factor_regression`, `pca`, `research_charts`, `treasury_yields`, `chart`, `value_investing`,
  `sp500_fair_value`, `sp500_market`
- **Calculators**: `calculators`, `tvm`, `bond_etf`, `fund_portfolio`, `investment_fee`

A malformed request raises `ValueError`; an option a tool does not implement raises `NotImplementedError`. Neither
returns a number.

## Setup

```sh
uv sync
git config core.hooksPath .githooks   # optional: the suite before each commit
```

Market data lives in one SQLite file, `data/market.sqlite` (not shipped). [docs/data.md](docs/data.md) has the schema
and how to fill it. `OPEN_QUANT_TOOLS_HOME` moves the project directory, `OPEN_QUANT_TOOLS_DB` the database file.

## Tests

```sh
uv run pytest -q --cov
```

100% of lines and branches of `features/`. The suite replays stored requests against snapshots of this library's own
results, plus property tests and invalid-input tests: [docs/testing.md](docs/testing.md). It needs the market database.

## License

MIT
