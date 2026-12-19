import json

from store import Store


def dump(store):
    return json.dumps(store.data)


def load(text, clock):
    store = Store(clock)
    store.data = json.loads(text)
    return store
