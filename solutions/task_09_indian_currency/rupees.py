def format_rupees(amount):
    amount = round(amount, 2)
    sign = "-" if amount < 0 else ""
    whole, decimals = f"{abs(amount):.2f}".split(".")
    groups = [whole[-3:]]
    rest = whole[:-3]
    while rest:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    text = ",".join(groups)
    return f"{sign}₹{text}" + ("" if decimals == "00" else f".{decimals}")
