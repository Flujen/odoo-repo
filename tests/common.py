"""What both tests use."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent
TEST = """from odoo.tests import TransactionCase


class TestSample(TransactionCase):
    def test_installed(self) -> None:
        # 18.0 runs the test before marking the module as installed
        state = self.env.ref("base.module_{name}").state
        self.assertIn(state, ("installed", "to install"))
"""


def run(*command, cwd=None, **options):
    # Without input, an unexpected question fails instead of waiting for an answer
    return subprocess.run(command, cwd=cwd, check=True, stdin=subprocess.DEVNULL, **options)


def output(*command, cwd=None, **options):
    """Runs a command that may fail. Returns its exit code and everything it shows."""
    result = subprocess.run(
        command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", **options)
    return result.returncode, result.stdout


def commit(repo, message="test"):
    git = ("git", "-c", "user.name=test", "-c", "user.email=test@example.com",
           "-c", "commit.gpgsign=false")
    run(*git, "add", "-A", cwd=repo)
    run(*git, "commit", "--quiet", "--no-verify", "-m", message, cwd=repo)


def replace(path, old, new):
    text = path.read_text()
    assert old in text, f"{path.name} has no {old!r}"
    path.write_text(text.replace(old, new))


def add_module(repo, name, version, author="Flujen", depends="base"):
    """Writes the smallest module that passes every check."""
    module = repo / name
    (module / "tests").mkdir(parents=True)
    (module / "__manifest__.py").write_text(f"""{{
    "name": "Sample",
    "version": "{version}.1.0.0",
    "author": "{author}",
    "website": "https://github.com/Flujen",
    "license": "LGPL-3",
    "depends": ["{depends}"],
    "installable": True,
}}
""")
    (module / "README.rst").write_text("Sample\n======\n")
    (module / "__init__.py").write_text("")
    (module / "tests/__init__.py").write_text("from . import test_sample\n")
    (module / "tests/test_sample.py").write_text(TEST.format(name=name))
    return module


class TemplateCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name).resolve()
        # Copied without .git to test the current content and not the last tag
        self.src = self.work / "src"
        shutil.copytree(TEMPLATE / "template", self.src / "template")
        shutil.copy(TEMPLATE / "copier.yml", self.src)

    def new_repo(self, name, version, *options):
        repo = self.work / name
        run("copier", "copy", "--defaults", "--quiet", "-d", f"odoo_version={version}",
            *options, str(self.src), str(repo))
        run("git", "init", "--quiet", "-b", version, cwd=repo)
        return repo
