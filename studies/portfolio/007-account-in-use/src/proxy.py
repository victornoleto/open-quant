"""The proxy gate (meta.yaml `proxy_gate`): return-stacking/000's RSST stand-in before 1999-12-31 (static-leverage/002's SPY + KMLMSIM -
cash less 0.99% a year) against RSSTSIM on the sessions both have, up to the day before the real fund. A stop rule: when a bar fails, the
study stops before its main run. Writes results/proxy.json; seconds."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pandas as pd
import yaml

import account as A

STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
GATE = META["proxy_gate"]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> dict:
    from oq_tools.core.backtest import load_prices

    rs0 = _load("core_rs000", STUDIES / "return-stacking/000-return-stacked-core" / "src" / "core.py")
    px = load_prices(["SPYSIM", "KMLMSIM", "CASHX", "DBMFSIM", "RSSTSIM"])
    a, b = (pd.Timestamp(str(d)) for d in GATE["overlap"])
    proxy = rs0.rsst_before(px, "kmlm").loc[a:b]
    sim = px["RSSTSIM"].dropna().pct_change().loc[a:b]
    out = A.proxy_check(proxy, sim, GATE["bars"]) | {"bars": GATE["bars"]}
    (STUDY / "results" / "proxy.json").write_text(json.dumps(out, indent=2) + "\n")
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
