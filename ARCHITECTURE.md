# Architecture

The policies of a Flujen module repository, how the template applies them and why. To use it,
read the [README](README.md); to change it, [CONTRIBUTING](CONTRIBUTING.md).

## Purpose

Give every repository of Odoo modules the same rules and the checks that enforce them, and
keep both up to date.

It aims to be practical, quick and flexible rather than to fit every case: few files, and
ready-made tools before own code.

It does not:

- Create modules: [odoo-module](https://github.com/Flujen/odoo-module) does.
- Run Odoo for work, or install anything on a server. A third template, `odoo-env`, is planned
  for that.

## Policies

A policy is enforced by a check, not by memory. Nothing is merged with a check failing.

| Policy                                                   | Who checks it                            |
| -------------------------------------------------------- | ---------------------------------------- |
| One branch per Odoo version, named after it              | The CI runs on that branch               |
| Each module is a folder in the root                      | `test.py` only looks there               |
| Every module has tests, and all of them run              | `test.py`                                |
| No test file is forgotten (19.0 and later)               | `test.py`, with `test_lint` of Odoo      |
| Methods keep the signature of the one they extend        | `test.py`, with `test_lint` of Odoo      |
| The inverse of a One2many has an index (19.0 and later)  | `test.py`, with `test_lint` of Odoo      |
| Tests with a browser run like the rest                   | `test.py`                                |
| Every module installs, with its demo data                | `test.py`                                |
| No Odoo errors, nor warnings about a module              | `test.py`                                |
| Every function has type hints, and they are right        | ruff and mypy                            |
| One format for all the code, the one of Odoo             | ruff and Prettier                        |
| JavaScript without evident errors                        | ESLint                                   |
| XML and CSV are valid, and every file is in the manifest | oca-checks-odoo-module                   |
| Translations are valid and have no duplicates            | oca-checks-po                            |
| Author, license and version as agreed in the manifest    | pylint-odoo                              |
| Python libraries are declared in the manifest            | `requirements.py` writes the list        |
| A private repository depends on public ones, never the reverse | `test.py` clones without credentials |

"Nothing is merged" depends on the GitHub settings of each repository: the template cannot
protect a branch.

## Map

| Path                     | What it holds                                                 |
| ------------------------ | ------------------------------------------------------------- |
| `copier.yml`             | The questions: name, Odoo version and author                  |
| `template/`              | The files of a repository. Only the ones in `.jinja` are rendered |
| `tests/test_template.py` | Tests of what it generates, pre-commit and the update         |
| `tests/test_odoo.py`     | Runs the generated `test.py` in Odoo                          |
| `tests/common.py`        | What both use                                                 |
| `examples/`              | Repositories generated with published versions, to read       |

## How it works

In a generated repository there are two moments:

1. **On each commit**, pre-commit runs `requirements.py`, ruff, pylint-odoo, the hooks
   of OCA, Prettier, ESLint and some general ones. It takes seconds.
2. **On each pull request**, and on the branch of the version, the CI runs pre-commit again
   and `test.py`. It is the same script a person runs on the computer.

`test.py`, in order:

1. Finds the installable modules. Without any, it ends well.
2. Clones the repositories of `repos.txt`, and the ones they list.
3. Builds the image: the official one, plus mypy, pylint and Chromium.
4. Starts a PostgreSQL just for this run, and removes it at the end.
5. Checks the types, installs the modules and runs their tests.
6. Reads the log. Odoo ends well in many cases that are not: a module without tests, a browser
   that does not start, or wrong demo data.
7. Runs four checks of `test_lint`, the module Odoo uses to check its own code. The faults of
   the modules of others are ignored: they cannot be fixed here.

## Decisions

| Decision                                  | Why                                                                                      |
| ----------------------------------------- | ---------------------------------------------------------------------------------------- |
| A module without tests fails              | Without them nobody knows whether it works, and that misleads in production              |
| A skipped test fails                      | Odoo skips the browser tests when the browser does not start, and the run looks fine      |
| Scripts in Python, standard library only  | The language of the modules, and nothing to install to run them                          |
| The official Odoo image                   | The closest to what will run                                                             |
| Chromium through Playwright               | Ubuntu has no package that works in a container. Its version fixes the one of the browser, on Intel and ARM |
| `repos.txt` and not submodules            | A module says what it needs, not where it comes from. Pinning versions belongs to the environment |
| ESLint, Prettier and the hooks of OCA     | The tools of Odoo and OCA, so their rules and examples apply here                        |
| The style of Odoo and not the one of OCA  | The modules live next to its code: 4 spaces and 100 columns                              |
| Only four checks of `test_lint`           | The rest takes minutes, fails on Odoo itself, or another tool already does it            |
| No license file                           | Each module declares its own                                                             |

## Known limits

- mypy does not report a field or method that does not exist, nor checks relations.
- In 20.0 Odoo no longer warns about a model without access rights, so nothing reports it.
- JavaScript unit tests run only if a Python test of the module opens them.
- ESLint does not know whether an import of Odoo exists, nor Prettier whether a variable of
  SCSS does: only a test with a browser shows it.
- In 18.0 `test_lint` does not look for forgotten tests nor missing indexes.
- A missing translation is not reported, nor one that changes a variable such as `%(name)s`: the
  hook of OCA only looks at it with a mark that Odoo no longer writes. Odoo shows the original
  text instead.
- The modules are tested from a new database: updating an existing one, and its migrations, is
  not tested.
- The other repositories are cloned at the end of their branch, so a change there can break
  the tests here.
