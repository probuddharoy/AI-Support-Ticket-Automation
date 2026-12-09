def classify_complaint(complaint):

    text = complaint.lower()

    if any(word in text for word in [
        "charged", "payment", "refund", "billing", "subscription"
    ]):
        category = "billing"

    elif any(word in text for word in [
        "login", "password", "locked", "account", "access"
    ]):
        category = "account_access"

    elif any(word in text for word in [
        "error", "crash", "bug", "slow", "not working"
    ]):
        category = "technical_support"

    else:
        category = "general_support"

    if any(word in text for word in [
        "fraud", "urgent", "money stolen", "charged twice"
    ]):
        priority = "high"

    elif any(word in text for word in [
        "unable", "cannot", "can't", "not working", "error"
    ]):
        priority = "medium"

    else:
        priority = "low"

    return {
        "category": category,
        "priority": priority
    }