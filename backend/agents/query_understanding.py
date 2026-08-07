import re
from typing import List, Dict, Any, Optional

from backend.schemas.query_interpretation import QueryInterpretation, FilterSpec
from backend.schemas.dataset import SchemaResponse
from backend.services.dataset_service import DatasetService


class QueryUnderstandingAgent:
    """Agent that translates a natural-language question into a structured query.

    Only references REAL columns from the official hackathon dataset (200 000 rows, 37 cols).
    Returns a QueryInterpretation dict or {"status": "INSUFFICIENT_DATA"}.
    """

    # -----------------------------------------------------------------------
    # Official dataset columns (37 total) — updated to real schema
    # -----------------------------------------------------------------------
    OFFICIAL_NUMERIC_COLS = [
        "Num_Agents_Involved",
        "Query_Complexity_Score",
        "Input_Tokens",
        "Output_Tokens",
        "Processing_Time_Sec",
        "KPI_Current_Value",
        "KPI_Target_Value",
        "Deviation_Percentage",
        "Transaction_Amount_USD",
        "Revenue_Impact_USD",
        "Cost_Savings_Potential_USD",
        "Anomaly_Score",
        "Confidence_Score",
        "Data_Quality_Score",
        "Agent_Accuracy_Feedback",
    ]

    OFFICIAL_BOOLEAN_COLS = [
        "Anomaly_Detected",
        "SLA_Breached",
        "Requires_Human_Review",
    ]

    OFFICIAL_CATEGORICAL_COLS = [
        "Record_ID",
        "Department",
        "Business_Unit",
        "Region",
        "Data_Source_System",
        "Assigned_Agent",
        "Query_Type",
        "KPI_Metric_Name",
        "Root_Cause_Category",
        "Recommended_Action",
        "Priority_Level",
        "Risk_Level",
        "Escalation_Level",
        "Decision_Outcome",
        "Employee_ID_Handler",
        "Customer_Segment",
        "Report_Summary_Text",
    ]

    OFFICIAL_DATETIME_COLS = [
        "Transaction_Date",
        "Timestamp",
    ]

    ALL_COLUMNS = (
        OFFICIAL_NUMERIC_COLS
        + OFFICIAL_BOOLEAN_COLS
        + OFFICIAL_CATEGORICAL_COLS
        + OFFICIAL_DATETIME_COLS
    )

    # -----------------------------------------------------------------------
    # Synonym map — English phrase → real column name
    # -----------------------------------------------------------------------
    SYNONYM_MAP: Dict[str, str] = {
        # Metrics
        "revenue": "Revenue_Impact_USD",
        "revenue impact": "Revenue_Impact_USD",
        "cost saving": "Cost_Savings_Potential_USD",
        "cost savings": "Cost_Savings_Potential_USD",
        "savings": "Cost_Savings_Potential_USD",
        "transaction amount": "Transaction_Amount_USD",
        "amount": "Transaction_Amount_USD",
        "transaction value": "Transaction_Amount_USD",
        "processing time": "Processing_Time_Sec",
        "time": "Processing_Time_Sec",
        "processing speed": "Processing_Time_Sec",
        "anomaly score": "Anomaly_Score",
        "anomaly": "Anomaly_Score",
        "confidence": "Confidence_Score",
        "confidence score": "Confidence_Score",
        "accuracy": "Agent_Accuracy_Feedback",
        "agent accuracy": "Agent_Accuracy_Feedback",
        "quality": "Data_Quality_Score",
        "data quality": "Data_Quality_Score",
        "kpi current": "KPI_Current_Value",
        "kpi value": "KPI_Current_Value",
        "kpi target": "KPI_Target_Value",
        "deviation": "Deviation_Percentage",
        "complexity": "Query_Complexity_Score",
        "complexity score": "Query_Complexity_Score",
        "tokens": "Input_Tokens",
        "input tokens": "Input_Tokens",
        "output tokens": "Output_Tokens",
        "agents involved": "Num_Agents_Involved",
        "num agents": "Num_Agents_Involved",
        # Dimensions
        "department": "Department",
        "departments": "Department",
        "business unit": "Business_Unit",
        "business units": "Business_Unit",
        "unit": "Business_Unit",
        "region": "Region",
        "regions": "Region",
        "risk": "Risk_Level",
        "risk level": "Risk_Level",
        "priority": "Priority_Level",
        "priority level": "Priority_Level",
        "decision": "Decision_Outcome",
        "outcome": "Decision_Outcome",
        "escalation": "Escalation_Level",
        "query type": "Query_Type",
        "agent": "Assigned_Agent",
        "assigned agent": "Assigned_Agent",
        "data source": "Data_Source_System",
        "source system": "Data_Source_System",
        "customer segment": "Customer_Segment",
        "segment": "Customer_Segment",
        "kpi metric": "KPI_Metric_Name",
        "kpi": "KPI_Metric_Name",
        "root cause": "Root_Cause_Category",
        "action": "Recommended_Action",
        "recommended action": "Recommended_Action",
        # Booleans
        "anomaly detected": "Anomaly_Detected",
        "anomalies": "Anomaly_Detected",
        "sla breached": "SLA_Breached",
        "sla": "SLA_Breached",
        "sla breach": "SLA_Breached",
        "human review": "Requires_Human_Review",
        "requires human": "Requires_Human_Review",
        "review": "Requires_Human_Review",
        # Dates
        "date": "Transaction_Date",
        "transaction date": "Transaction_Date",
        "timestamp": "Timestamp",
    }

    # -----------------------------------------------------------------------
    # Known dimension values (for filter injection)
    # -----------------------------------------------------------------------
    KNOWN_DEPARTMENTS = [
        "Finance", "HR", "IT", "Legal", "Marketing",
        "Operations", "Procurement", "Sales", "Supply Chain",
    ]
    KNOWN_BUSINESS_UNITS = [
        "North America", "Europe", "Asia-Pacific", "Latin America", "Middle East & Africa",
    ]
    KNOWN_REGIONS = [
        "North America", "Europe", "Asia-Pacific", "Latin America",
        "Middle East & Africa", "Southeast Asia", "Sub-Saharan Africa",
    ]
    KNOWN_RISK_LEVELS = ["Low", "Medium", "High", "Critical"]
    KNOWN_PRIORITY_LEVELS = ["Low", "Medium", "High", "Critical"]
    KNOWN_DECISION_OUTCOMES = [
        "Auto-Resolved", "Escalated", "Human Review Required", "Pending",
    ]
    KNOWN_QUERY_TYPES = [
        "Anomaly Detection", "Compliance Check", "Forecasting",
        "KPI Monitoring", "Risk Assessment", "Root Cause Analysis",
    ]

    # Columns the system genuinely cannot answer
    _UNSUPPORTED_KEYWORDS = [
        "salary", "email", "password", "social security", "ssn",
        "personal details", "phone number", "home address",
        "stock price", "share price", "competitor",
    ]

    def __init__(self, service: Optional[DatasetService] = None):
        self.service = service or DatasetService()
        self._schema: Optional[SchemaResponse] = None

    def _load_schema(self) -> SchemaResponse:
        if self._schema is None:
            self._schema = self.service.get_schema()
        return self._schema

    def _column_names(self) -> List[str]:
        return [col.name for col in self._load_schema().columns]

    # -----------------------------------------------------------------------
    # Column extraction
    # -----------------------------------------------------------------------
    def _extract_mentioned_columns(self, text: str) -> List[str]:
        lower = text.lower()
        mentioned: set = set()

        # 1. Exact/substring match on real column names
        for col in self._column_names():
            if col.lower() in lower or col.lower().replace("_", " ") in lower:
                mentioned.add(col)

        # 2. Synonym matching
        for phrase, col in self.SYNONYM_MAP.items():
            if phrase in lower and col in self._column_names():
                mentioned.add(col)

        return list(mentioned)

    # -----------------------------------------------------------------------
    # Intent detection
    # -----------------------------------------------------------------------
    def _determine_intent(self, text: str) -> str:
        lower = text.lower()
        if any(k in lower for k in ["highest", "top", "rank", "most", "largest", "biggest", "lowest", "bottom", "least"]):
            return "ranking"
        if any(k in lower for k in ["compare", "versus", "vs", "difference between", "across"]):
            return "comparison"
        if any(k in lower for k in ["trend", "forecast", "predict", "over time", "monthly", "daily", "weekly"]):
            return "prediction"
        if any(k in lower for k in ["show", "display", "plot", "visualize", "chart", "graph"]):
            return "visualization"
        if any(k in lower for k in ["count", "how many", "number of", "total records"]):
            # 'count' is NOT a valid QueryInterpretation.intent literal — map to aggregation
            return "aggregation"
        return "filter"

    # -----------------------------------------------------------------------
    # Filter injection from well-known dimension values
    # -----------------------------------------------------------------------
    def _build_dimension_filters(self, text: str) -> List[FilterSpec]:
        lower = text.lower()
        filters: List[FilterSpec] = []

        # Record ID
        rec_match = re.search(r"(ENT-\d+)", text, re.IGNORECASE)
        if rec_match:
            filters.append(FilterSpec(field="Record_ID", operator="eq", value=rec_match.group(1).upper()))

        # Department
        for dept in self.KNOWN_DEPARTMENTS:
            if dept.lower() in lower:
                filters.append(FilterSpec(field="Department", operator="eq", value=dept))

        # Business unit
        for bu in self.KNOWN_BUSINESS_UNITS:
            if bu.lower() in lower:
                filters.append(FilterSpec(field="Business_Unit", operator="eq", value=bu))

        # Region
        for reg in self.KNOWN_REGIONS:
            if reg.lower() in lower:
                filters.append(FilterSpec(field="Region", operator="eq", value=reg))

        # Risk level — match patterns like "high risk", "high-risk", "most high-risk"
        for rl in self.KNOWN_RISK_LEVELS:
            rl_lower = rl.lower()
            if (
                f"{rl_lower} risk" in lower
                or f"{rl_lower}-risk" in lower
                or f"risk level {rl_lower}" in lower
                or f"risk level is {rl_lower}" in lower
                or re.search(rf"\b{rl_lower}\b.*\brisk\b", lower)
                or re.search(rf"\brisk\b.*\b{rl_lower}\b", lower)
            ):
                filters.append(FilterSpec(field="Risk_Level", operator="eq", value=rl))

        # Priority
        for pl in self.KNOWN_PRIORITY_LEVELS:
            if f"{pl.lower()} priority" in lower:
                filters.append(FilterSpec(field="Priority_Level", operator="eq", value=pl))

        # Boolean flags
        if any(k in lower for k in ["anomaly detected", "has anomaly", "anomalies detected"]):
            filters.append(FilterSpec(field="Anomaly_Detected", operator="eq", value=True))
        if any(k in lower for k in ["sla breached", "sla breach", "breached sla"]):
            filters.append(FilterSpec(field="SLA_Breached", operator="eq", value=True))
        if any(k in lower for k in ["requires human review", "human review", "needs review"]):
            filters.append(FilterSpec(field="Requires_Human_Review", operator="eq", value=True))

        # Year date filter
        year_match = re.search(r"\b(202[0-9])\b", text)
        if year_match:
            yr = year_match.group(1)
            filters.append(FilterSpec(field="Transaction_Date", operator="gte", value=f"{yr}-01-01"))
            filters.append(FilterSpec(field="Transaction_Date", operator="lte", value=f"{yr}-12-31"))

        return filters

    # -----------------------------------------------------------------------
    # Main parse entry point
    # -----------------------------------------------------------------------
    def parse(self, question: str) -> Dict[str, Any]:
        lowered = question.lower()

        # Reject out-of-scope requests
        if any(w in lowered for w in self._UNSUPPORTED_KEYWORDS):
            return {"status": "INSUFFICIENT_DATA"}

        schema = self._load_schema()
        mentioned = self._extract_mentioned_columns(question)

        numeric_cols  = [c.name for c in schema.columns if c.inferred_type == "numeric"]
        category_cols = [c.name for c in schema.columns if c.inferred_type in ("categorical",)]
        bool_cols     = [c.name for c in schema.columns if c.inferred_type == "boolean"]

        # If nothing meaningful is mentioned, check for generic fallback keywords
        if not mentioned:
            generic_kws = (
                list(k.lower() for k in self.KNOWN_DEPARTMENTS)
                + list(k.lower() for k in self.KNOWN_BUSINESS_UNITS)
                + list(k.lower() for k in self.KNOWN_REGIONS)
                + ["count", "records", "transactions", "ent-", "total", "all"]
            )
            if not any(kw in lowered for kw in generic_kws):
                return {"status": "INSUFFICIENT_DATA"}

        # Pick dimension (first categorical column mentioned)
        dimension: Optional[str] = None
        metric: Optional[str] = None

        # Priority: explicit categorical columns mentioned
        for col in mentioned:
            if not dimension and col in category_cols:
                dimension = col
            if not metric and col in numeric_cols:
                metric = col

        # Boolean columns can serve as both dimension or filter target
        for col in mentioned:
            if not dimension and col in bool_cols:
                dimension = col

        # Defaults based on question topic
        if not dimension:
            if any(k in lowered for k in ["department", "dept"]):
                dimension = "Department"
            elif any(k in lowered for k in ["business unit", "unit"]):
                dimension = "Business_Unit"
            elif any(k in lowered for k in ["region"]):
                dimension = "Region"
            elif any(k in lowered for k in ["risk"]):
                dimension = "Risk_Level"
            elif any(k in lowered for k in ["priority"]):
                dimension = "Priority_Level"
            elif any(k in lowered for k in ["decision", "outcome"]):
                dimension = "Decision_Outcome"
            elif any(k in lowered for k in ["agent"]):
                dimension = "Assigned_Agent"
            elif any(k in lowered for k in ["query type"]):
                dimension = "Query_Type"
            elif category_cols:
                dimension = "Department"  # safest default

        if not metric:
            if any(k in lowered for k in ["revenue", "revenue impact"]):
                metric = "Revenue_Impact_USD"
            elif any(k in lowered for k in ["cost saving", "savings"]):
                metric = "Cost_Savings_Potential_USD"
            elif any(k in lowered for k in ["processing time", "time", "duration"]):
                metric = "Processing_Time_Sec"
            elif any(k in lowered for k in ["anomaly score"]):
                metric = "Anomaly_Score"
            elif any(k in lowered for k in ["confidence"]):
                metric = "Confidence_Score"
            elif any(k in lowered for k in ["transaction amount", "amount", "transaction value"]):
                metric = "Transaction_Amount_USD"
            elif any(k in lowered for k in ["count", "how many", "number of", "records"]):
                metric = None  # count aggregation needs no metric col
            elif numeric_cols:
                metric = "Revenue_Impact_USD"  # default non-hallucinated metric

        # Still no dimension or metric → insufficient data
        if not dimension and metric is None:
            return {"status": "INSUFFICIENT_DATA"}

        intent = self._determine_intent(question)
        # Map valid Pydantic intents — 'count' is not in the Literal, use 'aggregation'
        VALID_INTENTS = {"ranking", "filter", "trend", "comparison", "aggregation", "visualization", "prediction"}
        if intent not in VALID_INTENTS:
            intent = "aggregation"

        agg_map = {
            "ranking": "sum",
            "comparison": "avg",
            "prediction": "avg",
            "visualization": "sum",
            "filter": "sum",
            "aggregation": "count",
        }

        # If intent is aggregation/count and no metric, set aggregation to count
        if intent == "aggregation":
            aggregation = "count"
            if not dimension:
                dimension = "Department"
        else:
            aggregation = agg_map.get(intent, "sum")

        sorting = "desc" if intent in ("ranking",) else None
        filters = self._build_dimension_filters(question)

        interpretation = QueryInterpretation(
            intent=intent,
            dimension=dimension,
            metric=metric,
            aggregation=aggregation,
            filters=filters,
            time_period=None,
            comparison=None,
            sorting=sorting,
            visualization=(intent == "visualization"),
            prediction=(intent == "prediction"),
            raw_question=question,
        )
        return interpretation.dict()

    # -----------------------------------------------------------------------
    # Suggested questions (verified against real schema)
    # -----------------------------------------------------------------------
    SUGGESTED_QUESTIONS = [
        "Which department has the highest revenue impact?",
        "Which business unit has the most high-risk cases?",
        "Show anomaly score distribution by department.",
        "Which region has the highest average processing time?",
        "Compare KPI current values with KPI target values by department.",
        "Which records require human review?",
        "Show decision outcomes by department.",
        "Which department has the lowest average confidence score?",
        "Show records with the highest anomaly scores.",
        "Compare business units by cost-savings potential.",
        "Which department has the most SLA breaches?",
        "What is the average transaction amount by region?",
        "Which query type takes the longest to process?",
        "Show risk level distribution across departments.",
        "Which assigned agent handles the most anomaly detections?",
        "What is the total revenue impact by business unit?",
        "Show priority level breakdown by region.",
        "Which department has the highest deviation percentage?",
        "How many records require human review by risk level?",
        "What is the average confidence score by query type?",
        "Show cost savings potential by department.",
        "Which business unit has the highest average anomaly score?",
        "What is the total transaction amount by department?",
        "Show escalation level distribution by priority.",
        "Which region generates the most revenue impact?",
    ]
