# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "duckdb>=2.0", "pyarrow>=26", "pandas>=3.1", "adbc-driver-postgresql>=1.13", "psycopg[binary]>=3.3",
# ]
# ///
"""Runs the whole study: load the five stores, time the queries (each backend in its own process), draw the figures.

    src/postgres.sh                                          # once: the Postgres + TimescaleDB server
    uv run studies/foundation/000-market-storage-benchmark/src/run.py   # add --skip-load to reuse built stores, --runs N (default 5)
"""
import argparse
import json
import platform
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from common import RESULTS  # noqa: E402

BACKENDS = ["parquet", "parquet+duckdb", "duckdb", "postgres", "timescale", "sqlite"]


def environment() -> dict:
    import adbc_driver_postgresql, duckdb, pandas, psycopg, pyarrow, sqlite3  # noqa: E401
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")), "")
    mem = int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemTotal")))
    pg = subprocess.run(["docker", "exec", "bench-pg", "psql", "-U", "postgres", "market", "-Atc",
                         "select version() || ' | timescaledb ' || extversion from pg_extension where extname = 'timescaledb'"],
                        capture_output=True, text=True).stdout.strip()
    return {"cpu": cpu, "cores": __import__("os").cpu_count(), "ram_gb": round(mem / 1024**2), "kernel": platform.release(),
            "python": platform.python_version(), "duckdb": duckdb.__version__, "pyarrow": pyarrow.__version__,
            "pandas": pandas.__version__, "sqlite": sqlite3.sqlite_version, "psycopg": psycopg.__version__,
            "adbc_driver_postgresql": adbc_driver_postgresql.__version__, "postgres": pg}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-load", action="store_true")
    ap.add_argument("--runs", type=int, default=5)
    a = ap.parse_args()
    if not a.skip_load:
        subprocess.run([sys.executable, HERE / "load.py"], check=True)
    for b in BACKENDS:
        subprocess.run([sys.executable, HERE / "bench.py", str(a.runs), b], check=True)
    merged = {}
    for b in BACKENDS:
        for test, v in json.loads((RESULTS / "raw" / f"bench-{b}.json").read_text()).items():
            merged.setdefault(test, {}).update(v)
    (RESULTS / "bench.json").write_text(json.dumps(merged, indent=1))
    (RESULTS / "environment.json").write_text(json.dumps(environment(), indent=1))
    # Figures use oq_tools.report.charts, which lives in the workspace, not in this script's isolated environment.
    subprocess.run(["uv", "run", "--project", str(HERE.parents[3]), "python", str(HERE / "figures.py")], check=True)


if __name__ == "__main__":
    main()
