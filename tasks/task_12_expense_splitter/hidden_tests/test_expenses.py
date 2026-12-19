import pytest

from expenses import Group


@pytest.fixture
def group():
    return Group(["Asha", "Ravi", "Meera"])


def test_even_split(group):
    group.add("Asha", 300)
    assert group.balances() == {"Asha": 200, "Ravi": -100, "Meera": -100}


def test_uneven_split(group):
    group.add("Meera", 100)
    assert group.balances() == {"Asha": -34, "Ravi": -33, "Meera": 67}
    group.add("Meera", 101)
    assert group.balances() == {"Asha": -68, "Ravi": -67, "Meera": 135}


def test_shared_by_some(group):
    group.add("Asha", 200, ["Asha", "Ravi"])
    assert group.balances() == {"Asha": 100, "Ravi": -100, "Meera": 0}


def test_payer_not_included(group):
    group.add("Asha", 100, ["Ravi", "Meera"])
    assert group.balances() == {"Asha": 100, "Ravi": -50, "Meera": -50}


def test_extra_paisa_follows_group_order(group):
    group.add("Asha", 101, ["Meera", "Ravi"])
    assert group.balances() == {"Asha": 101, "Ravi": -51, "Meera": -50}


@pytest.mark.parametrize("payer, amount, shared_by", [
    ("Asha", 0, None), ("Asha", -5, None), ("Nobody", 100, None),
    ("Asha", 100, []), ("Asha", 100, ["Ravi", "Ravi"]), ("Asha", 100, ["Ravi", "Nobody"]),
])
def test_bad_input_changes_nothing(group, payer, amount, shared_by):
    with pytest.raises(ValueError):
        group.add(payer, amount, shared_by)
    assert group.balances() == {"Asha": 0, "Ravi": 0, "Meera": 0}


def test_settle_biggest_first():
    group = Group(["A", "B", "C", "D"])
    group.add("C", 500, ["A"])
    group.add("D", 300, ["B"])
    group.add("C", 100, ["B"])
    # Now A owes 500, B owes 400, C gets 600 and D gets 300.
    assert group.settle() == [("A", "C", 500), ("B", "D", 300), ("B", "C", 100)]


def test_settle_ties_use_group_order():
    group = Group(["A", "B", "C", "D"])
    group.add("D", 100, ["B"])
    group.add("C", 100, ["A"])
    assert group.settle() == [("A", "C", 100), ("B", "D", 100)]


def test_settle_changes_nothing(group):
    group.add("Asha", 300)
    first = group.settle()
    assert first == [("Ravi", "Asha", 100), ("Meera", "Asha", 100)]
    assert group.settle() == first
    assert group.balances() == {"Asha": 200, "Ravi": -100, "Meera": -100}


def test_returned_balances_are_a_copy(group):
    group.add("Asha", 300)
    group.balances()["Asha"] = 0
    assert group.balances()["Asha"] == 200
    assert Group(["A"]).settle() == []
