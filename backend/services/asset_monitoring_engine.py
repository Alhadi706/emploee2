import json
import logging

logger = logging.getLogger(__name__)

async def evaluate_all_assets(pool):
    """
    Scans all assets and generates events based on rules.
    """
    try:
        async with pool.acquire() as conn:
            # First ensure table exists
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS workspace.asset_events (
                    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    asset_id UUID,
                    event_type TEXT,
                    severity TEXT,
                    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                    description TEXT,
                    resolved BOOLEAN DEFAULT FALSE
                )
            """)

            assets = await conn.fetch("SELECT id, properties FROM workspace.assets")
            for asset in assets:
                a_id = asset['id']
                props_json = asset['properties']
                if not props_json: continue
                
                try:
                    if isinstance(props_json, str):
                        props = json.loads(props_json)
                    else:
                        props = props_json
                except Exception:
                    continue
                
                health = props.get('health_score', 100)
                status = props.get('status', 'Active')

                # Rule 1: CRITICAL RISK -> health < 30
                if health < 30:
                    await _emit_event(conn, a_id, "CRITICAL_ASSET_RISK", "critical", f"Health score extremely low: {health}")
                # Rule 2: MAINTENANCE REQUIRED -> health < 50
                elif health < 50:
                    await _emit_event(conn, a_id, "MAINTENANCE_REQUIRED", "warning", f"Health score is concerning: {health}")
                # Note: if health handles recover, we might auto-resolve, but for now we won't overcomplicate.
                
                # Rule 3: INACTIVE
                if str(status).lower() == 'inactive':
                    await _emit_event(conn, a_id, "ASSET_INACTIVE", "warning", "Asset is currently inactive")

    except Exception as e:
        logger.error(f"Error in evaluate_all_assets: {e}")

async def _emit_event(conn, asset_id, ev_type, severity, desc):
    exists = await conn.fetchval(
        "SELECT event_id FROM workspace.asset_events WHERE asset_id=$1 AND event_type=$2 AND resolved=FALSE",
        asset_id, ev_type
    )
    if not exists:
        await conn.execute(
            "INSERT INTO workspace.asset_events(asset_id, event_type, severity, description) VALUES($1, $2, $3, $4)",
            asset_id, ev_type, severity, desc
        )

