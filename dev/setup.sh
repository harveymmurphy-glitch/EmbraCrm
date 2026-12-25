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
# create-company finishes or leaves nothing behind, so a company that exists is whole, and it is kept.
compose run --rm -T ops bash -euc '
  ln -sf ../apps.txt ../common_site_config.json sites/
  for site in dev.localhost test.localhost; do
    if [ -e sites/$site ]; then
      bench --site $site migrate
    else
      bench create-company $site --name "Demo Pumps LLC" --time-zone America/New_York --tool crm --tool erp
    fi
    bench --site $site set-admin-password admin
  done
  bench --site test.localhost set-config allow_tests 1'
compose up -d --wait
echo "Ready: http://dev.localhost:${WEB_PORT:-8000}, user Administrator, password admin"
