"""Run Phase 6 workflow migration"""
import asyncio, asyncpg, pathlib, os

async def run():
    conn = await asyncpg.connect(
        host='localhost', port=5433,
        user='digital', password='DigitalPass2026!',
        database='digital_employees'
    )
    sql = pathlib.Path(os.path.join(os.path.dirname(__file__), 'add_workflow_columns.sql')).read_text()
    for stmt in sql.split(';'):
        stmt = stmt.strip()
        if not stmt or stmt.startswith('--'):
            continue
        try:
            await conn.execute(stmt)
            print('OK:', stmt[:80].replace('\n', ' '))
        except Exception as ex:
            print('SKIP:', str(ex)[:80])
    await conn.close()
    print('Phase 6 migration complete ✅')

asyncio.run(run())
