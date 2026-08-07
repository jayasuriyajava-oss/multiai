import os
import json
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class LLMProvider(ABC):
    """Abstract interface for LLM operations without hardcoded secrets."""

    @abstractmethod
    def generate_completion(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        pass

class MockLLMProvider(LLMProvider):
    """Deterministic mock provider for offline testing and fallback execution."""

    def generate_completion(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        prompt_lower = prompt.lower()
        
        # Determine intent flags based on prompt keywords
        is_forecast = any(k in prompt_lower for k in ["forecast", "predict", "next 90 days", "trend", "future"])
        is_anomaly = any(k in prompt_lower for k in ["anomaly", "anomalies", "risk", "flagged", "human review", "outlier"])
        is_revenue = any(k in prompt_lower for k in ["revenue", "sales", "department", "region", "highest", "impact"])

        intent = "General Analytics Request"
        if is_forecast:
            intent = "Revenue Trend Forecasting"
        elif is_anomaly:
            intent = "Anomaly & Risk Inspection"
        elif is_revenue:
            intent = "Departmental Revenue Impact Analysis"

        required_agents = ["QueryUnderstandingAgent", "DataRetrievalAgent", "DataAnalysisAgent"]
        if is_revenue or not (is_forecast or is_anomaly):
            required_agents.append("VisualizationAgent")
        if is_forecast:
            required_agents.append("ForecastingAgent")
        if is_anomaly:
            required_agents.append("AnomalyAgent")
        required_agents.extend(["ValidationAgent", "InsightGenerationAgent"])

        mock_plan = {
            "intent": intent,
            "query_understanding": True,
            "data_retrieval_required": True,
            "analysis_required": True,
            "visualization_required": is_revenue or not is_forecast,
            "forecasting_required": is_forecast,
            "anomaly_detection_required": is_anomaly,
            "validation_required": True,
            "insight_generation_required": True,
            "required_agents": required_agents,
            "structured_query_draft": {
                "dimension": "Department" if "department" in prompt_lower else "Region",
                "metric": "Revenue_Impact_USD",
                "aggregation": "sum",
                "sort": "descending",
                "limit": 5
            }
        }
        return json.dumps(mock_plan)

def get_llm_provider() -> LLMProvider:
    """Factory to retrieve active LLM provider based on env configuration."""
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            # Placeholder for OpenAI / LangChain provider if key is provided
            pass
        except Exception:
            pass
    return MockLLMProvider()
