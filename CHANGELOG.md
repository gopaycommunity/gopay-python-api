# Changelog

## Unreleased

- Fixed `Response.success` (and deprecated `has_succeed()`) returning `True` for `status_code` 0, a request that could not be sent (network error, timeout) is no longer reported as successful
- Logger gets copies of the request with the `Authorization` header value masked (`Bearer ***`) and of the OAuth token response with `access_token` masked, the sent request and returned response are unchanged
- Fixed the OAuth token request and response being logged twice
- Fixed API calls sent with `Authorization: Bearer None` when no access token could be obtained, the endpoint is no longer called and the response of the failed token request is returned (as in the PHP SDK)
- `capture_authorization()` and the OAuth token request send the HTTP method uppercase (`POST`) like the other endpoints
- `send_request` no longer adds the `Authorization` header to the caller's `Request.headers` dict
- Added Pyright static type checking, `gopay` checked in strict mode, tests and examples in standard mode, run in CI
- Added type annotations to the SDK (`JSONDict` alias for request bodies and query parameters, `Response.json` typed as `Any` because `get_history_of_refunds` returns a JSON array), public signatures are unchanged
- Package ships type information (`py.typed`, PEP 561)
- Fixed type of `AbstractCache.get_token()` to `AccessToken | None` and of `scope` in `ApiClient` and `AccessToken` to `TokenScope | str` to match actual values (no runtime change)
- Replaced Black, isort and flake8 with Ruff (lint and formatting), checked in CI
- Applied Ruff formatting to SDK sources, tests and examples (formatting only), the commit is listed in `.git-blame-ignore-revs`
- Added pre-commit hooks (Ruff, Pyright and basic file checks)
- CI tests also on Python 3.13, 3.14 and 3.15, `actions/checkout` and `actions/setup-python` bumped to v7
- CI tests also on Windows with Python 3.9
- CI runs Python 3.9 on Ubuntu 24.04, `ubuntu-latest` (26.04) has no Python 3.9 build, Python 3.9 jobs use Poetry 2.2.1 (Poetry 2.3+ requires Python 3.10)
- Added Dependabot for GitHub Actions and pip dependencies
- CI workflow restricted to read-only repository permissions (`permissions: contents: read`)
- CI runs on push only to `master` (pull requests are tested by the `pull_request` event), so commits in a pull request are no longer tested twice
- `pyproject.toml` migrated to the standard `[project]` table (PEP 621), Poetry 2.0 or newer is required for development; package contents and metadata unchanged except `License-Expression: MIT` instead of `License: MIT`
- Added Python version classifiers 3.9–3.15
- README: `create_payment` defaults described, validation section and logger section updated to match the SDK
- Fixed examples: numeric `goid` (a non-numeric one fails config validation), `response.success` instead of deprecated `has_succeed()`
- Moved development, test and CI documentation from `README.md` (shown on PyPI) to `CONTRIBUTING.md`
- Added CLAUDE.md
- Added Docker development environment: `compose.yaml` with a service per supported Python version (3.9–3.15) with Poetry, pip-audit and git, driven by a `Makefile` (`make setup` for the first run, `make check` runs what CI runs, `make hooks` installs a pre-commit hook running in Docker), so no Python is needed on the host
- Refreshed `poetry.lock` (dev environment only, dependency ranges unchanged): Python 3.10+ now locks pydantic 2.14 whose `pydantic-core` ships wheels for Python 3.14 and 3.15, Python 3.9 keeps the last compatible versions (pydantic 2.13)
- Removed unused runtime dependency `tomli`
- Replaced dev dependency `pytest-coverage` (an empty alias package) with `pytest-cov` directly
- Removed `deprecated` from dev dependencies, it is already a runtime dependency
- pytest fails on any warning, rejects unknown markers and config keys, treats unexpectedly passing xfail tests as failures and measures branch coverage
- Test logs (API responses) are shown only for failed tests, `--log-cli-level=INFO` streams them live
- Split tests into offline unit tests (`tests/unit`) and integration tests against the GoPay sandbox (`tests/integration`)
- Added unit tests with a fake HTTP transport: URL and headers, JSON and form bodies, every endpoint, `create_payment` defaults, config conversion and validation, token request, caching and renewal, network errors and custom logger and cache
- Integration tests check status codes, error names and codes and response content (created payment matches the request, recurrence and preauthorization, card details, payment instruments, refund history, CSV account statement) instead of only the absence of an `errors` key
- CI runs unit tests in the Python version matrix and integration tests against the GoPay sandbox once (Ubuntu, Python 3.14) with a coverage summary and `coverage.xml` artifact
- Added dependency security audit (`pip-audit`) to CI
- Enabled QR payment integration tests (QR payments now work in the sandbox), they check the decoded PNG/SVG code, bank details and an unknown payment, added integration tests for `get_payment_instruments_all` and `capture_authorization_partial`; missing sandbox credentials fail integration tests with a clear message
- README: replaced the dead Travis CI badge with GitHub Actions, `has_succeed()` with `success` in the example, fixed `Response` and logger signature descriptions and the cache example for Python 3.9, added `custom_user_agent`, `get_qr_payment` and `get_history_of_refunds`, added Development section (tests and CI)
- Updated pytest to 9 on Python 3.10+ (fixes CVE-2025-71176, Python 3.9 stays on pytest 8) and `filelock` on Python 3.11+ to fix known advisories (dev dependencies only)
- Updated sandbox test data (account statement date range, on-demand recurrence payment ID)
- README: minimum Python version fixed to 3.9, Pydantic mentioned as a required dependency, added local development instructions

## 2.3.1

- Request timeout defaults to 3600 seconds and must be a positive integer
- Network errors no longer raise, `Response` with `status_code` 0 is returned instead
- Missing `access_token` in the OAuth response no longer raises
- Bumped `requests` from 2.32.3 to 2.32.4

## 2.3.0

- Added QR payment feature (`Payments.get_qr_payment()`, `QrCodeFormat` enum)

## 2.2.6

- Added bank swifts `REVOLUT_LT`, `BANK365_SK`

## 2.2.5

- Added bank swift `PARTNERS_BANK` (`PTBNCZPP`)

## 2.2.4

- Added QR payment swift (`QR_PAYMENT`)

## 2.2.3

- Fixed SDK version lookup failing in the installed package (missing `pyproject.toml`)

## 2.2.2

- Added default `User-Agent` with SDK version
- Added `custom_user_agent` config option

## 2.2.1

- Migrated to Pydantic V2 (`pydantic` ^2.8.2)
- Dropped Python 3.8
- Updated dev dependencies and CI workflows

## 2.2.0

- Added history of refunds
- Added BNPL payment method
- Added `BnplType` enum

## 2.1.0

- Added configurable request timeout (#22)
- Fixed codes of `Language.ESTONIAN` and `Language.SLOVENIAN`
- CI tests also on Python 3.12
- Bumped `requests`, `urllib3`, `certifi`, `idna` and `black`

## 2.0.1

- Fixed URL of the embed JS for the inline gateway (#16)
- Added Card ID tests

## 2.0.0

Major refactor of the SDK. Basic usage stays the same, but there are backward incompatible changes:

- Removed the `isProductionMode` config option, use `gateway_url` instead
- Removed the `timeout` config option
- Renamed many parameters (e.g. `payments.get_status(id_payment=1234)` is now `payments.get_status(payment_id=1234)`), positional parameters keep working
- Snake case is preferred in the config, camelCase still works
- Config is validated with Pydantic, undocumented options raise an error
- `Response.has_succeed()` deprecated in favor of the `Response.success` property
- Default services moved to `gopay.services` as `DefaultCache` and `default_logger`
- Removed methods no longer available in GoPay (e.g. SuperCASH)
- Added Card ID methods
- Project moved to `pyproject.toml` and Poetry, tests migrated to pytest

## v1.2.0

- Added SuperCASH batch features

## v1.0.0

- Call every API method without validation
- Cache access token
- Log HTTP communication
