# Indian currency format

In `rupees.py`, write the function `format_rupees(amount)`.

It receives an `int` or a `float` and returns the amount in the Indian style:

- Starts with the rupee sign: `500` gives `₹500`
- Commas in the Indian way, so the last three digits together and then groups of
  two: `1234567` gives `₹12,34,567`
- If the amount, rounded to 2 decimals, is a whole number, show no decimals.
  Otherwise show exactly 2 decimals: `1500.5` gives `₹1,500.50`, `20.0` gives `₹20`
- Negative amounts have the minus sign first: `-1500` gives `-₹1,500`
- An amount that rounds to zero gives `₹0`, without a minus sign
