import pytest

from password import is_strong_password


def test_strong_password():
    assert is_strong_password("Hello123!") is True


def test_exactly_eight_characters():
    assert is_strong_password("Abcde1!x") is True


def test_every_special_character_counts():
    for special in "!@#$%^&*":
        assert is_strong_password("Hello123" + special) is True


@pytest.mark.parametrize("password", [
    "Abcd1!x",      # only 7 characters
    "hello123!",    # no uppercase
    "HELLO123!",    # no lowercase
    "HelloYou!",    # no digit
    "Hello1234?",   # "?" is not on the allowed special list
    "Hello 123!",   # has a space
])
def test_weak_passwords(password):
    assert is_strong_password(password) is False
