"""
CryptoVision Pro - Configuration Module
Centralized configuration management with environment variable support.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
SQL_DIR = BASE_DIR / "sql"

# Load environment variables from project root .env
load_dotenv(BASE_DIR / ".env")

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)


def get_config_value(key: str, default: str = "") -> str:
    """Read configuration from environment variables or Streamlit secrets."""
    val = os.getenv(key)
    if val is not None and val != "":
        return val
    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


@dataclass(frozen=True)
class DatabaseConfig:
    """Database configuration settings."""
    
    database_url: str = get_config_value("DATABASE_URL", "")
    db_type: str = get_config_value("DB_TYPE", "sqlite").lower()
    sqlite_path: str = get_config_value("SQLITE_PATH", str(DATA_DIR / "crypto_vision.db"))
    host: str = get_config_value("DB_HOST", "localhost")
    port: int = int(get_config_value("DB_PORT", "5432"))
    name: str = get_config_value("DB_NAME", "crypto_vision_db")
    user: str = get_config_value("DB_USER", "postgres")
    password: str = get_config_value("DB_PASSWORD", "")
    pool_size: int = int(get_config_value("DB_POOL_SIZE", "10"))
    max_overflow: int = int(get_config_value("DB_MAX_OVERFLOW", "20"))
    
    @property
    def is_sqlite(self) -> bool:
        """Whether local SQLite database is configured."""
        if self.database_url:
            return self.database_url.startswith("sqlite")
        if self.db_type == "postgresql":
            return False
        if self.password and self.password != "your_password_here" and self.db_type != "sqlite":
            return False
        return self.db_type == "sqlite"

    @property
    def connection_string(self) -> str:
        """Generate SQLAlchemy connection string."""
        if self.database_url:
            url = self.database_url
            if url.startswith("postgres://"):
                url = url.replace("postgres://", "postgresql://", 1)
            return url
        if self.is_sqlite:
            db_path = Path(self.sqlite_path)
            if not db_path.is_absolute():
                db_path = BASE_DIR / db_path
            db_path.parent.mkdir(parents=True, exist_ok=True)
            return f"sqlite:///{db_path.as_posix()}"
        return (
            f"postgresql://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.name}"
        )


@dataclass(frozen=True)
class CoinGeckoConfig:
    """CoinGecko API configuration."""
    
    base_url: str = get_config_value(
        "COINGECKO_API_URL", 
        "https://api.coingecko.com/api/v3"
    )
    api_key: str = get_config_value("COINGECKO_API_KEY", "")
    rate_limit_delay: float = float(
        get_config_value("RATE_LIMIT_DELAY", "1.2")
    )
    
    @property
    def headers(self) -> dict:
        """Generate API headers."""
        headers = {
            "Accept": "application/json",
            "User-Agent": "CryptoVision-Pro/1.0"
        }
        if self.api_key:
            if "pro-api" in self.base_url:
                headers["x-cg-pro-api-key"] = self.api_key
            else:
                headers["x-cg-demo-api-key"] = self.api_key
        return headers


@dataclass(frozen=True)
class ETLConfig:
    """ETL pipeline configuration."""
    
    interval_minutes: int = int(
        get_config_value("ETL_INTERVAL_MINUTES", "5")
    )
    max_retries: int = int(get_config_value("MAX_RETRIES", "3"))
    retry_delay_seconds: int = int(
        get_config_value("RETRY_DELAY_SECONDS", "5")
    )
    rate_limit_wait_seconds: int = int(
        get_config_value("RATE_LIMIT_WAIT_SECONDS", "60")
    )
    coins_per_request: int = int(get_config_value("COINS_PER_REQUEST", "50"))
    data_retention_days: int = 30


@dataclass(frozen=True)
class DashboardConfig:
    """Dashboard UI configuration."""
    
    refresh_seconds: int = int(
        get_config_value("DASHBOARD_REFRESH_SECONDS", "60")
    )
    title: str = os.getenv("DASHBOARD_TITLE", "CryptoVision Pro")
    port: int = int(os.getenv("DASHBOARD_PORT", "8501"))
    enable_sound: bool = (
        os.getenv("ENABLE_SOUND_EFFECTS", "false").lower() == "true"
    )
    enable_confetti: bool = (
        os.getenv("ENABLE_CONFETTI", "true").lower() == "true"
    )
    default_theme: str = os.getenv("DEFAULT_THEME", "dark")
    items_per_page: int = 10


@dataclass(frozen=True)
class PortfolioConfig:
    """Portfolio tracker configuration."""
    
    initial_balance: float = float(
        os.getenv("INITIAL_BALANCE", "100000")
    )
    demo_mode: bool = True


@dataclass(frozen=True)
class LoggingConfig:
    """Logging configuration."""
    
    level: str = os.getenv("LOG_LEVEL", "INFO")
    etl_log_file: Path = LOGS_DIR / "etl.log"
    dashboard_log_file: Path = LOGS_DIR / "dashboard.log"
    max_bytes: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5


# Color schemes for dashboard
class ColorScheme:
    """Dashboard color schemes."""
    
    # Dark theme colors
    BACKGROUND = "#0a0a0f"
    CARD_BG = "#14141f"
    CARD_BG_GLASS = "rgba(20, 20, 31, 0.85)"
    BORDER = "#2a2a3e"
    TEXT_PRIMARY = "#ffffff"
    TEXT_SECONDARY = "#a0a0b0"
    
    # Neon accents
    NEON_GREEN = "#00ff88"
    NEON_RED = "#ff3366"
    NEON_BLUE = "#00ccff"
    NEON_PURPLE = "#9966ff"
    NEON_YELLOW = "#ffcc00"
    NEON_CYAN = "#00ffff"
    
    # Gradients
    GRADIENT_GREEN = "linear-gradient(135deg, #00ff88 0%, #00cc66 100%)"
    GRADIENT_RED = "linear-gradient(135deg, #ff3366 0%, #cc0044 100%)"
    GRADIENT_BLUE = "linear-gradient(135deg, #00ccff 0%, #0066ff 100%)"
    GRADIENT_PURPLE = "linear-gradient(135deg, #9966ff 0%, #6600cc 100%)"
    
    # Chart colors
    CHART_COLORS = [
        "#00ccff", "#9966ff", "#00ff88", 
        "#ffcc00", "#ff3366", "#00ffff"
    ]


# Initialize configurations
db_config = DatabaseConfig()
coingecko_config = CoinGeckoConfig()
etl_config = ETLConfig()
dashboard_config = DashboardConfig()
portfolio_config = PortfolioConfig()
logging_config = LoggingConfig()

# Coin symbols for popular cryptocurrencies
POPULAR_COINS = [
    "bitcoin", "ethereum", "tether", "bnb", "solana",
    "xrp", "usdc", "cardano", "avalanche", "dogecoin",
    "polkadot", "tron", "chainlink", "polygon", "litecoin"
]

# Time ranges for charts
TIME_RANGES = {
    "1h": {"label": "1 Hour", "days": 1/24},
    "24h": {"label": "24 Hours", "days": 1},
    "7d": {"label": "7 Days", "days": 7},
    "30d": {"label": "30 Days", "days": 30},
}
