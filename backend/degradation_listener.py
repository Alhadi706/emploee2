"""
============================================================================
Degradation Engine Listener (Real-Time Auto-Recalculation)
============================================================================
Description: PostgreSQL LISTEN service that triggers degradation analysis
             when new observations are inserted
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
from degradation_engine import compute_degradation_for_asset

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DegradationListener:
    """
    Real-time listener for degradation observation insertions.
    Listens on PostgreSQL NOTIFY channel and triggers analysis.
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
        """Start listening on PostgreSQL NOTIFY channel"""
        try:
            with self.listen_conn.cursor() as cur:
                cur.execute("LISTEN degradation_observation_inserted;")
            logger.info("Started listening on channel: degradation_observation_inserted")
            self.running = True
        except Exception as e:
            logger.error(f"Failed to start listening: {e}")
            self.running = False
    
    def process_notification(self, payload: str):
        """Process a single notification"""
        try:
            data = json.loads(payload)
            asset_id = data.get('asset_id')
            degradation_type_code = data.get('degradation_type_code')
            observation_id = data.get('observation_id')
            
            logger.info(f"Received notification: asset={asset_id}, type={degradation_type_code}, obs={observation_id}")
            
            # Trigger degradation analysis
            analysis_id = compute_degradation_for_asset(
                asset_id=asset_id,
                degradation_type_code=degradation_type_code,
                db_conn=self.conn
            )
            
            if analysis_id:
                logger.info(f"✓ Analysis completed: {analysis_id}")
            else:
                logger.warning(f"✗ Analysis failed or insufficient data for asset {asset_id}")
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON payload: {payload} - {e}")
        except Exception as e:
            logger.error(f"Error processing notification: {e}", exc_info=True)
    
    def run(self):
        """Main event loop"""
        logger.info("Degradation Listener starting...")
        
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
                    logger.debug(f"Notification received: {notify.payload}")
                    self.process_notification(notify.payload)
                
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
    listener = DegradationListener(db_config)
    listener.run()
