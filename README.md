# GoPay's Python SDK for Payments REST API

[![Build Status](https://github.com/gopaycommunity/gopay-python-api/actions/workflows/python-app.yml/badge.svg?branch=master)](https://github.com/gopaycommunity/gopay-python-api/actions/workflows/python-app.yml)

## Requirements

- Python >= 3.9
- dependencies:
  - [`requests`](https://github.com/psf/requests)
  - [`deprecated`](https://github.com/tantale/deprecated)
  - [`pydantic`](https://github.com/pydantic/pydantic) (v2)

## Installation

The simplest way to install SDK is to use [PIP](https://docs.python.org/3/installing/):

```bash
pip install gopay
```

## Basic usage

```python
import gopay
from gopay.enums import TokenScope, Language

# minimal configuration
payments = gopay.payments({
    "goid": "{{YOUR-GOID}}",
    "client_id": "{{YOUR-CLIENT-ID}}",
    "client_secret": "{{YOUR-CLIENT-SECRET}}",
    "gateway_url": 'https://gw.sandbox.gopay.com/api'
})

# full configuration
payments = gopay.payments({
    "goid": "{{YOUR-GOID}}",
    "client_id": "{{YOUR-CLIENT-ID}}",
    "client_secret": "{{YOUR-CLIENT-SECRET}}",
    "gateway_url": 'https://gw.sandbox.gopay.com/api',
    "scope": TokenScope.ALL,
    "language": Language.CZECH,
    "timeout": 30  # HTTP request timeout in seconds (default: 3600)
})

# Sandbox URL: https://gw.sandbox.gopay.com/api
# Production URL: https://gate.gopay.cz/api
```

### Configuration

#### Required fields

Required field | Data type | Documentation |
-------------- | --------- | ----------- |
`goid` | int | GoID assigned by GoPay (production or sandbox), a numeric string is accepted too |
`client_id` | string | Client ID assigned by GoPay (production or sandbox) |
`client_secret` | string | Client Secret assigned by GoPay (production or sandbox) |
`gateway_url` | string | URL of the environment - production or sandbox (see [Docs](https://doc.gopay.com)) |

#### Optional fields

Optional field | Data type | Default value | Documentation |
-------------- | --------- | ------------- | ------------- |
`scope` | string | [`gopay.enums.TokenScope.ALL`](gopay/enums.py) | <https://doc.gopay.com/#access-token> |
`language` | string | [`gopay.enums.Language.CZECH`](gopay/enums.py) | default language to use + [localization of errors](https://doc.gopay.com/#error) |
`timeout` | int | `3600` | HTTP request timeout in seconds — must be a positive integer |
`custom_user_agent` | string | `GoPay Python {version}` | `User-Agent` header sent with API requests |

Keys can also be written in camelCase (`clientId`, `clientSecret`, `gatewayUrl`,
`customUserAgent`). The configuration is validated with Pydantic: a missing required
field, an invalid value or an unknown key raises `pydantic.ValidationError`.

### Available methods

API | SDK method |
--- | ---------- |
[Create a payment](https://doc.gopay.com#payment-creation) | `payments.create_payment(payment: dict)` |
[Get status of a payment](https://doc.gopay.com#payment-inquiry) | `payments.get_status(payment_id: str \| int)` |
Get QR payment details | `payments.get_qr_payment(payment_id: int \| str, format: gopay.enums.QrCodeFormat \| None = None)` |
[Refund a payment](https://doc.gopay.com#payment-refund) | `payments.refund_payment(payment_id: int \| str, amount: int)` |
[Get history of refunds](https://doc.gopay.com/#history-of-refunds) | `payments.get_history_of_refunds(payment_id: int \| str)` |
[Create a recurring payment](https://doc.gopay.com#creating-a-recurrence) | `payments.create_recurrence(payment_id: int \| str, payment: dict)` |
[Cancel a recurring payment](https://doc.gopay.com#void-a-recurring-payment) | `payments.void_recurrence(payment_id: int \| str)` |
[Capture a preauthorized payment](https://doc.gopay.com#capturing-a-preauthorized-payment) | `payments.capture_authorization(payment_id: int \| str)` |
[Capture a preauthorized payment partially](https://doc.gopay.com#partially-capturing-a-preauthorized-payment) | `payments.capture_authorization_partial(payment_id: int \| str, payment: dict)` |
[Void a preauthorized payment](https://doc.gopay.com#voiding-a-preauthorized-payment) | `payments.void_authorization(payment_id: int \| str)` |
[Get payment card details](https://doc.gopay.com#payment-card-inquiry) | `payments.get_card_details(card_id: int \| str)` |
[Delete a saved card](https://doc.gopay.com#payment-card-deletion) | `payments.delete_card(card_id: int \| str)` |
[Get allowed payment methods for a currency](https://doc.gopay.com#available-payment-methods-for-a-currency) | `payments.get_payment_instruments(goid: int \| str, currency: gopay.enums.Currency)` |
[Get all allowed payment methods](https://doc.gopay.com#all-available-payment-methods) | `payments.get_payment_instruments_all(goid: int \| str)` |
[Generate an account statement](https://doc.gopay.com#account-statement) | `payments.get_account_statement(statement_request: dict)` |

`create_payment` fills in defaults when the payment does not contain them: `target`
(`{"type": "ACCOUNT", "goid": <goid from the configuration>}`) and `lang` (`language`
from the configuration). The defaults are added to the dict you pass in.

### SDK response? Has my call succeeded?

SDK returns wrapped API response. Every method returns
[`gopay.http.Response` object](gopay/http.py). Structure of the `json`
should be same as in [documentation](https://doc.gopay.com).
SDK throws no exception, not even on network errors. Please create an issue if you catch one.
If no OAuth access token can be obtained (e.g. wrong credentials), the API endpoint is not
called and the response of the failed token request is returned instead.

```python
response = payments.create_payment(...)
if response.success:
    print(f"Hooray, API returned {response}")
    return response.json["gw_url"] # url for initiation of gateway
else:
    # errors format: https://doc.gopay.com#HTTP-result-codes
    print(f"Oops, API returned {response.status_code}: {response}")
```

Property/Method | Description |
------ | ---------- |
`response.success` | `True` if the API call was successful (`status_code` between 1 and 399, `False` when the request could not be sent) |
`response.json` | decoded JSON response (an object, a list for `get_history_of_refunds`), `{}` if the body is not JSON (e.g. the CSV account statement, use `raw_body`) |
`response.status_code` | HTTP status code, `0` if the request could not be sent (network error, timeout, no usable access token in a successful token response) |
`response.raw_body` | raw bytes of the response content |
`str(response)` | response content decoded as text |
`response.has_succeed()` | deprecated, use `response.success` |

### Are required fields and allowed values validated?

The configuration is validated with Pydantic (see [Configuration](#configuration)).
Payment data and other request bodies are **not** validated by the SDK: the API
[validates fields](https://doc.gopay.com/#error) pretty extensively, so there is no need
to duplicate the validation. The SDK just calls the API, whose behavior is documented in
[doc.gopay.com](https://doc.gopay.com), and returns its errors in the `Response`.

*****

## Advanced usage

### Initiation of the payment gateway

```python
# create payment and pass url to template (e.g. Flask, Django)
response = payments.create_payment(...)
if response.success:
    context = {
        'gateway_url': response.json['gw_url'],
        'embedjs_url': payments.get_embedjs_url
    }
    # render template
```

#### [Inline gateway](https://doc.gopay.com#inline)

```jinja
<form action="{{ gateway_url }}" method="post" id="gopay-payment-button">
  <button name="pay" type="submit">Pay</button>
  <script type="text/javascript" src="{{ embedjs_url }}"></script>
</form>
```

#### [Redirect gateway](https://doc.gopay.com#redirect)

```jinja
<form action="{{ gateway_url }}" method="post">
  <button name="pay" type="submit">Pay</button>
</form>
```

#### [Asynchronous initialization using JavaScript](https://doc.gopay.com#inline)

### [Enums](https://doc.gopay.com#enums)

Instead of hardcoding bank codes string you can use predefined enums.
Check using enums in [create-payment example](/examples/create_payment.py)

Type | Description |
---- | ----------- |
[Language](/gopay/enums.py) | Payment language, localization of error messages |
[Token scope](/gopay/enums.py) | Authorization scope for [OAuth2](https://doc.gopay.com/en/#oauth) |
[Payment enums](/gopay/enums.py) | Enums for creating payment |
[Response enums](/gopay/enums.py) | Result of creating payment, executing payment operations |

### Cache access token

Access token expires after 30 minutes and it's expensive to request a new token for every API call.
By default, tokens are stored in memory [`gopay.services.DefaultCache`](/gopay/services.py) so they are reused as long as the object exists.
But you can implement your cache and store tokens in Memcache, Redis, files, ... It's up to you.

Your cache should inherit from [`gopay.services.AbstractCache`](/gopay/services.py) and implement its methods `get_token` and `set_token`.
Be aware that there are two [scopes](https://doc.gopay.com/#access-token) (`TokenScope`) and
SDK can be used for different clients (`client_id`, `gateway_url`). So `key` passed to methods is unique identifier (`str`) that is built for current environment.
Below you can see example implementation of caching tokens in memory:

```python
from typing import Optional

from gopay.services import AbstractCache
from gopay.http import AccessToken

class MyCache(AbstractCache):
    def __init__(self):
        self.tokens: dict[str, AccessToken] = {}

    def get_token(self, key: str) -> Optional[AccessToken]:
        return self.tokens.get(key) # return None if token doesn't exist

    def set_token(self, key: str, token: AccessToken) -> None:
        self.tokens[key] = token

# register cache in optional service configuration
payments = gopay.payments(
    {...}, # your config
    {"cache": MyCache()}
)
```

### Log HTTP communication

You can log every request and response from communication with API. By default they are
logged with `logging.debug`, or you can implement your own logger, just implement function
that matches the following signature:

```python
def logger(gopay.http.Request, gopay.http.Response) -> Any: ...
# or
Callable[[gopay.http.Request, gopay.http.Response], Any]
```

For example:

```python
from gopay.http import Request, Response

def my_logger(request: Request, response: Response) -> None:
    print(vars(request))
    print(vars(response))

# register logger in optional service configuration
payments = gopay.payments(
    {...}, # your config
    {"logger": my_logger}
)
```

The logger gets copies with credentials masked: the request carries the sent headers
with the `Authorization` value replaced (`Bearer ***`) and the OAuth token response has
`access_token` replaced with `***` (a token response body that is not a JSON object is
replaced with `***` as a whole). The request sent to the API and the `Response`
returned to you are unchanged. The client secret is never passed to the logger.

## Contributing

Contributions from others would be very much appreciated! Send
[pull request](https://github.com/gopaycommunity/gopay-python-api/pulls)/
[issue](https://github.com/gopaycommunity/gopay-python-api/issues). Thanks!
Development setup, tests and CI are described in
[CONTRIBUTING.md](https://github.com/gopaycommunity/gopay-python-api/blob/master/CONTRIBUTING.md).

## License

Copyright (c) 2023 GoPay.com. MIT Licensed,
see [LICENSE](https://github.com/gopaycommunity/gopay-python-api/blob/master/LICENSE) for details.
