# Fix the shopping cart

`cart.py` has a `Cart` class. Customers have reported these problems:

1. "I opened a brand new cart and it already had someone else's items in it."
2. "I added 2 apples, then 3 more apples, and the cart says I have 3."
   Adding an item that is already in the cart must increase its quantity.
   The price from the latest `add_item` call is used for all of them.
3. "I used a 10% discount code on a 200 rupee order and it only took off 10 rupees."
   `discount_percent` is a percentage.

Fix all three problems. Also add this missing behaviour:

4. `remove_item(name, quantity)` should remove only that many of the item.
   If the quantity drops to zero or below, the item leaves the cart completely.
   If `quantity` is not given, remove the item completely (as it does today).
   Removing an item that is not in the cart raises `KeyError`.

`total()` must return the amount rounded to 2 decimal places.
Do not rename the class or its methods.
