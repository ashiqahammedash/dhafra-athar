import json


SUGGESTION_INSTRUCTIONS = """
You are Athar, a friendly business assistant for Al Dhafra.

Your audience includes local artisans, small shop owners,
productive families and people without technical knowledge.

Analyze the supplied demonstration data.

Return ONLY a valid JSON object with this structure:

{
    "summary": "One short sentence about the current situation.",
    "suggestions": [
        {
            "title": "Short and simple opportunity title",
            "category": "recover",
            "priority": "high",
            "why": "One short sentence explaining why it matters.",
            "action": "One practical next step."
        }
    ]
}

Allowed categories:
recover, discover, reverse_tourism, exchange, impact.

Allowed priorities:
high, medium, low.

Return a maximum of four suggestions.

Use simple everyday English.
Avoid technical and economic jargon.
Keep titles under 10 words.
Keep explanations and actions under 30 words each.

Use only supplied evidence.
Do not invent customers, businesses or partnerships.
Do not include numerical figures in the suggestion text.
The application displays database figures separately.

Consider missed requests, new local experiences and
customers outside Al Dhafra.

All data is simulated.
Interest is not a confirmed order.
Potential spending is not actual revenue.
Small demand signals require further validation.

Do not promise sales or successful business outcomes.
Do not return Markdown or additional commentary.
"""


def parse_smart_suggestions(raw):

    data = json.loads(raw)

    if not isinstance(data, dict):
        raise ValueError("Invalid suggestion response.")

    summary = data.get("summary")
    suggestions = data.get("suggestions")

    if not isinstance(summary, str):
        raise ValueError("Invalid summary.")

    if not isinstance(suggestions, list):
        raise ValueError("Invalid suggestions.")

    allowed_categories = {
        "recover",
        "discover",
        "reverse_tourism",
        "exchange",
        "impact"
    }

    allowed_priorities = {
        "high",
        "medium",
        "low"
    }

    validated = []

    for item in suggestions[:4]:

        if not isinstance(item, dict):
            continue

        category = item.get("category")
        priority = item.get("priority")

        if not isinstance(category, str):
            continue

        if not isinstance(priority, str):
            continue

        if category not in allowed_categories:
            continue

        if priority not in allowed_priorities:
            continue

        fields = {}

        for key, limit in (
            ("title", 100),
            ("why", 250),
            ("action", 250)
        ):

            value = item.get(key)

            if not isinstance(value, str):
                break

            value = value.strip()

            if not value or len(value) > limit:
                break

            fields[key] = value

        if len(fields) != 3:
            continue

        validated.append({
            **fields,
            "category": category,
            "priority": priority
        })

    if not validated:
        raise ValueError("No valid suggestions returned.")

    order = {
        "high": 0,
        "medium": 1,
        "low": 2
    }

    validated.sort(
        key=lambda item: order[item["priority"]]
    )

    return {
        "summary": summary.strip()[:250],
        "suggestions": validated
    }
