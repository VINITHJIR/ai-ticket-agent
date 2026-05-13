from sqlalchemy.orm import Session
from app.schemas.ticket_schema import TicketCreate
from app.repositories.ticket_repository import TicketRepository


class TicketService:

    @staticmethod
    def create_ticket(db: Session, title: str, priority: str, team: str, description: str):
        ticket_data = TicketCreate(
            title=title,
            priority=priority,
            team=team,
            description=description
        )

        return TicketRepository.create_ticket(db, ticket_data)

    @staticmethod
    def get_all_tickets(db: Session):
        return TicketRepository.get_all_tickets(db)

    @staticmethod
    def get_ticket_by_id(db: Session, ticket_id: int):
        return TicketRepository.get_ticket_by_id(db, ticket_id)

    @staticmethod
    def update_ticket_status(db: Session, ticket_id: int, status: str):
        return TicketRepository.update_ticket_status(db, ticket_id, status)