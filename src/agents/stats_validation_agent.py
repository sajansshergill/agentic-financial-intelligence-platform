from typing import Optional

from scipy import stats

from src.db.client import DBClient
from .types import AgentResult


class StatsValidationAgent:
    name = "stats_validation"

    def __init__(self, db: Optional[DBClient] = None):
        self.db = db or DBClient.from_env()

    def welch_ttest_qoq(self, cur_q: str, prev_q: str) -> AgentResult:
        """
        Welch t-test comparing daily costs in current quarter vs previous quarter.
        Returns p_value and whether the QoQ cost difference is statistically significant.
        """
        sql = """
        WITH cur AS (
          SELECT date_id, SUM(cogs + opex) AS daily_cost
          FROM wh.fact_finance_daily
          WHERE date_id >= :q AND date_id < (:q ::date + interval '3 months')
          GROUP BY date_id
        ),
        prev AS (
          SELECT date_id, SUM(cogs + opex) AS daily_cost
          FROM wh.fact_finance_daily
          WHERE date_id >= :prev_q AND date_id < (:prev_q ::date + interval '3 months')
          GROUP BY date_id
        )
        SELECT 'cur' AS quarter, daily_cost FROM cur
        UNION ALL
        SELECT 'prev' AS quarter, daily_cost FROM prev
        """
        rows = self.db.run(sql, {"q": cur_q, "prev_q": prev_q})

        cur_costs = [float(r["daily_cost"]) for r in rows if r["quarter"] == "cur"]
        prev_costs = [float(r["daily_cost"]) for r in rows if r["quarter"] == "prev"]

        if len(cur_costs) < 2 or len(prev_costs) < 2:
            return AgentResult(
                self.name,
                {
                    "p_value": None,
                    "significant": False,
                    "interpretation": "Insufficient daily data for Welch t-test.",
                },
            )

        stat, p_value = stats.ttest_ind(cur_costs, prev_costs, equal_var=False)
        significant = p_value < 0.05
        interpretation = (
            f"QoQ cost difference is {'statistically significant' if significant else 'not statistically significant'} "
            f"(p={p_value:.4f}, α=0.05)."
        )

        return AgentResult(
            self.name,
            {
                "p_value": float(p_value),
                "t_statistic": float(stat),
                "significant": significant,
                "cur_n": len(cur_costs),
                "prev_n": len(prev_costs),
                "interpretation": interpretation,
            },
        )
