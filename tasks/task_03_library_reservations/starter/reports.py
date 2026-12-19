def availability_report(library):
    """Return one line of text per book, joined with newlines."""
    lines = []
    for book in library.books.values():
        if book.borrowed_by is None:
            lines.append(f"{book.title}: available")
        else:
            lines.append(f"{book.title}: on loan")
    return "\n".join(lines)
