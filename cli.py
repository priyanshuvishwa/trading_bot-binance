#!/usr/bin/env python3
"""
cli.py

Command-line entry point for the Simplified Trading Bot.

Examples
--------
Place a MARKET order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Place a LIMIT order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

Credentials are read from environment variables (see README.md):
    BINANCE_API_KEY
    BINANCE_API_SECRET
"""

import argparse
import os
import sys

from bot.client import BinanceFuturesClient
from bot.logging_config import get_logger
from bot.orders import OrderManager


logger = get_logger()

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place MARKET or LIMIT orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "market", "limit"],
        help="Order type",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.01")
    parser.add_argument("--price", required=False, default=None, help="Limit price (required for LIMIT orders)")
    parser.add_argument(
        "--base-url",
        required=False,
        default=DEFAULT_BASE_URL,
        help=f"API base URL (default: {DEFAULT_BASE_URL})",
    )
    return parser


def load_credentials():
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    if not api_key or not api_secret:
        print(
            "ERROR: Missing credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET "
            "environment variables (see README.md).",
            file=sys.stderr,
        )
        sys.exit(1)
    return api_key, api_secret


def main():
    parser = build_arg_parser()
    args = parser.parse_args()

    api_key, api_secret = load_credentials()

    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, base_url=args.base_url)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    manager = OrderManager(client)

    result = manager.place_order(
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
    )

    if not result.success:
        print(f"FAILURE: {result.error}")
        sys.exit(1)

    print("Done.")


if __name__ == "__main__":
    main()
