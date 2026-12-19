import pytest

from template import render


def test_values():
    assert render("Hi {{name}}, you are {{ age }}.", {"name": "Asha", "age": 30}) == \
        "Hi Asha, you are 30."


def test_nested_and_missing_values():
    data = {"user": {"city": "Pune"}}
    assert render("{{user.city}}", data) == "Pune"
    assert render("[{{nope}}{{user.nope}}{{user.city.nope}}]", data) == "[]"


def test_filters():
    data = {"name": "  Asha "}
    assert render("{{name|trim|upper}}", data) == "ASHA"
    assert render("[{{ name | lower }}]", data) == "[  asha ]"


def test_default_filter():
    data = {"empty": "", "name": "Ravi", "spaces": "  ", "zero": 0}
    assert render("{{nope|default:no name}}", data) == "no name"
    assert render("{{empty | default: Mr. X | upper}}", data) == "MR. X"
    assert render("{{name|default:x}}", data) == "Ravi"
    assert render("{{spaces|trim|default:x}}", data) == "x"
    assert render("{{zero|default:x}}", data) == "0"


def test_unknown_filter():
    with pytest.raises(ValueError):
        render("{{name|reverse}}", {"name": "Asha"})


def test_if():
    template = "A{{#if on}}B{{/if}}C"
    assert render(template, {"on": True}) == "ABC"
    for data in ({}, {"on": False}, {"on": 0}, {"on": ""}, {"on": []}):
        assert render(template, data) == "AC"


def test_if_else():
    template = "{{#if user.name}}Hi {{user.name}}{{else}}Hi guest{{/if}}!"
    assert render(template, {"user": {"name": "Asha"}}) == "Hi Asha!"
    assert render(template, {}) == "Hi guest!"


def test_nested_if():
    template = "{{#if a}}{{#if b}}ab{{else}}a{{/if}}{{else}}{{#if b}}b{{else}}none{{/if}}{{/if}}"
    assert render(template, {"a": 1, "b": 1}) == "ab"
    assert render(template, {"a": 1}) == "a"
    assert render(template, {"b": 1}) == "b"
    assert render(template, {}) == "none"


def test_each():
    data = {"items": ["x", "y"], "sep": ";"}
    assert render("{{#each items}}{{this}}{{sep}}{{/each}}", data) == "x;y;"
    assert render("[{{#each nope}}x{{/each}}]", data) == "[]"


def test_each_with_dictionaries():
    data = {"shop": {"items": [{"name": "Tea", "price": 50}, {"name": "Gum"}]}}
    template = "{{#each shop.items}}{{this.name}}={{this.price|default:free}} {{/each}}"
    assert render(template, data) == "Tea=50 Gum=free "


def test_nested_each():
    data = {"rows": [[1, 2], [3]]}
    template = "{{#each rows}}<{{#each this}}{{this}},{{/each}}>{{this}}{{/each}}"
    assert render(template, data) == "<1,2,>[1, 2]<3,>[3]"


def test_if_inside_each():
    data = {"users": [{"name": "A", "admin": True}, {"name": "B"}]}
    template = "{{#each users}}{{this.name}}{{#if this.admin}}*{{/if}} {{/each}}"
    assert render(template, data) == "A* B "


@pytest.mark.parametrize("template", [
    "{{#if a}}x", "x{{/if}}", "x{{else}}y", "{{#each a}}x", "x{{/each}}",
])
def test_blocks_that_do_not_match(template):
    with pytest.raises(ValueError):
        render(template, {"a": [1]})


def test_data_is_not_a_template():
    assert render("{{a}} {{b}}", {"a": "{{b}}", "b": "{{a}}"}) == "{{b}} {{a}}"
