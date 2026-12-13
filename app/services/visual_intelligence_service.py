from app.services.impact_service import get_regional_impact

from app.services.discovery_service import (
    get_emerging_opportunities
)

from app.services.reverse_tourism_service import (
    get_reverse_tourism_summary,
    HOME_CITIES
)


def get_visual_intelligence():

    impact = get_regional_impact()
    metrics = impact["metrics"]

    reverse = get_reverse_tourism_summary()
    discovery = get_emerging_opportunities()

    def aed(value):
        return round(value / 100, 2)

    # Main dashboard numbers

    kpis = {
        "customer_requests":
            metrics["unique_opportunities"],

        "missed_business_aed":
            aed(metrics["unmet_value_fils"]),

        "future_interest_aed":
            aed(reverse["potential_value_fils"]),

        "completed_business_aed":
            aed(metrics["completed_value_fils"]),

        "people_served":
            metrics["participants_served"],

        "businesses_helped":
            metrics["businesses_benefited"]
    }

    # Compare economic opportunity values

    comparisons = [

        {
            "label": "Future buying interest",
            "value": aed(reverse["potential_value_fils"]),
            "color": "teal"
        },

        {
            "label": "Unfulfilled requests",
            "value": aed(metrics["unmet_value_fils"]),
            "color": "gold"
        },

        {
            "label": "Confirmed requests",
            "value": aed(metrics["confirmed_value_fils"]),
            "color": "green"
        },

        {
            "label": "Waiting for confirmation",
            "value": aed(metrics["pending_value_fils"]),
            "color": "blue"
        },

        {
            "label": "Completed experiences",
            "value": aed(metrics["completed_value_fils"]),
            "color": "dark-green"
        }
    ]

    comparisons.sort(
        key=lambda item: item["value"],
        reverse=True
    )

    maximum = max(
        (item["value"] for item in comparisons),
        default=0
    )

    for item in comparisons:

        item["percentage"] = round(
            item["value"] / maximum * 100, 1
        ) if maximum else 0

    # Customer request status

    statuses = [

        {
            "label": "Waiting",
            "count": metrics["pending_requests"],
            "color": "blue"
        },

        {
            "label": "Confirmed",
            "count": metrics["confirmed_requests"],
            "color": "teal"
        },

        {
            "label": "Not fulfilled",
            "count": metrics["unmet_requests"],
            "color": "gold"
        },

        {
            "label": "Completed",
            "count": metrics["completed_experiences"],
            "color": "dark-green"
        }
    ]

    total = metrics["unique_opportunities"]

    for item in statuses:

        item["percentage"] = round(
            item["count"] / total * 100, 1
        ) if total else 0

    # What customers are looking for

    opportunities = []

    for item in discovery:

        opportunities.append({

            "title": item["experience"],

            "location": item["community"],

            "type": "New local experience",

            "interest_count": item["interest_count"],

            "participants": item["participants"],

            "value": aed(item["potential_value_fils"]),

            "next_step":
                "Check local providers and customer interest."
        })

    for item in reverse["clusters"]:

        opportunities.append({

            "title": item["category"],

            "location": item["city"],

            "type": "Customers beyond Al Dhafra",

            "interest_count": item["interest_count"],

            "participants": None,

            "value": aed(item["potential_value_fils"]),

            "next_step": item["suggested_channel"]
        })

    opportunities.sort(
        key=lambda item: item["value"],
        reverse=True
    )

    # Where potential customers are located

    cities = {

        key: {
            "city": name,
            "interests": 0,
            "value_fils": 0
        }

        for key, name in HOME_CITIES.items()
    }

    for cluster in reverse["clusters"]:

        city = cities[cluster["city_key"]]

        city["interests"] += cluster["interest_count"]

        city["value_fils"] += (
            cluster["potential_value_fils"]
        )

    city_comparison = list(cities.values())

    max_city_value = max(
        (item["value_fils"] for item in city_comparison),
        default=0
    )

    for item in city_comparison:

        item["value"] = aed(item["value_fils"])

        item["percentage"] = round(
            item["value_fils"] / max_city_value * 100, 1
        ) if max_city_value else 0

    city_comparison.sort(
        key=lambda item: item["value"],
        reverse=True
    )

    # Successful recovery journeys

    recovery_stories = []

    for journey in impact["journeys"]:

        if not journey["recovered"]:
            continue

        if journey["status"] != "redeemed":
            continue

        original = aed(journey["original_value_fils"])
        completed = aed(journey["current_value_fils"])

        recovery_stories.append({

            "origin": journey["origin"],

            "destination": journey["destination"],

            "business": journey["business"],

            "participants": journey["quantity"],

            "original_value": original,

            "completed_value": completed,

            "value_difference": round(
                completed - original, 2
            ),

            "transfers": journey["transfer_count"]
        })

    return {

        "kpis": kpis,

        "comparisons": comparisons,

        "statuses": statuses,

        "opportunities": opportunities,

        "cities": city_comparison,

        "recovery_stories": recovery_stories,

        "is_demo": True
    }
