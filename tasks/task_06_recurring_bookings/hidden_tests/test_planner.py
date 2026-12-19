from datetime import date, datetime

import pytest

from agenda import agenda
from events import Event
from planner import ConflictError, Planner


def at(month, day, hour=9, minute=0, year=2026):
    return datetime(year, month, day, hour, minute)


@pytest.fixture
def planner():
    return Planner()


def starts(planner, first, last):
    return [start for start, _, _ in planner.occurrences(first, last)]


def test_single_event(planner):
    planner.add(Event("Demo", at(1, 5), 45))
    assert planner.occurrences(date(2026, 1, 5), date(2026, 1, 5)) == [
        (at(1, 5), at(1, 5, 9, 45), "Demo")]
    assert planner.occurrences(date(2026, 1, 6), date(2026, 12, 1)) == []


def test_daily_with_until(planner):
    planner.add(Event("Standup", at(1, 5), 15, "daily", date(2026, 1, 8)))
    assert starts(planner, date(2026, 1, 1), date(2026, 2, 1)) == [
        at(1, 5), at(1, 6), at(1, 7), at(1, 8)]


def test_weekly_forever(planner):
    planner.add(Event("Review", at(1, 5), 60, "weekly"))
    assert starts(planner, date(2026, 1, 10), date(2026, 1, 26)) == [
        at(1, 12), at(1, 19), at(1, 26)]
    assert starts(planner, date(2028, 1, 3), date(2028, 1, 3)) == [at(1, 3, year=2028)]


def test_monthly_on_the_31st(planner):
    planner.add(Event("Payroll", at(1, 31), 30, "monthly"))
    assert starts(planner, date(2026, 1, 1), date(2026, 5, 31)) == [
        at(1, 31), at(2, 28), at(3, 31), at(4, 30), at(5, 31)]
    assert starts(planner, date(2028, 2, 1), date(2028, 2, 29)) == [at(2, 29, year=2028)]


def test_sorted_by_start(planner):
    planner.add(Event("Late", at(1, 5, 15), 30))
    planner.add(Event("Early", at(1, 5, 8), 30))
    titles = [t for _, _, t in planner.occurrences(date(2026, 1, 5), date(2026, 1, 5))]
    assert titles == ["Early", "Late"]


def test_touching_bookings_are_fine(planner):
    planner.add(Event("A", at(1, 5, 9), 60))
    planner.add(Event("B", at(1, 5, 10), 60))
    planner.add(Event("C", at(1, 5, 8), 60))
    with pytest.raises(ConflictError):
        planner.add(Event("D", at(1, 5, 9, 59), 10))


def test_same_title_is_refused(planner):
    planner.add(Event("A", at(1, 5), 60))
    with pytest.raises(ValueError):
        planner.add(Event("A", at(1, 6), 60))
    assert starts(planner, date(2026, 1, 1), date(2026, 1, 31)) == [at(1, 5)]


def test_conflict_between_repeating_events(planner):
    planner.add(Event("Payroll", at(1, 31), 60, "monthly"))
    # 30 April 2026 is a Thursday, and so is 5 March.
    with pytest.raises(ConflictError):
        planner.add(Event("Thursdays", at(3, 5, 9, 30), 60, "weekly"))
    assert len(starts(planner, date(2026, 3, 1), date(2026, 3, 31))) == 1
    planner.add(Event("Short", at(3, 5, 9, 30), 60, "weekly", date(2026, 4, 29)))


def test_conflict_with_older_endless_event(planner):
    planner.add(Event("Standup", at(1, 5, year=2024), 15, "daily"))
    with pytest.raises(ConflictError):
        planner.add(Event("Demo", at(6, 1, 8, 30), 60))


def test_conflict_past_midnight(planner):
    planner.add(Event("Night", at(1, 5, 23), 120))
    with pytest.raises(ConflictError):
        planner.add(Event("Early", at(1, 6, 0, 30), 30))
    planner.add(Event("Later", at(1, 6, 1), 30))


def test_cancel_one(planner):
    planner.add(Event("Standup", at(1, 5), 30, "daily"))
    planner.cancel_one("Standup", date(2026, 1, 6))
    assert starts(planner, date(2026, 1, 5), date(2026, 1, 7)) == [at(1, 5), at(1, 7)]
    planner.add(Event("Demo", at(1, 6), 30))
    with pytest.raises(ValueError):
        planner.cancel_one("Standup", date(2026, 1, 6))
    with pytest.raises(ValueError):
        planner.cancel_one("Standup", date(2026, 1, 4))
    with pytest.raises(ValueError):
        planner.cancel_one("Nope", date(2026, 1, 5))


def test_move_one(planner):
    planner.add(Event("Review", at(1, 5), 60, "weekly", date(2026, 1, 19)))
    planner.move_one("Review", date(2026, 1, 19), at(1, 21, 14))
    assert planner.occurrences(date(2026, 1, 12), date(2026, 2, 28)) == [
        (at(1, 12), at(1, 12, 10), "Review"),
        (at(1, 21, 14), at(1, 21, 15), "Review")]
    planner.add(Event("Old slot", at(1, 19), 60))
    with pytest.raises(ConflictError):
        planner.add(Event("New slot", at(1, 21, 14, 30), 60))
    with pytest.raises(ValueError):
        planner.move_one("Review", date(2026, 1, 19), at(1, 22))


def test_move_over_own_old_time(planner):
    planner.add(Event("Review", at(1, 5), 60, "weekly"))
    planner.move_one("Review", date(2026, 1, 12), at(1, 12, 9, 30))
    assert starts(planner, date(2026, 1, 12), date(2026, 1, 12)) == [at(1, 12, 9, 30)]


def test_move_conflicts_change_nothing(planner):
    planner.add(Event("Standup", at(1, 5), 30, "daily"))
    planner.add(Event("Demo", at(1, 6, 14), 60))
    before = planner.occurrences(date(2026, 1, 1), date(2026, 1, 31))
    with pytest.raises(ConflictError):
        planner.move_one("Standup", date(2026, 1, 5), at(1, 6, 14, 30))
    with pytest.raises(ConflictError):  # another occurrence of the same event
        planner.move_one("Standup", date(2026, 1, 5), at(1, 7, 9, 15))
    assert planner.occurrences(date(2026, 1, 1), date(2026, 1, 31)) == before


def test_move_and_cancel_a_moved_booking(planner):
    planner.add(Event("Review", at(1, 5), 60, "weekly", date(2026, 1, 12)))
    planner.move_one("Review", date(2026, 1, 5), at(1, 6))
    planner.move_one("Review", date(2026, 1, 6), at(1, 7))
    assert starts(planner, date(2026, 1, 1), date(2026, 1, 31)) == [at(1, 7), at(1, 12)]
    planner.cancel_one("Review", date(2026, 1, 7))
    assert starts(planner, date(2026, 1, 1), date(2026, 1, 31)) == [at(1, 12)]


def test_agenda(planner):
    planner.add(Event("Review", at(1, 5, 14), 60))
    planner.add(Event("Standup", at(1, 5), 30, "daily"))
    assert agenda(planner, date(2026, 1, 5)) == "09:00-09:30 Standup\n14:00-15:00 Review"
    assert agenda(planner, date(2026, 1, 4)) == "Nothing planned"


def test_agenda_around_midnight(planner):
    planner.add(Event("Night", at(1, 5, 23), 120))
    assert agenda(planner, date(2026, 1, 5)) == "23:00-24:00 Night"
    assert agenda(planner, date(2026, 1, 6)) == "00:00-01:00 Night"


def test_agenda_ending_at_midnight(planner):
    planner.add(Event("Late", at(1, 5, 23), 60))
    assert agenda(planner, date(2026, 1, 5)) == "23:00-24:00 Late"
    assert agenda(planner, date(2026, 1, 6)) == "Nothing planned"
