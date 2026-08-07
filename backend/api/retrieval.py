from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Any, Dict

from backend.agents.data_retrieval import DataRetrievalAgent, RetrievalResultResponse

router = APIRouter(prefix="/agents/retrieval", tags=["Data Retrieval Agent"])

class RetrievalRequestPayload(BaseModel):
    question: Optional[str] = None
    query_interpretation: Optional[Dict[str, Any]] = None

@router.post("/execute", response_model=RetrievalResultResponse)
def execute_retrieval(payload: RetrievalRequestPayload):
    try:
        agent = DataRetrievalAgent()
        if payload.question:
            return agent.retrieve(payload.question)
        elif payload.query_interpretation:
            return agent.retrieve(payload.query_interpretation)
        else:
            raise HTTPException(status_code=400, detail="Either 'question' or 'query_interpretation' must be provided.")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data Retrieval Agent error: {str(e)}")
