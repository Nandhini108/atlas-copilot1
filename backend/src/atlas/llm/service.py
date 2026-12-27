from collections.abc import AsyncIterator
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from atlas.llm.base import LLMProvider, LLMResponse
from atlas.llm.cost import calculate_cost_usd

T = TypeVar("T", bound=BaseModel)


class BudgetExceededError(Exception):
    """Raised when an LLM request exceeds its configured cost budget."""

    def __init__(self, message: str, cost_usd: float = 0.0) -> None:
        super().__init__(message)
        self.cost_usd = cost_usd


class LLMOutputError(Exception):
    """Raised when structured LLM output remains invalid after retries."""

    def __init__(self, message: str, attempts: int) -> None:
        super().__init__(message)
        self.attempts = attempts


class LLMService:
    def __init__(
        self,
        provider: LLMProvider,
        max_request_cost_usd: float = 0.02,
        input_cost_per_1m_usd: float = 0.40,
        output_cost_per_1m_usd: float = 1.60,
    ) -> None:
        self.provider = provider
        self.max_request_cost_usd = max_request_cost_usd
        self.input_cost_per_1m_usd = input_cost_per_1m_usd
        self.output_cost_per_1m_usd = output_cost_per_1m_usd

    def _calculate_response_cost(self, response: LLMResponse) -> float:
        return calculate_cost_usd(
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            input_cost_per_1m_usd=self.input_cost_per_1m_usd,
            output_cost_per_1m_usd=self.output_cost_per_1m_usd,
        )

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
    ) -> LLMResponse:
        response = await self.provider.generate(
            prompt=prompt,
            max_tokens=max_tokens,
        )

        response.cost_usd = self._calculate_response_cost(response)

        if response.cost_usd > self.max_request_cost_usd:
            raise BudgetExceededError(
                "LLM request cost limit exceeded",
                cost_usd=response.cost_usd,
            )

        return response

    async def stream(
        self,
        prompt: str,
        max_tokens: int = 1000,
    ) -> AsyncIterator[str]:
        async for token in self.provider.stream(
            prompt=prompt,
            max_tokens=max_tokens,
        ):
            yield token

    async def generate_structured(
        self,
        prompt: str,
        schema: type[T],
        max_tokens: int = 500,
        max_retries: int = 2,
        request_cost_limit_usd: float | None = None,
    ) -> tuple[T, LLMResponse]:
        messages = prompt
        total_cost = 0.0
        request_limit = min(
            self.max_request_cost_usd,
            request_cost_limit_usd
            if request_cost_limit_usd is not None
            else self.max_request_cost_usd,
        )

        for attempt in range(max_retries + 1):
            try:
                result, usage = await self.provider.generate_structured(
                    prompt=messages,
                    schema=schema,
                    max_tokens=max_tokens,
                )

                attempt_cost = self._calculate_response_cost(usage)
                total_cost += attempt_cost

                if total_cost > request_limit:
                    raise BudgetExceededError(
                        "LLM request cost limit exceeded",
                        cost_usd=total_cost,
                    )

                usage.cost_usd = total_cost
                usage.attempts = attempt + 1

                return result, usage

            except ValidationError as exc:
                messages = (
                    f"{prompt}\n\n"
                    f"The previous response was invalid. "
                    f"Correct these validation errors: "
                    f"{exc.errors(include_url=False)}. "
                    f"Return valid structured output."
                )

                if attempt == max_retries:
                    raise LLMOutputError(
                        message="Structured LLM output remained invalid after retries.",
                        attempts=attempt + 1,
                    ) from exc

        raise RuntimeError("Structured generation failed")
