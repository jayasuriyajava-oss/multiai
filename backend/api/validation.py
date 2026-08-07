from fastapi import APIRouter, HTTPException
from backend.schemas.validation import ValidationRequest, ValidationResult
from backend.agents.validator_agent import ValidatorAgent

router = APIRouter(prefix="/agents/validation", tags=["Validation Agent"])

@router.post("/verify", response_model=ValidationResult)
def verify_answer(request: ValidationRequest):
    try:
        agent = ValidatorAgent()
        return agent.validate(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validator Agent error: {str(e)}")
