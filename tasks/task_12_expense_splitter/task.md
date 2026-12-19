# Split group expenses

`expenses.py` has a `Group` class for friends who share costs. It only works when
everyone shares everything and the numbers divide nicely. Fix and extend it.

All amounts are whole numbers of **paise** (no decimals anywhere).

- `Group(names)`: the people in the group, in order.
- `add(payer, amount, shared_by=None)`: `payer` paid `amount` for the people in the
  list `shared_by`. If it is not given, everyone in the group shares it. The payer
  is only included if they are in the list.
  - Split the amount equally. If it does not divide evenly, the first people in
    **group order** (not in the order of `shared_by`) pay 1 paisa more until it adds
    up. So 100 between A, B and C is 34, 33 and 33.
  - Raise `ValueError`, and change nothing, if the amount is not above 0, if
    `shared_by` is empty or has the same name twice, or if any name is not in the group.
- `balances()`: a dictionary with every person's balance, in paise. Positive
  means they get money back, negative means they owe money.
- `settle()`: a list of `(from, to, amount)` payments that bring every balance
  to zero. Repeat this until all balances are zero: the person who owes the most
  pays the person who gets back the most, as much as possible (the smaller of the
  two amounts). When people are tied, the one who comes first in the group goes
  first. `settle` only suggests payments, so it must not change the balances.
