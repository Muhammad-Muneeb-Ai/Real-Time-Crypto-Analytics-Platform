"""
CryptoVision Pro - Data Extraction Module
Extracts cryptocurrency data from CoinGecko API with retry mechanism.
"""

import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import coingecko_config, etl_config, DATA_DIR

logger = logging.getLogger(__name__)


class CoinGeckoExtractor:
    """
    CoinGecko API data extractor with rate limiting and retry logic.
    
    Features:
    - Automatic retry with exponential backoff
    - Rate limit handling
    - JSON logging of extractions
    - Connection pooling
    """
    
    def __init__(self):
        """Initialize extractor with session configuration."""
        self.base_url = coingecko_config.base_url
        self.headers = coingecko_config.headers
        self.rate_limit_delay = coingecko_config.rate_limit_delay
        self.max_retries = etl_config.max_retries
        self.retry_delay = etl_config.retry_delay_seconds
        self.rate_limit_wait = etl_config.rate_limit_wait_seconds
        
        # Create session with retry strategy
        self.session = requests.Session()
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=10,
            pool_maxsize=20
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Ensure data directory exists
        self.logs_dir = DATA_DIR / "extraction_logs"
        self.logs_dir.mkdir(exist_ok=True)
    
    def _make_request(
        self, 
        endpoint: str, 
        params: Optional[Dict] = None
    ) -> Optional[Dict]:
        """
        Make API request with retry logic.
        
        Args:
            endpoint: API endpoint
            params: Query parameters
            
        Returns:
            JSON response or None on failure
        """
        url = f"{self.base_url}/{endpoint}"
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Requesting {url} (attempt {attempt + 1})")
                
                response = self.session.get(
                    url,
                    headers=self.headers,
                    params=params,
                    timeout=30
                )
                
                # Handle rate limiting
                if response.status_code == 429:
                    logger.warning(
                        f"Rate limited. Waiting {self.rate_limit_wait}s..."
                    )
                    time.sleep(self.rate_limit_wait)
                    continue
                
                response.raise_for_status()
                
                # Respect rate limits
                time.sleep(self.rate_limit_delay)
                
                return response.json()
                
            except requests.exceptions.RequestException as e:
                logger.error(f"Request failed (attempt {attempt + 1}): {e}")
                
                if attempt < self.max_retries - 1:
                    wait_time = self.retry_delay * (2 ** attempt)
                    logger.info(f"Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error("Max retries exceeded")
                    return None
        
        return None
    
    def get_coins_markets(
        self,
        vs_currency: str = "usd",
        per_page: int = 50,
        page: int = 1,
        sparkline: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Get cryptocurrency market data.
        
        Args:
            vs_currency: Currency to compare against
            per_page: Number of results per page
            page: Page number
            sparkline: Include sparkline data
            
        Returns:
            List of cryptocurrency market data
        """
        params = {
            "vs_currency": vs_currency,
            "order": "market_cap_desc",
            "per_page": per_page,
            "page": page,
            "sparkline": str(sparkline).lower(),
            "price_change_percentage": "24h"
        }
        
        data = self._make_request("coins/markets", params)
        return data if data else []
    
    def get_coin_history(
        self,
        coin_id: str,
        date: str,
        vs_currency: str = "usd"
    ) -> Optional[Dict]:
        """
        Get historical data for a coin on a specific date.
        
        Args:
            coin_id: Coin identifier
            date: Date in DD-MM-YYYY format
            vs_currency: Currency to compare against
            
        Returns:
            Historical data or None
        """
        endpoint = f"coins/{coin_id}/history"
        params = {
            "date": date,
            "localization": "false"
        }
        
        return self._make_request(endpoint, params)
    
    def get_coin_ohlc(
        self,
        coin_id: str,
        vs_currency: str = "usd",
        days: int = 7
    ) -> Optional[List[List[float]]]:
        """
        Get OHLC (Open, High, Low, Close) data.
        
        Args:
            coin_id: Coin identifier
            vs_currency: Currency to compare against
            days: Number of days of data
            
        Returns:
            OHLC data or None
        """
        endpoint = f"coins/{coin_id}/ohlc"
        params = {
            "vs_currency": vs_currency,
            "days": days
        }
        
        return self._make_request(endpoint, params)
    
    def get_global_data(self) -> Optional[Dict]:
        """
        Get global cryptocurrency market data.
        
        Returns:
            Global market data or None
        """
        return self._make_request("global")
    
    def get_top_coins(
        self, 
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get top cryptocurrencies by market cap.
        
        Args:
            limit: Number of coins to retrieve
            
        Returns:
            List of top coins
        """
        all_coins = []
        page = 1
        
        while len(all_coins) < limit:
            per_page = min(50, limit - len(all_coins))
            coins = self.get_coins_markets(
                per_page=per_page,
                page=page
            )
            
            if not coins:
                break
            
            all_coins.extend(coins)
            page += 1
            
            # Safety check to prevent infinite loops
            if page > 10:
                break
        
        return all_coins[:limit]
    
    def log_extraction(
        self, 
        data: List[Dict], 
        success: bool = True,
        error_message: Optional[str] = None
    ) -> Path:
        """
        Log extraction data to JSON file.
        
        Args:
            data: Extracted data
            success: Whether extraction was successful
            error_message: Error message if failed
            
        Returns:
            Path to log file
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        log_file = self.logs_dir / f"extraction_{timestamp}.json"
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "success": success,
            "records_count": len(data),
            "error_message": error_message,
            "data": data
        }
        
        with open(log_file, 'w') as f:
            json.dump(log_entry, f, indent=2, default=str)
        
        logger.info(f"Extraction logged to {log_file}")
        return log_file
    
    def extract_with_logging(
        self, 
        limit: int = 50
    ) -> Tuple[List[Dict[str, Any]], bool, Optional[str]]:
        """
        Extract data with comprehensive logging.
        
        Args:
            limit: Number of coins to extract
            
        Returns:
            Tuple of (data, success, error_message)
        """
        try:
            logger.info(f"Starting extraction of top {limit} coins...")
            data = self.get_top_coins(limit)
            
            if data:
                self.log_extraction(data, success=True)
                logger.info(f"Successfully extracted {len(data)} coins")
                return data, True, None
            else:
                error_msg = "No data received from API"
                self.log_extraction([], success=False, error_message=error_msg)
                logger.error(error_msg)
                return [], False, error_msg
                
        except Exception as e:
            error_msg = str(e)
            self.log_extraction([], success=False, error_message=error_msg)
            logger.exception("Extraction failed")
            return [], False, error_msg


# Global extractor instance
extractor = CoinGeckoExtractor()


if __name__ == "__main__":
    # Test extraction
    data, success, error = extractor.extract_with_logging(limit=10)
    
    if success:
        print(f"✓ Extracted {len(data)} coins successfully")
        print(f"  First coin: {data[0]['name']} (${data[0]['current_price']})")
    else:
        print(f"✗ Extraction failed: {error}")
