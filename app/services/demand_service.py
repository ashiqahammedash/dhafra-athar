
from app import db

from app.models import (
    Festival,
    Offer,
    DemandRequest
)

from app.services.pass_service import generate_pass


class DemandValidationError(Exception):
    pass


def create_demand(
    source_festival_id,
    offer_id,
    quantity,
    consent_given,
    itinerary=None,
    visitor_account_id=None
):

    # 1. Validate consent

    if not consent_given:
        raise DemandValidationError(
            "Consent is required to submit a request."
        )

    # 2. Validate quantity

    if not isinstance(quantity, int):
        raise DemandValidationError(
            "Invalid participant quantity."
        )

    if quantity < 1 or quantity > 10:
        raise DemandValidationError(
            "Please select between 1 and 10 participants."
        )

    # 3. Validate originating festival

    source_festival = db.session.get(
        Festival,
        source_festival_id
    )

    if not source_festival:
        raise DemandValidationError(
            "Originating festival not found."
        )

    # 4. Validate selected offer

    offer = db.session.get(
        Offer,
        offer_id
    )

    if not offer or not offer.active:
        raise DemandValidationError(
            "The selected experience is unavailable."
        )

    # 5. Identify receiving festival

    destination_festival = offer.festival

    # 6. Enforce cross-festival transfer

    if source_festival.id == destination_festival.id:
        raise DemandValidationError(
            "Please select an experience "
            "from another festival."
        )

    schedule = None
    if itinerary is not None:
        from app.services.itinerary_service import require_fit, ItineraryError
        try:
            schedule = require_fit(source_festival, offer, itinerary)
        except ItineraryError as error:
            raise DemandValidationError(str(error)) from error

    # 7. Check indicative capacity

    available_capacity = (
        offer.total_capacity
        - offer.reserved_capacity
    )

    # Preserve unmet demand for intelligent recovery.
    # Do not reserve capacity until confirmation.

    demand_status = (
        "unmet"
        if quantity > available_capacity
        else "requested"
    )

    # 8. Create demand and pass atomically

    try:

        demand = DemandRequest(
            source_festival_id=source_festival.id,
            destination_festival_id=(
                destination_festival.id
            ),
            offer_id=offer.id,
            quantity=quantity,
            quoted_price_fils=offer.price_fils,
            status=demand_status,
            consent_given=True,
            is_demo=True
        )

        db.session.add(demand)
        db.session.flush()

        if itinerary is not None:
            from app.services.itinerary_service import attach_itinerary
            attach_itinerary(demand, itinerary, schedule)
        if visitor_account_id is not None:
            from app.models import VisitorJourneyOwnership
            db.session.add(VisitorJourneyOwnership(root_demand_id=demand.id, account_id=visitor_account_id))
        athar_pass = generate_pass(demand)

        if demand.status == "unmet":
            athar_pass.status = "pending_recovery"

        db.session.commit()

        return demand, athar_pass

    except Exception:

        db.session.rollback()
        raise
