# 📊 CryptoVision Pro - Real-Time Cryptocurrency Analytics Platform

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/streamlit-1.28+-red.svg)](https://streamlit.io)
[![PostgreSQL](https://img.shields.io/badge/postgresql-15+-blue.svg)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A **production-ready**, real-time cryptocurrency analytics dashboard with stunning visualizations, automated ETL pipeline, and professional trading platform aesthetics.

## 🏗️ Architecture

```mermaid
flowchart LR
    CG["CoinGecko API (/coins/markets)"] -->|"Extract + Retry/Backoff"| EX["extract.py"]
    EX -->|"Raw JSON Logs"| LOGS[("data/extraction_logs/")]
    EX --> TR["transform.py (Clean + Volatility Score)"]
    TR --> LD["load.py (Parameterized UPSERT)"]
    LD --> DB[("PostgreSQL / Local SQLite")]
    AP["etl_pipeline.py (APScheduler / On-Demand Sync)"] --> EX
    DB --> AN["analysis.py (SQL Aggregations + Indicators)"]
    DB --> UI["dashboard.py (Streamlit + Plotly)"]
    AN --> UI
```

## ✨ Features

### 🔄 Advanced ETL Pipeline
- **Automated data extraction** from CoinGecko API (top 50 coins)
- **Smart transformation** with volatility score calculation
- **UPSERT operations** for efficient data loading
- **Retry mechanism** with exponential backoff (3 retries)
- **Rate limiting protection** (60-second wait if rate limited)
- **JSON logging** of all extractions
- **Scheduled execution** every 3 minutes via APScheduler

### 🎨 Stunning UI/UX
- **Dark theme** with neon accents
- **Animated gradient background**
- **Glassmorphism effects** (frosted glass cards)
- **Glowing KPI cards** with hover effects
- **Smooth transitions** and animations
- **Confetti effects** on data updates
- **Animated price ticker** at the top
- **Professional trading dashboard** look (TradingView-inspired)

### 📈 Comprehensive Analytics
- **Real-time market overview** with interactive charts
- **Top performers** (gainers, losers, by market cap, by volume)
- **Volatility analysis** with rankings and scatter plots
- **Technical indicators** (RSI, Moving Averages, MACD, Bollinger Bands)
- **Market dominance** visualization
- **Volume analysis** with bar charts
- **Portfolio tracker** with demo balance
- **Price alerts** system
- **Favorites/watchlist** functionality

### 🛠️ Technical Excellence
- **PostgreSQL with connection pooling**
- **Modular architecture** (separate files for each component)
- **Comprehensive error handling**
- **Type hints** and docstrings
- **Logging system** (ETL and dashboard logs)
- **Environment variables** for configuration
- **Docker containerization** ready
- **Cloud deployment** ready (Streamlit Cloud, Heroku, AWS)

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- PostgreSQL 15+
- pip or conda

### 1. Clone and Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/crypto-vision-pro.git
cd crypto-vision-pro

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Database Setup

```bash
# Create PostgreSQL database
createdb crypto_vision_db

# Or using psql
psql -U postgres -c "CREATE DATABASE crypto_vision_db;"

# Run schema
psql -U postgres -d crypto_vision_db -f sql/schema.sql
```

### 3. Configuration

```bash
# Copy environment template
cp .env.template .env

# Edit .env with your settings
nano .env
```

**Required environment variables:**
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=crypto_vision_db
DB_USER=postgres
DB_PASSWORD=your_password

COINGECKO_API_URL=https://api.coingecko.com/api/v3
COINGECKO_API_KEY=your_api_key  # Optional for higher rate limits
```

### 4. Run the Application

#### Option A: Run ETL Pipeline (Terminal 1)
```bash
# Run once
python src/etl_pipeline.py --run-once

# Or start automated scheduler
python src/etl_pipeline.py
```

#### Option B: Run Dashboard (Terminal 2)
```bash
streamlit run src/dashboard.py
```

#### Option C: Use Startup Script
```bash
# Make script executable
chmod +x start.sh

# Start both services
./start.sh
```

### 5. Access Dashboard

Open your browser and navigate to: **http://localhost:8501**

## 🐳 Docker Deployment

### Using Docker Compose (Recommended)

```bash
# Navigate to docker directory
cd docker

# Create environment file
cp .env.template .env
# Edit .env with your settings

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Services
- **Dashboard**: http://localhost:8501
- **PostgreSQL**: localhost:5432
- **PGAdmin** (optional): http://localhost:5050

### Manual Docker Build

```bash
# Build image
docker build -f docker/Dockerfile -t crypto-vision-pro .

# Run container
docker run -p 8501:8501 \
  -e DB_HOST=host.docker.internal \
  -e DB_PASSWORD=your_password \
  crypto-vision-pro
```

## 📁 Project Structure

```
crypto_vision_pro/
├── src/                      # Source code
│   ├── config.py            # Configuration management
│   ├── database.py          # Database connection & models
│   ├── extract.py           # CoinGecko API extraction
│   ├── transform.py         # Data transformation
│   ├── load.py              # Database loading
│   ├── etl_pipeline.py      # ETL orchestrator
│   ├── analysis.py          # Technical analysis
│   ├── utils.py             # Utility functions
│   └── dashboard.py         # Streamlit dashboard
├── sql/                      # SQL files
│   └── schema.sql           # Database schema
├── docker/                   # Docker configuration
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── .dockerignore
├── logs/                     # Log files
├── data/                     # Data files
│   ├── extraction_logs/     # ETL extraction logs
│   └── load_logs/           # ETL load logs
├── .env.template            # Environment template
├── requirements.txt         # Python dependencies
├── start.sh                 # Startup script
└── README.md                # This file
```

## 🔧 Configuration Options

### ETL Configuration
```env
ETL_INTERVAL_MINUTES=3          # ETL run interval
MAX_RETRIES=3                   # API retry attempts
RETRY_DELAY_SECONDS=5           # Delay between retries
RATE_LIMIT_WAIT_SECONDS=60      # Wait time when rate limited
COINS_PER_REQUEST=50            # Number of coins to fetch
```

### Dashboard Configuration
```env
DASHBOARD_REFRESH_SECONDS=30    # Auto-refresh interval
DASHBOARD_TITLE=CryptoVision Pro
DASHBOARD_PORT=8501
ENABLE_CONFETTI=true            # Enable confetti effects
```

### Database Configuration
```env
DB_POOL_SIZE=10                 # Connection pool size
DB_MAX_OVERFLOW=20              # Max overflow connections
```

## 📊 Dashboard Sections

### 1. Market Overview
- Interactive price charts (line/candlestick)
- Time range selector (1h, 24h, 7d, 30d)
- Market dominance pie chart
- Volume bar chart

### 2. Top Performers
- Top 10 gainers (24h)
- Top 10 losers (24h)
- Top 10 by market cap (with 🥇🥈🥉 medals)
- Top 10 by volume

### 3. Volatility Analysis
- Volatility ranking bar chart
- Volume vs Price Change scatter plot
- Bubble size = market cap

### 4. Advanced Metrics
- Moving averages (MA7, MA30)
- RSI (Relative Strength Index)
- MACD indicator
- Bollinger Bands
- Support/Resistance levels

### 5. Live Data Table
- Sortable, searchable table
- 50 coins with pagination
- Color-coded changes (green/red)
- Export to CSV

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `R` | Refresh data |
| `F` | Add to favorites |
| `C` | Compare coins |
| `E` | Export to CSV |

## 🌐 Cloud Deployment

### Streamlit Cloud

1. Push code to GitHub (ensure `.env` is excluded by `.gitignore`).
2. Connect repository to [Streamlit Cloud](https://share.streamlit.io/) and set **Main file path** to `src/dashboard.py`.
3. Open **App Settings → Secrets** and add your `DATABASE_URL` (e.g., Neon/Supabase PostgreSQL) or `DB_TYPE = "sqlite"` and `COINGECKO_API_KEY`.
4. Deploy! The dashboard automatically syncs live CoinGecko data on-demand and on auto-refresh.

### Heroku

```bash
# Create Heroku app
heroku create crypto-vision-pro

# Add PostgreSQL addon
heroku addons:create heroku-postgresql:mini

# Set config vars
heroku config:set DB_HOST=...
heroku config:set DB_PASSWORD=...

# Deploy
git push heroku main
```

### AWS (ECS/Fargate)

See `docs/aws-deployment.md` for detailed instructions.

## 🧪 Testing

```bash
# Run tests
pytest tests/

# Run with coverage
pytest --cov=src tests/

# Code formatting
black src/

# Linting
flake8 src/

# Type checking
mypy src/
```

## 📝 API Reference

### CoinGecko API

The application uses the free tier of CoinGecko API:
- **Rate Limit**: 10-30 calls/minute
- **No API key required** (but recommended for higher limits)
- **Documentation**: https://www.coingecko.com/en/api

### Database Schema

See `sql/schema.sql` for complete schema definition.

**Main Tables:**
- `crypto_market` - Market data for all coins
- `price_alerts` - User price alerts
- `portfolio` - Portfolio holdings
- `favorite_coins` - User favorites
- `etl_logs` - ETL execution logs

## 🔍 Troubleshooting

### Database Connection Issues
```bash
# Test connection
python -c "from src.database import db_manager; print(db_manager.test_connection())"

# Check PostgreSQL status
sudo service postgresql status

# View logs
tail -f logs/etl.log
tail -f logs/dashboard.log
```

### Rate Limiting
If you see "Rate limited" errors:
1. Wait 60 seconds between requests
2. Get a free API key from CoinGecko
3. Add to `.env`: `COINGECKO_API_KEY=your_key`

### ETL Not Running
```bash
# Check if ETL is running
ps aux | grep etl_pipeline

# Run manually with debug
python src/etl_pipeline.py --run-once --limit 10
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see [LICENSE](LICENSE) file.

## 🙏 Acknowledgments

- [CoinGecko](https://www.coingecko.com/) for cryptocurrency data
- [Streamlit](https://streamlit.io/) for the amazing dashboard framework
- [Plotly](https://plotly.com/) for interactive visualizations
- [PostgreSQL](https://www.postgresql.org/) for reliable data storage

## 📞 Support

For support, email support@cryptovision.pro or open an issue on GitHub.

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/Muhammad-Muneeb-Ai"><strong>Muhammad Muneeb</strong></a> — <strong>AI Engineer</strong>
</p>
