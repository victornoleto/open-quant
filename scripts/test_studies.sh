#!/bin/sh
# Runs each study's tests in its own pytest process. Every study has a src/run.py and a tests/test_results.py, so
# one shared process would mix their modules up (same names in sys.modules); one process per study keeps them apart.
set -e
cd "$(git rev-parse --show-toplevel)"
for tests in studies/*/*/tests; do
  [ -d "$tests" ] || continue
  echo "== $tests"
  uv run pytest -q -p no:cacheprovider "$tests"
done
