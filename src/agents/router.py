from typing import Dict, Any, Optional

from .data_retrieval_agent import DataRetrievalAgent
from .anomaly_agent import AnomalyAgent
from .explanation_agent import ExplanationAgent
from .root_cause_agent import RootCauseAgent
from .stats_validation_agent import StatsValidationAgent


class AgentRouter:
    def __init__(self):
        self.data_agent = DataRetrievalAgent()
        self.anomaly_agent = AnomalyAgent()
        self.explainer = ExplanationAgent()
        self.root_cause = RootCauseAgent()
        self.stats = StatsValidationAgent()

    def answer(self, question: str, start_date: str, end_date: str) -> Dict[str, Any]:
        # 1) KPI rollup
        data_res = self.data_agent.kpi_summary(start_date, end_date)
        kpi_rows = data_res.data.get("kpi_by_quarter", [])

        # 2) Variance anomaly (independent signal)
        anom_res = self.anomaly_agent.run(kpi_rows)

        # 3) QoQ root-cause (default: latest quarter in requested range)
        latest_q: Optional[str] = kpi_rows[-1]["quarter_start"] if kpi_rows else None

        root = None
        stats_out = None

        if latest_q:
            root = self.root_cause.qoq_cost_delta(str(latest_q)).data

            # 4) Statistical validation (Welch t-test) using the same quarters as root-cause
            totals = (root or {}).get("totals")
            if totals and totals.get("quarter_start") and totals.get("prev_quarter_start"):
                cur_q = str(totals["quarter_start"])
                prev_q = str(totals["prev_quarter_start"])
                stats_out = self.stats.welch_ttest_qoq(cur_q, prev_q).data

        # 5) Executive narrative (uses root + stats when available)
        exp_res = self.explainer.run(
            question,
            kpi_rows,
            anom_res.data,
            root_cause=root,
            stats_validation=stats_out
        )

        return {
            "data": data_res.data,
            "anomaly": anom_res.data,
            "root_cause": root,
            "stats_validation": stats_out,
            "explanation": exp_res.data,
        }