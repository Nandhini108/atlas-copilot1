import asyncio


async def fetch_ticket(ticket_id: int) -> str:
    print(f"Fetching ticket {ticket_id}")

    await asyncio.sleep(1)

    if ticket_id == 103:
        raise ValueError("Ticket 103 API request failed")

    return f"Ticket {ticket_id} data"


async def main():

    results = await asyncio.gather(
        *(fetch_ticket(i) for i in range(101, 106)),
        return_exceptions=True
    )

    successful_results = []
    failed_results = []

    for result in results:
        if isinstance(result, Exception):
            failed_results.append(str(result))
        else:
            successful_results.append(result)

    print("\nSuccessful results:")
    for result in successful_results:
        print(result)

    print("\nFailed results:")
    for result in failed_results:
        print(result)

    print("\nSummary:")
    print("Successful:", len(successful_results))
    print("Failed:", len(failed_results))


if __name__ == "__main__":
    asyncio.run(main())