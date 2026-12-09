import json
import os
from google import genai


MODEL = "gemini-3.8-flash"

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


def classify_complaint(complaint):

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

    return result