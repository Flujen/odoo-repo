# mi-repo

Odoo 19.0 modules by Flujen. Each module is a folder in the root, and
this branch is `19.0`.

## Setup

Once per clone:

```bash
pipx install pre-commit
```

```bash
pre-commit install
```

From then on every commit runs ruff and pylint-odoo. Every function needs type hints.

## New module

From the root, with the technical name as the last word:

```bash
copier copy -d odoo_version=19.0 -d "org_name=Flujen" gh:Flujen/odoo-module new_module
```

## Tests

```bash
bash .github/test.sh
```

It checks the types with mypy, installs every module in the official `odoo:19.0`
image and runs its tests. Needs Docker. The CI runs the same on every pull request.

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
