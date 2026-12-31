# odoo-repo

[Copier](https://copier.readthedocs.io/) template for a repository of Odoo 18.0, 19.0 and
20.0 modules, one branch per Odoo version.

Needs Copier 9.6 or later.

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
| `.pre-commit-config.yaml`     | ruff, with type hints required, pylint-odoo    |
| `.github/workflows/ci.yml`    | The same checks, and the tests                 |
| `.github/test.sh`             | mypy, then the tests in Odoo, with Docker      |
| `.github/requirements.py`     | Writes `requirements.txt` from the manifests   |
| `repos.txt`                   | Repositories whose modules are needed          |
| `.gitignore`                  |                                                |
| `.copier-answers.yml`         | What `copier update` needs                     |

Modules are created with [odoo-module](https://github.com/Flujen/odoo-module). It brings
no environment: running Odoo is not the job of a module repository. Modules and repository
declare their dependencies; getting them onto a server belongs to the environment.

## Update a repository

```bash
copier update
```

## Developing the template

```bash
tests/test_template.sh
```

To run the tests of a generated repository in Odoo, with Docker:

```bash
tests/test_odoo.sh 19.0
```

Copier uses the last tag. To publish a version: run the tests, write the change in
[CHANGELOG.md](CHANGELOG.md), push the commit, wait for CI and only then create the tag.

## License

[MIT](LICENSE). It covers the template: what it generates is yours, under the license you
choose, without this notice.
