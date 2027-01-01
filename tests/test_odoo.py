#!/usr/bin/env python3
"""Generates repositories with sample modules and runs their .github/test.py in Odoo, as
their CI does: what it accepts and what it stops. Needs copier, git and Docker.

Usage: tests/test_odoo.py 19.0
"""

import os
import shutil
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
EXTENDED_MODEL = """from odoo import models


class Partner(models.Model):
    _inherit = "res.partner"

    def address_get(self, adr_pref: list[str] | None = None) -> dict[str, int]:
        return super().address_get(adr_pref)
"""
# What test_lint finds: an inverse without index and a method with another signature
LINT_MODEL = """from odoo import fields, models


class Line(models.Model):
    _name = "{name}.line"
    _description = "Line"

    partner_id = fields.Many2one("res.partner")


class Partner(models.Model):
    _inherit = "res.partner"

    {name}_ids = fields.One2many("{name}.line", "partner_id")

    def address_get(self) -> dict:
        return super().address_get()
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

    def add_lint_faults(self, module):
        (module / "__init__.py").write_text("from . import models\n")
        (module / "models.py").write_text(LINT_MODEL.format(name=module.name))
        (module / "tests/test_forgotten.py").write_text("")
        (module / "static/src").mkdir(parents=True)
        (module / "static/src/wrong.js").write_text("_t(`Hello ${name}`);\n")

    def test_accepts_a_good_repository(self):
        # "sample" needs a module of a repository that needs another one
        lib = self.remote("lib", "lib_dep")
        # The faults of others are not stopped: they cannot be fixed here
        self.add_lint_faults(lib / "lib_dep")
        # Already in the image, so nothing is downloaded
        (lib / "requirements.txt").write_text("python-stdnum\n")
        commit(lib)
        base = self.remote("base", "base_dep", depends="lib_dep")
        (base / "repos.txt").write_text("# A comment\n\nFlujen/lib\n")
        commit(base)
        append(self.repo / "repos.txt", "Flujen/base\n")
        sample = self.add("sample", depends="base_dep")

        append(sample / "tests/__init__.py", "from . import test_browser\n")
        # mypy does not know the method that it extends
        (sample / "__init__.py").write_text("from . import models\n")
        (sample / "models.py").write_text(EXTENDED_MODEL)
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
        shutil.rmtree(untested / "tests")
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
        self.add_lint_faults(self.add("lint"))

        status, log = self.check()
        self.assertEqual(1, status, log[-6000:])
        problems = log.partition("ERROR: the tests do not pass:")[2]
        expected = ["untested ran no tests", "test_skipped : not today",
                    "something broke", "Module wrong_demo demo data"]
        if VERSION != "20.0":  # it no longer gives this warning
            expected.append("no access rules in module no_access")
        expected.append("`lint/static/src/wrong.js`")
        if VERSION != "18.0":  # its test_lint does not check them
            expected += ["test_forgotten.py never imported", "lint.line.partner_id needs index",
                         "(module='lint', model='res.partner', method='address_get')"]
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
