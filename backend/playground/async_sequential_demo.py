import asyncio
import time


async def fetch_data(ticket_id: int) -> str:
    print(f"Started fetching ticket {ticket_id}")

    await asyncio.sleep(1)

    print(f"Completed fetching ticket {ticket_id}")

    return f"Ticket {ticket_id} data"

async def main():
    start = time.perf_counter()

    results = []

    results.append(await fetch_data(101))
    results.append(await fetch_data(102))
    results.append(await fetch_data(103))

    elapsed = time.perf_counter() - start

    print("\nResults:", results)
    print(f"Total time: {elapsed:.2f} seconds")

if __name__ == "__main__":
    asyncio.run(main())