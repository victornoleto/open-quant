# Code style

- Python >= 3.15, one uv workspace at the root; each module is a member with its own `pyproject.toml`
  (`data` → dist `oq-data`, import `oq_data`; `tools` → `oq-tools`, `oq_tools`).
- Write the minimum: the first rung that solves it wins (does it need to exist → stdlib → a dependency already
  installed → new code). One implementation means no abstraction over it. A deliberate shortcut gets a comment
  naming its limit and the upgrade path.
- Validation at trust boundaries, error handling that prevents data loss, and security stay complete.
- Type hints on public functions. Errors raise with an actionable message (what is missing and where to look).
  Libraries return values or log; only CLIs print.
- Port legacy code by moving and adapting it; rewrite from scratch only when the port is impossible, and say why.
