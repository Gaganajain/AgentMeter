def evaluate(text):
    """Work out a formula (without the "="). Only adds numbers so far."""
    return sum(float(part) for part in text.split("+"))
