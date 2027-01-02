#!/usr/bin/env python3
"""Tests what the template promises without running Odoo: what it generates, what
pre-commit accepts and stops, and the update. Needs copier, git and pre-commit.

Usage: tests/test_template.py
"""

import re
import sys
import unittest

from common import TEMPLATE, TemplateCase, add_module, commit, output, replace, run

VERSIONS = ("18.0", "19.0", "20.0")
PO = """# Translation of Odoo Server.
msgid ""
msgstr "Content-Type: text/plain; charset=UTF-8\\n"

#. module: sample
#. odoo-python
#: code:addons/sample/models/sample.py:0
msgid "Hello %(name)s"
msgstr "Hola %(name)s"
"""
DUPLICATE = """
#. module: sample
#: model:ir.model,name:sample.model_sample
msgid "Hello %(name)s"
msgstr "Buenas %(name)s"
"""
WRONG_FILES = {
    "views/unused.xml": '<?xml version="1.0" encoding="utf-8"?>\n<odoo/>\n',
    "views/wrong.xml": '<?xml version="1.0" encoding="utf-8"?>\n<odoo><record>\n',
    "i18n/es_AR.po": PO + DUPLICATE,
    "static/src/js/wrong.js": "export const wrong = missing + 1;\n",
    "static/src/scss/wrong.scss": ".o_wrong { color: red;\n",
    "static/description/index.html": "<div><p>Wrong</div>\n</b>\n",
    "data/wrong.json": '{"a": \n',
    "data/wrong.yml": "a: [1\n",
    "conflict.txt": "<<<<<<< HEAD\na\n=======\nb\n>>>>>>> other\n",
    "wrong.py": 'eval("1")\n',
}
# With what Odoo defines: its globals and its SCSS functions
GOOD_FILES = {
    "views/good.xml": '<?xml version="1.0" encoding="utf-8" ?>\n<odoo>\n'
                      '    <record model="res.partner" id="good" />\n</odoo>\n',
    "i18n/es_AR.po": PO,
    "static/src/js/good.js": "export const now = luxon.DateTime.now();\n",
    "static/src/scss/good.scss": ".o_good {\n    font-size: o-to-rem(14px);\n}\n",
    "static/description/index.html": "<p>Good</p>\n",
}


class TestTemplate(TemplateCase):
    def pre_commit(self, repo):
        run("git", "add", "-A", cwd=repo)
        return output("pre-commit", "run", "--all-files", cwd=repo)

    def assert_accepted(self, repo):
        status, log = self.pre_commit(repo)
        self.assertEqual(0, status, log)

    def assert_stopped(self, repo, reason):
        status, log = self.pre_commit(repo)
        self.assertNotEqual(0, status, f"not stopped: {reason}")
        self.assertIn(reason, log)

    def test_template_uses_the_actions_of_the_repository(self):
        """Dependabot only updates the ones of the repository."""
        own, generated = (set(re.findall(r"uses: (.+)", (TEMPLATE / path).read_text()))
                          for path in (".github/workflows/ci.yml",
                                       "template/.github/workflows/ci.yml.jinja"))
        self.assertTrue(generated)
        self.assertLessEqual(generated, own)

    def test_create_uses_the_answers(self):
        for version in VERSIONS:
            with self.subTest(version):
                repo = self.new_repo(version, version, "-d", "org_name=Acme Corp")
                self.assertIn(
                    f'odoo_version={version} -d "org_name=Acme Corp" gh:Flujen/odoo-module',
                    (repo / "README.md").read_text())
                self.assertIn(f"FROM odoo:{version}\n",
                              (repo / ".github/Dockerfile").read_text())
                self.assert_accepted(repo)
                add_module(repo, "sample", version, "Acme Corp")
                self.assert_accepted(repo)

    def test_without_modules_there_is_nothing_to_test(self):
        """And it does not need Docker."""
        repo = self.new_repo("repo", "19.0")
        status, log = output(sys.executable, ".github/test.py", cwd=repo)
        self.assertEqual((0, "No modules yet: nothing to test.\n"), (status, log))

    def test_pre_commit_stops_another_author(self):
        repo = self.new_repo("repo", "19.0")
        add_module(repo, "sample", "19.0", "Someone")
        self.assert_stopped(repo, "manifest-required-author")

    def test_pre_commit_stops_missing_type_hints(self):
        repo = self.new_repo("repo", "19.0")
        module = add_module(repo, "sample", "19.0")
        (module / "untyped.py").write_text("def wrong():\n    return 1\n")
        self.assert_stopped(repo, "ANN201")

    def test_pre_commit_stops_what_is_wrong_outside_python(self):
        """All in one repository, to start pre-commit only once."""
        repo = self.new_repo("repo", "19.0")
        module = add_module(repo, "sample", "19.0")
        for name, content in WRONG_FILES.items():
            path = module / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        replace(module / "__manifest__.py", '"installable"',
                '"data": ["views/wrong.xml"],\n    "installable"')
        # The libraries of others are left as they are
        library = module / "static/lib/other/other.js"
        library.parent.mkdir(parents=True)
        library.write_text("var a=1;b=c")

        status, log = self.pre_commit(repo)
        self.assertNotEqual(0, status)
        for reason in ("file-not-used", "xml-syntax-error", "po-duplicate-message-definition",
                       "'missing' is not defined", "wrong.scss: SyntaxError",
                       "index.html: SyntaxError", "wrong.json: Failed to json decode",
                       'in "sample/data/wrong.yml"',
                       "conflict.txt:1: Merge conflict string", "S307"):
            self.assertIn(reason, log)
        self.assertEqual("var a=1;b=c", library.read_text())

    def test_pre_commit_accepts_what_is_right_outside_python(self):
        repo = self.new_repo("repo", "19.0")
        module = add_module(repo, "sample", "19.0")
        for name, content in GOOD_FILES.items():
            path = module / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        replace(module / "__manifest__.py", '"installable"',
                '"data": ["views/good.xml"],\n    "installable"')
        self.assert_accepted(repo)

    def test_pre_commit_leaves_the_answers_of_a_module(self):
        repo = self.new_repo("repo", "19.0")
        answers = add_module(repo, "sample", "19.0") / ".copier-answers.yml"
        answers.write_text("_commit: v0.2.0\nodoo_version: '19.0'\n")
        before = answers.read_text()
        self.assert_accepted(repo)
        self.assertEqual(before, answers.read_text())

    def test_requirements_come_from_the_manifests(self):
        repo = self.new_repo("repo", "19.0")
        manifest = add_module(repo, "sample", "19.0") / "__manifest__.py"
        requirements = repo / "requirements.txt"
        replace(manifest, '"depends": ["base"],',
                '"depends": ["base"],\n'
                '    "external_dependencies": {"python": ["pyfiglet>=1.0"]},')
        self.assert_stopped(repo, "requirements.txt changed")
        self.assertIn("pyfiglet>=1.0", requirements.read_text().splitlines())
        self.assert_accepted(repo)

        # A module that is not installable needs nothing
        replace(manifest, '"installable": True', '"installable": False')
        self.pre_commit(repo)
        self.assertFalse(requirements.exists())
        # One written by hand is left alone while the manifests declare nothing
        requirements.write_text("by-hand\n")
        self.pre_commit(repo)
        self.assertEqual("by-hand\n", requirements.read_text())

    def test_update_keeps_the_changes_of_the_repository(self):
        """From the last published version to the current content."""
        last = run("git", "describe", "--tags", "--abbrev=0", cwd=TEMPLATE,
                   capture_output=True, text=True).stdout.strip()
        versions = self.work / "versions"
        run("git", "clone", "--quiet", str(TEMPLATE), str(versions))
        run("git", "rm", "-r", "--quiet", "template", "copier.yml", cwd=versions)
        run("cp", "-R", f"{self.src}/template", f"{self.src}/copier.yml", str(versions))
        with open(versions / "template/.gitignore", "a") as file:
            file.write("added-by-the-next-version\n")
        commit(versions)
        run("git", "tag", "v999.0.0", cwd=versions)

        repo = self.work / "repo"
        run("copier", "copy", "--defaults", "--quiet", "--vcs-ref", last, str(versions),
            str(repo))
        run("git", "init", "--quiet", "-b", "19.0", cwd=repo)
        for name, line in (("README.md", "A note."), ("repos.txt", "OCA/server-env")):
            with open(repo / name, "a") as file:
                file.write(f"{line}\n")
        commit(repo)
        run("copier", "update", "--defaults", "--quiet", cwd=repo)

        for name, expected in ((".copier-answers.yml", "_commit: v999.0.0"),
                               (".gitignore", "added-by-the-next-version"),
                               ("README.md", "A note."), ("repos.txt", "OCA/server-env")):
            self.assertIn(expected, (repo / name).read_text())
        # What the template no longer brings is removed
        self.assertEqual(
            {path.name for path in (self.src / "template/.github").iterdir()},
            {path.name + (".jinja" if path.name in ("test.py", "Dockerfile") else "")
             for path in (repo / ".github").iterdir()})
        status, log = output("git", "grep", "-nE", "^(<<<<<<<|>>>>>>>) ", cwd=repo)
        self.assertEqual(1, status, log)


if __name__ == "__main__":
    unittest.main(verbosity=2)
