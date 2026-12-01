#!/bin/sh
# Cross-version check: workers on rq $1 write jobs, the dashboard (its own
# requirements.txt) reads them. Needs an empty, disposable Redis on
# localhost:6379; populate.py wipes it.
#
#   docker run -d --name rqd-compat-redis redis:8
#   docker run --rm --network container:rqd-compat-redis -v "$PWD":/src:ro \
#     python:3.12-slim sh /src/tests/compat/run.sh 2.12.0
set -e
WORKER_RQ=${1:?usage: run.sh <worker rq version>}
SRC=${SRC:-/src}
WORK=$(mktemp -d)
python -m venv "$WORK/worker" && "$WORK/worker/bin/pip" -q install "rq==$WORKER_RQ"
python -m venv "$WORK/dash" && "$WORK/dash/bin/pip" -q install -r "$SRC/requirements.txt"
"$WORK/dash/bin/pip" -q install --no-deps "$SRC"
cd "$WORK"
"$WORK/worker/bin/python" -I "$SRC/tests/compat/populate.py"
"$WORK/dash/bin/python" -I "$SRC/tests/compat/check.py"
