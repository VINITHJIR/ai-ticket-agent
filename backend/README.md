# AI Ticket Agent Backend

AI Ticket Agent is a FastAPI-based backend application that uses a LangChain tool-calling agent with Groq LLM to manage support tickets.

The agent can understand natural language requests, select the correct tool, execute database operations, and return structured JSON responses.

## Features

- Create support tickets from natural language
- Get ticket details by ticket ID
- Update ticket status
- LangChain tool-calling agent
- Groq LLM integration
- PostgreSQL database
- FastAPI layered architecture
- Structured error responses
- Swagger API documentation

## Tech Stack

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- LangChain
- LangChain Groq
- Groq LLM
- Pydantic
- Uvicorn
- Pytest

## Folder Structure

```txt
backend/
│
├── app/
│   ├── agents/
│   │   └── ticket_agent.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   └── database.py
│   │
│   ├── models/
│   │   └── ticket_model.py
│   │
│   ├── repositories/
│   │   └── ticket_repository.py
│   │
│   ├── routers/
│   │   ├── agent_router.py
│   │   └── ticket_router.py
│   │
│   ├── schemas/
│   │   ├── agent_schema.py
│   │   └── ticket_schema.py
│   │
│   ├── services/
│   │   ├── agent_service.py
│   │   ├── groq_service.py
│   │   └── ticket_service.py
│   │
│   ├── tools/
│   │   └── ticket_tools.py
│   │
│   ├── utils/
│   │   └── json_parser.py
│   │
│   └── main.py
│
├── .env.example
├── requirements.txt
└── README.md

Agent Tools

The LangChain agent has access to three tools:

1. create_ticket

Creates a new support ticket.

Example request:

{
  "message": "Create a high-priority ticket for login issue and assign it to backend team."
}

Example response:

{
  "success": true,
  "intent": "create_ticket",
  "tool_called": "create_ticket",
  "ticket": {
    "id": 1,
    "title": "Login Issue",
    "priority": "high",
    "team": "backend",
    "description": "User is unable to log in to the system.",
    "status": "created",
    "created_at": "2026-05-13 15:44:54.904590+05:30"
  },
  "response": "High-priority ticket has been created successfully."
}


2. get_ticket

Fetches a ticket by ID.

Example request:

{
  "message": "Get ticket 1"
}

Example response:

{
  "success": true,
  "intent": "get_ticket",
  "tool_called": "get_ticket",
  "ticket_id": 1,
  "ticket": {
    "id": 1,
    "title": "Login Issue",
    "priority": "high",
    "team": "backend",
    "description": "User is unable to log in to the system.",
    "status": "created",
    "created_at": "2026-05-13 15:44:54.904590+05:30"
  },
  "response": "Ticket fetched successfully."
}


3. update_ticket

Updates ticket status.

Example request:

{
  "message": "Update ticket 1 status to resolved"
}

Example response:

{
  "success": true,
  "intent": "update_ticket",
  "tool_called": "update_ticket",
  "ticket_id": 1,
  "status": "resolved",
  "ticket": {
    "id": 1,
    "title": "Login Issue",
    "priority": "high",
    "team": "backend",
    "description": "User is unable to log in to the system.",
    "status": "resolved",
    "created_at": "2026-05-13 15:44:54.904590+05:30"
  },
  "response": "Ticket status updated successfully."
}


Unknown Intent Example

Request:

{
  "message": "What is the weather today?"
}

Response:

{
  "success": false,
  "intent": "unknown",
  "tool_called": null,
  "ticket": null,
  "response": "Unsupported request. I can help with creating, getting, or updating support tickets."
}


Setup Instructions


1. Clone the repository
git clone <your-github-repo-url>
cd ai-ticket-agent/backend

2. Create virtual environment
python -m venv venv

Activate virtual environment:

Windows:

venv\Scripts\activate

Linux/Mac:

source venv/bin/activate
3. Install dependencies
pip install -r requirements.txt
4. Configure environment variables

Create .env file inside backend/:

DATABASE_URL=postgresql://postgres:your_password@localhost:5432/ai_ticket_db
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

5. Create PostgreSQL database

Create database:

CREATE DATABASE ai_ticket_db;
6. Run FastAPI server
python -m uvicorn app.main:app --reload

Server will run at:

http://127.0.0.1:8000

Swagger docs:

http://127.0.0.1:8000/docs
API Endpoint
POST /api/v1/agent

Request body:

{
  "message": "Create a high-priority ticket for login issue and assign it to backend team."
}
Error Handling

The application handles:

Unknown intent
Missing required fields
Ticket not found
Invalid priority
Invalid team
Invalid status
LLM/tool response parsing issues
Project Flow
User Request
   ↓
FastAPI Router
   ↓
Agent Service
   ↓
LangChain Tool-Calling Agent
   ↓
Tool Selection
   ↓
Ticket Service
   ↓
Repository Layer
   ↓
PostgreSQL Database
   ↓
Structured JSON Response


## Running Tests

```bash
python -m pytest


Author

Vinithji Ramudurai