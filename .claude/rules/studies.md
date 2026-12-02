---
paths:
  - "studies/**"
---

# Studies

- `studies/` is flat: `NNN-slug/` with `REPORT.md`, `meta.yaml`, `src/` (entry point `src/run.py`), `assets/`
  (`figNN-name.png`, written by the run), `results/`, `tests/`. `NNN` is the migration order.
- Category lives in the `REPORT.md` frontmatter (`series`, `asset_class`, `topics`), never in folders.
- `meta.yaml` records hypothesis, trial family, trial count and power before the first run.
- `REPORT.md` follows the fixed frame: frontmatter, TL;DR, Why, Data & method, free result sections,
  Robustness, What changed vs the original post (when there was one), Conclusion, Caveats, Reproduce, References.
  The full template is section 3 of `_migration/MIGRATION.md`.
- Studies read market data through `oq_data.store`, never from loose files.
