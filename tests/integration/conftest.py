import os

import pytest

import gopay
from tests.integration.payloads import new_base_payment


def sandbox_env(name: str) -> str:
    """
    A sandbox credential loaded by pytest-dotenv from tests/.sandbox.env (or set in the
    environment). Fails the test, not skips it, so CI cannot pass without the sandbox.
    """
    value = os.getenv(name)
    if not value:
        pytest.fail(
            f"Environment variable {name} is not set: integration tests need the GoPay "
            "sandbox credentials from tests/.sandbox.env"
        )
    return value


@pytest.fixture(scope="session")
def goid() -> str:
    return sandbox_env("GOID")


@pytest.fixture(scope="session")
def client_id() -> str:
    return sandbox_env("CLIENT_ID")


@pytest.fixture(scope="session")
def client_secret() -> str:
    return sandbox_env("CLIENT_SECRET")


@pytest.fixture(scope="session")
def gateway_url() -> str:
    return sandbox_env("GATEWAY_URL")


@pytest.fixture(scope="class")
def payments(
    goid: str, client_id: str, client_secret: str, gateway_url: str
) -> gopay.Payments:
    payments = gopay.payments(
        {
            "goid": goid,
            "client_id": client_id,
            "client_secret": client_secret,
            "gateway_url": gateway_url,
        }
    )
    return payments


@pytest.fixture
def base_payment() -> dict:
    return new_base_payment()
