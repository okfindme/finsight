import asyncio
async def number_stream(limit:int):
    for i in range(limit):
        await asyncio.sleep(0.1)
        yield {
            "number":i,
            "is_event":i%2==0
        }

async def main():
    async for event in number_stream(5):
        print(f"got :{event}")

asyncio.run(main())