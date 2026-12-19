import re

from formula import FormulaError, evaluate, parse


class Sheet:
    def __init__(self):
        self.cells = {}

    def set(self, cell, text):
        self.cells[cell.upper()] = text

    def get(self, cell):
        try:
            return self._value(cell.upper(), {}, set())
        except FormulaError as error:
            return error.code

    def _value(self, cell, known, busy):
        """known = values already worked out, busy = cells being worked out now."""
        if cell in known:
            if isinstance(known[cell], FormulaError):
                raise known[cell]
            return known[cell]
        if cell in busy:
            raise FormulaError("#CYCLE!")
        busy.add(cell)
        try:
            known[cell] = self._work_out(cell, known, busy)
        except FormulaError as error:
            known[cell] = error
            raise
        finally:
            busy.discard(cell)
        return known[cell]

    def _work_out(self, cell, known, busy):
        text = self.cells.get(cell, "")
        if text == "":
            return None
        if text.startswith("="):
            return evaluate(parse(text[1:]), lambda other: self._value(other, known, busy))
        if re.fullmatch(r"-?(\d+\.?\d*|\.\d+)", text):
            return float(text)
        return text
