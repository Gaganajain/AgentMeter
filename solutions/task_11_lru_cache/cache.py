class Cache:
    def __init__(self, max_items, max_age, clock):
        self.max_items = max_items
        self.max_age = max_age
        self.clock = clock
        self.items = {}  # key -> (value, time of put), least recently used first
        self.hits = 0
        self.misses = 0
        self.removed = 0

    def _too_old(self, key):
        return self.clock() - self.items[key][1] >= self.max_age

    def put(self, key, value):
        self.items.pop(key, None)
        if len(self.items) >= self.max_items:
            self.items = {k: v for k, v in self.items.items() if not self._too_old(k)}
        if len(self.items) >= self.max_items:
            del self.items[next(iter(self.items))]
            self.removed += 1
        self.items[key] = (value, self.clock())

    def get(self, key, default=None):
        if key not in self.items or self._too_old(key):
            self.misses += 1
            return default
        self.hits += 1
        self.items[key] = self.items.pop(key)  # move to the end: used just now
        return self.items[key][0]

    def __len__(self):
        return sum(1 for key in self.items if not self._too_old(key))

    def stats(self):
        return {"hits": self.hits, "misses": self.misses, "removed": self.removed}
