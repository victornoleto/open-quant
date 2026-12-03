"""Mutation testing of one calculation engine (manual target: hours of CPU, never in the pre-commit hook).

    uv run python tools/scripts/mutate.py <module> [--max-children 12] [mutmut run args...]
    uv run python tools/scripts/mutate.py --coverage [module...]   # check the test selections

mutmut only finds sources under `src/`, so it runs from `tools/`. This script writes `tools/setup.cfg` (untracked)
with the module's mutation target and test selection, then runs `nice -n 10 mutmut run` there. Results stay in
`tools/mutants/<module>/` (untracked): `cd tools && mutmut results` / `mutmut show <mutant>` read the current
`setup.cfg`, so run them right after the module's run.

Each mutant runs only the tests of the selection that executed the mutated function (mutmut's stats run), with -x.
A selection must keep the module at 100% line and branch coverage
(`uv run pytest <selection> --cov=<module> --cov-branch`): a shorter one lets mutants survive untested.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
# module -> (source file, whole test files, snapshot case prefixes: `<tool>/` folders or `calls/<module>`)
SELECTIONS: dict[str, tuple[str, list[str], list[str]]] = {
    "withdrawal_policies": ("src/oq_tools/retirement/withdrawal_policies.py",
                            ["test_withdrawal_policies", "test_montecarlo", "test_lifecycle"],
                            ["montecarlo/", "lifecycle/", "calls/withdrawal_policies"]),
    "efficient_frontier": ("src/oq_tools/optimization/efficient_frontier.py",
                           ["test_efficient_frontier", "test_backtest_optimizer", "test_interactive_frontier",
                            "test_engine_guards", "test_unsupported_options", "test_input_errors_engines"],
                           ["efficient_frontier/", "backtest_optimizer/", "interactive_frontier/",
                            "interactive_frontier_worker/", "mc_optimizer/", "walk_forward/", "calls/efficient_frontier",
                            "calls/backtest_optimizer", "calls/interactive_frontier", "calls/mc_optimizer",
                            "calls/walk_forward"]),
    "montecarlo": ("src/oq_tools/retirement/montecarlo.py",
                   ["test_montecarlo", "test_withdrawal_policies", "test_lifecycle", "test_input_errors_engines"],
                   ["montecarlo/", "lifecycle/", "mc_optimizer/", "swr_calculator/", "sequence_risk/",
                    "calls/mc_optimizer", "calls/withdrawal_policies"]),
    "tactical": ("src/oq_tools/tactical/tactical.py",
                 ["test_tactical", "test_tactical_dca", "test_grid_search", "test_input_errors", "test_input_errors_engines", "test_invalid_inputs",
                  "test_unsupported_options"],
                 ["tactical/", "tactical_dca/", "tactical_what_if/", "grid_search/", "turnover_tax_tactical/",
                  "calls/tactical_ranked"]),
    "lifecycle": ("src/oq_tools/retirement/lifecycle.py",
                  ["test_lifecycle", "test_withdrawal_policies", "test_montecarlo", "test_input_errors_engines"],
                  ["lifecycle/", "montecarlo/", "swr_calculator/", "sequence_risk/", "calls/withdrawal_policies"]),
    "backtest": ("src/oq_tools/core/backtest.py",
                 ["test_backtest", "test_backtest_edges", "test_invariants", "test_invalid_inputs", "test_input_errors",
                  "test_input_errors_engines", "test_tactical"],
                 ["backtest/", "portfolio_comparison/", "tactical_dca/", "calls/portfolio_comparison",
                  "calls/tickers"]),
}


# One thread per test process (numpy's default pool would load every core) and a small DuckDB cache per process
# (the default 6GB × 12 workers exhausts memory; systemd-oomd then kills the run).
WORKER_ENV = {k: "1" for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")} \
    | {"OQ_DUCKDB_MEMORY": "512MB"}


def selection(module: str) -> list[str]:
    """pytest arguments of a module's selection: its test files plus the node ids of its snapshot cases."""
    sys.path.insert(0, str(TOOLS / "tests"))
    import snapshot

    _, files, prefixes = SELECTIONS[module]
    ids = [f"tests/test_snapshots.py::test_result_matches_snapshot[{c}]"
           for c in snapshot.cases() if c.startswith(tuple(p for p in prefixes if not p.startswith("calls/")))]
    ids += [f"tests/test_snapshots.py::test_direct_calls_match_snapshot[{c}]"
            for c in snapshot.cases(calls=True) if c in prefixes]
    return [f"tests/{f}.py" for f in files] + ids


def coverage(module: str) -> int:
    """Line and branch coverage of the module by its selection alone (has to stay at 100%)."""
    source = SELECTIONS[module][0]
    dotted = source.removeprefix("src/").removesuffix(".py").replace("/", ".")
    return subprocess.call([sys.executable, "-m", "pytest", "-q", "-p", "no:warnings", *selection(module), f"--cov={dotted}",
                            "--cov-branch", "--cov-report=term-missing", "--cov-fail-under=100"], cwd=TOOLS)


def main(argv: list[str]) -> int:
    if argv[:1] == ["--coverage"]:
        return max(coverage(m) for m in (argv[1:] or SELECTIONS))
    if not argv or argv[0] not in SELECTIONS:
        sys.exit(f"usage: mutate.py <module> [mutmut run args]; modules: {', '.join(SELECTIONS)}")
    module, extra = argv[0], argv[1:]
    source = SELECTIONS[module][0]
    lines = ["[mutmut]", "source_paths = src", f"only_mutate = {source}", f"mutants_dir = mutants/{module}",
             # fork from a server that has imported nothing: a DuckDB connection opened before the fork (by the stats
             # run, or by a test module read at collection) is not fork-safe, and workers forked from it fail
             # outside the tests ("suspicious")
             "process_isolation = forkserver", "forkserver_warmup = none", "log_to_file = true",
             "pytest_add_cli_args =\n    -p\n    no:warnings\n    -p\n    no:cacheprovider",
             "pytest_add_cli_args_test_selection =\n" + "\n".join(f"    {a}" for a in selection(module))]
    (TOOLS / "setup.cfg").write_text("\n".join(lines) + "\n")
    if "--max-children" not in extra:
        extra = ["--max-children", "12", *extra]
    return subprocess.call(["nice", "-n", "10", sys.executable, "-m", "mutmut", "run", *extra], cwd=TOOLS,
                           env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1", **WORKER_ENV})


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
