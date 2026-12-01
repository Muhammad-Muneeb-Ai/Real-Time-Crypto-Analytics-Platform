"""
CryptoVision Pro - Data Loading Module
Handles data loading to PostgreSQL with UPSERT operations.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Tuple

from database import db_manager, CryptoMarket
from config import DATA_DIR

logger = logging.getLogger(__name__)


class DataLoader:
    """
    Data loader for cryptocurrency market data.
    
    Features:
    - Batch UPSERT operations
    - Data validation before loading
    - Load logging and tracking
    - Error recovery
    """
    
    def __init__(self):
        """Initialize loader."""
        self.load_logs_dir = DATA_DIR / "load_logs"
        self.load_logs_dir.mkdir(exist_ok=True)
        self.batch_size = 100
    
    def load_data(
        self, 
        data: List[Dict[str, Any]]
    ) -> Tuple[int, int, List[str]]:
        """
        Load data to database with UPSERT.
        
        Args:
            data: Transformed data to load
            
        Returns:
            Tuple of (inserted_count, updated_count, errors)
        """
        if not data:
            logger.warning("No data to load")
            return 0, 0, ["No data provided"]
        
        errors = []
        inserted = 0
        updated = 0
        
        try:
            # Perform UPSERT operation
            inserted, updated = db_manager.upsert_crypto_data(data)
            
            logger.info(
                f"Load complete: {inserted} inserted, {updated} updated"
            )
            
            # Log the load operation
            self._log_load(data, inserted, updated, errors)
            
        except Exception as e:
            error_msg = f"Load failed: {str(e)}"
            logger.error(error_msg)
            errors.append(error_msg)
            self._log_load(data, 0, 0, errors)
        
        return inserted, updated, errors
    
    def _log_load(
        self,
        data: List[Dict[str, Any]],
        inserted: int,
        updated: int,
        errors: List[str]
    ) -> Path:
        """
        Log load operation details.
        
        Args:
            data: Data that was loaded
            inserted: Number of records inserted
            updated: Number of records updated
            errors: List of error messages
            
        Returns:
            Path to log file
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        log_file = self.load_logs_dir / f"load_{timestamp}.json"
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "records_processed": len(data),
            "inserted": inserted,
            "updated": updated,
            "errors": errors,
            "sample_data": data[:3] if data else []
        }
        
        with open(log_file, 'w') as f:
            json.dump(log_entry, f, indent=2, default=str)
        
        logger.debug(f"Load logged to {log_file}")
        return log_file
    
    def verify_load(
        self, 
        expected_count: int
    ) -> bool:
        """
        Verify data was loaded correctly.
        
        Args:
            expected_count: Expected number of records
            
        Returns:
            True if verification passed
        """
        try:
            latest_data = db_manager.get_latest_data()
            actual_count = len(latest_data)
            
            if actual_count >= expected_count * 0.95:  # 5% tolerance
                logger.info(
                    f"Load verification passed: {actual_count} records"
                )
                return True
            else:
                logger.warning(
                    f"Load verification failed: "
                    f"expected {expected_count}, got {actual_count}"
                )
                return False
                
        except Exception as e:
            logger.error(f"Load verification error: {e}")
            return False
    
    def get_load_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about loaded data.
        
        Returns:
            Dictionary with load statistics
        """
        try:
            latest_data = db_manager.get_latest_data()
            
            if latest_data.empty:
                return {
                    'total_records': 0,
                    'latest_extraction': None,
                    'coins_count': 0
                }
            
            return {
                'total_records': len(latest_data),
                'latest_extraction': latest_data['extracted_at'].iloc[0],
                'coins_count': latest_data['coin_id'].nunique(),
                'price_range': {
                    'min': latest_data['current_price'].min(),
                    'max': latest_data['current_price'].max()
                },
                'market_cap_range': {
                    'min': latest_data['market_cap'].min(),
                    'max': latest_data['market_cap'].max()
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting load statistics: {e}")
            return {}
    
    def rollback_last_load(self) -> int:
        """
        Rollback the most recent load operation.
        
        Returns:
            Number of records deleted
        """
        try:
            from database import db_manager
            
            with db_manager.get_session() as session:
                # Get the latest extraction timestamp
                latest = session.query(CryptoMarket).order_by(
                    CryptoMarket.extracted_at.desc()
                ).first()
                
                if not latest:
                    logger.warning("No data to rollback")
                    return 0
                
                # Delete records from latest extraction
                from sqlalchemy import delete
                result = session.execute(
                    delete(CryptoMarket).where(
                        CryptoMarket.extracted_at == latest.extracted_at
                    )
                )
                
                deleted = result.rowcount
                logger.warning(f"Rolled back {deleted} records")
                return deleted
                
        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            return 0


# Global loader instance
loader = DataLoader()


if __name__ == "__main__":
    # Test loading with sample data
    sample_data = [
        {
            'coin_id': 'test-coin',
            'symbol': 'TEST',
            'name': 'Test Coin',
            'current_price': 100.0,
            'market_cap': 1000000,
            'total_volume': 500000,
            'price_change_24h': 5.0,
            'price_change_percentage_24h': 5.0,
            'market_cap_rank': 999,
            'circulating_supply': 10000,
            'total_supply': 10000,
            'ath': 150.0,
            'ath_change_percentage': -33.3,
            'atl': 50.0,
            'last_updated': datetime.utcnow(),
            'volatility_score': 2500.0,
            'extracted_at': datetime.utcnow(),
        }
    ]
    
    inserted, updated, errors = loader.load_data(sample_data)
    print(f"✓ Load complete: {inserted} inserted, {updated} updated")
    
    if errors:
        print(f"  Errors: {errors}")
