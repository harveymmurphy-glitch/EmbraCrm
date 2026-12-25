#!/usr/bin/env bash
# Runs every test but one: the commit hook on this computer, then our app inside the engine.
# dev/test_setup.sh is the other one. Run it when anything in dev/ changes.
# With arguments, runs only those app tests, for example: dev/test.sh --module equip_core.tests.test_environment
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -gt 0 ] || dev/test_hook.sh
docker compose -f dev/compose.yaml up -d --wait
docker compose -f dev/compose.yaml run --rm -T bench bench --site test.localhost run-tests --app equip_core "$@"
