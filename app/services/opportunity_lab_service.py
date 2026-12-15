"""Read-only what-if analysis using the existing recovery engines."""
from types import SimpleNamespace

from app.services.recovery_service import find_recovery_options
from app.services.collaboration_service import find_collaboration_plan


def simulate_recovery(source, offer, quantity, allow_split=False):
    if (not source or not offer or not source.is_demo or not offer.is_demo
            or not offer.business.is_demo or not offer.festival.is_demo
            or not offer.active or offer.price_fils < 0
            or source.id == offer.festival_id
            or type(quantity) is not int or not 1 <= quantity <= 10):
        raise ValueError("Choose a valid originating festival, a different destination experience and 1–10 participants.")

    # Deliberately hypothetical: the original provider cannot fulfill this request.
    # Never construct or persist an ORM demand, pass or transaction.
    demand = SimpleNamespace(
        status="unmet", consent_given=True, is_demo=True,
        offer=offer, source_festival=source, source_festival_id=source.id,
        destination_festival_id=offer.festival_id, quantity=quantity,
        potential_value_fils=offer.price_fils * quantity,
    )
    options = find_recovery_options(demand)
    plan = None if options else find_collaboration_plan(demand, allow_split=allow_split)
    selected = options[0] if options else None
    proposed = selected["total_price_fils"] if selected else (plan["total_value_fils"] if plan else None)
    return dict(original_value_fils=demand.potential_value_fils,
                proposed_value_fils=proposed, options=options, plan=plan,
                quantity=quantity, allow_split=allow_split,
                status="single" if selected else "collective" if plan else "unmatched")
