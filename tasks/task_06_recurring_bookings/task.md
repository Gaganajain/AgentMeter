# Repeating bookings for the room planner

A meeting room planner has three files:

- `events.py`: the `Event` class
- `planner.py`: the `Planner` class that holds all events for one room
- `agenda.py`: prints the plan for one day

Add the features below. All times are normal `datetime` objects without time
zones, and a day is a `date` object.

## `Event(title, start, minutes, repeat=None, until=None)`

- `repeat` is `None`, `"daily"`, `"weekly"` or `"monthly"`.
- `until` is a `date`. It is the last day on which the event may start (that day
  is included). `None` means a repeating event goes on forever.
- Monthly events use the same day of the month as the first start. In months
  that are too short, use the last day of that month. So an event that starts on
  31 January happens on 28 February (29 in leap years), 31 March, 30 April, and so on.

## `Planner.occurrences(first_day, last_day)`

Returns a list of `(start, end, title)` tuples for everything that **starts** on
those days (both included), sorted by start time.

## `Planner.add(event)`

- Raise `ValueError` if there is already an event with the same title.
- Raise `ConflictError` (already in `planner.py`) if any occurrence of the new
  event overlaps an occurrence of another event. Check the occurrences of the
  new event that start within 366 days after its first start.
- Two bookings do not overlap if one ends exactly when the other starts.
- If `add` raises an error, the planner must not change.
- Bookings can run past midnight, but are never longer than 24 hours.

## `Planner.cancel_one(title, day)`

Cancels only the occurrence of that event that starts on `day`. Its time becomes
free. Raise `ValueError` if the event has no occurrence starting on that day, or
if there is no event with that title.

## `Planner.move_one(title, day, new_start)`

Moves only the occurrence that starts on `day` to `new_start`, with the same
length.

- Raise `ValueError` in the same cases as `cancel_one`.
- Raise `ConflictError` if the new time overlaps any other booking, including
  other occurrences of the same event. Then nothing changes. Overlapping only
  its own old time is fine.
- A moved occurrence is a normal booking: `occurrences`, `add`, `cancel_one` and
  `move_one` must all use its new time, and its old time is free.
- It can be moved past `until`.

## `agenda(planner, day)` in `agenda.py`

Returns one line per booking that takes place on that day, sorted by start time,
joined with newlines:

    09:00-09:30 Standup
    14:00-15:00 Review

- A booking that started the day before and runs into this day is included, and
  its start is shown as `00:00`.
- A booking that runs past the end of this day shows `24:00` as its end. One that
  ends exactly at midnight also shows `24:00`, and is not on the next day's agenda.
- If nothing takes place, return `Nothing planned`.
