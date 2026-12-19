import pytest

from cache import Cache


class Clock:
    now = 100

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


def test_put_and_get(clock):
    cache = Cache(3, 10, clock)
    cache.put("a", 1)
    assert cache.get("a") == 1
    assert cache.get("b") is None
    assert cache.get("b", "default") == "default"


def test_least_recently_used_is_removed(clock):
    cache = Cache(2, 10, clock)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("c", 3)
    assert cache.get("a") is None
    assert (cache.get("b"), cache.get("c")) == (2, 3)


def test_get_counts_as_use(clock):
    cache = Cache(2, 10, clock)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.get("a")
    cache.put("c", 3)
    assert cache.get("a") == 1
    assert cache.get("b") is None


def test_replacing_counts_as_use_and_removes_nothing(clock):
    cache = Cache(2, 10, clock)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 10)
    assert len(cache) == 2
    assert cache.stats()["removed"] == 0
    cache.put("c", 3)
    assert cache.get("a") == 10
    assert cache.get("b") is None


def test_items_get_too_old(clock):
    cache = Cache(3, 10, clock)
    cache.put("a", 1)
    clock.now += 9
    assert cache.get("a") == 1
    clock.now += 1
    assert cache.get("a", "gone") == "gone"


def test_get_does_not_restart_age_but_put_does(clock):
    cache = Cache(3, 10, clock)
    cache.put("a", 1)
    cache.put("b", 1)
    clock.now += 6
    cache.get("a")
    cache.put("b", 2)
    clock.now += 6
    assert cache.get("a") is None
    assert cache.get("b") == 2


def test_old_items_go_first(clock):
    cache = Cache(2, 10, clock)
    cache.put("old", 1)
    clock.now += 5
    cache.put("fresh", 2)
    cache.get("old")  # now "fresh" is the least recently used
    clock.now += 5    # and now "old" is too old
    cache.put("new", 3)
    assert cache.get("fresh") == 2
    assert cache.get("new") == 3
    assert cache.stats()["removed"] == 0


def test_len_ignores_old_items(clock):
    cache = Cache(5, 10, clock)
    cache.put("a", 1)
    clock.now += 5
    cache.put("b", 2)
    assert len(cache) == 2
    clock.now += 5
    assert len(cache) == 1


def test_stats(clock):
    cache = Cache(1, 10, clock)
    cache.put("a", 1)
    cache.get("a")
    cache.get("zzz")
    cache.put("b", 2)
    clock.now += 10
    cache.get("b")
    assert cache.stats() == {"hits": 1, "misses": 2, "removed": 1}


def test_none_is_a_normal_value(clock):
    cache = Cache(2, 10, clock)
    cache.put("a", None)
    assert cache.get("a", "default") is None
    assert cache.stats()["hits"] == 1
