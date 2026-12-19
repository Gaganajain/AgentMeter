# Fix the sales report

`report.py` reads sales from CSV text and makes a summary. The first line is
always the header `date,product,quantity,price`. The team found these problems:

1. It crashes when there is an empty line in the file. Skip lines that are empty
   or contain only spaces.
2. Products can be in quotes, like `"Pens, blue"`. The comma inside the quotes
   breaks the report.
3. `Tea`, `tea` and ` TEA ` are counted as different products. They are the same
   product. Use the spelling of the first one in the file, without the spaces
   around it.
4. One bad line stops the whole report. A line is bad if it does not have exactly
   4 values, if the quantity is not a whole number, or if the price is not a number.
   Skip bad lines and count them.
5. Refunds have a negative quantity. They must lower the totals, but right now
   they are added.

`summarise(text)` must return a dictionary like this:

    {
        "products": [("Tea", 5, 250.0), ("Pens, blue", 2, 30.0)],
        "total": 280.0,
        "skipped": 1
    }

- `products` has one `(name, total quantity, total money)` tuple per product. Sort by
  money, highest first, and by name (A to Z) when the money is equal.
- Money is rounded to 2 decimals, also in `total`.
- `skipped` is the number of bad lines. Empty lines do not count as bad.
- A file with only a header gives no products, a total of 0 and 0 skipped.
