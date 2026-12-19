class Store:
    def __init__(self, clock):
        self.clock = clock
        self.data = {}

    def set(self, key, value):
        self.data[key] = value

    def get(self, key):
        return self.data.get(key)

    def delete(self, key):
        del self.data[key]
