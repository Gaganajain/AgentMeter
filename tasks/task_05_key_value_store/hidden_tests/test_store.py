import pytest

from commands import run
from snapshot import dump, load
from store import Store


class Clock:
    def __init__(self, now=1000):
        self.now = now

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def store(clock):
    return Store(clock)


def test_set_get_delete(store):
    store.set("a", "1")
    assert store.get("a") == "1"
    assert store.delete("a") is True
    assert store.delete("a") is False
    assert store.get("a") is None


def test_keys_expire_exactly_on_time(store, clock):
    store.set("a", "1", ttl=10)
    clock.now += 9
    assert store.get("a") == "1"
    assert store.ttl("a") == 1
    clock.now += 1
    assert store.get("a") is None
    assert store.ttl("a") is None


def test_expired_key_is_missing_everywhere(store, clock):
    store.set("a", "5", ttl=10)
    store.set("b", "5")
    clock.now += 10
    assert store.keys() == ["b"]
    assert store.count("5") == 1
    assert store.delete("a") is False
    assert store.incr("a") == 1
    assert store.ttl("a") is None


def test_setting_again_replaces_expiry(store, clock):
    store.set("a", "1", ttl=10)
    store.set("a", "2")
    assert store.ttl("a") is None
    clock.now += 100
    assert store.get("a") == "2"


def test_incr(store, clock):
    assert store.incr("n") == 1
    assert store.incr("n", 5) == 6
    assert store.incr("n", -10) == -4
    assert store.get("n") == "-4"
    store.set("t", "7", ttl=10)
    clock.now += 4
    store.incr("t")
    assert store.ttl("t") == 6
    store.set("word", "abc")
    with pytest.raises(ValueError):
        store.incr("word")
    assert store.get("word") == "abc"


def test_keys_and_count(store):
    for key in ("user:2", "user:1", "other"):
        store.set(key, "x")
    assert store.keys() == ["other", "user:1", "user:2"]
    assert store.keys("user:") == ["user:1", "user:2"]
    assert store.count("x") == 3
    assert store.count("y") == 0


def test_rollback(store):
    store.set("a", "1")
    store.set("b", "2")
    store.begin()
    store.set("a", "changed")
    store.delete("b")
    store.set("c", "new")
    store.rollback()
    assert store.keys() == ["a", "b"]
    assert store.get("a") == "1"
    assert store.get("b") == "2"


def test_nested_transactions(store):
    store.set("a", "1")
    store.begin()
    store.set("a", "2")
    store.begin()
    store.set("a", "3")
    store.rollback()
    assert store.get("a") == "2"
    store.begin()
    store.set("a", "4")
    store.commit()
    assert store.get("a") == "4"
    store.rollback()
    assert store.get("a") == "1"
    with pytest.raises(RuntimeError):
        store.rollback()


def test_commit_keeps_changes(store):
    store.begin()
    store.set("a", "1")
    store.commit()
    assert store.get("a") == "1"
    with pytest.raises(RuntimeError):
        store.commit()


def test_rollback_restores_expiry_but_not_time(store, clock):
    store.set("long", "1", ttl=100)
    store.set("short", "1", ttl=10)
    store.begin()
    store.set("long", "2")
    store.set("short", "2")
    clock.now += 30
    assert store.get("short") == "2"
    store.rollback()
    assert store.ttl("long") == 70
    assert store.get("short") is None


def test_basic_commands(store):
    assert run(store, "SET a 1") == "OK"
    assert run(store, "get a") == "1"
    assert run(store, "GET missing") == "NULL"
    assert run(store, "INCR a") == "2"
    assert run(store, "incr a 10") == "12"
    assert run(store, "COUNT 12") == "1"
    assert run(store, "SET b 1") == "OK"
    assert run(store, "KEYS") == "a b"
    assert run(store, "KEYS b") == "b"
    assert run(store, "KEYS zzz") == "NULL"
    assert run(store, "DELETE a") == "1"
    assert run(store, "DELETE a") == "0"


def test_quoted_arguments(store):
    assert run(store, 'SET city "New Delhi"') == "OK"
    assert run(store, "GET city") == "New Delhi"
    assert run(store, 'COUNT "New Delhi"') == "1"
    assert run(store, 'SET empty ""') == "OK"
    assert run(store, "GET empty") == ""


def test_expiry_commands(store, clock):
    assert run(store, "SET a 1 ex 10") == "OK"
    assert run(store, "SET b 1") == "OK"
    clock.now += 2.5
    assert run(store, "TTL a") == "8"
    assert run(store, "TTL b") == "NULL"
    clock.now += 7.5
    assert run(store, "GET a") == "NULL"


def test_transaction_commands(store):
    assert run(store, "COMMIT") == "NO TRANSACTION"
    assert run(store, "ROLLBACK") == "NO TRANSACTION"
    assert run(store, "begin") == "OK"
    run(store, "SET a 1")
    assert run(store, "ROLLBACK") == "OK"
    assert run(store, "GET a") == "NULL"


def test_bad_commands_change_nothing(store):
    run(store, "SET a word")
    for line in ("", "   ", "HELLO", "SET a", "SET a 1 2", "SET a 1 EX", "SET a 1 EX x",
                 "SET a 1 EX 0", "SET a 1 EX -5", "GET", "GET a b", "INCR a", "INCR n 1.5",
                 "BEGIN now", 'SET a "open', "KEYS a b", "COUNT"):
        assert run(store, line) == "ERROR", line
    assert store.keys() == ["a"]
    assert store.get("a") == "word"


def test_snapshot_keeps_time_left(store, clock):
    store.set("a", "1")
    store.set("b", "two words", ttl=50)
    store.set("gone", "x", ttl=5)
    clock.now += 20
    other_clock = Clock(5)
    copy = load(dump(store), other_clock)
    assert copy.keys() == ["a", "b"]
    assert copy.get("b") == "two words"
    assert copy.ttl("a") is None
    assert copy.ttl("b") == 30
    other_clock.now += 30
    assert copy.keys() == ["a"]


def test_snapshot_refuses_open_transaction(store):
    store.begin()
    with pytest.raises(RuntimeError):
        dump(store)
    store.commit()
    assert load(dump(store), Clock()).keys() == []
