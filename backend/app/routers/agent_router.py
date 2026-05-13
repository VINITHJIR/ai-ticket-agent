from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.agent_schema import AgentRequest, AgentResponse
from app.services.agent_service import AgentService


router = APIRouter(
    prefix="/api/v1/agent",
    tags=["Agent"]
)


@router.post("", response_model=AgentResponse)
def run_agent(request: AgentRequest, db: Session = Depends(get_db)):
    try:
        return AgentService.process_request(db, request.message)

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )