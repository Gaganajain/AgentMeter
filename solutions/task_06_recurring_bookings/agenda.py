from datetime import datetime, time, timedelta


def agenda(planner, day):
    day_start = datetime.combine(day, time())
    day_end = day_start + timedelta(days=1)
    lines = []
    for start, end, title in planner.occurrences(day - timedelta(days=1), day):
        if end <= day_start:
            continue
        shown_start = "00:00" if start < day_start else f"{start:%H:%M}"
        shown_end = "24:00" if end >= day_end else f"{end:%H:%M}"
        lines.append(f"{shown_start}-{shown_end} {title}")
    return "\n".join(lines) or "Nothing planned"
