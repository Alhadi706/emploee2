import sys

router_file = '/home/alhadi/digital_employees/backend/routers/engineering_workspace_router.py'

with open(router_file, 'r') as f:
    content = f.read()

new_routes = """
# ==== Monitoring Engine Routes ==== #

@router.get("/events")
async def get_asset_events():
    await init_tables()
    pool = await get_db_pool()
    try:
        from services.asset_monitoring_engine import evaluate_all_assets
        await evaluate_all_assets(pool)
    except Exception as e:
        print(f"Failed to run monitoring engine: {e}")
        
    async with pool.acquire() as conn:
        records = await conn.fetch("SELECT event_id, asset_id, event_type, severity, timestamp, description, resolved FROM workspace.asset_events WHERE resolved = FALSE ORDER BY timestamp DESC")
        return [dict(r) for r in records]

@router.post("/events/{event_id}/resolve")
async def resolve_asset_event(event_id: str):
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        await conn.execute("UPDATE workspace.asset_events SET resolved = TRUE WHERE event_id = $1", UUID(event_id))
    return {"status": "success"}
"""

if "@router.get(\"/events\")" not in content:
    with open(router_file, 'a') as f:
        f.write("\n" + new_routes)
    print("Patched router.")
else:
    print("Already patched.")
