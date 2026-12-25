#!/usr/bin/env bash
# Tests dev/setup.sh on the last commit, in a throw-away copy with its own containers, volumes and ports.
# It never touches the development system. Run it when anything in dev/ changes. It takes 10 to 20 minutes.
set -euo pipefail
cd "$(dirname "$0")/.."
export COMPOSE_PROJECT_NAME=equip_core_check WEB_PORT=8010 LIVE_PORT=9010
copy=$(mktemp -d)
chmod 755 "$copy" # the engine reads our app here as another user
log=$copy.log
compose() { docker compose -f "$copy/dev/compose.yaml" "$@"; }
trap 'compose down -v --remove-orphans >/dev/null 2>&1 || true; rm -rf "$copy" "$log"' EXIT
fail() { echo "FAIL: $1" >&2; tail -20 "$log" >&2; exit 1; }
company() { compose exec -T bench bench --site dev.localhost "$@"; }

git clone -q . "$copy"
compose down -v --remove-orphans >"$log" 2>&1

kill_setup_at() { # the words in its output at which it is killed, with everything it started
  set -m # gives the background run a process group of its own
  "$copy/dev/setup.sh" >"$log" 2>&1 &
  run=$!
  until grep -q "$1" "$log"; do
    kill -0 $run 2>/dev/null || fail "the run ended before it said: $1"
    sleep 1
  done
  kill -9 -- -$run
  wait $run 2>/dev/null || true
  set +m
}

cp "$copy/dev/engine.txt" "$copy.pins"
sed "s/^\(frappe [^ ]* \)...../\100000/" "$copy.pins" >"$copy/dev/engine.txt"
kill_setup_at "Cloning into 'frappe'"
if "$copy/dev/setup.sh" >"$log" 2>&1; then fail "a wrong pin was accepted"; fi
grep -q "frappe v.* is not commit 00000" "$log" || fail "the message about a wrong pin"
mv "$copy.pins" "$copy/dev/engine.txt"
echo "ok: a killed build starts again, and a wrong pin stops it and names the app"

kill_setup_at "Installing erpnext\.\.\."
"$copy/dev/setup.sh" >"$log" 2>&1 || fail "the run after a killed one"
[ "$(company list-apps | awk '{print $1}' | xargs)" = "frappe erpnext india_compliance equip_core" ] || fail "a half-made company"
curl -fsS -H "Host: dev.localhost" "http://127.0.0.1:$WEB_PORT/api/method/ping" >"$log" || fail "no answer on this computer"
echo "ok: with the pin put right a run killed while making a company starts again, and the company answers"

# The company is made again by hand, as a developer might, so set-up did not make it itself.
compose exec -T bench bench drop-site dev.localhost --db-root-password dev-root-password --no-backup --force >"$log" 2>&1
compose exec -T bench bench new-site dev.localhost --db-root-password dev-root-password --admin-password admin \
  --mariadb-user-host-login-scope=% --install-app equip_core >"$log" 2>&1 || fail "new-site by hand"
company execute frappe.client.insert --kwargs '{"doc": {"doctype": "ToDo", "description": "kept"}}' >"$log" 2>&1
"$copy/dev/setup.sh" >"$log" 2>&1 || fail "a second run"
[ "$(company execute frappe.client.get_count --kwargs '{"doctype": "ToDo"}')" = 1 ] || fail "a record was lost"
echo "ok: a second run keeps every company and its records"

[ -z "$(git -C "$copy" status --porcelain)" ] || fail "set-up left files in the repository"
echo "ok: no engine file reaches the repository"

open=$(compose ps -q | xargs docker inspect \
  --format '{{range .NetworkSettings.Ports}}{{range .}}{{.HostIp}} {{end}}{{end}}' | tr -s ' ' '\n' | sort -u | xargs)
[ "$open" = 127.0.0.1 ] || fail "ports are open on: $open"
echo "ok: ports are open on this computer only"

if [ -s "${SSL_CERT_FILE:-}" ]; then
  compose run --rm -T --no-deps -v "$SSL_CERT_FILE:/dev/shm/ca:ro" bench bash -euc '
    cat /etc/ssl/certs/ca-certificates.crt env/lib/python*/site-packages/certifi/cacert.pem >/dev/shm/public
    grep -vxFf /dev/shm/public /dev/shm/ca | grep -xE "[A-Za-z0-9+/=]{64}" >/dev/shm/own
    found=$(grep -rlxFf /dev/shm/own / --exclude-dir={proc,sys,dev} 2>/dev/null || true)
    echo "$found"; [ -z "$found" ]' >"$log" || fail "the proxy certificate is in the image"
  echo "ok: the proxy certificate is not in the image"
fi

compose down -v >"$log" 2>&1
[ -z "$(docker volume ls -q --filter "name=^${COMPOSE_PROJECT_NAME}_")" ] || fail "down -v leaves a volume behind"
echo "ok: down -v removes everything, backups included, so set-up can start from nothing again"
