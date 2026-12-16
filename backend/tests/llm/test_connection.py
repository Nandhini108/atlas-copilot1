import asyncio

from openai import AsyncOpenAI

from atlas.api.deps import get_settings


async def main() -> None:
    settings = get_settings()

    client = AsyncOpenAI(
        api_key=settings.openai_api_key,
        timeout=settings.openai_timeout,
    )

    try:
        response = await client.responses.create(
            model=settings.openai_model,
            input="Reply with exactly: Atlas Copilot connection successful.",
            max_output_tokens=30,
        )

        print("API connection successful")
        print("Model:", settings.openai_model)
        print("Response:", response.output_text)

        if response.usage:
            print("Input tokens:", response.usage.input_tokens)
            print("Output tokens:", response.usage.output_tokens)

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
