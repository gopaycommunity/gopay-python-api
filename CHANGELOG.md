# Changelog

## 2.4.0

### SDK users

- Fixed `Response.success` (and deprecated `has_succeed()`) returning `True` for `status_code` 0, a request that could not be sent (network error, timeout) is no longer reported as successful
- Fixed API calls sent with `Authorization: Bearer None` when no access token could be obtained, the endpoint is no longer called and the response of the failed token request is returned (as in the PHP SDK); a successful token response without a usable `access_token` (missing, null, empty or not a string) is returned with `status_code` 0 instead of being reported as success
- Logger gets copies of the request with the `Authorization` header value masked (`Bearer ***`) and of the OAuth token response with `access_token` masked (a token response body that is not a JSON object is logged as `***`), the sent request and returned response are unchanged; the token request is no longer logged twice
- `send_request` no longer adds the `Authorization` header to the caller's `Request.headers` dict
- `capture_authorization()` and the OAuth token request send the HTTP method uppercase (`POST`) like the other endpoints
- Completed type annotations and ship them (`py.typed`, PEP 561), no runtime change: `JSONDict` alias for request bodies and query parameters, `Response.json` typed as `Any` instead of `dict` (`get_history_of_refunds` returns a JSON array), `AbstractCache.get_token()` returns `AccessToken | None`, `scope` in `ApiClient` and `AccessToken` is `TokenScope | str`
- Removed unused runtime dependency `tomli`
- Added Python version classifiers 3.9–3.15
- README matches the SDK: minimum Python 3.9, Pydantic as a dependency, `goid` as int, `custom_user_agent`, `get_qr_payment`, `get_history_of_refunds`, `create_payment` defaults, `Response` fields, `success` instead of `has_succeed()`, logger signature and credential masking, cache example for Python 3.9, GitHub Actions badge instead of Travis CI; development documentation moved to `CONTRIBUTING.md`
- Fixed examples: numeric `goid` (a non-numeric one fails config validation), `response.success` instead of deprecated `has_succeed()`

#### Upgrade notes

- Wrong credentials: API calls return the OAuth token error (`403`, `AUTH_WRONG_CREDENTIALS`, error code 202) instead of the endpoint's error for `Bearer None` (`403`, `AUTH`, error code 200); a network error while obtaining the token returns `status_code` 0
- A request that could not be sent (`status_code` 0) is no longer `success`, code handling network errors in the `success` branch moves to the failure branch
- `tomli` is no longer installed with `gopay`, add it to your own dependencies if you import it
- With `py.typed`, mypy checks calls into the SDK: e.g. a `TypedDict` payload is not accepted as `dict[str, Any]`, enum parameters (`Currency`, `QrCodeFormat`) expect the enum, not a plain string (no runtime change)
- A custom logger gets copies of the request and response with credentials masked, not the sent request and returned response objects

### Development

- Replaced Black, isort and flake8 with Ruff (lint and formatting, the reformatting commit is listed in `.git-blame-ignore-revs`) and added Pyright (`gopay` strict, tests and examples standard), both run in CI and in pre-commit hooks (with basic file checks)
- CI tests Python 3.9–3.15 (3.9 on Ubuntu 24.04 and Windows with Poetry 2.2.1, `ubuntu-latest` has no 3.9 build), runs unit tests in the matrix and integration tests once (Ubuntu, Python 3.14) with a coverage summary and `coverage.xml` artifact, audits locked dependencies with `pip-audit`, uses read-only permissions (`contents: read`) and `actions/*` v7, runs on push only to `master` (pull requests are tested by the `pull_request` event)
- Added Dependabot for GitHub Actions and pip dependencies
- Added Docker development environment: `compose.yaml` with a service per supported Python version (3.9–3.15) with Poetry, pip-audit and git, driven by a `Makefile` (`make setup` for the first run, `make check` runs what CI runs, `make hooks` installs a pre-commit hook running in Docker), so no Python is needed on the host
- `pyproject.toml` migrated to the standard `[project]` table (PEP 621), Poetry 2.0 or newer is required for development; package contents and metadata unchanged except `License-Expression: MIT` instead of `License: MIT`
- Dev dependencies: `pytest-cov` instead of the empty alias package `pytest-coverage`, `deprecated` removed (already a runtime dependency), pytest 9 on Python 3.10+ (fixes CVE-2025-71176, 3.9 stays on pytest 8) and `filelock` on 3.11+ for known advisories, `poetry.lock` refreshed (pydantic 2.14 with wheels for Python 3.14 and 3.15 on 3.10+, 2.13 on 3.9)
- Split tests into offline unit tests (`tests/unit`, a fake HTTP transport; every endpoint, headers and bodies, config, token request, caching and renewal, network errors, logger and cache) and integration tests against the GoPay sandbox (`tests/integration`), which check status codes, error names and codes and response content instead of only the absence of an `errors` key
- Enabled QR payment integration tests (QR payments now work in the sandbox), added integration tests for `get_payment_instruments_all` and `capture_authorization_partial`, re-enabled the card token and active card tests with a new sandbox card, updated sandbox test data; missing sandbox credentials fail integration tests with a clear message
- pytest fails on any warning, rejects unknown markers and config keys, treats unexpectedly passing xfail tests as failures and measures branch coverage; test logs (API responses) are shown only for failed tests, `--log-cli-level=INFO` streams them live
- Moved development, test and CI documentation from `README.md` (shown on PyPI) to `CONTRIBUTING.md`, commit messages follow Conventional Commits, added CLAUDE.md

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
