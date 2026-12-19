import math
import re

PART = re.compile(r'\s*(?:"([^"]*)"|([^\s"]+))(?=\s|$)')


def split_line(line):
    """Split on spaces, but keep "quoted parts" together."""
    parts = []
    position = 0
    line = line.rstrip()
    while position < len(line):
        match = PART.match(line, position)
        if not match:
            raise ValueError("bad quotes")
        parts.append(match.group(1) if match.group(1) is not None else match.group(2))
        position = match.end()
    return parts


def whole_number(text):
    if not re.fullmatch(r"-?[0-9]+", text):
        raise ValueError("not a whole number")
    return int(text)


def run(store, line):
    try:
        name, *args = split_line(line)
        return run_command(store, name.upper(), args)
    except ValueError:  # also covers an empty line and bad numbers
        return "ERROR"


def run_command(store, name, args):
    count = len(args)
    if name == "SET" and count == 2:
        store.set(args[0], args[1])
        return "OK"
    if name == "SET" and count == 4 and args[2].upper() == "EX":
        seconds = whole_number(args[3])
        if seconds <= 0:
            return "ERROR"
        store.set(args[0], args[1], seconds)
        return "OK"
    if name == "GET" and count == 1:
        value = store.get(args[0])
        return "NULL" if value is None else value
    if name == "DELETE" and count == 1:
        return "1" if store.delete(args[0]) else "0"
    if name == "INCR" and count in (1, 2):
        by = whole_number(args[1]) if count == 2 else 1
        return str(store.incr(args[0], by))
    if name == "TTL" and count == 1:
        left = store.ttl(args[0])
        return "NULL" if left is None else str(math.ceil(left))
    if name == "KEYS" and count <= 1:
        return " ".join(store.keys(*args)) or "NULL"
    if name == "COUNT" and count == 1:
        return str(store.count(args[0]))
    if name in ("BEGIN", "COMMIT", "ROLLBACK") and count == 0:
        try:
            getattr(store, name.lower())()
        except RuntimeError:
            return "NO TRANSACTION"
        return "OK"
    return "ERROR"
