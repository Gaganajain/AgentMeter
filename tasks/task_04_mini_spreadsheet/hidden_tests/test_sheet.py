import time

import pytest

from refs import expand_range
from sheet import Sheet


def make(**cells):
    sheet = Sheet()
    for cell, text in cells.items():
        sheet.set(cell, text)
    return sheet


def calc(formula, **cells):
    sheet = make(**cells)
    sheet.set("Z99", formula)
    return sheet.get("Z99")


def test_plain_values():
    sheet = make(A1="5", A2="-3.5", A3="hello", A4="")
    assert sheet.get("A1") == 5
    assert sheet.get("A2") == -3.5
    assert sheet.get("A3") == "hello"
    assert sheet.get("A4") is None
    assert sheet.get("B7") is None


def test_letter_case_does_not_matter():
    sheet = make(a1="5", B1="=a1+A1")
    assert sheet.get("A1") == 5
    assert sheet.get("b1") == 10


def test_expand_range():
    expected = ["A1", "B1", "A2", "B2"]
    assert expand_range("A1:B2") == expected
    assert expand_range("B2:A1") == expected
    assert expand_range("a2:b1") == expected
    assert expand_range("C9:C11") == ["C9", "C10", "C11"]


def test_basic_order_of_operations():
    assert calc("=1+2*3") == 7
    assert calc("=(1+2)*3") == 9
    assert calc("=10-3-2") == 5
    assert calc("=100/10/2") == 5
    assert calc("= 1.5 + 2 ") == 3.5


def test_minus_and_power():
    assert calc("=-2^2") == -4
    assert calc("=2^-1") == 0.5
    assert calc("=2^3^2") == 512
    assert calc("=(-2)^2") == 4
    assert calc("=3--2") == 5
    assert calc("=2*-3") == -6


def test_cell_references():
    assert calc("=A1*B12+C1", A1="4", B12="2.5") == 10
    assert calc("=A1", A1="hello") == "hello"
    assert calc("=A1") == 0


def test_changes_are_followed():
    sheet = make(A1="1", A2="=A1+1", A3="=A2*10")
    assert sheet.get("A3") == 20
    sheet.set("A1", "4")
    assert sheet.get("A3") == 50
    sheet.set("A2", "")
    assert sheet.get("A3") == 0


def test_functions_on_ranges():
    cells = dict(A1="1", A2="2", B1="6", B2="text")
    assert calc("=SUM(A1:B3)", **cells) == 9
    assert calc("=AVG(A1:B3)", **cells) == 3
    assert calc("=MIN(A1:B3)", **cells) == 1
    assert calc("=max(a1:b3)", **cells) == 6
    assert calc("=COUNT(A1:B3)", **cells) == 3


def test_functions_with_mixed_arguments():
    cells = dict(A1="1", A2="2", A3="3", B1="10", C1="5", D1="text")
    assert calc("=SUM(A1:A3, B1, 2*C1)", **cells) == 26
    assert calc("=COUNT(D1, E1, B1)", **cells) == 1
    assert calc("=MAX(SUM(A1:A3), 4)*2", **cells) == 12
    assert calc("=-SUM(A1:A3)^2", **cells) == -36


def test_functions_without_numbers():
    assert calc("=SUM(A1:A3)") == 0
    assert calc("=MIN(A1:A3)", A1="text") == 0
    assert calc("=MAX(A1)") == 0
    assert calc("=COUNT(A1:A3)") == 0
    assert calc("=AVG(A1:A3)") == "#DIV/0!"


@pytest.mark.parametrize("formula", [
    "=1+", "=(2", "=2)", "=FOO(1)", "=", "=A1:A2", "=SUM()", "=SUM(1,)",
    "=1+A1:A2", "=$",
])
def test_bad_formulas(formula):
    assert calc(formula) == "#ERROR!"


def test_division_by_zero():
    assert calc("=1/0") == "#DIV/0!"
    assert calc("=1/A1") == "#DIV/0!"


def test_text_in_arithmetic():
    assert calc("=A1+1", A1="hello") == "#VALUE!"
    assert calc("=-A1", A1="hello") == "#VALUE!"
    assert calc("=SUM(A1*2)", A1="hello") == "#VALUE!"


def test_cycles():
    sheet = make(A1="=A1+1", B1="=B2", B2="=B3", B3="=B1", C1="=B1*2",
                 D1="=SUM(D1:D3)", E1="5")
    for cell in ("A1", "B1", "B2", "B3", "C1", "D1"):
        assert sheet.get(cell) == "#CYCLE!"
    assert sheet.get("E1") == 5
    sheet.set("B3", "7")
    assert sheet.get("C1") == 14


def test_same_cell_twice_is_not_a_cycle():
    assert calc("=B1+C1+A1", A1="2", B1="=A1*2", C1="=A1+B1") == 12


def test_errors_spread():
    cells = dict(A1="=1/0", A2="=A1+1", A3="=1+", A4="hello")
    assert calc("=A2*2", **cells) == "#DIV/0!"
    assert calc("=A3", **cells) == "#ERROR!"
    assert calc("=SUM(A1:A2)", **cells) == "#DIV/0!"
    assert calc("=COUNT(B1:B2, A3)", **cells) == "#ERROR!"


def test_which_error_comes_first():
    cells = dict(A1="=1/0", A2="hello")
    assert calc("=A1+A2", **cells) == "#DIV/0!"
    assert calc("=(A2+1)+A1", **cells) == "#VALUE!"
    assert calc("=A1+", **cells) == "#ERROR!"


def test_speed_with_reused_cells():
    sheet = make(A1="1")
    for row in range(2, 41):
        sheet.set(f"A{row}", f"=A{row - 1}+A{row - 1}")
    start = time.time()
    assert sheet.get("A40") == 2 ** 39
    assert time.time() - start < 1
