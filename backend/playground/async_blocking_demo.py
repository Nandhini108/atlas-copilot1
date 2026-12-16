import asyncio
import time


async def blocking_task(task_id: int):
    print(f"Blocking task {task_id} started")

    time.sleep(1)

    print(f"Blocking task {task_id} completed")


async def non_blocking_task(task_id: int):
    print(f"Non-blocking task {task_id} started")

    await asyncio.sleep(1)

    print(f"Non-blocking task {task_id} completed")


async def main():

    print("========== BLOCKING EXECUTION ==========")

    start = time.perf_counter()

    await asyncio.gather(
        blocking_task(1),
        blocking_task(2),
        blocking_task(3)
    )

    print(
        f"Blocking execution time: "
        f"{time.perf_counter() - start:.2f} seconds"
    )

    print("\n========== NON-BLOCKING EXECUTION ==========")

    start = time.perf_counter()

    await asyncio.gather(
        non_blocking_task(1),
        non_blocking_task(2),
        non_blocking_task(3)
    )

    print(
        f"Non-blocking execution time: "
        f"{time.perf_counter() - start:.2f} seconds"
    )


if __name__ == "__main__":
    asyncio.run(main())