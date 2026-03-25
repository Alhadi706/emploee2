import asyncio
import aiohttp

async def main():
    async with aiohttp.ClientSession() as session:
        async with session.get('http://localhost:7860/api/admin-control/projects', headers={'x-user-role': 'super_admin', 'X-Tenant-ID': 'demo_tenant'}) as resp:
            data = await resp.text()
            print(resp.status)
            print(data[:500])

if __name__ == "__main__":
    asyncio.run(main())
