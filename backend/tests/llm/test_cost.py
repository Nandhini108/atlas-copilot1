import pytest

from atlas.llm.cost import calculate_cost_usd


def test_calculate_cost_for_input_and_output_tokens() -> None:
    cost = calculate_cost_usd(
        input_tokens=100_000,
        output_tokens=50_000,
        input_cost_per_1m_usd=0.40,
        output_cost_per_1m_usd=1.60,
    )

    assert cost == pytest.approx(0.12)


def test_calculate_cost_with_zero_tokens() -> None:
    cost = calculate_cost_usd(
        input_tokens=0,
        output_tokens=0,
        input_cost_per_1m_usd=0.40,
        output_cost_per_1m_usd=1.60,
    )

    assert cost == 0.0


def test_calculate_cost_with_input_tokens_only() -> None:
    cost = calculate_cost_usd(
        input_tokens=100_000,
        output_tokens=0,
        input_cost_per_1m_usd=0.40,
        output_cost_per_1m_usd=1.60,
    )

    assert cost == pytest.approx(0.04)


def test_calculate_cost_with_output_tokens_only() -> None:
    cost = calculate_cost_usd(
        input_tokens=0,
        output_tokens=50_000,
        input_cost_per_1m_usd=0.40,
        output_cost_per_1m_usd=1.60,
    )

    assert cost == pytest.approx(0.08)
