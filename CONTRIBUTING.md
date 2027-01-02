# Contributing

How to change, test and publish the template. To understand it first, read
[ARCHITECTURE](ARCHITECTURE.md).

Everything in the repository is written in English, and the tests in Python.

## Test

Needs Copier, git, pre-commit and, for the second one, Docker:

```bash
tests/test_template.py
tests/test_odoo.py 19.0
```

- `test_template.py` checks what is generated, what pre-commit accepts and stops, and the
  update from the last published version.
- `test_odoo.py` runs the generated `.github/test.py` on a good repository and on others with
  one thing wrong, and checks that it stops them.

Both use the files as they are, without committing. The CI runs them in each pull request and
on `main`, the second one in 18.0, 19.0 and 20.0.

## Change a policy

1. Write it in the table of [ARCHITECTURE](ARCHITECTURE.md#policies), with what checks it. If
   nothing can, it is advice and belongs in the generated `README.md`.
2. Add the check to `template/`.
3. Add a test with a module that breaks it. A check without one may stop working unnoticed.
4. Explain it in `template/README.md.jinja`, for who works in the repository.

A new policy can make the CI of existing repositories fail when they update: say so in the
changelog.

## Update the tools

The versions are fixed in `template/.pre-commit-config.yaml.jinja` (the hooks) and
`template/.github/Dockerfile.jinja` (mypy, pylint, Playwright and websocket-client). Dependabot only
updates the actions of this repository: `test_template.py` fails until the same change is made by
hand in `template/.github/workflows/ci.yml.jinja`.

## Publish a version

Copier uses the highest tag, so a change reaches nobody until it is published. A published tag
never moves. Changes to documentation, tests or examples need no version.

1. In the pull request, write the change in [CHANGELOG.md](CHANGELOG.md) under the new version
   and its date.
2. Merge it and wait for the CI on `main`.
3. Tag that commit and create the release with the text of the changelog:

   ```bash
   git switch main && git pull
   git tag -a v0.2.0 -m v0.2.0 && git push origin v0.2.0
   gh release create v0.2.0 --verify-tag --title v0.2.0 --notes "..."
   ```
