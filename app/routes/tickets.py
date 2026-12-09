from flask import Blueprint, request, jsonify,current_app
from uuid import uuid4

from app.database.db import get_db
from app.services.ticket_service import (
    process_ticket,
    retry_pending_tickets
)

tickets_bp = Blueprint("tickets", __name__)


@tickets_bp.post("/")
def create_ticket():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON request"}), 400

    customer_name = data.get("customer_name")
    complaint = data.get("complaint")

    if not isinstance(customer_name, str) or not customer_name.strip():
        return jsonify({"error": "Customer name is required"}), 400

    if not isinstance(complaint, str) or not complaint.strip():
        return jsonify({"error": "Complaint is required"}), 400

    ticket_id = str(uuid4())

    db = get_db()

    # First save the complaint
    db.execute(
        """
        INSERT INTO tickets
        (id, customer_name, complaint, status)
        VALUES (?, ?, ?, ?)
        """,
        (ticket_id, customer_name, complaint, "pending")
    )

    db.commit()

    # Then attempt AI classification
    try:
        classification = process_ticket(complaint)

        db.execute(
            """
            UPDATE tickets
            SET status = ?, category = ?, priority = ?, assigned_team = ?
            WHERE id = ?
            """,
            (
                "classified",
                classification["category"],
                classification["priority"],
                classification["assigned_team"],
                ticket_id
            )
        )

        db.commit()

        return jsonify({
            "ticket_id": ticket_id,
            "status": "classified",
            **classification
        }), 201

    except Exception:
        current_app.logger.exception(
            "AI classification failed for ticket %s", ticket_id
        )

        return jsonify({
            "ticket_id": ticket_id,
            "status": "pending",
            "message": "Complaint saved. Classification pending."
        }), 202


@tickets_bp.get("/<ticket_id>")
def get_ticket(ticket_id):

    db = get_db()

    ticket = db.execute(
        "SELECT * FROM tickets WHERE id = ?",
        (ticket_id,)
    ).fetchone()

    if ticket is None:
        return jsonify({"error": "Ticket not found"}), 404

    return jsonify(dict(ticket)), 200

@tickets_bp.post("/retry-pending")
def retry_pending():

    result = retry_pending_tickets()

    return jsonify(result), 200
def retry_pending_tickets():

    db = get_db()

    pending_tickets = db.execute(
        "SELECT id, complaint FROM tickets WHERE status = ?",
        ("pending",)
    ).fetchall()

    classified_count = 0
    failed_count = 0

    for ticket in pending_tickets:
        try:
            classification = process_ticket(ticket["complaint"])

            db.execute(
                """
                UPDATE tickets
                SET status = ?, category = ?, priority = ?, assigned_team = ?
                WHERE id = ?
                """,
                (
                    "classified",
                    classification["category"],
                    classification["priority"],
                    classification["assigned_team"],
                    ticket["id"]
                )
            )

            db.commit()
            classified_count += 1

        except Exception:
            current_app.logger.exception(
                "Retry failed for ticket %s", ticket["id"]
            )
            failed_count += 1

    return jsonify({
        "checked": len(pending_tickets),
        "classified": classified_count,
        "still_pending": failed_count
    }), 200