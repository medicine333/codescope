class InventoryService:
    def __init__(self) -> None:
        self.stock: dict[str, int] = {}

    def deduct(self, sku_id: str, quantity: int) -> None:
        self.stock[sku_id] = self.stock.get(sku_id, 0) - quantity

    def restore(self, sku_id: str, quantity: int) -> None:
        self.stock[sku_id] = self.stock.get(sku_id, 0) + quantity
