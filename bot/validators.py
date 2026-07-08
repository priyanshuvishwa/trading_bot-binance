"""
validators.py

Input validation for order parameters, kept separate from the CLI and the
API client so validation rules can be unit tested / reused independently.
"""

import re
from decimal import Decimal, InvalidOperation

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}

# Basic Binance USDT-M perpetual symbol pattern, e.g. BTCUSDT, ETHUSDT, 1000SHIBUSDT.
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{2,17}USDT$")


class ValidationError(Exception):
    """Raised when user-supplied order parameters are invalid."""


def validate_symbol(symbol: str) -> str:
    if not symbol:
        raise ValidationError("Symbol is required (e.g. BTCUSDT).")
    symbol = symbol.strip().upper()
    if not _SYMBOL_RE.match(symbol):
        raise ValidationError(
            f"'{symbol}' does not look like a valid USDT-M futures symbol "
            "(expected format like BTCUSDT, ETHUSDT)."
        )
    return symbol


def validate_side(side: str) -> str:
    if not side:
        raise ValidationError("Side is required (BUY or SELL).")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    if not order_type:
        raise ValidationError("Order type is required (MARKET or LIMIT).")
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity) -> Decimal:
    try:
        qty = Decimal(str(quantity))
    except (InvalidOperation, TypeError):
        raise ValidationError(f"Quantity must be a number, got '{quantity}'.")
    if qty <= 0:
        raise ValidationError("Quantity must be greater than 0.")
    return qty


def validate_price(price, order_type: str) -> Decimal | None:
    """
    Price is required for LIMIT orders and must be omitted / ignored for MARKET.
    """
    if order_type == "LIMIT":
        if price is None:
            raise ValidationError("Price is required for LIMIT orders.")
        try:
            price_dec = Decimal(str(price))
        except (InvalidOperation, TypeError):
            raise ValidationError(f"Price must be a number, got '{price}'.")
        if price_dec <= 0:
            raise ValidationError("Price must be greater than 0.")
        return price_dec

    # MARKET orders ignore price even if the user supplied one.
    return None


def validate_order_params(symbol: str, side: str, order_type: str, quantity, price=None):
    """
    Validate a full set of order parameters at once.
    Returns a dict of cleaned/normalized values.
    Raises ValidationError on the first invalid field found.
    """
    clean_symbol = validate_symbol(symbol)
    clean_side = validate_side(side)
    clean_type = validate_order_type(order_type)
    clean_qty = validate_quantity(quantity)
    clean_price = validate_price(price, clean_type)

    return {
        "symbol": clean_symbol,
        "side": clean_side,
        "order_type": clean_type,
        "quantity": clean_qty,
        "price": clean_price,
    }
