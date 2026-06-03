"""
Order placement logic — sits between the client (HTTP layer) and CLI.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, Optional

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logging

logger = setup_logging().getChild("orders")


@dataclass
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None

    def summary(self) -> str:
        parts = [
            f"Symbol     : {self.symbol}",
            f"Side       : {self.side}",
            f"Type       : {self.order_type}",
            f"Quantity   : {self.quantity}",
        ]
        if self.price is not None:
            parts.append(f"Price      : {self.price}")
        if self.stop_price is not None:
            parts.append(f"Stop Price : {self.stop_price}")
        return "\n".join(parts)


@dataclass
class OrderResult:
    order_id: int
    symbol: str
    side: str
    order_type: str
    status: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    raw: Dict[str, Any] = field(repr=False)

    def summary(self) -> str:
        return (
            f"Order ID   : {self.order_id}\n"
            f"Symbol     : {self.symbol}\n"
            f"Side       : {self.side}\n"
            f"Type       : {self.order_type}\n"
            f"Status     : {self.status}\n"
            f"Orig Qty   : {self.orig_qty}\n"
            f"Exec Qty   : {self.executed_qty}\n"
            f"Avg Price  : {self.avg_price}"
        )

    @classmethod
    def from_response(cls, data: Dict[str, Any]) -> "OrderResult":
        return cls(
            order_id=data["orderId"],
            symbol=data["symbol"],
            side=data["side"],
            order_type=data["type"],
            status=data["status"],
            orig_qty=data.get("origQty", "N/A"),
            executed_qty=data.get("executedQty", "N/A"),
            avg_price=data.get("avgPrice", data.get("price", "N/A")),
            raw=data,
        )


def place_order(client: BinanceClient, req: OrderRequest) -> OrderResult:
    """
    Build Binance API params from an OrderRequest and call client.new_order().
    Returns an OrderResult on success; raises BinanceAPIError on failure.
    """
    params: Dict[str, Any] = {
        "symbol": req.symbol,
        "side": req.side,
        "type": req.order_type,
        "quantity": str(req.quantity),
    }

    if req.order_type == "LIMIT":
        if req.price is None:
            raise ValueError("Price is required for LIMIT orders.")
        params["price"] = str(req.price)
        params["timeInForce"] = "GTC"

    elif req.order_type == "STOP_MARKET":
        if req.stop_price is None:
            raise ValueError("Stop price is required for STOP_MARKET orders.")
        params["stopPrice"] = str(req.stop_price)

    logger.info(
        "Placing %s %s order — symbol=%s qty=%s price=%s stop=%s",
        req.side,
        req.order_type,
        req.symbol,
        req.quantity,
        req.price,
        req.stop_price,
    )

    try:
        response = client.new_order(**params)
    except BinanceAPIError as exc:
        logger.error("Order failed: %s", exc)
        raise
    except Exception as exc:
        logger.error("Unexpected error placing order: %s", exc)
        raise

    result = OrderResult.from_response(response)
    logger.info(
        "Order placed successfully — id=%s status=%s execQty=%s avgPrice=%s",
        result.order_id,
        result.status,
        result.executed_qty,
        result.avg_price,
    )
    return result
