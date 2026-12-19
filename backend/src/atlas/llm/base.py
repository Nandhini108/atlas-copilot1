
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@dataclass
class LLMResponse:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float = 0.0
    attempts: int = 1


class LLMProvider(ABC):
    @property
    @abstractmethod
    def model(self) -> str:
        """Return the configured model identifier."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
    ) -> LLMResponse:
        """Generate a response from the configured language model."""

    @abstractmethod
    async def generate_structured(
        self,
        prompt: str,
        schema: type[T],
        max_tokens: int = 500,
    ) -> tuple[T, LLMResponse]:
        """Generate a response validated against a Pydantic schema."""

    @abstractmethod
    def stream(
        self,
        prompt: str,
        max_tokens: int = 1000,
    ) -> AsyncIterator[str]:
        """Stream generated text tokens."""
