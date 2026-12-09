"""Copies the private parity summary into results/parity.json after checking it holds per-tool aggregates only.

The reference site's terms forbid redistributing its results, so nothing per case (case names, values, paths)
may leave the private suite. Usage: `uv run python studies/foundation/001-engine-parity/src/parity.py <summary.json>`, where the
summary comes from `PARITY_SUMMARY=<summary.json> uv run --with httpx --with pyyaml pytest tools/private/tests`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "results" / "parity.json"
TOP = {"generated", "tolerance", "tools"}
TOLERANCE = {"rtol", "atol"}
TOOL = {"cases": int, "numeric_fields": int, "outside_tolerance": int, "failed_tests": int, "max_rel_err": float, "p99_rel_err": float}


def _number(value, kind) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and (kind is float or isinstance(value, int))


def validate(summary: dict) -> dict:
    """`summary` unchanged when it matches the aggregate schema exactly; `ValueError` otherwise."""
    if set(summary) != TOP or not isinstance(summary["generated"], str):
        raise ValueError(f"parity summary keys must be exactly {sorted(TOP)}")
    if set(summary["tolerance"]) != TOLERANCE or not all(_number(v, float) for v in summary["tolerance"].values()):
        raise ValueError(f"parity tolerance must be exactly {sorted(TOLERANCE)}, numeric")
    for tool, stats in summary["tools"].items():
        if set(stats) != set(TOOL) or not all(_number(stats[k], kind) for k, kind in TOOL.items()):
            raise ValueError(f"parity tool '{tool}' must carry exactly {sorted(TOOL)}, numeric")
    return summary


def main(src: Path, out: Path = RESULTS) -> Path:
    summary = validate(json.loads(Path(src).read_text()))
    out.write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    return out


if __name__ == "__main__":
    print(main(Path(sys.argv[1])))
