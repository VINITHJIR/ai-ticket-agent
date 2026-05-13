import json
from typing import Optional
from sqlalchemy.orm import Session
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.services.ticket_service import TicketService


class CreateTicketInput(BaseModel):
    title: str = Field(..., description="Short title of the support ticket")
    priority: str = Field(..., description="Ticket priority: high, medium, or low")
    team: str = Field(..., description="Assigned team: backend, frontend, devops, qa, or support")
    description: str = Field(..., description="Detailed description of the issue")


class GetTicketInput(BaseModel):
    ticket_id: int = Field(..., description="Ticket ID to fetch")


class UpdateTicketInput(BaseModel):
    ticket_id: int = Field(..., description="Ticket ID to update")
    status: str = Field(..., description="New status: created, open, in_progress, resolved, or closed")


def serialize_ticket(ticket):
    return {
        "id": ticket.id,
        "title": ticket.title,
        "priority": ticket.priority,
        "team": ticket.team,
        "description": ticket.description,
        "status": ticket.status,
        "created_at": str(ticket.created_at)
    }


def get_ticket_tools(db: Session):

    def create_ticket_func(title: str, priority: str, team: str, description: str):
        missing = []

        if not title:
            missing.append("title")
        if not priority:
            missing.append("priority")
        if not team:
            missing.append("team")
        if not description:
            missing.append("description")

        if missing:
            return json.dumps({
                "success": False,
                "intent": "create_ticket",
                "tool_called": None,
                "ticket": None,
                "error_type": "missing_fields",
                "missing_fields": missing,
                "response": f"Missing required information: {', '.join(missing)}. Please provide these details."
            })

        priority = priority.lower().strip()
        team = team.lower().strip()

        allowed_priorities = ["high", "medium", "low"]
        allowed_teams = ["backend", "frontend", "devops", "qa", "support"]

        if priority not in allowed_priorities:
            return json.dumps({
                "success": False,
                "intent": "create_ticket",
                "tool_called": "create_ticket",
                "ticket": None,
                "error_type": "invalid_priority",
                "response": f"Invalid priority '{priority}'. Allowed values are: high, medium, low."
            })

        if team not in allowed_teams:
            return json.dumps({
                "success": False,
                "intent": "create_ticket",
                "tool_called": "create_ticket",
                "ticket": None,
                "error_type": "invalid_team",
                "response": f"Invalid team '{team}'. Allowed values are: backend, frontend, devops, qa, support."
            })

        ticket = TicketService.create_ticket(
            db=db,
            title=title,
            priority=priority,
            team=team,
            description=description
        )

        return json.dumps({
            "success": True,
            "intent": "create_ticket",
            "tool_called": "create_ticket",
            "ticket": serialize_ticket(ticket),
            "response": f"{priority.capitalize()}-priority ticket has been created successfully."
        })

    def get_ticket_func(ticket_id: int):
        if not ticket_id:
            return json.dumps({
                "success": False,
                "intent": "get_ticket",
                "tool_called": None,
                "ticket": None,
                "error_type": "missing_fields",
                "missing_fields": ["ticket_id"],
                "response": "Missing required information: ticket_id. Please provide this detail."
            })

        ticket = TicketService.get_ticket_by_id(db, ticket_id)

        if not ticket:
            return json.dumps({
                "success": False,
                "intent": "get_ticket",
                "tool_called": "get_ticket",
                "ticket_id": ticket_id,
                "ticket": None,
                "error_type": "ticket_not_found",
                "response": f"Ticket with id {ticket_id} was not found."
            })

        return json.dumps({
            "success": True,
            "intent": "get_ticket",
            "tool_called": "get_ticket",
            "ticket_id": ticket_id,
            "ticket": serialize_ticket(ticket),
            "response": "Ticket fetched successfully."
        })

    def update_ticket_func(ticket_id: int, status: str):
        if not ticket_id or not status:
            missing = []
            if not ticket_id:
                missing.append("ticket_id")
            if not status:
                missing.append("status")

            return json.dumps({
                "success": False,
                "intent": "update_ticket",
                "tool_called": None,
                "ticket": None,
                "error_type": "missing_fields",
                "missing_fields": missing,
                "response": f"Missing required information: {', '.join(missing)}. Please provide these details."
            })

        status = status.lower().strip()

        allowed_status = ["created", "open", "in_progress", "resolved", "closed"]

        if status not in allowed_status:
            return json.dumps({
                "success": False,
                "intent": "update_ticket",
                "tool_called": "update_ticket",
                "ticket_id": ticket_id,
                "status": status,
                "ticket": None,
                "error_type": "invalid_status",
                "response": f"Invalid status '{status}'. Allowed values are: created, open, in_progress, resolved, closed."
            })

        ticket = TicketService.update_ticket_status(db, ticket_id, status)

        if not ticket:
            return json.dumps({
                "success": False,
                "intent": "update_ticket",
                "tool_called": "update_ticket",
                "ticket_id": ticket_id,
                "status": status,
                "ticket": None,
                "error_type": "ticket_not_found",
                "response": f"Ticket with id {ticket_id} was not found."
            })

        return json.dumps({
            "success": True,
            "intent": "update_ticket",
            "tool_called": "update_ticket",
            "ticket_id": ticket_id,
            "status": status,
            "ticket": serialize_ticket(ticket),
            "response": "Ticket status updated successfully."
        })

    create_ticket_tool = StructuredTool.from_function(
        func=create_ticket_func,
        name="create_ticket",
        description=(
            "Create a new support ticket only when the user explicitly asks to create, raise, open, add, or generate a new ticket. "
            "Do not use this tool for get, show, fetch, find, search, view, or check requests. "
            "Required fields: title, priority, team, description."
        ),
        args_schema=CreateTicketInput
    )

    get_ticket_tool = StructuredTool.from_function(
        func=get_ticket_func,
        name="get_ticket",
        description=(
            "Get, fetch, show, view, find, search, or check a support ticket by ticket ID. "
            "Use this for requests like 'Get ticket 1' or 'Show ticket id 12'."
        ),
        args_schema=GetTicketInput
    )

    update_ticket_tool = StructuredTool.from_function(
        func=update_ticket_func,
        name="update_ticket",
        description=(
            "Update, change, mark, resolve, close, reopen, or set the status of a support ticket by ticket ID. "
            "Use this for requests like 'Update ticket 12 status to resolved' or 'Mark ticket 7 as closed'."
        ),
        args_schema=UpdateTicketInput
    )

    return [
        create_ticket_tool,
        get_ticket_tool,
        update_ticket_tool
    ]