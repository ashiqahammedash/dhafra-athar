"""Read-only receipt derived from the same validated journeys as regional impact."""
from datetime import timedelta, timezone
from app.services.impact_service import get_regional_impact
from app.services.journey_service import resolve_pass


def build_impact_receipt(athar_pass):
    if athar_pass.status != "redeemed":
        return None
    demand = athar_pass.demand_request
    transaction = athar_pass.transaction
    if not transaction or not demand.offer.is_demo or not demand.offer.business.is_demo:
        return None
    # Reuse the impact engine's transfer and transaction integrity checks.
    journey = next((item for item in get_regional_impact()["journeys"]
                    if item["current_id"] == demand.id and item["status"] == "redeemed"), None)
    if not journey:
        return None
    root = resolve_pass(athar_pass, backwards=True)
    if not root or root.demand_request_id != journey["original_id"]:
        return None
    completed = transaction.completed_at
    if completed.tzinfo is None:
        completed = completed.replace(tzinfo=timezone.utc)
    completed = completed.astimezone(timezone(timedelta(hours=4)))
    return {
        "reference": f"ATH-IMPACT-{transaction.id:06d}",
        "completed_at": completed.strftime("%d %b %Y, %H:%M UAE time"),
        "experience": demand.offer.title,
        "business": journey["business"],
        "origin": journey["origin"],
        "origin_community": demand.source_festival.community.name,
        "destination": journey["destination"],
        "destination_festival": demand.destination_festival.name,
        "participants": journey["quantity"],
        "amount_fils": transaction.amount_fils,
        "original_value_fils": journey["original_value_fils"],
        "original_business": root.demand_request.offer.business.name,
        "recovered": journey["recovered"],
        "transfer_count": journey["transfer_count"],
    }
