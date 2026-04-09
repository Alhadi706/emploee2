"""Migration runner for review workflow columns"""
import asyncio, asyncpg, pathlib, os

async def run():
    conn = await asyncpg.connect(
        host='localhost', port=5433,
        user='digital', password='DigitalPass2026!',
        database='digital_employees'
    )
    sql = pathlib.Path(os.path.join(os.path.dirname(__file__), 'add_asset_review_columns.sql')).read_text()
    for stmt in sql.split(';'):
        stmt = stmt.strip()
        if not stmt or stmt.startswith('--'):
            continue
        try:
            await conn.execute(stmt)
            print('OK:', stmt[:70].replace('\n', ' '))
        except Exception as ex:
            print('SKIP:', str(ex)[:80])
    await conn.close()
    print('Migration complete ✅')

asyncio.run(run())
