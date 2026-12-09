import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError("Gemini API key not found!")

client = genai.Client(api_key=api_key)

response = client.interactions.create(
    model="gemini-3.8-flash",
    input="""
    Classify this customer complaint:

    I was charged twice for my subscription.

    Identify the category, priority and appropriate
    support team.
    """
)

print(response.output_text)