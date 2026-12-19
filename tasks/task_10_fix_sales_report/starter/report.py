def summarise(text):
    lines = text.split("\n")[1:]
    products = {}
    for line in lines:
        date, product, quantity, price = line.split(",")
        quantity = abs(int(quantity))
        if product not in products:
            products[product] = [0, 0]
        products[product][0] += quantity
        products[product][1] += quantity * float(price)

    rows = [(name, values[0], values[1]) for name, values in products.items()]
    rows.sort(key=lambda row: row[2])
    return {"products": rows, "total": sum(row[2] for row in rows)}
