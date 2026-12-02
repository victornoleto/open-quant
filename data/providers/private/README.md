# Private providers

This folder is not tracked: only this README is. It holds providers that must stay local:

- vendors whose terms do not allow redistributing their data or naming them in a public repository;
- sources that need a private session (a browser cookie, a personal token) to fetch;
- local archives whose origin or license is unknown, imported only from disk.

Each one follows the same contract as the public providers (`<name>/provider.py` exposing `name`, `datasets()`,
`import_local(root, con)` and `sync(con, since=None, symbols=None)`), and `oq-data` discovers them the same way.
Their credentials go in `data/.env` like any other; their variable names are documented in each provider's
docstring, not in tracked files.

To give a private provider precedence over the public ones, list it first in `data/db/priority.toml` (also local).
