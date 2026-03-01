from typing import Optional, Dict, Any
from src.db.client import DBClient
from .types import AgentResult

class RootCauseAgent:
    name = "root_cause"

    def __init__(self, db: Optional[DBClient] = None):
        self.db = db or DBClient.from_env()

    def qoq_cost_delta(self, quarter_start: str) -> AgentResult:
        """
        Compare total cost (COGS+OPEX) in the given quarter vs the previous quarter,
        then provide top cost_center/product contributors.
        """
        prev_q_sql = "SELECT (:q ::date - interval '3 months') ::date AS prev_q;"
        prev_q = self.db.run(prev_q_sql, {"q": quarter_start})[0]["prev_q"]

        total_sql = """
        WITH cur AS (
          SELECT SUM(cogs + opex) AS total_cost
          FROM wh.fact_finance_daily
          WHERE date_id >= :q AND date_id < (:q ::date + interval '3 months')
        ),
        prev AS (
          SELECT SUM(cogs + opex) AS total_cost
          FROM wh.fact_finance_daily
          WHERE date_id >= :prev_q AND date_id < (:prev_q ::date + interval '3 months')
        )
        SELECT
          :q ::date AS quarter_start,
          :prev_q ::date AS prev_quarter_start,
          COALESCE((SELECT total_cost FROM cur),0) AS cur_total_cost,
          COALESCE((SELECT total_cost FROM prev),0) AS prev_total_cost,
          COALESCE((SELECT total_cost FROM cur),0) - COALESCE((SELECT total_cost FROM prev),0) AS delta_cost;
        """
        totals = self.db.run(total_sql, {"q": quarter_start, "prev_q": prev_q})[0]

        drill_sql = """
        WITH cur AS (
          SELECT
            cost_center_id,
            product_id,
            SUM(cogs + opex) AS total_cost,
            SUM(price_var) AS price_var,
            SUM(usage_var) AS usage_var,
            SUM(mix_var) AS mix_var
          FROM wh.fact_finance_daily
          WHERE date_id >= :q AND date_id < (:q ::date + interval '3 months')
          GROUP BY 1,2
        ),
        prev AS (
          SELECT
            cost_center_id,
            product_id,
            SUM(cogs + opex) AS total_cost
          FROM wh.fact_finance_daily
          WHERE date_id >= :prev_q AND date_id < (:prev_q ::date + interval '3 months')
          GROUP BY 1,2
        )
        SELECT
          cur.cost_center_id,
          cur.product_id,
          cur.total_cost AS cur_total_cost,
          COALESCE(prev.total_cost, 0) AS prev_total_cost,
          (cur.total_cost - COALESCE(prev.total_cost, 0)) AS delta_cost,
          cur.price_var,
          cur.usage_var,
          cur.mix_var
        FROM cur
        LEFT JOIN prev USING (cost_center_id, product_id)
        ORDER BY delta_cost DESC
        LIMIT 10;
        """
        drivers = self.db.run(drill_sql, {"q": quarter_start, "prev_q": prev_q})

        return AgentResult(self.name, {"totals": totals, "top_drivers": drivers})