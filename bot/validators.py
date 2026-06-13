"""
validators.py

Input validation helpers for the trading bot CLI.

Each function raises a ``ValueError`` with a descriptive message if the
input is invalid, so the CLI layer can catch and report these errors
cleanly to the user.
"""

import re

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "TAKE_PROFIT_MARKET"}

# Basic pattern for Binance Futures symbols, e.g. BTCUSDT, ETHUSDT
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


def validate_symbol(symbol: str) -> str:
    """Validate and normalize a trading symbol.

    Example: 'btcusdt' -> 'BTCUSDT'.
    """
    if not symbol:
        raise ValueError("Symbol must not be empty.")

    symbol = symbol.strip().upper()

    if not SYMBOL_PATTERN.match(symbol):
        raise ValueError(
            f"Invalid symbol '{symbol}'."
        )
    return symbol


def validate_side(side: str) -> str:
    """Validate the order side (BUY or SELL)."""
    if not side:
        raise ValueError("Side must not be empty.")

    side = side.strip().upper()

    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of {sorted(VALID_SIDES)}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Validate the order type (MARKET or LIMIT)."""
    if not order_type:
        raise ValueError("Order type must not be empty.")

    order_type = order_type.strip().upper()

    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. Must be one of "
            f"{sorted(VALID_ORDER_TYPES)}."
        )
    return order_type


def validate_quantity(quantity) -> float:
    """Validate that quantity is a positive number."""
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(
            f"Quantity must be a number, got '{quantity}'."
        )

    if quantity <= 0:
        raise ValueError(
            f"Quantity must be greater than zero, got {quantity}."
        )

    return quantity


def validate_price(price, order_type: str):
    """
    Validate price for LIMIT orders.

    For MARKET and stop-style orders, price is not required and may be
    ``None``. For LIMIT orders, price must be a positive number.
    """
    order_type = order_type.strip().upper()

    if order_type in {
        "MARKET",
        "STOP",
        "STOP_MARKET",
        "TAKE_PROFIT",
        "TAKE_PROFIT_MARKET",
    }:
        return None

    if price is None:
        raise ValueError("Price is required for LIMIT orders.")

    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValueError(
            f"Price must be a number, got '{price}'."
        )

    if price <= 0:
        raise ValueError(
            f"Price must be greater than zero, got {price}."
        )

    return price


def validate_time_in_force(time_in_force: str, order_type: str) -> str:
    """Validate time-in-force value, applicable only to LIMIT orders."""
    order_type = order_type.strip().upper()

    if order_type in {
        "MARKET",
        "STOP",
        "STOP_MARKET",
        "TAKE_PROFIT",
        "TAKE_PROFIT_MARKET",
    }:
        return None

    valid_tif = {"GTC", "IOC", "FOK"}
    time_in_force = (time_in_force or "GTC").strip().upper()

    if time_in_force not in valid_tif:
        raise ValueError(
            f"Invalid time_in_force '{time_in_force}'. Must be one of "
            f"{sorted(valid_tif)}."
        )
    return time_in_force


def validate_stop_price(stop_price, order_type: str):
    """Validate stop price for STOP-style orders.

    This covers STOP, STOP_MARKET, TAKE_PROFIT, and similar types.
    """
    order_type = order_type.strip().upper()

    if order_type not in {
        "STOP",
        "STOP_MARKET",
        "TAKE_PROFIT",
        "TAKE_PROFIT_MARKET",
    }:
        return None

    if stop_price is None:
        raise ValueError(
            f"Stop price is required for order type '{order_type}'."
        )

    try:
        stop_price = float(stop_price)
    except (TypeError, ValueError):
        raise ValueError(
            f"Stop price must be a number, got '{stop_price}'."
        )

    if stop_price <= 0:
        raise ValueError(
            f"Stop price must be greater than zero, got {stop_price}."
        )

    return stop_price
