def calculate_cost_usd(
    input_tokens: int,
    output_tokens: int,
    input_cost_per_1m_usd: float,
    output_cost_per_1m_usd: float,
) -> float:
    """Calculate the estimated LLM API cost in USD."""

    input_cost = (input_tokens / 1_000_000) * input_cost_per_1m_usd

    output_cost = (output_tokens / 1_000_000) * output_cost_per_1m_usd

    return input_cost + output_cost
