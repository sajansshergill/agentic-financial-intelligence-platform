import os
import uuid
import numpy as np
import pandas as pd
from datetime import date, timedelta

def make_dates(start: date, end: date) -> pd.DataFrame:
    days = (end - start).days + 1
    rows = []
    for i in range(days):
        d = start + timedelta(days=i)
        rows.append({
            "date_id": d,
            "year": d.year,
            "quarter": (d.month - 1)//3 + 1,
            "month": d.month,
            "day": d.day
        })
    return pd.DataFrame(rows)

def generate_finance_daily(
    start="2024-01-01",
    end="2025-12-31",
    n_companies=3,
    n_cost_centers=6,
    n_products=8,
    seed=7
) -> dict:
    rng = np.random.default_rng(seed)

    start_d = pd.to_datetime(start).date()
    end_d = pd.to_datetime(end).date()

    dim_date = make_dates(start_d, end_d)

    dim_company = pd.DataFrame([{
        "company_id": f"C{i+1}",
        "company_name": f"FortuneCo {i+1}"
    } for i in range(n_companies)])

    dim_cost_center = pd.DataFrame([{
        "cost_center_id": f"CC{i+1}",
        "cost_center": f"CostCenter {i+1}"
    } for i in range(n_cost_centers)])

    dim_product = pd.DataFrame([{
        "product_id": f"P{i+1}",
        "product_name": f"Product {i+1}"
    } for i in range(n_products)])

    # Create fact rows
    dates = dim_date["date_id"].tolist()
    rows = []

    # Seasonality + trend
    for d in dates:
        doy = pd.Timestamp(d).dayofyear
        seasonal = 1.0 + 0.10 * np.sin(2*np.pi * doy / 365.25)
        trend = 1.0 + 0.0006 * (pd.Timestamp(d) - pd.Timestamp(start_d)).days

        for c in dim_company["company_id"]:
            for cc in dim_cost_center["cost_center_id"]:
                # sample subset of products each day to keep size reasonable
                prods = rng.choice(dim_product["product_id"], size=min(3, n_products), replace=False)
                for p in prods:
                    base_rev = rng.normal(12000, 2500)
                    revenue = max(1500, base_rev * seasonal * trend)

                    # cogs/opex correlated with revenue + noise
                    cogs = max(500, revenue * rng.uniform(0.45, 0.70))
                    opex = max(200, revenue * rng.uniform(0.10, 0.22))

                    # variance components
                    price_var = rng.normal(0, revenue * 0.01)
                    usage_var = rng.normal(0, revenue * 0.012)
                    mix_var = rng.normal(0, revenue * 0.008)

                    rows.append({
                        "event_id": str(uuid.uuid4()),
                        "date_id": d,
                        "company_id": c,
                        "cost_center_id": cc,
                        "product_id": p,
                        "revenue": round(revenue, 2),
                        "cogs": round(cogs, 2),
                        "opex": round(opex, 2),
                        "price_var": round(price_var, 2),
                        "usage_var": round(usage_var, 2),
                        "mix_var": round(mix_var, 2),
                        "anomaly_flag": False
                    })

    fact = pd.DataFrame(rows)

    # Inject anomalies: random spikes in cogs/opex + variance
    n_anom = max(10, int(0.002 * len(fact)))
    idx = rng.choice(fact.index, size=n_anom, replace=False)
    fact.loc[idx, "cogs"] *= rng.uniform(1.25, 1.60, size=n_anom)
    fact.loc[idx, "opex"] *= rng.uniform(1.15, 1.45, size=n_anom)
    fact.loc[idx, "usage_var"] *= rng.uniform(2.0, 4.0, size=n_anom)
    fact.loc[idx, "anomaly_flag"] = True

    # Add messiness: missing values in a small fraction
    miss_idx = rng.choice(fact.index, size=max(20, int(0.001 * len(fact))), replace=False)
    fact.loc[miss_idx, "mix_var"] = np.nan

    return {
        "dim_date": dim_date,
        "dim_company": dim_company,
        "dim_cost_center": dim_cost_center,
        "dim_product": dim_product,
        "fact_finance_daily": fact
    }

if __name__ == "__main__":
    os.makedirs("data/processed", exist_ok=True)
    out = generate_finance_daily()
    out["dim_date"].to_csv("data/processed/dim_date.csv", index=False)
    out["dim_company"].to_csv("data/processed/dim_company.csv", index=False)
    out["dim_cost_center"].to_csv("data/processed/dim_cost_center.csv", index=False)
    out["dim_product"].to_csv("data/processed/dim_product.csv", index=False)
    out["fact_finance_daily"].to_csv("data/processed/fact_finance_daily.csv", index=False)
    print("✅ Wrote CSVs to data/processed/")