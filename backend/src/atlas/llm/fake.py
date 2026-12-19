
from collections.abc import AsyncIterator
from typing import TypeVar

from pydantic import BaseModel

from atlas.llm.base import LLMProvider, LLMResponse

T = TypeVar("T", bound=BaseModel)


class FakeLLM(LLMProvider):
    """Fake LLM provider for automated testing without API calls."""

    @property
    def model(self) -> str:
        return self._model

    def __init__(
        self,
        text_response: str = "Fake LLM response",
        structured_response: dict[str, object] | None = None,
        model: str = "fake-model",
    ) -> None:
        self.text_response = text_response
        self.structured_response = structured_response or {
            "severity": "high",
            "category": "VPN Authentication Issue",
            "entities": ["VPN", "Authentication"],
            "summary": "Users cannot connect to the corporate VPN.",
        }
        self._model = model

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
    ) -> LLMResponse:
        return LLMResponse(
            text=self.text_response,
            model=self.model,
            input_tokens=100,
            output_tokens=50,
        )

    async def stream(
        self,
        prompt: str,
        max_tokens: int = 1000,
    ) -> AsyncIterator[str]:
        words = self.text_response.split()

        for index, word in enumerate(words):
            yield word if index == 0 else f" {word}"

    async def generate_structured(
        self,
        prompt: str,
        schema: type[T],
        max_tokens: int = 500,
    ) -> tuple[T, LLMResponse]:

        result = schema.model_validate(self.structured_response)

        response = LLMResponse(
            text=result.model_dump_json(),
            model=self.model,
            input_tokens=100,
            output_tokens=50,
        )

        return result, response
