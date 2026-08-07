from fastapi import APIRouter, HTTPException
from backend.schemas.analysis import AnalysisRequest, AnalysisResponse
from backend.agents.analysis_agent import AnalysisAgent

router = APIRouter(prefix="/agents/analysis", tags=["Analysis Agent"])

@router.post("/execute", response_model=AnalysisResponse)
def execute_analysis(request: AnalysisRequest):
    try:
        agent = AnalysisAgent()
        return agent.analyze(request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis Agent error: {str(e)}")
