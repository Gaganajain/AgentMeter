# Expiry, transactions and snapshots for the key-value store

This small in-memory database has three files:

- `store.py`: the `Store` class
- `commands.py`: runs text commands, like a tiny Redis
- `snapshot.py`: saves a store as text and loads it again

Add the features below. All keys and values are strings.
`Store(clock)` receives a function that returns the current time in seconds.
Always use `clock()`, never the real time.

## `Store`

- `set(key, value, ttl=None)`: stores the value. With a `ttl`, the key expires
  that many seconds from now. Setting a key again replaces its old expiry, so
  without a `ttl` the key no longer expires.
- `get(key)`: the value, or `None` if there is no such key.
- `delete(key)`: returns `True` if the key existed, otherwise `False`.
- `ttl(key)`: seconds left, or `None` if the key does not exist or never expires.
- `incr(key, by=1)`: adds a whole number, stores the result as a string and
  returns it as an `int`. A missing key counts as 0. The key keeps its expiry.
  If the value is not a whole number, raise `ValueError` and change nothing.
- `keys(prefix="")`: sorted list of the keys that start with `prefix`.
- `count(value)`: how many keys have this value.

A key is expired as soon as its time left is 0. An expired key behaves exactly
like a key that does not exist, in every method.

## Transactions

- `begin()` starts a transaction. Transactions can be nested.
- `rollback()` undoes every change since the latest `begin()` that is still
  open, including changes to expiry, and closes that transaction.
- `commit()` keeps the changes and closes only the latest transaction. If there
  is an outer transaction, its `rollback()` still undoes those changes.
- Both raise `RuntimeError` if no transaction is open.
- Time does not roll back. If a key's expiry time has passed, the key is gone
  after a rollback too.

## `run(store, line)` in `commands.py`

Runs one command and returns a string. Command names work in any letter case.
Arguments with spaces can be put in double quotes: `SET city "New Delhi"`.
An empty argument is written as `""`.

| Command | Returns |
|---|---|
| `SET key value` | `OK` |
| `SET key value EX seconds` | `OK` (`EX` in any case; `seconds` is a whole number above 0) |
| `GET key` | the value, or `NULL` |
| `DELETE key` | `1` if it existed, otherwise `0` |
| `INCR key` or `INCR key by` | the new number |
| `TTL key` | whole seconds left, rounded up, or `NULL` |
| `KEYS` or `KEYS prefix` | the keys joined with a space, or `NULL` if there are none |
| `COUNT value` | the number |
| `BEGIN`, `COMMIT`, `ROLLBACK` | `OK`, or `NO TRANSACTION` if none is open |

Anything else returns `ERROR` and changes nothing: an unknown command, an empty
line, a wrong number of arguments, a bad number, or a missing closing quote.

## `snapshot.py`

- `dump(store)`: returns the store as a string. Expired keys are left out.
  Raise `RuntimeError` if a transaction is open.
- `load(text, clock)`: returns a new `Store` with the same contents. The new
  clock may show a completely different time, so each key must keep the same
  number of seconds left that it had when it was saved.
