"""
cli.py

Command-line interface for the Simplified Trading Bot
(Binance Futures Testnet - USDT-M).

Usage examples
--------------
Place a MARKET order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Place a LIMIT order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 \
        --price 65000 --time-in-force GTC

Place a STOP_MARKET order (bonus feature):
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET \
        --quantity 0.01 --stop-price 60000

API credentials are read from the environment variables
``BINANCE_API_KEY`` and ``BINANCE_API_SECRET`` (a ``.env`` file is
supported via python-dotenv), or can be passed explicitly with
``--api-key`` / ``--api-secret``.
"""

import argparse
import logging
import os
import sys

from requests import RequestException

from bot.client import BinanceAPIError, BinanceFuturesClient
from bot.logging_config import setup_logging
from bot.orders import build_order_request, format_order_response, place_order

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    # python-dotenv is optional; environment variables can be set directly.
    pass

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


def parse_args(argv=None) -> argparse.Namespace:
    """Parse and return command-line arguments."""
    parser = argparse.ArgumentParser(
        description=(
            "Simplified Trading Bot for Binance Futures Testnet "
            "(USDT-M)."
        )
    )

    parser.add_argument(
        "--symbol",
        required=True,
        help=("Trading pair symbol, e.g. BTCUSDT"),
    )
    parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        help=("Order side"),
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        help=("Order type: MARKET, LIMIT, or STOP_MARKET (bonus)"),
    )
    parser.add_argument(
        "--quantity", required=True, type=float, help="Order quantity"
    )
    parser.add_argument(
        "--price",
        required=False,
        type=float,
        default=None,
        help=("Order price (required for LIMIT orders)"),
    )
    parser.add_argument(
        "--stop-price",
        required=False,
        type=float,
        default=None,
        dest="stop_price",
        help=(
            "Stop price (required for STOP_MARKET / TAKE_PROFIT_MARKET orders)"
        ),
    )
    parser.add_argument(
        "--time-in-force",
        required=False,
        default="GTC",
        dest="time_in_force",
        help=(
            "Time in force for LIMIT orders: GTC, IOC, or FOK "
            "(default: GTC)"
        ),
    )
    parser.add_argument(
        "--api-key",
        required=False,
        default=os.getenv("BINANCE_API_KEY"),
        help=(
            "Binance Futures Testnet API key (or set BINANCE_API_KEY env var)"
        ),
    )
    parser.add_argument(
        "--api-secret",
        required=False,
        default=os.getenv("BINANCE_API_SECRET"),
        help=(
            "Binance Futures Testnet API secret (or set "
            "BINANCE_API_SECRET env var)"
        ),
    )
    parser.add_argument(
        "--base-url",
        required=False,
        default=os.getenv("BINANCE_BASE_URL", DEFAULT_BASE_URL),
        help=("API base URL (default: %s)" % DEFAULT_BASE_URL),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Validate and print the order request without sending it "
            "to Binance."
        ),
    )

    return parser.parse_args(argv)


def main(argv=None) -> int:
    """Main entry point. Returns an exit code (0 = success, 1 = failure)."""
    logger = setup_logging(log_level=logging.DEBUG)

    args = parse_args(argv)

    # --- Build and validate the order request -----------------------------
    try:
        order = build_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            time_in_force=args.time_in_force,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"\n[FAILED] Invalid input: {exc}\n")
        return 1

    print("\n" + order.summary() + "\n")

    if args.dry_run:
        print("[DRY RUN] Order was validated but not sent to Binance.\n")
        return 0

    # --- Check credentials ---
    if not args.api_key or not args.api_secret:
        logger.error("Missing API credentials.")
        print(
            "\n[FAILED] Missing API credentials. Set BINANCE_API_KEY and "
            "BINANCE_API_SECRET environment variables (e.g. in a .env file), "
            "or pass --api-key/--api-secret.\n"
        )
        return 1

    # --- Send the order ---
    client = BinanceFuturesClient(
        api_key=args.api_key,
        api_secret=args.api_secret,
        base_url=args.base_url,
    )

    try:
        response = place_order(client, order)
    except BinanceAPIError as exc:
        logger.error("Order failed (API error): %s", exc)
        print(f"\n[FAILED] Binance API error: {exc.payload}\n")
        return 1
    except RequestException as exc:
        logger.error("Order failed (network error): %s", exc)
        print(f"\n[FAILED] Network error while contacting Binance: {exc}\n")
        return 1
    except Exception as exc:  # noqa: BLE001 - top-level safety net
        logger.exception("Unexpected error while placing order")
        print(f"\n[FAILED] Unexpected error: {exc}\n")
        return 1

    print(format_order_response(response))
    print("\n[SUCCESS] Order placed successfully.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
