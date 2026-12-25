# The pinned engine in one image. Its code never enters this repository.
FROM docker.io/frappe/bench:v5.32.0@sha256:f0399fcdc7e8941666aa6b896d2c7f8d25a9b038c8b7fddfe170ac001addf54b

COPY --chown=frappe dev/engine.txt dev/constraints.txt pins/
# Only what installing our app needs, so that editing it does not rebuild the engine.
COPY --chown=frappe pyproject.toml README.md app/
COPY --chown=frappe equip_core/__init__.py app/equip_core/

ENV UV_CONSTRAINT=/home/frappe/pins/constraints.txt
RUN --mount=type=secret,id=ca,uid=1000 <<'SH'
set -eu
if [ -s /run/secrets/ca ]; then
  export GIT_SSL_CAINFO=/run/secrets/ca SSL_CERT_FILE=/run/secrets/ca NODE_EXTRA_CA_CERTS=/run/secrets/ca REQUESTS_CA_BUNDLE=/run/secrets/ca
fi
while read -r app tag commit url; do
  if [ "$app" = frappe ]; then
    bench init --dev --no-backups --skip-redis-config-generation --skip-assets --frappe-path "$url" --frappe-branch "$tag" bench
    cd bench
  else
    bench get-app --skip-assets --branch "$tag" "$url"
  fi
  [ "$(git -C "apps/$app" rev-parse HEAD)" = "$commit" ] || { echo "$app $tag is not commit $commit" >&2; exit 1; }
done < pins/engine.txt
# Company data gets its own volume at sites/. What belongs to the engine stays in the image, linked from there.
rm -rf sites/assets && mkdir assets && ln -s ../assets sites/assets
bench build
mv ~/app apps/equip_core
printf '\nequip_core\n' >> sites/apps.txt
uv pip install --python env/bin/python -e apps/equip_core
bench setup requirements --dev equip_core
bench set-config -g db_host db
bench set-config -g redis_cache redis://redis-cache:6379
bench set-config -g redis_queue redis://redis-queue:6379
bench set-config -g redis_socketio redis://redis-queue:6379
sed -i '/^watch:/d' Procfile
for f in apps.txt common_site_config.json; do mv "sites/$f" . && ln -s "../$f" "sites/$f"; done
rm -rf ~/.cache
SH
WORKDIR /home/frappe/bench
CMD ["bench", "start"]
