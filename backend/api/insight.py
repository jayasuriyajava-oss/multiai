from fastapi import APIRouter, HTTPException
from backend.schemas.insight import InsightRequest, BusinessInsightResponse
from backend.agents.insight_agent import InsightAgent

router = APIRouter(prefix="/agents/insight", tags=["Insight Agent"])

@router.post("/generate", response_model=BusinessInsightResponse)
def generate_insight(request: InsightRequest):
    try:
        agent = InsightAgent()
        return agent.generate_insight(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Insight Agent error: {str(e)}")
