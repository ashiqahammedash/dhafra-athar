
from collections import Counter

from app import db
from app.models import Business, Offer, DemandRequest


def get_business_dashboard(business_id):

    business = db.session.get(Business, business_id)

    if business is None:
        return None

    requests = (
        DemandRequest.query
        .join(Offer)
        .filter(Offer.business_id == business_id)
        .order_by(DemandRequest.created_at.desc())
        .all()
    )

    pending = [
        item for item in requests
        if item.status == "requested"
    ]

    confirmed = [
        item for item in requests
        if item.status == "confirmed"
    ]

    redeemed = [
        item for item in requests
        if item.status == "redeemed"
    ]

    unmet = [
        item for item in requests
        if item.status in ("unmet", "recovery_proposed")
    ]

    active_requests = pending + confirmed

    source_counts = Counter(
        item.source_festival.name
        for item in requests
    )

    metrics = {
        "total_requests": len(requests),

        "pending_requests": len(pending),

        "unmet_requests": len(unmet),

        "unmet_participants": sum(
            item.quantity for item in unmet
        ),

        "unmet_value": sum(
            item.potential_value_fils for item in unmet
        ) / 100,

        "confirmed_requests": len(confirmed),

        "redeemed_requests": len(redeemed),

        "expected_participants": sum(
            item.quantity
            for item in active_requests
        ),

        "potential_value": sum(
            item.potential_value_fils
            for item in active_requests
        ) / 100
    }

    return {
        "business": business,
        "requests": requests,
        "metrics": metrics,
        "source_counts": dict(source_counts)
    }
