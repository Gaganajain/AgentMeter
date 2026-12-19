import re


class Store:
    def __init__(self, clock):
        self.clock = clock
        self.data = {}     # key -> (value, time when it expires or None)
        self.backups = []  # one copy of the data per open transaction

    def _entry(self, key):
        """Return (value, expires) for a key, or None if missing or expired."""
        entry = self.data.get(key)
        if entry and entry[1] is not None and self.clock() >= entry[1]:
            return None
        return entry

    def set(self, key, value, ttl=None):
        self.data[key] = (value, None if ttl is None else self.clock() + ttl)

    def get(self, key):
        entry = self._entry(key)
        return entry[0] if entry else None

    def delete(self, key):
        existed = self._entry(key) is not None
        self.data.pop(key, None)
        return existed

    def ttl(self, key):
        entry = self._entry(key)
        if entry is None or entry[1] is None:
            return None
        return entry[1] - self.clock()

    def incr(self, key, by=1):
        value, expires = self._entry(key) or ("0", None)
        if not re.fullmatch(r"-?[0-9]+", value):
            raise ValueError("value is not a whole number")
        result = int(value) + by
        self.data[key] = (str(result), expires)
        return result

    def keys(self, prefix=""):
        return sorted(k for k in self.data
                      if k.startswith(prefix) and self._entry(k) is not None)

    def count(self, value):
        return sum(1 for key in self.keys() if self.get(key) == value)

    def begin(self):
        self.backups.append(dict(self.data))

    def commit(self):
        self._close_transaction()

    def rollback(self):
        self.data = self._close_transaction()

    def _close_transaction(self):
        if not self.backups:
            raise RuntimeError("no transaction is open")
        return self.backups.pop()
