import pytest
from unittest.mock import patch

from app import create_app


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


def test_create_ticket(client):

    with patch("app.routes.tickets.process_ticket") as mock_ai:

        mock_ai.return_value = {
            "category": "billing",
            "priority": "high",
            "assigned_team": "Billing Team"
        }

        response = client.post(
            "/tickets/",
            json={
                "customer_name": "Rahul",
                "complaint": "I was charged twice"
            }
        )

    assert response.status_code == 201

    data = response.get_json()

    assert data["status"] == "classified"
    assert data["category"] == "billing"
    assert data["priority"] == "high"


def test_missing_customer_name(client):

    response = client.post(
        "/tickets/",
        json={
            "complaint": "My payment failed"
        }
    )

    assert response.status_code == 400


def test_ai_failure_preserves_ticket(client):

    with patch(
        "app.routes.tickets.process_ticket",
        side_effect=RuntimeError("Simulated AI failure")
    ):

        response = client.post(
            "/tickets/",
            json={
                "customer_name": "Rahul",
                "complaint": "My account payment failed"
            }
        )

    assert response.status_code == 202

    data = response.get_json()

    assert data["status"] == "pending"

    ticket_id = data["ticket_id"]

    # Verify that the ticket was actually saved
    saved_ticket = client.get(f"/tickets/{ticket_id}")

    assert saved_ticket.status_code == 200
    assert saved_ticket.get_json()["status"] == "pending"


def test_ticket_not_found(client):

    response = client.get("/tickets/nonexistent-ticket")

    assert response.status_code == 404

def test_pending_ticket_can_be_retried(client):

    with patch(
        "app.routes.tickets.process_ticket",
        side_effect=RuntimeError("Simulated outage")
    ):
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

        retry_response = client.post("/tickets/retry-pending")

    assert retry_response.status_code == 200

    result = retry_response.get_json()

    assert result["checked"] == 1
    assert result["classified"] == 1
    assert result["still_pending"] == 0

    saved_ticket = client.get(f"/tickets/{ticket_id}")

    assert saved_ticket.get_json()["status"] == "classified"