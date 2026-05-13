from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class TicketCreate(BaseModel):
    title: str
    priority: str
    team: str
    description: Optional[str] = None


class TicketUpdateStatus(BaseModel):
    status: str


class TicketResponse(BaseModel):
    id: int
    title: str
    priority: str
    team: str
    description: Optional[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True