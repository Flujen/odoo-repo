# odoo-repo

[![CI](https://github.com/Flujen/odoo-repo/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Flujen/odoo-repo/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Flujen/odoo-repo)](https://github.com/Flujen/odoo-repo/releases)

[Copier](https://copier.readthedocs.io/) template for a repository of Odoo 18.0, 19.0 and
20.0 modules, one branch per Odoo version.

Needs Copier 9.6 or later.

**Status:** tested on the three Odoo versions. v1.0.0 will come after using it in a real
repository. See the [changelog](CHANGELOG.md).

A repository made with it asks the same of every module: type hints, tests that run, a browser
included, and declared dependencies. The CI stops what does not comply. The policies, how it
works and why: [ARCHITECTURE](ARCHITECTURE.md). To change it: [CONTRIBUTING](CONTRIBUTING.md).

## Create a repository

```bash
copier copy gh:Flujen/odoo-repo my-repo
```

```bash
cd my-repo && git init -b 19.0 && git add -A && pre-commit install
```

Name the branch after the version you chose.

## What it brings

| File                          | What it does                                   |
| ----------------------------- | ---------------------------------------------- |
| `README.md`                   | Setup, new modules and tests                   |
| `.pre-commit-config.yaml`     | The checks of each commit                      |
| `ruff.toml`                   | Rules for Python                               |
| `eslint.config.cjs`           | Rules for JavaScript                           |
| `prettier.config.cjs`         | Format of JavaScript, SCSS, XML, HTML and data |
| `.github/workflows/ci.yml`    | The same checks, and the tests                 |
| `.github/test.py`             | mypy, the tests and Odoo's checks, with Docker |
| `.github/Dockerfile`          | The image for the tests: Odoo and a browser    |
| `.github/requirements.py`     | Writes `requirements.txt` from the manifests   |
| `repos.txt`                   | Repositories whose modules are needed          |
| `.gitignore`                  |                                                |
| `.copier-answers.yml`         | What `copier update` needs                     |

Modules are created with [odoo-module](https://github.com/Flujen/odoo-module). It brings
no environment: running Odoo is not the job of a module repository. Modules and repository
declare their dependencies; getting them onto a server belongs to the environment.

## Adopt an existing repository

In a new branch, with everything committed:

```bash
copier copy --overwrite gh:Flujen/odoo-repo .
```

It **replaces** the files in the table that already exist, except `repos.txt`; the modules are
not touched. Review it with `git diff` and recover what you want to keep. Delete by hand the
configuration of other tools and the old workflows, and then run `pre-commit run --all-files`
and `python3 .github/test.py` to see what the modules lack.

The first run formats most files: commit that alone, so that the other changes can be reviewed.

## Update a repository

With your changes committed:

```bash
copier update
```

It merges the changes of the template with yours. `repos.txt` and the modules are not touched.

## License

[MIT](LICENSE). It covers the template: what it generates is yours, under the license you
choose, without this notice.
