import pytest
from pydantic import ValidationError

from atlas.llm.fake import FakeLLM
from atlas.llm.schemas import TicketSummary


@pytest.mark.asyncio
async def test_fake_llm_generates_text() -> None:
    fake = FakeLLM(text_response="Test response")

    response = await fake.generate("Test prompt")

    assert response.text == "Test response"
    assert response.model == "fake-model"
    assert response.input_tokens == 100


@pytest.mark.asyncio
async def test_fake_llm_generates_structured_output() -> None:
    fake = FakeLLM()

    result, response = await fake.generate_structured(
        prompt="Summarize this ticket",
        schema=TicketSummary,
    )

    assert isinstance(result, TicketSummary)
    assert result.severity == "high"
    assert result.category == "VPN Authentication Issue"
    assert response.model == "fake-model"


@pytest.mark.asyncio
async def test_fake_llm_rejects_invalid_structured_output() -> None:
    fake = FakeLLM(
        structured_response={
            "severity": "critical",
            "category": "X",
            "summary": "Short",
        }
    )

    with pytest.raises(ValidationError):
        await fake.generate_structured(
            prompt="Summarize this ticket",
            schema=TicketSummary,
        )
