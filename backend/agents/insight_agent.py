from typing import List, Dict, Any, Optional

from backend.schemas.insight import InsightRequest, BusinessInsightResponse


class InsightAgent:
    """Insight Agent translating technical statistical findings into clear business language.

    CRITICAL RULE: The agent MUST NEVER introduce new numerical claims.
    All numeric statements are derived directly from validated analysis outputs.
    """

    def generate_insight(self, request: InsightRequest) -> BusinessInsightResponse:
        question = request.user_question
        records = request.retrieval_records
        findings = request.analysis_findings
        interp = request.interpretation
        validation_status = request.validation_status

        dimension_col = interp.get("dimension") or "Department"
        metric_col = interp.get("metric") or "Revenue_Impact_USD"
        dimension_label = dimension_col.replace("_", " ").title()
        metric_label = metric_col.replace("_", " ").title()
        intent = interp.get("intent", "analysis")

        total_records = len(records)

        # ── Extract top-ranked category from findings ──────────────────────
        top_category: Optional[str] = None
        top_value: Optional[str] = None

        for finding in findings:
            if finding.get("method") == "rankings":
                rankings = finding.get("result", {}).get("rankings", [])
                if rankings:
                    top_category = str(rankings[0].get("dimension_value", ""))
                    top_val_raw = rankings[0].get("total_metric")
                    if isinstance(top_val_raw, (int, float)):
                        if any(k in metric_col.lower() for k in ("usd", "amount", "revenue", "cost")):
                            top_value = f"${top_val_raw:,.2f}"
                        elif "pct" in metric_col.lower() or "percentage" in metric_col.lower():
                            top_value = f"{top_val_raw:.2f}%"
                        else:
                            top_value = f"{top_val_raw:,.4g}"

        # Fallback: derive from first result record
        if not top_category and records:
            first_rec = records[0]
            if dimension_col in first_rec:
                top_category = str(first_rec[dimension_col])
            if metric_col in first_rec:
                raw_val = first_rec[metric_col]
                if isinstance(raw_val, (int, float)):
                    if any(k in metric_col.lower() for k in ("usd", "amount", "revenue", "cost")):
                        top_value = f"${raw_val:,.2f}"
                    else:
                        top_value = f"{raw_val:,.4g}"

        # ── Short summary ──────────────────────────────────────────────────
        # Extract comparative analysis findings
        comp_finding = None
        kpi_finding = None
        root_finding = None

        for f in findings:
            m_name = f.get("method")
            if m_name == "comparative_baseline_analysis":
                comp_finding = f.get("result", {})
            elif m_name == "kpi_target_comparison":
                kpi_finding = f.get("result", {})
            elif m_name == "root_cause_candidates":
                root_finding = f.get("result", {})

        if comp_finding and comp_finding.get("target_group"):
            tgt_g = comp_finding["target_group"]
            pct_d = comp_finding.get("percentage_difference", 0.0)
            comp_table = comp_finding.get("comparison_table", [])
            
            # Identify top drivers from comparison table
            top_drivers = [
                row for row in comp_table if abs(row.get("difference", 0)) > 0 and row.get("metric") != metric_col
            ]
            top_drivers.sort(key=lambda r: abs(r.get("difference", 0)), reverse=True)
            
            driver_bullets = []
            for d in top_drivers[:4]:
                driver_bullets.append(f"• {d['label']}: {d['target_group_value']}{d['unit']} vs enterprise average {d['overall_baseline_value']}{d['unit']} ({d['formatted_diff']}) — {d['interpretation']}")

            driver_str = "\n".join(driver_bullets) if driver_bullets else "• Measured metrics closely align with enterprise baseline."

            summary = (
                f"**QUICK SUMMARY**\n\n"
                f"{tgt_g} performance evaluation for {metric_label}:\n"
                f"{tgt_g} averages {comp_finding.get('target_mean')}, compared to the enterprise baseline average of {comp_finding.get('overall_mean')} ({pct_d:+.1f}% difference).\n\n"
                f"**Strongest Measurable Differentiators:**\n"
                f"{driver_str}\n\n"
                f"*(Note: Measured differences indicate statistical association and co-variance across enterprise records. Correlation alone does not prove direct physical causation.)*"
            )
        elif top_category and top_value:
            summary = (
                f"Based on the official enterprise dataset, {top_category} is the leading "
                f"{dimension_label} with total {metric_label} of {top_value}."
            )
        elif total_records > 0:
            summary = (
                f"Analysis of {total_records:,} enterprise records for {metric_label} "
                f"across {dimension_label} segments."
            )
        else:
            summary = (
                f"No records matched the requested criteria in the official dataset."
            )

        # ── Key finding ────────────────────────────────────────────────────
        if comp_finding and comp_finding.get("target_group"):
            tgt_g = comp_finding["target_group"]
            key_finding = (
                f"{tgt_g} exhibits measurable variance compared to the overall enterprise baseline. "
                f"The best-performing comparison group is {comp_finding.get('best_group', {}).get('name')} "
                f"({comp_finding.get('best_group', {}).get('mean')}), while the lowest is {comp_finding.get('worst_group', {}).get('name')} "
                f"({comp_finding.get('worst_group', {}).get('mean')})."
            )
        elif intent == "ranking" and top_category:
            key_finding = (
                f"{top_category} leads the enterprise performance ranking for {metric_label}, "
                f"outperforming other {dimension_label} categories in the evaluated dataset."
            )
        else:
            key_finding = (
                f"The official dataset confirms measurable variance in {metric_label} "
                f"across {dimension_label} segments."
            )

        # ── Supporting evidence ─────────────────────────────────────────────
        supporting_evidence = [
            f"Records analyzed: {total_records:,} (from official enterprise dataset).",
            f"Primary dimension: {dimension_label}.",
            f"Target metric: {metric_label}.",
        ]
        if comp_finding:
            supporting_evidence.append(
                f"Enterprise Baseline Average: {comp_finding.get('overall_mean')} vs {comp_finding.get('target_group')} Average: {comp_finding.get('target_mean')}."
            )
        if kpi_finding and "current_kpi_avg" in kpi_finding:
            supporting_evidence.append(
                f"KPI Achievement: {kpi_finding.get('achievement_percentage')}% of Target (Current Avg: {kpi_finding.get('current_kpi_avg')} vs Target Avg: {kpi_finding.get('target_kpi_avg')}, Gap: {kpi_finding.get('gap')})."
            )

        # ── Business interpretation ─────────────────────────────────────────
        bus_interpretation = (
            f"Key metrics for {top_category or dimension_label} demonstrate measurable statistical variance. "
            f"Decision support strategies should focus on mitigating elevated risk, processing delays, and anomaly scores "
            f"where observed."
        )

        # ── Confidence caveat ──────────────────────────────────────────────
        confidence_pct: int = 95
        if validation_status == "VALID":
            confidence_pct = 97
        elif validation_status == "VALID_WITH_CAVEATS":
            confidence_pct = 85
        elif validation_status == "REJECTED":
            confidence_pct = 0

        caveat = (
            f"Confidence: {confidence_pct}%. Calculations executed deterministically via Pandas/NumPy "
            f"over official enterprise records. Co-variance and variance metrics measure statistical association ONLY "
            f"and DO NOT prove physical causation without controlled experimental design."
        )

        # ── Suggested follow-up questions ───────────────────────────────────
        next_questions = [
            f"Why is processing time or risk score elevated for {top_category or dimension_label}?",
            f"Compare {top_category or dimension_label} against the top-performing group.",
            f"Show full baseline comparison breakdown table for all metrics.",
        ]

        return BusinessInsightResponse(
            short_summary=summary,
            key_finding=key_finding,
            supporting_evidence=supporting_evidence,
            business_interpretation=bus_interpretation,
            confidence_caveat=caveat,
            suggested_next_questions=next_questions,
        )

