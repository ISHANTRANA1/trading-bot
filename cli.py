#!/usr/bin/env python3
"""
cli.py — Command-line entry point for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

# Stop-Market BUY (bonus order type)
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000

# Pass credentials via flags (override .env)
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01
"""

from __future__ import annotations

import argparse
import os
import sys
import textwrap
from pathlib import Path

# ---------------------------------------------------------------------------
# Allow running from repo root without installing the package
# ---------------------------------------------------------------------------
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv  # pip install python-dotenv

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logging
from bot.orders import OrderRequest, place_order
from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

load_dotenv()
logger = setup_logging().getChild("cli")

# ── ANSI colour helpers ─────────────────────────────────────────────────────
_GREEN = "\033[92m"
_RED = "\033[91m"
_CYAN = "\033[96m"
_BOLD = "\033[1m"
_RESET = "\033[0m"


def _ok(msg: str) -> str:
    return f"{_GREEN}{_BOLD}✔  {msg}{_RESET}"


def _err(msg: str) -> str:
    return f"{_RED}{_BOLD}✘  {msg}{_RESET}"


def _header(title: str) -> str:
    bar = "─" * 50
    return f"\n{_CYAN}{_BOLD}{bar}\n  {title}\n{bar}{_RESET}"


# ── Argument parser ─────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=textwrap.dedent(
            """\
            Binance Futures Testnet — order placement CLI
            ─────────────────────────────────────────────
            Credentials are read from environment variables (or .env file):
              BINANCE_TESTNET_API_KEY
              BINANCE_TESTNET_API_SECRET

            They can also be supplied via --api-key / --api-secret flags.
            """
        ),
    )

    # Credential overrides
    creds = parser.add_argument_group("credentials (optional — override .env)")
    creds.add_argument("--api-key", metavar="KEY", help="Binance testnet API key")
    creds.add_argument("--api-secret", metavar="SECRET", help="Binance testnet API secret")

    # Order parameters
    order = parser.add_argument_group("order parameters")
    order.add_argument("--symbol", required=True, metavar="SYMBOL",
                       help="Trading pair, e.g. BTCUSDT")
    order.add_argument("--side", required=True, metavar="BUY|SELL",
                       help="Order side: BUY or SELL")
    order.add_argument("--type", required=True, dest="order_type",
                       metavar="MARKET|LIMIT|STOP_MARKET",
                       help="Order type")
    order.add_argument("--quantity", required=True, metavar="QTY",
                       help="Order quantity (base asset)")
    order.add_argument("--price", metavar="PRICE",
                       help="Limit price (required for LIMIT orders)")
    order.add_argument("--stop-price", metavar="STOP_PRICE",
                       help="Stop price (required for STOP_MARKET orders)")

    # Misc
    parser.add_argument("--base-url", default="https://testnet.binancefuture.com",
                        help="Binance Futures base URL (default: testnet)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate inputs and print request summary without placing the order")

    return parser


# ── Main ────────────────────────────────────────────────────────────────────

def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # ── 1. Validate inputs ──────────────────────────────────────────────────
    print(_header("INPUT VALIDATION"))
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValidationError as exc:
        print(_err(f"Validation failed: {exc}"))
        logger.error("Validation error: %s", exc)
        return 1

    req = OrderRequest(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )

    print(_ok("All inputs are valid"))
    print(_header("ORDER REQUEST SUMMARY"))
    print(req.summary())

    if args.dry_run:
        print(f"\n{_CYAN}[DRY RUN] No order was placed.{_RESET}")
        logger.info("Dry run — order not placed. params=%s", req)
        return 0

    # ── 2. Resolve credentials ──────────────────────────────────────────────
    api_key = args.api_key or os.getenv("BINANCE_TESTNET_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_TESTNET_API_SECRET", "")

    if not api_key or not api_secret:
        print(_err(
            "API credentials not found.\n"
            "  Set BINANCE_TESTNET_API_KEY and BINANCE_TESTNET_API_SECRET in .env,\n"
            "  or pass --api-key / --api-secret."
        ))
        logger.error("Missing API credentials.")
        return 1

    # ── 3. Place order ──────────────────────────────────────────────────────
    print(_header("PLACING ORDER …"))
    try:
        client = BinanceClient(api_key, api_secret, base_url=args.base_url)
        result = place_order(client, req)
    except BinanceAPIError as exc:
        print(_err(f"Binance API error [{exc.code}]: {exc.message}"))
        logger.error("BinanceAPIError: code=%s msg=%s", exc.code, exc.message)
        return 1
    except (ConnectionError, TimeoutError) as exc:
        print(_err(f"Network error: {exc}"))
        logger.error("Network error: %s", exc)
        return 1
    except Exception as exc:
        print(_err(f"Unexpected error: {exc}"))
        logger.exception("Unexpected exception")
        return 1

    # ── 4. Print result ─────────────────────────────────────────────────────
    print(_header("ORDER RESPONSE"))
    print(result.summary())
    print()
    print(_ok("Order placed successfully!"))
    logger.info("CLI completed successfully for order %s", result.order_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
