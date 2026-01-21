"""Database migration scripts."""

MIGRATION_001_INITIAL_SCHEMA = """
-- Create enum types
DO $$ BEGIN
    CREATE TYPE asset_type_enum AS ENUM ('stock', 'etf', 'commodity');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE list_status_enum AS ENUM ('active', 'delisted', 'suspended');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE job_status_enum AS ENUM ('running', 'completed', 'failed', 'partial');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE ticker_status_enum AS ENUM ('pending', 'active', 'failed', 'delisted');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Assets table
CREATE TABLE IF NOT EXISTS assets (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(500),
    asset_type VARCHAR(20) NOT NULL,
    exchange VARCHAR(20) NOT NULL,
    currency VARCHAR(10) DEFAULT 'USD',
    country VARCHAR(10) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    sector VARCHAR(100),
    industry VARCHAR(200),
    market_cap BIGINT,
    list_status VARCHAR(10) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_assets_ticker ON assets(ticker);
CREATE INDEX IF NOT EXISTS idx_assets_type ON assets(asset_type, exchange);
CREATE INDEX IF NOT EXISTS idx_assets_country ON assets(country, exchange);
CREATE INDEX IF NOT EXISTS idx_assets_active ON assets(is_active);

-- Daily prices table
CREATE TABLE IF NOT EXISTS daily_prices (
    id SERIAL PRIMARY KEY,
    asset_id INTEGER NOT NULL REFERENCES assets(id),
    price_date DATE NOT NULL,
    open_price DECIMAL(18,6),
    high_price DECIMAL(18,6),
    low_price DECIMAL(18,6),
    close_price DECIMAL(18,6),
    adjusted_close DECIMAL(18,6),
    volume BIGINT,
    trading_volume DECIMAL(20,2),
    dividend_amount DECIMAL(12,6) DEFAULT 0,
    split_ratio DECIMAL(8,4) DEFAULT 1,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(asset_id, price_date)
);

CREATE INDEX IF NOT EXISTS idx_daily_prices_asset_date ON daily_prices(asset_id, price_date);
CREATE INDEX IF NOT EXISTS idx_daily_prices_date ON daily_prices(price_date);

-- ETL jobs table
CREATE TABLE IF NOT EXISTS etl_jobs (
    id SERIAL PRIMARY KEY,
    job_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL,
    start_time TIMESTAMP DEFAULT NOW(),
    end_time TIMESTAMP,
    records_processed INTEGER DEFAULT 0,
    records_inserted INTEGER DEFAULT 0,
    records_failed INTEGER DEFAULT 0,
    error_summary TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_etl_jobs_type_status ON etl_jobs(job_type, status);
CREATE INDEX IF NOT EXISTS idx_etl_jobs_start_time ON etl_jobs(start_time DESC);

-- Ticker status table
CREATE TABLE IF NOT EXISTS ticker_status (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) UNIQUE NOT NULL,
    asset_id INTEGER REFERENCES assets(id),
    last_price_date DATE,
    last_success TIMESTAMP,
    last_attempt TIMESTAMP,
    consecutive_failures INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'pending',
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS idx_ticker_status_ticker ON ticker_status(ticker);
CREATE INDEX IF NOT EXISTS idx_ticker_status_status ON ticker_status(status);
"""

MIGRATION_002_ADD_PARTITIONS = """
-- Example partition creation for US and AU markets
CREATE TABLE IF NOT EXISTS daily_prices_us PARTITION OF daily_prices
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');

CREATE TABLE IF NOT EXISTS daily_prices_au PARTITION OF daily_prices
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
"""

MIGRATION_003_ADD_METADATA = """
-- Add metadata columns for better tracking
ALTER TABLE assets ADD COLUMN IF NOT EXISTS yahoo_symbol VARCHAR(20);
ALTER TABLE assets ADD COLUMN IF NOT EXISTS morningstar_id VARCHAR(50);
ALTER TABLE daily_prices ADD COLUMN IF NOT EXISTS source VARCHAR(50) DEFAULT 'yfinance';
ALTER TABLE etl_jobs ADD COLUMN IF NOT EXISTS chunk_info VARCHAR(100);
ALTER TABLE etl_jobs ADD COLUMN IF NOT EXISTS execution_time_ms INTEGER;
"""
