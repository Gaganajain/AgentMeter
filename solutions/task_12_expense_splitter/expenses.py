class Group:
    def __init__(self, names):
        self.names = list(names)
        self.totals = {name: 0 for name in self.names}

    def add(self, payer, amount, shared_by=None):
        people = self.names if shared_by is None else list(shared_by)
        if amount <= 0:
            raise ValueError("the amount must be above 0")
        if not people or len(set(people)) != len(people):
            raise ValueError("shared_by is empty or has a name twice")
        if any(name not in self.totals for name in [payer, *people]):
            raise ValueError("unknown name")

        share, left_over = divmod(amount, len(people))
        for name in self.names:
            if name in people:
                self.totals[name] -= share + (1 if left_over > 0 else 0)
                left_over -= 1
        self.totals[payer] += amount

    def balances(self):
        return dict(self.totals)

    def settle(self):
        totals = self.balances()
        payments = []
        while any(totals.values()):
            debtor = min(self.names, key=lambda name: totals[name])
            receiver = max(self.names, key=lambda name: totals[name])
            amount = min(-totals[debtor], totals[receiver])
            totals[debtor] += amount
            totals[receiver] -= amount
            payments.append((debtor, receiver, amount))
        return payments
