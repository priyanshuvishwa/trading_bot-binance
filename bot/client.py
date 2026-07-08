"""
client.py

Thin, dependency-light wrapper around the Binance Futures (USDT-M) Testnet
REST API. Implemented with `requests` + manual HMAC-SHA256 signing so the
project has no hard dependency on the python-binance package.

Only the endpoints needed for this task are implemented:
- GET  /fapi/v1/ping        (connectivity check)
- GET  /fapi/v1/time        (server time, used to build signed requests)
- POST /fapi/v1/order       (place a new order)
- GET  /fapi/v2/account     (optional, sanity-check credentials)

Docs: https://binance-docs.github.io/apidocs/testnet/en/
"""

import hashlib
import hmac
import time
from urllib.parse import urlencode

import requests

from bot.logging_config import get_logger

logger = get_logger()

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW_MS = 5000
REQUEST_TIMEOUT_S = 10


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx / error-coded response."""

    def __init__(self, status_code, code, message):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {status_code} (code={code}): {message}")


class BinanceNetworkError(Exception):
    """Raised for connection issues, timeouts, DNS failures, etc."""


class BinanceFuturesClient:
    """
    Minimal signed REST client for Binance Futures (USDT-M) Testnet.
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = DEFAULT_BASE_URL):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must both be provided.")
        self.api_key = api_key
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #
    def _sign(self, params: dict) -> str:
        query_string = urlencode(params)
        signature = hmac.new(self.api_secret, query_string.encode("utf-8"), hashlib.sha256)
        return signature.hexdigest()

    def _signed_request(self, method: str, path: str, params: dict = None):
        params = dict(params or {})
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW_MS
        params["signature"] = self._sign(params)

        url = f"{self.base_url}{path}"
        logger.info("REQUEST %s %s | params=%s", method, path, _redact(params))

        try:
            response = self.session.request(
                method, url, params=params, timeout=REQUEST_TIMEOUT_S
            )
        except requests.exceptions.Timeout as exc:
            logger.error("NETWORK TIMEOUT calling %s %s: %s", method, path, exc)
            raise BinanceNetworkError(f"Request to {path} timed out.") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("NETWORK ERROR calling %s %s: %s", method, path, exc)
            raise BinanceNetworkError(f"Could not connect to {self.base_url}.") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("REQUEST ERROR calling %s %s: %s", method, path, exc)
            raise BinanceNetworkError(str(exc)) from exc

        return self._handle_response(method, path, response)

    def _public_request(self, method: str, path: str, params: dict = None):
        url = f"{self.base_url}{path}"
        logger.info("REQUEST %s %s | params=%s", method, path, params or {})
        try:
            response = self.session.request(method, url, params=params, timeout=REQUEST_TIMEOUT_S)
        except requests.exceptions.RequestException as exc:
            logger.error("NETWORK ERROR calling %s %s: %s", method, path, exc)
            raise BinanceNetworkError(str(exc)) from exc
        return self._handle_response(method, path, response)

    def _handle_response(self, method: str, path: str, response: requests.Response):
        try:
            body = response.json()
        except ValueError:
            body = {"raw": response.text}

        if response.ok:
            logger.info("RESPONSE %s %s | status=%s body=%s", method, path, response.status_code, body)
            return body

        # Binance error payloads look like: {"code": -2010, "msg": "..."}
        code = body.get("code") if isinstance(body, dict) else None
        message = body.get("msg") if isinstance(body, dict) else str(body)
        logger.error(
            "RESPONSE %s %s | status=%s code=%s msg=%s", method, path, response.status_code, code, message
        )
        raise BinanceAPIError(response.status_code, code, message)

    # ------------------------------------------------------------------ #
    # Public endpoints
    # ------------------------------------------------------------------ #
    def ping(self):
        """Test connectivity to the Futures Testnet."""
        return self._public_request("GET", "/fapi/v1/ping")

    def get_server_time(self):
        return self._public_request("GET", "/fapi/v1/time")

    def get_account_info(self):
        """Signed call used only to sanity-check that credentials work."""
        return self._signed_request("GET", "/fapi/v2/account")

    # ------------------------------------------------------------------ #
    # Trading endpoints
    # ------------------------------------------------------------------ #
    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity,
        price=None,
        time_in_force: str = "GTC",
    ):
        """
        Place a new order on Binance Futures Testnet (USDT-M).

        Params mirror Binance's /fapi/v1/order contract:
        https://binance-docs.github.io/apidocs/testnet/en/#new-order-trade
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders.")
            params["price"] = str(price)
            params["timeInForce"] = time_in_force

        return self._signed_request("POST", "/fapi/v1/order", params)


def _redact(params: dict) -> dict:
    """Never write the signature or api key into logs."""
    redacted = dict(params)
    if "signature" in redacted:
        redacted["signature"] = "***REDACTED***"
    return redacted
