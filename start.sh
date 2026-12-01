#!/bin/bash

# CryptoVision Pro - Startup Script
# Starts both ETL pipeline and Dashboard

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check if virtual environment exists
if [ -d "venv" ]; then
    print_status "Activating virtual environment..."
    source venv/bin/activate 2>/dev/null || source venv/Scripts/activate 2>/dev/null
else
    print_warning "Virtual environment not found. Using system Python."
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_warning ".env file not found. Creating from template..."
    cp .env.template .env
    print_warning "Please edit .env file with your database credentials before running."
    exit 1
fi

# Load environment variables
export $(grep -v '^#' .env | xargs) 2>/dev/null || true

# Create necessary directories
mkdir -p logs data/extraction_logs data/load_logs

# Function to cleanup processes on exit
cleanup() {
    print_status "Shutting down services..."
    if [ -n "$ETL_PID" ]; then
        kill $ETL_PID 2>/dev/null || true
    fi
    if [ -n "$DASHBOARD_PID" ]; then
        kill $DASHBOARD_PID 2>/dev/null || true
    fi
    print_success "Services stopped."
    exit 0
}

# Set trap for cleanup
trap cleanup SIGINT SIGTERM

# Check database connection
print_status "Checking database connection..."
python -c "
import sys
sys.path.insert(0, 'src')
from database import db_manager
if db_manager.test_connection():
    print('Database connection successful!')
    sys.exit(0)
else:
    print('Database connection failed!')
    sys.exit(1)
" || {
    print_error "Database connection failed. Please check your .env configuration."
    exit 1
}

# Create database tables
print_status "Creating database tables..."
python -c "
import sys
sys.path.insert(0, 'src')
from database import db_manager
db_manager.create_tables()
print('Database tables created!')
"

print_success "Environment setup complete!"
echo ""

# Menu
echo "=================================="
echo "   CryptoVision Pro - Launcher"
echo "=================================="
echo ""
echo "Select mode:"
echo "1) Run ETL Pipeline only"
echo "2) Run Dashboard only"
echo "3) Run both (ETL + Dashboard)"
echo "4) Run ETL once (single execution)"
echo "5) Test ETL (skip database load)"
echo "6) Clean up old data"
echo "7) Exit"
echo ""
read -p "Enter choice [1-7]: " choice

case $choice in
    1)
        print_status "Starting ETL Pipeline..."
        python src/etl_pipeline.py &
        ETL_PID=$!
        print_success "ETL Pipeline started (PID: $ETL_PID)"
        print_status "Press Ctrl+C to stop"
        wait $ETL_PID
        ;;
    
    2)
        print_status "Starting Dashboard..."
        streamlit run src/dashboard.py --server.port=${DASHBOARD_PORT:-8501} &
        DASHBOARD_PID=$!
        sleep 3
        print_success "Dashboard started at http://localhost:${DASHBOARD_PORT:-8501}"
        print_status "Press Ctrl+C to stop"
        wait $DASHBOARD_PID
        ;;
    
    3)
        print_status "Starting ETL Pipeline..."
        python src/etl_pipeline.py &
        ETL_PID=$!
        print_success "ETL Pipeline started (PID: $ETL_PID)"
        
        sleep 2
        
        print_status "Starting Dashboard..."
        streamlit run src/dashboard.py --server.port=${DASHBOARD_PORT:-8501} &
        DASHBOARD_PID=$!
        sleep 3
        print_success "Dashboard started at http://localhost:${DASHBOARD_PORT:-8501}"
        
        echo ""
        echo "=================================="
        print_success "Both services are running!"
        echo "=================================="
        echo "ETL Pipeline PID: $ETL_PID"
        echo "Dashboard PID: $DASHBOARD_PID"
        echo ""
        print_status "Press Ctrl+C to stop all services"
        
        # Wait for both processes
        wait
        ;;
    
    4)
        print_status "Running ETL once..."
        python src/etl_pipeline.py --run-once
        print_success "ETL execution complete!"
        ;;
    
    5)
        print_status "Testing ETL (no database load)..."
        python src/etl_pipeline.py --run-once --skip-load --limit 10
        print_success "ETL test complete!"
        ;;
    
    6)
        print_status "Cleaning up old data..."
        python src/etl_pipeline.py --cleanup
        print_success "Cleanup complete!"
        ;;
    
    7)
        print_status "Exiting..."
        exit 0
        ;;
    
    *)
        print_error "Invalid choice"
        exit 1
        ;;
esac
