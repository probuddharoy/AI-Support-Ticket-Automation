#this program is used to make the ticket and find the ticket

from flask import Blueprint, request, jsonify,current_app
from uuid import uuid4

from app.database.db import get_db
from app.services.ticket_service import (
    process_ticket,
    retry_pending_tickets
)

tickets_bp = Blueprint("tickets", __name__)

#function to create a ticket, check whether the entry sent is valid and enter it into the database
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

    db.execute(
        """
        INSERT INTO tickets
        (id, customer_name, complaint, status)
        VALUES (?, ?, ?, ?)
        """,
        (ticket_id, customer_name, complaint, "pending")
    )

    db.commit()

    return jsonify({
        "ticket_id": ticket_id,
        "customer_name": customer_name,
        "status": "pending",
        "message": "Complaint received. AI classification is pending."
    }), 202

#fuction to fetch an existing ticket using its unique id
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

#function to make the tickets that are in the pending state retry
@tickets_bp.post("/retry-pending")
def retry_pending():

    result = retry_pending_tickets()

    print("RETRY RESULT TYPE:", type(result))
    print("RETRY RESULT VALUE:", repr(result))

    return jsonify(result), 200
