class ConflictError(Exception):
    """The new booking overlaps an existing one."""


class Planner:
    def __init__(self):
        self.events = []

    def add(self, event):
        for other in self.events:
            if event.start <= other.end and other.start <= event.end:
                raise ConflictError(other.title)
        self.events.append(event)

    def occurrences(self, first_day, last_day):
        return [(e.start, e.end, e.title) for e in self.events
                if first_day <= e.start.date() <= last_day]
