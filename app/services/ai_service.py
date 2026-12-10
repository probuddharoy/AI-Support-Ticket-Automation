#this is where the gemini api is and it also has the mock check as well

import json
import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

MODEL = "gemini-3.8-flash"
#this is the block which sends the classificiation schema to gemini so that i classifies based on that
CLASSIFICATION_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {
            "type": "string",
            "enum": [
                "billing",
                "account_access",
                "technical_support",
                "general_support"
            ]
        },
        "priority": {
            "type": "string",
            "enum": ["low", "medium", "high"]
        }
    },
    "required": ["category", "priority"]
}
#check if ai is currently available(added this check since the gemini api i am using is free tier and has limit)
def is_ai_enabled():
    return os.getenv(
        "AI_ENABLED", "false"
    ).strip().lower() in ("true", "1", "yes", "on")

#if ai aint working, the program is going to use this mock classification to get classifications faster
def mock_classification(complaint):

    text = complaint.lower()

    if any(word in text for word in [
        "charged", "payment", "refund",
        "billing", "subscription"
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
        "fraud", "urgent", "money stolen",
        "charged twice", "unauthorized"
    ]):
        priority = "high"

    elif any(word in text for word in [
        "unable", "cannot", "can't",
        "not working", "error", "failed"
    ]):
        priority = "medium"

    else:
        priority = "low"

    return {
        "category": category,
        "priority": priority,
        "classification_source": "mock"
    }

#if ai is available then it sends the entry to gemini for classification
def classify_complaint(complaint):
    if not is_ai_enabled():
        return mock_classification(complaint)
    
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("Gemini API key not found")

    client = genai.Client(api_key=api_key)

    response = client.interactions.create(
        model=MODEL,
        input=f"""
        Classify this customer complaint.

        Categories:
        - billing
        - account_access
        - technical_support
        - general_support

        Priorities:
        - high: fraud, security issues, financial loss
          or serious service disruption.
        - medium: normal payment, account access
          or technical problems.
        - low: general enquiries and minor issues.

        Complaint:
        {complaint}
        """,
        response_format=CLASSIFICATION_SCHEMA,
        store=False
    )

    if not response.output_text:
        raise ValueError("Gemini returned an empty response")

    result = json.loads(response.output_text)

    if result["category"] not in [
        "billing",
        "account_access",
        "technical_support",
        "general_support"
    ]:
        raise ValueError("Invalid category returned by Gemini")

    if result["priority"] not in ["low", "medium", "high"]:
        raise ValueError("Invalid priority returned by Gemini")
    result["classification_source"] = "gemini"
    return result