"""
orders.py

Order placement logic. This module sits between the CLI layer and the
``BinanceFuturesClient``, handling validation, logging of the order
request/response, and formatting of human-readable output.
"""

import logging
from dataclasses import dataclass
from typing import Optional

from bot.client import BinanceFuturesClient
from bot import validators

logger = logging.getLogger("trading_bot.orders")


@dataclass
class OrderRequest:
    """Represents a validated order request, ready to be sent to Binance."""

    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None
    time_in_force: Optional[str] = None
    stop_price: Optional[float] = None

    def summary(self) -> str:
        """Return a human-readable summary of the order request."""
        lines = [
            "Order Request:",
            f"  Symbol         : {self.symbol}",
            f"  Side           : {self.side}",
            f"  Type           : {self.order_type}",
            f"  Quantity       : {self.quantity}",
        ]
        if self.price is not None:
            lines.append(f"  Price          : {self.price}")
        if self.time_in_force is not None:
            lines.append(f"  Time In Force  : {self.time_in_force}")
        if self.stop_price is not None:
            lines.append(f"  Stop Price     : {self.stop_price}")
        return "\n".join(lines)


def build_order_request(
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
    time_in_force=None,
    stop_price=None,
) -> OrderRequest:
    """
    Validate raw CLI input and build a structured ``OrderRequest``.

    Raises
    ------
    ValueError
        If any of the inputs fail validation.
    """
    symbol = validators.validate_symbol(symbol)
    side = validators.validate_side(side)
    order_type = validators.validate_order_type(order_type)
    quantity = validators.validate_quantity(quantity)
    price = validators.validate_price(price, order_type)
    tif = validators.validate_time_in_force(time_in_force, order_type)
    stop = validators.validate_stop_price(stop_price, order_type)

    return OrderRequest(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        time_in_force=tif,
        stop_price=stop,
    )


def format_order_response(response: dict) -> str:
    """Return a human-readable summary of the order response from Binance."""
    order_id = response.get("orderId", "N/A")
    status = response.get("status", "N/A")
    executed_qty = response.get("executedQty", "N/A")
    avg_price = response.get("avgPrice", "N/A")
    orig_qty = response.get("origQty", "N/A")
    order_type = response.get("type", "N/A")
    side = response.get("side", "N/A")
    symbol = response.get("symbol", "N/A")

    lines = [
        "Order Response:",
        f"  Symbol         : {symbol}",
        f"  Order ID       : {order_id}",
        f"  Side           : {side}",
        f"  Type           : {order_type}",
        f"  Status         : {status}",
        f"  Original Qty   : {orig_qty}",
        f"  Executed Qty   : {executed_qty}",
    ]

    if avg_price is not None:
        lines.append(f"  Avg Price      : {avg_price}")

    return "\n".join(lines)


def place_order(client: BinanceFuturesClient, order: OrderRequest) -> dict:
    """
    Submit an order to Binance Futures Testnet using the given client.

    Logs the request summary, the raw response, and returns the parsed
    JSON response. Raises ``BinanceAPIError`` on API-level errors and
    ``requests.RequestException`` on network failures; both are expected
    to be caught by the CLI layer.
    """
    logger.info("Placing order: %s", order.summary().replace("\n", " | "))

    response = client.place_order(
        symbol=order.symbol,
        side=order.side,
        order_type=order.order_type,
        quantity=order.quantity,
        price=order.price,
        time_in_force=order.time_in_force,
        stop_price=order.stop_price,
    )

    logger.info("Order placed successfully: %s", response)
    return response
