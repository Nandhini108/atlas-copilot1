from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from atlas.llm.base import LLMResponse
from atlas.llm.schemas import TicketSummary
from atlas.llm.service import BudgetExceededError, LLMOutputError, LLMService


@pytest.mark.asyncio
async def test_structured_generation_success() -> None:
    expected = TicketSummary(
        severity="high",
        category="Network",
        entities=["VPN"],
        summary="Multiple users cannot connect to VPN.",
    )

    usage = LLMResponse(
        text="Valid response",
        model="gpt-4.1-mini",
        input_tokens=100,
        output_tokens=30,
    )

    provider = AsyncMock()
    provider.generate_structured.return_value = (expected, usage)

    service = LLMService(
        provider,
        max_request_cost_usd=0.15,
    )

    result, telemetry = await service.generate_structured(
        prompt="Summarize this ticket",
        schema=TicketSummary,
    )

    assert result == expected
    assert telemetry.input_tokens == 100
    assert provider.generate_structured.await_count == 1


@pytest.mark.asyncio
async def test_structured_generation_retries_validation_error() -> None:
    expected = TicketSummary(
        severity="medium",
        category="Authentication",
        entities=["Password reset"],
        summary="User cannot log in after resetting password.",
    )

    usage = LLMResponse(
        text="Valid response",
        model="gpt-4.1-mini",
        input_tokens=100,
        output_tokens=30,
    )

    provider = AsyncMock()
    provider.generate_structured.side_effect = [
        ValidationError.from_exception_data(
            "TicketSummary",
            [],
        ),
        (expected, usage),
    ]

    service = LLMService(
        provider,
        max_request_cost_usd=0.15,
    )

    result, _ = await service.generate_structured(
        prompt="Summarize this ticket",
        schema=TicketSummary,
        max_retries=2,
    )

    assert result == expected
    assert provider.generate_structured.await_count == 2


@pytest.mark.asyncio
async def test_structured_generation_stops_after_retries() -> None:
    error = ValidationError.from_exception_data(
        "TicketSummary",
        [],
    )

    provider = AsyncMock()
    provider.generate_structured.side_effect = error

    service = LLMService(
        provider,
        max_request_cost_usd=0.15,
    )

    with pytest.raises(LLMOutputError) as exc_info:
        await service.generate_structured(
            prompt="Summarize this ticket",
            schema=TicketSummary,
            max_retries=2,
        )
    assert exc_info.value.attempts == 3
    assert provider.generate_structured.await_count == 3


@pytest.mark.asyncio
async def test_structured_generation_rejects_exceeded_budget() -> None:
    expected = TicketSummary(
        severity="high",
        category="Network",
        entities=["VPN"],
        summary="Multiple users cannot connect to VPN.",
    )

    usage = LLMResponse(
        text="Valid response",
        model="gpt-4.1-mini",
        input_tokens=100_000,
        output_tokens=50_000,
    )

    provider = AsyncMock()
    provider.generate_structured.return_value = (expected, usage)

    service = LLMService(
        provider,
        max_request_cost_usd=0.01,
    )

    with pytest.raises(BudgetExceededError):
        await service.generate_structured(
            prompt="Summarize this ticket",
            schema=TicketSummary,
        )


@pytest.mark.asyncio
async def test_structured_generation_records_cost() -> None:
    expected = TicketSummary(
        severity="high",
        category="Network",
        entities=["VPN"],
        summary="Multiple users cannot connect to VPN.",
    )

    usage = LLMResponse(
        text="Valid response",
        model="gpt-4.1-mini",
        input_tokens=100_000,
        output_tokens=50_000,
    )

    provider = AsyncMock()
    provider.generate_structured.return_value = (expected, usage)

    service = LLMService(
        provider,
        max_request_cost_usd=0.15,
    )

    _, telemetry = await service.generate_structured(
        prompt="Summarize this ticket",
        schema=TicketSummary,
    )

    assert telemetry.cost_usd == pytest.approx(0.12)
