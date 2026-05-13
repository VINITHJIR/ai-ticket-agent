from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from app.core.database import Base


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    priority = Column(String(50), nullable=False)
    team = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(50), default="created")
    created_at = Column(DateTime(timezone=True), server_default=func.now())