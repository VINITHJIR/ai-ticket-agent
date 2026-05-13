from sqlalchemy.orm import Session
from app.agents.ticket_agent import TicketAgent


class AgentService:

    @staticmethod
    def process_request(db: Session, message: str):
        return TicketAgent.run(db, message)