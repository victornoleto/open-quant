"""Every stored request runs through its tool and the result must match the stored digest (see `snapshot.py`)."""

import importlib
import sys

import pytest

import snapshot
from open_quant_tools import store

pytestmark = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (docs/data.md)")

def optimal_leverage(inputs: dict) -> dict:
    """The Optimal Leverage page for one fund: grid, loose points, range boundaries, table and stationary CAGRs."""
    from open_quant_tools.features import letf_calculator as lc

    def one(opt) -> dict:
        def boundary(which, volatility):
            try:
                return opt.range_boundary_cagr(which, volatility)
            except ValueError as error:
                return {"error": str(error)}

        return {"grid": opt.grid(inputs["jInt"], inputs["mInt"]),
                "solve": [opt.solve(c, v) for c, v in inputs["points"]],
                "boundary": [[boundary(w, v) for v in inputs["boundaryVols"]] for w in ("min", "max")]}

    if inputs["all"]:
        return {"ranges": [one(lc.optimizer(inputs["fund"], r)) for r in lc.RANGES]}
    opt = lc.optimizer(inputs["fund"], lc.range_by_label(inputs["range"]))
    return {**one(opt),
            "table": [[opt.solve(c, v) for v in inputs["tableVols"]] for c in inputs["tableCagrs"]],
            "stationary": [[opt.stationary_cagr(lev, v) for v in inputs["stationaryVols"]]
                           for lev in inputs["stationaryLev"]]}


def letf_page(inputs: dict) -> dict:
    """The LETF Calculator page for one fund: table, heat map, baseline, one grid per leverage and the contour lines."""
    from open_quant_tools.features import letf_calculator as lc

    fund, grids = inputs["fund"], {}
    for _, leverage, *_ in inputs["contours"]:
        if leverage not in grids:
            grids[leverage] = lc.grid(fund if leverage is None else {**fund, "leverage": leverage}, lc.HEATMAP_CAGR,
                                      lc.HEATMAP_VOL)
    return {"table": lc.grid(fund), "heat": lc.grid(fund, inputs["heatCagrs"], inputs["heatVols"]),
            "baseline": lc.baseline(fund), "guide": lc.guide_tables(),
            "by_leverage": {str(lev): lc.grid({**fund, "leverage": lev}) for lev in inputs["leverages"]},
            "contours": {name: lc.contours(grids[leverage], width, height, mode)
                         for name, leverage, width, height, mode in inputs["contours"]}}


# Request folder -> function, when it is not `<folder>.run`.
RUNNERS = {"turnover_tax_tactical": ("turnover_tax", "tactical_report"),
           "interactive_frontier_worker": ("interactive_frontier", "frontier"),
           "optimal_leverage": optimal_leverage, "letf_page": letf_page}


def run(case: str):
    folder = case.split("/")[0]
    runner = RUNNERS.get(folder, (folder, "run"))
    tool = runner if callable(runner) else getattr(importlib.import_module(f"open_quant_tools.features.{runner[0]}"),
                                                   runner[1])
    try:
        return tool(snapshot.request(case))
    except (ValueError, NotImplementedError) as error:  # a request the tool refuses is a snapshot too
        return {"error": type(error).__name__, "message": str(error)}


def call(module: str, entry: dict):
    function = getattr(importlib.import_module(f"open_quant_tools.features.{module}"), entry["function"])
    try:
        return function(*entry["args"], **entry["kwargs"])
    except Exception as error:  # the refusal itself is the result
        return {"error": type(error).__name__, "message": str(error)}


def calls(case: str) -> dict:
    """Results of the direct calls stored for a module."""
    module = case.removeprefix(snapshot.CALLS)
    return {f"{i:03d} {entry['function']}": call(module, entry) for i, entry in enumerate(snapshot.request(case))}


@pytest.mark.parametrize("case", snapshot.cases())
def test_result_matches_snapshot(case):
    snapshot.check(case, run(case))


@pytest.mark.parametrize("case", snapshot.cases(calls=True))
def test_direct_calls_match_snapshot(case):
    snapshot.check(case, calls(case))


if __name__ == "__main__":  # regenerate: uv run python tests/test_snapshots.py [case-prefix]
    prefix = sys.argv[1] if len(sys.argv) > 1 else ""
    for name in snapshot.cases(prefix):
        snapshot.save(name, run(name))
        print(name)
    for name in snapshot.cases(prefix, calls=True):
        snapshot.save(name, calls(name))
        print(name)
