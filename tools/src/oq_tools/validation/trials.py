"""Ledger of strategy trials (`studies/TRIALS.csv`) and the registry of their families
(`studies/trial-families.yaml`).

A family is one hypothesis, registered before its first run with what it claims (`hypothesis`), how it differs from
earlier families (`differs_from`) and the power of the gates to detect it (`power`). Each run that compares
configurations adds one ledger row (`date,family,study,n_configs,source`) before its results are opened. The DSR gate
deflates by the family's cumulative n and reports the program total beside it: selection bias grows with the whole
search, not only the last grid (Lopez de Prado 2018; Aronson 2007). The ledger started empty on 2026-12-07: trials
of the legacy repositories are not counted. Ported from the legacy `core/validation/trials.py`.
"""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LEDGER = ROOT / "studies" / "TRIALS.csv"
REGISTRY = ROOT / "studies" / "trial-families.yaml"
COLUMNS = ["date", "family", "study", "n_configs", "source"]
PRE_REGISTERED = ("opened", "hypothesis", "differs_from", "power")


def families(path: Path | str = REGISTRY) -> dict[str, dict]:
    """{family: entry}; a family that is not `legacy` must carry every field of its pre-registration."""
    import yaml  # extra `report`: only studies, which have it, read the registry

    reg = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    for name, entry in reg.items():
        need = ("opened",) if entry.get("legacy") else PRE_REGISTERED
        missing = [k for k in need if not entry.get(k)]
        if missing:
            raise ValueError(f"{path}: family {name!r} lacks {', '.join(missing)}; a family is a hypothesis written "
                             "down before its first run")
    return reg


def _known(family: str, registry: Path | str) -> None:
    reg = families(registry)
    if family not in reg:
        raise ValueError(f"family {family!r} is not registered in {registry}; known: {', '.join(sorted(reg))}")


def record(row: dict, *, ledger: Path | str = LEDGER, registry: Path | str = REGISTRY) -> None:
    """Appends one run to the ledger, after checking its family and its size."""
    _known(row["family"], registry)
    if int(row["n_configs"]) < 1:
        raise ValueError(f"n_configs must be >= 1, got {row['n_configs']}")
    with open(ledger, "a", newline="", encoding="utf-8") as fh:
        csv.DictWriter(fh, COLUMNS).writerow({k: row[k] for k in COLUMNS})


def totals(ledger: Path | str = LEDGER, *, rows: int | None = None) -> dict[str, int]:
    """{family: cumulative n, ..., "program": n of every family}. The ledger is append-only, so `rows` (the first
    rows only) is the snapshot a study saw when it ran: later studies then never change its numbers."""
    with open(ledger, newline="", encoding="utf-8") as fh:
        data = list(csv.DictReader(fh))
    if rows is not None and rows > len(data):
        raise ValueError(f"snapshot of {rows} rows asked, but {ledger} holds {len(data)}")
    count = Counter()
    for r in data[:rows]:
        count[r["family"]] += int(r["n_configs"])
    return {**count, "program": sum(count.values())}


def family_n(family: str, ledger: Path | str = LEDGER, *, registry: Path | str = REGISTRY,
             rows: int | None = None) -> int:
    """Cumulative n of one registered family (0 before its first ledger row), up to the snapshot `rows`."""
    _known(family, registry)
    return totals(ledger, rows=rows).get(family, 0)
