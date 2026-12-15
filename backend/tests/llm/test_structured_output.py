import asyncio

from atlas.api.deps import get_settings
from atlas.llm.openai_provider import OpenAIProvider
from atlas.llm.schemas import TicketSummary


async def main() -> None:
    settings = get_settings()

    provider = OpenAIProvider(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        timeout=settings.openai_timeout,
    )

    prompt = """
    Analyze this support ticket:

    Customer cannot connect to the company VPN.
    The VPN client displays an authentication failure.
    The issue started after a password reset.
    Multiple employees are affected.

    Return an appropriate severity, category, entities,
    and a concise summary.
    """

    try:
        summary, usage = await provider.generate_structured(
            prompt=prompt,
            schema=TicketSummary,
            max_tokens=300,
        )

        print("Structured output successful")
        print("Severity:", summary.severity)
        print("Category:", summary.category)
        print("Entities:", summary.entities)
        print("Summary:", summary.summary)
        print("Input tokens:", usage.input_tokens)
        print("Output tokens:", usage.output_tokens)

    finally:
        await provider.close()


if __name__ == "__main__":
    asyncio.run(main())
