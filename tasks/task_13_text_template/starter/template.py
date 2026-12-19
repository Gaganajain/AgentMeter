def render(template, data):
    for name, value in data.items():
        template = template.replace("{{" + name + "}}", value)
    return template
