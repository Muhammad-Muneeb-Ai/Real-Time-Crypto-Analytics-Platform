"""
CryptoVision Pro - Utility Functions
Helper functions and utilities for the dashboard.
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


def format_currency(
    value: float, 
    prefix: str = "$", 
    decimals: int = 2
) -> str:
    """
    Format number as currency.
    
    Args:
        value: Numeric value
        prefix: Currency prefix
        decimals: Decimal places
        
    Returns:
        Formatted currency string
    """
    if value is None or np.isnan(value):
        return f"{prefix}0.00"
    
    # Handle large numbers
    if abs(value) >= 1e12:
        return f"{prefix}{value/1e12:.{decimals}f}T"
    elif abs(value) >= 1e9:
        return f"{prefix}{value/1e9:.{decimals}f}B"
    elif abs(value) >= 1e6:
        return f"{prefix}{value/1e6:.{decimals}f}M"
    elif abs(value) >= 1e3:
        return f"{prefix}{value/1e3:.{decimals}f}K"
    else:
        return f"{prefix}{value:,.{decimals}f}"


def format_percentage(value: float, include_sign: bool = True) -> str:
    """
    Format number as percentage.
    
    Args:
        value: Percentage value
        include_sign: Include + sign for positive values
        
    Returns:
        Formatted percentage string
    """
    if value is None or np.isnan(value):
        return "0.00%"
    
    sign = "+" if include_sign and value > 0 else ""
    return f"{sign}{value:.2f}%"


def format_number(value: float, compact: bool = True) -> str:
    """
    Format large numbers in compact form.
    
    Args:
        value: Numeric value
        compact: Use compact notation (K, M, B, T)
        
    Returns:
        Formatted number string
    """
    if value is None or np.isnan(value):
        return "0"
    
    if not compact:
        return f"{value:,.0f}"
    
    if abs(value) >= 1e12:
        return f"{value/1e12:.2f}T"
    elif abs(value) >= 1e9:
        return f"{value/1e9:.2f}B"
    elif abs(value) >= 1e6:
        return f"{value/1e6:.2f}M"
    elif abs(value) >= 1e3:
        return f"{value/1e3:.2f}K"
    else:
        return f"{value:,.0f}"


def get_color_for_change(
    value: float, 
    positive_color: str = "#00ff88",
    negative_color: str = "#ff3366",
    neutral_color: str = "#888888"
) -> str:
    """
    Get color based on value change.
    
    Args:
        value: Change value
        positive_color: Color for positive changes
        negative_color: Color for negative changes
        neutral_color: Color for neutral/no change
        
    Returns:
        Hex color code
    """
    if value is None or np.isnan(value):
        return neutral_color
    
    if value > 0:
        return positive_color
    elif value < 0:
        return negative_color
    else:
        return neutral_color


def get_change_arrow(value: float) -> str:
    """
    Get arrow indicator for value change.
    
    Args:
        value: Change value
        
    Returns:
        Arrow character
    """
    if value is None or np.isnan(value):
        return "→"
    
    if value > 0:
        return "▲"
    elif value < 0:
        return "▼"
    else:
        return "→"


def time_ago(dt: datetime) -> str:
    """
    Convert datetime to 'time ago' string.
    
    Args:
        dt: Datetime object
        
    Returns:
        Time ago string
    """
    if dt is None:
        return "Never"
    
    now = datetime.utcnow()
    diff = now - dt
    
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return f"{int(seconds)}s ago"
    elif seconds < 3600:
        return f"{int(seconds/60)}m ago"
    elif seconds < 86400:
        return f"{int(seconds/3600)}h ago"
    else:
        return f"{int(seconds/86400)}d ago"


def load_portfolio() -> Dict[str, Any]:
    """
    Load portfolio data from file.
    
    Returns:
        Portfolio dictionary
    """
    from config import DATA_DIR, portfolio_config
    
    portfolio_file = DATA_DIR / "portfolio.json"
    
    if portfolio_file.exists():
        with open(portfolio_file, 'r') as f:
            return json.load(f)
    
    # Return default portfolio
    return {
        'balance': portfolio_config.initial_balance,
        'holdings': {},
        'transactions': [],
        'created_at': datetime.utcnow().isoformat()
    }


def save_portfolio(portfolio: Dict[str, Any]) -> None:
    """
    Save portfolio data to file.
    
    Args:
        portfolio: Portfolio dictionary
    """
    from config import DATA_DIR
    
    portfolio_file = DATA_DIR / "portfolio.json"
    
    with open(portfolio_file, 'w') as f:
        json.dump(portfolio, f, indent=2, default=str)


def load_favorites() -> List[str]:
    """
    Load favorite coins list.
    
    Returns:
        List of favorite coin IDs
    """
    from config import DATA_DIR
    
    favorites_file = DATA_DIR / "favorites.json"
    
    if favorites_file.exists():
        with open(favorites_file, 'r') as f:
            return json.load(f)
    
    return []


def save_favorites(favorites: List[str]) -> None:
    """
    Save favorite coins list.
    
    Args:
        favorites: List of favorite coin IDs
    """
    from config import DATA_DIR
    
    favorites_file = DATA_DIR / "favorites.json"
    
    with open(favorites_file, 'w') as f:
        json.dump(favorites, f)


def load_alerts() -> List[Dict[str, Any]]:
    """
    Load price alerts.
    
    Returns:
        List of alert dictionaries
    """
    from config import DATA_DIR
    
    alerts_file = DATA_DIR / "alerts.json"
    
    if alerts_file.exists():
        with open(alerts_file, 'r') as f:
            return json.load(f)
    
    return []


def save_alerts(alerts: List[Dict[str, Any]]) -> None:
    """
    Save price alerts.
    
    Args:
        alerts: List of alert dictionaries
    """
    from config import DATA_DIR
    
    alerts_file = DATA_DIR / "alerts.json"
    
    with open(alerts_file, 'w') as f:
        json.dump(alerts, f, indent=2, default=str)


def calculate_portfolio_value(
    portfolio: Dict[str, Any],
    prices: Dict[str, float]
) -> Dict[str, Any]:
    """
    Calculate current portfolio value.
    
    Args:
        portfolio: Portfolio dictionary
        prices: Dictionary of coin prices
        
    Returns:
        Portfolio with calculated values
    """
    total_value = portfolio['balance']
    holdings_value = 0
    
    for coin_id, holding in portfolio['holdings'].items():
        if coin_id in prices:
            current_price = prices[coin_id]
            value = holding['quantity'] * current_price
            holding['current_value'] = value
            holding['current_price'] = current_price
            holding['profit_loss'] = (
                value - (holding['quantity'] * holding['avg_buy_price'])
            )
            holdings_value += value
    
    portfolio['total_value'] = total_value + holdings_value
    portfolio['holdings_value'] = holdings_value
    portfolio['profit_loss'] = (
        portfolio['total_value'] - portfolio_config.initial_balance
    )
    portfolio['profit_loss_percent'] = (
        (portfolio['profit_loss'] / portfolio_config.initial_balance) * 100
        if portfolio_config.initial_balance > 0 else 0
    )
    
    return portfolio


def generate_gradient_css(
    color1: str, 
    color2: str, 
    direction: str = "135deg"
) -> str:
    """
    Generate CSS gradient string.
    
    Args:
        color1: First color
        color2: Second color
        direction: Gradient direction
        
    Returns:
        CSS gradient string
    """
    return f"linear-gradient({direction}, {color1} 0%, {color2} 100%)"


def create_card_html(
    title: str,
    value: str,
    subtitle: Optional[str] = None,
    change: Optional[float] = None,
    icon: Optional[str] = None,
    glow_color: str = "#00ccff"
) -> str:
    """
    Create HTML for a KPI card.
    
    Args:
        title: Card title
        value: Main value
        subtitle: Optional subtitle
        change: Optional change percentage
        icon: Optional icon
        glow_color: Glow effect color
        
    Returns:
        HTML string
    """
    change_html = ""
    if change is not None:
        color = get_color_for_change(change)
        arrow = get_change_arrow(change)
        change_html = f'''
            <div style="color: {color}; font-size: 14px; margin-top: 5px;">
                {arrow} {format_percentage(abs(change))}
            </div>
        '''
    
    subtitle_html = f"""
        <div style="color: #888; font-size: 12px; margin-top: 5px;">
            {subtitle}
        </div>
    """ if subtitle else ""
    
    icon_html = f"""
        <div style="font-size: 24px; margin-bottom: 8px;">{icon}</div>
    """ if icon else ""
    
    return f"""
    <div style="
        background: rgba(20, 20, 31, 0.9);
        border: 1px solid {glow_color}40;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 0 20px {glow_color}20;
        transition: all 0.3s ease;
    " onmouseover="this.style.boxShadow='0 0 30px {glow_color}40'" 
       onmouseout="this.style.boxShadow='0 0 20px {glow_color}20'">
        {icon_html}
        <div style="color: #888; font-size: 12px; text-transform: uppercase; letter-spacing: 1px;">
            {title}
        </div>
        <div style="color: #fff; font-size: 28px; font-weight: bold; margin-top: 8px;">
            {value}
        </div>
        {change_html}
        {subtitle_html}
    </div>
    """


# Initialize portfolio config
from config import portfolio_config


if __name__ == "__main__":
    # Test utilities
    print("Testing utility functions...")
    
    print(f"Format currency: {format_currency(1234567890.50)}")
    print(f"Format percentage: {format_percentage(5.67)}")
    print(f"Format number: {format_number(9876543210)}")
    print(f"Time ago: {time_ago(datetime.utcnow() - timedelta(minutes=5))}")
    print(f"Change color: {get_color_for_change(5.5)}")
    print(f"Change arrow: {get_change_arrow(-2.3)}")
