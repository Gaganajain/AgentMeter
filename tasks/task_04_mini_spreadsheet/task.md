# Finish the mini spreadsheet

This spreadsheet has three files:

- `refs.py`: works with cell names and ranges
- `formula.py`: works out the value of a formula
- `sheet.py`: the `Sheet` class that stores the cells

Right now it only handles plain values and formulas like `=1+2`. Make it
support everything below. You may add functions and change how the files work
together, but `Sheet.set(cell, text)`, `Sheet.get(cell)` and
`expand_range(text)` must keep their names and arguments.

## Cells

- `set` always receives a string. `get` returns the cell's current value.
- Cell names are a letter A-Z and a row number, like `B12`. Upper and lower
  case mean the same cell, in `set`, in `get` and inside formulas.
- A cell that was never set, or was set to `""`, is empty: `get` returns `None`.
- Text that is a plain number, like `5` or `-3.5`, becomes a number.
- Text that starts with `=` is a formula. Anything else stays a string.
- When a cell changes, every formula that uses it must give the new value.

## `expand_range(text)`

Returns the cell names in a rectangle, row by row, in upper case:
`expand_range("A1:B2")` returns `["A1", "B1", "A2", "B2"]`. The corners can be
given in any order, so `"B2:A1"` gives the same list.

## Formulas

- Numbers (also decimals), cell names, `+ - * /`, `^` (power), brackets, and a
  minus sign in front of a value. Spaces are ignored.
- Usual order: `^` first, then the minus sign in front, then `* /`, then `+ -`.
  So `=-2^2` is `-4`, and `=2^-1` is `0.5`.
- `+ - * /` work from left to right. `^` works from right to left, so
  `=2^3^2` is `512`.
- An empty cell counts as 0. A formula that is only a cell name, like `=A1`,
  gives that cell's value, also when it is a string (or 0 when it is empty).
- Functions `SUM`, `AVG`, `MIN`, `MAX`, `COUNT` in any letter case. They take
  one or more arguments separated by commas. Each argument is a range, a cell
  name, or any other expression: `=SUM(A1:A3, B1, 2*C1)`. Functions can be
  inside other functions.
- When an argument is a range or a single cell name, empty cells and strings
  in it are skipped.
- If there are no numbers at all, `SUM`, `MIN`, `MAX` and `COUNT` give 0 and
  `AVG` gives `"#DIV/0!"`.

## Errors

`get` never raises an exception for a bad formula. It returns one of these strings:

- `"#ERROR!"`: the formula is not written correctly, e.g. `=1+`, `=(2`, `=FOO(1)`,
  or uses a range outside a function
- `"#DIV/0!"`: division by zero
- `"#VALUE!"`: a string is used in arithmetic, e.g. `=A1+1` when A1 is `hello`
- `"#CYCLE!"`: the cell depends on itself, directly or through other cells,
  or it uses a cell that does

An error spreads: a formula that uses a cell with an error gives that same
error, also when the cell is inside a range. If there are several, the first
one from left to right counts. `"#ERROR!"` for a badly written formula always
comes first, whatever cells it uses.

## Speed

Sheets can reuse cells many times. With `A1` = 1, `A2` = `=A1+A1`,
`A3` = `=A2+A2` and so on up to `A40`, reading `A40` must take less than a second.
