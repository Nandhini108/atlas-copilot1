
import pytest
from jinja2 import TemplateNotFound, UndefinedError

from atlas.prompts.loader import render_prompt


def test_render_ticket_summary_prompt() -> None:
    prompt = render_prompt(
        "summarize",
        "v1",
        ticket_text="Unable to connect to the company VPN.",
    )

    assert "IT support ticket classification assistant" in prompt
    assert "Unable to connect to the company VPN." in prompt
    assert "Do not invent information" in prompt


def test_missing_prompt_variable_raises_error() -> None:
    with pytest.raises(UndefinedError):
        render_prompt("summarize", "v1")


def test_unknown_prompt_version_raises_error() -> None:
    with pytest.raises(TemplateNotFound):
        render_prompt(
            "summarize",
            "v99",
            ticket_text="Test ticket",
        )
