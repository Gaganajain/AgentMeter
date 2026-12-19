class Group:
    def __init__(self, names):
        self.names = names
        self.totals = {name: 0 for name in names}

    def add(self, payer, amount):
        share = amount // len(self.names)
        for name in self.names:
            self.totals[name] -= share
        self.totals[payer] += amount

    def balances(self):
        return self.totals

    def settle(self):
        payments = []
        for debtor in self.names:
            for receiver in self.names:
                if self.totals[debtor] < 0 and self.totals[receiver] > 0:
                    amount = min(-self.totals[debtor], self.totals[receiver])
                    self.totals[debtor] += amount
                    self.totals[receiver] -= amount
                    payments.append((debtor, receiver, amount))
        return payments
