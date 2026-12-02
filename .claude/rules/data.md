---
paths:
  - "data/**"
---

# Data module

- One DuckDB file (`OPEN_QUANT_DB`, default `data/db/market.duckdb`, untracked). Tables are rewritten sorted by
  their read key and carry no indexes; the schema in `src/oq_data/schema.sql` is the source of truth.
- Readers open `read_only`; only `oq-data` commands and `store.write` open for writing, one writer at a time.
- A provider is one vendor: `data/providers/<name>/provider.py` exposing `name`, `datasets()`,
  `import_local(path, con)` and `sync(con, since=None, symbols=None)`. Vendors that forbid redistribution, or
  need private access, live in `data/providers/private/` (untracked).
- Each piece of data enters once, under the vendor that produced it. Before importing a file that may copy
  another source, measure the overlap (shared keys, share of identical values) and import only the original.
  Different vendors for the same instrument coexist; `priority.toml` picks which one readers get.
- Network syncs that spend an API key, a quota or credits run only after the user says yes. Keyless public
  syncs (FRED, Ken French, yfinance) may run with one symbol to verify a change.
