def format_duration(seconds):
    sign = "-" if seconds < 0 else ""
    minutes, secs = divmod(abs(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    parts = [f"{value}{unit}" for value, unit in
             ((hours, "h"), (minutes, "m"), (secs, "s")) if value]
    return sign + (" ".join(parts) or "0s")
