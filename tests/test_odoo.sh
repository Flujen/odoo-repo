#!/usr/bin/env bash
# Generates a repository with a sample module and runs its tests in Odoo, as its CI does.
# Needs copier and Docker.
# Usage: tests/test_odoo.sh 19.0
set -euo pipefail

version="${1:?Usage: tests/test_odoo.sh <Odoo version>}"
template="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
source "$template/tests/fixture.sh"

# Copied without .git to test the current content and not the last tag
mkdir "$work/src"
cp -R "$template/copier.yml" "$template/template" "$work/src/"
copier copy --defaults --quiet -d odoo_version="$version" "$work/src" "$work/repo"
module "$work/repo/sample" "$version"

# Dependencies on other repositories, one of them through another, served from disk
remote() {
  module "$work/remotes/Flujen/$1.git/$2" "$version"
  (cd "$work/remotes/Flujen/$1.git" && git init --quiet -b "$version")
}
commit() {
  (cd "$work/remotes/Flujen/$1.git" && git add -A &&
    git -c user.name=test -c user.email=test@example.com commit --quiet -m test)
}
remote lib lib_dep
# Already in the image, so nothing is downloaded
echo 'python-stdnum' >"$work/remotes/Flujen/lib.git/requirements.txt"
commit lib
remote base base_dep
sed -i.bak 's/"base"/"lib_dep"/' "$work/remotes/Flujen/base.git/base_dep/__manifest__.py"
rm "$work/remotes/Flujen/base.git/base_dep/__manifest__.py.bak"
echo 'Flujen/lib' >"$work/remotes/Flujen/base.git/repos.txt"
commit base
sed -i.bak 's/"base"/"base_dep"/' "$work/repo/sample/__manifest__.py"
rm "$work/repo/sample/__manifest__.py.bak"
echo 'Flujen/base' >>"$work/repo/repos.txt"
export REPOS_URL="file://$work/remotes"
chmod -R a+rX "$work"

bash "$work/repo/.github/test.sh" 2>&1 | tee "$work/log"
# A run with no tests also passes: make sure the sample one ran
grep -q 'TestSample' "$work/log"
grep -q 'Requirement already satisfied: python-stdnum' "$work/log"

# A wrong type has to fail
printf 'def wrong() -> int:\n    return "x"\n' >"$work/repo/sample/wrong.py"
chmod a+r "$work/repo/sample/wrong.py"
if bash "$work/repo/.github/test.sh" >"$work/log" 2>&1; then
  echo "ERROR: a wrong type passed" && exit 1
fi
grep -q 'Incompatible return value' "$work/log"
rm "$work/repo/sample/wrong.py"

# A module that cannot be installed has to fail
sed -i.bak 's/"base_dep"/"base_dep", "missing_module"/' "$work/repo/sample/__manifest__.py"
rm "$work/repo/sample/__manifest__.py.bak"
if bash "$work/repo/.github/test.sh" >"$work/log" 2>&1; then
  echo "ERROR: a module that cannot be installed passed" && exit 1
fi
echo "OK Odoo $version"
