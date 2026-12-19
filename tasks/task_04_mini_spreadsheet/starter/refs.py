def expand_range(text):
    """Return the cell names in a range. Only works inside one column so far."""
    first, last = text.split(":")
    column = first[0]
    return [f"{column}{row}" for row in range(int(first[1:]), int(last[1:]) + 1)]
