import csv


def summarise(text):
    products = {}  # lower case name -> [name, quantity, money]
    skipped = 0
    lines = [line for line in text.splitlines()[1:] if line.strip()]
    for values in csv.reader(lines, skipinitialspace=True):
        try:
            _, product, quantity, price = values
            quantity = int(quantity)
            price = float(price)
        except ValueError:
            skipped += 1
            continue
        name = product.strip()
        entry = products.setdefault(name.lower(), [name, 0, 0])
        entry[1] += quantity
        entry[2] += quantity * price

    rows = [(name, quantity, round(money, 2)) for name, quantity, money in products.values()]
    rows.sort(key=lambda row: (-row[2], row[0]))
    total = round(sum(money for _, _, money in products.values()), 2)
    return {"products": rows, "total": total, "skipped": skipped}
