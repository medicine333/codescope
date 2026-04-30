class PaymentService:
    def __init__(self) -> None:
        self.refunds: dict[str, int] = {}

    def charge(self, order_id: str, amount: int) -> dict:
        return {"order_id": order_id, "amount": amount, "status": "SUCCESS"}

    def refund(self, order_id: str, amount: int) -> dict:
        self.refunds[order_id] = amount
        return {"order_id": order_id, "amount": amount, "status": "SUCCESS"}
