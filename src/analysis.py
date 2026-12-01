"""
CryptoVision Pro - Technical Analysis Module
Advanced analytics and technical indicators for cryptocurrency data.
"""

import logging
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta

import pandas as pd
import numpy as np

from sqlalchemy import func
from database import db_manager, CryptoMarket
from transform import transformer

logger = logging.getLogger(__name__)


class TechnicalAnalyzer:
    """
    Technical analysis tools for cryptocurrency data.
    
    Features:
    - Moving averages (SMA, EMA)
    - RSI calculation
    - MACD indicator
    - Bollinger Bands
    - Support/Resistance levels
    """
    
    def __init__(self):
        """Initialize analyzer."""
        pass
    
    def calculate_sma(
        self, 
        data: pd.Series, 
        window: int
    ) -> pd.Series:
        """
        Calculate Simple Moving Average.
        
        Args:
            data: Price data series
            window: SMA window
            
        Returns:
            SMA series
        """
        return data.rolling(window=window, min_periods=1).mean()
    
    def calculate_ema(
        self, 
        data: pd.Series, 
        span: int
    ) -> pd.Series:
        """
        Calculate Exponential Moving Average.
        
        Args:
            data: Price data series
            span: EMA span
            
        Returns:
            EMA series
        """
        return data.ewm(span=span, adjust=False).mean()
    
    def calculate_rsi(
        self, 
        data: pd.Series, 
        period: int = 14
    ) -> pd.Series:
        """
        Calculate Relative Strength Index.
        
        Args:
            data: Price data series
            period: RSI period
            
        Returns:
            RSI series (0-100)
        """
        return transformer.calculate_rsi(data, period)
    
    def calculate_macd(
        self, 
        data: pd.Series,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Calculate MACD indicator.
        
        Args:
            data: Price data series
            fast: Fast EMA period
            slow: Slow EMA period
            signal: Signal line period
            
        Returns:
            Tuple of (MACD line, Signal line, Histogram)
        """
        ema_fast = self.calculate_ema(data, fast)
        ema_slow = self.calculate_ema(data, slow)
        
        macd_line = ema_fast - ema_slow
        signal_line = self.calculate_ema(macd_line, signal)
        histogram = macd_line - signal_line
        
        return macd_line, signal_line, histogram
    
    def calculate_bollinger_bands(
        self, 
        data: pd.Series,
        window: int = 20,
        num_std: float = 2.0
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Calculate Bollinger Bands.
        
        Args:
            data: Price data series
            window: Moving average window
            num_std: Number of standard deviations
            
        Returns:
            Tuple of (Upper band, Middle band, Lower band)
        """
        middle = self.calculate_sma(data, window)
        std = data.rolling(window=window, min_periods=1).std()
        
        upper = middle + (std * num_std)
        lower = middle - (std * num_std)
        
        return upper, middle, lower
    
    def calculate_support_resistance(
        self, 
        df: pd.DataFrame,
        window: int = 10
    ) -> Dict[str, float]:
        """
        Calculate support and resistance levels.
        
        Args:
            df: DataFrame with price data
            window: Lookback window
            
        Returns:
            Dictionary with support/resistance levels
        """
        if len(df) < window:
            return {'support': 0, 'resistance': 0}
        
        recent = df.tail(window)
        
        resistance = recent['current_price'].max()
        support = recent['current_price'].min()
        
        return {
            'support': support,
            'resistance': resistance,
            'range': resistance - support,
            'midpoint': (resistance + support) / 2
        }
    
    def analyze_coin(
        self, 
        coin_id: str, 
        days: int = 30
    ) -> Dict:
        """
        Perform comprehensive technical analysis on a coin.
        
        Args:
            coin_id: Coin identifier
            days: Days of historical data
            
        Returns:
            Analysis results dictionary
        """
        # Get historical data
        df = db_manager.get_historical_data(coin_id, days)
        
        if df.empty or len(df) < 2:
            return {'error': 'Insufficient data'}
        
        prices = df['current_price']
        
        analysis = {
            'coin_id': coin_id,
            'data_points': len(df),
            'current_price': prices.iloc[-1],
            'price_change_24h': 0,
            'indicators': {}
        }
        
        # Calculate indicators
        # Moving averages
        analysis['indicators']['sma_7'] = self.calculate_sma(prices, 7).iloc[-1]
        analysis['indicators']['sma_30'] = self.calculate_sma(prices, 30).iloc[-1]
        analysis['indicators']['ema_12'] = self.calculate_ema(prices, 12).iloc[-1]
        
        # RSI
        analysis['indicators']['rsi'] = self.calculate_rsi(prices).iloc[-1]
        
        # MACD
        macd, signal, hist = self.calculate_macd(prices)
        analysis['indicators']['macd'] = macd.iloc[-1]
        analysis['indicators']['macd_signal'] = signal.iloc[-1]
        analysis['indicators']['macd_histogram'] = hist.iloc[-1]
        
        # Bollinger Bands
        upper, middle, lower = self.calculate_bollinger_bands(prices)
        analysis['indicators']['bb_upper'] = upper.iloc[-1]
        analysis['indicators']['bb_middle'] = middle.iloc[-1]
        analysis['indicators']['bb_lower'] = lower.iloc[-1]
        
        # Support/Resistance
        sr = self.calculate_support_resistance(df)
        analysis['support_resistance'] = sr
        
        # Trend analysis
        if prices.iloc[-1] > analysis['indicators']['sma_7']:
            analysis['trend'] = 'bullish'
        elif prices.iloc[-1] < analysis['indicators']['sma_7']:
            analysis['trend'] = 'bearish'
        else:
            analysis['trend'] = 'neutral'
        
        # RSI interpretation
        rsi = analysis['indicators']['rsi']
        if rsi > 70:
            analysis['rsi_signal'] = 'overbought'
        elif rsi < 30:
            analysis['rsi_signal'] = 'oversold'
        else:
            analysis['rsi_signal'] = 'neutral'
        
        return analysis


class MarketAnalyzer:
    """
    Market-wide analysis and metrics.
    """
    
    def __init__(self):
        """Initialize market analyzer."""
        self.tech_analyzer = TechnicalAnalyzer()
    
    def get_market_summary(self) -> Dict:
        """
        Get comprehensive market summary.
        
        Returns:
            Market summary dictionary
        """
        df = db_manager.get_latest_data(limit=50)
        
        if df.empty:
            return {'error': 'No data available'}
        
        summary = {
            'total_market_cap': df['market_cap'].sum(),
            'total_volume': df['total_volume'].sum(),
            'average_price': df['current_price'].mean(),
            'coins_tracked': len(df),
            'btc_dominance': 0.0
        }
        
        # BTC dominance
        btc = df[df['coin_id'] == 'bitcoin']
        if not btc.empty:
            summary['btc_dominance'] = (
                btc['market_cap'].iloc[0] / summary['total_market_cap'] * 100
            )
        
        # Top performers
        summary['top_gainer'] = df.loc[
            df['price_change_percentage_24h'].idxmax()
        ]
        summary['top_loser'] = df.loc[
            df['price_change_percentage_24h'].idxmin()
        ]
        summary['most_volatile'] = df.loc[
            df['volatility_score'].idxmax()
        ]
        
        # Market sentiment
        positive_changes = (df['price_change_percentage_24h'] > 0).sum()
        summary['market_sentiment'] = {
            'positive': int(positive_changes),
            'negative': int(len(df) - positive_changes),
            'ratio': positive_changes / len(df) if len(df) > 0 else 0
        }
        
        return summary
    
    def get_volatility_ranking(
        self, 
        limit: int = 20
    ) -> pd.DataFrame:
        """
        Get coins ranked by volatility.
        
        Args:
            limit: Number of coins to return
            
        Returns:
            DataFrame with volatility rankings
        """
        df = db_manager.get_latest_data(limit=limit)
        
        if df.empty:
            return pd.DataFrame()
        
        return df.nlargest(limit, 'volatility_score')[
            ['coin_id', 'symbol', 'name', 'volatility_score', 
             'price_change_percentage_24h', 'current_price']
        ]
    
    def get_volume_analysis(self) -> pd.DataFrame:
        """
        Analyze volume patterns.
        
        Returns:
            DataFrame with volume analysis
        """
        df = db_manager.get_latest_data(limit=50)
        
        if df.empty:
            return pd.DataFrame()
        
        df['volume_to_mcap_ratio'] = df['total_volume'] / df['market_cap']
        df['price_volume_trend'] = (
            df['price_change_percentage_24h'] * 
            df['volume_to_mcap_ratio']
        )
        
        return df.nlargest(20, 'total_volume')[
            ['symbol', 'name', 'total_volume', 'volume_to_mcap_ratio',
             'price_volume_trend', 'current_price']
        ]
    
    def get_correlation_matrix(
        self, 
        top_n: int = 15
    ) -> pd.DataFrame:
        """
        Calculate price correlation matrix for top coins.
        
        Args:
            top_n: Number of top coins to analyze
            
        Returns:
            Correlation matrix DataFrame
        """
        # Get top coins
        latest = db_manager.get_latest_data(limit=top_n)
        
        if latest.empty:
            return pd.DataFrame()
        
        coin_ids = latest['coin_id'].tolist()
        
        # Get historical data for each coin
        price_data = {}
        for coin_id in coin_ids:
            hist = db_manager.get_historical_data(coin_id, days=30)
            if not hist.empty:
                price_data[coin_id] = hist.set_index('extracted_at')['current_price']
        
        if not price_data:
            return pd.DataFrame()
        
        # Create price DataFrame
        prices_df = pd.DataFrame(price_data)
        
        # Calculate correlation
        return prices_df.corr()
    
    def detect_anomalies(
        self, 
        threshold: float = 3.0
    ) -> pd.DataFrame:
        """
        Detect anomalous price movements.
        
        Args:
            threshold: Z-score threshold for anomaly detection
            
        Returns:
            DataFrame with detected anomalies
        """
        df = db_manager.get_latest_data(limit=50)
        
        if df.empty:
            return pd.DataFrame()
        
        # Calculate z-scores
        df['price_change_zscore'] = np.abs(
            (df['price_change_percentage_24h'] - 
             df['price_change_percentage_24h'].mean()) /
            df['price_change_percentage_24h'].std()
        )
        
        df['volume_zscore'] = np.abs(
            (df['total_volume'] - df['total_volume'].mean()) /
            df['total_volume'].std()
        )
        
        # Filter anomalies
        anomalies = df[
            (df['price_change_zscore'] > threshold) |
            (df['volume_zscore'] > threshold)
        ].copy()
        
        anomalies['anomaly_type'] = ''
        anomalies.loc[
            anomalies['price_change_zscore'] > threshold, 'anomaly_type'
        ] += 'price '
        anomalies.loc[
            anomalies['volume_zscore'] > threshold, 'anomaly_type'
        ] += 'volume'
        
        return anomalies[[
            'symbol', 'name', 'price_change_percentage_24h',
            'price_change_zscore', 'volume_zscore', 'anomaly_type'
        ]]

    def get_sql_market_analytics(self) -> Dict[str, Any]:
        """
        Execute SQL aggregation queries (GROUP BY, ORDER BY, SUM, AVG)
        against the latest extracted_at snapshot in crypto_market.

        Returns:
            Dictionary with top_5_gainers, top_5_market_cap,
            average_market_cap, total_market_value, and volatility_ranking.
        """
        with db_manager.get_session() as session:
            latest_ts = session.query(func.max(CryptoMarket.extracted_at)).scalar()
            if not latest_ts:
                return {
                    'top_5_gainers': [],
                    'top_5_market_cap': [],
                    'average_market_cap': 0.0,
                    'total_market_value': 0.0,
                    'volatility_ranking': [],
                }

            agg_row = (
                session.query(
                    func.avg(CryptoMarket.market_cap).label('avg_market_cap'),
                    func.sum(CryptoMarket.market_cap).label('total_market_cap'),
                )
                .filter(CryptoMarket.extracted_at == latest_ts)
                .group_by(CryptoMarket.extracted_at)
                .first()
            )

            top_gainers = (
                session.query(
                    CryptoMarket.coin_id,
                    CryptoMarket.symbol,
                    CryptoMarket.name,
                    CryptoMarket.current_price,
                    CryptoMarket.price_change_percentage_24h,
                )
                .filter(CryptoMarket.extracted_at == latest_ts)
                .order_by(CryptoMarket.price_change_percentage_24h.desc())
                .limit(5)
                .all()
            )

            top_mcap = (
                session.query(
                    CryptoMarket.coin_id,
                    CryptoMarket.symbol,
                    CryptoMarket.name,
                    CryptoMarket.market_cap,
                    CryptoMarket.market_cap_rank,
                )
                .filter(CryptoMarket.extracted_at == latest_ts)
                .order_by(CryptoMarket.market_cap.desc())
                .limit(5)
                .all()
            )

            volatility_rank = (
                session.query(
                    CryptoMarket.coin_id,
                    CryptoMarket.symbol,
                    CryptoMarket.name,
                    CryptoMarket.volatility_score,
                )
                .filter(CryptoMarket.extracted_at == latest_ts)
                .order_by(CryptoMarket.volatility_score.desc())
                .limit(10)
                .all()
            )

            return {
                'top_5_gainers': [dict(r._mapping) for r in top_gainers],
                'top_5_market_cap': [dict(r._mapping) for r in top_mcap],
                'average_market_cap': float(agg_row.avg_market_cap or 0.0) if agg_row else 0.0,
                'total_market_value': float(agg_row.total_market_cap or 0.0) if agg_row else 0.0,
                'volatility_ranking': [dict(r._mapping) for r in volatility_rank],
            }


# Global analyzer instances
tech_analyzer = TechnicalAnalyzer()
market_analyzer = MarketAnalyzer()


if __name__ == "__main__":
    # Test analysis
    print("Testing market analysis...")
    
    summary = market_analyzer.get_market_summary()
    print(f"\nMarket Summary:")
    print(f"  Total Market Cap: ${summary.get('total_market_cap', 0):,.0f}")
    print(f"  BTC Dominance: {summary.get('btc_dominance', 0):.2f}%")
    
    volatility = market_analyzer.get_volatility_ranking(5)
    if not volatility.empty:
        print(f"\nTop 5 Most Volatile:")
        for _, row in volatility.iterrows():
            print(f"  {row['symbol']}: {row['volatility_score']:.2f}")
