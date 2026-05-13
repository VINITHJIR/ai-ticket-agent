from fastapi.testclient import TestClient

from app.main import app
from app.services.agent_service import AgentService


client = TestClient(app)


def test_create_ticket_agent(monkeypatch):
    def mock_process_request(db, message):
        return {
            "success": True,
            "intent": "create_ticket",
            "tool_called": "create_ticket",
            "ticket": {
                "id": 1,
                "title": "Login Issue",
                "priority": "high",
                "team": "backend",
                "description": "Login issue",
                "status": "created",
                "created_at": "2026-05-13 15:44:54"
            },
            "response": "High-priority ticket has been created successfully."
        }

    monkeypatch.setattr(
        AgentService,
        "process_request",
        staticmethod(mock_process_request)
    )

    response = client.post(
        "/api/v1/agent",
        json={
            "message": "Create a high-priority ticket for login issue and assign it to backend team."
        }
    )

    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["intent"] == "create_ticket"
    assert data["tool_called"] == "create_ticket"
    assert data["ticket"]["title"] == "Login Issue"
    assert data["ticket"]["priority"] == "high"
    assert data["ticket"]["team"] == "backend"


def test_get_ticket_agent(monkeypatch):
    def mock_process_request(db, message):
        return {
            "success": True,
            "intent": "get_ticket",
            "tool_called": "get_ticket",
            "ticket_id": 1,
            "ticket": {
                "id": 1,
                "title": "Login Issue",
                "priority": "high",
                "team": "backend",
                "description": "Login issue",
                "status": "created",
                "created_at": "2026-05-13 15:44:54"
            },
            "response": "Ticket fetched successfully."
        }

    monkeypatch.setattr(
        AgentService,
        "process_request",
        staticmethod(mock_process_request)
    )

    response = client.post(
        "/api/v1/agent",
        json={"message": "Get ticket 1"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["intent"] == "get_ticket"
    assert data["tool_called"] == "get_ticket"
    assert data["ticket_id"] == 1
    assert data["ticket"]["id"] == 1


def test_update_ticket_agent(monkeypatch):
    def mock_process_request(db, message):
        return {
            "success": True,
            "intent": "update_ticket",
            "tool_called": "update_ticket",
            "ticket_id": 1,
            "status": "resolved",
            "ticket": {
                "id": 1,
                "title": "Login Issue",
                "priority": "high",
                "team": "backend",
                "description": "Login issue",
                "status": "resolved",
                "created_at": "2026-05-13 15:44:54"
            },
            "response": "Ticket status updated successfully."
        }

    monkeypatch.setattr(
        AgentService,
        "process_request",
        staticmethod(mock_process_request)
    )

    response = client.post(
        "/api/v1/agent",
        json={"message": "Update ticket 1 status to resolved"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["intent"] == "update_ticket"
    assert data["tool_called"] == "update_ticket"
    assert data["ticket_id"] == 1
    assert data["status"] == "resolved"
    assert data["ticket"]["status"] == "resolved"


def test_unknown_intent_agent(monkeypatch):
    def mock_process_request(db, message):
        return {
            "success": False,
            "intent": "unknown",
            "tool_called": None,
            "ticket": None,
            "response": "Unsupported request. I can help with creating, getting, or updating support tickets."
        }

    monkeypatch.setattr(
        AgentService,
        "process_request",
        staticmethod(mock_process_request)
    )

    response = client.post(
        "/api/v1/agent",
        json={"message": "What is the weather today?"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert data["intent"] == "unknown"
    assert data["tool_called"] is None
    assert data["ticket"] is None


def test_missing_message_field():
    response = client.post(
        "/api/v1/agent",
        json={}
    )

    assert response.status_code == 422
