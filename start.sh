#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
test -x .venv/bin/python || python3 -m venv .venv
req=monitor
case "$*" in *--mode*) req=voice ;; esac
if [ ! -e ".venv/$req.ready" ]; then
    .venv/bin/python -m pip install -r "requirements-$req.txt"
    .venv/bin/python -m playwright install chromium
    touch ".venv/$req.ready"
fi
exec .venv/bin/python monitor.py "$@"
