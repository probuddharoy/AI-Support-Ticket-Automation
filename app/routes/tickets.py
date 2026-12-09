from flask import Blueprint, request, jsonify
from uuid import uuid4
from app.database.db import get_db

tickets_bp = Blueprint("tickets", __name__)


@tickets_bp.post("/")
def create_ticket():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON request"}), 400

    customer_name = data.get("customer_name")
    complaint = data.get("complaint")

    if not customer_name or not complaint:
        return jsonify({"error": "Customer name and complaint are required"}), 400

    ticket_id = str(uuid4())

    db = get_db()

    db.execute(
        """
        INSERT INTO tickets (id, customer_name, complaint, status)
        VALUES (?, ?, ?, ?)
        """,
        (ticket_id, customer_name, complaint, "received")
    )

    db.commit()

    return jsonify({
        "ticket_id": ticket_id,
        "customer_name": customer_name,
        "complaint": complaint,
        "status": "received"
    }), 201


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