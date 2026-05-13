import json
from sqlalchemy.orm import Session

from langchain_groq import ChatGroq
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate

from app.core.config import settings
from app.tools.ticket_tools import get_ticket_tools


class TicketAgent:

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
    def _safe_json_loads(value):
        try:
            if isinstance(value, dict):
                return value

            if isinstance(value, str):
                return json.loads(value)

            return None
        except Exception:
            return None

    @staticmethod
    def _normalize_response(response):
        """
        Convert weak/short unknown responses into professional API response.
        Example:
        {"error": "unknown intent"} -> standard unknown response.
        """
        if not response:
            return None

        if isinstance(response, dict):
            error_value = str(response.get("error", "")).lower()
            intent_value = str(response.get("intent", "")).lower()

            if "unknown" in error_value or intent_value == "unknown":
                # If it already has success/tool_called/response, keep it professional
                return {
                    "success": response.get("success", False),
                    "intent": "unknown",
                    "tool_called": response.get("tool_called", None),
                    "ticket": response.get("ticket", None),
                    "response": response.get(
                        "response",
                        "Unsupported request. I can help with creating, getting, or updating support tickets."
                    )
                }

            return response

        return response

    @staticmethod
    def _simple_intent_guard(message: str):
        import re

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
            r"(update|change|mark|set|resolve|close)\s+ticket\s*(id)?\s*(\d+).*?(created|open|in_progress|resolved|closed)",
            text
        )
        if update_match:
            return {
                "intent": "update_ticket",
                "ticket_id": int(update_match.group(3)),
                "status": update_match.group(4)
            }

        return None

    @staticmethod
    def _extract_tool_response(result):
        """
        Extract actual tool JSON output from LangChain intermediate steps.
        This is the most reliable response because tools return structured JSON.
        """
        intermediate_steps = result.get("intermediate_steps", [])

        if not intermediate_steps:
            return None

        last_step = intermediate_steps[-1]

        # LangChain usually returns tuple: (AgentAction, observation)
        if isinstance(last_step, tuple) and len(last_step) == 2:
            observation = last_step[1]
            parsed = TicketAgent._safe_json_loads(observation)

            if parsed:
                return TicketAgent._normalize_response(parsed)

        return None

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
2. If the user says update, change, mark, resolve, close, reopen, or set status for a ticket, you MUST call update_ticket.
3. If the user says create, raise, open, add, or generate a new ticket, you MUST call create_ticket.
4. Do NOT call create_ticket for get/show/search requests.
5. Do NOT invent ticket details.
6. Do NOT create sample/test tickets unless the user explicitly asks to create a ticket.
7. If required information is missing, do NOT call any tool.
8. If the request is unrelated to support tickets, do NOT call any tool.

Intent examples:
- Get ticket 1 means call get_ticket with ticket_id 1.
- Show ticket id 12 means call get_ticket with ticket_id 12.
- Find ticket 5 means call get_ticket with ticket_id 5.
- Update ticket 12 status to resolved means call update_ticket with ticket_id 12 and status resolved.
- Mark ticket 7 as closed means call update_ticket with ticket_id 7 and status closed.
- Create high priority ticket for login issue assigned to backend team means call create_ticket.
- Raise ticket for payment issue means missing priority and team, so do not call tool.

Tool rules:
- create_ticket requires title, priority, team, description.
- get_ticket requires ticket_id.
- update_ticket requires ticket_id and status.
- Priority must be one of: high, medium, low.
- Team must be one of: backend, frontend, devops, qa, support.
- Status must be one of: created, open, in_progress, resolved, closed.

Final response rules:
- If a tool is called, return exactly the JSON result from the tool.
- Do not summarize tool output in plain text.
- Return only valid JSON.
- Do not return markdown.
- Do not include chain-of-thought.
- For unrelated requests, respond with unknown intent in valid JSON.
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

        result = agent_executor.invoke({
            "input": message
        })

        # 1. Prefer actual tool output
        tool_response = TicketAgent._extract_tool_response(result)

        if tool_response:
            return TicketAgent._normalize_response(tool_response)

        # 2. If no tool was called, parse final LLM output
        output = result.get("output")

        parsed_output = TicketAgent._safe_json_loads(output)

        if parsed_output:
            normalized = TicketAgent._normalize_response(parsed_output)
            return normalized

        # 3. Unknown fallback
        return TicketAgent._unknown_response()