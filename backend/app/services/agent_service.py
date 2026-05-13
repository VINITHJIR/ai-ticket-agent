from sqlalchemy.orm import Session
from app.services.groq_service import GroqService
from app.services.ticket_service import TicketService


class AgentService:

    @staticmethod
    def process_request(db: Session, message: str):
        ai_result = GroqService.analyze_user_request(message)

        intent = ai_result.get("intent")
        title = ai_result.get("title")
        priority = ai_result.get("priority")
        team = ai_result.get("team")
        description = ai_result.get("description")

        if intent == "unknown":
            return {
                "intent": "unknown",
                "tool_called": None,
                "ticket": None,
                "response": "Sorry, I could not understand your request. Please ask me to create a support ticket."
            }

        if intent == "create_ticket":
            missing_fields = []

            if not title:
                missing_fields.append("title")

            if not priority:
                missing_fields.append("priority")

            if not team:
                missing_fields.append("team")

            if missing_fields:
                return {
                    "intent": "create_ticket",
                    "tool_called": None,
                    "ticket": None,
                    "response": f"Missing required information: {', '.join(missing_fields)}. Please provide these details."
                }

            ticket = TicketService.create_ticket(
                db=db,
                title=title,
                priority=priority,
                team=team,
                description=description or message
            )

            return {
                "intent": "create_ticket",
                "tool_called": "create_ticket",
                "ticket": {
                    "id": ticket.id,
                    "title": ticket.title,
                    "priority": ticket.priority,
                    "team": ticket.team,
                    "description": ticket.description,
                    "status": ticket.status,
                    "created_at": str(ticket.created_at)
                },
                "response": f"{priority.capitalize()}-priority ticket has been created successfully."
            }

        return {
            "intent": "unknown",
            "tool_called": None,
            "ticket": None,
            "response": "Unsupported intent."
        }