"""
orders.py

Order placement logic. Sits between the CLI layer and the API client layer:
- validates + normalizes input (via validators.py)
- builds a clean "order request summary" for display
- calls the client to place the order
- formats the response for display
- logs everything, and raises/handles the relevant exceptions
"""

from dataclasses import dataclass
from typing import Optional

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from bot.logging_config import get_logger
from bot.validators import ValidationError, validate_order_params

logger = get_logger()


@dataclass
class OrderResult:
    success: bool
    summary: str
    details: Optional[dict] = None
    error: Optional[str] = None


class OrderManager:
    """High-level order placement API used by the CLI."""

    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    def place_order(self, symbol, side, order_type, quantity, price=None) -> OrderResult:
        # 1. Validate & normalize input.
        try:
            clean = validate_order_params(symbol, side, order_type, quantity, price)
        except ValidationError as exc:
            logger.warning("Validation failed: %s", exc)
            return OrderResult(success=False, summary="Order rejected before submission.", error=str(exc))

        request_summary = self._format_request_summary(clean)
        print(request_summary)
        logger.info("Order request summary:\n%s", request_summary)

        # 2. Submit to Binance Futures Testnet.
        try:
            response = self.client.place_order(
                symbol=clean["symbol"],
                side=clean["side"],
                order_type=clean["order_type"],
                quantity=clean["quantity"],
                price=clean["price"],
            )
        except BinanceAPIError as exc:
            error_msg = f"Order rejected by Binance: {exc.message} (code={exc.code})"
            logger.error(error_msg)
            return OrderResult(success=False, summary="Order failed.", error=error_msg)
        except BinanceNetworkError as exc:
            error_msg = f"Network error while placing order: {exc}"
            logger.error(error_msg)
            return OrderResult(success=False, summary="Order failed.", error=error_msg)

        # 3. Format + return success result.
        details_summary = self._format_response_summary(response)
        print(details_summary)
        logger.info("Order placed successfully:\n%s", details_summary)

        return OrderResult(success=True, summary="Order placed successfully.", details=response)

    @staticmethod
    def _format_request_summary(clean: dict) -> str:
        lines = [
            "----- ORDER REQUEST SUMMARY -----",
            f"Symbol     : {clean['symbol']}",
            f"Side       : {clean['side']}",
            f"Order Type : {clean['order_type']}",
            f"Quantity   : {clean['quantity']}",
        ]
        if clean["order_type"] == "LIMIT":
            lines.append(f"Price      : {clean['price']}")
        lines.append("----------------------------------")
        return "\n".join(lines)

    @staticmethod
    def _format_response_summary(response: dict) -> str:
        order_id = response.get("orderId", "N/A")
        status = response.get("status", "N/A")
        executed_qty = response.get("executedQty", "N/A")
        avg_price = response.get("avgPrice", "N/A")

        lines = [
            "----- ORDER RESPONSE DETAILS -----",
            f"Order ID     : {order_id}",
            f"Status       : {status}",
            f"Executed Qty : {executed_qty}",
            f"Avg Price    : {avg_price}",
            "-----------------------------------",
            "SUCCESS: Order accepted by Binance Futures Testnet.",
        ]
        return "\n".join(lines)
