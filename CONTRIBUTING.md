# Contributing to open-quant

You don't need to be a quant or write code. Finding a mistake in a study is as useful as a pull request.

## Ways to help

| You want to | Do this |
| --- | --- |
| Report a bug, a wrong assumption or a bias in a study | [Open an issue](https://github.com/victornoleto/open-quant/issues) with the study's ID (`portfolio/006`), the sentence or number, and why it is wrong |
| Suggest a rule or a question to test | Open an issue with the exact settings: signal, thresholds, what it buys on and off, when it trades, and the source |
| Compare a result with your own engine | Open an issue with your number, your dates, costs, tax, execution delay and data source |
| Add a public data source, a tool or a fix | Send a pull request; open an issue first when it is more than a small fix |
| Write a study | Open an issue first, so the question, the settings and the number of trials are agreed before anything runs |

A result that contradicts a published study is welcome. So is a study whose hypothesis fails.

## Setup

You need Python 3.15 or newer and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/victornoleto/open-quant.git
cd open-quant
uv sync --extra sync --extra extract
uv run oq-data init
uv run oq-data sync fred --symbols DTB3
uv run oq-data sync yfinance --symbols SPY,TLT --since 2010-01-01
```

[data/README.md](data/README.md) lists the providers, the ones that need no key and the terms of each source.

### What works without the maintainer's database

The market database is not in the repository, and some series (the simulated funds, whose names end in `SIM`) come from
sources that forbid redistribution.

- **Works on a fresh clone:** the tests of `data/`, `brain/` and every study, plus the text checks.
- **Needs the database:** a large part of `tools/tests` (over 300 tests), the coverage gate, and rerunning a study. A failure that says
  `no ... series in the market database` is this, not your change.

Public replacements for those series are the most useful code contribution.

## Pull requests

1. Fork the repository and branch from `main`. Keep one subject per pull request.
2. Start new behaviour with a failing test. Tests run offline, on temporary databases.
3. Run the checks that work on your machine:

   ```sh
   scripts/check_english.sh
   uv run pytest -q data/tests brain/tests
   scripts/test_studies.sh
   uv run python -m oq_tools.report.studies --check
   ```

4. In the description, say what changed, what you ran and what you could not run. The maintainer runs the full suite, with
   100% line and branch coverage of `oq_tools`, before merging.
5. Name commits `type(scope): summary`, such as `fix(tools): ...` or `feat(data): ...`.

## Rules

**Code**

- Everything in the repository is in English.
- Write the minimum: the standard library or an installed dependency comes before new code or a new package.
- Public functions have type hints. Bad input raises an error that says what is missing; it never returns a number.
- Tools and studies read market data only through `oq_data.store`.

**Data**

- Never commit market data, API keys or `.env` files.
- A new provider states its source and its terms. Data that forbids redistribution stays out of the repository.

**Studies**

- Register first. `meta.yaml` holds the question, the hypotheses, the settings and the number of trials, and is committed
  **before** the first run. It is not edited afterwards; later questions go in an addendum, registered the same way.
- Count every configuration you tried, including the ones you dropped.
- Report failed hypotheses as plainly as the ones that held.
- Signals use only what was known at the time, and the report states the costs, the tax, the execution delay and which part
  of the history is simulated.
- Every number in `REPORT.md` comes from a file in the study's `results/`.

[portfolio/006](studies/portfolio/006-tactical-sleeve-shootout/) is a complete example. The detailed conventions are in
[.claude/rules/](.claude/rules/).

## License

By contributing, you agree that your contribution is released under the repository's [MIT license](LICENSE). Nothing here is
financial advice.
