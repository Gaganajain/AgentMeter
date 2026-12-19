import pytest

from rupees import format_rupees


@pytest.mark.parametrize("amount, expected", [
    (0, "₹0"),
    (500, "₹500"),
    (1500, "₹1,500"),
    (100000, "₹1,00,000"),
    (1234567, "₹12,34,567"),
    (1234567890, "₹1,23,45,67,890"),
    (1500.5, "₹1,500.50"),
    (20.0, "₹20"),
    (999.999, "₹1,000"),
    (-1500, "-₹1,500"),
    (-123456.78, "-₹1,23,456.78"),
    (-0.001, "₹0"),
])
def test_format_rupees(amount, expected):
    assert format_rupees(amount) == expected
