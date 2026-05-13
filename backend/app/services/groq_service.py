import requests
import json
from app.core.config import settings


class GroqService:

    @staticmethod
    def analyze_user_request(user_message: str):
        url = "https://api.groq.com/openai/v1/chat/completions"

        headers = {
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json"
        }

        system_prompt = """
You are an AI Support Ticket Assistant.

Your job:
1. Understand the user's request.
2. Identify the intent.
3. Extract ticket details.
4. Return only valid JSON.
5. Do not return explanation.
6. Do not return markdown.
7. Do not include chain-of-thought.

Allowed intents:
- create_ticket
- get_ticket
- unknown

Extract these fields:
- title
- priority
- team
- description

Allowed priority values:
- high
- medium
- low

Allowed team values:
- backend
- frontend
- devops
- qa
- support

If any value is missing, return null for that field.

JSON format:
{
  "intent": "create_ticket",
  "title": "Login Issue",
  "priority": "high",
  "team": "backend",
  "description": "User is facing login issue"
}

Few-shot examples:

User: Create a high-priority ticket for login issue and assign it to backend team.
Output:
{
  "intent": "create_ticket",
  "title": "Login Issue",
  "priority": "high",
  "team": "backend",
  "description": "Login issue"
}

User: Raise low priority ticket for button alignment issue to frontend team.
Output:
{
  "intent": "create_ticket",
  "title": "Button Alignment Issue",
  "priority": "low",
  "team": "frontend",
  "description": "Button alignment issue"
}

User: Create ticket for server down issue.
Output:
{
  "intent": "create_ticket",
  "title": "Server Down Issue",
  "priority": null,
  "team": null,
  "description": "Server down issue"
}

User: Hello, how are you?
Output:
{
  "intent": "unknown",
  "title": null,
  "priority": null,
  "team": null,
  "description": null
}
"""

        payload = {
            "model": settings.GROQ_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_message
                }
            ],
            "temperature": 0.1,
            "response_format": {
                "type": "json_object"
            }
        }

        response = requests.post(url, headers=headers, json=payload, timeout=30)

        if response.status_code != 200:
            raise Exception(f"Groq API Error: {response.text}")

        result = response.json()

        ai_content = result["choices"][0]["message"]["content"]

        return json.loads(ai_content)