# mi-repo

Odoo 19.0 modules by Flujen. Each module is a folder in the root, and
this branch is `19.0`.

## Setup

Once per clone:

```bash
pipx install pre-commit && pipx install copier
```

```bash
pre-commit install
```

From then on every commit checks:

- **Python**: ruff and pylint-odoo. Every function needs type hints.
- **JavaScript**: ESLint.
- **Format** of JavaScript, SCSS, XML, HTML, JSON and YAML: Prettier, with the style of Odoo.
- **XML, CSV, translations and the files of each module**: the hooks of OCA.
- **Any file**: spaces, line endings and merge conflicts.

Libraries of others go in `static/lib`, which nothing checks.

Some problems are fixed on the spot: review the change, add it and commit again.

Creating modules needs Copier 9.8 or later.

## New module

From the root, with the technical name as the last word:

```bash
copier copy -d odoo_version=19.0 -d "org_name=Flujen" gh:Flujen/odoo-module new_module
```

## Tests

**Every module needs tests**, and nothing is merged if one fails.

```bash
python3 .github/test.py
```

It checks the types with mypy, installs every module in the official `odoo:19.0`
image, with demo data, and runs its tests. Needs Docker and git. The CI runs the same on every
pull request. The first time it builds an image with a browser, which takes a few minutes and
5 GB of disk.

It fails if:

- A test fails, or a type is wrong.
- A module ran no tests, or one was skipped: a skipped test proves nothing.
- A module cannot be installed, or its demo data is wrong.
- Odoo gives an error, or a warning that names a module.
- Its own checks find a fault in a module: a test file that nobody imports, a method that
  changes the signature of the one it extends, a One2many whose inverse has no index, or a
  JavaScript translation with `${}` inside.

A module with `"installable": False` is not tested.

Tests with a browser are normal Odoo tests: a class of `HttpCase` that uses `start_tour` or
`browser_js`. JavaScript unit tests run only if one of those opens them.

mypy knows the type of the plain fields, but not of relations, and it does not report a
field or method that does not exist: only the tests do.

## Dependencies

A module declares what it needs in its `__manifest__.py`, not where it comes from:

```python
"depends": ["sale", "server_environment"],
"external_dependencies": {"python": ["pyfiglet>=1.0"]},
```

- **Python libraries:** use the name they have on PyPI; a version range is allowed. pre-commit
  writes `requirements.txt` from the manifests: commit it and do not edit it.
- **Modules of other repositories:** list the repository in `repos.txt`, as `owner/name`.
  It must be public: a private repository may depend on a public one, never the reverse.
  Its `19.0` branch is used, and its own `repos.txt` is followed.

The tests clone those repositories only to test: installing them in a server is the job of
the environment.

## Update from the template

With your changes committed:

```bash
copier update
```
