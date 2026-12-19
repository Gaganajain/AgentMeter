def run(store, line):
    parts = line.split()
    if parts[0] == "SET":
        store.set(parts[1], parts[2])
        return "OK"
    if parts[0] == "GET":
        return store.get(parts[1])
    return "ERROR"
