"""Read-only, explainable actions grounded in the current demo database."""
from datetime import datetime, timezone

from app.models import DemandRequest
from app.services.impact_service import get_regional_impact
from app.services.recovery_service import find_recovery_options


def _eligible(demand, now):
    """Only surface a current, consented demo request with a valid pass."""
    if not demand or not demand.is_demo or not demand.consent_given:
        return False
    if demand.status not in ("requested", "unmet", "recovery_proposed"):
        return False
    if not 1 <= demand.quantity <= 10 or demand.quoted_price_fils < 0:
        return False
    if (not demand.offer.is_demo or not demand.offer.business.is_demo
            or not demand.source_festival.is_demo
            or not demand.destination_festival.is_demo
            or demand.offer.festival_id != demand.destination_festival_id
            or demand.source_festival_id == demand.destination_festival_id):
        return False
    athar_pass = demand.athar_pass
    expected_status = "issued" if demand.status == "requested" else "pending_recovery"
    if not athar_pass or athar_pass.status != expected_status:
        return False
    expiry = athar_pass.expires_at
    if expiry:
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        if expiry <= now:
            return False
    return True


def _request_action(demand):
    offer = demand.offer
    base = {
        "title": offer.title,
        "location": offer.business.community.name,
        "source": demand.source_festival.name,
        "business": offer.business.name,
        "count": demand.quantity,
        "count_label": "requested participants",
        "value_fils": demand.potential_value_fils,
        "value_label": "Current request quote",
        "alternative": None,
        "schedule": demand.itinerary.schedule_label if demand.itinerary else None,
        "endpoint": "main.business_dashboard",
        "params": {"business_id": offer.business_id},
        "cta": "Review business requests",
    }
    if demand.status == "requested":
        return dict(base, category="Exchange", priority="high",
                    badge="Awaiting confirmation",
                    why="A visitor has made a request that is awaiting a business decision.",
                    action="Review current capacity and respond through the business portal.",
                    caution="Confirmation requires the provider's authorized action.")

    # Match individual requests independently, not as a simultaneous capacity forecast.
    matches = find_recovery_options(demand)
    if matches:
        match = matches[0]
        base["alternative"] = {
            "business": match["business_name"],
            "available": match["available_places"],
            "price_fils": match["total_price_fils"],
            "difference_fils": match["price_difference_fils"],
            "match_count": len(matches),
            "schedule": match.get("schedule_label"),
        }
        priority, badge = "high", "Alternative found"
        reason = "A compatible local provider has enough current capacity for this entire group."
        if demand.itinerary:
            reason += " The suggested session also fits the visitor's stored itinerary."
        action = "Review the alternative quote and ask the visitor to choose through their Athar Pass."
    else:
        priority, badge = "medium", "No full match"
        reason = "No single compatible provider can currently accommodate this group."
        action = "Check whether a shared experience is practical; obtain visitor and provider approval before proceeding."

        if demand.itinerary:
            reason = "No single provider satisfies both the schedule and capacity constraints."
            action = "Review the planned visit with the visitor; do not promise an unscheduled group split."

    # The Lab is hypothetical and only accepts active original offers.
    if not demand.itinerary and offer.active and offer.price_fils >= 0:
        base.update(endpoint="main.business_opportunity_lab",
                    params={"source": demand.source_festival_id, "offer": offer.id,
                            "quantity": demand.quantity, "run": 1},
                    cta="Explore recovery in the Lab")
    return dict(base, category="Recover", priority=priority, badge=badge,
                why=reason, action=action,
                caution=("No places are held. Illustrative schedule and offer-wide availability may change." if demand.itinerary else "No places are held. Prices and availability may change. The Lab uses current offer prices."))


def build_action_board(context, business_id=None):
    """Rank a bounded shortlist, with no API calls, writes or pass tokens.

    Use verified journey tails from the impact service so transferred and
    completed requests are never surfaced again as open opportunities.
    """
    impact = get_regional_impact()
    ids = [item["current_id"] for item in impact["journeys"]
           if item["status"] in ("requested", "unmet", "recovery_proposed")]
    records = DemandRequest.query.filter(DemandRequest.id.in_(ids)).all() if ids else []
    now = datetime.now(timezone.utc)
    records = [item for item in records if _eligible(item, now)
               and (business_id is None or item.offer.business_id == business_id)]
    records.sort(key=lambda item: (-item.potential_value_fils, item.id))
    recover = []
    exchange = []
    for demand in records:
        entry = _request_action(demand)
        (recover if entry["category"] == "Recover" else exchange).append(entry)

    # Prefer a currently feasible recovery over an unmatched request, then
    # larger existing request quotes, then stable DB ID order above.
    recover.sort(key=lambda item: (item["priority"] != "high", -item["value_fils"]))
    actions = recover[:3] + exchange[:2]

    # Interest is never treated as a booking. Choose the strongest recorded
    # cluster in each category (count first, budget only as a tie-breaker).
    discovery = [item for item in context["discover"] if item["recorded_interests"] > 0]
    discovery.sort(key=lambda item: (-item["recorded_interests"],
                                     -item["indicative_value_aed"], item["community"],
                                     item["experience"]))
    if discovery:
        item = discovery[0]
        actions.append({
            "category": "Discover", "priority": "low", "badge": "Validate interest",
            "title": item["experience"], "location": item["community"],
            "count": item["recorded_interests"], "count_label": "recorded interests",
            "value_fils": round(item["indicative_value_aed"] * 100),
            "value_label": "Indicative interest budget", "alternative": None,
            "why": f'{item["potential_participants"]} potential participants; {item["signal"]}.',
            "action": "Ask local providers to validate demand, costs and a suitable pilot experience.",
            "caution": "Interest is not a confirmed booking or a verified unique customer count.",
            "endpoint": "main.discover", "params": {}, "cta": "Review emerging interests",
        })

    reverse = [item for item in context["reverse_tourism"]["clusters"]
               if item["registered_interests"] > 0]
    reverse.sort(key=lambda item: (-item["registered_interests"],
                                   -item["indicative_value_aed"], item["city"],
                                   item["category"]))
    if reverse:
        item = reverse[0]
        actions.append({
            "category": "Reverse tourism", "priority": "low", "badge": "Validate interest",
            "title": item["category"], "location": item["city"],
            "count": item["registered_interests"], "count_label": "recorded interests",
            "value_fils": round(item["indicative_value_aed"] * 100),
            "value_label": "Indicative per-occasion budgets", "alternative": None,
            "why": f'{item["signal"]}. Recorded interests may support an off-season pilot.',
            "action": f'Assess feasibility of this suggested channel: {item["suggested_channel"]}.',
            "caution": "Requires demand and cost validation; no confirmed orders or recurring revenue.",
            "endpoint": "main.reverse_tourism_dashboard", "params": {}, "cta": "Review future customers",
        })

    actions.sort(key=lambda item: {"high": 0, "medium": 1, "low": 2}[item["priority"]])
    return {
        "actions": actions,
        "eligible_recovery": len(recover),
        "eligible_pending": len(exchange),
        "omitted_requests": max(0, len(recover) - 3) + max(0, len(exchange) - 2),
    }
