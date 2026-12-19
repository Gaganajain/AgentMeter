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
        if len(self.loans_of(member.member_id)) >= MAX_LOANS:
            raise ValueError("Member has reached the loan limit")
        book.borrowed_by = member.member_id

    def return_book(self, book_id):
        book = self.books[book_id]
        if book.borrowed_by is None:
            raise ValueError("Book is not on loan")
        book.borrowed_by = None
