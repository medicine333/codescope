from dataclasses import dataclass


@dataclass
class Order:
    order_id: str
    user_id: str
    amount: int
    stock_locked: int
    status: str = "CREATED"


class OrderService:
    def __init__(self) -> None:
        self.orders: dict[str, Order] = {}

    def create_order(self, order_id: str, user_id: str, amount: int, stock_locked: int) -> Order:
        order = Order(order_id=order_id, user_id=user_id, amount=amount, stock_locked=stock_locked)
        self.orders[order_id] = order
        return order

    def mark_paid(self, order_id: str) -> Order:
        order = self.orders[order_id]
        order.status = "PAID"
        return order

    def cancel_order(self, order_id: str) -> Order:
        order = self.orders[order_id]
        order.status = "CANCELLED"
        return order
