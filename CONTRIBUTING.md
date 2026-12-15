# Contributing to GoPay's Python SDK

Contributions are very much appreciated! Send a
[pull request](https://github.com/gopaycommunity/gopay-python-api/pulls) or open an
[issue](https://github.com/gopaycommunity/gopay-python-api/issues). Record changes in
[CHANGELOG.md](CHANGELOG.md) under `## Unreleased`: in `### SDK users` what affects
code using the SDK (behavior, types, dependencies, README, examples), in
`### Development` the rest (CI, tests, tooling).

## Commit messages

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org):
`<type>(<optional scope>): <description> <Jira issue>`, the Jira issue always at the
end of the subject, e.g. `fix(http): redact credentials passed to logger GPY030-36`.
Common types are `feat`, `fix`, `docs`, `test`, `refactor`, `build`, `ci` and
`chore`; a breaking change is marked with `!` after the type/scope and a
`BREAKING CHANGE:` footer.

## Development

### In Docker (nothing to install but Docker and make)

`compose.yaml` has a service per supported Python version (`py39` … `py315`) with
Poetry, pip-audit and git, driven by the `Makefile`. Files are written as your user,
virtualenvs and caches live in a Docker volume, not in the project.

```bash
make setup               # first run: build images, poetry install, pre-commit hook in Docker
make help                # list all targets
make check               # what CI runs: lint, format check, Pyright, pip-audit, unit tests on 3.9–3.15
make test-unit PY=3.9    # single-version targets use Python 3.14 unless PY is given
make test-integration    # integration tests against the GoPay sandbox
make coverage            # all tests, HTML report in htmlcov/ and coverage.xml
make format              # apply Ruff fixes and formatting
make shell               # bash in the container
```

`make hooks` installs a pre-commit hook that runs pre-commit in Docker (it replaces a
hook installed by `pre-commit install`). `make clean` removes the containers, the
cache volume and the images.

### Locally

The project is managed with [Poetry](https://python-poetry.org) (2.0 or newer).
Install the dependencies and the git pre-commit hook, which runs the same Ruff and
Pyright checks as CI:

```bash
poetry install
poetry run pre-commit install
poetry run pre-commit run --all-files   # optional: run all hooks over the repo
```

## Tests

```bash
poetry run pytest tests/unit/           # unit tests, offline
poetry run pytest tests/integration/    # integration tests against the GoPay sandbox
poetry run pytest tests/                # both, with code coverage
poetry run pytest tests/ --log-cli-level=INFO   # also print API responses live
```

- **Unit tests** (`tests/unit/`) replace the HTTP transport with a fake one that records
  the sent requests and returns prepared responses, so they need no network and no
  credentials.
- **Integration tests** (`tests/integration/`) call the GoPay sandbox with the
  credentials from `tests/.sandbox.env` (`GOID`, `CLIENT_ID`, `CLIENT_SECRET`,
  `GATEWAY_URL`). Tests that create payments create real sandbox payments, some tests
  rely on existing sandbox payments in a known state.

Any warning fails the test run. Logs of a test (including API responses) are shown
only when the test fails.

## CI

CI runs on every pull request and on every push to `master`.
GitHub Actions run Ruff, Pyright and the unit tests on every supported Python version
(3.9–3.15, Python 3.9 also on Windows). Integration tests run once, on Ubuntu with
Python 3.14, together with code coverage (summary in the job summary, `coverage.xml`
as an artifact). Dependencies are checked for known vulnerabilities with
[`pip-audit`](https://github.com/pypa/pip-audit).
