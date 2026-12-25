#!/usr/bin/env bash
# Builds the pinned engine, creates the development and the test company, starts the system.
# Safe to run again: it keeps company data and finishes what an interrupted run left half-done.
set -euo pipefail
cd "$(dirname "$0")/.."

# The engine works as user 1000 and writes exported settings into our package. When root owns this
# folder, as in a cloud sandbox, hand the package over. Docker on Mac and Windows needs neither.
case "$(uname) $(id -u)" in
  "Linux 0") chown -R 1000:1000 equip_core ;;
  "Linux 1000" | Darwin*) ;;
  *) echo "On Linux, run this as the user with id 1000 or as root." >&2; exit 1 ;;
esac

compose() { docker compose -f dev/compose.yaml "$@"; }
compose build bench
git config core.hooksPath .githooks
compose down --remove-orphans # also stops containers that a killed run left working
for site in dev.localhost test.localhost; do
  # A company is made only if it is missing or a killed run left it unfinished. Any other is kept.
  compose run --rm -T bench bash -euc "
    ln -sf ../apps.txt ../common_site_config.json sites/
    if [ -e sites/$site ] && [ ! -e sites/$site.unfinished ]; then
      bench --site $site migrate
    else
      touch sites/$site.unfinished
      bench new-site $site --force --db-root-password dev --admin-password admin \
        --mariadb-user-host-login-scope=% --install-app equip_core
      rm sites/$site.unfinished
    fi"
done
compose run --rm -T bench bench --site test.localhost set-config allow_tests 1
compose up -d --wait
echo "Ready: http://dev.localhost:${WEB_PORT:-8000}, user Administrator, password admin"
