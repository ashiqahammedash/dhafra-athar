import os
import json

from app.services.impact_service import (
    get_regional_impact
)

from app.services.discovery_service import (
    get_emerging_opportunities
)


def build_base_intelligence_context():

    impact = get_regional_impact()

    metrics = impact["metrics"]

    opportunities = get_emerging_opportunities()

    def aed(value):
        return round(value / 100, 2)

    return {
        "data_type": "Simulated demonstration dataset",
        "currency": "AED",

        "exchange": {
            "unique_opportunities":
                metrics["unique_opportunities"],
            "pending_requests":
                metrics["pending_requests"],
            "pending_value_aed":
                aed(metrics["pending_value_fils"]),
            "confirmed_requests":
                metrics["confirmed_requests"],
            "confirmed_value_aed":
                aed(metrics["confirmed_value_fils"])
        },

        "recover": {
            "unmet_requests":
                metrics["unmet_requests"],
            "unmet_value_aed":
                aed(metrics["unmet_value_fils"]),
            "recovery_journeys":
                metrics["recovery_journeys"],
            "recovered_completed":
                metrics["recovered_completed"],
            "recovered_completed_value_aed":
                aed(metrics[
                    "recovered_completed_value_fils"
                ])
        },

        "discover": [
            {
                "experience": item["experience"],
                "community": item["community"],
                "recorded_interests":
                    item["interest_count"],
                "potential_participants":
                    item["participants"],
                "indicative_value_aed":
                    aed(item["potential_value_fils"]),
                "average_budget_aed":
                    aed(item["average_budget_fils"]),
                "signal": item["signal"]
            }
            for item in opportunities[:10]
        ],

        "impact": {
            "completed_experiences":
                metrics["completed_experiences"],
            "completed_value_aed":
                aed(metrics["completed_value_fils"]),
            "participants_served":
                metrics["participants_served"],
            "businesses_benefited":
                metrics["businesses_benefited"],
            "communities_benefited":
                metrics["communities_benefited"],
            "excluded_records":
                metrics["excluded_records"]
        },

        "economic_flows": [
            {
                "origin": item["origin"],
                "destination": item["destination"],
                "participants": item["participants"],
                "completed_value_aed":
                    aed(item["value_fils"])
            }
            for item in impact["flows"][:10]
        ]
    }


def generate_intelligence_brief():

    context = build_intelligence_context()

    if not os.environ.get("OPENAI_API_KEY"):

        return {
            "mode": "database_only",
            "context": context,
            "analysis": (
                "AI provider is not configured. "
                "Database intelligence remains available."
            )
        }

    from openai import OpenAI

    client = OpenAI(
        timeout=30.0,
        max_retries=0
    )

    instructions = """
You are Athar Intelligence, an advisory AI for Al Dhafra.

Analyze the supplied aggregate demonstration data.

Connect the four capabilities:
Exchange, Recover, Discover and Impact.

Provide:
1. Current economic situation.
2. Most important recovery opportunity.
3. Emerging market opportunity.
4. Practical actions for local businesses.
5. Evidence limitations and validation requirements.

Use only the supplied figures.

Distinguish completed experiences, confirmed bookings,
unmet requests and early visitor interests.

All monetary values are simulated, not actual revenue.
Do not add overlapping economic lifecycle values.
Do not treat browser sessions as verified individuals.
Do not invent businesses, demand, partnerships or outcomes.

Recommendations must be advisory.
Do not promise bookings, payments or business success.

Return concise, practical recommendations.

FORMATTING REQUIREMENTS:
Use plain text numbered section headings.
Use short paragraphs and simple bullet points.
Do not use Markdown heading symbols.
Do not use asterisks for bold formatting.
Use blank lines between sections.
Keep the report professional and presentation-ready.
"""

    response = client.responses.create(
        model=os.environ.get(
            "ATHAR_AI_MODEL",
            "gpt-6.1-terra"
        ),
        instructions=instructions,
        input=json.dumps(
            context,
            ensure_ascii=False,
            indent=2
        ),
        reasoning={"effort": "low"},
        max_output_tokens=2000,
        store=False
    )

    analysis = response.output_text.strip()

    if not analysis:
        raise RuntimeError("AI returned no analysis.")

    return {
        "mode": "ai_generated",
        "context": context,
        "analysis": analysis
    }


# ==========================================
# REVERSE TOURISM INTELLIGENCE INTEGRATION
# ==========================================

def build_intelligence_context():

    from app.services.reverse_tourism_service import (
        get_reverse_tourism_summary
    )

    context = build_base_intelligence_context()

    summary = get_reverse_tourism_summary()

    context["reverse_tourism"] = {

        "registered_interests": summary["total_interests"],

        "cities_reached": summary["total_cities"],

        "demand_clusters": summary["total_clusters"],

        "indicative_value_aed": (
            summary["potential_value_fils"] / 100
        ),

        "clusters": [

            {
                "city": cluster["city"],

                "category": cluster["category"],

                "registered_interests": (
                    cluster["interest_count"]
                ),

                "indicative_value_aed": (
                    cluster["potential_value_fils"] / 100
                ),

                "average_budget_aed": (
                    cluster["average_budget_fils"] / 100
                ),

                "frequency_preferences": (
                    cluster["frequency_counts"]
                ),

                "source_festivals": (
                    cluster["source_festivals"]
                ),

                "suggested_channel": (
                    cluster["suggested_channel"]
                ),

                "signal": cluster["signal"]
            }

            for cluster in summary["clusters"][:10]
        ],

        "limitations": [
            "Demonstration data only.",
            "Interest counts are not verified unique customers.",
            "Budgets are indicative per occasion.",
            "No confirmed orders or recurring revenue.",
            "Demand thresholds are provisional.",
            "Commercial feasibility requires validation."
        ]
    }

    return context
