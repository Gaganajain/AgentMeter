import pytest

from ranges import merge_ranges


@pytest.mark.parametrize("ranges, expected", [
    ([(1, 5), (3, 8)], [(1, 8)]),
    ([(1, 3), (4, 6)], [(1, 6)]),
    ([(1, 3), (5, 6)], [(1, 3), (5, 6)]),
    ([(10, 12), (1, 2)], [(1, 2), (10, 12)]),
    ([(1, 10), (2, 3), (5, 6)], [(1, 10)]),
    ([(5, 1), (9, 7)], [(1, 5), (7, 9)]),
    ([], []),
    ([(-5, -3), (-2, 0), (4, 4)], [(-5, 0), (4, 4)]),
])
def test_merge_ranges(ranges, expected):
    assert merge_ranges(ranges) == expected


def test_input_is_not_changed():
    ranges = [(9, 7), (1, 2)]
    assert merge_ranges(ranges) == [(1, 2), (7, 9)]
    assert ranges == [(9, 7), (1, 2)]
