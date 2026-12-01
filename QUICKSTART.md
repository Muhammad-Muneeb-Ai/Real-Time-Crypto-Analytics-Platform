# CryptoVision Pro - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Setup Database
```bash
# Create PostgreSQL database
createdb crypto_vision_db

# Run schema
psql -U postgres -d crypto_vision_db -f sql/schema.sql
```

### Step 3: Configure Environment
```bash
cp .env.template .env
# Edit .env with your database password
```

### Step 4: Start the Application
```bash
# Option 1: Use the startup script
./start.sh

# Option 2: Manual start
# Terminal 1: Run ETL
python src/etl_pipeline.py --run-once

# Terminal 2: Run Dashboard
streamlit run src/dashboard.py
```

### Step 5: Open Dashboard
Navigate to: **http://localhost:8501**

---

## 🐳 Docker Quick Start

```bash
cd docker

# Start all services
docker-compose up -d

# Access dashboard
open http://localhost:8501
```

---

## 📁 Key Files

| File | Description |
|------|-------------|
| `src/dashboard.py` | Main Streamlit dashboard |
| `src/etl_pipeline.py` | ETL orchestrator |
| `src/database.py` | Database connection |
| `sql/schema.sql` | Database schema |
| `.env` | Configuration |

---

## 🔧 Common Commands

```bash
# Run ETL once
python src/etl_pipeline.py --run-once

# Test ETL (no database)
python src/etl_pipeline.py --run-once --skip-load

# Clean old data
python src/etl_pipeline.py --cleanup

# Export data
# Use the "Export to CSV" button in dashboard
```

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| Database connection failed | Check DB_PASSWORD in .env |
| Rate limited | Wait 60s or add COINGECKO_API_KEY |
| No data in dashboard | Run ETL pipeline first |
| Port 8501 in use | Change DASHBOARD_PORT in .env |

---

## 📞 Need Help?

- Check `README.md` for full documentation
- Review `logs/etl.log` for errors
- Open an issue on GitHub
