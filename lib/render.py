import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

env = Environment(
    loader=FileSystemLoader("templates"),
    undefined=StrictUndefined,  # fail loudly on missing variables
    trim_blocks=True,
    lstrip_blocks=True,
)


def render_config(vars_file, template_names):
    with open(vars_file) as f:
        data = yaml.safe_load(f)

    lines = []
    for name in template_names:
        text = env.get_template(name).render(**data)
        lines += [l for l in text.splitlines() if l.strip()]
    return lines