from pydantic import BaseModel
from typing import Optional, Dict, Any


class AgentRequest(BaseModel):
    message: str


class AgentResponse(BaseModel):
    intent: str
    tool_called: Optional[str] = None
    ticket: Optional[Dict[str, Any]] = None
    response: str