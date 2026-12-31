#!/usr/bin/env bash
# Checks the types of every module of this repository, installs them in Odoo
# 19.0 and runs their tests.
# The CI runs it, and it also works on your computer. Needs Docker.
# The repositories of repos.txt, all public, are cloned just for the test.
# Usage: bash .github/test.sh
set -euo pipefail
cd "$(dirname "$0")/.."

modules=""
count=0
for manifest in */__manifest__.py; do
  [ -f "$manifest" ] || continue
  modules+="${modules:+,}${manifest%/*}"
  count=$((count + 1))
done
if [ "$count" = 0 ]; then
  echo "No modules yet: nothing to test."
  exit 0
fi

id="odoo-test-$$"
clones="$(mktemp -d)"
cleanup() {
  docker rm -f -v "$id" >/dev/null 2>&1 || true
  docker network rm "$id" >/dev/null 2>&1 || true
  rm -rf "$clones"
}
trap cleanup EXIT

# Repositories of repos.txt, and of their own repos.txt
queue=()
enqueue() {
  [ -f "$1" ] || return 0
  local repo rest
  while read -r repo rest || [ -n "$repo" ]; do
    case "$repo" in "" | \#*) ;; *) queue+=("$repo") ;; esac
  done <"$1"
}
enqueue repos.txt

seen=" "
mounts=()
addons=/mnt/extra-addons
i=0
while [ "$i" -lt "${#queue[@]}" ]; do
  repo="${queue[$i]}"
  i=$((i + 1))
  case "$seen" in *" $repo "*) continue ;; esac
  seen+="$repo "
  if ! [[ "$repo" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]]; then
    echo "ERROR: repos.txt: write owner/name, not $repo" >&2
    exit 1
  fi
  if ! GIT_TERMINAL_PROMPT=0 git clone --quiet --depth 1 --branch "19.0" \
    "${REPOS_URL:-https://github.com}/$repo.git" "$clones/$i"; then
    echo "ERROR: cannot clone the 19.0 branch of $repo." >&2
    echo "repos.txt is for public repositories that have that branch." >&2
    exit 1
  fi
  chmod -R a+rX "$clones/$i"
  mounts+=(-v "$clones/$i:/mnt/repos/$i:ro")
  addons+=",/mnt/repos/$i"
  enqueue "$clones/$i/repos.txt"
done

docker network create "$id" >/dev/null
docker run -d --name "$id" --network "$id" --network-alias db \
  -e POSTGRES_USER=odoo -e POSTGRES_PASSWORD=odoo -e POSTGRES_DB=postgres \
  postgres:17 >/dev/null
for _ in $(seq 60); do
  docker exec "$id" pg_isready -h 127.0.0.1 -U odoo >/dev/null 2>&1 && break
  sleep 1
done

docker run --rm --network "$id" -v "$PWD:/mnt/extra-addons:ro" ${mounts[@]+"${mounts[@]}"} \
  -e HOST=db -e USER=odoo -e PASSWORD=odoo -e MODULES="$modules" -e ADDONS="$addons" \
  odoo:19.0 bash -c '
    set -e
    requirements=()
    for file in /mnt/extra-addons/requirements.txt /mnt/repos/*/requirements.txt; do
      if [ -f "$file" ]; then requirements+=(-r "$file"); fi
    done
    if [ "${#requirements[@]}" != 0 ]; then
      pip3 install --user --break-system-packages "${requirements[@]}"
    fi
    # Types, against the code of Odoo. attr-defined is off because a class that inherits
    # a model does not get its fields. mypy goes apart so that Odoo does not load it.
    pip3 install --quiet --target /tmp/mypy --break-system-packages mypy==2.5.0
    mkdir /tmp/core
    ln -s "$(python3 -c "import odoo; print(list(odoo.__path__)[0])")" /tmp/core/odoo
    (cd /mnt/extra-addons && PYTHONPATH=/tmp/mypy MYPYPATH=/tmp/core python3 -m mypy \
      --explicit-package-bases --follow-imports=silent --ignore-missing-imports \
      --disable-error-code=attr-defined --exclude /migrations/ --cache-dir=/dev/null \
      ${MODULES//,/ })
    /entrypoint.sh odoo --addons-path "$ADDONS" -d test -i "$MODULES" --test-enable \
      --test-tags "/${MODULES//,/,/}" --stop-after-init
  '

# Odoo ends well when it skips a module it cannot install: count the installed ones
installed="$(docker exec "$id" psql -U odoo -d test -tAc "select count(*)
  from ir_module_module
  where state = 'installed' and name = any(string_to_array('$modules', ','))")"
if [ "$installed" != "$count" ]; then
  echo "ERROR: $installed of $count modules were installed." >&2
  exit 1
fi
echo "OK: $count modules installed and tested."
