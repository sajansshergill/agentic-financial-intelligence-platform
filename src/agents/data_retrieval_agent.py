from typing import Dict, Any, Optional
from src.db.client import DBClient
from .types import AgentResult

class DataRetrievalAgent:
    name = "data_retrieval"

    def __init__(self, db: Optional[DBClient] = None):
        self.db = db or DBClient.from_env()

    def kpi_summary(self, start_date: str, end_date: str) -> AgentResult:
        sql = """
        SELECT
          date_trunc('quarter', date_id)::date AS quarter_start,
          SUM(revenue) AS revenue,
          SUM(cogs) AS cogs,
          SUM(opex) AS opex,
          SUM(price_var + usage_var + COALESCE(mix_var, 0)) AS total_variance,
          SUM(CASE WHEN anomaly_flag THEN 1 ELSE 0 END) AS anomaly_events
        FROM wh.fact_finance_daily
        WHERE date_id BETWEEN :start AND :end
        GROUP BY 1
        ORDER BY 1;
        """
        rows = self.db.run(sql, {"start": start_date, "end": end_date})
        return AgentResult(self.name, {"kpi_by_quarter": rows})