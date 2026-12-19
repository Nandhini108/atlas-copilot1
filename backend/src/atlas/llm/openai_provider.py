from collections.abc import AsyncIterator
from typing import TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel

from atlas.llm.base import LLMProvider, LLMResponse

T = TypeVar("T", bound=BaseModel)


class OpenAIProvider(LLMProvider):
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 30.0,
    ) -> None:
        self._model = model
        self.client = AsyncOpenAI(
            api_key=api_key,
            timeout=timeout,
            max_retries=0,
        )

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
    ) -> LLMResponse:
        response = await self.client.responses.create(
            model=self.model,
            input=prompt,
            max_output_tokens=max_tokens,
        )

        usage = response.usage

        return LLMResponse(
            text=response.output_text,
            model=self.model,
            input_tokens=usage.input_tokens if usage else 0,
            output_tokens=usage.output_tokens if usage else 0,
        )

    async def generate_structured(
        self,
        prompt: str,
        schema: type[T],
        max_tokens: int = 500,
    ) -> tuple[T, LLMResponse]:
        response = await self.client.responses.parse(
            model=self.model,
            input=prompt,
            text_format=schema,
            max_output_tokens=max_tokens,
        )

        if response.output_parsed is None:
            raise ValueError("Model returned no structured output")

        usage = response.usage

        result = LLMResponse(
            text=response.output_text,
            model=self.model,
            input_tokens=usage.input_tokens if usage else 0,
            output_tokens=usage.output_tokens if usage else 0,
        )

        return response.output_parsed, result

    async def stream(
        self,
        prompt: str,
        max_tokens: int = 1000,
    ) -> AsyncIterator[str]:
        async with self.client.responses.stream(
            model=self.model,
            input=prompt,
            max_output_tokens=max_tokens,
        ) as response_stream:
            async for event in response_stream:
                if event.type == "response.output_text.delta":
                    yield event.delta

            await response_stream.get_final_response()    
    
    async def close(self) -> None:
        await self.client.close()

    @property
    def model(self) -> str:
        return self._model
