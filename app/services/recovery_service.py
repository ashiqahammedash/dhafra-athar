from app.models import Offer, Business


def normalize(value):

    return " ".join(
        (value or "").casefold().split()
    )


def find_recovery_options(demand):

    # Only analyze consented, unfulfilled demo requests.
    if (
        demand.status not in ("unmet", "recovery_proposed")
        or not demand.consent_given
        or not demand.is_demo
        or demand.quantity < 1
    ):
        return []

    original = demand.offer

    if not original.is_demo or not original.business.is_demo:
        return []

    requested_quantity = demand.quantity

    original_value = demand.potential_value_fils

    candidates = (
        Offer.query
        .join(Business)
        .filter(
            Offer.id != original.id,
            Offer.business_id != original.business_id,
            Offer.festival_id == demand.destination_festival_id,
            Offer.festival_id != demand.source_festival_id,
            Offer.active.is_(True),
            Offer.is_demo.is_(True),
            Business.is_demo.is_(True),
            Business.community_id == original.business.community_id,
            Offer.reserved_capacity >= 0,
            Offer.price_fils >= 0,
            Offer.total_capacity - Offer.reserved_capacity
                >= requested_quantity
        )
        .all()
    )

    recommendations = []
    plan = getattr(demand, "itinerary", None)

    for offer in candidates:

        # Conservative compatibility checking.
        # A broad category match alone is insufficient.

        if normalize(offer.title) != normalize(original.title):
            continue

        if normalize(offer.category) != normalize(original.category):
            continue

        schedule = None
        if plan:
            from app.services.itinerary_service import evaluate, ItineraryError
            try:
                schedule = evaluate(demand.source_festival, offer, plan.window)
            except ItineraryError:
                continue
            if not schedule["fits"]:
                continue

        available = (
            offer.total_capacity - offer.reserved_capacity
        )

        total_price = (
            offer.price_fils * requested_quantity
        )

        difference = total_price - original_value

        reasons = [
            "Matches your original experience.",
            "Accommodates your entire group.",
            "Same destination community and festival."
        ]

        if schedule:
            reasons.append(f"Fits the stored itinerary: {plan.visit_date:%d %b %Y}, {schedule['session_label']} UAE time (demo).")

        if difference == 0:

            reasons.append(
                "Original estimated budget maintained."
            )

        elif difference < 0:

            reasons.append(
                f"Costs AED {abs(difference) / 100:.2f} less."
            )

        else:

            reasons.append(
                f"Costs AED {difference / 100:.2f} more."
            )

        recommendations.append({
            "offer_id": offer.id,
            "business_name": offer.business.name,
            "experience": offer.title,
            "community": offer.business.community.name,
            "available_places": available,
            "requested_quantity": requested_quantity,
            "price_fils": offer.price_fils,
            "total_price_fils": total_price,
            "price_difference_fils": difference,
            "within_original_budget": difference <= 0,
            "schedule_label": (f"{plan.visit_date:%d %b %Y} · {schedule['session_label']} UAE time" if schedule else None),
            "reasons": reasons
        })

    # Prefer original budget compatibility,
    # then lower cost, then greater capacity.

    recommendations.sort(
        key=lambda item: (
            not item["within_original_budget"],
            item["total_price_fils"],
            -item["available_places"],
            item["offer_id"]
        )
    )

    for index, item in enumerate(recommendations):

        item["rank"] = index + 1
        item["recommended"] = index == 0

    return recommendations
