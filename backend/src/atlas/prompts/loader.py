from jinja2 import Environment, PackageLoader, StrictUndefined

_environment = Environment(
    loader=PackageLoader("atlas.prompts", "templates"),
    undefined=StrictUndefined,
    autoescape=False,
    trim_blocks=True,
    lstrip_blocks=True,
)


def render_prompt(
    task: str,
    version: str,
    **context: str,
) -> str:
    """Render a versioned prompt using strict variable validation."""
    template_path = f"{task}/{version}.j2"
    template = _environment.get_template(template_path)
    return template.render(**context)