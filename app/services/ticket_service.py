#this is where the tickets are processed
import logging

from app.services.ai_service import classify_complaint
from app.database.db import get_db

logger = logging.getLogger(__name__)

TEAM_ROUTING = {
    "billing": "Billing Team",
    "account_access": "Account Access Team",
    "technical_support": "Technical Support Team",
    "general_support": "General Support Team"
}

#this part sends the ticket to the ai_service to classify it
def process_ticket(complaint):

    result = classify_complaint(complaint)

    category = result["category"]
    result["assigned_team"] = TEAM_ROUTING[category]

    return result

#this codeblock is used to check if any ticket is pending in the db and then try to classify it again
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
                SET status = ?,
                    category = ?,
                    priority = ?,
                    assigned_team = ?,
                    classification_source = ?
                WHERE id = ?
                """,
                (
                    "classified",
                    classification["category"],
                    classification["priority"],
                    classification["assigned_team"],
                    classification.get("classification_source", "unknown"),
                    ticket["id"]
                )
            )

            db.commit()
            classified_count += 1

        except Exception:
            db.rollback()

            logger.exception(
                "Retry failed for ticket %s", ticket["id"]
            )

            failed_count += 1

    return {
        "checked": len(pending_tickets),
        "classified": classified_count,
        "still_pending": failed_count
    }