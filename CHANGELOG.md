# Changelog

Versions follow [SemVer](https://semver.org/). A published tag never moves.

## v0.3.0 - 01-01-2027

- pre-commit also checks JavaScript with ESLint, and XML, CSV and translations with the hooks
  of OCA. Prettier gives the format of Odoo to JavaScript, SCSS, XML, HTML, JSON and YAML.
- General hooks: spaces, line endings, merge conflicts, and valid XML, JSON and YAML.
- ruff also orders the imports, updates old syntax and stops `eval`. Its rules are in
  `ruff.toml`, and the lines are of 100 columns. Updating reformats the modules.
- `test.py` also runs four checks of `test_lint`, a module of Odoo: forgotten test files,
  changed signatures, inverses without index and wrong JavaScript translations.
- mypy no longer stops a typed method that calls `super()` of one that Odoo defines, nor the
  relations in 18.0.
- `examples/v0.2.0/mi-repo`: the same repository made with v0.2.0, with tests in both modules.

## v0.2.0 - 01-01-2027

- `.github/test.py` replaces `.github/test.sh`. `update` removes the old one.
- The tests with a browser run: until now Odoo skipped them without failing. `.github/Dockerfile`
  adds Chromium to the official image.
- Every module needs tests: it fails when one ran none, or skipped any.
- It also fails when Odoo gives an error, or a warning that names a module, such as a model
  without access rights.
- The demo data is installed in 19.0 and 20.0 too, and it fails when it is wrong.
- A module with `"installable": False` is not tested, instead of making the run fail.
- The README explains how to adopt an existing repository.
- The template's own tests are written in Python instead of Bash.
- `examples/v0.1.0/mi-repo`: a repository made with the template, with two modules,
  a module of another repository and a Python library.

## v0.1.0 - 12-31-2026

- First version. A generated repository holds its `README.md`, `.gitignore`, checks, CI
  and Copier answers. It asks for the name, the Odoo version and the author.
- pre-commit runs ruff and pylint-odoo. Type hints are required in every function (`Any`
  is allowed). The answers file of each module is left out, and so is the pylint-odoo
  warning about the `installable` key that `odoo-module` writes.
- `.github/test.sh` checks the types with mypy, installs the modules in the official Odoo
  image and runs their tests. The CI runs it and it also works on the computer. It fails
  when a module cannot be installed.
- mypy does not report a field or method that does not exist, and does not check
  relations.
- pre-commit writes `requirements.txt` from the `external_dependencies` of the manifests.
- `repos.txt` lists the repositories whose modules are needed. The tests clone them, and
  the ones they list, only to test. They must be public.
- The generated `README.md` gives the `odoo-module` command with the values of the
  repository.
- The template is published under the MIT license. Its own CI tests the update from the
  last tag, and its Odoo test works on 18.0.
