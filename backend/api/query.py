from fastapi import APIRouter, HTTPException
from backend.schemas.query import StructuredQuery, QueryResultResponse
from backend.analytics.query_engine import QueryEngine

router = APIRouter(prefix="/query", tags=["Query Engine"])

@router.post("/execute", response_model=QueryResultResponse)
def execute_query(query: StructuredQuery):
    try:
        engine = QueryEngine()
        return engine.execute_query(query)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query execution error: {str(e)}")
