import asyncio


async def fetch_ticket():
    print("Fetching ticket...")
    await asyncio.sleep(1)
    print("Ticket fetched successfully")
    return "Ticket 101"


async def fetch_customer():
    print("Fetching customer...")
    await asyncio.sleep(0.5)
    raise ValueError("Customer API failed")


async def main():
    try:
        async with asyncio.TaskGroup() as group:
            ticket_task = group.create_task(fetch_ticket())
            customer_task = group.create_task(fetch_customer())

        print(ticket_task.result())
        print(customer_task.result())

    except ExceptionGroup as errors:
        print("\nTaskGroup failed:")

        for error in errors.exceptions:
            print(type(error).__name__, "-", error)


if __name__ == "__main__":
    asyncio.run(main())