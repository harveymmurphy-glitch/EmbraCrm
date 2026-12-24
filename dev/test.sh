#!/usr/bin/env bash
# Runs every test: the commit hook on this computer, then our app inside the engine.
# With arguments, runs only those app tests, for example: dev/test.sh --module equip_core.tests.test_environment
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -gt 0 ] || dev/test_hook.sh
docker compose -f dev/compose.yaml run --rm -T bench bench --site test.localhost run-tests --app equip_core "$@"
