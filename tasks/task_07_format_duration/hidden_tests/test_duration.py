import pytest

from duration import format_duration


@pytest.mark.parametrize("seconds, expected", [
    (3725, "1h 2m 5s"),
    (3600, "1h"),
    (3605, "1h 5s"),
    (120, "2m"),
    (59, "59s"),
    (60, "1m"),
    (0, "0s"),
    (90000, "25h"),
    (-65, "-1m 5s"),
    (-3600, "-1h"),
])
def test_format_duration(seconds, expected):
    assert format_duration(seconds) == expected
