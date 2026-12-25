#!/usr/bin/env bash
# Tests the commit hook, and a clone made on Windows, in a throw-away copy of this repository.
set -euo pipefail
cd "$(dirname "$0")/.."
copy=$(mktemp -d)
trap 'rm -rf "$copy"' EXIT
git ls-files -z --cached --others --exclude-standard | tar c --null -T - | tar x -C "$copy"
cd "$copy"
git init -q
git config core.hooksPath .githooks
git config commit.gpgsign false
git config user.name test && git config user.email test@example.com

try() { # expected result, name of the case
  if output=$(git commit -qm "$2" 2>&1); then got=accepted; else got=refused; fi
  [ "$got" = "$1" ] || { echo "FAIL: $2: expected $1, got $got: $output" >&2; exit 1; }
  echo "ok: $2: $got"
}
next() { sed -i.bak "s/^- Exact next action: .*/- Exact next action: $1/" PROGRESS.md && rm -f PROGRESS.md.bak; }

git add -A
try accepted "first commit"
echo >> README.md; git add README.md
try refused "next action unchanged"
next ""; git add -A
try refused "next action left blank"
next two; git reset -q PROGRESS.md
try refused "next action changed but not staged"
echo "print(undefined_name)" > equip_core/bad.py; git add -A
try refused "a Python file with a fault"
echo "x=1" > equip_core/bad.py; git add -A
try refused "a Python file in the wrong format"
git rm -qf equip_core/bad.py; echo "echo \$undefined" > dev/bad.sh; git add -A
try refused "a shell script with a fault"
git rm -qf dev/bad.sh; git add -A
try accepted "good commit"
git rm -q PROGRESS.md
try refused "PROGRESS.md removed"
git reset -q --hard

main=$(git symbolic-ref --short HEAD)
git checkout -qb side
next three; git add -A
try accepted "commit on a branch"
git checkout -q "$main"
if git merge -q -s ours -m merge side >/dev/null 2>&1; then echo "FAIL: a merge skipped the hook" >&2; exit 1; fi
echo "ok: a merge with the next action unchanged: refused"

git clone -q -c core.autocrlf=true . windows # the setting of Git for Windows
if git -C windows ls-files --eol | grep w/crlf; then
  echo "FAIL: in a clone made on Windows no script starts, because of Windows line ends" >&2
  exit 1
fi
echo "ok: a clone made on Windows keeps Unix line ends"
