"""
CryptoVision Pro - Database Module
PostgreSQL connection management with SQLAlchemy and connection pooling.
"""

import logging
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple

import pandas as pd
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, 
    BigInteger, DateTime, Index, text, event
)
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from config import db_config, logging_config

# Setup logging
logging.basicConfig(
    level=getattr(logging, logging_config.level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(logging_config.etl_log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

Base = declarative_base()


class CryptoMarket(Base):
    """Crypto market data model."""
    
    __tablename__ = 'crypto_market'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    coin_id = Column(String(100), nullable=False, index=True)
    symbol = Column(String(20), nullable=False)
    name = Column(String(100), nullable=False)
    current_price = Column(Float, nullable=True)
    market_cap = Column(BigInteger, nullable=True)
    total_volume = Column(BigInteger, nullable=True)
    price_change_24h = Column(Float, nullable=True)
    price_change_percentage_24h = Column(Float, nullable=True)
    market_cap_rank = Column(Integer, nullable=True)
    circulating_supply = Column(Float, nullable=True)
    total_supply = Column(Float, nullable=True)
    ath = Column(Float, nullable=True)  # All-time high
    ath_change_percentage = Column(Float, nullable=True)
    atl = Column(Float, nullable=True)  # All-time low
    last_updated = Column(DateTime, nullable=True)
    volatility_score = Column(Float, nullable=True)
    extracted_at = Column(DateTime, nullable=False, index=True)
    
    __table_args__ = (
        Index('idx_coin_extracted', 'coin_id', 'extracted_at'),
        Index('idx_market_cap_rank', 'market_cap_rank'),
    )


class PriceAlert(Base):
    """Price alert model."""
    
    __tablename__ = 'price_alerts'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    coin_id = Column(String(100), nullable=False, index=True)
    target_price = Column(Float, nullable=False)
    condition = Column(String(10), nullable=False)  # 'above' or 'below'
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    triggered_at = Column(DateTime, nullable=True)


class Portfolio(Base):
    """Portfolio holdings model."""
    
    __tablename__ = 'portfolio'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    coin_id = Column(String(100), nullable=False, index=True)
    symbol = Column(String(20), nullable=False)
    quantity = Column(Float, nullable=False)
    avg_buy_price = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class FavoriteCoin(Base):
    """User favorite coins model."""
    
    __tablename__ = 'favorite_coins'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    coin_id = Column(String(100), nullable=False, unique=True)
    symbol = Column(String(20), nullable=False)
    name = Column(String(100), nullable=False)
    added_at = Column(DateTime, default=datetime.utcnow)


class DatabaseManager:
    """
    Database manager with connection pooling and session management.
    
    Features:
    - Connection pooling with configurable size
    - Automatic reconnection on failure
    - Context manager for safe sessions
    - Comprehensive logging
    """
    
    _instance = None
    
    def __new__(cls):
        """Singleton pattern for database manager."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize database connection."""
        if self._initialized:
            return
            
        self.engine = None
        self.SessionLocal = None
        self._connect()
        self._initialized = True
    
    def _connect(self) -> None:
        """Create database engine with connection pooling."""
        try:
            if db_config.is_sqlite:
                self.engine = create_engine(
                    db_config.connection_string,
                    connect_args={"check_same_thread": False, "timeout": 30},
                    echo=False
                )
            else:
                self.engine = create_engine(
                    db_config.connection_string,
                    poolclass=QueuePool,
                    pool_size=db_config.pool_size,
                    max_overflow=db_config.max_overflow,
                    pool_pre_ping=True,  # Verify connections before use
                    pool_recycle=3600,   # Recycle connections after 1 hour
                    echo=False
                )
            
            # Add event listeners for connection monitoring
            event.listen(self.engine, 'connect', self._on_connect)
            event.listen(self.engine, 'checkout', self._on_checkout)
            
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            logger.info(
                f"Database connection established ({'SQLite' if db_config.is_sqlite else 'PostgreSQL'})."
            )
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    @staticmethod
    def _on_connect(dbapi_conn, connection_record):
        """Callback for new connections."""
        if db_config.is_sqlite:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA synchronous=NORMAL;")
            cursor.close()
        logger.debug("New database connection established")
    
    @staticmethod
    def _on_checkout(dbapi_conn, connection_record, connection_proxy):
        """Callback for connection checkout."""
        logger.debug("Database connection checked out from pool")
    
    @contextmanager
    def get_session(self) -> Session:
        """
        Context manager for database sessions.
        
        Yields:
            Session: SQLAlchemy session
            
        Example:
            with db_manager.get_session() as session:
                result = session.query(CryptoMarket).all()
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Session rollback due to error: {e}")
            raise
        finally:
            session.close()
    
    def create_tables(self) -> None:
        """Create all database tables."""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("All database tables created successfully")
        except SQLAlchemyError as e:
            logger.error(f"Failed to create tables: {e}")
            raise
    
    def drop_tables(self) -> None:
        """Drop all database tables (use with caution)."""
        try:
            Base.metadata.drop_all(bind=self.engine)
            logger.warning("All database tables dropped")
        except SQLAlchemyError as e:
            logger.error(f"Failed to drop tables: {e}")
            raise
    
    def test_connection(self) -> bool:
        """Test database connectivity."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database connection test successful")
            return True
        except SQLAlchemyError as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    
    def upsert_crypto_data(
        self, 
        data: List[Dict[str, Any]]
    ) -> Tuple[int, int]:
        """
        Upsert cryptocurrency data with conflict resolution.
        
        Args:
            data: List of cryptocurrency data dictionaries
            
        Returns:
            Tuple of (inserted_count, updated_count)
        """
        inserted = 0
        updated = 0
        
        with self.get_session() as session:
            for item in data:
                try:
                    # Check if record exists
                    existing = session.query(CryptoMarket).filter(
                        CryptoMarket.coin_id == item['coin_id'],
                        CryptoMarket.extracted_at == item['extracted_at']
                    ).first()
                    
                    if existing:
                        # Update existing record
                        for key, value in item.items():
                            setattr(existing, key, value)
                        updated += 1
                    else:
                        # Insert new record
                        new_record = CryptoMarket(**item)
                        session.add(new_record)
                        inserted += 1
                        
                except Exception as e:
                    logger.error(
                        f"Error upserting record for {item.get('coin_id')}: {e}"
                    )
                    continue
            
            logger.info(
                f"Upsert complete: {inserted} inserted, {updated} updated"
            )
            return inserted, updated
    
    def get_latest_data(
        self, 
        limit: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Get latest cryptocurrency data.
        
        Args:
            limit: Maximum number of records to return
            
        Returns:
            DataFrame with latest crypto data
        """
        with self.get_session() as session:
            # Get the latest extraction timestamp
            latest_time = session.query(
                CryptoMarket.extracted_at
            ).order_by(
                CryptoMarket.extracted_at.desc()
            ).first()
            
            if not latest_time:
                return pd.DataFrame()
            
            # Get all records from latest extraction
            query = session.query(CryptoMarket).filter(
                CryptoMarket.extracted_at == latest_time[0]
            ).order_by(
                CryptoMarket.market_cap_rank.asc()
            )
            
            if limit:
                query = query.limit(limit)
            
            results = query.all()
            
            # Convert to DataFrame
            data = []
            for r in results:
                data.append({
                    'id': r.id,
                    'coin_id': r.coin_id,
                    'symbol': r.symbol,
                    'name': r.name,
                    'current_price': r.current_price,
                    'market_cap': r.market_cap,
                    'total_volume': r.total_volume,
                    'price_change_24h': r.price_change_24h,
                    'price_change_percentage_24h': r.price_change_percentage_24h,
                    'market_cap_rank': r.market_cap_rank,
                    'circulating_supply': r.circulating_supply,
                    'total_supply': r.total_supply,
                    'ath': r.ath,
                    'ath_change_percentage': r.ath_change_percentage,
                    'atl': r.atl,
                    'last_updated': r.last_updated,
                    'volatility_score': r.volatility_score,
                    'extracted_at': r.extracted_at,
                })
            
            return pd.DataFrame(data)
    
    def get_historical_data(
        self,
        coin_id: str,
        days: int = 7
    ) -> pd.DataFrame:
        """
        Get historical data for a specific coin.
        
        Args:
            coin_id: Coin identifier
            days: Number of days of history
            
        Returns:
            DataFrame with historical data
        """
        with self.get_session() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            results = session.query(CryptoMarket).filter(
                CryptoMarket.coin_id == coin_id,
                CryptoMarket.extracted_at >= cutoff_date
            ).order_by(
                CryptoMarket.extracted_at.asc()
            ).all()
            
            data = []
            for r in results:
                data.append({
                    'extracted_at': r.extracted_at,
                    'current_price': r.current_price,
                    'market_cap': r.market_cap,
                    'total_volume': r.total_volume,
                    'price_change_24h': r.price_change_24h,
                    'price_change_percentage_24h': r.price_change_percentage_24h,
                })
            
            return pd.DataFrame(data)
    
    def cleanup_old_data(self, days: int = 30) -> int:
        """
        Remove data older than specified days.
        
        Args:
            days: Number of days to retain
            
        Returns:
            Number of records deleted
        """
        with self.get_session() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            result = session.query(CryptoMarket).filter(
                CryptoMarket.extracted_at < cutoff_date
            ).delete(synchronize_session=False)
            
            logger.info(f"Cleaned up {result} old records")
            return result


# Global database manager instance
db_manager = DatabaseManager()


if __name__ == "__main__":
    # Test database connection and create tables
    if db_manager.test_connection():
        db_manager.create_tables()
        print("Database setup complete!")
    else:
        print("Database connection failed!")
