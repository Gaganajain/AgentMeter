from datetime import timedelta

ONE_DAY = timedelta(days=1)


class ConflictError(Exception):
    """The new booking overlaps an existing one."""


class Planner:
    def __init__(self):
        self.events = []

    def occurrences(self, first_day, last_day):
        return sorted((start, start + event.length, event.title)
                      for event in self.events
                      for start in event.starts(first_day, last_day))

    def add(self, event):
        if any(other.title == event.title for other in self.events):
            raise ValueError("There is already an event with this title")
        first = event.start.date()
        last = first + timedelta(days=366)
        others = self.occurrences(first - ONE_DAY, last + ONE_DAY)
        for start in event.starts(first, last):
            self._check_free(start, start + event.length, others)
        self.events.append(event)

    def cancel_one(self, title, day):
        event, start = self._find(title, day)
        event.remove(start)

    def move_one(self, title, day, new_start):
        event, old_start = self._find(title, day)
        new_day = new_start.date()
        others = self.occurrences(new_day - ONE_DAY, new_day + ONE_DAY)
        own = (old_start, old_start + event.length, title)
        if own in others:
            others.remove(own)
        self._check_free(new_start, new_start + event.length, others)
        event.remove(old_start)
        event.moved.append(new_start)

    def _find(self, title, day):
        for event in self.events:
            if event.title == title:
                starts = event.starts(day, day)
                if starts:
                    return event, starts[0]
        raise ValueError("No such booking")

    def _check_free(self, start, end, others):
        for other_start, other_end, title in others:
            if start < other_end and other_start < end:
                raise ConflictError(title)
