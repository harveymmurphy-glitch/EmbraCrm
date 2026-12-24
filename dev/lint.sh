#!/usr/bin/env bash
# Lints the staged files, exactly as the next commit would contain them.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
git archive "$(git write-tree)" | docker compose -f dev/compose.yaml run --rm -T --no-deps bench bash -euc '
  export PATH=$PWD/env/bin:$PATH
  mkdir /tmp/staged && cd /tmp/staged && tar x
  ruff check . && ruff format --check . && shellcheck dev/*.sh .githooks/*'
