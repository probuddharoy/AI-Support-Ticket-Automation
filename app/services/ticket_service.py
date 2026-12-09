from app.services.ai_service import classify_complaint


TEAM_ROUTING = {
    "billing": "Billing Team",
    "account_access": "Account Access Team",
    "technical_support": "Technical Support Team",
    "general_support": "General Support Team"
}


def process_ticket(complaint):

    result = classify_complaint(complaint)

    category = result["category"]

    result["assigned_team"] = TEAM_ROUTING[category]

    return result