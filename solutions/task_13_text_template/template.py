import re

MISSING = object()


def render(template, data):
    # Odd pieces are what was inside {{ }}, even pieces are plain text.
    pieces = re.split(r"\{\{(.*?)\}\}", template, flags=re.DOTALL)
    tree, _, end = parse(pieces, 0)
    if end is not None:
        raise ValueError(f"unexpected {end}")
    return show(tree, data)


def parse(pieces, position):
    """Read pieces until a closing tag. Returns (tree, next position, closing tag)."""
    tree = []
    while position < len(pieces):
        piece = pieces[position]
        is_tag = position % 2 == 1
        position += 1
        if not is_tag:
            tree.append(("text", piece))
            continue
        tag = piece.strip()
        if tag in ("else", "/if", "/each"):
            return tree, position, tag
        if tag.startswith("#if "):
            yes, position, end = parse(pieces, position)
            no = []
            if end == "else":
                no, position, end = parse(pieces, position)
            if end != "/if":
                raise ValueError("missing {{/if}}")
            tree.append(("if", tag[4:].strip(), yes, no))
        elif tag.startswith("#each "):
            body, position, end = parse(pieces, position)
            if end != "/each":
                raise ValueError("missing {{/each}}")
            tree.append(("each", tag[6:].strip(), body))
        else:
            tree.append(("value", tag))
    return tree, position, None


def show(tree, data):
    result = []
    for node in tree:
        if node[0] == "text":
            result.append(node[1])
        elif node[0] == "value":
            result.append(value_text(node[1], data))
        elif node[0] == "if":
            value = look_up(node[1], data)
            result.append(show(node[2] if value is not MISSING and value else node[3], data))
        else:
            items = look_up(node[1], data)
            for item in [] if items is MISSING else items or []:
                result.append(show(node[2], {**data, "this": item}))
    return "".join(result)


def look_up(name, data):
    for part in name.split("."):
        if not isinstance(data, dict) or part not in data:
            return MISSING
        data = data[part]
    return data


def value_text(tag, data):
    name, *filters = [part.strip() for part in tag.split("|")]
    value = look_up(name, data)
    text = "" if value is MISSING else str(value)
    for item in filters:
        if item in ("upper", "lower"):
            text = getattr(text, item)()
        elif item == "trim":
            text = text.strip()
        elif item.startswith("default:"):
            text = text or item[len("default:"):].strip()
        else:
            raise ValueError(f"unknown filter {item}")
    return text
