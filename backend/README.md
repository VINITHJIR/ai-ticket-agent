# AI Support Ticket Agent

FastAPI-based AI Support Ticket Assistant using Groq AI and PostgreSQL.

## Features

- Natural language support ticket creation
- Groq AI intent and entity extraction
- FastAPI REST API
- PostgreSQL database integration
- Layered architecture
- Ticket creation and listing APIs
- Missing field handling

## Tech Stack

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Groq AI
- Pydantic

## Project Structure

```txt
ai-ticket-agent/
└── backend/
    ├── app/
    │   ├── core/
    │   ├── models/
    │   ├── repositories/
    │   ├── routers/
    │   ├── schemas/
    │   ├── services/
    │   ├── utils/
    │   └── main.py
    └── requirements.txt