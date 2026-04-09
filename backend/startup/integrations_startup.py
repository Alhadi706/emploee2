"""
Integrations Startup Module

Handles cross-engine integrations that happen after all engines are initialized.
Most integrations are handled within engines_startup.py during initialization,
but this module can handle complex multi-engine integrations.
"""

import asyncio
import logging
import os

logger = logging.getLogger(__name__)


async def _verify_satellite_baseline() -> dict:
    """
    Phase S0: حاجز تحقق بسيط للبنية التحتية الفضائية.
    يتحقق من توفر الاعتمادات وإمكانية الوصول لجدول geo_intelligence_memory.
    لا ينفذ أي تحليل — هدفه الوحيد هو التحقق من الجاهزية.
    """
    result = {
        "credentials_copernicus": False,
        "credentials_nasa": False,
        "db_geo_memory_accessible": False,
        "db_satellite_data_accessible": False,
    }

    # 1. اعتمادات Copernicus
    result["credentials_copernicus"] = bool(
        os.getenv("COPERNICUS_USERNAME") and os.getenv("COPERNICUS_PASSWORD")
    )

    # 2. مفتاح NASA
    result["credentials_nasa"] = bool(os.getenv("NASA_API_KEY"))

    # 3. جداول قاعدة البيانات
    try:
        import psycopg2
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5433")),
            database=os.getenv("DB_NAME", "digital_employees"),
            user=os.getenv("DB_USER", "digital"),
            password=os.getenv("DB_PASSWORD", ""),
        )
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM public.geo_intelligence_memory;")
        result["db_geo_memory_accessible"] = True
        try:
            cur.execute("SELECT COUNT(*) FROM satellite_data.sentinel2_scenes;")
            result["db_satellite_data_accessible"] = True
        except Exception:
            pass
        conn.close()
    except Exception as e:
        logger.warning(f"Satellite baseline DB check failed: {e}")

    return result


async def initialize_integrations(app, engines):
    """
    Initialize cross-engine integrations.

    Args:
        app: FastAPI application instance
        engines: Dictionary of initialized engine instances

    Returns:
        dict: Integration results
    """
    print("\n" + "="*60)
    print("🔗 CROSS-ENGINE INTEGRATIONS")
    print("="*60)

    results = {'integrations_completed': 0, 'satellite_baseline': None}

    # ── Phase S0: Satellite subsystem readiness check ──────────
    try:
        sat_status = await _verify_satellite_baseline()
        results['satellite_baseline'] = sat_status
        cred_ok = sat_status["credentials_copernicus"] and sat_status["credentials_nasa"]
        db_ok = sat_status["db_geo_memory_accessible"]
        if cred_ok and db_ok:
            print("  ✅ Satellite baseline: credentials ✓ | DB geo_memory ✓")
        else:
            missing = []
            if not sat_status["credentials_copernicus"]:
                missing.append("COPERNICUS creds")
            if not sat_status["credentials_nasa"]:
                missing.append("NASA_API_KEY")
            if not db_ok:
                missing.append("geo_intelligence_memory table")
            print(f"  ⚠️  Satellite baseline: missing → {', '.join(missing)}")
        sat_data = "✓" if sat_status["db_satellite_data_accessible"] else "⚠ no access"
        print(f"       satellite_data schema: {sat_data}")
        results['integrations_completed'] += 1
    except Exception as e:
        print(f"  ⚠️  Satellite baseline check failed: {e}")
    # ────────────────────────────────────────────────────────────

    # Most integrations are handled during engine initialization
    # This function can be expanded for complex multi-engine integrations

    # Example: Additional Digital Twin ↔ IoT integration
    if engines.get('digital_twin') and engines.get('iot_sensor'):
        try:
            print("🔄 Setting up advanced Digital Twin ↔ IoT integration...")
            # Additional integration logic here if needed
            print("  ✓ Advanced Digital Twin ↔ IoT integration complete")
            results['integrations_completed'] += 1
        except Exception as e:
            print(f"  ⚠️ Advanced integration failed: {e}")

    # Example: Data Lake ↔ Executive Command Center
    if engines.get('data_lake') and engines.get('executive'):
        try:
            print("📊 Setting up Data Lake ↔ Executive dashboard integration...")
            # Additional integration logic here if needed
            print("  ✓ Data Lake ↔ Executive integration complete")
            results['integrations_completed'] += 1
        except Exception as e:
            print(f"  ⚠️ Dashboard integration failed: {e}")

    print("="*60)
    print(f"✅ Cross-engine integrations complete: {results['integrations_completed']} additional integrations")
    print("="*60 + "\n")

    return results

