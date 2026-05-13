from sqlalchemy.orm import Session
from app.models.ticket_model import Ticket
from app.schemas.ticket_schema import TicketCreate


class TicketRepository:

    @staticmethod
    def create_ticket(db: Session, ticket_data: TicketCreate):
        ticket = Ticket(
            title=ticket_data.title,
            priority=ticket_data.priority,
            team=ticket_data.team,
            description=ticket_data.description,
            status="created"
        )

        db.add(ticket)
        db.commit()
        db.refresh(ticket)

        return ticket

    @staticmethod
    def get_all_tickets(db: Session):
        return db.query(Ticket).order_by(Ticket.id.desc()).all()

    @staticmethod
    def get_ticket_by_id(db: Session, ticket_id: int):
        return db.query(Ticket).filter(Ticket.id == ticket_id).first()

    @staticmethod
    def update_ticket_status(db: Session, ticket_id: int, status: str):
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()

        if not ticket:
            return None

        ticket.status = status
        db.commit()
        db.refresh(ticket)

        return ticket