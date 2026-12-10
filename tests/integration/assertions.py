"""
Assertions shared by the integration tests.

Checking only `"errors" not in response.json` lets through e.g. an error response
without that key or an unexpected status code, so these helpers check the status code,
the body and, for errors, the documented error name and code.
"""

from __future__ import annotations

from typing import Any

from gopay.http import Response


def assert_succeeded(response: Response, status_code: int = 200) -> None:
    """Successful call with the expected status code and no errors in the body."""
    assert response.status_code == status_code, (
        f"Expected HTTP {status_code}, got {response.status_code}: {response}"
    )
    assert response.success
    if isinstance(response.json, dict):
        assert "errors" not in response.json, f"Unexpected errors: {response.json}"


def assert_api_error(
    response: Response, status_code: int, error_name: str, error_code: int
) -> None:
    """Failed call with the expected status code and the first error as documented."""
    assert response.status_code == status_code, (
        f"Expected HTTP {status_code}, got {response.status_code}: {response}"
    )
    assert not response.success
    errors = response.json.get("errors")
    assert errors, f"No errors in the response: {response.json}"
    assert errors[0]["error_name"] == error_name
    assert errors[0]["error_code"] == error_code


def assert_payment_created(
    response: Response, payment: dict[str, Any], goid: str, gateway_url: str
) -> dict[str, Any]:
    """
    A CREATED payment that matches the sent `payment`, with the target defaulted to
    the goid from the SDK config and a gateway URL on the configured gateway.
    Returns the response body for endpoint specific checks.
    """
    assert_succeeded(response)
    body = response.json

    assert isinstance(body["id"], int)
    assert body["state"] == "CREATED"
    assert body["amount"] == int(payment["amount"])
    assert body["currency"] == payment["currency"]
    assert body["order_number"] == payment["order_number"]
    assert body["target"] == {"type": "ACCOUNT", "goid": int(goid)}

    sent_payer = payment["payer"]
    payer = body["payer"]
    assert payer["allowed_payment_instruments"] == list(
        sent_payer["allowed_payment_instruments"]
    )
    if "default_payment_instrument" in sent_payer:
        assert (
            payer["default_payment_instrument"]
            == sent_payer["default_payment_instrument"]
        )
    assert payer["contact"]["email"] == sent_payer["contact"]["email"]

    if "lang" in payment:
        # The API answers with the language code in lower case
        assert body["lang"] == payment["lang"].lower()

    # gateway_url is ".../api", the payment gateway is served from the same host
    assert body["gw_url"].startswith(gateway_url.removesuffix("/api") + "/")
    return body
