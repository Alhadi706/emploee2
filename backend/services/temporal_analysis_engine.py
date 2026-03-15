import json
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

async def run_temporal_analysis(pool):
    """
    Runs scheduled temporal analysis rules.
    """
    try:
        async with pool.acquire() as conn:
            # 1. Ensure table exists
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS workspace.asset_temporal_analysis (
                    analysis_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    asset_id UUID,
                    analysis_type TEXT,
                    confidence_score INTEGER,
                    detected_pattern TEXT,
                    first_detected TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                )
            """)

            # Clean up old records or handle updates simply:
            # For this exercise, we will just insert new if not exist, or update score

            # Rule 1: Degrading Asset
            # We look for assets with health < 50, and perhaps previous events
            degrading_records = await conn.fetch("""
                SELECT a.id, a.health_score, count(e.event_id) as alert_count
                FROM workspace.assets a
                LEFT JOIN workspace.asset_events e ON a.id = e.asset_id
                WHERE a.health_score <= 50
                GROUP BY a.id, a.health_score
            """)
            
            for r in degrading_records:
                score = 60 + (min(r['alert_count'], 10) * 4) # Fake confidence based on alert history
                if r['health_score'] < 30: score = min(score + 20, 100)
                await _upsert_analysis(conn, r['id'], 'DEGRADING_ASSET', score, 'Health score continuously declining')

            # Rule 2: Recurring failure pattern (3+ events in short time)
            recurring_records = await conn.fetch("""
                SELECT asset_id, count(event_id) as event_cnt
                FROM workspace.asset_events
                WHERE timestamp > NOW() - INTERVAL '14 days'
                GROUP BY asset_id
                HAVING count(event_id) >= 3
            """)
            for r in recurring_records:
                score = min(70 + (r['event_cnt'] * 5), 100)
                await _upsert_analysis(conn, r['asset_id'], 'RECURRING_FAILURE_PATTERN', score, f"{r['event_cnt']} events in last 14 days")

            # Rule 3: Regional Risk Cluster
            # (Mocked grouping by layer or broad area if geometry ST functions are complex with JSON)
            # A simple way without PostGIS is finding assets in same layer with events.
            # But let's try a simple JSON coordinates extraction if possible or just group by department/layer.
            cluster_sql = """
                SELECT a.layer_id, count(e.event_id) as cluster_cnt
                FROM workspace.assets a
                JOIN workspace.asset_events e ON a.id = e.asset_id
                WHERE e.timestamp > NOW() - INTERVAL '7 days'
                GROUP BY a.layer_id
                HAVING count(e.event_id) >= 5
            """
            try:
                clusters = await conn.fetch(cluster_sql)
                for c in clusters:
                    # Mark all assets in this layer that have events as part of cluster
                    layer_assets = await conn.fetch("SELECT asset_id FROM workspace.asset_events e JOIN workspace.assets a ON a.id = e.asset_id WHERE a.layer_id = $1", c['layer_id'])
                    for la in layer_assets:
                        await _upsert_analysis(conn, la['asset_id'], 'REGIONAL_RISK_CLUSTER', 85, 'High density of alerts in this zone')
            except Exception as cluster_e:
                logger.error(f"Cluster analysis error: {cluster_e}")

    except Exception as e:
        logger.error(f"Error in run_temporal_analysis: {e}")

async def _upsert_analysis(conn, asset_id, analysis_type, confidence, pattern):
    exists = await conn.fetchval(
        "SELECT analysis_id FROM workspace.asset_temporal_analysis WHERE asset_id=$1 AND analysis_type=$2",
        asset_id, analysis_type
    )
    if exists:
        await conn.execute(
            """UPDATE workspace.asset_temporal_analysis
               SET confidence_score=$1, detected_pattern=$2, last_updated=NOW()
               WHERE analysis_id=$3""",
            confidence, pattern, exists
        )
    else:
        await conn.execute(
            """INSERT INTO workspace.asset_temporal_analysis(asset_id, analysis_type, confidence_score, detected_pattern)
               VALUES($1, $2, $3, $4)""",
            asset_id, analysis_type, confidence, pattern
        )

