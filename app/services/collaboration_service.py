from collections import defaultdict

from app.models import Offer, Business

from app.services.recovery_service import (
    normalize,
    find_recovery_options
)


def find_collaboration_plan(demand, allow_split=False):

    # Never split a group without explicit permission.
    if not allow_split or getattr(demand, "itinerary", None):
        return None

    if (
        demand.status not in ("unmet", "recovery_proposed")
        or not demand.consent_given
        or not demand.is_demo
        or not 1 <= demand.quantity <= 10
    ):
        return None

    original = demand.offer

    if not original.is_demo or not original.business.is_demo:
        return None

    # Prefer keeping the group together whenever possible.
    if find_recovery_options(demand):
        return None

    candidates = (
        Offer.query
        .join(Business)
        .filter(
            Offer.business_id != original.business_id,
            Offer.festival_id == demand.destination_festival_id,
            Offer.festival_id != demand.source_festival_id,
            Offer.active.is_(True),
            Offer.is_demo.is_(True),
            Business.is_demo.is_(True),
            Business.community_id == original.business.community_id,
            Offer.price_fils >= 0,
            Offer.reserved_capacity >= 0,
            Offer.total_capacity > Offer.reserved_capacity
        )
        .order_by(Offer.id)
        .all()
    )

    groups = defaultdict(list)

    for offer in candidates:

        if normalize(offer.title) != normalize(original.title):
            continue

        if normalize(offer.category) != normalize(original.category):
            continue

        groups[offer.business_id].append(offer)

    # Dynamic programming:
    # Find the lowest-cost allocation for each group size.
    # Use at most one offer from each business.

    target = demand.quantity

    states = {
        0: (0, [])
    }

    def rank(result):

        cost, allocations = result

        return (
            cost,
            len(allocations),
            tuple(
                (item["offer_id"], item["quantity"])
                for item in allocations
            )
        )

    for business_id in sorted(groups):

        next_states = dict(states)

        for allocated, (cost, allocations) in states.items():

            for offer in groups[business_id]:

                available = (
                    offer.total_capacity
                    - offer.reserved_capacity
                )

                maximum = min(
                    available,
                    target - allocated
                )

                for quantity in range(1, maximum + 1):

                    subtotal = quantity * offer.price_fils

                    item = {
                        "offer_id": offer.id,
                        "business_id": offer.business_id,
                        "business_name": offer.business.name,
                        "community": offer.business.community.name,
                        "experience": offer.title,
                        "available_places": available,
                        "quantity": quantity,
                        "price_fils": offer.price_fils,
                        "subtotal_fils": subtotal
                    }

                    new_quantity = allocated + quantity

                    proposal = (
                        cost + subtotal,
                        allocations + [item]
                    )

                    existing = next_states.get(new_quantity)

                    if (
                        existing is None
                        or rank(proposal) < rank(existing)
                    ):
                        next_states[new_quantity] = proposal

        states = next_states

    result = states.get(target)

    if result is None:
        return None

    total, allocations = result

    if len(allocations) < 2:
        return None

    original_value = demand.potential_value_fils

    return {
        "requested_quantity": target,
        "allocated_quantity": sum(
            item["quantity"] for item in allocations
        ),
        "business_count": len(allocations),
        "original_value_fils": original_value,
        "total_value_fils": total,
        "price_difference_fils": total - original_value,
        "allocations": allocations,
        "source_festival": demand.source_festival.name,
        "destination_community": original.business.community.name,
        "status": "proposed"
    }
