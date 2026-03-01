CREATE SCHEMA IF NOT EXISTS wh;

-- Dimensions
CREATE TABLE IF NOT EXISTS wh.dim_date (
    date_id DATE PRIMARY KEY,
    year INT NOT NULL,
    quarter INT NOT NULL,
    month INT NOT NULL,
    day INT NOT NULL
);

CREATE TABLE IF NOT EXISTS wh.dim_company (
    company_id TEXT PRIMARY KEY,
    company_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS wh.dim_cost_center (
    cost_center_id TEXT PRIMARY KEY,
    cost_center TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS wh.dim_product (
    product_id TEXT PRIMARY KEY,
    product_name TEXT NOT NULL
);

-- Facts
CREATE TABLE IF NOT EXISTS wh.fact_finance_daily (
    event_id TEXT PRIMARY KEY,
    date_id DATE NOT NULL REFERENCES wh.dim_date(date_id),
    company_id TEXT NOT NULL REFERENCES wh.dim_company(company_id),
    cost_center_id TEXT NOT NULL REFERENCES wh.dim_cost_center(cost_center_id),
    product_id TEXT NOT NULL REFERENCES wh.dim_product(product_id),

    revenue NUMERIC(18, 2) NOT NULL,
    cogs NUMERIC(18, 2) NOT NULL,
    opex NUMERIC(18, 2) NOT NULL,

    -- variance components (manufacturing-ish)
    price_var NUMERIC(18, 2) NOT NULL,
    usage_var NUMERIC(18, 2) NOT NULL,
    mix_var NUMERIC(18, 2),

    anomaly_flag BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_fact_date ON wh.fact_finance_daily(date_id);
CREATE INDEX IF NOT EXISTS idx_fact_company ON wh.fact_finance_daily(company_id);