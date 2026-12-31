#!/usr/bin/env bash
# Generates a repository per version, runs its checks and updates it. Needs copier and
# pre-commit.
set -euo pipefail

template="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
source "$template/tests/fixture.sh"
commit() { git -c user.name=test -c user.email=test@example.com commit --quiet -m "$1"; }

# Copied without .git to test the current content and not the last tag
mkdir "$work/src"
cp -R "$template/copier.yml" "$template/template" "$work/src/"

for version in 18.0 19.0 20.0; do
  echo "=== Odoo $version"
  dst="$work/repo-$version"
  copier copy --defaults --quiet -d odoo_version="$version" -d org_name="Acme Corp" \
    "$work/src" "$dst"
  grep -q "odoo_version=$version -d \"org_name=Acme Corp\" gh:Flujen/odoo-module" "$dst/README.md"
  grep -q "odoo:$version" "$dst/.github/test.sh"
  bash -n "$dst/.github/test.sh"
  # Without modules the tests end well and do not need Docker
  bash "$dst/.github/test.sh" | grep -q 'No modules yet'
  module "$dst/sample" "$version" "Acme Corp"
  printf "_commit: v0.2.0\nodoo_version: '%s'\n" "$version" >"$dst/sample/.copier-answers.yml"
  cp "$dst/sample/.copier-answers.yml" "$work/answers"
  (
    cd "$dst"
    git init --quiet -b "$version"
    git add -A
    pre-commit run --all-files
    diff "$work/answers" sample/.copier-answers.yml
    # The checks have to stop a module of another author
    module other "$version" "Someone"
    git add -A
    if pre-commit run --all-files >"$work/log"; then
      echo "ERROR: the other author was not stopped" && exit 1
    fi
    grep -q 'manifest-required-author' "$work/log"
    rm -rf other
    # And a function without type hints
    printf 'def wrong():\n    return 1\n' >sample/untyped.py
    git add -A
    if pre-commit run --all-files >"$work/log"; then
      echo "ERROR: the function without type hints was not stopped" && exit 1
    fi
    grep -q 'ANN201' "$work/log"
    rm sample/untyped.py
    git add -A
    # requirements.txt comes from the manifests of the installable modules
    sed -i.bak 's/"depends": \["base"\],/"depends": ["base"],\
    "external_dependencies": {"python": ["pyfiglet>=1.0"]},/' sample/__manifest__.py
    rm sample/__manifest__.py.bak
    git add -A
    if pre-commit run --all-files >"$work/log"; then
      echo "ERROR: the new requirements.txt did not stop the commit" && exit 1
    fi
    grep -qx 'pyfiglet>=1.0' requirements.txt
    git add -A
    pre-commit run --all-files
    sed -i.bak 's/"installable": True/"installable": False/' sample/__manifest__.py
    rm sample/__manifest__.py.bak
    git add -A
    pre-commit run --all-files >/dev/null || true
    test ! -e requirements.txt
    # A file written by hand is left alone while the manifests declare nothing
    echo 'by-hand' >requirements.txt
    git add -A
    pre-commit run --all-files >/dev/null || true
    grep -qx 'by-hand' requirements.txt
  )
done

echo "=== Update a repository"
# From the last tag when there is one, with the current content on top of it
if last="$(git -C "$template" describe --tags --abbrev=0 2>/dev/null)"; then
  git clone --quiet "$template" "$work/versions"
  rm -rf "$work/versions/copier.yml" "$work/versions/template"
  cp -R "$work/src/copier.yml" "$work/src/template" "$work/versions/"
else
  last=v0.0.1
  cp -R "$work/src" "$work/versions"
  (cd "$work/versions" && git init --quiet && git add -A && commit first && git tag "$last")
fi
(
  cd "$work/versions"
  echo "added-by-the-next-version" >>template/.gitignore
  git add -A
  commit next
  git tag --force v999.0.0 >/dev/null
)
dst="$work/update"
copier copy --defaults --quiet --vcs-ref "$last" "$work/versions" "$dst"
(
  cd "$dst"
  git init --quiet -b 19.0
  echo 'A note of the repository.' >>README.md
  echo 'OCA/server-env' >>repos.txt
  git add -A
  commit first
  copier update --defaults --quiet --vcs-ref v999.0.0
  grep -q 'v999.0.0' .copier-answers.yml
  grep -q 'added-by-the-next-version' .gitignore
  grep -q 'A note of the repository.' README.md
  grep -qx 'OCA/server-env' repos.txt
  if grep -rnE '^(<<<<<<<|>>>>>>>) ' . --exclude-dir=.git; then exit 1; fi
)
echo "OK template"
