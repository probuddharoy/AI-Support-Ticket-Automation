#this is used to check if all the python files are fine and works as intended

import pytest
from unittest.mock import patch

from app import create_app
from app.services import ai_service


@pytest.fixture()
def app(tmp_path):

    database = tmp_path / "test.sqlite"

    app = create_app({
        "TESTING": True,
        "DATABASE": str(database)
    })

    yield app


@pytest.fixture()
def client(app):
    return app.test_client()


def test_create_ticket_returns_pending(client):

    with patch(
        "app.services.ticket_service.process_ticket"
    ) as mock_ai:

        response = client.post(
            "/tickets/",
            json={
                "customer_name": "Rahul",
                "complaint": "I was charged twice"
            }
        )

    assert response.status_code == 202

    data = response.get_json()

    assert data["status"] == "pending"
    assert data["ticket_id"]

    mock_ai.assert_not_called()

    saved_ticket = client.get(
        f"/tickets/{data['ticket_id']}"
    )

    assert saved_ticket.get_json()["status"] == "pending"


def test_missing_customer_name(client):

    response = client.post(
        "/tickets/",
        json={
            "complaint": "My payment failed"
        }
    )

    assert response.status_code == 400


def test_ticket_not_found(client):

    response = client.get(
        "/tickets/nonexistent-ticket"
    )

    assert response.status_code == 404


def test_pending_ticket_can_be_retried(client):

    response = client.post(
        "/tickets/",
        json={
            "customer_name": "Rahul",
            "complaint": "My payment failed"
        }
    )

    ticket_id = response.get_json()["ticket_id"]

    with patch(
        "app.services.ticket_service.process_ticket"
    ) as mock_process:

        mock_process.return_value = {
            "category": "billing",
            "priority": "medium",
            "assigned_team": "Billing Team"
        }

        retry_response = client.post(
            "/tickets/retry-pending"
        )

    assert retry_response.status_code == 200

    result = retry_response.get_json()

    assert result["checked"] == 1
    assert result["classified"] == 1
    assert result["still_pending"] == 0

    saved_ticket = client.get(
        f"/tickets/{ticket_id}"
    )

    assert saved_ticket.get_json()["status"] == "classified"


def test_retry_failure_keeps_ticket_pending(client):

    response = client.post(
        "/tickets/",
        json={
            "customer_name": "Rahul",
            "complaint": "My account payment failed"
        }
    )

    ticket_id = response.get_json()["ticket_id"]

    with patch(
        "app.services.ticket_service.process_ticket",
        side_effect=RuntimeError("Simulated AI failure")
    ):

        retry_response = client.post(
            "/tickets/retry-pending"
        )

    result = retry_response.get_json()

    assert result["checked"] == 1
    assert result["classified"] == 0
    assert result["still_pending"] == 1

    saved_ticket = client.get(
        f"/tickets/{ticket_id}"
    )

    assert saved_ticket.get_json()["status"] == "pending"

def test_mock_mode_does_not_call_gemini(monkeypatch):

    monkeypatch.setenv("AI_ENABLED", "false")

    with patch("app.services.ai_service.genai.Client") as mock_client:

        result = ai_service.classify_complaint(
            "I was charged twice for my subscription"
        )

    mock_client.assert_not_called()

    assert result["category"] == "billing"
    assert result["priority"] == "high"
    assert result["classification_source"] == "mock"