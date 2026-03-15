import asyncio
import asyncpg
async def main():
    pool = await asyncpg.create_pool("postgresql://digital:DigitalPass2026!@localhost:5433/asset_intelligence")
    async with pool.acquire() as conn:
        print(await conn.fetch("SELECT column_name, data_type FROM information_schema.columns WHERE table_schema='workspace' AND table_name='assets'"))
asyncio.run(main())
