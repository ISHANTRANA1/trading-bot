"""
Input validation for trading bot CLI parameters.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}
VALID_SIDES = {"BUY", "SELL"}

# Binance Futures symbols are uppercase alphanumeric (e.g. BTCUSDT, ETHUSDT)
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{3,20}$")


class ValidationError(ValueError):
    """Raised when user-supplied input fails validation."""


def validate_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if not _SYMBOL_RE.match(s):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. "
            "Expected uppercase letters/digits, e.g. BTCUSDT."
        )
    return s


def validate_side(side: str) -> str:
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(VALID_SIDES)}."
        )
    return s


def validate_order_type(order_type: str) -> str:
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(VALID_ORDER_TYPES)}."
        )
    return t


def validate_quantity(qty: str) -> Decimal:
    try:
        q = Decimal(str(qty))
    except InvalidOperation:
        raise ValidationError(f"Invalid quantity '{qty}'. Must be a positive number.")
    if q <= 0:
        raise ValidationError(f"Quantity must be positive, got {q}.")
    return q


def validate_price(price: Optional[str], order_type: str) -> Optional[Decimal]:
    """
    Price is required for LIMIT and STOP_MARKET orders.
    Returns None for MARKET orders.
    """
    if order_type == "MARKET":
        if price is not None:
            # Allow but ignore price for MARKET
            pass
        return None

    if price is None:
        raise ValidationError(
            f"Price is required for {order_type} orders."
        )

    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValidationError(f"Invalid price '{price}'. Must be a positive number.")

    if p <= 0:
        raise ValidationError(f"Price must be positive, got {p}.")

    return p


def validate_stop_price(stop_price: Optional[str], order_type: str) -> Optional[Decimal]:
    """Stop price is required for STOP_MARKET orders."""
    if order_type != "STOP_MARKET":
        return None

    if stop_price is None:
        raise ValidationError("--stop-price is required for STOP_MARKET orders.")

    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValidationError(f"Invalid stop price '{stop_price}'. Must be a positive number.")

    if sp <= 0:
        raise ValidationError(f"Stop price must be positive, got {sp}.")

    return sp
