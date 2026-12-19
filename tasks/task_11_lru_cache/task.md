# A cache with limits

`cache.py` has a simple `Cache` that keeps everything forever. Give it limits.

`Cache(max_items, max_age, clock)`:

- `max_items`: the most items it may hold (1 or more)
- `max_age`: how many seconds an item stays valid after it was last `put`
- `clock`: a function that returns the current time in seconds. Always use it,
  never the real time.

Methods:

- `put(key, value)`: stores the item, or replaces it and restarts its age. If the
  cache would hold more than `max_items`, first remove all items that are too old.
  If it is still too full, remove the item that was used least recently.
- `get(key, default=None)`: returns the value, or `default` if the key is missing
  or too old. An item is too old when its age is `max_age` or more.
- `len(cache)`: the number of items that are not too old.
- `stats()`: returns `{"hits": ..., "misses": ..., "removed": ...}`. Each `get`
  is a hit or a miss. `removed` counts only items that were removed because they
  were used least recently, not items that were too old.

"Used" means a `put` or a successful `get`. A `get` does not restart the age.
Values can be anything, including `None`: getting a stored `None` is a hit.
