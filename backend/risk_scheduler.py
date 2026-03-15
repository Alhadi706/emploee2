"""
============================================================================
Background Job Scheduler (Periodic Risk Recalculation)
============================================================================
Description: Scheduled jobs for periodic risk recalculation per governance rules
             - Quarterly: HIGH/EXTREME risk assets
             - Annual: MODERATE/LOW risk assets
Date: March 3, 2026
Phase: I1 (Implementation & System Wiring)
============================================================================
"""

import logging
import time
import os
from datetime import datetime
from typing import List
import psycopg2
from psycopg2.extras import DictCursor
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from risk_engine import calculate_risk_for_asset

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RiskRecalculationScheduler:

    def __init__(self, db_config: dict):
        self.db_config = db_config
        self.conn = None
        self.scheduler = BlockingScheduler()

    def connect(self):
        try:
            self.conn = psycopg2.connect(**self.db_config)
            logger.info("Database connection established")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            return False

    def get_stale_high_extreme_assets(self, days_threshold: int = 90) -> List[str]:
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute(f"""
                SELECT DISTINCT asset_id
                FROM asset_intelligence.asset_risk_assessment
                WHERE is_current = TRUE
                  AND risk_classification IN ('HIGH', 'EXTREME')
                  AND calculated_at < NOW() - INTERVAL '{days_threshold} days'
                  AND time_horizon_years = 1
            """)
            return [row['asset_id'] for row in cur.fetchall()]

    def get_stale_moderate_low_assets(self, days_threshold: int = 365) -> List[str]:
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute(f"""
                SELECT DISTINCT asset_id
                FROM asset_intelligence.asset_risk_assessment
                WHERE is_current = TRUE
                  AND risk_classification IN ('MODERATE', 'LOW')
                  AND calculated_at < NOW() - INTERVAL '{days_threshold} days'
                  AND time_horizon_years = 1
            """)
            return [row['asset_id'] for row in cur.fetchall()]

    def recalculate_high_extreme_assets(self):
        logger.info("=" * 70)
        logger.info("QUARTERLY RECALCULATION: HIGH/EXTREME ASSETS")
        logger.info("=" * 70)

        assets = self.get_stale_high_extreme_assets()
        logger.info(f"Found {len(assets)} HIGH/EXTREME assets requiring recalculation")

        for asset_id in assets:
            try:
                calculate_risk_for_asset(
                    asset_id=asset_id,
                    db_conn=self.conn,
                    trigger_source='SCHEDULED_QUARTERLY'
                )
                logger.info(f"  ✓ {asset_id}")
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"  ✗ {asset_id}: {e}")

        logger.info("=" * 70)

    def recalculate_moderate_low_assets(self):
        logger.info("=" * 70)
        logger.info("ANNUAL RECALCULATION: MODERATE/LOW ASSETS")
        logger.info("=" * 70)

        assets = self.get_stale_moderate_low_assets()
        logger.info(f"Found {len(assets)} MODERATE/LOW assets requiring recalculation")

        for asset_id in assets:
            try:
                calculate_risk_for_asset(
                    asset_id=asset_id,
                    db_conn=self.conn,
                    trigger_source='SCHEDULED_ANNUAL'
                )
                logger.info(f"  ✓ {asset_id}")
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"  ✗ {asset_id}: {e}")

        logger.info("=" * 70)

    def daily_health_check(self):
        logger.info("=" * 70)
        logger.info("DAILY HEALTH CHECK")
        logger.info("=" * 70)
        logger.info("Health check completed.")
        logger.info("=" * 70)

    def setup_jobs(self):
        self.scheduler.add_job(
            self.recalculate_high_extreme_assets,
            CronTrigger(month='*/3', day=1, hour=2, minute=0),
            id='quarterly_high_extreme',
            name='Quarterly HIGH/EXTREME Recalculation',
            replace_existing=True
        )

        self.scheduler.add_job(
            self.recalculate_moderate_low_assets,
            CronTrigger(month=1, day=1, hour=3, minute=0),
            id='annual_moderate_low',
            name='Annual MODERATE/LOW Recalculation',
            replace_existing=True
        )

        self.scheduler.add_job(
            self.daily_health_check,
            CronTrigger(hour=1, minute=0),
            id='daily_health_check',
            name='Daily Health Check',
            replace_existing=True
        )

    def run(self):
        logger.info("Risk Recalculation Scheduler starting...")

        if not self.connect():
            logger.error("Failed to connect to database. Exiting.")
            return

        self.setup_jobs()

        logger.info("=" * 70)
        logger.info("Scheduler running.")

        for job in self.scheduler.get_jobs():
            logger.info(f"  Job scheduled: {job.name}")

        logger.info("=" * 70)

        try:
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            logger.info("Scheduler shutdown requested")
            self.scheduler.shutdown()
            if self.conn:
                self.conn.close()
                logger.info("Database connection closed")


if __name__ == "__main__":

    db_config = {
        'host': os.getenv('ASSET_DB_HOST', '127.0.0.1'),
        'database': 'digital_employees',
        'user': os.getenv('ASSET_DB_USER'),
        'password': os.getenv('ASSET_DB_PASS'),
        'port': int(os.getenv('ASSET_DB_PORT', 5433))
    }

    scheduler = RiskRecalculationScheduler(db_config)
    scheduler.run()