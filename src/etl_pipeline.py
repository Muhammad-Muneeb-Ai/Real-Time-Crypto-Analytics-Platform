"""
CryptoVision Pro - ETL Pipeline Orchestrator
Automated ETL pipeline with scheduling and monitoring.
"""

import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.interval import IntervalTrigger
    from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
    APSCHEDULER_AVAILABLE = True
except ImportError:
    BackgroundScheduler = None
    IntervalTrigger = None
    EVENT_JOB_EXECUTED = None
    EVENT_JOB_ERROR = None
    APSCHEDULER_AVAILABLE = False

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from config import etl_config, logging_config
from database import db_manager
from extract import extractor
from transform import transformer
from load import loader

# Setup logging
logging.basicConfig(
    level=getattr(logging, logging_config.level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(logging_config.etl_log_file),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class ETLPipeline:
    """
    ETL Pipeline orchestrator with scheduling.
    
    Features:
    - Automated scheduling with APScheduler
    - Comprehensive error handling
    - Pipeline monitoring and logging
    - Manual trigger capability
    """
    
    def __init__(self):
        """Initialize ETL pipeline."""
        self.scheduler = BackgroundScheduler() if APSCHEDULER_AVAILABLE else None
        self.is_running = False
        self.last_run: Optional[datetime] = None
        self.last_status: str = "idle"
        self.records_processed = 0
        
        # Add job listeners
        if self.scheduler is not None:
            self.scheduler.add_listener(
                self._on_job_executed, EVENT_JOB_EXECUTED
            )
            self.scheduler.add_listener(
                self._on_job_error, EVENT_JOB_ERROR
            )
    
    def _on_job_executed(self, event):
        """Callback for successful job execution."""
        logger.info(f"Job {event.job_id} executed successfully")
    
    def _on_job_error(self, event):
        """Callback for job execution error."""
        logger.error(f"Job {event.job_id} failed: {event.exception}")
    
    def run_etl(
        self, 
        coin_limit: int = None,
        skip_load: bool = False
    ) -> bool:
        """
        Execute full ETL pipeline.
        
        Args:
            coin_limit: Number of coins to extract (default from config)
            skip_load: If True, skip database loading (for testing)
            
        Returns:
            True if successful
        """
        if self.is_running:
            logger.warning("ETL already in progress, skipping...")
            return False
        
        self.is_running = True
        self.last_status = "running"
        start_time = time.time()
        
        try:
            logger.info("=" * 50)
            logger.info("Starting ETL Pipeline")
            logger.info("=" * 50)
            
            # Use config default if not specified
            if coin_limit is None:
                coin_limit = etl_config.coins_per_request
            
            # Step 1: Extract
            logger.info(f"Step 1/3: Extracting top {coin_limit} coins...")
            raw_data, success, error = extractor.extract_with_logging(coin_limit)
            
            if not success:
                logger.error(f"Extraction failed: {error}")
                self.last_status = "failed"
                return False
            
            logger.info(f"✓ Extracted {len(raw_data)} coins")
            
            # Step 2: Transform
            logger.info("Step 2/3: Transforming data...")
            transformer.extracted_at = datetime.utcnow()
            transformed_data = transformer.transform_coin_data(raw_data)
            
            # Validate data
            valid_data, invalid_count = transformer.validate_data(transformed_data)
            
            if not valid_data:
                logger.error("No valid data after transformation")
                self.last_status = "failed"
                return False
            
            logger.info(f"✓ Transformed {len(valid_data)} records")
            if invalid_count > 0:
                logger.warning(f"  ({invalid_count} invalid records skipped)")
            
            # Calculate metrics
            metrics = transformer.calculate_market_metrics(valid_data)
            logger.info(
                f"  Total Market Cap: ${metrics.get('total_market_cap', 0):,.0f}"
            )
            logger.info(
                f"  BTC Dominance: {metrics.get('btc_dominance', 0):.2f}%"
            )
            
            # Step 3: Load
            if not skip_load:
                logger.info("Step 3/3: Loading to database...")
                inserted, updated, errors = loader.load_data(valid_data)
                
                if errors and len(errors) > 1:  # More than just "No data"
                    logger.error(f"Load errors: {errors}")
                    self.last_status = "partial"
                else:
                    logger.info(
                        f"✓ Loaded: {inserted} inserted, {updated} updated"
                    )
                    
                    # Verify load
                    if loader.verify_load(len(valid_data)):
                        logger.info("✓ Load verification passed")
                    else:
                        logger.warning("! Load verification failed")
            else:
                logger.info("Step 3/3: Skipped (skip_load=True)")
            
            # Update tracking
            self.last_run = datetime.utcnow()
            self.records_processed = len(valid_data)
            self.last_status = "success"
            
            elapsed = time.time() - start_time
            logger.info("=" * 50)
            logger.info(f"ETL Complete in {elapsed:.2f}s")
            logger.info("=" * 50)
            
            return True
            
        except Exception as e:
            logger.exception("ETL pipeline failed")
            self.last_status = "error"
            return False
            
        finally:
            self.is_running = False
    
    def start_scheduler(self) -> None:
        """Start the ETL scheduler."""
        interval_minutes = etl_config.interval_minutes
        
        # Add scheduled job
        self.scheduler.add_job(
            func=self.run_etl,
            trigger=IntervalTrigger(minutes=interval_minutes),
            id='etl_job',
            name='Crypto ETL Pipeline',
            replace_existing=True
        )
        
        self.scheduler.start()
        logger.info(
            f"ETL scheduler started (interval: {interval_minutes} minutes)"
        )
    
    def stop_scheduler(self) -> None:
        """Stop the ETL scheduler."""
        self.scheduler.shutdown()
        logger.info("ETL scheduler stopped")
    
    def get_status(self) -> dict:
        """
        Get current pipeline status.
        
        Returns:
            Status dictionary
        """
        return {
            'is_running': self.is_running,
            'last_run': self.last_run.isoformat() if self.last_run else None,
            'last_status': self.last_status,
            'records_processed': self.records_processed,
            'next_run': None
        }
    
    def cleanup_old_data(self) -> int:
        """Clean up old data from database."""
        deleted = db_manager.cleanup_old_data(etl_config.data_retention_days)
        logger.info(f"Cleaned up {deleted} old records")
        return deleted


# Global pipeline instance
pipeline = ETLPipeline()


def run_single_etl():
    """Run single ETL execution (for manual trigger)."""
    return pipeline.run_etl()


def start_automated_etl():
    """Start automated ETL with scheduling."""
    # Ensure tables exist
    db_manager.create_tables()
    
    # Run initial ETL
    pipeline.run_etl()
    
    # Start scheduler
    pipeline.start_scheduler()
    
    try:
        # Keep main thread alive
        while True:
            time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        pipeline.stop_scheduler()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='CryptoVision ETL Pipeline')
    parser.add_argument(
        '--run-once', 
        action='store_true',
        help='Run ETL once and exit'
    )
    parser.add_argument(
        '--limit', 
        type=int,
        default=50,
        help='Number of coins to extract'
    )
    parser.add_argument(
        '--skip-load',
        action='store_true',
        help='Skip database loading (for testing)'
    )
    parser.add_argument(
        '--cleanup',
        action='store_true',
        help='Clean up old data and exit'
    )
    
    args = parser.parse_args()
    
    # Ensure database is ready
    db_manager.create_tables()
    
    if args.cleanup:
        pipeline.cleanup_old_data()
    elif args.run_once:
        success = pipeline.run_etl(
            coin_limit=args.limit,
            skip_load=args.skip_load
        )
        sys.exit(0 if success else 1)
    else:
        start_automated_etl()
