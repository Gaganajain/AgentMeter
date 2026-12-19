import json

from store import Store


def dump(store):
    if store.backups:
        raise RuntimeError("a transaction is open")
    return json.dumps({key: [store.get(key), store.ttl(key)] for key in store.keys()})


def load(text, clock):
    store = Store(clock)
    for key, (value, ttl) in json.loads(text).items():
        store.set(key, value, ttl)
    return store
