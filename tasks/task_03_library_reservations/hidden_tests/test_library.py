import pytest

from library import Library
from reports import availability_report


@pytest.fixture
def lib():
    library = Library()
    library.add_book(1, "Dune")
    library.add_book(2, "Emma")
    library.add_book(3, "Ulysses")
    library.add_member(10, "Asha")
    library.add_member(20, "Ravi")
    library.add_member(30, "Meera")
    return library


def first_line(library):
    return availability_report(library).split("\n")[0]


def test_old_borrow_and_return_still_work(lib):
    lib.borrow(1, 10)
    with pytest.raises(ValueError):
        lib.borrow(1, 20)
    lib.return_book(1)
    lib.borrow(1, 20)
    assert lib.loans_of(20) == [1]


def test_loan_limit_still_works(lib):
    lib.borrow(1, 10)
    lib.borrow(2, 10)
    with pytest.raises(ValueError):
        lib.borrow(3, 10)


def test_cannot_reserve_available_book(lib):
    with pytest.raises(ValueError):
        lib.reserve(1, 10)


def test_borrower_cannot_reserve_own_book(lib):
    lib.borrow(1, 10)
    with pytest.raises(ValueError):
        lib.reserve(1, 10)


def test_cannot_reserve_twice(lib):
    lib.borrow(1, 10)
    lib.reserve(1, 20)
    with pytest.raises(ValueError):
        lib.reserve(1, 20)


def test_returned_book_is_held_for_first_in_line(lib):
    lib.borrow(1, 10)
    lib.reserve(1, 20)
    lib.reserve(1, 30)
    lib.return_book(1)
    with pytest.raises(ValueError):
        lib.borrow(1, 30)
    lib.borrow(1, 20)
    assert lib.loans_of(20) == [1]
    lib.return_book(1)
    lib.borrow(1, 30)
    assert lib.loans_of(30) == [1]


def test_reserving_a_held_book(lib):
    lib.borrow(1, 10)
    lib.reserve(1, 20)
    lib.return_book(1)
    with pytest.raises(ValueError):
        lib.reserve(1, 20)  # already held for them
    lib.reserve(1, 10)      # someone else may join the line
    assert first_line(lib) == "Dune: held for Ravi (1 waiting)"


def test_hold_stays_when_loan_limit_blocks_borrow(lib):
    lib.borrow(1, 10)
    lib.borrow(2, 20)
    lib.borrow(3, 20)
    lib.reserve(1, 20)
    lib.return_book(1)
    with pytest.raises(ValueError):
        lib.borrow(1, 20)
    assert first_line(lib) == "Dune: held for Ravi"
    lib.return_book(2)
    lib.borrow(1, 20)
    assert first_line(lib) == "Dune: on loan to Ravi"


def test_cancel_while_waiting(lib):
    lib.borrow(1, 10)
    lib.reserve(1, 20)
    lib.reserve(1, 30)
    lib.cancel_reservation(1, 20)
    lib.return_book(1)
    assert first_line(lib) == "Dune: held for Meera"


def test_cancel_hold_passes_to_next(lib):
    lib.borrow(1, 10)
    lib.reserve(1, 20)
    lib.reserve(1, 30)
    lib.return_book(1)
    lib.cancel_reservation(1, 20)
    assert first_line(lib) == "Dune: held for Meera"


def test_cancel_last_hold_makes_book_available(lib):
    lib.borrow(1, 10)
    lib.reserve(1, 20)
    lib.return_book(1)
    lib.cancel_reservation(1, 20)
    assert first_line(lib) == "Dune: available"
    lib.borrow(1, 30)


def test_cancel_without_reservation(lib):
    lib.borrow(1, 10)
    with pytest.raises(ValueError):
        lib.cancel_reservation(1, 20)


def test_unknown_ids_raise_key_error(lib):
    lib.borrow(1, 10)
    for method in (lib.borrow, lib.reserve, lib.cancel_reservation):
        with pytest.raises(KeyError):
            method(99, 10)
        with pytest.raises(KeyError):
            method(1, 99)
    with pytest.raises(KeyError):
        lib.return_book(99)


def test_report_shows_all_books_in_order(lib):
    lib.borrow(2, 10)
    lib.reserve(2, 20)
    lib.reserve(2, 30)
    assert availability_report(lib) == (
        "Dune: available\n"
        "Emma: on loan to Asha (2 waiting)\n"
        "Ulysses: available"
    )


def test_hold_ends_after_borrowing(lib):
    lib.borrow(1, 10)
    lib.reserve(1, 20)
    lib.reserve(1, 30)
    lib.return_book(1)
    lib.borrow(1, 20)
    with pytest.raises(ValueError):
        lib.cancel_reservation(1, 20)  # nothing left to cancel
    assert first_line(lib) == "Dune: on loan to Ravi (1 waiting)"
