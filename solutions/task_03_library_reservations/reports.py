def availability_report(library):
    """Return one line of text per book, joined with newlines."""
    lines = []
    for book in library.books.values():
        if book.borrowed_by is not None:
            line = f"{book.title}: on loan to {library.members[book.borrowed_by].name}"
        elif book.held_for is not None:
            line = f"{book.title}: held for {library.members[book.held_for].name}"
        else:
            line = f"{book.title}: available"
        if book.waiting:
            line += f" ({len(book.waiting)} waiting)"
        lines.append(line)
    return "\n".join(lines)
