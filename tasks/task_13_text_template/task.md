# Text templates

`template.py` has a function `render(template, data)` that replaces `{{name}}`
with a value from the dictionary `data`. Extend it with the features below.

**Values**

- Spaces inside the brackets are ignored: `{{ name }}` is the same as `{{name}}`.
- Dots look inside nested dictionaries: `{{user.city}}`.
- A missing name, at any level, becomes an empty text.
- All values are turned into text with `str`.

**Filters**, which change a value and can be chained from left to right:
`{{name|trim|upper}}`. Spaces around `|` are allowed.

- `upper`, `lower`, and `trim` (removes spaces at both ends)
- `default:some text`: uses `some text` if the value so far is missing or an empty
  text. The default text is everything after the `:` up to the next `|` or the end
  of the brackets, without spaces at its ends.
- Any other filter raises `ValueError`.

**Conditions**: `{{#if name}}...{{/if}}`

- The part in between only appears if the value exists and is truthy in Python.
- There can be an else part: `{{#if name}}...{{else}}...{{/if}}`.
- Conditions can be placed inside each other.
- A missing `{{/if}}`, or an `{{else}}` or `{{/if}}` without an `{{#if}}`, raises `ValueError`.

**Loops**: `{{#each items}}...{{/each}}`

- Repeats the part in between for every item of a list. Inside the loop, `{{this}}` is
  the item, and `{{this.price}}` looks inside it. Other names still work.
- A missing or empty list gives nothing.
- Loops and conditions can be inside each other. In a nested loop, `this` is the
  item of the inner loop. After the inner loop, `this` is the outer item again.
- A missing `{{/each}}`, or a `{{/each}}` without an `{{#each}}`, raises `ValueError`.

Text that comes from `data` is never treated as a template, even if it contains `{{`.
