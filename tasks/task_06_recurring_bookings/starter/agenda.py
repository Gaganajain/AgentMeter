def agenda(planner, day):
    lines = []
    for start, end, title in planner.occurrences(day, day):
        lines.append(f"{start:%H:%M}-{end:%H:%M} {title}")
    return "\n".join(lines)
