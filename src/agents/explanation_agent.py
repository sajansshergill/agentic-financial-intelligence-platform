from .types import AgentResult

class ExplanationAgent:
    name = "explanation"

    def run(self, question: str, kpi_rows, anomaly_info, root_cause=None, stats_validation=None) -> AgentResult:
        """
        Produce an executive explanation. If root_cause is provided (QoQ delta + drivers),
        prioritize answering the user's QoQ cost question. Otherwise fall back to variance anomaly summary.
        """
        summary = {
            "question": question,
            "executive_summary": "",
            "key_findings": [],
            "recommended_actions": []
        }

        # Prefer QoQ root-cause narrative when available
        if root_cause and root_cause.get("totals"):
            t = root_cause["totals"]
            cur_q = t["quarter_start"]
            prev_q = t["prev_quarter_start"]
            delta = float(t["delta_cost"])
            cur_cost = float(t["cur_total_cost"])
            prev_cost = float(t["prev_total_cost"])

            pct = (delta / prev_cost * 100.0) if prev_cost else 0.0

            summary["key_findings"].append(
                f"{cur_q}: {cur_cost:,.2f} | {prev_q}: {prev_cost:,.2f} | Δ: {delta:,.2f} ({pct:.2f}%)"
            )

            summary["key_findings"].append(
                f"Quarter totals — Current: {cur_cost:,.2f} | Previous: {prev_cost:,.2f} | Δ: {delta:,.2f} ({pct:.2f}%)"
            )

            drivers = root_cause.get("top_drivers", []) or []
            if drivers:
                top3 = drivers[:3]
                top3_text = "; ".join(
                    [f"{d['cost_center_id']}/{d['product_id']} Δ {float(d['delta_cost']):,.2f}" for d in top3]
                )
                summary["key_findings"].append(f"Top cost drivers (QoQ): {top3_text}")

                # signal variance components for top driver 1 (if present)
                d0 = top3[0]
                pv = d0.get("price_var") if d0.get("price_var") is not None else 0.0
                uv = d0.get("usage_var") if d0.get("usage_var") is not None else 0.0
                mv = d0.get("mix_var") if d0.get("mix_var") is not None else 0.0
                summary["key_findings"].append(
                    f"Top driver variance components (CC/Product={d0['cost_center_id']}/{d0['product_id']}) — "
                    f"price_var={float(pv):,.2f}, usage_var={float(uv):,.2f}, mix_var={float(mv):,.2f}"
                )

            if stats_validation and stats_validation.get("p_value") is not None:
                summary["key_findings"].append(
                    f"Statistical validation: {stats_validation.get('interpretation', '')}"
                )

            summary["recommended_actions"].extend([
                "Drill into the top CC/Product pairs to identify operational changes (volume, scrap, supplier pricing, staffing).",
                "Validate whether the increase is one-off (anomalies) vs structural (shift in baseline) using weekly trend lines.",
                "Add automated alerts for QoQ cost deltas and cost-driver contribution thresholds."
            ])

            return AgentResult(self.name, summary)

        # Fallback: variance anomaly narrative
        flagged = anomaly_info.get("flagged_quarters", []) if anomaly_info else []
        med = anomaly_info.get("median_variance", None) if anomaly_info else None

        if not kpi_rows:
            summary["executive_summary"] = "No data available for the requested date range."
            return AgentResult(self.name, summary)

        if flagged:
            q = flagged[-1]
            summary["executive_summary"] = (
                f"Detected unusually high variance in quarter starting {q['quarter_start']}. "
                f"Total variance is materially above the historical baseline."
            )
            med_str = f"{med:.2f}" if med is not None else "N/A"
            summary["key_findings"].append(
                f"Baseline (median total variance): {med_str} | Flagged quarter total variance: {float(q['total_variance']):.2f}"
            )
            summary["key_findings"].append(
                f"Quarter aggregates — Revenue: {float(q['revenue']):.2f}, COGS: {float(q['cogs']):.2f}, Opex: {float(q['opex']):.2f}"
            )
            summary["key_findings"].append(
                f"Anomaly events recorded in quarter: {int(q['anomaly_events'])}"
            )
            summary["recommended_actions"].extend([
                "Drill into cost centers/products contributing most to variance in the flagged quarter.",
                "Validate data quality (missing mix_var, outliers) and confirm upstream pipeline stability.",
                "Set automated alerting thresholds for variance and anomaly_event rate."
            ])
        else:
            summary["executive_summary"] = "No quarters exceeded the anomaly threshold; variance appears within expected range."
            summary["recommended_actions"].append("Continue monitoring; consider tighter thresholds if business sensitivity is high.")

        return AgentResult(self.name, summary)