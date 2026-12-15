# CLAUDE.md

## Project

GoPay's Python SDK (`gopay` on PyPI) — a thin wrapper over the GoPay Payments REST API (https://doc.gopay.com). Managed with Poetry (>= 2.0; metadata lives in the standard `[project]` table, Poetry-specific settings in `[tool.poetry]`); supports Python 3.9–3.15 (`requires-python = ">=3.9,<4.0"` in `pyproject.toml`, CI matrix 3.10–3.15 on `ubuntu-latest`, 3.9 on `ubuntu-24.04` (setup-python has no 3.9 build for 26.04) and on Windows, 3.9 jobs pin Poetry 2.2.1 because Poetry 2.3+ needs Python >= 3.10; keep the matrix, the `Programming Language :: Python :: 3.x` classifiers and the Docker services in `compose.yaml` / `PY_VERSIONS` in `Makefile` in sync). The matrix runs Ruff, Pyright and the unit tests; the `integration` job runs unit + integration tests once (Ubuntu, Python 3.14) with coverage (Markdown summary in the job summary, `coverage.xml` artifact), and the `audit` job runs `pip-audit` over the locked runtime and dev dependencies (Python 3.14).

## Commands

```bash
poetry install                       # install deps incl. dev group
poetry run pytest tests/             # run all tests (adds --cov=gopay --cov-branch automatically)
poetry run pytest tests/unit/        # offline unit tests only
poetry run pytest tests/integration/ # integration tests against the GoPay sandbox
poetry run pytest tests/ --log-cli-level=INFO   # also stream logs live (API responses logged by tests)
poetry run pytest tests/integration/test_api_payment.py::TestPayments::test_create_payment   # single test
poetry run ruff check .                                                           # lint (E, F, I, UP; config in pyproject.toml)
poetry run ruff check . --fix                                                     # apply safe lint fixes (incl. import sorting)
poetry run ruff format --check .                                                  # check formatting (CI)
poetry run ruff format .                                                          # format code
poetry run pyright                                                                # type check (config in pyproject.toml; gopay/ is strict)
poetry run pre-commit install                                                     # once: install git hook (ruff check/format, pyright, basic file checks)
poetry run pre-commit run --all-files                                             # run all hooks over the repo
```

Docker alternative (host needs only Docker + make): `compose.yaml` (service per Python version, `py39` … `py315`, images built from `docker/Dockerfile`) driven by the `Makefile`; `make help` lists targets, `make check` runs what CI runs (lint, format check, Pyright, pip-audit, unit tests on every version), single-version targets take `PY=3.x` (default 3.14). Containers run as the host user (`HOST_UID`/`HOST_GID`, not `UID`, which is read-only in bash); Poetry virtualenvs and caches live in the `cache` volume (`POETRY_VIRTUALENVS_IN_PROJECT=false`), so Python versions don't share a `.venv`. Python 3.9 image pins Poetry 2.2.1 like CI. `make hooks` writes a plain `.git/hooks/pre-commit` calling `docker compose run` (the hook from `pre-commit install` points at the container's Python). Keep `PY_VERSIONS` in the Makefile and the services in `compose.yaml` in sync with the CI matrix.

Pre-commit hooks for Ruff and Pyright are `repo: local` and run via `poetry run`, so tool versions come from `poetry.lock` — don't switch them to the upstream mirror repos (that would pin versions twice). Tests are intentionally not a hook (integration tests hit the network).

pytest runs with `filterwarnings = ["error"]`, `--strict-markers`, `--strict-config` and `xfail_strict = true`: any warning fails the run (use `pytest.deprecated_call()` / `pytest.warns()` where a warning is expected), and a known bug marked `xfail` must be unmarked once fixed.

### Unit and integration tests

- `tests/unit/` runs offline. An autouse `transport` fixture (`tests/unit/fakes.py`, `FakeTransport`) replaces `requests.request`, records every request and answers with queued responses (`transport.queue(...)`, `transport.queue_token(...)`; a valid token and `200 {}` by default, an `Exception` in the queue is raised). Constructing `ApiClient` (and therefore `GoPay` / `gopay.payments(...)`) requests an OAuth token in `__post_init__`, so the token request is always the first recorded one; use `transport.api_requests` / `transport.last` for the rest. New SDK behavior (endpoints, headers, config) gets a unit test here.
- `tests/integration/` calls the real GoPay sandbox: `pytest-dotenv` loads `tests/.sandbox.env` (`GOID`, `CLIENT_ID`, `CLIENT_SECRET`, `GATEWAY_URL`) and fixtures in `tests/integration/conftest.py` build a real client. Several tests assert against hardcoded sandbox payment IDs and their expected states/errors, and tests that create payments create real sandbox payments. Check responses with the helpers in `tests/integration/assertions.py` (`assert_succeeded`, `assert_api_error`, `assert_payment_created`), not just `"errors" not in response.json`.

## Architecture

Request flow is layered across four modules:

1. **`gopay/__init__.py` → `payments(config, services)`** — the public entry point. Normalizes camelCase config keys (`clientId`, `gatewayUrl`, …) to snake_case, validates via the Pydantic model `GopayConfig` (`gopay/models.py`, `extra="forbid"`, so unknown config keys raise), then builds `GoPay` and wraps it in `Payments`.
2. **`gopay/payments.py` → `Payments`** — one method per API endpoint; just maps to `gopay.call(method, path, content_type, body, params)`. `create_payment` injects default `target` (from `goid`) and `lang`. New endpoints go here.
3. **`gopay/api.py` → `GoPay`** — normalizes `gateway_url` to `scheme://host/api`, builds the `ApiClient` from config + optional `services` (`logger`, `cache`), and sets default headers (Accept, User-Agent, Accept-Language derived from `language`).
4. **`gopay/http.py` → `ApiClient`** — handles OAuth2 client-credentials token (cached via `AbstractCache`, key = `client_id-gateway_url-scope`, treated as expired after 30 min), sends via `requests`, and returns a `Response` dataclass. Form vs. JSON body is chosen by `ContentType`.

Key behavioral contract: **the SDK never raises on API/network errors.** `send_request` catches `requests.RequestException` and returns `Response(status_code=0)`; callers check `response.success` (`status_code < 400`). Preserve this when changing HTTP code.

Pluggable services (`gopay/services.py`): `AbstractCache` (`get_token`/`set_token`, default in-memory `DefaultCache`) and a logger callable `(Request, Response) -> Any` (default logs via `logging.debug`).

`gopay/enums.py` holds the API enums (currencies, swift codes, payment instruments, token scopes, languages, `ContentType`, `QrCodeFormat`, …).

## Conventions / gotchas

- Version lives in two places: `pyproject.toml` (`[project].version`) and `gopay/utils.py` (`VERSION`, used in the default User-Agent). Bump both together.
- Dev dependencies may need per-Python constraints when a fix drops old Pythons: `pytest` is `^9.0.3` on 3.10+ and `^8.3.3` on 3.9, transitive `filelock` is constrained separately for 3.10 and 3.11+ (one locked entry would otherwise cover a Python it does not support). After changing them, `pip-audit` must stay clean for the CI audit Python.
- `DEFAULT_TIMEOUT` (3600 s) is defined in `gopay/models.py` and reused by `api.py`/`http.py`.
- `Response.has_succeed()` is deprecated in favor of the `success` property; `Payments.get_embedjs_url` is a property, not a method.
- When adding an API method, also update the "Available methods" table in `README.md`.
- Commit messages follow Conventional Commits (https://www.conventionalcommits.org): `type(scope): description GPY030-xx` — the Jira issue always at the end of the subject (`feat`, `fix`, `docs`, `test`, `refactor`, `build`, `ci`, `chore`; `!` + `BREAKING CHANGE:` footer for breaking changes). Older commits use the `GPY030-xx: ...` prefix instead. See `CONTRIBUTING.md`.
- Record changes in `CHANGELOG.md` under `## Unreleased` (short past-tense bullets, same style as the PHP SDK's changelog): `### SDK users` for anything that affects code using the SDK or what users read (runtime behavior, types, logged data, runtime dependencies, package metadata, README, examples), `### Development` for the rest (CI, tests, tooling, dev dependencies, CONTRIBUTING).
- Ruff infers its target version from `requires-python`, so don't set `target-version` in `[tool.ruff]`; Pyright's `pythonVersion` is set explicitly and must track the lower bound. `keep-runtime-typing = true` is deliberate: Pydantic evaluates annotations at runtime, so `Optional[X]` must not become `X | None` while 3.9 is supported.
- `pyproject.toml` keeps the `License :: OSI Approved :: MIT License` classifier next to `license = "MIT"` on purpose (for tools that read only classifiers); Poetry warns it's deprecated — that warning is expected.
- `# fmt: off` / `# fmt: on` blocks in `gopay/api.py` and `gopay/services.py` keep `# pyright: ignore` comments on the line Pyright reports; don't remove them.
