def expand_range(text):
    """Return the cell names in a rectangle, row by row."""
    first, last = text.upper().replace(" ", "").split(":")
    columns = sorted([ord(first[0]), ord(last[0])])
    rows = sorted([int(first[1:]), int(last[1:])])
    return [f"{chr(column)}{row}"
            for row in range(rows[0], rows[1] + 1)
            for column in range(columns[0], columns[1] + 1)]
