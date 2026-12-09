#!/usr/bin/env bash
# Starts the Postgres 18 + TimescaleDB server the benchmark measures (Docker, port 5499, data in $BENCH_STORES/pgdata).
# The settings are the ones the original plan proposed for this machine (24 cores, 30 GB RAM, NVMe).
# io_uring is blocked by Docker's default seccomp profile, so io_method=worker.
set -euo pipefail
STORES="${BENCH_STORES:-$HOME/.cache/openquant/foundation/000-market-storage-benchmark}"
mkdir -p "$STORES/pgdata"
docker run -d --name bench-pg -p 127.0.0.1:5499:5432 -e POSTGRES_PASSWORD=bench -e POSTGRES_DB=market --shm-size=4g \
  -v "$STORES/pgdata:/var/lib/postgresql" timescale/timescaledb:2.29.1-pg18 postgres \
  -c shared_buffers=4GB -c effective_cache_size=16GB -c work_mem=128MB -c maintenance_work_mem=2GB \
  -c max_parallel_workers_per_gather=8 -c max_parallel_workers=16 -c max_worker_processes=32 \
  -c random_page_cost=1.1 -c effective_io_concurrency=256 -c io_method=worker -c io_workers=8 -c jit=off \
  -c synchronous_commit=off -c wal_level=minimal -c max_wal_senders=0 -c max_wal_size=8GB \
  -c timescaledb.max_background_workers=8
until docker exec bench-pg pg_isready -U postgres -q; do sleep 1; done
docker exec bench-pg psql -U postgres market -qc "create extension if not exists timescaledb"
echo "ready: postgresql://postgres:bench@127.0.0.1:5499/market"
