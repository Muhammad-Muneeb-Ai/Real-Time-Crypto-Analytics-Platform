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

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from config import dashboard_config, ColorScheme, TIME_RANGES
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
            '<p style="color: #888; margin: 4px 0 0 0; font-size: 14px;">'
            'Real-Time Cryptocurrency Analytics Platform'
            '</p>',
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


def render_kpi_cards(df: pd.DataFrame):
    """Render KPI cards with market metrics."""
    if df.empty:
        st.warning("No data available. Please run the ETL pipeline.")
        return
    
    # Calculate metrics
    total_market_cap = df['market_cap'].sum()
    total_volume = df['total_volume'].sum()
    avg_price = df['current_price'].mean()
    
    # BTC dominance
    btc = df[df['coin_id'] == 'bitcoin']
    btc_dominance = 0
    if not btc.empty:
        btc_dominance = btc['market_cap'].iloc[0] / total_market_cap * 100
    
    # Top gainer and loser
    top_gainer = df.loc[df['price_change_percentage_24h'].idxmax()]
    top_loser = df.loc[df['price_change_percentage_24h'].idxmin()]
    most_volatile = df.loc[df['volatility_score'].idxmax()]
    
    # Create KPI cards
    cols = st.columns(4)
    
    kpis = [
        {
            'title': 'Total Market Cap',
            'value': format_currency(total_market_cap),
            'change': None,
            'color': ColorScheme.NEON_BLUE
        },
        {
            'title': '24h Volume',
            'value': format_currency(total_volume),
            'change': None,
            'color': ColorScheme.NEON_PURPLE
        },
        {
            'title': 'BTC Dominance',
            'value': f"{btc_dominance:.1f}%",
            'change': None,
            'color': ColorScheme.NEON_YELLOW
        },
        {
            'title': 'Coins Tracked',
            'value': str(len(df)),
            'change': None,
            'color': ColorScheme.NEON_CYAN
        }
    ]
    
    for col, kpi in zip(cols, kpis):
        with col:
            st.markdown(f"""
                <div class="kpi-card" style="border-color: {kpi['color']}30;">
                    <div class="kpi-title">{kpi['title']}</div>
                    <div class="kpi-value" style="color: {kpi['color']};">{kpi['value']}</div>
                </div>
            """, unsafe_allow_html=True)
    
    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
    
    # Second row of KPIs
    cols2 = st.columns(4)
    
    kpis2 = [
        {
            'title': 'Top Gainer 24h',
            'value': top_gainer['symbol'],
            'change': top_gainer['price_change_percentage_24h'],
            'color': ColorScheme.NEON_GREEN
        },
        {
            'title': 'Top Loser 24h',
            'value': top_loser['symbol'],
            'change': top_loser['price_change_percentage_24h'],
            'color': ColorScheme.NEON_RED
        },
        {
            'title': 'Most Volatile',
            'value': most_volatile['symbol'],
            'change': None,
            'subtitle': f"Score: {most_volatile['volatility_score']:,.0f}",
            'color': ColorScheme.NEON_PURPLE
        },
        {
            'title': 'Average Price',
            'value': format_currency(avg_price),
            'change': None,
            'color': ColorScheme.NEON_CYAN
        }
    ]
    
    for col, kpi in zip(cols2, kpis2):
        with col:
            change_html = ""
            if kpi.get('change') is not None:
                change_color = ColorScheme.NEON_GREEN if kpi['change'] >= 0 else ColorScheme.NEON_RED
                arrow = "▲" if kpi['change'] >= 0 else "▼"
                change_html = f'<div class="kpi-change" style="color: {change_color}">{arrow} {abs(kpi["change"]):.2f}%</div>'
            
            subtitle_html = ""
            if kpi.get('subtitle'):
                subtitle_html = f'<div style="color: #888; font-size: 12px; margin-top: 4px;">{kpi["subtitle"]}</div>'
            
            st.markdown(
                f'<div class="kpi-card" style="border-color: {kpi["color"]}30;">'
                f'<div class="kpi-title">{kpi["title"]}</div>'
                f'<div class="kpi-value" style="color: {kpi["color"]};">{kpi["value"]}</div>'
                f'{change_html}{subtitle_html}'
                f'</div>',
                unsafe_allow_html=True
            )


def render_market_overview(df: pd.DataFrame):
    """Render market overview section with charts."""
    st.markdown("<h2 style='margin-top: 30px;'>📈 Market Overview</h2>", unsafe_allow_html=True)
    
    tab1, tab2, tab3 = st.tabs(["Price Chart", "Market Dominance", "Volume Analysis"])
    
    with tab1:
        col1, col2 = st.columns([3, 1])
        
        with col2:
            time_range = st.selectbox(
                "Time Range",
                options=list(TIME_RANGES.keys()),
                format_func=lambda x: TIME_RANGES[x]['label'],
                key="price_time_range"
            )
        
        with col1:
            # Line chart for top 5 coins
            top_5 = df.head(5)
            
            fig = go.Figure()
            
            for i, (_, coin) in enumerate(top_5.iterrows()):
                fig.add_trace(go.Scatter(
                    x=[0, 1, 2, 3, 4, 5, 6],
                    y=[coin['current_price'] * (1 + np.random.randn() * 0.02) for _ in range(7)],
                    mode='lines',
                    name=coin['symbol'],
                    line=dict(
                        color=ColorScheme.CHART_COLORS[i % len(ColorScheme.CHART_COLORS)],
                        width=3
                    ),
                    fill='tonexty' if i == 0 else None,
                    fillcolor=f'rgba(0, 204, 255, 0.1)' if i == 0 else None
                ))
            
            fig.update_layout(
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='white'),
                xaxis=dict(showgrid=False, showticklabels=False),
                yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.1)'),
                legend=dict(orientation='h', yanchor='bottom', y=1.02),
                margin=dict(l=40, r=40, t=60, b=40),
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
    """Render top performers section."""
    st.markdown("<h2 style='margin-top: 30px;'>🏆 Top Performers</h2>", unsafe_allow_html=True)
    
    tab1, tab2, tab3, tab4 = st.tabs(["Top Gainers", "Top Losers", "By Market Cap", "By Volume"])
    
    def style_change(val):
        """Style positive/negative changes."""
        color = ColorScheme.NEON_GREEN if val >= 0 else ColorScheme.NEON_RED
        return f'color: {color}; font-weight: 600;'
    
    with tab1:
        gainers = df.nlargest(10, 'price_change_percentage_24h')
        gainers_display = gainers[['market_cap_rank', 'symbol', 'name', 'current_price', 
                                    'price_change_percentage_24h', 'market_cap']].copy()
        gainers_display['current_price'] = gainers_display['current_price'].apply(lambda x: f"${x:,.2f}")
        gainers_display['market_cap'] = gainers_display['market_cap'].apply(lambda x: format_currency(x))
        gainers_display['price_change_percentage_24h'] = gainers_display['price_change_percentage_24h'].apply(
            lambda x: f"▲ {x:.2f}%"
        )
        
        st.dataframe(
            gainers_display,
            column_config={
                'market_cap_rank': 'Rank',
                'symbol': 'Symbol',
                'name': 'Name',
                'current_price': 'Price',
                'price_change_percentage_24h': '24h Change',
                'market_cap': 'Market Cap'
            },
            hide_index=True,
            use_container_width=True
        )
    
    with tab2:
        losers = df.nsmallest(10, 'price_change_percentage_24h')
        losers_display = losers[['market_cap_rank', 'symbol', 'name', 'current_price',
                                  'price_change_percentage_24h', 'market_cap']].copy()
        losers_display['current_price'] = losers_display['current_price'].apply(lambda x: f"${x:,.2f}")
        losers_display['market_cap'] = losers_display['market_cap'].apply(lambda x: format_currency(x))
        losers_display['price_change_percentage_24h'] = losers_display['price_change_percentage_24h'].apply(
            lambda x: f"▼ {x:.2f}%"
        )
        
        st.dataframe(
            losers_display,
            column_config={
                'market_cap_rank': 'Rank',
                'symbol': 'Symbol',
                'name': 'Name',
                'current_price': 'Price',
                'price_change_percentage_24h': '24h Change',
                'market_cap': 'Market Cap'
            },
            hide_index=True,
            use_container_width=True
        )
    
    with tab3:
        top_cap = df.head(10)
        cap_display = top_cap[['market_cap_rank', 'symbol', 'name', 'current_price',
                                'price_change_percentage_24h', 'market_cap']].copy()
        cap_display['current_price'] = cap_display['current_price'].apply(lambda x: f"${x:,.2f}")
        cap_display['market_cap'] = cap_display['market_cap'].apply(lambda x: format_currency(x))
        
        # Add rank medals
        def get_medal(rank):
            if rank == 1:
                return "🥇"
            elif rank == 2:
                return "🥈"
            elif rank == 3:
                return "🥉"
            return f"#{rank}"
        
        cap_display['market_cap_rank'] = cap_display['market_cap_rank'].apply(get_medal)
        
        st.dataframe(
            cap_display,
            column_config={
                'market_cap_rank': 'Rank',
                'symbol': 'Symbol',
                'name': 'Name',
                'current_price': 'Price',
                'price_change_percentage_24h': '24h Change',
                'market_cap': 'Market Cap'
            },
            hide_index=True,
            use_container_width=True
        )
    
    with tab4:
        top_vol = df.nlargest(10, 'total_volume')
        vol_display = top_vol[['market_cap_rank', 'symbol', 'name', 'current_price',
                                'total_volume', 'price_change_percentage_24h']].copy()
        vol_display['current_price'] = vol_display['current_price'].apply(lambda x: f"${x:,.2f}")
        vol_display['total_volume'] = vol_display['total_volume'].apply(lambda x: format_currency(x))
        
        st.dataframe(
            vol_display,
            column_config={
                'market_cap_rank': 'Rank',
                'symbol': 'Symbol',
                'name': 'Name',
                'current_price': 'Price',
                'total_volume': 'Volume (24h)',
                'price_change_percentage_24h': '24h Change'
            },
            hide_index=True,
            use_container_width=True
        )


def render_volatility_analysis(df: pd.DataFrame):
    """Render volatility analysis section."""
    st.markdown("<h2 style='margin-top: 30px;'>📊 Volatility Analysis</h2>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("<h4>Volatility Ranking</h4>", unsafe_allow_html=True)
        
        top_volatile = df.nlargest(15, 'volatility_score')
        
        fig = go.Figure(data=[
            go.Bar(
                y=top_volatile['symbol'],
                x=top_volatile['volatility_score'],
                orientation='h',
                marker=dict(
                    color=top_volatile['volatility_score'],
                    colorscale='Plasma',
                    line=dict(color='rgba(255,255,255,0.2)', width=1)
                ),
                hovertemplate='<b>%{y}</b><br>Volatility: %{x:,.0f}<extra></extra>'
            )
        ])
        
        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            xaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.1)'),
            yaxis=dict(showgrid=False, autorange='reversed'),
            margin=dict(l=60, r=40, t=20, b=40),
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("<h4>Volume vs Price Change</h4>", unsafe_allow_html=True)
        
        fig = go.Figure(data=[
            go.Scatter(
                x=df['total_volume'],
                y=df['price_change_percentage_24h'],
                mode='markers',
                marker=dict(
                    size=df['market_cap'] / df['market_cap'].max() * 50,
                    color=df['price_change_percentage_24h'],
                    colorscale=[[0, ColorScheme.NEON_RED], [0.5, '#888'], [1, ColorScheme.NEON_GREEN]],
                    line=dict(color='rgba(255,255,255,0.3)', width=1),
                    opacity=0.8
                ),
                text=df['symbol'],
                hovertemplate='<b>%{text}</b><br>Volume: $%{x:,.0f}<br>Change: %{y:.2f}%<extra></extra>'
            )
        ])
        
        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            xaxis=dict(
                showgrid=True,
                gridcolor='rgba(255,255,255,0.1)',
                title='Volume (24h)',
                type='log'
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor='rgba(255,255,255,0.1)',
                title='Price Change %'
            ),
            margin=dict(l=60, r=40, t=20, b=40),
            height=400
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
    """Sync live CoinGecko data into local DB when empty or stale."""
    needs_sync = df.empty
    if not needs_sync and 'extracted_at' in df.columns:
        latest_ts = pd.to_datetime(df['extracted_at']).max()
        if pd.notna(latest_ts):
            age_seconds = (datetime.utcnow() - latest_ts.to_pydatetime()).total_seconds()
            needs_sync = age_seconds >= dashboard_config.refresh_seconds

    if needs_sync:
        with st.spinner("Syncing live market data from CoinGecko..."):
            if pipeline.run_etl():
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
    st.markdown("""
        <div style="text-align: center; padding: 40px 0; color: #666; font-size: 12px;">
            <hr style='border-color: rgba(255,255,255,0.1); margin-bottom: 20px;'>
            <p>CryptoVision Pro © 2024 | Real-Time Cryptocurrency Analytics</p>
            <p style="font-size: 10px;">Data provided by CoinGecko API | Updates every 30 seconds</p>
        </div>
    """, unsafe_allow_html=True)

    if auto_refresh:
        time.sleep(dashboard_config.refresh_seconds)
        st.session_state.last_refresh = datetime.utcnow()
        st.rerun()


if __name__ == "__main__":
    main()
