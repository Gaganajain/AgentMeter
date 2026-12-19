class Cart:
    """A shopping cart. Each item is stored as name -> {"price", "quantity"}."""

    def __init__(self, items={}):
        self.items = items

    def add_item(self, name, price, quantity=1):
        self.items[name] = {"price": price, "quantity": quantity}

    def remove_item(self, name):
        del self.items[name]

    def quantity_of(self, name):
        if name not in self.items:
            return 0
        return self.items[name]["quantity"]

    def total(self, discount_percent=0):
        amount = 0
        for item in self.items.values():
            amount += item["price"] * item["quantity"]
        return round(amount - discount_percent, 2)
