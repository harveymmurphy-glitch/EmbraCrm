#!/usr/bin/env bash
# Builds the pinned engine, creates the development and the test company, starts the system.
# Safe to run again: it keeps company data and finishes what an interrupted run left half-done.
set -euo pipefail
cd "$(dirname "$0")/.."

# The engine works as user 1000 and writes exported settings into our package. When root owns this
# folder, as in a cloud sandbox, hand the package over.
[ "$(id -u)" != 0 ] || chown -R 1000:1000 equip_core

compose() { docker compose -f dev/compose.yaml "$@"; }
compose build bench
compose down --remove-orphans # also stops containers that a killed run left working
for site in dev.localhost test.localhost; do
  compose run --rm -T bench bash -euc "
    if [ -e sites/$site/ready ]; then
      bench --site $site migrate
    else
      bench new-site $site --force --db-root-password dev --admin-password admin \
        --mariadb-user-host-login-scope=% --install-app equip_core
      touch sites/$site/ready
    fi"
done
compose run --rm -T bench bench --site test.localhost set-config allow_tests 1
compose up -d --wait

git config core.hooksPath .githooks
echo "Ready: http://dev.localhost:8000, user Administrator, password admin"
