import sys

router_file = '/home/alhadi/digital_employees/backend/routers/engineering_workspace_router.py'

with open(router_file, 'r') as f:
    content = f.read()

new_routes = """
# ==== Temporal Analysis Routes ==== #

@router.get("/temporal-analysis/patterns")
async def get_temporal_patterns():
    await init_tables()
    pool = await get_db_pool()
    try:
        from services.temporal_analysis_engine import run_temporal_analysis
        await run_temporal_analysis(pool)
    except Exception as e:
        print(f"Failed to run temporal analysis: {e}")
        
    async with pool.acquire() as conn:
        records = await conn.fetch("SELECT analysis_id, asset_id, analysis_type, confidence_score, detected_pattern, first_detected, last_updated FROM workspace.asset_temporal_analysis ORDER BY confidence_score DESC")
        return [dict(r) for r in records]

@router.get("/temporal-analysis/assets")
async def get_temporal_assets():
    # Return assets that have issues, effectively doing the same but shaped per-asset
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        records = await conn.fetch(\"""
            SELECT a.id, a.asset_name, a.asset_type, t.analysis_type, t.confidence_score, t.detected_pattern
            FROM workspace.asset_temporal_analysis t
            JOIN workspace.assets a ON t.asset_id = a.id
            ORDER BY t.confidence_score DESC
        \""")
        return [dict(r) for r in records]
"""

if "@router.get(\"/temporal-analysis/patterns\")" not in content:
    with open(router_file, 'a') as f:
        f.write("\n" + new_routes)
    print("Patched router with temporal analysis.")
else:
    print("Already patched.")
