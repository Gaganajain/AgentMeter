from formula import evaluate


class Sheet:
    def __init__(self):
        self.cells = {}

    def set(self, cell, text):
        self.cells[cell] = text

    def get(self, cell):
        text = self.cells.get(cell)
        if text is None:
            return None
        if text.startswith("="):
            return evaluate(text[1:])
        try:
            return float(text)
        except ValueError:
            return text
