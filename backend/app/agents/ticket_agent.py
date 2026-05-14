import json
import re

from sqlalchemy.orm import Session
from langchain_groq import ChatGroq
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate

from app.core.config import settings
from app.tools.ticket_tools import get_ticket_tools


class TicketAgent:

    @staticmethod
    def _safe_json_loads(value):
        if value is None:
            return None

        if isinstance(value, dict):
            return value

        if not isinstance(value, str):
            return None

        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return None

    @staticmethod
    def _unknown_response():
        return {
            "success": False,
            "intent": "unknown",
            "tool_called": None,
            "ticket": None,
            "response": "Unsupported request. I can help with creating, getting, or updating support tickets."
        }

    @staticmethod
    def _missing_update_status_response(db: Session, ticket_id: int):
        tools = get_ticket_tools(db)

        tool_output = tools[1].invoke({
            "ticket_id": ticket_id
        })

        parsed = TicketAgent._safe_json_loads(tool_output)

        if not parsed or parsed.get("success") is False:
            return {
                "success": False,
                "intent": "update_ticket",
                "tool_called": "get_ticket",
                "ticket_id": ticket_id,
                "ticket": None,
                "error_type": "ticket_not_found",
                "response": f"Ticket {ticket_id} not found. Please provide a valid ticket ID."
            }

        return {
            "success": False,
            "intent": "update_ticket",
            "tool_called": "get_ticket",
            "ticket_id": ticket_id,
            "ticket": parsed.get("ticket"),
            "error_type": "missing_fields",
            "missing_fields": ["status"],
            "response": f"Yes, ticket {ticket_id} exists and you can update it. Status is missing. Please say like: 'Update ticket {ticket_id} as resolved' with status. I will update it."
        }

    @staticmethod
    def _normalize_response(data):
        if not data:
            return TicketAgent._unknown_response()

        if isinstance(data, str):
            data = TicketAgent._safe_json_loads(data)

        if not isinstance(data, dict):
            return TicketAgent._unknown_response()

        if data.get("intent") == "unknown" or data.get("error") == "unknown intent":
            return TicketAgent._unknown_response()

        return data

    @staticmethod
    def _extract_tool_response(result):
        intermediate_steps = result.get("intermediate_steps", [])

        if not intermediate_steps:
            return None

        last_step = intermediate_steps[-1]

        if not isinstance(last_step, tuple) or len(last_step) < 2:
            return None

        tool_output = last_step[1]

        return TicketAgent._safe_json_loads(tool_output)

    @staticmethod
    def _simple_intent_guard(message: str):
        text = message.lower().strip()

        get_match = re.search(
            r"(get|show|fetch|find|search|view|check)\s+ticket\s*(id)?\s*(\d+)",
            text
        )
        if get_match:
            return {
                "intent": "get_ticket",
                "ticket_id": int(get_match.group(3))
            }

        update_match = re.search(
            r"(update|change|mark|set|resolve|close|reopen)\s+(the\s+)?ticket\s*(id)?\s*(\d+).*?(created|open|in_progress|resolved|closed)",
            text
        )
        if update_match:
            return {
                "intent": "update_ticket",
                "ticket_id": int(update_match.group(4)),
                "status": update_match.group(5)
            }

        update_missing_status_match = re.search(
            r"(can you\s+)?(update|change|mark|set|resolve|close|reopen)\s+(the\s+)?ticket\s*(id)?\s*(\d+)",
            text
        )
        if update_missing_status_match:
            return {
                "intent": "update_ticket_missing_status",
                "ticket_id": int(update_missing_status_match.group(5))
            }

        return None

    @staticmethod
    def _handle_agent_error(db: Session, message: str, error: str):
        text = message.lower().strip()

        update_missing_status_match = re.search(
            r"(can you\s+)?(update|change|mark|set|resolve|close|reopen)\s+(the\s+)?ticket\s*(id)?\s*(\d+)",
            text
        )

        if update_missing_status_match:
            ticket_id = int(update_missing_status_match.group(5))
            return TicketAgent._missing_update_status_response(db, ticket_id)

        return {
            "success": False,
            "intent": "unknown",
            "tool_called": None,
            "ticket": None,
            "error_type": "agent_error",
            "response": "I could not process this request. I can help with creating, getting, or updating support tickets."
        }

    @staticmethod
    def run(db: Session, message: str):
        guarded_intent = TicketAgent._simple_intent_guard(message)

        if guarded_intent:
            tools = get_ticket_tools(db)

            if guarded_intent["intent"] == "get_ticket":
                tool_output = tools[1].invoke({
                    "ticket_id": guarded_intent["ticket_id"]
                })
                parsed = TicketAgent._safe_json_loads(tool_output)
                return TicketAgent._normalize_response(parsed)

            if guarded_intent["intent"] == "update_ticket":
                tool_output = tools[2].invoke({
                    "ticket_id": guarded_intent["ticket_id"],
                    "status": guarded_intent["status"]
                })
                parsed = TicketAgent._safe_json_loads(tool_output)
                return TicketAgent._normalize_response(parsed)

            if guarded_intent["intent"] == "update_ticket_missing_status":
                return TicketAgent._missing_update_status_response(
                    db,
                    guarded_intent["ticket_id"]
                )

        llm = ChatGroq(
            groq_api_key=settings.GROQ_API_KEY,
            model_name=settings.GROQ_MODEL,
            temperature=0
        )

        tools = get_ticket_tools(db)

        system_prompt = """
You are an AI Support Ticket Agent.

You have access to exactly these tools:
- create_ticket
- get_ticket
- update_ticket

Your responsibility is tool routing and execution for support tickets only.

VERY IMPORTANT ROUTING RULES:
1. If the user says get, fetch, show, search, view, find, or check ticket with an ID, you MUST call get_ticket.
2. If the user says update, change, mark, resolve, close, reopen, or set status for a ticket, you MUST call update_ticket only when both ticket_id and status are available.
3. If the user asks whether they can update a ticket, or says update ticket with only ticket_id but does not provide status, first check whether the ticket exists using get_ticket. If ticket exists, return missing status response. If ticket does not exist, return ticket not found response. Do NOT call update_ticket without status.
4. If the user says create, raise, open, add, or generate a new ticket, you MUST call create_ticket.
5. Do NOT call create_ticket for get/show/search/update requests.
6. Do NOT invent ticket details.
7. Do NOT create sample/test tickets unless the user explicitly asks to create a ticket.
8. If required information is missing, do NOT call any tool except get_ticket for checking ticket existence in missing-status update requests.
9. If the request is unrelated to support tickets, do NOT call any tool.
10. Never call a tool named unknown. unknown is an intent value only, not a tool.

Intent examples:
- Get ticket 1 means call get_ticket with ticket_id 1.
- Show ticket id 12 means call get_ticket with ticket_id 12.
- Find ticket 5 means call get_ticket with ticket_id 5.
- Update ticket 12 status to resolved means call update_ticket with ticket_id 12 and status resolved.
- Mark ticket 7 as closed means call update_ticket with ticket_id 7 and status closed.
- Can you update the ticket 1? means first call get_ticket to check ticket exists. If exists, return missing status response. Do not call update_ticket because status is missing.
- Create high priority ticket for login issue assigned to backend team means call create_ticket.
- Raise ticket for payment issue means missing priority and team, so do not call tool.

Tool rules:
- create_ticket requires title, priority, team, description.
- get_ticket requires ticket_id.
- update_ticket requires ticket_id and status.
- Priority must be one of: high, medium, low.
- Team must be one of: backend, frontend, devops, qa, support.
- Status must be one of: created, open, in_progress, resolved, closed.

Missing update status rule:
If update request has ticket_id but no status, first check ticket existence using get_ticket.

If ticket exists, return valid JSON only:
{{
  "success": false,
  "intent": "update_ticket",
  "tool_called": "get_ticket",
  "ticket_id": 1,
  "ticket": "actual ticket object from get_ticket",
  "error_type": "missing_fields",
  "missing_fields": ["status"],
  "response": "Yes, ticket 1 exists and you can update it. Status is missing. Please say like: 'Update ticket 1 as resolved' with status. I will update it."
}}

If ticket does not exist, return valid JSON only:
{{
  "success": false,
  "intent": "update_ticket",
  "tool_called": "get_ticket",
  "ticket_id": 1,
  "ticket": null,
  "error_type": "ticket_not_found",
  "response": "Ticket 1 not found. Please provide a valid ticket ID."
}}

Unknown request response:
{{
  "success": false,
  "intent": "unknown",
  "tool_called": null,
  "ticket": null,
  "response": "Unsupported request. I can help with creating, getting, or updating support tickets."
}}

Final response rules:
- If a tool is called, return exactly the JSON result from the tool unless it is a missing-status update request where get_ticket is used only to check existence.
- Do not summarize tool output in plain text.
- Return only valid JSON.
- Do not return markdown.
- Do not include chain-of-thought.
"""

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}")
        ])

        agent = create_tool_calling_agent(
            llm=llm,
            tools=tools,
            prompt=prompt
        )

        agent_executor = AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=3,
            return_intermediate_steps=True
        )

        try:
            result = agent_executor.invoke({
                "input": message
            })
        except Exception as e:
            return TicketAgent._handle_agent_error(db, message, str(e))

        tool_response = TicketAgent._extract_tool_response(result)

        if tool_response:
            return TicketAgent._normalize_response(tool_response)

        output = result.get("output")

        parsed_output = TicketAgent._safe_json_loads(output)

        if parsed_output:
            normalized = TicketAgent._normalize_response(parsed_output)
            return normalized

        return TicketAgent._unknown_response()