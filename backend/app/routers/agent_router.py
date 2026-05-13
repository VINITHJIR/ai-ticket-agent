from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from requests.exceptions import RequestException

from app.core.database import get_db
from app.schemas.agent_schema import AgentRequest
from app.services.agent_service import AgentService


router = APIRouter(
    prefix="/api/v1/agent",
    tags=["Agent"]
)


@router.post("")
def run_agent(request: AgentRequest, db: Session = Depends(get_db)):
    try:
        return AgentService.process_request(db, request.message)

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database operation failed. Please try again later."
        )

    except RequestException:
        raise HTTPException(
            status_code=503,
            detail="AI service is currently unavailable. Please try again later."
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected server error: {str(e)}"
        )