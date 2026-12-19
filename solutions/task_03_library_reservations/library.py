from models import Book, Member

MAX_LOANS = 2


class Library:
    def __init__(self):
        self.books = {}
        self.members = {}

    def add_book(self, book_id, title):
        self.books[book_id] = Book(book_id, title)

    def add_member(self, member_id, name):
        self.members[member_id] = Member(member_id, name)

    def loans_of(self, member_id):
        """Return the ids of all books this member has on loan."""
        return [b.book_id for b in self.books.values() if b.borrowed_by == member_id]

    def borrow(self, book_id, member_id):
        book = self.books[book_id]
        member = self.members[member_id]
        if book.borrowed_by is not None:
            raise ValueError("Book is already on loan")
        if book.held_for is not None and book.held_for != member_id:
            raise ValueError("Book is held for another member")
        if len(self.loans_of(member.member_id)) >= MAX_LOANS:
            raise ValueError("Member has reached the loan limit")
        book.borrowed_by = member.member_id
        book.held_for = None

    def return_book(self, book_id):
        book = self.books[book_id]
        if book.borrowed_by is None:
            raise ValueError("Book is not on loan")
        book.borrowed_by = None
        self._hold_for_next(book)

    def reserve(self, book_id, member_id):
        book = self.books[book_id]
        self.members[member_id]  # raises KeyError if unknown
        if book.borrowed_by is None and book.held_for is None:
            raise ValueError("Book is available")
        if member_id in (book.borrowed_by, book.held_for):
            raise ValueError("Member already has this book or a hold on it")
        if member_id in book.waiting:
            raise ValueError("Member is already waiting")
        book.waiting.append(member_id)

    def cancel_reservation(self, book_id, member_id):
        book = self.books[book_id]
        self.members[member_id]  # raises KeyError if unknown
        if book.held_for == member_id:
            self._hold_for_next(book)
        elif member_id in book.waiting:
            book.waiting.remove(member_id)
        else:
            raise ValueError("Member has no reservation for this book")

    def _hold_for_next(self, book):
        """Hold the book for the next person waiting, or make it available."""
        book.held_for = book.waiting.pop(0) if book.waiting else None
