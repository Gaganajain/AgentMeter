"""Formulas in two stages: parse() builds a tree, evaluate() works it out."""
import re

from refs import expand_range

TOKEN = re.compile(r"\s*(\d+\.?\d*|\.\d+|[A-Za-z]+\d+|[A-Za-z]+|[-+*/^(),:])")
FUNCTIONS = ("SUM", "AVG", "MIN", "MAX", "COUNT")


class FormulaError(Exception):
    """Carries an error code such as "#DIV/0!"."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def parse(text):
    tokens, position = [], 0
    text = text.rstrip()
    while position < len(text):
        match = TOKEN.match(text, position)
        if not match:
            raise FormulaError("#ERROR!")
        tokens.append(match.group(1).upper())
        position = match.end()
    parser = Parser(tokens)
    tree = parser.sums()
    if parser.peek() is not None:
        raise FormulaError("#ERROR!")
    return tree


def is_cell(token):
    return token is not None and re.fullmatch(r"[A-Z]\d+", token) is not None


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0

    def peek(self):
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def take(self, expected=None):
        token = self.peek()
        if token is None or (expected and token != expected):
            raise FormulaError("#ERROR!")
        self.position += 1
        return token

    def sums(self):
        left = self.products()
        while self.peek() in ("+", "-"):
            left = ("math", self.take(), left, self.products())
        return left

    def products(self):
        left = self.negative()
        while self.peek() in ("*", "/"):
            left = ("math", self.take(), left, self.negative())
        return left

    def negative(self):
        if self.peek() == "-":
            self.take()
            return ("negative", self.negative())
        return self.power()

    def power(self):
        base = self.value()
        if self.peek() == "^":
            self.take()
            return ("math", "^", base, self.negative())
        return base

    def value(self):
        token = self.take()
        if token == "(":
            tree = self.sums()
            self.take(")")
            return tree
        if token in FUNCTIONS:
            self.take("(")
            arguments = [self.argument()]
            while self.peek() == ",":
                self.take()
                arguments.append(self.argument())
            self.take(")")
            return ("function", token, arguments)
        if is_cell(token):
            return ("cell", token)
        if token[0].isdigit() or token[0] == ".":
            return ("number", float(token))
        raise FormulaError("#ERROR!")

    def argument(self):
        following = self.tokens[self.position + 1:self.position + 2]
        if is_cell(self.peek()) and following == [":"]:
            first = self.take()
            self.take(":")
            last = self.take()
            if not is_cell(last):
                raise FormulaError("#ERROR!")
            return ("range", expand_range(f"{first}:{last}"))
        tree = self.sums()
        return ("range", [tree[1]]) if tree[0] == "cell" else tree


def evaluate(tree, get_value):
    """Work out a tree. get_value(cell) gives a value or raises FormulaError."""
    if tree[0] == "cell":
        value = get_value(tree[1])
        return 0 if value is None else value
    return number(tree, get_value)


def number(tree, get_value):
    kind = tree[0]
    if kind == "number":
        return tree[1]
    if kind == "cell":
        value = evaluate(tree, get_value)
        if isinstance(value, str):
            raise FormulaError("#VALUE!")
        return value
    if kind == "negative":
        return -number(tree[1], get_value)
    if kind == "function":
        return call(tree[1], tree[2], get_value)
    _, sign, left, right = tree
    left, right = number(left, get_value), number(right, get_value)
    if sign == "+":
        return left + right
    if sign == "-":
        return left - right
    if sign == "*":
        return left * right
    if sign == "/":
        if right == 0:
            raise FormulaError("#DIV/0!")
        return left / right
    if left == 0 and right < 0:
        raise FormulaError("#DIV/0!")
    return left ** right


def call(name, arguments, get_value):
    numbers = []
    for argument in arguments:
        if argument[0] == "range":
            values = [get_value(cell) for cell in argument[1]]
            numbers += [v for v in values if v is not None and not isinstance(v, str)]
        else:
            numbers.append(number(argument, get_value))
    if name == "COUNT":
        return len(numbers)
    if name == "SUM":
        return sum(numbers)
    if not numbers:
        if name == "AVG":
            raise FormulaError("#DIV/0!")
        return 0
    if name == "AVG":
        return sum(numbers) / len(numbers)
    return min(numbers) if name == "MIN" else max(numbers)
