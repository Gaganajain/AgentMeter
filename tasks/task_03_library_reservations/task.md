# Add reservations to the library

This small library app has three files:

- `models.py`: the `Book` and `Member` classes
- `library.py`: the `Library` class, with borrowing and returning
- `reports.py`: a text report about all books

Members want to reserve books that are not available right now. Add this
feature. You will need to change all three files. Existing behaviour must keep
working.

A book is always in one of three states: **available**, **on loan** to a
member, or **held** for a member who reserved it. Each book also has a waiting
list, first come first served.

## `Library.reserve(book_id, member_id)`

Adds the member to the end of the book's waiting list. Raise `ValueError` if:

- the book is available (they should just borrow it)
- the member already has this book on loan
- the book is already held for this member
- the member is already on the waiting list

## `Library.return_book(book_id)`

If someone is waiting, the book becomes held for the first person on the
waiting list, and that person leaves the waiting list. If nobody is waiting,
the book becomes available, as today.

## `Library.borrow(book_id, member_id)`

- If the book is held for this member, they can borrow it and the hold ends.
- If it is held for someone else, raise `ValueError`.
- The existing loan limit still applies. If the limit stops a member from
  borrowing a book held for them, the hold stays.

## `Library.cancel_reservation(book_id, member_id)`

- If the member is on the waiting list, remove them from it.
- If the book is held for the member, the hold passes to the next person on
  the waiting list. If nobody is waiting, the book becomes available.
- Otherwise raise `ValueError`.

## `availability_report(library)` in `reports.py`

Still one line per book, in the order the books were added. The formats are:

    Dune: available
    Dune: on loan to Asha
    Dune: held for Ravi

If people are on the waiting list, add the count at the end of the line:

    Dune: on loan to Asha (2 waiting)
    Dune: held for Ravi (1 waiting)

Unknown book or member ids must raise `KeyError` in all the `Library` methods.
