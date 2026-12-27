from collections.abc import Sequence
from typing import Protocol

from openai import AsyncOpenAI


class EmbeddingProvider(Protocol):
    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        ...

    async def close(self) -> None:
        ...


class EmbeddingConfigurationError(RuntimeError):
    """Raised when the configured embedding provider cannot be used."""


class OpenAIEmbedder:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 30.0,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._client: AsyncOpenAI | None = None

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []

        if not self._api_key:
            raise EmbeddingConfigurationError(
                "OPENAI_API_KEY is required for document search."
            )

        client = self._get_client()
        vectors: list[list[float]] = []

        for start in range(0, len(texts), 64):
            batch = texts[start : start + 64]
            response = await client.embeddings.create(
                model=self._model,
                input=list(batch),
            )
            vectors.extend(
                item.embedding
                for item in sorted(response.data, key=lambda item: item.index)
            )

        if len(vectors) != len(texts):
            raise RuntimeError("Embedding provider returned an incomplete result.")

        return vectors

    def _get_client(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self._api_key,
                timeout=self._timeout,
                max_retries=0,
            )

        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None
