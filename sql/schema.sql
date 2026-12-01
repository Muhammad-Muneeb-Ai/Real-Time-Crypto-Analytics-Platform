-- CryptoVision Pro - Database Schema
-- PostgreSQL database schema for cryptocurrency analytics

-- Create database (run as superuser)
-- CREATE DATABASE crypto_vision_db;

-- Connect to database
-- \c crypto_vision_db;

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Main table: cryptocurrency market data
CREATE TABLE IF NOT EXISTS crypto_market (
    id SERIAL PRIMARY KEY,
    coin_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    name TEXT NOT NULL,
    current_price FLOAT,
    market_cap BIGINT,
    total_volume BIGINT,
    price_change_24h FLOAT,
    price_change_percentage_24h FLOAT,
    market_cap_rank INTEGER,
    circulating_supply FLOAT,
    total_supply FLOAT,
    ath FLOAT,  -- All-time high
    ath_change_percentage FLOAT,
    atl FLOAT,  -- All-time low
    last_updated TIMESTAMP,
    volatility_score FLOAT,
    extracted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_crypto_market_coin_id 
    ON crypto_market(coin_id);

CREATE INDEX IF NOT EXISTS idx_crypto_market_extracted_at 
    ON crypto_market(extracted_at);

CREATE INDEX IF NOT EXISTS idx_crypto_market_coin_extracted 
    ON crypto_market(coin_id, extracted_at);

CREATE INDEX IF NOT EXISTS idx_crypto_market_market_cap_rank 
    ON crypto_market(market_cap_rank);

CREATE INDEX IF NOT EXISTS idx_crypto_market_symbol 
    ON crypto_market(symbol);

-- Price alerts table
CREATE TABLE IF NOT EXISTS price_alerts (
    id SERIAL PRIMARY KEY,
    coin_id TEXT NOT NULL,
    target_price FLOAT NOT NULL,
    condition TEXT NOT NULL CHECK (condition IN ('above', 'below')),
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    triggered_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_price_alerts_coin_id 
    ON price_alerts(coin_id);

CREATE INDEX IF NOT EXISTS idx_price_alerts_active 
    ON price_alerts(is_active);

-- Portfolio holdings table
CREATE TABLE IF NOT EXISTS portfolio (
    id SERIAL PRIMARY KEY,
    coin_id TEXT NOT NULL UNIQUE,
    symbol TEXT NOT NULL,
    quantity FLOAT NOT NULL DEFAULT 0,
    avg_buy_price FLOAT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_portfolio_coin_id 
    ON portfolio(coin_id);

-- Favorite coins table
CREATE TABLE IF NOT EXISTS favorite_coins (
    id SERIAL PRIMARY KEY,
    coin_id TEXT NOT NULL UNIQUE,
    symbol TEXT NOT NULL,
    name TEXT NOT NULL,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_favorite_coins_coin_id 
    ON favorite_coins(coin_id);

-- ETL logs table
CREATE TABLE IF NOT EXISTS etl_logs (
    id SERIAL PRIMARY KEY,
    run_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL,
    records_processed INTEGER DEFAULT 0,
    records_inserted INTEGER DEFAULT 0,
    records_updated INTEGER DEFAULT 0,
    error_message TEXT,
    execution_time_seconds FLOAT
);

CREATE INDEX IF NOT EXISTS idx_etl_logs_timestamp 
    ON etl_logs(run_timestamp);

CREATE INDEX IF NOT EXISTS idx_etl_logs_status 
    ON etl_logs(status);

-- Market summary cache table
CREATE TABLE IF NOT EXISTS market_summary_cache (
    id SERIAL PRIMARY KEY,
    total_market_cap BIGINT,
    total_volume BIGINT,
    btc_dominance FLOAT,
    active_coins INTEGER,
    avg_change_24h FLOAT,
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Functions

-- Function to get latest data for a coin
CREATE OR REPLACE FUNCTION get_latest_coin_data(p_coin_id TEXT)
RETURNS TABLE (
    coin_id TEXT,
    symbol TEXT,
    name TEXT,
    current_price FLOAT,
    market_cap BIGINT,
    total_volume BIGINT,
    price_change_percentage_24h FLOAT,
    extracted_at TIMESTAMP
) AS $$
BEGIN
    RETURN QUERY
    SELECT c.coin_id, c.symbol, c.name, c.current_price, 
           c.market_cap, c.total_volume, c.price_change_percentage_24h, c.extracted_at
    FROM crypto_market c
    WHERE c.coin_id = p_coin_id
    ORDER BY c.extracted_at DESC
    LIMIT 1;
END;
$$ LANGUAGE plpgsql;

-- Function to get top performers
CREATE OR REPLACE FUNCTION get_top_performers(
    p_limit INTEGER DEFAULT 10,
    p_order TEXT DEFAULT 'DESC'
)
RETURNS TABLE (
    coin_id TEXT,
    symbol TEXT,
    name TEXT,
    current_price FLOAT,
    price_change_percentage_24h FLOAT
) AS $$
BEGIN
    IF p_order = 'DESC' THEN
        RETURN QUERY
        SELECT c.coin_id, c.symbol, c.name, c.current_price, c.price_change_percentage_24h
        FROM crypto_market c
        WHERE c.extracted_at = (SELECT MAX(extracted_at) FROM crypto_market)
        ORDER BY c.price_change_percentage_24h DESC
        LIMIT p_limit;
    ELSE
        RETURN QUERY
        SELECT c.coin_id, c.symbol, c.name, c.current_price, c.price_change_percentage_24h
        FROM crypto_market c
        WHERE c.extracted_at = (SELECT MAX(extracted_at) FROM crypto_market)
        ORDER BY c.price_change_percentage_24h ASC
        LIMIT p_limit;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Function to clean up old data
CREATE OR REPLACE FUNCTION cleanup_old_data(p_days INTEGER DEFAULT 30)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM crypto_market
    WHERE extracted_at < CURRENT_TIMESTAMP - INTERVAL '1 day' * p_days;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    
    -- Clean up old ETL logs
    DELETE FROM etl_logs
    WHERE run_timestamp < CURRENT_TIMESTAMP - INTERVAL '1 day' * p_days;
    
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Trigger to update portfolio updated_at
CREATE OR REPLACE FUNCTION update_portfolio_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trigger_update_portfolio ON portfolio;
CREATE TRIGGER trigger_update_portfolio
    BEFORE UPDATE ON portfolio
    FOR EACH ROW
    EXECUTE FUNCTION update_portfolio_timestamp();

-- Views

-- View: Latest market data
CREATE OR REPLACE VIEW v_latest_market_data AS
SELECT *
FROM crypto_market
WHERE extracted_at = (SELECT MAX(extracted_at) FROM crypto_market);

-- View: Market summary
CREATE OR REPLACE VIEW v_market_summary AS
SELECT 
    COUNT(*) as total_coins,
    SUM(market_cap) as total_market_cap,
    SUM(total_volume) as total_volume,
    AVG(price_change_percentage_24h) as avg_change_24h,
    MAX(extracted_at) as last_updated
FROM v_latest_market_data;

-- View: Top 10 by market cap
CREATE OR REPLACE VIEW v_top_10_market_cap AS
SELECT *
FROM v_latest_market_data
ORDER BY market_cap_rank ASC
LIMIT 10;

-- Sample data (optional, for testing)
-- Uncomment to insert sample data
/*
INSERT INTO crypto_market (
    coin_id, symbol, name, current_price, market_cap, total_volume,
    price_change_24h, price_change_percentage_24h, market_cap_rank,
    circulating_supply, total_supply, ath, ath_change_percentage, atl,
    last_updated, volatility_score, extracted_at
) VALUES 
('bitcoin', 'BTC', 'Bitcoin', 45000.00, 850000000000, 25000000000,
 500.00, 1.12, 1, 19000000, 21000000, 69000, -34.8, 67.81,
 CURRENT_TIMESTAMP, 12500.00, CURRENT_TIMESTAMP),
('ethereum', 'ETH', 'Ethereum', 3000.00, 350000000000, 15000000000,
 50.00, 1.67, 2, 120000000, 120000000, 4800, -37.5, 0.43,
 CURRENT_TIMESTAMP, 7500.00, CURRENT_TIMESTAMP);
*/
