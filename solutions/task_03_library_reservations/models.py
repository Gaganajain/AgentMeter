class Book:
    def __init__(self, book_id, title):
        self.book_id = book_id
        self.title = title
        self.borrowed_by = None  # member_id of the borrower, or None
        self.held_for = None     # member_id the book is held for, or None
        self.waiting = []        # member_ids, first come first served


class Member:
    def __init__(self, member_id, name):
        self.member_id = member_id
        self.name = name
