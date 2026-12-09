# Secrets

- Each module and study keeps its own `.env` beside its code (`data/.env`, later `tools/.env`, `studies/.env`,
  `studies/<group>/NNN-slug/.env`). Only `.env.example`, with variable names and a comment on what each unlocks, is tracked.
- Code reads credentials from environment variables; the module loads its own `.env` without overriding the
  environment, and never reads another folder's `.env`.
- `.env` values stay unseen: refer to variables by name, and when a value must move, hand the user a script
  that copies it without printing.
