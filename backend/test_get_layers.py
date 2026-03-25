import asyncio
import aiohttp

async def main():
    async with aiohttp.ClientSession() as session:
        async with session.get('http://localhost:7860/api/v1/workspace/layers?projectId=7') as resp:
            print(resp.status)
            print(await resp.text())

if __name__ == "__main__":
    asyncio.run(main())
