"""Where the module lives, its `.env`, and the market database file.

`OPEN_QUANT_DB` overrides the database path; `OQ_LEGACY_ROOT` is the folder holding the legacy repositories
(quantlab, tactical-backtester, portfolio, the legacy backtester, tally) that `import_local` reads by default.
"""

import os
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2]
ROOT = DATA_DIR.parent
PROVIDERS_DIR = DATA_DIR / "providers"


def load_env(path: Path = DATA_DIR / ".env") -> None:
    """Loads `KEY=value` lines into the environment without overriding variables already set."""
    if not path.is_file():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.removeprefix("export ").split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


load_env()
DB = Path(os.environ.get("OPEN_QUANT_DB") or DATA_DIR / "db" / "market.duckdb")
LEGACY_ROOT = Path(os.environ.get("OQ_LEGACY_ROOT", "/var/www/victor/finances"))
