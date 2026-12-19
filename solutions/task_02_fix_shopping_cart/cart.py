class Cart:
    """A shopping cart. Each item is stored as name -> {"price", "quantity"}."""

    def __init__(self, items=None):
        self.items = {} if items is None else items

    def add_item(self, name, price, quantity=1):
        new_quantity = self.quantity_of(name) + quantity
        self.items[name] = {"price": price, "quantity": new_quantity}

    def remove_item(self, name, quantity=None):
        if name not in self.items:
            raise KeyError(name)
        if quantity is None or quantity >= self.items[name]["quantity"]:
            del self.items[name]
        else:
            self.items[name]["quantity"] -= quantity

    def quantity_of(self, name):
        if name not in self.items:
            return 0
        return self.items[name]["quantity"]

    def total(self, discount_percent=0):
        amount = 0
        for item in self.items.values():
            amount += item["price"] * item["quantity"]
        return round(amount * (1 - discount_percent / 100), 2)
