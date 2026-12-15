import asyncio


async def fetch_ticket(ticket_id: int) -> str:
    print(f"Fetching ticket {ticket_id}...")

    try:
        await asyncio.sleep(3)

        return f"Ticket {ticket_id} data"

    except asyncio.CancelledError:
        print(f"Ticket {ticket_id} request was cancelled")
        raise


async def main():
    try:
        result = await asyncio.wait_for(
            fetch_ticket(101),
            timeout=1
        )

        print(result)

    except TimeoutError:
        print("Request timed out after 1 second")


if __name__ == "__main__":
    asyncio.run(main())