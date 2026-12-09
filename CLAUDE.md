# open-quant

Quantitative research monorepo: one market database, one backtest engine, publishable studies.

| Folder | Role |
|---|---|
| `data/` | DuckDB market store and the providers that import and sync it (`oq_data`, CLI `oq-data`) |
| `tools/` | backtest engine and research tools (`oq_tools`), reads market data only through `oq_data.store` |
| `studies/` | one folder per study, `<group>/NNN-slug/`, each with a publishable `REPORT.md` |
| `brain/` | knowledge absorbed from books, sites and videos (`oq_brain`, CLI `oq-brain`); sources not ported yet |

`_migration/` is the private migration roadmap (untracked); read `_migration/MIGRATION.md` when moving code in
from the legacy repositories.

Run everything through uv from the repository root: `uv run oq-data status`, `uv run pytest data/tests`.

Rules live in `.claude/rules/`; the ones scoped by `paths:` load when you touch those folders.
