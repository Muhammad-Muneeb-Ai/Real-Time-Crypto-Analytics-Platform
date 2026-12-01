"""
CryptoVision Pro - Data Transformation Module
Transforms and enriches cryptocurrency data with calculated metrics.
"""

import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class DataTransformer:
    """
    Data transformer for cryptocurrency market data.
    
    Features:
    - Volatility score calculation
    - Market metrics computation
    - Data validation and cleaning
    - Missing value handling
    """
    
    def __init__(self):
        """Initialize transformer."""
        self.extracted_at = datetime.utcnow()
    
    def calculate_volatility_score(
        self, 
        price_change_pct_24h: Optional[float], 
        high_24h: Optional[float] = None,
        low_24h: Optional[float] = None
    ) -> float:
        """
        Calculate percentage-based 24h volatility score.
        
        Formula: ((high_24h - low_24h) / low_24h) * 100
        Fallback: abs(price_change_percentage_24h)
        
        Args:
            price_change_pct_24h: 24-hour percentage price change
            high_24h: 24-hour high price
            low_24h: 24-hour low price
            
        Returns:
            Percentage volatility score
        """
        try:
            if high_24h is not None and low_24h is not None:
                high_val = float(high_24h)
                low_val = float(low_24h)
                if low_val > 0 and high_val >= low_val:
                    return ((high_val - low_val) / low_val) * 100.0
            if price_change_pct_24h is not None:
                return abs(float(price_change_pct_24h))
            return 0.0
        except (ValueError, TypeError):
            return 0.0
    
    def clean_numeric_value(
        self, 
        value: Any, 
        default: float = 0.0
    ) -> float:
        """
        Clean and validate numeric values.
        
        Args:
            value: Value to clean
            default: Default value if invalid
            
        Returns:
            Cleaned numeric value
        """
        if value is None:
            return default
        
        try:
            cleaned = float(value)
            if np.isnan(cleaned) or np.isinf(cleaned):
                return default
            return cleaned
        except (ValueError, TypeError):
            return default
    
    def transform_coin_data(
        self, 
        raw_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Transform raw API data to database format.
        
        Args:
            raw_data: Raw data from CoinGecko API
            
        Returns:
            Transformed data ready for database
        """
        transformed = []
        
        for coin in raw_data:
            try:
                # Extract and clean values
                current_price = self.clean_numeric_value(
                    coin.get('current_price')
                )
                market_cap = self.clean_numeric_value(
                    coin.get('market_cap')
                )
                total_volume = self.clean_numeric_value(
                    coin.get('total_volume')
                )
                price_change_24h = self.clean_numeric_value(
                    coin.get('price_change_24h')
                )
                price_change_pct = self.clean_numeric_value(
                    coin.get('price_change_percentage_24h')
                )
                circulating_supply = self.clean_numeric_value(
                    coin.get('circulating_supply')
                )
                total_supply = self.clean_numeric_value(
                    coin.get('total_supply')
                )
                ath = self.clean_numeric_value(
                    coin.get('ath')
                )
                ath_change_pct = self.clean_numeric_value(
                    coin.get('ath_change_percentage')
                )
                atl = self.clean_numeric_value(
                    coin.get('atl')
                )
                
                # Calculate percentage-based volatility score
                volatility_score = self.calculate_volatility_score(
                    price_change_pct,
                    coin.get('high_24h'),
                    coin.get('low_24h')
                )
                
                # Parse last_updated timestamp
                last_updated_str = coin.get('last_updated')
                if last_updated_str:
                    try:
                        last_updated = datetime.fromisoformat(
                            last_updated_str.replace('Z', '+00:00')
                        )
                    except ValueError:
                        last_updated = self.extracted_at
                else:
                    last_updated = self.extracted_at
                
                # Build transformed record
                record = {
                    'coin_id': str(coin.get('id', '')),
                    'symbol': str(coin.get('symbol', '')).upper(),
                    'name': str(coin.get('name', '')),
                    'current_price': current_price,
                    'market_cap': int(market_cap) if market_cap > 0 else None,
                    'total_volume': int(total_volume) if total_volume > 0 else None,
                    'price_change_24h': price_change_24h,
                    'price_change_percentage_24h': price_change_pct,
                    'market_cap_rank': coin.get('market_cap_rank'),
                    'circulating_supply': circulating_supply,
                    'total_supply': total_supply,
                    'ath': ath,
                    'ath_change_percentage': ath_change_pct,
                    'atl': atl,
                    'last_updated': last_updated,
                    'volatility_score': volatility_score,
                    'extracted_at': self.extracted_at,
                }
                
                transformed.append(record)
                
            except Exception as e:
                logger.error(f"Error transforming coin {coin.get('id')}: {e}")
                continue
        
        logger.info(f"Transformed {len(transformed)} records")
        return transformed
    
    def calculate_market_metrics(
        self, 
        data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calculate aggregate market metrics.
        
        Args:
            data: Transformed coin data
            
        Returns:
            Dictionary of market metrics
        """
        if not data:
            return {}
        
        df = pd.DataFrame(data)
        
        metrics = {
            'total_market_cap': df['market_cap'].sum(),
            'total_volume': df['total_volume'].sum(),
            'average_price': df['current_price'].mean(),
            'coins_count': len(df),
            'top_gainer': df.loc[df['price_change_percentage_24h'].idxmax()],
            'top_loser': df.loc[df['price_change_percentage_24h'].idxmin()],
            'most_volatile': df.loc[df['volatility_score'].idxmax()],
            'btc_dominance': 0.0,
        }
        
        # Calculate BTC dominance
        btc_data = df[df['coin_id'] == 'bitcoin']
        if not btc_data.empty and metrics['total_market_cap'] > 0:
            btc_market_cap = btc_data['market_cap'].iloc[0]
            metrics['btc_dominance'] = (
                btc_market_cap / metrics['total_market_cap'] * 100
            )
        
        return metrics
    
    def add_technical_indicators(
        self, 
        df: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Add technical indicators to price data.
        
        Args:
            df: DataFrame with price data
            
        Returns:
            DataFrame with added indicators
        """
        if df.empty or 'current_price' not in df.columns:
            return df
        
        df = df.copy()
        
        # Moving averages
        df['ma_7'] = df['current_price'].rolling(window=7, min_periods=1).mean()
        df['ma_30'] = df['current_price'].rolling(window=30, min_periods=1).mean()
        
        # Price momentum
        df['price_momentum'] = df['current_price'].pct_change(periods=7) * 100
        
        # Volatility (standard deviation)
        df['volatility_7d'] = df['current_price'].rolling(
            window=7, min_periods=1
        ).std()
        
        # Volume trend
        if 'total_volume' in df.columns:
            df['volume_ma_7'] = df['total_volume'].rolling(
                window=7, min_periods=1
            ).mean()
            df['volume_ratio'] = df['total_volume'] / df['volume_ma_7']
        
        return df
    
    def calculate_rsi(
        self, 
        prices: pd.Series, 
        period: int = 14
    ) -> pd.Series:
        """
        Calculate Relative Strength Index (RSI).
        
        Args:
            prices: Price series
            period: RSI period
            
        Returns:
            RSI values
        """
        if len(prices) < period:
            return pd.Series([50] * len(prices), index=prices.index)
        
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi.fillna(50)
    
    def validate_data(
        self, 
        data: List[Dict[str, Any]]
    ) -> tuple:
        """
        Validate transformed data.
        
        Args:
            data: Transformed data
            
        Returns:
            Tuple of (valid_data, invalid_count)
        """
        valid = []
        invalid = 0
        
        required_fields = ['coin_id', 'symbol', 'name']
        
        for record in data:
            # Check required fields
            if not all(record.get(field) for field in required_fields):
                invalid += 1
                continue
            
            # Check for reasonable values
            if record.get('current_price', 0) < 0:
                invalid += 1
                continue
            
            valid.append(record)
        
        if invalid > 0:
            logger.warning(f"Found {invalid} invalid records")
        
        return valid, invalid


# Global transformer instance
transformer = DataTransformer()


if __name__ == "__main__":
    # Test transformation with sample data
    sample_data = [
        {
            'id': 'bitcoin',
            'symbol': 'btc',
            'name': 'Bitcoin',
            'current_price': 45000.50,
            'market_cap': 850000000000,
            'total_volume': 25000000000,
            'price_change_24h': 500.25,
            'price_change_percentage_24h': 1.12,
            'market_cap_rank': 1,
            'circulating_supply': 19000000,
            'total_supply': 21000000,
            'ath': 69000,
            'ath_change_percentage': -34.8,
            'atl': 67.81,
            'last_updated': '2024-01-15T10:30:00Z'
        }
    ]
    
    transformed = transformer.transform_coin_data(sample_data)
    print(f"✓ Transformed {len(transformed)} records")
    
    if transformed:
        print(f"  Volatility score: {transformed[0]['volatility_score']:.2f}")
        
        metrics = transformer.calculate_market_metrics(transformed)
        print(f"  Total market cap: ${metrics.get('total_market_cap', 0):,.0f}")
