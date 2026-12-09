---
paths:
  - "studies/**"
---

# Studies

- `studies/<group>/NNN-slug/` with `REPORT.md`, `meta.yaml`, `src/` (entry point `src/run.py`), `assets/`
  (`figNN-name.png`, written by the run), `results/`, `tests/`. `NNN` counts from 000 inside each group, in migration
  order; the study's ID is `<group>/NNN` and its slug `<group>/NNN-slug` (REPORT, meta.yaml, `TRIALS.csv`).
- Groups (the REPORT's `series`, checked against the folder): foundation, static-leverage, return-stacking,
  trend-sleeve, composer, portfolio (a question that only exists when studies of other groups are joined),
  brazil, systematic, intraday, replications. `asset_class` and `topics` stay in the frontmatter.
- `meta.yaml` records hypothesis, trial family, trial count and power before the first run.
- `REPORT.md` follows the fixed frame: frontmatter, TL;DR, Why, Data & method, free result sections,
  Robustness, What changed vs the original post (when there was one), Conclusion, Caveats, Reproduce, References.
  The full template is section 3 of `_migration/MIGRATION.md`.
- Studies read market data through `oq_data.store`, never from loose files.
