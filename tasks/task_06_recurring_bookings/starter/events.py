from datetime import timedelta


class Event:
    def __init__(self, title, start, minutes):
        self.title = title
        self.start = start
        self.minutes = minutes

    @property
    def end(self):
        return self.start + timedelta(minutes=self.minutes)
