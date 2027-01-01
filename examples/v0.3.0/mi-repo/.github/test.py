"""Checks the types of every module of this repository, installs them in Odoo
19.0, runs their tests, the ones with a browser too, and some checks of Odoo.

The CI runs it, and it also works on your computer. Needs Docker and git. The
repositories of repos.txt, all public, are cloned just for the test.

Usage: python3 .github/test.py
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ODOO_VERSION = "19.0"
ROOT = Path(__file__).resolve().parent.parent
REPOS_URL = os.environ.get("REPOS_URL", "https://github.com")

# The checks of test_lint, a module of Odoo, that no other tool does. Only these: all of them
# take minutes, and Odoo itself does not pass some. 18.0 has neither the first nor the last.
LINT = ("TestTestHoles", "TestLintOverrideSignatures", "TestJsTranslations", "TestIndex")
LINT_START = "Checks of test_lint:"

# Runs inside the image. mypy does not see what a class inherits from a model: attr-defined
# would report its fields, and misc every super() of its methods. var-annotated asks 18.0 for
# the type of every relation.
SCRIPT = """
set -e
for file in /mnt/extra-addons/requirements.txt /mnt/repos/*/requirements.txt; do
  if [ -f "$file" ]; then pip3 install --user --break-system-packages -r "$file"; fi
done
mkdir /tmp/core
ln -s "$(python3 -c 'import odoo; print(list(odoo.__path__)[0])')" /tmp/core/odoo
(cd /mnt/extra-addons && PYTHONPATH=/opt/lint MYPYPATH=/tmp/core python3 -m mypy \\
  --explicit-package-bases --follow-imports=silent --ignore-missing-imports \\
  --disable-error-code=attr-defined --disable-error-code=misc \\
  --disable-error-code=var-annotated --exclude /migrations/ --cache-dir=/dev/null \\
  ${MODULES//,/ })
/entrypoint.sh odoo --addons-path "$ADDONS" -d test -i "$MODULES" --test-enable \\
  --test-tags "/${MODULES//,/,/}" --stop-after-init "$@"
echo "$LINT_START"
# It also checks what the modules depend on, so only the log tells if the fault is here
PYTHONPATH=/opt/lint /entrypoint.sh odoo --addons-path "$ADDONS" -d test -i test_lint \\
  --test-tags "$LINT" --stop-after-init || true
"""


def run(*command: str) -> None:
    subprocess.run(command, check=True)


def quiet(*command: str) -> bool:
    """Runs a command that may fail, without showing anything."""
    return subprocess.run(command, capture_output=True).returncode == 0


def find_modules() -> list[str]:
    modules = []
    for manifest in sorted(ROOT.glob("*/__manifest__.py")):
        name = manifest.parent.name
        data = ast.literal_eval(manifest.read_text(encoding="utf-8"))
        if data.get("installable", True):
            modules.append(name)
        else:
            print(f"{name} is not installable: left out.")
    return modules


def read_repos(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    repos = [line.split()[0] for line in lines if line.strip()]
    return [repo for repo in repos if not repo.startswith("#")]


def clone_repos(folder: Path) -> list[Path]:
    """Clones the repositories of repos.txt, and of their own repos.txt."""
    queue = read_repos(ROOT / "repos.txt")
    clones: dict[str, Path] = {}
    for repo in queue:
        if repo in clones:
            continue
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            sys.exit(f"ERROR: repos.txt: write owner/name, not {repo}")
        clones[repo] = folder / str(len(clones))
        command = ["git", "clone", "--quiet", "--depth", "1", "--branch", ODOO_VERSION]
        command += [f"{REPOS_URL}/{repo}.git", str(clones[repo])]
        environment = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        if subprocess.run(command, env=environment).returncode:
            sys.exit(
                f"ERROR: cannot clone the {ODOO_VERSION} branch of {repo}.\n"
                "repos.txt is for public repositories that have that branch."
            )
        queue += read_repos(clones[repo] / "repos.txt")
    return list(clones.values())


def run_odoo(name: str, modules: list[str], clones: list[Path]) -> tuple[int, str]:
    """Shows the log while it runs. Returns the exit code and the log."""
    command = ["docker", "run", "--rm", "--init", "--network", name]
    command += ["-v", f"{ROOT}:/mnt/extra-addons:ro"]
    addons = ["/mnt/extra-addons"]
    for clone in clones:
        addons.append(f"/mnt/repos/{clone.name}")
        command += ["-v", f"{clone}:{addons[-1]}:ro"]
    for variable in ("HOST=db", "USER=odoo", "PASSWORD=odoo"):
        command += ["-e", variable]
    command += ["-e", f"MODULES={','.join(modules)}"]
    command += ["-e", f"ADDONS={','.join(addons)}"]
    command += ["-e", f"LINT={','.join(f'/test_lint:{check}' for check in LINT)}"]
    command += ["-e", f"LINT_START={LINT_START}"]
    command += [f"odoo-test:{ODOO_VERSION}", "bash", "-c", SCRIPT, "bash"]
    # 18.0 loads the demo data by default; later versions have to be asked
    if ODOO_VERSION != "18.0":
        command.append("--with-demo")
    log = []
    with subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    ) as process:
        for line in process.stdout or ():
            print(line, end="", flush=True)
            log.append(line)
    return process.returncode, "".join(log)


def defined_here(field: str) -> bool:
    """Whether a file of this repository adds "model.field"."""
    model, _, name = field.rpartition(".")
    for path in ROOT.glob("*/**/*.py"):
        text = path.read_text(encoding="utf-8")
        if re.search(rf"_(name|inherit)\s*=.*[\"']{re.escape(model)}[\"']", text) and (
            re.search(rf"\b{name}\s*=\s*fields\.", text)
        ):
            return True
    return False


def find_lint_problems(log: str, modules: list[str]) -> list[str]:
    """Only the ones of this repository, not of what its modules depend on."""
    if not re.search(r"odoo\.tests\.stats: test_lint: [1-9]\d* tests", log):
        return ["the checks of test_lint did not run"]
    names = "|".join(modules)
    ours = rf"/mnt/extra-addons/|`({names})/static/|FAIL: .*\(module='({names})'"
    problems = []
    for line in log.splitlines():
        index = re.match(r"(\S+) \(inverse of (\S+)\)$", line)
        if index and any(defined_here(field) for field in index.groups()):
            problems.append(f"{index[1]} needs index=True: {index[2]} searches by it")
        elif re.search(ours, line) and re.search(r" ERROR |^(- |AssertionError)", line):
            problems.append(line)
    return problems


def find_problems(status: int, log: str, modules: list[str]) -> list[str]:
    """Odoo ends well in many cases that are not: the log tells."""
    if status:
        return [f"it ended with code {status}"]
    log, _, lint_log = log.partition(f"\n{LINT_START}\n")
    names = "|".join(modules)
    # Wrong demo data, or a model without access rights, only give a WARNING
    problems = [
        line
        for line in log.splitlines()
        if re.search(rf" (ERROR|CRITICAL) | WARNING .*\b({names})\b", line)
    ]
    # Odoo skips the tests with a browser when the browser does not start
    problems += re.findall(r"odoo\.addons\.\S+ (skipped .*)", log)
    for module in modules:
        if not re.search(rf"odoo\.tests\.stats: {module}: [1-9]\d* tests", log):
            problems.append(f"{module} ran no tests: every module needs them")
    return problems + find_lint_problems(lint_log, modules)


def main() -> str | None:
    modules = find_modules()
    if not modules:
        print("No modules yet: nothing to test.")
        return None
    name = f"odoo-test-{os.getpid()}"
    with tempfile.TemporaryDirectory() as folder:
        clones = clone_repos(Path(folder).resolve())
        # The user inside the image has to read them
        run("chmod", "-R", "a+rX", folder)
        run("docker", "build", "--tag", f"odoo-test:{ODOO_VERSION}", f"{ROOT}/.github")
        try:
            run("docker", "network", "create", name)
            database = ["--name", name, "--network", name, "--network-alias", "db"]
            for variable in ("USER=odoo", "PASSWORD=odoo", "DB=postgres"):
                database += ["-e", f"POSTGRES_{variable}"]
            run("docker", "run", "-d", *database, "postgres:17")
            ready = ("docker", "exec", name, "pg_isready", "-h", "127.0.0.1")
            for _ in range(60):
                if quiet(*ready, "-U", "odoo"):
                    break
                time.sleep(1)
            status, log = run_odoo(name, modules, clones)
        finally:
            quiet("docker", "rm", "-f", "-v", name)
            quiet("docker", "network", "rm", name)
    problems = find_problems(status, log, modules)
    if problems:
        return "\n".join(["", "ERROR: the tests do not pass:", *problems])
    print(f"OK: {len(modules)} modules installed and tested.")
    return None


if __name__ == "__main__":
    sys.exit(main())
