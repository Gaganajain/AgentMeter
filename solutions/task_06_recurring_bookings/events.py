import calendar
from datetime import timedelta


class Event:
    def __init__(self, title, start, minutes, repeat=None, until=None):
        self.title = title
        self.start = start
        self.length = timedelta(minutes=minutes)
        self.repeat = repeat
        self.until = until
        self.cancelled = set()  # days on which the normal occurrence is off
        self.moved = []         # start times of occurrences that were moved

    def _normal_start(self, number):
        """Start time of occurrence 0, 1, 2, ... before any changes."""
        if self.repeat == "daily":
            return self.start + timedelta(days=number)
        if self.repeat == "weekly":
            return self.start + timedelta(weeks=number)
        months = self.start.month - 1 + number
        year, month = self.start.year + months // 12, months % 12 + 1
        day = min(self.start.day, calendar.monthrange(year, month)[1])
        return self.start.replace(year=year, month=month, day=day)

    def starts(self, first_day, last_day):
        """All start times on these days, sorted."""
        found = [s for s in self.moved if first_day <= s.date() <= last_day]
        normal_end = last_day if self.until is None else min(last_day, self.until)
        number = 0
        while True:
            start = self.start if self.repeat is None else self._normal_start(number)
            if start.date() > normal_end:
                break
            if start.date() >= first_day and start.date() not in self.cancelled:
                found.append(start)
            if self.repeat is None:
                break
            number += 1
        return sorted(found)

    def remove(self, start):
        if start in self.moved:
            self.moved.remove(start)
        else:
            self.cancelled.add(start.date())
