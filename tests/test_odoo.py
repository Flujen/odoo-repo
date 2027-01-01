#!/usr/bin/env python3
"""Generates repositories with sample modules and runs their .github/test.py in Odoo, as
their CI does: what it accepts and what it stops. Needs copier, git and Docker.

Usage: tests/test_odoo.py 19.0
"""

import os
import sys
import unittest

from common import TemplateCase, add_module, commit, output, replace, run

VERSION = ""
BROWSER_TEST = """from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestBrowser(HttpCase):
    def test_login_page(self) -> None:
        self.browser_js("/web/login", "console.log('test successful')")
"""
SKIPPED_TEST = """
    def test_skipped(self) -> None:
        self.skipTest("not today")
"""
ERROR_TEST = """
    def test_error(self) -> None:
        logging.getLogger(__name__).error("something broke")
"""
FAILING_TEST = """
    def test_wrong(self) -> None:
        self.assertEqual(1, 2)
"""
MODEL = """from odoo import fields, models


class NoAccess(models.Model):
    _name = "no.access"
    _description = "No access"

    name = fields.Char()
"""


def append(path, text):
    with open(path, "a") as file:
        file.write(text)


class TestOdoo(TemplateCase):
    def setUp(self):
        super().setUp()
        self.repo = self.new_repo("repo", VERSION)

    def add(self, name, **options):
        return add_module(self.repo, name, VERSION, **options)

    def check(self):
        run("chmod", "-R", "a+rX", str(self.work))
        environment = {**os.environ, "REPOS_URL": f"file://{self.work}/remotes"}
        status, log = output(sys.executable, ".github/test.py", cwd=self.repo,
                             env=environment)
        return status, log

    def remote(self, name, module, **options):
        """A repository to depend on, served from disk."""
        remote = self.work / f"remotes/Flujen/{name}.git"
        add_module(remote, module, VERSION, **options)
        run("git", "init", "--quiet", "-b", VERSION, cwd=remote)
        return remote

    def test_accepts_a_good_repository(self):
        # "sample" needs a module of a repository that needs another one
        lib = self.remote("lib", "lib_dep")
        # Already in the image, so nothing is downloaded
        (lib / "requirements.txt").write_text("python-stdnum\n")
        commit(lib)
        base = self.remote("base", "base_dep", depends="lib_dep")
        (base / "repos.txt").write_text("# A comment\n\nFlujen/lib\n")
        commit(base)
        append(self.repo / "repos.txt", "Flujen/base\n")
        sample = self.add("sample", depends="base_dep")

        append(sample / "tests/__init__.py", "from . import test_browser\n")
        (sample / "tests/test_browser.py").write_text(BROWSER_TEST)
        # Not installable: it must not be installed, nor counted as a problem
        old = self.add("old", depends="missing_module")
        replace(old / "__manifest__.py", '"installable": True', '"installable": False')

        status, log = self.check()
        self.assertEqual(0, status, log[-6000:])
        for expected in ("old is not installable: left out.",
                         "Requirement already satisfied: python-stdnum",
                         "Browser version: Chrome/",
                         "OK: 1 modules installed and tested."):
            self.assertIn(expected, log)

    def test_stops_what_odoo_lets_pass(self):
        """Odoo ends well in all of these. They go together to start it only once."""
        untested = self.add("untested")
        for path in (untested / "tests").iterdir():
            path.unlink()
        append(self.add("skipped") / "tests/test_sample.py", SKIPPED_TEST)
        logs = self.add("logs_error") / "tests/test_sample.py"
        logs.write_text("import logging\n\n" + logs.read_text() + ERROR_TEST)
        demo = self.add("wrong_demo")
        replace(demo / "__manifest__.py", '"installable"',
                '"demo": ["demo.xml"],\n    "installable"')
        (demo / "demo.xml").write_text(
            '<odoo><record id="a" model="res.partner"><field name="nope">a</field>'
            "</record></odoo>\n")
        no_access = self.add("no_access")
        (no_access / "__init__.py").write_text("from . import models\n")
        (no_access / "models.py").write_text(MODEL)

        status, log = self.check()
        self.assertEqual(1, status, log[-6000:])
        problems = log.partition("ERROR: the tests do not pass:")[2]
        expected = ["untested ran no tests", "test_skipped : not today",
                    "something broke", "Module wrong_demo demo data"]
        if VERSION != "20.0":  # it no longer gives this warning
            expected.append("no access rules in module no_access")
        for text in expected:
            self.assertIn(text, problems)

    def test_stops_a_failing_test(self):
        append(self.add("sample") / "tests/test_sample.py", FAILING_TEST)
        status, log = self.check()
        self.assertEqual(1, status, log[-6000:])
        self.assertIn("FAIL: TestSample.test_wrong", log)

    def test_stops_a_module_that_cannot_be_installed(self):
        self.add("sample", depends="missing_module")
        status, log = self.check()
        self.assertEqual(1, status, log[-6000:])
        self.assertIn("missing_module", log)

    def test_stops_a_wrong_type(self):
        (self.add("sample") / "wrong.py").write_text('def wrong() -> int:\n    return "x"\n')
        status, log = self.check()
        self.assertEqual(1, status, log[-6000:])
        self.assertIn("Incompatible return value", log)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    VERSION = sys.argv.pop(1)
    unittest.main(verbosity=2)
