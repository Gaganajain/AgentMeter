import pytest

from cart import Cart


def test_new_carts_do_not_share_items():
    first = Cart()
    first.add_item("apple", 10)
    second = Cart()
    assert second.quantity_of("apple") == 0
    assert second.total() == 0


def test_adding_same_item_increases_quantity():
    cart = Cart()
    cart.add_item("apple", 10, 2)
    cart.add_item("apple", 10, 3)
    assert cart.quantity_of("apple") == 5
    assert cart.total() == 50


def test_latest_price_is_used_for_all():
    cart = Cart()
    cart.add_item("apple", 10, 2)
    cart.add_item("apple", 12, 1)
    assert cart.total() == 36


def test_discount_is_a_percentage():
    cart = Cart()
    cart.add_item("shirt", 100, 2)
    assert cart.total(discount_percent=10) == 180


def test_total_without_discount():
    cart = Cart()
    cart.add_item("pen", 5, 3)
    cart.add_item("book", 50)
    assert cart.total() == 65


def test_total_is_rounded():
    cart = Cart()
    cart.add_item("sweet", 3.33, 1)
    assert cart.total(discount_percent=10) == 3.0


def test_remove_some():
    cart = Cart()
    cart.add_item("apple", 10, 5)
    cart.remove_item("apple", 2)
    assert cart.quantity_of("apple") == 3


def test_remove_down_to_zero_or_below():
    cart = Cart()
    cart.add_item("apple", 10, 2)
    cart.add_item("pear", 10, 2)
    cart.remove_item("apple", 2)
    cart.remove_item("pear", 9)
    assert cart.quantity_of("apple") == 0
    assert cart.quantity_of("pear") == 0
    assert cart.total() == 0
    # The items must be gone, so removing them again is an error.
    for name in ("apple", "pear"):
        with pytest.raises(KeyError):
            cart.remove_item(name)


def test_remove_everything_by_default():
    cart = Cart()
    cart.add_item("apple", 10, 5)
    cart.remove_item("apple")
    assert cart.quantity_of("apple") == 0


def test_remove_missing_item_raises_key_error():
    cart = Cart()
    with pytest.raises(KeyError):
        cart.remove_item("ghost")
    with pytest.raises(KeyError):
        cart.remove_item("ghost", 1)
