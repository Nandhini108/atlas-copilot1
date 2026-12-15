import asyncio
import time


async def fetch_data(ticket_id: int, semaphore: asyncio.Semaphore, state: dict):
    async with semaphore:
        state["current"] += 1

        state["peak"] = max(
            state["peak"],
            state["current"]
        )

        print(
            f"Started ticket {ticket_id} | "
            f"Currently running: {state['current']}"
        )

        try:
            await asyncio.sleep(1)

            print(f"Completed ticket {ticket_id}")

            return f"Ticket {ticket_id} data"

        finally:
            state["current"] -= 1


async def main():
    semaphore = asyncio.Semaphore(5)

    state = {
        "current": 0,
        "peak": 0
    }

    start = time.perf_counter()

    tasks = [
        fetch_data(ticket_id, semaphore, state)
        for ticket_id in range(1, 21)
    ]

    results = await asyncio.gather(*tasks)

    elapsed = time.perf_counter() - start

    print("\nTotal results:", len(results))
    print("Peak concurrent tasks:", state["peak"])
    print(f"Total execution time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    asyncio.run(main())