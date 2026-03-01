from .types import AgentResult

class AnomalyAgent:
    name = "anomaly_detection"

    def run(self, kpi_rows) -> AgentResult:
        # Simple heuristic: flag quarters where total_variance is unusually high vs median
        if not kpi_rows:
            return AgentResult(self.name, {"flagged_quarters": []}, "No data.")

        vals = [float(r["total_variance"]) for r in kpi_rows if r["total_variance"] is not None]
        if not vals:
            return AgentResult(self.name, {"flagged_quarters": []}, "No variance values.")

        median = sorted(vals)[len(vals)//2]
        flagged = [r for r in kpi_rows if r["total_variance"] is not None and float(r["total_variance"]) > 1.6 * median]
        return AgentResult(self.name, {"median_variance": median, "flagged_quarters": flagged})