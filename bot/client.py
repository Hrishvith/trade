"""
client.py

Lightweight REST API client for Binance Futures Testnet (USDT-M).

This module wraps the signed HTTP requests required by the Binance
Futures API using the ``requests`` library directly (no external
``python-binance`` dependency required), so it is easy to audit and
extend.

API docs: https://binance-docs.github.io/apidocs/testnet/en/
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, status_code: int, payload: Any):
        self.status_code = status_code
        self.payload = payload
        super().__init__(f"Binance API error (HTTP {status_code}): {payload}")


class BinanceFuturesClient:
    """
    Minimal client for the Binance Futures Testnet (USDT-M) REST API.

    Parameters
    ----------
    api_key : str
        Binance Futures Testnet API key.
    api_secret : str
        Binance Futures Testnet API secret.
    base_url : str
        Base URL for the API (defaults to the official testnet endpoint).
    recv_window : int
        Number of milliseconds the request is valid for after timestamp.
    timeout : int
        Request timeout in seconds.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = "https://testnet.binancefuture.com",
        recv_window: int = 5000,
        timeout: int = 10,
    ):
        if not api_key or not api_secret:
            raise ValueError("API key and API secret must be provided.")

        self.api_key = api_key
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = base_url.rstrip("/")
        self.recv_window = recv_window
        self.timeout = timeout

        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _sign(self, params: Dict[str, Any]) -> str:
        """Return the HMAC-SHA256 signature for the given query parameters."""
        query_string = urlencode(params, doseq=True)
        signature = hmac.new(
            self.api_secret,
            query_string.encode("utf-8"),
            hashlib.sha256,
        )
        return signature.hexdigest()

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Any:
        """
        Send an HTTP request to the Binance Futures API.

        Logs the outgoing request (with sensitive data redacted) and the
        response received, raising ``BinanceAPIError`` on non-2xx
        responses and ``requests.RequestException`` on network failures.
        """
        url = f"{self.base_url}{endpoint}"
        params = dict(params or {})

        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["recvWindow"] = self.recv_window
            params["signature"] = self._sign(params)

        # Redact signature/secret in logs
        safe_params = {k: v for k, v in params.items() if k != "signature"}
        logger.debug(
            "Request -> %s %s | params=%s",
            method,
            url,
            safe_params,
        )

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            logger.error(
                "Network error calling %s %s: %s",
                method,
                endpoint,
                exc,
            )
            raise

        logger.debug(
            "Response <- %s %s | status=%s | body=%s",
            method,
            url,
            response.status_code,
            response.text,
        )

        if not response.ok:
            try:
                payload = response.json()
            except ValueError:
                payload = response.text
            logger.error(
                "Binance API error on %s %s | status=%s | payload=%s",
                method,
                endpoint,
                response.status_code,
                payload,
            )
            raise BinanceAPIError(response.status_code, payload)

        return response.json()

    # ------------------------------------------------------------------
    # Public endpoints
    # ------------------------------------------------------------------
    def ping(self) -> Any:
        """Test connectivity to the REST API."""
        return self._request("GET", "/fapi/v1/ping")

    def get_server_time(self) -> Any:
        """Get the current server time."""
        return self._request("GET", "/fapi/v1/time")

    def get_exchange_info(self) -> Any:
        """Get exchange trading rules and symbol information."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_symbol_price(self, symbol: str) -> Any:
        """Get the latest price for a symbol."""
        return self._request(
            "GET",
            "/fapi/v1/ticker/price",
            params={"symbol": symbol},
        )

    # ------------------------------------------------------------------
    # Account / trade endpoints (signed)
    # ------------------------------------------------------------------
    def get_account_info(self) -> Any:
        """Get current account information (signed)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        time_in_force: Optional[str] = None,
        stop_price: Optional[float] = None,
        reduce_only: Optional[bool] = None,
        extra_params: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """
        Place a new order on Binance Futures Testnet.

        Parameters
        ----------
        symbol : str
            Trading pair symbol, e.g. 'BTCUSDT'.
        side : str
            'BUY' or 'SELL'.
        order_type : str
            'MARKET', 'LIMIT', or other supported Binance order types.
        quantity : float
            Order quantity.
        price : float, optional
            Required for LIMIT-style orders.
        time_in_force : str, optional
            Required for LIMIT-style orders (e.g. 'GTC').
        stop_price : float, optional
            Required for STOP / TAKE_PROFIT style orders.
        reduce_only : bool, optional
            Whether the order should only reduce an existing position.
        extra_params : dict, optional
            Any additional parameters to pass through to the API.

        Returns
        -------
        dict
            The JSON response from Binance containing order details.
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if price is not None:
            params["price"] = price

        if time_in_force is not None:
            params["timeInForce"] = time_in_force

        if stop_price is not None:
            params["stopPrice"] = stop_price

        if reduce_only is not None:
            params["reduceOnly"] = str(reduce_only).lower()

        if extra_params:
            params.update(extra_params)

        return self._request(
            "POST",
            "/fapi/v1/order",
            params=params,
            signed=True,
        )

    def get_order(self, symbol: str, order_id: int) -> Any:
        """Query the status of an existing order (signed)."""
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def cancel_order(self, symbol: str, order_id: int) -> Any:
        """Cancel an open order (signed)."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )
