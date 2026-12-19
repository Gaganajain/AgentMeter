# Merge number ranges

In `ranges.py`, write the function `merge_ranges(ranges)`.

It receives a list of `(start, end)` tuples of whole numbers. Both ends are
part of the range. Return a new list of tuples where ranges that overlap are
joined, sorted by start.

- `[(1, 5), (3, 8)]` gives `[(1, 8)]`
- Ranges that sit directly next to each other are also joined:
  `[(1, 3), (4, 6)]` gives `[(1, 6)]`, but `[(1, 3), (5, 6)]` stays as it is
- The input can be in any order, and a tuple can be reversed: `(5, 1)` means `(1, 5)`
- An empty list gives an empty list
- Do not change the list that was passed in
