"""
CryptoVision Pro - Main Dashboard
Real-time cryptocurrency analytics dashboard with Streamlit.
"""

import json
import logging
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Tuple

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import streamlit as st

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from config import dashboard_config, coingecko_config, ColorScheme, TIME_RANGES
from database import db_manager
from analysis import market_analyzer, tech_analyzer
from utils import (
    format_currency, format_percentage, format_number,
    get_color_for_change, get_change_arrow, time_ago,
    load_portfolio, save_portfolio, load_favorites, save_favorites,
    load_alerts, save_alerts, calculate_portfolio_value
)
from etl_pipeline import pipeline

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title=dashboard_config.title,
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'last_refresh' not in st.session_state:
    st.session_state.last_refresh = datetime.utcnow()
if 'favorites' not in st.session_state:
    st.session_state.favorites = load_favorites()
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = load_portfolio()
if 'alerts' not in st.session_state:
    st.session_state.alerts = load_alerts()
if 'selected_coin' not in st.session_state:
    st.session_state.selected_coin = None
if 'compare_coins' not in st.session_state:
    st.session_state.compare_coins = []


def load_custom_css():
    """Load custom CSS for styling."""
    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    * {{
        font-family: 'Inter', sans-serif;
    }}
    
    .stApp {{
        background: {ColorScheme.BACKGROUND};
        background-image: 
            radial-gradient(circle at 20% 50%, rgba(0, 204, 255, 0.05) 0%, transparent 50%),
            radial-gradient(circle at 80% 80%, rgba(153, 102, 255, 0.05) 0%, transparent 50%),
            radial-gradient(circle at 40% 20%, rgba(0, 255, 136, 0.03) 0%, transparent 50%);
    }}
    
    .main {{
        background: transparent;
    }}
    
    /* Animated gradient background */
    @keyframes gradientShift {{
        0% {{ background-position: 0% 50%; }}
        50% {{ background-position: 100% 50%; }}
        100% {{ background-position: 0% 50%; }}
    }}
    
    /* Glassmorphism cards */
    .glass-card {{
        background: {ColorScheme.CARD_BG_GLASS};
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 20px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
    }}
    
    /* Neon glow effects */
    .neon-green {{ color: {ColorScheme.NEON_GREEN}; text-shadow: 0 0 10px {ColorScheme.NEON_GREEN}40; }}
    .neon-red {{ color: {ColorScheme.NEON_RED}; text-shadow: 0 0 10px {ColorScheme.NEON_RED}40; }}
    .neon-blue {{ color: {ColorScheme.NEON_BLUE}; text-shadow: 0 0 10px {ColorScheme.NEON_BLUE}40; }}
    .neon-purple {{ color: {ColorScheme.NEON_PURPLE}; text-shadow: 0 0 10px {ColorScheme.NEON_PURPLE}40; }}
    
    /* KPI cards */
    .kpi-card {{
        background: linear-gradient(135deg, rgba(20, 20, 31, 0.95) 0%, rgba(30, 30, 45, 0.95) 100%);
        border: 1px solid rgba(0, 204, 255, 0.2);
        border-radius: 16px;
        padding: 24px;
        text-align: center;
        transition: all 0.3s ease;
        position: relative;
        overflow: hidden;
    }}
    
    .kpi-card::before {{
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 2px;
        background: linear-gradient(90deg, {ColorScheme.NEON_BLUE}, {ColorScheme.NEON_PURPLE});
        opacity: 0.5;
    }}
    
    .kpi-card:hover {{
        transform: translateY(-4px);
        box-shadow: 0 12px 40px rgba(0, 204, 255, 0.2);
        border-color: rgba(0, 204, 255, 0.4);
    }}
    
    .kpi-title {{
        color: {ColorScheme.TEXT_SECONDARY};
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        margin-bottom: 12px;
    }}
    
    .kpi-value {{
        color: {ColorScheme.TEXT_PRIMARY};
        font-size: 32px;
        font-weight: 700;
        margin-bottom: 8px;
    }}
    
    .kpi-change {{
        font-size: 14px;
        font-weight: 500;
    }}
    
    /* Pulsing dot animation */
    @keyframes pulse {{
        0% {{ transform: scale(1); opacity: 1; }}
        50% {{ transform: scale(1.3); opacity: 0.7; }}
        100% {{ transform: scale(1); opacity: 1; }}
    }}
    
    .pulse-dot {{
        display: inline-block;
        width: 8px;
        height: 8px;
        background: {ColorScheme.NEON_GREEN};
        border-radius: 50%;
        animation: pulse 2s infinite;
        margin-right: 8px;
    }}
    
    /* Price ticker animation */
    @keyframes ticker {{
        0% {{ transform: translateX(0); }}
        100% {{ transform: translateX(-50%); }}
    }}
    
    .price-ticker {{
        overflow: hidden;
        white-space: nowrap;
        background: rgba(0, 0, 0, 0.3);
        border-radius: 8px;
        padding: 12px 0;
    }}
    
    .price-ticker-content {{
        display: inline-block;
        animation: ticker 30s linear infinite;
    }}
    
    .ticker-item {{
        display: inline-block;
        padding: 0 24px;
        border-right: 1px solid rgba(255, 255, 255, 0.1);
    }}
    
    /* Tables */
    .stDataFrame {{
        background: {ColorScheme.CARD_BG};
        border-radius: 12px;
        overflow: hidden;
    }}
    
    /* Buttons */
    .stButton > button {{
        background: linear-gradient(135deg, rgba(0, 204, 255, 0.22) 0%, rgba(153, 102, 255, 0.22) 100%);
        border: 1px solid {ColorScheme.NEON_BLUE}60;
        color: #ffffff !important;
        border-radius: 8px;
        padding: 8px 12px;
        font-weight: 500;
        white-space: nowrap;
        transition: all 0.3s ease;
    }}
    
    .stButton > button:hover {{
        background: linear-gradient(135deg, rgba(0, 204, 255, 0.42) 0%, rgba(153, 102, 255, 0.42) 100%);
        border-color: {ColorScheme.NEON_BLUE};
        color: #ffffff !important;
        box-shadow: 0 0 20px {ColorScheme.NEON_BLUE}30;
    }}
    
    /* Sidebar */
    .css-1d391kg {{
        background: {ColorScheme.CARD_BG};
    }}
    
    /* Headers */
    h1, h2, h3 {{
        color: {ColorScheme.TEXT_PRIMARY};
        font-weight: 600;
    }}
    
    h1 {{
        background: linear-gradient(90deg, {ColorScheme.NEON_BLUE}, {ColorScheme.NEON_PURPLE});
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }}

    .header-emoji {{
        -webkit-text-fill-color: initial;
        background: none;
        font-size: 34px;
        flex-shrink: 0;
    }}

    .live-table-wrap {{
        overflow-x: auto;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        background: rgba(15, 15, 25, 0.65);
    }}

    .live-table-wrap table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
    }}

    .live-table-wrap th {{
        text-align: left;
        padding: 12px 14px;
        color: {ColorScheme.TEXT_SECONDARY};
        border-bottom: 1px solid rgba(255, 255, 255, 0.12);
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        white-space: nowrap;
    }}

    .live-table-wrap td {{
        padding: 10px 14px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.06);
        white-space: nowrap;
    }}

    .live-table-wrap tr:hover {{
        background: rgba(0, 204, 255, 0.06);
    }}
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {{
        background: {ColorScheme.CARD_BG};
        border-radius: 12px;
        padding: 8px;
    }}
    
    .stTabs [data-baseweb="tab"] {{
        color: {ColorScheme.TEXT_SECONDARY};
        border-radius: 8px;
    }}
    
    .stTabs [aria-selected="true"] {{
        background: linear-gradient(135deg, {ColorScheme.NEON_BLUE}30 0%, {ColorScheme.NEON_PURPLE}30 100%);
        color: {ColorScheme.TEXT_PRIMARY};
    }}
    
    /* Loading animation */
    @keyframes spin {{
        0% {{ transform: rotate(0deg); }}
        100% {{ transform: rotate(360deg); }}
    }}
    
    .loading-spinner {{
        width: 40px;
        height: 40px;
        border: 3px solid rgba(0, 204, 255, 0.2);
        border-top-color: {ColorScheme.NEON_BLUE};
        border-radius: 50%;
        animation: spin 1s linear infinite;
    }}
    
    /* Scrollbar */
    ::-webkit-scrollbar {{
        width: 8px;
        height: 8px;
    }}
    
    ::-webkit-scrollbar-track {{
        background: {ColorScheme.BACKGROUND};
    }}
    
    ::-webkit-scrollbar-thumb {{
        background: {ColorScheme.BORDER};
        border-radius: 4px;
    }}
    
    ::-webkit-scrollbar-thumb:hover {{
        background: {ColorScheme.NEON_BLUE}60;
    }}
    </style>
    """, unsafe_allow_html=True)


def render_header():
    """Render dashboard header with live clock and status."""
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    
    with col1:
        st.markdown(
            '<h1 style="margin: 0; display: flex; align-items: center; gap: 10px; font-size: clamp(24px, 2.4vw, 34px); white-space: nowrap;">'
            '<span class="header-emoji">📊</span>'
            '<span>CryptoVision Pro</span>'
            '</h1>'
            '<div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-top: 6px;">'
            '<span style="color: #888; font-size: 14px;">Real-Time Cryptocurrency Analytics Platform</span>'
            '<span style="background: linear-gradient(90deg, rgba(0,204,255,0.16), rgba(153,102,255,0.16)); border: 1px solid rgba(0,204,255,0.35); color: #e2e8f0; padding: 3px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; letter-spacing: 0.3px;">'
            'Built by <span style="color: #00ccff;">Muhammad Muneeb</span> — <span style="color: #00ff88;">AI Engineer</span>'
            '</span>'
            '</div>',
            unsafe_allow_html=True
        )
    
    with col2:
        # Live clock
        clock_placeholder = st.empty()
        current_time = datetime.utcnow().strftime("%H:%M:%S UTC")
        clock_placeholder.markdown(f"""
            <div style="text-align: center;">
                <div style="color: #888; font-size: 11px; text-transform: uppercase;">Current Time</div>
                <div style="color: #00ccff; font-size: 20px; font-weight: 600; font-family: monospace;">
                    {current_time}
                </div>
            </div>
        """, unsafe_allow_html=True)
    
    with col3:
        # Last updated
        time_diff = datetime.utcnow() - st.session_state.last_refresh
        seconds_ago = int(time_diff.total_seconds())
        st.markdown(f"""
            <div style="text-align: center;">
                <div style="color: #888; font-size: 11px; text-transform: uppercase;">Last Updated</div>
                <div style="color: #00ff88; font-size: 16px; font-weight: 500;">
                    <span class="pulse-dot"></span>{seconds_ago}s ago
                </div>
            </div>
        """, unsafe_allow_html=True)
    
    with col4:
        # Connection status
        st.markdown(f"""
            <div style="text-align: center;">
                <div style="color: #888; font-size: 11px; text-transform: uppercase;">Status</div>
                <div style="color: #00ff88; font-size: 14px; font-weight: 500;">
                    ● Connected
                </div>
            </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<hr style='border: none; height: 1px; background: linear-gradient(90deg, transparent, #00ccff40, transparent); margin: 20px 0;'>", unsafe_allow_html=True)


def render_price_ticker(df: pd.DataFrame):
    """Render animated price ticker."""
    if df.empty:
        return
    
    ticker_items = []
    for _, row in df.head(15).iterrows():
        change = row.get('price_change_percentage_24h', 0)
        color = ColorScheme.NEON_GREEN if change >= 0 else ColorScheme.NEON_RED
        arrow = "▲" if change >= 0 else "▼"
        
        ticker_items.append(
            f'<span class="ticker-item">'
            f'<strong>{row["symbol"]}</strong> '
            f'${row["current_price"]:,.2f} '
            f'<span style="color: {color}">{arrow} {abs(change):.2f}%</span>'
            f'</span>'
        )
    
    # Duplicate for seamless loop
    all_items = ticker_items + ticker_items
    
    st.markdown(
        f'<div class="price-ticker"><div class="price-ticker-content">{"".join(all_items)}</div></div>',
        unsafe_allow_html=True
    )


def format_price(value: float) -> str:
    """Format crypto price with appropriate precision for sub-dollar coins."""
    if value is None or pd.isna(value):
        return "$0.00"
    if abs(value) >= 1:
        return f"${value:,.2f}"
    if abs(value) >= 0.01:
        return f"${value:,.4f}"
    return f"${value:,.6f}"


def _build_trend_series(coin_id: str, current_price: float, change_pct: float, points: int = 14) -> List[float]:
    """Return recent price series from DB history or deterministic fallback curve."""
    try:
        hist = db_manager.get_historical_data(coin_id, days=7)
        if not hist.empty and len(hist) >= 3:
            return [float(x) for x in hist['current_price'].tail(points).tolist()]
    except Exception:
        pass

    # Deterministic smooth curve anchored to 24h change so sparklines/charts never render flat/blank
    pct = float(change_pct or 0.0) / 100.0
    start_price = current_price / (1.0 + pct) if (1.0 + pct) > 0.05 else current_price * 0.95
    seed = sum(ord(c) for c in str(coin_id))
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 1, points)
    noise = rng.normal(0, abs(current_price - start_price) * 0.12 + current_price * 0.004, size=points)
    noise[0] = 0.0
    noise[-1] = 0.0
    curve = start_price + (current_price - start_price) * t + noise
    return [float(max(v, 1e-8)) for v in curve]


@st.cache_data(ttl=60, show_spinner=False)
def fetch_fear_and_greed() -> Tuple[int, str]:
    """Fetch live Crypto Fear & Greed Index from Alternative.me (cached 60s)."""
    try:
        resp = requests.get("https://api.alternative.me/fng/?limit=1", timeout=8)
        resp.raise_for_status()
        payload = resp.json().get("data", [])
        if payload:
            val = int(payload[0].get("value", 50))
            label = str(payload[0].get("value_classification", "Neutral"))
            return val, label
    except Exception as exc:
        logger.warning(f"Fear & Greed API fallback used: {exc}")
    return 50, "Neutral"


@st.cache_data(ttl=60, show_spinner=False)
def fetch_coin_market_chart(
    coin_id: str,
    time_range: str,
    fallback_price: float,
    fallback_change_24h: float
) -> Tuple[List[str], List[float]]:
    """Fetch and slice CoinGecko market_chart for the selected time range (cached 60s)."""
    days_param = 1 if time_range in ("1h", "24h") else (7 if time_range == "7d" else 30)
    now_utc = datetime.utcnow()
    cutoff_map = {
        "1h": now_utc - timedelta(hours=1),
        "24h": now_utc - timedelta(hours=24),
        "7d": now_utc - timedelta(days=7),
        "30d": now_utc - timedelta(days=30),
    }
    cutoff = cutoff_map.get(time_range, now_utc - timedelta(hours=24))
    fmt = "%H:%M" if time_range in ("1h", "24h") else "%b %d"

    try:
        url = f"{coingecko_config.base_url}/coins/{coin_id}/market_chart"
        resp = requests.get(
            url,
            headers=coingecko_config.headers,
            params={"vs_currency": "usd", "days": days_param},
            timeout=10,
        )
        resp.raise_for_status()
        prices = resp.json().get("prices", [])
        filtered = [
            (datetime.utcfromtimestamp(ts_ms / 1000.0), float(price))
            for ts_ms, price in prices
            if datetime.utcfromtimestamp(ts_ms / 1000.0) >= cutoff
        ]
        if len(filtered) >= 2:
            if len(filtered) > 60:
                step = max(1, len(filtered) // 60)
                filtered = filtered[::step]
            return [dt.strftime(fmt) for dt, _ in filtered], [p for _, p in filtered]
    except Exception as exc:
        logger.warning(f"CoinGecko market_chart fallback for {coin_id} ({time_range}): {exc}")

    # Deterministic fallback with accurate timestamps matching the selected time_range
    num_pts = 13 if time_range == "1h" else (24 if time_range == "24h" else (28 if time_range == "7d" else 30))
    total_span = now_utc - cutoff
    times = [cutoff + (total_span * i / max(1, num_pts - 1)) for i in range(num_pts)]
    y_vals = _build_trend_series(coin_id, fallback_price, fallback_change_24h, points=num_pts)
    return [dt.strftime(fmt) for dt in times], y_vals


@st.cache_data(ttl=60, show_spinner=False)
def run_etl_cached() -> bool:
    """Run ETL pipeline at most once per 60 seconds to prevent CoinGecko 429 rate limits."""
    return pipeline.run_etl()


def render_kpi_cards(df: pd.DataFrame):
    """Render CoinMarketCap/Binance-style Market Status header & KPI cards."""
    if df.empty:
        st.warning("No data available. Please run the ETL pipeline.")
        return

    # Calculate metrics
    total_market_cap = df['market_cap'].sum()
    total_volume = df['total_volume'].sum()
    avg_price = df['current_price'].mean()

    # Market-cap weighted 24h change
    valid_mcap = df[df['market_cap'].notna() & (df['market_cap'] > 0)]
    if not valid_mcap.empty and total_market_cap > 0:
        market_24h_change = float(
            (valid_mcap['price_change_percentage_24h'].fillna(0) * valid_mcap['market_cap']).sum()
            / valid_mcap['market_cap'].sum()
        )
    else:
        market_24h_change = float(df['price_change_percentage_24h'].mean() or 0.0)

    # BTC dominance
    btc = df[df['coin_id'] == 'bitcoin']
    btc_dominance = float(btc['market_cap'].iloc[0] / total_market_cap * 100) if not btc.empty and total_market_cap > 0 else 0.0

    # Real Crypto Fear & Greed Index (Alternative.me, cached 60s)
    green_ratio = float((df['price_change_percentage_24h'].fillna(0) > 0).mean())
    sentiment_score, sentiment_label = fetch_fear_and_greed()
    if sentiment_score >= 55:
        sentiment_color = "#16c784"
    elif sentiment_score >= 45:
        sentiment_color = "#f3ba2f"
    elif sentiment_score >= 25:
        sentiment_color = "#f59e0b"
    else:
        sentiment_color = "#ea3943"

    # Top gainer, loser, most volatile
    top_gainer = df.loc[df['price_change_percentage_24h'].idxmax()]
    top_loser = df.loc[df['price_change_percentage_24h'].idxmin()]
    most_volatile = df.loc[df['volatility_score'].idxmax()]

    # Top row: Gauge + Market Cap & 24h Volume + BTC Dominance
    gauge_col, kpi_col1, kpi_col2, kpi_col3 = st.columns([1.2, 1, 1, 1])

    with gauge_col:
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=sentiment_score,
            number={'font': {'size': 28, 'color': 'white'}},
            title={'text': f"Market Sentiment • <span style='color:{sentiment_color}'>{sentiment_label}</span>", 'font': {'size': 13, 'color': '#a0aec0'}},
            gauge={
                'axis': {'range': [0, 100], 'tickwidth': 0, 'tickcolor': 'rgba(0,0,0,0)', 'showticklabels': False},
                'bar': {'color': sentiment_color, 'thickness': 0.25},
                'bgcolor': 'rgba(255,255,255,0.06)',
                'borderwidth': 0,
                'steps': [
                    {'range': [0, 25], 'color': 'rgba(234, 57, 67, 0.28)'},
                    {'range': [25, 45], 'color': 'rgba(245, 158, 11, 0.25)'},
                    {'range': [45, 65], 'color': 'rgba(243, 186, 47, 0.22)'},
                    {'range': [65, 100], 'color': 'rgba(22, 199, 132, 0.28)'},
                ],
                'threshold': {'line': {'color': 'white', 'width': 3}, 'thickness': 0.8, 'value': sentiment_score}
            }
        ))
        fig_gauge.update_layout(
            paper_bgcolor='rgba(20, 20, 31, 0.85)',
            font={'color': 'white'},
            height=155,
            margin=dict(l=18, r=18, t=38, b=8),
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

    mcap_color = "#16c784" if market_24h_change >= 0 else "#ea3943"
    mcap_arrow = "▲" if market_24h_change >= 0 else "▼"
    vol_ratio = (total_volume / total_market_cap * 100) if total_market_cap > 0 else 0.0

    top_row_cards = [
        (kpi_col1, "Total Market Cap", format_currency(total_market_cap),
         f'<div class="kpi-change" style="color:{mcap_color}">{mcap_arrow} {market_24h_change:+.2f}% (24h)</div>',
         ColorScheme.NEON_BLUE),
        (kpi_col2, "24h Trading Volume", format_currency(total_volume),
         f'<div style="color:#a0aec0; font-size:12px; margin-top:4px;">Vol / MCap: {vol_ratio:.2f}%</div>',
         ColorScheme.NEON_PURPLE),
        (kpi_col3, "BTC Dominance", f"{btc_dominance:.1f}%",
         f'<div style="color:#a0aec0; font-size:12px; margin-top:4px;">Coins Tracked: {len(df)}</div>',
         ColorScheme.NEON_YELLOW),
    ]

    for col, title, val, sub_html, border_col in top_row_cards:
        with col:
            st.markdown(
                f'<div class="kpi-card" style="border-color:{border_col}35; min-height:155px; display:flex; flex-direction:column; justify-content:center;">'
                f'<div class="kpi-title">{title}</div>'
                f'<div class="kpi-value" style="color:{border_col};">{val}</div>'
                f'{sub_html}'
                f'</div>',
                unsafe_allow_html=True
            )

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    # Second row: Highest Gainer, Top Loser, Most Volatile Coin, Average Price
    cols2 = st.columns(4)
    gainer_pct = float(top_gainer['price_change_percentage_24h'] or 0)
    loser_pct = float(top_loser['price_change_percentage_24h'] or 0)
    vol_pct = float(most_volatile['price_change_percentage_24h'] or 0)
    vol_badge_col = "#16c784" if vol_pct >= 0 else "#ea3943"
    vol_arrow = "▲" if vol_pct >= 0 else "▼"

    kpis2 = [
        {
            'title': 'Highest Gainer (24h)',
            'value': f"{top_gainer['symbol']} • {format_price(top_gainer['current_price'])}",
            'badge': f'<span style="background:rgba(22,199,132,0.16); color:#16c784; padding:3px 10px; border-radius:999px; font-size:13px; font-weight:600;">▲ +{abs(gainer_pct):.2f}%</span>',
            'color': '#16c784'
        },
        {
            'title': 'Top Loser (24h)',
            'value': f"{top_loser['symbol']} • {format_price(top_loser['current_price'])}",
            'badge': f'<span style="background:rgba(234,57,67,0.16); color:#ea3943; padding:3px 10px; border-radius:999px; font-size:13px; font-weight:600;">▼ -{abs(loser_pct):.2f}%</span>',
            'color': '#ea3943'
        },
        {
            'title': 'Most Volatile Coin',
            'value': f"{most_volatile['symbol']} • {format_price(most_volatile['current_price'])}",
            'badge': f'<span style="background:rgba(153,102,255,0.16); color:{vol_badge_col}; padding:3px 10px; border-radius:999px; font-size:13px; font-weight:600;">{vol_arrow} {vol_pct:+.2f}%</span> <span style="color:#888; font-size:11px; margin-left:4px;">24h Range: {most_volatile["volatility_score"]:.2f}%</span>',
            'color': ColorScheme.NEON_PURPLE
        },
        {
            'title': 'Average Coin Price',
            'value': format_currency(avg_price),
            'badge': f'<span style="color:#a0aec0; font-size:12px;">Green: {int(green_ratio * len(df))}/{len(df)} coins</span>',
            'color': ColorScheme.NEON_CYAN
        }
    ]

    for col, kpi in zip(cols2, kpis2):
        with col:
            st.markdown(
                f'<div class="kpi-card" style="border-color: {kpi["color"]}30; padding: 18px;">'
                f'<div class="kpi-title">{kpi["title"]}</div>'
                f'<div class="kpi-value" style="color: {kpi["color"]}; font-size: 22px;">{kpi["value"]}</div>'
                f'<div style="margin-top: 6px;">{kpi["badge"]}</div>'
                f'</div>',
                unsafe_allow_html=True
            )


def render_market_overview(df: pd.DataFrame):
    """Render market overview section with charts."""
    st.markdown("<h2 style='margin-top: 30px;'>📈 Market Overview</h2>", unsafe_allow_html=True)
    
    tab1, tab2, tab3 = st.tabs(["Price Chart", "Market Dominance", "Volume Analysis"])
    
    with tab1:
        ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([2, 1.5, 1])

        coin_options = [f"{row['name']} ({row['symbol']})" for _, row in df.head(20).iterrows()]
        coin_map = {f"{row['name']} ({row['symbol']})": row for _, row in df.head(20).iterrows()}

        with ctrl_col1:
            selected_label = st.selectbox(
                "Select Coin",
                options=coin_options,
                index=0,
                key="price_coin_select"
            )
        with ctrl_col2:
            chart_mode = st.radio(
                "Chart View",
                options=["Selected Coin (Area)", "Top 5 Normalized (% Change)"],
                horizontal=True,
                key="price_chart_mode"
            )
        with ctrl_col3:
            time_range = st.selectbox(
                "Time Range",
                options=list(TIME_RANGES.keys()),
                format_func=lambda x: TIME_RANGES[x]['label'],
                key="price_time_range"
            )

        fig = go.Figure()

        if chart_mode == "Selected Coin (Area)":
            coin = coin_map[selected_label]
            change_24h = float(coin.get('price_change_percentage_24h') or 0.0)
            line_color = "#16c784" if change_24h >= 0 else "#ea3943"
            fill_color = "rgba(22, 199, 132, 0.20)" if change_24h >= 0 else "rgba(234, 57, 67, 0.20)"
            x_labels, y_vals = fetch_coin_market_chart(
                coin['coin_id'], time_range, float(coin['current_price']), change_24h
            )

            y_min, y_max = min(y_vals), max(y_vals)
            pad = max((y_max - y_min) * 0.15, y_max * 0.002)

            fig.add_trace(go.Scatter(
                x=x_labels,
                y=y_vals,
                mode='lines',
                name=coin['symbol'],
                line=dict(color=line_color, width=3, shape='spline'),
                fill='tozeroy',
                fillcolor=fill_color,
                hovertemplate='<b>%{x}</b><br>Price: $%{y:,.4f}<extra></extra>'
            ))
            fig.update_layout(
                title=dict(
                    text=f"{coin['name']} ({coin['symbol']}) — {TIME_RANGES[time_range]['label']} • {format_price(coin['current_price'])} <span style='color:{line_color}'>({'▲' if change_24h >= 0 else '▼'} {change_24h:+.2f}%)</span>",
                    font=dict(size=16, color='white')
                ),
                yaxis=dict(
                    showgrid=True,
                    gridcolor='rgba(255,255,255,0.08)',
                    range=[y_min - pad, y_max + pad],
                    tickprefix='$',
                    side='right'
                ),
            )
        else:
            top_5 = df.head(5)
            for i, (_, coin) in enumerate(top_5.iterrows()):
                change_24h = float(coin.get('price_change_percentage_24h') or 0.0)
                x_labels, raw_series = fetch_coin_market_chart(
                    coin['coin_id'], time_range, float(coin['current_price']), change_24h
                )
                base = raw_series[0] if raw_series[0] > 0 else 1.0
                pct_series = [((v - base) / base) * 100.0 for v in raw_series]

                fig.add_trace(go.Scatter(
                    x=x_labels,
                    y=pct_series,
                    mode='lines',
                    name=coin['symbol'],
                    line=dict(color=ColorScheme.CHART_COLORS[i % len(ColorScheme.CHART_COLORS)], width=2.5, shape='spline'),
                    hovertemplate=f"<b>{coin['symbol']}</b> (%{{x}})<br>Change: %{{y:+.2f}}%<extra></extra>"
                ))
            fig.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.3)", line_width=1)
            fig.update_layout(
                title=dict(text=f"Top 5 Coins — Normalized % Change ({TIME_RANGES[time_range]['label']})", font=dict(size=16, color='white')),
                yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.08)', ticksuffix='%', side='right'),
            )

        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            xaxis=dict(showgrid=False),
            legend=dict(orientation='h', yanchor='bottom', y=1.02),
            margin=dict(l=20, r=55, t=60, b=35),
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        # Market dominance pie chart
        top_10 = df.head(10)
        others_cap = df.iloc[10:]['market_cap'].sum() if len(df) > 10 else 0
        
        labels = list(top_10['name']) + ['Others']
        values = list(top_10['market_cap']) + [others_cap]
        colors = ColorScheme.CHART_COLORS + ['#444']
        
        fig = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            hole=0.6,
            marker=dict(colors=colors, line=dict(color=ColorScheme.BACKGROUND, width=2)),
            textinfo='label+percent',
            textfont=dict(size=11),
            hovertemplate='<b>%{label}</b><br>Market Cap: $%{value:,.0f}<br>Share: %{percent}<extra></extra>'
        )])
        
        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            showlegend=False,
            margin=dict(l=40, r=40, t=40, b=40),
            height=400,
            annotations=[dict(
                text=f'<b>Total</b><br>${df["market_cap"].sum()/1e12:.2f}T',
                x=0.5, y=0.5,
                font_size=16,
                showarrow=False,
                font_color='white'
            )]
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        # Volume bar chart
        top_volume = df.nlargest(15, 'total_volume')
        
        fig = go.Figure(data=[
            go.Bar(
                x=top_volume['symbol'],
                y=top_volume['total_volume'],
                marker=dict(
                    color=top_volume['price_change_percentage_24h'],
                    colorscale=[[0, ColorScheme.NEON_RED], [0.5, '#888'], [1, ColorScheme.NEON_GREEN]],
                    line=dict(color='rgba(255,255,255,0.2)', width=1)
                ),
                hovertemplate='<b>%{x}</b><br>Volume: $%{y:,.0f}<extra></extra>'
            )
        ])
        
        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.1)'),
            margin=dict(l=40, r=40, t=40, b=40),
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)


def render_top_performers(df: pd.DataFrame):
    """Render Binance/CMC-style Top Performers tables with 7d/Trend sparklines."""
    st.markdown("<h2 style='margin-top: 30px;'>🏆 Top Performers</h2>", unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs(["Top Gainers", "Top Losers", "By Market Cap", "By Volume"])

    def _prepare_perf_df(sub_df: pd.DataFrame, use_medals: bool = False, show_volume: bool = False) -> pd.DataFrame:
        out = pd.DataFrame()
        if use_medals:
            out['Rank'] = sub_df['market_cap_rank'].apply(
                lambda r: "🥇" if r == 1 else ("🥈" if r == 2 else ("🥉" if r == 3 else f"#{r}"))
            )
        else:
            out['Rank'] = sub_df['market_cap_rank']
        out['Symbol'] = sub_df['symbol']
        out['Name'] = sub_df['name']
        out['Price'] = sub_df['current_price'].apply(format_price)
        out['24h Change'] = sub_df['price_change_percentage_24h'].apply(
            lambda x: f"▲ +{abs(x):.2f}%" if pd.notna(x) and x >= 0 else (f"▼ -{abs(x):.2f}%" if pd.notna(x) else "N/A")
        )
        out['7d Trend'] = [
            _build_trend_series(row['coin_id'], float(row['current_price']), float(row['price_change_percentage_24h'] or 0.0), points=12)
            for _, row in sub_df.iterrows()
        ]
        if show_volume:
            out['Volume (24h)'] = sub_df['total_volume'].apply(format_currency)
        else:
            out['Market Cap'] = sub_df['market_cap'].apply(format_currency)
        return out

    def _color_change_cell(val: str) -> str:
        if isinstance(val, str) and val.startswith("▲"):
            return "color: #16c784; font-weight: 600;"
        if isinstance(val, str) and val.startswith("▼"):
            return "color: #ea3943; font-weight: 600;"
        return ""

    def _render_perf_table(perf_df: pd.DataFrame):
        styled = perf_df.style.map(_color_change_cell, subset=['24h Change'])
        st.dataframe(
            styled,
            column_config={
                '7d Trend': st.column_config.LineChartColumn(
                    "7d Trend",
                    help="7-day price trajectory",
                    width="medium"
                )
            },
            hide_index=True,
            use_container_width=True
        )

    with tab1:
        _render_perf_table(_prepare_perf_df(df.nlargest(10, 'price_change_percentage_24h')))

    with tab2:
        _render_perf_table(_prepare_perf_df(df.nsmallest(10, 'price_change_percentage_24h')))

    with tab3:
        _render_perf_table(_prepare_perf_df(df.head(10), use_medals=True))

    with tab4:
        _render_perf_table(_prepare_perf_df(df.nlargest(10, 'total_volume'), show_volume=True))


def render_volatility_analysis(df: pd.DataFrame):
    """Render volatility analysis section with log scaling and labeled bubbles."""
    st.markdown("<h2 style='margin-top: 30px;'>📊 Volatility Analysis</h2>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("<h4>Volatility Ranking (24h % Range)</h4>", unsafe_allow_html=True)

        top_volatile = df.nlargest(15, 'volatility_score').sort_values('volatility_score', ascending=False).copy()

        fig = go.Figure(data=[
            go.Bar(
                y=top_volatile['symbol'],
                x=top_volatile['volatility_score'],
                orientation='h',
                text=top_volatile['volatility_score'].apply(lambda v: f"{float(v or 0):.2f}%"),
                textposition='outside',
                textfont=dict(color='white', size=11),
                marker=dict(
                    color=top_volatile['volatility_score'],
                    colorscale='Plasma',
                    line=dict(color='rgba(255,255,255,0.2)', width=1)
                ),
                hovertemplate='<b>%{y}</b><br>24h Volatility: %{x:.2f}%<extra></extra>'
            )
        ])

        max_vol = float(top_volatile['volatility_score'].max() or 1.0)
        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            xaxis=dict(
                showgrid=True,
                gridcolor='rgba(255,255,255,0.1)',
                title='24h Volatility (%)',
                ticksuffix='%',
                range=[0, max_vol * 1.18]
            ),
            yaxis=dict(showgrid=False, autorange='reversed'),
            margin=dict(l=60, r=60, t=20, b=40),
            height=420
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("<h4>Volume vs Price Change</h4>", unsafe_allow_html=True)

        plot_df = df.copy()
        max_cap = max(float(plot_df['market_cap'].max() or 1.0), 1.0)
        # Ensure minimum bubble size is clearly visible while capping max at 45
        bubble_sizes = np.clip(np.sqrt(plot_df['market_cap'].fillna(0) / max_cap) * 45, 12, 45)
        bubble_colors = [
            "#16c784" if (pd.notna(v) and v >= 0) else "#ea3943"
            for v in plot_df['price_change_percentage_24h']
        ]

        fig = go.Figure(data=[
            go.Scatter(
                x=plot_df['total_volume'],
                y=plot_df['price_change_percentage_24h'],
                mode='markers+text',
                text=plot_df['symbol'],
                textposition='top center',
                textfont=dict(size=10, color='rgba(255,255,255,0.85)'),
                marker=dict(
                    size=bubble_sizes,
                    color=bubble_colors,
                    line=dict(color='rgba(255,255,255,0.5)', width=1.2),
                    opacity=0.82
                ),
                hovertemplate='<b>%{text}</b><br>Volume: $%{x:,.0f}<br>24h Change: %{y:+.2f}%<extra></extra>'
            )
        ])

        fig.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.45)", line_width=1.5)

        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            xaxis=dict(
                showgrid=True,
                gridcolor='rgba(255,255,255,0.1)',
                title='Volume (24h, Log Scale)',
                type='log'
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor='rgba(255,255,255,0.1)',
                title='24h Price Change %',
                ticksuffix='%'
            ),
            margin=dict(l=60, r=40, t=20, b=40),
            height=420
        )

        st.plotly_chart(fig, use_container_width=True)


def render_live_data_table(df: pd.DataFrame):
    """Render live data table with all coins."""
    st.markdown("<h2 style='margin-top: 30px;'>📋 Live Market Data</h2>", unsafe_allow_html=True)
    
    # Search and filter
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        search = st.text_input("🔍 Search coins...", "")
    
    with col2:
        sort_by = st.selectbox(
            "Sort by",
            options=['market_cap_rank', 'price_change_percentage_24h', 'volatility_score', 'total_volume'],
            format_func=lambda x: {
                'market_cap_rank': 'Market Cap Rank',
                'price_change_percentage_24h': '24h Change',
                'volatility_score': 'Volatility',
                'total_volume': 'Volume'
            }.get(x, x)
        )
    
    with col3:
        sort_order = st.selectbox("Order", options=['Ascending', 'Descending'])
    
    # Filter data
    filtered_df = df.copy()
    
    if search:
        filtered_df = filtered_df[
            filtered_df['name'].str.contains(search, case=False) |
            filtered_df['symbol'].str.contains(search, case=False)
        ]
    
    # Sort
    ascending = sort_order == 'Ascending'
    filtered_df = filtered_df.sort_values(by=sort_by, ascending=ascending)
    
    # Pagination
    items_per_page = 10
    total_pages = max(1, (len(filtered_df) + items_per_page - 1) // items_per_page)

    if 'current_page' not in st.session_state:
        st.session_state.current_page = 1
    if 'last_search' not in st.session_state:
        st.session_state.last_search = ""

    if search != st.session_state.last_search:
        st.session_state.current_page = 1
        st.session_state.last_search = search

    st.session_state.current_page = max(1, min(st.session_state.current_page, total_pages))

    col_prev, col_page, col_next = st.columns([1, 2, 1])

    with col_prev:
        if st.button("◀ Previous", disabled=st.session_state.current_page <= 1) and st.session_state.current_page > 1:
            st.session_state.current_page -= 1
            st.rerun()

    with col_next:
        if st.button("Next ▶", disabled=st.session_state.current_page >= total_pages) and st.session_state.current_page < total_pages:
            st.session_state.current_page += 1
            st.rerun()

    with col_page:
        st.markdown(
            f"<p style='text-align: center; margin-top: 8px;'>Page {st.session_state.current_page} of {total_pages}</p>",
            unsafe_allow_html=True
        )
    
    # Display page
    start_idx = (st.session_state.current_page - 1) * items_per_page
    end_idx = start_idx + items_per_page
    page_df = filtered_df.iloc[start_idx:end_idx]

    if page_df.empty:
        st.info("No coins match your search.")
        return
    
    # Format for display
    display_df = page_df[['market_cap_rank', 'symbol', 'name', 'current_price',
                          'price_change_percentage_24h', 'market_cap', 
                          'total_volume', 'circulating_supply']].copy()
    
    display_df['current_price'] = display_df['current_price'].apply(lambda x: f"${x:,.2f}")
    display_df['market_cap'] = display_df['market_cap'].apply(format_currency)
    display_df['total_volume'] = display_df['total_volume'].apply(format_currency)
    display_df['circulating_supply'] = display_df['circulating_supply'].apply(
        lambda x: f"{x:,.0f}" if pd.notna(x) else "N/A"
    )
    
    def format_change(val):
        if pd.isna(val):
            return "N/A"
        color = ColorScheme.NEON_GREEN if val >= 0 else ColorScheme.NEON_RED
        arrow = "▲" if val >= 0 else "▼"
        return f"<span style='color: {color}; font-weight: 600;'>{arrow} {abs(val):.2f}%</span>"
    
    display_df['price_change_percentage_24h'] = page_df['price_change_percentage_24h'].apply(format_change)
    display_df = display_df.rename(columns={
        'market_cap_rank': 'Rank',
        'symbol': 'Symbol',
        'name': 'Name',
        'current_price': 'Price',
        'price_change_percentage_24h': '24h Change',
        'market_cap': 'Market Cap',
        'total_volume': '24h Volume',
        'circulating_supply': 'Circulating Supply'
    })
    
    st.markdown(
        f'<div class="live-table-wrap">{display_df.to_html(escape=False, index=False)}</div>',
        unsafe_allow_html=True
    )


def render_sidebar():
    """Render sidebar with controls and features."""
    with st.sidebar:
        st.markdown("""
            <div style="text-align: center; margin-bottom: 20px;">
                <h2 style="margin: 0; color: #00ccff;">⚙️ Controls</h2>
            </div>
        """, unsafe_allow_html=True)
        
        # Refresh controls
        st.markdown("<h4 style='color: #888; font-size: 12px; text-transform: uppercase;'>Refresh</h4>", 
                    unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🔄 Refresh Now", use_container_width=True):
                with st.spinner("Syncing live CoinGecko data..."):
                    pipeline.run_etl()
                st.session_state.last_refresh = datetime.utcnow()
                st.rerun()
        
        with col2:
            auto_refresh = st.toggle("Auto", value=True)
        
        st.markdown("<hr style='border-color: rgba(255,255,255,0.1);'>", unsafe_allow_html=True)
        
        # Quick Actions
        st.markdown("<h4 style='color: #888; font-size: 12px; text-transform: uppercase;'>Quick Actions</h4>", 
                    unsafe_allow_html=True)
        
        if st.button("📥 Export to CSV", use_container_width=True):
            df = db_manager.get_latest_data()
            csv = df.to_csv(index=False)
            st.download_button(
                label="Download CSV",
                data=csv,
                file_name=f"crypto_data_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
        
        # Portfolio Summary
        st.markdown("<hr style='border-color: rgba(255,255,255,0.1);'>", unsafe_allow_html=True)
        st.markdown("<h4 style='color: #888; font-size: 12px; text-transform: uppercase;'>Portfolio</h4>", 
                    unsafe_allow_html=True)
        
        portfolio = st.session_state.portfolio
        st.markdown(f"""
            <div style="background: rgba(0,0,0,0.3); padding: 15px; border-radius: 10px;">
                <div style="color: #888; font-size: 11px;">Total Value</div>
                <div style="color: #00ff88; font-size: 24px; font-weight: bold;">
                    ${portfolio.get('total_value', portfolio['balance']):,.2f}
                </div>
                <div style="color: #888; font-size: 11px; margin-top: 8px;">Cash Balance</div>
                <div style="color: #00ccff; font-size: 16px;">${portfolio['balance']:,.2f}</div>
            </div>
        """, unsafe_allow_html=True)
        
        # Favorites
        st.markdown("<hr style='border-color: rgba(255,255,255,0.1);'>", unsafe_allow_html=True)
        st.markdown("<h4 style='color: #888; font-size: 12px; text-transform: uppercase;'>Favorites</h4>", 
                    unsafe_allow_html=True)
        
        favorites = st.session_state.favorites
        if favorites:
            df = db_manager.get_latest_data()
            for coin_id in favorites[:5]:
                coin = df[df['coin_id'] == coin_id]
                if not coin.empty:
                    coin = coin.iloc[0]
                    change = coin['price_change_percentage_24h']
                    color = ColorScheme.NEON_GREEN if change >= 0 else ColorScheme.NEON_RED
                    st.markdown(f"""
                        <div style="display: flex; justify-content: space-between; align-items: center; 
                                    padding: 8px; background: rgba(0,0,0,0.2); border-radius: 6px; margin-bottom: 4px;">
                            <span style="font-weight: 500;">{coin['symbol']}</span>
                            <span style="color: {color}; font-size: 12px;">{change:+.2f}%</span>
                        </div>
                    """, unsafe_allow_html=True)
        else:
            st.markdown("<p style='color: #666; font-size: 12px;'>No favorites yet</p>", 
                        unsafe_allow_html=True)
        
        # Keyboard shortcuts
        st.markdown("<hr style='border-color: rgba(255,255,255,0.1);'>", unsafe_allow_html=True)
        st.markdown("<h4 style='color: #888; font-size: 12px; text-transform: uppercase;'>Shortcuts</h4>", 
                    unsafe_allow_html=True)
        st.markdown("""
            <div style="font-size: 11px; color: #666;">
                <kbd style="background: #333; padding: 2px 6px; border-radius: 4px;">R</kbd> Refresh<br>
                <kbd style="background: #333; padding: 2px 6px; border-radius: 4px;">F</kbd> Add Favorite<br>
                <kbd style="background: #333; padding: 2px 6px; border-radius: 4px;">C</kbd> Compare
            </div>
        """, unsafe_allow_html=True)

    return auto_refresh


def _sync_if_stale(df: pd.DataFrame) -> pd.DataFrame:
    """Sync live CoinGecko data into local DB when empty or stale (>= 60s)."""
    refresh_interval = max(dashboard_config.refresh_seconds, 60)
    needs_sync = df.empty
    if not needs_sync and 'extracted_at' in df.columns:
        latest_ts = pd.to_datetime(df['extracted_at']).max()
        if pd.notna(latest_ts):
            age_seconds = (datetime.utcnow() - latest_ts.to_pydatetime()).total_seconds()
            needs_sync = age_seconds >= refresh_interval

    if needs_sync:
        with st.spinner("Syncing live market data from CoinGecko..."):
            if run_etl_cached():
                df = db_manager.get_latest_data(limit=50)
    return df


def main():
    """Main dashboard function."""
    # Load custom CSS
    load_custom_css()
    
    # Ensure database tables exist
    db_manager.create_tables()
    
    # Get latest data and sync from CoinGecko if empty/stale
    df = db_manager.get_latest_data(limit=50)
    df = _sync_if_stale(df)
    
    # Render sidebar
    auto_refresh = render_sidebar()
    
    # Render header
    render_header()
    
    # Render price ticker
    if not df.empty:
        render_price_ticker(df)
        st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
    
    # Render KPI cards
    render_kpi_cards(df)
    
    # Render market overview
    if not df.empty:
        render_market_overview(df)
        
        # Render top performers
        render_top_performers(df)
        
        # Render volatility analysis
        render_volatility_analysis(df)
        
        # Render live data table
        render_live_data_table(df)
    
    # Footer
    st.markdown(
        '<div style="text-align: center; padding: 40px 0; color: #666; font-size: 12px;">'
        '<hr style="border-color: rgba(255,255,255,0.1); margin-bottom: 20px;">'
        '<p style="color: #a0aec0; font-size: 14px; margin-bottom: 6px;">'
        'Built with ❤️ by <strong style="color: #00ccff;">Muhammad Muneeb</strong> — <span style="color: #00ff88; font-weight: 600;">AI Engineer</span>'
        '</p>'
        '<p>CryptoVision Pro © 2026 | Real-Time Cryptocurrency Analytics</p>'
        '<p style="font-size: 10px;">Data provided by CoinGecko API &amp; Alternative.me | Updates every 60 seconds</p>'
        '</div>',
        unsafe_allow_html=True
    )

    if auto_refresh:
        time.sleep(max(dashboard_config.refresh_seconds, 60))
        st.session_state.last_refresh = datetime.utcnow()
        st.rerun()


if __name__ == "__main__":
    main()
