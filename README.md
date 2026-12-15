# open-quant

Quantitative research in plain Python: one market database, one set of portfolio tools, publishable studies.

| Folder | Role |
| --- | --- |
| `data/` | DuckDB market store and the providers that import and sync it (`oq_data`, CLI `oq-data`): [data/README.md](data/README.md) |
| `tools/` | portfolio backtests, Monte Carlo, optimization and retirement calculators (`oq_tools`) |
| `studies/` | one folder per study, `<group>/NNN-slug/`, each with a publishable `REPORT.md` |
| `brain/` | cited summaries of books, sites and videos (`oq_brain`, CLI `oq-brain`): [brain/README.md](brain/README.md) |

Also being evaluated as a data source: [Equibles](https://equibles.com), a stock market data API.

## Tools

Every tool is a function that takes a request (a `dict`) and returns the numbers (a `dict`). No server, no account.
The tools read market data only through `oq_data.store`.

```python
from oq_tools.core import backtest

result = backtest.run({
    "start_date": "2010-01-01", "end_date": "2020-12-31", "start_val": 10000,
    "backtests": [{"name": "60/40", "allocation": {"SPY": 60, "TLT": 40}, "rebalance_freq": "Yearly"}],
})
print(result["stats"][0]["cagr"])
```

One module per tool, each with a `run(body)`, grouped in packages of `tools/src/oq_tools/`:

- **core**: `backtest`, `tickers` (series and synthetic tickers), `validate` (request checks), `market` (table helpers
  over `oq_data.store`; real ETFs from daily bars), `sim` (share-based simulator: next-open fills, rebalancing band,
  Brazilian tax)
- **portfolio**: `analyze`, `portfolio_comparison`, `dividend_analyzer`, `lumpsum_dca`, `nine_sig`,
  `rebalancing_sensitivity`, `total_real_returns`, `treasury_yields`, `chart`
- **tactical**: `tactical`, `tactical_optimize`, `tactical_ranked`, `tactical_dca`, `tactical_what_if`, `grid_search`,
  `signal`, `dual_signal`, `multi_tree`, `research_charts`, `turnover_tax`, `symphony` (Composer strategy trees,
  netted exposure, traded by `sim`)
- **optimization**: `optimizer`, `efficient_frontier`, `backtest_optimizer`, `interactive_frontier`, `walk_forward`,
  `mc_optimizer`
- **retirement**: `montecarlo`, `lifecycle`, `withdrawal_policies`, `swr_calculator`, `sequence_risk`, `regimes`,
  `dynamic_withdrawal`, `dynamic_allocation_goal`, `retirement_savings`
  Libraries without a `run(body)`, called by studies: `brl_lifecycle` (monthly life-cycle engine in BRL: glide path
  or a monthly equity target per path, rules R1-R4, one-way yearly rebalance while accumulating, two tax compartments,
  FX costs, percent or fixed real withdrawal), `brl_scenarios` (block bootstrap with common indices and means shifted
  by assumption) and `brl_series` (their monthly inputs: index splices with a proxy flag per month, fees, withholding,
  the RSST synthetic)
- **letf**: `letf_analysis`, `letf_slippage`, `letf_calculator`
- **calculators**: `calculators`, `fund_portfolio`, `investment_fee`, `tvm`, `bond_etf`
- **valuation**: `sp500_market`, `sp500_fair_value`, `value_investing`
- **factors**: `factor_regression`, `pca`

A malformed request raises `ValueError`; an option a tool does not implement raises `NotImplementedError`. Neither
returns a number.

## Setup

```sh
uv sync
git config core.hooksPath .githooks   # optional: English gate and the whole suite before each commit
```

The market database (`data/db/market.duckdb`, not shipped) and how to fill it: [data/README.md](data/README.md).
`OPEN_QUANT_DB` moves the database file; `OQ_TOOLS_LOCAL` moves the tools' local files (stored cases with third-party
data, value investing texts), which default to the database folder.

## Tests

```sh
uv run pytest -q --cov
```

Runs `tools/tests` and `data/tests`, with 100% of lines and branches of `oq_tools`. The tools suite replays stored
requests against snapshots of the library's own results, plus property tests and invalid-input tests:
[tools/docs/testing.md](tools/docs/testing.md). It needs the market database. `scripts/check_english.sh` keeps
versioned text in English.

## Contributing

Bug reports, rules to test and pull requests are welcome: [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
