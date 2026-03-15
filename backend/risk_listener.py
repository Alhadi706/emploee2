"""
============================================================================
Risk Engine Listener (Real-Time Auto-Recalculation)
============================================================================
Description: PostgreSQL LISTEN service that triggers risk recalculation
             when degradation analysis or criticality profiles are updated
Date: March 3, 2026
Phase: I1 (Implementation & System Wiring)
============================================================================
"""

import psycopg2
import psycopg2.extras
import select
import json
import time
import logging
import os
from risk_engine import calculate_risk_for_asset

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RiskListener:
    """
    Real-time listener for degradation and criticality updates.
    Listens on PostgreSQL NOTIFY channels and triggers risk recalculation.
    """
    
    def __init__(self, db_config: dict):
        self.db_config = db_config
        self.conn = None
        self.listen_conn = None
        self.running = False
        
    def connect(self):
        """Establish database connections"""
        try:
            # Connection for LISTEN
            self.listen_conn = psycopg2.connect(**self.db_config)
            self.listen_conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT)
            
            # Separate connection for computations
            self.conn = psycopg2.connect(**self.db_config)
            
            logger.info("Database connections established")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            return False
    
    def start_listening(self):
        """Start listening on PostgreSQL NOTIFY channels"""
        try:
            with self.listen_conn.cursor() as cur:
                # Listen for degradation analysis updates
                cur.execute("LISTEN degradation_analysis_updated;")
                # Listen for criticality profile updates
                cur.execute("LISTEN criticality_updated;")
            
            logger.info("Started listening on channels:")
            logger.info("  - degradation_analysis_updated")
            logger.info("  - criticality_updated")
            self.running = True
        except Exception as e:
            logger.error(f"Failed to start listening: {e}")
            self.running = False
    
    def process_degradation_update(self, payload: str):
        """Process degradation analysis update notification"""
        try:
            data = json.loads(payload)
            asset_id = data.get('asset_id')
            analysis_id = data.get('analysis_id')
            rle_min = data.get('rle_min_years')
            rle_max = data.get('rle_max_years')
            rle_status = data.get('rle_status')
            
            logger.info(f"Degradation updated: asset={asset_id}, RLE=[{rle_min}, {rle_max}], status={rle_status}")
            
            # Trigger risk recalculation
            assessment_ids = calculate_risk_for_asset(
                asset_id=asset_id,
                db_conn=self.conn,
                trigger_source='DEGRADATION_UPDATE'
            )
            
            if assessment_ids:
                logger.info(f"✓ Risk recalculated: {len(assessment_ids)} assessments created")
            else:
                logger.warning(f"✗ Risk recalculation failed for asset {asset_id}")
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON payload: {payload} - {e}")
        except Exception as e:
            logger.error(f"Error processing degradation update: {e}", exc_info=True)
    
    def process_criticality_update(self, payload: str):
        """Process criticality profile update notification"""
        try:
            data = json.loads(payload)
            asset_id = data.get('asset_id')
            profile_id = data.get('profile_id')
            criticality_score = data.get('criticality_score')
            classification = data.get('criticality_classification')
            
            logger.info(f"Criticality updated: asset={asset_id}, score={criticality_score}, class={classification}")
            
            # Trigger risk recalculation
            assessment_ids = calculate_risk_for_asset(
                asset_id=asset_id,
                db_conn=self.conn,
                trigger_source='CRITICALITY_UPDATE'
            )
            
            if assessment_ids:
                logger.info(f"✓ Risk recalculated: {len(assessment_ids)} assessments created")
            else:
                logger.warning(f"✗ Risk recalculation failed for asset {asset_id}")
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON payload: {payload} - {e}")
        except Exception as e:
            logger.error(f"Error processing criticality update: {e}", exc_info=True)
    
    def process_notification(self, channel: str, payload: str):
        """Route notification to appropriate handler"""
        if channel == 'degradation_analysis_updated':
            self.process_degradation_update(payload)
        elif channel == 'criticality_updated':
            self.process_criticality_update(payload)
        else:
            logger.warning(f"Unknown channel: {channel}")
    
    def run(self):
        """Main event loop"""
        logger.info("Risk Listener starting...")
        
        if not self.connect():
            logger.error("Failed to connect. Exiting.")
            return
        
        self.start_listening()
        
        logger.info("Listener running. Waiting for notifications...")
        
        # Main loop
        while self.running:
            try:
                if select.select([self.listen_conn], [], [], 5) == ([], [], []):
                    # Timeout after 5 seconds, no notifications
                    continue
                
                # Poll for notifications
                self.listen_conn.poll()
                
                while self.listen_conn.notifies:
                    notify = self.listen_conn.notifies.pop(0)
                    logger.debug(f"Notification received on {notify.channel}: {notify.payload}")
                    self.process_notification(notify.channel, notify.payload)
                
            except KeyboardInterrupt:
                logger.info("Keyboard interrupt received. Shutting down...")
                self.running = False
            except psycopg2.OperationalError as e:
                logger.error(f"Database connection lost: {e}")
                logger.info("Attempting to reconnect in 5 seconds...")
                time.sleep(5)
                if not self.connect():
                    logger.error("Reconnection failed. Exiting.")
                    self.running = False
                else:
                    self.start_listening()
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}", exc_info=True)
                time.sleep(1)
        
        # Cleanup
        self.cleanup()
    
    def cleanup(self):
        """Close database connections"""
        try:
            if self.listen_conn:
                self.listen_conn.close()
                logger.info("Listen connection closed")
            if self.conn:
                self.conn.close()
                logger.info("Computation connection closed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


if __name__ == "__main__":
    # Database configuration from environment variables
    db_config = {
    'host': os.getenv('ASSET_DB_HOST', '127.0.0.1'),
    'database': 'digital_employees',
    'user': os.getenv('ASSET_DB_USER'),
    'password': os.getenv('ASSET_DB_PASS'),
    'port': int(os.getenv('ASSET_DB_PORT', 5433))
}
    
    # Create and run listener
    listener = RiskListener(db_config)
    listener.run()
