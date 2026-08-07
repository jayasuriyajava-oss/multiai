from fastapi import APIRouter, HTTPException
from backend.schemas.visualization import VisualizationRequest, VisualizationResponse
from backend.agents.visualization_agent import VisualizationAgent

router = APIRouter(prefix="/agents/visualization", tags=["Visualization Agent"])

@router.post("/generate", response_model=VisualizationResponse)
def generate_visualization(request: VisualizationRequest):
    try:
        agent = VisualizationAgent()
        return agent.generate_chart(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Visualization Agent error: {str(e)}")
