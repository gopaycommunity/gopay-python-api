from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import TYPE_CHECKING, Any, cast

import requests
from deprecated import deprecated
from requests import JSONDecodeError

from gopay.enums import ContentType, TokenScope
from gopay.models import DEFAULT_TIMEOUT
from gopay.services import AbstractCache, DefaultCache, LoggerType, default_logger

if TYPE_CHECKING:
    from typing_extensions import TypeAlias

# A decoded JSON object (request body or query parameters). Values are
# typed as `Any` because their shape depends on the endpoint and the SDK passes them
# through without inspecting them.
JSONDict: TypeAlias = dict[str, Any]

# Replaces credentials in the copies of requests and responses passed to the logger
REDACTED = "***"


@dataclass
class Request:
    """
    Class representing the HTTP Request
    """

    method: str
    path: str
    content_type: ContentType | None = None
    headers: dict[str, str] | None = None
    body: JSONDict | None = None
    params: JSONDict | None = None
    basic_auth: bool = False


@dataclass
class Response:
    """
    Class representing the HTTP Response
    """

    raw_body: bytes
    # Decoded JSON body: an object for most endpoints, an array for the history of
    # refunds, `{}` when the body is not valid JSON. Typed as `Any` so that indexing
    # needs no narrowing, the SDK passes the body through without inspecting it.
    json: Any
    status_code: int

    @property
    def success(self) -> bool:
        """
        Indicates if the response was successful: a status code below 400, `False` for
        `status_code` 0 (the request could not be sent)
        """
        return 0 < self.status_code < 400

    @deprecated
    def has_succeed(self) -> bool:
        return self.success

    def __str__(self) -> str:
        try:
            return self.raw_body.decode("utf-8")
        except UnicodeDecodeError:
            return self.raw_body.decode("windows-1250")


@dataclass
class AccessToken:
    """
    Class representing the OAUTH Access Token
    """

    token: str
    last_updated: datetime
    # `gopay.payments()` passes the scope as a plain string (the config model uses
    # `use_enum_values=True`), so both forms are accepted
    scope: TokenScope | str

    @property
    def is_expired(self) -> bool:
        """
        Returns `True` if it's been more than 30 minutes since the token was created
        """
        if self.last_updated:
            delta = datetime.now() - self.last_updated
            return delta.total_seconds() > 1800
        return True

    def __str__(self) -> str:
        return self.token


@dataclass
class ApiClient:
    """
    Class for handling API request and responses to the GoPay system, authorization
    and headers
    """

    client_id: str
    client_secret: str
    gateway_url: str
    # See `AccessToken.scope`
    scope: TokenScope | str
    timeout: int = DEFAULT_TIMEOUT
    logger: LoggerType = default_logger
    cache: AbstractCache = field(default_factory=DefaultCache)

    def __post_init__(self) -> None:
        # Force to generate the token
        _ = self.token

    @property
    def token(self) -> AccessToken | None:
        """
        Returns the access token, regenerates it if it was expired and checks the cache
        """
        token = self._authorize()
        return token if isinstance(token, AccessToken) else None

    def _authorize(self) -> AccessToken | Response:
        """
        Returns a valid access token from the cache or requests a new one, or the
        response of the failed token request when no token could be obtained. A
        successful token response without a usable token is returned as failed
        (`status_code` 0), so that callers never see it as a successful API call.
        """
        # First check if valid token is cached
        token = self.cache.get_token(self.client)
        if token is not None and not token.is_expired:
            return token

        # Otherwise call the API to get the token
        response = self._get_token()
        if not response.success:
            return response
        access_token = _json_object(response).get("access_token")
        if not isinstance(access_token, str) or not access_token:
            # No `access_token`, a null/empty/non-string one or a body that is not a
            # JSON object: no token, the endpoint must not be called
            return replace(response, status_code=0)
        token = AccessToken(access_token, datetime.now(), self.scope)
        self.cache.set_token(self.client, token)
        return token

    @property
    def client(self) -> str:
        """
        Builds the key to identify the token for this client
        """
        return "-".join((self.client_id, self.gateway_url, self.scope))

    def send_request(self, request: Request) -> Response:
        """
        Send a specified Request to the GoPay REST API and process the response
        """

        # Add Bearer authentication to headers if needed (to a copy, the caller's
        # headers are not modified)
        headers = dict(request.headers or {})
        if not request.basic_auth:
            token = self._authorize()
            if isinstance(token, Response):
                # No token: return the failed token response instead of calling the
                # endpoint with an invalid Authorization header
                return token
            headers["Authorization"] = f"Bearer {token}"

        try:
            # Send the request with the specified parameters
            r = requests.request(
                method=request.method,
                url=f"{self.gateway_url}{request.path}",
                headers=headers,
                auth=(self.client_id, self.client_secret)
                if request.basic_auth
                else None,
                data=request.body if request.content_type == ContentType.FORM else None,
                json=request.body if request.content_type == ContentType.JSON else None,
                params=request.params,
                timeout=self.timeout,
            )

            # Build Response instance, try to decode body as JSON
            response = Response(raw_body=r.content, json={}, status_code=r.status_code)
            try:
                response.json = r.json()
            except JSONDecodeError:
                pass

        except requests.exceptions.RequestException:
            # Network errors (SSL, timeout, connection refused, …) — return a
            # failed response so callers can handle it gracefully without raising
            response = Response(raw_body=b"", json={}, status_code=0)

        self.logger(*_redact(request, headers, response))
        return response

    def _get_token(self) -> Response:
        """
        Method to get the access oauth2 token from GoPay REST API
        """
        # Prepare request
        request = Request(
            method="POST",
            path="/oauth2/token",
            content_type=ContentType.FORM,
            body={"grant_type": "client_credentials", "scope": self.scope},
            basic_auth=True,
        )
        # send_request logs the request and response
        return self.send_request(request)


def _json_object(response: Response) -> JSONDict:
    """
    The response body if it is a JSON object, otherwise an empty dict
    """
    decoded: Any = response.json
    return cast("JSONDict", decoded) if isinstance(decoded, dict) else {}


def _is_json_object(raw_body: bytes) -> bool:
    """
    Whether the raw body decodes to a JSON object
    """
    try:
        decoded: Any = json.loads(raw_body)
    except ValueError:  # also UnicodeDecodeError
        return False
    return isinstance(decoded, dict)


def _redact(
    request: Request, headers: dict[str, str], response: Response
) -> tuple[Request, Response]:
    """
    Builds the copies of a request and its response passed to the logger: the request
    carries the sent headers with the Authorization value masked (`Bearer ***`), the
    OAuth token response has `access_token` masked, a token response body that is not
    a JSON object is replaced by `***` (it might hold a token in another form). The
    originals are not modified.
    """
    logged_headers = dict(headers)
    if "Authorization" in logged_headers:
        scheme = logged_headers["Authorization"].split(" ", 1)[0]
        logged_headers["Authorization"] = f"{scheme} {REDACTED}"
    logged_request = replace(
        request, headers=logged_headers if logged_headers else request.headers
    )

    logged_response = response
    if request.basic_auth and response.raw_body:
        body = _json_object(response)
        if "access_token" in body:
            redacted_json = {**body, "access_token": REDACTED}
            logged_response = replace(
                response,
                json=redacted_json,
                raw_body=json.dumps(redacted_json).encode(),
            )
        elif not _is_json_object(response.raw_body):
            logged_response = replace(response, raw_body=REDACTED.encode())
    return logged_request, logged_response
