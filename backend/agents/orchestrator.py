import json
from typing import Optional, Dict, Any
from backend.schemas.agent import OrchestrationRequest, OrchestrationPlan
from backend.schemas.query import StructuredQuery
from backend.schemas.analysis import AnalysisRequest
from backend.schemas.visualization import VisualizationRequest
from backend.schemas.validation import ValidationRequest
from backend.schemas.insight import InsightRequest
from backend.agents.llm_provider import LLMProvider, get_llm_provider
from backend.services.dataset_service import DatasetService
from backend.agents.query_understanding import QueryUnderstandingAgent
from backend.agents.data_retrieval import DataRetrievalAgent
from backend.agents.analysis_agent import AnalysisAgent
from backend.agents.visualization_agent import VisualizationAgent
from backend.agents.validator_agent import ValidatorAgent
from backend.agents.insight_agent import InsightAgent
from backend.agents.prediction_agent import PredictionAgent

class OrchestratorAgent:
    """Orchestrator Agent responsible solely for query routing and execution plan generation.
    
    CRITICAL RULE: The Orchestrator DOES NOT directly answer the user query or calculate results.
    It coordinates execution through specialized sub-agents.
    """

    def __init__(
        self,
        llm_provider: Optional[LLMProvider] = None,
        dataset_service: Optional[DatasetService] = None
    ):
        self.llm_provider = llm_provider or get_llm_provider()
        self.dataset_service = dataset_service or DatasetService()
        self.understanding_agent = QueryUnderstandingAgent(service=self.dataset_service)
        self.retrieval_agent = DataRetrievalAgent(understanding_agent=self.understanding_agent)
        self.analysis_agent = AnalysisAgent(dataset_service=self.dataset_service)
        self.visualization_agent = VisualizationAgent(dataset_service=self.dataset_service)
        self.validator_agent = ValidatorAgent(dataset_service=self.dataset_service)
        self.insight_agent = InsightAgent()
        self.prediction_agent = PredictionAgent(dataset_service=self.dataset_service)

    def plan(self, request: OrchestrationRequest) -> OrchestrationPlan:
        schema = self.dataset_service.get_schema()
        valid_cols = [c.name for c in schema.columns]

        prompt = f"""
        User Question: "{request.user_question}"
        Available Dataset Columns: {valid_cols}
        
        Analyze the question and generate a structured JSON execution plan containing:
        - intent
        - query_understanding (bool)
        - data_retrieval_required (bool)
        - analysis_required (bool)
        - visualization_required (bool)
        - forecasting_required (bool)
        - anomaly_detection_required (bool)
        - validation_required (bool)
        - insight_generation_required (bool)
        - required_agents (list of strings)
        - structured_query_draft (object with dimension, metric, aggregation, limit)
        """

        raw_json = self.llm_provider.generate_completion(prompt)
        parsed = json.loads(raw_json)

        sq_draft = None
        if parsed.get("structured_query_draft"):
            sq_draft = StructuredQuery(**parsed["structured_query_draft"])

        return OrchestrationPlan(
            user_question=request.user_question,
            intent=parsed.get("intent", "General Query Processing"),
            query_understanding=parsed.get("query_understanding", True),
            data_retrieval_required=parsed.get("data_retrieval_required", True),
            analysis_required=parsed.get("analysis_required", True),
            visualization_required=parsed.get("visualization_required", True),
            forecasting_required=parsed.get("forecasting_required", False),
            anomaly_detection_required=parsed.get("anomaly_detection_required", False),
            validation_required=parsed.get("validation_required", True),
            insight_generation_required=parsed.get("insight_generation_required", True),
            required_agents=parsed.get("required_agents", ["QueryUnderstandingAgent", "DataRetrievalAgent", "AnalysisAgent", "VisualizationAgent", "ValidatorAgent", "InsightAgent"]),
            structured_query_draft=sq_draft
        )

    def execute(self, user_question: str) -> Dict[str, Any]:
        """Executes full orchestrated pipeline for a user question."""
        plan = self.plan(OrchestrationRequest(user_question=user_question))
        
        interpretation = self.understanding_agent.parse(user_question)
        if isinstance(interpretation, dict) and interpretation.get("status") == "INSUFFICIENT_DATA":
            return {
                "plan": plan.model_dump(),
                "status": "INSUFFICIENT_DATA",
                "message": "Question references fields outside available dataset schema."
            }

        # 1. Retrieval
        retrieval_result = self.retrieval_agent.retrieve(interpretation)
        
        # 2. Analysis
        # Use official dataset columns as safe defaults
        metric = interpretation.get("metric") or "Revenue_Impact_USD"
        dimension = interpretation.get("dimension") or "Department"
        analysis_req = AnalysisRequest(
            records=retrieval_result.records,
            metric=metric,
            dimension=dimension
        )
        analysis_res = self.analysis_agent.analyze(analysis_req)

        # 3. Visualization
        vis_req = VisualizationRequest(
            records=retrieval_result.records,
            dimension=dimension,
            metric=metric,
            intent=interpretation.get("intent")
        )
        vis_res = self.visualization_agent.generate_chart(vis_req)

        # 4. Draft Answer for Validation
        draft_answer = f"Based on enterprise data, {dimension.replace('_', ' ')} breakdown for {metric.replace('_', ' ')} evaluates top category with {retrieval_result.row_count} records."

        # 5. Validation Guardrail
        val_req = ValidationRequest(
            proposed_answer=draft_answer,
            referenced_columns=[dimension, metric],
            analysis_findings=[f.model_dump() for f in analysis_res.findings],
            retrieval_records=retrieval_result.records,
            is_prediction=(interpretation.get("intent") == "prediction")
        )
        val_res = self.validator_agent.validate(val_req)

        # 6. Insight Agent Translation into Business Prose
        insight_req = InsightRequest(
            user_question=user_question,
            interpretation=interpretation,
            retrieval_records=retrieval_result.records,
            analysis_findings=[f.model_dump() for f in analysis_res.findings],
            validation_status=val_res.status
        )
        insight_res = self.insight_agent.generate_insight(insight_req)

        return {
            "plan": plan.model_dump(),
            "interpretation": interpretation,
            "retrieval": retrieval_result.model_dump(),
            "analysis": analysis_res.model_dump(),
            "visualization": vis_res.model_dump(),
            "validation": val_res.model_dump(),
            "insight": insight_res.model_dump()
        }

    def process_query(self, user_question: str) -> Dict[str, Any]:
        """Unified helper method processing queries and returning standardized response dictionary."""
        res = self.execute(user_question)
        if res.get("status") == "INSUFFICIENT_DATA":
            return {
                "status": "UNSUPPORTED",
                "result_summary": res.get("message", "Question references fields outside available dataset schema."),
                "data": [],
                "data_quality_score": 0.0,
                "evidence": {"fields_used": []}
            }
        
        insight = res.get("insight", {})
        retrieval = res.get("retrieval", {})
        validation = res.get("validation", {})
        analysis = res.get("analysis", {})
        interpretation = res.get("interpretation", {})
        
        fields = [f for f in [interpretation.get("dimension"), interpretation.get("metric")] if f]
        
        return {
            "status": "SUCCESS" if validation.get("status") != "REJECTED" else "REJECTED",
            "result_summary": insight.get("business_summary", "") or insight.get("key_takeaway", ""),
            "data": retrieval.get("records", []),
            "data_quality_score": validation.get("confidence_score", 100.0),
            "evidence": {
                "fields_used": fields,
                "row_count": retrieval.get("row_count", 0),
                "validation_passed": validation.get("is_valid", True)
            },
            "statistical_analysis": analysis.get("summary_statistics", {}),
            "full_orchestration": res
        }

