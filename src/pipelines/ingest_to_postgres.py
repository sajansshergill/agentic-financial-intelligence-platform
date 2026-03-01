import pandas as pd
from sqlalchemy import create_engine
from src.db.config import DB_URL

TABLE_MAP = {
    "dim_date": ("wh", "dim_date"),
    "dim_company": ("wh", "dim_company"),
    "dim_cost_center": ("wh", "dim_cost_center"),
    "dim_product": ("wh", "dim_product"),
    "fact_finance_daily": ("wh", "fact_finance_daily"),
}

def load_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    return df

def ingest():
    engine = create_engine(DB_URL, future=True)

    for name, (schema, table) in TABLE_MAP.items():
        path = f"data/processed/{name}.csv"
        df = load_csv(path)

        # Handle NaNs for numeric columns (keep as NULL in DB)
        df.to_sql(table, engine, schema=schema, if_exists="append", index=False, method="multi")
        print(f"✅ Ingested {len(df):,} rows into {schema}.{table}")

if __name__ == "__main__":
    ingest()